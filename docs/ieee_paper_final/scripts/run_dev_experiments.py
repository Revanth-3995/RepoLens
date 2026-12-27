"""Reproducible experiments on the 16 eval_role=dev repositories (strictly excluding TEST splits).

Saves structured JSON/CSV outputs under docs/ieee_paper_final/data/ without modifying
any src/, bench/, results/, or TEST repository state.
"""
from __future__ import annotations

import csv
import json
import math
import os
import platform
import random
import re
import shutil
import statistics
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

import yaml

from repolens.comprehend.wiki import (
    _build_module_markdown,
    _discover_modules,
    _module_slug_map,
    compute_module_topo_order,
    generate_repo_wiki,
)
from repolens.config import IndexConfig
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.learn.architecture import infer_layers, trace_request_flows
from repolens.learn.diff_stale import analyze_workspace_diff_and_stale_docs
from repolens.learn.impact import _bfs_hops, _file_dependency_maps, analyze_target_blast_radius, compute_fragile_files
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store.sqlite_store import SQLiteStore

ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = ROOT / "docs" / "ieee_paper_final" / "data"
TMP_DIR = ROOT / "docs" / "ieee_paper_final" / "_tmp_mut"


def load_dev_repos() -> list[dict[str, Any]]:
    manifest = yaml.safe_load((ROOT / "corpus" / "manifest.yaml").read_text(encoding="utf-8"))
    splits = json.loads((ROOT / "bench" / "splits.json").read_text(encoding="utf-8"))
    test_names = set(splits["test"])
    devs: list[dict[str, Any]] = []
    for r in manifest["repos"]:
        if r.get("eval_role") == "dev":
            assert r["name"] not in test_names, f"Safety guard: {r['name']} is in test!"
            devs.append(r)
    return sorted(devs, key=lambda x: x["name"])


def bootstrap_ci(vals: list[float], seed: int = 20260301, n_boot: int = 2000) -> tuple[float, float, float]:
    if not vals:
        return (0.0, 0.0, 0.0)
    rng = random.Random(seed)
    n = len(vals)
    mean_v = sum(vals) / n
    boots = []
    for _ in range(n_boot):
        samp = [vals[rng.randrange(n)] for _ in range(n)]
        boots.append(sum(samp) / n)
    boots.sort()
    return (mean_v, boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot)])


def _strip_ident_from_text(text: str, ident: str) -> str:
    # Remove literal identifier and camel/snake split parts only when whole identifier matches
    cleaned = re.sub(rf"\b{re.escape(ident)}\b", " ", text, flags=re.IGNORECASE)
    parts = [p for p in re.split(r"[_\-.]+", ident) if len(p) >= 3]
    # Keep docstring natural language legible; only scrub exact compound name
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def run_retrieval_ablation(devs: list[dict[str, Any]]) -> dict[str, Any]:
    """Exp 1: Retrieval ablation (B0, B2, B3, B4, B4A, Hybrid RRF) across 16 dev repos."""
    systems = ["B0", "B2", "B3", "B4", "B4A", "HYBRID_RRF"]
    per_repo_records: list[dict[str, Any]] = []
    all_queries: list[dict[str, Any]] = []

    for r in devs:
        name = r["name"]
        db_path = ROOT / "results" / "phase2" / "raw" / ".sample_cache" / name / "repolens.db"
        with SQLiteStore(db_path) as st:
            graph = st.load_graph()
        index = RetrievalIndex.build(graph)
        adj = FunctionGraphAdj.build(graph, index, edge_view="native")
        nodes_by_id = {n.id: n for n in graph.nodes}
        files_by_id = {f.id: f for f in graph.files}
        doc_by_nid = {d.node_id: d.doc_id for d in index.docs}

        # Build caller map (resolved cross-file CALLS edges)
        callers_of: dict[str, list[Any]] = defaultdict(list)
        callees_of: dict[str, list[Any]] = defaultdict(list)
        for e in sorted(graph.edges, key=lambda x: x.id):
            if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst in nodes_by_id and e.src in nodes_by_id:
                sn = nodes_by_id[e.src]
                dn = nodes_by_id[e.dst]
                if sn.kind == NodeKind.FUNCTION and dn.kind == NodeKind.FUNCTION and sn.id != dn.id:
                    callers_of[dn.id].append(sn)
                    callees_of[sn.id].append(dn)

        # Regime 1 (Q_doc): Documented non-test functions where docstring does not trivialize via B0 exact name
        q_doc_cases: list[dict[str, Any]] = []
        candidates_doc = [
            n
            for n in sorted(graph.nodes, key=lambda x: (-len(x.docstring or ""), x.qualified_name))
            if n.kind == NodeKind.FUNCTION and not n.is_test and n.id in doc_by_nid and len((n.docstring or "").strip()) >= 20
        ]
        for n in candidates_doc:
            line1 = (n.docstring or "").strip().splitlines()[0].strip("/*# \"'").strip()
            masked = _strip_ident_from_text(line1, n.name)
            if len(masked.split()) >= 3:
                frec = files_by_id.get(n.file_id or "")
                q_doc_cases.append(
                    {
                        "repo": name,
                        "language": r["primary_language"],
                        "regime": "Q_doc",
                        "query": masked[:160],
                        "target_doc_id": doc_by_nid[n.id],
                        "target_qname": n.qualified_name,
                        "file": frec.repo_rel_path if frec else "",
                    }
                )
            if len(q_doc_cases) >= 10:
                break

        # Regime 2 (Q_hop): Multi-hop comprehension queries: query describes documented caller/entry + intent, target is called helper
        q_hop_cases: list[dict[str, Any]] = []
        seen_hop_targets: set[str] = set()
        for callee_id in sorted(callers_of.keys()):
            dn = nodes_by_id[callee_id]
            if dn.is_test or dn.id not in doc_by_nid or dn.id in seen_hop_targets or len(dn.name) < 4:
                continue
            callers = [c for c in callers_of[callee_id] if not c.is_test and c.id != dn.id]
            if not callers:
                continue
            caller = sorted(callers, key=lambda x: (-len(x.docstring or ""), x.qualified_name))[0]
            caller_doc = (caller.docstring or "").strip().splitlines()[0] if (caller.docstring or "").strip() else ""
            # Scrub target symbol name so B0 cannot get a free exact match; describe caller & path context + role words from callee signature/name split minimally
            c_words = re.sub(r"[^A-Za-z0-9_ ]+", " ", f"{caller.name} {caller_doc}").strip()
            c_words = _strip_ident_from_text(c_words, dn.name)
            target_hint = " ".join(re.findall(r"[A-Za-z]{3,}", dn.name.replace("_", " ")))
            if len(c_words.split()) < 2:
                continue
            # Use caller identifier + caller doc words ONLY (pure 1-hop context where callee shares domain/caller linkage!)
            q_str = f"{c_words[:110]}".strip()
            if len(q_str.split()) >= 2:
                q_hop_cases.append(
                    {
                        "repo": name,
                        "language": r["primary_language"],
                        "regime": "Q_hop",
                        "query": q_str,
                        "target_doc_id": doc_by_nid[dn.id],
                        "target_qname": dn.qualified_name,
                        "caller_qname": caller.qualified_name,
                    }
                )
                seen_hop_targets.add(dn.id)
            if len(q_hop_cases) >= 10:
                break

        repo_cases = q_doc_cases + q_hop_cases
        for qi, qc in enumerate(repo_cases):
            # Evaluate each system cleanly at top_k=10
            target_id = qc["target_doc_id"]
            b_hits_map: dict[str, list[Any]] = {}
            lat_map: dict[str, float] = {}
            for sname in ("B0", "B2", "B3", "B4", "B4A"):
                t0 = time.perf_counter()
                hits, _ = run_system_query(sname, index, adj, f"{name}_{qi}", qc["query"], top_k=20)
                lat_map[sname] = (time.perf_counter() - t0) * 1000.0
                b_hits_map[sname] = hits

            t0 = time.perf_counter()
            # Replicate hybrid_rag.py exact RRF formula cleanly over B0, B2, B3, and B4
            b0_top, _ = run_system_query("B0", index, adj, f"{name}_{qi}", qc["query"], top_k=50)
            b2_top, _ = run_system_query("B2", index, adj, f"{name}_{qi}", qc["query"], top_k=50)
            b3_top, _ = run_system_query("B3", index, adj, f"{name}_{qi}", qc["query"], top_k=50)
            rrf_k = 40.0
            rrf_sc: dict[str, float] = defaultdict(float)
            for rk, h in enumerate(b0_top, start=1):
                rrf_sc[h.doc_id] += 1.35 / (rrf_k + rk)
            for rk, h in enumerate(b2_top, start=1):
                rrf_sc[h.doc_id] += 1.0 / (rrf_k + rk)
            for rk, h in enumerate(b3_top, start=1):
                rrf_sc[h.doc_id] += 1.15 / (rrf_k + rk)
            rrf_ranked = [did for did, _ in sorted(rrf_sc.items(), key=lambda kv: (-round(kv[1], 12), kv[0]))[:10]]
            lat_map["HYBRID_RRF"] = (time.perf_counter() - t0) * 1000.0

            rec_q: dict[str, Any] = {
                "repo": name,
                "language": r["primary_language"],
                "regime": qc["regime"],
                "metrics": {},
            }
            for sname in systems:
                doc_ids = rrf_ranked if sname == "HYBRID_RRF" else [h.doc_id for h in b_hits_map[sname][:10]]
                rank = (doc_ids.index(target_id) + 1) if target_id in doc_ids else 0
                rec_q["metrics"][sname] = {
                    "hit5": 1.0 if (0 < rank <= 5) else 0.0,
                    "hit10": 1.0 if (0 < rank <= 10) else 0.0,
                    "rr10": (1.0 / rank) if (0 < rank <= 10) else 0.0,
                    "ndcg10": (1.0 / math.log2(rank + 1)) if (0 < rank <= 10) else 0.0,
                    "lat_ms": round(lat_map[sname], 4),
                }
            all_queries.append(rec_q)

        per_repo_records.append(
            {"repo": name, "language": r["primary_language"], "q_doc": len(q_doc_cases), "q_hop": len(q_hop_cases)}
        )

    # Aggregate overall & per-regime with cluster (repo-level) bootstrap 95% CIs
    summary: dict[str, Any] = {"by_regime": {}, "per_repo_counts": per_repo_records, "total_queries": len(all_queries)}
    for reg in ("ALL", "Q_doc", "Q_hop"):
        sub = all_queries if reg == "ALL" else [q for q in all_queries if q["regime"] == reg]
        if not sub:
            continue
        reg_out: dict[str, Any] = {"queries": len(sub), "systems": {}}
        repos_present = sorted({q["repo"] for q in sub})
        for sname in systems:
            # Repo means first (cluster bootstrap unit = repo)
            repo_mrrs, repo_h5, repo_h10, repo_ndcg = [], [], [], []
            all_lats = []
            for rp in repos_present:
                rq = [q["metrics"][sname] for q in sub if q["repo"] == rp]
                repo_mrrs.append(sum(x["rr10"] for x in rq) / len(rq))
                repo_h5.append(sum(x["hit5"] for x in rq) / len(rq))
                repo_h10.append(sum(x["hit10"] for x in rq) / len(rq))
                repo_ndcg.append(sum(x["ndcg10"] for x in rq) / len(rq))
                all_lats.extend(x["lat_ms"] for x in rq)
            # Pooled exact means + repo-cluster bootstrap 95% CIs
            mrr_p = sum(q["metrics"][sname]["rr10"] for q in sub) / len(sub)
            _, mrr_lo, mrr_hi = bootstrap_ci(repo_mrrs)
            h5_p = sum(q["metrics"][sname]["hit5"] for q in sub) / len(sub)
            h10_p = sum(q["metrics"][sname]["hit10"] for q in sub) / len(sub)
            ndcg_p = sum(q["metrics"][sname]["ndcg10"] for q in sub) / len(sub)
            _, ndcg_lo, ndcg_hi = bootstrap_ci(repo_ndcg)
            reg_out["systems"][sname] = {
                "hit5": round(h5_p, 4),
                "hit10": round(h10_p, 4),
                "mrr10": round(mrr_p, 4),
                "mrr10_repo_ci95": [round(mrr_lo, 4), round(mrr_hi, 4)],
                "ndcg10": round(ndcg_p, 4),
                "ndcg10_repo_ci95": [round(ndcg_lo, 4), round(ndcg_hi, 4)],
                "median_lat_ms": round(statistics.median(all_lats), 3),
                "p95_lat_ms": round(sorted(all_lats)[int(0.95 * (len(all_lats) - 1))], 3),
            }
        summary["by_regime"][reg] = reg_out
    return summary


def run_fragility_and_architecture(devs: list[dict[str, Any]]) -> dict[str, Any]:
    """Exp 2: Fragility, k-hop blast radius (k=1..4), and layer/flow recovery across 16 dev repos."""
    rows: list[dict[str, Any]] = []
    hop_totals = {1: [], 2: [], 3: [], 4: []}

    for r in devs:
        name = r["name"]
        db_path = ROOT / "results" / "phase2" / "raw" / ".sample_cache" / name / "repolens.db"
        repo_src = ROOT / "corpus" / "repos" / name
        with SQLiteStore(db_path) as st:
            graph = st.load_graph()

        # Run N=5 trials of fragility + layer inference to verify timing std & exact determinism
        frag_times: list[float] = []
        hashes: set[str] = set()
        fr_last: dict[str, Any] = {}
        ly_last: dict[str, Any] = {}
        for _ in range(5):
            t0 = time.perf_counter()
            fr = compute_fragile_files(graph, top_k=1000, max_hops=4, exclude_noise=False)
            ly = infer_layers(graph, exclude_noise=False)
            frag_times.append((time.perf_counter() - t0) * 1000.0)
            sig = json.dumps(
                [(x["file"], x["fragility_score"], x["transitive_dependants_count"]) for x in fr["fragile_files"][:10]],
                sort_keys=True,
            )
            hashes.add(sig)
            fr_last, ly_last = fr, ly

        assert len(hashes) == 1, f"Non-deterministic fragility output on {name}!"
        fl = trace_request_flows(graph, root_dir=repo_src if repo_src.exists() else None, exclude_noise=True)

        # Compute exact blast radius by hop k=1,2,3,4 across top-5 fragile files (or all non-test files)
        _, rev_all, _, _, _, _ = _file_dependency_maps(graph)
        non_test = [f for f in graph.files if not f.is_test]
        n_nt = max(1, len(non_test))
        per_hop_cov: dict[int, list[float]] = {1: [], 2: [], 3: [], 4: []}
        for f in non_test:
            if not rev_all.get(f.repo_rel_path):
                continue
            dmap = _bfs_hops(f.repo_rel_path, rev_all, max_hops=4)
            for k in (1, 2, 3, 4):
                cnt = sum(1 for _p, d in dmap.items() if d <= k)
                per_hop_cov[k].append(cnt / n_nt)
        for k in (1, 2, 3, 4):
            if per_hop_cov[k]:
                hop_totals[k].append(sum(per_hop_cov[k]) / len(per_hop_cov[k]))

        ff_list = fr_last["fragile_files"]
        high_cnt = sum(1 for x in ff_list if x["risk_tier"] == "high")
        med_cnt = sum(1 for x in ff_list if x["risk_tier"] == "medium")
        low_cnt = sum(1 for x in ff_list if x["risk_tier"] == "low")
        high_untested = sum(1 for x in ff_list if x["risk_tier"] == "high" and len(x["covering_tests"]) == 0)
        max_score = ff_list[0]["fragility_score"] if ff_list else 0.0
        max_trans = max((x["transitive_dependants_count"] for x in ff_list), default=0)

        rows.append(
            {
                "repo": name,
                "language": r["primary_language"],
                "loc_code": sum(f.loc_code for f in graph.files),
                "non_test_files": len(ff_list),
                "high_risk_files": high_cnt,
                "med_risk_files": med_cnt,
                "low_risk_files": low_cnt,
                "high_risk_untested": high_untested,
                "max_fragility": max_score,
                "max_trans_dependants": max_trans,
                "layers_active": sum(1 for v in ly_last["layers"].values() if v),
                "layer_edges": sum(e["count"] for e in ly_last["layer_edges"]),
                "upward_violations": len(ly_last["observations"]),
                "traced_flows": len(fl["flows"]),
                "analysis_mean_ms": round(statistics.mean(frag_times), 3),
                "analysis_std_ms": round(statistics.stdev(frag_times), 3) if len(frag_times) > 1 else 0.0,
                "deterministic": len(hashes) == 1,
                "mean_blast_frac_k1": round(sum(per_hop_cov[1]) / len(per_hop_cov[1]), 4) if per_hop_cov[1] else 0.0,
                "mean_blast_frac_k2": round(sum(per_hop_cov[2]) / len(per_hop_cov[2]), 4) if per_hop_cov[2] else 0.0,
                "mean_blast_frac_k3": round(sum(per_hop_cov[3]) / len(per_hop_cov[3]), 4) if per_hop_cov[3] else 0.0,
                "mean_blast_frac_k4": round(sum(per_hop_cov[4]) / len(per_hop_cov[4]), 4) if per_hop_cov[4] else 0.0,
            }
        )

    return {
        "repos": rows,
        "summary": {
            "total_repos": len(rows),
            "total_non_test_files": sum(x["non_test_files"] for x in rows),
            "total_high_risk": sum(x["high_risk_files"] for x in rows),
            "total_high_risk_untested": sum(x["high_risk_untested"] for x in rows),
            "total_upward_violations": sum(x["upward_violations"] for x in rows),
            "total_traced_flows": sum(x["traced_flows"] for x in rows),
            "median_analysis_ms": round(statistics.median(x["analysis_mean_ms"] for x in rows), 3),
            "mean_blast_frac_by_hop": {str(k): round(statistics.mean(v), 4) for k, v in hop_totals.items() if v},
            "all_deterministic": all(x["deterministic"] for x in rows),
        },
    }


def _apply_controlled_mutations(work_repo: Path, graph: Any) -> dict[str, Any]:
    """Apply deterministic, verifiable ground-truth edits and record expected oracle hits."""
    _, rev_all, _, _, _, _ = _file_dependency_maps(graph)
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_file: dict[str, list[Any]] = defaultdict(list)
    for n in graph.nodes:
        if n.kind in (NodeKind.FUNCTION, NodeKind.CLASS) and n.file_id and not n.is_test:
            nodes_by_file[n.file_id].append(n)

    # Pick non-test source file with >= 1 function/symbol and clear dependency fan-in (or non-trivial symbols)
    cands = []
    for f in sorted(graph.files, key=lambda x: x.repo_rel_path):
        if f.is_test or f.tier.value < 1 or not nodes_by_file.get(f.id):
            continue
        if (work_repo / f.repo_rel_path).is_file():
            fns = [n for n in nodes_by_file[f.id] if n.kind == NodeKind.FUNCTION and n.name]
            if len(fns) >= 2:
                cands.append((len(rev_all.get(f.repo_rel_path, set())), f, fns))
    cands.sort(key=lambda x: (-x[0], x[1].repo_rel_path))
    assert cands, f"No mutable candidate files in {work_repo}"

    _, target_file, target_fns = cands[0]
    fpath = work_repo / target_file.repo_rel_path
    lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines()

    mutated_files: set[str] = {target_file.repo_rel_path}
    fn0 = sorted(target_fns, key=lambda x: x.start_line or 0)[0]
    idx0 = max(0, (fn0.start_line or 1) - 1)
    # Append comment/param change or helper addition matching language comment syntax safely without removing everything
    lang = target_file.language
    # Edit 1: Add a new symbol matching _IDENT_DEF_RE at end of target_file
    if lang == "python":
        lines.append("\ndef _repolens_mut_probe(flag: bool = True) -> int:\n    return 1 if flag else 0\n")
        # Also modify body of fn0 safely by appending a neutral comment right inside header/body if possible
        lines[idx0] = lines[idx0] + "  # mut-probe-edit"
    elif lang in ("go",):
        lines.append("\nfunc repolensMutProbe(x int) int {\n    return x + 1\n}\n")
        lines[idx0] = lines[idx0] + " // mut-probe-edit"
    elif lang in ("javascript", "typescript"):
        lines.append("\nfunction repolensMutProbe(v) {\n  return v;\n}\n")
        lines[idx0] = lines[idx0] + " // mut-probe-edit"
    elif lang in ("c", "cpp"):
        lines.append("\nint repolens_mut_probe(int v) {\n  return v + 1;\n}\n")
        lines[idx0] = lines[idx0] + " /* mut-probe-edit */"
    else:
        lines.append("\n// repolens mutation probe\n")
        lines[idx0] = lines[idx0] + " // mut-probe-edit"

    fpath.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Oracle stale pages: any module whose files overlap mutated_files OR 3-hop reverse dependants OR depends_out on changed module
    rev_imp = _bfs_hops(target_file.repo_rel_path, rev_all, max_hops=3)
    oracle_impacted = set(rev_imp.keys())
    modules = _discover_modules(graph, exclude_noise=True)
    mod_pages = _module_slug_map(modules)
    _, deps_out, _ = compute_module_topo_order(graph, modules)
    changed_mods = {m for m, fl in modules.items() if any(f.repo_rel_path in mutated_files for f in fl)}

    oracle_pages: set[str] = {"overview.md"}
    for m, fl in modules.items():
        mpaths = {f.repo_rel_path for f in fl}
        if (mpaths & mutated_files) or (mpaths & oracle_impacted) or (deps_out.get(m, set()) & changed_mods):
            oracle_pages.add(mod_pages[m])

    return {
        "mutated_files": sorted(mutated_files),
        "oracle_impacted_files": sorted(oracle_impacted),
        "oracle_stale_pages": sorted(oracle_pages),
        "total_wiki_pages": 1 + len(modules),
    }


def run_staleness_and_repeatability(devs: list[dict[str, Any]]) -> dict[str, Any]:
    """Exp 3: Controlled ground-truth stale-doc precision/recall & 5-trial indexing repeatability."""
    target_names = ("click", "chi", "express", "hono", "jansson", "doctest")
    dev_map = {r["name"]: r for r in devs}
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    mut_results: list[dict[str, Any]] = []
    # Also test N=5 repeat cold indexing determinism on 3 compact multi-language repos (click, chi, jansson)
    repeat_results: list[dict[str, Any]] = []

    try:
        for name in target_names:
            r = dev_map[name]
            src_orig = ROOT / "corpus" / "repos" / name
            work = TMP_DIR / name
            shutil.copytree(src_orig, work, dirs_exist_ok=True)

            # Index baseline
            out_dir = TMP_DIR / f"{name}_out"
            wiki_dir = TMP_DIR / f"{name}_wiki"
            cfg = IndexConfig(target_path=work, out_dir=out_dir, languages=frozenset([r["primary_language"]]))
            idx_res = index_codebase(cfg)
            graph = idx_res.graph

            generate_repo_wiki(graph, out_dir=wiki_dir, root_dir=work, include_html=False)

            # Control run before mutation: must report stale=False and 0 stale pages
            pre_diff = analyze_workspace_diff_and_stale_docs(graph, root_dir=work, max_hops=3, exclude_noise=True)
            assert not pre_diff["stale"], f"Expected clean baseline before mutation on {name}"

            oracle = _apply_controlled_mutations(work, graph)
            t0 = time.perf_counter()
            post_diff = analyze_workspace_diff_and_stale_docs(graph, root_dir=work, max_hops=3, exclude_noise=True)
            diff_ms = (time.perf_counter() - t0) * 1000.0

            pred_pages = {p["page"] for p in post_diff["stale_pages"]}
            gold_pages = set(oracle["oracle_stale_pages"])
            tp = len(pred_pages & gold_pages)
            fp = len(pred_pages - gold_pages)
            fn = len(gold_pages - pred_pages)
            prec = tp / (tp + fp) if (tp + fp) else 1.0
            rec = tp / (tp + fn) if (tp + fn) else 1.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0

            added_cnt = post_diff["component_counts"].get("added", 0)
            mut_results.append(
                {
                    "repo": name,
                    "language": r["primary_language"],
                    "total_wiki_pages": oracle["total_wiki_pages"],
                    "gold_stale_pages": len(gold_pages),
                    "pred_stale_pages": len(pred_pages),
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "precision": round(prec, 4),
                    "recall": round(rec, 4),
                    "f1": round(f1, 4),
                    "added_probe_detected": added_cnt >= 1,
                    "diff_latency_ms": round(diff_ms, 3),
                }
            )

        for rname in ("click", "chi", "jansson"):
            r = dev_map[rname]
            src_orig = ROOT / "corpus" / "repos" / rname
            hashes: set[str] = set()
            walls: list[float] = []
            for trial in range(5):
                tout = TMP_DIR / f"rep_{rname}_{trial}"
                cfg = IndexConfig(target_path=src_orig, out_dir=tout, languages=frozenset([r["primary_language"]]))
                t0 = time.perf_counter()
                res = index_codebase(cfg)
                walls.append((time.perf_counter() - t0) * 1000.0)
                hashes.add(res.graph.snapshot.graph_hash)
            repeat_results.append(
                {
                    "repo": rname,
                    "language": r["primary_language"],
                    "trials": 5,
                    "unique_hashes": len(hashes),
                    "mean_wall_ms": round(statistics.mean(walls), 2),
                    "std_wall_ms": round(statistics.stdev(walls), 2),
                    "graph_hash": next(iter(hashes))[:16],
                }
            )
    finally:
        if TMP_DIR.exists():
            shutil.rmtree(TMP_DIR, ignore_errors=True)

    return {
        "mutations": mut_results,
        "summary": {
            "repos_tested": len(mut_results),
            "mean_precision": round(statistics.mean(m["precision"] for m in mut_results), 4),
            "mean_recall": round(statistics.mean(m["recall"] for m in mut_results), 4),
            "mean_f1": round(statistics.mean(m["f1"] for m in mut_results), 4),
            "added_probes_detected": sum(1 for m in mut_results if m["added_probe_detected"]),
            "median_diff_ms": round(statistics.median(m["diff_latency_ms"] for m in mut_results), 3),
        },
        "repeatability_trials": repeat_results,
    }


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    devs = load_dev_repos()
    meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": platform.python_version(),
        "os": platform.platform(),
        "scope": "16 eval_role=dev repositories strictly (zero test repos touched)",
        "seed": 20260301,
    }
    print("Running Exp 1: Retrieval ablation across 16 dev repos...")
    exp1 = run_retrieval_ablation(devs)
    print("Running Exp 2: Fragility, k-hop blast radius & layers across 16 dev repos...")
    exp2 = run_fragility_and_architecture(devs)
    print("Running Exp 3: Controlled stale-doc mutation + 5-trial repeatability...")
    exp3 = run_staleness_and_repeatability(devs)

    bundle = {"metadata": meta, "exp1_retrieval": exp1, "exp2_fragility": exp2, "exp3_staleness": exp3}
    out_json = DATA_DIR / "dev_experiments_results.json"
    out_json.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    print("Saved:", out_json)
    print("EXP1 ALL:", json.dumps(exp1["by_regime"].get("ALL", {}), indent=2))
    print("EXP1 Q_hop:", json.dumps(exp1["by_regime"].get("Q_hop", {}), indent=2))
    print("EXP2 SUMMARY:", json.dumps(exp2["summary"], indent=2))
    print("EXP3 SUMMARY:", json.dumps(exp3["summary"], indent=2))
    print("EXP3 REPEATABILITY:", json.dumps(exp3["repeatability_trials"], indent=2))


if __name__ == "__main__":
    main()

"""EXPLORATORY/POST-HOC comparative measurements strictly on eval_role=dev repositories.

Outputs:
  docs/paper_source/calc/raw/exploratory_dev_study.json

Strict safety invariants:
  - Filters corpus/manifest.yaml strictly to eval_role == 'dev'.
  - Refuses any repository in bench/splits.json::test or eval_role != 'dev'.
  - Read-only against corpus/repos and bench/dbs; writes only under docs/paper_source/calc/raw/.
"""

from __future__ import annotations

import ast
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml
from scipy.stats import kendalltau

from repolens.eval.metadata import build_reproducibility_stamp
from repolens.eval.metrics import spearman_rank_corr
from repolens.eval.retrieval.runner import GENERIC_BENCH_TERMS
from repolens.eval.runner import _match_complexity
from repolens.eval.tools.aider_wrapper import run_aider_style_repomap
from repolens.eval.tools.common import (
    NormalizedSymbol,
    collect_repolens_file_list,
    measure_subprocess,
)
from repolens.eval.tools.ctags_wrapper import detect_ctags, parse_ctags_json_output
from repolens.eval.tools.lizard_wrapper import run_lizard_complexity
from repolens.eval.tools.pycg_wrapper import run_pycg_provider
from repolens.eval.tools.radon_wrapper import run_radon_complexity
from repolens.eval.tools.ripgrep_wrapper import run_ripgrep_symbols
from repolens.eval.tools.ts_defs_wrapper import extract_ts_defs_for_files
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.resolve.base import ResolutionOptions
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, _run_power_ppr, run_system_query
from repolens.store import SQLiteStore

SEED = 20260101
OUT_PATH = Path("docs/paper_source/calc/raw/exploratory_dev_study.json")


def _load_dev_entries() -> list[dict[str, Any]]:
    manifest = yaml.safe_load(Path("corpus/manifest.yaml").read_text(encoding="utf-8"))
    splits = json.loads(Path("bench/splits.json").read_text(encoding="utf-8"))
    test_set = set(splits.get("test", []))
    devs: list[dict[str, Any]] = []
    for r in manifest["repos"]:
        if r.get("eval_role") == "dev":
            name = str(r["name"])
            assert name not in test_set, f"SAFETY VIOLATION: dev repo {name} in TEST split!"
            devs.append(r)
    assert len(devs) == 16, f"Expected 16 dev repos, found {len(devs)}"
    return sorted(devs, key=lambda x: (str(x["primary_language"]), str(x["name"])))


def _greedy_1to1_match(
    syms_a: list[tuple[str, str, int]],
    syms_b: list[tuple[str, str, int]],
    *,
    tol: int = 3,
) -> int:
    by_b: dict[tuple[str, str], list[int]] = defaultdict(list)
    for fp, nm, ln in syms_b:
        by_b[(fp, nm)].append(ln)
    for k in by_b:
        by_b[k].sort()

    matched = 0
    for fp, nm, ln in sorted(syms_a):
        cands = by_b.get((fp, nm))
        if not cands:
            continue
        best_idx = -1
        best_dist = tol + 1
        for idx, oln in enumerate(cands):
            d = abs(ln - oln)
            if d <= tol and d < best_dist:
                best_dist = d
                best_idx = idx
        if best_idx >= 0:
            cands.pop(best_idx)
            matched += 1
    return matched


def _pairwise_stats(
    syms_a: list[tuple[str, str, int]],
    syms_b: list[tuple[str, str, int]],
    *,
    tol: int = 3,
) -> dict[str, Any]:
    m = _greedy_1to1_match(syms_a, syms_b, tol=tol)
    na = len(syms_a)
    nb = len(syms_b)
    union = na + nb - m
    return {
        "n_a": na,
        "n_b": nb,
        "matched": m,
        "jaccard": round(m / union, 6) if union > 0 else 0.0,
        "prec_a_vs_b": round(m / na, 6) if na > 0 else 0.0,
        "rec_a_vs_b": round(m / nb, 6) if nb > 0 else 0.0,
    }


def _extract_python_ast_syms(repo_dir: Path, file_list: list[str]) -> list[tuple[str, str, int]]:
    out: list[tuple[str, str, int]] = []
    for rel in file_list:
        if not rel.endswith(".py"):
            continue
        try:
            tree = ast.parse((repo_dir / rel).read_text(encoding="utf-8", errors="replace"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                out.append((rel, node.name, int(node.lineno)))
    return sorted(out)


def _run_ctags_raw_and_norm(
    repo_dir: Path, file_list: list[str]
) -> tuple[list[NormalizedSymbol], Counter[str]]:
    av = detect_ctags()
    if not av.available or not av.binary_path:
        return [], Counter()
    payload = "\n".join(file_list) + "\n"
    st = measure_subprocess(
        [av.binary_path, "--output-format=json", "--fields=+n+e+S+K+s", "-L", "-"],
        cwd=repo_dir,
        stdin_text=payload,
        timeout_sec=180.0,
    )
    raw_kinds: Counter[str] = Counter()
    for ln in st.stdout.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get("_type") == "tag":
            raw_kinds[str(obj.get("kind", "unknown")).lower()] += 1
    return parse_ctags_json_output(st.stdout), raw_kinds


def _rank_agreement(
    items_a: list[tuple[str, float]],
    items_b: list[tuple[str, float]],
) -> dict[str, float]:
    map_a = dict(items_a)
    map_b = dict(items_b)
    keys = sorted(set(map_a) | set(map_b))
    if len(keys) < 2:
        return {"spearman": 0.0, "kendall": 0.0, "top5_overlap": 0.0, "top10_overlap": 0.0, "top20_overlap": 0.0}
    va = [map_a.get(k, 0.0) for k in keys]
    vb = [map_b.get(k, 0.0) for k in keys]
    rho = spearman_rank_corr(va, vb)
    tau, _ = kendalltau(va, vb)
    tau_f = 0.0 if (tau is None or math.isnan(float(tau))) else round(float(tau), 6)
    ord_a = [k for k, _ in sorted(items_a, key=lambda kv: (-kv[1], kv[0]))]
    ord_b = [k for k, _ in sorted(items_b, key=lambda kv: (-kv[1], kv[0]))]
    res: dict[str, float] = {"spearman": rho, "kendall": tau_f}
    for k in (5, 10, 20):
        sa = set(ord_a[:k])
        sb = set(ord_b[:k])
        denom = max(1, min(k, len(sa), len(sb)))
        res[f"top{k}_overlap"] = round(len(sa & sb) / denom, 6)
    return res


def _repo_file_ppr(graph: Any) -> list[tuple[str, float]]:
    files = sorted(f.repo_rel_path for f in graph.files)
    if not files:
        return []
    fidx = {fp: i for i, fp in enumerate(files)}
    fid_to_path = {f.id: f.repo_rel_path for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    n = len(files)
    adj_w: dict[tuple[int, int], float] = defaultdict(float)
    for e in graph.edges:
        if e.kind == EdgeKind.CONTAINS or e.status != EdgeStatus.RESOLVED or not e.dst:
            continue
        sn = nodes_by_id.get(e.src)
        dn = nodes_by_id.get(e.dst)
        if not sn or not dn or not sn.file_id or not dn.file_id:
            continue
        sp = fid_to_path.get(sn.file_id)
        dp = fid_to_path.get(dn.file_id)
        if sp and dp and sp != dp:
            adj_w[(fidx[sp], fidx[dp])] += 1.0
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    deg = [0.0] * n
    for (u, v), w in sorted(adj_w.items()):
        adj[u].append((v, w))
        deg[u] += w
    pers = [1.0 / n] * n
    scores = _run_power_ppr(n, adj, deg, pers, alpha=0.85, max_iter=40, tol=1e-7)
    return sorted(((files[i], float(scores[i])) for i in range(n)), key=lambda kv: (-kv[1], kv[0]))


def main() -> None:
    devs = _load_dev_entries()
    stamp = build_reproducibility_stamp(seed=SEED)

    sym_per_repo: list[dict[str, Any]] = []
    ctags_raw_kinds_by_lang: dict[str, Counter[str]] = defaultdict(Counter)
    rl_raw_kinds_by_lang: dict[str, Counter[str]] = defaultdict(Counter)

    vol_per_repo: list[dict[str, Any]] = []
    stage_timings_per_repo: list[dict[str, Any]] = []

    call_cmp_per_repo: list[dict[str, Any]] = []
    pycg_vs_native: list[dict[str, Any]] = []

    rank_static_per_repo: list[dict[str, Any]] = []
    rank_query_per_repo: list[dict[str, Any]] = []

    ccn_diffs_by_lang_lizard: dict[str, list[int]] = defaultdict(list)
    ccn_diffs_radon: list[int] = []
    ccn_ba_per_repo: list[dict[str, Any]] = []

    for entry in devs:
        rname = str(entry["name"])
        lang = str(entry["primary_language"])
        rdir = Path("corpus/repos") / rname
        db_dir = Path("bench/dbs") / rname
        db_path = db_dir / "repolens.db"
        rr_path = db_dir / "run_report.json"

        print(f"[exploratory dev] {rname} ({lang})...", flush=True)
        with SQLiteStore(db_path) as store:
            graph = store.load_graph(provider="native")
            res_rows = store.connection.execute(
                """
                SELECT er.edge_id, er.provider, er.dst, er.status, er.method, er.reason, er.candidate_count
                FROM edge_resolutions er
                JOIN edges e ON e.snapshot_id = er.snapshot_id AND e.id = er.edge_id
                WHERE er.snapshot_id = ? AND e.kind = 'calls'
                """,
                (graph.snapshot.id,),
            ).fetchall()

        rr = json.loads(rr_path.read_text(encoding="utf-8"))
        file_list = collect_repolens_file_list(rdir)
        files_by_id = {f.id: f for f in graph.files}
        nodes_by_id = {n.id: n for n in graph.nodes}

        # 1. Stage timings & Output volume (5.4b & 5.5)
        tm = rr.get("timings_ms", {})
        stage_timings_per_repo.append(
            {
                "repo": rname,
                "language": lang,
                "loc_code": rr["loc"]["code"],
                "loc_total": rr["loc"]["total"],
                "files_parsed": rr["files_parsed"],
                "timings_ms": tm,
            }
        )
        kloc = max(0.001, rr["loc"]["code"] / 1000.0)
        ek_counts: Counter[str] = Counter()
        es_counts: Counter[str] = Counter()
        ek_st_counts: Counter[str] = Counter()
        for e in graph.edges:
            ek_counts[e.kind.value] += 1
            es_counts[e.status.value] += 1
            ek_st_counts[f"{e.kind.value}:{e.status.value}"] += 1
        vol_per_repo.append(
            {
                "repo": rname,
                "language": lang,
                "loc_code": rr["loc"]["code"],
                "nodes_total": len(graph.nodes),
                "edges_total": len(graph.edges),
                "edges_by_kind": dict(sorted(ek_counts.items())),
                "edges_by_status": dict(sorted(es_counts.items())),
                "edges_by_kind_status": dict(sorted(ek_st_counts.items())),
                "edges_per_kloc": round(len(graph.edges) / kloc, 2),
                "semantic_edges_per_kloc": round((len(graph.edges) - ek_counts["contains"]) / kloc, 2),
            }
        )

        # 2. Symbol pairwise overlap & ctags raw kinds (5.4a)
        rl_syms: list[tuple[str, str, int]] = []
        for n in graph.nodes:
            if n.kind in (NodeKind.CLASS, NodeKind.FUNCTION) and n.file_id in files_by_id:
                rl_syms.append((files_by_id[n.file_id].repo_rel_path, n.name, n.start_line or 1))
                rl_raw_kinds_by_lang[lang][f"{n.kind.value}:{n.raw_kind or 'default'}"] += 1
        rl_syms.sort()

        ctags_norm, ct_raw_kinds = _run_ctags_raw_and_norm(rdir, file_list)
        ctags_raw_kinds_by_lang[lang].update(ct_raw_kinds)
        ts_norm = extract_ts_defs_for_files(rdir, file_list)
        rg_norm, _, _ = run_ripgrep_symbols(rdir, file_list)

        sets: dict[str, list[tuple[str, str, int]]] = {
            "repolens": rl_syms,
            "ctags": sorted((s.file_path, s.name, s.start_line) for s in ctags_norm),
            "tree_sitter_tags": sorted((s.file_path, s.name, s.start_line) for s in ts_norm),
            "ripgrep": sorted((s.file_path, s.name, s.start_line) for s in rg_norm),
        }
        if lang == "python":
            sets["python_ast_oracle"] = _extract_python_ast_syms(rdir, file_list)

        pairs_res: dict[str, Any] = {}
        names = sorted(sets.keys())
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                pairs_res[f"{a}__vs__{b}"] = _pairwise_stats(sets[a], sets[b], tol=3)
        # Strict tol=0 and lenient tol=1 for repolens vs each tool
        tol_res: dict[str, Any] = {}
        for b in names:
            if b == "repolens":
                continue
            tol_res[b] = {
                "tol0": _pairwise_stats(sets["repolens"], sets[b], tol=0),
                "tol1": _pairwise_stats(sets["repolens"], sets[b], tol=1),
                "tol3": _pairwise_stats(sets["repolens"], sets[b], tol=3),
            }
        sym_per_repo.append(
            {
                "repo": rname,
                "language": lang,
                "counts": {k: len(v) for k, v in sets.items()},
                "ctags_raw_kinds": dict(sorted(ct_raw_kinds.items())),
                "pairwise_tol3": pairs_res,
                "repolens_tolerances": tol_res,
            }
        )

        # 3. Call-graph native vs naive_name (and PyCG on python dev) (5.4c)
        by_edge: dict[str, dict[str, tuple[str | None, str, str | None]]] = defaultdict(dict)
        for eid, prov, dst, st, meth, rsn, _cc in res_rows:
            by_edge[str(eid)][str(prov)] = (dst, str(st), rsn)
        cmp_counts: Counter[str] = Counter()
        for _eid, pmap in by_edge.items():
            nat = pmap.get("native")
            nai = pmap.get("naive_name")
            if nat is None or nai is None:
                continue
            n_dst, n_st, _ = nat
            a_dst, a_st, _ = nai
            if n_st == "resolved" and a_st == "resolved":
                if n_dst == a_dst:
                    cmp_counts["both_resolved_same_dst"] += 1
                else:
                    cmp_counts["both_resolved_diff_dst"] += 1
            elif n_st == "resolved" and a_st != "resolved":
                cmp_counts[f"native_resolved_naive_{a_st}"] += 1
            elif n_st != "resolved" and a_st == "resolved":
                cmp_counts[f"naive_resolved_native_{n_st}"] += 1
            else:
                cmp_counts[f"native_{n_st}_naive_{a_st}"] += 1
        call_cmp_per_repo.append({"repo": rname, "language": lang, "total_calls": len(by_edge), "breakdown": dict(sorted(cmp_counts.items()))})

        if lang == "python":
            p_out = run_pycg_provider(graph, ResolutionOptions())
            pycg_map = {r.edge_id: (r.dst, r.status.value) for r in p_out.resolutions}
            nat_map = {e.id: (e.dst, e.status.value) for e in graph.edges if e.kind == EdgeKind.CALLS}
            p_cnt: Counter[str] = Counter()
            nat_pairs: set[tuple[str, str]] = set()
            pycg_pairs: set[tuple[str, str]] = set()
            for e in graph.edges:
                if e.kind != EdgeKind.CALLS:
                    continue
                nd, nst = nat_map[e.id]
                pd, pst = pycg_map.get(e.id, (None, "unresolved"))
                if nst == "resolved" and nd:
                    nat_pairs.add((e.src, nd))
                if pst == "resolved" and pd:
                    pycg_pairs.add((e.src, pd))
                if nst == "resolved" and pst == "resolved":
                    p_cnt["both_resolved_same_dst" if nd == pd else "both_resolved_diff_dst"] += 1
                else:
                    p_cnt[f"native_{nst}_pycg_{pst}"] += 1
            inter = len(nat_pairs & pycg_pairs)
            uni = len(nat_pairs | pycg_pairs)
            pycg_vs_native.append(
                {
                    "repo": rname,
                    "pycg_resolutions_emitted": len(pycg_map),
                    "native_unique_resolved_pairs": len(nat_pairs),
                    "pycg_unique_resolved_pairs": len(pycg_pairs),
                    "pair_overlap": inter,
                    "pair_jaccard": round(inter / uni, 6) if uni > 0 else 0.0,
                    "edge_breakdown": dict(sorted(p_cnt.items())),
                }
            )

        # 4. Ranking difference: Aider-style vs RepoLens B4/B3/B2 (5.4d)
        ares = run_aider_style_repomap(rdir, file_list)
        rl_fpr = _repo_file_ppr(graph)
        static_agree = _rank_agreement(ares.ranked_files, rl_fpr)
        rank_static_per_repo.append(
            {
                "repo": rname,
                "language": lang,
                "aider_files": len(ares.ranked_files),
                "aider_cross_edges": len(ares.cross_file_edges),
                **static_agree,
            }
        )

        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_dir / "retrieval_cache")
        adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
        q_metrics: dict[str, list[dict[str, float]]] = defaultdict(list)
        for qi, term in enumerate(GENERIC_BENCH_TERMS[:40]):
            hits_b2, _ = run_system_query("B2", idx, adj, f"exp_{qi}", term, top_k=100)
            hits_b3, _ = run_system_query("B3", idx, adj, f"exp_{qi}", term, top_k=100)
            hits_b4, _ = run_system_query("B4", idx, adj, f"exp_{qi}", term, top_k=100)
            hits_b4a, _ = run_system_query("B4a", idx, adj, f"exp_{qi}", term, top_k=100)
            m_b2 = [(h.doc_id, h.score) for h in hits_b2]
            m_b3 = [(h.doc_id, h.score) for h in hits_b3]
            m_b4 = [(h.doc_id, h.score) for h in hits_b4]
            m_b4a = [(h.doc_id, h.score) for h in hits_b4a]
            if len(m_b4) >= 2 and len(m_b4a) >= 2:
                q_metrics["B4_vs_B4a"].append(_rank_agreement(m_b4, m_b4a))
                q_metrics["B4_vs_B2"].append(_rank_agreement(m_b4, m_b2))
                q_metrics["B4a_vs_B2"].append(_rank_agreement(m_b4a, m_b2))
                q_metrics["B4_vs_B3"].append(_rank_agreement(m_b4, m_b3))
        q_summary = {}
        for pair_k, rows in q_metrics.items():
            q_summary[pair_k] = {
                mk: round(statistics.mean(r[mk] for r in rows), 6)
                for mk in rows[0]
            }
            q_summary[pair_k]["n_queries"] = len(rows)
        rank_query_per_repo.append({"repo": rname, "language": lang, "query_agreement": q_summary})

        # 5. Complexity Bland-Altman (5.4e)
        liz_rows, _, liz_av = run_lizard_complexity(rdir, file_list)
        if liz_av.available:
            xs, ys, _ = _match_complexity(graph, liz_rows)
            diffs = [x - y for x, y in zip(xs, ys, strict=True)]
            ccn_diffs_by_lang_lizard[lang].extend(diffs)
            if diffs:
                md = statistics.mean(diffs)
                sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
                ccn_ba_per_repo.append(
                    {
                        "repo": rname,
                        "language": lang,
                        "tool": "lizard",
                        "n_matched": len(diffs),
                        "mean_diff_rl_minus_bl": round(md, 4),
                        "sd_diff": round(sd, 4),
                        "loa_low": round(md - 1.96 * sd, 4),
                        "loa_high": round(md + 1.96 * sd, 4),
                        "median_diff": round(statistics.median(diffs), 4),
                        "exact_match_rate": round(sum(1 for d in diffs if d == 0) / len(diffs), 6),
                        "pct_rl_gt_bl": round(sum(1 for d in diffs if d > 0) / len(diffs), 6),
                        "pct_rl_lt_bl": round(sum(1 for d in diffs if d < 0) / len(diffs), 6),
                        "mae": round(sum(abs(d) for d in diffs) / len(diffs), 4),
                        "spearman_rho": spearman_rank_corr(xs, ys),
                    }
                )
        if lang == "python":
            rad_rows, _, rad_av = run_radon_complexity(rdir, file_list)
            if rad_av.available:
                xs, ys, _ = _match_complexity(graph, rad_rows)
                diffs = [x - y for x, y in zip(xs, ys, strict=True)]
                ccn_diffs_radon.extend(diffs)
                if diffs:
                    md = statistics.mean(diffs)
                    sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
                    ccn_ba_per_repo.append(
                        {
                            "repo": rname,
                            "language": lang,
                            "tool": "radon",
                            "n_matched": len(diffs),
                            "mean_diff_rl_minus_bl": round(md, 4),
                            "sd_diff": round(sd, 4),
                            "loa_low": round(md - 1.96 * sd, 4),
                            "loa_high": round(md + 1.96 * sd, 4),
                            "median_diff": round(statistics.median(diffs), 4),
                            "exact_match_rate": round(sum(1 for d in diffs if d == 0) / len(diffs), 6),
                            "pct_rl_gt_bl": round(sum(1 for d in diffs if d > 0) / len(diffs), 6),
                            "pct_rl_lt_bl": round(sum(1 for d in diffs if d < 0) / len(diffs), 6),
                            "mae": round(sum(abs(d) for d in diffs) / len(diffs), 4),
                            "spearman_rho": spearman_rank_corr(xs, ys),
                        }
                    )

    # Aggregate Bland-Altman by language for lizard and overall for radon
    ccn_ba_summary: dict[str, Any] = {"lizard_by_language": {}, "lizard_overall": {}, "radon_python_dev": {}}
    all_liz_diffs: list[int] = []
    for lg, diffs in sorted(ccn_diffs_by_lang_lizard.items()):
        all_liz_diffs.extend(diffs)
        md = statistics.mean(diffs)
        sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
        diffs_s = sorted(diffs)
        q25 = diffs_s[int(0.25 * (len(diffs_s) - 1))]
        q75 = diffs_s[int(0.75 * (len(diffs_s) - 1))]
        ccn_ba_summary["lizard_by_language"][lg] = {
            "n_matched": len(diffs),
            "mean_diff": round(md, 4),
            "sd_diff": round(sd, 4),
            "loa_low": round(md - 1.96 * sd, 4),
            "loa_high": round(md + 1.96 * sd, 4),
            "median_diff": round(statistics.median(diffs), 4),
            "iqr_diff": [q25, q75],
            "exact_match_rate": round(sum(1 for d in diffs if d == 0) / len(diffs), 6),
            "pct_rl_gt_bl": round(sum(1 for d in diffs if d > 0) / len(diffs), 6),
            "pct_rl_lt_bl": round(sum(1 for d in diffs if d < 0) / len(diffs), 6),
            "mae": round(sum(abs(d) for d in diffs) / len(diffs), 4),
        }
    if all_liz_diffs:
        md = statistics.mean(all_liz_diffs)
        sd = statistics.stdev(all_liz_diffs)
        ccn_ba_summary["lizard_overall"] = {
            "n_matched": len(all_liz_diffs),
            "mean_diff": round(md, 4),
            "sd_diff": round(sd, 4),
            "loa_low": round(md - 1.96 * sd, 4),
            "loa_high": round(md + 1.96 * sd, 4),
            "exact_match_rate": round(sum(1 for d in all_liz_diffs if d == 0) / len(all_liz_diffs), 6),
            "pct_rl_gt_bl": round(sum(1 for d in all_liz_diffs if d > 0) / len(all_liz_diffs), 6),
            "pct_rl_lt_bl": round(sum(1 for d in all_liz_diffs if d < 0) / len(all_liz_diffs), 6),
            "mae": round(sum(abs(d) for d in all_liz_diffs) / len(all_liz_diffs), 4),
        }
    if ccn_diffs_radon:
        md = statistics.mean(ccn_diffs_radon)
        sd = statistics.stdev(ccn_diffs_radon)
        ccn_ba_summary["radon_python_dev"] = {
            "n_matched": len(ccn_diffs_radon),
            "mean_diff": round(md, 4),
            "sd_diff": round(sd, 4),
            "loa_low": round(md - 1.96 * sd, 4),
            "loa_high": round(md + 1.96 * sd, 4),
            "exact_match_rate": round(sum(1 for d in ccn_diffs_radon if d == 0) / len(ccn_diffs_radon), 6),
            "pct_rl_gt_bl": round(sum(1 for d in ccn_diffs_radon if d > 0) / len(ccn_diffs_radon), 6),
            "pct_rl_lt_bl": round(sum(1 for d in ccn_diffs_radon if d < 0) / len(ccn_diffs_radon), 6),
            "mae": round(sum(abs(d) for d in ccn_diffs_radon) / len(ccn_diffs_radon), 4),
        }

    # Aggregate call comparisons across dev repos
    call_cmp_agg: Counter[str] = Counter()
    for row in call_cmp_per_repo:
        call_cmp_agg.update(row["breakdown"])

    out = {
        "metadata": {
            **stamp,
            "exploratory": True,
            "post_hoc": True,
            "eval_role_filter": "dev",
            "repos_count": len(devs),
            "repos": [str(r["name"]) for r in devs],
        },
        "symbols_pairwise_dev": sym_per_repo,
        "ctags_raw_kinds_by_lang": {k: dict(sorted(v.items(), key=lambda kv: -kv[1])) for k, v in sorted(ctags_raw_kinds_by_lang.items())},
        "repolens_raw_kinds_by_lang": {k: dict(sorted(v.items(), key=lambda kv: -kv[1])) for k, v in sorted(rl_raw_kinds_by_lang.items())},
        "output_volume_dev": vol_per_repo,
        "stage_timings_dev": stage_timings_per_repo,
        "call_comparison_native_vs_naive_dev": {
            "aggregate": dict(sorted(call_cmp_agg.items())),
            "per_repo": call_cmp_per_repo,
        },
        "call_comparison_native_vs_pycg_dev": pycg_vs_native,
        "ranking_agreement_static_file_ppr_dev": rank_static_per_repo,
        "ranking_agreement_queries_dev": rank_query_per_repo,
        "complexity_bland_altman_dev": {
            "summary": ccn_ba_summary,
            "per_repo": ccn_ba_per_repo,
        },
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

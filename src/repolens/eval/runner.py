"""Task H evaluation harness: automated comparisons, incremental, robustness, and orchestration."""

from __future__ import annotations

import csv
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from repolens.config import IndexConfig
from repolens.eval.corpus import load_manifest_roles
from repolens.eval.metadata import build_reproducibility_stamp
from repolens.eval.metrics import (
    score_human_gold_jsonl,
    spearman_rank_corr,
)
from repolens.eval.micro import run_eval_pycg_micro
from repolens.eval.sample_viewer import generate_blind_sample
from repolens.eval.tools.aider_wrapper import detect_aider_ppr, run_aider_style_repomap
from repolens.eval.tools.common import (
    NormalizedComplexity,
    NormalizedSymbol,
    collect_repolens_file_list,
    measure_subprocess,
)
from repolens.eval.tools.ctags_wrapper import run_ctags_symbols
from repolens.eval.tools.lizard_wrapper import run_lizard_complexity
from repolens.eval.tools.pycg_wrapper import detect_pycg_availability, run_pycg_callgraph
from repolens.eval.tools.radon_wrapper import run_radon_complexity
from repolens.eval.tools.ripgrep_wrapper import run_ripgrep_symbols
from repolens.eval.tools.ts_defs_wrapper import run_ts_defs_subprocess
from repolens.graph.enums import EdgeKind, NodeKind
from repolens.graph.ir import GraphIR
from repolens.pipeline import IndexRunResult, index_codebase
from repolens.store import SQLiteStore
from repolens.store.degrade import degrade_snapshot_edges


def _select_repo_entries(
    manifest_path: Path,
    repos_dir: Path,
    *,
    stage: str = "dev",
    repos: list[str] | None = None,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Select corpus entries enforcing dev/held-out split boundary."""
    if stage not in ("dev", "heldout", "all"):
        raise ValueError(f"Invalid eval stage '{stage}'; expected dev, heldout, or all")
    roles = load_manifest_roles(manifest_path)
    entries: list[dict[str, Any]] = yaml.safe_load(manifest_path.read_text(encoding="utf-8")).get(
        "repos", []
    )
    selected: list[dict[str, Any]] = []
    wanted = set(repos) if repos else None
    for e in entries:
        name = str(e["name"])
        role = roles.get(name, str(e.get("eval_role", "dev")))
        if stage == "dev" and role != "dev":
            continue
        if stage == "heldout" and role != "heldout":
            continue
        if wanted is not None and name not in wanted:
            continue
        if (repos_dir / name).is_dir():
            item = dict(e)
            item["eval_role"] = role
            selected.append(item)
    if limit is not None:
        selected = selected[:limit]
    return selected


def _load_or_index_repo(
    repo_path: Path,
    cache_root: Path,
    *,
    providers: tuple[str, ...] = ("native", "naive_name"),
    jobs: str = "auto",
) -> tuple[GraphIR, dict[str, Any], Path]:
    """Load cached evaluation graph DB if present for fast multi-task runs, else index once."""
    repo_out = cache_root / repo_path.name
    db_path = repo_out / "repolens.db"
    rep_path = repo_out / "run_report.json"
    if db_path.is_file() and rep_path.is_file():
        with SQLiteStore(db_path) as store:
            graph = store.load_graph()
        report = json.loads(rep_path.read_text(encoding="utf-8"))
        return (graph, report, db_path)

    parsed_jobs = 0 if jobs == "auto" else max(1, int(jobs))
    res: IndexRunResult = index_codebase(
        IndexConfig(
            target_path=repo_path,
            out_dir=repo_out,
            providers=providers,
            jobs=parsed_jobs,
        )
    )
    return (res.graph, res.report, res.db_path)


def _match_symbol_sets(
    repolens_syms: list[tuple[str, str, int]],
    other_syms: list[NormalizedSymbol],
    *,
    line_tolerance: int = 3,
) -> dict[str, Any]:
    """Match (file_path, name, start_line) sets within +/- line_tolerance lines."""
    other_by_key: dict[tuple[str, str], list[int]] = {}
    for s in other_syms:
        other_by_key.setdefault((s.file_path, s.name), []).append(s.start_line)

    rl_by_key: dict[tuple[str, str], list[int]] = {}
    for fp, nm, ln in repolens_syms:
        rl_by_key.setdefault((fp, nm), []).append(ln)

    matched = 0
    for (fp, nm), lns in rl_by_key.items():
        o_lns = other_by_key.get((fp, nm), [])
        for ln in lns:
            if any(abs(ln - oln) <= line_tolerance for oln in o_lns):
                matched += 1

    rl_total = len(repolens_syms)
    other_total = len(other_syms)
    return {
        "repolens_count": rl_total,
        "baseline_count": other_total,
        "matched_count": matched,
        "repolens_coverage_of_baseline": round(matched / other_total, 6) if other_total else 0.0,
        "baseline_coverage_of_repolens": round(matched / rl_total, 6) if rl_total else 0.0,
    }


def run_eval_symbols(
    *,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_symbols.json"),
    graph_cache_dir: Path | None = None,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Task H2a: Symbol parity evaluation vs Universal Ctags, tree-sitter tags, and ripgrep."""
    entries = _select_repo_entries(manifest, repos_dir, stage=stage, limit=limit)
    tmp_own: Path | None = None
    if graph_cache_dir is None:
        tmp_own = Path(tempfile.mkdtemp(prefix="rl_ev_sym_"))
        graph_cache_dir = tmp_own

    try:
        per_repo: list[dict[str, Any]] = []
        agg_tools: dict[str, dict[str, int]] = {}
        by_lang_tool: dict[tuple[str, str], dict[str, int]] = {}

        for entry in entries:
            rname = str(entry["name"])
            lang = str(entry["primary_language"])
            rdir = (repos_dir / rname).resolve()
            graph, _rep, _ = _load_or_index_repo(rdir, graph_cache_dir)
            files_by_id = {f.id: f for f in graph.files}
            file_list = collect_repolens_file_list(rdir)

            rl_syms: list[tuple[str, str, int]] = []
            for n in graph.nodes:
                if n.kind in (NodeKind.CLASS, NodeKind.FUNCTION) and n.file_id in files_by_id:
                    rl_syms.append(
                        (files_by_id[n.file_id].repo_rel_path, n.name, n.start_line or 1)
                    )

            ctags_s, _, ct_av = run_ctags_symbols(rdir, file_list)
            ts_s, _, ts_av = run_ts_defs_subprocess(rdir, file_list)
            rg_s, _, rg_av = run_ripgrep_symbols(rdir, file_list)

            tool_candidates: list[tuple[str, bool, list[NormalizedSymbol]]] = [
                ("ctags", ct_av.available, ctags_s),
                ("tree_sitter_tags", ts_av.available, ts_s),
                ("ripgrep", rg_av.available, rg_s),
            ]
            if lang == "python":
                import ast as _ast

                py_syms: list[NormalizedSymbol] = []
                for rel in file_list:
                    if not rel.endswith(".py"):
                        continue
                    fp = rdir / rel
                    try:
                        tree = _ast.parse(fp.read_text(encoding="utf-8", errors="replace"))
                    except Exception:
                        continue
                    for node in _ast.walk(tree):
                        if isinstance(node, _ast.ClassDef):
                            py_syms.append(
                                NormalizedSymbol(
                                    tool="python_ast_oracle",
                                    file_path=rel,
                                    name=node.name,
                                    kind="class",
                                    start_line=int(node.lineno),
                                )
                            )
                        elif isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef)):
                            py_syms.append(
                                NormalizedSymbol(
                                    tool="python_ast_oracle",
                                    file_path=rel,
                                    name=node.name,
                                    kind="function",
                                    start_line=int(node.lineno),
                                )
                            )
                tool_candidates.append(("python_ast_oracle", True, py_syms))

            tool_results: dict[str, dict[str, Any]] = {}
            for tname, av, syms in tool_candidates:
                if not av:
                    tool_results[tname] = {"available": False}
                    continue
                m = _match_symbol_sets(rl_syms, syms)
                tool_results[tname] = {"available": True, **m}
                b = agg_tools.setdefault(tname, {"rl": 0, "other": 0, "matched": 0})
                b["rl"] += m["repolens_count"]
                b["other"] += m["baseline_count"]
                b["matched"] += m["matched_count"]

                lb = by_lang_tool.setdefault((lang, tname), {"rl": 0, "other": 0, "matched": 0})
                lb["rl"] += m["repolens_count"]
                lb["other"] += m["baseline_count"]
                lb["matched"] += m["matched_count"]

            per_repo.append({"repo": rname, "language": lang, "tools": tool_results})

        summary_tools = {
            t: {
                **v,
                "repolens_coverage_of_baseline": round(v["matched"] / v["other"], 6)
                if v["other"]
                else 0.0,
                "baseline_coverage_of_repolens": round(v["matched"] / v["rl"], 6)
                if v["rl"]
                else 0.0,
            }
            for t, v in sorted(agg_tools.items())
        }
        summary_by_lang = {
            f"{lg}:{tn}": {
                **v,
                "repolens_coverage_of_baseline": round(v["matched"] / v["other"], 6)
                if v["other"]
                else 0.0,
                "baseline_coverage_of_repolens": round(v["matched"] / v["rl"], 6)
                if v["rl"]
                else 0.0,
            }
            for (lg, tn), v in sorted(by_lang_tool.items())
        }
        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "stage": stage,
            "repos_evaluated": len(per_repo),
            "summary_tools": summary_tools,
            "summary_by_language_tool": summary_by_lang,
            "per_repo": per_repo,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        if tmp_own is not None:
            shutil.rmtree(tmp_own, ignore_errors=True)


def _match_complexity(
    graph: GraphIR,
    other_rows: list[NormalizedComplexity],
) -> tuple[list[int], list[int], list[dict[str, Any]]]:
    files_by_id = {f.id: f for f in graph.files}
    nodes_by_id = {n.id: n for n in graph.nodes}
    rl_by_file_line: dict[str, list[tuple[int, int, str, int, int, dict[str, int]]]] = {}
    for fm in graph.function_metrics:
        node = nodes_by_id.get(fm.node_id)
        if node is None or node.file_id not in files_by_id:
            continue
        frec = files_by_id[node.file_id]
        s_ln = node.start_line or 1
        e_ln = max(s_ln, node.end_line or s_ln)
        rl_by_file_line.setdefault(frec.repo_rel_path, []).append(
            (s_ln, e_ln, node.name, fm.cyclomatic, fm.loc_code, fm.decision_points)
        )

    xs: list[int] = []
    ys: list[int] = []
    divergences: list[dict[str, Any]] = []
    for row in other_rows:
        candidates = rl_by_file_line.get(row.file_path, [])
        short_fn = row.function_name.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
        best: tuple[int, int, str, int, int, dict[str, int]] | None = None
        # Prefer exact name match spanning row.start_line (handles multi-line decorators)
        name_hits = [
            c
            for c in candidates
            if (c[2] == row.function_name or c[2] == short_fn)
            and (c[0] - 2 <= row.start_line <= c[1])
        ]
        if name_hits:
            best = min(name_hits, key=lambda c: (abs(c[0] - row.start_line), c[1] - c[0]))
        else:
            # Strict line fallback when anonymous/lambdas differ by name
            line_hits = [c for c in candidates if abs(c[0] - row.start_line) <= 2]
            if line_hits:
                best = min(line_hits, key=lambda c: abs(c[0] - row.start_line))
        if best is not None:
            xs.append(best[3])
            ys.append(row.cyclomatic)
            if best[3] != row.cyclomatic and len(divergences) < 100:
                divergences.append(
                    {
                        "file": row.file_path,
                        "line": row.start_line,
                        "function": best[2],
                        "repolens_ccn": best[3],
                        "baseline_ccn": row.cyclomatic,
                        "tool": row.tool,
                        "decision_points": best[5],
                    }
                )
    return (xs, ys, divergences)


def run_eval_complexity(
    *,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_complexity.json"),
    graph_cache_dir: Path | None = None,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Task H2d: Validate per-function cyclomatic complexity vs Radon (Py) & Lizard (polyglot)."""
    entries = _select_repo_entries(manifest, repos_dir, stage=stage, limit=limit)
    tmp_own: Path | None = None
    if graph_cache_dir is None:
        tmp_own = Path(tempfile.mkdtemp(prefix="rl_ev_ccn_"))
        graph_cache_dir = tmp_own

    try:
        agg_pairs: dict[str, tuple[list[int], list[int]]] = {
            "lizard": ([], []),
            "radon": ([], []),
        }
        by_lang_lizard: dict[str, tuple[list[int], list[int]]] = {}
        per_repo: list[dict[str, Any]] = []
        sample_divs: list[dict[str, Any]] = []

        for entry in entries:
            rname = str(entry["name"])
            lang = str(entry["primary_language"])
            rdir = (repos_dir / rname).resolve()
            graph, _rep, _ = _load_or_index_repo(rdir, graph_cache_dir)
            file_list = collect_repolens_file_list(rdir)

            repo_entry: dict[str, Any] = {"repo": rname, "language": lang, "tools": {}}
            liz_rows, _, liz_av = run_lizard_complexity(rdir, file_list)
            if liz_av.available:
                xs, ys, divs = _match_complexity(graph, liz_rows)
                agg_pairs["lizard"][0].extend(xs)
                agg_pairs["lizard"][1].extend(ys)
                lb = by_lang_lizard.setdefault(lang, ([], []))
                lb[0].extend(xs)
                lb[1].extend(ys)
                sample_divs.extend(divs[:5])
                exact = sum(1 for a, b in zip(xs, ys, strict=True) if a == b)
                mad = sum(abs(a - b) for a, b in zip(xs, ys, strict=True)) / len(xs) if xs else 0.0
                repo_entry["tools"]["lizard"] = {
                    "matched_functions": len(xs),
                    "spearman_rho": spearman_rank_corr(xs, ys),
                    "exact_match_rate": round(exact / len(xs), 6) if xs else 0.0,
                    "mean_abs_diff": round(mad, 4),
                }

            if lang == "python":
                rad_rows, _, rad_av = run_radon_complexity(rdir, file_list)
                if rad_av.available:
                    xs, ys, divs = _match_complexity(graph, rad_rows)
                    agg_pairs["radon"][0].extend(xs)
                    agg_pairs["radon"][1].extend(ys)
                    sample_divs.extend(divs[:5])
                    exact = sum(1 for a, b in zip(xs, ys, strict=True) if a == b)
                    mad = (
                        sum(abs(a - b) for a, b in zip(xs, ys, strict=True)) / len(xs)
                        if xs
                        else 0.0
                    )
                    repo_entry["tools"]["radon"] = {
                        "matched_functions": len(xs),
                        "spearman_rho": spearman_rank_corr(xs, ys),
                        "exact_match_rate": round(exact / len(xs), 6) if xs else 0.0,
                        "mean_abs_diff": round(mad, 4),
                    }
            per_repo.append(repo_entry)

        summary_tools: dict[str, dict[str, Any]] = {}
        for tname, (xs, ys) in agg_pairs.items():
            if not xs:
                continue
            exact = sum(1 for a, b in zip(xs, ys, strict=True) if a == b)
            mad = sum(abs(a - b) for a, b in zip(xs, ys, strict=True)) / len(xs)
            summary_tools[tname] = {
                "matched_functions": len(xs),
                "spearman_rho": spearman_rank_corr(xs, ys),
                "exact_match_rate": round(exact / len(xs), 6),
                "mean_abs_diff": round(mad, 4),
            }
        summary_by_lang = {
            lg: {
                "matched_functions": len(xs),
                "spearman_rho": spearman_rank_corr(xs, ys),
                "exact_match_rate": round(
                    sum(1 for a, b in zip(xs, ys, strict=True) if a == b) / len(xs), 6
                )
                if xs
                else 0.0,
                "mean_abs_diff": round(
                    sum(abs(a - b) for a, b in zip(xs, ys, strict=True)) / len(xs), 4
                )
                if xs
                else 0.0,
            }
            for lg, (xs, ys) in sorted(by_lang_lizard.items())
            if xs
        }

        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "stage": stage,
            "repos_evaluated": len(per_repo),
            "summary_tools": summary_tools,
            "summary_by_language_lizard": summary_by_lang,
            "divergence_examples": sample_divs[:25],
            "per_repo": per_repo,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        if tmp_own is not None:
            shutil.rmtree(tmp_own, ignore_errors=True)


def run_eval_edge_quality(
    *,
    kind: str,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_edges.json"),
    gold_path: Path | None = None,
    graph_cache_dir: Path | None = None,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Summarize Tier-2 edge resolution stats (and score human gold JSONL when provided)."""
    if kind not in ("calls", "imports", "tests"):
        raise ValueError(f"Unsupported edge kind '{kind}'")
    entries = _select_repo_entries(manifest, repos_dir, stage=stage, limit=limit)
    tmp_own: Path | None = None
    if graph_cache_dir is None:
        tmp_own = Path(tempfile.mkdtemp(prefix=f"rl_ev_{kind}_"))
        graph_cache_dir = tmp_own

    target_ekind = {
        "calls": EdgeKind.CALLS,
        "imports": EdgeKind.IMPORTS,
        "tests": EdgeKind.TESTS,
    }[kind]

    try:
        per_repo: list[dict[str, Any]] = []
        by_lang_counts: dict[str, Counter[str]] = {}
        method_counts: Counter[str] = Counter()
        reason_counts: Counter[str] = Counter()
        provider_status_counts: dict[str, Counter[str]] = {
            "native": Counter(),
            "naive_name": Counter(),
        }
        preds_for_gold: dict[str, dict[str, Any]] = {}

        for entry in entries:
            rname = str(entry["name"])
            lang = str(entry["primary_language"])
            rdir = (repos_dir / rname).resolve()
            graph, _rep, _ = _load_or_index_repo(rdir, graph_cache_dir)
            nodes_by_id = {n.id: n for n in graph.nodes}
            edge_map = {e.id: e for e in graph.edges}

            repo_cnt: Counter[str] = Counter()
            for e in graph.edges:
                if e.kind != target_ekind:
                    continue
                src_n = nodes_by_id.get(e.src)
                st = e.status.value
                repo_cnt[st] += 1
                by_lang_counts.setdefault(lang, Counter())[st] += 1
                if e.method:
                    method_counts[e.method] += 1
                if e.reason:
                    reason_counts[e.reason] += 1
                dst_n = nodes_by_id.get(e.dst) if e.dst else None
                cands_q = [
                    nodes_by_id[cid].qualified_name for cid in e.candidates if cid in nodes_by_id
                ]
                import hashlib

                iid = hashlib.sha256(f"{kind}:{rname}:{e.id}".encode()).hexdigest()[:16]
                preds_for_gold[iid] = {
                    "status": st,
                    "dst_qname": dst_n.qualified_name if dst_n else None,
                    "candidate_qnames": cands_q,
                    "src_qname": src_n.qualified_name if src_n else "",
                }

            for r in graph.edge_resolutions:
                ed = edge_map.get(r.edge_id)
                if (
                    ed is not None
                    and ed.kind == target_ekind
                    and r.provider in provider_status_counts
                ):
                    provider_status_counts[r.provider][r.status.value] += 1

            extras = Counter(
                e.kind.value
                for e in graph.edges
                if e.kind in (EdgeKind.IMPLEMENTS, EdgeKind.REFERENCES, EdgeKind.TESTS)
            )
            per_repo.append(
                {
                    "repo": rname,
                    "language": lang,
                    "status_counts": dict(repo_cnt),
                    "extra_edges": dict(extras),
                }
            )

        gold_scores: dict[str, Any] | None = None
        if gold_path is not None and gold_path.is_file():
            gold_scores = score_human_gold_jsonl(gold_path, preds_for_gold, seed=seed)

        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "kind": kind,
            "stage": stage,
            "repos_evaluated": len(per_repo),
            "by_language_status": {k: dict(v) for k, v in sorted(by_lang_counts.items())},
            "method_counts": dict(method_counts.most_common()),
            "reason_counts": dict(reason_counts.most_common()),
            "provider_comparison": {k: dict(v) for k, v in sorted(provider_status_counts.items())},
            "gold_scores": gold_scores,
            "per_repo": per_repo,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        if tmp_own is not None:
            shutil.rmtree(tmp_own, ignore_errors=True)


def run_eval_efficiency(
    *,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_efficiency.json"),
    corpus_stats_csv: Path | None = None,
    repeats: int = 3,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Task H2c + B4: Measure cold/warm latency, peak RSS, DB size, and baselines in subprocess."""
    entries = _select_repo_entries(manifest, repos_dir, stage=stage, limit=limit)
    tmp_root = Path(tempfile.mkdtemp(prefix="rl_ev_eff_"))
    try:
        from repolens.cli import _measure_startup_ms

        startup_ms = _measure_startup_ms()
        repo_rows: list[dict[str, Any]] = []
        stats_rows: list[dict[str, Any]] = []

        for idx_e, entry in enumerate(entries, start=1):
            rname = str(entry["name"])
            lang = str(entry["primary_language"])
            role = str(entry.get("eval_role", "dev"))
            rdir = (repos_dir / rname).resolve()
            print(f"[efficiency {idx_e}/{len(entries)}] {rname} ({lang})", flush=True)

            # RepoLens Phase 2 (`native` + `auto` jobs) in clean subprocess x `repeats`
            walls: list[float] = []
            rss_vals: list[int] = []
            reports: list[dict[str, Any]] = []
            for r_idx in range(1, repeats + 1):
                ro = tmp_root / f"{rname}_p2_{r_idx}"
                cmd = [
                    sys.executable,
                    "-m",
                    "repolens.cli",
                    "index",
                    str(rdir),
                    "--out",
                    str(ro),
                    "--providers",
                    "native",
                    "--jobs",
                    "auto",
                ]
                sub = measure_subprocess(cmd, timeout_sec=300.0)
                if sub.returncode != 0:
                    break
                rep_f = ro / "run_report.json"
                rep = json.loads(rep_f.read_text(encoding="utf-8"))
                reports.append(rep)
                walls.append(float(rep["timings_ms"]["total"]))
                rss_vals.append(max(sub.peak_rss_bytes, int(rep.get("peak_rss_bytes", 0))))
                shutil.rmtree(ro, ignore_errors=True)

            if len(reports) != repeats:
                continue
            last = reports[-1]
            warm_walls = walls[1:] if len(walls) > 1 else walls

            # Single subprocess Phase 1 (`providers==""`) baseline for Phase 1 vs 2 overhead
            p1_out = tmp_root / f"{rname}_p1"
            p1_sub = measure_subprocess(
                [
                    sys.executable,
                    "-m",
                    "repolens.cli",
                    "index",
                    str(rdir),
                    "--out",
                    str(p1_out),
                    "--providers",
                    "",
                ],
                timeout_sec=300.0,
            )
            p1_wall = 0.0
            p1_db_bytes = 0
            p1_rss = 0
            if p1_sub.returncode == 0 and (p1_out / "run_report.json").is_file():
                p1_rep = json.loads((p1_out / "run_report.json").read_text(encoding="utf-8"))
                p1_wall = float(p1_rep["timings_ms"]["total"])
                p1_db_bytes = int(p1_rep.get("db_size_bytes", 0))
                p1_rss = max(p1_sub.peak_rss_bytes, int(p1_rep.get("peak_rss_bytes", 0)))
            shutil.rmtree(p1_out, ignore_errors=True)

            # Baseline tool timings on identical RepoLens file list
            file_list = collect_repolens_file_list(rdir)
            baselines: dict[str, dict[str, Any]] = {}
            from collections.abc import Callable

            base_runners: list[tuple[str, Callable[[Path, list[str]], tuple[Any, Any, Any]]]] = [
                ("ripgrep", run_ripgrep_symbols),
                ("ctags", run_ctags_symbols),
                ("tree_sitter_tags", run_ts_defs_subprocess),
                ("lizard", run_lizard_complexity),
            ]
            for bname, fn in base_runners:
                try:
                    items, st, av = fn(rdir, file_list)
                    if av.available and st is not None:
                        baselines[bname] = {
                            "available": True,
                            "wall_ms": st.wall_ms,
                            "peak_rss_bytes": st.peak_rss_bytes,
                            "items_count": len(items),
                        }
                    else:
                        baselines[bname] = {"available": False}
                except Exception as exc:
                    baselines[bname] = {"available": False, "error": str(exc)}

            if lang == "python":
                try:
                    ritems, rst, rav = run_radon_complexity(rdir, file_list)
                    if rav.available and rst is not None:
                        baselines["radon"] = {
                            "available": True,
                            "wall_ms": rst.wall_ms,
                            "peak_rss_bytes": rst.peak_rss_bytes,
                            "items_count": len(ritems),
                        }
                except Exception as exc:
                    baselines["radon"] = {"available": False, "error": str(exc)}

                if detect_pycg_availability().available:
                    try:
                        pitems, pst, pav = run_pycg_callgraph(rdir, file_list, timeout_sec=60.0)
                        if pav.available and pst is not None and pst.returncode == 0:
                            baselines["pycg"] = {
                                "available": True,
                                "wall_ms": pst.wall_ms,
                                "peak_rss_bytes": pst.peak_rss_bytes,
                                "items_count": len(pitems),
                            }
                        else:
                            baselines["pycg"] = {
                                "available": True,
                                "failed": True,
                                "wall_ms": pst.wall_ms if pst else 0.0,
                            }
                    except Exception as exc:
                        baselines["pycg"] = {"available": True, "failed": True, "error": str(exc)}

            if detect_aider_ppr().available and len(file_list) <= 2500:
                ares = run_aider_style_repomap(rdir, file_list)
                baselines["aider_style"] = {
                    "available": True,
                    "wall_ms": ares.wall_ms,
                    "items_count": len(ares.ranked_symbols),
                }

            kloc = max(0.001, int(last["loc"]["total"]) / 1000.0)
            db_bytes = int(last["db_size_bytes"])
            edge_cnts = last.get("edge_status_counts", {})
            c_calls = int(last.get("edges_by_kind", {}).get("calls", 0))
            res_calls = int(edge_cnts.get("resolved", 0))
            med_wall_ms = round(statistics.median(walls), 3)
            pg_vals = [
                float(r["timings_ms"].get("ingest", 0.0))
                + float(r["timings_ms"].get("parse", 0.0))
                + float(r["timings_ms"].get("graph_build", 0.0))
                for r in reports
            ]
            med_parse_graph_ms = round(statistics.median(pg_vals), 3) if pg_vals else med_wall_ms
            nbk = last.get("nodes_by_kind", {})
            defs_cnt = int(nbk.get("class", 0)) + int(nbk.get("function", 0))
            edges_cnt = int(last["edges_count"])
            rec = {
                "repo": rname,
                "language": lang,
                "eval_role": role,
                "files_seen": last["files_seen"],
                "files_parsed": last["files_parsed"],
                "files_partial": last["files_partial"],
                "coverage_all": last.get("coverage_all", last.get("coverage")),
                "coverage_code": last.get("coverage_code", last.get("coverage")),
                "clean_parse_rate": last.get(
                    "clean_parse_rate", last.get("coverage_code", last.get("coverage"))
                ),
                "loc_total": last["loc"]["total"],
                "loc_code": last["loc"]["code"],
                "nodes_count": last["nodes_count"],
                "definitions_count": defs_cnt,
                "edges_count": edges_cnt,
                "calls_total": c_calls,
                "resolved_edges": res_calls,
                "startup_ms": startup_ms,
                "cold_wall_ms": round(walls[0], 3),
                "warm_median_wall_ms": round(statistics.median(warm_walls), 3),
                "median_wall_ms": med_wall_ms,
                "parse_graph_ms": med_parse_graph_ms,
                "definitions_per_sec": round(defs_cnt / max(0.001, med_parse_graph_ms / 1000.0), 1),
                "edges_per_sec": round(edges_cnt / max(0.001, med_wall_ms / 1000.0), 1),
                "phase1_wall_ms": round(p1_wall, 3),
                "phase1_peak_rss_bytes": p1_rss,
                "peak_rss_bytes": int(statistics.median(rss_vals)),
                "db_size_bytes": db_bytes,
                "phase1_db_size_bytes": p1_db_bytes,
                "phase1_kb_per_kloc": round((p1_db_bytes / 1024.0) / kloc, 2),
                "kb_per_kloc": round((db_bytes / 1024.0) / kloc, 2),
                "median_kloc_per_sec": round(
                    statistics.median(float(r["throughput"]["kloc_per_sec"]) for r in reports), 3
                ),
                "baselines": baselines,
            }
            repo_rows.append(rec)
            stats_rows.append({k: v for k, v in rec.items() if k != "baselines"})

        if corpus_stats_csv is not None and stats_rows:
            corpus_stats_csv.parent.mkdir(parents=True, exist_ok=True)
            with corpus_stats_csv.open("w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(stats_rows[0].keys()))
                writer.writeheader()
                writer.writerows(stats_rows)

        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "stage": stage,
            "startup_ms": startup_ms,
            "repeats": repeats,
            "repos_evaluated": len(repo_rows),
            "per_repo": repo_rows,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def run_eval_incremental(
    *,
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_incremental.json"),
    dev_repos: tuple[str, ...] = ("click", "chi", "doctest"),
    commits: int = 20,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Task F2 + H2e: Incremental cache speedup & hash equivalence across dev git history."""
    roles = load_manifest_roles(manifest)
    for rname in dev_repos:
        if roles.get(rname) != "dev":
            raise ValueError(f"Incremental eval forbidden on non-dev repo '{rname}'")

    tmp_root = Path(tempfile.mkdtemp(prefix="rl_ev_incr_"))
    git_results: list[dict[str, Any]] = []
    synth_results: list[dict[str, Any]] = []

    try:
        for rname in dev_repos:
            rdir = (repos_dir / rname).resolve()
            log_proc = subprocess.run(
                ["git", "rev-list", "--first-parent", f"-n{commits}", "HEAD"],
                cwd=str(rdir),
                capture_output=True,
                text=True,
                check=False,
            )
            shas = [s.strip() for s in reversed(log_proc.stdout.splitlines()) if s.strip()]
            if len(shas) < 2:
                continue

            wt_dir = tmp_root / f"wt_{rname}"
            cache_out = tmp_root / f"cache_{rname}"
            subprocess.run(
                ["git", "worktree", "add", "--detach", str(wt_dir), shas[0]],
                cwd=str(rdir),
                capture_output=True,
                check=True,
            )
            try:
                all_hash_ok = True
                step_rows: list[dict[str, Any]] = []
                for idx, sha in enumerate(shas):
                    subprocess.run(
                        ["git", "checkout", "--force", sha],
                        cwd=str(wt_dir),
                        capture_output=True,
                        check=True,
                    )
                    t0 = time.perf_counter_ns()
                    inc_res = index_codebase(
                        IndexConfig(
                            target_path=wt_dir,
                            out_dir=cache_out,
                            incremental=True,
                            providers=("native",),
                        )
                    )
                    inc_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
                    # Verify full clean hash matches on step 0, mid, and last (plus spot checks)
                    full_ms: float | None = None
                    if idx in (0, len(shas) // 2, len(shas) - 1) or idx % 5 == 0:
                        full_out = tmp_root / f"full_{rname}_{idx}"
                        t1 = time.perf_counter_ns()
                        full_res = index_codebase(
                            IndexConfig(
                                target_path=wt_dir,
                                out_dir=full_out,
                                incremental=False,
                                providers=("native",),
                            )
                        )
                        full_ms = (time.perf_counter_ns() - t1) / 1_000_000.0
                        if full_res.graph.snapshot.graph_hash != inc_res.graph.snapshot.graph_hash:
                            all_hash_ok = False
                        shutil.rmtree(full_out, ignore_errors=True)
                    tm = inc_res.report["timings_ms"]
                    step_rows.append(
                        {
                            "step": idx,
                            "sha": sha[:10],
                            "incr_wall_ms": round(inc_ms, 2),
                            "full_wall_ms": round(full_ms, 2) if full_ms is not None else None,
                            "cache_hits": inc_res.report["options"]["cache_hits"],
                            "cache_misses": inc_res.report["options"]["cache_misses"],
                            "parse_ms": float(tm.get("parse", 0.0)),
                            "graph_build_ms": float(tm.get("graph_build", 0.0)),
                            "resolve_ms": float(tm.get("resolve", 0.0)),
                            "metrics_ms": float(tm.get("metrics", 0.0)),
                            "store_write_ms": float(tm.get("store_write", 0.0)),
                        }
                    )
                warm_steps = step_rows[1:]
                med_inc = statistics.median(r["incr_wall_ms"] for r in warm_steps)
                full_samples = [r["full_wall_ms"] for r in step_rows if r["full_wall_ms"]]
                med_full = (
                    statistics.median(full_samples)
                    if full_samples
                    else step_rows[0]["incr_wall_ms"]
                )
                git_results.append(
                    {
                        "repo": rname,
                        "commits_tested": len(step_rows),
                        "all_graph_hashes_identical": all_hash_ok,
                        "median_incr_wall_ms": round(med_inc, 2),
                        "median_full_wall_ms": round(med_full, 2),
                        "median_parse_ms": round(
                            statistics.median(r["parse_ms"] for r in warm_steps), 2
                        ),
                        "median_resolve_ms": round(
                            statistics.median(r["resolve_ms"] for r in warm_steps), 2
                        ),
                        "median_metrics_ms": round(
                            statistics.median(r["metrics_ms"] for r in warm_steps), 2
                        ),
                        "median_store_write_ms": round(
                            statistics.median(r["store_write_ms"] for r in warm_steps), 2
                        ),
                        "speedup_ratio": round(med_full / max(1.0, med_inc), 3),
                        "steps": step_rows,
                    }
                )
            finally:
                subprocess.run(
                    ["git", "worktree", "remove", "--force", str(wt_dir)],
                    cwd=str(rdir),
                    capture_output=True,
                    check=False,
                )

        # Synthetic perturbation benchmark (0%, 1 file, 1%, 10%) on click
        click_src = repos_dir / "click"
        if click_src.is_dir():
            syn_dir = tmp_root / "syn_click"
            shutil.copytree(
                click_src,
                syn_dir,
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns(".git"),
            )
            syn_cache = tmp_root / "syn_click_out"
            base = index_codebase(
                IndexConfig(target_path=syn_dir, out_dir=syn_cache, incremental=True)
            )
            full_base_ms = float(base.report["timings_ms"]["total"])
            py_files = sorted(p for p in syn_dir.rglob("*.py") if ".git" not in p.parts)
            for label, frac in [
                ("0pct_noop", 0.0),
                ("1_file", -1.0),
                ("1pct", 0.01),
                ("10pct", 0.10),
            ]:
                n_touch = (
                    0 if frac == 0.0 else (1 if frac < 0 else max(1, round(len(py_files) * frac)))
                )
                for p in py_files[:n_touch]:
                    p.write_text(
                        p.read_text(encoding="utf-8") + f"\n# touch {label}\n", encoding="utf-8"
                    )
                res = index_codebase(
                    IndexConfig(target_path=syn_dir, out_dir=syn_cache, incremental=True)
                )
                # Verify hash equivalence vs clean full
                f_out = tmp_root / f"syn_full_{label}"
                f_res = index_codebase(
                    IndexConfig(target_path=syn_dir, out_dir=f_out, incremental=False)
                )
                shutil.rmtree(f_out, ignore_errors=True)
                synth_results.append(
                    {
                        "scenario": label,
                        "touched_files": n_touch,
                        "incr_wall_ms": res.report["timings_ms"]["total"],
                        "full_wall_ms": f_res.report["timings_ms"]["total"],
                        "baseline_cold_ms": full_base_ms,
                        "cache_hits": res.report["options"]["cache_hits"],
                        "cache_misses": res.report["options"]["cache_misses"],
                        "hash_match": res.graph.snapshot.graph_hash
                        == f_res.graph.snapshot.graph_hash,
                    }
                )

        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "git_history_results": git_results,
            "synthetic_results": synth_results,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)


def _graph_file_pagerank(
    graph: GraphIR, allowed_edge_ids: set[str] | None = None
) -> dict[str, float]:
    import networkx as nx  # type: ignore[import-untyped]

    nodes_by_id = {n.id: n for n in graph.nodes}
    g: nx.DiGraph[str] = nx.DiGraph()
    for f in graph.files:
        g.add_node(f.repo_rel_path)
    for e in graph.edges:
        if allowed_edge_ids is not None and e.id not in allowed_edge_ids:
            continue
        if e.kind not in (EdgeKind.CALLS, EdgeKind.IMPORTS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS):
            continue
        if e.dst is None:
            continue
        sn = nodes_by_id.get(e.src)
        dn = nodes_by_id.get(e.dst)
        if sn and dn and sn.file_id and dn.file_id:
            sf = next((f.repo_rel_path for f in graph.files if f.id == sn.file_id), None)
            df = next((f.repo_rel_path for f in graph.files if f.id == dn.file_id), None)
            if sf and df and sf != df:
                g.add_edge(sf, df)
    if g.number_of_nodes() == 0:
        return {}
    return {str(k): float(v) for k, v in nx.pagerank(g).items()}


def run_eval_robustness(
    *,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    out_path: Path = Path("results/phase2/raw/eval_robustness.json"),
    partial_csv: Path = Path("results/phase2/partial_parse_analysis.csv"),
    graph_cache_dir: Path | None = None,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Task H2f: Degradation curves (10/25/50% edge drop) + partial-parse recovery summary."""
    entries = _select_repo_entries(manifest, repos_dir, stage=stage, limit=limit)
    tmp_own: Path | None = None
    if graph_cache_dir is None:
        tmp_own = Path(tempfile.mkdtemp(prefix="rl_ev_rob_"))
        graph_cache_dir = tmp_own

    try:
        degradation_rows: list[dict[str, Any]] = []
        for entry in entries[:6]:  # Bounded crisp sample from selected split
            rname = str(entry["name"])
            rdir = (repos_dir / rname).resolve()
            graph, _rep, db_path = _load_or_index_repo(rdir, graph_cache_dir)
            base_pr = _graph_file_pagerank(graph)
            files_sorted = sorted(base_pr.keys())
            base_vec = [base_pr[f] for f in files_sorted]

            for drop_pct in (0.10, 0.25, 0.50):
                for mode in ("random", "by_kind", "by_status"):
                    info = degrade_snapshot_edges(
                        db_path,
                        drop=drop_pct,
                        seed=seed,
                        mode=mode,
                        out_view=f"deg_{int(drop_pct * 100)}_{mode}",
                    )
                    with SQLiteStore(db_path) as store:
                        rows = store.connection.execute(
                            f"SELECT edge_id FROM degraded_deg_{int(drop_pct * 100)}_{mode}"
                        ).fetchall()
                    kept_ids = {str(r[0]) for r in rows}
                    deg_pr = _graph_file_pagerank(graph, allowed_edge_ids=kept_ids)
                    deg_vec = [deg_pr.get(f, 0.0) for f in files_sorted]
                    rho = spearman_rank_corr(base_vec, deg_vec)
                    degradation_rows.append(
                        {
                            "repo": rname,
                            "drop_pct": drop_pct,
                            "mode": mode,
                            "surviving_edges": info["surviving_edges"],
                            "total_edges": info["original_edges"],
                            "pagerank_spearman_rho": rho,
                        }
                    )

        partial_summary: dict[str, dict[str, int]] = {}
        if partial_csv.is_file():
            with partial_csv.open("r", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    lang = row.get("language", "unknown")
                    cause = row.get("cause", "unknown")
                    b = partial_summary.setdefault(f"{lang}:{cause}", {"count": 0})
                    b["count"] += 1

        # Aggregated curve by drop_pct + mode
        curve_summary: dict[str, dict[str, float]] = {}
        for drop_pct in (0.10, 0.25, 0.50):
            for mode in ("random", "by_kind", "by_status"):
                sub = [
                    float(r["pagerank_spearman_rho"])
                    for r in degradation_rows
                    if r["drop_pct"] == drop_pct and r["mode"] == mode
                ]
                if sub:
                    curve_summary[f"{int(drop_pct * 100)}pct_{mode}"] = {
                        "mean_pagerank_rho": round(sum(sub) / len(sub), 6),
                        "min_pagerank_rho": round(min(sub), 6),
                    }

        payload = {
            "metadata": build_reproducibility_stamp(seed=seed),
            "stage": stage,
            "curve_summary": curve_summary,
            "degradation_rows": degradation_rows,
            "partial_parse_phase1_causes": partial_summary,
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return payload
    finally:
        if tmp_own is not None:
            shutil.rmtree(tmp_own, ignore_errors=True)


def run_eval_all(
    *,
    stage: str = "dev",
    manifest: Path = Path("corpus/manifest.yaml"),
    repos_dir: Path = Path("corpus/repos"),
    raw_dir: Path = Path("results/phase2/raw"),
    results_dir: Path = Path("results/phase2"),
    repeats: int = 3,
    limit: int | None = None,
    seed: int = 20260101,
) -> dict[str, Any]:
    """Orchestrate all Phase 2 automated evaluations + held-out blind sampling (when final)."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    graph_cache = raw_dir / f".eval_graphs_{stage}"
    graph_cache.mkdir(parents=True, exist_ok=True)
    completed_cleanly = False
    try:
        out_files: dict[str, str] = {}
        sfx = "final" if stage in ("all", "heldout") else "dev"

        sym = run_eval_symbols(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=raw_dir / f"eval_symbols_{sfx}.json",
            graph_cache_dir=graph_cache,
            limit=limit,
            seed=seed,
        )
        out_files["symbols"] = str(raw_dir / f"eval_symbols_{sfx}.json")

        ccn = run_eval_complexity(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=raw_dir / f"eval_complexity_{sfx}.json",
            graph_cache_dir=graph_cache,
            limit=limit,
            seed=seed,
        )
        out_files["complexity"] = str(raw_dir / f"eval_complexity_{sfx}.json")

        for k in ("calls", "imports", "tests"):
            run_eval_edge_quality(
                kind=k,
                stage=stage,
                manifest=manifest,
                repos_dir=repos_dir,
                out_path=raw_dir / f"eval_{k}_{sfx}.json",
                graph_cache_dir=graph_cache,
                limit=limit,
                seed=seed,
            )
            out_files[k] = str(raw_dir / f"eval_{k}_{sfx}.json")

        eff = run_eval_efficiency(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=raw_dir / f"eval_efficiency_{sfx}.json",
            corpus_stats_csv=(results_dir / "corpus_stats.csv")
            if stage == "all"
            else (raw_dir / "corpus_stats_dev.csv"),
            repeats=repeats,
            limit=limit,
            seed=seed,
        )
        out_files["efficiency"] = str(raw_dir / f"eval_efficiency_{sfx}.json")

        rob = run_eval_robustness(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=raw_dir / f"eval_robustness_{sfx}.json",
            graph_cache_dir=graph_cache,
            limit=limit,
            seed=seed,
        )
        out_files["robustness"] = str(raw_dir / f"eval_robustness_{sfx}.json")

        micro = run_eval_pycg_micro(out_path=raw_dir / "eval_pycg_micro.json")
        out_files["pycg_micro"] = str(raw_dir / "eval_pycg_micro.json")

        incr = run_eval_incremental(
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=raw_dir / "eval_incremental.json",
            seed=seed,
        )
        out_files["incremental"] = str(raw_dir / "eval_incremental.json")

        # Generate blind held-out sample packages strictly during `--final` / `stage=="all"`
        if stage in ("all", "heldout"):
            for skind, per_l in [("calls", 15), ("imports", 8), ("tests", 8)]:
                samp = generate_blind_sample(
                    manifest_path=manifest,
                    repos_dir=repos_dir,
                    out_jsonl=results_dir / f"heldout_{skind}_sample.jsonl",
                    kind=skind,
                    seed=seed,
                    per_language=per_l,
                    overlap_fraction=0.25,
                    work_dir=graph_cache,
                )
                out_files[f"sample_{skind}"] = samp["jsonl_path"]

        completed_cleanly = True
        return {
            "stage": stage,
            "outputs": out_files,
            "repos_symbols": sym["repos_evaluated"],
            "repos_complexity": ccn["repos_evaluated"],
            "repos_efficiency": eff["repos_evaluated"],
            "pycg_micro_native_f1": micro["overall"]["native"]["f1"],
            "incremental_repos": len(incr["git_history_results"]),
            "robustness_curves": len(rob["curve_summary"]),
        }
    finally:
        if completed_cleanly:
            shutil.rmtree(graph_cache, ignore_errors=True)

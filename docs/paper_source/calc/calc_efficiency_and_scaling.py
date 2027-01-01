"""Deterministic efficiency, scaling, ratio, Amdahl, and break-even calculations.

Reads only committed raw result files:
  - results/phase2/raw/eval_efficiency_final.json
  - results/phase2/raw/eval_incremental.json
  - results/phase2/raw/f1_jobs_scaling.csv
  - results/phase3/raw/eval_retrieval_efficiency.json
  - results/phase3/raw/feature_views_summary.json
  - results/phase3/raw/task0_audit.json

Writes:
  - docs/paper_source/calc/out/efficiency_and_scaling.json
"""

from __future__ import annotations

import csv
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

from scipy.stats import t as student_t

SEED = 20260101
N_RESAMPLES = 10000
OUT_PATH = Path("docs/paper_source/calc/out/efficiency_and_scaling.json")


def _quantiles(vals: list[float]) -> dict[str, float]:
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return {"n": 0}
    q25 = s[int(0.25 * (n - 1))]
    q75 = s[int(0.75 * (n - 1))]
    return {
        "n": n,
        "median": round(statistics.median(s), 4),
        "q25": round(q25, 4),
        "q75": round(q75, 4),
        "iqr": round(q75 - q25, 4),
        "mean": round(statistics.mean(s), 4),
        "sd": round(statistics.stdev(s), 4) if n > 1 else 0.0,
        "min": round(s[0], 4),
        "max": round(s[-1], 4),
    }


def _bootstrap_median_ci(vals: list[float], *, n_resamples: int = N_RESAMPLES, seed: int = SEED) -> dict[str, float]:
    if not vals:
        return {"median": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0}
    obs = statistics.median(vals)
    if len(vals) == 1:
        return {"median": round(obs, 4), "ci_low": round(obs, 4), "ci_high": round(obs, 4), "n": 1}
    rng = random.Random(seed)
    n = len(vals)
    boots: list[float] = []
    for _ in range(n_resamples):
        sample = [vals[rng.randrange(n)] for _ in range(n)]
        boots.append(statistics.median(sample))
    boots.sort()
    lo = boots[int(0.025 * n_resamples)]
    hi = boots[int(0.975 * n_resamples) - 1]
    return {
        "n": n,
        "median": round(obs, 4),
        "ci_low": round(lo, 4),
        "ci_high": round(hi, 4),
        "q25": round(sorted(vals)[int(0.25 * (n - 1))], 4),
        "q75": round(sorted(vals)[int(0.75 * (n - 1))], 4),
    }


def _ols_log10(xs: list[float], ys: list[float]) -> dict[str, float]:
    pairs = [(math.log10(x), math.log10(y)) for x, y in zip(xs, ys, strict=True) if x > 0 and y > 0]
    n = len(pairs)
    if n < 3:
        return {"n": n}
    lx = [p[0] for p in pairs]
    ly = [p[1] for p in pairs]
    mx = sum(lx) / n
    my = sum(ly) / n
    sxx = sum((x - mx) ** 2 for x in lx)
    syy = sum((y - my) ** 2 for y in ly)
    sxy = sum((x - mx) * (y - my) for x, y in zip(lx, ly, strict=True))
    if sxx <= 0:
        return {"n": n}
    b = sxy / sxx
    a = my - b * mx
    sse = sum((y - (a + b * x)) ** 2 for x, y in zip(lx, ly, strict=True))
    r2 = 1.0 - (sse / syy) if syy > 0 else 1.0
    se_res = math.sqrt(sse / (n - 2))
    se_b = se_res / math.sqrt(sxx)
    t_crit = float(student_t.ppf(0.975, df=n - 2))
    return {
        "n": n,
        "intercept_a": round(a, 5),
        "exponent_b": round(b, 5),
        "b_ci_low": round(b - t_crit * se_b, 5),
        "b_ci_high": round(b + t_crit * se_b, 5),
        "se_b": round(se_b, 5),
        "r2": round(r2, 5),
        "residual_sd_log10": round(se_res, 5),
    }


def main() -> None:
    eff = json.loads(Path("results/phase2/raw/eval_efficiency_final.json").read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = eff["per_repo"]
    ret_eff = json.loads(Path("results/phase3/raw/eval_retrieval_efficiency.json").read_text(encoding="utf-8"))
    incr = json.loads(Path("results/phase2/raw/eval_incremental.json").read_text(encoding="utf-8"))
    f1_jobs = list(csv.DictReader(Path("results/phase2/raw/f1_jobs_scaling.csv").open(encoding="utf-8")))
    audit = json.loads(Path("results/phase3/raw/task0_audit.json").read_text(encoding="utf-8"))
    fv_sum = json.loads(Path("results/phase3/raw/feature_views_summary.json").read_text(encoding="utf-8"))

    # 1. Core RepoLens summaries across 42 repos
    rl_warm = [float(r["warm_median_wall_ms"]) for r in rows]
    rl_med = [float(r["median_wall_ms"]) for r in rows]
    rl_cold = [float(r["cold_wall_ms"]) for r in rows]
    rl_p1 = [float(r["phase1_wall_ms"]) for r in rows if float(r["phase1_wall_ms"]) > 0]
    rl_pg = [float(r["parse_graph_ms"]) for r in rows]
    rl_kloc_s = [float(r["median_kloc_per_sec"]) for r in rows]
    rl_rss_mb = [float(r["peak_rss_bytes"]) / (1024 * 1024) for r in rows]
    rl_p1_rss_mb = [float(r["phase1_peak_rss_bytes"]) / (1024 * 1024) for r in rows if r.get("phase1_peak_rss_bytes")]
    rl_db_mb = [float(r["db_size_bytes"]) / (1024 * 1024) for r in rows]
    rl_kb_kloc = [float(r["kb_per_kloc"]) for r in rows]
    rl_p1_kb_kloc = [float(r["phase1_kb_per_kloc"]) for r in rows if r.get("phase1_kb_per_kloc")]
    rl_defs_s = [float(r["definitions_per_sec"]) for r in rows]
    rl_edges_s = [float(r["edges_per_sec"]) for r in rows]
    cold_warm_ratios = [float(r["cold_wall_ms"]) / max(0.001, float(r["warm_median_wall_ms"])) for r in rows]
    startup_ms = float(eff["startup_ms"])
    startup_fracs = [startup_ms / max(0.001, float(r["median_wall_ms"])) for r in rows]

    # Amdahl-style Phase 1 vs Phase 2 decomposition (from eval_efficiency_final across all 42)
    p1_share = [float(r["phase1_wall_ms"]) / max(0.001, float(r["median_wall_ms"])) for r in rows]
    p2_overhead_ms = [max(0.0, float(r["median_wall_ms"]) - float(r["phase1_wall_ms"])) for r in rows]

    # 2. Baseline tool summaries & matched-pair ratios
    tool_names = sorted({bn for r in rows for bn in r.get("baselines", {})})
    tool_summaries: dict[str, Any] = {}
    matched_ratios: dict[str, Any] = {}

    for bn in tool_names:
        ok_rows = [
            r
            for r in rows
            if bn in r.get("baselines", {})
            and r["baselines"][bn].get("available")
            and not r["baselines"][bn].get("failed")
        ]
        failed_repos = [
            r["repo"]
            for r in rows
            if bn in r.get("baselines", {})
            and r["baselines"][bn].get("available")
            and r["baselines"][bn].get("failed")
        ]
        if not ok_rows:
            continue
        walls = [float(r["baselines"][bn]["wall_ms"]) for r in ok_rows]
        rss = [
            float(r["baselines"][bn]["peak_rss_bytes"]) / (1024 * 1024)
            for r in ok_rows
            if r["baselines"][bn].get("peak_rss_bytes")
        ]
        klocs = [float(r["loc_code"]) / 1000.0 for r in ok_rows]
        tot_klocs = [float(r["loc_total"]) / 1000.0 for r in ok_rows]
        throughputs_code = [k / max(0.001, w / 1000.0) for k, w in zip(klocs, walls, strict=True)]
        throughputs_total = [k / max(0.001, w / 1000.0) for k, w in zip(tot_klocs, walls, strict=True)]
        items_s = [
            float(r["baselines"][bn].get("items_count", 0)) / max(0.001, float(r["baselines"][bn]["wall_ms"]) / 1000.0)
            for r in ok_rows
        ]
        tool_summaries[bn] = {
            "repos_succeeded": len(ok_rows),
            "repos_list": [r["repo"] for r in ok_rows],
            "repos_failed": failed_repos,
            "wall_ms": _quantiles(walls),
            "peak_rss_mb": _quantiles(rss) if rss else {"n": 0},
            "throughput_code_kloc_s": _quantiles(throughputs_code),
            "throughput_total_kloc_s": _quantiles(throughputs_total),
            "items_per_sec": _quantiles(items_s),
        }

        # Ratios vs RepoLens Full (median_wall_ms and warm_median_wall_ms) and Parse+Graph
        ratio_rl_over_bl_full = [
            float(r["median_wall_ms"]) / max(0.001, float(r["baselines"][bn]["wall_ms"]))
            for r in ok_rows
        ]
        ratio_rl_over_bl_warm = [
            float(r["warm_median_wall_ms"]) / max(0.001, float(r["baselines"][bn]["wall_ms"]))
            for r in ok_rows
        ]
        ratio_rl_over_bl_p1 = [
            float(r["phase1_wall_ms"]) / max(0.001, float(r["baselines"][bn]["wall_ms"]))
            for r in ok_rows
        ]
        ratio_rl_over_bl_pg = [
            float(r["parse_graph_ms"]) / max(0.001, float(r["baselines"][bn]["wall_ms"]))
            for r in ok_rows
        ]
        ratio_bl_over_rl_full = [
            float(r["baselines"][bn]["wall_ms"]) / max(0.001, float(r["median_wall_ms"]))
            for r in ok_rows
        ]
        mem_ratios = [
            (float(r["peak_rss_bytes"]) / max(1.0, float(r["baselines"][bn]["peak_rss_bytes"])))
            for r in ok_rows
            if r["baselines"][bn].get("peak_rss_bytes")
        ]
        matched_ratios[bn] = {
            "n_repos": len(ok_rows),
            "rl_full_over_tool": _bootstrap_median_ci(ratio_rl_over_bl_full, seed=SEED + 1),
            "rl_warm_over_tool": _bootstrap_median_ci(ratio_rl_over_bl_warm, seed=SEED + 2),
            "rl_p1_over_tool": _bootstrap_median_ci(ratio_rl_over_bl_p1, seed=SEED + 3),
            "rl_parse_graph_over_tool": _bootstrap_median_ci(ratio_rl_over_bl_pg, seed=SEED + 4),
            "tool_over_rl_full": _bootstrap_median_ci(ratio_bl_over_rl_full, seed=SEED + 5),
            "rl_rss_over_tool": _bootstrap_median_ci(mem_ratios, seed=SEED + 6) if mem_ratios else {"n": 0},
        }

    # 3. Scaling regressions log10(t) = a + b log10(loc_code) and log10(RSS) vs log10(loc_code)
    scaling: dict[str, Any] = {
        "repolens_full_wall_vs_loc_code": _ols_log10([float(r["loc_code"]) for r in rows], rl_med),
        "repolens_warm_wall_vs_loc_code": _ols_log10([float(r["loc_code"]) for r in rows], rl_warm),
        "repolens_p1_wall_vs_loc_code": _ols_log10([float(r["loc_code"]) for r in rows], [float(r["phase1_wall_ms"]) for r in rows]),
        "repolens_rss_vs_loc_code": _ols_log10([float(r["loc_code"]) for r in rows], rl_rss_mb),
    }
    for bn in tool_names:
        ok_rows = [
            r
            for r in rows
            if bn in r.get("baselines", {})
            and r["baselines"][bn].get("available")
            and not r["baselines"][bn].get("failed")
        ]
        if len(ok_rows) >= 3:
            scaling[f"{bn}_wall_vs_loc_code"] = _ols_log10(
                [float(r["loc_code"]) for r in ok_rows],
                [float(r["baselines"][bn]["wall_ms"]) for r in ok_rows],
            )
            rss_rows = [r for r in ok_rows if r["baselines"][bn].get("peak_rss_bytes")]
            if len(rss_rows) >= 3:
                scaling[f"{bn}_rss_vs_loc_code"] = _ols_log10(
                    [float(r["loc_code"]) for r in rss_rows],
                    [float(r["baselines"][bn]["peak_rss_bytes"]) / (1024 * 1024) for r in rss_rows],
                )

    # 4. Per-language and per-size-bin RepoLens efficiency
    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_size: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_lang[str(r["language"])].append(r)
        lc = int(r["loc_code"])
        if lc < 15000:
            by_size["small_lt_15k"].append(r)
        elif lc <= 50000:
            by_size["medium_15k_to_50k"].append(r)
        else:
            by_size["large_gt_50k"].append(r)

    def _group_eff(grp: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "n_repos": len(grp),
            "loc_code_total": sum(int(x["loc_code"]) for x in grp),
            "loc_total_sum": sum(int(x["loc_total"]) for x in grp),
            "median_wall_ms": _quantiles([float(x["median_wall_ms"]) for x in grp]),
            "phase1_wall_ms": _quantiles([float(x["phase1_wall_ms"]) for x in grp]),
            "kloc_per_sec": _quantiles([float(x["median_kloc_per_sec"]) for x in grp]),
            "peak_rss_mb": _quantiles([float(x["peak_rss_bytes"]) / (1024 * 1024) for x in grp]),
            "kb_per_kloc": _quantiles([float(x["kb_per_kloc"]) for x in grp]),
            "clean_parse_rate": _quantiles([float(x["clean_parse_rate"]) for x in grp]),
        }

    eff_by_language = {lg: _group_eff(grp) for lg, grp in sorted(by_lang.items())}
    eff_by_size_bin = {sb: _group_eff(grp) for sb, grp in sorted(by_size.items())}

    # 5. Parallel speedup from f1_jobs_scaling.csv
    jobs_by_repo: dict[str, dict[int, dict[str, float]]] = defaultdict(dict)
    for jr in f1_jobs:
        jobs_by_repo[jr["repo"]][int(jr["jobs"])] = {
            "files_parsed": int(jr["files_parsed"]),
            "total_ms": float(jr["median_total_ms"]),
            "parse_ms": float(jr["median_parse_ms"]),
        }
    parallel_speedup: list[dict[str, Any]] = []
    for rn, jmap in sorted(jobs_by_repo.items()):
        t1_tot = jmap[1]["total_ms"]
        t1_prs = jmap[1]["parse_ms"]
        for jb in sorted(jmap.keys()):
            parallel_speedup.append(
                {
                    "repo": rn,
                    "jobs": jb,
                    "files_parsed": jmap[jb]["files_parsed"],
                    "total_ms": jmap[jb]["total_ms"],
                    "parse_ms": jmap[jb]["parse_ms"],
                    "total_speedup": round(t1_tot / jmap[jb]["total_ms"], 4),
                    "parse_speedup": round(t1_prs / jmap[jb]["parse_ms"], 4),
                }
            )

    # 6. Query break-even Q* with bootstrap CIs (22 TRAINVAL repos)
    eff_by_repo = {r["repo"]: r for r in rows}
    breakeven: dict[str, Any] = {}
    ret_per_repo = ret_eff["per_repo"]
    for sys_name in ("B0", "B1", "B2", "B3", "B4", "B4a"):
        q_stars_p2: list[float] = []
        q_stars_p1: list[float] = []
        gains_ms: list[float] = []
        for rr in ret_per_repo:
            rn = rr["repo"]
            rg_ms = rr.get("ripgrep_single_query_ms")
            if not rg_ms or rn not in eff_by_repo:
                continue
            q_ms = float(rr["latencies_ms"][sys_name]["p50_ms"])
            gain = float(rg_ms) - q_ms
            if gain <= 0:
                continue
            gains_ms.append(gain)
            t_idx_p2 = float(eff_by_repo[rn]["median_wall_ms"]) + float(rr["bm25_load_or_build_ms"])
            t_idx_p1 = float(eff_by_repo[rn]["phase1_wall_ms"]) + float(rr["bm25_load_or_build_ms"])
            q_stars_p2.append(t_idx_p2 / gain)
            q_stars_p1.append(t_idx_p1 / gain)
        breakeven[sys_name] = {
            "n_repos": len(q_stars_p2),
            "gain_per_query_ms": _bootstrap_median_ci(gains_ms, seed=SEED + 100),
            "q_star_full_p2_plus_bm25": _bootstrap_median_ci(q_stars_p2, seed=SEED + 200),
            "q_star_p1_plus_bm25": _bootstrap_median_ci(q_stars_p1, seed=SEED + 300),
        }

    # 7. Output volume across all 42 repos + task0_audit edge breakdown
    tot_loc_code = sum(int(r["loc_code"]) for r in rows)
    tot_loc_total = sum(int(r["loc_total"]) for r in rows)
    tot_nodes = sum(int(r["nodes_count"]) for r in rows)
    tot_defs = sum(int(r["definitions_count"]) for r in rows)
    tot_edges = sum(int(r["edges_count"]) for r in rows)
    tot_calls = sum(int(r["calls_total"]) for r in rows)
    tot_resolved = sum(int(r["resolved_edges"]) for r in rows)

    out_payload = {
        "source_inputs": [
            "results/phase2/raw/eval_efficiency_final.json",
            "results/phase2/raw/eval_incremental.json",
            "results/phase2/raw/f1_jobs_scaling.csv",
            "results/phase3/raw/eval_retrieval_efficiency.json",
            "results/phase3/raw/feature_views_summary.json",
            "results/phase3/raw/task0_audit.json",
        ],
        "seed": SEED,
        "n_resamples": N_RESAMPLES,
        "corpus_totals_42": {
            "repos": len(rows),
            "files_seen": sum(int(r["files_seen"]) for r in rows),
            "files_parsed": sum(int(r["files_parsed"]) for r in rows),
            "files_partial": sum(int(r["files_partial"]) for r in rows),
            "loc_code": tot_loc_code,
            "loc_total": tot_loc_total,
            "nodes": tot_nodes,
            "definitions": tot_defs,
            "edges": tot_edges,
            "calls_total": tot_calls,
            "resolved_edges": tot_resolved,
            "defs_per_code_kloc": round(tot_defs / (tot_loc_code / 1000.0), 3),
            "nodes_per_code_kloc": round(tot_nodes / (tot_loc_code / 1000.0), 3),
            "edges_per_code_kloc": round(tot_edges / (tot_loc_code / 1000.0), 3),
            "calls_per_code_kloc": round(tot_calls / (tot_loc_code / 1000.0), 3),
        },
        "repolens_overall_42": {
            "startup_ms": startup_ms,
            "cold_wall_ms": _quantiles(rl_cold),
            "warm_median_wall_ms": _quantiles(rl_warm),
            "median_wall_ms": _quantiles(rl_med),
            "phase1_wall_ms": _quantiles(rl_p1),
            "parse_graph_ms": _quantiles(rl_pg),
            "p2_overhead_ms": _quantiles(p2_overhead_ms),
            "p1_share_of_full": _quantiles(p1_share),
            "cold_over_warm_ratio": _quantiles(cold_warm_ratios),
            "startup_share_of_median": _quantiles(startup_fracs),
            "median_kloc_per_sec": _quantiles(rl_kloc_s),
            "peak_rss_mb": _quantiles(rl_rss_mb),
            "phase1_peak_rss_mb": _quantiles(rl_p1_rss_mb),
            "db_size_mb": _quantiles(rl_db_mb),
            "kb_per_kloc": _quantiles(rl_kb_kloc),
            "phase1_kb_per_kloc": _quantiles(rl_p1_kb_kloc),
            "definitions_per_sec": _quantiles(rl_defs_s),
            "edges_per_sec": _quantiles(rl_edges_s),
        },
        "baselines_overall": tool_summaries,
        "matched_pair_ratios_bootstrap_95ci": matched_ratios,
        "scaling_log10_regressions": scaling,
        "repolens_by_language": eff_by_language,
        "repolens_by_size_bin": eff_by_size_bin,
        "parallel_jobs_scaling": parallel_speedup,
        "incremental_summary": {
            "git_history": [
                {
                    "repo": g["repo"],
                    "commits": g["commits_tested"],
                    "median_full_wall_ms": g["median_full_wall_ms"],
                    "median_incr_wall_ms": g["median_incr_wall_ms"],
                    "speedup_ratio": g["speedup_ratio"],
                    "all_graph_hashes_identical": g["all_graph_hashes_identical"],
                    "median_parse_ms": g["median_parse_ms"],
                    "median_resolve_ms": g["median_resolve_ms"],
                    "median_metrics_ms": g["median_metrics_ms"],
                    "median_store_write_ms": g["median_store_write_ms"],
                }
                for g in incr["git_history_results"]
            ],
            "synthetic_click": incr["synthetic_results"],
        },
        "retrieval_efficiency_and_breakeven": {
            "summary_latencies_ms": ret_eff["summary_latencies_ms"],
            "breakeven_queries_vs_ripgrep": breakeven,
            "feature_extraction_median_ms_per_query": fv_sum["median_ms_per_query"],
            "feature_extraction_runs": len(fv_sum["runs"]),
            "feature_extraction_total_rows": fv_sum["total_rows"],
        },
        "audit_partial_and_method_summary": {
            "partial_parse_before_by_role": audit["partial_parse_before_by_role"],
            "partial_parse_after_by_role": audit["partial_parse_after_by_role"],
            "native_method_confidence": audit["native_method_confidence"],
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out_payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()

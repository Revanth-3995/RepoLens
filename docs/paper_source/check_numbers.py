"""Verification script for docs/paper_source/NUMBERS_INDEX.csv.

Re-runs deterministic derived scripts under docs/paper_source/calc/, re-reads all
raw MEASURED, DERIVED, EXPLORATORY, SYNTHETIC, and PENDING sources on disk, checks
every value within numeric tolerance, and prints exact verified/failed/pending counts.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
INDEX_CSV = Path(__file__).resolve().with_name("NUMBERS_INDEX.csv")
CALC_DIR = Path(__file__).resolve().with_name("calc")

DERIVED_SCRIPTS = [
    "calc_corpus_table.py",
    "calc_efficiency_and_scaling.py",
    "calc_symbols_and_complexity.py",
    "calc_capability_and_pareto.py",
    "calc_exploratory_summary.py",
]


def _load_json(rel_path: str) -> Any:
    with (ROOT / rel_path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_csv_rows(rel_path: str) -> list[dict[str, str]]:
    with (ROOT / rel_path).open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _resolve_actual(row: dict[str, str], cache: dict[str, Any]) -> Any:
    rid = row["id"]
    src = row["source"]
    if src not in cache:
        if src.endswith(".json"):
            cache[src] = _load_json(src)
        elif src.endswith(".csv"):
            cache[src] = _load_csv_rows(src)
        else:
            cache[src] = (ROOT / src).read_text(encoding="utf-8")

    data = cache[src]

    # Pre-load common JSON sources for cross-field checks
    eff = cache.setdefault("docs/paper_source/calc/out/efficiency_and_scaling.json", _load_json("docs/paper_source/calc/out/efficiency_and_scaling.json"))
    sym = cache.setdefault("docs/paper_source/calc/out/symbols_and_complexity.json", _load_json("docs/paper_source/calc/out/symbols_and_complexity.json"))
    cap = cache.setdefault("docs/paper_source/calc/out/capability_and_pareto.json", _load_json("docs/paper_source/calc/out/capability_and_pareto.json"))
    exp = cache.setdefault("docs/paper_source/calc/out/exploratory_dev_summary.json", _load_json("docs/paper_source/calc/out/exploratory_dev_summary.json"))

    if rid == "CORPUS_REPOS": return eff["corpus_totals_42"]["repos"]
    if rid == "CORPUS_FILES_SEEN": return eff["corpus_totals_42"]["files_seen"]
    if rid == "CORPUS_FILES_PARSED": return eff["corpus_totals_42"]["files_parsed"]
    if rid == "CORPUS_FILES_PARTIAL": return eff["corpus_totals_42"]["files_partial"]
    if rid == "CORPUS_LOC_CODE": return eff["corpus_totals_42"]["loc_code"]
    if rid == "CORPUS_LOC_TOTAL": return eff["corpus_totals_42"]["loc_total"]
    if rid == "CORPUS_NODES_TOTAL": return eff["corpus_totals_42"]["nodes"]
    if rid == "CORPUS_DEFINITIONS_TOTAL": return eff["corpus_totals_42"]["definitions"]
    if rid == "CORPUS_EDGES_TOTAL": return eff["corpus_totals_42"]["edges"]
    if rid == "CORPUS_CALLS_TOTAL": return sym["calls_corpus_42"]["total_calls"]
    if rid == "CORPUS_RESOLVED_EDGES_TOTAL": return eff["corpus_totals_42"]["resolved_edges"]
    if rid == "BENCH_REPOS_TOTAL": return len(data["trainval"]) + len(data["test"])
    if rid == "TRAINVAL_REPOS_COUNT": return len(data["trainval"])
    if rid == "TEST_REPOS_COUNT": return len(data["test"])
    if rid == "WEAK_ONLY_REPOS_COUNT": return len(data["weak_only"])
    if rid == "SPDLOG_CLEAN_PARSE_RATE": return data["clean_parse_exceptions"]["spdlog"]["clean_parse_rate"]

    if rid == "CLEAN_PARSE_C": return next(float(r["CleanParse"]) for r in data if r["Language"] == "c")
    if rid == "CLEAN_PARSE_CPP": return next(float(r["CleanParse"]) for r in data if r["Language"] == "cpp")

    for lang_k, rid_k in [("python", "FIXTURE_PASS_PY"), ("javascript", "FIXTURE_PASS_JS"), ("typescript", "FIXTURE_PASS_TS"), ("java", "FIXTURE_PASS_JAVA"), ("go", "FIXTURE_PASS_GO"), ("c", "FIXTURE_PASS_C"), ("cpp", "FIXTURE_PASS_CPP")]:
        if rid == rid_k:
            return data["languages"][lang_k]["pass_rate_pct"]

    if rid == "RL_FULL_MED_WALL_MS": return eff["repolens_overall_42"]["median_wall_ms"]["median"]
    if rid == "RL_P2_WARM_MED_WALL_MS": return next(float(r["MedianWallMs"]) for r in data if r["Tool"] == "repolens_p2")
    if rid == "RL_P1_MED_WALL_MS": return eff["repolens_overall_42"]["phase1_wall_ms"]["median"]
    if rid == "RL_STARTUP_MS": return eff["repolens_overall_42"]["startup_ms"]
    if rid == "RL_MED_KLOC_PER_SEC": return eff["repolens_overall_42"]["median_kloc_per_sec"]["median"]
    if rid == "RL_MED_RSS_MB": return eff["repolens_overall_42"]["peak_rss_mb"]["median"]
    if rid == "RL_MED_KB_PER_KLOC": return eff["repolens_overall_42"]["kb_per_kloc"]["median"]
    if rid == "RL_DEFS_PER_SEC": return eff["repolens_overall_42"]["definitions_per_sec"]["median"]
    if rid == "RL_EDGES_PER_SEC": return eff["repolens_overall_42"]["edges_per_sec"]["median"]

    if rid == "BL_RG_MED_WALL_MS": return eff["baselines_overall"]["ripgrep"]["wall_ms"]["median"]
    if rid == "BL_CTAGS_MED_WALL_MS": return eff["baselines_overall"]["ctags"]["wall_ms"]["median"]
    if rid == "BL_TS_TAGS_MED_WALL_MS": return eff["baselines_overall"]["tree_sitter_tags"]["wall_ms"]["median"]
    if rid == "BL_LIZARD_MED_WALL_MS": return eff["baselines_overall"]["lizard"]["wall_ms"]["median"]
    if rid == "BL_AIDER_MED_WALL_MS": return eff["baselines_overall"]["aider_style"]["wall_ms"]["median"]
    if rid == "BL_RADON_MED_WALL_MS": return eff["baselines_overall"]["radon"]["wall_ms"]["median"]
    if rid == "BL_PYCG_MED_WALL_MS": return eff["baselines_overall"]["pycg"]["wall_ms"]["median"]

    if rid == "RATIO_RL_FULL_OVER_RG": return eff["matched_pair_ratios_bootstrap_95ci"]["ripgrep"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_CTAGS": return eff["matched_pair_ratios_bootstrap_95ci"]["ctags"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_TS": return eff["matched_pair_ratios_bootstrap_95ci"]["tree_sitter_tags"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_LIZARD": return eff["matched_pair_ratios_bootstrap_95ci"]["lizard"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_AIDER": return eff["matched_pair_ratios_bootstrap_95ci"]["aider_style"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_RADON": return eff["matched_pair_ratios_bootstrap_95ci"]["radon"]["rl_full_over_tool"]["median"]
    if rid == "RATIO_RL_FULL_OVER_PYCG": return eff["matched_pair_ratios_bootstrap_95ci"]["pycg"]["rl_full_over_tool"]["median"]

    if rid == "SCALE_B_RL_FULL": return eff["scaling_log10_regressions"]["repolens_full_wall_vs_loc_code"]["exponent_b"]
    if rid == "SCALE_B_RL_P1": return eff["scaling_log10_regressions"]["repolens_p1_wall_vs_loc_code"]["exponent_b"]
    if rid == "SCALE_B_CTAGS": return eff["scaling_log10_regressions"]["ctags_wall_vs_loc_code"]["exponent_b"]
    if rid == "SCALE_B_RG": return eff["scaling_log10_regressions"]["ripgrep_wall_vs_loc_code"]["exponent_b"]
    if rid == "SCALE_B_TS_TAGS": return eff["scaling_log10_regressions"]["tree_sitter_tags_wall_vs_loc_code"]["exponent_b"]
    if rid == "SCALE_B_RL_RSS": return eff["scaling_log10_regressions"]["repolens_rss_vs_loc_code"]["exponent_b"]

    if rid == "BREAKEVEN_QSTAR_B2_FULL": return eff["retrieval_efficiency_and_breakeven"]["breakeven_queries_vs_ripgrep"]["B2"]["q_star_full_p2_plus_bm25"]["median"]
    if rid == "BREAKEVEN_QSTAR_B2_P1": return eff["retrieval_efficiency_and_breakeven"]["breakeven_queries_vs_ripgrep"]["B2"]["q_star_p1_plus_bm25"]["median"]
    if rid == "B2_QUERY_P50_MS": return eff["retrieval_efficiency_and_breakeven"]["summary_latencies_ms"]["B2"]["p50_ms"]
    if rid == "RG_QUERY_P50_MS": return eff["retrieval_efficiency_and_breakeven"]["summary_latencies_ms"]["ripgrep_cli"]["p50_ms"]
    if rid == "FEAT_EXTRACT_MED_MS_PER_Q": return eff["retrieval_efficiency_and_breakeven"]["feature_extraction_median_ms_per_query"]

    if rid == "INCR_CLICK_SPEEDUP": return float(next(r["Speedup"] for r in data if r["Workload"] == "git20:click").rstrip("x"))
    if rid == "INCR_DOCTEST_SPEEDUP": return float(next(r["Speedup"] for r in data if r["Workload"] == "git20:doctest").rstrip("x"))

    if rid == "SYM_JACCARD_TS_TAGS_42": return sym["symbol_parity_overall_ci"]["tree_sitter_tags"]["jaccard"]["value"]
    if rid == "SYM_JACCARD_CTAGS_42": return sym["symbol_parity_overall_ci"]["ctags"]["jaccard"]["value"]
    if rid == "SYM_JACCARD_RG_42": return sym["symbol_parity_overall_ci"]["ripgrep"]["jaccard"]["value"]
    if rid == "SYM_JACCARD_PY_AST_7": return sym["symbol_parity_overall_ci"]["python_ast_oracle"]["jaccard"]["value"]
    if rid == "CALLS_NATIVE_RESOLVED_PCT": return sym["calls_corpus_42"]["status_pct"]["resolved"]
    if rid == "CALLS_NATIVE_AMBIGUOUS_PCT": return sym["calls_corpus_42"]["status_pct"]["ambiguous"]
    if rid == "CALLS_NATIVE_UNRES_PCT": return sym["calls_corpus_42"]["status_pct"]["unresolved"]
    if rid == "PYCG_MICRO_NATIVE_F1": return sym["pycg_micro"]["native"]["f1"]
    if rid == "PYCG_MICRO_PYCG_F1": return sym["pycg_micro"]["pycg"]["f1"]
    if rid == "PYCG_MICRO_NAIVE_F1": return sym["pycg_micro"]["naive_name"]["f1"]
    if rid == "COMP_LIZARD_POOLED_RHO": return sym["complexity_agreement"]["pooled_official"]["summary_tools"]["lizard"]["spearman_rho"]
    if rid == "COMP_LIZARD_POOLED_EXACT": return sym["complexity_agreement"]["pooled_official"]["summary_tools"]["lizard"]["exact_match_rate"]
    if rid == "COMP_RADON_POOLED_RHO": return sym["complexity_agreement"]["pooled_official"]["summary_tools"]["radon"]["spearman_rho"]
    if rid == "COMP_RADON_POOLED_EXACT": return sym["complexity_agreement"]["pooled_official"]["summary_tools"]["radon"]["exact_match_rate"]
    if rid == "ROBUST_10PCT_RANDOM_RHO": return sym["robustness_curve_summary"]["10pct_random"]["mean_pagerank_rho"]
    if rid == "ROBUST_50PCT_RANDOM_RHO": return sym["robustness_curve_summary"]["50pct_random"]["mean_pagerank_rho"]

    if rid == "DENSE_PROXY_E5_MRR10": return next(c["mrr10"] for c in data["candidates"] if "e5-small" in c["model_id"])
    if rid == "DENSE_PROXY_BGE_MRR10": return next(c["mrr10"] for c in data["candidates"] if "bge-small" in c["model_id"])
    if rid == "DENSE_PROXY_MINILM_MRR10": return next(c["mrr10"] for c in data["candidates"] if "MiniLM" in c["model_id"])

    if rid == "CCI_RL_FULL_EQ": return next(t["cci_equal"] for t in cap["cci_and_sensitivity"]["tools"] if t["tool"] == "repolens_full")
    if rid == "CCI_RL_P1_EQ": return next(t["cci_equal"] for t in cap["cci_and_sensitivity"]["tools"] if t["tool"] == "repolens_p1")
    if rid == "CCI_MC_SPEARMAN_MEAN": return cap["cci_and_sensitivity"]["spearman_rank_vs_equal_mean"]

    if rid == "DEV_EXP_SYM_JACCARD_TS": return exp["symbols_pairwise_dev"]["overall_tol3"]["repolens__vs__tree_sitter_tags"]["jaccard"]["mean"]
    if rid == "DEV_EXP_SYM_JACCARD_CTAGS": return exp["symbols_pairwise_dev"]["overall_tol3"]["ctags__vs__repolens"]["jaccard"]["mean"]
    if rid == "DEV_EXP_CALL_SAME_DST": return exp["call_resolution_dev"]["native_vs_naive_dev"]["both_resolved_same_dst"]
    if rid == "DEV_EXP_CALL_NAT_RES_NAI_AMB": return exp["call_resolution_dev"]["native_vs_naive_dev"]["native_resolved_naive_ambiguous"]
    if rid == "DEV_EXP_CALL_NAI_RES_NAT_UNRES": return exp["call_resolution_dev"]["native_vs_naive_dev"]["naive_resolved_native_unresolved"]
    if rid == "DEV_EXP_RANK_B4_B4A_KENDALL": return exp["ranking_agreement_dev"]["query_level_bm25f_graph_vs_aider"]["pairs"]["B4_vs_B4a"]["kendall"]["mean"]
    if rid == "DEV_EXP_STATIC_FILE_PPR_KENDALL": return exp["ranking_agreement_dev"]["static_file_ppr_repolens_vs_aider"]["kendall"]["mean"]
    if rid == "DEV_EXP_STAGE_INGEST_SHARE": return exp["stage_timings_dev"]["stages"]["ingest"]["share_mean"]
    if rid == "DEV_EXP_STAGE_RESOLVE_SHARE": return exp["stage_timings_dev"]["stages"]["resolve"]["share_mean"]
    if rid == "DEV_EXP_STAGE_STORE_SHARE": return exp["stage_timings_dev"]["stages"]["store_write"]["share_mean"]
    if rid == "DEV_EXP_BA_LIZARD_EXACT": return exp["complexity_bland_altman_dev"]["overall"]["lizard"]["exact_match_rate"]["mean"]
    if rid == "DEV_EXP_BA_RADON_BIAS": return exp["complexity_bland_altman_dev"]["overall"]["radon"]["mean_diff_rl_minus_bl"]["mean"]

    if rid == "SYN_SIM_NULL_BOOT_REJ": return data["null_calibration"]["bootstrap_rejection_rate"]
    if rid == "SYN_SIM_NULL_WILCOXON_REJ": return data["null_calibration"]["wilcoxon_rejection_rate"]
    if rid == "SYN_SIM_POWER_BOOT_REJ": return data["planted_power"]["bootstrap_rejection_rate"]
    if rid == "SYN_PLANTED_B6_NDCG10": return data["regimes"]["planted"]["b6_ndcg10"]
    if rid == "SYN_PLANTED_B7_NDCG10": return data["regimes"]["planted"]["b7_ndcg10"]
    if rid == "SYN_PLANTED_C1_NDCG10": return data["regimes"]["planted"]["c1_mean_ndcg10"]
    if rid == "SYN_E4_DROP40_NDCG10": return next(c["ndcg_10"] for c in data["regimes"]["planted"]["e4_degradation"]["conditions"] if c["view"] == "dropout_40pct")
    if rid == "SWE_SCREEN_QUAL_REPOS": return data["qualified_repos_count"]
    if rid == "SWE_SCREEN_QUAL_INSTANCES": return data["qualified_instances_count"]

    raise KeyError(f"No resolver mapping defined for id={rid}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify NUMBERS_INDEX.csv against raw & derived sources.")
    parser.add_argument("--no-rerun", action="store_true", help="Skip re-running derived calc scripts.")
    args = parser.parse_args()

    if not args.no_rerun:
        for script_name in DERIVED_SCRIPTS:
            spath = CALC_DIR / script_name
            res = subprocess.run([sys.executable, str(spath)], cwd=str(ROOT), capture_output=True, text=True)
            if res.returncode != 0:
                print(f"ERROR running {script_name}: {res.stderr}", file=sys.stderr)
                return 2

    with INDEX_CSV.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    cache: dict[str, Any] = {}
    verified = 0
    failed = 0
    pending = 0
    counts_by_kind: dict[str, int] = {}

    for row in rows:
        kind = row["kind"]
        counts_by_kind[kind] = counts_by_kind.get(kind, 0) + 1
        if kind == "PENDING":
            pending += 1
            continue
        try:
            actual = _resolve_actual(row, cache)
            expected_raw = row["value"]
            if isinstance(actual, (int, float)):
                exp_f = float(expected_raw)
                act_f = float(actual)
                if abs(exp_f - act_f) <= max(1e-4, 1e-6 * abs(exp_f)):
                    verified += 1
                else:
                    print(f"MISMATCH {row['id']}: index={exp_f} vs actual={act_f}")
                    failed += 1
            else:
                if str(actual) == str(expected_raw):
                    verified += 1
                else:
                    print(f"MISMATCH {row['id']}: index={expected_raw} vs actual={actual}")
                    failed += 1
        except Exception as exc:
            print(f"ERROR checking {row['id']}: {exc}")
            failed += 1

    print(f"TOTAL={len(rows)} | VERIFIED={verified} | FAILED={failed} | PENDING={pending}")
    print(f"BY_KIND={counts_by_kind}")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())

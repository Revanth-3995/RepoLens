"""Deterministic symbol overlap, complexity, and resolution statistics from committed raw results.

Reads:
  - results/phase2/raw/eval_symbols_final.json
  - results/phase2/raw/eval_complexity_final.json
  - results/phase2/raw/eval_calls_final.json
  - results/phase2/raw/eval_imports_final.json
  - results/phase2/raw/eval_tests_final.json
  - results/phase2/raw/eval_pycg_micro.json
  - results/phase2/raw/eval_robustness_final.json

Writes:
  - docs/paper_source/calc/out/symbols_and_complexity.json
"""

from __future__ import annotations

import json
import random
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

SEED = 20260101
N_RESAMPLES = 10000
OUT_PATH = Path("docs/paper_source/calc/out/symbols_and_complexity.json")


def _cluster_ratio_bootstrap(
    pairs: list[tuple[int, int]],
    *,
    n_resamples: int = N_RESAMPLES,
    seed: int = SEED,
) -> dict[str, float]:
    """Bootstrap ratio (sum num / sum den) resampling repositories with replacement."""
    if not pairs:
        return {"value": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n_repos": 0}
    tot_num = sum(p[0] for p in pairs)
    tot_den = sum(p[1] for p in pairs)
    obs = tot_num / tot_den if tot_den > 0 else 0.0
    k = len(pairs)
    if k == 1:
        return {"value": round(obs, 6), "ci_low": round(obs, 6), "ci_high": round(obs, 6), "n_repos": 1}
    rng = random.Random(seed)
    boots: list[float] = []
    for _ in range(n_resamples):
        sn = 0
        sd = 0
        for _i in range(k):
            n_i, d_i = pairs[rng.randrange(k)]
            sn += n_i
            sd += d_i
        boots.append(sn / sd if sd > 0 else 0.0)
    boots.sort()
    return {
        "n_repos": k,
        "sum_num": tot_num,
        "sum_den": tot_den,
        "value": round(obs, 6),
        "ci_low": round(boots[int(0.025 * n_resamples)], 6),
        "ci_high": round(boots[int(0.975 * n_resamples) - 1], 6),
    }


def _repo_mean_bootstrap(vals: list[float], *, n_resamples: int = N_RESAMPLES, seed: int = SEED) -> dict[str, float]:
    if not vals:
        return {"mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n_repos": 0}
    obs = statistics.mean(vals)
    k = len(vals)
    if k == 1:
        return {"mean": round(obs, 6), "ci_low": round(obs, 6), "ci_high": round(obs, 6), "n_repos": 1}
    rng = random.Random(seed)
    boots: list[float] = []
    for _ in range(n_resamples):
        boots.append(sum(vals[rng.randrange(k)] for _ in range(k)) / k)
    boots.sort()
    return {
        "n_repos": k,
        "mean": round(obs, 6),
        "median": round(statistics.median(vals), 6),
        "ci_low": round(boots[int(0.025 * n_resamples)], 6),
        "ci_high": round(boots[int(0.975 * n_resamples) - 1], 6),
    }


def main() -> None:
    sym = json.loads(Path("results/phase2/raw/eval_symbols_final.json").read_text(encoding="utf-8"))
    ccn = json.loads(Path("results/phase2/raw/eval_complexity_final.json").read_text(encoding="utf-8"))
    calls = json.loads(Path("results/phase2/raw/eval_calls_final.json").read_text(encoding="utf-8"))
    imps = json.loads(Path("results/phase2/raw/eval_imports_final.json").read_text(encoding="utf-8"))
    tests = json.loads(Path("results/phase2/raw/eval_tests_final.json").read_text(encoding="utf-8"))
    micro = json.loads(Path("results/phase2/raw/eval_pycg_micro.json").read_text(encoding="utf-8"))
    rob = json.loads(Path("results/phase2/raw/eval_robustness_final.json").read_text(encoding="utf-8"))

    # 1. Symbol Jaccard, precision (baseline_cov), recall (cov_of_baseline) with repo-cluster bootstrap CIs
    sym_overall_ci: dict[str, Any] = {}
    sym_by_lang_ci: dict[str, Any] = {}

    tools = sorted(sym["summary_tools"].keys())
    for tidx, tname in enumerate(tools):
        jac_pairs: list[tuple[int, int]] = []
        rec_pairs: list[tuple[int, int]] = []
        prec_pairs: list[tuple[int, int]] = []
        by_lang_jac: dict[str, list[tuple[int, int]]] = defaultdict(list)
        by_lang_rec: dict[str, list[tuple[int, int]]] = defaultdict(list)
        by_lang_prec: dict[str, list[tuple[int, int]]] = defaultdict(list)

        for r in sym["per_repo"]:
            info = r["tools"].get(tname)
            if not info or not info.get("available"):
                continue
            rl_c = int(info["repolens_count"])
            bl_c = int(info["baseline_count"])
            m_c = int(info["matched_count"])
            union_c = max(0, rl_c + bl_c - m_c)
            jac_pairs.append((m_c, union_c))
            rec_pairs.append((m_c, bl_c))
            prec_pairs.append((m_c, rl_c))
            lg = str(r["language"])
            by_lang_jac[lg].append((m_c, union_c))
            by_lang_rec[lg].append((m_c, bl_c))
            by_lang_prec[lg].append((m_c, rl_c))

        sym_overall_ci[tname] = {
            "jaccard": _cluster_ratio_bootstrap(jac_pairs, seed=SEED + tidx * 10 + 1),
            "repolens_cov_of_baseline": _cluster_ratio_bootstrap(rec_pairs, seed=SEED + tidx * 10 + 2),
            "baseline_cov_of_repolens": _cluster_ratio_bootstrap(prec_pairs, seed=SEED + tidx * 10 + 3),
        }
        sym_by_lang_ci[tname] = {
            lg: {
                "jaccard": _cluster_ratio_bootstrap(by_lang_jac[lg], seed=SEED + tidx * 100 + lidx * 3 + 1),
                "repolens_cov_of_baseline": _cluster_ratio_bootstrap(by_lang_rec[lg], seed=SEED + tidx * 100 + lidx * 3 + 2),
                "baseline_cov_of_repolens": _cluster_ratio_bootstrap(by_lang_prec[lg], seed=SEED + tidx * 100 + lidx * 3 + 3),
            }
            for lidx, lg in enumerate(sorted(by_lang_jac.keys()))
        }

    # 2. Complexity weighted/repo-level bootstrap CIs from eval_complexity_final per_repo
    liz_by_lang: dict[str, list[dict[str, float]]] = defaultdict(list)
    liz_all: list[dict[str, float]] = []
    rad_all: list[dict[str, float]] = []
    for r in ccn["per_repo"]:
        lg = str(r["language"])
        if "lizard" in r["tools"]:
            d = r["tools"]["lizard"]
            liz_by_lang[lg].append(d)
            liz_all.append(d)
        if "radon" in r["tools"]:
            rad_all.append(r["tools"]["radon"])

    ccn_repo_ci: dict[str, Any] = {
        "pooled_official": {
            "summary_tools": ccn["summary_tools"],
            "summary_by_language_lizard": ccn["summary_by_language_lizard"],
        },
        "repo_weighted_bootstrap_lizard_overall": {
            "spearman_rho": _repo_mean_bootstrap([float(x["spearman_rho"]) for x in liz_all], seed=SEED + 501),
            "exact_match_rate": _repo_mean_bootstrap([float(x["exact_match_rate"]) for x in liz_all], seed=SEED + 502),
            "mean_abs_diff": _repo_mean_bootstrap([float(x["mean_abs_diff"]) for x in liz_all], seed=SEED + 503),
        },
        "repo_weighted_bootstrap_lizard_by_lang": {
            lg: {
                "spearman_rho": _repo_mean_bootstrap([float(x["spearman_rho"]) for x in grp], seed=SEED + 600 + i * 3),
                "exact_match_rate": _repo_mean_bootstrap([float(x["exact_match_rate"]) for x in grp], seed=SEED + 601 + i * 3),
                "mean_abs_diff": _repo_mean_bootstrap([float(x["mean_abs_diff"]) for x in grp], seed=SEED + 602 + i * 3),
            }
            for i, (lg, grp) in enumerate(sorted(liz_by_lang.items()))
        },
        "repo_weighted_bootstrap_radon_python": {
            "spearman_rho": _repo_mean_bootstrap([float(x["spearman_rho"]) for x in rad_all], seed=SEED + 701),
            "exact_match_rate": _repo_mean_bootstrap([float(x["exact_match_rate"]) for x in rad_all], seed=SEED + 702),
            "mean_abs_diff": _repo_mean_bootstrap([float(x["mean_abs_diff"]) for x in rad_all], seed=SEED + 703),
        },
    }

    # 3. Corpus-wide call, import, test totals & provider comparison
    tot_calls = sum(sum(v.values()) for v in calls["by_language_status"].values())
    calls_status_totals: dict[str, int] = defaultdict(int)
    for _lg, mp in calls["by_language_status"].items():
        for st, cnt in mp.items():
            calls_status_totals[st] += int(cnt)
    tot_imps = sum(sum(v.values()) for v in imps["by_language_status"].values())
    imps_res = sum(int(v.get("resolved", 0)) for v in imps["by_language_status"].values())
    tot_tests = sum(sum(v.values()) for v in tests["by_language_status"].values())

    out_payload = {
        "source_inputs": [
            "results/phase2/raw/eval_symbols_final.json",
            "results/phase2/raw/eval_complexity_final.json",
            "results/phase2/raw/eval_calls_final.json",
            "results/phase2/raw/eval_imports_final.json",
            "results/phase2/raw/eval_tests_final.json",
            "results/phase2/raw/eval_pycg_micro.json",
            "results/phase2/raw/eval_robustness_final.json",
        ],
        "seed": SEED,
        "n_resamples": N_RESAMPLES,
        "symbol_parity_overall_ci": sym_overall_ci,
        "symbol_parity_by_language_ci": sym_by_lang_ci,
        "complexity_agreement": ccn_repo_ci,
        "calls_corpus_42": {
            "total_calls": tot_calls,
            "status_totals": dict(sorted(calls_status_totals.items())),
            "status_pct": {k: round(100.0 * v / tot_calls, 2) for k, v in sorted(calls_status_totals.items())},
            "provider_comparison": calls["provider_comparison"],
            "method_counts": calls["method_counts"],
            "reason_counts": calls["reason_counts"],
        },
        "imports_corpus_42": {
            "total_imports": tot_imps,
            "resolved_imports": imps_res,
            "resolved_pct": round(100.0 * imps_res / tot_imps, 2),
        },
        "tests_corpus_42": {
            "total_tests": tot_tests,
            "by_language": tests["by_language_status"],
        },
        "pycg_micro": micro["overall"],
        "robustness_curve_summary": rob["curve_summary"],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out_payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()

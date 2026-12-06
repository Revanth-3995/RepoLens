"""Pre-registered statistical inference engine (Task D2): cluster bootstrap, Holm, MDE."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from repolens.eval.retrieval.metrics import holm_adjust, paired_wilcoxon

DEFAULT_STATS_SEED = 20260101


def _cluster_arrays(
    paired_items: list[tuple[str, float, float]],
) -> tuple[list[str], list[np.ndarray]]:
    by_repo: dict[str, list[float]] = {}
    for repo, a, b in paired_items:
        by_repo.setdefault(str(repo), []).append(float(a) - float(b))
    repos = sorted(by_repo.keys())
    return repos, [np.asarray(by_repo[r], dtype=np.float64) for r in repos]


def two_stage_cluster_bootstrap(
    paired_items: list[tuple[str, float, float]],
    *,
    n_resamples: int = 10000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """Two-stage paired cluster bootstrap (repos then queries) on `(score_a - score_b)`."""
    n_q = len(paired_items)
    if n_q == 0:
        return {
            "mean_a": 0.0,
            "mean_b": 0.0,
            "mean_diff": 0.0,
            "rel_gain_pct": 0.0,
            "ci_low": 0.0,
            "ci_high": 0.0,
            "boot_p_value": 1.0,
            "n_queries": 0,
            "n_repos": 0,
        }

    mean_a = sum(float(a) for _, a, _ in paired_items) / n_q
    mean_b = sum(float(b) for _, _, b in paired_items) / n_q
    obs_diff = mean_a - mean_b
    rel_gain = (100.0 * obs_diff / mean_b) if abs(mean_b) > 1e-12 else 0.0

    repos, arrs = _cluster_arrays(paired_items)
    k = len(repos)
    if k <= 1 or n_resamples <= 0:
        return {
            "mean_a": round(mean_a, 6),
            "mean_b": round(mean_b, 6),
            "mean_diff": round(obs_diff, 6),
            "rel_gain_pct": round(rel_gain, 3),
            "ci_low": round(obs_diff, 6),
            "ci_high": round(obs_diff, 6),
            "boot_p_value": 1.0,
            "n_queries": n_q,
            "n_repos": k,
        }

    rng = np.random.default_rng(int(seed))
    lens = np.asarray([a.shape[0] for a in arrs], dtype=np.int64)
    max_m = int(lens.max())
    mat = np.zeros((k, max_m), dtype=np.float64)
    for c_i, c_arr in enumerate(arrs):
        mat[c_i, : c_arr.shape[0]] = c_arr

    # Batch vectorized two-stage cluster bootstrap (repos then queries within repo)
    boot_diffs = np.empty(n_resamples, dtype=np.float64)
    batch_sz = min(512, n_resamples)
    pos = 0
    col_grid = np.arange(max_m, dtype=np.int64)[None, None, :]
    while pos < n_resamples:
        b = min(batch_sz, n_resamples - pos)
        picked_c = rng.integers(0, k, size=(b, k))
        picked_l = lens[picked_c]  # (b, k)
        # Draw Stage-2 within-cluster query indices via uniform scale
        u = rng.random(size=(b, k, max_m))
        q_idx = np.minimum(
            (u * picked_l[:, :, None]).astype(np.int64), np.maximum(0, picked_l[:, :, None] - 1)
        )
        gathered = mat[picked_c[:, :, None], q_idx]
        mask = col_grid < picked_l[:, :, None]
        sums = np.where(mask, gathered, 0.0).sum(axis=(1, 2))
        cnts = picked_l.sum(axis=1)
        boot_diffs[pos : pos + b] = np.where(cnts > 0, sums / np.maximum(1, cnts), 0.0)
        pos += b

    boot_sorted = np.sort(boot_diffs)
    ci_low = float(np.percentile(boot_sorted, 2.5))
    ci_high = float(np.percentile(boot_sorted, 97.5))

    # Two-sided paired percentile bootstrap p-value testing H0: diff == 0
    le_zero = float(np.mean(boot_sorted <= 0.0))
    ge_zero = float(np.mean(boot_sorted >= 0.0))
    boot_p = min(1.0, max(1.0 / (n_resamples + 1), 2.0 * min(le_zero, ge_zero)))

    return {
        "mean_a": round(mean_a, 6),
        "mean_b": round(mean_b, 6),
        "mean_diff": round(obs_diff, 6),
        "rel_gain_pct": round(rel_gain, 3),
        "ci_low": round(ci_low, 6),
        "ci_high": round(ci_high, 6),
        "boot_p_value": round(boot_p, 6),
        "n_queries": n_q,
        "n_repos": k,
    }


def per_repo_paired_summary(paired_items: list[tuple[str, float, float]]) -> dict[str, Any]:
    """Per-repo mean delta, Cohen's d on per-repo means, and Wilcoxon signed-rank p-value."""
    if not paired_items:
        return {
            "n_repos": 0,
            "repo_mean_diff": 0.0,
            "cohens_d_repo": 0.0,
            "wilcoxon_p_value": 1.0,
            "per_repo": {},
        }
    by_repo_a: dict[str, list[float]] = {}
    by_repo_b: dict[str, list[float]] = {}
    for repo, a, b in paired_items:
        by_repo_a.setdefault(str(repo), []).append(float(a))
        by_repo_b.setdefault(str(repo), []).append(float(b))

    repos = sorted(by_repo_a.keys())
    means_a = [sum(by_repo_a[r]) / len(by_repo_a[r]) for r in repos]
    means_b = [sum(by_repo_b[r]) / len(by_repo_b[r]) for r in repos]
    deltas = [a - b for a, b in zip(means_a, means_b, strict=True)]

    mean_d = sum(deltas) / len(deltas)
    if len(deltas) > 1:
        var_d = sum((d - mean_d) ** 2 for d in deltas) / (len(deltas) - 1)
        sd_d = math.sqrt(max(0.0, var_d))
        cohens_d = (mean_d / sd_d) if sd_d > 1e-12 else 0.0
    else:
        cohens_d = 0.0

    wil_p = paired_wilcoxon(means_a, means_b)
    per_repo = {
        r: {
            "mean_a": round(a, 6),
            "mean_b": round(b, 6),
            "delta": round(d, 6),
            "n_queries": len(by_repo_a[r]),
        }
        for r, a, b, d in zip(repos, means_a, means_b, deltas, strict=True)
    }
    return {
        "n_repos": len(repos),
        "repo_mean_diff": round(mean_d, 6),
        "cohens_d_repo": round(cohens_d, 6),
        "wilcoxon_p_value": round(float(wil_p), 6),
        "per_repo": per_repo,
    }


def compare_systems_paired(
    hypothesis_id: str,
    name_a: str,
    name_b: str,
    paired_items: list[tuple[str, float, float]],
    *,
    n_resamples: int = 10000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """Run complete paired cluster-bootstrap + per-repo Wilcoxon/Cohen's d comparison."""
    boot = two_stage_cluster_bootstrap(paired_items, n_resamples=n_resamples, seed=seed)
    repo_stats = per_repo_paired_summary(paired_items)
    return {
        "hypothesis": hypothesis_id,
        "system_a": name_a,
        "system_b": name_b,
        **boot,
        "cohens_d_repo": repo_stats["cohens_d_repo"],
        "wilcoxon_p_value": repo_stats["wilcoxon_p_value"],
        "repo_mean_diff": repo_stats["repo_mean_diff"],
    }


def holm_bonferroni_family(
    contrasts: list[dict[str, Any]],
    *,
    alpha: float = 0.05,
    p_key: str = "wilcoxon_p_value",
) -> list[dict[str, Any]]:
    """Apply Holm-Bonferroni correction across a pre-registered family of hypothesis dicts."""
    raw_p = [float(c.get(p_key, 1.0)) for c in contrasts]
    adj_wil = holm_adjust(raw_p)
    adj_boot = holm_adjust([float(c.get("boot_p_value", 1.0)) for c in contrasts])
    out: list[dict[str, Any]] = []
    for c, pw, pb in zip(contrasts, adj_wil, adj_boot, strict=True):
        row = dict(c)
        row["holm_wilcoxon_p"] = round(float(pw), 6)
        row["holm_boot_p"] = round(float(pb), 6)
        row["reject_holm_wilcoxon"] = bool(pw < alpha)
        row["reject_holm_boot"] = bool(pb < alpha)
        out.append(row)
    return out


def interaction_contrast_ci(
    sub_high: list[tuple[str, float, float]],
    sub_low: list[tuple[str, float, float]],
    *,
    n_resamples: int = 10000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """Cluster bootstrap 95% CI on interaction contrast Delta(high) - Delta(low) (H2)."""
    by_repo_hi: dict[str, list[float]] = {}
    by_repo_lo: dict[str, list[float]] = {}
    for r, a, b in sub_high:
        by_repo_hi.setdefault(str(r), []).append(float(a) - float(b))
    for r, a, b in sub_low:
        by_repo_lo.setdefault(str(r), []).append(float(a) - float(b))

    obs_hi = (sum(a - b for _, a, b in sub_high) / len(sub_high)) if sub_high else 0.0
    obs_lo = (sum(a - b for _, a, b in sub_low) / len(sub_low)) if sub_low else 0.0
    obs_ic = obs_hi - obs_lo

    repos = sorted(set(by_repo_hi.keys()) | set(by_repo_lo.keys()))
    k = len(repos)
    if k <= 1 or n_resamples <= 0 or not sub_high or not sub_low:
        return {
            "delta_high": round(obs_hi, 6),
            "delta_low": round(obs_lo, 6),
            "interaction_contrast": round(obs_ic, 6),
            "ci_low": round(obs_ic, 6),
            "ci_high": round(obs_ic, 6),
            "n_high": len(sub_high),
            "n_low": len(sub_low),
            "n_repos": k,
        }

    hi_arrs = [np.asarray(by_repo_hi.get(r, []), dtype=np.float64) for r in repos]
    lo_arrs = [np.asarray(by_repo_lo.get(r, []), dtype=np.float64) for r in repos]
    rng = np.random.default_rng(int(seed) + 17)
    boot = np.empty(n_resamples, dtype=np.float64)
    for b_idx in range(n_resamples):
        picks = rng.integers(0, k, size=k)
        s_hi, c_hi = 0.0, 0
        s_lo, c_lo = 0.0, 0
        for ci in picks:
            ha = hi_arrs[int(ci)]
            if ha.shape[0] > 0:
                qp = rng.integers(0, ha.shape[0], size=ha.shape[0])
                s_hi += float(ha[qp].sum())
                c_hi += ha.shape[0]
            la = lo_arrs[int(ci)]
            if la.shape[0] > 0:
                qp = rng.integers(0, la.shape[0], size=la.shape[0])
                s_lo += float(la[qp].sum())
                c_lo += la.shape[0]
        m_hi = (s_hi / c_hi) if c_hi else obs_hi
        m_lo = (s_lo / c_lo) if c_lo else obs_lo
        boot[b_idx] = m_hi - m_lo

    boot.sort()
    return {
        "delta_high": round(obs_hi, 6),
        "delta_low": round(obs_lo, 6),
        "interaction_contrast": round(obs_ic, 6),
        "ci_low": round(float(np.percentile(boot, 2.5)), 6),
        "ci_high": round(float(np.percentile(boot, 97.5)), 6),
        "n_high": len(sub_high),
        "n_low": len(sub_low),
        "n_repos": k,
    }


def compute_mde_power(
    *,
    n_repos: int = 22,
    queries_per_repo: float = 8.0,
    icc: float = 0.10,
    sd_delta: float = 0.18,
    alpha: float = 0.05 / 3.0,
    power: float = 0.80,
) -> dict[str, Any]:
    """Compute clustered Minimum Detectable Effect (MDE) in NDCG@10 units cleanly."""
    from scipy.stats import norm  # type: ignore[import-untyped]

    deff = 1.0 + max(0.0, queries_per_repo - 1.0) * max(0.0, min(1.0, icc))
    n_total = max(1.0, float(n_repos) * float(queries_per_repo))
    n_eff = n_total / deff
    z_alpha = float(norm.ppf(1.0 - alpha / 2.0))
    z_power = float(norm.ppf(power))
    mde = (z_alpha + z_power) * sd_delta / math.sqrt(n_eff)
    caution = mde > 0.07
    return {
        "n_repos": n_repos,
        "queries_per_repo": round(queries_per_repo, 2),
        "n_queries_total": int(round(n_total)),
        "icc": round(icc, 4),
        "design_effect": round(deff, 4),
        "n_effective": round(n_eff, 2),
        "sd_delta": round(sd_delta, 4),
        "alpha": round(alpha, 6),
        "power_target": round(power, 3),
        "mde_ndcg10": round(mde, 6),
        "underpowered_caution": caution,
        "caution_message": (
            f"MDE={mde:.3f} > 0.07 NDCG@10 threshold; sample underpowered for small gains."
            if caution
            else f"MDE={mde:.3f} <= 0.07 NDCG@10 threshold; adequate sensitivity."
        ),
    }


def simulate_statistics(
    *,
    n_sims: int = 200,
    n_repos: int = 22,
    queries_per_repo: int = 8,
    effect_planted: float = 0.08,
    icc: float = 0.10,
    sd_total: float = 0.18,
    boot_resamples: int = 400,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """Monte Carlo calibration check: Type-I error (~0.05) under H0 & power under planted H1."""
    rng = np.random.default_rng(int(seed))
    sigma_repo = math.sqrt(icc) * sd_total
    sigma_q = math.sqrt(max(1e-9, (1.0 - icc))) * sd_total

    def _run_regime(effect: float) -> dict[str, Any]:
        rej_wil = 0
        rej_boot = 0
        ci_covers = 0
        est_diffs: list[float] = []
        for s_idx in range(n_sims):
            repo_eff = rng.normal(0.0, sigma_repo, size=n_repos)
            paired: list[tuple[str, float, float]] = []
            for r_i in range(n_repos):
                q_noise = rng.normal(0.0, sigma_q, size=queries_per_repo)
                deltas = effect + repo_eff[r_i] + q_noise
                for d_val in deltas:
                    paired.append((f"r{r_i}", 0.50 + float(d_val), 0.50))
            res = compare_systems_paired(
                "SIM",
                "A",
                "B",
                paired,
                n_resamples=boot_resamples,
                seed=seed + s_idx + 1,
            )
            est_diffs.append(float(res["mean_diff"]))
            if float(res["wilcoxon_p_value"]) < 0.05:
                rej_wil += 1
            if float(res["boot_p_value"]) < 0.05:
                rej_boot += 1
            if float(res["ci_low"]) <= effect <= float(res["ci_high"]):
                ci_covers += 1
        return {
            "true_effect": effect,
            "n_sims": n_sims,
            "mean_estimated_diff": round(sum(est_diffs) / len(est_diffs), 6),
            "wilcoxon_rejection_rate": round(rej_wil / n_sims, 4),
            "bootstrap_rejection_rate": round(rej_boot / n_sims, 4),
            "ci_95_coverage": round(ci_covers / n_sims, 4),
        }

    null_res = _run_regime(0.0)
    alt_res = _run_regime(effect_planted)
    return {
        "seed": seed,
        "n_repos": n_repos,
        "queries_per_repo": queries_per_repo,
        "icc": icc,
        "sd_total": sd_total,
        "null_calibration": null_res,
        "planted_power": alt_res,
        "type1_ok": 0.01 <= null_res["wilcoxon_rejection_rate"] <= 0.09
        and 0.01 <= null_res["bootstrap_rejection_rate"] <= 0.09,
        "power_ok": alt_res["wilcoxon_rejection_rate"] >= 0.70,
    }

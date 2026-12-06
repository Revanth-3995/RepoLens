"""Unit and Monte Carlo calibration tests for Task D2 statistical engine."""

from __future__ import annotations

from repolens.exp.stats import (
    compare_systems_paired,
    compute_mde_power,
    holm_bonferroni_family,
    interaction_contrast_ci,
    simulate_statistics,
)


def test_paired_stats_holm_interaction_and_mde() -> None:
    paired_strong = [
        (f"r{i // 4}", 0.70 + 0.01 * (i // 4) + 0.005 * (i % 4), 0.52) for i in range(40)
    ]
    paired_weak = [(f"r{i // 4}", 0.53 + 0.002 * (i // 4), 0.52) for i in range(40)]
    c1 = compare_systems_paired("H1", "B7", "B6", paired_strong, n_resamples=500, seed=20260101)
    c2 = compare_systems_paired("H1b", "B7", "B3", paired_strong, n_resamples=500, seed=20260101)
    c3 = compare_systems_paired("H1c", "B7", "B4", paired_weak, n_resamples=500, seed=20260101)
    assert c1["ci_low"] > 0.0
    assert c1["cohens_d_repo"] > 0.0

    fam = holm_bonferroni_family([c1, c2, c3], alpha=0.05)
    assert fam[0]["reject_holm_wilcoxon"] is True
    assert fam[2]["holm_wilcoxon_p"] >= fam[2]["wilcoxon_p_value"]

    ic = interaction_contrast_ci(paired_strong, paired_weak, n_resamples=400, seed=20260101)
    assert ic["interaction_contrast"] > 0.15
    assert ic["ci_low"] > 0.0

    pw_hi = compute_mde_power(n_repos=10, queries_per_repo=5, icc=0.15, sd_delta=0.22)
    assert "mde_ndcg10" in pw_hi
    assert pw_hi["underpowered_caution"] is True
    pw_lo = compute_mde_power(n_repos=30, queries_per_repo=15, icc=0.05, sd_delta=0.12)
    assert pw_lo["underpowered_caution"] is False


def test_monte_carlo_type1_and_planted_power() -> None:
    sim = simulate_statistics(
        n_sims=120,
        n_repos=22,
        queries_per_repo=8,
        effect_planted=0.10,
        icc=0.10,
        sd_total=0.18,
        boot_resamples=300,
        seed=20260101,
    )
    assert sim["type1_ok"] is True
    assert sim["power_ok"] is True
    assert sim["null_calibration"]["ci_95_coverage"] >= 0.88

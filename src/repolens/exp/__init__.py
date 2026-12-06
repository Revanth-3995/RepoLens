"""RepoLens Phase 4 experiment runner, statistics engine, guards, and paper artifacts."""

from repolens.exp.guards import (
    check_final_test_lock,
    compute_analysis_plan_digest,
    evaluate_final_preconditions,
    require_final_preconditions,
    sign_analysis_plan,
)
from repolens.exp.report import generate_phase4_report
from repolens.exp.runner import (
    PRIMARY_EDGE_KINDS,
    run_e1_main,
    run_e2_controls,
    run_e3_edge_kinds,
    run_e4_degradation,
    run_e5_stratification,
    run_e6_pooling,
    run_e7_dense_hybrid,
    run_final_test_evaluation,
    run_x1_x7_diagnostics,
)
from repolens.exp.stats import (
    DEFAULT_STATS_SEED,
    compare_systems_paired,
    compute_mde_power,
    holm_bonferroni_family,
    interaction_contrast_ci,
    per_repo_paired_summary,
    simulate_statistics,
    two_stage_cluster_bootstrap,
)
from repolens.exp.swebench_e9 import run_e9_swebench_transfer

__all__ = [
    "DEFAULT_STATS_SEED",
    "PRIMARY_EDGE_KINDS",
    "check_final_test_lock",
    "compare_systems_paired",
    "compute_analysis_plan_digest",
    "compute_mde_power",
    "evaluate_final_preconditions",
    "generate_phase4_report",
    "holm_bonferroni_family",
    "interaction_contrast_ci",
    "per_repo_paired_summary",
    "require_final_preconditions",
    "run_e1_main",
    "run_e2_controls",
    "run_e3_edge_kinds",
    "run_e4_degradation",
    "run_e5_stratification",
    "run_e6_pooling",
    "run_e7_dense_hybrid",
    "run_e9_swebench_transfer",
    "run_final_test_evaluation",
    "run_x1_x7_diagnostics",
    "sign_analysis_plan",
    "simulate_statistics",
    "two_stage_cluster_bootstrap",
]


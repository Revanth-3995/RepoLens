"""RepoLens Phase 3 human QA benchmark splits, pooling, blind annotation, and checks."""

from repolens.qa.benchmark import (
    ALLOWED_CATEGORIES,
    build_annotation_pool,
    compute_benchmark_stats,
    compute_inter_rater_agreement,
    compute_statistical_power,
    freeze_benchmark,
    generate_adjudication_pack,
    generate_label_pack,
    init_question_stubs,
    merge_labels,
    qa_status_dashboard,
    validate_questions,
    verify_qrels,
)
from repolens.qa.splits import (
    O1_QUOTAS,
    O2_TEST_QUOTAS,
    freeze_ml_splits,
    guard_test_split,
    select_benchmark_corpus,
    verify_splits_lock,
    verify_test_parse_quality,
)

__all__ = [
    "ALLOWED_CATEGORIES",
    "O1_QUOTAS",
    "O2_TEST_QUOTAS",
    "build_annotation_pool",
    "compute_benchmark_stats",
    "compute_inter_rater_agreement",
    "compute_statistical_power",
    "freeze_benchmark",
    "freeze_ml_splits",
    "generate_adjudication_pack",
    "generate_label_pack",
    "guard_test_split",
    "init_question_stubs",
    "merge_labels",
    "qa_status_dashboard",
    "select_benchmark_corpus",
    "validate_questions",
    "verify_qrels",
    "verify_splits_lock",
    "verify_test_parse_quality",
]

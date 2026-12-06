"""Supervised retrieval ranker training, nested CV, and inference (Phase 4)."""

from repolens.rank.cv import (
    assert_repo_disjoint,
    evaluate_predicted_queries,
    fit_final_trainval_model,
    predict_with_model,
    run_nested_cv,
    score_query_end_to_end,
    select_primary_learner,
)
from repolens.rank.dataset import RankDataset, build_rank_dataset, load_feature_rows
from repolens.rank.families import (
    BASE_FAMILIES,
    DENSE_POOL_FEATURES,
    RESERVED_SYSTEMS,
    X2_ABLATION_GRID,
    family_of_feature,
    features_for_system,
    resolve_system_families,
)
from repolens.rank.learners import (
    ALL_LEARNERS,
    DEFAULT_SEED,
    O10_LEARNERS,
    TrainedRanker,
    fit_learner,
    hyperparameter_grid,
    rows_to_matrix,
)

__all__ = [
    "ALL_LEARNERS",
    "BASE_FAMILIES",
    "DEFAULT_SEED",
    "DENSE_POOL_FEATURES",
    "O10_LEARNERS",
    "RESERVED_SYSTEMS",
    "RankDataset",
    "TrainedRanker",
    "X2_ABLATION_GRID",
    "assert_repo_disjoint",
    "build_rank_dataset",
    "evaluate_predicted_queries",
    "family_of_feature",
    "features_for_system",
    "fit_final_trainval_model",
    "fit_learner",
    "hyperparameter_grid",
    "load_feature_rows",
    "predict_with_model",
    "resolve_system_families",
    "rows_to_matrix",
    "run_nested_cv",
    "score_query_end_to_end",
    "select_primary_learner",
]


"""Supervised retrieval ranker training, nested CV, and inference (Phase 4)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from repolens.rank.families import (
    BASE_FAMILIES,
    DENSE_POOL_FEATURES,
    RESERVED_SYSTEMS,
    X2_ABLATION_GRID,
    family_of_feature,
    features_for_system,
    resolve_system_families,
)

if TYPE_CHECKING:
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
    from repolens.rank.learners import (
        ALL_LEARNERS,
        DEFAULT_SEED,
        O10_LEARNERS,
        TrainedRanker,
        fit_learner,
        hyperparameter_grid,
        rows_to_matrix,
    )

_CV_EXPORTS = frozenset(
    {
        "assert_repo_disjoint",
        "evaluate_predicted_queries",
        "fit_final_trainval_model",
        "predict_with_model",
        "run_nested_cv",
        "score_query_end_to_end",
        "select_primary_learner",
    }
)
_DATASET_EXPORTS = frozenset({"RankDataset", "build_rank_dataset", "load_feature_rows"})
_LEARNER_EXPORTS = frozenset(
    {
        "ALL_LEARNERS",
        "DEFAULT_SEED",
        "O10_LEARNERS",
        "TrainedRanker",
        "fit_learner",
        "hyperparameter_grid",
        "rows_to_matrix",
    }
)


def __getattr__(name: str) -> Any:
    """Lazy-load numpy/scikit-learn/lightgbm ranker submodules on demand (`A6` core purity)."""
    if name in _CV_EXPORTS:
        from repolens.rank import cv

        return getattr(cv, name)
    if name in _DATASET_EXPORTS:
        from repolens.rank import dataset

        return getattr(dataset, name)
    if name in _LEARNER_EXPORTS:
        from repolens.rank import learners

        return getattr(learners, name)
    raise AttributeError(f"module 'repolens.rank' has no attribute '{name}'")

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


"""Deterministic ranker learners (LR, LightGBM GBDT, LightGBM LambdaMART, Reg) per O10."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

O10_LEARNERS: tuple[str, ...] = ("lr", "lgbm_gbdt", "lgbm_ranker")
ALL_LEARNERS: tuple[str, ...] = ("lr", "lgbm_gbdt", "lgbm_ranker", "lgbm_reg")

DEFAULT_SEED = 20260101


def hyperparameter_grid(learner: str) -> list[dict[str, Any]]:
    """Return exact O10 hyperparameter grid in deterministic sorted order."""
    lname = learner.lower()
    if lname == "lr":
        return [{"C": float(c)} for c in (0.01, 0.1, 1.0, 10.0)]
    if lname in {"lgbm_gbdt", "lgbm_ranker", "lgbm_reg"}:
        grid: list[dict[str, Any]] = []
        for nl, mdl, lr_val, ff, l2 in itertools.product(
            (4, 8),
            (20, 50),
            (0.03, 0.1),
            (0.7, 1.0),
            (1.0, 10.0),
        ):
            grid.append(
                {
                    "num_leaves": nl,
                    "min_data_in_leaf": mdl,
                    "learning_rate": lr_val,
                    "feature_fraction": ff,
                    "lambda_l2": l2,
                }
            )
        return grid
    raise ValueError(f"Unknown learner '{learner}'; expected one of {ALL_LEARNERS}")


def rows_to_matrix(rows: list[dict[str, Any]], feature_names: tuple[str, ...]) -> np.ndarray:
    """Convert row dicts to float64 design matrix without copying unseen columns."""
    if not rows:
        return np.zeros((0, len(feature_names)), dtype=np.float64)
    return np.asarray(
        [[float(r.get(col, 0.0)) for col in feature_names] for r in rows],
        dtype=np.float64,
    )


def compute_query_groups(rows: list[dict[str, Any]]) -> list[int]:
    """Compute contiguous query group sizes for LGBMRanker (rows must be grouped by query_id)."""
    if not rows:
        return []
    groups: list[int] = []
    cur_qid: str | None = None
    cur_cnt = 0
    for r in rows:
        q = str(r["query_id"])
        if cur_qid is None or q != cur_qid:
            if cur_cnt > 0:
                groups.append(cur_cnt)
            cur_qid = q
            cur_cnt = 1
        else:
            cur_cnt += 1
    if cur_cnt > 0:
        groups.append(cur_cnt)
    return groups


def sort_rows_for_grouping(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deterministically group candidate rows by (repo, query_id, doc_id)."""
    return sorted(rows, key=lambda r: (str(r["repo"]), str(r["query_id"]), str(r["doc_id"])))


@dataclass(slots=True)
class TrainedRanker:
    """Pure-JSON-serializable deterministic ranker artifact."""

    system: str
    learner: str
    feature_names: tuple[str, ...]
    params: dict[str, Any]
    seed: int
    n_estimators_used: int = 0
    # LR parameters
    lr_coef: list[float] = field(default_factory=list)
    lr_intercept: float = 0.0
    scaler_mean: list[float] = field(default_factory=list)
    scaler_scale: list[float] = field(default_factory=list)
    # LightGBM booster string
    lgbm_model_str: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    _booster_cache: lgb.Booster | None = field(default=None, init=False, repr=False)

    def _get_booster(self) -> lgb.Booster:
        if self._booster_cache is None:
            if not self.lgbm_model_str:
                raise RuntimeError("Missing lgbm_model_str in TrainedRanker")
            self._booster_cache = lgb.Booster(model_str=self.lgbm_model_str)
        return self._booster_cache

    def predict_scores(self, x_mat: np.ndarray) -> np.ndarray:
        """Predict deterministic relevance scores for candidate matrix x_mat."""
        if x_mat.shape[0] == 0:
            return np.zeros((0,), dtype=np.float64)
        lname = self.learner.lower()
        if lname == "lr":
            mean = np.asarray(self.scaler_mean, dtype=np.float64)
            scale = np.asarray(self.scaler_scale, dtype=np.float64)
            safe_scale = np.where(scale == 0.0, 1.0, scale)
            xs = (x_mat - mean) / safe_scale
            coef = np.asarray(self.lr_coef, dtype=np.float64)
            logits = xs @ coef + float(self.lr_intercept)
            # Sigmoid probabilities (monotonically equivalent to logits, bounded in (0,1))
            clipped = np.clip(logits, -50.0, 50.0)
            return 1.0 / (1.0 + np.exp(-clipped))
        booster = self._get_booster()
        preds = np.asarray(booster.predict(x_mat), dtype=np.float64)
        return preds.reshape(-1)

    def explain_contributions(self, x_mat: np.ndarray) -> list[dict[str, float]]:
        """Return per-candidate per-feature contributions (coef*x for LR; TreeSHAP for LGBM)."""
        if x_mat.shape[0] == 0:
            return []
        lname = self.learner.lower()
        if lname == "lr":
            mean = np.asarray(self.scaler_mean, dtype=np.float64)
            scale = np.asarray(self.scaler_scale, dtype=np.float64)
            safe_scale = np.where(scale == 0.0, 1.0, scale)
            xs = (x_mat - mean) / safe_scale
            coef = np.asarray(self.lr_coef, dtype=np.float64)
            contrib_mat = xs * coef
        else:
            booster = self._get_booster()
            raw = np.asarray(booster.predict(x_mat, pred_contrib=True), dtype=np.float64)
            contrib_mat = raw[:, : len(self.feature_names)]

        out: list[dict[str, float]] = []
        for i in range(contrib_mat.shape[0]):
            row_d = {
                fname: float(round(float(contrib_mat[i, j]), 8))
                for j, fname in enumerate(self.feature_names)
            }
            out.append(row_d)
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "system": self.system,
            "learner": self.learner,
            "feature_names": list(self.feature_names),
            "params": self.params,
            "seed": self.seed,
            "n_estimators_used": self.n_estimators_used,
            "lr_coef": [round(float(v), 12) for v in self.lr_coef],
            "lr_intercept": round(float(self.lr_intercept), 12),
            "scaler_mean": [round(float(v), 12) for v in self.scaler_mean],
            "scaler_scale": [round(float(v), 12) for v in self.scaler_scale],
            "lgbm_model_str": self.lgbm_model_str,
            "metadata": self.metadata,
        }

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def model_hash(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()[:16]

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.canonical_json() + "\n", encoding="utf-8")
        return path

    @classmethod
    def load(cls, path: Path) -> TrainedRanker:
        d = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            system=str(d["system"]),
            learner=str(d["learner"]),
            feature_names=tuple(str(x) for x in d["feature_names"]),
            params=dict(d["params"]),
            seed=int(d["seed"]),
            n_estimators_used=int(d.get("n_estimators_used", 0)),
            lr_coef=[float(v) for v in d.get("lr_coef", [])],
            lr_intercept=float(d.get("lr_intercept", 0.0)),
            scaler_mean=[float(v) for v in d.get("scaler_mean", [])],
            scaler_scale=[float(v) for v in d.get("scaler_scale", [])],
            lgbm_model_str=str(d.get("lgbm_model_str", "")),
            metadata=dict(d.get("metadata", {})),
        )


def _deterministic_lgb_kwargs(params: dict[str, Any], seed: int) -> dict[str, Any]:
    return {
        "num_leaves": int(params.get("num_leaves", 8)),
        "min_data_in_leaf": int(params.get("min_data_in_leaf", 20)),
        "learning_rate": float(params.get("learning_rate", 0.05)),
        "feature_fraction": float(params.get("feature_fraction", 1.0)),
        "lambda_l2": float(params.get("lambda_l2", 1.0)),
        "n_estimators": int(params.get("n_estimators", 300)),
        "num_threads": 1,
        "deterministic": True,
        "force_col_wise": True,
        "random_state": int(seed),
        "feature_fraction_seed": int(seed),
        "bagging_seed": int(seed),
        "data_random_seed": int(seed),
        "verbosity": -1,
    }


def fit_learner(
    *,
    system: str,
    learner: str,
    feature_names: tuple[str, ...],
    train_rows: list[dict[str, Any]],
    params: dict[str, Any],
    val_rows: list[dict[str, Any]] | None = None,
    seed: int = DEFAULT_SEED,
    metadata: dict[str, Any] | None = None,
) -> TrainedRanker:
    """Fit one deterministic ranker model strictly on `train_rows` (standardisation inside fold)."""
    ordered_train = sort_rows_for_grouping(train_rows)
    x_train = rows_to_matrix(ordered_train, feature_names)
    y_grade = np.asarray([int(r["relevance"]) for r in ordered_train], dtype=np.int32)
    y_bin = (y_grade > 0).astype(np.int32)
    lname = learner.lower()

    if lname == "lr":
        scaler = StandardScaler()
        if x_train.shape[0] > 0:
            x_scaled = scaler.fit_transform(x_train)
            mean_list = [float(v) for v in scaler.mean_]
            scale_list = [float(v if v > 0 else 1.0) for v in scaler.scale_]
        else:
            x_scaled = x_train
            mean_list = [0.0] * len(feature_names)
            scale_list = [1.0] * len(feature_names)

        # Fallback to zero weights cleanly if single-class pathological slice
        if len(np.unique(y_bin)) < 2:
            coef_list = [0.0] * len(feature_names)
            prior = float(np.mean(y_bin)) if len(y_bin) else 0.0
            clipped_p = min(max(prior, 1e-6), 1.0 - 1e-6)
            intercept = float(math.log(clipped_p / (1.0 - clipped_p)))
        else:
            clf = LogisticRegression(
                C=float(params.get("C", 1.0)),
                class_weight="balanced",
                solver="lbfgs",
                max_iter=1000,
                random_state=int(seed),
            )
            clf.fit(x_scaled, y_bin)
            coef_list = [float(v) for v in clf.coef_[0]]
            intercept = float(clf.intercept_[0])

        return TrainedRanker(
            system=system,
            learner="lr",
            feature_names=feature_names,
            params=dict(params),
            seed=seed,
            n_estimators_used=1,
            lr_coef=coef_list,
            lr_intercept=intercept,
            scaler_mean=mean_list,
            scaler_scale=scale_list,
            metadata=dict(metadata or {}),
        )

    lgb_kw = _deterministic_lgb_kwargs(params, seed)
    has_val = bool(val_rows)
    ordered_val = sort_rows_for_grouping(val_rows or [])
    x_val = rows_to_matrix(ordered_val, feature_names) if has_val else None
    yv_grade = (
        np.asarray([int(r["relevance"]) for r in ordered_val], dtype=np.int32) if has_val else None
    )
    yv_bin = (yv_grade > 0).astype(np.int32) if yv_grade is not None else None

    if lname == "lgbm_gbdt":
        est = lgb.LGBMClassifier(objective="binary", **lgb_kw)
        if (
            x_val is not None
            and yv_bin is not None
            and x_val.shape[0] > 0
            and len(np.unique(yv_bin)) >= 2
        ):
            est.fit(
                x_train,
                y_bin,
                eval_set=[(x_val, yv_bin)],
                callbacks=[lgb.early_stopping(stopping_rounds=20, verbose=False)],
            )
            n_used = int(getattr(est, "best_iteration_", 0) or lgb_kw["n_estimators"])
        else:
            est.fit(x_train, y_bin)
            n_used = int(lgb_kw["n_estimators"])
        return TrainedRanker(
            system=system,
            learner="lgbm_gbdt",
            feature_names=feature_names,
            params=dict(params),
            seed=seed,
            n_estimators_used=n_used,
            lgbm_model_str=est.booster_.model_to_string(),
            metadata=dict(metadata or {}),
        )

    if lname == "lgbm_reg":
        est_reg = lgb.LGBMRegressor(objective="regression", **lgb_kw)
        y_float = y_grade.astype(np.float64)
        if x_val is not None and yv_grade is not None and x_val.shape[0] > 0:
            est_reg.fit(
                x_train,
                y_float,
                eval_set=[(x_val, yv_grade.astype(np.float64))],
                callbacks=[lgb.early_stopping(stopping_rounds=20, verbose=False)],
            )
            n_used = int(getattr(est_reg, "best_iteration_", 0) or lgb_kw["n_estimators"])
        else:
            est_reg.fit(x_train, y_float)
            n_used = int(lgb_kw["n_estimators"])
        return TrainedRanker(
            system=system,
            learner="lgbm_reg",
            feature_names=feature_names,
            params=dict(params),
            seed=seed,
            n_estimators_used=n_used,
            lgbm_model_str=est_reg.booster_.model_to_string(),
            metadata=dict(metadata or {}),
        )

    if lname == "lgbm_ranker":
        grp_train = compute_query_groups(ordered_train)
        est_rk = lgb.LGBMRanker(
            objective="lambdarank",
            label_gain=[0, 1, 3],
            lambdarank_truncation_level=20,
            eval_at=[10],
            **lgb_kw,
        )
        grp_val = compute_query_groups(ordered_val) if has_val else []
        if x_val is not None and yv_grade is not None and grp_val and len(np.unique(yv_grade)) >= 2:
            est_rk.fit(
                x_train,
                y_grade,
                group=grp_train,
                eval_set=[(x_val, yv_grade)],
                eval_group=[grp_val],
                callbacks=[lgb.early_stopping(stopping_rounds=20, verbose=False)],
            )
            n_used = int(getattr(est_rk, "best_iteration_", 0) or lgb_kw["n_estimators"])
        else:
            est_rk.fit(x_train, y_grade, group=grp_train)
            n_used = int(lgb_kw["n_estimators"])
        return TrainedRanker(
            system=system,
            learner="lgbm_ranker",
            feature_names=feature_names,
            params=dict(params),
            seed=seed,
            n_estimators_used=n_used,
            lgbm_model_str=est_rk.booster_.model_to_string(),
            metadata=dict(metadata or {}),
        )

    raise ValueError(f"Unsupported learner '{learner}'")

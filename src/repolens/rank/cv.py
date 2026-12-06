"""Repo-grouped nested cross-validation, O10 learner selection, and O15 scoring."""

from __future__ import annotations

import hashlib
import json
import statistics
from pathlib import Path
from typing import Any

from repolens.eval.retrieval.metrics import evaluate_query_metrics, pool_recall
from repolens.rank.dataset import RankDataset
from repolens.rank.families import features_for_system
from repolens.rank.learners import (
    DEFAULT_SEED,
    O10_LEARNERS,
    TrainedRanker,
    fit_learner,
    hyperparameter_grid,
    rows_to_matrix,
)


def assert_repo_disjoint(
    train_repos: set[str],
    eval_repos: set[str],
    *,
    stage: str,
) -> None:
    """Strictly assert zero repository overlap between training and validation/test sets."""
    overlap = train_repos & eval_repos
    if overlap:
        raise AssertionError(f"Repository leakage detected in {stage}: {sorted(overlap)}")


def score_query_end_to_end(
    pool_scored: list[tuple[str, float, float]],
    b2_order: list[str],
    *,
    setting: str = "end_to_end",
) -> list[str]:
    """Order pool candidates by model score (-bm25f, doc_id ties), then B2 tail (O15)."""
    ordered_pool = sorted(pool_scored, key=lambda x: (-float(x[1]), -float(x[2]), str(x[0])))
    pool_ids = [x[0] for x in ordered_pool]
    if setting == "fixed_pool":
        return pool_ids
    pool_set = set(pool_ids)
    tail = [d for d in b2_order if d not in pool_set]
    return pool_ids + tail


def evaluate_predicted_queries(
    rows_by_qid: dict[str, list[dict[str, Any]]],
    scores_by_qid: dict[str, list[float]],
    dataset: RankDataset,
    *,
    min_rel_mrr: int = 1,
) -> dict[str, dict[str, Any]]:
    """Evaluate per-query end-to-end and fixed-pool retrieval metrics deterministically."""
    per_query: dict[str, dict[str, Any]] = {}
    for qid in sorted(rows_by_qid):
        qrows = rows_by_qid[qid]
        qscores = scores_by_qid[qid]
        qrels = dataset.qrels_by_qid.get(qid, {})
        b2_order = dataset.b2_order_by_qid.get(qid, [str(r["doc_id"]) for r in qrows])
        scored_pool = [
            (str(r["doc_id"]), float(sc), float(r.get("b2_bm25f_score", 0.0)))
            for r, sc in zip(qrows, qscores, strict=True)
        ]
        e2e_ranked = score_query_end_to_end(scored_pool, b2_order, setting="end_to_end")
        pool_ranked = score_query_end_to_end(scored_pool, b2_order, setting="fixed_pool")
        pool_set = set(pool_ranked)

        m_e2e = evaluate_query_metrics(e2e_ranked, qrels, setting="end_to_end")
        m_pool = evaluate_query_metrics(
            e2e_ranked, qrels, setting="fixed_pool", pool_doc_ids=pool_set
        )
        # Strict grade==2 sensitivity metrics
        qrels_g2 = {d: g for d, g in qrels.items() if int(g) >= 2}
        m_g2 = (
            evaluate_query_metrics(e2e_ranked, qrels_g2, setting="end_to_end") if qrels_g2 else None
        )

        qmeta = dataset.query_meta.get(qid, {})
        per_query[qid] = {
            "qid": qid,
            "repo": str(qrows[0]["repo"]) if qrows else str(qmeta.get("repo", "")),
            "language": str(qrows[0].get("language", ""))
            if qrows
            else str(qmeta.get("language", "")),
            "category": str(qmeta.get("category", "")),
            "identifier_bearing": bool(qmeta.get("identifier_bearing", False)),
            "gold_files_count": int(qmeta.get("gold_files_count", 0)),
            "max_gold_grade": int(qmeta.get("max_gold_grade", max(qrels.values(), default=0))),
            "pool_size": len(pool_ranked),
            "pool_recall": pool_recall(pool_ranked, qrels, min_rel=min_rel_mrr),
            "end_to_end": m_e2e,
            "fixed_pool": m_pool,
            "grade2_only": m_g2,
            "top20_docs": e2e_ranked[:20],
            "pool_top_scores": sorted(scored_pool, key=lambda x: (-x[1], -x[2], x[0]))[:20],
        }
    return per_query


def _group_rows_by_qid(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for r in rows:
        grouped.setdefault(str(r["query_id"]), []).append(r)
    for qid in grouped:
        grouped[qid] = sorted(grouped[qid], key=lambda x: str(x["doc_id"]))
    return grouped


def _predict_rows(
    model: TrainedRanker,
    rows: list[dict[str, Any]],
    feature_names: tuple[str, ...],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, list[float]]]:
    by_qid = _group_rows_by_qid(rows)
    scores_by_qid: dict[str, list[float]] = {}
    for qid, qrows in by_qid.items():
        x_mat = rows_to_matrix(qrows, feature_names)
        preds = model.predict_scores(x_mat)
        scores_by_qid[qid] = [float(v) for v in preds]
    return by_qid, scores_by_qid


def _tune_on_inner_folds(
    dataset: RankDataset,
    *,
    system: str,
    learner: str,
    feature_names: tuple[str, ...],
    trainval_repos: list[str],
    repo_folds: dict[str, int],
    seed: int,
    extra_train_rows: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], int, float]:
    """Select best hyperparameters via inner grouped CV over `trainval_repos`."""
    fold_groups: dict[int, set[str]] = {}
    for r in sorted(trainval_repos):
        f = repo_folds.get(r, 0)
        fold_groups.setdefault(f, set()).add(r)

    inner_folds = sorted(fold_groups.keys())
    # If < 2 folds in tiny test fixture, fall back to splitting repos cleanly by sorted index
    if len(inner_folds) < 2 and len(trainval_repos) >= 2:
        fold_groups = {i: {r} for i, r in enumerate(sorted(trainval_repos))}
        inner_folds = sorted(fold_groups.keys())

    grid = hyperparameter_grid(learner)
    best_cfg = dict(grid[0])
    best_score = -1.0
    best_n_est = 100

    for cfg in grid:
        fold_ndcgs: list[float] = []
        fold_iters: list[int] = []
        if len(inner_folds) < 2:
            # Cannot form inner split (single repo edge case)
            best_cfg = dict(cfg)
            best_score = 0.0
            best_n_est = 50
            break

        for val_f in inner_folds:
            val_repos = fold_groups[val_f]
            tr_repos = set(trainval_repos) - val_repos
            assert_repo_disjoint(tr_repos, val_repos, stage="inner CV")

            tr_rows = dataset.split_rows_by_repo(tr_repos, for_training=True)
            if extra_train_rows:
                # Extra rows strictly from non-val / weak_only repos
                extra_set = {str(r["repo"]) for r in extra_train_rows}
                assert_repo_disjoint(extra_set, val_repos, stage="inner CV extra_train")
                tr_rows = tr_rows + extra_train_rows

            val_rows_for_es = dataset.split_rows_by_repo(val_repos, for_training=True)
            val_rows_eval = dataset.split_rows_by_repo(val_repos, for_training=False)
            if not tr_rows or not val_rows_eval:
                continue

            model = fit_learner(
                system=system,
                learner=learner,
                feature_names=feature_names,
                train_rows=tr_rows,
                params=cfg,
                val_rows=val_rows_for_es if val_rows_for_es else None,
                seed=seed,
            )
            by_q, sc_by_q = _predict_rows(model, val_rows_eval, feature_names)
            ev = evaluate_predicted_queries(by_q, sc_by_q, dataset)
            if ev:
                mean_ndcg = sum(v["end_to_end"]["ndcg_10"] for v in ev.values()) / len(ev)
                fold_ndcgs.append(mean_ndcg)
            fold_iters.append(max(1, int(model.n_estimators_used)))

        score = (sum(fold_ndcgs) / len(fold_ndcgs)) if fold_ndcgs else 0.0
        if score > best_score + 1e-12:
            best_score = score
            best_cfg = dict(cfg)
            best_n_est = max(1, int(round(statistics.median(fold_iters)))) if fold_iters else 100

    return best_cfg, best_n_est, max(0.0, best_score)


def run_nested_cv(
    dataset: RankDataset,
    *,
    system: str = "B7",
    learners: tuple[str, ...] = O10_LEARNERS,
    normalized: bool = False,
    seed: int = DEFAULT_SEED,
    cache_dir: Path | None = None,
    repo_subset: set[str] | None = None,
    custom_folds: dict[str, int] | None = None,
    extra_train_rows: list[dict[str, Any]] | None = None,
    feature_names_override: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Run strict repo-grouped outer 5-fold / inner <=4-fold CV across `learners`."""
    feature_names = feature_names_override or features_for_system(system, normalized=normalized)
    extra_tag = str(len(extra_train_rows or []))
    sub_tag = hashlib.sha256(",".join(sorted(repo_subset or [])).encode()).hexdigest()[:8]
    cache_key = hashlib.sha256(
        f"{system}:{','.join(learners)}:{normalized}:{seed}:{dataset.dataset_hash}:{sub_tag}:{extra_tag}".encode()
    ).hexdigest()[:16]
    cache_file = (cache_dir / f"cv_{system}_{cache_key}.json") if cache_dir else None
    if cache_file is not None and cache_file.is_file():
        loaded_cache: dict[str, Any] = json.loads(cache_file.read_text(encoding="utf-8"))
        return loaded_cache

    all_active_repos = sorted({str(r["repo"]) for r in dataset.rows})
    if repo_subset is not None:
        all_active_repos = [r for r in all_active_repos if r in repo_subset]

    # Never train or run CV on TEST or weak_only repos (extra_train_rows handles weak_only)
    cv_repos = [
        r
        for r in all_active_repos
        if r not in dataset.test_repos and r not in dataset.weak_only_repos
    ]
    repo_folds = dict(custom_folds or dataset.folds_by_repo)
    # Assign deterministic fallback folds if running on synthetic fixture without explicit folds
    for idx_r, r in enumerate(cv_repos):
        if r not in repo_folds:
            repo_folds[r] = idx_r % min(5, max(2, len(cv_repos)))

    outer_fold_map: dict[int, set[str]] = {}
    for r in cv_repos:
        outer_fold_map.setdefault(repo_folds[r], set()).add(r)
    outer_folds = sorted(outer_fold_map.keys())
    if len(outer_folds) < 2 and len(cv_repos) >= 2:
        outer_fold_map = {i: {r} for i, r in enumerate(cv_repos)}
        outer_folds = sorted(outer_fold_map.keys())

    learner_results: dict[str, Any] = {}
    for lname in learners:
        oof_per_query: dict[str, Any] = {}
        oof_row_scores: dict[str, float] = {}  # "{qid}::{doc_id}" -> score
        inner_scores: list[float] = []
        fold_records: list[dict[str, Any]] = []

        for out_f in outer_folds:
            test_r = outer_fold_map[out_f]
            train_r = [r for r in cv_repos if r not in test_r]
            assert_repo_disjoint(set(train_r), test_r, stage=f"outer CV fold {out_f}")

            best_cfg, best_n_est, inner_ndcg = _tune_on_inner_folds(
                dataset,
                system=system,
                learner=lname,
                feature_names=feature_names,
                trainval_repos=train_r,
                repo_folds=repo_folds,
                seed=seed + out_f,
                extra_train_rows=extra_train_rows,
            )
            inner_scores.append(inner_ndcg)

            outer_tr_rows = dataset.split_rows_by_repo(train_r, for_training=True)
            if extra_train_rows:
                extra_repos = {str(r["repo"]) for r in extra_train_rows}
                assert_repo_disjoint(extra_repos, test_r, stage=f"outer CV extra fold {out_f}")
                outer_tr_rows = outer_tr_rows + extra_train_rows

            outer_test_rows = dataset.split_rows_by_repo(test_r, for_training=False)
            fit_params = dict(best_cfg)
            if lname.lower() != "lr":
                fit_params["n_estimators"] = best_n_est

            if outer_tr_rows:
                model = fit_learner(
                    system=system,
                    learner=lname,
                    feature_names=feature_names,
                    train_rows=outer_tr_rows,
                    params=fit_params,
                    val_rows=None,
                    seed=seed + out_f,
                    metadata={"outer_fold": out_f, "inner_ndcg10": inner_ndcg},
                )
            else:
                model = fit_learner(
                    system=system,
                    learner="lr",
                    feature_names=feature_names,
                    train_rows=outer_test_rows,
                    params={"C": 1.0},
                    seed=seed,
                )

            by_q, sc_by_q = _predict_rows(model, outer_test_rows, feature_names)
            for qid, qrows in by_q.items():
                for row, sc in zip(qrows, sc_by_q[qid], strict=True):
                    oof_row_scores[f"{qid}::{row['doc_id']}"] = float(sc)
            ev = evaluate_predicted_queries(by_q, sc_by_q, dataset)
            for qid, qres in ev.items():
                qres["outer_fold"] = out_f
                oof_per_query[qid] = qres

            fold_ndcg = (
                sum(v["end_to_end"]["ndcg_10"] for v in ev.values()) / len(ev) if ev else 0.0
            )
            fold_records.append(
                {
                    "outer_fold": out_f,
                    "test_repos": sorted(test_r),
                    "train_repos": sorted(train_r),
                    "best_params": fit_params,
                    "inner_ndcg10": round(inner_ndcg, 6),
                    "oof_ndcg10": round(fold_ndcg, 6),
                    "n_eval_queries": len(ev),
                    "model_hash": model.model_hash(),
                }
            )

        n_q = len(oof_per_query)
        summary = {
            "ndcg_10": (
                round(sum(v["end_to_end"]["ndcg_10"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "mrr_rel1": (
                round(sum(v["end_to_end"]["mrr_rel1"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "mrr_rel2": (
                round(sum(v["end_to_end"]["mrr_rel2"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "recall_10": (
                round(sum(v["end_to_end"]["recall_10"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "recall_20": (
                round(sum(v["end_to_end"]["recall_20"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "precision_5": (
                round(sum(v["end_to_end"]["precision_5"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "fixed_pool_ndcg_10": (
                round(sum(v["fixed_pool"]["ndcg_10"] for v in oof_per_query.values()) / n_q, 6)
                if n_q
                else 0.0
            ),
            "mean_inner_ndcg10": (
                round(sum(inner_scores) / len(inner_scores), 6) if inner_scores else 0.0
            ),
            "n_queries": n_q,
        }
        learner_results[lname] = {
            "learner": lname,
            "summary": summary,
            "folds": fold_records,
            "oof_per_query": oof_per_query,
            "oof_row_scores": oof_row_scores,
        }

    out = {
        "system": system,
        "feature_names": list(feature_names),
        "normalized": normalized,
        "seed": seed,
        "dataset_hash": dataset.dataset_hash,
        "pilot": bool(dataset.metadata.get("pilot", True)),
        "learners": learner_results,
    }
    if cache_file is not None:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(out, indent=2, sort_keys=True), encoding="utf-8")
    return out


def select_primary_learner(
    cv_b6: dict[str, Any],
    cv_b7: dict[str, Any],
    *,
    learners: tuple[str, ...] = O10_LEARNERS,
) -> dict[str, Any]:
    """Select single primary learner via O10: highest mean inner-CV NDCG@10 across B6 & B7."""
    board: list[dict[str, Any]] = []
    for lname in learners:
        s6 = float(cv_b6["learners"][lname]["summary"]["mean_inner_ndcg10"])
        s7 = float(cv_b7["learners"][lname]["summary"]["mean_inner_ndcg10"])
        board.append(
            {
                "learner": lname,
                "b6_inner_ndcg10": round(s6, 6),
                "b7_inner_ndcg10": round(s7, 6),
                "combined_mean_inner_ndcg10": round(0.5 * (s6 + s7), 6),
            }
        )
    winner = max(
        board, key=lambda x: (x["combined_mean_inner_ndcg10"], -learners.index(x["learner"]))
    )
    return {
        "primary_learner": winner["learner"],
        "selection_rule": "max 0.5*(inner_ndcg10(B6) + inner_ndcg10(B7)) on TRAINVAL (O10)",
        "candidates": board,
    }


def fit_final_trainval_model(
    dataset: RankDataset,
    *,
    system: str,
    learner: str,
    normalized: bool = False,
    seed: int = DEFAULT_SEED,
    extra_train_rows: list[dict[str, Any]] | None = None,
    feature_names_override: tuple[str, ...] | None = None,
) -> tuple[TrainedRanker, dict[str, Any]]:
    """Tune via repo-grouped CV on TRAINVAL and refit deterministically on all TRAINVAL repos."""
    feature_names = feature_names_override or features_for_system(system, normalized=normalized)
    cv_repos = sorted(
        {
            str(r["repo"])
            for r in dataset.rows
            if str(r["repo"]) not in dataset.test_repos
            and str(r["repo"]) not in dataset.weak_only_repos
        }
    )
    best_cfg, best_n_est, inner_ndcg = _tune_on_inner_folds(
        dataset,
        system=system,
        learner=learner,
        feature_names=feature_names,
        trainval_repos=cv_repos,
        repo_folds=dataset.folds_by_repo,
        seed=seed,
        extra_train_rows=extra_train_rows,
    )
    train_rows = dataset.split_rows_by_repo(cv_repos, for_training=True)
    if extra_train_rows:
        train_rows = train_rows + extra_train_rows

    fit_params = dict(best_cfg)
    if learner.lower() != "lr":
        fit_params["n_estimators"] = best_n_est

    model = fit_learner(
        system=system,
        learner=learner,
        feature_names=feature_names,
        train_rows=train_rows,
        params=fit_params,
        val_rows=None,
        seed=seed,
        metadata={
            "dataset_hash": dataset.dataset_hash,
            "edge_view": dataset.metadata.get("edge_view", "native"),
            "pilot": bool(dataset.metadata.get("pilot", True)),
            "train_repos": cv_repos,
            "inner_cv_ndcg10": round(inner_ndcg, 6),
        },
    )
    return model, {
        "best_params": fit_params,
        "inner_cv_ndcg10": round(inner_ndcg, 6),
        "model_hash": model.model_hash(),
        "train_repos": cv_repos,
    }


def predict_with_model(
    model: TrainedRanker,
    rows: list[dict[str, Any]],
    dataset: RankDataset,
    *,
    setting: str = "end_to_end",
    explain: bool = False,
) -> dict[str, Any]:
    """Score repo rows with a trained model and return O15 rankings + optional explanations."""
    by_q, sc_by_q = _predict_rows(model, rows, model.feature_names)
    eval_res = evaluate_predicted_queries(by_q, sc_by_q, dataset)
    out_queries: dict[str, Any] = {}
    for qid in sorted(by_q):
        qrows = by_q[qid]
        qscores = sc_by_q[qid]
        b2_order = dataset.b2_order_by_qid.get(qid, [str(r["doc_id"]) for r in qrows])
        scored_pool = [
            (str(r["doc_id"]), float(sc), float(r.get("b2_bm25f_score", 0.0)))
            for r, sc in zip(qrows, qscores, strict=True)
        ]
        ranked_docs = score_query_end_to_end(scored_pool, b2_order, setting=setting)
        contrib_by_doc: dict[str, dict[str, float]] = {}
        if explain and qrows:
            x_mat = rows_to_matrix(qrows, model.feature_names)
            contribs = model.explain_contributions(x_mat)
            for row, cdict in zip(qrows, contribs, strict=True):
                contrib_by_doc[str(row["doc_id"])] = cdict
        out_queries[qid] = {
            "qid": qid,
            "repo": eval_res[qid]["repo"],
            "ranked_docs": ranked_docs,
            "metrics": eval_res[qid].get(setting, eval_res[qid]["end_to_end"]),
            "pool_top_scores": eval_res[qid]["pool_top_scores"],
            "explanations": contrib_by_doc if explain else None,
        }
    return {
        "system": model.system,
        "learner": model.learner,
        "model_hash": model.model_hash(),
        "setting": setting,
        "queries": out_queries,
    }


def score_repo_queries_with_ranker(
    db_file: Path,
    model: TrainedRanker,
    queries: list[tuple[str, str]],
    *,
    edge_view: str = "native",
    top_k: int = 10,
    explain: bool = False,
    dense_model_id: str | None = None,
    cache_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Run O15 candidate-pool + B2 tail scoring on one repository for `(qid, text)`."""
    from repolens.features.extractor import extract_query_candidate_features
    from repolens.retrieve.bm25 import RetrievalIndex
    from repolens.retrieve.dense import DEFAULT_DENSE_MODEL, score_pool_dense
    from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, build_candidate_pool
    from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
    from repolens.store import SQLiteStore
    from repolens.store.views import load_graph_for_edge_view

    cdir = cache_dir if cache_dir is not None else (db_file.parent / "retrieval_cache")
    with SQLiteStore(db_file) as store:
        graph = load_graph_for_edge_view(store, edge_view=edge_view)
    idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
    adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
    docs_by_id = {d.doc_id: d for d in idx.docs}
    m_map = {m.node_id: m for m in graph.function_metrics}
    n_map = {n.id: n for n in graph.nodes}
    need_dense = any("dense_pool" in f for f in model.feature_names)
    d_model = dense_model_id or DEFAULT_DENSE_MODEL

    out_per_query: list[dict[str, Any]] = []
    for qid, qtext in queries:
        cand_indices = build_candidate_pool(idx, adj, qtext, config=DEFAULT_POOL_CONFIG)
        feat_rows = extract_query_candidate_features(
            graph,
            idx,
            adj,
            query_id=qid,
            query_text=qtext,
            candidate_indices=cand_indices,
            pool_config=DEFAULT_POOL_CONFIG,
            dense_index=None,
            metric_by_node=m_map,
            node_by_id=n_map,
        )
        if need_dense and feat_rows:
            cos_m, norm_m = score_pool_dense(
                qtext,
                [docs_by_id[str(r["doc_id"])] for r in feat_rows if str(r["doc_id"]) in docs_by_id],
                model_id=d_model,
                local_files_only=True,
            )
            for fr in feat_rows:
                did = str(fr["doc_id"])
                fr["dense_pool_cosine"] = cos_m.get(did, 0.0)
                fr["dense_pool_zscore"] = norm_m.get(did, 0.0)
                fr["norm_dense_pool_cosine"] = norm_m.get(did, 0.0)
                fr["norm_dense_pool_zscore"] = norm_m.get(did, 0.0)

        x_mat = rows_to_matrix(feat_rows, model.feature_names)
        scores = model.predict_scores(x_mat)
        contribs = model.explain_contributions(x_mat) if explain else None
        pool_scored = sorted(
            [
                (str(fr["doc_id"]), float(sc), float(fr.get("b2_bm25f_score", 0.0)), i)
                for i, (fr, sc) in enumerate(zip(feat_rows, scores, strict=True))
            ],
            key=lambda x: (-x[1], -x[2], x[0]),
        )
        pool_set = {x[0] for x in pool_scored}
        b2_hits, _ = run_system_query("B2", idx, adj, qid, qtext, top_k=max(1, len(idx.docs)))

        hits_out: list[dict[str, Any]] = []
        for rank_i, (did, sc, _b2, orig_i) in enumerate(pool_scored, start=1):
            doc = docs_by_id[did]
            item: dict[str, Any] = {
                "rank": rank_i,
                "score": round(sc, 6),
                "doc_id": did,
                "node_id": doc.node_id,
                "qualified_name": doc.qualified_name,
                "file": doc.repo_rel_path,
                "line": doc.start_line,
                "in_pool": True,
            }
            if contribs is not None:
                c_sorted = sorted(contribs[orig_i].items(), key=lambda kv: -abs(kv[1]))[:8]
                item["explain"] = {k: v for k, v in c_sorted}
            hits_out.append(item)
            if len(hits_out) >= top_k:
                break

        if len(hits_out) < top_k:
            for h in b2_hits:
                if h.doc_id in pool_set:
                    continue
                doc = docs_by_id[h.doc_id]
                hits_out.append(
                    {
                        "rank": len(hits_out) + 1,
                        "score": round(float(h.score), 6),
                        "doc_id": h.doc_id,
                        "node_id": doc.node_id,
                        "qualified_name": doc.qualified_name,
                        "file": doc.repo_rel_path,
                        "line": doc.start_line,
                        "in_pool": False,
                    }
                )
                if len(hits_out) >= top_k:
                    break

        out_per_query.append({"query_id": qid, "repo_name": idx.repo_name, "hits": hits_out})
    return out_per_query

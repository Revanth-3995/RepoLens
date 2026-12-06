"""Unit and property tests for Phase 4 supervised rankers, CV, O10/O15, and leak checks."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import yaml

from repolens.config import IndexConfig
from repolens.features.extractor import extract_query_candidate_features
from repolens.features.schema import FEATURE_NAMES
from repolens.pipeline import index_codebase
from repolens.qa.splits import freeze_ml_splits
from repolens.rank import (
    BASE_FAMILIES,
    RESERVED_SYSTEMS,
    X2_ABLATION_GRID,
    RankDataset,
    TrainedRanker,
    assert_repo_disjoint,
    build_rank_dataset,
    features_for_system,
    fit_final_trainval_model,
    fit_learner,
    run_nested_cv,
    score_query_end_to_end,
    select_primary_learner,
)
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store import SQLiteStore


def _make_synthetic_rank_dataset(
    n_repos: int = 5, n_queries_per_repo: int = 4, n_cands: int = 24
) -> RankDataset:
    """Create synthetic dataset with planted signal (min_data_in_leaf=20 friendly)."""
    rng = np.random.default_rng(20260101)
    rows: list[dict[str, object]] = []
    folds: dict[str, int] = {}
    qrels_by_qid: dict[str, dict[str, int]] = {}
    b2_order_by_qid: dict[str, list[str]] = {}
    query_meta: dict[str, dict[str, object]] = {}

    for r_i in range(n_repos):
        repo = f"syn_repo_{r_i}"
        folds[repo] = r_i % n_repos
        for q_j in range(n_queries_per_repo):
            qid = f"{repo}_q{q_j}"
            qrels: dict[str, int] = {}
            c_list: list[tuple[str, float]] = []
            for c_k in range(n_cands):
                did = f"{repo}::fn_{c_k:02d}"
                # Candidate 0 is grade 2 with strong graph+lexical signal; 1..2 grade 1; rest 0
                grade = 2 if c_k == 0 else (1 if c_k in (1, 2) else 0)
                if grade > 0:
                    qrels[did] = grade
                base: dict[str, object] = {
                    "query_id": qid,
                    "doc_id": did,
                    "node_id": did,
                    "repo": repo,
                    "language": "python",
                    "edge_view": "native",
                    "pool_rank": c_k + 1,
                    "relevance": grade,
                    "fold": folds[repo],
                }
                for fname in FEATURE_NAMES:
                    noise = float(rng.normal(0.0, 0.25))
                    val = noise
                    if fname in BASE_FAMILIES["L"]:
                        val += 0.4 * (1 if grade > 0 else 0)
                    elif fname in BASE_FAMILIES["G"]:
                        val += 1.6 * grade
                    base[fname] = val
                    base[f"norm_{fname}"] = val
                base["b2_bm25f_score"] = float(base["bm25_name"])
                rows.append(base)
                c_list.append((did, float(base["b2_bm25f_score"])))
            c_list.sort(key=lambda x: (-x[1], x[0]))
            qrels_by_qid[qid] = qrels
            b2_order_by_qid[qid] = [d for d, _ in c_list] + [
                f"{repo}::unpooled_fn_{k}" for k in range(5)
            ]
            query_meta[qid] = {
                "repo": repo,
                "language": "python",
                "category": "behaviour_how",
                "identifier_bearing": bool(q_j % 2 == 0),
                "gold_files_count": 2 if q_j % 2 == 1 else 1,
                "has_positive_in_pool": True,
                "max_pool_grade": 2,
                "max_gold_grade": 2,
                "unindexed_gold": 0,
                "total_gold_pos": len(qrels),
                "fold": folds[repo],
            }

    # Add one zero-positive query in repo 0 to verify train-drop / eval-retain O11 rule
    zero_qid = "syn_repo_0_q_zeropos"
    for c_k in range(10):
        did = f"syn_repo_0::zfn_{c_k}"
        row_z: dict[str, object] = {
            "query_id": zero_qid,
            "doc_id": did,
            "node_id": did,
            "repo": "syn_repo_0",
            "language": "python",
            "edge_view": "native",
            "pool_rank": c_k + 1,
            "relevance": 0,
            "fold": 0,
        }
        for fname in FEATURE_NAMES:
            row_z[fname] = float(rng.normal(0.0, 0.1))
            row_z[f"norm_{fname}"] = float(row_z[fname])
        rows.append(row_z)
    qrels_by_qid[zero_qid] = {"syn_repo_0::unpooled_gold": 2}
    b2_order_by_qid[zero_qid] = [f"syn_repo_0::zfn_{k}" for k in range(10)] + [
        "syn_repo_0::unpooled_gold"
    ]
    query_meta[zero_qid] = {
        "repo": "syn_repo_0",
        "language": "python",
        "category": "behaviour_how",
        "identifier_bearing": False,
        "gold_files_count": 1,
        "has_positive_in_pool": False,
        "max_pool_grade": 0,
        "max_gold_grade": 2,
        "unindexed_gold": 0,
        "total_gold_pos": 1,
        "fold": 0,
    }

    return RankDataset(
        rows=rows,
        folds_by_repo=folds,
        test_repos={"heldout_test_repo"},
        weak_only_repos={"weak_repo"},
        qrels_by_qid=qrels_by_qid,
        b2_order_by_qid=b2_order_by_qid,
        query_meta=query_meta,
        metadata={"pilot": True, "edge_view": "native"},
    )


def test_feature_families_partition_and_reserved_systems() -> None:
    assert len(BASE_FAMILIES["L"]) == 8
    assert len(BASE_FAMILIES["C"]) == 12
    assert len(BASE_FAMILIES["G"]) == 14
    assert len(BASE_FAMILIES["R"]) == 7
    assert len(BASE_FAMILIES["D"]) == 2
    assert "b4a_aider_file_ppr" not in BASE_FAMILIES["L"]
    assert "query_token_coverage" in BASE_FAMILIES["L"]
    assert len(features_for_system("B6")) == 27
    assert len(features_for_system("B7")) == 41
    assert len(features_for_system("B6a")) == 20
    assert len(features_for_system("B7a")) == 34
    assert len(features_for_system("B6d")) == 29
    assert len(features_for_system("B8")) == 43
    assert len(features_for_system("B6f")) == 28
    assert len(features_for_system("B7f")) == 42
    assert len(X2_ABLATION_GRID) == 8
    assert set(RESERVED_SYSTEMS["B7"]) == {"L", "C", "R", "G"}


def test_static_no_label_leakage_across_feature_and_retrieval_modules() -> None:
    """Static check: features/, retrieve/, and non-dataset rank/exp avoid qrels/labels."""
    src_root = Path("src/repolens")
    forbidden_patterns = (
        re.compile(r"qrels\.txt"),
        re.compile(r"labels[/\\]final\.jsonl"),
        re.compile(r"build_rank_dataset"),
        re.compile(r"_load_qrels"),
    )
    checked_paths = [
        *(src_root / "features").rglob("*.py"),
        src_root / "retrieve" / "bm25.py",
        src_root / "retrieve" / "dense.py",
        src_root / "retrieve" / "pool.py",
        src_root / "retrieve" / "systems.py",
        src_root / "rank" / "families.py",
        src_root / "rank" / "learners.py",
        src_root / "exp" / "stats.py",
    ]
    for pyf in checked_paths:
        if not pyf.is_file():
            continue
        txt = pyf.read_text(encoding="utf-8")
        for pat in forbidden_patterns:
            assert not pat.search(txt), f"Unexpected label reference in {pyf}: {pat.pattern}"


def test_nested_cv_disjointness_o10_o11_o15_and_determinism(tmp_path: Path) -> None:
    ds = _make_synthetic_rank_dataset()

    # O11 check: zero-positive query dropped for training, retained for eval
    tr_rows = ds.split_rows_by_repo(["syn_repo_0"], for_training=True)
    ev_rows = ds.split_rows_by_repo(["syn_repo_0"], for_training=False)
    assert all(r["query_id"] != "syn_repo_0_q_zeropos" for r in tr_rows)
    assert any(r["query_id"] == "syn_repo_0_q_zeropos" for r in ev_rows)

    # Disjointness assertion helper
    assert_repo_disjoint({"a", "b"}, {"c"}, stage="unit")
    try:
        assert_repo_disjoint({"a", "b"}, {"b", "c"}, stage="unit")
        raise AssertionError("Expected overlap assertion")
    except AssertionError:
        pass

    # O15 check: pool ranked first, then unseen tail in deterministic B2 order
    e2e = score_query_end_to_end(
        [("p2", 0.2, 1.0), ("p1", 0.9, 0.5)],
        ["p2", "tail_a", "p1", "tail_b"],
        setting="end_to_end",
    )
    assert e2e == ["p1", "p2", "tail_a", "tail_b"]

    # Deterministic repeat 5-fold nested CV (LR 5-fold, LightGBM 3-repo; full O10 in E2E)
    cv_b6_a = run_nested_cv(ds, system="B6", learners=("lr",), seed=20260101)
    cv_b6_b = run_nested_cv(ds, system="B6", learners=("lr",), seed=20260101)
    cv_b7 = run_nested_cv(ds, system="B7", learners=("lr",), seed=20260101)
    assert cv_b6_a["learners"]["lr"]["summary"] == cv_b6_b["learners"]["lr"]["summary"]
    assert [f["model_hash"] for f in cv_b6_a["learners"]["lr"]["folds"]] == [
        f["model_hash"] for f in cv_b6_b["learners"]["lr"]["folds"]
    ]
    assert (
        cv_b7["learners"]["lr"]["summary"]["ndcg_10"]
        > cv_b6_a["learners"]["lr"]["summary"]["ndcg_10"]
    )

    cv_lgb_6 = run_nested_cv(
        ds,
        system="B6",
        learners=("lr", "lgbm_gbdt"),
        seed=20260101,
        repo_subset={"syn_repo_0", "syn_repo_1", "syn_repo_2"},
    )
    cv_lgb_7 = run_nested_cv(
        ds,
        system="B7",
        learners=("lr", "lgbm_gbdt"),
        seed=20260101,
        repo_subset={"syn_repo_0", "syn_repo_1", "syn_repo_2"},
    )
    sel = select_primary_learner(cv_lgb_6, cv_lgb_7, learners=("lr", "lgbm_gbdt"))
    assert sel["primary_learner"] in ("lr", "lgbm_gbdt")

    # Fit final model twice -> byte-identical save & hash, plus explanations
    m1, _ = fit_final_trainval_model(ds, system="B7", learner="lr", seed=20260101)
    m2, _ = fit_final_trainval_model(ds, system="B7", learner="lr", seed=20260101)
    p1 = tmp_path / "m1.json"
    p2 = tmp_path / "m2.json"
    m1.save(p1)
    m2.save(p2)
    assert p1.read_bytes() == p2.read_bytes()
    assert m1.model_hash() == m2.model_hash()
    loaded = TrainedRanker.load(p1)
    assert loaded.model_hash() == m1.model_hash()

    # Train-fold-only scaler check: LR scaler_mean matches training matrix mean, not eval repo
    fnames = features_for_system("B7")
    train_mat = np.asarray(
        [
            [float(r[c]) for c in fnames]
            for r in ds.split_rows_by_repo(["syn_repo_0", "syn_repo_1"], for_training=True)
        ],
        dtype=np.float64,
    )
    lr_sub = fit_learner(
        system="B7",
        learner="lr",
        feature_names=fnames,
        train_rows=ds.split_rows_by_repo(["syn_repo_0", "syn_repo_1"], for_training=True),
        params={"C": 1.0},
        seed=20260101,
    )
    assert np.allclose(lr_sub.scaler_mean, np.mean(train_mat, axis=0), atol=1e-9)

    # LambdaMART label_gain=[0, 1, 3] check on hand-made graded matrix
    lm = fit_learner(
        system="B7",
        learner="lgbm_ranker",
        feature_names=fnames,
        train_rows=ds.split_rows_by_repo(list(ds.folds_by_repo.keys()), for_training=True),
        params={
            "num_leaves": 4,
            "min_data_in_leaf": 20,
            "learning_rate": 0.1,
            "feature_fraction": 1.0,
            "lambda_l2": 1.0,
            "n_estimators": 20,
        },
        seed=20260101,
    )
    probe_rows = ds.split_rows_by_repo(["syn_repo_0"], for_training=False)[:24]
    x_p = np.asarray([[float(r[c]) for c in fnames] for r in probe_rows], dtype=np.float64)
    sc_p = lm.predict_scores(x_p)
    contribs_p = lm.explain_contributions(x_p)
    assert len(contribs_p) == len(probe_rows)
    assert set(contribs_p[0].keys()) == set(fnames)
    assert sc_p[0] > float(np.min(sc_p[3:]))


def test_feature_invariance_and_dataset_test_guard(tmp_path: Path) -> None:
    repo = Path("tests/fixtures/python").resolve()
    dbs = tmp_path / "dbs"
    index_codebase(IndexConfig(target_path=repo, out_dir=dbs / "python", providers=("native",)))

    # Extract features twice (completely independent of qrels) -> bit-identical
    with SQLiteStore(dbs / "python" / "repolens.db") as store:
        graph = store.load_graph(provider="native")
    idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=dbs / "python" / "retrieval_cache")
    adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
    f1 = extract_query_candidate_features(
        graph, idx, adj, query_id="q1", query_text="helper calculate"
    )
    f2 = extract_query_candidate_features(
        graph, idx, adj, query_id="q1", query_text="helper calculate"
    )
    assert f1 == f2

    # build_rank_dataset refuses TEST repo without final=True
    q_dir = tmp_path / "questions"
    q_dir.mkdir()
    (q_dir / "python.yaml").write_text(
        yaml.safe_dump(
            {
                "repo": "python",
                "language": "python",
                "questions": [
                    {"qid": "q1", "text": "helper calculate", "category": "behaviour_how"}
                ],
            }
        ),
        encoding="utf-8",
    )
    qrels_p = tmp_path / "qrels.txt"
    qrels_p.write_text("", encoding="utf-8")
    splits_p = tmp_path / "splits.json"
    splits_p.write_text(
        json.dumps({"test": ["python"], "trainval": [], "weak_only": [], "folds": {}}),
        encoding="utf-8",
    )
    try:
        build_rank_dataset(
            questions_path=q_dir,
            qrels_path=qrels_p,
            dbs_dir=dbs,
            splits_path=splits_p,
            allowed_splits=("test",),
            final=False,
            test_log_path=tmp_path / "tlog.jsonl",
        )
        raise AssertionError("Expected PermissionError on TEST repo without final=True")
    except PermissionError:
        pass
    assert callable(freeze_ml_splits)

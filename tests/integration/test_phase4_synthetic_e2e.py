"""End-to-end Phase 4 synthetic planted/null validation and Task F precondition gates."""

from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import numpy as np
import pytest

from repolens.exp import (
    DEFAULT_STATS_SEED,
    check_final_test_lock,
    evaluate_final_preconditions,
    generate_phase4_report,
    require_final_preconditions,
    run_e1_main,
    run_e2_controls,
    run_e3_edge_kinds,
    run_e4_degradation,
    run_e5_stratification,
    run_e6_pooling,
    run_e7_dense_hybrid,
    run_e9_swebench_transfer,
    run_x1_x7_diagnostics,
    sign_analysis_plan,
)
from repolens.features.schema import FEATURE_NAMES, feature_schema_hash
from repolens.rank import BASE_FAMILIES, RankDataset, fit_final_trainval_model
from repolens.rank.learners import rows_to_matrix


def _build_synthetic_corpus(
    *,
    planted_signal: bool = True,
    n_repos: int = 6,
    n_queries_per_repo: int = 4,
    n_cands: int = 24,
    seed: int = 20260101,
) -> RankDataset:
    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []
    folds: dict[str, int] = {}
    qrels_by_qid: dict[str, dict[str, int]] = {}
    b2_order_by_qid: dict[str, list[str]] = {}
    query_meta: dict[str, dict[str, object]] = {}

    for r_i in range(n_repos):
        repo = f"syn_p4_repo_{r_i}"
        lang = "python" if r_i < n_repos // 2 else "go"
        folds[repo] = r_i % 5
        for q_j in range(n_queries_per_repo):
            qid = f"{repo}_q{q_j}"
            qrels: dict[str, int] = {}
            c_scores: list[tuple[str, float]] = []
            for c_k in range(n_cands):
                did = f"{repo}::fn_{c_k:02d}"
                grade = 2 if c_k == 0 else (1 if c_k == 1 else 0)
                if grade > 0:
                    qrels[did] = grade
                row: dict[str, object] = {
                    "query_id": qid,
                    "doc_id": did,
                    "node_id": did,
                    "repo": repo,
                    "language": lang,
                    "edge_view": "native",
                    "pool_rank": c_k + 1,
                    "relevance": grade,
                    "fold": folds[repo],
                }
                for fname in FEATURE_NAMES:
                    v = float(rng.normal(0.0, 0.35))
                    if fname in BASE_FAMILIES["L"]:
                        # Weak lexical overlap alone so graph signal lifts B7 clearly when planted
                        v += 0.12 * (1 if grade > 0 else 0)
                    elif fname in BASE_FAMILIES["G"] and planted_signal:
                        v += 1.5 * grade
                    row[fname] = v
                    row[f"norm_{fname}"] = v
                dc = float(rng.normal(0.15 * grade, 0.25))
                row["dense_pool_cosine"] = dc
                row["dense_pool_zscore"] = dc
                row["norm_dense_pool_cosine"] = dc
                row["norm_dense_pool_zscore"] = dc
                row["b2_bm25f_score"] = float(row["bm25_name"])
                rows.append(row)
                c_scores.append((did, float(row["b2_bm25f_score"])))
            c_scores.sort(key=lambda x: (-x[1], x[0]))
            qrels_by_qid[qid] = qrels
            b2_order_by_qid[qid] = [d for d, _ in c_scores] + [
                f"{repo}::extra_{k}" for k in range(4)
            ]
            query_meta[qid] = {
                "repo": repo,
                "language": lang,
                "category": "behaviour_how" if q_j % 2 == 0 else "cross_file_flow",
                "identifier_bearing": bool(q_j % 2 == 0),
                "gold_files_count": 2 if q_j % 2 == 1 else 1,
                "has_positive_in_pool": True,
                "max_pool_grade": 2,
                "max_gold_grade": 2,
                "unindexed_gold": 0,
                "total_gold_pos": len(qrels),
                "fold": folds[repo],
            }

    return RankDataset(
        rows=rows,
        folds_by_repo=folds,
        test_repos={"frozen_test_stub"},
        weak_only_repos={"weak_stub"},
        qrels_by_qid=qrels_by_qid,
        b2_order_by_qid=b2_order_by_qid,
        query_meta=query_meta,
        metadata={"pilot": True, "edge_view": "native"},
    )


def _zero_out_g_for_calls_ablation(ds: RankDataset, *, keep_signal: bool) -> RankDataset:
    out = copy.deepcopy(ds)
    if not keep_signal:
        for r in out.rows:
            for g in BASE_FAMILIES["G"]:
                r[g] = 0.0
                r[f"norm_{g}"] = 0.0
    return out


def test_planted_and_null_synthetic_e2e_pipeline(tmp_path: Path) -> None:
    ds_planted = _build_synthetic_corpus(planted_signal=True)
    cv_cache = tmp_path / "cv_cache"
    # Verify full O10 suite on E1 with shared cache (LR, LGBM GBDT, LambdaMART)
    e1 = run_e1_main(
        ds_planted,
        learners=("lr", "lgbm_gbdt", "lgbm_ranker"),
        n_resamples=300,
        seed=DEFAULT_STATS_SEED,
        cache_dir=cv_cache,
    )
    by_sys = {r["system"]: r for r in e1["systems_summary"]}
    assert by_sys["B7"]["ndcg_10"] > by_sys["B6"]["ndcg_10"]
    h1 = e1["confirmatory_holm_family"][0]
    assert h1["hypothesis"] == "H1"
    assert h1["mean_diff"] > 0.10
    assert h1["ci_low"] > 0.0

    # E2: C1 shuffled control collapses gain back near B6
    e2 = run_e2_controls(
        ds_planted, primary_learner="lr", n_seeds=5, n_resamples=250, seed=DEFAULT_STATS_SEED
    )
    assert e2["b7_summary"]["ndcg_10"] > e2["c1_mean_ndcg10"]
    assert abs(e2["c1_mean_ndcg10"] - e2["b6_summary"]["ndcg_10"]) < 0.08

    # E3: edge-kind ablation detects signal on CALLS
    e3_views = {
        "ALL": ds_planted,
        "ONLY_CALLS": _zero_out_g_for_calls_ablation(ds_planted, keep_signal=True),
        "NO_CALLS": _zero_out_g_for_calls_ablation(ds_planted, keep_signal=False),
    }
    e3 = run_e3_edge_kinds(e3_views, primary_learner="lr", n_resamples=200)
    vmap = {r["variant"]: r for r in e3["variants"]}
    assert vmap["ONLY_CALLS"]["ndcg_10"] > vmap["NO_CALLS"]["ndcg_10"]

    # E4: 0 -> 60% edge dropout degrades NDCG@10 cleanly
    e4 = run_e4_degradation(ds_planted, primary_learner="lr", n_resamples=200)
    conds = {r["view"]: r["ndcg_10"] for r in e4["conditions"]}
    assert conds["dropout_0pct"] >= conds["dropout_60pct"]

    # E5, E6, E7, X1-X7
    e5 = run_e5_stratification(e1, ds_planted, n_resamples=200)
    assert len(e5["strata"]) >= 4
    e6 = run_e6_pooling(ds_planted, primary_learner="lr", n_resamples=200)
    assert e6["pool_recall_curve"]["pool_recall@300"] >= e6["pool_recall_curve"]["pool_recall@20"]
    e7 = run_e7_dense_hybrid(ds_planted, primary_learner="lr", n_resamples=200)
    assert e7["available"] is True
    assert e7["b8_summary"]["ndcg_10"] > e7["b6d_summary"]["ndcg_10"]

    diag = run_x1_x7_diagnostics(
        ds_planted,
        primary_learner="lr",
        e1_res=e1,
        n_resamples=200,
        cache_dir=cv_cache,
    )
    assert len(diag["X1_learners"]) == 4
    assert len(diag["X2_ablation_grid"]) == 8
    assert len(diag["X3_lolo"]) == 2
    assert len(diag["X4_learning_curves"]) == 4
    assert len(diag["X6_importance"]["grouped_family_permutation"]) == 4

    # Emit full T-B1..T-B15 & F-B1..F-B7 report into tmp_path
    e9_audit = (
        run_e9_swebench_transfer()
        if Path("bench/secondary/swebench_verified_raw.jsonl").is_file()
        else {}
    )
    rep = generate_phase4_report(
        out_dir=tmp_path / "phase4_out",
        stage="dev",
        results={
            "E1": e1,
            "E2": e2,
            "E3": e3,
            "E4": e4,
            "E5": e5,
            "E6": e6,
            "E7": e7,
            "E9": e9_audit,
            "X_diagnostics": diag,
        },
        qa_status={"repos": []},
    )
    dev_out = tmp_path / "phase4_out" / "dev"
    assert rep["non_scientific"] is True
    assert len(list((dev_out / "tables").glob("T-B*.csv"))) == 15
    assert len(list((dev_out / "tables").glob("T-B*.tex"))) == 15
    assert len(list((dev_out / "figures").glob("F-B*.png"))) == 7
    assert len(list((dev_out / "figures").glob("F-B*.pdf"))) == 7
    assert (dev_out / "MANIFEST.json").is_file()
    assert "NON-SCIENTIFIC" in (dev_out / "FINDINGS_DEV.md").read_text(encoding="utf-8")

    # Null benchmark: no graph signal -> B7 must NOT yield large positive gain over B6
    ds_null = _build_synthetic_corpus(planted_signal=False, seed=999)
    e1_null = run_e1_main(ds_null, learners=("lr",), n_resamples=250, seed=DEFAULT_STATS_SEED)
    null_h1 = e1_null["confirmatory_holm_family"][0]
    assert null_h1["reject_holm_wilcoxon"] is False


def test_task_f_preconditions_all_5_negative_and_positive_gates(tmp_path: Path) -> None:
    splits_p = tmp_path / "splits.json"
    core = {
        "seed": 20260301,
        "n_folds": 5,
        "test": ["r1"],
        "trainval": ["r2"],
        "weak_only": [],
        "folds": {"r2": 0},
        "fold_members": {"0": ["r2"]},
        "test_details": [],
    }
    import hashlib

    sha = hashlib.sha256(json.dumps(core, sort_keys=True).encode("utf-8")).hexdigest()
    splits_p.write_text(json.dumps({**core, "splits_sha256": sha}), encoding="utf-8")

    frozen_p = tmp_path / "FROZEN.lock"
    frozen_p.write_text(json.dumps({"splits_sha256": sha}), encoding="utf-8")

    labels_p = tmp_path / "final.jsonl"
    labels_p.write_text(
        "\n".join(
            json.dumps({"qid": f"q{i}", "doc_id": f"d{i}", "relevance": 2 if i == 0 else 1})
            for i in range(100)
        )
        + "\n",
        encoding="utf-8",
    )
    plan_p = tmp_path / "ANALYSIS_PLAN.md"
    plan_p.write_text("# Plan\n\n## 8. Deviations Log\n\nSIGNED: PENDING\n", encoding="utf-8")

    # 1. Unsigned ANALYSIS_PLAN fails
    p1 = evaluate_final_preconditions(
        splits_path=splits_p,
        frozen_lock_path=frozen_p,
        final_labels_path=labels_p,
        analysis_plan_path=plan_p,
        check_git_clean=False,
    )
    assert "analysis_plan_signed" in p1["failed_checks"]

    # Sign plan -> now passes!
    digest = sign_analysis_plan(plan_p)
    assert len(digest) == 64
    ok = require_final_preconditions(
        splits_path=splits_p,
        frozen_lock_path=frozen_p,
        final_labels_path=labels_p,
        analysis_plan_path=plan_p,
        check_git_clean=False,
    )
    assert ok["ready_for_final"] is True

    # 1b. Rater agreement kappa check passes on agreeing raters and fails on disagreeing raters
    ra_p = tmp_path / "rater_a.jsonl"
    rb_p = tmp_path / "rater_b.jsonl"
    rc_p = tmp_path / "rater_bad.jsonl"
    ra_p.write_text(
        "\n".join(
            json.dumps({"qid": f"q{i}", "doc_id": f"d{i}", "relevance": i % 3}) for i in range(12)
        )
        + "\n",
        encoding="utf-8",
    )
    rb_p.write_text(ra_p.read_text(encoding="utf-8"), encoding="utf-8")
    rc_p.write_text(
        "\n".join(
            json.dumps({"qid": f"q{i}", "doc_id": f"d{i}", "relevance": (2 - (i % 3))})
            for i in range(12)
        )
        + "\n",
        encoding="utf-8",
    )
    assert (
        evaluate_final_preconditions(
            splits_path=splits_p,
            frozen_lock_path=frozen_p,
            final_labels_path=labels_p,
            rater_a_path=ra_p,
            rater_b_path=rb_p,
            analysis_plan_path=plan_p,
            check_git_clean=False,
        )["ready_for_final"]
        is True
    )
    assert (
        "human_labels_complete"
        in evaluate_final_preconditions(
            splits_path=splits_p,
            frozen_lock_path=frozen_p,
            final_labels_path=labels_p,
            rater_a_path=ra_p,
            rater_b_path=rc_p,
            analysis_plan_path=plan_p,
            check_git_clean=False,
        )["failed_checks"]
    )

    # 2. Missing FROZEN.lock fails
    frozen_p.unlink()
    assert (
        "frozen_lock_and_splits"
        in evaluate_final_preconditions(
            splits_path=splits_p,
            frozen_lock_path=frozen_p,
            final_labels_path=labels_p,
            analysis_plan_path=plan_p,
            check_git_clean=False,
        )["failed_checks"]
    )
    frozen_p.write_text(json.dumps({"splits_sha256": sha}), encoding="utf-8")

    # 3. Incomplete < 100 labels fails
    labels_p.write_text(
        json.dumps({"qid": "q0", "doc_id": "d0", "relevance": 2}) + "\n", encoding="utf-8"
    )
    assert (
        "human_labels_complete"
        in evaluate_final_preconditions(
            splits_path=splits_p,
            frozen_lock_path=frozen_p,
            final_labels_path=labels_p,
            analysis_plan_path=plan_p,
            check_git_clean=False,
        )["failed_checks"]
    )
    labels_p.write_text(
        "\n".join(
            json.dumps({"qid": f"q{i}", "doc_id": f"d{i}", "relevance": 2}) for i in range(100)
        )
        + "\n",
        encoding="utf-8",
    )

    # 4. Bad feature schema / pool_cap fails
    assert (
        "feature_and_pool_config"
        in evaluate_final_preconditions(
            splits_path=splits_p,
            frozen_lock_path=frozen_p,
            final_labels_path=labels_p,
            analysis_plan_path=plan_p,
            expected_feature_schema=feature_schema_hash() + "_wrong",
            expected_pool_cap=100,
            check_git_clean=False,
        )["failed_checks"]
    )

    # 5. Dirty git check + single-shot lock works
    lock_p = tmp_path / "final_test.lock"
    lock_p.write_text("{}", encoding="utf-8")
    try:
        check_final_test_lock(lock_p)
        raise AssertionError("Expected RuntimeError on locked final_test.lock")
    except RuntimeError:
        pass
    dec_p = tmp_path / "DECISIONS.md"
    dec_p.write_text("# Decisions\n", encoding="utf-8")
    unf = check_final_test_lock(
        lock_p,
        unfreeze_reason="Synthetic unit verification of unfreeze audit logging.",
        decisions_path=dec_p,
        plan_path=plan_p,
    )
    assert unf["unfrozen"] is True
    assert not lock_p.exists()
    assert "Unfroze" in dec_p.read_text(encoding="utf-8")


@pytest.mark.slow
def test_b7_latency_midsize_dev_repo() -> None:
    ds = _build_synthetic_corpus(planted_signal=True, n_repos=4, n_queries_per_repo=2, n_cands=300)
    mdl, _ = fit_final_trainval_model(ds, system="B7", learner="lgbm_gbdt", seed=DEFAULT_STATS_SEED)
    x_probe = rows_to_matrix(ds.rows[:300], mdl.feature_names)
    t0 = time.perf_counter()
    preds = mdl.predict_scores(x_probe)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(preds) == 300
    assert elapsed_ms < 500.0

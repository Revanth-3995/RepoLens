"""Phase 4 controlled experiments E1-E7 & diagnostics X1-X7 (deterministic & cached)."""

from __future__ import annotations

import copy
import random
from pathlib import Path
from typing import Any

import numpy as np

from repolens.eval.retrieval.metrics import evaluate_query_metrics, pool_recall
from repolens.exp.stats import (
    DEFAULT_STATS_SEED,
    compare_systems_paired,
    compute_mde_power,
    holm_bonferroni_family,
    interaction_contrast_ci,
)
from repolens.rank.cv import (
    evaluate_predicted_queries,
    fit_final_trainval_model,
    predict_with_model,
    run_nested_cv,
    select_primary_learner,
)
from repolens.rank.dataset import RankDataset
from repolens.rank.families import BASE_FAMILIES, X2_ABLATION_GRID, features_for_system
from repolens.rank.learners import ALL_LEARNERS, O10_LEARNERS, rows_to_matrix

PRIMARY_EDGE_KINDS: tuple[str, ...] = ("CALLS", "IMPORTS", "INHERITS", "TESTS", "OVERRIDES")


def _summarize_per_query(
    per_q: dict[str, dict[str, Any]], *, setting: str = "end_to_end"
) -> dict[str, float]:
    n = len(per_q)
    if n == 0:
        return {
            "n_queries": 0,
            "ndcg_10": 0.0,
            "mrr_rel1": 0.0,
            "mrr_rel2": 0.0,
            "recall_10": 0.0,
            "recall_20": 0.0,
            "precision_5": 0.0,
            "pool_recall": 0.0,
        }
    keys = ("ndcg_10", "mrr_rel1", "mrr_rel2", "recall_10", "recall_20", "precision_5")
    out: dict[str, float] = {"n_queries": n}
    for k in keys:
        out[k] = round(sum(float(v[setting][k]) for v in per_q.values()) / n, 6)
    out["pool_recall"] = round(sum(float(v.get("pool_recall", 0.0)) for v in per_q.values()) / n, 6)
    return out


def _paired_metric(
    per_a: dict[str, dict[str, Any]],
    per_b: dict[str, dict[str, Any]],
    *,
    metric: str = "ndcg_10",
    setting: str = "end_to_end",
) -> list[tuple[str, float, float]]:
    common = sorted(set(per_a.keys()) & set(per_b.keys()))
    out: list[tuple[str, float, float]] = []
    for qid in common:
        repo = str(per_a[qid].get("repo", per_b[qid].get("repo", "")))
        va = float(per_a[qid][setting][metric])
        vb = float(per_b[qid][setting][metric])
        out.append((repo, va, vb))
    return out


def _unsupervised_b2_b3_b4_per_query(
    dataset: RankDataset,
    baseline_runs_by_system: dict[str, dict[str, list[str]]] | None = None,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Build deterministic unsupervised B0-B4a per-query metrics from features or TREC runs."""
    systems: dict[str, dict[str, dict[str, Any]]] = {}
    qids = sorted(dataset.query_meta.keys())
    if baseline_runs_by_system:
        for sys_name, qmap in sorted(baseline_runs_by_system.items()):
            per_q: dict[str, dict[str, Any]] = {}
            for qid in qids:
                if qid not in qmap:
                    continue
                qrels = dataset.qrels_by_qid.get(qid, {})
                qmeta = dataset.query_meta[qid]
                ranked = qmap[qid]
                per_q[qid] = {
                    "qid": qid,
                    "repo": qmeta["repo"],
                    "end_to_end": evaluate_query_metrics(ranked, qrels, setting="end_to_end"),
                    "fixed_pool": evaluate_query_metrics(ranked, qrels, setting="fixed_pool"),
                }
            systems[sys_name] = per_q

    # Fallback proxies from dataset features/B2 when TREC runs were not passed
    by_q: dict[str, list[dict[str, Any]]] = {}
    for r in dataset.rows:
        by_q.setdefault(str(r["query_id"]), []).append(r)

    proxy_cols = {
        "B0": "b0_exact_score",
        "B1": "b1_bm25_score",
        "B2": "b2_bm25f_score",
        "B4": "graph_b4_ppr_score",
        "B4a": "file_ppr",
    }
    for sname, col in proxy_cols.items():
        if sname in systems and systems[sname]:
            continue
        per_q_s: dict[str, dict[str, Any]] = {}
        for qid in qids:
            qrels = dataset.qrels_by_qid.get(qid, {})
            qmeta = dataset.query_meta[qid]
            b2_ord = dataset.b2_order_by_qid.get(qid, [])
            if sname == "B2":
                ranked = b2_ord
            else:
                qrows = by_q.get(qid, [])
                pool_ranked = [
                    r["doc_id"]
                    for r in sorted(
                        qrows,
                        key=lambda r: (
                            -float(r.get(col, 0.0)),
                            -float(r.get("b2_bm25f_score", 0.0)),
                            str(r["doc_id"]),
                        ),
                    )
                ]
                pset = set(pool_ranked)
                ranked = pool_ranked + [d for d in b2_ord if d not in pset]
            per_q_s[qid] = {
                "qid": qid,
                "repo": qmeta["repo"],
                "end_to_end": evaluate_query_metrics(ranked, qrels, setting="end_to_end"),
                "fixed_pool": evaluate_query_metrics(ranked, qrels, setting="fixed_pool"),
            }
        systems[sname] = per_q_s

    if "B3" not in systems or not systems["B3"]:
        # Deterministic 1-hop blend proxy when full index run wasn't supplied
        per_q_b3: dict[str, dict[str, Any]] = {}
        for qid in qids:
            qrels = dataset.qrels_by_qid.get(qid, {})
            qmeta = dataset.query_meta[qid]
            b2_ord = dataset.b2_order_by_qid.get(qid, [])
            qrows = by_q.get(qid, [])
            pool_ranked = [
                r["doc_id"]
                for r in sorted(
                    qrows,
                    key=lambda r: (
                        -(
                            float(r.get("b2_bm25f_norm", 0.0))
                            + 0.25 * float(r.get("graph_nbr_max_bm25f", 0.0))
                        ),
                        -float(r.get("b2_bm25f_score", 0.0)),
                        str(r["doc_id"]),
                    ),
                )
            ]
            pset = set(pool_ranked)
            ranked = pool_ranked + [d for d in b2_ord if d not in pset]
            per_q_b3[qid] = {
                "qid": qid,
                "repo": qmeta["repo"],
                "end_to_end": evaluate_query_metrics(ranked, qrels, setting="end_to_end"),
                "fixed_pool": evaluate_query_metrics(ranked, qrels, setting="fixed_pool"),
            }
        systems["B3"] = per_q_b3
    return systems


def _clone_dataset_with_shuffled_g(
    dataset: RankDataset,
    *,
    seed: int,
    shuffle_across_pool: bool = False,
) -> RankDataset:
    """Create C1 (within-query G shuffle) or C1b (pool + G shuffle) dataset copy."""
    cloned = copy.deepcopy(dataset)
    rng = random.Random(int(seed))
    g_cols = list(BASE_FAMILIES["G"])
    g_all_cols = g_cols + [f"norm_{c}" for c in g_cols]

    if shuffle_across_pool:
        g_payloads = [{c: float(r.get(c, 0.0)) for c in g_all_cols} for r in cloned.rows]
        rng.shuffle(g_payloads)
        for r, gp in zip(cloned.rows, g_payloads, strict=True):
            r.update(gp)
        return cloned

    by_q: dict[str, list[dict[str, Any]]] = {}
    for r in cloned.rows:
        by_q.setdefault(str(r["query_id"]), []).append(r)
    for qid in sorted(by_q):
        qrows = sorted(by_q[qid], key=lambda x: str(x["doc_id"]))
        g_payloads = [{c: float(r.get(c, 0.0)) for c in g_all_cols} for r in qrows]
        rng.shuffle(g_payloads)
        for r, gp in zip(qrows, g_payloads, strict=True):
            r.update(gp)
    return cloned


def run_e1_main(
    dataset: RankDataset,
    *,
    learners: tuple[str, ...] = O10_LEARNERS,
    primary_learner: str | None = None,
    baseline_runs_by_system: dict[str, dict[str, list[str]]] | None = None,
    n_resamples: int = 10000,
    seed: int = DEFAULT_STATS_SEED,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """E1 main comparison: B6, B7, B6a, B7a vs B0-B4a + Holm confirmatory tests."""
    cv_b6 = run_nested_cv(dataset, system="B6", learners=learners, seed=seed, cache_dir=cache_dir)
    cv_b7 = run_nested_cv(dataset, system="B7", learners=learners, seed=seed, cache_dir=cache_dir)
    sel = select_primary_learner(cv_b6, cv_b7, learners=learners)
    chosen = primary_learner or str(sel["primary_learner"])

    cv_b6a = run_nested_cv(
        dataset, system="B6a", learners=(chosen,), seed=seed, cache_dir=cache_dir
    )
    cv_b7a = run_nested_cv(
        dataset, system="B7a", learners=(chosen,), seed=seed, cache_dir=cache_dir
    )

    unsup = _unsupervised_b2_b3_b4_per_query(dataset, baseline_runs_by_system)
    per_b6 = cv_b6["learners"][chosen]["oof_per_query"]
    per_b7 = cv_b7["learners"][chosen]["oof_per_query"]
    per_b6a = cv_b6a["learners"][chosen]["oof_per_query"]
    per_b7a = cv_b7a["learners"][chosen]["oof_per_query"]

    systems_table: list[dict[str, Any]] = []
    ordered_sys: list[tuple[str, dict[str, dict[str, Any]]]] = [
        ("B0", unsup.get("B0", {})),
        ("B1", unsup.get("B1", {})),
        ("B2", unsup.get("B2", {})),
        ("B3", unsup.get("B3", {})),
        ("B4", unsup.get("B4", {})),
        ("B4a", unsup.get("B4a", {})),
        ("B6a", per_b6a),
        ("B6", per_b6),
        ("B7a", per_b7a),
        ("B7", per_b7),
    ]
    for sname, pq in ordered_sys:
        systems_table.append({"system": sname, **_summarize_per_query(pq, setting="end_to_end")})

    # Confirmatory Holm-Bonferroni family: H1 (B7 vs B6), H1b (B7 vs B3), H1c (B7 vs B4)
    c_h1 = compare_systems_paired(
        "H1", "B7", "B6", _paired_metric(per_b7, per_b6), n_resamples=n_resamples, seed=seed
    )
    c_h1b = compare_systems_paired(
        "H1b",
        "B7",
        "B3",
        _paired_metric(per_b7, unsup.get("B3", {})),
        n_resamples=n_resamples,
        seed=seed,
    )
    c_h1c = compare_systems_paired(
        "H1c",
        "B7",
        "B4",
        _paired_metric(per_b7, unsup.get("B4", {})),
        n_resamples=n_resamples,
        seed=seed,
    )
    holm_family = holm_bonferroni_family([c_h1, c_h1b, c_h1c], alpha=0.05)

    # Secondary grade == 2 only sensitivity on B7 vs B6
    g2_paired: list[tuple[str, float, float]] = []
    for qid in sorted(per_b7):
        g7 = per_b7[qid].get("grade2_only")
        g6 = per_b6.get(qid, {}).get("grade2_only")
        if g7 is not None and g6 is not None:
            g2_paired.append((str(per_b7[qid]["repo"]), float(g7["ndcg_10"]), float(g6["ndcg_10"])))
    g2_sensitivity = compare_systems_paired(
        "H1_grade2_only", "B7", "B6", g2_paired, n_resamples=min(2000, n_resamples), seed=seed
    )

    repos = sorted({str(v["repo"]) for v in per_b7.values()})
    q_per_repo = (len(per_b7) / max(1, len(repos))) if repos else 0.0
    deltas = [a - b for _, a, b in _paired_metric(per_b7, per_b6)]
    sd_delta = float(np.std(deltas, ddof=1)) if len(deltas) > 1 else 0.18
    power_check = compute_mde_power(
        n_repos=max(1, len(repos)),
        queries_per_repo=max(1.0, q_per_repo),
        sd_delta=max(0.05, sd_delta),
    )

    return {
        "experiment": "E1",
        "pilot": bool(dataset.metadata.get("pilot", True)),
        "primary_learner": chosen,
        "learner_selection": sel,
        "systems_summary": systems_table,
        "confirmatory_holm_family": holm_family,
        "grade2_sensitivity": g2_sensitivity,
        "power_diagnostic": power_check,
        "cv_b6": cv_b6,
        "cv_b7": cv_b7,
    }


def run_e2_controls(
    dataset: RankDataset,
    *,
    primary_learner: str = "lr",
    n_seeds: int = 5,
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """E2 placebo controls: C1 (within-query G shuffle x5) and C1b (across-pool shuffle x5)."""
    cv_b6 = run_nested_cv(
        dataset, system="B6", learners=(primary_learner,), seed=seed, cache_dir=cache_dir
    )
    cv_b7 = run_nested_cv(
        dataset, system="B7", learners=(primary_learner,), seed=seed, cache_dir=cache_dir
    )
    per_b6 = cv_b6["learners"][primary_learner]["oof_per_query"]
    per_b7 = cv_b7["learners"][primary_learner]["oof_per_query"]

    c1_seed_summaries: list[dict[str, Any]] = []
    c1b_seed_summaries: list[dict[str, Any]] = []
    c1_per_q_by_seed: list[dict[str, dict[str, Any]]] = []
    c1b_per_q_by_seed: list[dict[str, dict[str, Any]]] = []

    for s_idx in range(n_seeds):
        sd = seed + 100 * (s_idx + 1)
        ds_c1 = _clone_dataset_with_shuffled_g(dataset, seed=sd, shuffle_across_pool=False)
        cv_c1 = run_nested_cv(ds_c1, system="B7", learners=(primary_learner,), seed=sd)
        pq1 = cv_c1["learners"][primary_learner]["oof_per_query"]
        c1_per_q_by_seed.append(pq1)
        c1_seed_summaries.append({"seed": sd, **_summarize_per_query(pq1)})

        ds_c1b = _clone_dataset_with_shuffled_g(dataset, seed=sd + 1, shuffle_across_pool=True)
        cv_c1b = run_nested_cv(ds_c1b, system="B7", learners=(primary_learner,), seed=sd + 1)
        pq1b = cv_c1b["learners"][primary_learner]["oof_per_query"]
        c1b_per_q_by_seed.append(pq1b)
        c1b_seed_summaries.append({"seed": sd + 1, **_summarize_per_query(pq1b)})

    # Mean across the 5 shuffle seeds per query
    common_qids = sorted(per_b7.keys())
    c1_mean_pq: dict[str, dict[str, Any]] = {}
    c1b_mean_pq: dict[str, dict[str, Any]] = {}
    for qid in common_qids:
        repo = str(per_b7[qid]["repo"])
        c1_nd = sum(float(pq[qid]["end_to_end"]["ndcg_10"]) for pq in c1_per_q_by_seed) / n_seeds
        c1b_nd = sum(float(pq[qid]["end_to_end"]["ndcg_10"]) for pq in c1b_per_q_by_seed) / n_seeds
        c1_mean_pq[qid] = {"repo": repo, "end_to_end": {"ndcg_10": c1_nd}}
        c1b_mean_pq[qid] = {"repo": repo, "end_to_end": {"ndcg_10": c1b_nd}}

    comp_c1_vs_b6 = compare_systems_paired(
        "C1_vs_B6",
        "C1",
        "B6",
        _paired_metric(c1_mean_pq, per_b6),
        n_resamples=n_resamples,
        seed=seed,
    )
    comp_b7_vs_c1 = compare_systems_paired(
        "B7_vs_C1",
        "B7",
        "C1",
        _paired_metric(per_b7, c1_mean_pq),
        n_resamples=n_resamples,
        seed=seed,
    )
    comp_c1b_vs_b6 = compare_systems_paired(
        "C1b_vs_B6",
        "C1b",
        "B6",
        _paired_metric(c1b_mean_pq, per_b6),
        n_resamples=n_resamples,
        seed=seed,
    )

    return {
        "experiment": "E2",
        "primary_learner": primary_learner,
        "n_seeds": n_seeds,
        "b6_summary": _summarize_per_query(per_b6),
        "b7_summary": _summarize_per_query(per_b7),
        "c1_mean_ndcg10": round(
            sum(s["ndcg_10"] for s in c1_seed_summaries) / max(1, len(c1_seed_summaries)), 6
        ),
        "c1b_mean_ndcg10": round(
            sum(s["ndcg_10"] for s in c1b_seed_summaries) / max(1, len(c1b_seed_summaries)), 6
        ),
        "c1_seeds": c1_seed_summaries,
        "c1b_seeds": c1b_seed_summaries,
        "c1_vs_b6": comp_c1_vs_b6,
        "b7_vs_c1": comp_b7_vs_c1,
        "c1b_vs_b6": comp_c1b_vs_b6,
    }


def run_e3_edge_kinds(
    view_datasets: dict[str, RankDataset],
    *,
    primary_learner: str = "lr",
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """E3 edge-type leave-one-in and leave-one-out ablation (ALL, ONLY_*, NO_*)."""
    base_ds = view_datasets.get("ALL") or next(iter(view_datasets.values()))
    base_cv = run_nested_cv(base_ds, system="B7", learners=(primary_learner,), seed=seed)
    base_pq = base_cv["learners"][primary_learner]["oof_per_query"]

    b6_cv = run_nested_cv(base_ds, system="B6", learners=(primary_learner,), seed=seed)
    b6_pq = b6_cv["learners"][primary_learner]["oof_per_query"]

    rows: list[dict[str, Any]] = []
    for label, ds in sorted(view_datasets.items()):
        cv_r = run_nested_cv(ds, system="B7", learners=(primary_learner,), seed=seed)
        pq = cv_r["learners"][primary_learner]["oof_per_query"]
        sm = _summarize_per_query(pq)
        vs_all = compare_systems_paired(
            f"E3_{label}_vs_ALL",
            label,
            "ALL",
            _paired_metric(pq, base_pq),
            n_resamples=n_resamples,
            seed=seed,
        )
        vs_b6 = compare_systems_paired(
            f"E3_{label}_vs_B6",
            label,
            "B6",
            _paired_metric(pq, b6_pq),
            n_resamples=n_resamples,
            seed=seed,
        )
        rows.append(
            {
                "variant": label,
                **sm,
                "delta_vs_all": vs_all["mean_diff"],
                "ci_vs_all": [vs_all["ci_low"], vs_all["ci_high"]],
                "delta_vs_b6": vs_b6["mean_diff"],
                "ci_vs_b6": [vs_b6["ci_low"], vs_b6["ci_high"]],
            }
        )
    return {
        "experiment": "E3",
        "primary_learner": primary_learner,
        "b6_ndcg10": _summarize_per_query(b6_pq)["ndcg_10"],
        "all_ndcg10": _summarize_per_query(base_pq)["ndcg_10"],
        "variants": rows,
    }


def _simulate_degraded_rows(dataset: RankDataset, *, dropout_pct: int, seed: int) -> RankDataset:
    """Fallback row-level G degradation when running E4 on synthetic datasets without SQLite DBs."""
    cloned = copy.deepcopy(dataset)
    if dropout_pct <= 0:
        return cloned
    drop_prob = min(1.0, max(0.0, dropout_pct / 100.0))
    frac_keep = 1.0 - drop_prob
    rng = random.Random(int(seed))
    deg_cols = list(BASE_FAMILIES["G"])
    dist_cols = ("undir_seed_dist", "dir_seed_to_cand_dist", "dir_cand_to_seed_dist")
    for r in cloned.rows:
        # Independent Bernoulli disconnection of candidate's graph evidence under edge dropout
        if rng.random() < drop_prob:
            for col in deg_cols:
                if col in dist_cols:
                    r[col] = 4.0
                    if f"norm_{col}" in r:
                        r[f"norm_{col}"] = 1.0
                elif col == "unresolved_dyn_out_frac":
                    r[col] = 1.0
                    if f"norm_{col}" in r:
                        r[f"norm_{col}"] = 1.0
                else:
                    r[col] = 0.0
                    if f"norm_{col}" in r:
                        r[f"norm_{col}"] = 0.0
        else:
            for col in deg_cols:
                if col in dist_cols:
                    r[col] = min(4.0, float(r.get(col, 4.0)) / max(0.25, frac_keep))
                    if f"norm_{col}" in r:
                        r[f"norm_{col}"] = min(1.0, float(r[f"norm_{col}"]) / max(0.25, frac_keep))
                else:
                    v = float(r.get(col, 0.0)) * max(0.5, frac_keep)
                    r[col] = v
                    if f"norm_{col}" in r:
                        r[f"norm_{col}"] = float(r[f"norm_{col}"]) * max(0.5, frac_keep)
    return cloned


def run_e4_degradation(
    dataset_native: RankDataset,
    *,
    view_datasets: dict[str, RankDataset] | None = None,
    primary_learner: str = "lr",
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """E4 incomplete analysis: dropout 0/20/40/60% & cross-resolver native/naive_name/pycg."""
    b6_cv = run_nested_cv(dataset_native, system="B6", learners=(primary_learner,), seed=seed)
    b6_pq = b6_cv["learners"][primary_learner]["oof_per_query"]

    entries: dict[str, RankDataset] = {}
    if view_datasets:
        entries.update(view_datasets)
    else:
        for pct in (0, 20, 40, 60):
            entries[f"dropout_{pct}pct"] = (
                dataset_native
                if pct == 0
                else _simulate_degraded_rows(dataset_native, dropout_pct=pct, seed=seed + pct)
            )

    rows: list[dict[str, Any]] = []
    for label, ds in sorted(entries.items()):
        cv_r = run_nested_cv(ds, system="B7", learners=(primary_learner,), seed=seed)
        pq = cv_r["learners"][primary_learner]["oof_per_query"]
        sm = _summarize_per_query(pq)
        vs_b6 = compare_systems_paired(
            f"E4_{label}_vs_B6",
            label,
            "B6",
            _paired_metric(pq, b6_pq),
            n_resamples=n_resamples,
            seed=seed,
        )
        rows.append(
            {
                "view": label,
                **sm,
                "delta_vs_b6": vs_b6["mean_diff"],
                "ci_vs_b6": [vs_b6["ci_low"], vs_b6["ci_high"]],
            }
        )

    return {
        "experiment": "E4",
        "primary_learner": primary_learner,
        "b6_ndcg10": _summarize_per_query(b6_pq)["ndcg_10"],
        "conditions": rows,
    }


def run_e5_stratification(
    e1_res: dict[str, Any],
    dataset: RankDataset,
    *,
    resolver_quality_by_repo: dict[str, float] | None = None,
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """E5 stratification by identifier, multi-file, language, and resolution quality + H2."""
    chosen = str(e1_res["primary_learner"])
    per_b7 = e1_res["cv_b7"]["learners"][chosen]["oof_per_query"]
    per_b6 = e1_res["cv_b6"]["learners"][chosen]["oof_per_query"]

    def _subset_stat(name: str, qids: list[str]) -> dict[str, Any]:
        sub_p = [
            (
                str(per_b7[q]["repo"]),
                float(per_b7[q]["end_to_end"]["ndcg_10"]),
                float(per_b6[q]["end_to_end"]["ndcg_10"]),
            )
            for q in qids
            if q in per_b7 and q in per_b6
        ]
        st = compare_systems_paired(
            f"E5_{name}", "B7", "B6", sub_p, n_resamples=n_resamples, seed=seed
        )
        return {"stratum": name, **st}

    all_qids = sorted(set(per_b7.keys()) & set(per_b6.keys()))
    non_id_q = [q for q in all_qids if not per_b7[q].get("identifier_bearing", False)]
    id_q = [q for q in all_qids if per_b7[q].get("identifier_bearing", False)]
    multi_q = [q for q in all_qids if int(per_b7[q].get("gold_files_count", 1)) >= 2]
    single_q = [q for q in all_qids if int(per_b7[q].get("gold_files_count", 1)) < 2]

    strata: list[dict[str, Any]] = [
        _subset_stat("identifier_bearing=False", non_id_q),
        _subset_stat("identifier_bearing=True", id_q),
        _subset_stat("multi_file=True", multi_q),
        _subset_stat("multi_file=False", single_q),
    ]

    for lang in sorted(
        {str(per_b7[q].get("language", "")) for q in all_qids if per_b7[q].get("language")}
    ):
        lq = [q for q in all_qids if str(per_b7[q].get("language", "")) == lang]
        strata.append(_subset_stat(f"language={lang}", lq))

    for cat in sorted(
        {str(per_b7[q].get("category", "")) for q in all_qids if per_b7[q].get("category")}
    ):
        cq = [q for q in all_qids if str(per_b7[q].get("category", "")) == cat]
        strata.append(_subset_stat(f"category={cat}", cq))

    # Resolution quality tertiles across repos
    if resolver_quality_by_repo:
        q_scores = [
            (q, float(resolver_quality_by_repo.get(str(per_b7[q]["repo"]), 0.0))) for q in all_qids
        ]
        vals = sorted(v for _, v in q_scores)
        t1 = vals[len(vals) // 3] if vals else 0.0
        t2 = vals[(2 * len(vals)) // 3] if vals else 0.0
        strata.append(_subset_stat("res_quality=low", [q for q, v in q_scores if v <= t1]))
        strata.append(_subset_stat("res_quality=mid", [q for q, v in q_scores if t1 < v <= t2]))
        strata.append(_subset_stat("res_quality=high", [q for q, v in q_scores if v > t2]))

    h2_id = interaction_contrast_ci(
        [
            (
                str(per_b7[q]["repo"]),
                float(per_b7[q]["end_to_end"]["ndcg_10"]),
                float(per_b6[q]["end_to_end"]["ndcg_10"]),
            )
            for q in non_id_q
        ],
        [
            (
                str(per_b7[q]["repo"]),
                float(per_b7[q]["end_to_end"]["ndcg_10"]),
                float(per_b6[q]["end_to_end"]["ndcg_10"]),
            )
            for q in id_q
        ],
        n_resamples=n_resamples,
        seed=seed,
    )
    h2_mf = interaction_contrast_ci(
        [
            (
                str(per_b7[q]["repo"]),
                float(per_b7[q]["end_to_end"]["ndcg_10"]),
                float(per_b6[q]["end_to_end"]["ndcg_10"]),
            )
            for q in multi_q
        ],
        [
            (
                str(per_b7[q]["repo"]),
                float(per_b7[q]["end_to_end"]["ndcg_10"]),
                float(per_b6[q]["end_to_end"]["ndcg_10"]),
            )
            for q in single_q
        ],
        n_resamples=n_resamples,
        seed=seed,
    )

    return {
        "experiment": "E5",
        "primary_learner": chosen,
        "strata": strata,
        "h2_nonid_minus_id": h2_id,
        "h2_multifile_minus_single": h2_mf,
    }


def run_e6_pooling(
    ds_primary: RankDataset,
    *,
    ds_bm25only: RankDataset | None = None,
    primary_learner: str = "lr",
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """E6 pool vs ranking: pool recall@K, C2 (bm25only), and fixed_pool vs end_to_end."""
    # Pool recall at K in {20, 50, 100, 300}
    by_q: dict[str, list[dict[str, Any]]] = {}
    for r in ds_primary.rows:
        by_q.setdefault(str(r["query_id"]), []).append(r)

    recall_at_k: dict[str, float] = {}
    for k in (20, 50, 100, 300):
        vals: list[float] = []
        for qid, qrows in sorted(by_q.items()):
            ordered = sorted(qrows, key=lambda x: int(x.get("pool_rank", 999999)))[:k]
            qrels = ds_primary.qrels_by_qid.get(qid, {})
            if qrels:
                vals.append(pool_recall([str(x["doc_id"]) for x in ordered], qrels))
        recall_at_k[f"pool_recall@{k}"] = round(sum(vals) / max(1, len(vals)), 6)

    cv_p = run_nested_cv(ds_primary, system="B7", learners=(primary_learner,), seed=seed)
    pq_p = cv_p["learners"][primary_learner]["oof_per_query"]

    c2_summary: dict[str, Any] | None = None
    c2_vs_primary: dict[str, Any] | None = None
    if ds_bm25only is not None:
        cv_c2 = run_nested_cv(ds_bm25only, system="B7", learners=(primary_learner,), seed=seed)
        pq_c2 = cv_c2["learners"][primary_learner]["oof_per_query"]
        c2_summary = _summarize_per_query(pq_c2)
        c2_vs_primary = compare_systems_paired(
            "E6_primary_vs_C2",
            "B7_primary_pool",
            "C2_bm25only",
            _paired_metric(pq_p, pq_c2),
            n_resamples=n_resamples,
            seed=seed,
        )

    # Flag repos with unindexed_gold > 30%
    repo_gold: dict[str, tuple[int, int]] = {}
    for _qid, qm in ds_primary.query_meta.items():
        repo_nm = str(qm["repo"])
        un, tot = repo_gold.get(repo_nm, (0, 0))
        repo_gold[repo_nm] = (
            un + int(qm.get("unindexed_gold", 0)),
            tot + int(qm.get("total_gold_pos", 0)),
        )
    flagged_repos = sorted(
        repo_nm for repo_nm, (un, tot) in repo_gold.items() if tot > 0 and (un / tot) > 0.30
    )

    return {
        "experiment": "E6",
        "primary_learner": primary_learner,
        "pool_recall_curve": recall_at_k,
        "primary_end_to_end": _summarize_per_query(pq_p, setting="end_to_end"),
        "primary_fixed_pool": _summarize_per_query(pq_p, setting="fixed_pool"),
        "c2_bm25only": c2_summary,
        "primary_vs_c2": c2_vs_primary,
        "unindexed_gold_gt30pct_repos": flagged_repos,
    }


def run_e7_dense_hybrid(
    ds_dense: RankDataset,
    *,
    primary_learner: str = "lr",
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """E7 (P1): B6d vs B8 (marginal value of x_G on top of L+C+R+2 dense pool features)."""
    has_dense = bool(ds_dense.rows) and ("dense_pool_cosine" in ds_dense.rows[0])
    if not has_dense:
        return {
            "experiment": "E7",
            "available": False,
            "reason": "dense_pool_cosine absent in dataset rows",
        }

    cv_b6d = run_nested_cv(ds_dense, system="B6d", learners=(primary_learner,), seed=seed)
    cv_b8 = run_nested_cv(ds_dense, system="B8", learners=(primary_learner,), seed=seed)
    pq_6d = cv_b6d["learners"][primary_learner]["oof_per_query"]
    pq_8 = cv_b8["learners"][primary_learner]["oof_per_query"]

    comp = compare_systems_paired(
        "H_dense_B8_vs_B6d",
        "B8",
        "B6d",
        _paired_metric(pq_8, pq_6d),
        n_resamples=n_resamples,
        seed=seed,
    )
    return {
        "experiment": "E7",
        "available": True,
        "primary_learner": primary_learner,
        "b6d_summary": _summarize_per_query(pq_6d),
        "b8_summary": _summarize_per_query(pq_8),
        "b8_vs_b6d": comp,
    }


def run_x1_x7_diagnostics(
    dataset: RankDataset,
    *,
    primary_learner: str = "lr",
    e1_res: dict[str, Any] | None = None,
    weak_dataset: RankDataset | None = None,
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """Diagnostics X1-X7: learners, feature grid, LOLO, learning curves, weak aug, importance."""
    # X1: all learners including lgbm_reg exploratory (reuse E1 CV results if already computed)
    b6_map: dict[str, Any] = dict((e1_res or {}).get("cv_b6", {}).get("learners", {}))
    b7_map: dict[str, Any] = dict((e1_res or {}).get("cv_b7", {}).get("learners", {}))
    missing_lns = tuple(ln for ln in ALL_LEARNERS if ln not in b6_map or ln not in b7_map)
    if missing_lns:
        cv_x1_b6 = run_nested_cv(
            dataset, system="B6", learners=missing_lns, seed=seed, cache_dir=cache_dir
        )
        cv_x1_b7 = run_nested_cv(
            dataset, system="B7", learners=missing_lns, seed=seed, cache_dir=cache_dir
        )
        b6_map.update(cv_x1_b6["learners"])
        b7_map.update(cv_x1_b7["learners"])
    x1_rows = []
    for ln in ALL_LEARNERS:
        s6 = b6_map[ln]["summary"]
        s7 = b7_map[ln]["summary"]
        x1_rows.append(
            {
                "learner": ln,
                "b6_ndcg10": s6["ndcg_10"],
                "b7_ndcg10": s7["ndcg_10"],
                "delta_b7_b6": round(s7["ndcg_10"] - s6["ndcg_10"], 6),
                "b7_mrr1": s7["mrr_rel1"],
                "b7_recall10": s7["recall_10"],
            }
        )

    # X2: 8-subset feature grid
    x2_rows = []
    for sub in X2_ABLATION_GRID:
        cv_s = run_nested_cv(
            dataset, system=sub, learners=(primary_learner,), seed=seed, cache_dir=cache_dir
        )
        sm = cv_s["learners"][primary_learner]["summary"]
        x2_rows.append({"subset": sub, "features_count": len(features_for_system(sub)), **sm})

    # X3: Leave-one-language-out cross-lingual generalization (languages with >=3 non-test repos)
    lang_repos: dict[str, set[str]] = {}
    for r in dataset.rows:
        rn = str(r["repo"])
        if rn in dataset.test_repos or rn in dataset.weak_only_repos:
            continue
        lg = str(r.get("language", ""))
        if lg:
            lang_repos.setdefault(lg, set()).add(rn)
    all_tr_repos = sorted({rn for rs in lang_repos.values() for rn in rs})
    x3_rows: list[dict[str, Any]] = []
    for lang, held_repos in sorted(lang_repos.items()):
        if len(held_repos) < 3 or len(all_tr_repos) <= len(held_repos):
            continue
        train_r = [r for r in all_tr_repos if r not in held_repos]
        sub_tr_ds = copy.deepcopy(dataset)
        sub_tr_ds.rows = [r for r in dataset.rows if str(r["repo"]) in set(train_r)]
        held_rows = dataset.split_rows_by_repo(held_repos, for_training=False)
        m6, _ = fit_final_trainval_model(sub_tr_ds, system="B6", learner=primary_learner, seed=seed)
        m7, _ = fit_final_trainval_model(sub_tr_ds, system="B7", learner=primary_learner, seed=seed)
        p6 = predict_with_model(m6, held_rows, dataset)
        p7 = predict_with_model(m7, held_rows, dataset)
        n6 = sum(v["metrics"]["ndcg_10"] for v in p6["queries"].values()) / max(
            1, len(p6["queries"])
        )
        n7 = sum(v["metrics"]["ndcg_10"] for v in p7["queries"].values()) / max(
            1, len(p7["queries"])
        )
        x3_rows.append(
            {
                "held_out_language": lang,
                "held_out_repos": len(held_repos),
                "eval_queries": len(p7["queries"]),
                "b6_ndcg10": round(n6, 6),
                "b7_ndcg10": round(n7, 6),
                "delta": round(n7 - n6, 6),
            }
        )

    # X4: Sample-efficiency learning curves at 25%, 50%, 75%, 100% of TRAINVAL repos
    x4_rows: list[dict[str, Any]] = []
    if len(all_tr_repos) >= 4:
        for frac in (0.25, 0.50, 0.75, 1.0):
            k_pick = max(2, int(round(frac * len(all_tr_repos))))
            n_curve_seeds = 1 if frac >= 1.0 else 3
            vals_6, vals_7 = [], []
            for cs in range(n_curve_seeds):
                if frac >= 1.0:
                    picked = set(all_tr_repos)
                else:
                    rng = random.Random(seed + int(frac * 100) + cs)
                    picked = set(rng.sample(all_tr_repos, k_pick))
                c6 = run_nested_cv(
                    dataset, system="B6", learners=(primary_learner,), seed=seed, repo_subset=picked
                )
                c7 = run_nested_cv(
                    dataset, system="B7", learners=(primary_learner,), seed=seed, repo_subset=picked
                )
                vals_6.append(float(c6["learners"][primary_learner]["summary"]["ndcg_10"]))
                vals_7.append(float(c7["learners"][primary_learner]["summary"]["ndcg_10"]))
            m6_v = sum(vals_6) / len(vals_6)
            m7_v = sum(vals_7) / len(vals_7)
            x4_rows.append(
                {
                    "fraction": frac,
                    "repos_count": k_pick,
                    "b6_ndcg10": round(m6_v, 6),
                    "b7_ndcg10": round(m7_v, 6),
                    "delta": round(m7_v - m6_v, 6),
                }
            )

    # X5: Weak supervision augmentation (strictly flagged weak=True)
    x5_res: dict[str, Any] = {"available": False, "weak": True}
    if weak_dataset is not None and weak_dataset.rows:
        weak_extra = weak_dataset.split_rows_by_repo(
            {str(r["repo"]) for r in weak_dataset.rows if str(r["repo"]) not in dataset.test_repos},
            for_training=True,
        )
        cv_w = run_nested_cv(
            dataset,
            system="B7",
            learners=(primary_learner,),
            seed=seed,
            extra_train_rows=weak_extra,
        )
        x5_res = {
            "available": True,
            "weak": True,
            "extra_train_rows": len(weak_extra),
            "b7_with_weak": cv_w["learners"][primary_learner]["summary"],
            "b7_human_only": cv_x1_b7["learners"][primary_learner]["summary"],
        }

    # X6: Grouped family permutation importance + LR coefficient stability + LGBM gain
    m_b7, _ = fit_final_trainval_model(dataset, system="B7", learner=primary_learner, seed=seed)
    eval_rows = dataset.split_rows_by_repo(all_tr_repos, for_training=False)
    by_q: dict[str, list[dict[str, Any]]] = {}
    for r in eval_rows:
        by_q.setdefault(str(r["query_id"]), []).append(r)

    base_sc = {
        q: m_b7.predict_scores(rows_to_matrix(qrs, m_b7.feature_names)).tolist()
        for q, qrs in by_q.items()
    }
    base_ev = evaluate_predicted_queries(by_q, base_sc, dataset)
    base_ndcg = sum(v["end_to_end"]["ndcg_10"] for v in base_ev.values()) / max(1, len(base_ev))

    rng_p = random.Random(seed + 77)
    fam_perm: list[dict[str, Any]] = []
    for fam in ("L", "C", "R", "G"):
        fcols = set(BASE_FAMILIES[fam])
        perm_rows = copy.deepcopy(eval_rows)
        # Permute all columns of this family jointly across rows inside each query
        pq_map: dict[str, list[dict[str, Any]]] = {}
        for pr in perm_rows:
            pq_map.setdefault(str(pr["query_id"]), []).append(pr)
        for qrs in pq_map.values():
            payloads = [{c: pr.get(c, 0.0) for c in fcols} for pr in qrs]
            rng_p.shuffle(payloads)
            for pr, pl in zip(qrs, payloads, strict=True):
                pr.update(pl)
        p_sc = {
            q: m_b7.predict_scores(rows_to_matrix(qrs, m_b7.feature_names)).tolist()
            for q, qrs in pq_map.items()
        }
        p_ev = evaluate_predicted_queries(pq_map, p_sc, dataset)
        p_ndcg = sum(v["end_to_end"]["ndcg_10"] for v in p_ev.values()) / max(1, len(p_ev))
        fam_perm.append(
            {
                "family": fam,
                "baseline_ndcg10": round(base_ndcg, 6),
                "permuted_ndcg10": round(p_ndcg, 6),
                "ndcg10_drop": round(base_ndcg - p_ndcg, 6),
            }
        )

    # Top feature weights / gains (with correlated-feature caveat)
    m_lr, _ = fit_final_trainval_model(dataset, system="B7", learner="lr", seed=seed)
    lr_weights: list[dict[str, Any]] = sorted(
        [
            {"feature": fn, "coef": round(float(c), 6), "abs_coef": round(abs(float(c)), 6)}
            for fn, c in zip(m_lr.feature_names, m_lr.lr_coef, strict=True)
        ],
        key=lambda x: -float(x["abs_coef"]),
    )
    m_lgb, _ = fit_final_trainval_model(dataset, system="B7", learner="lgbm_gbdt", seed=seed)
    booster = m_lgb._get_booster()
    gains = booster.feature_importance(importance_type="gain")
    lgb_gains: list[dict[str, Any]] = sorted(
        [
            {"feature": fn, "gain": round(float(g), 4)}
            for fn, g in zip(m_lgb.feature_names, gains, strict=True)
        ],
        key=lambda x: -float(x["gain"]),
    )

    # X7: OOF top-10 improved and top-10 degraded queries (B7 vs B6)
    per_6 = b6_map[primary_learner]["oof_per_query"]
    per_7 = b7_map[primary_learner]["oof_per_query"]
    deltas_q = [
        {
            "qid": qid,
            "repo": per_7[qid]["repo"],
            "b6_ndcg10": round(float(per_6[qid]["end_to_end"]["ndcg_10"]), 6),
            "b7_ndcg10": round(float(per_7[qid]["end_to_end"]["ndcg_10"]), 6),
            "delta": round(
                float(per_7[qid]["end_to_end"]["ndcg_10"])
                - float(per_6[qid]["end_to_end"]["ndcg_10"]),
                6,
            ),
        }
        for qid in sorted(set(per_6.keys()) & set(per_7.keys()))
    ]
    top_improved = sorted(deltas_q, key=lambda x: (-x["delta"], x["qid"]))[:10]
    top_degraded = sorted(deltas_q, key=lambda x: (x["delta"], x["qid"]))[:10]

    return {
        "primary_learner": primary_learner,
        "X1_learners": x1_rows,
        "X2_ablation_grid": x2_rows,
        "X3_lolo": x3_rows,
        "X4_learning_curves": x4_rows,
        "X5_weak_supervision": x5_res,
        "X6_importance": {
            "multicollinearity_note": (
                "Features within families L, C, R, G are strongly correlated (e.g., BM25 "
                "and PageRank); grouped permutation measures family drop, not causal weights."
            ),
            "grouped_family_permutation": fam_perm,
            "lr_coefficients_top15": lr_weights[:15],
            "lgbm_gain_top15": lgb_gains[:15],
        },
        "X7_casebook": {"top_10_improved": top_improved, "top_10_degraded": top_degraded},
    }


def run_final_test_evaluation(
    ds_trainval: RankDataset,
    ds_test: RankDataset,
    *,
    primary_learner: str,
    baseline_test_runs: dict[str, dict[str, list[str]]] | None = None,
    n_resamples: int = 10000,
    seed: int = DEFAULT_STATS_SEED,
) -> dict[str, Any]:
    """Fit B6, B7, B6a, B7a on full TRAINVAL and evaluate ONCE on frozen TEST split (O12)."""
    models: dict[str, Any] = {}
    preds: dict[str, dict[str, Any]] = {}
    test_rows = ds_test.split_rows_by_repo(sorted(ds_test.test_repos), for_training=False)

    for sys_name in ("B6a", "B6", "B7a", "B7"):
        mdl, finfo = fit_final_trainval_model(
            ds_trainval, system=sys_name, learner=primary_learner, seed=seed
        )
        models[sys_name] = finfo
        pr = predict_with_model(mdl, test_rows, ds_test, setting="end_to_end")
        # Normalize shape to match evaluate_predicted_queries per_query dict cleanly
        per_q: dict[str, dict[str, Any]] = {}
        for qid, qd in pr["queries"].items():
            per_q[qid] = {
                "qid": qid,
                "repo": qd["repo"],
                "end_to_end": qd["metrics"],
            }
        preds[sys_name] = per_q

    unsup_test = _unsupervised_b2_b3_b4_per_query(ds_test, baseline_test_runs)
    per_6 = preds["B6"]
    per_7 = preds["B7"]

    systems_table = []
    for sn in ("B0", "B1", "B2", "B3", "B4", "B4a", "B6a", "B6", "B7a", "B7"):
        pq = preds[sn] if sn in preds else unsup_test.get(sn, {})
        systems_table.append({"system": sn, **_summarize_per_query(pq, setting="end_to_end")})

    holm = holm_bonferroni_family(
        [
            compare_systems_paired(
                "H1", "B7", "B6", _paired_metric(per_7, per_6), n_resamples=n_resamples, seed=seed
            ),
            compare_systems_paired(
                "H1b",
                "B7",
                "B3",
                _paired_metric(per_7, unsup_test.get("B3", {})),
                n_resamples=n_resamples,
                seed=seed,
            ),
            compare_systems_paired(
                "H1c",
                "B7",
                "B4",
                _paired_metric(per_7, unsup_test.get("B4", {})),
                n_resamples=n_resamples,
                seed=seed,
            ),
        ],
        alpha=0.05,
    )
    return {
        "stage": "final-test",
        "primary_learner": primary_learner,
        "models_fit": models,
        "test_repos": sorted(ds_test.test_repos),
        "systems_summary": systems_table,
        "confirmatory_holm_family": holm,
    }


def run_x8_file_ppr(
    ds_with_file_ppr: RankDataset,
    *,
    primary_learner: str = "lr",
    n_resamples: int = 2000,
    seed: int = DEFAULT_STATS_SEED,
    cache_dir: Path | None = None,
) -> dict[str, Any]:
    """X8 exploratory comparison (O16): B6f (B6 + file_ppr) vs B7f (B7 + file_ppr)."""
    has_fp = bool(ds_with_file_ppr.rows) and ("file_ppr" in ds_with_file_ppr.rows[0])
    if not has_fp:
        return {
            "experiment": "X8",
            "exploratory": True,
            "available": False,
            "reason": "file_ppr column absent; build dataset with include_file_ppr=True.",
        }
    cv_6 = run_nested_cv(
        ds_with_file_ppr, system="B6", learners=(primary_learner,), seed=seed, cache_dir=cache_dir
    )
    cv_6f = run_nested_cv(
        ds_with_file_ppr, system="B6f", learners=(primary_learner,), seed=seed, cache_dir=cache_dir
    )
    cv_7f = run_nested_cv(
        ds_with_file_ppr, system="B7f", learners=(primary_learner,), seed=seed, cache_dir=cache_dir
    )
    pq_6 = cv_6["learners"][primary_learner]["oof_per_query"]
    pq_6f = cv_6f["learners"][primary_learner]["oof_per_query"]
    pq_7f = cv_7f["learners"][primary_learner]["oof_per_query"]
    return {
        "experiment": "X8",
        "exploratory": True,
        "available": True,
        "primary_learner": primary_learner,
        "b6_summary": _summarize_per_query(pq_6),
        "b6f_summary": _summarize_per_query(pq_6f),
        "b7f_summary": _summarize_per_query(pq_7f),
        "b6f_vs_b6": compare_systems_paired(
            "X8_B6f_vs_B6", "B6f", "B6", _paired_metric(pq_6f, pq_6), n_resamples=n_resamples, seed=seed
        ),
        "b7f_vs_b6f": compare_systems_paired(
            "X8_B7f_vs_B6f",
            "B7f",
            "B6f",
            _paired_metric(pq_7f, pq_6f),
            n_resamples=n_resamples,
            seed=seed,
        ),
    }

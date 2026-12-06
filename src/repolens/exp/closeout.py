"""Task 0 Phase 5 close-out summary generator (collects Phase 2-4 dev & raw metrics cleanly)."""

from __future__ import annotations

import csv
import json
import random
import statistics
import time
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.exp.runner import (
    _simulate_degraded_rows,
    run_e1_main,
    run_e2_controls,
    run_e3_edge_kinds,
    run_e4_degradation,
    run_x8_file_ppr,
)
from repolens.exp.stats import compute_mde_power
from repolens.features.schema import FEATURE_NAMES, FEATURE_VERSION, feature_schema_hash
from repolens.rank.dataset import RankDataset


def _count_golden_tests(golden_dir: Path = Path("tests/golden")) -> dict[str, Any]:
    per_lang: dict[str, dict[str, int]] = {}
    tot_sym = 0
    tot_imp = 0
    tot_inh = 0
    tot_calls = 0
    for fp in sorted(golden_dir.glob("*.json")):
        d = json.loads(fp.read_text(encoding="utf-8"))
        ns = len(d.get("symbols", []))
        ni = len(d.get("imports", []))
        nh = len(d.get("inherits", []))
        nc = len(d.get("calls", []))
        tot_sym += ns
        tot_imp += ni
        tot_inh += nh
        tot_calls += nc
        per_lang[fp.stem] = {
            "symbols": ns,
            "imports": ni,
            "inherits": nh,
            "calls": nc,
        }
    return {
        "languages": len(per_lang),
        "total_symbols": tot_sym,
        "total_imports": tot_imp,
        "total_inherits": tot_inh,
        "total_calls": tot_calls,
        "total_assertions": tot_sym + tot_imp + tot_inh + tot_calls,
        "per_language": per_lang,
    }


def _summarize_phase2_closeout(raw_dir: Path = Path("results/phase2/raw")) -> dict[str, Any]:
    eff = json.loads((raw_dir / "eval_efficiency_final.json").read_text(encoding="utf-8"))
    per_repo = eff.get("per_repo", [])
    db_sizes = [float(r["db_size_bytes"]) / (1024 * 1024) for r in per_repo if "db_size_bytes" in r]
    kb_per_kloc = [float(r["kb_per_kloc"]) for r in per_repo if "kb_per_kloc" in r]
    peak_rss_mb = [
        float(r["peak_rss_bytes"]) / (1024 * 1024) for r in per_repo if "peak_rss_bytes" in r
    ]
    wall_ms = [float(r["median_wall_ms"]) for r in per_repo if "median_wall_ms" in r]
    p1_wall_ms = [float(r["phase1_wall_ms"]) for r in per_repo if "phase1_wall_ms" in r]
    kloc_s = [float(r["median_kloc_per_sec"]) for r in per_repo if "median_kloc_per_sec" in r]

    # Per-baseline timing comparisons across repos where available
    base_times: dict[str, list[float]] = {}
    base_rss: dict[str, list[float]] = {}
    for r in per_repo:
        for bname, bobj in r.get("baselines", {}).items():
            if bobj.get("available") and not bobj.get("failed") and "wall_ms" in bobj:
                base_times.setdefault(bname, []).append(float(bobj["wall_ms"]))
            if bobj.get("available") and "peak_rss_bytes" in bobj:
                base_rss.setdefault(bname, []).append(float(bobj["peak_rss_bytes"]) / (1024 * 1024))

    incr = json.loads((raw_dir / "eval_incremental.json").read_text(encoding="utf-8"))
    rob = json.loads((raw_dir / "eval_robustness_final.json").read_text(encoding="utf-8"))
    calls = json.loads((raw_dir / "eval_calls_final.json").read_text(encoding="utf-8"))
    imps = json.loads((raw_dir / "eval_imports_final.json").read_text(encoding="utf-8"))
    tsts = json.loads((raw_dir / "eval_tests_final.json").read_text(encoding="utf-8"))
    syms = json.loads((raw_dir / "eval_symbols_final.json").read_text(encoding="utf-8"))
    comp = json.loads((raw_dir / "eval_complexity_final.json").read_text(encoding="utf-8"))

    d8_counts: dict[str, Counter[str]] = {}
    d8_total = 0
    with (raw_dir / "d8_dev50_check.csv").open("r", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            d8_total += 1
            st = str(row.get("status", ""))
            rsn = str(row.get("reason", "")) or "OK"
            d8_counts.setdefault(st, Counter())[rsn] += 1

    f1_rows = list(csv.DictReader((raw_dir / "f1_jobs_scaling.csv").open("r", encoding="utf-8")))
    f1_all_hash_match = all(
        str(r.get("hash_match_all_jobs", "")).lower() == "true" for r in f1_rows
    )

    task0_p3 = json.loads(Path("results/phase3/raw/task0_audit.json").read_text(encoding="utf-8"))
    ret_eff = json.loads(
        Path("results/phase3/raw/eval_retrieval_efficiency.json").read_text(encoding="utf-8")
    )

    # Compute resolved rates on phase 2 final edges
    call_totals = {}
    for lg, counts in calls.get("by_language_status", {}).items():
        tot = sum(int(v) for v in counts.values())
        call_totals[lg] = {
            **counts,
            "total": tot,
            "resolved_pct": round(100.0 * int(counts.get("resolved", 0)) / max(1, tot), 2),
        }

    imp_totals = {}
    for lg, counts in imps.get("by_language_status", {}).items():
        tot = sum(int(v) for v in counts.values())
        imp_totals[lg] = {
            **counts,
            "total": tot,
            "resolved_pct": round(100.0 * int(counts.get("resolved", 0)) / max(1, tot), 2),
        }

    return {
        "repos_evaluated": len(per_repo),
        "efficiency": {
            "median_wall_ms": round(statistics.median(wall_ms), 2) if wall_ms else 0.0,
            "p95_wall_ms": round(sorted(wall_ms)[int(0.95 * (len(wall_ms) - 1))], 2)
            if wall_ms
            else 0.0,
            "phase1_median_wall_ms": round(statistics.median(p1_wall_ms), 2) if p1_wall_ms else 0.0,
            "median_kloc_per_sec": round(statistics.median(kloc_s), 3) if kloc_s else 0.0,
            "median_peak_rss_mb": round(statistics.median(peak_rss_mb), 2) if peak_rss_mb else 0.0,
            "max_peak_rss_mb": round(max(peak_rss_mb), 2) if peak_rss_mb else 0.0,
            "median_db_size_mb": round(statistics.median(db_sizes), 2) if db_sizes else 0.0,
            "median_kb_per_kloc": round(statistics.median(kb_per_kloc), 2) if kb_per_kloc else 0.0,
            "baselines_median_wall_ms": {
                k: round(statistics.median(v), 2) for k, v in sorted(base_times.items())
            },
            "baselines_median_rss_mb": {
                k: round(statistics.median(v), 2) for k, v in sorted(base_rss.items())
            },
        },
        "incremental": {
            "repos": [
                {
                    "repo": g["repo"],
                    "commits_tested": g["commits_tested"],
                    "all_graph_hashes_identical": g["all_graph_hashes_identical"],
                    "median_full_wall_ms": g["median_full_wall_ms"],
                    "median_incr_wall_ms": g["median_incr_wall_ms"],
                    "median_parse_ms": g["median_parse_ms"],
                    "speedup_ratio": g["speedup_ratio"],
                }
                for g in incr.get("git_history_results", [])
            ]
        },
        "jobs_scaling": {
            "rows": len(f1_rows),
            "all_graph_hashes_identical_across_jobs": f1_all_hash_match,
        },
        "robustness_curve_summary": rob.get("curve_summary", {}),
        "calls_final_by_lang": call_totals,
        "imports_final_by_lang": imp_totals,
        "tests_final_by_lang": tsts.get("by_language_status", {}),
        "symbols_final": syms.get("summary_tools", {}),
        "complexity_final_by_lang": comp.get("summary_by_language_lizard", {}),
        "d8_dev50_check": {
            "rows": d8_total,
            "status_reasons": {k: dict(sorted(v.items())) for k, v in sorted(d8_counts.items())},
        },
        "phase3_c_cpp_and_method_audit": task0_p3,
        "phase3_retrieval_latencies": ret_eff.get("summary_latencies_ms", {}),
    }


def _compute_mde_sweep() -> list[dict[str, Any]]:
    grid = []
    for sd in (0.15, 0.18, 0.22, 0.25):
        for qpr in (6.0, 8.0, 10.0):
            grid.append(
                compute_mde_power(
                    n_repos=22,
                    queries_per_repo=qpr,
                    icc=0.10,
                    sd_delta=sd,
                    alpha=0.05 / 3.0,
                    power=0.80,
                )
            )
    return grid


def _run_synthetic_plumbing_benchmark(seed: int = 20260401) -> dict[str, Any]:
    """Run in-memory synthetic E1/E2/E3/E4/X8 plumbing benchmark cleanly without writing fake labels."""
    rng = random.Random(seed)
    n_repos = 6
    q_per_repo = 2
    cands_per_q = 15
    repos = [f"syn_repo_{i:02d}" for i in range(n_repos)]
    folds = {r: (i % 5) for i, r in enumerate(repos)}
    langs = ["python", "javascript", "typescript", "java", "go", "c", "cpp"]

    rows: list[dict[str, Any]] = []
    qrels: dict[str, dict[str, int]] = {}
    b2_order: dict[str, list[str]] = {}
    qmeta: dict[str, dict[str, Any]] = {}

    for r_i, repo in enumerate(repos):
        lang = langs[r_i % len(langs)]
        for q_i in range(q_per_repo):
            qid = f"syn_q_{r_i:02d}_{q_i}"
            qtype = ("how", "where", "what", "trace")[q_i % 4]
            qmeta[qid] = {
                "repo": repo,
                "language": lang,
                "qtype": qtype,
                "fold": folds[repo],
            }
            qrels[qid] = {}
            scored_b2: list[tuple[float, str]] = []
            for c_i in range(cands_per_q):
                did = f"{repo}_fn_{q_i}_{c_i:02d}"
                is_rel = 1 if c_i < 2 else 0
                if c_i == 0:
                    qrels[qid][did] = 2
                elif c_i == 1:
                    qrels[qid][did] = 1
                row: dict[str, Any] = {
                    "query_id": qid,
                    "doc_id": did,
                    "repo": repo,
                    "language": lang,
                    "qtype": qtype,
                    "fold": folds[repo],
                    "relevance": 2 if c_i == 0 else (1 if c_i == 1 else 0),
                    "in_pool": 1,
                }
                for fname in FEATURE_NAMES:
                    v = round(rng.uniform(0.0, 1.0), 4)
                    row[fname] = v
                    row[f"norm_{fname}"] = v
                # Inject modest realistic signal into v1.0.2 FEATURE_NAMES for plumbing check
                lex_sig = rng.uniform(0.3, 0.7) + (0.25 if is_rel else 0.0)
                row["bm25_body"] = round(lex_sig, 4)
                row["bm25_name"] = round(lex_sig * 1.1, 4)
                row["query_token_coverage"] = round(min(1.0, 0.35 + (0.35 if is_rel else 0.0)), 4)
                row["loc_code"] = round(rng.uniform(10.0, 80.0), 2)
                row["cyclomatic"] = float(rng.randint(1, 10))
                row["graph_b4_ppr_score"] = round(
                    rng.uniform(0.0, 0.2) + (0.6 if is_rel else 0.0), 4
                )
                row["undir_seed_dist"] = float(1 if is_rel else rng.choice([2, 3, 4]))
                row["resolved_in_degree"] = float(3 if is_rel else rng.randint(0, 2))
                row["best_path_resolved_frac"] = round(1.0 if is_rel else rng.uniform(0.0, 0.5), 4)
                row["file_ppr"] = round(rng.uniform(0.0, 0.3) + (0.4 if is_rel else 0.0), 4)
                for fn in (
                    "bm25_body",
                    "bm25_name",
                    "query_token_coverage",
                    "loc_code",
                    "cyclomatic",
                    "graph_b4_ppr_score",
                    "undir_seed_dist",
                    "resolved_in_degree",
                    "best_path_resolved_frac",
                    "file_ppr",
                ):
                    row[f"norm_{fn}"] = float(row[fn])
                row["b2_bm25f_score"] = row["bm25_name"]
                rows.append(row)
                scored_b2.append((-row["b2_bm25f_score"], did))
            scored_b2.sort()
            b2_order[qid] = [d for _, d in scored_b2]

    ds = RankDataset(
        rows=rows,
        folds_by_repo=folds,
        test_repos=set(),
        weak_only_repos=set(),
        qrels_by_qid=qrels,
        b2_order_by_qid=b2_order,
        query_meta=qmeta,
        metadata={
            "feature_schema_hash": feature_schema_hash(),
            "edge_view": "native",
            "synthetic_plumbing_only": True,
        },
    )

    t0 = time.perf_counter()
    e1 = run_e1_main(ds, learners=("lr",), primary_learner="lr", n_resamples=50, seed=seed)
    t_e1 = round((time.perf_counter() - t0) * 1000.0, 2)

    t1 = time.perf_counter()
    e2 = run_e2_controls(ds, primary_learner="lr", n_seeds=2, n_resamples=50, seed=seed)
    t_e2 = round((time.perf_counter() - t1) * 1000.0, 2)

    t2 = time.perf_counter()
    e3 = run_e3_edge_kinds({"ALL": ds}, primary_learner="lr", n_resamples=50, seed=seed)
    t_e3 = round((time.perf_counter() - t2) * 1000.0, 2)

    t3 = time.perf_counter()
    e4 = run_e4_degradation(
        ds,
        view_datasets={
            "dropout_0pct": ds,
            "dropout_20pct": _simulate_degraded_rows(ds, dropout_pct=20, seed=seed + 20),
        },
        primary_learner="lr",
        n_resamples=50,
        seed=seed,
    )
    t_e4 = round((time.perf_counter() - t3) * 1000.0, 2)

    t4 = time.perf_counter()
    x8 = run_x8_file_ppr(ds, primary_learner="lr", n_resamples=50, seed=seed)
    t_x8 = round((time.perf_counter() - t4) * 1000.0, 2)

    # Also measure single B6/B7 train+predict timing with lgbm_ranker on split folds
    from repolens.rank.cv import predict_with_model

    # Single direct LightGBM LambdaRank fit+predict timing without inner grid CV
    from repolens.rank.families import features_for_system
    from repolens.rank.learners import fit_learner

    t_lgb0 = time.perf_counter()
    lgb_m = fit_learner(
        system="B7",
        learner="lgbm_ranker",
        feature_names=features_for_system("B7"),
        train_rows=ds.rows,
        params={"num_leaves": 15, "n_estimators": 25, "learning_rate": 0.05},
        seed=seed,
    )
    t_lgb_train = round((time.perf_counter() - t_lgb0) * 1000.0, 2)
    t_lgb1 = time.perf_counter()
    _ = predict_with_model(lgb_m, ds.rows, ds)
    t_lgb_pred = round((time.perf_counter() - t_lgb1) * 1000.0, 2)

    return {
        "note": "NON-SCIENTIFIC synthetic plumbing run only; zero real human labels.",
        "n_repos": n_repos,
        "n_queries": len(qmeta),
        "n_rows": len(rows),
        "wall_ms": {
            "e1": t_e1,
            "e2": t_e2,
            "e3": t_e3,
            "e4": t_e4,
            "x8": t_x8,
            "lgbm_ranker_b7_fit_ms": t_lgb_train,
            "lgbm_ranker_b7_predict_ms": t_lgb_pred,
        },
        "e1_summary": e1.get("systems_summary", []),
        "e2_summary": {
            "b6_ndcg10": e2.get("b6_summary", {}).get("ndcg_10"),
            "b7_ndcg10": e2.get("b7_summary", {}).get("ndcg_10"),
            "c1_mean_ndcg10": e2.get("c1_mean_ndcg10"),
            "c1b_mean_ndcg10": e2.get("c1b_mean_ndcg10"),
        },
        "e3_summary": e3,
        "e4_summary": e4,
        "x8_summary": x8,
    }


def _estimate_team_hours() -> dict[str, Any]:
    # Transparent arithmetic from protocol item counts & conservative timing rates
    trainval_q = 22 * 8  # 176 queries across 22 TRAINVAL repos
    test_q = 8 * 8  # 64 queries across 8 TEST repos
    total_q = trainval_q + test_q  # 240 queries
    pool_per_q = 35  # typical merged deduped A5 pool size (k <= 40-50)
    total_cands = total_q * pool_per_q  # 8,400 pairs
    e8_bundles = 150
    e8_overlap_bundles = 38  # 25% of 150
    p2_edges = 210 + 100  # dev 210 + heldout ~100
    usability_sessions = 12  # O21 optional P2 pilot

    qa_author_hr = round((total_q * 4.0) / 60.0, 1)  # ~4 min per grounded question
    pool_label_hr = round((total_cands * 0.35) / 60.0, 1)  # ~21s median judgment per function
    overlap_adjudicate_hr = round((total_cands * 0.25 * 0.35 + total_q * 1.5) / 60.0, 1)
    e8_audit_hr = round(((e8_bundles + e8_overlap_bundles) * 3.0) / 60.0, 1)
    p2_edge_hr = round((p2_edges * 2.0) / 60.0, 1)
    usability_hr = round((usability_sessions * 25.0) / 60.0, 1)
    total_hr = round(
        qa_author_hr + pool_label_hr + overlap_adjudicate_hr + e8_audit_hr + p2_edge_hr, 1
    )
    return {
        "counts": {
            "total_queries": total_q,
            "est_pool_pairs": total_cands,
            "e8_bundles_plus_overlap": e8_bundles + e8_overlap_bundles,
            "phase2_edge_annotations": p2_edges,
            "usability_pilot_sessions_optional": usability_sessions,
        },
        "estimated_person_hours": {
            "question_authoring": qa_author_hr,
            "candidate_pooling_judgments": pool_label_hr,
            "overlap_and_adjudication": overlap_adjudicate_hr,
            "e8_validity_audit": e8_audit_hr,
            "phase2_gold_edge_annotations": p2_edge_hr,
            "core_required_total": total_hr,
            "optional_usability_pilot": usability_hr,
        },
    }


def generate_closeout_report(
    out_path: Path = Path("results/phase4/dev/task0_phase5_closeout.json"),
) -> dict[str, Any]:
    """Generate comprehensive Phase 5 Task 0 close-out JSON cleanly."""
    payload = {
        "feature_schema_version": FEATURE_VERSION,
        "feature_schema_hash": feature_schema_hash(),
        "o16_l6_feature_name": FEATURE_NAMES[5],
        "golden_tests": _count_golden_tests(),
        "phase2_and_3_closeout": _summarize_phase2_closeout(),
        "mde_sensitivity_grid": _compute_mde_sweep(),
        "synthetic_plumbing_benchmark": _run_synthetic_plumbing_benchmark(),
        "team_effort_estimates": _estimate_team_hours(),
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload

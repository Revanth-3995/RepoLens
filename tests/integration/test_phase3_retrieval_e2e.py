"""End-to-end 3-repo synthetic retrieval + Task D evaluation harness integration test."""

from __future__ import annotations

import json
import math
from pathlib import Path

import yaml

from repolens.config import IndexConfig
from repolens.eval.retrieval import (
    benchmark_retrieval_efficiency,
    cluster_bootstrap_ci,
    evaluate_query_metrics,
    holm_adjust,
    ndcg_at_k,
    paired_wilcoxon,
    run_eval_retrieval,
)
from repolens.pipeline import index_codebase
from repolens.retrieve import FunctionGraphAdj, RetrievalIndex, run_system_query, write_trec_run
from repolens.store import SQLiteStore


def test_hand_verified_ndcg_and_stats() -> None:
    # Graded relevance (3, 0, 2) -> DCG=7/1 + 0 + 3/2 = 8.5, IDCG=7/1 + 3/log2(3) = 8.892789
    qrels = {"d1": 3, "d2": 0, "d3": 2}
    score = ndcg_at_k(["d1", "d2", "d3"], qrels, k=10)
    expected = 8.5 / (7.0 + 3.0 / math.log2(3))
    assert abs(score - expected) < 1e-6
    assert abs(score - 0.95583) < 1e-4

    # Cluster bootstrap determinism
    pts = [("r1", 0.9), ("r1", 0.8), ("r2", 0.5), ("r3", 0.7)]
    c1 = cluster_bootstrap_ci(pts, n_resamples=500, seed=20260101)
    c2 = cluster_bootstrap_ci(pts, n_resamples=500, seed=20260101)
    assert c1 == c2 and c1["ci_low"] <= c1["mean"] <= c1["ci_high"]

    # Holm adjustment monotonicity
    adj = holm_adjust([0.01, 0.04, 0.03])
    assert abs(adj[0] - 0.03) < 1e-9
    assert abs(adj[2] - 0.06) < 1e-9
    assert abs(adj[1] - 0.06) < 1e-9
    assert (
        0.0
        <= paired_wilcoxon([0.9, 0.8, 0.7, 0.6, 0.5, 0.8], [0.2, 0.1, 0.3, 0.2, 0.1, 0.2])
        < 0.05
    )


def test_three_repo_synthetic_e2e_retrieval_eval(tmp_path: Path) -> None:
    dbs = tmp_path / "dbs"
    repos = [
        ("python", "tests/fixtures/python"),
        ("java", "tests/fixtures/java"),
        ("go", "tests/fixtures/go"),
    ]

    q_items: list[dict[str, str]] = []
    qrel_lines: list[str] = []
    runs_by_sys: dict[str, list[object]] = {"B1": [], "B2": [], "B4": []}

    for rname, fdir in repos:
        res = index_codebase(
            IndexConfig(
                target_path=Path(fdir).resolve(), out_dir=dbs / rname, providers=("native",)
            )
        )
        with SQLiteStore(res.db_path) as store:
            g = store.load_graph(provider="native")
        idx, _ = RetrievalIndex.load_or_build(g, cache_dir=dbs / rname / "retrieval_cache")
        adj = FunctionGraphAdj.build(g, idx, edge_view="native")
        assert len(idx.docs) >= 1
        gold_doc = idx.docs[0]
        qid = f"syn_{rname}_1"
        qtext = f"{gold_doc.name} {gold_doc.repo_rel_path}"
        q_items.append(
            {
                "qid": qid,
                "repo": rname,
                "language": rname,
                "text": qtext,
                "category": "exact_symbol",
            }
        )
        qrel_lines.append(f"{qid} 0 {gold_doc.doc_id} 2")
        for sname in ("B1", "B2", "B4"):
            hits, _ = run_system_query(sname, idx, adj, qid, qtext, top_k=20)
            runs_by_sys[sname].extend(hits)  # type: ignore[arg-type]

    q_path = tmp_path / "questions.yaml"
    q_path.write_text(yaml.safe_dump({"questions": q_items}), encoding="utf-8")
    qrels_p = tmp_path / "qrels.txt"
    qrels_p.write_text("\n".join(qrel_lines) + "\n", encoding="utf-8")

    run_paths: dict[str, Path] = {}
    for sname, hits in runs_by_sys.items():
        rp = tmp_path / f"{sname}.trec"
        write_trec_run(hits, rp)  # type: ignore[arg-type]
        run_paths[sname] = rp

    ev_e2e = run_eval_retrieval(
        runs=run_paths,
        qrels_path=qrels_p,
        questions_path=q_path,
        splits_path=tmp_path / "missing_splits.json",
        setting="end_to_end",
        n_resamples=200,
    )
    assert ev_e2e["queries_evaluated"] == 3
    assert ev_e2e["systems"]["B2"]["metrics"]["ndcg_10"]["mean"] > 0.5

    ev_fp = run_eval_retrieval(
        runs=run_paths,
        qrels_path=qrels_p,
        questions_path=q_path,
        splits_path=tmp_path / "missing_splits.json",
        setting="fixed_pool",
        n_resamples=200,
    )
    assert ev_fp["setting"] == "fixed_pool"

    # Also test efficiency benchmark cleanly over the 3 synthetic DBs
    bench_json = tmp_path / "bench_repos.json"
    bench_json.write_text(
        json.dumps({"selected": [{"name": rname, "language": rname} for rname, _ in repos]}),
        encoding="utf-8",
    )
    eff = benchmark_retrieval_efficiency(
        bench_repos_path=bench_json,
        dbs_dir=dbs,
        repos_dir=tmp_path / "no_repos",
        splits_path=tmp_path / "missing_splits.json",
        n_queries=30,
        out_path=tmp_path / "eff.json",
    )
    assert eff["repos_measured"] == 3
    assert "B2" in eff["summary_latencies_ms"]
    assert evaluate_query_metrics(["d1"], {"d1": 2})["mrr_rel2"] == 1.0

"""Unit tests for Task B frozen 41-feature store, leakage checks, and edge-view sensitivity."""

from __future__ import annotations

import ast
import csv
import hashlib
from pathlib import Path

from repolens.config import IndexConfig
from repolens.features import (
    FEATURE_NAMES,
    NORM_FEATURE_NAMES,
    extract_query_candidate_features,
    write_feature_table,
)
from repolens.pipeline import index_codebase
from repolens.retrieve import FunctionGraphAdj, RetrievalIndex
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def test_feature_modules_never_import_labels_or_qa() -> None:
    """Static leakage check: retrieve/ and features/ never import qa/qrel/label modules."""
    forbidden = ("qrel", "label", "repolens.qa", "splits.json", "test_access")
    for mod_dir in (Path("src/repolens/features"), Path("src/repolens/retrieve")):
        for py in sorted(mod_dir.rglob("*.py")):
            if py.name == "cli.py" or py.name == "tune.py":
                continue
            src = py.read_text(encoding="utf-8")
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not any(f in alias.name.lower() for f in forbidden), (
                            f"{py}: {alias.name}"
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    assert not any(f in node.module.lower() for f in forbidden), (
                        f"{py}: {node.module}"
                    )


def test_41_features_extraction_invariance_and_edge_view_sensitivity(tmp_path: Path) -> None:
    assert len(FEATURE_NAMES) == 41
    assert len(NORM_FEATURE_NAMES) == 41

    repo = Path("tests/fixtures/python").resolve()
    out = tmp_path / "idx"
    res = index_codebase(
        IndexConfig(target_path=repo, out_dir=out, providers=("native", "naive_name"))
    )

    with SQLiteStore(res.db_path) as store:
        g_native = load_graph_for_edge_view(store, edge_view="native")
        g_shuf = load_graph_for_edge_view(store, edge_view="shuffled:20260101")

    idx, _ = RetrievalIndex.load_or_build(g_native, cache_dir=out / "retrieval_cache")
    adj_nat = FunctionGraphAdj.build(g_native, idx, edge_view="native")
    adj_shf = FunctionGraphAdj.build(g_shuf, idx, edge_view="shuffled:20260101")

    q_text = idx.docs[0].name
    rows_a = extract_query_candidate_features(
        g_native, idx, adj_nat, query_id="q1", query_text=q_text
    )
    rows_b = extract_query_candidate_features(
        g_native, idx, adj_nat, query_id="q1", query_text=q_text
    )
    assert rows_a == rows_b
    assert len(rows_a) > 0
    for r in rows_a:
        for fn in FEATURE_NAMES + NORM_FEATURE_NAMES:
            assert fn in r
        for nf in NORM_FEATURE_NAMES:
            assert 0.0 <= float(r[nf]) <= 1.0

    # Shuffled edge view must preserve lexical features & degree counts while preserving determinism
    rows_shf = extract_query_candidate_features(
        g_shuf, idx, adj_shf, query_id="q1", query_text=q_text
    )
    nat_by_doc = {r["doc_id"]: r for r in rows_a}
    shf_by_doc = {r["doc_id"]: r for r in rows_shf}
    for did, rn in nat_by_doc.items():
        if did in shf_by_doc:
            rs = shf_by_doc[did]
            assert rn["b2_bm25f_score"] == rs["b2_bm25f_score"]
            assert rn["field_bm25_identifier"] == rs["field_bm25_identifier"]
            assert rn["graph_in_degree_calls"] == rs["graph_in_degree_calls"]
            assert rn["graph_out_degree_calls"] == rs["graph_out_degree_calls"]

    # CSV write + byte hash determinism check
    csv_a = tmp_path / "f_a.csv"
    csv_b = tmp_path / "f_b.csv"
    write_feature_table(rows_a, csv_a, snapshot_id=g_native.snapshot.id, edge_view="native")
    write_feature_table(rows_b, csv_b, snapshot_id=g_native.snapshot.id, edge_view="native")
    assert (
        hashlib.sha256(csv_a.read_bytes()).hexdigest()
        == hashlib.sha256(csv_b.read_bytes()).hexdigest()
    )
    with csv_a.open("r", encoding="utf-8") as fh:
        cols = next(csv.reader(fh))
    assert len(cols) == 7 + 41 + 41

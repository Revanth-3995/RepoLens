"""Unit tests for SQLiteStore persistence, constraints, and exports."""

import json
import sqlite3
from pathlib import Path

import pytest

from repolens.graph import (
    DiagnosticRecord,
    EdgeKind,
    EdgeRecord,
    EdgeStatus,
    FileRecord,
    GraphIR,
    NodeKind,
    NodeRecord,
    ParseStatus,
    SnapshotRecord,
    SourceLocation,
    Tier,
    Visibility,
    compute_graph_hash,
    make_diagnostic_id,
    make_edge_id,
    make_file_id,
    make_node_id,
    make_snapshot_id,
)
from repolens.store import SQLiteStore, get_snapshot_stats, search_symbols


def _build_sample_graph(root_path: Path) -> GraphIR:
    file_id = make_file_id("app.py")
    file_rec = FileRecord(
        id=file_id,
        repo_rel_path="app.py",
        language="python",
        tier=Tier.TIER_1,
        size_bytes=42,
        content_hash="a" * 64,
        encoding="utf-8",
        loc_total=3,
        loc_code=2,
        loc_comment=0,
        loc_blank=1,
        parse_status=ParseStatus.PARSED,
        is_test=False,
    )
    mod_node = NodeRecord(
        id=make_node_id("app.py", NodeKind.MODULE, "app"),
        kind=NodeKind.MODULE,
        name="app",
        qualified_name="app",
        language="python",
        file_id=file_id,
        start_line=1,
        start_col=0,
        end_line=3,
        end_col=0,
        start_byte=0,
        end_byte=42,
        signature=None,
        docstring=None,
        visibility=Visibility.PUBLIC,
        is_test=False,
        content_hash="a" * 64,
        tier=Tier.TIER_1,
        extractor_name="python",
        extractor_version="0.1.0",
    )
    fn_node = NodeRecord(
        id=make_node_id("app.py", NodeKind.FUNCTION, "app.run"),
        kind=NodeKind.FUNCTION,
        raw_kind="function",
        name="run",
        qualified_name="app.run",
        language="python",
        file_id=file_id,
        start_line=1,
        start_col=0,
        end_line=2,
        end_col=12,
        start_byte=0,
        end_byte=25,
        signature="def run() -> None",
        docstring="Run app.",
        visibility=Visibility.PUBLIC,
        is_test=False,
        content_hash=None,
        tier=Tier.TIER_1,
        extractor_name="python",
        extractor_version="0.1.0",
    )
    contains_edge = EdgeRecord(
        id=make_edge_id(mod_node.id, EdgeKind.CONTAINS, file_id, 1, 0, "app.run"),
        src=mod_node.id,
        dst=fn_node.id,
        kind=EdgeKind.CONTAINS,
        status=EdgeStatus.RESOLVED,
        provenance="python@0.1.0",
        call_site=SourceLocation(file_id, 1, 0, 2, 12, 0, 25),
        target_name="app.run",
    )
    call_edge = EdgeRecord(
        id=make_edge_id(fn_node.id, EdgeKind.CALLS, file_id, 2, 4, "print"),
        src=fn_node.id,
        dst=None,
        kind=EdgeKind.CALLS,
        status=EdgeStatus.UNRESOLVED,
        provenance="python@0.1.0",
        call_site=SourceLocation(file_id, 2, 4, 2, 11, 16, 23),
        target_name="print",
    )
    nodes = [mod_node, fn_node]
    edges = [contains_edge, call_edge]
    graph_hash = compute_graph_hash(nodes, edges)
    snap = SnapshotRecord(
        id=make_snapshot_id("directory", "demo", None, graph_hash),
        input_kind="directory",
        root_name="demo",
        root_path=str(root_path),
        git_commit=None,
        file_count_seen=1,
        file_count_parsed=1,
        graph_hash=graph_hash,
        tool_version="0.1.0",
        created_at="2026-12-05T00:00:00+00:00",
    )
    diag = DiagnosticRecord(
        id=make_diagnostic_id("app.py", "ingest", "INFO_TEST", "ok"),
        file_path="app.py",
        stage="ingest",
        severity="info",
        reason_code="INFO_TEST",
        message="ok",
    )
    return GraphIR(snapshot=snap, files=[file_rec], nodes=nodes, edges=edges, diagnostics=[diag])


def test_store_roundtrip_wal_and_exports(tmp_path: Path) -> None:
    db_path = tmp_path / "repolens.db"
    graph = _build_sample_graph(tmp_path)

    with SQLiteStore(db_path) as store:
        mode = store.connection.execute("PRAGMA journal_mode;").fetchone()[0]
        assert str(mode).lower() == "wal"
        store.save_graph(graph)
        loaded = store.load_graph()
        assert loaded.snapshot.graph_hash == graph.snapshot.graph_hash
        assert len(loaded.nodes) == 2
        assert len(loaded.edges) == 2

        stats = get_snapshot_stats(store)
        assert stats["snapshot"]["coverage"] == 1.0
        syms = search_symbols(store, "run")
        assert len(syms) == 1
        assert syms[0]["qualified_name"] == "app.run"

        exported_json = json.loads(store.export_json())
        assert exported_json["snapshot"]["graph_hash"] == graph.snapshot.graph_hash
        graphml = store.export_graphml()
        assert "<graphml" in graphml
        assert "app.run" in graphml


def test_resolved_edge_requires_non_null_dst(tmp_path: Path) -> None:
    db_path = tmp_path / "repolens.db"
    graph = _build_sample_graph(tmp_path)
    bad_edge = EdgeRecord(
        id="bad_edge",
        src=graph.nodes[0].id,
        dst=None,
        kind=EdgeKind.CALLS,
        status=EdgeStatus.RESOLVED,
        provenance="test@0.1.0",
        call_site=None,
        target_name="broken",
    )
    graph.edges.append(bad_edge)
    with SQLiteStore(db_path) as store, pytest.raises(sqlite3.IntegrityError):
        store.save_graph(graph)

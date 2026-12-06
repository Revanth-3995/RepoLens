"""Unit tests for Schema Migration v3, graph shuffle, and edge views."""

from __future__ import annotations

import sqlite3
from collections import Counter
from pathlib import Path

from repolens.config import IndexConfig
from repolens.graph.enums import EdgeKind
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore
from repolens.store.migrations import CURRENT_SCHEMA_VERSION, ensure_migrated
from repolens.store.schema import SCHEMA_V1_DDL
from repolens.store.views import (
    load_graph_for_edge_view,
    shuffle_edges_in_memory,
    shuffle_snapshot_edges,
)


def test_schema_v1_migrates_cleanly_to_v3(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy_v1.db"
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_V1_DDL)
    conn.execute(
        "INSERT INTO schema_migrations (version, name, applied_at) "
        "VALUES (1, 'v1_initial', '2026-01-01')"
    )
    conn.commit()
    ver = ensure_migrated(conn)
    assert ver == CURRENT_SCHEMA_VERSION == 3
    tables = {
        str(r[0])
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    assert {"retrieval_caches", "edge_views", "feature_runs"}.issubset(tables)
    conn.close()


def test_graph_shuffle_preserves_degrees_and_avoids_self_loops(tmp_path: Path) -> None:
    repo = Path("tests/fixtures/python").resolve()
    out = tmp_path / "out"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out, providers=("native",)))
    orig_hash = res.graph.snapshot.graph_hash

    s1 = shuffle_snapshot_edges(res.db_path, seed=20260101, out_view="shuf_a")
    s2 = shuffle_snapshot_edges(res.db_path, seed=20260101, out_view="shuf_b")
    assert s1["total_edges"] == s2["total_edges"]

    with SQLiteStore(res.db_path) as store:
        orig_g = store.load_graph(provider="native")
        view_a = load_graph_for_edge_view(store, edge_view="view:shuf_a")
        view_b = load_graph_for_edge_view(store, edge_view="shuffled:20260101")
        # Original edges table remains strictly unmutated
        assert orig_g.snapshot.graph_hash == orig_hash

        # Degree sequence per (node, edge_kind) is identical!
        orig_out = Counter(
            (e.kind, e.src)
            for e in orig_g.edges
            if e.kind != EdgeKind.CONTAINS and e.dst is not None
        )
        orig_in = Counter(
            (e.kind, e.dst)
            for e in orig_g.edges
            if e.kind != EdgeKind.CONTAINS and e.dst is not None
        )
        shuf_out = Counter(
            (e.kind, e.src)
            for e in view_b.edges
            if e.kind != EdgeKind.CONTAINS and e.dst is not None
        )
        shuf_in = Counter(
            (e.kind, e.dst)
            for e in view_b.edges
            if e.kind != EdgeKind.CONTAINS and e.dst is not None
        )
        assert orig_out == shuf_out
        assert orig_in == shuf_in

        # Same view determinism
        assert [(e.id, e.dst) for e in view_a.edges] == [(e.id, e.dst) for e in view_b.edges]

        # Rewired edges never introduce new self-loops
        orig_loops = {e.id for e in orig_g.edges if e.src == e.dst}
        new_loops = {e.id for e in view_b.edges if e.src == e.dst}
        assert new_loops.issubset(orig_loops)

        # In-memory shuffle matches view too and genuinely rewires edges (non-vacuous check)
        mem = shuffle_edges_in_memory(orig_g.edges, seed=20260101)
        assert [(e.id, e.dst) for e in mem] == [(e.id, e.dst) for e in view_a.edges]
        rewired_count = sum(
            1
            for a, b in zip(
                sorted(orig_g.edges, key=lambda x: x.id),
                sorted(view_b.edges, key=lambda x: x.id),
                strict=True,
            )
            if a.dst != b.dst
        )
        assert rewired_count > 0, "Expected degree-preserving shuffle to rewire at least one edge"

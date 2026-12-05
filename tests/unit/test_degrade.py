"""Unit tests for deterministic graph degradation utility (Task C5)."""

from pathlib import Path

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore
from repolens.store.degrade import degrade_snapshot_edges

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


def test_degrade_is_deterministic_and_non_mutating(tmp_path: Path) -> None:
    res = index_codebase(
        IndexConfig(target_path=FIXTURES_DIR / "resolve" / "python", out_dir=tmp_path / "idx")
    )
    orig_count = len(res.graph.edges)

    r1 = degrade_snapshot_edges(res.db_path, drop=0.25, seed=7, mode="random", out_view="deg_a")
    r2 = degrade_snapshot_edges(res.db_path, drop=0.25, seed=7, mode="random", out_view="deg_b")
    assert r1["surviving_edges"] == r2["surviving_edges"]
    assert int(str(r1["surviving_edges"])) < orig_count

    with SQLiteStore(res.db_path) as store:
        a_ids = [
            r[0] for r in store.connection.execute("SELECT id FROM deg_a ORDER BY id").fetchall()
        ]
        b_ids = [
            r[0] for r in store.connection.execute("SELECT id FROM deg_b ORDER BY id").fetchall()
        ]
        assert a_ids == b_ids
        # Snapshot edges table untouched
        full_count = store.connection.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        assert full_count == orig_count

    # Check by_kind and by_status modes execute cleanly
    degrade_snapshot_edges(res.db_path, drop=0.2, seed=9, mode="by_kind", out_view="deg_kind")
    degrade_snapshot_edges(res.db_path, drop=0.2, seed=9, mode="by_status", out_view="deg_stat")

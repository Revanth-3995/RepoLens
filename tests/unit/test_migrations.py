"""Unit tests for SQLite v1 -> v2 schema migration."""

import sqlite3
from pathlib import Path

from repolens.store import SQLiteStore
from repolens.store.schema import SCHEMA_V1_DDL


def test_v1_database_upgrades_cleanly_to_v2(tmp_path: Path) -> None:
    db_path = tmp_path / "legacy_v1.db"
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_V1_DDL)
    conn.execute(
        "INSERT INTO schema_migrations (version, name, applied_at) "
        "VALUES (1, 'v1_initial', '2026-01-01')"
    )
    conn.execute(
        """
        INSERT INTO snapshots (
            id, input_kind, root_name, root_path, git_commit,
            file_count_seen, file_count_parsed, graph_hash, tool_version, created_at
        ) VALUES (
            'snap1', 'directory', 'proj', '/tmp/proj', NULL, 1, 1, 'h1', '0.1.0', '2026-01-01'
        )
        """
    )
    conn.execute(
        """
        INSERT INTO files (
            id, snapshot_id, repo_rel_path, language, tier, size_bytes,
            content_hash, encoding, loc_total, loc_code, loc_comment, loc_blank,
            parse_status, is_test
        ) VALUES ('f1', 'snap1', 'a.py', 'python', 1, 10, 'c1', 'utf-8', 1, 1, 0, 0, 'parsed', 0)
        """
    )
    conn.execute(
        """
        INSERT INTO nodes (
            id, snapshot_id, kind, name, qualified_name, language, file_id,
            tier, extractor_name, extractor_version
        ) VALUES ('n1', 'snap1', 'module', 'a', 'a', 'python', 'f1', 1, 'python', '0.1.0')
        """
    )
    conn.execute(
        """
        INSERT INTO edges (
            id, snapshot_id, src, dst, kind, status, provenance, target_name
        ) VALUES ('e1', 'snap1', 'n1', NULL, 'calls', 'unresolved', 'python@0.1.0', 'print')
        """
    )
    conn.commit()
    conn.close()

    with SQLiteStore(db_path) as store:
        from repolens.store.migrations import CURRENT_SCHEMA_VERSION

        ver = store.connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0]
        assert ver == CURRENT_SCHEMA_VERSION >= 2
        tables = {
            r[0]
            for r in store.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {"edge_resolutions", "function_metrics"} <= tables

        edge_cols = {r[1] for r in store.connection.execute("PRAGMA table_info(edges)").fetchall()}
        assert {"method", "reason", "candidate_count", "provider"} <= edge_cols

        # Original v1 snapshot remains completely readable and unmodified
        loaded = store.load_graph("snap1")
        assert loaded.snapshot.id == "snap1"
        assert len(loaded.nodes) == 1
        assert len(loaded.edges) == 1
        assert loaded.edges[0].target_name == "print"

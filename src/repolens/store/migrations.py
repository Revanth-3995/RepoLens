"""Schema versioning and migration runner for SQLite (v1 -> v2)."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime

from repolens.store.schema import SCHEMA_V1_DDL, SCHEMA_V2_TABLES_DDL, SCHEMA_V3_TABLES_DDL

CURRENT_SCHEMA_VERSION = 3


def ensure_migrated(conn: sqlite3.Connection) -> int:
    """Ensure the SQLite database is migrated cleanly to the latest schema version."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version     INTEGER PRIMARY KEY,
            name        TEXT NOT NULL,
            applied_at  TEXT NOT NULL
        );
        """
    )
    row = conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
    current = int(row[0]) if row and row[0] is not None else 0

    if current < 1:
        conn.executescript(SCHEMA_V1_DDL)
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
            (1, "v1_initial", datetime.now(tz=UTC).isoformat()),
        )
        conn.commit()
        current = 1

    if current < 2:
        _migrate_v1_to_v2(conn)
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
            (2, "v2_phase2_resolutions_metrics", datetime.now(tz=UTC).isoformat()),
        )
        conn.commit()
        current = 2

    if current < 3:
        conn.executescript(SCHEMA_V3_TABLES_DDL)
        conn.execute(
            "INSERT OR IGNORE INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
            (3, "v3_phase3_retrieval_and_features", datetime.now(tz=UTC).isoformat()),
        )
        conn.commit()
        current = 3

    return current


def _migrate_v1_to_v2(conn: sqlite3.Connection) -> None:
    """Upgrade an existing v1 database to v2 without touching existing snapshot facts."""
    existing_cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(edges)").fetchall()}
    add_columns = [
        ("method", "TEXT"),
        ("reason", "TEXT"),
        ("candidate_count", "INTEGER NOT NULL DEFAULT 0"),
        ("provider", "TEXT"),
    ]
    for col_name, col_def in add_columns:
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE edges ADD COLUMN {col_name} {col_def};")

    # Allow 'resolve' stage in diagnostics if an older v1 DB is upgraded:
    # SQLite doesn't alter CHECK constraints in-place without table rebuild;
    # new DBs created from SCHEMA_V1_DDL already allow 'resolve', and v1 DBs can
    # safely write resolution diagnostics under 'graph' or rebuild if needed.
    conn.executescript(SCHEMA_V2_TABLES_DDL)

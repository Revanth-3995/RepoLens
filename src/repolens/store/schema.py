"""SQLite schema DDL (v1 + v2) and connection pragmas for RepoLens."""

from __future__ import annotations

import sqlite3

PRAGMAS_SQL: tuple[str, ...] = (
    "PRAGMA journal_mode = WAL;",
    "PRAGMA synchronous = NORMAL;",
    "PRAGMA foreign_keys = ON;",
    "PRAGMA temp_store = MEMORY;",
    "PRAGMA cache_size = -64000;",
)

SCHEMA_V1_DDL: str = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version     INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    applied_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS snapshots (
    id                  TEXT PRIMARY KEY,
    input_kind          TEXT NOT NULL CHECK (
                            input_kind IN ('git_repo', 'directory', 'single_file')
                        ),
    root_name           TEXT NOT NULL,
    root_path           TEXT NOT NULL,
    git_commit          TEXT,
    file_count_seen     INTEGER NOT NULL DEFAULT 0,
    file_count_parsed   INTEGER NOT NULL DEFAULT 0,
    graph_hash          TEXT NOT NULL,
    tool_version        TEXT NOT NULL,
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS files (
    id              TEXT NOT NULL,
    snapshot_id     TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    repo_rel_path   TEXT NOT NULL,
    language        TEXT NOT NULL,
    tier            INTEGER NOT NULL CHECK (tier IN (0, 1, 2)),
    size_bytes      INTEGER NOT NULL,
    content_hash    TEXT NOT NULL,
    encoding        TEXT NOT NULL,
    loc_total       INTEGER NOT NULL DEFAULT 0,
    loc_code        INTEGER NOT NULL DEFAULT 0,
    loc_comment     INTEGER NOT NULL DEFAULT 0,
    loc_blank       INTEGER NOT NULL DEFAULT 0,
    parse_status    TEXT NOT NULL CHECK (parse_status IN ('parsed', 'partial', 'skipped', 'error')),
    is_test         INTEGER NOT NULL DEFAULT 0 CHECK (is_test IN (0, 1)),
    PRIMARY KEY (snapshot_id, id),
    UNIQUE (snapshot_id, repo_rel_path)
);

CREATE TABLE IF NOT EXISTS nodes (
    id                  TEXT NOT NULL,
    snapshot_id         TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    kind                TEXT NOT NULL CHECK (
                            kind IN (
                                'repository', 'directory', 'file', 'module',
                                'class', 'function', 'external'
                            )
                        ),
    raw_kind            TEXT,
    name                TEXT NOT NULL,
    qualified_name      TEXT NOT NULL,
    language            TEXT NOT NULL,
    file_id             TEXT,
    start_line          INTEGER,
    start_col           INTEGER,
    end_line            INTEGER,
    end_col             INTEGER,
    start_byte          INTEGER,
    end_byte            INTEGER,
    signature           TEXT,
    docstring           TEXT,
    visibility          TEXT NOT NULL DEFAULT 'unknown' CHECK (
                            visibility IN (
                                'public', 'private', 'protected',
                                'internal', 'package', 'unknown'
                            )
                        ),
    is_test             INTEGER NOT NULL DEFAULT 0 CHECK (is_test IN (0, 1)),
    content_hash        TEXT,
    tier                INTEGER NOT NULL CHECK (tier IN (0, 1, 2)),
    extractor_name      TEXT NOT NULL,
    extractor_version   TEXT NOT NULL,
    ordinal             INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (snapshot_id, id),
    FOREIGN KEY (snapshot_id, file_id) REFERENCES files(snapshot_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS edges (
    id                      TEXT NOT NULL,
    snapshot_id             TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    src                     TEXT NOT NULL,
    dst                     TEXT,
    kind                    TEXT NOT NULL CHECK (
                                kind IN (
                                    'contains', 'imports', 'calls', 'inherits',
                                    'implements', 'references', 'tests'
                                )
                            ),
    status                  TEXT NOT NULL CHECK (
                                status IN ('resolved', 'ambiguous', 'unresolved', 'dynamic')
                            ),
    provenance              TEXT NOT NULL,
    call_site_file_id       TEXT,
    call_site_start_line    INTEGER,
    call_site_start_col     INTEGER,
    call_site_end_line      INTEGER,
    call_site_end_col       INTEGER,
    call_site_start_byte    INTEGER,
    call_site_end_byte      INTEGER,
    target_name             TEXT,
    candidates_json         TEXT,
    ordinal                 INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (snapshot_id, id),
    FOREIGN KEY (snapshot_id, src)
        REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE,
    FOREIGN KEY (snapshot_id, dst)
        REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE,
    FOREIGN KEY (snapshot_id, call_site_file_id)
        REFERENCES files(snapshot_id, id) ON DELETE CASCADE,
    CHECK (
        (status = 'resolved' AND dst IS NOT NULL)
        OR (status IN ('ambiguous', 'unresolved', 'dynamic'))
    )
);

CREATE TABLE IF NOT EXISTS diagnostics (
    id          TEXT NOT NULL,
    snapshot_id TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    file_path   TEXT NOT NULL,
    stage       TEXT NOT NULL CHECK (stage IN ('ingest', 'parse', 'graph', 'store', 'resolve')),
    severity    TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'error')),
    reason_code TEXT NOT NULL,
    message     TEXT NOT NULL,
    PRIMARY KEY (snapshot_id, id)
);

CREATE TABLE IF NOT EXISTS run_reports (
    run_id              TEXT PRIMARY KEY,
    snapshot_id         TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    started_at          TEXT NOT NULL,
    total_wall_ms       REAL NOT NULL,
    stage_timings_json  TEXT NOT NULL,
    peak_rss_bytes      INTEGER NOT NULL,
    files_seen          INTEGER NOT NULL,
    files_parsed        INTEGER NOT NULL,
    files_partial       INTEGER NOT NULL,
    files_skipped       INTEGER NOT NULL,
    files_errored       INTEGER NOT NULL,
    coverage_ratio      REAL NOT NULL,
    loc_total           INTEGER NOT NULL,
    loc_code            INTEGER NOT NULL,
    loc_comment         INTEGER NOT NULL,
    loc_blank           INTEGER NOT NULL,
    files_per_sec       REAL NOT NULL,
    kloc_per_sec        REAL NOT NULL,
    db_size_bytes       INTEGER NOT NULL,
    environment_json    TEXT NOT NULL,
    random_seed         INTEGER NOT NULL,
    graph_hash          TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_files_lang_status
    ON files(snapshot_id, language, parse_status);

CREATE INDEX IF NOT EXISTS idx_nodes_kind
    ON nodes(snapshot_id, kind);

CREATE INDEX IF NOT EXISTS idx_nodes_name
    ON nodes(snapshot_id, name);

CREATE INDEX IF NOT EXISTS idx_nodes_qname
    ON nodes(snapshot_id, qualified_name);

CREATE INDEX IF NOT EXISTS idx_nodes_file
    ON nodes(snapshot_id, file_id);

CREATE INDEX IF NOT EXISTS idx_edges_src
    ON edges(snapshot_id, src, kind);

CREATE INDEX IF NOT EXISTS idx_edges_dst
    ON edges(snapshot_id, dst, kind);

CREATE INDEX IF NOT EXISTS idx_edges_kind_status
    ON edges(snapshot_id, kind, status);

CREATE INDEX IF NOT EXISTS idx_diagnostics_reason
    ON diagnostics(snapshot_id, reason_code);
"""

SCHEMA_V2_TABLES_DDL: str = """
CREATE TABLE IF NOT EXISTS edge_resolutions (
    snapshot_id     TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    edge_id         TEXT NOT NULL,
    provider        TEXT NOT NULL,
    dst             TEXT,
    status          TEXT NOT NULL CHECK (
                        status IN ('resolved', 'ambiguous', 'unresolved', 'dynamic')
                    ),
    method          TEXT NOT NULL,
    reason          TEXT,
    candidate_count INTEGER NOT NULL DEFAULT 0,
    candidates_json TEXT,
    rank_json       TEXT,
    confidence      TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    PRIMARY KEY (snapshot_id, edge_id, provider),
    FOREIGN KEY (snapshot_id, edge_id)
        REFERENCES edges(snapshot_id, id) ON DELETE CASCADE,
    FOREIGN KEY (snapshot_id, dst)
        REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS function_metrics (
    snapshot_id             TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    node_id                 TEXT NOT NULL,
    cyclomatic              INTEGER NOT NULL,
    max_nesting             INTEGER NOT NULL,
    branch_count            INTEGER NOT NULL,
    return_count            INTEGER NOT NULL,
    param_count             INTEGER NOT NULL,
    loc_code                INTEGER NOT NULL,
    loc_comment             INTEGER NOT NULL,
    call_count              INTEGER NOT NULL,
    decision_points_json    TEXT NOT NULL,
    PRIMARY KEY (snapshot_id, node_id),
    FOREIGN KEY (snapshot_id, node_id)
        REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_edge_resolutions_provider
    ON edge_resolutions(snapshot_id, provider, status);

CREATE INDEX IF NOT EXISTS idx_edge_resolutions_method
    ON edge_resolutions(snapshot_id, provider, method, confidence);

CREATE INDEX IF NOT EXISTS idx_function_metrics_cyc
    ON function_metrics(snapshot_id, cyclomatic DESC);
"""

SCHEMA_V3_TABLES_DDL: str = """
CREATE TABLE IF NOT EXISTS retrieval_caches (
    snapshot_id      TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    cache_kind       TEXT NOT NULL,
    tokenizer_hash   TEXT NOT NULL,
    model_id         TEXT NOT NULL DEFAULT '',
    cache_path       TEXT NOT NULL,
    doc_count        INTEGER NOT NULL,
    created_at       TEXT NOT NULL,
    PRIMARY KEY (snapshot_id, cache_kind, tokenizer_hash, model_id)
);

CREATE TABLE IF NOT EXISTS edge_views (
    snapshot_id      TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    view_name        TEXT NOT NULL,
    view_kind        TEXT NOT NULL CHECK (view_kind IN ('degraded', 'shuffled')),
    params_json      TEXT NOT NULL,
    edge_count       INTEGER NOT NULL,
    created_at       TEXT NOT NULL,
    PRIMARY KEY (snapshot_id, view_name)
);

CREATE TABLE IF NOT EXISTS feature_runs (
    run_id           TEXT PRIMARY KEY,
    snapshot_id      TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    edge_view        TEXT NOT NULL,
    feature_version  TEXT NOT NULL,
    query_count      INTEGER NOT NULL,
    row_count        INTEGER NOT NULL,
    output_path      TEXT NOT NULL,
    manifest_hash    TEXT NOT NULL,
    created_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_edge_views_snapshot
    ON edge_views(snapshot_id, view_kind);

CREATE INDEX IF NOT EXISTS idx_feature_runs_snapshot
    ON feature_runs(snapshot_id, edge_view);
"""


def apply_pragmas(conn: sqlite3.Connection) -> None:
    """Apply standard WAL and foreign key pragmas on an open SQLite connection."""
    for pragma in PRAGMAS_SQL:
        conn.execute(pragma)

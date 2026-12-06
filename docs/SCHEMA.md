# RepoLens SQLite Schema

## 1. SQLite Configuration Pragmas

Every database connection executes:

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA temp_store = MEMORY;
PRAGMA cache_size = -64000;
```

- **WAL mode** allows concurrent readers (e.g., `repolens stats` / `export` / `symbols`) without blocking.
- **Foreign keys** enforce referential integrity between snapshots, files, nodes, edges, and diagnostics.

---

## 2. Coordinate & Identity Semantics

- **Lines**: 1-based line numbers (`start_line`, `end_line`).
- **Columns**: 0-based **BYTE offsets within the line** (`start_col`, `end_col`), matching `tree-sitter` native `Point.column`.
- **Byte ranges**: 0-based **file-level BYTE offsets** (`start_byte`, `end_byte`) into the raw file bytes (`node.start_byte`, `node.end_byte`) for exact slice re-reading in `SourceReader`.
- **Snapshot ID**: `sha256_32("snapshot", input_kind, root_name, git_commit or "", graph_hash)` (excludes `root_path` and `created_at`).
- **Node ID**: `sha256_32("node", repo_rel_path, kind, qualified_name, ordinal)` where `ordinal` is assigned in source-position order.
- **Edge ID**: `sha256_32("edge", src, kind, call_site_file_id or "", call_site_start_line or -1, call_site_start_col or -1, target_name or "", ordinal)`. `dst`, `status`, and `provenance` are attributes, **not** part of the identity, so Phase 2 can refine an edge without changing its ID.

---

## 3. Schema Version & Migrations

```sql
CREATE TABLE IF NOT EXISTS schema_migrations (
    version     INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    applied_at  TEXT NOT NULL
);
```

Migration `v1_initial` creates all Phase 1 tables and indexes inside a single transaction.

---

## 4. Core Tables DDL

### `snapshots`
Immutable record of one `repolens index` execution. `root_path` stores the absolute filesystem path for `SourceReader` (excluded from `graph_hash` and `snapshot.id`).

```sql
CREATE TABLE IF NOT EXISTS snapshots (
    id                  TEXT PRIMARY KEY,
    input_kind          TEXT NOT NULL CHECK (input_kind IN ('git_repo', 'directory', 'single_file')),
    root_name           TEXT NOT NULL,
    root_path           TEXT NOT NULL,
    git_commit          TEXT,
    file_count_seen     INTEGER NOT NULL DEFAULT 0,
    file_count_parsed   INTEGER NOT NULL DEFAULT 0,
    graph_hash          TEXT NOT NULL,
    tool_version        TEXT NOT NULL,
    created_at          TEXT NOT NULL
);
```

### `files`
Every file discovered during ingestion (parsed, partial, skipped, or errored).

```sql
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
```

### `nodes`
Typed graph nodes (`repository`, `directory`, `file`, `module`, `class`, `function`, `external`).

```sql
CREATE TABLE IF NOT EXISTS nodes (
    id                  TEXT NOT NULL,
    snapshot_id         TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    kind                TEXT NOT NULL CHECK (
                            kind IN ('repository', 'directory', 'file', 'module', 'class', 'function', 'external')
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
                            visibility IN ('public', 'private', 'protected', 'internal', 'package', 'unknown')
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
```

### `edges`
Typed directed relationships (`contains`, `imports`, `calls`, `inherits`, `implements`, `references`, `tests`).

```sql
CREATE TABLE IF NOT EXISTS edges (
    id                      TEXT NOT NULL,
    snapshot_id             TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    src                     TEXT NOT NULL,
    dst                     TEXT,
    kind                    TEXT NOT NULL CHECK (
                                kind IN ('contains', 'imports', 'calls', 'inherits', 'implements', 'references', 'tests')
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
    FOREIGN KEY (snapshot_id, src) REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE,
    FOREIGN KEY (snapshot_id, dst) REFERENCES nodes(snapshot_id, id) ON DELETE CASCADE,
    FOREIGN KEY (snapshot_id, call_site_file_id) REFERENCES files(snapshot_id, id) ON DELETE CASCADE,
    CHECK (
        (status = 'resolved' AND dst IS NOT NULL)
        OR (status IN ('ambiguous', 'unresolved', 'dynamic'))
    )
);
```

> [!NOTE]
> **Endpoint Invariant**:
> - `src` is NEVER null and MUST always reference an existing row in `nodes` (module-level calls and imports use the file's `module` node as `src`).
> - When `dst` is non-null, it MUST reference an existing row in `nodes` (for external imports, `dst` points to a node with `kind = 'external'` while `status = 'unresolved'`).
> - When `dst` is `NULL`, `status` MUST be one of `'unresolved'`, `'ambiguous'`, or `'dynamic'`.

### `diagnostics`
Every skipped file, fallback decode, partial syntax parse, or ingestion error.

```sql
CREATE TABLE IF NOT EXISTS diagnostics (
    id          TEXT NOT NULL,
    snapshot_id TEXT NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    file_path   TEXT NOT NULL,
    stage       TEXT NOT NULL CHECK (stage IN ('ingest', 'parse', 'graph', 'store')),
    severity    TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'error')),
    reason_code TEXT NOT NULL,
    message     TEXT NOT NULL,
    PRIMARY KEY (snapshot_id, id)
);
```

### `run_reports`
Instrumentation metrics persisted alongside the snapshot for reproducible benchmarking.

```sql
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
```

---

## 5. Indexes

```sql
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
```

---

## 6. Phase 2 Schema Additions (Migration v2, Read-Only Degradation)

Migration `v2_phase2_resolution_and_metrics` runs automatically via `ensure_migrated(conn)` in [migrations.py](file:///c:/Users/REVANTH%20VISHNU%20REDDY/Desktop/Repolens/src/repolens/store/migrations.py), extending Schema v1 non-destructively (`PRAGMA user_version` / `schema_migrations` row `2`). Existing Phase 1 databases upgrade cleanly in place without altering existing rows.

### Columns Added to `edges` (v2)
To support fast single-query reads of the active primary provider (`native` by default) while conserving `edges.id`:
- `method TEXT`
- `reason TEXT`
- `candidate_count INTEGER NOT NULL DEFAULT 0`
- `provider TEXT`

### `edge_resolutions`
Stores per-provider predictions side-by-side (`PRIMARY KEY (snapshot_id, edge_id, provider)`), allowing apples-to-apples comparison of `native`, `naive_name`, and `pycg` on identical Edge IDs:

```sql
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
```

### `function_metrics`
Stores per-function static complexity and structural counts (`cyclomatic`, `max_nesting`, `branch_count`, `return_count`, `param_count`, `loc_code`, `loc_comment`, `call_count`, and per-rule breakdown `decision_points_json`):

```sql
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
```

### Auxiliary Indexes & Read-Only Degradation Views
- `idx_edge_resolutions_provider` on `(snapshot_id, provider, status)`
- `idx_edge_resolutions_method` on `(snapshot_id, provider, method, confidence)`
- `repolens degrade` creates a read-only SQLite `VIEW` (default `v_edges_degraded`) filtering `edges` via a deterministic surviving-ID helper table `degraded_<view>` without ever deleting or mutating rows in `edges` or `snapshots`.

---

## 7. Phase 3 Schema Additions (Migration v3)

Migration `v3_phase3_retrieval_and_features` upgrades any Schema v1 or v2 database automatically via `ensure_migrated(conn)` (`CURRENT_SCHEMA_VERSION = 3`) without mutating historical snapshots, files, nodes, edges, or `edge_resolutions`.

### `retrieval_caches`
Tracks built offline BM25F and dense embedding caches keyed cleanly by `(snapshot_id, cache_kind, tokenizer_hash, model_id)`.

### `edge_views`
Metadata registry for non-destructive read-only edge views (`degraded`, `shuffled`):
- `shuffled_<view>` helper table + SQLite `VIEW <view>` generated by `repolens graph shuffle --db ... --seed ...`, preserving exact per-node in/out-degree distributions per edge kind while destroying true edge semantics.

### `feature_runs`
Records frozen 41-feature extraction runs (`run_id`, `snapshot_id`, `edge_view`, `feature_version`, `query_count`, `row_count`, `output_path`, `manifest_hash`, `created_at`).

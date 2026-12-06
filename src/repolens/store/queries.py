"""Read-only analytical queries for CLI stats and symbol lookup."""

from __future__ import annotations

from typing import Any

from repolens.store.sqlite_store import SQLiteStore


def get_snapshot_stats(store: SQLiteStore, snapshot_id: str | None = None) -> dict[str, Any]:
    """Compute summary statistics (files, nodes, edges, coverage, diagnostics) for a snapshot."""
    snap = store.load_snapshot(snapshot_id)
    conn = store.connection

    files_by_lang = conn.execute(
        """
        SELECT language, tier, parse_status, COUNT(*) AS count,
               COALESCE(SUM(loc_code), 0) AS loc_code
        FROM files WHERE snapshot_id = ?
        GROUP BY language, tier, parse_status
        ORDER BY count DESC, language ASC
        """,
        (snap.id,),
    ).fetchall()

    nodes_by_kind = conn.execute(
        """
        SELECT kind, COUNT(*) AS count
        FROM nodes WHERE snapshot_id = ?
        GROUP BY kind
        ORDER BY count DESC, kind ASC
        """,
        (snap.id,),
    ).fetchall()

    edges_by_kind_status = conn.execute(
        """
        SELECT kind, status, COUNT(*) AS count
        FROM edges WHERE snapshot_id = ?
        GROUP BY kind, status
        ORDER BY count DESC, kind ASC, status ASC
        """,
        (snap.id,),
    ).fetchall()

    diags_by_reason = conn.execute(
        """
        SELECT reason_code, severity, COUNT(*) AS count
        FROM diagnostics WHERE snapshot_id = ?
        GROUP BY reason_code, severity
        ORDER BY count DESC, reason_code ASC
        """,
        (snap.id,),
    ).fetchall()

    coverage = snap.file_count_parsed / snap.file_count_seen if snap.file_count_seen > 0 else 0.0
    code_row = conn.execute(
        """
        SELECT
            COUNT(*) AS code_seen,
            SUM(CASE WHEN parse_status IN ('parsed', 'partial') THEN 1 ELSE 0 END) AS code_parsed,
            SUM(CASE WHEN parse_status = 'parsed' THEN 1 ELSE 0 END) AS code_clean_parsed
        FROM files f
        WHERE f.snapshot_id = ?
          AND f.tier >= 1
          AND NOT EXISTS (
              SELECT 1 FROM diagnostics d
              WHERE d.snapshot_id = f.snapshot_id
                AND d.file_path = f.repo_rel_path
                AND d.reason_code IN (
                    'IGNORED_GITIGNORE', 'IGNORED_GENERATED',
                    'IGNORED_LOCKFILE', 'IGNORED_BINARY_EXT', 'LANGUAGE_FILTERED'
                )
          )
        """,
        (snap.id,),
    ).fetchone()
    code_seen = int(code_row["code_seen"]) if code_row else 0
    code_parsed = int(code_row["code_parsed"] or 0) if code_row else 0
    code_clean_parsed = int(code_row["code_clean_parsed"] or 0) if code_row else 0
    coverage_code = round(code_parsed / code_seen, 4) if code_seen > 0 else 1.0
    clean_parse_rate = round(code_clean_parsed / code_seen, 4) if code_seen > 0 else 1.0

    return {
        "snapshot": {
            "id": snap.id,
            "input_kind": snap.input_kind,
            "root_name": snap.root_name,
            "git_commit": snap.git_commit,
            "graph_hash": snap.graph_hash,
            "file_count_seen": snap.file_count_seen,
            "file_count_parsed": snap.file_count_parsed,
            "coverage": round(coverage, 4),
            "coverage_all": round(coverage, 4),
            "coverage_code": coverage_code,
            "clean_parse_rate": clean_parse_rate,
            "code_files_clean_parsed": code_clean_parsed,
        },
        "files_by_language": [dict(r) for r in files_by_lang],
        "nodes_by_kind": [dict(r) for r in nodes_by_kind],
        "edges_by_kind_status": [dict(r) for r in edges_by_kind_status],
        "diagnostics_by_reason": [dict(r) for r in diags_by_reason],
    }


def search_symbols(
    store: SQLiteStore,
    query: str,
    limit: int = 50,
    snapshot_id: str | None = None,
) -> list[dict[str, Any]]:
    """Lookup symbols by name or qualified_name substring."""
    sid = store.resolve_snapshot_id(snapshot_id)
    pattern = f"%{query}%"
    rows = store.connection.execute(
        """
        SELECT n.id, n.kind, n.raw_kind, n.name, n.qualified_name, n.language,
               f.repo_rel_path, n.start_line, n.end_line, n.signature, n.visibility
        FROM nodes n
        LEFT JOIN files f ON n.snapshot_id = f.snapshot_id AND n.file_id = f.id
        WHERE n.snapshot_id = ?
          AND (n.name LIKE ? OR n.qualified_name LIKE ?)
          AND n.kind IN ('module', 'class', 'function', 'external')
        ORDER BY
            CASE WHEN n.name = ? THEN 0 WHEN n.name LIKE ? THEN 1 ELSE 2 END,
            n.qualified_name ASC,
            n.ordinal ASC
        LIMIT ?
        """,
        (sid, pattern, pattern, query, f"{query}%", limit),
    ).fetchall()
    return [dict(r) for r in rows]


def get_function_metrics_summary(
    store: SQLiteStore,
    *,
    top_n: int = 20,
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    """Return top-N complex functions and aggregate metrics summary for a snapshot."""
    sid = store.resolve_snapshot_id(snapshot_id)
    agg = store.connection.execute(
        """
        SELECT COUNT(*) AS function_count,
               COALESCE(AVG(cyclomatic), 0) AS avg_cyclomatic,
               COALESCE(MAX(cyclomatic), 0) AS max_cyclomatic,
               COALESCE(MAX(max_nesting), 0) AS max_nesting,
               COALESCE(SUM(loc_code), 0) AS total_func_loc_code
        FROM function_metrics
        WHERE snapshot_id = ?
        """,
        (sid,),
    ).fetchone()
    top_rows = store.connection.execute(
        """
        SELECT n.qualified_name, n.language, f.repo_rel_path, n.start_line,
               fm.cyclomatic, fm.max_nesting, fm.branch_count, fm.return_count,
               fm.param_count, fm.loc_code, fm.call_count
        FROM function_metrics fm
        JOIN nodes n ON fm.snapshot_id = n.snapshot_id AND fm.node_id = n.id
        LEFT JOIN files f ON n.snapshot_id = f.snapshot_id AND n.file_id = f.id
        WHERE fm.snapshot_id = ?
        ORDER BY fm.cyclomatic DESC, fm.loc_code DESC, n.qualified_name ASC
        LIMIT ?
        """,
        (sid, top_n),
    ).fetchall()
    return {
        "snapshot_id": sid,
        "summary": dict(agg) if agg is not None else {},
        "top_functions": [dict(r) for r in top_rows],
    }

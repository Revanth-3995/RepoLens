"""SQLite read/write store (v2), provider views, graph degradation, and exports."""

from __future__ import annotations

import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from repolens.graph.enums import (
    Confidence,
    EdgeKind,
    EdgeStatus,
    NodeKind,
    ParseStatus,
    Tier,
    Visibility,
)
from repolens.graph.ir import (
    DiagnosticRecord,
    EdgeRecord,
    EdgeResolutionRecord,
    FileRecord,
    FunctionMetricsRecord,
    GraphIR,
    NodeRecord,
    SnapshotRecord,
    SourceLocation,
)
from repolens.store.migrations import ensure_migrated
from repolens.store.schema import apply_pragmas


class SQLiteStore:
    """WAL-mode SQLite persistence layer for RepoLens v1/v2 graphs."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        self._conn.row_factory = sqlite3.Row
        apply_pragmas(self._conn)
        ensure_migrated(self._conn)

    def __enter__(self) -> SQLiteStore:
        return self

    def __exit__(self, exc_type: object, exc_val: object, exc_tb: object) -> None:
        self.close()

    @property
    def connection(self) -> sqlite3.Connection:
        """Expose underlying connection for read queries."""
        return self._conn

    def close(self) -> None:
        """Close the SQLite connection cleanly."""
        self._conn.close()

    def save_graph(self, graph: GraphIR) -> None:
        """Persist a complete GraphIR atomically inside a single transaction."""
        snap = graph.snapshot
        with self._conn:
            self._conn.execute("DELETE FROM snapshots WHERE id = ?", (snap.id,))
            self._conn.execute(
                """
                INSERT INTO snapshots (
                    id, input_kind, root_name, root_path, git_commit,
                    file_count_seen, file_count_parsed, graph_hash, tool_version, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    snap.id,
                    snap.input_kind,
                    snap.root_name,
                    snap.root_path,
                    snap.git_commit,
                    snap.file_count_seen,
                    snap.file_count_parsed,
                    snap.graph_hash,
                    snap.tool_version,
                    snap.created_at,
                ),
            )

            self._conn.executemany(
                """
                INSERT INTO files (
                    id, snapshot_id, repo_rel_path, language, tier, size_bytes,
                    content_hash, encoding, loc_total, loc_code, loc_comment,
                    loc_blank, parse_status, is_test
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        f.id,
                        snap.id,
                        f.repo_rel_path,
                        f.language,
                        int(f.tier),
                        f.size_bytes,
                        f.content_hash,
                        f.encoding,
                        f.loc_total,
                        f.loc_code,
                        f.loc_comment,
                        f.loc_blank,
                        f.parse_status.value,
                        1 if f.is_test else 0,
                    )
                    for f in sorted(graph.files, key=lambda x: x.repo_rel_path)
                ],
            )

            self._conn.executemany(
                """
                INSERT INTO nodes (
                    id, snapshot_id, kind, raw_kind, name, qualified_name, language,
                    file_id, start_line, start_col, end_line, end_col,
                    start_byte, end_byte, signature, docstring, visibility,
                    is_test, content_hash, tier, extractor_name, extractor_version, ordinal
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        n.id,
                        snap.id,
                        n.kind.value,
                        n.raw_kind,
                        n.name,
                        n.qualified_name,
                        n.language,
                        n.file_id,
                        n.start_line,
                        n.start_col,
                        n.end_line,
                        n.end_col,
                        n.start_byte,
                        n.end_byte,
                        n.signature,
                        n.docstring,
                        n.visibility.value,
                        1 if n.is_test else 0,
                        n.content_hash,
                        int(n.tier),
                        n.extractor_name,
                        n.extractor_version,
                        n.ordinal,
                    )
                    for n in sorted(graph.nodes, key=lambda x: x.id)
                ],
            )

            self._conn.executemany(
                """
                INSERT INTO edges (
                    id, snapshot_id, src, dst, kind, status, provenance,
                    call_site_file_id, call_site_start_line, call_site_start_col,
                    call_site_end_line, call_site_end_col, call_site_start_byte,
                    call_site_end_byte, target_name, candidates_json, ordinal,
                    method, reason, candidate_count, provider
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        e.id,
                        snap.id,
                        e.src,
                        e.dst,
                        e.kind.value,
                        e.status.value,
                        e.provenance,
                        e.call_site.file_id if e.call_site else None,
                        e.call_site.start_line if e.call_site else None,
                        e.call_site.start_col if e.call_site else None,
                        e.call_site.end_line if e.call_site else None,
                        e.call_site.end_col if e.call_site else None,
                        e.call_site.start_byte if e.call_site else None,
                        e.call_site.end_byte if e.call_site else None,
                        e.target_name,
                        json.dumps(list(e.candidates)) if e.candidates else None,
                        e.ordinal,
                        e.method,
                        e.reason,
                        e.candidate_count or len(e.candidates),
                        e.provider,
                    )
                    for e in sorted(graph.edges, key=lambda x: x.id)
                ],
            )

            if graph.edge_resolutions:
                self._insert_resolutions(graph.edge_resolutions)

            if graph.function_metrics:
                self.save_function_metrics(graph.function_metrics)

            self._conn.executemany(
                """
                INSERT INTO diagnostics (
                    id, snapshot_id, file_path, stage, severity, reason_code, message
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (d.id, snap.id, d.file_path, d.stage, d.severity, d.reason_code, d.message)
                    for d in sorted(graph.diagnostics, key=lambda x: x.id)
                ],
            )

    def _insert_resolutions(self, resolutions: list[EdgeResolutionRecord]) -> None:
        self._conn.executemany(
            """
            INSERT OR REPLACE INTO edge_resolutions (
                snapshot_id, edge_id, provider, dst, status, method, reason,
                candidate_count, candidates_json, rank_json, confidence
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r.snapshot_id,
                    r.edge_id,
                    r.provider,
                    r.dst,
                    r.status.value,
                    r.method,
                    r.reason,
                    r.candidate_count,
                    json.dumps(list(r.candidates)) if r.candidates else None,
                    json.dumps(r.rank_info, sort_keys=True) if r.rank_info else None,
                    r.confidence.value,
                )
                for r in sorted(resolutions, key=lambda x: (x.edge_id, x.provider))
            ],
        )

    def save_resolutions(
        self,
        snapshot_id: str,
        resolutions: list[EdgeResolutionRecord],
        *,
        update_primary_edges: bool = True,
        new_nodes: list[NodeRecord] | None = None,
        new_edges: list[EdgeRecord] | None = None,
        new_diagnostics: list[DiagnosticRecord] | None = None,
    ) -> None:
        """Persist provider resolutions (idempotent) and optionally update primary edges view."""
        with self._conn:
            if new_nodes:
                self._conn.executemany(
                    """
                    INSERT OR IGNORE INTO nodes (
                        id, snapshot_id, kind, raw_kind, name, qualified_name, language,
                        file_id, start_line, start_col, end_line, end_col,
                        start_byte, end_byte, signature, docstring, visibility,
                        is_test, content_hash, tier, extractor_name, extractor_version, ordinal
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            n.id,
                            snapshot_id,
                            n.kind.value,
                            n.raw_kind,
                            n.name,
                            n.qualified_name,
                            n.language,
                            n.file_id,
                            n.start_line,
                            n.start_col,
                            n.end_line,
                            n.end_col,
                            n.start_byte,
                            n.end_byte,
                            n.signature,
                            n.docstring,
                            n.visibility.value,
                            1 if n.is_test else 0,
                            n.content_hash,
                            int(n.tier),
                            n.extractor_name,
                            n.extractor_version,
                            n.ordinal,
                        )
                        for n in sorted(new_nodes, key=lambda x: x.id)
                    ],
                )
            if new_edges:
                self._conn.executemany(
                    """
                    INSERT OR REPLACE INTO edges (
                        id, snapshot_id, src, dst, kind, status, provenance,
                        call_site_file_id, call_site_start_line, call_site_start_col,
                        call_site_end_line, call_site_end_col, call_site_start_byte,
                        call_site_end_byte, target_name, candidates_json, ordinal,
                        method, reason, candidate_count, provider
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            e.id,
                            snapshot_id,
                            e.src,
                            e.dst,
                            e.kind.value,
                            e.status.value,
                            e.provenance,
                            e.call_site.file_id if e.call_site else None,
                            e.call_site.start_line if e.call_site else None,
                            e.call_site.start_col if e.call_site else None,
                            e.call_site.end_line if e.call_site else None,
                            e.call_site.end_col if e.call_site else None,
                            e.call_site.start_byte if e.call_site else None,
                            e.call_site.end_byte if e.call_site else None,
                            e.target_name,
                            json.dumps(list(e.candidates)) if e.candidates else None,
                            e.ordinal,
                            e.method,
                            e.reason,
                            e.candidate_count or len(e.candidates),
                            e.provider,
                        )
                        for e in sorted(new_edges, key=lambda x: x.id)
                    ],
                )

            if resolutions:
                self._insert_resolutions(resolutions)

            if update_primary_edges and resolutions:
                self._conn.executemany(
                    """
                    UPDATE edges
                    SET dst = ?, status = ?, candidates_json = ?,
                        method = ?, reason = ?, candidate_count = ?, provider = ?
                    WHERE snapshot_id = ? AND id = ?
                    """,
                    [
                        (
                            r.dst,
                            r.status.value,
                            json.dumps(list(r.candidates)) if r.candidates else None,
                            r.method,
                            r.reason,
                            r.candidate_count,
                            r.provider,
                            snapshot_id,
                            r.edge_id,
                        )
                        for r in sorted(resolutions, key=lambda x: x.edge_id)
                    ],
                )

            if new_diagnostics:
                self._conn.executemany(
                    """
                    INSERT OR IGNORE INTO diagnostics (
                        id, snapshot_id, file_path, stage, severity, reason_code, message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            d.id,
                            snapshot_id,
                            d.file_path,
                            d.stage,
                            d.severity,
                            d.reason_code,
                            d.message,
                        )
                        for d in sorted(new_diagnostics, key=lambda x: x.id)
                    ],
                )

    def save_function_metrics(self, metrics: list[FunctionMetricsRecord]) -> None:
        """Persist per-function complexity and structural metrics."""
        if not metrics:
            return
        with self._conn:
            self._conn.executemany(
                """
                INSERT OR REPLACE INTO function_metrics (
                    snapshot_id, node_id, cyclomatic, max_nesting, branch_count,
                    return_count, param_count, loc_code, loc_comment, call_count,
                    decision_points_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        m.snapshot_id,
                        m.node_id,
                        m.cyclomatic,
                        m.max_nesting,
                        m.branch_count,
                        m.return_count,
                        m.param_count,
                        m.loc_code,
                        m.loc_comment,
                        m.call_count,
                        json.dumps(m.decision_points, sort_keys=True),
                    )
                    for m in sorted(metrics, key=lambda x: x.node_id)
                ],
            )

    def load_resolutions(
        self,
        snapshot_id: str | None = None,
        provider: str | None = None,
    ) -> list[EdgeResolutionRecord]:
        """Load rows from `edge_resolutions` optionally filtered by provider."""
        sid = self.resolve_snapshot_id(snapshot_id)
        if provider is not None:
            rows = self._conn.execute(
                """
                SELECT * FROM edge_resolutions
                WHERE snapshot_id = ? AND provider = ?
                ORDER BY edge_id ASC
                """,
                (sid, provider),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT * FROM edge_resolutions
                WHERE snapshot_id = ?
                ORDER BY edge_id ASC, provider ASC
                """,
                (sid,),
            ).fetchall()

        out: list[EdgeResolutionRecord] = []
        for r in rows:
            cands = tuple(json.loads(str(r["candidates_json"]))) if r["candidates_json"] else ()
            rank = dict(json.loads(str(r["rank_json"]))) if r["rank_json"] else {}
            out.append(
                EdgeResolutionRecord(
                    snapshot_id=str(r["snapshot_id"]),
                    edge_id=str(r["edge_id"]),
                    provider=str(r["provider"]),
                    dst=str(r["dst"]) if r["dst"] is not None else None,
                    status=EdgeStatus(str(r["status"])),
                    method=str(r["method"]),
                    reason=str(r["reason"]) if r["reason"] is not None else None,
                    candidate_count=int(r["candidate_count"]),
                    candidates=cands,
                    rank_info=rank,
                    confidence=Confidence(str(r["confidence"])),
                )
            )
        return out

    def load_function_metrics(self, snapshot_id: str | None = None) -> list[FunctionMetricsRecord]:
        """Load per-function metrics for a snapshot."""
        sid = self.resolve_snapshot_id(snapshot_id)
        rows = self._conn.execute(
            "SELECT * FROM function_metrics WHERE snapshot_id = ? ORDER BY node_id ASC",
            (sid,),
        ).fetchall()
        return [
            FunctionMetricsRecord(
                snapshot_id=str(r["snapshot_id"]),
                node_id=str(r["node_id"]),
                cyclomatic=int(r["cyclomatic"]),
                max_nesting=int(r["max_nesting"]),
                branch_count=int(r["branch_count"]),
                return_count=int(r["return_count"]),
                param_count=int(r["param_count"]),
                loc_code=int(r["loc_code"]),
                loc_comment=int(r["loc_comment"]),
                call_count=int(r["call_count"]),
                decision_points=dict(json.loads(str(r["decision_points_json"]))),
            )
            for r in rows
        ]

    def save_run_report(self, report: dict[str, Any]) -> None:
        """Persist a run report dictionary into the run_reports table."""
        with self._conn:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO run_reports (
                    run_id, snapshot_id, started_at, total_wall_ms, stage_timings_json,
                    peak_rss_bytes, files_seen, files_parsed, files_partial,
                    files_skipped, files_errored, coverage_ratio, loc_total,
                    loc_code, loc_comment, loc_blank, files_per_sec, kloc_per_sec,
                    db_size_bytes, environment_json, random_seed, graph_hash
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report["run_id"],
                    report["snapshot_id"],
                    report["started_at"],
                    report["timings_ms"]["total"],
                    json.dumps(report["timings_ms"], sort_keys=True),
                    report["peak_rss_bytes"],
                    report["files_seen"],
                    report["files_parsed"],
                    report["files_partial"],
                    report["files_skipped"],
                    report["files_errored"],
                    report["coverage"],
                    report["loc"]["total"],
                    report["loc"]["code"],
                    report["loc"]["comment"],
                    report["loc"]["blank"],
                    report["throughput"]["files_per_sec"],
                    report["throughput"]["kloc_per_sec"],
                    report["db_size_bytes"],
                    json.dumps(report["environment"], sort_keys=True),
                    report["seed"],
                    report["graph_hash"],
                ),
            )

    def resolve_snapshot_id(self, snapshot_id: str | None = None) -> str:
        """Return the requested snapshot_id or the most recently inserted snapshot."""
        if snapshot_id is not None:
            row = self._conn.execute(
                "SELECT id FROM snapshots WHERE id = ?", (snapshot_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"Snapshot not found: {snapshot_id}")
            return str(row["id"])
        row = self._conn.execute("SELECT id FROM snapshots ORDER BY rowid DESC LIMIT 1").fetchone()
        if row is None:
            raise KeyError("No snapshots exist in database.")
        return str(row["id"])

    def load_snapshot(self, snapshot_id: str | None = None) -> SnapshotRecord:
        """Load SnapshotRecord metadata."""
        sid = self.resolve_snapshot_id(snapshot_id)
        row = self._conn.execute("SELECT * FROM snapshots WHERE id = ?", (sid,)).fetchone()
        assert row is not None
        return SnapshotRecord(
            id=str(row["id"]),
            input_kind=str(row["input_kind"]),
            root_name=str(row["root_name"]),
            root_path=str(row["root_path"]),
            git_commit=str(row["git_commit"]) if row["git_commit"] is not None else None,
            file_count_seen=int(row["file_count_seen"]),
            file_count_parsed=int(row["file_count_parsed"]),
            graph_hash=str(row["graph_hash"]),
            tool_version=str(row["tool_version"]),
            created_at=str(row["created_at"]),
        )

    def load_file(self, snapshot_id: str, file_id: str) -> FileRecord | None:
        """Load a single FileRecord by snapshot_id and file_id."""
        row = self._conn.execute(
            "SELECT * FROM files WHERE snapshot_id = ? AND id = ?",
            (snapshot_id, file_id),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_file(row)

    def load_graph(
        self,
        snapshot_id: str | None = None,
        *,
        provider: str | None = None,
    ) -> GraphIR:
        """Load the full GraphIR for a snapshot, optionally applying a provider view."""
        snap = self.load_snapshot(snapshot_id)
        file_rows = self._conn.execute(
            "SELECT * FROM files WHERE snapshot_id = ? ORDER BY repo_rel_path ASC",
            (snap.id,),
        ).fetchall()
        node_rows = self._conn.execute(
            "SELECT * FROM nodes WHERE snapshot_id = ? ORDER BY id ASC",
            (snap.id,),
        ).fetchall()
        edge_rows = self._conn.execute(
            "SELECT * FROM edges WHERE snapshot_id = ? ORDER BY id ASC",
            (snap.id,),
        ).fetchall()
        diag_rows = self._conn.execute(
            "SELECT * FROM diagnostics WHERE snapshot_id = ? ORDER BY id ASC",
            (snap.id,),
        ).fetchall()

        edges = [self._row_to_edge(r) for r in edge_rows]
        all_resolutions = self.load_resolutions(snap.id)
        func_metrics = self.load_function_metrics(snap.id)

        if provider is not None:
            edges = _apply_provider_view(edges, all_resolutions, provider)

        return GraphIR(
            snapshot=snap,
            files=[self._row_to_file(r) for r in file_rows],
            nodes=[self._row_to_node(r) for r in node_rows],
            edges=edges,
            diagnostics=[
                DiagnosticRecord(
                    id=str(r["id"]),
                    file_path=str(r["file_path"]),
                    stage=str(r["stage"]),
                    severity=str(r["severity"]),
                    reason_code=str(r["reason_code"]),
                    message=str(r["message"]),
                )
                for r in diag_rows
            ],
            edge_resolutions=all_resolutions,
            function_metrics=func_metrics,
        )

    def export_json(
        self,
        snapshot_id: str | None = None,
        *,
        provider: str | None = None,
    ) -> str:
        """Export a snapshot's GraphIR as deterministic indented JSON."""
        graph = self.load_graph(snapshot_id, provider=provider)
        snap = graph.snapshot
        payload: dict[str, Any] = {
            "snapshot": {
                "id": snap.id,
                "input_kind": snap.input_kind,
                "root_name": snap.root_name,
                "git_commit": snap.git_commit,
                "file_count_seen": snap.file_count_seen,
                "file_count_parsed": snap.file_count_parsed,
                "graph_hash": snap.graph_hash,
                "tool_version": snap.tool_version,
                "created_at": snap.created_at,
            },
            "files": [
                {
                    "id": f.id,
                    "repo_rel_path": f.repo_rel_path,
                    "language": f.language,
                    "tier": int(f.tier),
                    "size_bytes": f.size_bytes,
                    "content_hash": f.content_hash,
                    "encoding": f.encoding,
                    "loc_total": f.loc_total,
                    "loc_code": f.loc_code,
                    "loc_comment": f.loc_comment,
                    "loc_blank": f.loc_blank,
                    "parse_status": f.parse_status.value,
                    "is_test": f.is_test,
                }
                for f in graph.files
            ],
            "nodes": [
                {
                    "id": n.id,
                    "kind": n.kind.value,
                    "raw_kind": n.raw_kind,
                    "name": n.name,
                    "qualified_name": n.qualified_name,
                    "language": n.language,
                    "file_id": n.file_id,
                    "start_line": n.start_line,
                    "start_col": n.start_col,
                    "end_line": n.end_line,
                    "end_col": n.end_col,
                    "start_byte": n.start_byte,
                    "end_byte": n.end_byte,
                    "signature": n.signature,
                    "docstring": n.docstring,
                    "visibility": n.visibility.value,
                    "is_test": n.is_test,
                    "content_hash": n.content_hash,
                    "tier": int(n.tier),
                    "extractor_name": n.extractor_name,
                    "extractor_version": n.extractor_version,
                    "ordinal": n.ordinal,
                }
                for n in graph.nodes
            ],
            "edges": [
                {
                    "id": e.id,
                    "src": e.src,
                    "dst": e.dst,
                    "kind": e.kind.value,
                    "status": e.status.value,
                    "provenance": e.provenance,
                    "method": e.method,
                    "reason": e.reason,
                    "candidate_count": e.candidate_count,
                    "provider": e.provider,
                    "call_site": (
                        {
                            "file_id": e.call_site.file_id,
                            "start_line": e.call_site.start_line,
                            "start_col": e.call_site.start_col,
                            "end_line": e.call_site.end_line,
                            "end_col": e.call_site.end_col,
                            "start_byte": e.call_site.start_byte,
                            "end_byte": e.call_site.end_byte,
                        }
                        if e.call_site is not None
                        else None
                    ),
                    "target_name": e.target_name,
                    "candidates": list(e.candidates),
                    "ordinal": e.ordinal,
                }
                for e in graph.edges
            ],
            "diagnostics": [
                {
                    "id": d.id,
                    "file_path": d.file_path,
                    "stage": d.stage,
                    "severity": d.severity,
                    "reason_code": d.reason_code,
                    "message": d.message,
                }
                for d in graph.diagnostics
            ],
        }
        return json.dumps(payload, indent=2, sort_keys=True)

    def export_graphml(
        self,
        snapshot_id: str | None = None,
        *,
        provider: str | None = None,
    ) -> str:
        """Export resolved/target-linked nodes and edges as deterministic GraphML XML."""
        graph = self.load_graph(snapshot_id, provider=provider)
        graphml_ns = "http://graphml.graphdrawing.org/xmlns"
        root = ET.Element("graphml", {"xmlns": graphml_ns})

        node_attrs = [
            ("n_kind", "node", "kind", "string"),
            ("n_name", "node", "name", "string"),
            ("n_qname", "node", "qualified_name", "string"),
            ("n_lang", "node", "language", "string"),
            ("n_tier", "node", "tier", "int"),
        ]
        edge_attrs = [
            ("e_kind", "edge", "kind", "string"),
            ("e_status", "edge", "status", "string"),
            ("e_target", "edge", "target_name", "string"),
            ("e_method", "edge", "method", "string"),
        ]
        for key_id, scope, attr_name, attr_type in node_attrs + edge_attrs:
            ET.SubElement(
                root,
                "key",
                {"id": key_id, "for": scope, "attr.name": attr_name, "attr.type": attr_type},
            )

        g_el = ET.SubElement(
            root,
            "graph",
            {"id": graph.snapshot.id, "edgedefault": "directed"},
        )

        for n in graph.nodes:
            n_el = ET.SubElement(g_el, "node", {"id": n.id})
            for key_id, val in (
                ("n_kind", n.kind.value),
                ("n_name", n.name),
                ("n_qname", n.qualified_name),
                ("n_lang", n.language),
                ("n_tier", str(int(n.tier))),
            ):
                d = ET.SubElement(n_el, "data", {"key": key_id})
                d.text = val

        for e in graph.edges:
            if e.dst is None:
                continue
            e_el = ET.SubElement(g_el, "edge", {"id": e.id, "source": e.src, "target": e.dst})
            for key_id, val in (
                ("e_kind", e.kind.value),
                ("e_status", e.status.value),
                ("e_target", e.target_name or ""),
                ("e_method", e.method or ""),
            ):
                d = ET.SubElement(e_el, "data", {"key": key_id})
                d.text = val

        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="unicode", xml_declaration=True)

    @staticmethod
    def _row_to_file(row: sqlite3.Row) -> FileRecord:
        return FileRecord(
            id=str(row["id"]),
            repo_rel_path=str(row["repo_rel_path"]),
            language=str(row["language"]),
            tier=Tier(int(row["tier"])),
            size_bytes=int(row["size_bytes"]),
            content_hash=str(row["content_hash"]),
            encoding=str(row["encoding"]),
            loc_total=int(row["loc_total"]),
            loc_code=int(row["loc_code"]),
            loc_comment=int(row["loc_comment"]),
            loc_blank=int(row["loc_blank"]),
            parse_status=ParseStatus(str(row["parse_status"])),
            is_test=bool(row["is_test"]),
        )

    @staticmethod
    def _row_to_node(row: sqlite3.Row) -> NodeRecord:
        return NodeRecord(
            id=str(row["id"]),
            kind=NodeKind(str(row["kind"])),
            raw_kind=str(row["raw_kind"]) if row["raw_kind"] is not None else None,
            name=str(row["name"]),
            qualified_name=str(row["qualified_name"]),
            language=str(row["language"]),
            file_id=str(row["file_id"]) if row["file_id"] is not None else None,
            start_line=int(row["start_line"]) if row["start_line"] is not None else None,
            start_col=int(row["start_col"]) if row["start_col"] is not None else None,
            end_line=int(row["end_line"]) if row["end_line"] is not None else None,
            end_col=int(row["end_col"]) if row["end_col"] is not None else None,
            start_byte=int(row["start_byte"]) if row["start_byte"] is not None else None,
            end_byte=int(row["end_byte"]) if row["end_byte"] is not None else None,
            signature=str(row["signature"]) if row["signature"] is not None else None,
            docstring=str(row["docstring"]) if row["docstring"] is not None else None,
            visibility=Visibility(str(row["visibility"])),
            is_test=bool(row["is_test"]),
            content_hash=str(row["content_hash"]) if row["content_hash"] is not None else None,
            tier=Tier(int(row["tier"])),
            extractor_name=str(row["extractor_name"]),
            extractor_version=str(row["extractor_version"]),
            ordinal=int(row["ordinal"]),
        )

    @staticmethod
    def _row_to_edge(row: sqlite3.Row) -> EdgeRecord:
        call_site: SourceLocation | None = None
        if row["call_site_file_id"] is not None:
            call_site = SourceLocation(
                file_id=str(row["call_site_file_id"]),
                start_line=int(row["call_site_start_line"]),
                start_col=int(row["call_site_start_col"]),
                end_line=int(row["call_site_end_line"]),
                end_col=int(row["call_site_end_col"]),
                start_byte=int(row["call_site_start_byte"]),
                end_byte=int(row["call_site_end_byte"]),
            )
        candidates_raw = row["candidates_json"]
        candidates = tuple(json.loads(str(candidates_raw))) if candidates_raw else ()
        keys = set(row.keys())
        return EdgeRecord(
            id=str(row["id"]),
            src=str(row["src"]),
            dst=str(row["dst"]) if row["dst"] is not None else None,
            kind=EdgeKind(str(row["kind"])),
            status=EdgeStatus(str(row["status"])),
            provenance=str(row["provenance"]),
            call_site=call_site,
            target_name=str(row["target_name"]) if row["target_name"] is not None else None,
            candidates=candidates,
            ordinal=int(row["ordinal"]),
            method=str(row["method"]) if "method" in keys and row["method"] is not None else None,
            reason=str(row["reason"]) if "reason" in keys and row["reason"] is not None else None,
            candidate_count=(
                int(row["candidate_count"])
                if "candidate_count" in keys and row["candidate_count"] is not None
                else len(candidates)
            ),
            provider=(
                str(row["provider"]) if "provider" in keys and row["provider"] is not None else None
            ),
        )


def _apply_provider_view(
    edges: list[EdgeRecord],
    resolutions: list[EdgeResolutionRecord],
    provider: str,
) -> list[EdgeRecord]:
    """Overlay a specific provider (or 'merged' policy) onto an edge list without mutating DB."""
    by_edge: dict[str, dict[str, EdgeResolutionRecord]] = {}
    for res in resolutions:
        by_edge.setdefault(res.edge_id, {})[res.provider] = res

    precedence = ("native", "pycg", "naive_name")
    out: list[EdgeRecord] = []
    for edge in edges:
        prov_map = by_edge.get(edge.id)
        if not prov_map:
            out.append(edge)
            continue

        chosen: EdgeResolutionRecord | None = None
        if provider == "merged":
            # Policy: prefer native unless native is unresolved(NO_CANDIDATE) & another resolved.
            native_res = prov_map.get("native")
            if native_res is not None and native_res.status != EdgeStatus.UNRESOLVED:
                chosen = native_res
            else:
                for p_name in precedence:
                    cand = prov_map.get(p_name)
                    if cand is not None and cand.status == EdgeStatus.RESOLVED:
                        chosen = cand
                        break
                if chosen is None:
                    chosen = native_res or next(
                        (prov_map[k] for k in precedence if k in prov_map),
                        next(iter(prov_map.values())),
                    )
        else:
            chosen = prov_map.get(provider)

        if chosen is None:
            out.append(edge)
            continue

        out.append(
            EdgeRecord(
                id=edge.id,
                src=edge.src,
                dst=chosen.dst,
                kind=edge.kind,
                status=chosen.status,
                provenance=edge.provenance,
                call_site=edge.call_site,
                target_name=edge.target_name,
                candidates=chosen.candidates,
                ordinal=edge.ordinal,
                method=chosen.method,
                reason=chosen.reason,
                candidate_count=chosen.candidate_count,
                provider=chosen.provider,
            )
        )
    return out

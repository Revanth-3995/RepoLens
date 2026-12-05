"""Snapshot helper constructing SnapshotRecord from discovery and graph hash."""

from __future__ import annotations

from datetime import UTC, datetime

from repolens import __version__
from repolens.graph.enums import ParseStatus
from repolens.graph.ids import make_snapshot_id
from repolens.graph.ir import SnapshotRecord
from repolens.ingest.discovery import DiscoveryResult


def build_snapshot_record(
    discovery: DiscoveryResult,
    graph_hash: str,
    created_at: str | None = None,
) -> SnapshotRecord:
    """Create an immutable SnapshotRecord for a completed graph build."""
    seen = len(discovery.files)
    parsed = sum(
        1 for f in discovery.files if f.parse_status in (ParseStatus.PARSED, ParseStatus.PARTIAL)
    )
    snap_id = make_snapshot_id(
        discovery.input_kind,
        discovery.root_name,
        discovery.git_commit,
        graph_hash,
    )
    return SnapshotRecord(
        id=snap_id,
        input_kind=discovery.input_kind,
        root_name=discovery.root_name,
        root_path=discovery.root_path,
        git_commit=discovery.git_commit,
        file_count_seen=seen,
        file_count_parsed=parsed,
        graph_hash=graph_hash,
        tool_version=__version__,
        created_at=created_at or datetime.now(tz=UTC).isoformat(),
    )

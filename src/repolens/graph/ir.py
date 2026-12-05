"""Graph Intermediate Representation (IR) dataclasses."""

from __future__ import annotations

from dataclasses import dataclass, field

from repolens.graph.enums import (
    Confidence,
    EdgeKind,
    EdgeStatus,
    NodeKind,
    ParseStatus,
    Tier,
    Visibility,
)


@dataclass(frozen=True, slots=True)
class SourceLocation:
    """Source location using 1-based lines, 0-based line byte cols, and 0-based file bytes."""

    file_id: str
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int


@dataclass(frozen=True, slots=True)
class NodeRecord:
    """A typed node in the RepoLens Graph IR."""

    id: str
    kind: NodeKind
    name: str
    qualified_name: str
    language: str
    file_id: str | None
    start_line: int | None
    start_col: int | None
    end_line: int | None
    end_col: int | None
    start_byte: int | None
    end_byte: int | None
    signature: str | None
    docstring: str | None
    visibility: Visibility
    is_test: bool
    content_hash: str | None
    tier: Tier
    extractor_name: str
    extractor_version: str
    raw_kind: str | None = None
    ordinal: int = 0


@dataclass(frozen=True, slots=True)
class EdgeRecord:
    """A typed directed edge in the RepoLens Graph IR."""

    id: str
    src: str
    dst: str | None
    kind: EdgeKind
    status: EdgeStatus
    provenance: str
    call_site: SourceLocation | None
    target_name: str | None = None
    candidates: tuple[str, ...] = ()
    ordinal: int = 0
    method: str | None = None
    reason: str | None = None
    candidate_count: int = 0
    provider: str | None = None


@dataclass(frozen=True, slots=True)
class EdgeResolutionRecord:
    """Per-provider edge resolution stored in `edge_resolutions` (Schema v2)."""

    snapshot_id: str
    edge_id: str
    provider: str
    dst: str | None
    status: EdgeStatus
    method: str
    reason: str | None
    candidate_count: int
    candidates: tuple[str, ...]
    rank_info: dict[str, object]
    confidence: Confidence


@dataclass(frozen=True, slots=True)
class FunctionMetricsRecord:
    """Per-function complexity & structural metrics stored in `function_metrics` (Schema v2)."""

    snapshot_id: str
    node_id: str
    cyclomatic: int
    max_nesting: int
    branch_count: int
    return_count: int
    param_count: int
    loc_code: int
    loc_comment: int
    call_count: int
    decision_points: dict[str, int]


@dataclass(frozen=True, slots=True)
class FileRecord:
    """Metadata and LOC metrics for every discovered file."""

    id: str
    repo_rel_path: str
    language: str
    tier: Tier
    size_bytes: int
    content_hash: str
    encoding: str
    loc_total: int
    loc_code: int
    loc_comment: int
    loc_blank: int
    parse_status: ParseStatus
    is_test: bool


@dataclass(frozen=True, slots=True)
class DiagnosticRecord:
    """Recorded warning, skip reason, or error for a file or stage."""

    id: str
    file_path: str
    stage: str
    severity: str
    reason_code: str
    message: str


@dataclass(frozen=True, slots=True)
class SnapshotRecord:
    """Immutable snapshot metadata for a single RepoLens index run."""

    id: str
    input_kind: str
    root_name: str
    root_path: str
    git_commit: str | None
    file_count_seen: int
    file_count_parsed: int
    graph_hash: str
    tool_version: str
    created_at: str


@dataclass(slots=True)
class GraphIR:
    """Complete in-memory graph before or after persistence."""

    snapshot: SnapshotRecord
    files: list[FileRecord] = field(default_factory=list)
    nodes: list[NodeRecord] = field(default_factory=list)
    edges: list[EdgeRecord] = field(default_factory=list)
    diagnostics: list[DiagnosticRecord] = field(default_factory=list)
    edge_resolutions: list[EdgeResolutionRecord] = field(default_factory=list)
    function_metrics: list[FunctionMetricsRecord] = field(default_factory=list)

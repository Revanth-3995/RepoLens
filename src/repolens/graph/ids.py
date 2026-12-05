"""Deterministic SHA-256 identity and canonical graph-hash helpers."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from typing import TYPE_CHECKING

from repolens.graph.enums import EdgeKind, NodeKind

if TYPE_CHECKING:
    from repolens.graph.ir import EdgeRecord, NodeRecord


def _sha256_parts(prefix: str, *parts: str) -> str:
    """Compute a length-prefixed SHA-256 digest truncated to 32 hex chars."""
    chunks: list[bytes] = []
    for part in (prefix, *parts):
        encoded = part.encode("utf-8")
        chunks.append(f"{len(encoded)}:".encode("ascii"))
        chunks.append(encoded)
    return hashlib.sha256(b"".join(chunks)).hexdigest()[:32]


def hash_bytes(raw_bytes: bytes) -> str:
    """Return full 64-char SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(raw_bytes).hexdigest()


def make_file_id(repo_rel_path: str) -> str:
    """Deterministic file ID from canonical POSIX repo-relative path."""
    return _sha256_parts("file", repo_rel_path)


def make_node_id(
    repo_rel_path: str,
    kind: NodeKind,
    qualified_name: str,
    ordinal: int = 0,
) -> str:
    """Deterministic node ID from (repo_rel_path, kind, qualified_name, ordinal)."""
    return _sha256_parts("node", repo_rel_path, kind.value, qualified_name, str(ordinal))


def make_external_node_id(language: str, qualified_name: str) -> str:
    """Deterministic ID for deduplicated external import target nodes."""
    return _sha256_parts("external", language, qualified_name)


def make_edge_id(
    src: str,
    kind: EdgeKind,
    call_site_file_id: str | None,
    call_site_start_line: int | None,
    call_site_start_col: int | None,
    target_name: str | None,
    ordinal: int = 0,
) -> str:
    """Deterministic edge ID excluding dst, status, and provenance (Phase 2 stable)."""
    return _sha256_parts(
        "edge",
        src,
        kind.value,
        call_site_file_id or "",
        str(call_site_start_line if call_site_start_line is not None else -1),
        str(call_site_start_col if call_site_start_col is not None else -1),
        target_name or "",
        str(ordinal),
    )


def make_diagnostic_id(
    file_path: str,
    stage: str,
    reason_code: str,
    message: str,
    ordinal: int = 0,
) -> str:
    """Deterministic diagnostic ID."""
    return _sha256_parts("diag", file_path, stage, reason_code, message, str(ordinal))


def make_snapshot_id(
    input_kind: str,
    root_name: str,
    git_commit: str | None,
    graph_hash: str,
) -> str:
    """Deterministic snapshot ID (excludes root_path and created_at)."""
    return _sha256_parts(
        "snapshot",
        input_kind,
        root_name,
        git_commit or "",
        graph_hash,
    )


def compute_graph_hash(
    nodes: Sequence[NodeRecord],
    edges: Sequence[EdgeRecord],
) -> str:
    """Compute a deterministic 64-char SHA-256 hash over sorted nodes and edges."""
    h = hashlib.sha256()
    dumps = json.dumps
    for node in sorted(nodes, key=lambda n: n.id):
        # Keys ordered alphabetically so sort_keys=True is unnecessary.
        node_payload: dict[str, object] = {
            "content_hash": node.content_hash,
            "docstring": node.docstring,
            "end_byte": node.end_byte,
            "end_col": node.end_col,
            "end_line": node.end_line,
            "extractor_name": node.extractor_name,
            "extractor_version": node.extractor_version,
            "file_id": node.file_id,
            "id": node.id,
            "is_test": node.is_test,
            "kind": node.kind.value,
            "language": node.language,
            "name": node.name,
            "ordinal": node.ordinal,
            "qualified_name": node.qualified_name,
            "raw_kind": node.raw_kind,
            "signature": node.signature,
            "start_byte": node.start_byte,
            "start_col": node.start_col,
            "start_line": node.start_line,
            "tier": int(node.tier),
            "visibility": node.visibility.value,
        }
        h.update(dumps(node_payload, separators=(",", ":")).encode("utf-8"))
        h.update(b"\n")

    for edge in sorted(edges, key=lambda e: e.id):
        cs = edge.call_site
        edge_payload: dict[str, object] = {
            "call_site": (
                {
                    "end_byte": cs.end_byte,
                    "end_col": cs.end_col,
                    "end_line": cs.end_line,
                    "file_id": cs.file_id,
                    "start_byte": cs.start_byte,
                    "start_col": cs.start_col,
                    "start_line": cs.start_line,
                }
                if cs is not None
                else None
            ),
            "candidates": list(edge.candidates),
            "dst": edge.dst,
            "id": edge.id,
            "kind": edge.kind.value,
            "ordinal": edge.ordinal,
            "provenance": edge.provenance,
            "src": edge.src,
            "status": edge.status.value,
            "target_name": edge.target_name,
        }
        if edge.provider is not None:
            edge_payload["candidate_count"] = edge.candidate_count
            edge_payload["method"] = edge.method
            edge_payload["provider"] = edge.provider
            edge_payload["reason"] = edge.reason
        h.update(dumps(edge_payload, separators=(",", ":")).encode("utf-8"))
        h.update(b"\n")

    return h.hexdigest()

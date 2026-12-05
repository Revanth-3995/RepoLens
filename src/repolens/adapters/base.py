"""Base adapter interface, capability manifest, extracted facts, and Phase 2 hook."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from repolens.graph.enums import EdgeKind, NodeKind, ParseStatus, Tier, Visibility
from repolens.graph.ir import (
    DiagnosticRecord,
    EdgeRecord,
    FileRecord,
    NodeRecord,
    SnapshotRecord,
)


@dataclass(frozen=True, slots=True)
class CapabilityManifest:
    """Static declaration of what a language adapter extracts."""

    language: str
    tier: Tier
    extractor_name: str
    extractor_version: str
    file_extensions: tuple[str, ...]
    filenames: tuple[str, ...] = ()
    resolution_depth: str = "none"  # full | partial | experimental | none
    supports_symbols: bool = False
    supports_containment: bool = False
    supports_imports: bool = False
    supports_calls: bool = False
    supports_inheritance: bool = False
    supports_implements: bool = False
    supports_docstrings: bool = False
    supports_visibility: bool = False
    supports_complexity_ast: bool = False
    supports_member_calls: bool = False
    supports_receiver_inference: bool = False
    supports_cha: bool = False
    supports_overloads_by_arity: bool = False


@dataclass(frozen=True, slots=True)
class SourceFile:
    """Pure value object passed to LanguageAdapter.extract()."""

    file_id: str
    repo_rel_path: str
    language: str
    content: str
    raw_bytes: bytes
    encoding: str
    is_test: bool


@dataclass(frozen=True, slots=True)
class SymbolFact:
    """Extracted class, interface, struct, enum, function, or method definition."""

    kind: NodeKind
    raw_kind: str
    name: str
    qualified_name: str
    parent_qualified_name: str | None
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int
    signature: str | None = None
    docstring: str | None = None
    visibility: Visibility = Visibility.UNKNOWN
    is_test: bool = False
    decorators: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ImportFact:
    """Extracted raw import/include statement."""

    raw_statement: str
    module_specifier: str
    imported_names: tuple[str, ...] = ()
    alias: str | None = None
    is_relative: bool = False
    relative_level: int = 0
    is_dynamic: bool = False
    is_quoted_include: bool = False
    start_line: int = 1
    start_col: int = 0
    end_line: int = 1
    end_col: int = 0
    start_byte: int = 0
    end_byte: int = 0


@dataclass(frozen=True, slots=True)
class CallFact:
    """Extracted raw call site by name (Phase 1 leaves target unresolved)."""

    caller_qualified_name: str | None
    callee_name: str
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int


@dataclass(frozen=True, slots=True)
class InheritanceFact:
    """Extracted inheritance or interface implementation relation."""

    child_qualified_name: str
    parent_name: str
    edge_kind: EdgeKind
    start_line: int
    start_col: int
    end_line: int
    end_col: int
    start_byte: int
    end_byte: int


@dataclass(slots=True)
class ExtractedFacts:
    """Per-file facts produced by a pure, stateless LanguageAdapter."""

    language: str
    tier: Tier
    extractor_name: str
    extractor_version: str
    parse_status: ParseStatus
    module_name: str | None = None
    module_qualified_name: str | None = None
    symbols: list[SymbolFact] = field(default_factory=list)
    imports: list[ImportFact] = field(default_factory=list)
    calls: list[CallFact] = field(default_factory=list)
    inheritances: list[InheritanceFact] = field(default_factory=list)
    diagnostics: list[DiagnosticRecord] = field(default_factory=list)


class LanguageAdapter(ABC):
    """Pure, stateless per-file language extractor interface."""

    @abstractmethod
    def capabilities(self) -> CapabilityManifest:
        """Return static capability declaration for this adapter."""

    @abstractmethod
    def extract(self, source_file: SourceFile) -> ExtractedFacts:
        """Extract language facts from a single file without side effects or code execution."""


class EdgeProvider(Protocol):
    """Phase 2 extension hook for Tier 2 resolved call, reference, and test edges."""

    name: str
    version: str

    def provide_edges(
        self,
        snapshot: SnapshotRecord,
        nodes: Sequence[NodeRecord],
        existing_edges: Sequence[EdgeRecord],
        files: Sequence[FileRecord],
    ) -> list[EdgeRecord]:
        """Return refined or newly resolved edges (preserving Phase 1 Edge IDs)."""

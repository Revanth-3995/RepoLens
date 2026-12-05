"""Base interfaces and context dataclasses for Phase 2 resolution providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from repolens.graph.ir import (
    DiagnosticRecord,
    EdgeRecord,
    EdgeResolutionRecord,
    GraphIR,
    NodeRecord,
)


@dataclass(slots=True)
class ResolutionOptions:
    """Runtime options governing deterministic resolution."""

    fallback_name_match: str = "unique"  # off | unique | all
    compile_commands: Path | None = None
    emit_extras: bool = True  # TESTS, REFERENCES, structural IMPLEMENTS


@dataclass(slots=True)
class ProviderOutput:
    """Result returned by a single ResolutionProvider run."""

    provider_name: str
    resolutions: list[EdgeResolutionRecord] = field(default_factory=list)
    new_nodes: list[NodeRecord] = field(default_factory=list)
    new_edges: list[EdgeRecord] = field(default_factory=list)
    new_diagnostics: list[DiagnosticRecord] = field(default_factory=list)


class ResolutionProvider(ABC):
    """Contract for Phase 2 Tier-2 edge resolution providers."""

    name: str
    version: str
    languages: tuple[str, ...]
    depends_on: tuple[str, ...] = ()

    def is_available(self) -> tuple[bool, str]:
        """Return (available, reason_or_version)."""
        return (True, self.version)

    @abstractmethod
    def resolve(
        self,
        graph: GraphIR,
        options: ResolutionOptions,
    ) -> ProviderOutput:
        """Evaluate graph edges and return EdgeResolutionRecord refinements."""

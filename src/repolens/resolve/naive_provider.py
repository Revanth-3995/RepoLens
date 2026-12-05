"""Baseline `naive_name` resolution provider (Task D7)."""

from __future__ import annotations

from repolens import __version__
from repolens.graph.enums import (
    Confidence,
    EdgeKind,
    EdgeStatus,
    ResolutionMethod,
    UnresolvedReason,
)
from repolens.graph.ir import EdgeResolutionRecord, GraphIR
from repolens.resolve.base import ProviderOutput, ResolutionOptions, ResolutionProvider
from repolens.resolve.symbol_table import SymbolTable

_MAX_NAIVE_CANDIDATES = 10


class NaiveNameProvider(ResolutionProvider):
    """Aider/ctags-style bare identifier matching baseline across all languages."""

    name = "naive_name"
    version = __version__
    languages = ("python", "javascript", "typescript", "java", "go", "c", "cpp")
    depends_on = ()

    def resolve(
        self,
        graph: GraphIR,
        options: ResolutionOptions,
    ) -> ProviderOutput:
        _ = options
        table = SymbolTable(graph)
        output = ProviderOutput(provider_name=self.name)
        sid = graph.snapshot.id

        for edge in sorted(graph.edges, key=lambda e: e.id):
            if edge.kind != EdgeKind.CALLS:
                continue
            src_node = table.nodes_by_id.get(edge.src)
            lang = src_node.language if src_node else ""
            raw = (edge.target_name or "").strip()
            simple = raw.rsplit(".", 1)[-1].rsplit("::", 1)[-1]
            if not simple:
                output.resolutions.append(
                    EdgeResolutionRecord(
                        snapshot_id=sid,
                        edge_id=edge.id,
                        provider=self.name,
                        dst=None,
                        status=EdgeStatus.UNRESOLVED,
                        method=ResolutionMethod.NAIVE_NAME.value,
                        reason=UnresolvedReason.NO_CANDIDATE.value,
                        candidate_count=0,
                        candidates=(),
                        rank_info={},
                        confidence=Confidence.LOW,
                    )
                )
                continue

            cands = table.global_funcs_by_lang_name.get((lang, simple), [])
            if len(cands) == 1:
                output.resolutions.append(
                    EdgeResolutionRecord(
                        snapshot_id=sid,
                        edge_id=edge.id,
                        provider=self.name,
                        dst=cands[0].id,
                        status=EdgeStatus.RESOLVED,
                        method=ResolutionMethod.NAIVE_NAME.value,
                        reason=None,
                        candidate_count=1,
                        candidates=(cands[0].id,),
                        rank_info={},
                        confidence=Confidence.LOW,
                    )
                )
            elif 2 <= len(cands) <= _MAX_NAIVE_CANDIDATES:
                output.resolutions.append(
                    EdgeResolutionRecord(
                        snapshot_id=sid,
                        edge_id=edge.id,
                        provider=self.name,
                        dst=None,
                        status=EdgeStatus.AMBIGUOUS,
                        method=ResolutionMethod.NAIVE_NAME.value,
                        reason=None,
                        candidate_count=len(cands),
                        candidates=tuple(c.id for c in cands),
                        rank_info={},
                        confidence=Confidence.LOW,
                    )
                )
            else:
                output.resolutions.append(
                    EdgeResolutionRecord(
                        snapshot_id=sid,
                        edge_id=edge.id,
                        provider=self.name,
                        dst=None,
                        status=EdgeStatus.UNRESOLVED,
                        method=ResolutionMethod.NAIVE_NAME.value,
                        reason=UnresolvedReason.NO_CANDIDATE.value,
                        candidate_count=len(cands),
                        candidates=(),
                        rank_info={"overflow": len(cands) > _MAX_NAIVE_CANDIDATES},
                        confidence=Confidence.LOW,
                    )
                )
        return output

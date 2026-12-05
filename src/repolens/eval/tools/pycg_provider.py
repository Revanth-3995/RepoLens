"""PyCG external-tool resolution provider (populated in Task G)."""

from __future__ import annotations

from repolens import __version__
from repolens.graph.ir import GraphIR
from repolens.resolve.base import ProviderOutput, ResolutionOptions, ResolutionProvider


class PyCGProvider(ResolutionProvider):
    """Wraps PyCG Python call graph tool as a RepoLens provider (method=external_tool)."""

    name = "pycg"
    version = __version__
    languages = ("python",)
    depends_on = ()

    def is_available(self) -> tuple[bool, str]:
        from repolens.eval.tools.pycg_wrapper import detect_pycg

        return detect_pycg()

    def resolve(self, graph: GraphIR, options: ResolutionOptions) -> ProviderOutput:
        from repolens.eval.tools.pycg_wrapper import run_pycg_provider

        return run_pycg_provider(graph, options)

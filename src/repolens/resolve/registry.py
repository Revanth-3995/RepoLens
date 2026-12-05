"""Provider registry and idempotent resolution runner (Task C3)."""

from __future__ import annotations

from pathlib import Path

from repolens.graph.enums import EdgeStatus
from repolens.graph.ids import compute_graph_hash
from repolens.graph.ir import EdgeRecord, EdgeResolutionRecord, GraphIR
from repolens.resolve.base import ProviderOutput, ResolutionOptions, ResolutionProvider
from repolens.resolve.naive_provider import NaiveNameProvider
from repolens.resolve.native_provider import NativeResolutionProvider
from repolens.store.sqlite_store import SQLiteStore


class ProviderRegistry:
    """Registry managing Tier-2 resolution providers and dependency order."""

    def __init__(self, providers: list[ResolutionProvider] | None = None) -> None:
        self._providers: dict[str, ResolutionProvider] = {}
        defaults: list[ResolutionProvider] = [
            NativeResolutionProvider(),
            NaiveNameProvider(),
        ]
        # Register PyCG provider lazily when imported
        try:
            from repolens.eval.tools.pycg_provider import PyCGProvider

            defaults.append(PyCGProvider())
        except Exception:
            pass

        for p in providers if providers is not None else defaults:
            self._providers[p.name] = p

    def get(self, name: str) -> ResolutionProvider:
        if name not in self._providers:
            raise KeyError(
                f"Unknown resolution provider '{name}'. Available: {sorted(self._providers)}"
            )
        return self._providers[name]

    def list_providers(self) -> list[dict[str, object]]:
        out: list[dict[str, object]] = []
        for name in sorted(self._providers):
            p = self._providers[name]
            avail, info = p.is_available()
            out.append(
                {
                    "name": p.name,
                    "version": p.version,
                    "languages": list(p.languages),
                    "depends_on": list(p.depends_on),
                    "available": avail,
                    "detail": info,
                }
            )
        return out

    def ordered(self, names: tuple[str, ...]) -> list[ResolutionProvider]:
        """Topologically sort requested providers respecting depends_on."""
        result: list[ResolutionProvider] = []
        visited: set[str] = set()

        def visit(n: str) -> None:
            if n in visited:
                return
            p = self.get(n)
            for dep in p.depends_on:
                if dep in names:
                    visit(dep)
            visited.add(n)
            result.append(p)

        for name in names:
            visit(name)
        return result


def resolve_graph_in_memory(
    graph: GraphIR,
    *,
    provider_names: tuple[str, ...] = ("native",),
    options: ResolutionOptions | None = None,
    registry: ProviderRegistry | None = None,
) -> tuple[GraphIR, list[ProviderOutput]]:
    """Run providers in fixed order on an in-memory GraphIR (pure & deterministic)."""
    reg = registry or ProviderRegistry()
    opts = options or ResolutionOptions()
    ordered_providers = reg.ordered(provider_names)

    outputs: list[ProviderOutput] = []
    all_resolutions: list[EdgeResolutionRecord] = list(graph.edge_resolutions)
    edge_map: dict[str, EdgeRecord] = {e.id: e for e in graph.edges}
    node_map = {n.id: n for n in graph.nodes}
    diag_map = {d.id: d for d in graph.diagnostics}

    primary_name = "native" if "native" in provider_names else provider_names[0]

    for idx, provider in enumerate(ordered_providers):
        avail, _ = provider.is_available()
        if not avail:
            continue
        out = provider.resolve(graph, opts)
        outputs.append(out)

        for n in out.new_nodes:
            node_map[n.id] = n
        for e in out.new_edges:
            edge_map[e.id] = e
        for d in out.new_diagnostics:
            diag_map[d.id] = d

        # Apply primary provider's answers onto graph.edges
        res_by_eid = {r.edge_id: r for r in out.resolutions}
        if provider.name == primary_name or (
            idx == 0 and primary_name not in [p.name for p in ordered_providers]
        ):
            for eid, res in res_by_eid.items():
                if eid in edge_map:
                    orig = edge_map[eid]
                    edge_map[eid] = EdgeRecord(
                        id=orig.id,
                        src=orig.src,
                        dst=res.dst,
                        kind=orig.kind,
                        status=res.status,
                        provenance=orig.provenance,
                        call_site=orig.call_site,
                        target_name=orig.target_name,
                        candidates=res.candidates,
                        ordinal=orig.ordinal,
                        method=res.method,
                        reason=res.reason,
                        candidate_count=res.candidate_count,
                        provider=res.provider,
                    )

        # Deduplicate/replace (edge_id, provider)
        existing_idx = {(r.edge_id, r.provider): i for i, r in enumerate(all_resolutions)}
        for r in out.resolutions:
            key = (r.edge_id, r.provider)
            if key in existing_idx:
                all_resolutions[existing_idx[key]] = r
            else:
                existing_idx[key] = len(all_resolutions)
                all_resolutions.append(r)

        # Keep in-memory graph updated for downstream dependent providers
        graph.nodes = sorted(node_map.values(), key=lambda x: x.id)
        graph.edges = sorted(edge_map.values(), key=lambda x: x.id)
        graph.diagnostics = sorted(
            diag_map.values(), key=lambda x: (x.file_path, x.reason_code, x.id)
        )
        graph.edge_resolutions = sorted(all_resolutions, key=lambda x: (x.edge_id, x.provider))

    # Recompute graph_hash after primary resolution overlay
    new_hash = compute_graph_hash(graph.nodes, graph.edges)
    from dataclasses import replace

    graph.snapshot = replace(graph.snapshot, graph_hash=new_hash)
    return (graph, outputs)


def resolve_database(
    db_path: Path,
    *,
    provider_names: tuple[str, ...] = ("native",),
    options: ResolutionOptions | None = None,
    snapshot_id: str | None = None,
    registry: ProviderRegistry | None = None,
) -> dict[str, object]:
    """Run resolution providers on an existing SQLite snapshot idempotently."""
    reg = registry or ProviderRegistry()
    opts = options or ResolutionOptions()
    primary_name = "native" if "native" in provider_names else provider_names[0]

    with SQLiteStore(db_path) as store:
        graph = store.load_graph(snapshot_id)
        sid = graph.snapshot.id
        _, outputs = resolve_graph_in_memory(
            graph, provider_names=provider_names, options=opts, registry=reg
        )
        for out in outputs:
            store.save_resolutions(
                sid,
                out.resolutions,
                update_primary_edges=(out.provider_name == primary_name),
                new_nodes=out.new_nodes,
                new_edges=out.new_edges,
                new_diagnostics=out.new_diagnostics,
            )
        # Update snapshot graph_hash
        with store.connection:
            store.connection.execute(
                "UPDATE snapshots SET graph_hash = ? WHERE id = ?",
                (graph.snapshot.graph_hash, sid),
            )

    counts = {"resolved": 0, "ambiguous": 0, "unresolved": 0, "dynamic": 0}
    for e in graph.edges:
        counts[e.status.value] = counts.get(e.status.value, 0) + 1
    return {
        "snapshot_id": sid,
        "providers": [o.provider_name for o in outputs],
        "graph_hash": graph.snapshot.graph_hash,
        "edge_status_counts": counts,
    }


def _check_resolved_invariant(res: EdgeResolutionRecord) -> bool:
    if res.status == EdgeStatus.RESOLVED:
        return res.dst is not None
    return True

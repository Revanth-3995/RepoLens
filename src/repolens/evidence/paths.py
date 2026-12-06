"""Bounded deterministic path search for evidence bundles (O17, Task A3)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from repolens.graph.enums import Confidence, EdgeKind, EdgeStatus
from repolens.graph.ir import EdgeRecord, EdgeResolutionRecord, GraphIR, NodeRecord

ALLOWED_EVIDENCE_KINDS: frozenset[EdgeKind] = frozenset(
    {
        EdgeKind.CALLS,
        EdgeKind.REFERENCES,
        EdgeKind.INHERITS,
        EdgeKind.IMPLEMENTS,
        EdgeKind.TESTS,
        EdgeKind.IMPORTS,
    }
)

# Deterministic branching cap per node to prevent explosion on hub nodes
MAX_NEIGHBORS_PER_NODE = 64
MAX_COLLECTED_PATHS = 64

_CONF_RANK = {
    Confidence.HIGH: 2,
    Confidence.MEDIUM: 1,
    Confidence.LOW: 0,
}

_HIGH_METHODS = frozenset(
    {
        "local_binding",
        "qualified_name",
        "import_binding",
        "self_this_member",
        "constructor",
        "tests_by_call",
    }
)
_MED_METHODS = frozenset(
    {
        "same_package",
        "inherited_member",
        "same_header_decl",
        "tests_by_import",
        "structural_method_set",
    }
)


def resolve_edge_confidence(
    edge: EdgeRecord,
    res_by_edge: dict[str, EdgeResolutionRecord] | None = None,
) -> Confidence:
    """Return Confidence enum from EdgeResolutionRecord if recorded, else method heuristic."""
    if res_by_edge and edge.id in res_by_edge:
        return res_by_edge[edge.id].confidence
    m = (edge.method or "").lower()
    if m in _HIGH_METHODS:
        return Confidence.HIGH
    if m in _MED_METHODS:
        return Confidence.MEDIUM
    return Confidence.LOW


@dataclass(frozen=True, slots=True)
class PathStep:
    """One traversed edge along an evidence path, retaining true source->dst direction."""

    edge: EdgeRecord
    step_from: str
    step_to: str
    direction: str  # "forward" (step_from == edge.src) or "reverse" (step_from == edge.dst)
    confidence: Confidence = Confidence.LOW


def _edge_confidence_rank(conf: Confidence) -> int:
    return _CONF_RANK.get(conf, 0)


def _path_sort_key(steps: tuple[PathStep, ...]) -> tuple[int, int, int, tuple[str, ...]]:
    """O17 ordering: fewest hops, most HIGH edges, fewest MED/LOW edges, lexicographic edge IDs."""
    high_cnt = sum(1 for st in steps if st.confidence == Confidence.HIGH)
    non_high_cnt = len(steps) - high_cnt
    edge_ids = tuple(st.edge.id for st in steps)
    return (len(steps), -high_cnt, non_high_cnt, edge_ids)


def _build_undirected_adj(
    graph: GraphIR,
    *,
    res_by_edge: dict[str, EdgeResolutionRecord],
    allow_ambiguous: bool,
    max_ambig_candidates: int = 3,
) -> dict[str, list[tuple[str, EdgeRecord, str, Confidence]]]:
    """Build deterministic undirected neighbor list `(nbr_node_id, edge, direction, conf)`."""
    adj: dict[str, list[tuple[str, EdgeRecord, str, Confidence]]] = {}
    for e in graph.edges:
        if e.kind not in ALLOWED_EVIDENCE_KINDS:
            continue
        if e.status == EdgeStatus.RESOLVED and e.dst is not None:
            targets = [e.dst]
        elif (
            allow_ambiguous
            and e.status == EdgeStatus.AMBIGUOUS
            and e.candidates
            and len(e.candidates) <= max_ambig_candidates
        ):
            targets = list(e.candidates)
        else:
            continue

        conf = resolve_edge_confidence(e, res_by_edge)
        for tgt in targets:
            if not tgt or tgt == e.src:
                continue
            adj.setdefault(e.src, []).append((tgt, e, "forward", conf))
            adj.setdefault(tgt, []).append((e.src, e, "reverse", conf))

    for nid in adj:
        adj[nid].sort(key=lambda item: (-_edge_confidence_rank(item[3]), item[1].id, item[0]))
        if len(adj[nid]) > MAX_NEIGHBORS_PER_NODE:
            adj[nid] = adj[nid][:MAX_NEIGHBORS_PER_NODE]
    return adj


def _search_paths(
    seed_ids: list[str],
    target_node_id: str,
    adj: dict[str, list[tuple[str, EdgeRecord, str, Confidence]]],
    *,
    max_hops: int = 3,
    max_results: int = 4,
) -> list[tuple[PathStep, ...]]:
    """Cycle-safe bounded BFS up to 3 hops, keeping best `max_results` unique edge paths."""
    if not seed_ids or target_node_id in seed_ids:
        return []

    found: list[tuple[PathStep, ...]] = []
    frontier: list[tuple[str, tuple[PathStep, ...], frozenset[str]]] = [
        (sid, (), frozenset({sid})) for sid in seed_ids if sid != target_node_id
    ]
    for _depth in range(1, max_hops + 1):
        next_frontier: list[tuple[str, tuple[PathStep, ...], frozenset[str]]] = []
        for cur, path_steps, visited in frontier:
            for nbr, edge, direction, conf in adj.get(cur, ()):
                if nbr in visited:
                    continue
                step = PathStep(
                    edge=edge, step_from=cur, step_to=nbr, direction=direction, confidence=conf
                )
                new_steps = path_steps + (step,)
                if nbr == target_node_id:
                    found.append(new_steps)
                    if len(found) >= MAX_COLLECTED_PATHS:
                        break
                elif _depth < max_hops:
                    next_frontier.append((nbr, new_steps, visited | {nbr}))
            if len(found) >= MAX_COLLECTED_PATHS:
                break
        if found and len(found) >= max_results:
            break
        frontier = next_frontier

    unique_by_ids: dict[tuple[str, ...], tuple[PathStep, ...]] = {}
    for steps in found:
        key = tuple(st.edge.id for st in steps)
        if key not in unique_by_ids:
            unique_by_ids[key] = steps
    ordered = sorted(unique_by_ids.values(), key=_path_sort_key)
    return ordered[:max_results]


_ADJ_CACHE: dict[
    tuple[int, str, int, bool], dict[str, list[tuple[str, EdgeRecord, str, Confidence]]]
] = {}


def _get_cached_adj(
    graph: GraphIR,
    *,
    allow_ambiguous: bool,
) -> dict[str, list[tuple[str, EdgeRecord, str, Confidence]]]:
    key = (id(graph), graph.snapshot.graph_hash, len(graph.edges), allow_ambiguous)
    cached = _ADJ_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_ADJ_CACHE) >= 16:
        _ADJ_CACHE.clear()
    res_by_edge = {er.edge_id: er for er in graph.edge_resolutions}
    adj = _build_undirected_adj(
        graph,
        res_by_edge=res_by_edge,
        allow_ambiguous=allow_ambiguous,
        max_ambig_candidates=3 if allow_ambiguous else 1,
    )
    _ADJ_CACHE[key] = adj
    return adj


def find_evidence_paths(
    graph: GraphIR,
    *,
    seed_node_ids: list[str],
    target_node_id: str,
    max_hops: int = 3,
    max_alternatives: int = 3,
) -> dict[str, Any]:
    """Find O17 Tier-1 (`resolved`) or fallback Tier-2 (`possible`) paths from top-10 B2 seeds."""
    other_seeds = [s for s in seed_node_ids if s != target_node_id]
    adj_t1 = _get_cached_adj(graph, allow_ambiguous=False)
    t1_paths = _search_paths(
        other_seeds,
        target_node_id,
        adj_t1,
        max_hops=max_hops,
        max_results=1 + max_alternatives,
    )
    if t1_paths:
        return {
            "path_tier": "resolved",
            "selected_path": t1_paths[0],
            "alternative_paths": t1_paths[1 : 1 + max_alternatives],
        }

    adj_t2 = _get_cached_adj(graph, allow_ambiguous=True)
    t2_paths = _search_paths(
        other_seeds,
        target_node_id,
        adj_t2,
        max_hops=max_hops,
        max_results=1,
    )
    if t2_paths:
        return {
            "path_tier": "possible",
            "selected_path": t2_paths[0],
            "alternative_paths": [],
        }

    return {
        "path_tier": "none",
        "selected_path": (),
        "alternative_paths": [],
    }


def node_display_label(node_id: str | None, nodes_by_id: dict[str, NodeRecord]) -> str:
    """Return human-readable qualified symbol or file name for a GraphIR node ID."""
    if node_id is None:
        return "<unresolved>"
    nd = nodes_by_id.get(node_id)
    if nd is None:
        return node_id
    return nd.qualified_name or nd.name or nd.id

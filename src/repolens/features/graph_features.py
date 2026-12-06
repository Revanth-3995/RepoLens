"""Pure typed-graph feature computation (x_G: G1-G14) isolated from AST/metric/path data.

Strict invariant (O23): NO imports or accesses to `loc`, `cyclomatic`, `CONTAINS`, or `file_path`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

_CORE_SEMANTIC_KINDS = frozenset({"calls", "references", "inherits", "implements"})
_TYPED_DEG_KINDS = frozenset({"inherits", "implements", "references"})


@dataclass(frozen=True, slots=True)
class GraphFeatureEdge:
    """Minimal topology projection excluding AST metrics, paths, and containment edges."""

    src_idx: int | None
    dst_idx: int | None
    cand_idxs: tuple[int, ...]
    kind: str
    status: str
    candidate_count: int


def _bfs_min_dist(
    adj_list: list[list[int]],
    starts: list[int],
    *,
    max_hops: int = 3,
) -> dict[int, int]:
    if not starts:
        return {}
    dist: dict[int, int] = {}
    q: deque[int] = deque()
    for s in starts:
        if s not in dist:
            dist[s] = 0
            q.append(s)
    while q:
        u = q.popleft()
        d = dist[u]
        if d >= max_hops:
            continue
        nd = d + 1
        for v in adj_list[u]:
            if v not in dist:
                dist[v] = nd
                q.append(v)
    return dist


def compute_graph_features_for_candidates(
    *,
    num_docs: int,
    edges: list[GraphFeatureEdge],
    seeds: list[int],
    ppr_scores: list[float],
    unresolved_out_calls: list[int],
    dynamic_out_calls: list[int],
    resolved_out_calls: list[int],
    ambiguous_out_calls: list[int],
    candidate_indices: list[int],
    k_max: int = 3,
    path_cap: int = 50,
) -> tuple[dict[int, dict[str, float]], dict[int, bool]]:
    """Compute exact G1-G14 typed-graph features for each candidate doc index."""
    if num_docs == 0 or not candidate_indices:
        return ({c: {} for c in candidate_indices}, {})

    cap_dist = float(k_max + 1)
    cand_set = set(candidate_indices)
    seed_set = set(seeds)

    # Adjacencies cleanly separated by strict O23 edge semantics
    res_core_undir: list[list[int]] = [[] for _ in range(num_docs)]
    res_core_fwd: list[list[int]] = [[] for _ in range(num_docs)]
    res_core_rev: list[list[int]] = [[] for _ in range(num_docs)]
    # Active (resolved=1 + ambiguous=0) forward & reverse over core semantic kinds for G11/G13
    path_fwd: list[list[tuple[int, int]]] = [[] for _ in range(num_docs)]
    path_rev: list[list[int]] = [[] for _ in range(num_docs)]

    res_in_deg = [0] * num_docs
    res_out_deg = [0] * num_docs
    wt_in_deg = [0.0] * num_docs
    wt_out_deg = [0.0] * num_docs
    typed_deg = [0] * num_docs
    tests_in_deg = [0] * num_docs

    for e in edges:
        u = e.src_idx
        v = e.dst_idx
        kind = e.kind
        status = e.status
        c_cnt = max(1, int(e.candidate_count))

        if status == "resolved" and u is not None and v is not None:
            res_out_deg[u] += 1
            res_in_deg[v] += 1
            wt_out_deg[u] += 1.0
            wt_in_deg[v] += 1.0
            if kind in _TYPED_DEG_KINDS:
                typed_deg[u] += 1
                typed_deg[v] += 1
            if kind == "tests":
                tests_in_deg[v] += 1
            if kind in _CORE_SEMANTIC_KINDS and u != v:
                res_core_undir[u].append(v)
                res_core_undir[v].append(u)
                res_core_fwd[u].append(v)
                res_core_rev[v].append(u)
                path_fwd[u].append((v, 1))
                path_rev[v].append(u)

        elif status == "ambiguous" and u is not None and e.cand_idxs:
            inv_c = 1.0 / float(max(c_cnt, len(e.cand_idxs)))
            wt_out_deg[u] += 1.0
            if kind in _TYPED_DEG_KINDS:
                typed_deg[u] += 1
            for cv in e.cand_idxs:
                wt_in_deg[cv] += inv_c
                if kind in _TYPED_DEG_KINDS:
                    typed_deg[cv] += 1
                if kind in _CORE_SEMANTIC_KINDS and u != cv:
                    path_fwd[u].append((cv, 0))
                    path_rev[cv].append(u)

    # Sort adjacency neighbors deterministically
    for i in range(num_docs):
        if len(path_fwd[i]) > 1:
            path_fwd[i].sort(key=lambda pair: (pair[0], -pair[1]))

    # G1, G2, G3 distances
    g1_dists = _bfs_min_dist(res_core_undir, seeds, max_hops=k_max)
    g2_dists = _bfs_min_dist(res_core_fwd, seeds, max_hops=k_max)
    g3_dists = _bfs_min_dist(res_core_rev, seeds, max_hops=k_max)

    # G10 distinct seeds within <= k_max undirected resolved hops for each candidate
    g10_counts: dict[int, int] = {c: 0 for c in cand_set}
    if seeds:
        for s in seeds:
            reach_s = _bfs_min_dist(res_core_undir, [s], max_hops=k_max)
            for c in cand_set:
                if c in reach_s:
                    g10_counts[c] += 1

    # G11 (simple paths <= k_max, cap 50) & G13 (best shortest, then most-resolved fraction)
    # Reverse reachability pruning from `cand_set` keeps traversal strictly local to candidate targets.
    rev_reach_dists = _bfs_min_dist(path_rev, sorted(cand_set), max_hops=k_max)
    can_reach_cands = set(rev_reach_dists.keys())

    simple_path_cnt: dict[int, int] = {c: 0 for c in cand_set}
    paths_capped: dict[int, bool] = {c: False for c in cand_set}
    # Best tuple per candidate: (len, -resolved_cnt)
    best_path_stats: dict[int, tuple[int, int]] = {}

    if seeds:
        for s in seeds:
            if s not in can_reach_cands:
                continue
            visited = {s}

            def _dfs(
                u: int,
                depth: int,
                res_cnt: int,
                *,
                _vis: set[int] = visited,
            ) -> None:
                if depth > 0 and u in cand_set:
                    cnt = simple_path_cnt[u]
                    if cnt < path_cap:
                        simple_path_cnt[u] = cnt + 1
                    else:
                        paths_capped[u] = True
                    cand_key = (depth, -res_cnt)
                    prev_best = best_path_stats.get(u)
                    if prev_best is None or cand_key < prev_best:
                        best_path_stats[u] = cand_key
                if depth >= k_max:
                    return
                for v, is_res in path_fwd[u]:
                    if v in _vis or v not in can_reach_cands:
                        continue
                    # Distance check: avoid useless branches that exceed remaining hops to any cand
                    rem_h = k_max - (depth + 1)
                    if rev_reach_dists.get(v, k_max + 1) > rem_h:
                        continue
                    _vis.add(v)
                    _dfs(v, depth + 1, res_cnt + is_res)
                    _vis.remove(v)

            _dfs(s, 0, 0)

    out_feats: dict[int, dict[str, float]] = {}
    for c in candidate_indices:
        tot_out_calls = (
            resolved_out_calls[c]
            + ambiguous_out_calls[c]
            + unresolved_out_calls[c]
            + dynamic_out_calls[c]
        )
        unres_dyn_frac = (
            float(unresolved_out_calls[c] + dynamic_out_calls[c]) / float(tot_out_calls)
            if tot_out_calls > 0
            else 0.0
        )
        if c in seed_set:
            g13_val = 1.0
        elif c in best_path_stats:
            b_len, neg_b_res = best_path_stats[c]
            g13_val = float(-neg_b_res) / float(b_len) if b_len > 0 else 0.0
        else:
            g13_val = 0.0

        out_feats[c] = {
            "undir_seed_dist": float(g1_dists[c]) if c in g1_dists else cap_dist,
            "dir_seed_to_cand_dist": float(g2_dists[c]) if c in g2_dists else cap_dist,
            "dir_cand_to_seed_dist": float(g3_dists[c]) if c in g3_dists else cap_dist,
            "resolved_in_degree": float(res_in_deg[c]),
            "resolved_out_degree": float(res_out_deg[c]),
            "weighted_in_degree": float(wt_in_deg[c]),
            "weighted_out_degree": float(wt_out_deg[c]),
            "typed_degree": float(typed_deg[c]),
            "unresolved_dyn_out_frac": float(unres_dyn_frac),
            "seeds_within_k_hops": float(g10_counts.get(c, 0)),
            "simple_paths_from_seeds": float(simple_path_cnt.get(c, 0)),
            "graph_b4_ppr_score": float(ppr_scores[c]) if ppr_scores else 0.0,
            "best_path_resolved_frac": float(g13_val),
            "tests_in_degree": float(tests_in_deg[c]),
        }

    return out_feats, paths_capped

"""Fast, label-free 41-feature extractor over candidate pools (Task B)."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import deque
from pathlib import Path
from typing import Any

from repolens.features.schema import (
    FEATURE_NAMES,
    FEATURE_VERSION,
    NORM_FEATURE_NAMES,
    feature_schema_hash,
)
from repolens.graph.enums import EdgeKind, Visibility
from repolens.graph.ir import FunctionMetricsRecord, GraphIR, NodeRecord
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, PoolConfig, build_candidate_pool
from repolens.retrieve.systems import (
    FunctionGraphAdj,
    _max_norm_dict,
    _max_norm_list,
    score_b4a_aider_file_ppr,
)


def _min_max_norm_column(values: list[float]) -> list[float]:
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    if hi <= lo:
        return [0.0] * len(values)
    span = hi - lo
    return [(v - lo) / span for v in values]


def _bfs_seed_distances(
    adj: FunctionGraphAdj,
    seeds: list[int],
    *,
    max_hops: int = 3,
) -> dict[int, int]:
    """Bounded unweighted BFS over undirected graph from top seeds cleanly."""
    dist: dict[int, int] = {}
    q: deque[int] = deque()
    for s in seeds:
        dist[s] = 0
        q.append(s)
    while q:
        u = q.popleft()
        d = dist[u]
        if d >= max_hops:
            continue
        nd = d + 1
        for v, _w in adj.undir_adj[u]:
            if v not in dist:
                dist[v] = nd
                q.append(v)
    return dist


def extract_query_candidate_features(
    graph: GraphIR,
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    *,
    query_id: str,
    query_text: str,
    candidate_indices: list[int] | None = None,
    pool_config: PoolConfig = DEFAULT_POOL_CONFIG,
    dense_index: Any | None = None,
    metric_by_node: dict[str, FunctionMetricsRecord] | None = None,
    node_by_id: dict[str, NodeRecord] | None = None,
) -> list[dict[str, Any]]:
    """Extract all 41 frozen raw + per-query min-max normalised features cleanly.

    Strictly forbids any label/qrel inputs so feature computation is 100% invariant to labels.
    """
    if not index.docs:
        return []

    nodes_map = node_by_id if node_by_id is not None else {n.id: n for n in graph.nodes}
    metrics_map = (
        metric_by_node
        if metric_by_node is not None
        else {m.node_id: m for m in graph.function_metrics}
    )

    dense_scores: dict[int, float] | None = None
    if dense_index is not None:
        dense_scores = dense_index.score_query(query_text)

    if candidate_indices is None:
        cands = build_candidate_pool(
            index, adj, query_text, config=pool_config, dense_scores=dense_scores
        )
    else:
        cands = list(candidate_indices)

    if not cands:
        return []

    q_toks, q_counts, q_exact = index.tokenize_query(query_text)
    q_unique = set(q_counts.keys())
    n_q_unique = max(1, len(q_unique))
    n_q_exact = max(1, len(q_exact))
    q_low = query_text.strip().lower()

    # Precompute query-wide retrieval scores in O(postings)
    b2_raw, _ = index.score_b2_bm25f(query_text, q_counts=q_counts)
    b2_norm = _max_norm_dict(b2_raw)
    b1_raw = index.score_b1_bm25(query_text, q_counts=q_counts)
    b0_raw = index.score_b0_exact(query_text, q_exact=q_exact)
    b4a_raw = score_b4a_aider_file_ppr(index, adj, query_text)

    c1_map = index.score_single_field_bm25("identifier", q_counts)
    c2_map = index.score_single_field_bm25("docstring", q_counts)
    c3_map = index.score_single_field_bm25("filepath", q_counts)
    c4_map = index.score_single_field_bm25("body", q_counts)

    # Ranking & seed sets strictly sorted by (-score, node_id)
    b2_ranked = sorted(
        ((idx, sc) for idx, sc in b2_raw.items() if sc > 0.0),
        key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
    )
    b2_rank_map = {idx: rk for rk, (idx, _sc) in enumerate(b2_ranked)}
    top10_seeds = [idx for idx, _ in b2_ranked[:10]]
    top20_set = {idx for idx, _ in b2_ranked[:20]}

    # PPR + global PageRank + BFS hop distance
    global_pr = adj.pagerank(None, alpha=0.85)
    pers = {idx: b2_norm[idx] for idx, _ in b2_ranked[:20] if b2_norm.get(idx, 0.0) > 0.0}
    ppr_raw = _max_norm_list(adj.pagerank(pers or None, alpha=0.85))
    seed_dists = _bfs_seed_distances(adj, top10_seeds, max_hops=3)

    # Per-field matched term counts for candidates in O(|q| * |postings| intersected with cand_set)
    cand_set = set(cands)
    flat_matched_cnt: dict[int, int] = {}
    field_matched_cnt: dict[str, dict[int, int]] = {
        "identifier": {},
        "docstring": {},
        "filepath": {},
    }
    for term in q_unique:
        for d_i, _ in index.flat_postings.get(term, ()):
            if d_i in cand_set:
                flat_matched_cnt[d_i] = flat_matched_cnt.get(d_i, 0) + 1
        for fname in ("identifier", "docstring", "filepath"):
            for d_i, _ in index.field_postings[fname].get(term, ()):
                if d_i in cand_set:
                    field_matched_cnt[fname][d_i] = field_matched_cnt[fname].get(d_i, 0) + 1

    # Cache per-file and per-class B2 summary statistics cleanly
    file_b2_stats: dict[str, tuple[float, float, float]] = {}
    class_b2_max_cache: dict[str, float] = {}

    raw_rows: list[dict[str, float]] = []
    meta_rows: list[dict[str, Any]] = []
    n_docs = max(1, len(index.docs))

    for rank_in_pool, u in enumerate(cands, start=1):
        doc = index.docs[u]
        nd = nodes_map.get(doc.node_id)
        fm = metrics_map.get(doc.node_id)

        fid = adj.doc_file_id[u]
        cid = adj.doc_class_id[u]
        if fid and fid not in file_b2_stats:
            f_docs = adj.file_to_docs.get(fid, ())
            if f_docs:
                vals = [b2_norm.get(di, 0.0) for di in f_docs]
                t_ratio = sum(1 for di in f_docs if index.docs[di].is_test) / len(f_docs)
                file_b2_stats[fid] = (sum(vals) / len(vals), max(vals), t_ratio)
            else:
                file_b2_stats[fid] = (0.0, 0.0, 0.0)
        f_mean, f_max, f_test_ratio = file_b2_stats.get(fid, (0.0, 0.0, 0.0))

        if cid and cid not in class_b2_max_cache:
            c_docs = adj.class_to_docs.get(cid, ())
            class_b2_max_cache[cid] = max((b2_norm.get(di, 0.0) for di in c_docs), default=0.0)
        c_max = class_b2_max_cache.get(cid, 0.0)

        # 1-hop neighbor statistics
        nbrs = adj.undir_adj[u]
        if nbrs:
            nbr_b2 = [b2_norm.get(v, 0.0) for v, _ in nbrs]
            nbr_mean = sum(nbr_b2) / len(nbr_b2)
            nbr_max = max(nbr_b2)
        else:
            nbr_mean = 0.0
            nbr_max = 0.0

        in_top20 = sum(1 for v in adj.in_neighbors[u] if v in top20_set)
        out_top20 = sum(1 for v in adj.out_neighbors[u] if v in top20_set)

        in_k = adj.in_counts_by_kind[u]
        out_k = adj.out_counts_by_kind[u]
        inh_imp = (
            in_k.get(EdgeKind.INHERITS.value, 0)
            + out_k.get(EdgeKind.INHERITS.value, 0)
            + in_k.get(EdgeKind.IMPLEMENTS.value, 0)
            + out_k.get(EdgeKind.IMPLEMENTS.value, 0)
        )

        fidx = adj.file_idx_by_id.get(fid)
        file_imp_deg = len(adj.file_adj[fidx]) if fidx is not None else 0

        loc_val = fm.loc_code if fm is not None else max(1, doc.end_line - doc.start_line + 1)
        cyc_val = fm.cyclomatic if fm is not None else 0
        exact_hit = (
            1.0
            if (
                (len(doc.name) >= 2 and doc.name.lower() in q_low)
                or (len(doc.qualified_name) >= 2 and doc.qualified_name.lower() in q_low)
            )
            else 0.0
        )

        feats = {
            "b2_bm25f_score": float(b2_raw.get(u, 0.0)),
            "b2_bm25f_norm": float(b2_norm.get(u, 0.0)),
            "b1_bm25_score": float(b1_raw.get(u, 0.0)),
            "b0_exact_score": float(b0_raw.get(u, 0.0)),
            "dense_cosine": float(dense_scores.get(u, 0.0)) if dense_scores else 0.0,
            "b4a_aider_file_ppr": float(b4a_raw.get(u, 0.0)),
            "query_term_coverage": flat_matched_cnt.get(u, 0) / n_q_unique,
            "query_id_exact_overlap": (
                len(q_exact & index.doc_exact_idents[u]) / n_q_exact if q_exact else 0.0
            ),
            "field_bm25_identifier": float(c1_map.get(u, 0.0)),
            "field_bm25_docstring": float(c2_map.get(u, 0.0)),
            "field_bm25_filepath": float(c3_map.get(u, 0.0)),
            "field_bm25_body": float(c4_map.get(u, 0.0)),
            "id_term_coverage": field_matched_cnt["identifier"].get(u, 0) / n_q_unique,
            "path_term_coverage": field_matched_cnt["filepath"].get(u, 0) / n_q_unique,
            "doc_term_coverage": field_matched_cnt["docstring"].get(u, 0) / n_q_unique,
            "has_docstring": 1.0 if doc.docstring.strip() else 0.0,
            "is_public_visibility": (
                1.0 if (nd is not None and nd.visibility == Visibility.PUBLIC) else 0.0
            ),
            "is_test_func": 1.0 if doc.is_test else 0.0,
            "func_loc_code": math.log1p(max(0, loc_val)),
            "exact_name_or_qname_hit": exact_hit,
            "graph_in_degree_calls": float(in_k.get(EdgeKind.CALLS.value, 0)),
            "graph_out_degree_calls": float(out_k.get(EdgeKind.CALLS.value, 0)),
            "graph_in_degree_total": float(sum(in_k.values())),
            "graph_out_degree_total": float(sum(out_k.values())),
            "graph_global_pagerank": float(global_pr[u] * n_docs) if global_pr else 0.0,
            "graph_b4_ppr_score": float(ppr_raw[u]) if ppr_raw else 0.0,
            "graph_seed_min_hops": (1.0 / (1.0 + seed_dists[u])) if u in seed_dists else 0.0,
            "graph_nbr_mean_bm25f": float(nbr_mean),
            "graph_nbr_max_bm25f": float(nbr_max),
            "graph_in_calls_from_top20": float(in_top20),
            "graph_out_calls_to_top20": float(out_top20),
            "graph_has_inherits_or_implements": float(inh_imp),
            "func_cyclomatic_complexity": math.log1p(max(0, cyc_val)),
            "graph_unresolved_or_dyn_out": math.log1p(
                adj.unresolved_out_calls[u] + adj.dynamic_out_calls[u]
            ),
            "repo_file_func_count": math.log1p(len(adj.file_to_docs.get(fid, ()))),
            "repo_file_b2_mean": float(f_mean),
            "repo_file_b2_max": float(f_max),
            "repo_class_b2_max": float(c_max),
            "repo_file_is_test_ratio": float(f_test_ratio),
            "repo_file_import_degree": math.log1p(file_imp_deg),
            "repo_b2_rank_recip": (1.0 / (1.0 + b2_rank_map[u])) if u in b2_rank_map else 0.0,
        }
        raw_rows.append(feats)
        meta_rows.append(
            {
                "query_id": query_id,
                "doc_id": doc.doc_id,
                "node_id": doc.node_id,
                "repo": doc.repo_name,
                "language": doc.language,
                "edge_view": adj.edge_view,
                "pool_rank": rank_in_pool,
            }
        )

    # Per-query min-max normalisation across the pool cleanly
    norm_cols: dict[str, list[float]] = {
        fname: _min_max_norm_column([r[fname] for r in raw_rows]) for fname in FEATURE_NAMES
    }

    combined_rows: list[dict[str, Any]] = []
    for i, meta in enumerate(meta_rows):
        row = dict(meta)
        for fname in FEATURE_NAMES:
            row[fname] = round(raw_rows[i][fname], 8)
        for fname, norm_name in zip(FEATURE_NAMES, NORM_FEATURE_NAMES, strict=True):
            row[norm_name] = round(norm_cols[fname][i], 8)
        combined_rows.append(row)

    return combined_rows


def write_feature_table(
    rows: list[dict[str, Any]],
    out_path: Path,
    *,
    snapshot_id: str = "",
    edge_view: str = "native",
    pool_hash: str = "",
) -> dict[str, Any]:
    """Write extracted feature rows (CSV or Parquet) + companion JSON manifest cleanly."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    meta_cols = ["query_id", "doc_id", "node_id", "repo", "language", "edge_view", "pool_rank"]
    all_cols = meta_cols + list(FEATURE_NAMES) + list(NORM_FEATURE_NAMES)

    ordered = sorted(
        rows, key=lambda r: (str(r["query_id"]), int(r["pool_rank"]), str(r["doc_id"]))
    )
    if out_path.suffix.lower() == ".parquet":
        try:
            import pyarrow as pa  # type: ignore[import-not-found]
            import pyarrow.parquet as pq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Parquet output requested cleanly but `pyarrow` is not installed; "
                "use `.csv` or install pyarrow."
            ) from exc
        table = pa.Table.from_pylist(ordered)
        pq.write_table(table, out_path)
    else:
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=all_cols)
            writer.writeheader()
            writer.writerows(ordered)

    file_sha = hashlib.sha256(out_path.read_bytes()).hexdigest()
    manifest = {
        "feature_version": FEATURE_VERSION,
        "feature_schema_hash": feature_schema_hash(),
        "pool_hash": pool_hash,
        "snapshot_id": snapshot_id,
        "edge_view": edge_view,
        "query_count": len({r["query_id"] for r in ordered}),
        "row_count": len(ordered),
        "columns": all_cols,
        "output_path": str(out_path),
        "output_sha256": file_sha,
    }
    manifest_path = out_path.with_suffix(".manifest.json")
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return manifest

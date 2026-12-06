"""Fast, label-free 41-feature extractor over candidate pools (O23 v1.0.2)."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import deque
from pathlib import Path
from typing import Any

from repolens.features.graph_features import (
    GraphFeatureEdge,
    compute_graph_features_for_candidates,
)
from repolens.features.lexical import compute_lexical_context, lexical_features_for_doc
from repolens.features.schema import (
    EXPLORATORY_FILE_PPR_FEATURE,
    FEATURE_NAMES,
    FEATURE_VERSION,
    NORM_FEATURE_NAMES,
    feature_schema_hash,
)
from repolens.graph.enums import EdgeKind, EdgeStatus, Visibility
from repolens.graph.ir import FunctionMetricsRecord, GraphIR, NodeRecord
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, PoolConfig, build_candidate_pool
from repolens.retrieve.systems import (
    FunctionGraphAdj,
    _max_norm_list,
    score_b4a_aider_file_ppr,
)

_VISIBILITY_ORDINAL: dict[Visibility, float] = {
    Visibility.UNKNOWN: 0.0,
    Visibility.PRIVATE: 1.0,
    Visibility.INTERNAL: 2.0,
    Visibility.PACKAGE: 3.0,
    Visibility.PROTECTED: 4.0,
    Visibility.PUBLIC: 5.0,
}

_R3_DIR_DIST_CAP = 10.0
_R6_IMPORT_DIST_CAP = 6.0


def _min_max_norm_column(values: list[float]) -> list[float]:
    if not values:
        return []
    lo = min(values)
    hi = max(values)
    if hi <= lo:
        return [0.0] * len(values)
    span = hi - lo
    return [(v - lo) / span for v in values]


def _dir_tree_distance(path_a: str, path_b: str) -> float:
    parts_a = list(Path(path_a.replace("\\", "/")).parent.parts)
    parts_b = list(Path(path_b.replace("\\", "/")).parent.parts)
    parts_a = [p for p in parts_a if p not in ("", ".")]
    parts_b = [p for p in parts_b if p not in ("", ".")]
    lcp = 0
    for pa, pb in zip(parts_a, parts_b, strict=False):
        if pa != pb:
            break
        lcp += 1
    dist = (len(parts_a) - lcp) + (len(parts_b) - lcp)
    return float(min(int(_R3_DIR_DIST_CAP), dist))


def _resolved_import_file_distances(
    graph: GraphIR,
    nodes_map: dict[str, NodeRecord],
    start_fid: str,
    *,
    max_hops: int = 5,
) -> dict[str, int]:
    """Compute undirected BFS hop distances over resolved IMPORTS edges between files/modules."""
    if not start_fid:
        return {}
    file_adj: dict[str, list[str]] = {}
    for e in graph.edges:
        if e.kind != EdgeKind.IMPORTS or e.status != EdgeStatus.RESOLVED or e.dst is None:
            continue
        sn = nodes_map.get(e.src)
        dn = nodes_map.get(e.dst)
        fa = sn.file_id if sn else None
        fb = dn.file_id if dn else None
        if fa and fb and fa != fb:
            file_adj.setdefault(fa, []).append(fb)
            file_adj.setdefault(fb, []).append(fa)

    dist: dict[str, int] = {start_fid: 0}
    q: deque[str] = deque([start_fid])
    while q:
        u = q.popleft()
        d = dist[u]
        if d >= max_hops:
            continue
        for v in file_adj.get(u, ()):
            if v not in dist:
                dist[v] = d + 1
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
    include_file_ppr: bool = False,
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

    lex_ctx = compute_lexical_context(
        index,
        query_text=query_text,
        candidate_indices=cands,
        dense_scores=dense_scores,
    )
    b2_raw: dict[int, float] = lex_ctx["b2_raw"]
    b2_norm = _max_norm_list([b2_raw.get(i, 0.0) for i in range(len(index.docs))])
    bm25_name_map: dict[int, float] = lex_ctx["bm25_name"]

    # Optional exploratory X8 file-level PPR (excluded from frozen 41 features per O16)
    file_ppr_raw = score_b4a_aider_file_ppr(index, adj, query_text) if include_file_ppr else {}

    # Ranking & seed sets strictly sorted by (-score, node_id)
    b2_ranked = sorted(
        ((idx, sc) for idx, sc in b2_raw.items() if sc > 0.0),
        key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
    )
    top10_seeds = [idx for idx, _ in b2_ranked[:10]]
    best_seed = top10_seeds[0] if top10_seeds else None

    # B4 Personalized PageRank (G12) matching score_b4_ppr exactly
    pers = {idx: b2_norm[idx] for idx, _ in b2_ranked[:20] if b2_norm[idx] > 0.0}
    ppr_raw = _max_norm_list(adj.pagerank(pers, alpha=0.85)) if pers else [0.0] * len(index.docs)

    # Project graph edges cleanly into pure GraphFeatureEdge structs (no CONTAINS, no metrics, no paths)
    # Also accumulate linked TESTS sources per candidate for R7 and all-call status counts for G9.
    n_docs = len(index.docs)
    proj_edges: list[GraphFeatureEdge] = []
    res_calls_out = [0] * n_docs
    amb_calls_out = [0] * n_docs
    unres_calls_out = [0] * n_docs
    dyn_calls_out = [0] * n_docs
    linked_tests_by_doc: dict[int, list[int]] = {}

    # Class method map to propagate class-level INHERITS/IMPLEMENTS onto overriding methods
    class_methods: dict[str, dict[str, list[int]]] = {}
    for d_i, doc in enumerate(index.docs):
        cid_d = adj.doc_class_id[d_i]
        if cid_d:
            class_methods.setdefault(cid_d, {}).setdefault(doc.name, []).append(d_i)

    for e in graph.edges:
        if e.kind == EdgeKind.CONTAINS:
            continue
        u_idx = index.doc_idx_by_node.get(e.src)
        v_idx = index.doc_idx_by_node.get(e.dst) if e.dst is not None else None
        cand_idxs = tuple(
            sorted(
                index.doc_idx_by_node[cid] for cid in e.candidates if cid in index.doc_idx_by_node
            )
        )
        c_cnt = int(e.candidate_count or len(e.candidates) or len(cand_idxs) or 1)

        if u_idx is not None and e.kind == EdgeKind.CALLS:
            if e.status == EdgeStatus.RESOLVED:
                res_calls_out[u_idx] += 1
            elif e.status == EdgeStatus.AMBIGUOUS:
                amb_calls_out[u_idx] += 1
            elif e.status == EdgeStatus.UNRESOLVED:
                unres_calls_out[u_idx] += 1
            elif e.status == EdgeStatus.DYNAMIC:
                dyn_calls_out[u_idx] += 1

        if e.kind == EdgeKind.TESTS and u_idx is not None:
            if v_idx is not None:
                linked_tests_by_doc.setdefault(v_idx, []).append(u_idx)
            for ci in cand_idxs:
                linked_tests_by_doc.setdefault(ci, []).append(u_idx)

        if u_idx is not None or v_idx is not None or cand_idxs:
            proj_edges.append(
                GraphFeatureEdge(
                    src_idx=u_idx,
                    dst_idx=v_idx,
                    cand_idxs=cand_idxs,
                    kind=e.kind.value,
                    status=e.status.value,
                    candidate_count=c_cnt,
                )
            )
            continue

        # Class-level inheritance between classes projects onto overriding methods
        if (
            e.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS)
            and e.status == EdgeStatus.RESOLVED
            and e.dst is not None
        ):
            sub_m = class_methods.get(e.src, {})
            sup_m = class_methods.get(e.dst, {})
            for mname, u_list in sub_m.items():
                for v_i in sup_m.get(mname, ()):
                    for u_i in u_list:
                        proj_edges.append(
                            GraphFeatureEdge(
                                src_idx=u_i,
                                dst_idx=v_i,
                                cand_idxs=(),
                                kind=e.kind.value,
                                status="resolved",
                                candidate_count=1,
                            )
                        )

    graph_feats_map, paths_capped_map = compute_graph_features_for_candidates(
        num_docs=n_docs,
        edges=proj_edges,
        seeds=top10_seeds,
        ppr_scores=ppr_raw,
        unresolved_out_calls=unres_calls_out,
        dynamic_out_calls=dyn_calls_out,
        resolved_out_calls=res_calls_out,
        ambiguous_out_calls=amb_calls_out,
        candidate_indices=cands,
        k_max=3,
        path_cap=50,
    )

    # Repo-context precomputations
    seed_file_id = adj.doc_file_id[best_seed] if best_seed is not None else ""
    seed_class_id = adj.doc_class_id[best_seed] if best_seed is not None else ""
    seed_rel_path = index.docs[best_seed].repo_rel_path if best_seed is not None else ""
    import_dists = (
        _resolved_import_file_distances(graph, nodes_map, seed_file_id, max_hops=5)
        if seed_file_id
        else {}
    )

    raw_rows: list[dict[str, float]] = []
    meta_rows: list[dict[str, Any]] = []

    for rank_in_pool, u in enumerate(cands, start=1):
        doc = index.docs[u]
        nd = nodes_map.get(doc.node_id)
        fm = metrics_map.get(doc.node_id)

        fid = adj.doc_file_id[u]
        cid = adj.doc_class_id[u]

        # x_C (12 features)
        kind_id = 1.0 if cid else 0.0
        loc_code_val = float(
            fm.loc_code if fm is not None else max(1, doc.end_line - doc.start_line + 1)
        )
        loc_comment_val = float(fm.loc_comment if fm is not None else 0)
        cyc_val = float(fm.cyclomatic if fm is not None else 1)
        max_nest_val = float(fm.max_nesting if fm is not None else 0)
        param_val = float(fm.param_count if fm is not None else 0)
        ret_val = float(fm.return_count if fm is not None else 0)
        call_val = float(fm.call_count if fm is not None else 0)
        is_test_val = 1.0 if doc.is_test else 0.0
        vis_ord = _VISIBILITY_ORDINAL.get(nd.visibility, 0.0) if nd is not None else 0.0
        has_doc_val = 1.0 if doc.docstring.strip() else 0.0
        is_trivial_val = 1.0 if (loc_code_val <= 3.0 and call_val <= 1.0) else 0.0

        # x_R (7 features)
        r1_same_file = 1.0 if (best_seed is not None and fid and fid == seed_file_id) else 0.0
        r2_same_class = 1.0 if (best_seed is not None and cid and cid == seed_class_id) else 0.0
        r3_dir_dist = (
            _dir_tree_distance(doc.repo_rel_path, seed_rel_path)
            if best_seed is not None and seed_rel_path
            else _R3_DIR_DIST_CAP
        )
        parent_docs = adj.class_to_docs.get(cid, ()) if cid else adj.file_to_docs.get(fid, ())
        r4_parent_bm25f = max((float(b2_raw.get(di, 0.0)) for di in parent_docs), default=0.0)
        sib_docs = [di for di in parent_docs if di != u]
        r5_sib_name = max((float(bm25_name_map.get(di, 0.0)) for di in sib_docs), default=0.0)
        if not seed_file_id or not fid:
            r6_imp_dist = _R6_IMPORT_DIST_CAP
        elif fid in import_dists:
            r6_imp_dist = float(import_dists[fid])
        else:
            r6_imp_dist = _R6_IMPORT_DIST_CAP
        r7_test_name = max(
            (float(bm25_name_map.get(ti, 0.0)) for ti in linked_tests_by_doc.get(u, ())),
            default=0.0,
        )

        lex_feats = lexical_features_for_doc(index, u, lex_ctx)
        g_feats = graph_feats_map[u]
        feats: dict[str, float] = {
            **lex_feats,
            "kind_id": kind_id,
            "loc_code": loc_code_val,
            "loc_comment": loc_comment_val,
            "cyclomatic": cyc_val,
            "max_nesting": max_nest_val,
            "param_count": param_val,
            "return_count": ret_val,
            "call_count": call_val,
            "is_test": is_test_val,
            "visibility_ordinal": vis_ord,
            "has_docstring": has_doc_val,
            "is_trivial": is_trivial_val,
            **g_feats,
            "same_file_best_seed": r1_same_file,
            "same_class_best_seed": r2_same_class,
            "dir_tree_dist_best_seed": r3_dir_dist,
            "parent_module_bm25f": r4_parent_bm25f,
            "sibling_max_name_bm25": r5_sib_name,
            "import_graph_hop_dist": r6_imp_dist,
            "linked_test_max_name_bm25": r7_test_name,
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
                # Non-feature metadata carried in memory for B2 & O15 tie-breaking cleanly
                "b2_bm25f_score": round(float(b2_raw.get(u, 0.0)), 8),
                "simple_paths_capped": bool(paths_capped_map.get(u, False)),
            }
        )

    # Per-query min-max normalisation across the pool cleanly
    norm_cols: dict[str, list[float]] = {
        fname: _min_max_norm_column([r[fname] for r in raw_rows]) for fname in FEATURE_NAMES
    }

    combined_rows: list[dict[str, Any]] = []
    file_ppr_norm = (
        _min_max_norm_column([float(file_ppr_raw.get(u, 0.0)) for u in cands])
        if include_file_ppr
        else []
    )
    for i, meta in enumerate(meta_rows):
        row = dict(meta)
        for fname in FEATURE_NAMES:
            row[fname] = round(raw_rows[i][fname], 8)
        for fname, norm_name in zip(FEATURE_NAMES, NORM_FEATURE_NAMES, strict=True):
            row[norm_name] = round(norm_cols[fname][i], 8)
        if include_file_ppr:
            u_doc = cands[i]
            row[EXPLORATORY_FILE_PPR_FEATURE] = round(float(file_ppr_raw.get(u_doc, 0.0)), 8)
            row[f"norm_{EXPLORATORY_FILE_PPR_FEATURE}"] = round(float(file_ppr_norm[i]), 8)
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
    csv_rows = [{c: r.get(c, 0.0) for c in all_cols} for r in ordered]
    if out_path.suffix.lower() == ".parquet":
        try:
            import pyarrow as pa  # type: ignore[import-not-found]
            import pyarrow.parquet as pq  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Parquet output requested cleanly but `pyarrow` is not installed; "
                "use `.csv` or install pyarrow."
            ) from exc
        table = pa.Table.from_pylist(csv_rows)
        pq.write_table(table, out_path)
    else:
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=all_cols)
            writer.writeheader()
            writer.writerows(csv_rows)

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

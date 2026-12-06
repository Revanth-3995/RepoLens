"""Task A4 graph adjacency & retrieval systems B0, B1, B2, B3, B4, B4a, B5."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import GraphIR, NodeRecord
from repolens.retrieve.bm25 import DEFAULT_FIELD_WEIGHTS, RetrievalIndex
from repolens.retrieve.trec import RankedHit

DEFAULT_EDGE_WEIGHTS: dict[EdgeKind, float] = {
    EdgeKind.CALLS: 1.0,
    EdgeKind.INHERITS: 0.8,
    EdgeKind.IMPLEMENTS: 0.8,
    EdgeKind.IMPORTS: 0.5,
    EdgeKind.REFERENCES: 0.4,
    EdgeKind.TESTS: 0.2,
}


@dataclass(slots=True)
class FunctionGraphAdj:
    """Precomputed function-level & file-level adjacency for fast retrieval & features."""

    num_docs: int
    edge_view: str
    # Undirected weighted neighbors for PPR / 1-hop boost: doc_idx -> [(nbr_idx, weight), ...]
    undir_adj: list[list[tuple[int, float]]]
    undir_deg_sum: list[float]
    # Directed unweighted out/in neighbor index sets per doc (all non-CONTAINS edges)
    out_neighbors: list[tuple[int, ...]]
    in_neighbors: list[tuple[int, ...]]
    # Per-doc counts by (kind, direction) and edge status counts
    out_counts_by_kind: list[dict[str, int]]
    in_counts_by_kind: list[dict[str, int]]
    unresolved_out_calls: list[int]
    ambiguous_out_calls: list[int]
    dynamic_out_calls: list[int]
    # Per-doc metadata from GraphIR
    doc_file_id: list[str]
    doc_class_id: list[str]
    file_to_docs: dict[str, tuple[int, ...]]
    class_to_docs: dict[str, tuple[int, ...]]
    # File-level weighted undirected adjacency (for B4a Aider-style file PPR)
    file_ids: list[str]
    file_idx_by_id: dict[str, int]
    file_adj: list[list[tuple[int, float]]]
    file_deg_sum: list[float]
    # Unfiltered global PageRank over function graph (cached lazily)
    _global_pagerank: list[float] | None = field(default=None, repr=False)

    @classmethod
    def build(
        cls,
        graph: GraphIR,
        index: RetrievalIndex,
        *,
        edge_view: str = "native",
        edge_weights: dict[EdgeKind, float] | None = None,
    ) -> FunctionGraphAdj:
        ew = edge_weights or DEFAULT_EDGE_WEIGHTS
        n = len(index.docs)
        nodes_by_id: dict[str, NodeRecord] = {nd.id: nd for nd in graph.nodes}

        # Map each function node -> containing class (via CONTAINS edges) and file_id
        parent_class: dict[str, str] = {}
        class_methods_by_name: dict[str, dict[str, list[int]]] = {}
        doc_file_id: list[str] = [""] * n
        doc_class_id: list[str] = [""] * n
        file_to_docs_mut: dict[str, list[int]] = {}
        class_to_docs_mut: dict[str, list[int]] = {}

        for e in graph.edges:
            if e.kind == EdgeKind.CONTAINS and e.dst is not None:
                src_n = nodes_by_id.get(e.src)
                dst_n = nodes_by_id.get(e.dst)
                if (
                    src_n
                    and dst_n
                    and src_n.kind == NodeKind.CLASS
                    and dst_n.kind == NodeKind.FUNCTION
                ):
                    parent_class[dst_n.id] = src_n.id

        for idx, doc in enumerate(index.docs):
            nd = nodes_by_id.get(doc.node_id)
            fid = (nd.file_id or "") if nd else ""
            cid = parent_class.get(doc.node_id, "")
            doc_file_id[idx] = fid
            doc_class_id[idx] = cid
            if fid:
                file_to_docs_mut.setdefault(fid, []).append(idx)
            if cid:
                class_to_docs_mut.setdefault(cid, []).append(idx)
                class_methods_by_name.setdefault(cid, {}).setdefault(doc.name, []).append(idx)

        undir_map: list[dict[int, float]] = [{} for _ in range(n)]
        out_sets: list[set[int]] = [set() for _ in range(n)]
        in_sets: list[set[int]] = [set() for _ in range(n)]
        out_kind: list[dict[str, int]] = [{} for _ in range(n)]
        in_kind: list[dict[str, int]] = [{} for _ in range(n)]
        unres_calls = [0] * n
        ambig_calls = [0] * n
        dyn_calls = [0] * n

        # File-level adjacency setup
        file_ids = sorted({f.id for f in graph.files})
        file_idx_by_id = {fid: i for i, fid in enumerate(file_ids)}
        file_map: list[dict[int, float]] = [{} for _ in range(len(file_ids))]

        def _add_func_edge(u: int, v: int, kstr: str, w: float) -> None:
            if u == v:
                return
            out_sets[u].add(v)
            in_sets[v].add(u)
            out_kind[u][kstr] = out_kind[u].get(kstr, 0) + 1
            in_kind[v][kstr] = in_kind[v].get(kstr, 0) + 1
            undir_map[u][v] = undir_map[u].get(v, 0.0) + w
            undir_map[v][u] = undir_map[v].get(u, 0.0) + w

        def _node_file_idx(nid: str | None) -> int | None:
            if not nid:
                return None
            nd = nodes_by_id.get(nid)
            if nd is None:
                return None
            if nd.kind == NodeKind.FILE:
                return file_idx_by_id.get(nd.id)
            if nd.file_id:
                return file_idx_by_id.get(nd.file_id)
            return None

        for e in graph.edges:
            if e.kind == EdgeKind.CONTAINS:
                continue
            w = float(ew.get(e.kind, 0.2))
            kstr = e.kind.value

            # Record file-level cross-file edges for B4a
            if e.dst is not None:
                f_u = _node_file_idx(e.src)
                f_v = _node_file_idx(e.dst)
                if f_u is not None and f_v is not None and f_u != f_v:
                    file_map[f_u][f_v] = file_map[f_u].get(f_v, 0.0) + w
                    file_map[f_v][f_u] = file_map[f_v].get(f_u, 0.0) + w

            u_idx = index.doc_idx_by_node.get(e.src)
            v_idx = index.doc_idx_by_node.get(e.dst) if e.dst is not None else None

            # Track raw unresolved/ambiguous/dynamic outgoing call counts
            if u_idx is not None and e.kind == EdgeKind.CALLS:
                if e.status == EdgeStatus.UNRESOLVED:
                    unres_calls[u_idx] += 1
                elif e.status == EdgeStatus.AMBIGUOUS:
                    ambig_calls[u_idx] += 1
                elif e.status == EdgeStatus.DYNAMIC:
                    dyn_calls[u_idx] += 1

            # Function-to-function direct link
            if u_idx is not None and v_idx is not None:
                _add_func_edge(u_idx, v_idx, kstr, w)
                continue

            # Map Class -[INHERITS|IMPLEMENTS]-> Class onto overriding same-named methods
            if e.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS) and e.dst is not None:
                sub_methods = class_methods_by_name.get(e.src, {})
                sup_methods = class_methods_by_name.get(e.dst, {})
                for mname, u_list in sub_methods.items():
                    v_list = sup_methods.get(mname)
                    if not v_list:
                        continue
                    for ui in u_list:
                        for vi in v_list:
                            _add_func_edge(ui, vi, kstr, w)

        undir_adj = [sorted(m.items()) for m in undir_map]
        undir_deg_sum = [sum(w for _, w in nbrs) for nbrs in undir_adj]
        file_adj = [sorted(m.items()) for m in file_map]
        file_deg_sum = [sum(w for _, w in nbrs) for nbrs in file_adj]

        return cls(
            num_docs=n,
            edge_view=edge_view,
            undir_adj=undir_adj,
            undir_deg_sum=undir_deg_sum,
            out_neighbors=[tuple(sorted(s)) for s in out_sets],
            in_neighbors=[tuple(sorted(s)) for s in in_sets],
            out_counts_by_kind=out_kind,
            in_counts_by_kind=in_kind,
            unresolved_out_calls=unres_calls,
            ambiguous_out_calls=ambig_calls,
            dynamic_out_calls=dyn_calls,
            doc_file_id=doc_file_id,
            doc_class_id=doc_class_id,
            file_to_docs={k: tuple(v) for k, v in file_to_docs_mut.items()},
            class_to_docs={k: tuple(v) for k, v in class_to_docs_mut.items()},
            file_ids=file_ids,
            file_idx_by_id=file_idx_by_id,
            file_adj=file_adj,
            file_deg_sum=file_deg_sum,
        )

    def pagerank(
        self,
        personalization: dict[int, float] | None = None,
        *,
        alpha: float = 0.85,
        max_iter: int = 40,
        tol: float = 1e-7,
    ) -> list[float]:
        """Deterministic weighted Personalized PageRank over the function graph."""
        n = self.num_docs
        if n == 0:
            return []
        if personalization is None and self._global_pagerank is not None and alpha == 0.85:
            return self._global_pagerank

        p = [0.0] * n
        if personalization:
            tot_p = sum(max(0.0, v) for v in personalization.values())
            if tot_p > 0.0:
                for idx, val in personalization.items():
                    if 0 <= idx < n and val > 0.0:
                        p[idx] = val / tot_p
            else:
                p = [1.0 / n] * n
        else:
            p = [1.0 / n] * n

        res = _run_power_ppr(
            n, self.undir_adj, self.undir_deg_sum, p, alpha=alpha, max_iter=max_iter, tol=tol
        )
        if personalization is None and alpha == 0.85:
            self._global_pagerank = res
        return res

    def file_pagerank(
        self,
        file_pers: dict[int, float],
        *,
        alpha: float = 0.85,
        max_iter: int = 40,
        tol: float = 1e-7,
    ) -> list[float]:
        """Run deterministic Personalized PageRank over the file graph."""
        nf = len(self.file_ids)
        if nf == 0:
            return []
        p = [0.0] * nf
        tot = sum(max(0.0, v) for v in file_pers.values())
        if tot > 0.0:
            for idx, val in file_pers.items():
                if 0 <= idx < nf and val > 0.0:
                    p[idx] = val / tot
        else:
            p = [1.0 / nf] * nf
        return _run_power_ppr(
            nf, self.file_adj, self.file_deg_sum, p, alpha=alpha, max_iter=max_iter, tol=tol
        )


def _run_power_ppr(
    n: int,
    adj: list[list[tuple[int, float]]],
    deg_sum: list[float],
    p: list[float],
    *,
    alpha: float,
    max_iter: int,
    tol: float,
) -> list[float]:
    if n == 0:
        return []
    r = list(p)
    dangling = [i for i in range(n) if deg_sum[i] <= 0.0]
    active_nodes = [i for i in range(n) if deg_sum[i] > 0.0]
    inv_deg = [1.0 / deg_sum[i] if deg_sum[i] > 0.0 else 0.0 for i in range(n)]

    for _ in range(max_iter):
        dang_mass = sum(r[i] for i in dangling)
        nxt = [(1.0 - alpha + alpha * dang_mass) * p[i] for i in range(n)]
        for u in active_nodes:
            ru = r[u]
            if ru <= 1e-12:
                continue
            share = alpha * ru * inv_deg[u]
            for v, w in adj[u]:
                nxt[v] += share * w
        diff = sum(abs(nxt[i] - r[i]) for i in range(n))
        r = nxt
        if diff < tol:
            break
    return r


def _max_norm_dict(scores: dict[int, float]) -> dict[int, float]:
    if not scores:
        return {}
    mx = max(scores.values())
    if mx <= 0.0:
        return {k: 0.0 for k in scores}
    return {k: v / mx for k, v in scores.items()}


def _max_norm_list(vals: list[float]) -> list[float]:
    if not vals:
        return []
    mx = max(vals)
    if mx <= 0.0:
        return [0.0] * len(vals)
    return [v / mx for v in vals]


def score_b3_1hop(
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    query_text: str,
    *,
    lam: float = 0.25,
    field_weights: dict[str, float] | None = None,
) -> dict[int, float]:
    """B3: BM25F normalized score boosted by weighted 1-hop graph neighbors."""
    raw_b2, _ = index.score_b2_bm25f(query_text, field_weights=field_weights)
    norm_b2 = _max_norm_dict(raw_b2)
    scores: dict[int, float] = dict(norm_b2)
    # Propagate from top-100 B2 seeds so every neighbor boost is sparse & O(|neighbors|)
    seeds = sorted(norm_b2.items(), key=lambda kv: (-kv[1], index.docs[kv[0]].node_id))[:100]
    nbr_acc: dict[int, tuple[float, float]] = {}
    for u, su in seeds:
        for v, w in adj.undir_adj[u]:
            if v == u:
                continue
            wsum, swsum = nbr_acc.get(v, (0.0, 0.0))
            nbr_acc[v] = (wsum + w, swsum + w * su)

    for v, (wsum, swsum) in nbr_acc.items():
        if wsum > 0.0:
            boost = swsum / wsum
            scores[v] = scores.get(v, 0.0) + lam * boost
    return scores


def score_b4_ppr(
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    query_text: str,
    *,
    k_seed: int = 20,
    alpha: float = 0.85,
    beta: float = 0.35,
    field_weights: dict[str, float] | None = None,
) -> dict[int, float]:
    """B4: BM25F + Personalized PageRank over the typed function graph."""
    raw_b2, _ = index.score_b2_bm25f(query_text, field_weights=field_weights)
    norm_b2 = _max_norm_dict(raw_b2)
    top_seeds = sorted(norm_b2.items(), key=lambda kv: (-kv[1], index.docs[kv[0]].node_id))[:k_seed]
    pers = {u: sc for u, sc in top_seeds if sc > 0.0}
    ppr_raw = adj.pagerank(pers or None, alpha=alpha)
    ppr_norm = _max_norm_list(ppr_raw)

    scores: dict[int, float] = {}
    for i in range(index.docs.__len__()):
        b2_v = norm_b2.get(i, 0.0)
        ppr_v = ppr_norm[i]
        val = (1.0 - beta) * b2_v + beta * ppr_v
        if val > 0.0:
            scores[i] = val
    return scores


def score_b4a_aider_file_ppr(
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    query_text: str,
    *,
    k_seed: int = 20,
    alpha: float = 0.85,
    beta: float = 0.35,
    field_weights: dict[str, float] | None = None,
) -> dict[int, float]:
    """B4a: Aider-style file-graph Personalized PageRank projected back onto functions."""
    raw_b2, _ = index.score_b2_bm25f(query_text, field_weights=field_weights)
    norm_b2 = _max_norm_dict(raw_b2)
    top_seeds = sorted(norm_b2.items(), key=lambda kv: (-kv[1], index.docs[kv[0]].node_id))[:k_seed]

    file_pers: dict[int, float] = {}
    for doc_idx, sc in top_seeds:
        fid = adj.doc_file_id[doc_idx]
        fidx = adj.file_idx_by_id.get(fid)
        if fidx is not None and sc > 0.0:
            file_pers[fidx] = file_pers.get(fidx, 0.0) + sc

    fppr = adj.file_pagerank(file_pers, alpha=alpha)
    fppr_norm = _max_norm_list(fppr)

    scores: dict[int, float] = {}
    for i in range(len(index.docs)):
        fid = adj.doc_file_id[i]
        fidx = adj.file_idx_by_id.get(fid)
        f_score = fppr_norm[fidx] if fidx is not None else 0.0
        b2_v = norm_b2.get(i, 0.0)
        val = (1.0 - beta) * b2_v + beta * f_score
        if val > 0.0:
            scores[i] = val
    return scores


def rank_score_map(
    index: RetrievalIndex,
    query_id: str,
    scores: dict[int, float],
    *,
    top_k: int = 100,
    run_tag: str = "B2",
) -> list[RankedHit]:
    """Sort scores deterministically by `(-score, node_id)` and return top-k RankedHits."""
    ordered = sorted(
        ((idx, sc) for idx, sc in scores.items() if sc > 0.0),
        key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
    )[:top_k]
    return [
        RankedHit(
            query_id=query_id,
            doc_id=index.docs[idx].doc_id,
            node_id=index.docs[idx].node_id,
            rank=rk,
            score=float(sc),
            run_tag=run_tag,
        )
        for rk, (idx, sc) in enumerate(ordered, start=1)
    ]


def run_system_query(
    system: str,
    index: RetrievalIndex,
    adj: FunctionGraphAdj | None,
    query_id: str,
    query_text: str,
    *,
    top_k: int = 100,
    params: dict[str, Any] | None = None,
    dense_index: Any | None = None,
    explain: bool = False,
) -> tuple[list[RankedHit], dict[str, Any]]:
    """Run one retrieval system (B0, B1, B2, B3, B4, B4a, B5) deterministically."""
    cfg = params or {}
    sys_up = system.upper()
    meta: dict[str, Any] = {}

    if sys_up == "B0":
        scores = index.score_b0_exact(query_text)
    elif sys_up == "B1":
        scores = index.score_b1_bm25(
            query_text,
            k1=float(cfg.get("k1", 1.2)),
            b=float(cfg.get("b", 0.75)),
        )
    elif sys_up == "B2":
        fw = cfg.get("field_weights", DEFAULT_FIELD_WEIGHTS)
        scores, exp = index.score_b2_bm25f(
            query_text,
            k1=float(cfg.get("k1", 1.2)),
            field_weights=fw,
            explain=explain,
        )
        if explain:
            meta["field_explanations"] = exp
    elif sys_up == "B3":
        if adj is None:
            raise ValueError("B3 requires FunctionGraphAdj")
        scores = score_b3_1hop(
            index,
            adj,
            query_text,
            lam=float(cfg.get("lambda_1hop", 0.25)),
            field_weights=cfg.get("field_weights"),
        )
    elif sys_up == "B4":
        if adj is None:
            raise ValueError("B4 requires FunctionGraphAdj")
        scores = score_b4_ppr(
            index,
            adj,
            query_text,
            k_seed=int(cfg.get("k_seed", 20)),
            alpha=float(cfg.get("alpha", 0.85)),
            beta=float(cfg.get("beta", 0.35)),
            field_weights=cfg.get("field_weights"),
        )
    elif sys_up == "B4A":
        if adj is None:
            raise ValueError("B4a requires FunctionGraphAdj")
        scores = score_b4a_aider_file_ppr(
            index,
            adj,
            query_text,
            k_seed=int(cfg.get("k_seed", 20)),
            alpha=float(cfg.get("alpha", 0.85)),
            beta=float(cfg.get("beta", 0.35)),
            field_weights=cfg.get("field_weights"),
        )
    elif sys_up == "B5":
        if dense_index is None:
            raise RuntimeError(
                "B5 requested without a built DenseIndex (install `[dense]` or build dense cache)."
            )
        scores = dense_index.score_query(query_text)
    else:
        raise ValueError(
            f"Unknown retrieval system '{system}'; expected B0, B1, B2, B3, B4, B4a, or B5"
        )

    hits = rank_score_map(index, query_id, scores, top_k=top_k, run_tag=system)
    return hits, meta

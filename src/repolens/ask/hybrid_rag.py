"""Codebase-Aware Hybrid RAG, Metadata Filtering, Score Inspector & Retrieval Evaluation.

Adapted from LocalRAG-Pro (`chat_query`, conversation history context, metadata
filtering, retrieval debugging — MIT License) and unified directly on top of
RepoLens's canonical `RetrievalIndex`, `FunctionGraphAdj`, and optional `DenseIndex`
without introducing duplicate vector databases.
"""

from __future__ import annotations

import re
import time
from collections import defaultdict
from typing import Any

from repolens.comprehend.wiki import is_noise_path
from repolens.evidence.builder import _read_verified_excerpt
from repolens.graph.enums import NodeKind
from repolens.graph.ir import GraphIR, NodeRecord
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.tokenizer import tokenize_code_text

_PRONOUN_FOLLOWUP_RE = re.compile(
    r"\b(?:it|its|this\s+(?:function|method|symbol|class)|the\s+(?:same\s+)?(?:function|method|symbol|class))\b",
    re.IGNORECASE,
)

# Phrases where "it" / "this" clearly refer to the whole repository or a general noun, never a prior symbol
_NON_FOLLOWUP_PHRASE_RE = re.compile(
    r"\b(?:this|the)\s+(?:project|repo|repository|codebase|app|application|system|program|tool|library)\b",
    re.IGNORECASE,
)


_CALLER_FOLLOWUP_RE = re.compile(r"\b(?:its|the)\s+caller\b", re.IGNORECASE)


def resolve_followup_question(
    question: str,
    history: list[dict[str, Any]] | None = None,
) -> tuple[str, str | None]:
    """Resolve pronoun follow-ups against the latest Ask turn deterministically.

    Never rewrites project/repository overview queries, hotspot queries, or
    questions that already name an explicit symbol/module target.
    """
    q = (question or "").strip()
    if not q or not history:
        return q, None

    if _NON_FOLLOWUP_PHRASE_RE.search(q):
        return q, None

    if _CALLER_FOLLOWUP_RE.search(q):
        for turn in reversed(history):
            if not isinstance(turn, dict):
                continue
            caller_tgt = turn.get("primary_caller")
            if caller_tgt and isinstance(caller_tgt, str):
                rewritten = _CALLER_FOLLOWUP_RE.sub(caller_tgt, q, count=1)
                return rewritten, f"Follow-up resolved caller to `{caller_tgt}` from previous turn."

    from repolens.ask.router import _PRONOUN_TARGETS, route_question

    initial = route_question(q)
    # If the user asked an explicit non-pronoun question (OVERVIEW, HOTSPOTS, or concrete symbol), keep it untouched!
    if initial.intent in ("OVERVIEW", "HOTSPOTS"):
        return q, None
    if initial.intent != "CONCEPT" and initial.target.lower() not in _PRONOUN_TARGETS:
        return q, None

    if not _PRONOUN_FOLLOWUP_RE.search(q):
        return q, None

    for turn in reversed(history):
        if not isinstance(turn, dict):
            continue
        target = turn.get("resolved_target") or turn.get("primary_symbol")
        if target and isinstance(target, str) and len(target) >= 2:
            rewritten = _PRONOUN_FOLLOWUP_RE.sub(target, q, count=1)
            if rewritten != q:
                return rewritten, f"Follow-up context resolved to `{target}` from previous turn."
    return q, None


def _matches_filters(
    doc_idx: int,
    index: RetrievalIndex,
    node: NodeRecord | None,
    filters: dict[str, Any] | None,
) -> bool:
    if not filters:
        return True
    d = index.docs[doc_idx]
    langs = filters.get("languages") or []
    if langs and d.language.lower() not in {str(x).lower() for x in langs}:
        return False
    prefix = str(filters.get("path_prefix") or "").strip().replace("\\", "/").lstrip("./")
    if prefix and not d.repo_rel_path.startswith(prefix):
        return False
    kind_f = str(filters.get("kind") or "").strip().lower()
    if kind_f and node is not None and node.kind.value != kind_f:
        return False
    if filters.get("exclude_tests") and (d.is_test or (node is not None and node.is_test)):
        return False
    return not (filters.get("exclude_noise") and is_noise_path(d.repo_rel_path))


def hybrid_search(
    graph: GraphIR,
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    *,
    query: str,
    system: str = "hybrid",
    top_k: int = 12,
    edge_view: str = "native",
    dense_index: Any | None = None,
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Execute metadata-filtered search (RRF Hybrid or any canonical B0..B5 system) with field explanations."""
    t0 = time.perf_counter()
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}
    q_clean = (query or "").strip()
    if not q_clean:
        return {"query": query, "system_used": system, "hits": [], "total_unfiltered": 0, "latency_ms": 0.0}

    sys_req = (system or "hybrid").strip().lower()
    pool_k = max(50, top_k * 5)

    # Always compute B0 + B2 (+ field explanations) + B3 for rich Retrieval Inspector attribution
    b0_hits, _ = run_system_query("B0", index, adj, "q_hr", q_clean, top_k=pool_k)
    b2_hits, b2_meta = run_system_query("B2", index, adj, "q_hr", q_clean, top_k=pool_k, explain=True)
    b3_hits, _ = run_system_query("B3", index, adj, "q_hr", q_clean, top_k=pool_k)
    b4_hits, _ = run_system_query("B4", index, adj, "q_hr", q_clean, top_k=pool_k)

    b0_map = {h.doc_id: (h.rank, h.score) for h in b0_hits}
    b2_map = {h.doc_id: (h.rank, h.score) for h in b2_hits}
    b3_map = {h.doc_id: (h.rank, h.score) for h in b3_hits}
    b4_map = {h.doc_id: (h.rank, h.score) for h in b4_hits}
    b5_map: dict[str, tuple[int, float]] = {}
    if dense_index is not None:
        try:
            b5_hits, _ = run_system_query("B5", index, adj, "q_hr", q_clean, top_k=pool_k, dense_index=dense_index)
            b5_map = {h.doc_id: (h.rank, h.score) for h in b5_hits}
        except Exception:
            b5_map = {}

    field_exp = b2_meta.get("field_explanations", {})
    q_toks = set(tokenize_code_text(q_clean, language=None, is_query=True))

    ranked_candidates: list[tuple[str, float]] = []
    if sys_req in ("hybrid", "rrf", "auto"):
        # Deterministic Reciprocal Rank Fusion (k=40) across B0 Exact + B2 BM25F + B3 Graph + optional B5 Dense
        rrf_scores: dict[str, float] = defaultdict(float)
        rrf_k = 40.0
        for rk, h in enumerate(b0_hits, start=1):
            rrf_scores[h.doc_id] += 1.35 / (rrf_k + rk)
        for rk, h in enumerate(b2_hits, start=1):
            rrf_scores[h.doc_id] += 1.0 / (rrf_k + rk)
        for rk, h in enumerate(b3_hits, start=1):
            rrf_scores[h.doc_id] += 1.15 / (rrf_k + rk)
        if b5_map:
            for did, (rk, _sc) in b5_map.items():
                rrf_scores[did] += 1.1 / (rrf_k + rk)
        ranked_candidates = sorted(rrf_scores.items(), key=lambda kv: (-round(kv[1], 12), kv[0]))
        sys_label = "HYBRID_RRF+DENSE" if b5_map else "HYBRID_RRF"
    else:
        chosen_sys = sys_req.upper()
        chosen_hits, _ = run_system_query(
            chosen_sys,
            index,
            adj,
            "q_hr",
            q_clean,
            top_k=pool_k,
            dense_index=dense_index,
        )
        ranked_candidates = [(h.doc_id, float(h.score)) for h in chosen_hits]
        sys_label = chosen_sys

    filtered_hits: list[dict[str, Any]] = []
    total_before_filter = len(ranked_candidates)
    for did, score in ranked_candidates:
        didx = index.doc_idx_by_external.get(did)
        if didx is None:
            continue
        d = index.docs[didx]
        nd = nodes_by_id.get(d.node_id)
        if not _matches_filters(didx, index, nd, filters):
            continue

        frec = files_by_id.get(nd.file_id or "") if nd else None
        if frec is None:
            frec = next((f for f in graph.files if f.repo_rel_path == d.repo_rel_path), None)
        sb = int(nd.start_byte or 0) if nd else 0
        eb = int(nd.end_byte or 0) if nd else 0
        excerpt, line_cnt, truncated, verified = _read_verified_excerpt(graph, frec, sb, eb, d.body, max_lines=32)

        fcontrib = field_exp.get(didx, {})
        terms_info = fcontrib.get("terms", {}) if isinstance(fcontrib, dict) else {}
        field_scores: dict[str, float] = {}
        matched_terms_b2: list[str] = []
        for term, tdata in terms_info.items():
            if not isinstance(tdata, dict):
                continue
            matched_terms_b2.append(str(term))
            tsc = float(tdata.get("score") or 0.0)
            for fname in tdata.get("fields") or []:
                field_scores[str(fname)] = round(field_scores.get(str(fname), 0.0) + tsc, 4)
        matched_fields = sorted(field_scores.keys())
        doc_tokens = set(tokenize_code_text(f"{d.identifier_text} {d.docstring} {d.repo_rel_path}", language=d.language))
        matched_terms = sorted(set(matched_terms_b2) | (q_toks & doc_tokens))[:12]

        filtered_hits.append(
            {
                "rank": len(filtered_hits) + 1,
                "score": round(float(score), 6),
                "doc_id": d.doc_id,
                "node_id": d.node_id,
                "name": d.name,
                "qualified_name": d.qualified_name,
                "kind": nd.kind.value if nd else "function",
                "file": d.repo_rel_path,
                "start_line": d.start_line,
                "end_line": d.end_line,
                "language": d.language,
                "signature": d.signature,
                "is_test": d.is_test,
                "body_excerpt": excerpt,
                "body_line_count": line_cnt,
                "excerpt_truncated": truncated,
                "content_verified": verified,
                "match_explain": {
                    "b0_exact_score": round(b0_map.get(did, (0, 0.0))[1], 3),
                    "b2_bm25f_score": round(b2_map.get(did, (0, 0.0))[1], 3),
                    "b3_graph_score": round(b3_map.get(did, (0, 0.0))[1], 3),
                    "b4_ppr_score": round(b4_map.get(did, (0, 0.0))[1], 3),
                    "b5_dense_score": round(b5_map.get(did, (0, 0.0))[1], 3) if b5_map else None,
                    "field_contributions": field_scores,
                    "matched_fields": matched_fields,
                    "matched_terms": matched_terms,
                },
            }
        )
        if len(filtered_hits) >= top_k:
            break

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "query": q_clean,
        "system_used": sys_label,
        "edge_view": edge_view,
        "dense_enabled": bool(b5_map),
        "filters_applied": filters or {},
        "total_unfiltered": total_before_filter,
        "returned": len(filtered_hits),
        "latency_ms": elapsed_ms,
        "hits": filtered_hits,
    }


def evaluate_retrieval_systems(
    graph: GraphIR,
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    *,
    custom_cases: list[dict[str, str]] | None = None,
    top_k: int = 5,
    dense_index: Any | None = None,
) -> dict[str, Any]:
    """Compare B0, B2, B3, B4, B4A, and Hybrid RRF using precision@K, MRR, and latency."""
    cases: list[dict[str, str]] = list(custom_cases or [])
    if not cases:
        # Synthesize deterministic self-evaluation queries from real documented/high-signal symbols
        seen_names: set[str] = set()
        files_by_id = {f.id: f for f in graph.files}
        for n in sorted(graph.nodes, key=lambda x: (x.is_test, -len(x.docstring or ""), x.qualified_name)):
            if n.kind != NodeKind.FUNCTION or n.is_test or not n.name or len(n.name) < 4:
                continue
            frec = files_by_id.get(n.file_id or "")
            if not frec or is_noise_path(frec.repo_rel_path) or n.name in seen_names:
                continue
            doc_first = (n.docstring or "").strip().splitlines()[0] if (n.docstring or "").strip() else ""
            q_text = f"{n.name} {doc_first}".strip()[:120] if doc_first else n.name.replace("_", " ")
            cases.append({"query": q_text, "expected_file": frec.repo_rel_path, "expected_symbol": n.name})
            seen_names.add(n.name)
            if len(cases) >= 8:
                break

    systems = ["B0", "B2", "B3", "B4", "B4A", "hybrid"]
    summary: list[dict[str, Any]] = []
    per_case: list[dict[str, Any]] = []

    for sys_name in systems:
        rr_sum = 0.0
        hits_at_k = 0
        t0 = time.perf_counter()
        for c in cases:
            res = hybrid_search(
                graph,
                index,
                adj,
                query=c["query"],
                system=sys_name,
                top_k=top_k,
                dense_index=dense_index,
                filters={"exclude_noise": True},
            )
            exp_file = (c.get("expected_file") or "").strip()
            exp_sym = (c.get("expected_symbol") or "").strip().lower()
            found_rank = 0
            for h in res["hits"]:
                f_ok = (not exp_file) or (h["file"] == exp_file or exp_file in h["file"])
                s_ok = (not exp_sym) or (exp_sym in h["name"].lower() or exp_sym in h["qualified_name"].lower())
                if f_ok and s_ok:
                    found_rank = h["rank"]
                    break
            if found_rank > 0:
                hits_at_k += 1
                rr_sum += 1.0 / found_rank
            if sys_name == "hybrid":
                per_case.append(
                    {
                        "query": c["query"],
                        "expected_file": exp_file,
                        "expected_symbol": c.get("expected_symbol", ""),
                        "hybrid_rank": found_rank or None,
                        "top_hit": res["hits"][0]["qualified_name"] if res["hits"] else None,
                    }
                )
        n_c = max(1, len(cases))
        summary.append(
            {
                "system": sys_name,
                "queries": len(cases),
                "hit_rate_at_k": round(hits_at_k / n_c, 3),
                "mrr": round(rr_sum / n_c, 3),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        )

    return {"top_k": top_k, "cases_count": len(cases), "systems": summary, "sample_cases": per_case}

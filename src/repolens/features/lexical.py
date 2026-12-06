"""Pure lexical feature extractor (x_L: L1-L8) with zero graph or edge imports (O16)."""

from __future__ import annotations

from typing import Any

from repolens.retrieve.bm25 import RetrievalIndex


def _max_norm_scores(scores: dict[int, float]) -> dict[int, float]:
    if not scores:
        return {}
    mx = max(scores.values())
    if mx <= 0.0:
        return dict.fromkeys(scores, 0.0)
    return {k: (v / mx) for k, v in scores.items()}


def compute_lexical_context(
    index: RetrievalIndex,
    *,
    query_text: str,
    candidate_indices: list[int],
    dense_scores: dict[int, float] | None = None,
) -> dict[str, Any]:
    """Precompute query-wide lexical statistics and postings intersections strictly from text/BM25."""
    _q_toks, q_counts, q_exact = index.tokenize_query(query_text)
    q_unique = set(q_counts.keys())
    n_q_unique = max(1, len(q_unique))
    n_q_exact = max(1, len(q_exact))
    q_low = query_text.strip().lower()

    b2_raw, b2_components = index.score_b2_bm25f(query_text, q_counts=q_counts, explain=True)
    b2_norm = _max_norm_scores(b2_raw)
    b1_raw = index.score_b1_bm25(query_text, q_counts=q_counts)
    b0_raw = index.score_b0_exact(query_text, q_exact=q_exact)

    cand_set = set(candidate_indices)
    flat_matched_cnt: dict[int, int] = {}
    any_field_matched_terms: dict[int, set[str]] = {}
    field_matched_cnt: dict[str, dict[int, int]] = {
        "identifier": {},
        "docstring": {},
        "filepath": {},
    }
    for term in q_unique:
        for d_i, _ in index.flat_postings.get(term, ()):
            if d_i in cand_set:
                flat_matched_cnt[d_i] = flat_matched_cnt.get(d_i, 0) + 1
        for fname in ("identifier", "docstring", "filepath", "body"):
            for d_i, _ in index.field_postings[fname].get(term, ()):
                if d_i in cand_set:
                    any_field_matched_terms.setdefault(d_i, set()).add(term)
                    if fname in field_matched_cnt:
                        field_matched_cnt[fname][d_i] = field_matched_cnt[fname].get(d_i, 0) + 1

    return {
        "q_counts": q_counts,
        "q_unique": q_unique,
        "n_q_unique": n_q_unique,
        "q_exact": q_exact,
        "n_q_exact": n_q_exact,
        "q_low": q_low,
        "b2_raw": b2_raw,
        "b2_norm": b2_norm,
        "b2_components": b2_components,
        "b1_raw": b1_raw,
        "b0_raw": b0_raw,
        "dense_scores": dense_scores,
        "flat_matched_cnt": flat_matched_cnt,
        "any_field_matched_terms": any_field_matched_terms,
        "field_matched_cnt": field_matched_cnt,
    }


def lexical_features_for_doc(
    index: RetrievalIndex,
    doc_idx: int,
    ctx: dict[str, Any],
) -> dict[str, float]:
    """Return all 8 frozen pure-lexical features L1-L8 for candidate `doc_idx`."""
    q_exact: set[str] = ctx["q_exact"]
    n_q_unique: int = ctx["n_q_unique"]
    n_q_exact: int = ctx["n_q_exact"]
    dense_scores: dict[int, float] | None = ctx["dense_scores"]
    token_hits = len(ctx["any_field_matched_terms"].get(doc_idx, ()))
    flat_hits = int(ctx["flat_matched_cnt"].get(doc_idx, 0))

    return {
        "b2_bm25f_score": float(ctx["b2_raw"].get(doc_idx, 0.0)),
        "b2_bm25f_norm": float(ctx["b2_norm"].get(doc_idx, 0.0)),
        "b1_bm25_score": float(ctx["b1_raw"].get(doc_idx, 0.0)),
        "b0_exact_score": float(ctx["b0_raw"].get(doc_idx, 0.0)),
        "dense_cosine": float(dense_scores.get(doc_idx, 0.0)) if dense_scores else 0.0,
        "query_token_coverage": token_hits / n_q_unique,
        "query_term_coverage": flat_hits / n_q_unique,
        "query_id_exact_overlap": (
            len(q_exact & index.doc_exact_idents[doc_idx]) / n_q_exact if q_exact else 0.0
        ),
    }

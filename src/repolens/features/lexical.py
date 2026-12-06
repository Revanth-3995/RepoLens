"""Pure lexical feature extractor (x_L: L1-L8) with zero graph or edge imports (O16/O23)."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.tokenizer import split_code_identifier


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if la == 0:
        return lb
    if lb == 0:
        return la
    if la < lb:
        a, b = b, a
        la, lb = lb, la
    prev = list(range(lb + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _name_fuzzy_score(
    *,
    doc_name: str,
    q_low: str,
    q_ident_toks: set[str],
) -> float:
    """Compute 0.5 * token_jaccard + 0.5 * (1 - normalised_edit_distance) in [0, 1]."""
    if not q_low or not doc_name:
        return 0.0
    d_low = doc_name.lower()
    d_toks = set(split_code_identifier(doc_name))
    if q_ident_toks and d_toks:
        jacc = len(q_ident_toks & d_toks) / len(q_ident_toks | d_toks)
    else:
        jacc = 0.0

    q_words = [w for w in q_low.split() if w]
    best_ed = 0.0
    for qt in [q_low, *q_words]:
        if len(qt) > 96 or len(d_low) > 96:
            # Guard quadratic DP on extreme synthetic identifiers cleanly
            qt_s, dl_s = qt[:96], d_low[:96]
        else:
            qt_s, dl_s = qt, d_low
        mx = max(1, len(qt_s), len(dl_s))
        sim = 1.0 - (_levenshtein(qt_s, dl_s) / mx)
        if sim > best_ed:
            best_ed = sim
    return 0.5 * jacc + 0.5 * best_ed


def _compute_tfidf_cosines(
    index: RetrievalIndex,
    *,
    q_counts: Counter[str],
    candidate_indices: list[int],
) -> dict[int, float]:
    """L2-normalised TF-IDF cosine over concatenated name(identifier)+doc+body fields."""
    if not q_counts or not index.docs or not candidate_indices:
        return {}
    n_docs = max(1, len(index.docs))
    ndb_fields = ("identifier", "docstring", "body")
    # Build DF and per-candidate TF strictly over identifier+docstring+body
    cand_set = set(candidate_indices)
    q_terms = set(q_counts.keys())

    # Document norm requires sum of squares of all terms in identifier+docstring+body per candidate.
    # Build doc term counts over those 3 fields for candidates only (sparse inverted iteration).
    cand_tf: dict[int, dict[str, int]] = {d: {} for d in cand_set}
    term_df: dict[str, int] = {}
    for fname in ndb_fields:
        for term, plist in index.field_postings.get(fname, {}).items():
            for d_i, tf in plist:
                if d_i in cand_tf:
                    cand_tf[d_i][term] = cand_tf[d_i].get(term, 0) + int(tf)

    # Approximate IDF from flat/field DF union over name+doc+body
    for term in set().union(*[tfmap.keys() for tfmap in cand_tf.values()], q_terms):
        docs_with_term: set[int] = set()
        for fname in ndb_fields:
            for d_i, _ in index.field_postings.get(fname, {}).get(term, ()):
                docs_with_term.add(d_i)
        term_df[term] = len(docs_with_term)

    def _idf(t: str) -> float:
        df = term_df.get(t, 0)
        return math.log((n_docs + 1.0) / (df + 1.0)) + 1.0

    q_weights: dict[str, float] = {
        t: (1.0 + math.log(tf)) * _idf(t) for t, tf in q_counts.items() if tf > 0
    }
    q_norm = math.sqrt(sum(w * w for w in q_weights.values()))
    if q_norm <= 0.0:
        return {}

    out: dict[int, float] = {}
    for d_i, tfmap in cand_tf.items():
        if not tfmap:
            continue
        d_norm_sq = 0.0
        dot = 0.0
        for t, tf in tfmap.items():
            w = (1.0 + math.log(tf)) * _idf(t)
            d_norm_sq += w * w
            qw = q_weights.get(t)
            if qw:
                dot += qw * w
        d_norm = math.sqrt(d_norm_sq)
        if d_norm > 0.0 and dot > 0.0:
            out[d_i] = min(1.0, dot / (q_norm * d_norm))
    return out


def compute_lexical_context(
    index: RetrievalIndex,
    *,
    query_text: str,
    candidate_indices: list[int],
    dense_scores: dict[int, float] | None = None,
) -> dict[str, Any]:
    """Precompute query-wide lexical statistics and postings intersections strictly from text/BM25."""
    _ = dense_scores  # Kept only in pool dense scoring outside frozen 41 features (B6d/B8)
    _q_toks, q_counts, q_exact = index.tokenize_query(query_text)
    q_unique = set(q_counts.keys())
    n_q_unique = max(1, len(q_unique))
    q_low = query_text.strip().lower()
    q_ident_toks = set(split_code_identifier(query_text))

    b2_raw, _b2_comp = index.score_b2_bm25f(query_text, q_counts=q_counts, explain=True)
    bm25_body = index.score_single_field_bm25("body", q_counts)
    bm25_name = index.score_single_field_bm25("identifier", q_counts)
    bm25_doc = index.score_single_field_bm25("docstring", q_counts)
    bm25_path = index.score_single_field_bm25("filepath", q_counts)
    tfidf_cos = _compute_tfidf_cosines(index, q_counts=q_counts, candidate_indices=candidate_indices)

    cand_set = set(candidate_indices)
    any_field_matched_terms: dict[int, set[str]] = {}
    for term in q_unique:
        for fname in ("identifier", "docstring", "filepath", "body"):
            for d_i, _ in index.field_postings.get(fname, {}).get(term, ()):
                if d_i in cand_set:
                    any_field_matched_terms.setdefault(d_i, set()).add(term)

    return {
        "q_counts": q_counts,
        "q_unique": q_unique,
        "n_q_unique": n_q_unique,
        "q_exact": q_exact,
        "q_low": q_low,
        "q_ident_toks": q_ident_toks,
        "b2_raw": b2_raw,
        "bm25_body": bm25_body,
        "bm25_name": bm25_name,
        "bm25_doc": bm25_doc,
        "bm25_path": bm25_path,
        "tfidf_cosine": tfidf_cos,
        "any_field_matched_terms": any_field_matched_terms,
    }


def lexical_features_for_doc(
    index: RetrievalIndex,
    doc_idx: int,
    ctx: dict[str, Any],
) -> dict[str, float]:
    """Return all 8 frozen pure-lexical features L1-L8 for candidate `doc_idx`."""
    q_exact: set[str] = ctx["q_exact"]
    q_unique: set[str] = ctx["q_unique"]
    n_q_unique: int = ctx["n_q_unique"]
    q_low: str = ctx["q_low"]
    doc = index.docs[doc_idx]

    token_hits = len(ctx["any_field_matched_terms"].get(doc_idx, ()))
    l6_cov = (token_hits / n_q_unique) if q_unique else 0.0

    nm_low = doc.name.lower()
    qn_low = doc.qualified_name.lower()
    exact_match = (
        1.0
        if (
            q_low
            and (
                nm_low == q_low
                or qn_low == q_low
                or any(t in (nm_low, qn_low) for t in q_exact)
            )
        )
        else 0.0
    )

    fuzzy = _name_fuzzy_score(
        doc_name=doc.name,
        q_low=q_low,
        q_ident_toks=ctx["q_ident_toks"],
    )

    return {
        "bm25_body": float(ctx["bm25_body"].get(doc_idx, 0.0)),
        "bm25_name": float(ctx["bm25_name"].get(doc_idx, 0.0)),
        "bm25_doc": float(ctx["bm25_doc"].get(doc_idx, 0.0)),
        "bm25_path": float(ctx["bm25_path"].get(doc_idx, 0.0)),
        "tfidf_cosine": float(ctx["tfidf_cosine"].get(doc_idx, 0.0)),
        "query_token_coverage": float(l6_cov),
        "exact_ident_match": float(exact_match),
        "name_fuzzy_score": float(fuzzy),
    }

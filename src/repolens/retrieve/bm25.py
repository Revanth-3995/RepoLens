"""Task A3 deterministic lexical retrieval index (B0, B1 flat BM25, B2 fielded BM25F) + cache."""

from __future__ import annotations

import gzip
import math
import os
import pickle
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from repolens.graph.ir import GraphIR
from repolens.retrieve.tokenizer import (
    extract_exact_identifiers,
    get_tokenizer_hash,
    tokenize_code_text,
)
from repolens.retrieve.universe import RetrievalDoc, build_retrieval_universe

FIELDS: tuple[str, ...] = ("identifier", "docstring", "filepath", "body")
DEFAULT_FIELD_WEIGHTS: dict[str, float] = {
    "identifier": 3.0,
    "docstring": 2.0,
    "filepath": 1.5,
    "body": 1.0,
}


def _win_long_path(p: Path) -> Path:
    if os.name == "nt":
        s = str(p.resolve())
        if len(s) >= 240 and not s.startswith("\\\\?\\"):
            if s.startswith("\\\\"):
                return Path("\\\\?\\UNC\\" + s[2:])
            return Path("\\\\?\\" + s)
    return p


@dataclass(slots=True)
class RetrievalIndex:
    """In-memory inverted index over RetrievalDocs with atomic disk cache persistence."""

    graph_hash: str
    tokenizer_hash: str
    repo_name: str
    commit: str
    docs: list[RetrievalDoc]
    doc_idx_by_node: dict[str, int]
    doc_idx_by_external: dict[str, int]
    # Unfielded flat inverted postings: term -> [(doc_idx, tf), ...]
    flat_postings: dict[str, list[tuple[int, int]]]
    flat_df: dict[str, int]
    flat_lens: list[int]
    avg_flat_len: float
    # Per-field inverted postings: field -> term -> [(doc_idx, tf), ...]
    field_postings: dict[str, dict[str, list[tuple[int, int]]]]
    field_df: dict[str, dict[str, int]]
    field_lens: dict[str, list[int]]
    avg_field_lens: dict[str, float]
    # Exact lowercase identifier channel per doc for fast B0 / C12 lookup
    doc_exact_idents: list[frozenset[str]]
    # Cached IDF tables computed on init
    _flat_idf: dict[str, float] = field(default_factory=dict, repr=False)
    _field_idf: dict[str, dict[str, float]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        n = max(1, len(self.docs))
        if not self._flat_idf:
            self._flat_idf = {
                t: math.log((n - df + 0.5) / (df + 0.5) + 1.0) for t, df in self.flat_df.items()
            }
        if not self._field_idf:
            self._field_idf = {
                f: {
                    t: math.log((n - df + 0.5) / (df + 0.5) + 1.0)
                    for t, df in self.field_df.get(f, {}).items()
                }
                for f in FIELDS
            }

    @classmethod
    def build(cls, graph: GraphIR, *, repo_name: str | None = None) -> RetrievalIndex:
        docs = build_retrieval_universe(graph, repo_name=repo_name)
        tok_hash = get_tokenizer_hash()
        rname = repo_name or graph.snapshot.root_name
        commit = graph.snapshot.git_commit or "nogit"

        doc_idx_by_node: dict[str, int] = {}
        doc_idx_by_external: dict[str, int] = {}
        flat_postings: dict[str, list[tuple[int, int]]] = {}
        flat_lens: list[int] = []
        field_postings: dict[str, dict[str, list[tuple[int, int]]]] = {f: {} for f in FIELDS}
        field_lens: dict[str, list[int]] = {f: [] for f in FIELDS}
        doc_exact_idents: list[frozenset[str]] = []

        for idx, doc in enumerate(docs):
            doc_idx_by_node[doc.node_id] = idx
            doc_idx_by_external[doc.doc_id] = idx

            id_toks = tokenize_code_text(doc.identifier_text, language=doc.language)
            doc_toks = tokenize_code_text(doc.docstring, language=doc.language)
            path_toks = tokenize_code_text(doc.repo_rel_path, language=doc.language)
            body_toks = tokenize_code_text(doc.body, language=doc.language)

            per_field = {
                "identifier": id_toks,
                "docstring": doc_toks,
                "filepath": path_toks,
                "body": body_toks,
            }
            flat_counter: Counter[str] = Counter()
            flat_len = 0
            for f in FIELDS:
                ftoks = per_field[f]
                field_lens[f].append(len(ftoks))
                flat_len += len(ftoks)
                fc = Counter(ftoks)
                flat_counter.update(fc)
                fp = field_postings[f]
                for t, tf in fc.items():
                    fp.setdefault(t, []).append((idx, tf))

            flat_lens.append(flat_len)
            for t, tf in flat_counter.items():
                flat_postings.setdefault(t, []).append((idx, tf))

            ex = set(extract_exact_identifiers(doc.identifier_text))
            ex.add(doc.name.lower())
            ex.add(doc.qualified_name.lower())
            doc_exact_idents.append(frozenset(ex))

        n = max(1, len(docs))
        flat_df = {t: len(plist) for t, plist in flat_postings.items()}
        avg_flat_len = (sum(flat_lens) / n) if docs else 1.0
        field_df = {f: {t: len(plist) for t, plist in field_postings[f].items()} for f in FIELDS}
        avg_field_lens = {f: ((sum(field_lens[f]) / n) if docs else 1.0) for f in FIELDS}

        return cls(
            graph_hash=graph.snapshot.graph_hash,
            tokenizer_hash=tok_hash,
            repo_name=rname,
            commit=commit,
            docs=docs,
            doc_idx_by_node=doc_idx_by_node,
            doc_idx_by_external=doc_idx_by_external,
            flat_postings=flat_postings,
            flat_df=flat_df,
            flat_lens=flat_lens,
            avg_flat_len=max(1.0, avg_flat_len),
            field_postings=field_postings,
            field_df=field_df,
            field_lens=field_lens,
            avg_field_lens={f: max(1.0, v) for f, v in avg_field_lens.items()},
            doc_exact_idents=doc_exact_idents,
        )

    def cache_file_path(self, cache_dir: Path) -> Path:
        return cache_dir / f"{self.graph_hash}-{self.tokenizer_hash}.idx.pkl.gz"

    def save_cache(self, cache_dir: Path) -> Path:
        cache_dir = _win_long_path(cache_dir)
        cache_dir.mkdir(parents=True, exist_ok=True)
        target = _win_long_path(self.cache_file_path(cache_dir))
        tmp = _win_long_path(target.with_name(f".{target.name}.{os.getpid()}.tmp"))
        with gzip.open(tmp, "wb") as fh:
            pickle.dump(self, fh, protocol=pickle.HIGHEST_PROTOCOL)
        tmp.replace(target)
        return target

    @staticmethod
    def load_or_build(
        graph: GraphIR,
        *,
        cache_dir: Path | None = None,
        repo_name: str | None = None,
        rebuild: bool = False,
    ) -> tuple[RetrievalIndex, bool]:
        """Load cached RetrievalIndex matching (graph_hash, tokenizer_hash) or build + save it."""
        tok_hash = get_tokenizer_hash()
        if cache_dir is not None and not rebuild:
            cpath = _win_long_path(cache_dir / f"{graph.snapshot.graph_hash}-{tok_hash}.idx.pkl.gz")
            if cpath.is_file():
                try:
                    with gzip.open(cpath, "rb") as fh:
                        obj = pickle.load(fh)
                    if (
                        isinstance(obj, RetrievalIndex)
                        and obj.graph_hash == graph.snapshot.graph_hash
                        and obj.tokenizer_hash == tok_hash
                        and (
                            not obj.docs
                            or obj.docs[0].repo_name == (repo_name or graph.snapshot.root_name)
                        )
                    ):
                        return obj, True
                except Exception:
                    pass
        idx = RetrievalIndex.build(graph, repo_name=repo_name)
        if cache_dir is not None:
            idx.save_cache(cache_dir)
        return idx, False

    def tokenize_query(self, query_text: str) -> tuple[list[str], Counter[str], set[str]]:
        """Tokenize a query string once into stems list, Counter, and exact identifiers."""
        q_toks = tokenize_code_text(query_text, language=None, is_query=True)
        q_exact = set(extract_exact_identifiers(query_text))
        return q_toks, Counter(q_toks), q_exact

    def score_b0_exact(
        self,
        query_text: str,
        *,
        q_exact: set[str] | None = None,
    ) -> dict[int, float]:
        """B0: Exact symbol / qualified name / identifier / regex baseline over RetrievalDocs."""
        if not query_text.strip() or not self.docs:
            return {}
        q_low = query_text.strip().lower()
        ex_terms = q_exact if q_exact is not None else set(extract_exact_identifiers(query_text))
        ex_terms = {t for t in ex_terms if len(t) >= 2}
        # Also allow literal regex if user typed punctuation/pattern
        regex_obj: re.Pattern[str] | None = None
        if len(q_low) >= 2:
            try:
                regex_obj = re.compile(re.escape(q_low), re.IGNORECASE)
            except re.error:
                regex_obj = None

        scores: dict[int, float] = {}
        for idx, doc in enumerate(self.docs):
            nm_low = doc.name.lower()
            qn_low = doc.qualified_name.lower()
            sc = 0.0
            if nm_low == q_low or qn_low == q_low:
                sc += 100.0
            elif q_low in qn_low:
                sc += 40.0
            elif q_low in nm_low:
                sc += 30.0
            if ex_terms:
                doc_ex = self.doc_exact_idents[idx]
                matched_id = sum(1 for t in ex_terms if t in (nm_low, qn_low))
                overlap = len(ex_terms & doc_ex)
                if matched_id:
                    sc += 25.0 * matched_id
                if overlap:
                    sc += 5.0 * overlap
                # Regex or body substring match for query identifier tokens
                if sc == 0.0 and doc.body:
                    body_low = doc.body.lower()
                    body_hits = sum(1 for t in ex_terms if t in body_low)
                    if body_hits:
                        sc += 1.5 * body_hits
            elif regex_obj is not None and doc.body and regex_obj.search(doc.body):
                sc += 1.0
            if sc > 0.0:
                scores[idx] = sc
        return scores

    def score_b1_bm25(
        self,
        query_text: str,
        *,
        k1: float = 1.2,
        b: float = 0.75,
        q_counts: Counter[str] | None = None,
    ) -> dict[int, float]:
        """B1: Unfielded Robertson-Walker BM25 over flattened function documents."""
        if not self.docs:
            return {}
        counts = q_counts if q_counts is not None else self.tokenize_query(query_text)[1]
        if not counts:
            return {}
        avg_dl = self.avg_flat_len
        scores: dict[int, float] = {}
        for term, qtf in counts.items():
            plist = self.flat_postings.get(term)
            if not plist:
                continue
            idf = self._flat_idf.get(term, 0.0)
            if idf <= 0.0:
                continue
            q_weight = 1.0 + math.log1p(qtf - 1) if qtf > 1 else 1.0
            for doc_idx, tf in plist:
                dl = self.flat_lens[doc_idx]
                denom = tf + k1 * (1.0 - b + b * (dl / avg_dl))
                tf_part = (tf * (k1 + 1.0)) / denom if denom > 0 else 0.0
                scores[doc_idx] = scores.get(doc_idx, 0.0) + idf * q_weight * tf_part
        return scores

    def score_b2_bm25f(
        self,
        query_text: str,
        *,
        k1: float = 1.2,
        b_fields: dict[str, float] | None = None,
        field_weights: dict[str, float] | None = None,
        q_counts: Counter[str] | None = None,
        explain: bool = False,
    ) -> tuple[dict[int, float], dict[int, dict[str, Any]]]:
        """B2: Fielded BM25F over identifier, docstring, filepath, and body."""
        if not self.docs:
            return {}, {}
        counts = q_counts if q_counts is not None else self.tokenize_query(query_text)[1]
        if not counts:
            return {}, {}

        weights = field_weights or DEFAULT_FIELD_WEIGHTS
        b_map = b_fields or {f: 0.75 for f in FIELDS}

        scores: dict[int, float] = {}
        explanations: dict[int, dict[str, Any]] = {}
        # Accumulate pseudo-tf per (doc_idx, term) cleanly via sparse term loops
        for term, qtf in counts.items():
            q_weight = 1.0 + math.log1p(qtf - 1) if qtf > 1 else 1.0
            pseudo_tf: dict[int, float] = {}
            doc_matched_fields: dict[int, list[str]] = {} if explain else {}
            df_union: set[int] = set()

            for f in FIELDS:
                w_f = float(weights.get(f, 1.0))
                if w_f <= 0.0:
                    continue
                plist = self.field_postings[f].get(term)
                if not plist:
                    continue
                b_f = float(b_map.get(f, 0.75))
                avg_l = self.avg_field_lens[f]
                flens = self.field_lens[f]
                for doc_idx, tf in plist:
                    df_union.add(doc_idx)
                    dl_f = flens[doc_idx]
                    norm_tf = tf / (1.0 - b_f + b_f * (dl_f / avg_l))
                    pseudo_tf[doc_idx] = pseudo_tf.get(doc_idx, 0.0) + w_f * norm_tf
                    if explain:
                        doc_matched_fields.setdefault(doc_idx, []).append(f)

            if not df_union:
                continue
            df = len(df_union)
            n = len(self.docs)
            idf = math.log((n - df + 0.5) / (df + 0.5) + 1.0)
            for doc_idx, ptf in pseudo_tf.items():
                term_score = idf * q_weight * (ptf / (k1 + ptf)) if ptf > 0 else 0.0
                scores[doc_idx] = scores.get(doc_idx, 0.0) + term_score
                if explain:
                    info = explanations.setdefault(doc_idx, {"terms": {}})
                    info["terms"][term] = {
                        "score": round(term_score, 4),
                        "fields": doc_matched_fields.get(doc_idx, []),
                    }

        return scores, explanations

    def score_single_field_bm25(
        self,
        field_name: str,
        query_counts: Counter[str],
        *,
        k1: float = 1.2,
        b: float = 0.75,
    ) -> dict[int, float]:
        """Compute single-field BM25 (used by features C1..C4)."""
        if not self.docs or not query_counts or field_name not in FIELDS:
            return {}
        postings = self.field_postings[field_name]
        idf_map = self._field_idf[field_name]
        flens = self.field_lens[field_name]
        avg_l = self.avg_field_lens[field_name]
        scores: dict[int, float] = {}
        for term, qtf in query_counts.items():
            plist = postings.get(term)
            if not plist:
                continue
            idf = idf_map.get(term, 0.0)
            if idf <= 0.0:
                continue
            q_w = 1.0 + math.log1p(qtf - 1) if qtf > 1 else 1.0
            for doc_idx, tf in plist:
                dl = flens[doc_idx]
                denom = tf + k1 * (1.0 - b + b * (dl / avg_l))
                if denom > 0:
                    scores[doc_idx] = scores.get(doc_idx, 0.0) + idf * q_w * (
                        (tf * (k1 + 1.0)) / denom
                    )
        return scores

"""Frozen 41-feature schema (Task B: L1-L8, C1-C12, G1-G14, R1-R7)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

FEATURE_VERSION = "1.0.1"
EXPLORATORY_FILE_PPR_FEATURE = "file_ppr"


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    code: str
    name: str
    group: str  # lexical | code_field | typed_graph | repo_context
    description: str


FROZEN_FEATURES: tuple[FeatureSpec, ...] = (
    # Lexical (L1-L8)
    FeatureSpec("L1", "b2_bm25f_score", "lexical", "Raw BM25F multi-field retrieval score"),
    FeatureSpec("L2", "b2_bm25f_norm", "lexical", "Per-query max-normalised BM25F score in [0,1]"),
    FeatureSpec("L3", "b1_bm25_score", "lexical", "Unfielded flat BM25 score"),
    FeatureSpec(
        "L4", "b0_exact_score", "lexical", "Exact/qualified identifier match baseline score"
    ),
    FeatureSpec(
        "L5", "dense_cosine", "lexical", "Offline [dense] local cosine similarity (0.0 if absent)"
    ),
    FeatureSpec(
        "L6",
        "query_token_coverage",
        "lexical",
        "Fraction of distinct stemmed query tokens found in any candidate field (O16)",
    ),
    FeatureSpec(
        "L7",
        "query_term_coverage",
        "lexical",
        "Fraction of query stems matched in flattened document",
    ),
    FeatureSpec(
        "L8",
        "query_id_exact_overlap",
        "lexical",
        "Jaccard/overlap on unsplit exact query identifiers",
    ),
    # Code-Field (C1-C12)
    FeatureSpec(
        "C1", "field_bm25_identifier", "code_field", "Single-field BM25 on identifier/signature"
    ),
    FeatureSpec("C2", "field_bm25_docstring", "code_field", "Single-field BM25 on docstring"),
    FeatureSpec("C3", "field_bm25_filepath", "code_field", "Single-field BM25 on repo_rel_path"),
    FeatureSpec("C4", "field_bm25_body", "code_field", "Single-field BM25 on function body slice"),
    FeatureSpec("C5", "id_term_coverage", "code_field", "Query stem coverage in identifier field"),
    FeatureSpec("C6", "path_term_coverage", "code_field", "Query stem coverage in filepath field"),
    FeatureSpec("C7", "doc_term_coverage", "code_field", "Query stem coverage in docstring field"),
    FeatureSpec(
        "C8", "has_docstring", "code_field", "Indicator: non-empty docstring or leading comment"
    ),
    FeatureSpec("C9", "is_public_visibility", "code_field", "Indicator: visibility == public"),
    FeatureSpec("C10", "is_test_func", "code_field", "Indicator: function or file flagged is_test"),
    FeatureSpec("C11", "func_loc_code", "code_field", "log1p of function LOC span"),
    FeatureSpec(
        "C12",
        "exact_name_or_qname_hit",
        "code_field",
        "Indicator: query matches function name or qname verbatim",
    ),
    # Typed-Graph (G1-G14, derived from selected --edge-view)
    FeatureSpec(
        "G1",
        "graph_in_degree_calls",
        "typed_graph",
        "Incoming CALLS edge count in active edge_view",
    ),
    FeatureSpec(
        "G2",
        "graph_out_degree_calls",
        "typed_graph",
        "Outgoing CALLS edge count in active edge_view",
    ),
    FeatureSpec(
        "G3", "graph_in_degree_total", "typed_graph", "Total incoming semantic edges across kinds"
    ),
    FeatureSpec(
        "G4", "graph_out_degree_total", "typed_graph", "Total outgoing semantic edges across kinds"
    ),
    FeatureSpec(
        "G5",
        "graph_global_pagerank",
        "typed_graph",
        "Global unfiltered function PageRank scaled by N",
    ),
    FeatureSpec(
        "G6",
        "graph_b4_ppr_score",
        "typed_graph",
        "Query-seeded Personalized PageRank (alpha=0.85) over function graph",
    ),
    FeatureSpec(
        "G7",
        "graph_seed_min_hops",
        "typed_graph",
        "Inverse shortest undirected hop distance 1/(1+d) from top-10 B2 seeds (d<=3)",
    ),
    FeatureSpec(
        "G8",
        "graph_nbr_mean_bm25f",
        "typed_graph",
        "Mean normalised BM25F score of 1-hop graph neighbors",
    ),
    FeatureSpec(
        "G9",
        "graph_nbr_max_bm25f",
        "typed_graph",
        "Max normalised BM25F score among 1-hop graph neighbors",
    ),
    FeatureSpec(
        "G10",
        "graph_in_calls_from_top20",
        "typed_graph",
        "Incoming CALLS/REFERENCES count from top-20 B2 hits",
    ),
    FeatureSpec(
        "G11",
        "graph_out_calls_to_top20",
        "typed_graph",
        "Outgoing CALLS/REFERENCES count to top-20 B2 hits",
    ),
    FeatureSpec(
        "G12",
        "graph_has_inherits_or_implements",
        "typed_graph",
        "Overriding method INHERITS/IMPLEMENTS edge count",
    ),
    FeatureSpec(
        "G13",
        "func_cyclomatic_complexity",
        "typed_graph",
        "log1p static cyclomatic complexity from function_metrics",
    ),
    FeatureSpec(
        "G14",
        "graph_unresolved_or_dyn_out",
        "typed_graph",
        "log1p unresolved + dynamic outgoing call count",
    ),
    # Repo-Context (R1-R7)
    FeatureSpec(
        "R1", "repo_file_func_count", "repo_context", "log1p number of functions in containing file"
    ),
    FeatureSpec(
        "R2",
        "repo_file_b2_mean",
        "repo_context",
        "Mean normalised BM25F across sibling functions in same file",
    ),
    FeatureSpec(
        "R3",
        "repo_file_b2_max",
        "repo_context",
        "Max normalised BM25F among functions in same file",
    ),
    FeatureSpec(
        "R4",
        "repo_class_b2_max",
        "repo_context",
        "Max normalised BM25F among sibling methods in same class",
    ),
    FeatureSpec(
        "R5",
        "repo_file_is_test_ratio",
        "repo_context",
        "Fraction of functions in same file flagged is_test",
    ),
    FeatureSpec(
        "R6",
        "repo_file_import_degree",
        "repo_context",
        "log1p cross-file graph/import connectivity of containing file",
    ),
    FeatureSpec(
        "R7",
        "repo_b2_rank_recip",
        "repo_context",
        "Reciprocal B2 rank 1/(1+rank0), 0.0 if absent from B2 positive hits",
    ),
)

assert len(FROZEN_FEATURES) == 41, f"Expected 41 frozen features, got {len(FROZEN_FEATURES)}"
FEATURE_NAMES: tuple[str, ...] = tuple(f.name for f in FROZEN_FEATURES)
NORM_FEATURE_NAMES: tuple[str, ...] = tuple(f"norm_{f.name}" for f in FROZEN_FEATURES)


def feature_schema_hash() -> str:
    payload = json.dumps(
        [{"code": f.code, "name": f.name, "group": f.group} for f in FROZEN_FEATURES],
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(f"{FEATURE_VERSION}:{payload.decode('utf-8')}".encode()).hexdigest()[:16]

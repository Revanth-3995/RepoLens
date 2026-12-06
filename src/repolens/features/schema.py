"""Frozen 41-feature schema (v1.0.2 — O23 authoritative specification: L1-L8, C1-C12, G1-G14, R1-R7)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

FEATURE_VERSION = "1.0.2"
EXPLORATORY_FILE_PPR_FEATURE = "file_ppr"


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    code: str
    name: str
    group: str  # lexical | code_field | typed_graph | repo_context
    description: str


FROZEN_FEATURES: tuple[FeatureSpec, ...] = (
    # Lexical (L1-L8) — zero graph/edge dependencies (O16)
    FeatureSpec("L1", "bm25_body", "lexical", "Single-field BM25 on function body slice"),
    FeatureSpec("L2", "bm25_name", "lexical", "Single-field BM25 on identifier name/signature"),
    FeatureSpec("L3", "bm25_doc", "lexical", "Single-field BM25 on docstring"),
    FeatureSpec("L4", "bm25_path", "lexical", "Single-field BM25 on repo_rel_path"),
    FeatureSpec(
        "L5",
        "tfidf_cosine",
        "lexical",
        "L2-normalised TF-IDF cosine similarity over concatenated name+docstring+body tokens",
    ),
    FeatureSpec(
        "L6",
        "query_token_coverage",
        "lexical",
        "Fraction of distinct stemmed query tokens found in any candidate field (O16)",
    ),
    FeatureSpec(
        "L7",
        "exact_ident_match",
        "lexical",
        "1.0 if exact unsplit query identifier matches function name or qualified_name else 0.0",
    ),
    FeatureSpec(
        "L8",
        "name_fuzzy_score",
        "lexical",
        "0.5 * token_jaccard + 0.5 * (1 - normalised_edit_distance) over identifier name",
    ),
    # Code-Field (C1-C12)
    FeatureSpec(
        "C1",
        "kind_id",
        "code_field",
        "Numeric kind ID (0=free_function, 1=class_method, 2=class, 3=module)",
    ),
    FeatureSpec(
        "C2",
        "loc_code",
        "code_field",
        "Non-blank non-comment lines of code (function_metrics.loc_code)",
    ),
    FeatureSpec(
        "C3",
        "loc_comment",
        "code_field",
        "Comment lines inside function span (function_metrics.loc_comment)",
    ),
    FeatureSpec(
        "C4",
        "cyclomatic",
        "code_field",
        "Static McCabe cyclomatic complexity (function_metrics.cyclomatic)",
    ),
    FeatureSpec(
        "C5",
        "max_nesting",
        "code_field",
        "Maximum control-flow nesting depth (function_metrics.max_nesting)",
    ),
    FeatureSpec(
        "C6",
        "param_count",
        "code_field",
        "Declared parameter count (function_metrics.param_count)",
    ),
    FeatureSpec(
        "C7",
        "return_count",
        "code_field",
        "Return/yield statement count (function_metrics.return_count)",
    ),
    FeatureSpec(
        "C8",
        "call_count",
        "code_field",
        "Call-expression AST node count inside function (function_metrics.call_count)",
    ),
    FeatureSpec(
        "C9", "is_test", "code_field", "Indicator: function or containing file flagged is_test"
    ),
    FeatureSpec(
        "C10",
        "visibility_ordinal",
        "code_field",
        "Visibility ordinal (unknown=0, private=1, internal=2, package=3, protected=4, public=5)",
    ),
    FeatureSpec(
        "C11", "has_docstring", "code_field", "Indicator: non-empty docstring or leading comment"
    ),
    FeatureSpec(
        "C12",
        "is_trivial",
        "code_field",
        "Indicator: trivial function (loc_code <= 3 and call_count <= 1)",
    ),
    # Typed-Graph (G1-G14, derived strictly from active edge_view; no loc/cyclomatic/CONTAINS/file_path)
    FeatureSpec(
        "G1",
        "undir_seed_dist",
        "typed_graph",
        "Undirected hop distance to nearest top-10 B2 seed over resolved calls/references/inherits/implements (cap k_max+1=4)",
    ),
    FeatureSpec(
        "G2",
        "dir_seed_to_cand_dist",
        "typed_graph",
        "Directed hop distance seed->candidate over resolved calls/references/inherits/implements (cap 4)",
    ),
    FeatureSpec(
        "G3",
        "dir_cand_to_seed_dist",
        "typed_graph",
        "Directed hop distance candidate->seed over resolved calls/references/inherits/implements (cap 4)",
    ),
    FeatureSpec(
        "G4",
        "resolved_in_degree",
        "typed_graph",
        "Incoming resolved semantic edge count (excludes CONTAINS)",
    ),
    FeatureSpec(
        "G5",
        "resolved_out_degree",
        "typed_graph",
        "Outgoing resolved semantic edge count (excludes CONTAINS)",
    ),
    FeatureSpec(
        "G6",
        "weighted_in_degree",
        "typed_graph",
        "Weighted incoming semantic degree including ambiguous edges weighted 1/candidate_count",
    ),
    FeatureSpec(
        "G7",
        "weighted_out_degree",
        "typed_graph",
        "Weighted outgoing semantic degree including ambiguous edges weighted 1/candidate_count",
    ),
    FeatureSpec(
        "G8",
        "typed_degree",
        "typed_graph",
        "Incident inherits + implements + references edge count (resolved + ambiguous)",
    ),
    FeatureSpec(
        "G9",
        "unresolved_dyn_out_frac",
        "typed_graph",
        "Candidate outgoing unresolved+dynamic call-site fraction",
    ),
    FeatureSpec(
        "G10",
        "seeds_within_k_hops",
        "typed_graph",
        "Count of distinct top-10 B2 seeds reachable within <=3 undirected hops over resolved edges",
    ),
    FeatureSpec(
        "G11",
        "simple_paths_from_seeds",
        "typed_graph",
        "Distinct simple directed paths of length <=3 from any seed to candidate (cap 50)",
    ),
    FeatureSpec(
        "G12",
        "graph_b4_ppr_score",
        "typed_graph",
        "Personalized PageRank score from B2 seeds (same PPR as B4)",
    ),
    FeatureSpec(
        "G13",
        "best_path_resolved_frac",
        "typed_graph",
        "Fraction of resolved edges on best (shortest, then most-resolved) seed->candidate path (1.0 if seed, 0.0 if unreachable)",
    ),
    FeatureSpec(
        "G14",
        "tests_in_degree",
        "typed_graph",
        "Incoming TESTS edge count targeting candidate",
    ),
    # Repo-Context (R1-R7)
    FeatureSpec(
        "R1",
        "same_file_best_seed",
        "repo_context",
        "1.0 if candidate is in same file as rank-1 B2 seed else 0.0",
    ),
    FeatureSpec(
        "R2",
        "same_class_best_seed",
        "repo_context",
        "1.0 if candidate shares non-empty enclosing class with rank-1 B2 seed else 0.0",
    ),
    FeatureSpec(
        "R3",
        "dir_tree_dist_best_seed",
        "repo_context",
        "Directory-tree hop distance between candidate file and rank-1 B2 seed file (cap 10.0)",
    ),
    FeatureSpec(
        "R4",
        "parent_module_bm25f",
        "repo_context",
        "BM25F relevance (max B2 score) of enclosing class or module/file",
    ),
    FeatureSpec(
        "R5",
        "sibling_max_name_bm25",
        "repo_context",
        "Max bm25_name score among sibling functions in same class/file",
    ),
    FeatureSpec(
        "R6",
        "import_graph_hop_dist",
        "repo_context",
        "Hop distance between candidate module and rank-1 B2 seed module over resolved IMPORTS (cap 6.0)",
    ),
    FeatureSpec(
        "R7",
        "linked_test_max_name_bm25",
        "repo_context",
        "Max bm25_name score among tests linked to candidate via TESTS edges",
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

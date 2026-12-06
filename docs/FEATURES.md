# RepoLens Frozen 41-Feature Specification (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`)

Every feature row corresponds to one `(query_id, candidate_doc_id)` pair inside the deterministic candidate pool (`M <= 300`). All 41 features are emitted both in raw units and as per-query min-max normalised values (`norm_<feature_name>` in `[0.0, 1.0]`). Auxiliary metadata column `b2_bm25f_score` is kept in memory for candidate ranking tie-breaks but is excluded from the 41 frozen ML feature columns.

## Zero-Leakage & Structural Isolation Guarantees

- **Zero label leakage:** `src/repolens/features/` and `src/repolens/retrieve/` accept **zero** ground-truth labels, qrels, or split labels. Extracted feature matrices and SHA-256 manifests are byte-identical whether or not any qrels files exist on disk.
- **Strict lexical purity (`O16`):** `x_L` (`L1`–`L8`) imports and inspects zero graph edges, edge views, or file-level PPR structures. Any Aider file-level PPR signal (`file_ppr`) lives strictly outside the 41 frozen columns under exploratory family `F` (`B6f`/`B7f` in `X8`).
- **Strict typed-graph isolation (`O23` / `D-5-12`):** `src/repolens/features/graph_features.py` (`G1`–`G14`) consumes ONLY minimal graph edge projections (`GraphFeatureEdge(src, dst, kind, status, candidate_count)`) filtered to the active `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:<drop>:<seed>:<mode>`, or `shuffled:<seed>`). It contains zero `loc_code`, `cyclomatic`, `CONTAINS` edges, or `file_path` fields. Swapping `native` -> `shuffled:<seed>` preserves node degrees (`G4`–`G8`, `G14`) while perturbing seed distances, paths, and PPR (`G1`–`G3`, `G10`–`G13`).

---

## Lexical Group (`L1`–`L8`, 8 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `L1` | `bm25_body` | Single-field Robertson-Walker BM25 over verified function body tokens | `0.0` |
| `L2` | `bm25_name` | Single-field BM25 over identifier `name`, `qualified_name`, `signature` | `0.0` |
| `L3` | `bm25_doc` | Single-field BM25 over `docstring` / leading comment | `0.0` |
| `L4` | `bm25_path` | Single-field BM25 over `repo_rel_path` | `0.0` |
| `L5` | `tfidf_cosine` | L2-normalised TF-IDF cosine similarity over concatenated `name + docstring + body` tokens | `0.0` |
| `L6` | `query_token_coverage` | Fraction of distinct stemmed query tokens found in any candidate field (`O16` pure lexical) | `0.0` |
| `L7` | `exact_ident_match` | `1.0` if unsplit exact query identifier matches candidate `name` or `qualified_name` (case-insensitive exact match) else `0.0` | `0.0` |
| `L8` | `name_fuzzy_score` | `0.5 * token_jaccard(q_toks, name_toks) + 0.5 * (1.0 - edit_dist(q_ident, name) / max(len(q_ident), len(name)))` | `0.0` |

## Code-Field Group (`C1`–`C12`, 12 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `C1` | `kind_id` | Numeric symbol kind ID (`0=free_function`, `1=class_method`, `2=class`, `3=module`) | `0.0` |
| `C2` | `loc_code` | Non-blank non-comment lines of code (`function_metrics.loc_code`, fallback span lines) | `0.0` |
| `C3` | `loc_comment` | Comment lines inside function span (`function_metrics.loc_comment`) | `0.0` |
| `C4` | `cyclomatic` | Static McCabe cyclomatic complexity (`function_metrics.cyclomatic`) | `1.0` default |
| `C5` | `max_nesting` | Maximum control-flow nesting depth (`function_metrics.max_nesting`) | `0.0` |
| `C6` | `param_count` | Declared parameter count (`function_metrics.param_count`) | `0.0` |
| `C7` | `return_count` | Return/yield statement count (`function_metrics.return_count`) | `0.0` |
| `C8` | `call_count` | Call-expression AST node count inside function (`function_metrics.call_count`) | `0.0` |
| `C9` | `is_test` | `1.0` if function or containing file flagged `is_test` else `0.0` | `0.0` |
| `C10` | `visibility_ordinal` | Visibility ordinal (`unknown=0`, `private=1`, `internal=2`, `package=3`, `protected=4`, `public=5`) | `0.0` |
| `C11` | `has_docstring` | `1.0` if non-empty docstring or leading comment else `0.0` | `0.0` |
| `C12` | `is_trivial` | `1.0` if `loc_code <= 3 and call_count <= 1` else `0.0` | `0.0` |

## Typed-Graph Group (`G1`–`G14`, 14 features; respects `--edge-view`)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `G1` | `undir_seed_dist` | Undirected shortest hop distance from nearest top-10 B2 seed over resolved `CALLS`/`REFERENCES`/`INHERITS`/`IMPLEMENTS` (cap `k_max + 1 = 4.0`) | `4.0` if unreachable |
| `G2` | `dir_seed_to_cand_dist` | Directed shortest hop distance `seed -> candidate` over resolved `CALLS`/`REFERENCES`/`INHERITS`/`IMPLEMENTS` (cap `4.0`) | `4.0` if unreachable |
| `G3` | `dir_cand_to_seed_dist` | Directed shortest hop distance `candidate -> seed` over resolved `CALLS`/`REFERENCES`/`INHERITS`/`IMPLEMENTS` (cap `4.0`) | `4.0` if unreachable |
| `G4` | `resolved_in_degree` | Incoming resolved semantic edge count (`CALLS`/`REFERENCES`/`INHERITS`/`IMPLEMENTS`; excludes `CONTAINS`) | `0.0` |
| `G5` | `resolved_out_degree` | Outgoing resolved semantic edge count (`CALLS`/`REFERENCES`/`INHERITS`/`IMPLEMENTS`; excludes `CONTAINS`) | `0.0` |
| `G6` | `weighted_in_degree` | Sum over incoming semantic edges of `1.0` (if `resolved`) + `1.0 / candidate_count` (if `ambiguous`) | `0.0` |
| `G7` | `weighted_out_degree` | Sum over outgoing semantic edges of `1.0` (if `resolved`) + `1.0 / candidate_count` (if `ambiguous`) | `0.0` |
| `G8` | `typed_degree` | Incident `INHERITS + IMPLEMENTS + REFERENCES` edge count (resolved + ambiguous) | `0.0` |
| `G9` | `unresolved_dyn_out_frac` | Outgoing `(UNRESOLVED + DYNAMIC)` call-site count divided by total outgoing calls (or `call_count` fallback) | `0.0` if no outgoing calls |
| `G10` | `seeds_within_k_hops` | Distinct top-10 B2 seeds reachable within `<= 3` undirected hops over resolved semantic edges | `0.0` |
| `G11` | `simple_paths_from_seeds` | Distinct simple directed paths of length `<= 3` (`seed -> ... -> candidate`, capped at `50`; cap flag recorded in `manifest.json`) | `0.0` |
| `G12` | `graph_b4_ppr_score` | Personalized PageRank score from B2 seeds (`alpha=0.85`, max-normalised, identical kernel to B4) | `0.0` |
| `G13` | `best_path_resolved_frac` | Resolved-edge fraction along the best (shortest, then highest resolved-fraction) directed `seed -> candidate` path over resolved+ambiguous edges (`1.0` if seed) | `0.0` if unreachable |
| `G14` | `tests_in_degree` | Incoming `TESTS` edge count targeting candidate | `0.0` |

## Repo-Context Group (`R1`–`R7`, 7 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `R1` | `same_file_best_seed` | `1.0` if candidate shares `file_id` with rank-1 B2 seed else `0.0` | `0.0` |
| `R2` | `same_class_best_seed` | `1.0` if candidate shares non-empty enclosing `CONTAINS` parent class with rank-1 B2 seed else `0.0` | `0.0` |
| `R3` | `dir_tree_dist_best_seed` | Directory-tree hop distance between candidate file and rank-1 B2 seed file (cap `10.0`) | `10.0` if seed missing |
| `R4` | `parent_module_bm25f` | Max B2 BM25F score of enclosing class or module/file context | `0.0` |
| `R5` | `sibling_max_name_bm25` | Max `bm25_name` score (`L2`) among sibling functions in the same enclosing class/file (excluding self) | `0.0` |
| `R6` | `import_graph_hop_dist` | Shortest undirected hop distance between candidate module and rank-1 B2 seed module over resolved `IMPORTS` edges (cap `6.0`) | `6.0` if disconnected |
| `R7` | `linked_test_max_name_bm25` | Max `bm25_name` score (`L2`) among test functions linked to candidate via resolved `TESTS` edges | `0.0` |

---

## Revision History (`v1.0.1` -> `v1.0.2`, `O23` / `D-5-12`)

During independent audit (`OD-1`), schema `1.0.1` (`58a3ada6e322a016`) was found to have drifted from the original locked specification (e.g., lexical BM25 scores placed inside `C1`–`C7`, `cyclomatic` placed in `G13`, and structural `loc_code` placed inside graph normalization). Decision `D-5-12` (`O23`) restored the exact authoritative 41 slots above (`8 + 12 + 14 + 7 = 41`, hash `81860d5e8db45b9e`) before collecting any human labels or running `--stage final`:

- **`L1`–`L8`:** Replaced redundant rank-normalized B0/B1/B2/dense surrogates with single-field BM25 (`bm25_body`, `bm25_name`, `bm25_doc`, `bm25_path`), `tfidf_cosine`, pure `query_token_coverage`, `exact_ident_match`, and `name_fuzzy_score`.
- **`C1`–`C12`:** Replaced misplaced lexical field BM25/coverage columns with AST/complexity/code attributes (`kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial`).
- **`G1`–`G14`:** Removed `cyclomatic` (`G13`) and neighbor BM25 leakage; restored pure topology (`undir_seed_dist`, directed distances, resolved & weighted degrees, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, `simple_paths_from_seeds`, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree`) inside isolated `graph_features.py`.
- **`R1`–`R7`:** Replaced aggregate file stats with seed-relative & structural context (`same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25`).

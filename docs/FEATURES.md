# RepoLens Frozen 41-Feature Specification (`FEATURE_VERSION = 1.0.0`)

Every feature row corresponds to one `(query_id, candidate_doc_id)` pair inside the deterministic candidate pool (`M <= 300`). All 41 features are emitted both in raw units and as per-query min-max normalised values (`norm_<feature_name>` in `[0.0, 1.0]`).

## Zero-Leakage Guarantee

- `src/repolens/features/` and `src/repolens/retrieve/` accept **zero** ground-truth labels, qrels, or split labels.
- Extracted feature matrices and SHA-256 manifests are byte-identical whether or not any qrels files exist on disk.
- Graph features (`G1`–`G14`) strictly consume the active `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:<drop>:<seed>:<mode>`, or `shuffled:<seed>`). Swapping `--edge-view native` to `--edge-view shuffled:<seed>` alters `G6`–`G11` while keeping `L*`, `C*`, and per-node degree distributions (`G1`–`G4`) identical.

---

## Lexical Group (`L1`–`L8`, 8 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `L1` | `b2_bm25f_score` | Raw 4-field BM25F (`identifier`, `docstring`, `filepath`, `body`, weights `3.0/2.0/1.5/1.0`, `k1=1.2, b=0.75`) | `0.0` if no query token hits |
| `L2` | `b2_bm25f_norm` | `L1 / max_{c in doc} L1(c)` over positive B2 hits | `0.0` if max is `0.0` |
| `L3` | `b1_bm25_score` | Unfielded Robertson-Walker BM25 over flattened document tokens | `0.0` if no token hits |
| `L4` | `b0_exact_score` | Exact/qualified name, identifier token, and body literal match score | `0.0` if no literal match |
| `L5` | `dense_cosine` | Cosine similarity from offline `[dense]` sentence-transformer index (`local_files_only=True`) | `0.0` when `--dense` omitted or `[dense]` unavailable |
| `L6` | `b4a_aider_file_ppr` | Aider-style file-graph Personalized PageRank blended with `L2` (`(1-0.35)*L2 + 0.35*norm(FilePPR)`) | `0.0` if no seeds/hits |
| `L7` | `query_term_coverage` | `\|matched_query_stems(flat)\| / max(1, \|query_stems\|)` | `0.0` |
| `L8` | `query_id_exact_overlap` | `\|q_exact_idents ∩ doc_exact_idents\| / max(1, \|q_exact_idents\|)` | `0.0` if query has no identifiers |

## Code-Field Group (`C1`–`C12`, 12 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `C1` | `field_bm25_identifier` | Single-field BM25 on `(name, qualified_name, signature)` | `0.0` |
| `C2` | `field_bm25_docstring` | Single-field BM25 on `docstring` / leading comment | `0.0` if docstring empty |
| `C3` | `field_bm25_filepath` | Single-field BM25 on `repo_rel_path` | `0.0` |
| `C4` | `field_bm25_body` | Single-field BM25 on `SourceReader`-verified function body | `0.0` |
| `C5` | `id_term_coverage` | Query stem coverage in identifier field | `0.0` |
| `C6` | `path_term_coverage` | Query stem coverage in filepath field | `0.0` |
| `C7` | `doc_term_coverage` | Query stem coverage in docstring field | `0.0` |
| `C8` | `has_docstring` | `1.0` if non-empty docstring else `0.0` | `0.0` |
| `C9` | `is_public_visibility` | `1.0` if `node.visibility == 'public'` else `0.0` | `0.0` |
| `C10` | `is_test_func` | `1.0` if function or containing file flagged `is_test` else `0.0` | `0.0` |
| `C11` | `func_loc_code` | `log1p(function_metrics.loc_code)` (falls back to line span `end_line - start_line + 1`) | `log1p(1)` minimum |
| `C12` | `exact_name_or_qname_hit` | `1.0` if lowercased `name` or `qualified_name` occurs verbatim in lowercased query | `0.0` |

## Typed-Graph Group (`G1`–`G14`, 14 features; respects `--edge-view`)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `G1` | `graph_in_degree_calls` | Incoming resolved `CALLS` count in active `edge_view` | `0.0` |
| `G2` | `graph_out_degree_calls` | Outgoing resolved `CALLS` count in active `edge_view` | `0.0` |
| `G3` | `graph_in_degree_total` | Incoming edge count across all non-`CONTAINS` kinds | `0.0` |
| `G4` | `graph_out_degree_total` | Outgoing edge count across all non-`CONTAINS` kinds | `0.0` |
| `G5` | `graph_global_pagerank` | Unfiltered function-graph PageRank (`alpha=0.85`) multiplied by `N_docs` | `0.0` only if `N_docs == 0` |
| `G6` | `graph_b4_ppr_score` | Per-query max-normalised Personalized PageRank (`alpha=0.85`, top-20 B2 seeds weighted by `L2`) | `0.0` if zero mass |
| `G7` | `graph_seed_min_hops` | `1 / (1 + d)` for shortest undirected hop distance `d <= 3` from top-10 B2 seeds | `0.0` if `d > 3` or disconnected |
| `G8` | `graph_nbr_mean_bm25f` | Mean `L2` of 1-hop undirected neighbors in `edge_view` | `0.0` if isolated |
| `G9` | `graph_nbr_max_bm25f` | Max `L2` among 1-hop undirected neighbors in `edge_view` | `0.0` if isolated |
| `G10` | `graph_in_calls_from_top20` | Count of incoming edges from top-20 B2 hits | `0.0` |
| `G11` | `graph_out_calls_to_top20` | Count of outgoing edges to top-20 B2 hits | `0.0` |
| `G12` | `graph_has_inherits_or_implements` | Count of overriding method `INHERITS`/`IMPLEMENTS` links | `0.0` |
| `G13` | `func_cyclomatic_complexity` | `log1p(function_metrics.cyclomatic)` | `0.0` if unavailable |
| `G14` | `graph_unresolved_or_dyn_out` | `log1p(unresolved_out_calls + dynamic_out_calls)` | `0.0` |

## Repo-Context Group (`R1`–`R7`, 7 features)

| Code | Column | Formula & Input Fields | Missing / Zero Behaviour |
|---|---|---|---|
| `R1` | `repo_file_func_count` | `log1p(#functions in containing file)` | `0.0` |
| `R2` | `repo_file_b2_mean` | Mean `L2` across all functions in the same file | `0.0` |
| `R3` | `repo_file_b2_max` | Max `L2` among functions in the same file | `0.0` |
| `R4` | `repo_class_b2_max` | Max `L2` among sibling methods of the enclosing class | `0.0` for top-level functions |
| `R5` | `repo_file_is_test_ratio` | Fraction of functions in the same file with `is_test == True` | `0.0` |
| `R6` | `repo_file_import_degree` | `log1p(degree)` of containing file in cross-file graph (`IMPORTS`/`CALLS`/`INHERITS`/`REFERENCES`) | `0.0` |
| `R7` | `repo_b2_rank_recip` | `1 / (1 + rank0_b2)` where `rank0_b2` is 0-based B2 rank | `0.0` if not in B2 positive hits |

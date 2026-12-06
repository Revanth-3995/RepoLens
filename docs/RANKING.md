# RepoLens Supervised Ranking Architecture (`repolens.rank`)

This document specifies the Phase 4 deterministic supervised ranking pipeline, candidate-pool integration, leak-proof dataset contract, and fixed learner protocols (`O9`, `O10`, `O11`, `O15`).

---

## 1. Feature Family Partition & Reserved Systems (`O9`)

Every candidate `(query, function)` pair inside a candidate pool has 41 frozen base features (`features/schema.py`, `FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) plus 2 optional pool-only dense similarity features (`D`):

| Family | Count | Features | Source & Notes |
|---|---|---|---|
| `L` (Lexical) | 8 | `bm25_body`, `bm25_name`, `bm25_doc`, `bm25_path`, `tfidf_cosine`, `query_token_coverage`, `exact_ident_match`, `name_fuzzy_score` | Pure lexical signals (`features/lexical.py`, zero graph/edge imports per `O16`) |
| `C` (Code Field) | 12 | `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial` | Pure AST/complexity/code attributes, zero graph edges |
| `R` (Repo Context) | 7 | `same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25` | Seed-relative file/class/directory/import & sibling/test context |
| `G` (Typed Graph) | 14 | `undir_seed_dist`, `dir_seed_to_cand_dist`, `dir_cand_to_seed_dist`, `resolved_in_degree`, `resolved_out_degree`, `weighted_in_degree`, `weighted_out_degree`, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, `simple_paths_from_seeds`, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree` | Derived strictly from active `--edge-view` (`native`, `naive_name`, `pycg`, `kinds:...`, `degrade:...`, `shuffled:...`); isolated in `features/graph_features.py` (`O23`) with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path` |
| `D` (Dense Pool) | 2 | `dense_pool_cosine`, `dense_pool_zscore` | Computed **on the candidate pool only** via `score_pool_dense(...)` so full-repo neural indexing is unnecessary |

Reserved system configurations:
- **`B6`** = `L + C + R` (`27` features — primary non-graph supervised baseline)
- **`B7`** = `L + C + R + G` (`41` features — primary RepoLens typed-graph ranker)
- **`B6a`** = `L + C` (`20`), **`B7a`** = `L + C + G` (`34`)
- **`B6d`** = `L + C + R + D` (`29`), **`B8`** = `L + C + R + G + D` (`43`)
- **`X8` Exploratory File-PPR Check (`O16`)**: `B6f = L + C + R + file_ppr` (`28`) and `B7f = L + C + R + G + file_ppr` (`42`), reported separately and labelled exploratory.
- **`X2` 8-subset grid**: `{L, L+C, L+R, L+G, L+C+R, L+C+G, L+R+G, L+C+R+G}`

---

## 2. Leak-Proof Dataset & Feature Invariance Contract

1. `features/` and `retrieve/` modules **never** import or read qrels/labels. Feature extraction (`extract_query_candidate_features`) is strictly deterministic and label-invariant.
2. `repolens.rank.dataset.build_rank_dataset` is the **sole** join point between candidate feature matrices and labels/qrels. Unjudged candidates inside a pool receive `relevance = 0`.
3. `guard_test_split(...)` refuses any dataset containing `ml_split = test` repositories unless `--final` is passed explicitly and records all access in `bench/test_access.log`.
4. Datasets lacking `bench/labels/final.jsonl` or containing `< 100` judged questions or marked `--weak` carry `"pilot": true`.
5. **Zero-positive queries (`O11`)**: Queries with zero positive (`grade >= 1`) candidates inside the candidate pool are dropped from supervised training/validation loss (`for_training=True`) and **retained** at evaluation (`for_training=False`).

---

## 3. Learners, Nested CV, and Primary Learner Selection (`O10`)

- **Outer CV**: 5-fold repo-grouped CV across the 22 `TRAINVAL` repos (`bench/splits.json`, `folds`). No repository ever appears in both training and validation/test sets (`assert_repo_disjoint`).
- **Inner CV**: Up to 4 repo-grouped inner folds inside each outer training split. `StandardScaler` (for LR) is fit **exclusively inside each training fold**.
- **Learners & Fixed Grids (`seed=20260101`)**:
  - `lr`: L2-regularised `LogisticRegression(class_weight="balanced", solver="lbfgs", max_iter=1000)` over `C in {0.01, 0.1, 1.0, 10.0}`.
  - `lgbm_gbdt`: `LGBMClassifier(objective="binary")` with `num_threads=1, deterministic=True, force_col_wise=True`; tight grid `num_leaves in {4,8}`, `min_data_in_leaf in {20,50}`, `learning_rate in {0.03,0.1}`, `feature_fraction in {0.7,1.0}`, `lambda_l2 in {1.0,10.0}`; early stopping up to `300` trees. (Plus exploratory continuous `lgbm_reg`).
  - `lgbm_ranker`: `LGBMRanker(objective="lambdarank", label_gain=[0, 1, 3], lambdarank_truncation_level=20, eval_at=[10])`, grouped strictly by contiguous query boundaries, same deterministic grid.
- **Primary Learner Rule (`O10`)**: Pick the single learner in `{lr, lgbm_gbdt, lgbm_ranker}` maximizing `(mean_inner_ndcg10(B6) + mean_inner_ndcg10(B7)) / 2` over all outer folds of `TRAINVAL`.
- **Serialization & Determinism**: Trained artifacts (`TrainedRanker`) save strictly to pure deterministic JSON (`scaler` + `coef`/`intercept` or LightGBM `model_to_string()`), yielding byte-identical model files and SHA-256 hashes across repeat runs. `explain_contributions` exposes exact `coef * x_scaled` (LR) or TreeSHAP `pred_contrib=True` feature attributions (LightGBM).

---

## 4. End-to-End Inference Ordering (`O11`, `O15`)

At evaluation/inference time (`score_query_end_to_end`):
1. Score all pooled candidates (`A5` union pool, deterministic cap `300`; or `bm25only` top-100 for `C2`) and sort descending by `(-model_score, -b2_bm25f_score, doc_id)`.
2. For `end_to_end` (`O15`), append all unpooled repository functions in deterministic `B2` (`BM25_symbol`) order so recall metrics accurately penalize unpooled gold functions.
3. For `fixed_pool` diagnostics (`E6`), evaluate strictly within pooled candidates.


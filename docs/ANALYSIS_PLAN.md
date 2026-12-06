# RepoLens Phase 4 Pre-Registered Statistical & Experimental Analysis Plan

> [!IMPORTANT]
> This analysis plan is authored **before** any human-annotated Phase 4 dataset or `TEST` evaluation runs exist (`0` human questions and `0` human labels at authoring time). Per Task D1 and Task F, `--stage final` (`repolens exp final-test --final` and `--stage final` report generation) **refuses to run** unless the `SIGNED:` trailer at the bottom of this file equals the exact SHA-256 digest of this document excluding the `SIGNED:` line.

---

## 1. Research Question & Primary Hypotheses

**RQ-B**: *Does adding typed repository-graph features (`x_G`) to a supervised ranker improve retrieval of evidence-bearing functions on unseen repositories, versus lexical-only (`B0`–`B3`), lexical+context+structural non-graph (`B6`), and graph-diffusion baselines (`B4`/`B4a`); how much of the gain survives incomplete static analysis (`E4`); and is the gain genuinely structural (`E2`) or an artefact of candidate expansion (`E6`)?*

### 1.1 Confirmatory Hypothesis Family (`alpha = 0.05`, Holm–Bonferroni corrected)

All confirmatory tests are evaluated on the primary metric **NDCG@10** (graded relevance `0, 1, 2`), primary pool (`A5` union capped at `300`, `O11`), primary end-to-end scoring rule (`O15`), and primary edge view (`native`, `O13`), using the primary learner chosen solely inside `TRAINVAL` inner CV (`O10`):

| ID | Contrast | Null Hypothesis | Confirmatory Metric & Primary Population |
|---|---|---|---|
| `H1` | `B7` (`L+C+R+G`) vs `B6` (`L+C+R`) | `Delta NDCG@10(B7 - B6) = 0` | OOF 22 `TRAINVAL` repos (primary estimate); 8 `TEST` repos (single replication) |
| `H1b` | `B7` (`L+C+R+G`) vs `B3` (`BM25F + 1-hop`) | `Delta NDCG@10(B7 - B3) = 0` | Same |
| `H1c` | `B7` (`L+C+R+G`) vs `B4` (`BM25F + PageRank`) | `Delta NDCG@10(B7 - B4) = 0` | Same |

Holm–Bonferroni step-down adjustment is applied across `{H1, H1b, H1c}` so family-wise Type-I error does not exceed `0.05`. Both two-stage cluster bootstrap 95% confidence intervals (10,000 resamples with fixed seed `20260101`: resample repositories with replacement, then queries within sampled repositories) and paired two-sided Wilcoxon signed-rank p-values on per-repository mean differences (supplemented by paired cluster-bootstrap p-values) are reported.

### 1.2 Pre-Registered Secondary Hypotheses

- **`H2` (Interaction Contrast — Structural Gain Where Lexical Matching Is Weakest)**:
  `Delta_B7_B6` is larger on **non-identifier-bearing** queries than identifier-bearing queries, and larger on **multi-file** evidence questions (`>= 2` gold files) than single-file questions. Tested via cluster-bootstrap 95% CI on the interaction contrast `(Mean_nonid(B7 - B6) - Mean_id(B7 - B6))` and `(Mean_multifile(B7 - B6) - Mean_singlefile(B7 - B6))`.
- **`H3_dense` / Dense Marginal Value (`E7`)**:
  Within the primary candidate pool (`O9`, dense scores computed strictly inside the pool to keep candidate generation fast & isolated), does `B8` (`B7 + 2 dense features`) still outperform `B6d` (`B6 + 2 dense features`)? Tested with cluster-bootstrap 95% CI on `Delta NDCG@10(B8 - B6d)`.
- **`H3` (Evidence Validity Audit — `E8`, Descriptive Pre-Registered Protocol per `O18`)**:
  Descriptive evaluation of deterministic evidence bundle factual accuracy on `150` sampled bundles (`min 100`) drawn strictly from `TRAINVAL` OOF top-3 `B7` results stratified by `language x path_length (1,2,3,none) x weakest_edge_confidence (high/medium/low) x tier (resolved/possible/none)`, with `25%` independent dual-auditor overlap. Dual-audited human verdicts on every edge (`CORRECT / WRONG_TARGET / NO_SUCH_EDGE / CANNOT_DETERMINE`) and template statement (`SUPPORTED / UNSUPPORTED / CANNOT_DETERMINE`) yield **edge precision** (overall and by method, confidence, language, edge kind), **path validity rate** (all edges `CORRECT`), **unsupported-statement rate**, **`NO_RESOLVED_PATH` rate**, Wilson 95% CIs, repo-cluster bootstrap CIs, and overlap $\kappa$. **No pass/fail threshold is pre-specified**; reported descriptively and compared against Phase 2 per-confidence calibration.
- **`C1` / `C1b` Placebos (`E2`)**:
  Under `C1` (randomly permuting the 14 `x_G` features across candidates within each query using 5 fixed seeds while keeping the pool identical), the gain `Delta NDCG@10(C1 - B6)` must collapse toward `0`; similarly for `C1b` (shuffling across candidate pools).
- **`E4` Degraded-Graph & Cross-Resolver Sensitivity**:
  Monotonic change across `{0%, 20%, 40%, 60%}` edge dropout (random edge removal, call-only removal, resolved-to-unresolved status degradation across 5 seeds) and across `{native, naive_name, pycg}`, tested with both rebuilt candidate pools (`P-deploy`) and fixed native pools (`P-same`).

---

## 2. Frozen System & Feature Definitions (`O9`)

Feature vector families (41 base features frozen in Phase 3, `features/schema.py`, plus 2 pool-only dense features `D1, D2`):
- **`L`** (`8`): `x_L` (`L1..L8`: single-field BM25 on `body`, `name`, `doc`, `path`, `tfidf_cosine`, `query_token_coverage` per `O16`, `exact_ident_match`, `name_fuzzy_score`; pure lexical, zero graph/edge inputs)
- **`C`** (`12`): `x_C` (`C1..C12`: `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial`)
- **`G`** (`14`): `x_G` (`G1..G14`: undirected & directed seed hop distances, resolved & ambiguous-weighted degrees, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, bounded simple paths, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree`; physically isolated from `loc`/`cyclomatic`/`CONTAINS`/`file_path` per `O23`)
- **`R`** (`7`): `x_R` (`R1..R7`: `same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25`)
- **`D`** (`2`, pool-only in `B6d`/`B8`): `D1` (dense cosine similarity with query), `D2` (within-pool z-score / min-max normalised dense similarity)

Reserved systems:
- Unsupervised Phase 3 baselines: `B0` (`ripgrep`), `B1` (`BM25`), `B2` (`BM25_symbol`), `B3` (`BM25F`), `B4` (`BM25F+PageRank`), `B4a` (`BM25F+TypedPageRank`), `B5` (`Dense` when available).
- Supervised Phase 4 models:
  - `B6` = `L + C + R` (27 non-graph features)
  - `B7` = `L + C + R + G` (41 features — primary RepoLens ranker)
  - `B6a` = `L + C` (20 features)
  - `B7a` = `L + C + G` (34 features)
  - `B6d` = `L + C + R + D` (29 features)
  - `B8` = `L + C + R + G + D` (43 features)
  - 8-subset family grid (`X2`): `{L, L+C, L+R, L+G, L+C+R, L+C+G, L+R+G, L+C+R+G}`
  - Exploratory (`X8`, `O16`): `B6f = L + C + R + file_ppr` (`28`), `B7f = L + C + R + G + file_ppr` (`42`), reported separately as exploratory file-level graph sensitivity.
  - Controls: `C1` (5-seed `x_G` permutation within query), `C1b` (5-seed `x_G` permutation across pool + features), `C2` (`B7` trained/scored on `BM25F` top-100-only pool instead of `A5` union pool)

---

## 3. Learner Selection & Hyperparameter Protocol (`O10`)

Three learner families are compared on identical repo-grouped nested CV splits:
1. **Logistic Regression (`lr`)**: Standardisation fit **strictly inside each outer/inner training fold** (`StandardScaler`), `class_weight="balanced"`, binary positive label `(grade > 0)`, L2 penalty `C in {0.01, 0.1, 1.0, 10.0}`.
2. **LightGBM GBDT (`lgbm_gbdt`)**: Deterministic single-thread flags (`num_threads=1, deterministic=True, force_col_wise=True, random_state=seed`). Primary binary objective (`y > 0`) plus exploratory continuous regression (`y in {0, 1, 2}`). Grid: `num_leaves in {4, 8}`, `min_data_in_leaf in {20, 50}`, `learning_rate in {0.03, 0.1}`, `feature_fraction in {0.7, 1.0}`, `lambda_l2 in {1.0, 10.0}`, early stopping inside inner validation folds up to `300` trees (with graceful deterministic fallback if tiny folds have insufficient positives/samples for a non-empty validation split).
3. **LightGBM LambdaMART (`lgbm_ranker`)**: `objective="lambdarank"`, `label_gain=[0, 1, 3]`, `lambdarank_truncation_level=20`, `eval_at=[10]`, grouped by `qid`, same tight hyperparameter grid and deterministic flags.

**Primary Learner Selection Rule (`O10`)**:
Inside 5-fold outer repo-grouped CV on the 22 `TRAINVAL` repos (4-fold inner grouped CV over the remaining 4 outer-train folds), the **single primary learner** is selected as the learner achieving the highest **mean inner-CV `NDCG@10` averaged equally across `B6` and `B7`** across all 5 outer folds. This choice is locked prior to `final-test`. All three learners are still reported in `X1` (`T-B13`).

---

## 4. Candidate Pool, Zero-Positive Queries & End-to-End Scoring (`O11`, `O15`)

- **Primary candidate pool (`O11`)**: `A5` union pool (`BM25F top-100 union B2 top-50 union 1-hop typed expansion`, deterministic cap `300` sorted stably by seed rank and `doc_id`).
- **Secondary candidate pool**: `bm25only` (`BM25F top-100` only, used in `E6 / C2`).
- **Training filter**: Queries with **zero** positive (`grade >= 1`) candidates inside their candidate pool are excluded from supervised training/validation loss (especially required by pairwise/listwise objectives), **never dropped from evaluation**.
- **End-to-end scoring (`O15`)**: At inference time for every query `q`:
  1. Pooled candidates (`<= 300`) are ranked descending by the model's predicted relevance score (ties broken deterministically by `-bm25f_score, doc_id`).
  2. All remaining functions in the repository outside the pool are appended in deterministic `B2` (`BM25_symbol`) order so recall over unpooled gold functions is faithfully measured end-to-end without hidden truncation bias.
  3. Primary reporting shows `end_to_end` (`E1`), alongside `fixed_pool` diagnostics in `E6`.

---

## 5. Evaluation Splits, Metrics & Data Quality Exclusions

- **Splits (`bench/splits.json`, `O2-AMENDMENT`)**:
  - `TRAINVAL`: 22 repositories in 5 stratified repo-grouped folds (`0..4`).
  - `TEST` (held-out, single-shot `--stage final` only): 8 repositories (`axios, cobra, javapoet, ky, libuv, rich, spdlog, typer`) under `O2-AMENDMENT`, with explicit C++ macro-header partial-parse exception recorded for `spdlog` in `bench/splits.json` (`fmt` moved to `TRAINVAL` fold 4).
  - `WEAK_ONLY`: 12 repositories restricted exclusively to optional weak-supervision augmentation (`X5`), strictly non-test.
- **Exclusion & Flagging Rules**:
  1. **No grade-2 gold**: Questions lacking any adjudicated `grade == 2` document are retained in descriptive corpus counts, excluded from primary `NDCG@10` when no positive gold exists (if `max_grade == 0`), and analyzed separately under `grade == 2 only` binary strictness sensitivity in `E1`.
  2. **High unindexed gold (>30%)**: Repositories where `unindexed_gold / total_gold > 0.30` (gold functions missed by parser/index) are explicitly flagged in benchmark audit tables (`E6` / `T-B12`) and evaluated both in the main cohort and in a sensitivity subset excluding `unindexed_gold > 0.30`.
  3. **Kappa threshold**: Final adjudicated benchmark must meet `Fleiss/Cohen kappa >= 0.60` on the double-annotated subset or contain complete third-party adjudication records; otherwise `--stage final` refuses.

---

## 6. Statistical Power, Minimum Detectable Effect & Negative-Result Criteria

- Prior to final evaluation, `repolens qa power` / `repolens exp power` estimates the Minimum Detectable Effect (`MDE`) for `Delta NDCG@10` given the observed per-repo query count and intraclass correlation (`ICC`) at `80%` power and Holm-adjusted two-sided `alpha`. If observed `MDE > 0.07` `NDCG@10`, reports prominently display a statistical-power caution noting underpowered small-effect detection.
- **Criteria for Support vs Null / Negative Result**:
  - **Strong Support**: `H1` (`B7 > B6`), `H1b` (`B7 > B3`), and `H1c` (`B7 > B4`) all reject null after Holm correction (`p_holm < 0.05`) in OOF `TRAINVAL` and show consistent positive sign on `TEST`, AND `C1` shuffle placebo collapses `Delta(C1 - B6)` near `0`, AND gain is not explained purely by candidate expansion (`E6`).
  - **Partial / Structural-Regime Support**: Overall `H1` is small or borderline, while `H2` confirms substantial positive gain specifically on non-identifier or multi-file queries, or dense retrieval (`B8 vs B6d`) narrows the marginal gain of static graph features.
  - **Null / Negative Result**: `H1` fails Holm-adjusted significance (`p_holm >= 0.05` or 95% CI straddles `0`), OR `B7` fails to separate from `C1` shuffled controls, OR `E6` reveals gains arise solely from candidate pooling rather than `x_G` ranking. In any of these cases, the negative result is reported as the primary finding without post-hoc hyperparameter dredging or `TEST` tuning.

---

## 7. Pre-Registered Output Inventory (`T-B1`–`T-B15`, `F-B1`–`F-B7`)

| ID | Artifact | Purpose |
|---|---|---|
| `T-B1` | Benchmark summary (`by repo/language/fold`, `TEST` vs `TRAINVAL`) | Corpus balance, query counts, kappa & exclusion flags |
| `T-B2` | `E1` main table (`B0`–`B7`, `OOF` & `final-test` rows) | Primary `NDCG@10`, `MRR@10`, `Recall@10/20`, `P@5` |
| `T-B3` | Holm–Bonferroni hypothesis test summary (`H1`, `H1b`, `H1c`, `H2`) | Cluster-bootstrap CIs, per-repo Cohen's `d`, Wilcoxon & Holm p-values |
| `T-B4` | `E2` structural controls (`B6`, `B7`, `C1` 5-seed, `C1b`) | Proves gain comes from real topology, not feature dimensionality |
| `T-B5` | `E3` edge-kind leave-one-in / leave-one-out (`CALLS`, `IMPORTS`, `INHERITS`, `TESTS`, `OVERRIDES`) | Identifies decisive typed edge families |
| `T-B6` | `E4` edge degradation curves (`0/20/40/60%` dropout) & cross-resolver (`native`, `naive_name`, `pycg`) | Robustness under incomplete static analysis (`P-same` & `P-deploy`) |
| `T-B7` | `E5` query-type & identifier-overlap stratification (`H2`) | Heterogeneous treatment effects across query regimes |
| `T-B8` | `E5` per-language & resolution-quality tertile stratification | Language portability & parser/resolver dependency |
| `T-B9` | `X2` 8-subset feature-family grid (`L` through `L+C+R+G`) | Marginal contribution of `C`, `R`, and `G` |
| `T-B10` | `X3` leave-one-language-out cross-lingual generalisation (`>=3` repos/lang) | Zero-shot language transfer of graph ranker |
| `T-B11` | `E7` dense hybrid comparison (`B5`, `B6d`, `B8`) | Marginal value of graph features atop neural dense similarity |
| `T-B12` | `E6` pooling ceiling (`K in {20,50,100,300}`), `C2` (`bm25only`), `fixed_pool vs end_to_end`, `unindexed_gold` bounds | Separates pool expansion from ranking gain |
| `T-B13` | `X1` learner robustness (`lr`, `lgbm_gbdt`, `lgbm_ranker`, `lgbm_reg`) & `X5` weak-supervision check | Sensitivity to model family and weak-only pretraining |
| `T-B14` | `X6` feature-family permutation importance, LR coef stability, LGBM gain importance | Feature interpretability with multicollinearity disclosure |
| `T-B15` | `E9` SWE-bench zero-shot transfer & `X7` qualitative top-10 wins/losses summary | Real issue-localization transfer (P2) & error taxonomy |
| `F-B1` | End-to-end `NDCG@10` comparison (`B0`–`B8` + `C1`, CIs) | Visual primary answer to RQ-B |
| `F-B2` | `E4` degradation & resolver sensitivity curves | `NDCG@10` vs edge dropout `%` (`0..60%`) |
| `F-B3` | `E3` edge-kind & `X2` family-grid ablation bars | Structural vs lexical/context decomposition |
| `F-B4` | `E5` stratification plot (`H2` non-id/multi-file vs id/single-file, language) | Sub-group delta CIs |
| `F-B5` | `X4` sample-efficiency learning curves (`25%`, `50%`, `75%`, `100%` train repos) | Data scaling of `B6` vs `B7` |
| `F-B6` | `X6` grouped family permutation drop + feature importance | Importance under correlated graph/lexical features |
| `F-B7` | `E6` candidate pool recall ceiling & `E7` dense-marginal plot | Pool upper bounds vs achieved `NDCG@10` |

---

## 8. Deviations Log

- *Amends prior to signing (`O16`, `O18`, `O23`, `O24`)*: Restored `L6` to pure-lexical `query_token_coverage` and added exploratory `X8 = B6f / B7f` (`O16`); added pre-registered descriptive evidence-validity protocol `H3` (`E8`, `O18`) while renaming the `E7` dense contrast label to `H3_dense`; restored every slot of the frozen 41-feature schema to the exact authoritative definition set (`FEATURE_VERSION = 1.0.2`, `feature_schema_hash = 81860d5e8db45b9e`) with physically isolated `x_G` (`O23`); and recorded the explicit `spdlog` C++ macro-header partial-parse exception (`clean_parse_rate < 0.2`) and `fmt` macro-tuning exclusion (`O2-AMENDMENT`, `O24`). Any deviation required during `--stage final` execution (including unfreezing `final_test.lock`) must be appended here and to `docs/DECISIONS.md` prior to reporting.

---

SIGNED: PENDING

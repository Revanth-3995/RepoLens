# Handoff Guide for RepoLens Manuscript Finalization (`v2 -> Submission`)

This document tracks every remaining human action, LaTeX mapping, discrepancy log, page-budget reduction strategy, and post-v2 research extension required to transition `docs/PAPER_SOURCE.md` into an IEEE/ICSE/MSR-ready publication.

---

## 1. Pre-Submission Checklist

### A. Human-Dependent Empirical Gates (`TEAM_RUNBOOK.md` Steps 3–7)
1. **Author human queries (`bench/questions/<repo>.yaml`):** Populate 240–300 developer questions across all 30 benchmark repositories (`6` categories, human-only without LLMs). Currently all files contain `questions: []`.
2. **Blind annotation & double-rating:** Run `repolens qa pool` and `repolens qa label-pack`; achieve quadratic weighted $\kappa_w \ge 0.60$ (target $\ge 0.70$) on overlapping candidates and adjudicate disagreements (`repolens qa adjudicate` + `merge` + `verify-qrels`).
3. **Corpus call-precision audit (`T3`, `T4`):** Annotate sampled resolved/ambiguous/unresolved `CALLS`, `IMPORTS`, and `TESTS` edges across all 7 languages via `eval/sample_viewer.py` and `score_human_gold_jsonl`.
4. **Lock & execute single-shot `final-test`:** Generate `bench/FROZEN.lock` (`qa freeze`), sign `docs/ANALYSIS_PLAN.md` (`repolens exp sign-plan`), run single-shot `--stage final` (`exp/runner.py`, populating `T-B1`–`T-B15` & `F-B1`–`F-B7`), and complete the `150`-bundle `E8` (`O18`) factual validity audit.
5. **SWE-bench (`E9`) clones:** Clone the 11 qualified `<=350 KLOC` non-`TEST` SWE-bench Verified repositories (`425` instances) to run zero-shot hunk localization (`swebench_e9.py`).

### B. Bibliographic & Host Verification
1. **Verify all 45 entries in `docs/paper_source/REFERENCES.md` (`[TODO-VERIFY]`):** Populate exact author lists, venues, years, pages, and DOIs/URLs in `paper/refs.bib` (15 core items) and add entries `[16]`–`[45]` for related works.
2. **External tool benchmarking (optional):** If licensing permits and Linux containers are provisioned, measure `SCIP`, `Semgrep`, and `Joern` cleanly to populate currently `NOT-RUN` cells (keeping `CodeQL` unbenchmarked unless GitHub written permission is obtained).
3. **Linux container rerun (optional):** Verify timing/RSS ratios on Ubuntu Linux to separate Windows `CreateProcess`/NTFS I/O overhead from algorithmic `ingest` and `store_write` costs.
4. **Submission artefact hygiene:** Replace the placeholder in Section 6.5 with final archival URL / Zenodo DOI, confirm zero corpus source leaks (`O22`), and verify `paper/checker.py` passes cleanly.

---

## 2. Mapping Markdown Sections (`docs/PAPER_SOURCE.md`) to LaTeX (`paper/sections/*.tex`) & Macros (`paper/generated/numbers.tex`)

| `PAPER_SOURCE.md` Section | Target LaTeX File (`paper/sections/`) | Key `paper/generated/numbers.tex` Macros & New Calc Scripts |
|---|---|---|
| §§1.1–1.5 (Title, Abstract, Motivation, C1–C5, RQs) | `00_abstract.tex`, `01_introduction.tex` | `\RLCorpusRepos`, `\RLBenchRepos`, `\RLTrainvalRepos`, `\RLTestRepos`, `\RLWeakRepos`, `\RLMedWallMs`, `\RLGoldCallsPrec`, `\RLFinal*` |
| §§2.1–2.12 (Related Work, Matrix, Gaps, Novelty) | `02_related_work.tex` | Cite `[1]`–`[45]`, Capability Matrix Table 2.1, Gaps `G1`–`G4` |
| §§3.1–3.9 (Problem, Arch, Ingest, Graph IR, Resolution, Metrics, Perturb, Cache) | `03_architecture.tex`, `04_corpus_and_benchmark.tex` | `\RLFeatureSchemaVersion`, `\RLFeatureSchemaHash`, `\RLGoldAssertions`, `\RLCppFixtureRate` (`83.8%`), `\RLResolverSupportMinPct` (`85`) |
| §§3.10–3.16 (Retrieval, 41 Features, LTR, Evidence, Cards, QA Splits) | `04_corpus_and_benchmark.tex`, `05_retrieval_and_features.tex` | `\RLSpdlogCleanRate`, `\RLSpdlogPartialFuncs`, `\RLSpdlogTotalFuncs` |
| §§4.1–4.4 (Metrics, Stats, Experimental Design, Threats) | `05_retrieval_and_features.tex`, `09_threats_to_validity.tex` | `\RLSimNullBootRej` (`0.025`), `\RLSimNullWilRej` (`0.075`), `\RLSimPowerBootRej` (`0.958`), `\RLMdeBaseline` (`0.057`) |
| §§5.1–5.7 (Comparative Study Centrepiece) | `06_results_rqa.tex` (+ expand comparative subsection) | `\RLMedWallMs`–`\RLCompTsRho`, `\RLPycgNatFOne`, `\RLPycgToolFOne`, `\RLPycgNaiveFOne`, plus new macro bindings from `calc/{efficiency_and_scaling,symbols_and_complexity,capability_and_pareto,exploratory_dev_summary}.json` & `F_C1..F_C9` |
| §§6.1–6.4 (RQ-B Status, E8, R5, Educational App Vision) | `07_results_rqb.tex`, `08_results_evidence_ui.tex` | `\RLEeightEdgePrec`, `\RLEeightPathValid`, `\RLEeightUnsupRate`, `\RLEeightKappa`, `\RLFinalB*`, `\RLSweQualRepos` (`11`), `\RLSweQualInst` (`425`) |
| §6.5 (Discussion, Limitations, Ethics, Reproducibility) | `09_threats_to_validity.tex`, `10_reproducibility_ethics.tex`, `11_conclusion.tex` | `paper/discussion_variants/{positive,mixed,null}.tex` |
| §§7.A–7.O (Appendices A–O) | `appendix_a_artifact.tex`, `appendix_b_tables.tex`, `appendix_c_guidelines.tex` + Online Supplement | Detailed 41-feature tables, 42-repo inventory, tool inventory, calc ledger |

---

## 3. Code-vs-Documentation Discrepancies Found and Preserved

Per Section 0.8, **verified `src/repolens/` code governs over earlier planning prose**. No frozen source files were edited; every discrepancy is recorded here for future v3 documentation alignment or owner review before unfreezing:

| # | Area | Documentation Claim (`docs/` / `paper/`) | Verified Code / Output Behaviour (`file:line`) | Impact |
|---|---|---|---|---|
| 1 | **`D2` dense pool column** | `ANALYSIS_PLAN.md:46` defines `D2` (`dense_pool_zscore`) as within-pool z-score / min-max normalized similarity. | `src/repolens/retrieve/dense.py:231-233`, `rank/dataset.py:356-359`, `rank/cv.py:594-597` compute **reciprocal rank** `1.0 / (rk + 1)` ($\text{rk} \ge 1$). | Affects `B6d`/`B8` feature scale only (`L,C,R,G` unaffected). |
| 2 | **`B0`–`B4a` system naming** | `ANALYSIS_PLAN.md:49` labels `B0=ripgrep, B2=BM25_symbol, B3=BM25F, B4a=BM25F+TypedPageRank`. | `src/repolens/retrieve/systems.py` defines `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, `B4a=aider_file_ppr`. | Clarified throughout Sections 3.10 and 5. |
| 3 | **`A5` candidate pool formula** | `ANALYSIS_PLAN.md:77` states `BM25F top-100 union B2 top-50 union 1-hop`. | `src/repolens/retrieve/pool.py:42-128` builds `B2 top-100 + B0 top-100 + B5 top-50` merged + **2-hop** expansion (`cap 300`). | Clarified in Algorithm 4 (§3.11). |
| 4 | **`B4` seed count & `B3` weight decay** | `05_retrieval_and_features.tex:7` describes `k_seed=10` for `B4` and hop-decayed/ambiguity-split propagation. | `src/repolens/retrieve/systems.py:350` sets `k_seed=20` for `B4`; `B3` adds unweighted 1-hop weighted neighbor average ($\lambda=0.25$); `FunctionGraphAdj` excludes unresolved/no $1/c$ split (`systems.py:149-164`). | Clarified in §3.10. |
| 5 | **`G4`/`G5`, `G7`, `G9`, `C1`, `R7`** | `docs/FEATURES.md` says `G4/G5` exclude `TESTS`/`IMPORTS`, `G7` splits outgoing ambiguous by `1/c`, `G9` falls back to `call_count`, `C1` has 4 values `{0..3}`, `R7` uses `resolved` `TESTS` only. | `graph_features.py:98-100` (`G4/G5` count all resolved non-`CONTAINS`), `:118` (`G7` adds `+1.0`), `:204-207` (`G9` zero without `CALLS` edges); `extractor.py:291` (`C1` binary `{0,1}`), `:214-218` (`R7` collects resolved + ambiguous candidate tests). | Exact code semantics tabulated in Tables 3.4–3.6. |
| 6 | **Fallback unsupervised scorer (`v1.0.1` leftover)** | `exp/runner.py` computes unsupervised `B2`/`B3`/`B4` baselines if no explicit runs passed. | `_unsupervised_b2_b3_b4_per_query` (`exp/runner.py:103-109`) still references removed `v1.0.1` column names, falling back to `B2` unless explicit TREC runs are provided. | Supply explicit `baseline_runs_by_system` in `--stage final`. |
| 7 | **Stale `OVERRIDES` / schema `1.0.0` prose** | `EXPERIMENTS.md:13,41` and `OUTLINE_SLIDES.md:10` mention `OVERRIDES` edges and schema `1.0.0` / `58a3ada6e322a016`. | `EdgeKind` (`enums.py:28-37`) has no `OVERRIDES`; active schema is `1.0.2` (`81860d5e8db45b9e`). | Flagged in §3.5 and §6.1. |
| 8 | **`test_access.log` size** | `LIMITATIONS_AND_FUTURE_WORK.md:12` and `README.md:63` claim `0 bytes`. | Actual size is **164 bytes** (`SHA-256 = 5E20...`) from the pre-label `qa pool --final` smoke check (`EVAL_PROTOCOL.md:88`). | Disclosed verbatim in §3.16 & Final Audit. |
| 9 | **`T7` vs `eval_efficiency` wall time & `T7b` labels** | `T7_efficiency_baselines.csv` lists `2262.0 ms`, `T7b` labels `pycg` `"2 Python dev"`, `MedRatio = 3.03x`. | `eval_efficiency_final.json` / `numbers.tex` report `median_wall_ms = 2291.2 ms` (`T7` uses `warm_median_wall_ms = 2262.0`); the `2` succeeded PyCG repos were `pytest-dev` (`dev`) and `httpx` (`heldout`); `3.03x` is Parse+Graph median ratio (`3.43x` Full). | All variants reported cleanly in §5.5. |
| 10 | **Go-only `IMPLEMENTS`, C++ `capabilities()`, `TESTS_BY_NAME`** | `LANGUAGE_SUPPORT.md:78` mentions TS structural `IMPLEMENTS` and marks C++ `experimental`; `enums.py:132` maps `TESTS_BY_NAME` to `MEDIUM`. | `_emit_structural_implements` (`native_provider.py:1157-1257`) runs for `go` only; `CppAdapter.capabilities()` (`c_cpp_adapter.py:493`) returns `"partial"`; `TESTS_BY_NAME` emits `Confidence.LOW` at `native_provider.py:1585`. | Documented in Appendices D & E. |
| 11 | **Cache format, ID framing, degrade view, path sort & templates** | `ARCHITECTURE.md:380` mentions pickle ParseCache and `:261` mentions `\x00` framing; `SCHEMA.md:312` names `v_edges_degraded`; `VIVA_QA.md:112,115` says `MEDIUM > LOW` in path sort and `"Ambiguous reference"`. | `ParseCache` stores JSON; `ids.py:16-23` uses length-prefixed UTF-8; `degrade.py:24,56` creates `VIEW degraded_edges`; `paths.py:83-88` sorts `(len, -high_cnt, non_high_cnt, edge_ids)`; `en.yaml:18-20` renders `"Possible {kind}..."`; `OBSERVED` label is barred at runtime (`builder.py:62-63`). | Preserved accurately in §3.5, §3.8, §3.14. |

---

## 4. Page-Budget Compression Plan (If Targeting 10–12 IEEE Double-Column Pages)

`docs/PAPER_SOURCE.md` (~37,000+ words) serves as the exhaustive archival technical report / dissertation source. To condense into an **IEEE/ICSE 10-page (+2 references)** conference camera-ready paper (`~7,500–9,500` words):
1. **Move Appendices A–O** (`~5,000` words) cleanly to the archival artifact / replication package online supplement (`appendix_a..c` + repo).
2. **Condense Sections 3.1–3.16** (`~9,700 -> ~2,200` words): retain Graph IR formal tuple Eq. `(5)`, resolution order summary, BM25F/PPR core equations, 41-feature family overview table (group-level counts `8/12/14/7` referencing Appendix B), and O17 path objective Eq. `(33)`; omit per-feature individual table rows and verbose algorithm prose (cite repo files).
3. **Condense Section 2** (`~3,400 -> ~800` words): keep Table 2.1 capability overview + Gaps `G1`–`G4` + top related tool contrasts, referencing Section 5 for details.
4. **Preserve Section 5 Comparative Study & RQ-B Results Core (`~3,500` words):** Keep Tables 5.2 (condensed), 5.4, 5.7, 5.10/5.12, 5.14 (three-column synthesis), plus `Fig. 2`, `Fig. 5`, `Fig. 6`, `Fig. 8`, `Fig. 9`, and core populated `T-B2`/`T-B3`/`T-B4` once labels arrive.
5. **Tighten Sections 1, 4, 6** (`~2,200` words): keep contributions, Holm/cluster-bootstrap statistical highlights (`0.025` vs `0.075` Wilcoxon note), compact Threats, and 1-paragraph UI/educational outlook.

# Decisions Requiring Project Owner Sign-Off Before `--stage final`

The independent audit intentionally left **frozen schemas, splits, scientific thresholds, analysis plans, and human annotation files untouched**. Owners should review and decide each item below cleanly before running `repolens exp final-test --final`.

---

## OD-1: Frozen 41-Feature Composition (`G13` Cyclomatic Complexity & Spec Differences)
- **Observation (`DEVIATIONS.md` §2A):** `src/repolens/features/schema.py` (`1.0.1`, hash `58a3ada6e322a016`) places `G13 = func_cyclomatic_complexity` (a local per-function AST metric, NOT a graph edge feature) inside `typed_graph` (`x_G`) rather than `code_field` (`x_C`). Consequently, in any `B7` (`L+C+R+G`) vs `B6` (`L+C+R`) comparison, `B7` sees `cyclomatic` while `B6` does not. Also ~25 feature slots differ in naming from the original Phase 3 spec prose (matching `docs/FEATURES.md`).
- **Options:**
  1. *(Recommended if freezing `1.0.1`)* Acknowledge cleanly as a documented design choice in the thesis (`x_G` captures static complexity + graph topology; `C1` permutation control in `E2` tests whether `x_G` signal is real) or cite `X2` ablation subsets cleanly.
  2. *(Before human labeling if strict non-graph parity is desired)* Bump `FEATURE_VERSION` to `1.0.2`, move `func_cyclomatic_complexity` from `G` to `C`, replace `G13` with a pure graph signal (e.g., `repo_file_import_degree` / `tests_in_deg`), and regenerate `results/phase3/features/` & feature cache.

## OD-2: Fix `docs/ANALYSIS_PLAN.md` Line 91 (`fmt` -> `spdlog`) & Check `spdlog` Parse Quality Before Signing
- **Observation:** `bench/splits.json` correctly swaps `fmt` -> `spdlog` under `O2-AMENDMENT`, and `D-4-01` documents why. However:
  1. `docs/ANALYSIS_PLAN.md` line 91 still says `TEST: ... (axios, cobra, fmt, javapoet, ky, libuv, rich, typer)` instead of `spdlog`.
  2. `bench/benchmark_repos.json` records `spdlog` (`cpp`) with `func_count: 1234`, `clean_parse_rate: 0.0`, `meets_quality_pref: False` (all C++ files incurred `SYNTAX_ERROR_PARTIAL`, though `1,234` functions were still extracted). Note also `bench/dbs/` currently has 0 indexed snapshots for all 8 `TEST` repos.
- **Options:** Update `docs/ANALYSIS_PLAN.md:91` (`fmt` -> `spdlog`) BEFORE running `repolens exp sign-plan`; confirm owners accept `spdlog` (`clean_parse_rate=0.0`, partial extraction) as the `TEST` C++ repo (honest stress test of C++ macro tolerance), and index the 8 `TEST` DBs cleanly right before `qa pool` / `--stage final`.

## OD-3: Refresh Pre-Computed Phase 3 Shuffled Feature CSVs After `views.py` Fix (`P3-08`)
- **Observation:** Prior to Part C (`D-5-07`), `shuffle_edges_in_memory` (`src/repolens/store/views.py:56`) contained a bug (`v1 in (u2, v1)`) that left `rewired=0`. While Phase 4 experiments compute views fresh from current code (and Phase 3 human retrieval evaluations have not run yet), `results/phase3/raw/feature_views_summary.json` and any pre-extracted `shuffled:20260101` matrices reflected zero rewired edges.
- **Action:** Owners should re-run `repolens features build` for `shuffled:20260101` views (or regenerate Phase 3 feature summary) when ready.

## OD-4: Question Stub Format (`bench/questions/*.yaml`, `P3-11`) & `P2-05` Go/C/C++ Fixture Counts
- **Observation:** `bench/questions/*.yaml` has `questions: []` rather than 5 pre-filled blank category templates; and `tests/fixtures/resolve/{go,c,cpp}` have `23`, `20`, `24` semantic assertions (`>= 20` enforced in tests, vs `>= 25` target).
- **Options:** Proceed as-is (clean authoring YAML comments are already present at the top of each file; Go/C/C++ `>= 20` is clean) OR optionally expand Go/C/C++ resolve fixtures to `>= 25` before Phase 2 camera-ready freeze.

## OD-5: Legal Licensing (`LICENSE` / `CITATION.cff`), Bibliography Verification (`paper/REFS_TODO.md`), & External Build Host
- **Action Needed Before Publication/Release:**
  1. Replace `"OWNERS TO DECIDE"` in `LICENSE` and `CITATION.cff` with chosen software license (e.g. MIT or Apache-2.0) and final author metadata.
  2. Populate real DOIs/pages/authors for all 15 `TODO-VERIFY` entries in `paper/refs.bib` tracked by `paper/REFS_TODO.md`.
  3. Run `pdflatex`/`latexmk` on `paper/main.tex` (and `docker build -t repolens:0.1.0 .` on a Docker host + Playwright browser smoke check on `repolens demo`) on a machine where those binaries exist.

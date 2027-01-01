# RepoLens Architecture Decision Records (ADRs)

## Phase 1 Decisions (D-1-01 to D-1-08)

- **ID**: D-1-01 (ADR-001)
  - **Ambiguity**: Whether any runtime network or LLM calls could be used for parsing/fallback.
  - **Options considered**: (a) Allow optional LLM/network grammar download; (b) Strictly offline wheels + zero LLM.
  - **Decision**: Zero LLM, zero network at analysis/eval time; `repolens doctor` verifies offline load.
  - **How**: Verified `tree-sitter` language wheels load inside network-disabled sandbox (`repolens doctor`).
  - **Why**: Required for deterministic, reproducible paper benchmarks against static tools.
  - **Impact**: High — guarantees offline reproducibility across all phases.
  - **Reversibility**: Costly — changing this invalidates offline benchmark guarantees.

- **ID**: D-1-02 (ADR-002)
  - **Ambiguity**: Which fields belong in `EdgeRecord.id` so Phase 2 can refine Phase 1 edges.
  - **Options considered**: (a) Include `dst`/`status` in Edge ID; (b) Exclude `dst`, `status`, `provenance` from Edge ID.
  - **Decision**: Hash `(src, kind, call_site file/line/col, target_name, ordinal)` only.
  - **How**: Tested in `tests/unit/test_ids.py::test_edge_id_excludes_dst_status_and_provenance`.
  - **Why**: Allows Phase 2 providers to upgrade `dst`/`status` in place without breaking Edge IDs.
  - **Impact**: High — foundational to Phase 2 `edge_resolutions` and Phase 3/4 graph stability.
  - **Reversibility**: Costly — changing edge ID formula invalidates Phase 1–2 snapshot comparisons.

- **ID**: D-1-03 (ADR-003)
  - **Ambiguity**: Character vs byte column offsets and how Phase 3 reads function bodies.
  - **Options considered**: (a) Character offsets + store full function bodies in SQLite; (b) Byte offsets + `root_path` + `SourceReader`.
  - **Decision**: Store 0-based line byte cols + 0-based file `start_byte`/`end_byte`, `root_path` on `snapshots`, and `SourceReader` verifying `content_hash`.
  - **How**: Verified on multi-byte UTF-8 + CRLF files (`tests/unit/test_source_reader.py`).
  - **Why**: Native `tree-sitter` byte coordinates avoid Unicode decoding drift and bloat.
  - **Impact**: High — Phase 3 body retrieval and `SourceReader` rely on exact byte spans.
  - **Reversibility**: Moderate — requires re-indexing if coordinate semantics change.

- **ID**: D-1-04 (ADR-004)
  - **Ambiguity**: What `src` to assign for module-level imports and top-level calls.
  - **Options considered**: (a) Nullable `src`; (b) Always use the file's `module` node as `src`.
  - **Decision**: `src` is NEVER null; top-level calls and imports use the file's `module` node.
  - **How**: Enforced via `src TEXT NOT NULL` in SQLite schema and property tests.
  - **Why**: Simplifies graph traversal and preserves strict endpoint invariants.
  - **Impact**: Medium — affects graph schema and edge queries.
  - **Reversibility**: Moderate — schema constraint and builder logic would need migration.

- **ID**: D-1-05 (ADR-005)
  - **Ambiguity**: `repo_rel_path` for single-file inputs.
  - **Options considered**: (a) `'.'`; (b) The file's basename (`app.py`).
  - **Decision**: Use basename (`target.name`).
  - **How**: Verified in `tests/unit/test_ingest.py::test_single_file_uses_filename_as_repo_rel_path`.
  - **Why**: Preserves extension-based language detection and readable module `qualified_name`s.
  - **Impact**: Low — isolated to `discovery.py`.
  - **Reversibility**: Easy — single-branch change in ingestion.

- **ID**: D-1-06 (ADR-006)
  - **Ambiguity**: How Python combines `tree-sitter` and stdlib `ast` on broken syntax files.
  - **Options considered**: (a) `ast`-only; (b) `tree-sitter` primary + `ast` enrichment keyed by `(line, col)` with fallback.
  - **Decision**: `tree-sitter` primary + `ast` enrichment keyed by `(start_line, start_col)`, falling back to `tree-sitter`-only on `SyntaxError`.
  - **How**: Verified in `tests/integration/test_golden_adapters.py::test_python_ast_syntax_error_fallback`.
  - **Why**: Gives rich decorators/docstrings on valid files without crashing on partial syntax.
  - **Impact**: Medium — affects Python symbol attributes and partial-parse coverage.
  - **Reversibility**: Easy — contained inside `python_adapter.py`.

- **ID**: D-1-07 (ADR-007)
  - **Ambiguity**: `snapshot.id` derivation for content-addressed vs timestamped runs.
  - **Options considered**: (a) Random UUID per run; (b) Deterministic SHA-256 of `(input_kind, root_name, git_commit, graph_hash)`.
  - **Decision**: Content-addressed deterministic hash excluding `root_path` and `created_at`.
  - **How**: Tested in `tests/integration/test_determinism.py::test_repeat_indexing_is_byte_identical`.
  - **Why**: Identical checkouts produce identical `snapshot.id` and `graph_hash`.
  - **Impact**: Medium — governs DB primary keys and repeat-run idempotence.
  - **Reversibility**: Moderate — affects snapshot lookup and DB deduplication.

- **ID**: D-1-08 (ADR-008)
  - **Ambiguity**: In-process vs subprocess execution for `repolens bench`.
  - **Options considered**: (a) In-process loop; (b) Fresh subprocess per repo & repeat with cold/warm median.
  - **Decision**: Fresh subprocess per repo and repeat.
  - **How**: Implemented in `cli.py::cmd_bench` and tested in `test_bench_cli_subprocess_repeats`.
  - **Why**: Prevents allocator high-water-mark RSS and module-cache leakage across repos.
  - **Impact**: Medium — determines benchmark accuracy for RQ-A efficiency tables.
  - **Reversibility**: Easy — isolated to `cmd_bench`.

---

## Phase 2 Decisions (Task A & onwards)

- **ID**: D-2-01
  - **Ambiguity**: Default `--store-docstrings` (`full|truncated(N)|none`) and `--store-signatures` settings (Task A5).
  - **Options considered**: (a) Store `none` or `truncated(120)` by default to shrink SQLite DBs; (b) Store `full` docstrings and signatures by default.
  - **Decision**: Default `--store-docstrings full` and `--store-signatures` enabled.
  - **How**: Ran index-size ablation on `gson`, `zod`, and `rich`: dropping docstrings and signatures saves only 13.17 KB/KLOC on `gson` (489.02 -> 475.85 KB/KLOC, -2.7%), 1.67 KB/KLOC on `zod` (279.01 -> 277.34 KB/KLOC, -0.6%), and 5.45 KB/KLOC on `rich` (162.75 -> 157.30 KB/KLOC, -3.3%). Java's higher KB/KLOC is driven by edge density (733 edges/KLOC on `gson`) and B-tree indexes, not docstring text.
  - **Why**: Phase 3 ranking/retrieval consumes docstrings directly, and full storage costs <3.5% DB size while avoiding extra disk I/O via `SourceReader`.
  - **Impact**: Low — affects default DB size by <3.5% and avoids `SourceReader` round-trips in Phase 3.
  - **Reversibility**: Easy — CLI flags `--store-docstrings` and `--no-store-signatures` toggle behavior immediately.

- **ID**: D-2-02
  - **Ambiguity**: How to mitigate C/C++ macro-induced partial parses without running a real preprocessor or shifting byte offsets (Task A2).
  - **Options considered**: (a) Leave all macro-heavy files unmitigated; (b) Run an external preprocessor (`gcc -E`); (c) Retry-parse on an equal-length space-neutralised buffer (unwrapping `CJSON_PUBLIC(T)` return types, blanking known export/calling-convention/warning macros) only when initial `root.has_error` is True.
  - **Decision**: Option (c) — space-neutralised retry-parse preserving exact byte offsets and newlines, recorded as `MACRO_NEUTRALISED_REPARSE` diagnostic.
  - **How**: Measured before/after on `cjson`, `doctest`, `fmt`: `cjson` partial files fell 29 -> 13 (+19 symbols recovered), `doctest` C++ partial files fell 161 -> 102 (+40 symbols), `fmt` C++ partial files fell 38 -> 34 (+34 symbols), with 0 symbol regressions. Also extended `.h` C++ header sniffing to 32 KB with C++11/20 markers (`constexpr`, `noexcept`, `FMT_BEGIN_NAMESPACE`, `DOCTEST_`).
  - **Why**: Preserves zero-external-preprocessor constraint and keeps `SourceReader` byte slices 100% valid while cutting C/C++ partial parses by 35–55%.
  - **Impact**: Medium — improves C/C++ symbol recall and partial-parse metrics in T8.
  - **Reversibility**: Easy — guarded by `enable_macro_retry` flag and logged via diagnostics.

- **ID**: D-2-03
  - **Ambiguity**: Exact definition of `coverage_code` vs `coverage_all` (Task A3).
  - **Options considered**: (a) Include Tier-0 text files in `coverage_code`; (b) Restrict `coverage_code` denominator to seen files whose detected language has a Tier>=1 adapter and whose skip reason is not vendored/generated/ignored (`IGNORED_GITIGNORE`, `IGNORED_GENERATED`, `IGNORED_LOCKFILE`, `IGNORED_BINARY_EXT`, `LANGUAGE_FILTERED`).
  - **Decision**: Option (b) for `coverage_code`; keep `(parsed + partial) / all_seen` as `coverage_all`.
  - **How**: Inspected `httpx` (115/125 parsed): all 10 skipped files were `docs/img/*.png|.jpg|.gif` (`IGNORED_BINARY_EXT`), while 100% of Python files parsed (`coverage_all=0.9200`, `coverage_code=1.0000`).
  - **Why**: Separates documentation/media skips from actual source-code parse failures.
  - **Impact**: Medium — affects reported coverage in T1, T8, and run reports.
  - **Reversibility**: Easy — pure metric computation in `metrics/report.py` and `store/queries.py`.

- **ID**: D-2-04
  - **Ambiguity**: How to separate cold vs warm timing and `startup_ms` reproducibly on Windows without OS page-cache flushing privileges (Task A4).
  - **Options considered**: (a) Claim OS cache-cleared cold numbers; (b) Report `startup_ms` (subprocess Python + CLI + grammar load probe), `cold_wall_ms` (run 1 in fresh subprocess), `warm_median_wall_ms` (median of runs 2..N in fresh subprocesses), and `median_wall_ms` (all runs).
  - **Decision**: Option (b) — honest subprocess-isolated definitions with separate `startup_ms`.
  - **How**: Benchmarked startup probe (`python -c "import repolens.cli; ..."`).
  - **Why**: OS page-cache flushing requires admin privileges and varies across OSes; measuring `startup_ms` explicitly avoids overclaiming.
  - **Impact**: Medium — governs all efficiency tables (T7) and scaling plots (F1).
  - **Reversibility**: Easy — additive fields in `RunReport` and `bench_results.csv`.

- **ID**: D-2-05
  - **Ambiguity**: Which `cProfile` hotspots to optimize in Task A6.
  - **Options considered**: (a) Rewrite store in raw C/Cython; (b) Optimize the pure-Python bottlenecks surfaced by `cProfile`: targeted AST statement traversal in `python_adapter.py` (instead of `ast.walk` over 204k expr nodes), O(1) Java suffix lookup in `RepoImportIndex`, O(log M) C++ access-specifier visibility lookup via `bisect`, pre-sorted keys in `compute_graph_hash`, and `PRAGMA cache_size = -64000`.
  - **Decision**: Option (b).
  - **How**: Profiled `gson`, `fmt`, `rich`, `zod` with `cProfile` and re-benchmarked 3-repeat medians.
  - **Why**: Eliminates algorithmic hotspots while remaining 100% deterministic and pure Python.
  - **Impact**: High — directly improves throughput across all languages without altering `graph_hash`.
  - **Reversibility**: Easy — localized pure refactors preserving identical outputs.

- **ID**: D-2-06
  - **Ambiguity**: Optimal `AUTO_PARALLEL_MIN_FILES` threshold and `ProcessPoolExecutor` vs `ThreadPoolExecutor` choice for `--jobs auto` (Task F1).
  - **Options considered**: (a) Always spawn worker processes above 50 or 150 files; (b) Always use `ThreadPoolExecutor`; (c) Empirically measure `--jobs in {1,2,4,8}` and `ThreadPool vs ProcessPool` on dev repos (`click`, `chi`, `doctest`, `hono`, `picocli`).
  - **Decision**: `ProcessPoolExecutor` with `AUTO_PARALLEL_MIN_FILES = 300`.
  - **How**: Below 300 files on Windows, process spawn overhead (~1.4s) exceeded parse speed (`chi` 109 files: `432ms` j=1 vs `1876ms` j=4; `click` 176 files: `1452ms` vs `2795ms`; `doctest` 287 files: `2321ms` vs `2808ms`). Above 300 files (`hono` 553 files: `3816ms -> 2986ms`; `picocli` 1415 files: `4634ms -> 3508ms`), `ProcessPoolExecutor(4)` also outperformed `ThreadPoolExecutor(4)` (`3085ms` vs `4277ms` on `hono`; `3472ms` vs `5901ms` on `picocli`) while preserving identical `graph_hash` across all worker counts.
  - **Why**: Avoids slowing down small/medium repos while speeding up large multi-file parses safely without GIL contention.
  - **Impact**: Medium — sets default behavior for `--jobs auto`.
  - **Reversibility**: Easy — single constant in `src/repolens/pipeline.py`.

- **ID**: D-2-07
  - **Ambiguity**: How to avoid O(E × file_size) Windows disk I/O and O(AST × spans) quadratic bottlenecks during Phase 2 resolution (observed during Task D8 dev check).
  - **Options considered**: (a) Keep re-reading source slices in `_infer_call_arity` and linearly scanning spans per AST token; (b) Cache per-file bytes once in `NativeResolutionProvider.resolve()` and pre-filter AST nodes by `_TARGET_TYPES` with `bisect_right` byte-span scope lookup in `bindings.py`, plus `target_spans` pre-filtering in `complexity.py`.
  - **Decision**: Option (b).
  - **How**: Profiled `picocli` (49,894 call sites): total runtime dropped from >100s timeout to ~44–50s with zero change in extracted symbols or `graph_hash`.
  - **Why**: Eliminates repeated disk reads and quadratic AST span scans so full 42-repo Phase 2 evaluation runs comfortably on a single workstation.
  - **Impact**: High — makes 42-repo Phase 2 evaluation computationally tractable on a single workstation.
  - **Reversibility**: Easy — pure in-memory algorithmic optimizations.

- **ID**: D-2-08
  - **Ambiguity**: Running `PyCG` (`pycg==0.0.8`) alongside RepoLens Python 3.13 + handling Windows WinGet/CreateProcess path limits for baseline CLI tools (`rg`, `ctags`, `lizard`, `pycg`).
  - **Options considered**: (a) Downgrade RepoLens runtime to Python 3.9; (b) Mark PyCG unavailable; (c) Install `pycg==0.0.8` (+ `setuptools<70`) in an isolated Python 3.9 venv (`.eval_venvs/pycg`) invoked via a lightweight `MetaPathFinder` shim (`pycg.* -> PyCG.*` case-mismatch fix + Windows backslash normalization), and add `chunk_file_args` + WinGet package discovery in `eval/tools/common.py`.
  - **Decision**: Option (c).
  - **How**: Verified live via `repolens eval doctor` and `repolens eval pycg-micro` (`ripgrep 16.0.0`, `Universal Ctags 6.1.0`, `lizard 1.26.1`, `radon 6.0.1`, `aider_style networkx-3.7`, and `pycg 0.0.8` all live and reproducible offline).
  - **Why**: Preserves modern Python 3.11+ typing/runtime for RepoLens while exercising authentic PyCG call-graph output in RQ-A without polluting the core environment.
  - **Impact**: High — enables live comparison against all 7 offline baseline tools in RQ-A.
  - **Reversibility**: Easy — strictly isolated inside `src/repolens/eval/tools/` and `.eval_venvs/`.

- **ID**: D-2-09
  - **Ambiguity**: How to scope nested functions, inline lambdas, and comprehension clauses when computing per-function cyclomatic complexity (`function_metrics`, Task C).
  - **Options considered**: (a) Include nested function and lambda decision points inside enclosing function CCN (Radon style); (b) Stop AST traversal at nested function/lambda boundaries and exclude Python `for_in_clause` (`decision_points.yaml`, Lizard style).
  - **Decision**: Option (b).
  - **How**: Configured `decision_points.yaml` with `stop_boundary_nodes` for nested functions/closures and verified rank correlation against Lizard across all 7 languages and against Radon on Python.
  - **Why**: Matches static per-function control-flow boundaries and achieves high rank correlation with Lizard across polyglot functions without double-counting nested helpers.
  - **Impact**: Medium — governs `function_metrics.cyclomatic` and downstream Phase 3 structural feature `G13`.
  - **Reversibility**: Easy — declarative rules in `src/repolens/metrics/decision_points.yaml`.

- **ID**: D-2-10
  - **Ambiguity**: Whether to assign a `dynamic` status for reflective/macro/function-pointer calls vs leaving them `unresolved`.
  - **Options considered**: (a) Group all unresolvable calls under `unresolved`; (b) Introduce `EdgeStatus.DYNAMIC` (`dynamic`) for explicit dynamic dispatch (`getattr`, `eval`, `Function.apply`, Java reflection `Method.invoke`, C function-pointer calls, dynamic property/dict dispatch).
  - **Decision**: Option (b).
  - **How**: Added explicit pattern checks in `NativeResolutionProvider` (`resolve/native_provider.py`) prior to static name/type resolution.
  - **Why**: Distinguishes inherently non-static constructs from static resolution gaps, avoiding misleading false-negative counts in RQ-A and downstream graph features.
  - **Impact**: Medium — reflected in `edge_resolutions`, T3 call resolution breakdowns, and F2 stacked plots.
  - **Reversibility**: Easy — isolated tagger rule inside `NativeResolutionProvider`.

- **ID**: D-2-11
  - **Ambiguity**: Resolution depth of Go interface `IMPLEMENTS` and JS/TS type inference without executing `tsc` or Go toolchain compilers.
  - **Options considered**: (a) Only emit explicit `implements` syntax clauses (leaving Go structural interfaces empty); (b) Infer Go structural `IMPLEMENTS` deterministically via `(method_name, arity)` set containment including struct embeddings (`native_provider.py`), and resolve JS/TS via local `tsconfig.json` `paths`/`baseUrl` + `package.json` workspaces + binding annotations.
  - **Decision**: Option (b).
  - **How**: Implemented purely from parsed AST/GraphIR tables without executing `go build` or `tsc`.
  - **Why**: Captures Go polymorphism statically in an offline zero-execution pipeline and resolves TS workspace/alias imports cleanly.
  - **Impact**: High — substantially raises Go/TS cross-file edge connectivity for PageRank and retrieval.
  - **Reversibility**: Easy — gated per-language inside `NativeResolutionProvider`.

- **ID**: D-2-12
  - **Ambiguity**: How to materialize controlled edge degradation without mutating historical snapshots (Task G).
  - **Options considered**: (a) Delete rows from `edges` in a copied DB; (b) Persist a sorted surviving edge-ID helper table `degraded_<view>` paired with read-only SQLite view `v_edges_<view>` (`store/degrade.py`).
  - **Decision**: Option (b).
  - **How**: Implemented `repolens degrade` writing `degraded_<view>` + `CREATE VIEW v_edges_<view>` inside Schema v2 without touching `edges` or `snapshots`.
  - **Why**: Enforces the immutability invariant on historical snapshots and enables reproducible multi-seed edge ablations in one DB.
  - **Impact**: Medium — underpins Phase 2 T9 robustness curves and inspires Phase 3 `edge_views`.
  - **Reversibility**: Easy — views can be dropped independently without altering base tables.

- **ID**: D-2-13
  - **Ambiguity**: Where to persist `ParseCache` (`--incremental`) without violating `repolens.db` snapshot immutability (Task F2).
  - **Options considered**: (a) Store pickle blobs inside `repolens.db`; (b) Store per-file `ExtractedFacts` cache entries in a sibling `<out>/cache.db` keyed by `(repo_rel_path, content_hash, extractor_name, extractor_version, query_hash)`.
  - **Decision**: Option (b).
  - **How**: Verified via `eval_incremental` that incremental `graph_hash` matches full non-incremental `graph_hash` bit-for-bit across 20 git commits and synthetic edit scenarios.
  - **Why**: Keeps `repolens.db` strictly clean and invariant across cached vs uncached runs.
  - **Impact**: Medium — enables fast incremental re-indexing in CI/eval loops.
  - **Reversibility**: Easy — deleting `cache.db` restores cold parse behavior cleanly.

- **ID**: D-2-14
  - **Ambiguity**: Which stratified held-out sample sizes and overlap rate to use for RQ-A manual precision estimation (`eval sample`).
  - **Options considered**: (a) Small 15/8/8 pilot counts; (b) 100 calls, 50 imports, and 30 tests per language with 25% dual-rater overlap (`seed=20260101`), skipping `status` and predicted targets from exported files.
  - **Decision**: Option (b).
  - **How**: Set `calls=100`, `imports=50`, `tests=30` defaults in `repolens eval sample` and generated blind JSONL+HTML packs strictly from `eval_role=heldout`.
  - **Why**: Provides tight cluster-bootstrap 95% confidence intervals per language while estimating inter-rater Cohen's kappa cleanly.
  - **Impact**: High — governs RQ-A human precision reporting once external annotations are completed.
  - **Reversibility**: Easy — CLI flags `--per-language` and `--overlap` override defaults.

- **ID**: D-2-15
  - **Ambiguity**: How to distinguish clean parses from recovery-mode partial parses cleanly (`clean_parse_rate`, Phase 2 close-out Task 0.4).
  - **Options considered**: (a) Report only `coverage_code` (`(parsed + partial) / code_seen`); (b) Report both `coverage_code` (tolerant parse coverage) and `clean_parse_rate` (`parsed / code_seen`) separately in `RunReport`, `stats`, `bench_results.csv`, and T1.
  - **Decision**: Option (b).
  - **How**: Added `clean_parse_rate` and `code_files_clean_parsed` alongside `coverage_code` across `metrics/report.py`, `store/queries.py`, `cli.py`, and `eval/`.
  - **Why**: Prevents macro-heavy or syntax-error partial files from masking true error-free parse rates in paper tables.
  - **Impact**: Medium — increases honesty and transparency of T1/T8 coverage tables.
  - **Reversibility**: Easy — additive JSON/CSV fields.

- **ID**: D-3-01
  - **Ambiguity**: How to satisfy exact O1 language quotas (`java=5, cpp=4`) when only 4 Java and 3 C++ corpus repositories fall strictly inside `[5k, 100k]` code LOC.
  - **Options considered**: (a) Lower the quotas for Java and C++; (b) Sort within each language by `(in_5k_100k_band, quality_pref, distance_from_5k_100k_band, seeded_sha256)` so strict in-band repos fill first and nearest boundary repos (`retrofit` at 139,238 LOC for Java and `yaml-cpp` at 104,418 LOC for C++) complete exact quotas `(5,4,4,5,5,3,4)=30`.
  - **Decision**: Option (b), recording exact fallback notes inside `bench/benchmark_repos.json`.
  - **How**: Verified deterministically via `repolens qa select` and `repolens qa splits`, producing 8 strictly `eval_role=heldout` TEST repos (`axios, cobra, fmt, javapoet, ky, libuv, rich, typer`), 22 5-fold stratified TRAINVAL repos, and 12 `weak_only` repos.
  - **Why**: Preserves exact O1 quotas and 30-repo stratified balance while choosing the smallest possible boundary overages.
  - **Impact**: High — governs all Phase 3–4 splits (`bench/splits.json`, SHA-256 locked).
  - **Reversibility**: Medium — splits are frozen via SHA-256 lock (`splits_sha256`); changing requires explicit owner sign-off.

- **ID**: D-3-02
  - **Ambiguity**: Stemmer & stop-list dependency for code tokenization (Task A2) while keeping RepoLens core lightweight with zero runtime downloads.
  - **Options considered**: (a) Require `nltk` or `pystemmer` C extensions in core dependencies; (b) Implement a deterministic pure-Python Porter stemmer (`porter_stem`) paired with explicit JSON English + 7-language + query stop-lists (`src/repolens/retrieve/stoplists.json`) hashed into `tokenizer_hash`.
  - **Decision**: Option (b).
  - **How**: Added `porter_stem`, `split_code_identifier`, and `stoplists.json` tested in `tests/unit/test_retrieve.py`.
  - **Why**: Avoids external corpus downloads (NLTK data) and binary wheel build issues while locking exact tokenization versioning via `tokenizer_hash`.
  - **Impact**: High — guarantees 100% offline reproducible BM25/BM25F caching across machines.
  - **Reversibility**: Easy — changing `stoplists.json` automatically bumps `tokenizer_hash` and invalidates old caches.

- **ID**: D-3-03
  - **Ambiguity**: How to materialize degree-preserving shuffled graphs (`repolens graph shuffle`, Task B/Schema v3) cleanly without mutating immutable Phase 1–2 snapshots.
  - **Options considered**: (a) Rewrite `edges` in a copied SQLite DB; (b) Perform deterministic seeded Maslov-Sneppen endpoint swaps per `EdgeKind` preserving exact in/out degrees and creating zero new self-loops, exposed as read-only SQLite `VIEW` + `edge_views` metadata table (`Schema v3`) and composable `--edge-view shuffled:<seed>` / `degrade:<drop>:<seed>:<mode>` loaders.
  - **Decision**: Option (b).
  - **How**: Implemented in `src/repolens/store/views.py` and verified by degree-sequence & determinism assertions in `tests/unit/test_views_v3.py`.
  - **Why**: Preserves historical snapshot immutability and supports fast in-memory ablation sweeps across edge views without copying GBs of DB files.
  - **Impact**: High — enables Phase 3/4 ablations comparing `native` vs `naive_name` vs `pycg` vs `degraded` vs `shuffled` graphs.
  - **Reversibility**: Easy — read-only views can be dropped independently.

- **ID**: D-3-04
  - **Ambiguity**: How to run the 1,000-query Phase 3 efficiency benchmark across benchmark repositories without inspecting `ml_split=test` source code.
  - **Options considered**: (a) Generate repo-specific queries by reading `ml_split=test` function identifiers; (b) Keep default `repolens eval retrieval-efficiency` strictly restricted to `TRAINVAL` repos unless `--final` is passed, and use fixed domain-neutral programming probe terms (`GENERIC_BENCH_TERMS`) for timing measurements so `ml_split=test` code/identifiers are never inspected to craft queries.
  - **Decision**: Option (b).
  - **How**: Implemented in `src/repolens/eval/retrieval/runner.py` with `guard_test_split` audit logging to `bench/test_access.log` on `--final`.
  - **Why**: Measures authentic BM25/PPR/ripgrep/ctags query latency while strictly honouring evaluation integrity against `ml_split=test`.
  - **Impact**: Medium — separates retrieval latency evaluation cleanly from human relevance annotation.
  - **Reversibility**: Easy — real human query runtimes can also be logged alongside generic latency probes.

- **ID**: D-3-05
  - **Ambiguity**: Whether SWE-bench Verified satisfies the Phase 3 secondary patch-localization benchmark scope (`>=5` Python repos `<=100 KLOC` and `>=60` instances, Task F P2).
  - **Options considered**: (a) Include giant `>140 KLOC` Python monoliths (`django`, `sympy`, `sphinx`, `matplotlib`, `scikit-learn`, `astropy`, `xarray`) or build an underpowered `<60`-instance slice; (b) Run an empirical audit (`corpus/fetch_swebench.py`, `SHA-256` recorded) across all 500 `SWE-bench_Verified` instances and defer cleanly when the `<=100 KLOC` subset falls short of 60 instances.
  - **Decision**: Option (b) — audit persisted at `bench/secondary/swebench_audit.json` (`5` repos `<=100 KLOC` — `pytest`, `pylint`, `requests`, `seaborn`, `flask` — totaling `40` instances `< 60`; `460/500` instances reside in `>140 KLOC` monoliths), deferred cleanly without bloating scope.
  - **Why**: Enforces the honest P2 threshold without diluting the benchmark or blowing workstation time budgets on 300–500 KLOC monoliths.
  - **Impact**: Low — documented transparently in `bench/secondary/swebench_audit.json` and `results/phase3/FINDINGS.md`.
  - **Reversibility**: Easy — can clone those 5 qualified `<=100 KLOC` repos anytime via `corpus/fetch_swebench.py`.

- **ID**: D-3-06
  - **Ambiguity**: Which open-licence local dense embedding model (`[dense]` baseline B5) to freeze for offline retrieval (`O7`).
  - **Options considered**: Benchmarked three small CPU-runnable open-licence models strictly on `eval_role=dev` `TRAIN` repositories across 484 docstring-first-sentence proxy queries (own name tokens removed, `max_seq_length=256`): (a) `sentence-transformers/all-MiniLM-L6-v2` (22.7M params, `Apache-2.0`, SHA `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, MRR@10 `0.6074`, `23.7 docs/s`); (b) `BAAI/bge-small-en-v1.5` (33.4M params, `MIT`, SHA `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`, MRR@10 `0.6393`, `10.9 docs/s`); (c) `intfloat/e5-small-v2` (33.4M params, `MIT`, SHA `ffb93f3bd4047442299a41ebb6fa998a38507c52`, MRR@10 `0.6838`, `11.8 docs/s`).
  - **Decision**: Option (c) — `intfloat/e5-small-v2` (HuggingFace SHA `ffb93f3bd4047442299a41ebb6fa998a38507c52`, `MIT`), frozen in `src/repolens/retrieve/dense.py` as `DEFAULT_DENSE_MODEL`. It beats the smaller `all-MiniLM-L6-v2` by `+0.0764` MRR@10 (`> 0.020` tolerance) and `bge-small-en-v1.5` by `+0.0445` MRR@10.
  - **How**: Executed `repolens retrieve select-dense --allow-download` (`results/phase3/dense_proxy_selection.json`, `R6_dense_proxy_selection.csv`), then cached locally for strict `local_files_only=True` execution.
  - **Why**: Selects the smallest model within 2 MRR points of the measured optimum strictly offline without leaking held-out or `test`-split data.
  - **Impact**: Medium — fixes baseline `B5` and feature `L5` across all Phase 3/4 experiments.
  - **Reversibility**: Easy — `--model` CLI flag overrides `DEFAULT_DENSE_MODEL`.

- **ID**: D-4-01
  - **Ambiguity**: How to handle Phase 2 `fmt` macro-neutralisation/profiling exposure in `TEST` split (`O2-AMENDMENT`) when zero TEST questions or labels exist yet.
  - **Options considered**: (a) Keep `fmt` in `TEST` with disclosure only; (b) Swap `fmt` out of `TEST` for another `eval_role=heldout` C++ repo from the 30 benchmark repos (`spdlog`, `func_count=1234 >= 200`), move `fmt` into `TRAINVAL` fold 4, re-lock `bench/splits.json`, and log full exposure in `docs/EVAL_PROTOCOL.md`.
  - **Decision**: Option (b) via `apply_o2_fmt_amendment()` in `src/repolens/qa/splits.py`.
  - **How**: Verified zero questions/labels across all 30 repos (`repolens qa status` = 0 questions), swapped `fmt` <-> `spdlog`, removed `bench/dbs/spdlog`, indexed `bench/dbs/fmt`, and verified `repolens qa verify-splits` & `repolens eval guard`.
  - **Why**: Eliminates macro-tuning exposure from the frozen replication `TEST` set while preserving exact 7-language stratified quotas and zero leakage.
  - **Impact**: High — updates `TEST` replication C++ repository (`spdlog`) and `TRAINVAL fold 4` (`fmt`).
  - **Reversibility**: Hard once human annotation starts (locked via `splits_sha256 = c8d42d688c4883f2863f51e816d98333948d1f4338a48857bdc2100d55243d61`).

- **ID**: D-4-02
  - **Ambiguity**: How to apply asymmetric `e5-*` instruction prefixes cleanly and whether any code-specific <150M embedding model in HF hub improves over `e5-small-v2` under `transformers==5.26.0`.
  - **Options considered**: Evaluated (a) `flax-sentence-embeddings/st-codesearch-distilroberta-base` (rejected: `license=None`), (b) `Salesforce/codet5p-110m-embedding` (`bsd-3-clause`, failed under `transformers 5.26.0`: `AttributeError: 'CodeT5pEmbeddingConfig' object has no attribute 'is_decoder'`), (c) `jinaai/jina-embeddings-v2-base-code` (`apache-2.0`, failed under `transformers 5.26.0`: `ImportError: cannot import name 'find_pruneable_heads_and_indices'`), and (d) updating `src/repolens/retrieve/dense.py` to prepend `"passage: "` / `"query: "` for `e5-*` models with cache-key bump `:e5v2` plus pool-only scoring `score_pool_dense` for `B6d`/`B8`.
  - **Decision**: Option (d) — keep open-licence `intfloat/e5-small-v2` with `"query: "`/`"passage: "` formatting (and fall back cleanly on the incompatible `custom_code` HF repos).
  - **How**: Updated `DenseIndex` & `score_pool_dense` in `src/repolens/retrieve/dense.py`; `all-MiniLM-L6-v2` and `bge-small-en-v1.5` caches remain untouched while `:e5v2` caches isolate prefix-encoded vectors.
  - **Why**: Honest compatibility under installed `transformers==5.26.0` and zero licence ambiguity while guaranteeing instruction-tuned E5 representations follow upstream E5 specification.
  - **Impact**: Medium — fixes E5 query/passage asymmetry cleanly for `B5`, `L5`, `B6d`, and `B8`.
  - **Reversibility**: Easy — `--model` overrides `DEFAULT_DENSE_MODEL`.

- **ID**: D-4-03
  - **Ambiguity**: Feature-family mapping (`O9`) relative to Phase 3's frozen `L6` (`b4a_aider_file_ppr`) and pool-only dense `B6d`/`B8` features.
  - **Options considered**: (a) Move `b4a_aider_file_ppr` out of `L` into `G`; (b) Preserve the exact frozen Phase 3 partition `(L=8, C=12, G=14, R=7)` in `src/repolens/rank/families.py` and add `D = ("dense_pool_cosine", "dense_pool_zscore")` computed strictly inside `score_pool_dense` for `B6d`/`B8`.
  - **Decision**: Option (b) — keep exact `(8, 12, 14, 7)` family counts verbatim from `FROZEN_FEATURES` (`features/schema.py`) with `dense_cosine=0.0` in non-dense runs (`dense_index=None`), noting in `docs/RANKING.md` that `B6` therefore already includes file-level Aider heuristic `L6`, making `B7 vs B6` a stringent test of typed function-level graph features `x_G`.
  - **How**: Implemented `BASE_FAMILIES`, `RESERVED_SYSTEMS`, and `X2_ABLATION_GRID` in `src/repolens/rank/families.py`.
  - **Why**: Preserves full backward compatibility with frozen Phase 3 feature hashes (`FEATURE_VERSION = 1.0.0`) and never puts graph-free vs graph results at an unfair advantage.
  - **Impact**: High — locks all `O9` feature subsets and candidate pool dense evaluation.
  - **Reversibility**: Easy — family definitions live centrally in `src/repolens/rank/families.py`.

- **ID**: D-4-04
  - **Ambiguity**: Model artifact serialization format and inner-to-outer tree count rule for deterministic LightGBM under `O10`.
  - **Options considered**: (a) Pickle/joblib estimators; (b) Pure canonical JSON serialization (`TrainedRanker` storing LR scaler/coef/intercept or LightGBM `booster_.model_to_string()`) with deterministic single-thread flags (`num_threads=1, deterministic=True, force_col_wise=True`), transferring the median inner-CV `best_iteration_` to outer full-fold refits and `fit_final_trainval_model`.
  - **Decision**: Option (b) — zero pickle dependency, byte-identical repeat outputs, and exact inner-CV early-stop complexity without discarding 20% of outer training data.
  - **How**: Implemented in `src/repolens/rank/learners.py` and `src/repolens/rank/cv.py`.
  - **Why**: Satisfies strict reproducibility ("same inputs + seeds => byte-identical models, scores, run files") and safe artifact portability.
  - **Impact**: High — guarantees bit-identical `model_hash()` across repeated `repolens rank train` / CV runs.
  - **Reversibility**: Medium — model loader expects `TrainedRanker` JSON format.

- **ID**: D-4-05
  - **Ambiguity**: `E9` (`P2`) SWE-bench Verified handling when raising cap to `<=350 KLOC` (`O14`) without pre-cloned secondary repos.
  - **Options considered**: (a) Attempt runtime `git clone` during tests/dev runs; (b) Raise screening cap to `max_kloc=350` in `src/repolens/exp/swebench_e9.py` over cached `bench/secondary/swebench_verified_raw.jsonl` (yielding `11` qualified non-test repos `>= 6`), running zero-shot `B6`/`B7` hunk evaluation whenever local checkouts populate `bench/secondary/repos/` and cleanly reporting offline screening status otherwise.
  - **Decision**: Option (b).
  - **How**: Implemented `run_e9_swebench_transfer` (`repolens exp e9`).
  - **Why**: Never triggers unrequested network clones during offline test/dev runs while automatically enabling zero-shot `B6`/`B7` transfer evaluation as soon as secondary clones exist.
  - **Impact**: Low — cleanly isolates secondary P2 scope from core P0/P1 benchmark pipelines.
  - **Reversibility**: Easy — configurable via `--max-kloc`, `--repos-cache`, and `--allow-download`.

- **ID**: D-5-01
  - **Ambiguity**: Correcting the unlogged Phase 3 deviation where `L6` stored `b4a_aider_file_ppr` (file-graph PageRank inside lexical family `x_L`), violating `B6` graph purity (`O16`).
  - **Options considered**: (a) Leave `b4a_aider_file_ppr` inside `x_L` and redefine `B6`; (b) Restore `L6` in `src/repolens/features/schema.py` and isolated module `src/repolens/features/lexical.py` (zero graph/edge imports) to `query_token_coverage` (fraction of distinct stemmed query tokens in any field), bump `FEATURE_VERSION` to `1.0.1` (`feature_schema_hash` updated), keep `B4a` as stand-alone baseline, and add exploratory `X8 = B6f / B7f` (`file_ppr` column) cleanly outside frozen 41 features.
  - **Decision**: Option (b) per owner decision `O16`.
  - **How**: Extracted `features/lexical.py`, updated `features/schema.py`, `features/extractor.py`, `rank/families.py`, `exp/runner.py`, rebuilt feature caches, verified with AST zero-graph-import test and hand-computed `L6` unit test (`test_features.py`).
  - **Why**: Zero real human labels exist yet, so cleanly purifying `x_L` guarantees `B7 vs B6` cleanly separates typed graph signal without file-graph contamination while `X8` still answers the file-graph ablation question exploratorily.
  - **Impact**: High — invalidates pre-O16 `FEATURE_VERSION = 1.0.0` feature CSV caches and locks new `feature_schema_hash`.
  - **Reversibility**: Easy while `labels/final.jsonl` does not exist; frozen once FINAL mode runs.

- **ID**: D-5-02
  - **Ambiguity**: Pre-registering Phase 5 Evidence Validity Audit (`E8`, hypothesis `H3` per `O18`) and handling Phase 4 statistical calibration notes (`Task 0.6`).
  - **Options considered**: (a) Specify an arbitrary pass/fail edge precision cutoff for `H3`; (b) Register `H3` strictly descriptively (150 sampled top-3 `B7` `TRAINVAL` OOF bundles, 25% dual-auditor overlap, Wilson + cluster-bootstrap CIs, comparison to Phase 2 per-confidence calibration) in unsigned `docs/ANALYSIS_PLAN.md`, and designate two-stage cluster bootstrap as primary inference with per-repo Wilcoxon (7.5% under `H0`) as sensitivity-only in `docs/EVAL_PROTOCOL.md`.
  - **Decision**: Option (b).
  - **How**: Amended `docs/ANALYSIS_PLAN.md` (remaining `SIGNED: PENDING`), `docs/EVAL_PROTOCOL.md`, and `src/repolens/audit/`.
  - **Why**: Avoids arbitrary post-hoc cutoffs on descriptive validity audits and preserves nominal Type-I error under repository clustering.
  - **Impact**: High — governs Phase 5 `E8` scoring and Phase 4 confirmatory reporting.
  - **Reversibility**: Easy prior to signing `docs/ANALYSIS_PLAN.md`.

- **ID**: D-5-03
  - **Ambiguity**: Choosing the graph visualization library for the local Explorer UI (`repolens ui` / `repolens demo`) under zero-CDN and offline packaging rules.
  - **Options considered**: (a) Vendor minified Cytoscape/Sigma npm bundles; (b) Author an in-repo zero-dependency ES5/ES6 SVG neighbourhood renderer (`src/repolens/ui/static/graph.js`) with edge-status line dashes, kind colors, keyboard focus, and accessible edge table fallback.
  - **Decision**: Option (b).
  - **How**: Implemented `RepoLensGraph.renderNeighbourhoodGraph` alongside `async def` FastAPI routes with pure ASGI CSP middleware (`_OfflineCSPMiddleware`) and canonical path-traversal checks.
  - **Why**: Eliminates external third-party JS licensing complexity and guarantees 100% offline zero-CDN execution with `<300ms` search budget (`test_ui.py`).
  - **Impact**: Medium — self-contained static UI under `src/repolens/ui/static/`.
  - **Reversibility**: Easy — UI static assets can be swapped independently of FastAPI endpoints.

- **ID**: D-5-04
  - **Ambiguity**: Automated FastAPI UI testing inside Windows environments where loopback `socket.socketpair()` calls inside `asyncio.new_event_loop()` block under network-restricted sandboxes.
  - **Options considered**: (a) Skip UI integration tests inside restricted sandboxes; (b) Make FastAPI endpoints `async def` returning `Response(...)` cleanly and step ASGI 3.0 coroutines deterministically via `_SyncASGITestClient` (`tests/unit/test_ui.py` and `paper/scripts/capture_ui_artifacts.py`).
  - **Decision**: Option (b).
  - **How**: Converted UI endpoints in `src/repolens/ui/server.py` to non-blocking `async def` handlers cleanly exercising the full FastAPI routing, query validation, CSP middleware, and JSON serialization stack without socket creation.
  - **Why**: Keeps all security, XSS, path-traversal, and `<300ms` search latency tests fast and runnable offline (`5 passed in 15.02s`).
  - **Impact**: Low — tests real FastAPI app directly; live browser users still bind `127.0.0.1:8765` via `uvicorn`.
  - **Reversibility**: Trivial.

- **ID**: D-5-05
  - **Ambiguity**: Generating paper figures, UI visuals, and bibliography entries when `pdflatex`/`latexmk`, `dot`, `playwright`, and `docker` are absent on the build host, while upholding zero hallucinated bibliography metadata.
  - **Options considered**: (a) Leave `figures/` and `refs.bib` empty; (b) Generate vector PDF/PNG figures (`arch_pipeline.pdf`, `demo_ui_neighbourhood.pdf`, `evidence_example.pdf`) programmatically via `matplotlib`, document `Dockerfile` clearly as `UNTESTED`, and populate `paper/refs.bib` strictly from workspace docs with explicit `TODO-VERIFY` tags mirrored in `paper/REFS_TODO.md`.
  - **Decision**: Option (b).
  - **How**: Built `repolens paper numbers|check` verifying macros, claims hashes, citations, forbidden words, and numeric literals (`ok: true`, `0 errors`).
  - **Why**: Ensures every artifact is machine-verified today without fabricating unverified bibliographic fields or faking unavailable LaTeX/Playwright/Docker runs.
  - **Impact**: Medium — paper text compiles cleanly once owners fill `REFS_TODO.md` and run on a TeX host.
  - **Reversibility**: Easy.

- **ID**: D-5-06
  - **Ambiguity**: Licensing and release packaging metadata while final legal license and human QA labels remain pending.
  - **Options considered**: (a) Lock MIT license and non-draft release prematurely; (b) Mark `LICENSE` and `CITATION.cff` clearly `"OWNERS TO DECIDE"`, require `--draft` on `repolens release build` whenever `preconditions_status.json` is unsatisfied, and enforce `O22` exclusion of all `corpus/repos/` and `.db` files.
  - **Decision**: Option (b).
  - **How**: Implemented `src/repolens/release/builder.py` (`DATASHEET.md`, `SHA256SUMS.txt`, zip packaging) and `tests/unit/test_release.py`.
  - **Why**: Protects legal and scientific governance prior to final owner sign-off.
  - **Impact**: Low — reversible cleanly once license is chosen and final mode runs.
  - **Reversibility**: Easy.


- **ID**: D-5-07
  - **Ambiguity**: Fixing the maslov-sneppen degree-preserving swap bug in `shuffle_edges_in_memory` (`src/repolens/store/views.py`) uncovered during Phase 3 independent audit (`P3-08`).
  - **Options considered**: (a) Leave `v1 in (u2, v1)` (which always evaluated `True` and resulted in `0` rewired edges); (b) Replace with `if u1 == u2 or v1 == v2 or u1 == v2 or v1 == u2: continue` ensuring distinct non-no-op swaps without introducing self-loops, paired with a non-vacuous `rewired_count > 0` regression assertion in `tests/unit/test_views_v3.py`.
  - **Decision**: Option (b).
  - **How**: Fixed swap predicate in `src/repolens/store/views.py` and added explicit `rewired_count > 0` assertion in `tests/unit/test_views_v3.py`.
  - **Why**: Prior `test_views_v3.py` passed vacuously with `rewired=0`; Phase 4 `E2` `shuffled` controls require genuine degree-preserving endpoint rewiring.
  - **Impact**: High — fixes `shuffled` edge views (and notes pre-fix Phase 3 `shuffled` CSV caches under `results/phase3/` should be refreshed if reused statically).
  - **Reversibility**: Easy.

- **ID**: D-5-08
  - **Ambiguity**: PyCG micro-benchmark macros `\RLPycgNatFOne`, `\RLPycgToolFOne`, and `\RLPycgNaiveFOne` emitted `PENDING` in `paper/generated/numbers.tex` because `src/repolens/paper/generator.py` queried `"summary_by_provider"` while `eval_pycg_micro.json` emits `"overall"`.
  - **Options considered**: (a) Rename keys in raw Phase 2 JSON; (b) Support `"overall"` (with fallback to `"summary_by_provider"`) cleanly in `generator.py` and re-run `repolens paper numbers && repolens paper check`.
  - **Decision**: Option (b).
  - **How**: Updated `src/repolens/paper/generator.py` and added non-pending regression checks in `tests/unit/test_paper.py`.
  - **Why**: Preserves immutable raw artifact hashes while surfacing real computed F1 scores (`0.929`, `0.786`, `0.750`).
  - **Impact**: Medium — populates Section 6 (`06_results_rqa.tex`) PyCG micro-benchmark numbers cleanly.
  - **Reversibility**: Easy.

- **ID**: D-5-09
  - **Ambiguity**: Core-only package import failure (`A6` / `[rank]` extras): `repolens.cli` and `repolens.evidence.builder` triggered eager top-level `lightgbm`, `sklearn`, and `numpy` imports via `repolens.rank.__init__`, `rank/cli.py`, and `exp/cli.py`.
  - **Options considered**: (a) Require `[rank]` in core dependencies; (b) Switch `repolens/rank/__init__.py` to PEP 562 lazy `__getattr__` and defer heavy ML/stats imports into CLI command handlers so `doctor`, `index`, `stats`, `export`, `symbols`, `explain`, and `evidence` run with zero optional extras.
  - **Decision**: Option (b).
  - **How**: Updated `src/repolens/rank/__init__.py`, `src/repolens/rank/cli.py`, and `src/repolens/exp/cli.py`, verified via `tests/unit/test_packaging.py::test_core_cli_imports_without_optional_extras` blocking optional extras at import time.
  - **Why**: Keeps core installation lean and faithful to `pyproject.toml` `[project.optional-dependencies]`.
  - **Impact**: Medium — guarantees zero accidental hard dependency on ML/plotting/UI extras in core CLI.
  - **Reversibility**: Easy.

- **ID**: D-5-10
  - **Ambiguity**: Inter-rater kappa key mismatch in `src/repolens/exp/guards.py` (`evaluate_final_preconditions` checked `"cohen_kappa_weighted"` whereas `compute_inter_rater_agreement` returns `"weighted_kappa"`) plus missing `repolens exp sign-plan` CLI subcommand referenced in `REPRODUCE.md`.
  - **Options considered**: Read `"weighted_kappa"` first cleanly in `guards.py` (with backwards-compatible fallbacks), expose `repolens exp sign-plan` in `exp/cli.py`, and add dual-rater kappa pass/fail coverage to `tests/integration/test_phase4_synthetic_e2e.py`.
  - **Decision**: Implemented cleanly in `guards.py`, `exp/cli.py`, and `test_phase4_synthetic_e2e.py`.
  - **How**: Verified agreeing raters pass `human_labels_complete` and low-kappa raters fail cleanly.
  - **Why**: Prevents `--stage final` preconditions from wrongly rejecting valid dual-rater human annotations.
  - **Impact**: High — fixes Task F gate accuracy without modifying any thresholds or plans.
  - **Reversibility**: Easy.

- **ID**: D-5-11
  - **Ambiguity**: Windows drive-relative path edge case (`C:secret.txt`) in `_safe_canonical_file` (`src/repolens/ui/server.py`) and hardening leakage/purity test coverage (`eval/corpus.py`, `test_features.py`).
  - **Options considered**: Reject any Windows drive prefix via `ntpath.splitdrive(rel_path)[0]` (`403` Forbidden), include `bench/dbs/` inside `check_heldout_leakage`, and include `"store"` & `"views"` inside `test_o16` AST import ban.
  - **Decision**: Applied all three hardening checks with regression coverage in `tests/unit/test_ui.py` and `tests/unit/test_features.py`.
  - **How**: Verified `C:secret.txt` returns HTTP `403`.
  - **Why**: Closes OS-specific path traversal and static guard holes cleanly.
  - **Impact**: Low/Medium — strengthens security and leakage guarantees.
  - **Reversibility**: Easy.

- **ID**: D-5-12
  - **Ambiguity**: Resolving independent audit finding `OD-1` (`O23`) where `v1.0.1` (`58a3ada6e322a016`) differed from the authoritative 41-feature specification (e.g., lexical BM25 columns in `C1`–`C7`, `cyclomatic` in `G13`, missing AST/complexity metrics and pure topology distances/paths/weighted degrees).
  - **Options considered**: (a) Freeze `v1.0.1` permanently; (b) Because zero real human questions, labels, or `--stage final` runs exist yet, restore every single slot of `L1`–`L8` (8), `C1`–`C12` (12), `G1`–`G14` (14), and `R1`–`R7` (7) to match the exact authoritative definitions, isolate `x_G` in `src/repolens/features/graph_features.py` without `loc`/`cyclomatic`/`CONTAINS`/`file_path`, preserve `O16` pure lexical isolation in `features/lexical.py`, bump `FEATURE_VERSION` to `"1.0.2"` (`feature_schema_hash() = "81860d5e8db45b9e"`), purge and rebuild all 22 `TRAINVAL` cached feature matrices, and log full audit provenance.
  - **Decision**: Option (b) per owner decision `O23`.
  - **How**: Updated `features/schema.py`, `features/lexical.py`, authored `features/graph_features.py`, rewired `features/extractor.py`, updated `rank/dataset.py`, `exp/runner.py`, `exp/closeout.py`, `paper/generator.py`, added full 41-feature + static `x_G` isolation regression tests in `tests/unit/test_features.py`, rebuilt `results/phase3/features/` cleanly for the 22 `TRAINVAL` repos, and refreshed `docs/FEATURES.md`, `docs/RANKING.md`, and `paper/`.
  - **Why**: Ensures `B6` vs `B7` tests genuine local AST complexity (`C1`–`C12`) + lexical (`L1`–`L8`) + repo context (`R1`–`R7`) against clean structural graph topology (`G1`–`G14`) with zero misplaced signals before human labeling starts.
  - **Impact**: High — invalidates all `v1.0.1` cached feature CSVs and updates `feature_schema_hash` to `81860d5e8db45b9e`.
  - **Reversibility**: Frozen once `bench/labels/final.jsonl` and `--stage final` run.

- **ID**: D-5-13
  - **Ambiguity**: Resolving `OD-2` (`O24`): validating `O2-AMENDMENT` (`fmt -> spdlog`), indexing all 8 `TEST` repos into `bench/dbs/`, and handling `spdlog`'s low clean parse rate (`0.1899 < 0.2`).
  - **Options considered**: (a) Replace `spdlog` with another C++ repo (`nlohmann-json` at 282k LOC in `weak_only`, nearly 3x above the 100k LOC quota cap); (b) Keep `spdlog` (`2,651` functions, `60/189` clean Tier-1 files, `2,575` functions extracted across `128` partial files, zero `fmt`-style macro tuning), record an explicit `clean_parse_exceptions` entry in `bench/splits.json`, add `verify_test_parse_quality` guard in `qa/splits.py` + `tests/unit/test_qa.py`, disclose all Phase 2–4 `TEST` exposure in `EVAL_PROTOCOL.md`, `ANALYSIS_PLAN.md`, `VIVA_QA.md`, and `paper/`, and smoke-check `qa pool --final` on temporary probe queries with immediate cleanup.
  - **Decision**: Option (b) per owner decision `O24`.
  - **How**: Indexed `axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer` (`providers=native,naive_name`), updated `bench/benchmark_repos.json` (`spdlog.clean_parse_rate=0.1899`) and `bench/splits.json` (`splits_sha256: b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`).
  - **Why**: Keeps `fmt` out of `TEST` after Phase 2 tuning, preserves 30-repo `[5k, 100k]` stratification without fabricating or tuning on `TEST`, and guards against un-excepted low-parse `TEST` additions.
  - **Impact**: High — completes `bench/dbs/` for blind pooling while preserving zero-label isolation.
  - **Reversibility**: Frozen once `FROZEN.lock` is generated.

- **ID**: D-5-14
  - **Ambiguity**: Resolving `OD-3` (`O25`): refreshing every artifact computed under the pre-fix zero-swap `shuffle_edges_in_memory`.
  - **Options considered**: Re-verify `shuffle_edges_in_memory` rewired percentages & exact degree preservation across all 7 languages (`click`, `chi`, `jansson`, `express`, `hono`, `gson`, `doctest`), rebuild all 22 `TRAINVAL` `shuffled:20260101` feature matrices cleanly, re-run synthetic closeout (`results/phase4/dev/`) + planted/null/label-shuffled controls + `paper numbers`, and remove stale pre-fix `feature_views_summary.json` (`spdlog`).
  - **Decision**: Implemented cleanly per owner decision `O25`.
  - **How**: Re-ran `rebuild_phase3_features.py`, `eval retrieval-efficiency`, `generate_phase4_closeout`, `eval report --phase 3`, `exp report --phase 4 --stage dev`, and `paper numbers`.
  - **Why**: Guarantees all shuffled topology baselines, synthetic closeouts, and LaTeX macros reflect the genuine degree-preserving rewired `views.py` implementation and `v1.0.2` features.
  - **Impact**: Medium — updates Phase 3 raw summaries, Phase 4 `dev` synthetic closeout, and `paper/generated/numbers.tex`.
  - **Reversibility**: Deterministic from inputs.

- **ID**: D-5-15
  - **Ambiguity**: Resolving `OD-4` (`O26`): expanding `tests/fixtures/resolve/{go,c,cpp}` to `>= 25` semantic cases each and grading per-language fixture pass rates.
  - **Options considered**: (a) Leave 20-case fixtures or tune C++ resolver heuristics on corpus repos; (b) Expand `go` (`36` cases), `c` (`34` cases), and `cpp` (`37` cases) cleanly covering aliasing, shadowing, same-name cross-package/cross-TU collisions, interface/virtual dispatch, overloads, include chains, and macros/callbacks without touching parser/resolver code, and mark **C++ (`83.8% < 85%`) as `experimental`** in `docs/LANGUAGE_SUPPORT.md` and `docs/EVAL_PROTOCOL.md`.
  - **Decision**: Option (b) per owner decision `O26`.
  - **How**: Added fixtures & golden assertions in `tests/fixtures/resolve/{go,c,cpp}` and `tests/integration/test_resolver_goldens.py`, and recorded all 7 language pass rates honestly.
  - **Why**: Exposes real C++ cross-TU namespace-alias and out-of-line overload limits without any forbidden tuning on held-out/TEST repos.
  - **Impact**: Low/Medium — tightens resolver honesty and CI regression coverage.
  - **Reversibility**: Easy.

- **ID**: D-7-01
  - **Ambiguity**: The comparative study (Section 5) required pairwise definition-set overlap across tools (and raw ctags kind distributions), native vs `naive_name` vs `pycg` call-edge overlap, Aider-style file-PPR vs RepoLens ranking agreement (`Kendall τ`, `Spearman ρ`, `top-k` overlap), Bland–Altman complexity differences vs Lizard/Radon, and fine-grained 6-stage pipeline timings for Amdahl decomposition—none of which were stored at that granularity in `results/phase2/raw/`.
  - **Options considered**: (a) Leave those comparisons as `[PENDING]` or aggregate-only guesses; (b) Run a strictly read-only post-hoc exploratory comparative script (`docs/paper_source/calc/run_exploratory_dev.py`) restricted exclusively to the 16 `eval_role=dev` repositories (zero `heldout`, zero `TEST`, zero `--final` flags, zero edits to frozen `src/`), record full provenance metadata, summarize deterministically via `docs/paper_source/calc/calc_exploratory_summary.py`, and label every resulting number `[EXPLORATORY/POST-HOC]` in the manuscript.
  - **Decision**: Option (b).
  - **How**: Executed `run_exploratory_dev.py` with fixed seed `20260101` over the 16 `dev` repositories (`click`, `pytest-dev`, `express`, `yargs`, `sinon`, `hono`, `zustand`, `date-fns`, `picocli`, `retrofit`, `chi`, `viper`, `jansson`, `llhttp`, `doctest`, `yaml-cpp`) saving raw per-repo metrics to `docs/paper_source/calc/raw/exploratory_dev_study.json`, then aggregated them deterministically to `docs/paper_source/calc/out/exploratory_dev_summary.json`.
  - **Why**: Enables rigorous, evidence-backed comparative claims without violating the held-out/TEST freeze rules (`0.1`, `0.3`).
  - **Impact**: Medium — enriches Section 5 comparative evidence exclusively on `dev` repositories while preserving complete `heldout`/`TEST` isolation.
  - **Reversibility**: Easy — removing `docs/paper_source/calc/raw/` and `out/` reverts all exploratory artifacts without touching `src/` or frozen `results/`.

- **ID**: D-7-02
  - **Ambiguity**: Computing the Capability Coverage Index (`CCI(t)`) across nine structural/retrieval/reproducibility dimensions (`D1`–`D9`) requires handling weights transparently without cherry-picking weights favoring RepoLens.
  - **Options considered**: (a) Single hand-picked weight vector; (b) Report equal weights (`w_d=1`), priority weights (`w_d=2` for core static-analysis/ranking/evidence dimensions `D1`–`D4` and `1` for `D5`–`D9`), and a seeded Monte Carlo sensitivity analysis over `1,000` Dirichlet random weight vectors (`seed=20260101`) showing rank stability (`Spearman ρ`, min/median/mean/max rank per tool), explicitly framed as a descriptive summary rather than an empirical measurement.
  - **Decision**: Option (b).
  - **How**: Implemented in `docs/paper_source/calc/calc_capability_and_pareto.py` outputting `docs/paper_source/calc/out/capability_and_pareto.json` and Pareto/CCI plots under `docs/paper_source/calc/out/figures/`.
  - **Why**: Prevents misleading single-index claims and quantifies rank robustness under alternative practitioner priorities.
  - **Impact**: Low — affects only descriptive tables/figures in Section 5.2 and 5.5.
  - **Reversibility**: Easy — deterministic script from documented rubric.

- **ID**: D-7-03
  - **Ambiguity**: Several planning docs (`ANALYSIS_PLAN.md`, `FEATURES.md`, `EXPERIMENTS.md`, `ARCHITECTURE.md`, `LANGUAGE_SUPPORT.md`) differ in minor details from the frozen `src/repolens/` code (`D2` reciprocal rank vs z-score, `B0..B4a` numbering, `G4/G5/G7` edge/ambiguity counts, structural `IMPLEMENTS` Go-only, JSON vs pickle cache), and tools such as CodeQL, Joern, Semgrep, SCIP, OpenGrok, Understand, Sourcetrail, and `aider-chat` are not installed locally or carry benchmarking licence limits.
  - **Options considered**: (a) Patch `src/` or install/run unverified tools; (b) State exact code behavior with `file:line` citations, record discrepancies in `HANDOFF.md`, and mark unavailable/licence-restricted external tools `NOT-RUN` with explicit reason.
  - **Decision**: Choose option (b) per Rule 0.1 and Rule 0.3.
  - **How**: Documented every code/doc discrepancy in Parts 3, 5, Appendices, and `HANDOFF.md`; marked unavailable tools `NOT-RUN` in Appendix M and Sections 5.2–5.3.
  - **Why**: Preserves codebase freeze (`81860d5e8db45b9e`) and strict scientific/licensing honesty.
  - **Impact**: High — ensures exact reproducibility of published equations and tables.
  - **Reversibility**: Complete.

## Phase 6 Decisions (D-6-01 to D-6-06)

- **ID**: D-6-01
  - **Ambiguity**: `python-multipart` is not installed in the environment; whether to add a new runtime PyPI dependency for `/api/v1/intake/upload/batch` and `/api/v1/intake/upload/zip` or parse multipart payloads directly.
  - **Options considered**: (a) Add `python-multipart` to `[ui]` optional dependencies; (b) Implement a strict, size-and-part-bounded pure-Python `parse_multipart_form_data` helper in `src/repolens/ui/security.py`.
  - **Decision**: Option (b).
  - **How**: Implemented `parse_multipart_form_data(content_type, body, max_parts=..., max_total_bytes=...)` supporting browser `FormData` and `httpx` multipart uploads with zero extra dependencies.
  - **Why**: Keeps `[ui]` offline-installable with zero new packages while bounding memory and part counts strictly.
  - **Impact**: Low — isolated to `ui/security.py` and `ui/server.py`.
  - **Reversibility**: Easy.

- **ID**: D-6-02
  - **Ambiguity**: Starlette's `@app.middleware("http")` (`BaseHTTPMiddleware`) and `StaticFiles` invoke `anyio.create_task_group()` / `anyio.to_thread.run_sync()`, which fail under synchronous ASGI coroutine test harnesses (`_SyncASGITestClient`) without an active event loop.
  - **Options considered**: (a) Rewrite Phase 5 tests; (b) Implement `_SecurityASGIMiddleware` directly as a pure ASGI callable and serve `/static/*` synchronously with canonical path-traversal checks.
  - **Decision**: Option (b).
  - **How**: Replaced `BaseHTTPMiddleware` with `_SecurityASGIMiddleware` (`ui/server.py`) enforcing `Host`, `Origin`/`Referer`, `--allow-remote` token, `X-RepoLens-CSRF`, `SlidingWindowRateLimiter`, and strict CSP/security headers at the raw ASGI boundary.
  - **Why**: Preserves 100% compatibility with both Uvicorn and synchronous ASGI tests with lower overhead.
  - **Impact**: Medium — improves server latency and testability.
  - **Reversibility**: Easy.

- **ID**: D-6-03
  - **Ambiguity**: How `repolens ui` should balance Phase 5 direct-DB opening (`repolens ui <db>` / `create_ui_app(db_path=...)`) with Phase 6's product Landing page (`repolens ui` with zero args) and `offline` health flag.
  - **Options considered**: (a) Break legacy `create_ui_app(db_path=...)` callers; (b) Default `repolens ui` (no args) to the Landing page with `offline=False` unless `--offline` or `REPOLENS_OFFLINE=1` is set, while preserving `create_ui_app(db_path=...)` / `source_path=...` direct workspace startup with isolated `.repolens_ui_state` and `offline=True` when `offline` is omitted.
  - **Decision**: Option (b).
  - **How**: Updated `ui/cli.py` and `ui/server.py`; legacy `/api/*` aliases resolve against the active project alongside versioned `/api/v1/*`.
  - **Why**: Delivers the full Phase 6 product UX while keeping every Phase 5 test and CLI workflow intact.
  - **Impact**: Medium — governs UI startup and API routing.
  - **Reversibility**: Easy.

- **ID**: D-6-04
  - **Ambiguity**: Deep Windows data-dir/pytest paths combined with 64-char SHA-256 `graph_hash` + 16-char `tokenizer_hash` `.idx.pkl.gz.<pid>.tmp` cache filenames exceeded Windows `MAX_PATH` (260 chars), causing `RetrievalIndex.save_cache` to fail during background UI indexing.
  - **Options considered**: (a) Shorten cache filenames (changing Phase 3 cache keys); (b) Keep Phase 3 cache filenames unchanged and apply Windows extended-length `\\?\` prefix (`_win_long_path`) in `RetrievalIndex.save_cache` / `load_or_build` when path length `>= 240`.
  - **Decision**: Option (b).
  - **How**: Added `_win_long_path` in `src/repolens/retrieve/bm25.py` (`save_cache` and `load_or_build`).
  - **Why**: Preserves frozen Phase 3 cache key determinism while fixing Windows long-path failures across all UI and CLI indexing paths.
  - **Impact**: High — eliminates Windows `MAX_PATH` cache failures without touching frozen hashes.
  - **Reversibility**: Easy.

- **ID**: D-6-05
  - **Ambiguity**: Relative archive/upload paths starting with `../` were stripped by `.lstrip("./")` in `validate_rel_archive_path`, turning `"../../evil.py"` into `"evil.py"` instead of rejecting it.
  - **Options considered**: Strip only explicit `"./"` prefix segments (`while norm.startswith("./"): norm = norm[2:]`) before validating every path component against `".."` / `.` / Windows 8.3 shortnames / NTFS streams.
  - **Decision**: Replaced `.lstrip("./")` with explicit `"./"` prefix stripping in `ui/security.py`.
  - **How**: Verified with parameterized hostile-zip & traversal tests (`ZIP_UNSAFE_PATH`).
  - **Why**: Prevents zip-slip and upload path-traversal bypasses.
  - **Impact**: High — security fix.
  - **Reversibility**: Easy.

- **ID**: D-6-06
  - **Ambiguity**: Question router `DEFINE` regex (`where is X`) risked capturing two-word prose concepts like `"where is authentication checked"` instead of routing them to `CONCEPT` retrieval.
  - **Options considered**: Keep greedy `DEFINE` or reject un-punctuated multi-word prose/passive-participle targets in `DEFINE`/`EXPLAIN`/`CALLERS`/`CALLEES`/`TESTS` unless backticked/qualified.
  - **Decision**: Added `_looks_like_concept_target` guard in `src/repolens/ask/router.py` (`rules.yaml` v1.0.0) so prose concept questions route cleanly to `CONCEPT`.
  - **How**: Verified over 65+ parameterized question phrasings in `tests/unit/test_ask_router.py`.
  - **Why**: Keeps deterministic rule-based routing accurate without ML/LLM fallback.
  - **Impact**: Medium — improves Q&A intent precision.
  - **Reversibility**: Easy.

- **D-7-04 — Line narration delimiter & multi-line continuation handling (`explain_line.py`)**:
  - **Ambiguity**: Tree-sitter walks on single-line ranges selected punctuation/closing delimiters (`}`, `)`, `]`), Go `statement_list` wrappers, and multi-line string/comment continuations as fallback AST types (>27% fallback rate on dev repos).
  - **Options considered**: (a) Leave raw_text fallback, (b) Filter delimiter/container nodes and classify multi-line string/comment continuations deterministically while adding missing AST node templates.
  - **Decision**: (b), and restrict `measure_template_coverage()` to the 7 Tier-1 AST languages.
  - **Why**: Drops fallback rate below 5% on all 7 dev repos (`click` 0.37%, `express` 0.00%, `hono` 0.74%, `picocli` 1.19%, `chi` 0.33%, `jansson` 1.08%, `doctest` 3.34%).
  - **Impact**: Accurate, deterministic line narration without false fallback warnings.
  - **Reversibility**: Easy.

- **D-7-05 — Separate `learn.db` keyed by `(graph_hash, content_hash)` (`learn/store.py`)**:
  - **Ambiguity**: Whether to add learning tables to `repolens.db` (requiring migration v4) or isolate them in `learn.db`.
  - **Decision**: Separate `learn.db` alongside `repolens.db`; cache tables invalidate automatically when `graph_hash` or `learn_content_hash` changes, while user progress (Leitner boxes, studied items, explain-it-back text, finding statuses) persists across re-indexes.
  - **Impact**: Zero mutation to frozen Phase 1–4 `repolens.db` schemas.
  - **Reversibility**: Easy.

- **D-7-06 — Draft-needs-review content governance (`learn/content.py`)**:
  - **Decision**: All 316 curated items (7 template packs, 69 Improve rules, 70 concept notes, 160 interview questions, 10 design prompts) carry `status: draft-needs-review` and `reviewed_by: []` and render a visible `draft` badge until owner review.
  - **Reversibility**: Easy.

- **D-7-07 — Strict zero-`innerHTML` Learning UI (`ui/static/learn.js`)**:
  - **Decision**: Implemented all Learning Workspace tabs (`Learn`, `Read`, `Architecture`, `Improve`, `Practice`, `Interview`, `System Design`) in `learn.js` using `document.createElement` + `textContent` and `DOMParser` for sanitized local SVG only.
  - **Reversibility**: Easy.

- **D-7-08 — Non-grading Explain-it-back & premise-checked Interview prep**:
  - **Decision**: `explain_back.py` reports keyword coverage only with explicit `"not a grade"` notice; `interview/engine.py` filters curated questions against factual `graph` premises so ungrounded DB/cache/async questions are never asked on projects lacking those blocks.
  - **Reversibility**: Easy.

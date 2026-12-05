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
  - **Impact**: High — makes 42-repo Phase 2 evaluation computationally tractable on a single workstation.
  - **Reversibility**: Easy — pure in-memory algorithmic optimizations.

- **ID**: D-2-08
  - **Ambiguity**: Running `PyCG` (`pycg==0.0.8`) alongside RepoLens Python 3.13 + handling Windows WinGet/CreateProcess path limits for baseline CLI tools (`rg`, `ctags`, `lizard`, `pycg`).
  - **Options considered**: (a) Downgrade RepoLens runtime to Python 3.9; (b) Mark PyCG unavailable; (c) Install `pycg==0.0.8` (+ `setuptools<70`) in an isolated Python 3.9 venv (`.eval_venvs/pycg`) invoked via a lightweight `MetaPathFinder` shim (`pycg.* -> PyCG.*` case-mismatch fix + Windows backslash normalization), and add `chunk_file_args` + WinGet package discovery in `eval/tools/common.py`.
  - **Decision**: Option (c).
  - **How**: Verified live via `repolens eval doctor` and `repolens eval pycg-micro` (`ripgrep 16.0.0`, `Universal Ctags 6.1.0`, `lizard 1.26.1`, `radon 6.0.1`, `aider_style networkx-3.7`, and `pycg 0.0.8` all live and reproducible offline).
  - **Impact**: High — enables live comparison against all 7 offline baseline tools in RQ-A.
  - **Reversibility**: Easy — strictly isolated inside `src/repolens/eval/tools/` and `.eval_venvs/`.

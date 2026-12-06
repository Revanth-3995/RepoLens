# RepoLens BTech Major Project — Viva & Thesis Defense Q&A (40 Questions)

All answers below cite exact implemented modules, pre-registered rules (`O1`–`O22`), logged decisions (`D-*` in [DECISIONS.md](DECISIONS.md)), and empirical numbers from verified Phase 2–4 artifacts. Pending human-labelled experiments explicitly state decision criteria under [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md).

---

## Architecture & Determinism (Q1–Q10)

1. **Why avoid LLMs entirely in a code comprehension and retrieval project?**
   LLMs introduce network/latency dependencies, token costs, nondeterministic generation, and risk mixing factual AST observations with hallucinated behaviour. RepoLens tests how far deterministic offline static analysis + classical/learned IR (`BM25F`, Personalized PageRank, LightGBM over explicit graph features) + fixed `O17` templates (`src/repolens/evidence/templates/en.yaml`) go cleanly without executing analyzed code or calling models (`docs/ARCHITECTURE.md`).

2. **Why store raw byte offsets (`start_byte`, `end_byte`, 0-based byte columns) instead of UTF-16 or character offsets?**
   Tree-sitter operates natively over UTF-8 byte offsets. Storing raw byte ranges (`NodeRecord`, `EdgeRecord.call_site` in `src/repolens/graph/ir.py`) lets `SourceReader.read_text` (`src/repolens/ingest/source_reader.py`) slice exact source snippets deterministically across CRLF/LF and non-ASCII encodings while verifying the file's SHA-256 `content_hash` (`D-1-*`).

3. **How do you guarantee identical `graph_hash` across Windows/Linux, `--jobs 1` vs `--jobs 8`, and CRLF vs LF?**
   File discovery normalizes paths to POSIX, adapters are pure and stateless (`adapter.extract()`), extracted records are merged in sorted deterministic order, `--jobs` scaling tests (`results/phase2/raw/f1_jobs_scaling.csv`, 20 rows across 1–8 jobs on `click`, `chi`, `hono`, `doctest`, `picocli`) confirm `hash_match_all_jobs == True`, CRLF-vs-LF normalization preserves Node IDs, Edge IDs, line/col coordinates, and `qualified_name` while hashing raw file bytes for `SourceReader` verification, and `--incremental` cache runs preserve exact `graph_hash` across commits.

4. **Why separate Phase 1 raw `edges` from Phase 2 `edge_resolutions` and Phase 3 `edge_views`?**
   Immutability (`O3` / Schema `v2` & `v3`, `src/repolens/store/schema.py`). Keeping Phase 1 `edge.id` independent of `dst` and resolution status lets multiple providers (`native`, `naive_name`, `pycg`) attach competing resolutions cleanly without mutating historical snapshots. Degree-preserving shuffled and degraded graphs operate via read-only views (`src/repolens/store/views.py`).

5. **How does RepoLens balance Python `ast` with `tree-sitter` without brittle parser failures?**
   `tree-sitter` is primary because it recovers partial CSTs on broken syntax files; stdlib `ast` enriches Python nodes (decorators, class bases, docstrings) keyed by `(start_line, start_col)` and falls back cleanly to `tree-sitter`-only if `ast.parse()` raises `SyntaxError`. `eval_symbols_final.json` confirms 100.0% coverage of stdlib `ast` oracle functions (`python_ast_oracle`) across the corpus.

6. **How did you handle `PyCG` only supporting older Python (`pycg==0.0.8` on Python 3.9)?**
   Documented in `D-2-*` (`docs/DECISIONS.md`), `PyCG` executes inside an isolated companion environment (`.eval_venvs/pycg`) invoked by a wrapper subprocess (`src/repolens/resolve/pycg_provider.py`), keeping RepoLens clean on Python 3.11+ (`3.13.3` tested) while measuring `PyCG` fairly on both micro-benchmarks and dev repos (`results/phase2/raw/eval_pycg_micro.json`).

7. **How does incremental caching work (`--incremental`)?**
   `ParseCache` stores extracted `ExtractedFacts` keyed by raw-byte `content_hash`, extractor version, and options. Across 20 git commits per repo (`results/phase2/raw/eval_incremental.json`), every commit produced bit-identical `graph_hash` with `1.086x` speedup on `click` and `1.149x` on `doctest`; small repos like `chi` (`0.988x`) show why SQLite write + resolution dominate parse time once parse time drops to ~110 ms.

8. **What happens on files with syntax errors (`ParseStatus.PARTIAL`) or C/C++ preprocessor macros?**
   We never silently pretend partial graphs are complete: partial files record diagnostics in SQLite (`diagnostics`), flag `PARTIAL_PARSE WARNING` inside `O17` evidence bundles (`src/repolens/evidence/builder.py`), and surface warning banners in the UI Source Inspector (`/api/source`) and line comprehension cards (`src/repolens/comprehend/cards.py`).

9. **Why limit comprehension cards (`repolens explain`) to extracted facts + static inference?**
   Writing natural-language "summaries" without an LLM risks overclaiming developer intent. Comprehension cards output verbatim signatures, verbatim docstrings (`"No docstring present"` if empty), exact AST metrics (`cyclomatic`, `max_nesting`, `decision_points`), caller/callee counts grouped by status (`resolved|ambiguous|unresolved|dynamic`), Tarjan file SCC cycles, and threshold risk flags with `EXTRACTED_FACT`/`STATIC_INFERENCE` labels.

10. **What security controls protect the offline browser UI (`repolens ui`)?**
    Defaults to loopback `127.0.0.1` (`--host` outside loopback prints an explicit security warning), injects a strict `Content-Security-Policy` blocking external scripts/network origins, serves zero third-party CDNs, canonicalizes `/api/source` file paths against `indexed_root.resolve()` returning HTTP `403` on traversal attempts, and escapes all DOM text with `textContent` (zero `innerHTML`).

---

## Static Analysis & RQ-A Results (Q11–Q20)

11. **Why is call resolution `18.5%` in C++ and `18.5%` in TypeScript compared to `41.0%` in C and `36.7%` in Python?**
    Static without compilation: TypeScript interfaces/type-level imports and C++ templates/overloads/macros generate many call sites whose target cannot be resolved unambiguously from syntax alone without full compiler AST/clangd type solving (`results/phase3/raw/task0_audit.json`, `results/phase4/dev/task0_phase5_closeout.json`). Unresolved/ambiguous calls are explicitly typed (`ambiguous`, `unresolved`, `dynamic`) instead of guessed.

12. **Why does `repolens` beat `PyCG` on the Python micro-benchmark (`F1=0.929` vs `0.786`) while still having `46.6%` unresolved calls corpus-wide?**
    On well-structured self-contained Python fixtures (`tests/fixtures/pycg_micro`), `native` handles local bindings, imports, and class inheritance cleanly; corpus-wide (`60,530` Python call edges), ~half of unresolved calls hit stdlib/third-party packages (`BUILTIN_OR_STDLIB`, `EXTERNAL_PACKAGE`) not indexed inside the repository snapshot (`d8_dev50_check.csv`).

13. **How close are RepoLens cyclomatic complexity scores to `lizard` and `radon`, and why is Java lower (`rho=0.769`)?**
    Spearman $\rho$ against `lizard` (`results/phase2/raw/eval_complexity_final.json`) reaches `0.972` (C), `0.948` (Go), `0.948` (Python), `0.907` (C++), `0.889` (JS), `0.846` (TS), and `0.769` (Java). Java differs where `lizard` vs our AST rules (`src/repolens/metrics/decision_points.yaml`) count lambdas, anonymous inner class methods, or switch/ternary constructs differently, while `radon` excludes class-scoped methods under some matching rules (`FINDINGS.md`: `radon rho=0.425`).

14. **How fast and compact is RepoLens relative to simpler tools?**
    Across all 42 repos (`eval_efficiency_final.json`), RepoLens median indexing wall time is `2291.2 ms` (`7.60 KLOC/s`, median peak RSS `83.4 MB`, median SQLite size `12.68 MB` = `402.6 KB/KLOC`). Pure regex/tag scanners (`ripgrep 57.0 ms`, `ctags 168.3 ms`, `tree-sitter tags 742.7 ms`) are faster because they skip resolution, metrics, and persistent Graph IR indexing, whereas Python `PyCG` takes median `24,292 ms` (>10x slower than RepoLens full polyglot pipeline!).

15. **How stable is PageRank when static edges are incomplete?**
    In `eval_robustness_final.json`, dropping 10% of edges (random, by-kind, or by-status) keeps mean PageRank Spearman $\rho \ge 0.987$; even at 50% random edge removal, mean $\rho = 0.922$. That structural resilience motivates testing Hypothesis `E4` in Phase 4.

16. **How do C and C++ `compile_commands.json` and header matching work?**
    When provided (`--compile-commands`), `-I` include directories augment `#include` resolution alongside header-guard/same-directory matching (`docs/DECISIONS.md`). Without build databases (`c_cpp_benchmark_coverage` in `task0_audit.json`), resolution relies strictly on header names and relative includes, yielding `41.0%` resolved calls in C vs `18.5%` in C++.

17. **What are `d8_dev50_check.csv` findings on error/unresolved call taxonomy?**
    Across 50 stratified dev calls (`results/phase2/raw/d8_dev50_check.csv`), 16 resolved, 5 were ambiguous, and 29 unresolved breakdown cleanly into `NO_CANDIDATE` (15), `BUILTIN_OR_STDLIB` (5), `EXTERNAL_PACKAGE` (4), `PARSE_PARTIAL` (3), and `MACRO` (2).

18. **Why wasn't Aider's live CLI evaluated directly?**
    `aider-chat` requires an LLM API key and was unavailable cleanly offline (`available: false` in metadata); instead, we implemented a faithful graph-only structural analogue (`aider_style` via `networkx` file-reference PageRank -> `B4a`) measured deterministically under identical tokenization.

19. **What is pending for Phase 2 finalization?**
    Only human gold edge precision annotations on the stratified held-out sample (`gold_scores: null` currently in `eval_calls_final.json`), keeping `\RLGoldCallsPrec` visibly marked `[pending human evaluation]` in the paper.

20. **How did you prevent Phase 2 dev tuning from leaking into held-out metrics?**
    Corpus repos are split by `eval_role` (`dev` vs `heldout` vs `calibration`), checked by `repolens eval guard`, with all Phase 2 adapter refinements frozen before running `repolens eval run-all --final`.

---

## Retrieval, 41 Features & Ranker Design (Q21–Q30)

21. **Why freeze a 41-feature schema (`L:8, C:12, G:14, R:7`) instead of tuning feature engineering after seeing test scores?**
    Post-hoc feature shopping inflates false discovery on 240 queries. Locking feature names, definitions, and schema hash (`1.0.2` / `81860d5e8db45b9e` in `src/repolens/features/schema.py`) before `--stage final` keeps confirmatory `B7 vs B6` causal interpretation clean.

22. **Explain the `O16` (`B6` purity) and `O23` (`x_G` isolation) fixes.**
    First (`O16`), an audit found `L6` held `b4a_aider_file_ppr`, contaminating `B6` with file-graph PageRank (`X8 = B6f/B7f` moved it outside the frozen schema). Second (`O23` / `D-5-12`), audit `OD-1` found `v1.0.1` had drifted on code-field/graph slots (e.g. `cyclomatic` inside `G13`). Prior to collecting any human labels, schema `1.0.2` (`81860d5e8db45b9e`) restored every authoritative slot of `L1..L8`, `C1..C12`, `G1..G14`, and `R1..R7`, isolated `x_G` in `src/repolens/features/graph_features.py` with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path`, and rebuilt all 22 `TRAINVAL` feature caches.

23. **Why did `bench/splits.json` swap `fmt` -> `spdlog` (`O2-AMENDMENT`) and record a parse exception for `spdlog` (`O24`)?**
    `fmt` received Phase 2 macro-neutralisation error classification (`D-2-02`) and `cProfile` profiling (`D-2-05`). Under `O2-AMENDMENT`, `apply_o2_fmt_amendment()` excluded `fmt` from `TEST` (moving `fmt` to `TRAINVAL fold 4`) and selected `spdlog`, the sole remaining eligible `eval_role=heldout` C++ repo in the 30-repo `[5k, 100k]` benchmark (`nlohmann-json` at 282k LOC is nearly 3x the cap in `weak_only`). Because `spdlog` has `clean_parse_rate=0.1899 < 0.2` (`60/189` Tier-1 files parsed cleanly; `2,575/2,651` functions inside 128 partial files), `D-5-13` retains `spdlog` without parser/resolver tuning as a documented C++ macro-partial exception in `bench/splits.json` (`splits_sha256: b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`, verified by `verify_test_parse_quality`) and marks C++ resolution `experimental` (`83.8%` fixture pass rate).

24. **Why not evaluate on standard CodeSearchNet or CoSQA directly for RQ-B?**
    CodeSearchNet evaluates isolated function snippets, discarding imports, callers, file hierarchies, and cross-file dependencies — the exact signals RepoLens builds! RepoLens's 30-repo QA benchmark targets repository-grounded questions (`how/where/what/trace`), complemented by zero-shot patch-localization screening on SWE-bench Verified (`E9`: 425 qualified instances across 11 Python repos <= 350 KLOC, `results/phase4/dev/e9.json`).

25. **Why pick `intfloat/e5-small-v2` (MIT) instead of a code-specific neural retriever like UniXcoder?**
    Under strict open-licence, small CPU-runnable, zero-runtime-network constraints (`D-3-*` in `docs/DECISIONS.md`), code-specific `<150M` HuggingFace candidates were either GPL-gated or lacked verified clean local weights. We explicitly document this in `docs/EVAL_PROTOCOL.md` Section 10 as a conservative threat to validity for `B5`.

26. **Why does Phase 4 use an enlarged `A5` candidate pool (`K <= 300`) and BM25F tail scoring (`O15`)?**
    If a supervised ranker only scores the `BM25F top-100` pool (`bm25only`), graph neighbours outside BM25's top-100 can never improve recall! `A5` pools `BM25F top-100 union B2 top-50 union exact symbol union <=2-hop neighbours`, while `E6 / C2` compares `fixed_pool` and `bm25only` to test whether any gain is genuine structural reranking rather than pool expansion (`O11`, `O15`).

27. **What are `C1` and `C1b` placebo controls (`run_e2_controls`)?**
    `C1` randomly permutes the 14 graph features `x_G` across candidates *within* each query (5 seeds) and retrains `B7`; `C1b` permutes `x_G` across the entire pool. If shuffled `x_G` matches real `B7`, any apparent gain came from extra parameters or regularization rather than meaningful topology!

28. **Why use two-stage cluster bootstrap instead of a paired Wilcoxon test as primary confirmatory inference?**
    Monte Carlo calibration (`results/phase4/dev/simulate_stats.json`, 120 sims at $\text{ICC}=0.10$) shows unclustered paired Wilcoxon over-rejects under $H_0$ (`7.5%` > `5%`) because queries within the same repository are correlated, whereas two-stage cluster bootstrap preserves nominal Type-I error (`2.5%`, 95% CI coverage `96.7%`) and maintains `95.8%` power at $\Delta = 0.08$. Paired Wilcoxon is reported strictly as secondary sensitivity.

29. **What is the statistical sensitivity (MDE) of the 22-repo TRAINVAL sample?**
    From `results/phase4/dev/task0_phase5_closeout.json`, with `n_repos=22`, `queries_per_repo=8`, `ICC=0.10`, and Bonferroni-corrected $\alpha=0.05/3$, analytical MDE is `0.057` NDCG@10 at $\sigma_{\Delta}=0.18$ and `0.070` at $\sigma_{\Delta}=0.22$ (`<= 0.07` threshold), rising to `0.079` (`underpowered caution`) only if variance reaches $\sigma_{\Delta}=0.25$.

30. **What if final `H1` (`B7 > B6`) returns Positive vs Mixed vs Null after human labeling?**
    We pre-committed three distinct interpretation templates in `paper/discussion_variants/{positive,mixed,null}.tex` mapped directly to `docs/ANALYSIS_PLAN.md` stopping rules: **if** Holm-adjusted `{H1, H1b, H1c}` reject AND `C1/C1b/C2` pass -> **then** select `positive`; **if** `H1` helps only on high-resolution languages/trace queries -> **then** select `mixed`; **if** `H1` fails or `C1` matches `B7` -> **then** report `null` honestly without altering hypotheses or hyperparameters.

---

## Evidence Engine, Audit, Packaging & Reproducibility (Q31–Q40)

31. **How does the `O17` evidence path finder select paths deterministically?**
    `find_evidence_paths()` (`src/repolens/evidence/paths.py`) searches undirected allowed edges (`calls`, `references`, `inherits`, `implements`, `tests`, `imports`) from top-10 `B2` seed functions (`max_hops=3`): Tier 1 requires `resolved` edges only, preferring shortest hop count -> highest weakest confidence -> highest path confidence sum -> sorted edge IDs; Tier 2 falls back cleanly to `possible` using `ambiguous` edges with `<= 3` candidates; otherwise emits explicit `NO_RESOLVED_PATH`.

32. **Why forbid phrasing Tier-2 `ambiguous` edges as `"calls"` or `EXTRACTED_FACT`?**
    Equating a 3-candidate name collision with a verified call edge misleads engineers. Unit tests (`tests/unit/test_evidence.py`) enforce that `call_ambiguous` templates always carry label `STATIC_INFERENCE` and wording `"ambiguous reference (N candidates); match to <target> is inferred"`.

33. **How is Experiment `E8` (`O18`) blinded and scored without ground-truth bundle labels?**
    `repolens audit sample` samples 150 bundles strictly from `TRAINVAL` OOF predictions stratified across `(language, path_length, weakest_confidence, tier)` (refusing `TEST` repos via `guard_test_split`). `repolens audit pack` renders offline zero-CDN HTML forms containing call-site/endpoint +/-10-line context snippets and forces `CANNOT_DETERMINE` options alongside 25% independent second-auditor overlap. `repolens audit score` computes Wilson 95% CIs (`wilson1927`), repo-cluster bootstrap CIs, Cohen's $\kappa$, flags `CANNOT_DETERMINE > 5%`, and joins against Phase 2 gold precision.

34. **Why does the UI `/api/search` test enforce p95 `<= 300ms`?**
    Interactive code search stalls developer flow beyond 300 ms. Benchmarking against `bench/dbs/click/repolens.db` inside `tests/unit/test_ui.py` measures cold start (`<= 5.0s`) and p95 `/api/search` response latency (`<= 300ms`), enabled by pre-cached `RetrievalIndex` + cached adjacency in `paths.py`.

35. **How does `repolens paper check` prevent accidental hallucinated numbers or hype words in the thesis paper?**
    Every empirical number in `paper/sections/*.tex` uses auto-generated `\RL...` macros traced via SHA-256 hashes inside `paper/claims_register.csv`. `repolens paper check` (`src/repolens/paper/checker.py`) fails exit code `1` on any undefined `\RL*` macro, broken `\input` or `\cite`, claim SHA-256 mismatch, forbidden hype word (`first`, `unique`, `state-of-the-art`, `novel system`, `revolutionary`, `no existing tool`), or un-whitelisted literal number in prose.

36. **Why were `paper/refs.bib` entries tagged `TODO-VERIFY` instead of filling full metadata from memory?**
    Hard project integrity forbids fabricating DOIs, author lists, pages, or venues not directly verified inside workspace files (`paper/REFS_TODO.md` tracks all 15 entries cleanly for pre-submission bibliography verification).

37. **Why do release artifacts exclude `corpus/repos/*` and `.db` files (`O22`)?**
    Redistributing cloned third-party repositories inside a wheel or zip bundle risks license incompatibilities and repository bloat. `repolens release build` (`src/repolens/release/builder.py`) enforces `O22` exclusion, refuses non-draft releases while `preconditions_status.json` is unsatisfied, and outputs `DATASHEET.md` + `SHA256SUMS.txt`.

38. **Why is `LICENSE` set to `OWNERS TO DECIDE`?**
    Wait: final software relicensing is a legal ownership choice for the BTech authors/institution (`CITATION.cff` and `LICENSE` carry explicit `OWNERS TO DECIDE` placeholders alongside full third-party licence inventory in `THIRD_PARTY.md`).

39. **How long is the remaining human work to reach `--stage final`?**
    Under our explicit itemized budget (`results/phase4/dev/task0_phase5_closeout.json`), authoring 240 questions (16.0h), judging ~8,400 pool pairs (49.0h), 25% overlap adjudication (18.2h), E8 audit of 188 bundles (9.4h), and Phase 2 edge annotations (10.3h) total `102.9` core person-hours across the team (plus ~5.0h optional usability pilot).

40. **If an external examiner checks out this repo today without internet, how do they verify everything in <2 minutes?**
    Run `make repro-small`: executes `repolens doctor`, `repolens version --verbose`, fast unit/integration tests across evidence bundles (`O17`), E8 audit (`O18`), 5-level comprehension cards (7 languages), offline UI endpoints + CSP + path-traversal tests, paper verification, and draft release packaging — offline, deterministically, and zero LLM calls.

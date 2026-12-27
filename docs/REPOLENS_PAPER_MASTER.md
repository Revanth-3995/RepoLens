# RepoLens: Master Technical Document for Research Paper Preparation

> [!NOTE]
> **Document Scope and Provenance Status.** This self-contained master technical document (`docs/REPOLENS_PAPER_MASTER.md`) supersedes `docs/PAPER_SOURCE.md` (retained untouched as historical v2). Every claim, equation, algorithm, table, number, and caveat inside this document is verified directly against current repository source code (`src/repolens/`), frozen research artifacts (`results/`, `bench/`, `corpus/`), and deterministic calculations (`docs/paper_source/calc/`). Provenance tags appear inline throughout: `[src: path:key-or-row]` for existing result files, `[calc: script->output]` for deterministic derived computations, `[exp: raw-file]` for exploratory/post-hoc measurements strictly on `eval_role=dev` repositories, `[SYNTHETIC]` for pipeline plumbing sanity checks, and `**[PENDING: reason]**` for human-dependent items not yet executed.

---

# Front Matter: HOW TO USE THIS FILE (For the Paper Writers)

## What This Document Is
This file is the single, self-contained technical source from which the RepoLens IEEE research paper (and any extended journal or technical-report version) can be drafted without needing to open the repository. It unifies:
1. **Frozen Core Research System (Phases 1–5):** The offline, deterministic, non-executing polyglot static analysis pipeline (`GraphIR`, Tier-0/1/2 adapters, C3/CHA/receiver call resolution, AST complexity metrics, Maslov–Sneppen & edge-dropout graph views, `BM25F`/`PPR`/`e5-small-v2` retrieval, 41-feature schema `1.0.2`, nested repo-grouped CV rankers, and `O17` evidence bundles).
2. **Measured 42-Repository Comparative Study (RQ-A1–RQ-A3):** Complete capability-normalised comparisons against `ripgrep`, `Universal Ctags`, `tree-sitter` tags, Python `ast` oracle, `lizard`, `radon`, `PyCG`, and `aider_style`, supplemented by `EXPLORATORY/POST-HOC` fine-grained analyses strictly on the 16 `eval_role=dev` repositories.
3. **Pre-Registered Retrieval Protocol & Plumbing Checks (RQ-B, `H3`/`E8`):** Full specification of `docs/ANALYSIS_PLAN.md`, empty locked reporting templates (`T-B1`–`T-B15`), and `[SYNTHETIC]` verification runs.
4. **The Product & Learning Layer (Phases 6–7 & Four-Repository Transformation):** Full technical specification of the local Studio server, three intake pipelines, security model, deterministic Q&A router, line/function/file/module explainers, architecture & request-flow tracer, 69-rule Improve engine, 12 predict-then-reveal Leitner quiz generators, premise-checked interview & system-design preparation, multi-page offline Wiki/Docs Studio/GraphDiff, and strictly opt-in local Ollama synthesis (disabled by default and blocked under `--offline`).

## How to Read Status Labels
Every capability and empirical result carries one of six explicit epistemic labels:
- **`IMPLEMENTED+MEASURED`:** Software is implemented in `src/repolens/` and measured on the 42-repository corpus (or stated subset) in committed `results/` files.
- **`IMPLEMENTED+SYNTHETIC-ONLY`:** Software and statistical machinery are implemented and exercised on synthetic planted/null fixtures; zero empirical accuracy claim is made.
- **`IMPLEMENTED+NOT-USER-EVALUATED`:** Product, UI, or learning software is implemented and unit/integration tested, with human accuracy/precision audits (`F1`/`F2`) and learning-outcome trials (`F4` / `O21`) not yet executed.
- **`DESIGNED`:** Experimental or study protocol (`docs/pilot_study/PROTOCOL.md`, `docs/usability_pilot/`) is specified with analysis scripts, without collected participant data.
- **`PENDING-HUMAN-LABELS`:** Blocked on human-authored queries, blind relevance judgments (`bench/labels/final.jsonl`), corpus call-precision audits, or `E8` bundle audits.
- **`EXPLORATORY` (`EXPLORATORY/POST-HOC`):** Derived or measured post-hoc strictly on `eval_role=dev` repositories (`D-7-01`) or descriptive capability rubrics (`D-7-02`), outside the confirmatory Holm family.

## Rule for Pending Items
Every `**[PENDING: ...]**` marker and `[TODO-VERIFY]` bibliography flag **must remain visibly marked** in all drafts until the corresponding human annotation, single-shot `--stage final` execution, or bibliographic verification completes. Never backfill `**[PENDING]**` cells with synthetic numbers, dev-only approximations, or memory estimates.

## Section-to-IEEE-Paper Mapping

**TABLE 1.** Mapping Between Master Technical Document Sections and Target IEEE Manuscript Sections (`paper/sections/*.tex`).

| Master Section | Target IEEE Section | Primary Content & Key Tables / Figures to Copy |
|---|---|---|
| Part 0 (§0.1–§0.8) | Author Checklist / Supplement | Snapshot provenance, change log since v2, 11+8 discrepancy re-checks, code verification status (`TABLES 2–8`) |
| Part 1 (§1.1–§1.5) | Abstract, §I Introduction | Title options, IEEE keywords, ~250-word Abstract, Motivation, C1–C6, Not-Claimed list, RQ-A1–A3 & RQ-B, `TABLE 9` |
| Part 2 (§2.1–§2.13) | §II Related Work | 11 tool/research families, §2.12 comprehension/education aids, `TABLE 10` capability matrix, Gaps G1–G4, Novelty |
| Part 3 (§3.1–§3.9) | §III Architecture & Graph IR | Formal Graph IR Eq. (5), IDs Eqs. (6)–(11), Algorithms 1–2, `TABLES 11–12` |
| Part 3 (§3.10–§3.16) | §IV Retrieval, Ranking & Benchmark | Eqs. (16)–(34), Algorithms 3–5, 41 features (`TABLES 13–17`), O17 evidence, cards, 22/8/12 splits |
| Part 3 (§3.17a–k) | §IV-B / §VII Product & Learning Layer | Eqs. (35)–(44), Algorithms 6–7, intake/zip safety, security threat model (`TABLE 19`), router, lessons, 69 rules (`TABLE 20`), 12 quiz gens, `learn.db`, budgets (`TABLE 21`) |
| Part 4 (§4.1–§4.5) | §V Evaluation Methodology | Eqs. (45)–(54), Algorithm 8 cluster bootstrap, 7.5% Wilcoxon calibration note, F1–F4 product protocols (`TABLE 22`), RQ-A/B designs (`TABLES 23–24`), Threats |
| Part 5 (§5.1–§5.7) | §VI Comparative Study (Centrepiece) | Eq. (55) CCI, Fig. 1–Fig. 9, `TABLES 25–39` (including 3-column synthesis & Learning Aid capability comparison) |
| Part 6 (§6.1–§6.5) | §VII–IX RQ-B, App, Discussion, Ethics | `[SYNTHETIC]` `TABLE 40`, empty `T-B1`–`T-B15` (`TABLES 41–43`), Learning App (`TABLES 44–45`, Fig. 10–15), Limitations, Reproducibility |
| Part 7–8 (App. A–Y) | Online Supplement / Appendices | Notation (App. A, `TABLE 46`), 41+3 features (`TABLE 47`), QNames, Resolvers, Rules (App. P, `TABLE 55`), Quizzes (Q, `TABLE 56`), Intents (R, `TABLE 57`), Content (S, `TABLES 58–59`), 93 API routes (T, `TABLE 60`), Figs/Tables (U), Numbers (V, `TABLE 63`), 49 Refs (W, `TABLE 64`), Pending & Discrepancies (X–Y, `TABLES 65–67`) |

## Tables and Figures Ready to Copy As-Is
- **IEEE Main Paper Core Tables:** `TABLE 9` (Hypotheses), `TABLE 10` (Related Work Capability Matrix), `TABLE 26` (9D Capability & CCI), `TABLE 27` (Applicability / `NOT-RUN`), `TABLE 28` (42-Repo Symbol Parity), `TABLE 34` (Efficiency & Cost per Capability), `TABLE 36` (Matched-Pair Ratios & CIs), `TABLE 37` (Log–Log Scaling), `TABLE 38` (Three-Column Synthesis), `TABLE 39` (Learning Aid Capability Comparison), `TABLE 44` (Learning App Verify/Cannot-Verify).
- **IEEE Main Paper Core Figures:** `Fig. 1` (`F_C1` capability heatmap), `Fig. 2` (`F_C5` symbol Jaccard), `Fig. 5` (`F_C4` speed ratio forest), `Fig. 6` (`F_C3` scaling exponents), `Fig. 8` (`F_C6` break-even $Q^*$), `Fig. 9` (`F_C2` Pareto frontier), plus `paper/figures/{arch_pipeline,evidence_example,demo_ui_neighbourhood}.pdf`.

## Writer Priority Checklist Before Submission
1. **Verify Bibliographic Metadata (`paper/REFS_TODO.md`, Appendix W):** Complete exact authors, venues, years, pages, and DOIs for `[1]`–`[49]` marked `[TODO-VERIFY]`.
2. **Execute Human Benchmark Gates (if `RQ-B` empirical results are included):** Author 240–300 human queries in `bench/questions/*.yaml`, perform blind dual annotation ($\kappa_w \ge 0.60$), complete corpus call-precision & `E8` 150-bundle audits, sign `docs/ANALYSIS_PLAN.md`, generate `bench/FROZEN.lock`, and execute single-shot `--stage final` to populate `T-B1`–`T-B15` (`TABLES 41–43`).
3. **Execute Product Quality & Pilot Audits (if claiming empirical product accuracy or learning effect):** Run `sample_explanations` (F1), `sample_findings` (F2), review the 316 `draft-needs-review` content items, and run the counterbalanced pilot study (`docs/pilot_study/PROTOCOL.md`, `docs/usability_pilot/PROTOCOL.md`).
4. **Resolve Non-Code & Type/Latency Hygiene:** Provision `[eval,rank,dense]` optional extras and `playwright` on a TeX/Linux host, fix the 150 strict `mypy` type issues in `src/repolens/learn/` (`166` total across `src/`), inspect the 100-KLOC `/ask` p95 latency (`501.80 ms` vs `300.0 ms` budget on Windows), decide final open-source licences (`OWNERS TO DECIDE`, `nlohmann-json`, `date-fns`), and insert archival Zenodo/repo DOIs.
5. **Page-Budget Cut Order (Targeting 10–12 IEEE Pages):** (1) Move Appendices A–Y to online supplement; (2) Compress §3.1–§3.16 to core Eqs. (5), (12)–(14), (20)–(23), (33) + feature group totals `8/12/14/7`; (3) Condense §3.17 to a 1.5-page architectural summary + security/status tables; (4) Keep §5 comparative tables/Pareto/break-even intact; (5) Trim exploratory `dev`-only breakdowns (`TABLES 29, 30, 31, 33`) to prose highlights if needed.

---

## Table of Contents

- [Front Matter: HOW TO USE THIS FILE (For the Paper Writers)](#front-matter-how-to-use-this-file-for-the-paper-writers)
- [0. Project State Snapshot](#0-project-state-snapshot)
- [1. Framing, Abstract, Contributions, and Research Questions](#1-framing-abstract-contributions-and-research-questions)
- [2. Background and Related Work](#2-background-and-related-work)
- [3. Methods (Part I): Core Pipeline, Graph IR, Resolution, Metrics, Perturbation, Caching](#3-methods-part-i-core-pipeline-graph-ir-resolution-metrics-perturbation-caching)
- [3. Methods (Part II): Retrieval, Candidate Pool, 41 Features, LTR, Evidence, Cards, Benchmark Protocol](#3-methods-part-ii-retrieval-candidate-pool-41-features-ltr-evidence-cards-benchmark-protocol)
- [3.17 The Product and Learning Application Layer](#317-the-product-and-learning-application-layer)
- [4. Evaluation Methodology and Threats to Validity](#4-evaluation-methodology-and-threats-to-validity)
- [5. Comparative Study Against Existing Offline Code-Understanding Methods](#5-comparative-study-against-existing-offline-code-understanding-methods)
- [6. RQ-B Status, Evidence Validity, Retrieval Efficiency, Learning Application, and Discussion](#6-rq-b-status-evidence-validity-retrieval-efficiency-learning-application-and-discussion)
- [7. Technical Appendices (Appendices A–Z)](#7-technical-appendices-appendices-az)
- [9. Automated Self-Audit Report](#9-automated-self-audit-report)

---

# 0. Project State Snapshot

## 0.1 Version, Commit, Date, and Execution Environment
- **Project Name & Version:** `repolens` `0.1.0` (`pyproject.toml:7`), branch `feat/repolens-transformation`, clean working tree at audit start (`git status`).
- **HEAD Commit:** `9fb4c41e29d6def485e350c7b6cc5fb8e470c4e1` (`9fb4c41`), authored `2026-12-10 23:52:10 +0530` (*"Transform RepoLens with public website, unified Studio UI, repository intelligence, and native product terminology"*).
- **Host Environment (Verified):** Windows 11 (`Windows-11-10.0.26300-SP0 AMD64`), CPU `12th Gen Intel(R) Core(TM) i7-1255U` (`12` logical cores), Python `3.13.3` (`.venv`), SQLite `3.49.1`, `tree-sitter 0.25.2` (Python `0.25.0`, JS `0.25.0`, TS `0.23.2`, Java `0.23.5`, Go `0.25.0`, C `0.24.2`, C++ `0.23.4`), `ruff 0.17.6`, `mypy 2.4.1`, `pytest 9.2.0`, `fastapi 0.166.0`, `uvicorn 0.56.0`, `httpx 0.29.0`. Optional `[eval]`, `[rank]`, `[dense]`, and `playwright` extras are **not** installed in the active `.venv` at snapshot time (`repolens doctor` passes `"ok"` for all 7 core adapters).

## 0.2 Repository Layout Summary (`src/repolens/`)
Across all 21 source package groups (excluding `__pycache__` and the 5-file `demo_repo` fixture), `src/repolens/` comprises **299 files totaling 69,488 lines**, including **161 Python modules totaling 41,246 Python lines** plus declarative YAML/JSON/SCM/static web assets (`[calc: calc_product_inventory.py -> out/product_inventory.json]`).

**TABLE 2.** Repository Source Layout, File Counts, and Line Counts (`[calc: calc_product_inventory.py -> out/product_inventory.json]`).

| Package (`src/repolens/`) | Total Files | `.py` Files | Total Lines | `.py` Lines | Architectural Role |
|---|---|---|---|---|---|
| `(root)` (`__init__`, `cli`, `config`, `pipeline`) | 4 | 4 | 1,155 | 1,155 | CLI entry, `IndexConfig`, 5-stage pipeline orchestrator |
| `ingest/` | 7 | 7 | 895 | 895 | Sorted discovery, `.gitignore` rules, binary/encoding check, language detection, `SourceReader` |
| `adapters/` | 18 | 9 | 2,748 | 2,617 | Tree-sitter 7-language CST extractors, `.scm` queries, Python `ast` enrichment, C/C++ macro retry |
| `graph/` | 6 | 6 | 1,486 | 1,486 | `GraphIR` model, enums, length-prefixed SHA-256 IDs, `graph_hash`, Phase-1 import builder |
| `resolve/` | 9 | 9 | 4,491 | 4,491 | `ProviderRegistry`, `native`, `naive_name`, `pycg` wrapper, C3 MRO, CHA, configs, `TESTS`/`IMPLEMENTS`/`REFERENCES` |
| `metrics/` | 7 | 6 | 973 | 761 | `decision_points.yaml`, AST McCabe complexity, LOC classifier, RSS/timing `RunReport` |
| `store/` | 8 | 8 | 2,178 | 2,178 | SQLite WAL Schema v1–v3, migrations, `ParseCache`, edge degradation & Maslov–Sneppen views |
| `retrieve/` | 11 | 10 | 2,589 | 2,511 | Code tokenizer + Porter stemmer, `B0`–`B5` retrieval, `FunctionGraphAdj` PPR, `A5` pool builder |
| `features/` | 6 | 6 | 1,312 | 1,312 | Frozen 41-feature schema (`1.0.2`), isolated `lexical.py` (`O16`) & `graph_features.py` (`O23`) |
| `rank/` | 6 | 6 | 1,794 | 1,794 | `lr`, `lgbm_gbdt`, `lgbm_ranker`, JSON `TrainedRanker`, 5x4 nested repo-grouped CV, `O15` |
| `qa/` | 5 | 5 | 1,773 | 1,773 | Stratified splits (`22/8/12`), blind HTML/JSONL pooling, $\kappa_w$, `TEST` guard, weak-pair miner |
| `exp/` | 8 | 8 | 3,849 | 3,849 | Experiment runner (`E1`–`E9`, `X1`–`X8`), two-stage cluster bootstrap, Holm, MDE, `--final` precondition gate |
| `eval/` | 24 | 24 | 5,773 | 5,773 | RQ-A runners, external tool wrappers (`ripgrep`, `ctags`, `lizard`, `radon`, `pycg`, `aider_style`), retrieval eval |
| `evidence/` | 8 | 6 | 1,402 | 1,139 | `O17` bundle builder, lexicographic path finder, JSON Schema `1.0.0`, `en.yaml` templates |
| `audit/` | 5 | 5 | 835 | 835 | `E8` (`O18`) stratified bundle sampler, blind HTML audit pack, Wilson CI & $\kappa$ scorer |
| `comprehend/` | 6 | 6 | 2,440 | 2,440 | 5-level comprehension cards, Tarjan SCC, multi-page offline Wiki/TechDocs, Docs Studio |
| `ask/` | 6 | 5 | 2,531 | 2,467 | Deterministic intent router (`rules.yaml`), Q&A assembler, Hybrid RRF search, opt-in Ollama client |
| `learn/` | 109 | 22 | 13,024 | 6,848 | Line/function/file/module/arch explainers, 69 rules, 12 quiz generators, interview/design, `learn.db`, F1–F5 audits |
| `ui/` | 19 | 7 | 16,687 | 5,194 | FastAPI Studio server (93 routes), 3 intake pipelines, job manager, security guards, zero-`innerHTML` JS/CSS/HTML |
| `paper/` & `release/` | 7 | 7 | 1,258 | 1,258 | LaTeX number/figure generator, claim checker, `O22`-compliant release zip builder |
| **Total (`src/repolens/`, excl. `demo_repo`)** | **299** | **161** | **69,488** | **41,246** | **41 test files (`31` unit, `10` integration) under `tests/`** |

## 0.3 Reproducibility and Code Verification Status
Per Rule 0.8, static linters, strict type checking, and test suites were executed directly against the current repository state without modifying any source files.

**TABLE 3.** Measured Verification Status of Codebase, Linters, Type Checker, and CLI Gates (`2026-12-10`).

| Check | Exact Command Executed | Outcome | Verified Details & Caveats |
|---|---|---|---|
| **Ruff Linter** | `.venv\Scripts\ruff.exe check src tests corpus` | **PASS** (`0` errors) | Exit code `0`; `All checks passed!`. |
| **Mypy Strict** | `.venv\Scripts\mypy.exe --strict src` | **FAIL** (`166` errors in `15` / `166` files) | `14` missing-stub errors (`numpy`, `matplotlib`, `sentence_transformers`) across `7` optional-extra files + `2` in `paper/scripts/capture_ui_artifacts.py`; **`150` genuine strict-type errors** across `6` Phase-7 `learn/` files (`learn/rules/engine.py`: `115`, `learn/quiz/engine.py`: `20`, `learn/architecture.py`: `12`, `learn/explain_function.py`: `1`, `learn/design/engine.py`: `1`, `learn/cli.py`: `1`), mostly unguarded `int \| None` / `str \| None` on `NodeRecord` attributes and variable redefinition. |
| **Fast Pytest** | `.venv\Scripts\python.exe -m pytest -m "not slow" --ignore=tests/unit/test_exp_stats.py --ignore=tests/unit/test_rank.py --ignore=tests/integration/test_phase4_synthetic_e2e.py -q --tb=short` | **195 passed, 1 skipped, 2 failed** (`68 s`) | `test_ui_browser_e2e.py` skipped (`playwright` absent); `test_paper.py` (`2` tests) failed (`matplotlib` absent); `3` `numpy`-dependent files excluded from collection. |
| **Full Pytest (unignored)** | `.venv\Scripts\python.exe -m pytest -q --tb=short` | **3 collection errors** (Exit `2`) | Collection aborted on `tests/unit/test_exp_stats.py`, `tests/unit/test_rank.py`, and `tests/integration/test_phase4_synthetic_e2e.py` due to `ModuleNotFoundError: No module named 'numpy'`. |
| **Full Pytest (incl. `@pytest.mark.slow`, excl. 3 `numpy` files)** | `.venv\Scripts\python.exe -m pytest --ignore=tests/unit/test_exp_stats.py --ignore=tests/unit/test_rank.py --ignore=tests/integration/test_phase4_synthetic_e2e.py -q --tb=short` | **197 passed, 2 skipped, 3 failed** (`202` run, `194 s`) | Same `2` `test_paper.py` failures (`matplotlib` absent) + `2` Playwright skips + **`1` real performance budget failure**: `tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project` measured **`synthetic_100kloc_ask_p95_ms = 501.80 ms` > `300.0 ms`** budget on this Windows laptop. |
| **CLI Integrity Gates** | `repolens doctor`; `repolens eval guard`; `repolens qa verify-splits`; `repolens qa status`; `repolens exp check-preconditions` | **PASS** (gates intact) | `doctor`: OK (7/7 adapters); `eval guard`: 0 held-out/test leaks; `verify-splits`: `sha256_valid=true`, `unexcepted_low_parse_test_repos=[]`; `qa status`: `30` repos, `0` questions, `0` judged; `check-preconditions`: `ready_for_final=false` (`FROZEN.lock` absent, `final.jsonl` absent, `ANALYSIS_PLAN.md` `SIGNED: PENDING`). |

## 0.4 Frozen-State Hashes & Integrity Check (Start vs. End vs. v2)
Every critical governance artifact was hashed at the start and end of authoring this document.

**TABLE 4.** Frozen Governance Artifact Sizes and SHA-256 Digests Compared Against `PAPER_SOURCE.md` v2 and `results/phase6/frozen_baseline.json`.

| Artifact / Identifier | Recorded in `PAPER_SOURCE.md` v2 | Measured at Start (`2026-12-10`) | Measured at End | Changed Since v2? |
|---|---|---|---|---|
| `FEATURE_VERSION` / `feature_schema_hash()` | `1.0.2` / `81860d5e8db45b9e` | `1.0.2` / `81860d5e8db45b9e` | `1.0.2` / `81860d5e8db45b9e` | **No** (unchanged) |
| `PoolConfig().config_hash()` | `3e3679f70bbe043d` | `3e3679f70bbe043d` | `3e3679f70bbe043d` | **No** (unchanged) |
| `bench/test_access.log` | `164` B (`5E20F662...`) | `164` B (`5E20F66225024E6603DD78C0EA56ACFDF384A3DC10AC04008793720D4B72A466`) | `164` B (`5E20F662...`) | **No** (unchanged) |
| `bench/splits.json` | `3,419` B (`98A7700B...`) | `3,419` B (`98A7700B7132C4EC8D24932545A97F637027F7328889BA94FFDBD4EC0DBF96F1`) | `3,419` B (`98A7700B...`) | **No** (unchanged) |
| `bench/FROZEN.lock` | `NOT PRESENT` | `NOT PRESENT` | `NOT PRESENT` | **No** (`PENDING`) |
| `docs/ANALYSIS_PLAN.md` | `16,827` B (`A15414E4...`, `SIGNED: PENDING`) | `16,827` B (`A15414E4648695D512024E03E624FD48471A598EB2B647F641F19972E56A0DD9`, `SIGNED: PENDING`) | `16,827` B (`A15414E4...`) | **No** (unchanged) |
| `bench/questions/*.yaml` & `bench/labels/` | `0` questions, `0` label files | `0` questions, `0` label files | `0` questions, `0` label files | **No** (`PENDING`) |

## 0.5 Change Log Since `PAPER_SOURCE.md` v2 (`116d92b` $\to$ `9fb4c41`)
Inspection of git history (`git log -- docs/PAPER_SOURCE.md`) shows that commit `9fb4c41` (`2026-12-10 23:52:10 +0530`) simultaneously committed the v2 `docs/PAPER_SOURCE.md` files (authored against the Phase 5 `116d92b` baseline) alongside the entire Phase 6, Phase 7, and Four-Repository Transformation codebase (`153`+ files added/modified relative to `116d92b`, `0` subsequent commits after `9fb4c41`). Crucially, **nothing changed in `bench/`, `corpus/`, `results/phase2..4/`, `features/`, `rank/`, `exp/`, `resolve/`, `adapters/`, or `graph/`**—so all frozen scientific parameters (`1.0.2` / `81860d5e8db45b9e`), split locks, hypotheses, and comparative measurements remain completely intact, while two small core patches (`bm25.py` Windows long-path fix and `cards.py` `./` stripping) and the entire Phase 6/7 product layer were added.

**TABLE 5.** Comprehensive Change Log Relative to the Phase 5 (`116d92b`) / `PAPER_SOURCE.md` v2 Baseline.

| Area | What Changed (`116d92b..9fb4c41`) | Evidence (Commit / File) | Affected Master Sections |
|---|---|---|---|
| **Retrieval Cache Long-Path Fix** | Added `_win_long_path()` (`\\?\` prefix for paths $\ge 240$ chars on Windows) in `RetrievalIndex.save_cache` and `load_or_build` without changing `(graph_hash, tokenizer_hash)` keys (`D-6-04`). | `9fb4c41`: `src/repolens/retrieve/bm25.py:32-40, 164-184` | §3.10, §0.5 |
| **Card Path Normalization Fix** | Replaced `.lstrip("./")` with iterative `while norm.startswith("./"): norm = norm[2:]` in `_resolve_file` so relative path prefix stripping matches `security.py` (`D-6-05`). | `9fb4c41`: `src/repolens/comprehend/cards.py:86-90` | §3.15, §3.17b |
| **Phase 6 Intake, Jobs & Security** | Added batched multipart upload, hostile-zip extractor (`extract_zip_safely`), local pre-scan + native picker, optional click-triggered GitHub shallow clone / zipball fallback (`--offline` disables), job state machine, `SecretRedactor`, `GitHubTokenStore`, pure-ASGI Host/Origin/CSRF/CSP/rate-limit middleware (`D-6-01`–`D-6-05`). | `9fb4c41`: `src/repolens/ui/{intake.py,jobs.py,security.py,storage.py,server.py,cli.py}` | §1.4, §3.17a–b, §6.4–6.5, App. T |
| **Phase 6 Deterministic Q&A Router** | Added 8-intent regex router (`rules.yaml` v1.0.0, hash `aa1e332162c4dbc9`) with `_looks_like_concept_target` guard (`D-6-06`), symbol disambiguation, `PLAIN_LABELS`, Hybrid RRF search (`hybrid_rag.py`), and strictly opt-in localhost Ollama synthesis (`ollama_client.py`, `"llm": false` by default, blocked under `--offline`). | `9fb4c41`: `src/repolens/ask/{router.py,rules.yaml,answer.py,hybrid_rag.py,ollama_client.py}` | §3.17c, §6.4–6.5, App. R |
| **Phase 7 Learning Workspace (`Understand`)** | Added tree-sitter line/range explainer (`explain_line.py`, 7 YAML packs, 444 node templates), 11-section function/class lessons (`explain_function.py`), 15 file roles (`explain_file.py`), tech profile, layer inference, 7-framework flow tracer, SVG/Mermaid diagrams, guided path, artifacts (`artifacts.py`), impact/blast-radius/staleness (`impact.py`, `diff_stale.py`), and offline Wiki/TechDocs/Docs Studio (`wiki.py`, `docs_studio.py`). | `9fb4c41`: `src/repolens/learn/{explain_line,explain_function,explain_file,architecture,mermaid,artifacts,impact,diff_stale}.py`, `src/repolens/comprehend/{wiki,docs_studio}.py` | §3.17d–f, §6.4, App. S |
| **Phase 7 `Improve` & `Prepare` Engines** | Added 69 declarative review rules across 27 detector kinds (`rules/engine.py`, SARIF/MD/JSON, Vibe checklist), 12 predict-then-reveal quiz generators with Leitner boxes 1–5 (`quiz/engine.py`), 2/5-min walkthroughs + 160 premise-checked interview questions (`interview/engine.py`), non-grading explain-it-back (`explain_back.py`), 9 building blocks + Scale-it drills + 10 classic design prompts + 70 concept notes (`design/engine.py`), `learn.db` Schema v2 (`store.py`), and F1–F5 audit/pilot kit (`audit.py`, `docs/pilot_study/`). | `9fb4c41`: `src/repolens/learn/{rules,quiz,interview,design,store,content,audit,explain_back,cli}.py`, `learn/data/*`, `docs/pilot_study/*` | §3.17g–j, §4.3, §6.4, App. P–S |
| **Unified Studio UI & Website** | Unified public landing website (`/`), Studio workspace (`/app`, 6 left-rail workspaces, `4`-column layout), Documentation Hub (`/docs`), shared `tokens.css` & `theme.js`, zero `innerHTML` across all static JS, 93 HTTP routes, 6 screenshots (`docs/img/*.png`). | `9fb4c41`: `src/repolens/ui/static/*`, `docs/{DESIGN_SYSTEM,ROUTING_AND_NAVIGATION_MAP,PRODUCT_ACCEPTANCE_REPORT}.md`, `docs/img/*.png` | §3.17b, §3.17k, §6.4, App. T–U |
| **Claim Precision & Paper Updates** | Documented optional GitHub import (`--offline` disables) and 100-KLOC synthetic UI tests in `paper/sections/08_results_evidence_ui.tex` and `results/phase{6,7}/CLAIMS_CHANGES.md`; zero changes to `numbers.tex` or frozen research data. | `9fb4c41`: `results/phase6/{CLAIMS_CHANGES.md,frozen_baseline.json}`, `results/phase7/CLAIMS_CHANGES.md`, `paper/sections/08_results_evidence_ui.tex` | §0.4, §1.4, §6.5 |

## 0.6 Discrepancy Re-Check (`HANDOFF.md §3` Items 1–11 + Newly Discovered Items)
Per Rule 0.2(g), every one of the 11 discrepancies recorded in `docs/paper_source/HANDOFF.md §3` was re-verified against the current `src/repolens/` code. All 11 remain intact in the frozen Phase 1–5 core (because `116d92b..9fb4c41` left those modules untouched), and **7 additional code-level discrepancies** were uncovered in the newly added Phase 6/7 modules (full audit ledger in Appendix Y).

**TABLE 6.** Re-Check of All 11 Discrepancies from `HANDOFF.md §3` (Plus Summary of New Phase 6/7 Findings).

| # | Area | `HANDOFF.md §3` Claim | Status Now (`2026-12-10`) | Verified Code Evidence (`file:line`) |
|---|---|---|---|---|
| 1 | `D2` dense pool column | `ANALYSIS_PLAN.md:46` defines z-score/min-max; code computes `1.0 / (rk + 1)`. | **Still exists** | `src/repolens/retrieve/dense.py:231-233`, `rank/dataset.py:356-359`, `rank/cv.py:594-597` |
| 2 | `B0`–`B4a` naming | `ANALYSIS_PLAN.md:49` differs on `B0`, `B2`, `B3`, `B4a` labels vs `systems.py`. | **Still exists** | `src/repolens/retrieve/systems.py` (`B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, `B4a=aider_file_ppr`) |
| 3 | `A5` candidate pool | `ANALYSIS_PLAN.md:77` says `BM25F top-100 + B2 top-50 + 1-hop`; code fuses `B2(100)+B0(100)+B5(50)` + 2-hop (`cap 300`). | **Still exists** | `src/repolens/retrieve/pool.py:14-128` |
| 4 | `B4` `k_seed` & `B3` decay | `05_retrieval_and_features.tex:7` says `k_seed=10` & hop decay; code sets `k_seed=20`, unweighted 1-hop average ($\lambda=0.25$). | **Still exists** | `src/repolens/retrieve/systems.py:149-164, 316-350` |
| 5 | `G4`/`G5`, `G7`, `G9`, `C1`, `R7` | `FEATURES.md` differs on edge inclusions (`G4/G5`), `+1.0` (`G7`), no `call_count` fallback (`G9`), binary `C1`, candidate tests (`R7`). | **Still exists** | `features/graph_features.py:98-124, 198-207`, `features/extractor.py:214-218, 291` |
| 6 | Fallback unsupervised scorer | `exp/runner.py:103-109` references old `v1.0.1` column names if explicit baseline runs omitted. | **Still exists** | `src/repolens/exp/runner.py:103-109` |
| 7 | Stale `OVERRIDES` / `1.0.0` prose | `EXPERIMENTS.md:13,41` & `OUTLINE_SLIDES.md:10` mention `OVERRIDES` & `1.0.0`. | **Still exists** | `graph/enums.py:28-37` (no `OVERRIDES`), `features/schema.py:9` (`1.0.2`) |
| 8 | `test_access.log` size | `LIMITATIONS_AND_FUTURE_WORK.md:12` & `README.md` claim `0 B`; actual size is `164 B`. | **Still exists** | `bench/test_access.log` (`164 B`, `SHA-256 = 5E20F662...`) |
| 9 | `T7` vs `eval_efficiency` & `T7b` | `T7` `2262.0 ms` (warm) vs `eval_efficiency_final.json` `2291.2 ms`; `T7b` `"2 Python dev"` vs `{pytest-dev, httpx}`. | **Still exists** | `results/phase2/tables/T7*.csv`, `results/phase2/raw/eval_efficiency_final.json` |
| 10 | Go `IMPLEMENTS`, C++ `partial`, `TESTS_BY_NAME` | `LANGUAGE_SUPPORT.md:78` mentions TS structural; `CppAdapter.capabilities()` says `"partial"`; `enums.py:132` maps `TESTS_BY_NAME` to `MEDIUM` vs `LOW` at runtime. | **Still exists** | `resolve/native_provider.py:1157-1257, 1585`, `adapters/c_cpp_adapter.py:493`, `graph/enums.py:132` |
| 11 | Cache JSON, ID framing, degrade view, path sort, templates | `ARCHITECTURE.md` says pickle/`\x00`, `SCHEMA.md` says `v_edges_degraded`, `VIVA_QA.md` says `MEDIUM > LOW` & `"Ambiguous reference"`. | **Still exists** | `store/parse_cache.py`, `graph/ids.py:16-23`, `store/degrade.py:24,56`, `evidence/paths.py:83-88`, `evidence/templates/en.yaml:18-20`, `evidence/builder.py:62-63` |
| **New** | **Phase 6/7 Code Discrepancies (Items 12–19)** | `DEP-002` `upward_layer_dep` key mismatch (`from_file` vs `src_file`), secret entropy unimplemented (regex only), `explain_back.py` `callees` vs `callees_by_status`, `quiz` distractor label drift, `audit.py` `why_explain_in_interview` key drift, `ask` vs `evidence` badge labels + `'Observed in source'` / `'undefined. undefined'` UI captures, `100 KLOC` `/ask` `501.80 ms > 300 ms`, `mypy` `150` errors in `learn/`. | **New (Audited)** | See Appendix Y (`TABLE 67`) for exact `file:line` citations. |

## 0.7 Curated Content Inventory (`src/repolens/learn/data/`)
All curated educational and rule packs pass `verify_content_packs()` (`ok=true`, `errors_count=0`, canonical `learn_content_hash = "1eba6fe40bb741b2"`), and **100% of items (`316/316`)** currently carry `status: draft-needs-review` with `reviewed_by: []` (`[calc: calc_product_inventory.py -> out/product_inventory.json]`).

**TABLE 7.** Curated Learning & Rule Content Inventory (`content_hash = 1eba6fe40bb741b2`).

| Pack / Artifact | File Location (`src/repolens/learn/data/`) | Item Count | Draft Status (`draft-needs-review`) | Key Breakdown |
|---|---|---|---|---|
| **Line Explanation Templates** | `templates/{python,javascript,typescript,java,go,c,cpp}.yaml` | `7` packs (`444` AST node templates) | `7 / 7` (`100%`) | `cpp`: 80, `typescript`: 77, `python`: 64, `javascript`: 61, `java`: 57, `c`: 56, `go`: 49 |
| **Improve Review Rules** | `rules/{dependency_errors,maintainability_lang,security_reliability,structure_duplication}.yaml` | `69` rules (`27` detector kinds) | `69 / 69` (`100%`) | Sev: `5` critical, `15` major, `25` minor, `24` info; Conf: `26` high, `32` med, `11` low |
| **Concept Notes** | `concepts/01_*.md` – `70_*.md` | `70` Markdown notes | `70 / 70` (`100%`) | Top tags: `system-design` (24), `security` (11), `database` (10), `architecture` (9) |
| **Interview Question Bank** | `interview/questions.yaml` | `160` questions | `160 / 160` (`100%`) | `8` categories $\times$ `20` each; Diff: `54` easy, `53` med, `53` hard; `8` premise groups |
| **System-Design Prompts** | `design_prompts.yaml` | `10` classic prompts | `10 / 10` (`100%`) | Mapped dynamically to 9 detected architectural building blocks |
| **Auxiliary Packs** | `side_effects.yaml`, `packages.yaml`, `verbs.yaml`, `glossary.yaml` | `4` auxiliary YAML packs | `draft-needs-review` | Curated side-effect categories, libraries, verb hints, glossary terms |
| **Total Governance-Tracked Items** | `verify_content_packs()` | **`316` items** | **`316 / 316` (`draft-needs-review`)** | **`0` human-reviewed items**; rendered with visible `draft` badge in UI/CLI |

## 0.8 System Capability Status Summary (Phases 1–7 & Transformation)

**TABLE 8.** End-to-End Capability Status Register Across Phases 1–7 (`2026-12-10`).

| Phase | Capability | Code Location | Status Label | Notes / Pending Gate |
|---|---|---|---|---|
| **1–2** | Polyglot Ingestion, Tree-sitter CST, Python `ast`, C/C++ Macro Retry, `SourceReader` | `ingest/`, `adapters/` | `IMPLEMENTED+MEASURED` | `42` repos (`100%` `coverage_code`); C/C++ clean parse `0.783`/`0.505` |
| **1–2** | SQLite WAL `GraphIR`, Length-Prefixed IDs, `graph_hash`, Tier-2 Resolution, Metrics | `graph/`, `resolve/`, `metrics/`, `store/` | `IMPLEMENTED+MEASURED` | `100%` Py `ast` recall; `0.929` Py micro $F_1$; C++ `83.8%` `experimental`; corpus gold calls `PENDING-HUMAN-LABELS` |
| **3** | Code Tokenizer, `B0`–`B5` Retrieval, `A5` Pool, 41-Feature Store (`1.0.2`), Edge Views | `retrieve/`, `features/`, `store/views.py` | `IMPLEMENTED+MEASURED` (latency) / `SYNTHETIC` | Query latency measured (`990` q); Maslov–Sneppen fix verified (`D-5-07`) |
| **4** | Nested 5x4 Repo-Grouped CV (`lr`, `lgbm_gbdt`, `lgbm_ranker`), Cluster Bootstrap, Holm, MDE | `rank/`, `exp/`, `qa/` | `IMPLEMENTED+SYNTHETIC-ONLY` | `ready_for_final=false`; `240–300` human queries & `final.jsonl` `PENDING-HUMAN-LABELS` |
| **5** | `O17` Evidence Bundles, 5-Level Comprehension Cards, Tarjan SCC, `E8` Audit Kit | `evidence/`, `comprehend/`, `audit/` | `IMPLEMENTED` / `PENDING-HUMAN-LABELS` (`E8`) | `85` golden checks pass; `150`-bundle `E8` audit awaits `B7` OOF outputs |
| **6** | Studio Web Server, 3 Intake Paths, Security Guards, 8-Intent Router + Hybrid RRF | `ui/`, `ask/` | `IMPLEMENTED+NOT-USER-EVALUATED` | CSP/XSS/traversal tests pass; `100 KLOC` `/ask` p95 `501.8 ms > 300 ms` budget on laptop |
| **7** | Line/Function/File/Module/Arch Explainers, 69 Rules, 12 Quiz Generators, Interview/Design, `learn.db` | `learn/` | `IMPLEMENTED+NOT-USER-EVALUATED` | `<5%` template fallback on 7 dev repos (`D-7-04`); `316` `draft` items; F1/F2/F4 `PENDING` |
| **Trans.** | Multi-Page Offline Wiki/TechDocs, Docs Studio, GraphDiff/Staleness, Blast Radius, Opt-In Ollama | `comprehend/{wiki,docs_studio}.py`, `learn/{impact,diff_stale}.py`, `ask/ollama_client.py` | `IMPLEMENTED+NOT-USER-EVALUATED` | Ollama strictly opt-in (`"llm": false` default, blocked under `--offline`); no live Ollama run |


---

# 1. Framing, Abstract, Contributions, and Research Questions

## 1.1 Title Options and IEEE Keywords

- **Title Option A (Comparative Systems & Verifiable Comprehension):**
  *RepoLens: Deterministic Offline Polyglot Code-Graph Construction, Capability-Normalised Comparison, and Evidence-Grounded Code Comprehension*
- **Title Option B (Empirical Software Engineering Focus):**
  *What Static Code Graphs Buy Offline: An Empirical Comparison of RepoLens Against Lexical, Tag, Metrics, and Call-Graph Tools Across 42 Repositories*
- **Title Option C (Retrieval, Provenance, and Learning-Application Focus):**
  *Typed Code Knowledge Graphs Without Execution or Language Models: Architecture, Comparative Efficiency, Pre-Registered Retrieval Evaluation, and Deterministic Comprehension Tooling*

**IEEE Keywords:**
Static program analysis, code comprehension, knowledge graphs, tree-sitter parsing, polyglot dependency resolution, cyclomatic complexity, information retrieval, learning to rank, software engineering education, reproducibility, empirical software engineering.

---

## 1.2 Abstract

Developers, security auditors, and students routinely need to understand unfamiliar or machine-generated codebases under constraints where cloud large language models (LLMs), network access, or full build environments are unavailable or disallowed. Existing offline tools split across narrow capabilities: lexical scanners (`ripgrep`) and syntactic taggers (`Universal Ctags`, `tree-sitter` tags) locate symbols rapidly without resolving cross-file edges or computing complexity; metrics tools (`lizard`, `radon`) omit persistent dependency graphs; and inter-procedural call-graph generators (`PyCG`) target single languages with high runtime cost and frequent failures on modern packages.

We present **RepoLens**, an offline, non-executing, deterministic static analysis, retrieval, and comprehension platform that compiles polyglot repositories (Python, JavaScript, TypeScript, Java, Go, C, and C++, plus Tier-0 inventory for arbitrary text files) into a content-addressed SQLite knowledge graph (`graph_hash` invariant across operating systems, worker counts, and incremental cache histories). Across 42 pinned open-source repositories totaling 3,274,156 LOC (2,596,622 code LOC) `[src: results/phase2/raw/eval_efficiency_final.json]`, RepoLens indexes codebases in a median wall time of 2,291.2 ms (IQR 13,113.3 ms; 7.60 KLOC/s; 83.4 MB median peak RSS; 402.6 KB/KLOC disk) `[calc: efficiency_and_scaling.json]`. It achieves 100.0% recall against the Python standard-library `ast` definition oracle (18,181/18,181), Jaccard 0.865 against `tree-sitter` tags and 0.633 against `Universal Ctags`, and 90.9% exact cyclomatic complexity agreement ($\rho_S = 0.880$) with `lizard` across 75,917 matched functions `[calc: symbols_and_complexity.json]`. Although 19.4$\times$ slower to index than `Universal Ctags` and 54.4$\times$ slower than `ripgrep`, RepoLens breaks even against repeated `ripgrep` scans at 14.1 queries (`BM25F` 0.216 ms median latency) while delivering status-labeled typed edges, `O17` evidence bundles, and a deterministic local learning/review workspace (69 static rules, 12 predict-then-reveal quiz generators, AST line/function explainers). Pre-registered learned retrieval (`RQ-B`, 41 features `v1.0.2`, 22 `TRAINVAL` / 8 `TEST` repos), held-out corpus call precision, `E8` bundle audits, and human usability trials remain **[PENDING: human annotations and evaluation]**.

---

## 1.3 Motivation and Problem Context

Engineers, code reviewers, and computer science students—particularly undergraduates and early-career engineers preparing for technical placements or onboarding onto unfamiliar repositories and AI-synthesized code—face four recurring questions when inspecting a codebase they did not author:
1. *Where are functions, classes, and module boundaries defined, and how do files depend on one another?*
2. *Which callers, callees, class hierarchies, imports, and tests connect to a target symbol?*
3. *How complex, tightly coupled, or risky are the core components—and where can static analysis not be certain?*
4. *Which exact source bytes justify a search result, architectural diagram, or code explanation?*

Two prevailing tool paradigms leave a wide practical gap:
- **Cloud or generative AI assistants** upload proprietary or student-assignment code off-machine (violating privacy, enterprise air-gapping, or academic-integrity policies), vary non-deterministically across prompts, and present plausible-sounding conjectures without distinguishing observed syntax from unverified inference.
- **Compiler-coupled static platforms and language-server indexers** attain high semantic fidelity only when a complete build toolchain, dependency registry, and compilation environment can execute—failing on unbuildable repositories, partial student projects, or untrusted code where build/test execution is unsafe.

RepoLens targets a strictly bounded, verifiable operating regime governed by four core invariants (`docs/ARCHITECTURE.md`, `D-1-01`):
1. **Offline-core execution (`HF_HUB_OFFLINE=1`):** Core indexing, resolution, retrieval, ranking, evidence generation, Q&A routing, and all Learning Workspace tools execute locally with zero outbound network sockets (`repolens doctor` and socket-blocked CLI tests pass). Any optional GitHub repository import or local localhost Ollama synthesis in the Studio UI is strictly opt-in, disabled by default (`"llm": false`), and completely blocked under `--offline` / `REPOLENS_OFFLINE=1`.
2. **Zero LLM required (and zero generative inference in core/learning engines):** All graph construction, `BM25F`/PPR/LTR retrieval, `O17` evidence templates, line/function/file narration, 69 review rules, 12 quiz generators, and walkthroughs are 100% deterministic.
3. **Zero execution of analyzed repositories:** Target code is never compiled, imported, or run.
4. **Byte-level determinism and explicit epistemic uncertainty:** Identical source bytes yield identical SHA-256 `graph_hash` snapshots across machines, line endings, worker counts, and incremental cache hits; static uncertainties carry explicit statuses (`resolved`, `ambiguous`, `unresolved`, `dynamic`), reason codes, partial-parse flags, and `PLAIN_LABELS` (`Observed in source` / `Inferred by static analysis` / `Ranked by learned model`).

---

## 1.4 Contributions and Explicit Non-Claims

### Contributions

- **(C1) Offline Deterministic Polyglot Graph Pipeline (`IMPLEMENTED+MEASURED`):** A five-stage static pipeline (`ingest`, `parse`, `graph_build`, `resolve` + `metrics`, `store_write`) across 7 Tier-1 languages plus Tier-0 text inventory, writing an immutable SQLite WAL `GraphIR` (`edges`) separated from Phase-2 provider predictions (`edge_resolutions`: `native`, `naive_name`, `pycg`), AST metrics (`function_metrics`), and Phase-3 read-only edge perturbation views (`degrade`, `shuffled`, `kinds`). Determinism holds across `--jobs` $\in \{1..8\}$ and 20-commit incremental histories (`eval_incremental.json`).
- **(C2) Measured Capability-Normalised Comparative Study (`IMPLEMENTED+MEASURED` + `EXPLORATORY` `dev`):** An empirical comparison across 42 pinned repositories (plus deeper edge-confusion, ranking-agreement, Bland–Altman, and Amdahl analyses on 16 `eval_role=dev` repositories) contrasting RepoLens against `ripgrep`, `Universal Ctags`, `tree-sitter` tags, Python `ast`, `lizard`, `radon`, `PyCG`, and `aider_style` on outputs, consistency, scaling exponents, break-even queries $Q^*$, and Pareto trade-offs.
- **(C3) Pre-Registered Controlled Design & Tooling for Learned Ranking (`IMPLEMENTED+SYNTHETIC-ONLY`, `PENDING-HUMAN-LABELS`):** A locked 41-feature schema (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) physically isolating lexical (`L`: 8), code-field (`C`: 12), repository-context (`R`: 7), and typed-graph (`G`: 14) families, paired with 5$\times$4 nested repo-grouped CV (`lr`, `lgbm_gbdt`, `lgbm_ranker`), two-stage cluster bootstrap, Holm control, MDE calibration, and `[SYNTHETIC]` placebo/dropout plumbing checks (`E1`–`E7`, `E9`, `X1`–`X8`).
- **(C4) Leakage-Guarded Benchmark and Annotation Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS`):** A stratified 30-repo benchmark (`22 TRAINVAL`, `8 TEST` with explicit `spdlog` exemption) plus `12 WEAK_ONLY` repos (`bench/splits.json`), blind HTML/JSONL pooling packs, quadratic weighted $\kappa_w$, and `bench/test_access.log` governance.
- **(C5) Deterministic Evidence-Bundle Model and Audit Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS` for `E8`):** Schema-validated (`v1.0.0`) `O17` bundles with two-tier lexicographic path selection (`resolved` $\to$ `possible` $\to$ `NO_RESOLVED_PATH`), templated provenance statements (`VERIFIED`, `INFERRED`, `HEURISTIC`, `LIMITATION`), and the pre-registered `150`-bundle `E8` dual-auditor protocol (`O18`).
- **(C6) Verifiable-Explanation Learning & Code-Intelligence Studio (`IMPLEMENTED+NOT-USER-EVALUATED`):** A local browser Studio and CLI built over the same `GraphIR`: three security-hardened intake paths, 8-intent Q&A router + Hybrid RRF search, AST line/range and 11-section function/class/file/module explainers, 7-framework request-flow & layer diagrams, 69-rule Improve scanner (SARIF/MD/JSON), 12 predict-then-reveal Leitner quiz generators, 160 premise-checked interview questions & 70 concept notes (`316` items tagged `draft-needs-review`), offline multi-page Wiki/TechDocs/Docs Studio, blast-radius & GraphDiff staleness tracking, and F1–F5 quality audit tooling—all implemented and **not yet user-evaluated**.

### Explicit "Not Claimed" List

To uphold strict scientific honesty, this document and the resulting paper explicitly **do not claim**:
1. **No `RQ-B` retrieval accuracy result:** Zero human questions or relevance labels (`bench/labels/final.jsonl`) exist (`0/30` repos). All `[SYNTHETIC]` runs validate pipeline code only.
2. **No multi-language corpus call-precision claim:** Corpus `resolved%` values report edge-status share, not verified accuracy, except on the 26-call Python micro-benchmark (`T6`) and synthetic resolver fixtures (`tests/fixtures/resolve/`). Human gold call precision across 7 languages remains **[PENDING: human annotations]**.
3. **No `E8` evidence-validity accuracy claim:** Human verdicts on sampled `O17` bundles remain **[PENDING: human E8 audit]**.
4. **No universal speed or parser completeness claim:** RepoLens is substantially slower than `ripgrep`, `ctags`, `tree-sitter` tags, `lizard`, `radon`, and `aider_style` on single-pass indexing; C (`0.783`) and C++ (`0.505`; `spdlog` `0.1899`) clean-parse rates reflect build-free AST limits; C++ resolution (`83.8%`) is explicitly `experimental`.
5. **No empirical learning-gain, code-understanding, grading, or AI-detection claim:** The Learning Workspace (`Understand`, `Improve`, `Prepare`) relies on mechanical AST/graph narration and static rules, **cannot** infer programmer intent, **never** grades free-text explanations (`explain_back.py` reports keyword coverage with `"not a grade"`), **never** detects AI-generated code, and has **no** executed human learning-outcome trial (`docs/pilot_study/PROTOCOL.md` and `docs/usability_pilot/PROTOCOL.md` are `DESIGNED` only).
6. **No code-specialized large embedding benchmark:** `B5` uses general-text `intfloat/e5-small-v2` (33.4M params, MIT) rather than a code-pretrained neural encoder.

---

## 1.5 Research Questions and Pre-Registered Hypotheses

- **RQ-A1 (Methodological and Output Differentiation):** *How does RepoLens differ in internal representation, reference-resolution semantics, ranking, evidence provenance, determinism, and capability coverage from existing offline code-understanding approaches?* (Sections 2 and 5.1–5.3.)
- **RQ-A2 (Analysis Agreement and Semantic Consistency):** *How consistent are RepoLens's extracted definitions, cyclomatic complexity scores, call/reference edges, and graph rankings with existing offline tools (`Universal Ctags`, `tree-sitter` tags, `ripgrep`, `lizard`, `radon`, `PyCG`, `aider_style`) and exact oracles (Python `ast`, Python call micro-benchmark, per-language resolver fixtures), and what causes observed divergences?* (Sections 5.4 and 5.6.)
- **RQ-A3 (Absolute and Capability-Normalised Efficiency):** *What are RepoLens's runtime, memory, storage footprint, size-scaling exponents, stage bottlenecks, parallel/incremental speedups, query break-even thresholds $Q^*$, and Pareto efficiency relative to existing offline tools?* (Sections 5.5 and 5.6.)
- **RQ-B (Pre-Registered Typed-Graph Retrieval & Evidence Validity, `docs/ANALYSIS_PLAN.md`):** *Does adding typed repository-graph features ($x_G$) to a supervised ranker improve retrieval of evidence-bearing functions on unseen repositories relative to lexical-only (`B0`–`B3`), lexical+context+structural non-graph (`B6`), and graph-diffusion baselines (`B4`/`B4a`); how much gain survives incomplete static analysis (`E4`); and is any gain genuinely structural (`E2`) rather than candidate-pool expansion (`E6`)?*

**TABLE 9.** Summary of Pre-Registered `RQ-B` Hypotheses (`docs/ANALYSIS_PLAN.md`, `SIGNED: PENDING`).

| ID | Role | Contrast | Null Hypothesis ($H_0$) | Primary Evaluation Population |
|---|---|---|---|---|
| `H1` | Confirmatory (Holm) | `B7` (`L+C+R+G`) vs. `B6` (`L+C+R`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B6}) = 0$ | 22 `TRAINVAL` OOF (primary) + 8 `TEST` (1$\times$ replication) |
| `H1b` | Confirmatory (Holm) | `B7` vs. `B3` (`BM25F + 1-hop`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B3}) = 0$ | Same (`A5` pool cap 300, `O15` end-to-end, `native` view) |
| `H1c` | Confirmatory (Holm) | `B7` vs. `B4` (`BM25F + Function PPR`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B4}) = 0$ | Same (primary learner chosen in `TRAINVAL` inner CV) |
| `H2` | Secondary | Interaction contrast | $\Delta_{\text{non-id}}(\texttt{B7}-\texttt{B6}) - \Delta_{\text{id}}(\texttt{B7}-\texttt{B6}) = 0$; multi-file vs. single-file | Same (2-stage cluster bootstrap 95% CI, `seed+17`) |
| `H3_dense` (`E7`) | Secondary | `B8` (`B7 + D`) vs. `B6d` (`B6 + D`) | $\Delta\text{NDCG@10}(\texttt{B8} - \texttt{B6d}) = 0$ | Same (`D1, D2` computed inside `A5` pool) |
| `H3` (`E8`) | Descriptive | `O17` bundle factual audit | Descriptive precision, path validity, unsupported rate, $\kappa$ (no cutoff) | 150 `TRAINVAL` OOF top-3 `B7` bundles (25% dual overlap) |


---

# 2. Background and Related Work

This section situates RepoLens across twelve families of code-search, static-analysis, ranking, dataset, and program-comprehension tools. Consistent with our bibliography integrity protocol (`paper/REFS_TODO.md`, Rule 0.4), empirical descriptions of baselines integrated into the RepoLens workspace (`ripgrep`, `Universal Ctags`, `tree-sitter`, `lizard`, `radon`, `PyCG`, `Aider`, `e5-small-v2`, `LightGBM`, `scikit-learn`, `SWE-bench`, `BM25`, `PageRank`) and reference inspirations documented in `THIRD_PARTY.md` (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) cite directly observed workspace files and evaluation logs, whereas external systems not mirrored or documented in repository files are marked `[TODO-VERIFY]` and undocumented external figures are recorded explicitly as *"not found in reviewed workspace sources"* (noting that absence from reviewed workspace sources does not imply absence in the external literature: *"not found in sources $\neq$ absent"*).

---

## 2.1 Family 1: Lexical Search Tools (`grep`, `ripgrep`, `OpenGrok`, `Zoekt`)

**What they do and how.** Lexical search tools locate textual patterns or regular expressions directly over repository source files. Standard POSIX/GNU `grep` `[TODO-VERIFY]` and `ripgrep` (`rg` 16.0.0 `[ripgrep]`, MIT/Unlicense) scan files line by line using finite-automaton regular-expression engines, memory-mapped I/O, SIMD byte scanning, and `.gitignore` filtering without constructing abstract syntax trees (ASTs) or dependency graphs. Code-search servers such as `OpenGrok` `[TODO-VERIFY]` and `Zoekt` `[TODO-VERIFY]` pre-build inverted trigram or n-gram/symbol postings indexes (combining `ctags` token hints where configured) to serve sub-second web/RPC queries over large multi-repository mirrors.

**Reported scope in workspace sources.** In our workspace, `ripgrep` 16.0.0 is executed directly on identical file lists as a regex symbol-line scanner (`src/repolens/eval/tools/ripgrep_wrapper.py`) and as a single-query CLI scan baseline (`src/repolens/eval/retrieval/runner.py`). Author-published external benchmark numbers for `grep`, `OpenGrok`, and `Zoekt` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `ripgrep` and RepoLens respect `.gitignore` rules, operate offline without executing target code, and return file paths and line numbers. However, `ripgrep` produces transient matched lines with no persistent graph, no AST scope awareness (e.g., matching keywords inside strings/comments unless filtered, and missing multi-line C/C++ signatures), no call/import resolution, and no complexity metrics. Indexed trigram engines (`OpenGrok`, `Zoekt`) amortize repeated text queries via persistent postings, similar in spirit to RepoLens's cached `BM25`/`BM25F` index (`B1`/`B2`), yet they do not construct a typed multi-edge `CALLS`/`INHERITS`/`IMPLEMENTS`/`TESTS` Graph IR or compute AST decision-point counts.

---

## 2.2 Family 2: Symbol Indexers (`Universal Ctags`, `tree-sitter` tags, `SCIP`, `Sourcegraph`)

**What they do and how.** Syntactic taggers (`Universal Ctags` 6.1.0 `[ctags]`, GPL-2.0; raw `tree-sitter` tags `[treesitter]`, MIT) parse individual source files into flat tag tables `(name, file, line, kind, signature?)`. `Universal Ctags` uses hand-written per-language token parsers supporting dozens of languages and emits NDJSON records under `--output-format=json`, including macros, variables, struct fields, and forward prototypes (`eval/tools/ctags_wrapper.py`). Raw `tree-sitter` tags execute S-expression or node-type captures on concrete syntax trees (`eval/tools/ts_defs_wrapper.py`) with error recovery on partial syntax. Compiler-backed cross-reference protocols such as `SCIP` (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang` `[TODO-VERIFY]`, probed in `src/repolens/eval/tools/scip_wrapper.py`) and `Sourcegraph` code navigation `[TODO-VERIFY]` invoke language compilers or semantic type-checkers (`tsc`, `clangd`, `go/packages`, JVM/Python type analyzers) to emit precise definition-occurrence (`symbol`, `definition`, `reference`) triples.

**Reported scope in workspace sources.** Workspace metadata (`results/phase2/tables/T10_tool_availability.csv`) confirms `Universal Ctags 6.1.0` and bundled `tree-sitter` (`0.25.2`) are available and measured across all 42 repositories, whereas all five `scip-*` indexers (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang`) are unavailable on the host (`NOT-RUN`). Author-published numbers for `SCIP` and `Sourcegraph` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens shares `tree-sitter` CST parsing with `tree-sitter` tags and shares multi-language symbol extraction with `ctags`. Unlike `ctags` and `tree-sitter` tags, RepoLens enforces a uniform seven-language function extraction policy (excluding anonymous inline lambdas, binding assigned JS/TS arrow functions, and deduplicating C/C++ prototypes vs. definitions), records byte-exact `SourceReader` spans verified by SHA-256, resolves intra-repo calls/imports/inheritance/interfaces/tests into a persistent SQLite WAL schema, and computes per-function cyclomatic complexity. Conversely, `SCIP` indexers rely on real compiler toolchains and build environments to achieve high semantic resolution on typed constructs (e.g., C++ templates and TS generics) where RepoLens's build-free AST resolver remains partial or `experimental` (`docs/LANGUAGE_SUPPORT.md`).

---

## 2.3 Family 3: Reference-Graph Ranking (`Aider` Repo Map)

**What they do and how.** `Aider` `[aider]` constructs a file-and-symbol repository map for LLM context budgeting by parsing symbol definitions with `tree-sitter` tags, scanning identifier references across files, forming a directed file-reference multigraph weighted by reference frequency and inverse identifier-commonality, and running Personalized PageRank (`networkx.pagerank`) biased toward chat focus files to select high-centrality definitions (`src/repolens/eval/tools/aider_wrapper.py`).

**Reported scope in workspace sources.** Because `aider-chat` requires an LLM/chat environment and was unavailable offline (`T10_tool_availability.csv`: `aider_chat,False,unavailable`), the team implemented a faithful deterministic graph-only analogue (`aider_style` via `networkx 3.7` in `aider_wrapper.py`, plus `B4a` in `src/repolens/retrieve/systems.py`) measured across all 42 repositories (`eval_efficiency_final.json`). Author-reported numbers from upstream `Aider` documentation are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `Aider`'s repo map and RepoLens use `tree-sitter` offline and apply Personalized PageRank ($\alpha = 0.85$). The critical distinction lies in granularity and edge semantics: `Aider` builds an unlabelled *file-level* co-reference graph from untyped identifier occurrences (filtering identifiers defined in $> 20$ files) and assigns every symbol inside a file the same file-level PageRank score (`aider_wrapper.py:143-145`). RepoLens builds a *function-and-class-level* typed graph separating `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, and `TESTS` with explicit `resolved` / `ambiguous` / `unresolved` / `dynamic` status, projects PPR onto individual functions (`B4`), feeds 14 typed graph features ($x_G$) into supervised learning-to-rank (`B7`), and isolates file-level PPR (`file_ppr`) outside the frozen 41-feature schema (`O16`, `X8`).

---

## 2.4 Family 4: Static Call-Graph Generators (`PyCG`, `Jarvis`)

**What they do and how.** Static call-graph generators construct inter-procedural caller-to-callee graphs for a single target language using assignment/dataflow propagation. `PyCG` (`pycg==0.0.8` `[pycg]`, Apache-2.0) performs context-insensitive, flow-insensitive inter-procedural assignment-graph fixpoint analysis over Python modules to capture higher-order functions, decorators, class attributes, and MRO calls. `Jarvis` `[TODO-VERIFY]` is a subsequent Python call-graph generator targeting flow-sensitive / demand-driven precision improvements over `PyCG`.

**Reported scope in workspace sources.** `PyCG 0.0.8` is installed in an isolated Python 3.9 environment (`.eval_venvs/pycg`, `D-2-08`) and evaluated directly on the 13-category Python call-graph micro-benchmark (`results/phase2/raw/eval_pycg_micro.json`: $P=0.846, R=0.733, F_1=0.786$) and on all 7 Python corpus repositories (`eval_efficiency_final.json`, succeeding on `pytest-dev` and `httpx` and failing/timing out on 5 repositories). Author-reported `PyCG` macro-benchmark numbers and `Jarvis` papers/metrics are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens wraps `PyCG` as an optional Phase-2 `EdgeProvider` (`pycg_provider.py`) alongside `native` and `naive_name` in `edge_resolutions`. Unlike `PyCG` (Python-only, requires Python $\le 3.9$ runtime compatibility for v0.0.8, and times out or errors on modern Python 3.10+ syntax / large packages), RepoLens supports seven languages natively on Python 3.11+ (`3.13.3` tested) at $>10\times$ higher speed on matched Python runs, preserves non-resolved call sites with explicit `ambiguous`/`dynamic`/`unresolved` status and reason codes, and stores complexity, test links, and retrieval features in the same database. Conversely, RepoLens's `native` resolver is intra-file/binding-based rather than full inter-procedural fixpoint dataflow, so `PyCG` achieves a higher score than `native` on inter-procedural argument-passing fixtures (`arguments` micro category: `PyCG` $F_1 = 1.000$ vs. `native` $0.667$ `[src: results/phase2/tables/T6_pycg_micro.csv]`).

---

## 2.5 Family 5: Code-as-Data Platforms (`CodeQL`, `Joern / CPG`, `Semgrep`)

**What they do and how.** Code-as-data platforms compile or parse source code into queryable relational databases (`CodeQL` `[TODO-VERIFY]`), Code Property Graphs combining AST, CFG, and PDG (`Joern` `[TODO-VERIFY]`), or syntactic/semantic pattern matchers (`Semgrep` `[TODO-VERIFY]`), enabling security vulnerability scanning and custom Datalog/Scala/YAML rule queries.

**Reported scope in workspace sources.** None of `CodeQL`, `Joern`, or `Semgrep` are installed in the evaluation environment (`NOT-RUN`, Section 5.3); in particular, `CodeQL` CLI usage is governed by GitHub proprietary licence terms restricting third-party benchmarking without explicit permission, so `CodeQL` was deliberately not executed. Author-published benchmark details for `CodeQL`, `Joern`, and `Semgrep` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Like `CodeQL` and `Joern`, RepoLens materializes code into a persistent queryable database (`SQLite` WAL vs. `CodeQL` TRAP/QL DB or `Joern` CPG). Unlike `CodeQL` (which generally requires compiler build interception for C/C++/Java and carries restrictive proprietary terms) and `Joern` (JVM/Scala CPG stack focused on taint/CFG slicing rather than `BM25F`/LTR IR), RepoLens is lightweight pure Python + compiled `tree-sitter` wheels requiring zero compiler builds, integrates built-in `BM25F`/PPR/LTR retrieval (`B0`–`B8`) and `O17` natural-language evidence templates, and exports deterministic graph hashes. `Semgrep` focuses on pattern-matching rules rather than full-repository graph construction, ranking, or complexity profiles, though RepoLens's Phase-7 Improve rule engine (`learn/rules/engine.py`) implements 69 declarative static/structural rules conceptually akin to lightweight offline linters.

---

## 2.6 Family 6: Comprehension IDEs and Graph Browsers (`Understand`, `Sourcetrail`)

**What they do and how.** Dedicated static comprehension environments such as SciTools `Understand` `[TODO-VERIFY]` and the open-source `Sourcetrail` `[TODO-VERIFY]` index multi-language repositories into interactive dependency browsers, displaying callers/callees, inheritance trees, file graphs, and code metrics alongside source panes.

**Reported scope in workspace sources.** Neither `Understand` (commercial proprietary licence) nor `Sourcetrail` is installed on the host (`NOT-RUN`). Detailed author metrics and internal indexing schemas for `Understand` and `Sourcetrail` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens's localhost Studio UI (`repolens ui`), 5-level comprehension cards (`repolens explain`), interactive SVG neighbourhood graph, and architecture diagrams (`layers`, `flow`, `classes`, `cycles`, `er`) overlap conceptually with `Sourcetrail`'s graph-plus-source navigation and `Understand`'s metrics/dependency views. Key distinctions are: (i) RepoLens adds natural-language/intent-routed retrieval (`B0`–`B8`, `repolens ask`) and `O17` provenance-labelled evidence bundles (`VERIFIED` / `INFERRED` / `LIMITATION`); (ii) RepoLens is headless-CLI-primary with reproducible SHA-256 `graph_hash` snapshots and read-only perturbation views (`degrade`, `shuffled`); and (iii) RepoLens avoids proprietary licensing (`Understand`) and requires no manual compiler-database setup to produce Tier-1/Tier-2 graphs (though `Sourcetrail` via `compile_commands.json`/Clang achieved deeper C++ semantic resolution when build databases existed).

---

## 2.7 Family 7: Complexity and Metrics Tools (`lizard`, `radon`, `McCabe`)

**What they do and how.** Metrics tools compute per-function structural counts, notably McCabe cyclomatic complexity (`McCabe` `[TODO-VERIFY]`), token/parameter counts, and lines of code (`LOC`). `lizard` (`1.26.1` `[lizard]`, MIT) is a polyglot token-based analyzer covering C, C++, Java, JavaScript, TypeScript, Go, Python, and other languages via lightweight state machines (`--csv`). `radon` (`6.0.1` `[radon]`, MIT) uses Python's `ast` module (`radon cc --json`) to compute cyclomatic complexity, maintainability index, and Halstead metrics strictly for Python.

**Reported scope in workspace sources.** Both `lizard 1.26.1` and `radon 6.0.1` are installed and measured across the corpus (`eval_complexity_final.json`, `eval_efficiency_final.json`: `lizard` across 42 repos / 75,917 matched functions; `radon` across 7 Python repos / 11,827 matched functions). Upstream `McCabe` historical papers `[TODO-VERIFY]` are referenced conceptually in `docs/FEATURES.md`.

**Overlap and differences with RepoLens.** RepoLens (`src/repolens/metrics/complexity.py` + `decision_points.yaml`) computes `cyclomatic`, `max_nesting`, `branch_count`, `return_count`, `param_count`, `loc_code`, `loc_comment`, and `call_count` from the exact same `tree-sitter` parse trees used for symbol and call extraction. Unlike `lizard` and `radon`, RepoLens stores function metrics inside a unified Graph IR alongside call/import/test edges and retrieval features. Crucially, RepoLens enforces a strict `lambda_boundary_nodes` stop rule (matching `lizard` on nested closures rather than `radon`, which aggregates nested `def` helpers into enclosing functions and counts comprehension `for_in_clause`, explaining the measured Spearman $\rho = 0.880$ vs. `lizard` and $\rho = 0.425$ vs. `radon` `[src: results/phase2/raw/eval_complexity_final.json]`).

---

## 2.8 Family 8: AI Coding Assistants with Embeddings (`Copilot`, `Cursor`, `Continue`, `Cody`) — Context Only

**What they do and how.** Commercial and open-source AI coding assistants (`GitHub Copilot` `[TODO-VERIFY]`, `Cursor` `[TODO-VERIFY]`, `Continue` `[TODO-VERIFY]`, `Sourcegraph Cody` `[TODO-VERIFY]`) combine dense vector retrieval over chunked files/symbols (often augmented by `tree-sitter` chunking or `SCIP` context in `Cody`) with remote or local generative LLMs to answer codebase questions and synthesize edits.

**Reported scope in workspace sources.** None of these assistants are evaluated or executed in RepoLens; workspace documentation (`docs/ARCHITECTURE.md`, `docs/VIVA_QA.md`, `README.md`) frames them solely as motivating contrast: RepoLens deliberately rejects runtime cloud LLM dependencies (`D-1-01`), using local MIT-licensed `intfloat/e5-small-v2` `[e5small]` strictly as a conservative dense-retrieval baseline (`B5`) and pool-only ablation (`B6d`/`B8`) with `local_files_only=True`. Specific latency, index, and accuracy figures for `Copilot`, `Cursor`, `Continue`, and `Cody` are not found in reviewed workspace sources `[TODO-VERIFY]`.

---

## 2.9 Family 9: Research Systems (`LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, `RepoCoder`)

**What they do and how.** Recent repository-level code intelligence research explores graph-structured retrieval, LLM agent tool-use over code graphs, and graph-guided code completion/localization:
- Graph-backed issue-localization agents and code-graph interfaces (`LocAgent`, `RepoGraph`, `CodexGraph`, `DraCo` `[TODO-VERIFY]`);
- Retrieval and multi-granularity / dependency-aware ranking frameworks (`SpIDER`, `CoRet`, `LLmiRQ`, `GraphCoder`, `RepoCoder` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** Specific architectural specifications, graph schemas, datasets, and authors' reported accuracy numbers for `LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, and `RepoCoder` are **not found in reviewed workspace sources** `[TODO-VERIFY]`. Per Rule 0.5, we do not fabricate their experimental claims or venues from memory. At the methodological level visible from our design documents (`docs/ANALYSIS_PLAN.md`, `docs/VIVA_QA.md`), RepoLens differs from LLM-coupled graph agents by: (1) operating completely without an LLM at indexing, retrieval, ranking, or explanation time; (2) evaluating typed-graph features ($x_G$) inside a pre-registered, leakage-audited learning-to-rank ablation (`B7` vs. graph-free `B6` and shuffled placebos `C1`/`C1b`) rather than end-to-end LLM solve rates; and (3) separating `VERIFIED` / `EXTRACTED_FACT` from `INFERRED` / `STATIC_INFERENCE` in deterministic `O17` bundles.

---

## 2.10 Family 10: IR + Structure + Learning-to-Rank Bug Localization (`Shao & Smith`, `Ye et al.`, `BLUiR`, `Bench4BL`)

**What they do and how.** Classical IR-based bug localization and code retrieval combine lexical term weighting (`BM25` `[bm25]`, fielded `BM25F`), structural AST field separation (class names, method names, comments, identifiers as in `BLUiR` `[TODO-VERIFY]`), and supervised learning-to-rank (`Ye et al.` `[TODO-VERIFY]`, `Shao & Smith` `[TODO-VERIFY]`) evaluated on bug-localization benchmarks (`Bench4BL` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** `bm25` `[bm25]` (Robertson & Zaragoza) is cited in `paper/refs.bib` as the conceptual basis for `B1` (`flat_bm25`) and `B2` (`bm25f`); `BLUiR`, `Ye et al.`, `Shao & Smith`, and `Bench4BL` are not documented in workspace files `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens directly inherits the fielded `BM25F` (`B2`) and supervised LTR (`B6`–`B8` with Logistic Regression `[scikitlearn]` and LightGBM `[lightgbm]`) paradigm, extending it in four ways tailored to repository comprehension (`docs/ANALYSIS_PLAN.md`, `docs/FEATURES.md`): (1) polyglot function-level indexing across seven languages using byte-verified `SourceReader` spans rather than single-language (typically Java) bug reports; (2) explicit separation of local code attributes ($x_C$), repository context ($x_R$), and edge-view-isolated typed graph topology ($x_G$); (3) controlled counterfactual graph interventions (`C1` feature permutation, `E3` edge-kind ablations, `E4` edge dropout and cross-resolver degradation, `shuffled` Maslov–Sneppen rewiring); and (4) repository-clustered two-stage bootstrap inference rather than unclustered query-level significance testing.

---

## 2.11 Family 11: Benchmarks and Datasets (`SWE-bench`, `CodeSearchNet`, `CoSQA`, RepoLens QA)

**What they do and how.** Repository and code-retrieval benchmarks span isolated function-docstring matching (`CodeSearchNet`, `CoSQA` `[TODO-VERIFY]`) and real repository issue/patch localization (`SWE-bench` `[swebench]`, Verified 500-instance subset audited in `bench/secondary/swebench_audit.json` and `results/phase4/dev/e9.json`).

**Reported scope in workspace sources.** Workspace document `docs/VIVA_QA.md` (Q24) explains why `CodeSearchNet` and `CoSQA` are unsuitable as primary benchmarks for `RQ-B`: evaluating isolated function snippets strips away imports, callers, file hierarchies, and cross-file dependencies—the exact structural signals RepoLens investigates. For `SWE-bench Verified` (`[swebench]`, 500 instances), an empirical audit (`corpus/fetch_swebench.py`, `D-3-05`, `bench/secondary/swebench_audit.json`) found only 5 Python repositories $\le 100$ KLOC (`40` instances, below the `60`-instance P2 target), while raising the cap to $\le 350$ KLOC (`D-4-05`, `O14`, `results/phase4/dev/e9.json`) qualifies `425` instances across `11` non-test Python repositories (zero-shot `E9` clone evaluation remains pending local secondary checkouts). RepoLens therefore pairs its 42-repo polyglot `RQ-A` corpus with a 30-repo stratified human-authored QA benchmark (`22` `TRAINVAL`, `8` `TEST`, plus `12` `WEAK_ONLY` `[src: bench/splits.json]`) currently awaiting external human annotation.

---

## 2.12 Family 12: Program-Comprehension, Repository-Documentation, and Code-Education Tools (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`)

**What they do and how.** Within the workspace (`THIRD_PARTY.md` §6, `docs/FOUR_REPO_INTEGRATION_PLAN.md`, `docs/FOUR_REPO_IMPLEMENTATION_REPORT.md`), four open-source repository-comprehension and local-AI projects are explicitly documented as architectural references for Phase 6/7 and the Studio Transformation:
1. **`CodeWiki`** (`FSoft-AI4Code/CodeWiki`, MIT `[TODO-VERIFY]`): Combines hierarchical coalesced module discovery, topological dependency ordering, component-level `GraphDiff` staleness scanning, Mermaid diagrams, artifact classification, and multi-page HTML/Backstage TechDocs generation, driven in its upstream implementation by LLM doc-writing agents (`docs/IMPLEMENTATION_REPORT.md` §3).
2. **`local-ai-generate-docs`** (`handleryouth/local-ai-generate-docs`, ISC `[TODO-VERIFY]`): Computes fragile-file reverse-dependency rankings, git-diff architectural impact summaries, and structured README / 3-part file documentation headers (`write-to-beginning-files`) using local LLM prompts.
3. **`LocalRAG-Pro`** (`ethicals7s/LocalRAG-Pro`, MIT `[TODO-VERIFY]`): Provides local repository indexing, metadata-filtered retrieval, retrieval debugging/benchmarking, persistent chat sessions, and filesystem staleness watching.
4. **`LocalLLM`** (`aswinfrancis91/LocalLLM` `[TODO-VERIFY]`): Provides local Ollama model discovery (`/api/tags`), runtime parameter tuning (`temperature`, `num_ctx`, `max_tokens`), prompt presets, and LlamaIndex/ChromaDB pipelines.

Other educational program-comprehension aids (such as tutor-led walkthroughs, IDE static linters, flashcard spaced-repetition tools, or pedagogical code visualizers `[TODO-VERIFY]`) are **not** reviewed or benchmarked in workspace sources; accordingly, no unverified external tool metrics are claimed here.

**Overlap and differences with RepoLens.** RepoLens adapts the deterministic structural mechanisms from these four reference projects (hierarchical module coalescing, topological reading order, `GraphDiff` staleness, Mermaid sanitization, artifact linking, fragile-file blast radius, hybrid RRF explainability, and multi-turn chat persistence) onto its immutable `GraphIR` while **explicitly excluding** upstream LLM doc-writing agents (`CodeWiki`), destructive source-file header mutation (`local-ai-generate-docs`), redundant LlamaIndex/ChromaDB vector stores (`LocalLLM`), and desktop/PDF stubs (`LocalRAG-Pro`) (`docs/FOUR_REPO_IMPLEMENTATION_REPORT.md` §5). Unlike LLM-dependent documentation tools, RepoLens's entire Learning Workspace (`Understand`, `Improve`, `Prepare`)—including AST line narration, 11-section function lessons, 69 static rules, and 12 predict-then-reveal Leitner quiz generators—runs deterministically offline with explicit `draft-needs-review` badges and zero automated grading (`"not a grade"`). Any localhost Ollama synthesis (`ask/ollama_client.py`) remains strictly opt-in and disabled by default (`"llm": false`, blocked under `--offline`).

---

## 2.13 Cross-Family Capability Matrix, Gap Analysis (`G1`–`G4`), and Novelty Assessment

**TABLE 10.** Cross-Family Architectural Capability Overview (`●` Full, `◐` Partial, `○` Absent, `?` Not Found in Reviewed Workspace Sources).

| Family / Representative | Offline & Zero-LLM Core | No Target Exec / Build | Polyglot ($\ge 5$ langs) | Typed Multi-Edge Graph | Per-Edge Status / Uncertainty | Metrics (CCN / LOC) | Integrated Search / LTR | Evidence w/ Provenance | Byte-Identical Graph Hash | Learning / Quiz / Review Layer |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical (`ripgrep`, `OpenGrok`, `Zoekt`) | ● | ● | ● | ○ | ○ | ○ | ◐ | ○ | ○ | ○ |
| 2a. Syntactic Taggers (`ctags`, `ts-tags`) | ● | ● | ● | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| 2b. Compiler Indexers (`SCIP`, `Sourcegraph`) | ● | ○ | ● | ◐ | ○ | ○ | ◐ | ○ | ○ | ○ |
| 3. Ref-Graph Map (`Aider` repo map / `B4a`) | ◐ (`B4a`: ●) | ● | ● | ○ (file refs) | ○ | ○ | ◐ (PPR) | ○ | ○ | ○ |
| 4. Call-Graph (`PyCG`, `Jarvis`) | ● | ● | ○ (Python) | ◐ (`CALLS`) | ○ | ○ | ○ | ○ | ○ | ○ |
| 5. Code-as-Data (`CodeQL`, `Joern`, `Semgrep`) | ● | ◐ (`CodeQL`: ○) | ● | ● (CPG/DB) | ○ | ◐ | ○ | ◐ (locations) | ○ | ◐ (lint rules) |
| 6. Comprehension IDEs (`Understand`, `Sourcetrail`) | ● | ◐ | ● | ● | ○ | ◐ (`Understand`) | ◐ | ○ | ○ | ○ |
| 7. Metrics (`lizard`, `radon`) | ● | ● | ● (`lizard`) | ○ | ○ | ● | ○ | ○ | ○ | ○ |
| 8. AI Assistants (`Copilot`, `Cursor`, `Cody`) | ○ | ● | ● | ? | ○ | ○ | ◐ (dense) | ○ | ○ | ◐ (chat) |
| 9. Research LLM/Graph (`LocAgent`, etc.) | ○ | ◐ | ? | ● | ? | ? | ◐ | ? | ○ | ○ |
| 10. Bug-Loc LTR (`BLUiR`, `Ye et al.`) | ● | ● | ○ (mostly Java) | ○ / ◐ | ○ | ○ | ● | ○ | ○ | ○ |
| 12. Doc/Local-RAG Refs (`CodeWiki`, `LocalRAG-Pro`, `LocalLLM`) | ◐ (LLM-driven) | ● | ● | ◐ | ○ | ○ | ◐ (`LocalRAG`) | ◐ (citations) | ○ | ◐ (docs/wiki) |
| **RepoLens (Phases 1–7)** | **●** (Ollama opt-in off) | **●** | **● (7 langs)** | **● (7 kinds)** | **● (4 statuses)** | **●** | **● (`B0`–`B8`, RRF)** | **● (`O17`)** | **●** | **●** (not user-eval.) |

*Note:* Entries marked `?` indicate *"not found in reviewed workspace sources"* (`≠ absent`).

### Gap Analysis (`G1`–`G4`)

- **Gap G1 — Absence of unified polyglot graph + metrics + retrieval in a single build-free offline pass (Support: Strong, `MEASURED`).** Existing fast offline tools fragment into single-purpose utilities: `ripgrep` scans text, `ctags`/`tree-sitter` tags emit flat symbols, `lizard`/`radon` emit per-function complexity without dependency edges, and `PyCG` emits Python-only call graphs slowly (`24.3 s` median on 2 succeeding Python repos, failing on 5/7). None combines all four layers into one SQLite schema without compiler interception.
- **Gap G2 — Silent omission or conflation of unresolved/dynamic/partial static facts (Support: Strong, `MEASURED`).** Across 42 repositories (`666,187` call sites `[src: results/phase2/raw/eval_calls_final.json]`), static analysis without execution leaves `60.6%` of calls `unresolved`, `15.4%` `ambiguous`, and `0.6%` `dynamic`, while C/C++ macro headers yield `21.7%` (C) to `49.5%` (C++) partial-parse file rates (`T1_corpus_summary.csv`). Existing taggers and LLM summaries rarely attach explicit per-edge confidence, reason codes (`MACRO`, `BUILTIN_OR_STDLIB`, `EXTERNAL_PACKAGE`, `REFLECTION`), or `PARTIAL_PARSE` warnings to downstream outputs.
- **Gap G3 — Unseparated structural vs. lexical vs. expansion effects in code retrieval (Support: Designed / `IMPLEMENTED+SYNTHETIC-ONLY`, `PENDING-HUMAN-LABELS` for empirical RQ-B).** Evaluating graph-augmented rankers requires isolating pure lexical matching ($x_L$), local code complexity ($x_C$), repository-context proximity ($x_R$), and typed graph topology ($x_G$) atop a fixed union pool (`A5`) with counterfactual shuffled/degraded controls (`C1`, `E3`, `E4`) and cluster-level inference.
- **Gap G4 — Lack of deterministic, provenance-tagged explanations and active-learning workflows over a shared Graph IR (Support: `IMPLEMENTED+NOT-USER-EVALUATED` for `O17`/UI/Learning; `DESIGNED` for pilot studies).** Unfamiliar or AI-generated code exposes students and onboarding engineers to unverified hallucinations when using generative explainers; grounding line narration, function lessons, static review rules, and predict-then-reveal quizzes directly on a deterministic `GraphIR` eliminates generative fabrication in core flows, though human accuracy audits (`F1`/`F2`) and learning-outcome trials (`F4`) remain pending.

### Honest Novelty Assessment

1. **System Integration (`Moderate-High`, `IMPLEMENTED+MEASURED` for core; `IMPLEMENTED+NOT-USER-EVALUATED` for product):** RepoLens does not invent new parsing algorithms (`tree-sitter`), retrieval formulas (`BM25F`, PPR, RRF), or gradient boosting (`LightGBM`). Its systems contribution integrates polyglot CST extraction, byte-verified `SourceReader` spans, multi-provider `edge_resolutions` conserving Phase-1 `edge.id`s, complexity metrics, Maslov–Sneppen / dropout `edge_views`, frozen 41-feature extraction, `O17` evidence bundles, and a unified deterministic Studio/Learning layer inside one reproducible, non-executing, offline-core architecture.
2. **Methodological Rigour (`High`, `IMPLEMENTED`):** Pre-registered `ANALYSIS_PLAN.md`, cryptographic `TEST`-split locking with `bench/test_access.log`, `O16`/`O23` feature purity audits, two-stage cluster bootstrap calibration (exposing 7.5% Wilcoxon Type-I inflation), and `repolens paper check` automated claim verification establish strict internal validity—though final scientific payoff awaits external human annotations.
3. **Experimental Comparative Breadth (`High` for `RQ-A`, `Pending` for `RQ-B` & Learning):** Measuring 7 baselines across 42 pinned repositories in 7 languages with matched file lists, scaling exponents, break-even queries, and capability-normalised Pareto analysis resolves `RQ-A`, whereas human-labelled `RQ-B`, corpus call precision, `E8` bundle audits, and `F1`/`F2`/`F4` learning audits remain `PENDING`.
4. **Resource / Artifact (`Build/Dev Ready` today; `High` once human labels complete):** The pinned 42-repo manifest, `30`-repo stratified split lock, `85` golden assertions, expanded resolver fixtures (`27`–`37` semantic cases per language), blind HTML annotation/audit packs, and deterministic content packs form a reusable offline artifact (`O22`-compliant), bounded currently by empty human question stubs (`questions: []`) and `316` `draft-needs-review` content items.


---

# 3. Methods (Part I): Core Pipeline, Graph IR, Resolution, Metrics, Perturbation, and Caching

Every algorithm, equation, parameter, and complexity bound in Section 3 reflects direct inspection of `src/repolens/`. Where planning documentation (`docs/*.md`) and implementation diverge, the implemented code behavior (`file:line`) is stated as authoritative and recorded in Appendix Y. Numbered equations run sequentially (`Eq. (1)` onward), and every mathematical symbol is defined before use in `TABLE 11` (and compiled in Appendix A).

**TABLE 11.** Core Mathematical Notation Used Across Section 3 (Full Symbol Table in Appendix A).

| Symbol | Meaning | Type / Domain | Source |
|---|---|---|---|
| $\mathcal{R}$ | Target repository / directory / single-file input | Filesystem root | `config.py` |
| $\mathcal{F}, \mathcal{F}_{\text{code}}$ | Set of all seen files / Tier $\ge 1$ non-ignored code files | Finite sets | `metrics/report.py` |
| $\mathcal{U}(\mathcal{R})$ | Retrieval document universe (strictly `NodeKind.FUNCTION` nodes) | Ordered list | `retrieve/universe.py` |
| $q$ | Natural-language or identifier developer query | Text string | `retrieve/bm25.py` |
| $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ | Typed directed knowledge graph with resolution map $\sigma$ & properties $\pi$ | Graph IR | `graph/ir.py` |
| $s_\theta(q, u)$ | Scoring function assigning relevance score to $u \in \mathcal{U}(\mathcal{R})$ | $\mathbb{R}$ | `rank/cv.py` |
| $y(q, u) \in \{0, 1, 2\}$ | Graded human relevance label ($0$: irrelevant, $1$: supporting, $2$: direct) | $\{0,1,2\}$ | `qa/benchmark.py` |
| $\pi_q$ | Total deterministic ordering of $\mathcal{U}(\mathcal{R})$ for query $q$ | Permutation | `retrieve/systems.py` |
| $B(q, u)$ | Schema-validated (`v1.0.0`) `O17` evidence bundle for $(q, u)$ | JSON object | `evidence/builder.py` |
| $M(f)$ | Static McCabe cyclomatic complexity of function $f$ | $\mathbb{Z}_{\ge 1}$ | `metrics/complexity.py` |
| $\mathcal{C}_M$ | Candidate pool for query $q$ capped at $M = 300$ | Subset $\subseteq \mathcal{U}$ | `retrieve/pool.py` |
| $\mathbf{x}(q, u) \in \mathbb{R}^{41}$ | Frozen 41-feature vector (`L:8, C:12, G:14, R:7`) | $\mathbb{R}^{41}$ | `features/schema.py` |

---

## 3.1 Problem Formalisation

Let $\mathcal{R}$ denote a software codebase (git checkout, directory tree, or single source file). Static ingestion and parsing transform $\mathcal{R}$ into a deterministic typed graph $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ and an associated retrieval universe of function documents $\mathcal{U}(\mathcal{R}) = \{u \in V : \kappa_V(u) = \texttt{function}\}$ sorted deterministically by `NodeRecord.id`.

Given a developer query $q$ and an active read-only edge view $\nu \in \{\texttt{native}, \texttt{naive\_name}, \texttt{pycg}, \texttt{degrade:}\cdot, \texttt{shuffled:}\cdot, \texttt{kinds:}\cdot, \texttt{exclude\_kinds:}\cdot\}$ (`src/repolens/store/views.py`), a retrieval or learned ranking system $\mathcal{S}_\theta$ defines a deterministic scoring function:

$$s_\theta(q, u \mid G_\nu) \in \mathbb{R}, \qquad u \in \mathcal{U}(\mathcal{R}) \tag{1}$$

- **Equation (1) — Scoring Function.** *Terms:* $s_\theta(q, u \mid G_\nu)$ is the relevance score produced by unsupervised system $\mathcal{S} \in \{\texttt{B0}, \texttt{B1}, \texttt{B2}, \texttt{B3}, \texttt{B4}, \texttt{B4a}, \texttt{B5}\}$ or supervised ranker $\mathcal{S}_\theta \in \{\texttt{B6}, \texttt{B7}, \texttt{B6a}, \texttt{B7a}, \texttt{B6d}, \texttt{B8}, \texttt{B6f}, \texttt{B7f}\}$ over graph view $G_\nu$. *Implementation:* `src/repolens/retrieve/systems.py::run_system_query` and `src/repolens/rank/cv.py::score_query_end_to_end`. *Parameters:* Tie-breaking uses `(-round(score, 12), node_id)` in retrieval (`systems.py:432`) and `(-model_score, -b2_bm25f_score, doc_id)` in end-to-end learned ranking (`cv.py:42`).

A ranking $\pi_q = (u_{(1)}, u_{(2)}, \dots, u_{(|\mathcal{U}|)})$ sorts $\mathcal{U}(\mathcal{R})$ in non-increasing order of $s_\theta(q, u \mid G_\nu)$ with deterministic tie-breaking. Each pair $(q, u)$ has an unobserved human relevance grade $y(q, u) \in \{0, 1, 2\}$ (`0` = irrelevant, `1` = supporting/contextual, `2` = direct primary evidence). For any ranked candidate $u$, the deterministic evidence engine produces a bundle $B(q, u) = \langle P^*, \mathcal{A}, \mathcal{T}, \mathcal{W} \rangle$, where $P^*$ is a lexicographically optimal bounded path (length $\le 3$) from top-10 `B2` seeds (`evidence/paths.py`), $\mathcal{A}$ is optional linear/TreeSHAP feature attribution (`rank/learners.py`), $\mathcal{T}$ is a sequence of template-instantiated provenance-tagged statements (`evidence/builder.py`), and $\mathcal{W}$ contains explicit partial-parse and language-capability caveats.

---

## 3.2 Architecture, Tiers, and Determinism Guarantees

RepoLens executes five sequential stages (`src/repolens/pipeline.py::index_codebase`):
1. **Ingest (`src/repolens/ingest/`):** Sorted directory walk, ignore rules, binary/encoding checks, language detection, SHA-256 `content_hash`, and separated LOC counts.
2. **Parse (`src/repolens/adapters/`):** Pure, stateless per-file extraction (`LanguageAdapter.extract`) producing `ExtractedFacts` (cached when `--incremental` is enabled via `ParseCache`).
3. **Graph Build (`src/repolens/graph/`):** Sorted deterministic merge of files, directories, modules, classes, functions, containment, inheritance, calls, and Phase-1 intra-repo import resolution into `GraphIR`.
4. **Resolve & Metrics (`src/repolens/resolve/`, `src/repolens/metrics/`):** Execution of ordered `ResolutionProvider` plugins (`native`, `naive_name`, optional `pycg`) conserving Phase-1 `edge.id` values, plus AST-based per-function complexity metrics (`function_metrics`).
5. **Store & Report (`src/repolens/store/`, `src/repolens/metrics/report.py`):** Atomic SQLite WAL transaction (`ensure_migrated` to Schema v3) and `RunReport` JSON emission with per-stage timings and `StageMemorySampler` RSS metrics.

**Offline Core Guarantee (`D-1-01`).** Zero runtime network calls occur during core indexing, resolution, feature extraction, ranking, evidence generation, Q&A routing, or Learning Workspace browsing. All seven `tree-sitter` grammars (`tree-sitter 0.25.2`, Python `0.25.0`, JS `0.25.0`, TS `0.23.2`, Java `0.23.5`, Go `0.25.0`, C `0.24.2`, C++ `0.23.4`) load from compiled local wheels, verified with network sockets blocked (`results/audit/AUDIT_REPORT.md`).

**Honesty Tiers & Capability Manifests (`src/repolens/adapters/base.py`).** Each `LanguageAdapter` returns a frozen `CapabilityManifest` declaring `language`, `tier` (`Tier.TIER_0 = 0`, `Tier.TIER_1 = 1`, `Tier.TIER_2 = 2`), `extractor_name`, `extractor_version`, `resolution_depth`, and boolean flags (`supports_symbols`, `supports_containment`, `supports_imports`, `supports_calls`, `supports_inheritance`, `supports_implements`, `supports_docstrings`, `supports_visibility`, `supports_complexity_ast`). Arbitrary non-binary text files receive `Tier 0` (`tier0-text`, `FileRecord` and `CONTAINS` edge from parent directory only). Seven languages receive `Tier 1` CST parsing; Phase-2 providers upgrade edges to `Tier 2` semantics while preserving raw `Tier 1` rows.

**Function Policy and Qualified Names (`docs/LANGUAGE_SUPPORT.md`, Appendix C).** Named functions, methods, constructors, and bound JS/TS arrow/function expressions (`const f = (...) => ...`, class field arrow functions) become `NodeKind.FUNCTION` nodes (`raw_kind` distinguishes `"arrow_function"`, `"function_expression"`, `"declaration"`). Anonymous inline lambdas/callbacks (`lambda`, `arr.map(x => ...)`, Java `x -> ...`, Go `func(){}`, C++ `[](...){}`) are *not* emitted as `FUNCTION` nodes; call sites inside them are attributed to the nearest enclosing named function/method (or the file's `module` node). Template/generic declarations emit one node without monomorphization. In C/C++, body definitions take precedence over forward declarations in `.c`/`.cpp`, whereas un-implemented prototypes in `.h`/`.hpp`/`.hh`/`.hxx` (`_HEADER_EXTS`, `c_cpp_adapter.py:26`) are emitted with `raw_kind="declaration"`. Duplicate `(repo_rel_path, kind, qualified_name)` tuples receive deterministic `ordinal` indices `0, 1, 2, ...` sorted by `(start_line, start_col, start_byte)`.

---

## 3.3 Ingestion (`src/repolens/ingest/`)

**Ignore Rules (`src/repolens/config.py:12-129`, `ingest/ignore.py:20-132`).** Traversal (`discover_codebase`) sorts directory entries lexicographically (`discovery.py:180`), prevents symlink cycles via `(st_dev, st_ino)` tracking (`SYMLINK_LOOP`) and ancestor path resolution, and enforces `DEFAULT_MAX_FILE_SIZE_BYTES = 1 MiB` (`1,048,576` bytes; larger files emit `TOO_LARGE` and `ParseStatus.SKIPPED`). Directory basenames matching `BUILTIN_IGNORE_DIRS` (27 directories: `.git`, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, `__pycache__`, etc.) are pruned without descending; hierarchical `.gitignore` files are evaluated per subtree via `pathspec.PathSpec.from_lines("gitignore", lines)`. Files matching `BUILTIN_IGNORE_FILENAMES` (16 lockfiles/OS files $\to$ `IGNORED_LOCKFILE`), `_GENERATED_SUFFIXES` (15 minified/protobuf/generated suffixes $\to$ `IGNORED_GENERATED`), or `BUILTIN_IGNORE_SUFFIXES` (`IGNORED_BINARY_EXT`) are recorded in `files` with `ParseStatus.SKIPPED` and diagnostic reason codes. Test paths (`is_test_path`) flag files inside `{"test", "tests", "__tests__", "spec", "specs", "testdata"}` or matching test prefix/suffix patterns (`test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `test.java`, `tests.java`).

**Language Detection (`ingest/language.py:89-125`).** Priority order: (1) exact lowercase filename (`makefile`, `gnumakefile`, `dockerfile`, `cmakelists.txt`, `license`, `readme`, `go.mod`); (2) `.h` disambiguation inspecting up to `32,768` bytes (`raw_bytes[:32768]`) for 18 `_CPP_HEADER_MARKERS` (`namespace `, `class `, `template<`, `template <`, `public:`, `private:`, `protected:`, `#include <iostream>`, `#include <vector>`, `#include <string>`, `constexpr `, `noexcept`, `nullptr`, `typename `, `decltype(`, `std::`, `FMT_BEGIN_NAMESPACE`, `DOCTEST_`) $\to$ `"cpp"`, else `"c"`; (3) lowercase extension map (`_EXTENSION_MAP`, adding `.ipp`/`.tpp` for C++); (4) `#!` shebang fallback (`python`, `node`/`deno`/`bun`, `sh`/`bash`/`zsh`, `ruby`); (5) `"text"` default.

**Binary Check, Decoding, and LOC (`ingest/decoding.py:5-34`, `metrics/loc.py:5-84`).** `is_binary_bytes` inspects the leading `_BINARY_SAMPLE_SIZE = 8192` bytes, returning `True` if `0x00` occurs or if non-whitespace control characters (`b < 32` and `b not in {8, 9, 10, 12, 13}`) exceed `30%`. Text decoding follows the strict fallback chain: `utf-8` $\to$ `cp1252` $\to$ `latin-1` $\to$ `utf-8(errors="replace")`, emitting `NON_UTF8_FALLBACK` whenever fallback occurs. `count_loc` classifies each line into `blank`, `comment` (`#` for hash languages; `//` and multi-line `/* ... */` for C-family/JS/TS/Java/Go), or `code` (`loc_total = loc_code + loc_comment + loc_blank`).

**Coverage Formulas (`metrics/report.py:21-54`, `store/queries.py:56-82`).** Let $\mathcal{F}$ be all seen files, $\mathcal{I}_{\text{vendor}} = \{\texttt{IGNORED\_GITIGNORE}, \texttt{IGNORED\_GENERATED}, \texttt{IGNORED\_LOCKFILE}, \texttt{IGNORED\_BINARY\_EXT}, \texttt{LANGUAGE\_FILTERED}\}$, and $\mathcal{F}_{\text{code}} = \{f \in \mathcal{F} : \text{tier}(f) \ge 1 \land \text{reason}(f) \notin \mathcal{I}_{\text{vendor}}\}$:

$$\text{coverage\_all} = \frac{|\{f \in \mathcal{F} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}|} \tag{2}$$

$$\text{coverage\_code} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}_{\text{code}}|} \tag{3}$$

$$\text{clean\_parse\_rate} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) = \texttt{parsed}\}|}{|\mathcal{F}_{\text{code}}|} \tag{4}$$

- **Equations (2)–(4) — Coverage and Clean-Parse Metrics.** *Implementation:* `src/repolens/metrics/report.py::compute_coverages` (`lines 21-54`) and `src/repolens/store/queries.py` (`lines 56-82`). *Defaults:* Returns `0.0` if $|\mathcal{F}| = 0$ in Eq. (2) and `1.0` if $|\mathcal{F}_{\text{code}}| = 0$ in Eqs. (3)–(4), rounded to 4 decimals. All 16 diagnostic reason codes across `ingest`, `parse`, `graph`, and `resolve` are cataloged in Appendix F.

---

## 3.4 Parsing, Python Enrichment, Macro Retry, and `SourceReader`

**Tree-sitter Extraction (`src/repolens/adapters/`).** Each Tier-1 language defines declarative S-expression queries in `src/repolens/adapters/queries/<lang>.scm` (with `tsx.scm` for `.tsx` files) capturing classes/structs/interfaces/enums, functions/methods/constructors/assigned arrows, import/include statements, and call/new expressions.

**Python Dual-Parser Strategy (`adapters/python_adapter.py:69-96, 294-379`, `D-1-06`).** `tree-sitter-python` serves as the primary parser because it recovers partial CSTs around syntax errors. In parallel, stdlib `ast.parse(content)` builds an enrichment map keyed by `(node.lineno, node.col_offset)` traversing statement containers (`body`, `orelse`, `finalbody`, `handlers`, `cases`) to attach exact `decorators` (`ast.unparse`), `docstring` (`ast.get_docstring(..., clean=False)`), and `bases`. If `ast.parse` raises `SyntaxError`, the adapter falls back cleanly to tree-sitter-only docstrings/bases (`_ts_python_docstring`, `_ts_python_bases`), sets `ParseStatus.PARTIAL`, and emits `SYNTAX_ERROR_PARTIAL`.

**C/C++ Macro-Neutralised Retry (`adapters/c_cpp_adapter.py:30-185`, `D-2-02`).** When `root.has_error` is `True` and `enable_macro_retry=True`, `neutralise_macros_preserve_offsets` decodes `raw_bytes` using 1:1 `"latin-1"` byte mapping and applies four equal-length, newline-preserving transformations:
1. Unwrap return-type macro wrappers matching `\b(CJSON_PUBLIC)\s*\(([^()\n]*)\)` by replacing the macro name and outer parentheses with ASCII spaces while leaving the inner return type at its exact original byte offset.
2. Blank known attribute/export/warning macro calls (`DOCTEST_*`, `FMT_ENABLE_IF`, `__declspec`, `__attribute__`) with equal-length ASCII spaces.
3. Blank word-boundary tokens in `BUILTIN_MACRO_TOKENS | extra_macros` with equal-length ASCII spaces.
4. Blank standalone ALL-CAPS macro lines (`^[ \t]*([A-Z][A-Z0-9_]{3,}(?:\([^()\n]*\))?)[ \t]*$`, excluding `TRUE`, `FALSE`, `NULL`, `EOF`) while preserving leading indentation.

Because every byte is replaced 1-for-1 (and `\n` is never altered), every `start_line`, `start_col`, `start_byte`, and `end_byte` coordinate in the retried CST remains exact in the untouched original file bytes. The retry tree is adopted **only** if at least one replacement occurred and `_count_ts_errors(retry_tree.root_node) < _count_ts_errors(root)` (counting `ERROR` and `MISSING` nodes), emitting `MACRO_NEUTRALISED_REPARSE` (`info`).

**Coordinate Semantics and `SourceReader` (`ingest/source_reader.py:11-72`, `D-1-03`).** Line numbers (`start_line`, `end_line`) are 1-based; column offsets (`start_col`, `end_col`) are 0-based *byte offsets within the line* (matching `tree-sitter` native `Point.column`); file ranges (`start_byte`, `end_byte`) are 0-based *file byte offsets*. `SourceReader.read_text` re-reads raw bytes from disk, verifies `sha256(raw_bytes) == file.content_hash` (raising `SourceIntegrityError` on mismatch), slices `[start_byte:end_byte]`, and decodes with `file.encoding`.

---

## 3.5 Graph IR Formal Definition, Deterministic IDs, and Schema Evolution

**Definition (Graph IR).** RepoLens represents a codebase snapshot as a typed, attributed, directed multigraph:

$$G = (V, E, \kappa_V, \kappa_E, \sigma, \pi) \tag{5}$$

- **Equation (5) — Graph IR Tuple.** *Terms:*
  - $V$ is the finite set of nodes (`NodeRecord`), partitioned by $\kappa_V : V \to \{\texttt{repository}, \texttt{directory}, \texttt{file}, \texttt{module}, \texttt{class}, \texttt{function}, \texttt{external}\}$.
  - $E \subseteq V \times (V \cup \{\bot\}) \times \Sigma_{\text{site}}$ is the finite set of directed edges (`EdgeRecord`), partitioned by $\kappa_E : E \to \{\texttt{contains}, \texttt{imports}, \texttt{calls}, \texttt{inherits}, \texttt{implements}, \texttt{references}, \texttt{tests}\}$. Every edge has non-null `src` $\in V$ (module-level imports and calls attach to the file's `module` node, `D-1-04`).
  - $\sigma : E \to \{\texttt{resolved}, \texttt{ambiguous}, \texttt{unresolved}, \texttt{dynamic}\}$ assigns resolution status, subject to the SQLite endpoint invariant: $\sigma(e) = \texttt{resolved} \implies \text{dst}(e) \in V$ (non-null), and $\text{dst}(e) = \bot \implies \sigma(e) \in \{\texttt{ambiguous}, \texttt{unresolved}, \texttt{dynamic}\}$ (external imports point to an `EXTERNAL` node while keeping $\sigma(e) = \texttt{unresolved}$).
  - $\pi$ maps nodes, edges, files, and diagnostics to attributes (`signature`, `docstring`, `visibility`, `is_test`, `raw_kind`, `call_site`, `candidates`, `method`, `reason`, `confidence`, `function_metrics`).

**Deterministic ID & Hash Equations (`src/repolens/graph/ids.py:16-170`, `D-1-02`, `D-1-07`).** Let $H_{32}(p, x_1, \dots, x_m)$ denote the 32-hex-character (128-bit) SHA-256 prefix over length-prefixed UTF-8 segments (`ids.py:16-23`, *not* `\x00`-delimited as erroneously phrased in `docs/ARCHITECTURE.md:261`):

$$H_{32}(p, x_1, \dots, x_m) = \text{SHA256}\!\left(\big\|_{j=0}^{m} \text{ASCII}(\lvert \text{utf8}(x_j) \rvert) \parallel \text{``:''} \parallel \text{utf8}(x_j)\right)_{[0:32]}, \quad x_0 = p \tag{6}$$

$$\text{id}_{\text{node}}(v) = H_{32}(\texttt{"node"}, \text{path}(v), \kappa_V(v), \text{qname}(v), \text{str}(\text{ordinal}(v))) \tag{7}$$

$$\text{id}_{\text{ext}}(v) = H_{32}(\texttt{"external"}, \text{lang}(v), \text{qname}(v)) \tag{8}$$

$$\text{id}_{\text{edge}}(e) = H_{32}(\texttt{"edge"}, \text{src}(e), \kappa_E(e), \text{fid}(e), \text{sline}(e), \text{scol}(e), \text{tname}(e), \text{str}(\text{ord}(e))) \tag{9}$$

$$\text{graph\_hash}(G) = \text{SHA256}_{64}\!\left(\big\|_{v \in \text{sort}(V)} \text{json}(v) \parallel \text{``\textbackslash n''} \;\parallel\; \big\|_{e \in \text{sort}(E)} \text{json}(e) \parallel \text{``\textbackslash n''}\right) \tag{10}$$

$$\text{id}_{\text{snap}}(S) = H_{32}(\texttt{"snapshot"}, \text{input\_kind}, \text{root\_name}, \text{git\_commit} \lor \texttt{""}, \text{graph\_hash}(G)) \tag{11}$$

- **Equations (6)–(11) — Content-Addressed Identity System.** *Terms:* `fid(e)` is `call_site.file_id or ""`, `sline(e)` and `scol(e)` use `str(x) if x is not None else "-1"` (preserving valid `0`-based columns, `ids.py:66-67`), `tname(e)` is `target_name or ""`. *Crucial invariant (`D-1-02`):* $\text{id}_{\text{edge}}(e)$ intentionally **excludes** `dst`, `status`, `candidates`, and `provenance` so Phase-2 providers can upgrade edges in place without changing Edge IDs. Similarly, $\text{graph\_hash}(G)$ and $\text{id}_{\text{snap}}(S)$ **exclude** `root_path` and `created_at` so identical checkouts across machines produce identical IDs. *Implementation:* `src/repolens/graph/ids.py::make_node_id`, `make_external_node_id`, `make_edge_id`, `compute_graph_hash`, `make_snapshot_id`.

**SQLite Schema v1–v3 (`src/repolens/store/schema.py`, `migrations.py`).** Every connection enforces WAL concurrency and foreign keys (`PRAGMA journal_mode=WAL; synchronous=NORMAL; foreign_keys=ON; temp_store=MEMORY; cache_size=-64000;`).
- **Schema v1 (`v1_initial`):** `schema_migrations`, `snapshots`, `files`, `nodes`, `edges`, `diagnostics` (CHECK `stage IN ('ingest','parse','graph','store','resolve')`), `run_reports`, plus 9 B-tree indexes.
- **Schema v2 (`v2_phase2_resolutions_metrics`):** Adds `method, reason, candidate_count, provider` to `edges`; creates `edge_resolutions` (`PRIMARY KEY (snapshot_id, edge_id, provider)`) and `function_metrics` (`PRIMARY KEY (snapshot_id, node_id)`) plus 3 indexes (`idx_edge_resolutions_provider`, `idx_edge_resolutions_method`, `idx_function_metrics_cyc`).
- **Schema v3 (`v3_phase3_retrieval_and_features`):** Adds `retrieval_caches`, `edge_views` (`view_kind IN ('degraded','shuffled')`), and `feature_runs` plus 2 indexes without mutating historical Phase 1–2 snapshots. Phase 6/7 user progress and caches live in a separate `learn.db` (Schema v2, `learn/store.py`, `D-7-05`) so `repolens.db` Schema v3 remains untouched.

---

## 3.6 Static Resolution Framework (`src/repolens/resolve/`)

**Providers & Provenance (`registry.py`, `base.py`, `naive_provider.py`, `pycg_wrapper.py`).** `ProviderRegistry` supports three providers executing in topological `depends_on` order:
1. `native` (`NativeResolutionProvider`, all 7 Tier-1 languages): full intra-file binding + import/package/header + MRO/CHA + receiver inference + extras (`IMPLEMENTS`, `REFERENCES`, `TESTS`).
2. `naive_name` (`NaiveNameProvider`, all 7 languages): strips module/namespace prefixes (`raw.rsplit(".", 1)[-1].rsplit("::", 1)[-1]`) and matches `global_funcs_by_lang_name[(lang, simple)]`: $1 \to \texttt{resolved}$; $2\text{--}10 \to \texttt{ambiguous}$; $0$ or $>10 \to \texttt{unresolved}$ (`NO_CANDIDATE`, `rank_info={"overflow": len > 10}`). Always records `method="naive_name"`, `confidence=LOW`.
3. `pycg` (`PyCGProvider`, Python only, `.eval_venvs/pycg` with `PyCG` case-shim `D-2-08`): runs PyCG on `.py` files, normalizes dotted names (stripping `src.`/`lib.`/`.__init__`), matches `(edge.src, node.name == raw_tgt)`: $1 \to \texttt{resolved}$ (`external_tool`, `MEDIUM`); $>1 \to \texttt{ambiguous}$ (`LOW`, capped at 10).

All providers write to `edge_resolutions`; only the primary provider (`native` if selected, else `provider_names[0]`) updates `edges` and recomputes `graph_hash`. Method-to-confidence mappings (`enums.py:120-137`, noting code override `TESTS_BY_NAME -> LOW` at `native_provider.py:1585`) and reason codes (`UnresolvedReason`, `DynamicReason`) are detailed in Appendices E and F.

**Scope/Binding Extraction & Project Configs (`bindings.py`, `project_config.py`).** `extract_file_bindings` collects `CLASS`/`FUNCTION` byte spans sorted by `(start_byte, -end_byte)` and resolves nested scopes in $O(\log S)$ via `bisect_right` (`_enclosing_scope`, `bindings.py:133-146`), extracting import bindings, variable/field/parameter/return types, constructor assignments, 1-hop variable aliases, C/C++ function-pointer variables, dynamic call sites, callback/decorator references, and C/C++ test macro spans (`TEST`, `TEST_F`, `TEST_CASE`, `SCENARIO`). `ProjectConfigs` (`project_config.py`) parses relaxed JSON (stripping comments and trailing commas) from `tsconfig.json` (recursive relative `extends`, `baseUrl`, `paths` wildcard mapping), `package.json` `workspaces` (resolving `types -> typings -> module -> main -> exports["."] -> index.*`), and `compile_commands.json` (`-I` and `-isystem` include paths).

**Inheritance Linearization & CHA (`symbol_table.py:137-250`).** For Python classes, `compute_mro` computes **C3 linearization**:

$$L[C] = [C] + \text{merge}\!\left(L[P_1], L[P_2], \dots, L[P_n], [P_1, P_2, \dots, P_n]\right) \tag{12}$$

- **Equation (12) — C3 Method Resolution Order.** *Terms:* $P_1, \dots, P_n$ are direct bases in declaration order; `merge` selects at each step the head of the earliest list that does not appear in the tail (`other[1:]`) of any remaining list, falling back to cycle-safe pre-order DFS (`_dfs_mro`) if an inconsistent hierarchy or cycle occurs. For Java, JS, TS, C++, and Go, `_dfs_mro` traverses `direct_parents` then `impl_parents`.
- **Class Hierarchy Analysis (CHA):** For interface/abstract receivers or classes with subclasses, `get_subtypes(C)` runs BFS over `direct_children | impl_children`, and `lookup_cha_methods(C, m)` returns the candidate set:

$$\mathcal{C}_{\text{CHA}}(C, m) = \bigcup_{C' \in \{C\} \cup \text{BFS}_{\text{sub}}(C)} \text{members}(C', m) \tag{13}$$

**Per-Language Import Resolution (`graph/imports.py`, `native_provider.py`).**
- *Python:* Relative `level` walks up `max(0, level - 1)` directories, probing `.py`, `.pyi`, `/__init__.py`; non-relative searches `""` and `"src"` prefixes with parent-package fallback for `from pkg.mod import sub`.
- *JS/TS:* Relative specs strip `.js/.jsx/.mjs/.cjs` to probe `.ts/.tsx/.mts/.cts/.js/.jsx` and `/index.*`; non-relative aliases check `package.json` workspaces, `tsconfig.json` `paths`, and `baseUrl`.
- *Java:* Package suffix `java_by_pkg_dir` (for `pkg.*` $\to$ `AMBIGUOUS` if $>1$ file) and `a/b/C.java` suffix match (`static` member imports fall back to enclosing class file).
- *Go:* Reads root `go.mod` `module <path>`, maps package directory to all non-`_test.go` `.go` files (`AMBIGUOUS` when multi-file package, recorded in `go_pkg_imports_by_file` so `pkg.Sym` still resolves in Pass 2).
- *C/C++:* Quoted `#include "..."` checks `[src_dir/spec, spec, include/spec, src/spec]`; Phase 2 applies `compile_commands.json` `-I`/`-isystem` directories (`HIGH` confidence) and non-ambiguous non-stdlib header basename fallback (`MEDIUM` confidence).

**Exact Call-Resolution Order (`native_provider.py:501-842`).**

```text
Algorithm 1: Native Call-Site Resolution (resolve_call_edge)
Input:  CALLS edge e, FileBindings fb, SymbolTable T, ProjectConfigs cfg, options
Output: EdgeResolutionRecord(dst, status, method, reason, candidates, confidence)
 1: if (e.line, e.col) in fb.dynamic_calls then
 2:   return (None, DYNAMIC, local_binding, fb.dynamic_calls[(e.line, e.col)], HIGH)
 3: arity <- infer_call_arity(e) if lang in {java, cpp} else None
 4: if callee is super().m or super.m then resolve via T.compute_mro(cls)[1:] -> INHERITED_MEMBER
 5: callee <- fb.var_aliases.get((scope, callee), fb.var_aliases.get(("", callee), callee))
 6: if lang in {c, cpp} and ALL_CAPS_RE.match(callee) then
 7:   return (None, UNRESOLVED, raw_unresolved, MACRO, LOW)
 8: sep <- "->" if (lang in {c,cpp} and "->" in callee) else ("::" if (lang=="cpp" and "::" in callee) else ".")
 9: if sep not in callee then                           // Bare / free call
10:   try: (2a) nested function in enclosing FUNCTION    -> LOCAL_BINDING (HIGH)
11:        (2b) implicit `this` method (java/cpp) + arity -> SELF_THIS_MEMBER / INHERITED_MEMBER
12:        (2c) same-module symbol (class -> __init__)   -> LOCAL_BINDING / CONSTRUCTOR (HIGH)
13:        (2d) imported binding (+ TS alias / Go pkg)   -> IMPORT_BINDING / CONSTRUCTOR (HIGH)
14:        (2e) same package (Go/Java) or header/same-stem (C/C++) -> SAME_PACKAGE / SAME_HEADER_DECL (MED)
15:        (2f) builtin symbol -> UNRESOLVED(BUILTIN_OR_STDLIB); external import -> UNRESOLVED(EXTERNAL_PACKAGE)
16: else                                                 // Qualified / receiver call: recv <sep> member
17:   try: (3a) self/cls/this/this-> or Go receiver var -> SELF_THIS_MEMBER / INHERITED_MEMBER (HIGH/MED)
18:        (3b) same-module Class.m, Go pkg.Sym, imported mod.fn or Cls.m -> QUALIFIED_NAME / IMPORT_BINDING (HIGH)
19:        (3c) receiver type inference (var/field/return/NewX) + MRO/Go-embed/CHA -> LOCAL/INHERITED (HIGH/MED)
20:        (3d) builtin or external/stdlib receiver -> UNRESOLVED(BUILTIN_OR_STDLIB | EXTERNAL_PACKAGE)
21: if options.fallback_name_match != "off" then         // Global fallback on simple name + arity filter
22:   cands <- filter_by_arity(T.global_by_lang_name[(lang, simple)], arity)
23:   if |cands| == 1 then return (cands[0], RESOLVED, global_unique_name, LOW)
24:   if |cands| > 1  then return (None, AMBIGUOUS, global_unique_name, cands[:10], |cands|, LOW)
25: return (None, UNRESOLVED, raw_unresolved, TEMPLATE_OR_GENERIC | PARSE_PARTIAL | NO_CANDIDATE, LOW)
```

*Complexity of Algorithm 1:* Let $N_{\text{nodes}} = |V|$ and $E_{\text{calls}} = |E_{\text{calls}}|$. Symbol table construction takes $O(N_{\text{nodes}})$ time and space; binding extraction takes $O(\sum_f |AST_f| \log S_f)$ via `bisect_right`; each call site resolves in $O(1)$ hash lookups plus bounded $O(|\text{MRO}|)$ or $O(|\mathcal{C}_{\text{CHA}}|)$ checks, giving $O(N_{\text{nodes}} + E_{\text{calls}} \cdot \bar{d}_{\text{hier}})$ overall time.

**Dynamic Constructs, Ambiguity Cap, Extras (`native_provider.py:1157-1586`).** Dynamic call tagging (`bindings.py`) detects: Python `getattr`/`setattr`/`delattr`/`hasattr` (`REFLECTION`), `eval`/`exec`/`compile` (`EVAL_OR_EXEC`), `__import__`/`importlib.import_module` (`DYNAMIC_IMPORT`), `globals`/`locals` (`FUNCTION_POINTER_OR_CALLBACK`); JS/TS `eval`/`Function` (`EVAL_OR_EXEC`), dynamic `import()` or non-literal `require()` (`DYNAMIC_IMPORT`), `.bind`/`.call`/`.apply` (`THIS_REBINDING`), `subscript_expression` calls (`FUNCTION_POINTER_OR_CALLBACK`); Java `Class.forName`/`MethodHandles.lookup`/`.invoke`/`.getMethod`/`.getDeclaredMethod` (`REFLECTION`); Go `reflect.*` (`REFLECTION`); C/C++ parenthesized/function-pointer calls (`FUNCTION_POINTER_OR_CALLBACK`). Candidate lists are capped at `_MAX_AMBIGUOUS = 10`.
- **Go Structural `IMPLEMENTS`:** For Go interfaces $I$ (excluding empty `interface{}`/`any`) and structs $S$ (incorporating 1-level embedded structs), `native_provider.py:1157-1257` computes method-signature sets $\mathcal{M}(X) = \{(\text{name}(m), \text{arity}(m))\}$ and emits `IMPLEMENTS` (`structural_method_set`, `MEDIUM`) whenever $\mathcal{M}(I) \subseteq \mathcal{M}(S)$, capped at `_MAX_STRUCTURAL_IMPL = 500` (`STRUCTURAL_IMPL_CAPPED`). *(Discrepancy noted: TS structural `IMPLEMENTS` is described in `docs/LANGUAGE_SUPPORT.md:78` but not implemented in `_emit_structural_implements`.)*
- **`REFERENCES`:** Resolves Python decorators, Python callback arguments, and JS/TS callback arguments (`_MAX_REFS_PER_FILE = 500`).
- **Static `TESTS`:** Links test functions (and C/C++ `test_macro` spans) strictly to non-test production nodes (`never test -> test`) via three methods: (1) `tests_by_call` (`HIGH`), (2) `tests_by_import` (`MEDIUM`, `[:20]` test functions per file), and (3) `tests_by_name` (`LOW` in `native_provider.py:1585`, stripping `test_`/`_test`/`.test`/`.spec`/`tests`/`test`). Per-language `resolution_depth` and fixture pass rates (`83.8%`–`100.0%`) appear in Appendix D.

---

## 3.7 Function Metrics and Complexity (`src/repolens/metrics/`)

For each Tier-1 `NodeKind.FUNCTION` node $f$, `compute_function_metrics` (`src/repolens/metrics/complexity.py:130-240`) evaluates McCabe cyclomatic complexity from declarative AST rules in `src/repolens/metrics/decision_points.yaml`:

$$M(f) = 1 + \sum_{k \in \mathcal{D}_{\text{lang}}} c_k(f) \qquad \left(\text{cf. CFG reference } M = E_{\text{cfg}} - N_{\text{cfg}} + 2P\right) \tag{14}$$

- **Equation (14) — AST Cyclomatic Complexity.** *Terms:* $\mathcal{D}_{\text{lang}}$ is the union of `branch_nodes`, `ternary_nodes`, `comprehension_if_nodes`, and `boolean_ops` for the file's language; $c_k(f)$ is the count of matching AST nodes inside $f$'s byte span excluding subtrees rooted at nested `lambda_boundary_nodes`. *Implementation:* `src/repolens/metrics/complexity.py::compute_function_metrics` (`lines 157-196`).

**TABLE 12.** Declarative Decision-Point and Boundary Rules (`src/repolens/metrics/decision_points.yaml`).

| Language | `branch_nodes` | `ternary` / `comp_if` | `boolean_ops` | `lambda_boundary_nodes` (Stop Rule) |
|---|---|---|---|---|
| **Python** | `if_statement`, `elif_clause`, `for_statement`, `while_statement`, `except_clause`, `match_statement`, `case_clause` | `conditional_expression`, `if_clause` | `and`, `or` | `lambda`, `function_definition` |
| **JavaScript / TS** | `if_statement`, `for_statement`, `for_in_statement`, `while_statement`, `do_statement`, `switch_case`, `catch_clause` | `ternary_expression` | `&&`, `\|\|` | `arrow_function`, `function_expression`, `function_declaration` |
| **Java** | `if_statement`, `for_statement`, `enhanced_for_statement`, `while_statement`, `do_statement`, `switch_block_statement_group`, `switch_rule`, `catch_clause` | `ternary_expression` | `&&`, `\|\|` | `lambda_expression`, `method_declaration` |
| **Go** | `if_statement`, `for_statement`, `expression_case`, `type_case`, `communication_case` | `—` | `&&`, `\|\|` | `func_literal`, `function_declaration` |
| **C** | `if_statement`, `for_statement`, `while_statement`, `do_statement`, `case_statement` (non-`default`) | `conditional_expression` | `&&`, `\|\|` | `function_definition` |
| **C++** | `if_statement`, `for_statement`, `for_range_loop`, `while_statement`, `do_statement`, `case_statement` (non-`default`), `catch_clause` | `conditional_expression` | `&&`, `\|\|` | `lambda_expression`, `function_definition` |

Notice the boundary rule (`complexity.py:157-158`): when traversal encounters a `lambda_boundary_nodes` child distinct from `fn_node`, recursion stops immediately so inner functions and inline lambdas do not inflate enclosing $M(f)$. Additionally, C/C++ `default:` (`case_statement` without a `value` child) and JS/TS `switch_default` and optional chaining (`?.`) are excluded (`complexity.py:168-175`, `decision_points.yaml:4`). The same traversal records `max_nesting` (maximum depth of `nesting_nodes`), `branch_count`, `return_count`, `call_count`, and `param_count` (comma-splitting signature at depth 0 of `()<>[]{}`, stripping leading `self`/`cls` in Python).

---

## 3.8 Graph Perturbation: Edge Degradation and Degree-Preserving Rewiring

To test counterfactual graph sensitivity (`E2`, `E3`, `E4`) without mutating immutable Phase 1–2 snapshots, RepoLens provides composable read-only SQLite views and in-memory filters (`src/repolens/store/degrade.py`, `src/repolens/store/views.py`).

**Edge Degradation (`degrade.py:18-131`).** `select_surviving_edge_ids(edges, drop, seed, mode)` always retains `EdgeKind.CONTAINS`, groups non-`CONTAINS` edges according to `mode` $\in \{\texttt{random}, \texttt{by\_kind}, \texttt{by\_status}\}$, sorts each group by `e.id`, shuffles deterministically using `SHA-256(f"{seed}:{mode}:{len(group)}")[:8]`, and keeps $\max(0, \text{round}(|g| \cdot (1 - \text{drop})))$ edges. Persisted via table `degraded_{out_view}` and SQLite view `{out_view}` (`default = "degraded_edges"`).

**Maslov–Sneppen Degree-Preserving Rewiring (`views.py:22-151`, `D-3-03`, `D-5-07`).** `shuffle_edges_in_memory(edges, seed)` partitions resolved/targeted non-`CONTAINS` edges (`e.dst is not None`) by `EdgeKind` in sorted `e.id` order. Within each kind having $n \ge 2$ edges and $\ge 2$ distinct sources and targets, it executes $5n$ candidate swaps seeded by `SHA-256(f"shuffle:{seed}:{kind}:{n}")[:8]`:

```text
Algorithm 2: Degree-Preserving Maslov-Sneppen Edge Rewiring (shuffle_edges_in_memory)
Input:  Edges E, integer seed
Output: Rewired edge list preserving exact per-(node, kind) in-degree and out-degree
 1: retain all CONTAINS edges and all edges with dst == None unchanged
 2: for each EdgeKind k in sorted non-CONTAINS groups do
 3:   pairs <- [(e.src, e.dst) for e in sorted_group(k)] ; n <- |pairs|
 4:   if n < 2 or |{u for u,_ in pairs}| < 2 or |{v for _,v in pairs}| < 2 then continue
 5:   rng <- Random(int_from_sha256(f"shuffle:{seed}:{k.value}:{n}"[:8]))
 6:   for step = 1 to 5 * n do
 7:     i, j <- rng.randrange(n), rng.randrange(n)
 8:     if i == j then continue
 9:     (u1, v1) <- pairs[i] ; (u2, v2) <- pairs[j]
10:     if u1 in (u2, v2) or v1 in (u2, v2) then continue   // Prevents self-loops & identity swaps
11:     pairs[i] <- (u1, v2) ; pairs[j] <- (u2, v1)
```

*Degree-preservation proof sketch:* Replacing $(u_1, v_1), (u_2, v_2)$ with $(u_1, v_2), (u_2, v_1)$ leaves $\text{deg}^+_k(u_1), \text{deg}^+_k(u_2), \text{deg}^-_k(v_1), \text{deg}^-_k(v_2)$ invariant for every node and kind $k$; line 10 guarantees $u_1 \neq v_2$ and $u_2 \neq v_1$ (zero added self-loops) and $u_1 \neq u_2, v_1 \neq v_2$ (no vacuous identity swaps). *Time/space complexity:* $O(|E| \log |E|)$ for deterministic sorting plus $O(|E|)$ swap steps and $O(|E|)$ memory.

*Honest note on earlier no-op bug and fix (`D-5-07`):* Prior to independent audit remediation `D-5-07`, line 10 read `if u1 in (u2, v2) or v1 in (u2, v1): continue`, which evaluated `v1 in (u2, v1)` as `True` on every iteration and yielded `rewired = 0` while degree-equality unit tests passed vacuously. Fixing the predicate to `v1 in (u2, v2)` and adding `assert rewired_count > 0` (`tests/unit/test_views_v3.py`) restored genuine rewiring across all 7 languages: `click` `93.6%`, `chi` `94.8%`, `jansson` `96.2%`, `express` `48.3%`, `hono` `98.1%`, `gson` `97.7%`, and `doctest` `94.3%` non-`CONTAINS` edges rewired with `in_deg_ok = True`, `out_deg_ok = True`, and `self_loops_added = 0` `[src: results/audit/RESOLUTION_OF_OD1-4.md]`. All Phase 3 `shuffled` matrices and Phase 4 synthetic controls were regenerated post-fix (`O25`).

---

## 3.9 Parallelism, Incremental Caching, and Instrumentation

**Parallel Parse Pool (`pipeline.py:40, 67-74, 185-258`, `D-2-06`).** Under `--jobs auto`, `AUTO_PARALLEL_MIN_FILES = 300` keeps parsing single-process below 300 parseable files (avoiding Windows `ProcessPoolExecutor` spawn overhead of ~1.4 s observed on `chi`, `click`, and `doctest`) and spawns `min(4, os.cpu_count() or 1)` worker processes at $\ge 300$ files (`chunksize=8`). Regardless of worker count, `build_graph` iterates `sorted(updated_files, key=lambda x: x.repo_rel_path)` and sorts all per-file facts, nodes, edges, and diagnostics, guaranteeing identical `graph_hash` across `--jobs` $\in \{1, 2, 4, 8\}$ (`results/phase2/raw/f1_jobs_scaling.csv`).

**Incremental `ParseCache` (`store/parse_cache.py:24-151`, `D-2-13`).** When `--incremental` is set, `ParseCache` stores JSON-serialized `ExtractedFacts` (`facts_json`, *not* pickle as stated in `docs/ARCHITECTURE.md:380`) in `<out>/cache.db` keyed by the 32-hex SHA-256 of 6 `|`-delimited fields:

$$\text{cache\_key}(f) = \text{SHA256}\!\left(\text{path}(f) \mid \text{content\_hash}(f) \mid \text{ext\_name} \mid \text{ext\_ver} \mid \text{query\_hash}(\text{lang}) \mid \text{schema\_ver}\right)_{[0:32]} \tag{15}$$

- **Equation (15) — ParseCache Key.** *Implementation:* `src/repolens/store/parse_cache.py::make_parse_cache_key` (`lines 59-78`). *Correctness condition:* Because `query_hash` hashes the exact `.scm` bytes (`[:16]`) and `content_hash` hashes exact raw file bytes, a cache hit is sound whenever the adapter grammar, schema, and file bytes are unchanged (`--store-docstrings` and `--no-store-signatures` toggles are applied post-hit in `pipeline.py:176`). Across 20 git commits on `click`, `chi`, and `doctest`, every incremental run yielded bit-identical `graph_hash` (`all_graph_hashes_identical = True`, `eval_incremental.json`).


---

## 3.10 Retrieval Systems and Code-Aware Tokenization (`src/repolens/retrieve/`)

While the offline Graph IR (`GraphIR`) captures structural definitions and relationships, natural-language queries and identifier-based lookups must bridge surface text and typed graph topology. RepoLens implements a deterministic retrieval subsystem (`src/repolens/retrieve/`) spanning code-aware tokenization, six unsupervised lexical/graph baselines (`B0`, `B1`, `B2`, `B3`, `B4`, `B4a`), and one offline dense embedding baseline (`B5`).

### Deterministic Code-Aware Tokenization and Universe Definition

The retrieval universe $\mathcal{D}(R)$ (`build_retrieval_universe`, `src/repolens/retrieve/universe.py`) consists exclusively of `NodeRecord` entries with $\kappa_V(v) = \texttt{function}$. Each document $d \in \mathcal{D}(R)$ receives a deterministic external identifier:

$$\text{doc\_id}(v) = \text{repo} \mathbin{\|} \text{``@''} \mathbin{\|} \text{repo\_rel\_path} \mathbin{\|} \text{``:''} \mathbin{\|} \text{name}(v) \mathbin{\|} \text{``:''} \mathbin{\|} \text{start\_line}(v) \tag{16}$$

where `doc_id` binds text fields (`identifier_text`, `docstring`, `repo_rel_path`, `body`) directly to the underlying node `node_id` (`NodeRecord.id`).

Tokenization (`tokenize_code_text`, `src/repolens/retrieve/tokenizer.py`, `_TOKENIZER_VERSION = "1.0.0"`) transforms raw strings deterministically without external NLP runtimes:
1. **Chunking and subtoken splitting:** `_WORD_CHUNK_RE` (`[A-Za-z0-9_]+`) extracts alphanumeric runs; snake/kebab delimiters split via `_`, and `_SUBTOKEN_RE` (`[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+`) decomposes `camelCase`, `PascalCase`, acronym boundaries (e.g., `HTTPServer` $\rightarrow$ `http`, `server`), and numeric spans.
2. **Case folding and stop-list filtering:** Tokens are lowercased and filtered against three frozen lists in `src/repolens/retrieve/stoplists.json` (`english`, `query_stop` for question words when `is_query=True`, and per-language/union keyword lists).
3. **Pure-Python Porter stemming:** `porter_stem` executes steps 1a–5b on alphabetic tokens of length $\ge 3$. Cache invalidation keys on `get_tokenizer_hash()` $= \text{SHA-256}(\text{"1.0.0"}:\text{SHA-256}(\text{stoplists.json}))_{[:16]}$.

Separately, `extract_exact_identifiers` retains unsplit alphanumeric identifiers matching `_EXACT_IDENT_RE` (`[A-Za-z_][A-Za-z0-9_]*`) in lowercase for exact matching.

### Lexical Baselines (`B0`, `B1`, `B2`) and Fielded Scoring

Let $N = |\mathcal{D}(R)|$ denote the function universe cardinality and $\text{df}(t)$ the document frequency of stem $t$. Across all BM25 variants (`src/repolens/retrieve/bm25.py`), RepoLens uses the non-negative Robertson–Spärck Jones IDF variant (`bm25.py:73, 357`):

$$\text{IDF}(t) = \ln\!\left(\frac{N - \text{df}(t) + 0.5}{\text{df}(t) + 0.5} + 1.0\right) \tag{17}$$

and a sublinear query term-frequency factor $w_q(t) = 1.0 + \ln(1 + (\text{qtf}(t) - 1))$ when $\text{qtf}(t) > 1$ (and $1.0$ otherwise).

**Baseline `B0` (`score_b0_exact`, Exact Symbol / Identifier / Regex Match):** Matches stripped lowercase query string $q_{\text{low}}$ and exact query identifiers $T_{\text{ex}}(q)$ (`len >= 2`) against `doc.name`, `doc.qualified_name`, `doc_exact_idents`, and `doc.body` using fixed additive tiers: $+100.0$ for exact match on `name` or `qualified_name`, $+40.0$ for substring in `qualified_name`, $+30.0$ for substring in `name`, $+25.0$ per exact query identifier matching `name` or `qualified_name`, $+5.0$ per identifier overlap with `doc_exact_idents`, $+1.5$ per body substring hit if prior identifier checks were zero, or $+1.0$ for an escaped literal regex match in `doc.body` when $T_{\text{ex}}(q) = \emptyset$ (`score_b0_exact` in `bm25.py`).

**Baseline `B1` (`score_b1_bm25`, Unfielded Flat BM25):** Flattens all four document fields (`identifier`, `docstring`, `filepath`, `body`) into a bag of stems of length $\text{dl}(d)$ with corpus average length $\overline{\text{dl}}$, scoring with frozen parameters $k_1 = 1.2$, $b = 0.75$:

$$S_{\text{B1}}(q, d) = \sum_{t \in q} \text{IDF}(t)\, w_q(t) \, \frac{\text{tf}(t, d)\,(k_1 + 1)}{\text{tf}(t, d) + k_1\left(1 - b + b\,\frac{\text{dl}(d)}{\overline{\text{dl}}}\right)} \tag{18}$$

**Baseline `B2` (`score_b2_bm25f`, Fielded BM25F):** Maintains separate inverted postings over four fields $\mathcal{F} = \{\text{identifier}, \text{docstring}, \text{filepath}, \text{body}\}$ with frozen field weights $w_f \in \{3.0, 2.0, 1.5, 1.0\}$ (`DEFAULT_FIELD_WEIGHTS`, `bm25.py:24-29`) and length-normalization parameters $b_f = 0.75$ for all $f \in \mathcal{F}$:

$$\widetilde{\text{tf}}(t, d) = \sum_{f \in \mathcal{F}} w_f \cdot \frac{\text{tf}_f(t, d)}{1 - b_f + b_f \, \frac{\text{dl}_f(d)}{\overline{\text{dl}}_f}} \tag{19}$$

Combined with $\text{df}_{\cup}(t) = |\bigcup_{f \in \mathcal{F}} \{d : \text{tf}_f(t,d) > 0\}|$ and $k_1 = 1.2$:

$$S_{\text{B2}}(q, d) = \sum_{t \in q : \text{df}_{\cup}(t) > 0} \text{IDF}_{\cup}(t)\, w_q(t)\, \frac{\widetilde{\text{tf}}(t, d)}{k_1 + \widetilde{\text{tf}}(t, d)} \tag{20}$$

where `RetrievalIndex.load_or_build` caches indices in `.idx.pkl.gz` keyed by `(graph_hash, tokenizer_hash)` (`bm25.py:161-193`), applying Windows extended-length path prefixing (`_win_long_path`, `\\?\`, `D-6-04`) when path length $\ge 240$ so long SHA-256 filenames never fail inside nested UI cache directories. *(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:49` lists an older nomenclature mapping `B0=ripgrep, B2=BM25_symbol, B3=BM25F, B4a=BM25F+TypedPageRank`; throughout all frozen `src/repolens/retrieve/systems.py` code, `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, and `B4a=aider_file_ppr`.)*

### Graph-Expanded and PageRank Retrieval (`B3`, `B4`, `B4a`)

`FunctionGraphAdj.build` (`src/repolens/retrieve/systems.py:55-203`) constructs an undirected weighted function graph adjacency $W^{\text{fn}} \in \mathbb{R}_{\ge 0}^{N \times N}$ over `GraphIR` edges excluding `CONTAINS`, weighting by edge kind (`DEFAULT_EDGE_WEIGHTS`, `systems.py:13-20`): `CALLS` $1.0$, `INHERITS` $0.8$, `IMPLEMENTS` $0.8$, `IMPORTS` $0.5$, `REFERENCES` $0.4$, `TESTS` $0.2$. Class-level `INHERITS` and `IMPLEMENTS` edges are projected onto pairs of same-named methods between subclass and superclass (`systems.py:167-176`). Note two code behaviors relative to earlier prose descriptions: (1) `FunctionGraphAdj` indexes all non-`CONTAINS` edges with both endpoints in $\mathcal{D}(R)$ (`dst` resolved; unresolved targets are absent, and no $1/c$ ambiguous splitting is applied in `FunctionGraphAdj.build`), and (2) `B3` adds a direct 1-hop neighbor average rather than a $\gamma^d$ multi-hop decay. Let $\tilde{S}_{\text{B2}}(q, d) = S_{\text{B2}}(q, d) / \max_{d'} S_{\text{B2}}(q, d')$ denote max-normalized `B2` scores (`0` if all zero).

**Baseline `B3` (`score_b3_1hop`, BM25F + 1-Hop Neighborhood Boost):** Taking the top-$100$ `B2` seeds $\mathcal{S}_{100}(q)$ sorted by $(-\tilde{S}_{\text{B2}}(q, u), \text{node\_id}(u))$, each candidate $v$ accumulates a weighted average of neighbor seed scores with frozen boost weight $\lambda = 0.25$ (`systems.py:316-342`):

$$S_{\text{B3}}(q, v) = \tilde{S}_{\text{B2}}(q, v) + \lambda \, \frac{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}\, \tilde{S}_{\text{B2}}(q, u)}{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}} \tag{21}$$

**Baseline `B4` (`score_b4_ppr`, BM25F + Typed Function Personalized PageRank):** Selects the top $k_{\text{seed}} = 20$ `B2` seeds (`systems.py:350`; *discrepancy note*: `paper/sections/05_retrieval_and_features.tex:7` describes top-10 seeds, whereas frozen `score_b4_ppr` sets `k_seed=20` while `G1`–`G3`/`G10` in feature extraction use top-10 seeds and `G12` matches `score_b4_ppr` with top-20 seeds). Normalizing $\tilde{S}_{\text{B2}}$ over the seed set yields personalization vector $p \in \Delta^{N-1}$. Let $d_u = \sum_v W^{\text{fn}}_{uv}$, $\mathcal{Z} = \{i : d_i \le 0\}$ be dangling nodes, and $\alpha = 0.85$. Power iteration (`_run_power_ppr`, `systems.py:264-295`, $T_{\max} = 40$, $\varepsilon = 10^{-7}$) updates:

$$r^{(t+1)}_v = \left(1 - \alpha + \alpha \sum_{i \in \mathcal{Z}} r^{(t)}_i\right) p_v + \alpha \sum_{u \notin \mathcal{Z} : (u,v) \in E} \frac{W^{\text{fn}}_{uv}}{d_u}\, r^{(t)}_u \tag{22}$$

stopping when $\|r^{(t+1)} - r^{(t)}\|_1 < 10^{-7}$. With max-normalized PPR score $\tilde{r}(v) = r_v / \max_{v'} r_{v'}$ and $\beta = 0.35$:

$$S_{\text{B4}}(q, v) = (1 - \beta)\, \tilde{S}_{\text{B2}}(q, v) + \beta\, \tilde{r}(v) \tag{23}$$

```text
Algorithm 3: Personalized PageRank Retrieval over Typed Function Graph (score_b4_ppr)
Input: RetrievalIndex index, FunctionGraphAdj adj, query_text q,
       k_seed=20, alpha=0.85, beta=0.35, max_iter=40, tol=1e-7
Output: Deterministic map scores: doc_idx -> float

1. raw_b2 <- index.score_b2_bm25f(q)
2. norm_b2 <- max_normalize(raw_b2)
3. top_seeds <- sort_desc_then_node_id(norm_b2)[:k_seed]
4. p <- normalize_seed_vector(top_seeds, len(index.docs))  // uniform if all 0
5. r <- copy(p)
6. dangling <- {i : adj.undir_deg_sum[i] <= 0}
7. For iter = 1 .. max_iter:
     dang_mass <- sum(r[i] for i in dangling)
     nxt <- [(1 - alpha + alpha * dang_mass) * p[i] for i in 0..N-1]
     For each u with adj.undir_deg_sum[u] > 0:
       If r[u] <= 1e-12: continue
       share <- alpha * r[u] / adj.undir_deg_sum[u]
       For (v, w) in adj.undir_adj[u]:
         nxt[v] <- nxt[v] + share * w
     diff <- sum(|nxt[i] - r[i]| for i in 0..N-1)
     r <- nxt
     If diff < tol: break
8. ppr_norm <- max_normalize(r)
9. Return {i : (1 - beta)*norm_b2[i] + beta*ppr_norm[i] > 0}
```

*Complexity of Algorithm 3:* $O(N \log k_{\text{seed}} + T_{\max}(N + |E_{\text{fn}}|))$ time and $O(N + |E_{\text{fn}}|)$ space, where $|E_{\text{fn}}|$ is the count of undirected function-graph adjacency entries (`systems.py:264-370`).

**Baseline `B4a` (`score_b4a_aider_file_ppr`, Aider-Style Cross-File PPR):** `FunctionGraphAdj` also aggregates all cross-file resolved non-`CONTAINS` edges onto a file-level weighted undirected graph $W^{\text{file}}$ (`systems.py:141-147`). For a query $q$, seed personalization $p^{\text{file}}_f \propto \sum_{u \in \text{top\_20\_B2}(q),\, \text{file}(u)=f} \tilde{S}_{\text{B2}}(q, u)$ drives `_run_power_ppr` on $W^{\text{file}}$ (`alpha=0.85, max_iter=40, tol=1e-7`). Resulting max-normalized file scores $\tilde{r}^{\text{file}}_{\text{file}(v)}$ project uniformly back onto all functions inside each file via $(1-\beta)\tilde{S}_{\text{B2}}(q,v) + \beta \tilde{r}^{\text{file}}_{\text{file}(v)}$ (`beta=0.35`, `systems.py:373-407`).

### Dense Offline Embedding Baseline (`B5`) and Model Selection Protocol

To avoid external API calls (`I2`), dense retrieval (`src/repolens/retrieve/dense.py`) executes strictly on CPU with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` (`local_files_only=True`). Each document $d$ is serialized into `_doc_text_for_dense(d)` by concatenating `repo_rel_path`, `qualified_name`, `docstring[:400]`, and `body[:500]`, prefixed with `"passage: "` when `"e5-"` appears in the model identifier (`dense.py:59-74`, after D-4-02 fix captured by cache suffix `:e5v2`); queries receive `"query: "`. `SentenceTransformer` runs with `device="cpu"`, `max_seq_length=256`, `batch_size=64`, and `normalize_embeddings=True` (applying model default mean pooling plus L2 unit-norm scaling). Cosine scores are $\mathbf{e}_d^\top \mathbf{e}_q$ filtered to $> 0.0$ (`dense.py:191-193`). Embeddings are cached on disk per `(graph_hash, model_slug)` in float32 `.emb.npy` mmap files.

Three CPU-feasible permissive models were screened (`O7` proxy protocol, `D-3-06`) over $484$ automatically constructed docstring lead-sentence proxy queries on `train`-split repositories with zero test leakage (`[src: results/phase3/dense_proxy_selection.json]`):

**TABLE 13.** Dense Model Screening on `484` `TRAIN` Docstring Proxy Queries (`[src: results/phase3/dense_proxy_selection.json]`).

| Model ID | Licence | Params | Proxy MRR@10 ($n=484$) | Throughput (docs/s) | Elapsed (s) | Status |
|---|---|---|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | Apache-2.0 | 22.7M | 0.6074 | 23.7 | 794.85 | Screened (`results/phase3/dense_proxy_selection.json`) |
| `BAAI/bge-small-en-v1.5` | MIT | 33.4M | 0.6393 | 10.9 | 1,724.80 | Screened (`results/phase3/dense_proxy_selection.json`) |
| **`intfloat/e5-small-v2`** (frozen `B5`) | MIT | 33.4M | **0.6838** | 11.8 | 1,595.75 | **Selected** (`sha: ffb93f3bd4047442299a41ebb6fa998a38507c52`) |

As acknowledged in Section 4.5 (`[src: docs/EVAL_PROTOCOL.md]`), `e5-small-v2` is a general English/text bi-encoder truncated at 256 tokens rather than a code-pretrained dense retriever, because open code-specific encoders (`Salesforce/codet5p-110m-embedding`, `jinaai/jina-embeddings-v2-base-code`) failed under `transformers==5.26.0` or lacked verified licences (`D-4-02`), or would breach hardware/latency constraints on a 16 GB CPU host.

---

## 3.11 Candidate Pool Construction (`A5`) and Pool Recall

Feature extraction and learned reranking operate over a bounded deterministic candidate pool $\mathcal{P}(q) \subseteq \mathcal{D}(R)$ of size $|\mathcal{P}(q)| \le M = 300$ (`PoolConfig`, `src/repolens/retrieve/pool.py:14-27`), frozen under version `"1.0.0"` with configuration hash `config_hash() = "3e3679f70bbe043d"`: `k_bm25f = 100`, `k_exact = 100`, `k_dense = 50`, `k_hop = 2`, `max_candidates = 300`. *(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:77` describes A5 as `BM25F top-100 union B2 top-50 union 1-hop`; actual `pool.py:42-128` fuses `B2` top-100, `B0` top-100, and `B5` top-50 by minimum rank followed by up to 2-hop undirected graph expansion from the top-50 merged seeds.)*

```text
Algorithm 4: Deterministic Multi-Channel Candidate Pool Builder (build_candidate_pool)
Input: RetrievalIndex index, FunctionGraphAdj adj, query q,
       PoolConfig cfg (k_bm25f=100, k_exact=100, k_dense=50, max_candidates=300, k_hop=2),
       optional dense_scores
Output: Ordered list pool of at most max_candidates doc indices

1. b2_top <- top k_bm25f sorted by (-round(score, 12), node_id)
2. b0_top <- top k_exact from score_b0_exact(q), same tie-break
3. dense_top <- top k_dense from dense_scores (if supplied), same tie-break
4. For each ranked list L in (b2_top, b0_top, dense_top):
     For rank rk, idx in enumerate(L):
       best_rank[idx] <- min(best_rank.get(idx, +inf), rk)
5. ordered_seeds <- sort(best_rank.keys(), key=(best_rank[idx], node_id(idx)))
6. pool <- deduplicate(ordered_seeds)[:max_candidates]; seen <- set(pool)
7. frontier <- ordered_seeds[:50]
8. For hop = 1 .. cfg.k_hop:
     If len(pool) >= cfg.max_candidates or frontier empty: break
     cand_weights <- max_u in frontier W_fn[u, v] for all unvisited v in adj.undir_adj[u]
     For v in sort(cand_weights, key=(-weight, node_id(v))):
       Append v to pool, seen, and next_frontier
       If len(pool) >= cfg.max_candidates: break
     frontier <- next_frontier[:100]
9. Return pool
```

*Complexity of Algorithm 4:* $O(|\mathcal{F}| \cdot |\text{postings}| + |E_{\text{seed-2hop}}|)$ per query in sparse execution. Pool recall for query $q$ with human relevance judgments $\text{rel}_q : \mathcal{D}(R) \to \{0,1,2\}$ is defined at binary threshold $\ge 1$ (`eval/retrieval/metrics.py:80-85`):

$$\text{PoolRecall}(q) = \frac{|\mathcal{P}(q) \cap \{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|}{|\{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|} \tag{24}$$

with the convention $\text{PoolRecall}(q) = 0.0$ if the denominator is zero. An ablation `pool_mode="bm25only"` returns solely `b2_top[:100]` (`pool.py:63-64`).

---

## 3.12 Exact 41-Feature Schema, Normalization, Leakage Isolation, and Exploratory Features

Every `(query_id, doc_id)` pair in $\mathcal{P}(q)$ maps to a 41-dimensional feature vector $\mathbf{x}(q, d) = (\mathbf{x}_L, \mathbf{x}_C, \mathbf{x}_G, \mathbf{x}_R) \in \mathbb{R}^{41}$ frozen under `FEATURE_VERSION = "1.0.2"` with canonical schema hash `81860d5e8db45b9e` (`src/repolens/features/schema.py`, `[src: docs/FEATURES.md]`). Four core guarantees enforce construct validity:
1. **Zero Label Leakage (`extractor.py:124`):** `extract_query_candidate_features` accepts zero label/qrel inputs or split markers; outputs are SHA-256 identical with or without `qrels` on disk.
2. **Lexical Purity (`O16`, `lexical.py:1`):** Computing $\mathbf{x}_L$ (`L1`–`L8`) imports zero graph edges, edge views, or file-level PPR structures. Any Aider-style file-level PPR score (`file_ppr`) is isolated outside the 41 columns under exploratory family `F` (`RESERVED_SYSTEMS["B6f"]`/`["B7f"]`, `families.py:20, 48-49`).
3. **Typed-Graph Structural Isolation (`O23` / `D-5-12`, `graph_features.py:1-25`):** Computing $\mathbf{x}_G$ (`G1`–`G14`) takes strictly projected `GraphFeatureEdge(src_idx, dst_idx, cand_idxs, kind, status, candidate_count)` tuples over the active `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:...`, `shuffled:...`), with zero access to `loc_code`, `cyclomatic`, `CONTAINS` edges, or `file_path`. Consequently, comparing `B6 = L+C+R` (27 features) against `B7 = L+C+R+G` (41 features) isolates the marginal contribution of typed graph topology.
4. **Version Restoration History (`v1.0.1` $\to$ `v1.0.2`):** Audit `OD-1` uncovered drift in schema `1.0.1` (`58a3ada6e322a016`: lexical BM25 scores inside `C1`–`C7`, `cyclomatic` inside `G13`, `loc_code` inside graph code); `D-5-12` (`O23`) restored exact orthogonality into `1.0.2` (`81860d5e8db45b9e`) before any human labeling or `--stage final` run.

Let $\mathcal{S}_{10}(q)$ denote the top-$10$ `B2` seeds, $s^*(q)$ the rank-1 `B2` seed, and $\mathcal{E}_{\text{core}} = \{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}\}$, $\mathcal{E}_{\text{typed}} = \{\text{INHERITS}, \text{IMPLEMENTS}, \text{REFERENCES}\}$ (`graph_features.py:11-12`). Explicit closed-form definitions for key non-BM25 lexical and graph features follow before `TABLES 14–17` list all 41 columns verbatim.

**Key Lexical Formulas (`lexical.py:34-219`):**
- **`L5` (`tfidf_cosine`):** Over fields $\mathcal{F}_{\text{ndb}} = \{\text{identifier}, \text{docstring}, \text{body}\}$ within $\mathcal{P}(q)$, let $\text{tf}_{\text{ndb}}(t, d) = \sum_{f \in \mathcal{F}_{\text{ndb}}} \text{tf}_f(t, d)$, document weight $w_{t,d} = (1 + \ln \text{tf}_{\text{ndb}}(t, d))\cdot\text{idf}_{\text{ndb}}(t)$ with $\text{idf}_{\text{ndb}}(t) = \ln((N + 1)/(\text{df}_{\text{ndb}}(t) + 1)) + 1.0$, and query weight $w_{t,q} = (1 + \ln \text{qtf}(t))\cdot\text{idf}_{\text{ndb}}(t)$:

$$\text{L5}(q, d) = \min\!\left(1.0,\; \frac{\sum_{t} w_{t,q}\, w_{t,d}}{\|\mathbf{w}_q\|_2 \, \|\mathbf{w}_d\|_2}\right) \tag{25}$$

- **`L6` (`query_token_coverage`):** Let $U(q)$ be the distinct query stems (`max(1, |U(q)|)`):

$$\text{L6}(q, d) = \frac{|\{t \in U(q) : \exists f \in \mathcal{F},\; \text{tf}_f(t, d) > 0\}|}{\max(1, |U(q)|)} \tag{26}$$

- **`L7` (`exact_ident_match`):** Indicator $\mathbb{I}[\text{q\_low} \in \{\text{nm\_low}, \text{qn\_low}\} \lor \exists t \in T_{\text{ex}}(q) : t \in \{\text{nm\_low}, \text{qn\_low}\}]$ (where `lexical.py:194-199` checks lowercase equality or substring containment against `name.lower()` and `qualified_name.lower()`).
- **`L8` (`name_fuzzy_score`):** Splitting identifiers into lowercase subtokens $A = \text{split\_code\_identifier}(q)$, $B = \text{split\_code\_identifier}(\text{name}(d))$, let $w_{\max}$ scan $w \in \{q_{\text{low}}\} \cup \text{words}(q_{\text{low}})$ truncated at 96 characters for Levenshtein distance `lev`:

$$\text{L8}(q, d) = 0.5 \, \frac{|A \cap B|}{|A \cup B|} + 0.5 \, \max_{w} \left(1 - \frac{\text{lev}(w_{[:96]}, \text{nm\_low}_{[:96]})}{\max(1, |w_{[:96]}|, |\text{nm\_low}_{[:96]}|)}\right) \tag{27}$$

**TABLE 14.** Lexical Feature Family `x_L` (`L1`–`L8`, 8 Features; `src/repolens/features/lexical.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing Policy | Code Location |
|---|---|---|---|---|---|
| `L1` | `bm25_body` | Single-field BM25 on `body` ($k_1=1.2, b=0.75$) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:143` |
| `L2` | `bm25_name` | Single-field BM25 on `identifier` (`name`, `qname`, `sig`) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:144` |
| `L3` | `bm25_doc` | Single-field BM25 on `docstring` / leading comment | $[0, \infty)$ | `0.0` if missing/no match | `bm25.py:347`, `lexical.py:145` |
| `L4` | `bm25_path` | Single-field BM25 on `repo_rel_path` | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:146` |
| `L5` | `tfidf_cosine` | Eq. (25) over `identifier + docstring + body` | $[0, 1]$ | `0.0` if empty norm | `lexical.py:65-124` |
| `L6` | `query_token_coverage` | Eq. (26) distinct stemmed $U(q)$ hit fraction across $\mathcal{F}$ | $[0, 1]$ | `0.0` if $U(q)=\emptyset$ | `lexical.py:186-187` |
| `L7` | `exact_ident_match` | Binary indicator on exact/substring `q_ex` vs `name`/`qname` | $\{0, 1\}$ | `0.0` if empty query | `lexical.py:191-202` |
| `L8` | `name_fuzzy_score` | Eq. (27) $0.5\,\text{Jaccard} + 0.5\,(1 - \text{norm\_lev})$ | $[0, 1]$ | `0.0` if empty inputs | `lexical.py:34-62` |

**TABLE 15.** Code-Field Feature Family `x_C` (`C1`–`C12`, 12 Features; `src/repolens/features/extractor.py:290-305`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `C1` | `kind_id` | `1.0` if `doc_class_id[u]` non-empty else `0.0` | $\{0, 1\}$ | *Discrepancy:* `FEATURES.md:30` documents `{0,1,2,3}`; `extractor.py:291` emits `{0,1}` (methods vs free functions) since retrieval universe is functions only | `extractor.py:291` |
| `C2` | `loc_code` | `fm.loc_code` (`function_metrics`) | $\mathbb{Z}_{\ge 1}$ | Fallback `max(1, end_line - start_line + 1)` if metrics missing | `extractor.py:292-294` |
| `C3` | `loc_comment` | `fm.loc_comment` inside function span | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:295` |
| `C4` | `cyclomatic` | `fm.cyclomatic` $= 1 + \sum \text{decisions}$ | $\mathbb{Z}_{\ge 1}$ | `1.0` if metrics missing | `extractor.py:296` |
| `C5` | `max_nesting` | `fm.max_nesting` control-flow depth | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:297` |
| `C6` | `param_count` | `fm.param_count` formal parameter count | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:298` |
| `C7` | `return_count` | `fm.return_count` return/yield statements | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:299` |
| `C8` | `call_count` | `fm.call_count` syntactic call AST nodes | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:300` |
| `C9` | `is_test` | `1.0` if `doc.is_test` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:301` |
| `C10` | `visibility_ordinal` | Map `{unknown:0, private:1, internal:2, package:3, protected:4, public:5}` | $\{0..5\}$ | `0.0` if unknown/missing node | `extractor.py:34-41,302` |
| `C11` | `has_docstring` | `1.0` if `doc.docstring.strip()` non-empty else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:303` |
| `C12` | `is_trivial` | `1.0` if `loc_code <= 3.0 and call_count <= 1.0` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:304` |

**Typed-Graph Distance and Best-Path Formulas (`graph_features.py:54-234`):**
For candidate $c$, let $k_{\max} = 3$ (cap distance $k_{\max} + 1 = 4.0$) and `path_cap = 50`:
- **`G1`–`G3`:** Shortest BFS hop distances up to $k_{\max}=3$ from $\mathcal{S}_{10}(q)$ over `resolved` edges in $\mathcal{E}_{\text{core}}$: undirected (`G1`), directed $\text{seed} \to c$ (`G2`), and directed $c \to \text{seed}$ (`G3`), returning $4.0$ if unreachable or $\mathcal{S}_{10}(q) = \emptyset$.
- **`G13` (`best_path_resolved_frac`):** Over directed simple paths $\pi = (e_1, \dots, e_L)$ ($1 \le L \le 3$) from any $s \in \mathcal{S}_{10}(q)$ to $c$ over `resolved` ($\rho(e_j)=1$) and `ambiguous` ($\rho(e_j)=0$) edges in $\mathcal{E}_{\text{core}}$, `G13` selects the path minimizing $(\text{len}(\pi),\, -\sum_{e \in \pi} \rho(e))$:

$$\text{G13}(q, c) = \begin{cases} 1.0 & \text{if } c \in \mathcal{S}_{10}(q), \\ \dfrac{1}{|\pi^*|} \sum_{e \in \pi^*} \mathbb{I}[\sigma(e) = \texttt{resolved}] & \text{if such } \pi^* \text{ exists with } |\pi^*| \le 3, \\ 0.0 & \text{otherwise.} \end{cases} \tag{28}$$

**TABLE 16.** Typed-Graph Feature Family `x_G` (`G1`–`G14`, 14 Features; `src/repolens/features/graph_features.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Code Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `G1` | `undir_seed_dist` | Min undirected BFS dist $\mathcal{S}_{10} \leftrightarrow c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if $>3$ or unreachable | `graph_features.py:135,218` |
| `G2` | `dir_seed_to_cand_dist` | Min directed BFS dist $\mathcal{S}_{10} \to c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:136,219` |
| `G3` | `dir_cand_to_seed_dist` | Min directed BFS dist $c \to \mathcal{S}_{10}$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:137,220` |
| `G4` | `resolved_in_degree` | Count of resolved non-`CONTAINS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | *Discrepancy:* counts all resolved non-`CONTAINS` (incl. `TESTS`/`IMPORTS`) vs `FEATURES.md:50` | `graph_features.py:98-100` |
| `G5` | `resolved_out_degree` | Count of resolved non-`CONTAINS` edges leaving $c$ | $\mathbb{Z}_{\ge 0}$ | Same as `G4` for outgoing edges | `graph_features.py:98-99` |
| `G6` | `weighted_in_degree` | $\sum_{\text{in resolved}} 1.0 + \sum_{\text{in ambig}} 1/\max(c\_\text{cnt}, |\text{cand}|)$ | $[0, \infty)$ | `0.0` if none | `graph_features.py:102,122` |
| `G7` | `weighted_out_degree` | $\sum_{\text{out resolved}} 1.0 + \sum_{\text{out ambig}} 1.0$ | $[0, \infty)$ | *Discrepancy:* adds `+1.0` per outgoing ambiguous edge rather than `+1/c` (`FEATURES.md:53`) | `graph_features.py:101,118` |
| `G8` | `typed_degree` | Incident $\mathcal{E}_{\text{typed}}$ (`INHERITS+IMPLEMENTS+REFERENCES`), resolved+ambiguous | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:103-105,119-124` |
| `G9` | `unresolved_dyn_out_frac` | $(N_{\text{unres\_calls}} + N_{\text{dyn\_calls}}) / N_{\text{total\_out\_calls}}$ | $[0, 1]$ | `0.0` if denominator $0$; no `call_count` fallback (`FEATURES.md:55`) | `graph_features.py:198-207` |
| `G10` | `seeds_within_k_hops` | $|\{s \in \mathcal{S}_{10} : \text{undir\_dist}(s, c) \le 3\}|$ | $\{0..10\}$ | `0.0` if disconnected | `graph_features.py:140-146` |
| `G11` | `simple_paths_from_seeds` | Count of simple directed paths $\mathcal{S}_{10} \to c$ of length $\le 3$ over resolved+ambiguous $\mathcal{E}_{\text{core}}$ | $\{0..50\}$ | Capped at `50`; `simple_paths_capped` returned in memory/meta (`extractor.py:366`) | `graph_features.py:153-194` |
| `G12` | `graph_b4_ppr_score` | Max-normalized B4 PPR score ($\alpha=0.85$, top-20 B2 seeds) | $[0, 1]$ | `0.0` if empty graph/seeds | `extractor.py:172-173`, `graph_features.py:229` |
| `G13` | `best_path_resolved_frac` | Eq. (28) resolved fraction on shortest, highest-resolved path | $[0, 1]$ | `1.0` if $c \in \mathcal{S}_{10}$; `0.0` if unreachable | `graph_features.py:209-215` |
| `G14` | `tests_in_degree` | Count of `resolved` `TESTS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:106-107` |

**TABLE 17.** Repository-Context Feature Family `x_R` (`R1`–`R7`, 7 Features; `src/repolens/features/extractor.py:306-352`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `R1` | `same_file_best_seed` | $\mathbb{I}[\text{file}(c) = \text{file}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing seed/file | `extractor.py:307` |
| `R2` | `same_class_best_seed` | $\mathbb{I}[\text{class}(c) = \text{class}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing class | `extractor.py:308` |
| `R3` | `dir_tree_dist_best_seed` | $\min(10,\, |\text{dirs}(c) \setminus \text{LCP}| + |\text{dirs}(s^*) \setminus \text{LCP}|)$ | $\{0..10\}$ | `10.0` if seed missing | `extractor.py:58-69,309` |
| `R4` | `parent_module_bm25f` | $\max_{d' \in \text{parent}(c)} S_{\text{B2}}(q, d')$ (enclosing class else file) | $[0, \infty)$ | `0.0` if empty | `extractor.py:314-315` |
| `R5` | `sibling_max_name_bm25` | $\max_{d' \in \text{parent}(c) \setminus \{c\}} S_{\text{bm25\_name}}(q, d')$ | $[0, \infty)$ | `0.0` if no siblings | `extractor.py:316-317` |
| `R6` | `import_graph_hop_dist` | Min undirected BFS dist over resolved `IMPORTS` between $\text{file}(s^*)$ and $\text{file}(c)$ ($\text{max\_hops}=5$) | $\{0..6\}$ | `6.0` if disconnected or distance $>5$ | `extractor.py:72-105,318-323` |
| `R7` | `linked_test_max_name_bm25` | $\max_{t \in \text{tests}(c)} S_{\text{bm25\_name}}(q, t)$ | $[0, \infty)$ | *Discrepancy:* `extractor.py:214-218` collects both resolved and candidate `TESTS` edges (vs resolved-only in `FEATURES.md:72`) | `extractor.py:214-218,324` |

**Per-Query Min–Max Normalization, Within-Fold Standardization, and Exploratory Features:**
Every emitted feature $x_j$ also emits a query-normalized twin `norm_<name>` across $\mathcal{P}(q)$ (`_min_max_norm_column`, `extractor.py:47-55`):

$$\text{norm\_}x_j(q, d) = \begin{cases} \dfrac{x_j(q, d) - \min_{d' \in \mathcal{P}(q)} x_j(q, d')}{\max_{d' \in \mathcal{P}(q)} x_j(q, d') - \min_{d' \in \mathcal{P}(q)} x_j(q, d')} & \text{if } \max - \min > 0, \\ 0.0 & \text{otherwise.} \end{cases} \tag{29}$$

Separately, outside the 41 frozen features (`families.py:11-21`), two exploratory channels exist:
- **`D1` (`dense_pool_cosine`) & `D2` (`dense_pool_zscore`):** Computed strictly over $\mathcal{P}(q)$ (`score_pool_dense`, `dense.py:196-234`) for systems `B6d` (`L+C+R+D`) and `B8` (`L+C+R+G+D`). *(Discrepancy note: despite its column name `dense_pool_zscore` retained from `ANALYSIS_PLAN.md:46`, `dense.py:231-233`, `dataset.py:356-359`, and `cv.py:594-597` compute reciprocal rank $D_2 = 1.0 / (\text{rk} + 1)$ for dense rank $\text{rk} \ge 1$ within $\mathcal{P}(q)$, so $D_2 \in (0, 0.5]$ rather than a z-score.)*
- **`file_ppr` (Family `F`):** Optional Aider-style `score_b4a_aider_file_ppr` feature for exploratory experiment `X8` (`B6f`, `B7f`).

---

## 3.13 Learning to Rank, Hyperparameter Grids, and Nested CV (`src/repolens/rank/`)

Supervised rankers (`src/repolens/rank/learners.py`, `cv.py`, `families.py`) compare feature systems on identical pools (`O9`–`O10`, `O15`). System families span `B6` (`L+C+R`, 27 features), `B7` (`L+C+R+G`, 41 features), `B6a` (`L+C`, 20), `B7a` (`L+C+G`, 34), `B6d` (`L+C+R+D`, 29), `B8` (`L+C+R+G+D`, 43), the 8-subset `X2` lattice, and exploratory `B6f`/`B7f`.

### Model Objectives and Determinism Settings

Three O10 learners (`O10_LEARNERS = ("lr", "lgbm_gbdt", "lgbm_ranker")`, plus optional regression `lgbm_reg`) are implemented with fixed master seed `DEFAULT_SEED = 20260101` (`learners.py:18-21, 206-381`):

1. **Logistic Regression (`lr`, Pointwise Classification):** Binary targets $y_{\text{bin}} = \mathbb{I}[\text{rel} > 0]$. Features are standardized strictly within the training split using `StandardScaler`: $\tilde{x}_{ij} = (x_{ij} - \mu_j)/\sigma_j$ (replacing $\sigma_j=0$ with $1.0$). Optimization minimizes L2-regularized class-weighted binary cross-entropy via `lbfgs` (`max_iter=1000`, `class_weight="balanced"`, positive weight $n / (2 n_+)$ and negative weight $n / (2 n_-)$):

$$\mathcal{L}_{\text{LR}}(\mathbf{w}, b) = \frac{1}{2C}\|\mathbf{w}\|_2^2 + \sum_{i=1}^{n_{\text{tr}}} \omega_{y_i}\left[-y_i \ln \sigma(z_i) - (1-y_i)\ln(1-\sigma(z_i))\right], \quad z_i = \tilde{\mathbf{x}}_i^\top \mathbf{w} + b \tag{30}$$

Prediction scores emit clipped probabilities $\sigma(\text{clip}(z_i, -50, 50))$. Grid: $C \in \{0.01, 0.1, 1.0, 10.0\}$ (4 configurations).

2. **LightGBM GBDT (`lgbm_gbdt`, Binary Pointwise Boosting):** Additive ensemble $F_T(\mathbf{x}) = \sum_{t=1}^{T} f_t(\mathbf{x})$ (`objective="binary"`, $T_{\max} = 300$, early stopping patience $20$ rounds on validation log-loss when validation has $\ge 2$ classes). At step $t$, each leaf $j$ receives Newton weight from binary log-loss gradients $g_i = \hat{p}_i - y_i$ and Hessians $h_i = \hat{p}_i(1 - \hat{p}_i)$:

$$w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda_{L2}} \tag{31}$$

3. **LightGBM LambdaRank / LambdaMART (`lgbm_ranker`, Listwise Pairwise Ranking):** Minimizes smooth pairwise cross-entropy weighted by the NDCG swap delta (`objective="lambdarank"`, `label_gain=[0, 1, 3]`, `lambdarank_truncation_level=20`, `eval_at=[10]`, early stopping `20` rounds on inner-validation NDCG@10 when validation contains $\ge 2$ grades). For every same-query pair $(i, j)$ with $\text{rel}_i > \text{rel}_j$ and gain $G(r) = 2^r - 1 \in \{0, 1, 3\}$:

$$\Delta \text{NDCG}_{ij} = \frac{|G(\text{rel}_i) - G(\text{rel}_j)|}{\text{IDCG}@20} \left|\frac{1}{\log_2(\text{rank}_i + 1)} - \frac{1}{\log_2(\text{rank}_j + 1)}\right|, \qquad \lambda_{ij} = \frac{-\sigma_{\text{L}}}{1 + e^{\sigma_{\text{L}}(s_i - s_j)}}\, \Delta \text{NDCG}_{ij} \tag{32}$$

Summing $\lambda_i = \sum_{j : \text{rel}_i > \text{rel}_j} \lambda_{ij} - \sum_{k : \text{rel}_k > \text{rel}_i} \lambda_{ki}$ and second derivatives $h_{ij} = -\sigma_{\text{L}}\lambda_{ij}(1 + \lambda_{ij}/\Delta\text{NDCG}_{ij})$ yields exact leaf updates analogous to Eq. (31).

Both `lgbm_gbdt` and `lgbm_ranker` search the exact 32-point Cartesian grid (`learners.py:29-47`): `num_leaves` $\in \{4, 8\}$, `min_data_in_leaf` $\in \{20, 50\}$, `learning_rate` $\in \{0.03, 0.1\}$, `feature_fraction` $\in \{0.7, 1.0\}$, `lambda_l2` $\in \{1.0, 10.0\}$. Bitwise reproducibility sets `num_threads=1`, `deterministic=True`, `force_col_wise=True`, `random_state = feature_fraction_seed = bagging_seed = data_random_seed = seed`, and outer fold $f$ uses `seed + out_f`.

### Repo-Grouped Nested Cross-Validation, Primary Learner Selection, and `O15`

Nested CV (`run_nested_cv`, `src/repolens/rank/cv.py:209-401`) excludes all `test` and `weak_only` repositories (asserting zero repo overlap at every inner and outer fold via `assert_repo_disjoint`), groups 22 `TRAINVAL` repositories into 5 stratified folds, and selects the single primary learner per `O10` (`select_primary_learner`, `cv.py:404-428`) via maximum mean inner-CV NDCG@10 averaged equally across `B6` and `B7` (`0.5 * (b6_inner_ndcg10 + b7_inner_ndcg10)`). Out-of-fold predictions apply **`O15` end-to-end scoring** (`score_query_end_to_end`, `cv.py:36-49`): pool candidates are ordered by `(-model_score, -b2_bm25f_score, doc_id)`, and any unpooled `B2` tail documents append in their `B2` rank order. Pathological single-class training slices fall back cleanly to log-odds prior intercept (`learners.py:255-260`), and zero-positive queries receive `ndcg=0.0` (with an explicit count logged cleanly rather than dropped).

```text
Algorithm 5: Strict Repo-Grouped 5x4 Nested Cross-Validation (run_nested_cv)
Input: RankDataset dataset, system S, learners L=("lr","lgbm_gbdt","lgbm_ranker"),
       folds_by_repo F, optional extra_train_rows (non-val only), seed=20260101
Output: Per-learner OOF predictions, fold records, inner/OOF NDCG@10

1. cv_repos <- sorted(repos in dataset \ (dataset.test_repos union dataset.weak_only_repos))
2. outer_folds <- group cv_repos by F[r]  // 5 folds over 22 TRAINVAL repos
3. For each learner lname in L:
     For each out_f in outer_folds:
       test_r <- outer_folds[out_f]; train_r <- cv_repos \ test_r
       assert_repo_disjoint(train_r, test_r)
       // Inner <=4-fold CV tuning over train_r
       For each cfg in hyperparameter_grid(lname):
         For each val_f in folds(train_r):
           tr_in <- train_r \ val_f; val_in <- val_f
           assert_repo_disjoint(tr_in, val_in)
           tr_rows <- split_rows(tr_in) + extra_train_rows (if disjoint from val_in)
           val_rows <- split_rows(val_in)
           model <- fit_learner(lname, cfg, tr_rows, val_rows, seed=seed+out_f)
           val_ndcg <- mean(NDCG@10 on score_query_end_to_end(predict(model, val_rows)))
           record val_ndcg and model.n_estimators_used
         Select cfg* maximizing mean(val_ndcg); n_est* <- median(best_iterations)
       // Refit on full outer train_r (including optional disjoint extra_train_rows)
       model* <- fit_learner(lname, cfg*, tr_outer, n_estimators=n_est*, seed=seed+out_f)
       Predict OOF scores on test_r; evaluate O15 end-to-end & fixed-pool metrics
4. Return learner summaries, OOF predictions, and SHA-256 model_hashes
```

*Complexity of Algorithm 5:* For $|\text{outer}| = 5$, $|\text{inner}| = 4$, and $|G| \in \{4, 32\}$ grid configs, each run executes $5 \cdot (4|G| + 1)$ model fits ($85$ LR fits; $645$ LGBM fits).

---

## 3.14 Deterministic Evidence Bundles and Audit Protocol (`src/repolens/evidence/`, `audit/`)

Every ranked hit $d$ returned for query $q$ can emit a schema-validated, byte-deterministic evidence bundle (`src/repolens/evidence/builder.py`, `schema.json` `1.0.0`, `O17`–`O18`) built purely from `GraphIR`, `RetrievalIndex`, verified disk slices, and optional ranker feature attributions—using **zero generative models (`I2`) and zero free text**.

### Lexicographic Path Selection (`O17`)

Given top-$10$ `B2` seeds $\mathcal{S}_{10}(q)$ and target node $v_d$ over allowed edge kinds $\{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}, \text{TESTS}, \text{IMPORTS}\}$, undirected adjacency (`paths.py:91-126`) retains up to `MAX_NEIGHBORS_PER_NODE = 64` edges sorted by `(-conf_rank, edge.id, neighbor)`. Bounded cycle-free BFS (`max_hops = 3`, `MAX_COLLECTED_PATHS = 64`, `max_results = 4`) runs from `other_seeds = [s for s in seed_node_ids if s != v_d]` in two tiers (`builder.py:323-329`, `paths.py:203-247`):
1. **Tier 1 (`resolved` only):** Explores strictly `status == resolved` edges. If one or more paths exist, Tier 1 succeeds.
2. **Tier 2 (`ambiguous` fallback):** Only if Tier 1 yields zero paths, searches including `status == ambiguous` edges capped at `len(candidates) <= 3` (`paths.py:109`).
3. **Abstention (`NO_RESOLVED_PATH`):** Only when neither tier finds a $\le 3$-hop path from any *other* seed in $\mathcal{S}_{10}(q) \setminus \{v_d\}$ does `find_evidence_paths` return `tier = "none"` (`no_resolved_path`).

Every candidate path $\pi = (s_1, \dots, s_L)$ minimizes the lexicographic path objective (`_path_sort_key`, `paths.py:83-88`):

$$\kappa(\pi) = \Big(|\pi|,\;\; -|\{s \in \pi : \text{conf}(s) = \text{HIGH}\}|,\;\; |\{s \in \pi : \text{conf}(s) \ne \text{HIGH}\}|,\;\; \big(\text{id}(s_1), \dots, \text{id}(s_{|\pi|})\big)\Big) \tag{33}$$

*(Code/doc discrepancy note: `docs/VIVA_QA.md:112` states that `MEDIUM` confidence beats `LOW` confidence in path tie-breaking; `_path_sort_key` in `paths.py:85-88` explicitly distinguishes `HIGH` vs non-`HIGH` via `-high_cnt` and `non_high_cnt = len - high_cnt`, treating `MEDIUM` and `LOW` identically before edge-ID tie-breaking, although neighbor adjacency sorting at line 123 sorts `HIGH > MEDIUM > LOW`.)*

### Statement Labels, Templated Explanations, and ML Attribution

All natural-language explanations render strictly through slot-filled templates in `src/repolens/evidence/templates/en.yaml` (`_format_statement`, `builder.py:51-73`), each carrying one structural epistemic label:
- **`VERIFIED`:** Direct definition byte span verified via `SourceReader` against file SHA-256 (`definition`), `CONTAINS` hierarchy (`containment`), lexical field match counts/tokens (`lexical_match`), or `RESOLVED` graph edge (`call_resolved`, `import_resolved`, `inherits_implements_resolved`, `references_resolved`, `tests_resolved`).
- **`INFERRED`:** Graph edges with `status == AMBIGUOUS` (`call_ambiguous`, stating candidate count and up to 5 target labels; note `en.yaml:18-20` wording `"Possible {kind} from ... to one of ..."` vs `"Ambiguous reference"` in `VIVA_QA.md:115`) or linear/TreeSHAP model attribution (`ml_attribution`).
- **`HEURISTIC` / `LIMITATION`:** Partial-parse file warning (`partial_file_warning`), per-language `capability_caveat` (`resolution_depth` + static limitation), or `no_resolved_path` (`LIMITATION`). Label **`OBSERVED`** is explicitly guarded as unused at runtime (`builder.py:62-63`).

When a supervised ranker supplies per-feature contributions $\phi_j$ (`TrainedRanker.explain_contributions`, `learners.py:134-158`)—exact standardized contributions $\phi_j = \tilde{x}_j w_j$ for `lr` and exact TreeSHAP `pred_contrib=True` excluding bias for LightGBM—the bundle records family totals $\Phi_F = \sum_{j \in F} \phi_j$ ($F \in \{L, C, R, G, D\}$) and the top-$5$ features ranked by $(-|\phi_j|, \text{name}_j)$ (`builder.py:361-386`).

---

## 3.15 Comprehension Cards, Tarjan SCC, and Hub Scoring (`src/repolens/comprehend/`)

RepoLens implements a deterministic multi-level comprehension subsystem (`src/repolens/comprehend/cards.py`, `render.py`) generating structured JSON/Markdown views at **five granularity levels**:
1. **Line (`line`):** Maps line `[l_a, l_b]` within a file (`_resolve_file` using iterative `./` prefix stripping per `D-6-05`) to its enclosing AST node (`NodeRecord`), overlapping `CALLS`/`REFERENCES` call sites, and AST syntactic construct tags.
2. **Function (`function`):** Summarizes signature, complexity/nesting/LOC/parameter/return/call metrics, callers, callees (with ambiguity counts), references, linked `TESTS` functions (explicitly static structural linkage, **not** runtime code coverage), and containing hierarchy.
3. **File (`file`):** Summarizes `loc_total`/`loc_code`/`parse_status`, contained classes and functions, resolved/unresolved `IMPORTS`, imported-by dependents, test links, and top local functions by cyclomatic complexity or degree.
4. **Module (`module`):** Aggregates directory prefixes (`module` prefix depth), internal vs cross-module dependencies, module-level static test links, and fan-in/fan-out counts.
5. **Project (`project`):** Computes repository-wide language mix, parse health, strongly connected **import/call cycles** via deterministic Tarjan SCC (`_tarjan_scc`, `cards.py:43-83`, reporting all components of size $\ge 2$ or self-loops), and architectural **hubs** ranked by global Personalized PageRank (`_run_power_ppr` with uniform personalization $p_i = 1/N$ at $\alpha=0.85$).

---

## 3.16 Benchmark Selection, Splits, Annotation Protocol, and Safeguards (`src/repolens/qa/`)

### Corpus Quotas (`O1`) and Frozen Split Construction (`O2`)

From the 42-repository master manifest (`corpus/manifest.yaml`, Section 3.3 and Appendix I), `select_benchmark_corpus` (`src/repolens/qa/splits.py:125-210`) deterministically selects $30$ benchmark repositories honoring frozen per-language quotas (`O1_QUOTAS`: Python 5, Java 5, Go 5, JavaScript 4, TypeScript 4, C++ 4, C 3) using seeded SHA-256 tie-breaking (`seed = 20260301`) preferring $5\text{K} \le \text{LOC}_{\text{code}} \le 100\text{K}$, `clean_parse_rate >= 0.9`, and `func_count >= 200`; the remaining $12$ repositories enter `weak_only` for weak-supervision experiments (`X5`).

`freeze_ml_splits` (`splits.py:212-317`) locks `bench/splits.json` (lock hash verified by `verify_splits_lock`):
- **`TEST` split (8 repositories):** Drawn strictly from `eval_role=heldout` matching `O2_TEST_QUOTAS` (`python`: 2 [`rich`, `typer`]; 1 each for `c` [`libuv`], `cpp` [`spdlog`], `go` [`cobra`], `java` [`javapoet`], `javascript` [`axios`], `typescript` [`ky`]). Note two audited interventions recorded in Decisions `D-5-13` and `D-4-01` (`[src: bench/splits.json]`, `[src: results/audit/OWNER_DECISIONS.md]`): (1) C++ test candidate `spdlog` has macro-heavy `clean_parse_rate = 0.1899` (`tier1_files_parsed = 60`, `tier1_files_partial = 128`, `funcs_extracted = 2651`, `funcs_in_partial_files = 2575`) and carries an explicit documented `clean_parse_exceptions` exemption (`D-5-13`) preserving partial-parse generalization testing; and (2) `fmt` (`train_fold_4`) and `spdlog` (`test`) were swapped under `D-4-01` so `spdlog` sits in `test` without parser/resolver tuning.
- **`TRAINVAL` split (22 repositories):** Partitioned via language-stratified round-robin modulo 5 into `train_fold_0..4` (`{0:5, 1:5, 2:4, 3:4, 4:4}` repos).

### Question Taxonomy, Blind Pooling, Inter-Rater Agreement, and Freeze Guardrails

Target human queries (`qa/benchmark.py:22-29`, planned total 240–300 across 30 repos, ~8–10/repo, `PENDING-HUMAN-LABELS`) follow six taxonomy categories (`exact_symbol` target 20%, `behaviour_how` 25%, `control_flow` 15%, `dependency` 15%, `error_path` 15%, `test_coverage` 10%) authored strictly by human engineers without LLM generation (`bench/questions/*.yaml` currently empty stubs). For each query, `build_annotation_pool` (`benchmark.py:212-328`) forms the blind union of top-$10$ (`top_s=10`) hits across `("B1", "B2", "B3", "B4", "B5")` (plus a planned supplementary pool depth 5 from rankers if pool diversity requires expansion), strips all `system_ranks`/scores, shuffles candidates deterministically per `(seed, qid)`, and exports self-contained JSONL/HTML annotation packs (`generate_label_pack`, `benchmark.py:331-450`).

Human raters score every candidate on a 3-point ordinal scale: **`0` = Irrelevant**, **`1` = Supporting** (helpful context/caller/callee/helper), **`2` = Direct Evidence** (directly implements/answers the query). Inter-rater agreement on double-annotated overlaps computes exact agreement, Cohen's $\kappa$, and **quadratic weighted $\kappa$** on $\{0,1,2\}$ (`compute_inter_rater_agreement`, `benchmark.py:540-593`):

$$w_{ij} = \frac{(i - j)^2}{4}, \qquad \kappa_w = 1 - \frac{\sum_{i,j=0}^2 w_{ij} O_{ij}}{\sum_{i,j=0}^2 w_{ij} E_{ij}} \tag{34}$$

Disagreements route blindly to `generate_adjudication_pack`, and `verify_qrels` asserts every judged `doc_id` maps to a live snapshot `FUNCTION`.

Strict **`TEST` isolation** (`guard_test_split`, `splits.py:354-420`) raises `PermissionError` on any training, tuning, or pool command touching `test` repos unless `--final` is explicitly supplied, and appends every permitted `TEST` access to `bench/test_access.log`. *(Historical note, `[src: docs/EVAL_PROTOCOL.md:88]`): `bench/test_access.log` currently contains one 164-byte log line from a transient Phase 3 smoke run of `qa pool --final` executed before labels existed (`docs/LIMITATIONS_AND_FUTURE_WORK.md:12` inaccurately states `0 bytes`); no labels existed then or now.* Secondary weak supervision (`src/repolens/qa/weak.py`) harvests docstring lead sentences, descriptive single-commit diffs touching 1–4 functions (`_git_commit_weak_pairs`), and resolved call-neighbor pairs strictly from `train` + `weak_only` splits, while E9 transfer (`src/repolens/exp/swebench_e9.py`) screens SWE-bench Verified (`<= 350 KLOC`, non-test repos) yielding **11 qualified repositories and 425 instances** audited without clones present (`[src: results/phase4/dev/e9.json]`; zero-shot execution `[PENDING: target repos not cloned]`).


---

### 3.17 The Product Layer: Browser Workspace, Question Router, and Learning Engine

During Phases 6 and 7 and the subsequent four-repository transformation (`commit 9fb4c41`), RepoLens was extended from a command-line static analyzer and benchmark harness into an offline local web application (`repolens ui` / `repolens demo` / `repolens learn`, server version `0.1.0`) sharing the exact same immutable Graph IR (`repolens.db`) and SQLite persistence abstractions. Unlike systems that delegate explanation or review to external cloud language models, every deterministic view in the Product Layer transforms extracted AST facts, resolved/unresolved edges, cyclomatic complexity metrics, and curated YAML content banks (`src/repolens/learn/data/`) into structured inspection cards, interactive architecture/flow visualizations, rule findings, and practice drills. An optional localhost-only Ollama synthesis adapter (`src/repolens/ask/ollama_client.py`) exists strictly as an opt-in user-selected operating mode (`local_llm`), disabled in `--offline` mode and never claimed to confer code "understanding". Crucially, every user-facing educational or review feature carries status **`IMPLEMENTED+NOT-USER-EVALUATED`** (with machine-checked fixture/budget measurements marked **`IMPLEMENTED+MEASURED`** or **`IMPLEMENTED+SYNTHETIC-ONLY`** and human audit/pilot protocols marked **`DESIGNED`**).

#### 3.17(a) Repository Intake and Indexing Job State Machine

The local FastAPI application (`src/repolens/ui/server.py`, `create_ui_app`) supports four repository acquisition paths managed under `src/repolens/ui/intake.py` (`UploadSessionManager`, `extract_zip_safely`, `scan_local_path`, `GitHubClient`) and tracked asynchronously by `IndexJobManager` (`src/repolens/ui/jobs.py`):

1. **Pre-packaged Demo & Legacy Startup Targets:** `repolens demo` indexes and opens the bundled synthetic educational repository (`src/repolens/demo_repo/`), while CLI `--path` or `--db` arguments register an existing workspace or database cleanly via `_build_legacy_startup_project` (`server.py:308`).
2. **Batched Multipart Folder Upload:** `UploadSessionManager` (`intake.py`) accepts browser folder uploads split into sequential HTTP chunks/batches using `parse_multipart_form_data` (`src/repolens/ui/security.py`, capping individual requests at `max_parts = 6000` and `max_total_bytes = 210 * 1024 * 1024` bytes) under default cumulative session limits `DEFAULT_UPLOAD_MAX_FILES = 20_000` files and `DEFAULT_UPLOAD_MAX_BYTES = 200 * 1024 * 1024` bytes (`intake.py:35-36`). Each batch enforces relative-path canonicalization (`validate_rel_archive_path`), strips any single redundant outer directory on finalization (`_strip_single_common_root`), and stores staging files cleaned after `max_staging_age_seconds = 3600` (`server.py:253`).
3. **Hardened Zip Archive Extraction (`extract_zip_safely`, `intake.py:121-240`):** Uploaded `.zip` bundles pass pre-extraction header validation and streaming decompression checks before indexing. Specifically, an archive member with uncompressed size $B_{\text{file}}$ bytes and compressed size $B_{\text{comp}}$ bytes is rejected prior to extraction if $B_{\text{file}} > B_{\text{file}}^{\max}$ (`DEFAULT_ZIP_MAX_FILE_BYTES = 50 * 1024 * 1024` bytes), if total extracted file count exceeds $N_{\text{zip}}^{\max}$ (`20,000`), if POSIX external mode bits `((external_attr >> 16) & 0o170000)` denote a symlink (`0o120000`) or special device/pipe/socket (`0o060000`, `0o020000`, `0o010000`, `0o140000`), or if the archive member violates Zip-Slip canonical containment:
   $$\text{Path}_{\text{canon}}(m) = \text{resolve}\big(P_{\text{dest}} \mathbin{\Vert} \text{validate}(m)\big) \not\subset P_{\text{dest}} \;\Longrightarrow\; \text{Reject}\big(\text{ZIP\_SLIP\_REJECTED}\big) \tag{35}$$
   where $P_{\text{dest}}$ is the canonical workspace destination directory, $\text{validate}(m)$ strips unsafe traversals, null bytes, Windows drive/UNC prefixes, and trailing separators, and $\text{resolve}(\cdot)$ canonicalizes symlinks (`strict=False`). To defeat zip bombs, both the Zip header declaration (`file_size > 1_000_000`) and the 64 KiB streaming read loop check total cumulative extracted bytes $B_{\text{cum}} \le B_{\text{zip}}^{\max}$ (`DEFAULT_ZIP_MAX_EXTRACTED_BYTES = 500 * 1024 * 1024` bytes) and streaming expansion ratio whenever cumulative member bytes written exceed $10^6$:
   $$R_{\text{zip}}(m) = \frac{B_{\text{written}}(m)}{\max(1,\, B_{\text{comp}}(m))} > R_{\text{zip}}^{\max} \qquad \big(R_{\text{zip}}^{\max} = 25.0,\;\; B_{\text{written}}(m) > 10^6\big) \tag{36}$$
   Nested archive files (matching `_ARCHIVE_EXTS`) and OS metadata artifacts (`__MACOSX/`, `.DS_Store`) are skipped safely without aborting the outer upload.
4. **Local Folder or Single-File Pre-Scan (`scan_local_path`, `intake.py:402-480`):** Inspects an existing local directory without copying source bytes (`os.walk(resolved, followlinks=False)` with `(st_dev, st_ino)` cycle detection and `.gitignore` filtering via `IgnoreMatcher`), returning pre-index file/language counts and setting `requires_confirmation = True` above warning thresholds (`DEFAULT_LOCAL_WARN_FILES = 50_000`, `DEFAULT_LOCAL_WARN_BYTES = 1_000_000_000` bytes). An optional native OS directory picker wrapper returns graceful `"unavailable"` status in headless environments.
5. **GitHub URL / Authenticated Shallow Import (`parse_github_url`, `GitHubClient`, `intake.py:576-950`):** Accepts either strict `owner/repo` shorthand or `https://github.com/owner/repo[/tree|commit/ref[/subpath]]` URLs matching `_OWNER_REPO_RE` (`status 400` on embedded username/password credentials, leading hyphens `-` preventing git flag injection, `..` refs, or disallowed `file://` schemes unless `allow_file_scheme=True`). Pre-flight metadata checks cap repository size (`DEFAULT_GITHUB_MAX_REPO_BYTES = 500 * 1024 * 1024`), file count (`DEFAULT_GITHUB_MAX_FILES = 50_000`), and timeout (`DEFAULT_GITHUB_TIMEOUT_S = 300` s). When `git` is installed, cloning uses shallow depth-1 execution with hooks disabled (`core.hooksPath=<empty_dir>`), recursive submodules disabled (`--no-recurse-submodules`, `submodule.recurse=false`), Git LFS smudge disabled (`filter.lfs.smudge=`), `GIT_TERMINAL_PROMPT=0`, and isolated global/system config (`GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=<empty>`). Credentials are injected ephemerally via Git $\ge 2.31$ `GIT_CONFIG_COUNT`/`http.<origin>.extraheader` environment variables or a `0o700` askpass script (`< 2.31`) and stripped immediately afterward (`_clean_git_config_credentials`), falling back to GitHub zipball download when `git` is unavailable.

**TABLE 18.** Repository Intake Guardrails and Resource Limits (`src/repolens/ui/intake.py`, `security.py`, `server.py`)

| Mode / Guardrail | Constant / Mechanism | Configured Limit / Value | Failure / Action Code | Source Citation |
|---|---|---|---|---|
| Multipart upload framing | `parse_multipart_form_data` | `max_parts=6000`, `210 MiB` request | HTTP `413` / `400` | `security.py` |
| Cumulative folder upload | `DEFAULT_UPLOAD_MAX_FILES` / `BYTES` | `20,000` files, `200 MiB` (`209,715,200 B`) | `IntakeError` HTTP `400` | `intake.py:35-36` |
| Zip per-file / total limit | `DEFAULT_ZIP_MAX_FILE_BYTES` / `EXTRACTED` | `50 MiB` / file, `500 MiB` total, `20,000` files | `ZIP_FILE_TOO_LARGE` / `TOO_MANY_FILES` | `intake.py:37-39` |
| Zip bomb ratio check | `DEFAULT_ZIP_MAX_RATIO` | $R_{\text{zip}} \le 25.0\times$ above $10^6$ B | `ZIP_BOMB_RATIO` (HTTP `400`) | `intake.py:39,176-189,233` |
| Zip symlink / special node | `(external_attr >> 16) & 0o170000` | Reject `0o120000`, device, FIFO, socket | `ZIP_SYMLINK_REJECTED` / `SPECIAL_FILE` | `intake.py:136-148` |
| Local scan warning gate | `DEFAULT_LOCAL_WARN_FILES` / `BYTES` | `50,000` files or `1,000 MB` | Soft prompt (`requires_confirmation`) | `intake.py:40-41` |
| GitHub import bounds | `DEFAULT_GITHUB_MAX_*` | `500 MiB`, `50,000` files, `300 s` timeout | `GITHUB_REPO_TOO_LARGE` / timeout | `intake.py:42-46,782` |
| Rate limiter (server) | `SlidingWindowRateLimiter` | `180 req / 60.0 s` (`server.py`, class default `120`) | HTTP `429` | `server.py:229,500`, `security.py` |

**Indexing Job State Machine & ETA Estimation (`src/repolens/ui/jobs.py:27-36,245-246`):** Background indexing transitions linearly across eight active states:
$$\text{JOB\_STAGES} = \big(\texttt{queued} \rightarrow \texttt{fetching} \rightarrow \texttt{scanning} \rightarrow \texttt{parsing} \rightarrow \texttt{resolving} \rightarrow \texttt{building\_search\_index} \rightarrow \texttt{computing\_overview} \rightarrow \texttt{ready}\big)$$
with terminal exception branches `\texttt{failed}` and cooperative cancellation `\texttt{cancelled}` checked via `threading.Event`. Before live throughput stabilizes, remaining seconds $\widehat{\text{ETA}}(s, B_{\text{hint}})$ follow a deterministic piecewise estimator:
$$\widehat{\text{ETA}}(s, B_{\text{hint}}) = \begin{cases} \max\!\big(1.0,\; B_{\text{hint}} / 300{,}000.0\big) & s \in \{\texttt{queued},\,\texttt{fetching},\,\texttt{scanning},\,\texttt{parsing}\} \\ 1.5 \;\text{if } v_{\text{KLOC/s}} > 0 \;\text{else } 2.5 & s = \texttt{resolving} \\ 0.8 & s = \texttt{building\_search\_index} \\ 0.3 & s = \texttt{computing\_overview} \\ 0.0 & s \in \{\texttt{ready},\,\texttt{failed},\,\texttt{cancelled}\} \end{cases} \tag{37}$$
where $B_{\text{hint}}$ is the estimated source byte count (implying a conservative initial ingest baseline of $300\text{ KB/s}$) and $v_{\text{KLOC/s}}$ is the measured parse throughput observed during indexing (`jobs.py:245-246`).

#### 3.17(b) Local-Server Security Model

Because `repolens ui` exposes arbitrary local filesystem source browsers, SQLite inspection databases, upload endpoints, and optional private-repository GitHub token intake over HTTP, security hardening is enforced in a dedicated ASGI middleware layer (`_SecurityASGIMiddleware`, `src/repolens/ui/server.py`) backed by primitives in `src/repolens/ui/security.py` and documented in `docs/SECURITY.md`. Table 19 summarizes the implemented assets, threats, enforcement mechanisms, and automated regression coverage.

**TABLE 19.** Threat Model and Defensive Controls for `repolens ui` (`src/repolens/ui/security.py`, `server.py`)

| Asset / Surface | Threat Vector | Implemented Control & Parameterization | Automated Verification (`tests/`) |
|---|---|---|---|
| Loopback HTTP server | Cross-origin LAN access / accidental public exposure | Binds `127.0.0.1:8765` by default (`_is_loopback`); refuses non-loopback `--host` unless `--allow-remote` is passed (`cli.py:70-75`), generating an `18`-byte `secrets.token_urlsafe` bearer token (`remote_access_token`). | `tests/unit/test_ui_security.py`, `test_ui_cli.py` |
| State-changing POST/DELETE APIs | DNS rebinding & Cross-Site Request Forgery (CSRF) | Validates HTTP `Host` header against allowed bound host/port, rejects browser state-changing requests whose `Origin` / `Referer` mismatch localhost/bound origin, and verifies per-session `csrf_token` (`X-RepoLens-CSRF`). | `tests/unit/test_ui_security.py` |
| Local source reader (`/api/source`) | Path traversal (`../`, `%252e%252e`, UNC, `C:\`, symlinks, 8.3 names) | `safe_canonical_file` (`security.py`) applies **double URL-decoding**, rejects null bytes, colons, drive/UNC roots, trailing dots/spaces (Windows ADS/canonical bypasses), 8.3 shortname patterns (`~1`), `..`, and asserts `Path.resolve().relative_to(indexed_root.resolve())` (`403` on escape). | `tests/unit/test_ui_security.py`, `test_ui_api.py` |
| Browser DOM & HTTP headers | Reflected/stored XSS via crafted filenames, docstrings, or source code | Strict CSP header `_CSP_POLICY` (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`, `server.py:136-147`); `X-Content-Type-Options: nosniff`; zero `innerHTML` usage (`textContent` / `createElement` only); `docs_url=None, redoc_url=None`. | Static frontend tests (`tests/unit/test_ui_security.py`) |
| GitHub PAT tokens & repo secrets | Secret persistence on disk or leakage in error logs / `.git/config` | `GitHubTokenStore(idle_ttl_seconds=1800)` holds encrypted/in-memory tokens solely in RAM (`atexit.register(clear_all)`), redacts tokens via `SecretRedactor` in logs/errors, and strips extraheaders from cloned `.git/config` (`intake.py:848-859`). | `tests/unit/test_ui_intake.py` |
| Local filesystem / `--offline` isolation | Silent outbound network calls when evaluating sensitive repos | `--offline` or `REPOLENS_OFFLINE=1` (also implied whenever `--path` or `--db` is launched directly, `server.py:507-512`) returns HTTP `403` on GitHub remote calls and Ollama probes/synthesis (`/api/v1/models/probe`, `/ask/synthesize`). | `tests/unit/test_ui_security.py` |

Two subtle security implementation details merit disclosure: initially, `server.py:500` configures `create_ui_app(..., intake_rate_limit: int = 180)` while the underlying `SlidingWindowRateLimiter` class default in `security.py` is `120` requests per `60.0 s` (`server.py` overrides it with `180`); second, interactive browser Playwright end-to-end tests in `tests/integration/test_ui_browser_e2e.py` were skipped during full suite verification because `playwright` is not installed in `.venv` (§0.3).

#### 3.17(c) Deterministic Question Router, Hybrid Retrieval, and Opt-In Local Synthesis

Interactive repository question answering (`repolens ui` Ask view and `/api/v1/projects/{id}/ask`) is implemented in `src/repolens/ask/router.py`, `rules.yaml`, `answer.py`, `hybrid_rag.py`, and `ollama_client.py`:

```
Algorithm 6 Deterministic Question Routing and Evidence-Grounded Answer Assembly (ask/router.py, answer.py, hybrid_rag.py)
Input: Query string q, GraphIR G, RetrievalIndex I, FunctionGraphAdj A, operating_mode in {deterministic, retrieval, local_llm}
Output: Structured AnswerBundle (intent_id, matched_rule, confidence_tier, facts, citations, optional retrieval/Ollama section)
1.  Normalize q -> lowercase whitespace-collapsed string q_norm; load static ordered rules R from src/repolens/ask/rules.yaml.
2.  Evaluate rules r in R in fixed priority order by regex/keyword patterns & symbol extraction hints:
       If a single rule triggers with >= 1 symbol candidate -> assign intent r.intent_id.
       Else if >= 2 candidate symbols tie -> emit explicit disambiguation prompt listing candidates (with file + line range).
       Else -> fall back to keyword/overview intent (how_works / where_defined / trace_calls / unused_dead / complex_hotspots / callers_callees / file_overview / tests_covering / explain_symbol).
3.  Assemble deterministic answer payload via ask/answer.py:
       Execute structured graph queries (symbol lookup, multi-hop BFS shortest path via evidence/paths.py, Tarjan SCC, metric top-k, static TESTS lookup).
       Tag extracted claims with provenance badges and exact SourceReader spans (path, start_line, end_line).
4.  If operating_mode == "retrieval" or (hybrid index enabled):
       Compute hybrid RRF fusion score across active indices (B0 BM25, B2 PPR, B3 BM25F, optional B5 dense) using Eq. (38).
5.  If operating_mode == "local_llm" and not offline_mode and ollama_configured:
       Construct strict prompt (build_grounded_ask_prompt) containing ONLY Question + extracted facts/snippets from steps 3-4.
       Stream or return completion from localhost Ollama API; deterministic payload is ALWAYS returned separately alongside synthesis.
```

For multi-signal chunk/function retrieval inside the interactive Ask workspace (`src/repolens/ask/hybrid_rag.py:124-135`), RepoLens fuses rankings from up to four offline retrievers via weighted Reciprocal Rank Fusion (RRF, $k_{\text{RRF}} = 40.0$):
$$\text{Score}_{\text{RRF}}(v \mid q) = \sum_{s \in \{\text{B0},\,\text{B2},\,\text{B3},\,\text{B5}\}} \mathbb{1}[\text{active}(s)] \cdot \frac{w_s^{\text{RRF}}}{40.0 + \text{rank}_s(v \mid q)} \tag{38}$$
with weights $w_{\text{B0}}^{\text{RRF}} = 1.35$ (BM25 full-source lexical index), $w_{\text{B3}}^{\text{RRF}} = 1.15$ (BM25F structured name/body fields), $w_{\text{B2}}^{\text{RRF}} = 1.00$ (call+import Personalized PageRank), and $w_{\text{B5}}^{\text{RRF}} = 1.10$ when the optional MIT `intfloat/e5-small-v2` dense index is built locally (`hybrid_rag.py:124-135`). Notice that Eq. (38) operates strictly inside the Phase 6/7 `ask` product workspace and is completely separate from Phase 3–4 confirmatory benchmark evaluation (`B0..B7`), which never uses RRF fusion (`§3.10`).

**Provenance Badge Schema Discrepancy (`ask` vs `evidence`):** An inspection discrepancy (`Item 17`, Appendix Y) exists between `src/repolens/ask/answer.py:30-43` and the canonical Phase 3 `evidence/builder.py` module: `ask/answer.py` defines `PLAIN_LABELS` keys `EXTRACTED_FACT`, `STATIC_INFERENCE`, and `ML_PREDICTION`, whereas `evidence/builder.py` emits `VERIFIED`, `INFERRED`, `HEURISTIC`, and `LIMITATION` (never emitting `OBSERVED`, `O22`). Both badge sets avoid fabricating unsupported behavioral claims, but unaligned downstream consumers would observe distinct JSON enum strings between `repolens evidence` and legacy `ask` views. Rules inventory: `src/repolens/ask/rules.yaml` defines deterministic router intents whose exact count (`8` top-level intent definitions: `OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `EXPLAIN`, `DEFINE`, `router_rules_version = "1.0.0"`, `router_rules_hash = "aa1e332162c4dbc9"`, summarized in Appendix R) carries fixed pattern priority independent of model weights.

#### 3.17(d) Deterministic Line and Range Explainer

Implemented in `src/repolens/learn/explain_line.py` (`914` lines, status **`IMPLEMENTED+NOT-USER-EVALUATED`** with parse coverage **`IMPLEMENTED+MEASURED`** on 7 `dev` repos), the line explainer parses a target source file on demand with its language's `tree-sitter` grammar, locates the deepest AST node covering the selected 1-based line or multi-line span $[L_{\text{start}}, L_{\text{end}}]$, walks enclosing scopes to build the nesting chain (e.g., `Module > Class Foo > Function bar > IfStatement > ReturnStatement`), extracts local symbol reads and writes, and renders a deterministic structured explanation via node-type template dispatch without LLM calls.

Across the 7 `eval_role=dev` repositories inspected during `D-7-04` (`docs/DECISIONS.md:537`), AST node-type template coverage leaves low generic fallback rates on non-trivial source lines (`express` 0.00%, `chi` 0.33%, `click` 0.37%, `hono` 0.74%, `jansson` 1.08%, `picocli` 1.19%, and `doctest` 3.34%). Higher fallback in C++ (`doctest`) stems from nested macro expansions and template specializations emitting generic fallback descriptions flagged explicitly as partial/heuristic templates. While `src/repolens/learn/audit.py` (`171` lines) implements blind annotation export and scoring helpers (`SUPPORTED`, `UNSUPPORTED`, `MISLEADING`, `CANNOT_DETERMINE`), **zero human audit judgments have been executed** as of HEAD `9fb4c41` (audit results **`[PENDING]`**).

#### 3.17(e) Function, Class, and File Comprehension Lessons

Rather than free-form LLM prose, `src/repolens/learn/explain_function.py` (`514` lines) and `src/repolens/learn/explain_file.py` (`199` lines) assemble standardized lessons containing **11 structured sections** for every indexed function (`status: IMPLEMENTED+NOT-USER-EVALUATED`): (1) verbatim signature & location (`file`, `start_line..end_line`); (2) verbatim docstring (or explicit `"No docstring present"` fallback); (3) deterministic role classification (e.g., `entry_point`, `request_handler`, `router_dispatcher`, `data_validator`, `storage_accessor`, `core_logic`, `utility_helper`) inferred via structural/decorator/name predicates; (4) complexity & control-flow summary (`cyclomatic`, `max_nesting`, `decision_points`, `loc`, and complexity share percentage); (5) detected side-effect markers matched against static AST/call pattern lists (disk I/O, network requests, subprocess/shell execution, database queries, environment mutation, global state mutation); (6) incoming callers grouped by resolution status (`resolved`, `ambiguous`, `unresolved`, `dynamic`); (7) outgoing callees grouped identically (`callees_by_status`); (8) structural importance metrics; (9) covering static test nodes (`TESTS` edges); (10) contextual concept links (`glossary.yaml`); and (11) structured "Why explain in an interview / reading guide" summary bullets.

For structural importance within a repository (`explain_function.py:310-351`), RepoLens computes four exact quantities directly from the stored Graph IR without heuristic weighting ambiguity:
- `hub_pagerank`: node Personalized/global PageRank score $r_{\text{hub}}(v)$;
- `fan_in`, `fan_out`: in-degree and out-degree across resolved/unresolved call edges;
- `reachable_from_entry_points`: boolean flag checking graph reachability from detected entry points;
- `complexity_share_pct`: function's percentage of total repository cyclomatic complexity:
  $$\text{complexity\_share\_pct}(v) = \operatorname{round}\!\left(100.0 \cdot \frac{\text{CCN}(v)}{\max\!\big(1,\, \sum_{u \in V_{\text{fn}}} \max(1, \text{CCN}(u))\big)},\; 2\right) \tag{39}$$
(`explain_function.py:310-351`). Estimated reading time for any symbol or file step follows the deterministic linear rule in `architecture.py`:
$$t_{\text{read}}(f) = \operatorname{round}\!\big(\max(0.5,\, \text{LOC}(f) / 20.0),\; 1\big) \text{ min}, \qquad t_{\text{total}} = \operatorname{round}\!\big(\max(1.0,\, \text{LOC}_{\text{total}} / 20.0),\; 1\big) \text{ min} \tag{40}$$
(`20` lines per minute baseline, clamped below at `0.5` min per module and `1.0` min per workspace, `architecture.py:791-868`).

**Two Code-Level Discrepancies Observed in Lesson Consumers (`Items 14 & 16`, Appendix Y):** Initially, `learn/explain_back.py:34` reads `relationships.get("callees", [])`, whereas `learn/explain_function.py:406-411` emits `relationships["callees_by_status"]`; consequently, expected-term extraction in `explain_back` silently skips outgoing callee names. Second, `learn/audit.py:59` looks up `imp.get("why_explain_in_interview") or imp.get("interview_why")` while `learn/explain_function.py:418` emits `imp["why_interview"]`, causing audit exports to serialize the raw dictionary representation when building `interview_why` prompts.

#### 3.17(f) Architecture Inference, Guided Paths, Flow Tracing, Wiki, and Docs Studio

Implemented in `src/repolens/learn/architecture.py` (`868` lines) together with `src/repolens/comprehend/wiki.py`, `docs_studio.py`, and `learn/diff_stale.py`, repository-level comprehension builds four deterministic views (`IMPLEMENTED+NOT-USER-EVALUATED`):

1. **Technology Profile & 7-Layer Inference (`architecture.py:23-47,258-494`):** Scans manifests (`pyproject.toml`, `package.json`, `go.mod`, `pom.xml`, `CMakeLists.txt`, imports) to identify language runtimes and assigns each module to one of `7` ordered architectural layers (`presentation_api`, `business_logic`, `data_access`, `utilities`, `infrastructure_config`, `tests`, `other`) via path-token and decorator/import rules, computing inter-layer dependency counts and flagging upward layer violations.
2. **Entry-to-Sink Request Flow Tracer:** Supports **7 concrete frameworks** in deterministic rule tables (`FastAPI`, `Flask`, `Django`, `Express`, `Hono`, `Java Spring/JAX-RS`, and `Go net/http / chi`). Starting at matched HTTP/CLI route handlers (`entry_point`), `trace_flows` performs bounded BFS expansion along resolved call edges with strict resource caps `max_depth = 5` and `max_steps = 24` (`architecture.py:258-494`), rendering annotated SVG and Mermaid flowcharts directly in the browser without external chart CDN requests.
3. **Guided Reading Path Ordering (`architecture.py:791-868`):** Ranks up to `25` functions into a deterministic onboarding curriculum by ascending tuple sort key:
   $$\text{Key}_{\text{guide}}(v) = \big(\text{is\_doc\_or\_bench}(v),\; -\text{is\_entry\_point}(v),\; \text{layer\_rank}(v),\; -r_{\text{hub}}(v),\; -\text{LOC}(v),\; \text{qname}(v),\; v.\text{id}\big) \tag{41}$$
   prioritizing non-test/non-doc entry points, outer-to-inner architectural layers (`layer_rank`), higher hub PageRank (`-pr`), and larger source footprint (`-loc`), with deterministic tie-breaking by `qualified_name` and node ID.
4. **Wiki, Architecture Docs Studio, & Snapshot Diffing (`comprehend/wiki.py`, `docs_studio.py`, `learn/diff_stale.py`, `impact.py`):** Generates deterministic markdown architecture handbooks, repository onboarding checklists, git-snapshot staleness diff alerts (`diff_stale.py` keyed by `graph_hash` and `content_hash`), and structural blast-radius fragility scores (`impact.py:128-137`):
   $$\text{Fragility}(v) = \operatorname{round}\!\Big(3.0\,|\mathcal{N}_{\text{dir}}(v)| + 1.25\,|\mathcal{N}_{\text{trans}}(v)| + \min(15.0,\, 0.5\cdot \text{CCN}_{\max}(v)) + 2.5 \cdot \mathbb{1}[|\mathcal{T}(v)|=0 \land |\mathcal{N}_{\text{dir}}(v)|>0],\; 2\Big) \tag{42}$$
   where $|\mathcal{N}_{\text{dir}}(v)|$ and $|\mathcal{N}_{\text{trans}}(v)|$ are direct and transitive caller counts, $\text{CCN}_{\max}(v)$ is the maximum downstream cyclomatic complexity impacted, and $|\mathcal{T}(v)|$ is covering static test count.

#### 3.17(g) Deterministic Review-Rule Engine ("Improve" Tab)

The review and refactoring workspace (`src/repolens/learn/rules/engine.py`, `916` lines, plus curated YAML rule specifications under `src/repolens/learn/rules/`) executes **69 implemented static review rules** across `10` categories and `4` severity levels (Table 20; full catalogue in Appendix P).

**TABLE 20.** Summary of Implemented Review Rule Catalogue (`product_inventory.json`, 69 Rules Generated via `calc_product_inventory.py`)

| Category | Count | Severities (`critical / major / minor / info`) | Primary Detection Mechanism | Verified Fixture Status |
|---|---|---|---|---|
| `language_specific` | `15` | `1 / 3 / 7 / 4` | Language-specific traps (`strcpy`/`gets`, C/JS/Py/Go/Java checks) | Per-rule synthetic fixtures |
| `security` | `12` | `4 / 4 / 3 / 1` | AST/tree-sitter sinks, regex `_SECRET_PATTERNS`, unsafe deserialization | Per-rule synthetic fixtures (no entropy) |
| `maintainability` | `11` | `0 / 0 / 2 / 9` | Documentation gaps, code hygiene, long signatures, naming | AST / metadata predicates |
| `dependency` | `8` | `0 / 2 / 2 / 4` | Tarjan SCC cycles, upward layer dependencies, fan-in/out coupling | `DEP-002` mismatch (`0` hits)* |
| `structure` | `8` | `0 / 2 / 5 / 1` | Module/class size bloat, deep nesting, god-module indicators | Graph IR + metric thresholds |
| `error_handling` | `4` | `0 / 2 / 1 / 1` | Swallowed exceptions, bare catch/except, unchecked error paths | Tree-sitter control patterns |
| `reliability` | `4` | `0 / 2 / 2 / 0` | Resource leaks, unbounded retries, lock/timeout gaps | AST pattern matching |
| `testing` | `3` | `0 / 0 / 1 / 2` | Zero-`TESTS`-edge high-fan-in/complex functions | Static `TESTS` + Graph IR |
| `duplication` | `2` | `0 / 0 / 1 / 1` | Token-shingle Jaccard near-clones ($k=5$, $J \ge 0.75$) | Token normalization + Jaccard |
| `performance` | `2` | `0 / 0 / 1 / 1` | Quadratic loop / repeated allocation / expensive-call patterns | AST structural checks |
| **Total** | **`69`** | **`5 / 15 / 25 / 24`** | **Tree-sitter queries + Graph IR + Regex/Tokens** | **Synthetic fixture tests + 115 mypy errors*** |

*\*Note: `calc_product_inventory.py` verified 69 rule records cleanly; however `src/repolens/learn/rules/engine.py` exhibits `115` `mypy --strict` errors (§0.8) and two concrete implementation discrepancies disclosed below.*

Key algorithms inside `learn/rules/engine.py`:
- **Structural Clone Detection (`engine.py:258-277`):** Function token streams are normalized by stripping comments/whitespace and replacing identifiers/literals with canonical placeholder tokens (`ID`, `NUM`, `STR`). Functions with fewer than `25` normalized tokens are excluded; remaining functions are decomposed into contiguous $k$-token shingles ($k = 5$) hashed into token sets $S(u), S(v)$, reporting near-duplicate pairs whenever Jaccard similarity meets the prefilter ($0.70$) and rule threshold ($\tau_{\text{clone}} = 0.75$):
  $$J\big(S(u), S(v)\big) = \frac{|S(u) \cap S(v)|}{|S(u) \cup S(v)|} \ge 0.75 \tag{43}$$
- **Priority Scoring & Deterministic Suppression Fingerprinting (`engine.py:17-47,93-97,114-118`):** Each finding combines rule severity weights $W_{\text{sev}} \in \{\text{critical}:100,\,\text{major}:50,\,\text{minor}:20,\,\text{info}:5\}$, confidence weights $W_{\text{conf}} \in \{\text{high}:1.0,\,\text{medium}:0.7,\,\text{low}:0.4\}$, and incoming graph fan-in amplification:
  $$\text{Priority}(f) = \operatorname{round}\!\Big(W_{\text{sev}}(f)\cdot W_{\text{conf}}(f) + \min\big(30.0,\; 3.0\cdot \text{callers\_count}(f)\big),\; 2\Big) \tag{44}$$
  Every finding receives a stable `16`-hex-character fingerprint $\text{fp}(f) = \text{SHA256}(\texttt{rule\_id|rel\_path|symbol|line})[:16]$, enabling inline suppression comments (`repolens:ignore <RULE_ID>`) and persistent UI dismissal in `learn.db`.

**Honest Code Disclosures on `rules/engine.py` (`Items 12, 13, 18`, Appendix Y):**
1. **Secret Detection Method (`engine.py:528-542`):** Secret scanning matches source tokens strictly against curated regular expression families (`_SECRET_PATTERNS`) and masks matched literals upon display. Although early design notes discussed Shannon entropy $H = -\sum p_i \log_2 p_i$ filtering, **zero Shannon entropy calculation is implemented in `learn/rules/engine.py`**.
2. **`DEP-002` Key Mismatch (`engine.py:441-451` vs `architecture.py:235-239`):** Rule `DEP-002` (`upward_layer_dep`) reads `obs.get("from_file")`, `obs.get("to_file")`, and `obs.get("text")` from architecture observations, whereas `architecture.py` emits `"src_file"`, `"dst_file"`, and `"observation"`. Consequently, `DEP-002` silently emits `0` findings at runtime until harmonized.
3. **Rule Precision & Type Status:** Real-repository rule precision audit (`TRUE_POSITIVE` / `FALSE_POSITIVE` / `ACCEPTABLE_PATTERN`) is **`PENDING-HUMAN-LABELS`**, and `engine.py` carries `115` strict `mypy` type errors (§0.8).

#### 3.17(h) Interactive Practice & Adaptive Spaced-Repetition Engine

Implemented in `src/repolens/learn/quiz/engine.py` (`441` lines) paired with Leitner scheduling in `src/repolens/learn/store.py` (`283-313`), the practice engine generates **deterministic multiple-choice and predict-then-reveal questions directly from the indexed repository's Graph IR**, seeded deterministically (`seed = 42` default, `quiz/engine.py:36-50`) across **12 specialized generators** (`IMPLEMENTED+SYNTHETIC-ONLY` for integrity verification via `verify_quiz_generators`, **`IMPLEMENTED+NOT-USER-EVALUATED`** for learning efficacy; full table in Appendix Q):

1. `predict_callee`, 2. `predict_caller`, 3. `predict_return_behavior`, 4. `predict_file_layer`, 5. `predict_file_role`, 6. `predict_side_effect`, 7. `predict_import_target`, 8. `predict_test_link`, 9. `predict_complexity_hotspot`, 10. `predict_inheritance`, 11. `predict_entry_point`, and 12. `predict_tech_category` (`GENERATORS`, `quiz/engine.py:16-29`).

```
Algorithm 7 Integrity-Checked Quiz Question Generation & Ambiguity Filtering (quiz/engine.py)
Input: GraphIR G, Lessons L, seed s = 42, target generator g in GENERATORS
Output: Verified question Q with single gold option + up to 3 distinct distractors (len >= 2), or SKIPPED
1.  Select clean-parsed target symbol/file v meeting generator preconditions (e.g., RESOLVED non-self call/import/inheritance edge).
2.  Ambiguity-Skip Guard:
       If candidate edge has status != EdgeStatus.RESOLVED (when exact target required) or is in a partial file
       OR zero distinct distractors remain in the candidate pool (`not distractors`)
       OR complexity ties prevent unambiguous top ranking -> SKIP target v cleanly (never guess!).
3.  Derive exact ground-truth answer option o* from resolved Graph IR / AST metric / heuristic rule record.
4.  Sample up to k - 1 = 3 distinct distractors D from sorted pool \ {o*} using seeded PRNG(seed=42); return None if len(chosen) < 2.
5.  Shuffle {o*} U D deterministically under PRNG(seed=42) -> assert len(unique_options) == len(options) >= 2 and o* index valid.
```

Wrong or skipped items enter **5-box Leitner spaced-repetition storage** (`store.py:283-313`) with fixed inter-review intervals $\{1: 1\text{ d},\; 2: 2\text{ d},\; 3: 4\text{ d},\; 4: 7\text{ d},\; 5: 14\text{ d}\}$ (correct answers promote `min(5, box + 1)`; misses reset to `box = 1`). Integrity tests (`verify_quiz_generators`, `tests/unit/test_learn_quiz.py`) confirm structural uniqueness, single gold option validity, and determinism across fixtures; however, `learn/quiz/engine.py:187,202-210` exhibits a **label-string mismatch** (`Item 15`, Appendix Y) where distractor pools include human-readable strings (`"presentation"`, `"infrastructure"`, `"entry point"`) instead of the underscore enum strings (`"presentation_api"`, `"infrastructure_config"`, `"entry_point"`) emitted by `architecture.py` and `explain_file.py`, making the gold option trivially distinguishable by underscore formatting on layer/role items until corrected.

#### 3.17(i) Concept Library, Interview Bank, System Design Drills, and Explain-Back Prompts

Curated static YAML and Markdown educational assets (`src/repolens/learn/`, content hash `1eba6fe40bb741b2`) combine with Graph IR premise-checking (`learn/interview/engine.py`, `design/engine.py`, `content.py`, `explain_back.py`):
- **Concept Library (`concepts/`):** **`70`** structured Markdown concept notes (`product_inventory.json`) indexed across `19` topical tags (led by `system-design`: `24`, `security`: `11`, `database`: `10`, `architecture`: `9`, `performance`: `6`, `api`/`concurrency`/`distributed`/`web`: `5` each), linking principles to repository hotspots.
- **Interview Preparation Bank (`interview/`):** **`160`** interview questions across **`8`** categories (`20` each in `api_security`, `architecture`, `code_quality`, `concurrency`, `database`, `javascript_ts`, `python`, `testing`; `54` easy, `53` medium, `53` hard) paired with deterministic premise filters (`has_async`, `has_database`, `has_network_or_api`, `has_tests`, language/quality predicates) that only surface project-specific prompts verified in `GraphIR`.
- **System Design Preparation (`design/engine.py` + `learn/design/`):** **`10`** classic system-design prompts (`DP-01`..`DP-10`, all tagged `draft-needs-review`) paired with deterministic **building-block detection** (`persistence`, `caching`, `rate_limiting`, `queues`, `auth`, `retries`, `observability`, `concurrency`, `pagination`) and **scale-it drills**, alongside the **`7`** per-language AST node-template banks (`56`–`80` node rules per language, `444` total AST node templates across the 7 supported languages).
- **Self-Explanation Checklist (`learn/explain_back.py:63`):** Computes non-grading **keyword coverage ratio** against extracted function facts (`ratio = round(len(covered) / max(1, len(clean_expected)), 2)`), strictly framed as a self-check aid (**no claim of grading comprehension or understanding**; subject to `Item 14` callee key mismatch).

**Mandatory Content Review Disclosure (§0.5):** Inspection via `calc_product_inventory.py` confirms **`316` content artifacts** across the shipped YAML/Markdown content banks (`70` concept notes + `160` interview questions + `69` review rules + `10` system-design prompts + `7` language line-template banks = **`316`**, content hash `1eba6fe40bb741b2`) carry status `"draft-needs-review"` (`draft_counts_by_kind` in `product_inventory.json`; full breakdown in Appendix S). These items remain flagged as unreviewed drafts pending domain-expert copy-editing and pedagogical validation.

#### 3.17(j) Persistent Learning Storage (`learn.db`) and Local Privacy Guarantees

User progress, quiz box state, suppressed rule fingerprints, bookmarked walkthrough steps, and user notes persist locally in SQLite Schema `v2` (`learn.db` managed by `src/repolens/learn/store.py`, `580` lines) stored inside `.repolens_ui_state/`. Records are keyed by `(graph_hash, content_hash)` so source edits automatically trigger non-destructive staleness warnings (`learn/diff_stale.py`) rather than silently invalidating history. JSON export and schema-validated import endpoints support student backup/portability without any external telemetry, analytics server, or remote database synchronization.

#### 3.17(k) Product-Layer Performance Budgets vs. Measured Execution

Table 21 records the configured latency/scale targets against measured execution in the current environment (`pytest tests/integration/test_ui_scale.py`, checked on Windows host during code verification §0.8).

**TABLE 21.** UI & Learning Engine Performance Budgets vs. Current Environment Measurements (`tests/integration/test_ui_scale.py`, `DECISIONS.md`)

| Operation / Endpoint | Stated Budget / Target | Measured Value (Current Run) | Status | Conditions & Caveats |
|---|---|---|---|---|
| **Synthetic 100 KLOC Ask p95 latency** | `<= 300.0 ms` (`budget`) | **`501.80 ms`** (`synthetic_100kloc`) | **FAILED BUDGET (`+67.3%`)** | Measured live in `tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project` (`python 3.13.3`, Windows 11 laptop); see §0.8 & §4.5! |
| **Line explainer template coverage (`dev`)** | Generic fallback `< 5%` | `0.00%`–`3.34%` fallback (`7 dev` repos) | **MEASURED (dev)** | `express` 0.00%, `chi` 0.33%, `click` 0.37%, `hono` 0.74%, `jansson` 1.08%, `picocli` 1.19%, `doctest` 3.34% (`D-7-04`). |
| **Quiz generator integrity suite** | 0 broken/tie questions | Verified across all `12` generators | **SYNTHETIC-ONLY** | Passed `test_learn_quiz.py` on synthetic/fixture repos; `quiz/engine.py:187` distractor formatting bug disclosed (`Item 15`). |
| **Explain-line / Rule / Pilot efficacy** | Human audit & pilot metrics | **`[PENDING]`** | **NOT-USER-EVALUATED** | Audit & pilot scripts implemented (`audit.py`, `analyze_pilot.py`, `score_pilot.py`); zero human participants/audits run yet. |

**Critical Reproducibility Note:** Unlike Phase 6/7 summary notes that described sub-300 ms synthetic `/ask` latency targets cleanly passing at commit time, live verification in the current Windows execution environment recorded `synthetic_100kloc_ask_p95_ms = 501.80 ms`, failing the `300.0 ms` assertion in `test_ui_scale.py`. Both the budget target and this real host failure are preserved without hiding or altering the threshold (§0.5, §0.8).


---

# 4. Evaluation Methodology and Threats to Validity

Evaluating an offline, polyglot code-understanding, retrieval, and educational platform requires separating three distinct evidentiary planes: (i) deterministic structural and runtime comparisons (RQ-A1–RQ-A3), (ii) pre-registered supervised learning-to-rank and evidence-audit hypotheses (RQ-B), and (iii) product-layer explanation accuracy, static rule precision, quiz generator integrity, and proposed user-study designs (Phases 6–7). This section defines every metric equation, inference algorithm, experimental matrix, and validity threat governing Sections 5 and 6. Unless explicitly tagged `EXPLORATORY/POST-HOC` or `SYNTHETIC`, statistical rules conform to `docs/ANALYSIS_PLAN.md` (`sha256: A15414...`, `SIGNED: PENDING`) and `docs/EVAL_PROTOCOL.md`.

---

## 4.1 Structural, Efficiency, and Retrieval Metrics

### Definition-Set Parity and Oracle Matching (`H1`, RQ-A2)

Let $\mathcal{S}_A(R) = \{(f, \text{name}, \ell_{\text{start}})\}$ and $\mathcal{S}_B(R)$ denote deduplicated definition sets extracted by tools $A$ and $B$ over identical repository file lists (`collect_repolens_file_list`, `src/repolens/eval/tools/common.py`). Under line-offset tolerance $\tau \in \{0, 1, 3\}$ (`_match_symbol_sets`, `src/repolens/eval/runner.py:112-160`), an element $(f, n, \ell) \in \mathcal{S}_A$ matches an unmatched element $(f, n, \ell') \in \mathcal{S}_B$ when normalized file path and symbol identifier agree and $|\ell - \ell'| \le \tau$ ($\tau = 0$ defines strict matching; $\tau = 3$ defines lenient default parity). Letting $M_\tau(A, B)$ denote maximum bipartite match cardinality within matching `(file, name)` buckets:
$$
P_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_A|}, \qquad R_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_B|}, \qquad J^{(\tau)}(A, B) = \frac{M_\tau(A, B)}{|\mathcal{S}_A| + |\mathcal{S}_B| - M_\tau(A, B)} \tag{45}
$$
**Construct boundary:** Pairwise comparison against heuristic extractors (`ctags`, `tree-sitter tags`, `ripgrep`) quantifies **inter-tool consistency**, never semantic correctness; exact oracle recall is established only where $\mathcal{S}_B$ comes from the standard-library Python `ast` oracle (`ast_oracle_wrapper.py`) across the 7 Python corpus repositories (`IMPLEMENTED+MEASURED`).

### Call-Resolution Outcome Taxonomy and Quality Metrics

Automated corpus profiling logs aggregate status fractions across all call, import, and test edges (`results/phase2/tables/T3_call_resolution.csv`, `T4_import_and_tests.csv`), whereas accuracy evaluation requires exact fixtures or human-adjudicated ground truth (`score_human_gold_jsonl`, `src/repolens/eval/metrics.py:133-227`):
- **Fixture & Micro-Benchmark Precision / Recall / $F_1$:** Over exact source–target pairs `(src_qname, dst_qname)`, Eq. (46) computes `precision_recall_f1` (`metrics.py:13-25`):
  $$
  \text{Prec} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \qquad \text{Rec} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \qquad F_1 = \frac{2\,\text{Prec}\cdot \text{Rec}}{\text{Prec} + \text{Rec}} \tag{46}
  $$
- **Human Gold Call-Audit Taxonomy (`EVAL_PROTOCOL.md §3`, `metrics.py:168-208`):** Sampled edges carry blind gold verdicts in $\{\text{EXACT},\; \text{EXTERNAL},\; \text{DYNAMIC},\; \text{AMBIGUOUS},\; \text{CANNOT\_DETERMINE}\}$. Items marked `CANNOT_DETERMINE` are excluded from denominators, triggering `cannot_determine_guard_triggered` if `cd_rate > 0.05` (`metrics.py:151`). Outcomes partition into `CORRECT_RESOLVED` (`status="resolved"` matching internal gold node), `WRONG_RESOLVED` (wrong target or non-internal gold), `MISSED` (unresolved/dynamic when gold is internal), `AMBIGUOUS_HIT` (`status="ambiguous"` with gold in top-10 `candidates`), `AMBIGUOUS_MISS`, and `CORRECT_NONTARGET` (non-resolved status consistent with `EXTERNAL`/`BUILTIN`/`DYNAMIC`). Multi-language corpus human call-resolution precision remains **`PENDING-HUMAN-LABELS`**.

### Cyclomatic Complexity Agreement and Bland–Altman Dispersion

For matched functions $(m_i^{\text{RL}}, m_i^{\text{BL}})_{i=1}^{n_R}$ paired by `(file_path, name, start_line)` (`run_complexity_eval`), tie-aware Spearman correlation (`spearman_rank_corr`, `src/repolens/eval/metrics.py:102-130`) assigns average tied ranks $r_x, r_y$ and evaluates:
$$
\rho_S = \frac{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)(r_{y,i} - \bar{r}_y)}{\sqrt{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)^2}\sqrt{\sum_{i=1}^{n_R} (r_{y,i} - \bar{r}_y)^2}} \tag{47}
$$
paired with exact-match fraction $\frac{1}{n_R}\sum_i \mathbb{I}[m_i^{\text{RL}} = m_i^{\text{BL}}]$ and mean absolute difference $\text{MAD} = \frac{1}{n_R}\sum_i |m_i^{\text{RL}} - m_i^{\text{BL}}|$. In the exploratory Bland–Altman analysis on the `16 dev` repositories (`calc_exploratory_summary.py`), with $\delta_i = m_i^{\text{RL}} - m_i^{\text{BL}}$, mean bias $\bar{\delta}$, and sample standard deviation $s_\delta$, 95% Limits of Agreement (`LoA`) equal $\bar{\delta} \pm 1.96\, s_\delta$.

### Efficiency, Scaling Laws, Amdahl Decomposition, and Break-Even Analysis

Every runtime benchmark executes inside a fresh isolated subprocess (`measure_subprocess`, `common.py:111-180`) recording monotonic wall time and `psutil` process-tree peak resident set size (RSS summed recursively across parent and children sampled every $20\text{ ms}$; host OS: Windows 11). Run 1 measures `cold_wall_ms` while repeats $2..N$ ($N \ge 3$) yield median `warm_median_wall_ms` and $\text{IQR} = Q_{75} - Q_{25}$. Derived quantities generated deterministically by `docs/paper_source/calc/calc_efficiency_and_scaling.py` are:
1. **Throughput & Storage Normalization:** Code throughput $T_R = \text{KLOC}_{\text{code}}(R) / t_R$ ($\text{KLOC}_{\text{code}}/\text{s}$), emission rates ($\text{defs/s}$, $\text{edges/s}$), and disk footprint $S_R = \text{DB\_KB}(R) / \text{KLOC}_{\text{code}}(R)$.
2. **Power-Law Log–Log Scaling (OLS):** Across $N$ repositories with $\text{LOC}_{\text{code}} = L_i > 0$ and metric $y_i$ (median wall time in ms or peak RSS in MB):
   $$
   \log_{10} y_i = a + b \log_{10} L_i + \varepsilon_i, \qquad b \pm t_{0.975,\, N-2}\,\text{SE}(\hat{b}) \tag{48}
   $$
   where $b < 1$ reflects startup-dominated sub-linear scaling, $b \approx 1$ linear scaling, and $b > 1$ super-linear graph/index overhead.
3. **Matched-Pair Ratios & Capability Normalization:** Over common applicable repositories $\mathcal{R}_X$, paired ratio $\rho_t(R) = t_{\text{RL}}(R)/t_X(R)$ is summarized by median, IQR, and 10,000-resample bootstrap 95% CI, alongside capability-normalized cost $t_X / \text{CCI}(X)$ (Section 5.2).
4. **Query Break-Even Count ($Q^*$):** Comparing unindexed scan latency $t_{\text{scan}}(R)$ (`ripgrep` CLI) against persistent RepoLens indexing time $t_{\text{index}}(R)$ plus per-query latency $t_{\text{query}}(R)$ (`B0..B4a`), break-even query count is:
   $$
   Q^*(R) = \frac{t_{\text{index}}(R)}{\max\!\big(\epsilon,\; t_{\text{scan}}(R) - t_{\text{query}}(R)\big)} \tag{49}
   $$
   evaluated on the measured retrieval subset ($n=22$ `TRAINVAL`; $n=19$ for `B4` `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`).

### Retrieval Quality Metrics (`src/repolens/eval/retrieval/metrics.py`)

For ranked candidates $(d_1, \dots, d_m)$ and graded human labels $\text{rel}_q(d) \in \{0, 1, 2\}$ (unjudged candidates conservatively treated as $\text{rel}_q(d) = 0$):
$$
\text{DCG}@k(q) = \sum_{i=1}^{\min(k, m)} \frac{2^{\text{rel}_q(d_i)} - 1}{\log_2(i + 1)}, \qquad \text{NDCG}@k(q) = \frac{\text{DCG}@k(q)}{\text{IDCG}@k(q)} \tag{50}
$$
returning `0.0` when $\text{IDCG}@k = 0$ (`ndcg_at_k`, `metrics.py:10-22`). Primary confirmatory endpoint is **`NDCG@10`**, paired with secondary metrics (`metrics.py:25-110`):
- **$\text{MRR}_{\ge \tau}$:** $1 / \min\{i : \text{rel}_q(d_i) \ge \tau\}$ evaluated at $\tau=1$ (`mrr_rel1`) and $\tau=2$ (`mrr_rel2`);
- **$\text{Recall}@k$ ($k \in \{10, 20\}$):** fraction of all positives returned in top-$k$;
- **Precision@5 ($P@5$):** fraction of top-5 ranked candidates having $\text{rel}_q \ge 1$;
- **$\text{Judged}@10$:** fraction of top-10 ranked items present in the blind judged pool, exposing pool-tail sensitivity;
- **`end_to_end` vs. `fixed_pool` (`metrics.py:88-110`):** Confirmatory `end_to_end` scores the full list (re-ranked pool followed by `B2` tail per `O15`), whereas `fixed_pool` restricts ranking strictly to $\mathcal{P}(q)$ to isolate ranker ordering quality from candidate pool recall (`E6`). Sensitivity checks also test `grade == 2` strict direct evidence (`cv.py:79-82`) and exclude repositories where `unindexed_gold / total_gold > 0.30` (`ANALYSIS_PLAN.md:95`).

---

## 4.2 Statistical Inference Framework (`src/repolens/exp/stats.py`)

Because queries sharing a repository share identifiers, file structure, and parse characteristics, RepoLens treats the **repository** as the primary cluster sampling unit rather than assuming i.i.d. queries.

```
Algorithm 8 Two-Stage Paired Cluster Bootstrap & Holm Test (compare_systems_paired, stats.py)
Input: Paired query observations {(repo_i, s_A,i, s_B,i)}_{i=1}^n across K repos, resamples B=10000, seed=20260101
Output: Point estimate diff, rel_gain%, 95% CI [ci_lo, ci_hi], boot_p, wilcoxon_p, cohens_d
1. Group paired query differences d_{c,j} = s_{A,c,j} - s_{B,c,j} by repo c in {1..K} (size m_c).
2. Compute observed overall query mean delta_obs = (sum_{c,j} d_{c,j}) / n.
3. Seed numpy PCG64 RNG with master seed; allocate boot_diffs[B].
4. For b = 1 .. B:
     Sample K cluster indices c*_1 .. c*_K uniformly with replacement from {1..K}.
     For each drawn cluster c*_r (with m = m_{c*_r} queries):
       Sample m query indices j*_1 .. j*_m uniformly with replacement from {0..m-1}.
     boot_diffs[b] <- (sum_{r=1}^K sum_{u=1}^{m_{c*_r}} d_{c*_r, j*_u}) / (sum_{r=1}^K m_{c*_r}).
5. Sort boot_diffs ascending:
     ci_lo <- percentile(boot_diffs, 2.5); ci_hi <- percentile(boot_diffs, 97.5).
     p_boot <- min(1.0, max(1/(B+1), 2 * min(mean(boot_diffs <= 0), mean(boot_diffs >= 0)))).
6. Compute per-repo mean deltas delta_bar_c = (1/m_c) sum_j d_{c,j} for c = 1..K:
     cohens_d_repo <- mean(delta_bar) / sample_sd(delta_bar).
     p_wilcoxon <- two_sided_paired_wilcoxon(mean_A_c, mean_B_c across c=1..K).
7. Across confirmatory family {H1, H1b, H1c}, compute Holm step-down adjusted p-values via Eq. (51).
8. Return summary structure.
```

Across the confirmatory family $\mathcal{H} = \{H_1, H_{1b}, H_{1c}\}$ ($m=3$), `holm_adjust` sorts unadjusted $p$-values $p_{(1)} \le p_{(2)} \le p_{(3)}$ and computes:
$$
p_{(j)}^{\text{Holm}} = \max_{1 \le i \le j} \min\!\big(1.0,\; (m - i + 1)\, p_{(i)}\big) \tag{51}
$$
rejecting at family-wise error rate $\alpha = 0.05$ iff $p_{(j)}^{\text{Holm}} < 0.05$.

For secondary interaction contrasts (`H2`, `interaction_contrast_ci`, `stats.py:208-274`, `seed + 17`), Stage 1 resamples repositories and Stage 2 resamples queries within high and low strata separately to form 95% CIs on:
$$
\hat{\Delta}_{\text{IC}} = \big(\bar{\delta}_{\text{non-id}} - \bar{\delta}_{\text{id}}\big) \quad \text{and} \quad \big(\bar{\delta}_{\text{multi-file}} - \bar{\delta}_{\text{single-file}}\big) \tag{52}
$$
For proportion audits in `E8` (`audit/score.py`) and product-layer audits `F1`/`F2` (`learn/audit.py:23-30`), two-sided **Wilson score 95% confidence intervals** ($z = 1.96$ in `learn/audit.py`, $z = 1.959964$ in `exp/stats.py`) are given by:
$$
\text{CI}_{95}^{\text{Wilson}}(\hat{p}, n) = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}} \tag{53}
$$

**Planning Power, MDE, and Wilcoxon Calibration (`simulate_stats.json`):** Assuming $K = 22$ `TRAINVAL` clusters, $\bar{m} = 8$ queries/repo ($N = 176$), intraclass correlation $\text{ICC} = 0.10$, paired difference standard deviation $\sigma_\delta = 0.18$, two-sided Holm-Bonferroni per-test $\alpha = 0.05/3$, and target power $0.80$ (`compute_mde_power`, `stats.py:277-313`):
$$
\text{DEFF} = 1 + (\bar{m} - 1)\,\text{ICC} = 1.70, \qquad N_{\text{eff}} = \frac{K\bar{m}}{\text{DEFF}} = 103.53, \qquad \text{MDE} = (z_{1-\alpha/2} + z_{0.80})\frac{\sigma_\delta}{\sqrt{N_{\text{eff}}}} = 0.057\text{ NDCG@10} \tag{54}
$$
Monte Carlo calibration (`120` simulations, `seed=20260101`, `effect_planted=0.08`, `[src: results/phase4/dev/simulate_stats.json]`) measured empirical null ($H_0$) rejection rates of **`0.025`** (`2.5%`, 95% CI coverage **`0.9667`**) for two-stage cluster bootstrap versus **`0.075`** (**`7.5%`**, above nominal $5\%$) for the $K=22$ per-repo paired Wilcoxon signed-rank test; under $H_1$ ($\Delta=0.08$), empirical power reached **`0.9583`** (`CI coverage = 0.9583`) for cluster bootstrap and **`0.975`** for Wilcoxon. Two-stage cluster bootstrap is therefore primary, with Wilcoxon retained strictly as secondary sensitivity.

---

## 4.3 Product-Layer Evaluation Methodology (`DESIGNED` vs. Automated Checks)

Phases 6 and 7 introduced dedicated audit and study tooling for the interactive browser workspace and learning engine, summarized in Table 24. All human audits and user studies carry status **`DESIGNED`** (scripts and blank packs exist; **zero human judgments or user sessions have been recorded** as of HEAD `9fb4c41`).

**TABLE 22.** Product-Layer Evaluation Designs, Implemented Tooling, and Status (`src/repolens/learn/audit.py`, `docs/pilot_study/`, `docs/usability_pilot/`)

| Protocol ID | Construct Evaluated | Sample & Labels / Protocol Specification | Implemented Tooling vs. Spec Discrepancy | Status |
|---|---|---|---|---|
| **F1: Explanation Accuracy Audit** | Deterministic line, function, and file explanations | Seeded sampling (`sample_explanations`, `seed=20260701`, $n=30$ items split across functions and files); blind offline HTML review; documented protocol categories `SUPPORTED`, `UNSUPPORTED`, `MISLEADING`, `CANNOT_DETERMINE`; inter-annotator Cohen's $\kappa$ + Wilson 95% CI (Eq. 53). | `learn/audit.py:109-144` renders 3 radio labels (`CORRECT`, `PARTIAL`, `INCORRECT`) and computes Wilson 95% CI on `CORRECT`, without an in-module $\kappa$ helper (reuse `eval/metrics.py` `cohen_kappa`) and with `audit.py:59` reading mismatched `why_explain_in_interview` (`Item 16`). | **`DESIGNED`** (`[PENDING]`) |
| **F2: Rule Precision Audit** | Static `Improve` findings across 69 rules & 8 categories | Stratified finding sampling (`sample_findings`, `seed=20260702`, $n=50$ findings); protocol labels `TRUE_POSITIVE`, `FALSE_POSITIVE`, `ACCEPTABLE_PATTERN`; Wilson 95% CI per rule category. | `learn/audit.py:82-94,109-144` shuffles findings and exports identical `CORRECT` / `PARTIAL` / `INCORRECT` HTML pack + Wilson scorer. | **`DESIGNED`** (`[PENDING]`) |
| **F3: Quiz Integrity Verification** | All `12` deterministic quiz generators | Structural soundness checks (`run_quiz_integrity_report` -> `verify_quiz_generators`): `>= 2` distinct options (up to `4`) per question, single valid gold answer index, deterministic reproduction (`seed=42`), ambiguity-skip compliance on non-resolved edges. | Implemented and tested on synthetic/dev graphs (`tests/unit/test_learn_quiz.py`), subject to distractor underscore mismatch (`Item 15`, `quiz/engine.py:187`). | **`IMPLEMENTED+SYNTHETIC-ONLY`** |
| **F4: Learning-Outcome Pilot Study** | Pedagogical workflow (`Understand`, `Improve`, `Prepare`) vs. plain code reader + search | Within-subject crossover (`docs/pilot_study/PROTOCOL.md`), $n=12\text{--}16$ students (`P01..P16`), counterbalanced across Project A & Project B; 4 measures: (1) 5-item pre/post factual quiz accuracy, (2) blinded 2-min walkthrough rubric, (3) time to initial correct explanation (s), (4) 1–5 Likert confidence/workload; no PII. | `docs/pilot_study/analyze_pilot.py` docstring specifies "Paired Wilcoxon & effect-size analysis", whereas lines 12–22 implement only `n`, `mean_control`, `mean_repolens`, and `mean_diff`; `TEST` repos prohibited. | **`DESIGNED`** (`[PENDING]`) |
| **O21: Usability Pilot** | Interactive navigation & provenance traceability (`click`, `chi` `TRAINVAL`) | Counterbalanced Latin square (`docs/usability_pilot/PROTOCOL.md`), $n=12$ volunteers (~25 min/participant, `5.0` moderator hrs); `Tasks.md` Set A (`click`) & Set B (`chi`); measures 0/1 task correctness, time capped at `360 s`, and 5-pt Likert clarity. | `docs/usability_pilot/score_pilot.py` computes paired mean accuracy, median seconds, and mean clarity rating from JSONL (`pending usability study` when absent). | **`DESIGNED`** (`[PENDING]`) |

*Pedagogical scope discipline:* Neither `F4` nor `O21` justifies claiming automated grading of student essays (`explain_back.py` is strictly a keyword-overlap checklist) or autonomous "understanding" of software intent; the pilot measures human task accuracy and explanation latency on unfamiliar repositories relative to plain search.

---

## 4.4 Experimental Matrix (`RQ-A` and `RQ-B`)

Corpus repositories are partitioned identically across all confirmatory and comparative workflows (`bench/splits.json`, `3,419 B`, SHA-256 `98A770...`): **`16 dev` / `26 heldout`** for parser/resolver development (`eval_role`), and **`22 TRAINVAL` (5-fold stratified CV) / `8 TEST` (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer`) / `12 WEAK_ONLY`** (`corpus/manifest.yaml`). Note that 22 `TRAINVAL` + 8 `TEST` = `30` human-annotation benchmark repos (`[5K, 100K]` LOC band target), while 12 `WEAK_ONLY` repos extend automated RQ-A evaluation to all `42` repositories. Tables 23 and 24 consolidate the full RQ-A and RQ-B experimental matrices.

**TABLE 23.** Structural, Resolution, Complexity, and Efficiency Experiments (RQ-A; `IMPLEMENTED+MEASURED` vs. `EXPLORATORY/POST-HOC`)

| Exp ID | Scope / Population | Comparators | Status & Evidence Source | Fairness Controls |
|---|---|---|---|---|
| **A-Sym-42** | All 42 corpus repos (7 languages, `19,039` seen files) | RepoLens P1 vs. `ripgrep`, `ctags`, `tree-sitter tags`, Python `ast` oracle (7 Py) | `IMPLEMENTED+MEASURED` (`[src: results/phase2/tables/T2_symbol_parity.csv]`) | Identical `collect_repolens_file_list` inputs; $\tau \in \{0,1,3\}$ |
| **A-Sym-Dev** | 16 `eval_role=dev` repos only (pairwise all-vs-all) | RepoLens, `tree-sitter tags`, `ctags`, `ripgrep`, Python `ast` (2 Py) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: results/phase2/raw/exploratory_dev_study.json]`) | Identical file list + raw `ctags` kind filtering; zero `heldout`/`TEST` access |
| **A-Call-42** | All 42 corpus repos (`666,187` calls) + Python micro suite | `native` vs. `naive_name`; Python micro vs. `PyCG 0.0.8` (`26` gold calls) | `IMPLEMENTED+MEASURED` (corpus call precision `PENDING-HUMAN-LABELS`) | Shared AST calls; `PyCG` isolated in `.eval_venvs/pycg` |
| **A-Call-Dev** | 16 `dev` repos (`275,103` calls) + 2 Py `dev` (`click`, `pytest-dev`) | `native` vs. `naive_name` & `PyCG` edge confusion matrices | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: results/phase2/raw/exploratory_dev_summary.json]`) | Matched call-site source lines; exact `dst_qname` checks |
| **A-Rank-Dev** | 16 `dev` repos (`632` proxy/seeded queries + static file PPR) | RepoLens `B4`/`B3`/`B2` vs. Aider-style file PPR (`B4a`/static) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: exploratory_dev_summary.json]`) | Identical `FunctionGraphAdj` weights & $\alpha = 0.85$; agreement only |
| **A-Comp-42** | All 42 corpus repos (`75,917` Lizard; `11,827` Radon matched) | RepoLens vs. `lizard` (`42`) & `radon` (`7` Py); Bland–Altman on `16 dev` | `IMPLEMENTED+MEASURED` + `16 dev` `EXPLORATORY` (`T7_complexity_agreement.csv`) | Identical function pairing `(file, name, start_line)` |
| **A-Eff-42** | All 42 corpus repos (Windows 11, CPU, $\ge 3$ warm repeats) | RepoLens P1/P2 vs. `ripgrep`, `ctags`, `ts_tags`, `lizard`, `radon`, `aider_style`, `pycg` (2) | `IMPLEMENTED+MEASURED` + derived fits/CIs/Pareto/$Q^*$ (`[calc: calc_*.py]`) | Fresh subprocess; `psutil` tree RSS; index vs. query separated |
| **A-Incr-Rob** | Incremental (`3` git20 + `4` synthetic `click`); Robustness (`degrade`/`shuffle`) | Full vs. warm incremental; `10/25/50%` dropout (`kind`/`status`/`random`) | `IMPLEMENTED+MEASURED` (`[src: T8_incremental_and_cache.csv, T9_robustness.csv]`) | Hash-identical graph verification; fixed seeds |

**TABLE 24.** Pre-Registered Retrieval, Learning-to-Rank, and Evidence Experiments (RQ-B & `O18`)

| Exp ID | Protocol Ref | Hypothesis / Objective | Controls / Baselines | Current Status |
|---|---|---|---|---|
| **E1** (`T-B2`, `T-B3`) | `ANALYSIS_PLAN.md §1.1` | Main `B0`–`B7` end-to-end eval (`H1`, `H1b`, `H1c`, Holm-corrected) | Nested 5x4 CV (`22 TRAINVAL`); single-shot `8 TEST` (`--final`) | `PENDING-HUMAN-LABELS` |
| **E2** (`T-B4`) | `O10` / `C1`, `C1b` | Structural placebo: permute 14 `x_G` columns within query (5 seeds) / across pool | Identical `A5` pool vs. `B6`, `B7` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E3** (`T-B5`) | Single-kind / LOO | Marginal contribution of `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS` | Matched pools vs. `ALL` & `B6` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E4** (`T-B6`) | Degradation + cross-resolver | Edge dropout `{0,20,40,60}%` (`random`, `by_kind`, `by_status`); `native`/`naive_name`/`pycg` | Dual mode `P-deploy` & `P-same` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E5** (`T-B7`, `T-B8`) | Query & language strata (`H2`) | Non-identifier vs. identifier; multi-file vs. single-file; language & parser tertiles | Interaction contrast CI (`seed+17`) | `PENDING-HUMAN-LABELS` |
| **E6** (`T-B12`) | Pool ceiling & `C2` (`bm25only`) | Separates pool expansion vs. ranking (`K in {20,50,100,300}`, `fixed_pool` vs `end_to_end`, `>30%` filter) | Identical learners on `bm25only` vs. `A5` | `PENDING-HUMAN-LABELS` |
| **E7** (`T-B11`) | `H3_dense` dense hybrid | `B8` (`B7+D`) vs. `B6d` (`B6+D`) & `B5` (`e5-small-v2`) | Pool-restricted `D1, D2` keeping `A5` unchanged | `PENDING-HUMAN-LABELS` |
| **E8** (`O18`, `H3`) | Descriptive evidence audit | `150` sampled `TRAINVAL` top-3 `B7` bundles (min `100`), `25%` dual overlap | Blind edge & statement verdicts + Wilson CI | `DESIGNED` (`PENDING` bundles) |
| **E9** (`T-B15`) | Zero-shot SWE-bench transfer | Check `B7` vs `B6` Recall@10 on `<=350 KLOC` SWE-bench Verified hunks | Screened non-`TEST` `11` repos / `425` instances (`[src: e9.json]`) | `PENDING` (clones/labels absent) |
| **X1–X8** (`T-B9..14`) | Exploratory & sensitivity suite | `X1` learners, `X2` 8-subset grid, `X3` LOLO, `X4` learning curve, `X5` weak labels, `X6` perm imp, `X7` errors, `X8` `file_ppr` | Strictly exploratory outside Holm family | `PENDING-HUMAN-LABELS` (`X8` isolated) |

---

## 4.5 Threats to Validity

We organize internal, construct, external, and conclusion validity threats across both the benchmark infrastructure and the interactive product layer.

### Construct Validity
- **Inter-Tool Consistency vs. Ground-Truth Accuracy:** Definition overlap against `tree-sitter tags`, `Universal Ctags`, and `ripgrep`, edge differences between `native` and `naive_name`, rank agreement with Aider-style file PPR, and complexity agreement with `lizard`/`radon` quantify **alignment between static abstractions**, not ground-truth semantic correctness. Ground-truth parser recall is established only against the Python `ast` oracle (`ast_oracle_wrapper.py`), and verified call precision is established only on the `26`-call Python micro-benchmark (`T6`), leaving multi-language corpus call precision and retrieval NDCG **`[PENDING-HUMAN-LABELS]`**.
- **General-Text Dense Baseline (`B5` / `E7`):** Pre-registered `intfloat/e5-small-v2` (MIT, 33.4M parameters, `max_seq_length=256`, selected via 484 proxy queries) is a general-purpose English embedding encoder rather than a code-pretrained model (`docs/EVAL_PROTOCOL.md §10`), and its 256-token / 500-char body cap truncates longer functions. Strong local code embeddings could shrink the marginal delta of `B8` over `B6d`.
- **Feature Formula & Label Discrepancies:** Even with frozen schema `1.0.2` (`81860d5e8db45b9e`), code audits confirmed subtle formula differences relative to earlier docs (`D2` reciprocal rank instead of pool z-score, `G4`/`G5` including `TESTS`/`IMPORTS`, `G7` unit ambiguous weight, `C1` binary `0/1` indicator) and Phase 6/7 badge divergence (`ask/answer.py` `PLAIN_LABELS` vs. `evidence/builder.py` `VERIFIED`/`INFERRED`/`HEURISTIC`). Within RQ-B, identical `L` and `C` computations across `B6` and `B7` prevent confounding.
- **Product-Layer Construct Limits:** Mechanical template explanations, regex secret detection (without Shannon entropy, `learn/rules/engine.py:528-542`), and `explain_back.py` keyword-overlap checks capture surface structural facts only; they **do not** measure or infer developer design intent, business semantics, or student conceptual mastery. Furthermore, `quiz/engine.py:187` distractor formatting mismatches (`"presentation"` vs `"presentation_api"`) risk artifically raising mechanical guessing accuracy on role/layer quiz items until fixed.

### Internal Validity
- **Preprocessor Macro Loss in C/C++:** Clean-parse rates fall on C (`0.783`) and C++ (`0.505`), reaching `0.1899` on `TEST` repository `spdlog` (`128/189` partial files, `D-5-13`). Although macro-neutralized retry recovers `2,575 / 2,651` functions in `spdlog` (`D-2-02`), fragmented CST regions miss calls inside macros and keep C++ resolution classified `experimental` (`83.8%`, `31/37` synthetic fixtures).
- **Historical No-Op Rewiring Remediation & Broken Rule Wiring:** Earlier `shuffle_edges_in_memory` was discovered in Phase 5 (`D-5-15`) to be a no-op before repair (`0.55–0.90` verified rewired fractions afterwards). In Phase 7, rule `DEP-002` (`learn/rules/engine.py:441-451`) reads `"from_file"`/`"to_file"` while `architecture.py:235-239` emits `"src_file"`/`"dst_file"`, silently producing `0` findings (`Item 12`), and `explain_back.py:34` reads `"callees"` instead of `"callees_by_status"` (`Item 14`). Moreover, `src/repolens/learn/` exhibits `150` `mypy --strict` errors across `6` modules (`§0.8`).
- **Windows-Only Timing & Failed 100 KLOC Ask Budget:** All efficiency measurements executed on Windows 11 (`AMD64`, 12 logical cores, 16 GB RAM, NTFS), where `CreateProcess` overhead (`~685 ms` Python startup) and interpreter dispatch disadvantage Python relative to native Rust/C tools (`ripgrep`, `ctags`). Crucially, live verification on this workstation recorded `tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project` at **`501.80 ms`**, failing its `<= 300.0 ms` latency budget (`+67.3%`).
- **Tool Failures & Filtering:** Raw `ctags` emits `24,300` constants, `20,813` properties, and `9,492` variables on `16 dev` repos requiring wrapper filtering; `PyCG 0.0.8` crashed/failed on 5 of 7 Python corpus repos (`click`, `rich`, `fastapi`, `typer`, `attrs`) and produced `0` edges on `click` in the dev comparison (`NOT-RUN` / failed runs excluded from matched-pair medians where failed).

### External Validity
- **Corpus Band, Language Scope, & `dev`-Restricted Exploration:** The 42-repository corpus spans 7 languages (`5K–100K` benchmark selection band plus larger exceptions like `nlohmann-json`, `picocli`, `retrofit`, `yaml-cpp`) and excludes Rust, Ruby, C#, PHP, Kotlin, dynamic metaprogramming DSLs, and enterprise Bazel/Protobuf monorepos. All `D-7-01` pairwise analyses were restricted strictly to the **`16 dev` repos** to avoid inspecting `heldout`/`TEST` repositories (`E9` SWE-bench clones also absent).
- **Unreviewed Draft Educational Content & Missing Framework Coverage:** Of the curated pedagogical items shipped under `src/repolens/learn/data/`, **`316` items remain marked `draft-needs-review`** (§3.17i), request-flow tracing covers `7` web frameworks (`architecture.py`), and **zero human user evaluations (`F4`, `O21`) or accuracy/precision audits (`F1`, `F2`) have been completed**, precluding any empirical claim of learning gains or real-world false-positive bounds.

### Conclusion Validity
- **Cluster Power Boundaries & Wilcoxon Over-Rejection ($K=22$):** Planning `MDE = 0.057` NDCG@10 assumes `ICC = 0.10, sd = 0.18`; smaller real effects ($\Delta \approx 0.02\text{--}0.03$) risk false negatives on `22 TRAINVAL` repos, and `8 TEST` serves strictly as directional replication. As demonstrated in `simulate_stats.json`, $K=22$ per-repo Wilcoxon signed-rank rejected `7.5%` under $H_0$ (`> 5%`) versus `2.5%` for two-stage cluster bootstrap.
- **Strict Provenance & Terminology Discipline:** All `D-7-01` analyses and `X8` (`file_ppr`) are tagged `EXPLORATORY/POST-HOC` outside Holm adjustment; synthetic pipeline tests carry `[SYNTHETIC]` tags; unavailable/licensing-blocked systems (`CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, `aider-chat`) stay marked **`NOT-RUN`** (`§0.5`).


---

# 5. Comparative Study Against Existing Offline Code-Understanding Methods

This section addresses Research Questions **RQ-A1**, **RQ-A2**, and **RQ-A3**: precisely *what* RepoLens does differently from existing offline code-understanding tools, *how different* its structural outputs and disagreements are across 42 repositories in 7 languages, and *how efficient* it is in both absolute cost and capability-normalized trade-offs. Results combine frozen 42-repository Phase 2–3 measurements (`[src: results/phase2/...]`), deterministic derived calculations (`[calc: ...]`), and post-hoc exploratory comparisons restricted strictly to the 16 `eval_role=dev` repositories (`D-7-01`, labeled **`EXPLORATORY/POST-HOC`**). External tools that could not be installed cleanly offline or carry third-party benchmarking licence limits are marked **`NOT-RUN`** with explicit documentation-verified cells cited only where directly observed in reviewed workspace sources. We also include a compact, documented-capability comparison of the Phase 6/7 Learning Workspace against workspace-documented comprehension aids (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) with zero user-performance claims (`IMPLEMENTED+NOT-USER-EVALUATED`).

---

## 5.1 Method Taxonomy and Operational Scope

We define an **offline code-understanding method** as any static tool or pipeline that, given local source files and **zero** network access or generative LLM inference at analysis time, derives lexical indices, symbol tables, cross-reference/call graphs, complexity metrics, importance rankings, or traceable code explanations. Table 25 organizes sixteen representative tools spanning all relevant offline families alongside two RepoLens configurations: **`RepoLens P1`** (parse + AST + metric + containment graph ingestion, schema Phase 1) and **`RepoLens Full`** (full pipeline including cross-file edge resolution, BM25F/PPR retrieval indexing, and deterministic evidence readiness).

**TABLE 25.** Taxonomy of Offline Code-Understanding Methods Considered in This Study.

| Family | Representative Tool(s) | Input Required | Internal Representation | Primary Output | Ref. Resol.? | Ranks? | Explains? | Determinism Guarantee | Languages (in study/tool) | Incremental Support |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical search | `ripgrep` (`rg 16.0.0`) | Raw files | Streaming NFA/DFA byte matcher | Line matches & regex hits | No | No | No (match lines) | Deterministic file-order flags | All text | N/A (rescan) |
| 1. Lexical index | `OpenGrok`, `Zoekt` | Raw repo | Inverted trigram/ctags index | Web/CLI hit snippets | Limited (`ctags` links) | TF-IDF/recency heuristics | No (snippets) | Index deterministic | Polyglot | Documented (`NOT-RUN`) |
| 2. Symbol taggers | `Universal Ctags 6.1.0` | Source files | Regex + hand-written scanners | Flat line-tagged symbol table | No | No | No | Sorted tag output | >100 langs (7 tested) | File append (wrapper full) |
| 2. CST taggers | `tree-sitter` tags | Source files | Concrete syntax trees + `.scm` | Filtered symbol tag list | Heuristic tags only | No | No | Deterministic per file | Polyglot (7 tested) | Re-parse tree (wrapper full) |
| 2. Compiler indexers | `SCIP` indexers | Compiler env / AST | Language-specific semantic AST | Typed occurrence protobufs | Full compiler | No | Hover types only | Build-env dependent | Per-language (`NOT-RUN`) | Documented per-pkg |
| 3. Ref-graph ranking | `Aider` repo map (`aider_style`) | Source files + TS tags | Undirected file-level ref multigraph | PageRank-ranked context snippet | Name-match heuristic | File PageRank | No (snippet only) | Seeded/fixed graph PPR | Polyglot (7 tested) | None in static map |
| 4. Python call graph | `PyCG 0.0.8` | Python `.py` AST | Interprocedural assignment graph | JSON caller $\to$ callee pairs | Flow/class-sensitive Py | No | No | Deterministic per run | Python only (2/7 ran) | None (whole program) |
| 5. Code-as-data | `CodeQL`, `Joern`, `Semgrep` | Source + build DB (CodeQL) | Relational/CPG/AST database | Query matches / taint alerts | Compiler (`CodeQL`) / intra-proc | Rule severity | Alert flow paths | Deterministic per DB | Polyglot (`NOT-RUN`) | Partial (`Semgrep`/`CodeQL`) |
| 6. Comprehension IDEs | `Understand`, `Sourcetrail` | Project + build/compdb | Entity-relation GUI database | Call/ref browser & metrics | Full / partial per lang | None | UI edge list | Deterministic DB | Polyglot (`NOT-RUN`) | Project incremental |
| 7. Metrics counters | `lizard 1.26.1`, `radon 6.0.1` | Source files | Token state machine (`lizard`) / Py AST (`radon`) | Function CC, NLOC, tokens | No | No | No | Deterministic | Polyglot (`lizard`), Py (`radon`) | Stateless rescan |
| **RepoLens P1** | `repolens index` (Phase 1) | Source files (no build req.) | SQLite `GraphIR` (`FILE/CLASS/FUNC`) + FTS5 | Normalized defs, AST metrics, `CONTAINS` | No (containment only) | Via `BM25F` index | Def metadata | SHA-256 `graph_hash` + byte offsets | 7 languages (native) | Parse-cache skip (`1.09–1.22x`) |
| **RepoLens Full** | `repolens index` + retrieve + evidence | Source files (+ optional `compile_commands`) | Polyglot typed `GraphIR` + `EdgeResolutionRecord` | Typed graph, BM25F/PPR/LTR ranks, O17 bundles | Status-labeled multi-method | `B0..B8` (`O10` CV LTR) | Templated `VERIFIED`/`INFERRED`/`LIMITATION` | Byte-deterministic JSON/SQLite | 7 languages (`C++` experimental) | Parse-cache skip (`1.09–1.22x`) |

---

## 5.2 Nine-Dimensional Architectural Comparison and Capability Coverage Index (`D1`–`D9`)

To evaluate **RQ-A1** (*what RepoLens does differently*) systematically without cherry-picking strengths, we score all sixteen offline methods across nine architectural dimensions `D1`–`D9` (`D-7-02`, `[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`) using discrete scores $s_{t,d} \in \{0.0 (\circ),\; 0.5 (\◐),\; 1.0 (\bullet)\}$ anchored to verified runs or reviewed documentation:
- **`D1` Internal Representation:** `0.0` stateless text/per-function stream; `0.5` flat tag list, file ref-graph, or single-kind call map; `1.0` persistent multi-entity typed graph / CPG / relational database.
- **`D2` Reference Resolution Semantics:** `0.0` none; `0.5` heuristic name/local matching without explicit epistemic status; `1.0` compiler-accurate binding or explicit multi-status resolution labeling (`RESOLVED / AMBIGUOUS / DYNAMIC / UNRESOLVED`) with reason codes and candidate sets.
- **`D3` Relevance Ranking:** `0.0` none; `0.5` lexical scoring (`BM25`/`regex`) or static centrality (`Aider` file PPR); `1.0` joint lexical, typed graph, and supervised cross-validated learning-to-rank (`B6`–`B8`) on a unified pool.
- **`D4` Traceable Explanation / Evidence:** `0.0` none; `0.5` file/line spans or raw flow matches without abstention logic; `1.0` deterministic byte-verified statement templates (`VERIFIED` / `INFERRED` / `LIMITATION` + `NO_RESOLVED_PATH` abstention).
- **`D5` Reproducibility & Determinism:** `0.0` non-deterministic or online-dependent; `0.5` deterministic output on single invocation; `1.0` content-addressed canonical IDs, SHA-256 `graph_hash`, locked schema hash (`81860d5e8db45b9e`), and seeded CV determinism.
- **`D6` Polyglot Coverage & Capability Honesty:** `0.0` single-language only without failure taxonomy; `0.5` multi-language without machine-readable partial-parse/depth caveats; `1.0` polyglot with per-language capability manifests, partial-parse rates, and explicit experimental labels.
- **`D7` Incremental Indexing:** `0.0` full rescan; `0.5` documented/partial incremental DB update (`CodeQL`, `Semgrep`, `SCIP`, `Sourcetrail`, `Understand`, `OpenGrok`); `1.0` content-hash incremental parse cache verified to emit bit-identical `graph_hash` (`T8`).
- **`D8` Query Model Flexibility:** `0.0` fixed batch dump only (`lizard`, `radon`, `pycg`); `0.5` regex/tag lookup or snippet map (`ripgrep`, `ctags`, `tree-sitter tags`, `aider_style`); `1.0` structural graph/rule queries OR multi-mode NL + symbol + structural queries (`CodeQL`, `Joern`, `Semgrep`, `RepoLens`).
- **`D9` Local Offline Deployment & Licence:** `0.0` proprietary or restrictive source-available/build-coupled (`CodeQL`, `Understand`); `0.5` server/JVM/heavy or archived standalone (`OpenGrok`, `Joern`, `Sourcetrail`, `SCIP`, `Semgrep`, `PyCG` unmaintained); `1.0` lightweight single-command FOSS local execution (`MIT`/`BSD`/`Apache`/`GPL`).

**TABLE 26.** Architectural Capability Matrix (`●` = 1.0 Full, `◐` = 0.5 Partial, `○` = 0.0 Absent) and Capability Coverage Index (`CCI`) with Sensitivity Bounds (`[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`).

| Tool / Method | `D1` Repr | `D2` Resol | `D3` Rank | `D4` Evid | `D5` Repro | `D6` Lang | `D7` Incr | `D8` Query | `D9` Deploy | $\text{CCI}_{\text{eq}}$ | $\text{CCI}_{\text{prio}}$ | MC Mean [P05, P95] | MC Rank Med [Min–Max] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`repolens_full`** | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | **1.000** | **1.000** | 1.000 [1.000, 1.000] | 1.0 [1–1] |
| **`repolens_p1`** | `●` | `○` | `○` | `◐` | `●` | `●` | `●` | `◐` | `●` | **0.667** | 0.577 | 0.664 [0.444, 0.860] | 2.0 [2–10] |
| `codeql` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `○` | **0.556** | 0.577 | 0.553 [0.364, 0.742] | 3.0 [2–15] |
| `scip_indexers` (`NOT-RUN`, docs) | `◐` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.501 [0.376, 0.635] | 7.0 [2–13] |
| `semgrep` (`NOT-RUN`, docs) | `◐` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `◐` | **0.500** | 0.462 | 0.499 [0.371, 0.624] | 7.0 [2–13] |
| `understand_scitools` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | **0.500** | 0.539 | 0.498 [0.329, 0.668] | 6.0 [3–16] |
| `aider_style` (measured) | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.500** | 0.500 | 0.498 [0.366, 0.616] | 7.0 [2–10] |
| `sourcetrail` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.497 [0.377, 0.618] | 7.0 [3–13] |
| `joern_cpg` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `○` | `●` | `◐` | **0.500** | 0.500 | 0.494 [0.320, 0.658] | 7.0 [2–15] |
| `opengrok_zoekt` (`NOT-RUN`, docs) | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.444** | 0.423 | 0.443 [0.336, 0.497] | 9.0 [2–16] |
| `tree_sitter_tags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 11.0 [4–12] |
| `universal_ctags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 12.0 [5–13] |
| `ripgrep` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.333** | 0.269 | 0.333 [0.172, 0.512] | 13.0 [6–14] |
| `lizard` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `○` | `●` | **0.278** | 0.231 | 0.278 [0.118, 0.470] | 14.0 [7–15] |
| `pycg` (measured Python subset) | `◐` | `◐` | `○` | `◐` | `◐` | `○` | `○` | `○` | `◐` | **0.278** | 0.308 | 0.275 [0.145, 0.405] | 14.0 [9–16] |
| `radon` (measured Python) | `○` | `○` | `○` | `◐` | `◐` | `○` | `○` | `○` | `●` | **0.222** | 0.192 | 0.221 [0.073, 0.425] | 16.0 [8–16] |

![Capability heatmap](paper_source/calc/out/figures/F_C1_capability_heatmap.png)
*Fig. 1. Architectural capability scores ($s_{t,d} \in \{0.0, 0.5, 1.0\}$) rendered as a 16-row (tool/mode) by 9-column (`D1`–`D9`) heatmap sorted by equal-weight Capability Coverage Index ($\text{CCI}_{\text{eq}} \in [0.222, 1.000]$); exact cell values match Table 26 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C1_capability_heatmap.png]`).*

Let $\mathbf{w} = (w_1, \dots, w_9) > 0$ be any non-negative dimension weight vector. The **Capability Coverage Index** is defined descriptively as:
$$
\text{CCI}(t; \mathbf{w}) = \frac{\sum_{d=1}^{9} w_d\, s_{t,d}}{\sum_{d=1}^{9} w_d} \in [0, 1] \tag{55}
$$
In Table 26, **Equal weights** set $w_d = 1$ ($\text{CCI}_{\text{eq}}$); **Priority weights** double the four core RepoLens research axes (`D1–D4`: $w_{1..4} = 2$, $w_{5..9} = 1$, $\text{CCI}_{\text{prio}}$); and a **Dirichlet Monte Carlo sensitivity check** draws $1,000$ normalized positive weight vectors (`seed=20260101`, Symmetric Dirichlet $\alpha=1$). Across all $1,000$ weight vectors, `RepoLens Full` stays rank 1 (`1.000` by design because no unimplemented negative cells exist along these 9 capability axes, **explicitly acknowledging that $\text{CCI}$ is an architectural scope rubric designed around this problem framing rather than an empirical performance test**), while the middle tier (`codeql` 0.556, `scip` 0.500, `aider_style` 0.500, `joern` 0.500, `sourcetrail` 0.500, `understand` 0.500, `semgrep` 0.500) exhibits strong rank sensitivity (`rank min 2` to `max 16`; mean Spearman rank stability vs. equal weights $\rho = 0.8549$, 5th percentile $0.4162$, minimum $0.0621$ when extreme weights concentrate on `D8` or `D9`). Note that single-purpose tools like `codeql` and `understand` exceed RepoLens in semantic *precision/depth* for compiled C++/Java when build systems are present—an advantage invisible to a pure breadth indicator like CCI and reflected explicitly in Sections 5.4 and 5.7.

---

## 5.3 Applicability Matrix and Fair-Comparison Controls

We compare RepoLens empirically *only* against tools applicable to each language $\times$ task cell (`collect_repolens_file_list` supplies identical filtered source paths and ignore rules to every runnable wrapper). Missing/inapplicable cells are never zero-imputed or benchmarked.

**TABLE 27.** Tool Applicability Matrix Across Languages and Tasks (`Supported`, `Partial`, `N/A`, or `NOT-RUN` with Explicit Reason).

| Tool | Symbols (All 7 Langs) | Refs / Calls | Complexity Metrics | Function Ranking | Status & Reason (`[src: T10_tool_availability.csv]`, `D-7-03`) |
|---|---|---|---|---|---|
| **`RepoLens Full / P1`** | **Supported** (7 langs) | **Supported** (Full; C++ `exp`) | **Supported** (7 langs) | **Supported** (`B0..B8`) | Measured on 42 repos (365s total CPU suite) |
| `ripgrep 16.0.0` | Partial (regex defs) | N/A | N/A | N/A | Measured on 42 repos |
| `Universal Ctags 6.1.0` | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`--fields=+KnS`) |
| `tree-sitter` tags | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`tree-sitter 0.25.2`) |
| `python_ast_oracle` | Exact (Python only) | N/A | N/A | N/A | Measured on 7 Python repos |
| `lizard 1.26.1` | N/A | N/A | **Supported** (7 langs) | N/A | Measured on 42 repos (`75,917` funcs) |
| `radon 6.0.1` | N/A | N/A | **Supported** (Python only) | N/A | Measured on 7 Python repos (`11,827` funcs) |
| `aider_style` (`nx 3.7`) | Via TS tags | Partial (file ref-graph) | N/A | File PPR (`B4a` / static) | Measured on 42 repos; `aider-chat` CLI `NOT-RUN` (no pkg / needs LLM API) |
| `PyCG 0.0.8` | N/A | **Partial** (Python only) | N/A | N/A | Micro-suite + `2/7` Python repos (`pytest-dev`, `httpx`); **crashed/failed on 5/7** (`click`, `rich`, `fastapi`, `typer`, `attrs`) |
| `SCIP` indexers | `NOT-RUN` | `NOT-RUN` | N/A | N/A | Not installed (compiler-specific node/go/jvm/clang toolchains outside bundled offline env) |
| `CodeQL` CLI | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Not installed; GitHub CodeQL licence prohibits third-party competitive benchmarking |
| `Joern` / `Semgrep` / `OpenGrok` | `NOT-RUN` | `NOT-RUN` | N/A / `NOT-RUN` | N/A | Heavy JVM/external analyzers not installed in offline benchmark image (`D-7-03`) |
| `Understand` / `Sourcetrail` | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Proprietary (`Understand`) / archived IDE (`Sourcetrail`), headless CLI unavailable |

---

## 5.4 Quantitative Difference Analysis ("How Different")

### (a) Definition-Set Overlap Across Languages, Oracle Verification, and Kind Ontology

Using strict/lenient line matching ($\tau=3$ default, Section 4.1), Table 28 reports official corpus-wide parity across all 42 repositories (`91,754` RepoLens definitions: functions, methods, classes, structs, interfaces, enums), and Table 29 adds the `EXPLORATORY/POST-HOC` all-pairs comparison across the 16 `dev` repositories (`[exp: exploratory_dev_study.json]`).

**TABLE 28.** Corpus-Wide Definition-Set Overlap vs. RepoLens Across All 42 Repositories (`[src: eval_symbols_final.json]`, `[calc: symbols_and_complexity.json]`).

| Baseline Tool | Scope ($K$ Repos) | RepoLens Syms | Baseline Syms | Matched ($\tau=3$) | $\text{BL\_Cov}(\text{RL})$ [95% Boot CI] | $\text{RL\_Cov}(\text{BL})$ [95% Boot CI] | Jaccard $J^{(3)}$ [95% Boot CI] |
|---|---|---|---|---|---|---|---|
| **`python_ast_oracle`** | 7 Python | 18,339 | 18,181 | **18,181** | **0.9914** [0.9751, 0.9984] | **1.0000** [1.0000, 1.0000] | **0.9914** [0.9753, 0.9984] |
| **`tree_sitter_tags`** | 42 (all 7 langs) | 91,754 | 88,257 | 83,495 | **0.9100** [0.8604, 0.9429] | **0.9460** [0.8915, 0.9872] | **0.8651** [0.7967, 0.9211] |
| **`Universal Ctags`** | 42 (all 7 langs) | 91,754 | 101,113 | 74,732 | **0.8145** [0.7565, 0.8691] | **0.7391** [0.6564, 0.8273] | **0.6326** [0.5567, 0.7231] |
| **`ripgrep`** (regex) | 42 (all 7 langs) | 91,754 | 40,684 | 35,878 | **0.3910** [0.2560, 0.5671] | **0.8819** [0.7797, 0.9527] | **0.3716** [0.2434, 0.5381] |

![Symbol overlap Jaccard by language](paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png)
*Fig. 2. Grouped horizontal/vertical comparison of definition-set Jaccard overlap ($J^{(3)} \in [0, 1]$) vs. RepoLens across 7 languages and 42 corpus repositories with 95% repo-cluster bootstrap error bars; aggregate corpus means equal `0.9914` (`python_ast_oracle`), `0.8651` (`tree_sitter_tags`), `0.6326` (`ctags`), and `0.3716` (`ripgrep`) per Table 28 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C5_symbol_overlap_jaccard.png]`).*

**TABLE 29.** `EXPLORATORY/POST-HOC` Pairwise Tool-vs-Tool Definition Overlap ($\tau=3$) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Pair ($A$ vs. $B$) | Scope ($n$) | Total $A$ | Total $B$ | Matched | Mean Jaccard [95% CI] | Mean Prec $P_{A\to B}$ [95% CI] | Mean Rec $R_{A\to B}$ [95% CI] |
|---|---|---|---|---|---|---|---|
| `python_ast_oracle` vs `repolens` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `python_ast_oracle` vs `tree_sitter_tags` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `ctags` vs `python_ast_oracle` | 2 Py | 3,099 | 3,098 | 3,098 | **0.9998** [0.9995, 1.0000] | 0.9998 [0.9995, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `repolens` vs `tree_sitter_tags` | 16 dev | 34,566 | 32,090 | 30,910 | **0.8137** [0.7161, 0.8946] | 0.8281 [0.7293, 0.9097] | 0.9791 [0.9519, 0.9994] |
| `ctags` vs `tree_sitter_tags` | 16 dev | 40,976 | 32,090 | 25,655 | **0.5892** [0.4492, 0.7291] | 0.6811 [0.5323, 0.8110] | 0.8107 [0.6990, 0.9044] |
| `ctags` vs `repolens` | 16 dev | 40,976 | 34,566 | 25,980 | **0.5361** [0.4013, 0.6792] | 0.7024 [0.5608, 0.8305] | 0.7295 [0.6021, 0.8458] |
| `ripgrep` vs `tree_sitter_tags` | 16 dev | 11,719 | 32,090 | 9,789 | **0.4821** [0.3091, 0.6602] | 0.8274 [0.7222, 0.9154] | 0.5591 [0.3685, 0.7497] |
| `repolens` vs `ripgrep` | 16 dev | 34,566 | 11,719 | 9,645 | **0.4505** [0.2730, 0.6425] | 0.4712 [0.2903, 0.6510] | 0.7992 [0.6800, 0.9060] |
| `ctags` vs `ripgrep` | 16 dev | 40,976 | 11,719 | 8,363 | **0.3524** [0.1773, 0.5427] | 0.4307 [0.2631, 0.6174] | 0.6950 [0.5482, 0.8338] |

![Dev symbol Jaccard heatmap](paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png)
*Fig. 3. `EXPLORATORY/POST-HOC` matrix heatmap of per-language mean definition Jaccard ($\tau=3$, $J^{(3)} \in [0, 1]$) comparing RepoLens vs. `tree_sitter_tags`, `Universal Ctags`, and `ripgrep` across all 16 `dev` repositories (highlights include JS `ctags` `0.205`, TS `ctags` `0.376`, Python `ast` oracle `1.000`, `[calc: calc_exploratory_summary.py -> out/figures/F_C8_dev_symbol_jaccard_heatmap.png]`).*

*Interpretation of Symbol Differences:* Against the independent exact Python `ast` oracle (`T2`), RepoLens achieves **100.0% recall** (`18,181 / 18,181` corpus; `3,098 / 3,098` dev) with slight over-extraction in edge-case corpus decorators (`158` extra definitions, Jaccard `0.9914 [0.9753, 0.9984]`). Across all 7 languages, differences stem cleanly from **ontology boundaries** rather than random noise:
1. **Universal Ctags over- and under-extraction (`J = 0.6326` corpus / `0.5361` dev):** Before wrapper filtering across the 16 `dev` repos, `ctags` emits `24,300` `constant` tags, `20,813` `property` tags, `9,492` `variable` tags, `3,327` `member` tags, `2,964` `macro` tags, `2,921` `field` tags, `1,239` `alias` tags, `849` `namespace` tags, and `847` `typedef` tags (`[exp: exploratory_dev_summary.json]`). Even after filtering to function/class equivalents, `ctags` still emits `6,435` JavaScript property/constant tags vs. RepoLens's `1,142` true functions/classes (`dev` JS mean Jaccard `0.205`) and `13,443` vs. `12,149` C++ symbols (`cpp` `0.408`), yet misses **`1,875` TypeScript arrow functions** (`dev` TS `ctags` recall vs. RepoLens `0.387`, Jaccard `0.376`).
2. **Tree-sitter tags vs. RepoLens (`J = 0.8651` corpus / `0.8137` dev):** Nearly identical on Python (`0.9998` corpus), Java (`0.9914`), and Go (`0.8534`), diverging primarily where RepoLens extracts anonymous/assigned TypeScript arrow functions (`J = 0.6665` corpus) and C preprocessor function-like declarations/macros (`J = 0.5739` corpus).
3. **Regex (`ripgrep`, `J = 0.3716` corpus):** Line-anchored regular expressions miss multi-line signatures, Java visibility-annotated methods (`0.041` vs `ctags` in dev Java), and TypeScript arrow definitions (`0.324` corpus). Tolerance $\tau$ sensitivity (`dev` mean Jaccard) is modest: tightening $\tau=3 \to \tau=0$ leaves `tree_sitter_tags` unchanged (`0.8137` $\to$ `0.8135`) and shifts `ctags` by `0.051` (`0.5360` $\to$ `0.4847`) due to decorator/doc-comment line conventions.

### (b) Output Volume and Structural Density per KLOC

Across all 42 corpus repositories (`2,596,622` code LOC / `3,274,156` total LOC; `17,547` parsed files out of `19,039`), RepoLens produces **`129,039` nodes** (`49.70` nodes/KLOC_code, of which `91,754` are symbol definitions = `35.34` defs/KLOC) and **`1,016,046` typed edges** (`391.30` edges/KLOC_code, including `666,187` calls, `456,401` resolved edges across all kinds, `45,658` imports, and `141,578` static `TESTS` links, `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). By contrast, `ctags` and `tree_sitter_tags` emit `0` edges, `0` complexity metrics, and `0` test links; `lizard` and `radon` emit `0` graph nodes/edges. Table 30 details the `EXPLORATORY/POST-HOC` per-language edge-kind and epistemic-status breakdown across the 16 `dev` repositories.

**TABLE 30.** `EXPLORATORY/POST-HOC` RepoLens Graph Output Volume per KLOC by Language Across the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n_{\text{dev}}$) | Code LOC | Nodes (/KLOC) | Total Edges (/KLOC) | Semantic Edges (/KLOC) | `CALLS` | `CONTAINS` | `TESTS` | `IMPORTS` | `REF` / `INH` / `IMP` | Resolved / Ambig / Dyn / Unres |
|---|---|---|---|---|---|---|---|---|---|---|
| C (2) | 32,722 | 1,531 (46.8) | 8,837 (270.1) | 7,377 (225.4) | 6,306 | 1,460 | 754 | 306 | 9 / 2 / 0 | 5,396 / 61 / 17 / 3,363 |
| C++ (2) | 143,040 | 13,899 (97.2) | 74,497 (520.8) | 60,973 (426.3) | 56,260 | 13,524 | 1,999 | 2,169 | 5 / 540 / 0 | 31,240 / 10,391 / 53 / 32,813 |
| Go (2) | 17,571 | 1,393 (79.3) | 9,248 (526.3) | 7,935 (451.6) | 6,516 | 1,313 | 888 | 516 | 0 / 0 / 15 | 4,229 / 1,472 / 14 / 3,533 |
| Java (2) | 618,860 | 17,511 (28.3) | 112,256 (181.4) | 95,502 (154.3) | 78,404 | 16,754 | 8,515 | 6,884 | 913 / 197 / 589 | 40,882 / 13,501 / 1,453 / 56,420 |
| JavaScript (3) | 84,834 | 3,115 (36.7) | 45,175 (532.5) | 42,210 (497.5) | 37,118 | 2,966 | 799 | 1,450 | 2,831 / 10 / 1 | 11,731 / 1,343 / 376 / 31,725 |
| Python (2) | 38,795 | 3,629 (93.5) | 18,651 (480.8) | 15,124 (389.8) | 8,995 | 3,527 | 2,727 | 953 | 2,276 / 173 / 0 | 10,941 / 3,210 / 63 / 4,437 |
| TypeScript (3) | 246,241 | 10,579 (43.0) | 127,620 (518.3) | 117,260 (476.2) | 81,504 | 10,360 | 22,631 | 7,424 | 5,266 / 427 / 8 | 60,699 / 11,209 / 456 / 55,256 |
| **Total Dev (16)** | **1,182,063** | **51,657 (43.7)** | **396,284 (335.2)** | **346,380 (293.0)** | **275,103** | **49,904** | **38,313** | **19,702** | **11,300 / 1,349 / 613** | **165,118 / 41,187 / 2,432 / 187,547** |

### (c) Reference and Call-Graph Disagreement: `native` vs. `naive_name` vs. `PyCG`

Across all **`666,187` syntactic call sites** in the 42-repo corpus (`[src: eval_calls_final.json]`, `[calc: symbols_and_complexity.json]`), `native` resolution produces **`155,386` resolved (`23.32%`)**, **`102,762` ambiguous (`15.43%`)**, **`4,164` dynamic (`0.63%`)**, and **`403,875` unresolved (`60.62%`)** edges—whereas `naive_name` emits `108,737` resolved, `136,370` ambiguous, and `421,080` unresolved edges. Per-language `native` resolved fractions range from `41.0%` (C), `36.7%` (Python), and `33.5%` (Go) down to `22.3%` (Java), `21.3%` (JavaScript), `18.5%` (TypeScript), and `18.5%` (C++, where resolution remains `experimental`). Critically, the majority of unresolved calls carry explicit typed explanations rather than silent failure: `NO_CANDIDATE` (`155,604`), `EXTERNAL_PACKAGE` (`91,768`), `BUILTIN_OR_STDLIB` (`62,430`), `MACRO` (`58,993`), `PARSE_PARTIAL` (`20,337`), `TEMPLATE_OR_GENERIC` (`14,743`), `THIS_REBINDING` (`1,752`), `REFLECTION` (`965`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `DYNAMIC_IMPORT` (`464`), and `EVAL_OR_EXEC` (`19`). Additionally, `native` resolves `17,476 / 45,658` imports (`38.28%`, `T4`) and links `141,578` static `TESTS` edges across all 7 languages.

On the controlled 26-call Python micro-benchmark (`[src: results/phase2/tables/T6_pycg_micro.csv]`), `native` attains point-estimate **$F_1 = 0.9286$** (`Prec=1.000`, `Rec=0.867`, `TP=13, FP=0, FN=2`), above `PyCG 0.0.8` ($F_1 = 0.7857$, `Prec=0.846`, `Rec=0.733`, `TP=11, FP=2, FN=4`) and `naive_name` ($F_1 = 0.7500$, `Prec=1.000`, `Rec=0.600`, `TP=9, FP=0, FN=6`; note this 26-call fixture has no bootstrap CIs): `native` resolves decorator and class-inheritance dispatch where `PyCG` missed them (`decorators 1.0 vs 0.667`, `inheritance 1.0 vs 0.0`), while `PyCG` handled higher-order callback arguments (`1.0 vs 0.667`).

**`EXPLORATORY/POST-HOC` Call-Site Confusion (`16 dev` repos, `275,103` calls, Table 31):** Paired call-by-call matching on the `dev` subset uncovers exact mechanics masked by aggregate counts (`[calc: exploratory_dev_summary.json]`):
- **Where `native` gains valid disambiguation:** `native` uniquely resolves **`12,242` calls** where `naive_name` stalls at `ambiguous` (using imports, `self/this`, class scope, and arity) plus **`6,490` calls** where `naive_name` returns `unresolved` (qualified aliases, constructors, header decls, chained calls).
- **Where `naive_name` over-links:** Conversely, `naive_name` emits `resolved` on **`4,965` calls** that `native` abstains on as `unresolved`, **`167` calls** that `native` flags `dynamic`, and **`157` calls** that `native` keeps `ambiguous`, plus **`458` exact destination conflicts** (`both_resolved_diff_dst`: 220 C++, 219 Java, 19 TypeScript) where a globally distinct same-named function happens to exist in an unrelated package/module.
- **Real-repo `PyCG 0.0.8` comparison (`click` & `pytest-dev`):** Even on the 2 Python `dev` repos where `PyCG` did not crash, `PyCG` emitted **`0` resolved edges on `click`** (vs. `1,876` distinct resolved `(src, dst)` pairs in `native`, `2,487` call edges) because Click's CLI decorator/entry-point architecture receives no external caller script; on `pytest-dev`, `PyCG` emitted only `82` call edges (`69` distinct pairs vs. `570` in `native`), yielding pair-set Jaccard **`0.0998`** (`58` shared, `11` destination conflicts). Full human-gold accuracy on real corpus edges remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 31.** `EXPLORATORY/POST-HOC` `native` vs. `naive_name` Call-Resolution Matrix Across `275,103` Calls on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n$) | Total Calls | `native` Res (%) | `naive` Res (%) | Agree Same-Dst | Both Res Diff-Dst | `nat` Res / `nai` Amb | `nat` Res / `nai` Unres | `nai` Res / `nat` Unres | `nai` Res / `nat` Dyn |
|---|---|---|---|---|---|---|---|---|---|
| C (2) | 6,306 | 3,079 (48.8%) | 2,133 (33.8%) | 2,124 | 0 | 922 | 33 | 0 | 0 |
| C++ (2) | 56,260 | 14,679 (26.1%) | 10,342 (18.4%) | 9,244 | 220 | 4,503 | 712 | 830 | 1 |
| Go (2) | 6,516 | 2,006 (30.8%) | 1,462 (22.4%) | 1,225 | 0 | 657 | 124 | 235 | 0 |
| Java (2) | 78,404 | 14,373 (18.3%) | 11,912 (15.2%) | 9,061 | 219 | 3,032 | 2,061 | 2,446 | 90 |
| JavaScript (3) | 37,118 | 5,397 (14.5%) | 5,687 (15.3%) | 5,061 | 0 | 303 | 33 | 548 | 76 |
| Python (2) | 8,995 | 3,267 (36.3%) | 1,877 (20.9%) | 1,846 | 0 | 587 | 834 | 30 | 0 |
| TypeScript (3) | 81,504 | 18,613 (22.8%) | 14,558 (17.9%) | 13,663 | 19 | 2,238 | 2,693 | 876 | 0 |
| **Dev Total (16)** | **275,103** | **61,414 (22.3%)** | **47,971 (17.4%)** | **42,224** | **458** | **12,242** | **6,490** | **4,965** | **167** |

### (d) Ranking Agreement: Function-Graph `B4` vs. Aider File-PPR `B4a` (`EXPLORATORY/POST-HOC`)

To quantify how differently function-level typed PageRank (`B4`) ranks code compared to Aider-style file-level reference PageRank (`B4a`), we compare both on the 16 `dev` repositories across two lenses (`[calc: exploratory_dev_summary.json]`): (i) **static global centrality** over files without queries, and (ii) **query-conditioned retrieval rankings** across `632` synthetic/docstring dev queries over identical pools. Note that these measure **structural rank agreement** only; retrieval effectiveness against human judgments remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 32.** `EXPLORATORY/POST-HOC` Rank Agreement Between RepoLens Retrieval Systems and Aider-Style File-PPR Across 16 `dev` Repositories (`632` queries, `[calc: exploratory_dev_summary.json]`).

| Comparison Pair | Granularity | Mean Kendall $\tau$ [95% CI] | Mean Spearman $\rho$ [95% CI] | Top-5 Overlap [95% CI] | Top-10 Overlap [95% CI] | Top-20 Overlap [95% CI] |
|---|---|---|---|---|---|---|
| Static File PPR (`RL file_adj` vs `aider_style`) | File ($n=16$) | **0.5131** [0.4739, 0.5515] | **0.5742** [0.5317, 0.6156] | 0.3625 [0.2625, 0.4625] | 0.4250 [0.3500, 0.5000] | 0.4656 [0.4031, 0.5313] |
| Query `B4` (fn PPR) vs `B2` (BM25F) | Function (`632` q) | **0.4553** [0.3875, 0.5306] | **0.5121** [0.4386, 0.5857] | 0.6151 [0.5700, 0.6604] | 0.6795 [0.6250, 0.7381] | 0.7479 [0.6834, 0.8133] |
| Query `B4` (fn PPR) vs `B3` (1-hop) | Function (`632` q) | **0.4407** [0.3948, 0.4896] | **0.5144** [0.4600, 0.5708] | 0.6077 [0.5577, 0.6582] | 0.6433 [0.5892, 0.6976] | 0.6658 [0.6124, 0.7202] |
| Query `B4a` (Aider PPR) vs `B2` (BM25F) | Function (`632` q) | **0.3980** [0.3294, 0.4643] | **0.4402** [0.3684, 0.5146] | 0.5530 [0.5183, 0.5944] | 0.5983 [0.5536, 0.6460] | 0.6463 [0.5979, 0.6994] |
| **Query `B4` (fn PPR) vs `B4a` (Aider PPR)** | **Function (`632` q)** | **-0.0716** [-0.1549, 0.0118] | **-0.0697** [-0.1667, 0.0285] | **0.4551** [0.4215, 0.4887] | **0.4833** [0.4468, 0.5223] | **0.4976** [0.4493, 0.5498] |

*Interpretation:* At file granularity, RepoLens's typed cross-file PPR exhibits moderate concordance with `aider_style` ($\tau = 0.5131$, $\rho = 0.5742$), because major architectural hubs attract references under both typed links and tag matches. Once conditioned on a specific query at function granularity, however, **`B4` and `B4a` diverge sharply** ($\tau = -0.0716$, top-10 overlap only `48.3%`). Why? In `B4a`, every function sitting inside a central utility file (`utils.py` or `index.ts`) inherits identical high `fppr_norm`, reordering pool tails indiscriminately by file popularity, whereas `B4` concentrates diffusion along specific caller–callee and inheritance chains anchored in the query seeds. Whether `B4` improves accuracy over `B4a` awaits human ground truth (`[PENDING-HUMAN-LABELS]`).

### (e) Cyclomatic Complexity Agreement and Counting-Rule Explanations

Across all 42 corpus repositories (`75,917` matched functions against `lizard 1.26.1` and `11,827` across 7 Python repos against `radon 6.0.1`, `[src: T5_complexity_agreement.csv]`, `[calc: symbols_and_complexity.json]`), RepoLens achieves strong pooled agreement with `lizard` (**$\rho_S = 0.8803$**, **exact match `90.9%`**, **MAD `0.3066`**; repo-weighted bootstrap $\rho_S = 0.9076$ `[0.8740, 0.9353]`, exact match **`92.5%` `[0.9018, 0.9442]`**), peaking in Go (`97.3%` exact, $\rho_S = 0.9485$) and Python (`94.8%` exact, $\rho_S = 0.9477$) and dipping lowest in Java (`83.2%` exact, $\rho_S = 0.7686$, MAD `0.7604`). Against Python `radon`, agreement drops to $\rho_S = 0.4252$, **`48.5%` exact**, MAD `1.2598` (repo bootstrap $\rho_S = 0.3899$ `[0.2417, 0.5071]`, exact `42.5%`).

**TABLE 33.** `EXPLORATORY/POST-HOC` Bland–Altman Complexity Dispersion (`RepoLens - Baseline`) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Tool & Language | Matched Funcs ($n$) | Mean Bias $\bar{\delta}$ | SD $s_\delta$ | 95% LoA (`[low, high]`) | MAE | Exact Match | `% RL > BL` | `% RL < BL` |
|---|---|---|---|---|---|---|---|---|
| **`lizard` — Overall (16 dev)** | 29,740 | **+0.0164** (mean repo) | — | **[-1.7490, +1.7817]** | 0.2456 | **91.26%** | 3.30% | 5.44% |
| `lizard` — C (2 dev) | 654 | -0.1546 | 0.7755 | [-1.6745, +1.3654] | 0.1569 | 91.50% | 0.12% | 8.39% |
| `lizard` — C++ (2 dev) | 8,855 | -0.0716 | 0.4733 | [-0.9992, +0.8561] | 0.0811 | 95.64% | 0.29% | 4.08% |
| `lizard` — Go (2 dev) | 944 | +0.0669 | 0.8743 | [-1.6466, +1.7805] | 0.2339 | 91.72% | 4.15% | 4.13% |
| `lizard` — Java (2 dev) | 11,064 | **+0.5644** | **2.4800** | **[-4.2966, +5.4253]** | **1.0283** | **77.66%** | **17.36%** | 4.98% |
| `lizard` — JS (3 dev) | 1,389 | -0.0548 | 0.3362 | [-0.7139, +0.6043] | 0.0720 | 94.30% | 0.64% | 5.05% |
| `lizard` — Python (2 dev) | 2,571 | -0.0646 | 0.3276 | [-0.7068, +0.5776] | 0.0651 | 94.76% | 0.03% | 5.21% |
| `lizard` — TypeScript (3 dev) | 4,263 | -0.0850 | 1.1802 | [-2.3982, +2.2282] | 0.1945 | 91.56% | 2.33% | 6.11% |
| **`radon` — Python (2 dev)** | 1,670 | **-1.2208** | 2.0076 | **[-5.1559, +2.7142]** | 1.2224 | **49.32%** | 0.04% | **50.64%** |

![Bland-Altman complexity differences](paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png)
*Fig. 4. `EXPLORATORY/POST-HOC` Bland–Altman scatter/interval plot of mean signed bias ($\bar{\delta} = m_{\text{RL}} - m_{\text{BL}}$ in cyclomatic complexity points) and 95% Limits of Agreement across 16 `dev` repositories (`lizard` overall `+0.0164`, Java `+0.5644`, Python `radon` `-1.2208`, `[calc: calc_capability_and_pareto.py -> out/figures/F_C7_complexity_bland_altman_dev.png]`).*

*Counting-Rule Sources of Disagreement (`[src: decision_points.yaml]` vs. `lizard`/`radon`):*
1. **Why RepoLens > Lizard in Java (`+0.564`, `LoA [-4.30, +5.43]`):** `picocli` and `retrofit` contain dense Java nested anonymous classes, lambdas, and multi-way ternary expressions inside outer methods. `decision_points.yaml` enforces a strict nested-boundary stop at inner `function`/`class` scopes (`boundary_types`), yet counts `ternary_expression`, `catch_clause`, `&&`, and `||` directly on AST subtrees, whereas `lizard`'s token scanner attributes or resets scopes differently around chained Java builder lambdas and generics.
2. **Why RepoLens < Radon in Python (`-1.221`, `50.6%` lower):** Primarily, our wrapper aggregates `radon` class blocks whose AST method nesting `radon` adds when summarizing class vs. function blocks, and secondarily, `radon` increments CC for every comprehension `for`/`if` generator clause, whereas `decision_points.yaml` (`python`) excludes comprehensions (`list_comprehension` omitted) and counts `elif_clause`, `except_clause`, `boolean_operator`, and `conditional_expression` per function body.

### (f) Failure-Mode and Partial-Parse Comparison

Tools diverge sharply when encountering real-world unbuildable or macro-heavy code (`T1_corpus_summary.csv`, `T9_robustness.csv`):
- **Preprocessor & Macro Failure (`C/C++`):** Pure `tree-sitter` without a C preprocessor sees **`739` partial files** across the corpus (`4.2%` of `17,547` parsed files), concentrated in **C (`clean_parse_rate = 0.783`)** and **C++ (`0.505`)**—reaching `0.1899` on held-out `spdlog` (`128/189` partial). `T9` documents the exact breakdown across audited partial units: `macro_invocation_at_decl` (`100` C++, `20` C), `other_syntax_or_macro` (`50` C++, `3` C), `preprocessor_conditional` (`45` C++, `6` C), `attribute_or_export_macro` (`4` C++, `3` C), and `grammar_limitation_ts_variance` (`4` TS). RepoLens's deterministic macro-neutralization retry cuts raw parse errors across the corpus from **`1,096` files down to `235` partial files** (e.g., `699 -> 161` dev C++, `257 -> 38` held-out C++, `97 -> 31` held-out C, `[calc: efficiency_and_scaling.json]`), rescuing AST spans while recording `PARSE_PARTIAL` explicitly on downstream edges (`20,337` unresolved calls attributed directly to `PARSE_PARTIAL`). By contrast, regex-based `ctags` silently emits corrupt or truncated tags across preprocessor `#ifdef` blocks, and AST-strict `radon` fails outright on syntax errors (`0` fallback).
- **Dynamic Language Interprocedural Failures (`PyCG` vs. RepoLens):** Whole-program assignment-graph solver `PyCG 0.0.8` crashed or timed out on **5 of 7 Python corpus repositories** (`click`, `rich`, `fastapi`, `typer`, `attrs`) due to unsupported Python 3.12+ syntax / metaprogramming / memory explosions, and produced `0` edges on `click` when run standalone (`[exp: exploratory_dev_study.json]`). RepoLens processes **all 42/42 repositories** without crash or timeout (`1.000` `coverage_code` across all 7 languages).

---

## 5.5 Efficiency, Scaling, Amdahl Decomposition, Break-Even $Q^*$, and Pareto Frontiers ("How Efficient")

All efficiency measurements obeyed uniform fairness rules: **identical file lists** (`collect_repolens_file_list`), **fresh subprocess per measurement**, **$\ge 3$ warm repeats** separated from cold Run 1, **process-tree peak RSS** (`psutil` 20 ms sampling), and explicit reporting of index/build vs. query phases. **Machine caveat:** every timing was recorded on **Windows 11 (`AMD64`, 12 logical CPUs, 16 GB RAM, Python 3.13.3)**; native CLI binaries (`ripgrep` Rust, `ctags` C) avoid Python interpreter startup (`~685 ms`) and Windows NTFS `CreateProcess` overhead that fall disproportionately on RepoLens.

### Absolute, Output-Normalized, Capability-Normalized, and Matched-Pair Cost Ratios

Across all 42 corpus repositories (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`), **RepoLens Full** exhibits a median warm indexing time of **`2,291.2 ms`** (`IQR 13,113 ms`, min `137.3 ms`, max `50,625.4 ms`; Phase 2 official `T7` row `repolens_p2` reports `2,262.0 ms`—a `29.2 ms` difference between `eval_efficiency_final.json` all-run aggregation and `T7_efficiency_baselines.csv` warm-median aggregation; both are reported transparently), median **Phase 1 (`repolens_p1`)** time **`1,356.2 ms`** (`53.6%` median share of Full, IQR `14.3%`), cold/warm ratio **`1.014`**, startup overhead **`685.4 ms`**, median throughput **`7.597` $\text{KLOC}_{\text{code}}/\text{s}$** (`IQR 4.375`, max `27.63`), median **peak RSS `83.4` MB** (`max 318.1` MB on large Java/TS/C++), and median SQLite index density **`402.6` KB/$\text{KLOC}_{\text{code}}$** (`12.68` MB median DB; P1 `221.5` KB/KLOC). Normalized by emitted graph volume, RepoLens produces a median of **`365.9` definitions/s** and **`3,779.2` typed edges/s**.

**TABLE 34.** Overall Wall-Clock, Memory, Throughput, and Capability-Normalized Cost Across Measured Offline Tools (`[src: eval_efficiency_final.json]`, `[calc: efficiency_and_scaling.json, capability_and_pareto.json]`).

| Tool / Mode | Measured Subset ($n$) | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) [IQR] | Output Rate (items/s) | $\text{ms} / \text{nonzero dim}$ | $\text{ms} / \text{CCI}_{\text{eq}}$ |
|---|---|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 matched | **57.0** [42.9] | **503.6** | **6.9** [—] | 6,905.6 | 11.40 | 171.09 |
| `Universal Ctags 6.1` | 42 matched | **168.3** [243.6] | **154.1** | **7.8** [—] | 9,289.1 | 28.05 | 432.75 |
| `radon 6.0.1` | 7 Python | 667.2 [491.2] | 56.2 | 36.2 [—] | 1,817.3 | 222.39 | 3,002.51 |
| `tree_sitter_tags` | 42 matched | 742.7 [409.1] | 38.3 | 34.9 [—] | 1,506.1 | 123.78 | 1,909.67 |
| `lizard 1.26.1` | 42 matched | 1,066.1 [1,303.2] | 25.3 | 31.0 [—] | 1,634.2 | 266.53 | 3,837.78 |
| `aider_style` (reimpl.) | 42 matched | 1,204.6 [2,258.9] | 20.6 | N/A | 844.1 | 150.57 | 2,409.11 |
| **`repolens_p1`** (ingest+AST+DB) | 42 all | **1,356.2** [—] | — | **74.2** [—] | — | 226.03 | 2,034.21 |
| **`repolens_full`** (all stages) | 42 all | **2,291.2** [13,113] | **7.60** [4.38] | **83.4** [97.9] | 365.9 defs / 3,779.2 edges | 254.58 | **2,291.23** |
| `pycg 0.0.8` | 2 Python dev (5 failed) | **24,292.1** [—] | **0.77** | 70.3 [—] | 82.4 | 4,858.41 | 87,444.46 |

**TABLE 35.** RepoLens Full Indexing Performance Stratified by Language and Codebase Size Bin (`42` repos, `[calc: efficiency_and_scaling.json]`).

| Stratum ($n$) | Total $\text{LOC}_{\text{code}}$ | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) | Clean Parse Rate | DB Density (KB/KLOC) |
|---|---|---|---|---|---|---|
| C (5) | 149,509 | 1,070.7 [1,230.1] | **13.35** | 62.8 | **0.764** | 244.8 |
| C++ (5) | 515,009 | 16,216.1 | **4.37** | 153.6 | **0.578** | 385.7 |
| Go (6) | 93,859 | 1,643.1 | 9.33 | 72.1 | 1.000 | 439.9 |
| Java (6) | 716,322 | 9,813.4 | 7.02 | 123.5 | 1.000 | 391.0 |
| JavaScript (7) | 188,001 | 2,051.4 | 9.56 | 79.9 | 1.000 | 451.1 |
| Python (7) | 474,227 | 5,181.4 | 6.52 | 95.6 | 1.000 | 334.2 |
| TypeScript (6) | 459,695 | 15,569.4 | 6.04 | 168.5 | 0.988 | 434.8 |
| Size `< 15K` / `15K–50K` / `> 50K` (large, $n=12$) | `>50K`: 1,946,549 | `>50K`: **27,012.1** [13,232] | `>50K`: **5.46** [2.53] | `>50K`: **246.7** [117.8] | `>50K`: 0.994 | `>50K`: 307.4 |

**Matched-Pair Cost Ratios (Table 36 & Fig. 5):** To compare like-for-like without aggregate-median distortion, we compute per-repository paired ratios $\rho_t(R) = t_{\text{RL}}(R) / t_X(R)$ with 10,000-replicate bootstrap 95% CIs (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). Unambiguously, **RepoLens Full is substantially slower** than pure taggers and regex scanners (`54.37x` vs. `ripgrep`, `19.40x` vs. `ctags`, `3.43x` vs. `tree-sitter tags`, `3.13x` vs. `lizard`, `2.45x` vs. `aider_style`). Even isolating `RepoLens P1` (stripping cross-file resolution) remains `8.90x` slower than `ctags` and `1.91x` slower than `tree-sitter tags`, because RepoLens runs SQLite persistence, FTS5 indexing, metrics extraction, and Python file-discovery I/O. Conversely, on the 2 Python repositories where `PyCG` ran cleanly (`pytest-dev`, `httpx`), **RepoLens Full is `12.8x` faster** than `PyCG` (`rho_t = 0.0779 [0.0509, 0.1049]`; `PyCG` takes `14.58x` RepoLens time) while avoiding `PyCG`'s 5/7 crash rate. *(Discrepancy note: official `T7b_like_for_like_pairs.csv` lists `pycg` median ratio `0.08x` vs. `"2 Python dev"` when the 2 succeeding repos in `eval_efficiency_final.json` are `pytest-dev` [`dev`] and `httpx` [`heldout`].)*

**TABLE 36.** Matched-Pair Wall-Time and Memory Ratios (`RepoLens / Baseline`) with 95% Bootstrap CIs (`[calc: efficiency_and_scaling.json]`).

| Baseline $X$ | Subset ($n$) | Full Wall Ratio $\rho_t$ Med [95% CI] | P1 Wall Ratio Med [95% CI] | Parse+Graph Ratio Med [95% CI] | RSS Memory Ratio Med [95% CI] |
|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 (all) | **54.37x** [35.64, 94.00] | 26.49x [19.34, 35.98] | 42.23x [31.21, 73.30] | 19.68x [14.72, 28.48] |
| `Universal Ctags 6.1` | 42 (all) | **19.40x** [14.80, 27.25] | 8.90x [7.38, 12.48] | 16.34x [11.97, 19.18] | 11.03x [10.27, 13.10] |
| `radon 6.0.1` | 7 (Python) | **7.77x** [4.04, 12.13] | 2.59x [2.06, 3.86] | 10.48x [3.91, 14.34] | 2.54x [2.06, 5.63] |
| `tree_sitter_tags` | 42 (all) | **3.43x** [2.72, 7.85] | 1.91x [1.53, 2.63] | 3.03x [2.47, 5.24] | 2.44x [2.29, 2.90] |
| `lizard 1.26.1` | 42 (all) | **3.13x** [2.35, 4.12] | 1.48x [1.20, 1.96] | 2.47x [1.85, 3.26] | 2.69x [2.42, 3.24] |
| `aider_style` | 42 (all) | **2.45x** [2.23, 3.09] | 1.27x [1.18, 1.47] | 2.05x [1.73, 2.45] | — |
| `pycg 0.0.8` | 2 (Py subset) | **0.078x** [0.051, 0.105] (`12.8x` faster) | 0.041x [0.026, 0.057] | 0.117x [0.103, 0.132] | 0.984x [0.894, 1.074] |

![Speed ratio forest plot](paper_source/calc/out/figures/F_C4_speed_ratio_forest.png)
*Fig. 5. Logarithmic forest plot of matched-pair indexing wall-time ratios ($\rho_t = t_{\text{RL\_Full}} / t_X \in [0.05, 100]$, vertical parity dashed line at $1.0\times$) with 95% bootstrap confidence intervals across 7 comparators matching Table 36 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C4_speed_ratio_forest.png]`).*

### Power-Law Scaling, Amdahl Stage Decomposition, Parallelism, and Incremental Speedup

Ordinary least squares on $\log_{10} t = a + b \log_{10} \text{LOC}_{\text{code}}$ (Eq. (48), Table 37, **Fig. 6**) distinguishes fixed-startup-bound scanners (`tree_sitter_tags` $b=0.342$, `ripgrep` $b=0.422$, `lizard` $b=0.631$, `ctags` $b=0.717$) from global graph builders (`aider_style` $b=0.922$, `RepoLens P1` $b=1.049$, **`RepoLens Full` $b=1.150$ `[1.017, 1.284]`, $R^2=0.883$**). Peak RSS scales sub-linearly at $b_{\text{RSS}} = 0.407$ (`[0.336, 0.478]`, $R^2=0.772$). The slightly super-linear exponent $1.150$ in `RepoLens Full` reflects cross-file symbol resolution and SQLite index insertion overhead growing faster than pure linear scanning on $>50\text{ KLOC}$ Java, TypeScript, and C++ repositories.

**TABLE 37.** Log–Log Code-Size Scaling Exponents ($\log_{10} y = a + b \log_{10} L$) Across 42 Repositories (`[calc: efficiency_and_scaling.json]`).

| System & Metric | Repos ($n$) | Intercept $a$ | Slope $b$ | 95% CI on $b$ | $R^2$ | Residual $\text{SD}_{\log_{10}}$ |
|---|---|---|---|---|---|---|
| `repolens_full` (Wall ms) | 42 | -1.5620 | **1.1504** | [1.0166, 1.2841] | **0.8831** | 0.2235 |
| `repolens_p1` (Wall ms) | 42 | -1.4143 | **1.0486** | [0.9402, 1.1570] | **0.9053** | 0.1812 |
| `aider_style` (Wall ms) | 42 | -0.9889 | **0.9221** | [0.8187, 1.0254] | **0.8905** | 0.1727 |
| `ctags` (Wall ms) | 42 | -0.9209 | **0.7167** | [0.6128, 0.8205] | **0.8295** | 0.1736 |
| `lizard` (Wall ms) | 42 | +0.2721 | **0.6311** | [0.5104, 0.7518] | **0.7363** | 0.2017 |
| `radon` (Wall ms) | 7 Py | +0.2341 | **0.5771** | [0.1719, 0.9824] | **0.7283** | 0.1830 |
| `ripgrep` (Wall ms) | 42 | -0.0791 | **0.4223** | [0.3263, 0.5183] | **0.6639** | 0.1605 |
| `tree_sitter_tags` (Wall ms) | 42 | +1.4186 | **0.3422** | [0.2846, 0.3999] | **0.7824** | 0.0964 |
| `repolens_full` (Peak RSS MB) | 42 | +0.2110 | **0.4069** | [0.3362, 0.4776] | **0.7718** | 0.1182 |

![Scaling exponent comparison](paper_source/calc/out/figures/F_C3_scaling_exponents.png)
*Fig. 6. Two-panel comparison showing OLS log–log wall-time scaling regressions ($\log_{10} t$ in ms vs. $\log_{10} \text{LOC}_{\text{code}}$ across 42 repositories) alongside estimated slope exponents $b \in [0.342, 1.150]$ with 95% $t$-intervals matching Table 37 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C3_scaling_exponents.png]`).*

**`EXPLORATORY/POST-HOC` Amdahl Decomposition (`16 dev` repos, Fig. 7):** Dissecting cold indexing time across RepoLens's six pipeline stages reveals why raw taggers remain faster (`[calc: exploratory_dev_summary.json]`):
- **`ingest`: `43.0%` mean (`47.6%` pooled, 95% CI `[35.3%, 50.8%]`)** — pure-Python line scanning, SHA-256 hashing, decoding, and test-path classification; `ripgrep` executes file scanning in multi-threaded compiled Rust.
- **`store_write`: `19.9%` mean (`18.1%` pooled, CI `[16.9%, 23.1%]`)** — atomic SQLite inserts (`nodes`, `edges`, `edge_resolutions`, `function_metrics`) + FTS5 triggers; `ctags`, `lizard`, `radon`, and `aider_style` do not persist relational SQLite + FTS5 indices.
- **`resolve`: `18.3%` mean (`17.9%` pooled, CI `[15.6%, 21.2%]`)** — import resolution, C3 MRO, CHA, receiver-type propagation, and `TESTS` linkage (`0%` of work in `ctags`/`tree-sitter tags`/`lizard`).
- **`metrics`: `6.9%` mean**, **`parse`: `6.8%` mean**, **`graph_build`: `4.9%` mean**. Notice that `parse + graph_build + metrics` (the direct AST computation comparable to `tree-sitter tags` + `lizard`) totals only **`18.6%` of RepoLens runtime**. By Amdahl's Law, speeding parsing up to infinity cannot accelerate RepoLens beyond $1 / (1 - 0.068) = 1.07\times$ unless Python `ingest` I/O and whole-graph SQLite serialization/resolution become incremental.

This Amdahl profile directly explains RepoLens's **parallel (`f1_jobs_scaling.csv`)** and **incremental (`T8_incremental_summary.csv`)** behavior (`[calc: efficiency_and_scaling.json]`):
1. **Parallel workers (`jobs in {1, 2, 4, 8}`):** Because Windows Python `ProcessPoolExecutor` incurs multi-hundred-millisecond spawn overhead, parallel parsing *slows down* small repos (`chi`: 109 files, `parse` speedup `0.22x` at 2–8 workers; total speedup `0.71x–0.73x`) and medium repos (`click`: 176 files, total `0.82x–0.92x`; `doctest`: 287 files, total `0.96x–1.01x`), yielding positive parse speedup only when parsing $\ge 500$ files (`hono`: 553 files, parse **`1.28x`** at 4 jobs; `picocli`: 1,415 files, parse **`1.32x`** at 4 jobs; total wall `0.99x` because `ingest`+`resolve`+`store_write` remain serial). This justifies the `auto` parallel threshold (`<=24` files serial).
2. **Incremental commits (`20` consecutive git commits + synthetic mutations):** Warm `ParseCache` hits slash parse latency down (`click` parse `371.0 ms`, `chi` `110.3 ms`, `doctest` `936.4 ms`) and produce **100% SHA-256 identical `graph_hash`**, yet overall end-to-end speedup caps at **`1.086x`** (`click`), **`0.988x`** (`chi`), **`1.149x`** (`doctest`), and **`1.07x–1.22x`** on synthetic edits on `click` (`T8`)—because `resolve` (`3,793.6 ms` on `click`) and `store_write` (`2,859.0 ms`) rebuild the full snapshot deterministically (Section 3.9).

![Stage timing Amdahl breakdown](paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png)
*Fig. 7. `EXPLORATORY/POST-HOC` stacked/grouped stage-share chart (`%` of cold indexing runtime) across six RepoLens pipeline stages (`ingest` 43.0%, `store_write` 19.9%, `resolve` 18.3%, `metrics` 6.9%, `parse` 6.8%, `graph_build` 4.9%) over 16 `dev` repositories with 95% bootstrap CIs (`[calc: calc_exploratory_summary.py -> out/figures/F_C9_dev_stage_amdahl.png]`).*

### Interactive Query Latency and Break-Even Analysis ($Q^*$)

Whereas indexing pays an upfront build cost ($2.29\text{ s}$ median full; $1.36\text{ s}$ P1), interactive querying shifts the balance (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`): across `990` queries on 22 `TRAINVAL` repositories, `B1` (`0.191 ms` p50), **`B2` (`0.216 ms` p50, `4.13 ms` p99)**, and `B3` (`0.418 ms` p50) execute **three orders of magnitude faster** than a fresh `ripgrep` CLI scan (`176.8 ms` p50, `568.7 ms` p95), while `B4` (`28.2 ms` p50) and `B4a` (`10.7 ms` p50) trade milliseconds for full-graph power iteration. Feature extraction over $M \le 300$ candidates (`91` runs / `199,098` rows) requires `477.1 ms/query` median. Applying Eq. (49), **break-even against repeated `ripgrep` scans occurs at median $Q^* = 14.06$ queries `[7.97, 29.38]`** for `B2` under full Phase 2 indexing (**`8.22` queries `[4.71, 11.05]`** under `repolens_p1`), `14.39` for `B0`, `14.58` for `B4a`, and **`16.42` `[8.61, 31.89]`** for `B4` (**Fig. 8**). In multi-query interactive exploration, audit sessions, or batched offline evaluation ($Q \approx 8\text{--}20$ per repo), upfront indexing amortizes below repeated CLI scanning; for $1\text{--}5$ ad-hoc grep queries, `ripgrep` dominates strictly.

![Break-even query count](paper_source/calc/out/figures/F_C6_retrieval_breakeven.png)
*Fig. 8. Break-even query count $Q^*$ (number of search invocations on log/linear vertical axis) required for RepoLens retrieval indices (`B0`, `B2`, `B4a`, `B4`) to amortize upfront Phase 2 Full or P1 indexing cost vs. repeated `ripgrep` CLI scans (`176.8 ms` p50) across 22 `TRAINVAL` repos (`B4` $n=19$; `[calc: calc_capability_and_pareto.py -> out/figures/F_C6_retrieval_breakeven.png]`).*

### Pareto Frontier Analysis: Cost vs. Capability and Cost vs. Agreement

Plotting median wall-clock time against capability coverage $\text{CCI}_{\text{eq}}$ across all 9 locally benchmarked tools (**Fig. 9**, `[calc: capability_and_pareto.json]`) cleanly separates non-dominated trade-offs from strictly dominated baselines:
1. **Capability–Cost Pareto Frontier:** Five configurations lie on the non-dominated frontier: **`ripgrep`** (`57.0 ms`, `CCI=0.333`), **`Universal Ctags`** (`168.3 ms`, `0.389`), **`aider_style`** (`1,204.6 ms`, `0.500`), **`repolens_p1`** (`1,356.2 ms`, `0.667`), and **`repolens_full`** (`2,291.2 ms`, `1.000`). Four tools are **strictly dominated** on this two-axis trade-off: `tree_sitter_tags` (`742.7 ms`, equal `0.389` CCI to `ctags` at $4.4\times$ higher wall time), `lizard` (`1,066.1 ms`, lower `0.278` CCI than `ctags` at $6.3\times$ cost), `radon` (`667.2 ms`, `0.222` on Python subset), and `pycg` (`24,292 ms`, `0.278` CCI on 2 Python repos—dominated simultaneously in time and capability).
2. **Symbol-Agreement–Cost Pareto Frontier:** When restricting evaluation strictly to syntactic symbol extraction parity vs. RepoLens (`35,878`–`83,495` matches), `ripgrep` (`57.0 ms`, `0.391`), `ctags` (`168.3 ms`, `0.815`), `tree_sitter_tags` (`742.7 ms`, `0.910`), and `repolens_p1` (`1,356.2 ms`, `1.000`) form an ascending frontier where higher AST fidelity purchases consistent increases in extraction precision/coverage (especially for TS arrow functions and Python exact oracle parity).

![Pareto cost vs capability](paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png)
*Fig. 9. Cost (median indexing wall time in ms, horizontal axis) vs. descriptive Capability Coverage Index ($\text{CCI}_{\text{eq}} \in [0, 1]$, vertical axis) showing the five-point Pareto frontier (`ripgrep`, `Universal Ctags`, `aider_style`, `repolens_p1`, `repolens_full`) and four dominated tools (`radon`, `tree_sitter_tags`, `lizard`, `pycg`, `[calc: calc_capability_and_pareto.py -> out/figures/F_C2_pareto_cost_vs_capability.png]`).*

---

## 5.6 Synthesis: What Is Different, How Different, and How Efficient

Table 38 distills the core comparative study into plain-language findings, Table 39 contrasts the Phase 6/7 Learning Workspace against workspace-documented comprehension/documentation aids (`IMPLEMENTED+NOT-USER-EVALUATED`, documented capabilities only), and the summary below records where RepoLens performs **worse**, **equal**, and **better**.

**TABLE 38.** Three-Column Synthesis of What Is Different, How Different, and How Efficient Across All Core Offline Methods.

| Comparator Tool / Family | What Is Different | How Different (Measured / `EXPLORATORY`) | How Efficient (42-Repo Corpus, Matched CIs) |
|---|---|---|---|
| **`ripgrep`** (`16.0.0`) | Regex line matcher; zero AST, zero graph edges, zero persistent index or ranking | Regex symbol misses (`39.1%` RL coverage; Jaccard `0.372` corpus / `0.451` dev); `0` calls/metrics | **RepoLens `54.37x` slower** upfront `[35.64, 94.00]` (`57.0 ms`); breaks even at **$Q^* = 14.06$ queries** (`0.216 ms` `B2` vs `176.8 ms` `rg` query) |
| **`Universal Ctags`** (`6.1.0`) | Flat regex/scanner tags with non-function bloat; zero edges, metrics, or ranking | Corpus `J=0.633`, dev `J=0.536`: `ctags` emits `54K+` const/prop/var tags on dev repos, yet misses `1,875` TS arrow functions | **RepoLens `19.40x` slower** `[14.80, 27.25]` (`168.3 ms`; `11.03x` RSS); `ctags` is Pareto-optimal for fast pure tag extraction |
| **`tree-sitter` tags** | AST tag emission without cross-file graph, edge status, metrics, or persistence | Closest symbol alignment (`J=0.865` corpus / `0.814` dev); differs mainly on TS arrow functions & C macro recovery | **RepoLens `3.43x` slower** `[2.72, 7.85]` (`742.7 ms`); `1.91x` slower for `P1`; parsing alone is only `6.8%` of RepoLens time |
| **`Python ast` oracle** | Standard-library single-language exact definition oracle; no cross-file graph | RepoLens achieves **`100.0%` recall** (`18,181/18,181` corpus; `3,098/3,098` dev, `J=0.9914` corpus / `1.000` dev) | Reference ground-truth check (negligible standalone Python AST cost) |
| **`lizard`** (`1.26.1`) & **`radon`** (`6.0.1`) | Standalone cyclomatic complexity counters; zero symbols/edges/retrieval | `lizard` matches **`90.9%` exact** ($\rho=0.880$; dev Java bias `+0.564` on nested lambdas/ternaries); `radon` `48.5%` exact ($\rho=0.425$, dev `-1.221` comprehensions/nesting) | **RepoLens `3.13x` slower** vs `lizard` `[2.35, 4.12]` and **`7.77x` slower** vs `radon` `[4.04, 12.13]`, while emitting full Graph IR + SQLite + FTS5 |
| **`aider_style`** (`nx 3.7`) | Unlabelled cross-file ref-graph PageRank for LLM prompt packing (`B4a`) | File-level static PPR agrees moderately ($\tau=0.513$), but query-level **`B4` vs `B4a` disagrees ($\tau=-0.072$**, top-10 `48.3%`); retrieval accuracy `PENDING` | **RepoLens `2.45x` slower** `[2.23, 3.09]` (`1,204.6 ms` matched); `1.27x` vs `P1` while producing typed function edges, complexity, and evidence |
| **`PyCG`** (`0.0.8`) | Whole-program Python flow/assignment solver; crashes on heavy modern repos | Micro-benchmark: `native` **$F_1=0.929$ vs `PyCG` $0.786$**; on dev repos `PyCG` crashed `5/7` corpus repos and emitted `0` edges on `click` | **RepoLens `12.8x` faster** (`0.078x` wall time `[0.051, 0.105]`, `24,292 ms` on 2 Py repos), equal RSS (`0.984x`) |
| **`naive_name`** (ablation) | Naive global symbol-name resolution inside RepoLens (no scopes/imports/types) | Micro $F_1=0.750$ vs `native` $0.929$; on 16 dev repos `naive` misses `18,732` `native` resolutions while over-linking `5,132` unres/dyn calls + `458` conflicts | Negligible resolver delta inside identical Phase 2 pipeline |
| **`CodeQL`/`Joern`/`Semgrep`/`SCIP`/`Understand`/`Sourcetrail`** | Compiler-backed (`CodeQL`, `SCIP`, `Understand`), CPG (`Joern`), or pattern (`Semgrep`) platforms | Higher compiler precision (`CodeQL`, `SCIP`, `Understand`), but lack built-in `BM25F`/LTR function retrieval & abstaining evidence bundles; `NOT-RUN` | Build-coupled & multi-GB DB overhead (`CodeQL`/`Joern` documented); RepoLens runs build-free under 83.4 MB median RSS |

**TABLE 39.** Documented Capability Comparison: RepoLens Learning Workspace vs. Workspace-Referenced Comprehension & Documentation Tools (`NOT-RUN` External Aids; Zero Effectiveness Claims).

| Aid / Reference System | Zero-LLM Core Operation | Preserves Source Files (No Header Injection) | Deterministic Line/Fn/File Lessons | Static Review Rules (69) & Suppression | Predict-Then-Reveal Quiz + Leitner | Concept & Interview Prep + Premise Check | Audit / Study Status |
|---|---|---|---|---|---|---|---|
| `CodeWiki` (MIT, documented) | No (LLM doc agents) | Yes (generates wiki/TechDocs) | Generated LLM prose | No | No | No | `NOT-RUN` (inspected in `docs/FOUR_REPO_IMPLEMENTATION_REPORT.md`) |
| `local-ai-generate-docs` (ISC, documented) | No (local LLM prompts) | No (`write-to-beginning-files`) | LLM header blocks | No (fragile-file metrics) | No | No | `NOT-RUN` (documented reference only) |
| `LocalRAG-Pro` (MIT, documented) | No (RAG + LLM chat) | Yes | Chunk snippets only | No | No | No | `NOT-RUN` (documented reference only) |
| `LocalLLM` (documented) | No (Ollama/LlamaIndex) | Yes | LLM Q&A only | No | No | No | `NOT-RUN` (documented reference only) |
| **RepoLens Learning Workspace** | **Yes** (Ollama strictly opt-in) | **Yes** (read-only on target repo) | **Yes** (AST templates + 11 sections) | **Yes** (69 rules; `DEP-002` bug noted) | **Yes** (12 generators; 5 Leitner boxes) | **Yes** (70 concepts, 160 Qs, 316 draft) | `IMPLEMENTED+NOT-USER-EVALUATED` (`F1/F2/F4` `DESIGNED`) |

### Explicit Accounting: Worse, Equal, and Better

- **Where RepoLens Is Worse (Measured with CIs):**
  1. **Raw symbol/regex/complexity scanning speed:** On 42 repos, `RepoLens Full` is **`54.37x` slower than `ripgrep`** (`[35.64, 94.00]`), **`19.40x` slower than `ctags`** (`[14.80, 27.25]`), **`3.43x` slower than `tree-sitter tags`** (`[2.72, 7.85]`), **`3.13x` slower than `lizard`** (`[2.35, 4.12]`), and uses `11.03x`–`19.68x` higher peak RSS (`83.4 MB` vs `7.8/6.9 MB`). Scaling is mildly super-linear ($b=1.150$ vs `0.342–0.717`). For small $Q < 8$ ad-hoc searches, `ripgrep` dominates on latency.
  2. **Incremental rebuild amortization & 100 KLOC `/ask` budget:** Despite `ParseCache` hashing, full-snapshot graph resolution & SQLite storage keep incremental git commits at only **`0.99x–1.15x`** speedup (`click`, `chi`, `doctest`). Additionally, the synthetic 100 KLOC `/ask` latency test (`test_ui_scale.py`) measured **`501.80 ms`**, failing its `<= 300.0 ms` budget on the reference Windows laptop.
  3. **Preprocessor-heavy C/C++ clean parse & semantics:** C clean parse (`0.783`) and C++ clean parse (`0.505`; `spdlog` `0.1899`) lag compiler-driven tools (`CodeQL`/`clang`), and C++ resolution remains `experimental` (`83.8%` synthetic fixture rate).
- **Where RepoLens Is Equal:**
  1. **Python syntactic symbol extraction:** Matches the exact Python `ast` oracle with **`100.0%` recall** across all 7 corpus repos (`J=0.9914`) and `1.0000` Jaccard on the dev subset—statistically tied with `tree-sitter tags` and `ctags`.
  2. **Cyclomatic complexity vs. `lizard`:** On 75,917 matched functions across 42 repos, achieves `90.9%` exact match (`92.5%` repo mean, `rho = 0.908`), essentially equivalent in Go (`97.3%`), Python (`94.8%`), and C++ (`93.6%`).
- **Where RepoLens Is Better:**
  1. **Unified multi-capability offline delivery on a single Pareto frontier (`CCI=1.000`):** Delivers polyglot symbol tables, status-labeled typed graphs (`CALLS/IMPORTS/INHERITS/IMPLEMENTS/REFERENCES/TESTS`), AST complexity, BM25F/PPR/LTR ranking (`0.216 ms` `B2` median query latency, breaking even vs `ripgrep` at $Q^* \approx 14.1$ queries), deterministic evidence bundles, and educational inspection tools in one build-free FOSS pipeline (`83.4 MB` median RSS).
  2. **Robustness and efficiency vs. Python interprocedural analyzer (`PyCG`):** Succeeds on `42/42` repos including all `7/7` Python repos where `PyCG 0.0.8` failed on `5/7`, runs **`12.8x` faster** on the `2` succeeded Python repos (`[0.051, 0.105]` ratio), and achieves higher point-estimate $F_1$ than both `PyCG` (`0.786`) and `naive_name` (`0.750`) on the 26-call Python micro-benchmark ($F_1 = 0.929$).
  3. **Epistemic transparency vs. heuristic ref-graphs (`naive_name`, `aider_style`):** Instead of collapsing all references into unlabeled file weights or over-confident name matches (`5,132` false `naive_name` resolutions/dynamic hits prevented in dev), RepoLens isolates `ambiguous`, `dynamic`, and typed `unresolved` reasons alongside `41.0%–18.5%` resolved calls and static `TESTS` links (`141,578` edges). *(Crucial caveat: whether this structural fidelity improves human-judged retrieval `NDCG@10` or corpus call precision awaits `PENDING-HUMAN-LABELS`.)*

---

## 5.7 Threats Specific to the Comparative Study

1. **Tool-Scope & Pipeline Mismatch:** Comparing end-to-end RepoLens (I/O discovery, AST, complexity, resolution, SQLite FTS5) against stateless single-purpose CLIs (`ripgrep`, `ctags`, `lizard`) compares dissimilar scopes; we mitigate this via `repolens_p1`, parse+graph isolation, Amdahl stage shares, and capability normalization ($\text{ms/CCI}$), yet Python interpreter startup (`~685 ms`) remains inseparable from pure subprocess comparisons.
2. **Kind Mapping Harmonization:** Filtering `ctags` raw tags (`24,300` constants, `20,813` properties) into comparable `function`/`class` buckets penalizes `ctags` precision whenever object properties or macros overlap syntactic ranges; conversely, RepoLens counts arrow expressions as functions in TS while `ctags` does not.
3. **Unrun External Platforms (`NOT-RUN`):** Omitting `CodeQL` (licence restriction), `SCIP`, `Joern`, `Semgrep`, `OpenGrok`, `Understand`, `Sourcetrail`, and upstream `CodeWiki`/`LocalRAG-Pro`/`LocalLLM` from live runtime execution restricts empirical Pareto plotting to 9 locally measured modes; Table 26 and Table 39 qualitative cells reflect reviewed workspace documentation rather than local execution.
4. **Subset & Small-$N$ Constraints:** Only Python has an exact AST oracle (`7` repos; `2` in `dev`), `radon` applies only to Python (`7` repos), and `PyCG` completed on only `2` Python repos (`n=2` wide CI `[0.051, 0.105]`), preventing corpus-wide cross-tool call-graph extrapolation beyond Python.
5. **Post-Hoc `dev`-Only Fine-Grained Comparisons:** Pairwise tool Jaccard, `native` vs `naive_name` & `pycg` edge overlaps, `B4` vs `B4a` correlations, Bland–Altman LoAs, and Amdahl stage splits (`D-7-01`) were performed after Phase 2–3 results strictly on the 16 `dev` repos; generalization to held-out repos is inferred, not directly re-benchmarked, and corpus call precision, retrieval `NDCG@10`, and user learning outcomes remain **`[PENDING]`**.
6. **Configuration & OS Bias:** Default CLI flags (`ctags --fields=+KnS --extras=+q`, `lizard` defaults, `aider_style` reimplemented over `tree-sitter` tags + `networkx 3.7` rather than live `aider-chat`) on Windows 11 NTFS cannot predict Linux build-server performance or tuned multi-daemon server deployments.


---

# 6. RQ-B Protocol Status, Evidence Audit Design, Learning Application, and Discussion

Whereas Section 5 reported measured structural extraction, complexity, and efficiency findings (RQ-A1–RQ-A3), **RQ-B** tests whether typed repository graph features ($\mathbf{x}_G$) measurably improve supervised function-level retrieval (`NDCG@10`), and **H3 (`E8`)** evaluates the factual accuracy of deterministic `O17` evidence bundles. As verified at HEAD `9fb4c41` (`results/phase4/tables/T-B2_e1_main_systems.csv`, `bench/questions/*.yaml`, `repolens exp check-preconditions`: `ready_for_final = false`), **zero human-authored questions (`0/30` repos) and zero real-label RQ-B retrieval or H3 audit numbers exist**. Accordingly, Section 6.1 records verified synthetic plumbing checks (`IMPLEMENTED+SYNTHETIC-ONLY`) and presents the empty `T-B1`–`T-B15` reporting schemas (`[PENDING: human labels required]`); Section 6.2 summarizes the `H3`/`E8` evidence-audit protocol; Section 6.3 ties retrieval latency to interactive break-even $Q^*$; Section 6.4 documents the Phase 6–7 offline UI and Learning Workspace (`IMPLEMENTED+NOT-USER-EVALUATED`, with UI screenshots **Fig. 10**–**Fig. 15** and zero learning-outcome claims); and Section 6.5 provides the integrated discussion, limitations, ethics/privacy/licensing statement, future roadmap, reproducibility guide, and availability placeholder.

---

## 6.1 RQ-B Pre-Registered Experimental Status and Templates (`T-B1`–`T-B15`)

### Infrastructure Status and Synthetic Sanity Validation (`[SYNTHETIC]`)

All software machinery required to run Phase 4—locked 41-feature schema `1.0.2` (`81860d5e8db45b9e`), candidate pool `A5` (`max_candidates=300`), stratified splits `22 TRAINVAL / 8 TEST / 12 WEAK_ONLY` (`bench/splits.json`, `sha256: 98A770...`), nested 5×4 repo-grouped cross-validation, three learners (`lr`, `lgbm_gbdt`, `lgbm_ranker`), within-query and cross-pool permutation controls (`C1`, `C1b`), edge-dropout/cross-resolver degradation (`E4`), two-stage cluster bootstrap/Holm/MDE statistics, and `--final` guardrails—is implemented in `src/repolens/`. Table 40 reports synthetic pipeline checks (`[src: results/phase4/dev/synthetic_controls.json]`) generated over planted synthetic feature matrices using Logistic Regression (`lr`). **These synthetic metrics verify software plumbing and invariant checks only; they provide zero empirical evidence regarding RQ-B.** *(Note also that unit test execution of `tests/unit/test_rank.py`, `test_exp_stats.py`, and `tests/integration/test_phase4_synthetic_e2e.py` currently fails collection in `.venv` because `numpy`, `scipy`, `scikit-learn`, and `lightgbm` optional extras are absent in this environment; §0.8.)*

**TABLE 40.** `[SYNTHETIC]` Plumbing Sanity Verification of Phase 4 Controls, Edge-Kind Ablation (`E3`), and Degradation (`E4`) (`[src: results/phase4/dev/synthetic_controls.json]`).

| Synthetic Regime / Condition | Primary Metric (`NDCG@10`) `[SYNTHETIC]` | Delta vs. `B6` `[SYNTHETIC]` | Diagnostic Check Verified |
|---|---|---|---|
| `planted`: `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** | 0.3821 vs **0.8984** | **+0.5162** | Learner recovers planted structural signal in `x_G` |
| `planted`: `C1` (within-query `x_G` shuffle) / `C1b` (cross-pool) | 0.4052 / 0.4185 | +0.0231 / +0.0364 | Placebo collapse confirms no label/row memorization |
| `null` (zero true signal): `B6` vs `B7` (`C1 = 0.4052`) | 0.4403 vs 0.4227 | -0.0177 | No spurious positive bias under null |
| `label_shuffled`: `B6` vs `B7` (`C1 = 0.4515`) | 0.4211 vs 0.4356 | +0.0145 | Permutation symmetry verified |
| `planted E3`: `CALLS`-only (`delta_vs_all = 0.000`) | **0.8984** (`MRR1=1.000`) | +0.5162 (`[0.460, 0.570]`) | Selective recovery of decisive edge kind (`CALLS`) |
| `planted E3`: `IMPORTS`-only (`delta_vs_all = -0.4757`) | 0.4227 (`MRR1=0.394`) | +0.0405 (`[-0.047, +0.136]`) | Edge-kind masking isolates inactive structural channel |
| `planted E4`: dropout `0%` $\to$ `20%` $\to$ `40%` (`n=40` q) | `0.8984` $\to$ `0.8657` $\to$ `0.7985` | `+0.516` $\to$ `+0.484` $\to$ `+0.416` | Monotonic degradation curve verified |

### Pre-Registered RQ-B Reporting Templates (`T-B1`–`T-B15`)

Tables `T-B1` through `T-B15` (`[src: results/phase4/tables/T-B*.csv]` and `[src: results/phase4/dev/tables/T-B*.csv]`) define the exact locked reporting structure populated when `repolens exp --stage final` executes. Every empirical result cell remains **`[PENDING: human labels required]`** until external human authoring (`bench/questions/*.yaml`), blind relevance grading (`bench/labels/final.jsonl`), split freezing (`bench/FROZEN.lock`), and signed `docs/ANALYSIS_PLAN.md` verification complete (`test_access.log`: `164 B`, unchanged).

**TABLE 41 (`T-B1`).** Benchmark Corpus Composition, Frozen Split Allocation (`22 TRAINVAL / 8 TEST`), and Pending Annotation Counts (`[src: results/phase4/tables/T-B1_benchmark_summary.csv]`).

| Split Cohort & Language Breakdown | Repositories | Questions Authored | Judged Queries |
|---|---|---|---|
| **`TRAINVAL` Folds 0–4 (`22` repos)** | `c`: `jansson` (f1), `llhttp` (f0); `cpp`: `doctest` (f3), `yaml-cpp` (f2), `fmt` (f4); `go`: `testify` (f0), `chi` (f1), `viper` (f2), `zap` (f3); `java`: `retrofit` (f0), `spark` (f1), `moshi` (f2), `gson` (f4); `js`: `sinon` (f0), `express` (f3), `yargs` (f4); `py`: `click` (f1), `httpx` (f2), `pytest-dev` (f3); `ts`: `zustand` (f0), `immer` (f1), `hono` (f4) | `0` `[PENDING]` | `0` `[PENDING]` |
| **`TEST` Held-Out (`8` repos)** | `c`: `libuv`; `cpp`: `spdlog` (`D-5-13` partial exc.); `go`: `cobra`; `java`: `javapoet`; `js`: `axios`; `py`: `rich`, `typer`; `ts`: `ky` | `0` `[PENDING]` | `0` `[PENDING]` |
| **Total Benchmark (`30` repos)** | 5 Python, 5 Java, 5 Go, 4 JS, 4 TS, 4 C++, 3 C (+12 `WEAK_ONLY` omitted from human pool) | `0` (Target 240–300) | `0` `[PENDING]` |

**TABLE 42 (`T-B2`, `T-B3`, `T-B4`).** Consolidated Pre-Registered Confirmatory Endpoints (`E1` Main Comparison, Holm–Bonferroni Tests, and `E2` Placebos).

| Table / Group | System / Hypothesis | Queries | `NDCG@10` | `MRR@all` / `d` | `Recall@10` / Boot 95% CI | `Recall@20` / Wilcoxon $p$ | `P@5` / Holm $p$ |
|---|---|---|---|---|---|---|---|
| **`T-B2` (`E1`)** | `B0` / `B1` / `B2` / `B3` / `B4` / `B4a` / `B5` (unsupervised) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B2` (`E1`)** | `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** (OOF `TRAINVAL` & `TEST`) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B3` (Holm)** | `H1` (`B7 - B6`) / `H1b` (`B7 - B3`) / `H1c` (`B7 - B4`) | `[PENDING]` | $\Delta=$ `[PENDING]` | $d=$ `[PENDING]` | CI `[PENDING]` | $p=$ `[PENDING]` | $p_{\text{Holm}}=$ `[PENDING]` |
| **`T-B4` (`E2`)** | Controls: `B6`, `B7`, `C1` (5-seed within-query `x_G` perm.), `C1b` | `[PENDING]` | `[PENDING]` | $\Delta_{\text{B6}}=$ `[PENDING]` | — | — | — |

**TABLE 43 (`T-B5`–`T-B15`).** Pre-Registered Ablation, Stratification, Dense, Pooling, Robustness, and Transfer Table Inventory (All Result Cells **`[PENDING: human labels required]`**).

| Template ID | Columns in Locked CSV Schema (`results/phase4/tables/`) | Planned Strata / Rows | Status |
|---|---|---|---|
| **`T-B5`** (`E3` Edge Kinds) | `Variant`, `NDCG@10`, `Delta_vs_ALL`, `CI_vs_ALL`, `Delta_vs_B6` | Single-kind & leave-one-out (`CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS`; note `OVERRIDES` absent per `D-7-03`) | `[PENDING]` |
| **`T-B6`** (`E4` Degradation) | `View_Condition`, `NDCG@10`, `MRR`, `Delta_vs_B6`, `CI_vs_B6` | Dropout `{0%,20%,40%,60%}` $\times$ `{random, by_kind, by_status}` + `{native, naive_name, pycg}` (`P-same` & `P-deploy`) | `[PENDING]` |
| **`T-B7`** (`E5` Query Strata / `H2`) | `Stratum`, `Queries`, `B7_NDCG10`, `B6_NDCG10`, `Delta`, `Boot_95CI` | `identifier_bearing` vs `non_id`; `single_file` vs `multi_file` (`>=2` gold files); 6 categories + interaction contrast CI | `[PENDING]` |
| **`T-B8`** (`E5` Language Strata) | `Stratum`, `Queries`, `B7_NDCG10`, `B6_NDCG10`, `Delta`, `Boot_95CI` | All 7 languages + resolution-quality tertiles | `[PENDING]` |
| **`T-B9`** (`X2` Feature Grid) | `Subset`, `Features`, `NDCG@10`, `MRR`, `Recall@10` | `{L, L+C, L+R, L+G, L+C+R, L+C+G, L+R+G, L+C+R+G}` (`8` to `41` features) | `[PENDING]` |
| **`T-B10`** (`X3` LOLO Transfer) | `HeldOut_Language`, `Repos`, `Queries`, `B6_NDCG10`, `B7_NDCG10`, `Delta` | Languages with $\ge 3$ `TRAINVAL` repos (`go, java, js, py, ts`) | `[PENDING]` |
| **`T-B11`** (`E7` Dense / `H3_dense`) | `System`, `NDCG@10`, `MRR`, `Delta_vs_B6d` | `B5` (`e5-small-v2`), `B6d` (`L+C+R+D`), `B8` (`L+C+R+G+D`) | `[PENDING]` |
| **`T-B12`** (`E6` Pooling Bounds) | `Metric_or_Condition`, `Value`, `Note` | `PoolRecall@K` ($K\in\{20,50,100,300\}$), `C2` (`bm25only`), `fixed_pool` vs `end_to_end`, `unindexed_gold > 30%`, `Judged@10` | `[PENDING]` |
| **`T-B13`** (`X1`/`X5` Learners) | `Learner_or_Regime`, `B6_NDCG10`, `B7_NDCG10`, `Delta`, `B7_MRR`, `Scope` | `lr`, `lgbm_gbdt`, `lgbm_ranker`, `lgbm_reg`, plus `X5` weak supervision on `train+weak_only` & `X8` exploratory `B6f/B7f` | `[PENDING]` |
| **`T-B14`** (`X6` Importance) | `Method`, `Family_or_Feature`, `Importance_or_Drop`, `Detail` | Grouped family permutation drop (`L,C,R,G`), LR standardized coefs, LGBM gain importance | `[PENDING]` |
| **`T-B15`** (`E9` & `X7`) | `Section`, `ID_or_Status`, `Repo_or_Repos`, `Baseline`, `Target_or_B7` | `E9` SWE-bench screened (`11` repos / `425` instances verified `[src: results/phase4/dev/e9.json]`; evaluation `[PENDING: clones absent]`) + `X7` error cases | `[PENDING]` |

### Conditional Interpretation Commitments (Pre-Registered Decision Criteria)

1. **Conditional Scenario A — Hypotheses Supported:** Should `H1` (`B7 > B6`), `H1b` (`B7 > B3`), and `H1c` (`B7 > B4`) all reject their nulls after Holm correction ($p_{\text{Holm}} < 0.05$) on the `22` `TRAINVAL` repositories with concordant positive differences on the `8` held-out `TEST` repositories, while `C1` within-query `x_G` permutation collapses toward `B6` and `E6` fixed-pool gains remain intact above lexical pool expansion (`C2`), we would conclude that typed polyglot graph structure provides non-redundant ranking signal beyond identifier/field matching (`L, C, R`), raw structural diffusion (`B3, B4`), and parameter count. Edge-kind ablations (`E3`) and degradation sweeps (`E4`) would then pinpoint which relations (`CALLS` vs. `IMPORTS`/`TESTS`/`INHERITS`) sustain ranking effectiveness under partial static analysis.
2. **Conditional Scenario B — Mixed / Regime-Conditional Evidence:** Should overall `H1` fail confirmatory Holm rejection ($p_{\text{Holm}} \ge 0.05$ or effect size below planning MDE $0.057$), or should `B8` vs. `B6d` narrow structural marginal gains once dense similarity (`D1/D2`) enters the feature vector (`H3_dense`), we will report the global hypothesis test cleanly as inconclusive/conditional and evaluate the pre-registered `H2` interaction contrasts (`T-B7`, `E5`). Positive gains confined to non-identifier queries or multi-file dependency chains would justify invoking graph features selectively where lexical signals under-specify architectural relevance.
3. **Conditional Scenario C — Hypotheses Not Supported / Null Result:** Should `B7` fail to surpass `B6`, `B3`, or `B4` across both OOF `TRAINVAL` and `TEST` cohorts, fail to separate from `C1` dimensionality controls, or derive its apparent lift entirely from `A5` union candidate expansion (`E6`), we will publish the null finding verbatim without post-hoc feature tuning or unplanned changes on `TEST`—recognizing that BM25F plus AST/file features (`B6`) or unsupervised diffusion (`B4`) suffice for function lookup while RepoLens's Graph IR retains structural value for dependency auditing, review rules, and evidence tracing.

---

## 6.2 Deterministic Evidence Bundle Validity (`H3` / `E8`)

Independent of retrieval ranking metrics, secondary hypothesis **`H3` (`E8`, `O18`)** evaluates the factual accuracy of RepoLens's deterministic evidence bundles (`Section 3.14`). All sampling, blind HTML audit packing, and scorer scripts exist (`src/repolens/audit/sample.py`, `pack.py`, `score.py`), awaiting `B7` OOF top-3 predictions (`PENDING-HUMAN-LABELS`):
- **Stratified sampling (`audit/sample.py`):** Draws `150` bundles (`100` minimum acceptable floor) strictly from `TRAINVAL` OOF top-3 `B7` candidates stratified by `language` $\times$ `path_length in {1, 2, 3, none}` $\times$ `weakest_edge_confidence in {high, medium, low}` $\times$ `tier in {resolved, possible, none}`, with `25%` double-annotated overlap for inter-auditor Cohen's $\kappa$.
- **Blind auditing & metrics (`audit/score.py`):** Human auditors grade every path edge against repository source lines (`CORRECT`, `WRONG_TARGET`, `NO_SUCH_EDGE`, `CANNOT_DETERMINE`) and every rendered template statement (`SUPPORTED`, `UNSUPPORTED`, `CANNOT_DETERMINE`), reporting edge precision by confidence tier (`high`/`medium`/`low`), path validity rate, unsupported-statement fraction, and `NO_RESOLVED_PATH` abstention precision with **Wilson score 95% intervals (`Eq. (53)`)** and repository-cluster bootstrap CIs.

---

## 6.3 Retrieval Query Efficiency Summary (`R5`, Coupled to Section 5.5)

Across `990` measured queries on the `22` `TRAINVAL` repositories (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`), RepoLens trades upfront indexing (`2,291.2 ms` full; `1,356.2 ms` P1) for fast offline querying:
- **Lexical/BM25F retrieval latency (`p50` / `p95` / `p99`):** `B1` (`0.191 / 1.760 / 3.237 ms`), **`B2` (`0.216 / 1.891 / 4.125 ms`)**, `B3` (`0.418 / 3.110 / 6.244 ms`), and `B0` (`5.961 / 33.451 / 58.078 ms`).
- **Graph-diffusion PPR latency:** `B4a` file PPR (`10.660 / 68.530 / 86.292 ms`) and **`B4` function PPR (`28.211 / 360.245 / 539.904 ms`)**—increasing steeply at `p99` on dense Java/TS graphs due to iterative PageRank (`max_iter=40`) over `|V_fn|` nodes.
- **Supervised feature extraction batch latency:** Extracting all 41 features (`+B2` score) over $M \le 300$ pooled candidates (`91` batch runs / `199,098` candidate rows) takes median **`477.13 ms/query`**. Under repeated multi-query analysis, `B2`/`B3` break even against repeated `ripgrep` CLI scans (`176.8 ms` p50) at **$Q^* = 14.06$ queries** (full index, `Eq. (49)`) or **$8.22$ queries** (P1 index), whereas interactive per-query LTR (`B7`) incurs an additional `~0.48 s` of feature-engineering work unless cached on disk—mirroring the elevated `501.80 ms` p95 latency observed on `tests/integration/test_ui_scale.py` (`Section 3.17k`).

---

## 6.4 The Learning Application: Verification Boundaries, Status, UI Screenshots, and Pedagogy

Extending Section 3.17, the Phase 6–7 local web application (`repolens ui`, `repolens demo`) turns the immutable `GraphIR` into an interactive learning environment structured around active pedagogy—**predict-then-reveal quizzes**, **spaced repetition with immediate evidence feedback**, and **self-explanation checklists (`explain_back`)**—explicitly framed around students and newcomers studying unfamiliar or AI-assisted codebases locally without leaking code to external LLM APIs. Crucially, **all educational and interactive capabilities hold status `IMPLEMENTED+NOT-USER-EVALUATED`**, and RepoLens strictly refrains from claiming machine "understanding" of programmer intent, AI-authorship detection, automated essay grading, or demonstrated educational improvement without running `F4` / `O21` (`[PENDING]`).

### Verification Guarantees vs. Strict Boundaries

Table 44 enumerates exactly what each product-layer subsystem verifies deterministically from `GraphIR` versus what it strictly cannot verify, and Table 45 summarizes the current verification status of every Phase 6–7 feature.

**TABLE 44.** Strict Capability Boundary: What Each Phase 6–7 Feature Verifies Deterministically vs. What It Cannot Verify (`src/repolens/learn/`, `ask/`).

| Feature / Workspace Tab | Deterministic Mechanism | What It Verifies Strictly (`GraphIR` / AST) | What It Strictly Cannot Verify or Claim |
|---|---|---|---|
| **Line & Range Explainer (`explain_line.py`)** | Deepest `tree-sitter` node dispatch + scope chain + AST reads/writes templates (`0.00%–3.34%` generic fallback on `7 dev` repos). | Syntactic AST node kind, exact byte/line range, enclosing scope hierarchy, syntactic variable reads/writes, `PARSE_PARTIAL` flags. | Developer design intent, domain correctness, algorithmic complexity bounds, or semantic preconditions not written in syntax. |
| **Function, Class & File Lessons (`explain_function.py`, `explain_file.py`)** | 11-section lesson builder: verbatim signature/docstring, heuristic role tags, side-effect lists, callers/callees by resolution status, PageRank & complexity share (`Eq. (39)`). | Verbatim source signature/docstring, deterministic metrics (`CCN`, `max_nesting`, `LOC`), resolved vs. unresolved/ambiguous call inventories. | True runtime side effects across indirect/aliased dispatch, business invariants, or complete test coverage beyond static `TESTS` links. |
| **Architecture, Flow Tracer & Wiki (`architecture.py`, `wiki.py`, `impact.py`)** | 7-layer inference (`path`/decorator rules), bounded flow BFS (`max_depth=5`, `max_steps=24`) across `7` web frameworks, guided curriculum ordering (`Eq. (41)`), `Fragility` score (`Eq. (42)`). | Static directory/import layer dependencies, resolved handler-to-helper call chains, Tarjan SCC import cycles, deterministic reading order. | Dynamic DI containers, reflection/event-bus routing, distributed RPC hops, or frameworks outside the `7` supported rule tables. |
| **Review Rules ("Improve", `rules/engine.py`)** | `69` static rules across `10` categories, tokenized $5$-shingle clone Jaccard (`>=0.75`, `Eq. (43)`), regex `_SECRET_PATTERNS`, suppression SHA-256 fingerprints. | Structural AST patterns, high complexity/nesting thresholds, normalized token-shingle similarity, regex secret shapes (`repolens:ignore` tracking). | Runtime exploitability, reachability of reflection-called "dead code", Shannon entropy (not implemented!), or upward-layer defects (`DEP-002` emits `0` findings due to dict key bug). |
| **Practice Quizzes & Leitner (`quiz/engine.py`, `store.py`)** | `12` deterministic generators (`seed=42`) with ambiguity-skip guards over resolved Graph IR edges + 5-box Leitner intervals (`1/2/4/7/14` d). | Strict structural match to resolved Graph IR edges/metrics (2–4 distinct options, 1 gold choice) under ambiguity exclusion. | Open-ended conceptual transfer, code refactoring taste, or genuine comprehension gain (note distractor formatting mismatch `Item 15`). |
| **Interview, Design & Explain-Back (`interview/`, `design/`, `explain_back.py`)** | `70` concept notes, `160` interview questions (`prerequisite` checks on `GraphIR`), `10` system-design prompts + `7` language template files (`444` AST nodes), keyword-overlap ratio (`explain_back`). | Presence of premise constructs in `GraphIR` (cycles, routes, hotspots) and exact surface keyword matches (`callers`/`metrics` — `callees` bug `Item 14`). | Holistic interview performance, essay/prose grading (`"not a grade"` policy), domain trade-off optimality, or copy-edited accuracy (`316` items `draft-needs-review`). |

**TABLE 45.** Phase 6–7 Feature Status Registry (`commit 9fb4c41`, §0.5 & §0.8 Verification Status).

| Component / Artifact | Implementation Status | Quality / Verification State | Blocking Dependencies / Known Defects |
|---|---|---|---|
| Intake (`upload`, `zip`, `scan`, `github`), Security ASGI, `learn.db` v2 | **`IMPLEMENTED+MEASURED`** (unit/integration tests) | Security/intake unit suite passes (`197` total passed); CSP/traversal/zip-bomb tests verified. | Interactive Playwright E2E skipped (`playwright` missing in `.venv`). |
| Interactive `/ask` Router & Hybrid RRF (`ask/`) | **`IMPLEMENTED+NOT-USER-EVALUATED`** (`100K` perf failed) | Unit intent routing passes; **live 100 KLOC `/ask` test measured `501.80 ms` > `300.0 ms` budget** (`test_ui_scale.py`). | `PLAIN_LABELS` badge mismatch (`Item 17`); UI screenshot renders `"Observed in source"` (`Item 19`). |
| Line Explainer (`explain_line.py`) & 11-Section Lessons | **`IMPLEMENTED+NOT-USER-EVALUATED`** | `0.00%–3.34%` generic fallback **`MEASURED`** across `7 dev` repos (`D-7-04`). | Human accuracy audit (`F1`, `SUPPORTED`/`UNSUPPORTED`/`MISLEADING`/`CANNOT_DETERMINE`) `[PENDING]`; `audit.py:59` key bug (`Item 16`). |
| Architecture, Flow Tracer, Wiki, Docs Studio, Fragility | **`IMPLEMENTED+NOT-USER-EVALUATED`** | Synthetic & dev fixture checks pass (`12` `mypy --strict` errors in `architecture.py`). | `architecture.png` screenshot shows raw `flowchart TD` fallback when empty; zero user evaluation. |
| Static Review Engine (`rules/engine.py`, `69` rules) | **`IMPLEMENTED+SYNTHETIC-ONLY`** | Synthetic per-rule fixtures verified (`115` `mypy --strict` errors in `rules/engine.py`). | Human rule precision audit (`F2`) `[PENDING]`; `DEP-002` broken (`Item 12`); zero Shannon entropy (`Item 13`). |
| Practice Engine (`12` generators, Leitner) & Concept/Interview/Design (`316` drafts) | **`IMPLEMENTED+SYNTHETIC-ONLY`** / **`NOT-USER-EVALUATED`** | `verify_quiz_generators` passes on synthetic/dev fixtures (`20` `mypy --strict` errors in `quiz/engine.py`). | `316` items marked `draft-needs-review`; `quiz` distractor underscore mismatch (`Item 15`); `explain_back` callee bug (`Item 14`). |
| Proposed Usability & Learning Studies (`F4`, `O21`) | **`DESIGNED`** | `PROTOCOL.md`, `TASKS.md`, `score_pilot.py`, `analyze_pilot.py` committed. | `0` participants run; `analyze_pilot.py` lacks Wilcoxon/effect-size implementation promised in docstring. |

### UI, Intake, Security Architecture, and Documented Screenshots (`Fig. 10`–`Fig. 15`)

All client-side screens operate over localhost HTTP (`127.0.0.1:8765`, loopback default), enforcing strict `Host`/`Origin`/CSRF headers, strict `_CSP_POLICY`, `safe_canonical_file` double-URL-decoded traversal protection, `SecretRedactor`, and in-memory `GitHubTokenStore` (`1800 s` idle TTL). Figures 10–15 reproduce and describe the six committed interface captures under `docs/img/`, including visible UI artifacts observed directly in the committed images:

![RepoLens Landing View](img/phase6_landing.png)
*Fig. 10. Phase 6 local UI landing screen ([docs/img/phase6_landing.png](img/phase6_landing.png)), showing the `Static Analysis · No AI` badge, built-in multi-language demo shortcut, three intake workflows (`1. Upload codebase` offline folder/zip, `2. Open a folder on this PC` zero-copy scan, `3. Connect GitHub` optional authenticated import), and local `Recent projects` storage indicator (`Managed disk usage: 0 B`).*

![Indexing Progress Complete](img/phase6_progress_complete.png)
*Fig. 11. Asynchronous indexing completion view ([docs/img/phase6_progress_complete.png](img/phase6_progress_complete.png)) on `acme/secret-repo`, displaying `ready` state badge, deterministic extraction summary (`Indexed 2 files · 2 language(s) · 1 functions · 4 relationships · 0% of calls resolved`), progress bar (`Seen 2 · Parsed 2 · Partial 0 · Skipped 0`, `Elapsed: 0.2s · ETA: ~0s`), `Start asking questions →` action, cancellation/reset controls, and expandable log drawer.*

![Workspace Ask View](img/phase6_workspace_ask.png)
*Fig. 12. Interactive three-pane Ask workspace ([docs/img/phase6_workspace_ask.png](img/phase6_workspace_ask.png)) on `student_app` (`view=native`, `Ranker=auto`), showing the `Files & Symbols` navigator (left), tabbed workspace (`Ask | Learn | Read | Architecture | Improve | Practice | Interview | System Design | Overview | Graph | Cards`, center) answering `"who calls verify_user?"` in `113.47 ms`, and byte-anchored `Source Inspector` highlighting `verify_user` (`auth.py:1-3`, right). Note candid screenshot evidence of `Item 19`: the rendered pill reads `"Observed in source"`, reflecting legacy UI badge phrasing distinct from `O22` CLI rules barring `OBSERVED` (`evidence/builder.py`).*

![Architecture View](img/phase7_architecture.png)
*Fig. 13. Architecture tab view ([docs/img/phase7_architecture.png](img/phase7_architecture.png)) on `acme/secret-repo`, depicting the `Layers` dropdown selector, `Detected frameworks: none`, `Request flows traced: 0`, `Layer Dependency Map` box (`other (200 files)`), and an unrendered raw `flowchart TD` Mermaid source block below when no multi-layer flow edges exist.*

![Learn Overview View](img/phase7_learn_overview.png)
*Fig. 14. Learn tab overview ([docs/img/phase7_learn_overview.png](img/phase7_learn_overview.png)), displaying the policy banner (`"Answered from static analysis and curated rules. No AI model."`), progress telemetry counters (`Studied: 0`, `Quiz attempts: 0`, explicit `Draft items: 316` disclosure pill), action buttons (`Refresh path`, `Export progress JSON`, `Reset progress`), and a captured frontend card rendering defect (`"undefined. undefined"`, recorded honestly as `Item 19b` in Appendix Y) on an empty lesson step.*

![Practice Tab View](img/phase7_practice.png)
*Fig. 15. Adaptive Practice quiz interface ([docs/img/phase7_practice.png](img/phase7_practice.png)), rendering `New adaptive quiz (5)` (`5 questions ready`) with deterministic architectural layer classification items (`m_101.py`, `m_100.py`, `m_1.py`, `m_10.py`, `m_0.py`) and four discrete multiple-choice options per item.*

---

## 6.5 Synthesis Discussion, Limitations, Ethics, Future Work, and Reproducibility

### What the Comparative Study Establishes vs. What Remains Open

Empirical comparison across 42 repositories settles **RQ-A1–RQ-A3** within explicit scope limits: RepoLens spans all 9 architectural axes (`CCI = 1.000`, `2.29 s` median warm wall time, `83.4 MB` peak RSS), achieving `100.0%` Python `ast` oracle symbol recall, `90.9%` exact complexity agreement with `lizard` across `75,917` functions, explicit `666,187`-call resolution uncertainty labeling, sub-millisecond `BM25F` retrieval (`0.216 ms`, breaking even vs. repeated `ripgrep` CLI scans at $Q^* \approx 14.1$ queries), and deterministic evidence generation without requiring target-repo builds or external model calls. Conversely, dedicated native utilities remain substantially faster (`ripgrep` `54.37x`, `ctags` `19.40x`) and lighter (`<8 MB` RSS) for ad-hoc grep or tag emission; incremental commits yield limited total wall speedup (`0.99–1.15x`) due to full-graph serialization/resolution; macro-heavy C++ (`0.505` corpus clean parse; `spdlog` `0.1899`) limits static certainty (`experimental`); and live synthetic `/ask` scale testing on this Windows laptop exceeded its 300 ms budget (`501.80 ms`). Meanwhile, **three empirical pillars remain open**: human-audited multi-language corpus call precision (`T3`), confirmatory retrieval hypothesis testing (`RQ-B`, `T-B2`–`T-B15`, and `E8` evidence audits), and human audits/usability studies (`F1`, `F2`, `F4`, `O21`) for the Phase 6–7 product layer.

### Consolidated Limitations

1. **Pending Human Ground Truth (`RQ-B`, `H3`, `T3`, `F1/F2/F4`):** Zero human labels exist for retrieval (`0/30` benchmark repos authored), multi-language call accuracy, `E8` evidence bundles, explanation accuracy (`F1`), rule precision (`F2`), or student usability/learning pilots (`F4`, `O21`).
2. **Macro-Heavy C/C++ Parse & Resolution Ceiling:** Pure AST parsing struggles on C (`0.783`) and C++ (`0.505`; `spdlog` `0.1899`), keeping C++ cross-file resolution `experimental` (`83.8%` fixture pass rate) without full build-system preprocessing.
3. **Host OS, Failed Scale Budget, and External Tool Exclusions:** Runtime metrics come strictly from one Windows 11 laptop (`Python 3.13.3`), where synthetic 100 KLOC `/ask` measured `501.80 ms > 300.0 ms`; `CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, and upstream UI/RAG references (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) were `NOT-RUN`.
4. **General-Domain Dense Baseline (`B5`):** `intfloat/e5-small-v2` (`33.4M`, `256` tokens) reflects offline CPU constraints rather than code-specialized neural encoders.
5. **Phase-7 Static Typing & Implementation Gaps:** Six Phase-7 `learn/` modules carry `150` `mypy --strict` errors alongside disclosed defects (`DEP-002` key mismatch, absence of Shannon entropy secret filtering, `explain_back` callee key mismatch, `quiz` distractor formatting mismatch, `audit.py` interview key fallback, `"Observed in source"` / `"undefined. undefined"` UI screenshot states, and `316` `draft-needs-review` content items).

### Ethics, Privacy, and Corpus / Software Licensing

- **No Source Redistribution of Corpus Repositories:** All `42` open-source benchmark repositories carry audited permissive/standard licences (MIT, Apache-2.0, BSD-2/3-Clause, Zlib, EPL-2.0; full table in Appendix I) and are fetched cleanly at pinned commit hashes without redistributing third-party code inside RepoLens packages.
- **Privacy & Token Safety in Local Execution:** CLI evaluation (`HF_HUB_OFFLINE=1`) runs offline without outbound sockets. In `repolens ui`, private GitHub tokens remain strictly ephemeral inside RAM (`GitHubTokenStore`, 30-min idle TTL, `atexit` clear, stripped from `.git/config` and `SecretRedactor`-scrubbed from logs); user learning history (`learn.db`) stays solely on the local filesystem with zero analytics or telemetry transmission.
- **Anti-Cherry-Picking Integrity:** `bench/test_access.log`, SHA-256 `bench/splits.json` lock verification, `repolens eval guard`, and the `--final` gate guard prevent iterative tuning on the `8` `TEST` repositories.
- **Licensing Status:** Third-party code/asset attributions are recorded in `THIRD_PARTY.md`, while final publication licence terms for any distributed manuscript dataset/software release remain **`OWNERS TO DECIDE`** (`[PENDING: explicit owner licence selection]`).

### Future Work Roadmap

1. **Human Annotation & `--stage final` (`RQ-B` & `H3`):** Complete human question authoring (`240–300` queries across `30` repos), dual blind grading ($\kappa_w \ge 0.60$), adjudication, `ANALYSIS_PLAN.md` cryptographic signing, single-shot `--stage final` execution, and `E8` `150`-bundle audit.
2. **Product-Layer Bug Remediation & User Audits:** Resolve disclosed Phase-7 defects (`150` strict type errors, `DEP-002`, `explain_back`/`quiz`/`audit` schema mismatches, `501.8 ms` 100 KLOC `/ask` latency hotspot, UI badge consistency), copy-edit the `316` `draft-needs-review` educational items, and run `F1`/`F2`/`F4`/`O21` human audits and crossover studies on `TRAINVAL` repos.
3. **Comparative & Language Expansion:** Benchmark RepoLens on Linux containers against permissive `SCIP` indexers, `Semgrep`, `Joern`, and local code-pretrained dense retrievers; parallelize `ingest` I/O and add incremental Graph IR delta updates; expand grammars (Rust, C#) and deeper `compile_commands.json` C++ expansion. Never claim or rely on opaque cloud LLMs to substitute for verified static evidence.

### Reproducibility Statement and Availability Placeholder

- **Locked Artifacts & Commands:** Full offline CLI workflows reside in `REPRODUCE.md` (`corpus/manifest.yaml`, frozen schema `1.0.2` / `81860d5e8db45b9e`, `PoolConfig` hash `3e3679f70bbe043d`, `bench/splits.json` hash `98A770...`, fixed master seeds `20260101` / `20260301`). All derived comparative computations and Phase 6–7 inventories are generated deterministically by scripts in `docs/paper_source/calc/` (verified twice for byte-identical JSON outputs; Appendix O) and checked by `verify_master_numbers.py` (Section 9). Exact linter/test verification status in the current environment (`ruff` pass, `166` `mypy --strict` errors, `197` pytest pass / `3` fail / `2` skip / `3` numpy collection errors) is documented transparently in Section 0.8 and Section 9.
- **Code & Data Availability Placeholder:** **`[PENDING: Public archival repository URL, Zenodo artifact DOI, release tag, and owner-selected licence terms (OWNERS TO DECIDE) to be inserted upon manuscript submission; third-party benchmark repos remain referenced exclusively via pinned GitHub commit SHAs.]`**


---

# 7. Technical Appendices (Appendices A–O)

---

## Appendix A: Complete Mathematical Notation Reference

Every mathematical symbol appearing across Sections 3–6 and Equations `(1)`–`(55)` is defined in Table 46 prior to and synchronized with its defining equation.

**TABLE 46 (Appendix A).** Comprehensive Mathematical Notation Table (`Eq. (1)`–`(55)`).

| Symbol | Domain / Type | Definition | Introduced Eq. |
|---|---|---|---|
| $q$, $\mathcal{R}$, $\mathcal{U}(\mathcal{R})$, $u$, $v$ | Query, repo, set, nodes | Developer natural-language/symbol query $q$; target repository $\mathcal{R}$; candidate function universe $\mathcal{U}(\mathcal{R})$; graph vertices $u, v \in V$ | (1) |
| $G_\nu$, $s_\theta(q, u \mid G_\nu)$ | Graph view, scalar | Repository graph under edge view $\nu \in \{\text{native}, \text{naive\_name}, \text{pycg}, \text{degrade}, \text{shuffled}\}$; real-valued ranker score $s_\theta$ | (1) |
| $\mathcal{F}$, $\mathcal{F}_{\text{code}}$, $\text{status}(f)$ | File sets, enum | All ingested non-ignored files $\mathcal{F}$; source code files parsed at Tier $\ge 1$ $\mathcal{F}_{\text{code}}$; parse status $\in \{\texttt{parsed}, \texttt{partial}, \texttt{skipped}, \texttt{error}\}$ | (2)–(4) |
| $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ | Typed property multigraph | Node set $V$, edge set $E$, kind maps $\kappa_V : V \to \mathcal{K}_V$, $\kappa_E : E \to \mathcal{K}_E$, status $\sigma : E \to \{\text{resolved}, \text{ambiguous}, \text{unresolved}, \text{dynamic}\}$, metadata $\pi$ | (5) |
| $H_{32}(\cdot)$, $\text{SHA256}_{64}(\cdot)$ | Cryptographic digests | Lowercase hex prefixes of UTF-8 SHA-256 (`32` hex chars for IDs via length-prefixed encoding `ascii(|x|):x`, `64` chars for `graph_hash`) | (6)–(11) |
| $\text{id}_{\text{node}}, \text{id}_{\text{ext}}, \text{id}_{\text{edge}}, \text{id}_{\text{snap}}$ | 32-char hex strings | Deterministic node, external-symbol, edge (excluding `dst`/status), and snapshot identifiers; canonical $\text{graph\_hash}(G)$ | (7)–(11) |
| $L[C]$, $P_1 \dots P_n$, $\text{merge}(\cdot)$ | Sequences, classes | C3 method resolution linearization of class $C$ with parent bases $P_1, \dots, P_n$; standard Python C3 merge operator | (12) |
| $\mathcal{C}_{\text{CHA}}(C, m)$, $\text{BFS}_{\text{sub}}(C)$ | Method set, traversal | Class Hierarchy Analysis candidate method set across $C$ and subclasses reachable via `INHERITS`/`IMPLEMENTS` | (13) |
| $M(f)$, $\mathcal{D}_{\text{lang}}$, $c_k(f)$ | Integers | Function $f$ cyclomatic complexity ($1 + \sum$ decision points in YAML set $\mathcal{D}_{\text{lang}}$); CFG equivalent $E_{\text{cfg}} - N_{\text{cfg}} + 2P$ | (14) |
| $\text{cache\_key}(f)$ | 64-char hex string | Incremental `ParseCache` key hashing relative path, raw file content hash, extractor version, query hash, and schema version | (15) |
| $\text{doc\_id}(v)$, $\mathcal{D}(R)$ | String ID, doc set | Retrieval unit ID `repo@rel_path:name:start_line`; document universe of `FUNCTION` nodes | (16), (24) |
| $N$, $\text{df}(t)$, $\text{df}_\cup(t)$, $\text{IDF}(t)$ | Counts, float | Total indexed functions $N=|\mathcal{D}(R)|$; document frequency of stem $t$ (or union across $\mathcal{F}$); Robertson–Spärck Jones non-negative IDF | (17), (20) |
| $w_q(t)$, $\text{qtf}(t)$, $\text{tf}_f(t, d)$ | Scalars | Sublinear query term weight $1 + \ln(1 + (\text{qtf}-1))$; raw term frequency of stem $t$ in field $f$ of document $d$ | (18)–(20) |
| $k_1, b, b_f, w_f, \mathcal{F}_{\text{fields}}$ | BM25/BM25F params | Saturation $k_1=1.2$, length norms $b=b_f=0.75$, field set $\{\text{identifier, docstring, filepath, body}\}$, weights $(3.0, 2.0, 1.5, 1.0)$ | (18)–(20) |
| $\text{dl}(d), \overline{\text{dl}}, \text{dl}_f(d), \overline{\text{dl}}_f, \widetilde{\text{tf}}(t, d)$ | Lengths, pseudo-TF | Document token length (flat and per-field), corpus mean lengths, weighted length-normalized pseudo-term-frequency | (18)–(20) |
| $S_{\text{B1}}, S_{\text{B2}}, S_{\text{B3}}, S_{\text{B4}}, \tilde{S}_{\text{B2}}$ | Ranking scores | Unfielded BM25 (`B1`), fielded BM25F (`B2`), 1-hop (`B3`), function PPR (`B4`), and max-normalized `B2` | (18)–(23) |
| $\mathcal{S}_{100}(q), \mathcal{S}_{10}(q), N(v), W^{\text{fn}}_{uv}, \lambda$ | Seed sets, weights | Top-100/top-10 `B2` seed sets; graph neighbors $N(v)$; undirected function edge weights (`CALLS=1.0`, etc.); 1-hop blend $\lambda=0.25$ | (21)–(28) |
| $r^{(t)}_v, r^{(t+1)}_v, p_v, d_u, \mathcal{Z}, \alpha, \beta, \tilde{r}(v)$ | PPR variables | Iterated PageRank mass at steps $t, t+1$; personalization $p$; weighted degree $d_u$; dangling nodes $\mathcal{Z}$; damping $\alpha=0.85$; blend $\beta=0.35$; max-norm $\tilde{r}$ | (22)–(23) |
| $\mathcal{P}(q), \text{rel}_q(d), \text{PoolRecall}(q)$ | Pool set, grade, ratio | Candidate pool ($|\mathcal{P}|\le 300$); human relevance $\{0,1,2\}$; fraction of $\text{rel}_q\ge 1$ documents inside $\mathcal{P}(q)$ | (24) |
| $\mathbf{w}_q, \mathbf{w}_d, \text{idf}_{\text{ndb}}, U(q)$ | Vectors, token set | Log-TF × smoothed-IDF vectors over `{identifier, docstring, body}` for `L5`; distinct stemmed query token set $U(q)$ for `L6` | (25)–(26) |
| $A, B, \text{lev}(\cdot), \text{nm\_low}, \text{L8}$ | Sets, edit distance | Identifier subtoken sets (`split_code_identifier`); Levenshtein distance truncated at 96 chars; lexical fuzzy score `L8` | (27) |
| $\pi^*, \sigma(e), \text{G13}$ | Path, edge status, ratio | Shortest then highest-resolved directed `seed->cand` path ($|\pi^*|\le 3$); `best_path_resolved_frac` feature `G13` | (28) |
| $x_j(q, d), \text{norm\_}x_j(q, d)$ | Raw/normalized feat | Raw $j$-th feature column (`L1..R7`) and per-query pool min-max normalized value in $[0, 1]$ | (29) |
| $\mathcal{L}_{\text{LR}}, C, \omega_{y_i}, \mathbf{w}, b, \tilde{\mathbf{x}}_i, z_i$ | LR objective & weights | L2 regularization strength $C$; balanced class weight $\omega_{y_i}$; coefficients/intercept; fold-standardized vector; logit $z_i$ | (30) |
| $w_j^*, g_i, h_i, \lambda_{L2}, I_j$ | GBDT parameters | Leaf $j$ optimal Newton weight; sample gradients $g_i$ & Hessians $h_i$; L2 leaf penalty $\lambda_{L2} \in \{1, 10\}$; leaf sample set $I_j$ | (31) |
| $\Delta\text{NDCG}_{ij}, \lambda_{ij}, G(\text{rel}), \text{IDCG}@20, \sigma_L$ | LambdaRank terms | NDCG swap delta; pairwise gradient weight; gain $2^{\text{rel}}-1 \in \{0,1,3\}$; ideal DCG at rank 20; sigmoid steepness $\sigma_L$ | (32) |
| $\kappa(\pi), c_{\text{high}}, \text{conf}(s), \text{id}(s)$ | Lexicographic key | Evidence path tuple $(|\pi|, -|\text{HIGH}|, |\text{non-HIGH}|, \text{edge\_ids})$ | (33) |
| $w_{ij}, \kappa_w, O_{ij}, E_{ij}$ | Agreement metrics | Quadratic disagreement weight $(i-j)^2/4$ on $\{0,1,2\}$; weighted Cohen's $\kappa_w$; observed $O_{ij}$ and expected $E_{ij}$ proportions | (34) |
| $\text{Path}_{\text{canon}}(m), P_{\text{dest}}, \text{validate}(m), \text{resolve}$ | Security paths | Canonicalized zip member destination path, workspace root directory, archive path validator (`intake.py`), filesystem symlink resolution | (35) |
| $R_{\text{zip}}(m), B_{\text{written}}(m), B_{\text{comp}}(m), R_{\text{zip}}^{\max}$ | Zip guardrails | Archive expansion ratio, streamed bytes written for member $m$, header compressed size, max allowed ratio ($25.0$ above $10^6$ B) | (36) |
| $\widehat{\text{ETA}}(s, B_{\text{hint}}), s, B_{\text{hint}}, v_{\text{KLOC/s}}$ | Job state estimator | Estimated seconds remaining in job stage $s$, source byte size hint (`300,000 B/s` baseline), live parse throughput (`jobs.py`) | (37) |
| $\text{Score}_{\text{RRF}}(v \mid q), w_s^{\text{RRF}}, \text{rank}_s(v \mid q)$ | Hybrid RAG RRF | Weighted Reciprocal Rank Fusion score ($k_{\text{RRF}}=40.0$) combining active Ask retrievers `B0/B2/B3/B5` (`hybrid_rag.py`) | (38) |
| $\text{complexity\_share\_pct}(v), \text{CCN}(v), V_{\text{fn}}$ | Lesson importance | Percentage share of total repository cyclomatic complexity $\text{CCN}(v)$ over all function nodes $V_{\text{fn}}$ (`explain_function.py`) | (39) |
| $t_{\text{read}}(f), \text{LOC}(f), t_{\text{total}}, \text{LOC}_{\text{total}}$ | Reading time | Estimated per-module (`min 0.5 min`) and repository (`min 1.0 min`) inspection time at `20 LOC/min` (`architecture.py`) | (40) |
| $\text{Key}_{\text{guide}}(v), r_{\text{hub}}(v), \text{qname}(v)$ | Guided path tuple | Deterministic 7-element ascending curriculum sort tuple ranking onboarding steps (`architecture.py`) | (41) |
| $\text{Fragility}(v), \mathcal{N}_{\text{dir}}, \mathcal{N}_{\text{trans}}, \text{CCN}_{\max}, \mathcal{T}$ | Impact blast radius | Weighted fragility score from direct/transitive caller sets, downstream max CCN, and untested call penalty (`impact.py`) | (42) |
| $J(S(u), S(v)), S(u), S(v), \tau_{\text{clone}}$ | Clone detection | Jaccard overlap over normalized $5$-token function shingle sets $S(u), S(v)$ ($\ge 25$ tokens, threshold $\tau_{\text{clone}}=0.75$, `rules/engine.py`) | (43) |
| $\text{Priority}(f), W_{\text{sev}}, W_{\text{conf}}, \text{callers\_count}$ | Finding priority | Severity $\times$ confidence product plus bounded fan-in bonus ($\le 30.0$, `rules/engine.py`) | (44) |
| $\mathcal{S}_A, \mathcal{S}_B, \tau, M_\tau, P_{A\to B}, R_{A\to B}, J^{(\tau)}$ | Definition matching | Deduplicated `(file, name, start_line)` symbol sets; line tolerance $\tau\in\{0,1,3\}$; bipartite match count; Precision, Recall, Jaccard | (45) |
| $\text{TP}, \text{FP}, \text{FN}, \text{Prec}, \text{Rec}, F_1$ | Classification counts | True positive, false positive, false negative edge counts and harmonic mean $F_1$ | (46) |
| $\rho_S, r_{x,i}, r_{y,i}, \bar{r}_x, n_R$ | Rank correlation | Tie-aware Spearman $\rho_S$ over $n_R$ matched functions with average ranks $r_x, r_y$ | (47) |
| $L_i, y_i, a, b, \varepsilon_i, t_{0.975,N-2}, \text{SE}(\hat{b})$ | Power-law fit | Code LOC $L_i$; wall ms or RSS MB $y_i$; OLS $\log_{10}$ intercept $a$ and scaling exponent $b$; residual $\varepsilon_i$; 95% Student-$t$ CI | (48) |
| $Q^*(R), t_{\text{index}}, t_{\text{scan}}, t_{\text{query}}, \epsilon$ | Break-even metrics | Queries to amortize upfront RepoLens index ($t_{\text{index}}$) over per-query savings $t_{\text{scan}} - t_{\text{query}}$; small guard $\epsilon>0$ | (49) |
| $\text{DCG}@k, \text{NDCG}@k, \text{IDCG}@k$ | Retrieval metrics | Exponential-gain discounted cumulative gain at cutoff $k$ (`k=10` primary) normalized by ideal DCG | (50) |
| $p_{(j)}^{\text{Holm}}, p_{(i)}, m$ | Multiplicity control | Holm–Bonferroni step-down adjusted $p$-value across $m=3$ confirmatory hypotheses `{H1, H1b, H1c}` | (51) |
| $\hat{\Delta}_{\text{IC}}, \bar{\delta}_{\text{non-id}}, \bar{\delta}_{\text{multi-file}}$ | Interaction contrast | Difference of stratum mean paired deltas (`H2`) tested via cluster bootstrap (`seed+17`) | (52) |
| $\hat{p}, n, z$ | Wilson proportion | Observed fraction $\hat{p}=x/n$ and normal quantile $z = 1.959964$ (`exp/stats.py`) / $1.96$ (`learn/audit.py`) for 95% Wilson CI (`E8`/`F1`/`F2`) | (53) |
| $\text{DEFF}, \bar{m}, K, \text{ICC}, N_{\text{eff}}, \text{MDE}, \sigma_\delta$ | Power parameters | Design effect $1 + (\bar{m}-1)\text{ICC}$; repo clusters $K=22$; mean queries/repo $\bar{m}$; intraclass correlation; effective $N$; min detectable effect | (54) |
| $\text{CCI}(t; \mathbf{w}), s_{t,d}, w_d$ | Descriptive index | Weighted normalized capability score over $d \in \{1..9\}$ dimensions ($s_{t,d} \in \{0, 0.5, 1\}$) | (55) |

---

## Appendix B: Complete Consolidated Feature Specification (`v1.0.2`, `81860d5e8db45b9e`)

Tables 13–16 (Section 3.12) detail every formula, range, and edge-case policy; Table 47 gives the canonical flat serialization order (`0`–`40`) emitted by `src/repolens/features/schema.py`, plus the 3 non-frozen exploratory columns isolated in `families.py`. All 41 frozen features emit both raw `<name>` and per-query pool min-max normalized `norm_<name>` variants.

**TABLE 47 (Appendix B).** Canonical Order and Metadata of All `41` Frozen Features + `3` Exploratory Columns (`FEATURE_VERSION = 1.0.2`).

| Slot | Column Name | Family | Data Type / Range | Excluded in `B6`? | Notes / Exploratory Designation |
|---|---|---|---|---|---|
| `0..7` | `bm25_body`, `bm25_name`, `bm25_doc`, `bm25_path`, `tfidf_cosine`, `query_token_coverage`, `exact_ident_match`, `name_fuzzy_score` | `L` (8) | float $\ge 0$ (`L5–L8` $\in [0,1]$) | No | Pure lexical `O16`; imports zero graph structures (`lexical.py`) |
| `8..19` | `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial` | `C` (12) | float $\ge 0$ | No | AST & function-metric attributes (`extractor.py:290-305`) |
| `20..33` | `undir_seed_dist`, `dir_seed_to_cand_dist`, `dir_cand_to_seed_dist`, `resolved_in_degree`, `resolved_out_degree`, `weighted_in_degree`, `weighted_out_degree`, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, `simple_paths_from_seeds`, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree` | `G` (14) | float (`[0..4]`, `[0..50]`, `[0,1]`, $\mathbb{Z}_{\ge 0}$) | **Yes** | Pure topology (`O23`), respects active `--edge-view` (`graph_features.py`) |
| `34..40` | `same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25` | `R` (7) | float (`{0,1}`, `[0..10]`, `[0..6]`, $\ge 0$) | No | Seed-relative file/class/import/test context (`extractor.py:306-353`) |
| *Ext-1..2* | `dense_pool_cosine`, `dense_pool_zscore` | `D` (2) | float (`[-1,1]`, `(0,0.5]`) | `B6d`/`B8` only | Pool-restricted `e5-small-v2`; `D2` stores `1/(rk+1)` (`dense.py:232`) |
| *Ext-3* | `file_ppr` | `F` (1) | float `[0, 1]` | `X8` (`B6f/B7f`) only | Exploratory Aider-style file PPR isolated outside frozen 41 columns |

---

## Appendix C: Qualified-Name Grammar and Function Extraction Policy

Authoritative specification verified against `docs/LANGUAGE_SUPPORT.md` and `src/repolens/adapters/`. Duplicates sharing `(repo_rel_path, kind, qualified_name)` receive monotonic 0-indexed `ordinal` in source-position order `(start_line, start_col, start_byte)`.

**TABLE 48 (Appendix C).** Per-Language Qualified Name Construction and Function Policy.

| Language | Module Prefix | Container (`CLASS`) | Callable (`FUNCTION`) | Overloads / Anonymous Lambdas / Declarations |
|---|---|---|---|---|
| **Python** | Dotted module (`pkg.sub.mod`; `__init__.py` $\to$ `pkg.sub`) | `<mod>.<Class>` (nested `.Inner`) | `<mod>.<func>` / `<mod>.<Cls>.<meth>` | `@overload` via `ordinal`; inline `lambda` **not** extracted (calls folded to encloser) |
| **JavaScript / TypeScript** | POSIX path stem (`src/utils/index`) | `<mod>.<Cls>` / `<Interface>` / `<Enum>` | `<mod>.<func>`, arrow/func expr when named (`const f = ()=>`) | Inline `arr.map(x=>...)` folded to encloser; TS overload sigs via `ordinal` |
| **Java** | `<pkg>.<FileStem>` | `<pkg>.<Class>` (nested `.Inner`) | `<pkg>.<Cls>.<m>(<param_types>)` | Overloads distinct via param signature; Java `->` lambdas folded to encloser |
| **Go** | Directory module / pkg | `<mod>.<StructOrInterface>` | `<mod>.<Fn>` or `<mod>.(<Recv>).<Meth>` | Pointer `*T` stripped in receiver `(T)`; anonymous `func()` folded to encloser |
| **C** | POSIX path stem | `<mod>.<StructOrEnum>` | `<mod>.<func>` | Header prototypes extracted as `declaration` when body absent; duplicate via `ordinal` |
| **C++** | POSIX path stem | `<mod>::<ns>::<Cls>` (or `<ns>::<Cls>`) | `<mod>::<ns>::<fn>(<params>)` | Param list encodes overloads; `[](...){}` lambdas folded; templates extracted un-monomorphized |

---

## Appendix D: Per-Language Tier-2 Resolution Capabilities and Golden Fixture Rates

Measured via `tests/integration/test_resolver_goldens.py` (`[src: results/phase2/resolver_fixture_rates.json]`, `[src: docs/LANGUAGE_SUPPORT.md]`). Languages below the `85.0%` fixture pass gate carry mandatory `experimental` status (`O26`, `D-5-15`). Note code discrepancies (`Items 5–6`, Appendix Y): `CppAdapter.capabilities()` (`src/repolens/adapters/c_cpp_adapter.py:493`) still emits `resolution_depth="partial"` rather than `"experimental"`, and structural `IMPLEMENTS` runs exclusively for Go in `native_provider.py:1157-1257` despite `LANGUAGE_SUPPORT.md:78` mentioning TS structural interfaces.

**TABLE 49 (Appendix D).** Resolution Mechanisms, Edge Coverage, and Golden Fixture Pass Rates (`O26`).

| Language | Doc Status (`O26`) | Fixture Pass Rate (`Pass/Total`) | Mechanisms Active | Key Static Limits |
|---|---|---|---|---|
| **TypeScript** | Supported | **100.0%** (`27/27`) | `tsconfig.json` `paths`/`baseUrl`, workspaces, annotations, return prop., explicit `IMPLEMENTS`, `TESTS` | Generic call instantiation & mapped conditional types un-evaluated |
| **JavaScript** | Supported | **97.1%** (`34/35`) | ESM imports, CommonJS `require()`, `new Ctor()` + `this`, CHA, `REFERENCES`, `TESTS` | Dynamic `module.exports = ...` mutations & deep promise chains |
| **Python** | Supported | **94.4%** (`34/36`) | Relative/pkg imports, aliases, annotations, `self`/`cls`, `__init__`, C3 MRO + CHA, `TESTS` | Higher-order callable params & dict dispatch remain `unresolved`/`ambiguous` |
| **C** | Supported | **91.2%** (`31/34`) | Quoted `#include`, same-stem `.h`/`.c` pairing, macro space-retry, fn-ptr `dynamic`, `TESTS` | Macro-generated declarations not expanded (`gcc -E` never run) |
| **Go** | Supported | **88.9%** (`32/36`) | Pkg-directory multi-file resolution, `NewX()`, receivers, **structural `IMPLEMENTS`** (`(name, arity)`), `TESTS` | `interface{}` / `any` skipped; dynamic interface dispatch uses CHA |
| **Java** | Supported | **85.2%** (`23/27`) | Package/static imports, field/param/return types, arity overload filter, DFS MRO + CHA, `@Test` | `Method.invoke` flagged `dynamic`; Spring DI / reflection unresolved |
| **C++** | **Experimental (`<85%`)** | **83.8%** (`31/37`) | Header/TU + `compile_commands.json` `-I`, `using namespace`, class/template/arity, `TEST`/`TEST_F` | Cross-TU namespace aliases, out-of-line overloads, ADL, SFINAE |

---

## Appendix E: Method-to-Confidence Taxonomy (`src/repolens/graph/enums.py`)

Table 50 records every `ResolutionMethod` and its mapped `Confidence` (`enums.py:99-137`). **Code/doc discrepancy (`Item 7`, Appendix Y):** `enums.py:132` maps `TESTS_BY_NAME` to `Confidence.MEDIUM`, whereas runtime emission in `src/repolens/resolve/native_provider.py:1585` sets `Confidence.LOW` (matching the `81,936` low-confidence count observed in `efficiency_and_scaling.json`).

**TABLE 50 (Appendix E).** `ResolutionMethod` $\to$ `Confidence` Mapping and Corpus Counts (`42` Repos, `[calc: efficiency_and_scaling.json]`).

| `ResolutionMethod` | Mapped `Confidence` (`enums.py`) | Runtime Check / Edge Kind | Corpus Emitted Count (Resolved + Ambig + Unres) |
|---|---|---|---|
| `local_binding`, `qualified_name`, `self_this_member`, `constructor` | `high` | Enclosing scope / explicit receiver / `__init__`/`new` | `33,881` + `21,692` + `11,106` + `...` (`high`) |
| `import_binding` | `high` | Bound imported symbol (`calls` & `imports`) | `34,594` resolved; `133,249` external/unresolved |
| `tests_by_call` | `high` | Test directly calls SUT function (`TESTS`) | `23,058` |
| `tests_by_import`, `same_header_decl`, `inherited_member`, `same_package`, `structural_method_set`, `external_tool` | `medium` | Heuristic/structural cross-file (`structural_method_set` Go `IMPLEMENTS`) | `36,584` (`tests_by_import`), `12,590` (`same_header_decl`), `72` (`structural_method_set`) |
| `tests_by_name` | `medium` (`enums`) / **`low` (`native_provider.py:1585`)** | Name-similarity test linking (`TESTS`) | `81,936` (emitted `confidence=low`) |
| `global_unique_name`, `naive_name`, `raw_unresolved` | `low` | Fallback single- or multi-candidate name resolution / unresolved | `59,260` resolved + `106,833` ambig (`global_unique_name`), `300,065` (`raw_unresolved`) |

---

## Appendix F: Diagnostic, `UnresolvedReason`, and `DynamicReason` Taxonomies

Implemented in `src/repolens/graph/enums.py:77-97` (`edge_resolutions` `reason_code`), with full 42-repo observed counts from `[calc: symbols_and_complexity.json]`:
- **`UnresolvedReason` (7 codes):** `EXTERNAL_PACKAGE` (`91,768` calls — resolved to an `EXTERNAL` package/library node), `BUILTIN_OR_STDLIB` (`62,430` — known standard-library/builtin symbol), `NO_CANDIDATE` (`155,604` — zero repository symbol matches name/receiver), `MACRO` (`58,993` — preprocessor macro expansion/call-like macro invocation), `PARSE_PARTIAL` (`20,337` — call lies inside/references a file with `ParseStatus.PARTIAL`), `TEMPLATE_OR_GENERIC` (`14,743` — uninstantiated generic/template call), `UNSUPPORTED_CONSTRUCT` (`0` in audited summary; reserved for syntax outside Tier-1 adapter scope).
- **`DynamicReason` (5 codes, `4,164` calls corpus-wide):** `REFLECTION` (`965`), `EVAL_OR_EXEC` (`19`), `DYNAMIC_IMPORT` (`464`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `THIS_REBINDING` (`1,752`).
- **Parse Diagnostics (`ingest` / `adapters`):** `MACRO_NEUTRALISED_REPARSE`, `SYNTAX_ERROR_PARTIAL`, `SKIPPED_BINARY`, `SKIPPED_OVERSIZE`, `ENCODING_REPLACED`.

---

## Appendix G: Edge-View, Degradation, and Maslov–Sneppen Rewiring Parameters

Implemented in `src/repolens/store/views.py` and `src/repolens/store/degrade.py`:
- **Supported `--edge-view` strings:** `native` (primary Phase 2 resolver), `naive_name` (global name-only provider), `pycg` (Python external import view when indexed), `degrade:<drop>:<seed>:<mode>`, and `shuffled:<seed>`.
- **Degradation modes (`degrade_snapshot_edges`, `degrade.py:18-62`):** Creates read-only SQLite helper table `degraded_<out_view>` and SQL `VIEW <out_view>` (`degraded_edges`, noting `SCHEMA.md:312` called it `v_edges_degraded`). Modes: `random` (drops uniform fraction `drop` sorted by `edge.id`), `by_kind` (drops preferentially non-`CONTAINS` resolution kinds), `by_status` (degrades `resolved` $\to$ `unresolved` or removes resolved links). Corpus dropout grid: `drop in {0.10, 0.25, 0.50}` (Phase 2 `T9`: PageRank $\rho$ stays `0.988` at 10% and `0.922` at 50%), planned `E4` grid `{0.0, 0.2, 0.4, 0.6}` across 5 seeds.
- **Degree-preserving Maslov–Sneppen rewiring (`shuffle_edges_in_memory`, `views.py`):** Restricted strictly within identical `EdgeKind` buckets on `RESOLVED` non-`CONTAINS` edges with valid `dst`. Candidate endpoint swaps $(u_1, v_1), (u_2, v_2) \to (u_1, v_2), (u_2, v_1)$ reject any swap violating $u_1 \ne u_2 \land v_1 \ne v_2 \land u_1 \ne v_2 \land v_1 \ne u_2$ (no self-loops, no no-ops after `D-5-07`), preserving exact node out-degree and in-degree distributions (achieving `55%–90%` rewired edges post-fix).

---

## Appendix H: Hyperparameter Grids, Determinism Controls, and Master Seed Registry

Every pseudo-random operation across indexing, feature construction, evaluation, ML CV, product quizzes/audits, and statistical reporting uses explicit fixed seeds (`src/repolens/` and `docs/paper_source/calc/`):

**TABLE 51 (Appendix H).** Complete Seed, Determinism Flag, and Hyperparameter Grid Registry.

| Component / Task | File / Function | Exact Seed(s) / Formula | Determinism & Grid Specification |
|---|---|---|---|
| **RQ-A Eval Bootstrap & Rewire** | `eval/metrics.py`, `eval/runner.py`, `views.py` | `20260101` | `10,000` cluster-bootstrap resamples; `shuffled:20260101` |
| **O1/O2 Corpus & Splits + Blind Pool** | `qa/splits.py`, `qa/benchmark.py` | `20260301` | SHA-256 `(seed, lang, name)` tie-break; `(seed, qid)` blind candidate shuffle |
| **Ranker Master Seed (`DEFAULT_SEED`)** | `rank/learners.py:21`, `rank/cv.py:277` | `20260101` (outer fold $f$ uses `seed + f`) | **`lr` grid (4):** `C in {0.01, 0.1, 1.0, 10.0}`, `lbfgs`, `max_iter=1000`, `class_weight="balanced"`, inner `StandardScaler`. **`lgbm_gbdt`/`lgbm_ranker` grid (32):** `num_leaves in {4, 8}`, `min_data_in_leaf in {20, 50}`, `learning_rate in {0.03, 0.1}`, `feature_fraction in {0.7, 1.0}`, `lambda_l2 in {1.0, 10.0}`, `n_estimators=300` (`early_stopping=20`), `num_threads=1`, `deterministic=True`, `force_col_wise=True` |
| **Two-Stage Cluster Bootstrap** | `exp/stats.py:28-29,243` | `20260101` (`H2` interaction uses `20260101 + 17`) | `10,000` paired cluster+within-cluster resamples |
| **Monte Carlo Power Sim (`O25`)** | `exp/stats.py:325` | `20260101` (`sim s` uses `seed + s + 1`) | `120` simulations (`results/phase4/dev/simulate_stats.json`) |
| **Learning Quizzes & Audits (`F1`/`F2`/`F3`)** | `learn/quiz/engine.py`, `learn/audit.py` | `42` (quiz); `20260701` (`F1`); `20260702` (`F2`) | Deterministic option shuffling + Leitner sampling (`n=30` explain, `n=50` findings) |
| **Exploratory & Derived Scripts (`D-7-01`, `D-7-02`)** | `docs/paper_source/calc/*.py` | `20260101` | `1,000` Dirichlet MC vectors (`calc_capability_and_pareto.py`); `10,000` corpus bootstrap (`calc_efficiency_and_scaling.py`, `calc_symbols_and_complexity.py`); `2,000` dev bootstrap (`calc_exploratory_summary.py`) |

---

## Appendix I: Complete 42-Repository Corpus Inventory

Table 52 lists all 42 pinned repositories across all 7 languages (`[calc: calc_corpus_table.py -> out/corpus_42_table.json]`). Repositories marked `WEAK_ONLY` never enter human QA or `TRAINVAL`/`TEST` pools. Licence `"unverified"` for `nlohmann-json` and `date-fns` reflects exact metadata field entries in `corpus/manifest.yaml`.

**TABLE 52 (Appendix I).** All 42 Pinned Corpus Repositories Sorted by Language and Repository Name (`LOC_code` Sum = `2,596,622`).

| Repo | Lang | $\text{LOC}_{\text{code}}$ | `eval_role` | `ml_split` (Fold) | Clean Parse | Licence | Commit (`[:10]`) |
|---|---|---|---|---|---|---|---|
| `cjson` | c | 17,237 | heldout | `WEAK_ONLY` (-) | 0.7636 | MIT | `6d9f2443ab` |
| `jansson` | c | 19,709 | dev | `TRAINVAL` (1) | 0.6863 | MIT | `02f54e2701` |
| `libuv` | c | 97,717 | heldout | `TEST` (-) | 0.8010 | MIT | `38a2ba8008` |
| `llhttp` | c | 13,013 | dev | `TRAINVAL` (0) | 0.9130 | MIT | `2c4ac104bc` |
| `sds` | c | 1,833 | heldout | `WEAK_ONLY` (-) | 0.7500 | BSD-2-Clause | `5347739b15` |
| `doctest` | cpp | 38,622 | dev | `TRAINVAL` (3) | 0.4254 | MIT | `d44d4f6e66` |
| `fmt` | cpp | 62,110 | heldout | `TRAINVAL` (4) | 0.5783 | MIT | `7914b746bb` |
| `nlohmann-json` | cpp | 281,996 | heldout | `WEAK_ONLY` (-) | 0.6345 | unverified | `322063822f` |
| `spdlog` | cpp | 27,863 | heldout | `TEST` (-) | 0.1899 | MIT | `71ab85cdcd` |
| `yaml-cpp` | cpp | 104,418 | dev | `TRAINVAL` (2) | 0.6961 | MIT | `ea41c141de` |
| `chi` | go | 10,968 | dev | `TRAINVAL` (1) | 1.0000 | MIT | `c64ed7d663` |
| `cobra` | go | 15,045 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `adbc881390` |
| `gin` | go | 22,203 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `eb4d4b52e5` |
| `testify` | go | 21,184 | heldout | `TRAINVAL` (0) | 1.0000 | MIT | `87a7b9d576` |
| `viper` | go | 6,603 | dev | `TRAINVAL` (2) | 1.0000 | MIT | `528f7416c4` |
| `zap` | go | 17,856 | heldout | `TRAINVAL` (3) | 1.0000 | MIT | `4892335e05` |
| `gson` | java | 45,577 | heldout | `TRAINVAL` (4) | 1.0000 | Apache-2.0 | `33f760fa9e` |
| `javapoet` | java | 11,217 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `b9017a9503` |
| `moshi` | java | 28,114 | heldout | `TRAINVAL` (2) | 1.0000 | Apache-2.0 | `aa414fc545` |
| `picocli` | java | 479,622 | dev | `WEAK_ONLY` (-) | 0.9954 | Apache-2.0 | `10509c0af8` |
| `retrofit` | java | 139,238 | dev | `TRAINVAL` (0) | 1.0000 | Apache-2.0 | `6687f771fb` |
| `spark` | java | 12,554 | heldout | `TRAINVAL` (1) | 1.0000 | Apache-2.0 | `1973e402f5` |
| `axios` | javascript | 71,548 | heldout | `TEST` (-) | 1.0000 | MIT | `1ac7a189c4` |
| `chalk` | javascript | 1,267 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `72110019e1` |
| `commander` | javascript | 19,630 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `a5a7dc084d` |
| `express` | javascript | 20,666 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `43fca52d28` |
| `koa` | javascript | 10,722 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `2862e789fc` |
| `sinon` | javascript | 38,360 | dev | `TRAINVAL` (0) | 1.0000 | BSD-3-Clause | `c7b9529e6b` |
| `yargs` | javascript | 25,808 | dev | `TRAINVAL` (4) | 1.0000 | MIT | `86424913ad` |
| `attrs` | python | 23,837 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `024bf01402` |
| `click` | python | 31,003 | dev | `TRAINVAL` (1) | 1.0000 | BSD-3-Clause | `08b803cf32` |
| `fastapi` | python | 285,410 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `0ff563d328` |
| `httpx` | python | 27,737 | heldout | `TRAINVAL` (2) | 1.0000 | BSD-3-Clause | `e347fb5e93` |
| `pytest-dev` | python | 7,792 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `38e558f33f` |
| `rich` | python | 60,115 | heldout | `TEST` (-) | 1.0000 | MIT | `3a109ccdff` |
| `typer` | python | 38,333 | heldout | `TEST` (-) | 1.0000 | MIT | `ee53314c1a` |
| `date-fns` | typescript | 150,446 | dev | `WEAK_ONLY` (-) | 0.9972 | unverified | `a9739fb3e5` |
| `hono` | typescript | 84,355 | dev | `TRAINVAL` (4) | 0.9824 | MIT | `717dc17cb8` |
| `immer` | typescript | 49,441 | heldout | `TRAINVAL` (1) | 0.9836 | MIT | `b80ac34777` |
| `ky` | typescript | 34,439 | heldout | `TEST` (-) | 1.0000 | MIT | `3541888878` |
| `zod` | typescript | 129,574 | heldout | `WEAK_ONLY` (-) | 0.9924 | MIT | `9758cb66f4` |
| `zustand` | typescript | 11,440 | dev | `TRAINVAL` (0) | 0.9038 | MIT | `e76346b36c` |

---

## Appendix J: Human Annotation Protocol Summary (`docs/BENCHMARK_GUIDELINES.md`)

1. **Human-only authorship:** Queries (`bench/questions/<repo>.yaml`, min length `8` chars, validated by `validate_questions`) span `exact_symbol`, `behaviour_how`, `control_flow`, `dependency`, `error_path`, `test_coverage`; zero LLM generation or pasted line/ID spoilers allowed.
2. **Blind pooling (`qa pool`):** Union of top-10 candidates per query across `B1`–`B5`, hashed and deterministically shuffled (`seed=20260301`) with `system_ranks`, scores, and resolution internals stripped into `provenance.private.json`.
3. **Rubric `{0, 1, 2}`:** `2 = Direct Evidence / Primary Target`, `1 = Supporting / Contextual`, `0 = Irrelevant`. Graded offline in `label_pack.html`.
4. **Agreement & Refusal Gates:** Overlapping subsets compute Cohen's $\kappa$ and quadratic weighted $\kappa_w$ (`Eq. (34)`); `exp/guards.py` blocks `--stage final` unless `bench/FROZEN.lock` exists, `bench/labels/final.jsonl` passes `verify_qrels`, inter-rater agreement meets $\ge 0.60$, `ANALYSIS_PLAN.md` `SIGNED:` digest matches SHA-256, and git working tree is clean (`preconditions_status.json`).

---

## Appendix K: Decisions Log Summary and Corrections Timeline (`docs/DECISIONS.md`)

All architecture, experimental, product, and audit-remediation choices are tracked chronologically in `docs/DECISIONS.md`:
- **Phase 1 (`D-1-01`–`D-1-08`):** Offline/no-LLM core guarantee (`ADR-001`), exclusion of `dst`/status from `id_edge` (`ADR-002`), byte-span + `content_hash` `SourceReader` (`ADR-003`), non-null module `src` (`ADR-004`), Python enrichment alignment (`ADR-006`), path-invariant `graph_hash` (`ADR-007`), subprocess isolation (`ADR-008`).
- **Phase 2 (`D-2-01`–`D-2-15`):** Default docstrings/signatures, macro-neutralized C/C++ space-preserving retry (`D-2-02`), `coverage_code` vs `coverage_all` (`D-2-03`), `AUTO_PARALLEL_MIN_FILES=300` (`D-2-06`; runtime threshold later set `<=24` files in `runner.py:42`).
- **Phase 3 (`D-3-01`–`D-3-06`):** Benchmark selection fallback notes (`D-3-01`), SWE-bench screening (`D-3-05`), `intfloat/e5-small-v2` selection on 484 proxy queries (`D-3-06`).
- **Phase 4 (`D-4-01`–`D-4-05`):** Initial `O2` `fmt` amendment (`D-4-01`), E5 query/passage prefix fix (`:e5v2` cache bump, `D-4-02`), zero-pickle JSON model serialization & nested CV early-stop design (`D-4-04`), SWE-bench cap increase to `<=350 KLOC` (`D-4-05`, 425 instances).
- **Phase 5 Audit Remediation Timeline (`D-5-01`–`D-5-15`, resolving `OD-1`–`OD-4`):**
  1. **`O16` / `D-5-01` (Lexical Purity):** Restored `L6` to pure-lexical `query_token_coverage`, isolated `x_L` from all graph imports (`features/lexical.py`), and moved Aider `file_ppr` outside the 41 frozen features (`X8`).
  2. **`D-5-07` & `O25` / `D-5-14` (`shuffle_edges_in_memory` Bug Fix):** Replaced always-true `v1 in (u2, v1)` predicate that caused zero actual swaps in Maslov–Sneppen rewiring; rebuilt all 22 `TRAINVAL` `shuffled:20260101` feature matrices cleanly (`tests/unit/test_views_v3.py` enforces `rewired_count > 0`).
  3. **`D-5-08`–`D-5-11`:** Fixed PyCG LaTeX macro extraction (`0.929 / 0.786 / 0.750`), lazy `[rank]` imports for zero-extra CLI execution, `weighted_kappa` key in `guards.py`, and Windows drive-relative path rejection (`C:...` -> `403`).
  4. **`O23` / `D-5-12` (Schema `1.0.1` $\to$ `1.0.2` Restoration):** Eliminated misplaced BM25/complexity/path leakage, isolated `x_G` (`G1`–`G14`) in `graph_features.py`, locked schema hash `81860d5e8db45b9e`, and regenerated all 22 `TRAINVAL` feature caches.
  5. **`O24` / `D-5-13` (`fmt` $\to$ `spdlog` Exemption):** Indexed all 8 `TEST` DBs, moved macro-tuned `fmt` to `TRAINVAL` fold 4, retained `spdlog` (`clean_parse_rate=0.1899`) under explicit `clean_parse_exceptions` in `bench/splits.json`.
  6. **`O26` / `D-5-15` (C++ `experimental` Classification):** Expanded Go (`36`), C (`34`), C++ (`37`) fixtures and graded C++ `83.8%` as `experimental`.
- **Phase 6 Product UI & Security (`D-6-01`–`D-6-06`):**
  - `D-6-01`: Part-bounded pure-Python `parse_multipart_form_data` (`security.py`) without adding `python-multipart`.
  - `D-6-02`: Raw ASGI `_SecurityASGIMiddleware` + sync `/static/*` path checks compatible with Uvicorn and sync test clients.
  - `D-6-03`: Default zero-arg `repolens ui` opens Landing page (`offline=False` unless `--offline`/`REPOLENS_OFFLINE=1`), preserving direct `db_path`/`source_path` startup with `offline=True`.
  - `D-6-04`: Windows extended-length `\\?\` prefix (`_win_long_path` in `retrieve/bm25.py`) when `.idx.pkl.gz` paths reach `>= 240` chars, fixing `MAX_PATH` without mutating cache keys.
  - `D-6-05`: Strict loop `while norm.startswith("./")` in `validate_rel_archive_path` (`security.py`) fixing `"../../evil.py"` `.lstrip("./")` traversal risk.
  - `D-6-06`: `_looks_like_concept_target` guard (`ask/router.py`) preventing `DEFINE` regex from swallowing multi-word prose concept queries.
- **Phase 7 Comparative & Learning Workspace (`D-7-01`–`D-7-08`):**
  - `D-7-01`–`D-7-03`: Strictly `eval_role=dev` post-hoc comparative metrics, CCI sensitivity across 1,000 Dirichlet weights, and code-over-doc fidelity + `NOT-RUN` rules.
  - `D-7-04`: Line explainer delimiter filtering (`explain_line.py`), dropping generic fallback `<5%` on all `7 dev` repos (`0.00%–3.34%`).
  - `D-7-05`–`D-7-08`: Isolated `learn.db` Schema `v2` keyed by `(graph_hash, content_hash)`; mandatory `draft-needs-review` labeling (`316` items); zero-`innerHTML` DOM construction in `learn.js`; non-grading `explain_back` keyword check + premise-verified `interview/engine.py`.

---

## Appendix L: Technical Glossary

- **`A5 Pool`:** Multi-channel deterministic candidate pool (`<= 300`) fusing `B2` (top-100), `B0` (top-100), `B5` (top-50), and up to 2-hop undirected typed neighbors (`O11`, `pool.py`).
- **`B0`–`B5`:** Unsupervised offline retrievers (`exact_match`, `flat_bm25`, `bm25f`, `bm25f_1hop`, `bm25f_ppr`, `aider_file_ppr`, `e5-small-v2`).
- **`B6` / `B7` / `B8`:** Supervised LTR systems (`L+C+R`, `L+C+R+G`, `L+C+R+G+D`). Exploratory `B6f`/`B7f` append `file_ppr` (`X8`).
- **`C1` / `C1b` / `C2`:** Structural placebo (5-seed `x_G` permutation within-query / across-pool) and pooling (`bm25only`) controls (`E2`, `E6`).
- **`CCI(t)`:** Normalized Capability Coverage Index over `D1`–`D9` (`Eq. (55)`), explicitly descriptive.
- **`O17` / `O18` (`E8`):** Byte-deterministic templated evidence bundles and their 150-bundle human factual validity audit protocol.
- **`O16` / `O23`:** Feature purity & `v1.0.2` (`81860d5e8db45b9e`) physical structural isolation guarantees.
- **`Tier 0 / Tier 1 / Tier 2`:** Progressive file metadata, Tree-sitter AST, and multi-method resolution capabilities.

---

## Appendix M: Comparative Study Tool Inventory (`eval/tools/` & External Platforms)

**TABLE 53 (Appendix M).** Full Inventory of Benchmarked and Reviewed Offline Tools (`[src: T10_tool_availability.csv]`, `THIRD_PARTY.md`, `D-7-03`).

| Tool Name | Version | Licence | Install / Execution Method | Benchmark Configuration Used | Language & Run Status |
|---|---|---|---|---|---|
| **`RepoLens`** | `0.1.0` | `OWNERS TO DECIDE` | Local editable `.venv` (Python `3.13.3`) | `IndexConfig(providers=("native","naive_name"), jobs="auto")` | All 7 langs (`42/42` ran cleanly) |
| **`ripgrep`** (`rg`) | `16.0.0` (`669cb4c755`) | MIT / Unlicense | WinGet binary (`rg.EXE`) | Fixed file list via temp target/args, regex def patterns | All 7 langs (`42/42` ran cleanly) |
| **`Universal Ctags`** | `6.1.0` (`v6.1.0`) | GPL-2.0 | WinGet binary (`ctags.EXE`) | `--fields=+KnS --output-format=json -L <filelist>` | All 7 langs (`42/42` ran cleanly) |
| **`tree-sitter` tags** | `0.25.2` | MIT | Bundled Python bindings subprocess | Bundled `.scm` tag extraction over `collect_repolens_file_list` | All 7 langs (`42/42` ran cleanly) |
| **`Python ast` oracle** | Python stdlib `3.13.3` | PSF | Subprocess `ast.parse` walker | Exact `FunctionDef`, `AsyncFunctionDef`, `ClassDef` | Python only (`7/7` corpus, `2/2` dev) |
| **`lizard`** | `1.26.1` | MIT | `.venv` Python CLI subprocess | Default CCN rules over exact filtered file list | All 7 langs (`42/42` ran cleanly) |
| **`radon`** | `6.0.1` | MIT | `.venv` Python CLI subprocess | `radon cc -j` over filtered `.py` file list | Python only (`7/7` corpus, `2/2` dev) |
| **`aider_style`** | `networkx 3.7` | Apache-2.0 (`ts` MIT) | Reimplemented file reference-graph + `nx` PPR | Undirected cross-file ref graph from `ts` tags + definitions, $\alpha=0.85$ | All 7 langs (`42/42` ran; `aider-chat` CLI `NOT-RUN`) |
| **`PyCG`** | `0.0.8` | Apache-2.0 | Isolated `.eval_venvs/pycg` venv | Default interprocedural entry over filtered `.py` files | Micro suite + **`2/7` Python** (`pytest-dev`, `httpx`; crashed/timeout on 5/7) |
| **`SCIP` indexers** | Various | Apache-2.0 | Not installed | Compiler-env `scip-{python,ts,java,go,clang}` | **`NOT-RUN`** (external compiler toolchains unavailable) |
| **`CodeQL` CLI** | External | GitHub CodeQL Terms | Not installed | Excluded due to restrictive licence | **`NOT-RUN`** (restrictive third-party benchmark licence) |
| **`Joern` / `Semgrep` / `OpenGrok`** | External | Apache / LGPL / CDDL | Not installed | Heavy JVM / external engines outside offline benchmark env | **`NOT-RUN`** |
| **`Understand` / `Sourcetrail`** | External | Commercial / GPL (archived) | Not installed | Proprietary GUI/CLI (`Understand`); discontinued (`Sourcetrail`) | **`NOT-RUN`** |
| **`CodeWiki` / `local-ai-generate-docs` / `LocalRAG-Pro` / `LocalLLM`** | Upstream OSS | MIT / ISC | Inspected docs/architectural patterns only (`THIRD_PARTY.md`) | Deterministic patterns adapted (`wiki.py`, `impact.py`, `hybrid_rag.py`, `ollama_client.py`) | **`NOT-RUN`** (LLM upstream dependencies excluded) |

---

## Appendix N: Evidence Audit Trail for Comparison Matrix Cells (`D1`–`D9`)

Every score `●` (`1.0`), `◐` (`0.5`), or `○` (`0.0`) in Table 26 reflects either direct verified execution (Sections 5.4–5.5) or documented tool manuals cited in Section 2 (Part 2):
- **Measured Tools:** `RepoLens Full/P1` (`src/repolens/` code & 42-repo outputs), `ripgrep` (stateless NFA scanner; `D1–D3=0`, `D4=0.5` line span, `D9=1.0`), `Universal Ctags` & `tree-sitter tags` (`D1=0.5` flat tags, `D2–D3=0`, `D7=0` in full batch wrappers), `lizard` & `radon` (`D1–D3=0`, `D4=0.5` function metrics, `D6=0.5` polyglot `lizard` vs `0.0` Python-only `radon`), `aider_style` (`D1–D4=0.5` file graph PPR + snippet), `PyCG` (`D1–D2=0.5` Python call graph, `D6=0` crashes `5/7` Python repos).
- **Documented `NOT-RUN` Tools:** `CodeQL` (`D1–D2=1.0` relational AST/dataflow DB, `D3=0`, `D8=1.0` QL, `D9=0` source-available/benchmark restricted), `SCIP` (`D1=0.5`, `D2=1.0` compiler symbols, `D7=0.5`), `Joern` (`D1=1.0` CPG, `D2=0.5`, `D8=1.0`), `Semgrep` (`D1–D2=0.5`, `D8=1.0`), `OpenGrok/Zoekt` (`D1=0.5`, `D3=0.5` search scoring, `D7=0.5`), `Understand` (`D1–D2=1.0`, `D9=0` commercial), `Sourcetrail` (`D1=1.0`, `D2=0.5`, `D9=0.5` archived).

---

## Appendix O: Deterministic Calculation, Product Inventory, & Audit Scripts Index

All quantitative derived analyses, bootstrap intervals, scaling regressions, Pareto sets, product inventories, and verification checks in Sections 0, 3, 5, 6, and 7 are generated deterministically by Python scripts under `docs/paper_source/calc/`, verified via double-run byte identity checks (`sha256` identical across repeated executions):

**TABLE 54 (Appendix O).** Calculation, Product Inventory, and Master Verification Scripts (`docs/paper_source/calc/`).

| Script (`docs/paper_source/calc/`) | Seed | Primary Inputs Read | Output JSON / Markdown / Figures | Repeat Match Status |
|---|---|---|---|---|
| `run_exploratory_dev.py` (`EXPLORATORY`) | `20260101` | `16` `eval_role=dev` cloned repos + local binaries/DBs | `raw/exploratory_dev_study.json` (142,215 B) | Deterministic read-only run |
| `calc_corpus_table.py` | — | `corpus/manifest.yaml`, `bench/splits.json`, `corpus_stats.csv`, `eval_calls_final.json` | `out/corpus_42_table.json` | Verified Identical (`57625D10...`) |
| `calc_efficiency_and_scaling.py` | `20260101` | `eval_efficiency_final.json`, `eval_incremental.json`, `f1_jobs_scaling.csv`, `eval_retrieval_efficiency.json`, `feature_views_summary.json`, `task0_audit.json` | `out/efficiency_and_scaling.json` | Verified Identical (`A55169BE...`) |
| `calc_symbols_and_complexity.py` | `20260101` | `eval_symbols_final.json`, `eval_complexity_final.json`, `eval_calls_final.json`, `eval_imports_final.json`, `eval_tests_final.json`, `eval_pycg_micro.json`, `eval_robustness_final.json` | `out/symbols_and_complexity.json` | Verified Identical (`FCC270DE...`) |
| `calc_capability_and_pareto.py` | `20260101` | `efficiency_and_scaling.json`, `symbols_and_complexity.json`, `exploratory_dev_study.json` + Phase 2 JSONs | `out/capability_and_pareto.json` + Figs `F_C1`–`F_C7` (`.png/.pdf`) | Verified Identical (`81D6320E...`) |
| `calc_exploratory_summary.py` (`EXPLORATORY`) | `20260101` | `raw/exploratory_dev_study.json` | `out/exploratory_dev_summary.json` + Figs `F_C8`, `F_C9` (`.png`) | Verified Identical (`7529A0DF...`) |
| `calc_product_inventory.py` | — | `src/repolens/{ask/rules.yaml,learn/,ui/server.py}`, `pyproject.toml`, `docs/img/*`, `paper/figures/*` | `out/product_inventory.json` | Verified Identical twice (`f8451f0a...`) |
| `generate_product_appendices.py` | — | `out/product_inventory.json`, `src/repolens/ask/rules.yaml`, `docs/paper_source/NUMBERS_INDEX.csv` | `_build/part_07b_appendices_p_to_z.md` (Appendices P–T & NUMBERS INDEX rows) | Deterministic (run twice, byte-identical) |
| `verify_master_numbers.py` & `assemble_and_audit_master.py` | — | All `results/`, `bench/`, `out/*.json`, `_build/part_*.md`, `docs/REPOLENS_PAPER_MASTER.md` | Master file concatenation + Section 9 Automated Self-Audit | Deterministic verification pass |


---

# 8. Technical Appendices: Product Layer, Indices, References, and Registers (Appendices P–Y)

---

## Appendix P: Complete Deterministic Review-Rule Catalogue (`69` Rules)

Generated deterministically from `src/repolens/learn/rules/` via `calc_product_inventory.py` (`total = 69`, categories = `10`, status = `draft-needs-review`). Note disclosed bug `Item 12` (`DEP-002` dictionary key mismatch against `architecture.py` emits `0` runtime findings).

**TABLE 55 (Appendix P).** Complete Review Rule Catalogue (`69` Rules Ordered by Rule ID, `product_inventory.json`).

| Rule ID | Title | Category | Severity | Confidence | Detector Kind | Languages | Source File | Status |
|---|---|---|---|---|---|---|---|---|
| `C-001` | Unsafe bounded-less C string function (`strcpy`/`gets`/`sprintf`) | `language_specific` | `critical` | `high` | `line_regex` | `c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `C-002` | Raw `malloc`/`calloc` without immediate NULL check | `language_specific` | `minor` | `low` | `line_regex` | `c` | `maintainability_lang.yaml` | `draft-needs-review` |
| `CPP-001` | Raw owning `new` / `delete` in C++ | `language_specific` | `info` | `medium` | `line_regex` | `cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `DEP-001` | Circular import cycle (SCC) | `dependency` | `major` | `high` | `import_cycles` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-002` | Upward layer dependency | `dependency` | `minor` | `medium` | `upward_layer_dep` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-003` | Central hub function with no static tests | `dependency` | `major` | `medium` | `untested_hub` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-004` | High fan-in function without documentation | `dependency` | `info` | `high` | `undocumented_hub` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-005` | Unused import candidate | `dependency` | `info` | `medium` | `unused_import` | `python, javascript, typescript, java, go` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-006` | Dead-code candidate (no resolved callers found) | `dependency` | `info` | `low` | `dead_candidates` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-007` | Unreachable statement after return/raise/throw | `dependency` | `minor` | `medium` | `unreachable_after_return` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DUP-001` | Near-duplicate function bodies | `duplication` | `minor` | `medium` | `duplicate_functions` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `DUP-002` | Copy-pasted line block within file | `duplication` | `info` | `medium` | `duplicate_blocks` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `ERR-001` | Bare except / catch-all clause | `error_handling` | `major` | `high` | `line_regex` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-002` | Swallowed exception (empty or pass-only handler) | `error_handling` | `major` | `medium` | `empty_catch_except` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-003` | Generic Exception raised directly | `error_handling` | `info` | `high` | `line_regex` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-004` | Resource opened without context manager / try-with-resources | `error_handling` | `minor` | `medium` | `resource_without_cleanup` | `python, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-005` | Unused function parameter | `dependency` | `info` | `medium` | `unused_param` | `python, javascript, typescript, java, go` | `dependency_errors.yaml` | `draft-needs-review` |
| `GO-001` | Explicitly ignored Go error (`_ = ...`) | `language_specific` | `minor` | `medium` | `line_regex` | `go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `GO-002` | `defer` inside loop in Go | `language_specific` | `major` | `medium` | `call_in_loop` | `go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-001` | Legacy `var` declaration in JavaScript/TypeScript | `language_specific` | `info` | `high` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-002` | Loose equality (`==` / `!=`) in JS/TS | `language_specific` | `minor` | `high` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-003` | Deep callback nesting (callback hell) | `language_specific` | `minor` | `medium` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-004` | Unhandled Promise `.then(...)` without `.catch` | `language_specific` | `minor` | `low` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JV-001` | Java string comparison with `==` | `language_specific` | `major` | `medium` | `line_regex` | `java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JV-002` | Java public mutable field | `language_specific` | `minor` | `high` | `line_regex` | `java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-001` | Missing docstring on public function | `maintainability` | `info` | `high` | `missing_public_docstring` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-002` | Mutable default argument in Python | `language_specific` | `major` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-003` | Equality comparison with None (`== None` / `!= None`) | `language_specific` | `info` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-004` | TODO / FIXME comment left in code | `maintainability` | `info` | `high` | `line_regex` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-005` | Print / console debugging left in non-CLI code | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-006` | Wildcard import (`import *`) | `maintainability` | `minor` | `high` | `line_regex` | `python, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-007` | Very long source line (> 120 chars) | `maintainability` | `info` | `high` | `long_line` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-008` | Global statement mutation | `maintainability` | `minor` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-009` | Boolean flag parameter | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-010` | Deeply chained method calls (>= 4 calls) | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-011` | Mixed snake_case and camelCase in same file | `maintainability` | `info` | `low` | `mixed_naming_in_file` | `python, javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-012` | Shadowed Python builtin name | `language_specific` | `minor` | `medium` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-013` | Commented-out code block | `maintainability` | `info` | `low` | `commented_out_code` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-014` | Repeated magic number literal | `maintainability` | `info` | `low` | `repeated_magic_number` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `REL-001` | Database or network call inside loop (N+1 candidate) | `reliability` | `major` | `medium` | `call_in_loop` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-002` | Blocking I/O inside async function | `reliability` | `major` | `medium` | `blocking_in_async` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-003` | Missing timeout on HTTP client call | `reliability` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-004` | Regex compiled repeatedly inside loop | `performance` | `info` | `medium` | `call_in_loop` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-005` | In-process mutable dict/map cache or session store | `reliability` | `minor` | `low` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-006` | Missing pagination on collection query | `performance` | `minor` | `low` | `line_regex` | `python, javascript, typescript, java` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-007` | Route handler uses request input without obvious validation helper | `security` | `info` | `low` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-001` | Hard-coded secret or credential indicator | `security` | `critical` | `medium` | `hardcoded_secret` | `python, javascript, typescript, java, go, c, cpp` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-002` | SQL built via string formatting or concatenation | `security` | `critical` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-003` | Dynamic code execution or unsafe deserialization | `security` | `critical` | `high` | `line_regex` | `python, javascript, typescript, java` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-004` | Subprocess invocation with shell=True or os.system | `security` | `major` | `high` | `line_regex` | `python, javascript, typescript, c, cpp` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-005` | Disabled TLS certificate verification | `security` | `critical` | `high` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-006` | Weak hash algorithm (MD5/SHA1) near auth/password | `security` | `major` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-007` | Debug mode enabled in server runner | `security` | `major` | `high` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-008` | Wildcard CORS origin (`*`) | `security` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-009` | Insecure non-cryptographic randomness for tokens | `security` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-010` | Open redirect pattern | `security` | `minor` | `low` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-011` | Path join with request input near file access | `security` | `major` | `low` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `STR-001` | Long function body | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-002` | High cyclomatic complexity | `structure` | `major` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-003` | Deeply nested control flow | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-004` | Long parameter list | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-005` | Large class / God class | `structure` | `major` | `medium` | `class_methods_gt` | `python, javascript, typescript, java, go, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-006` | God file (excessive code LOC) | `structure` | `minor` | `high` | `file_loc_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-007` | Too many return statements | `structure` | `info` | `medium` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-008` | Long if/elif chain | `structure` | `minor` | `medium` | `elif_chain_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `TS-001` | Explicit `any` type annotation overuse | `language_specific` | `info` | `high` | `line_regex` | `typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-001` | Test function with no assertion | `testing` | `minor` | `medium` | `test_no_assertions` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-002` | Sleep inside test function | `testing` | `info` | `high` | `line_regex` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-003` | Production module has no static test links | `testing` | `info` | `medium` | `module_missing_tests` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |

---

## Appendix Q: Complete Quiz Generator Catalogue (`12` Generators)

Verified directly against `GENERATORS` in `src/repolens/learn/quiz/engine.py:16-390` (`seed = 42`, `verify_quiz_generators` structural checks pass on fixture graphs; status `IMPLEMENTED+SYNTHETIC-ONLY` for structural checks, `IMPLEMENTED+NOT-USER-EVALUATED` for learning outcomes).

**TABLE 56 (Appendix Q).** All `12` Deterministic Predict-Then-Reveal Quiz Generators (`quiz/engine.py`).

| # | Generator ID (`GENERATORS`) | Required Graph/AST Premise | Gold Answer Derivation | Ambiguity-Skip Guard | Options Cap & Status Note |
|---|---|---|---|---|---|
| 1 | `predict_callee` | Clean-parsed source/target file + `CALLS` edge with `EdgeStatus.RESOLVED`, `src != dst`. | Target `dst.qualified_name` at call-site line. | Skips `ambiguous`, `unresolved`, `dynamic`, self-recursive edges, partial files, or `<1` distinct distractor. | Up to `4` distinct (`cap 6` per run); `RESOLVED`-only. |
| 2 | `predict_caller` | Clean-parsed `CALLS` edge with `EdgeStatus.RESOLVED`, `src != dst`. | Calling function `src.qualified_name`. | Skips non-`RESOLVED` edges, partial files, or empty distractor pool. | Up to `4` distinct (`cap 6` per run); `RESOLVED`-only. |
| 3 | `predict_return_behavior` | Clean-parsed function with `function_metrics.return_count`. | 3-way bucket: `0 (void)`, `1 return point`, or `2+ return points`. | Skips if metrics missing or distractor set collapses. | Fixed `3` options (`cap 4` per run); `EXTRACTED_FACT`. |
| 4 | `predict_file_layer` | File assigned a non-`unknown` layer by `infer_layers(graph)`. | Inferred layer string for subject file. | Skips `layer == 'unknown'` or zero distinct distractors. | Up to `4`; **`Item 15` bug:** pool uses `presentation`/`infrastructure` instead of `presentation_api`/`infrastructure_config`. |
| 5 | `predict_file_role` | `classify_file_roles(graph, f)` top role != `'role unclear from structure'`. | Primary classified file role string. | Skips unclear roles or missing distractors. | Up to `4`; **`Item 15` bug:** pool uses spaced labels (`'entry point'`) vs. underscore enums (`'entry_point'`). |
| 6 | `predict_side_effect` | Function body readable on disk; `detect_side_effects(lang, lines)`. | Top matched side-effect category or `'no detected side effects'`. | Skips missing files or empty distractor pool. | Up to `4` (`cap 4` items); `STATIC_INFERENCE`. |
| 7 | `predict_import_target` | `IMPORTS` edge with `EdgeStatus.RESOLVED` across distinct files. | Target `dst_file.repo_rel_path`. | Skips non-`RESOLVED`, intra-file, or unresolved external imports. | Up to `4` (`cap 4` items); `RESOLVED`-only. |
| 8 | `predict_test_link` | Static `TESTS` edge linking resolved `src` test fn to `dst` SUT fn. | Covering test function `src.qualified_name`. | Skips SUTs lacking `TESTS` edges or `<1` distinct distractor. | Up to `4` (`cap 4` items); heuristic/resolved `TESTS`. |
| 9 | `predict_complexity_hotspot` | >= 2 clean functions with metrics and strict single maximum `cyclomatic`. | Top-ranked `fn.qualified_name` strictly above runner-up (`cc < top_cc`). | Skips if all functions tie on max CCN (`others == []`). | Up to `4` (`cap 1` item); `EXTRACTED_FACT`. |
| 10 | `predict_inheritance` | `INHERITS` or `IMPLEMENTS` edge with `EdgeStatus.RESOLVED`. | Base class / interface `dst.qualified_name`. | Skips unresolved/external bases or zero sibling classes. | Up to `4` (`cap 3` items); `RESOLVED`-only. |
| 11 | `predict_entry_point` | Clean function matching `main/__main__/app/cli/run/serve` with `>=2` repo functions. | Matched entry-point `qualified_name`. | Skips when zero entry names or `<2` functions exist. | Up to `4` (`cap 1` item); name heuristic. |
| 12 | `predict_tech_category` | Non-empty `detected_libraries` from `detect_technology_profile`. | Library architectural category (`web_framework`, `orm`, `database`, etc.). | Skips if no manifest library matched. | Up to `4` (`cap 3` items). |

---

## Appendix R: Question Router Intents & Example Query Catalogue (`8` Top-Level Intents)

Verified against `src/repolens/ask/rules.yaml` (`version = 1.0.0`, `router_rules_hash = aa1e332162c4dbc9`) and `src/repolens/ask/router.py` (`_looks_like_concept_target`, `D-6-06`).

**TABLE 57 (Appendix R).** Deterministic Question Router Intents, Sub-Intents, Priorities, and Example Queries.

| Priority | Intent ID | Sub-Intents | Pattern Count | Representative Matched Queries (`rules.yaml`) | Disambiguation / Concept Guard |
|---|---|---|---|---|---|
| `10` | `OVERVIEW` | — | `1` | `what does this project do?`, `project overview`, `entry points`, `how is this repo structured?` | Whole-repo summary; no symbol target required. |
| `20` | `HOTSPOTS` | `dead_candidates`, `untested`, `called`, `largest`, `complex` | `5` | `dead code candidates`, `untested functions`, `most called hubs`, `largest methods`, `most complex functions` | Dispatches across 5 fixed metric/degree sub-queries. |
| `30` | `TESTS` | — | `2` | `what tests cover verify_user?`, `is parse_manifest tested?`, `test coverage for login` | `_looks_like_concept_target` prevents matching multi-word prose phrases. |
| `40` | `IMPORTS` | `reverse`, `forward` | `4` | `who imports utils.py?` (`reverse`), `what does server.py import?` (`forward`) | Requires valid target module/file; prompts on multiple file matches. |
| `50` | `CALLERS` | — | `1` | `who calls verify_user?`, `where is parse_file called?`, `usages of IndexJobManager` | Rejects prose phrases without backticks/qualifiers (`D-6-06`); disambiguates ties. |
| `55` | `CALLEES` | — | `1` | `what does login call?`, `callees of main`, `dependencies of trace_flows` | Rejects un-grounded prose; expands resolved & possible call targets. |
| `60` | `EXPLAIN` | — | `1` | `explain verify_user`, `what does extract_zip_safely do?`, `describe analyze_findings` | Routes multi-word conceptual questions (`explain dependency injection`) to `CONCEPT`. |
| `70` | `DEFINE` | — | `2` | `where is GraphIR defined?`, `find parse_github_url`, `definition of build_function_lesson` | Lowest priority (`70`); falls back cleanly to `CONCEPT` / search on non-symbol prose. |

---

## Appendix S: Learning Content Inventory & `316` Draft-Status Census

Verified via `learn/content.py` (`get_content_stats`, `content_hash = 1eba6fe40bb741b2`, `ok = True`, `errors_count = 0`). Every one of the **`316`** curated content items carries status `"draft-needs-review"`: `70` concept notes + `160` interview questions + `69` Improve rules + `10` system-design prompts + `7` language line-explainer template banks (`444` AST node types total). Auxiliary curated packs (`auxiliary_counts`) include `53` package annotations, `93` naming verbs, `9` glossary terms, and `8` side-effect categories.

**TABLE 58 (Appendix S-1).** Summary Census of All `316` `draft-needs-review` Content Assets Across Subsystems.

| Subsystem / Bank | Item Count | Detailed Breakdown | `draft-needs-review` Count | Hash / Verification |
|---|---|---|---|---|
| **Concept Notes** (`concepts/`) | `70` | `19` multi-label tags (`algorithms`: 1, `api`: 5, `architecture`: 9, `auth`: 3, `concurrency`: 5, `database`: 10, `distributed`: 5, `networking`: 1, `observability`: 4, `oop`: 2, `operations`: 2, `performance`: 6, `reliability`: 2, `resilience`: 3, `security`: 11, `system-design`: 24, `testing`: 4, `web`: 5, `workflow`: 1) | `70` | Content schema valid (`0` errs) |
| **Interview Questions** (`interview/`) | `160` | `8` categories (`api_security`: 20, `architecture`: 20, `code_quality`: 20, `concurrency`: 20, `database`: 20, `javascript_ts`: 20, `python`: 20, `testing`: 20); difficulty (`easy`: 54, `hard`: 53, `medium`: 53) | `160` | Premise-checked across `8` predicates |
| **Improve Static Rules** (`rules/`) | `69` | `10` categories (see Appendix P for full 69-row table) | `69` | `DEP-002` mismatch noted (`Item 12`) |
| **System Design Prompts** (`design/`) | `10` | Classic prompts `DP-01..DP-10` with building-block requirements | `10` | Scale-it drills & block detector |
| **AST Line Templates** (`templates/`) | `7` files (`444` nodes) | Nodes per lang: `c`: 56, `cpp`: 80, `go`: 49, `java`: 57, `javascript`: 61, `python`: 64, `typescript`: 77 | `7` | `<5%` fallback on `7 dev` repos (`D-7-04`) |
| **Total Governed Content** | **`316`** | Sum across all five curated packs | **`316` (`100%`)** | `content_hash = 1eba6fe40bb741b2` |

**TABLE 59 (Appendix S-2).** Complete Enumeration of All `70` Concept Notes and `10` System Design Prompts (`draft-needs-review`).

| Kind & ID | Title | Tags / Required Building Blocks | Source File | Status |
|---|---|---|---|---|
| Concept `solid-principles` | SOLID Principles | `oop, architecture` | `01_solid-principles.md` | `draft-needs-review` |
| Concept `design-patterns` | Core Design Patterns | `oop, architecture` | `02_design-patterns.md` | `draft-needs-review` |
| Concept `dependency-injection` | Dependency Injection & Inversion of Control | `architecture, testing` | `03_dependency-injection.md` | `draft-needs-review` |
| Concept `separation-of-concerns` | Separation of Concerns & Layering | `architecture` | `04_separation-of-concerns.md` | `draft-needs-review` |
| Concept `layered-architecture` | Layered Architecture | `architecture` | `05_layered-architecture.md` | `draft-needs-review` |
| Concept `clean-architecture` | Hexagonal / Clean Architecture | `architecture` | `06_clean-architecture.md` | `draft-needs-review` |
| Concept `caching-basics` | Caching Strategies (Cache-Aside, Write-Through) | `performance, system-design` | `07_caching-basics.md` | `draft-needs-review` |
| Concept `cache-invalidation` | Cache Invalidation & Stampede Prevention | `performance, system-design` | `08_cache-invalidation.md` | `draft-needs-review` |
| Concept `redis-patterns` | In-Memory vs Distributed Caches | `system-design` | `09_redis-patterns.md` | `draft-needs-review` |
| Concept `ttl-jitter` | TTL Jitter & Thundering Herd | `system-design` | `10_ttl-jitter.md` | `draft-needs-review` |
| Concept `rate-limiting` | Rate Limiting (Token Bucket & Sliding Window) | `api, system-design` | `11_rate-limiting.md` | `draft-needs-review` |
| Concept `backpressure` | Backpressure & Load Shedding | `resilience, system-design` | `12_backpressure.md` | `draft-needs-review` |
| Concept `circuit-breaker` | Circuit Breakers & Fail-Fast | `resilience, system-design` | `13_circuit-breaker.md` | `draft-needs-review` |
| Concept `retries-backoff` | Retries, Exponential Backoff & Jitter | `resilience, system-design` | `14_retries-backoff.md` | `draft-needs-review` |
| Concept `idempotency` | Idempotency Keys & Safe Retries | `api, system-design` | `15_idempotency.md` | `draft-needs-review` |
| Concept `at-least-once` | Delivery Guarantees (At-Most vs At-Least vs Exactly-Once) | `distributed, system-design` | `16_at-least-once.md` | `draft-needs-review` |
| Concept `message-queues` | Message Queues & Async Workers | `system-design` | `17_message-queues.md` | `draft-needs-review` |
| Concept `dead-letter-queue` | Dead-Letter Queues & Poison Messages | `system-design` | `18_dead-letter-queue.md` | `draft-needs-review` |
| Concept `pagination` | Offset vs Cursor Pagination | `api, database` | `19_pagination.md` | `draft-needs-review` |
| Concept `database-indexing` | B-Tree Indexes & Query Plans | `database` | `20_database-indexing.md` | `draft-needs-review` |
| Concept `composite-indexes` | Composite Indexes & Leftmost Prefix Rule | `database` | `21_composite-indexes.md` | `draft-needs-review` |
| Concept `n-plus-one` | The N+1 Query Problem | `database, performance` | `22_n-plus-one.md` | `draft-needs-review` |
| Concept `connection-pooling` | Database Connection Pooling | `database, performance` | `23_connection-pooling.md` | `draft-needs-review` |
| Concept `transactions-acid` | ACID Transactions & Isolation Levels | `database` | `24_transactions-acid.md` | `draft-needs-review` |
| Concept `optimistic-locking` | Optimistic vs Pessimistic Concurrency Control | `database, concurrency` | `25_optimistic-locking.md` | `draft-needs-review` |
| Concept `distributed-locks` | Distributed Locks & Fencing Tokens | `distributed` | `26_distributed-locks.md` | `draft-needs-review` |
| Concept `cap-theorem` | CAP Theorem & Consistency Trade-offs | `distributed, system-design` | `27_cap-theorem.md` | `draft-needs-review` |
| Concept `eventual-consistency` | Eventual Consistency & Read-Your-Writes | `distributed, system-design` | `28_eventual-consistency.md` | `draft-needs-review` |
| Concept `read-replicas` | Read Replicas & Replication Lag | `database, system-design` | `29_read-replicas.md` | `draft-needs-review` |
| Concept `sharding` | Horizontal Sharding & Partition Keys | `database, system-design` | `30_sharding.md` | `draft-needs-review` |
| Concept `consistent-hashing` | Consistent Hashing & Virtual Nodes | `distributed, system-design` | `31_consistent-hashing.md` | `draft-needs-review` |
| Concept `load-balancing` | L4 vs L7 Load Balancing & Health Checks | `networking, system-design` | `32_load-balancing.md` | `draft-needs-review` |
| Concept `graceful-shutdown` | Graceful Shutdown & Connection Draining | `operations, system-design` | `33_graceful-shutdown.md` | `draft-needs-review` |
| Concept `health-checks` | Liveness vs Readiness Probes | `operations` | `34_health-checks.md` | `draft-needs-review` |
| Concept `structured-logging` | Structured Logging & Correlation IDs | `observability` | `35_structured-logging.md` | `draft-needs-review` |
| Concept `metrics-vs-traces` | Metrics, Logs & Distributed Tracing | `observability` | `36_metrics-vs-traces.md` | `draft-needs-review` |
| Concept `slo-sli` | SLIs, SLOs & Error Budgets | `observability, system-design` | `37_slo-sli.md` | `draft-needs-review` |
| Concept `jwt-vs-sessions` | Stateless JWTs vs Stateful Sessions | `security, auth` | `38_jwt-vs-sessions.md` | `draft-needs-review` |
| Concept `oauth2-oidc` | OAuth 2.0 & OpenID Connect Flows | `security, auth` | `39_oauth2-oidc.md` | `draft-needs-review` |
| Concept `password-hashing` | Password Hashing (Argon2 / bcrypt / Salt) | `security` | `40_password-hashing.md` | `draft-needs-review` |
| Concept `rbac-abac` | RBAC vs ABAC Authorization | `security` | `41_rbac-abac.md` | `draft-needs-review` |
| Concept `secrets-management` | Secrets Management & Rotation | `security` | `42_secrets-management.md` | `draft-needs-review` |
| Concept `input-validation` | Input Validation & Injection Prevention | `security` | `43_input-validation.md` | `draft-needs-review` |
| Concept `xss-csrf` | XSS & CSRF Defenses (CSP, SameSite, Tokens) | `security, web` | `44_xss-csrf.md` | `draft-needs-review` |
| Concept `cors-origin` | Same-Origin Policy & CORS | `security, web` | `45_cors-origin.md` | `draft-needs-review` |
| Concept `async-event-loop` | Async Event Loops vs Thread Pools | `concurrency` | `46_async-event-loop.md` | `draft-needs-review` |
| Concept `blocking-in-async` | Why Blocking I/O Stalls an Event Loop | `concurrency, performance` | `47_blocking-in-async.md` | `draft-needs-review` |
| Concept `concurrency-races` | Race Conditions, Mutexes & Deadlocks | `concurrency` | `48_concurrency-races.md` | `draft-needs-review` |
| Concept `testing-pyramid` | Testing Pyramid (Unit, Integration, E2E) | `testing` | `49_testing-pyramid.md` | `draft-needs-review` |
| Concept `mocking-boundaries` | Test Doubles, Fakes & Mocking at Boundaries | `testing` | `50_mocking-boundaries.md` | `draft-needs-review` |
| Concept `error-handling` | Explicit Error Handling & Error Boundaries | `reliability` | `51_error-handling.md` | `draft-needs-review` |
| Concept `api-versioning` | API Versioning & Backward Compatibility | `api` | `52_api-versioning.md` | `draft-needs-review` |
| Concept `cdns-edge` | CDNs, Edge Caching & Cache Headers | `web, system-design` | `53_cdns-edge.md` | `draft-needs-review` |
| Concept `websockets-sse` | Polling vs SSE vs WebSockets | `web, system-design` | `54_websockets-sse.md` | `draft-needs-review` |
| Concept `unit-testing` | Unit Testing & Isolation | `testing` | `55_unit-testing.md` | `draft-needs-review` |
| Concept `cqrs` | CQRS (Command Query Responsibility Segregation) | `architecture` | `56_cqrs.md` | `draft-needs-review` |
| Concept `owasp-security` | OWASP Top 10 & Secure Coding | `security` | `57_owasp-security.md` | `draft-needs-review` |
| Concept `error-handling-retries` | Error Handling & Retry Policies | `reliability` | `58_error-handling-retries.md` | `draft-needs-review` |
| Concept `monolith-vs-microservices` | Modular Monolith vs Microservices | `architecture` | `59_monolith-vs-microservices.md` | `draft-needs-review` |
| Concept `git-workflows` | Git Hygiene & Clean Commits | `workflow` | `60_git-workflows.md` | `draft-needs-review` |
| Concept `observability` | Observability (Logs, Metrics, Traces) | `observability` | `61_observability.md` | `draft-needs-review` |
| Concept `http-rest` | HTTP Semantics & RESTful API Design | `api, web` | `62_http-rest.md` | `draft-needs-review` |
| Concept `concurrency-async` | Concurrency & Asynchronous Execution | `concurrency` | `63_concurrency-async.md` | `draft-needs-review` |
| Concept `stateless-services` | Stateless Services & Horizontal Scaling | `architecture, system-design` | `64_stateless-services.md` | `draft-needs-review` |
| Concept `sql-basics` | SQL Joins, Indexes & Query Safety | `database` | `65_sql-basics.md` | `draft-needs-review` |
| Concept `caching` | Caching Patterns & Eviction | `performance` | `66_caching.md` | `draft-needs-review` |
| Concept `big-o-data-structures` | Time/Space Complexity & Data Structures | `algorithms` | `67_big-o-data-structures.md` | `draft-needs-review` |
| Concept `horizontal-scaling` | Horizontal vs Vertical Scaling | `system-design` | `68_horizontal-scaling.md` | `draft-needs-review` |
| Concept `config-secrets` | 12-Factor Config & Secret Hygiene | `security` | `69_config-secrets.md` | `draft-needs-review` |
| Concept `auth-vs-authz` | Authentication vs Authorization | `security, auth` | `70_auth-vs-authz.md` | `draft-needs-review` |
| Design `DP-01` | URL Shortener (bit.ly) | `persistence, caching, rate_limiting` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-02` | Rate Limiter Middleware | `rate_limiting, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-03` | Notification / Webhook Dispatcher | `queues, retries, observability` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-04` | Authentication & Session Service | `auth, persistence, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-05` | Paginated Feed / Search API | `pagination, persistence, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-06` | Background Job Worker Pool | `queues, concurrency, retries` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-07` | File Upload & Processing Pipeline | `queues, persistence, auth` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-08` | Metrics & Audit Log Collector | `observability, queues, persistence` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-09` | Multi-Tenant SaaS API | `auth, persistence, rate_limiting` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-10` | Real-Time Collaborative Workspace | `concurrency, caching, persistence` | `design/prompts.yaml` | `draft-needs-review` |

---

## Appendix T: Complete Local Web UI & Learning API Endpoint Registry (`93` Endpoints)

Enumerated verbatim from `create_ui_app()` (`src/repolens/ui/server.py`, `total = 93` HTTP endpoints, covering versioned `/api/v1/*` and backwards-compatible `/api/*` aliases behind `_SecurityASGIMiddleware`).

**TABLE 60 (Appendix T).** Complete HTTP Endpoint Registry (`93` Routes Ordered Alphabetically by Path and Method).

| # | Method | Route Path | Functional Subsystem |
|---|---|---|---|
| 1 | `GET` | `/` | UI Core & Health |
| 2 | `GET` | `/api/bundle` | Workspace API |
| 3 | `GET` | `/api/card` | Workspace API |
| 4 | `GET` | `/api/health` | UI Core & Health |
| 5 | `GET` | `/api/neighbourhood` | Workspace API |
| 6 | `GET` | `/api/search` | Graph, Source & Docs Studio |
| 7 | `GET` | `/api/source` | Graph, Source & Docs Studio |
| 8 | `GET` | `/api/stats` | Workspace API |
| 9 | `GET` | `/api/tree` | Workspace API |
| 10 | `POST` | `/api/v1/ask` | Question Router & Models |
| 11 | `GET` | `/api/v1/health` | UI Core & Health |
| 12 | `POST` | `/api/v1/history/toggle` | Workspace API |
| 13 | `GET` | `/api/v1/intake/config` | Intake & Indexing Jobs |
| 14 | `POST` | `/api/v1/intake/github/import` | Intake & Indexing Jobs |
| 15 | `POST` | `/api/v1/intake/github/inspect` | Intake & Indexing Jobs |
| 16 | `GET` | `/api/v1/intake/github/repos` | Intake & Indexing Jobs |
| 17 | `POST` | `/api/v1/intake/github/signout` | Intake & Indexing Jobs |
| 18 | `GET` | `/api/v1/intake/github/status` | Intake & Indexing Jobs |
| 19 | `DELETE` | `/api/v1/intake/github/token` | Intake & Indexing Jobs |
| 20 | `POST` | `/api/v1/intake/github/token` | Intake & Indexing Jobs |
| 21 | `POST` | `/api/v1/intake/github/tree` | Intake & Indexing Jobs |
| 22 | `POST` | `/api/v1/intake/local/open` | Intake & Indexing Jobs |
| 23 | `POST` | `/api/v1/intake/local/pick` | Intake & Indexing Jobs |
| 24 | `POST` | `/api/v1/intake/local/scan` | Intake & Indexing Jobs |
| 25 | `POST` | `/api/v1/intake/upload/batch` | Intake & Indexing Jobs |
| 26 | `POST` | `/api/v1/intake/upload/begin` | Intake & Indexing Jobs |
| 27 | `POST` | `/api/v1/intake/upload/cancel` | Intake & Indexing Jobs |
| 28 | `POST` | `/api/v1/intake/upload/finish` | Intake & Indexing Jobs |
| 29 | `POST` | `/api/v1/intake/upload/zip` | Intake & Indexing Jobs |
| 30 | `GET` | `/api/v1/jobs/{job_id}` | Intake & Indexing Jobs |
| 31 | `POST` | `/api/v1/jobs/{job_id}/cancel` | Intake & Indexing Jobs |
| 32 | `POST` | `/api/v1/models/config` | Question Router & Models |
| 33 | `POST` | `/api/v1/models/probe` | Question Router & Models |
| 34 | `GET` | `/api/v1/models/status` | Question Router & Models |
| 35 | `POST` | `/api/v1/models/test` | Question Router & Models |
| 36 | `GET` | `/api/v1/projects` | Project Workspace Store |
| 37 | `POST` | `/api/v1/projects/clear` | Project Workspace Store |
| 38 | `POST` | `/api/v1/projects/demo` | Project Workspace Store |
| 39 | `DELETE` | `/api/v1/projects/{project_id}` | Project Workspace Store |
| 40 | `PATCH` | `/api/v1/projects/{project_id}` | Project Workspace Store |
| 41 | `POST` | `/api/v1/projects/{project_id}/ask` | Question Router & Models |
| 42 | `POST` | `/api/v1/projects/{project_id}/ask/synthesize` | Question Router & Models |
| 43 | `GET` | `/api/v1/projects/{project_id}/bundle` | Project Workspace Store |
| 44 | `GET` | `/api/v1/projects/{project_id}/card` | Project Workspace Store |
| 45 | `GET` | `/api/v1/projects/{project_id}/chats` | Project Workspace Store |
| 46 | `POST` | `/api/v1/projects/{project_id}/chats` | Project Workspace Store |
| 47 | `DELETE` | `/api/v1/projects/{project_id}/chats/{chat_id}` | Project Workspace Store |
| 48 | `GET` | `/api/v1/projects/{project_id}/chats/{chat_id}` | Project Workspace Store |
| 49 | `GET` | `/api/v1/projects/{project_id}/diff` | Project Workspace Store |
| 50 | `POST` | `/api/v1/projects/{project_id}/docs/generate` | Graph, Source & Docs Studio |
| 51 | `GET` | `/api/v1/projects/{project_id}/examples` | Project Workspace Store |
| 52 | `GET` | `/api/v1/projects/{project_id}/history` | Project Workspace Store |
| 53 | `POST` | `/api/v1/projects/{project_id}/history/toggle` | Project Workspace Store |
| 54 | `GET` | `/api/v1/projects/{project_id}/impact` | Project Workspace Store |
| 55 | `GET` | `/api/v1/projects/{project_id}/learn/architecture` | Learning & Comprehension Lessons |
| 56 | `GET` | `/api/v1/projects/{project_id}/learn/artifacts` | Learning & Comprehension Lessons |
| 57 | `GET` | `/api/v1/projects/{project_id}/learn/class` | Learning & Comprehension Lessons |
| 58 | `GET` | `/api/v1/projects/{project_id}/learn/design` | Interview & System Design Prep |
| 59 | `GET` | `/api/v1/projects/{project_id}/learn/diagram` | Learning & Comprehension Lessons |
| 60 | `POST` | `/api/v1/projects/{project_id}/learn/explain-back` | Learning & Comprehension Lessons |
| 61 | `GET` | `/api/v1/projects/{project_id}/learn/file` | Learning & Comprehension Lessons |
| 62 | `GET` | `/api/v1/projects/{project_id}/learn/findings` | Learning & Comprehension Lessons |
| 63 | `POST` | `/api/v1/projects/{project_id}/learn/findings/{fingerprint}/status` | Learning & Comprehension Lessons |
| 64 | `GET` | `/api/v1/projects/{project_id}/learn/function` | Learning & Comprehension Lessons |
| 65 | `GET` | `/api/v1/projects/{project_id}/learn/glossary` | Learning & Comprehension Lessons |
| 66 | `GET` | `/api/v1/projects/{project_id}/learn/interview` | Interview & System Design Prep |
| 67 | `GET` | `/api/v1/projects/{project_id}/learn/lines` | Learning & Comprehension Lessons |
| 68 | `GET` | `/api/v1/projects/{project_id}/learn/module` | Learning & Comprehension Lessons |
| 69 | `GET` | `/api/v1/projects/{project_id}/learn/overview` | Graph, Source & Docs Studio |
| 70 | `GET` | `/api/v1/projects/{project_id}/learn/progress/export` | Learning & Comprehension Lessons |
| 71 | `POST` | `/api/v1/projects/{project_id}/learn/progress/import` | Learning & Comprehension Lessons |
| 72 | `POST` | `/api/v1/projects/{project_id}/learn/progress/reset` | Learning & Comprehension Lessons |
| 73 | `GET` | `/api/v1/projects/{project_id}/learn/quiz` | Adaptive Practice & Leitner |
| 74 | `POST` | `/api/v1/projects/{project_id}/learn/quiz/answer` | Adaptive Practice & Leitner |
| 75 | `GET` | `/api/v1/projects/{project_id}/neighbourhood` | Project Workspace Store |
| 76 | `POST` | `/api/v1/projects/{project_id}/open` | Project Workspace Store |
| 77 | `POST` | `/api/v1/projects/{project_id}/reindex` | Project Workspace Store |
| 78 | `POST` | `/api/v1/projects/{project_id}/retrieval/evaluate` | Project Workspace Store |
| 79 | `GET` | `/api/v1/projects/{project_id}/search` | Graph, Source & Docs Studio |
| 80 | `POST` | `/api/v1/projects/{project_id}/search/hybrid` | Graph, Source & Docs Studio |
| 81 | `GET` | `/api/v1/projects/{project_id}/source` | Graph, Source & Docs Studio |
| 82 | `GET` | `/api/v1/projects/{project_id}/staleness` | Project Workspace Store |
| 83 | `GET` | `/api/v1/projects/{project_id}/stats` | Project Workspace Store |
| 84 | `GET` | `/api/v1/projects/{project_id}/tree` | Project Workspace Store |
| 85 | `POST` | `/api/v1/projects/{project_id}/wiki` | Graph, Source & Docs Studio |
| 86 | `GET` | `/api/v1/projects/{project_id}/wiki/download` | Graph, Source & Docs Studio |
| 87 | `GET` | `/api/v1/projects/{project_id}/wiki/page` | Graph, Source & Docs Studio |
| 88 | `GET` | `/api/v1/projects/{project_id}/wiki/tree` | Graph, Source & Docs Studio |
| 89 | `GET` | `/app` | Workspace API |
| 90 | `GET` | `/docs` | Graph, Source & Docs Studio |
| 91 | `GET` | `/github` | Workspace API |
| 92 | `GET` | `/static/{asset:path}` | UI Core & Health |
| 93 | `GET` | `/studio` | Workspace API |

---

## Appendix U: Master Figure and Table Inventory (`Fig. 1`–`Fig. 15`, `F-B1`–`F-B7`, `TABLE 1`–`TABLE 67`)

**TABLE 61 (Appendix U-1).** Complete Figure Inventory with File Paths, Axes/Units, and Status.

| Figure ID | File Path & Format | Visual Summary, Axes & Units | Status |
|---|---|---|---|
| Fig. 1 | `docs/paper_source/calc/out/figures/F_C1_capability_heatmap.png` (`.pdf`) | 16x9 matrix heatmap: 16 tools (sorted by CCI) x 9 dimensions D1-D9; discrete scores `{0.0, 0.5, 1.0}` matching Table 26. | DERIVED / GENERATED |
| Fig. 2 | `docs/paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png` (`.pdf`) | Grouped bar chart of definition Jaccard `J^(3)` (`[0,1]`) vs. RepoLens across 7 languages & 42 repos with 95% cluster CIs (Table 28). | DERIVED / GENERATED |
| Fig. 3 | `docs/paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png` | `EXPLORATORY/POST-HOC` heatmap: per-language mean Jaccard `J^(3)` (`[0,1]`) on `16 dev` repos vs. `tree_sitter_tags`, `ctags`, `ripgrep`. | EXPLORATORY / GENERATED |
| Fig. 4 | `docs/paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png` (`.pdf`) | `EXPLORATORY/POST-HOC` Bland–Altman bias `delta_bar` (CCN units) & 95% LoA across `dev` repos (`lizard` +0.016, Java +0.564, `radon` -1.221, Table 33). | EXPLORATORY / GENERATED |
| Fig. 5 | `docs/paper_source/calc/out/figures/F_C4_speed_ratio_forest.png` (`.pdf`) | Log-scale forest plot: matched-pair wall-time ratios `RL_Full / Baseline` (`[0.05, 100]`, parity line at `1.0x`) + 95% bootstrap CIs (Table 36). | DERIVED / GENERATED |
| Fig. 6 | `docs/paper_source/calc/out/figures/F_C3_scaling_exponents.png` (`.pdf`) | Two-panel OLS log-log plot: `log10(t_ms)` vs. `log10(LOC_code)` across 42 repos & scaling slopes `b in [0.342, 1.150]` + 95% CIs (Table 37). | DERIVED / GENERATED |
| Fig. 7 | `docs/paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png` | `EXPLORATORY/POST-HOC` stage-share plot (`%` cold runtime across 6 stages: `ingest` 43.0%, `store_write` 19.9%, `resolve` 18.3%, `16 dev` repos). | EXPLORATORY / GENERATED |
| Fig. 8 | `docs/paper_source/calc/out/figures/F_C6_retrieval_breakeven.png` (`.pdf`) | Break-even query counts `Q*` (queries) to amortize Full/P1 indexing vs. `ripgrep` CLI scans across `22 TRAINVAL` repos (`B4` `n=19`; `B2 Q*=14.06`). | DERIVED / GENERATED |
| Fig. 9 | `docs/paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png` (`.pdf`) | Scatter/frontier: median wall time (ms) vs. `CCI_eq in [0,1]`; 5 Pareto tools (`rg`, `ctags`, `aider`, `rl_p1`, `rl_full`) & 4 dominated tools. | DERIVED / GENERATED |
| Fig. 10 | `docs/img/phase6_landing.png` | UI screenshot: Phase 6 Landing screen (`Upload`, `Open local folder`, `Connect GitHub`, demo link, `Recent projects`). | UI CAPTURE |
| Fig. 11 | `docs/img/phase6_progress_complete.png` | UI screenshot: Indexing completion progress screen (`acme/secret-repo`, `ready`, counts & `Start asking questions ->`). | UI CAPTURE |
| Fig. 12 | `docs/img/phase6_workspace_ask.png` | UI screenshot: 3-pane Ask view (`student_app`, `113.47 ms`, Source Inspector, `'Observed in source'` pill `Item 19`). | UI CAPTURE |
| Fig. 13 | `docs/img/phase7_architecture.png` | UI screenshot: Architecture view (`Layer Dependency Map`: `other (200 files)`, empty raw `flowchart TD`). | UI CAPTURE |
| Fig. 14 | `docs/img/phase7_learn_overview.png` | UI screenshot: Learn overview (`Draft items: 316` pill, visible `'undefined. undefined'` empty card defect `Item 19b`). | UI CAPTURE |
| Fig. 15 | `docs/img/phase7_practice.png` | UI screenshot: Adaptive Practice quiz view (`5 questions ready`, layer classification MCQs). | UI CAPTURE |
| F-B1..F-B7 | `results/phase4/figures/F-B1..F-B7_*.png` | Pre-registered RQ-B figure placeholders (main NDCG@10, degradation, E3/X2 ablations, H2 strata, learning curves, SHAP, E6/E7). | `[PENDING-HUMAN-LABELS]` |

**TABLE 62 (Appendix U-2).** Master Section-to-Table Map (`TABLE 1`–`TABLE 67`).

| Table Range | Section / Appendix | Summary Coverage | Primary Provenance |
|---|---|---|---|
| `TABLE 1`–`TABLE 8` | Front & §0 | IEEE mapping, Project State Snapshot, Check/Linter/Pytest Results, Frozen Hashes, v2 Change Log, Phase 1–7 Status Matrix, Content & Discrepancy Summaries | Git history, pytest/mypy/ruff, `product_inventory.json`, `HANDOFF.md` |
| `TABLE 9` | §1.5 | Pre-Registered RQ-B Hypotheses (`H1`, `H1b`, `H1c`, `H2`, `H3_dense`, `H3`, `C1`/`C1b`) & Product Audit Hypotheses | `docs/ANALYSIS_PLAN.md` |
| `TABLE 10` | §2.13 | Cross-Family Architectural Capability Matrix across 12 Literature/Tool Families | Workspace docs & Section 5 |
| `TABLE 11`–`TABLE 12` | §3.1, §3.7 | Core Mathematical Notation Summary (`Eq. (1)–(15)`) & Declarative Decision-Point Rules | `src/repolens/metrics/decision_points.yaml` |
| `TABLE 13`–`TABLE 17` | §3.12, §3.14 | Authoritative 41-Feature Specs (`L1..L8`, `C1..C12`, `G1..G14`, `R1..R7`), Exploratory `D1..D2`/`F1`, Evidence Schema | `src/repolens/features/*.py`, `evidence/builder.py` |
| `TABLE 18`–`TABLE 21` | §3.17 | Intake/Zip Guardrails, UI Security Threat Model, 69 Review Rules by Category, UI/Learn Performance Budgets vs `501.80 ms` Failure | `src/repolens/ui/{intake,security,server}.py`, `learn/rules/` |
| `TABLE 22`–`TABLE 24` | §4.3–§4.4 | Product Evaluation Designs (`F1`–`F4`, `O21`), RQ-A Experimental Matrix, Pre-Registered RQ-B Experimental Matrix | `learn/audit.py`, `pilot_study/`, `EVAL_PROTOCOL.md`, `ANALYSIS_PLAN.md` |
| `TABLE 25`–`TABLE 39` | §5.1–§5.6 | Comparative Study: Taxonomy, CCI Matrix, Applicability, Corpus/Dev Overlap, Output Volume, Native vs Naive/PyCG, B4 vs B4a, Bland–Altman, Efficiency, Scaling, Ratios, Synthesis, Learning Aid Comparison | `results/phase2/`, `docs/paper_source/calc/out/*.json` |
| `TABLE 40`–`TABLE 45` | §6.1, §6.4 | `[SYNTHETIC]` Controls, Empty `T-B1`–`T-B15` Templates (`[PENDING]`), Learning Verification Boundaries & Feature Status Registry | `results/phase4/`, `learn/`, `ask/` |
| `TABLE 46`–`TABLE 54` | App. A–O | Full Notation (`Eq. (1)–(55)`), 41+3 Schema Order, QNames, Fixtures, Confidence, Seeds, 42-Repo Table, Tool Inventory, Calc Index | `corpus/manifest.yaml`, `bench/splits.json`, `calc/*.py` |
| `TABLE 55`–`TABLE 67` | App. P–Y | 69 Review Rules, 12 Quiz Generators, 8 Router Intents, 316 Content Items (70 Concepts + 10 Design), 93 API Endpoints, Figs/Tables, NUMBERS INDEX, 49 IEEE Refs, PENDING & Discrepancy Registers | `product_inventory.json`, `NUMBERS_INDEX.csv`, `REFERENCES.md`, `HANDOFF.md` |

---

## Appendix V: Embedded Master `NUMBERS INDEX`

Extends the original `111`-row `docs/paper_source/NUMBERS_INDEX.csv` with verified Phase 6–7 & current code-verification numbers (`calc_product_inventory.py`, pytest/mypy/ruff runs), verified by `verify_master_numbers.py`.

**TABLE 63 (Appendix V).** Complete Embedded `NUMBERS INDEX` (All `MEASURED`, `DERIVED`, `EXPLORATORY`, `SYNTHETIC`, and `PENDING` Values).

| ID | Value | Unit | Kind | Source | Master Section |
|---|---|---|---|---|---|
| `CORPUS_REPOS` | `42` | `repos` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4 |
| `CORPUS_FILES_SEEN` | `19039` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 4.3;5.4 |
| `CORPUS_FILES_PARSED` | `17547` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_FILES_PARTIAL` | `739` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_LOC_CODE` | `2596622` | `loc` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4;App. I |
| `CORPUS_LOC_TOTAL` | `3274156` | `loc` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4 |
| `CORPUS_NODES_TOTAL` | `129039` | `nodes` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_DEFINITIONS_TOTAL` | `91754` | `symbols` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_EDGES_TOTAL` | `1016046` | `edges` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_CALLS_TOTAL` | `666187` | `calls` | `MEASURED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 2.12;5.4 |
| `CORPUS_RESOLVED_EDGES_TOTAL` | `456401` | `edges` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `BENCH_REPOS_TOTAL` | `30` | `repos` | `MEASURED` | `bench/splits.json` | 3.16 |
| `TRAINVAL_REPOS_COUNT` | `22` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `TEST_REPOS_COUNT` | `8` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `WEAK_ONLY_REPOS_COUNT` | `12` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `SPDLOG_CLEAN_PARSE_RATE` | `0.1899` | `ratio` | `MEASURED` | `bench/splits.json` | 3.16;5.4 |
| `CLEAN_PARSE_C` | `0.783` | `ratio` | `MEASURED` | `results/phase2/tables/T1_corpus_summary.csv` | 5.4 |
| `CLEAN_PARSE_CPP` | `0.505` | `ratio` | `MEASURED` | `results/phase2/tables/T1_corpus_summary.csv` | 5.4 |
| `FIXTURE_PASS_PY` | `94.4` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_JS` | `97.1` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_TS` | `100.0` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_JAVA` | `85.2` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_GO` | `88.9` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_C` | `91.2` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_CPP` | `83.8` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `RL_FULL_MED_WALL_MS` | `2291.2265` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_P2_WARM_MED_WALL_MS` | `2262.0` | `ms` | `MEASURED` | `results/phase2/tables/T7_efficiency_baselines.csv` | 5.5 |
| `RL_P1_MED_WALL_MS` | `1356.21` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_STARTUP_MS` | `685.394` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_MED_KLOC_PER_SEC` | `7.597` | `kloc/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_MED_RSS_MB` | `83.3848` | `MB` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_MED_KB_PER_KLOC` | `402.565` | `KB/KLOC` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_DEFS_PER_SEC` | `365.9` | `defs/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_EDGES_PER_SEC` | `3779.2` | `edges/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_RG_MED_WALL_MS` | `57.0245` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_CTAGS_MED_WALL_MS` | `168.296` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_TS_TAGS_MED_WALL_MS` | `742.6725` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_LIZARD_MED_WALL_MS` | `1066.136` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_AIDER_MED_WALL_MS` | `1204.5545` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_RADON_MED_WALL_MS` | `667.157` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_PYCG_MED_WALL_MS` | `24292.071` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_RG` | `54.3745` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_CTAGS` | `19.4038` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_TS` | `3.4328` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_LIZARD` | `3.13` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_AIDER` | `2.4466` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_RADON` | `7.7664` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_PYCG` | `0.0779` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_FULL` | `1.15037` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_P1` | `1.04861` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_CTAGS` | `0.71669` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RG` | `0.42233` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_TS_TAGS` | `0.34223` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_RSS` | `0.40689` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BREAKEVEN_QSTAR_B2_FULL` | `14.0613` | `queries` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `BREAKEVEN_QSTAR_B2_P1` | `8.2205` | `queries` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `B2_QUERY_P50_MS` | `0.216` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `RG_QUERY_P50_MS` | `176.825` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `FEAT_EXTRACT_MED_MS_PER_Q` | `477.13` | `ms/query` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `INCR_CLICK_SPEEDUP` | `1.086` | `ratio` | `MEASURED` | `results/phase2/tables/T8_incremental_summary.csv` | 5.5 |
| `INCR_DOCTEST_SPEEDUP` | `1.149` | `ratio` | `MEASURED` | `results/phase2/tables/T8_incremental_summary.csv` | 5.5 |
| `SYM_JACCARD_TS_TAGS_42` | `0.86509` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_CTAGS_42` | `0.632598` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_RG_42` | `0.371562` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_PY_AST_7` | `0.991384` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_RESOLVED_PCT` | `23.32` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_AMBIGUOUS_PCT` | `15.43` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_UNRES_PCT` | `60.62` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `PYCG_MICRO_NATIVE_F1` | `0.928571` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `PYCG_MICRO_PYCG_F1` | `0.785714` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `PYCG_MICRO_NAIVE_F1` | `0.75` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `COMP_LIZARD_POOLED_RHO` | `0.880295` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_LIZARD_POOLED_EXACT` | `0.909269` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_RADON_POOLED_RHO` | `0.425162` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_RADON_POOLED_EXACT` | `0.485415` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `ROBUST_10PCT_RANDOM_RHO` | `0.988162` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | App. G |
| `ROBUST_50PCT_RANDOM_RHO` | `0.921855` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | App. G |
| `DENSE_PROXY_E5_MRR10` | `0.6838` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `DENSE_PROXY_BGE_MRR10` | `0.6393` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `DENSE_PROXY_MINILM_MRR10` | `0.6074` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `CCI_RL_FULL_EQ` | `1.0` | `index` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2;5.5 |
| `CCI_RL_P1_EQ` | `0.6667` | `index` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2;5.5 |
| `CCI_MC_SPEARMAN_MEAN` | `0.8549` | `rho` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2 |
| `DEV_EXP_SYM_JACCARD_TS` | `0.813671` | `jaccard` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_SYM_JACCARD_CTAGS` | `0.536051` | `jaccard` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_SAME_DST` | `42224` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_NAT_RES_NAI_AMB` | `12242` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_NAI_RES_NAT_UNRES` | `4965` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_RANK_B4_B4A_KENDALL` | `-0.071607` | `tau` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_STATIC_FILE_PPR_KENDALL` | `0.513103` | `tau` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_STAGE_INGEST_SHARE` | `0.43024` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_STAGE_RESOLVE_SHARE` | `0.183438` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_STAGE_STORE_SHARE` | `0.199169` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_BA_LIZARD_EXACT` | `0.912586` | `ratio` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_BA_RADON_BIAS` | `-1.2208` | `ccn` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `SYN_SIM_NULL_BOOT_REJ` | `0.025` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_SIM_NULL_WILCOXON_REJ` | `0.075` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_SIM_POWER_BOOT_REJ` | `0.9583` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_PLANTED_B6_NDCG10` | `0.3821` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_PLANTED_B7_NDCG10` | `0.8984` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_PLANTED_C1_NDCG10` | `0.4052` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_E4_DROP40_NDCG10` | `0.798478` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SWE_SCREEN_QUAL_REPOS` | `11` | `repos` | `MEASURED` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `SWE_SCREEN_QUAL_INSTANCES` | `425` | `instances` | `MEASURED` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `PEND_GOLD_CALL_PREC_7LANG` | `[PENDING: human annotations]` | `precision` | `PENDING` | `results/phase2/tables/T3_call_resolution.csv` | 5.4;6.5 |
| `PEND_RQB_E1_NDCG10` | `[PENDING: human labels]` | `ndcg10` | `PENDING` | `results/phase4/dev/tables/T-B2_e1_main_systems.csv` | 6.1 |
| `PEND_RQB_HOLM_H1` | `[PENDING: human labels]` | `delta_ndcg` | `PENDING` | `results/phase4/dev/tables/T-B3_holm_confirmatory.csv` | 6.1 |
| `PEND_E8_BUNDLE_AUDIT` | `[PENDING: human E8 audit]` | `precision` | `PENDING` | `docs/ANALYSIS_PLAN.md` | 6.2 |
| `PEND_E9_SWEBENCH_RECALL10` | `[PENDING: clones absent]` | `recall10` | `PENDING` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `PEND_USABILITY_PILOT_RESULTS` | `[PENDING: pilot not run]` | `scores` | `PENDING` | `docs/usability_pilot/PROTOCOL.md` | 6.4 |
| `PEND_EXT_TOOLS_NOT_RUN` | `[PENDING/NOT-RUN: CodeQL/SCIP/Joern/Semgrep/Understand/Sourcetrail]` | `status` | `PENDING` | `results/phase2/tables/T10_tool_availability.csv` | 5.3 |
| `FEATURE_SCHEMA_VERSION` | `1.0.2` | `semver` | `MEASURED` | `src/repolens/features/schema.py` | 0.4;3.12 |
| `FEATURE_SCHEMA_HASH` | `81860d5e8db45b9e` | `hex16` | `MEASURED` | `src/repolens/features/schema.py` | 0.4;3.12 |
| `POOL_CONFIG_HASH` | `3e3679f70bbe043d` | `hex16` | `MEASURED` | `src/repolens/retrieve/pool.py` | 0.4;3.11 |
| `TEST_ACCESS_LOG_BYTES` | `164` | `bytes` | `MEASURED` | `bench/test_access.log` | 0.4;3.16 |
| `SPLITS_JSON_BYTES` | `3419` | `bytes` | `MEASURED` | `bench/splits.json` | 0.4;3.16 |
| `ANALYSIS_PLAN_BYTES` | `16827` | `bytes` | `MEASURED` | `docs/ANALYSIS_PLAN.md` | 0.4;4 |
| `PRODUCT_ROUTES_TOTAL` | `93` | `routes` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17;App. T |
| `PRODUCT_ROUTER_INTENTS_TOTAL` | `8` | `intents` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17c;App. R |
| `PRODUCT_ROUTER_RULES_HASH` | `aa1e332162c4dbc9` | `hex16` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17c;App. R |
| `PRODUCT_RULES_TOTAL` | `69` | `rules` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17g;App. P |
| `PRODUCT_CONCEPTS_TOTAL` | `70` | `concepts` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_INTERVIEW_QS_TOTAL` | `160` | `questions` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_DESIGN_PROMPTS_TOTAL` | `10` | `prompts` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_TEMPLATE_NODES_TOTAL` | `444` | `ast_nodes` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_DRAFT_ITEMS_TOTAL` | `316` | `items` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 0.5;3.17i;App. S |
| `LEARN_CONTENT_HASH` | `1eba6fe40bb741b2` | `hex16` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `QUIZ_GENERATORS_TOTAL` | `12` | `generators` | `MEASURED` | `src/repolens/learn/quiz/engine.py` | 3.17h;App. Q |
| `UI_ASK_100KLOC_P95_MS` | `501.80` | `ms` | `MEASURED` | `tests/integration/test_ui_scale.py` | 0.8;3.17k |
| `LINE_EXPLAINER_FALLBACK_CLICK_PCT` | `0.37` | `pct` | `MEASURED` | `docs/DECISIONS.md` | 3.17d;3.17k |
| `LINE_EXPLAINER_FALLBACK_DOCTEST_PCT` | `3.34` | `pct` | `MEASURED` | `docs/DECISIONS.md` | 3.17d;3.17k |
| `MYPY_STRICT_TOTAL_ERRORS` | `166` | `errors` | `MEASURED` | `mypy --strict src` | 0.8;9 |
| `MYPY_STRICT_LEARN_ERRORS` | `150` | `errors` | `MEASURED` | `mypy --strict src` | 0.8;3.17g;6.5 |
| `PYTEST_FULL_NON_NUMPY_PASSED` | `197` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PYTEST_FULL_NON_NUMPY_FAILED` | `3` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PYTEST_FULL_NON_NUMPY_SKIPPED` | `2` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PEND_F1_EXPLAIN_AUDIT` | `[PENDING: human F1 audit]` | `precision` | `PENDING` | `src/repolens/learn/audit.py` | 3.17d;4.3 |
| `PEND_F2_RULE_PRECISION_AUDIT` | `[PENDING: human F2 audit]` | `precision` | `PENDING` | `src/repolens/learn/audit.py` | 3.17g;4.3 |
| `PEND_F4_LEARNING_OUTCOME_PILOT` | `[PENDING: pilot study not run]` | `scores` | `PENDING` | `docs/pilot_study/PROTOCOL.md` | 4.3;6.4 |

---

## Appendix W: Complete Numbered IEEE-Style Reference List (`[1]`–`[49]`)

Per Rule 0.4, zero authors, venues, years, pages, or DOIs were invented. Entries `[1]`–`[15]` preserve the exact `TODO-VERIFY` verification markers from `paper/refs.bib` and `paper/REFS_TODO.md`; `[16]`–`[45]` carry forward `docs/paper_source/REFERENCES.md`; and `[46]`–`[49]` register the four repository-comprehension references documented in `THIRD_PARTY.md`.

**TABLE 64 (Appendix W).** IEEE-Style Bibliography and Verification Ledger (`49` Entries; All Carry Explicit `TODO-VERIFY`).

| # | Key | Verified Workspace Metadata / IEEE Citation Skeleton | Sections Cited | `TODO-VERIFY` Column (Exact Missing Fields) |
|---|---|---|---|---|
| `[1]` | `treesitter` | *Tree-sitter: An incremental parsing system for programming tools* (`tree-sitter 0.25.2`, MIT). | 2.2, 3.4, 5 | `TODO-VERIFY`: Confirm canonical author (Max Brunsfeld et al.), release year, URL. |
| `[2]` | `ctags` | *Universal Ctags* (`v6.1.0`, GPL-2.0). | 2.2, 5 | `TODO-VERIFY`: Confirm maintainer list citation, year, repository URL. |
| `[3]` | `ripgrep` | *ripgrep (`rg`)* (`16.0.0`, rev `669cb4c755`, MIT / Unlicense). | 2.1, 5, 6.3 | `TODO-VERIFY`: Confirm Andrew Gallant citation, year, URL. |
| `[4]` | `lizard` | *Lizard: Cyclomatic complexity analyzer* (`1.26.1`, MIT). | 2.7, 5 | `TODO-VERIFY`: Confirm Terry Yin citation, year, URL. |
| `[5]` | `radon` | *Radon: Python code metrics* (`6.0.1`, MIT). | 2.7, 5 | `TODO-VERIFY`: Confirm Michele Lacchia citation, year, URL. |
| `[6]` | `pycg` | *PyCG: Practical Call Graph Generation in Python* (`pycg 0.0.8`, Apache-2.0). | 2.4, 5 | `TODO-VERIFY`: Confirm Vitalis Salis et al., ICSE year, venue pages, DOI. |
| `[7]` | `aider` | *Aider Repository Map* (analogue reimplemented with `networkx 3.7`). | 2.3, 3.10, 5 | `TODO-VERIFY`: Confirm Paul Gauthier / Aider docs URL & access date. |
| `[8]` | `e5small` | *`intfloat/e5-small-v2` text embeddings* (`33.4M`, MIT, HF SHA `ffb93f3b...`). | 2.8, 3.10, 4.5, 6 | `TODO-VERIFY`: Confirm Liang Wang et al. citation, year, HF/arXiv reference. |
| `[9]` | `lightgbm` | *LightGBM: A Highly Efficient Gradient Boosting Decision Tree* (`4.7.0` measured, MIT). | 2.10, 3.13 | `TODO-VERIFY`: Confirm Guolin Ke et al., NeurIPS 2017 pages & venue. |
| `[10]` | `scikitlearn` | *Scikit-learn: Machine Learning in Python* (`1.9.1` measured, BSD-3-Clause). | 2.10, 3.13 | `TODO-VERIFY`: Confirm Pedregosa et al., JMLR 2011 volume/pages. |
| `[11]` | `swebench` | *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* | 2.11, 3.16, 4.4, 6.1 | `TODO-VERIFY`: Confirm Jimenez et al., ICLR 2024 full authors & OpenReview/arXiv ID. |
| `[12]` | `bm25` | *The Probabilistic Relevance Framework: BM25 and Beyond* (incl. BM25F). | 2.10, 3.10 | `TODO-VERIFY`: Confirm Robertson & Zaragoza, FnTIR 2009 vol/pages (+ Robertson et al. CIKM 2004). |
| `[13]` | `pagerank` | *The PageRank Citation Ranking: Bringing Order to the Web*. | 2.3, 3.10, 3.12 | `TODO-VERIFY`: Confirm Page, Brin, Motwani, Winograd, Stanford 1999 TR. |
| `[14]` | `holm1979` | *A Simple Sequentially Rejective Multiple Test Procedure*. | 4.2, 6.1 | `TODO-VERIFY`: Confirm Sture Holm, Scand. J. Statist. 1979 volume/pages. |
| `[15]` | `wilson1927` | *Probable Inference, the Law of Succession, and Statistical Inference*. | 4.2, 4.3, 6.2 | `TODO-VERIFY`: Confirm Edwin B. Wilson, JASA 1927 volume/pages. |
| `[16]` | `todo-grep` | POSIX / GNU `grep` pattern scanner. | 2.1 | `TODO-VERIFY`: Verify canonical GNU `grep` / IEEE POSIX reference. |
| `[17]` | `todo-opengrok` | `OpenGrok` source code search and cross-reference engine. | 2.1, 5 | `TODO-VERIFY`: Verify upstream docs, maintainer, CDDL licence, URL. |
| `[18]` | `todo-zoekt` | `Zoekt` fast trigram-based code search engine. | 2.1, 5 | `TODO-VERIFY`: Verify Han-Wen Nienhuys / Sourcegraph Zoekt repo URL & docs. |
| `[19]` | `todo-scip` | `SCIP` Code Intelligence Protocol & language indexers (`scip-*`). | 2.2, 5 | `TODO-VERIFY`: Verify Sourcegraph SCIP spec, repo URL, licence. |
| `[20]` | `todo-sourcegraph` | `Sourcegraph` code search & navigation platform. | 2.2 | `TODO-VERIFY`: Verify canonical documentation / engineering citation. |
| `[21]` | `todo-jarvis` | `Jarvis` demand-driven Python call graph generator. | 2.4 | `TODO-VERIFY`: Verify authors, ICSE/venue year, pages, DOI. |
| `[22]` | `todo-codeql` | GitHub `CodeQL` semantic code analysis engine. | 2.5, 5 | `TODO-VERIFY`: Verify CodeQL docs, De Moor et al. Semmle papers, licence URL. |
| `[23]` | `todo-joern` | `Joern` Code Property Graph (CPG) analysis platform. | 2.5, 5 | `TODO-VERIFY`: Verify Yamaguchi et al. IEEE S&P 2014 CPG paper & Joern URL. |
| `[24]` | `todo-semgrep` | `Semgrep` static syntactic/semantic pattern engine. | 2.5, 5 | `TODO-VERIFY`: Verify Semgrep docs, repo URL, LGPL licence. |
| `[25]` | `todo-understand` | SciTools `Understand` IDE & static metrics browser. | 2.6, 5 | `TODO-VERIFY`: Verify SciTools vendor docs & version. |
| `[26]` | `todo-sourcetrail` | `Sourcetrail` cross-platform source explorer. | 2.6, 5 | `TODO-VERIFY`: Verify Coati Software / Sourcetrail repo & archive note. |
| `[27]` | `todo-mccabe` | McCabe cyclomatic complexity measure. | 2.7, 3.7 | `TODO-VERIFY`: Verify Thomas J. McCabe, IEEE TSE 1976 citation. |
| `[28]` | `todo-copilot` | GitHub `Copilot` coding assistant. | 2.8 | `TODO-VERIFY`: Verify Chen et al. Codex / Copilot official citation. |
| `[29]` | `todo-cursor` | `Cursor` AI-native code editor. | 2.8 | `TODO-VERIFY`: Verify official Cursor docs reference. |
| `[30]` | `todo-continue` | `Continue` open-source IDE assistant. | 2.8 | `TODO-VERIFY`: Verify Continue repo URL & Apache-2.0 metadata. |
| `[31]` | `todo-cody` | Sourcegraph `Cody` retrieval-augmented assistant. | 2.8 | `TODO-VERIFY`: Verify Sourcegraph Cody architecture docs. |
| `[32]` | `todo-locagent` | `LocAgent` graph-guided agent localization system. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[33]` | `todo-spider` | `SpIDER` code retrieval/ranking system. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[34]` | `todo-coret` | `CoRet` code retrieval framework. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[35]` | `todo-llmirq` | `LLmiRQ` code query/ranking framework. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[36]` | `todo-repograph` | `RepoGraph` repository graph construction/localization. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[37]` | `todo-codexgraph` | `CodexGraph` graph database + LLM interface. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[38]` | `todo-draco` | `DraCo` dataflow-guided repository completion. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[39]` | `todo-graphcoder` | `GraphCoder` graph-augmented code completion. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[40]` | `todo-repocoder` | `RepoCoder` iterative repository retrieval & generation. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify Zhang et al., EMNLP year, arXiv. |
| `[41]` | `todo-bluir` | `BLUiR`, `Ye et al.`, `Shao & Smith`, and `Bench4BL`. | 2.10 | `TODO-VERIFY`: Not in workspace sources — verify Saha et al. ASE, Ye et al. FSE, Lee et al. |
| `[42]` | `todo-csn-cosqa` | `CodeSearchNet` & `CoSQA` snippet retrieval benchmarks. | 2.11 | `TODO-VERIFY`: Verify Husain et al. & Huang et al. venues/DOIs. |
| `[43]` | `todo-c3-maslov` | C3 Superclass Linearization & Maslov–Sneppen Degree-Preserving Rewiring. | 3.6, 3.8 | `TODO-VERIFY`: Verify Barrett et al. OOPSLA 1996 & Maslov–Sneppen Science 2002. |
| `[44]` | `todo-tarjan-porter` | Tarjan SCC, Porter Stemmer, Bland–Altman LoA, and Weighted Cohen's Kappa. | 3.10, 3.15, 3.16, 4.1 | `TODO-VERIFY`: Verify Tarjan SICOMP 1972, Porter 1980, Bland & Altman Lancet 1986, Cohen 1968. |
| `[45]` | `todo-minilm-bge` | `all-MiniLM-L6-v2` & `BAAI/bge-small-en-v1.5` dense screen candidates. | 3.10 | `TODO-VERIFY`: Confirm Wang et al. MiniLM & Xiao et al. BGE citations. |
| `[46]` | `todo-codewiki` | `FSoft-AI4Code/CodeWiki` hierarchical module documentation reference (MIT). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, authors, release/paper citation (`THIRD_PARTY.md`). |
| `[47]` | `todo-local-ai-docs` | `handleryouth/local-ai-generate-docs` reverse-dependency fragility & file doc reference (ISC). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, commit/release date (`THIRD_PARTY.md`). |
| `[48]` | `todo-localrag-pro` | `ethicals7s/LocalRAG-Pro` local hybrid retrieval & debugging reference (MIT). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, commit/release date (`THIRD_PARTY.md`). |
| `[49]` | `todo-localllm` | `aswinfrancis91/LocalLLM` Ollama configuration & preset reference. | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, licence, commit date (`THIRD_PARTY.md`). |

---

## Appendix X: Master `PENDING` Register

**TABLE 65 (Appendix X).** All Open Pending Empirical, Bibliographic, and Governance Items (`9` Blocking + Optional Groups).

| Pending ID | Missing Deliverable / Result | Blocking Reason | Who Unblocks | Exact Command / Action Required |
|---|---|---|---|---|
| `PEND-01` | Human QA queries (`240–300` across `30` repos) | `bench/questions/*.yaml` currently has `0` questions (`questions: []`). | Human benchmark authors (non-LLM) | Author YAML queries per `docs/BENCHMARK_GUIDELINES.md`; verify via `repolens qa status`. |
| `PEND-02` | Human relevance labels & `kappa_w >= 0.60` | `bench/labels/final.jsonl` missing; `qa pool` / double rating not run. | Blind human annotators + adjudicator | Run `repolens qa pool`, grade `label_pack.html`, run `repolens qa adjudicate && verify-qrels && freeze`. |
| `PEND-03` | Signed `ANALYSIS_PLAN.md` + `FROZEN.lock` | `SIGNED: PENDING` in `docs/ANALYSIS_PLAN.md`; `bench/FROZEN.lock` absent. | Project lead prior to `--final` | Compute SHA-256 and execute `repolens exp sign-plan` after split freeze. |
| `PEND-04` | Confirmatory RQ-B results (`T-B2`..`T-B15`, `F-B1`..`F-B7`) | Depends on `PEND-01..03`; `ready_for_final == false`. | Lead investigator (single-shot run) | Install `[eval,dense,rank]` extras & run `repolens exp run --stage final` (`--final` logged). |
| `PEND-05` | Multi-language corpus call precision (`T3`, `T4`) | `gold_scores: null` in `eval_calls_final.json`. | Human edge annotators | Grade sampled edges via `eval/sample_viewer.py`; score via `score_human_gold_jsonl`. |
| `PEND-06` | `E8` (`O18`) 150-bundle evidence audit & `H3` metrics | Requires populated `B7` OOF top-3 predictions. | Human code auditors (`25%` overlap) | Run `repolens audit sample && pack`, score verdicts via `audit/score.py`. |
| `PEND-07` | SWE-bench Verified (`E9`) hunk recall (`425` instances / `11` repos) | Disk clones & gold hunk runs absent outside local disk. | Benchmark runner | Clone `11` non-`TEST` `<=350 KLOC` repos and run `swebench_e9.py`. |
| `PEND-08` | Product audits (`F1`, `F2`), content review (`316` draft items), & pilots (`F4`, `O21`) | Zero human explanation/rule audits or student crossover sessions run. | Human reviewers + IRB/pilot coordinator | Review `316` draft YAML/MD items, run `audit.py` packs (`F1`/`F2`), execute `pilot_study`/`usability_pilot`. |
| `PEND-09` | `49` Bibliographic citations (`[TODO-VERIFY]`) & software/data licence | `paper/refs.bib` lacks verified authors/venues/DOIs; licence `OWNERS TO DECIDE`. | Paper writers & project owners | Fill `paper/refs.bib`, resolve `NOT-RUN` optional external tools if desired, and set repo licence. |

---

## Appendix Y: Complete Code-vs.-Documentation Discrepancy Register

**TABLE 66 (Appendix Y-1).** Re-Verification Status of All `11` Core Discrepancies from `docs/paper_source/HANDOFF.md §3` at HEAD `9fb4c41`.

| # | Area (`HANDOFF.md §3`) | Status Now (at `9fb4c41`) | Verified Current Evidence (`file:line` & Impact) |
|---|---|---|---|
| 1 | `D2` dense pool column | **Still Exists** (documented in §3.12) | `src/repolens/retrieve/dense.py:231-233`, `rank/dataset.py:356-359`, `rank/cv.py:594-597` compute reciprocal rank `1/(rk+1)` rather than pool z-score described in `ANALYSIS_PLAN.md:46`. |
| 2 | `B0`–`B4a` system naming | **Still Exists** (reconciled in §3.10) | `src/repolens/retrieve/systems.py` uses `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, `B4a=aider_file_ppr` vs. older labels in `ANALYSIS_PLAN.md:49`. |
| 3 | `A5` candidate pool formula | **Still Exists** (reconciled in §3.11) | `src/repolens/retrieve/pool.py:42-128` fuses `B2 top-100 U B0 top-100 U B5 top-50` + `2-hop` expansion (`cap 300`), vs. `1-hop` phrasing in `ANALYSIS_PLAN.md:77`. |
| 4 | `B4` `k_seed` & `B3` weight decay | **Still Exists** (reconciled in §3.10) | `retrieve/systems.py:350` sets `k_seed=20` for `B4` (not 10); `B3` averages unweighted 1-hop weights (`lambda=0.25`) over `FunctionGraphAdj` (`systems.py:149-164`). |
| 5 | `G4/G5`, `G7`, `G9`, `C1`, `R7` formulas | **Still Exists** (frozen schema `1.0.2` authoritative) | `features/graph_features.py:98-100,118,204-207` & `extractor.py:214-218,291` preserve exact frozen implementation (`C1 in {0,1}`, `G4/G5` include `TESTS`/`IMPORTS`, `G7` adds `+1.0`, `R7` includes ambiguous tests). |
| 6 | Fallback unsupervised scorer (`exp/runner.py`) | **Still Exists** (unchanged since v2) | `exp/runner.py:103-109` (`_unsupervised_b2_b3_b4_per_query`) references removed `v1.0.1` column names and falls back to `B2` unless explicit TREC runs are supplied. |
| 7 | Stale `OVERRIDES` / schema `1.0.0` docs | **Still Exists** in legacy docs (`EXPERIMENTS.md`) | `EdgeKind` (`graph/enums.py:28-37`) omits `OVERRIDES`; active frozen schema is `1.0.2` (`81860d5e8db45b9e`). |
| 8 | `bench/test_access.log` size (`164 B`) | **Changed in v2 / Verified Unchanged (`164 B`)** | `bench/test_access.log` remains `164` bytes (SHA-256 `5E20F662...`) from the pre-label `qa pool --final` smoke check (`EVAL_PROTOCOL.md:88`), vs. stale `0 bytes` text in `README.md:63`. |
| 9 | `T7` `2262.0` vs `eval_efficiency` `2291.2 ms` & `T7b` PyCG label | **Still Exists** (disclosed in §5.5) | `T7_efficiency_baselines.csv` reports warm median `2262.0 ms`, `eval_efficiency_final.json` reports `2291.2 ms`, and `T7b` labels succeeded PyCG pair (`pytest-dev`, `httpx`) as `'2 Python dev'` (`httpx` is `heldout`). |
| 10 | Go-only `IMPLEMENTS`, C++ `capabilities()`, `TESTS_BY_NAME` | **Still Exists** (documented App. D & E) | `native_provider.py:1157-1257` runs structural `IMPLEMENTS` for Go only; `CppAdapter.capabilities()` (`c_cpp_adapter.py:493`) emits `'partial'`; `TESTS_BY_NAME` emits `Confidence.LOW` at `:1585` vs `MEDIUM` in `enums.py:132`. |
| 11 | ParseCache format, ID framing, degrade view, path sort & templates | **Still Exists** (reconciled in §3.5, §3.8, §3.14) | JSON `ParseCache`, length-prefixed UTF-8 IDs (`ids.py:16-23`), `VIEW degraded_edges` (`degrade.py:24`), `(len, -high, non_high, edge_ids)` (`paths.py:83-88`), `'Possible {kind}'` (`en.yaml:18-20`), `OBSERVED` barred (`builder.py:62-63`). |

**TABLE 67 (Appendix Y-2).** Newly Discovered Phase 6–7 & Current Environment Discrepancies (`Items 12–19b`, Direct Code/Output Inspection).

| # | Subsystem / Artifact | Documented / Intended Design | Verified Code / Output Reality (`file:line`) | Practical Impact |
|---|---|---|---|---|
| 12 | `DEP-002` layer rule (`learn/rules/engine.py`) | Detect upward architectural layer dependencies emitted by `architecture.py`. | `rules/engine.py:441-451` reads `obs.get('from_file')`/`'to_file'`/`'text'`, whereas `architecture.py:235-239` emits `'src_file'`/`'dst_file'`/`'observation'`. | `DEP-002` silently emits **`0` findings** across all repositories. |
| 13 | Secret scanning entropy (`learn/rules/engine.py`) | Early design prose mentions Shannon entropy $H = -\sum p_i \log_2 p_i$ secret scoring. | `rules/engine.py:528-542` evaluates `_SECRET_PATTERNS` regexes only; **zero Shannon entropy** computation exists in code. | High-entropy secrets outside regex patterns are not flagged. |
| 14 | `explain_back` callee extraction (`learn/explain_back.py`) | Extract expected caller + callee keywords from `build_function_lesson()`. | `explain_back.py:34` reads `relationships.get('callees', [])`, while `explain_function.py:406-411` emits `relationships['callees_by_status']`. | Expected-term checklist misses outgoing callee symbol names. |
| 15 | Quiz distractor formatting (`learn/quiz/engine.py`) | Distractor strings should match the formatting of `correct` emitted answers. | `quiz/engine.py:187,202-210` includes `'presentation'`/`'entry point'`, while `architecture.py`/`explain_file.py` emit `'presentation_api'`/`'entry_point'`. | Layer/role multiple-choice questions leak gold choice via `_` formatting. |
| 16 | Audit summary key fallback (`learn/audit.py`) | Render concise `why_interview` rationale in F1 audit HTML cards. | `audit.py:59` checks `imp.get('why_explain_in_interview') or imp.get('interview_why') or imp`, while `explain_function.py:418` emits `imp['why_interview']`. | HTML audit pack falls back to raw `str(imp)` dict stringification. |
| 17 | Badge schema split (`ask` vs `evidence`) & UI `'Observed'` | `O22` / `evidence/builder.py:62-63` bars `OBSERVED`, emitting `VERIFIED`/`INFERRED`/`HEURISTIC`/`LIMITATION`. | `ask/answer.py:30-43` uses `EXTRACTED_FACT`/`STATIC_INFERENCE`/`ML_PREDICTION`, and `docs/img/phase6_workspace_ask.png` renders `'Observed in source'` pill. | Inconsistent JSON enum strings & legacy UI copy across CLI vs UI. |
| 18 | `analyze_pilot.py`, `mypy --strict`, & `test_ui_scale.py` | `analyze_pilot.py` docstring claims Wilcoxon+effect size; Phase 7 aims at `<300 ms` Ask & strict typing. | `analyze_pilot.py:12-22` only computes mean diffs; `mypy --strict src` reports **`150` errors** in 6 `learn/` files (`166` total); `test_ui_scale` measured **`501.80 ms > 300.0 ms`**. | Disclosed honestly in §§0.8, 3.17k, 4.3, 6.4, and Section 9. |
| 19 | UI screenshot state (`docs/img/phase7_learn_overview.png`) | Learn overview renders active curriculum lesson card cleanly. | Committed screenshot `docs/img/phase7_learn_overview.png` visibly renders **`undefined. undefined`** inside an unpopulated card frame. | Reported transparently in Fig. 14 & §6.4 without hiding image evidence. |

---

# 9. Automated Self-Audit Report

This section records the deterministic automated audit executed by `docs/paper_source/calc/assemble_and_audit_master.py` and `verify_master_numbers.py` over the complete assembled document. All counts, symbol checks, forbidden-word scans, and frozen governance hashes reflect live file inspection at generation time.

**TABLE 68 (Section 9-1).** Automated Quality, Structural Completeness, and Verification Summary.

| Audit Dimension | Measured Result | Expected / Gate | Status |
|---|---|---|---|
| **Part Word Counts (Parts 0–7b)** | `56,895` words (before §9; target `50,000–80,000`) | Within `50,000–80,000` | **PASS** |
| **Numbers Verification (`verify_master_numbers.py`)** | `total=139`, `verified=129`, `failed=0`, `pending=10` | `0` failed | **PASS** |
| **Numbers by Kind (`Appendix V`)** | `MEASURED=58`, `DERIVED=52`, `EXPLORATORY=12`, `SYNTHETIC=7`, `PENDING=10` | Exact provenance tags | **PASS** |
| **Sequential Equations (`\tag{n}`)** | `55` equations (`1..55`, sequential=True) | Strictly sequential `1..55` | **PASS** |
| **Sequential Algorithms (`Algorithm n`)** | `8` algorithms (`[1, 2, 3, 4, 5, 6, 7, 8]`) | Strictly sequential `1..8` | **PASS** |
| **Sequential Tables (`TABLE n`)** | `69` tables (`1..69`) | Strictly sequential `1..69` | **PASS** |
| **Sequential Figures & Assets (`Fig. n`)** | `15` figures (`1..15`), `15` linked images (`0` missing) | All PNG assets present | **PASS** |
| **Bibliography & `[TODO-VERIFY]` Ledger** | `49` IEEE refs (`[1]..[49]`); `49` ref rows w/ `TODO-VERIFY` (`94` total occurrences); `121` `PENDING` mentions; `10` tracked `PENDING` IDs (`9` groups App. X) | Zero fabricated refs | **PASS** |
| **Forbidden-Word Scan (Prose & Headings)** | `0` violations across Parts 0–7b | `0` forbidden hits | **PASS** |
| **Notation Coverage Scan (`Eq. (1)..(55)` vs App. A)** | `15` distinct LaTeX math symbols checked; `0` missing (none) | `0` undefined symbols | **PASS** |
| **Read-Only Scientific Paths Check (`git diff`)** | `readonly_paths_modified=0` | `0` modified core/doc files | **PASS** |
| **Exploratory Items Disclosed** | `12` `EXPLORATORY` IDs in App. V (`D-7-01`/`D-7-02`); `dev`-only Figs `3, 4, 7` & Tables `29–33` | Labeled `EXPLORATORY/POST-HOC` | **PASS** |

**TABLE 69 (Section 9-2).** Start vs. End Governance Hashes & Word Count Breakdown by Part.

| Artifact / Part | Start State / Words | End State / Bytes | Verification Status |
|---|---|---|---|
| `FEATURE_VERSION` / `schema_hash` | `1.0.2` / `81860d5e8db45b9e` | `1.0.2` / `81860d5e8db45b9e` | **UNCHANGED** |
| `PoolConfig().config_hash()` | `3e3679f70bbe043d` | `3e3679f70bbe043d` | **UNCHANGED** |
| `bench/test_access.log` | `164 B` (`5E20F662...`) | `164 B` (`5E20F6622502...`) | **UNCHANGED** |
| `bench/splits.json` | `3,419 B` (`98A7700B...`) | `3,419 B` (`98A7700B7132...`) | **UNCHANGED** |
| `bench/FROZEN.lock` | `NOT PRESENT` | `NOT PRESENT` | **UNCHANGED (`PENDING`)** |
| `docs/ANALYSIS_PLAN.md` | `16,827 B` (`A15414E4...`, `SIGNED: PENDING`) | `16,827 B` (`A15414E46486...`) | **UNCHANGED** |
| `part_00_front_and_snapshot.md` (Part 0 — Front Matter & Project State Snapshot) | `4,131` words | `33,973` bytes | **INCLUDED** |
| `part_01_framing.md` (Part 1 — Framing, Abstract, Contributions & RQs) | `1,727` words | `14,475` bytes | **INCLUDED** |
| `part_02_background_related_work.md` (Part 2 — Background & Related Work) | `3,793` words | `31,312` bytes | **INCLUDED** |
| `part_03a_core_pipeline_resolve.md` (Part 3a — Core Pipeline, Graph IR, Resolution & Metrics) | `4,188` words | `38,684` bytes | **INCLUDED** |
| `part_03b_retrieve_rank_evidence_bench.md` (Part 3b — Retrieval, 41 Features, LTR, Evidence & Splits) | `5,502` words | `47,285` bytes | **INCLUDED** |
| `part_03c_product_layer.md` (Part 3c — Product & Learning Layer (§3.17)) | `4,357` words | `38,780` bytes | **INCLUDED** |
| `part_04_evaluation_methodology.md` (Part 4 — Evaluation Methodology & Threats) | `3,444` words | `28,914` bytes | **INCLUDED** |
| `part_05_comparative_study.md` (Part 5 — Comparative Study (§5)) | `9,343` words | `66,610` bytes | **INCLUDED** |
| `part_06_rqb_application_discussion.md` (Part 6 — RQ-B Status, Evidence, App Vision & Discussion) | `3,997` words | `32,303` bytes | **INCLUDED** |
| `part_07a_appendices_a_to_o.md` (Part 7a — Technical Appendices A–O) | `5,493` words | `43,488` bytes | **INCLUDED** |
| `part_07b_appendices_p_to_z.md` (Part 7b — Technical Appendices P–Y) | `10,920` words | `84,290` bytes | **INCLUDED** |

*Note on Real-Label RQ-B Results:* Zero human-authored benchmark questions (`0/30` repos), zero human relevance labels (`bench/labels/final.jsonl` absent), and zero real-label RQ-B retrieval or H3 evidence audit results existed at assembly time.


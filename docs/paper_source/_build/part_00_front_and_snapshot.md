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

# RepoLens — Complete Project Study, Technical Architecture & Presentation Guide

> **Authoritative Scope:** Every file path, class name, function name, database column, formula, HTTP endpoint, CLI flag, limitation, and live benchmark number in this guide is verified directly against the RepoLens source code (`src/repolens/`, `tests/`, `pyproject.toml`, `docs/paper_source/`) and empirical runs executed on the project workspace. Where a small hypothetical repository (`sample-project/`) is used to walk through processing steps, it is explicitly marked as an illustrative example.

---

## Table of Contents

1. [Project Overview, Analogy & Product Positioning](#1-project-overview-analogy--product-positioning)
2. [Problem Statement, Motivation, Objectives & Scope](#2-problem-statement-motivation-objectives--scope)
3. [Complete Repository & Codebase Structure Map](#3-complete-repository--codebase-structure-map)
4. [Complete Technology Stack (Mandatory vs. Optional)](#4-complete-technology-stack-mandatory-vs-optional)
5. [Complete System Architecture & Data Flow Diagrams](#5-complete-system-architecture--data-flow-diagrams)
6. [End-to-End Working Lifecycle & Illustrative Running Example](#6-end-to-end-working-lifecycle--illustrative-running-example)
7. [Complete Feature-by-Feature Deep Dive](#7-complete-feature-by-feature-deep-dive)
8. [Processing-Stage-to-Technology Pipeline Mapping](#8-processing-stage-to-technology-pipeline-mapping)
9. [Database Architecture & Exact Data Model](#9-database-architecture--exact-data-model)
10. [Algorithms, Data Structures & Computer Science Concepts](#10-algorithms-data-structures--computer-science-concepts)
11. [Detailed Mathematics & Scoring Equations](#11-detailed-mathematics--scoring-equations)
12. [REST API & Frontend–Backend Communication](#12-rest-api--frontendbackend-communication)
13. [Deterministic Design, Offline-First Operation & Optional Local AI](#13-deterministic-design-offline-first-operation--optional-local-ai)
14. [Performance, Efficiency and Scalability of RepoLens](#14-performance-efficiency-and-scalability-of-repolens)
15. [Security, Reliability & Software Quality Infrastructure](#15-security-reliability--software-quality-infrastructure)
16. [Installation, Execution & Step-by-Step Live Demonstration Guide](#16-installation-execution--step-by-step-live-demonstration-guide)
17. [Complete College Project Presentation Script](#17-complete-college-project-presentation-script)
18. [Multi-Level Project Explanations (30s / 2m / 5m / Non-Technical)](#18-multi-level-project-explanations-30s--2m--5m--non-technical)
19. [Tool Comparison, Code-Verified Limitations & Future Scope](#19-tool-comparison-code-verified-limitations--future-scope)
20. [Teacher's Viva & Cross-Question Bank (25 Categories)](#20-teachers-viva--cross-question-bank-25-categories)

---

## 1. Project Overview, Analogy & Product Positioning

### 1.1 What Is RepoLens?

**RepoLens** (`repolens` v`0.1.0`) is a **deterministic, offline-first codebase intelligence and repository understanding platform**. Rather than requiring cloud servers or mandatory Large Language Models (LLMs), RepoLens uses local Tree-sitter concrete syntax parsing, cross-file static symbol/call resolution, graph centrality, fielded lexical/graph retrieval, and SQLite persistence to transform an unfamiliar source-code repository into a structured, queryable, and visual engineering workspace.

Users can run RepoLens either through its CLI (`repolens`) or through a unified FastAPI + vanilla DOM web platform consisting of:
- **`/`** — Public product website introducing the workflow (`website.html`).
- **`/app`** (`/studio` redirects with HTTP `307`) — Interactive **RepoLens Studio**, a multi-workspace engineering tool with Repository Explorer, Source Inspector, Architecture Explorer, Dependency Graph, Contextual Q&A, Intelligent Code Search, Documentation Explorer & Generator, Change Impact Analysis, Health & Security Rules, Learning/Quiz/Interview/System Design workspaces, and optional Local AI Configuration (`index.html`).
- **`/docs`** — Technical Documentation Hub (`docs.html`).

### 1.2 Category of Software

RepoLens sits at the intersection of:
- **Program Comprehension & Codebase Intelligence** (parsing, architectural layer inference, request-flow tracing, multi-level comprehension cards, guided reading paths).
- **Static Dependency & Impact Analysis** (typed call/import/inheritance/test graphs, $k$-hop downstream blast radius, high-risk file scoring, git-diff impact).
- **Code Retrieval & Structured Documentation** (BM25F + exact + 1-hop graph Reciprocal Rank Fusion, repository wikis, offline HTML documentation bundles, change-tracking staleness scans).

### 1.3 Real-World Analogy

Imagine being hired as a new operations manager at a 200-person logistics company on Day 1:
- **Opening individual code files** is like walking into random employee cubicles and reading sticky notes on their desks—you learn isolated tasks, not how the company works.
- **Using `grep` or Ctrl+F** is like shouting one word across the building and noting everyone who raises a hand—you see who *mentions* a word, not who reports to whom or who signs off shipments.
- **Asking an ungrounded chatbot** is like asking a bystander who only skimmed three random memos—their answer sounds confident, but if a memo was missing from their pocket, they might miss a critical dependency.
- **RepoLens** is like receiving an automatically audited **organizational chart, mailroom routing map, department SOP handbook, and impact directory**: before changing how Warehouse Dispatch signs invoices, you see every department (`caller`), client route (`API layer`), backup check (`covering tests`), and outdated binder (`stale docs`) affected by that rule.

### 1.4 Clear Positioning vs. Other Developer Tools

| Tool Category | Primary Purpose | What It Does Well | What RepoLens Does Differently |
|---|---|---|---|
| **Normal Code Editor / IDE** (VS Code, PyCharm) | Writing & editing code in active workspace buffers | Language-server jump-to-def on open build environments, syntax highlighting, debugging | Works cross-language (`7` grammars) offline in one unified SQLite graph without configuring compilers or build toolchains; adds blast-radius ranking, layer diagrams, repo wikis, learning drills |
| **Plain Text Search** (`grep`, `ripgrep`) | Fast regex/literal substring matching across disk bytes | Sub-50 ms raw text match scanning | Understands AST boundaries (`symbol` vs string/comment), scores identifiers/docstrings/paths differently via BM25F, expands graph neighbors, resolves callers & tests |
| **AI Chatbots / Coding Copilots** | Synthesizing code, autocomplete, open-ended chat | Natural-language prose generation and boilerplate synthesis | Deterministic & verifiable by default (`Zero AI`), cites `file:line` AST edges (`EXTRACTED_FACT` vs `STATIC_INFERENCE`), runs air-gapped without leaking IP to cloud APIs; local Ollama is strictly opt-in |
| **Conventional Linters / SAST** (`ruff`, `eslint`, `bandit`) | Enforcing per-file syntax/style/bug rules during CI | High-precision lint/type rules within one language | Combines 69 cross-language health checks with system-level architecture layers, $k$-hop blast radius, onboarding lessons, and repository documentation |

### 1.5 Actual Project Scope (Without Exaggeration)

RepoLens supports **7 parsed languages** (`Python`, `JavaScript`, `TypeScript`, `Java`, `Go`, `C`, `C++`) for deep AST/symbol/edge analysis while tracking all other source/doc/config files (`Markdown`, `YAML`, `JSON`, etc.) at file level (`Tier 0`). It runs **purely locally** via static inspection—it **never compiles or executes** target repository code, and all semantic dense embeddings (`intfloat/e5-small-v2`), supervised LightGBM/LR rankers (`B7`), and localhost Ollama LLM synthesis (`Mode 3`) are strictly optional enhancements.

---

## 2. Problem Statement, Motivation, Objectives & Scope

### 2.1 Problem Background

Software engineers spend significantly more time **reading and understanding existing code** than writing greenfield code. When a developer, student, or reviewer opens an unfamiliar repository:
1. **Structural blindness:** Hundreds of directories give no immediate signal about entry points, architectural layers, or which files are central hubs versus peripheral helpers.
2. **Hidden cross-file dependencies:** Imports, function calls, inheritance, and interface implementations span files. Changing a helper signature without knowing transitive downstream dependants risks breaking distant API routes or CLI handlers.
3. **Documentation drift:** READMEs and architecture diagrams rot as functions are renamed or signatures change on disk, misleading newcomers.
4. **Tool fragmentation:** Navigating dependencies, auditing test coverage, reading code metrics, checking static security rules, and onboarding typically require five disconnected tools—many of which break offline or send proprietary code to external LLM endpoints.

### 2.2 Formal Problem Statement

> **Problem Statement:** Modern software repositories lack a unified, offline-first, deterministic system that statically converts raw multi-language source trees into a persistent structural knowledge graph supporting architecture discovery, explainable code retrieval, $k$-hop change-impact prediction, source-linked documentation, and guided developer onboarding without mandatory reliance on probabilistic cloud LLMs.

### 2.3 Motivation

- **Trust & Verifiability:** Engineers making production refactoring decisions need reproducible, inspectable facts grounded in exact `file:line` spans rather than ungrounded probabilistic text.
- **Privacy & Air-Gapped Portability:** Students, researchers, and enterprise engineers working on private or offline repositories require complete codebase intelligence inside a single loopback process.
- **Academic & Architectural Clarity:** Bridging compiler parsing (Tree-sitter), graph theory (PageRank, Kahn's sort, Tarjan SCC, BFS reachability), information retrieval (BM25F, Reciprocal Rank Fusion, Learning-to-Rank), and human-centered UI in one inspectable architecture provides strong engineering and educational value.

### 2.4 Main & Specific Objectives

- **Main Objective:** Design and build a local-first repository intelligence platform (`RepoLens`) that deterministically indexes multi-language repositories into SQLite and serves interactive exploration, retrieval, documentation, impact analysis, and learning workflows through CLI and Web Studio interfaces.
- **Specific Objectives:**
  1. Parse 7 major programming languages deterministically using concrete syntax trees (`Tree-sitter`) with byte-offset provenance and fallback resilience (`C`/`C++` macro neutralisation).
  2. Resolve cross-file imports, calls, inheritance, structural implementations, references, and test links using scope-aware static binding rules (`native`) alongside a minimal baseline (`naive_name`) for comparison.
  3. Persist immutable repository snapshots, typed graphs, resolution provenance, and AST metrics into a versioned SQLite store (`repolens.db` Schema v3) paired with an incremental parse cache (`cache.db`) and mutable user-progress store (`learn.db` Schema v2).
  4. Support multi-signal code search (`B0` Exact, `B1` BM25, `B2` BM25F, `B3` 1-Hop Graph, `B4`/`B4A` Personalized PageRank, `HYBRID_RRF`, optional `B5` dense embeddings, and `B7` LightGBM/Logistic Regression ranker) with match explainability and self-evaluation.
  5. Generate source-linked repository documentation, offline HTML viewers, Backstage TechDocs bundles, and change-impact / outdated-doc reports.
  6. Enforce strict security hygiene (loopback binding, CSP `default-src 'self'`, zero `innerHTML`, per-session CSRF, path-traversal/zip-slip defense, `--offline` air-gap lock) and expose optional localhost Ollama synthesis strictly under Mode 3.

### 2.5 Expected Outcomes & Boundaries

- **Expected Outcomes:** A single-command installable Python package (`repolens`) capable of indexing small to large repositories in seconds, running reproducible CLI evaluations, and serving a fast local web application (`127.0.0.1:8765`).
- **Project Scope Boundaries:** Purely static source analysis (`Tier 1` for 7 languages; `Tier 0` metadata for remaining languages). Does not execute target code, infer runtime-only reflection/dynamic plugin loading reliably, or require internet access for core features.

---

## 3. Complete Repository & Codebase Structure Map

The workspace (`c:\Users\REVANTH VISHNU REDDY\Desktop\Repolens`) is organized cleanly by architectural responsibility:

### 3.1 Top-Level Layout

| Path | Purpose | Key Files / Contents |
|---|---|---|
| `src/repolens/` | Core Python package (`0.1.0`) | Pipeline, CLI, 21 modular subpackages, bundled `demo_repo/` |
| `tests/` | Automated verification suite | `unit/` (30 test modules), `integration/` (10 modules), `fixtures/`, `golden/` |
| `corpus/` | 42 pinned OSS evaluation repos & splits | `manifest.yaml`, `manifest.lock.json`, `repos/` (dev + eval + heldout repos) |
| `bench/` | Frozen queries, weak labels, DBs & logs | `benchmark_repos.json`, `splits.json`, `questions/`, `dbs/`, `test_access.log` |
| `docs/` | Engineering documentation & evidence | `PRODUCT_TERMINOLOGY.md`, `DESIGN_SYSTEM.md`, `SECURITY.md`, `UI_API.md`, `paper_source/` |
| `paper/` | Academic paper sources & build scripts | TeX sections, figure generators (`scripts/capture_ui_artifacts.py`) |
| `pyproject.toml` | PEP 621 manifest, deps, ruff & mypy config | Build backend `hatchling`, entrypoint `repolens = "repolens.cli:app"` |
| `Makefile` | Developer task orchestration | `lint`, `typecheck`, `test`, `all-checks` |

### 3.2 `src/repolens/` Module-by-Module Inventory

1. **Core Orchestration & CLI:**
   - `config.py`: `IndexConfig`, `DEFAULT_MAX_FILE_SIZE_BYTES` (`1 MiB`), `BUILTIN_IGNORE_DIRS` (`27` dirs), `BUILTIN_IGNORE_FILENAMES` (`16` lock/OS files), `BUILTIN_IGNORE_SUFFIXES` (`62` binary/generated suffixes).
   - `pipeline.py`: `index_codebase()` executing `ingest -> parse -> graph_build -> resolve -> metrics -> store_write`, `ParseCache` integration, `AUTO_PARALLEL_MIN_FILES = 300` multiprocessing threshold, WAL checkpointing.
   - `cli.py`: Root Typer CLI defining `index`, `resolve`, `providers list`, `metrics`, `degrade`, `stats`, `export`, `symbols`, `version`, `doctor`, `bench`, `eval guard`, `graph shuffle`, `impact`, `wiki`, and mounting sub-apps (`retrieve`, `features`, `qa`, `rank`, `exp`, `evidence`, `audit`, `paper`, `release`, `learn`, `ui`).

2. **Ingestion (`src/repolens/ingest/`):**
   - `discovery.py`: `discover_codebase()` directory/git/single-file scanner, inode symlink-loop prevention, `.git` offline commit SHA reader (`read_git_commit_offline`).
   - `ignore.py`: `IgnoreMatcher` merging built-in ignores with hierarchical `.gitignore` files via `pathspec`; `is_test_path()` test classifier.
   - `language.py`: `detect_language()` via filename, extension, `.h` C++ header heuristic (first 32 KiB), and shebangs.
   - `decoding.py`: `is_binary_bytes()` (8 KiB NUL/control scan) and deterministic `decode_bytes()` (`utf-8 -> cp1252 -> latin-1 -> replace`).
   - `source_reader.py`: `SourceReader` for byte-range source slicing with SHA-256 verification.
   - `snapshot.py`: `build_snapshot_record()` creating reproducible snapshot metadata.

3. **Concrete Syntax Adapters (`src/repolens/adapters/`):**
   - `base.py`: `LanguageAdapter`, `CapabilityManifest`, `SourceFile`, `SymbolFact`, `ImportFact`, `CallFact`, `InheritanceFact`, `ExtractedFacts`.
   - `ts_utils.py`: `get_ts_language()` (`@lru_cache`), `make_parser()`, `load_query()`, `run_query()`.
   - `registry.py`: `AdapterRegistry` mapping the 7 `Tier 1` languages.
   - Language extractors & `.scm` query files (`adapters/queries/*.scm`): `python_adapter.py`, `js_ts_adapter.py`, `java_adapter.py`, `go_adapter.py`, `c_cpp_adapter.py` (includes macro neutralisation and `bisect_right` C++ access specifiers).

4. **Graph IR & Static Resolution (`src/repolens/graph/` & `src/repolens/resolve/`):**
   - `graph/enums.py`: `Tier`, `NodeKind`, `EdgeKind`, `EdgeStatus`, `ParseStatus`, `Visibility`, `Confidence`, `ResolutionMethod`, `METHOD_CONFIDENCE_MAP`.
   - `graph/ids.py`: Deterministic truncated SHA-256 IDs (`make_file_id`, `make_node_id`, `make_edge_id`) and canonical `compute_graph_hash()`.
   - `graph/ir.py`, `graph/imports.py`, `graph/builder.py`: `GraphIR` in-memory container, `RepoImportIndex`, and `build_graph()`.
   - `resolve/symbol_table.py`: Global/module lookup indices, Python C3 MRO (`_c3_mro`), Class Hierarchy Analysis (`get_subtypes`), and member lookup.
   - `resolve/bindings.py`: Language-specific intra-file variable, field, import, and call/reference binding extractors.
   - `resolve/project_config.py` & `stdlib_data.py`: `tsconfig.json`, `package.json`, `compile_commands.json` parsers + offline stdlib tables across all 7 languages.
   - `resolve/native_provider.py`, `naive_provider.py`, `registry.py`: `NativeResolutionProvider` (multi-pass resolution + test/reference/Go structural `IMPLEMENTS` emission) vs. baseline `NaiveNameProvider`, orchestrated by `ProviderRegistry`.

5. **Metrics & Persistence (`src/repolens/metrics/` & `src/repolens/store/`):**
   - `metrics/complexity.py`, `loc.py`, `memory.py`, `timer.py`, `report.py`, `decision_points.yaml`: Cyclomatic complexity (McCabe +1), nesting depth, parameter/return/call counts, LOC breakdown, Win32/POSIX RSS sampling, JSON `run_report.json`.
   - `store/schema.py` & `migrations.py`: `repolens.db` Schema v3 DDL (`12` tables, `14` indexes, WAL pragmas) and migrations (`v1 -> v2 -> v3`).
   - `store/sqlite_store.py`: Full snapshot/graph/resolution/metrics persistence, JSON/GraphML export, provider view merging.
   - `store/parse_cache.py`, `queries.py`, `degrade.py`, `views.py`: Incremental `cache.db`, fast queries, edge-degradation views, degree-preserving edge shuffling.

6. **Search, Features, Ranking & Q&A (`src/repolens/retrieve/`, `features/`, `rank/`, `ask/`, `evidence/`):**
   - `retrieve/universe.py`, `tokenizer.py`, `bm25.py`, `systems.py`, `dense.py`, `pool.py`, `trec.py`, `tune.py`: Code-aware identifier splitting & Porter stemming (`stoplists.json`), `RetrievalIndex` (`B0`/`B1`/`B2`), `FunctionGraphAdj` (`B3` 1-hop boost, `B4`/`B4A` Personalized PageRank), optional `DenseIndex` (`e5-small-v2`), candidate pool builder.
   - `features/schema.py`, `lexical.py`, `graph_features.py`, `extractor.py`: Frozen `FEATURE_VERSION = "1.0.2"` defining 41 features (`L1–L8`, `C1–C12`, `G1–G14`, `R1–R7`) for candidate ranking.
   - `rank/families.py`, `dataset.py`, `learners.py`, `cv.py`: Optional `scikit-learn` / `lightgbm` training (`lr`, `lgbm_gbdt`, `lgbm_ranker`) and repo-disjoint nested CV for `B7`.
   - `ask/router.py` (`rules.yaml`), `answer.py`: Deterministic regex/intent router (`OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `EXPLAIN`, `DEFINE`, `CONCEPT`) + evidence-backed Q&A synthesizer (`EXTRACTED_FACT`, `STATIC_INFERENCE`, `ML_PREDICTION`).
   - `ask/hybrid_rag.py`: `hybrid_search` (RRF fusion + metadata filtering + per-hit `match_explain`), `resolve_followup_question`, `evaluate_retrieval_systems` (`Hit@K`, `MRR`).
   - `ask/ollama_client.py`: Zero-dependency stdlib (`urllib.request`) localhost Ollama discovery, config presets (`PROMPT_PRESETS`), single-shot and streaming NDJSON synthesis.
   - `evidence/paths.py`, `builder.py`, `render.py`: Up-to-3-hop verified evidence path finder and JSON Schema (`schema.json`) validated evidence bundles.

7. **Comprehension, Documentation, Impact & Learning (`src/repolens/comprehend/` & `src/repolens/learn/`):**
   - `comprehend/cards.py`: 5-level comprehension cards (`project`, `module`, `file`, `function`, `line`).
   - `comprehend/wiki.py`: Hierarchical coalesced module discovery, Kahn's topological sort + deterministic cycle breaking, Repository Documentation markdown builder, zero-CDN offline HTML viewer, Backstage TechDocs export, bounded catalog/page caches.
   - `comprehend/docs_studio.py`: Documentation Generator supporting 5 templates (`readme`, `overview`, `module`, `file_block` Structured Code Documentation, `diff_commit`).
   - `learn/impact.py`: `compute_fragile_files` (High-Risk Files), `analyze_target_blast_radius` ($k$-hop BFS), `analyze_git_impact` (`git diff` hunk-to-symbol mapping), `check_workspace_staleness`.
   - `learn/diff_stale.py`: Live-disk interface/body signature diffing and outdated documentation page scanner.
   - `learn/architecture.py`, `artifacts.py`, `mermaid.py`: Tech stack fingerprinting, 7-layer inference + violation checks, entry-point request flow tracing, Tarjan SCC cycle diagrams, ER diagram inference, artifact classification, Mermaid string sanitizer.
   - `learn/store.py`, `explain_*.py`, `quiz/engine.py`, `interview/engine.py`, `design/engine.py`, `rules/engine.py`: `learn.db` Schema v2 (`11` tables), Leitner spaced repetition quiz (`12` generators), `160` interview questions, explain-back coverage checker, `69` static health/security rules across 4 YAML packs (`dependency_errors`, `maintainability_lang`, `security_reliability`, `structure_duplication`), `70` system-design concept notes (`data/concepts/*.md`).

8. **Web Server, Security & Frontend UI (`src/repolens/ui/`):**
   - `ui/security.py`: Path containment (`safe_canonical_file`), zip-slip/zip-bomb extraction (`extract_zip_safely`), `SecretRedactor`, `GitHubTokenStore`, Host/Origin checks, `SlidingWindowRateLimiter`, multipart parser.
   - `ui/intake.py`, `storage.py`, `jobs.py`: Folder/ZIP batch upload manager, local folder scanner/OS picker, GitHub shallow-clone/zipball client, `ProjectStore` (`projects.json`), `IndexJobManager` (8-stage daemon worker queue).
   - `ui/server.py` & `ui/cli.py`: FastAPI app with `_SecurityASGIMiddleware` (CSP, CSRF, Host/Origin, remote token, rate limit) and 84 HTTP routes.
   - `ui/static/`: `tokens.css`, `theme.js`, `website.html`, `website.css`, `website.js`, `docs.html`, `index.html`, `style.css`, `app.js`, `studio.js`, `learn.js`, `graph.js`.

9. **Evaluation, Audit & Paper Infrastructure (`src/repolens/eval/`, `qa/`, `audit/`, `exp/`, `paper/`, `release/`):**
   - Tool wrappers (`ctags`, `ripgrep`, `lizard`, `radon`, `pycg`, `tree-sitter tags`, `aider_style`), held-out leakage guard (`eval guard`), statistical bootstrap & Wilcoxon checks, blind E8 audit packs, and reproducible paper figure/table checks.

---

## 4. Complete Technology Stack (Mandatory vs. Optional)

| Layer | Technology | Purpose | Why It Is Used | Where It Is Used |
|---|---|---|---|---|
| **Frontend Languages & Styling** | HTML5, CSS3 Custom Properties (`tokens.css`, `style.css`, `website.css`), Vanilla ES6+ JavaScript | Multi-page product website, Technical Docs Hub, and Studio SPA | Zero build toolchain, instant load offline, zero CDN supply-chain risk, tight strict-CSP compliance (`script-src 'self'`) | `src/repolens/ui/static/` (`website.html`, `index.html`, `docs.html`, `app.js`, `studio.js`, `learn.js`, `graph.js`, `website.js`) |
| **Frontend Graphics & Safety** | Native Inline SVG DOM (`document.createElementNS`), `DOMParser` (`image/svg+xml`), History API, `localStorage` | Dependency neighbourhood graph, interactive Hero Constellation, zoom/pan lightbox, deep links, theme sync | Avoids external chart libraries/CDNs (`Zero innerHTML`), gives deterministic vector clarity in both light and dark modes | `graph.js`, `website.js`, `theme.js`, `app.js`, `learn.js`, `studio.js` |
| **Backend Language** | Python `>= 3.11` (verified on `3.13.3`) | Core indexing, AST/graph engine, CLI, retrieval, and web backend | Unified ecosystem with Tree-sitter C bindings, rapid prototyping, `sqlite3` in stdlib, strict typing (`mypy --strict`) | Entire `src/repolens/` package |
| **Backend Web Framework** *(UI extra)* | FastAPI (`>=0.115`), Uvicorn (`>=0.32`), HTTPX (`>=0.27`) | Local HTTP/JSON server (`127.0.0.1:8765`), static asset serving, ASGI security middleware, NDJSON streaming | Clean async request routing, automatic Pydantic/type parameter parsing, ASGI middleware wrapping without Nginx | `src/repolens/ui/server.py`, `ui/cli.py`, `pyproject.toml` `[ui]` |
| **CLI Framework** | Typer (`>=0.15.0`) | Unified `repolens` CLI commands & nested sub-apps | Clean flag/argument typing, composable sub-commands (`index`, `ui`, `impact`, `wiki`, `eval`, etc.) | `src/repolens/cli.py`, `*/cli.py` |
| **Code Parsing & AST** | `tree-sitter` (`0.25.2`) + 7 grammar wheels (`python`, `javascript`, `typescript`, `tsx`, `java`, `go`, `c`, `cpp`) + Python stdlib `ast` | Fault-tolerant Concrete Syntax Tree (CST) parsing across 7 languages offline | Prebuilt wheels require no compilers on host; preserves exact byte offsets even on syntax-error (`partial`) files | `src/repolens/adapters/`, `metrics/complexity.py`, `resolve/bindings.py`, `learn/explain_line.py` |
| **File Traversal & Ignoring** | `os.scandir`, `pathspec` (`>=0.12.1`) | Recursive file discovery honoring nested `.gitignore` semantics | Accurate gitignore wildcards/negations without shelling out to `git ls-files` | `src/repolens/ingest/ignore.py`, `discovery.py` |
| **Search & Retrieval** | Pure-Python Inverted Index (`BM25`/`BM25F`), Personalized PageRank (`_run_power_ppr`), RRF (`hybrid_rag.py`) | Zero-dependency deterministic code search, scoring, and rank fusion | Sub-100 ms lexical + structural retrieval with inspectable token/field explanations and zero external search server | `src/repolens/retrieve/`, `ask/hybrid_rag.py` |
| **Semantic Vector Retrieval** *(Optional `dense` extra)* | `sentence-transformers` (`>=3.0`), `torch` (`>=2.3`), `numpy` (`>=1.26`) using local `intfloat/e5-small-v2` | Optional offline dense cosine embeddings (`B5`) cached as memory-mapped `.emb.npy` | Adds semantic synonym matching purely offline (`local_files_only=True`) when installed without breaking core | `src/repolens/retrieve/dense.py` |
| **Supervised Ranking** *(Optional `rank` extra)* | `lightgbm` (`>=4.5`), `scikit-learn` (`>=1.5`), `numpy` | Optional 41-feature candidate reranking (`B7`: `lr`, `lgbm_gbdt`, `lgbm_ranker`) | Allows repo-disjoint cross-validated ranker training without bloating base install | `src/repolens/rank/`, `src/repolens/features/` |
| **Database & Caching** | SQLite 3 (`3.49.1` WAL mode via stdlib `sqlite3`) + gzipped pickles (`.idx.pkl.gz`) | Immutable graph snapshots (`repolens.db` v3), incremental parse cache (`cache.db`), user study/chat store (`learn.db` v2) | Single-file, serverless, ACID, zero-config portability (`db` exports work offline everywhere) | `src/repolens/store/`, `learn/store.py`, `retrieve/bm25.py` |
| **Optional Local AI Runtime** | Localhost Ollama HTTP REST API (`/api/tags`, `/api/generate`) via stdlib `urllib.request` | Strictly opt-in Mode 3 answer synthesis and doc polishing | Zero extra Python HTTP client deps; strictly local (`127.0.0.1:11434`) & disabled under `--offline` | `src/repolens/ask/ollama_client.py`, `ui/server.py`, `studio.js` |
| **Config, Validation & Serialization** | `PyYAML` (`>=6.0.2`), `jsonschema` (`>=4.23.0`), `hashlib` (SHA-256) | Loading router/rules/data YAML packs, verifying evidence JSON schemas, deterministic IDs/hashes | Ensures strict structural contracts and zero silent corruption across runs | `ask/router.py`, `evidence/builder.py`, `graph/ids.py`, `learn/content.py` |
| **Testing, Lint & Quality** *(Optional `dev` extra + CLI)* | `pytest` (`9.2.0`), `ruff` (`0.9+`), `mypy` (`--strict`), Playwright (optional browser E2E), `repolens doctor`, `repolens eval guard` | Unit, integration, CSP/security, type safety, lint, grammar health & held-out split verification | Prevents regressions, security regressions (`innerHTML`/CSRF/zip-slip), and benchmark leakage | `tests/`, `pyproject.toml`, `Makefile` |

### Technology Deep-Dive Justifications (7-Point Analysis for Core Choices)

1. **Tree-sitter (`0.24–0.26`) vs. Regex or Compilers/LSPs:**
   - *What/Problem:* Incremental C parser library generating Concrete Syntax Trees across languages.
   - *Why chosen over alternatives:* Regex breaks on nested scopes and string literals; running language compilers/LSPs (`mypy`, `tsc`, `clangd`, `jdtls`) fails when target projects lack installed dependencies or build artifacts. Tree-sitter parses raw files offline in milliseconds and still produces usable partial trees (`ParseStatus.PARTIAL`) when syntax errors or unexpanded macros exist.
   - *If removed:* Symbol spans, nesting metrics, parameter/return inference, and multi-language extraction collapse.
2. **SQLite 3 (WAL Mode) vs. Neo4j / Postgres / JSON Files:**
   - *What/Problem:* Embedded transactional RDBMS persisting snapshots, nodes, edges, metrics, and caches.
   - *Why chosen:* RepoLens targets single-machine offline usage (`repolens index` -> portable `.repolens/repolens.db`). Neo4j or PostgreSQL would require installing/managing external database daemons, breaking zero-setup portability; raw JSON files cannot index `100K+` edges or serve filtered queries cleanly in milliseconds. Graph traversals (`BFS`, `PageRank`, `SCC`) load from SQLite once into compact Python adjacency lists (`_ProjectCacheEntry`) for microsecond/millisecond memory access.
   - *If removed:* Every run would re-parse repositories from scratch; saved Q&A chats, quiz Leitner state, and view transformations (`degraded`/`shuffled` views) would lose ACID persistence.
3. **FastAPI + Vanilla ES6 DOM (Zero React/Vite/CDN) vs. SPA Bundlers:**
   - *What/Problem:* Local web server + browser UI.
   - *Why chosen:* Shipping React/Vite + CDN fonts violates RepoLens's zero-CDN air-gap promise (`Content-Security-Policy: default-src 'self'`), increases build complexity inside Python wheels, and enlarges attack surface. Vanilla modular JS + strict `createElement`/`textContent` completely eliminates DOM XSS (`0` `innerHTML` uses across static JS) while keeping latency under 20 ms locally.
   - *If removed:* Users would be limited to CLI JSON output without interactive neighbourhood exploration or source inspection.
4. **Pure-Python BM25F + PageRank + RRF vs. Mandatory Vector DB (Chroma/FAISS):**
   - *What/Problem:* Multi-signal codebase search.
   - *Why chosen:* Embedding every symbol requires PyTorch/ONNX (~hundreds of MB–GBs of dependencies and GPU/CPU compute). Exact identifier splitting (`tokenize_code_text`), fielded `BM25F` (weighting identifier `3.0` > docstring `2.0` > path `1.5` > body `1.0`), 1-hop graph boost (`B3`), and Reciprocal Rank Fusion (`k=40`) work immediately on CPU with sub-100 ms latency and full score attribution—while optional `DenseIndex` (`e5-small-v2`) plugs seamlessly into `HYBRID_RRF+DENSE` when present.

---

## 5. Complete System Architecture & Data Flow Diagrams

### 5.1 High-Level System Architecture

```mermaid
flowchart TB
    User["Developer / Browser / Terminal"] -->|HTTP Loopback 127.0.0.1:8765| SecMW["ASGI Security Middleware<br/>(Host, Origin, CSRF, Rate Limit, CSP)"]
    User -->|CLI: repolens ...| CLI["Typer CLI<br/>(src/repolens/cli.py)"]

    subgraph Frontend["Zero-CDN Frontend (src/repolens/ui/static/)"]
        Web["/ Website<br/>(website.html / website.js)"]
        Docs["/docs Documentation Hub<br/>(docs.html)"]
        Studio["/app Studio SPA<br/>(index.html, app.js, studio.js, learn.js, graph.js)"]
    end

    SecMW --> Web & Docs & Studio
    SecMW --> API["FastAPI App & ServerState<br/>(ui/server.py + IndexJobManager)"]

    subgraph Core["Deterministic Core Engine"]
        Pipe["Indexing Pipeline<br/>(ingest -> adapters -> graph -> resolve -> metrics)"]
        Search["Search & Q&A Engine<br/>(BM25F, Graph PPR, Hybrid RRF, Router)"]
        Analysis["Comprehension, Docs, Impact & Rules<br/>(wiki, docs_studio, impact, diff_stale, architecture, 69 rules)"]
    end

    CLI --> Pipe & Search & Analysis
    API --> Pipe & Search & Analysis

    subgraph Storage["Local SQLite & Disk Cache"]
        DB[("repolens.db<br/>Schema v3 (12 tables)")]
        CacheDB[("cache.db<br/>ParseCache")]
        LearnDB[("learn.db<br/>Schema v2 (11 tables)")]
        VecCache["Disk Index Caches<br/>(.idx.pkl.gz, .emb.npy)"]
    end

    Pipe <-->|read/write| DB & CacheDB
    Search <-->|load / cache| DB & VecCache
    Analysis <-->|read / cache| DB & LearnDB

    OptOllama["Optional Local AI Runtime<br/>Ollama 127.0.0.1:11434<br/>(Mode 3 Only, Locked in --offline)"]
    API -.->|Opt-in REST + NDJSON stream| OptOllama
```

**Flow Explanation:** Both UI and CLI sit cleanly on top of the exact same offline core engines (`pipeline`, `retrieve`, `ask`, `comprehend`, `learn`). In UI mode, every browser request passes `_SecurityASGIMiddleware` first (`Host`, `Origin`, `X-RepoLens-CSRF`, CSP headers) before hitting FastAPI handlers and cached in-memory `GraphIR` / `RetrievalIndex` structures loaded from SQLite. External network access (GitHub import and localhost Ollama) is isolated and strictly disabled whenever `--offline` is active.

### 5.2 Repository Processing Pipeline

```mermaid
flowchart LR
    Repo["Target Repo on Disk<br/>(Local, Upload, ZIP, or Clone)"] --> Ingest["1. Ingest (ingest/)<br/>scandir + .gitignore + binary/size check + SHA-256 + LOC"]
    Ingest --> ParseGate{"Incremental Cache<br/>cache.db hit?"}
    ParseGate -->|Cache Hit| Cached["Load ExtractedFacts<br/>(apply docstring/sig toggles)"]
    ParseGate -->|Cache Miss| Parse["2. Parse (adapters/)<br/>Tree-sitter CST + .scm queries<br/>(ProcessPool if >= 300 files)"]
    Parse --> WriteCache["Save newly_parsed -> cache.db"]
    WriteCache --> Build
    Cached --> Build["3. Graph Build (graph/builder.py)<br/>Dirs, Files, Modules, Symbols + Intra-repo Imports -> GraphIR"]
    Build --> Resolve["4. Static Resolution (resolve/)<br/>Native Provider (bindings, MRO, CHA, arity, tests)<br/>& optional naive_name baseline"]
    Resolve --> Metrics["5. AST Metrics (metrics/)<br/>McCabe CCN, Nesting, Params, Returns, Calls"]
    Metrics --> Store["6. SQLite Persistence (store/)<br/>repolens.db Schema v3 + WAL Truncate Checkpoint + run_report.json"]
```

**Flow Explanation:** `discover_codebase()` filters files cleanly and hashes every raw file (`SHA-256`). Cache hits reuse `ExtractedFacts` by `(repo_rel_path, content_hash, extractor_version, query_hash)`. For cache misses, parsing fans out across `min(4, cpu_count)` processes only once `to_parse >= 300` (avoiding Windows process-spawn overhead on small repos). `build_graph()` creates deterministic IDs, `NativeResolutionProvider` resolves typed cross-file calls/inheritance/tests, `compute_function_metrics_for_graph()` adds structural complexity, and `SQLiteStore.save_graph()` commits atomically.

### 5.3 Frontend–Backend Communication Lifecycle

```mermaid
sequenceDiagram
    actor User
    participant Browser as Studio SPA (app.js / studio.js)
    participant MW as _SecurityASGIMiddleware
    participant API as FastAPI Server (server.py)
    participant Queue as IndexJobManager (jobs.py)

    User->>Browser: Selects local folder / ZIP / Demo
    Browser->>MW: POST /api/v1/intake/... + X-RepoLens-CSRF
    MW->>MW: Verify Host, Origin, CSRF, Rate Limit (180/min)
    MW->>API: Dispatch validated request
    API->>Queue: Spawn IndexJob daemon thread
    API-->>Browser: 200 OK { project, job }

    loop Every 400ms until job.finished
        Browser->>API: GET /api/v1/jobs/{job_id}
        API-->>Browser: { stage, percent, logs, counters, finished }
    end

    Browser->>API: GET /api/v1/projects/{id}/tree + /stats
    API-->>Browser: Files, Symbols, Language Counts, Overview Card
    User->>Browser: Switches to Impact / Search / Wiki / Ask
    Browser->>API: GET/POST /api/v1/projects/{id}/(impact|search/hybrid|wiki/page|ask)
    API-->>Browser: Deterministic AST / RRF JSON + CSP-safe DOM render
```

### 5.4 Data Storage & Multi-Tier Caching Flow

```mermaid
flowchart LR
    Disk["Disk Sources"] -->|"index_codebase()"| ParseDB[("cache.db<br/>parse_cache")]
    Disk -->|"index_codebase()"| MainDB[("repolens.db<br/>12 immutable snapshot tables")]
    MainDB -->|"SQLiteStore.load_graph()"| MemEntry["_ProjectCacheEntry<br/>(GraphIR + RetrievalIndex + FunctionGraphAdj)"]
    MemEntry -->|Build once per graph_hash| IdxCache["Gzip Pickle Cache<br/>.idx.pkl.gz"]
    MemEntry -->|Optional Dense B5| EmbCache["Memory-Mapped Float32<br/>.emb.npy + .meta.json"]
    MainDB -->|hash epoch key| LearnDB[("learn.db<br/>explanations_cache & findings_cache<br/>+ persistent progress/chats")]
```

### 5.5 Search & Hybrid Retrieval Workflow (`hybrid_search`)

```mermaid
flowchart LR
    Q["User Query + Filters<br/>(lang, prefix, kind, exclude_tests/noise)"] --> Fanout["Run Pool Systems (top max(50, top_k*5))"]
    Fanout --> B0["B0 Exact / Regex"]
    Fanout --> B2["B2 Fielded BM25F<br/>(id:3, doc:2, path:1.5, body:1)"]
    Fanout --> B3["B3 1-Hop Graph Boost<br/>(over top-100 B2 seeds)"]
    Fanout --> B4["B4 Personalized PageRank<br/>(match_explain telemetry)"]
    Fanout -.->|Optional if DenseIndex loaded| B5["B5 Dense e5-small-v2"]

    B0 & B2 & B3 & B5 --> RRF["Reciprocal Rank Fusion (k=40)<br/>w_B0=1.35, w_B2=1.0, w_B3=1.15, w_B5=1.1"]
    B4 --> Explain["Attach match_explain<br/>(channel scores, matched fields & terms)"]
    RRF --> Filter["Apply Metadata Filters<br/>(language, prefix, kind, prod/noise)"]
    Filter --> Explain --> Out["Ranked Source-Grounded Hits"]
```

### 5.6 Change-Impact Analysis & Stale Documentation Workflow

```mermaid
flowchart TB
    Graph["Resolved GraphIR Edges<br/>(CALLS, IMPORTS, INHERITS, IMPLEMENTS, REFERENCES, TESTS)"] --> RevMap["Build Reverse Adjacency Maps<br/>rev_all[dst_file] <- src_file<br/>rev_sym[dst_sym] <- src_sym"]

    RevMap --> HighRisk["compute_fragile_files()<br/>BFS(k<=4) + Max CCN + Untested Penalty<br/>-> Risk Tier (high/medium/low)"]
    RevMap --> TargetBlast["analyze_target_blast_radius(target, k)<br/>Hop 1..k File or Symbol BFS<br/>+ covering_tests"]
    GitDiff["git diff --unified=0"] -->|Hunk line ranges -> AST symbols| GitImp["analyze_git_impact()<br/>Changed Symbols -> 2-hop callers & tests"]
    DiskHash["On-disk Size / mtime / SHA-256"] --> DiffStale["analyze_workspace_diff_and_stale_docs()<br/>Live sig vs AST sig -> Outdated Wiki Modules"]
```

### 5.7 Optional Local AI Architecture (Mode 3 Only)

```mermaid
flowchart LR
    ModeCheck{"Operating Mode == local_llm<br/>AND NOT --offline<br/>AND model selected?"}
    ModeCheck -->|No| Det["Mode 1 / Mode 2<br/>Deterministic AST Answer / Hybrid Search Only"]
    ModeCheck -->|Yes| Ground["1. Run Deterministic answer_question() FIRST"]
    Ground --> EmitDet["2. Emit 'deterministic' NDJSON packet immediately"]
    EmitDet --> Prompt["3. Build Grounded Prompt<br/>(PROMPT_PRESETS + top-5 verified excerpts + last-4 turns)"]
    Prompt --> Ollama["4. Stream localhost Ollama<br/>127.0.0.1:11434/api/generate"]
    Ollama -->|Success| Tokens["Stream NDJSON tokens + LOCAL_LLM_DRAFT disclaimer"]
    Ollama -->|Unreachable / Error| Fallback["Emit error notice; deterministic evidence packet remains intact"]
```

---
## 6. End-to-End Working Lifecycle & Illustrative Running Example

### 6.1 Actual End-to-End Execution Lifecycle (User Action -> Analysis -> UI)

When a developer opens RepoLens in UI mode (`uv run repolens ui`), the following verified execution chain runs:

1. **Server Startup (`ui/cli.py` -> `ui/server.py`):**
   - `launch_ui_server()` ensures `data_dir` exists, instantiates `ProjectStore(data_dir)` (running `cleanup_orphans(max_staging_age_seconds=3600)`), creates a per-run cryptographic `csrf_token` (`secrets.token_urlsafe(24)`), wraps FastAPI inside `_SecurityASGIMiddleware`, and binds Uvicorn strictly to `127.0.0.1:8765` (unless `--allow-remote` + `remote_access_token` is supplied).
2. **Frontend Initialization (`theme.js` -> `website.html` -> `index.html` -> `app.js`):**
   - Visiting `/` serves `website.html`. Clicking **`Open Studio`** or **`Explore RepoLens`** navigates to `/app` or `/app?demo=1`.
   - `<script src="/static/theme.js">` executes synchronously before styles to read `localStorage["repolens-theme"]` and apply `data-theme="dark"|"light"` without flash.
   - `app.js` `init()` reads `<meta name="repolens-csrf">`, fetches `GET /api/v1/health` and `GET /api/v1/projects`, syncs the operating-mode pill (`Static · Zero AI`), handles `?demo=1` (via `POST /api/v1/projects/demo`) or `?project=<id>`, or displays `#view-landing`.
3. **Repository Selection & Validation (`intake.py` -> `security.py` -> `jobs.py`):**
   - User submits a **Local Folder** (`POST /api/v1/intake/local/open`), **Folder/ZIP Upload** (`upload/begin -> upload/batch -> upload/finish` or `upload/zip`), **Bundled Demo**, or **GitHub URL** (`github/import`).
   - `security.py` validates canonical paths, blocks symlinks escaping root, rejects Windows ADS (`:`) / 8.3 names, enforces upload limits (`20,000` files / `200 MB`; ZIP `500 MB` & `25.0x` ratio), and registers a `ProjectRecord` in `ProjectStore`.
   - `IndexJobManager.start_job()` spawns a background daemon thread (`repolens-{job_id}`) and returns HTTP `200 {project, job}`. The frontend enters `#view-progress` and polls `GET /api/v1/jobs/{job_id}` every `400 ms`.
4. **Stage 1 — File Discovery (`ingest/discovery.py` -> `discover_codebase()`):**
   - Walks directory tree deterministically via `sorted(os.scandir(...))`, checking `(st_dev, st_ino)` against symlink cycles.
   - Applies `IgnoreMatcher` (`BUILTIN_IGNORE_DIRS`, `BUILTIN_IGNORE_FILENAMES`, `BUILTIN_IGNORE_SUFFIXES`, hierarchical `.gitignore` `PathSpec`).
   - Enforces `max_file_size_bytes` (`1 MiB`), rejects binary files (`NUL` or `> 30%` control bytes in first `8192` bytes), detects language (`detect_language()`), decodes bytes (`utf-8 -> cp1252 -> latin-1 -> replace`), computes `SHA-256` `content_hash`, classifies `is_test` (`is_test_path()`), and counts LOC (`total`, `code`, `comment`, `blank`).
5. **Stage 2 — Parse Cache Check & Concrete Syntax Parsing (`pipeline.py` -> `adapters/`):**
   - Checks `ParseCache` (`cache.db`) when `incremental=True`. Cache misses pass `SourceFile` into `AdapterRegistry.get(language)` (running `ProcessPoolExecutor(chunksize=8)` if `to_parse >= 300` and `jobs != 1`).
   - Each adapter parses `raw_bytes` with `tree-sitter`, runs its `.scm` query via `QueryCursor.matches()`, extracts `SymbolFact`s (ordered by `(start_byte, -end_byte)` with qualified names), `ImportFact`s, `CallFact`s, and `InheritanceFact`s, setting `ParseStatus.PARTIAL` if syntax errors exist (`root.has_error`).
6. **Stage 3 — Graph Construction (`graph/builder.py` -> `build_graph()`):**
   - Creates root `REPOSITORY`, hierarchical `DIRECTORY`, `FILE`, `MODULE`, `CLASS`, `FUNCTION`, and deduplicated `EXTERNAL` `NodeRecord`s using deterministic truncated SHA-256 IDs (`make_node_id`).
   - Resolves intra-repo imports using `RepoImportIndex` and inheritance within files/packages; records raw `UNRESOLVED` `CALLS` edges; sorts nodes/edges deterministically and computes canonical SHA-256 `graph_hash`.
7. **Stage 4 — Cross-File Static Resolution (`resolve/registry.py` -> `native_provider.py` + `naive_provider.py`):**
   - `NativeResolutionProvider` constructs `SymbolTable` (Python C3 MRO / CHA subtypes), reads `tsconfig.json` / `package.json` / `compile_commands.json`, extracts `FileBindings`, propagates 1-level return types, resolves imports -> inheritance -> calls (arity, `self`/`this`, imports, polymorphic CHA) -> emits `REFERENCES`, `TESTS` (`TESTS_BY_CALL`, `TESTS_BY_IMPORT`, `TESTS_BY_NAME`), and Go structural `IMPLEMENTS`. Stores both `native` and `naive_name` resolutions in `GraphIR.resolutions`.
8. **Stage 5 — Structural Metrics (`metrics/complexity.py`):**
   - Measures McCabe `cyclomatic` complexity (`decision_points + 1`), `max_nesting`, `branch_count`, `return_count`, `param_count`, and `call_count` for every `FUNCTION` node using `decision_points.yaml`.
9. **Stage 6 — SQLite Persistence & Index Warmup (`store/sqlite_store.py` + `jobs.py`):**
   - Saves snapshot, files, nodes, edges, resolutions, function_metrics, diagnostics, and run report to `repolens.db` (Schema v3) and runs `PRAGMA wal_checkpoint(TRUNCATE)`.
   - `IndexJobManager` builds `RetrievalIndex` + `FunctionGraphAdj`, precomputes `build_project_card()`, marks project `ready`, and caches `(GraphIR, RetrievalIndex, FunctionGraphAdj)` in `_ProjectCacheEntry`.
10. **Interactive Exploration & On-Demand Analysis (`server.py` + `app.js`/`studio.js`/`learn.js`/`graph.js`):**
    - Studio switches to `#view-workspace`, renders `#file-tree`, and serves `/overview`, `/arch`, `/graph`, `/ask`, `/search/hybrid`, `/wiki/page`, `/docs/generate`, `/impact`, `/diff`, `/learn/*`, and optional `/models/*` directly over in-memory cached graph/index objects + `learn.db`.

---

### 6.2 Running Illustrative Example (`sample-project/`)

> **Note:** The tiny 4-file repository below is a **hypothetical illustrative example** used to trace internal data transformations concretely.

```text
sample-project/
├── main.py
├── auth.py
├── database.py
└── utils.py
```

Suppose:
- `utils.py` defines `hash_token(raw: str) -> str`.
- `database.py` defines `fetch_user(uid: str) -> dict` (no downstream imports).
- `auth.py` imports `hash_token` from `utils` and `fetch_user` from `database`, defining `verify_user(uid: str, token: str) -> bool` (calls `hash_token` and `fetch_user`).
- `main.py` imports `verify_user` from `auth`, defining `handle_login(uid: str, token: str)` (calls `verify_user`).

**What RepoLens produces internally across stages:**
1. **Ingest:** Discovers 4 `python` files (`Tier 1`, `is_test=0`). Generates stable `file_id`s and SHA-256 `content_hash`es.
2. **Parse & Graph Build:**
   - Creates `NodeKind.FILE` nodes (`main.py`, `auth.py`, `database.py`, `utils.py`), `NodeKind.MODULE` nodes (`main`, `auth`, `database`, `utils`), and `NodeKind.FUNCTION` nodes (`main.handle_login`, `auth.verify_user`, `database.fetch_user`, `utils.hash_token`).
   - Emits `CONTAINS` edges (`module -> function`) and resolves intra-repo `IMPORTS` (`main.py -> auth.py`, `auth.py -> utils.py`, `auth.py -> database.py`).
   - Emits initial `UNRESOLVED` `CALLS` edges (`main.handle_login --"verify_user"--> None`, `auth.verify_user --"hash_token"--> None`, etc.).
3. **Static Resolution (`NativeResolutionProvider`):**
   - `FileBindings` records `auth.py` import binding `"hash_token" -> utils.hash_token` and `"fetch_user" -> database.fetch_user`.
   - Call resolution upgrades all 3 `CALLS` edges from `UNRESOLVED` to `RESOLVED` (`method = IMPORT_BINDING`, `confidence = HIGH`).
4. **Metrics:** Computes `cyclomatic` & `loc_code` per function and writes all records into `repolens.db`.
5. **Downstream Intelligence Views:**
   - **High-Risk Files (`impact.py`):** `utils.py` and `database.py` have `direct_dependants = 1` (`auth.py`), and `transitive_dependants = 2` (`auth.py` at hop 1, `main.py` at hop 2). Tracing `target="utils.py"` shows 2-hop change impact (`hop 1: auth.py`, `hop 2: main.py`).
   - **Dependency-Based Documentation Order (`wiki.py`):** Kahn's topological sort orders dependency-free modules `database` and `utils` **first**, followed by `auth`, and finally `main`—so a newcomer learns building blocks before orchestrators.
   - **Hybrid Search (`query="verify token"`):** Tokenizer splits `verify_user` into `verify`, `user` and `hash_token` into `hash`, `token`; `BM25F` matches `identifier` (weight `3.0`); `B3` boosts neighbors of `verify_user` (`hash_token`, `handle_login`); RRF ranks `auth.verify_user` `#1` with full `match_explain` breakdown.

---

## 7. Complete Feature-by-Feature Deep Dive

Below is every user-facing feature discovered across the live UI (`/app`, `/`, `/docs`), backend routes (`server.py`), and CLI (`cli.py`).

### Feature 1: Repository Intake & Workspace Management (`Upload`, `Zip`, `Local Folder`, `GitHub`, `Demo`)
1. **What is it?** Multi-source entry workflow loading repositories into RepoLens Studio from local folders, browser file uploads, `.zip` archives, bundled `demo_repo`, or GitHub URLs.
2. **Why is it needed?** Developers work across local checkouts, compressed code drops, and remote repositories, and need progress visibility and path safety during indexing.
3. **How does it work internally?** Creates an isolated `ProjectRecord` (`projects.json`), runs security checks (zip-slip, canonical path containment, `--offline` check on GitHub), dispatches a background `IndexJob` thread across 8 progress stages (`10% -> 100%`), builds search & adjacency caches, and persists `repolens.db`.
4. **Technologies used:** Python `os.scandir`, `zipfile`, `subprocess` (`git clone --depth 1` with hooks disabled), `threading.Thread`, `ProjectStore`, `IndexJobManager`, FastAPI.
5. **Input and output:** Input: folder path, uploaded files/ZIP, or GitHub URL/PAT. Output: `{project, job}` polling stream -> `ready` workspace.
6. **Backend implementation:** `src/repolens/ui/intake.py`, `security.py`, `jobs.py`, `storage.py`, `server.py` (`/api/v1/intake/*`, `/api/v1/projects/*`, `/api/v1/jobs/*`).
7. **Frontend implementation:** `#view-landing` (`#card-upload`, `#card-local`, `#card-github`, `#recent-projects-list`) and `#view-progress` (`startJobMonitor()`, `pollActiveJob()` every `400 ms` in `app.js`).
8. **Example:** Clicking **`Try Sample Demo`** triggers `POST /api/v1/projects/demo` which indexes `src/repolens/demo_repo` (`5` files, `26` nodes) or reuses the ready snapshot (`res.reused=True`).
9. **Teacher Explanation:** Demonstrates producer–consumer asynchronous job decoupling: HTTP intake returns immediately with a job ID while AST parsing runs on a worker thread with cooperative cancellation (`cancel_event`) and atomic state commits.
10. **Cross-questions:** *Q: Can a local repository directory be accidentally deleted when deleting a project in RepoLens?* A: No—`ProjectStore.delete_project()` removes the managed workspace copy/DB inside `data_dir`, never `local` source directories outside `data_dir`. *Q: Why is GitHub disabled in `--offline`?* A: `_require_online_github()` returns HTTP `404` when `offline_mode=True` to preserve air-gap isolation.

### Feature 2: Repository Explorer, Source Inspector & Comprehension Cards
1. **What is it?** Hierarchical file/symbol tree browser, syntax-line source viewer with in-file search, and 5-level evidence cards (`project`, `module`, `file`, `function`, `line`).
2. **Why is it needed?** Developers need quick navigation from high-level project structure down to individual functions and lines with test/partial-parse visibility.
3. **How does it work internally?** `/tree` streams all indexed files and nested symbols from `GraphIR`; `/source` resolves path containment (`safe_canonical_file`) and reads lines `[start_line:end_line]` cleanly; `/card` aggregates symbol roles, complexity, callers, callees, and test links at the requested granularity.
4. **Technologies used:** `GraphIR`, `SourceReader`, `safe_canonical_file`, `cards.py` (`build_project_card`, `build_module_card`, `build_file_card`, `build_function_card`, `build_line_card`), vanilla DOM.
5. **Input and output:** Input: filter mode (`prod`|`all`|`tests`|`partial`), file/symbol selection, line click. Output: filtered tree, line-numbered source panel, structured card + Markdown copy.
6. **Backend implementation:** `src/repolens/comprehend/cards.py`, `server.py` (`/tree`, `/source`, `/card`, `/stats`).
7. **Frontend implementation:** `#pane-left` (`#file-tree`, `renderFileTree()`), `#pane-right` (`#source-viewer`, `#source-find-input`, `#btn-src-explain`, `#btn-src-doc`, `#btn-src-impact`), `#tab-overview`, `#tab-cards` in `app.js`.
8. **Example:** Clicking a line number inside `#source-viewer` opens its `line`-level comprehension card showing AST template explanation and variable reads/writes.
9. **Teacher Explanation:** Implements progressive disclosure across 5 abstraction levels backed by exact SQLite byte/line coordinates (`start_line..end_line`), avoiding ungrounded summaries.
10. **Cross-questions:** *Q: How do you prevent arbitrary host file reads in `/source`?* A: Two-pass URL-decode normalization + `safe_canonical_file()` checking symlinks and requiring membership in the indexed snapshot's `files` table (`server.py`, HTTP `403`).

### Feature 3: Architecture Explorer & Interactive Dependency Graph
1. **What is it?** Automated stack fingerprinting, 7-layer architecture inference, request-flow tracing, interactive $k$-hop SVG dependency neighborhood graph, and pan/zoom SVG lightbox.
2. **Why is it needed?** Large repos hide structural boundaries and circular dependencies that file trees cannot show.
3. **How does it work internally?** `detect_technology_profile()` inspects manifests & unresolved imports against `packages.yaml`; `infer_layers()` assigns files to 7 architectural tiers (`presentation_api` -> `other`) and checks upward violations; `trace_request_flows()` traces HTTP/CLI handlers up to `depth=5`; `build_diagram()` produces custom SVGs + sanitized Mermaid (`layers`, `flow`, `classes`, `cycles` via Tarjan SCC, `er`); `/neighbourhood` performs $k$-hop graph extraction (`depth=1..3`, `max_nodes=120`) rendered concentrically in `graph.js`.
4. **Technologies used:** Python `Tarjan SCC`, BFS neighborhood traversal, `mermaid.py` sanitizer, inline SVG (`graph.js`), `DOMParser`.
5. **Input and output:** Input: `kind` (`layers`|`flow`|`classes`|`cycles`|`er`), center `node_id`, edge filters (`kinds`, `statuses`, `edge_view`), `exclude_noise`. Output: interactive SVG + edge provenance table.
6. **Backend implementation:** `src/repolens/learn/architecture.py`, `artifacts.py`, `mermaid.py`, `server.py` (`/learn/architecture`, `/learn/diagram`, `/learn/artifacts`, `/neighbourhood`).
7. **Frontend implementation:** `#tab-arch` (`loadArchitecture()` in `learn.js`), `#tab-graph` (`loadNeighbourhood()` in `app.js`, `renderNeighbourhoodGraph()` & `openSvgLightbox()` in `graph.js`).
8. **Example:** Toggling `#edge-view-select` from `native` to `naive_name` in the topbar lets a user visually compare scope-aware resolution vs. bare identifier matching directly on the SVG edges.
9. **Teacher Explanation:** Combines topological layering, Tarjan's strongly connected components algorithm, and edge-provenance visual encoding (line style = resolution status; stroke color = dependency kind).
10. **Cross-questions:** *Q: How do you detect circular dependencies cleanly?* A: Tarjan's Strongly Connected Components algorithm (`_tarjan_scc`) identifies non-trivial cycles (`len(scc) > 1`) in $O(V + E)$ linear time.

### Feature 4: Contextual Q&A & Saved Multi-Turn Sessions
1. **What is it?** Deterministic repository Q&A engine with intent classification, entity disambiguation, follow-up coreference resolution, persistent chat sessions, and optional Ollama synthesis.
2. **Why is it needed?** Developers ask targeted questions (*"Who calls verify_token?"*, *"What tests cover it?"*) and need traceable answers plus session history.
3. **How does it work internally?** `resolve_followup_question()` resolves pronouns (`it`, `this`, `that`) from previous conversation turns; `route_question()` (`ask/rules.yaml`) classifies into 9 intents (`OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `EXPLAIN`, `DEFINE`, `CONCEPT`); `answer_question()` queries `GraphIR`, `RetrievalIndex`, or trained `B7` ranker and attaches provenance labels (`EXTRACTED_FACT`, `STATIC_INFERENCE`, `ML_PREDICTION`). Sessions save to `learn.db` `chat_sessions` (last 40 turns).
4. **Technologies used:** Regex/priority YAML intent router, inverted index (`BM25F`/`B3`/`B7`), `LearnStore` SQLite table, optional NDJSON Ollama streaming.
5. **Input and output:** Input: natural-language question, `system`, `edge_view`, `history`. Output: structured `answer_summary`, `results`, `evidence`, `caveats`, `follow_up_chips`, optional `LOCAL_LLM_DRAFT`.
6. **Backend implementation:** `src/repolens/ask/router.py`, `answer.py`, `hybrid_rag.py` (`resolve_followup_question`), `learn/store.py`, `server.py` (`/ask`, `/ask/synthesize`, `/chats*`).
7. **Frontend implementation:** `#tab-ask`, `#ask-chats-sidebar`, `#ask-form`, `#ask-disambiguation`, `#ask-ollama-box` in `app.js`.
8. **Example:** Asking `"Where is validate_token?"` then `"what tests cover it?"` rewrites `"it"` to `"validate_token"` automatically and lists resolved `TESTS` edges.
9. **Teacher Explanation:** Separates deterministic routing and evidence lookup (zero hallucination) from optional natural-language summarization (`type: "deterministic"` packet always arrives before Ollama tokens).
10. **Cross-questions:** *Q: What prevents fabricated answers when asking about a nonexistent symbol?* A: The `CONCEPT` `is_weak_missing` guard detects zero query-token overlap or weak scores (`< 1.5`) and explicitly outputs `"Not found: ..."` with `difflib` suggestions.

### Feature 5: Intelligent Code Search & Search Quality Evaluation
1. **What is it?** Metadata-filtered multi-signal codebase search (`Hybrid Code Retrieval`) with score-contribution transparency and live self-evaluation benchmarking.
2. **Why is it needed?** Plain text search mixes comments, tests, and fixtures with production definitions without explaining *why* a hit ranked #1.
3. **How does it work internally?** `hybrid_search()` runs `B0` (Exact), `B2` (Fielded BM25F), `B3` (1-Hop Graph Boost), `B4` (PPR telemetry), and optional `B5` (Dense `e5-small-v2`), merges via weighted Reciprocal Rank Fusion (`k=40`), applies metadata filters (`languages`, `path_prefix`, `kind`, `exclude_tests`, `exclude_noise`), and builds `match_explain`. `evaluate_retrieval_systems()` synthesizes up to 8 repo-grounded queries and reports `Hit@K`, `MRR`, and `latency_ms` across 6 strategies.
4. **Technologies used:** Inverted postings, Porter stemmer + code identifier splitter (`tokenizer.py`), Weighted RRF, Personalized PageRank, optional `sentence-transformers`.
5. **Input and output:** Input: query + filters + strategy selector. Output: ranked hits with `match_explain` badges + snippets, or benchmark comparison table.
6. **Backend implementation:** `src/repolens/ask/hybrid_rag.py`, `retrieve/bm25.py`, `retrieve/systems.py`, `server.py` (`/search/hybrid`, `/retrieval/evaluate`).
7. **Frontend implementation:** `#tab-search-rag` (`runHybridRagSearch()`, `runRetrievalBenchmark()` in `studio.js`).
8. **Example:** Filtering `language=python`, `kind=function`, `Prod only` for `"authenticate"` displays per-hit pills (`Exact`, `BM25F`, `1-Hop`, `PPR`, `Fields`, `Terms`).
9. **Teacher Explanation:** Implements late-fusion rank aggregation (RRF) over heterogeneous IR signals without requiring offline supervised training data, plus self-contained offline IR evaluation (`Hit@K`, `MRR`).
10. **Cross-questions:** *Q: Why use RRF (`weight / (40 + rank)`) instead of raw score averaging?* A: Raw BM25F (`0..30`), B0 (`0..100+`), and dense cosine (`0..1`) sit on incompatible numeric scales; rank-based fusion normalizes them cleanly without per-corpus tuning.

### Feature 6: Documentation Explorer, Documentation Generator & Offline Export
1. **What is it?** Interactive 3-column source-linked documentation browser (`Documentation Explorer`), 5-template live generator (`Documentation Generator`), offline single-file HTML viewer exporter, and Backstage TechDocs bundler.
2. **Why is it needed?** Gives developers browsable, dependency-ordered repository wikis directly linked to AST symbols without downloading external tools.
3. **How does it work internally?** `wiki.py` groups directories cleanly (`_discover_modules`, splitting dirs `> 18` files and coalescing tiny buckets `< 80` LOC), builds module dependency order using **Kahn's topological sort** with deterministic cycle breaking, generates module Markdown + Mermaid/SVG diagrams + source refs, and caches pages in `_WIKI_CATALOG_CACHE`/`_WIKI_PAGE_CACHE`. `docs_studio.py` builds 5 structured preview templates (`readme`, `module`, `file_block` with copyable header block, `diff_commit`, `overview`).
4. **Technologies used:** Coalescing directory partitioning, Kahn's topological sort, `mermaid.py`, `DOMParser`, Markdown-to-safe-HTML compiler (`_write_offline_html_viewer`), optional Ollama polish.
5. **Input and output:** Input: sort order (`Documentation Structure` vs `Dependency-Based Ordering`), filter query, template choice, optional target file/module. Output: 3-column Markdown + TOC + source refs, or `.md` / standalone `.html` / TechDocs `mkdocs.yml` bundle.
6. **Backend implementation:** `src/repolens/comprehend/wiki.py`, `docs_studio.py`, `cli.py` (`repolens wiki`), `server.py` (`/wiki/tree`, `/wiki/page`, `/wiki` export, `/wiki/download`, `/docs/generate`).
7. **Frontend implementation:** `#tab-wiki` (`loadWikiCatalog()`, `openWikiPage()`), `#tab-docs` (`runDocsGenerator()`), `#wiki-modal` in `studio.js`.
8. **Example:** Selecting a file in Source Inspector and clicking **`Structured Doc`** jumps directly to `Documentation Generator` (`file_block`), rendering Summary / Logic / Architectural Impact + copyable comment header.
9. **Teacher Explanation:** Solves onboarding sequence optimization: Kahn's sort orders foundational dependency modules before higher-level consumers while preserving bidirectional links to indexed source locations.
10. **Cross-questions:** *Q: How do you handle cycles in module dependencies during topological ordering?* A: When Kahn's zero-indegree queue empties prematurely with remaining nodes, `compute_module_topo_order()` deterministically breaks cycles by selecting `min(remaining, key=(unresolved_in_degree, module_name))`.

### Feature 7: Change Impact Analysis, High-Risk Files, Diff & Doc Tracking
1. **What is it?** Pre-edit impact engine ranking High-Risk Files, tracing $k$-hop downstream dependants, mapping `git diff` hunks to AST symbols/tests, and flagging outdated documentation pages.
2. **Why is it needed?** Prevents accidental regressions when modifying central utilities or public APIs and alerts maintainers when code drifts from indexed docs.
3. **How does it work internally?** `compute_fragile_files()` runs BFS over cross-file reverse dependencies (`rev_all`), folds in McCabe complexity & missing test coverage, and assigns `high`/`medium`/`low` risk tiers; `analyze_target_blast_radius()` computes hop-by-hop downstream callers/importers; `analyze_git_impact()` parses `git diff --unified=0` hunks onto AST symbols + 2-hop callers + covering tests; `analyze_workspace_diff_and_stale_docs()` checks file size/`mtime`/SHA-256 against disk and diffs function/class signatures (`interface` vs `body`) to mark outdated documentation pages.
4. **Technologies used:** Multi-source / targeted BFS (`_bfs_hops`), McCabe complexity integration, `git diff` subprocess parsing, SHA-256 hash comparison, regex signature diffing.
5. **Input and output:** Input: target path or symbol, hop depth `1..5`, git/staged toggle. Output: ranked High-Risk Files table, per-hop impacted symbols/files & tests, component interface change log, and outdated wiki pages.
6. **Backend implementation:** `src/repolens/learn/impact.py`, `diff_stale.py`, `cli.py` (`repolens impact`), `server.py` (`/impact`, `/diff`, `/staleness`).
7. **Frontend implementation:** `#tab-impact` (`loadImpactFragile()`, `traceTargetBlastRadius()`, `runGitImpact()`, `runSnapshotDiffAndStaleDocs()` in `learn.js`), `#stale-banner-pill` in `app.js`.
8. **Example:** On `typer` (`784` files), running 3-hop impact analysis for `typer/main.py` identifies `498` impacted files in `47.46 ms`.
9. **Teacher Explanation:** Operationalizes graph reverse reachability (`G^T`) combined with McCabe complexity and change-propagation heuristics (`git diff` -> interval intersection -> BFS) to quantify engineering blast radius.
10. **Cross-questions:** *Q: What if uncommitted changes haven't been re-indexed yet?* A: `#stale-banner-pill` and `/diff` inspect live disk SHA-256 hashes and extract live signatures directly from modified files without requiring a full re-index.

### Feature 8: Health & Security Static Rules (`Improve`) & Pre-Interview Checklist
1. **What is it?** Declarative YAML-driven static analyzer checking 69 rules across security, reliability, complexity, duplication, and dead-code heuristics, with triage persistence and SARIF 2.1.0 / Markdown export.
2. **Why is it needed?** Helps developers spot hardcoded secrets, blocking calls in async code, missing docstrings on hubs, untested entry points, and duplicate logic before review.
3. **How does it work internally?** `analyze_findings()` evaluates 69 rules (`learn/data/rules/*.yaml`) across 27 detector kinds, redacts matched secret literals (`SecretRedactor`), applies inline suppressions (`repolens: ignore`, `repolens: ignore-file`), computes severity-weighted priority scores, merges persisted `open|ignored|fixed|reviewed` statuses from `learn.db` `finding_status`, builds an 8-item pre-interview readiness checklist, and exports standard SARIF 2.1.0 JSON or Markdown.
4. **Technologies used:** PyYAML rules, AST/Tree-sitter structural checks, Token Shingle Jaccard (`duplicate_functions`), Tarjan SCC, SARIF 2.1.0 serializer, SQLite `learn.db`.
5. **Input and output:** Input: text/category/severity filters, status updates (`open|ignored|fixed|reviewed`). Output: prioritized findings list, 8-point checklist, SARIF/MD downloads.
6. **Backend implementation:** `src/repolens/learn/rules/engine.py`, `learn/store.py`, `server.py` (`/learn/findings*`, `/learn/artifacts`).
7. **Frontend implementation:** `#tab-improve` (`loadImprove()` in `learn.js`).
8. **Example:** Flagging a secret pattern automatically masks middle characters (`redact_secrets`) before storing or rendering in the UI.
9. **Teacher Explanation:** Balances declarative rule authoring (adding YAML rules without changing Python dispatch) with SHA-256 stable finding fingerprints so triage statuses survive across minor edits.

### Feature 9: Guided Learning, Practice Quiz, Interview Prep & System Design
1. **What is it?** Educational workspace turning indexed repository facts into a topologically ordered reading path, line-by-line AST explanations (`Predict-first` toggle), a 12-generator Leitner spaced-repetition quiz, role-calibrated interview walkthroughs + explain-back verification, and 70 system-design concept notes.
2. **Why is it needed?** Students and new hires struggle to turn static code trees into structured mental models and interview-ready explanations.
3. **How does it work internally?** Uses `learn/data/` packs (`templates/*.yaml`, `160` interview questions, `70` concept markdown notes, `design_prompts.yaml`, `glossary.yaml`) combined with live AST nodes/edges. Tracks studied items, Leitner boxes (`1..5`), and explain-back keyword overlap locally in `learn.db` (with 5 MB capped JSON export/import).
4. **Technologies used:** Tree-sitter AST templates (`explain_line.py`), Leitner algorithm (`store.py`), TF keyword overlap (`explain_back.py`), regex architectural block detection (`design/engine.py`), SQLite `learn.db`.
5. **Input and output:** Input: file/line range, quiz answers, role/level/mock settings, user explain-back prose. Output: line explanations, multi-choice quiz, walkthrough scripts, coverage feedback, portable progress JSON.
6. **Backend implementation:** `src/repolens/learn/` (`explain_line.py`, `explain_function.py`, `explain_file.py`, `explain_back.py`, `quiz/engine.py`, `interview/engine.py`, `design/engine.py`, `store.py`).
7. **Frontend implementation:** `#tab-learn`, `#tab-read`, `#tab-practice`, `#tab-interview`, `#tab-design` in `learn.js`.
8. **Example:** Pressing `p` in `Lessons & Read` toggles Predict-first mode, hiding line explanations until the student clicks to reveal and verify their prediction.
9. **Teacher Explanation:** Grounds active-recall pedagogy (predict-before-reveal, Leitner spaced repetition `{1,2,4,7,14}` sessions, explain-back term verification) strictly in verified codebase symbols so quiz answers never contradict source code.

### Feature 10: Local AI Engine & Search Configuration (`Models & AI`) + Quick Open (`Ctrl+K`)
1. **What is it?** Explicit operating-mode switcher (`Mode 1: Deterministic Static`, `Mode 2: Hybrid Code Retrieval`, `Mode 3: Local AI Engine`), localhost Ollama model detector/tester/configurator, runtime parameter tuner, retrieval engine status matrix, and `Ctrl+K` command/symbol palette.
2. **Why is it needed?** Gives transparent visibility into whether AI is off or active, exposes search engine availability (`B0–B5`, `B7`), and speeds up navigation across thousands of symbols.
3. **How does it work internally?** `/models/status` reports offline lock status, retrieval engine availability (`detect_dense_availability()`, `ranker_model`), `PROMPT_PRESETS`, and `check_ollama_health()` (`/api/tags`); `/models/config` validates localhost Ollama URL and clamps parameters (`temperature`, `num_ctx`, `max_tokens`, `top_k`, `timeout_s`); Quick Open filters in-memory `state.treeData.files` symbols & workspace tabs cleanly.
4. **Technologies used:** Python `urllib.request`, runtime parameter clamping, FastAPI endpoints, keyboard shortcut handling (`Ctrl+K`/`Cmd+K`).
5. **Implementation:** `src/repolens/ask/ollama_client.py`, `server.py` (`/models/*`), `studio.js` (`renderModelsWorkbench()`), `app.js` (`openQuickOpen()`).

---

## 8. Processing-Stage-to-Technology Pipeline Mapping

| Processing Stage | Technology / Library | Specific Role | Why Required Here | Exact Output Produced |
|---|---|---|---|---|
| **1. Directory Discovery** | `os.scandir`, `pathspec`, `os.stat` | Deterministic traversal + `.gitignore` matching + inode symlink loop guard | Avoids shell `git ls-files` overhead & safely skips generated/binary trees | Sorted `DiscoveredSource` objects + `Skip` `DiagnosticRecord`s |
| **2. Decoding & LOC** | Python `codecs` + byte scan + line scanner | Rejects binary files (`NUL`/control > 30%), decodes encodings cleanly, counts LOC | Prevents binary blobs from corrupting parsers and gives accurate KLOC baselines | Validated UTF-8/fallback text + `(loc_total, loc_code, loc_comment, loc_blank)` + SHA-256 `content_hash` |
| **3. Parse Cache Gate** | SQLite (`cache.db` `ParseCache`) | Checks cached `ExtractedFacts` by `(path, content_hash, extractor_ver, query_hash)` | Skips expensive Tree-sitter re-parsing of unchanged files on warm/incremental runs | `cache_hits` (`ExtractedFacts` restored) vs `to_parse` miss queue |
| **4. Concrete Syntax Parsing** | `tree-sitter` `0.25.2` + 7 grammar wheels (`+ ProcessPoolExecutor` >=300 files) + Python `ast` | Parses raw source bytes into CST, executes `.scm` queries, C/C++ macro retry | Multi-language fault-tolerant parsing with byte/line provenance | `ExtractedFacts` (`SymbolFact`, `ImportFact`, `CallFact`, `InheritanceFact`, `ParseStatus`) |
| **5. Graph IR Construction** | `hashlib` (SHA-256[:32]), `RepoImportIndex`, dataclasses (`GraphIR`) | Allocates deterministic IDs, resolves intra-repo imports, deduplicates `EXTERNAL` nodes | Preserves cross-run hash determinism (`compute_graph_hash`) and hierarchical containment | Canonical in-memory `GraphIR` (`nodes`, `edges`, `files`, `diagnostics`, `graph_hash`) |
| **6. Static Cross-File Resolution** | `SymbolTable` (C3/DFS MRO, CHA BFS), `FileBindings`, `NativeResolutionProvider`, `NaiveNameProvider` | Resolves cross-file calls, imports, inheritance, Go `IMPLEMENTS`, `REFERENCES`, `TESTS` | Converts ambiguous string call targets into typed graph edges with confidence & provenance | Populated `EdgeRecord` statuses + `EdgeResolutionRecord` list (`native` & `naive_name`) |
| **7. Structural Metrics** | Tree-sitter CST traversal + `decision_points.yaml` | Computes McCabe `cyclomatic`, `max_nesting`, branch/return/param/call counts | Quantifies code complexity for High-Risk Files, Learning cards, and Ranker features (`C1–C12`) | `FunctionMetricsRecord` per `FUNCTION` node |
| **8. Primary Persistence** | `sqlite3` (WAL mode, `repolens.db` Schema v3) | Saves snapshot, graph, resolutions, metrics, diagnostics, run reports | Enables fast reloading, portability, SQL querying, and ACID snapshot storage | Versioned `repolens.db` + `run_report.json` |
| **9. Search Indexing** | Custom Inverted Index (`bm25.py`), Porter stemmer, gzipped pickle, optional `e5-small-v2` `.emb.npy` | Builds field postings (`identifier`, `docstring`, `filepath`, `body`) & `FunctionGraphAdj` | Sub-100 ms deterministic search without external search servers | `RetrievalIndex` + `.idx.pkl.gz` + optional memory-mapped `DenseIndex` |
| **10. Hybrid Ranking & ML Features** | RRF Fusion (`k=40`), PPR Power Iteration, `features/` (41-feature vector), optional `LightGBM`/`LR` (`B7`) | Scores candidates across exact, BM25F, graph boost, PageRank, and optional dense/ML ranker | Combines lexical precision with structural call-graph proximity | Ranked hits (`RankedHit`) with per-channel `match_explain` |
| **11. Change Impact, Docs & Rules** | Reverse BFS (`impact.py`), `diff_stale.py`, Kahn's sort (`wiki.py`), Tarjan SCC, PyYAML rules (`rules/engine.py`) | Computes blast radius, fragile files, diff stale docs, topo docs, findings, quiz | Transforms raw graph into high-level engineering & educational answers | Structured JSON, Markdown docs, offline HTML, SARIF 2.1.0 |
| **12. API & Zero-CDN Presentation** | FastAPI, Uvicorn, `_SecurityASGIMiddleware`, Vanilla ES6 DOM + SVG + `tokens.css` | Exposes REST/NDJSON APIs safely (`CSP`, `CSRF`) and renders Workspace + Website UI | Delivers desktop-grade UX locally with strict zero-`innerHTML` and offline guarantees | Interactive Web UI (`/`, `/app`, `/docs`) |

---

## 9. Database Architecture & Exact Data Model

RepoLens cleanly separates **immutable repository snapshots** (`repolens.db`), **shared incremental parse caches** (`cache.db`), and **mutable user study/chat/triage state** (`learn.db`) across three SQLite databases configured in **WAL (`Write-Ahead Logging`) mode** (`PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA foreign_keys = ON;`).

### Why SQLite Instead of Client-Server DBs or Neo4j?
- Zero external daemon setup—critical for an offline-first CLI & desktop developer tool.
- Portable single-file `.db` exports (`repolens index` -> share `.repolens/repolens.db`).
- Strong ACID transactions + SQL indexes for metadata/point queries, paired with fast bulk loading into Python memory (`SQLiteStore.load_graph()`) when running iterative graph algorithms (PageRank, multi-hop BFS, Tarjan SCC).

---

### 9.1 Core Graph Database: `repolens.db` (`CURRENT_SCHEMA_VERSION = 3`)

Configured with `PRAGMA temp_store = MEMORY;` and `PRAGMA cache_size = -64000;` (`64 MiB` cache). Contains **12 core tables** across Schema v1 (`1–7`), v2 (`8–9`), and v3 (`10–12`), plus **14 secondary indexes**:

```mermaid
erDiagram
    SNAPSHOTS ||--o{ FILES : contains
    SNAPSHOTS ||--o{ NODES : contains
    SNAPSHOTS ||--o{ EDGES : contains
    SNAPSHOTS ||--o{ DIAGNOSTICS : logs
    SNAPSHOTS ||--o{ RUN_REPORTS : records
    SNAPSHOTS ||--o{ EDGE_VIEW_META : tracks
    SNAPSHOTS ||--o{ RETRIEVAL_CACHES : indexes
    SNAPSHOTS ||--o{ FEATURE_RUNS : logs
    FILES ||--o{ NODES : defines
    NODES ||--o{ EDGES : src_dst
    NODES ||--o| FUNCTION_METRICS : measures
    EDGES ||--o{ EDGE_RESOLUTIONS : resolves_per_provider
```

#### Table Inventory (`src/repolens/store/schema.py` & `migrations.py`)

| # | Table (Schema Ver) | Purpose | Primary Key & Foreign Keys | Key Columns Stored |
|---|---|---|---|---|
| 1 | `schema_migrations` (v1) | Tracks applied DB schema migrations | PK: `version` | `version`, `name`, `applied_at` |
| 2 | `snapshots` (v1) | Root metadata for each indexed repository run | PK: `id` | `input_kind` (`git_repo`/`directory`/`single_file`), `root_name`, `root_path`, `git_commit`, `file_count_seen`, `file_count_parsed`, `graph_hash`, `tool_version`, `created_at` |
| 3 | `files` (v1) | Every discovered file (`Tier 0/1/2`) with hash & LOC | PK: `(snapshot_id, id)`; UNIQUE: `(snapshot_id, repo_rel_path)`; FK: `snapshot_id` | `language`, `tier`, `size_bytes`, `content_hash` (SHA-256), `encoding`, `loc_total`, `loc_code`, `loc_comment`, `loc_blank`, `parse_status`, `is_test` |
| 4 | `nodes` (v1) | Every graph entity (`repository`, `directory`, `file`, `module`, `class`, `function`, `external`) | PK: `(snapshot_id, id)`; FK: `snapshot_id`, `(snapshot_id, file_id) -> files` | `kind`, `raw_kind`, `name`, `qualified_name`, `language`, `start_line..end_byte`, `signature`, `docstring`, `visibility`, `is_test`, `content_hash`, `tier`, `extractor_name`, `extractor_version`, `ordinal` |
| 5 | `edges` (v1 + v2 cols) | Structural/semantic relationships (`contains`, `imports`, `calls`, `inherits`, `implements`, `references`, `tests`) | PK: `(snapshot_id, id)`; FKs: `src/dst -> nodes`, `call_site_file_id -> files`; CHECK: `resolved => dst IS NOT NULL` | `src`, `dst`, `kind`, `status`, `provenance`, `call_site_file_id`, `call_site_start_line..end_byte`, `target_name`, `candidates_json`, `ordinal`, plus v2 `method`, `reason`, `candidate_count`, `provider` |
| 6 | `diagnostics` (v1) | Non-fatal ingestion/parse/resolve warnings & skips | PK: `(snapshot_id, id)`; FK: `snapshot_id` | `file_path`, `stage`, `severity`, `reason_code`, `message` |
| 7 | `run_reports` (v1) | Machine-readable performance & coverage audit per run | PK: `run_id`; FK: `snapshot_id` | `total_wall_ms`, `stage_timings_json`, `peak_rss_bytes`, `coverage_ratio`, `files_per_sec`, `kloc_per_sec`, `db_size_bytes`, `environment_json`, `random_seed`, `graph_hash` |
| 8 | `edge_resolutions` (v2) | Stores per-provider (`native`, `naive_name`, `pycg`) resolution outcomes cleanly | PK: `(snapshot_id, edge_id, provider)`; FKs: `edge_id -> edges`, `dst -> nodes` | `provider`, `dst`, `status`, `method`, `reason`, `candidate_count`, `candidates_json`, `rank_json`, `confidence` |
| 9 | `function_metrics` (v2) | Structural & complexity metrics per `FUNCTION` node | PK: `(snapshot_id, node_id)`; FK: `node_id -> nodes` | `cyclomatic`, `max_nesting`, `branch_count`, `return_count`, `param_count`, `loc_code`, `loc_comment`, `call_count`, `decision_points_json` |
| 10 | `retrieval_caches` (v3) | Registry linking snapshots to external lexical/dense cache files | PK: `(snapshot_id, cache_kind, tokenizer_hash, model_id)`; FK: `snapshot_id` | `cache_kind`, `tokenizer_hash`, `model_id`, `cache_path`, `doc_count`, `created_at` |
| 11 | `edge_views` (v3) | Metadata for derived read-only `degraded` / `shuffled` SQLite views | PK: `(snapshot_id, view_name)`; FK: `snapshot_id` | `view_name`, `view_kind`, `params_json`, `edge_count`, `created_at` |
| 12 | `feature_runs` (v3) | Tracks extracted ranking feature datasets (`FEATURE_VERSION`) | PK: `run_id`; FK: `snapshot_id` | `edge_view`, `feature_version`, `query_count`, `row_count`, `output_path`, `manifest_hash` |

**Indexes on `repolens.db` (14 indexes):**
- `idx_files_lang_status(snapshot_id, language, parse_status)`
- `idx_nodes_kind`, `idx_nodes_name`, `idx_nodes_qname`, `idx_nodes_file`
- `idx_edges_src`, `idx_edges_dst`, `idx_edges_kind_status`
- `idx_diagnostics_reason`
- `idx_edge_resolutions_provider`, `idx_edge_resolutions_method`
- `idx_function_metrics_cyc(snapshot_id, cyclomatic DESC)`
- `idx_edge_views_snapshot`, `idx_feature_runs_snapshot`

**Important In-Memory vs. Persistent Distinction:**
While `repolens.db` stores nodes, edges, and resolutions durably in relational tables, RepoLens does **not** run recursive SQL graph CTEs on every request. Instead, `SQLiteStore.load_graph()` materializes `GraphIR` in Python memory (and `ui/server.py` retains it per `(project_id, edge_view)` in `_ProjectCacheEntry`), while `FunctionGraphAdj` builds compact bidirectional adjacency dictionaries (`out_edges`, `in_edges`, `undir_adj`, `file_adj`) for fast PageRank and multi-hop BFS.

---

### 9.2 User Progress, Caches & Saved Chats: `learn.db` (`LEARN_SCHEMA_VERSION = 2`)

Managed by `LearnStore` (`src/repolens/learn/store.py`) with `threading.RLock()` and WAL mode. Because `repolens.db` is immutable per snapshot, `learn.db` lives alongside it in the project directory and preserves user state across snapshot updates (`ensure_cache_epoch(graph_hash, content_hash)` invalidates computed caches automatically when the repo hash changes while keeping user progress intact):

| # | Table | Purpose | Key Columns (All Lookup via PK) |
|---|---|---|---|
| 1 | `learn_migrations` | Tracks Learn DB schema version (`2`) | `version` (PK), `applied_at` |
| 2 | `explanations_cache` | Epoch-keyed cache for overview/architecture/function lessons | `cache_key` (PK), `graph_hash`, `content_hash`, `kind`, `target`, `payload_json`, `created_at` |
| 3 | `findings_cache` | Epoch-keyed static rule findings cache | `cache_key` (PK), `graph_hash`, `content_hash`, `payload_json`, `created_at` |
| 4 | `finding_status` | Persisted triage status per finding fingerprint | `fingerprint` (PK), `status` (`open`/`ignored`/`fixed`/`reviewed`), `note`, `updated_at` |
| 5 | `studied_items` | Completed lesson items | `item_key` (PK), `item_kind`, `label`, `studied_at` |
| 6 | `quiz_progress` | Leitner spaced-repetition state per question | `question_key` (PK), `topic`, `box` (`1..5`), `next_due_session`, `correct_count`, `attempt_count`, `last_answered_at` |
| 7 | `quiz_sessions` | Seeded quiz attempt records | `session_id` (PK), `seed`, `created_at`, `payload_json` |
| 8 | `user_explanations` | Saved Explain-It-Back prose & term overlap | `target_key` (PK), `explanation_text`, `checklist_checked_json`, `overlap_terms_json`, `updated_at` |
| 9 | `user_notes` | User notes per symbol/file | `note_key` (PK), `note_text`, `updated_at` |
| 10 | `meta_state` | Session counter & current `(last_graph_hash, last_content_hash)` | `k` (PK), `v` |
| 11 | `chat_sessions` | Saved Contextual Q&A threads (last 40 messages/chat) | `chat_id` (PK), `title`, `messages_json`, `updated_at` |

### 9.3 Incremental Parse Cache: `cache.db` (`ParseCache`)

Stores serialized `ExtractedFacts` per `(repo_rel_path, content_hash, extractor_name, extractor_version, query_hash, schema_version)` in `parse_cache(cache_key TEXT PRIMARY KEY, ..., facts_json, updated_at)`. Any file edit alters `content_hash`; any grammar `.scm` edit alters `query_hash`, guaranteeing stale AST facts are never served.

---
## 10. Algorithms, Data Structures & Computer Science Concepts

### 10.1 Concrete Syntax Tree (CST) Parsing & Hierarchical Span Matching
- **Definition & Intuition:** Tree-sitter builds a lossless Concrete Syntax Tree where every token and construct has exact `[start_byte, end_byte)` and `(line, col)` coordinates, recovering gracefully inside `ERROR` subtrees.
- **Why RepoLens needs it:** Enables language-agnostic extraction of functions, classes, calls, inheritance, imports, parameters, and complexity without compiling target code.
- **Implementation (`adapters/*.py`, `ts_utils.py`):** Compiles `.scm` S-expression queries per language (`QueryCursor(query).matches()`), collects definition nodes sorted by `(start_byte, -end_byte)`, and determines enclosing classes/methods to assign hierarchical `qualified_name`s (e.g., `pkg.mod.Class.method`). C/C++ retries parsing after `neutralise_macros_preserve_offsets()` replaces macro tokens with spaces of **identical byte length** so source spans never drift.
- **Complexity:** $O(B_{\text{file}})$ parse + $O(N_{\text{file}})$ query traversal; worst-case $O(S(S + K))$ scope matching per file (`S` symbols, `K` calls).
- **Limitation:** Pure CST syntax without type-checker inference leaves polymorphic dispatch and dynamic reflection ambiguous unless resolved via bindings/CHA.

### 10.2 Deterministic Identity Hashing (`SHA-256`) & Graph Fingerprint
- **Definition & Intuition:** Assigning canonical, OS-independent string IDs derived purely from structural identity rather than random UUIDs or insertion order.
- **Why RepoLens needs it:** Guarantees identical inputs produce byte-identical SQLite `graph_hash`es across Windows/Linux/CI runs and isolates `make_edge_id` from Phase-2 resolution status changes.
- **Implementation (`graph/ids.py`):** Length-prefixed UTF-8 SHA-256 truncated to 32 hex chars (`_sha256_parts`) for `file_id`, `node_id`, `edge_id`; full 64-char SHA-256 (`compute_graph_hash`) over sorted canonical JSON of all nodes and edges.
- **Pseudocode:**
```text
function make_edge_id(snapshot_id, src, kind, line, col, target_name):
    return sha256_32(snapshot_id, "edge", kind, src, line, col, target_name)

function compute_graph_hash(nodes, edges):
    sort nodes by id; sort edges by id
    payload = serialize_compact_json(canonical_fields(nodes), canonical_fields(edges))
    return sha256_64(payload)
```
- **Complexity:** $O(V \log V + E \log E)$ time and $O(V + E)$ space.

### 10.3 C3 Linearization MRO & Class Hierarchy Analysis (CHA)
- **Definition & Intuition:** MRO determines exact method lookup order across multiple-inheritance hierarchies; CHA computes transitive subtypes $S^*(C)$ of a base class or interface to resolve polymorphic `obj.method()` calls.
- **Why RepoLens needs it:** Without MRO/CHA, calling `self.save()` inside a mixin or calling `.read()` on an interface fails to connect callers to concrete implementations.
- **Implementation (`resolve/symbol_table.py`, `native_provider.py`):** Computes Python MRO via `_c3_mro` (falling back to `_dfs_mro` on cycles/other languages); computes subtypes via BFS over `reverse_inherits` (`get_subtypes()`) and matches Go interfaces structurally via method signature subsets `(name, param_count)`.
- **Complexity:** MRO per class hierarchy is $O(|H|^2)$ in ancestor chain size (`|H|` usually $< 10$); CHA BFS is $O(|V_{\text{class}}| + |E_{\text{inh}}|)$.
- **Limitation:** Does not evaluate runtime monkey-patching or dynamic metaclass `__getattr__`.

### 10.4 Bidirectional Adjacency Graph & $k$-Hop BFS Traversal
- **Definition & Intuition:** Representing directed relationships `Edges` in in-memory hash maps `fwd[src] -> set(dst)` and transpose `rev[dst] -> set(src)` for microsecond reachability queries.
- **Why RepoLens needs it:** Powers Change Impact Analysis (`analyze_target_blast_radius`, `compute_fragile_files`), Dependency Neighbourhood SVG rendering (`/neighbourhood`), Git diff propagation, and ranking graph features (`G1–G14`).
- **Implementation (`learn/impact.py` `_bfs_hops`, `retrieve/systems.py`, `evidence/paths.py`):**
```text
function bfs_hops(start_node, rev_adj, max_hops):
    visited_hop = {}
    queue = deque([(start_node, 0)])
    while queue not empty:
        cur, dist = queue.popleft()
        if dist >= max_hops: continue
        for neighbor in sorted(rev_adj[cur]):
            if neighbor == start_node or neighbor in visited_hop: continue
            visited_hop[neighbor] = dist + 1
            queue.append((neighbor, dist + 1))
    return visited_hop
```
- **Complexity:** $O(V_k + E_k)$ visited within $k$ hops ($k \le 5$). Uncached per-file `compute_fragile_files` runs $F_{\text{non-test}}$ bounded BFS traversals ($O(F \cdot (V_k + E_k))$).

### 10.5 Kahn's Topological Sort with Deterministic Cycle Breaking
- **Definition & Intuition:** Linear ordering of a Directed Acyclic Graph (DAG) such that if module $A$ depends on utility module $B$ ($A \to B$), dependency $B$ appears **before** consumer $A$.
- **Why RepoLens needs it:** Orders Repository Documentation Explorer reading sequence (`Dependency-Based Ordering`) so foundational utilities are studied before orchestrators.
- **Implementation (`comprehend/wiki.py` `compute_module_topo_order`):**
```text
remaining = {m: set(dependencies_of[m]) for m in modules}
order = []
while remaining not empty:
    ready = sorted(m for m, deps in remaining.items() if not deps)
    if ready:
        pick = ready[0]                  # zero unresolved deps, lexicographically smallest
    else:
        pick = min(sorted(remaining), key=lambda m: (len(remaining[m]), m))  # cycle breaker
    order.append(pick)
    remove pick from remaining and from every remaining[x] set
return order
```
- **Complexity:** $O(M^2 + |E_{\text{mod}}|)$ with module count $M \ll F$ (typically $4..90$ coalesced modules, finishing in $< 5$ ms).
- **Limitation:** Real codebases contain import cycles; broken cycle edges lose strict prerequisite guarantee on that pair.

### 10.6 Tarjan's Strongly Connected Components (SCC)
- **Definition & Intuition:** Finds maximal subgraphs where every node is mutually reachable from every other node in linear $O(V + E)$ time via single DFS low-link numbering.
- **Why RepoLens needs it:** Surfaces circular dependency clusters in the Architecture diagram (`kind="cycles"`, `learn/architecture.py`).
- **Complexity:** $O(V + E)$ time and $O(V)$ stack/map space.

### 10.7 Code-Aware Inverted Index & Fielded BM25F (`retrieve/tokenizer.py`, `bm25.py`)
- **Definition & Intuition:** Splitting code tokens along boundaries (`getUserById` -> `get`, `user`, `id`, plus `__exact_getuserbyid`), indexing posting lists separately across 4 fields (`identifier`, `docstring`, `filepath`, `body`), and weighting field importance before length normalization.
- **Why RepoLens needs it:** Enables matching exact API names alongside natural-language concepts in milliseconds without external search clusters.
- **Complexity:** Index construction is $O(\sum_{d} |d|)$ time & space; query scoring is $O(\sum_{t \in Q} \text{df}(t) + M \log M)$ over matched docs $M$.

### 10.8 Personalized PageRank via Sparse Power Iteration (`retrieve/systems.py`)
- **Definition & Intuition:** Simulates a random walker on the call/import graph restarting at seed search hits with probability $1 - \alpha$ ($\alpha = 0.85$), propagating relevance from query-matching functions to architecturally central neighbors and callers.
- **Why RepoLens needs it:** Connects textually brief callers/hubs to conceptual queries (`B4` function PPR and `B4A` file PPR).
- **Implementation (`_run_power_ppr`):** Runs up to $40$ sparse power iterations until $\|r^{(t+1)} - r^{(t)}\|_1 < 10^{-7}$, redistributing dangling mass $D = \sum_{\text{deg}=0} r_i$ according to personalization $p$ and pruning zero mass ($r_u \le 10^{-12}$).
- **Complexity:** $O(T \cdot (D + |E_{\text{undir}}|))$, $T \le 40$.

### 10.9 Weighted Reciprocal Rank Fusion (RRF) (`ask/hybrid_rag.py`)
- **Definition & Intuition:** Combines heterogeneous rankings (`B0`, `B2`, `B3`, optional `B5`) strictly by rank position rather than raw incomparable score scales.
- **Complexity:** $O(\sum_{s} |\text{hits}_s| + M \log M)$.

### 10.10 Leitner Spaced Repetition (`learn/store.py`)
- **Definition & Intuition:** Flashcard/quiz scheduling across 5 confidence boxes (`{1: 1, 2: 2, 3: 4, 4: 7, 5: 14}` sessions). Correct answers promote the item (`min(5, box + 1)`); misses reset to Box `1`.
- **Limitation:** See Section 19 (`quiz/engine.py` key mismatch on reload currently defaults adaptive sort back to box `1` even though `learn.db` updates box correctly).

### 10.11 Dynamic Programming Levenshtein & Token Shingle Jaccard
- **Levenshtein (`features/lexical.py`):** Classic 2-row DP edit distance ($O(|a| \cdot |b|)$ time, $O(\min(|a|, |b|))$ space, capped at `96` chars) powering fuzzy identifier similarity `L8`.
- **Token Shingle Jaccard (`rules/engine.py` `duplicate_functions`):** Converts functions $\ge 25$ tokens into sets of overlapping 5-token shingles ($S_5$) and flags near-clones exceeding Jaccard threshold; worst-case pairwise comparison is $O(F^2)$.

---

## 11. Detailed Mathematics & Scoring Equations

Every equation below is transcribed directly from the Python implementation.

### 11.1 Fielded BM25F Score (`B2`, `src/repolens/retrieve/bm25.py`)

For query terms $t \in Q$ with query count $\text{qtf}(t)$, candidate document $d$, and fields $f \in \{\text{identifier}, \text{docstring}, \text{filepath}, \text{body}\}$ with weights $w_f \in \{3.0, 2.0, 1.5, 1.0\}$, $k_1 = 1.2$, $b_f = 0.75$:

$$\text{norm\_tf}_f(t, d) = \frac{\text{tf}_f(t, d)}{1 - b_f + b_f \cdot \frac{\text{dl}_f(d)}{\text{avgdl}_f}}$$

$$\tilde{\text{tf}}(t, d) = \sum_{f} w_f \cdot \text{norm\_tf}_f(t, d)$$

$$\text{idf}(t) = \ln\left(\frac{N - \text{df}(t) + 0.5}{\text{df}(t) + 0.5} + 1\right), \quad w_q(t) = \begin{cases} 1 + \ln(1 + (\text{qtf}(t) - 1)), & \text{qtf}(t) > 1 \\ 1, & \text{otherwise} \end{cases}$$

$$\text{BM25F}(Q, d) = \sum_{t \in Q} \text{idf}(t) \cdot w_q(t) \cdot \frac{\tilde{\text{tf}}(t, d)}{k_1 + \tilde{\text{tf}}(t, d)}$$

**Numerical Example:** Suppose $N = 100$, $\text{df}(\text{"verify"}) = 4$, single query term ($w_q = 1$), $\text{avgdl}_{\text{id}} = 6$, $\text{dl}_{\text{id}}(d) = 6$, and `"verify"` appears once in identifier (`tf = 1`, `w_id = 3.0`):
- $\text{norm\_tf}_{\text{id}} = \frac{1}{0.25 + 0.75(6/6)} = 1.0$, $\tilde{\text{tf}} = 3.0 \times 1.0 = 3.0$.
- $\text{idf} = \ln\left(\frac{100 - 4 + 0.5}{4 + 0.5} + 1\right) = \ln(22.444) \approx 3.111$.
- $\text{BM25F} = 3.111 \times \frac{3.0}{1.2 + 3.0} \approx \mathbf{2.222}$. Matching only once in `body` ($w_{\text{body}} = 1.0$) yields $3.111 \times \frac{1.0}{2.2} \approx 1.414$, cleanly prioritizing symbol names over body prose.

### 11.2 1-Hop Graph Boost (`B3`, `src/repolens/retrieve/systems.py`)

With $\hat{s}_{B2}(u) = \text{BM25F}(u) / \max_{x} \text{BM25F}(x)$ over top-$100$ seeds $S$ and $\lambda = 0.25$ (edge weights: `CALLS=1.0`, `INHERITS/IMPLEMENTS=0.8`, `IMPORTS=0.5`, `REFERENCES=0.4`, `TESTS=0.2`):

$$\text{score}_{B3}(v) = \hat{s}_{B2}(v) + 0.25 \cdot \frac{\sum_{u \in S \cap N(v)} w_{uv} \cdot \hat{s}_{B2}(u)}{\sum_{u \in S \cap N(v)} w_{uv}}$$

**Example:** If `handle_login` has zero BM25F score ($\hat{s}_{B2}=0$) but calls `verify_token` ($\hat{s}_{B2}=0.80$, $w=1.0$) and `auth_error` ($\hat{s}_{B2}=0.40$, $w=1.0$), then $\text{boost} = \frac{0.80 + 0.40}{2.0} = 0.60$, giving $\text{score}_{B3} = 0 + 0.25(0.60) = \mathbf{0.15}$.

### 11.3 Personalized PageRank (`B4` & `B4A`, `src/repolens/retrieve/systems.py`)

With damping $\alpha = 0.85$, mix weight $\beta = 0.35$, personalization vector $p$ normalized over top-$20$ `norm_b2` seeds, and weighted degree $\text{deg}(u) = \sum_{v \in N(u)} w_{uv}$:

$$r^{(t+1)}_i = (1 - \alpha + \alpha D^{(t)}) p_i + \sum_{u : i \in N(u)} \alpha \, r^{(t)}_u \, \frac{w_{ui}}{\text{deg}(u)}, \quad D^{(t)} = \sum_{u : \text{deg}(u) = 0} r^{(t)}_u$$

$$\text{score}_{B4}(i) = (1 - 0.35)\,\hat{s}_{B2}(i) + 0.35\,\frac{r_i}{\max_j r_j}$$

*(Note: `B4A` aggregates top-20 `norm_b2` seeds per file to compute cross-file PPR and projects file scores back onto functions.)*

### 11.4 Weighted Reciprocal Rank Fusion (`hybrid_search`, `src/repolens/ask/hybrid_rag.py`)

With $k = 40.0$ and 1-based channel ranks $r_s(d)$ within top `max(50, 5*top_k)`:

$$\text{RRF}(d) = \frac{1.35}{40 + r_{B0}(d)} \mathbf{1}_{B0} + \frac{1.00}{40 + r_{B2}(d)} \mathbf{1}_{B2} + \frac{1.15}{40 + r_{B3}(d)} \mathbf{1}_{B3} + \frac{1.10}{40 + r_{B5}(d)} \mathbf{1}_{B5}$$

**Numerical Example:** A function ranking `#1` in `B0` Exact, `#2` in `B2` BM25F, and `#1` in `B3` 1-Hop Graph (`B5` off) scores:
$$\frac{1.35}{41} + \frac{1.00}{42} + \frac{1.15}{41} \approx 0.03293 + 0.02381 + 0.02805 = \mathbf{0.08479}$$

### 11.5 Cyclomatic Complexity (`metrics/complexity.py`) & High-Risk File Score (`impact.py`)

- **McCabe Cyclomatic Complexity:** $M(fn) = 1 + \sum \text{decision\_points}(fn)$ over AST branch/ternary/boolean/comprehension nodes (stopping at nested function/lambda boundaries and excluding `default` switch arms).
- **High-Risk ("Fragility") File Heuristic** (`compute_fragile_files`, `src/repolens/learn/impact.py:128-137`):

$$\text{RiskScore}(f) = 3.0\,|\text{dir\_all}| + 1.25\,|\text{trans}_k| + \min\!\left(15.0,\; 0.5 \cdot \text{max\_ccn}\right) + \begin{cases} 2.5, & |\text{dir\_all}| > 0 \land |\text{tests}| = 0 \\ 0, & \text{otherwise} \end{cases}$$

Risk tiers: **`high`** if $|\text{trans}_k| \ge 5 \lor |\text{dir\_all}| \ge 4 \lor \text{score} \ge 18.0$; **`medium`** if $|\text{dir\_all}| \ge 2 \lor \text{score} \ge 7.0$; else **`low`**.
**Example:** A utility imported by `3` direct files, reaching `6` files within 4 hops, max CCN `16`, and `0` covering tests scores $3(3) + 1.25(6) + \min(15, 8) + 2.5 = 9 + 7.5 + 8 + 2.5 = \mathbf{27.0}$ -> Tier **`high`**. *(Heuristic weights rather than ML-calibrated probabilities; high fan-in dominates intentionally.)*

### 11.6 Rules Priority Score (`rules/engine.py`) & Evaluation Metrics (`hybrid_rag.py`, `eval/retrieval/metrics.py`)

- **Rule Finding Priority:** $P = w_{\text{sev}} \cdot w_{\text{conf}} + \min(30.0,\, 3.0 \cdot |\text{callers}|)$, where $w_{\text{sev}} \in \{\text{critical}:100,\, \text{major}:50,\, \text{minor}:20,\, \text{info}:5\}$ and $w_{\text{conf}} \in \{\text{high}:1.0,\, \text{medium}:0.7,\, \text{low}:0.4\}$.
- **In-App Retrieval Evaluator Metrics (`evaluate_retrieval_systems`):**
  - $\text{Hit}@K = \frac{1}{|C|}\sum_{q \in C} \mathbf{1}[1 \le \text{rank}(q) \le K]$
  - $\text{MRR} = \frac{1}{|C|}\sum_{q \in C} \frac{1}{\text{rank}(q)}$ (0 if unfound in top-$K$)
- **Formal nDCG@K (`eval/retrieval/metrics.py`):** $\text{DCG}@K = \sum_{i=1}^K \frac{2^{\text{rel}_i} - 1}{\log_2(i + 1)}$, $\text{nDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$.

---

## 12. REST API & Frontend–Backend Communication

### 12.1 Complete API Route Inventory (`src/repolens/ui/server.py` — 84 Endpoints)

#### Public Pages, Navigation & System Health

| Endpoint | Method | Purpose | Inputs | Outputs | Handler (`server.py`) |
|---|---|---|---|---|---|
| `/` | `GET` | Marketing website | None | HTML (`website.html` + injected CSRF/config) | `ui_website_home` |
| `/app` | `GET` | Studio SPA | Deep-link `?project=&tab=&file=&line=&demo=` | HTML (`index.html`) | `ui_studio_app` |
| `/studio` | `GET` | Canonical alias | Query string | HTTP `307` redirect to `/app` | `ui_studio_redirect` |
| `/docs` | `GET` | Technical Documentation Hub | None | HTML (`docs.html`) | `ui_docs_hub` |
| `/github` | `GET` | Repo link or offline notice | None | HTTP `302` redirect or Offline HTML (`200`) | `ui_github_link` |
| `/static/{asset:path}` | `GET` | Static CSS/JS/SVG assets | Asset path | Static file (`403`/`404` on traversal) | `ui_static` |
| `/api/v1/health` (`/api/health`) | `GET` | Runtime health & capabilities | None | JSON (`status`, `offline`, `operating_mode`, `dense_available`, `active_project_id`, stats) | `api_health` |
| `/api/v1/intake/config` | `GET` | Intake limits & ignore rules | None | `skip_*`, `limits`, `offline` | `api_intake_config` |

#### Projects Registry & Multi-Source Intake (`/api/v1/projects*`, `/api/v1/intake*`, `/api/v1/jobs*`)

| Endpoint | Method | Purpose | Inputs | Outputs | Handler |
|---|---|---|---|---|---|
| `/api/v1/projects` | `GET` | List indexed projects | None | `{projects, active_project_id, total_disk_bytes}` | `api_list_projects` |
| `/api/v1/projects/demo` | `POST` | Launch/reuse bundled demo | `?sync=false` | `{project, job}` or `{reused, project}` | `api_demo_project` |
| `/api/v1/projects/{id}/open` | `POST` | Activate project & warm cache | Path `id` | `{project}` | `api_open_project` |
| `/api/v1/projects/{id}` | `PATCH` | Rename project | Body `{name}` | `{project}` | `api_rename_project` |
| `/api/v1/projects/{id}` | `DELETE` | Delete managed project | Path `id` | `{deleted}` (`409` if job active) | `api_delete_project` |
| `/api/v1/projects/clear` | `POST` | Clear all managed projects | None | `{cleared}` | `api_clear_projects` |
| `/api/v1/projects/{id}/reindex` | `POST` | Trigger background re-index | Path `id` | `{project, job}` | `api_reindex_project` |
| `/api/v1/intake/upload/begin` | `POST` | Begin multi-batch upload | `{project_name?, max_files?, max_bytes?}` | `{upload_id, project_name, limits}` | `api_upload_begin` |
| `/api/v1/intake/upload/batch` | `POST` | Upload file batch chunk | Multipart (`upload_id`, `rel_paths[]`, `files[]`) | Batch count & byte totals | `api_upload_batch` |
| `/api/v1/intake/upload/finish` | `POST` | Finalize upload & index | `{upload_id, project_name?}` | `{project, job}` | `api_upload_finish` |
| `/api/v1/intake/upload/cancel` | `POST` | Cancel staged upload | `{upload_id}` | `{upload_id, cancelled}` | `api_upload_cancel` |
| `/api/v1/intake/upload/zip` | `POST` | Upload & safely unzip repo | Multipart (`zip`, `project_name?`) | `{project, job, extract}` | `api_upload_zip` |
| `/api/v1/intake/local/pick` | `POST` | Native OS folder chooser | None | `{status, path?\|reason?}` | `api_local_pick` |
| `/api/v1/intake/local/scan` | `POST` | Dry-scan local path | `{path}` | `files`, `bytes`, `languages`, `requires_confirmation` | `api_local_scan` |
| `/api/v1/intake/local/open` | `POST` | Index local folder/file | `{path, confirmed?, name?}` | `{project, job, scan}` | `api_local_open` |
| `/api/v1/intake/github/status` | `GET` | Check GitHub session state | Session cookie/header | `{offline, signed_in, user_login}` | `api_github_status` |
| `/api/v1/intake/github/token` | `POST` | Store in-memory PAT (`HttpOnly`) | `{token}` | `{signed_in, user_login, session_id}` | `api_github_set_token` |
| `/api/v1/intake/github/token` (`.../signout`) | `DELETE` / `POST` | Clear PAT session | Session cookie | `{signed_in: false, user_login}` | `api_github_signout` |
| `/api/v1/intake/github/repos` | `GET` | List accessible user repos | `?q=&page=&per_page=` | GitHub repo list | `api_github_repos` |
| `/api/v1/intake/github/inspect` | `POST` | Inspect GitHub URL & refs | `{url}` | `{owner, repo, branches, tags, default_branch}` | `api_github_inspect` |
| `/api/v1/intake/github/tree` | `POST` | Preview repo file tree | `{owner, repo, ref}` | `{entries, truncated}` | `api_github_tree` |
| `/api/v1/intake/github/import` | `POST` | Clone/zipball & index GitHub repo | `{url, ref?, subpath?, use_system_credentials?}` | `{project, job}` | `api_github_import` |
| `/api/v1/jobs/{job_id}` | `GET` | Poll background job state | Path `job_id` | `{stage, percent, logs, counters, finished, project}` | `api_job_status` |
| `/api/v1/jobs/{job_id}/cancel` | `POST` | Cancel active indexing job | Path `job_id` | `{job, ...}` | `api_job_cancel` |

#### Code Exploration, Q&A, Search, Impact & Documentation (`/api/v1/projects/{id}/*`, legacy `/api/*`)

| Endpoint | Method | Purpose | Key Inputs | Key Outputs |
|---|---|---|---|---|
| `/api/v1/projects/{id}/ask` (+ `/api/v1/ask`) | `POST` | Deterministic AST Q&A + coreference | `{question, edge_view?, system?, selected_node_id?, history?}` | `{answer_summary, results, caveats, follow_up_chips, followup_note?}` |
| `/api/v1/projects/{id}/ask/synthesize` | `POST` | Mode 3 Ollama summary / NDJSON stream | `{question, stream?, model?, temperature?, history?}` | NDJSON `{type:"deterministic"\|"token"}` or `{deterministic, synthesis}` |
| `/api/v1/projects/{id}/examples` | `GET` | Suggested repo-grounded queries | `?edge_view=` | `{project_id, examples}` |
| `/api/v1/projects/{id}/history` & `.../history/toggle` | `GET`/`POST` | In-memory query history | `{enabled}` | `{enabled, items}` |
| `/api/v1/projects/{id}/chats` & `.../chats/{cid}` | `GET`/`POST`/`DELETE` | Persistent multi-turn chat sessions (`learn.db`) | `{chat_id?, title?, messages?}` | `{chats}` / `{chat_id, title, messages}` |
| `/api/v1/projects/{id}/stats` (`/api/stats`) | `GET` | Repository overview metrics | `?edge_view=` | `{project, edge_view, card}` |
| `/api/v1/projects/{id}/tree` (`/api/tree`) | `GET` | File & symbol explorer tree | `?edge_view=` | `{project_id, root_name, files[]}` |
| `/api/v1/projects/{id}/search` (`/api/search`) | `GET` | Single-system symbol search | `?q=&system=&top_k=&evidence=` | `{wall_ms, hits[]}` |
| `/api/v1/projects/{id}/search/hybrid` | `POST` | Hybrid RRF search + metadata filters | `{query, system, top_k, filters}` | `{system_used, latency_ms, hits[{match_explain}]}` |
| `/api/v1/projects/{id}/retrieval/evaluate` | `POST` | Evaluate B0..B4A..hybrid on repo queries | `{cases?, top_k=5}` | `{cases_count, systems[{hit_rate_at_k, mrr, latency_ms}]}` |
| `/api/v1/projects/{id}/bundle` (`/api/bundle`) | `GET` | Evidence path bundle (`<=3` hops) | `?q=&doc_id=&system=` | `{bundle, markdown}` |
| `/api/v1/projects/{id}/card` (`/api/card`) | `GET` | 5-level comprehension card | `?level=&target=&edge_view=` | `{card, markdown}` |
| `/api/v1/projects/{id}/neighbourhood` (`/api/neighbourhood`) | `GET` | Subgraph around node (`depth 1..3`) | `?node_id=&depth=&kinds=&statuses=` | `{nodes[], edges[], truncated}` |
| `/api/v1/projects/{id}/source` (`/api/source`) | `GET` | Path-contained source reader | `?file=&start_line=&end_line=` | `{lines[], total_lines, partial_warning}` |
| `/api/v1/projects/{id}/impact` | `GET` | High-risk files, blast radius, git diff | `?target=&git_diff=&staged=&max_hops=&top=` | `{fragile, target_blast_radius?, git_impact?}` |
| `/api/v1/projects/{id}/diff` | `GET` | Signature diff & outdated doc scan | `?max_hops=&exclude_noise=` | `{stale, modified_files, component_changes, stale_pages}` |
| `/api/v1/projects/{id}/staleness` | `GET` | Lightweight disk SHA-256 staleness check | `?edge_view=` | `{stale, modified_files, missing_files}` |
| `/api/v1/projects/{id}/wiki/tree` | `GET` | Documentation Explorer catalog | `?exclude_noise=` | `{modules_count, nodes, topo_order}` |
| `/api/v1/projects/{id}/wiki/page` | `GET` | Load Markdown + TOC + SVGs for page | `?page=&exclude_noise=` | `{page, markdown, toc, svgs, source_refs, prev_page, next_page}` |
| `/api/v1/projects/{id}/wiki` & `.../wiki/download` | `POST`/`GET` | Export offline HTML / TechDocs / JSON | `?format=html\|overview\|json` | Export paths or file download |
| `/api/v1/projects/{id}/docs/generate` | `POST` | Documentation Generator (5 templates) | `{doc_type, target, include_diagrams?, polish_with_llm?}` | `{markdown, toc, source_refs, extra}` |

#### Learning, Health Rules, Quiz, Interview & Model Configuration

| Endpoint Prefix / Path | Methods | Purpose | Key Handler(s) |
|---|---|---|---|
| `/api/v1/projects/{id}/learn/overview` & `/artifacts` | `GET` | Guided path, stack profile, progress, CI/build artifacts | `api_learn_overview`, `api_learn_artifacts` |
| `.../learn/lines`, `/function`, `/class`, `/file`, `/module` | `GET` | AST line/symbol/file/module educational lessons | `api_learn_lines`, `api_learn_function`, ... |
| `.../learn/architecture` & `/diagram` | `GET` | Stack, 7 layers, request flows, `layers\|flow\|classes\|cycles\|er` SVG+Mermaid | `api_learn_architecture`, `api_learn_diagram` |
| `.../learn/findings` & `/findings/{fp}/status` | `GET`/`POST` | 69 static rule findings + checklist + SARIF/MD + status triage | `api_learn_findings`, `api_learn_finding_status` |
| `.../learn/quiz` & `/quiz/answer` | `GET`/`POST` | 12-generator quiz + Leitner progress persistence | `api_learn_quiz`, `api_learn_quiz_answer` |
| `.../learn/interview` & `/explain-back` | `GET`/`POST` | Walkthroughs, 160-Q bank, deterministic keyword coverage | `api_learn_interview`, `api_learn_explain_back` |
| `.../learn/design` & `/glossary` | `GET` | Building blocks, scale drills, 70 concept notes, glossary | `api_learn_design`, `api_learn_glossary` |
| `.../learn/progress/{export\|import\|reset}` | `GET`/`POST` | Portable JSON backup (`5 MB` cap) / reset of `learn.db` state | `api_learn_progress_*` |
| `/api/v1/models/{status\|probe\|config\|test}` | `GET`/`POST` | Operating mode, retrieval matrix, Ollama `/api/tags` & `/api/generate` | `api_models_status`, `probe`, `config`, `test` |

### 12.2 Request–Response Cycle & Example Payload

**How Frontend Sends & Processes Calls (`apiFetch` in `app.js`):**
Every UI module (`app.js`, `studio.js`, `learn.js`) calls `apiFetch(url, opts)` with `credentials: "same-origin"`. On `POST`, `PATCH`, or `DELETE`, `apiFetch` reads `<meta name="repolens-csrf">` and attaches `X-RepoLens-CSRF: <token>`. `_SecurityASGIMiddleware` checks `Host`, `Origin`, remote token (if remote), CSRF header, and rate limit before dispatching. On `!resp.ok`, the frontend parses `detail.message || detail` and renders clean inline `.inline-error` cards or `#toast-banner` warnings.

**Example Hybrid Search Request & Response (`POST /api/v1/projects/{id}/search/hybrid`):**
```json
// Request
{
  "query": "verify token",
  "system": "hybrid",
  "top_k": 5,
  "filters": { "languages": ["python"], "exclude_tests": true, "exclude_noise": true }
}

// Response (HTTP 200)
{
  "system_used": "HYBRID_RRF",
  "returned": 1,
  "total_unfiltered": 10,
  "latency_ms": 1.31,
  "dense_enabled": false,
  "hits": [
    {
      "rank": 1,
      "score": 0.08479,
      "qualified_name": "python.auth.verify_token",
      "file": "python/auth.py",
      "start_line": 4,
      "end_line": 12,
      "language": "python",
      "match_explain": {
        "b0_exact_score": 30.0,
        "b2_bm25f_score": 4.182,
        "b3_graph_score": 0.914,
        "b4_ppr_score": 0.875,
        "b5_dense_score": null,
        "field_contributions": { "identifier": 3.42, "body": 0.762 },
        "matched_fields": ["identifier", "body"],
        "matched_terms": ["token", "verify"]
      }
    }
  ]
}
```

---

## 13. Deterministic Design, Offline-First Operation & Optional Local AI

### 13.1 Determinism & Reproducibility Mechanics
- **What deterministic means here:** Given identical repository file bytes and configuration, two runs on any machine produce identical node IDs, edge IDs, `graph_hash` (64-char SHA-256), `FEATURE_VERSION = "1.0.2"` matrices, and retrieval rankings.
- **How enforced in code:** Fixed sort orders (`sorted(os.scandir(...))`, `(kind, qualified_name, file_id, start_line)` node sorting, `(-round(score, 12), doc_id)` search tie-breaking), fixed seed (`DEFAULT_RANDOM_SEED = 42` / `20260101`), `deterministic=True` + `num_threads=1` on LightGBM. Verified by `tests/integration/test_determinism.py`.

### 13.2 Explicit Three Operating Modes & Air-Gap Enforcement

| Mode | Identifier | What Executes | External Network? | Availability When Offline/No AI |
|---|---|---|---|---|
| **Mode 1 (Default)** | `deterministic` | Tree-sitter AST, GraphIR, Q&A router (`ask/rules.yaml`), BM25F/Graph search, Wiki/Docs, Impact Analysis, 69 Health Rules, Learning/Quiz/Interview | None (`0` sockets) | **100% available** |
| **Mode 2** | `retrieval` | Hybrid Code Retrieval (`B0+B2+B3` RRF + optional locally cached `e5-small-v2` embeddings with `local_files_only=True`) + explainability inspector | None | **100% available** (dense `B5` gracefully disabled if HF weights aren't pre-cached locally) |
| **Mode 3 (Opt-In)** | `local_llm` | Sends deterministic AST answer/excerpts (`top 5`) to user's **localhost Ollama** (`127.0.0.1:11434/api/generate`) for narrative summarization | Loopback HTTP to `127.0.0.1:11434` only | Blocked cleanly (`403`) under `--offline`; falls back cleanly without losing deterministic evidence if daemon is off |

- **Network-dependent features honestly identified:** Only **GitHub URL cloning/listing** (`/api/v1/intake/github/*`) and **localhost Ollama probing/inference** (`/api/v1/models/{probe,test}`, `/ask/synthesize`, `polish_with_llm`) touch network sockets, and launching `repolens ui --offline` (`REPOLENS_OFFLINE=1`) disables all of them server-side (`HTTP 403` / `404`), verified by socket-blocking tests in `tests/unit/test_ui_intake_security.py`.
- **Trade-off vs. Probabilistic LLMs:** Deterministic analysis can never fabricate a nonexistent symbol or call edge, runs on CPU with sub-second latency, and repeats identically—at the cost that natural-language prose explanations in Mode 1 rely on structured AST summaries/templates rather than fluent conversational rewriting until Mode 3 is explicitly turned on.

---
## 14. Performance, Efficiency and Scalability of RepoLens

*(Mandatory Technical Chapter — Separating Source-Derived Big-O Bounds, Live Multi-Repository Benchmarks, and Historical 42-Repo Corpus Scaling Data)*

### 14.1 Stage-by-Stage Algorithmic Complexity

Let $F$ = discovered files, $B$ = total source bytes, $N$ = total AST nodes, $V$ = graph nodes, $E$ = graph edges, $D$ = retrieval docs (`FUNCTION`/`CLASS`), $Q$ = query terms, $|C| \le 300$ = candidate pool size, $S$ = symbols per file, $K$ = calls per file.

| Processing Stage | Time Complexity | Space Complexity | Driving Variables | Source Bottlenecks & Repeated Work Observed |
|---|---|---|---|---|
| **Ingest & Filter** (`discovery.py`, `ignore.py`) | $O(F \log F + \sum d_{\text{ignore}} \cdot F + B_{\text{small}})$ | $O(F + B_{\text{file}})$ | $F$, `.gitignore` depth, NTFS stat latency | `ignore.py:91-106` linearly checks every accumulated `PathSpec` on every visited path |
| **Tree-sitter Parse & Symbol Extraction** (`adapters/*.py`) | $O(B + N + F(S^2 + K S))$ | $O(N_{\text{file}})$ (streamed) | Code bytes $B$, macro retries (C/C++) | `ts_utils.py:51` instantiates a new `Parser` per file; `pipeline` + `bindings` + `complexity` parse each Tier-1 file **3×** (`3× ast.parse` for Python) |
| **Graph Construction** (`builder.py`) | $O(F \cdot d_{\text{path}} + V \log V + E \log E)$ | $O(V + E)$ | Nodes $V$, Edges $E$ | Canonical sorting for deterministic `graph_hash` |
| **Static Resolution** (`native_provider.py`) | $O(F_{\text{tier1}} \cdot B_{\text{file}} + E + |I_{\text{go}}| \cdot |S_{\text{go}}| + F_{\text{test}} \cdot V_{\text{func}})$ | $O(V + E)$ | Edges $E$, Go struct/iface count, test files | `bindings.py` re-reads bytes from disk; `_emit_structural_implements` recomputes `method_set(st.id)` inside $O(|I|\cdot|S|)$ loop; `_emit_test_edges` scans `funcs_by_id` per test file |
| **Complexity Metrics** (`complexity.py`) | $O(N + B_{\text{fn}})$ | $O(N_{\text{file}} + |V_{\text{func}}|)$ | Function count, AST size | Re-parses every file with Tree-sitter a 3rd time |
| **SQLite Persist & Read** (`sqlite_store.py`) | Write: $O((V + E) \log(V + E))$ (index updates)<br>Read: $O(V + E)$ | $O(V + E)$ | Rows in `nodes`, `edges`, `edge_resolutions` | `pipeline.py:289,315` opens `SQLiteStore` **twice** per indexing run (runs pragmas & WAL truncate twice) |
| **Search Index Build** (`RetrievalIndex.build`) | $O(\sum_{d \in D} |d|)$ | $O(D + T_{\text{vocab}} + P_{\text{postings}})$ | Function tokens | Cached to `{graph_hash}-{tok}.idx.pkl.gz` after first build |
| **Search Queries** (`B0`, `B2`, `B3`, `B4`, `Hybrid`) | `B0`: $O(D \cdot |Q| + B_{\text{miss}})$<br>`B2`: $O(\sum_{t \in Q} \text{df}(t) + M \log M)$<br>`B3`: $O(B2 + \sum_{u \in S_{100}} \deg(u))$<br>`B4`: $O(T_{\le 40} (D + E))$ | $O(D)$ per query (`B4`) or $O(M)$ | Posting list density, graph edges $E$ | `hybrid_search` invokes `B0, B2, B3, B4` sequentially |
| **Supervised Feature Extraction** (`features/`) | $O(\sum|\text{postings}| + |S_{10}|(D + E) + E)$ | $O(|C| \cdot 41 + D + E)$ | Vocab size, edges $E$, 3-hop paths | `_compute_tfidf_cosines` scans full field vocab per query; `proj_edges` rebuilt per query |
| **Change Impact (`impact.py`)** | `fragile`: $O(F_{\text{prod}}(V_f + E_f))$<br>`blast(k)`: $O(V_k + E_k)$ | $O(V + E)$ | Non-test files, hop depth $k \le 6$ | Uncached repeated BFS across every non-test file in `compute_fragile_files` |
| **Repo Docs (`wiki.py`, `docs_studio.py`)** | $O(V \log V + E + M^2)$ | $O(M + B_{\text{pages}})$ | Module count $M$, file count $F$ | Regenerates `build_project_card`, `infer_layers`, `analyze_artifacts` across endpoints unless cached |
| **Health Rules (`rules/engine.py`)** | $O(F_{\text{lines}} + F_{\text{func}}^2 + E \cdot V)$ | $O(V + F_{\text{tokens}})$ | Funcs $\ge 25$ tokens, edges | `duplicate_functions` $O(F^2)$ pairwise Jaccard; `import_cycles` $O(E \cdot V)$ linear `node` search |

---

### 14.2 Live Multi-Repository Empirical Benchmark Results (Freshly Measured)

- **Test Environment (Measured Live in This Session):**
  - **CPU:** 12th Gen Intel(R) Core(TM) i7-1255U (10 physical cores / 12 logical processors)
  - **RAM:** 15.73 GB | **OS:** Microsoft Windows 11 (`10.0.26300-SP0`) | **Runtime:** Python `3.13.3`, SQLite `3.49.1`
  - **Configuration:** `providers=("native",)`, `jobs="auto"`, un-distorted wall timings via `time.perf_counter()` (memory measured natively via Win32 `psapi.GetProcessMemoryInfo` without Python `tracemalloc` overhead).
  - **Search Queries Tested:** 5 queries averaged per system (`"token"`, `"request"`, `"parse"`, `"error"`, `"config"`).

#### Table A — Indexing Scale, DB Size, Cold vs. Warm Wall Time & Memory (`bench_results.json`)

| Repository (Scale Tier) | Files Seen / Parsed | Code LOC | Nodes / Func+Cls | Edges / Resolved | DB Size | Cold Wall (ms) | Warm Wall (ms) *(Hits)* | Peak RSS (MB) | Throughput (KLOC/s) |
|---|---|---|---|---|---|---|---|---|---|
| **`demo_repo`** *(Tiny)* | `5` / `5` | `63` | `26` / `11` | `41` / `31` | `192 KB` | `183.17` | `70.42` *(4 hits)* | `42.23` | `0.59` |
| **`pytest-dev`** *(Small)* | `85` / `83` | `7,792` | `1,171` / `1,005` | `4,119` / `2,799` | `4.88 MB` | `1,625.95` | `1,402.77` *(36 hits)* | `59.86` | `4.90` |
| **`rich`** *(Medium)* | `553` / `529` | `60,115` | `2,941` / `2,096` | `18,879` / `13,967` | `20.18 MB` | `9,659.25` | `7,740.26` *(212 hits)* | `111.99` | `6.29` |
| **`typer`** *(Large)* | `784` / `779` | `38,333` | `4,187` / `2,527` | `38,211` / `31,846` | `39.85 MB` | `21,493.68` | `18,914.95` *(645 hits)* | `207.48` | `1.80` |

#### Table B — Per-Stage Time Breakdown (Cold vs. Warm, ms)

| Repo | Stage: `ingest` (Cold / Warm) | `parse` (Cold / Warm) | `graph_build` (Cold / Warm) | `resolve` (Cold / Warm) | `metrics` (Cold / Warm) | `store_write` (Cold / Warm) |
|---|---|---|---|---|---|---|
| `demo_repo` | `11.9` / `3.3` | `13.3` / `5.9` | `2.2` / `2.0` | `6.8` / `7.8` | `14.4` / `1.7` | `54.4` / `23.8` |
| `pytest-dev` | `48.4` / `39.6` | `191.8` / **`28.5`** *(6.7×)* | `93.9` / `111.2` | `612.0` / `492.6` | `226.3` / `138.9` | `416.2` / `550.2` |
| `rich` | `927.2` / `280.6` | `2,443.3` / **`121.9`** *(20.0×)* | `438.7` / `1,171.8` | `2,790.6` / `3,498.0` | `772.6` / `765.2` | `2,187.3` / `1,824.9` |
| `typer` | `11,726.9` *(cold NTFS)* / `293.7` | `1,232.4` / **`116.6`** *(10.6×)* | `414.7` / `455.8` | `2,871.0` / `5,035.1` | `826.0` / `1,940.8` | `4,232.7` / `10,701.9` |

#### Table C — Live Query, Search, Impact, Docs & Diff Latency (ms)

| Repository | `DB Load` | `Idx Build` (`Docs`) | Avg Search `B0` / `B2` / `B3` / `B4` / `Hybrid` | `Eval (8 queries)` | `High-Risk` | `3-Hop Impact` *(Impacted)* | `Wiki + Overview` *(Mods)* | `README Doc` | `Diff+Stale` |
|---|---|---|---|---|---|---|---|---|---|
| `demo_repo` | `7.77` | `5.40` (`10`) | `1.04` / `0.91` / `1.29` / `3.33` / `1.31` | `100.5` | `0.13` | `0.03` (`0`) | `18.4` (`4`) | `4.7` | `0.79` |
| `pytest-dev` | `157.39` | `203.18` (`730`) | `16.64` / `13.95` / `15.48` / `25.82` / `14.66` | `1,337.7` | `3.33` | `3.14` (`23`) | `307.9` (`9`) | `360.8` | `32.86` |
| `rich` | `776.25` | `724.75` (`1,824`) | `64.34` / `50.91` / `58.93` / `98.77` / `53.62` | `6,057.4` | `70.96` | `34.92` (`164`) | `5,543.4` (`19`) | `3,101.5` | `58.92` |
| `typer` | `3,810.20` | `3,173.45` (`2,400`) | `164.45` / `153.13` / `157.99` / `279.71` / `153.32` | `10,760.1` | `71.75` | `47.46` (`498`) | `1,100.9` (`89`) | `862.9` | `81.87` |

**Critical Empirical Insights Revealed by the Telemetry:**
1. **`ParseCache` accelerates parsing 6.7×–20.0×, NOT total warm indexing:** On `rich`, parse dropped from `2.44 s -> 0.12 s` (`20.0×`), yet total warm time dropped only `20%` (`9.66 s -> 7.74 s`). Why? `index_codebase()` still re-executes **global resolution (`3.50 s`), AST complexity (`0.77 s`), and full SQLite rewrite (`1.82 s`)** from scratch even with zero modified files!
2. **Graph & edge density drives SQLite and load latency more than raw file count:** `typer` (`38 KLOC`, `38,211` edges, `39.9 MB` DB) took `2.1×` longer to index (`21.5 s`) and `4.9×` longer to load (`3.81 s`) than `rich` (`60 KLOC`, `18,879` edges, `20.2 MB` DB).
3. **Interactive UI latency stays fast once cached in RAM:** 3-hop Change Impact Analysis (`47.46 ms` across `498` affected files on `typer`), High-Risk Files (`71.8 ms`), and Workspace Diff/Stale Docs (`81.9 ms`) all execute under `100 ms`.
4. **Measurement Instrumentation Pitfall Verified:** An initial run with Python `tracemalloc.start()` distorted `pytest-dev` cold time from `1.63 s` to `13.80 s` (`8.5×` distortion!) and `rich` from `9.66 s` to `46.65 s` (`4.8×`), demonstrating why production timings must use OS/C-level counters (`psapi` + `perf_counter`) without allocation tracing.

---

### 14.3 Pre-Computed 42-Repository Scaling Regressions & Comparative Baselines

From the frozen 42-repository corpus evaluation (`docs/paper_source/calc/out/efficiency_and_scaling.json`, `19,039` files seen, `17,547` parsed, `2,596,622` code LOC, `129,039` nodes, `1,016,046` edges, `456,401` resolved edges):

- **Empirical Power-Law Scaling Fits ($\log_{10} Y = a + b \log_{10}(\text{LOC}_{\text{code}})$):**
  - **Phase-1 (Ingest+Parse+Graph) Wall Time:** $b = 1.049$ ($95\%$ CI $[0.940, 1.157]$, $R^2 = 0.905$) — **near-linear** in code LOC!
  - **Full Pipeline Wall Time (with `resolve` + `metrics` + `store`):** $b = 1.150$ ($95\%$ CI $[1.017, 1.284]$, $R^2 = 0.883$) — **slightly superlinear** due to edge resolution and SQLite index insertion overhead.
  - **Peak Memory (RSS):** $b = 0.407$ ($95\%$ CI $[0.336, 0.478]$, $R^2 = 0.772$) — **strongly sublinear** (`median RSS: small 64.6 MB -> medium 80.5 MB -> large >50K LOC 246.7 MB`), fitting comfortably on `8–16 GB` student laptops.
- **Empirical Multiprocessing Threshold (`parallel_jobs_scaling`):**
  - For small/medium repos (`chi` `109` files, `click` `176` files, `doctest` `287` files), `jobs=2/4/8` was **slower** than `jobs=1` (`parse_speedup = 0.22–0.83`) due to Windows `ProcessPoolExecutor` spawn & IPC overhead.
  - Above `300` files (`hono` `553` files, `picocli` `1,415` files), `jobs=4` sped up parsing by **`1.28×`–`1.32×`**—directly justifying `AUTO_PARALLEL_MIN_FILES = 300` in `src/repolens/pipeline.py:40`.
- **Comparative Tool Efficiency (`efficiency_and_scaling.json`, 42 repos / subsets):**
  - Raw grep (`ripgrep`): median `57.0 ms`, `6.9 MB` RSS — fast text scan, but **no AST/call graph/metrics**, and **per-query CLI scan latency on 990 queries (`176.8 ms` P50)** becomes slower than querying RepoLens's cached `B2 BM25F` (**`0.216 ms` P50**) or `B3` (**`0.418 ms` P50**) after **`~8–14` search queries** (retrieval amortized break-even!).
  - Symbol-only / complexity tools (`ctags`: `168.3 ms`, `tree-sitter tags`: `742.7 ms`, `lizard`: `1,066.1 ms`, `radon`: `667.2 ms`, `aider_style`: `1,204.6 ms`): faster than full RepoLens (`2,291.2 ms` median across 42 repos) because they omit cross-file resolution, metrics, and ACID persistence.
  - True Python call-graph resolver (`PyCG`, tested on `n=2` Python repos): median `24,292 ms` (`~24.3 s`) vs RepoLens full indexing **`~7.8%` of PyCG's runtime** (`14.6×` faster median wall ratio while supporting multi-language storage & retrieval).

---

### 14.4 Scalability Across Repository Sizes & Architectural Efficiency Trade-Offs

- **Small (`< 15K LOC`, e.g. `demo_repo`, `pytest-dev`):** Sub-2-second cold index; single-process parsing (`jobs=1`); UI feels instantaneous (`< 20 ms` search, `< 5 ms` impact).
- **Medium (`15K–50K LOC` / `~300–800` files, e.g. `rich`, `typer`):** `~9–22 s` cold index, `110–210 MB` peak RSS, `4–40 MB` SQLite DB; `ProcessPoolExecutor` engages (`chunksize=8`); retrieval index builds once (~`0.7–3.2 s`) and stays cached in RAM (`_ProjectCacheEntry`) and `.idx.pkl.gz`.
- **Large (`> 50K–300K LOC`):** Median `27.0 s` (max `50.6 s` in 42-repo bench, `246.7 MB` median RSS). **Bottlenecks emerging at 10,000+ files:**
  1. Single-process in-memory `resolve` + `store_write` (~70–80% of runtime) still runs sequentially on warm runs even when 0 files changed.
  2. `GraphIR` loads all nodes & edges into Python dataclasses (`3.8 s` DB load on `38K` edges; linear growth at `200K+` edges).
  3. Unbounded/repeated `compute_fragile_files()` BFS, `duplicate_functions()` $O(F^2)$, and 3× Tree-sitter re-parses per file.

#### Key Architectural Trade-Offs
- **SQLite vs. In-Memory Only vs. Neo4j:** SQLite adds `~2–10 s` disk indexing write cost once, in exchange for zero daemon dependencies and fast warm startup without re-parsing ASTs.
- **Deterministic Static vs. Cloud LLM:** Trades zero external cost, reproducibility, and `~20 ms` latency for occasional `UNRESOLVED`/`DYNAMIC` edges on runtime reflection/monkey-patching.
- **Incremental `ParseCache` (`cache.db`) vs. True Incremental Graph Mutation:** Caching parsed file facts is simple and never introduces stale graph-mutation bugs (`all_graph_hashes_identical = true`), at the cost that graph build/resolve/DB write still re-execute globally.

---

### 14.5 Implemented Optimizations vs. Verified Future Optimization Targets

- **Actually Implemented Today:**
  1. Incremental `ParseCache` (`cache.db`) avoiding re-parse of unchanged files (`6.7×–20.0×` parse speedup observed).
  2. Empirically tuned Windows multiprocessing gate (`AUTO_PARALLEL_MIN_FILES = 300`, `chunksize=8`).
  3. Gzipped retrieval index (`.idx.pkl.gz`), `@lru_cache` on Porter stemmer (`32,768`), Tree-sitter grammars/queries (`16`), and bounded module caches (`_WIKI_CATALOG_CACHE`, `_WIKI_PAGE_CACHE`, `_ADJ_CACHE`).
  4. Memory-mapped dense float32 embeddings (`mmap_mode="r"`).
  5. Pre-indexed `infer_layers()` adjacency (`O(V + E)` instead of $N$ repeated card builds) and staleness stat short-circuit (`st_size` + `st_mtime` before SHA-256).
  6. Server per-`edge_view` `_ProjectCacheEntry` + `learn.db` epoch caching.

- **Concrete Unimplemented Optimizations Observed Directly in Code (Future Work):**
  1. **Eliminate `3×` Tree-sitter + `3× ast.parse` redundancy:** Reuse CST/AST parses (or pass parsed facts/bytes directly) across `adapters/`, `resolve/bindings.py`, and `metrics/complexity.py` and reuse per-grammar `Parser` instances.
  2. **Deduplicate `index_codebase` SQLite open/checkpoint:** Save `run_report` inside the first `SQLiteStore` block instead of reopening and checkpointing twice (`pipeline.py:289–315`).
  3. **Cache TF-IDF norms & projected graph edges** outside `extract_query_candidate_features()` (`lexical.py` / `extractor.py`) and fix `import_cycles` $O(E \cdot V)$ dict lookup + `find_finds` cache gate (`server.py`).
  4. **Trie/directory-indexed `.gitignore` matching** instead of iterating all stacked `PathSpec` objects per file (`ignore.py`) and **subgraph-delta resolution** when only a few files change.

---

## 15. Security, Reliability & Software Quality Infrastructure

### 15.1 Defense-in-Depth Security Controls (`security.py`, `intake.py`, `server.py`)

| Threat Surface | Implemented Defense | Code Verification Location |
|---|---|---|
| **Remote Host Unauthorized Access** | Loopback-only binding (`127.0.0.1`) by default; `--host` non-loopback exits unless `--allow-remote`, which enforces cryptographic `remote_access_token` (`X-RepoLens-Access` / `HttpOnly` cookie / `?token=`) via `secrets.compare_digest` | `ui/cli.py`, `ui/server.py` `_SecurityASGIMiddleware` |
| **DNS Rebinding & CSRF** | Strict `Host` whitelist (`is_valid_host_header`), `Origin`/`Referer` check (`is_valid_origin`), and mandatory per-session `X-RepoLens-CSRF` header (`secrets.token_urlsafe(24)`) on all `POST`/`PUT`/`PATCH`/`DELETE` `/api*` calls | `ui/security.py`, `ui/server.py:378-485` |
| **XSS & Third-Party CDN Supply Chain** | Strict CSP header (`default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'`), `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, **zero `innerHTML`**, SVG sanitized via `DOMParser` (`image/svg+xml`) | `ui/server.py`, `tests/unit/test_ui.py`, `test_transformation_features.py` |
| **Path Traversal, Symlink Escape & Windows ADS** | Two-pass URL decode check, rejects `..`, `\x00`, drive letters, UNC, `:` (ADS), Windows 8.3 short names (`~1`); component-wise symlink verification (`relative_to(canon_root)`); `/source` verifies indexed snapshot membership | `ui/security.py:148-230` (`safe_canonical_file`) |
| **Zip-Slip, Zip-Bombs & Nested Archives** | `extract_zip_safely` inspects zip external modes (blocks symlinks & device/FIFO/socket files), rejects `..` entries, skips `__MACOSX`/`.DS_Store` & nested archives, enforces `50 MB/file`, `500 MB` total, and `25.0×` compression ratio cap | `ui/security.py:304+`, `intake.py:35-46` |
| **Upload Resource Exhaustion / DoS** | `SlidingWindowRateLimiter` (`180` req / `60 s` on `/api/v1/intake*` -> HTTP `429`), multipart cap `210 MB` / `6,000` parts (`20` for ZIP), `20,000` files max upload, local confirmation threshold at `50,000` files / `1 GB` | `ui/server.py`, `ui/security.py`, `ui/intake.py` |
| **Malicious Git Hooks & Credential Leakage** | `git clone` forces `--no-recurse-submodules`, `core.hooksPath=<empty>`, `filter.lfs.smudge=`, isolated env (`GIT_CONFIG_NOSYSTEM=1`), cleans credentials from `.git/config` via `_clean_git_config_credentials`, stores PAT only in RAM (`GitHubTokenStore`, 1800s TTL), redacts tokens/auth headers via `SecretRedactor` | `ui/intake.py:848-925`, `ui/security.py:18-145` |
| **Air-Gap `--offline` Lock** | Forces `operating_mode = "deterministic"`, disables GitHub routes (`404`), disables external `/github` redirect, rejects Ollama routes & LLM polish with `403`, loads HuggingFace dense weights with `local_files_only=True` | `ui/server.py`, `retrieve/dense.py` |

**Honest Security Boundary Notes (`security.py`, `server.py`):**
- Multipart upload parsing (`await request.body()`) buffers uploads up to `210 MB` in RAM.
- Expired or signed-out `GitHubTokenStore` tokens stay in `SecretRedactor`'s redaction list in memory until process exit (`harmless` for secrecy, slightly expands in-memory redaction patterns).
- Rejecting all `:` characters cleanly blocks Windows Alternate Data Streams, at the trade-off of rejecting POSIX filenames that literally contain `:`.

### 15.2 Verification & Testing Architecture

| Check Layer | Command / Suite | Scope Verified (Observed in Current Workspace) |
|---|---|---|
| **Static Linting** | `uv run ruff check src/ tests/` | Python `3.11+` rules (`E`, `F`, `I`, `N`, `W`, `UP`, `B`, `SIM`); **0 errors** verified on latest workspace |
| **Strict Type Checking** | `uv run mypy src` (`strict = true`) | **0 errors** across core/UI modules edited in this transformation; 166 pre-existing errors remain in unedited `learn/` nullable fields and optional ML/plot imports (`numpy`, `matplotlib`) |
| **Environment & Grammar Health** | `uv run repolens doctor` | Verifies Python `3.13.3`, SQLite `3.49.1`, `tree-sitter 0.25.2`, and offline extraction for all 7 grammar wheels (`status: ok`) |
| **Held-Out Split Leakage Guard** | `uv run repolens eval guard` | Scans `tests/` against `corpus/manifest.yaml` `heldout`/`test` repos; **passed** (`0` leakage) |
| **Unit Test Suite** | `uv run python -m pytest tests/unit/ ...` (`30` files) | Golden IDs, ingest, imports, Tree-sitter adapters, retrieval, 41 features, security/intake/CSRF/CSP, rules/quiz/interview/design, transformation features (`165 passed, 1 deselected` when excluding 3 optional-`numpy`/`matplotlib`/`lightgbm` test files) |
| **Integration Suite** | `uv run python -m pytest tests/integration/ ...` (`10` files) | Cross-run determinism hashes, 7-language golden AST comparisons, resolver goldens, core UI-free subprocess check, 100-KLOC Ask latency budget (`29 passed, 1 skipped [playwright optional], 3 deselected` excluding optional `numpy` suite) |
| **Live Browser E2E** | `test_ui_browser_e2e.py` (Chromium) + interactive Chromium check | Verified `/`, `/docs`, `/app` across Dark & Light themes and `1440/1280/860/390px` viewports with **0 console errors**, **0 CSP errors**, **0 unexpected 4xx/5xx responses** |

---
## 16. Installation, Execution & Step-by-Step Live Demonstration Guide

### 16.1 Prerequisites & Installation

- **OS & Hardware:** Windows 10/11, macOS, or Linux; Python `>= 3.11`; `~8 GB` RAM recommended (`~42–250 MB` peak RSS typical). Optional: Git CLI (for `--git-diff` / GitHub cloning) and local Ollama daemon (`127.0.0.1:11434`) only for Mode 3.
- **Verified Setup Commands (`pyproject.toml`, `docs.html`):**
```powershell
# Clone repository and move into root
git clone https://github.com/Revanth-3995/RepoLens.git
cd RepoLens

# Install core + UI dependencies via uv (recommended) or pip
uv sync --extra ui
# Optional full evaluation / ML / dense embeddings setup:
# uv sync --extra all

# Verify local Python, SQLite WAL support & all 7 Tree-sitter grammars
uv run repolens doctor
```

### 16.2 Running RepoLens (CLI & Web UI)

```powershell
# Launch unified Marketing Site (/), Studio (/app), and Docs (/docs) on 127.0.0.1:8765
uv run repolens ui

# Launch strictly air-gapped (disables GitHub & Ollama endpoints with HTTP 403/404)
uv run repolens ui --offline --port 8765

# Or index a repository via CLI first, then inspect
uv run repolens index ./path/to/repo --out .repolens --providers native --incremental
uv run repolens impact .repolens/repolens.db --target src/core.py
uv run repolens wiki .repolens/repolens.db --out .repolens_wiki
uv run repolens ui .repolens
```

### 16.3 Shutting Down & Troubleshooting
- Press `Ctrl+C` in the terminal hosting Uvicorn cleanly.
- If a port is in use: pass `--port 8770`. If OS folder picker (`tkinter` in headless SSH/Linux) is unavailable: paste the absolute directory path into `#local-path-input` directly. If Ollama shows offline: confirm `ollama serve` is listening on `127.0.0.1:11434` and Mode `--offline` is not active.

---

### 16.4 12-Step Live Demonstration Sequence (For Project Evaluation)

| Step | Action in Browser / Terminal | Expected Output | What to Explain to Examiner | Underlying Tech / Fallback |
|---|---|---|---|---|
| **1** | Run `uv run repolens doctor` then `uv run repolens ui` | Prints `"status": "ok"` and `"RepoLens UI ready at http://127.0.0.1:8765/"` | Proves all 7 language parsers run locally inside prebuilt wheels without internet or target compilers | Tree-sitter `0.25.2`, SQLite `3.49.1`, Uvicorn + FastAPI |
| **2** | Open `http://127.0.0.1:8765/` | Renders the 6-section landing page + interactive Hero Constellation SVG | Hover `Architecture`, `Change Impact`, and `Code Search` on `#hero-system-svg` to explain RepoLens connects code, docs, search & risk | Zero-CDN SVG DOM highlighting + `#showcase` Studio previews |
| **3** | Click **`Explore RepoLens`** (`/app?demo=1`) or open a local repository in **`Open Studio`** | Opens `#view-progress` (`400 ms` polling) -> enters `#view-workspace` (`demo_repo` or local repo) | Shows deterministic 8-stage indexing pipeline (`ingest -> parse -> resolve -> metrics -> store_write -> search index`) | `IndexJobManager`, `ParseCache`, `_SecurityASGIMiddleware` |
| **4** | Inspect **Explorer** (`#pane-left`) -> switch **`Explore -> Overview`** & click a source file | Displays file/symbol tree (`Prod`/`All`/`Tests`/`Partial`), metrics, entry points, PageRank hubs, and right **Source Inspector** | Explains concrete syntax symbols, byte-offset line mapping, and path-contained read safety | `safe_canonical_file`, `build_project_card`, `SourceReader` |
| **5** | Click **`Explore -> Architecture`** & switch to **`Dependency Graph`** | Renders inferred 7 layers, traced request flows, build artifacts, and interactive concentric SVG graph | Demonstrates architectural layer inference + `native` vs `naive_name` resolution toggle in topbar! | `infer_layers`, Tarjan SCC (`cycles`), `graph.js` SVG pan/zoom |
| **6** | Switch rail to **`Ask & Search -> Contextual Q&A`**; ask `"Where is ...?"` then `"what tests cover it?"` | First answer resolves symbol + citations (`EXTRACTED_FACT`); follow-up rewrites `"it"` and finds tests | Shows zero-LLM deterministic intent routing (`ask/rules.yaml`) and coreference follow-up resolution | `route_question`, `resolve_followup_question`, `learn.db` `chat_sessions` |
| **7** | Open **`Ask & Search -> Intelligent Code Search`**, search `"token"`, then click **`Evaluate Search Quality`** | Ranked hits show `Exact`, `BM25F`, `1-Hop`, `PPR`, matched fields/terms; benchmark prints `Hit@5` & `MRR` | Explains weighted Reciprocal Rank Fusion (`k=40`) combining lexical precision and graph context | `RetrievalIndex`, `FunctionGraphAdj`, `hybrid_rag.py` |
| **8** | Click **`Repo Docs -> Documentation Explorer`**; toggle **`Order: Documentation Structure`** to **`Order: Dependency-Based Ordering`** | Re-sorts modules bottom-up with **`Dependency Order #N`**, TOC, source links, `Used by` badges | Demonstrates Kahn's topological sort ordering foundational utilities before dependents | `wiki.py` (`compute_module_topo_order`), coalesced modules |
| **9** | Click **`Repo Docs -> Documentation Generator`**, select **`Structured Code Documentation`** or **`System README`** | Generates live Markdown preview + copyable header comment block (plus Download Offline HTML / TechDocs in Export modal) | Shows non-destructive documentation always grounded in current AST symbols | `docs_studio.py`, zero-CDN HTML generator |
| **10** | Click **`Impact -> Change Impact Analysis`** -> **`Trace Change Impact`**, **`Code Change Impact`**, **`Documentation Change Tracking`** | Shows **High-Risk Files** risk tiers, $k$-hop impacted files/tests, and outdated doc pages vs disk | Shows pre-edit risk awareness without re-indexing (`SHA-256` hash + live signature check) | `impact.py` reverse BFS, `diff_stale.py`, McCabe CCN |
| **11** | Click **`Impact -> Health & Security`** & **`Learn`** (`Guided Path`, `Lessons & Read` -> press `p`, `Practice Quiz`) | Displays prioritized 69 static findings (redacted secrets) + active-recall quiz & predict-first line walkthrough | Explains active recall, Leitner spaced repetition, and deterministic finding fingerprints | `rules/engine.py`, `explain_line.py`, `quiz/engine.py` |
| **12** | Open **`AI & Config -> Local AI Engine`** | Displays the 3 Operating Modes, localhost Ollama controls (disabled if `--offline`), and Retrieval Engine matrix | Concludes with architectural isolation: Mode 1/2 always work offline; Mode 3 never hallucinates silently | `ollama_client.py`, `--offline` HTTP `403` guard |

---

## 17. Complete College Project Presentation Script

> **Speaker Note:** Speak naturally in first person plural ("we designed", "our evaluation showed"), keeping eye contact on the architecture diagram and live browser Studio while moving through sections smoothly.

### Opening (~1 minute)
> "Good morning/afternoon everyone. Today we are presenting **RepoLens**, an offline-first, deterministic codebase intelligence platform.
>
> Whenever developers, students, or new hires join an existing software project, they hit the same wall: they are dropped into hundreds of files with little visibility into how modules depend on each other, which functions are fragile, whether documentation still matches the code, or where to start reading. Code editors help us edit single files, `grep` matches isolated text, and cloud AI assistants depend on remote models whose context windows can miss cross-file callers or leak proprietary source code.
>
> We built RepoLens to solve a focused problem: **helping developers understand the entire software system accurately on their own machine—without requiring cloud access or mandatory LLMs.**"

### Problem & Proposed Solution (~1.5 minutes)
> "Traditional tools leave four painful gaps: structural blindness in large folder trees, blind spots around transitive change impact, documentation drift from evolving code, and tool fragmentation across linters, search tools, and wikis.
>
> Our proposed solution models an entire codebase as a unified, cross-file static knowledge graph stored locally in SQLite. From that single indexed snapshot, RepoLens derives interactive architecture layers, dependency graphs, hybrid search rankings, $k$-hop change-impact radii, source-linked repository documentation, static health diagnostics, and guided onboarding paths."

### System Architecture & Data Flow (~2 minutes)
> *(Point to Section 5.1 & 5.2 Mermaid diagrams)* "Let's trace the architecture. When a repository enters RepoLens—via a local path, file upload, ZIP archive, or GitHub URL—our security middleware first enforces loopback host/origin validation, CSRF tokens, canonical path containment, and zip-slip protection.
>
> Next, our 6-stage core indexing pipeline runs asynchronously:
> 1. **Ingest** walks files via `os.scandir`, applies `.gitignore` rules via `pathspec`, rejects binaries, computes SHA-256 hashes, and counts lines of code.
> 2. **Parse** checks our SQLite `ParseCache` (`cache.db`); on misses, prebuilt Tree-sitter concrete syntax grammars parse 7 languages (`Python`, `JavaScript`, `TypeScript`, `Java`, `Go`, `C`, `C++`) without needing any external compiler, switching automatically to multiprocessing once a run exceeds 300 files.
> 3. **Graph Build** constructs canonical `GraphIR` nodes and edges with deterministic truncated SHA-256 IDs.
> 4. **Static Resolution** runs our scope-aware `NativeResolutionProvider`—modeling import bindings, Python C3 linearization MRO, Class Hierarchy Analysis, arity checks, Go structural interfaces, and test links—alongside a baseline `naive_name` resolver for comparison.
> 5. **Metrics** computes McCabe cyclomatic complexity and nesting depth from AST decision points.
> 6. **Storage** commits everything into `repolens.db` Schema v3 in WAL mode across 12 normalized tables, while `learn.db` Schema v2 persists mutable study progress, rule triage, and saved chat sessions."

### Technology Stack Highlights (~1 minute)
> "Every technology was chosen for zero-setup local portability and security. On the backend, Python 3.11+ hosts FastAPI, Uvicorn, SQLite, and Tree-sitter wheels. On the frontend, we deliberately avoided external CDNs and heavy bundlers, building a clean multi-page and single-page UI with pure HTML5, CSS design tokens supporting both Dark and Light themes, and strict vanilla DOM manipulation—meaning **zero `innerHTML` usage** and a strict `default-src 'self'` Content Security Policy. Local Ollama integration via standard-library `urllib` is completely optional under Mode 3."

### Live Feature Walkthrough Script (~3 minutes)
> *(Walk through Demo Steps 4–12 smoothly)* "Notice here in the live Studio (`/app`): clicking any symbol in Explorer opens the Source Inspector cleanly. Switching to **Explore -> Architecture** reveals inferred layers and circular dependencies detected via Tarjan's SCC algorithm, and **Dependency Graph** lets us compare our native resolver directly against naive name matching.
>
> Moving to **Understand**, **Contextual Q&A** deterministically classifies questions via our YAML intent router, resolves follow-up pronouns like *'what tests cover it?'*, and cites exact line numbers. In **Intelligent Code Search**, our Weighted Reciprocal Rank Fusion engine merges exact symbol matching, fielded BM25F, and 1-hop graph neighbors, and our live evaluator benchmarks Hit@K and MRR directly on the active repository.
>
> Under **Repo Docs**, **Documentation Explorer** uses Kahn's topological sort so newcomers read foundational modules before dependent callers, and exports self-contained zero-CDN HTML wikis. Under **Impact**, **Change Impact Analysis** combines fan-in BFS depth, complexity, and missing tests to flag **High-Risk Files**, traces $k$-hop blast radius in milliseconds, maps `git diff` hunks to AST symbols, and flags outdated doc pages via live SHA-256 and signature diffs. Finally, **AI & Config** shows how our three operating modes isolate deterministic static analysis from opt-in local Ollama synthesis."

### Evaluation, Scalability & Honest Limitations (~1.5 minutes)
> "We benchmarked RepoLens across 42 open-source repositories historically and measured four live repositories (`demo_repo` 5 files, `pytest-dev` 85 files, `rich` 553 files, and `typer` 784 files) directly on this machine. Full cold indexing completed in `0.18 s` on `demo_repo`, `1.63 s` on `pytest-dev`, `9.66 s` on `rich` (`112 MB` RSS), and `21.49 s` on `typer` (`38,211` edges, `207 MB` RSS), while 3-hop impact analysis and diff scanning ran in `47–82 ms`. Our unit suite (`165 passed`) and integration checks (`29 passed`, 1 skipped without Playwright) verify determinism, security, and static accuracy.
>
> At the same time, static analysis has real boundaries: dynamic reflection (`eval`/`getattr`), monkey-patching, and unconfigured macros remain conservative (`DYNAMIC` or `UNRESOLVED`), and during code auditing we also identified concrete engineering bottlenecks—such as redundant Tree-sitter parses across resolve/metrics stages—that define our next optimization roadmap. Thank you, and we welcome your questions."

---

## 18. Multi-Level Project Explanations (30s / 2m / 5m / Non-Technical)

### 30-Second Elevator Explanation
> "RepoLens is an offline-first codebase intelligence platform that helps developers understand unfamiliar repositories without depending on cloud AI. It parses 7 programming languages using Tree-sitter into a local SQLite dependency graph, then provides interactive architecture maps, hybrid code search, $k$-hop change impact analysis, outdated-documentation detection, and source-linked repository documentation—all with deterministic, `file:line`-verified answers and strictly optional local Ollama support."

### 2-Minute Overview
> "When joining a large project, normal text search and manual file browsing fail to show cross-file architecture, caller chains, and change risk. RepoLens solves this cleanly on the developer's machine. An indexing pipeline discovers repository files honoring `.gitignore`, parses Concrete Syntax Trees for Python, JS, TS, Java, Go, C, and C++, resolves cross-file imports, calls, inheritance, and tests into a deterministic SQLite Schema v3 database, and extracts McCabe complexity metrics. On top of this graph, a fast zero-CDN FastAPI web Studio exposes five workflows: **Explore** (layers, dependency graphs, comprehension cards), **Ask & Search** (intent-routed Q&A + BM25F/Graph Reciprocal Rank Fusion), **Repo Docs** (topologically ordered Documentation Explorer & live Generator), **Impact & Health** (High-Risk Files, blast radius, git-diff impact, stale docs, 69 static rules), and **Learn** (guided paths, spaced-repetition quizzes, interview prep). Every core capability runs deterministically offline with zero LLMs, while optional localhost Ollama synthesis sits safely behind an opt-in switch."

### 5-Minute Deep Explanation
> Covers all four layers technically: **Pipeline** (`ingest -> ParseCache -> adapters -> GraphIR SHA-256 -> NativeResolutionProvider [C3 MRO, CHA, arity, test links] -> complexity metrics -> SQLite WAL v3`), **IR & Ranking Engines** (`B0 Exact`, `B2 Fielded BM25F` weighting identifier/docstring/path/body, `B3` 1-hop graph boost, `B4/B4A` Personalized PageRank $\alpha=0.85$, `Weighted RRF k=40`, plus optional `B5 e5-small-v2` and `B7` 41-feature LightGBM/LR), **Graph Intelligence** (Tarjan SCC cycles, Kahn's topological sort with deterministic cycle breaking, reverse $k$-hop BFS fragility scoring, SHA-256 + signature diffing in `diff_stale.py`), **Security & Quality** (`_SecurityASGIMiddleware` enforcing Host/Origin/CSRF/CSP `default-src 'self'`, zero `innerHTML`, `safe_canonical_file`, zip-slip checks, `--offline` lock), and **Empirical Scalability** (near-linear Phase-1 scaling exponent $1.05$, sublinear memory RSS exponent $0.41$, sub-100 ms interactive impact & search latencies).

### Non-Technical Audience Explanation
> "Think of moving into a massive office complex where none of the hallways are labeled. Before changing how one room's wiring works, you need to know which floors and equipment rely on it. RepoLens reads software project folders like an automated blueprint generator: without running the code or uploading anything to external servers, it draws the building map (Architecture), tells you what breaks if you change a piece (Change Impact), writes an always-traceable handbook (Documentation), and lets engineers search by plain meaning rather than guessing exact filenames."

---

## 19. Tool Comparison, Code-Verified Limitations & Future Scope

### 19.1 Comparison With Existing Developer Tools

| Tool Category | Designed For | Overlap With RepoLens | Key Difference | Does RepoLens Replace It? |
|---|---|---|---|---|
| **IDE Navigation** (VS Code + Pylance/JDTLS) | Live code editing, autocomplete, compiler diagnostics, debugging | Jump-to-definition & caller lists on one active project | Requires language toolchain/SDK setup for precision; no repo-wide fragility score, topological docs, or cross-repo quiz/interview workspace | **No** — complements IDEs during onboarding & pre-edit planning |
| **Grep / Code Search** (`ripgrep`, Sourcegraph) | Fast regex/trigram/structural multi-repo text & symbol search | Multi-language search (`B0–B3`, RRF) across files | `ripgrep` scans raw bytes (`57 ms` cold) without AST graph or complexity; enterprise Sourcegraph targets server clusters across orgs | **No** — RepoLens trades 2–20s initial graph indexing for sub-50 ms graph/impact & cached `BM25F` retrieval (`<1 ms` P50 cached) |
| **Static Linters / Complexity Tools** (`ruff`, `eslint`, `lizard`, `radon`) | Language-specific linting, formatting, CI gating | 69 health/security rules & AST McCabe complexity | Linters achieve deeper per-language type/dataflow checks (e.g., mypy strict inference); RepoLens integrates metrics into centrality, fragility & Q&A | **No** — keeps specialized CI linters; acts as a cross-language comprehension & triage aggregator |
| **AI Coding Assistants & Cloud Repo Wikis** (Cursor, GitHub Copilot, DeepWiki) | Natural-language code writing, refactoring, cloud wiki prose | Codebase Q&A, architecture summaries, documentation | Cloud tools rely on remote models and probabilistic context; RepoLens guarantees offline determinism, source-grounded edges, zero mandatory AI, and opt-in localhost Ollama | **No** — provides the deterministic offline intelligence companion |

### 19.2 Honest Code-Verified Limitations

1. **Static Analysis & Language Coverage Limits:**
   - Only 7 languages (`Python`, `JS`, `TS`, `Java`, `Go`, `C`, `C++`) have full/partial AST & resolution adapters (`Tier 1`); Rust, Ruby, Kotlin, SQL, YAML, Markdown remain `Tier 0` file nodes.
   - `C`/`C++` macro expansion and `JS`/`Python` dynamic reflection (`eval`, `getattr`, monkey-patching, dynamic imports) yield `DYNAMIC` or `UNRESOLVED` edges (explicitly flagged rather than guessed).
2. **Disk Presence Required for Source-Level Features:**
   - Reading lines (`/source`), line-by-line lessons (`explain_line.py`), `diff_stale.py`, and line-regex rule scans (`rules/engine.py`) require the original indexed files on disk matching `root_path`; standalone `.db` exports fall back to structural metadata.
3. **Observed Internal Schema / Implementation Mismatches (Discovered Directly in Source Audit):**
   - `docs_studio.py` (`_build_diff_commit_doc`) queries `impacted_files`, `recommended_tests`, and `hunk_ranges` from `analyze_git_impact()`, whose actual keys are `affected_dependents`, `affected_dependent_files`, `affected_tests`, and `hunks`—so the diff commit draft leaves downstream sections sparse until aligned.
   - `rules/engine.py` (`DEP-002` `upward_layer_dep`) checks `from_file`/`to_file`/`text` on `infer_layers()` observations that emit `src_file`/`dst_file`/`observation`, causing `DEP-002` to emit 0 findings.
   - `quiz/engine.py` reads `prog.get("quiz_items")` (`question_id`, `leitner_box`) whereas `LearnStore.get_progress_summary()` returns `"quiz_progress"` (`question_key`, `box`), resetting adaptive sorting weight on reload.
   - `check_workspace_staleness` caps inspection at `max_check = 500` files and does not scan disk for newly created untracked `added_files`; `api_learn_findings` skips `findings_cache` whenever default `exclude_noise=True` is active.
4. **Performance & Operational Boundaries:**
   - Warm incremental indexing re-runs global resolution and SQLite full rewrites (`~7.7 s` warm on `rich`, `~18.9 s` warm on `typer`) even when `ParseCache` hits 100% of files; Tier-1 files are parsed 3× across `adapters/`, `bindings.py`, and `complexity.py`.
   - `parse_multipart_form_data` buffers up to `210 MB` in RAM during browser folder/ZIP uploads.
   - Pre-existing `mypy --strict` errors remain in unedited `learn/` files alongside optional ML imports (`numpy`, `matplotlib`, `playwright` not in core runtime).

### 19.3 Concrete Future Improvements

1. **Single-Pass Parse & True Incremental Graph Delta:** Share parsed CSTs between `adapters/`, `bindings.py`, and `complexity.py` (`3× -> 1×` parse), cache per-file symbols cleanly, and support delta edge re-resolution when `< 5%` of files change.
2. **Fix Verified Module Contract Mismatches:** Align key names in `_build_diff_commit_doc`, `DEP-002`, `quiz/engine.py` Leitner reload, and key `findings_cache` by `exclude_noise`.
3. **Directory-Scoped Gitignore & Streaming Uploads:** Index `.gitignore` `PathSpec` rules by directory depth and stream large multipart files straight to temp disk (`IntakeManager`).
4. **Additional Grammar Packs & SCIP/LSP Bridge:** Add `Rust`, `C#`, and `Kotlin` Tree-sitter adapters and ingest compiler-accurate SCIP indexes alongside `NativeResolutionProvider`.

---

## 20. Teacher's Viva & Cross-Question Bank (25 Categories)

### Categories 1–5: Fundamentals, Problem, Architecture, Stack & Frontend

1. **[Understanding — Basic] What is RepoLens, and why is it needed when modern IDEs already have "Go to Definition"?**
   *Answer:* An IDE focuses on local editing within an active configured toolchain (requiring installed compilers/SDKs for full semantic navigation) and lacks system-wide fragility scoring, topologically ordered documentation, hybrid lexical-graph search evaluation, outdated-doc scanning, and onboarding quizzes. RepoLens indexes multi-language repositories statically into one portable SQLite graph in seconds with zero build dependencies.
2. **[Motivation — Intermediate] Why avoid making LLMs mandatory for codebase understanding?**
   *Answer:* Cloud LLMs send proprietary code externally, incur latency/cost, and can hallucinate non-existent callers or file lines due to context truncation. By grounding all structural views in Tree-sitter ASTs and static graphs (`Mode 1`/`2`) and gating local Ollama (`Mode 3`) strictly behind opt-in evidence prompts, every claim remains verifiable via `file:line` coordinates.
3. **[Architecture — Advanced] Why use both `repolens.db` (Schema v3) and `learn.db` (Schema v2) instead of one database?**
   *Answer:* `repolens.db` holds **immutable repository snapshot artifacts** (files, nodes, edges, metrics) that can be regenerated or swapped independently, whereas `learn.db` stores **mutable user state** (finding triage statuses, Leitner quiz history, saved chats, notes) plus epoch-keyed caches invalidated cleanly whenever `(graph_hash, content_hash)` changes.
4. **[Stack — Comparative] Why build the frontend with Vanilla ES6 DOM + custom CSS tokens instead of React, Next.js, or Tailwind?**
   *Answer:* Avoiding Node build toolchains and external CDNs guarantees zero-internet operation, keeps wheel packaging simple (`pyproject.toml` `hatch.build` artifacts), eliminates `innerHTML`/template-injection surfaces under strict CSP (`script-src 'self'`), and provides consistent design tokens (`tokens.css`) across `/`, `/app`, and `/docs`.
5. **[Frontend — Critical] How do you prevent XSS when rendering user code, Markdown docs, or SVGs in Studio?**
   *Answer:* Every `.js` file under `src/repolens/ui/static/` uses zero `innerHTML`—constructing elements exclusively with `document.createElement`, `document.createElementNS`, and `textContent`. Server-generated Markdown is compiled safely on the client via DOM nodes, and SVGs are parsed using `DOMParser().parseFromString(..., "image/svg+xml")` (`studio.js`, `learn.js`), verified continuously by unit CSP tests.

### Categories 6–10: Backend, Database, APIs, AST Parsing & Graph Theory

6. **[Backend — Intermediate] How does Studio keep the UI responsive while indexing a 700-file repository?**
   *Answer:* Intake endpoints immediately persist project metadata and spawn a daemon thread in `IndexJobManager` (`ui/jobs.py`), returning `{project, job}` right away. The frontend displays `#view-progress` and polls `GET /api/v1/jobs/{job_id}` every `400 ms`, tracking 8 stages cleanly and supporting cooperative cancellation via `job.cancel_event`.
7. **[Database — Comparative] Why SQLite in WAL mode instead of PostgreSQL or a native graph DB like Neo4j?**
   *Answer:* WAL SQLite requires zero external server process, fits inside single portable files, allows concurrent reads alongside checkpointed writes, and indexes 12 normalized tables via 14 composite `(snapshot_id, ...)` indexes. Iterative graph algorithms (`PageRank`, $k$-hop BFS, Tarjan SCC) execute inside Python in-memory adjacency dicts (`GraphIR` / `FunctionGraphAdj`) cached per project view—combining SQL durability with $O(1)$ Python dict traversal speed.
8. **[APIs — Intermediate] Explain a complete authenticated mutation request cycle from the browser to FastAPI.**
   *Answer:* `apiFetch` sends a `POST`/`PATCH`/`DELETE` request with `credentials: "same-origin"` and header `X-RepoLens-CSRF` read from `<meta name="repolens-csrf">`. `_SecurityASGIMiddleware` verifies Host loopback whitelist, Origin/Referer, remote token (if `--allow-remote`), sliding-window rate limit (on `/intake/*`), and constant-time CSRF match (`secrets.compare_digest`), before invoking the FastAPI handler and attaching security headers (`CSP`, `nosniff`, `no-store`) to the response.
9. **[AST & Parsing — Intermediate] What is an Abstract/Concrete Syntax Tree, and how does RepoLens handle files with syntax errors?**
   *Answer:* A syntax tree represents source tokens and grammar hierarchy instead of flat text. Tree-sitter builds a lossless Concrete Syntax Tree with byte spans. When a file has syntax errors or unexpanded C/C++ macros, `c_cpp_adapter` retries after byte-preserving macro neutralisation (`neutralise_macros_preserve_offsets`), and any remaining errors still yield partial symbol extraction marked `ParseStatus.PARTIAL` rather than dropping the file.
10. **[Graph Theory — Advanced] Why store edges as directed (`src -> dst`) and track `EdgeStatus` (`resolved`, `ambiguous`, `unresolved`, `dynamic`) explicitly?**
    *Answer:* Directed edges distinguish callers from callees (`blast radius` traverses transpose $G^T$) and imports from dependents. Explicitly recording `ambiguous`, `unresolved`, and `dynamic` edges ensures epistemic honesty (`STATIC_INFERENCE` caveats and dashed/dotted visual lines in `graph.js`) rather than hiding uncertain static call targets or over-claiming 100% call recall.

### Categories 11–15: Algorithms, Search, Math, Docs & Change Impact

11. **[Algorithms — Intermediate] How does `NativeResolutionProvider` resolve cross-file calls more accurately than naive name matching?**
    *Answer:* `naive_name` only checks global functions sharing a bare identifier name (`<= 10` candidates). `NativeResolutionProvider` inspects intra-file `import_bindings`, local variable aliases, enclosing class `this`/`self`, inferred receiver types (`var_types`/`field_types`), 1-level return-type propagation, Python C3 MRO / Class Hierarchy Analysis subtypes, parameter arity counts, Go structural interface method subsets, and offline stdlib exclusions.
12. **[Search & Retrieval — Advanced] Explain why Hybrid Code Search uses Reciprocal Rank Fusion (`k=40`) instead of summing BM25F + Exact + Graph scores directly.**
    *Answer:* Exact matching scores up to `100+`, BM25F ranges `~1–20`, 1-hop graph boost is `~0–0.25`, and dense cosine lies in `[0, 1]`. Summing raw scores would let `B0` always crush everything else. RRF converts each engine's output into rank $r_s(d)$ and sums $w_s / (40 + r_s(d))$, robustly promoting symbols corroborated by multiple complementary signals while `k=40` dampens single-channel outlier rank 1 spikes.
13. **[Mathematics — Intermediate] How does Personalized PageRank (`B4`) differ from 1-hop boost (`B3`) and Aider-style file PPR (`B4A`)?**
    *Answer:* `B3` adds only direct 1-hop neighbor BM25F average ($\lambda = 0.25$ over top-100 seeds). `B4` runs sparse power iteration ($\alpha = 0.85$, max 40 steps) over the entire **function** call/inheritance graph personalized on top-20 `B2` hits, capturing multi-hop structural centrality. `B4A` aggregates seeds to the **file** graph first (`file_adj`) and projects file rank equally onto all functions in that file—faster on coarse module localization but less function-specific than `B4`.
14. **[Docs Generation — Intermediate] How does Documentation Explorer decide reading order across modules?**
    *Answer:* `_discover_modules` groups files hierarchically (splitting buckets `> 18` files and coalescing tiny fragments `< 80` LOC). Then `compute_module_topo_order` applies Kahn's topological sort over resolved cross-module edges (`deps_out`), picking zero-indegree modules first so foundational dependencies precede dependent modules—breaking any circular dependency cycle deterministically by fewest remaining dependencies then name.
15. **[Change Impact — Advanced] How does High-Risk File ranking (`compute_fragile_files`) decide which files are riskiest?**
    *Answer:* It runs reverse BFS (`_bfs_hops`, up to 4 hops) over cross-file resolved dependencies to count direct dependants (`×3.0`) and transitive dependants (`×1.25`), adds capped max cyclomatic complexity (`min(15, 0.5 * max_ccn)`), and adds a `+2.5` penalty when a depended-on file has zero `TESTS` edges—classifying files reaching $\ge 5$ transitive files, $\ge 4$ direct files, or score $\ge 18.0$ as **`high`** risk.

### Categories 16–20: Determinism, Offline, AI, Security & Testing

16. **[Determinism — Critical] How do you prove two indexing runs produce identical graphs?**
    *Answer:* Files are scanned in lexicographically sorted `os.scandir` order, IDs derive deterministically from SHA-256 of normalized tuples (`make_node_id`, `make_edge_id`), edge/node collections sort deterministically before serialization, and `compute_graph_hash()` hashes the sorted JSON graph (`tests/integration/test_determinism.py` asserts identical hashes across repeated & incremental runs).
17. **[Offline-First — Critical] What happens if a server is launched with `--offline`?**
    *Answer:* `state.offline_mode` locks `operating_mode = "deterministic"`, disables GitHub import routes (`HTTP 404`), turns `/github` into a local informational page, returns `HTTP 403` on all Ollama probe/test/config/synthesis endpoints, and enforces `local_files_only=True` in `DenseIndex`. Core AST indexing, search, docs, impact, rules, and learning continue working cleanly with zero network sockets.
18. **[Optional AI — Critical] What happens if Ollama is configured (`Mode 3`), and the user shuts down the Ollama daemon mid-query?**
    *Answer:* Because `/api/v1/projects/{id}/ask/synthesize` executes deterministic `answer_question()` **first** and immediately streams the `{"type": "deterministic", "data": ...}` NDJSON event before contacting Ollama (`127.0.0.1:11434`), the user still receives the full source-grounded AST evidence answer alongside a clean error notice rather than a blank crash.
19. **[Security — Advanced] How does RepoLens prevent malicious `.zip` uploads or path traversal via `/api/v1/projects/{id}/source`?**
    *Answer:* `extract_zip_safely` inspects UNIX external attributes to block symlinks/special files, skips nested archives, validates relative segments, and aborts on total extracted size `> 500 MB`, single file `> 50 MB`, or compression ratio `> 25.0×`. `/source` runs two-pass URL decoding, blocks drive letters/UNC/Windows ADS (`:`), verifies every symlink component remains inside canonical project root (`safe_canonical_file`), and verifies the path exists in the snapshot's SQLite `files` table.
20. **[Testing — Evaluative] How do you verify no benchmark test data leaks into your codebase search/ranking models (`eval guard`)?**
    *Answer:* `corpus/manifest.yaml` partitions repositories into dev/val/heldout/test splits. `repolens eval guard` scans `tests/` and `tests/fixtures/` for any regex reference to held-out or test-split repository paths and exits non-zero if found; additionally `guard_test_split()` requires an explicit `--final` flag logged to `bench/test_access.log`.

### Categories 21–25: Performance, Limitations, Comparisons, Design Alternatives & Future Scope

21. **[Performance — Advanced] What is the time/space complexity of repository indexing, and what did your empirical measurements show?**
    *Answer:* Parsing is $O(B + N)$, graph construction $O(V \log V + E \log E)$, metrics $O(N)$, and PageRank $O(T(D + E))$. Across our 42-repo corpus regressions, Phase-1 wall time scaled near-linearly ($b = 1.049$ in LOC), full wall time slightly superlinearly ($b = 1.150$ due to edge resolution & SQLite index writes), and RSS sublinearly ($b = 0.407$). In fresh live runs (`i7-1255U`, `15.73 GB`), indexing scaled from `183 ms` (`demo_repo`) -> `1.63 s` (`pytest-dev`) -> `9.66 s` (`rich`, `60 KLOC`) -> `21.49 s` (`typer`, `38,211` edges, `207 MB` RSS), while 3-hop impact and hybrid search stayed under `48–154 ms`.
22. **[Performance — Critical] If `ParseCache` hit 100% of files on `rich` (`212/212`, speeding up `parse` 20× from `2.44 s` to `0.12 s`), why did warm total time only drop from `9.66 s` to `7.74 s`?**
    *Answer:* `index_codebase()` caches *parsed `ExtractedFacts`* per file, not resolved graph subsets. Unchanged warm runs still execute `NativeResolutionProvider` (`3.50 s`), AST complexity `metrics` (`0.77 s` — which re-parses files with Tree-sitter), and full SQLite rewrite (`1.82 s`). Incremental graph-delta persistence is a primary future optimization.
23. **[Performance — Comparative] Why did enabling multiprocessing (`jobs=4`) make indexing slower on small repos (`109` files) but faster above `550` files?**
    *Answer:* On Windows, `ProcessPoolExecutor` spawns fresh worker processes and pickles `SourceFile` tasks, incurring `~1–2 s` fixed overhead. Empirical `parallel_jobs_scaling` confirmed net slowdowns (`0.22–0.83×` parse speedup) below 300 files and net parse speedups (`1.28–1.32×`) at `553–1,415` files—directly justifying `AUTO_PARALLEL_MIN_FILES = 300`.
24. **[Design Decisions — Critical] What are the three most critical bugs/bottlenecks you found by auditing your own source code?**
    *Answer:* First, Tier-1 files are parsed up to 3× per `index_codebase` run across adapters, `bindings.py`, and `complexity.py`. Second, `compute_function_metrics_for_graph` / `_compute_tfidf_cosines` / `duplicate_functions` perform avoidable repeated traversals ($O(F^2)$ token shingling, full-vocab TF-IDF scan per query). Third, cross-module dict-key mismatches exist between `docs_studio._build_diff_commit_doc` and `analyze_git_impact`, between rule `DEP-002` and `infer_layers`, and between `quiz/engine.py` and `LearnStore.get_progress_summary()`.
25. **[Future Scope — Evaluative] What would you prioritize if given another six months on RepoLens?**
    *Answer:* (1) Single-pass CST reuse across parse/bindings/metrics + true incremental subgraph re-resolution (`diff -> affected subgraph`); (2) SCIP / compiler index ingestion hybridizing exact type resolution alongside Tree-sitter fallback; (3) additional language adapters (`Rust`, `C#`, `Kotlin`); (4) resolving the audited key-schema mismatches (`DEP-002`, `diff_commit`, Leitner quiz reload) and clearing remaining pre-existing `mypy --strict` diagnostics.

# REPOLENS — PHASE 1: COMPLETE PROJECT DISCOVERY, TECHNICAL INVESTIGATION, AND PRODUCT UNDERSTANDING

> **Investigation Scope & Primary Source of Truth:** Repository `https://github.com/Revanth-3995/RepoLens`, branch `feat/repolens-transformation` (HEAD `4195dbc38ac235138d979d1b4cc8b33672bf4eca`, synchronized with `origin/feat/repolens-transformation`), **including** all current uncommitted local working-tree modifications (23 modified tracked files and 13 untracked paths, notably `src/repolens/ask/explainer.py`).  
> **Investigation Mode:** Read-only architectural, source-code, test-suite, and preliminary runtime browser audit. Zero application source files, configurations, themes, or dependencies were modified; zero Git commits/merges/resets were performed.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Compact Project Fact Sheet](#2-compact-project-fact-sheet)
3. [Current Product Capabilities & Three Perspectives](#3-current-product-capabilities--three-perspectives)
4. [Overall System Architecture (High-Level)](#4-overall-system-architecture-high-level)
5. [Key Investigation Findings](#5-key-investigation-findings)
6. [Branch Analysis and Project Evolution](#6-branch-analysis-and-project-evolution)
7. [Complete Technology Stack & Dependency Audit](#7-complete-technology-stack--dependency-audit)
8. [Exhaustive Codebase Investigation & Annotated Directory Tree](#8-exhaustive-codebase-investigation--annotated-directory-tree)
9. [Deep Investigation of Repository Intelligence](#9-deep-investigation-of-repository-intelligence)
10. [Deep Investigation of Retrieval, Ranking, Evidence, and AI/LLM Systems](#10-deep-investigation-of-retrieval-ranking-evidence-and-aillm-systems)
11. [Exact Feature Execution Pipelines, Algorithms & Formulas](#11-exact-feature-execution-pipelines-algorithms--formulas)
12. [Reconstructed System Architecture Diagrams](#12-reconstructed-system-architecture-diagrams)
13. [Data Flow and State Management](#13-data-flow-and-state-management)
14. [Preliminary Live Browser Investigation](#14-preliminary-live-browser-investigation)
15. [Reconstructed Actual User Journeys](#15-reconstructed-actual-user-journeys)
16. [Externally Integrated Functionality & Attribution](#16-externally-integrated-functionality--attribution)
17. [Testing, Linting, Typechecking & Runtime Verification](#17-testing-linting-typechecking--runtime-verification)
18. [Performance, Efficiency, Reliability & Security](#18-performance-efficiency-reliability--security)
19. [Master Feature Inventory](#19-master-feature-inventory)
20. [Master UI Interaction Inventory](#20-master-ui-interaction-inventory)
21. [Master API Inventory](#21-master-api-inventory)
22. [Feature Dependency Matrix](#22-feature-dependency-matrix)
23. [Integration Gap Matrix](#23-integration-gap-matrix)
24. [Hidden and Underutilized Capabilities](#24-hidden-and-underutilized-capabilities)
25. [Verified versus Unverified Functionality](#25-verified-versus-unverified-functionality)
26. [Technical Debt Inventory](#26-technical-debt-inventory)
27. [Preliminary Product Assessment](#27-preliminary-product-assessment)
28. [Targeted Handoff for the Second Investigation](#28-targeted-handoff-for-the-second-investigation)
29. [Unanswered Questions](#29-unanswered-questions)
30. [Investigation Coverage Summary](#30-investigation-coverage-summary)

---

## 1. Executive Summary

**RepoLens** (`v0.1.0`) is an offline-first, deterministic polyglot codebase knowledge-graph indexer, retrieval/evidence engine, documentation generator, and interactive learning/Q&A Studio built in Python (`>=3.11`, tested on `3.13.3`) with a FastAPI + vanilla DOM web frontend (`src/repolens/ui/static/`).

What began on `main` (`116d92b`) as an academic/empirical static-analysis and code-retrieval benchmark platform (Phases 1–5: 7 Tree-sitter language adapters, SQLite WAL Graph IR, 41-feature retrieval ranker `B6`/`B7`, `O17` JSON-Schema evidence bundles, `E8` audit packs, and a 42-repository research corpus) has been heavily expanded on `feat/repolens-transformation` (`9fb4c41` → `4195dbc` + uncommitted local work) into a full multi-surface web application:

- **Public Marketing Landing & Documentation Hub:** `/` (`website.html`) and `/docs` (`docs.html`), sharing a unified light/dark token system (`tokens.css` + `theme.js`).
- **RepoLens Studio (`/app`):** A 3-screen workspace (Intake Landing → Live Indexing Progress → 4-column Studio) supporting three repository intake pipelines (Folder/ZIP upload, In-place Local Folder/File, Optional GitHub OAuth 2.0 / PAT), deterministic Q&A (`src/repolens/ask/`), Hybrid RRF search (`ask/hybrid_rag.py`), Comprehension Cards (`comprehend/cards.py`), Wiki & Documentation Studio (`comprehend/wiki.py`, `docs_studio.py`), Architecture & Layer/Flow/Cycle/ER diagrams (`learn/architecture.py`), Change Impact & Fragility (`learn/impact.py`), 69-rule Health/Security Scanner (`learn/rules/engine.py`), and an Interactive Learning/Interview/Design Workspace (`learn/`).
- **Opt-In Local LLM Layer:** Stdlib-only Ollama integration (`ask/ollama_client.py`) providing optional streaming Q&A synthesis and documentation polishing (`LOCAL_LLM_DRAFT`), strictly gated off under `--offline`.

**Core Architectural Reality:** Beneath the UI, RepoLens has a remarkably strong shared deterministic foundation—almost every product capability reads from the **same canonical `GraphIR` SQLite database (`repolens.db` Schema v3)** and `RetrievalIndex` BM25F cache. However, rapid multi-phase evolution has created **significant vertical fragmentation, duplicate implementations, UI-to-backend schema mismatches, and dead/orphaned controls**:
1. **Three separate function-explanation engines** (`comprehend/cards.py`, `learn/explain_function.py`, and uncommitted `ask/explainer.py`) duplicate AST traversal, source reading, and target matching.
2. **Two separate retrieval pipelines in Q&A vs Search**: `/ask` uses `answer_question()` (`B3`/`B7` + `_rerank_concept_hits`), while `/search/hybrid` uses `hybrid_rag.hybrid_search()` (RRF over `B0+B2+B3+B5`). Neither shares its ranking pipeline with the other, and `/api/v1/projects/{id}/search` + `/bundle` remain orphaned in the backend.
3. **Runtime UI/Backend contract drift and leftover migration artifacts**: Live browser testing confirmed that **Glossary crashes with a JS `TypeError`** (`terms` dict vs array), **System Design expanded cards render blank** (`pr.description` / `cn.body` vs `summary` / `body_markdown`), **Settings `Source:` and `Languages:` pills are hidden by leftover topbar CSS `@media` rules**, `/app?demo=1` jumps from `ask` to `overview` mid-load, and **`#models-modal` / `#btn-models-modal` / `#btn-gh-inspect` / `#btn-recent-top` are dead UI remnants**.
4. **Silent backend rule/quiz bugs**: Rule `DEP-002` (`upward_layer_dep`) never fires due to dict-key mismatch with `architecture.py`; adaptive Leitner quiz scheduling in `quiz/engine.py` always falls back to box `1` due to key mismatch with `LearnStore.get_progress_summary()`; and `diff_stale.py` reads `added_files` which `check_workspace_staleness()` never emits.
5. **Research-vs-Product split**: ~40% of `src/repolens/` (`qa/`, `audit/`, `exp/`, `eval/`, `paper/`, `release/`) is academic benchmark machinery that relies on `[eval]`, `[rank]`, and `[dense]` extras (`numpy`, `matplotlib`, `scikit-learn`, `lightgbm`, `torch`, `sentence-transformers`)—none of which are installed in the active `.venv`, causing 3 test collection errors and 2 `test_paper.py` failures when running `pytest` without exclusions.

---

## 2. Compact Project Fact Sheet

| Attribute | Verified Value / Fact |
|---|---|
| **Project Name & Version** | `repolens` `0.1.0` (`src/repolens/__init__.py:3`, `pyproject.toml:7`) |
| **Repository & Target Branch** | `https://github.com/Revanth-3995/RepoLens` — `feat/repolens-transformation` (`4195dbc`, synced with `origin/feat/repolens-transformation`) |
| **Default Branch (`main`)** | `116d92b` (229 files changed, `+59,291 / -659` lines between `main` and `feat/repolens-transformation`) |
| **Uncommitted Working Tree** | 23 modified tracked files (`+5,473 / -1,425` lines) + 13 untracked paths (incl. `src/repolens/ask/explainer.py`, `tests/unit/test_ask_explainer.py`, docs/paper scripts) |
| **Python Runtime** | Declared `>=3.11`; active `.venv` runs **Python `3.13.3`** on Windows 11 (`10.0.26300-SP0`) |
| **Backend Web Stack** | FastAPI `0.166.0`, Starlette `1.10.0`, Uvicorn `0.56.0`, pure-ASGI security middleware (`_SecurityASGIMiddleware`) |
| **Frontend Web Stack** | Vanilla HTML5 / CSS3 (`tokens.css`, `style.css`, `website.css`) / ES6+ JS (`app.js`, `studio.js`, `learn.js`, `graph.js`, `website.js`, `theme.js`) — zero CDN, zero frameworks, zero `innerHTML` |
| **Parsers & Grammars** | `tree-sitter 0.25.2` + 7 Tier-1 language adapters (`python`, `javascript`, `typescript`/`tsx`, `java`, `go`, `c`, `cpp`) + Python stdlib `ast` |
| **Databases & Persistence** | Per-project `repolens.db` (SQLite WAL Schema `v3`), `cache.db` (parse cache), `learn.db` (SQLite WAL Schema `v2`, 11 tables), `retrieval_cache/` (gzipped pickle BM25F + optional `.emb.npy`), `projects.json` |
| **Retrieval & Features** | `B0` Exact, `B1` BM25, `B2` BM25F, `B3` 1-hop, `B4` PPR, `B4a` File-PPR, `B5` Dense (`intfloat/e5-small-v2`, optional), `Hybrid` RRF (`k=40`), `B6`/`B7`/`B8` LR & LightGBM (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) |
| **Local AI / LLM Support** | Strictly opt-in **Ollama** only (`http://127.0.0.1:11434`, stdlib `urllib.request`); disabled by default & blocked (`HTTP 403`) under `--offline` |
| **CLI Entrypoint** | `repolens` (`repolens.cli:app`, Typer `0.29.3`): 17 top-level commands & 13 nested subcommand groups |
| **Web Server Endpoints** | 6 static/HTML/redirect routes + 89 HTTP API route decorators (95 total FastAPI routes, incl. 8 legacy `/api/*` aliases) |
| **Curated Content Packs** | 316 `draft-needs-review` items (`content_hash = 1eba6fe40bb741b2`): 70 concepts, 160 interview Qs, 69 rules, 10 design prompts, 7 line-template YAML packs |
| **Automated Checks (Current `.venv`)** | `pytest` (ignoring 3 missing-`numpy` files): **204 passed, 2 failed (`matplotlib`), 2 skipped**; `ruff`: **2 errors**; `mypy`: **172 errors in 17 files**; `doctor`/`eval guard`/`content verify`/`qa verify-splits`: **pass** |
| **License Status** | `LICENSE` & `CITATION.cff`: **`OWNERS TO DECIDE`** (external inspirations attributed in `THIRD_PARTY.md`) |

---

## 3. Current Product Capabilities & Three Perspectives

### What Problem RepoLens Solves & Value Proposition
RepoLens solves **offline, deterministic codebase comprehension and structural navigation** without requiring cloud code uploads, target code execution, or mandatory LLMs. It parses a repository once into an immutable, content-addressed SQLite knowledge graph (`GraphIR`) and derives search, Q&A, architecture maps, blast-radius impact, static health rules, wiki/README generation, and guided learning workflows from that graph—optionally layering a local Ollama model on top for prose synthesis.

### Inputs & Outputs
- **Inputs:** Local directories/git repos, single source files, browser folder uploads, `.zip` archives, public/private GitHub URLs (via `owner/repo` or `https://github.com/...` with OAuth/PAT), pre-indexed `repolens.db` files, optional `compile_commands.json`, optional trained ranker JSON (`--model`), and optional local Ollama server (`--ollama-url`, `--ollama-model`).
- **Outputs:** SQLite `repolens.db`, `run_report.json`, `learn.db`, `cache.db`, JSON/GraphML graph exports, `O17` JSON/Markdown evidence bundles, 5-level comprehension cards, multi-page Markdown Wiki + standalone offline HTML viewer + Backstage TechDocs (`mkdocs.yml`), 5 Studio doc templates (`README`, 3-part file blocks, Conventional Commit drafts), JSON/Markdown/SARIF v2.1.0 findings, SVG/Mermaid diagrams, Q&A chat exports (MD/JSON), TREC retrieval runs, and LaTeX paper/release bundles.

### Primary vs. Secondary Use Cases
- **Primary (Product UI & Core CLI):** Indexing unfamiliar polyglot codebases, asking source-grounded structural/flow/hotspot questions (`Ask`), searching via BM25F/graph/hybrid RRF, inspecting call/import/inheritance neighborhoods, checking change blast radius (`Impact`) and static health/security findings (`Improve`), generating/browsing repository documentation (`Repo Docs`), and onboarding/interview prep (`Learn`).
- **Secondary (Research & Evaluation CLI):** Benchmarking RepoLens against `universal-ctags`, `ripgrep`, `lizard`, `radon`, `PyCG`, and Aider-style PPR across 42 pinned repositories; training/evaluating 41-feature LightGBM/LR rankers; running `E8` evidence-validity audits; and generating verified LaTeX paper tables/macros.

### Three Perspectives

1. **Non-Technical User Perspective:**  
   RepoLens acts as a private, local "interactive map and handbook" for a software project. You can drop in a `.zip` file, pick a folder on your computer, or connect GitHub, and RepoLens turns the code into readable summaries, clickable diagrams, a searchable Q&A assistant, a documentation site, and guided study lessons—all running on your own machine without sending code to external AI services unless you explicitly connect a local AI tool.

2. **Developer Perspective:**  
   RepoLens is a zero-execution polyglot static analyzer (Python, JS/TS, Java, Go, C, C++ + Tier-0 text) and retrieval studio. It extracts symbols, signatures, docstrings, cyclomatic/nesting complexity, `CALLS`/`IMPORTS`/`INHERITS`/`IMPLEMENTS`/`TESTS`/`REFERENCES` edges, and PageRank architectural hubs into SQLite. From that snapshot, you get a regex-routed Q&A engine backed by AST/control-flow synthesis (`explainer.py`), hybrid RRF code search, k-hop file/symbol blast-radius and `git diff` impact analysis, 69 static lint/security/maintainability rules with SARIF export, auto-generated `README`/commit/Wiki docs, and an opt-in streaming Ollama draft layer.

3. **Software Architect Perspective:**  
   RepoLens implements a deterministic `ingest -> tree-sitter/AST extract -> GraphIR build -> Tier-2 symbol/type/CHA resolution -> metrics -> SQLite WAL` pipeline (`pipeline.py`), identified end-to-end by a canonical `graph_hash`. Around `repolens.db` (Schema v3), six sibling subsystems operate (`retrieve/`, `features/`+`rank/`, `evidence/`, `comprehend/`, `learn/`, `ask/`) plus an ASGI-hardened FastAPI server (`ui/server.py`) managing `projects.json`, `learn.db` (Schema v2), and `IndexJobManager` daemon threads. However, while the **storage core is unified**, the **application layer evolved additively**: several modules duplicate AST parsing (`learn/explain_function.py`, `ask/explainer.py`, `comprehend/cards.py`), target lookup, and PageRank; `ask` and `hybrid_rag` run divergent search/ranking pipelines; and `learn.js`/`studio.js`/`app.js` communicate via DOM mutations and synthetic `.click()` calls rather than a shared frontend state store.

### Verified Functionality vs. Aspirational / Stale Claims
| Claim / Feature | Where Claimed | Verified Reality in Code & Runtime |
|---|---|---|
| **"Zero LLMs anywhere"** | `README.md:5`, `SECURITY.md:4`, `UI_GUIDE.md:3` | **Partially outdated:** Core indexing, retrieval, evidence, cards, and default Q&A are 100% deterministic/zero-LLM, **but** `ask/ollama_client.py` + `server.py` + `studio.js` implement opt-in local Ollama synthesis & doc polishing (`local_llm` mode, gated off by `--offline`). |
| **GitHub OAuth + PAT intake** | `README.md:35-42`, `index.html:193-210` | **Implemented in code, unconfigured by default:** Without `REPOLENS_GITHUB_CLIENT_ID`/`SECRET`, `Connect GitHub` remains the primary CTA and displays an error when clicked; PAT fallback works (tested via stub servers). |
| **Learned Ranker `B7` in Product** | `README.md:51`, `ui/cli.py:162`, `index.html:1033` | **Conditional / CLI-gated:** `B7` works in `ask/answer.py` **only** if `repolens ui --model <path>` is passed **and** `[rank]` (`numpy`, `scikit-learn`, `lightgbm`) is installed (currently **not installed** in `.venv`). |
| **Dense Semantic Retrieval `B5`** | `README.md:6`, `studio.js`, `hybrid_rag.py` | **Disabled in current `.venv`:** `[dense]` (`torch`, `sentence-transformers`, `numpy`) is not installed; UI disables `B5` option and `B5` silently falls back to `B3`. |
| **Docker Deployment** | `Dockerfile` | **Untested template:** Header explicitly warns `# UNTESTED: Docker daemon is not available on the current Windows build machine.` |
| **Phase 4 Final Evaluation (`TEST=8`)** | `README.md:77`, `REPRODUCE.md:42-50` | **Blocked/Gated:** `repolens exp check-preconditions` fails 4 of 5 checks (`bench/FROZEN.lock` missing, `bench/labels/final.jsonl` missing, `ANALYSIS_PLAN.md` unsigned `PENDING`, git dirty). |
| **Glossary & System Design Notes in UI** | `index.html`, `learn.js` | **Broken / Partially broken at runtime:** Glossary throws JS `TypeError` on `dict.slice`; System Design expanded prompts/concepts render blank due to field-name mismatches. |

---

## 4. Overall System Architecture (High-Level)

RepoLens comprises **four runtime layers** plus an **offline research/evaluation harness**:

1. **Core Analysis & Storage Layer (`ingest`, `adapters`, `graph`, `resolve`, `metrics`, `store`, `pipeline.py`):** Deterministic CLI/library pipeline converting source trees into `repolens.db` (SQLite WAL v3) and `cache.db` (incremental parse cache).
2. **Intelligence & Retrieval Engines (`retrieve`, `features`, `rank`, `evidence`, `comprehend`, `learn`, `ask`):**
   - *Indexing & Search:* `RetrievalIndex` (BM25F), `FunctionGraphAdj` (PPR), optional `DenseIndex` (`B5`), `FeatureExtractor` (41 features), `TrainedRanker` (`B6`/`B7`), `hybrid_rag` (RRF).
   - *Explanation & Documentation:* `evidence` (`O17` bundles), `comprehend` (5-level cards, Wiki, TechDocs, Docs Studio), `learn` (line/function/class/file/module lessons, architecture/layer/flow/ER diagrams, impact/diff/staleness, 69 Improve rules, quiz/interview/design), and `ask` (regex router, AST/flow `explainer.py`, deterministic Q&A, optional `ollama_client.py`).
3. **Web Server & Security Layer (`ui/cli.py`, `ui/server.py`, `ui/intake.py`, `ui/jobs.py`, `ui/security.py`, `ui/storage.py`):** FastAPI + Uvicorn with pure-ASGI `_SecurityASGIMiddleware` (Host/Origin/CSRF/CSP/rate-limit/remote-token), `ProjectStore` (`projects.json`), `IndexJobManager` background threads, and `LearnStore` (`learn.db` v2).
4. **Static Frontend (`ui/static/`):** Three HTML entrypoints (`/`, `/app`, `/docs`) served with server-injected CSRF & config metadata, zero external CDNs, and three Studio JS controllers (`app.js`, `learn.js`, `studio.js`) plus `graph.js` and `theme.js`.
5. **Research & Academic Tooling (`qa`, `audit`, `exp`, `eval`, `paper`, `release`, `corpus`, `bench`):** Strictly CLI-driven; not loaded by the web UI except `eval/tools/pycg_provider.py` if `--providers pycg` is requested.

---

## 5. Key Investigation Findings

1. **Uncommitted Work Is Substantial & Architecturally Pivotal:** `src/repolens/ask/explainer.py` (931 lines, untracked) plus 890 diff lines in `ask/answer.py` completely overhaul deterministic Q&A from metadata summaries into AST- and control-flow-grounded prose, while uncommitted `ui/` changes add GitHub OAuth 2.0 and major website/Studio restyling. Any audit ignoring the dirty working tree would mischaracterize the current product.
2. **Unified Data Core, Fragmented Intelligence Layer:** `repolens.db` is genuinely shared across almost every feature, **but** higher-level engines (`comprehend`, `learn`, `ask`) re-parse ASTs, re-read disk source files, re-compute PageRank, and re-implement symbol matching independently.
3. **Cohesive Product Shell with Leftover Migration Seams:** Stage-2 unification consolidated `/` + `/app` + `/docs`, yet left dead modals (`#models-modal`), dead buttons (`#btn-recent-top`, `#btn-models-modal`, `#btn-gh-inspect`), hidden Settings pills (`#top-proj-source`/`#top-proj-langs`), stale E2E Playwright selectors (`test_ui_browser_e2e.py`), and outdated docs (`SECURITY.md`, `UI_API.md`, `LEARN_ARCHITECTURE.md`).
4. **Real Bugs Caught by Cross-Checking Backend vs. Frontend & Engines:**
   - **Glossary crash** (`learn.js:989` vs `glossary.yaml` dict).
   - **System Design blank accordions** (`learn.js:1044, 1057-1061` vs `design_prompts.yaml` & `list_concept_notes()`).
   - **Silent rule `DEP-002` failure** (`rules/engine.py:441` reads `from_file`/`to_file`/`text` vs `architecture.py` emitting `src_file`/`dst_file`/`observation`).
   - **Broken adaptive Leitner quiz scheduling** (`quiz/engine.py:428-432` reads `quiz_items`/`question_id`/`leitner_box` vs `LearnStore` returning `quiz_progress`/`question_key`/`box`), plus mismatched layer/role distractor strings.
   - **Stale `added_files` check in `diff_stale.py`** (`check_workspace_staleness` never returns `added_files`).
   - **Studio `/app?demo=1` post-load tab jump** (`ask` → `overview`) and hidden sidebars leaving `/source` fetches invisible.
5. **Security Posture Is Strong on Intake, With Two Specific Gaps:** Path traversal, zip-bombs, symlinks, CSRF, Origin, Host, CSP, and GitHub URL/token redaction are rigorously hardened, **but** (a) `validate_ollama_url` allows non-loopback HTTP(S) URLs (SSRF vector when not `--offline`), and (b) `--allow-remote` token enforcement is bypassed on `/static/*`, `/studio`, and `/github` and uses non-constant-time `!=` on HTML routes.
6. **Optional Extra Split Affects Tests & Runtime Capabilities:** In `.venv`, `[ui]` and `[dev]` (minus `pre-commit`) are installed, while `[eval]`, `[rank]`, `[dense]`, and `playwright` are absent. Consequently, `B5` dense vectors, `B6`/`B7` rankers, `paper` figure generation, and 3 `numpy`-dependent test files cannot run in the current environment.

---

## 6. Branch Analysis and Project Evolution

### Git Verification & Synchronization Status
| Check | Observed Value |
|---|---|
| **Active Branch** | `feat/repolens-transformation` (tracking `origin/feat/repolens-transformation`) |
| **Local HEAD Commit** | `4195dbc38ac235138d979d1b4cc8b33672bf4eca` — *"Simplify RepoLens landing page into 6-section SaaS marketing experience"* (2026-12-11) |
| **Remote `origin/feat/repolens-transformation`** | `4195dbc38ac235138d979d1b4cc8b33672bf4eca` (**synchronized**; 0 ahead, 0 behind at commit level) |
| **Default Branch (`main`)** | `116d92b` — *"Remediate audit OD-1..OD-4: restore 41-feature schema v1.0.2, lock spdlog TEST exception, refresh dev closeout/controls, expand Go/C/C++ resolver fixtures"* |
| **Diff Scope (`main..feat/repolens-transformation`)** | **229 files changed**, `+59,291 / -659` lines (`152` files in `src/`, `tests/`, `pyproject.toml`, `README.md`, `CHANGELOG.md`, `THIRD_PARTY.md`: `+34,944 / -657` lines) |
| **Uncommitted Local Changes** | **23 modified tracked files** (`+5,473 / -1,425` lines) + **13 untracked files/dirs** |

### Commits on `feat/repolens-transformation` Beyond `main`
1. **`9fb4c41` (2026-12-10):** *"Transform RepoLens with public website, unified Studio UI, repository intelligence, and native product terminology"* — Introduced Phases 6 & 7 and Stage-2 4-repo integration: `ask/`, `learn/`, `comprehend/{wiki,docs_studio}.py`, `ui/{intake,jobs,security,storage}.py`, major `ui/server.py` expansion (`+2,400+` lines), `website.{html,css,js}`, `docs.html`, `learn.js`, `studio.js`, `tokens.css`, `theme.js`, `docs/` architecture/audit reports, `docs/paper_source/`, and 8 new unit/integration test files.
2. **`4195dbc` (2026-12-11):** *"Simplify RepoLens landing page into 6-section SaaS marketing experience"* — Reworked `website.{html,css,js}`, `docs.html`, and `app.js` (`+1,603 / -2,417` lines).

### Uncommitted Local Development Changes (Current Primary Source of Truth)
- **Q&A & Explainer Overhaul (Untracked + Modified):**
  - **New `src/repolens/ask/explainer.py` (931 lines)** + **`tests/unit/test_ask_explainer.py`**: Deterministic Python `ast` + Tree-sitter multi-language function implementation explainer, algorithmic pattern detectors (worklist DFS, byte decoding/parsing, filtered loop), call categorization, call-site line snippet extraction, test assertion summarization, and 4-hop upstream / 2-hop downstream static execution flow builder.
  - **`src/repolens/ask/answer.py` (`890` diff lines):** Integrates `explainer.py`, adds `_rerank_concept_hits()` (`_GENERIC_ACTION_STEMS`, `_is_test_path`), enhances `OVERVIEW`, `HOTSPOTS:complex`, `TESTS`, `CALLERS`, `CALLEES`, `CONCEPT`, and merges `EXPLAIN`/`FLOW`.
  - **`src/repolens/ask/rules.yaml` & `router.py`:** Adds `FLOW` intent (priority `58`), broadens `OVERVIEW`/`EXPLAIN` regexes, handles multi-group `target*` captures.
  - **`src/repolens/ask/hybrid_rag.py`:** Improves pronoun/caller follow-up rewriting (`_NON_FOLLOWUP_PHRASE_RE`, `_CALLER_FOLLOWUP_RE`, drops `primary_file` fallback).
  - **`src/repolens/retrieve/stoplists.json`:** Doubles `query_stop` from 34 to 69 natural-language query boilerplate words (automatically invalidating BM25 caches via `get_tokenizer_hash()`).
- **GitHub OAuth 2.0 & Windows Picker Fixes:**
  - **`src/repolens/ui/security.py` (+51):** Adds `_OAuthStateEntry` and `OAuthStateStore` (single-use atomic CSRF state, 600s TTL).
  - **`src/repolens/ui/intake.py` (+104/-?):** Adds `GitHubClient.exchange_oauth_code()`, repo `visibility` filtering + `has_more` pagination in `list_user_repos()`, and Windows `AllowSetForegroundWindow(-1)` + `root.lift()`/`focus_force()` in `pick_local_folder()`.
  - **`src/repolens/ui/server.py` (+133/-?):** Adds `GET /api/v1/intake/github/oauth/{start,callback}`, `oauth_configured` in `/github/status`, and `visibility` in `/github/repos`.
- **Major Frontend & Landing Page Evolution:**
  - `src/repolens/ui/static/{website.html,website.css,website.js}` (+2,351+ diff lines): Expanded `website.html` back into a 9-section interactive product showcase (interactive System Map SVG, Convergence SVG, 3-pillar showcase, 4-step stepper, offline proof SVG, comparison table, FAQ).
  - `src/repolens/ui/static/{index.html,app.js,style.css,tokens.css,studio.js,graph.js,learn.js}`: Restructured Studio topbar/Activity Rail (`Explore`, `Understand`, `Analyze`, `Learn`, `Settings`), moved Models workbench inside `<details id="settings-advanced-ai">`, added OAuth Connect UI, and updated `test_ui.py`, `test_ui_github.py`, `test_qa.py`, `test_transformation_features.py`.
- **Untracked Docs & Paper Tooling:** `REPOLENS_MASTER_DOCUMENTATION.md`, `RepoLens_COMPLETE_PROJECT_STUDY_GUIDE.md`, `docs/CORPUS_REPOSITORIES.md`, `docs/REPOLENS_PAPER_MASTER.md`, `docs/ieee_paper_final/`, `docs/paper_source/_build/`, and `docs/paper_source/calc/{assemble_and_audit_master.py,calc_product_inventory.py,generate_product_appendices.py,verify_master_numbers.py,out/product_inventory.json}`.

### Integration Issues & Incomplete Transformation Work Introduced During Evolution
1. **UI Refactoring Left Dead Markup, Stale CSS, & Dead JS Constants:** Moving `#models-workbench-root` into Settings and `#top-proj-source`/`#top-proj-langs` out of the topbar left `#models-modal` unreachable, `#btn-models-modal` / `#btn-gh-inspect` / `#btn-gh-preview-tree` / `#gh-tree-preview` referenced in `app.js` without DOM nodes, `#top-proj-source`/`#top-proj-langs` hidden under `<=1480px`/`<=1360px` CSS rules, and `SHOW_AI_CONFIG_UI = false` dead in `app.js`.
2. **Stale Tests & Outdated Docs:** `tests/integration/test_ui_browser_e2e.py` tests pre-`4195dbc` / pre-Activity-Rail DOM selectors; `SECURITY.md`, `UI_GUIDE.md`, `UI_API.md`, `LEARN_API.md`, `LEARN_ARCHITECTURE.md`, and `ROUTING_AND_NAVIGATION_MAP.md` lag behind uncommitted OAuth/Ollama/Settings changes.
3. **Coexistence of Old & New Backends:** Legacy `/api/{health,stats,tree,search,bundle,card,neighbourhood,source}` aliases and `GET .../search` + `GET .../bundle` coexist alongside `POST .../search/hybrid`; `comprehend/cards.py`, `learn/explain_*`, and `ask/explainer.py` coexist as three parallel explanation layers.
4. **Lint & Strict Typecheck Drift:** `ruff check` currently fails with 2 errors (`ui/server.py` import sorting, `test_ui_github.py` unused loop var) and `mypy src` reports 172 strict-mode errors concentrated in new `learn/` and `ask/` modules.

---

## 7. Complete Technology Stack & Dependency Audit

### Actively Used Core & Runtime Technologies
| Technology | Declared Constraint | Verified Installed (`.venv`) | Role, Dependents & Interactions |
|---|---|---|---|
| **Python** | `>=3.11` | `3.13.3` | Primary language for CLI, parsers, graph IR, retrieval, FastAPI backend, tests. |
| **SQLite (stdlib `sqlite3`)** | Built-in | `3.49.1` (WAL mode) | Stores `repolens.db` (Schema v3), `cache.db`, and `learn.db` (Schema v2). |
| **Tree-sitter (`tree-sitter`)** | `>=0.24.0,<0.26.0` | `0.25.2` | Offline CST parsing + `.scm` S-expression queries (`adapters/`, `metrics/complexity.py`, `resolve/bindings.py`, `learn/explain_line.py`, `ask/explainer.py`). |
| **7 Tree-sitter Grammars** | `>=0.23.1..23.6` | `py 0.25.0`, `js 0.25.0`, `ts 0.23.2`, `java 0.23.5`, `go 0.25.0`, `c 0.24.2`, `cpp 0.23.4` | Compiled offline C grammars powering all 7 Tier-1 adapters + TSX. |
| **Python stdlib `ast`** | Built-in | `3.13.3` | Enriches Python CST (`python_adapter.py`), binding/type extraction (`bindings.py`), and `ask/explainer.py`. |
| **Typer** | `>=0.15.0` | `0.29.3` (uses `click 8.5.1`, `rich 15.0.0`) | CLI framework (`repolens.cli:app` and 13 sub-apps). |
| **PyYAML** | `>=6.0.2` | `6.0.4` | Parses `decision_points.yaml`, `ask/rules.yaml`, `evidence/templates/en.yaml`, `learn/data/**/*.yaml`, `corpus/manifest.yaml`. |
| **pathspec** | `>=0.12.1` | `1.1.1` | Hierarchical `.gitignore` matching during discovery (`ingest/ignore.py`) and local pre-scan (`ui/intake.py`). |
| **jsonschema** | `>=4.23.0` | `4.26.0` | Validates every `O17` evidence bundle against Draft 2020-12 `evidence/schema.json`. |
| **FastAPI / Starlette / Uvicorn** (`[ui]`) | `fastapi>=0.115.0`, `uvicorn>=0.32.0` | `fastapi 0.166.0`, `starlette 1.10.0`, `uvicorn 0.56.0` | Serves web UI, 63 API endpoints, pure-ASGI security middleware, NDJSON streaming (`ui/server.py`, `ui/cli.py`). |
| **httpx** (`[ui]`) | `>=0.27.0` | `0.29.0` | Declared in `[ui]`, **imported only in `tests/`** (`test_ui_intake_security.py`, `test_ui_scale.py`), not in `src/`. |
| **Vanilla HTML5 / CSS3 / JS + SVG** | In-repo | Zero external deps | Frontend SPA (`index.html`), landing (`website.html`), docs (`docs.html`), SVG graph (`graph.js`), CSS design tokens (`tokens.css`). |
| **Ollama HTTP API** (optional external daemon) | Local HTTP(S) | External (optional) | Accessed solely via stdlib `urllib.request` in `ask/ollama_client.py` (`/api/tags`, `/api/generate`). |
| **Git & Tkinter** (system/stdlib) | External `git`, Python `tkinter` | System-dependent | Optional offline `.git/HEAD` read (`ingest/discovery.py`), `git diff` (`learn/impact.py`), GitHub shallow clone (`ui/intake.py`), native folder picker subprocess (`ui/intake.py`). |

### Optional Extras Missing in Current `.venv` (vs. `pyproject.toml` & `requirements-export.txt`)
| Extra / Tool | Packages (`pyproject.toml` / `requirements-export.txt`) | `.venv` Status | Impact of Absence |
|---|---|---|---|
| **`[rank]`** | `numpy` (`2.5.5`), `scikit-learn` (`1.9.1`), `lightgbm` (`4.7.0`) | **Not installed** | Disables `rank/learners.py`, `rank/cv.py`, `exp/stats.py`, `exp/runner.py`, UI `--model` `B7`, and blocks collection of 3 `pytest` files. |
| **`[eval]`** | `psutil` (`7.2.2`), `networkx` (`3.7`), `matplotlib` (`3.11.2`), `scipy` (`1.18.1`), `lizard` (`1.26.1`), `radon` (`6.0.1`) | **Not installed** | Causes `test_paper.py` (2 tests) to fail on `matplotlib`; disables `eval/runner.py`, `eval/report.py`, `exp/report.py`, `aider_wrapper.py`. |
| **`[dense]`** | `torch` (`2.15.0+cpu`), `sentence-transformers` (`6.3.0`), `numpy` (`2.5.5`) | **Not installed** | Disables `B5` (`intfloat/e5-small-v2`), `DenseIndex`, `B6d`/`B8`; UI disables `B5` option and falls back to `B3`. |
| **`[dev]`** | `pytest` (`9.2.0`), `ruff` (`0.17.6`), `mypy` (`2.4.1`), `types-PyYAML` (`6.0.12.20261122`), `pre-commit` (`4.7.0`) | All installed **except `pre-commit`** | Test/lint/typecheck work; `pre-commit` hooks not runnable from `.venv`. |
| **External Eval CLIs** | `universal-ctags` (`v6.1.0`), `ripgrep` (`v16.0.0`), `PyCG` (`v0.0.8` in `.eval_venvs/pycg`), `scip-*`, `playwright` | Partial (`.eval_venvs` exists; `playwright` missing) | `test_ui_browser_e2e.py` & `test_ui_scale.py` Playwright tests skip; `scip_wrapper.py` is probe-only. |
| **Transitive / Unused in `requirements-export.txt`** | `Jinja2`, `ast_serialize`, `opentelemetry-api`, `transformers`, `huggingface_hub`, `pydantic`, `rich`, `httpx2`, `httpcore2` | `ast_serialize`, `opentelemetry-api`, `pydantic`, `rich` present in `.venv` | **None** of `Jinja2`, `ast_serialize`, `opentelemetry-api`, `transformers`, `huggingface_hub`, `pydantic`, or `rich` are directly imported in `src/` or `tests/`. |

---

## 8. Exhaustive Codebase Investigation & Annotated Directory Tree

### Annotated Workspace Tree
```text
Repolens/
├── pyproject.toml                 # Hatchling build, deps/extras ([dev,eval,rank,dense,ui,all]), ruff/mypy/pytest config
├── Makefile                       # sync, test, lint, typecheck, check, paper, repro-small, all-checks, clean
├── Dockerfile                     # UNTESTED python:3.11-slim template installing .[ui,rank,eval] + git/rg/ctags
├── REPRODUCE.md / THIRD_PARTY.md / CHANGELOG.md / CITATION.cff / LICENSE / requirements-export.txt
├── bench/                         # 42-repo corpus benchmark DBs (bench/dbs/*), splits.json, questions/, weak/, test_access.log (0 B)
├── corpus/                        # manifest.yaml, manifest.lock.json, fetch.py (42 pinned repos; repos/ gitignored/local)
├── docs/                          # Phase 6-7 & Stage-2 reports, API/UI/Security docs, screenshots (docs/img/), paper_source/
├── paper/                         # IEEE-style LaTeX manuscript, generated/numbers.tex, claims_register.csv, figures/
├── results/                       # Phase 2, 3, 4, 6, 7 & audit outputs (CSV/TeX/JSON/figures/AUDIT_REPORT.md)
├── tests/                         # 32 unit test files, 10 integration test files, fixtures/
└── src/repolens/
    ├── __init__.py                # __version__ = "0.1.0"
    ├── config.py                  # IndexConfig, BUILTIN_IGNORE_{DIRS,FILENAMES,SUFFIXES}, defaults (1 MiB, seed=42)
    ├── pipeline.py                # index_codebase(): ingest -> cache/parallel parse -> GraphIR -> resolve -> metrics -> SQLite
    ├── cli.py                     # Root Typer CLI (`repolens`), registers 17 commands & 13 subcommand groups
    ├── demo_repo/                 # Bundled 5-file polyglot sample (README.md, go/router.go, js/client.js, python/{auth,service}.py)
    ├── ingest/                    # File discovery, gitignore/built-in ignore, decoding, language/header detection, SourceReader
    ├── adapters/                  # 7 Tree-sitter language adapters + queries/*.scm + ts_utils.py
    ├── graph/                     # GraphIR dataclasses, enums, deterministic SHA-256 IDs & graph_hash, Phase-1 builder & imports
    ├── resolve/                   # Tier-2 providers (native, naive_name), bindings, SymbolTable (MRO/CHA), stdlib, tsconfig/compile_commands
    ├── metrics/                   # Tree-sitter cyclomatic/nesting complexity (decision_points.yaml), LOC, StageMemorySampler, RunReport
    ├── store/                     # SQLiteStore (Schema v1->v3 migrations), ParseCache (cache.db), degrade/shuffle edge views, queries
    ├── retrieve/                  # Code tokenizer/Porter stemmer/stoplists, RetrievalIndex (B0/B1/B2), FunctionGraphAdj (B3/B4/B4a), DenseIndex (B5), pool
    ├── features/                  # Frozen 41-feature schema v1.0.2 (L1-L8, C1-C12, G1-G14, R1-R7), pure lexical & graph extractors
    ├── rank/                      # LR & LightGBM rankers, repo-grouped nested CV, dataset builder, feature families (B6/B7/B8)
    ├── evidence/                  # O17 JSON Schema v1.0.0 evidence bundles, 3-hop BFS path finder, en.yaml templates, stats
    ├── ask/                       # Intent router (rules.yaml), answer.py, explainer.py (untracked), hybrid_rag.py (RRF), ollama_client.py
    ├── comprehend/                # 5-level comprehension cards, Markdown renderer, Wiki + TechDocs + offline HTML, Docs Studio, `explain` CLI
    ├── learn/                     # LearnStore (learn.db v2), architecture/diagrams, impact/diff_stale, artifacts, line/fn/file lessons, rules, quiz/interview/design, 316 content items
    ├── ui/                        # FastAPI server.py, intake.py, jobs.py, security.py, storage.py, cli.py, static/{12 web assets}
    ├── qa/                        # Research-only: O1/O2 split locks, blind QA annotation packs, weak supervision
    ├── audit/                     # Research-only: E8 stratified evidence-validity audit sampling, HTML/JSONL packs, scoring
    ├── exp/                       # Research-only: Phase 4 E1-E9 & X1-X8 experiments, Task F guards, stats, closeout.py
    ├── eval/                      # Research-only (except pycg_provider.py): Phase 2-3 eval runners, tool wrappers, micro-suite
    ├── paper/                     # Research-only: LaTeX macro/figure generator (`numbers.tex`) & consistency checker
    └── release/                   # Research-only: O22 clean release zip/tar & requirements-export builder
```

### Module-by-Module Inventory (Active vs. UI-Exposed vs. Legacy/Unused)

#### A. Core Analysis, Graph, Resolution, Metrics & Storage
| Module | Purpose & Key Symbols | Callers / Consumers | UI-Exposed? | Status |
|---|---|---|---|---|
| `config.py` | `IndexConfig`, ignore sets (27 dirs, 16 filenames, 62 suffixes), `DEFAULT_MAX_FILE_SIZE_BYTES = 1 MiB` | `cli.py`, `pipeline.py`, `ingest/` | Indirect (intake config uses `BUILTIN_IGNORE_*`) | Active (`extra_ignore_dirs`, `respect_gitignore`, `macro_ignore` not on `cli.py`) |
| `pipeline.py` | `index_codebase()`, `AUTO_PARALLEL_MIN_FILES = 300`, `_worker_extract`, `_apply_storage_toggles` | `cli.py`, `ui/server.py`, `ui/jobs.py` | Yes (via Intake/Reindex) | Active (`edge_providers` hook unused by CLI/UI) |
| `cli.py` | `app`, `cmd_index`, `cmd_resolve`, `cmd_metrics`, `cmd_degrade`, `cmd_stats`, `cmd_export`, `cmd_symbols`, `cmd_version`, `cmd_doctor`, `cmd_bench`, `cmd_eval_guard`, `cmd_graph_shuffle`, `cmd_impact`, `cmd_wiki` | Entrypoint `repolens` | No (CLI root) | Active |
| `ingest/discovery.py` | `discover_codebase()`, `read_git_commit_offline()`, symlink-loop & size/binary guards | `pipeline.py` | Yes | Active |
| `ingest/ignore.py` | `IgnoreMatcher` (hierarchical `.gitignore` + built-ins), `is_test_path()` | `discovery.py`, `ui/intake.py` | Yes | Active |
| `ingest/decoding.py` | `is_binary_bytes()` (8 KiB NUL / >30% control), `decode_bytes()` (`utf-8`→`cp1252`→`latin-1`) | `discovery.py` | Indirect | Active (no dedicated unit test) |
| `ingest/language.py` | `detect_language()` (filenames, `.h` 32 KiB C++ heuristic, 46 exts, shebangs) | `discovery.py` | Indirect | Active |
| `ingest/snapshot.py` | `build_snapshot_record()` | `graph/builder.py` | Indirect | Active |
| `ingest/source_reader.py` | `SourceReader.read_bytes()`, `read_text()` (SHA-256 hash verification) | `retrieve/universe.py`, `evidence/builder.py` | Yes (verified excerpts) | Active |
| `adapters/base.py` & `registry.py` | `LanguageAdapter`, `ExtractedFacts`, `AdapterRegistry` (7 Tier-1 adapters) | `pipeline.py`, `cli.py` | Indirect | Active (`EdgeProvider` protocol unused in default flow) |
| `adapters/ts_utils.py` | `get_ts_language`, `make_parser`, `load_query`, `run_query`, `node_span`, `get_grammar_versions` | All adapters, `bindings.py`, `complexity.py`, `explain_line.py`, `explainer.py` | Yes | Active |
| `adapters/{python,js_ts,java,go,c_cpp}_adapter.py` | Tree-sitter CST extraction + Python `ast` enrichment + C/C++ `neutralise_macros_preserve_offsets` | `AdapterRegistry` | Indirect (index stage) | Active |
| `graph/{enums,ir,ids,imports,builder}.py` | `GraphIR`, 7 node/edge enums, length-prefixed SHA-256 IDs, canonical `graph_hash`, `RepoImportIndex`, `build_graph()` | All downstream subsystems | Yes (universal data core) | Active |
| `resolve/bindings.py` | `extract_file_bindings()` across 5 language families (`FileBindings`) | `native_provider.py` | Indirect | Active (contains dead `_scope_for_ast`, always-`None` `_match_qname_by_line`, double Python `ast.parse`, unused `using_namespaces`) |
| `resolve/symbol_table.py` | `SymbolTable` (Python C3 MRO, DFS MRO, CHA subtypes, package maps) | `native_provider.py` | Indirect | Active (`update_inheritance_edge` unused) |
| `resolve/project_config.py` | Relaxed JSON parser, `tsconfig.json` `paths`/`extends`, `package.json` workspaces, `compile_commands.json` `-I` | `native_provider.py` | Indirect | Active |
| `resolve/stdlib_data.py` | Stdlib/builtin tables for Python 3.13, Node 20/22, Java, Go 1.22, C11/C++20 | `native_provider.py` | Indirect | Active |
| `resolve/native_provider.py` | `NativeResolutionProvider` (imports, inheritance, calls, 1-hop return types, Go structural `IMPLEMENTS`, C++ test macros, `REFERENCES`, `TESTS`) | `ProviderRegistry` | Yes (`edge_view=native`) | Active (`_follow_reexport` is stub `[]`; `fallback_name_match="all"` unimplemented) |
| `resolve/naive_provider.py` | `NaiveNameProvider` (bare-identifier `CALLS` baseline) | `ProviderRegistry` | Yes (`edge_view=naive_name`) | Active |
| `resolve/registry.py` | `ProviderRegistry`, `resolve_graph_in_memory()`, `resolve_database()` | `pipeline.py`, `cli.py` | Indirect | Active (`_check_resolved_invariant` unused) |
| `metrics/{complexity,loc,memory,timer,report}.py` | `compute_function_metrics_for_graph()` (`decision_points.yaml`), `count_loc()`, `StageMemorySampler`, `StageTimer`, `build_run_report()` | `pipeline.py`, `cli.py`, `features/` | Partial (complexity shown in cards/hotspots; `repolens.metrics` never imported by `ui/`) | Active |
| `store/{schema,migrations,sqlite_store,parse_cache,queries,degrade,views}.py` | SQLite WAL v3 DDL, `SQLiteStore`, `ParseCache` (`cache.db`), `degrade_snapshot_edges()`, `shuffle_snapshot_edges()`, `load_graph_for_edge_view()` | Almost all packages & `ui/server.py` | Yes (`load_graph_for_edge_view`) | Active (`degrade`/`shuffle` are CLI/eval-only) |

#### B. Retrieval, Features, Ranking, Evidence & Research Harnesses
| Module | Purpose & Key Symbols | Callers / Consumers | UI-Exposed? | Status |
|---|---|---|---|---|
| `retrieve/{tokenizer,universe,bm25,systems}.py` | Code tokenizer + `stoplists.json` (uncommitted edits), `RetrievalDoc`, `RetrievalIndex` (`B0`–`B2`), `FunctionGraphAdj` (`B3`, `B4`, `B4a`) | `ui/server.py`, `ui/jobs.py`, `ask/`, `evidence/`, `features/`, `rank/`, `eval/` | Yes | Active |
| `retrieve/dense.py` | `DenseIndex` (`B5`, `intfloat/e5-small-v2`), `detect_dense_availability`, `score_pool_dense`, `benchmark_dense_proxy` | `ui/server.py`, `rank/`, `qa/`, `retrieve/cli.py` | Partial (gated on `[dense]`) | Inactive in current `.venv` (falls back to `B3`) |
| `retrieve/{pool,trec,tune,cli}.py` | `build_candidate_pool()` (`max=300`), TREC I/O, TRAINVAL grid-search, CLI | `features/`, `rank/`, `exp/`, `cli.py` | Pool only if `--model` loaded | CLI/research-only (`tune`, `trec`, `cli`) |
| `features/{schema,lexical,graph_features,extractor,cli}.py` | Frozen 41-feature schema `1.0.2` (`81860d5e8db45b9e`), pure lexical & graph extractors | `evidence/` (`compute_lexical_context`), `rank/`, `exp/`, `ui/server.py` (`feature_schema_hash`) | Partial (`--model` `B7` in Ask) | Active (full extractor gated on `--model` or CLI) |
| `rank/{families,learners,dataset,cv,cli}.py` | `TrainedRanker` (LR & LightGBM), `run_nested_cv`, `score_repo_queries_with_ranker` | `ui/server.py`, `ask/answer.py`, `evidence/builder.py` (`family_of_feature`), `exp/` | Partial (`--model` `B7` in Ask) | Inactive in `.venv` (`[rank]` missing); CV/training CLI-only |
| `evidence/{builder,paths,render,stats,cli}.py` | O17 JSON Schema v1.0.0 evidence bundles, 3-hop BFS path finder, `en.yaml` templates | `ui/server.py`, `ask/`, `audit/`, `retrieve/cli.py` | Yes (Ask evidence cards, `/bundle`) | Active (`stats.py` & `cli.py` CLI-only; `/bundle` orphaned in UI) |
| `qa/`, `audit/`, `exp/`, `eval/`, `paper/`, `release/` | O1/O2 splits, QA annotation packs, E8 audit, E1–E9/X1–X8 experiments, Phase 2–3 evals, 8 tool wrappers, LaTeX `numbers.tex`/checker, O22 release zip | `cli.py`, `resolve/registry.py` (`pycg_provider.py` only) | **No** (strictly CLI/research) | Research plumbing (`exp/closeout.py` unreached by tests; `paper` blocked on `matplotlib`) |

#### C. Ask, Comprehend, Learn & UI
| Module | Purpose & Key Symbols | Callers / Consumers | UI-Exposed? | Status |
|---|---|---|---|---|
| `ask/router.py` & `rules.yaml` | 9-intent priority regex router + `FLOW` (priority 58, uncommitted) | `answer.py`, `hybrid_rag.py`, `ui/server.py` | Yes | Active & runtime verified |
| `ask/explainer.py` *(untracked)* | AST/TS implementation explainer, algorithmic patterns, call grouping, test summarizer, 4-hop execution flow | `answer.py` only | Yes (via `/ask`) | Active & runtime verified (new untracked) |
| `ask/answer.py` | `answer_question()`, `generate_example_questions()`, `_rerank_concept_hits()` | `ui/server.py` | Yes (`POST .../ask`) | Active & runtime verified |
| `ask/hybrid_rag.py` | `resolve_followup_question()`, `hybrid_search()` (RRF), `evaluate_retrieval_systems()` | `ui/server.py`, `studio.js` | Yes (`/search/hybrid`, `/retrieval/evaluate`, follow-up rewrite) | Active (`hybrid_search` disconnected from `/ask`) |
| `ask/ollama_client.py` | Stdlib Ollama HTTP client (`/api/tags`, `/api/generate` blocking + stream), 4 `PROMPT_PRESETS` | `ui/server.py`, `studio.js`, `app.js` | Yes (gated behind `--offline` & Settings `<details>`) | Implemented; untested against live Ollama daemon |
| `comprehend/{cards,render,cli}.py` | 5-level factual cards (`line`..`project`), Tarjan SCC, PageRank hubs, `repolens explain` | `ui/server.py`, `ui/jobs.py`, `ask/`, `learn/`, `wiki.py`, `docs_studio.py` | Yes (`/stats`, `/card`) | Active & runtime verified (`class` card absent; `build_line_card` duplicates `explain_line.py`) |
| `comprehend/wiki.py` | Coalesced modules, Kahn topo sort, offline HTML viewer, TechDocs, in-app wiki catalog/pages | `ui/server.py`, `cli.py:cmd_wiki`, `docs_studio.py`, `diff_stale.py` | Yes (`tab=wiki`, `/wiki*`) | Active & runtime verified |
| `comprehend/docs_studio.py` | 5 interactive doc templates (`readme`, `overview`, `module`, `file_block`, `diff_commit`) | `ui/server.py`, `studio.js` | Yes (`tab=docs`, `/docs/generate`) | Implemented (unit tested, not browser-clicked) |
| `learn/store.py` | `LearnStore` (`learn.db` v2, 11 tables incl. `chat_sessions`, Leitner progress, cache epoch) | `ui/server.py` | Yes | Active (`mark_studied`, `save_note`, `save_quiz_session`, `get_meta`/`set_meta` unused) |
| `learn/{architecture,mermaid,artifacts}.py` | Tech profile, 7 layers, HTTP/CLI request flow tracer, 5 SVG+Mermaid diagrams, Guided Path, build/CI artifact linker | `ui/server.py`, `docs_studio.py`, `learn/cli.py` | Yes (`tab=arch`, `tab=learn`) | Active & runtime verified (`validate_mermaid_basic` unused) |
| `learn/{impact,diff_stale}.py` | Fragile files, k-hop blast radius, `git diff` impact, disk staleness, stale wiki page detector | `ui/server.py`, `cli.py:cmd_impact`, `docs_studio.py` | Yes (`tab=impact`, `tab=wiki` badges, topbar pill) | Active (`extract_doc_references` unused; `added_files` key mismatch; `git_impact` JS mismatch) |
| `learn/explain_{line,function,file,back}.py` | Tree-sitter line narration, 11-section fn/class lessons, file role classifier, keyword explain-back | `ui/server.py`, `comprehend/cli.py`, `docs_studio.py` | Yes (`tab=read`, `tab=interview`) | Active & runtime verified (`tab=read` verified) |
| `learn/rules/engine.py` | 69 YAML rules, 27 detectors, secret redaction, suppressions, pre-interview checklist, SARIF/MD/JSON | `ui/server.py`, `learn/cli.py` | Yes (`tab=improve`) | Active & runtime verified (`DEP-002` broken; `DUP-002` window mismatch) |
| `learn/{quiz,interview,design}/engine.py` | 12 quiz generators, 160 interview Qs + 2/5-min walkthrough, 9 design blocks + 70 concepts + 10 prompts | `ui/server.py`, `learn/cli.py` | Yes (`tab=practice`, `tab=interview`, `tab=design`) | Partially broken (Leitner box mismatch; glossary crash; design expanded card blank) |
| `learn/audit.py` & `learn/content.py` | F1–F5 explanation/finding/quiz audits; 316-item content pack loader & verifier | `learn/cli.py`, `ui/server.py` (`content`) | `audit.py` CLI-only; `content` via `/learn/overview` | Active |
| `ui/{cli,server,intake,jobs,security,storage}.py` | Typer UI commands, FastAPI + 63 endpoints, 3 intake paths (+ OAuth), `IndexJobManager`, `_SecurityASGIMiddleware`, `ProjectStore` | `cli.py`, frontend static JS | Yes | Active & runtime verified |
| `ui/static/{12 files}` | `website.*`, `docs.html`, `index.html`, `app.js`, `learn.js`, `studio.js`, `graph.js`, `style.css`, `tokens.css`, `theme.js` | Browser clients at `/`, `/app`, `/docs` | Yes | Active with verified UX/layout/contract bugs |

---

## 9. Deep Investigation of Repository Intelligence

RepoLens extracts repository intelligence through a strict 6-stage deterministic pipeline (`src/repolens/pipeline.py:index_codebase`) that never executes analyzed code and never calls external services:

### 1. Repository Acquisition & File Discovery (`ingest/discovery.py`, `ui/intake.py`)
- **Acquisition modes:**
  - *CLI / Local In-Place:* Reads directly from `target_path` (`git_repo`, `directory`, or `single_file`). `read_git_commit_offline()` resolves `HEAD` via `.git` loose refs or `packed-refs` without invoking `git`.
  - *UI Upload (2A):* Chunked folder upload (40 files/batch, staged under `staging/upl-*`, limit 20,000 files / 200 MiB) or ZIP extraction (`extract_zip_safely()`, max 20,000 files / 500 MiB extracted / 50 MiB per file / 25:1 compression ratio), stripping a single shared top-level folder into `workspaces/<pid>/`.
  - *UI GitHub (2C):* Hardened `git clone --depth 1 --no-recurse-submodules` with empty `core.hooksPath` and LFS smudging disabled (or zipball fallback via GitHub API, 500 MiB / 50,000 files cap) into `workspaces/<pid>/`.
- **Filtering & Safety Guards:** Sorted `os.scandir`, `(st_dev, st_ino)` + parent-path symlink-loop detection, hierarchical `.gitignore` (`pathspec`), 27 `BUILTIN_IGNORE_DIRS`, 16 `BUILTIN_IGNORE_FILENAMES`, 62 `BUILTIN_IGNORE_SUFFIXES`, `>1 MiB` (`TOO_LARGE`) skip, binary check (NUL or `>30%` control bytes in first 8 KiB), and fallback decoding (`utf-8` → `cp1252` → `latin-1` → `utf-8` replace).

### 2. Language Detection (`ingest/language.py`)
1. Exact lowercase filename (`Makefile`, `Dockerfile`, `CMakeLists.txt`, `go.mod`, `LICENSE`, `README`).
2. **`.h` Header Disambiguation:** Scans first 32 KiB for 18 C++ markers (`namespace `, `class `, `template<`, `std::`, `constexpr `, etc.) → `"cpp"`, else `"c"`.
3. 46 file extensions (`.py`/`.pyi`, `.js`/`.jsx`/`.mjs`/`.cjs`, `.ts`/`.tsx`/`.mts`/`.cts`, `.java`, `.go`, `.c`/`.h`, `.cpp`/`.cc`/`.hpp`/`.hh`, plus Tier-0 languages `.rs`, `.rb`, `.md`, `.json`, `.yaml`, etc.).
4. Shebang fallback (`python`, `node`/`deno`/`bun`, `bash`/`zsh`/`sh`, `ruby`), else `"text"`.

### 3. Parsing, AST Extraction & Incremental Cache (`adapters/`, `store/parse_cache.py`)
- **Tier 1 (7 languages, 8 Tree-sitter grammars including `.tsx`):** Runs `.scm` S-expression queries (`adapters/queries/*.scm`) to extract `SymbolFact`, `ImportFact`, `CallFact`, `InheritanceFact` with exact 1-based lines, 0-based byte columns, and UTF-8 byte spans `[start_byte:end_byte]`.
  - *Python:* Adds stdlib `ast.parse()` enrichment (`decorators`, `docstring`, `bases`) + dynamic import detection (`__import__`, `importlib.import_module`).
  - *JS/TS:* Handles ESM `import`/`export ... from`, CJS `require(...)`, dynamic `import(...)`, arrow functions assigned to variables/fields, TS `abstract class`, `interface`, `enum`, `implements`, `accessibility_modifier`, JSDoc.
  - *Java:* Parameterized method signatures `pkg.Cls.m(Type1,Type2)` (`supports_overloads_by_arity=True`), `extends`/`implements`, Javadoc.
  - *Go:* Receiver methods `mod.(Recv).Method`, preceding comment docs, `supports_implements=True`.
  - *C/C++:* Includes **offset-preserving macro neutralisation** (`neutralise_macros_preserve_offsets()`): if initial Tree-sitter parse has errors, replaces `CJSON_PUBLIC(T)`, `__declspec`, `__attribute__`, `BUILTIN_MACRO_TOKENS`, and standalone ALL_CAPS lines with equal-length spaces (`latin-1`) and keeps the retry AST iff syntax error count drops (`MACRO_NEUTRALISED_REPARSE`).
- **Incremental `ParseCache` (`cache.db`):** Enabled with `--incremental` (and automatic on UI `reindex` for `local` projects). Key = `sha256(rel_path | content_hash | extractor_name | extractor_version | query_hash | schema_version)[:32]`. Storage toggles (`--store-docstrings`, `--store-signatures`) are applied *after* cache fetch. Note: `macro_ignore` is excluded from the cache key.

### 4. Graph IR & Deterministic IDs (`graph/builder.py`, `graph/ids.py`, `graph/imports.py`)
- Emits hierarchical `CONTAINS` tree: `REPOSITORY -> DIRECTORY -> FILE -> MODULE -> CLASS / FUNCTION`.
- Length-prefixed SHA-256 `[:32]` IDs (`_sha256_parts`) ensure `edge_id` depends only on `(src, kind, call_site, target_name, ordinal)` and `snapshot_id` excludes `root_path` and `created_at`.
- `compute_graph_hash()` hashes all sorted nodes (22 serialized fields) + sorted edges (10–14 fields) into a 64-char SHA-256 digest, recomputed after Tier-2 resolution.
- Phase-1 `RepoImportIndex` resolves relative/intra-repo imports (creating deduplicated `NodeKind.EXTERNAL` nodes for external modules), same-repo class `INHERITS`/`IMPLEMENTS`, and emits `CALLS` as `UNRESOLVED`.

### 5. Tier-2 Symbol, Type & Edge Resolution (`resolve/`)
- **`NativeResolutionProvider` (`native`):**
  1. `bindings.py` extracts per-file `ImportBinding`, `var_types`, `var_aliases`, `var_call_assigns`, `field_types`, `func_return_types`, `go_embedded_types`, `func_ptr_vars`, `dynamic_calls`, `references`, and `test_markers`, plus 1-hop constructor/factory return-type propagation (`_propagate_return_types`).
  2. `project_config.py` loads relaxed JSON `tsconfig.json` (`paths`, `baseUrl`, `extends`), `package.json` workspaces, and `compile_commands.json` (`-I`/`-isystem`).
  3. **Pass 1 (`IMPORTS`, `INHERITS`, `IMPLEMENTS`):** Resolves TS aliases, C/C++ header includes, and classifies remaining external imports via `stdlib_data.py` (`BUILTIN_OR_STDLIB` vs `EXTERNAL_PACKAGE`).
  4. **Pass 2 (`CALLS`):** Detects dynamic calls (`EVAL_OR_EXEC`, `REFLECTION`, `DYNAMIC_IMPORT`, `THIS_REBINDING`, `FUNCTION_POINTER_OR_CALLBACK`), extracts arity for Java/C++ overloads, resolves `super()`, local nested/class/module/imported/package/header symbols, `self`/`this`/receiver-type inference via Python C3 MRO (`symbol_table.py`) + CHA subtype lookup + Go 1-level struct embedding, stdlib/external tagging, and global fallback (`GLOBAL_UNIQUE_NAME` / `AMBIGUOUS` capped at 10).
  5. **Pass 3 (Extras):** C/C++ `TEST`/`TEST_F`/`TEST_CASE` synthetic nodes (`TIER_2`), Go structural interface `IMPLEMENTS` (capped at 500), decorator/callback `REFERENCES` (capped at 500/file), and static `TESTS` edges (`TESTS_BY_CALL` `HIGH` → `TESTS_BY_IMPORT` `MEDIUM` → `TESTS_BY_NAME` `LOW`).
  6. *Known limits:* `_follow_reexport` is an unimplemented stub (`[]`); `fallback_name_match="all"` behaves identically to `"unique"`; C++ `using_namespaces` are parsed but unused.
- **`NaiveNameProvider` (`naive_name`) & `PyCGProvider` (`pycg`):** Provide alternative `edge_resolutions` rows stored alongside `native` in SQLite.

### 6. Complexity Metrics, Architecture Inference & Intelligence Reuse
- **Metrics (`metrics/complexity.py`):** Walks each `FUNCTION` Tree-sitter AST span excluding nested `lambda_boundary_nodes`:
  $$\text{cyclomatic} = 1 + \sum \text{decision\_points}$$
  counting `branch_nodes`, `ternary_nodes`, `comprehension_if_nodes`, and `boolean_ops` (`and`/`or`, `&&`/`||`), while tracking `max_nesting`, `branch_count`, `return_count`, `call_count`, `loc_code`, `loc_comment`, and `param_count`.
- **Architecture & Chunking (`learn/architecture.py`, `retrieve/universe.py`):**
  - *Retrieval Chunking:* Strictly `NodeKind.FUNCTION` byte slices capped at `32,768` chars (`RetrievalDoc`), ignoring module-level or class-level code outside functions.
  - *Architecture:* Maps files to 7 layers via heuristic roles (`explain_file.py`), flags upward dependencies, traces HTTP/CLI entry decorators via BFS over resolved `CALLS`, and builds 5 deterministic SVG+Mermaid diagrams.
- **Is Repository Intelligence Shared or Recomputed?**
  - **Shared:** `repolens.db` (`GraphIR` + `function_metrics`), `RetrievalIndex`, and `FunctionGraphAdj` are built once and shared across `ask`, `comprehend`, `learn`, `evidence`, `features`, and `ui`.
  - **Duplicated / Recomputed:**
    1. `comprehend/cards.py`, `learn/explain_function.py`, and `ask/explainer.py` independently read source files and re-parse function ASTs.
    2. `comprehend/cards.py` and `ask/answer.py` both recompute undirected function-graph PageRank via `_run_power_ppr`.
    3. `learn/explain_line.py` re-parses full files via Tree-sitter instead of reusing `comprehend/cards.py:build_line_card`.
    4. `learn.js` fetches `/tree` separately from `app.js`.
    5. `learn/architecture.py:trace_request_flows` uses a process-local 24-entry LRU cache separate from `LearnStore` (`learn.db`).

---

## 10. Deep Investigation of Retrieval, Ranking, Evidence, and AI/LLM Systems

### Retrieval Systems (`retrieve/`, `ask/hybrid_rag.py`)
- **Tokenization (`retrieve/tokenizer.py` + `stoplists.json`):** Splits `snake_case` and `camelCase`/`PascalCase`, emits an exact-identifier channel (`__exact_<chunk>`) plus Porter-stemmed subtokens, filtering English stops, per-language keyword stops, and (for queries) 69 `query_stop` words (doubled in uncommitted `stoplists.json`).
- **6 Built-in Offline Retrieval Modes (`B0`–`B5`) + Hybrid RRF:**
  - `B0`: Exact/substring/regex identifier boost (`+100` exact name/qname, `+40`/`+30` substring, `+25`/`+5`/`+1.5` exact-id/body).
  - `B1`: Flat BM25 ($k_1=1.2, b=0.75$).
  - `B2`: Fielded BM25F over `identifier (3.0)`, `docstring (2.0)`, `filepath (1.5)`, `body (1.0)`.
  - `B3`: `B2` + 1-hop weighted undirected graph neighbor boost ($\lambda=0.25$ over top-100 seeds).
  - `B4`: `B2` + function-graph Personalized PageRank ($\alpha=0.85, \beta=0.35$, top-20 seeds).
  - `B4a`: `B2` + Aider-style file-level PageRank ($\alpha=0.85, \beta=0.35$).
  - `B5` (optional `[dense]`): Cosine similarity over L2-normalized `intfloat/e5-small-v2` 256-token embeddings (`local_files_only=True`, mmap `.emb.npy`); **falls back silently to `B3` when unavailable** (including in current `.venv`).
  - `hybrid` (`ask/hybrid_rag.py`): Weighted Reciprocal Rank Fusion ($k=40$) over `B0 (1.35) + B2 (1.00) + B3 (1.15) [+ B5 (1.10)]` with metadata filters (`languages`, `path_prefix`, `kind`, `exclude_tests`, `exclude_noise`).

### Frozen 41-Feature Schema & Learned Rankers (`features/`, `rank/`)
- **`FEATURE_VERSION = "1.0.2"` (hash `81860d5e8db45b9e`):**
  - `L1–L8` (Lexical): single-field BM25 (`body`, `name`, `doc`, `path`), TF-IDF cosine, query coverage, exact match, Levenshtein+Jaccard fuzzy score.
  - `C1–C12` (Code/Complexity): `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial`.
  - `G1–G14` (Typed Graph, zero AST/metrics leakage): shortest undirected/directed BFS distances to top-10 `B2` seeds, resolved/weighted in/out degrees, typed degree, unresolved/dynamic out fraction, seeds within 3 hops, simple directed paths (cap 50), `B4` PPR, best-path resolved fraction, `TESTS` in-degree.
  - `R1–R7` (Repo Context): same-file / same-class as rank-1 seed, directory-tree distance, parent/sibling max BM25F, import-graph hop distance, linked test max BM25.
- **Learners (`rank/learners.py`):** `lr` (`LogisticRegression` + `StandardScaler`), `lgbm_gbdt`, `lgbm_ranker` (`lambdarank`), `lgbm_reg`, trained with repo-grouped nested 5-fold CV and serialized as pure JSON (`TrainedRanker`).
- **UI Wiring:** `repolens ui --model <path>` enables `B7` in `ask/answer.py` (`CONCEPT` intent when `system="auto"` or `"B7"`), attaching TreeSHAP/LR feature attributions (`ML_PREDICTION`). Not used by `/search` or `/search/hybrid`.

### Deterministic Q&A & Evidence Grounding (`ask/`, `evidence/`)
- **Pipeline:**
  1. `hybrid_rag.resolve_followup_question()` rewrites pronoun/caller follow-ups (`it`, `its`, `the caller`) using previous turn's `primary_caller` or `resolved_target`/`primary_symbol` (skipping `"this project/repo"` via `_NON_FOLLOWUP_PHRASE_RE`).
  2. `router.py` evaluates `rules.yaml` in priority order: `OVERVIEW (10)` → `HOTSPOTS (20)` → `TESTS (30)` → `IMPORTS (40)` → `CALLERS (50)` → `CALLEES (55)` → `FLOW (58)` → `EXPLAIN (60)` → `DEFINE (70)` → `CONCEPT` fallback.
  3. `answer.py` resolves symbols (6-tier matcher) or files, emits `disambiguation` chips if ambiguous, calls `explainer.py` (Python `ast` / Tree-sitter step extraction, algorithmic pattern inference, call classification, 4-hop upstream / 2-hop downstream flows, test assertions), or runs `CONCEPT` retrieval + `_rerank_concept_hits()`.
  4. `evidence/builder.py` verifies source excerpts against `FileRecord.content_hash` (`SourceReader`), finds up to 4 undirected paths (`<=3` hops) via `find_evidence_paths()`, enforces JSON Schema `v1.0.0`, and labels every statement `EXTRACTED_FACT`, `STATIC_INFERENCE`, or `ML_PREDICTION`.

### Local AI / Ollama Integration (`ask/ollama_client.py`)
- **Provider:** **Ollama only** (no OpenAI/Anthropic/cloud LLMs), via stdlib `urllib.request` to `GET /api/tags` and `POST /api/generate`.
- **Modes & Isolation:** Three operating modes (`deterministic` default, `local_hybrid_dense`, `local_llm`). When `--offline` is active (`state.offline_mode=True`), `/models/probe`, `/models/config` (`local_llm`), `/models/test`, `/ask/synthesize`, and `/docs/generate` (`polish_with_llm=True`) all return `HTTP 403`.
- **Prompt & Context Construction:**
  - *Ask Synthesis (`build_grounded_ask_prompt`):* Uses 1 of 4 `PROMPT_PRESETS` (`architect`, `onboarding`, `security`, `concise`) or `custom_system_prompt` (`<=4000` chars), injects `answer_summary`, up to 4 prior turns (`summary[:200]`), and top 5 deterministic verified excerpts (`body_excerpt[:600]`).
  - *Doc Polish (`synthesize_document_draft`):* Uses `architect` preset on `deterministic_markdown[:6000]`.
- **Streaming, Hallucination Mitigation & Gaps:** Supports NDJSON streaming (`POST /ask/synthesize` with `stream=true`: emits `{"type":"deterministic", "data": ...}` before `{"type":"token", ...}`), tags all LLM outputs `"LOCAL_LLM_DRAFT"`, and clamps `temperature [0, 1.5]`, `num_ctx [512, 65536]`, `max_tokens [32, 4096]`. **Crucial gaps:** (1) There is **no post-generation citation verifier** validating symbols/line numbers emitted by Ollama; (2) no caching of LLM outputs; (3) `ask/hybrid_rag.py` (`hybrid_search`) is **not** used to feed context to Ollama—`/ask/synthesize` grounds on `answer_question()` instead.

---

## 11. Exact Feature Execution Pipelines, Algorithms & Formulas

### Pipeline 1: Repository Indexing (`POST /api/v1/intake/...` or `repolens index`)
`User Action` → `app.js` (`startUpload` / `openLocal` / `importGithub`) → `POST /api/v1/intake/...` → `ui/server.py` validates CSRF/limits & creates `ProjectRecord` + `IndexJobManager.start_job()` → daemon thread runs `fetch_fn()` (optional GitHub) → `pipeline.index_codebase(IndexConfig(..., providers=("native", "naive_name"), jobs="auto"))` → `discover_codebase()` → `ParseCache` / `ProcessPoolExecutor` (`>=300` files) Tree-sitter parse → `build_graph()` → `resolve_graph_in_memory()` → `compute_function_metrics_for_graph()` → `SQLiteStore.save_graph()` (`repolens.db`) → `RetrievalIndex.load_or_build()` + `FunctionGraphAdj.build()` → `build_project_card()` → `state.invalidate_project()` → `app.js` polls `GET /api/v1/jobs/{job_id}` every `400 ms` → `openProject()`.

### Pipeline 2: Deterministic Q&A & Optional Local LLM Synthesis (`/app` → Ask)
`User submits #ask-form` → `app.js:runAsk()` → `POST /api/v1/projects/{id}/ask` (CSRF + `history[-4:]` + `session_target`) → `ui/server.py:_ask_payload()` → `hybrid_rag.resolve_followup_question()` → `ask/answer.py:answer_question()` → `route_question()` (`rules.yaml`) → symbol/file resolution or `CONCEPT` (`B3`/`B7` + `_rerank_concept_hits`) → `explainer.py` AST/flow analysis + `evidence.build_evidence_bundle()` → JSON payload → `app.js` renders disambiguation, summary, `answer_statements`, flow strip, evidence cards, and calls `openSource()` on primary citation.  
*(Optional LLM)*: User clicks `Synthesize (LLM)` (`#btn-ask-ollama`) → `POST /api/v1/projects/{id}/ask/synthesize` (`stream: true`) → verifies not `--offline` & `local_llm` configured → runs `_ask_payload()` → yields `{"type":"deterministic"}` NDJSON line → calls `ollama_client.stream_ollama_completion()` → streams `{"type":"token"}` chunks into `#ask-ollama-box`.

### Pipeline 3: Hybrid Search & Retrieval Evaluation
`User submits #rag-search-form` → `studio.js:runHybridRagSearch()` → `POST /api/v1/projects/{id}/search/hybrid` → `ui/server.py` loads cached `GraphIR`, `RetrievalIndex`, `FunctionGraphAdj`, optional `DenseIndex` → `hybrid_rag.hybrid_search()` computes `B0`, `B2`, `B3`, `B4`, optional `B5` → merges ranks via Weighted RRF ($k=40$) → applies filters (`languages`, `path_prefix`, `kind`, `exclude_tests`, `exclude_noise`) → slices verified disk excerpts (`<=32` lines) → JSON → `studio.js` renders hit cards with `match_explain` badges & clickable source jumps.

### Pipeline 4: Wiki, Documentation Studio & Stale-Doc Detection
`User opens Repo Docs` → `studio.js` listens to `repolens:tab-activated` (`wiki`) → `GET /wiki/tree` (`comprehend/wiki.py:build_in_app_wiki_catalog()` via Kahn topo sort & directory coalescing) + async `GET /diff` (`learn/diff_stale.py`) + `GET /wiki/page` → renders 3-column Wiki reader (`module_list`, Markdown+SVG, TOC+SourceRefs).  
`Docs Generator`: User clicks `#btn-docs-generate` or `#btn-docs-polish` → `POST /docs/generate` → `comprehend/docs_studio.py:generate_studio_document()` (`readme`/`overview`/`module`/`file_block`/`diff_commit`) + optional `ollama_client.synthesize_document_draft()` → `studio.js` renders Markdown + copyable comment header/commit message.

### Pipeline 5: Impact, Health Findings & Learning Workspace
`Impact`: `learn.js` → `GET /impact` (`compute_fragile_files`, `analyze_target_blast_radius`, `analyze_git_impact`) or `GET /diff` → renders high-risk files, k-hop dependants, and stale doc links.  
`Improve`: `learn.js` → `GET /learn/findings` → `learn/rules/engine.py:analyze_findings()` (69 YAML rules, 27 regex/metric/graph detectors, inline `# repolens: ignore`, secret redaction) overlaid with `LearnStore` statuses → status updates via `POST /learn/findings/{fp}/status`; SARIF/MD exported client-side in `learn.js`.  
`Learn / Read / Practice / Interview / Design`: `learn.js` → `/learn/{overview,lines,file,function,class,architecture,diagram,artifacts,quiz,quiz/answer,interview,explain-back,design,glossary}` backed by `LearnStore` (`learn.db`).

### Key Implemented Formulas & Algorithms
1. **BM25F (`retrieve/bm25.py`):**  
   $$\text{idf}(t) = \ln\!\left(\frac{N - \text{df}(t) + 0.5}{\text{df}(t) + 0.5} + 1.0\right), \quad \text{ptf}(d,t) = \sum_{f \in \text{FIELDS}} w_f \frac{\text{tf}_{d,f,t}}{1 - b_f + b_f \frac{\text{dl}_{d,f}}{\text{avg\_dl}_f}}, \quad \text{score} = \sum_{t \in Q} \text{idf}(t)\,w_q\,\frac{\text{ptf}}{k_1 + \text{ptf}}$$
   with $k_1=1.2, b_f=0.75, w = \{\text{identifier}:3.0,\ \text{docstring}:2.0,\ \text{filepath}:1.5,\ \text{body}:1.0\}$.
2. **B4 Personalized PageRank Blend (`retrieve/systems.py`):**  
   $$\mathbf{r}^{(t+1)} = \alpha \mathbf{P}^\top \mathbf{r}^{(t)} + \left((1 - \alpha) + \alpha \sum_{i \in \text{dangling}} r_i^{(t)}\right)\mathbf{p}, \quad \text{score}_{B4}(i) = 0.65\,\widehat{s}_{B2}(i) + 0.35\,\widehat{r}_i \quad (\alpha=0.85)$$
3. **Hybrid Weighted RRF (`ask/hybrid_rag.py`):**  
   $$\text{score}_{\text{RRF}}(d) = \frac{1.35}{40 + r_{B0}(d)} + \frac{1.00}{40 + r_{B2}(d)} + \frac{1.15}{40 + r_{B3}(d)} + \left[\frac{1.10}{40 + r_{B5}(d)} \text{ if } B_5\right]$$
4. **File Fragility Score (`learn/impact.py`):**  
   $$\text{fragility}(f) = 3.0\,|\text{direct}(f)| + 1.25\,|\text{trans}_{\le k}(f)| + \min(15.0,\ 0.5\,\text{max\_ccn}(f)) + \mathbb{I}[\text{tests}(f)=0 \land |\text{direct}(f)|>0]\cdot 2.5$$
5. **Leitner Box Intervals (`learn/store.py`):** Boxes $1\text{..}5 \mapsto \{1, 2, 4, 7, 14\}$ sessions.
6. **Wilson 95% CI (`audit/score.py`, `learn/audit.py`):** Standard Wilson score interval with $z=1.959963984540054$.

```text
Pseudocode: _rerank_concept_hits(hits, query, docs, files_by_id, nodes_by_id) [ask/answer.py:615-667]
  tokens <- tokenize_code_text(query, is_query=True)
  subjects <- [t for t in tokens if t not in _GENERIC_ACTION_STEMS]
  test_query <- any(w in query.lower() for w in ("test", "tests", "testing", "pytest", "spec"))
  for each hit in hits:
    meta_tokens <- tokenize(doc.name + doc.qname + doc.filepath + doc.docstring)
    id_tokens   <- tokenize(doc.name + doc.qname + doc.filepath)
    mult <- 1.0
    if is_test_file(doc.filepath) and not test_query:
      mult *= 0.35
    if subjects:
      if frac_in(subjects, id_tokens) > 0:    mult *= (1.0 + 0.35 * frac_in(subjects, id_tokens))
      elif frac_in(subjects, meta_tokens) > 0: mult *= (1.0 + 0.20 * frac_in(subjects, meta_tokens))
      elif has_generic_action_stem(tokens):    mult *= 0.55
    adjusted_score <- hit.score * mult
  sort by (-adjusted_score, original_rank)
```

---

## 12. Reconstructed System Architecture Diagrams

### 12.1 Overall System Architecture & Disconnected Boundaries

```mermaid
flowchart TB
    subgraph Client["Frontend Browser (Zero CDN, Zero innerHTML)"]
        W["/ website.html + website.js"]
        D["/docs docs.html + website.js"]
        S["/app index.html: app.js + learn.js + studio.js + graph.js"]
    end

    subgraph WebLayer["FastAPI + Pure-ASGI Security Layer (ui/server.py)"]
        MW["_SecurityASGIMiddleware<br/>Host / Origin / CSRF / CSP / RateLimit / RemoteToken"]
        API["95 FastAPI Routes (6 web + 89 /api* endpoints)"]
        Jobs["IndexJobManager (daemon threads)"]
        Intake["Intake Pipelines (Upload / Local / GitHub OAuth+PAT)"]
    end

    subgraph CorePipeline["Core Indexing Pipeline (pipeline.py)"]
        Ingest["ingest: Discovery + .gitignore + Decoding + Lang"]
        Parse["adapters: 7 Tree-sitter + Py ast + C/C++ macro retry"]
        GraphB["graph: GraphIR + SHA-256 IDs + graph_hash"]
        Resolve["resolve: Native (MRO/CHA/Bindings) + Naive + PyCG"]
        Metrics["metrics: Cyclomatic / Nesting / LOC"]
    end

    subgraph SharedStores["Persistent Local State"]
        RepoDB[("repolens.db<br/>SQLite WAL v3")]
        CacheDB[("cache.db<br/>ParseCache")]
        LearnDB[("learn.db<br/>SQLite WAL v2 (11 tables)")]
        RetCache[("retrieval_cache/<br/>BM25F .idx.pkl.gz + .emb.npy")]
        ProjJSON[("projects.json<br/>ProjectStore")]
    end

    subgraph Engines["Intelligence & Product Engines (Mixed Coupling)"]
        Ret["retrieve: B0-B4a + optional B5 Dense"]
        FeatRank["features (41) + rank (LR/LGBM B7)<br/>[Uninstalled in .venv]"]
        Evid["evidence: O17 Schema v1.0.0 + 3-hop paths"]
        Ask["ask: router + answer.py + explainer.py (new)"]
        Hyb["ask/hybrid_rag.py: RRF Search + Followup"]
        Ollama["ask/ollama_client.py: Opt-in Local Ollama"]
        Comp["comprehend: cards + wiki + docs_studio"]
        Learn["learn: architecture + impact + diff_stale + rules + quiz/interview/design"]
    end

    subgraph Research["CLI / Research-Only Harnesses (Disconnected from UI)"]
        ResMods["qa/ + audit/ + exp/ + eval/ + paper/ + release/"]
    end

    Client --> MW --> API
    API --> Intake --> Jobs --> CorePipeline
    CorePipeline --> RepoDB
    Parse <--> CacheDB
    Jobs --> RetCache
    Jobs --> ProjJSON
    API --> Ask & Hyb & Comp & Learn & Ret
    API --> LearnDB
    Ask --> Evid & Comp & Ret
    Ask -. "if --model & [rank]" .-> FeatRank
    API -. "if not --offline & local_llm" .-> Ollama
    Comp <--> Learn
    Hyb -. "NOT wired into /ask" .-> Ask
    ResMods --> RepoDB
```

**Explanation & Boundaries:**
- **Synchronous vs. Asynchronous:** Indexing (`POST /intake/*`, `POST /reindex`, `POST /projects/demo`) runs asynchronously via `IndexJobManager` daemon threads polled every `400 ms` (`GET /api/v1/jobs/{job_id}`). All workspace query endpoints run synchronously (heavy `learn/` calls wrapped via `_run_off_loop` / `asyncio.to_thread`), except `/ask/synthesize` (`stream=true`), which yields NDJSON chunks.
- **State Ownership:** `ProjectStore` owns `projects.json`; `SQLiteStore` owns immutable `repolens.db` snapshots; `LearnStore` owns mutable `learn.db` (findings statuses, Leitner quiz boxes, saved chats, cached lessons); `_ServerState` owns in-memory `loaded[project_id]`, `GitHubTokenStore`, `OAuthStateStore`, and mutable Ollama config (non-persisted across server restarts).

### 12.2 Frontend-Backend & Cross-Module Coupling

```mermaid
flowchart LR
    subgraph StudioJS["Studio SPA Scripts"]
        AppJS["app.js (3,201 lines)<br/>Intake, Nav, Tree, Source, Ask, Graph, Cards, Settings"]
        LearnJS["learn.js (1,233 lines)<br/>Arch, Impact, Improve, Learn, Read, Practice, Interview, Design"]
        StudioJS2["studio.js (743 lines)<br/>Wiki, Docs Gen, Hybrid Search, Models Workbench"]
        GraphJS["graph.js (405 lines)<br/>SVG Neighbourhood + Lightbox"]
    end

    AppJS -- "CustomEvent: repolens:tab-activated" --> LearnJS
    AppJS -- "CustomEvent: repolens:tab-activated" --> StudioJS2
    AppJS -- "Direct DOM mutate + .click()" --> StudioJS2
    LearnJS -- "Direct DOM mutate + .click()" --> StudioJS2
    AppJS -- "RepoLensGraph.renderNeighbourhoodGraph()" --> GraphJS
    LearnJS -- "Own fetch('/tree') duplicate" --> Backend["/api/v1/* FastAPI"]
    AppJS --> Backend
    StudioJS2 --> Backend
```

### 12.3 Ingestion, Parsing & Knowledge-Graph Storage Pipeline

```mermaid
flowchart LR
    Input["Upload / Local / GitHub"] --> Disc["discover_codebase()<br/>scandir + .gitignore + 8KiB binary + 1MiB cap"]
    Disc --> Lang["detect_language()<br/>.h 32KiB C++ check + 46 exts + shebang"]
    Lang --> Cache{"--incremental<br/>ParseCache hit?"}
    Cache -- "hit" --> Toggles["_apply_storage_toggles()"]
    Cache -- "miss" --> Pool{"to_parse >= 300<br/>and jobs > 1?"}
    Pool -- "yes" --> MP["ProcessPoolExecutor (<=4 workers)"]
    Pool -- "no" --> Serial["Serial AdapterRegistry.extract()"]
    MP & Serial --> Retry["C/C++ error? neutralise_macros_preserve_offsets()"]
    Retry --> CachePut["ParseCache.put_many()"] --> Toggles
    Toggles --> Builder["build_graph(): Nodes + Phase-1 Imports/Heritage"]
    Builder --> Tier2["NativeResolutionProvider<br/>Bindings + MRO/CHA + Configs + Tests/Refs"]
    Tier2 --> Met["compute_function_metrics_for_graph()"]
    Met --> Store["SQLiteStore.save_graph() -> repolens.db v3"]
```

### 12.4 Q&A, Hybrid Search, and Optional Ollama Execution Flow

```mermaid
flowchart TD
    Q["User Question"] --> FU["resolve_followup_question()<br/>(pronoun/caller rewrite)"]
    FU --> R["route_question(rules.yaml)<br/>9 priority regex intents -> fallback CONCEPT"]
    R -->|"OVERVIEW / HOTSPOTS / IMPORTS"| Card["Comprehend Cards + File Metrics"]
    R -->|"DEFINE / CALLERS / CALLEES / FLOW / EXPLAIN / TESTS"| Sym["_resolve_symbol_matches() (6-tier)"]
    Sym -->|"matched"| Exp["explainer.py (AST + Algo Patterns + 4-hop Flow)"]
    Sym -->|"no match"| Concept["CONCEPT Retrieval<br/>B7 (if --model) else B3 + _rerank_concept_hits()"]
    R -->|"CONCEPT"| Concept
    Card & Exp & Concept --> Ev["evidence.build_evidence_bundle()<br/>SourceReader SHA-256 + 3-hop paths + Schema v1.0.0"]
    Ev --> Ans["Deterministic JSON Answer"]
    Ans -. "if user clicks Synthesize (LLM) & not --offline" .-> Prompt["build_grounded_ask_prompt()<br/>summary + 4 history turns + top 5 excerpts[:600]"]
    Prompt --> Oll["Ollama POST /api/generate (NDJSON stream)<br/>Tagged LOCAL_LLM_DRAFT (unverified citations)"]

    Search["Intelligent Code Search"] --> Hyb["hybrid_search()<br/>RRF(B0*1.35 + B2*1.00 + B3*1.15 [+ B5*1.10])"]
```

### 12.5 Explanation & Documentation Feature Duplication Map

```mermaid
flowchart TB
    DB[("repolens.db + Disk Source")] --> Cards["comprehend/cards.py<br/>5-level cards + single-line TS + PageRank"]
    DB --> Exp["ask/explainer.py<br/>Py ast + TS flow + call categorization + read_node_source"]
    DB --> LFn["learn/explain_function.py<br/>TS flow + regex params + YAML verbs/side_effects"]
    DB --> LLn["learn/explain_line.py<br/>Full-file TS + YAML templates + reads/writes"]
    DB --> Wiki["comprehend/wiki.py<br/>Coalesced modules + Kahn topo + HTML/TechDocs"]
    DB --> DocsS["comprehend/docs_studio.py<br/>README / 3-part file / diff_commit"]

    Cards --> LFn
    Cards --> LFile["learn/explain_file.py"]
    Cards --> Arch["learn/architecture.py"]
    Cards --> AskA["ask/answer.py"]
    Exp --> AskA
    Wiki <--> DocsS
    Arch & LFile & Impact["learn/impact.py"] --> DocsS
    Wiki --> DiffStale["learn/diff_stale.py"]
```

---

## 13. Data Flow and State Management

### Storage Artifacts & Schemas

| Artifact / Store | Location | Schema / Format | Ownership & Lifecycle | Invalidation / Stale Risks |
|---|---|---|---|---|
| **Project Registry** | `<data_dir>/projects.json` | JSON (`schema_version="1.0.0"`), atomic `.tmp` + `os.replace` | `ProjectStore` (`ui/storage.py`) | Checks `schema_migrations` vs `CURRENT_SCHEMA_VERSION=3`; marks `needs_reindex` on mismatch. |
| **Knowledge Graph DB** | `dbs/<pid>/repolens.db` (or `--out`) | SQLite WAL **Schema v3**: `schema_migrations`, `snapshots`, `files`, `nodes`, `edges`, `diagnostics`, `run_reports`, `edge_resolutions`, `function_metrics`, `retrieval_caches`, `edge_views`, `feature_runs` | `SQLiteStore` (`store/sqlite_store.py`) | Immutable per snapshot; UI reindex overwrites/adds snapshot; local file edits make DB stale until reindexed (flagged by `/staleness`). |
| **Incremental Parse Cache** | `dbs/<pid>/cache.db` (or `--cache-dir`) | SQLite: `parse_cache` keyed by `sha256(path\|content_hash\|extractor\|ver\|qhash\|schema)` | `ParseCache` (`store/parse_cache.py`) | `macro_ignore` not included in key; survives reindex; never pruned automatically. |
| **Retrieval Caches** | `dbs/<pid>/retrieval_cache/` | Gzipped pickle (`RetrievalIndex`) + optional `*.emb.npy` & `*.meta.json` (`DenseIndex`) | `bm25.py` & `dense.py` | Keyed by `(graph_hash, tokenizer_hash)` — uncommitted `stoplists.json` change auto-invalidates old BM25 caches. |
| **Learning & Chat DB** | `dbs/<pid>/learn.db` | SQLite WAL **Schema v2** (11 tables): `learn_migrations`, `explanations_cache`, `findings_cache`, `finding_status`, `studied_items`, `quiz_progress`, `quiz_sessions`, `user_explanations`, `user_notes`, `meta_state`, `chat_sessions` | `LearnStore` (`learn/store.py`) | `ensure_cache_epoch(graph_hash, content_hash)` clears caches on snapshot/content change while preserving user progress & chats. |
| **Generated Wiki / TechDocs** | `dbs/<pid>/wiki/` & `techdocs/` | Markdown, `module_tree.json`, `metadata.json`, standalone `index.html`, `mkdocs.yml` | `comprehend/wiki.py` + `ui/server.py` | On-disk `wiki/` is **not** automatically invalidated on reindex; in-memory `_WIKI_CATALOG_CACHE` (24) & `_WIKI_PAGE_CACHE` (80) are keyed by `(graph_hash, exclude_noise)`. |
| **Staged & Cloned Code** | `<data_dir>/staging/`, `workspaces/<pid>/` | Raw files on disk (`upload` & `github` only; `local` & `demo` stay in-place) | `UploadManager`, `ProjectStore` | Failed initial jobs auto-delete project; `cleanup_orphans()` deletes `staging/` >1h old on server boot. |
| **In-Memory Server State** | `_ServerState` (`ui/server.py`) | `loaded[pid][edge_view]` (`GraphIR`, `RetrievalIndex`, `FunctionGraphAdj`, `DenseIndex`), `GitHubTokenStore` (30m TTL), `OAuthStateStore` (10m TTL), `history_by_project` (50/proj), `ollama_*` settings | `_ServerState` | **Ollama settings & `enable_history` are purely in-memory** and lost on server restart. |
| **Frontend Closure State** | `app.js`, `learn.js`, `studio.js`, `graph.js`, `localStorage` | `localStorage["repolens-theme"]` only persisted client item; rest in JS module closures | 4 separate JS files | `learn.js:cachedTreeFiles` is keyed by `projectId`, not `graph_hash` — **goes stale on same-ID reindex**. |

### What Happens on Repository Lifecycle Events
- **Import:** Creates `ProjectRecord(status="indexing")`, copies/clones files (except `local`), runs `index_codebase` + `RetrievalIndex` + `FunctionGraphAdj`, computes `build_project_card()`, marks `"ready"`.
- **Update / Switch:** Switching updates `active_project_id` (`POST /open`), warms `state.get_view`, resets `app.js` UI state, and dispatches `repolens:project-entered`.
- **Re-index:** `POST /reindex` uses `incremental=True` only for `local` projects; `state.invalidate_project()` clears `state.loaded[pid]`. Note: `LearnStore` clears caches lazily on next `ensure_cache_epoch()`, **not** during reindex, and `comprehend/wiki.py` disk output (`dbs/<pid>/wiki/`) is not wiped.
- **Remove:** `DELETE /projects/{id}` removes `dbs/<id>` and (if not `local`) `workspaces/<id>`, deletes entry from `projects.json`, and clears `state.loaded[id]`.

---

## 14. Preliminary Live Browser Investigation

Conducted against the running local server (`http://127.0.0.1:8765/`) in Chromium via the Antigravity browser subagent across `/`, `/docs`, `/app?view=intake`, and `/app?demo=1` (`demo-a1ab8e0b92`, `5` files, `10` functions). *(Note: This is a preliminary exploration of major screens and flows, not the exhaustive button-by-button audit reserved for Phase 2.)*

### Verified Runtime Observations & Screenshots

| Surface / Route | Observed Behaviour | Console / Network Status | Screenshot Reference |
|---|---|---|---|
| **Landing Page (`/`)** | `200 OK`, title `"RepoLens — Offline-First Codebase Intelligence for Developers"`. Renders Hero, CTAs (`Open Studio ->`, `Try the Sample Demo`, `Active locally: Repolens (733 files) · Resume ->`), interactive `System Map` SVG, Challenge section, 4-column footer. | Zero console errors; all assets + `GET /api/v1/projects` `200 OK`. | [final_step_6.png](file:///C:/Users/REVANTH%20VISHNU%20REDDY/.gemini/antigravity/brain/3318566a-f937-4dab-8ace-36bfa58fc642/browser_evidence/7b50e70a-a55a-4f45-8d4c-d167d7b3b659/final_step_6.png) |
| **Docs Hub (`/docs`)** | `200 OK`. Two-column sticky aside + article (`Quickstart`, `Studio Workspaces`, `Languages`, `Pipeline`, `Operating Modes`, `Security`, `Comparison Notes`). | Zero console errors; all assets `200 OK`. | [final_step_27.png](file:///C:/Users/REVANTH%20VISHNU%20REDDY/.gemini/antigravity/brain/3318566a-f937-4dab-8ace-36bfa58fc642/browser_evidence/7b50e70a-a55a-4f45-8d4c-d167d7b3b659/final_step_27.png) |
| **Intake (`/app?view=intake`)** | Shows 2 ready projects (`83.0 MB` total) and 3 intake cards. Local path placeholder clips inside input; `Connect GitHub` remains primary CTA even with `oauth_configured: false` and displays an error telling user to enter token *"below"* when the error box is rendered *below* the PAT input. | All 5 boot APIs `200 OK`. | `step_47_shot_3_intake_connect_clicked.png` |
| **Studio `/app?demo=1` Boot** | Initially loads `tab=ask` with Explorer & Source Inspector open, then **jumps asynchronously to `tab=overview`** mid-interaction (`step_12` → `step_16`). Initial `/chats` request cancelled (`status: 0`), retried `200 OK`. | 0 console errors; subsequent APIs `200 OK`. | `step_12_shot_1.png`, `step_16_shot_1.png` |
| **Q&A (`"How does auth work?"`)** | `POST .../ask` `200 OK` (`intent: "FLOW"`, `32.16 ms`), `GET .../source` `200 OK`. Renders disambiguation chips (`__init__`, `verify`, `authorize_request`, `digest_payload`, `TokenVerifier`), narrative summary, flow strip (`authorize_request -> __init__`), follow-ups, `Show Evidences (1)`. **Quirk:** Selected `__init__` as primary target, and Source Inspector remained hidden after switching back from Overview. | `200 OK`; 0 console errors. | `step_18_shot_1.png` |
| **Explore (`overview`, `arch`, `graph`, `cards`)** | All 4 tabs render cleanly: KPI cards + PageRank hubs; Layers SVG (`Business Logic (1 files)` typo); SVG dependency graph (`2/2 nodes · 1 edges`); Project comprehension card + provenance statements. | All APIs `200 OK`. | `step_20_shot_2.png`, `step_22_shot_{1,2,3}.png` |
| **Repo Docs (`wiki`), `impact`, `improve`** | Wiki renders 3-column reader with Mermaid flowchart & `On This Page`; Impact shows 5 fragile files (`Tests: 0` despite 1/9 test linkage in Overview); Improve shows 8-item checklist (`6 PASS, 2 ATTENTION`) & 3 findings (`Total: 3info: 3` missing space). | All APIs `200 OK`. | `step_24_shot_{1,2}.png`, `step_49_shot_1_tab_improve.png` |
| **Learn (`read`, `practice`, `interview`, `design`)** | `read` (`python/auth.py`), `practice` (5-Q quiz + answer verify), `interview` (2-min walkthrough + 8 Qs), and `design` (auth block + 2 drills + 10 prompts + 70 concepts) all load `200 OK`. **Confirmed Crash:** Clicking `Glossary` in `interview` throws JS `TypeError`: `(data.terms \|\| data.glossary \|\| []).slice is not a function or its return value is not iterable`. | `GET .../learn/glossary` `200 OK` (dict), runtime JS error rendered in UI. | [final_step_57.png](file:///C:/Users/REVANTH%20VISHNU%20REDDY/.gemini/antigravity/brain/3318566a-f937-4dab-8ace-36bfa58fc642/browser_evidence/7b50e70a-a55a-4f45-8d4c-d167d7b3b659/final_step_57.png) |
| **Settings & Shell (`1280x800`)** | Left rail clips `UNDERSTAND` → `UNDERSTAN` and clips `Settings` at bottom; repo `<select>` wraps `"demo_repo (bundled sample)"` onto 3 lines; **`Source:` and `Languages:` badges render empty** in Settings (`#top-proj-source`/`#top-proj-langs` hidden by `@media (max-width: 1480px)` / `<= 1360px` CSS!). | `200 OK`. | `step_24_shot_4.png` |

---

## 15. Reconstructed Actual User Journeys

1. **First Visit & Onboarding (`/` → `/app`):** User lands on `/` (`website.html`), explores interactive previews, clicks `Try the Sample Demo` (`/app?demo=1`) or `Open Studio` (`/app`). *Friction:* `/app?demo=1` briefly shows `tab=ask` then jumps to `tab=overview` once polling/opening settles, and `website.html` offers no inline path/repo input (must navigate to `/app`).
2. **Importing a Repository (`/app?view=intake`):** User picks Upload (folder/ZIP), Local folder (`Browse…` / `Pre-scan` / `Index folder`), or GitHub (OAuth or collapsed PAT). Watches live progress (`400 ms` poll) → lands in Workspace. *Dead end / quirk:* Without OAuth env vars, `Connect GitHub` is still primary and errors out pointing "below" the PAT box.
3. **Asking Questions & Inspecting Citations (`Ask` → `Source Inspector`):** User asks `"How does auth work?"`, sees `FLOW` summary + disambiguation + inline `file:line` buttons + `Show Evidences`. Clicking a citation fetches `/source` and highlights lines—*unless* the right Source Inspector pane was toggled/hidden on narrow screens or after tab switches, in which case the fetch succeeds silently off-screen!
4. **Switching from Deterministic Q&A to Hybrid Search or Local LLM:** User hits `Search instead` (forces `CONCEPT`) or opens `Intelligent Code Search` (`tab=search-rag`) for RRF filters, or expands Settings `<details id="settings-advanced-ai">` to configure Ollama, then returns to Ask and clicks `Synthesize (LLM)`. *Friction:* Two separate search UXs (`Ask` vs `Hybrid Search`), and `Settings` hides AI config inside a collapsed `<details>` while the top-level `Models` rail item was removed.
5. **Architecture → Impact → Docs Workflow:** User inspects `Layers`/`Flows` (`tab=arch`), checks `Fragile Files` (`tab=impact`), clicks `Structured Doc` to jump to `tab=docs` (`file_block`), or opens `Repo Docs` (`tab=wiki`) to browse module docs and stale-page banners. *Coupling quirk:* Cross-tab jumps rely on mutating `#docs-target-input` + synthetic `.click()`, and clicking a stale wiki page in `tab=impact` fires both `loadWikiCatalog()` and `openWikiPage()` concurrently (`learn.js:875-876`).
6. **Guided Learning & Interview Prep (`tab=learn-hub`):** User follows `Learn` → `Read` → `Practice` → `Interview` → `System Design`. *Broken spots:* Clicking `Glossary` throws a JS `TypeError`; expanding `Classic System Design Prompts` or `Concept Notes` in `Design` shows only titles because `description`/`body` keys do not exist in the API response; `Mark as Studied` and `Save Note` exist in `learn.db` with no UI controls (`studied_items` always `0`).
7. **Switching or Re-indexing Repositories:** Topbar `<select>` switches projects cleanly, and `Settings → Re-index Repository` re-runs indexing. *Staleness quirk:* `learn.js:cachedTreeFiles` is not invalidated on same-ID reindex, and changing `#edge-view-select` in Settings does not refresh already-rendered tabs.

---

## 16. Externally Integrated Functionality & Attribution

Per `THIRD_PARTY.md`, `docs/FOUR_REPO_INTEGRATION_PLAN.md`, `docs/FOUR_REPO_IMPLEMENTATION_REPORT.md`, and module docstrings, RepoLens adapted algorithms and UX patterns from **four reference open-source repositories** via original Python/JS implementations (zero external AI SDKs, zero LlamaIndex/ChromaDB, zero external CDNs, zero source code copied from analyzed repos into wheels):

| Upstream Inspiration & License | Adapted Capabilities | Current Location in RepoLens | Integration Status & Excluded Parts |
|---|---|---|---|
| **CodeWiki** (`FSoft-AI4Code/CodeWiki`, MIT) | Mermaid label quoting/validation; artifact classification; coalesced module wiki + Kahn topo order + offline HTML + TechDocs; GraphDiff stale-doc detection; SVG lightbox & theme persistence | `learn/mermaid.py`, `learn/artifacts.py`, `comprehend/wiki.py`, `learn/diff_stale.py`, `ui/static/{studio.js,graph.js,theme.js,tokens.css}` | **Well integrated** into `GraphIR` & `ui/server.py` (except `validate_mermaid_basic` & `extract_doc_references` unused; `added_files` mismatch). Excluded: LLM doc agents, 10 extra grammars, CDN JS. |
| **local-ai-generate-docs** (`handleryouth/local-ai-generate-docs`, ISC) | Fragile-files ranking, k-hop blast radius, git-diff impact; Documentation Studio (`readme`, 3-part `file_block`, `diff_commit`) | `learn/impact.py`, `comprehend/docs_studio.py`, `ui/static/studio.js` | **Well integrated** (read-only copyable comment headers instead of mutating user source files). |
| **LocalRAG-Pro** (`ethicals7s/LocalRAG-Pro`, MIT) | Hybrid RRF search (`B0+B2+B3[+B5]`), retrieval evaluator, follow-up coreference; SQLite persistent chats + MD/JSON export; disk staleness check | `ask/hybrid_rag.py`, `learn/store.py` (`chat_sessions`), `learn/impact.py`, `ui/static/{app.js,studio.js}` | **Partially disconnected:** `hybrid_search()` powers `/search/hybrid` and `resolve_followup_question()` powers `/ask`, **but `/ask` uses `B3`/`B7` rather than `hybrid_search`**. Excluded: Tauri, PDF ingestion, Gumroad stub. |
| **LocalLLM** (`aswinfrancis91/LocalLLM`, MIT per audit doc) | Local Ollama `/api/tags` probe, runtime tuning (`temp`, `num_ctx`, `max_tokens`), 4 prompt presets, streaming synthesis | `ask/ollama_client.py`, `ui/server.py` (`/models/*`, `/ask/synthesize`), `ui/static/studio.js` | **Opt-in & isolated** (`--offline` blocks with `403`; hidden inside collapsed Settings `<details>`). Excluded: LlamaIndex + ChromaDB. |

**Attribution & Licensing Caveat:** `LICENSE` and `CITATION.cff` remain `OWNERS TO DECIDE`, while `THIRD_PARTY.md` documents all 12 core deps, optional extras, `intfloat/e5-small-v2` (MIT), Ctags (GPL-2.0 eval-only), ripgrep (MIT/Unlicense), PyCG (Apache-2.0), and the 4 adapted reference architectures.

---

## 17. Testing, Linting, Typechecking & Runtime Verification

All commands below were executed directly in the workspace `.venv` (`Python 3.13.3`) against the current branch + uncommitted working tree:

| Check / Command | Outcome | Exact Observed Results & Blockers |
|---|---|---|
| `repolens doctor` | **PASS** (`exit 0`) | `"status": "ok"`, Python `3.13.3`, SQLite `3.49.1`, all 7 Tree-sitter adapters OK (`python`/`js`/`ts`/`java`/`go` full; `c`/`cpp` partial). |
| `repolens version --verbose` | **PASS** (`exit 0`) | Version `0.1.0`, `feature_schema_version: 1.0.2` (`81860d5e8db45b9e`), SQLite schema `3`; `fastapi 0.166.0`, `uvicorn 0.56.0`, `jsonschema 4.26.0`; `lightgbm`/`scikit-learn`/`sentence-transformers`/`torch` `"not-installed"`. |
| `repolens eval guard` | **PASS** (`exit 0`) | `OK: zero held-out/test-split repository references found in tests/.` |
| `repolens qa verify-splits` | **PASS** (`exit 0`) | `bench/splits.json` `sha256_valid: true`, `unexcepted_low_parse_test_repos: []`. |
| `repolens content verify` | **PASS** (`exit 0`) | `ok: true`, `content_hash: 1eba6fe40bb741b2`, `errors: []`, `draft_items_total: 316`. |
| `repolens exp check-preconditions` | **GATED** (`ready_for_final: false`) | Fails 4/5: `bench/FROZEN.lock` missing, `bench/labels/final.jsonl` missing, `ANALYSIS_PLAN.md` unsigned (`PENDING` vs `b764e81274c46b10`), `36 uncommitted path(s)`. Passes: `feature_and_pool_config`. |
| `pytest` (unfiltered) | **COLLECTION ERROR** (`exit 2` / `1`) | Collected 208 items with **3 collection errors** (`test_phase4_synthetic_e2e.py`, `test_exp_stats.py`, `test_rank.py`) due to `ModuleNotFoundError: No module named 'numpy'`. |
| `pytest --ignore=tests/integration/test_phase4_synthetic_e2e.py --ignore=tests/unit/test_exp_stats.py --ignore=tests/unit/test_rank.py` | **204 passed, 2 failed, 2 skipped** (`157.11s`) | **Failures (2):** `tests/unit/test_paper.py::test_paper_numbers_and_check_clean` & `test_paper_cli_commands` (`ModuleNotFoundError: No module named 'matplotlib'`). **Skipped (2):** `test_ui_browser_e2e.py` (`playwright` absent), `test_ui_scale.py` (`playwright` absent). |
| `ruff check src tests` | **FAIL** (`exit 1`, **2 errors**) | `I001` unsorted imports in `src/repolens/ui/server.py:3`, `B007` unused loop variable `route` in `tests/unit/test_ui_github.py:454`. |
| `mypy src` | **FAIL** (`exit 1`, **172 errors in 17 files**) | Missing-stub imports (`numpy`, `matplotlib`, `sentence_transformers`) + strict typing errors concentrated in `learn/rules/engine.py`, `learn/quiz/engine.py`, `learn/architecture.py`, `learn/design/engine.py`, `learn/cli.py`, `ask/answer.py`, `ask/explainer.py`. |

### Test Suite Realness vs. Mocking & Coverage Gaps
- **Real Integration:** Core indexing, adapters, resolvers, SQLite migrations, `O17` evidence, `comprehend`, `learn` core, and `retrieve` run against real Tree-sitter parsers, real SQLite files, and real `git` repos without mocks.
- **Test Harness Simulation / Stubbing:** `ui/` tests use `_SyncASGITestClient` / `httpx.ASGITransport` (zero-socket ASGI) and local `ThreadingHTTPServer` stubs (`_FakeGitHubServer`, `_OAuthStubHandler`); `test_ollama_synthesize_mock` monkeypatches `urllib.request.urlopen`; `test_eval_tools.py` parses canned CLI stdout fixtures rather than invoking live `ctags`/`rg`/`lizard`/`radon`/`PyCG`.
- **Untested / Environment-Blocked Modules:** `exp/closeout.py` has zero test imports; live `Ollama` streaming/doc-polish, `DenseIndex` (`B5`), `TrainedRanker` (`B6`/`B7`), `eval/tools/*` live subprocesses, `swebench_e9.py` real transfer, `test_ui_browser_e2e.py` (stale selectors + missing `playwright`), and `Dockerfile` are unverified at runtime in this environment.

---

## 18. Performance, Efficiency, Reliability & Security

### Performance & Scalability Observations
- **Measured in Runtime/Tests:**
  - `answer_question` for `"How does auth work?"` on `demo_repo` executed in **`32.16 ms`** (observed live in browser).
  - Full 204-test suite ran in **`157.11 s`**.
- **Theoretical Complexity & Implemented Optimizations:**
  - `pipeline.py` uses serial parsing below `AUTO_PARALLEL_MIN_FILES = 300` (avoiding Windows process-spawn overhead) and `ProcessPoolExecutor(max_workers=min(4, cpu))` above `300`, plus `ParseCache` (`cache.db`) for `--incremental`.
  - `c_cpp_adapter.py` uses `bisect_right` for O(log N) visibility lookup; `metrics/complexity.py` maps spans in O(|AST|); `learn/architecture.py` caches request flows (24 entries); `comprehend/wiki.py` caches catalog (24) & pages (80).
- **Bottlenecks & Blocking Operations:**
  - **Synchronous startup indexing (`ui/server.py`):** `create_ui_app(background_index=...)` ignores `background_index` and blocks startup synchronously when passed `source_path`.
  - **Full-body multipart buffering (`ui/security.py:parse_multipart_form_data`):** Calls `await request.body()` into RAM before parsing up to `210 MiB` (`max_parts=6000`).
  - **Uncached per-request computations:** `learn/rules/analyze_findings` skips `LearnStore` cache whenever `exclude_noise=True` (the UI default, `server.py:2100`); `learn/class`, `learn/file`, `learn/module` lessons are uncached; `ask/answer.py` & `comprehend/cards.py` recompute PageRank on every project-card / hotspot call; `ollama_client` has no response cache.
  - **Frontend event-loop / DOM issues:** `graph.js:291-304` leaks `window` `mousemove`/`mouseup` listeners on every graph render; `app.js:openSource` chunks large files via `requestAnimationFrame` (450 + 400 rows/frame) and disables syntax highlighting for lines `>500` chars.

### Reliability & Security Posture
- **Strong Controls Implemented (`ui/security.py`, `ui/intake.py`, `ui/server.py`):**
  - **Pure-ASGI `_SecurityASGIMiddleware`:** Validates `Host` (loopback-only unless `--allow-remote`), blocks cross-origin browser requests (`Origin`/`Referer`), enforces `X-RepoLens-CSRF` (`secrets.compare_digest`), sets strict `Content-Security-Policy` (`default-src 'self'; object-src 'none'; frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`, and rate-limits `/api/v1/intake*` (`180 req/60s`).
  - **Hostile Intake Guards:** Double-URL-decode `safe_canonical_file` symlink-aware containment; `validate_rel_archive_path` blocks `..`, drive letters, UNC, NTFS ADS `:`, trailing dots/spaces, and Windows 8.3 short-names; ZIP extraction rejects symlinks, special files, zip-bombs (`>25x`, `>500 MiB`), and nested archives; `git clone` disables hooks (`core.hooksPath=<empty>`), submodules, LFS smudging, and strips credentials from `.git/config`.
  - **Secret Redaction & `--offline` Lock:** `SecretRedactor` scrubs GitHub/AWS/Bearer/Basic tokens; `GitHubTokenStore` is memory-only (30m idle TTL); `--offline` returns `404` on GitHub intake and `403` on all Ollama routes.
- **Identified Security & Reliability Gaps:**
  1. **Ollama SSRF Surface (`ask/ollama_client.py:validate_ollama_url`):** Only verifies `http`/`https` scheme and non-empty `netloc` — does **not** restrict to loopback (`127.0.0.1`/`localhost`), allowing SSRF to LAN/cloud metadata URLs via `/api/v1/models/{probe,config,test}` when not `--offline`.
  2. **Remote Access Token Gaps (`ui/server.py`):** `--allow-remote` token is checked with `secrets.compare_digest` on `/api*`, **but** `/static/*`, `/studio`, and `/github` bypass token validation, and HTML routes (`/`, `/app`, `/docs`) use non-constant-time `!=`.
  3. **Multipart Filename Parsing Edge Case (`ui/security.py:415-427`):** Regex `filename="([^"]*)"` breaks on single quotes or RFC 5987 `filename*=UTF-8''...`.
  4. **Prompt Injection Exposure (if Ollama enabled):** Source code comments/docstrings/bodies (up to `600` chars × 5 excerpts or `6000` chars markdown) are interpolated verbatim into Ollama prompts without sanitization delimiters beyond prompt instructions, and Ollama output is not citation-checked.
  5. **Uncaught Promise Rejections & Silent Cancellation Limits:** Several `app.js`/`studio.js` click handlers omit `.catch()`; `IndexJobManager.cancel_job()` cannot interrupt `index_codebase()` mid-parse/resolve.

---

## 19. Master Feature Inventory

Status legend: **Verified** = Fully implemented and runtime verified | **Unverified** = Implemented but not runtime verified | **Partial** = Partially implemented | **Backend-only** | **Frontend-only** | **Disconnected** | **Broken** | **Mock/Stub** | **Legacy/Unused**.

| ID | User-Facing Name | Internal Name / Location | Purpose & Problem Solved | Entry Point & APIs | Key Deps / Storage | Current Status |
|---|---|---|---|---|---|---|
| **F-01** | Core Polyglot Indexer | `pipeline.index_codebase`, `ingest/`, `adapters/`, `graph/`, `resolve/`, `metrics/` | Offline parse + GraphIR + Tier-2 resolution + complexity metrics | `repolens index`, `IndexJobManager`; `repolens.db` v3, `cache.db` | Tree-sitter (7 langs), `ast`, SQLite WAL | **Verified** (CLI + UI `demo` & `Repolens` DBs; `PyCG` optional) |
| **F-02** | Public Website & Docs Hub | `website.{html,css,js}`, `docs.html`, `tokens.css`, `theme.js` | Product marketing landing (`/`) & offline reference (`/docs`) | `GET /`, `GET /docs`, `GET /api/v1/projects` | Static assets + `theme.js` | **Verified** (live browser `200 OK`) |
| **F-03** | Upload Intake (Folder/ZIP) | `UploadManager`, `extract_zip_safely` (`ui/intake.py`, `app.js`) | Browser-based offline codebase ingestion with zip-bomb/slip protection | `#card-upload`; `POST /intake/upload/{begin,batch,finish,zip}` | `staging/`, `workspaces/`, `IndexJobManager` | **Unverified in browser** (unit-tested via ASGI; `upload/cancel` orphaned) |
| **F-04** | Local Folder / File Intake | `scan_local_path`, `pick_local_folder` (`ui/intake.py`, `app.js`) | Zero-copy in-place indexing with native OS folder picker & size confirmation | `#card-local`; `POST /intake/local/{pick,scan,open}` | `tkinter` subprocess, `IgnoreMatcher` | **Verified** (`Repolens` 733-file project active; picker unit-tested) |
| **F-05** | GitHub Import (OAuth + PAT) | `GitHubClient`, `OAuthStateStore`, `GitHubTokenStore` (`ui/intake.py`, `security.py`) | Public/private GitHub clone/zipball import with OAuth 2.0 & PAT fallback | `#card-github`; `/intake/github/*` (9 routes) | `git` CLI / `urllib`, in-memory PAT store | **Partial / Unverified live** (OAuth unconfigured by default; stub-tested; error UI placement bug) |
| **F-06** | Project Registry & Lifecycle | `ProjectStore` (`ui/storage.py`), `repolens projects` | Manage indexed projects, rename, delete, clear, reindex, disk footprint | Topbar switcher, Intake cards; `/api/v1/projects*` | `projects.json`, `dbs/`, `workspaces/` | **Verified** (list/open/switch verified live; `needs_reindex` schema check) |
| **F-07** | Contextual Q&A Workspace | `ask/{router,answer,explainer}.py`, `rules.yaml`, `app.js` | Deterministic 9-intent Q&A with AST/flow prose, disambiguation & verified citations | `tab=ask`; `POST /projects/{id}/ask`, `GET .../examples` | `RetrievalIndex`, `FunctionGraphAdj`, `evidence/`, `cards.py` | **Verified** (`How does auth work?` live; unit tests pass; `__init__` ranking quirk) |
| **F-08** | Persistent Q&A Chats & History | `LearnStore` `chat_sessions` (`learn/store.py`), `app.js` | Save/load/delete multi-turn Q&A threads; MD/JSON export; session quick chips | `#ask-chats-sidebar`; `/chats*`, `/history*` | `learn.db` (`chat_sessions`), `_ServerState` | **Partial** (`GET /chats` verified; Save/Delete/History toggle unit-tested only) |
| **F-09** | Intelligent Hybrid Search | `ask/hybrid_rag.py`, `retrieve/`, `studio.js` | Metadata-filtered Weighted RRF (`B0+B2+B3[+B5]`) + live retrieval evaluator | `tab=search-rag`; `POST /search/hybrid`, `POST /retrieval/evaluate` | `RetrievalIndex`, `FunctionGraphAdj`, optional `DenseIndex` | **Verified UI load / Unverified search submit** (unit-tested; disconnected from `/ask`) |
| **F-10** | Dense Semantic Retrieval (`B5`) | `retrieve/dense.py` (`DenseIndex`, `intfloat/e5-small-v2`) | Local CPU dense cosine search & pool features (`B6d`/`B8`) | `--system B5`, UI `B5` option (disabled) | `[dense]` (`torch`, `sentence-transformers`, `numpy`) | **Unavailable in `.venv`** (falls back to `B3`) |
| **F-11** | Learned Ranker (`B6`/`B7`/`B8`) | `features/`, `rank/{learners,cv,dataset}.py` | 41-feature LR/LightGBM supervised reranking + SHAP attribution (`ML_PREDICTION`) | `repolens ui --model`, `repolens rank`, `ask/answer.py` | `[rank]` (`numpy`, `sklearn`, `lightgbm`) | **Unavailable in `.venv`** (`--model` Ask path works only if `[rank]` installed) |
| **F-12** | Evidence Bundles (`O17`) | `evidence/{builder,paths,render,stats}.py`, `schema.json` | JSON Schema v1.0.0 3-hop path proofs (`EXTRACTED_FACT` vs `STATIC_INFERENCE`) | Ask `Show Evidences`, `repolens evidence`; `GET /bundle` (orphaned) | `SourceReader`, `en.yaml`, `jsonschema` | **Verified** (via Ask UI & unit tests; `/bundle` route unused by frontend) |
| **F-13** | Comprehension Cards (5 Levels) | `comprehend/{cards,render,cli}.py` | Line/Function/File/Module/Project summaries, Tarjan SCC, PageRank hubs | `tab=cards`, `tab=overview`, `repolens explain`; `GET /card`, `/stats` | `GraphIR`, `ts_utils` | **Verified** (no `class` card in `cards.py`; UI rejects `level=class`) |
| **F-14** | Dependency Neighbourhood Graph | `graph.js`, `server.py:_neighbourhood_payload` | Interactive concentric SVG call/import/inheritance/test graph + lightbox | `tab=graph`, `tab=explore-hub`; `GET /neighbourhood` | `GraphIR`, `graph.js` | **Verified** (`mousemove`/`mouseup` listener leak on re-render) |
| **F-15** | Source Inspector & Code Tree | `app.js:openSource`, `server.py:api_v1_source` | Collapsible Prod/Test/Partial tree, syntax highlighting, find, jump-to-line-card | `#pane-left`, `#pane-right`; `GET /tree`, `GET /source` | `safe_canonical_file`, disk read | **Verified** (stay hidden after tab switch unless toggled) |
| **F-16** | Repo Wiki & TechDocs Export | `comprehend/wiki.py`, `studio.js` | Coalesced modules, Kahn topo order, 3-col Wiki reader, offline HTML & TechDocs | `tab=wiki`, `#wiki-modal`, `repolens wiki`; `/wiki*` | `GraphIR`, `learn/impact`, `learn/artifacts` | **Verified** (`tab=wiki` live; `POST /wiki` & `format=json` unverified in browser) |
| **F-17** | Interactive Docs Generator | `comprehend/docs_studio.py`, `studio.js` | 5 templates (`readme`, `overview`, `module`, `file_block` comment header, `diff_commit`) | `tab=docs`; `POST /docs/generate` | `cards`, `wiki`, `learn/{architecture,artifacts,impact}` | **Unverified in browser** (unit-tested via ASGI) |
| **F-18** | Architecture, Flows & Diagrams | `learn/architecture.py`, `learn/mermaid.py`, `learn/artifacts.py` | 7-layer inference, HTTP/CLI request flows, 5 SVG+Mermaid diagrams, build/CI artifacts | `tab=arch`, `repolens architecture`; `/learn/{architecture,diagram,artifacts}` | `classify_file_roles`, `tarjan_scc` | **Verified** (`tab=arch` live; `validate_mermaid_basic` unused) |
| **F-19** | Change Impact, Diff & Staleness | `learn/{impact,diff_stale}.py`, `learn.js`, `app.js` | Fragile files, k-hop blast radius, `git diff` impact, disk staleness, stale wiki links | `tab=impact`, topbar pill, `repolens impact`; `/impact`, `/diff`, `/staleness` | `GraphIR`, `git` CLI, `wiki.py` | **Partial / Verified** (`tab=impact` live; `Tests: 0` discrepancy; `added_files` & `git_impact` mismatches) |
| **F-20** | Health & Security Rules (`Improve`) | `learn/rules/engine.py`, 4 rule YAMLs, `learn.js` | 69 declarative rules, secret redaction, `# repolens: ignore`, checklist, SARIF/MD | `tab=improve`, `repolens improve`; `/learn/findings*` | `LearnStore` (`finding_status`) | **Verified** (`DEP-002` broken; `DUP-002` window mismatch; `exclude_noise=True` bypasses cache) |
| **F-21** | Guided Path & Code Lessons | `learn/explain_{line,function,file}.py`, `learn/content.py`, `learn.js` | Top-25 reading path, line-by-line AST narration (`predict-first`), fn/class/file/module lessons | `tab=learn`, `tab=read`, `repolens path|explain --lesson`; `/learn/{overview,lines,function,class,file,module}` | `LearnStore`, 7 template YAMLs | **Verified** (`tab=read` live; `mark_studied` & `save_note` unused) |
| **F-22** | Adaptive Practice Quiz | `learn/quiz/engine.py`, `learn.js` | 12 deterministic predict-then-reveal generators + Leitner spaced repetition | `tab=practice`, `repolens quiz`; `/learn/quiz*` | `LearnStore` (`quiz_progress`) | **Partial / Broken logic** (live quiz works, but Leitner key mismatch resets adaptive boxes to `1`; distractor string mismatches) |
| **F-23** | Interview Prep, Explain-Back & Glossary | `learn/interview/engine.py`, `learn/explain_back.py`, `glossary.yaml` | 2/5-min walkthroughs, 160 premise-checked Qs, keyword explain-back, glossary | `tab=interview`, `repolens interview`; `/learn/{interview,explain-back,glossary}` | `questions.yaml`, `LearnStore` | **Broken (Glossary)** / **Verified (Interview)** (Glossary throws JS `TypeError`; `talking_points` mismatch) |
| **F-24** | System Design & Concept Notes | `learn/design/engine.py`, 70 concept `.md`, `design_prompts.yaml` | 9 building blocks, Scale-it drills, 10 classic prompts, 70 filterable concept notes | `tab=design`, `repolens design`; `/learn/design` | `packages.yaml`, `concepts/*.md` | **Partial / Broken** (renders list, but expanded prompts & concept bodies are blank due to field mismatches) |
| **F-25** | Opt-in Local Ollama AI | `ask/ollama_client.py`, `studio.js`, `app.js` | Health probe, model selection, config tuning, streaming Ask synthesis, doc polish | `#settings-advanced-ai`, `#btn-ask-ollama`, `#btn-docs-polish`; `/models/*`, `/ask/synthesize` | External Ollama daemon, `urllib` | **Unverified live** (unit-tested with mock `urlopen`; SSRF URL validation gap; no citation check) |
| **F-26** | Legacy Search & Evidence Routes | `server.py` (`/api/*`, `/search`, `/bundle`, `/api/v1/ask`) | Backward-compatible Phase 5 REST endpoints | HTTP only | `RetrievalIndex`, `evidence` | **Legacy / Orphaned** (no frontend callers) |
| **F-27** | Research Benchmark Suite | `qa/`, `audit/`, `exp/`, `eval/`, `paper/`, `release/` | 42-repo RQ-A/RQ-B harness, E8 blind audit, LaTeX macros/checker, O22 release zip | CLI (`repolens qa|audit|exp|eval|paper|release`) | `[eval]`, `[rank]`, `[dense]`, Ctags/rg/PyCG | **Backend-only** (`paper` failing on `matplotlib`; `exp final-test` gated) |

---

## 20. Master UI Interaction Inventory

Organized as a Phase-2 browser-testing checklist covering `/`, `/docs`, and `/app` (`website.html`, `docs.html`, `index.html`). Status reflects Phase-1 observation (`Verified`, `Broken`, `Dead`, `Unverified`).

### A. Public Landing (`/`) & Docs Hub (`/docs`)
| ID | Label / Selector | Location | Intended Purpose | Handler / Backend | Phase-1 Status |
|---|---|---|---|---|---|
| **UI-W01** | `Theme` (`#site-theme-btn`) | `/` & `/docs` header | Cycle `dark -> light -> system` | `website.js` -> `RepoLensTheme.cycle()` | **Verified** |
| **UI-W02** | `Open navigation menu` (`#mobile-menu-toggle`) + `#mobile-nav-drawer a` | `/` & `/docs` (<=900px) | Toggle mobile drawer | `website.js` | **Unverified** (tested at 862px/1280px) |
| **UI-W03** | `Open Studio` / `Try the Sample Demo` / `#hero-active-studio-pill` | `/` Hero & CTAs | Launch `/app` or `/app?demo=1` or resume active project | `website.js:probeActiveStudioProject()` (`GET /api/v1/projects`) | **Verified** |
| **UI-W04** | `#hero-system-svg .hero-node` (7 nodes) | `/` Hero card | Highlight node links & update `#hero-node-readout` | `website.js` (`mouseenter`/`focus`/`click`/`keydown`) | **Unverified** (SVG verified visible) |
| **UI-W05** | `.problem-item[data-problem]` (4 items) | `/` Challenge section | Highlight `#convergence-svg` paths | `website.js` | **Unverified** |
| **UI-W06** | `.pillar-tab` (3), `.stage-file-btn` (3), `.stage-table tr` (3) | `/` Showcase | Switch Explore/Analyze/Understand preview | `website.js` (client-only mock data) | **Unverified** |
| **UI-W07** | Use-case links (`/app?demo=1&tab=wiki\|impact\|graph`), `.faq-item` (6), `/docs` aside links | `/` & `/docs` | Deep-link Studio tabs & expand FAQ | HTML links & `<details>` | **Unverified** |

### B. Studio Topbar, Navigation Rail & Modals (`index.html`)
| ID | Label / Selector | Location | Intended Purpose | Handler / Backend | Phase-1 Status |
|---|---|---|---|---|---|
| **UI-S01** | `RepoLens` (`#btn-home`) | Topbar | Navigate to `/` | `<a href="/">` | **Verified** |
| **UI-S02** | `#stale-banner-pill` | Topbar (conditional) | Jump to Impact & run snapshot diff | `app.js` -> `switchWorkspaceTab("impact")` + `#btn-impact-diff-stale.click()` | **Unverified** (hidden when not stale) |
| **UI-S03** | `#top-project-select` | Topbar | Switch active project or jump to Intake (`__intake__`) | `app.js:openProject()` (`POST /projects/{id}/open`) | **Verified** (wraps onto 3 lines at 1280px) |
| **UI-S04** | `Search… Ctrl+K` (`#btn-quick-open`) & `#quick-open-modal` | Topbar / Global | Open Quick Open Palette (`Ctrl/Cmd+K`, `Esc`) | `app.js` (filters views, `treeData.files`, symbols) | **Unverified** |
| **UI-S05** | `Settings` (`#btn-settings-top`) & `Help` (`#btn-help` / `#btn-close-help`) | Topbar | Open Settings tab / Help modal | `app.js` (`Esc` does NOT close `#help-modal`) | **Verified** (Settings) / **Unverified** (Help) |
| **UI-S06** | `Recent` (`#btn-recent-top`) | Topbar | Return to recent projects | `app.js:2672` | **Dead** (permanently `.hidden` & `display:none`) |
| **UI-S07** | `.activity-btn` (6): `explore`, `ask`, `docs`, `impact`, `learn`, `settings` | Left `.activity-rail` | Switch activity group & sub-tabs | `app.js:activateActivity()` | **Verified** (`UNDERSTAND` & `Settings` clip at 1280x800) |
| **UI-S08** | `#btn-subview-back` & `.tab-btn` | `#pane-center` header | Back to `explore-hub`/`learn-hub` or switch sub-tabs | `app.js:switchWorkspaceTab()` | **Verified** |
| **UI-S09** | `#models-modal`, `#btn-models-modal`, `#btn-close-models` | Modal (`index.html:1126`) | Open standalone AI Models modal | `app.js:2701`, `studio.js:701` | **Dead** (`#btn-models-modal` missing from HTML; `repolens:load-models-modal` never fired) |
| **UI-S10** | `#svg-lightbox` (`#btn-lb-out`, `#btn-lb-in`, `#btn-lb-fit`, `#btn-lb-close`) | Global overlay | Pan/zoom SVG diagrams (`Esc`, wheel, drag) | `graph.js` | **Unverified** |

### C. Studio Landing & Three Intake Pipelines (`#view-landing`, `#view-progress`)
| ID | Label / Selector | Location | Intended Purpose | Handler / Backend | Phase-1 Status |
|---|---|---|---|---|---|
| **UI-I01** | `#btn-resume-latest`, `#btn-try-demo`, `#btn-clear-projects` | Intake Hero & List | Resume latest / launch demo / clear managed DBs | `app.js` -> `POST /projects/demo`, `POST /projects/clear` | **Verified** (`demo` live) |
| **UI-I02** | `.proj-open-btn`, `.proj-sec-btn` (`Rename`, `Delete`) | `#recent-projects-list` | Open, rename (`PATCH`), delete (`DELETE`) project | `app.js` -> `/projects/{id}` | **Verified** (card display; Rename/Delete unverified) |
| **UI-I03** | `#upload-dropzone`, `#btn-folder-upload`, `#input-folder-upload`, `#input-zip-upload`, `#upload-include-all`, `#btn-start-upload`, `#btn-clear-upload` | `#card-upload` | Drag/select folder or ZIP, preview filtered count, upload & index | `app.js` -> `POST /intake/upload/{begin,batch,finish,zip}` | **Partial / Broken ARIA** (`#upload-dropzone` has `role="button"` but no `click`/`keydown` handler) |
| **UI-I04** | `#input-local-path`, `#btn-local-browse`, `#btn-local-scan`, `#btn-local-open`, `#local-confirm-large` | `#card-local` | Native folder picker, pre-scan, in-place open | `app.js` -> `POST /intake/local/{pick,scan,open}` | **Unverified live** (input placeholder clips at 1280px) |
| **UI-I05** | `#gh-include-private`, `#btn-gh-connect`, `#gh-pat-fallback`, `#input-gh-token`, `#btn-gh-signin`, `#btn-gh-signout`, `#input-gh-repo-filter`, `#gh-visibility-filter`, `.gh-repo-item`, `#btn-gh-load-more`, `#gh-branch-select`, `#btn-gh-import`, `#btn-gh-change` | `#card-github` | OAuth / PAT auth, filter/list repos, pick branch, clone/import | `app.js` -> `/intake/github/*` | **Verified (Error quirk)**; OAuth click shows error pointing "below" PAT; `#btn-gh-inspect`/`#btn-gh-preview-tree`/`#gh-tree-preview` **Dead** in `app.js` |
| **UI-I06** | `#btn-prog-cancel`, `#btn-prog-back`, `#btn-start-asking` | `#view-progress` | Cancel job / back / enter workspace | `app.js` -> `GET /jobs/{id}`, `POST .../cancel` | **Unverified live** |

### D. Explorer, Source Inspector & All 18 Workspace Tabs
| ID | Controls / Selectors | Tab / Pane | Handler & Backend | Phase-1 Status |
|---|---|---|---|---|
| **UI-E01** | `#tree-filter`, `button[data-tree-mode]` (`Prod`/`All`/`Tests`/`Partial`), `.tree-folder-btn`, `.tree-file-btn`, `.tree-sym-btn` | `#pane-left` | `app.js` -> `GET /tree`, `openSource()`, `loadNeighbourhood()` | **Verified** (collapses/hides after switching tabs) |
| **UI-E02** | `#btn-src-copy`, `#btn-src-explain`, `#btn-src-doc`, `#btn-src-impact`, `#source-find-input`, `.src-ln` | `#pane-right` | `app.js` -> `GET /source`, jumps to `read` / `docs` / `impact` / `cards` | **Verified** |
| **UI-E03** | `.hub-card` (4) + `overview` hub links | `tab-explore-hub`, `tab-overview` | `app.js` -> `GET /stats` | **Verified** (`tab=overview` steals focus after `/app?demo=1` load) |
| **UI-E04** | `#arch-diagram-kind`, `#chk-arch-excl-noise`, `#btn-arch-load`, `#btn-arch-lightbox`, `#btn-arch-copy-mermaid`, `g.arch-cluster` | `tab-arch` | `learn.js` -> `GET /learn/{architecture,diagram,artifacts}` | **Verified** (`#arch-diagram-kind` lacks `change` listener; `"1 files"` typo) |
| **UI-E05** | `#nb-search-input`, `#btn-nb-find`, `#nb-depth`, `#nb-status`, `#nb-kind`, `#btn-nb-refresh`, `#btn-nb-lightbox`, graph zoom/nodes | `tab-graph` | `app.js` + `graph.js` -> `GET /neighbourhood` | **Verified** (`graph.js` leaks `window` listeners per render) |
| **UI-E06** | `#card-level` (`project`/`module`/`file`/`function`/`line`), `#card-target`, `#btn-card-load`, `#btn-card-copy` | `tab-cards` | `app.js` -> `GET /card` | **Verified** |
| **UI-E07** | `#btn-chat-new`, `#saved-chats-list`, `#ask-form`, `#ask-input`, `#ask-submit`, `#btn-ask-ollama`, `#example-chips`, `.ask-starter-btn`, `#btn-ask-save`, `#btn-ask-export-{md,json}`, `#btn-ask-clear`, `#btn-search-instead`, `#ask-disambiguation`, `#ask-followups`, `#btn-toggle-evidence`, `#chk-history-optin` | `tab-ask` | `app.js` -> `POST /ask`, `POST /ask/synthesize`, `/chats*`, `POST /history/toggle` | **Verified** (Ask Q&A live; Ollama/Save/Export/History unverified live) |
| **UI-E08** | `#rag-search-form`, `#rag-query-input`, `#rag-system-select`, `#btn-rag-search`, `#rag-filter-{lang,prefix,kind}`, `#rag-excl-{tests,noise}`, `#btn-rag-eval` | `tab-search-rag` | `studio.js` -> `POST /search/hybrid`, `POST /retrieval/evaluate` | **Unverified live** (tab loads cleanly; search submit untested) |
| **UI-E09** | `#btn-wiki-refresh`, `#btn-wiki-toggle-order`, `#btn-wiki-copy-md`, `#btn-wiki-download-html`, `#chk-wiki-excl-noise`, `#wiki-nav-filter`, `#wiki-module-list`, `#wiki-pager`, `#wiki-source-refs` | `tab-wiki` | `studio.js` -> `GET /wiki/{tree,page,download}`, `GET /diff` | **Verified** (load/render live; toggle order & download unverified) |
| **UI-E10** | `#docs-type-select`, `#docs-target-input`, `#btn-docs-generate`, `#btn-docs-polish`, `#docs-include-diagrams`, `#docs-excl-noise`, `#docs-staged-diff`, `#btn-docs-{copy,export}-md` | `tab-docs` | `studio.js` -> `POST /docs/generate` | **Unverified live** |
| **UI-E11** | `#impact-target-input`, `#impact-hops-select`, `#chk-impact-excl-noise`, `#btn-impact-{target,git,staged,diff-stale}`, `Trace`, `Structured Doc` | `tab-impact` | `learn.js` -> `GET /impact`, `GET /diff` | **Verified** (initial fragile table live; `Trace`/`git`/`diff` unverified; `exclude_noise` omitted on target trace) |
| **UI-E12** | `#improve-search-filter`, `#improve-cat-filter`, `#improve-sev-filter`, `#chk-improve-excl-noise`, `#btn-improve-{load,sarif,md}`, finding status btns | `tab-improve` | `learn.js` -> `GET /learn/findings`, `POST /findings/{fp}/status` | **Verified** (`Total: 3info: 3` spacing bug; status mutation & export unverified) |
| **UI-E13** | `.hub-card` (5), `#btn-learn-{refresh,export,reset}`, `#input-learn-import` | `tab-learn-hub`, `tab-learn` | `learn.js` -> `GET /learn/overview`, `/progress/*` | **Verified** (`learn-hub` live; `tab-learn` unverified) |
| **UI-E14** | `#read-folder-select`, `#read-file-select`, `#read-start-line`, `#read-end-line`, `#chk-predict-first`, `#btn-read-load` (`e`), `#btn-read-file-lesson`, `#lesson-symbol-input`, `#btn-lesson-{function,class}` | `tab-read` | `learn.js` -> `GET /learn/{lines,file,function,class}` (`p` & `e` global keys) | **Verified** (`lines` live; `file`/`function`/`class` & `p`/`e` keys unverified) |
| **UI-E15** | `#btn-quiz-start`, quiz option btns | `tab-practice` | `learn.js` -> `GET /learn/quiz`, `POST /learn/quiz/answer` | **Verified** (live) |
| **UI-E16** | `#iv-walkthrough-mins`, `#iv-role`, `#iv-level`, `#chk-iv-mock`, `#btn-iv-load`, `#btn-iv-glossary`, `#eb-target`, `#eb-text`, `#btn-eb-check` | `tab-interview` | `learn.js` -> `GET /learn/interview`, `GET /learn/glossary`, `POST /learn/explain-back` | **Verified (Interview)** / **Broken (Glossary `TypeError`)** / **Unverified (Explain-back)** |
| **UI-E17** | `#design-concept-filter`, `#btn-design-load`, prompt & concept `<details>` | `tab-design` | `learn.js` -> `GET /learn/design` | **Broken (Blank accordions)** (`description`/`body` vs `summary`/`body_markdown`) |
| **UI-E18** | `#btn-reindex`, `#btn-wiki-modal`, `#btn-switch-project`, `#btn-theme-toggle`, `#btn-toggle-{left,right}`, `#system-select`, `#edge-view-select`, `<details id="settings-advanced-ai">` -> `#models-workbench-root` | `tab-settings` | `app.js` + `studio.js` -> `/reindex`, `/wiki`, `/models/{status,probe,config,test}` | **Partial** (`Source:`/`Languages:` hidden by CSS; `#system-select` & `#edge-view-select` lack `change` listeners) |

---

## 21. Master API Inventory

All `POST`/`PATCH`/`DELETE` `/api*` routes require `X-RepoLens-CSRF`. All `/api*` routes enforce `Host` + `Origin`/`Referer` guards and `--allow-remote` token (when enabled).

### 21.1 HTML, Static & Redirect Routes (6)
- `GET /static/{asset:path}` (path-containment guarded; no remote token)
- `GET /` (`website.html`), `GET /app` (`index.html`), `GET /docs` (`docs.html`) (inject `__REPOLENS_CSRF__`, `__REPOLENS_CONFIG__`; check remote token)
- `GET /studio` (`307 -> /app`; no remote token; unused by frontend)
- `GET /github` (`302` to GitHub repo or offline HTML page; no remote token)

### 21.2 Health, Config, Projects & Jobs (12)
| Route | Params / Body | Response & Backend | Frontend Consumer |
|---|---|---|---|
| `GET /api/v1/health`<br>*(alias `GET /api/health`)* | — | Status, version, `offline`, `operating_mode`, `dense_*`, `active_project_id`, `has_ranker_model`, hashes | `app.js` (`v1` only; `/api/health` legacy) |
| `GET /api/v1/intake/config` | — | Ignore lists (`skip_*`), `archive_extensions`, size/file `limits`, `offline` | `app.js` |
| `GET /api/v1/projects` | — | `{projects, active_project_id, total_disk_bytes}` | `website.js`, `app.js` |
| `POST /api/v1/projects/demo` | `?sync=false` | `{project, job}` (`demo_repo` -> `IndexJobManager`) | `app.js` |
| `POST /api/v1/projects/{project_id}/open` | Path `project_id` | `{project}` + background cache warm | `app.js` |
| `PATCH /api/v1/projects/{project_id}` | `{name}` | `{project}` (`ProjectStore.rename_project`) | `app.js` |
| `DELETE /api/v1/projects/{project_id}` | Path `project_id` | `{deleted}` (`409` if job active) | `app.js` |
| `POST /api/v1/projects/clear` | — | `{cleared}` (`409` if any job active) | `app.js` |
| `POST /api/v1/projects/{project_id}/reindex` | Path `project_id` | `{project, job}` (`incremental` if `local`) | `app.js` |
| `GET /api/v1/jobs/{job_id}` | Path `job_id` | Job dict + `project` | `app.js` |
| `POST /api/v1/jobs/{job_id}/cancel` | Path `job_id` | Cancelled job dict | `app.js` |

### 21.3 Intake Routes (18 — all `/api/v1/intake/*`, rate-limited 180 req/60s)
| Route | Params / Body | Backend | Frontend Consumer |
|---|---|---|---|
| `POST /upload/begin` | `{project_name, max_files, max_bytes}` | `UploadManager.begin()` | `app.js` |
| `POST /upload/batch` | Multipart (`<=6000` parts, `<=210 MiB`) | `parse_multipart_form_data` + `add_batch()` | `app.js` |
| `POST /upload/finish` | `{upload_id, project_name?}` | `UploadManager.finalize()` + `IndexJobManager` | `app.js` |
| `POST /upload/cancel` | `{upload_id}` | `UploadManager.cancel()` | **Orphaned (no frontend caller)** |
| `POST /upload/zip` | Multipart ZIP (`<=210 MiB` request, `<=500 MiB` extracted) | `extract_zip_safely()` + `IndexJobManager` | `app.js` |
| `POST /local/pick` | — | `pick_local_folder()` (`tkinter` subprocess) | `app.js` |
| `POST /local/scan` | `{path}` | `scan_local_path()` | `app.js` |
| `POST /local/open` | `{path, confirmed?, name?}` | `scan_local_path()` (`409` if >50k files/>1GB & unconfirmed) + job | `app.js` |
| `GET /github/status` | Session header/cookie | `{signed_in, user_login, offline, oauth_configured}` | `app.js` |
| `GET /github/oauth/start` *(online only)* | `?include_private=0\|1` | `302` to GitHub authorize with `OAuthStateStore` | `app.js` (`window.location`) |
| `GET /github/oauth/callback` *(online only)* | `?code, state, error` | `exchange_oauth_code()` + `Set-Cookie` + `302 /app` | GitHub redirect |
| `POST /github/token` *(online only)* | `{token}` | `verify_token()` + `GitHubTokenStore` + `Set-Cookie` | `app.js` |
| `DELETE /github/token` & `POST /github/signout` | Session header/cookie | Clears `GitHubTokenStore` + cookie | `app.js` uses `POST /signout`; `DELETE /token` **Redundant** |
| `GET /github/repos` *(online only)* | `?q, visibility, page, per_page` | `GitHubClient.list_user_repos()` | `app.js` |
| `POST /github/inspect` *(online only)* | `{url}` | `parse_github_url` + `inspect_repo_refs` | `app.js` |
| `POST /github/tree` *(online only)* | `{owner, repo, ref}` | `preview_tree` (max 1500 entries) | **Orphaned** (was `#btn-gh-preview-tree`, removed from HTML) |
| `POST /github/import` *(online only)* | `{url, ref?, subpath?, use_system_credentials?}` | `GitHubClient.import_repository` + job | `app.js` |

### 21.4 Workspace, Q&A, Search, Cards, Wiki, Docs, Learn & Models (59 routes incl. 9 legacy/redundant aliases)
- **Ask & History:** `POST /projects/{id}/ask`, `POST /api/v1/ask` *(redundant)*, `GET /projects/{id}/examples`, `GET /projects/{id}/history`, `POST /api/v1/history/toggle`, `POST /projects/{id}/history/toggle` *(redundant)*.
- **Core Exploration (+ legacy `/api/{stats,tree,search,bundle,card,neighbourhood,source}` aliases):**
  - `GET /projects/{id}/stats`, `GET /projects/{id}/tree`, `GET /projects/{id}/card`, `GET /projects/{id}/neighbourhood`, `GET /projects/{id}/source` (all used).
  - `GET /projects/{id}/search` & `GET /projects/{id}/bundle` (**Frontend-orphaned**; superseded by `POST /search/hybrid`).
- **Hybrid Search & Chats:** `POST /projects/{id}/search/hybrid`, `POST /projects/{id}/retrieval/evaluate`, `GET|POST /projects/{id}/chats`, `GET|DELETE /projects/{id}/chats/{chat_id}`.
- **Wiki & Docs Studio:** `GET /projects/{id}/wiki/{tree,page,download}` (`format=json` uncalled by UI), `POST /projects/{id}/wiki`, `POST /projects/{id}/docs/generate`.
- **Learn, Impact & Diff (`22` routes):** `GET /learn/{overview,lines,function,class,file,module,architecture,diagram,findings,quiz,interview,design,glossary,progress/export,artifacts}`, `POST /learn/{findings/{fp}/status,quiz/answer,explain-back,progress/import,progress/reset}`, `GET /projects/{id}/{impact,diff,staleness}`. *(Note: `GET /learn/glossary` ignores `{project_id}`.)*
- **Ollama & Model Workbench (`5` routes):** `GET /api/v1/models/status`, `POST /api/v1/models/{probe,config,test}`, `POST /api/v1/projects/{id}/ask/synthesize` (all blocked `403` when `--offline`, except `/models/status` which skips probing).

---

## 22. Feature Dependency Matrix

Legend: **D** = Directly integrated | **I** = Indirectly integrated | **SD** = Shares data (`repolens.db` / `learn.db` / `RetrievalIndex`) | **SI** = Shares infrastructure (`_ServerState` / `ui/` / `ts_utils`) | **PC** = Partially connected | **ID** = Independent by design | **UD** = Unnecessarily disconnected | **DUP** = Duplicated.

| Feature A \ Feature B | F-01 Core Indexer | F-07 Ask Q&A | F-09 Hybrid Search | F-12 Evidence | F-13 Cards | F-14 Graph View | F-15 Source Inspector | F-16/17 Wiki & Docs | F-18 Architecture | F-19 Impact & Diff | F-20 Improve Rules | F-21/22/23/24 Learn | F-25 Ollama AI | F-27 Research Suite |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **F-01 Core Indexer** | — | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | D/SD | I | D/SD |
| **F-07 Ask Q&A** | D/SD | — | **UD/DUP** | **D** | **D/DUP** | **UD** | **D** (off-screen bug) | **UD** | **UD** | **UD** | **UD** | **DUP** | **D** | ID |
| **F-09 Hybrid Search** | D/SD | **UD/DUP** | — | **UD** | SD | **UD** | **D** | ID | ID | ID | ID | ID | **UD** | SD |
| **F-12 Evidence** | D/SD | **D** | **UD** | — | SD | SD | **D** | ID | ID | ID | ID | ID | PC | D |
| **F-13 Cards** | D/SD | **D/DUP** | SD | SD | — | SD | **D** | **D** | **D** | SD | SD | **D/DUP** | ID | ID |
| **F-14 Graph View** | D/SD | **UD** | **UD** | SD | SD | — | **D** | ID | **UD** | **UD** | ID | ID | ID | ID |
| **F-15 Source Inspector** | D/SD | **D** | **D** | **D** | **D** | **D** | — | **D** | SD | **D** | SD | **D** | ID | ID |
| **F-16/17 Wiki & Docs** | D/SD | **UD** | ID | ID | **D** | ID | **D** | — | **D** | **D** | **UD** | **D** | **D** (polish) | ID |
| **F-18 Architecture** | D/SD | **UD** | ID | ID | **D** | **UD** | SD | **D** | — | **UD** | **D** (DEP-002 broken) | **D** | ID | ID |
| **F-19 Impact & Diff** | D/SD | **UD** | ID | ID | SD | **UD** | **D** | **D** | **UD** | — | **UD** | SD | ID | ID |
| **F-20 Improve Rules** | D/SD | **UD** | ID | ID | SD | ID | SD | **UD** | **D** (broken) | **UD** | — | **PC/UD** | ID | ID |
| **F-21..24 Learn** | D/SD | **DUP** | ID | ID | **D/DUP** | ID | **D** | **D** | **D** | SD | **PC/UD** | — | ID | ID |
| **F-25 Ollama AI** | I | **D** | **UD** | PC | ID | ID | ID | **D** | ID | ID | ID | ID | — | ID |
| **F-27 Research Suite** | D/SD | ID | SD | D | ID | ID | ID | ID | ID | ID | ID | ID | ID | — |

---

## 23. Integration Gap Matrix

| Feature A | Feature B | Current Relationship | Potential Missing Connection | Source Evidence | User Impact | Technical Impact | Confidence | Verdict |
|---|---|---|---|---|---|---|---|---|
| **F-07 Ask Q&A** | **F-09 Hybrid Search** | Unnecessarily disconnected / Duplicated | Ask `CONCEPT` uses `B3`/`B7` + `_rerank_concept_hits`; `/search/hybrid` uses RRF (`B0+B2+B3+B5`) and isn't callable by Ask or Ollama | `ask/answer.py:1693`, `ask/hybrid_rag.py:110`, `ui/server.py:2417` | Inconsistent search rankings between `Ask` and `Intelligent Code Search`; `hybrid` ignores `_rerank_concept_hits` | Duplicate retrieval logic & formatting (`renderResultCard` vs `runHybridRagSearch`) | **High** | **Genuine Problem** |
| **F-07 Ask Q&A** | **F-21 Learn / F-13 Cards** | Duplicated / Disconnected | 3 separate function/line explainers (`cards.py`, `learn/explain_*`, `ask/explainer.py`) + duplicated `build_project_card` PageRank | `ask/explainer.py`, `learn/explain_function.py`, `learn/explain_line.py`, `comprehend/cards.py` | Different explanations for the same symbol across `Read`, `Cards`, and `Ask` | High maintenance cost & triple Tree-sitter/disk reads | **High** | **Genuine Problem** |
| **F-07 Ask Q&A** | **F-18 Arch / F-19 Impact / F-20 Rules** | Unnecessarily disconnected | Ask `OVERVIEW` / `HOTSPOTS` ignore `infer_layers`, `trace_request_flows`, `compute_fragile_files`, and `analyze_findings` | `ask/answer.py:725-1100`, `learn/architecture.py`, `learn/impact.py` | Asking "what are the layers/risky files/security issues?" misses dedicated analyzers | Re-implements partial hub/hotspot logic in `answer.py` | **High** | **Genuine Problem** |
| **F-20 Improve Rules** | **F-18 Architecture** | Broken integration (`DEP-002`) | `rules/engine.py:441` reads `from_file`/`to_file`/`text`, while `architecture.py:232` emits `src_file`/`dst_file`/`observation` | `learn/rules/engine.py:441`, `learn/architecture.py:232-241` | Architectural layering violations silently report `0` findings | Dead rule logic (`DEP-002`) | **High** | **Genuine Bug** |
| **F-22 Quiz** | **LearnStore (`learn.db`)** | Broken integration (Leitner) | `quiz/engine.py:428-432` looks up `quiz_items`/`question_id`/`leitner_box`, while `LearnStore.get_progress_summary()` returns `quiz_progress`/`question_key`/`box` | `learn/quiz/engine.py:428-432`, `learn/store.py` | Adaptive spaced repetition never advances; every session treats items as Box 1 | Dead adaptive algorithm | **High** | **Genuine Bug** |
| **F-23/24 Interview & Design** | **Frontend (`learn.js`)** | Broken / Partial schema mismatch | `glossary` dict vs array `.slice`; `talking_points` vs `good_answer_points`; `description`/`body` vs `summary`/`body_markdown`; `git_impact.impacted_files` vs `affected_dependent_files` | `learn.js:811,959,989,1044,1057`, `glossary.yaml`, `design/engine.py:30`, `impact.py` | Glossary crashes; System Design cards expand empty; Git impact counts misread | Frontend & backend drifted out of sync | **High** | **Genuine Bug** |
| **F-19 Diff & Stale** | **Staleness Detector** | Broken (`added_files`) + Race | `diff_stale.py:178` reads `staleness.get("added_files")` (never returned); `learn.js:875-876` triggers concurrent `loadWikiCatalog` + `openWikiPage` | `learn/diff_stale.py:178`, `learn/impact.py`, `learn.js:875-876` | Newly added workspace files missed in stale-doc diff; clicking stale page can race back to old page | Unhandled edge case & frontend race | **High** | **Genuine Bug** |
| **F-25 Ollama AI** | **F-12 Evidence / GraphIR** | Partially connected | Ollama prompts warn against hallucination, but generated draft text is never verified against `GraphIR` symbols or `FileRecord` line ranges | `ask/ollama_client.py:227-331` | LLM drafts (`LOCAL_LLM_DRAFT`) can invent file paths or symbol names without warning | Missing post-generation citation check | **High** | **Genuine Problem** |
| **F-15 Source Inspector** | **F-07 Ask / F-14 Graph** | Partially connected (UX) | Switching tabs hides `#pane-right` / `#pane-left`; clicking Ask citations fetches `/source` and updates URL without auto-opening `#pane-right` | `app.js` + live browser observation (`step_18_shot_1.png`) | Users click a citation and see nothing appear unless they manually re-open Source Inspector | Hidden side-panel state vs active file navigation | **High** | **Genuine Problem** |
| **F-21 Concept Notes** | **F-20 Improve Rules** | Disconnected metadata | `ConceptNote.detectors` in 70 `.md` files lists rule IDs, but `rules/engine.py` & `design/engine.py` never cross-link findings ↔ concept notes | `learn/content.py`, `learn/design/engine.py`, `learn/rules/engine.py` | Missed educational loop ("Why this finding matters" → Concept Note) | Unused parsed frontmatter field (`detectors`) | **Medium** | **Opportunity / Incomplete** |
| **F-01 Metrics** | **F-06/13 UI Backend** | Unused package import | `repolens.metrics` (`RunReport` timings/peak RSS/coverage) is not exposed in `/stats` or Overview UI; `startup_project` hardcodes `resolved_calls_pct=0.0` | `ui/server.py`, `metrics/report.py` | Indexing speed/memory/resolution coverage diagnostics hidden from UI users | `run_report.json` written to disk but ignored by Studio | **Medium** | **Opportunity** |
| **F-11 Ranker (`--model`)** | **F-09 Hybrid / Search API** | Disconnected | `TrainedRanker` (`B7`) works in `/ask` (`CONCEPT`) only; `/search` (`B0..B5`) and `/search/hybrid` ignore `state.ranker_model` | `ui/server.py:_search_payload`, `ask/answer.py:1693` | Enabling `--model` improves Ask `CONCEPT` but not the dedicated Search tab | Inconsistent ranking capability across tabs | **Medium** | **Opportunity** |

---

## 24. Hidden and Underutilized Capabilities

1. **AST Algorithmic Pattern & 4-Hop Flow Engine (`src/repolens/ask/explainer.py`, untracked, 931 lines):** Detects iterative worklists, byte-decoding/safe-parse pipelines, filtered collection loops, categorized call groups (project/ambiguous/external/builtin/unresolved), and 4-hop upstream / 2-hop downstream flows—**used only by `ask/answer.py`**, completely untapped by `comprehend/cards.py`, `comprehend/wiki.py`, `docs_studio.py`, and `learn/explain_function.py`.
2. **Pre-Built CLI Tools Missing from Web UI (`cli.py`, `comprehend/`, `learn/`):**
   - `repolens learn audit {sample,pack,score}` & `repolens learn report` + `measure_template_coverage()`: full explanation/finding/quiz audit and 7-language AST template coverage analytics, unreachable in UI.
   - `repolens graph degrade` & `repolens graph shuffle`: deterministic graph-robustness view generators in `repolens.db` Schema v3 (`edge_views`), CLI-only.
   - `repolens resolve --providers pycg`: optional `PyCGProvider` Python call-graph enrichment, never selectable in UI intake/settings (hardcoded to `("native", "naive_name")`).
   - `Backstage TechDocs` (`mkdocs.yml` + `docs/`): `POST /api/v1/projects/{id}/wiki` generates `techdocs/` on disk (`techdocs_available: true`), yet the UI exposes no TechDocs download/export button (nor `format=json` wiki export).
3. **Orphaned Backend Endpoints & Dormant `LearnStore` Tables:**
   - `GET /api/v1/projects/{id}/search`, `GET /api/v1/projects/{id}/bundle`, `POST /api/v1/intake/upload/cancel`, `GET /api/v1/intake/github/tree` (`POST /tree`), `POST /api/v1/projects/{id}/wiki/download?format=json` have **no frontend triggers**.
   - `LearnStore` tables `studied_items` (`mark_studied`), `user_notes` (`save_note`, `list_notes`), `quiz_sessions`, and `meta_state` are built in `learn.db` Schema v2 with zero API/UI consumers (`studied_items` always displays `0`).
4. **Collected Analysis Data Never Displayed:**
   - `run_report.json` & `run_reports` SQLite table (stage timings, peak RSS, files/sec, kloc/sec, coverage ratio) are persisted on every index run but never surfaced in the Studio UI.
   - `ConceptNote.detectors` (linking 70 concept notes to 69 rule IDs) is parsed and validated by `content.py` but never cross-referenced in `Improve` or `System Design`.
   - `resolve/bindings.py` parses C++ `using_namespaces` and `ProjectConfigs` parses `compile_commands.json` / `package.json` workspaces, while `ui/intake.py` provides no UI field to pass `--compile-commands` or `--macro-ignore`.
5. **High-Value Retrieval & Ranking Infrastructure (`retrieve/`, `features/`, `rank/`):** 41-feature extractor, `TrainedRanker` (`B6`/`B7`/`B8`), and `O17` evidence bundles exist as production-grade modules, yet `B7` requires a hidden CLI flag (`--model`) + uninstalled `[rank]` packages, and `B5` dense vectors require uninstalled `[dense]` packages.

---

## 25. Verified versus Unverified Functionality

| Category | Verified in Runtime / Passing Tests | Inferred from Code / Blocked / Unverified |
|---|---|---|
| **Core Indexer & CLI** | `doctor`, `version`, `eval guard`, `qa verify-splits`, `content verify`; 204 unit/integration tests pass (determinism, 7-lang golden adapters, resolver invariants, parallel/incremental `ParseCache`, SQLite v1→v3 migrations, robustness). | Live `PyCG` / `ctags` / `rg` / `lizard` / `radon` subprocess execution (`test_eval_tools.py` uses canned stdout); `scip_wrapper` (probe-only); `exp/closeout.py`. |
| **Web Pages & Navigation** | `/`, `/docs`, `/app?view=intake`, `/app?demo=1` verified live in browser (`200 OK`, zero console errors). | Mobile drawer (`<=900px`), Quick Open (`Ctrl+K`), SVG lightbox pan/zoom, Help modal, `/` interactive Showcase/Convergence JS clicks. |
| **Repository Intake** | `demo_repo` & 733-file local `Repolens` project active & browsable; unit tests pass for hostile-zip/traversal/CSRF/rate-limit/OAuth/PAT stubs. | Live browser folder/ZIP upload, live `tkinter` picker, live `github.com` OAuth & real repo clone (`test_ui_browser_e2e.py` skipped + stale selectors). |
| **Q&A, Search & AI** | `POST /ask` (`"How does auth work?"`, `32.16 ms`) verified live + `test_ask_router.py` + `test_ask_explainer.py`; `hybrid_rag` unit-tested. | Live `tab=search-rag` search & `evaluate` clicks; live Ollama server (`/models/*`, `/ask/synthesize`, `/docs/generate` polish); `[dense]` `B5`; `[rank]` `B6`/`B7` (`numpy`/`sklearn`/`lightgbm` missing). |
| **Explore, Docs, Impact, Learn** | `overview`, `arch`, `graph`, `cards`, `wiki`, `impact`, `improve`, `read`, `practice`, `interview`, `design`, `settings` visited live (`200 OK`); **Glossary crash confirmed live**. | `tab=docs` generator & `file_block`/`diff_commit`; `POST /wiki` HTML download; `POST /findings/{fp}/status` & SARIF/MD export; `tab=learn` progress import/reset; `explain-back` submission; `function`/`class`/`file` lesson buttons in `tab=read`. |
| **Paper, Release & Deployment** | `repolens release build --draft` (`test_release.py` passes). | `test_paper.py` **fails** (`matplotlib` missing); `exp final-test` **gated**; `Dockerfile` **untested**. |

---

## 26. Technical Debt Inventory

| ID | Description & Supporting Evidence | Severity | Affected Features | Relevant Files / Functions | Confidence | Phase-2 Check Needed? |
|---|---|---|---|---|---|---|
| **TD-01** | **Glossary JS Runtime Crash:** `glossary.yaml` stores `terms` as a `{slug: {term, meaning}}` dict, but `learn.js:989` runs `(data.terms \|\| []).slice(0, 40)` and reads `item.definition` -> `TypeError` verified live. | **High** | F-23 (Glossary) | `src/repolens/ui/static/learn.js:989-991`, `src/repolens/learn/data/glossary.yaml` | **High** | Re-test after fix |
| **TD-02** | **System Design & Interview/Impact Frontend Schema Mismatches:** `learn.js` reads `pr.description` (YAML: `summary`/`tradeoffs`), `cn.slug`/`summary`/`category`/`body` (API: `id`/`title`/`tags`/`body_markdown`), `q.talking_points` (YAML: `good_answer_points`), `gi.impacted_files`/`risk_score` (API: `affected_dependent_files`). | **High** | F-23, F-24, F-19 | `src/repolens/ui/static/learn.js:811,959,1044,1051-1062`, `design/engine.py:30-42`, `impact.py` | **High** | Yes (inspect `tab=design` expanded `<details>` & git impact) |
| **TD-03** | **Triple Duplication of Code-Explanation & PageRank Logic:** `comprehend/cards.py`, `learn/explain_{line,function}.py`, and `ask/explainer.py` duplicate AST parsing, source reading, symbol matching, and `_run_power_ppr`. | **High** | F-07, F-13, F-21 | `comprehend/cards.py`, `learn/explain_{line,function}.py`, `ask/explainer.py`, `ask/answer.py` | **High** | Audit output parity across tabs |
| **TD-04** | **Silent Rule `DEP-002` Failure + `DUP-002` Window Mismatch:** `rules/engine.py:441` reads wrong keys (`from_file`/`to_file`/`text` vs `src_file`/`dst_file`/`observation`) so `DEP-002` never emits; `DUP-002` YAML says `window: 6` but `engine.py:280` hardcodes `8`; `DEP-005` `unused_import` is Python-only despite listing JS/TS/Java/Go. | **High** | F-20 (Improve Rules) | `src/repolens/learn/rules/engine.py:280,441`, `learn/architecture.py:232` | **High** | Yes (test on repo with layer violations) |
| **TD-05** | **Broken Adaptive Leitner Quiz Scheduling & Distractor Mismatches:** `quiz/engine.py:428-432` reads `quiz_items`/`question_id`/`leitner_box` vs `LearnStore` returning `quiz_progress`/`question_key`/`box`; `predict_file_layer` & `predict_file_role` use human strings (`presentation`, `entry point`) vs snake_case (`presentation_api`, `entry_point`). | **Medium-High** | F-22 (Practice Quiz) | `src/repolens/learn/quiz/engine.py:187,202-214,428-432`, `learn/store.py` | **High** | Yes (answer quiz repeatedly & check box progression) |
| **TD-06** | **Settings Pills Hidden by Topbar CSS & Left Rail Clipping:** `style.css:2028,2051,2069` hides `#top-proj-source` & `#top-proj-langs` below `1480px`/`1360px` (leaving `Source:` & `Languages:` blank in Settings); `1280x800` clips `UNDERSTAND` -> `UNDERSTAN` and bottom `Settings` button, and wraps `<select>` onto 3 lines. | **Medium-High** | F-06, Studio Shell | `src/repolens/ui/static/index.html:996-999`, `style.css:2028-2075` | **High** | Yes (test 1280x800, 1440px, 1024px) |
| **TD-07** | **Post-Load Tab Jump & Hidden Sidebars on `/app?demo=1`:** Demo load renders `tab=ask` then jumps to `tab=overview`; switching tabs leaves Explorer/Source Inspector hidden while `/source` fetches happen silently off-screen. | **Medium-High** | F-07, F-15, Studio UX | `src/repolens/ui/static/app.js:1230-1235,3140-3144` | **High** | Yes (trace `openProject` + `enterWorkspace` timing) |
| **TD-08** | **Ollama SSRF URL Validation & Unverified Citations:** `validate_ollama_url()` allows arbitrary non-loopback HTTP(S) hosts; Ollama answers have no post-generation `GraphIR`/line verification. | **Medium-High** | F-25 (Local LLM) | `src/repolens/ask/ollama_client.py:52-60,227-331`, `ui/server.py` | **High** | Yes (probe/config edge cases) |
| **TD-09** | **Dead Frontend Controls, Unused Constants & Listener Leak:** `#models-modal` / `#btn-models-modal` / `#btn-gh-inspect` / `#btn-gh-preview-tree` / `#gh-tree-preview` / `#btn-recent-top` / `SHOW_AI_CONFIG_UI`; `#upload-dropzone` missing `click`/`keydown`; `graph.js:291` leaks `window` listeners on re-render; `#edge-view-select`, `#system-select`, `#arch-diagram-kind` missing `change` listeners. | **Medium** | Studio Frontend | `index.html`, `app.js`, `studio.js`, `graph.js` | **High** | Yes (full button/DOM audit) |
| **TD-10** | **Cross-File JS DOM Coupling, Duplicate Helpers & Tab Race:** `app.js` / `learn.js` / `studio.js` mutate each other's inputs and call `.click()`; `learn.js` duplicates `/tree` fetch (stale on reindex); `learn.js:875-876` races `loadWikiCatalog` vs `openWikiPage`; missing `.catch()` on several handlers. | **Medium** | Studio Frontend | `app.js`, `learn.js`, `studio.js` | **High** | Yes |
| **TD-11** | **Unaligned `diff_stale` & OAuth Error Placement:** `diff_stale.py:178` reads nonexistent `added_files`; GitHub OAuth unconfigured error renders *below* PAT box while telling user to look *"below"*; `Findings` cache disabled when `exclude_noise=True` (`server.py:2100`); `learn/{class,file,module}` uncached. | **Medium** | F-05, F-19, F-20, F-21 | `learn/diff_stale.py:178`, `index.html:193-215`, `ui/server.py:2100` | **High** | Yes |
| **TD-12** | **Resolver Incomplete Edges & Unexposed Flags:** `native_provider._follow_reexport` is stub `[]`; `fallback_name_match="all"` unimplemented; `bindings.py` double-parses Python AST & defines dead `_scope_for_ast`/`_match_qname_by_line`; `using_namespaces` unused; `ParseCache` omits `macro_ignore`; `background_index` param ignored in `create_ui_app`. | **Medium** | F-01 Core Indexer | `resolve/native_provider.py:1713`, `resolve/bindings.py:203,336`, `ui/server.py:495` | **High** | No (code verified) |
| **TD-13** | **Remote Token Enforcement Asymmetry & Multipart Parser Edge Case:** `/static/*`, `/studio`, `/github` skip `--allow-remote` token; HTML routes use `!=` instead of `compare_digest`; `parse_multipart_form_data` buffers full body & misses `filename*=`. | **Medium** | Web Security | `ui/server.py`, `ui/security.py:415-427` | **High** | Yes (`--allow-remote` test) |
| **TD-14** | **Stale Docs, Failing `mypy`/`ruff` & Stale Playwright E2E Test:** `test_ui_browser_e2e.py` selectors outdated; `SECURITY.md`/`UI_GUIDE.md`/`UI_API.md`/`LEARN_ARCHITECTURE.md` contradict code; `mypy src` has 172 errors; `ruff` has 2 errors; `test_paper.py` & 3 `numpy` test files fail/error without optional extras. | **Medium** | Tests, Docs & CI | `tests/integration/test_ui_browser_e2e.py`, `docs/*.md`, `learn/`, `ask/` | **High** | Yes |

---

## 27. Preliminary Product Assessment

- **What RepoLens Does Best & Differentiators:**
  1. **Genuine Offline Determinism + Provenance:** Content-addressed `GraphIR` + `graph_hash`, `SourceReader` SHA-256 verification before quoting source lines, `EXTRACTED_FACT` vs `STATIC_INFERENCE` labeling, and zero execution of analyzed code differentiate RepoLens sharply from LLM-only wrappers.
  2. **AST-Grounded Q&A Without Mandatory AI:** The new `ask/explainer.py` + `answer.py` pipeline produces remarkably structured explanations (algorithmic patterns, categorized call lists, 4-hop execution flows, disambiguation chips) in ~32 ms with zero LLM calls.
  3. **Breadth of Developer & Learning Workflows:** Few local tools unify call graphs, PageRank hubs, k-hop `git diff` blast radius, SARIF linting, TechDocs Wiki, and spaced-repetition codebase quizzes on a single SQLite graph.

- **Weakest Areas & Structural Product Problems:**
  1. **Feature Fragmentation & Discoverability:** 18 tab panels across 6 rail groups (`Explore`, `Understand`, `Analyze`, `Learn`, `Settings` + sub-hubs + `<details>` AI settings) expose overlapping views (`Cards` vs `Read` vs `Ask` vs `Overview`; `Ask` vs `Hybrid Search`; `Wiki` vs `Docs Generator` vs `Wiki Modal`) without explaining when to use which.
  2. **Visible Unfinished Integration Seams:** Broken Glossary (`TypeError`), blank System Design accordions, hidden Settings pills, post-load tab jump on `/app?demo=1`, `Total: 3info: 3` badge concatenation, `"1 files"` grammar, and dead `#models-modal`/`#btn-recent-top` hurt immediate credibility.
  3. **Disconnected Value Narrative:** Landing page (`/`) claims `"no AI required"`, `SECURITY.md` claims `"zero LLM"`, while `Settings` hides an entire Ollama workbench and `Ask` offers `Synthesize (LLM)`—the product has not yet cleanly reconciled its deterministic-first core with its opt-in local AI features.

- **Can Users Complete End-to-End Tasks Today?**
  - **Yes** for indexing local/demo repos, exploring Overview/Architecture/Graph/Cards/Wiki, asking structural Q&A, running Improve findings, and taking a Quiz.
  - **Degraded/Blocked** for Glossary, System Design deep-reading, inspecting source citations while navigating tabs with collapsed sidebars, and GitHub OAuth out-of-the-box without env configuration.

---

## 28. Targeted Handoff for the Second Investigation

The Phase-2 browser, UX, and restructuring investigation should **not** repeat codebase mapping. Instead, execute these targeted runtime verifications and product audits:

1. **Exhaustive Browser Verification Matrix (Desktop `1440x900`, `1280x800`, Tablet `1024x768`, Mobile `390x844`):**
   - **`/` (`website.html`):** Exercise all 7 `#hero-system-svg` nodes, 4 `.problem-item` triggers, 3 `.pillar-tab` + sub-controls, 6 `<details>` FAQs, `#site-theme-btn` light/dark contrast, and `#mobile-menu-toggle` drawer.
   - **`/app?view=intake`:** Test folder drag/drop & `Choose folder` (`#upload-preview-box`), `.zip` upload end-to-end (`#view-progress` 400ms polling + Cancel), `Local` `Pre-scan` + large-repo `409` confirmation flow, Rename/Delete project cards, and GitHub PAT sign-in/repo-filter/branch-select/import (with `--offline` vs online).
   - **All 18 Studio Tabs (using a non-trivial polyglot repo, e.g., the indexed `Repolens` 733-file project, not just 5-file `demo_repo`):**
     - `tab-ask`: Multi-turn follow-up (`"its caller"`), `Search instead`, disambiguation chip click, `Save chat` / reload / delete, `Export MD` / `Export JSON`, `Show Evidences`, `Save session quick chips`, and `Synthesize (LLM)` (if Ollama available locally, or inspect graceful `502`/disabled UX).
     - `tab-search-rag`: Run `hybrid`, `B3`, `B4`, `B2`, `B0` with language/prefix/kind/`Prod only`/`Exclude noise` filters + `Compare Modes` (`/retrieval/evaluate`).
     - `tab-wiki` & `tab-docs`: Toggle Dependency vs Structure ordering, download Offline HTML, generate all 5 `docs_studio` templates (`readme`, `overview`, `module`, `file_block`, `diff_commit`), verify `#btn-src-doc` and `#btn-wiki-modal` flows.
     - `tab-impact` & `tab-improve`: Click `Trace`, `Code Change Impact`, `Staged Diff`, `Documentation Change Tracking`, mutate finding statuses (`reviewed`/`fixed`/`ignored`), export SARIF/MD.
     - `tab-learn`, `tab-read`, `tab-practice`, `tab-interview`, `tab-design`: Test `predict-first`, `File lesson`, `Function lesson`, `Class lesson`, `p`/`e` shortcuts, quiz completion + Leitner state, `Explain it back`, `Mock interview`, and reproduce Glossary crash + System Design blank `<details>`.
     - `tab-graph` & `tab-arch`: Test `#svg-lightbox` zoom/pan/Esc, `g.arch-cluster` drilldown, all 5 diagram kinds (`layers`, `flow`, `classes`, `cycles`, `er`), and verify `window` listener accumulation and `#0b1220` graph background in **Light Theme**.
     - `tab-settings`: Expand `<details id="settings-advanced-ai">`, test `Mode` switches, `Detect Available Models`, `Re-index Repository`, and theme switch contrast across all panels.
2. **Specific Questions Phase 2 Should Answer:**
   - Why does `/app?demo=1` jump from `ask` to `overview` after load (`app.js:3140-3144` vs `openProject`/`switchWorkspaceTab` race), and what should the canonical landing tab be?
   - Should `#pane-right` (Source Inspector) auto-open whenever a user clicks any `file:line` citation in `Ask`, `Search`, `Improve`, `Impact`, or `Cards`?
   - How should `Ask` (`B3`/`B7`), `Hybrid Search` (RRF), and `Cards`/`Read`/`Ask Explainer` be unified in both UX and backend so users don't see three divergent answers for the same symbol?
   - Should `Settings` keep AI configuration buried in `<details>`, or expose Operating Mode (`Offline Deterministic` vs `Local Ollama`) cleanly without contradicting the landing page?
   - Which features from the 18 tabs should be consolidated, promoted, or moved to CLI-only before polishing?

---

## 29. Unanswered Questions

1. **Live Ollama Daemon Behaviour:** No Ollama server was probed or running during Phase 1; real latency, streaming chunk rendering in `#ask-ollama-box`, and `polish_with_llm=True` UX on `tab=docs` remain unverified at runtime.
2. **`[rank]` / `[dense]` / `[eval]` Runtime Behaviour in This Workspace:** Because `numpy`, `scikit-learn`, `lightgbm`, `torch`, `sentence-transformers`, and `matplotlib` are not installed in `.venv`, `B5` dense vectors, `B6`/`B7` ranker inference via `repolens ui --model`, `exp` runners, and `paper` figure generation could not be executed in the current environment.
3. **Large-Repo Studio Responsiveness:** `demo_repo` (5 files) was verified live in browser; `Repolens` (733 files / 1,440 functions) is already indexed in `ProjectStore` (`loc-7b9a924ead`) and ready for Phase-2 browser stress-testing across `tab=graph`, `tab=arch` (`cycles`/`classes`), `tab=improve`, and `tab=wiki`.
4. **GitHub OAuth Callback & Private Clone End-to-End:** Only verified via unit-test HTTP stubs (`test_ui_github.py`); real GitHub OAuth credentials were not configured.
5. **Phase 4 Final Evaluation (`TEST=8`):** Intentionally gated behind missing `bench/FROZEN.lock`, `bench/labels/final.jsonl`, and `ANALYSIS_PLAN.md` sign-off (`test_access.log` remains untouched at 0 bytes).

---

## 30. Investigation Coverage Summary

- **Git & Evolution Verified:** Confirmed `feat/repolens-transformation` (`4195dbc`) synchronized with `origin/feat/repolens-transformation`, diffed against `main` (`116d92b`), and inspected all 23 modified tracked files and 13 untracked local additions.
- **Source Code Inspected:** All 19 packages under `src/repolens/` (`config`, `pipeline`, `cli`, `ingest`, `adapters`, `graph`, `resolve`, `metrics`, `store`, `retrieve`, `features`, `rank`, `evidence`, `ask`, `comprehend`, `learn`, `ui`, `qa`, `audit`, `exp`, `eval`, `paper`, `release`), all 12 frontend static files (`ui/static/*`), `pyproject.toml`, `Makefile`, `Dockerfile`, `REPRODUCE.md`, `THIRD_PARTY.md`, `CHANGELOG.md`, and key `docs/` reports.
- **Excluded from Exhaustive Inspection (Out of Scope / Generated):** `.venv/`, `.eval_venvs/`, `__pycache__/`, `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `bench/dbs/*.emb.npy`, `corpus/`, `dist/`.
- **Runtime & Automated Checks Executed:** `repolens doctor`, `repolens version --verbose`, `repolens eval guard`, `repolens qa verify-splits`, `repolens content verify`, `repolens exp check-preconditions`, `pytest` (204 passed / 2 failed / 2 skipped + 3 collection-error files excluded), `ruff check`, `mypy src`, and live Chromium browser inspection across `/`, `/docs`, `/app?view=intake`, and `/app?demo=1` (13 screenshots captured).

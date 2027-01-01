# RepoLens Repository Audit, Reference Analysis, and Implementation Plan

> **Status:** Automatically validated and approved for immediate autonomous execution.  
> **Branch:** `feat/repolens-transformation` (preserving all prior uncommitted working-tree changes).  
> **Core Invariant:** RepoLens remains a deterministic, offline-first, zero-LLM-by-default polyglot static analysis, retrieval, evidence-backed comprehension, and learning platform.

---

## 1. Existing Project Assessment (`RepoLens`)

### 1.1 Architecture Overview
RepoLens is structured as a modular Python 3.11+ package (`src/repolens/`) with a Typer CLI (`cli.py`), FastAPI + pure-ASGI security-hardened web UI (`ui/`), and SQLite WAL persistence:

- **Ingest & Parsing (`ingest/`, `adapters/`)**: Gitignore-respecting sorted traversal (`discovery.py`), language detection (`language.py`), SHA-256 `SourceReader` (`source_reader.py`), and pure stateless `LanguageAdapter`s using pinned `tree-sitter` grammars for 7 Tier-1 languages (`python`, `javascript`, `typescript`, `java`, `go`, `c`, `cpp`) plus Tier-0 text discovery.
- **Graph IR & Resolution (`graph/`, `resolve/`, `store/`)**: Deterministic SHA-256 node/edge IDs (`ids.py`), canonical `graph_hash`, `NativeResolutionProvider` (`native_provider.py`) with C3 MRO/CHA, intra-file scope-aware bindings (`bindings.py`), project config loaders (`tsconfig.json`, `package.json`, `compile_commands.json`), Go structural `IMPLEMENTS`, `ParseCache` (`cache.db`), and immutable SQLite Schema v3 (`sqlite_store.py`, `views.py`).
- **Retrieval, Features, Ranking & Evidence (`retrieve/`, `features/`, `rank/`, `evidence/`)**: Code-aware tokenizer + Porter stemmer (`tokenizer.py`), `B0`–`B4a` BM25/BM25F/PPR (`bm25.py`, `systems.py`), optional offline `e5-small-v2` dense embeddings (`dense.py`), frozen 41-feature extractor (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`), deterministic LightGBM/LR rankers (`learners.py`), and JSON-Schema-validated O17 Evidence Bundles (`evidence/builder.py`).
- **Deterministic Q&A & Learning Workspace (`ask/`, `comprehend/`, `learn/`)**: Rule-based router (`ask/router.py`, `rules.yaml`), deterministic answer builder (`ask/answer.py`), 5-level comprehension cards (`comprehend/cards.py`), and Phase 7 Learning Engine (`learn.db`, line/function/class/file/module lessons, architecture layer/flow/SVG/Mermaid diagrams, 69-rule Improve engine with SARIF/MD/JSON, 12 Leitner quiz generators, 160 premise-checked interview questions, explain-back coverage, and system design drills).
- **Web UI (`ui/server.py`, `ui/intake.py`, `ui/jobs.py`, `ui/security.py`, `ui/static/`)**: Pure-ASGI security middleware (`Host`, `Origin`, `X-RepoLens-CSRF`, `default-src 'self'` CSP, zero external CDNs, zero `innerHTML`), 3 intake pipelines (Upload folder/zip, Local folder in-place, click-triggered GitHub public/private PAT import), background job polling, and 3-pane Workspace (`Files & Symbols | Center Tabs | Source Inspector`).

### 1.2 Audit Findings: Strengths, Bugs, & Opportunities

| Category | Findings |
|---|---|
| **Implemented Well (Preserve)** | Tier-1 AST + resolution pipeline; SQLite Schema v3 + `ParseCache` + `EdgeView`s; frozen 41-feature extractor & LightGBM ranker; O17 Evidence engine; security middleware, hostile-zip/path-traversal guards, secret redaction, RAM-only GitHub PAT store; deterministic `ask/` router; `learn/` backend engines. |
| **Bugs / Incomplete UI** | 1. **`Improve` tab missing from UI**: `test_ui_browser_e2e.py` expects `button.tab-btn[data-tab='improve']` and `#improve-checklist`, and `server.py` exposes `/learn/findings` + `/status`, yet `index.html` and `learn.js` have no Improve tab!<br>2. **Light-mode contrast bug (`style.css:670-788`)**: Phase 7 CSS hardcoded dark hex colors (`#161b22`, `#e6edf3`, `#0d1117`) on `.learn-card`, `.kv-val`, `#eb-text` outside `@media (prefers-color-scheme: dark)`, making `.kv-val` light-on-light in light mode and mixing dark cards into a light shell.<br>3. **`Cards` tab unreachable**: `#tab-cards` exists in `index.html` and `loadCardView()` in `app.js`, but there is no `Cards` button in `.tab-bar`.<br>4. **Dead Export button**: `btn-learn-export` in `index.html:364` has no event listener in `learn.js`, and no progress import UI exists. |
| **Backend Features Unexposed in UI** | `GET /learn/function`, `/learn/class`, `/learn/file`, `/learn/module`; `design.classic_prompts` and 70 `design.concepts` Markdown notes; `interview` `mock=true` & `level`; `GET /learn/glossary`; `architecture.layers.observations` (upward-layer dependency violations) & multiple `request_flows`; `B5` dense retrieval (`dense.py`) & ranker model status. |
| **UI/UX Gaps** | Single-shot Ask output (no Q&A conversation history/export); no user theme switcher (Light/Dark/System); static 2-ring SVG graph without kind filters or legend; no SVG/diagram pan+zoom lightbox; no copy-to-clipboard buttons; Source Inspector lacks quick actions ("Explain lines", "Function Lesson", "Blast Radius") and in-file search; no workspace staleness indicator. |
| **Functional Gaps vs Reference Repos** | No artifact-aware build/CI/container/manifest dependency analysis; no Fragile Files / Blast Radius or Git Diff Change Impact analysis; no self-contained multi-page Wiki / static HTML viewer / TechDocs export; no Mermaid label syntax sanitizer; no UI model/retrieval health & opt-in local Ollama synthesis. |

---

## 2. Exhaustive Audit of the Four Reference Repositories

### 2.1 Repository 1: `CodeWiki` (`https://github.com/FSoft-AI4Code/CodeWiki`)
- **License**: MIT License (`Copyright (c) 2025 FSoft-AI4Code`).
- **Architecture**: Python 3.12+ CLI + MCP Server + Backend Analyzer/Updater + Static HTML GitHub Pages Viewer + Backstage TechDocs Generator.
- **Key Features & Source Files Inspected**:
  1. **Artifact-Aware Graph Analysis** (`codewiki/src/be/dependency_analyzer/analyzers/artifact.py`): Classifies non-code repository files (`manifest`, `build`, `container`, `ci`, `packaging`, `test_infra`, `schema`, `config`, `script`, `prose`), extracts structured units (Makefile targets, `package.json` scripts, Dockerfile stages, CI jobs, `pyproject` scripts), and creates edges to referenced source paths/modules within bounded token/file budgets.
  2. **Component-Level Graph Diff & Blast-Radius Change Report** (`codewiki/src/be/updater/graph_diff.py`, `change_report.py`, `reference_index.py`): Diffs saved vs current code components (`added`, `deleted`, `interface`, `body`, `edge`, `renamed` via token-level `SequenceMatcher` similarity), traces `k`-hop reverse dependents (`Up`) and stale doc references (`RefCh`).
  3. **Hierarchical Module Clustering & Topological Leaf-First Ordering** (`codewiki/src/be/cluster_modules.py`, `module_scope.py`, `topo_sort.py`, `leaf_selection.py`): Directory-aware recursive splitting (`partition_leaf_nodes_by_structure`), small-module coalescing, Tarjan SCC cycle detection & DAG breaking, and leaf-first ordering.
  4. **Mermaid Syntax Guidance & Conservative Flowchart Label Quoting** (`codewiki/src/be/mermaid_support.py`): `quote_flowchart_labels()` token-walks flowchart lines and quotes node labels containing `()[]{}` so Mermaid diagrams render reliably.
  5. **Interactive Static HTML Documentation Viewer** (`codewiki/cli/html_generator.py`, `codewiki/templates/github_pages/viewer_template.html`): Persisted Light/Dark theme toggle before first paint, hierarchical collapsible sidebar with live filter + ancestor auto-expand, sticky right-hand "On this page" TOC with `IntersectionObserver` scroll-spy, Prev/Next sequential pager, code-block Copy buttons, and **full-screen Mermaid SVG pan/zoom/pinch Lightbox**.
  6. **Backstage TechDocs Exporter** (`codewiki/cli/techdocs_generator.py`): Generates safe `mkdocs.yml` + `docs/` tree (`index.md` from `overview.md`, front matter, provenance banners, component-to-source links, marker-file overwrite guard `.codewiki-techdocs`).
  7. **External Symbol Tables** (`codewiki/src/be/dependency_analyzer/utils/external_symbols.py`): Language-level stdlib/builtin filtering (`C_EXTERNAL_SYMBOLS`, `CPP_EXTERNAL_SYMBOLS`, `JAVA_EXTERNAL_SYMBOLS`, etc.). *(RepoLens already has a richer `resolve/stdlib_data.py`.)*
  8. **MCP Server (`codewiki/mcp/server.py`) & Multi-Provider LLM Agents**: Exposes analysis tools via stdio MCP and orchestrates LLM doc-writing agents.
- **Limitations**: Core documentation writing requires LLM API keys or IDE agents; `viewer_template.html` loads `marked`, `highlight.js`, and `mermaid` from external CDNs (incompatible with RepoLens's zero-CDN CSP `default-src 'self'`).

### 2.2 Repository 2: `local-ai-generate-docs` (`https://github.com/handleryouth/local-ai-generate-docs`)
- **License**: ISC License.
- **Architecture**: TypeScript / Node.js CLI using `@typescript-eslint/typescript-estree`, `tree-sitter`, `git diff`, and local `ollama` (`llama3`).
- **Key Features & Source Files Inspected**:
  1. **Direct Dependency & Fragile-File Detection** (`src/helper/analyse-codebase.ts`, `dependencies-analyzer.ts`, `analyse-dependencies.ts`): Builds import relationships across TS/TSX files and computes reverse dependants (`filesThatUseThisFile`) to identify **"most fragile files"** (highest dependant fan-in) whose modification carries maximum architectural blast radius.
  2. **Git Staged Diff Impact Analysis** (`src/helper/analyse-git-difference.ts`): Reads `git diff --cached` and changed file names, retrieves per-file dependency context, and generates structured change summaries/commit descriptions.
  3. **3-Part File Documentation & Onboarding README Generation** (`src/helper/analyse-tree.ts`, `generate-readme.ts`): Summarizes each file into `SUMMARY`, `LOGIC`, and `ARCHITECTURAL IMPACT` (imports + dependants), then synthesizes a repository `README.md` with **System Overview (Entry Points → Core Infrastructure)** and **Developer Guide (Most Fragile Files)**.
  4. **Inline Source Header Injection** (`src/helper/write-to-beginning-files.ts`, `analyse-code.ts`): Prepends doc blocks directly to source files.
- **Limitations**: Hardcoded paths in `analyse-tree.ts` and `index.ts`, TS/JS only, requires running local Ollama (`llama3`), mutates source files in-place (`analyse-code.ts`) and overwrites `README.md`.

### 2.3 Repository 3: `LocalRAG-Pro` (`https://github.com/ethicals7s/LocalRAG-Pro`)
- **License**: MIT License (`Copyright (c) 2025 ethicals7s`).
- **Architecture**: Tauri (Rust) + React + TypeScript + Tailwind CSS desktop app calling `ollama`, `pdftotext`, and a Node.js LanceDB/JSON vector helper.
- **Key Features & Source Files Inspected**:
  1. **Conversational Chat UI + Save/Export to Markdown & JSON** (`src/components/Chat.tsx`, `src-tauri/src/main.rs:287-322`): Clean multi-turn message thread with user/assistant bubbles, timestamps, Enter-to-send, and persistent save/export to formatted Markdown and JSON.
  2. **Drag-and-Drop Sidebar + Saved Sessions + Indexing Status** (`src/components/Sidebar.tsx`, `src/App.tsx`): Compact left sidebar with dropzone, active folder indicator, indexed badge, and saved chats section.
  3. **Workspace File Watcher** (`src-tauri/src/main.rs:166-187`): Uses `notify` to watch the indexed folder for create/modify/remove events and surface re-index notifications.
  4. **Local Embeddings + Hybrid/Fallback Storage**: Calls `ollama embed nomic-embed-text` + `ollama run llama3.2`, with `pdftotext` PDF extraction and LanceDB-to-JSON fallback.
- **Limitations**: Prototype quality (`lance_helper` directory referenced in Rust is missing from repo; spawns subprocesses per file; no chunking; no citations rendered in `Chat.tsx`; Gumroad license stub).

### 2.4 Repository 4: `LocalLLM` (`https://github.com/aswinfrancis91/LocalLLM`)
- **License**: MIT License (per `README.md`).
- **Architecture**: Minimal 3-file Python CLI (`config.py`, `setup.py`, `query.py`, `.env`) using `llama_index`, `chromadb`, `sentence-transformers/all-MiniLM-L6-v2`, and `Ollama(model="codellama:7b-instruct")`.
- **Key Features & Source Files Inspected**:
  1. **Environment-Driven Config** (`config.py`): Reads `SOURCE_PATH`, `PERSIST_DIR`, embedding model, and local Ollama model from `.env`.
  2. **Persistent Local Vector Index** (`setup.py`, `query.py`): Indexes polyglot files (`.cs`, `.json`, `.md`, `.ts`, `.css`, `.csproj`, `.sln`, `.yaml`) into ChromaDB with `all-MiniLM-L6-v2` and queries with `codellama:7b-instruct`.
- **Limitations**: Hardcoded sample query in `query.py`, no UI, no chunking/metadata filtering, no evaluation or citations, duplicates capabilities RepoLens already implements far better (`DenseIndex` with `e5-small-v2` + BM25F + PPR).

---

## 3. UI/UX Comparison & Redesign Plan

| Screen / Area | Current RepoLens Weakness | Best Reference Pattern | Redesign Decision |
|---|---|---|---|
| **Theme & Design System** | `style.css` mixes CSS variables with hardcoded dark Phase 7 colors, breaking light mode `.kv-val` contrast | **CodeWiki** (`viewer_template.html` pre-paint `[data-theme]` + clean tokens) | Unify all colors under semantic CSS variables (`--bg`, `--surface`, `--surface-elevated`, `--text`, `--accent`, etc.) supporting **Light, Dark, and System** themes with pre-paint persistence & top-bar toggle. |
| **Workspace Navigation & Tabs** | 9 tabs crammed horizontally; `Improve` missing; `Cards` hidden; no sub-groupings or URL/keyboard navigation | **CodeWiki** sidebar/TOC hierarchy + **LocalRAG-Pro** clean layout | Organize Workspace cleanly with all 10 functional tabs (`Ask`, `Learn`, `Read`, `Architecture`, `Improve`, `Practice`, `Interview`, `System Design`, `Overview`, `Graph`, `Cards` accessible seamlessly), horizontal scroll/pill wrapping, active badges (e.g. findings count), and **Model/Export/Theme** controls in top bar. |
| **Ask Workspace** | Single-answer box overwrites previous Q&A; no export; `B5` dense not selectable | **LocalRAG-Pro** (`Chat.tsx` thread + Save/Export MD/JSON) | Upgrade to **Multi-turn Q&A Thread** keeping deterministic evidence cards, disambiguation, and provenance per turn, plus **Export Session (MD / JSON)**, **Clear Thread**, **B5 Dense** option, and optional opt-in **Local Ollama Synthesis** button when enabled. |
| **Source Inspector (Right Pane)** | Plain line list; no copy button, no search-in-file, no jump to Explain/Lesson/Impact | **CodeWiki** (`.copy-btn` on code blocks) + RepoLens Learn API | Add **Copy snippet**, **Explain Lines**, **Function Lesson**, and **Blast Radius** action buttons right in Source Inspector header, plus clickable line numbers & symbol jump. |
| **Architecture & Diagrams** | Only renders `flows[0]`; hides `observations`; SVG diagrams lack zoom/pan lightbox; Mermaid lacks syntax quoting | **CodeWiki** (`.mermaid-lightbox` pan/zoom + `quote_flowchart_labels`) | Add **SVG Lightbox Pan/Zoom Modal** (`graph.js` + `learn.js`), **All Request Flows selector**, **Layer Violation Observations**, **Artifact & Build Graph panel**, **Copy Mermaid**, and deterministic **Mermaid label sanitizer**. |
| **Graph Tab (`graph.js`)** | Circular layout only; no edge-kind filter checkboxes; no Blast-Radius mode; no legend | RepoLens GraphIR + **local-ai-generate-docs** Fragile/Impact | Add **Edge-Kind filter chips** (`calls`, `imports`, `inherits`, `implements`, `tests`, `references`), **Color Legend**, **Blast-Radius Focus** toggle, and interactive click-to-recenter / open source. |
| **Learn, Improve, Interview, Design** | `Improve` missing; `btn-learn-export` unwired; `classic_prompts` & 70 `concepts` ignored; `mock` interview & `glossary` hidden | RepoLens `learn/` backend + **CodeWiki** filterable docs UI | Wire 100% of `learn/` backend endpoints cleanly into UI: full **Improve** tab (filters, status persistence, Vibe checklist, SARIF/MD export), **Progress Export & Import**, searchable **70 Concept Notes + Glossary**, **Mock Interview**, and **File/Function/Class/Module Deep Lessons**. |
| **Landing & Workspace Staleness** | No indication when local files changed on disk since indexing | **LocalRAG-Pro** (`spawn_folder_watcher`) | Add deterministic **Workspace Freshness / Git Diff check** on open & Overview/Impact views, surfacing an unobtrusive "Files modified since last index — Re-index" banner. |

---

## 4. Architecture & Integration Design

### 4.1 Architectural Principles
1. **Zero mutation to Phase 1–4 frozen contracts**: `repolens.db` Schema v3, `graph_hash`, `FEATURE_VERSION = 1.0.2` (`81860d5e8db45b9e`), and `bench/` split rules remain untouched.
2. **One canonical implementation per capability**: No duplicate vector DBs (keep `DenseIndex`), no duplicate AST parsers (keep `tree-sitter` adapters), no external JS CDNs (keep pure vanilla JS + CSS + SVG under strict CSP `default-src 'self'`).
3. **Zero external runtime dependencies added**: All new Python modules use stdlib (`urllib.request`, `subprocess`, `json`, `re`, `html`, `pathlib`, `difflib`) and existing RepoLens packages (`yaml`, `typer`, `fastapi`).
4. **Offline & Zero-LLM by default**: `GET /api/v1/health` continues returning `"llm": false` unless explicitly configured with `--ollama-model` / `--allow-ollama` (never in `--offline` mode, never blocking offline tests).

### 4.2 Planned New & Modified Modules

| Module | Role | Origin / Inspiration |
|---|---|---|
| `src/repolens/learn/mermaid.py` *(new)* | Mermaid flowchart label quoting (`quote_flowchart_labels`), sequence/class/ER ID sanitization, syntax check helper | **CodeWiki** (`mermaid_support.py`) |
| `src/repolens/learn/artifacts.py` *(new)* | Deterministic Artifact & Build-Config analyzer (`manifest`, `build`, `container`, `ci`, `packaging`, `test_infra`, `schema`, `config`), unit extractor (Makefile/package.json/Dockerfile/CI/pyproject), and artifact-to-code edge linker | **CodeWiki** (`artifact.py`) |
| `src/repolens/learn/impact.py` *(new)* | Deterministic Fragile-File / Blast-Radius scorer (`fan_in`, transitive reverse callers/importers, complexity, test coverage), Workspace staleness detector, and Git Diff Change Impact analyzer | **local-ai-generate-docs** (`analyse-dependencies.ts`, `analyse-git-difference.ts`), **CodeWiki** (`graph_diff.py`, `change_report.py`), **LocalRAG-Pro** (file watcher concept) |
| `src/repolens/comprehend/wiki.py` *(new)* | Hierarchical deterministic Wiki / Architecture Docs generator (`overview.md` + module pages + `module_tree.json`), offline zero-CDN HTML Wiki Viewer (`--html`), and Backstage TechDocs exporter (`--techdocs`) | **CodeWiki** (`html_generator.py`, `viewer_template.html`, `techdocs_generator.py`, `cluster_modules.py`), **local-ai-generate-docs** (`generate-readme.ts`) |
| `src/repolens/ask/ollama_client.py` *(new)* | Strictly opt-in localhost Ollama client (`urllib.request`, disabled by default & blocked in `--offline` mode) for narrative synthesis grounded strictly in O17 evidence bundles | **LocalLLM** (`config.py`, `query.py`), **LocalRAG-Pro** (`main.rs`), **local-ai-generate-docs** (`ollama.ts`) |
| `src/repolens/learn/architecture.py` *(update)* | Integrate `mermaid.py` sanitizer on generated Mermaid diagrams; include artifact summary hooks cleanly | **CodeWiki** |
| `src/repolens/cli.py` *(update)* | Add `repolens impact <path|db>` and `repolens wiki <db>` CLI subcommands (with lazy/core-safe imports) | **CodeWiki**, **local-ai-generate-docs** |
| `src/repolens/ui/cli.py` *(update)* | Add optional `--ollama-url` / `--ollama-model` flags (default disabled) to `repolens ui` | **LocalLLM**, **LocalRAG-Pro** |
| `src/repolens/ui/server.py` *(update)* | Add `/api/v1/projects/{pid}/learn/artifacts`, `/impact`, `/wiki` (download/preview), `/staleness`, `/api/v1/models/status`, `/api/v1/projects/{pid}/ask/synthesize` (opt-in Ollama), and expose `B5` dense option in `_search_payload` & `_ask_payload` | All 4 repos + existing unexposed backend |
| `src/repolens/ui/static/{index.html,style.css,app.js,learn.js,graph.js}` *(update)* | Complete UI/UX modernization: unified Light/Dark/System theme system, restored `Improve` & `Cards` tabs, Q&A conversation thread + MD/JSON export, Source Inspector action bar + Copy buttons, SVG/diagram Lightbox pan+zoom, interactive Flow/Observations/Artifacts/Blast-Radius/Impact UI, searchable 70 Concept Notes & Glossary, Mock Interview, Progress Export/Import, and Model/Retrieval Status modal | **CodeWiki**, **LocalRAG-Pro**, RepoLens Phase 7 |

---

## 5. Phased Implementation Roadmap

1. **Phase A — Core Backend Engines (Critical / High)** *(Est. 30–40 min)*
   - Implement `learn/mermaid.py`, `learn/artifacts.py`, `learn/impact.py`, `comprehend/wiki.py`, `ask/ollama_client.py`.
   - Wire `mermaid.py` into `learn/architecture.py` and expose `impact` + `wiki` CLI commands in `cli.py` (preserving core-only import test!).
   - Add unit tests for every new module.
2. **Phase B — FastAPI Backend Integration (High)** *(Est. 20 min)*
   - Connect `artifacts`, `impact`, `staleness`, `wiki` export, `models/status`, `B5` dense selection, and opt-in `ask/synthesize` into `ui/server.py` and `ui/cli.py` with strict CSRF/Host/Origin/traversal/offline guards.
   - Add API & security tests.
3. **Phase C — UI/UX Redesign & Complete Frontend Connection (Critical / High)** *(Est. 40–50 min)*
   - Fix `style.css` light/dark contrast bug and implement unified Light/Dark/System design system.
   - Update `index.html`, `app.js`, `learn.js`, `graph.js`:
     - Restore `#tab-improve` + `#improve-checklist` + filters + status toggles + SARIF/MD export.
     - Expose `#tab-cards` button + multi-level Lesson/Card inspector.
     - Wire `btn-learn-export` & add Progress Import.
     - Upgrade `#tab-ask` into multi-turn Q&A thread + Markdown/JSON export + `B5` Dense + optional Ollama synthesis.
     - Upgrade `#tab-arch`, `#tab-graph`, `#tab-interview`, `#tab-design`, `#tab-overview`, and Source Inspector (copy, search, quick actions, SVG lightbox pan/zoom, Blast Radius & Impact view, Artifacts view, 70 Concept Notes, Glossary, Model Status modal, Wiki Export).
   - Maintain 100% zero-`innerHTML` and zero-CDN CSP invariants!
4. **Phase D — Validation, E2E Testing, & Documentation (Critical)** *(Est. 20–30 min)*
   - Run full unit & integration test suites (`pytest`, `ruff`, `mypy`, Playwright E2E if available, live server smoke checks).
   - Update `docs/FEATURE_TRACEABILITY.md` and write `docs/IMPLEMENTATION_REPORT.md`.

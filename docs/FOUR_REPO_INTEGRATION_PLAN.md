# Second-Stage Four-Repository Integration & Transformation Plan

## 1. Purpose & Non-Negotiable Core Identity
**RepoLens** remains a **deterministic, offline-first codebase intelligence platform** backed by Tree-sitter/static graph extraction (`GraphIR`), immutable **SQLite Schema v3** (`repolens.db`), deterministic `graph_hash`, frozen `FEATURE_VERSION = 1.0.2`, strict **zero-CDN** and **zero-`innerHTML`** Security/CSP policies, and **zero generative AI by default**.

This Second-Stage Plan transforms RepoLens from an evaluation/prototype 12-tab layout + download-only utilities into a unified **Repository Intelligence & Documentation Studio** incorporating deep, working capabilities from **ALL FOUR reference repositories**.

---

## 2. Re-Audit of Prior Stage-1 State (`feat/repolens-transformation`)

### 2.1 Before-State Findings (Observed via Live Server & Browser Inspection)
1. **UI Cramping & Navigation Bloat**:
   - Header wrapped across **3 rows (~170px)** because all 17 language names rendered as one wide badge alongside 8 controls.
   - Workspace crammed **12 flat tabs** (`Ask`..`Cards`) over 2 rows above a ~520px narrow column.
   - Narrow viewports (`<960px`) stacked a `560px` flat file list above everything, pushing tabs and `Source Inspector` offscreen.
2. **CSP Console Violations**:
   - Browser logged `Content-Security-Policy: Applying inline style violates 'style-src 'self'` from `learn.js:426` because `architecture.py:_render_box_svg` embedded `style="..."` inline inside SVG markup imported via `DOMParser`.
3. **Weak Visualizations & Flat File Tree**:
   - Left Explorer dumped ~2,940 flat buttons including non-code pseudo-symbols like `fn .gitignore :1` instead of a hierarchical directory/module tree and `Ctrl/Cmd+K` quick-open.
   - `Layer Dependency Map` SVG drew crossing edges directly over boxes with overlapping edge count labels (`1539 edge(s)`, `649 edge(s)`).
   - `Graph` tab had inner-ring label collisions, clipped border legend badges, horizontally clipped `Confidence` column, and no symbol search input inside the tab.
4. **Incomplete Feature Surfacing Across All 4 Reference Repos**:
   - **CodeWiki**: Had downloadable HTML/TechDocs (`wiki.py`) & Mermaid sanitizer, but flat top-level directory clustering instead of hierarchical coalesced `module_tree`, NO in-app wiki/module doc browser, and NO component-level `GraphDiff` + stale-doc scanner.
   - **Local AI Generate Docs**: Had fragility rank & git diff impact in CLI/API, but NO Documentation Generation Studio UI (scope selection, templates, live preview, per-file 3-part doc block `SUMMARY / LOGIC / ARCHITECTURAL IMPACT`, or Conventional Commit generator from `git diff`).
   - **LocalRAG-Pro**: Had in-memory chat export buttons, but NO persistent Saved Chats across sessions, NO metadata filters (language/folder/kind/exclude-fixtures), NO Retrieval Score Breakdown Inspector, NO Hybrid RRF fusion toggle, and NO Retrieval Quality Benchmarker.
   - **LocalLLM**: Had a read-only `Models` status modal and CLI-only `--ollama-model`, with NO 3-Operating-Mode switcher, NO UI Ollama model discovery/health probe, NO runtime parameter configuration (`temperature`, `num_ctx`, `max_tokens`, `top_k`, system prompt presets), NO streaming inference, and NO LLM assist across Explain/Docs/Ask.
   - **Improve & Learn Hygiene**: Literal `[CHECK (0)]` text on every checklist item, raw backticks/`EXTRACTED_FACT`/`presentation_api` enum strings in UI, `SEC-003` false positives on JS `.exec()`, and vendored `corpus/` / `tests/fixtures/` / `docs/paper_source/` flooding counts.

---

## 3. Deep Capabilities Extracted from Each Reference Repository

### 3.1 CodeWiki (`FSoft-AI4Code/CodeWiki`, MIT License)
- `cluster_modules.py` + `module_scope.py` + `topo_sort.py` + `leaf_selection.py`:
  -> **Hierarchical Coalesced Module Tree & Topological Reading Order** (`build_hierarchical_module_tree`, bottom-up topological dependency ordering).
- `doc_layout.py` + `viewer_template.html` + `html_generator.py`:
  -> **Unified In-App Wiki & Docs Browser** inside RepoLens (`Module Tree Sidebar`, sticky `On this page` TOC, `Prev/Next` module pager, clickable cross-links, source line jump, inline SVG Lightbox, no CDN).
- `graph_diff.py` + `stale_scan.py` + `reference_index.py` + `change_report.py`:
  -> **Component-Level Snapshot Diff & Stale Documentation Detector** (`src/repolens/learn/diff_stale.py`) comparing indexed `GraphIR` against current disk files/AST changes to flag `added`, `deleted`, `interface`, `body` diffs and exact **stale documentation pages** via `reference_index`.
- Existing retained/improved: `mermaid.py`, `artifacts.py`, `techdocs` export.

### 3.2 Local AI Generate Docs (`handleryouth/local-ai-generate-docs`, ISC License)
- `src/helper/analyse-tree.ts` (`SUMMARY`, `LOGIC`, `ARCHITECTURAL IMPACT`):
  -> **3-Part File Documentation Block Generator** (purely non-destructive live preview + copy-ready header comment in any language + optional LLM polish).
- `src/helper/generate-readme.ts`:
  -> **System Overview & Developer Fragility Guide Template** (data flow from Entry Points -> Core Infrastructure + Fragile Files Warning Guide).
- `src/helper/analyse-git-difference.ts`:
  -> **Git Diff Change Report & Conventional Commit Generator** (`staged` or working-tree diff mapped onto modified AST symbols, blast radius, and `<type>(<scope>): <summary>` commit draft + PR summary).
- `src/helper/analyse-dependencies.ts`:
  -> Enhanced **Fragility + Blast Radius Workbench** with `k`-hop depth selector (`1..6`), noise/fixture exclusion, sortable table, and direct link into 3-Part Doc preview.

### 3.3 LocalRAG-Pro (`ethicals7s/LocalRAG-Pro`, MIT License)
- `src-tauri/src/main.rs` (`save_chat`, `export_chat`, `chat_query(history)`, `spawn_folder_watcher`) & `src/components/{Chat,Sidebar}.tsx`:
  -> **Persistent Multi-Turn Chat Sessions** stored cleanly in `learn.db` (`LEARN_SCHEMA_VERSION = 2`), loadable from Saved Chats sidebar in `Ask`, carrying conversation turn context into follow-up queries.
  -> **Codebase-Aware Hybrid Search & Retrieval Inspector (`src/repolens/ask/hybrid_rag.py`)**: Metadata filtering (`language`, `path_prefix`, `kind`, `exclude_tests`, `exclude_fixtures`), deterministic Hybrid RRF fusion (`B0 + B2 + B3 + optional B5 dense`), per-hit **Score & Field Breakdown ("Why it matched")**, and **Live Retrieval Evaluator** comparing systems (`B0..B4A..Hybrid`) on Precision@K / MRR / Latency!

### 3.4 LocalLLM (`aswinfrancis91/LocalLLM`)
- `config.py` + `query.py` + `setup.py`:
  -> **3 Explicit Operating Modes** (`Deterministic Static` | `Local Retrieval` | `Local LLM (Opt-In)`) enforced across API & UI, keeping `--offline` strictly locked and default zero-LLM intact.
  -> **Interactive Local Model & Prompt Workbench** (`ollama_client.py` + `/api/v1/models/*` + UI `Models & Engine` panel): Live Ollama discovery (`/api/tags` returning size/quantization/family), runtime config persistence (`learn.db` `meta_state`), parameter tuning (`temperature`, `num_ctx`, `max_tokens`, `top_k`, `timeout_s`, system prompt presets), streaming NDJSON token synthesis (`POST /api/v1/models/test` and `/api/v1/projects/{id}/ask/synthesize`), and token-rate telemetry (`eval_count`, `tokens_per_sec`).
  -> **Optional LLM Synthesis Hooks** in Ask Chat, Docs Studio, and Source Inspector Explain (strictly grounded in RepoLens AST/retrieval facts, never bypassing static evidence).

---

## 4. Unified Architecture & Non-Redundancy Decisions
1. **Single Canonical Index**: Reuse `RetrievalIndex` + `FunctionGraphAdj` + optional `DenseIndex` (no duplicate vector DBs like Chroma/Lance).
2. **Single Documentation Engine**: Consolidate Wiki (`wiki.py`) and Doc Templates (`docs_studio.py`) over shared `GraphIR`, hierarchical `module_tree`, `artifacts.py`, and `impact.py`.
3. **Separate Mutable State in `learn.db`**: Keep `repolens.db` (Schema v3) strictly immutable for deterministic snapshots; bump `learn.db` from Schema v1 to v2 (`chat_sessions`, `model_runtime_config` via `meta_state` & `user_notes`) with backward-compatible migration.
4. **Canonical Studio UI**: One Activity Rail (6 coherent workspaces: `Explore`, `Ask`, `Docs`, `Impact`, `Learn`, `Models`) + single-row 52px Topbar + Collapsible Directory Tree Explorer + Right Source Inspector + Responsive Drawers `<1080px` + `Ctrl+K` Command/Symbol Palette.

---

## 5. Implementation Roadmap & Phases
| Phase | Scope | Priority | Key Modules |
|---|---|---|---|
| **P1** | Hierarchical Module Tree, GraphDiff & Stale Docs Engine, Docs Studio Engine | Critical | `wiki.py`, `diff_stale.py`, `docs_studio.py` |
| **P2** | Hybrid RAG Metadata Filtering, Score Breakdown, Retrieval Evaluator & Saved Chats | High | `hybrid_rag.py`, `learn/store.py` |
| **P3** | LocalLLM Model Discovery, Runtime Params, 3 Operating Modes & Streaming Ollama | High | `ollama_client.py` |
| **P4** | Visual SVG/CSP Fixes, Noise Filtering, `SEC-003` Regex Fix, API Routes (`server.py`) | Critical | `architecture.py`, `impact.py`, `rules/`, `server.py` |
| **P5** | Full Studio UI/UX Redesign (Topbar, Activity Rail, Explorer Tree, Docs Reader, RAG Inspector, Models Workbench, Light/Dark & Responsive) | Critical | `ui/static/{index.html,style.css,app.js,graph.js,learn.js,studio.js}` |
| **P6** | Comprehensive Unit/Integration/API/Live-Browser Visual & Interactive Verification + Docs | Critical | `tests/unit/`, Live Uvicorn + Browser Subagent |

*Automatically reviewed and approved for immediate autonomous execution.*

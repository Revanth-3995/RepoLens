# RepoLens Four-Repository Transformation Report

## 1. Executive Summary

RepoLens (`feat/repolens-transformation`) has been transformed from a single-surface tab bar application into a unified **Repository Intelligence Studio** integrating canonical capabilities from all four reference repositories (**CodeWiki**, **local-ai-generate-docs**, **LocalRAG-Pro**, **LocalLLM**) while preserving RepoLens's deterministic, offline-first, zero-LLM-by-default core guarantees:

- **SQLite `repolens.db` Schema v3** and **`FEATURE_VERSION = "1.0.2"`** remain untouched and immutable.
- Mutable user state (learning progress and persistent Ask chat sessions) lives safely in per-project **`learn.db` Schema v2** (`LEARN_SCHEMA_VERSION = 2`, backward-compatible with v1 JSON exports).
- Strict **zero-CDN**, **zero-`innerHTML`**, and strict **`Content-Security-Policy: default-src 'self'; style-src 'self'`** security invariants pass automated and live browser checks with zero console/CSP errors.

---

## 2. Canonical Contributions Integrated From All Four Repositories

### A. CodeWiki (`FSoft-AI4Code/CodeWiki`, MIT License)
1. **Hierarchical Coalesced Module Discovery & Topological Ordering** (`src/repolens/comprehend/wiki.py`):
   - `build_in_app_wiki_catalog` and `compute_module_topo_order` group large repositories into balanced module trees (filtering fixture/corpus/venv noise via `is_noise_path`) and order modules bottom-up with cycle breaking.
2. **Component-Level GraphDiff & Stale Documentation Scanner** (`src/repolens/learn/diff_stale.py`):
   - `analyze_workspace_diff_and_stale_docs` compares the indexed `GraphIR` snapshot against live files on disk, classifying symbol additions, deletions, signature/interface edits vs body modifications, computing `k`-hop reverse impact, and flagging stale Wiki pages in O(V+E) time.
3. **In-App 3-Section CodeWiki Reader** (`src/repolens/ui/static/{index.html,studio.js,style.css}`, `/api/v1/projects/{id}/wiki/{tree,page}`):
   - Interactive module sidebar with search + Hierarchy / Topological Order toggle + stale-page badges, live rendered Markdown documentation, Prev/Next pager, section outline TOC, and direct click-to-line Source Inspector links.
4. **Stage-1 Capabilities Retained & Upgraded:** Mermaid label quoting (`mermaid.py`), artifact classification (`artifacts.py` with noise filtering), and Backstage TechDocs export (`wiki.py`).

### B. local-ai-generate-docs (`handleryouth/local-ai-generate-docs`, ISC License)
1. **Unified Interactive Documentation Studio** (`src/repolens/comprehend/docs_studio.py`, `/api/v1/projects/{id}/docs/generate`):
   - 5 documentation templates under one UI workbench: `readme` (System Overview & Fragile Files Guide), `overview` (CodeWiki Architecture Overview), `module` (Package/Module Deep Reference), `file_block` (3-part `SUMMARY` / `LOGIC` / `ARCHITECTURAL IMPACT` + non-destructive copyable language comment header), and `diff_commit` (Git hunk AST impact + Conventional Commit proposal).
2. **Source Inspector `3-Part Doc` Integration** (`src/repolens/ui/static/app.js`):
   - One-click generation of a file's 3-part architecture documentation block directly from the currently inspected file.
3. **Configurable Blast Radius Controls** (`src/repolens/learn/impact.py`):
   - `compute_fragile_files` and `/impact` expose configurable `max_hops` (`1..6`) and `exclude_noise` filters.

### C. LocalRAG-Pro (`ethicals7s/LocalRAG-Pro`, MIT License)
1. **Metadata-Filtered Hybrid RRF Search & Explainability Inspector** (`src/repolens/ask/hybrid_rag.py`, `/api/v1/projects/{id}/search/hybrid`):
   - `hybrid_search` fuses `B0` (exact identifier/regex), `B2` (fielded BM25F), `B3` (1-hop graph expansion), and optional offline `B5` dense similarity via deterministic Reciprocal Rank Fusion (RRF), supporting `languages`, `path_prefix`, `kind`, `exclude_tests`, and `exclude_noise` filters with per-result channel contribution attribution (`match_explain`).
2. **Retrieval Quality Evaluator (UI Benchmark Panel)** (`evaluate_retrieval_systems`, `/api/v1/projects/{id}/retrieval/evaluate`):
   - Measures real-time Hit@K, Precision@K, MRR, and per-query latency across `B0`, `B2`, `B3`, `B4`, `B4A`, and `hybrid` inside the **Ask & RAG** workspace.
3. **Persistent Multi-Turn Chat Sessions & Coreference Resolution** (`src/repolens/learn/store.py`, `resolve_followup_question`, `/api/v1/projects/{id}/chats`):
   - Saves/loads/deletes conversational Q&A threads in SQLite (`chat_sessions`), resolves follow-up pronouns ("it", "that file", "what calls it") against recent conversation turns, and supports Markdown/JSON export.

### D. LocalLLM (`aswinfrancis91/LocalLLM`)
1. **Three Explicit Operating Modes** (`src/repolens/ui/server.py`, `index.html`, `app.js`, `studio.js`):
   - Clear UI switcher and server-side guard enforcing: (1) `Deterministic Static (Zero LLM)`, (2) `Local Hybrid Retrieval (Zero LLM)`, and (3) `Local LLM (Opt-In Ollama)` (blocked under `--offline`).
2. **Live Ollama Discovery, Parameter Tuning & Streaming Synthesis** (`src/repolens/ask/ollama_client.py`, `/api/v1/models/{probe,config,test}`, `/api/v1/projects/{id}/ask/synthesize`):
   - Stdlib-only Ollama `/api/tags` hardware/model metadata probe (parameter size, quantization, disk MB), runtime parameter controls (`temperature`, `num_ctx`, `max_tokens`, `top_k`), 4 grounded system prompt presets, inference probe test, optional NDJSON token streaming for Ask, and optional draft polishing inside Doc Studio.

---

## 3. Product-Wide UI/UX Redesign & Performance/Bug Fixes

- **4-Column Studio Shell (`index.html`, `style.css`, `app.js`, `studio.js`):**
  - Compact single-row (`50px`) topbar with project metadata, `Ctrl+K` Quick Open command palette, operating-mode indicator pill, stale-index diff jump pill, edge-view/ranker selectors, theme cycle (`System`/`Light`/`Dark`), and responsive drawer toggles.
  - 6-workspace **Left Activity Rail**: `Explore`, `Ask & RAG`, `Docs & Wiki`, `Impact & Health`, `Learn & Prep`, `Models & AI`.
  - Collapsible folder/module Explorer with `Prod` / `All` / `Tests` / `Partial` quick filters (`NodeKind.FILE` synthetic entries stripped from symbol trees).
  - Responsive breakpoints (`<=1480px`, `<=1360px`, `<=1200px`, `<=1024px`) preventing center-pane squishing and collapsing Explorer/Source into mobile/tablet slide-over drawers.
- **Bug & Performance Fixes Verified in Source & Browser:**
  - Eliminated inline `<style>` attributes inside SVG diagrams (`src/repolens/learn/architecture.py`) that previously triggered CSP violations.
  - Redesigned `infer_layers` to pre-index per-file symbols/imports once in O(V+E) instead of calling `build_file_card` per file (~30ms vs >25s on a 733-file repo), added memoized line/side-effect caching in `trace_request_flows`, rewrote `diff_stale.py` module staleness scanning to O(V+E) (~1.6s end-to-end in UI), offloaded CPU-bound FastAPI handlers via `_run_off_loop`, and cached rendered Wiki catalog/pages.
  - Fixed `SEC-003` regex (`(?<![.\w])(?:eval|exec)\(`) in `security_reliability.yaml` so JS `.exec()` is not flagged as arbitrary eval, fixed `vibe_checklist` (`PASS (0)` / `ATTENTION (N)`), left-aligned wrapped `.btn-link` labels, and eliminated `graph.js` clipped table columns and SVG node/label collisions.

---

## 4. Modified & Created Files

- **New Backend Modules:** `src/repolens/comprehend/docs_studio.py`, `src/repolens/learn/diff_stale.py`, `src/repolens/ask/hybrid_rag.py`
- **Modified Backend Modules:** `src/repolens/comprehend/wiki.py`, `src/repolens/ask/ollama_client.py`, `src/repolens/learn/{architecture.py,impact.py,store.py,rules/engine.py,data/rules/security_reliability.yaml}`, `src/repolens/ui/server.py`
- **New/Rebuilt Frontend Assets:** `src/repolens/ui/static/{studio.js,index.html,style.css,app.js,learn.js,graph.js}`
- **Tests & Documentation:** `tests/unit/test_transformation_features.py`, `THIRD_PARTY.md`, `docs/{FOUR_REPO_INTEGRATION_PLAN.md,FOUR_REPO_FEATURE_TRACEABILITY.md,FOUR_REPO_IMPLEMENTATION_REPORT.md}`

---

## 5. Known Limitations & Intentionally Excluded Features

- **Local Ollama Runtime:** Tested programmatically and via `/api/v1/models/probe` offline error handling (`200 OK`, clean unavailable status within ~2.7s in live UI), `--offline` HTTP `403` enforcement, and prompt/config builders in unit tests. End-to-end live token generation was not executed because no local Ollama daemon with downloaded weights is running on this machine.
- **Dense Retrieval (`B5`) / Optional Extras:** `[dense]` (`sentence-transformers`, `torch`) and `[rank]` / `[eval]` plotting/numeric extras (`numpy`, `matplotlib`, `playwright`) are optional and not installed in the base venv; `B5` degrades cleanly with `available: false` and explicit UI status while deterministic `B0..B4A` and `Hybrid RRF` operate normally.
- **Excluded Redundancies:** In-place source file comment rewriting (`write-to-beginning-files`), `pdftotext` PDF ingestion & Gumroad licensing stubs (`LocalRAG-Pro`), and LlamaIndex/ChromaDB pipelines (`LocalLLM`) were intentionally excluded as either unsafe/out-of-scope or redundant against RepoLens's native deterministic engines.

---

## 6. Local Execution

```powershell
# Run RepoLens Studio UI on local machine (deterministic, offline-ready)
uv run repolens ui --port 8765

# Run strict offline lock mode
uv run repolens ui --offline --port 8765
```

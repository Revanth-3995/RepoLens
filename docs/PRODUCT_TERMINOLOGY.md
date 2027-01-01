# RepoLens Product Terminology Standard

This document defines the canonical **RepoLens product vocabulary** across the marketing website (`/`), Studio workspace (`/app`), Documentation Hub (`/docs`), CLI help/output, and user-facing generated Markdown.

## Naming Layers

- **Layer A — Public Product Terminology:** Clear functional names used in navigation, buttons, feature cards, headings, and documentation (zero reference-project names).
- **Layer B — Advanced Technical Terminology:** Established computer science / engineering terms retained inside detail views, tooltips, and explanations (e.g., *Reciprocal Rank Fusion*, *Metadata Filtering*, *Dependency Graph*, *Abstract Syntax Tree*, *Ollama* as provider, *SQLite*).
- **Layer C — Internal Implementation & Required Attribution:** Internal Python modules (`wiki.py`, `hybrid_rag.py`, `ollama_client.py`, `diff_stale.py`), API routes, DB schemas, and copyright/provenance notices in `THIRD_PARTY.md` and file docstrings remain stable.

---

## Canonical Terminology Table

| Canonical term | Meaning | Previous labels | Where used |
|---|---|---|---|
| **Repository Documentation** | Structured, source-linked repository and module documentation generated from AST graphs | `CodeWiki`, `Repo Wiki`, `Architecture Wiki` | Website, Studio Rail/Tabs, Docs Hub, Markdown titles |
| **Documentation Explorer** | Interactive 3-section browser with module sidebar, outline TOC, pager & source links | `CodeWiki Reader`, `Wiki Reader`, `In-App CodeWiki Browser` | Studio (`Docs` group), Quick Open, Website Footer & Showcase |
| **Documentation Index** | Coalesced hierarchical catalog of generated repository documentation pages | `CodeWiki Catalog` | Toast/loading status & Documentation Explorer |
| **Documentation Structure** | Directory-aligned hierarchical module organization | `Order: Hierarchy`, `CodeWiki Hierarchy` | Documentation Explorer sort control |
| **Dependency-Based Ordering** | Bottom-up reading sequence ordering prerequisites before dependents | `Order: Topo (Deps First)`, `Topo order`, `Module Topological Ordering` | Documentation Explorer sort control & metadata pills |
| **Documentation Generator** | Interactive workbench producing READMEs, module docs, structured file docs & commit reports | `Doc Studio`, `Documentation Studio`, `Doc Generator` | Studio (`Understand`/`Document` tab), Quick Open, Showcase |
| **Structured Code Documentation** | Three-part developer documentation block (`Summary`, `Logic`, `Architectural Impact`) | `3-Part Doc`, `3-Part Architecture Block` | Source Inspector, Impact table actions, Generator dropdown |
| **Documentation Change Tracking** | Compares indexed snapshot vs live disk to detect modified signatures & affected docs | `Snapshot Diff & Stale Docs`, `Component GraphDiff` | Studio Impact toolbar, Stale topbar pill, Website Showcase |
| **Outdated Documentation Detection** | Identifies documentation pages referencing changed symbols or files | `Stale Page Detection`, `Stale Wiki pages` | Documentation Change Tracking, Explorer status pills |
| **Intelligent Code Search** | Filtered multi-signal repository code search with contribution breakdown | `Hybrid RAG`, `Hybrid RAG & Eval`, `LocalRAG` | Studio Rail/Tabs, Website, Docs Hub |
| **Hybrid Code Retrieval** | Mode combining exact, lexical, graph, and optional local embedding signals | `Local Hybrid Retrieval`, `Hybrid Retrieval` | Operating Mode pill, Topbar ranker, Modes panel |
| **Search Ranking Engine** | Deterministic multi-signal scorer fusing exact, BM25F, graph, and centrality | `Hybrid RRF (B0+B2+B3)`, `RRF Ranker` | Topbar Ranker selector, Models Engine matrix |
| **Search Quality Evaluation** | Side-by-side Hit@K, MRR, and latency comparison across search strategies | `Benchmark Rankers`, `Hybrid RAG Benchmark` | Intelligent Code Search panel |
| **Search Result Explanation** | Per-hit signal scores and matched field/term badges explaining why code matched | `Retrieval Explainability`, `Retrieval Inspector` | Intelligent Code Search result cards |
| **Context-Aware Follow-up Questions** | Resolves pronouns and follow-up turns against conversation history | `Coreference Follow-up Resolution` | Contextual Q&A |
| **Contextual Q&A** | Multi-turn deterministic repository Q&A with persistent saved conversations | `Conversational Ask`, `Ask & RAG` | Studio Navigation & Quick Open |
| **Change Impact Analysis** | Computes k-hop downstream caller/importer dependencies for a file or symbol | `Blast Radius`, `Blast Radius & Diff` | Studio Analyze tab, Source Inspector, Website, CLI help |
| **High-Risk Files** | Files ranked by elevated fan-in dependencies, complexity, and test coverage gaps | `Fragile Files`, `Most Fragile Files` | Change Impact Analysis, Generated README/Guides, CLI help |
| **Code Change Impact** | Maps uncommitted or staged git changes to affected symbols and tests | `Git Diff Impact` | Change Impact Analysis |
| **Local AI Engine** | Optional local LLM integration tier (never required for core workflows) | `LocalLLM`, `Models & AI`, `Engines & Local AI` | Studio Navigation, Topbar pill, Docs Hub, Website |
| **Local AI Mode** | Operating Mode 3 enabling opt-in local model synthesis via configured provider | `LocalLLM Mode`, `Local LLM` | Operating Mode selector & Help |
| **Local Model Configuration** | Controls model endpoint, active model, context size, temperature, and prompt templates | `Local Ollama Model Manager (LocalLLM)`, `Ollama Workbench` | Local AI & Configuration view |
| **Available Model Detection** | Probes localhost provider (`/api/tags`) to list installed local models and parameters | `Detect Local Models`, `Ollama Discovery` | Local Model Configuration |
| **Model Connectivity Test** | Sends a short verification prompt to confirm the local model provider responds | `Test Inference`, `Inference Probe` | Local Model Configuration |
| **AI Prompt Templates** | Selectable system instruction styles (`Senior Architect`, `Onboarding Mentor`, etc.) | `Prompt Presets` | Local Model Configuration |

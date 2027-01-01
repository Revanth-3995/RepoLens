# RepoLens: Complete Technical Documentation & Viva Preparation Guide

> **Evidence & Integrity Convention:** Every technical claim in this document is grounded in direct inspection of the RepoLens repository (`src/repolens/`, `docs/`, `paper/`, `bench/`, `results/`, `tests/`). Where a feature is partially implemented, experimental, or pending human evaluation, it is explicitly labeled as such.

---

## PART 1: PROJECT OVERVIEW

### 1.1 Core Questions Answered

1. **What exactly is RepoLens?**
   RepoLens (`repolens` v0.1.0, `pyproject.toml`) is a **deterministic, fully offline, polyglot static code analysis, retrieval, and evidence-backed codebase comprehension engine**. It ingests a local Git repository, directory, uploaded archive, or single file and compiles it into a typed **SQLite knowledge graph** (`repolens.db`) containing files, modules, classes, functions, external symbols, typed edges (`CONTAINS`, `IMPORTS`, `CALLS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS`), and per-function structural complexity metrics. On top of this graph, it provides multi-tier code retrieval (`B0`–`B5` and supervised `B6`–`B8`), verifiable O17 evidence bundles, deterministic rule-based Q&A (`ask/`), multi-level comprehension cards (`comprehend/`), interactive impact/security analysis, and an offline developer learning studio (`learn/`).

2. **What problem does it solve?**
   Developers, students, and reviewers onboarding onto unfamiliar, multi-language repositories struggle to answer structural and behavioral questions such as *"Where is this function called?"*, *"What breaks if I change this file?"*, *"How does a request flow through this codebase?"*, or *"Why was this code snippet returned for my search query?"* Existing tools either perform fast but structure-blind text matching (e.g., `ripgrep`, `grep`) or rely on cloud Large Language Models (LLMs) that send proprietary code off-machine, hallucinate non-existent call paths, and produce non-reproducible answers.

3. **Why is this problem important?**
   - **Program comprehension dominates software engineering time:** Reading and navigating unfamiliar codebases consumes the majority of maintenance and onboarding effort.
   - **Privacy & offline constraints:** Enterprise, academic, and air-gapped environments often prohibit sending source code to external LLM APIs.
   - **Auditability & trust:** In safety-critical or high-assurance engineering, developers need *verifiable provenance*—knowing whether a claim is a directly parsed fact (`EXTRACTED_FACT`), a static heuristic (`STATIC_INFERENCE`), or an ML score (`ML_PREDICTION`)—rather than an opaque, unverified answer.

4. **What are the limitations of existing approaches?**
   - **Lexical search (`ripgrep`, `ctags`, `tree-sitter tags`):** Fast, but blind to call graphs, inheritance, import resolution, and structural centrality.
   - **Dynamic/runtime analyzers (e.g., `PyCG` or test-based instrumentation):** Require executing target code or resolving complex runtime environments, fail on incomplete/unbuildable repos, and are slow (e.g., `PyCG` median wall time `24,292.07 ms` vs RepoLens `2,291.23 ms` across the 42-repo corpus).
   - **Pure dense/semantic retrieval or LLM RAG:** Requires GPU/network resources or large models, struggles with exact symbol identifiers, and can hallucinate call relationships without grounded graph paths.

5. **What is the motivation behind developing RepoLens?**
   To prove that **deterministic static program analysis + typed knowledge graphs + hybrid information retrieval** can deliver fast, reproducible, zero-hallucination codebase comprehension, verifiable evidence bundles, and interactive learning completely offline—without executing analyzed code or requiring an LLM in the core loop.

6. **Who are the intended users?**
   - **Software engineers & maintainers** onboarding onto polyglot codebases or assessing change blast radius (`impact`, `diff`, `wiki`).
   - **Students & interview candidates** learning software architecture, design patterns, and code reading via guided paths, quizzes, and system design drills (`learn`).
   - **Code auditors & researchers** studying static resolution, structural code retrieval, and evidence-backed ranking (`retrieve`, `rank`, `audit`, `exp`).

7. **What is the complete workflow?**
   `Input (Local folder / Upload ZIP / Demo / GitHub)` → **Ingest & Discovery** (`discover_codebase`) → **Polyglot Tree-sitter Parsing** (`AdapterRegistry`) → **Graph Construction** (`build_graph`) → **Tier-2 Static Resolution** (`NativeResolutionProvider`) → **Complexity Metrics** (`compute_function_metrics_for_graph`) → **SQLite Persistence** (`SQLiteStore`) → **Indexing for Retrieval** (`RetrievalIndex` / optional `DenseIndex`) → **Interactive Studio / CLI** (Explore, Ask & Search, Repo Docs, Impact, Learn, Export).

8. **What happens internally when a user interacts with the application?**
   - In the **Product UI** (`repolens ui`), a FastAPI server (`src/repolens/ui/server.py`) serves a single-page application (`/app`).
   - Submitting a repo creates a background job in `IndexJobManager` (`src/repolens/ui/jobs.py`), which runs `index_codebase()` (`src/repolens/pipeline.py`) and builds `repolens.db`.
   - Every subsequent UI action (clicking a file, searching code, asking a question, viewing the dependency graph, or taking a quiz) sends an HTTP request to `/api/v1/projects/{project_id}/...`, which queries `SQLiteStore`, `RetrievalIndex`, `FunctionGraphAdj`, `EvidenceBuilder`, or `LearnStore` deterministically and returns JSON/SVG/Markdown.

9. **What makes the project technically interesting?**
   - **Polyglot determinism:** 7 Tier-1 languages (Python, JS, TS, Java, Go, C, C++) unified into one typed `GraphIR` with cryptographic `graph_hash` reproducibility.
   - **Epistemic provenance:** Every statement in an evidence bundle or comprehension card is tagged as `EXTRACTED_FACT`, `STATIC_INFERENCE`, or `ML_PREDICTION` (and validated against `evidence/schema.json`).
   - **Leakage-free ML & evaluation harness:** 41 frozen label-free features (`FEATURE_VERSION = "1.0.2"`), cryptographic `TEST` split lock (`bench/splits.json`), and a blind dual-auditor `E8` evaluation pipeline.

10. **What is the final expected output?**
    - A persistent SQLite knowledge graph (`repolens.db`) and `run_report.json` with deterministic `graph_hash`.
    - Ranked search results with O17 JSON/Markdown evidence bundles.
    - Multi-level comprehension cards, offline HTML/Markdown documentation wikis, SARIF security/health reports, blast-radius impact tables, and interactive learning/quiz sessions.

---

### 1.2 Formal Project Framing

- **Abstract:** RepoLens is a deterministic, offline, polyglot static analysis and retrieval engine that transforms source repositories into typed SQLite knowledge graphs without executing target code or invoking LLMs. Combining Tree-sitter AST extraction across seven languages, intra-repository symbol/call/inheritance resolution, fielded lexical retrieval (BM25F), graph propagation (Personalized PageRank), optional local dense embeddings (`e5-small-v2`), and supervised learning-to-rank (`LogisticRegression`, `LightGBM`), RepoLens generates schema-validated evidence bundles (`EXTRACTED_FACT` vs. `STATIC_INFERENCE`), multi-level comprehension cards, impact analyses, and an interactive learning studio.
- **Problem Statement:** Modern codebases span multiple languages and tens of thousands of lines, yet developers lack an offline, reproducible, zero-execution tool that unifies structural dependency resolution, hybrid code search, verifiable path-based explanations, and structured onboarding support.
- **Motivation:** Eliminate LLM hallucinations, external API privacy leaks, and runtime build failures from codebase understanding by grounding every retrieval result and explanation in an auditable static knowledge graph.
- **Objectives:**
  1. Build a deterministic polyglot ingestion and Tier-1/Tier-2 static resolution pipeline across 7 languages.
  2. Persist a versioned SQLite knowledge graph (`SCHEMA_VERSION = 3`) with incremental parse caching (`ParseCache`).
  3. Implement and benchmark lexical (`B0`–`B2`), graph-augmented (`B3`, `B4`, `B4a`), dense (`B5`), and learned (`B6`–`B8`) retrieval/ranking systems.
  4. Construct an O17 Evidence Engine and O18 blind audit framework (`audit/`) with strict fact/inference separation.
  5. Deliver a local FastAPI Studio UI (`ui/`) with Explore, Ask & Search, Repo Docs, Impact/Security, and Learn workspaces.
- **Scope:** Static analysis of local Git repositories, folders, ZIP archives, and single files across Python, JavaScript, TypeScript, Java, Go, C, and C++ (plus Tier-0 file metadata for any text file). Does not execute target code, resolve runtime reflection/dynamic `eval`, or replace dynamic debuggers.
- **Proposed Solution:** A modular Python 3.11+ package (`src/repolens/`) orchestrated by `pipeline.py` and exposed via both a Typer CLI (`repolens`) and a security-hardened local FastAPI web application (`repolens ui`).
- **System Overview & Architecture:** Built around a central `GraphIR` intermediate representation backed by SQLite WAL storage, feeding three downstream engines: (1) Retrieval & Ranking (`retrieve/`, `features/`, `rank/`), (2) Evidence & Comprehension (`evidence/`, `comprehend/`, `ask/`), and (3) Learning & Impact (`learn/`), all surfaced through `cli.py` and `ui/server.py`.

---

## PART 2: COMPLETE FEATURE INVENTORY

Below is the complete inventory of features discovered across `src/repolens/` and `src/repolens/ui/static/`.

| # | Feature | UI Access | Backend Implementation | Status |
|---|---|---|---|---|
| 1 | **Demo Repository Launch** | Landing `#btn-try-demo` | `POST /api/v1/projects/demo` (`api_demo_project`), `repolens demo` | **Fully working** |
| 2 | **Folder / ZIP Upload Intake** | Landing `#card-upload` (drag-drop / picker / `.zip`) | `POST /api/v1/intake/upload/{begin,batch,finish,cancel,zip}` (`UploadManager`, `extract_zip_safely`) | **Fully working** |
| 3 | **Local Folder / File Intake** | Landing `#card-local` (`#btn-local-browse`, path input) | `POST /api/v1/intake/local/{pick,scan,open}` (`scan_local_path`, `pick_local_folder`) | **Fully working** |
| 4 | **GitHub Repository Import** | JS handlers in `app.js`, `#card-github` **omitted** from `index.html` | `GET/POST/DELETE /api/v1/intake/github/*` (`GitHubIntakeClient`, `GitHubTokenStore`) | **Partially implemented** (Backend + JS ready; HTML card omitted) |
| 5 | **Background Indexing & Job Monitor** | `#view-progress` (`startJobMonitor`, `pollActiveJob`) | `IndexJobManager` (`ui/jobs.py`) → `index_codebase()` (`pipeline.py`), `GET /api/v1/jobs/{id}` | **Fully working** |
| 6 | **Project Management (List/Open/Rename/Delete/Reindex)** | Landing Recent Projects & Top Switcher | `ProjectStore` (`ui/storage.py`), `/api/v1/projects/*`, `repolens projects` | **Fully working** |
| 7 | **File & Symbol Explorer** | Left Pane `#pane-left` (`#tree-filter`, `prod/all/tests/partial`) | `GET /api/v1/projects/{id}/tree` (`renderFileTree` in `app.js`) | **Fully working** |
| 8 | **Source Inspector & Quick Open (`Ctrl/Cmd+K`)** | Right Pane `#pane-right`, `#quick-open-modal` | `GET /api/v1/projects/{id}/source`, `SourceReader` (SHA-256 verified) | **Fully working** |
| 9 | **Project Overview & Stats** | Explore → `Overview` (`#tab-overview`) | `GET /card?level=project`, `GET /stats`, `build_project_card()` | **Fully working** |
| 10 | **Architecture Diagrams & Layer Drilldown** | Explore → `Architecture` (`#tab-arch`) | `GET /learn/architecture`, `/learn/diagram`, `/learn/artifacts` (`learn/architecture.py`) | **Fully working** |
| 11 | **Interactive Dependency Graph (1–3 Hop Neighbourhood)** | Explore → `Graph` (`#tab-graph`) | `GET /neighbourhood`, `renderNeighbourhoodGraph` (`graph.js`), SVG lightbox | **Fully working** |
| 12 | **Multi-Level Comprehension Cards** | Explore → `Cards` (`#tab-cards`) | `GET /card?level=project|module|file|function|line`, `comprehend/cards.py`, `repolens explain` | **Fully working** |
| 13 | **Deterministic Contextual Q&A (Ask)** | Understand → `Ask` (`#tab-ask`) | `POST /ask`, `ask/router.py` + `ask/answer.py` + `ask/explainer.py` (Zero LLMs) | **Fully working** |
| 14 | **Opt-In Local Ollama Synthesis** | Ask tab synthesis button & Docs polish | `POST /ask/synthesize`, `ask/ollama_client.py` (blocked in `--offline`) | **Fully working** (requires local Ollama) |
| 15 | **Saved Chats & Question History** | Ask tab sidebar/chips | `GET/POST/DELETE /chats*`, `GET /history`, `POST /history/toggle` | **Fully working** |
| 16 | **Intelligent Code Search & Hybrid RAG** | Understand → `Search` (`#tab-search-rag`) | `POST /search/hybrid` (`ask/hybrid_rag.py` RRF), `GET /search`, `POST /retrieval/evaluate` | **Fully working** |
| 17 | **Documentation Explorer (Wiki) & Offline HTML Export** | Understand → `Wiki` (`#tab-wiki`), Export Modal | `GET/POST /wiki*`, `comprehend/wiki.py`, `repolens wiki` (incl. `--techdocs`) | **Fully working** |
| 18 | **Documentation Generator (Docs Studio)** | Understand → `Docs Generator` (`#tab-docs`) | `POST /docs/generate`, `comprehend/docs_studio.py` | **Fully working** |
| 19 | **Change Impact, Blast Radius & Git Diff Analysis** | Analyze → `Impact` (`#tab-impact`) | `GET /impact`, `GET /diff`, `GET /staleness` (`learn/impact.py`, `learn/diff_stale.py`), `repolens impact` | **Fully working** |
| 20 | **Health & Security Findings + SARIF Export** | Analyze → `Health & Security` (`#tab-improve`) | `GET /learn/findings`, `POST /learn/findings/{fp}/status` (`learn/rules/engine.py`) | **Fully working** |
| 21 | **Guided Learning Path** | Learn → `Guided Path` (`#tab-learn`) | `GET /learn/overview`, `/learn/progress/{export,import,reset}` (`learn/architecture.py`) | **Fully working** |
| 22 | **Multi-Level Code Lessons (Predict-First)** | Learn → `Lessons & Read` (`#tab-read`) | `GET /learn/{lines,file,function,class,module}` (`learn/explain_*.py`) | **Fully working** |
| 23 | **Practice Quizzes (Leitner Spaced Repetition)** | Learn → `Practice Quiz` (`#tab-practice`) | `GET /learn/quiz`, `POST /learn/quiz/answer` (`learn/quiz/engine.py`) | **Fully working** |
| 24 | **Interview Prep, Explain-Back & Glossary** | Learn → `Interview` (`#tab-interview`) | `GET /learn/interview`, `POST /learn/explain-back`, `GET /learn/glossary` | **Fully working** |
| 25 | **System Design & Scale-It Drills** | Learn → `System Design` (`#tab-design`) | `GET /learn/design` (`learn/design/engine.py`, 70 concept notes) | **Fully working** |
| 26 | **Settings & Models Workbench** | Topbar `Settings` (`#tab-settings`) | `GET/POST /models/{status,probe,config,test}` (`studio.js`) | **Fully working** |
| 27 | **O17 Evidence Bundle Generation** | Returned inside Ask/Search & CLI | `evidence/builder.py`, `evidence/paths.py`, `repolens evidence bundle` | **Fully working** |
| 28 | **O18 E8 Blind Dual-Auditor Pack** | CLI only | `repolens audit sample|pack|score` (`src/repolens/audit/`) | **Fully working** |
| 29 | **Graph Export (JSON / GraphML) & Degradation Views** | CLI only | `repolens export`, `repolens degrade`, `repolens graph shuffle` | **Fully working** |
| 30 | **Experiment Harness & Paper Macro Generator** | CLI only | `repolens exp`, `repolens rank`, `repolens paper`, `repolens release` | **Fully working** (Final test gated) |

### Detailed Feature Breakdown

#### 1. Repository Intake & Background Indexing
- **Purpose:** Safely bring a codebase into RepoLens from a local folder, uploaded folder/ZIP, bundled demo, or (via API) GitHub, and index it into `repolens.db`.
- **Problem it solves:** Eliminates manual CLI setup for non-CLI users while protecting against path traversal, ZIP bombs, symlink loops, and secret leakage.
- **UI Access:** Landing screen `#view-landing` with `#btn-try-demo`, `#card-upload`, `#card-local`, and `#view-progress`. *(Note: `#card-github` is omitted in `index.html`, though `app.js` and `server.py` retain full GitHub endpoints.)*
- **Internal Execution:** `UploadManager` stages chunked files; `extract_zip_safely` validates archive paths via `validate_rel_archive_path`; `IndexJobManager` spawns a worker thread running `index_codebase()` (`pipeline.py`) across stages `queued → fetching → scanning → parsing → resolving → building_search_index → computing_overview → ready`.
- **Algorithms:** Deterministic `os.scandir` traversal with `(st_dev, st_ino)` symlink loop detection (`discover_codebase`), `.gitignore` matching via `pathspec`, SHA-256 content hashing, Tree-sitter + AST parsing, and `NativeResolutionProvider`.
- **Input / Output:** Input: folder path, `.zip`, or file batch. Output: `ProjectRecord` in `projects.json`, `repolens.db`, and `run_report.json`.
- **Source Files:** `src/repolens/ui/{server.py,jobs.py,intake.py,storage.py,security.py}`, `src/repolens/pipeline.py`.

#### 2. File & Symbol Explorer + Source Inspector + Quick Open
- **Purpose:** Browse repository hierarchy, filter production vs. test/partial files, jump directly to symbols (`Ctrl/Cmd+K`), and inspect verified source lines.
- **UI Access:** Left pane (`#pane-left`), Right pane (`#pane-right`), `#quick-open-modal`.
- **Backend & Safety:** `GET /api/v1/projects/{id}/tree` and `GET /api/v1/projects/{id}/source`. `SourceReader` (`ingest/source_reader.py`) verifies `hash_bytes(raw) == file_rec.content_hash` before slicing byte ranges, raising `SourceIntegrityError` if files changed on disk.
- **Source Files:** `src/repolens/ui/static/app.js` (`renderFileTree`, `openSource`, `openQuickOpen`), `src/repolens/ingest/source_reader.py`.

#### 3. Explore Workspace (Overview, Architecture, Dependency Graph, Cards)
- **Purpose:** Give immediate structural visibility from project level down to single lines.
- **UI Access:** Explore Hub (`#tab-explore-hub`) → `Overview` (`#tab-overview`), `Architecture` (`#tab-arch`), `Graph` (`#tab-graph`), `Cards` (`#tab-cards`).
- **Backend & Algorithms:**
  - `Architecture` (`learn/architecture.py`): Infers architectural layers (`infer_layers`), detects tech stack (`detect_technology_profile`), traces request flows (`trace_request_flows`), finds circular dependencies via Tarjan's SCC (`_tarjan_scc`), and renders interactive SVG + Mermaid diagrams (`layers`, `flow`, `classes`, `cycles`, `er`).
  - `Graph` (`GET /neighbourhood`, `graph.js`): 1–3 hop BFS neighbourhood around a selected symbol with edge status/kind filters and pan/zoom lightbox.
  - `Cards` (`comprehend/cards.py`): Generates 5-level cards (`project`, `module`, `file`, `function`, `line`) with `EXTRACTED_FACT` and `STATIC_INFERENCE` labels.

#### 4. Ask & Search (Deterministic Q&A + Hybrid Code Search)
- **Purpose:** Answer natural-language codebase questions without hallucination and search functions using lexical, graph, or hybrid retrieval.
- **UI Access:** Understand → `Ask` (`#tab-ask`) and `Search` (`#tab-search-rag`).
- **Backend & Algorithms:**
  - `Ask` (`POST /ask`): `ask/router.py:route_question` matches 10 priority-ordered regex intents (`OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `FLOW`, `EXPLAIN`, `DEFINE`, `CONCEPT`). `ask/answer.py:answer_question` resolves symbols, runs `run_system_query` (e.g. `B4`), builds O17 evidence bundles (`evidence/builder.py`), and uses `ask/explainer.py` (Python `ast` / Tree-sitter) to narrate control flow. Zero LLMs. Optional `POST /ask/synthesize` calls local Ollama (`ask/ollama_client.py`) only when explicitly triggered and not `--offline`.
  - `Search` (`POST /search/hybrid`): `ask/hybrid_rag.py:hybrid_search` fuses `B0`, `B2`, `B3`, and optional `B5` using Reciprocal Rank Fusion (`rrf_k = 40.0`). Also supports running individual `B0`, `B2`, `B3`, `B4`, `B4a` modes and comparing them (`POST /retrieval/evaluate`).

#### 5. Repo Docs (Wiki Explorer & Docs Generator)
- **Purpose:** Generate browsable multi-page documentation, offline HTML wikis, Backstage TechDocs, and targeted Markdown docs (`readme`, `module`, `file_block`, `diff_commit`, `overview`).
- **UI Access:** Understand → `Wiki` (`#tab-wiki`) and `Docs Generator` (`#tab-docs`), plus Export Modal.
- **Backend:** `comprehend/wiki.py` (generates hierarchical/dependency-ordered Markdown pages + zero-CDN HTML viewer + `.repolens-techdocs` bundle) and `comprehend/docs_studio.py` (`POST /docs/generate`). `GET /diff` marks stale wiki pages when working-tree files change.

#### 6. Impact & Health/Security Analysis
- **Purpose:** Identify fragile files, trace k-hop blast radius of a symbol/file change, evaluate git diff impact, and detect static security/maintainability findings.
- **UI Access:** Analyze → `Impact` (`#tab-impact`) and `Health & Security` (`#tab-improve`).
- **Backend:** `learn/impact.py` (blast-radius BFS + fragility ranking), `learn/diff_stale.py` (`git diff` + doc staleness), `learn/rules/engine.py` (YAML rule packs in `learn/data/rules/` exporting JSON, Markdown, and SARIF 2.1.0).

#### 7. Developer Learning Studio (Guided Path, Lessons, Quiz, Interview, System Design)
- **Purpose:** Turn any indexed repository into an interactive learning curriculum grounded in the repo's actual code.
- **UI Access:** Learn → `Guided Path` (`#tab-learn`), `Lessons & Read` (`#tab-read`), `Practice Quiz` (`#tab-practice`), `Interview` (`#tab-interview`), `System Design` (`#tab-design`).
- **Backend & Algorithms:**
  - `Guided Path`: Ranks non-test functions by entry-point status, layer, PageRank hub score, and LOC (max 25 steps, ~20 LOC/min).
  - `Lessons`: Predict-first mode + 11-section symbol lessons + side-effect detection (`learn/data/side_effects.yaml`).
  - `Quiz`: 12 deterministic "predict-then-reveal" generators (`learn/quiz/engine.py`) with Leitner box spaced repetition persisted in `learn/store.py` (`LEARN_SCHEMA_VERSION = 2`).
  - `Interview`: 2-min / 5-min walkthroughs, premise-filtered questions (`learn/data/interview/questions.yaml`), and `explain-back` self-check.
  - `System Design`: Regex/dependency detection of 9 architectural building blocks (`caching`, `queues`, `rate_limiting`, `auth`, `persistence`, `retries`, `pagination`, `observability`, `concurrency`), 10x/100x scale-it drills, and 70 Markdown concept notes (`learn/data/concepts/`).

---

## PART 3: AIML ALGORITHMS AND MODELS USED

RepoLens carefully separates **deterministic IR/graph algorithms**, **pretrained dense inference models**, and **supervised learning-to-rank models**.

| Name | Category | Status in RepoLens | Where Implemented |
|---|---|---|---|
| **Exact / Substring / Regex Matching (`B0`)** | Information Retrieval | **Implemented & Operational** | `src/repolens/retrieve/bm25.py` (`score_b0_exact`) |
| **BM25 (`B1`)** | Probabilistic Lexical IR | **Implemented & Operational** | `src/repolens/retrieve/bm25.py` (`score_b1_bm25`) |
| **BM25F (`B2`)** | Fielded Lexical IR | **Implemented & Operational** | `src/repolens/retrieve/bm25.py` (`score_b2_bm25f`) |
| **TF-IDF Cosine (`L5`)** | Vector Space Lexical IR | **Implemented as Feature** (not standalone `B*` system) | `src/repolens/features/lexical.py` (`_compute_tfidf_cosines`) |
| **1-Hop Graph Neighbor Boost (`B3`)** | Graph-Augmented IR | **Implemented & Operational** | `src/repolens/retrieve/systems.py` (`score_b3_1hop`) |
| **Personalized PageRank (`B4`, `G12`)** | Graph Centrality / Random Walk | **Implemented & Operational** | `src/repolens/retrieve/systems.py` (`score_b4_ppr`, `pagerank`) |
| **Aider-Style File-Level PPR (`B4a`)** | File-Graph Centrality | **Implemented & Operational** | `src/repolens/retrieve/systems.py` (`score_b4a_aider_file_ppr`) |
| **Dense Vector Retrieval (`B5`)** | Neural Semantic Retrieval (Pretrained Inference) | **Implemented & Optional** (`repolens[dense]`) | `src/repolens/retrieve/dense.py` (`DenseIndex`) |
| **Reciprocal Rank Fusion (RRF)** | Rank Aggregation / Hybrid IR | **Implemented & Operational** (in `ask/hybrid_rag.py`) | `src/repolens/ask/hybrid_rag.py` (`hybrid_search`) |
| **Logistic Regression (`lr`)** | Supervised Linear Ranker | **Implemented** (untrained on final human labels) | `src/repolens/rank/learners.py` |
| **LightGBM GBDT (`lgbm_gbdt`)** | Supervised Gradient Boosted Trees | **Implemented** (untrained on final human labels) | `src/repolens/rank/learners.py` |
| **LightGBM LambdaMART (`lgbm_ranker`)** | Learning-to-Rank (Listwise/Pairwise) | **Implemented** (untrained on final human labels) | `src/repolens/rank/learners.py` |
| **LightGBM Regressor (`lgbm_reg`)** | Diagnostic Regression Ranker (`X1`) | **Implemented** (diagnostic only) | `src/repolens/rank/learners.py` |
| **TreeSHAP / Linear Attribution** | Explainable AI (XAI) | **Implemented** (O17 `ml_attribution`) | `src/repolens/rank/learners.py` (`explain_contributions`) |
| **C3 Linearization & CHA** | Static Program Analysis / Graph | **Implemented & Operational** | `src/repolens/resolve/symbol_table.py` (`compute_mro`, `lookup_cha_methods`) |
| **Tarjan's Strongly Connected Components** | Graph Cycle Detection | **Implemented & Operational** | `src/repolens/comprehend/cards.py` (`_tarjan_scc`) |
| **Levenshtein + Token Jaccard (`L8`)** | Fuzzy String Matching | **Implemented as Feature** | `src/repolens/features/lexical.py` (`_name_fuzzy_score`) |
| **Porter Stemmer** | NLP Token Normalization | **Implemented & Operational** | `src/repolens/retrieve/tokenizer.py` (`porter_stem`) |
| **Leitner Box Spaced Repetition** | Adaptive Learning Scheduling | **Implemented & Operational** | `src/repolens/learn/quiz/engine.py` |
| **Local Ollama LLM** | Generative LLM (Strict Opt-In) | **Optional External Client** (never in core loop) | `src/repolens/ask/ollama_client.py` |

### Deep-Dive on Key Algorithms

1. **Code Tokenizer & Porter Stemmer (`retrieve/tokenizer.py`)**
   - Splits `camelCase`, `PascalCase`, `snake_case`, `kebab-case`, acronyms, and digits (`_SUBTOKEN_RE`, `split_code_identifier`), removes English/language/query stopwords (`stoplists.json`), applies pure-Python Porter stemming (`porter_stem`, steps 1a–5b), and preserves exact compound identifiers via `__exact_<ident>` tokens.
2. **BM25 (`B1`) & BM25F (`B2`) (`retrieve/bm25.py`)**
   - `B1` flattens each function into a single bag of tokens; `B2` preserves 4 weighted fields: `identifier` ($3.0$), `docstring` ($2.0$), `filepath` ($1.5$), and `body` ($1.0$).
   - **Why selected:** Field weighting ensures a query matching a function's *name* outranks an incidental mention inside a 200-line function body, while retaining fast sub-millisecond P50 latency (`0.216 ms` median across 990 queries).
3. **1-Hop Graph Boost (`B3`) & Personalized PageRank (`B4`, `B4a`) (`retrieve/systems.py`)**
   - Lexical search misses functions whose names don't share query words (e.g., helper functions called by a matching entry point). `B3` propagates top-100 normalized `B2` scores across 1-hop typed edges (`CALLS=1.0`, `INHERITS=0.8`, `IMPLEMENTS=0.8`, `IMPORTS=0.5`, `REFERENCES=0.4`, `TESTS=0.2`).
   - `B4` runs a multi-hop Personalized PageRank random walk ($\alpha = 0.85$, 40 iterations, `tol = 1e-7`) seeded on the top-20 `B2` functions. `B4a` implements an Aider-style file-level PPR baseline projected onto functions.
4. **Dense Vector Retrieval (`B5`, `retrieve/dense.py`)**
   - Uses pretrained `intfloat/e5-small-v2` (33.4M parameters, `max_seq_length = 256`, CPU, `HF_HUB_OFFLINE=1` by default) selected over `all-MiniLM-L6-v2` and `bge-small-en-v1.5` on 484 dev docstring proxy queries (`MRR@10 = 0.6838`).
   - **Limitation:** General-purpose English/text encoder rather than a code-native encoder (code-specific `<150M` models failed compatibility/licensing checks per `docs/EVAL_PROTOCOL.md` §10.4).
5. **Supervised Ranking (`rank/learners.py`, `rank/cv.py`)**
   - Reranks the top-300 candidate pool (`retrieve/pool.py`: union of top-100 `B2`, top-100 `B0`, optional top-50 `B5`, expanded by `k_hop=2` BFS) using 41 frozen label-free features (`FROZEN_FEATURES`, `FEATURE_VERSION = "1.0.2"`): Lexical (`L1–L8`), Code-Field (`C1–C12`), Typed-Graph (`G1–G14`), and Repo-Context (`R1–R7`), plus optional Dense (`D`) or File-PPR (`F`).
   - Uses repo-grouped nested 5×4 cross-validation (`run_nested_cv`) to select between `lr`, `lgbm_gbdt`, and `lgbm_ranker` without repository data leakage (`assert_repo_disjoint`).
   - **Current status:** Fully implemented and verified on synthetic plumbing controls, **not yet trained on real human QA labels** (`bench/labels/final.jsonl` is pending).

---

## PART 4: MATHEMATICAL FORMULAS

### 1. BM25 (`B1`) — `src/repolens/retrieve/bm25.py`
**Formula:**
$$\text{IDF}(t) = \ln\left(\frac{N - df(t) + 0.5}{df(t) + 0.5} + 1\right)$$
$$w_q(t) = \begin{cases} 1 + \ln(1 + qtf(t) - 1) & \text{if } qtf(t) > 1 \\ 1 & \text{otherwise} \end{cases}$$
$$\text{BM25}(q, d) = \sum_{t \in q} \text{IDF}(t) \cdot w_q(t) \cdot \frac{tf(t, d) \cdot (k_1 + 1)}{tf(t, d) + k_1 \cdot \left(1 - b + b \cdot \frac{|d|}{\text{avgdl}}\right)}$$

- **Variables:** $N$ = total indexed functions; $df(t)$ = functions containing term $t$; $tf(t, d)$ = frequency of $t$ in function $d$; $qtf(t)$ = frequency in query; $|d|$ = token length of $d$; $\text{avgdl}$ = mean document length; $k_1 = 1.2$ (term-frequency saturation); $b = 0.75$ (length normalization strength).
- **Intuition:** Prevents a long function repeating a keyword 50 times from dominating, and penalizes overly long functions relative to the repository average.
- **Numerical Example:** Suppose $N = 100$, $df(t) = 10$, $tf(t, d) = 3$, $qtf(t) = 1$, $|d| = 120$, $\text{avgdl} = 100$, $k_1 = 1.2$, $b = 0.75$.
  - $\text{IDF}(t) = \ln(\frac{100 - 10 + 0.5}{10 + 0.5} + 1) = \ln(8.619 + 1) \approx 2.264$.
  - Length norm: $1 - 0.75 + 0.75 \cdot (120/100) = 1.15$.
  - TF factor: $\frac{3 \cdot 2.2}{3 + 1.2 \cdot 1.15} = \frac{6.6}{4.38} \approx 1.507$.
  - Term score $= 2.264 \cdot 1 \cdot 1.507 \approx 3.412$.

### 2. BM25F (`B2`) — `src/repolens/retrieve/bm25.py`
**Formula:**
$$\widetilde{tf}(t, d) = \sum_{f \in \mathcal{F}} w_f \cdot \frac{tf_f(t, d)}{1 - b_f + b_f \cdot \frac{|d_f|}{\text{avgdl}_f}}$$
$$\text{BM25F}(q, d) = \sum_{t \in q} \text{IDF}_{\text{union}}(t) \cdot w_q(t) \cdot \frac{\widetilde{tf}(t, d)}{k_1 + \widetilde{tf}(t, d)}$$

- **Variables:** $\mathcal{F} = \{\text{identifier}, \text{docstring}, \text{filepath}, \text{body}\}$ with default weights $w_{\text{identifier}}=3.0$, $w_{\text{docstring}}=2.0$, $w_{\text{filepath}}=1.5$, $w_{\text{body}}=1.0$; $b_f = 0.75$ per field; $k_1 = 1.2$; $\text{IDF}_{\text{union}}(t)$ uses union document frequency across all fields.
- **Intuition:** Saturates *after* combining weighted field frequencies, so matching in `identifier` ($3\times$) and `docstring` ($2\times$) reinforces relevance without letting any single field explode linearly.
- **Numerical Example:** If term $t$ appears once in `identifier` ($|d_{\text{id}}| = \text{avgdl}_{\text{id}}$) and twice in `body` ($|d_{\text{body}}| = \text{avgdl}_{\text{body}}$): $\widetilde{tf} = 3.0(1/1) + 1.0(2/1) = 5.0$. With $k_1=1.2$ and $\text{IDF}=2.264$: $\text{score} = 2.264 \cdot \frac{5.0}{1.2 + 5.0} \approx 1.826$.

### 3. TF-IDF Cosine (`L5`) — `src/repolens/features/lexical.py`
**Formula:**
$$\text{tfidf}(t, d) = \left(1 + \ln(tf(t, d))\right) \cdot \left(\ln\left(\frac{N + 1}{df(t) + 1}\right) + 1\right)$$
$$\text{sim}_{\text{tfidf}}(q, d) = \frac{\mathbf{v}_q \cdot \mathbf{v}_d}{\|\mathbf{v}_q\|_2 \|\mathbf{v}_d\|_2}$$

- **Intuition:** Sublinear TF scaling ($1 + \ln tf$) + smooth IDF + L2 length normalization measures angular similarity between query and function bag-of-words. Used as feature `L5` in `FROZEN_FEATURES`.

### 4. Dense Cosine Similarity (`B5`) — `src/repolens/retrieve/dense.py`
**Formula:**
$$\text{score}_{\text{dense}}(q, d) = \max\left(0, \; \hat{\mathbf{e}}_q^\top \hat{\mathbf{e}}_d\right), \quad \hat{\mathbf{e}} = \frac{\mathbf{e}}{\|\mathbf{e}\|_2}$$

- **Intuition:** Dot product of L2-normalized 384-d `e5-small-v2` embeddings equals cosine similarity in $[-1, 1]$ (clamped at $0$).

### 5. 1-Hop Graph Neighbor Boost (`B3`) — `src/repolens/retrieve/systems.py`
**Formula:**
$$s_{\text{B3}}(u) = \hat{s}_{\text{B2}}(u) + \lambda \cdot \frac{\sum_{v \in \mathcal{N}_{\text{seeds}}(u)} w(u, v) \cdot \hat{s}_{\text{B2}}(v)}{\sum_{v \in \mathcal{N}_{\text{seeds}}(u)} w(u, v)}$$

- **Variables:** $\hat{s}_{\text{B2}}(u) = s_{\text{B2}}(u) / \max_x s_{\text{B2}}(x)$ (top-100 seeds); $\lambda = 0.25$; edge weights $w$: `CALLS=1.0`, `INHERITS=0.8`, `IMPLEMENTS=0.8`, `IMPORTS=0.5`, `REFERENCES=0.4`, `TESTS=0.2`.
- **Numerical Example:** Function $u$ has $\hat{s}_{\text{B2}}(u) = 0.20$, and is called by seed $v_1$ ($\hat{s}_{\text{B2}}=0.90, w=1.0$) and tested by $v_2$ ($\hat{s}_{\text{B2}}=0.40, w=0.2$). Boost $= \frac{1.0(0.90) + 0.2(0.40)}{1.0 + 0.2} = \frac{0.98}{1.2} = 0.8167$. $s_{\text{B3}}(u) = 0.20 + 0.25(0.8167) = 0.404$.

### 6. Personalized PageRank (`B4`, `B4a`, `G12`) — `src/repolens/retrieve/systems.py`
**Formula:**
$$\mathbf{p}^{(t+1)} = \alpha \, \mathbf{W}^\top \mathbf{p}^{(t)} + (1 - \alpha) \, \mathbf{v}_{\text{seed}}, \quad \mathbf{v}_{\text{seed}}[i] = \frac{\hat{s}_{\text{B2}}(i)}{\sum_{j \in S_k} \hat{s}_{\text{B2}}(j)}$$
$$s_{\text{B4}}(u) = (1 - \beta) \, \hat{s}_{\text{B2}}(u) + \beta \, \frac{p^*(u)}{\max_x p^*(x)}$$

- **Variables:** $\alpha = 0.85$ (damping factor); $k_{\text{seed}} = 20$ top `B2` seeds; $\mathbf{W}$ = row-normalized typed adjacency matrix; `max_iter = 40`, `tol = 1e-7`; $\beta = 0.35$.
- **Intuition:** A random surfer follows typed call/import/inheritance edges with probability $0.85$ and teleports back to the top-20 query-relevant `B2` seed functions with probability $0.15$. Nodes structurally central to the query neighborhood accumulate high stationary mass $p^*(u)$.

### 7. Reciprocal Rank Fusion (RRF) — `src/repolens/ask/hybrid_rag.py`
**Formula:**
$$\text{RRF}(d) = \sum_{m \in \{\text{B0}, \text{B2}, \text{B3}, \text{B5}\}} \frac{w_m}{k_{\text{rrf}} + \text{rank}_m(d)}$$

- **Variables:** $k_{\text{rrf}} = 40.0$; weights $w_{\text{B0}} = 1.35$, $w_{\text{B2}} = 1.0$, $w_{\text{B3}} = 1.15$, $w_{\text{B5}} = 1.1$.
- **Numerical Example:** If doc $d$ ranks #1 in `B0`, #3 in `B2`, #2 in `B3`, and is absent in `B5`:
  $\text{RRF}(d) = \frac{1.35}{41} + \frac{1.0}{43} + \frac{1.15}{42} = 0.03293 + 0.02326 + 0.02738 = 0.08357$.

### 8. Supervised Ranking: Logistic Regression (`lr`) & LambdaMART (`lgbm_ranker`) — `src/repolens/rank/learners.py`
- **Logistic Regression (`lr`):** Standardizes features inside each fold ($z_j = (x_j - \mu_j)/\sigma_j$) and predicts $P(y=1 \mid \mathbf{z}) = \sigma(\mathbf{w}^\top \mathbf{z} + b_0) = \frac{1}{1 + e^{-(\mathbf{w}^\top \mathbf{z} + b_0)}}$, with per-feature attribution $a_j = z_j w_j$.
- **LambdaMART (`lgbm_ranker`):** Minimizes listwise NDCG-weighted pairwise cross-entropy (`objective="lambdarank"`, `label_gain=[0, 1, 3]`, `lambdarank_truncation_level=20`) by training an ensemble of $T$ regression trees $F(\mathbf{x}) = \sum_{t=1}^T f_t(\mathbf{x})$, using TreeSHAP (`pred_contrib=True`) for feature attributions.

### 9. Cyclomatic Complexity — `src/repolens/metrics/complexity.py`
**Formula:**
$$M = 1 + \sum_{c \in \mathcal{D}} \text{count}(c)$$
where $\mathcal{D}$ is the language-specific set of decision points in `metrics/decision_points.yaml` (branch nodes like `if`/`for`/`while`/`case` excluding `default:`, ternary operators, comprehension `if` clauses, and boolean operators `and`/`or`/`&&`/`||`, excluding nested lambdas).

### 10. Evaluation Metrics — `src/repolens/eval/retrieval/metrics.py` & `eval/metrics.py` & `exp/stats.py`
- **Precision@K** (`precision_5`): $P@K = \frac{1}{K} \sum_{r=1}^{\min(K, |\text{ranked}|)} \mathbb{I}[\text{rel}_r \ge 1]$.
- **Recall@K** (`recall_10`, `recall_20`): $R@K = \frac{|\text{ranked}[:K] \cap \text{Rel}|}{|\text{Rel}|}$.
- **F1-Score** (`precision_recall_f1`): $F_1 = \frac{2 P R}{P + R}$.
- **Mean Reciprocal Rank (`mrr_at_k`)**: $\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_q}$ (where $\text{rank}_q$ is the 1-based rank of the first hit with $\text{rel} \ge \text{min\_rel}$, or $0$ if none).
- **NDCG@K (`ndcg_at_k`, $K=10$)**:
  $$\text{DCG}@K = \sum_{r=1}^{\min(K, |\text{ranked}|)} \frac{2^{\text{rel}_r} - 1}{\log_2(r + 1)}, \quad \text{NDCG}@K = \frac{\text{DCG}@K}{\text{IDCG}@K}$$
  - *Numerical Example:* Ranked relevance grades $[2, 0, 1]$ vs ideal $[2, 1, 0]$:
    $\text{DCG}@3 = \frac{2^2-1}{\log_2 2} + 0 + \frac{2^1-1}{\log_2 4} = 3 + 0 + 0.5 = 3.5$.
    $\text{IDCG}@3 = \frac{3}{1} + \frac{1}{\log_2 3} = 3 + 0.6309 = 3.6309$.
    $\text{NDCG}@3 = 3.5 / 3.6309 \approx 0.964$.
- **Cohen's Kappa (`cohens_kappa`)**: $\kappa = \frac{p_o - p_e}{1 - p_e}$ (inter-auditor agreement in `audit/score.py`).
- **Spearman Rank Correlation (`spearman_rank_corr`)**: Pearson correlation on tie-averaged ranks (used for complexity agreement and edge-dropout PageRank stability).
- **Minimum Detectable Effect (`compute_mde_power`)**: $\text{DEFF} = 1 + (q - 1)\cdot\text{ICC}$, $n_{\text{eff}} = \frac{K \cdot q}{\text{DEFF}}$, $\text{MDE} = (z_{1-\alpha/2} + z_{\text{power}}) \cdot \frac{\sigma_\Delta}{\sqrt{n_{\text{eff}}}}$.

---

## PART 5: SYSTEM ARCHITECTURE

### 5.1 Architectural Layers

1. **Frontend Architecture (`src/repolens/ui/static/`):**
   - Multi-page entry: `website.html` (`/` product landing), `index.html` (`/app` Studio SPA), `docs.html` (`/docs` static documentation hub).
   - Vanilla JS modular SPA (`app.js`, `graph.js`, `learn.js`, `studio.js`, `theme.js`) using design tokens (`tokens.css`). No external CDN scripts or fonts.
   - Communicates exclusively with local FastAPI `/api/v1/*` endpoints, sending `X-RepoLens-CSRF` on state-changing requests.
2. **Backend Architecture (`src/repolens/ui/server.py`):**
   - FastAPI + Uvicorn wrapped in `SecurityMiddleware` (Host header validation, Origin/Referer CSRF protection, sliding-window rate limiting on `/api/v1/intake/*`, CSP `no-referrer`, optional `--allow-remote` token).
   - `ProjectStore` (`ui/storage.py`) persists metadata in `projects.json`; `IndexJobManager` (`ui/jobs.py`) runs asynchronous indexing threads.
3. **Ingestion, Parsing & Storage (`pipeline.py`, `ingest/`, `adapters/`, `resolve/`, `store/`):**
   - `discover_codebase` walks files deterministically (`os.scandir`, `.gitignore`, binary check, SHA-256 hash).
   - `AdapterRegistry` runs 7 Tree-sitter grammars (`ProcessPoolExecutor` when `>= 300` files, `AUTO_PARALLEL_MIN_FILES = 300`) with incremental `ParseCache` (`cache.db`).
   - `build_graph` constructs `GraphIR`, `NativeResolutionProvider` resolves imports/inheritance/calls/tests, `compute_function_metrics_for_graph` computes complexity, and `SQLiteStore` writes atomically to `repolens.db` (`SCHEMA_VERSION = 3`, WAL mode).
4. **Search, Ranking, Evidence & Learn Engines:**
   - `RetrievalIndex` (`retrieve/bm25.py`) + `FunctionGraphAdj` (`retrieve/systems.py`) + optional `DenseIndex` (`retrieve/dense.py`).
   - `extract_query_candidate_features` (`features/extractor.py`) + `TrainedRanker` (`rank/learners.py`).
   - `build_evidence_bundle` (`evidence/builder.py`), `answer_question` (`ask/answer.py`), `build_project_card` (`comprehend/cards.py`), and `LearnStore` (`learn/store.py`).

### 5.2 Mermaid Diagrams

#### Diagram 1: High-Level System Architecture
```mermaid
flowchart TB
    User["Developer / Student / Evaluator"] -->|"HTTP (localhost)"| UI["Frontend SPA (index.html, app.js, graph.js, learn.js, studio.js)"]
    User -->|"CLI"| CLI["Typer CLI (src/repolens/cli.py)"]
    UI -->|"REST /api/v1/* + CSRF"| API["FastAPI Server + SecurityMiddleware (ui/server.py)"]
    CLI --> Pipe["Indexing Pipeline (pipeline.py)"]
    API --> Jobs["IndexJobManager (ui/jobs.py)"] --> Pipe
    Pipe --> DB[("SQLite Knowledge Graph\nrepolens.db (WAL, v3)")]
    API --> Ret["Retrieval & Ranking\n(B0-B5, RRF, B6-B8)"]
    API --> Ev["Evidence & Comprehend\n(O17 Bundles, Cards, Wiki)"]
    API --> Ask["Deterministic Q&A\n(ask/router.py, explainer.py)"]
    API --> Learn["Learning Studio\n(Paths, Quiz, Interview, Design)"]
    Ret --> DB
    Ev --> DB
    Ask --> DB
    Learn --> DB
    Ask -.->|"Opt-in only (not --offline)"| Ollama["Local Ollama LLM (127.0.0.1:11434)"]
```
*Plain-language explanation:* Users interact either via the browser Studio UI or the CLI. Both drive the offline indexing pipeline to build `repolens.db`. Once indexed, all four intelligence engines (Retrieval/Ranking, Evidence/Comprehend, Deterministic Q&A, and Learning Studio) query `repolens.db` locally. An external local Ollama LLM is only contacted if the user explicitly clicks synthesis in non-offline mode.

#### Diagram 2: Repository Ingestion & Graph Construction Pipeline
```mermaid
flowchart LR
    Src["Input: Local Folder / ZIP / Demo"] --> Disc["discover_codebase()\n(.gitignore, binary, SHA-256)"]
    Disc --> Cache{"ParseCache Hit?\n(cache.db)"}
    Cache -->|"Yes"| Facts["Cached ExtractedFacts"]
    Cache -->|"No"| TS["Tree-sitter Adapters\n(Py, JS, TS, Java, Go, C, C++)"]
    TS --> Facts
    Facts --> Build["build_graph()\nNodes + Raw Edges"]
    Build --> Res["NativeResolutionProvider\n(Imports, MRO/CHA, Calls, Tests)"]
    Res --> Met["compute_function_metrics()\n(Cyclomatic, Nesting, LOC)"]
    Met --> Store["SQLiteStore.save_graph()\n+ compute_graph_hash()"]
```
*Plain-language explanation:* Files are discovered deterministically, checked against `ParseCache`, parsed with Tree-sitter into symbols and raw calls, linked into a `GraphIR` knowledge graph, resolved across imports and class hierarchies, enriched with complexity metrics, and saved atomically to SQLite with a cryptographic `graph_hash`.

#### Diagram 3: Search and Retrieval Pipeline
```mermaid
flowchart LR
    Q["User Query"] --> Tok["tokenize_code_text()\n(Camel/Snake split, Stopwords, Porter)"]
    Tok --> B0["B0 Exact / Regex"]
    Tok --> B2["B2 BM25F\n(id=3.0, doc=2.0, path=1.5, body=1.0)"]
    B2 -->|"Top-100 Seeds"| B3["B3 1-Hop Graph Boost"]
    B2 -->|"Top-20 Seeds"| B4["B4 Personalized PageRank\n(alpha=0.85, beta=0.35)"]
    Q -.->|"Optional [dense]"| B5["B5 Dense Cosine\n(e5-small-v2)"]
    B0 & B2 & B3 & B5 --> RRF["Hybrid RRF Fusion (k=40)\nor Candidate Pool (<=300)"]
```
*Plain-language explanation:* A query is tokenized for code identifiers and scored by exact matching (`B0`) and fielded `BM25F` (`B2`). Top `B2` matches seed 1-hop graph boosting (`B3`) and Personalized PageRank (`B4`). In Hybrid Search, `B0`, `B2`, `B3`, and optional `B5` embeddings are combined via Reciprocal Rank Fusion.

#### Diagram 4: Supervised Ranking Pipeline (`B6`–`B8`)
```mermaid
flowchart LR
    Pool["Candidate Pool (<=300)\nB2 + B0 + Dense + 2-Hop BFS"] --> Feat["Feature Extractor\n41 Frozen Features (v1.0.2)\nL(8) + C(12) + G(14) + R(7)"]
    Feat --> Norm["Per-Query Min-Max\nNormalization (norm_*)"]
    Norm --> Model["TrainedRanker\n(LR / LGBM GBDT / LambdaMART)"]
    Model --> Tail["Rerank Pool +\nAppend B2 Tail"]
    Model --> XAI["TreeSHAP / Linear\nAttributions (ml_attribution)"]
```
*Plain-language explanation:* Up to 300 candidate functions are converted into 41 lexical, code-metric, graph-structural, and repo-context features. A trained ranker scores and reranks the pool (falling back to `B2` for unpooled items) and outputs feature attributions for explainability.

#### Diagram 5: Optional AI Integration Boundary
```mermaid
flowchart TB
    Req["User Question in Ask Tab"] --> Router["ask/router.py (Regex Rules)\nZero LLMs"]
    Router --> Ans["ask/answer.py + evidence/builder.py\nEXTRACTED_FACT + STATIC_INFERENCE"]
    Ans --> Out["Deterministic Answer Shown Immediately"]
    Out -->|"User clicks 'Synthesize'\nAND NOT --offline"| Opt["ask/ollama_client.py\nPOST 127.0.0.1:11434"]
    Opt --> Polish["Optional Natural-Language Summary"]
```
*Plain-language explanation:* Core Q&A is 100% deterministic and completes without any LLM. Only when a user explicitly requests synthesis (and `--offline` is not set) does RepoLens send the already-retrieved static context to a local Ollama instance.

#### Diagram 6: User Interaction Workflow in Studio UI
```mermaid
flowchart LR
    Home["/ (Website)"] --> App["/app (Landing Intake)"]
    App -->|"Demo / Upload / Local"| Prog["#view-progress\n(Background Job Poll)"]
    Prog -->|"ready"| WS["#view-workspace"]
    WS --> Exp["Explore\n(Overview, Arch, Graph, Cards)"]
    WS --> Und["Understand\n(Ask, Search, Wiki, Docs)"]
    WS --> Ana["Analyze\n(Impact, Health & Security)"]
    WS --> Lrn["Learn\n(Path, Lessons, Quiz, Interview, Design)"]
```
*Plain-language explanation:* Users launch from the landing page, select or upload a codebase, watch the background indexing stages finish, and enter the four-pillar Intelligence Workspace (`Explore`, `Understand`, `Analyze`, `Learn`).

---

## PART 6: DATASETS, TEST SETS AND EXPERIMENTS

### 6.1 Dataset Inventory

| Dataset | Location | Size & Composition | Purpose |
|---|---|---|---|
| **Primary 42-Repo Corpus** | `corpus/manifest.lock.json` | 42 pinned GitHub repos across 7 languages (`c`, `cpp`, `go`, `java`, `javascript`, `python`, `typescript`) | Indexing, parsing, resolution, complexity, and retrieval evaluation |
| **30-Repo Stratified Benchmark** | `bench/benchmark_repos.json`, `bench/splits.json` | 22 `TRAINVAL` repos (5-fold CV) + 8 locked `TEST` repos (`splits_sha256: b58b897e...`) | Main retrieval & learned ranking benchmark (`RQ-B`) |
| **Weak-Only Corpus Split** | `bench/splits.json` | 12 repos (`attrs`, `chalk`, `cjson`, `commander`, `date-fns`, `fastapi`, `gin`, `koa`, `nlohmann-json`, `picocli`, `sds`, `zod`) | Weak supervision & diagnostic experiments (`X5`) |
| **Human Benchmark Questions** | `bench/questions/*.yaml` | **30 empty stub files** (`questions: []`, 0 human questions); `bench/labels/final.jsonl` **does not exist** | Intended for final human-annotated `RQ-B` evaluation (pending) |
| **Weak Supervision Dataset** | `bench/weak/weak_queries.jsonl`, `summary.json` | **2,392 pairs** across 31 non-test repos (`1,605` train, `787` weak_only; `1,204` test_to_target, `1,103` docstring_proxy, `85` commit_to_func) | Auxiliary weak-label ranking experiments (`X5`) & dense proxy checks |
| **SWE-bench Verified (Secondary)** | `bench/secondary/swebench_verified_raw.jsonl`, `swebench_e9_350kloc.jsonl` | 500 Python instances (12 repos); 425 instances `<=350 KLOC` (11 repos) | External transfer audit (`E9`); local clones not present (`audit_only_clones_not_present`) |

### 6.2 Training, Validation, Test & Evaluation Methodology

- **Strict Test-Set Lock:** The 8 `TEST` repos (`libuv`, `spdlog`, `cobra`, `javapoet`, `axios`, `rich`, `typer`, `ky`) are guarded by `guard_test_split(..., final=False)`. `bench/test_access.log` (164 bytes) confirms zero final test evaluations have been run.
- **Does RepoLens train ML models?**
  - **Code implemented:** Yes (`src/repolens/rank/learners.py`, `rank/cv.py` with 5×4 repo-grouped nested CV).
  - **Currently trained on real human labels?** **No.** Because `bench/labels/final.jsonl` is pending (`preconditions_status.json`: `ready_for_final: false`), all Phase 4 ML runs to date are **DEV/SYNTHETIC plumbing runs** (`12` synthetic queries across `6` repos; `40` synthetic planted/null/shuffled queries).
- **Pretrained Models:** `intfloat/e5-small-v2` (33.4M params) is used **inference-only** (no fine-tuning), selected on 484 `TRAIN` docstring-first-sentence proxy queries (`MRR@10 = 0.6838`).
- **Offline vs. Online Evaluation:** All evaluations are **offline** and deterministic (`seed = 20260101`).

---

## PART 7: MODELS AND TECHNOLOGIES USED

| Component | Name | Type | Local/External | Operational Status |
|---|---|---|---|---|
| **Dense Encoder** | `intfloat/e5-small-v2` (33.4M) | Pretrained Transformer Embedding Model | Local (offline `HF_HUB_OFFLINE=1`) | Optional (`repolens[dense]`), operational |
| **Dense Candidates Tested** | `all-MiniLM-L6-v2` (22.7M), `bge-small-en-v1.5` (33.4M) | Pretrained Embedding Models | Local | Evaluated in Phase 3 selection |
| **Supervised Rankers** | `LogisticRegression`, `LGBMClassifier`, `LGBMRanker`, `LGBMRegressor` | Supervised ML / LTR Models | Local (`scikit-learn`, `lightgbm`) | Implemented; awaiting human labels |
| **Optional Generative LLM** | Local Ollama (`127.0.0.1:11434`) | External Local LLM | Local service (opt-in) | Operational if Ollama running; off in `--offline` |
| **AST / Parsing** | `tree-sitter` + 7 language grammars + Python `ast` | Static Parsing Libraries | Local (bundled) | Core, always operational |
| **Storage** | SQLite 3 (WAL mode, `SCHEMA_VERSION = 3`) + `ParseCache` | Embedded Relational DB | Local | Core, always operational |
| **Backend Web** | `FastAPI` + `Uvicorn` + `jsonschema` + `Typer` + `pathspec` | Python Frameworks/Libs | Local | Core, always operational |
| **Frontend UI** | Vanilla HTML5, CSS3 (`tokens.css`), ES6+ JS (`app.js`, `graph.js`, `learn.js`, `studio.js`) | Zero-CDN Browser SPA | Local | Core, always operational |
| **Eval Baselines** | `ripgrep`, `ctags`, `lizard`, `radon`, `pycg`, `scipy`, `networkx` | Benchmarking Tools/Libs | Local | Used in Phase 1–3 benchmarks |

---

## PART 8: NOVELTY AND DIFFERENTIATION

### 8.1 Critical Separation of Contributions
- **Demonstrated Novelty (Verified in Code & Phase 1–3 Results):**
  1. **Zero-LLM, Epistemically Typed Evidence Bundles (`O17`):** Every retrieval hit can emit a JSON-Schema-validated bundle separating `EXTRACTED_FACT`, `STATIC_INFERENCE`, and `ML_PREDICTION` with bounded call/import paths (`max_hops=3`).
  2. **Deterministic Polyglot Graph + Leakage-Free Feature Schema:** 7-language Tree-sitter + Tier-2 resolution unified into a reproducible `graph_hash`, paired with 41 strictly isolated label-free features (`FEATURE_VERSION = "1.0.2"`).
  3. **Blind Dual-Auditor Evidence Verification (`O18` / `audit/`):** Built-in stratified sampling and offline HTML dual-auditor pack to measure edge precision and statement validity.
- **Engineering Integration:** Combining static analysis, multi-tier retrieval (`B0`–`B5`, `B6`–`B8`), documentation wiki/TechDocs, blast-radius impact, SARIF rules, and an interactive learning studio (`learn/`) in one local FastAPI app.
- **Potential Contribution (Pending Human Labels):** Testing whether typed-graph features (`G1–G14`) in `B7`/`B8` significantly outperform lexical/repo-context baselines (`B6`) on human-annotated polyglot QA (`RQ-B`).
- **Common in Existing Systems:** BM25/BM25F retrieval, Personalized PageRank (also used in Aider's repo map), Cyclomatic Complexity, and Tree-sitter symbol tagging.

### 8.2 Comparison with Existing Approaches

| Capability | `ripgrep` / `ctags` | `PyCG` | Aider Repo-Map | LLM RAG / Copilot | **RepoLens** |
|---|---|---|---|---|---|
| **Polyglot (7+ Languages)** | Yes (text/regex) | Python only | Yes (Tree-sitter) | Yes | **Yes (7 Tier-1 + Tier-0)** |
| **Typed Call/Import/Inherit Graph** | No | Call graph only | File-level ref graph | No (unstructured) | **Yes (7 edge kinds, SQLite)** |
| **100% Offline & Zero LLM** | Yes | Yes | Needs LLM for Q&A | No (Cloud/GPU LLM) | **Yes (core loop zero-LLM)** |
| **Verifiable Fact vs Inference Labels** | No | No | No | No (hallucination risk) | **Yes (O17 Schema)** |
| **Hybrid Lexical + Graph + LTR** | Lexical only | No | File PPR only | Dense + LLM | **Yes (B0–B5 + B6–B8 + RRF)** |
| **Impact, Wiki, & Learning Studio** | No | No | No | Partial chat | **Yes (Built-in)** |

---

## PART 9: RESEARCH PAPER EXPLANATION

### 9.1 Paper Structure (`paper/main.tex`)
Title: *"RepoLens: Deterministic Offline Polyglot Code Knowledge Graphs, Structural Retrieval, and Verifiable Evidence Bundles"* (`paper/main.tex`).
- **Research Problem & Gap (`01_introduction.tex`, `02_related_work.tex`):** Existing code search tools either lack structural dependency awareness or rely on opaque LLMs that hallucinate and cannot run offline. Existing call-graph tools (like PyCG) are single-language and slow.
- **Methodology (`03_architecture.tex`, `05_retrieval_and_features.tex`):** Polyglot Tree-sitter + Tier-2 static resolution → SQLite `GraphIR` → `B0`–`B5` retrieval + 41-feature LTR (`B6`–`B8`) → O17 Evidence Bundles + O18 E8 Audit.
- **Corpus & Evaluation (`04_corpus_and_benchmark.tex`, `06`–`08`):** 42 pinned repos (30 stratified: 22 `TRAINVAL`, 8 `TEST`; 12 `weak_only`). Metrics: NDCG@10, MRR@10, Recall@K, Precision@5, Spearman $\rho$, F1, Cohen's $\kappa$, two-stage cluster bootstrap + Holm-Bonferroni correction.

### 9.2 Paper Claims vs. Actual Codebase (Honest Discrepancies)
1. **Pending Human Evaluation:** `paper/generated/numbers.tex` has **71 verified macros** and **10 `\RLpending{pending human evaluation}` macros** (`\RLGoldCallsPrec`, `\RLFinalBtwoNdcg`, `\RLFinalBsixNdcg`, `\RLFinalBsevenNdcg`, `\RLFinalHoneDelta`, `\RLFinalHonePval`, `\RLEeightEdgePrec`, `\RLEeightPathValid`, `\RLEeightUnsupRate`, `\RLEeightKappa`). All `RQ-B` and `E8` final numbers are honestly marked pending.
2. **Stale Feature Version/Hash in Docs/Slides:** `docs/EXPERIMENTS.md:41` references `1.0.0` and `paper/OUTLINE_SLIDES.md:10` references `1.0.1` (`58a3ada6e322a016`), whereas actual code (`features/schema.py`) and `numbers.tex` use **`1.0.2`** (`81860d5e8db45b9e`).
3. **Dense Model Substitution:** `e5-small-v2` (general text) is used instead of a code-native `<150M` model due to compatibility/licensing constraints (`docs/EVAL_PROTOCOL.md` §10.4).
4. **C++ Resolution Marked Experimental:** C++ fixture pass rate is `83.8%` (`31/37 < 85%`) and `spdlog` clean parse rate is `0.1899` (`D-5-13`).
5. **Tooling/Build Caveats (`results/audit/FINAL_SCORECARD.md`):** `paper/refs.bib` has `TODO-VERIFY` entries (`paper/REFS_TODO.md`), `mypy --strict src` has 166 errors (150 in `learn/` + 14 missing optional-extra stubs), and `pdflatex`/Docker/Playwright were unverified on the Windows host.

---

## PART 10: PERFORMANCE AND EVALUATION

> **Strict Separation:** Subsection **10.1** reports **real measured results** from Phases 1–3 (`results/phase2/FINDINGS.md`, `results/phase3/FINDINGS.md`, `results/phase4/dev/task0_phase5_closeout.json`, `paper/generated/numbers.tex`). Subsection **10.2** reports **DEV/SYNTHETIC plumbing runs** and **pending** metrics.

### 10.1 Measured Results (Real Corpus Runs)

1. **Indexing Speed, Memory & Storage (42 Pinned Repos):**
   - Median total wall time: **`2,291.23 ms`** (Phase-1 median: `1,356.21 ms`; p95 wall: `29,448.06 ms`).
   - Median throughput: **`7.597 KLOC/s`**.
   - Median peak RSS memory: **`83.38 MB`** (max: `318.15 MB`).
   - Median SQLite DB size: **`12.68 MB`** (`402.56 KB/KLOC`).
   - **Baseline wall-time comparison:** `ripgrep` (`57.02 ms`, `6.94 MB`), `ctags` (`168.3 ms`, `7.76 MB`), `radon` (`667.16 ms`, `36.2 MB`), `tree_sitter_tags` (`742.67 ms`, `34.86 MB`), `lizard` (`1,066.14 ms`, `31.03 MB`), `aider_style` (`1,204.55 ms`), `pycg` (`24,292.07 ms`, `70.26 MB`).
2. **Symbol Extraction Parity:**
   - vs `python_ast_oracle`: `18,181 / 18,181` (**`100.0%`**)
   - vs `tree_sitter_tags`: `83,495 / 88,257` (**`94.6%`**)
   - vs `ripgrep`: `35,878 / 40,684` (**`88.2%`**)
   - vs `ctags`: `74,732 / 101,113` (**`73.9%`**)
3. **Cyclomatic Complexity Agreement:**
   - Overall vs `lizard` ($n=75,917$): Spearman $\rho = \mathbf{0.880295}$, exact match `90.9%`, MAD `0.3066` (By language: C `0.972`, Go `0.948`, Python `0.948`, C++ `0.907`, JS `0.889`, TS `0.846`, Java `0.769`).
   - Overall vs `radon` ($n=11,827$): Spearman $\rho = \mathbf{0.425162}$, exact `48.5%`, MAD `1.2598`.
4. **Call-Graph Micro-Benchmark (PyCG Comparison):**
   - `native` (RepoLens): Precision = **`1.000`**, Recall = **`0.867`**, F1 = **`0.929`** (`0.928571`).
   - `pycg`: Precision = `0.846`, Recall = `0.733`, F1 = `0.786` (`0.785714`).
   - `naive_name`: Precision = `1.000`, Recall = `0.600`, F1 = `0.750`.
5. **Static Call & Import Resolution Rates & Semantic Fixtures:**
   - Call resolution %: C `41.02%`, Python `36.68%`, Go `33.49%`, Java `22.34%`, JS `21.30%`, TS `18.53%`, C++ `18.49%`.
   - Semantic fixture pass rates (`resolver_fixture_rates.json`, threshold `85%`): TS `100.0%` (27/27), JS `97.1%` (34/35), Python `94.4%` (34/36), C `91.2%` (31/34), Go `88.9%` (32/36), Java `85.2%` (23/27), C++ `83.8%` (31/37, `experimental`).
6. **Incremental Caching & Edge-Dropout Robustness:**
   - 20-commit incremental runs (`all_graph_hashes_identical: true`): `click` `1.086x`, `chi` `0.988x`, `doctest` `1.149x`.
   - PageRank stability under random edge dropout (42 repos): 10% drop $\rho = \mathbf{0.988}$, 25% drop $\rho = \mathbf{0.963}$, 50% drop $\rho = \mathbf{0.922}$.
7. **Retrieval Latency (22 TRAINVAL Repos, 990 Queries):**
   - `B0`: P50 `5.961 ms` (P95 `33.451`), `B1`: P50 `0.191 ms` (`1.76`), `B2`: P50 `0.216 ms` (`1.891`), `B3`: P50 `0.418 ms` (`3.11`), `B4`: P50 `28.211 ms` (`360.245`), `B4a`: P50 `10.66 ms` (`68.53`), `ripgrep_cli` ($n=22$): P50 `176.825 ms` (`568.69`).
8. **Dense Model Proxy Selection (484 Dev Docstring Queries):**
   - `all-MiniLM-L6-v2`: MRR@10 `0.6074`; `bge-small-en-v1.5`: `0.6393`; **`e5-small-v2`**: **`0.6838`** (selected).

### 10.2 DEV / Synthetic Plumbing & Pending Metrics
- **Statistical Power Calibration (`simulate_stats.json`, 120 sims, 22 repos × 8 queries, ICC=0.10, SD=0.18):** Null rejection `0.025` (cluster bootstrap) vs `0.075` (Wilcoxon); planted `+0.08` power `0.9583`; baseline MDE = **`0.057` NDCG@10** (`0.057239`).
- **Synthetic Controls (`synthetic_controls.json`, NON-SCIENTIFIC):** `null` (`B6=0.4403`, `B7=0.4227`), `label_shuffled` (`B6=0.4211`, `B7=0.4356`), `planted` (`B6=0.3821`, `B7=0.8984`).
- **Pending Final Evaluation:** `NDCG@10`, `MRR@10`, `Recall@K`, `Precision@5` on real human QA labels (`bench/labels/final.jsonl`) and `E8` audit metrics (`edge_precision`, `path_validity_rate`, `unsupported_statement_rate`, `cohens_kappa`) are **pending human annotation**.

---

## PART 11: DEMONSTRATION GUIDE

### 11.1 Step-by-Step Live Demonstration Script

1. **Launch RepoLens UI:**
   - Run `uv run repolens ui` (or `uv run repolens ui --offline` for strict offline mode, or `uv run repolens demo`).
   - Open `http://127.0.0.1:8000` (Website) → click **Open Studio** (or go to `/app`).
2. **Load a Repository:**
   - Click **Try Demo Repo** (`#btn-try-demo`) or select a local folder in `#card-local` (`POST /api/v1/intake/local/open`).
   - *Explain to teacher:* Watch `#view-progress` progress through `scanning → parsing → resolving → building_search_index → ready` using Tree-sitter and SQLite WAL with zero code execution.
3. **Explore Files, Symbols & Source Inspector:**
   - In `#pane-left`, filter files (`prod` / `tests`), click a source file to inspect it in `#pane-right`, and press `Ctrl/Cmd+K` (`#quick-open-modal`) to jump to a symbol.
   - *Explain:* `SourceReader` verifies SHA-256 `content_hash` before rendering source lines.
4. **Explore Overview, Architecture & Dependency Graph:**
   - Open **Explore → Overview** (`#tab-overview`) to show language/tier counts and hubs.
   - Open **Explore → Architecture** (`#tab-arch`) to show inferred layers and SVG dependency/cycle diagrams (`_tarjan_scc`).
   - Open **Explore → Graph** (`#tab-graph`), pick a symbol, and adjust hop depth (`1–3`) and edge status filters (`RESOLVED`, `AMBIGUOUS`).
5. **Intelligent Code Search (`Understand → Search`):**
   - Enter a query (e.g., `"authorize request"` or `"parse"`), run `B2` (BM25F), `B4` (Personalized PageRank), and `hybrid` (RRF `k=40`). Click **Compare Modes** (`POST /retrieval/evaluate`) to show side-by-side results.
6. **Ask & Search (`Understand → Ask`):**
   - Ask `"What calls <symbol>?"` or `"Explain <function>"`.
   - *Explain:* `ask/router.py` routes via deterministic regex rules (zero LLMs), `ask/answer.py` queries the graph, and `evidence/builder.py` attaches `EXTRACTED_FACT` vs `STATIC_INFERENCE` statements.
7. **Repository Documentation (`Understand → Wiki` & `Docs Generator`):**
   - Browse auto-generated module/file docs in **Wiki** (`#tab-wiki`) and generate a targeted README/diff doc in **Docs Generator** (`#tab-docs`).
8. **Code Impact & Health/Security (`Analyze → Impact` & `Health & Security`):**
   - In **Impact** (`#tab-impact`), inspect fragile files and trace a symbol's k-hop blast radius. In **Health & Security** (`#tab-improve`), filter findings and show SARIF 2.1.0 export.
9. **Learning Studio (`Learn`):**
   - Show **Guided Path** (`#tab-learn`, PageRank-ordered steps), **Lessons** (`#tab-read`, predict-first mode), **Practice Quiz** (`#tab-practice`, Leitner boxes), **Interview** (`#tab-interview`), and **System Design** (`#tab-design`).
10. **CLI Retrieval & Evidence Proof (Terminal):**
    - Run `uv run repolens retrieve query --db .repolens/repolens.db --query "handle" --system B4 --evidence md` to show the O17 evidence bundle in the terminal.

### 11.2 Suggested 5–10 Minute Presentation Flow
- **0:00–1:30:** Problem, Motivation & Zero-LLM/Offline Philosophy (Slides + Website `/`).
- **1:30–3:30:** Architecture & Indexing Demo (Load Demo/Local repo → show `repolens.db` knowledge graph & Architecture/Graph tabs).
- **3:30–6:00:** Retrieval, Ranking & Evidence Demo (Search `B2` vs `B4` vs `Hybrid`, Ask Q&A with `EXTRACTED_FACT` / `STATIC_INFERENCE`).
- **6:00–7:30:** Practical Engineering & Learning Features (Impact Blast Radius, Wiki, Quiz/System Design).
- **7:30–9:00:** Benchmarks, Honest Evaluation Status (Phase 1–3 real metrics vs locked `TEST` split) & Conclusion.

---

## PART 12: LIMITATIONS AND FUTURE SCOPE

### 12.1 Actual Limitations Observed in Code & Experiments
1. **Pending Human Labels (`RQ-B` & `E8`):** `bench/questions/*.yaml` are empty stubs and `bench/labels/final.jsonl` does not exist; thus `B6`–`B8` learned rankers have not yet been evaluated on real human QA labels (`ready_for_final: false`).
2. **GitHub Intake UI Card Omitted:** Backend endpoints (`/api/v1/intake/github/*`) and `app.js` handlers exist, but `#card-github` is omitted from `src/repolens/ui/static/index.html`.
3. **C++ Static Resolution (`experimental`):** C++ fixture pass rate is `83.8%` (`31/37 < 85%`) and `spdlog` clean parse rate is `0.1899` due to heavy macros and templates.
4. **Dynamic Language Constructs:** Static analysis cannot resolve runtime `getattr`/`importlib`, `eval`/`exec`, reflection, or Spring/DI wiring (explicitly tagged `EdgeStatus.DYNAMIC` or `UNRESOLVED`).
5. **General-Text Dense Encoder:** `B5` uses `intfloat/e5-small-v2` rather than a code-native `<150M` model due to compatibility/licensing constraints (`docs/EVAL_PROTOCOL.md` §10.4).
6. **Type-Checking & Build Gaps:** `mypy --strict src` reports 166 errors (150 in `learn/` + 14 missing optional-extra stubs), and `paper/refs.bib` has `TODO-VERIFY` entries.

### 12.2 Realistic Future Improvements
1. Complete human QA annotation (`bench/labels/final.jsonl`) and dual-auditor `E8` scoring, then unlock `repolens exp final-test --final` on the 8 held-out `TEST` repos.
2. Re-enable `#card-github` in `index.html` and add Playwright browser E2E verification.
3. Improve C++ template/macro resolution and expand Tree-sitter support to Rust, Ruby, or C#.
4. Evaluate a locally hosted code-native embedding model (e.g., CodeBERT/UniXcoder family) under offline constraints.
5. Resolve `mypy --strict` errors in `src/repolens/learn/` and finalize `paper/refs.bib` citations.

---

## PART 13: TEACHER VIVA QUESTIONS AND ANSWERS (65 Questions)

### A. Basic Project Understanding
1. **What is RepoLens in one sentence?**
   RepoLens is a deterministic, fully offline polyglot static code analysis, retrieval, and evidence-backed comprehension engine that compiles any codebase into a typed SQLite knowledge graph without executing target code or requiring LLMs.
2. **What languages does RepoLens support?**
   Seven Tier-1 languages via bundled Tree-sitter grammars—Python, JavaScript, TypeScript, Java, Go, C, and C++—plus Tier-0 file metadata/LOC for any text file.
3. **Does RepoLens execute the repository it analyzes?**
   No. It never imports, compiles, or runs target code or test suites; all analysis is purely static.
4. **What is stored inside `repolens.db`?**
   `snapshots`, `files`, `nodes` (`repository`, `directory`, `file`, `module`, `class`, `function`, `external`), `edges` (`contains`, `imports`, `calls`, `inherits`, `implements`, `references`, `tests`), `edge_resolutions`, `function_metrics`, `diagnostics`, `run_reports`, `retrieval_caches`, `edge_views`, and `feature_runs` (`SCHEMA_VERSION = 3`).
5. **What does "deterministic by construction" mean here?**
   Identical repository inputs and options produce identical sorted `nodes`/`edges`, identical `graph_hash` (64-char SHA-256), identical rankings, and identical evidence bundles.

### B. Problem Statement & Motivation
6. **What problem does RepoLens solve that `grep` or `ripgrep` cannot?**
   `ripgrep` only matches text strings; it has no knowledge of symbol boundaries, call graphs, inheritance, import resolution, or structural centrality.
7. **Why avoid cloud LLMs in the core analysis loop?**
   Cloud LLMs leak proprietary code off-machine, require internet/GPU, produce non-reproducible outputs, and can hallucinate non-existent call paths.
8. **Why is static analysis preferred over dynamic call-graph tools like PyCG?**
   Dynamic or heavy pointer-analysis tools are often single-language and slow (e.g., PyCG median `24,292 ms` vs RepoLens `2,291 ms` on the 42-repo corpus) and fail when a project cannot be built or executed.
9. **Who are the target users?**
   Software engineers onboarding onto unfamiliar repos, reviewers assessing blast radius, students learning architecture/code reading, and researchers studying structural code retrieval.
10. **What if a user actually wants natural-language LLM prose?**
    RepoLens provides an explicit, opt-in local Ollama client (`ask/ollama_client.py` at `127.0.0.1:11434`) that polishes already-retrieved static facts, and is completely disabled under `--offline`.

### C. Novelty & Differentiation
11. **What is the main novelty of RepoLens?**
    Unifying polyglot Tree-sitter + Tier-2 static resolution into a deterministic SQLite knowledge graph that powers **O17 schema-validated evidence bundles** separating `EXTRACTED_FACT`, `STATIC_INFERENCE`, and `ML_PREDICTION`, paired with an **O18 blind dual-auditor framework**.
12. **How is RepoLens different from Aider's repo map?**
    Aider uses file-level PageRank (`B4a`) to build prompt context for an external LLM. RepoLens builds a *function-level* typed knowledge graph with 7 edge kinds, runs without an LLM, and generates verifiable path-based evidence bundles.
13. **How is RepoLens different from Sourcegraph or ctags?**
    `ctags` extracts symbol definitions without call/inheritance resolution or learned ranking; RepoLens resolves intra-repo calls/imports/MRO, computes complexity, ranks with BM25F + PPR + LTR, and includes an interactive Learning Studio.
14. **Did you invent BM25F or Personalized PageRank?**
    No—those are established IR/graph algorithms. Our contribution is their deterministic integration over a typed polyglot code graph, our 41-feature schema (`FEATURE_VERSION = "1.0.2"`), and epistemic evidence provenance.
15. **What is `O17` and why does it matter?**
    `O17` (`src/repolens/evidence/`) is our JSON-Schema-validated Evidence Engine (`schema.json` v1.0.0) ensuring every search/Q&A result is backed by bounded graph paths (`max_hops=3`) and explicit fact/inference labels.

### D. Algorithms & AIML Concepts
16. **Why did you choose BM25F (`B2`) instead of standard BM25 (`B1`)?**
    In source code, a match in a function's `identifier` ($w=3.0$) or `docstring` ($w=2.0$) is far more indicative of relevance than an accidental token inside a long `body` ($w=1.0$). BM25F weights fields *before* non-linear saturation.
17. **Why not use only semantic/dense search (`B5`)?**
    Dense embeddings (`e5-small-v2`) struggle with exact symbol names, camelCase/snake_case identifiers, and rare API tokens, and require heavy `torch`/`sentence-transformers` dependencies. Lexical `B0`/`B2` handles exact identifiers in `< 0.25 ms`.
18. **Why is hybrid retrieval useful?**
    Lexical search (`B0`, `B2`) catches exact identifiers; graph propagation (`B3`, `B4`) discovers structurally connected helpers that lack query keywords; dense search (`B5`) bridges vocabulary mismatches. Combining them via RRF or LTR improves recall and robustness.
19. **What is the role of Personalized PageRank (`B4`)?**
    It takes the top-20 `B2` lexical matches as a personalization seed vector and performs a random walk ($\alpha=0.85$) over typed edges (`CALLS`, `INHERITS`, `IMPLEMENTS`, `IMPORTS`, `REFERENCES`, `TESTS`), surfacing central callers/callees in the query's neighborhood.
20. **What is the difference between `B3` and `B4`?**
    `B3` only propagates scores to immediate **1-hop** neighbors of the top-100 `B2` seeds, whereas `B4` (PPR) propagates across **multi-hop** paths iteratively until convergence (`tol = 1e-7`, `max_iter = 40`).
21. **What is the difference between `B4` and `B4a`?**
    `B4` runs PPR on the **function-level** typed graph; `B4a` runs Aider-style PPR on the **file-level** graph and projects file scores down to functions.
22. **How does `tokenize_code_text` handle code identifiers?**
    It splits `camelCase`, `PascalCase`, `snake_case`, and `kebab-case`, removes English and language-specific stopwords (`stoplists.json`), applies Porter stemming, and emits `__exact_<ident>` tokens to preserve exact compound matches.
23. **How does RepoLens resolve inheritance calls in Python vs Java/Go?**
    `SymbolTable.compute_mro` uses **C3 linearization** for Python (with cycle-safe DFS fallback) and declaration-order DFS + Class Hierarchy Analysis (CHA) for other languages, plus Go structural `IMPLEMENTS` matching `(name, param_count)` with 1-level embedded struct promotion.
24. **How does `ask/router.py` classify user questions without an LLM?**
    It uses priority-ordered deterministic regex rules in `ask/rules.yaml` across 10 intents (`OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `FLOW`, `EXPLAIN`, `DEFINE`, `CONCEPT`).
25. **How does `learn/quiz/engine.py` schedule quiz questions?**
    It uses 12 deterministic "predict-then-reveal" generators over `PARSED` files and `RESOLVED` edges, ordered by **Leitner box** spaced repetition persisted in `learn/store.py`.

### E. Mathematical Formulas
26. **Explain $k_1$ and $b$ in BM25.**
    $k_1 = 1.2$ controls term-frequency saturation (higher $k_1$ lets repeated terms contribute more); $b = 0.75$ controls document-length normalization ($b=1$ fully normalizes by $|d|/\text{avgdl}$, $b=0$ disables it).
27. **Why does BM25F sum weighted field TFs *before* applying $\frac{\widetilde{tf}}{k_1 + \widetilde{tf}}$?**
    If you applied saturation per field and then summed, a term appearing once in all 4 fields would bypass saturation. Summing weighted normalized TFs into $\widetilde{tf}$ first preserves proper saturation.
28. **What does $\alpha = 0.85$ mean in Personalized PageRank?**
    With probability $0.85$, the random walker follows an outgoing typed edge; with probability $1 - \alpha = 0.15$, it teleports back to the top-20 `B2` seed functions.
29. **How is Reciprocal Rank Fusion (RRF) computed in `hybrid_rag.py`?**
    $\text{RRF}(d) = \sum_m \frac{w_m}{40.0 + \text{rank}_m(d)}$ across `B0` ($1.35$), `B2` ($1.0$), `B3` ($1.15$), and optional `B5` ($1.1$).
30. **How does RepoLens compute Cyclomatic Complexity?**
    $M = 1 + \sum \text{decision\_points}$ using Tree-sitter AST nodes defined in `metrics/decision_points.yaml` (excluding `default:` cases, optional chaining `?.`, and nested lambdas).
31. **How is NDCG@10 calculated and why use it over Precision@10?**
    $\text{NDCG}@10 = \text{DCG}@10 / \text{IDCG}@10$ with gain $2^{\text{rel}} - 1$ and discount $\log_2(r + 1)$. Unlike Precision@10, it rewards graded relevance (`0/1/2`) and penalizes relevant results appearing lower in the top 10.
32. **What is the difference between MRR and NDCG?**
    MRR only looks at the rank of the *first* relevant result ($1/r_{\text{first}}$), whereas NDCG evaluates the *entire* top-$K$ ordering with graded relevance.

### F. Models & Embeddings
33. **Did you train your own LLM or embedding model?**
    No. Core RepoLens uses zero LLMs. For optional dense retrieval (`B5`), it runs inference only using the pretrained `intfloat/e5-small-v2` (33.4M params) model offline.
34. **Why was `e5-small-v2` chosen over `all-MiniLM-L6-v2` and `bge-small-en-v1.5`?**
    In our Phase 3 dev proxy evaluation (484 docstring-first-sentence queries), `e5-small-v2` achieved the highest `MRR@10 = 0.6838` (vs `0.6393` for `bge-small-en-v1.5` and `0.6074` for `all-MiniLM-L6-v2`).
35. **What supervised ML models are implemented in `rank/learners.py`?**
    `LogisticRegression` (`lr`, with inside-fold `StandardScaler`), `LGBMClassifier` (`lgbm_gbdt`), `LGBMRanker` (`lgbm_ranker` LambdaMART), and diagnostic `LGBMRegressor` (`lgbm_reg`).
36. **How do you explain ML ranking decisions to the user?**
    `TrainedRanker.explain_contributions` computes exact linear contributions ($z_j w_j$) for `lr` and TreeSHAP values (`pred_contrib=True`) for LightGBM, stored in O17 `ml_attribution`.

### G. Datasets & Test Sets
37. **What dataset is RepoLens evaluated on?**
    42 pinned open-source GitHub repositories across 7 languages: 30 in the stratified benchmark (22 `TRAINVAL` in 5 CV folds + 8 locked `TEST` repos) and 12 `weak_only` repos, plus 2,392 weak-supervision query pairs and a 425-instance SWE-bench Verified audit.
38. **Why are 8 repositories locked in `bench/splits.json`?**
    To prevent overfitting and data leakage during development. `guard_test_split` blocks access to `TEST` repos unless `--final` is explicitly passed after preconditions are met.
39. **Have you trained and evaluated `B6`–`B8` on real human labels yet?**
    No. `bench/questions/*.yaml` are currently empty stubs and `bench/labels/final.jsonl` is pending human annotation. All Phase 4 ML runs so far are synthetic plumbing/control checks.
40. **How do you prevent repository leakage during cross-validation?**
    `run_nested_cv` groups folds strictly by repository and runs `assert_repo_disjoint` so functions from the same repo never appear in both train and validation folds.

### H. Research Paper & Methodology
41. **What are the two main research questions (`RQ-A` and `RQ-B`)?**
    `RQ-A` (Phases 1–2) evaluates static analysis coverage, speed, memory, symbol parity, complexity agreement, and resolution accuracy. `RQ-B` (Phases 3–4) evaluates whether typed-graph features improve code retrieval over lexical/repo-context baselines.
42. **What is the E8 Evidence-Validity Audit (`audit/`)?**
    A blind dual-auditor protocol (`repolens audit sample|pack|score`) that samples `TRAINVAL` evidence bundles, strips labels, and measures `edge_precision`, `path_validity_rate`, `unsupported_statement_rate`, and inter-auditor Cohen's $\kappa$.
43. **Why use a two-stage cluster bootstrap instead of a standard t-test?**
    Queries within the same repository are correlated (ICC $\approx 0.10$). Standard t-tests ignore intra-repo clustering and inflate Type-I error; two-stage cluster bootstrap resamples repos first, then queries within repos.
44. **What is Holm-Bonferroni correction and why use it?**
    A step-down multiple-hypothesis p-value adjustment ($\tilde{p}_{(i)} = \max_{j \le i} \min(1, (m-j)p_{(j)})$) that controls the family-wise error rate when testing multiple retrieval comparisons simultaneously.

### I. System Architecture
45. **How does RepoLens achieve fast incremental re-indexing?**
    `ParseCache` (`cache.db`) keys parsed `ExtractedFacts` by `(repo_rel_path, content_hash, extractor_name, extractor_version, query_hash, schema_version)`, skipping Tree-sitter re-parsing for unchanged files.
46. **When does RepoLens use multiprocessing during parsing?**
    `pipeline.py` uses `ProcessPoolExecutor` (up to 4 workers) only when `parse_file_count >= 300` (`AUTO_PARALLEL_MIN_FILES = 300`), because below 300 files Windows process spawn overhead exceeds parse gains.
47. **How does `SQLiteStore` ensure fast concurrent reads and safe writes?**
    It enables SQLite `WAL` mode (`journal_mode=WAL`), `foreign_keys=ON`, `temp_store=MEMORY`, 64 MB cache (`cache_size=-64000`), and atomic transaction saves.
48. **How is the local FastAPI UI secured against malicious requests?**
    `SecurityMiddleware` enforces Host header validation, Origin/Referer + `X-RepoLens-CSRF` checks, sliding-window rate limiting on `/api/v1/intake/*`, `no-referrer` CSP, `SecretRedactor`, and ZIP path-traversal validation (`validate_rel_archive_path`).

### J. Implementation & Coding
49. **How does RepoLens handle C/C++ preprocessor macros that break Tree-sitter?**
    `c_cpp_adapter.py:neutralise_macros_preserve_offsets` replaces known macro wrappers (`CJSON_PUBLIC(...)`, `__declspec(...)`, `DOCTEST_*`) with equal-length ASCII spaces if re-parsing reduces syntax errors, preserving exact byte offsets.
50. **How does `SourceReader` guarantee that displayed code matches the indexed graph?**
    It recomputes `hash_bytes(raw)` and verifies equality with `file_rec.content_hash` before slicing `[start_byte:end_byte]`, raising `SourceIntegrityError` on mismatch.
51. **What are the 4 feature groups in `FROZEN_FEATURES` (v1.0.2)?**
    Lexical (`L1–L8`), Code-Field (`C1–C12`), Typed-Graph (`G1–G14`, strictly isolated from `loc`/`cyclomatic`/`file_path`), and Repo-Context (`R1–R7`)—41 features total, hashed to `81860d5e8db45b9e`.
52. **Why are `G1–G14` isolated from `loc`, `cyclomatic`, and `file_path`?**
    So that ablation `B7` (`L+C+R+G`) vs `B6` (`L+C+R`) cleanly measures the true marginal value of *typed graph structure* without confounding from file paths or function size.
53. **How are `edge_id`s kept stable across resolution passes?**
    `make_edge_id` hashes `(src, kind, call_site_file_id, start_line, start_col, target_name, ordinal)` and excludes `dst`, `status`, and `provenance`, so resolving an edge never invalidates its ID.

### K. Performance & Evaluation
54. **How fast is RepoLens indexing in practice?**
    Across 42 repos, median wall time is `2,291.23 ms` (`7.597 KLOC/s`), median peak RSS is `83.38 MB`, and median DB size is `12.68 MB` (`402.56 KB/KLOC`).
55. **How accurate is RepoLens's symbol extraction and complexity calculation?**
    Symbol parity is `100.0%` vs Python `ast` and `94.6%` vs `tree-sitter-tags`. Complexity Spearman correlation vs `lizard` is $\rho = 0.880$ overall ($n=75,917$).
56. **How did RepoLens compare to PyCG on the call-graph micro-benchmark?**
    RepoLens `native` achieved Precision `1.000`, Recall `0.867`, F1 `0.929` vs PyCG Precision `0.846`, Recall `0.733`, F1 `0.786`.
57. **What happens to PageRank when static edges are missing?**
    In our edge-dropout robustness test across 42 repos, even when 25% of non-`CONTAINS` edges are randomly dropped, PageRank maintains Spearman $\rho = 0.963$ (and $\rho = 0.922$ at 50% dropout).
58. **What is the query latency of `B2` vs `B4`?**
    Across 990 queries on 22 `TRAINVAL` repos, `B2` (BM25F) has P50 `0.216 ms` (P95 `1.891 ms`), while `B4` (PPR) has P50 `28.211 ms` (P95 `360.245 ms`)—both far faster than `ripgrep_cli` (`176.825 ms` P50).

### L. Demonstration & Practical Applications
59. **Can RepoLens export results for external tools?**
    Yes: `repolens export` outputs JSON or GraphML; Health & Security exports SARIF 2.1.0; Wiki exports offline HTML, Markdown, and Backstage TechDocs.
60. **What can a student learn from the Learn module?**
    Guided reading paths ranked by PageRank, predict-first line/function/file lessons, Leitner-box quizzes, role/level-filtered interview questions, and 9 architectural building-block drills.
61. **What happens if a user tries to open a repository with `--offline`?**
    `REPOLENS_OFFLINE=1` blocks all optional GitHub API calls and Ollama synthesis; all core indexing, search, Q&A, graph, and learning features continue working 100% locally.

### M. Limitations & Future Scope
62. **What happens when a repository is very large (e.g., >350 KLOC)?**
    Indexing time and memory grow with file/edge count (p95 wall time on the 42-repo corpus is `29.45 s`, max RSS `318.15 MB`), and `B4` PageRank P95 latency rises (`360 ms`). Very large monorepos may need sharded/incremental graph updates.
63. **Why is C++ resolution marked `experimental`?**
    Heavy preprocessor macros, header-only templates, and SFINAE caused C++ fixture pass rates to land at `83.8%` (below the `85%` Tier-1 threshold) and `spdlog` clean parse rate at `18.99%`.
64. **Why is the GitHub import card not visible in the UI?**
    While the backend FastAPI endpoints and `app.js` handlers are implemented, `#card-github` is currently omitted from `src/repolens/ui/static/index.html`.
65. **What is the immediate next step to complete the research evaluation?**
    Complete human relevance annotation (`bench/labels/final.jsonl`) and dual-auditor `E8` scoring on `TRAINVAL`, then run the gated `repolens exp final-test --final` on the 8 held-out `TEST` repositories.

---

## PART 14: QUICK REVISION SHEET

- **Project in 30 Seconds:** RepoLens is an offline, zero-LLM static code analysis and retrieval tool that turns any polyglot codebase (7 languages via Tree-sitter) into a SQLite knowledge graph, supporting BM25F + Personalized PageRank search, verifiable O17 evidence bundles (`EXTRACTED_FACT` vs `STATIC_INFERENCE`), impact analysis, and a developer learning studio.
- **Project in 1 Minute:** Developers waste time navigating unfamiliar repos, while cloud LLMs leak code and hallucinate call paths. RepoLens solves this deterministically: it parses Python, JS, TS, Java, Go, C, and C++ with Tree-sitter, resolves imports/calls/inheritance into a SQLite knowledge graph (`repolens.db`), computes cyclomatic complexity, and powers hybrid retrieval (`B0`–`B5`, RRF, and `B6`–`B8` LTR over 41 features). Every answer carries a schema-validated evidence bundle.
- **Project in 3 Minutes:** Cover (1) Problem & Zero-LLM/Zero-Execution philosophy, (2) Pipeline: `discover_codebase` → Tree-sitter + `ParseCache` → `NativeResolutionProvider` (MRO/CHA/imports) → `SQLiteStore` (`SCHEMA_VERSION=3`), (3) Retrieval & Ranking: `B0` Exact, `B1` BM25, `B2` BM25F, `B3` 1-Hop, `B4` PPR, `B5` `e5-small-v2`, `B6`–`B8` (`LR`/`LightGBM` over 41 features), (4) Evidence (`O17`) & Audit (`O18`), (5) Real Phase 1–3 metrics (`2.29 s` median index, `94.6%` symbol parity, `0.929` PyCG micro F1, `0.216 ms` B2 latency) vs pending human QA labels on the 8 locked `TEST` repos.

| Topic | What I Must Remember |
|---|---|
| **Problem** | Unfamiliar polyglot repos are hard to navigate; `grep` lacks graph structure, dynamic tools are slow, and LLMs hallucinate & leak code offline. |
| **Solution** | Deterministic offline Tree-sitter + Tier-2 static resolution → SQLite knowledge graph (`repolens.db`) + hybrid retrieval + O17 evidence + Studio UI. |
| **Novelty** | Zero-LLM epistemically typed O17 evidence bundles (`EXTRACTED_FACT` vs `STATIC_INFERENCE`), 41-feature leakage-free schema (`1.0.2`), and O18 blind E8 audit. |
| **Algorithms** | `B0` Exact/Regex, `B1` BM25, `B2` BM25F, `B3` 1-Hop Boost, `B4`/`B4a` Personalized PageRank, RRF (`k=40`), C3 MRO + CHA, Tarjan SCC, Cyclomatic Complexity. |
| **Models** | Pretrained offline `intfloat/e5-small-v2` (33.4M, inference-only); `LogisticRegression`, `LGBMClassifier`, `LGBMRanker` (implemented, awaiting human labels). |
| **Dataset** | 42 pinned GitHub repos (7 languages): 22 `TRAINVAL` (5 CV folds), 8 locked `TEST`, 12 `weak_only`; 2,392 weak pairs; 425 SWE-bench E9 instances. |
| **Formulas** | BM25/BM25F ($k_1=1.2, b=0.75$), PPR ($\alpha=0.85, \beta=0.35$), RRF ($k=40$), $M = 1 + \sum \text{decision\_points}$, NDCG@10, MRR@10, Cohen's $\kappa$. |
| **Evaluation** | Real: `2.29 s` median index, `83.4 MB` RSS, `100%` Py-AST / `94.6%` TS-tags parity, $\rho=0.880$ vs `lizard`, F1 `0.929` vs PyCG `0.786`, `0.216 ms` B2 P50. Pending: `RQ-B` & `E8` human labels. |
| **Contribution** | End-to-end deterministic polyglot graph + retrieval + verifiable evidence + learning platform, with strict scientific split hygiene. |

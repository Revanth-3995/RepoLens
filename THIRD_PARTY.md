# Third-Party Notices & Attributions

RepoLens runs completely offline at analysis, retrieval, evidence-generation, and UI serving time. Below is the complete inventory of third-party libraries, models, grammars, CLI baseline tools, and benchmark corpus repositories used across core and optional evaluation/UI components.

## 1. Core Python Dependencies (declared in `pyproject.toml`)

| Package | License | Role |
|---|---|---|
| `typer` | MIT | CLI command routing |
| `pyyaml` | MIT | YAML parsing (`manifest.yaml`, `decision_points.yaml`, `en.yaml`, questions) |
| `pathspec` | MPL-2.0 | `.gitignore` pattern matching during ingestion |
| `jsonschema` | MIT | JSON Schema draft 2020-12 validation of evidence bundles |
| `tree-sitter` (`>=0.24,<0.26`) | MIT | Offline native parser runtime (prebuilt bindings, no runtime downloads) |
| `tree-sitter-python` | MIT | Python CST grammar |
| `tree-sitter-javascript` | MIT | JavaScript / JSX CST grammar |
| `tree-sitter-typescript` | MIT | TypeScript / TSX CST grammar |
| `tree-sitter-java` | MIT | Java CST grammar |
| `tree-sitter-go` | MIT | Go CST grammar |
| `tree-sitter-c` | MIT | C CST grammar |
| `tree-sitter-cpp` | MIT | C++ CST grammar |

## 2. Optional Extras (`pyproject.toml`)

- **`[ui]`**: `fastapi` (MIT), `uvicorn` (BSD-3-Clause), `httpx` (BSD-3-Clause), `starlette` (BSD-3-Clause).
- **`[rank]`**: `scikit-learn` (BSD-3-Clause), `lightgbm` (MIT), `numpy` (BSD-3-Clause).
- **`[eval]`**: `psutil` (BSD-3-Clause), `networkx` (BSD-3-Clause), `matplotlib` (PSF-based), `scipy` (BSD-3-Clause), `lizard` (MIT), `radon` (MIT).
- **`[dense]`**: `torch` (BSD-3-Clause), `sentence-transformers` (Apache-2.0).
  - Pretrained dense retrieval baseline `B5`: `intfloat/e5-small-v2` (MIT License), fetched once with SHA-256 weight verification and run strictly locally (`local_files_only=True`).

## 3. Vendored UI Assets

- `src/repolens/ui/static/{tokens.css,theme.js,website.html,website.css,website.js,docs.html,index.html,style.css,app.js,learn.js,studio.js,graph.js}`: Authored directly in-repo with zero external CDNs or third-party JS bundles (`OWNERS TO DECIDE` project license).
- `src/repolens/ask/rules.yaml`: Deterministic regex/token question-routing rule table authored in-repo (zero ML/LLM). Optional click-triggered GitHub intake uses Python stdlib `urllib` and system `git`.
- `src/repolens/demo_repo/`: Original tiny Python/Go/JavaScript sample files (`SPDX-License-Identifier: OWNERS-TO-DECIDE`), zero external corpus code.

## 4. External Baseline CLI Tools (Evaluation Only)

- **Universal Ctags** (`v6.1.0`, GPL-2.0): symbol extraction baseline (`repolens eval`).
- **ripgrep** (`v16.0.0`, MIT / Unlicense): regex text baseline (`repolens eval`, `B0`).
- **PyCG** (`v0.0.8`, Apache-2.0, isolated `.eval_venvs/pycg` venv): Python call-graph baseline & optional provider.

## 5. Benchmark Corpus Repositories (Separate Upstreams)

RepoLens indexes open-source repositories pinned by exact git commit SHA in `corpus/manifest.yaml` and `corpus/manifest.lock.json` (`fetch.py`). Source code from those repositories is **not** distributed in RepoLens wheels, sdist, or release packages (`O22`: release artifacts include zero analyzed repo source code or raw code snippets). Refer to `corpus/manifest.yaml` for each upstream URL, pinned commit SHA, and repository license.

## 6. Reference Inspirations & Adapted Algorithms

- **CodeWiki** (`FSoft-AI4Code/CodeWiki`, MIT License, Copyright (c) 2025 FSoft-AI4Code): Mermaid flowchart label quoting (`src/repolens/learn/mermaid.py`), artifact-aware build/CI/container/manifest classification (`src/repolens/learn/artifacts.py`), hierarchical coalesced module discovery, topological dependency ordering, offline HTML Wiki viewer, Backstage TechDocs export, and in-app 3-column Wiki reader (`src/repolens/comprehend/wiki.py`, `src/repolens/ui/static/studio.js`), component-level GraphDiff & stale-page detection (`src/repolens/learn/diff_stale.py`), and SVG pan/zoom lightbox (`src/repolens/ui/static/graph.js`).
- **local-ai-generate-docs** (`handleryouth/local-ai-generate-docs`, ISC License): Fragile-files blast-radius ranking and git-diff change impact analysis concepts (`src/repolens/learn/impact.py`), and interactive Documentation Studio templates covering System README, 3-part File Documentation blocks, and Conventional Commit diff summaries (`src/repolens/comprehend/docs_studio.py`).
- **LocalRAG-Pro** (`ethicals7s/LocalRAG-Pro`, MIT License, Copyright (c) 2025 ethicals7s): Metadata-filtered Hybrid RRF retrieval inspection & ranker benchmarking (`src/repolens/ask/hybrid_rag.py`), SQLite persistent chat sessions & coreference follow-up resolution (`src/repolens/learn/store.py`, `src/repolens/ui/static/app.js`), Markdown/JSON session export, and disk-staleness detection (`src/repolens/learn/impact.py`).
- **LocalLLM** (`aswinfrancis91/LocalLLM`, architectural/workflow inspiration with independent original stdlib implementation): Local Ollama `/api/tags` discovery, operating-mode isolation, runtime inference parameter tuning (`temperature`, `num_ctx`, `max_tokens`), prompt persona presets, and streaming synthesis (`src/repolens/ask/ollama_client.py`, `src/repolens/ui/static/studio.js`).

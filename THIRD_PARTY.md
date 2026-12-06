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

- `src/repolens/ui/static/graph.js`, `app.js`, `style.css`, `index.html`: Authored directly in-repo with zero external CDNs or third-party JS bundles (`OWNERS TO DECIDE` project license).
- `src/repolens/demo_repo/`: Original tiny Python/Go/JavaScript sample files (`SPDX-License-Identifier: OWNERS-TO-DECIDE`), zero external corpus code.

## 4. External Baseline CLI Tools (Evaluation Only)

- **Universal Ctags** (`v6.1.0`, GPL-2.0): symbol extraction baseline (`repolens eval`).
- **ripgrep** (`v16.0.0`, MIT / Unlicense): regex text baseline (`repolens eval`, `B0`).
- **PyCG** (`v0.0.8`, Apache-2.0, isolated `.eval_venvs/pycg` venv): Python call-graph baseline & optional provider.

## 5. Benchmark Corpus Repositories (Separate Upstreams)

RepoLens indexes open-source repositories pinned by exact git commit SHA in `corpus/manifest.yaml` and `corpus/manifest.lock.json` (`fetch.py`). Source code from those repositories is **not** distributed in RepoLens wheels, sdist, or release packages (`O22`: release artifacts include zero analyzed repo source code or raw code snippets). Refer to `corpus/manifest.yaml` for each upstream URL, pinned commit SHA, and repository license.

# Reproducing RepoLens Results Offline

All RepoLens experiments, figures, paper macros, and UI views are designed to run deterministically offline without LLMs or network access after initial dependency and corpus fetching.

## 1. Environment Setup

- **Tested runtime:** Python `3.13.3` on Windows 11 AMD64 (`16 GB` RAM, `12` logical CPUs).
- **Exact pinned dependencies:** see [`requirements-export.txt`](requirements-export.txt).

```bash
uv sync --extra ui --extra rank --extra eval --extra dev
uv run repolens doctor
uv run repolens version --verbose
```

## 2. Fast Small-Scale End-to-End Verification (`make repro-small`)

Runs completely offline using bundled multi-language fixtures and `src/repolens/demo_repo`:

```bash
make repro-small
```

This verifies indexing determinism, retrieval, `O17` evidence bundles, all 5 comprehension card levels, offline FastAPI Explorer endpoints, and paper macro/claim checks.

## 3. Full Corpus & Phase 2–5 Artifact Regeneration

1. **Fetch pinned 42-repository corpus (network required once):**
   ```bash
   uv run python corpus/fetch.py
   ```
2. **Verify zero test-split leakage:**
   ```bash
   uv run repolens eval guard
   uv run repolens qa verify-splits
   ```
3. **Regenerate Phase 2 RQ-A tables & figures:**
   ```bash
   uv run repolens eval run-all --final --repeats 3
   uv run repolens eval report --stage final
   ```
4. **Phase 4 / Phase 5 Final Run (Gated until human labels & audit complete):**
   - Complete human QA queries & pooled relevance judgments (`bench/labels/final.jsonl`).
   - Run E8 audit sampling/scoring on `TRAINVAL` OOF bundles (`repolens audit sample|pack|score`).
   - Sign `docs/ANALYSIS_PLAN.md` (`repolens exp sign-plan`) and check preconditions (`repolens exp check-preconditions`).
   - Unlock & run `--stage final`:
     ```bash
     uv run repolens exp final-test --final
     uv run repolens exp run-all --stage final
     ```
5. **Regenerate Paper Macros, Claims Register & Draft Release Bundle:**
   ```bash
   uv run repolens paper numbers
   uv run repolens paper check
   uv run repolens release export-env
   uv run repolens release build --draft
   ```

> [!NOTE]
> **LaTeX & Docker availability in current environment:** Neither `pdflatex`/`latexmk`/`tectonic` nor `docker` is installed on this build machine. `repolens paper check` verifies all LaTeX `\input`, `\RL...` macros, BibTeX keys, forbidden words, numeric literals, and SHA-256 claims programmatically; [`Dockerfile`](Dockerfile) is provided as an untested template cleanly marked for container builds.

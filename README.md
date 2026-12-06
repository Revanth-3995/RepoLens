# RepoLens

**RepoLens** is a deterministic, fully offline polyglot static code analysis tool that converts any codebase (git repository, folder, or single file) into a typed knowledge graph stored in SQLite.

- **Zero LLMs, zero runtime network calls, zero execution of analyzed code.**
- **Tier 0** (any text file) + **Tier 1** (`tree-sitter` for Python, JS/TS, Java, Go, C, C++, with Python `ast` enrichment).
- **Phase 1 focus**: ingestion, parsing, unified Graph IR, SQLite (WAL) storage, CLI, instrumentation, and reproducible benchmarking.

## Quickstart

```bash
uv sync --extra dev --extra eval
uv run repolens doctor
uv run repolens index path/to/repo --out .repolens --providers native
uv run repolens stats .repolens/repolens.db
```

## Phase 2: Resolution, Complexity, Caching & RQ-A Evaluation

Phase 2 adds deterministic Tier-2 resolution (`native`, `naive_name`, optional `pycg`), structural edges (Go `IMPLEMENTS`, `REFERENCES`, static `TESTS`), per-function cyclomatic metrics, parallel extraction (`--jobs auto|N`), incremental `ParseCache` (`--incremental`), and the offline evaluation suite (`repolens eval`).

### Reproducing Phase 2 Offline

```bash
# 1. Verify runtime + all baseline tools (ripgrep, ctags, tree-sitter tags, lizard, radon, aider_style, pycg)
uv run repolens doctor
uv run repolens eval doctor
uv run repolens eval guard

# 2. Fetch pinned 42-repo corpus (network needed only during fetch)
uv run python corpus/fetch.py

# 3. Run dev-split check first (never inspects heldout)
uv run repolens eval run-all --stage dev

# 4. Run full 42-repo final evaluation & generate blind held-out annotation packages
uv run repolens eval run-all --final --repeats 3

# 5. Regenerate all paper tables (T1-T10 CSV+TeX), figures (F1-F7 PNG+PDF), MANIFEST.json, and FINDINGS.md
uv run repolens eval report --stage final
```

## Phase 3: Retrieval, 41-Feature Store, QA Benchmark & RQ-B Harness

Phase 3 adds deterministic offline function-level retrieval (`B0`–`B5`), a frozen 41-feature candidate store (`repolens features`), degree-preserving edge views (`repolens graph shuffle`), human benchmark construction and split guardrails (`repolens qa`), and the RQ-B retrieval evaluation suite (`repolens eval retrieval`).

```bash
# Deterministic benchmark selection (30 repos) & locked splits (TEST=8 heldout, TRAINVAL=22 5-fold, WEAK=12)
uv run repolens qa select
uv run repolens qa splits
uv run repolens eval guard

# Index & query offline retrieval baselines (B0..B4a + optional [dense] B5)
uv run repolens retrieve index --db bench/dbs/click/repolens.db
uv run repolens retrieve query --db bench/dbs/click/repolens.db --query "option callback validation" --system B4 --explain

# Extract frozen 41-feature candidate matrix across read-only edge views
uv run repolens graph shuffle --db bench/dbs/click/repolens.db --seed 20260101
uv run repolens features build --db bench/dbs/click/repolens.db --queries bench/questions/click.yaml --edge-view native --out feats.csv

# Regenerate Phase 3 tables (R1-R7 CSV+TeX), figures, MANIFEST.json, and FINDINGS.md
uv run repolens eval report --phase 3
```

## Phase 4: Supervised Ranker, Controlled Experiments & Statistical Validation

Phase 4 adds deterministic rankers (`lr`, `lgbm_gbdt`, `lgbm_ranker`, exploratory `lgbm_reg`) under `[rank]`, leak-proof dataset assembly (`repolens rank`), two-stage cluster bootstrap & Holm inference, controlled experiments `E1–E7` / `E9` / `X1–X7`, and strict Task F final-stage gates (`repolens exp`).

### Reproducing Phase 4 (`DEV / Plumbing Mode`)

```bash
uv sync --extra dev --extra eval --extra rank

# Verify Monte Carlo Type-I/power calibration, MDE power, and precondition readiness
uv run repolens exp simulate
uv run repolens exp power
uv run repolens exp check-preconditions

# Run DEV plumbing & SWE-bench E9 audit (outputs marked non-scientific under results/phase4/dev/)
uv run repolens exp run-all --stage dev
uv run repolens exp report --phase 4 --stage dev
```

### How to Run `FINAL` Mode (Frozen Single-Shot `TEST` Evaluation)

`repolens exp final-test --final` and `--stage final` **refuse to run** until all 5 Task F preconditions hold (`bench/FROZEN.lock` matches `bench/splits.json`, complete dual-annotated/adjudicated `bench/labels/final.jsonl` with `>=100` questions & `grade==2` & `kappa>=0.60`, signed SHA-256 in `docs/ANALYSIS_PLAN.md`, clean git tree, and frozen feature/pool hashes):

```bash
# 1. Verify preconditions before final execution
uv run repolens exp check-preconditions

# 2. Single-shot frozen TEST evaluation (writes results/phase4/final_test.lock)
uv run repolens exp final-test --final

# 3. Generate final camera-ready Phase 4 tables (T-B1..T-B15), figures (F-B1..F-B7), MANIFEST, FINDINGS
uv run repolens exp report --phase 4 --stage final
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [SQLite Schema](docs/SCHEMA.md)
- [Language Support & Policies](docs/LANGUAGE_SUPPORT.md)
- [Retrieval Architecture](docs/RETRIEVAL.md)
- [Frozen 41-Feature Specification](docs/FEATURES.md)
- [Supervised Ranking Architecture](docs/RANKING.md)
- [Phase 4 Experiments & Statistics](docs/EXPERIMENTS.md)
- [Pre-Registered Analysis Plan](docs/ANALYSIS_PLAN.md)
- [Human Benchmark Guidelines](docs/BENCHMARK_GUIDELINES.md)
- [Evaluation Protocol](docs/EVAL_PROTOCOL.md)
- [Architecture Decision Records](docs/DECISIONS.md)

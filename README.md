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

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [SQLite Schema](docs/SCHEMA.md)
- [Language Support & Policies](docs/LANGUAGE_SUPPORT.md)
- [Evaluation Protocol](docs/EVAL_PROTOCOL.md)
- [Architecture Decision Records](docs/DECISIONS.md)

# Changelog

All notable changes to **RepoLens** are documented in this file.

## [0.1.0] - 2026-12-06 (Pre-release / Pending Human Evaluation Final Run)

### Added
- **Phase 1 — Polyglot Foundation**: Offline deterministic indexer, Tree-sitter adapters (Python + stdlib `ast`, JS/JSX, TS/TSX, Java, Go, C, C++), Tier-0 text inventory, SQLite WAL Graph IR schema (`v1`), `repolens index|stats|search|doctor|bench`, canonical POSIX paths, byte-offset source ranges, and CRLF/LF hashing determinism.
- **Phase 2 — Resolution & Complexity (RQ-A)**: Migration `v2` (`edge_resolutions`, `function_metrics`), `native` + `naive_name` + optional `pycg` resolution providers, per-function cyclomatic complexity/nesting/LOC, `TESTS` & `IMPLEMENTS` & `REFERENCES` edges, `ParseCache` (`--incremental`), parallel worker pools (`--jobs`), and 42-repo RQ-A evaluation suite against `universal-ctags`, `tree-sitter` tags, `lizard`, `radon`, `ripgrep`, Aider-style PageRank, and `PyCG`.
- **Phase 3 — Retrieval, 41 Features & QA Tooling**: Migration `v3` (`node_retrieval`, `edge_views`, `degrade`, `shuffle`), offline retrieval systems `B0`–`B5` (with local `intfloat/e5-small-v2` MIT embeddings for `[dense]`), frozen 41-feature candidate matrix (`x_L` 8, `x_C` 12, `x_G` 14, `x_R` 7), benchmark selection/splitting (`TEST=8`, `TRAINVAL=22` 5-fold CV, `WEAK=12`), pooling & blind QA packs (`repolens qa`), and test-split guardrails.
- **Phase 4 — Learned Rankers & Experiment Suite (RQ-B)**: Supervised rankers (`B6`, `B7`, `B8`, `B6a`, `B7a` with `lr`, `lgbm_gbdt`, `lgbm_ranker`, `lgbm_reg`), nested repo-grouped CV, pre-registered experiments `E1`–`E7`, `E9` (SWE-bench transfer), diagnostics `X1`–`X7`, two-stage cluster bootstrap + Holm-Bonferroni inference, and DEV/FINAL split-lock gating (`repolens exp`).
- **Phase 5 — Evidence, Comprehension, Offline UI, Paper & Reproducibility**:
  - `O16` `B6` lexical purity fix (`repolens/features/lexical.py`, `FEATURE_VERSION=1.0.1`, hash `58a3ada6e322a016`, exploratory `X8 = B6f/B7f`).
  - Deterministic template-based Evidence Engine (`repolens evidence`, JSON Schema `v1.0.0`, `O17` provenance labels, capability caveats).
  - E8 Evidence Validity Audit pipeline (`repolens audit sample|pack|score`, TRAINVAL OOF stratified sampling, blind offline HTML/JSONL packs with 25% dual-auditor overlap, Wilson + cluster bootstrap CIs + kappa).
  - Multi-level Comprehension Cards (`repolens explain --level line|function|file|module|project`) with Tarjan file SCC detection and risk flags.
  - Offline Explorer UI (`repolens ui`, `repolens demo` with tiny bundled multi-language sample repo, strict localhost + CSP + path-traversal safety, vendored zero-CDN SVG neighbourhood viewer).
  - Machine-checked LaTeX paper (`paper/`, `repolens paper numbers|check`), reproducibility bundle (`repolens release build`, `REPRODUCE.md`, `DATASHEET.md`), and viva preparation (`docs/VIVA_QA.md`, `O21` usability pilot kit).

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
- **Phase 6 — Product UI, Three Intake Pipelines & Deterministic Q&A**:
  - Redesigned `repolens ui` around a Landing start page (`Upload folder/zip`, `Open folder on this PC`, optional click-triggered `Connect GitHub`), persistent `ProjectStore` (`repolens projects list|delete|clear`), and live polling `IndexJobManager`.
  - Added `src/repolens/ask/` deterministic rule-and-template Q&A engine (`rules.yaml`, 9 intents, disambiguation, `"How I read your question"`, verified excerpts, structured HTML evidence bundles).
  - Hardened with pure-ASGI `_SecurityASGIMiddleware` (Host, Origin, CSRF, CSP, `--allow-remote` token gate, rate limiting), hostile-zip guards, Windows long-path `RetrievalIndex` cache support, in-memory PAT store, and central `SecretRedactor`.
- **Phase 7 — The Learning Workspace (Understand · Improve · Prepare)**:
  - **Understand (`src/repolens/learn/`)**: Deterministic line/range AST explainer (`<5%` fallback across all 7 Tier-1 languages on dev repos), 11-section function lessons & class lessons, file role classifier, file/module lessons, tech profile, layer inference, request-flow tracer, deterministic SVG+Mermaid diagrams (`layers`, `flow`, `classes`, `cycles`, `er`), and Guided Learning Path.
  - **Improve (`src/repolens/learn/rules/`)**: 69 declarative YAML rules (`draft-needs-review`), secret redaction, `# repolens: ignore <id>` suppressions, stable fingerprints, Fix-first prioritisation, deterministic Pre-Interview Checklist, and `json|md|sarif` outputs.
  - **Prepare (`src/repolens/learn/{quiz,interview,design,explain_back}`)**: 12 predict-then-reveal quiz generators with ambiguity/partial-parse skipping & Leitner spaced repetition, 2/5-min walkthroughs + 160 premise-checked interview questions, non-grading Explain-it-back coverage self-checks, 70 Markdown concept notes, building-block detector, and Scale-it drills.
  - **Storage, CLI, UI & Quality Tooling**: Isolated `learn.db` (`LearnStore`), `/api/v1/projects/{id}/learn/*` endpoints, Learning Workspace tabs (`Learn`, `Read`, `Architecture`, `Improve`, `Practice`, `Interview`, `System Design`) with zero `innerHTML`, CLI (`repolens improve|architecture|path|quiz|interview|design|learn|content`), F1–F5 audit tooling + pilot study kit (`docs/pilot_study/`).

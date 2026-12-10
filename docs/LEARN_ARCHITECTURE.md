# Learning Workspace Architecture

- `src/repolens/learn/store.py`: `LearnStore` (`learn.db`, SQLite WAL, schema v1, cache epoch keyed by `graph_hash + learn_content_hash`).
- `src/repolens/learn/content.py`: Versioned, SHA-256-hashed YAML/Markdown loaders and `verify_content_packs()` validator.
- `src/repolens/learn/explain_line.py`: Tree-sitter AST line & range explainer with per-language templates (`data/templates/*.yaml`), `reads`/`writes` extraction, and `<5%` fallback rate on dev repos.
- `src/repolens/learn/explain_function.py`: 11-section function lesson & class lesson builder + curated side-effect detector.
- `src/repolens/learn/explain_file.py`: Structural file role classifier, file lesson, and module lesson.
- `src/repolens/learn/architecture.py`: Technology profile, layer inference, request-flow tracer, deterministic SVG + Mermaid diagram builder (`layers`, `flow`, `classes`, `cycles`, `er`), Guided Learning Path.
- `src/repolens/learn/rules/engine.py`: Declarative Improve rule engine (`json`, `md`, `sarif`), secret redaction, inline suppressions, Vibe-code pre-interview checklist.
- `src/repolens/learn/quiz/engine.py`: 12 deterministic predict-then-reveal quiz generators, ambiguity/partial-parse skipping, Leitner sessions, integrity self-check.
- `src/repolens/learn/interview/engine.py`: 2/5-min walkthroughs, premise-checked project questions, mock mode.
- `src/repolens/learn/design/engine.py`: Building-block detector, Scale-it drills, classic system-design prompt mapping, 70 Markdown concept notes.
- `src/repolens/learn/audit.py`: F1–F5 quality audit sampling, offline HTML packs, Wilson 95% CI scoring, consolidated `learn report`.

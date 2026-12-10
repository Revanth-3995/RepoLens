# RepoLens Learning Workspace Guide

> **Notice:** Answered from static analysis and curated rules. No AI model. Curated packs carry `status: draft-needs-review` until reviewed by the project owners.

## Core Pedagogy
1. **Understand:** Line-by-line narration (`repolens explain --level line --lesson`), 11-section function lessons, file/module lessons, architecture & layer maps, request-flow tracer, and Guided Learning Path (`repolens path`).
2. **Improve:** 69 declarative static rules (`repolens improve`), secret redaction, `# repolens: ignore <RULE_ID>` suppressions, Fix-first prioritisation, and deterministic Pre-Interview Checklist.
3. **Prepare:** 12 predict-then-reveal quiz generators with Leitner spaced repetition (`repolens quiz`), 2-min & 5-min walkthroughs + 160 premise-checked interview questions (`repolens interview`), non-grading Explain-it-back coverage self-checks, and system-design building-block & Scale-it drills (`repolens design`).

## Local Privacy
Learning progress is stored locally in `learn.db` alongside your project index (`repolens.db`). Export/import/reset via `repolens learn export-progress|import-progress|reset`.

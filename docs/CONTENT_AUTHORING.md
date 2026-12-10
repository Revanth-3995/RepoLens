# Content Authoring & Review Workflow

All curated Learning Workspace content lives under `src/repolens/learn/data/`:
- `templates/*.yaml`: Per-language AST line narration templates
- `rules/*.yaml`: Declarative Improve rules (`STR-*`, `DUP-*`, `DEP-*`, `ERR-*`, `SEC-*`, `REL-*`, `DOC-*`, `TST-*`, `PERF-*`, `PY-*`, `JS-*`, `GO-*`, `JAVA-*`, `C-*`, `MNT-*`)
- `interview/questions.yaml`: Curated interview question bank (`IQ-001..IQ-160`)
- `concepts/*.md`: Markdown concept notes with YAML front-matter
- `design_prompts.yaml`, `verbs.yaml`, `side_effects.yaml`, `packages.yaml`, `glossary.yaml`

Every unreviewed item carries `status: draft-needs-review` and `reviewed_by: []`. After human review, set `status: reviewed` and add reviewer initials to `reviewed_by`, then run:

```bash
repolens content verify
repolens content stats
```

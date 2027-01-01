# Learning Workspace HTTP API (`/api/v1/projects/{project_id}/learn/*`)

All mutating endpoints (`POST`) require `X-RepoLens-CSRF`, `Host: 127.0.0.1|localhost`, and same-origin `Origin` checks.

- `GET /learn/overview`: Honesty notice, content stats, technology profile, guided learning path, local progress summary.
- `GET /learn/lines?file=&start_line=&end_line=`: Line-by-line AST narration (`safe_canonical_file` traversal-guarded).
- `GET /learn/function?target=`: 11-section deterministic function lesson (cached in `learn.db`).
- `GET /learn/class?target=`, `GET /learn/file?target=`, `GET /learn/module?target=`: Class, file, and module lessons.
- `GET /learn/architecture`, `GET /learn/diagram?kind=layers|flow|classes|cycles|er`: Tech profile, layers, request flows, SVG + Mermaid.
- `GET /learn/findings`, `POST /learn/findings/{fingerprint}/status`: Fix-first Improve findings, Vibe checklist, status updates.
- `GET /learn/quiz`, `POST /learn/quiz/answer`: Adaptive Leitner quiz session & answer recording.
- `GET /learn/interview`: 2/5-min walkthrough & premise-checked interview questions.
- `POST /learn/explain-back`: Non-grading keyword coverage self-check.
- `GET /learn/design`, `GET /learn/glossary`: Building blocks, Scale-it drills, classic prompts, concept notes, glossary.
- `GET /learn/progress/export`, `POST /learn/progress/import`, `POST /learn/progress/reset`: Local `learn.db` progress portability.

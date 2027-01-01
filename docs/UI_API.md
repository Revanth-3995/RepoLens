# RepoLens UI HTTP API Reference (`/api/v1`)

All endpoints bind to `127.0.0.1` by default, enforce strict `Host` and `Origin`/`Referer` checks, attach strict CSP/no-sniff/no-referrer headers, and require `X-RepoLens-CSRF: <token>` (embedded in `GET /` `<meta name="repolens-csrf">`) on every `POST`, `PATCH`, and `DELETE` request.

Legacy `/api/*` GET endpoints (`health`, `stats`, `tree`, `search`, `bundle`, `card`, `neighbourhood`, `source`) remain active as aliases resolving to the active project.

---

## Health & Configuration
- `GET /api/v1/health` (alias `GET /api/health`)
  Returns `{status, offline, offline_reason, github_enabled, llm: false, version, features_hash, router_rules_hash, active_project_id, has_ranker_model, root_name, files_total, nodes_total, edges_total, source_root_available, indexing}`.
- `GET /api/v1/intake/config`
  Returns shared client skip lists (`skip_dirs`, `skip_filenames`, `skip_suffixes`, `archive_extensions`), size/count limits, and `offline` flag.

## Projects & Demo
- `GET /api/v1/projects` — List recent projects sorted by `last_opened_at` plus `total_disk_bytes`.
- `POST /api/v1/projects/demo` — Stage/index bundled `src/repolens/demo_repo` (or reuse if ready); returns `{project, job, reused}`.
- `POST /api/v1/projects/{project_id}/open` — Mark project opened and warm graph/retrieval cache.
- `PATCH /api/v1/projects/{project_id}` — Body `{name}` -> rename project.
- `DELETE /api/v1/projects/{project_id}` — Delete managed DB and copied workspace (never deletes `local` user source folders).
- `POST /api/v1/projects/clear` — Delete all managed projects.
- `POST /api/v1/projects/{project_id}/reindex` — Start background re-index job (`incremental=true` for `local`).

## Source Intake (`/api/v1/intake/*`, rate-limited)
- `POST /api/v1/intake/upload/begin` — Body `{project_name, max_files?, max_bytes?}` -> `{upload_id, ...}`.
- `POST /api/v1/intake/upload/batch` — `multipart/form-data` (`upload_id`, `rel_paths[]`, `files[]`). Idempotent on retry.
- `POST /api/v1/intake/upload/finish` — Body `{upload_id}` -> strips single common root, creates project, starts indexing job -> `{project, job}`.
- `POST /api/v1/intake/upload/cancel` — Body `{upload_id}` -> deletes staging dir.
- `POST /api/v1/intake/upload/zip` — `multipart/form-data` (`file`, optional `project_name`). Runs hostile-zip validation and starts indexing job.
- `POST /api/v1/intake/local/pick` — Launches OS-native folder dialog subprocess with timeout.
- `POST /api/v1/intake/local/scan` — Body `{path}` -> returns file counts by language, byte size, skip list, `requires_confirmation`.
- `POST /api/v1/intake/local/open` — Body `{path, name?, confirmed?}` -> returns `409` if `requires_confirmation && !confirmed`, else starts in-place indexing job.
- `GET /api/v1/intake/github/status` — `{offline, signed_in, user_login}`.
- `POST /api/v1/intake/github/token` — Body `{token}` -> verifies via `GET /user`, stores in server RAM only (`HttpOnly; SameSite=Strict` opaque session cookie). Disabled (`404`) when offline.
- `DELETE /api/v1/intake/github/token` / `POST /api/v1/intake/github/signout` — Clears session token.
- `GET /api/v1/intake/github/repos?q=&page=1&per_page=40` — Lists authenticated user's accessible repos.
- `POST /api/v1/intake/github/inspect` — Body `{url}` -> parses GitHub target & fetches branches/tags/size.
- `POST /api/v1/intake/github/tree` — Body `{owner, repo, ref}` -> lazy GitHub Trees API preview.
- `POST /api/v1/intake/github/import` — Body `{url, ref?, subpath?, use_system_credentials?}` -> starts background clone/zipball + index job.

## Jobs
- `GET /api/v1/jobs/{job_id}` — Poll current stage, counters, elapsed/ETA, redacted logs, summary, warnings, or error.
- `POST /api/v1/jobs/{job_id}/cancel` — Request cancellation and clean up partial artifacts.

## Q&A & Workspace Exploration
- `POST /api/v1/projects/{project_id}/ask` (and `/api/v1/ask`, `/api/ask`)
  Body: `{question, edge_view?, system?, selected_node_id?, session_target?, search_instead?, top_k?}`.
  Returns deterministic `{intent, sub_intent, rules_hash, how_i_read_it, can_search_instead, system_used, disclaimer, answer_summary, answer_statements, disambiguation, selected_symbol, sections, results, caveats, follow_up_chips, wall_ms}`.
- `GET /api/v1/projects/{project_id}/examples` — Deterministic graph-derived example questions.
- `GET /api/v1/projects/{project_id}/history` & `POST /api/v1/history/toggle` (`{enabled}`) — Opt-in session question history (disabled by default).
- `GET /api/v1/projects/{project_id}/{stats,tree,search,bundle,card,neighbourhood,source}` — Project-scoped exploration endpoints.

# RepoLens Security Model

## 1. Core Guarantees
1. **No LLM / No Generative AI**: RepoLens performs zero model inference for code generation or natural-language prose. All answers are assembled deterministically from AST coordinates, graph topology, BM25F/ranker scores, and fixed templates (`src/repolens/ask/` and `src/repolens/evidence/`).
2. **Never Execute Analyzed Code**: Target repositories are parsed purely as static text bytes via Tree-sitter and Python `ast`. Target build scripts, test suites, `npm`/`pip` installs, and git hooks are never executed.
3. **Offline Analysis & UI**: Core parsing, indexing, retrieval, evidence generation, and local Q&A require zero network access (`test_offline_socket_blocked_and_cli_commands`). The only optional network path in the UI is the click-triggered GitHub intake (`--offline` / `REPOLENS_OFFLINE=1` disables it completely).

## 2. Browser & HTTP Server Defenses (`src/repolens/ui/server.py`, `security.py`)
- **Loopback-only by default**: `repolens ui` binds `127.0.0.1` and refuses non-loopback `--host` values unless `--allow-remote` is explicitly passed, which generates and requires a per-run secret access token (`X-RepoLens-Access` / `?token=` -> `HttpOnly; SameSite=Strict` cookie).
- **Host & Origin validation**: Pure-ASGI `_SecurityASGIMiddleware` rejects unexpected `Host` headers and cross-origin `Origin`/`Referer` headers with `403`, with zero CORS headers (`Access-Control-Allow-Origin` is never sent).
- **CSRF protection**: Every `POST`, `PATCH`, and `DELETE` under `/api/` requires `X-RepoLens-CSRF` matching the per-process secret embedded in the HTML shell.
- **Strict Content Security Policy & XSS prevention**:
  - Header: `default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`.
  - All UI JS (`app.js`, `graph.js`) renders strictly via `document.createElement` and `.textContent` — zero `innerHTML` anywhere in static assets.
- **Rate limiting**: `SlidingWindowRateLimiter` bounds `/api/v1/intake/*` calls (`429` with `Retry-After`).

## 3. Filesystem & Archive Defenses (`ui/security.py`, `ui/intake.py`)
- **Project-scoped canonical path guard (`safe_canonical_file`)**:
  - Double URL-decodes and rejects null bytes, leading `/` or `\`, drive prefixes (`ntpath.splitdrive`), UNC paths, `..`, Windows 8.3 short-names (`PROGRA~1`), NTFS Alternate Data Streams (`:`), trailing dots/spaces, and symlink escapes outside `root_dir`.
  - `/api/v1/.../source` additionally requires the normalized path to exist in the snapshot's `files` table.
- **Hostile `.zip` extraction (`extract_zip_safely`)**:
  - Rejects symlinks (`0o120000`), block/char/FIFO/socket entries, zip-slip paths, files `> 50 MB`, total extracted `> 500 MB`, and streaming compression ratio `> 25x` (`ZIP_BOMB_RATIO`), ignores `__MACOSX`/`.DS_Store`, and never extracts nested archives.

## 4. GitHub Credential & Clone Hardening (`ui/intake.py`, `ui/security.py`)
- **In-memory PAT storage (`GitHubTokenStore`)**: Stored strictly in process memory per opaque `HttpOnly; SameSite=Strict` `repolens_session` cookie, auto-purged after 30 minutes of idle time, cleared on Sign out or `atexit`, and never written to `projects.json`, SQLite DBs, logs, URLs, or HTML.
- **Central `SecretRedactor`**: Automatically redacts `ghp_`, `github_pat_`, `gho_`, `ghu_`, `ghs_`, `Basic`/`Bearer` headers, URL credentials, and every registered active token from all job logs and error responses.
- **Safe `git clone`**: Invokes list-form `argv` (`--` end-of-options separator) with `GIT_TERMINAL_PROMPT=0`, `core.hooksPath=<empty_dir>`, `submodule.recurse=false`, `filter.lfs.smudge=`, `credential.helper=`, and transmits PATs via `GIT_CONFIG_COUNT` `http.<origin>/.extraheader` (or ephemeral `0700` `GIT_ASKPASS` removed in `finally`). Post-clone `.git/config` is scrubbed and verified free of tokens.

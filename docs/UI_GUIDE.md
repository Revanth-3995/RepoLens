# RepoLens Product UI Guide

RepoLens provides an offline-first browser interface (`repolens ui`) for indexing codebases and asking deterministic, evidence-backed questions with **zero LLMs / zero generative AI**.

## 1. Launching the UI

```bash
# Open the Start / Landing page (http://127.0.0.1:8765 by default; auto-picks a free port if busy)
uv run repolens ui

# Disable optional GitHub import completely (strictly local / upload only)
uv run repolens ui --offline
# or: REPOLENS_OFFLINE=1 uv run repolens ui

# Open a local folder, single file, or pre-indexed DB directly into the Workspace
uv run repolens ui --path ./my-project
uv run repolens ui --db ./my-project/.repolens/repolens.db

# Use a trained Phase 4 ranker artifact (B7) for CONCEPT queries
uv run repolens ui --model results/phase4/models/b7.json

# Manage stored projects from CLI
uv run repolens projects list
uv run repolens projects delete <project_id>
uv run repolens projects clear
```

Non-loopback binding (`--host 0.0.0.0`) is refused unless `--allow-remote` is passed, in which case RepoLens prints a security warning and enforces a per-launch startup access token (`?token=...` or `X-RepoLens-Access`).

---

## 2. Three Ways to Load a Codebase (Landing Page)

### 2A. Upload Folder or `.zip` (Offline)
- Drag & drop a folder or `.zip` archive, or click **Choose folder** / **Choose .zip**.
- Before uploading, the browser filters out heavy build/dependency directories (`node_modules`, `.git`, `venv`, `__pycache__`, `dist`, `build`, `target`, `vendor`, lockfiles, and binaries) and displays the exact file/byte summary. Toggle **Include skipped directories** to override.
- Default limits: `20,000` files, `200 MB` upload payload, `500 MB` extracted zip limit, `50 MB` per file, `25x` zip-bomb ratio limit.
- Batched multipart uploads support retry and cancellation; cancelling deletes staged files immediately.

### 2B. Open a Local Folder or Single File (In-Place, Zero Copy)
- Click **Browse…** (uses an OS-native folder dialog in a bounded subprocess, falling back cleanly to manual path entry in headless environments) or type a Windows, UNC, `~`, or POSIX path.
- Click **Pre-scan summary** to inspect language counts and skipped directories before indexing. Folders exceeding `50,000` files or `1 GB` require explicit confirmation.
- Re-indexing a local folder uses `ParseCache` (`--incremental`) automatically. Deleting a local project in RepoLens removes only the RepoLens SQLite DB and metadata, never your source folder.

### 2C. Connect to GitHub (Optional, Click-Triggered Only)
- **Public repos**: paste `https://github.com/owner/repo` (with optional `.git`, `/tree/<branch>[/subdir]`, `/commit/<sha>`) or `owner/repo`. Click **Check** to inspect branches/tags and **Preview files** before cloning.
- **Private repos**: expand **Sign in with a personal access token**, create a fine-grained read-only GitHub token (**Contents: read**, **Metadata: read**), and sign in. Tokens live **only in server RAM** for the active session, auto-expire after 30 minutes of idle time, clear on **Sign out** or process exit, and are redacted from all logs and errors.
- Clones are shallow (`--depth 1`), with git hooks (`core.hooksPath`), submodules, and LFS disabled. If `git` is not installed on `PATH`, RepoLens falls back to a safe zipball download through the same hostile-zip extractor.
- When launched with `--offline` or `REPOLENS_OFFLINE=1`, the GitHub card and endpoints are disabled.

---

## 3. Indexing Progress Screen & Workspace

- During indexing, RepoLens polls `/api/v1/jobs/{job_id}` every `500 ms` showing stage (`fetching → scanning → parsing → resolving → building_search_index → computing_overview → ready`), file counters, elapsed time, ETA, collapsible redacted logs, and a **Cancel** button.
- Inside the **Workspace**:
  - **Left pane**: filterable Files & Symbols tree (`partial` parse indicator shown).
  - **Ask tab**: plain-English input + deterministic example chips generated from the active repository's graph. Displays `"How I read your question: ..."`, a `"Search instead"` override button, interactive disambiguation when a symbol name matches multiple targets, templated factual statements (`Observed in source` / `Inferred by static analysis` / `Ranked by learned model` with technical tooltips), verified source excerpts, expandable O17 evidence bundles, caveats, and follow-up chips.
  - **Overview tab**: project languages, clean parse rate, entry-point heuristic candidates, and PageRank hub functions.
  - **Graph tab**: offline SVG neighbourhood explorer (`1-hop` / `2-hop`, status filters, <= 300 nodes + edge list fallback).
  - **Cards tab**: deterministic Project, Module, File, Function, and Line comprehension cards.
  - **Right pane**: line-numbered Source Inspector with highlighted spans and partial-parse banners.

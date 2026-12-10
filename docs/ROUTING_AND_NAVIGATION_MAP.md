# RepoLens Routing & Navigation Map

## 1. Canonical HTTP Routes (`src/repolens/ui/server.py`)

| Route | Behavior | Purpose | Auth / Security |
|---|---|---|---|
| `GET /` | `200 text/html` (`website.html`) | Public RepoLens marketing website & interactive sample demo | Strict CSP (`default-src 'self'`), CSRF meta tag, zero `http(s)://` |
| `GET /app` | `200 text/html` (`index.html`) | Canonical RepoLens Studio application shell | Strict CSP, CSRF meta tag, loopback/token guard |
| `GET /studio` | `307 Redirect -> /app` | Canonical alias forwarding all query params (`?project=...&tab=...`) | Preserves query string without duplicate UI shells |
| `GET /docs` | `200 text/html` (`docs.html`) | Offline Product & Architecture Documentation Hub | Strict CSP, shared `tokens.css` + `theme.js` |
| `GET /github` | `302 -> github.com/Revanth-3995/RepoLens` (`200` offline card if `--offline`) | Verified upstream repository link without external URLs in `/` HTML | Blocked cleanly with informational HTML under `--offline` |
| `GET /static/{asset:path}` | `200` with MIME type (`tokens.css`, `theme.js`, `website.*`, Studio assets) | Same-origin static assets | Canonical containment path-traversal guard |
| `GET /api/*` / `POST /api/*` | REST / NDJSON JSON handlers | Indexing, GraphIR, Search, CodeWiki, Diff, Learning, Ollama | Origin validation + `X-RepoLens-CSRF` on mutations |
| Unknown Browser Route | `404 text/html` (non-`/api`, non-`/static`) | Branded 404 page with navigation back to `/`, `/app`, `/docs` | Keeps `/api/*` 404s structured JSON |

---

## 2. Studio URL State & Deep Links (`/app`)

Controlled centrally in `app.js` (`syncStudioUrl`, `init`, and `window.addEventListener("popstate")`):

- `/app?view=intake` — Guided Repository Intake & Indexed Repositories screen (`#view-landing`).
- `/app?demo=1` — Automatically initiates `POST /api/v1/projects/demo` for bundled `src/repolens/demo_repo`.
- `/app?project=<id>&tab=<tab>[&file=<path>&line=<ln>]` — Opens project directly into specified workspace (`overview`, `arch`, `graph`, `cards`, `ask`, `search-rag`, `wiki`, `docs`, `impact`, `improve`, `learn`, `read`, `practice`, `interview`, `design`, `models`) and scrolls Source Inspector to `<file>:<line>`.
- Unknown `?tab=` gracefully displays toast notification and defaults cleanly to `overview`; missing/deleted `?project=` falls back safely to Intake.

---

## 3. Marketing CTA & Studio Cross-Workflow Destinations

- **Website Header:** Brand -> `/` | `Product`, `Features`, `How It Works`, `Architecture`, `Compare` -> smooth scroll sections | `Documentation` -> `/docs` | `Theme` -> `RepoLensTheme.cycle()` | `GitHub` -> `/github` | `Open Studio` / `Explore RepoLens` -> `/app`
- **Website Hero Pill (when local repo ready):** Opens `/app?project=<id>` directly.
- **Website Interactive Demo `"Launch Real Demo in Studio ->"`:** Calls `POST /api/v1/projects/demo` with CSRF token and routes to `/app?project=<demo_id>&tab=overview`.
- **Showcase Workflows (01–07):** Deep-link directly to `/app`, `/app?tab=arch`, `/app?tab=impact`, `/app?tab=wiki`, `/app?tab=search-rag`, `/app?tab=learn`, `/app?tab=models`.
- **Studio Topbar Cross-Links:** `Brand Prism` / `Repositories` -> Studio Intake (`/app?view=intake`) | `Topbar Repo <select>` -> switches active project cleanly | `Docs` -> `/docs` | `Website` -> `/`.
- **Source Inspector Cross-Workflows:** `Explain` -> `Lessons & Read` (`read` tab) for inspected file/lines | `3-Part Doc` -> `Doc Generator` (`docs` tab, `file_block` auto-generated) | `Blast Radius` -> `Impact` (`impact` tab, target pre-filled & traced) | `Stale banner pill` -> `Impact` Diff scanner.

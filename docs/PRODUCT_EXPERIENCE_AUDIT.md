# RepoLens Product Experience Audit

## 1. Original Disconnects Identified

Prior to unification, inspecting `website.html`, `website.css`, `website.js`, `docs.html`, `index.html`, `style.css`, `app.js`, and `server.py` exposed six architectural causes that made `/` and `/app` feel like two separate applications:

1. **Fragmented Color Palettes & Radii:** `website.css` defined an Obsidian/Indigo/Cyan palette (`#050811`, `#090e1c`, `#6366f1`, `#22d3ee`), whereas Studio `style.css` used slate-navy (`#080d1a`, `#0f172a`, `#3b82f6`) with sharper borders and different gradient/button treatments.
2. **Competing Theme Engines (`data-site-theme` vs `data-theme`) & Flash of Wrong Theme:**
   - Website stored `repolens-site-theme` (`light`/`dark`), while Studio stored `repolens-theme` (`system`/`light`/`dark`) and did not apply until `DOMContentLoaded`.
   - Switching theme on `/` did not carry over to `/app` or `/docs`, and every navigation flashed the default dark background before repainting.
3. **Inconsistent Brand Lockup & Studio Clutter:** Marketing header used the geometric hexagonal prism SVG mark and frosted glass topbar; Studio topbar used a `◈` character, lacked project switcher dropdown in the header, and duplicated Project/Recent & Models triggers across topbar and rail.
4. **Uncoordinated Navigation Hierarchy:** Studio activity rail mixed ungrouped Unicode icons instead of matching the website's semantic product groups (`Explore`, `Understand`, `Analyze`, `Learn`, `Configure`) with a persistent context breadcrumb bar.
5. **Broken Client-Side Deep Linking & Browser History:** Navigating tabs (`CodeWiki`, `Architecture`, `Blast Radius`, `Hybrid RAG`) did not push `?project=&tab=&file=` into `window.history`, breaking refresh persistence and browser Back/Forward navigation. Plus `website.js` called non-existent `/api/v1/demo/start` before falling back to `/app?demo=1` (instead of canonical `/api/v1/projects/demo`).
6. **Abrupt Onboarding Handoff:** Entering `/app` without an active project dropped users directly into a technical multi-card grid rather than a guided repository onboarding screen aligned with the website narrative.

---

## 2. Structural Repairs Executed

- Extracted canonical palette and semantic tokens into `/static/tokens.css` consumed by all routes (`/`, `/app`, `/docs`, `/github` offline view, branded 404).
- Extracted early-boot synchronous `/static/theme.js` (`window.RepoLensTheme`) loaded in `<head>` across every HTML document, unifying `Light` / `Dark` / `System` preference across all routes without flash.
- Unified Topbar Prism SVG mark, typography, button styling, active project `<select>` switcher, `Workspace Context Breadcrumb`, and 5-group SVG Activity Rail inside `/app`.
- Implemented `window.history.pushState`/`replaceState` + `popstate` handler in `app.js` preserving project, active workspace tab, and inspected file/line across refresh and browser navigation.
- Fixed real demo startup endpoint calls in both `website.js` and `app.js` to use `/api/v1/projects/demo`, canonicalized `/studio` -> `307 /app`, and added branded 404 HTML fallback for unknown browser routes.

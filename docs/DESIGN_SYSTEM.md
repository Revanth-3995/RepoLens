# RepoLens Unified Design System (`tokens.css` & `theme.js`)

## 1. Architecture
Every HTML route served by RepoLens (`/`, `/app`, `/docs`, `/github` offline notice, branded 404) imports two shared foundation assets in `<head>`:

1. **`/static/theme.js`** — Executed synchronously before stylesheet paint to read `localStorage["repolens-theme"]` (`dark` | `light` | `system`, migrating any prior `repolens-site-theme` preference) and write `data-theme="dark|light"` + `data-theme-mode="..."` onto `<html>`, preventing Flash of Unstyled Content (FOUC) and synchronizing changes via `window.RepoLensTheme`.
2. **`/static/tokens.css`** — Single source of truth for palette colors, typography stacks, elevation, radii, brand prism styles, and semantic status tokens mapped cleanly into both `website.css` (editorial spacing) and `style.css` (compact multi-pane engineering Studio).

---

## 2. Core Tokens

| Token | Light Theme | Dark Theme | Role |
|---|---|---|---|
| `--brand-primary` | `#4f46e5` | `#6366f1` | Primary CTAs, active tabs, prism perimeter |
| `--brand-accent` | `#0891b2` | `#22d3ee` | Graph conduits, kickers, focus rings, code accents |
| `--brand-gradient` | `135deg(#4f46e5 -> #2563eb)` | `135deg(#6366f1 -> #3b82f6)` | Primary actions across Website & Studio |
| `--surface-page` | `#f8fafc` | `#050811` | Primary viewport canvas |
| `--surface-panel` | `#f1f5f9` | `#090e1c` | Alternating site sections & secondary controls |
| `--surface-card` | `#ffffff` | `#0d1425` | Cards, panels, modals, topbars |
| `--surface-elevated` | `#e2e8f0` | `#121c33` | Nested cards & hover fills |
| `--surface-rail` | `#edf2f7` | `#070b16` | Studio left grouped activity rail |
| `--text-primary` | `#0f172a` | `#f8fafc` | Headings, active navigation, code titles |
| `--text-secondary` | `#475569` | `#94a3b8` | Supporting prose & secondary metadata |
| `--border-subtle` | `rgba(15, 23, 42, 0.11)` | `rgba(148, 163, 184, 0.16)` | Structural dividers |
| `--status-success` | `#059669` | `#34d399` | Offline-ready & verified badges |
| `--status-warning` | `#b45309` | `#fbbf24` | Diff / staleness / fragility indicators |
| `--status-danger` | `#b91c1c` | `#f87171` | Critical rule findings & error banners |

---

## 3. Shared Identity Components

- **Brand Lockup:** 28x28 geometric hexagonal Prism SVG (`.svg-prism-outer`, `.svg-prism-core`, `.svg-prism-spoke`) paired with `RepoLens` sans-serif tight-tracked wordmark and outline `.brand-tag` pill (`Offline AST`, `Studio`, `Docs`).
- **Typography:** `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` body + `ui-monospace, "Cascadia Code", Consolas, monospace` metadata/symbols.
- **Density Differentiation:** Marketing (`/`) uses editorial rhythm (`clamp(3.8rem, 6.5vw, 5.8rem)` section spacing) while Studio (`/app`) uses high-efficiency 4-column workstation density (`54px` frosted topbar, `92px` 5-group SVG rail, collapsible `258px` Explorer, `minmax(480px, 1fr)` center workspace with context breadcrumb bar, and `388px` Source Inspector).

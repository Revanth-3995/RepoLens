# REPOLENS — PHASE 4
# INDEPENDENT LIVE PRODUCT AUDIT, INTELLIGENCE QUALITY INVESTIGATION, UX RESEARCH & COMPLETE EXPERIENCE REDESIGN PLAN

**Date:** 2026-12-22  
**Repository:** `https://github.com/Revanth-3995/RepoLens`  
**Verified Branch & Commit:** `feat/repolens-transformation` at `4195dbc` + Phase 3 uncommitted local modifications (36 modified tracked files and untracked Phase 3 modules/evidence — preserved untouched)  
**Scope Constraint:** Strictly read-only product, intelligence, browser, and UX audit. Zero production source files, stylesheets, dependencies, databases, or Git commits were modified during Phase 4. All stateful/destructive UI checks ran against an isolated disposable server (`--port 8766 --data-dir %TEMP%\repolens_p4_isolated`).

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Baseline & Verification Integrity](#2-baseline--verification-integrity)
3. [Investigation Methodology & Agent Attribution](#3-investigation-methodology--agent-attribution)
4. [First-Time User Onboarding & Value Communication Audit](#4-first-time-user-onboarding--value-communication-audit)
5. [Complete Live Browser & Multi-Viewport Verification](#5-complete-live-browser--multi-viewport-verification)
6. [Exhaustive Interaction Audit & Broken/Misleading Controls](#6-exhaustive-interaction-audit--brokenmisleading-controls)
7. [Cognitive Overload & Visual Density Audit](#7-cognitive-overload--visual-density-audit)
8. [Overview Experience Audit](#8-overview-experience-audit)
9. [Repository Intelligence Accuracy Audit (5 Repositories)](#9-repository-intelligence-accuracy-audit-5-repositories)
10. [Ask, Hybrid Search & Answer Quality Evaluation (48 Questions)](#10-ask-hybrid-search--answer-quality-evaluation-48-questions)
11. [Explore & Visualization Experience Audit](#11-explore--visualization-experience-audit)
12. [Analyze (Impact & Findings) Experience Audit](#12-analyze-impact--findings-experience-audit)
13. [Docs & Learn Experience Audit](#13-docs--learn-experience-audit)
14. [Contextual Workspace & Shared Selection State Plan](#14-contextual-workspace--shared-selection-state-plan)
15. [External Product & Interaction Design Research (30 Tools)](#15-external-product--interaction-design-research-30-tools)
16. [Visual Design, Theme Parity & Accessibility Audit](#16-visual-design-theme-parity--accessibility-audit)
17. [Three Alternative Product Concepts Evaluated](#17-three-alternative-product-concepts-evaluated)
18. [Recommended Concept Deep Dive & Screen-by-Screen Blueprint](#18-recommended-concept-deep-dive--screen-by-screen-blueprint)
19. [Standalone Visual & Interactive Prototypes](#19-standalone-visual--interactive-prototypes)
20. [Technical Root-Cause Summary (Intelligence + Frontend + Backend)](#20-technical-root-cause-summary-intelligence--frontend--backend)
21. [Prioritized Codex Implementation Handoff (P0–P4)](#21-prioritized-codex-implementation-handoff-p0p4)
22. [Disclosures & Residual Limitations](#22-disclosures--residual-limitations)
23. [Complete Evidence, Data & Screenshot Index](#23-complete-evidence-data--screenshot-index)

---

## 1. Executive Summary

Phase 3 compressed RepoLens's Studio Activity Rail from 15+ flat destinations into **4 primary sections** (`Overview`, `Explore`, `Ask`, `Analyze`) plus **2 secondary sections** (`Docs`, `Learn`) and `Settings`, implemented a deterministic AST explainer (`src/repolens/ask/answer.py`), added an Ollama opt-in draft layer, and wrote unit/integration tests that passed `ruff check`.

**Independent live Phase 4 auditing demonstrates that Phase 3 re-labeled navigation without solving cognitive overload, intelligence signal-to-noise, or panel crowding — and left severe accuracy, theme, responsive, and safety defects in production:**

1. **Navigation collapsed labels, not visible complexity:** Live DOM counts on the real 859-file `Repolens` repository at `1440x900` recorded **107 visible interactive controls** on Overview (`305` total in DOM), **140** on Ask with an answer (`535` total), **188** HUD interactive nodes on Analyze -> Change Impact, and **3,041 unpaginated finding cards** (~15,000+ DOM nodes) on Analyze -> Health & Security causing multi-second UI hangs (`OP_TIMEOUT`).
2. **Simultaneous column crush & hidden drawer controls:** On `Repolens` Docs at `1920x1080`, **5 simultaneous vertical columns** appear side-by-side (`Activity Rail | File Explorer | Docs Index | Prose | Right On-This-Page + Source Files`) with raw `[EXTRACTED_FACT]` / `[STATIC_INFERENCE]` tags and wrapped `↳` glyphs. Worse, at `1024x768` and `390x844`, File Explorer and Source Inspector are hidden by CSS media rules with **no toggle button anywhere in the topbar, Explorer, or workspace chrome** — users can only open them from inside `?tab=settings` (`#btn-toggle-left` / `#btn-toggle-right`), and at `390x844` opening the fixed Explorer drawer **overlaps row 2 of the wrapped topbar**.
3. **Production Intelligence Accuracy Failure (Systematic Tutorial/Doc Pollution + Resolver Blindness):**
   - Across `typer` (`784` files), **15 of 15** Overview Entry Points and **14 of 25** Guided Path steps (`#1–#14`) come from `docs/` and `docs_src/` tutorials (none from `typer/cli.py:main` declared in `pyproject.toml`), because `build_project_card()` sorts `main`/`cli`/`app` candidates alphabetically (`"docs_src." < "typer."`) and truncates at `[:15]`.
   - Across `repolens` (`859` files), **14 of 15** Overview Entry Points come from `corpus/fetch.py` and `docs/**/scripts/*.py`.
   - Across `express` (`216` files), **15 of 25** Guided Path steps come from `examples/*`, and `redis` leaks into the root stack from `examples/`.
   - **Critical bundled demo bug:** Even inside RepoLens's own 5-file bundled `demo_repo`, `python/service.py:handle_api_call -> python/auth.py:authorize_request` is **unresolved** (`imports unresolved python.service -> auth`), causing `"Who calls authorize_request?"` and `"What tests cover authorize_request?"` to falsely report `0 callers` and `0 test links`.
4. **Ask Evaluation (48 Ground-Truthed Questions across 5 Repos):** Only **26 / 48 (54.2%)** produced fully **Correct** answers; **9 (18.8%)** were **Partial/Misleading**, **11 (22.9%)** were **Incorrect**, and **2 (4.2%)** were **Ambiguous without clarification**. Root causes include raw `<p align="center">` / `<img>` HTML leaked from READMEs, missing routing for `"What is the architecture of this repository?"`, concept fallback fabricating plausible code answers for nonexistent symbols (`DjangoMiddlewareAdapter` -> `examples/route-middleware`), weak substring matching silently resolving `"Who calls verify?"` on Typer to `scripts.docs.verify_readme`, and `server.py:1116` reading a nonexistent `"session_symbol"` key instead of `"selected_symbol"`.
5. **Visual, Theme & Destructive Safety Defects:** Architecture Layer Maps and Dependency Graphs render as **pitch-black `#0b1220` slabs in Light Mode** (`architecture.py` and `graph.js` hardcode hex fills). In Learn, **Glossary is broken (`(data.terms || ...).slice is not a function`)**, and all **System Design accordions have empty `<summary>`-only bodies**. On Intake and Learn, **`Delete` project** and **`Reset progress`** fire destructive `DELETE`/`POST` mutations **immediately with zero confirmation**.

**Strategic Recommendation — Concept B (Task-Adaptive Developer Intelligence Workspace):** Retain 100% of RepoLens's deterministic offline AST/graph/BM25/impact engine while replacing the permanently docked multi-column shell with task-adapted workspaces, an overlay **Side Peek Source Inspector** (eliminating prose squeeze), a **unified `Ctrl+K` Search+Ask omnibox**, manifest-first **noise-filtered intelligence** (production vs tests/docs/examples), and progressive disclosure of findings (`Priority` vs `All`) and telemetry (`clean_parse_rate` tucked out of Hero). Complete interactive prototypes for all 3 evaluated concepts live in `REPOLENS_PHASE_4_DESIGN_CONCEPTS/`.

---

## 2. Baseline & Verification Integrity

### 2.1 Verified Workspace & Git State
- **Branch:** `feat/repolens-transformation` at commit `4195dbc` (aligned with `origin/feat/repolens-transformation`).
- **Uncommitted Phase 3 footprint (preserved completely intact):** 36 modified tracked files plus untracked files including `src/repolens/comprehend/source.py`, `tests/browser/*`, `tests/unit/test_phase3_{ollama_security,source}.py`, `REPOLENS_PHASE_3_*.md`, `REPOLENS_PHASE_3_EVIDENCE/`, and `REPOLENS_PHASE_3_EVIDENCE.zip`.
- **Phase 4 cleanliness:** Zero tracked files modified by Phase 4. All Phase 4 outputs reside in `REPOLENS_PHASE_4_INDEPENDENT_PRODUCT_AUDIT.md`, `REPOLENS_PHASE_4_EVIDENCE/`, `REPOLENS_PHASE_4_DESIGN_CONCEPTS/`, and `REPOLENS_PHASE_4_COMPLETE_REVIEW.zip`.

### 2.2 Automated Test & Lint Verification (Observed After Phase 3 State)
| Check | Command | Exit | Observed Result |
|---|---|---:|---|
| Lint (`ruff`) | `ruff check src tests` | `0` | `All checks passed!` |
| Full `pytest` (unfiltered) | `.venv\Scripts\python.exe -m pytest` | `2` | Stops collection on missing optional `numpy` in 3 research modules (`test_phase4_synthetic_e2e.py`, `test_exp_stats.py`, `test_rank.py`) |
| Filtered `pytest` | `.venv\Scripts\python.exe -m pytest --ignore=tests/integration/test_phase4_synthetic_e2e.py --ignore=tests/unit/test_exp_stats.py --ignore=tests/unit/test_rank.py -q --tb=short` | `1` | **3 failures, 2 skipped**: (1) `test_ui_ask_latency_budget_on_100kloc_project`: `synthetic_100kloc_ask_p95_ms=464.37 > 300.0`; (2) `test_paper_numbers_and_check_clean`: missing `matplotlib`; (3) `test_paper_cli_commands`: missing `matplotlib`. |

### 2.3 Live Environment & Test Repositories Audited
| Repo | DB / Server Instance | Files | Functions | Edges | Resolved Parse Rate | Purpose in Phase 4 |
|---|---|---:|---:|---:|---:|---|
| `demo_repo` (bundled) | `:8765` (`demo-a1ab8e0b92`) & disposable ZIP `:8766` | 5 | 10 | 41 | `100.0%` | Multi-lang smoke, Ask follow-up, Quiz, Delete/Rename |
| `Repolens` (local workspace) | `:8765` (`loc-7b9a924ead`) | 859 | 1,782 | 37,298 | `86.15%` | Real multi-viewport browser QA, 3,041 findings, DOM perf |
| `typer` (`bench/dbs/typer` + `corpus/repos/typer`) | CLI / Direct Python Audit | 784 | 2,400 | 38,211 | `99.4%` | Entrypoint/tutorial pollution, 2,151 findings, Ask Q&A |
| `express` (`bench/dbs/express` + `:8766` Intake) | `:8766` live + Direct Audit | 216 | 129 | 14,208 | `100.0%` | Multi-lang JS repo intake, Architecture layers, Ask |
| `gin` (`bench/dbs/gin` + `corpus/repos/gin`) | Direct Python Audit | 130 | 1,370 | 12,975 | `98.5%` | Go language parsing, hotspots, Ask caller/test Q&A |

*(Correction to Phase 3 Evidence Note: Inspection of PNG pixel dimensions showed Phase 3 files named `*-1440.png` in `REPOLENS_PHASE_3_EVIDENCE/` were actually `1920x1080` except `studio-1440.png` and `intake-after-1440.png`, and both `ask-light-1440.png` captures actually displayed `Learn / Lessons & Read` rather than `Ask`. Phase 4 captured fresh verified screenshots across true viewports.)*

---

## 3. Investigation Methodology & Agent Attribution

Phase 4 combined parallel specialized subagents (browser automation, codebase root-cause audit, visual/CSS/a11y audit, and external product research) with coordinator-executed scripts and direct verification:

- **Completed Live Browser Agents (Host-Verified Origins):**
  - `Browser Live QA Investigator` (`4d7e734e-bb98-4236-8e24-e57335f72c92` on `http://127.0.0.1:8765`): Demo workflows, `Ctrl+K`, Browser Back/Forward/Refresh, Landing & `/docs` dark/light/mobile, 859-file `Repolens` full workspace traversal, light/dark parity, `1920x1080` / `1440x900` / `1366x768` / `1280x800` / `1024x768` / `390x844` viewports, control counts, and blob downloads.
  - `Isolated Intake & Destructive QA Tester` (`251f0f4b-7524-4047-9ab6-a032f302b376` on `http://127.0.0.1:8766`): Landing -> empty Intake, `demo_disposable.zip` upload/indexing, local folder intake of `express` (216 files), Learn Quiz checking/export/import/reset, and Rename/Delete persistence tests.
  - `Design Prototype Browser Verifier` (`344cfd74-33fc-4fec-87dc-6534d49b3fa3` on `http://127.0.0.1:8767`): Rendered, clicked through, verified 0 console errors, caught layout bugs (which were fixed and re-verified), and captured screenshots of Concepts A, B, and C across desktop and mobile `390x844`.
- **Completed Specialized Research Agents:**
  - `Phase 3 & Intelligence Quality Auditor` (`79db4aff-debd-4a25-911f-c4259e7d2b2f`): Verified source root causes across `cards.py`, `answer.py`, `router.py`, `explain_file.py`, `architecture.py`, `impact.py`, `rules/engine.py`, `app.js`.
  - `Visual, Responsive & A11y Auditor` (`560be8b3-2ee3-423b-a328-c71a6617394d`): Audited `tokens.css`, `style.css`, `website.css`, `index.html`, `docs.html`, `graph.js`, `architecture.py`, WCAG contrast math, breakpoints, and ARIA/focus gaps.
  - `External UX & Design Researcher` (`8358afc3-9dde-4d01-b837-bf327592054f`): Live web research across **30 developer products and SaaS tools**, scoped directly to RepoLens's zero-CDN vanilla JS/CSS/SVG/FastAPI constraints.
- **Quota Limitation Disclosed:** Three earlier subagent attempts (`45e123fd...`, `971439ae...`, `f1884c1e...`) hit HTTP 429 (`RESOURCE_EXHAUSTED`) before completing; none of their uncompleted outputs were used. Their scopes were re-executed cleanly by fresh subagents (`4d7e734e...`, `251f0f4b...`, `79db4aff...`, `560be8b3...`, `8358afc3...`) and direct coordinator scripts (`intelligence_audit.json`, `ask_48q_eval.json`). No subagent work was fabricated.

---

## 4. First-Time User Onboarding & Value Communication Audit

Walking through RepoLens as a first-time developer reveals clear friction points from Landing -> Intake -> First Workspace:

1. **Landing Page (`/`, `step_40_shot_1.png`, `step_47_shot_1_landing_faq_dark_1440.png`):**
   - **Strengths:** Communicates the privacy/offline positioning clearly, interactive SVG architecture preview updates cleanly on click (`Change Impact` -> `Inspect Impact ->`), FAQ accordions work cleanly, zero console errors, zero horizontal overflow at `390x844`.
   - **Gaps:** Exposes `37` visible interactive controls (`71` total in DOM) including multiple competing CTAs (`Try Demo`, `Open Studio`, `Setup guide`), technical metrics/comparison cards before demonstrating a real repository walkthrough, and a sticky mobile hamburger menu bug (opening the mobile drawer at `390x844` leaves it pinned open when resizing back to `1440x900`).
2. **Broken Link / Route Ambiguity on Docs:**
   - Navigating to `/docs.html` returns **HTTP `404 Not Found`**, while `/docs` returns **HTTP `200 OK`**. Any direct bookmark or link referencing `.html` fails.
3. **Repository Intake (`/app?view=intake`, `step_8_shot_1_iso-intake-empty.png`):**
   - **Empty state friction:** Presents `11` visible standard controls (`Local folder`, `ZIP or folder upload`, `GitHub`, `Try the demo`, `Setup guide`, `Browse...`, `Advanced options`, `Clear managed projects`). Switching tabs sticks across visits (returning to Intake from an open workspace lands on whichever tab — e.g. `ZIP or folder upload` — you last touched rather than Local Folder or Recent Repos).
   - **ZIP staging extra click:** Picking a `.zip` file does NOT start indexing or preview contents automatically — it stages a small card requiring another click on `"Upload & Index"`.
   - **No confirmation on `Delete`:** Recent repository cards put `Rename` (`window.prompt()`) and `Delete` side by side; clicking `Delete` wipes the indexed database immediately with zero modal or `confirm()` guard (`step_59_shot_1_iso-deleted.png`).
   - **Silent 404 recovery:** Opening `/app?project=nonexistent` triggers a `404` on `POST /api/v1/projects/nonexistent/open` and silently redirects to `?view=intake` with zero explanation (`step_166_shot_1_repolens_nonexistent_project_1440.png`).
4. **First Landing in Workspace (`Overview`, `step_53_shot_1_repolens_overview_dark_1440.png`, `step_22_shot_1_iso-express-overview.png`):**
   - Immediately confronts the user with parser telemetry (`clean_parse_rate=100.0%`, `Static test linkage covers 0/36 non-test functions`, `median function cyclomatic complexity=1`) and `15/15` tutorial/script files listed under Entry Points instead of explaining **what the software does** or **which source file to read first**.
   - On `demo_repo`, **42 visible controls** appear immediately; on `Repolens`, **107 visible controls** appear on initial load because Explorer auto-expands top-level directories in `Prod` view (which STILL includes `REPOLENS_PHASE_2_EVIDENCE/`, `REPOLENS_PHASE_3_EVIDENCE/`, `bench/`, `docs/`, `paper/`, `results/`!).

---

## 5. Complete Live Browser & Multi-Viewport Verification

### 5.1 Responsive Viewport Matrix (`Repolens` `loc-7b9a924ead`, 859 files)
*(All measurements observed directly via Chromium DOM telemetry on `http://127.0.0.1:8765`.)*

| Viewport | Screens Checked | Body Width vs InnerWidth | Layout / Panel Behavior Observed | Critical Failures / Hidden Controls | Evidence Shot |
|---|---|---|---|---|---|
| **`1920 x 1080`** | Overview, Docs | `1904.8 <= 1920` (No H-overflow) | Rail `92px`, Explorer `258px` open; Docs renders **5 simultaneous vertical columns** (`Rail \| Explorer \| Docs Index \| Prose \| Right ToC + Source Files`). Overview prose spans ~1536px (>180ch, no `max-width`). | Docs sidebar truncates long folder names; `#top-project-select` capped at `122px` despite huge empty topbar space. | `step_124_shot_1_repolens_overview_1920x1080.png`, `step_137_shot_2_repolens_docs_bench_toc_1920x1080.png` |
| **`1440 x 900`** | Landing, Docs site, All Workspace Tabs (Dark & Light) | `1424.8 <= 1440` (No H-overflow) | Rail `84px` (`<=1480px`), Explorer `226px`; Docs drops `On This Page / Source Files` below fold -> **4 vertical columns**, shrinking reader. Rule `#top-proj-source { display: none; }` (`style.css:2028`) hides repo source label inside Settings! | SVG Layer Map & Graph render **dark `#0b1220` slabs in Light Mode** (`step_102_shot_1/2`). Opening `server.py` (2.7k LOC) or `3,041` Findings causes `OP_TIMEOUT`. | `step_53_shot_1_repolens_overview_dark_1440.png`, `step_102_shot_1_repolens_explore_arch_light_1440.png` |
| **`1366 x 768`** | Overview | `1351.2 <= 1366` (No H-overflow) | **Breakpoint bug confirmed:** `1366 > 1360`, so compact laptop rules (`max-width: 1360px`) do NOT fire! Keeps desktop tracks (`92px` rail, `258px` Explorer -> `pane-center` cramped). | Left Explorer stays permanently locked open without any workspace close/collapse control. | `step_124_shot_2_repolens_overview_1366x768.png` |
| **`1280 x 800`** | Overview | `1264.8 <= 1280` (No H-overflow) | Rail `84px`, Explorer `226px` visible. Rule `<=1360px` hides `.brand-tag` and `#top-proj-langs` (inside Settings!). | Source Inspector (`334px`) wraps its 6 `.btn-compact` buttons onto 2–3 rows. Between `1025–1200px`, `.hide-left`/`.hide-right` overrides are omitted. | `step_124_shot_3_repolens_overview_1280x800.png` |
| **`1024 x 768`** | Overview, Explore, Ask, Docs | `1008.8 <= 1024` (No H-overflow) | Rail `74px` (`y=56.8`). Explorer & Source Inspector are hidden fixed drawers (`expVisible=false`, `srcVis=false`). | **CRITICAL ACCESS BLOCKER:** **Zero toggle buttons exist** in Topbar or Overview/Explore/Ask/Docs to open Explorer or Source Inspector; users must navigate to Settings to toggle panels! | `step_126_shot_1_repolens_overview_1024x768.png`, `step_126_shot_4_repolens_docs_1024x768.png` |
| **`390 x 844`** | Landing, Docs site, Overview, Explore, Ask, Docs, Explorer Drawer | Docs **exhibits horizontal overflow** (visible H-scrollbar) | Topbar wraps into **2 rows** (~100px tall), while `.workspace-grid` hardcodes `height: calc(100vh - 54px)` and fixed drawers hardcode `top: 54px` (`style.css:2092-2100`). | **CRITICAL OVERLAP & ACCESS BLOCKER:** (1) Still no Explorer/Inspector toggle outside Settings; (2) Opening Explorer drawer from Settings **occludes Topbar Row 2** (`Repolens` dropdown, `Search`, `Settings`, `Help` marked `[occluded]`) and `#btn-toggle-left` gets occluded by `.tree-folder-btn`! | `step_145_shot_1_mobile_390_overview.png`, `step_155_shot_1_mobile_390_docs_verified.png`, `step_155_shot_2_mobile_390_drawer_verified.png` |

### 5.2 Navigation, Session State, Downloads & Isolated Intake Checks
- **Browser Back / Forward / Refresh:**
  - `demo_repo`: `Ctrl+K` (7 matches for `auth`), `Escape` close (`dialogVisibleAfterEsc: false`), and Playwright `page.goBack()` across `?tab=design -> ?tab=interview -> ?tab=read` all worked cleanly.
  - `Repolens`: Full `page.reload()` on `?project=loc-7b9a924ead&tab=ask` (`1822 ms`) and `?tab=impact` (`2300 ms`) restored views properly; `Overview -> Ask -> goBack() -> goForward()` worked cleanly.
- **Actual File Downloads Verified:**
  - `Export MD` (Ask) -> downloaded `repolens-qa-session.md` (`647 B`).
  - `Export JSON` (Ask) -> downloaded `repolens-qa-session.json` (`261,464 B`).
  - `Download Offline HTML` (Docs) -> downloaded `Repolens-wiki.html` (`text/html` blob).
  - `Export progress JSON` (Learn) -> downloaded `repolens-learn-progress.json` (`742 B`).
- **Isolated Intake & Stateful Mutations (`:8766`):**
  - `demo_disposable.zip` (`4.5 KB`): Indexed 7 raw files -> 5 indexed files cleanly (`zip-b073de5fc7`).
  - `express` (`216` files): Local folder path intake finished in `8.8s` with **no large-repo confirmation gate**; Overview/Architecture/Ask worked with 0 console errors.
  - `Rename`: Native `window.prompt()` -> `PATCH /api/v1/projects/zip-b073de5fc7` persisted across reload, EXCEPT Overview `<h2>` continues displaying raw ID `zip-b073de5fc7`.
  - `Delete` & `Reset progress`: Both executed destructive backend calls **with zero user confirmation**.

---

## 6. Exhaustive Interaction Audit & Broken/Misleading Controls

*(Status Rubric — **Functional:** `VERIFIED | PARTIAL | BROKEN | BLOCKED`; **Usability:** `CLEAR | CONFUSING | REDUNDANT | UNNECESSARILY VISIBLE | MISLEADING | INACCESSIBLE`)*

| ID | Screen / Surface | Control / Interaction | Expected Behavior | Observed Behavior | Functional | Usability | Recommendation |
|---|---|---|---|---|---|---|---|
| `IX-01` | Learn (`?tab=interview`) | `Glossary` sub-action / view | Render searchable glossary terms | **`(data.terms \|\| data.glossary \|\| []).slice is not a function`**: API returns `data.terms` as an object map, crashing UI view (`step_26_shot_1.png`) | **BROKEN** | **BROKEN** | Normalize `Object.values(data.terms)` in `learn.js`; fix API schema |
| `IX-02` | Learn (`?tab=design`) | Concept & Architecture Accordions (`<details>`) | Expand detailed architecture tradeoff notes | Setting `<details open>` (`▼`) reveals **zero body content** (`innerHTML` has `<summary>` only, `step_30_shot_1.png`) | **BROKEN** | **MISLEADING** | Populate real body explanation nodes or remove empty accordions |
| `IX-03` | Public Docs link | `GET /docs.html` | Open documentation page or redirect | Returns **HTTP 404 Not Found** (`/docs` returns `200 OK`) | **BROKEN** | **CONFUSING** | Add `/docs.html -> /docs` redirect |
| `IX-04` | Workspace `<=1024px` (`1024x768`, `390x844`) | Open File Explorer / Source Inspector from Overview/Explore/Ask/Docs | Accessible header/drawer toggle | **Controls absent** outside Settings; `#btn-toggle-left` / `#btn-toggle-right` live only inside `?tab=settings` | **INACCESSIBLE** | **INACCESSIBLE** | Place synced drawer toggles in topbar/workspace header + auto-collapse cleanly |
| `IX-05` | Workspace `390x844` | Toggle Explorer open (from Settings) | Slide below topbar cleanly | Drawer `top: 54px` overlaps wrapped 2-row topbar; `Repolens` select, Search, Settings, Help become `[occluded]` (`step_155_shot_2`) | **BROKEN** | **CONFUSING** | Dynamic topbar height CSS var or full-height overlay drawer `z-index: 80` |
| `IX-06` | Landing & `/docs` mobile (`390x844`) | Mobile menu button -> resize back to `1440x900` | Responsive close on desktop breakpoint | Expanded mobile menu remains visible/open at desktop width (`step_47_shot_3`) | **PARTIAL** | **CONFUSING** | Reset open mobile drawer on `(min-width: ...)` matchMedia change |
| `IX-07` | Light Theme (`Explore -> Architecture` & `Dependency Graph`) | Toggle Theme -> `Light` | Light background & dark ink diagrams | SVGs keep hardcoded `#0b1220` / `#162032` dark fills — giant black slabs inside white UI (`step_102_shot_1/2`) | **PARTIAL** | **CONFUSING** | Tokenize SVG classes with CSS custom properties across `architecture.py` & `graph.js` |
| `IX-08` | Intake (`Indexed Repositories`) | `Delete` project button | Confirm before destroying DB | Fires `DELETE /api/v1/projects/{id}` **immediately with zero prompt** (`step_59_shot_1_iso-deleted.png`) | **PARTIAL** | **MISLEADING** | Add explicit confirmation dialog naming repo & disk impact |
| `IX-09` | Learn (`Progress`) | `Reset progress` button | Confirm before wiping quiz/reading state | Fires `POST .../reset` **immediately with zero confirmation** | **PARTIAL** | **MISLEADING** | Add confirmation + relocate Export/Import/Reset under overflow `Progress ▾` menu |
| `IX-10` | Deep Link (`?project=nonexistent`) | Open missing/deleted project ID | Show clear error message & recovery link | API returns `404`; UI silently jumps to `?view=intake` with zero error banner (`step_166_shot_1`) | **PARTIAL** | **CONFUSING** | Display non-blocking dismissible banner `"Repository 'nonexistent' was not found"` |
| `IX-11` | `Explore -> Dependency Graph` & `Analyze -> Impact` | Initial default symbol (`Repolens`) | Focus core entrypoint (`pipeline.index_codebase` / `cli.py`) | Graph defaults to minor doc script nodes `add_wide_figure -> set_cols` (`step_59_shot_1`, `step_102_shot_2`) | **PARTIAL** | **MISLEADING** | Rank core production hubs above `docs/` scripts when picking default focus |
| `IX-12` | `Analyze -> Health & Security` | `Scan findings` on `Repolens` | Snappy prioritized risk triage | Renders **3,041 flat finding DOM cards** (~15,000+ buttons), causing `OP_TIMEOUT` hangs; also displays *"Pre-Interview Quality Checklist"* copy (`step_79_shot_1`) | **PARTIAL** | **UNNECESSARILY VISIBLE** | Default to Priority (`critical/major` production only), group/paginate (`25/page`), fix copy |
| `IX-13` | `Docs -> Documentation Explorer` | Click `src` module (`286` files) | Fast module doc view | Heavy DOM build times out / freezes (`OP_TIMEOUT`), `↳` wraps above folder names, raw `[EXTRACTED_FACT]` tags visible (`step_108_shot_3`) | **PARTIAL** | **CONFUSING** | Virtualize/lazy-render large file tables, strip raw inference tags from user prose |
| `IX-14` | Source Inspector | Open large file (`src/repolens/ui/server.py`, 2,771 LOC) | Smooth code reading | Injecting 2,771 table `<tr>` rows degrades browser responsiveness (`OP_TIMEOUT`) | **PARTIAL** | **PARTIAL** | Windowed/chunked code rendering (`<pre>` chunks or virtual scroll) |
| `IX-15` | Topbar & Workspace Shell (`1920px`, `1440px`) | `#top-project-select` & Breadcrumbs | Consistent naming & readable project title | Selector truncated (`max-width: 122px`); Docs breadcrumb reads **`Understand`**; Analyze reads **`Health & Security`**; Settings hides `#top-proj-source` & `#top-proj-langs` (`<=1480/1360px`) | **PARTIAL** | **CONFUSING** | Fix breadcrumbs, widen selector `clamp(140px, 22vw, 260px)`, remove broken Settings hiding rules |
| `IX-16` | Ask (`?tab=ask`) | Submit `"Who calls index_codebase?"`, cite click, `Export MD/JSON` | Accurate static callers + source scroll + downloads | Returns 66 callers (`2.8s`), scrolls Source Inspector, downloads `.md`/`.json` cleanly (`step_65_shot_1`) | **VERIFIED** | **UNNECESSARILY VISIBLE** | Simplify 5-column layout; move `Export`/`Save`/`Clear` into header menu |
| `IX-17` | Command Palette (`Ctrl+K`) | Search symbols & press `Escape` | Filter & restore focus cleanly | Filters accurately; `Escape` restores focus to trigger; lacks keyboard footer legend (`step_108_shot_2`) | **VERIFIED** | **CLEAR** | Unify with Ask (`Tab -> Ask`) + add scope tabs (`All \| Files \| Symbols \| Actions`) |
| `IX-18` | Keyboard & Dropzone (`index.html`, `learn.js`) | Tab/Enter on `#upload-dropzone`, `Ctrl+P` | Dropzone opens picker; shortcuts scoped | `#upload-dropzone` lacks click/Enter handler; `#input-learn-import` uses `hidden` (unfocusable); `learn.js` `p`/`e` keys trigger even with `Ctrl` | **PARTIAL** | **INACCESSIBLE** | Bind `click`/`keydown`, use `.sr-only-input`, guard modifiers in `learn.js` |

---

## 7. Cognitive Overload & Visual Density Audit

*(Note: Measurements below reflect directly observed DOM element counts, CSS layout dimensions, and expert heuristic evaluation — NOT simulated human-user studies.)*

### 7.1 Measured Interface Complexity Baseline (Observed Live at `1440x900`)

| Screen | Repository | Visible Interactive Controls | Total DOM Interactive Nodes | Simultaneous Columns | Permanently Visible Competing Action Clusters | Primary Content Width (% of `1440px`) |
|---|---|---:|---:|---:|---|---|
| **Landing (`/`)** | N/A | 37 | 71 | 1 (Hero + Grid) | Top Nav (6) + Hero CTAs (3) + SVG Nodes (6) + Comparison/FAQ | ~1200px (83%) |
| **Intake (Empty)** | N/A | 11 | ~20 | 1 | Demo CTA + Setup Guide + 3 Source Tabs + Advanced + Clear (`#btn-clear-projects`) | ~960px (67%) |
| **Overview** | `demo_repo` | **42** | 241 | 3 (`Rail \| Explorer \| Center`) | Rail (7) + Explorer filter/pills/tree (10+) + Ask CTA + EP links + Hub links | ~1130px (`1920px` -> 1570px prose) |
| **Overview** | `Repolens` | **107** | 305 | 3 (`Rail \| Explorer \| Center`) | Expanded root folders add ~65 tree buttons above the fold! | ~1130px |
| **Explore (Arch)** | `Repolens` | ~45 | — | 3 | `Arch \| Graph \| Cards` + `Layers ▾` + `Exclude` checkbox + `Render` + `Expand SVG` + `Copy Mermaid` + layer bars | ~1130px (~35% SVG canvas wasted on small edge sets) |
| **Ask (Answered)** | `Repolens` | **140** | **535** | **5** (`Rail \| Explorer \| Saved Chats \| Ask \| Inspector`) | `Contextual Q&A \| Intelligent Search` + Saved Chats banner + Input + `Ask` + 5 chips + 4 cards + Save/Export MD/Export JSON/Clear + Inspector 6 buttons | **~480px (~33%)** squeezed prose! |
| **Analyze (Impact / Findings)** | `Repolens` | **188** HUD (Impact) / **15k+** (3,041 findings) | >15,000 (loaded) | 3–4 | Impact/Health toggle + Filter input + 2 dropdowns + `Exclude` + `Scan` + `Export SARIF` + `Export MD` + 8 checklist items + 3,041 finding cards | ~1130px |
| **Docs (`Wiki`)** | `Repolens` | ~60+ | — | **4** (`1440px`) / **5** (`1920px`) | Explorer + Wiki Index filter/tree + Toolbar (`Reload`, `Order`, `Copy MD`, `Download HTML`, `Exclude`) + `ToC` + `Source Files` | **~436px** text width with Inspector open! |

### 7.2 Systemic Causes of Cognitive Overload
1. **Permanent Docking of Global Explorer + Source Inspector:** Every screen pays a `226px–258px` left tax (`Explorer`) even when reading Overview summaries, configuring Settings, or browsing generated Documentation — and `334px–388px` right tax (`Source Inspector`) the moment any citation is clicked, crushing Ask and Docs down to `33%–38%` screen width.
2. **Duplicate Entry Points for One User Intent:** Finding or asking about code currently splits across Topbar `Quick Open (Ctrl+K)`, Explorer `Filter files or symbols...`, Ask `Contextual Q&A`, Ask `Intelligent Code Search`, and Graph `Focus symbol` — forcing users to pick *how RepoLens retrieves* instead of stating what they want.
3. **Internal Algorithm & Telemetry Surfacing Everywhere:** Users are greeted by `Static · Zero AI`, `clean_parse_rate=86.2%`, `PageRank (PPR)`, `B0/B2/B3/B4/B7`, `3-hop depth`, `[EXTRACTED_FACT]`, and `Pre-Interview Quality Checklist (8 checks)` inside Analyze.
4. **Maintenance Utilities Promoted to Primary Chrome:** `Save session quick chips`, `Import progress JSON`, `Export progress JSON`, `Reset progress`, `Reload Docs`, `Order: Documentation Structure`, `Toggle File Explorer` (locked inside Settings!), and `Exclude fixtures/corpus` (repeated independently on Arch, Graph, Health, Docs!).

### 7.3 Proposed Complexity Reduction Target (`Concept B`)
- **Overview:** Collapse Explorer & Inspector by default (`1` clean centered reading column `max-width: 960px`); demote telemetry into a single collapsed `<details>` bar -> **~12–16 high-signal interactive controls** instead of `107`.
- **Ask:** Merge Search + Ask via unified `Ctrl+K` & composer; collapse `Saved Chats` by default; open Source Inspector as an **overlay Side Peek drawer** -> **~14 visible controls**, preserving full `72ch` prose readability.
- **Analyze:** Default to **`Priority` (`critical/major`, core code only, paginated)** with `All Findings` segmented toggle -> reduces 3,041 unpaginated rows to ~10–25 actionable items immediately.
- **Docs:** 2–3 columns max (`Docs Nav | 72ch Reading Prose | Slim On-This-Page TOC`); strip `[EXTRACTED_FACT]` markers; tuck generation/export into header menu.

---

## 8. Overview Experience Audit

Inspecting `Overview` live across `demo_repo`, `express`, `Repolens`, and `typer` confirms a severe mismatch between what first-time users need and what `Overview` shows above the fold (`step_53_shot_1_repolens_overview_dark_1440.png`, `step_22_shot_1_iso-express-overview.png`):

| First-Time Developer Question | Current RepoLens `Overview` Answer | Verdict |
|---|---|---|
| *"What does this project actually do?"* | Displays generic subtitle `"Repository overview · Start with an entry point or ask a question."` followed by `859 Indexed Files`, `17 Languages`, `15 Entry Points`, `10 Key Hubs (PPR)`, and `"clean_parse_rate=86.2%, Static test linkage covers 228/1441 non-test functions"`! | **FAILS** — README summary isn't synthesized into the Overview Hero card at all! |
| *"Where does execution start / what file do I open first?"* | On `typer`, lists **15/15 tutorial files** (`docs_src/...`). On `Repolens`, lists **14/15 `corpus/fetch.py` & `docs/**/scripts/*.py`**. Zero manifest lookup (`pyproject.toml` `[project.scripts]`, `package.json` `main`/`bin`, `go.mod`). | **MISLEADING** |
| *"How is the codebase organized?"* | Lists top 10 raw `Function PageRank` functions (`Corpus.fetch`, `SourceReader.read_text`, `ts_utils.node_text`) without grouping subsystems or explaining responsibilities. | **PARTIAL** |
| *"What risks or starting questions matter here?"* | Shows a lone blue CTA button `"Ask about this repository"` physically flush (`0px` bottom margin) against the KPI row — zero starter questions, zero subsystem map, zero risk highlights. | **PARTIAL** |

**Concrete Redesign:** Make Overview a zero-jargon **"Repository Briefing"**: (1) **Project Identity & Plain-English Purpose** (sanitized README summary stripping `<p>`/`<img>` HTML tags + verified language/framework pills); (2) **Verified Entry Points & Public APIs** (manifest declarations + core package hubs, excluding `docs/`/`docs_src/`/`examples/`/`tests/`); (3) **Major Subsystems** (3–5 grouped modules with click-to-Explore); (4) **3 Repo-Specific Starter Questions**; and (5) a single collapsed `<details>` **Index Telemetry & Parser Health** bar.

---

## 9. Repository Intelligence Accuracy Audit (5 Repositories)

Every repository in our 5-project suite (`demo_repo`, `typer`, `express`, `gin`, `repolens`) was audited programmatically (`REPOLENS_PHASE_4_EVIDENCE/data/intelligence_audit.json`) and checked against actual source code & package manifests (`pyproject.toml`, `package.json`, `go.mod`).

### 9.1 Quantitative Cross-Repository Intelligence Audit Table

| Repository | Files / Funcs / Edges | Manifest Ground Truth Entry Points | RepoLens Top Entry Points Output | Guided Path (`#1–#25`) Pollution | Findings Total & Noise Breakdown | Key Intelligence Accuracy Verdict |
|---|---|---|---:|---:|---|---|
| **`typer`** | `784` / `2,400` / `38,211` | `pyproject.toml:52`: `[project.scripts] typer = "typer.cli:main"`, public class `typer.Typer` (`typer/main.py:108`) | **15 / 15** are `docs/js/custom.js` or `docs_src/**/tutorial*.py` (**0% precision!**) | **14 / 25** (`#1–#14` inclusive!) are `docs/js/custom.main` & `docs_src/` tutorials! | **2,151** (`0 critical`, `131 major`, `729 minor`, `1,291 info`). **67.5% noise**: `922` in `tests/` + `530` in `docs_src/` + `17` in `docs/` | **FAIL** — Tutorials & docs hijack Entry Points, Architecture (`route_controller`), Guided Path, and 530 findings |
| **`repolens`** | `859` / `1,782` / `37,298` | `pyproject.toml`: `repolens.cli:app`, `ui/server.py:create_ui_app`, `pipeline.py:index_codebase` | **14 / 15** are `corpus/fetch.py` and `docs/**/scripts/*.py` (**6.7% precision**) | `#1` `app.el` (3 LOC DOM helper), `#2` `app.make` (9 LOC), `#5` `create_ui_app` (2,087 LOC, `104.3m` estimate!) | **3,041** (`13 critical`, `672 major`, `1,130 minor`, `1,226 info`) in live UI | **FAIL** — Paper/corpus scripts hijack Entry Points; 3-line JS utilities lead Guided Path |
| **`express`** | `216` / `129` / `14,208` | `package.json` `"main": "index.js"` -> `lib/express.js:createApplication` | **1 / 1**: `lib/express.createApplication.app` (`lib/express.js:37`) (nested closure instead of outer `createApplication`) | **15 / 25** are `examples/*` (steps `#2–#10` all examples!); `#1` is `lib/application.logerror` | **2,123** (`8 critical` — ALL 8 in `test/` & `examples/`, `2,007 info`, `JS-001: 1,786`, `1,609` in `test/`) | **POOR** — `examples/` dominates Guided Path & 8 false `critical` findings; `redis` leaks into root stack from `examples/` |
| **`gin`** | `130` / `1,370` / `12,975` | `gin.go`: `gin.New`, `gin.Default`, `(Engine).Run` | **0** Entry Points detected (misses library `New`/`Default`/`Run` convention!) | **Clean!** Starts at `gin.New`, `gin.(Context).Set`, `binding.mappingByPtr` | Not counted in live UI (`gin_test.go` / `context_test.go` appear as top PageRank modules in Overview!) | **PARTIAL** — Guided Path good, but Overview lists `context_test.go` ahead of router `tree.go` & finds `0` entry points |
| **`demo_repo`** | `5` / `10` / `41` | `python/service.py:handle_api_call`, `python/auth.py:authorize_request`, `go/router.go:DispatchRoute` | **0** Entry Points detected | `python/auth.py` **mislayered as `Docs & Scripts`** in `guided_path_top10`! | **3** info (`ERR-005: 2`, `DEP-006: 1`) | **FAIL** — Cross-file call `handle_api_call -> authorize_request` is **UNRESOLVED**; `auth.py` labeled `Docs & Scripts`! |

### 9.2 Verified Root Causes of Intelligence Pollution
1. **Alphabetical Sort + `[:15]` Truncation (`cards.py:728-737`):** `build_project_card` selects nodes named `("main","__main__","cli","app","serve","Serve","run")`, sorts alphabetically by `qualified_name`, and keeps `[:15]`. `"docs."` and `"docs_src."` always precede `"typer."` and `"repolens."`, wiping out real CLI entry points.
2. **Incomplete Auxiliary Path Filters (`cards.py`, `answer.py:786-843`, `architecture.py:791-868`, `rules/engine.py:148-819`):** `"docs_src/"`, `"examples/"`, `"corpus/"`, and `"REPOLENS_PHASE_*"` are missing from exclusion filters in `build_project_card`, `top_hubs`, `build_guided_learning_path`, `_is_aux_path`, and `_is_noise_file`.
3. **Substring Role Matching Bug (`explain_file.py:45, 73-78, 91`):** `classify_file_roles()` uses Python `in` substring matching instead of token/word boundaries: `"gin" in "logging"` mislabels scripts as `route_controller`; `"cli" in "client"`; `"chi" in "archive"`; `"db" in "stdlib"`. Combined with `_ROLE_TO_LAYER` omitting `"documentation"`, docs scripts end up in **`Presentation & API`**.
4. **Standalone Module Import Blindness (`demo_repo`):** Because `src/repolens/demo_repo/python/` has no `__init__.py` and uses `from auth import authorize_request` (`python/service.py:6`), RepoLens logs `imports unresolved python.service -> auth` and `calls unresolved python.service.handle_api_call -> authorize_request`.
5. **Test-Contaminated Impact Fragility (`impact.py:58-67, 89-165`):** `_file_dependency_maps` skips `EdgeKind.TESTS` but includes `IMPORTS`/`CALLS` edges originating inside `is_test=True` files — making `tests/` artificially inflate `express` (`1,609` findings) and `repolens` fragility scores. Additionally, `min(15.0, max_ccn * 0.5)` rates files with **0 dependants** as `medium` if `CCN >= 14`.

---

## 10. Ask, Hybrid Search & Answer Quality Evaluation (48 Questions)

Every question in `REPOLENS_PHASE_4_EVIDENCE/data/ask_48q_eval.json` was evaluated against ground truth established directly in `demo_repo`, `typer`, `express`, `gin`, and `repolens` source files.

### 10.1 Aggregate Benchmark Metrics (`48` Questions across `5` Repos)
- **Latency (`answer_question`):** `p50 = 248.88 ms`, `mean = 945.16 ms`, `max = 7,026.79 ms` (`Q47` on 859-file `repolens`).
- **Outcome Distribution (`48` questions, evaluated as experienced through UI history/resolution rules):**
  - **Correct:** **26 / 48 (54.2%)** — Accurate intent, symbol/module resolution, and complete evidence-backed answer.
  - **Partial / Misleading:** **9 / 48 (18.8%)** — Right target or intent, but misses resolved edges (`demo_repo`), leaks HTML, omits caveats, or triggers slow noisy matches.
  - **Incorrect:** **11 / 48 (22.9%)** — Wrong target (`docs_src` / `docs/js/custom`), false `"Not found"` on architecture/entrypoints, or fabricated answer on nonexistent/false-premise query.
  - **Ambiguous (Unclarified):** **2 / 48 (4.2%)** — Silently picks 1 weak Tier-4 substring or wrong module instead of asking the user to clarify.

### 10.2 Complete 48-Question Evaluation Log (Summarized by Repo & Verdict)

| ID | Repo | Category | Question | Actual Intent | Latency (ms) | Verdict | Key Evidence / Defect Observed |
|---|---|---|---|---|---:|---|---|
| `Q01` | `demo_repo` | `function_lookup` | Where is `authorize_request` defined? | `DEFINE` | 31.6 | **Correct** | Exact `python/auth.py:28-33`, disambiguates `test_authorize_request_demo` |
| `Q02` | `demo_repo` | `class_lookup` | Where is `TokenVerifier` defined? | `DEFINE` | 2.4 | **Correct** | Exact `python/auth.py:9-20` + docstring + methods |
| `Q03` | `demo_repo` | `callers` | Who calls `authorize_request`? | `CALLERS` | 3.9 | **Incorrect** | **Falsely reports 0 callers!** Misses `handle_api_call` (`python/service.py:13`) due to unresolved `from auth` |
| `Q04` | `demo_repo` | `callees` | What does `authorize_request` call? | `CALLEES` | 301.1 | **Correct** | Accurately lists `digest_payload`, `TokenVerifier.verify`, `__init__` |
| `Q05` | `demo_repo` | `indirect_deps` | Who calls `digest_payload`? | `CALLERS` | 107.2 | **Partial** | Gets direct caller `authorize_request`, misses indirect `handle_api_call` because `Q03` edge is missing |
| `Q06` | `demo_repo` | `tests` | What tests cover `authorize_request`? | `TESTS` | 5.0 | **Incorrect** | Reports `0 static test links` (misses `test_authorize_request_demo -> handle_api_call -> authorize_request`) |
| `Q07` | `demo_repo` | `execution_flow` | How does `handle_api_call` work? | `FLOW` | 7.7 | **Partial** | Explains AST branches & upstream test cleanly, but falsely claims `"no resolved downstream project calls"` |
| `Q08` | `demo_repo` | `follow_up` | `who calls it?` (after `Q01`) | `CALLERS` | 2.7 / UI* | **Partial** | *Bug caught:* CLI `session_target` fails unless UI passes `history[].resolved_target`; UI rewrite works -> hits `Q03` missing edge |
| `Q09` | `demo_repo` | `incorrect_assumption` | Why does `TokenVerifier` use PostgreSQL and Redis? | `CONCEPT` | 548.9 | **Incorrect** | Confidently explains `verify()` without stating PostgreSQL & Redis do NOT exist in `demo_repo` |
| `Q10` | `demo_repo` | `overview` | What does this project do? | `OVERVIEW` | 7.0 | **Correct** | Cleanly summarizes Python/Go/JS demo & modules |
| `Q11` | `typer` | `ambiguous_symbol` | Who calls `verify`? | `CALLERS` | 375.0 | **Ambiguous** | Silently picks single Tier-4 substring `scripts.docs.verify_readme`; zero disambiguation (`len(matches) < 2` bug!) |
| `Q12` | `typer` | `function_lookup` | Where is `get_params_from_function` defined? | `DEFINE` | 178.1 | **Correct** | Exact `typer/utils.py:107-186` + loop/caller summary |
| `Q13` | `typer` | `class_lookup` | Where is `TyperArgument` defined? | `DEFINE` | 78.9 | **Correct** | Exact `typer/core.py:390-565` |
| `Q14` | `typer` | `class_lookup` | What does `Typer` do? | `EXPLAIN` | 226.9 | **Correct** | Exact `typer/main.py:108-1149`, docstring + 6 members |
| `Q15` | `typer` | `entry_points` | What are the main entry points? | `OVERVIEW` | 534.9 | **Incorrect** | Lists `docs_src.app_dir.tutorial001.main` etc. — zero `typer/` CLI entry points! |
| `Q16` | `typer` | `architecture` | What is the architecture of this repository? | `CONCEPT` | 1017.0 | **Incorrect** | Returns **`Not found: architecture repository`** — fails to route repo architecture question! |
| `Q17` | `typer` | `ambiguous_symbol` | Where is `main` defined? | `DEFINE` | 170.3 | **Incorrect** | Picks `docs/js/custom.main` (JS) then `docs_src/` tutorials instead of `typer/cli.py:316`! |
| `Q18` | `typer` | `callers` | Who calls `get_params_from_function`? | `CALLERS` | 1384.9 | **Correct** | Finds 6 direct callers (`get_callback`, etc.) + 2-hop indirect callers + snippets |
| `Q19` | `typer` | `callees` | What does `except_hook` call? | `CALLEES` | 321.0 | **Partial** | Lists unresolved dynamic calls well (`os.getenv`, `rich_utils` missed due to conditional import inside `if HAS_RICH:`) |
| `Q20` | `typer` | `hotspots` | Which functions are the most complex? | `HOTSPOTS` | 98.2 | **Correct** | Ranks `get_docs_for_click` (`CCN=28`), `Context.__init__` (`28`), `TyperOption.get_help_record` (`25`) cleanly |
| `Q21` | `typer` | `nonexistent` | Where is `GraphQLSubscriptionResolver` defined? | `CONCEPT` | 2194.9 | **Correct** | Honest `Not found` (takes 2.19s fallback search first) |
| `Q22` | `typer` | `overview` | What does this project do? | `OVERVIEW` | 464.3 | **Partial** | Renders **`typer — <p align="center">`** raw HTML tag from README + `docs_src` entry points |
| `Q23` | `express` | `function_lookup` | Where is `createApplication` defined? | `DEFINE` | 53.0 | **Correct** | Exact `lib/express.js:36-56` (minor unstripped `/**` comment prefix) |
| `Q24` | `express` | `callees` | What does `createApplication` call? | `CALLEES` | 254.7 | **Partial** | Lists inner closure `app` twice + correctly buckets `app.init`, `mixin`, `Object.create` as dynamic/unresolved |
| `Q25` | `express` | `execution_flow` | How does `createApplication` work? | `FLOW` | 201.7 | **Correct** | Accurately explains closure `app`, return value, caveat |
| `Q26` | `express` | `callers` | Who calls `tryRender`? | `CALLERS` | 148.0 | **Correct** | Exact `lib/application.js:574` call site + snippet |
| `Q27` | `express` | `entry_points` | What are the entry points in this project? | `CONCEPT` | 22.0 | **Incorrect** | Returns **`Not found: entry points project`** (`router` missed `"entry points in this project"`!) |
| `Q28` | `express` | `architecture` | Explain the architecture of Express | `CONCEPT` | 1442.5 | **Partial** | Drops into `CONCEPT` returning `createApplication` + `test/express.json.js` instead of layer/module architecture |
| `Q29` | `express` | `follow_up` | `What does it call?` (after `Q23`) | `CALLEES` | UI* | **Correct** | Works via UI `history[].resolved_target` -> `lib/express.createApplication` (headless API drops it) |
| `Q30` | `express` | `conceptual` | How does Express route HTTP requests? | `CONCEPT` | 1905.0 | **Partial** | Finds `createApplication` then ranks `examples/route-middleware/index.js` above `lib/application.js` / router! |
| `Q31` | `express` | `nonexistent` | Where is `DjangoMiddlewareAdapter` implemented? | `CONCEPT` | 525.7 | **Incorrect** | Does **NOT** report Not Found! Returns `examples/route-middleware/index.andRestrictTo` because `"Middleware"` matched BM25! |
| `Q32` | `gin` | `function_lookup` | Where is `New` defined? | `DEFINE` | 77.8 | **Correct** | Exact `gin.go:215-247` + docstring + 150+ callers |
| `Q33` | `gin` | `execution_flow` | How does `Engine.Run` work? | `CONCEPT` | 1892.2 | **Incorrect** | Fails exact lookup for `Engine.Run` (stored as `gin.(Engine).Run`), falls back and answers **`RunFd`** (`gin.go:635`) instead of **`Run`** (`gin.go:566`)! |
| `Q34` | `gin` | `callers` | Who calls `New` in `gin`? | `CONCEPT` | 1529.9 | **Incorrect** | `Who calls New in gin?` fails `CALLERS` pattern due to `"in gin"` suffix -> answers `ginS.Use`! |
| `Q35` | `gin` | `callees` | What does `RunQUIC` call? | `CALLEES` | 554.0 | **Correct** | Lists 4 Go helpers + `http3.ListenAndServeQUIC` |
| `Q36` | `gin` | `hotspots` | Which functions in `gin` are most complex? | `HOTSPOTS` | 41.4 | **Correct** | `tree.go:findCaseInsensitivePathRec` (`CCN=61`), `getValue` (`60`), `path.go:cleanPath` (`27`) |
| `Q37` | `gin` | `tests` | What tests cover `gin.go`? | `TESTS` | 2684.4 | **Correct** | Finds 177 static tests (`routes_test.go`, `auth_test.go`) with explicit non-runtime caveat |
| `Q38` | `gin` | `overview` | What does this project do? | `OVERVIEW` | 243.1 | **Partial** | Raw `<img align="right" width="159px" src="...">` HTML badge printed literally in summary! |
| `Q39` | `repolens` | `function_lookup` | Where is `index_codebase` defined? | `DEFINE` | 192.4 | **Correct** | Exact `src/repolens/pipeline.py:112-325` + AST summary + 47 callers |
| `Q40` | `repolens` | `callers` | Who calls `index_codebase`? | `CALLERS` | 2600.6 | **Correct** | Exact `66` callers (`16` impl + `50` tests) + call-site snippet |
| `Q41` | `repolens` | `indirect_deps` | Who depends on `answer_question`? | `CONCEPT` | 3086.1 | **Incorrect** | Routed as `IMPORTS` (file lookup) -> fails on function name -> answers `_is_aux_path`! |
| `Q42` | `repolens` | `class_lookup` | Where is `IndexJobManager` defined? | `DEFINE` | 45.5 | **Correct** | Exact `src/repolens/ui/jobs.py:91-438` |
| `Q43` | `repolens` | `ambiguous_symbol` | Who calls `get_view`? | `CALLERS` | 720.2 | **Ambiguous** | Silently picks `_ProjectCacheEntry.get_view` rather than asking whether user meant `_ProjectCacheEntry.get_view` or `_ServerState.get_view` |
| `Q44` | `repolens` | `change_impact` | What breaks if I modify `src/repolens/graph/ir.py`? | `CONCEPT` | 3679.9 | **Incorrect** | Routed as `CONCEPT` instead of Impact lookup -> answers unrelated `check_workspace_staleness`! |
| `Q45` | `repolens` | `conceptual` | How does hybrid search rank results? | `CONCEPT` | 4921.2 | **Correct** | Finds `src/repolens/ask/hybrid_rag.py:hybrid_search` + callers (`api_hybrid_search`, `evaluate_retrieval_systems`) |
| `Q46` | `repolens` | `architecture` | Explain the architecture of RepoLens | `CONCEPT` | 3337.8 | **Incorrect** | Picks `docs/ieee_paper_final/scripts/run_dev_experiments.py:run_fragility_and_architecture` instead of `src/repolens`! |
| `Q47` | `repolens` | `incorrect_assumption` | How does RepoLens send all source code to OpenAI by default? | `CONCEPT` | 7026.8 | **Incorrect** | Returns `_SecurityASGIMiddleware.__call__` (took **7.03s**!) without correcting false OpenAI premise |
| `Q48` | `repolens` | `follow_up` | `What does it call?` (after `Q39`) | `CALLEES` | UI* | **Correct** | Resolves `index_codebase` -> 48 callees cleanly via UI `history[]` rewrite (`server.py` `session_symbol` dead key remains) |

### 10.3 Root Takeaways on Ask vs Hybrid Search vs Quick Open
- **Why users are confused:** Ordinary developers have no idea why `Ask` (`POST /ask`), `Intelligent Code Search` (`POST /search/hybrid` exposing `B0..B7`, `RRF` weighting, language/kind filters), and `Quick Open` (`Ctrl+K` local/server fuzzy match) live in 3 separate places — especially since `Hybrid Search` is superior for exploratory keyword lookups (`Q45`), `Quick Open` is instantaneous for exact file/symbol jumps, and `Ask` should be reserved for structural questions (`callers`, `callees`, `flow`, `impact`, `overview`).
- **Missing Clarification & Scope Guards:** (1) `_disambiguation_payload` requires `len(matches) >= 2`, so 1 weak Tier-4 substring hit passes silently (`verify -> scripts.docs.verify_readme`); (2) Go receiver notation `gin.(Engine).Run` fails `Engine.Run` exact lookup (`Q33`); (3) Questions with trailing prepositional clauses like `"Who calls New in gin?"` (`Q34`) miss the `CALLERS` regex; (4) `Impact` queries (`"What breaks if I modify ..."`) and `Architecture` queries (`"Explain the architecture..."`) fail to route to `learn/impact` or `OVERVIEW`.

---

## 11. Explore & Visualization Experience Audit

Inspecting `Architecture`, `Dependency Graph`, and `Cards` live on `demo_repo`, `express` (`step_24`), and `Repolens` (`step_57_1/2`, `step_59_1`, `step_63_1/2`, `step_102_1/2`):
1. **Canvas Utilization & Dark Slabs in Light Mode:**
   - `architecture.py:556-566` sets a single vertical column at `x=42, width=430` inside a `940px`-wide SVG when node count <= 7, leaving ~50% empty canvas on the right (`source-1440.png` in Phase 3, `explore` on small graphs).
   - Both `architecture.py` and `graph.js` bake dark hex fills (`#0b1220`, `#162032`, `#f1f5f9`), turning Explore visualizations into black rectangles in Light Mode (`step_102_shot_1/2`).
2. **Poor Default Graph Seed on Large Repos:** Focusing `Dependency Graph` without typing a query on `Repolens` rendered 2 minor script helpers (`add_wide_figure -> set_cols`, `step_59_shot_1`) instead of top architectural hubs (`pipeline.index_codebase`), making first impressions feel arbitrary.
3. **Graph Scale & Text Shrinking:** At `1440x900` with both panels docked (`~630px` center width), scaling `viewBox="0 0 1040 680"` shrinks SVG `10.5px` text down to ~6 rendered pixels until the user opens the `Expand SVG` lightbox (`step_63_shot_2`). Meanwhile, clicking a graph node does not preserve a smooth contextual jump without triggering Source Inspector squeeze.
4. **Redundant `Cards` Sub-tab:** `Cards` duplicates information already belonging in `Overview` (project card) and `Source Inspector` / `Explore` (symbol cards), adding 3rd-level sub-tab clutter.

---

## 12. Analyze (Impact & Findings) Experience Audit

Inspecting `Change Impact Analysis` and `Health & Security` on `Repolens` (`step_75_shot_2`, `step_77_shot_1`, `step_79_shot_1/2`, `step_108_shot_1`):
1. **Unactionable Default View in `Change Impact`:** Shows a flat top-30 table ranked by `fragility_score` where `source_reader.py` (`558.75`, only `60` LOC, `CCN=6`), `enums.py` (`470.0`), and `ir.py` (`453.75`) are all labeled red `high`, alongside `"3-hop depth"` and `"Fragility Index"` formulas that don't tell a developer *what breaks if I touch function X right now* or *which tests should run*.
2. **3,041 Unpaginated Finding Cards (`Repolens`) / 2,151 (`typer`) / 2,123 (`express`):**
   - Loading `Health & Security` renders **all 3,041 finding cards into the DOM simultaneously**, creating >15,000 interactive nodes (`Inspect`, `Ask`, `Bookmark/Dismiss`, line links) and hanging browser automation (`OP_TIMEOUT`) — and `87%` of `express` findings are `info` style/lint noise (`JS-001: 1,786` in `test/`), while **all 8 `critical` findings on `express` live in `test/` and `examples/`**!
   - **Misplaced UI Copy:** Header still renders **`Pre-Interview Quality Checklist (8 checks)`** (`step_79_shot_1`), verbatim copy from an earlier Interview prep feature pasted above code quality findings!
   - **Wrong Risk Formula on Isolated Files (`impact.py`):** High-complexity files with **0 dependants** get flagged `medium` solely from `cyclomatic * 0.5`, blurring actual blast radius with local cyclomatic complexity.

---

## 13. Docs & Learn Experience Audit

### 13.1 Docs (`?tab=wiki` & `Documentation Generator`)
Verified live on `demo_repo` (`step_14_shot_1.png`) and `Repolens` (`step_83_shot_1`, `step_108_shot_3`, `step_137_shot_1/2`):
- **5-Column Overcrowding & Stale Breadcrumb:** At `1920x1080`, Docs displays **5 simultaneous columns** (`Rail | Explorer | Docs Index | Prose | Right TOC + Source Files`) and leaves a **6th drawer slot** waiting whenever Source Inspector opens. At `1440x900`, the Right TOC drops below the prose fold (`y=853px`). Breadcrumb still reads **`Repolens / Understand / Documentation Explorer`**.
- **Tree Formatting & Noise Leaks:** `"  ".repeat(depth) + "↳ "` (`studio.js:104`) wraps `↳` onto its own line above indented folders (`step_108_shot_3`). Even with `Exclude fixtures/corpus` checked, `REPOLENS_PHASE_2_EVIDENCE`, `REPOLENS_PHASE_3_EVIDENCE`, `bench`, and `docs` clog the module tree. Clicking `src` (286 files) freezes browser interaction (`OP_TIMEOUT`).
- **Internal Provenance Tags in Reader Prose:** Literal `[EXTRACTED_FACT]` and `[STATIC_INFERENCE]` markers render inside documentation prose (`step_137_shot_2`), reading like an internal compiler log rather than developer documentation.
- **What Works Well (Retain):** Topological dependency ordering, verified `Download Offline HTML` (`Repolens-wiki.html`), and `Copy Markdown` (`Copied bench.md`) work reliably and should be preserved inside a clean 2–3 column reader header menu.

### 13.2 Learn (`Guided Path`, `Lessons & Read`, `Practice Quiz`, `Interview`, `System Design`, `Glossary`)
Verified live on `demo_repo` (`step_16`–`step_34`) and `demo_disposable` (`step_34_shot_1_iso-learn-quiz-checked.png`):
- **Broken Features (Confirming Need for P0 Fix):**
  1. **Glossary is broken (`IX-01`):** `GET /learn/glossary` returns `data.terms` as a dictionary map while the frontend calls `.slice()`, throwing `(data.terms || data.glossary || []).slice is not a function` (`step_26_shot_1.png`).
  2. **System Design accordions are empty (`IX-02`):** Expanding prompts (`Authentication & Session Service`, `API Versioning & Backward Compatibility`) toggles `<details open>` with **zero body text** inside `<details>` (`step_30_shot_1.png`).
- **Unguarded Reset & Toolbar Clutter:** `Import progress JSON`, `Export progress JSON`, `Reset progress`, and `Refresh path` sit in primary top toolbars; `Reset progress` wipes user progress **with zero confirmation**; `#input-learn-import` is keyboard-unreachable (`hidden`).
- **Learning Path Relevance Defect:** On `typer`, steps `#1–#14` are tutorials; on `repolens`, steps `#1–#2` are 3–9 line JS DOM helpers (`app.el`, `app.make`) while `#5` is 2,087-LOC `create_ui_app` (`104.3 min` estimated!). Note also `demo_repo` Quiz answer checking & spaced-repetition adaptive pool **work smoothly** when questions target distinct functions, though line-specific questions (`authorize_request` line 32) can confuse when multiple callees exist in one function.

---

## 14. Contextual Workspace & Shared Selection State Plan

### 14.1 Problem: Permanent Chrome vs Task Context
Currently, RepoLens forces the same global left File Explorer and docked right Source Inspector onto all views, while still losing context when jumping between tabs (e.g., jumping to Analyze -> Change Impact does not auto-focus the symbol you were inspecting in Graph or Ask; `server.py:1116` checks a dead `session_symbol` key).

### 14.2 Proposed Task-Adaptive Panel Matrix (Concept B Model)
| Destination | Left Explorer | Center Primary Stage | Source Inspector | Selection & Deep-Link Persistence |
|---|---|---|---|---|
| **Overview** | Collapsed by default | Centered briefing (`max-width: 960px`): summary, manifest entrypoints, subsystems, starters | Side Peek overlay on click | Clicking any EP/subsystem sets `?file=&line=`, opens **Side Peek** without reflow |
| **Explore** | Visible by default (`Core \| Tests \| Docs` scope pill) | Interactive Subsystem Map / 1–2 Hop Ego Graph / Code view | Side Peek overlay on node/file click (optional **Pin** on `>=1440px`) | `activeSymbol` + `activeFile` stay synced with URL query params & `history.pushState` |
| **Ask** | **Hidden** (replaced by collapsible `Threads` drawer) | Focused 72ch conversation + `@file` / `@symbol` context pill + unified Search hits | **Side Peek overlay** on citation click (preserves chat width!) | `activeFile` / `selectedSymbol` optionally attaches as removable `Scope: @auth.py ×` chip |
| **Analyze** | **Hidden** by default | `Priority` vs `All` findings + Impact Explorer (`What breaks if I edit X?`) | **Side Peek overlay** showing offending lines + callers + tests | Opening Analyze from Source Inspector `Impact` button pre-populates that file/symbol |
| **Docs** | Docs Section Tree (`220px`, noise-filtered) | Clean `72ch` prose + inline SVG + header actions (`Ask`, `Export`) | Side Peek overlay on code link click | Slim sticky `On This Page` ToC on right (`>=1180px` only) |
| **Learn** | **Hidden** | Clean step sequence + interactive lesson/quiz pane; `Progress ▾` overflow menu | Side Peek overlay for *"Study Source"* | Preserves current step; Quiz & Lesson reference the shared `selectedSymbol` |

### 14.3 Shared Client & URL Context Model
Maintain one normalized workspace store `{ projectId, view, tab, file, line, symbolId, scopeMode, filterNoise, navStack[] }` synced via `history.pushState` (`?project=&tab=&file=&line=&symbol=`). Fix `server.py:1116` so backend caches `selected_symbol` consistently alongside frontend `history[]`, and never mutate Explorer/Inspector visibility silently without updating synced Topbar toggle states (`aria-expanded`).

---

## 15. External Product & Interaction Design Research (30 Tools)

Live research conducted across 30 developer tools and SaaS interfaces (constrained strictly to offline zero-CDN vanilla JS/CSS/SVG/FastAPI implementability):

### Cluster A — Minimal Unified Search & Conversational Q&A
1. **Raycast (`raycast.com`)**: Instant deterministic root search with `Tab` escalation to Quick AI (`Ask`). **Adapt:** Unified `Ctrl+K` omnibox where `Enter` opens symbol/file immediately and `Tab` sends the exact query to Ask AI.
2. **Algolia DocSearch Ask AI (`algolia.com`)**: Modal morphing between keyword matches and cited streaming Q&A with starter chips. **Adapt:** Embed starter prompt chips cleanly in `Ctrl+K` / Ask composer.
3. **Perplexity (`perplexity.ai`)**: Numbered clickable superscript citations (`[1]`) + 2–3 deterministic follow-up chips. **Adapt:** Click citation pills to open **Side Peek Source** without squeezing prose.
4. **Cursor (`cursor.com`)**: Inline `@Files` / `@Symbol` scope pills inside chat input. **Adapt:** Reuse RepoLens's indexed symbol list for zero-latency `@` scope mentions.
5. **Sourcegraph & Cody (`sourcegraph.com`)**: `@symbol` AST grounding + pop-out panel toggle. **Adapt:** Grounded AST symbol links + expandable thread width.
6. **Warp (`warp.dev`)**: Discrete collapsible output blocks + `file:`/`sym:`/`risk:` search prefixes. **Adapt:** Structured Ask turns + optional prefix filters.
7. **GitHub Copilot Chat (`github.com`)**: Visible removable active-file context pill (`Context: auth.py ×`). **Adapt:** Eliminates silent scope ambiguity between single-file vs whole-repo questions.

### Cluster B — Command Palettes & Non-Squeezing Contextual Sidebars
8. **Linear (`linear.app`)**: Context-ordered `Ctrl+K` actions + `Spacebar` quick peek + `Ctrl+I` sidebar toggle. **Adapt:** `Spacebar` / click peek on findings & files; `Ctrl+I` toggles Side Peek.
9. **Notion (`notion.com`)**: **Side Peek (`~45%` floating right drawer)** over main reading surface. **Adapt:** Primary pattern eliminating RepoLens's 5-column squeeze across Overview/Ask/Docs/Analyze.
10. **Vercel Dashboard & v0 (`vercel.com`)**: Verb-first `⌘K` actions (`"Inspect Impact"`, `"Export Docs"`) + non-navigating Logs slide-over drawer. **Adapt:** Sub-menu `Backspace` navigation inside `Ctrl+K`.
11. **Datadog (`datadoghq.com`)**: Left facet counts + right slide-over tabbed inspector (`Summary \| Source \| Callers`). **Adapt:** Tabbed Side Peek drawer for deep file/finding inspection.
12. **VS Code (`code.visualstudio.com`)**: Top-right Layout Control icons + `>` action prefix in `Ctrl+K`. **Adapt:** Put Explorer/Inspector toggles directly in top-right chrome, NEVER hidden inside Settings!
13. **JetBrains New UI (`jetbrains.com`)**: Unified `Shift+Shift` dialog with scope tabs (`All \| Files \| Symbols \| Actions`) + compact header (`50–52px`). **Adapt:** Single search dialog replacing 3 separate inputs.
14. **Figma Dev Mode (`figma.com`)**: Structured read-only Properties cards + 1-click copy tokens. **Adapt:** Show Role, Entrypoint, Callers, Tests chips cleanly at top of Side Peek.
15. **GitHub Code View (`github.com`)**: Collapsible Symbols outline jump-list inside code header instead of a permanent column. **Adapt:** Compact symbol dropdown in Side Peek header.
16. **Graphite (`graphite.com`)**: Scoped file tree + overlay stack inspector toggleable with one shortcut. **Adapt:** Keep code canvas unobstructed during exploration.

### Cluster C — Large-Repo Visualizations & Ego Networks
17. **GitDiagram (`gitdiagram.com`)**: Single-screen 8–15 subsystem map with clickable module boxes -> source. **Adapt:** Default Explore view for 700+ file repos before diving into function graphs.
18. **Obsidian Local Graph (`obsidian.md`)**: Active-node **1–2 Hop Ego Network** + hide-noise/tests toggles. **Adapt:** Default Dependency Graph depth to `1 hop`, hub-seeded on real entry points (not `add_wide_figure`!).
19. **CodeSee / React Flow Patterns (`reactflow.dev`)**: Collapsible folder super-nodes + minimap in lightbox. **Adapt:** Directory clusters in `graph.js` for repos >150 nodes.
20. **Railway (`railway.com`)**: Spatial architecture cards + non-navigating node Inspector drawer. **Adapt:** Node click opens Side Peek without losing canvas zoom/pan state.
21. **Supabase Studio (`supabase.com`)**: Entity cards showing key exports + 1-click *"Explain"* bridge to chat. **Adapt:** Node card quick action (`Peek Source` / `Ask AI`).

### Cluster D — Clutter-Free Documentation & Generation
22. **DeepWiki (`deepwiki.com`)**: Clean 2-col wiki reader + inline diagrams + integrated Ask bar. **Adapt:** Default Docs to `Module Tree + 72ch Reading Pane`.
23. **Mintlify (`mintlify.com`)**: Strictly capped 3 columns (`Left Nav | Prose | Right On-This-Page`), zero generator forms beside prose. **Adapt:** Move Doc Generator / Export into compact article header bar.
24. **Stripe Docs (`stripe.com`)**: Inline per-section *"Ask about this section"* & *"Copy Markdown"* micro-actions. **Adapt:** Contextual actions on Docs headers.
25. **Postman (`postman.com`)**: Quiescent `40px` right utility icon rail expanding on demand. **Adapt:** Secondary tools (`Generator`, `Diff`, `History`) stay tucked until clicked.

### Cluster E — Dense Triage (`3,041` Findings) & Onboarding Clarity
26. **Semgrep (`semgrep.dev`)**: Segmented **`Priority Findings`** (default) vs **`All Findings`** + slide-over code drawer. **Adapt:** Critical fix for `Repolens` 3,041 / `typer` 2,151 findings overload.
27. **Sentry (`sentry.io`)**: Grouped error categories + dimmed test/vendor noise + slide-over trace drawer. **Adapt:** Group rules by rule ID/module with expandable accordions & pagination (`25/page`).
28. **CodeRabbit (`coderabbit.ai`)**: Top-level plain-English walkthrough summary before collapsed `<details>` findings. **Adapt:** Plain-English Repo Briefing leading `Overview` and `Analyze`.
29. **Greptile (`greptile.com`)**: Impact phrased as human consequences (*"Used by 18 files across 4 modules"*) rather than raw formulas. **Adapt:** Replace cryptic `fragility_score=558.75` jargon with clear blast-radius callouts.
30. **SonarCloud / Code Climate (`sonarsource.com`)**: Grade/health summary upfront, parser telemetry hidden. **Adapt:** Collapse `clean_parse_rate` and raw edge counts into `<details>` Index Telemetry.

---

## 16. Visual Design, Theme Parity & Accessibility Audit

Verified directly against `src/repolens/ui/static/{tokens.css,style.css,website.css,index.html,docs.html,graph.js}` and `src/repolens/learn/architecture.py`:

### 16.1 Theme Parity & Contrast Ratios (WCAG 2.1 AA Fails)
- **Dark SVG Slabs in Light Mode (`graph.js:236,250,347-372`, `architecture.py:572-666`, `style.css:1796,1971`):** Hardcoded `#0b1220`, `#162032`, `#1e293b`, `#f1f5f9` cause both Architecture maps and Dependency graphs + SVG Lightbox to render black in Light Mode (`step_102_shot_1/2`).
- **Measured Contrast Failures:**
  - `.btn-link` (`style.css:328`): `--accent` (`#6366f1`) on `--surface-card` (`#0d1425`) = **4.11:1** (fails WCAG AA 4.5:1 for normal text). Fix: use `--accent-ink` (`#a5b4fc`, **9.21:1**).
  - `.btn-primary` in dark mode: `#ffffff` on `#6366f1` = **4.47:1** (just below 4.5:1!). Fix: `#4f46e5` primary fill (**6.29:1**).
  - `--text-dim` (`#64748b`): **3.86:1** on `#0d1425` dark, **4.34:1** on `#f1f5f9` light.
  - Light-mode `.src-row.hl`: `#fef08a` background with `#15803d` (`.src-str`) = **4.31:1** and `#64748b` (`.src-cmt`) = **4.09:1**.
- **Typography & Micro-Labels:** No base font-size set on `html`/`body` in `style.css`; `.rail-group-label` drops to `0.62rem` (`9.9px`) and `0.56rem` (`9.0px` on `<=720px`); `.overview-wrap`, `.learn-card`, and `.docs-article` (`website.css:2001`) have zero `max-width` prose measure (`>105–180ch` lines on wide screens).
- **Zero Gap & Icon Mismatch:** `#overview-body > .btn-primary` (`app.js:2238`) touches the top KPI card with `0px` margin; Overview uses Unicode `⌂` (`index.html:344`) while sibling rail items use crisp `16x16` stroke SVGs; Source Inspector's 6 `.btn-compact` buttons wrap 2–3 rows; `:focus-visible` mixes cyan (`style.css:21`) on links with indigo (`style.css:2606`) on buttons/inputs.

### 16.2 Keyboard & ARIA Accessibility Failures
1. **Tabs (`index.html:425-455`, `app.js:633-672`):** `#studio-tab-bar` has `role="tablist"` without `role="tab"`, `aria-selected`, `aria-controls`, or `ArrowLeft`/`ArrowRight` navigation.
2. **Upload Dropzone & File Input (`index.html:92, 898-901`):** `#upload-dropzone` (`role="button" tabindex="0"`) binds drag/drop only — **no `click` or `Enter`/`Space` keyboard handler**; `#input-learn-import` is `hidden` (`display: none`, unreachable by Tab).
3. **Modals & Lightbox (`help-modal`, `models-modal`, `wiki-modal`, `quick-open-modal`, `svg-lightbox`):** Missing focus traps, `Escape` consistency (`app.js:2785` bypasses `closeQuickOpen()` focus restore when hitting `Esc` at document level, though Playwright captured focus restore from Quick Open internal handler on `#top-project`? Wait: `step_108` returned focus to `Search...`, yet document-level Esc in `app.js:2785` hides modal without restoring focus when input isn't focused!), and missing `aria-label` on `#btn-close-left-drawer` / `#btn-close-right-drawer`.
4. **Global Key Hijack (`learn.js:1234-1242`):** Bare `p`/`e` listeners fire even with `Ctrl`/`Meta` (`Ctrl+P` Print!) and outside `tab-read`.

---

## 17. Three Alternative Product Concepts Evaluated

*(Evaluated against RepoLens's constraints: zero-CDN vanilla JS/CSS/SVG/FastAPI, deterministic offline accuracy first, effortless first-time onboarding, full retention of deep analysis power.)*

| Evaluation Criterion | **Concept A — Refined 4+2 Studio** (`concept-a-refined.html`) | **Concept B — Task-Adaptive Intelligence Workspace** (**RECOMMENDED**, `concept-b-task-adaptive.html`) | **Concept C — Spatial Code + Copilot Workbench** (`concept-c-unified-canvas.html`) |
|---|---|---|---|
| **Product Philosophy** | Incremental cleanup of current 4+2 sidebar Studio (`Overview \| Explore \| Ask \| Analyze` + `Docs \| Learn`). | Maximize value per task: every screen adapts chrome to its reading/visual/triage job; Inspector becomes non-squeezing Side Peek. | Always-on IDE workbench pairing multi-tab code buffers + inline call lenses with a pinned right Ask/Impact copilot. |
| **Navigation & Panel Model** | Fixed 76px vertical Activity Rail; collapsible left/right docked panes controlled via explicit topbar buttons. | Minimal 52px topbar + unified `Ctrl+K` omnibox (`Search + Tab->Ask`); Explorer open only on Explore; Floating Side Peek drawer everywhere. | Left File/Risk/Ego rail + Center multi-buffer editor/canvas tabs + Permanent right Copilot/Blast Radius panel. |
| **First-Time Onboarding** | Good — cleaner Overview, still retains persistent IDE rail framing. | **Best** — centered full-width Repository Briefing (`max-width: 960px`) with zero distracting panels. | Steep — feels like a full IDE immediately; intimidating for PMs/students/newcomers. |
| **Experienced Developer Speed** | Familiar, slightly constrained when docked right panel narrows center. | **Strong** — `Ctrl+K` (`All\|Files\|Symbols\|Actions`), `@file` Ask scoping, Depth 1–2 Ego Graph, Pin-able Side Peek on `>=1440px`. | **Highest** for multi-file code + live impact debugging on large monitors (`>=1440px`), weak on `<=1280px` & mobile. |
| **Cognitive Overload Reduction** | Moderate (cuts control count ~45%). | **Highest** (cuts visible controls ~75–85% cleanly without hiding capability; zero prose crushing). | Low on small screens (permanent 3-pane density). |
| **Implementation Complexity (on current FastAPI + JS)** | **Low** — mostly CSS/HTML + JS panel toggle fixes. | **Medium (High ROI)** — clean incremental refactor of `index.html`, `style.css`, `app.js`, `studio.js` using native DOM/CSS. | **High** — requires buffer tab manager, inline code lenses, and mobile fallback rewrite. |

**Recommendation: Adopt Concept B (Task-Adaptive Developer Intelligence Workspace)** — retaining Option A's 4+2 conceptual categories (`Overview`, `Explore`, `Ask`, `Analyze` + `Docs`, `Learn`), while transforming container geometry, search/ask entry, and progressive disclosure into Concept B.

---

## 18. Recommended Concept Deep Dive & Screen-by-Screen Blueprint

1. **Unified Chrome & Omnibox (`52px` Topbar):**
   - `RepoLens` mark + readable Repository Switcher pill (`max-width: clamp(140px, 22vw, 260px)`, showing project name, never raw ID) + clean horizontal Workspace Nav (`Overview | Explore | Ask | Analyze` + subtle divider + `Docs | Learn`) + central `Search files, symbols or press Tab to Ask... (Ctrl+K)` omnibox + Theme toggle + `+ Open Repo` + `Settings` utility icon.
   - Top-right / context toggles for Left Tree & Side Peek Drawer sit visibly on screens that use them (NEVER buried inside Settings).
2. **Overview (`max-width: 960px`, zero left/right panel tax):**
   - **Hero Briefing Card:** Sanitized plain-English purpose from README + manifest (`pyproject.toml`/`package.json`/`go.mod`), verified stack badges, primary `"Ask about <repo>"` & `"Explore Map"` actions.
   - **2-Column Core Intel:** Left = **Verified Execution Entry Points** (tutorials/tests/docs filtered out strictly); Right = **Major Subsystems** (3–5 grouped modules).
   - **3 Repo-Specific Starter Questions** -> clicking opens Ask pre-filled & executed.
   - **Collapsed `<details>` Index Telemetry:** Holds `clean_parse_rate`, node/edge counts, and test linkage stats.
3. **Explore (2-Column `Files [Core | Tests | Docs]` + Interactive Visual Canvas):**
   - Segmented switch between **`Subsystem Map`** (clickable directory super-nodes for 700+ file repos) and **`Ego Neighbourhood (1-hop / 2-hop)`** (defaults to top hub/entrypoint, respects Light/Dark CSS tokens, node click opens **Side Peek** without crushing canvas). Retire redundant `Cards` sub-tab cleanly (absorb symbol summary into Side Peek header metadata).
4. **Ask (Unified Search + Conversational Thread):**
   - One entry box supporting `@file`/`@symbol` chips and segmented toggle (`Ask Answer | Exact Code Matches`); `Saved Chats` collapsed by default into `"Show History"`; `Save / Export MD / Export JSON / Clear` consolidated into one compact header menu.
   - Answers lead with **concise grounded conclusion + inline numbered citations `[1]`** (opening Side Peek on click), tucking ambiguity notices and raw retrieval traces under a collapsible `<details>` toggle.
5. **Analyze (Actionable Triage & Blast Radius):**
   - Segmented default **`Priority Risks`** (critical/major in non-test/non-doc code, deduplicated) vs **`All Findings`** (grouped by rule/module, paginated `25/page` — zero 3,041-node DOM freezes!). Remove misplaced *"Pre-Interview Quality Checklist"* copy. Pair with contextual **"What breaks if I edit X?"** Impact selector synced with active symbol.
6. **Docs & Learn (Clutter-Free Reading & Path):**
   - **Docs:** Maximum 3 columns (`Docs Nav (noise-filtered) | 72ch Reading Prose | Slim Sticky ToC` on `>=1180px`), strip `[EXTRACTED_FACT]`/`[STATIC_INFERENCE]` tags, wrap large module file tables lazily, tuck `Generate / Reload / Copy MD / Export HTML` into article header bar.
   - **Learn:** Production-first sequence (`Continue Step X/Y` primary button), move Export/Import/Reset JSON behind confirmed `Progress ▾` overflow menu, repair `Glossary` map/array normalization and empty `System Design` accordions.
7. **Floating Side Peek Inspector Drawer:**
   - Slides over right viewport (`width: min(500px, 92vw)`, `Esc` & scrim dismiss) with file path, Role/Callers/Tests badges, compact single-row action bar (`Ask AI`, `Impact`, `Close`), optional Pin toggle at `>=1440px`, and windowed/chunked line rendering for 2,000+ LOC files.

---

## 19. Standalone Visual & Interactive Prototypes

All three standalone prototypes live completely separate from production code in `REPOLENS_PHASE_4_DESIGN_CONCEPTS/` and were rendered, interacted with, and visually verified in Chromium via `http://127.0.0.1:8767` (**0 console errors across all 3**):

- **[`concept-a-refined.html`](REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-a-refined.html)** — Refined 4+2 Studio (`typer` + `demo_repo` dataset switch, dark/light toggle, `Ctrl+K`, explicit Explorer/Inspector topbar toggles). *(Caught & fixed initial `#shell.hide-left` CSS Grid column shift + KPI truncation; verified in `step_67_shot_1_concept-a-overview-fixed.png`.)*
- **[`concept-b-task-adaptive.html`](REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-b-task-adaptive.html)** — **Recommended** multi-screen prototype covering Intake modal, Overview, Explore (Subsystem Map + 1–2 hop Ego toggle), Ask + collapsible history + Floating Side Peek drawer, Analyze (`Priority` vs `All`), Docs 3-col reader, Learn sequence, Unified `Ctrl+K` Palette (`Tab -> Ask`, `All | Files | Symbols | Actions`), Dark/Light modes, and `390x844` responsive mobile (`0` horizontal overflow; fixed initial mobile topbar wrap & `.top-r` positioning, verified in `step_82_shot_1/2_concept-b-*-final.png`).
- **[`concept-c-unified-canvas.html`](REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-c-unified-canvas.html)** — Alternative split Code + Copilot Workbench with multi-buffer tabs, inline call-lens annotations, Architecture Canvas buffer, and docked right Ask/Blast Radius co-pilot. *(Caught & fixed `.cite` default white button fill contrast bug; verified in `step_71_shot_1_concept-c-workbench-fixed.png`.)*

---

## 20. Technical Root-Cause Summary (Intelligence + Frontend + Backend)

| Defect | Exact File & Line Reference | Mechanism |
|---|---|---|
| Tutorial/script Entry Point hijack | `src/repolens/comprehend/cards.py:728-737` | Alphabetical sort of generic `main`/`cli`/`app` names places `"docs_src."` / `"docs."` / `"corpus."` ahead of `"typer."` & `"repolens."` before `[:15]` slice. |
| No manifest entry point extraction | `src/repolens/comprehend/cards.py` | Ignores `[project.scripts]` (`pyproject.toml`), `"main"`/`"bin"` (`package.json`), and Go root `main`/exported constructors (`gin.New`). |
| Wrong file roles & layers | `src/repolens/learn/explain_file.py:45,73-78,91`; `architecture.py:33-47,791-868` | Substring `in` matches (`"gin" in "logging"`, `"cli" in "client"`) + missing `"documentation"` key in `_ROLE_TO_LAYER` puts docs scripts in `Presentation & API`; `guided_path` omits `"docs_src/"`. |
| Unresolved `demo_repo` call edge | `src/repolens/demo_repo/python/service.py:6,13` | `from auth import authorize_request` stays `imports unresolved python.service -> auth` because `demo_repo/python/` lacks package resolution fallback for sibling `.py` imports. |
| Weak substring silent Ask hijack + dead `session_symbol` | `src/repolens/ask/answer.py:58-115,410-431,1257`; `ui/server.py:1116` | `_disambiguation_payload` requires `len >= 2`, letting 1 Tier-4 substring hit answer silently (`verify -> verify_readme`); `CONCEPT` fallback answers nonexistent symbols; `server.py:1116` checks `ans.get("session_symbol")` while `answer_question` returns `selected_symbol`. |
| Test/doc contamination in Findings & Impact | `src/repolens/learn/rules/engine.py:148-256`; `impact.py:58-67,89-165` | `_is_noise_file` omits `docs/`/`docs_src/`; `infer_layers(graph)` omits `exclude_noise`; `_file_dependency_maps` tracks `IMPORTS`/`CALLS` from `is_test=True` files; isolated `CCN>=14` files rated `medium`. |
| Glossary & System Design UI bugs | `src/repolens/ui/static/learn.js` & API `/learn/glossary`, `/learn/design` | Frontend calls `.slice()` on object-map `data.terms`; `/learn/design` emits empty accordion items (`<summary>` only). |
| Dark SVGs in Light Mode | `src/repolens/learn/architecture.py:572-666`; `static/graph.js:236-372`; `style.css:1796,1971` | Inline/hardcoded dark hex colors (`#0b1220`, `#162032`, `#f1f5f9`) ignore `data-theme="light"`. |
| Mobile overlap, inaccessible drawers & DOM freeze | `src/repolens/ui/static/style.css:2028-2155`; `index.html:1009-1010`; `app.js:563,585-621` | Drawer toggles live only in `#tab-settings`; `1366px` misses `<=1360px`; `top: 54px` collides with wrapped 2-row topbar; rendering 3,041 finding cards / 2,771-LOC tables unpaginated locks DOM; `isExploreSub`/`isLearnSub` permanently false. |

---

## 21. Prioritized Codex Implementation Handoff (P0–P4)

### P0 — Critical Functional, Data Safety & Trust Fixes (Must Fix First)
1. **Fix `demo_repo` Sibling Python Import Resolution & Resolver Coverage:** Ensure sibling `.py` imports in non-`__init__.py` directories (`demo_repo/python/service.py -> auth.py`) resolve to module/function edges (`handle_api_call -> authorize_request`, `test_authorize_request_demo -> authorize_request` 2-hop test link) with unit test assertions.
2. **Eliminate Tutorial/Docs/Example Pollution in Intelligence:**
   - Parse real manifests (`pyproject.toml` `[project.scripts]`, `package.json` `main`/`bin`, Go/Java root entrypoints) and rank production code (`!is_noise_path`, excluding `docs/`, `docs_src/`, `examples/`, `corpus/`, `bench/`, `tests/`, `REPOLENS_PHASE_*`) strictly ahead of examples/tutorials in `cards.py`, `architecture.py`, `impact.py`, `rules/engine.py`, `answer.py`, and Explorer `"Prod"` view.
   - Replace substring `in` matching in `explain_file.py:classify_file_roles` with word/segment-boundary regexes and map documentation cleanly to `"documentation"` layer.
   - Add regression tests verifying `typer` entry points lead with `typer.cli:main` (not `docs_src`), `express` leads with `index.js`/`lib/express.js` (not `examples/`), and `repolens` leads with `src/repolens` (not `corpus/fetch.py`).
3. **Repair Broken Flows (`Learn` & Routes) & Destructive Confirmation Guards:**
   - Fix Glossary (`/learn/glossary` array contract + `learn.js` guard), populate or remove empty `<details>` bodies in `System Design` (`/learn/design`), add `/docs.html -> /docs` redirect, and render visible error banner when opening `?project=<missing>`.
   - Add explicit confirmation modals before `DELETE /api/v1/projects/{id}` and `POST .../learn/progress/reset`; replace raw `window.prompt()` Rename with inline/accessible modal and update Overview `<h2>` to show `project.name` (not raw ID).

### P1 — High-Impact Ask Precision, UX Simplification & Responsive Layout
4. **Harden Ask Routing, Clarification & Anti-Hallucination Guards:**
   - Route `"architecture of this repository"`, `"entry points in this project"`, `"What breaks if I modify <path>"`, and trailing-clause queries (`"Who calls New in gin?"`) accurately; normalize Go receiver names (`Engine.Run` -> `gin.(Engine).Run`).
   - Require clarification chips when only weak Tier-4 substring matches hit (`len == 1`, `verify -> verify_readme`) or multiple same-weight symbols clash (`get_view`); strip HTML tags (`<p align="center">`, `<img>`) from README summaries; return strict `Not Found` when nonexistent symbols lack exact/package evidence (`Q31 DjangoMiddlewareAdapter`) and flag missing entities on false-premise questions (`PostgreSQL`/`Redis`/`OpenAI`).
   - Unify `selected_symbol` / `session_symbol` contract between `answer.py` and `server.py:1116`.
5. **Convert Workspace to Concept B Task-Adaptive Shell + Side Peek Inspector:**
   - Place Explorer & Side Peek toggles visibly in topbar/workspace chrome (never hidden inside Settings!); auto-hide Explorer on Overview, Ask, Analyze, Settings, Learn.
   - Convert Source Inspector to a non-squeezing overlay **Side Peek Drawer** (with optional Pin on `>=1440px`), collapsing Docs from 5–6 columns down to 2–3 readable `72ch` columns and giving Ask full reading width.
   - Collapse `Saved Chats` by default, replace Ask's 5-button toolbar + welcome card bloat with a unified composer + context chip (`@file`), and add `@`/`Tab` Ask escalation into `Ctrl+K`.
6. **Fix `1366x768`, `1024x768` & `390x844` Mobile Breakpoints + Light/Dark SVG Tokens:**
   - Lower compact laptop breakpoint to `max-width: 1400px`, use dynamic `--topbar-h` / full-height `z-index: 80` overlay drawers on mobile (`390x844`), close mobile landing/docs menus on desktop resize, and remove broken Settings metadata hiding rules (`style.css:2028,2051,2069`).
   - Tokenize `architecture.py` and `graph.js` SVG fills/strokes via CSS variables so Light Mode diagrams match page theme cleanly.

### P2 — Large-Repo Scalability, Finding Triage & Overview Briefing
7. **Eliminate DOM Freezes (`OP_TIMEOUT`) on 800+ File Repos:** Paginate/virtualize `Health & Security` findings (`25/page`, default **`Priority`** filter hiding `info` & `tests/`/`docs_src/`), virtualize/chunk Source Inspector tables (`server.py` 2,771 LOC), and lazy-render large Docs module tables (`src` 286 files).
8. **Upgrade `Overview` to Plain-English Repository Briefing:** Lead with sanitized README + manifest summary, verified Entry Points, Major Subsystems, and 3 Starter Questions; collapse `clean_parse_rate` / edge stats into `<details>`; fix `0px` CTA margin.
9. **Remove Internal Leaks & Improve Triage Precision:** Remove `"Pre-Interview Quality Checklist"` copy from Analyze, strip `[EXTRACTED_FACT]`/`[STATIC_INFERENCE]` tags from Docs prose, wrap `↳` via CSS indent instead of literal glyphs, fix breadcrumbs (`Docs` -> `Repolens / Docs`, `Analyze` -> `Repolens / Analyze`), and seed default Dependency Graph on core hub rather than `add_wide_figure`.

### P3 — Accessibility & Visual Polish
10. Implement full WCAG AA contrast fixes (`--accent-ink` `#a5b4fc` for dark links, `#4f46e5` dark primary buttons, lighten `--text-dim`), ARIA `role="tab"` + roving arrow keys, keyboard `Enter`/`Space` on dropzone, modal focus traps + `Escape` focus restoration, `learn.js` modifier guards, and consistent `16x16` stroke SVG Overview icon.

### P4 — Progressive Advanced Exposure & Optional LLM Enhancements
11. Keep retrieval benchmarks (`B0..B7`), RRF weights, SARIF export, and Ollama endpoint configuration tucked cleanly inside Command Palette `>` actions and collapsed Settings Accordions (`Advanced Engine & Model Config`), preserving 100% deterministic offline operation by default.

---

## 22. Disclosures & Residual Limitations

- **Zero Production Edits:** Verified strictly read-only on production code, styles, and databases; only isolated `%TEMP%\repolens_p4_isolated` and Phase 4 report/evidence/concept directories were written.
- **Browser Environment:** Browser QA ran directly against live FastAPI (`:8765`, `:8766`, and prototype server `:8767`) using Antigravity's Chromium `webview_browser` with host-verified origins and real file downloads (no stubbed CDP history).
- **Untested / Optional Integrations:** GitHub OAuth flow beyond unauthenticated status panel and live Ollama LLM synthesis (`--ollama-url` with a running model server) were not executed end-to-end because neither external GitHub credentials nor a local Ollama daemon were configured in this environment (classified `BLOCKED` by missing external service/credentials, consistent with Phase 4 instructions). Full `pytest` research suites requiring `numpy` and `matplotlib` were skipped/reported transparently in Section 2.2.
- **Heuristic vs User Study Distinction:** Control counts, DOM widths, contrast ratios, latency percentiles, and 48-question benchmarks are empirical measurements; usability classifications and Concept B projections reflect expert product/UX synthesis backed by live inspection and 30 external references rather than formal human-subject testing.

---

## 23. Complete Evidence, Data & Screenshot Index

### 23.1 Machine-Readable Audit Data (`REPOLENS_PHASE_4_EVIDENCE/data/`)
- `REPOLENS_PHASE_4_EVIDENCE/data/intelligence_audit.json` — 5-repository (`demo_repo`, `typer`, `express`, `gin`, `repolens`) intelligence metrics, Entry Points accuracy, Guided Path pollution counts, Findings severity/directory/rule breakdowns, and hub/fragility samples.
- `REPOLENS_PHASE_4_EVIDENCE/data/ask_48q_eval.json` — Full 48-question Ask evaluation log (`router_intent`, `actual_intent`, `latency_ms`, `answer_summary`, `disambiguation`, `caveats`, ground truth).

### 23.2 Live Application Screenshots (`REPOLENS_PHASE_4_EVIDENCE/screenshots/`)
- **`demo/` (17 PNGs — `demo_repo` `1440x900` dark):** Overview (`step_2_shot_1`), Ask + Source Inspector + citation scroll + follow-up (`step_6_shot_1`–`step_12_shot_1`), Docs (`step_14_shot_1`), Learn / Practice Quiz / Interview (`step_16_shot_1`–`step_24_shot_1`), Broken Glossary (`step_26_shot_1`), Empty System Design accordions (`step_28_shot_1`, `step_30_shot_1`), `Ctrl+K` Palette (`step_32_shot_1`), Browser Back (`step_34_shot_1/2`).
- **`isolated/` (10 PNGs — `:8766` isolated DB workflow):** Landing (`step_4_shot_1_iso-landing.png`), Empty Intake (`step_8_shot_1_iso-intake-empty.png`), ZIP indexed (`step_14/16_shot_1_iso-zip-indexed.png`), Express Overview/Explore/Ask (`step_22/24/28_shot_1_iso-express-*.png`), Learn quiz checked (`step_34_shot_1_iso-learn-quiz-checked.png`), Rename persisted (`step_55_shot_1_iso-renamed.png`), Immediate unconfirmed Delete (`step_59_shot_1_iso-deleted.png`).
- **`repolens_large/` (59 PNGs — `:8765` Landing, `/docs`, & 859-file `Repolens`):**
  - Landing & `/docs` Dark/Light/390 (`step_40`, `step_47_1..3`, `step_49_1..3`, `step_51_1..3`).
  - Dark `1440x900`: Overview & EP #1 (`step_53_1`, `step_55_1`), Explore Arch & Lightbox (`step_57_1..2`), Graph Default/Focused/Lightbox (`step_59_1`, `step_63_1..2`), Ask & Hybrid Search (`step_65_1`, `step_73_1`, `step_75_1`), Analyze Impact & 3,041 Health Findings (`step_75_2`, `step_77_1`, `step_79_1..2`), Docs (`step_83_1`), Settings (`step_96_1`, `step_98_1`).
  - Light `1440x900`: Settings/Overview/Arch/Graph/Ask/Analyze/`Ctrl+K`/Docs (`step_100_1..2`, `step_102_1..3`, `step_108_1..3`, `step_114_1`).
  - Multi-Viewport & Reload/Forward/404: `1920x1080` (`step_124_1`, `step_137_2`), `1366x768` (`step_124_2`), `1280x800` (`step_124_3`), `1024x768` (`step_126_1..4`), `390x844` + overlapping Explorer drawer (`step_145_1..3`, `step_155_1..2`), Reload/Forward (`step_164_1..2`), Nonexistent `?project=` silent redirect (`step_166_1`).

### 23.3 Standalone Design Prototypes & Screenshots (`REPOLENS_PHASE_4_DESIGN_CONCEPTS/`)
- `REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-a-refined.html` (+ `step_67_shot_1_concept-a-overview-fixed.png`, `step_10_shot_1..3`, `step_4_shot_1..2`).
- `REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-b-task-adaptive.html` (**Recommended**; + `step_12_shot_1_concept-b-overview-dark.png`, `step_57_shot_2_concept-b-overview-light.png`, `step_82_shot_1_concept-b-explore-final.png`, `step_57_shot_1_concept-b-ask-peek-dark.png`, `step_18_shot_2_concept-b-docs-dark.png` [Analyze], `step_18_shot_3_concept-b-learn-dark.png`, `step_77_shot_2_concept-b-docs-final.png` / `step_20_shot_1_concept-b-palette.png`, `step_20_shot_2_concept-b-intake.png`, `step_82_shot_2_concept-b-mobile-final.png`).
- `REPOLENS_PHASE_4_DESIGN_CONCEPTS/concept-c-unified-canvas.html` (+ `step_71_shot_1_concept-c-workbench-fixed.png`, `step_32_shot_1_concept-c-canvas.png`).

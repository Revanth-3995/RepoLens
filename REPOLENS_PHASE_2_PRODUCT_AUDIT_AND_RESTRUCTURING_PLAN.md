# REPOLENS — PHASE 2: EXHAUSTIVE PRODUCT INVESTIGATION, BROWSER AUDIT, FEATURE CONSOLIDATION, AND PRODUCT RESTRUCTURING PLAN

> **Investigation Scope & Source of Truth:** Repository `https://github.com/Revanth-3995/RepoLens`, branch `feat/repolens-transformation` (HEAD `4195dbc38ac235138d979d1b4cc8b33672bf4eca`, synced with `origin/feat/repolens-transformation`), preserving all **23 modified tracked files** and **13 untracked local additions** (plus Phase 1 output `REPOLENS_PHASE_1_COMPLETE_PROJECT_INTELLIGENCE.md`).  
> **Phase Boundaries:** Strictly read-only investigation, audit, research, and restructuring blueprint for Codex. **Zero** application source files, styles, configs, schemas, dependencies, or user databases were modified; **zero** Git commits/resets/stashes were performed.  
> **Supporting Evidence Folder:** [`REPOLENS_PHASE_2_EVIDENCE/`](REPOLENS_PHASE_2_EVIDENCE/) (contains `ui_control_inventory.json`, `defect_reproduction.json`, verified browser screenshots, and standalone wireframes).

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Phase 1 Findings Validation](#2-phase-1-findings-validation)
3. [Investigation Methodology & Transparency](#3-investigation-methodology--transparency)
4. [Browser Investigation Coverage & Limitations](#4-browser-investigation-coverage--limitations)
5. [Complete Button-by-Button & Control Audit](#5-complete-button-by-button--control-audit)
6. [Cognitive Overload Assessment](#6-cognitive-overload-assessment)
7. [Current Product Structure](#7-current-product-structure)
8. [Feature Value and Prioritization Matrix](#8-feature-value-and-prioritization-matrix)
9. [Duplicate and Overlapping Functionality](#9-duplicate-and-overlapping-functionality)
10. [Feature Interconnectedness Analysis](#10-feature-interconnectedness-analysis)
11. [Real-World User Journey Investigation](#11-real-world-user-journey-investigation)
12. [External Product & Competitor Research](#12-external-product--competitor-research)
13. [Visual and Interaction Audit](#13-visual-and-interaction-audit)
14. [Responsive and Theme Investigation](#14-responsive-and-theme-investigation)
15. [Functional Defects & Reproduction Evidence](#15-functional-defects--reproduction-evidence)
16. [Technical Integration Recommendations](#16-technical-integration-recommendations)
17. [Alternative Information Architecture Models](#17-alternative-information-architecture-models)
18. [Recommended Future Product Architecture](#18-recommended-future-product-architecture)
19. [Complete Existing-to-Proposed Feature Mapping](#19-complete-existing-to-proposed-feature-mapping)
20. [Detailed Future Page Specifications](#20-detailed-future-page-specifications)
21. [Contextual Interaction Model](#21-contextual-interaction-model)
22. [Before-and-After Workflow Comparisons](#22-before-and-after-workflow-comparisons)
23. [Product Differentiation Opportunities](#23-product-differentiation-opportunities)
24. [Implementation-Ready Roadmap for Codex](#24-implementation-ready-roadmap-for-codex)
25. [Acceptance Criteria and Regression Strategy](#25-acceptance-criteria-and-regression-strategy)
26. [Unresolved Questions and Investigation Limitations](#26-unresolved-questions-and-investigation-limitations)
27. [Final Coverage Statement](#27-final-coverage-statement)

---

## 1. Executive Summary

RepoLens has **exceptionally strong underlying engineering** wrapped in an **over-exposed, fragmented interface**. Across `website.html` (**68 controls**), `docs.html` (**29 controls**), and `index.html` (**206 static interactive controls**, **317 DOM IDs**, **18 Studio tab panels**, and **87 occurrences of technical jargon** such as `RAG`, `AST`, `PPR`, `B0`–`B5`, `SARIF`, `naive_name`, `Leitner`, `SVG`, `Mermaid`), users are repeatedly forced to understand *how RepoLens works internally* instead of simply *understanding their codebase*.

At the same time, direct read-only Python reproduction against both `demo_repo` (`5` files) and the real `Repolens` database (`733` files, `1,440` functions, `27,698` edges, `2,359` findings) confirmed **real functional and schema bugs** hidden behind the UI:
- **Glossary crashes** (`glossary.yaml` `terms` is a `dict` of 9 entries; `learn.js:989` calls `.slice()`).
- **System Design accordions expand blank** (`design_prompts.yaml` lacks `description`; `list_concept_notes()` returns `body_markdown` instead of `body`).
- **Rule `DEP-002` silently produces `0` findings** even though `infer_layers()` detects **14 upward layer dependencies** in the real `Repolens` codebase.
- **Adaptive Leitner quiz scheduling never advances** (`quiz/engine.py:428-432` reads `quiz_items`/`question_id`/`leitner_box` while `LearnStore` returns `quiz_progress`/`question_key`/`box`).
- **Ollama URL validation allows SSRF** (`validate_ollama_url()` accepted `http://169.254.169.254/latest/meta-data/` and `http://evil.example.com:8080`).
- **Studio `/app?demo=1` jumps asynchronously from `ask` to `overview`**, sidebars collapse leaving citation `/source` fetches off-screen, and leftover `@media` CSS hides Settings' `Source:` / `Languages:` pills below `1480px`/`1360px`.

**Central Product Recommendation (Maximize Value, Minimize Decisions):**  
Restructure RepoLens Studio into **4 Primary Destinations (`Overview`, `Explore`, `Ask`, `Analyze`) + 2 Secondary Destinations (`Docs`, `Learn`) + Utility Topbar (`Search / Ask Ctrl+K`, `Projects`, `Theme`, `Settings`)**, backed by a **single shared Repository & Selection Context** and an **auto-opening Contextual Inspector (`Source | Calls | Flow | Impact`)**. Hide internal algorithm selectors (`B0`–`B5`, `native`/`naive_name`, `max_hops`, `exclude_noise`, `num_ctx`) behind smart defaults and **Advanced Settings**, eliminate duplicate explanation/search silos, and repair the confirmed schema/logic bugs before layering visual polish.

---

## 2. Phase 1 Findings Validation

Re-verified against the live workspace on `2026-12-22`:
- **Git Branch & Dirty Tree:** Unchanged from Phase 1 baseline — `feat/repolens-transformation` at `4195dbc` (synced with `origin/feat/repolens-transformation`), 23 modified tracked files, plus untracked additions (now including `REPOLENS_PHASE_1_COMPLETE_PROJECT_INTELLIGENCE.md` and `REPOLENS_PHASE_2_EVIDENCE/`).
- **Live Projects Confirmed via `/api/v1/projects`:**
  1. `demo-a1ab8e0b92` (`demo_repo (bundled sample)`): 5 files, 10 functions, 41 edges, `46.7%` resolved calls, `212 KB`.
  2. `loc-7b9a924ead` (`Repolens`): 733 files, 1,440 functions, 27,698 edges, `22.4%` resolved calls, `90.72%` clean parse rate, `86.8 MB` DB, 3 warnings (2 partial parses, C/C++ experimental, 66 skipped files).
- **Live Health Confirmed via `/api/v1/health`:** `operating_mode: "deterministic"`, `llm: false`, `offline: false`, `analysis_offline: true`, `github_enabled: true`, `dense_available: false` (`missing numpy, torch, sentence_transformers`), `has_ranker_model: false`, `router_rules_hash: "ecddf128a8931d01"`, `feature_schema_hash: "81860d5e8db45b9e"`.
- **Route Count Correction:** Phase 1 initially wrote "63 API endpoints" in the fact sheet and later listed all routes; exact grep of `src/repolens/ui/server.py` confirmed **95 total FastAPI route decorators** (`6` static/HTML/redirect + `89` `/api*` endpoints including legacy aliases).
- **Every Phase 1 Technical Debt item (`TD-01`–`TD-14`) was re-verified** directly in source code or via Python reproduction (`REPOLENS_PHASE_2_EVIDENCE/defect_reproduction.json`).

---

## 3. Investigation Methodology & Transparency

This Phase 2 investigation combined five concrete evidence streams:
1. **Static HTML/JS Control Parsing:** Executed a Python `HTMLParser` + regex DOM cross-checker (`REPOLENS_PHASE_2_EVIDENCE/ui_control_inventory.json`) over `website.html`, `docs.html`, `index.html`, and all 6 JS files (`app.js`, `learn.js`, `studio.js`, `graph.js`, `website.js`, `theme.js`).
2. **Direct Read-Only Defect Reproduction:** Executed Python verification against `demo-a1ab8e0b92` and `loc-7b9a924ead` SQLite DBs (`REPOLENS_PHASE_2_EVIDENCE/defect_reproduction.json`).
3. **Line-Level Source Code Inspection:** Audited exact root causes in `app.js`, `learn.js`, `graph.js`, `index.html`, `server.py`, `rules/engine.py`, `quiz/engine.py`, and `ollama_client.py`.
4. **Live Browser Verification (Phase 1 Session Artifacts):** Copied verified Chromium screenshots into [`REPOLENS_PHASE_2_EVIDENCE/screenshots/`](REPOLENS_PHASE_2_EVIDENCE/screenshots/) (`landing_home.png`, `docs_hub.png`, `glossary_typeerror.png`).
5. **External Product & UX Research:** Live web research across 20+ developer products and code-intelligence tools (`Sourcegraph 7.0`/Cody, `DeepWiki`/Devin, `Cursor`, `Windsurf`, `GitHub Code View`/`Copilot Workspace`, `JetBrains`, `GitLab`, `Greptile`, `CodeRabbit`, `Linear`, `Vercel`, `Raycast`, `Mintlify`, `GitBook`, `ReadMe`, `Stripe Docs`, `Sentry`, `Supabase`, `Graphite`, `Postman`, `Warp`, `Sourcetrail`, `CodeSee`/`Emerge`, `Notion`, `Figma`).

> [!IMPORTANT]
> **Subagent Quota Disclosure:** Three parallel Phase-2 subagents launched at the start of this turn (`Live Browser Control Tester`, `IA/Overload/Consolidation Auditor`, and `Technical Integration & QA Auditor`) terminated immediately with `RESOURCE_EXHAUSTED (code 429): Individual quota reached`. **Zero findings from those failed subagents were fabricated.** All Phase-2 quantitative parsing, defect reproduction, source inspection, and external web research were executed directly in this main session after switching models. Consequently, newly requested multi-viewport browser clicks (`1920x1080`, `1440x900`, `1366x768`, `1024x768`, `390x844`) and live browser testing of `loc-7b9a924ead` (733 files) are explicitly marked **NOT TESTED / BLOCKED BY QUOTA** rather than claimed complete.

---

## 4. Browser Investigation Coverage & Limitations

| Surface / Scenario | Browser Status | Evidence / Notes |
|---|---|---|
| `/` (`website.html`) at `862x722` & `1280x800` | **VERIFIED (load + layout)** | [`landing_home.png`](REPOLENS_PHASE_2_EVIDENCE/screenshots/landing_home.png) (`200 OK`, 0 console errors). Interactive showcase tab clicks remain **NOT TESTED**. |
| `/docs` (`docs.html`) at `1280x800` | **VERIFIED (load + layout)** | [`docs_hub.png`](REPOLENS_PHASE_2_EVIDENCE/screenshots/docs_hub.png) (`200 OK`, 0 console errors). |
| `/app?view=intake` at `1280x800` | **VERIFIED (partial)** | 2 project cards + 3 intake cards + GitHub OAuth error click verified. Upload/ZIP/Local pick end-to-end **NOT TESTED** live. |
| `/app?demo=1` (`demo-a1ab8e0b92`) at `1280x800` | **VERIFIED (major tabs)** | `overview`, `explore-hub`, `arch`, `graph`, `cards`, `ask` (`"How does auth work?"`), `search-rag` (load), `wiki`, `impact`, `improve`, `learn-hub`, `read`, `practice`, `interview`, `glossary` ([`glossary_typeerror.png`](REPOLENS_PHASE_2_EVIDENCE/screenshots/glossary_typeerror.png)), `design` (load), `settings`. |
| `loc-7b9a924ead` (`Repolens`, 733 files) in browser | **BLOCKED (browser quota)** | Backend DB audited directly via Python (`2,359` findings, `14` layer observations, `0` `DEP-002` emitted). |
| Multi-viewport (`1920x1080`, `1440x900`, `1366x768`, `1024x768`, `390x844`) | **BLOCKED (browser quota)** | Breakpoints analyzed via CSS (`style.css:2026-2080`). |
| Live Light Mode, `tab=docs` generate, `tab=search-rag` submit, `Ctrl+K`, SVG lightbox | **NOT TESTED (browser quota)** | Root causes audited directly in `graph.js`, `app.js`, `studio.js`. |

---

## 5. Complete Button-by-Button & Control Audit

Derived from exact `HTMLParser` extraction (`REPOLENS_PHASE_2_EVIDENCE/ui_control_inventory.json`) cross-referenced with Phase-1 live browser observations and JS handler inspection.

### 5.1 Quantitative Control Inventory Summary
| Screen / Panel | Static Controls | Buttons | Links | Inputs/Textareas | Selects | Summaries | Primary CTAs | Disabled | Hidden Attr/Cls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`website.html` (`/`)** | **68** | 5 | 46 | 0 | 0 | 6 | 4 | 0 | 1 |
| **`docs.html` (`/docs`)** | **29** | 2 | 27 | 0 | 0 | 0 | 1 | 0 | 0 |
| **`index.html` — `header.topbar`** | **7** | 5 | 1 | 0 | 1 | 0 | 0 | 0 | 3 |
| **`index.html` — `.activity-rail`** | **6** | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **`index.html` — `#studio-tab-bar`** | **18** | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 16 |
| **`index.html` — `#view-landing` (Intake)** | **30** | 15 | 1 | 10 | 2 | 1 | 6 | 0 | 4 |
| **`index.html` — `#view-progress`** | **4** | 3 | 0 | 0 | 0 | 1 | 1 | 0 | 0 |
| **`index.html` — `#pane-left` (Explorer)** | **6** | 5 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **`index.html` — `#pane-right` (Source)** | **6** | 5 | 0 | 1 | 0 | 0 | 0 | 4 | 0 |
| **`tab-ask`** | **16** | 13 | 0 | 2 | 0 | 1 | 1 | 0 | 6 |
| **`tab-read`** | **11** | 4 | 0 | 5 | 2 | 0 | 1 | 0 | 1 |
| **`tab-settings`** | **11** | 6 | 2 | 0 | 2 | 1 | 0 | 0 | 0 |
| **`tab-docs`** | **9** | 4 | 0 | 4 | 1 | 0 | 1 | 0 | 1 |
| **`tab-interview`** | **9** | 3 | 0 | 3 | 3 | 0 | 1 | 0 | 0 |
| **`tab-search-rag`** | **9** | 2 | 0 | 4 | 3 | 0 | 1 | 0 | 0 |
| **`tab-graph`** | **7** | 3 | 0 | 1 | 3 | 0 | 0 | 0 | 0 |
| **`tab-impact`** | **7** | 4 | 0 | 2 | 1 | 0 | 1 | 0 | 0 |
| **`tab-improve`** | **7** | 3 | 0 | 2 | 2 | 0 | 1 | 0 | 0 |
| **`tab-arch`** | **6** | 3 | 0 | 1 | 1 | 1 | 1 | 0 | 0 |
| **`tab-wiki`** | **6** | 4 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| **`tab-learn-hub`** | **5** | 5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **`tab-explore-hub`** | **4** | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **`tab-cards`** | **4** | 2 | 0 | 1 | 1 | 0 | 1 | 0 | 0 |
| **`tab-learn`** | **4** | 3 | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| **`tab-design`** | **2** | 1 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| **`tab-practice`** | **1** | 1 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| **Modals (`quick-open`, `help`, `models`, `wiki`, `lightbox`)** | **10** | 9 | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| **Total `index.html` static controls** | **206** | **124** | **4** | **42** | **22** | **5** | **19** | **4** | **31** |

*(Dynamic JS adds project cards, file-tree rows, example chips, disambiguation chips, evidence cards, finding rows, status buttons, quiz options, saved chats, and the entire `#models-workbench-root` form.)*

### 5.2 Key Control-Level Audit & Restructuring Decisions
| Interaction ID | Page / Control | Result | Understandable? | Permanent Visibility? | Recommendation |
|---|---|---|---|---|---|
| **UI-W01..W03** | `/` Theme, `Open Studio`, `Try the Sample Demo`, Resume pill | **PASS** | Yes | Yes | **KEEP** (optionally add quick local-path paste shortcut). |
| **UI-W04..W07** | `/` Hero SVG nodes, Problem cards, Showcase tabs, FAQ | **NOT TESTED** | Partially | Yes | Trim redundant marketing copy; ensure Showcase previews match real Studio UI. |
| **UI-S03** | Topbar `#top-project-select` | **PARTIAL** | Yes | Yes | **SIMPLIFY**: Stop wrapping onto 3 lines at `1280px`; use single-line ellipsis + dropdown chevron. |
| **UI-S05** | Topbar `Settings` vs Rail `Settings` | **REDUNDANT** | Yes | Topbar only | **MERGE**: Remove duplicate bottom rail `Settings` button (clipped at `800px` height). |
| **UI-S06** | Topbar `#btn-recent-top` | **FAIL (DEAD)** | N/A | No | **RETIRE**: Permanently `.hidden` & `display:none`; remove dead DOM + listener (`app.js:2672`). |
| **UI-S07** | `.activity-rail` (`6` items, 4 group labels) | **PARTIAL** | Confusing | Yes | **RESTRUCTURE**: Replace with 4 primary + 2 secondary icons (`Overview`, `Explore`, `Ask`, `Analyze` \| `Docs`, `Learn`). |
| **UI-S09** | `#models-modal` & `#btn-models-modal` | **FAIL (DEAD)** | N/A | No | **RETIRE**: `#btn-models-modal` missing from HTML; `repolens:load-models-modal` never fired. |
| **UI-S04** | `#btn-quick-open` (`Ctrl+K`) | **NOT TESTED** | Yes | Yes | **PROMOTE**: Upgrade into unified omni-search (`Files`, `Symbols`, `Ask question`, `Commands`). |
| **UI-S05b** | `#help-modal` (`Esc` doesn't close) | **PARTIAL** | Yes | Yes | **REPAIR**: Wire `Escape` + backdrop click to close all modals consistently. |
| **UI-I03** | `#upload-dropzone` (`role="button"`, no click/key) | **FAIL (ARIA)** | Partially | Yes | **REPAIR**: Wire `click`/`Enter`/`Space` to open picker or remove `role="button"`. |
| **UI-I04** | `#input-local-path` placeholder clips | **PARTIAL** | Yes | Yes | **SIMPLIFY**: Shorten placeholder & widen input; auto-scan on valid path. |
| **UI-I05** | `#btn-gh-connect` (OAuth unconfigured) & `#gh-error` placement | **CONFUSING** | No | Conditional | **REPAIR**: When `oauth_configured: false`, promote PAT input as default and render `#gh-error` *above* fallback (`index.html:252`). Remove dead JS refs `#btn-gh-inspect`, `#btn-gh-preview-tree`, `#gh-tree-preview`. |
| **UI-E01/E02** | `#pane-left` Explorer & `#pane-right` Source Inspector | **PARTIAL** | Yes | Auto-contextual | **REPAIR**: Auto-open `#pane-right` whenever any citation/symbol link is clicked. |
| **UI-E03** | `/app?demo=1` jump `ask` → `overview` | **CONFUSING** | No | Yes | **REPAIR**: Make default landing tab deterministic (`overview` or `ask`, no mid-load switch). |
| **UI-E04** | `#arch-diagram-kind` (no `change` listener; `"1 files"`) | **PARTIAL** | Yes | Contextual | **REPAIR**: Auto-render on dropdown `change`; fix pluralization (`1 file`). |
| **UI-E05** | `tab-graph` (`graph.js` listener leak, dark `#0b1220`) | **PARTIAL** | Mostly | Contextual | **REPAIR**: Use `AbortController` / single listener + CSS token background (`--surface-code`). |
| **UI-E06** | `tab-cards` (`project`/`module`/`file`/`function`/`line`) | **REDUNDANT** | Confusing | No | **MERGE**: Fold into contextual Inspector inside `Explore` + `Overview`. |
| **UI-E07** | `tab-ask` (`#btn-ask-ollama`, save/export, follow-ups) | **PASS** (core Q&A) | Mostly | Yes | **PROMOTE & UNIFY**: Primary Ask workspace; hide `B0`–`B5` selectors behind Advanced/auto-route. |
| **UI-E08** | `tab-search-rag` (`#rag-system-select`, `Compare Modes`) | **REDUNDANT** | No | No | **MERGE**: Unify retrieval inside `Ask` / `Ctrl+K`; move `Compare Modes` to Developer/CLI or Advanced drawer. |
| **UI-E09/E10** | `tab-wiki` & `tab-docs` & `#wiki-modal` | **REDUNDANT** | Partially | Secondary (`Docs`) | **MERGE**: One `Docs` experience (Read + Generate + Export HTML/MD/TechDocs). |
| **UI-E11** | `tab-impact` (`Trace`, `Code Change`, `Staged`, `Diff`) | **PARTIAL** | Mostly | Primary (`Analyze`) | **REPAIR**: Fix `git_impact` key mismatch (`impacted_files` vs `affected_dependent_files`), `exclude_noise` on target trace, and `Tests: 0` inconsistency. |
| **UI-E12** | `tab-improve` (`Total: 3info: 3`, `DEP-002` silent) | **PARTIAL** | Mostly | Primary (`Analyze`) | **REPAIR**: Fix badge spacing, `DEP-002` key bug, findings cache condition (`server.py:2100`), use backend SARIF exporter. |
| **UI-E14** | `tab-read` (global `p`/`e` keys fire anywhere!) | **PARTIAL** | Partially | Secondary (`Learn`) | **REPAIR**: Scope `p`/`e` shortcuts strictly to active `tab=read`; avoid `cachedTreeFiles` staleness. |
| **UI-E15** | `tab-practice` (Leitner broken) | **PARTIAL** | Yes | Secondary (`Learn`) | **REPAIR**: Fix `quiz_items`→`quiz_progress`, `question_id`→`question_key`, `leitner_box`→`box` + distractor strings. |
| **UI-E16** | `tab-interview` → **`Glossary`** | **FAIL (CRASH)** | Yes | Secondary (`Learn`) | **REPAIR**: Iterate `Object.values(data.terms || {})` and read `item.meaning` (`learn.js:989`). |
| **UI-E17** | `tab-design` expanded prompts & concept notes | **FAIL (BLANK)** | No | Secondary (`Learn`) | **REPAIR**: Read `pr.summary`/`pr.tradeoffs` and `cn.id`/`tags`/`body_markdown` (`learn.js:1044,1051-1062`). |
| **UI-E18** | `tab-settings` (`Source:`/`Languages:` blank; missing `change` listeners) | **PARTIAL** | No | Utility icon | **REPAIR**: Fix CSS `@media` hiding `#top-proj-source`/`#top-proj-langs`; add `change` refresh for `#edge-view-select` & `#system-select`; collapse AI options cleanly. |

---

## 6. Cognitive Overload Assessment

### Observed Complexity Baseline (Static DOM + Text Measurement)
| Screen / Experience | Visible Static Controls | Primary CTAs | Technical/Algorithmic Options Exposed | Jargon Hits in `index.html` | Simultaneous Panels Competing |
|---|---:|---:|---:|---:|---|
| **Intake Landing (`#view-landing`)** | **30** | **6** (`btn-primary`/submit) | OAuth scopes, PAT, include-all ignore toggle, large-repo confirm, pre-scan | `AST`, `Deterministic`, `Ollama`, `Tree-sitter` | Recent projects + 3 intake cards + 4 "Why RepoLens" cards |
| **Active Studio Shell (`#view-workspace`)** | **25+** chrome + panel | 1–2 per panel | `#system-select` (`B0`–`B5`, `hybrid`), `#edge-view-select` (`native`/`naive_name`), `max_hops`, `exclude_noise`, `num_ctx`, `temperature`, `top_k` | **87 total jargon hits** across `index.html` (`SVG`: 29, `RAG`: 14, `AST`: 8, `Ollama`: 8, `Mermaid`: 5, `B0-B5`: 12, `Deterministic`: 4, `SARIF`: 2, `PageRank`: 1, `Leitner`: 1, `naive_name`: 1, `Provenance`: 1) | **4 simultaneous columns** (Rail + File Explorer + Center Workspace + Source Inspector) + nested sub-tab bar |
| **Ask & Search (`tab-ask` + `tab-search-rag`)** | **25** combined | 2 | Mode selector (6 options), 5 filters, `Compare Modes`, `Synthesize (LLM)`, `Save session quick chips` | `RAG`, `AST`, `B0`–`B4A`, `hybrid` | Saved Chats + Ask Thread + Evidence Cards + Source Inspector |

*(Note: Jargon counts are exact regex measurements on `src/repolens/ui/static/index.html`; cognitive-impact interpretations below are expert UX evaluations, not measured human-subject study data.)*

### Primary Sources of Confusion
1. **Six Competing Intake CTAs on One Page:** `#view-landing` presents **6 primary buttons** at once, blurring the clearest path (`Resume` vs `Try Demo` vs `Upload` vs `Index folder` vs `Connect GitHub`).
2. **Exposing Research Benchmark Internals to Everyday Users:** Options like `B0`–`B5`, `B4A`, `naive_name`, `Compare Modes`, `Leitner`, and `RAG` leak RepoLens's academic evaluation history directly into product controls.
3. **Redundant Entry Points Without Clear Distinction:** `Overview` vs `Cards` vs `Read` vs `Ask` all summarize code; `Ask` vs `Hybrid Search` vs `Ctrl+K` all search code; `Wiki` vs `Docs Generator` vs `Export Documentation` modal all produce docs; `Settings` appears in **both** the topbar and the activity rail.
4. **Silent State Disconnections:** Users click citations and cannot see `#pane-right`, toggle `#edge-view-select` with no visible refresh, change `#arch-diagram-kind` without auto-render, or land on `/app?demo=1` only to be jumped mid-load from `ask` to `overview`.

---

## 7. Current Product Structure

```text
/  (website.html — Marketing & 9-section Interactive Showcase)
/docs  (docs.html — Static Offline Reference Hub)
/studio -> 307 redirect to /app
/github -> 302 external repo link (or offline notice)
/app  (index.html — 3 mutually exclusive screens):
├── Screen 1: #view-landing (Recent Projects + 3 Intake Cards + Why RepoLens)
├── Screen 2: #view-progress (400ms polling job progress)
└── Screen 3: #view-workspace (4-column grid: Activity Rail | Explorer | Center | Source Inspector)
    ├── EXPLORE:   tab-explore-hub -> [tab-overview | tab-arch | tab-graph | tab-cards]
    ├── UNDERSTAND: tab-ask (Contextual Q&A) | tab-search-rag (Hybrid Search)
    ├── REPO DOCS:  tab-wiki (Doc Explorer) | tab-docs (Doc Generator)
    ├── ANALYZE:    tab-impact (Change Impact) | tab-improve (Health & Security)
    ├── LEARN:      tab-learn-hub -> [tab-learn | tab-read | tab-practice | tab-interview | tab-design]
    └── UTILITY:    tab-settings (+ collapsed <details id="settings-advanced-ai"> Models Workbench)
```

---

## 8. Feature Value and Prioritization Matrix

Scale: `1` (lowest) to `5` (highest). Scores for expected frequency and differentiation are **analyst hypotheses** informed by developer-tool workflows; maturity/reliability/overhead are **directly observed** in code & tests.

| ID | Feature | Impact | Freq* | Diff* | Core Rel | Maturity | Discov | Reliab | Integ | Cog Load (5=heavy) | Maint | Tier | Recommended Actions |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| **F-01** | Core Polyglot Indexer | 5 | 5 | 5 | 5 | 5 | 4 | 5 | 5 | 1 | 3 | **A (Flagship)** | `KEEP`, `AUTOMATE` |
| **F-07** | Contextual Q&A (`Ask` + `explainer.py`) | 5 | 5 | 5 | 5 | 4 | 4 | 4 | 3 | 2 | 4 | **A (Flagship)** | `PROMOTE`, `MERGE` (with F-09), `REPAIR` |
| **F-15** | Source Inspector & Code Tree | 5 | 5 | 3 | 5 | 4 | 3 | 4 | 4 | 2 | 2 | **B (Essential)** | `KEEP`, `REPAIR` (auto-open on cite) |
| **F-19** | Change Impact & Diff (`Impact`) | 5 | 4 | 5 | 5 | 4 | 3 | 3 | 3 | 3 | 3 | **A (Flagship)** | `PROMOTE`, `REPAIR` (`git_impact`/`added_files`) |
| **F-18** | Architecture, Layers & Flows | 4 | 4 | 4 | 5 | 4 | 3 | 4 | 3 | 3 | 3 | **A (Flagship)** | `PROMOTE`, `RELOCATE` (inside Explore), `SIMPLIFY` |
| **F-12** | Evidence Bundles (`O17`) | 4 | 4 | 5 | 5 | 5 | 2 | 5 | 4 | 3 | 2 | **F/C (Background/Ctx)** | `MAKE CONTEXTUAL` ("Why?" drawer) |
| **F-14** | Dependency Neighbourhood Graph | 4 | 3 | 4 | 4 | 4 | 3 | 3 | 3 | 3 | 2 | **C (Contextual)** | `MAKE CONTEXTUAL`, `REPAIR` (listener leak) |
| **F-09** | Hybrid RRF Search | 4 | 4 | 4 | 5 | 4 | 2 | 4 | 2 | 4 | 3 | **G (Duplicate)** | `MERGE` into unified `Ask` / `Ctrl+K` |
| **F-13** | Comprehension Cards (5 Levels) | 4 | 4 | 4 | 5 | 4 | 2 | 4 | 3 | 3 | 3 | **G (Duplicate)** | `MERGE` into Explore Inspector & Overview |
| **F-16** | Repo Wiki & TechDocs Export | 4 | 3 | 4 | 4 | 4 | 3 | 4 | 4 | 3 | 3 | **D (Secondary)** | `MERGE` with F-17 into `Docs`; add TechDocs export |
| **F-17** | Docs Generator (5 templates) | 4 | 3 | 4 | 4 | 4 | 3 | 4 | 4 | 3 | 2 | **D/C (Secondary/Ctx)** | `MERGE` with F-16; contextual "Document" action |
| **F-20** | Health & Security Rules (`Improve`) | 4 | 3 | 3 | 4 | 4 | 3 | 3 | 3 | 3 | 3 | **B/D (Analyze)** | `REPAIR` (`DEP-002`, cache, spacing), `SIMPLIFY` |
| **F-04** | Local Folder / File Intake | 5 | 4 | 4 | 5 | 4 | 4 | 4 | 5 | 1 | 2 | **B (Essential)** | `KEEP`, `SIMPLIFY` |
| **F-03** | Upload Intake (Folder/ZIP) | 4 | 3 | 3 | 4 | 4 | 4 | 4 | 5 | 2 | 2 | **B (Essential)** | `KEEP`, `REPAIR` (dropzone ARIA) |
| **F-05** | GitHub Import (OAuth + PAT) | 4 | 3 | 3 | 4 | 3 | 3 | 3 | 4 | 3 | 3 | **C/D (Secondary)** | `REPAIR` (default to PAT if no OAuth env) |
| **F-06** | Project Registry & Lifecycle | 4 | 4 | 2 | 4 | 4 | 4 | 4 | 5 | 2 | 2 | **B (Essential)** | `KEEP`, `SIMPLIFY` (single-line switcher) |
| **F-08** | Saved Q&A Chats & Export | 3 | 3 | 2 | 3 | 4 | 3 | 4 | 4 | 2 | 2 | **C (Contextual)** | `KEEP`, wire error catches |
| **F-21** | Guided Path & Code Lessons | 4 | 2 | 4 | 3 | 4 | 2 | 4 | 3 | 3 | 3 | **D (Secondary `Learn`)** | `RELOCATE` (`Learn`), `MERGE` AST logic w/ `explainer` |
| **F-22** | Adaptive Practice Quiz | 3 | 2 | 3 | 2 | 3 | 2 | 2 | 2 | 2 | 3 | **D (Secondary `Learn`)** | `REPAIR` (Leitner keys + distractors) |
| **F-23** | Interview Prep & Glossary | 3 | 2 | 3 | 2 | 3 | 2 | 1 | 2 | 3 | 2 | **D (Secondary `Learn`)** | `REPAIR` (Glossary crash + `talking_points`) |
| **F-24** | System Design & Concept Notes | 3 | 2 | 3 | 2 | 3 | 2 | 1 | 2 | 3 | 2 | **D (Secondary `Learn`)** | `REPAIR` (blank accordions); cross-link `detectors` |
| **F-25** | Opt-in Local Ollama AI | 4 | 2 | 4 | 3 | 3 | 1 | 3 | 3 | 4 | 3 | **E (Advanced)** | `MOVE TO ADVANCED SETTINGS`, `REPAIR` (SSRF + cite check) |
| **F-10** | Dense Vectors (`B5`) | 3 | 3 | 3 | 4 | 3 | 1 | 2 | 2 | 4 | 3 | **E/F (Background opt)** | `AUTOMATE` when `[dense]` installed |
| **F-11** | Learned Ranker (`B6`/`B7`) | 4 | 3 | 4 | 4 | 4 | 1 | 2 | 2 | 4 | 3 | **E/F (Background opt)** | `AUTOMATE` when `--model` supplied; wire to Search |
| **F-26** | Legacy `/api/*` & `/search` `/bundle` | 1 | 1 | 1 | 1 | 3 | 1 | 3 | 1 | 0 | 2 | **I (Retire candidate)** | `CONSIDER RETIREMENT` after checking external callers |
| **F-27** | Research Benchmark Suite | 3 | 1 | 4 | 1 | 4 | 1 | 3 | 2 | 0 | 4 | **H (Research-only)** | `RETAIN IN CLI` |

---

## 9. Duplicate and Overlapping Functionality

1. **`Ask` vs `Hybrid Search` (`tab-search-rag`) vs `Quick Open` (`Ctrl+K`):**
   - *Evidence:* `app.js` owns `#quick-open-modal` and `tab-ask` (`B3`/`B7` + `_rerank_concept_hits`); `studio.js` owns `tab-search-rag` (`hybrid_rag.hybrid_search` RRF over `B0+B2+B3[+B5]` + `evaluate_retrieval_systems`).
   - *Resolution:* Unify into **one `Ask & Search` experience** (plus omni-`Ctrl+K` jump): auto-detect filename/symbol vs natural-language question, merge RRF + `_rerank_concept_hits` under the hood, show `Instant Answer` and `Code Matches` tabs inside one result pane, and move `Compare Modes` (`retrieval/evaluate`) to Developer/CLI or Advanced diagnostics.
2. **`Overview` vs `Cards` vs `Read` vs `Ask`:**
   - *Evidence:* 3 separate explanation engines (`comprehend/cards.py`, `learn/explain_{line,function}.py`, `ask/explainer.py`) re-read disk files and re-parse ASTs; `Overview` displays `build_project_card()`, while `Cards` renders the exact same card in raw text/markdown.
   - *Resolution:* Keep `Overview` as the high-level repo dashboard; fold `Cards` into the **Explore Contextual Inspector** (`Summary | Calls | Flow`); keep `Read` inside `Learn` for pedagogical line-by-line narration (`predict-first`). Share one backend `ExplanationService` facade over `ask/explainer.py` + `cards.py` + `explain_function.py`.
3. **`Wiki` vs `Docs Generator` (`tab-docs`) vs `#wiki-modal`:**
   - *Evidence:* `studio.js` hosts `tab-wiki` and `tab-docs`, while `app.js` hosts `#wiki-modal` (opened from Settings `Export Documentation`).
   - *Resolution:* One unified `Docs` view with **Browse Docs** (Wiki reader) | **Generate** (README/Module/File/Commit templates) | **Export** dropdown (Offline HTML, Markdown, TechDocs ZIP). Retire `#wiki-modal`.
4. **`Graph` vs `Architecture` vs `Impact`:**
   - *Evidence:* `tab-arch` renders layers/flows/classes/cycles/ER; `tab-graph` renders ego-network SVG; `tab-impact` renders fragile files + k-hop blast radius.
   - *Resolution:* Place **Architecture & Dependency Graph** as view modes inside `Explore` (`[Code] [Map] [Graph] [Doc]`), keeping **Impact & Risk** inside `Analyze` (`[Risk & Impact] [Quality & Security] [Changes]`).
5. **`Settings` vs Topbar vs Advanced AI (`#models-workbench-root` / dead `#models-modal`):**
   - *Evidence:* `Settings` appears in both topbar and rail; `#models-modal` is dead; `SHOW_AI_CONFIG_UI = false` is unused.
   - *Resolution:* Utility gear icon in topbar **only** → clean Settings drawer/page organized into `General`, `Analysis Defaults`, and `Optional Local AI` (only expanded when user opts in or runs Ollama).

---

## 10. Feature Interconnectedness Analysis

RepoLens already shares `repolens.db` (Schema v3) and `RetrievalIndex`, **but loses value at the workflow seams**:
- **Missing Shared Selection Context:** Selecting a symbol in `Ask`, `Graph`, or `Impact` does not seamlessly populate a single active entity across `Explore`, `Source Inspector`, `Docs`, and `Learn`.
- **Disconnected Analyzers from `Ask`:** Asking *"what are the riskiest files?"* or *"show architectural layers"* cannot invoke `compute_fragile_files()`, `infer_layers()`, or `analyze_findings()` — `ask/answer.py` re-implements simpler hotspot logic.
- **Unlinked `ConceptNote.detectors`:** All 70 concept notes already parse `detectors` rule IDs in `content.py`, yet `Improve` findings never link *"Why this matters → Learn concept"*.
- **Metrics Left on Disk:** `run_report.json` (indexing speed, peak RSS, resolution coverage) is saved on every run, yet `ui/server.py` never imports `repolens.metrics` and hardcodes `resolved_calls_pct=0.0` on startup DBs.
- **Broken Cross-Module Contracts:** `DEP-002` (`rules/engine.py` vs `architecture.py`), `quiz/engine.py` vs `LearnStore`, `diff_stale.py` vs `check_workspace_staleness()`, and `learn.js` vs `glossary.yaml`/`design_prompts.yaml`/`impact.py`.

---

## 11. Real-World User Journey Investigation

*(Measured clicks/states reflect current Phase 1/2 code & browser observations; "Target Ideal" counts are **projected estimates** pending implementation.)*

| Journey | Current Friction, Dead Ends & Clicks | Proposed Ideal Flow (Projected) |
|---|---|---|
| **1. First-time repo understanding** | `/` → `Try Demo` → lands on `ask` → jumps to `overview` → clicks `Explore` → `Architecture` (`4–5` transitions, jarring tab jump). | `/` → `Try Demo` → lands deterministically on `Overview` with `Ask` bar + Entry Points + clickable Layers (`1` transition). |
| **2. Function understanding** | Find function via `Ctrl+K` or `Tree` → read code → switch to `Cards` (re-type target!) → switch to `Graph` (re-type target!) → switch to `Ask` (`~8` clicks, repeated target input). | Click function in `Explore` → Inspector auto-shows `Summary`, `Calls`, `Flow`, and Source side-by-side (`1–2` clicks, zero re-typing). |
| **3. Change impact** | Click `Impact` → enter target → click `Trace` (ignores `exclude_noise`!) → click `Source` (may be hidden) → click `Generate Commit Message` (mutates hidden DOM & clicks `#btn-docs-generate`). | From any function/file Inspector, click `Blast radius` → opens `Analyze` pre-filtered to that entity with clickable callers + tests (`2` clicks). |
| **4. Debugging** | Switch between `Ask`, `Graph`, `Source Inspector` (often hidden after tab switch). | Ask symptom/symbol → `Flow` strip + auto-opened `Source Inspector` highlighting exact call sites (`2` clicks). |
| **5. Repository Q&A** | Submit question in `Ask` → click citation (hidden `#pane-right`!) → click `Search instead` or switch to `tab-search-rag` for filters. | Unified `Ask` auto-shows answer + code matches + auto-opens cited lines in `#pane-right`; follow-up keeps active entity (`1–2` clicks). |
| **6. Documentation** | Switch to `Repo Docs` → `Documentation Generator` → select `file_block` → type path → click `Generate` (separate from `Wiki` & `#wiki-modal`). | On any file/module in `Explore`, click `Document` → opens `Docs` pre-targeted with inline copy/export (`2` clicks). |
| **7. Learning** | Click `Learn` → `Learn Hub` → `Interview` → click `Glossary` (**CRASH**) or `System Design` (**blank accordions**); `studied_items` stuck at `0`. | Secondary `Learn` mode with working Glossary, rich Concept Notes linked from `Improve` findings, fixed Leitner Quiz, and real `Mark studied`. |
| **8. Code quality** | Open `Analyze` → `Improve` → scroll 2,359 findings on `Repolens` (`DEP-002` missing, `Total: 3info: 3`). | Severity-grouped actionable findings in `Analyze`, click finding → auto-opens `Source Inspector` + optional *"Learn concept"* link. |
| **9. Returning user** | Pick repo on `/app` → opens without restoring last tab/file/question. | Resume button reopens last repo, active tab, and open file/scroll position from `localStorage`. |
| **10. Offline use** | Works cleanly with `--offline`, but GitHub card & Ollama errors still confuse without upfront state badges. | Clean `"Offline mode"` pill; local/upload intake prioritized; zero error-prone external CTAs shown. |

---

## 12. External Product & Competitor Research

Inspected via live web research on `2026-12-22` (public documentation and product references; no authenticated private dashboards fabricated).

| Product / Reference | URL (Domain) | Relevant Pattern Studied | What RepoLens Should Adopt / Avoid |
|---|---|---|---|
| **Sourcegraph 7.0 / Deep Search** | `sourcegraph.com` | Shared code intelligence layer + unified search sidebar embedding definitions, references & call hierarchies; pivoting away from standalone Cody widget (sunset early 2027) toward verified context infrastructure. | **Adopt:** Embed code navigation directly next to search/Ask results. **Avoid:** Splitting search and navigation into unrelated tabs. |
| **Devin & DeepWiki** | `devin.ai` | Auto-indexed interactive wiki with architecture diagrams & source-linked pages + sidebar feeding straight into `"Ask Devin"`. | **Adopt:** Zero-friction repo onboarding that immediately reveals a living overview + wiki + Ask bar. |
| **Cursor / Windsurf** | `cursor.com` / `codeium.com` | Persistent code canvas paired with a collapsible contextual right rail showing active references & agent steps; inline citations. | **Adopt:** Keep Source Inspector anchored contextually with inline citations. |
| **GitHub Code View** | `github.com` | Lightweight symbol header popover (definitions/references counts) without forcing full layout shifts. | **Adopt:** Lightweight symbol summary cards on hover/click inside Source Inspector. |
| **GitHub Copilot Workspace** | `github.com` | Task-centric progression (Problem → Spec → Plan → Diff). | **Adopt:** Frame `Analyze` around concrete tasks (*"What breaks if I change X?"*). |
| **JetBrains IDEs** | `jetbrains.com` | `Call Hierarchy` tool window with distinct Incoming/Outgoing tabs, speed-typing & synchronized preview pane; `File Structure` popup. | **Adopt:** Synchronized preview + Incoming/Outgoing call tabs inside Inspector. |
| **GitLab** | `gitlab.com` | In-situ dependency & impact context embedded directly inside MR/diff views rather than a standalone graph app. | **Adopt:** Embed mini blast-radius cues directly on changed files & symbols. |
| **Greptile & CodeRabbit** | `greptile.com` / `coderabbit.ai` | Codebase-wide dependency tracing for bug reviews + structured severity summaries tied to diff lines. | **Adopt:** Severity-grouped summaries & line-linked findings in `Analyze`. |
| **Linear** | `linear.app` | `Cmd+K` as primary OS, subtle 1px borders, low chrome, instant optimistic updates, zero redundant toolbars. | **Adopt:** Upgrade `Ctrl+K` into RepoLens's universal command/jump/Ask launcher. |
| **Vercel** | `vercel.com` | Progressive disclosure: clean summary cards on surface; granular logs/env vars revealed only on drilldown. | **Adopt:** Hide `B0`–`B5`, `num_ctx`, raw JSON logs behind expandable/Advanced drawers. |
| **Raycast** | `raycast.com` | Keyboard-first omni-search executing navigation, lookup, and commands seamlessly. | **Adopt:** Unified `Ctrl+K` palette with clear category prefixes (`Files`, `Symbols`, `Ask`, `Actions`). |
| **Stripe Docs / Mintlify / GitBook / ReadMe** | `stripe.com` / `mintlify.com` / `gitbook.com` / `readme.com` | Three-column docs layout (Global Nav \| Prose \| Sticky Code/ToC), synced context, progressive API accordions. | **Adopt:** Preserve RepoLens's 3-column Wiki reader & keep code parallel to explanations. |
| **Sentry** | `sentry.io` | 3-layer error disclosure (Human title → Collapsed context/tags → Raw stack trace on toggle). | **Adopt:** Show human summary first in `Ask` & `Improve`; collapse `O17` Evidence & raw JSON behind toggles. |
| **Supabase** | `supabase.com` | Details-on-demand slide-out drawers over dense grids/tables; advanced SQL/policies in secondary tabs. | **Adopt:** Slide-out Inspector drawer for findings/impact table rows instead of page hops. |
| **Graphite** | `graphite.dev` | Linearized visual stack tree hiding complex git mechanics until needed. | **Adopt:** Default `Architecture` to clean layer/flow summaries before raw graph edges. |
| **Postman** | `postman.com` | Multi-environment isolation & progressive Flows/Canvas abstraction. | **Adopt:** Isolate `Offline Deterministic` vs `Optional Local AI` cleanly. |
| **Warp** | `warp.dev` | Block-based output cards with inline hover toolbars & contextual explanations right beneath the block. | **Adopt:** Turn `Ask` answers into crisp action blocks (`Verify`, `Follow-up`, `Export`, `Draft w/ AI`). |
| **Sourcetrail / CodeSee (Emerge)** | `github.com` / `repowise.dev` | Ego-network focus graph (Sourcetrail) avoids the "hairball" problem; collapsible folder clusters (CodeSee). | **Adopt:** Keep RepoLens's 1–2 hop ego-network default & add folder clustering on large repos (`733+` files). |
| **Notion & Figma** | `notion.so` / `figma.com` | Contextual floating toolbars & properties adapting strictly to the selected entity. | **Adopt:** Inspector actions adapt strictly to `File` vs `Function` vs `Finding` vs `Commit`. |

---

## 13. Visual and Interaction Audit

- **Strengths to Preserve:** Shared light/dark `tokens.css` + synchronous `theme.js` (zero FOUC), zero `innerHTML` security posture, crisp SVG prism brand mark, clean 3-column Wiki layout, and fast client-side syntax highlighting (`openSource`).
- **Confirmed Visual & Interaction Defects:**
  1. **Left Rail Clipping (`1280x800`):** `UNDERSTAND` clips to `UNDERSTAN` and bottom `Settings` clips at the viewport edge.
  2. **Topbar `<select>` Wrapping:** `"demo_repo (bundled sample)"` wraps onto 3 lines, inflating topbar height.
  3. **Hardcoded Dark Graph Canvas in Light Mode:** `graph.js:236` sets `svg.style.background = "#0b1220"` and `style.css:1796` hardcodes `#0b1220`.
  4. **Undefined CSS Variable:** `style.css:1482` uses `var(--text-muted, var(--muted))` (`--muted` undefined).
  5. **Badge/Copy Polish Bugs:** `Total: 3info: 3` (missing space in `Improve`), `Business Logic (1 files)` (pluralization typo in `Architecture`), local path placeholder clipping inside `#input-local-path`.
  6. **Missing Event Listeners & Leaks:** `graph.js:291-304` appends new `window` `mousemove`/`mouseup` listeners on every render without cleanup; `#arch-diagram-kind`, `#system-select`, `#edge-view-select` lack `change` listeners; global `p`/`e` keys in `learn.js:1225-1228` fire even outside `tab=read`; `Escape` fails to close `#help-modal` and `#wiki-modal`.
  7. **No Theme Toggle in Studio Topbar:** `index.html` hides `#btn-theme-toggle` inside `Settings`, unlike `/` and `/docs` which expose it in the header.

---

## 14. Responsive and Theme Investigation

| Breakpoint | CSS Rule (`style.css:2026-2080`) | Observed / Code-Verified Impact |
|---|---|---|
| **`1920 × 1080` / `1440 × 900`** | Full 4-column grid (`92px \| 258px \| 1fr \| 388px`) | Spacious; `#top-proj-source` & `#top-proj-langs` visible inside Settings **only above `1480px`**! |
| **`1366 × 768` / `1280 × 800`** | `@media (max-width: 1480px)` hides `#top-proj-source`; `@media (max-width: 1360px)` hides `#top-proj-langs` and narrows grid to `84px \| 226px \| minmax(430px, 1fr) \| 334px` | **Broken in Settings** (`Source:` and `Languages:` render blank!); `UNDERSTAND` & bottom `Settings` clip at `1280x800`; repo `<select>` wraps onto 3 lines. |
| **`1024 × 768`** | `@media (max-width: 1024px)` converts panes into `.drawer-open` overlays | Center gets room, but citation clicks do not auto-open `#pane-right` drawer. |
| **`390 × 844` (Mobile)** | Mobile nav drawer on `/` & `/docs` | Studio untested in browser at `390px` (quota); 4-column Studio needs single-pane mobile tabs + slide-up Inspector sheet. |

*Theme Mode Note:* Light/Dark tokens exist in `tokens.css`, **except** `graph.js:236` (`#0b1220`) and `style.css:1796` which stay dark in Light Mode. Full Light-Mode visual sweep across all 18 tabs remains **NOT TESTED** due to browser quota.

---

## 15. Functional Defects & Reproduction Evidence

All items directly verified from source lines and `REPOLENS_PHASE_2_EVIDENCE/defect_reproduction.json` (plus [`glossary_typeerror.png`](REPOLENS_PHASE_2_EVIDENCE/screenshots/glossary_typeerror.png)):

| ID | Defect | Evidence & Root Cause | Severity | Minimal Fix & Acceptance Criteria |
|---|---|---|---|---|
| **TD-01** | **Glossary JS `TypeError`** | `glossary.yaml` returns `terms` as a `dict` (9 keys, `{term, meaning}`); `learn.js:989-990` calls `(data.terms \|\| data.glossary \|\| []).slice(0, 40)` and reads `item.definition`. | **High** | Normalize `Array.isArray(raw) ? raw : Object.values(raw)` and read `item.meaning \|\| item.definition`. **AC:** Clicking `Glossary` renders all 9 terms with zero error. |
| **TD-02** | **Blank System Design, Interview & Git Impact Fields** | `learn.js:1044` reads `pr.description` (YAML: `summary`/`tradeoffs`); `learn.js:1051-1062` reads `cn.slug`/`summary`/`category`/`body` (API: `id`/`title`/`tags`/`body_markdown`); `learn.js:959` reads `q.talking_points` (YAML: `good_answer_points`); `learn.js:811` reads `gi.impacted_files`/`risk_score` (API: `affected_dependent_files`). | **High** | Update `learn.js` field accessors to match backend contracts. **AC:** Expanding any prompt or concept note renders full prose/tradeoffs; Git impact prints accurate dependent count. |
| **TD-04** | **`DEP-002` Never Fires (`0` of `14` observations)** | On `loc-7b9a924ead`, `infer_layers()` returns **14 upward deps** with keys `src_file`, `dst_file`, `observation`. `rules/engine.py:441-451` reads `from_file`, `to_file`, `text` → emits **0 `DEP-002` findings**. Also `DUP-002` YAML says `window: 6` while `engine.py:280` hardcodes `8`. | **High** | Read `src_file`/`dst_file`/`observation` (or accept both) and honor rule `params["window"]`. **AC:** `analyze_findings` on `loc-7b9a924ead` emits `14` `DEP-002` findings. |
| **TD-05** | **Adaptive Leitner Quiz Always Box 1** | `LearnStore.get_progress_summary()` returns `quiz_progress` with `question_key`/`box`; `quiz/engine.py:428-433` reads `quiz_items` with `question_id`/`leitner_box`. Layer/role distractors use human labels (`presentation`, `entry point`) vs snake_case (`presentation_api`, `entry_point`). | **Med-High** | Align `quiz/engine.py` keys with `LearnStore` and align distractor labels with `infer_layers`/`classify_file_roles`. **AC:** Answering Q correctly advances box `1→2` and re-orders next adaptive session. |
| **TD-06** | **Settings Pills Hidden & Rail Clipping** | `style.css:2028,2051,2069` hides `#top-proj-source`/`#top-proj-langs` at `<=1480px`/`<=1360px`, hiding them inside Settings too. | **Med-High** | Use unique IDs or scope `@media` rules strictly to `header.topbar`. **AC:** `Source:` and `Languages:` show populated badges at `1280x800`. |
| **TD-07** | **`/app?demo=1` Tab Jump & Hidden `#pane-right`** | `app.js:3140-3144` passes `reqTab \|\| "overview"` after initial state defaults to `activeTab: "ask"` (`app.js:53`), causing visible jump; `openSource()` doesn't reveal `#pane-right`. | **Med-High** | Initialize `activeTab` from URL/intended default before showing workspace; auto-open `#pane-right` inside `openSource()`. **AC:** `/app?demo=1` opens directly on one stable tab with no jump. |
| **TD-08** | **Ollama SSRF URL Validation** | `validate_ollama_url()` accepted `http://169.254.169.254/latest/meta-data/` and `http://evil.example.com:8080`. | **Med-High** | Restrict default to loopback (`127.0.0.1`, `localhost`, `::1`) unless explicit opt-in flag (`--allow-remote-ollama`). **AC:** Metadata/external URLs rejected with HTTP `400`. |
| **TD-09** | **Dead Controls, ARIA Bug & Graph Listener Leak** | Dead DOM IDs: `btn-gh-inspect`, `btn-gh-preview-tree`, `btn-models-modal`, `gh-tree-preview`; dead `#models-modal`, `#btn-recent-top`, `SHOW_AI_CONFIG_UI`; `#upload-dropzone` missing `click`/`keydown`; `graph.js:291-304` leaks `window` listeners. | **Medium** | Remove dead refs/modals; wire dropzone click/Enter; clean up drag listeners via `AbortController`. **AC:** Zero missing DOM IDs in static cross-check; constant listener count across 10 graph renders. |
| **TD-10** | **Cross-File Races & Cache Bugs** | `diff_stale.py:178` reads nonexistent `added_files`; `server.py:2100` skips findings cache when `exclude_noise=True`; `learn.js:875-876` races `loadWikiCatalog` vs `openWikiPage`; `learn.js:765` omits `exclude_noise`; `learn.js:1225` global `p`/`e` keys. | **Medium** | Fix `use_cache`, pass `page` to `loadWikiCatalog`, scope `p`/`e` to `tab-read`, add `exclude_noise` on target trace, fix `added_files`. |
| **TD-11** | **GitHub OAuth Error Placement** | `#gh-error` sits at `index.html:252` (below `#gh-pat-fallback`), telling users to look *"below"* after it already passed. | **Medium** | Move error message inline above `#gh-pat-fallback` and promote PAT input when `oauth_configured === false`. |
| **TD-13** | **Remote Token Auth Asymmetry** | `/static/*`, `/studio`, `/github` skip `--allow-remote` token; HTML check uses `!=` instead of `secrets.compare_digest`. | **Medium** | Enforce `compare_digest` uniformly across protected routes. |
| **TD-14** | **Stale Docs, E2E Test, `ruff`/`mypy`** | `ruff`: 2 errors; `mypy src`: 172 errors; `test_ui_browser_e2e.py` selectors stale; `SECURITY.md`/`UI_GUIDE.md`/`UI_API.md` outdated. | **Medium** | Fix lint/type issues in touched modules; update Playwright selectors & docs to reflect opt-in Ollama & OAuth. |

---

## 16. Technical Integration Recommendations

*(Low-risk incremental architecture — **no** backend rewrite needed.)*

| Recommendation | Type | Reusable Assets | Risk / Complexity | Expected Benefit |
|---|---|---|---|---|
| **1. Shared `ExplanationService` facade** | Shared service extraction | `ask/explainer.py`, `comprehend/cards.py`, `learn/explain_function.py` | Med / Med | Eliminates 3x AST parsing & ensures identical explanations across `Explore`, `Ask`, and `Learn`. |
| **2. Unified Retrieval Orchestrator** | Backend modification | `ask/hybrid_rag.py`, `retrieve/`, `ask/answer.py:_rerank_concept_hits` | Low-Med / Med | Merges RRF (`B0+B2+B3[+B5]`), `_rerank_concept_hits`, and optional `B7` (`--model`) so `Ask` and `Search` rank identically. |
| **3. Shared Frontend `RepoContext` Store** | Frontend-only | `app.js:window.RepoLensApp`, `localStorage`, URL query params | Low / Med | Replaces synthetic `.click()` / DOM mutations with `{projectId, graphHash, activeView, selectedEntity, inspectorOpen}` + proper `popstate`. |
| **4. Wire `ConceptNote.detectors` ↔ `Improve`** | Existing API integration | `learn/content.py`, `learn/rules/engine.py` | Low / Low | Instant educational *"Why this matters"* links on security/maintainability findings. |
| **5. Post-Generation Ollama Citation Verifier** | Backend modification | `GraphIR`, `FileRecord`, regex path/symbol check | Low / Low-Med | Flags unverified file/line/symbol mentions inside `LOCAL_LLM_DRAFT` responses. |
| **6. Expose `run_report` Metrics & `TechDocs` ZIP** | Existing API integration | `repolens.metrics`, `dbs/<pid>/techdocs/` | Low / Low | Surfaces real indexing speed, resolution %, and downloadable TechDocs without new analysis code. |
| **7. Centralized Cache Invalidation on Reindex** | Backend modification | `ui/jobs.py`, `LearnStore.ensure_cache_epoch`, `wiki.py` | Low / Low | Fixes stale `cachedTreeFiles`, `findings` cache inversion (`server.py:2100`), and stale `wiki/` disk artifacts. |

---

## 17. Alternative Information Architecture Models

| Criterion | Model A: 4 Core + 2 Secondary + Utility *(Recommended)* | Model B: Source-Code-First (IDE-style) | Model C: Conversational-First (Chat-centric) |
|---|---|---|---|
| **Navigation Tree** | **Primary:** `Overview`, `Explore`, `Ask`, `Analyze` <br>**Secondary:** `Docs`, `Learn` <br>**Topbar Utility:** `Ctrl+K`, `Projects`, `Theme`, `Settings` | **Primary:** `Explorer` (Code+Inspector), `Search`, `Graph`, `Quality` <br>**Secondary:** `Wiki`, `Ask`, `Learn` | **Primary:** `Chat` (full-screen), `Context` drawer <br>**Secondary:** `Explore`, `Docs`, `Analyze`, `Learn` |
| **Default Landing (Ready Repo)** | `Overview` (Repo summary + inline `Ask` bar + Entry Points + Layers) | `Explorer` (file tree + `README.md` or entry point) | `Chat` (prompt box + starter questions) |
| **Advantages** | Balanced for onboarding, navigation, Q&A, and risk analysis; preserves all 27 features; drastically cuts clutter (`18` tabs → `4` core views). | Instantly familiar to VS Code/JetBrains power users; widest code canvas. | Lowest initial control count; feels modern & simple. |
| **Disadvantages** | Requires clean Contextual Inspector state to avoid pane juggling. | Intimidating for students/newcomers; hides RepoLens's unique graph/overview/Q&A strengths. | Obscures deterministic visual architecture & impact features; makes RepoLens look like "just another chatbot". |
| **First-Time User Fit** | **5 / 5** | 3 / 5 | 4 / 5 |
| **Senior Developer Fit** | **5 / 5** | **5 / 5** | 3 / 5 |
| **Implementation Complexity** | **Medium** (reuses existing panels, merges tab bars & adds `RepoContext`) | Low-Medium | High (requires rewriting entire Studio around chat stream) |

**Recommendation: Model A** — It honors RepoLens's real differentiator (**deterministic structural intelligence + grounded Q&A + change impact**) while keeping the primary rail down to **4 crystal-clear developer goals** (`Overview`, `Explore`, `Ask`, `Analyze`).

---

## 18. Recommended Future Product Architecture

See standalone wireframes in [`REPOLENS_PHASE_2_EVIDENCE/wireframes/recommended_ia_wireframes.md`](REPOLENS_PHASE_2_EVIDENCE/wireframes/recommended_ia_wireframes.md).

- **Product Identity:** *The offline, deterministic codebase intelligence studio — instant architecture maps, source-verified answers, and blast-radius analysis with zero mandatory AI.*
- **Default Landing State:** `Overview` (for ready repos) with a single prominent `Ask` bar, Entry Points, Key Hubs, Needs Attention summary (`Critical findings` / `Layer violations`), and clickable Architecture Layers.
- **Persistent Global Utilities (Topbar):** Repo switcher (single-line ellipsis), unified `Ctrl+K` omni-palette (`Files`, `Symbols`, `Ask`, `Commands`), Theme toggle, Help (`Esc` closes), and Settings gear icon (duplicate rail Settings removed).
- **Primary Rail (`4` destinations):** `Overview` | `Explore` | `Ask` | `Analyze`.
- **Secondary Rail (`2` destinations, visually separated):** `Docs` | `Learn`.
- **Auto-Opening Contextual Inspector (`#pane-right`):** Single shared drawer showing `[Source | Calls | Flow | Impact]` for whichever file, symbol, citation, or finding is currently selected.
- **AI / Operating Mode Policy:** Deterministic mode runs automatically with zero setup. Optional local Ollama lives exclusively under `Settings → Optional Local AI` (hidden/disabled cleanly in `--offline` mode) and surfaces a single subtle `Draft with Local AI` button inside `Ask` and `Docs` only when configured.

---

## 19. Complete Existing-to-Proposed Feature Mapping

*(Accounts for **every** Phase-1 feature `F-01`–`F-27`.)*

| Phase-1 Feature(s) | Current Location | Proposed Location in Model A | Action |
|---|---|---|---|
| **F-01** Core Polyglot Indexer | Background + `repolens index` | Background engine + `Overview` index health pill | `KEEP`, `AUTOMATE` |
| **F-02** Public Website & Docs Hub | `/`, `/docs` | `/`, `/docs` (align copy with opt-in local AI) | `SIMPLIFY` |
| **F-03, F-04, F-05** Upload / Local / GitHub Intake | `#view-landing` (3 cards, 6 primary CTAs) | Clean `Open Repository` screen (Local/Drop primary; GitHub secondary, PAT default when OAuth unconfigured) | `SIMPLIFY`, `REPAIR` |
| **F-06** Project Registry & Lifecycle | `#recent-projects-list`, `#top-project-select` | Single-line Topbar switcher + `Open Repository` screen | `SIMPLIFY` |
| **F-07, F-08, F-09** Ask Q&A, Chats, Hybrid Search | `tab-ask` + `tab-search-rag` | **`Ask`** (unified search + Q&A + saved sessions drawer + `Instant Answer` / `Code Matches` toggle) | `MERGE`, `PROMOTE` |
| **F-10, F-11** Dense `B5` & Ranker `B6`/`B7` | Disabled dropdown / `--model` flag | Automatic background upgrade when `[dense]`/`[rank]`/`--model` present; Advanced Diagnostics | `AUTOMATE` |
| **F-12** Evidence Bundles (`O17`) | Ask toggle + orphaned `/bundle` | Contextual `Why? Evidence` collapsible drawer in `Ask` & `Explore` | `MAKE CONTEXTUAL` |
| **F-13** Comprehension Cards (5 levels) | `tab-cards` | Merged into `Overview` (project) + `Explore` Inspector (`Summary` tab for module/file/fn/line) | `MERGE` |
| **F-14, F-15, F-18** Graph, Source, Architecture | `tab-graph`, `tab-arch`, `#pane-left`, `#pane-right` | **`Explore`** (`[Code] [Map] [Graph]` mode switcher + shared File Tree + Contextual Inspector) | `MERGE`, `REPAIR` |
| **F-16, F-17** Wiki, Docs Generator, `#wiki-modal` | `tab-wiki`, `tab-docs`, `#wiki-modal` | **`Docs`** (`Browse` \| `Generate` \| `Export` dropdown incl. Offline HTML, MD, TechDocs) | `MERGE`, `RETIRE` modal |
| **F-19, F-20** Impact, Diff, Staleness, Improve | `tab-impact`, `tab-improve`, topbar pill | **`Analyze`** (`[Risk & Impact]` \| `[Quality & Security]` \| `[Changes since index]`) | `PROMOTE`, `REPAIR` |
| **F-21, F-22, F-23, F-24** Learn, Read, Quiz, Interview, Design | `tab-learn-hub` + 5 tabs | **`Learn`** (Guided Path \| Lessons \| Quiz \| Interview & Glossary \| System Design) | `RELOCATE`, `REPAIR` |
| **F-25** Opt-in Local Ollama AI | Collapsed `<details>` + dead modal | `Settings → Optional Local AI` + contextual `Draft w/ Local AI` when ready | `MOVE TO ADVANCED`, `REPAIR` |
| **F-26** Legacy `/api/*`, `/search`, `/bundle` | `server.py` | Deprecate after internal callers migrate to `v1` | `CONSIDER RETIREMENT` |
| **F-27** Research Benchmark Suite | CLI (`qa`, `audit`, `exp`, `eval`, `paper`, `release`) | Retain exclusively in CLI (zero UI bloat) | `RETAIN IN CLI` |

---

## 20. Detailed Future Page Specifications

1. **`Overview` (Default Repo Home):** Single-column calm layout — Repo Header (`Name · Files · Languages · Freshness pill`), inline `Ask` launcher with 3–4 dynamic starter chips, 3 KPI action cards (`Entry Points`, `Key Hubs`, `Needs Attention` linking into `Explore`/`Analyze`), and clickable `Architecture Layers` bar. *Primary action:* Submit question or click an entry point. *Hidden/Advanced:* Indexing speed/RSS stats under freshness popover.
2. **`Explore` (Unified Code, Map & Graph):** 3-column IDE-lite layout — collapsible `File Tree` (`Prod | All | Tests` + filter), center viewport toggling `[Code] [Map] [Graph]` (`Map` = layers/flows/classes/cycles/ER with auto-render on select; `Graph` = ego-network SVG using theme tokens), and Contextual Inspector (`[Summary | Calls | Flow | Impact]`). *Entry:* Nav rail, `Ctrl+K`, Overview cards, any citation. *Exit:* Contextual `Ask about this`, `Document`, or `Blast radius`.
3. **`Ask` (Unified Search & Q&A):** Left collapsible `Sessions` list + main search/chat thread with **one** input auto-routing exact lookups, concept searches, and structural/flow questions. Result toggles `Instant Answer` vs `Code Matches` (optional filters tucked behind a `Filter` pill). Inline citations auto-open `#pane-right` Source Inspector. `Why? Evidence` expands `O17` proof; `Export` menu offers MD/JSON. *Advanced (only if configured):* `Draft w/ Local AI`.
4. **`Analyze` (Impact, Quality & Changes):** 3 clean sub-views — `Risk & Impact` (fragile files + target blast radius), `Quality & Security` (severity-grouped findings + inline status toggle + `"Learn concept"` link + SARIF/MD export using backend formatter), and `Changes` (`git diff` + uncommitted/snapshot staleness + affected doc pages + `Generate Commit Message`).
5. **`Docs` (Unified Documentation Hub):** 3-column Mintlify/Stripe-style reader (`Module Nav | Rendered Prose & SVG | On This Page + Source Files`) with a single `Generate / Export` toggle (`README`, `Module`, `File Doc Block`, `Commit Summary`, Offline HTML, TechDocs ZIP).
6. **`Learn` (Dedicated Onboarding & Prep Mode):** Clean secondary workspace housing `Guided Path` (with working `Mark studied`), `Code Lessons` (`predict-first` scoped shortcuts), `Practice Quiz` (fixed Leitner boxes), `Interview & Glossary` (fixed dict parser + `good_answer_points`), and `System Design` (fixed prompt/concept bodies linked from `Improve` findings).
7. **`Settings` (Utility Modal/Page):** `General` (Theme, Re-index, Switch Repo, accurate `Source:`/`Languages:` badges), `Analysis Defaults` (auto-applied `edge_view` / noise filters with live refresh), and `Optional Local AI` (loopback-validated Ollama URL, model probe, presets).

---

## 21. Contextual Interaction Model

Instead of displaying 8–10 permanent buttons per screen, actions appear strictly relative to the selected entity:

| Entity | Primary Action (1 click) | Secondary Actions (2–3 max) | Hidden / Overflow (`…` or `Ctrl+K`) | Existing Backend Support |
|---|---|---|---|---|
| **Repository** | Open `Overview` | Switch, Re-index | Export Wiki/TechDocs, Rename, Delete | `/projects/*`, `/reindex`, `/wiki` |
| **Folder / Module** | Open in `Explore (Map)` | Generate Module Doc, View Quality | Filter Search to folder | `/learn/module`, `/docs/generate`, `/learn/findings` |
| **File** | Open in `Explore (Code)` | Blast Radius, Document File | File Lesson, Copy Path | `/source`, `/impact`, `/docs/generate`, `/learn/file` |
| **Function / Class** | Show `Summary + Source` | Callers/Flow, Blast Radius | Ask Follow-up, Function/Class Lesson | `/ask`, `/neighbourhood`, `/impact`, `/learn/{function,class}` |
| **Line / Selection** | Highlight & Copy link | Explain Line | Add to Ask Question | `/source`, `/learn/lines`, `/card?level=line` |
| **Search / Ask Citation** | Jump & **auto-open** `#pane-right` | Trace Impact | Copy `file:line` | `/source` (fix: reveal `#pane-right`) |
| **Quality Finding** | Open cited line in `#pane-right` | Mark `Fixed` / `Ignored` | **Learn Concept** (via `detectors`) | `/learn/findings/{fp}/status`, `ConceptNote.detectors` *(wiring needed)* |
| **Changed File / Diff** | View Affected Symbols | Generate Commit Message | Jump to Outdated Doc Page | `/impact?git_diff=true`, `/diff`, `/docs/generate` |

---

## 22. Before-and-After Workflow Comparisons

```mermaid
flowchart LR
    subgraph Before["BEFORE (Current Studio — 18 Tabs, Re-typing, Hidden Panes)"]
        B1["/app?demo=1"] --> B2["ask flashes -> jumps overview"]
        B2 --> B3["Open Explore Hub -> Cards"]
        B3 --> B4["Type function name -> Render"]
        B4 --> B5["Switch to Graph -> re-type name"]
        B5 --> B6["Switch to Impact -> re-type name"]
        B6 --> B7["Click citation -> #pane-right hidden!"]
    end

    subgraph After["AFTER (Recommended Model A — Shared Context + Auto Inspector)"]
        A1["/app?demo=1"] --> A2["Stable Overview + Ask bar"]
        A2 --> A3["Click symbol / ask question"]
        A3 --> A4["Auto-opened Inspector: Source + Calls + Flow"]
        A4 --> A5["One-click Blast Radius / Doc / Follow-up"]
    end
```

| Metric | Current Verified Baseline | Proposed Target *(Estimate)* |
|---|---|---|
| Primary navigation destinations | 6 rail buttons + 18 hidden/shown tab panels + 2 hubs | **4 primary** + **2 secondary** |
| Static interactive controls in `index.html` | **206** (incl. 18 tab-bar buttons & dead modal) | **~85–110** (progressive disclosure) |
| Primary CTAs on Intake Landing | **6** competing `.btn-primary` | **1** primary per active choice |
| Separate Q&A / Search / Explanation engines | 2 search UIs + 3 explainer engines | **1** unified Ask/Search + **1** `ExplanationService` |
| Steps to inspect function source + callers + blast radius | ~8 clicks + 2–3 repeated target entries | **2–3 clicks, 0 repeated entries** |
| Confirmed runtime/logic defects (`TD-01`..`TD-06`) | 6 high-impact active bugs | **0** |

---

## 23. Product Differentiation Opportunities

1. **Verifiable "Proof Mode" by Default (vs. Hallucination-Prone AI Chat):** Pair RepoLens's `SourceReader` SHA-256 verification and `O17` `EXTRACTED_FACT`/`STATIC_INFERENCE` labels with an automatic **Ollama Citation Check** so even optional local AI answers visually mark which claims are graph-verified vs unverified drafts.
2. **Ego-Network Architecture Without the Hairball (Sourcetrail Successor):** Combine RepoLens's 7-language offline Tree-sitter index with clickable layer clusters and 1–2 hop focus graphs—zero compiler daemon needed for Python/JS/TS/Java/Go and macro-resilient C/C++.
3. **Closed-Loop Quality-to-Learning Engine:** Wire the already-parsed `ConceptNote.detectors` frontmatter straight into `Improve` findings so every flagged bug/anti-pattern explains *why it matters* in one click—unique among static analyzers.
4. **Offline Self-Contained Living Wiki + Blast Radius:** Auto-detect stale Wiki pages whenever local files change and ship one-click Offline HTML + TechDocs bundles directly from the graph.

---

## 24. Implementation-Ready Roadmap for Codex

Ordered by dependency to allow safe parallel execution without edit conflicts.

| WS | Workstream | Primary Files (Exclusive Ownership) | Deps | Parallel? | Risk / Size | Key Acceptance Criteria |
|---|---|---|---|---|---|---|
| **WS-1** | **Critical Functional Repairs** (`TD-01`, `TD-02`, `TD-04`, `TD-05`, `TD-10` backend) | `learn/rules/engine.py`, `learn/quiz/engine.py`, `learn/diff_stale.py`, `ui/server.py` (cache bug line 2100 + `glossary` + `startup` metric) | None | **Yes (with WS-2)** | Low / S | `DEP-002` emits `14` findings on `Repolens` DB; Leitner advances boxes; `findings` caches when `exclude_noise=True`; `diff_stale` aligned. |
| **WS-2** | **Security & Stability Hardening** (`TD-08`, `TD-13`, `ruff`/`mypy` touchups) | `ask/ollama_client.py`, `ui/security.py`, `ui/server.py` (auth middleware only — sequence after WS-1) | None | After WS-1 on `server.py` | Low-Med / S | `validate_ollama_url` blocks `169.254.169.254` & external hosts by default; `compare_digest` used on HTML/remote routes; `ruff` = 0 errors. |
| **WS-3** | **Shared Frontend `RepoContext`, Dead Code Cleanup & Bug Fixes** (`TD-06`, `TD-07`, `TD-09`, `TD-11`) | `ui/static/app.js` (new `context.js` optional), `ui/static/learn.js`, `ui/static/graph.js`, `ui/static/style.css` | WS-1 | Sequential core | Med / M | Glossary renders 9 terms; System Design accordions show prose; `/app?demo=1` no tab jump; `#pane-right` auto-opens on citation; dead IDs/modals removed; `graph.js` zero listener leak + theme-aware canvas; Settings pills visible at `1280px`. |
| **WS-4** | **IA Restructuring (Model A: 4 Core + 2 Secondary)** | `ui/static/index.html`, `ui/static/style.css`, `ui/static/app.js`, `ui/static/studio.js` | WS-3 | Sequential | Med / L | Primary rail = `Overview`, `Explore`, `Ask`, `Analyze`; secondary = `Docs`, `Learn`; utility topbar (`Ctrl+K`, single-line switcher, Theme, Settings); zero clipped text at `1280x800`. |
| **WS-5** | **Ask + Hybrid Search Unification & `ExplanationService`** | `ask/answer.py`, `ask/hybrid_rag.py`, `ask/explainer.py`, `comprehend/cards.py`, `learn/explain_function.py` | WS-1 | **Yes (with WS-4)** | Med / L | Single retrieval ranking pipeline merges RRF + `_rerank_concept_hits` + optional `B7`; shared explanation facade eliminates 3x AST parse duplication. |
| **WS-6** | **Contextual Docs, Findings↔Concepts & Intake Simplification** | `ui/static/studio.js`, `ui/static/learn.js`, `learn/design/engine.py`, `learn/rules/engine.py` | WS-4, WS-5 | After WS-4 | Low / M | Unified `Docs` (Browse/Generate/Export TechDocs); `Improve` findings link to `ConceptNote.detectors`; GitHub card defaults to PAT when OAuth unconfigured & `#gh-error` renders above fallback; `mark_studied` wired. |
| **WS-7** | **Regression Tests, Docs Sync & Full Multi-Viewport Browser Audit** | `tests/integration/test_ui_browser_e2e.py`, `tests/unit/test_learn_*.py`, `SECURITY.md`, `UI_GUIDE.md`, `UI_API.md` | WS-1..6 | Final gate | Low / M | Updated Playwright selectors + regression tests for all fixed bugs; docs match opt-in Ollama & OAuth; browser verified at `1920`, `1440`, `1366`, `1280`, `1024`, `390` in Light & Dark modes. |

---

## 25. Acceptance Criteria and Regression Strategy

Every Codex PR / milestone must pass:
1. **Defect Regression Tests (New):**
   - `test_glossary_and_design_contracts`: Assert `/learn/glossary` shape matches frontend parser and `learn.js` handles dict/list; assert `design_prompts.yaml` & `list_concept_notes()` keys match rendered properties.
   - `test_dep002_emits_upward_layer_deps`: Assert `analyze_findings()` emits `>=1` `DEP-002` finding whenever `infer_layers()` has `observations`.
   - `test_leitner_quiz_box_advancement`: Assert answering a question advances box `1→2` in `LearnStore` and changes order in next `build_quiz_session(mode="adaptive")`.
   - `test_ollama_url_blocks_ssrf`: Assert `169.254.169.254` and `evil.example.com` raise `ValueError` unless explicitly allowed.
   - `test_static_js_dom_id_integrity`: Automated check verifying zero `el("...")` calls reference nonexistent DOM IDs in `index.html`.
2. **Existing Suite:** `repolens doctor`, `repolens eval guard`, `repolens qa verify-splits`, `repolens content verify`, `ruff check src tests` (0 errors), and `pytest` (204+ existing tests green; install `[rank]`/`[eval]` or mark optional-extra tests cleanly so `pytest` collects with 0 errors).
3. **Browser Smoke Matrix:** Verify `/`, `/docs`, `/app?view=intake`, `/app?demo=1`, and `loc-7b9a924ead` (733 files) at `1440x900`, `1280x800`, `1024x768`, and `390x844` in **both** Dark and Light modes with 0 console errors, 0 failed HTTP requests, and 0 clipped rail/topbar labels.

---

## 26. Unresolved Questions and Investigation Limitations

1. **Multi-Viewport & Large-Repo Live Browser Pass:** Due to subagent quota exhaustion (`429 RESOURCE_EXHAUSTED`), live browser sweeps on `loc-7b9a924ead` (733 files), Light Mode contrast checks, `Ctrl+K`, SVG lightbox, and `1920/1440/1366/1024/390` viewports remain pending for WS-7 or a fresh browser session.
2. **Live Ollama & Optional `[rank]`/`[dense]` Verification:** No local Ollama daemon is running and `numpy`/`scikit-learn`/`lightgbm`/`torch`/`sentence-transformers`/`matplotlib` are absent in `.venv`, so streaming LLM synthesis, `B5`, and `B7` UI paths could not be run end-to-end.
3. **Owner Decisions Required Before WS-4/WS-6:**
   - Default landing tab for ready repos: Confirm **`Overview`** vs **`Ask`**.
   - License & release metadata: Finalize `OWNERS TO DECIDE` in `LICENSE` & `CITATION.cff`.
   - Backward compatibility: Confirm whether any external script calls legacy `/api/{health,stats,tree,search,bundle,card,neighbourhood,source}` aliases before retiring `F-26`.

---

## 27. Final Coverage Statement

- **Phase-1 Feature IDs Reconciled:** **27 / 27** (`F-01` through `F-27` accounted for in Sections 8 & 19).
- **Phase-1 UI Interaction Groups Reconciled:** **All 32 grouped rows** (`UI-W01..W07`, `UI-S01..S10`, `UI-I01..I06`, `UI-E01..E18`) expanded against **206 static controls** in `index.html`, **68** in `website.html`, and **29** in `docs.html` (`REPOLENS_PHASE_2_EVIDENCE/ui_control_inventory.json`).
- **Phase-1 Technical Debt Items Validated:** **14 / 14** (`TD-01` through `TD-14`), with empirical Python reproduction saved in `REPOLENS_PHASE_2_EVIDENCE/defect_reproduction.json`.
- **Supporting Evidence Files Created (Read-Only):**
  - `REPOLENS_PHASE_2_EVIDENCE/ui_control_inventory.json`
  - `REPOLENS_PHASE_2_EVIDENCE/defect_reproduction.json`
  - `REPOLENS_PHASE_2_EVIDENCE/screenshots/{landing_home,docs_hub,glossary_typeerror}.png`
  - `REPOLENS_PHASE_2_EVIDENCE/wireframes/recommended_ia_wireframes.md`
- **Source Code Modified:** **None** (`0` files under `src/`, `tests/`, `pyproject.toml`, or user DBs touched).

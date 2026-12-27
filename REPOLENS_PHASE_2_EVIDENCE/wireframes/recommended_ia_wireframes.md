# RepoLens Phase 2 — Standalone Wireframes (Recommended Architecture: 4 Primary + 2 Utility)

> These are **conceptual wireframes only** — zero application source files have been modified.

## Model A (Recommended): 4 Core Destinations + Secondary Docs/Learn Drawer & Utility Settings

```text
+------------------------------------------------------------------------------------------------------+
| [Logo] RepoLens   [Repo: my-repo v]  [Search / Ask anything or jump to file...  Ctrl+K]  [?] [⚙] [☀] |
+----------+-------------------------------------------------------------------------------------------+
|          |                                                                                           |
| Overview |   CENTER WORKSPACE (dynamic by destination)                   | CONTEXTUAL INSPECTOR      |
|          |                                                               | (auto-opens on click,     |
| Explore  |   Single focused primary task per view.                       |  resizable, pin/close)    |
|          |   Zero redundant tab bars for hidden views.                   |                           |
| Ask      |                                                               | [Source] [Calls] [Impact] |
|          |                                                               |                           |
| Analyze  |                                                               |  12| def verify(tok):    |
|          |                                                               |  13|   ...                |
| -------- |                                                               |  ...                      |
| Docs     |                                                               |                           |
| Learn    |                                                               | [Ask about] [Blast radius]|
|          |                                                               | [Copy link] [Doc block]   |
+----------+-------------------------------------------------------------------------------------------+
```

## 1. Overview (Default Landing State for Ready Repository)

```text
+------------------------------------------------------------------+
| Repolens  ·  733 files  ·  17 languages  ·  [Up to date ✓]       |
|                                                                  |
| [ Ask a question about this codebase...              ] [Ask ->]  |
|   Try: "How does indexing work?" · "Entry points" · "Risky files"|
|                                                                  |
| +--------------------+  +--------------------+  +--------------+ |
| | Entry Points (4)   |  | Key Hubs (5)       |  | Needs Attn   | |
| | • repolens.cli:app |  | • build_graph()    |  | • 13 critical| |
| | • create_ui_app()  |  | • answer_question()|  | • 14 layer   | |
| | [Explore Arch ->]  |  | [Open Graph ->]    |  | [Analyze ->] | |
| +--------------------+  +--------------------+  +--------------+ |
|                                                                  |
| Architecture Layers (click any layer to filter Explore)          |
| [ API / UI (18) ] --> [ Core Engines (42) ] --> [ Storage (12) ] |
+------------------------------------------------------------------+
```

## 2. Explore (Unified File Tree + Source + Contextual Structure/Graph Switcher)

```text
+--------------------+---------------------------------------------+--------------------------+
| Files [Prod|All|T] | auth.py  >  TokenVerifier.verify()          | [Summary | Calls | Flow] |
| [Filter files...]  | [Code] [Map] [Graph] [Doc]                  |                          |
| ▾ python/          |---------------------------------------------| Purpose:                 |
|   • auth.py        |  12 | class TokenVerifier:                  | Validates bearer token   |
|   • service.py     |  15 |   def verify(self, token):            | signature against local  |
| ▸ go/              |  16 |     ...                               | secret.                  |
| ▸ js/              |                                             |                          |
|                    |  (hover/select line -> inline Explain/Copy) | Callers (2):             |
|                    |                                             | • authorize_request:30   |
|                    |                                             | [Trace Impact] [Ask AI]  |
+--------------------+---------------------------------------------+--------------------------+
```

## 3. Ask (Unified Search + Deterministic Q&A + Optional Local Synthesis)

```text
+-------------------+----------------------------------------------+--------------------------+
| Sessions  [+ New] | [How does auth work?                     ]   | Source Inspector         |
| • auth flow       | [Ask ->]   (Auto-routes: Flow | Search | Ref)| (auto-opened for         |
| • indexing speed  |----------------------------------------------|  cited lines!)           |
|                   | Mode: (•) Instant Answer  ( ) Code Matches   |                          |
|                   |                                              | python/auth.py:28-38     |
|                   | Summary (verified from source · 32 ms)       |  28| def authorize_...   |
|                   | authorize_request() calls TokenVerifier...   |  29|   ...               |
|                   |                                              |  30|   verifier.verify() |
|                   | Did you mean: [authorize_request] [verify]   |                          |
|                   | Flow: service -> authorize -> verify         |                          |
|                   | [Why? Evidence (1)] [Follow-ups] [Export v]  |                          |
|                   | (If Ollama configured: [Draft w/ Local AI])  |                          |
+-------------------+----------------------------------------------+--------------------------+
```

## 4. Analyze (Impact + Health & Security + Diff Tracking)

```text
+------------------------------------------------------------------+
| [ Risk & Impact ]  [ Quality & Security (2,359) ]  [ Changes ]   |
|                                                                  |
| High-Risk Files (sorted by blast radius + complexity + no tests) |
| File               | Callers | Tests | Risk   | Quick Actions    |
| src/ui/server.py   | 12      | 4     | High   | [Trace] [Open]   |
| src/graph/ids.py   | 28      | 5     | High   | [Trace] [Open]   |
+------------------------------------------------------------------+
```

# RepoLens

**RepoLens** is a deterministic, fully offline polyglot static code analysis, retrieval, and evidence-backed comprehension engine that turns any codebase (git repository, folder, or single file) into a typed SQLite knowledge graph.

- **Deterministic by default:** retrieval, ranking, comprehension cards, and evidence statements use graph algorithms and fixed templates (`EXTRACTED_FACT` vs `STATIC_INFERENCE`). Optional local AI can refine drafts when explicitly configured.
- **Zero runtime network calls in core analysis/Q&A:** all tree-sitter grammars, templates, UI assets, and optional local dense models run offline. Optional GitHub repository import in the product UI runs only when explicitly clicked (disabled via `repolens ui --offline` or `REPOLENS_OFFLINE=1`).
- **Zero execution of analyzed code:** never imports, compiles, or runs target test suites.
- **Reproducible by construction:** identical inputs and options yield identical `graph_hash`, rankings, evidence bundles, and feature hashes (`FEATURE_VERSION = 1.0.2`, SHA-256 prefix `81860d5e8db45b9e`).

---

## Quickstart

```bash
# Install core + UI + ranking + evaluation extras
uv sync --extra ui --extra rank --extra eval

# Verify offline runtime & bundled tree-sitter grammars
uv run repolens doctor
uv run repolens version --verbose

# Launch the product UI Landing page (upload / local folder / optional GitHub / demo)
uv run repolens ui

# Or launch strictly offline (disables GitHub import) or open a project directly
uv run repolens ui --offline
uv run repolens ui --path path/to/repo
uv run repolens demo

# Or index from CLI and browse directly
uv run repolens index path/to/repo --out .repolens --providers native
uv run repolens ui .repolens
```

### Studio workflow

Open a repository or try the bundled demo. Overview highlights available entry
points and production hubs. Explore opens source and relationships. Ask accepts
follow-up questions within the current conversation. Analyze includes change
impact and searchable, paginated findings. Docs and Learn provide contextual
documentation and a guided reading path. Select a source citation to inspect its
lines without leaving the current task. Use Ctrl+K or Cmd+K to search.

For an isolated session, pass `--data-dir path/to/session-data` to `repolens ui`.
The `--offline` option disables GitHub intake. Local AI is optional and must be
configured separately in Settings.

### GitHub OAuth Configuration (Optional)

To enable **Connect GitHub** (OAuth 2.0) on the **Index a New Repository** page:
1. Create a GitHub OAuth App with Authorization callback URL `http://127.0.0.1:8765/api/v1/intake/github/oauth/callback`.
2. Set the environment variables before starting `repolens ui`:
   - `REPOLENS_GITHUB_CLIENT_ID`
   - `REPOLENS_GITHUB_CLIENT_SECRET`
3. Start `repolens ui` without `--offline`. If OAuth variables are not set, the card also provides an optional personal access token fallback.

### Multi-Level Comprehension & Retrieval CLI

```bash
# Multi-level explanation cards (line, function, file, module, project)
uv run repolens explain .repolens --level project --format md
uv run repolens explain .repolens --level function --target handle_api_call --format md

# Retrieval with deterministic O17 evidence bundles (B2/B3/B4/B4a/B6/B7)
uv run repolens retrieve index --db .repolens/repolens.db
uv run repolens retrieve query --db .repolens/repolens.db --query "authorize request" --system B4 --evidence md
uv run repolens evidence bundle --db .repolens/repolens.db --query "authorize request" --format json
```

---

## Language Support & Capabilities

| Language | Tier | Extensions | Symbol & Control-Flow Extraction | Resolution Depth (`native`) | Key Known Limits |
|---|---|---|---|---|---|
| **Python** | Tier 1 | `.py`, `.pyi` | Tree-sitter + stdlib `ast` decorators, bases, docstrings | High (local bindings, imports, qualified names, stdlib tags) | Dynamic `getattr`/`importlib`, complex decorators |
| **JavaScript** | Tier 1 | `.js`, `.jsx`, `.mjs`, `.cjs` | Tree-sitter functions, arrows, classes, methods, CJS/ESM | Medium (module/local bindings, heuristic fallback) | Dynamic property access, runtime bundlers |
| **TypeScript** | Tier 1 | `.ts`, `.tsx` | Tree-sitter functions, interfaces, classes, JSX/TSX | Medium (typed/ESM imports, tsconfig aliases, fallback) | Complex conditional types, overload inference |
| **Java** | Tier 1 | `.java` | Tree-sitter packages, classes, interfaces, parameterized signatures | Medium (package/import scope, arity matching) | Spring/DI wiring, reflection |
| **Go** | Tier 1 | `.go` | Tree-sitter funcs, receiver methods, structs, structural `IMPLEMENTS` | High (same-package & import bindings) | Dynamic interface values, generated code |
| **C** | Tier 1 | `.c`, `.h` | Tree-sitter definitions, structs, `#include`, headers, `compile_commands.json` | Best-effort (header/same-TU & unique name) | Preprocessor macros (`#define` expansion) |
| **C++** | Tier 1 | `.cpp`, `.cc`, `.hpp`, `.hh` | Tree-sitter namespaces, classes, overloaded sigs, templates | Best-effort (qualified/local/header, high ambiguity in templates) | Templates, SFINAE, heavy macros |
| **Any text** | Tier 0 | `*` | File metadata, LOC, gitignore-respecting discovery | File-level only | No symbol/edge graph edges |

---

## Current Project Status & Scientific Integrity

- **Phase 1–2 (RQ-A Analysis & Efficiency):** Complete across 42 pinned repositories (85 golden assertions across 7 languages: 42 symbols, 17 imports, 26 calls). Held-out human edge annotations are pending external completion.
- **Phase 3–4 (Retrieval & Learned Ranking RQ-B):** Fully built and tested in `DEV/SYNTHETIC` plumbing mode (`TEST = 8` held-out repos remain strictly locked under `bench/splits.json`, `bench/test_access.log` = 0 bytes). Final evaluation (`repolens exp final-test --final`) remains gated until human QA labels (`bench/labels/final.jsonl`) are completed and signed off in `docs/ANALYSIS_PLAN.md`.
- **Phase 5 (Evidence Engine, E8 Audit, UI, Paper & Packaging):** Complete in BUILD/DEV mode:
  - `O17` Evidence Engine (`src/repolens/evidence/`) validated against JSON Schema v1.0.0.
  - `O18` E8 Evidence-Validity Audit (`repolens audit sample|pack|score`) generating offline blind HTML + JSONL dual-auditor packs on `TRAINVAL` OOF bundles only.
  - Machine-generated paper macros & claim checks (`repolens paper numbers`, `repolens paper check`) in `paper/`.

- **Phase 6 (Product UI & Deterministic Q&A Workspace):**
  - Landing page (`repolens ui` with zero args), three intake pipelines (Upload folder/zip, Local folder/file in-place, optional click-triggered GitHub public/private import), background job progress screen, and deterministic rule-and-template Q&A workspace (`src/repolens/ask/`, `/api/v1/*`, zero LLMs). See [`docs/UI_GUIDE.md`](docs/UI_GUIDE.md), [`docs/UI_API.md`](docs/UI_API.md), and [`docs/SECURITY.md`](docs/SECURITY.md).

See [`REPRODUCE.md`](REPRODUCE.md) for offline reproduction steps (`make repro-small`, `make all-checks`, `repolens release build`).

---

## License

**`OWNERS TO DECIDE`** — see [`LICENSE`](LICENSE) and [`THIRD_PARTY.md`](THIRD_PARTY.md).

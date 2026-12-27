### 3.17 The Product Layer: Browser Workspace, Question Router, and Learning Engine

During Phases 6 and 7 and the subsequent four-repository transformation (`commit 9fb4c41`), RepoLens was extended from a command-line static analyzer and benchmark harness into an offline local web application (`repolens ui` / `repolens demo` / `repolens learn`, server version `0.1.0`) sharing the exact same immutable Graph IR (`repolens.db`) and SQLite persistence abstractions. Unlike systems that delegate explanation or review to external cloud language models, every deterministic view in the Product Layer transforms extracted AST facts, resolved/unresolved edges, cyclomatic complexity metrics, and curated YAML content banks (`src/repolens/learn/data/`) into structured inspection cards, interactive architecture/flow visualizations, rule findings, and practice drills. An optional localhost-only Ollama synthesis adapter (`src/repolens/ask/ollama_client.py`) exists strictly as an opt-in user-selected operating mode (`local_llm`), disabled in `--offline` mode and never claimed to confer code "understanding". Crucially, every user-facing educational or review feature carries status **`IMPLEMENTED+NOT-USER-EVALUATED`** (with machine-checked fixture/budget measurements marked **`IMPLEMENTED+MEASURED`** or **`IMPLEMENTED+SYNTHETIC-ONLY`** and human audit/pilot protocols marked **`DESIGNED`**).

#### 3.17(a) Repository Intake and Indexing Job State Machine

The local FastAPI application (`src/repolens/ui/server.py`, `create_ui_app`) supports four repository acquisition paths managed under `src/repolens/ui/intake.py` (`UploadSessionManager`, `extract_zip_safely`, `scan_local_path`, `GitHubClient`) and tracked asynchronously by `IndexJobManager` (`src/repolens/ui/jobs.py`):

1. **Pre-packaged Demo & Legacy Startup Targets:** `repolens demo` indexes and opens the bundled synthetic educational repository (`src/repolens/demo_repo/`), while CLI `--path` or `--db` arguments register an existing workspace or database cleanly via `_build_legacy_startup_project` (`server.py:308`).
2. **Batched Multipart Folder Upload:** `UploadSessionManager` (`intake.py`) accepts browser folder uploads split into sequential HTTP chunks/batches using `parse_multipart_form_data` (`src/repolens/ui/security.py`, capping individual requests at `max_parts = 6000` and `max_total_bytes = 210 * 1024 * 1024` bytes) under default cumulative session limits `DEFAULT_UPLOAD_MAX_FILES = 20_000` files and `DEFAULT_UPLOAD_MAX_BYTES = 200 * 1024 * 1024` bytes (`intake.py:35-36`). Each batch enforces relative-path canonicalization (`validate_rel_archive_path`), strips any single redundant outer directory on finalization (`_strip_single_common_root`), and stores staging files cleaned after `max_staging_age_seconds = 3600` (`server.py:253`).
3. **Hardened Zip Archive Extraction (`extract_zip_safely`, `intake.py:121-240`):** Uploaded `.zip` bundles pass pre-extraction header validation and streaming decompression checks before indexing. Specifically, an archive member with uncompressed size $B_{\text{file}}$ bytes and compressed size $B_{\text{comp}}$ bytes is rejected prior to extraction if $B_{\text{file}} > B_{\text{file}}^{\max}$ (`DEFAULT_ZIP_MAX_FILE_BYTES = 50 * 1024 * 1024` bytes), if total extracted file count exceeds $N_{\text{zip}}^{\max}$ (`20,000`), if POSIX external mode bits `((external_attr >> 16) & 0o170000)` denote a symlink (`0o120000`) or special device/pipe/socket (`0o060000`, `0o020000`, `0o010000`, `0o140000`), or if the archive member violates Zip-Slip canonical containment:
   $$\text{Path}_{\text{canon}}(m) = \text{resolve}\big(P_{\text{dest}} \mathbin{\Vert} \text{validate}(m)\big) \not\subset P_{\text{dest}} \;\Longrightarrow\; \text{Reject}\big(\text{ZIP\_SLIP\_REJECTED}\big) \tag{35}$$
   where $P_{\text{dest}}$ is the canonical workspace destination directory, $\text{validate}(m)$ strips unsafe traversals, null bytes, Windows drive/UNC prefixes, and trailing separators, and $\text{resolve}(\cdot)$ canonicalizes symlinks (`strict=False`). To defeat zip bombs, both the Zip header declaration (`file_size > 1_000_000`) and the 64 KiB streaming read loop check total cumulative extracted bytes $B_{\text{cum}} \le B_{\text{zip}}^{\max}$ (`DEFAULT_ZIP_MAX_EXTRACTED_BYTES = 500 * 1024 * 1024` bytes) and streaming expansion ratio whenever cumulative member bytes written exceed $10^6$:
   $$R_{\text{zip}}(m) = \frac{B_{\text{written}}(m)}{\max(1,\, B_{\text{comp}}(m))} > R_{\text{zip}}^{\max} \qquad \big(R_{\text{zip}}^{\max} = 25.0,\;\; B_{\text{written}}(m) > 10^6\big) \tag{36}$$
   Nested archive files (matching `_ARCHIVE_EXTS`) and OS metadata artifacts (`__MACOSX/`, `.DS_Store`) are skipped safely without aborting the outer upload.
4. **Local Folder or Single-File Pre-Scan (`scan_local_path`, `intake.py:402-480`):** Inspects an existing local directory without copying source bytes (`os.walk(resolved, followlinks=False)` with `(st_dev, st_ino)` cycle detection and `.gitignore` filtering via `IgnoreMatcher`), returning pre-index file/language counts and setting `requires_confirmation = True` above warning thresholds (`DEFAULT_LOCAL_WARN_FILES = 50_000`, `DEFAULT_LOCAL_WARN_BYTES = 1_000_000_000` bytes). An optional native OS directory picker wrapper returns graceful `"unavailable"` status in headless environments.
5. **GitHub URL / Authenticated Shallow Import (`parse_github_url`, `GitHubClient`, `intake.py:576-950`):** Accepts either strict `owner/repo` shorthand or `https://github.com/owner/repo[/tree|commit/ref[/subpath]]` URLs matching `_OWNER_REPO_RE` (`status 400` on embedded username/password credentials, leading hyphens `-` preventing git flag injection, `..` refs, or disallowed `file://` schemes unless `allow_file_scheme=True`). Pre-flight metadata checks cap repository size (`DEFAULT_GITHUB_MAX_REPO_BYTES = 500 * 1024 * 1024`), file count (`DEFAULT_GITHUB_MAX_FILES = 50_000`), and timeout (`DEFAULT_GITHUB_TIMEOUT_S = 300` s). When `git` is installed, cloning uses shallow depth-1 execution with hooks disabled (`core.hooksPath=<empty_dir>`), recursive submodules disabled (`--no-recurse-submodules`, `submodule.recurse=false`), Git LFS smudge disabled (`filter.lfs.smudge=`), `GIT_TERMINAL_PROMPT=0`, and isolated global/system config (`GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=<empty>`). Credentials are injected ephemerally via Git $\ge 2.31$ `GIT_CONFIG_COUNT`/`http.<origin>.extraheader` environment variables or a `0o700` askpass script (`< 2.31`) and stripped immediately afterward (`_clean_git_config_credentials`), falling back to GitHub zipball download when `git` is unavailable.

**TABLE 18.** Repository Intake Guardrails and Resource Limits (`src/repolens/ui/intake.py`, `security.py`, `server.py`)

| Mode / Guardrail | Constant / Mechanism | Configured Limit / Value | Failure / Action Code | Source Citation |
|---|---|---|---|---|
| Multipart upload framing | `parse_multipart_form_data` | `max_parts=6000`, `210 MiB` request | HTTP `413` / `400` | `security.py` |
| Cumulative folder upload | `DEFAULT_UPLOAD_MAX_FILES` / `BYTES` | `20,000` files, `200 MiB` (`209,715,200 B`) | `IntakeError` HTTP `400` | `intake.py:35-36` |
| Zip per-file / total limit | `DEFAULT_ZIP_MAX_FILE_BYTES` / `EXTRACTED` | `50 MiB` / file, `500 MiB` total, `20,000` files | `ZIP_FILE_TOO_LARGE` / `TOO_MANY_FILES` | `intake.py:37-39` |
| Zip bomb ratio check | `DEFAULT_ZIP_MAX_RATIO` | $R_{\text{zip}} \le 25.0\times$ above $10^6$ B | `ZIP_BOMB_RATIO` (HTTP `400`) | `intake.py:39,176-189,233` |
| Zip symlink / special node | `(external_attr >> 16) & 0o170000` | Reject `0o120000`, device, FIFO, socket | `ZIP_SYMLINK_REJECTED` / `SPECIAL_FILE` | `intake.py:136-148` |
| Local scan warning gate | `DEFAULT_LOCAL_WARN_FILES` / `BYTES` | `50,000` files or `1,000 MB` | Soft prompt (`requires_confirmation`) | `intake.py:40-41` |
| GitHub import bounds | `DEFAULT_GITHUB_MAX_*` | `500 MiB`, `50,000` files, `300 s` timeout | `GITHUB_REPO_TOO_LARGE` / timeout | `intake.py:42-46,782` |
| Rate limiter (server) | `SlidingWindowRateLimiter` | `180 req / 60.0 s` (`server.py`, class default `120`) | HTTP `429` | `server.py:229,500`, `security.py` |

**Indexing Job State Machine & ETA Estimation (`src/repolens/ui/jobs.py:27-36,245-246`):** Background indexing transitions linearly across eight active states:
$$\text{JOB\_STAGES} = \big(\texttt{queued} \rightarrow \texttt{fetching} \rightarrow \texttt{scanning} \rightarrow \texttt{parsing} \rightarrow \texttt{resolving} \rightarrow \texttt{building\_search\_index} \rightarrow \texttt{computing\_overview} \rightarrow \texttt{ready}\big)$$
with terminal exception branches `\texttt{failed}` and cooperative cancellation `\texttt{cancelled}` checked via `threading.Event`. Before live throughput stabilizes, remaining seconds $\widehat{\text{ETA}}(s, B_{\text{hint}})$ follow a deterministic piecewise estimator:
$$\widehat{\text{ETA}}(s, B_{\text{hint}}) = \begin{cases} \max\!\big(1.0,\; B_{\text{hint}} / 300{,}000.0\big) & s \in \{\texttt{queued},\,\texttt{fetching},\,\texttt{scanning},\,\texttt{parsing}\} \\ 1.5 \;\text{if } v_{\text{KLOC/s}} > 0 \;\text{else } 2.5 & s = \texttt{resolving} \\ 0.8 & s = \texttt{building\_search\_index} \\ 0.3 & s = \texttt{computing\_overview} \\ 0.0 & s \in \{\texttt{ready},\,\texttt{failed},\,\texttt{cancelled}\} \end{cases} \tag{37}$$
where $B_{\text{hint}}$ is the estimated source byte count (implying a conservative initial ingest baseline of $300\text{ KB/s}$) and $v_{\text{KLOC/s}}$ is the measured parse throughput observed during indexing (`jobs.py:245-246`).

#### 3.17(b) Local-Server Security Model

Because `repolens ui` exposes arbitrary local filesystem source browsers, SQLite inspection databases, upload endpoints, and optional private-repository GitHub token intake over HTTP, security hardening is enforced in a dedicated ASGI middleware layer (`_SecurityASGIMiddleware`, `src/repolens/ui/server.py`) backed by primitives in `src/repolens/ui/security.py` and documented in `docs/SECURITY.md`. Table 19 summarizes the implemented assets, threats, enforcement mechanisms, and automated regression coverage.

**TABLE 19.** Threat Model and Defensive Controls for `repolens ui` (`src/repolens/ui/security.py`, `server.py`)

| Asset / Surface | Threat Vector | Implemented Control & Parameterization | Automated Verification (`tests/`) |
|---|---|---|---|
| Loopback HTTP server | Cross-origin LAN access / accidental public exposure | Binds `127.0.0.1:8765` by default (`_is_loopback`); refuses non-loopback `--host` unless `--allow-remote` is passed (`cli.py:70-75`), generating an `18`-byte `secrets.token_urlsafe` bearer token (`remote_access_token`). | `tests/unit/test_ui_security.py`, `test_ui_cli.py` |
| State-changing POST/DELETE APIs | DNS rebinding & Cross-Site Request Forgery (CSRF) | Validates HTTP `Host` header against allowed bound host/port, rejects browser state-changing requests whose `Origin` / `Referer` mismatch localhost/bound origin, and verifies per-session `csrf_token` (`X-RepoLens-CSRF`). | `tests/unit/test_ui_security.py` |
| Local source reader (`/api/source`) | Path traversal (`../`, `%252e%252e`, UNC, `C:\`, symlinks, 8.3 names) | `safe_canonical_file` (`security.py`) applies **double URL-decoding**, rejects null bytes, colons, drive/UNC roots, trailing dots/spaces (Windows ADS/canonical bypasses), 8.3 shortname patterns (`~1`), `..`, and asserts `Path.resolve().relative_to(indexed_root.resolve())` (`403` on escape). | `tests/unit/test_ui_security.py`, `test_ui_api.py` |
| Browser DOM & HTTP headers | Reflected/stored XSS via crafted filenames, docstrings, or source code | Strict CSP header `_CSP_POLICY` (`default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'`, `server.py:136-147`); `X-Content-Type-Options: nosniff`; zero `innerHTML` usage (`textContent` / `createElement` only); `docs_url=None, redoc_url=None`. | Static frontend tests (`tests/unit/test_ui_security.py`) |
| GitHub PAT tokens & repo secrets | Secret persistence on disk or leakage in error logs / `.git/config` | `GitHubTokenStore(idle_ttl_seconds=1800)` holds encrypted/in-memory tokens solely in RAM (`atexit.register(clear_all)`), redacts tokens via `SecretRedactor` in logs/errors, and strips extraheaders from cloned `.git/config` (`intake.py:848-859`). | `tests/unit/test_ui_intake.py` |
| Local filesystem / `--offline` isolation | Silent outbound network calls when evaluating sensitive repos | `--offline` or `REPOLENS_OFFLINE=1` (also implied whenever `--path` or `--db` is launched directly, `server.py:507-512`) returns HTTP `403` on GitHub remote calls and Ollama probes/synthesis (`/api/v1/models/probe`, `/ask/synthesize`). | `tests/unit/test_ui_security.py` |

Two subtle security implementation details merit disclosure: initially, `server.py:500` configures `create_ui_app(..., intake_rate_limit: int = 180)` while the underlying `SlidingWindowRateLimiter` class default in `security.py` is `120` requests per `60.0 s` (`server.py` overrides it with `180`); second, interactive browser Playwright end-to-end tests in `tests/integration/test_ui_browser_e2e.py` were skipped during full suite verification because `playwright` is not installed in `.venv` (§0.3).

#### 3.17(c) Deterministic Question Router, Hybrid Retrieval, and Opt-In Local Synthesis

Interactive repository question answering (`repolens ui` Ask view and `/api/v1/projects/{id}/ask`) is implemented in `src/repolens/ask/router.py`, `rules.yaml`, `answer.py`, `hybrid_rag.py`, and `ollama_client.py`:

```
Algorithm 6 Deterministic Question Routing and Evidence-Grounded Answer Assembly (ask/router.py, answer.py, hybrid_rag.py)
Input: Query string q, GraphIR G, RetrievalIndex I, FunctionGraphAdj A, operating_mode in {deterministic, retrieval, local_llm}
Output: Structured AnswerBundle (intent_id, matched_rule, confidence_tier, facts, citations, optional retrieval/Ollama section)
1.  Normalize q -> lowercase whitespace-collapsed string q_norm; load static ordered rules R from src/repolens/ask/rules.yaml.
2.  Evaluate rules r in R in fixed priority order by regex/keyword patterns & symbol extraction hints:
       If a single rule triggers with >= 1 symbol candidate -> assign intent r.intent_id.
       Else if >= 2 candidate symbols tie -> emit explicit disambiguation prompt listing candidates (with file + line range).
       Else -> fall back to keyword/overview intent (how_works / where_defined / trace_calls / unused_dead / complex_hotspots / callers_callees / file_overview / tests_covering / explain_symbol).
3.  Assemble deterministic answer payload via ask/answer.py:
       Execute structured graph queries (symbol lookup, multi-hop BFS shortest path via evidence/paths.py, Tarjan SCC, metric top-k, static TESTS lookup).
       Tag extracted claims with provenance badges and exact SourceReader spans (path, start_line, end_line).
4.  If operating_mode == "retrieval" or (hybrid index enabled):
       Compute hybrid RRF fusion score across active indices (B0 BM25, B2 PPR, B3 BM25F, optional B5 dense) using Eq. (38).
5.  If operating_mode == "local_llm" and not offline_mode and ollama_configured:
       Construct strict prompt (build_grounded_ask_prompt) containing ONLY Question + extracted facts/snippets from steps 3-4.
       Stream or return completion from localhost Ollama API; deterministic payload is ALWAYS returned separately alongside synthesis.
```

For multi-signal chunk/function retrieval inside the interactive Ask workspace (`src/repolens/ask/hybrid_rag.py:124-135`), RepoLens fuses rankings from up to four offline retrievers via weighted Reciprocal Rank Fusion (RRF, $k_{\text{RRF}} = 40.0$):
$$\text{Score}_{\text{RRF}}(v \mid q) = \sum_{s \in \{\text{B0},\,\text{B2},\,\text{B3},\,\text{B5}\}} \mathbb{1}[\text{active}(s)] \cdot \frac{w_s^{\text{RRF}}}{40.0 + \text{rank}_s(v \mid q)} \tag{38}$$
with weights $w_{\text{B0}}^{\text{RRF}} = 1.35$ (BM25 full-source lexical index), $w_{\text{B3}}^{\text{RRF}} = 1.15$ (BM25F structured name/body fields), $w_{\text{B2}}^{\text{RRF}} = 1.00$ (call+import Personalized PageRank), and $w_{\text{B5}}^{\text{RRF}} = 1.10$ when the optional MIT `intfloat/e5-small-v2` dense index is built locally (`hybrid_rag.py:124-135`). Notice that Eq. (38) operates strictly inside the Phase 6/7 `ask` product workspace and is completely separate from Phase 3–4 confirmatory benchmark evaluation (`B0..B7`), which never uses RRF fusion (`§3.10`).

**Provenance Badge Schema Discrepancy (`ask` vs `evidence`):** An inspection discrepancy (`Item 17`, Appendix Y) exists between `src/repolens/ask/answer.py:30-43` and the canonical Phase 3 `evidence/builder.py` module: `ask/answer.py` defines `PLAIN_LABELS` keys `EXTRACTED_FACT`, `STATIC_INFERENCE`, and `ML_PREDICTION`, whereas `evidence/builder.py` emits `VERIFIED`, `INFERRED`, `HEURISTIC`, and `LIMITATION` (never emitting `OBSERVED`, `O22`). Both badge sets avoid fabricating unsupported behavioral claims, but unaligned downstream consumers would observe distinct JSON enum strings between `repolens evidence` and legacy `ask` views. Rules inventory: `src/repolens/ask/rules.yaml` defines deterministic router intents whose exact count (`8` top-level intent definitions: `OVERVIEW`, `HOTSPOTS`, `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `EXPLAIN`, `DEFINE`, `router_rules_version = "1.0.0"`, `router_rules_hash = "aa1e332162c4dbc9"`, summarized in Appendix R) carries fixed pattern priority independent of model weights.

#### 3.17(d) Deterministic Line and Range Explainer

Implemented in `src/repolens/learn/explain_line.py` (`914` lines, status **`IMPLEMENTED+NOT-USER-EVALUATED`** with parse coverage **`IMPLEMENTED+MEASURED`** on 7 `dev` repos), the line explainer parses a target source file on demand with its language's `tree-sitter` grammar, locates the deepest AST node covering the selected 1-based line or multi-line span $[L_{\text{start}}, L_{\text{end}}]$, walks enclosing scopes to build the nesting chain (e.g., `Module > Class Foo > Function bar > IfStatement > ReturnStatement`), extracts local symbol reads and writes, and renders a deterministic structured explanation via node-type template dispatch without LLM calls.

Across the 7 `eval_role=dev` repositories inspected during `D-7-04` (`docs/DECISIONS.md:537`), AST node-type template coverage leaves low generic fallback rates on non-trivial source lines (`express` 0.00%, `chi` 0.33%, `click` 0.37%, `hono` 0.74%, `jansson` 1.08%, `picocli` 1.19%, and `doctest` 3.34%). Higher fallback in C++ (`doctest`) stems from nested macro expansions and template specializations emitting generic fallback descriptions flagged explicitly as partial/heuristic templates. While `src/repolens/learn/audit.py` (`171` lines) implements blind annotation export and scoring helpers (`SUPPORTED`, `UNSUPPORTED`, `MISLEADING`, `CANNOT_DETERMINE`), **zero human audit judgments have been executed** as of HEAD `9fb4c41` (audit results **`[PENDING]`**).

#### 3.17(e) Function, Class, and File Comprehension Lessons

Rather than free-form LLM prose, `src/repolens/learn/explain_function.py` (`514` lines) and `src/repolens/learn/explain_file.py` (`199` lines) assemble standardized lessons containing **11 structured sections** for every indexed function (`status: IMPLEMENTED+NOT-USER-EVALUATED`): (1) verbatim signature & location (`file`, `start_line..end_line`); (2) verbatim docstring (or explicit `"No docstring present"` fallback); (3) deterministic role classification (e.g., `entry_point`, `request_handler`, `router_dispatcher`, `data_validator`, `storage_accessor`, `core_logic`, `utility_helper`) inferred via structural/decorator/name predicates; (4) complexity & control-flow summary (`cyclomatic`, `max_nesting`, `decision_points`, `loc`, and complexity share percentage); (5) detected side-effect markers matched against static AST/call pattern lists (disk I/O, network requests, subprocess/shell execution, database queries, environment mutation, global state mutation); (6) incoming callers grouped by resolution status (`resolved`, `ambiguous`, `unresolved`, `dynamic`); (7) outgoing callees grouped identically (`callees_by_status`); (8) structural importance metrics; (9) covering static test nodes (`TESTS` edges); (10) contextual concept links (`glossary.yaml`); and (11) structured "Why explain in an interview / reading guide" summary bullets.

For structural importance within a repository (`explain_function.py:310-351`), RepoLens computes four exact quantities directly from the stored Graph IR without heuristic weighting ambiguity:
- `hub_pagerank`: node Personalized/global PageRank score $r_{\text{hub}}(v)$;
- `fan_in`, `fan_out`: in-degree and out-degree across resolved/unresolved call edges;
- `reachable_from_entry_points`: boolean flag checking graph reachability from detected entry points;
- `complexity_share_pct`: function's percentage of total repository cyclomatic complexity:
  $$\text{complexity\_share\_pct}(v) = \operatorname{round}\!\left(100.0 \cdot \frac{\text{CCN}(v)}{\max\!\big(1,\, \sum_{u \in V_{\text{fn}}} \max(1, \text{CCN}(u))\big)},\; 2\right) \tag{39}$$
(`explain_function.py:310-351`). Estimated reading time for any symbol or file step follows the deterministic linear rule in `architecture.py`:
$$t_{\text{read}}(f) = \operatorname{round}\!\big(\max(0.5,\, \text{LOC}(f) / 20.0),\; 1\big) \text{ min}, \qquad t_{\text{total}} = \operatorname{round}\!\big(\max(1.0,\, \text{LOC}_{\text{total}} / 20.0),\; 1\big) \text{ min} \tag{40}$$
(`20` lines per minute baseline, clamped below at `0.5` min per module and `1.0` min per workspace, `architecture.py:791-868`).

**Two Code-Level Discrepancies Observed in Lesson Consumers (`Items 14 & 16`, Appendix Y):** Initially, `learn/explain_back.py:34` reads `relationships.get("callees", [])`, whereas `learn/explain_function.py:406-411` emits `relationships["callees_by_status"]`; consequently, expected-term extraction in `explain_back` silently skips outgoing callee names. Second, `learn/audit.py:59` looks up `imp.get("why_explain_in_interview") or imp.get("interview_why")` while `learn/explain_function.py:418` emits `imp["why_interview"]`, causing audit exports to serialize the raw dictionary representation when building `interview_why` prompts.

#### 3.17(f) Architecture Inference, Guided Paths, Flow Tracing, Wiki, and Docs Studio

Implemented in `src/repolens/learn/architecture.py` (`868` lines) together with `src/repolens/comprehend/wiki.py`, `docs_studio.py`, and `learn/diff_stale.py`, repository-level comprehension builds four deterministic views (`IMPLEMENTED+NOT-USER-EVALUATED`):

1. **Technology Profile & 7-Layer Inference (`architecture.py:23-47,258-494`):** Scans manifests (`pyproject.toml`, `package.json`, `go.mod`, `pom.xml`, `CMakeLists.txt`, imports) to identify language runtimes and assigns each module to one of `7` ordered architectural layers (`presentation_api`, `business_logic`, `data_access`, `utilities`, `infrastructure_config`, `tests`, `other`) via path-token and decorator/import rules, computing inter-layer dependency counts and flagging upward layer violations.
2. **Entry-to-Sink Request Flow Tracer:** Supports **7 concrete frameworks** in deterministic rule tables (`FastAPI`, `Flask`, `Django`, `Express`, `Hono`, `Java Spring/JAX-RS`, and `Go net/http / chi`). Starting at matched HTTP/CLI route handlers (`entry_point`), `trace_flows` performs bounded BFS expansion along resolved call edges with strict resource caps `max_depth = 5` and `max_steps = 24` (`architecture.py:258-494`), rendering annotated SVG and Mermaid flowcharts directly in the browser without external chart CDN requests.
3. **Guided Reading Path Ordering (`architecture.py:791-868`):** Ranks up to `25` functions into a deterministic onboarding curriculum by ascending tuple sort key:
   $$\text{Key}_{\text{guide}}(v) = \big(\text{is\_doc\_or\_bench}(v),\; -\text{is\_entry\_point}(v),\; \text{layer\_rank}(v),\; -r_{\text{hub}}(v),\; -\text{LOC}(v),\; \text{qname}(v),\; v.\text{id}\big) \tag{41}$$
   prioritizing non-test/non-doc entry points, outer-to-inner architectural layers (`layer_rank`), higher hub PageRank (`-pr`), and larger source footprint (`-loc`), with deterministic tie-breaking by `qualified_name` and node ID.
4. **Wiki, Architecture Docs Studio, & Snapshot Diffing (`comprehend/wiki.py`, `docs_studio.py`, `learn/diff_stale.py`, `impact.py`):** Generates deterministic markdown architecture handbooks, repository onboarding checklists, git-snapshot staleness diff alerts (`diff_stale.py` keyed by `graph_hash` and `content_hash`), and structural blast-radius fragility scores (`impact.py:128-137`):
   $$\text{Fragility}(v) = \operatorname{round}\!\Big(3.0\,|\mathcal{N}_{\text{dir}}(v)| + 1.25\,|\mathcal{N}_{\text{trans}}(v)| + \min(15.0,\, 0.5\cdot \text{CCN}_{\max}(v)) + 2.5 \cdot \mathbb{1}[|\mathcal{T}(v)|=0 \land |\mathcal{N}_{\text{dir}}(v)|>0],\; 2\Big) \tag{42}$$
   where $|\mathcal{N}_{\text{dir}}(v)|$ and $|\mathcal{N}_{\text{trans}}(v)|$ are direct and transitive caller counts, $\text{CCN}_{\max}(v)$ is the maximum downstream cyclomatic complexity impacted, and $|\mathcal{T}(v)|$ is covering static test count.

#### 3.17(g) Deterministic Review-Rule Engine ("Improve" Tab)

The review and refactoring workspace (`src/repolens/learn/rules/engine.py`, `916` lines, plus curated YAML rule specifications under `src/repolens/learn/rules/`) executes **69 implemented static review rules** across `10` categories and `4` severity levels (Table 20; full catalogue in Appendix P).

**TABLE 20.** Summary of Implemented Review Rule Catalogue (`product_inventory.json`, 69 Rules Generated via `calc_product_inventory.py`)

| Category | Count | Severities (`critical / major / minor / info`) | Primary Detection Mechanism | Verified Fixture Status |
|---|---|---|---|---|
| `language_specific` | `15` | `1 / 3 / 7 / 4` | Language-specific traps (`strcpy`/`gets`, C/JS/Py/Go/Java checks) | Per-rule synthetic fixtures |
| `security` | `12` | `4 / 4 / 3 / 1` | AST/tree-sitter sinks, regex `_SECRET_PATTERNS`, unsafe deserialization | Per-rule synthetic fixtures (no entropy) |
| `maintainability` | `11` | `0 / 0 / 2 / 9` | Documentation gaps, code hygiene, long signatures, naming | AST / metadata predicates |
| `dependency` | `8` | `0 / 2 / 2 / 4` | Tarjan SCC cycles, upward layer dependencies, fan-in/out coupling | `DEP-002` mismatch (`0` hits)* |
| `structure` | `8` | `0 / 2 / 5 / 1` | Module/class size bloat, deep nesting, god-module indicators | Graph IR + metric thresholds |
| `error_handling` | `4` | `0 / 2 / 1 / 1` | Swallowed exceptions, bare catch/except, unchecked error paths | Tree-sitter control patterns |
| `reliability` | `4` | `0 / 2 / 2 / 0` | Resource leaks, unbounded retries, lock/timeout gaps | AST pattern matching |
| `testing` | `3` | `0 / 0 / 1 / 2` | Zero-`TESTS`-edge high-fan-in/complex functions | Static `TESTS` + Graph IR |
| `duplication` | `2` | `0 / 0 / 1 / 1` | Token-shingle Jaccard near-clones ($k=5$, $J \ge 0.75$) | Token normalization + Jaccard |
| `performance` | `2` | `0 / 0 / 1 / 1` | Quadratic loop / repeated allocation / expensive-call patterns | AST structural checks |
| **Total** | **`69`** | **`5 / 15 / 25 / 24`** | **Tree-sitter queries + Graph IR + Regex/Tokens** | **Synthetic fixture tests + 115 mypy errors*** |

*\*Note: `calc_product_inventory.py` verified 69 rule records cleanly; however `src/repolens/learn/rules/engine.py` exhibits `115` `mypy --strict` errors (§0.8) and two concrete implementation discrepancies disclosed below.*

Key algorithms inside `learn/rules/engine.py`:
- **Structural Clone Detection (`engine.py:258-277`):** Function token streams are normalized by stripping comments/whitespace and replacing identifiers/literals with canonical placeholder tokens (`ID`, `NUM`, `STR`). Functions with fewer than `25` normalized tokens are excluded; remaining functions are decomposed into contiguous $k$-token shingles ($k = 5$) hashed into token sets $S(u), S(v)$, reporting near-duplicate pairs whenever Jaccard similarity meets the prefilter ($0.70$) and rule threshold ($\tau_{\text{clone}} = 0.75$):
  $$J\big(S(u), S(v)\big) = \frac{|S(u) \cap S(v)|}{|S(u) \cup S(v)|} \ge 0.75 \tag{43}$$
- **Priority Scoring & Deterministic Suppression Fingerprinting (`engine.py:17-47,93-97,114-118`):** Each finding combines rule severity weights $W_{\text{sev}} \in \{\text{critical}:100,\,\text{major}:50,\,\text{minor}:20,\,\text{info}:5\}$, confidence weights $W_{\text{conf}} \in \{\text{high}:1.0,\,\text{medium}:0.7,\,\text{low}:0.4\}$, and incoming graph fan-in amplification:
  $$\text{Priority}(f) = \operatorname{round}\!\Big(W_{\text{sev}}(f)\cdot W_{\text{conf}}(f) + \min\big(30.0,\; 3.0\cdot \text{callers\_count}(f)\big),\; 2\Big) \tag{44}$$
  Every finding receives a stable `16`-hex-character fingerprint $\text{fp}(f) = \text{SHA256}(\texttt{rule\_id|rel\_path|symbol|line})[:16]$, enabling inline suppression comments (`repolens:ignore <RULE_ID>`) and persistent UI dismissal in `learn.db`.

**Honest Code Disclosures on `rules/engine.py` (`Items 12, 13, 18`, Appendix Y):**
1. **Secret Detection Method (`engine.py:528-542`):** Secret scanning matches source tokens strictly against curated regular expression families (`_SECRET_PATTERNS`) and masks matched literals upon display. Although early design notes discussed Shannon entropy $H = -\sum p_i \log_2 p_i$ filtering, **zero Shannon entropy calculation is implemented in `learn/rules/engine.py`**.
2. **`DEP-002` Key Mismatch (`engine.py:441-451` vs `architecture.py:235-239`):** Rule `DEP-002` (`upward_layer_dep`) reads `obs.get("from_file")`, `obs.get("to_file")`, and `obs.get("text")` from architecture observations, whereas `architecture.py` emits `"src_file"`, `"dst_file"`, and `"observation"`. Consequently, `DEP-002` silently emits `0` findings at runtime until harmonized.
3. **Rule Precision & Type Status:** Real-repository rule precision audit (`TRUE_POSITIVE` / `FALSE_POSITIVE` / `ACCEPTABLE_PATTERN`) is **`PENDING-HUMAN-LABELS`**, and `engine.py` carries `115` strict `mypy` type errors (§0.8).

#### 3.17(h) Interactive Practice & Adaptive Spaced-Repetition Engine

Implemented in `src/repolens/learn/quiz/engine.py` (`441` lines) paired with Leitner scheduling in `src/repolens/learn/store.py` (`283-313`), the practice engine generates **deterministic multiple-choice and predict-then-reveal questions directly from the indexed repository's Graph IR**, seeded deterministically (`seed = 42` default, `quiz/engine.py:36-50`) across **12 specialized generators** (`IMPLEMENTED+SYNTHETIC-ONLY` for integrity verification via `verify_quiz_generators`, **`IMPLEMENTED+NOT-USER-EVALUATED`** for learning efficacy; full table in Appendix Q):

1. `predict_callee`, 2. `predict_caller`, 3. `predict_return_behavior`, 4. `predict_file_layer`, 5. `predict_file_role`, 6. `predict_side_effect`, 7. `predict_import_target`, 8. `predict_test_link`, 9. `predict_complexity_hotspot`, 10. `predict_inheritance`, 11. `predict_entry_point`, and 12. `predict_tech_category` (`GENERATORS`, `quiz/engine.py:16-29`).

```
Algorithm 7 Integrity-Checked Quiz Question Generation & Ambiguity Filtering (quiz/engine.py)
Input: GraphIR G, Lessons L, seed s = 42, target generator g in GENERATORS
Output: Verified question Q with single gold option + up to 3 distinct distractors (len >= 2), or SKIPPED
1.  Select clean-parsed target symbol/file v meeting generator preconditions (e.g., RESOLVED non-self call/import/inheritance edge).
2.  Ambiguity-Skip Guard:
       If candidate edge has status != EdgeStatus.RESOLVED (when exact target required) or is in a partial file
       OR zero distinct distractors remain in the candidate pool (`not distractors`)
       OR complexity ties prevent unambiguous top ranking -> SKIP target v cleanly (never guess!).
3.  Derive exact ground-truth answer option o* from resolved Graph IR / AST metric / heuristic rule record.
4.  Sample up to k - 1 = 3 distinct distractors D from sorted pool \ {o*} using seeded PRNG(seed=42); return None if len(chosen) < 2.
5.  Shuffle {o*} U D deterministically under PRNG(seed=42) -> assert len(unique_options) == len(options) >= 2 and o* index valid.
```

Wrong or skipped items enter **5-box Leitner spaced-repetition storage** (`store.py:283-313`) with fixed inter-review intervals $\{1: 1\text{ d},\; 2: 2\text{ d},\; 3: 4\text{ d},\; 4: 7\text{ d},\; 5: 14\text{ d}\}$ (correct answers promote `min(5, box + 1)`; misses reset to `box = 1`). Integrity tests (`verify_quiz_generators`, `tests/unit/test_learn_quiz.py`) confirm structural uniqueness, single gold option validity, and determinism across fixtures; however, `learn/quiz/engine.py:187,202-210` exhibits a **label-string mismatch** (`Item 15`, Appendix Y) where distractor pools include human-readable strings (`"presentation"`, `"infrastructure"`, `"entry point"`) instead of the underscore enum strings (`"presentation_api"`, `"infrastructure_config"`, `"entry_point"`) emitted by `architecture.py` and `explain_file.py`, making the gold option trivially distinguishable by underscore formatting on layer/role items until corrected.

#### 3.17(i) Concept Library, Interview Bank, System Design Drills, and Explain-Back Prompts

Curated static YAML and Markdown educational assets (`src/repolens/learn/`, content hash `1eba6fe40bb741b2`) combine with Graph IR premise-checking (`learn/interview/engine.py`, `design/engine.py`, `content.py`, `explain_back.py`):
- **Concept Library (`concepts/`):** **`70`** structured Markdown concept notes (`product_inventory.json`) indexed across `19` topical tags (led by `system-design`: `24`, `security`: `11`, `database`: `10`, `architecture`: `9`, `performance`: `6`, `api`/`concurrency`/`distributed`/`web`: `5` each), linking principles to repository hotspots.
- **Interview Preparation Bank (`interview/`):** **`160`** interview questions across **`8`** categories (`20` each in `api_security`, `architecture`, `code_quality`, `concurrency`, `database`, `javascript_ts`, `python`, `testing`; `54` easy, `53` medium, `53` hard) paired with deterministic premise filters (`has_async`, `has_database`, `has_network_or_api`, `has_tests`, language/quality predicates) that only surface project-specific prompts verified in `GraphIR`.
- **System Design Preparation (`design/engine.py` + `learn/design/`):** **`10`** classic system-design prompts (`DP-01`..`DP-10`, all tagged `draft-needs-review`) paired with deterministic **building-block detection** (`persistence`, `caching`, `rate_limiting`, `queues`, `auth`, `retries`, `observability`, `concurrency`, `pagination`) and **scale-it drills**, alongside the **`7`** per-language AST node-template banks (`56`–`80` node rules per language, `444` total AST node templates across the 7 supported languages).
- **Self-Explanation Checklist (`learn/explain_back.py:63`):** Computes non-grading **keyword coverage ratio** against extracted function facts (`ratio = round(len(covered) / max(1, len(clean_expected)), 2)`), strictly framed as a self-check aid (**no claim of grading comprehension or understanding**; subject to `Item 14` callee key mismatch).

**Mandatory Content Review Disclosure (§0.5):** Inspection via `calc_product_inventory.py` confirms **`316` content artifacts** across the shipped YAML/Markdown content banks (`70` concept notes + `160` interview questions + `69` review rules + `10` system-design prompts + `7` language line-template banks = **`316`**, content hash `1eba6fe40bb741b2`) carry status `"draft-needs-review"` (`draft_counts_by_kind` in `product_inventory.json`; full breakdown in Appendix S). These items remain flagged as unreviewed drafts pending domain-expert copy-editing and pedagogical validation.

#### 3.17(j) Persistent Learning Storage (`learn.db`) and Local Privacy Guarantees

User progress, quiz box state, suppressed rule fingerprints, bookmarked walkthrough steps, and user notes persist locally in SQLite Schema `v2` (`learn.db` managed by `src/repolens/learn/store.py`, `580` lines) stored inside `.repolens_ui_state/`. Records are keyed by `(graph_hash, content_hash)` so source edits automatically trigger non-destructive staleness warnings (`learn/diff_stale.py`) rather than silently invalidating history. JSON export and schema-validated import endpoints support student backup/portability without any external telemetry, analytics server, or remote database synchronization.

#### 3.17(k) Product-Layer Performance Budgets vs. Measured Execution

Table 21 records the configured latency/scale targets against measured execution in the current environment (`pytest tests/integration/test_ui_scale.py`, checked on Windows host during code verification §0.8).

**TABLE 21.** UI & Learning Engine Performance Budgets vs. Current Environment Measurements (`tests/integration/test_ui_scale.py`, `DECISIONS.md`)

| Operation / Endpoint | Stated Budget / Target | Measured Value (Current Run) | Status | Conditions & Caveats |
|---|---|---|---|---|
| **Synthetic 100 KLOC Ask p95 latency** | `<= 300.0 ms` (`budget`) | **`501.80 ms`** (`synthetic_100kloc`) | **FAILED BUDGET (`+67.3%`)** | Measured live in `tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project` (`python 3.13.3`, Windows 11 laptop); see §0.8 & §4.5! |
| **Line explainer template coverage (`dev`)** | Generic fallback `< 5%` | `0.00%`–`3.34%` fallback (`7 dev` repos) | **MEASURED (dev)** | `express` 0.00%, `chi` 0.33%, `click` 0.37%, `hono` 0.74%, `jansson` 1.08%, `picocli` 1.19%, `doctest` 3.34% (`D-7-04`). |
| **Quiz generator integrity suite** | 0 broken/tie questions | Verified across all `12` generators | **SYNTHETIC-ONLY** | Passed `test_learn_quiz.py` on synthetic/fixture repos; `quiz/engine.py:187` distractor formatting bug disclosed (`Item 15`). |
| **Explain-line / Rule / Pilot efficacy** | Human audit & pilot metrics | **`[PENDING]`** | **NOT-USER-EVALUATED** | Audit & pilot scripts implemented (`audit.py`, `analyze_pilot.py`, `score_pilot.py`); zero human participants/audits run yet. |

**Critical Reproducibility Note:** Unlike Phase 6/7 summary notes that described sub-300 ms synthetic `/ask` latency targets cleanly passing at commit time, live verification in the current Windows execution environment recorded `synthetic_100kloc_ask_p95_ms = 501.80 ms`, failing the `300.0 ms` assertion in `test_ui_scale.py`. Both the budget target and this real host failure are preserved without hiding or altering the threshold (§0.5, §0.8).

# 3. Methods (Part I): Core Pipeline, Graph IR, Resolution, Metrics, Perturbation, and Caching

Every algorithm, equation, parameter, and complexity bound in Section 3 reflects direct inspection of `src/repolens/`. Where planning documentation (`docs/*.md`) and implementation diverge, the implemented code behavior (`file:line`) is stated as authoritative and recorded in Appendix Y. Numbered equations run sequentially (`Eq. (1)` onward), and every mathematical symbol is defined before use in `TABLE 11` (and compiled in Appendix A).

**TABLE 11.** Core Mathematical Notation Used Across Section 3 (Full Symbol Table in Appendix A).

| Symbol | Meaning | Type / Domain | Source |
|---|---|---|---|
| $\mathcal{R}$ | Target repository / directory / single-file input | Filesystem root | `config.py` |
| $\mathcal{F}, \mathcal{F}_{\text{code}}$ | Set of all seen files / Tier $\ge 1$ non-ignored code files | Finite sets | `metrics/report.py` |
| $\mathcal{U}(\mathcal{R})$ | Retrieval document universe (strictly `NodeKind.FUNCTION` nodes) | Ordered list | `retrieve/universe.py` |
| $q$ | Natural-language or identifier developer query | Text string | `retrieve/bm25.py` |
| $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ | Typed directed knowledge graph with resolution map $\sigma$ & properties $\pi$ | Graph IR | `graph/ir.py` |
| $s_\theta(q, u)$ | Scoring function assigning relevance score to $u \in \mathcal{U}(\mathcal{R})$ | $\mathbb{R}$ | `rank/cv.py` |
| $y(q, u) \in \{0, 1, 2\}$ | Graded human relevance label ($0$: irrelevant, $1$: supporting, $2$: direct) | $\{0,1,2\}$ | `qa/benchmark.py` |
| $\pi_q$ | Total deterministic ordering of $\mathcal{U}(\mathcal{R})$ for query $q$ | Permutation | `retrieve/systems.py` |
| $B(q, u)$ | Schema-validated (`v1.0.0`) `O17` evidence bundle for $(q, u)$ | JSON object | `evidence/builder.py` |
| $M(f)$ | Static McCabe cyclomatic complexity of function $f$ | $\mathbb{Z}_{\ge 1}$ | `metrics/complexity.py` |
| $\mathcal{C}_M$ | Candidate pool for query $q$ capped at $M = 300$ | Subset $\subseteq \mathcal{U}$ | `retrieve/pool.py` |
| $\mathbf{x}(q, u) \in \mathbb{R}^{41}$ | Frozen 41-feature vector (`L:8, C:12, G:14, R:7`) | $\mathbb{R}^{41}$ | `features/schema.py` |

---

## 3.1 Problem Formalisation

Let $\mathcal{R}$ denote a software codebase (git checkout, directory tree, or single source file). Static ingestion and parsing transform $\mathcal{R}$ into a deterministic typed graph $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ and an associated retrieval universe of function documents $\mathcal{U}(\mathcal{R}) = \{u \in V : \kappa_V(u) = \texttt{function}\}$ sorted deterministically by `NodeRecord.id`.

Given a developer query $q$ and an active read-only edge view $\nu \in \{\texttt{native}, \texttt{naive\_name}, \texttt{pycg}, \texttt{degrade:}\cdot, \texttt{shuffled:}\cdot, \texttt{kinds:}\cdot, \texttt{exclude\_kinds:}\cdot\}$ (`src/repolens/store/views.py`), a retrieval or learned ranking system $\mathcal{S}_\theta$ defines a deterministic scoring function:

$$s_\theta(q, u \mid G_\nu) \in \mathbb{R}, \qquad u \in \mathcal{U}(\mathcal{R}) \tag{1}$$

- **Equation (1) — Scoring Function.** *Terms:* $s_\theta(q, u \mid G_\nu)$ is the relevance score produced by unsupervised system $\mathcal{S} \in \{\texttt{B0}, \texttt{B1}, \texttt{B2}, \texttt{B3}, \texttt{B4}, \texttt{B4a}, \texttt{B5}\}$ or supervised ranker $\mathcal{S}_\theta \in \{\texttt{B6}, \texttt{B7}, \texttt{B6a}, \texttt{B7a}, \texttt{B6d}, \texttt{B8}, \texttt{B6f}, \texttt{B7f}\}$ over graph view $G_\nu$. *Implementation:* `src/repolens/retrieve/systems.py::run_system_query` and `src/repolens/rank/cv.py::score_query_end_to_end`. *Parameters:* Tie-breaking uses `(-round(score, 12), node_id)` in retrieval (`systems.py:432`) and `(-model_score, -b2_bm25f_score, doc_id)` in end-to-end learned ranking (`cv.py:42`).

A ranking $\pi_q = (u_{(1)}, u_{(2)}, \dots, u_{(|\mathcal{U}|)})$ sorts $\mathcal{U}(\mathcal{R})$ in non-increasing order of $s_\theta(q, u \mid G_\nu)$ with deterministic tie-breaking. Each pair $(q, u)$ has an unobserved human relevance grade $y(q, u) \in \{0, 1, 2\}$ (`0` = irrelevant, `1` = supporting/contextual, `2` = direct primary evidence). For any ranked candidate $u$, the deterministic evidence engine produces a bundle $B(q, u) = \langle P^*, \mathcal{A}, \mathcal{T}, \mathcal{W} \rangle$, where $P^*$ is a lexicographically optimal bounded path (length $\le 3$) from top-10 `B2` seeds (`evidence/paths.py`), $\mathcal{A}$ is optional linear/TreeSHAP feature attribution (`rank/learners.py`), $\mathcal{T}$ is a sequence of template-instantiated provenance-tagged statements (`evidence/builder.py`), and $\mathcal{W}$ contains explicit partial-parse and language-capability caveats.

---

## 3.2 Architecture, Tiers, and Determinism Guarantees

RepoLens executes five sequential stages (`src/repolens/pipeline.py::index_codebase`):
1. **Ingest (`src/repolens/ingest/`):** Sorted directory walk, ignore rules, binary/encoding checks, language detection, SHA-256 `content_hash`, and separated LOC counts.
2. **Parse (`src/repolens/adapters/`):** Pure, stateless per-file extraction (`LanguageAdapter.extract`) producing `ExtractedFacts` (cached when `--incremental` is enabled via `ParseCache`).
3. **Graph Build (`src/repolens/graph/`):** Sorted deterministic merge of files, directories, modules, classes, functions, containment, inheritance, calls, and Phase-1 intra-repo import resolution into `GraphIR`.
4. **Resolve & Metrics (`src/repolens/resolve/`, `src/repolens/metrics/`):** Execution of ordered `ResolutionProvider` plugins (`native`, `naive_name`, optional `pycg`) conserving Phase-1 `edge.id` values, plus AST-based per-function complexity metrics (`function_metrics`).
5. **Store & Report (`src/repolens/store/`, `src/repolens/metrics/report.py`):** Atomic SQLite WAL transaction (`ensure_migrated` to Schema v3) and `RunReport` JSON emission with per-stage timings and `StageMemorySampler` RSS metrics.

**Offline Core Guarantee (`D-1-01`).** Zero runtime network calls occur during core indexing, resolution, feature extraction, ranking, evidence generation, Q&A routing, or Learning Workspace browsing. All seven `tree-sitter` grammars (`tree-sitter 0.25.2`, Python `0.25.0`, JS `0.25.0`, TS `0.23.2`, Java `0.23.5`, Go `0.25.0`, C `0.24.2`, C++ `0.23.4`) load from compiled local wheels, verified with network sockets blocked (`results/audit/AUDIT_REPORT.md`).

**Honesty Tiers & Capability Manifests (`src/repolens/adapters/base.py`).** Each `LanguageAdapter` returns a frozen `CapabilityManifest` declaring `language`, `tier` (`Tier.TIER_0 = 0`, `Tier.TIER_1 = 1`, `Tier.TIER_2 = 2`), `extractor_name`, `extractor_version`, `resolution_depth`, and boolean flags (`supports_symbols`, `supports_containment`, `supports_imports`, `supports_calls`, `supports_inheritance`, `supports_implements`, `supports_docstrings`, `supports_visibility`, `supports_complexity_ast`). Arbitrary non-binary text files receive `Tier 0` (`tier0-text`, `FileRecord` and `CONTAINS` edge from parent directory only). Seven languages receive `Tier 1` CST parsing; Phase-2 providers upgrade edges to `Tier 2` semantics while preserving raw `Tier 1` rows.

**Function Policy and Qualified Names (`docs/LANGUAGE_SUPPORT.md`, Appendix C).** Named functions, methods, constructors, and bound JS/TS arrow/function expressions (`const f = (...) => ...`, class field arrow functions) become `NodeKind.FUNCTION` nodes (`raw_kind` distinguishes `"arrow_function"`, `"function_expression"`, `"declaration"`). Anonymous inline lambdas/callbacks (`lambda`, `arr.map(x => ...)`, Java `x -> ...`, Go `func(){}`, C++ `[](...){}`) are *not* emitted as `FUNCTION` nodes; call sites inside them are attributed to the nearest enclosing named function/method (or the file's `module` node). Template/generic declarations emit one node without monomorphization. In C/C++, body definitions take precedence over forward declarations in `.c`/`.cpp`, whereas un-implemented prototypes in `.h`/`.hpp`/`.hh`/`.hxx` (`_HEADER_EXTS`, `c_cpp_adapter.py:26`) are emitted with `raw_kind="declaration"`. Duplicate `(repo_rel_path, kind, qualified_name)` tuples receive deterministic `ordinal` indices `0, 1, 2, ...` sorted by `(start_line, start_col, start_byte)`.

---

## 3.3 Ingestion (`src/repolens/ingest/`)

**Ignore Rules (`src/repolens/config.py:12-129`, `ingest/ignore.py:20-132`).** Traversal (`discover_codebase`) sorts directory entries lexicographically (`discovery.py:180`), prevents symlink cycles via `(st_dev, st_ino)` tracking (`SYMLINK_LOOP`) and ancestor path resolution, and enforces `DEFAULT_MAX_FILE_SIZE_BYTES = 1 MiB` (`1,048,576` bytes; larger files emit `TOO_LARGE` and `ParseStatus.SKIPPED`). Directory basenames matching `BUILTIN_IGNORE_DIRS` (27 directories: `.git`, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, `__pycache__`, etc.) are pruned without descending; hierarchical `.gitignore` files are evaluated per subtree via `pathspec.PathSpec.from_lines("gitignore", lines)`. Files matching `BUILTIN_IGNORE_FILENAMES` (16 lockfiles/OS files $\to$ `IGNORED_LOCKFILE`), `_GENERATED_SUFFIXES` (15 minified/protobuf/generated suffixes $\to$ `IGNORED_GENERATED`), or `BUILTIN_IGNORE_SUFFIXES` (`IGNORED_BINARY_EXT`) are recorded in `files` with `ParseStatus.SKIPPED` and diagnostic reason codes. Test paths (`is_test_path`) flag files inside `{"test", "tests", "__tests__", "spec", "specs", "testdata"}` or matching test prefix/suffix patterns (`test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `test.java`, `tests.java`).

**Language Detection (`ingest/language.py:89-125`).** Priority order: (1) exact lowercase filename (`makefile`, `gnumakefile`, `dockerfile`, `cmakelists.txt`, `license`, `readme`, `go.mod`); (2) `.h` disambiguation inspecting up to `32,768` bytes (`raw_bytes[:32768]`) for 18 `_CPP_HEADER_MARKERS` (`namespace `, `class `, `template<`, `template <`, `public:`, `private:`, `protected:`, `#include <iostream>`, `#include <vector>`, `#include <string>`, `constexpr `, `noexcept`, `nullptr`, `typename `, `decltype(`, `std::`, `FMT_BEGIN_NAMESPACE`, `DOCTEST_`) $\to$ `"cpp"`, else `"c"`; (3) lowercase extension map (`_EXTENSION_MAP`, adding `.ipp`/`.tpp` for C++); (4) `#!` shebang fallback (`python`, `node`/`deno`/`bun`, `sh`/`bash`/`zsh`, `ruby`); (5) `"text"` default.

**Binary Check, Decoding, and LOC (`ingest/decoding.py:5-34`, `metrics/loc.py:5-84`).** `is_binary_bytes` inspects the leading `_BINARY_SAMPLE_SIZE = 8192` bytes, returning `True` if `0x00` occurs or if non-whitespace control characters (`b < 32` and `b not in {8, 9, 10, 12, 13}`) exceed `30%`. Text decoding follows the strict fallback chain: `utf-8` $\to$ `cp1252` $\to$ `latin-1` $\to$ `utf-8(errors="replace")`, emitting `NON_UTF8_FALLBACK` whenever fallback occurs. `count_loc` classifies each line into `blank`, `comment` (`#` for hash languages; `//` and multi-line `/* ... */` for C-family/JS/TS/Java/Go), or `code` (`loc_total = loc_code + loc_comment + loc_blank`).

**Coverage Formulas (`metrics/report.py:21-54`, `store/queries.py:56-82`).** Let $\mathcal{F}$ be all seen files, $\mathcal{I}_{\text{vendor}} = \{\texttt{IGNORED\_GITIGNORE}, \texttt{IGNORED\_GENERATED}, \texttt{IGNORED\_LOCKFILE}, \texttt{IGNORED\_BINARY\_EXT}, \texttt{LANGUAGE\_FILTERED}\}$, and $\mathcal{F}_{\text{code}} = \{f \in \mathcal{F} : \text{tier}(f) \ge 1 \land \text{reason}(f) \notin \mathcal{I}_{\text{vendor}}\}$:

$$\text{coverage\_all} = \frac{|\{f \in \mathcal{F} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}|} \tag{2}$$

$$\text{coverage\_code} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}_{\text{code}}|} \tag{3}$$

$$\text{clean\_parse\_rate} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) = \texttt{parsed}\}|}{|\mathcal{F}_{\text{code}}|} \tag{4}$$

- **Equations (2)–(4) — Coverage and Clean-Parse Metrics.** *Implementation:* `src/repolens/metrics/report.py::compute_coverages` (`lines 21-54`) and `src/repolens/store/queries.py` (`lines 56-82`). *Defaults:* Returns `0.0` if $|\mathcal{F}| = 0$ in Eq. (2) and `1.0` if $|\mathcal{F}_{\text{code}}| = 0$ in Eqs. (3)–(4), rounded to 4 decimals. All 16 diagnostic reason codes across `ingest`, `parse`, `graph`, and `resolve` are cataloged in Appendix F.

---

## 3.4 Parsing, Python Enrichment, Macro Retry, and `SourceReader`

**Tree-sitter Extraction (`src/repolens/adapters/`).** Each Tier-1 language defines declarative S-expression queries in `src/repolens/adapters/queries/<lang>.scm` (with `tsx.scm` for `.tsx` files) capturing classes/structs/interfaces/enums, functions/methods/constructors/assigned arrows, import/include statements, and call/new expressions.

**Python Dual-Parser Strategy (`adapters/python_adapter.py:69-96, 294-379`, `D-1-06`).** `tree-sitter-python` serves as the primary parser because it recovers partial CSTs around syntax errors. In parallel, stdlib `ast.parse(content)` builds an enrichment map keyed by `(node.lineno, node.col_offset)` traversing statement containers (`body`, `orelse`, `finalbody`, `handlers`, `cases`) to attach exact `decorators` (`ast.unparse`), `docstring` (`ast.get_docstring(..., clean=False)`), and `bases`. If `ast.parse` raises `SyntaxError`, the adapter falls back cleanly to tree-sitter-only docstrings/bases (`_ts_python_docstring`, `_ts_python_bases`), sets `ParseStatus.PARTIAL`, and emits `SYNTAX_ERROR_PARTIAL`.

**C/C++ Macro-Neutralised Retry (`adapters/c_cpp_adapter.py:30-185`, `D-2-02`).** When `root.has_error` is `True` and `enable_macro_retry=True`, `neutralise_macros_preserve_offsets` decodes `raw_bytes` using 1:1 `"latin-1"` byte mapping and applies four equal-length, newline-preserving transformations:
1. Unwrap return-type macro wrappers matching `\b(CJSON_PUBLIC)\s*\(([^()\n]*)\)` by replacing the macro name and outer parentheses with ASCII spaces while leaving the inner return type at its exact original byte offset.
2. Blank known attribute/export/warning macro calls (`DOCTEST_*`, `FMT_ENABLE_IF`, `__declspec`, `__attribute__`) with equal-length ASCII spaces.
3. Blank word-boundary tokens in `BUILTIN_MACRO_TOKENS | extra_macros` with equal-length ASCII spaces.
4. Blank standalone ALL-CAPS macro lines (`^[ \t]*([A-Z][A-Z0-9_]{3,}(?:\([^()\n]*\))?)[ \t]*$`, excluding `TRUE`, `FALSE`, `NULL`, `EOF`) while preserving leading indentation.

Because every byte is replaced 1-for-1 (and `\n` is never altered), every `start_line`, `start_col`, `start_byte`, and `end_byte` coordinate in the retried CST remains exact in the untouched original file bytes. The retry tree is adopted **only** if at least one replacement occurred and `_count_ts_errors(retry_tree.root_node) < _count_ts_errors(root)` (counting `ERROR` and `MISSING` nodes), emitting `MACRO_NEUTRALISED_REPARSE` (`info`).

**Coordinate Semantics and `SourceReader` (`ingest/source_reader.py:11-72`, `D-1-03`).** Line numbers (`start_line`, `end_line`) are 1-based; column offsets (`start_col`, `end_col`) are 0-based *byte offsets within the line* (matching `tree-sitter` native `Point.column`); file ranges (`start_byte`, `end_byte`) are 0-based *file byte offsets*. `SourceReader.read_text` re-reads raw bytes from disk, verifies `sha256(raw_bytes) == file.content_hash` (raising `SourceIntegrityError` on mismatch), slices `[start_byte:end_byte]`, and decodes with `file.encoding`.

---

## 3.5 Graph IR Formal Definition, Deterministic IDs, and Schema Evolution

**Definition (Graph IR).** RepoLens represents a codebase snapshot as a typed, attributed, directed multigraph:

$$G = (V, E, \kappa_V, \kappa_E, \sigma, \pi) \tag{5}$$

- **Equation (5) — Graph IR Tuple.** *Terms:*
  - $V$ is the finite set of nodes (`NodeRecord`), partitioned by $\kappa_V : V \to \{\texttt{repository}, \texttt{directory}, \texttt{file}, \texttt{module}, \texttt{class}, \texttt{function}, \texttt{external}\}$.
  - $E \subseteq V \times (V \cup \{\bot\}) \times \Sigma_{\text{site}}$ is the finite set of directed edges (`EdgeRecord`), partitioned by $\kappa_E : E \to \{\texttt{contains}, \texttt{imports}, \texttt{calls}, \texttt{inherits}, \texttt{implements}, \texttt{references}, \texttt{tests}\}$. Every edge has non-null `src` $\in V$ (module-level imports and calls attach to the file's `module` node, `D-1-04`).
  - $\sigma : E \to \{\texttt{resolved}, \texttt{ambiguous}, \texttt{unresolved}, \texttt{dynamic}\}$ assigns resolution status, subject to the SQLite endpoint invariant: $\sigma(e) = \texttt{resolved} \implies \text{dst}(e) \in V$ (non-null), and $\text{dst}(e) = \bot \implies \sigma(e) \in \{\texttt{ambiguous}, \texttt{unresolved}, \texttt{dynamic}\}$ (external imports point to an `EXTERNAL` node while keeping $\sigma(e) = \texttt{unresolved}$).
  - $\pi$ maps nodes, edges, files, and diagnostics to attributes (`signature`, `docstring`, `visibility`, `is_test`, `raw_kind`, `call_site`, `candidates`, `method`, `reason`, `confidence`, `function_metrics`).

**Deterministic ID & Hash Equations (`src/repolens/graph/ids.py:16-170`, `D-1-02`, `D-1-07`).** Let $H_{32}(p, x_1, \dots, x_m)$ denote the 32-hex-character (128-bit) SHA-256 prefix over length-prefixed UTF-8 segments (`ids.py:16-23`, *not* `\x00`-delimited as erroneously phrased in `docs/ARCHITECTURE.md:261`):

$$H_{32}(p, x_1, \dots, x_m) = \text{SHA256}\!\left(\big\|_{j=0}^{m} \text{ASCII}(\lvert \text{utf8}(x_j) \rvert) \parallel \text{``:''} \parallel \text{utf8}(x_j)\right)_{[0:32]}, \quad x_0 = p \tag{6}$$

$$\text{id}_{\text{node}}(v) = H_{32}(\texttt{"node"}, \text{path}(v), \kappa_V(v), \text{qname}(v), \text{str}(\text{ordinal}(v))) \tag{7}$$

$$\text{id}_{\text{ext}}(v) = H_{32}(\texttt{"external"}, \text{lang}(v), \text{qname}(v)) \tag{8}$$

$$\text{id}_{\text{edge}}(e) = H_{32}(\texttt{"edge"}, \text{src}(e), \kappa_E(e), \text{fid}(e), \text{sline}(e), \text{scol}(e), \text{tname}(e), \text{str}(\text{ord}(e))) \tag{9}$$

$$\text{graph\_hash}(G) = \text{SHA256}_{64}\!\left(\big\|_{v \in \text{sort}(V)} \text{json}(v) \parallel \text{``\textbackslash n''} \;\parallel\; \big\|_{e \in \text{sort}(E)} \text{json}(e) \parallel \text{``\textbackslash n''}\right) \tag{10}$$

$$\text{id}_{\text{snap}}(S) = H_{32}(\texttt{"snapshot"}, \text{input\_kind}, \text{root\_name}, \text{git\_commit} \lor \texttt{""}, \text{graph\_hash}(G)) \tag{11}$$

- **Equations (6)–(11) — Content-Addressed Identity System.** *Terms:* `fid(e)` is `call_site.file_id or ""`, `sline(e)` and `scol(e)` use `str(x) if x is not None else "-1"` (preserving valid `0`-based columns, `ids.py:66-67`), `tname(e)` is `target_name or ""`. *Crucial invariant (`D-1-02`):* $\text{id}_{\text{edge}}(e)$ intentionally **excludes** `dst`, `status`, `candidates`, and `provenance` so Phase-2 providers can upgrade edges in place without changing Edge IDs. Similarly, $\text{graph\_hash}(G)$ and $\text{id}_{\text{snap}}(S)$ **exclude** `root_path` and `created_at` so identical checkouts across machines produce identical IDs. *Implementation:* `src/repolens/graph/ids.py::make_node_id`, `make_external_node_id`, `make_edge_id`, `compute_graph_hash`, `make_snapshot_id`.

**SQLite Schema v1–v3 (`src/repolens/store/schema.py`, `migrations.py`).** Every connection enforces WAL concurrency and foreign keys (`PRAGMA journal_mode=WAL; synchronous=NORMAL; foreign_keys=ON; temp_store=MEMORY; cache_size=-64000;`).
- **Schema v1 (`v1_initial`):** `schema_migrations`, `snapshots`, `files`, `nodes`, `edges`, `diagnostics` (CHECK `stage IN ('ingest','parse','graph','store','resolve')`), `run_reports`, plus 9 B-tree indexes.
- **Schema v2 (`v2_phase2_resolutions_metrics`):** Adds `method, reason, candidate_count, provider` to `edges`; creates `edge_resolutions` (`PRIMARY KEY (snapshot_id, edge_id, provider)`) and `function_metrics` (`PRIMARY KEY (snapshot_id, node_id)`) plus 3 indexes (`idx_edge_resolutions_provider`, `idx_edge_resolutions_method`, `idx_function_metrics_cyc`).
- **Schema v3 (`v3_phase3_retrieval_and_features`):** Adds `retrieval_caches`, `edge_views` (`view_kind IN ('degraded','shuffled')`), and `feature_runs` plus 2 indexes without mutating historical Phase 1–2 snapshots. Phase 6/7 user progress and caches live in a separate `learn.db` (Schema v2, `learn/store.py`, `D-7-05`) so `repolens.db` Schema v3 remains untouched.

---

## 3.6 Static Resolution Framework (`src/repolens/resolve/`)

**Providers & Provenance (`registry.py`, `base.py`, `naive_provider.py`, `pycg_wrapper.py`).** `ProviderRegistry` supports three providers executing in topological `depends_on` order:
1. `native` (`NativeResolutionProvider`, all 7 Tier-1 languages): full intra-file binding + import/package/header + MRO/CHA + receiver inference + extras (`IMPLEMENTS`, `REFERENCES`, `TESTS`).
2. `naive_name` (`NaiveNameProvider`, all 7 languages): strips module/namespace prefixes (`raw.rsplit(".", 1)[-1].rsplit("::", 1)[-1]`) and matches `global_funcs_by_lang_name[(lang, simple)]`: $1 \to \texttt{resolved}$; $2\text{--}10 \to \texttt{ambiguous}$; $0$ or $>10 \to \texttt{unresolved}$ (`NO_CANDIDATE`, `rank_info={"overflow": len > 10}`). Always records `method="naive_name"`, `confidence=LOW`.
3. `pycg` (`PyCGProvider`, Python only, `.eval_venvs/pycg` with `PyCG` case-shim `D-2-08`): runs PyCG on `.py` files, normalizes dotted names (stripping `src.`/`lib.`/`.__init__`), matches `(edge.src, node.name == raw_tgt)`: $1 \to \texttt{resolved}$ (`external_tool`, `MEDIUM`); $>1 \to \texttt{ambiguous}$ (`LOW`, capped at 10).

All providers write to `edge_resolutions`; only the primary provider (`native` if selected, else `provider_names[0]`) updates `edges` and recomputes `graph_hash`. Method-to-confidence mappings (`enums.py:120-137`, noting code override `TESTS_BY_NAME -> LOW` at `native_provider.py:1585`) and reason codes (`UnresolvedReason`, `DynamicReason`) are detailed in Appendices E and F.

**Scope/Binding Extraction & Project Configs (`bindings.py`, `project_config.py`).** `extract_file_bindings` collects `CLASS`/`FUNCTION` byte spans sorted by `(start_byte, -end_byte)` and resolves nested scopes in $O(\log S)$ via `bisect_right` (`_enclosing_scope`, `bindings.py:133-146`), extracting import bindings, variable/field/parameter/return types, constructor assignments, 1-hop variable aliases, C/C++ function-pointer variables, dynamic call sites, callback/decorator references, and C/C++ test macro spans (`TEST`, `TEST_F`, `TEST_CASE`, `SCENARIO`). `ProjectConfigs` (`project_config.py`) parses relaxed JSON (stripping comments and trailing commas) from `tsconfig.json` (recursive relative `extends`, `baseUrl`, `paths` wildcard mapping), `package.json` `workspaces` (resolving `types -> typings -> module -> main -> exports["."] -> index.*`), and `compile_commands.json` (`-I` and `-isystem` include paths).

**Inheritance Linearization & CHA (`symbol_table.py:137-250`).** For Python classes, `compute_mro` computes **C3 linearization**:

$$L[C] = [C] + \text{merge}\!\left(L[P_1], L[P_2], \dots, L[P_n], [P_1, P_2, \dots, P_n]\right) \tag{12}$$

- **Equation (12) — C3 Method Resolution Order.** *Terms:* $P_1, \dots, P_n$ are direct bases in declaration order; `merge` selects at each step the head of the earliest list that does not appear in the tail (`other[1:]`) of any remaining list, falling back to cycle-safe pre-order DFS (`_dfs_mro`) if an inconsistent hierarchy or cycle occurs. For Java, JS, TS, C++, and Go, `_dfs_mro` traverses `direct_parents` then `impl_parents`.
- **Class Hierarchy Analysis (CHA):** For interface/abstract receivers or classes with subclasses, `get_subtypes(C)` runs BFS over `direct_children | impl_children`, and `lookup_cha_methods(C, m)` returns the candidate set:

$$\mathcal{C}_{\text{CHA}}(C, m) = \bigcup_{C' \in \{C\} \cup \text{BFS}_{\text{sub}}(C)} \text{members}(C', m) \tag{13}$$

**Per-Language Import Resolution (`graph/imports.py`, `native_provider.py`).**
- *Python:* Relative `level` walks up `max(0, level - 1)` directories, probing `.py`, `.pyi`, `/__init__.py`; non-relative searches `""` and `"src"` prefixes with parent-package fallback for `from pkg.mod import sub`.
- *JS/TS:* Relative specs strip `.js/.jsx/.mjs/.cjs` to probe `.ts/.tsx/.mts/.cts/.js/.jsx` and `/index.*`; non-relative aliases check `package.json` workspaces, `tsconfig.json` `paths`, and `baseUrl`.
- *Java:* Package suffix `java_by_pkg_dir` (for `pkg.*` $\to$ `AMBIGUOUS` if $>1$ file) and `a/b/C.java` suffix match (`static` member imports fall back to enclosing class file).
- *Go:* Reads root `go.mod` `module <path>`, maps package directory to all non-`_test.go` `.go` files (`AMBIGUOUS` when multi-file package, recorded in `go_pkg_imports_by_file` so `pkg.Sym` still resolves in Pass 2).
- *C/C++:* Quoted `#include "..."` checks `[src_dir/spec, spec, include/spec, src/spec]`; Phase 2 applies `compile_commands.json` `-I`/`-isystem` directories (`HIGH` confidence) and non-ambiguous non-stdlib header basename fallback (`MEDIUM` confidence).

**Exact Call-Resolution Order (`native_provider.py:501-842`).**

```text
Algorithm 1: Native Call-Site Resolution (resolve_call_edge)
Input:  CALLS edge e, FileBindings fb, SymbolTable T, ProjectConfigs cfg, options
Output: EdgeResolutionRecord(dst, status, method, reason, candidates, confidence)
 1: if (e.line, e.col) in fb.dynamic_calls then
 2:   return (None, DYNAMIC, local_binding, fb.dynamic_calls[(e.line, e.col)], HIGH)
 3: arity <- infer_call_arity(e) if lang in {java, cpp} else None
 4: if callee is super().m or super.m then resolve via T.compute_mro(cls)[1:] -> INHERITED_MEMBER
 5: callee <- fb.var_aliases.get((scope, callee), fb.var_aliases.get(("", callee), callee))
 6: if lang in {c, cpp} and ALL_CAPS_RE.match(callee) then
 7:   return (None, UNRESOLVED, raw_unresolved, MACRO, LOW)
 8: sep <- "->" if (lang in {c,cpp} and "->" in callee) else ("::" if (lang=="cpp" and "::" in callee) else ".")
 9: if sep not in callee then                           // Bare / free call
10:   try: (2a) nested function in enclosing FUNCTION    -> LOCAL_BINDING (HIGH)
11:        (2b) implicit `this` method (java/cpp) + arity -> SELF_THIS_MEMBER / INHERITED_MEMBER
12:        (2c) same-module symbol (class -> __init__)   -> LOCAL_BINDING / CONSTRUCTOR (HIGH)
13:        (2d) imported binding (+ TS alias / Go pkg)   -> IMPORT_BINDING / CONSTRUCTOR (HIGH)
14:        (2e) same package (Go/Java) or header/same-stem (C/C++) -> SAME_PACKAGE / SAME_HEADER_DECL (MED)
15:        (2f) builtin symbol -> UNRESOLVED(BUILTIN_OR_STDLIB); external import -> UNRESOLVED(EXTERNAL_PACKAGE)
16: else                                                 // Qualified / receiver call: recv <sep> member
17:   try: (3a) self/cls/this/this-> or Go receiver var -> SELF_THIS_MEMBER / INHERITED_MEMBER (HIGH/MED)
18:        (3b) same-module Class.m, Go pkg.Sym, imported mod.fn or Cls.m -> QUALIFIED_NAME / IMPORT_BINDING (HIGH)
19:        (3c) receiver type inference (var/field/return/NewX) + MRO/Go-embed/CHA -> LOCAL/INHERITED (HIGH/MED)
20:        (3d) builtin or external/stdlib receiver -> UNRESOLVED(BUILTIN_OR_STDLIB | EXTERNAL_PACKAGE)
21: if options.fallback_name_match != "off" then         // Global fallback on simple name + arity filter
22:   cands <- filter_by_arity(T.global_by_lang_name[(lang, simple)], arity)
23:   if |cands| == 1 then return (cands[0], RESOLVED, global_unique_name, LOW)
24:   if |cands| > 1  then return (None, AMBIGUOUS, global_unique_name, cands[:10], |cands|, LOW)
25: return (None, UNRESOLVED, raw_unresolved, TEMPLATE_OR_GENERIC | PARSE_PARTIAL | NO_CANDIDATE, LOW)
```

*Complexity of Algorithm 1:* Let $N_{\text{nodes}} = |V|$ and $E_{\text{calls}} = |E_{\text{calls}}|$. Symbol table construction takes $O(N_{\text{nodes}})$ time and space; binding extraction takes $O(\sum_f |AST_f| \log S_f)$ via `bisect_right`; each call site resolves in $O(1)$ hash lookups plus bounded $O(|\text{MRO}|)$ or $O(|\mathcal{C}_{\text{CHA}}|)$ checks, giving $O(N_{\text{nodes}} + E_{\text{calls}} \cdot \bar{d}_{\text{hier}})$ overall time.

**Dynamic Constructs, Ambiguity Cap, Extras (`native_provider.py:1157-1586`).** Dynamic call tagging (`bindings.py`) detects: Python `getattr`/`setattr`/`delattr`/`hasattr` (`REFLECTION`), `eval`/`exec`/`compile` (`EVAL_OR_EXEC`), `__import__`/`importlib.import_module` (`DYNAMIC_IMPORT`), `globals`/`locals` (`FUNCTION_POINTER_OR_CALLBACK`); JS/TS `eval`/`Function` (`EVAL_OR_EXEC`), dynamic `import()` or non-literal `require()` (`DYNAMIC_IMPORT`), `.bind`/`.call`/`.apply` (`THIS_REBINDING`), `subscript_expression` calls (`FUNCTION_POINTER_OR_CALLBACK`); Java `Class.forName`/`MethodHandles.lookup`/`.invoke`/`.getMethod`/`.getDeclaredMethod` (`REFLECTION`); Go `reflect.*` (`REFLECTION`); C/C++ parenthesized/function-pointer calls (`FUNCTION_POINTER_OR_CALLBACK`). Candidate lists are capped at `_MAX_AMBIGUOUS = 10`.
- **Go Structural `IMPLEMENTS`:** For Go interfaces $I$ (excluding empty `interface{}`/`any`) and structs $S$ (incorporating 1-level embedded structs), `native_provider.py:1157-1257` computes method-signature sets $\mathcal{M}(X) = \{(\text{name}(m), \text{arity}(m))\}$ and emits `IMPLEMENTS` (`structural_method_set`, `MEDIUM`) whenever $\mathcal{M}(I) \subseteq \mathcal{M}(S)$, capped at `_MAX_STRUCTURAL_IMPL = 500` (`STRUCTURAL_IMPL_CAPPED`). *(Discrepancy noted: TS structural `IMPLEMENTS` is described in `docs/LANGUAGE_SUPPORT.md:78` but not implemented in `_emit_structural_implements`.)*
- **`REFERENCES`:** Resolves Python decorators, Python callback arguments, and JS/TS callback arguments (`_MAX_REFS_PER_FILE = 500`).
- **Static `TESTS`:** Links test functions (and C/C++ `test_macro` spans) strictly to non-test production nodes (`never test -> test`) via three methods: (1) `tests_by_call` (`HIGH`), (2) `tests_by_import` (`MEDIUM`, `[:20]` test functions per file), and (3) `tests_by_name` (`LOW` in `native_provider.py:1585`, stripping `test_`/`_test`/`.test`/`.spec`/`tests`/`test`). Per-language `resolution_depth` and fixture pass rates (`83.8%`–`100.0%`) appear in Appendix D.

---

## 3.7 Function Metrics and Complexity (`src/repolens/metrics/`)

For each Tier-1 `NodeKind.FUNCTION` node $f$, `compute_function_metrics` (`src/repolens/metrics/complexity.py:130-240`) evaluates McCabe cyclomatic complexity from declarative AST rules in `src/repolens/metrics/decision_points.yaml`:

$$M(f) = 1 + \sum_{k \in \mathcal{D}_{\text{lang}}} c_k(f) \qquad \left(\text{cf. CFG reference } M = E_{\text{cfg}} - N_{\text{cfg}} + 2P\right) \tag{14}$$

- **Equation (14) — AST Cyclomatic Complexity.** *Terms:* $\mathcal{D}_{\text{lang}}$ is the union of `branch_nodes`, `ternary_nodes`, `comprehension_if_nodes`, and `boolean_ops` for the file's language; $c_k(f)$ is the count of matching AST nodes inside $f$'s byte span excluding subtrees rooted at nested `lambda_boundary_nodes`. *Implementation:* `src/repolens/metrics/complexity.py::compute_function_metrics` (`lines 157-196`).

**TABLE 12.** Declarative Decision-Point and Boundary Rules (`src/repolens/metrics/decision_points.yaml`).

| Language | `branch_nodes` | `ternary` / `comp_if` | `boolean_ops` | `lambda_boundary_nodes` (Stop Rule) |
|---|---|---|---|---|
| **Python** | `if_statement`, `elif_clause`, `for_statement`, `while_statement`, `except_clause`, `match_statement`, `case_clause` | `conditional_expression`, `if_clause` | `and`, `or` | `lambda`, `function_definition` |
| **JavaScript / TS** | `if_statement`, `for_statement`, `for_in_statement`, `while_statement`, `do_statement`, `switch_case`, `catch_clause` | `ternary_expression` | `&&`, `\|\|` | `arrow_function`, `function_expression`, `function_declaration` |
| **Java** | `if_statement`, `for_statement`, `enhanced_for_statement`, `while_statement`, `do_statement`, `switch_block_statement_group`, `switch_rule`, `catch_clause` | `ternary_expression` | `&&`, `\|\|` | `lambda_expression`, `method_declaration` |
| **Go** | `if_statement`, `for_statement`, `expression_case`, `type_case`, `communication_case` | `—` | `&&`, `\|\|` | `func_literal`, `function_declaration` |
| **C** | `if_statement`, `for_statement`, `while_statement`, `do_statement`, `case_statement` (non-`default`) | `conditional_expression` | `&&`, `\|\|` | `function_definition` |
| **C++** | `if_statement`, `for_statement`, `for_range_loop`, `while_statement`, `do_statement`, `case_statement` (non-`default`), `catch_clause` | `conditional_expression` | `&&`, `\|\|` | `lambda_expression`, `function_definition` |

Notice the boundary rule (`complexity.py:157-158`): when traversal encounters a `lambda_boundary_nodes` child distinct from `fn_node`, recursion stops immediately so inner functions and inline lambdas do not inflate enclosing $M(f)$. Additionally, C/C++ `default:` (`case_statement` without a `value` child) and JS/TS `switch_default` and optional chaining (`?.`) are excluded (`complexity.py:168-175`, `decision_points.yaml:4`). The same traversal records `max_nesting` (maximum depth of `nesting_nodes`), `branch_count`, `return_count`, `call_count`, and `param_count` (comma-splitting signature at depth 0 of `()<>[]{}`, stripping leading `self`/`cls` in Python).

---

## 3.8 Graph Perturbation: Edge Degradation and Degree-Preserving Rewiring

To test counterfactual graph sensitivity (`E2`, `E3`, `E4`) without mutating immutable Phase 1–2 snapshots, RepoLens provides composable read-only SQLite views and in-memory filters (`src/repolens/store/degrade.py`, `src/repolens/store/views.py`).

**Edge Degradation (`degrade.py:18-131`).** `select_surviving_edge_ids(edges, drop, seed, mode)` always retains `EdgeKind.CONTAINS`, groups non-`CONTAINS` edges according to `mode` $\in \{\texttt{random}, \texttt{by\_kind}, \texttt{by\_status}\}$, sorts each group by `e.id`, shuffles deterministically using `SHA-256(f"{seed}:{mode}:{len(group)}")[:8]`, and keeps $\max(0, \text{round}(|g| \cdot (1 - \text{drop})))$ edges. Persisted via table `degraded_{out_view}` and SQLite view `{out_view}` (`default = "degraded_edges"`).

**Maslov–Sneppen Degree-Preserving Rewiring (`views.py:22-151`, `D-3-03`, `D-5-07`).** `shuffle_edges_in_memory(edges, seed)` partitions resolved/targeted non-`CONTAINS` edges (`e.dst is not None`) by `EdgeKind` in sorted `e.id` order. Within each kind having $n \ge 2$ edges and $\ge 2$ distinct sources and targets, it executes $5n$ candidate swaps seeded by `SHA-256(f"shuffle:{seed}:{kind}:{n}")[:8]`:

```text
Algorithm 2: Degree-Preserving Maslov-Sneppen Edge Rewiring (shuffle_edges_in_memory)
Input:  Edges E, integer seed
Output: Rewired edge list preserving exact per-(node, kind) in-degree and out-degree
 1: retain all CONTAINS edges and all edges with dst == None unchanged
 2: for each EdgeKind k in sorted non-CONTAINS groups do
 3:   pairs <- [(e.src, e.dst) for e in sorted_group(k)] ; n <- |pairs|
 4:   if n < 2 or |{u for u,_ in pairs}| < 2 or |{v for _,v in pairs}| < 2 then continue
 5:   rng <- Random(int_from_sha256(f"shuffle:{seed}:{k.value}:{n}"[:8]))
 6:   for step = 1 to 5 * n do
 7:     i, j <- rng.randrange(n), rng.randrange(n)
 8:     if i == j then continue
 9:     (u1, v1) <- pairs[i] ; (u2, v2) <- pairs[j]
10:     if u1 in (u2, v2) or v1 in (u2, v2) then continue   // Prevents self-loops & identity swaps
11:     pairs[i] <- (u1, v2) ; pairs[j] <- (u2, v1)
```

*Degree-preservation proof sketch:* Replacing $(u_1, v_1), (u_2, v_2)$ with $(u_1, v_2), (u_2, v_1)$ leaves $\text{deg}^+_k(u_1), \text{deg}^+_k(u_2), \text{deg}^-_k(v_1), \text{deg}^-_k(v_2)$ invariant for every node and kind $k$; line 10 guarantees $u_1 \neq v_2$ and $u_2 \neq v_1$ (zero added self-loops) and $u_1 \neq u_2, v_1 \neq v_2$ (no vacuous identity swaps). *Time/space complexity:* $O(|E| \log |E|)$ for deterministic sorting plus $O(|E|)$ swap steps and $O(|E|)$ memory.

*Honest note on earlier no-op bug and fix (`D-5-07`):* Prior to independent audit remediation `D-5-07`, line 10 read `if u1 in (u2, v2) or v1 in (u2, v1): continue`, which evaluated `v1 in (u2, v1)` as `True` on every iteration and yielded `rewired = 0` while degree-equality unit tests passed vacuously. Fixing the predicate to `v1 in (u2, v2)` and adding `assert rewired_count > 0` (`tests/unit/test_views_v3.py`) restored genuine rewiring across all 7 languages: `click` `93.6%`, `chi` `94.8%`, `jansson` `96.2%`, `express` `48.3%`, `hono` `98.1%`, `gson` `97.7%`, and `doctest` `94.3%` non-`CONTAINS` edges rewired with `in_deg_ok = True`, `out_deg_ok = True`, and `self_loops_added = 0` `[src: results/audit/RESOLUTION_OF_OD1-4.md]`. All Phase 3 `shuffled` matrices and Phase 4 synthetic controls were regenerated post-fix (`O25`).

---

## 3.9 Parallelism, Incremental Caching, and Instrumentation

**Parallel Parse Pool (`pipeline.py:40, 67-74, 185-258`, `D-2-06`).** Under `--jobs auto`, `AUTO_PARALLEL_MIN_FILES = 300` keeps parsing single-process below 300 parseable files (avoiding Windows `ProcessPoolExecutor` spawn overhead of ~1.4 s observed on `chi`, `click`, and `doctest`) and spawns `min(4, os.cpu_count() or 1)` worker processes at $\ge 300$ files (`chunksize=8`). Regardless of worker count, `build_graph` iterates `sorted(updated_files, key=lambda x: x.repo_rel_path)` and sorts all per-file facts, nodes, edges, and diagnostics, guaranteeing identical `graph_hash` across `--jobs` $\in \{1, 2, 4, 8\}$ (`results/phase2/raw/f1_jobs_scaling.csv`).

**Incremental `ParseCache` (`store/parse_cache.py:24-151`, `D-2-13`).** When `--incremental` is set, `ParseCache` stores JSON-serialized `ExtractedFacts` (`facts_json`, *not* pickle as stated in `docs/ARCHITECTURE.md:380`) in `<out>/cache.db` keyed by the 32-hex SHA-256 of 6 `|`-delimited fields:

$$\text{cache\_key}(f) = \text{SHA256}\!\left(\text{path}(f) \mid \text{content\_hash}(f) \mid \text{ext\_name} \mid \text{ext\_ver} \mid \text{query\_hash}(\text{lang}) \mid \text{schema\_ver}\right)_{[0:32]} \tag{15}$$

- **Equation (15) — ParseCache Key.** *Implementation:* `src/repolens/store/parse_cache.py::make_parse_cache_key` (`lines 59-78`). *Correctness condition:* Because `query_hash` hashes the exact `.scm` bytes (`[:16]`) and `content_hash` hashes exact raw file bytes, a cache hit is sound whenever the adapter grammar, schema, and file bytes are unchanged (`--store-docstrings` and `--no-store-signatures` toggles are applied post-hit in `pipeline.py:176`). Across 20 git commits on `click`, `chi`, and `doctest`, every incremental run yielded bit-identical `graph_hash` (`all_graph_hashes_identical = True`, `eval_incremental.json`).

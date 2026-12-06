# RepoLens Specification Deviations Register (Phases 1–5)

Tracked differences between the phase specifications and the codebase observed during the independent verification audit.

## 1. Logged Architectural Deviations (Accepted in `docs/DECISIONS.md`)
- **`D-1-03` / `P1-14` LF-vs-CRLF `graph_hash`**: `SourceReader` and file `content_hash` operate on raw bytes (`start_byte`/`end_byte`), so changing LF -> CRLF alters raw file byte lengths and `content_hash`, resulting in a different snapshot `graph_hash` (`3041057d...` vs `11845644...`), while Node IDs, Edge IDs, `start_line`, `start_col`, and `qualified_name` remain strictly invariant. (`docs/VIVA_QA.md:16` updated in Part C so docs match this nuance honestly.)
- **`D-2-02` / `P2-06` Macro-Neutralised C/C++ Reparse**: Equal-length blanking retry on parse errors without running `gcc -E` preserves exact byte offsets for `SourceReader`.
- **`D-3-01` & `D-4-01` Quota Fallback & `O2-AMENDMENT` (`fmt` <-> `spdlog`)**: Boundary LOC repos (`retrofit` 139 KLOC Java, `yaml-cpp` 104 KLOC C++) fill exact Phase 3 language quotas; `fmt` moved from `TEST` to `TRAINVAL` fold 4 and replaced with `spdlog` (`clean_parse_rate=0.0`, `func_count=1234`, `meets_quality_pref=False`).
- **`D-5-01` (`O16`) Pure Lexical `L6`**: Replaced `b4a_aider_file_ppr` with pure `query_token_coverage` (`FEATURE_VERSION = 1.0.1`, schema hash `58a3ada6e322a016`), isolating `file_ppr` in exploratory `X8`.
- **`D-5-03` / `D-5-04` UI Graph Renderer & Test Client**: In-repo SVG renderer (`graph.js`) replaces bundled Cytoscape/Sigma; Windows sandbox async socket limitations use `_SyncASGITestClient` exercising real FastAPI routes/middleware without loopback sockets.
- **`D-5-05` TeX / Playwright / Docker Build Gaps**: Vector figures generated via `matplotlib`; `paper/refs.bib` carries explicit `TODO-VERIFY` annotations; `Dockerfile` marked `UNTESTED`.

---

## 2. Unlogged Deviations / Audit Findings Requiring Attention

### A. Frozen 41-Feature Schema vs Original Phase 3 Prompt (`P3-07`)
`src/repolens/features/schema.py` (`FEATURE_VERSION = 1.0.1`, hash `58a3ada6e322a016`) matches `docs/FEATURES.md` word-for-word, produces `0` NaNs on verified extraction tests, and cleanly respects `B6` (`L+C+R`) vs `B7` (`L+C+R+G`) separation. However, compared against the **Phase 3 Prompt Specification** (41 slots `L1..L8`, `C1..C12`, `G1..G14`, `R1..R7`), approximately 25 feature slots have different definitions or names:

| Code | Implemented Name (`features/schema.py` & `docs/FEATURES.md`) | Group | Phase 3 Spec Concept Summary | Status |
|---|---|---|---|---|
| `L1` | `b2_bm25f_score` | `lexical` | Spec listed BM25 body score | Different order/formula |
| `L2` | `b2_bm25f_norm` | `lexical` | BM25F multi-field score (matches concept, normalised) | Minor diff |
| `L3` | `b1_bm25_score` | `lexical` | Spec listed BM25 identifier | Different formula |
| `L4` | `b0_exact_score` | `lexical` | Spec listed BM25 docstring | Different concept |
| `L5` | `dense_cosine` | `lexical` | Spec listed BM25 file path (`C3` here) | Moved/different |
| `L6` | `query_token_coverage` | `lexical` | Spec listed query term coverage (`L6`/`L7` both lexical) | Aligned (`O16`) |
| `L7` | `query_term_coverage` | `lexical` | Spec listed exact identifier match (`L8` here) | Different slot |
| `L8` | `query_id_exact_overlap` | `lexical` | Spec listed normalized overlap | Aligned |
| `C1..C4` | Single-field BM25 (`identifier`, `docstring`, `filepath`, `body`) | `code_field` | Spec listed metadata (`kind`, `param_count`, `docstring_len`, `cyclomatic`) — note `cyclomatic` moved to `G13` | Structural deviation |
| `C5..C7` | Term coverages (`id`, `path`, `doc`) | `code_field` | Spec listed nesting depth, return count, is_async | Different metrics |
| `C8..C12` | `has_docstring`, `is_public_visibility`, `is_test_func`, `func_loc_code`, `exact_name_or_qname_hit` | `code_field` | Matches mostly (`loc_code`, `is_test`, `visibility`), omits explicit `param_count` | Partial match |
| `G1..G14` | `graph_in_degree_calls`, `graph_out_degree_calls`, `graph_in_degree_total`, `graph_out_degree_total`, `graph_global_pagerank`, `graph_b4_ppr_score`, `graph_seed_min_hops`, `graph_nbr_mean_bm25f`, `graph_nbr_max_bm25f`, `graph_in_calls_from_top20`, `graph_out_calls_to_top20`, `graph_has_inherits_or_implements`, `func_cyclomatic_complexity`, `graph_unresolved_or_dyn_out` | `typed_graph` | Spec listed 2-hop distance/density, imports degree, tests degree separately; note **`G13` (`func_cyclomatic_complexity`) is placed in `typed_graph` rather than `code_field`**, meaning `B6` omits `cyclomatic` while `B7` includes it! | **Scientific note logged to `OWNER_DECISIONS.md`** |
| `R1..R7` | `repo_file_func_count`, `repo_file_b2_mean`, `repo_file_b2_max`, `repo_class_b2_max`, `repo_file_is_test_ratio`, `repo_file_import_degree`, `repo_b2_rank_recip` | `repo_context` | Differs from spec prompt (`same-file best seed`, `repo_bm25f_percentile`, etc.); note `R6` (`repo_file_import_degree`) uses cross-file connectivity | Functional context features |

> [!WARNING]
> **`G13` (`func_cyclomatic_complexity`) in `typed_graph` (`x_G`) vs `code_field` (`x_C`):** Because `G13` is a non-graph AST metric placed in group `G`, `B7` (`L+C+R+G`) has cyclomatic complexity while `B6` (`L+C+R`) does not. Per frozen schema rules, the auditor did **not** alter `schema.py` — logged in `OWNER_DECISIONS.md` for explicit owner decision before human labeling / `--stage final`.

### B. Empty Question YAML Stubs (`P3-11`)
- All 30 `bench/questions/<repo>.yaml` files hold `questions: []` (with schema example comments at the top), rather than pre-populated 5-slot category templates per repo. Zero AI-generated questions exist (`non_empty_count = 0`).

### C. Resolver Fixture Edge Counts Below 25 Target (`P2-05`)
- `python` (38 semantic / 25 calls), `javascript` (35/28), `typescript` (27/22), and `java` (27/21) exceed `25` semantic assertions, whereas `go` (`23` sem / `16` calls), `c` (`20` sem / `16` calls), and `cpp` (`24` sem / `16` calls) fall slightly below `25` (`tests/integration/test_resolver_goldens.py` asserts `>= 20`).

### D. Pre-Existing Stale Text (`P4-01`) & Missing Indexed DBs (`bench/dbs/`)
- `docs/ANALYSIS_PLAN.md` line 91 lists `TEST` repos as `(axios, cobra, fmt, javapoet, ky, libuv, rich, typer)` despite referencing `(O2-AMENDMENT)` — `bench/splits.json` swaps `fmt` -> `spdlog`.
- `bench/dbs/` currently contains populated DBs for the `22` `TRAINVAL` repos only (7 `TEST` repos absent; `spdlog` has a 0-snapshot 176 KB placeholder file), avoiding `TEST` exposure prior to `--stage final`.

### E. Tokenizer Edge Cases (`P3-02`)
- `_WORD_CHUNK_RE = re.compile(r"[A-Za-z0-9_]+")` handles ASCII identifiers and camel/snake splitting cleanly, strips non-ASCII characters (e.g. `café_handler` -> `caf`, `handler`), drops non-ASCII words (`αβγ_calc` -> `calc`), and drops English/language keywords like `"case"` in `kebab-case-id` (`['kebab', 'id']`). Fixed via `tokenizer_hash = afd405e8c9a4`.

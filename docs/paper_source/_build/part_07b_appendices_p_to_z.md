# 8. Technical Appendices: Product Layer, Indices, References, and Registers (Appendices P–Y)

---

## Appendix P: Complete Deterministic Review-Rule Catalogue (`69` Rules)

Generated deterministically from `src/repolens/learn/rules/` via `calc_product_inventory.py` (`total = 69`, categories = `10`, status = `draft-needs-review`). Note disclosed bug `Item 12` (`DEP-002` dictionary key mismatch against `architecture.py` emits `0` runtime findings).

**TABLE 55 (Appendix P).** Complete Review Rule Catalogue (`69` Rules Ordered by Rule ID, `product_inventory.json`).

| Rule ID | Title | Category | Severity | Confidence | Detector Kind | Languages | Source File | Status |
|---|---|---|---|---|---|---|---|---|
| `C-001` | Unsafe bounded-less C string function (`strcpy`/`gets`/`sprintf`) | `language_specific` | `critical` | `high` | `line_regex` | `c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `C-002` | Raw `malloc`/`calloc` without immediate NULL check | `language_specific` | `minor` | `low` | `line_regex` | `c` | `maintainability_lang.yaml` | `draft-needs-review` |
| `CPP-001` | Raw owning `new` / `delete` in C++ | `language_specific` | `info` | `medium` | `line_regex` | `cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `DEP-001` | Circular import cycle (SCC) | `dependency` | `major` | `high` | `import_cycles` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-002` | Upward layer dependency | `dependency` | `minor` | `medium` | `upward_layer_dep` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-003` | Central hub function with no static tests | `dependency` | `major` | `medium` | `untested_hub` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-004` | High fan-in function without documentation | `dependency` | `info` | `high` | `undocumented_hub` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-005` | Unused import candidate | `dependency` | `info` | `medium` | `unused_import` | `python, javascript, typescript, java, go` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-006` | Dead-code candidate (no resolved callers found) | `dependency` | `info` | `low` | `dead_candidates` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DEP-007` | Unreachable statement after return/raise/throw | `dependency` | `minor` | `medium` | `unreachable_after_return` | `python, javascript, typescript, java, go, c, cpp` | `dependency_errors.yaml` | `draft-needs-review` |
| `DUP-001` | Near-duplicate function bodies | `duplication` | `minor` | `medium` | `duplicate_functions` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `DUP-002` | Copy-pasted line block within file | `duplication` | `info` | `medium` | `duplicate_blocks` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `ERR-001` | Bare except / catch-all clause | `error_handling` | `major` | `high` | `line_regex` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-002` | Swallowed exception (empty or pass-only handler) | `error_handling` | `major` | `medium` | `empty_catch_except` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-003` | Generic Exception raised directly | `error_handling` | `info` | `high` | `line_regex` | `python, javascript, typescript, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-004` | Resource opened without context manager / try-with-resources | `error_handling` | `minor` | `medium` | `resource_without_cleanup` | `python, java` | `dependency_errors.yaml` | `draft-needs-review` |
| `ERR-005` | Unused function parameter | `dependency` | `info` | `medium` | `unused_param` | `python, javascript, typescript, java, go` | `dependency_errors.yaml` | `draft-needs-review` |
| `GO-001` | Explicitly ignored Go error (`_ = ...`) | `language_specific` | `minor` | `medium` | `line_regex` | `go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `GO-002` | `defer` inside loop in Go | `language_specific` | `major` | `medium` | `call_in_loop` | `go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-001` | Legacy `var` declaration in JavaScript/TypeScript | `language_specific` | `info` | `high` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-002` | Loose equality (`==` / `!=`) in JS/TS | `language_specific` | `minor` | `high` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-003` | Deep callback nesting (callback hell) | `language_specific` | `minor` | `medium` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JS-004` | Unhandled Promise `.then(...)` without `.catch` | `language_specific` | `minor` | `low` | `line_regex` | `javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JV-001` | Java string comparison with `==` | `language_specific` | `major` | `medium` | `line_regex` | `java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `JV-002` | Java public mutable field | `language_specific` | `minor` | `high` | `line_regex` | `java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-001` | Missing docstring on public function | `maintainability` | `info` | `high` | `missing_public_docstring` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-002` | Mutable default argument in Python | `language_specific` | `major` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-003` | Equality comparison with None (`== None` / `!= None`) | `language_specific` | `info` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-004` | TODO / FIXME comment left in code | `maintainability` | `info` | `high` | `line_regex` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-005` | Print / console debugging left in non-CLI code | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-006` | Wildcard import (`import *`) | `maintainability` | `minor` | `high` | `line_regex` | `python, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-007` | Very long source line (> 120 chars) | `maintainability` | `info` | `high` | `long_line` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-008` | Global statement mutation | `maintainability` | `minor` | `high` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-009` | Boolean flag parameter | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-010` | Deeply chained method calls (>= 4 calls) | `maintainability` | `info` | `medium` | `line_regex` | `python, javascript, typescript, java` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-011` | Mixed snake_case and camelCase in same file | `maintainability` | `info` | `low` | `mixed_naming_in_file` | `python, javascript, typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-012` | Shadowed Python builtin name | `language_specific` | `minor` | `medium` | `line_regex` | `python` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-013` | Commented-out code block | `maintainability` | `info` | `low` | `commented_out_code` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `MNT-014` | Repeated magic number literal | `maintainability` | `info` | `low` | `repeated_magic_number` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |
| `REL-001` | Database or network call inside loop (N+1 candidate) | `reliability` | `major` | `medium` | `call_in_loop` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-002` | Blocking I/O inside async function | `reliability` | `major` | `medium` | `blocking_in_async` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-003` | Missing timeout on HTTP client call | `reliability` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-004` | Regex compiled repeatedly inside loop | `performance` | `info` | `medium` | `call_in_loop` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-005` | In-process mutable dict/map cache or session store | `reliability` | `minor` | `low` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-006` | Missing pagination on collection query | `performance` | `minor` | `low` | `line_regex` | `python, javascript, typescript, java` | `security_reliability.yaml` | `draft-needs-review` |
| `REL-007` | Route handler uses request input without obvious validation helper | `security` | `info` | `low` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-001` | Hard-coded secret or credential indicator | `security` | `critical` | `medium` | `hardcoded_secret` | `python, javascript, typescript, java, go, c, cpp` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-002` | SQL built via string formatting or concatenation | `security` | `critical` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-003` | Dynamic code execution or unsafe deserialization | `security` | `critical` | `high` | `line_regex` | `python, javascript, typescript, java` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-004` | Subprocess invocation with shell=True or os.system | `security` | `major` | `high` | `line_regex` | `python, javascript, typescript, c, cpp` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-005` | Disabled TLS certificate verification | `security` | `critical` | `high` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-006` | Weak hash algorithm (MD5/SHA1) near auth/password | `security` | `major` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-007` | Debug mode enabled in server runner | `security` | `major` | `high` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-008` | Wildcard CORS origin (`*`) | `security` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-009` | Insecure non-cryptographic randomness for tokens | `security` | `minor` | `medium` | `line_regex` | `python, javascript, typescript, java, go` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-010` | Open redirect pattern | `security` | `minor` | `low` | `line_regex` | `python, javascript, typescript` | `security_reliability.yaml` | `draft-needs-review` |
| `SEC-011` | Path join with request input near file access | `security` | `major` | `low` | `line_regex` | `python, javascript, typescript, go` | `security_reliability.yaml` | `draft-needs-review` |
| `STR-001` | Long function body | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-002` | High cyclomatic complexity | `structure` | `major` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-003` | Deeply nested control flow | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-004` | Long parameter list | `structure` | `minor` | `high` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-005` | Large class / God class | `structure` | `major` | `medium` | `class_methods_gt` | `python, javascript, typescript, java, go, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-006` | God file (excessive code LOC) | `structure` | `minor` | `high` | `file_loc_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-007` | Too many return statements | `structure` | `info` | `medium` | `metric_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `STR-008` | Long if/elif chain | `structure` | `minor` | `medium` | `elif_chain_gt` | `python, javascript, typescript, java, go, c, cpp` | `structure_duplication.yaml` | `draft-needs-review` |
| `TS-001` | Explicit `any` type annotation overuse | `language_specific` | `info` | `high` | `line_regex` | `typescript` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-001` | Test function with no assertion | `testing` | `minor` | `medium` | `test_no_assertions` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-002` | Sleep inside test function | `testing` | `info` | `high` | `line_regex` | `python, javascript, typescript, java, go` | `maintainability_lang.yaml` | `draft-needs-review` |
| `TST-003` | Production module has no static test links | `testing` | `info` | `medium` | `module_missing_tests` | `python, javascript, typescript, java, go, c, cpp` | `maintainability_lang.yaml` | `draft-needs-review` |

---

## Appendix Q: Complete Quiz Generator Catalogue (`12` Generators)

Verified directly against `GENERATORS` in `src/repolens/learn/quiz/engine.py:16-390` (`seed = 42`, `verify_quiz_generators` structural checks pass on fixture graphs; status `IMPLEMENTED+SYNTHETIC-ONLY` for structural checks, `IMPLEMENTED+NOT-USER-EVALUATED` for learning outcomes).

**TABLE 56 (Appendix Q).** All `12` Deterministic Predict-Then-Reveal Quiz Generators (`quiz/engine.py`).

| # | Generator ID (`GENERATORS`) | Required Graph/AST Premise | Gold Answer Derivation | Ambiguity-Skip Guard | Options Cap & Status Note |
|---|---|---|---|---|---|
| 1 | `predict_callee` | Clean-parsed source/target file + `CALLS` edge with `EdgeStatus.RESOLVED`, `src != dst`. | Target `dst.qualified_name` at call-site line. | Skips `ambiguous`, `unresolved`, `dynamic`, self-recursive edges, partial files, or `<1` distinct distractor. | Up to `4` distinct (`cap 6` per run); `RESOLVED`-only. |
| 2 | `predict_caller` | Clean-parsed `CALLS` edge with `EdgeStatus.RESOLVED`, `src != dst`. | Calling function `src.qualified_name`. | Skips non-`RESOLVED` edges, partial files, or empty distractor pool. | Up to `4` distinct (`cap 6` per run); `RESOLVED`-only. |
| 3 | `predict_return_behavior` | Clean-parsed function with `function_metrics.return_count`. | 3-way bucket: `0 (void)`, `1 return point`, or `2+ return points`. | Skips if metrics missing or distractor set collapses. | Fixed `3` options (`cap 4` per run); `EXTRACTED_FACT`. |
| 4 | `predict_file_layer` | File assigned a non-`unknown` layer by `infer_layers(graph)`. | Inferred layer string for subject file. | Skips `layer == 'unknown'` or zero distinct distractors. | Up to `4`; **`Item 15` bug:** pool uses `presentation`/`infrastructure` instead of `presentation_api`/`infrastructure_config`. |
| 5 | `predict_file_role` | `classify_file_roles(graph, f)` top role != `'role unclear from structure'`. | Primary classified file role string. | Skips unclear roles or missing distractors. | Up to `4`; **`Item 15` bug:** pool uses spaced labels (`'entry point'`) vs. underscore enums (`'entry_point'`). |
| 6 | `predict_side_effect` | Function body readable on disk; `detect_side_effects(lang, lines)`. | Top matched side-effect category or `'no detected side effects'`. | Skips missing files or empty distractor pool. | Up to `4` (`cap 4` items); `STATIC_INFERENCE`. |
| 7 | `predict_import_target` | `IMPORTS` edge with `EdgeStatus.RESOLVED` across distinct files. | Target `dst_file.repo_rel_path`. | Skips non-`RESOLVED`, intra-file, or unresolved external imports. | Up to `4` (`cap 4` items); `RESOLVED`-only. |
| 8 | `predict_test_link` | Static `TESTS` edge linking resolved `src` test fn to `dst` SUT fn. | Covering test function `src.qualified_name`. | Skips SUTs lacking `TESTS` edges or `<1` distinct distractor. | Up to `4` (`cap 4` items); heuristic/resolved `TESTS`. |
| 9 | `predict_complexity_hotspot` | >= 2 clean functions with metrics and strict single maximum `cyclomatic`. | Top-ranked `fn.qualified_name` strictly above runner-up (`cc < top_cc`). | Skips if all functions tie on max CCN (`others == []`). | Up to `4` (`cap 1` item); `EXTRACTED_FACT`. |
| 10 | `predict_inheritance` | `INHERITS` or `IMPLEMENTS` edge with `EdgeStatus.RESOLVED`. | Base class / interface `dst.qualified_name`. | Skips unresolved/external bases or zero sibling classes. | Up to `4` (`cap 3` items); `RESOLVED`-only. |
| 11 | `predict_entry_point` | Clean function matching `main/__main__/app/cli/run/serve` with `>=2` repo functions. | Matched entry-point `qualified_name`. | Skips when zero entry names or `<2` functions exist. | Up to `4` (`cap 1` item); name heuristic. |
| 12 | `predict_tech_category` | Non-empty `detected_libraries` from `detect_technology_profile`. | Library architectural category (`web_framework`, `orm`, `database`, etc.). | Skips if no manifest library matched. | Up to `4` (`cap 3` items). |

---

## Appendix R: Question Router Intents & Example Query Catalogue (`8` Top-Level Intents)

Verified against `src/repolens/ask/rules.yaml` (`version = 1.0.0`, `router_rules_hash = aa1e332162c4dbc9`) and `src/repolens/ask/router.py` (`_looks_like_concept_target`, `D-6-06`).

**TABLE 57 (Appendix R).** Deterministic Question Router Intents, Sub-Intents, Priorities, and Example Queries.

| Priority | Intent ID | Sub-Intents | Pattern Count | Representative Matched Queries (`rules.yaml`) | Disambiguation / Concept Guard |
|---|---|---|---|---|---|
| `10` | `OVERVIEW` | — | `1` | `what does this project do?`, `project overview`, `entry points`, `how is this repo structured?` | Whole-repo summary; no symbol target required. |
| `20` | `HOTSPOTS` | `dead_candidates`, `untested`, `called`, `largest`, `complex` | `5` | `dead code candidates`, `untested functions`, `most called hubs`, `largest methods`, `most complex functions` | Dispatches across 5 fixed metric/degree sub-queries. |
| `30` | `TESTS` | — | `2` | `what tests cover verify_user?`, `is parse_manifest tested?`, `test coverage for login` | `_looks_like_concept_target` prevents matching multi-word prose phrases. |
| `40` | `IMPORTS` | `reverse`, `forward` | `4` | `who imports utils.py?` (`reverse`), `what does server.py import?` (`forward`) | Requires valid target module/file; prompts on multiple file matches. |
| `50` | `CALLERS` | — | `1` | `who calls verify_user?`, `where is parse_file called?`, `usages of IndexJobManager` | Rejects prose phrases without backticks/qualifiers (`D-6-06`); disambiguates ties. |
| `55` | `CALLEES` | — | `1` | `what does login call?`, `callees of main`, `dependencies of trace_flows` | Rejects un-grounded prose; expands resolved & possible call targets. |
| `60` | `EXPLAIN` | — | `1` | `explain verify_user`, `what does extract_zip_safely do?`, `describe analyze_findings` | Routes multi-word conceptual questions (`explain dependency injection`) to `CONCEPT`. |
| `70` | `DEFINE` | — | `2` | `where is GraphIR defined?`, `find parse_github_url`, `definition of build_function_lesson` | Lowest priority (`70`); falls back cleanly to `CONCEPT` / search on non-symbol prose. |

---

## Appendix S: Learning Content Inventory & `316` Draft-Status Census

Verified via `learn/content.py` (`get_content_stats`, `content_hash = 1eba6fe40bb741b2`, `ok = True`, `errors_count = 0`). Every one of the **`316`** curated content items carries status `"draft-needs-review"`: `70` concept notes + `160` interview questions + `69` Improve rules + `10` system-design prompts + `7` language line-explainer template banks (`444` AST node types total). Auxiliary curated packs (`auxiliary_counts`) include `53` package annotations, `93` naming verbs, `9` glossary terms, and `8` side-effect categories.

**TABLE 58 (Appendix S-1).** Summary Census of All `316` `draft-needs-review` Content Assets Across Subsystems.

| Subsystem / Bank | Item Count | Detailed Breakdown | `draft-needs-review` Count | Hash / Verification |
|---|---|---|---|---|
| **Concept Notes** (`concepts/`) | `70` | `19` multi-label tags (`algorithms`: 1, `api`: 5, `architecture`: 9, `auth`: 3, `concurrency`: 5, `database`: 10, `distributed`: 5, `networking`: 1, `observability`: 4, `oop`: 2, `operations`: 2, `performance`: 6, `reliability`: 2, `resilience`: 3, `security`: 11, `system-design`: 24, `testing`: 4, `web`: 5, `workflow`: 1) | `70` | Content schema valid (`0` errs) |
| **Interview Questions** (`interview/`) | `160` | `8` categories (`api_security`: 20, `architecture`: 20, `code_quality`: 20, `concurrency`: 20, `database`: 20, `javascript_ts`: 20, `python`: 20, `testing`: 20); difficulty (`easy`: 54, `hard`: 53, `medium`: 53) | `160` | Premise-checked across `8` predicates |
| **Improve Static Rules** (`rules/`) | `69` | `10` categories (see Appendix P for full 69-row table) | `69` | `DEP-002` mismatch noted (`Item 12`) |
| **System Design Prompts** (`design/`) | `10` | Classic prompts `DP-01..DP-10` with building-block requirements | `10` | Scale-it drills & block detector |
| **AST Line Templates** (`templates/`) | `7` files (`444` nodes) | Nodes per lang: `c`: 56, `cpp`: 80, `go`: 49, `java`: 57, `javascript`: 61, `python`: 64, `typescript`: 77 | `7` | `<5%` fallback on `7 dev` repos (`D-7-04`) |
| **Total Governed Content** | **`316`** | Sum across all five curated packs | **`316` (`100%`)** | `content_hash = 1eba6fe40bb741b2` |

**TABLE 59 (Appendix S-2).** Complete Enumeration of All `70` Concept Notes and `10` System Design Prompts (`draft-needs-review`).

| Kind & ID | Title | Tags / Required Building Blocks | Source File | Status |
|---|---|---|---|---|
| Concept `solid-principles` | SOLID Principles | `oop, architecture` | `01_solid-principles.md` | `draft-needs-review` |
| Concept `design-patterns` | Core Design Patterns | `oop, architecture` | `02_design-patterns.md` | `draft-needs-review` |
| Concept `dependency-injection` | Dependency Injection & Inversion of Control | `architecture, testing` | `03_dependency-injection.md` | `draft-needs-review` |
| Concept `separation-of-concerns` | Separation of Concerns & Layering | `architecture` | `04_separation-of-concerns.md` | `draft-needs-review` |
| Concept `layered-architecture` | Layered Architecture | `architecture` | `05_layered-architecture.md` | `draft-needs-review` |
| Concept `clean-architecture` | Hexagonal / Clean Architecture | `architecture` | `06_clean-architecture.md` | `draft-needs-review` |
| Concept `caching-basics` | Caching Strategies (Cache-Aside, Write-Through) | `performance, system-design` | `07_caching-basics.md` | `draft-needs-review` |
| Concept `cache-invalidation` | Cache Invalidation & Stampede Prevention | `performance, system-design` | `08_cache-invalidation.md` | `draft-needs-review` |
| Concept `redis-patterns` | In-Memory vs Distributed Caches | `system-design` | `09_redis-patterns.md` | `draft-needs-review` |
| Concept `ttl-jitter` | TTL Jitter & Thundering Herd | `system-design` | `10_ttl-jitter.md` | `draft-needs-review` |
| Concept `rate-limiting` | Rate Limiting (Token Bucket & Sliding Window) | `api, system-design` | `11_rate-limiting.md` | `draft-needs-review` |
| Concept `backpressure` | Backpressure & Load Shedding | `resilience, system-design` | `12_backpressure.md` | `draft-needs-review` |
| Concept `circuit-breaker` | Circuit Breakers & Fail-Fast | `resilience, system-design` | `13_circuit-breaker.md` | `draft-needs-review` |
| Concept `retries-backoff` | Retries, Exponential Backoff & Jitter | `resilience, system-design` | `14_retries-backoff.md` | `draft-needs-review` |
| Concept `idempotency` | Idempotency Keys & Safe Retries | `api, system-design` | `15_idempotency.md` | `draft-needs-review` |
| Concept `at-least-once` | Delivery Guarantees (At-Most vs At-Least vs Exactly-Once) | `distributed, system-design` | `16_at-least-once.md` | `draft-needs-review` |
| Concept `message-queues` | Message Queues & Async Workers | `system-design` | `17_message-queues.md` | `draft-needs-review` |
| Concept `dead-letter-queue` | Dead-Letter Queues & Poison Messages | `system-design` | `18_dead-letter-queue.md` | `draft-needs-review` |
| Concept `pagination` | Offset vs Cursor Pagination | `api, database` | `19_pagination.md` | `draft-needs-review` |
| Concept `database-indexing` | B-Tree Indexes & Query Plans | `database` | `20_database-indexing.md` | `draft-needs-review` |
| Concept `composite-indexes` | Composite Indexes & Leftmost Prefix Rule | `database` | `21_composite-indexes.md` | `draft-needs-review` |
| Concept `n-plus-one` | The N+1 Query Problem | `database, performance` | `22_n-plus-one.md` | `draft-needs-review` |
| Concept `connection-pooling` | Database Connection Pooling | `database, performance` | `23_connection-pooling.md` | `draft-needs-review` |
| Concept `transactions-acid` | ACID Transactions & Isolation Levels | `database` | `24_transactions-acid.md` | `draft-needs-review` |
| Concept `optimistic-locking` | Optimistic vs Pessimistic Concurrency Control | `database, concurrency` | `25_optimistic-locking.md` | `draft-needs-review` |
| Concept `distributed-locks` | Distributed Locks & Fencing Tokens | `distributed` | `26_distributed-locks.md` | `draft-needs-review` |
| Concept `cap-theorem` | CAP Theorem & Consistency Trade-offs | `distributed, system-design` | `27_cap-theorem.md` | `draft-needs-review` |
| Concept `eventual-consistency` | Eventual Consistency & Read-Your-Writes | `distributed, system-design` | `28_eventual-consistency.md` | `draft-needs-review` |
| Concept `read-replicas` | Read Replicas & Replication Lag | `database, system-design` | `29_read-replicas.md` | `draft-needs-review` |
| Concept `sharding` | Horizontal Sharding & Partition Keys | `database, system-design` | `30_sharding.md` | `draft-needs-review` |
| Concept `consistent-hashing` | Consistent Hashing & Virtual Nodes | `distributed, system-design` | `31_consistent-hashing.md` | `draft-needs-review` |
| Concept `load-balancing` | L4 vs L7 Load Balancing & Health Checks | `networking, system-design` | `32_load-balancing.md` | `draft-needs-review` |
| Concept `graceful-shutdown` | Graceful Shutdown & Connection Draining | `operations, system-design` | `33_graceful-shutdown.md` | `draft-needs-review` |
| Concept `health-checks` | Liveness vs Readiness Probes | `operations` | `34_health-checks.md` | `draft-needs-review` |
| Concept `structured-logging` | Structured Logging & Correlation IDs | `observability` | `35_structured-logging.md` | `draft-needs-review` |
| Concept `metrics-vs-traces` | Metrics, Logs & Distributed Tracing | `observability` | `36_metrics-vs-traces.md` | `draft-needs-review` |
| Concept `slo-sli` | SLIs, SLOs & Error Budgets | `observability, system-design` | `37_slo-sli.md` | `draft-needs-review` |
| Concept `jwt-vs-sessions` | Stateless JWTs vs Stateful Sessions | `security, auth` | `38_jwt-vs-sessions.md` | `draft-needs-review` |
| Concept `oauth2-oidc` | OAuth 2.0 & OpenID Connect Flows | `security, auth` | `39_oauth2-oidc.md` | `draft-needs-review` |
| Concept `password-hashing` | Password Hashing (Argon2 / bcrypt / Salt) | `security` | `40_password-hashing.md` | `draft-needs-review` |
| Concept `rbac-abac` | RBAC vs ABAC Authorization | `security` | `41_rbac-abac.md` | `draft-needs-review` |
| Concept `secrets-management` | Secrets Management & Rotation | `security` | `42_secrets-management.md` | `draft-needs-review` |
| Concept `input-validation` | Input Validation & Injection Prevention | `security` | `43_input-validation.md` | `draft-needs-review` |
| Concept `xss-csrf` | XSS & CSRF Defenses (CSP, SameSite, Tokens) | `security, web` | `44_xss-csrf.md` | `draft-needs-review` |
| Concept `cors-origin` | Same-Origin Policy & CORS | `security, web` | `45_cors-origin.md` | `draft-needs-review` |
| Concept `async-event-loop` | Async Event Loops vs Thread Pools | `concurrency` | `46_async-event-loop.md` | `draft-needs-review` |
| Concept `blocking-in-async` | Why Blocking I/O Stalls an Event Loop | `concurrency, performance` | `47_blocking-in-async.md` | `draft-needs-review` |
| Concept `concurrency-races` | Race Conditions, Mutexes & Deadlocks | `concurrency` | `48_concurrency-races.md` | `draft-needs-review` |
| Concept `testing-pyramid` | Testing Pyramid (Unit, Integration, E2E) | `testing` | `49_testing-pyramid.md` | `draft-needs-review` |
| Concept `mocking-boundaries` | Test Doubles, Fakes & Mocking at Boundaries | `testing` | `50_mocking-boundaries.md` | `draft-needs-review` |
| Concept `error-handling` | Explicit Error Handling & Error Boundaries | `reliability` | `51_error-handling.md` | `draft-needs-review` |
| Concept `api-versioning` | API Versioning & Backward Compatibility | `api` | `52_api-versioning.md` | `draft-needs-review` |
| Concept `cdns-edge` | CDNs, Edge Caching & Cache Headers | `web, system-design` | `53_cdns-edge.md` | `draft-needs-review` |
| Concept `websockets-sse` | Polling vs SSE vs WebSockets | `web, system-design` | `54_websockets-sse.md` | `draft-needs-review` |
| Concept `unit-testing` | Unit Testing & Isolation | `testing` | `55_unit-testing.md` | `draft-needs-review` |
| Concept `cqrs` | CQRS (Command Query Responsibility Segregation) | `architecture` | `56_cqrs.md` | `draft-needs-review` |
| Concept `owasp-security` | OWASP Top 10 & Secure Coding | `security` | `57_owasp-security.md` | `draft-needs-review` |
| Concept `error-handling-retries` | Error Handling & Retry Policies | `reliability` | `58_error-handling-retries.md` | `draft-needs-review` |
| Concept `monolith-vs-microservices` | Modular Monolith vs Microservices | `architecture` | `59_monolith-vs-microservices.md` | `draft-needs-review` |
| Concept `git-workflows` | Git Hygiene & Clean Commits | `workflow` | `60_git-workflows.md` | `draft-needs-review` |
| Concept `observability` | Observability (Logs, Metrics, Traces) | `observability` | `61_observability.md` | `draft-needs-review` |
| Concept `http-rest` | HTTP Semantics & RESTful API Design | `api, web` | `62_http-rest.md` | `draft-needs-review` |
| Concept `concurrency-async` | Concurrency & Asynchronous Execution | `concurrency` | `63_concurrency-async.md` | `draft-needs-review` |
| Concept `stateless-services` | Stateless Services & Horizontal Scaling | `architecture, system-design` | `64_stateless-services.md` | `draft-needs-review` |
| Concept `sql-basics` | SQL Joins, Indexes & Query Safety | `database` | `65_sql-basics.md` | `draft-needs-review` |
| Concept `caching` | Caching Patterns & Eviction | `performance` | `66_caching.md` | `draft-needs-review` |
| Concept `big-o-data-structures` | Time/Space Complexity & Data Structures | `algorithms` | `67_big-o-data-structures.md` | `draft-needs-review` |
| Concept `horizontal-scaling` | Horizontal vs Vertical Scaling | `system-design` | `68_horizontal-scaling.md` | `draft-needs-review` |
| Concept `config-secrets` | 12-Factor Config & Secret Hygiene | `security` | `69_config-secrets.md` | `draft-needs-review` |
| Concept `auth-vs-authz` | Authentication vs Authorization | `security, auth` | `70_auth-vs-authz.md` | `draft-needs-review` |
| Design `DP-01` | URL Shortener (bit.ly) | `persistence, caching, rate_limiting` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-02` | Rate Limiter Middleware | `rate_limiting, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-03` | Notification / Webhook Dispatcher | `queues, retries, observability` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-04` | Authentication & Session Service | `auth, persistence, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-05` | Paginated Feed / Search API | `pagination, persistence, caching` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-06` | Background Job Worker Pool | `queues, concurrency, retries` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-07` | File Upload & Processing Pipeline | `queues, persistence, auth` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-08` | Metrics & Audit Log Collector | `observability, queues, persistence` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-09` | Multi-Tenant SaaS API | `auth, persistence, rate_limiting` | `design/prompts.yaml` | `draft-needs-review` |
| Design `DP-10` | Real-Time Collaborative Workspace | `concurrency, caching, persistence` | `design/prompts.yaml` | `draft-needs-review` |

---

## Appendix T: Complete Local Web UI & Learning API Endpoint Registry (`93` Endpoints)

Enumerated verbatim from `create_ui_app()` (`src/repolens/ui/server.py`, `total = 93` HTTP endpoints, covering versioned `/api/v1/*` and backwards-compatible `/api/*` aliases behind `_SecurityASGIMiddleware`).

**TABLE 60 (Appendix T).** Complete HTTP Endpoint Registry (`93` Routes Ordered Alphabetically by Path and Method).

| # | Method | Route Path | Functional Subsystem |
|---|---|---|---|
| 1 | `GET` | `/` | UI Core & Health |
| 2 | `GET` | `/api/bundle` | Workspace API |
| 3 | `GET` | `/api/card` | Workspace API |
| 4 | `GET` | `/api/health` | UI Core & Health |
| 5 | `GET` | `/api/neighbourhood` | Workspace API |
| 6 | `GET` | `/api/search` | Graph, Source & Docs Studio |
| 7 | `GET` | `/api/source` | Graph, Source & Docs Studio |
| 8 | `GET` | `/api/stats` | Workspace API |
| 9 | `GET` | `/api/tree` | Workspace API |
| 10 | `POST` | `/api/v1/ask` | Question Router & Models |
| 11 | `GET` | `/api/v1/health` | UI Core & Health |
| 12 | `POST` | `/api/v1/history/toggle` | Workspace API |
| 13 | `GET` | `/api/v1/intake/config` | Intake & Indexing Jobs |
| 14 | `POST` | `/api/v1/intake/github/import` | Intake & Indexing Jobs |
| 15 | `POST` | `/api/v1/intake/github/inspect` | Intake & Indexing Jobs |
| 16 | `GET` | `/api/v1/intake/github/repos` | Intake & Indexing Jobs |
| 17 | `POST` | `/api/v1/intake/github/signout` | Intake & Indexing Jobs |
| 18 | `GET` | `/api/v1/intake/github/status` | Intake & Indexing Jobs |
| 19 | `DELETE` | `/api/v1/intake/github/token` | Intake & Indexing Jobs |
| 20 | `POST` | `/api/v1/intake/github/token` | Intake & Indexing Jobs |
| 21 | `POST` | `/api/v1/intake/github/tree` | Intake & Indexing Jobs |
| 22 | `POST` | `/api/v1/intake/local/open` | Intake & Indexing Jobs |
| 23 | `POST` | `/api/v1/intake/local/pick` | Intake & Indexing Jobs |
| 24 | `POST` | `/api/v1/intake/local/scan` | Intake & Indexing Jobs |
| 25 | `POST` | `/api/v1/intake/upload/batch` | Intake & Indexing Jobs |
| 26 | `POST` | `/api/v1/intake/upload/begin` | Intake & Indexing Jobs |
| 27 | `POST` | `/api/v1/intake/upload/cancel` | Intake & Indexing Jobs |
| 28 | `POST` | `/api/v1/intake/upload/finish` | Intake & Indexing Jobs |
| 29 | `POST` | `/api/v1/intake/upload/zip` | Intake & Indexing Jobs |
| 30 | `GET` | `/api/v1/jobs/{job_id}` | Intake & Indexing Jobs |
| 31 | `POST` | `/api/v1/jobs/{job_id}/cancel` | Intake & Indexing Jobs |
| 32 | `POST` | `/api/v1/models/config` | Question Router & Models |
| 33 | `POST` | `/api/v1/models/probe` | Question Router & Models |
| 34 | `GET` | `/api/v1/models/status` | Question Router & Models |
| 35 | `POST` | `/api/v1/models/test` | Question Router & Models |
| 36 | `GET` | `/api/v1/projects` | Project Workspace Store |
| 37 | `POST` | `/api/v1/projects/clear` | Project Workspace Store |
| 38 | `POST` | `/api/v1/projects/demo` | Project Workspace Store |
| 39 | `DELETE` | `/api/v1/projects/{project_id}` | Project Workspace Store |
| 40 | `PATCH` | `/api/v1/projects/{project_id}` | Project Workspace Store |
| 41 | `POST` | `/api/v1/projects/{project_id}/ask` | Question Router & Models |
| 42 | `POST` | `/api/v1/projects/{project_id}/ask/synthesize` | Question Router & Models |
| 43 | `GET` | `/api/v1/projects/{project_id}/bundle` | Project Workspace Store |
| 44 | `GET` | `/api/v1/projects/{project_id}/card` | Project Workspace Store |
| 45 | `GET` | `/api/v1/projects/{project_id}/chats` | Project Workspace Store |
| 46 | `POST` | `/api/v1/projects/{project_id}/chats` | Project Workspace Store |
| 47 | `DELETE` | `/api/v1/projects/{project_id}/chats/{chat_id}` | Project Workspace Store |
| 48 | `GET` | `/api/v1/projects/{project_id}/chats/{chat_id}` | Project Workspace Store |
| 49 | `GET` | `/api/v1/projects/{project_id}/diff` | Project Workspace Store |
| 50 | `POST` | `/api/v1/projects/{project_id}/docs/generate` | Graph, Source & Docs Studio |
| 51 | `GET` | `/api/v1/projects/{project_id}/examples` | Project Workspace Store |
| 52 | `GET` | `/api/v1/projects/{project_id}/history` | Project Workspace Store |
| 53 | `POST` | `/api/v1/projects/{project_id}/history/toggle` | Project Workspace Store |
| 54 | `GET` | `/api/v1/projects/{project_id}/impact` | Project Workspace Store |
| 55 | `GET` | `/api/v1/projects/{project_id}/learn/architecture` | Learning & Comprehension Lessons |
| 56 | `GET` | `/api/v1/projects/{project_id}/learn/artifacts` | Learning & Comprehension Lessons |
| 57 | `GET` | `/api/v1/projects/{project_id}/learn/class` | Learning & Comprehension Lessons |
| 58 | `GET` | `/api/v1/projects/{project_id}/learn/design` | Interview & System Design Prep |
| 59 | `GET` | `/api/v1/projects/{project_id}/learn/diagram` | Learning & Comprehension Lessons |
| 60 | `POST` | `/api/v1/projects/{project_id}/learn/explain-back` | Learning & Comprehension Lessons |
| 61 | `GET` | `/api/v1/projects/{project_id}/learn/file` | Learning & Comprehension Lessons |
| 62 | `GET` | `/api/v1/projects/{project_id}/learn/findings` | Learning & Comprehension Lessons |
| 63 | `POST` | `/api/v1/projects/{project_id}/learn/findings/{fingerprint}/status` | Learning & Comprehension Lessons |
| 64 | `GET` | `/api/v1/projects/{project_id}/learn/function` | Learning & Comprehension Lessons |
| 65 | `GET` | `/api/v1/projects/{project_id}/learn/glossary` | Learning & Comprehension Lessons |
| 66 | `GET` | `/api/v1/projects/{project_id}/learn/interview` | Interview & System Design Prep |
| 67 | `GET` | `/api/v1/projects/{project_id}/learn/lines` | Learning & Comprehension Lessons |
| 68 | `GET` | `/api/v1/projects/{project_id}/learn/module` | Learning & Comprehension Lessons |
| 69 | `GET` | `/api/v1/projects/{project_id}/learn/overview` | Graph, Source & Docs Studio |
| 70 | `GET` | `/api/v1/projects/{project_id}/learn/progress/export` | Learning & Comprehension Lessons |
| 71 | `POST` | `/api/v1/projects/{project_id}/learn/progress/import` | Learning & Comprehension Lessons |
| 72 | `POST` | `/api/v1/projects/{project_id}/learn/progress/reset` | Learning & Comprehension Lessons |
| 73 | `GET` | `/api/v1/projects/{project_id}/learn/quiz` | Adaptive Practice & Leitner |
| 74 | `POST` | `/api/v1/projects/{project_id}/learn/quiz/answer` | Adaptive Practice & Leitner |
| 75 | `GET` | `/api/v1/projects/{project_id}/neighbourhood` | Project Workspace Store |
| 76 | `POST` | `/api/v1/projects/{project_id}/open` | Project Workspace Store |
| 77 | `POST` | `/api/v1/projects/{project_id}/reindex` | Project Workspace Store |
| 78 | `POST` | `/api/v1/projects/{project_id}/retrieval/evaluate` | Project Workspace Store |
| 79 | `GET` | `/api/v1/projects/{project_id}/search` | Graph, Source & Docs Studio |
| 80 | `POST` | `/api/v1/projects/{project_id}/search/hybrid` | Graph, Source & Docs Studio |
| 81 | `GET` | `/api/v1/projects/{project_id}/source` | Graph, Source & Docs Studio |
| 82 | `GET` | `/api/v1/projects/{project_id}/staleness` | Project Workspace Store |
| 83 | `GET` | `/api/v1/projects/{project_id}/stats` | Project Workspace Store |
| 84 | `GET` | `/api/v1/projects/{project_id}/tree` | Project Workspace Store |
| 85 | `POST` | `/api/v1/projects/{project_id}/wiki` | Graph, Source & Docs Studio |
| 86 | `GET` | `/api/v1/projects/{project_id}/wiki/download` | Graph, Source & Docs Studio |
| 87 | `GET` | `/api/v1/projects/{project_id}/wiki/page` | Graph, Source & Docs Studio |
| 88 | `GET` | `/api/v1/projects/{project_id}/wiki/tree` | Graph, Source & Docs Studio |
| 89 | `GET` | `/app` | Workspace API |
| 90 | `GET` | `/docs` | Graph, Source & Docs Studio |
| 91 | `GET` | `/github` | Workspace API |
| 92 | `GET` | `/static/{asset:path}` | UI Core & Health |
| 93 | `GET` | `/studio` | Workspace API |

---

## Appendix U: Master Figure and Table Inventory (`Fig. 1`–`Fig. 15`, `F-B1`–`F-B7`, `TABLE 1`–`TABLE 67`)

**TABLE 61 (Appendix U-1).** Complete Figure Inventory with File Paths, Axes/Units, and Status.

| Figure ID | File Path & Format | Visual Summary, Axes & Units | Status |
|---|---|---|---|
| Fig. 1 | `docs/paper_source/calc/out/figures/F_C1_capability_heatmap.png` (`.pdf`) | 16x9 matrix heatmap: 16 tools (sorted by CCI) x 9 dimensions D1-D9; discrete scores `{0.0, 0.5, 1.0}` matching Table 26. | DERIVED / GENERATED |
| Fig. 2 | `docs/paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png` (`.pdf`) | Grouped bar chart of definition Jaccard `J^(3)` (`[0,1]`) vs. RepoLens across 7 languages & 42 repos with 95% cluster CIs (Table 28). | DERIVED / GENERATED |
| Fig. 3 | `docs/paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png` | `EXPLORATORY/POST-HOC` heatmap: per-language mean Jaccard `J^(3)` (`[0,1]`) on `16 dev` repos vs. `tree_sitter_tags`, `ctags`, `ripgrep`. | EXPLORATORY / GENERATED |
| Fig. 4 | `docs/paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png` (`.pdf`) | `EXPLORATORY/POST-HOC` Bland–Altman bias `delta_bar` (CCN units) & 95% LoA across `dev` repos (`lizard` +0.016, Java +0.564, `radon` -1.221, Table 33). | EXPLORATORY / GENERATED |
| Fig. 5 | `docs/paper_source/calc/out/figures/F_C4_speed_ratio_forest.png` (`.pdf`) | Log-scale forest plot: matched-pair wall-time ratios `RL_Full / Baseline` (`[0.05, 100]`, parity line at `1.0x`) + 95% bootstrap CIs (Table 36). | DERIVED / GENERATED |
| Fig. 6 | `docs/paper_source/calc/out/figures/F_C3_scaling_exponents.png` (`.pdf`) | Two-panel OLS log-log plot: `log10(t_ms)` vs. `log10(LOC_code)` across 42 repos & scaling slopes `b in [0.342, 1.150]` + 95% CIs (Table 37). | DERIVED / GENERATED |
| Fig. 7 | `docs/paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png` | `EXPLORATORY/POST-HOC` stage-share plot (`%` cold runtime across 6 stages: `ingest` 43.0%, `store_write` 19.9%, `resolve` 18.3%, `16 dev` repos). | EXPLORATORY / GENERATED |
| Fig. 8 | `docs/paper_source/calc/out/figures/F_C6_retrieval_breakeven.png` (`.pdf`) | Break-even query counts `Q*` (queries) to amortize Full/P1 indexing vs. `ripgrep` CLI scans across `22 TRAINVAL` repos (`B4` `n=19`; `B2 Q*=14.06`). | DERIVED / GENERATED |
| Fig. 9 | `docs/paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png` (`.pdf`) | Scatter/frontier: median wall time (ms) vs. `CCI_eq in [0,1]`; 5 Pareto tools (`rg`, `ctags`, `aider`, `rl_p1`, `rl_full`) & 4 dominated tools. | DERIVED / GENERATED |
| Fig. 10 | `docs/img/phase6_landing.png` | UI screenshot: Phase 6 Landing screen (`Upload`, `Open local folder`, `Connect GitHub`, demo link, `Recent projects`). | UI CAPTURE |
| Fig. 11 | `docs/img/phase6_progress_complete.png` | UI screenshot: Indexing completion progress screen (`acme/secret-repo`, `ready`, counts & `Start asking questions ->`). | UI CAPTURE |
| Fig. 12 | `docs/img/phase6_workspace_ask.png` | UI screenshot: 3-pane Ask view (`student_app`, `113.47 ms`, Source Inspector, `'Observed in source'` pill `Item 19`). | UI CAPTURE |
| Fig. 13 | `docs/img/phase7_architecture.png` | UI screenshot: Architecture view (`Layer Dependency Map`: `other (200 files)`, empty raw `flowchart TD`). | UI CAPTURE |
| Fig. 14 | `docs/img/phase7_learn_overview.png` | UI screenshot: Learn overview (`Draft items: 316` pill, visible `'undefined. undefined'` empty card defect `Item 19b`). | UI CAPTURE |
| Fig. 15 | `docs/img/phase7_practice.png` | UI screenshot: Adaptive Practice quiz view (`5 questions ready`, layer classification MCQs). | UI CAPTURE |
| F-B1..F-B7 | `results/phase4/figures/F-B1..F-B7_*.png` | Pre-registered RQ-B figure placeholders (main NDCG@10, degradation, E3/X2 ablations, H2 strata, learning curves, SHAP, E6/E7). | `[PENDING-HUMAN-LABELS]` |

**TABLE 62 (Appendix U-2).** Master Section-to-Table Map (`TABLE 1`–`TABLE 67`).

| Table Range | Section / Appendix | Summary Coverage | Primary Provenance |
|---|---|---|---|
| `TABLE 1`–`TABLE 8` | Front & §0 | IEEE mapping, Project State Snapshot, Check/Linter/Pytest Results, Frozen Hashes, v2 Change Log, Phase 1–7 Status Matrix, Content & Discrepancy Summaries | Git history, pytest/mypy/ruff, `product_inventory.json`, `HANDOFF.md` |
| `TABLE 9` | §1.5 | Pre-Registered RQ-B Hypotheses (`H1`, `H1b`, `H1c`, `H2`, `H3_dense`, `H3`, `C1`/`C1b`) & Product Audit Hypotheses | `docs/ANALYSIS_PLAN.md` |
| `TABLE 10` | §2.13 | Cross-Family Architectural Capability Matrix across 12 Literature/Tool Families | Workspace docs & Section 5 |
| `TABLE 11`–`TABLE 12` | §3.1, §3.7 | Core Mathematical Notation Summary (`Eq. (1)–(15)`) & Declarative Decision-Point Rules | `src/repolens/metrics/decision_points.yaml` |
| `TABLE 13`–`TABLE 17` | §3.12, §3.14 | Authoritative 41-Feature Specs (`L1..L8`, `C1..C12`, `G1..G14`, `R1..R7`), Exploratory `D1..D2`/`F1`, Evidence Schema | `src/repolens/features/*.py`, `evidence/builder.py` |
| `TABLE 18`–`TABLE 21` | §3.17 | Intake/Zip Guardrails, UI Security Threat Model, 69 Review Rules by Category, UI/Learn Performance Budgets vs `501.80 ms` Failure | `src/repolens/ui/{intake,security,server}.py`, `learn/rules/` |
| `TABLE 22`–`TABLE 24` | §4.3–§4.4 | Product Evaluation Designs (`F1`–`F4`, `O21`), RQ-A Experimental Matrix, Pre-Registered RQ-B Experimental Matrix | `learn/audit.py`, `pilot_study/`, `EVAL_PROTOCOL.md`, `ANALYSIS_PLAN.md` |
| `TABLE 25`–`TABLE 39` | §5.1–§5.6 | Comparative Study: Taxonomy, CCI Matrix, Applicability, Corpus/Dev Overlap, Output Volume, Native vs Naive/PyCG, B4 vs B4a, Bland–Altman, Efficiency, Scaling, Ratios, Synthesis, Learning Aid Comparison | `results/phase2/`, `docs/paper_source/calc/out/*.json` |
| `TABLE 40`–`TABLE 45` | §6.1, §6.4 | `[SYNTHETIC]` Controls, Empty `T-B1`–`T-B15` Templates (`[PENDING]`), Learning Verification Boundaries & Feature Status Registry | `results/phase4/`, `learn/`, `ask/` |
| `TABLE 46`–`TABLE 54` | App. A–O | Full Notation (`Eq. (1)–(55)`), 41+3 Schema Order, QNames, Fixtures, Confidence, Seeds, 42-Repo Table, Tool Inventory, Calc Index | `corpus/manifest.yaml`, `bench/splits.json`, `calc/*.py` |
| `TABLE 55`–`TABLE 67` | App. P–Y | 69 Review Rules, 12 Quiz Generators, 8 Router Intents, 316 Content Items (70 Concepts + 10 Design), 93 API Endpoints, Figs/Tables, NUMBERS INDEX, 49 IEEE Refs, PENDING & Discrepancy Registers | `product_inventory.json`, `NUMBERS_INDEX.csv`, `REFERENCES.md`, `HANDOFF.md` |

---

## Appendix V: Embedded Master `NUMBERS INDEX`

Extends the original `111`-row `docs/paper_source/NUMBERS_INDEX.csv` with verified Phase 6–7 & current code-verification numbers (`calc_product_inventory.py`, pytest/mypy/ruff runs), verified by `verify_master_numbers.py`.

**TABLE 63 (Appendix V).** Complete Embedded `NUMBERS INDEX` (All `MEASURED`, `DERIVED`, `EXPLORATORY`, `SYNTHETIC`, and `PENDING` Values).

| ID | Value | Unit | Kind | Source | Master Section |
|---|---|---|---|---|---|
| `CORPUS_REPOS` | `42` | `repos` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4 |
| `CORPUS_FILES_SEEN` | `19039` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 4.3;5.4 |
| `CORPUS_FILES_PARSED` | `17547` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_FILES_PARTIAL` | `739` | `files` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_LOC_CODE` | `2596622` | `loc` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4;App. I |
| `CORPUS_LOC_TOTAL` | `3274156` | `loc` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.4 |
| `CORPUS_NODES_TOTAL` | `129039` | `nodes` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_DEFINITIONS_TOTAL` | `91754` | `symbols` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_EDGES_TOTAL` | `1016046` | `edges` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `CORPUS_CALLS_TOTAL` | `666187` | `calls` | `MEASURED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 2.12;5.4 |
| `CORPUS_RESOLVED_EDGES_TOTAL` | `456401` | `edges` | `MEASURED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.4 |
| `BENCH_REPOS_TOTAL` | `30` | `repos` | `MEASURED` | `bench/splits.json` | 3.16 |
| `TRAINVAL_REPOS_COUNT` | `22` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `TEST_REPOS_COUNT` | `8` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `WEAK_ONLY_REPOS_COUNT` | `12` | `repos` | `MEASURED` | `bench/splits.json` | 3.16;6.1 |
| `SPDLOG_CLEAN_PARSE_RATE` | `0.1899` | `ratio` | `MEASURED` | `bench/splits.json` | 3.16;5.4 |
| `CLEAN_PARSE_C` | `0.783` | `ratio` | `MEASURED` | `results/phase2/tables/T1_corpus_summary.csv` | 5.4 |
| `CLEAN_PARSE_CPP` | `0.505` | `ratio` | `MEASURED` | `results/phase2/tables/T1_corpus_summary.csv` | 5.4 |
| `FIXTURE_PASS_PY` | `94.4` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_JS` | `97.1` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_TS` | `100.0` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_JAVA` | `85.2` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_GO` | `88.9` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_C` | `91.2` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `FIXTURE_PASS_CPP` | `83.8` | `pct` | `MEASURED` | `results/phase2/resolver_fixture_rates.json` | 3.6;App. D |
| `RL_FULL_MED_WALL_MS` | `2291.2265` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_P2_WARM_MED_WALL_MS` | `2262.0` | `ms` | `MEASURED` | `results/phase2/tables/T7_efficiency_baselines.csv` | 5.5 |
| `RL_P1_MED_WALL_MS` | `1356.21` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_STARTUP_MS` | `685.394` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_MED_KLOC_PER_SEC` | `7.597` | `kloc/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_MED_RSS_MB` | `83.3848` | `MB` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_MED_KB_PER_KLOC` | `402.565` | `KB/KLOC` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 1.2;5.5 |
| `RL_DEFS_PER_SEC` | `365.9` | `defs/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RL_EDGES_PER_SEC` | `3779.2` | `edges/s` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_RG_MED_WALL_MS` | `57.0245` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_CTAGS_MED_WALL_MS` | `168.296` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_TS_TAGS_MED_WALL_MS` | `742.6725` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_LIZARD_MED_WALL_MS` | `1066.136` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_AIDER_MED_WALL_MS` | `1204.5545` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_RADON_MED_WALL_MS` | `667.157` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BL_PYCG_MED_WALL_MS` | `24292.071` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_RG` | `54.3745` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_CTAGS` | `19.4038` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_TS` | `3.4328` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_LIZARD` | `3.13` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_AIDER` | `2.4466` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_RADON` | `7.7664` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `RATIO_RL_FULL_OVER_PYCG` | `0.0779` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_FULL` | `1.15037` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_P1` | `1.04861` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_CTAGS` | `0.71669` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RG` | `0.42233` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_TS_TAGS` | `0.34223` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `SCALE_B_RL_RSS` | `0.40689` | `exponent` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5 |
| `BREAKEVEN_QSTAR_B2_FULL` | `14.0613` | `queries` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `BREAKEVEN_QSTAR_B2_P1` | `8.2205` | `queries` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `B2_QUERY_P50_MS` | `0.216` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `RG_QUERY_P50_MS` | `176.825` | `ms` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `FEAT_EXTRACT_MED_MS_PER_Q` | `477.13` | `ms/query` | `DERIVED` | `docs/paper_source/calc/out/efficiency_and_scaling.json` | 5.5;6.3 |
| `INCR_CLICK_SPEEDUP` | `1.086` | `ratio` | `MEASURED` | `results/phase2/tables/T8_incremental_summary.csv` | 5.5 |
| `INCR_DOCTEST_SPEEDUP` | `1.149` | `ratio` | `MEASURED` | `results/phase2/tables/T8_incremental_summary.csv` | 5.5 |
| `SYM_JACCARD_TS_TAGS_42` | `0.86509` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_CTAGS_42` | `0.632598` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_RG_42` | `0.371562` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `SYM_JACCARD_PY_AST_7` | `0.991384` | `jaccard` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_RESOLVED_PCT` | `23.32` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_AMBIGUOUS_PCT` | `15.43` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `CALLS_NATIVE_UNRES_PCT` | `60.62` | `pct` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `PYCG_MICRO_NATIVE_F1` | `0.928571` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `PYCG_MICRO_PYCG_F1` | `0.785714` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `PYCG_MICRO_NAIVE_F1` | `0.75` | `f1` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4;5.6 |
| `COMP_LIZARD_POOLED_RHO` | `0.880295` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_LIZARD_POOLED_EXACT` | `0.909269` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_RADON_POOLED_RHO` | `0.425162` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `COMP_RADON_POOLED_EXACT` | `0.485415` | `ratio` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | 5.4 |
| `ROBUST_10PCT_RANDOM_RHO` | `0.988162` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | App. G |
| `ROBUST_50PCT_RANDOM_RHO` | `0.921855` | `rho` | `DERIVED` | `docs/paper_source/calc/out/symbols_and_complexity.json` | App. G |
| `DENSE_PROXY_E5_MRR10` | `0.6838` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `DENSE_PROXY_BGE_MRR10` | `0.6393` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `DENSE_PROXY_MINILM_MRR10` | `0.6074` | `mrr10` | `MEASURED` | `results/phase3/dense_proxy_selection.json` | 3.10 |
| `CCI_RL_FULL_EQ` | `1.0` | `index` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2;5.5 |
| `CCI_RL_P1_EQ` | `0.6667` | `index` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2;5.5 |
| `CCI_MC_SPEARMAN_MEAN` | `0.8549` | `rho` | `DERIVED` | `docs/paper_source/calc/out/capability_and_pareto.json` | 5.2 |
| `DEV_EXP_SYM_JACCARD_TS` | `0.813671` | `jaccard` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_SYM_JACCARD_CTAGS` | `0.536051` | `jaccard` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_SAME_DST` | `42224` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_NAT_RES_NAI_AMB` | `12242` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_CALL_NAI_RES_NAT_UNRES` | `4965` | `calls` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_RANK_B4_B4A_KENDALL` | `-0.071607` | `tau` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_STATIC_FILE_PPR_KENDALL` | `0.513103` | `tau` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_STAGE_INGEST_SHARE` | `0.43024` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_STAGE_RESOLVE_SHARE` | `0.183438` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_STAGE_STORE_SHARE` | `0.199169` | `share` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.5 |
| `DEV_EXP_BA_LIZARD_EXACT` | `0.912586` | `ratio` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `DEV_EXP_BA_RADON_BIAS` | `-1.2208` | `ccn` | `EXPLORATORY` | `docs/paper_source/calc/out/exploratory_dev_summary.json` | 5.4 |
| `SYN_SIM_NULL_BOOT_REJ` | `0.025` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_SIM_NULL_WILCOXON_REJ` | `0.075` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_SIM_POWER_BOOT_REJ` | `0.9583` | `rate` | `SYNTHETIC` | `results/phase4/dev/simulate_stats.json` | 4.2 |
| `SYN_PLANTED_B6_NDCG10` | `0.3821` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_PLANTED_B7_NDCG10` | `0.8984` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_PLANTED_C1_NDCG10` | `0.4052` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SYN_E4_DROP40_NDCG10` | `0.798478` | `ndcg10` | `SYNTHETIC` | `results/phase4/dev/synthetic_controls.json` | 6.1 |
| `SWE_SCREEN_QUAL_REPOS` | `11` | `repos` | `MEASURED` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `SWE_SCREEN_QUAL_INSTANCES` | `425` | `instances` | `MEASURED` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `PEND_GOLD_CALL_PREC_7LANG` | `[PENDING: human annotations]` | `precision` | `PENDING` | `results/phase2/tables/T3_call_resolution.csv` | 5.4;6.5 |
| `PEND_RQB_E1_NDCG10` | `[PENDING: human labels]` | `ndcg10` | `PENDING` | `results/phase4/dev/tables/T-B2_e1_main_systems.csv` | 6.1 |
| `PEND_RQB_HOLM_H1` | `[PENDING: human labels]` | `delta_ndcg` | `PENDING` | `results/phase4/dev/tables/T-B3_holm_confirmatory.csv` | 6.1 |
| `PEND_E8_BUNDLE_AUDIT` | `[PENDING: human E8 audit]` | `precision` | `PENDING` | `docs/ANALYSIS_PLAN.md` | 6.2 |
| `PEND_E9_SWEBENCH_RECALL10` | `[PENDING: clones absent]` | `recall10` | `PENDING` | `results/phase4/dev/e9.json` | 3.16;6.1 |
| `PEND_USABILITY_PILOT_RESULTS` | `[PENDING: pilot not run]` | `scores` | `PENDING` | `docs/usability_pilot/PROTOCOL.md` | 6.4 |
| `PEND_EXT_TOOLS_NOT_RUN` | `[PENDING/NOT-RUN: CodeQL/SCIP/Joern/Semgrep/Understand/Sourcetrail]` | `status` | `PENDING` | `results/phase2/tables/T10_tool_availability.csv` | 5.3 |
| `FEATURE_SCHEMA_VERSION` | `1.0.2` | `semver` | `MEASURED` | `src/repolens/features/schema.py` | 0.4;3.12 |
| `FEATURE_SCHEMA_HASH` | `81860d5e8db45b9e` | `hex16` | `MEASURED` | `src/repolens/features/schema.py` | 0.4;3.12 |
| `POOL_CONFIG_HASH` | `3e3679f70bbe043d` | `hex16` | `MEASURED` | `src/repolens/retrieve/pool.py` | 0.4;3.11 |
| `TEST_ACCESS_LOG_BYTES` | `164` | `bytes` | `MEASURED` | `bench/test_access.log` | 0.4;3.16 |
| `SPLITS_JSON_BYTES` | `3419` | `bytes` | `MEASURED` | `bench/splits.json` | 0.4;3.16 |
| `ANALYSIS_PLAN_BYTES` | `16827` | `bytes` | `MEASURED` | `docs/ANALYSIS_PLAN.md` | 0.4;4 |
| `PRODUCT_ROUTES_TOTAL` | `93` | `routes` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17;App. T |
| `PRODUCT_ROUTER_INTENTS_TOTAL` | `8` | `intents` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17c;App. R |
| `PRODUCT_ROUTER_RULES_HASH` | `aa1e332162c4dbc9` | `hex16` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17c;App. R |
| `PRODUCT_RULES_TOTAL` | `69` | `rules` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17g;App. P |
| `PRODUCT_CONCEPTS_TOTAL` | `70` | `concepts` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_INTERVIEW_QS_TOTAL` | `160` | `questions` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_DESIGN_PROMPTS_TOTAL` | `10` | `prompts` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_TEMPLATE_NODES_TOTAL` | `444` | `ast_nodes` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `PRODUCT_DRAFT_ITEMS_TOTAL` | `316` | `items` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 0.5;3.17i;App. S |
| `LEARN_CONTENT_HASH` | `1eba6fe40bb741b2` | `hex16` | `MEASURED` | `docs/paper_source/calc/out/product_inventory.json` | 3.17i;App. S |
| `QUIZ_GENERATORS_TOTAL` | `12` | `generators` | `MEASURED` | `src/repolens/learn/quiz/engine.py` | 3.17h;App. Q |
| `UI_ASK_100KLOC_P95_MS` | `501.80` | `ms` | `MEASURED` | `tests/integration/test_ui_scale.py` | 0.8;3.17k |
| `LINE_EXPLAINER_FALLBACK_CLICK_PCT` | `0.37` | `pct` | `MEASURED` | `docs/DECISIONS.md` | 3.17d;3.17k |
| `LINE_EXPLAINER_FALLBACK_DOCTEST_PCT` | `3.34` | `pct` | `MEASURED` | `docs/DECISIONS.md` | 3.17d;3.17k |
| `MYPY_STRICT_TOTAL_ERRORS` | `166` | `errors` | `MEASURED` | `mypy --strict src` | 0.8;9 |
| `MYPY_STRICT_LEARN_ERRORS` | `150` | `errors` | `MEASURED` | `mypy --strict src` | 0.8;3.17g;6.5 |
| `PYTEST_FULL_NON_NUMPY_PASSED` | `197` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PYTEST_FULL_NON_NUMPY_FAILED` | `3` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PYTEST_FULL_NON_NUMPY_SKIPPED` | `2` | `tests` | `MEASURED` | `pytest run` | 0.8;9 |
| `PEND_F1_EXPLAIN_AUDIT` | `[PENDING: human F1 audit]` | `precision` | `PENDING` | `src/repolens/learn/audit.py` | 3.17d;4.3 |
| `PEND_F2_RULE_PRECISION_AUDIT` | `[PENDING: human F2 audit]` | `precision` | `PENDING` | `src/repolens/learn/audit.py` | 3.17g;4.3 |
| `PEND_F4_LEARNING_OUTCOME_PILOT` | `[PENDING: pilot study not run]` | `scores` | `PENDING` | `docs/pilot_study/PROTOCOL.md` | 4.3;6.4 |

---

## Appendix W: Complete Numbered IEEE-Style Reference List (`[1]`–`[49]`)

Per Rule 0.4, zero authors, venues, years, pages, or DOIs were invented. Entries `[1]`–`[15]` preserve the exact `TODO-VERIFY` verification markers from `paper/refs.bib` and `paper/REFS_TODO.md`; `[16]`–`[45]` carry forward `docs/paper_source/REFERENCES.md`; and `[46]`–`[49]` register the four repository-comprehension references documented in `THIRD_PARTY.md`.

**TABLE 64 (Appendix W).** IEEE-Style Bibliography and Verification Ledger (`49` Entries; All Carry Explicit `TODO-VERIFY`).

| # | Key | Verified Workspace Metadata / IEEE Citation Skeleton | Sections Cited | `TODO-VERIFY` Column (Exact Missing Fields) |
|---|---|---|---|---|
| `[1]` | `treesitter` | *Tree-sitter: An incremental parsing system for programming tools* (`tree-sitter 0.25.2`, MIT). | 2.2, 3.4, 5 | `TODO-VERIFY`: Confirm canonical author (Max Brunsfeld et al.), release year, URL. |
| `[2]` | `ctags` | *Universal Ctags* (`v6.1.0`, GPL-2.0). | 2.2, 5 | `TODO-VERIFY`: Confirm maintainer list citation, year, repository URL. |
| `[3]` | `ripgrep` | *ripgrep (`rg`)* (`16.0.0`, rev `669cb4c755`, MIT / Unlicense). | 2.1, 5, 6.3 | `TODO-VERIFY`: Confirm Andrew Gallant citation, year, URL. |
| `[4]` | `lizard` | *Lizard: Cyclomatic complexity analyzer* (`1.26.1`, MIT). | 2.7, 5 | `TODO-VERIFY`: Confirm Terry Yin citation, year, URL. |
| `[5]` | `radon` | *Radon: Python code metrics* (`6.0.1`, MIT). | 2.7, 5 | `TODO-VERIFY`: Confirm Michele Lacchia citation, year, URL. |
| `[6]` | `pycg` | *PyCG: Practical Call Graph Generation in Python* (`pycg 0.0.8`, Apache-2.0). | 2.4, 5 | `TODO-VERIFY`: Confirm Vitalis Salis et al., ICSE year, venue pages, DOI. |
| `[7]` | `aider` | *Aider Repository Map* (analogue reimplemented with `networkx 3.7`). | 2.3, 3.10, 5 | `TODO-VERIFY`: Confirm Paul Gauthier / Aider docs URL & access date. |
| `[8]` | `e5small` | *`intfloat/e5-small-v2` text embeddings* (`33.4M`, MIT, HF SHA `ffb93f3b...`). | 2.8, 3.10, 4.5, 6 | `TODO-VERIFY`: Confirm Liang Wang et al. citation, year, HF/arXiv reference. |
| `[9]` | `lightgbm` | *LightGBM: A Highly Efficient Gradient Boosting Decision Tree* (`4.7.0` measured, MIT). | 2.10, 3.13 | `TODO-VERIFY`: Confirm Guolin Ke et al., NeurIPS 2017 pages & venue. |
| `[10]` | `scikitlearn` | *Scikit-learn: Machine Learning in Python* (`1.9.1` measured, BSD-3-Clause). | 2.10, 3.13 | `TODO-VERIFY`: Confirm Pedregosa et al., JMLR 2011 volume/pages. |
| `[11]` | `swebench` | *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* | 2.11, 3.16, 4.4, 6.1 | `TODO-VERIFY`: Confirm Jimenez et al., ICLR 2024 full authors & OpenReview/arXiv ID. |
| `[12]` | `bm25` | *The Probabilistic Relevance Framework: BM25 and Beyond* (incl. BM25F). | 2.10, 3.10 | `TODO-VERIFY`: Confirm Robertson & Zaragoza, FnTIR 2009 vol/pages (+ Robertson et al. CIKM 2004). |
| `[13]` | `pagerank` | *The PageRank Citation Ranking: Bringing Order to the Web*. | 2.3, 3.10, 3.12 | `TODO-VERIFY`: Confirm Page, Brin, Motwani, Winograd, Stanford 1999 TR. |
| `[14]` | `holm1979` | *A Simple Sequentially Rejective Multiple Test Procedure*. | 4.2, 6.1 | `TODO-VERIFY`: Confirm Sture Holm, Scand. J. Statist. 1979 volume/pages. |
| `[15]` | `wilson1927` | *Probable Inference, the Law of Succession, and Statistical Inference*. | 4.2, 4.3, 6.2 | `TODO-VERIFY`: Confirm Edwin B. Wilson, JASA 1927 volume/pages. |
| `[16]` | `todo-grep` | POSIX / GNU `grep` pattern scanner. | 2.1 | `TODO-VERIFY`: Verify canonical GNU `grep` / IEEE POSIX reference. |
| `[17]` | `todo-opengrok` | `OpenGrok` source code search and cross-reference engine. | 2.1, 5 | `TODO-VERIFY`: Verify upstream docs, maintainer, CDDL licence, URL. |
| `[18]` | `todo-zoekt` | `Zoekt` fast trigram-based code search engine. | 2.1, 5 | `TODO-VERIFY`: Verify Han-Wen Nienhuys / Sourcegraph Zoekt repo URL & docs. |
| `[19]` | `todo-scip` | `SCIP` Code Intelligence Protocol & language indexers (`scip-*`). | 2.2, 5 | `TODO-VERIFY`: Verify Sourcegraph SCIP spec, repo URL, licence. |
| `[20]` | `todo-sourcegraph` | `Sourcegraph` code search & navigation platform. | 2.2 | `TODO-VERIFY`: Verify canonical documentation / engineering citation. |
| `[21]` | `todo-jarvis` | `Jarvis` demand-driven Python call graph generator. | 2.4 | `TODO-VERIFY`: Verify authors, ICSE/venue year, pages, DOI. |
| `[22]` | `todo-codeql` | GitHub `CodeQL` semantic code analysis engine. | 2.5, 5 | `TODO-VERIFY`: Verify CodeQL docs, De Moor et al. Semmle papers, licence URL. |
| `[23]` | `todo-joern` | `Joern` Code Property Graph (CPG) analysis platform. | 2.5, 5 | `TODO-VERIFY`: Verify Yamaguchi et al. IEEE S&P 2014 CPG paper & Joern URL. |
| `[24]` | `todo-semgrep` | `Semgrep` static syntactic/semantic pattern engine. | 2.5, 5 | `TODO-VERIFY`: Verify Semgrep docs, repo URL, LGPL licence. |
| `[25]` | `todo-understand` | SciTools `Understand` IDE & static metrics browser. | 2.6, 5 | `TODO-VERIFY`: Verify SciTools vendor docs & version. |
| `[26]` | `todo-sourcetrail` | `Sourcetrail` cross-platform source explorer. | 2.6, 5 | `TODO-VERIFY`: Verify Coati Software / Sourcetrail repo & archive note. |
| `[27]` | `todo-mccabe` | McCabe cyclomatic complexity measure. | 2.7, 3.7 | `TODO-VERIFY`: Verify Thomas J. McCabe, IEEE TSE 1976 citation. |
| `[28]` | `todo-copilot` | GitHub `Copilot` coding assistant. | 2.8 | `TODO-VERIFY`: Verify Chen et al. Codex / Copilot official citation. |
| `[29]` | `todo-cursor` | `Cursor` AI-native code editor. | 2.8 | `TODO-VERIFY`: Verify official Cursor docs reference. |
| `[30]` | `todo-continue` | `Continue` open-source IDE assistant. | 2.8 | `TODO-VERIFY`: Verify Continue repo URL & Apache-2.0 metadata. |
| `[31]` | `todo-cody` | Sourcegraph `Cody` retrieval-augmented assistant. | 2.8 | `TODO-VERIFY`: Verify Sourcegraph Cody architecture docs. |
| `[32]` | `todo-locagent` | `LocAgent` graph-guided agent localization system. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[33]` | `todo-spider` | `SpIDER` code retrieval/ranking system. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[34]` | `todo-coret` | `CoRet` code retrieval framework. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[35]` | `todo-llmirq` | `LLmiRQ` code query/ranking framework. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[36]` | `todo-repograph` | `RepoGraph` repository graph construction/localization. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[37]` | `todo-codexgraph` | `CodexGraph` graph database + LLM interface. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[38]` | `todo-draco` | `DraCo` dataflow-guided repository completion. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[39]` | `todo-graphcoder` | `GraphCoder` graph-augmented code completion. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify authors, year, venue, DOI/arXiv. |
| `[40]` | `todo-repocoder` | `RepoCoder` iterative repository retrieval & generation. | 2.9 | `TODO-VERIFY`: Not in workspace sources — verify Zhang et al., EMNLP year, arXiv. |
| `[41]` | `todo-bluir` | `BLUiR`, `Ye et al.`, `Shao & Smith`, and `Bench4BL`. | 2.10 | `TODO-VERIFY`: Not in workspace sources — verify Saha et al. ASE, Ye et al. FSE, Lee et al. |
| `[42]` | `todo-csn-cosqa` | `CodeSearchNet` & `CoSQA` snippet retrieval benchmarks. | 2.11 | `TODO-VERIFY`: Verify Husain et al. & Huang et al. venues/DOIs. |
| `[43]` | `todo-c3-maslov` | C3 Superclass Linearization & Maslov–Sneppen Degree-Preserving Rewiring. | 3.6, 3.8 | `TODO-VERIFY`: Verify Barrett et al. OOPSLA 1996 & Maslov–Sneppen Science 2002. |
| `[44]` | `todo-tarjan-porter` | Tarjan SCC, Porter Stemmer, Bland–Altman LoA, and Weighted Cohen's Kappa. | 3.10, 3.15, 3.16, 4.1 | `TODO-VERIFY`: Verify Tarjan SICOMP 1972, Porter 1980, Bland & Altman Lancet 1986, Cohen 1968. |
| `[45]` | `todo-minilm-bge` | `all-MiniLM-L6-v2` & `BAAI/bge-small-en-v1.5` dense screen candidates. | 3.10 | `TODO-VERIFY`: Confirm Wang et al. MiniLM & Xiao et al. BGE citations. |
| `[46]` | `todo-codewiki` | `FSoft-AI4Code/CodeWiki` hierarchical module documentation reference (MIT). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, authors, release/paper citation (`THIRD_PARTY.md`). |
| `[47]` | `todo-local-ai-docs` | `handleryouth/local-ai-generate-docs` reverse-dependency fragility & file doc reference (ISC). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, commit/release date (`THIRD_PARTY.md`). |
| `[48]` | `todo-localrag-pro` | `ethicals7s/LocalRAG-Pro` local hybrid retrieval & debugging reference (MIT). | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, commit/release date (`THIRD_PARTY.md`). |
| `[49]` | `todo-localllm` | `aswinfrancis91/LocalLLM` Ollama configuration & preset reference. | 2.12, 5.6 | `TODO-VERIFY`: Verify upstream repository URL, author, licence, commit date (`THIRD_PARTY.md`). |

---

## Appendix X: Master `PENDING` Register

**TABLE 65 (Appendix X).** All Open Pending Empirical, Bibliographic, and Governance Items (`9` Blocking + Optional Groups).

| Pending ID | Missing Deliverable / Result | Blocking Reason | Who Unblocks | Exact Command / Action Required |
|---|---|---|---|---|
| `PEND-01` | Human QA queries (`240–300` across `30` repos) | `bench/questions/*.yaml` currently has `0` questions (`questions: []`). | Human benchmark authors (non-LLM) | Author YAML queries per `docs/BENCHMARK_GUIDELINES.md`; verify via `repolens qa status`. |
| `PEND-02` | Human relevance labels & `kappa_w >= 0.60` | `bench/labels/final.jsonl` missing; `qa pool` / double rating not run. | Blind human annotators + adjudicator | Run `repolens qa pool`, grade `label_pack.html`, run `repolens qa adjudicate && verify-qrels && freeze`. |
| `PEND-03` | Signed `ANALYSIS_PLAN.md` + `FROZEN.lock` | `SIGNED: PENDING` in `docs/ANALYSIS_PLAN.md`; `bench/FROZEN.lock` absent. | Project lead prior to `--final` | Compute SHA-256 and execute `repolens exp sign-plan` after split freeze. |
| `PEND-04` | Confirmatory RQ-B results (`T-B2`..`T-B15`, `F-B1`..`F-B7`) | Depends on `PEND-01..03`; `ready_for_final == false`. | Lead investigator (single-shot run) | Install `[eval,dense,rank]` extras & run `repolens exp run --stage final` (`--final` logged). |
| `PEND-05` | Multi-language corpus call precision (`T3`, `T4`) | `gold_scores: null` in `eval_calls_final.json`. | Human edge annotators | Grade sampled edges via `eval/sample_viewer.py`; score via `score_human_gold_jsonl`. |
| `PEND-06` | `E8` (`O18`) 150-bundle evidence audit & `H3` metrics | Requires populated `B7` OOF top-3 predictions. | Human code auditors (`25%` overlap) | Run `repolens audit sample && pack`, score verdicts via `audit/score.py`. |
| `PEND-07` | SWE-bench Verified (`E9`) hunk recall (`425` instances / `11` repos) | Disk clones & gold hunk runs absent outside local disk. | Benchmark runner | Clone `11` non-`TEST` `<=350 KLOC` repos and run `swebench_e9.py`. |
| `PEND-08` | Product audits (`F1`, `F2`), content review (`316` draft items), & pilots (`F4`, `O21`) | Zero human explanation/rule audits or student crossover sessions run. | Human reviewers + IRB/pilot coordinator | Review `316` draft YAML/MD items, run `audit.py` packs (`F1`/`F2`), execute `pilot_study`/`usability_pilot`. |
| `PEND-09` | `49` Bibliographic citations (`[TODO-VERIFY]`) & software/data licence | `paper/refs.bib` lacks verified authors/venues/DOIs; licence `OWNERS TO DECIDE`. | Paper writers & project owners | Fill `paper/refs.bib`, resolve `NOT-RUN` optional external tools if desired, and set repo licence. |

---

## Appendix Y: Complete Code-vs.-Documentation Discrepancy Register

**TABLE 66 (Appendix Y-1).** Re-Verification Status of All `11` Core Discrepancies from `docs/paper_source/HANDOFF.md §3` at HEAD `9fb4c41`.

| # | Area (`HANDOFF.md §3`) | Status Now (at `9fb4c41`) | Verified Current Evidence (`file:line` & Impact) |
|---|---|---|---|
| 1 | `D2` dense pool column | **Still Exists** (documented in §3.12) | `src/repolens/retrieve/dense.py:231-233`, `rank/dataset.py:356-359`, `rank/cv.py:594-597` compute reciprocal rank `1/(rk+1)` rather than pool z-score described in `ANALYSIS_PLAN.md:46`. |
| 2 | `B0`–`B4a` system naming | **Still Exists** (reconciled in §3.10) | `src/repolens/retrieve/systems.py` uses `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, `B4a=aider_file_ppr` vs. older labels in `ANALYSIS_PLAN.md:49`. |
| 3 | `A5` candidate pool formula | **Still Exists** (reconciled in §3.11) | `src/repolens/retrieve/pool.py:42-128` fuses `B2 top-100 U B0 top-100 U B5 top-50` + `2-hop` expansion (`cap 300`), vs. `1-hop` phrasing in `ANALYSIS_PLAN.md:77`. |
| 4 | `B4` `k_seed` & `B3` weight decay | **Still Exists** (reconciled in §3.10) | `retrieve/systems.py:350` sets `k_seed=20` for `B4` (not 10); `B3` averages unweighted 1-hop weights (`lambda=0.25`) over `FunctionGraphAdj` (`systems.py:149-164`). |
| 5 | `G4/G5`, `G7`, `G9`, `C1`, `R7` formulas | **Still Exists** (frozen schema `1.0.2` authoritative) | `features/graph_features.py:98-100,118,204-207` & `extractor.py:214-218,291` preserve exact frozen implementation (`C1 in {0,1}`, `G4/G5` include `TESTS`/`IMPORTS`, `G7` adds `+1.0`, `R7` includes ambiguous tests). |
| 6 | Fallback unsupervised scorer (`exp/runner.py`) | **Still Exists** (unchanged since v2) | `exp/runner.py:103-109` (`_unsupervised_b2_b3_b4_per_query`) references removed `v1.0.1` column names and falls back to `B2` unless explicit TREC runs are supplied. |
| 7 | Stale `OVERRIDES` / schema `1.0.0` docs | **Still Exists** in legacy docs (`EXPERIMENTS.md`) | `EdgeKind` (`graph/enums.py:28-37`) omits `OVERRIDES`; active frozen schema is `1.0.2` (`81860d5e8db45b9e`). |
| 8 | `bench/test_access.log` size (`164 B`) | **Changed in v2 / Verified Unchanged (`164 B`)** | `bench/test_access.log` remains `164` bytes (SHA-256 `5E20F662...`) from the pre-label `qa pool --final` smoke check (`EVAL_PROTOCOL.md:88`), vs. stale `0 bytes` text in `README.md:63`. |
| 9 | `T7` `2262.0` vs `eval_efficiency` `2291.2 ms` & `T7b` PyCG label | **Still Exists** (disclosed in §5.5) | `T7_efficiency_baselines.csv` reports warm median `2262.0 ms`, `eval_efficiency_final.json` reports `2291.2 ms`, and `T7b` labels succeeded PyCG pair (`pytest-dev`, `httpx`) as `'2 Python dev'` (`httpx` is `heldout`). |
| 10 | Go-only `IMPLEMENTS`, C++ `capabilities()`, `TESTS_BY_NAME` | **Still Exists** (documented App. D & E) | `native_provider.py:1157-1257` runs structural `IMPLEMENTS` for Go only; `CppAdapter.capabilities()` (`c_cpp_adapter.py:493`) emits `'partial'`; `TESTS_BY_NAME` emits `Confidence.LOW` at `:1585` vs `MEDIUM` in `enums.py:132`. |
| 11 | ParseCache format, ID framing, degrade view, path sort & templates | **Still Exists** (reconciled in §3.5, §3.8, §3.14) | JSON `ParseCache`, length-prefixed UTF-8 IDs (`ids.py:16-23`), `VIEW degraded_edges` (`degrade.py:24`), `(len, -high, non_high, edge_ids)` (`paths.py:83-88`), `'Possible {kind}'` (`en.yaml:18-20`), `OBSERVED` barred (`builder.py:62-63`). |

**TABLE 67 (Appendix Y-2).** Newly Discovered Phase 6–7 & Current Environment Discrepancies (`Items 12–19b`, Direct Code/Output Inspection).

| # | Subsystem / Artifact | Documented / Intended Design | Verified Code / Output Reality (`file:line`) | Practical Impact |
|---|---|---|---|---|
| 12 | `DEP-002` layer rule (`learn/rules/engine.py`) | Detect upward architectural layer dependencies emitted by `architecture.py`. | `rules/engine.py:441-451` reads `obs.get('from_file')`/`'to_file'`/`'text'`, whereas `architecture.py:235-239` emits `'src_file'`/`'dst_file'`/`'observation'`. | `DEP-002` silently emits **`0` findings** across all repositories. |
| 13 | Secret scanning entropy (`learn/rules/engine.py`) | Early design prose mentions Shannon entropy $H = -\sum p_i \log_2 p_i$ secret scoring. | `rules/engine.py:528-542` evaluates `_SECRET_PATTERNS` regexes only; **zero Shannon entropy** computation exists in code. | High-entropy secrets outside regex patterns are not flagged. |
| 14 | `explain_back` callee extraction (`learn/explain_back.py`) | Extract expected caller + callee keywords from `build_function_lesson()`. | `explain_back.py:34` reads `relationships.get('callees', [])`, while `explain_function.py:406-411` emits `relationships['callees_by_status']`. | Expected-term checklist misses outgoing callee symbol names. |
| 15 | Quiz distractor formatting (`learn/quiz/engine.py`) | Distractor strings should match the formatting of `correct` emitted answers. | `quiz/engine.py:187,202-210` includes `'presentation'`/`'entry point'`, while `architecture.py`/`explain_file.py` emit `'presentation_api'`/`'entry_point'`. | Layer/role multiple-choice questions leak gold choice via `_` formatting. |
| 16 | Audit summary key fallback (`learn/audit.py`) | Render concise `why_interview` rationale in F1 audit HTML cards. | `audit.py:59` checks `imp.get('why_explain_in_interview') or imp.get('interview_why') or imp`, while `explain_function.py:418` emits `imp['why_interview']`. | HTML audit pack falls back to raw `str(imp)` dict stringification. |
| 17 | Badge schema split (`ask` vs `evidence`) & UI `'Observed'` | `O22` / `evidence/builder.py:62-63` bars `OBSERVED`, emitting `VERIFIED`/`INFERRED`/`HEURISTIC`/`LIMITATION`. | `ask/answer.py:30-43` uses `EXTRACTED_FACT`/`STATIC_INFERENCE`/`ML_PREDICTION`, and `docs/img/phase6_workspace_ask.png` renders `'Observed in source'` pill. | Inconsistent JSON enum strings & legacy UI copy across CLI vs UI. |
| 18 | `analyze_pilot.py`, `mypy --strict`, & `test_ui_scale.py` | `analyze_pilot.py` docstring claims Wilcoxon+effect size; Phase 7 aims at `<300 ms` Ask & strict typing. | `analyze_pilot.py:12-22` only computes mean diffs; `mypy --strict src` reports **`150` errors** in 6 `learn/` files (`166` total); `test_ui_scale` measured **`501.80 ms > 300.0 ms`**. | Disclosed honestly in §§0.8, 3.17k, 4.3, 6.4, and Section 9. |
| 19 | UI screenshot state (`docs/img/phase7_learn_overview.png`) | Learn overview renders active curriculum lesson card cleanly. | Committed screenshot `docs/img/phase7_learn_overview.png` visibly renders **`undefined. undefined`** inside an unpopulated card frame. | Reported transparently in Fig. 14 & §6.4 without hiding image evidence. |

---

<!-- SELF_AUDIT_PLACEHOLDER -->

# RepoLens Language Support

## 1. Support Tiers (Honest Capability Matrix)

| Language | Tier | Extensions / Filenames | Extractor | Symbols | Containment | Imports | Inheritance / Implements | Raw Calls | Docstrings | Visibility |
|---|---|---|---|---|---|---|---|---|---|---|
| **Python** | Tier 1 | `.py`, `.pyi` | `tree-sitter-python` + stdlib `ast` | Yes | Yes | Yes | Yes (`inherits`) | Yes (unresolved) | Yes (`ast`) | Heuristic (`_` prefix) |
| **JavaScript** | Tier 1 | `.js`, `.mjs`, `.cjs`, `.jsx` | `tree-sitter-javascript` | Yes | Yes | Yes (ESM + `require`) | Yes (`inherits`) | Yes (unresolved) | JSDoc comments | Unknown |
| **TypeScript** | Tier 1 | `.ts`, `.mts`, `.cts`, `.tsx` | `tree-sitter-typescript` / `tsx` | Yes | Yes | Yes (ESM + `require`) | Yes (`inherits` + `implements`) | Yes (unresolved) | JSDoc comments | TS modifiers (`public`/`private`/`protected`) |
| **Java** | Tier 1 | `.java` | `tree-sitter-java` | Yes | Yes | Yes | Yes (`inherits` + `implements`) | Yes (unresolved) | Javadoc comments | Java modifiers |
| **Go** | Tier 1 | `.go` | `tree-sitter-go` | Yes | Yes | Yes | Structural interface `IMPLEMENTS` (Phase 2) | Yes (`CALLS`) | Go doc comments | Exported capitalization (`public`/`package`) |
| **C** | Tier 1 | `.c`, `.h` | `tree-sitter-c` | Yes | Yes | Yes (`#include`) | N/A | Yes (unresolved) | Leading block/line comments | `static` -> `private`, else `public` |
| **C++** | Tier 1 | `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hh`, `.hxx` | `tree-sitter-cpp` | Yes | Yes | Yes (`#include`) | Yes (`inherits`) | Yes (unresolved) | Leading comments | `public`/`private`/`protected` sections |
| **Any other text file** | Tier 0 | Any non-binary text file | `tier0-text` | File node only | Directory -> File | No | No | No | No | N/A |

---

## 2. Qualified Name Conventions

Every file has a `module` node whose `qualified_name` is derived from its `repo_rel_path` (POSIX path without extension where applicable, or canonical module path). Nested symbols append `.` (or `::` in C/C++) deterministically. Duplicates sharing the exact same `(repo_rel_path, kind, qualified_name)` receive monotonically increasing `ordinal` values (`0, 1, 2, ...`) assigned in **source-position order** (`(start_line, start_col, start_byte)`).

| Language | Module `qualified_name` | Class / Struct / Interface / Enum | Function / Method | Overloads / Receivers |
|---|---|---|---|---|
| **Python** | Dotted path from root (`pkg.sub.mod`; `__init__.py` -> `pkg.sub`) | `<module>.<Class>` (nested: `<module>.<Outer>.<Inner>`) | `<module>.<func>` / `<module>.<Class>.<method>` | Duplicate defs (e.g. `@overload`) disambiguated by `ordinal` |
| **JavaScript / TypeScript** | POSIX path without extension (`src/utils/index` or `src/app`) | `<module>.<Class>` / `<module>.<Interface>` / `<module>.<Enum>` | `<module>.<func>` / `<module>.<Class>.<method>` | TS overload signatures vs impl disambiguated by `ordinal` |
| **Java** | `<package>.<PrimaryFileStem>` (or `<FileStem>` if default package) | `<package>.<Class>` (nested: `<package>.<Outer>.<Inner>`) | `<package>.<Class>.<method>(<param_types>)` (constructors: `<package>.<Class>.<Class>(<param_types>)`) | Parameter type list included in `qualified_name` (e.g. `foo(int,String)`) |
| **Go** | `<dir_path>` (or `<package_name>` if root) | `<module>.<TypeName>` (`struct` / `interface`) | `<module>.<Func>` or `<module>.(<ReceiverType>).<Method>` | Pointer/value receiver stripped of `*` in `(<ReceiverType>)` |
| **C** | POSIX path without extension (`src/parser`) | `<module>.<StructOrEnum>` | `<module>.<func>` | Static/duplicate decls disambiguated by `ordinal` |
| **C++** | POSIX path without extension (`src/engine`) | `<module>::<ns>::<Class>` (or `<ns>::<Class>`) | `<module>::<ns>::<func>(<param_types>)` / `<Class>::<method>(<param_types>)` | Parameter type list included in `qualified_name` to distinguish overloads |

---

## 3. Function Extraction Policy

To ensure consistent symbol counts and reproducible benchmarks across languages, RepoLens enforces an explicit policy for non-standard function constructs:

1. **Named functions & methods**: Always extracted as `NodeKind.FUNCTION` (`raw_kind`: `"function"`, `"method"`, `"constructor"`).
2. **Assigned arrow functions / function expressions (JS/TS)**: When bound directly to an identifier via `const foo = (...) => ...` or `const foo = function(...) {}` or object/class field `foo = (...) => ...`, extracted as `NodeKind.FUNCTION` with `name = "foo"` and `raw_kind = "arrow_function"` (or `"function_expression"`).
3. **Anonymous inline lambdas & callbacks**:
   - Python `lambda x: ...`, JS/TS un-bound callbacks `arr.map(x => x + 1)`, Java lambdas `x -> x + 1`, Go anonymous `func(...) {}`, C++ lambdas `[](...){}` are **NOT** extracted as `NodeKind.FUNCTION` nodes.
   - Call sites occurring inside an inline lambda/callback are attributed to the **nearest enclosing named function/method** (or the file's `module` node if at module top level).
4. **Nested named functions**: Extracted as `NodeKind.FUNCTION` with `parent_qualified_name` pointing to the enclosing function/method (`<outer>.<inner>`), with a `CONTAINS` edge from the enclosing function to the nested function.
5. **Templates & Generics (C++, Java, TS, Go)**:
   - Template/generic declarations (`template <typename T> class Box`, `template <typename T> T id(T x)`, `class Box<T>`) are extracted as a single `CLASS` or `FUNCTION` node for the template declaration itself (`raw_kind` may note `"template_class"` / `"template_function"`). Template instantiations are not monomorphized.
6. **Declarations vs Definitions (C/C++)**:
   - Function definitions with bodies (`function_definition`) are always extracted. Forward declarations without bodies (`declaration` with `function_declarator`) in `.h`/`.hpp` files are extracted with `raw_kind = "declaration"` if no definition exists in the same file; in `.c`/`.cpp` files, definitions take precedence.

---

## 4. Known Analysis Boundaries & Phase Evolution

1. **Resolution depth (`unresolved` / `ambiguous` / `dynamic`)**: Phase 1 records syntactic edges with `status = 'unresolved'` / `'ambiguous'`; Phase 2 upgrades `CALLS`, `IMPORTS`, `INHERITS`, Go structural `IMPLEMENTS`, `REFERENCES`, and `TESTS` deterministically via `NativeResolutionProvider`. Remaining dynamic dispatches (`eval`, `getattr`, reflection, C function pointers, dict/map dispatch) remain `dynamic`, `ambiguous`, or `unresolved` cleanly without guessing.
2. **Macros & C/C++ Preprocessor**: Complex C/C++ preprocessor macros that synthesize functions or alter control flow are not expanded by an external compiler (`gcc -E` is never invoked). When an initial C/C++ parse contains `ERROR`/`MISSING` nodes, RepoLens attempts one equal-length space-neutralised retry-parse (`MACRO_NEUTRALISED_REPARSE`) preserving exact byte offsets (`D-2-02`).
3. **Path aliases & package registries**: JS/TS `tsconfig.json` `paths`/`baseUrl` aliases and `package.json` workspaces, plus C/C++ `compile_commands.json` `-I` include paths, are resolved when present; external third-party packages map to `EXTERNAL` nodes cleanly.
4. **Python `ast` fallback**: If `ast.parse()` raises `SyntaxError` (e.g., partial/broken file or Python 2 syntax), the Python adapter cleanly falls back to `tree-sitter`-only extraction and records a `SYNTAX_ERROR_PARTIAL` diagnostic.
5. **`TESTS` edges**: Implemented in Phase 2 (`native` provider emits `TESTS` edges via static call/import/naming rules; `tests` never link to other `tests` nodes).

---

## 5. Adding a New Language Adapter

1. Create `src/repolens/adapters/queries/<lang>.scm` with tree-sitter queries for definitions, imports, inheritance, and call sites.
2. Create `src/repolens/adapters/<lang>_adapter.py` subclassing `LanguageAdapter`:
   - Implement `capabilities() -> CapabilityManifest`
   - Implement pure, stateless `extract(source_file: SourceFile) -> ExtractedFacts`
3. Register the adapter in `src/repolens/adapters/registry.py` and extensions in `src/repolens/ingest/language.py`.
4. Add a mini-repo fixture in `tests/fixtures/<lang>/` and a golden expected JSON file in `tests/golden/<lang>.json`.
5. Update the capability and qualified-name tables in this document.

---

## 6. Phase 2 Tier-2 Resolution & Complexity Capability Matrix

| Language | `resolution_depth` | Tier-2 Resolution Mechanisms | `IMPLEMENTS` / `REFERENCES` / `TESTS` | Known Phase-2 Limits |
|---|---|---|---|---|
| **Python** | `full` | Relative/package imports, aliases, annotations, `self`/`cls`, constructor-to-`__init__`, C3 MRO + CHA | `REFERENCES` (decorators, type hints, callback args), `TESTS` (`pytest`/`unittest`) | Higher-order callable params & dict-dispatch (`table[k]()`) remain `unresolved`/`ambiguous` (non-interprocedural) |
| **JavaScript** | `partial` | ESM imports, `require()` bindings, `new Ctor()` + `this` binding, CHA | `REFERENCES` (callbacks), `TESTS` (file/import/describe heuristics) | Dynamic CommonJS property assignments (`module.exports = app; router.get(...)`) & long promise chains limit static recall |
| **TypeScript** | `full` | `tsconfig.json` `paths`/`baseUrl`, `package.json` workspaces, TS type annotations, return propagation | `IMPLEMENTS` (explicit + structural TS interfaces), `REFERENCES`, `TESTS` | Generic call-site instantiation & mapped conditional types are not evaluated |
| **Java** | `full` | Package/static imports, field/local/param types, return types, arity overload filtering, DFS MRO + CHA | `IMPLEMENTS` (explicit), `TESTS` (`@Test` annotations & naming) | Reflection (`Method.invoke`) tagged `dynamic`; Spring DI / generated builders not resolved |
| **Go** | `full` | Package-directory multi-file resolution, `NewX()` heuristics, receiver vars, struct fields & embeddings | **Go structural `IMPLEMENTS`** (`(name, arity)` method-set containment incl. embeddings), `TESTS` (`_test.go`) | Interface-valued dynamic dispatch uses CHA; `interface{}` / `any` skipped |
| **C** | `partial` | Quoted `#include` graph + same-stem `.h`/`.c` pairing, space-neutralised macro retry, function-ptr `dynamic` detection | `REFERENCES` (address-of callbacks), `TESTS` (test files/names) | Variadic/token-pasting preprocessor macros generating declarations are not expanded |
| **C++** | `experimental` (`<85%` fixture suite: `83.8%` on 37 cases) | Header/TU + `compile_commands.json` `-I` search, `using namespace`, class/template/arity matching | `REFERENCES`, `TESTS` (`TEST`, `TEST_F`, `TEST_CASE`, `SCENARIO` macro spans) | Cross-TU namespace aliases, out-of-line overload matching, ADL, template specialization & SFINAE; marked `experimental` per `O26` |

---

## 7. Cyclomatic Complexity Counting Rules (`function_metrics`)

RepoLens computes per-function cyclomatic complexity cleanly from `src/repolens/metrics/decision_points.yaml`:
$$\text{CCN} = 1 + \text{branches} + \text{ternaries} + \text{comprehension ifs} + \text{boolean ops}$$

---

## 8. Resolver Golden Fixture Verification (`O26`)

Measured on `tests/fixtures/resolve/<lang>` via `tests/integration/test_resolver_goldens.py` (`>= 25` semantic edges per language covering imports/re-exports, aliasing, shadowing, cross-TU/cross-package collisions, interface/virtual dispatch, arity overloads, and macro/dynamic detection):

| Language | Semantic Cases | Fixture Pass Rate | Support Status |
|---|---|---|---|
| Python | 36 | 94.4% (34/36) | Supported (`>= 85%`) |
| JavaScript | 35 | 97.1% (34/35) | Supported (`>= 85%`) |
| TypeScript | 27 | 100.0% (27/27) | Supported (`>= 85%`) |
| Java | 27 | 85.2% (23/27) | Supported (`>= 85%`) |
| Go | 36 | 88.9% (32/36) | Supported (`>= 85%`) |
| C | 34 | 91.2% (31/34) | Supported (`>= 85%`) |
| **C++** | **37** | **83.8% (31/37)** | **Experimental (`< 85%`)** |

- **Boundary rule**: Nested functions, closures, and inline lambdas (`lambda`, `arrow_function`, `function_expression`, `lambda_expression`) are **not** traversed inside their enclosing function's count.
- **Included decision points**: `if`/`elif`/`else if`, `for`/`while`/`do`, `switch case` (excluding `default:` without condition), `except`/`catch` clauses, `&&`/`||` (`and`/`or` in Python), ternary conditionals (`?:` and Python `a if c else b`), and Python comprehension `if` clauses. Optional chaining (`?.`) and C++ stream `&&`/`||` macros inside unevaluated branches follow AST operator nodes.
- **Expected differences vs baselines**:
  - **Radon (Python)**: RepoLens isolates nested `def` helpers (`def cli()` inside tests) and excludes Python comprehension `for_in_clause`, aligning closely with Lizard on Python repositories while Radon aggregates nested closure decision points into enclosing functions and counts `for_in_clause`. See [results/phase2/tables/T5_complexity_agreement.csv](file:///c:/Users/REVANTH%20VISHNU%20REDDY/Desktop/Repolens/results/phase2/tables/T5_complexity_agreement.csv) and [results/phase2/FINDINGS.md](file:///c:/Users/REVANTH%20VISHNU%20REDDY/Desktop/Repolens/results/phase2/FINDINGS.md) for measured correlations.
  - **Lizard (Polyglot)**: Lizard token-parses branches across C/C++/JS/TS/Python/Go and differs slightly on ternary expressions and multi-line annotations; see `T5_complexity_agreement.csv` for measured per-language agreement.

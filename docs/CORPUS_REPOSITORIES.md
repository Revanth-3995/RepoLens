# RepoLens Corpus Repositories & Training Contributions

RepoLens uses a curated corpus of **42 pinned open-source repositories** across **7 programming languages** (`corpus/manifest.yaml`). Rather than a single external dataset, these real-world codebases provide the ground-truth ASTs, dependency graphs, retrieval benchmarks, and weak-supervision training data used to train and evaluate RepoLens.

## How Splits & Roles Contribute to Training

- **`train` (`ml_fold: 0–4`)**: 22 repositories split into 5 cross-validation folds (`TRAINVAL`) used to train and tune the learned ranker and retrieval weights.
- **`weak_only`**: 12 repositories used exclusively for weak-supervision training signal generation (`corpus/weak/`) without contaminating held-out test benchmarks.
- **`test` (`eval_role: heldout`)**: 8 held-out repositories (`rich`, `typer`, `axios`, `ky`, `javapoet`, `cobra`, `libuv`, `spdlog`) reserved for unbiased final evaluation.
- **Stress & Edge-Case Repositories**:
  - `attrs` & `sinon` (`stress: dynamic`): Test resilience against metaprogramming, decorators, and monkey-patching.
  - `spdlog` & `fmt`: Test C++ preprocessor/macro-heavy parsing and partial-parse degradation.
  - `zod`, `date-fns`, `nlohmann-json`, `fastapi`: Test large-scale (`90k–140k` LOC) indexing, type systems, and graph scalability.

---

## Complete Repository List (42 Repositories)

### Python (7 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **click** | `pallets/click` | CLI framework | 31,000 | `train` (Fold 1, `dev`) | Clean decorator-heavy command trees and nested option/argument call chains for Python AST & call-graph training. |
| **httpx** | `encode/httpx` | HTTP client | 28,000 | `train` (Fold 2, `heldout`) | Async/sync dual-path architecture, transport abstractions, and type-annotated class hierarchies. |
| **rich** | `Textualize/rich` | Terminal UI | 60,000 | `test` (`heldout`) | Held-out test repo with rich OOP rendering pipelines, protocols, and deep module hierarchies. |
| **fastapi** | `fastapi/fastapi` | Web framework | 90,000 | `weak_only` (`heldout`) | Large-scale Python codebase with dependency injection, Pydantic integration, and router/endpoint patterns for weak-supervision training. |
| **pytest-dev** (`pluggy`) | `pytest-dev/pluggy` | Plugin system | 8,000 | `train` (Fold 3, `dev`) | Compact, focused hook-specification and plugin-registration patterns for dense symbol-resolution training. |
| **typer** | `fastapi/typer` | CLI framework | 20,000 | `test` (`heldout`) | Held-out test repo combining `click` wrapping with Python type-hint introspection. |
| **attrs** | `python-attrs/attrs` | Metaprogramming | 22,000 | `weak_only` (`heldout`, `stress: dynamic`) | Stress-tests dynamic class generation and decorator metaprogramming where static AST resolution faces edge cases. |

### JavaScript (7 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **commander** | `tj/commander.js` | CLI framework | 20,000 | `weak_only` (`heldout`) | CommonJS/ESM CLI option parsing and fluent builder chains for JS weak-supervision data. |
| **express** | `expressjs/express` | Web framework | 21,000 | `train` (Fold 3, `dev`) | Classic Node.js middleware routing, prototype/mixin patterns, and dynamic `req`/`res` dispatch. |
| **chalk** | `chalk/chalk` | Terminal styling | 1,500 | `weak_only` (`heldout`) | Small, high-signal JS utility library for fast sanity checks and lightweight weak-supervision samples. |
| **axios** | `axios/axios` | HTTP client | 22,000 | `test` (`heldout`) | Held-out test repo with adapter patterns, interceptors, and cross-environment (Node/browser) module resolution. |
| **yargs** | `yargs/yargs` | CLI framework | 20,000 | `train` (Fold 4, `dev`) | Modular JS/TS-interop argument parsing and command-handler registration patterns. |
| **koa** | `koajs/koa` | Web framework | 6,000 | `weak_only` (`heldout`) | Minimal async/await middleware composition (`compose`) for JS control-flow and Q&A training. |
| **sinon** | `sinonjs/sinon` | Mocking & testing | 35,000 | `train` (Fold 0, `dev`, `stress: dynamic`) | Stress-tests dynamic monkey-patching, spies, stubs, and runtime property wrapping in JavaScript. |

### TypeScript (6 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **zod** | `colinhacks/zod` | Schema validation | 130,000 | `weak_only` (`heldout`) | Large-scale TypeScript codebase with complex generics, type inference, and union/schema hierarchies. |
| **hono** | `honojs/hono` | Web framework | 65,000 | `train` (Fold 4, `dev`) | Modern multi-runtime TS web framework with router adapters, middleware, and clean TypeScript module boundaries. |
| **immer** | `immerjs/immer` | State management | 12,000 | `train` (Fold 1, `heldout`) | Proxy-based immutability engine with focused core/plugin separation for TS symbol & call tracing. |
| **zustand** | `pmndrs/zustand` | State management | 10,000 | `train` (Fold 0, `dev`) | Compact TS/React store patterns testing barrel exports, hooks, and middleware composition. |
| **ky** | `sindresorhus/ky` | HTTP client | 5,000 | `test` (`heldout`) | Held-out test repo representing clean, modern ESM TypeScript with Fetch wrappers and retry logic. |
| **date-fns** | `date-fns/date-fns` | Date utilities | 140,000 | `weak_only` (`dev`) | Very large, highly modular utility library (hundreds of small files) testing file-tree indexing and BM25F/ranker scaling. |

### Java (6 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **gson** | `google/gson` | JSON serialization | 46,000 | `train` (Fold 4, `heldout`) | Classic Java reflection/type-adapter architecture with deep inheritance and interface hierarchies. |
| **javapoet** | `square/javapoet` | Code generation | 11,000 | `test` (`heldout`) | Held-out Java test repo with builder patterns, AST-like code emission, and clean package structure. |
| **spark** | `perwendel/spark` | Web microframework | 13,000 | `train` (Fold 1, `heldout`) | Java route registration, embedded server lifecycle, and functional-interface callbacks. |
| **picocli** | `remkop/picocli` | CLI framework | 60,000 | `weak_only` (`dev`) | Annotation-driven Java CLI parser providing dense class/annotation/method relationships for weak training. |
| **moshi** | `square/moshi` | JSON serialization | 28,000 | `train` (Fold 2, `heldout`) | Modern Java/Android serialization library with adapter factories and codegen/reflection paths. |
| **retrofit** | `square/retrofit` | HTTP client | 40,000 | `train` (Fold 0, `dev`) | Interface-driven Java HTTP client with dynamic proxies, call adapters, and converter pipelines. |

### Go (6 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **cobra** | `spf13/cobra` | CLI framework | 15,000 | `test` (`heldout`) | Held-out Go test repo with command trees, flag bindings, and idiomatic Go package layout. |
| **chi** | `go-chi/chi` | HTTP router | 11,000 | `train` (Fold 1, `dev`) | Lightweight Go HTTP router with composable middleware chains and interface-based routing. |
| **gin** | `gin-gonic/gin` | Web framework | 22,000 | `weak_only` (`heldout`) | High-traffic Go web framework with context pooling, radix-tree routing, and rendering engines. |
| **testify** | `stretchr/testify` | Testing framework | 21,000 | `train` (Fold 0, `heldout`) | Go assertion, suite, and mock packages testing struct embedding and interface satisfaction. |
| **zap** | `uber-go/zap` | Logging | 28,000 | `train` (Fold 3, `heldout`) | Performance-oriented Go codebase with custom encoders, buffer pools, and layered core/sugar APIs. |
| **viper** | `spf13/viper` | Configuration | 12,000 | `train` (Fold 2, `dev`) | Go config management integrating file watchers, env vars, and multi-format unmarshaling. |

### C (5 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **cjson** | `DaveGamble/cJSON` | JSON parser | 17,000 | `weak_only` (`heldout`) | Compact ANSI C parser testing header/source pairing, pointer-based structs, and C macro handling. |
| **sds** | `antirez/sds` | Strings library | 2,000 | `weak_only` (`heldout`) | Minimal C library testing inline functions, header declarations, and low-level memory helpers. |
| **jansson** | `akheron/jansson` | JSON library | 25,000 | `train` (Fold 1, `dev`) | Multi-file C library with clear public/private headers, reference counting, and error-handling conventions. |
| **llhttp** | `nodejs/llhttp` | HTTP parser | 18,000 | `train` (Fold 0, `dev`) | State-machine C parser testing generated C code, function pointers, and callback tables. |
| **libuv** | `libuv/libuv` | Async I/O | 75,000 | `test` (`heldout`) | Held-out C test repo with platform-specific subdirectories (`unix/`, `win/`), event loops, and conditional compilation. |

### C++ (5 Repositories)

| Repository | Source | Domain | ~LOC | Split / Fold | What It Offers to RepoLens Training & Evaluation |
| :--- | :--- | :--- | ---: | :--- | :--- |
| **fmt** | `fmtlib/fmt` | Formatting library | 62,000 | `train` (Fold 4, `heldout`) | Template-heavy and macro-rich C++ library used to tune C++ AST parsing and template symbol extraction. |
| **doctest** | `doctest/doctest` | Testing framework | 39,000 | `train` (Fold 3, `dev`) | Single-header C++ framework testing macro expansion and large single-file symbol density. |
| **nlohmann-json** | `nlohmann/json` | JSON library | 120,000 | `weak_only` (`heldout`) | Large modern C++ codebase with heavy templates, namespaces, and operator overloading. |
| **spdlog** | `gabime/spdlog` | Logging | 35,000 | `test` (`heldout`) | Held-out C++ test repo serving as a documented macro-partial stress test (verifies graceful degradation under heavy macros). |
| **yaml-cpp** | `jbeder/yaml-cpp` | YAML parser | 28,000 | `train` (Fold 2, `dev`) | Standard multi-file C++ library with clean `.h`/`.cpp` separation, class hierarchies, and exception handling. |

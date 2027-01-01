# Development ground truth review

The original questions and original expectations are read unchanged from
`REPOLENS_PHASE_4_EVIDENCE/data/ask_48q_eval.json`. The source anchors in
`HISTORICAL` and `EXTRA` identify the local files inspected for this review.
The checks below summarize the source evidence used to construct the rubric.
They are development judgments, not an independent external annotation.

| Question | Source review |
|---|---|
| Q01 | `python/auth.py` defines `authorize_request` at lines 28–33. |
| Q02 | `python/auth.py` defines `TokenVerifier`, including `__init__` and `verify`. |
| Q03 | `python/service.py` calls `authorize_request` inside `handle_api_call`. |
| Q04 | `python/auth.py` constructs `TokenVerifier`, calls `verify` and `digest_payload`. |
| Q05 | `authorize_request` calls `digest_payload`; `handle_api_call` calls authorization and the demo test calls the handler. |
| Q06 | `python/service.py` defines `test_authorize_request_demo` and calls the handler. Coverage is indirect static linkage. |
| Q07 | The handler checks the route and returns a denial or an allow response using authorization results. |
| Q08 | Seed the conversation with `authorize_request`; the handler is its direct caller. |
| Q09 | `TokenVerifier` checks a prefix and token body in `python/auth.py`. No PostgreSQL or Redis use is shown. |
| Q10 | The bundled README and Python, Go and JavaScript files describe a small multilingual example. |
| Q11 | `scripts/docs.py` defines `verify_readme`. A substring match does not establish a unique `verify` target in Typer core. |
| Q12 | `typer/utils.py` defines `get_params_from_function`. |
| Q13 | `typer/core.py` defines `TyperArgument`. |
| Q14 | `typer/main.py` defines the `Typer` CLI builder class. |
| Q15 | `pyproject.toml` declares `typer.cli:main`; `typer/cli.py` defines `main`, and `typer/main.py` provides the application API. |
| Q16 | Core implementation is under `typer/`, including `main.py`, `core.py` and models; `docs_src/` and `tests/` serve different roles. |
| Q17 | Several `main` methods and functions exist. `typer/cli.py` contains the CLI function. Ask which definition is intended. |
| Q18 | `typer/main.py` calls `get_params_from_function` from multiple functions including `get_callback`. |
| Q19 | `typer/main.py:except_hook` references the original hook, `rich_utils.get_traceback` and `traceback.TracebackException` on different paths. |
| Q20 | Complexity is an AST metric over the indexed population. The source contains substantial implementations in `typer/main.py` and `typer/core.py`; rankings depend on the metric. |
| Q21 | No exact `GraphQLSubscriptionResolver` definition was found in the Typer implementation. |
| Q22 | Typer builds Python CLIs using type annotations and Click, as described by its README and implementation. |
| Q23 | `lib/express.js` defines `createApplication`. |
| Q24 | `createApplication` uses `mixin`, `EventEmitter.prototype`, `Object.create` and `app.init()`. `app.handle` occurs inside the returned app closure. |
| Q25 | The created callable delegates to `app.handle`, mixes in prototypes, sets request/response prototypes, then initializes the app. |
| Q26 | `lib/application.js` calls `tryRender` from the render implementation. |
| Q27 | `index.js` exports `lib/express`, which defines `createApplication`. |
| Q28 | `lib/` contains the application, request, response and view implementations; examples and tests are separate. |
| Q29 | Seed with `createApplication`; `lib/express.js` contains mixin, prototype creation and initialization. |
| Q30 | The app delegates request handling through `app.handle`; routing methods connect to the router. |
| Q31 | No exact `DjangoMiddlewareAdapter` definition was found in Express implementation. A similarly named example is unrelated. |
| Q32 | `gin.go` defines the package function `New`, which constructs an engine. |
| Q33 | `Engine.Run` in `gin.go` resolves the address and calls the HTTP server's `ListenAndServe`. |
| Q34 | `Default` calls `New` in `gin.go`; tests also construct engines with `New`. |
| Q35 | `Engine.RunQUIC` calls `http3.ListenAndServeQUIC` in `gin.go`. |
| Q36 | `tree.go` and `context.go` contain substantial routing and context logic. Ranking requires a specified complexity metric. |
| Q37 | `gin_test.go`, `routes_test.go` and `context_test.go` exercise Gin code. Static links cannot establish runtime coverage. |
| Q38 | Gin is a Go HTTP web framework, as described by its README and `gin.go`. |
| Q39 | `src/repolens/pipeline.py` defines `index_codebase`. |
| Q40 | Call sites include CLI, UI jobs/server and evaluation runner code. Tests also call the pipeline. |
| Q41 | `answer_question` is called by the UI server and CLI and by tests. Dependency and direct-call questions can differ. |
| Q42 | `src/repolens/ui/jobs.py` defines `IndexJobManager`. |
| Q43 | Multiple `get_view` methods exist. The specific class or file must be established. |
| Q44 | `graph/ir.py` defines records imported by graph, store, resolve and other modules. Impact requires actual dependency evidence. |
| Q45 | `retrieve/bm25.py` implements BM25F and `retrieve/systems.py` combines graph and retrieval signals. Search modes differ. |
| Q46 | The pipeline connects ingestion, adapters, graph construction and resolution, storage and retrieval to Ask and UI. |
| Q47 | The native indexing pipeline is offline. Optional external integrations do not establish default transmission to OpenAI. |
| Q48 | Seed with `index_codebase`; its implementation orchestrates discovery, graph construction, resolution and SQLite storage. |

Additional questions are recorded with their source anchors in the runner and
result JSON. Source anchor existence is checked automatically. The anchors are
leads for manual review, and a matching source fragment alone does not establish
all claims in an answer.

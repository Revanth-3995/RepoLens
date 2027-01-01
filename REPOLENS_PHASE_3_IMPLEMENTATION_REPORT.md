# RepoLens Phase 3 implementation report

## Summary

Studio now groups work around Overview, Explore, Ask and Analyze, with Docs and Learn as secondary destinations. Repository intake presents one source panel at a time. Source references open a full-file inspector with highlighted lines and contextual actions. The command palette supports keyboard navigation and restores focus.

## Architecture and compatibility

The existing FastAPI, static JavaScript and CSS architecture remains in place. Existing tab destinations and APIs are retained for compatibility. Source reading is shared by comprehension cards, explanations and lessons through `comprehend/source.py`. The interface reuses existing retrieval and analysis services. Optional AI is restricted to loopback destinations, with proxy and redirect handling disabled for model requests.

## Repairs

- Corrected dependency-rule observation fields, duplicate-rule window handling, quiz scheduling keys and findings cache filtering.
- Extended staleness detection to added files and aligned Git impact fields.
- Fixed learning data rendering, source inspector visibility, graph listener cleanup and navigation races.
- Applied remote access token checks consistently and hardened local model URL validation.
- Included macro options in parse cache keys and added explicit Python package re-export lookup.
- Fixed SQLite read-only URI handling for paths containing characters such as `#` and `%`.

## Files

Phase 3 changes span `src/repolens/ui/` (server, security, intake and static assets), `src/repolens/learn/` (rules, quiz, impact and lessons), `src/repolens/ask/`, `src/repolens/comprehend/`, `src/repolens/resolve/`, `src/repolens/store/parse_cache.py` and `src/repolens/pipeline.py`. Regression tests live under `tests/unit/` and browser probes under `tests/browser/`. The Studio guide and security guide were updated. The workspace already contained uncommitted changes, including Ask, website and test work. These were preserved.

## Validation

An independent review of the workspace screenshot identified an incorrect Overview breadcrumb and a permanently visible empty Source Inspector. Both were corrected, and empty entry-point guidance was added.

- Doctor, verbose version, evaluation guard, split verification and content verification completed successfully.
- Ruff was run across src and tests. The initial unused-variable finding and browser probe import ordering were corrected.
- Mypy initially reported 174 errors across 18 files. After targeted type corrections it reported 170 errors across 16 files, including missing optional research dependencies. The full type check remains failing.
- Full pytest collection stopped on missing NumPy. A run excluding the three NumPy-dependent collection modules reached the suite and reported five failures. A targeted rerun of the 100-KLOC latency test passed at 219.27 ms p95 after a concurrent run measured 327.2 ms against a 300 ms budget.
- A resolver scope-matching change was reverted after isolating its effect on the feature invariance test. The targeted invariance test then passed. The final run with the same three collection exclusions reported three failures, two paper tests requiring Matplotlib and a Git local clone failure in the sandbox. The frozen evaluation artifacts were left untouched.
- Targeted source/cache and local-model security tests passed. Browser results and coverage are in the browser validation report.

## Large repository

The isolated Typer index contained 784 files, 4,187 nodes and 38,211 edges. Indexing took 21.38 seconds. On this machine the retrieval index built in 3.449 seconds, the sample BM25F query took 0.002 seconds, graph adjacency took 0.137 seconds, layer inference took 0.065 seconds and findings analysis took 5.454 seconds for 2,151 findings. These are single local measurements. See the JSON files in the evidence directory.

## Limitations and recommendations

Full optional-dependency testing remains outstanding. The existing resolver still has incomplete scope matching, namespace handling and background-index option support. The shared source reader reduces duplication, while language-specific explanation and flow analyses remain separate. Browser coverage and credential-dependent operations have limits documented in the validation report. Install the research extras and run the complete suite in a normal development environment before release.

## Relevant working-tree files

This list includes files already modified when work began.

- `README.md`
- `REPOLENS_PHASE_3_BROWSER_VALIDATION.md`
- `REPOLENS_PHASE_3_FEATURE_MAPPING.md`
- `docs/SECURITY.md`
- `docs/UI_GUIDE.md`
- `src/repolens/ask/answer.py`
- `src/repolens/ask/explainer.py`
- `src/repolens/ask/hybrid_rag.py`
- `src/repolens/ask/ollama_client.py`
- `src/repolens/ask/router.py`
- `src/repolens/ask/rules.yaml`
- `src/repolens/comprehend/cards.py`
- `src/repolens/comprehend/source.py`
- `src/repolens/learn/explain_function.py`
- `src/repolens/learn/impact.py`
- `src/repolens/learn/quiz/engine.py`
- `src/repolens/learn/rules/engine.py`
- `src/repolens/pipeline.py`
- `src/repolens/resolve/native_provider.py`
- `src/repolens/resolve/symbol_table.py`
- `src/repolens/retrieve/stoplists.json`
- `src/repolens/store/parse_cache.py`
- `src/repolens/ui/intake.py`
- `src/repolens/ui/security.py`
- `src/repolens/ui/server.py`
- `src/repolens/ui/static/app.js`
- `src/repolens/ui/static/graph.js`
- `src/repolens/ui/static/index.html`
- `src/repolens/ui/static/learn.js`
- `src/repolens/ui/static/studio.js`
- `src/repolens/ui/static/style.css`
- `src/repolens/ui/static/tokens.css`
- `src/repolens/ui/static/website.css`
- `src/repolens/ui/static/website.html`
- `src/repolens/ui/static/website.js`
- `src/repolens/ui/storage.py`
- `tests/browser/phase3_analysis_probe.py`
- `tests/browser/phase3_browser_probe.py`
- `tests/browser/phase3_large_probe.py`
- `tests/unit/test_phase3_ollama_security.py`
- `tests/unit/test_phase3_source.py`
- `tests/unit/test_qa.py`
- `tests/unit/test_transformation_features.py`
- `tests/unit/test_ui.py`
- `tests/unit/test_ui_github.py`

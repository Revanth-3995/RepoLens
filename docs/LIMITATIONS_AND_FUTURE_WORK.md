# Limitations and Future Work

## Current Technical Limitations

1. **Dynamic Dispatch, Reflection, and Framework DI:**
   Static tree-sitter grammars and intra-repository scope bindings cannot resolve runtime `getattr()`, `importlib`, JS/TS computed property lookups, reflection, or Spring/Guice dependency-injection graphs without executing or symbolically evaluating target code (`calls` resolved rates: `21.3%` JS, `18.5%` TS, `22.3%` Java).
2. **C/C++ Preprocessor Macros and Template Metaprogramming:**
   Without a full compiler frontend and preprocessor expansion, heavy `#define` macro chains and SFINAE/template specializations leave `58.8%` of C++ call sites `unresolved` and `22.4%` `ambiguous`. Partial `compile_commands.json` `-I` support partially mitigates include path misses only when compilation databases exist.
3. **Dense Baseline Model Constraints (`B5`):**
   `B5` runs `intfloat/e5-small-v2` locally under strict zero-network, CPU-only, MIT/open-licence constraints (`docs/DECISIONS.md` `D-3-02`, `docs/EVAL_PROTOCOL.md` §10). Because it is a general English/text embedder rather than a specialized code bi-encoder, `B5` provides a conservative lower bound for dense neural retrieval.
4. **Pending External Human Evaluation:**
   Phase 2 held-out gold edge annotations, Phase 3/4 human QA labels (`bench/labels/final.jsonl`), and Phase 5 `E8` audit verdicts are externally authored by the project team; until completed, final `--stage final` evaluation remains cryptographically locked (`bench/test_access.log` = 0 bytes).
5. **Localhost Environment Gaps Verified on Build Host:**
   TeX compilation (`pdflatex`/`latexmk`), container builds (`Docker`), Graphviz (`dot`), and headless browser screenshots (`Playwright`) are cleanly bypassed/degraded with programmatic verification (`repolens paper check`, matplotlib vector diagrams, synchronous ASGI UI integration tests).

## Future Work

- **Selective Compiler/LSIF/SCIP Ingestion:** Optional offline ingestion of pre-computed compiler/SCIP index dumps as an additional Phase 2 `ResolutionProvider` plugin while preserving non-execution guarantees.
- **Inter-Procedural Dataflow Slicing:** Bounded intra-procedural dataflow (`taint` / type narrowing on local SSA assignments) to shrink JS/Python/TS dynamic resolution gaps.
- **Cross-Language FFI & RPC Edges:** Typed bindings across ctypes/cgo/JNI/REST contracts (e.g., matching bundled `demo_repo` Python handler calls to JS client endpoints).
- **Code-Specialized Small Open-Weight Bi-Encoders:** Adding a benchmark comparison against verified open-weight local code embedders (`<150M` parameters) under identical quantization/CPU budgets.
- **Usability Study Execution (`O21`):** Running the prepared 12-participant comprehension pilot (`docs/usability_pilot/`) comparing Ctrl+F/grep workflows against the offline RepoLens UI + `O17` evidence bundles.

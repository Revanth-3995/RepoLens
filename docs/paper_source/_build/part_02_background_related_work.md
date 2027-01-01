# 2. Background and Related Work

This section situates RepoLens across twelve families of code-search, static-analysis, ranking, dataset, and program-comprehension tools. Consistent with our bibliography integrity protocol (`paper/REFS_TODO.md`, Rule 0.4), empirical descriptions of baselines integrated into the RepoLens workspace (`ripgrep`, `Universal Ctags`, `tree-sitter`, `lizard`, `radon`, `PyCG`, `Aider`, `e5-small-v2`, `LightGBM`, `scikit-learn`, `SWE-bench`, `BM25`, `PageRank`) and reference inspirations documented in `THIRD_PARTY.md` (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) cite directly observed workspace files and evaluation logs, whereas external systems not mirrored or documented in repository files are marked `[TODO-VERIFY]` and undocumented external figures are recorded explicitly as *"not found in reviewed workspace sources"* (noting that absence from reviewed workspace sources does not imply absence in the external literature: *"not found in sources $\neq$ absent"*).

---

## 2.1 Family 1: Lexical Search Tools (`grep`, `ripgrep`, `OpenGrok`, `Zoekt`)

**What they do and how.** Lexical search tools locate textual patterns or regular expressions directly over repository source files. Standard POSIX/GNU `grep` `[TODO-VERIFY]` and `ripgrep` (`rg` 16.0.0 `[ripgrep]`, MIT/Unlicense) scan files line by line using finite-automaton regular-expression engines, memory-mapped I/O, SIMD byte scanning, and `.gitignore` filtering without constructing abstract syntax trees (ASTs) or dependency graphs. Code-search servers such as `OpenGrok` `[TODO-VERIFY]` and `Zoekt` `[TODO-VERIFY]` pre-build inverted trigram or n-gram/symbol postings indexes (combining `ctags` token hints where configured) to serve sub-second web/RPC queries over large multi-repository mirrors.

**Reported scope in workspace sources.** In our workspace, `ripgrep` 16.0.0 is executed directly on identical file lists as a regex symbol-line scanner (`src/repolens/eval/tools/ripgrep_wrapper.py`) and as a single-query CLI scan baseline (`src/repolens/eval/retrieval/runner.py`). Author-published external benchmark numbers for `grep`, `OpenGrok`, and `Zoekt` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `ripgrep` and RepoLens respect `.gitignore` rules, operate offline without executing target code, and return file paths and line numbers. However, `ripgrep` produces transient matched lines with no persistent graph, no AST scope awareness (e.g., matching keywords inside strings/comments unless filtered, and missing multi-line C/C++ signatures), no call/import resolution, and no complexity metrics. Indexed trigram engines (`OpenGrok`, `Zoekt`) amortize repeated text queries via persistent postings, similar in spirit to RepoLens's cached `BM25`/`BM25F` index (`B1`/`B2`), yet they do not construct a typed multi-edge `CALLS`/`INHERITS`/`IMPLEMENTS`/`TESTS` Graph IR or compute AST decision-point counts.

---

## 2.2 Family 2: Symbol Indexers (`Universal Ctags`, `tree-sitter` tags, `SCIP`, `Sourcegraph`)

**What they do and how.** Syntactic taggers (`Universal Ctags` 6.1.0 `[ctags]`, GPL-2.0; raw `tree-sitter` tags `[treesitter]`, MIT) parse individual source files into flat tag tables `(name, file, line, kind, signature?)`. `Universal Ctags` uses hand-written per-language token parsers supporting dozens of languages and emits NDJSON records under `--output-format=json`, including macros, variables, struct fields, and forward prototypes (`eval/tools/ctags_wrapper.py`). Raw `tree-sitter` tags execute S-expression or node-type captures on concrete syntax trees (`eval/tools/ts_defs_wrapper.py`) with error recovery on partial syntax. Compiler-backed cross-reference protocols such as `SCIP` (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang` `[TODO-VERIFY]`, probed in `src/repolens/eval/tools/scip_wrapper.py`) and `Sourcegraph` code navigation `[TODO-VERIFY]` invoke language compilers or semantic type-checkers (`tsc`, `clangd`, `go/packages`, JVM/Python type analyzers) to emit precise definition-occurrence (`symbol`, `definition`, `reference`) triples.

**Reported scope in workspace sources.** Workspace metadata (`results/phase2/tables/T10_tool_availability.csv`) confirms `Universal Ctags 6.1.0` and bundled `tree-sitter` (`0.25.2`) are available and measured across all 42 repositories, whereas all five `scip-*` indexers (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang`) are unavailable on the host (`NOT-RUN`). Author-published numbers for `SCIP` and `Sourcegraph` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens shares `tree-sitter` CST parsing with `tree-sitter` tags and shares multi-language symbol extraction with `ctags`. Unlike `ctags` and `tree-sitter` tags, RepoLens enforces a uniform seven-language function extraction policy (excluding anonymous inline lambdas, binding assigned JS/TS arrow functions, and deduplicating C/C++ prototypes vs. definitions), records byte-exact `SourceReader` spans verified by SHA-256, resolves intra-repo calls/imports/inheritance/interfaces/tests into a persistent SQLite WAL schema, and computes per-function cyclomatic complexity. Conversely, `SCIP` indexers rely on real compiler toolchains and build environments to achieve high semantic resolution on typed constructs (e.g., C++ templates and TS generics) where RepoLens's build-free AST resolver remains partial or `experimental` (`docs/LANGUAGE_SUPPORT.md`).

---

## 2.3 Family 3: Reference-Graph Ranking (`Aider` Repo Map)

**What they do and how.** `Aider` `[aider]` constructs a file-and-symbol repository map for LLM context budgeting by parsing symbol definitions with `tree-sitter` tags, scanning identifier references across files, forming a directed file-reference multigraph weighted by reference frequency and inverse identifier-commonality, and running Personalized PageRank (`networkx.pagerank`) biased toward chat focus files to select high-centrality definitions (`src/repolens/eval/tools/aider_wrapper.py`).

**Reported scope in workspace sources.** Because `aider-chat` requires an LLM/chat environment and was unavailable offline (`T10_tool_availability.csv`: `aider_chat,False,unavailable`), the team implemented a faithful deterministic graph-only analogue (`aider_style` via `networkx 3.7` in `aider_wrapper.py`, plus `B4a` in `src/repolens/retrieve/systems.py`) measured across all 42 repositories (`eval_efficiency_final.json`). Author-reported numbers from upstream `Aider` documentation are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `Aider`'s repo map and RepoLens use `tree-sitter` offline and apply Personalized PageRank ($\alpha = 0.85$). The critical distinction lies in granularity and edge semantics: `Aider` builds an unlabelled *file-level* co-reference graph from untyped identifier occurrences (filtering identifiers defined in $> 20$ files) and assigns every symbol inside a file the same file-level PageRank score (`aider_wrapper.py:143-145`). RepoLens builds a *function-and-class-level* typed graph separating `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, and `TESTS` with explicit `resolved` / `ambiguous` / `unresolved` / `dynamic` status, projects PPR onto individual functions (`B4`), feeds 14 typed graph features ($x_G$) into supervised learning-to-rank (`B7`), and isolates file-level PPR (`file_ppr`) outside the frozen 41-feature schema (`O16`, `X8`).

---

## 2.4 Family 4: Static Call-Graph Generators (`PyCG`, `Jarvis`)

**What they do and how.** Static call-graph generators construct inter-procedural caller-to-callee graphs for a single target language using assignment/dataflow propagation. `PyCG` (`pycg==0.0.8` `[pycg]`, Apache-2.0) performs context-insensitive, flow-insensitive inter-procedural assignment-graph fixpoint analysis over Python modules to capture higher-order functions, decorators, class attributes, and MRO calls. `Jarvis` `[TODO-VERIFY]` is a subsequent Python call-graph generator targeting flow-sensitive / demand-driven precision improvements over `PyCG`.

**Reported scope in workspace sources.** `PyCG 0.0.8` is installed in an isolated Python 3.9 environment (`.eval_venvs/pycg`, `D-2-08`) and evaluated directly on the 13-category Python call-graph micro-benchmark (`results/phase2/raw/eval_pycg_micro.json`: $P=0.846, R=0.733, F_1=0.786$) and on all 7 Python corpus repositories (`eval_efficiency_final.json`, succeeding on `pytest-dev` and `httpx` and failing/timing out on 5 repositories). Author-reported `PyCG` macro-benchmark numbers and `Jarvis` papers/metrics are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens wraps `PyCG` as an optional Phase-2 `EdgeProvider` (`pycg_provider.py`) alongside `native` and `naive_name` in `edge_resolutions`. Unlike `PyCG` (Python-only, requires Python $\le 3.9$ runtime compatibility for v0.0.8, and times out or errors on modern Python 3.10+ syntax / large packages), RepoLens supports seven languages natively on Python 3.11+ (`3.13.3` tested) at $>10\times$ higher speed on matched Python runs, preserves non-resolved call sites with explicit `ambiguous`/`dynamic`/`unresolved` status and reason codes, and stores complexity, test links, and retrieval features in the same database. Conversely, RepoLens's `native` resolver is intra-file/binding-based rather than full inter-procedural fixpoint dataflow, so `PyCG` achieves a higher score than `native` on inter-procedural argument-passing fixtures (`arguments` micro category: `PyCG` $F_1 = 1.000$ vs. `native` $0.667$ `[src: results/phase2/tables/T6_pycg_micro.csv]`).

---

## 2.5 Family 5: Code-as-Data Platforms (`CodeQL`, `Joern / CPG`, `Semgrep`)

**What they do and how.** Code-as-data platforms compile or parse source code into queryable relational databases (`CodeQL` `[TODO-VERIFY]`), Code Property Graphs combining AST, CFG, and PDG (`Joern` `[TODO-VERIFY]`), or syntactic/semantic pattern matchers (`Semgrep` `[TODO-VERIFY]`), enabling security vulnerability scanning and custom Datalog/Scala/YAML rule queries.

**Reported scope in workspace sources.** None of `CodeQL`, `Joern`, or `Semgrep` are installed in the evaluation environment (`NOT-RUN`, Section 5.3); in particular, `CodeQL` CLI usage is governed by GitHub proprietary licence terms restricting third-party benchmarking without explicit permission, so `CodeQL` was deliberately not executed. Author-published benchmark details for `CodeQL`, `Joern`, and `Semgrep` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Like `CodeQL` and `Joern`, RepoLens materializes code into a persistent queryable database (`SQLite` WAL vs. `CodeQL` TRAP/QL DB or `Joern` CPG). Unlike `CodeQL` (which generally requires compiler build interception for C/C++/Java and carries restrictive proprietary terms) and `Joern` (JVM/Scala CPG stack focused on taint/CFG slicing rather than `BM25F`/LTR IR), RepoLens is lightweight pure Python + compiled `tree-sitter` wheels requiring zero compiler builds, integrates built-in `BM25F`/PPR/LTR retrieval (`B0`–`B8`) and `O17` natural-language evidence templates, and exports deterministic graph hashes. `Semgrep` focuses on pattern-matching rules rather than full-repository graph construction, ranking, or complexity profiles, though RepoLens's Phase-7 Improve rule engine (`learn/rules/engine.py`) implements 69 declarative static/structural rules conceptually akin to lightweight offline linters.

---

## 2.6 Family 6: Comprehension IDEs and Graph Browsers (`Understand`, `Sourcetrail`)

**What they do and how.** Dedicated static comprehension environments such as SciTools `Understand` `[TODO-VERIFY]` and the open-source `Sourcetrail` `[TODO-VERIFY]` index multi-language repositories into interactive dependency browsers, displaying callers/callees, inheritance trees, file graphs, and code metrics alongside source panes.

**Reported scope in workspace sources.** Neither `Understand` (commercial proprietary licence) nor `Sourcetrail` is installed on the host (`NOT-RUN`). Detailed author metrics and internal indexing schemas for `Understand` and `Sourcetrail` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens's localhost Studio UI (`repolens ui`), 5-level comprehension cards (`repolens explain`), interactive SVG neighbourhood graph, and architecture diagrams (`layers`, `flow`, `classes`, `cycles`, `er`) overlap conceptually with `Sourcetrail`'s graph-plus-source navigation and `Understand`'s metrics/dependency views. Key distinctions are: (i) RepoLens adds natural-language/intent-routed retrieval (`B0`–`B8`, `repolens ask`) and `O17` provenance-labelled evidence bundles (`VERIFIED` / `INFERRED` / `LIMITATION`); (ii) RepoLens is headless-CLI-primary with reproducible SHA-256 `graph_hash` snapshots and read-only perturbation views (`degrade`, `shuffled`); and (iii) RepoLens avoids proprietary licensing (`Understand`) and requires no manual compiler-database setup to produce Tier-1/Tier-2 graphs (though `Sourcetrail` via `compile_commands.json`/Clang achieved deeper C++ semantic resolution when build databases existed).

---

## 2.7 Family 7: Complexity and Metrics Tools (`lizard`, `radon`, `McCabe`)

**What they do and how.** Metrics tools compute per-function structural counts, notably McCabe cyclomatic complexity (`McCabe` `[TODO-VERIFY]`), token/parameter counts, and lines of code (`LOC`). `lizard` (`1.26.1` `[lizard]`, MIT) is a polyglot token-based analyzer covering C, C++, Java, JavaScript, TypeScript, Go, Python, and other languages via lightweight state machines (`--csv`). `radon` (`6.0.1` `[radon]`, MIT) uses Python's `ast` module (`radon cc --json`) to compute cyclomatic complexity, maintainability index, and Halstead metrics strictly for Python.

**Reported scope in workspace sources.** Both `lizard 1.26.1` and `radon 6.0.1` are installed and measured across the corpus (`eval_complexity_final.json`, `eval_efficiency_final.json`: `lizard` across 42 repos / 75,917 matched functions; `radon` across 7 Python repos / 11,827 matched functions). Upstream `McCabe` historical papers `[TODO-VERIFY]` are referenced conceptually in `docs/FEATURES.md`.

**Overlap and differences with RepoLens.** RepoLens (`src/repolens/metrics/complexity.py` + `decision_points.yaml`) computes `cyclomatic`, `max_nesting`, `branch_count`, `return_count`, `param_count`, `loc_code`, `loc_comment`, and `call_count` from the exact same `tree-sitter` parse trees used for symbol and call extraction. Unlike `lizard` and `radon`, RepoLens stores function metrics inside a unified Graph IR alongside call/import/test edges and retrieval features. Crucially, RepoLens enforces a strict `lambda_boundary_nodes` stop rule (matching `lizard` on nested closures rather than `radon`, which aggregates nested `def` helpers into enclosing functions and counts comprehension `for_in_clause`, explaining the measured Spearman $\rho = 0.880$ vs. `lizard` and $\rho = 0.425$ vs. `radon` `[src: results/phase2/raw/eval_complexity_final.json]`).

---

## 2.8 Family 8: AI Coding Assistants with Embeddings (`Copilot`, `Cursor`, `Continue`, `Cody`) — Context Only

**What they do and how.** Commercial and open-source AI coding assistants (`GitHub Copilot` `[TODO-VERIFY]`, `Cursor` `[TODO-VERIFY]`, `Continue` `[TODO-VERIFY]`, `Sourcegraph Cody` `[TODO-VERIFY]`) combine dense vector retrieval over chunked files/symbols (often augmented by `tree-sitter` chunking or `SCIP` context in `Cody`) with remote or local generative LLMs to answer codebase questions and synthesize edits.

**Reported scope in workspace sources.** None of these assistants are evaluated or executed in RepoLens; workspace documentation (`docs/ARCHITECTURE.md`, `docs/VIVA_QA.md`, `README.md`) frames them solely as motivating contrast: RepoLens deliberately rejects runtime cloud LLM dependencies (`D-1-01`), using local MIT-licensed `intfloat/e5-small-v2` `[e5small]` strictly as a conservative dense-retrieval baseline (`B5`) and pool-only ablation (`B6d`/`B8`) with `local_files_only=True`. Specific latency, index, and accuracy figures for `Copilot`, `Cursor`, `Continue`, and `Cody` are not found in reviewed workspace sources `[TODO-VERIFY]`.

---

## 2.9 Family 9: Research Systems (`LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, `RepoCoder`)

**What they do and how.** Recent repository-level code intelligence research explores graph-structured retrieval, LLM agent tool-use over code graphs, and graph-guided code completion/localization:
- Graph-backed issue-localization agents and code-graph interfaces (`LocAgent`, `RepoGraph`, `CodexGraph`, `DraCo` `[TODO-VERIFY]`);
- Retrieval and multi-granularity / dependency-aware ranking frameworks (`SpIDER`, `CoRet`, `LLmiRQ`, `GraphCoder`, `RepoCoder` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** Specific architectural specifications, graph schemas, datasets, and authors' reported accuracy numbers for `LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, and `RepoCoder` are **not found in reviewed workspace sources** `[TODO-VERIFY]`. Per Rule 0.5, we do not fabricate their experimental claims or venues from memory. At the methodological level visible from our design documents (`docs/ANALYSIS_PLAN.md`, `docs/VIVA_QA.md`), RepoLens differs from LLM-coupled graph agents by: (1) operating completely without an LLM at indexing, retrieval, ranking, or explanation time; (2) evaluating typed-graph features ($x_G$) inside a pre-registered, leakage-audited learning-to-rank ablation (`B7` vs. graph-free `B6` and shuffled placebos `C1`/`C1b`) rather than end-to-end LLM solve rates; and (3) separating `VERIFIED` / `EXTRACTED_FACT` from `INFERRED` / `STATIC_INFERENCE` in deterministic `O17` bundles.

---

## 2.10 Family 10: IR + Structure + Learning-to-Rank Bug Localization (`Shao & Smith`, `Ye et al.`, `BLUiR`, `Bench4BL`)

**What they do and how.** Classical IR-based bug localization and code retrieval combine lexical term weighting (`BM25` `[bm25]`, fielded `BM25F`), structural AST field separation (class names, method names, comments, identifiers as in `BLUiR` `[TODO-VERIFY]`), and supervised learning-to-rank (`Ye et al.` `[TODO-VERIFY]`, `Shao & Smith` `[TODO-VERIFY]`) evaluated on bug-localization benchmarks (`Bench4BL` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** `bm25` `[bm25]` (Robertson & Zaragoza) is cited in `paper/refs.bib` as the conceptual basis for `B1` (`flat_bm25`) and `B2` (`bm25f`); `BLUiR`, `Ye et al.`, `Shao & Smith`, and `Bench4BL` are not documented in workspace files `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens directly inherits the fielded `BM25F` (`B2`) and supervised LTR (`B6`–`B8` with Logistic Regression `[scikitlearn]` and LightGBM `[lightgbm]`) paradigm, extending it in four ways tailored to repository comprehension (`docs/ANALYSIS_PLAN.md`, `docs/FEATURES.md`): (1) polyglot function-level indexing across seven languages using byte-verified `SourceReader` spans rather than single-language (typically Java) bug reports; (2) explicit separation of local code attributes ($x_C$), repository context ($x_R$), and edge-view-isolated typed graph topology ($x_G$); (3) controlled counterfactual graph interventions (`C1` feature permutation, `E3` edge-kind ablations, `E4` edge dropout and cross-resolver degradation, `shuffled` Maslov–Sneppen rewiring); and (4) repository-clustered two-stage bootstrap inference rather than unclustered query-level significance testing.

---

## 2.11 Family 11: Benchmarks and Datasets (`SWE-bench`, `CodeSearchNet`, `CoSQA`, RepoLens QA)

**What they do and how.** Repository and code-retrieval benchmarks span isolated function-docstring matching (`CodeSearchNet`, `CoSQA` `[TODO-VERIFY]`) and real repository issue/patch localization (`SWE-bench` `[swebench]`, Verified 500-instance subset audited in `bench/secondary/swebench_audit.json` and `results/phase4/dev/e9.json`).

**Reported scope in workspace sources.** Workspace document `docs/VIVA_QA.md` (Q24) explains why `CodeSearchNet` and `CoSQA` are unsuitable as primary benchmarks for `RQ-B`: evaluating isolated function snippets strips away imports, callers, file hierarchies, and cross-file dependencies—the exact structural signals RepoLens investigates. For `SWE-bench Verified` (`[swebench]`, 500 instances), an empirical audit (`corpus/fetch_swebench.py`, `D-3-05`, `bench/secondary/swebench_audit.json`) found only 5 Python repositories $\le 100$ KLOC (`40` instances, below the `60`-instance P2 target), while raising the cap to $\le 350$ KLOC (`D-4-05`, `O14`, `results/phase4/dev/e9.json`) qualifies `425` instances across `11` non-test Python repositories (zero-shot `E9` clone evaluation remains pending local secondary checkouts). RepoLens therefore pairs its 42-repo polyglot `RQ-A` corpus with a 30-repo stratified human-authored QA benchmark (`22` `TRAINVAL`, `8` `TEST`, plus `12` `WEAK_ONLY` `[src: bench/splits.json]`) currently awaiting external human annotation.

---

## 2.12 Family 12: Program-Comprehension, Repository-Documentation, and Code-Education Tools (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`)

**What they do and how.** Within the workspace (`THIRD_PARTY.md` §6, `docs/FOUR_REPO_INTEGRATION_PLAN.md`, `docs/FOUR_REPO_IMPLEMENTATION_REPORT.md`), four open-source repository-comprehension and local-AI projects are explicitly documented as architectural references for Phase 6/7 and the Studio Transformation:
1. **`CodeWiki`** (`FSoft-AI4Code/CodeWiki`, MIT `[TODO-VERIFY]`): Combines hierarchical coalesced module discovery, topological dependency ordering, component-level `GraphDiff` staleness scanning, Mermaid diagrams, artifact classification, and multi-page HTML/Backstage TechDocs generation, driven in its upstream implementation by LLM doc-writing agents (`docs/IMPLEMENTATION_REPORT.md` §3).
2. **`local-ai-generate-docs`** (`handleryouth/local-ai-generate-docs`, ISC `[TODO-VERIFY]`): Computes fragile-file reverse-dependency rankings, git-diff architectural impact summaries, and structured README / 3-part file documentation headers (`write-to-beginning-files`) using local LLM prompts.
3. **`LocalRAG-Pro`** (`ethicals7s/LocalRAG-Pro`, MIT `[TODO-VERIFY]`): Provides local repository indexing, metadata-filtered retrieval, retrieval debugging/benchmarking, persistent chat sessions, and filesystem staleness watching.
4. **`LocalLLM`** (`aswinfrancis91/LocalLLM` `[TODO-VERIFY]`): Provides local Ollama model discovery (`/api/tags`), runtime parameter tuning (`temperature`, `num_ctx`, `max_tokens`), prompt presets, and LlamaIndex/ChromaDB pipelines.

Other educational program-comprehension aids (such as tutor-led walkthroughs, IDE static linters, flashcard spaced-repetition tools, or pedagogical code visualizers `[TODO-VERIFY]`) are **not** reviewed or benchmarked in workspace sources; accordingly, no unverified external tool metrics are claimed here.

**Overlap and differences with RepoLens.** RepoLens adapts the deterministic structural mechanisms from these four reference projects (hierarchical module coalescing, topological reading order, `GraphDiff` staleness, Mermaid sanitization, artifact linking, fragile-file blast radius, hybrid RRF explainability, and multi-turn chat persistence) onto its immutable `GraphIR` while **explicitly excluding** upstream LLM doc-writing agents (`CodeWiki`), destructive source-file header mutation (`local-ai-generate-docs`), redundant LlamaIndex/ChromaDB vector stores (`LocalLLM`), and desktop/PDF stubs (`LocalRAG-Pro`) (`docs/FOUR_REPO_IMPLEMENTATION_REPORT.md` §5). Unlike LLM-dependent documentation tools, RepoLens's entire Learning Workspace (`Understand`, `Improve`, `Prepare`)—including AST line narration, 11-section function lessons, 69 static rules, and 12 predict-then-reveal Leitner quiz generators—runs deterministically offline with explicit `draft-needs-review` badges and zero automated grading (`"not a grade"`). Any localhost Ollama synthesis (`ask/ollama_client.py`) remains strictly opt-in and disabled by default (`"llm": false`, blocked under `--offline`).

---

## 2.13 Cross-Family Capability Matrix, Gap Analysis (`G1`–`G4`), and Novelty Assessment

**TABLE 10.** Cross-Family Architectural Capability Overview (`●` Full, `◐` Partial, `○` Absent, `?` Not Found in Reviewed Workspace Sources).

| Family / Representative | Offline & Zero-LLM Core | No Target Exec / Build | Polyglot ($\ge 5$ langs) | Typed Multi-Edge Graph | Per-Edge Status / Uncertainty | Metrics (CCN / LOC) | Integrated Search / LTR | Evidence w/ Provenance | Byte-Identical Graph Hash | Learning / Quiz / Review Layer |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical (`ripgrep`, `OpenGrok`, `Zoekt`) | ● | ● | ● | ○ | ○ | ○ | ◐ | ○ | ○ | ○ |
| 2a. Syntactic Taggers (`ctags`, `ts-tags`) | ● | ● | ● | ○ | ○ | ○ | ○ | ○ | ○ | ○ |
| 2b. Compiler Indexers (`SCIP`, `Sourcegraph`) | ● | ○ | ● | ◐ | ○ | ○ | ◐ | ○ | ○ | ○ |
| 3. Ref-Graph Map (`Aider` repo map / `B4a`) | ◐ (`B4a`: ●) | ● | ● | ○ (file refs) | ○ | ○ | ◐ (PPR) | ○ | ○ | ○ |
| 4. Call-Graph (`PyCG`, `Jarvis`) | ● | ● | ○ (Python) | ◐ (`CALLS`) | ○ | ○ | ○ | ○ | ○ | ○ |
| 5. Code-as-Data (`CodeQL`, `Joern`, `Semgrep`) | ● | ◐ (`CodeQL`: ○) | ● | ● (CPG/DB) | ○ | ◐ | ○ | ◐ (locations) | ○ | ◐ (lint rules) |
| 6. Comprehension IDEs (`Understand`, `Sourcetrail`) | ● | ◐ | ● | ● | ○ | ◐ (`Understand`) | ◐ | ○ | ○ | ○ |
| 7. Metrics (`lizard`, `radon`) | ● | ● | ● (`lizard`) | ○ | ○ | ● | ○ | ○ | ○ | ○ |
| 8. AI Assistants (`Copilot`, `Cursor`, `Cody`) | ○ | ● | ● | ? | ○ | ○ | ◐ (dense) | ○ | ○ | ◐ (chat) |
| 9. Research LLM/Graph (`LocAgent`, etc.) | ○ | ◐ | ? | ● | ? | ? | ◐ | ? | ○ | ○ |
| 10. Bug-Loc LTR (`BLUiR`, `Ye et al.`) | ● | ● | ○ (mostly Java) | ○ / ◐ | ○ | ○ | ● | ○ | ○ | ○ |
| 12. Doc/Local-RAG Refs (`CodeWiki`, `LocalRAG-Pro`, `LocalLLM`) | ◐ (LLM-driven) | ● | ● | ◐ | ○ | ○ | ◐ (`LocalRAG`) | ◐ (citations) | ○ | ◐ (docs/wiki) |
| **RepoLens (Phases 1–7)** | **●** (Ollama opt-in off) | **●** | **● (7 langs)** | **● (7 kinds)** | **● (4 statuses)** | **●** | **● (`B0`–`B8`, RRF)** | **● (`O17`)** | **●** | **●** (not user-eval.) |

*Note:* Entries marked `?` indicate *"not found in reviewed workspace sources"* (`≠ absent`).

### Gap Analysis (`G1`–`G4`)

- **Gap G1 — Absence of unified polyglot graph + metrics + retrieval in a single build-free offline pass (Support: Strong, `MEASURED`).** Existing fast offline tools fragment into single-purpose utilities: `ripgrep` scans text, `ctags`/`tree-sitter` tags emit flat symbols, `lizard`/`radon` emit per-function complexity without dependency edges, and `PyCG` emits Python-only call graphs slowly (`24.3 s` median on 2 succeeding Python repos, failing on 5/7). None combines all four layers into one SQLite schema without compiler interception.
- **Gap G2 — Silent omission or conflation of unresolved/dynamic/partial static facts (Support: Strong, `MEASURED`).** Across 42 repositories (`666,187` call sites `[src: results/phase2/raw/eval_calls_final.json]`), static analysis without execution leaves `60.6%` of calls `unresolved`, `15.4%` `ambiguous`, and `0.6%` `dynamic`, while C/C++ macro headers yield `21.7%` (C) to `49.5%` (C++) partial-parse file rates (`T1_corpus_summary.csv`). Existing taggers and LLM summaries rarely attach explicit per-edge confidence, reason codes (`MACRO`, `BUILTIN_OR_STDLIB`, `EXTERNAL_PACKAGE`, `REFLECTION`), or `PARTIAL_PARSE` warnings to downstream outputs.
- **Gap G3 — Unseparated structural vs. lexical vs. expansion effects in code retrieval (Support: Designed / `IMPLEMENTED+SYNTHETIC-ONLY`, `PENDING-HUMAN-LABELS` for empirical RQ-B).** Evaluating graph-augmented rankers requires isolating pure lexical matching ($x_L$), local code complexity ($x_C$), repository-context proximity ($x_R$), and typed graph topology ($x_G$) atop a fixed union pool (`A5`) with counterfactual shuffled/degraded controls (`C1`, `E3`, `E4`) and cluster-level inference.
- **Gap G4 — Lack of deterministic, provenance-tagged explanations and active-learning workflows over a shared Graph IR (Support: `IMPLEMENTED+NOT-USER-EVALUATED` for `O17`/UI/Learning; `DESIGNED` for pilot studies).** Unfamiliar or AI-generated code exposes students and onboarding engineers to unverified hallucinations when using generative explainers; grounding line narration, function lessons, static review rules, and predict-then-reveal quizzes directly on a deterministic `GraphIR` eliminates generative fabrication in core flows, though human accuracy audits (`F1`/`F2`) and learning-outcome trials (`F4`) remain pending.

### Honest Novelty Assessment

1. **System Integration (`Moderate-High`, `IMPLEMENTED+MEASURED` for core; `IMPLEMENTED+NOT-USER-EVALUATED` for product):** RepoLens does not invent new parsing algorithms (`tree-sitter`), retrieval formulas (`BM25F`, PPR, RRF), or gradient boosting (`LightGBM`). Its systems contribution integrates polyglot CST extraction, byte-verified `SourceReader` spans, multi-provider `edge_resolutions` conserving Phase-1 `edge.id`s, complexity metrics, Maslov–Sneppen / dropout `edge_views`, frozen 41-feature extraction, `O17` evidence bundles, and a unified deterministic Studio/Learning layer inside one reproducible, non-executing, offline-core architecture.
2. **Methodological Rigour (`High`, `IMPLEMENTED`):** Pre-registered `ANALYSIS_PLAN.md`, cryptographic `TEST`-split locking with `bench/test_access.log`, `O16`/`O23` feature purity audits, two-stage cluster bootstrap calibration (exposing 7.5% Wilcoxon Type-I inflation), and `repolens paper check` automated claim verification establish strict internal validity—though final scientific payoff awaits external human annotations.
3. **Experimental Comparative Breadth (`High` for `RQ-A`, `Pending` for `RQ-B` & Learning):** Measuring 7 baselines across 42 pinned repositories in 7 languages with matched file lists, scaling exponents, break-even queries, and capability-normalised Pareto analysis resolves `RQ-A`, whereas human-labelled `RQ-B`, corpus call precision, `E8` bundle audits, and `F1`/`F2`/`F4` learning audits remain `PENDING`.
4. **Resource / Artifact (`Build/Dev Ready` today; `High` once human labels complete):** The pinned 42-repo manifest, `30`-repo stratified split lock, `85` golden assertions, expanded resolver fixtures (`27`–`37` semantic cases per language), blind HTML annotation/audit packs, and deterministic content packs form a reusable offline artifact (`O22`-compliant), bounded currently by empty human question stubs (`questions: []`) and `316` `draft-needs-review` content items.

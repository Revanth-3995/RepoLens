# RepoLens: Complete Technical Source Document (v2)

> [!NOTE]
> **Document Scope and Provenance Status.** This manuscript is the comprehensive technical source document (v2) for the RepoLens research paper, authored directly from repository source code, frozen result artifacts, and pre-registered experimental protocols. No prior `PAPER_SOURCE_v1.md` file existed in `docs/` (an earlier terse LaTeX draft lives in `paper/sections/*.tex`, which this v2 source expands with full formalization, derivations, and the comparative study of Section 5). Every empirical number carries an explicit provenance tag: `[src: path]` for existing frozen results, `[calc: script -> output]` for deterministic derived calculations, `[exp: raw file]` for exploratory/post-hoc measurements strictly on `eval_role=dev` repositories, `[SYNTHETIC]` for synthetic pipeline verification, or `**[PENDING: reason]**` where human annotation is not yet complete.

---

## Table of Contents

- [1. Front Matter, Framing, and Research Questions](#1-front-matter-framing-and-research-questions)
  - [1.1 Title Options and IEEE Keywords](#11-title-options-and-ieee-keywords)
  - [1.2 Abstract](#12-abstract)
  - [1.3 Motivation and Problem Context](#13-motivation-and-problem-context)
  - [1.4 Contributions and Explicit Non-Claims](#14-contributions-and-explicit-non-claims)
  - [1.5 Research Questions and Pre-Registered Hypotheses](#15-research-questions-and-pre-registered-hypotheses)
- [2. Background and Related Work](#2-background-and-related-work)
- [3. Methods: Offline Polyglot Graph IR, Resolution, Retrieval, Ranking, and Evidence](#3-methods-offline-polyglot-graph-ir-resolution-retrieval-ranking-and-evidence)
- [4. Evaluation Methodology and Threats to Validity](#4-evaluation-methodology-and-threats-to-validity)
- [5. Comparative Study Against Offline Code-Understanding Methods](#5-comparative-study-against-offline-code-understanding-methods)
- [6. RQ-B Status, Evidence Validity, Application Vision, and Discussion](#6-rq-b-status-evidence-validity-application-vision-and-discussion)
- [7. Technical Appendices (Appendices A–O)](#7-technical-appendices-appendices-ao)
- [8. Consolidated IEEE Reference List (With Verification Status)](#8-consolidated-ieee-reference-list-with-verification-status)
- [9. Automated Self-Audit Report](#9-automated-self-audit-report)

---

# 1. Front Matter, Framing, and Research Questions

## 1.1 Title Options and IEEE Keywords

**Title Option A (Comparative and Systems Focus):**  
*RepoLens: Deterministic Offline Polyglot Code-Graph Construction, Capability-Normalised Comparison, and Evidence-Grounded Function Retrieval*

**Title Option B (Empirical Software Engineering Focus):**  
*What Static Code Graphs Buy Offline: An Empirical Comparison of RepoLens Against Lexical, Tag, Metrics, and Call-Graph Tools Across 42 Repositories*

**Title Option C (Retrieval and Provenance Focus):**  
*Typed Code Knowledge Graphs Without Execution or Language Models: Architecture, Comparative Efficiency, and Pre-Registered Evaluation of RepoLens*

**IEEE Keywords:**  
Static program analysis, code comprehension, knowledge graphs, tree-sitter parsing, polyglot dependency resolution, cyclomatic complexity, information retrieval, learning to rank, reproducibility, empirical software engineering.

---

## 1.2 Abstract

Software engineers, security reviewers, and students frequently inspect unfamiliar or machine-generated repositories in environments where network access, remote large language models (LLMs), or full build-system execution are unavailable or undesirable. Existing offline tools typically fragment across narrow roles: lexical scanners (`ripgrep`) and syntactic taggers (`universal-ctags`, `tree-sitter` tags) locate definitions rapidly without resolving cross-file calls or computing complexity; complexity analyzers (`lizard`, `radon`) omit persistent dependency graphs; and call-graph tools (`PyCG`) target single languages with substantial runtime overhead.

We present **RepoLens**, an offline, non-executing, deterministic static analysis and retrieval system that compiles polyglot codebases (Python, JavaScript, TypeScript, Java, Go, C, and C++, plus Tier-0 inventory for arbitrary text files) into a content-addressed SQLite knowledge graph (`graph_hash` reproducible across operating systems, line endings, worker counts, and incremental cache runs). Across 42 pinned open-source repositories totaling 3,274,156 lines of code (2,596,622 code LOC) `[src: results/phase2/raw/eval_efficiency_final.json]`, RepoLens indexes repositories in a median wall time of 2,291.2 ms (IQR 13,113.3 ms; 7.60 KLOC/s; 83.4 MB median peak RSS; 402.6 KB/KLOC storage) `[src: results/phase2/raw/eval_efficiency_final.json; calc: calc_efficiency_and_scaling.py -> efficiency_and_scaling.json]`. RepoLens matches 73.9% of `universal-ctags` symbols (Jaccard 0.633, 95% CI [0.557, 0.723]), 94.6% of raw `tree-sitter` tags (Jaccard 0.865, 95% CI [0.797, 0.921]), and 100.0% of Python stdlib `ast` oracle definitions (18,181/18,181), while correlating strongly with `lizard` on cyclomatic complexity ($\rho = 0.880$, exact match 90.9% across 75,917 matched functions) `[src: results/phase2/raw/eval_symbols_final.json; results/phase2/raw/eval_complexity_final.json; calc: calc_symbols_and_complexity.py -> symbols_and_complexity.json]`. Compared against offline baselines, RepoLens is 19.4$\times$ slower in median wall time than `universal-ctags` and 42.2$\times$ slower than `ripgrep` (parse+graph scope), but amortizes indexing over 14.1 queries (`B2`) relative to single-query `ripgrep` scans (`eval_retrieval_efficiency.json`) while delivering typed resolved edges, metrics, comprehension cards, and schema-validated evidence bundles.

We further document the pre-registered design (`docs/ANALYSIS_PLAN.md`) and statistical machinery for evaluating typed graph features (`FEATURE_VERSION = 1.0.2`, 41 features) in function-level retrieval (`RQ-B`) across 30 stratified benchmark repositories (22 `TRAINVAL`, 8 cryptographically locked `TEST`, plus 12 `WEAK_ONLY` repositories). Human gold annotations for held-out edge precision, human relevance labels (`RQ-B`), and evidence-bundle audit verdicts (`E8`) remain **[PENDING: external human annotation]**; synthetic validation results are reported strictly as pipeline plumbing checks and never as `RQ-B` accuracy evidence.

---

## 1.3 Motivation and Problem Context

Modern software development increasingly involves reading code that the reader did not write: inherited legacy services, third-party dependencies, cross-language microservices, and code synthesized by generative assistants. In each setting, an engineer faces four practical questions before modifying or trusting a function:
1. *Where are symbols and module boundaries defined?*
2. *Which callers, callees, class hierarchies, imports, and tests connect to a target function?*
3. *How structurally complex, deeply nested, or coupled is that function or module?*
4. *Which concrete source locations support a search result or architectural claim?*

Two dominant families of solutions leave an important operating region uncovered:
- **Cloud or LLM-powered assistants** (e.g., neural code completion and repository chat assistants) require sending proprietary or sensitive source code over a network or provisioning heavy local accelerators, exhibit non-deterministic outputs across runs, and frequently conflate syntactic observations with unverified plausibility claims.
- **Compiler-grade or server-based static platforms** (e.g., language-server indexers, build-coupled relational analyzers, and commercial comprehension IDEs) achieve high semantic precision when a working build environment, package registry, and compiler database exist, yet degrade or fail to run when dependencies are absent, build scripts are broken, or execution of untrusted code is forbidden.

RepoLens targets a strictly constrained, verifiable operating point defined by four architectural invariants (`docs/ARCHITECTURE.md`, `D-1-01`):
1. **Zero runtime network access:** Every parser grammar (`tree-sitter` 0.25.2 wheels), stoplist, decision-point rule table, evidence template, and UI asset ships locally; `repolens doctor` verifies offline initialization with network sockets blocked (`results/audit/AUDIT_REPORT.md`).
2. **Zero LLM invocation at analysis, retrieval, or explanation time:** All symbol extraction, edge resolution, ranking, comprehension cards, and natural-language statements derive from deterministic rules or classical/tabular ML over explicit features.
3. **Zero execution of analyzed code:** Target repositories are never compiled, imported into the host interpreter, or executed via test suites.
4. **Byte-level determinism and explicit uncertainty:** Repeated indexing of identical source bytes produces identical SHA-256 `graph_hash` values regardless of filesystem ordering, path separators, line endings (for coordinates and IDs), worker parallelism (`--jobs`), or incremental cache state (`ParseCache`). Wherever static syntax cannot resolve a call target without execution or compiler macro expansion, RepoLens labels the edge explicitly (`ambiguous`, `unresolved`, or `dynamic`) with diagnostic reason codes rather than guessing or silently dropping the site.

As downstream motivation (explored further in Section 6.4), this deterministic foundation enables a local, offline comprehension and interview-preparation workspace (`repolens ui`, `repolens ask`) in which students and engineers inspect unfamiliar or AI-generated code through template-grounded explanations, rule-based structural risk findings, and traceable source coordinates—with zero risk of fabricated model commentary being mistaken for observed syntax.

---

## 1.4 Contributions and Explicit Non-Claims

### Contributions (`IMPLEMENTED+MEASURED` vs. `DESIGNED` / `PENDING-HUMAN-LABELS`)

- **(C1) Deterministic, Offline, Polyglot Graph Pipeline (`IMPLEMENTED+MEASURED`):** We design and implement a five-stage pipeline (`ingest`, `parse`, `graph_build`, `resolve` + `metrics`, `store_write`) spanning seven compiled/interpreted languages (Python, JavaScript, TypeScript, Java, Go, C, and C++) plus Tier-0 inventory for arbitrary text files. The system preserves raw Phase-1 syntactic edges (`edges`) separately from Phase-2 provider predictions (`edge_resolutions`: `native`, `naive_name`, `pycg`), Phase-2 function complexity metrics (`function_metrics`), and Phase-3 read-only edge views (`edge_views`: `degrade`, `shuffled`, `kinds`). Determinism is verified across multi-worker runs (`--jobs` 1–8) and 20-commit incremental histories (`eval_incremental.json`).
- **(C2) Measured, Capability-Normalised Comparative Study (`IMPLEMENTED+MEASURED`, supplemented by `EXPLORATORY` `dev` analyses):** Across 42 pinned repositories (plus deeper edge/kind/ranking/Bland–Altman diagnostics on the 16 `eval_role=dev` repositories), we evaluate what RepoLens produces differently, how much its definitions, complexity scores, call graphs, and rankings differ from existing offline tools (`ripgrep`, `universal-ctags`, `tree-sitter` tags, `lizard`, `radon`, `PyCG`, Aider-style file PageRank, and Python `ast`), and how its runtime, memory, scaling exponents, break-even query counts, and capability coverage compare on a matched Pareto frontier.
- **(C3) Controlled Experimental Design and Tooling for Learned Graph Ranking (`IMPLEMENTED+SYNTHETIC-ONLY` for `RQ-B`, `PENDING-HUMAN-LABELS`):** We lock a 41-feature schema (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) physically isolating pure lexical (`x_L`: 8), local code/AST (`x_C`: 12), repository context (`x_R`: 7), and typed-graph topology (`x_G`: 14) features, alongside nested repo-grouped CV for Logistic Regression, LightGBM GBDT, and LightGBM LambdaMART, two-stage cluster-bootstrap inference, Holm–Bonferroni multiplicity control, Monte Carlo power calibration, and synthetic placebo/degradation plumbing checks (`E1`–`E7`, `E9`, `X1`–`X8`).
- **(C4) Leakage-Guarded Benchmark and Annotation Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS`):** We partition 42 pinned repositories into 30 benchmark repositories (22 5-fold stratified `TRAINVAL`, 8 cryptographically locked `TEST` with explicit `spdlog` C++ parse exception) and 12 `WEAK_ONLY` repositories (`bench/splits.json`), backed by blind HTML/JSONL pooling packs, dual-rater weighted $\kappa$ checks, and immutable `TEST`-access logging (`bench/test_access.log`).
- **(C5) Deterministic Evidence-Bundle Model, Multi-Level Cards, and Audit Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS` for `E8`):** We specify and implement JSON Schema-validated (`v1.0.0`) `O17` evidence bundles with two-tier lexicographic path selection (`resolved` $\to$ `possible` $\to$ `NO_RESOLVED_PATH`), strict templated statement labels (`VERIFIED`, `INFERRED`, `HEURISTIC`, `LIMITATION`; noting `docs/VIVA_QA.md` refers to these conceptually as extracted-fact vs. static-inference provenance while `OBSERVED` is reserved/unused at runtime), five-level comprehension cards (`line`, `function`, `file`, `module`, `project`) with Tarjan SCC cycle detection, a localhost CSP-hardened Explorer UI (`repolens ui`, `repolens ask`), and the pre-registered `E8` dual-auditor protocol (`O18`).

### Explicit "Not Claimed" List

To preserve strict scientific honesty, this paper explicitly **does not claim**:
1. **No `RQ-B` retrieval accuracy claim:** Zero human QA questions or relevance judgements (`bench/labels/final.jsonl`) exist at authoring time. Synthetic checks validate software plumbing only (`[SYNTHETIC]`) and provide zero empirical evidence regarding `H1`, `H1b`, `H1c`, `H2`, `H3_dense`, or `E9` transfer performance.
2. **No human-gold call/import/test edge precision claim:** Held-out manual precision annotations on sampled `CALLS`, `IMPORTS`, and `TESTS` edges remain **[PENDING: external human annotation]**; corpus-wide `resolved%` values measure resolution *coverage* (status share), not verified correctness, except on the Python micro-benchmark (`eval_pycg_micro.json`) and unit/integration resolver fixtures (`tests/fixtures/resolve/`).
3. **No `E8` evidence-validity accuracy claim:** Human audit verdicts on `O17` bundles remain **[PENDING: human E8 audit]**.
4. **No universal speed or parser completeness superiority:** RepoLens is substantially slower than single-purpose scanners (`ripgrep`, `ctags`, `tree-sitter` tags) for pure symbol lookup (Section 5.5), and its non-compiling C/C++ parser exhibits low clean-parse rates under heavy macro headers (C: `0.783`, C++: `0.505` unweighted mean clean parse rate; `spdlog` `0.1899`) while C++ Tier-2 resolution (`83.8%` on 37 fixture cases) is explicitly classified as `experimental`.
5. **No empirical learning-gain claim:** The educational comprehension and interview-preparation workflow (Section 6.4) is `DESIGNED` / partially prototyped in the UI, and the usability pilot (`docs/usability_pilot/`) has not been executed.
6. **No proprietary or large-scale code-embedding benchmark:** `B5` uses general-text `intfloat/e5-small-v2` (33.4M parameters, MIT) rather than a larger code-specialized neural encoder (Section 3.10).

---

## 1.5 Research Questions and Pre-Registered Hypotheses

We organize the paper around two overarching research questions, decomposed into three comparative questions (`RQ-A1`–`RQ-A3`, evaluated empirically in Section 5) and one pre-registered retrieval and validity question (`RQ-B`, specified in `docs/ANALYSIS_PLAN.md` and evaluated in plumbing mode in Section 6):

- **RQ-A1 (Methodological and Output Differentiation):** *How does RepoLens differ in internal representation, reference-resolution semantics, ranking, evidence provenance, determinism, and capability coverage from existing offline code-understanding methods?* (Addressed in Sections 2 and 5.1–5.3.)
- **RQ-A2 (Analysis Agreement and Semantic Consistency):** *How consistent are RepoLens's extracted definitions, cyclomatic complexity scores, call/reference edges, and graph rankings with established offline tools (`universal-ctags`, `tree-sitter` tags, `ripgrep`, `lizard`, `radon`, `PyCG`, Aider-style PageRank) and exact oracles (Python stdlib `ast`, Python call-graph micro-benchmark, and per-language resolver fixture suites), and where do structural or parse-failure divergences arise?* (Addressed in Section 5.4 and 5.6.)
- **RQ-A3 (Absolute and Capability-Normalised Efficiency):** *What are RepoLens's runtime, memory, storage footprint, size-scaling exponents, stage-level bottlenecks, parallel/incremental speedups, query break-even thresholds $Q^*$, and Pareto efficiency relative to existing offline tools?* (Addressed in Section 5.5 and 5.6.)
- **RQ-B (Pre-Registered Typed-Graph Retrieval and Evidence Validity, `docs/ANALYSIS_PLAN.md`):** *Does adding typed repository-graph features ($x_G$) to a supervised ranker improve retrieval of evidence-bearing functions on unseen repositories relative to lexical-only (`B0`–`B3`), lexical+context+structural non-graph (`B6`), and graph-diffusion baselines (`B4`/`B4a`); how much of the gain survives incomplete static analysis (`E4`); and is the gain genuinely structural (`E2`) or an artefact of candidate expansion (`E6`)?*

Following `docs/ANALYSIS_PLAN.md`, `RQ-B` specifies three confirmatory hypotheses tested under Holm–Bonferroni step-down control ($\alpha = 0.05$, primary metric `NDCG@10`, primary `A5` union pool capped at $M = 300$, end-to-end scoring `O15`, `native` edge view, primary learner locked inside `TRAINVAL` inner CV):

| Hypothesis ID | Role | Contrast | Null Hypothesis ($H_0$) | Primary Evaluation Population |
|---|---|---|---|---|
| `H1` | Confirmatory | `B7` ($L+C+R+G$) vs. `B6` ($L+C+R$) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B6}) = 0$ | 22 `TRAINVAL` OOF (primary) + 8 `TEST` (1$\times$ replication) |
| `H1b` | Confirmatory | `B7` vs. `B3` (`BM25F + 1-hop`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B3}) = 0$ | Same |
| `H1c` | Confirmatory | `B7` vs. `B4` (`BM25F + PageRank`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B4}) = 0$ | Same |
| `H2` | Secondary | Interaction contrast | $\Delta_{\text{non-id}}(\texttt{B7}-\texttt{B6}) - \Delta_{\text{id}}(\texttt{B7}-\texttt{B6}) = 0$; multi-file vs. single-file | Same (2-stage cluster bootstrap 95% CI) |
| `H3_dense` (`E7`) | Secondary | `B8` (`B7 + D`) vs. `B6d` (`B6 + D`) | $\Delta\text{NDCG@10}(\texttt{B8} - \texttt{B6d}) = 0$ | Same (`D` computed inside `A5` pool) |
| `H3` (`E8`) | Descriptive | `O17` bundle factual audit | Descriptive precision, path validity, unsupported rate, $\kappa$ (no pass/fail cutoff) | 150 stratified `TRAINVAL` OOF top-3 `B7` bundles (25% dual overlap) |

---

# 2. Background and Related Work

This section situates RepoLens across eleven families of code-search, static-analysis, ranking, and retrieval systems. Consistent with our bibliography integrity protocol (`paper/REFS_TODO.md`, Section 0.5), empirical descriptions of baselines integrated into the RepoLens workspace (`ripgrep`, `universal-ctags`, `tree-sitter`, `lizard`, `radon`, `PyCG`, `Aider`, `e5-small-v2`, `LightGBM`, `scikit-learn`, `SWE-bench`, `BM25`, `PageRank`) cite directly observed workspace files and evaluation logs, whereas external systems not mirrored or documented in repository files are marked `[TODO-VERIFY]` and any undocumented author-reported figures or implementation details are explicitly recorded as *"not found in reviewed workspace sources"* (noting that absence from reviewed workspace sources does not imply absence in the external literature: *"not found in sources $\neq$ absent"*).

---

## 2.1 Family 1: Lexical Search Tools (`grep`, `ripgrep`, `OpenGrok`, `Zoekt`)

**What they do and how.** Lexical search tools locate textual patterns or regular expressions directly over repository source files. Standard POSIX/GNU `grep` `[TODO-VERIFY]` and `ripgrep` (`rg` 16.0.0 `[ripgrep]`, MIT/Unlicense) scan files line by line using finite-automaton regular-expression engines, memory-mapped I/O, SIMD byte scanning, and `.gitignore` filtering without constructing abstract syntax trees (ASTs) or dependency graphs. Code-search servers such as `OpenGrok` `[TODO-VERIFY]` and `Zoekt` `[TODO-VERIFY]` pre-build inverted trigram or n-gram/symbol postings indexes (combining `ctags` token hints where configured) to serve sub-second web/RPC queries over large multi-repository mirrors.

**Reported scope in workspace sources.** In our workspace, `ripgrep` 16.0.0 is executed directly on identical file lists as a regex symbol-line scanner (`src/repolens/eval/tools/ripgrep_wrapper.py`) and as a single-query CLI scan baseline (`src/repolens/eval/retrieval/runner.py`). Author-published external benchmark numbers for `grep`, `OpenGrok`, and `Zoekt` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `ripgrep` and RepoLens respect `.gitignore` rules, operate offline without executing target code, and return file paths and line numbers. However, `ripgrep` produces transient matched lines with no persistent graph, no AST scope awareness (e.g., matching keywords inside strings/comments unless filtered, and missing multi-line C/C++ signatures), no call/import resolution, and no complexity metrics. Indexed trigram engines (`OpenGrok`, `Zoekt`) amortize repeated text queries via persistent postings, similar in spirit to RepoLens's cached `BM25`/`BM25F` index (`B1`/`B2`), yet they do not construct a typed multi-edge `CALLS`/`INHERITS`/`IMPLEMENTS`/`TESTS` Graph IR or compute AST decision-point counts.

---

## 2.2 Family 2: Symbol Indexers (`universal-ctags`, `tree-sitter` tags, `SCIP`, `Sourcegraph`)

**What they do and how.** Syntactic taggers (`universal-ctags` 6.1.0 `[ctags]`, GPL-2.0; raw `tree-sitter` tags `[treesitter]`, MIT) parse individual source files into flat tag tables `(name, file, line, kind, signature?)`. `universal-ctags` uses hand-written per-language token parsers supporting dozens of languages and emits NDJSON records under `--output-format=json`, including macros, variables, struct fields, and forward prototypes (`eval/tools/ctags_wrapper.py`). Raw `tree-sitter` tags execute S-expression or node-type captures on concrete syntax trees (`eval/tools/ts_defs_wrapper.py`) with error recovery on partial syntax. Compiler-backed cross-reference protocols such as `SCIP` (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang` `[TODO-VERIFY]`, integrated as availability probes in `src/repolens/eval/tools/scip_wrapper.py`) and `Sourcegraph` code navigation `[TODO-VERIFY]` invoke language compilers or semantic type-checkers (`tsc`, `clangd`, `go/packages`, JVM/Python type analyzers) to emit precise definition-occurrence (`symbol`, `definition`, `reference`) triples.

**Reported scope in workspace sources.** Workspace metadata (`results/phase2/tables/T10_tool_availability.csv`) confirms `Universal Ctags 6.1.0` and bundled `tree-sitter` (`0.25.2`) are available and measured across all 42 repositories, while all five `scip-*` indexers (`scip-python`, `scip-typescript`, `scip-java`, `scip-go`, `scip-clang`) are unavailable on the host (`NOT-RUN`). Author-published numbers for `SCIP` and `Sourcegraph` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens shares `tree-sitter` CST parsing with `tree-sitter` tags and shares multi-language symbol extraction with `ctags`. Unlike `ctags` and `tree-sitter` tags, RepoLens enforces a uniform seven-language function extraction policy (excluding anonymous inline lambdas, binding assigned JS/TS arrow functions, and deduplicating C/C++ prototypes vs. definitions), records byte-exact `SourceReader` spans verified by SHA-256, resolves intra-repo calls/imports/inheritance/interfaces/tests into a persistent SQLite WAL schema, and computes per-function cyclomatic complexity. Conversely, `SCIP` indexers rely on real compiler toolchains and build environments to achieve high semantic resolution on typed constructs (e.g., C++ templates and TS generics) where RepoLens's build-free AST resolver remains partial or `experimental` (`docs/LANGUAGE_SUPPORT.md`).

---

## 2.3 Family 3: Reference-Graph Ranking (`Aider` Repo Map)

**What it does and how.** `Aider` `[aider]` constructs a file-and-symbol repository map for LLM context budgeting by parsing symbol definitions with `tree-sitter` tags, scanning identifier references across files, forming a directed file-reference multigraph weighted by reference frequency and inverse identifier-commonality, and running Personalized PageRank (`networkx.pagerank`) biased toward chat focus files to select high-centrality definitions (`src/repolens/eval/tools/aider_wrapper.py`).

**Reported scope in workspace sources.** Because `aider-chat` requires an LLM/chat environment and was unavailable offline (`T10_tool_availability.csv`: `aider_chat,False,unavailable`), the team implemented a faithful deterministic graph-only analogue (`aider_style` via `networkx 3.7` in `aider_wrapper.py`, plus `B4a` in `src/repolens/retrieve/systems.py`) measured across all 42 repositories (`eval_efficiency_final.json`). Author-reported numbers from upstream `Aider` documentation are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Both `Aider`'s repo map and RepoLens use `tree-sitter` offline and apply Personalized PageRank (`alpha = 0.85`). The critical distinction lies in granularity and edge semantics: `Aider` builds an unlabelled *file-level* co-reference graph from untyped identifier occurrences (filtering identifiers defined in `> 20` files) and assigns every symbol inside a file the same file-level PageRank score (`aider_wrapper.py:143-145`). RepoLens builds a *function-and-class-level* typed graph separating `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, and `TESTS` with explicit `resolved` / `ambiguous` / `unresolved` / `dynamic` status, projects PPR onto individual functions (`B4`), feeds 14 typed graph features ($x_G$) into supervised learning-to-rank (`B7`), and isolates file-level PPR (`file_ppr`) outside the frozen 41-feature schema (`O16`, `X8`).

---

## 2.4 Family 4: Static Call-Graph Generators (`PyCG`, `Jarvis`)

**What it does and how.** Static call-graph generators construct inter-procedural caller-to-callee graphs for a single target language using assignment/dataflow propagation. `PyCG` (`pycg==0.0.8` `[pycg]`, Apache-2.0) performs context-insensitive, flow-insensitive inter-procedural assignment-graph fixpoint analysis over Python modules to capture higher-order functions, decorators, class attributes, and MRO calls. `Jarvis` `[TODO-VERIFY]` is a subsequent Python call-graph generator targeting flow-sensitive / demand-driven precision improvements over `PyCG`.

**Reported scope in workspace sources.** `PyCG 0.0.8` is installed in an isolated Python 3.9 environment (`.eval_venvs/pycg`, `D-2-08`) and evaluated directly on the 13-category Python call-graph micro-benchmark (`results/phase2/raw/eval_pycg_micro.json`: $P=0.846, R=0.733, F_1=0.786$) and on all 7 Python corpus repositories (`eval_efficiency_final.json`, succeeding on `pytest-dev` and `httpx` and failing/timing out on 5 repositories). Author-reported `PyCG` macro-benchmark numbers and `Jarvis` papers/metrics are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens wraps `PyCG` as an optional Phase-2 `EdgeProvider` (`pycg_provider.py`) alongside `native` and `naive_name` in `edge_resolutions`. Unlike `PyCG` (Python-only, requires Python $\le 3.9$ runtime compatibility for v0.0.8, and times out or errors on modern Python 3.10+ syntax / large packages), RepoLens supports seven languages natively on Python 3.11+ (`3.13.3` tested) at $10\times+$ higher speed on matched Python runs, preserves non-resolved call sites with explicit `ambiguous`/`dynamic`/`unresolved` status and reason codes, and stores complexity, test links, and retrieval features in the same database. Conversely, RepoLens's `native` resolver is intra-file/binding-based rather than full inter-procedural fixpoint dataflow, so `PyCG` achieves higher score than `native` on inter-procedural argument-passing fixtures (`arguments` micro category: `PyCG` $F_1 = 1.000$ vs. `native` $0.667$ `[src: results/phase2/tables/T6_pycg_micro.csv]`).

---

## 2.5 Family 5: Code-as-Data Platforms (`CodeQL`, `Joern / CPG`, `Semgrep`)

**What they do and how.** Code-as-data platforms compile or parse source code into queryable relational databases (`CodeQL` `[TODO-VERIFY]`), Code Property Graphs combining AST, CFG, and PDG (`Joern` `[TODO-VERIFY]`), or syntactic/semantic pattern matchers (`Semgrep` `[TODO-VERIFY]`), enabling security vulnerability scanning and custom Datalog/Scala/YAML rule queries.

**Reported scope in workspace sources.** None of `CodeQL`, `Joern`, or `Semgrep` are installed in the evaluation environment (`NOT-RUN`, Section 5.3); in particular, `CodeQL` CLI usage is governed by GitHub proprietary license terms restricting third-party benchmarking without explicit permission, so `CodeQL` was deliberately not executed. Author-published benchmark details for `CodeQL`, `Joern`, and `Semgrep` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** Like `CodeQL` and `Joern`, RepoLens materializes code into a persistent queryable database (`SQLite` WAL vs. `CodeQL` TRAP/QL DB or `Joern` CPG). Unlike `CodeQL` (which generally requires compiler build interception for C/C++/Java and carries restrictive proprietary terms) and `Joern` (JVM/Scala CPG stack focused on taint/CFG slicing rather than BM25F/LTR IR), RepoLens is lightweight pure Python + compiled `tree-sitter` wheels requiring zero compiler builds, integrates built-in BM25F/PPR/LTR retrieval (`B0`–`B8`) and `O17` natural-language evidence templates, and exports deterministic graph hashes. `Semgrep` focuses on pattern-matching rules rather than full-repository graph construction, ranking, or complexity profiles.

---

## 2.6 Family 6: Comprehension IDEs and Graph Browsers (`Understand`, `Sourcetrail`)

**What they do and how.** Dedicated static comprehension environments such as SciTools `Understand` `[TODO-VERIFY]` and the open-source `Sourcetrail` `[TODO-VERIFY]` index multi-language repositories into interactive dependency browsers, displaying callers/callees, inheritance trees, file graphs, and code metrics alongside source panes.

**Reported scope in workspace sources.** Neither `Understand` (commercial proprietary license) nor `Sourcetrail` is installed on the host (`NOT-RUN`). Detailed author metrics and internal indexing schemas for `Understand` and `Sourcetrail` are not found in reviewed workspace sources `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens's localhost Explorer UI (`repolens ui`), 5-level comprehension cards (`repolens explain`), and interactive SVG neighbourhood graph overlap conceptually with `Sourcetrail`'s graph-plus-source navigation and `Understand`'s metrics/dependency views. Key differences are: (i) RepoLens adds natural-language/intent-routed retrieval (`B0`–`B8`, `repolens ask`) and `O17` provenance-labelled evidence bundles (`EXTRACTED_FACT` vs. `STATIC_INFERENCE`); (ii) RepoLens is headless-CLI-primary with reproducible SHA-256 `graph_hash` snapshots and read-only perturbation views (`degrade`, `shuffled`); and (iii) RepoLens avoids proprietary licensing (`Understand`) and requires no manual compiler-database setup to produce Tier-1/Tier-2 graphs (though `Sourcetrail` via `compile_commands.json`/Clang achieved deeper C++ semantic resolution when build databases existed).

---

## 2.7 Family 7: Complexity and Metrics Tools (`lizard`, `radon`, `McCabe`)

**What they do and how.** Metrics tools compute per-function structural counts, notably McCabe cyclomatic complexity (`McCabe` `[TODO-VERIFY]`), token/parameter counts, and lines of code (`LOC`). `lizard` (`1.26.1` `[lizard]`, MIT) is a polyglot token-based analyzer covering C, C++, Java, JavaScript, TypeScript, Go, Python, and other languages via lightweight state machines (`--csv`). `radon` (`6.0.1` `[radon]`, MIT) uses Python's `ast` module (`radon cc --json`) to compute cyclomatic complexity, maintainability index, and Halstead metrics strictly for Python.

**Reported scope in workspace sources.** Both `lizard 1.26.1` and `radon 6.0.1` are installed and measured across the corpus (`eval_complexity_final.json`, `eval_efficiency_final.json`: `lizard` across 42 repos / 75,917 matched functions; `radon` across 7 Python repos / 11,827 matched functions). Upstream `McCabe` historical papers `[TODO-VERIFY]` are referenced conceptually in `docs/FEATURES.md` (`McCabe cyclomatic complexity`).

**Overlap and differences with RepoLens.** RepoLens (`src/repolens/metrics/complexity.py` + `decision_points.yaml`) computes `cyclomatic`, `max_nesting`, `branch_count`, `return_count`, `param_count`, `loc_code`, `loc_comment`, and `call_count` from the exact same `tree-sitter` parse trees used for symbol and call extraction. Unlike `lizard` and `radon`, RepoLens stores function metrics inside a unified Graph IR alongside call/import/test edges and retrieval features. Crucially, RepoLens enforces a strict `lambda_boundary_nodes` stop rule (matching `lizard` on nested closures rather than `radon`, which aggregates nested `def` helpers into enclosing functions and counts comprehension `for_in_clause`, explaining the measured Spearman $\rho = 0.880$ vs. `lizard` and $\rho = 0.425$ vs. `radon` `[src: results/phase2/raw/eval_complexity_final.json]`).

---

## 2.8 Family 8: AI Coding Assistants with Embeddings (`Copilot`, `Cursor`, `Continue`, `Cody`) — Context Only

**What they do and how.** Commercial and open-source AI coding assistants (`GitHub Copilot` `[TODO-VERIFY]`, `Cursor` `[TODO-VERIFY]`, `Continue` `[TODO-VERIFY]`, `Sourcegraph Cody` `[TODO-VERIFY]`) combine dense vector retrieval over chunked files/symbols (often augmented by `tree-sitter` chunking or `SCIP` context in `Cody`) with remote or local generative LLMs to answer codebase questions and synthesize edits.

**Reported scope in workspace sources.** None of these assistants are evaluated or executed in RepoLens; workspace documentation (`docs/ARCHITECTURE.md`, `docs/VIVA_QA.md`, `README.md`) frames them solely as motivating contrast: RepoLens deliberately rejects runtime LLM generation and network API dependencies (`D-1-01`), using local MIT-licensed `intfloat/e5-small-v2` `[e5small]` strictly as a conservative dense-retrieval baseline (`B5`) and pool-only ablation (`B6d`/`B8`) with `local_files_only=True`. Specific latency, index, and accuracy figures for `Copilot`, `Cursor`, `Continue`, and `Cody` are not found in reviewed workspace sources `[TODO-VERIFY]`.

---

## 2.9 Family 9: Research Systems (`LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, `RepoCoder`)

**What they do and how.** Recent repository-level code intelligence research explores graph-structured retrieval, LLM agent tool-use over code graphs, and graph-guided code completion/localization:
- Graph-backed issue-localization agents and code-graph interfaces (`LocAgent`, `RepoGraph`, `CodexGraph`, `DraCo` `[TODO-VERIFY]`);
- Retrieval and multi-granularity / dependency-aware ranking frameworks (`SpIDER`, `CoRet`, `LLmiRQ`, `GraphCoder`, `RepoCoder` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** Specific architectural specifications, graph schemas, datasets, and authors' reported accuracy numbers for `LocAgent`, `SpIDER`, `CoRet`, `LLmiRQ`, `RepoGraph`, `CodexGraph`, `DraCo`, `GraphCoder`, and `RepoCoder` are **not found in reviewed workspace sources** `[TODO-VERIFY]`. Per our accuracy and citation rules (Section 0.5), we do not fabricate their experimental claims or venues from memory. At the methodological level visible from our design documents (`docs/ANALYSIS_PLAN.md`, `docs/VIVA_QA.md`), RepoLens differs from LLM-coupled graph agents by: (1) operating completely without an LLM at indexing, retrieval, ranking, or explanation time; (2) evaluating typed-graph features ($x_G$) inside a pre-registered, leakage-audited learning-to-rank ablation (`B7` vs. graph-free `B6` and shuffled placebos `C1`/`C1b`) rather than end-to-end LLM solve rates; and (3) separating `EXTRACTED_FACT` from `STATIC_INFERENCE` in deterministic `O17` bundles.

---

## 2.10 Family 10: IR + Structure + Learning-to-Rank Bug Localization (`Shao & Smith`, `Ye et al.`, `BLUiR`, `Bench4BL`)

**What they do and how.** Classical IR-based bug localization and code retrieval combine lexical term weighting (`BM25` `[bm25]`, fielded `BM25F`), structural AST field separation (class names, method names, comments, identifiers as in `BLUiR` `[TODO-VERIFY]`), and supervised learning-to-rank (`Ye et al.` `[TODO-VERIFY]`, `Shao & Smith` `[TODO-VERIFY]`) evaluated on bug-localization benchmarks (`Bench4BL` `[TODO-VERIFY]`).

**Reported scope in workspace sources.** `bm25` `[bm25]` (Robertson & Zaragoza) is cited in `paper/refs.bib` as the conceptual basis for `B1` (`flat_bm25`) and `B2` (`bm25f`); `BLUiR`, `Ye et al.`, `Shao & Smith`, and `Bench4BL` are not documented in workspace files `[TODO-VERIFY]`.

**Overlap and differences with RepoLens.** RepoLens directly inherits the fielded BM25F (`B2`) and supervised LTR (`B6`–`B8` with Logistic Regression `[scikitlearn]` and LightGBM `[lightgbm]`) paradigm, extending it in four ways tailored to repository comprehension (`docs/ANALYSIS_PLAN.md`, `docs/FEATURES.md`): (1) polyglot function-level indexing across seven languages using byte-verified `SourceReader` spans rather than single-language (typically Java) bug reports; (2) explicit separation of local code attributes ($x_C$), repository context ($x_R$), and edge-view-isolated typed graph topology ($x_G$); (3) controlled counterfactual graph interventions (`C1` feature permutation, `E3` edge-kind ablations, `E4` edge dropout and cross-resolver degradation, `shuffled` Maslov–Sneppen rewiring); and (4) repository-clustered two-stage bootstrap inference rather than unclustered query-level significance testing.

---

## 2.11 Family 11: Benchmarks and Datasets (`SWE-bench`, `CodeSearchNet`, `CoSQA`, RepoLens QA)

**What they do and how.** Repository and code-retrieval benchmarks span isolated function-docstring matching (`CodeSearchNet`, `CoSQA` `[TODO-VERIFY]`) and real repository issue/patch localization (`SWE-bench` `[swebench]`, Verified 500-instance subset audited in `bench/secondary/swebench_audit.json` and `results/phase4/dev/e9.json`).

**Reported scope in workspace sources.** Workspace document `docs/VIVA_QA.md` (Q24) explains why `CodeSearchNet` and `CoSQA` are unsuitable as primary benchmarks for `RQ-B`: evaluating isolated function snippets strips away imports, callers, file hierarchies, and cross-file dependencies—the exact structural signals RepoLens investigates. For `SWE-bench Verified` (`[swebench]`, 500 instances), an empirical audit (`corpus/fetch_swebench.py`, `D-3-05`, `bench/secondary/swebench_audit.json`) found only 5 Python repositories $\le 100$ KLOC (`40` instances, below the `60`-instance P2 target), while raising the cap to $\le 350$ KLOC (`D-4-05`, `O14`, `results/phase4/dev/e9.json`) qualifies `425` instances across `11` non-test Python repositories (zero-shot `E9` clone evaluation remains pending local secondary checkouts). RepoLens therefore pairs its 42-repo polyglot RQ-A corpus with a 30-repo stratified human-authored QA benchmark (`22` `TRAINVAL`, `8` `TEST`, plus `12` `WEAK_ONLY` `[src: bench/splits.json]`) currently awaiting external human annotation.

---

## 2.12 Capability Matrix Across Families, Gap Analysis (`G1`–`G4`), and Novelty Assessment

Table 2.1 summarizes documented and verified capabilities across the eleven tool/system families (full per-tool 9-dimension scoring `D1`–`D9` and sensitivity analysis are presented in Section 5.2 and Appendix N). Legend: `●` = full support documented/verified; `◐` = partial or single-language/heuristic support; `○` = absent; `?` = not found in reviewed workspace sources `[TODO-VERIFY]`.

**TABLE 2.1.** Cross-Family Capability Overview (`●` Full, `◐` Partial, `○` Absent, `?` Not Found in Reviewed Sources).

| Family / Representative | Offline & Zero-LLM | No Target Exec / Build | Polyglot ($\ge 5$ langs) | Typed Multi-Edge Graph | Per-Edge Status / Uncertainty | Metrics (CCN / LOC) | Integrated Search / LTR | Evidence w/ Provenance | Byte-Identical Graph Hash |
|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical (`ripgrep`, `OpenGrok`, `Zoekt`) | ● | ● | ● | ○ | ○ | ○ | ◐ | ○ | ○ |
| 2a. Syntactic Taggers (`ctags`, `ts-tags`) | ● | ● | ● | ○ | ○ | ○ | ○ | ○ | ○ |
| 2b. Compiler Indexers (`SCIP`, `Sourcegraph`) | ● | ○ | ● | ◐ | ○ | ○ | ◐ | ○ | ○ |
| 3. Ref-Graph Map (`Aider` repo map / `B4a`) | ◐ (`B4a`: ●) | ● | ● | ○ (file refs) | ○ | ○ | ◐ (PPR) | ○ | ○ |
| 4. Call-Graph (`PyCG`, `Jarvis`) | ● | ● | ○ (Python) | ◐ (`CALLS`) | ○ | ○ | ○ | ○ | ○ |
| 5. Code-as-Data (`CodeQL`, `Joern`, `Semgrep`) | ● | ◐ (`CodeQL`: ○) | ● | ● (CPG/DB) | ○ | ◐ | ○ | ◐ (locations) | ○ |
| 6. Comprehension IDEs (`Understand`, `Sourcetrail`) | ● | ◐ | ● | ● | ○ | ◐ (`Understand`) | ◐ | ○ | ○ |
| 7. Metrics (`lizard`, `radon`) | ● | ● | ● (`lizard`) | ○ | ○ | ● | ○ | ○ | ○ |
| 8. AI Assistants (`Copilot`, `Cursor`, `Cody`) | ○ | ● | ● | ? | ○ | ○ | ◐ (dense) | ○ | ○ |
| 9. Research LLM/Graph Systems (`LocAgent`, etc.) | ○ | ◐ | ? | ● | ? | ? | ◐ | ? | ○ |
| 10. Bug-Loc LTR (`BLUiR`, `Ye et al.`) | ● | ● | ○ (mostly Java) | ○ / ◐ | ○ | ○ | ● | ○ | ○ |
| **RepoLens (Phase 1–5)** | **●** | **●** | **● (7 langs)** | **● (7 kinds)** | **● (4 statuses)** | **●** | **● (`B0`–`B8`)** | **● (`O17`)** | **●** |

### Gap Analysis (`G1`–`G4`)

Synthesizing Table 2.1 and the workspace evaluations yields four concrete capability gaps (`G1`–`G4`) in existing offline code-understanding workflows, graded by empirical support in this repository:

- **Gap G1 — Absence of unified polyglot graph + metrics + retrieval in a single build-free offline pass (Support: Strong, `MEASURED`).** Existing fast offline tools split into single-purpose utilities: `ripgrep` scans text, `ctags`/`tree-sitter` tags emit flat symbol lists, `lizard`/`radon` emit per-function CCN without dependency edges, and `PyCG` emits Python-only call graphs slowly (`24.3 s` median on 2 succeeding Python repos, failing on 5/7). None combines all four layers into one SQLite schema without compiler interception.
- **Gap G2 — Silent omission or conflation of unresolved/dynamic/partial static facts (Support: Strong, `MEASURED`).** Across 42 repositories (`666,187` call sites `[src: results/phase2/raw/eval_calls_final.json]`), static analysis without execution leaves `60.6%` of calls `unresolved`, `15.4%` `ambiguous`, and `0.6%` `dynamic`, while C/C++ macro headers yield `21.7%` (C) to `49.5%` (C++) partial-parse file rates (`T1_corpus_summary.csv`). Existing taggers and LLM summaries rarely attach explicit per-edge confidence, reason codes (`MACRO`, `BUILTIN_OR_STDLIB`, `EXTERNAL_PACKAGE`, `REFLECTION`), or `PARTIAL_PARSE WARNING` provenance tags to downstream comprehension outputs.
- **Gap G3 — Unseparated structural vs. lexical vs. expansion effects in code retrieval (Support: Designed / `IMPLEMENTED+SYNTHETIC-ONLY`, `PENDING-HUMAN-LABELS` for empirical RQ-B).** Evaluating graph-augmented rankers requires isolating pure lexical matching ($x_L$), local code complexity ($x_C$), repository-context proximity ($x_R$), and typed graph topology ($x_G$) atop an enlarged union pool (`A5`) with counterfactual shuffled/degraded controls (`C1`, `E3`, `E4`) and cluster-level inference. Existing benchmarks (`CodeSearchNet`, `CoSQA`) discard repository topology altogether.
- **Gap G4 — Lack of provenance-tagged, non-generative evidence bundles for comprehension and education (Support: `IMPLEMENTED` for `O17`/`O18`/`ui`, `DESIGNED` for learning study).** Unfamiliar or AI-generated code requires explanations whose every sentence traces deterministically to byte offsets (`EXTRACTED_FACT`) or explicit static inference rules (`STATIC_INFERENCE`) without neural fabrication.

### Honest Novelty Assessment

Following our pre-specified four-axis self-assessment:
1. **System Integration (`Moderate-High`, `IMPLEMENTED+MEASURED`):** RepoLens does not invent new parsing algorithms (`tree-sitter`), new retrieval math (`BM25F`, Personalized PageRank), or new ML models (`LightGBM`, Logistic Regression). Its engineering contribution lies in unifying polyglot CST extraction, byte-verified `SourceReader` spans, multi-provider `edge_resolutions` conserving Phase-1 `edge.id`s, complexity metrics, read-only Maslov–Sneppen / dropout `edge_views`, frozen 41-feature extraction, `O17` evidence bundles, and CSP-hardened offline UI into a single deterministic, zero-network, zero-LLM system.
2. **Methodological Rigour (`High`, `IMPLEMENTED`):** Pre-registered `ANALYSIS_PLAN.md`, cryptographic `TEST`-split locking with `bench/test_access.log`, `O16`/`O23` feature purity audits, two-stage cluster bootstrap calibration (exposing 7.5% Wilcoxon Type-I inflation), and `repolens paper check` automated claim-hash verification establish unusually strict internal validity—though final scientific payoff awaits external human annotations.
3. **Experimental Comparative Breadth (`High` for `RQ-A`, `Pending` for `RQ-B`):** Measuring 7 baselines across 42 pinned repositories in 7 languages with matched file lists, scaling exponents, break-even queries, and capability-normalised Pareto analysis provides concrete empirical positioning (`RQ-A`), while human-labelled retrieval (`RQ-B`), gold edge precision, and `E8` bundle audits remain `PENDING`.
4. **Resource / Artifact (`High` once human labels complete; `Build/Dev Ready` today):** The pinned 42-repo manifest, `30`-repo stratified split lock, `85` golden assertions, expanded resolver fixtures (`27`–`37` semantic cases per language), and blind HTML annotation/audit packs form a reusable offline artifact (`O22`-compliant), limited currently by empty human question stubs (`questions: []`).

---

# 3. Methods: Offline Polyglot Graph IR, Resolution, Retrieval, Ranking, and Evidence

Every algorithm, equation, parameter, and complexity bound in this section reflects direct inspection of `src/repolens/`. Where documentation (`docs/*.md`) and implementation diverge, the implemented code behavior (`file:function`) is stated as authoritative and logged in `HANDOFF.md`. Numbered equations continue sequentially across the manuscript (`(1)` onward), and all mathematical symbols used below are summarized in Table 3.1 before use (and compiled in Appendix A).

**TABLE 3.1.** Core Mathematical Notation Used Across Section 3 (complete reference in Appendix A).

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

**Offline Guarantee (`D-1-01`).** Zero runtime network calls occur during indexing, resolution, feature extraction, ranking, evidence generation, or offline UI browsing. All seven `tree-sitter` grammars (`tree-sitter 0.25.2`, Python `0.25.0`, JS `0.25.0`, TS `0.23.2`, Java `0.23.5`, Go `0.25.0`, C `0.24.2`, C++ `0.23.4`) load from compiled local wheels, verified with network sockets blocked (`results/audit/AUDIT_REPORT.md`).

**Honesty Tiers & Capability Manifests (`src/repolens/adapters/base.py`).** Each `LanguageAdapter` returns a frozen `CapabilityManifest` declaring `language`, `tier` (`Tier.TIER_0 = 0`, `Tier.TIER_1 = 1`, `Tier.TIER_2 = 2`), `extractor_name`, `extractor_version`, `resolution_depth`, and boolean flags (`supports_symbols`, `supports_containment`, `supports_imports`, `supports_calls`, `supports_inheritance`, `supports_implements`, `supports_docstrings`, `supports_visibility`, `supports_complexity_ast`). Arbitrary non-binary text files receive `Tier 0` (`tier0-text`, `FileRecord` and `CONTAINS` edge from parent directory only). Seven languages receive `Tier 1` CST parsing; Phase-2 providers upgrade edges to `Tier 2` semantics while preserving raw `Tier 1` rows.

**Function Policy and Qualified Names (`docs/LANGUAGE_SUPPORT.md`, Appendix C).** Named functions, methods, constructors, and bound JS/TS arrow/function expressions (`const f = (...) => ...`, class field arrow functions) become `NodeKind.FUNCTION` nodes (`raw_kind` distinguishes `"arrow_function"`, `"function_expression"`, `"declaration"`). Anonymous inline lambdas/callbacks (`lambda`, `arr.map(x => ...)`, Java `x -> ...`, Go `func(){}`, C++ `[](...){}`) are *not* emitted as `FUNCTION` nodes; call sites inside them are attributed to the nearest enclosing named function/method (or the file's `module` node). Template/generic declarations emit one node without monomorphization. In C/C++, body definitions take precedence over forward declarations in `.c`/`.cpp`, whereas un-implemented prototypes in `.h`/`.hpp`/`.hh`/`.hxx` (`_HEADER_EXTS`, `c_cpp_adapter.py:26`) are emitted with `raw_kind="declaration"`. Duplicate `(repo_rel_path, kind, qualified_name)` tuples receive deterministic `ordinal` indices `0, 1, 2, ...` sorted by `(start_line, start_col, start_byte)`.

---

## 3.3 Ingestion (`src/repolens/ingest/`)

**Ignore Rules (`src/repolens/config.py:12-129`, `ingest/ignore.py:20-132`).** Traversal (`discover_codebase`) sorts directory entries lexicographically (`discovery.py:180`), prevents symlink cycles via `(st_dev, st_ino)` tracking (`SYMLINK_LOOP`) and ancestor path resolution, and enforces `DEFAULT_MAX_FILE_SIZE_BYTES = 1 MiB` (`1,048,576` bytes; larger files emit `TOO_LARGE` and `ParseStatus.SKIPPED`). Directory basenames matching `BUILTIN_IGNORE_DIRS` (27 directories: `.git`, `node_modules`, `vendor`, `dist`, `build`, `target`, `.venv`, `__pycache__`, etc.) are pruned without descending; hierarchical `.gitignore` files are evaluated per subtree via `pathspec.PathSpec.from_lines("gitignore", lines)`. Files matching `BUILTIN_IGNORE_FILENAMES` (16 lockfiles/OS files -> `IGNORED_LOCKFILE`), `_GENERATED_SUFFIXES` (15 minified/protobuf/generated suffixes -> `IGNORED_GENERATED`), or `BUILTIN_IGNORE_SUFFIXES` (`IGNORED_BINARY_EXT`) are recorded in `files` with `ParseStatus.SKIPPED` and diagnostic reason codes. Test paths (`is_test_path`) flag files inside `{"test", "tests", "__tests__", "spec", "specs", "testdata"}` or matching test prefix/suffix patterns (`test_*`, `*_test.*`, `*.test.*`, `*.spec.*`, `test.java`, `tests.java`).

**Language Detection (`ingest/language.py:89-125`).** Priority order: (1) exact lowercase filename (`makefile`, `gnumakefile`, `dockerfile`, `cmakelists.txt`, `license`, `readme`, `go.mod`); (2) `.h` disambiguation inspecting up to `32,768` bytes (`raw_bytes[:32768]`) for 18 `_CPP_HEADER_MARKERS` (`namespace `, `class `, `template<`, `template <`, `public:`, `private:`, `protected:`, `#include <iostream>`, `#include <vector>`, `#include <string>`, `constexpr `, `noexcept`, `nullptr`, `typename `, `decltype(`, `std::`, `FMT_BEGIN_NAMESPACE`, `DOCTEST_`) $\to$ `"cpp"`, else `"c"`; (3) lowercase extension map (`_EXTENSION_MAP`, adding `.ipp`/`.tpp` for C++); (4) `#!` shebang fallback (`python`, `node`/`deno`/`bun`, `sh`/`bash`/`zsh`, `ruby`); (5) `"text"` default.

**Binary Check, Decoding, and LOC (`ingest/decoding.py:5-34`, `metrics/loc.py:5-84`).** `is_binary_bytes` inspects the leading `_BINARY_SAMPLE_SIZE = 8192` bytes, returning `True` if `0x00` occurs or if non-whitespace control characters (`b < 32` and `b not in {8, 9, 10, 12, 13}`) exceed `30%`. Text decoding follows the strict fallback chain: `utf-8` $\to$ `cp1252` $\to$ `latin-1` $\to$ `utf-8(errors="replace")`, emitting `NON_UTF8_FALLBACK` whenever fallback occurs. `count_loc` classifies each line into `blank`, `comment` (`#` for hash languages; `//` and multi-line `/* ... */` for C-family/JS/TS/Java/Go), or `code` (`loc_total = loc_code + loc_comment + loc_blank`).

**Coverage Formulas (`metrics/report.py:21-54`, `store/queries.py:56-82`).** Let $\mathcal{F}$ be all seen files, $\mathcal{I}_{\text{vendor}} = \{\texttt{IGNORED\_GITIGNORE}, \texttt{IGNORED\_GENERATED}, \texttt{IGNORED\_LOCKFILE}, \texttt{IGNORED\_BINARY\_EXT}, \texttt{LANGUAGE\_FILTERED}\}$, and $\mathcal{F}_{\text{code}} = \{f \in \mathcal{F} : \text{tier}(f) \ge 1 \land \text{reason}(f) \notin \mathcal{I}_{\text{vendor}}\}$:

$$\text{coverage\_all} = \frac{|\{f \in \mathcal{F} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}|} \tag{2}$$

$$\text{coverage\_code} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) \in \{\texttt{parsed}, \texttt{partial}\}\}|}{|\mathcal{F}_{\text{code}}|} \tag{3}$$

$$\text{clean\_parse\_rate} = \frac{|\{f \in \mathcal{F}_{\text{code}} : \text{status}(f) = \texttt{parsed}\}|}{|\mathcal{F}_{\text{code}}|} \tag{4}$$

- **Equations (2)–(4) — Coverage and Clean-Parse Metrics.** *Implementation:* `src/repolens/metrics/report.py::compute_coverages` (`lines 21-54`) and `src/repolens/store/queries.py` (`lines 56-82`). *Defaults:* Returns `0.0` if $|\mathcal{F}| = 0$ in Eq. (2) and `1.0` if $|\mathcal{F}_{\text{code}}| = 0$ in Eqs. (3)–(4), rounded to 4 decimals. All 16 diagnostic reason codes across `ingest`, `parse`, `graph`, and `resolve` are cataloged in `src/repolens/ingest/discovery.py` and `adapters/*.py` (Section 3.3 / Appendix F).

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
- **Schema v3 (`v3_phase3_retrieval_and_features`):** Adds `retrieval_caches`, `edge_views` (`view_kind IN ('degraded','shuffled')`), and `feature_runs` plus 2 indexes without mutating historical Phase 1–2 snapshots.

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
- *Java:* Package suffix `java_by_pkg_dir` (for `pkg.*` -> `AMBIGUOUS` if $>1$ file) and `a/b/C.java` suffix match (`static` member imports fall back to enclosing class file).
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

*Complexity of Algorithm 1:* Let $N_{\text{nodes}} = |V|$ and $E_{\text{calls}} = |E_{\text{calls}}|$. Symbol table construction takes $O(N_{\text{nodes}})$ time and space; binding extraction takes $O(\sum_f |AST_f| \log S_f)$ via `bisect_right`; each call site resolves in $O(1)$ hash lookups plus bounded $O(|MRO|)$ or $O(|\mathcal{C}_{\text{CHA}}|)$ checks, giving $O(N_{\text{nodes}} + E_{\text{calls}} \cdot \bar{d}_{\text{hier}})$ overall time.

**Dynamic Constructs, Ambiguity Cap, Extras (`native_provider.py:1157-1586`).** Dynamic call tagging (`bindings.py`) detects: Python `getattr`/`setattr`/`delattr`/`hasattr` (`REFLECTION`), `eval`/`exec`/`compile` (`EVAL_OR_EXEC`), `__import__`/`importlib.import_module` (`DYNAMIC_IMPORT`), `globals`/`locals` (`FUNCTION_POINTER_OR_CALLBACK`); JS/TS `eval`/`Function` (`EVAL_OR_EXEC`), dynamic `import()` or non-literal `require()` (`DYNAMIC_IMPORT`), `.bind`/`.call`/`.apply` (`THIS_REBINDING`), `subscript_expression` calls (`FUNCTION_POINTER_OR_CALLBACK`); Java `Class.forName`/`MethodHandles.lookup`/`.invoke`/`.getMethod`/`.getDeclaredMethod` (`REFLECTION`); Go `reflect.*` (`REFLECTION`); C/C++ parenthesized/function-pointer calls (`FUNCTION_POINTER_OR_CALLBACK`). Candidate lists are capped at `_MAX_AMBIGUOUS = 10`.
- **Go Structural `IMPLEMENTS`:** For Go interfaces $I$ (excluding empty `interface{}`/`any`) and structs $S$ (incorporating 1-level embedded structs), `native_provider.py:1157-1257` computes method-signature sets $\mathcal{M}(X) = \{(\text{name}(m), \text{arity}(m))\}$ and emits `IMPLEMENTS` (`structural_method_set`, `MEDIUM`) whenever $\mathcal{M}(I) \subseteq \mathcal{M}(S)$, capped at `_MAX_STRUCTURAL_IMPL = 500` (`STRUCTURAL_IMPL_CAPPED`). *(Discrepancy noted: TS structural `IMPLEMENTS` is described in `docs/LANGUAGE_SUPPORT.md:78` but not implemented in `_emit_structural_implements`.)*
- **`REFERENCES`:** Resolves Python decorators, Python callback arguments, and JS/TS callback arguments (`_MAX_REFS_PER_FILE = 500`).
- **Static `TESTS`:** Links test functions (and C/C++ `test_macro` spans) strictly to non-test production nodes (`never test -> test`) via three methods: (1) `tests_by_call` (`HIGH`), (2) `tests_by_import` (`MEDIUM`, `[:20]` test functions per file), and (3) `tests_by_name` (`LOW` in `native_provider.py:1585`, stripping `test_`/`_test`/`.test`/`.spec`/`tests`/`test`). Per-language `resolution_depth` and fixture pass rates (`83.8%`–`100.0%`) appear in Appendix D.

---

## 3.7 Function Metrics and Complexity (`src/repolens/metrics/`)

For each Tier-1 `NodeKind.FUNCTION` node $f$, `compute_function_metrics` (`src/repolens/metrics/complexity.py:130-240`) evaluates McCabe cyclomatic complexity from declarative AST rules in `src/repolens/metrics/decision_points.yaml`:

$$M(f) = 1 + \sum_{k \in \mathcal{D}_{\text{lang}}} c_k(f) \qquad \left(\text{cf. CFG reference } M = E_{\text{cfg}} - N_{\text{cfg}} + 2P\right) \tag{14}$$

- **Equation (14) — AST Cyclomatic Complexity.** *Terms:* $\mathcal{D}_{\text{lang}}$ is the union of `branch_nodes`, `ternary_nodes`, `comprehension_if_nodes`, and `boolean_ops` for the file's language; $c_k(f)$ is the count of matching AST nodes inside $f$'s byte span excluding subtrees rooted at nested `lambda_boundary_nodes`. *Implementation:* `src/repolens/metrics/complexity.py::compute_function_metrics` (`lines 157-196`).

**TABLE 3.2.** Declarative Decision-Point and Boundary Rules (`src/repolens/metrics/decision_points.yaml`).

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

---

## 3.10 Retrieval Systems and Code-Aware Tokenization (`src/repolens/retrieve/`)

While the offline Graph IR (`GraphIR`) captures structural definitions and relationships, natural-language queries and identifier-based lookups must bridge surface text and typed graph topology. RepoLens implements a deterministic retrieval subsystem (`src/repolens/retrieve/`) spanning code-aware tokenization, six unsupervised lexical/graph baselines (`B0`, `B1`, `B2`, `B3`, `B4`, `B4a`), and one offline dense embedding baseline (`B5`).

### Deterministic Code-Aware Tokenization and Universe Definition

The retrieval universe $\mathcal{D}(R)$ (`build_retrieval_universe`, `src/repolens/retrieve/universe.py`) consists exclusively of `NodeRecord` entries with $\kappa_V(v) = \text{FUNCTION}$. Each document $d \in \mathcal{D}(R)$ receives a deterministic external identifier:
$$
\text{doc\_id}(v) = \text{repo} \mathbin{\|} \text{"@"} \mathbin{\|} \text{repo\_rel\_path} \mathbin{\|} \text{":"} \mathbin{\|} \text{name}(v) \mathbin{\|} \text{":"} \mathbin{\|} \text{start\_line}(v) \tag{16}
$$
where `doc_id` binds text fields (`identifier_text`, `docstring`, `repo_rel_path`, `body`) directly to the underlying node `node_id` (`NodeRecord.id`).

Tokenization (`tokenize_code_text`, `src/repolens/retrieve/tokenizer.py`, `_TOKENIZER_VERSION = "1.0.0"`) transforms raw strings deterministically without external NLP runtimes:
1. **Chunking and subtoken splitting:** `_WORD_CHUNK_RE` (`[A-Za-z0-9_]+`) extracts alphanumeric runs; snake/kebab delimiters split via `_`, and `_SUBTOKEN_RE` (`[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+`) decomposes `camelCase`, `PascalCase`, acronym boundaries (e.g., `HTTPServer` $\rightarrow$ `http`, `server`), and numeric spans.
2. **Case folding and stop-list filtering:** Tokens are lowercased and filtered against three frozen lists in `src/repolens/retrieve/stoplists.json` (`english`, `query_stop` for question words when `is_query=True`, and per-language/union keyword lists).
3. **Pure-Python Porter stemming:** `porter_stem` executes steps 1a–5b on alphabetic tokens of length $\ge 3$. Cache invalidation keys on `get_tokenizer_hash()` $=\text{SHA-256}(\text{"1.0.0"}:\text{SHA-256}(\text{stoplists.json}))_{[:16]}$.

Separately, `extract_exact_identifiers` retains unsplit alphanumeric identifiers matching `_EXACT_IDENT_RE` (`[A-Za-z_][A-Za-z0-9_]*`) in lowercase for exact matching.

### Lexical Baselines (`B0`, `B1`, `B2`) and Fielded Scoring

Let $N = |\mathcal{D}(R)|$ denote the function universe cardinality and $\text{df}(t)$ the document frequency of stem $t$. Across all BM25 variants (`src/repolens/retrieve/bm25.py`), RepoLens uses the non-negative Robertson–Spärck Jones IDF variant (`bm25.py:63,334`):
$$
\text{IDF}(t) = \ln\!\left(\frac{N - \text{df}(t) + 0.5}{\text{df}(t) + 0.5} + 1.0\right) \tag{17}
$$
and a sublinear query term-frequency factor $w_q(t) = 1.0 + \ln(1 + (\text{qtf}(t) - 1))$ when $\text{qtf}(t) > 1$ (and $1.0$ otherwise).

**Baseline `B0` (`score_b0_exact`, Exact Symbol / Identifier / Regex Match):** Matches stripped lowercase query string $q_{\text{low}}$ and exact query identifiers $T_{\text{ex}}(q)$ (`len >= 2`) against `doc.name`, `doc.qualified_name`, `doc_exact_idents`, and `doc.body` using fixed additive tiers: $+100.0$ for exact match on `name` or `qualified_name`, $+40.0$ for substring in `qualified_name`, $+30.0$ for substring in `name`, $+25.0$ per exact query identifier matching `name` or `qualified_name`, $+5.0$ per identifier overlap with `doc_exact_idents`, $+1.5$ per body substring hit if prior identifier checks were zero, or $+1.0$ for an escaped literal regex match in `doc.body` when $T_{\text{ex}}(q) = \emptyset$. (`score_b0_exact` in `bm25.py:201-250`).

**Baseline `B1` (`score_b1_bm25`, Unfielded Flat BM25):** Flattens all four document fields (`identifier`, `docstring`, `filepath`, `body`) into a bag of stems of length $\text{dl}(d)$ with corpus average length $\overline{\text{dl}}$, scoring with frozen parameters $k_1 = 1.2$, $b = 0.75$:
$$
S_{\text{B1}}(q, d) = \sum_{t \in q} \text{IDF}(t)\, w_q(t) \, \frac{\text{tf}(t, d)\,(k_1 + 1)}{\text{tf}(t, d) + k_1\left(1 - b + b\,\frac{\text{dl}(d)}{\overline{\text{dl}}}\right)} \tag{18}
$$

**Baseline `B2` (`score_b2_bm25f`, Fielded BM25F):** Maintains separate inverted postings over four fields $\mathcal{F} = \{\text{identifier}, \text{docstring}, \text{filepath}, \text{body}\}$ with frozen field weights $w_f \in \{3.0, 2.0, 1.5, 1.0\}$ (`DEFAULT_FIELD_WEIGHTS`, `bm25.py:24-29`) and length-normalization parameters $b_f = 0.75$ for all $f \in \mathcal{F}$:
$$
\widetilde{\text{tf}}(t, d) = \sum_{f \in \mathcal{F}} w_f \cdot \frac{\text{tf}_f(t, d)}{1 - b_f + b_f \, \frac{\text{dl}_f(d)}{\overline{\text{dl}}_f}} \tag{19}
$$
Combined with $\text{df}_{\cup}(t) = |\bigcup_{f \in \mathcal{F}} \{d : \text{tf}_f(t,d) > 0\}|$ and $k_1 = 1.2$:
$$
S_{\text{B2}}(q, d) = \sum_{t \in q : \text{df}_{\cup}(t) > 0} \text{IDF}_{\cup}(t)\, w_q(t)\, \frac{\widetilde{\text{tf}}(t, d)}{k_1 + \widetilde{\text{tf}}(t, d)} \tag{20}
$$
where `RetrievalIndex.load_or_build` caches indices in `.idx.pkl.gz` keyed by `(graph_hash, tokenizer_hash)` (`bm25.py:151-193`). *(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:49` lists an older nomenclature mapping `B0=ripgrep, B2=BM25_symbol, B3=BM25F, B4a=BM25F+TypedPageRank`; throughout all frozen `src/repolens/retrieve/systems.py` code, `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, and `B4a=aider_file_ppr`.)*

### Graph-Expanded and PageRank Retrieval (`B3`, `B4`, `B4a`)

`FunctionGraphAdj.build` (`src/repolens/retrieve/systems.py:55-203`) constructs an undirected weighted function graph adjacency $W^{\text{fn}} \in \mathbb{R}_{\ge 0}^{N \times N}$ over `GraphIR` edges excluding `CONTAINS`, weighting by edge kind (`DEFAULT_EDGE_WEIGHTS`, `systems.py:13-20`):
`CALLS` $1.0$, `INHERITS` $0.8$, `IMPLEMENTS` $0.8$, `IMPORTS` $0.5$, `REFERENCES` $0.4$, `TESTS` $0.2$. Class-level `INHERITS` and `IMPLEMENTS` edges are projected onto pairs of same-named methods between subclass and superclass (`systems.py:167-176`). Note two code behaviors relative to earlier prose descriptions: (1) `FunctionGraphAdj` indexes all non-`CONTAINS` edges with both endpoints in $\mathcal{D}(R)$ (`dst` resolved; unresolved targets are absent, and no $1/c$ ambiguous splitting is applied in `FunctionGraphAdj.build`), and (2) `B3` adds a direct 1-hop neighbor average rather than a $\gamma^d$ multi-hop decay. Let $\tilde{S}_{\text{B2}}(q, d) = S_{\text{B2}}(q, d) / \max_{d'} S_{\text{B2}}(q, d')$ denote max-normalized `B2` scores (`0` if all zero).

**Baseline `B3` (`score_b3_1hop`, BM25F + 1-Hop Neighborhood Boost):** Taking the top-$100$ `B2` seeds $\mathcal{S}_{100}(q)$ sorted by $(-\tilde{S}_{\text{B2}}(q, u), \text{node\_id}(u))$, each candidate $v$ accumulates a weighted average of neighbor seed scores with frozen boost weight $\lambda = 0.25$ (`systems.py:316-342`):
$$
S_{\text{B3}}(q, v) = \tilde{S}_{\text{B2}}(q, v) + \lambda \, \frac{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}\, \tilde{S}_{\text{B2}}(q, u)}{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}} \tag{21}
$$

**Baseline `B4` (`score_b4_ppr`, BM25F + Typed Function Personalized PageRank):** Selects the top $k_{\text{seed}} = 20$ `B2` seeds (`systems.py:350`; *discrepancy note*: `paper/sections/05_retrieval_and_features.tex:7` describes top-10 seeds, whereas frozen `score_b4_ppr` sets `k_seed=20` while `G1–G3`/`G10` in feature extraction use top-10 seeds and `G12` matches `score_b4_ppr` with top-20 seeds). Normalizing $\tilde{S}_{\text{B2}}$ over the seed set yields personalization vector $p \in \Delta^{N-1}$. Let $d_u = \sum_v W^{\text{fn}}_{uv}$, $\mathcal{Z} = \{i : d_i \le 0\}$ be dangling nodes, and $\alpha = 0.85$. Power iteration (`_run_power_ppr`, `systems.py:264-295`, $T_{\max} = 40$, $\varepsilon = 10^{-7}$) updates:
$$
r^{(t+1)}_v = \left(1 - \alpha + \alpha \sum_{i \in \mathcal{Z}} r^{(t)}_i\right) p_v + \alpha \sum_{u \notin \mathcal{Z} : (u,v) \in E} \frac{W^{\text{fn}}_{uv}}{d_u}\, r^{(t)}_u \tag{22}
$$
stopping when $\|r^{(t+1)} - r^{(t)}\|_1 < 10^{-7}$. With max-normalized PPR score $\tilde{r}(v) = r_v / \max_{v'} r_{v'}$ and $\beta = 0.35$:
$$
S_{\text{B4}}(q, v) = (1 - \beta)\, \tilde{S}_{\text{B2}}(q, v) + \beta\, \tilde{r}(v) \tag{23}
$$

```
Algorithm 3: Personalized PageRank Retrieval over Typed Function Graph (score_b4_ppr)
Input: RetrievalIndex index, FunctionGraphAdj adj, query_text q,
       k_seed=20, alpha=0.85, beta=0.35, max_iter=40, tol=1e-7
Output: Deterministic map scores: doc_idx -> float

1. raw_b2 <- index.score_b2_bm25f(q)
2. norm_b2 <- max_normalize(raw_b2)
3. top_seeds <- sort_desc_then_node_id(norm_b2)[:k_seed]
4. p <- normalize_seed_vector(top_seeds, len(index.docs))  // uniform if all 0
5. r <- copy(p)
6. dangling <- {i : adj.undir_deg_sum[i] <= 0}
7. For iter = 1 .. max_iter:
     dang_mass <- sum(r[i] for i in dangling)
     nxt <- [(1 - alpha + alpha * dang_mass) * p[i] for i in 0..N-1]
     For each u with adj.undir_deg_sum[u] > 0:
       If r[u] <= 1e-12: continue
       share <- alpha * r[u] / adj.undir_deg_sum[u]
       For (v, w) in adj.undir_adj[u]:
         nxt[v] <- nxt[v] + share * w
     diff <- sum(|nxt[i] - r[i]| for i in 0..N-1)
     r <- nxt
     If diff < tol: break
8. ppr_norm <- max_normalize(r)
9. Return {i : (1 - beta)*norm_b2[i] + beta*ppr_norm[i] > 0}
```
*Complexity of Algorithm 3:* $O(N \log k_{\text{seed}} + T_{\max}(N + |E_{\text{fn}}|))$ time and $O(N + |E_{\text{fn}}|)$ space, where $|E_{\text{fn}}|$ is the count of undirected function-graph adjacency entries (`systems.py:264-370`).

**Baseline `B4a` (`score_b4a_aider_file_ppr`, Aider-Style Cross-File PPR):** `FunctionGraphAdj` also aggregates all cross-file resolved non-`CONTAINS` edges onto a file-level weighted undirected graph $W^{\text{file}}$ (`systems.py:141-147`). For a query $q$, seed personalization $p^{\text{file}}_f \propto \sum_{u \in \text{top\_20\_B2}(q),\, \text{file}(u)=f} \tilde{S}_{\text{B2}}(q, u)$ drives `_run_power_ppr` on $W^{\text{file}}$ (`alpha=0.85, max_iter=40, tol=1e-7`). Resulting max-normalized file scores $\tilde{r}^{\text{file}}_{\text{file}(v)}$ project uniformly back onto all functions inside each file via $(1-\beta)\tilde{S}_{\text{B2}}(q,v) + \beta \tilde{r}^{\text{file}}_{\text{file}(v)}$ (`beta=0.35`, `systems.py:373-407`).

### Dense Offline Embedding Baseline (`B5`) and Model Selection Protocol

To avoid external API calls (`I2`), dense retrieval (`src/repolens/retrieve/dense.py`) executes strictly on CPU with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` (`local_files_only=True`). Each document $d$ is serialized into `_doc_text_for_dense(d)` by concatenating `repo_rel_path`, `qualified_name`, `docstring[:400]`, and `body[:500]`, prefixed with `"passage: "` when `"e5-"` appears in the model identifier (`dense.py:59-74`, after D-4 fix captured by cache suffix `:e5v2`); queries receive `"query: "`. `SentenceTransformer` runs with `device="cpu"`, `max_seq_length=256`, `batch_size=64`, and `normalize_embeddings=True` (applying model default mean pooling plus L2 unit-norm scaling). Cosine scores are $\mathbf{e}_d^\top \mathbf{e}_q$ filtered to $> 0.0$ (`dense.py:191-193`). Embeddings are cached on disk per `(graph_hash, model_slug)` in float32 `.emb.npy` mmap files.

Three CPU-feasible permissive models were screened (`O7` proxy protocol, `D-3-06`) over $484$ automatically constructed docstring lead-sentence proxy queries on `train`-split repositories with zero test leakage (`[src: results/phase3/dense_proxy_selection.json]`):

| Model ID | Licence | Params | Proxy MRR@10 ($n=484$) | Throughput (docs/s) | Elapsed (s) | Status |
|---|---|---|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | Apache-2.0 | 22.7M | 0.6074 | 23.7 | 794.85 | Screened (`[src: results/phase3/dense_proxy_selection.json]`) |
| `BAAI/bge-small-en-v1.5` | MIT | 33.4M | 0.6393 | 10.9 | 1724.80 | Screened (`[src: results/phase3/dense_proxy_selection.json]`) |
| **`intfloat/e5-small-v2`** (frozen `B5`) | MIT | 33.4M | **0.6838** | 11.8 | 1595.75 | **Selected** (`sha: ffb93f3bd4047442299a41ebb6fa998a38507c52`) |

As acknowledged in Section 4.4 (`[src: docs/EVAL_PROTOCOL.md]`), `e5-small-v2` is a general English/text bi-encoder truncated at 256 tokens rather than a code-pretrained dense retriever, because open code-specific encoders would either remain heuristic without target-task tuning or breach hardware/latency constraints on a 16 GB CPU host.

---

## 3.11 Candidate Pool Construction (`A5`) and Pool Recall

Feature extraction and learned reranking operate over a bounded deterministic candidate pool $\mathcal{P}(q) \subseteq \mathcal{D}(R)$ of size $|\mathcal{P}(q)| \le M = 300$ (`PoolConfig`, `src/repolens/retrieve/pool.py:14-27`), frozen under version `"1.0.0"` with configuration hash `config_hash()`:
`k_bm25f = 100`, `k_exact = 100`, `k_dense = 50`, `k_hop = 2`, `max_candidates = 300`.
*(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:77` describes A5 as `BM25F top-100 union B2 top-50 union 1-hop`; actual `pool.py:42-128` fuses `B2` top-100, `B0` top-100, and `B5` top-50 by minimum rank followed by up to 2-hop undirected graph expansion from the top-50 merged seeds.)*

```
Algorithm 4: Deterministic Multi-Channel Candidate Pool Builder (build_candidate_pool)
Input: RetrievalIndex index, FunctionGraphAdj adj, query q,
       PoolConfig cfg (k_bm25f=100, k_exact=100, k_dense=50, max_candidates=300, k_hop=2),
       optional dense_scores
Output: Ordered list pool of at most max_candidates doc indices

1. b2_top <- top k_bm25f sorted by (-round(score, 12), node_id)
2. b0_top <- top k_exact from score_b0_exact(q), same tie-break
3. dense_top <- top k_dense from dense_scores (if supplied), same tie-break
4. For each ranked list L in (b2_top, b0_top, dense_top):
     For rank rk, idx in enumerate(L):
       best_rank[idx] <- min(best_rank.get(idx, +inf), rk)
5. ordered_seeds <- sort(best_rank.keys(), key=(best_rank[idx], node_id(idx)))
6. pool <- deduplicate(ordered_seeds)[:max_candidates]; seen <- set(pool)
7. frontier <- ordered_seeds[:50]
8. For hop = 1 .. cfg.k_hop:
     If len(pool) >= cfg.max_candidates or frontier empty: break
     cand_weights <- max_u in frontier W_fn[u, v] for all unvisited v in adj.undir_adj[u]
     For v in sort(cand_weights, key=(-weight, node_id(v))):
       Append v to pool, seen, and next_frontier
       If len(pool) >= cfg.max_candidates: break
     frontier <- next_frontier[:100]
9. Return pool
```
*Complexity of Algorithm 4:* $O(|\mathcal{F}| \cdot |\text{postings}| + |E_{\text{seed-2hop}}|)$ per query in sparse execution. Pool recall for query $q$ with human relevance judgments $\text{rel}_q : \mathcal{D}(R) \to \{0,1,2\}$ is defined at binary threshold $\ge 1$ (`eval/retrieval/metrics.py:80-85`):
$$
\text{PoolRecall}(q) = \frac{|\mathcal{P}(q) \cap \{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|}{|\{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|} \tag{24}
$$
with the convention $\text{PoolRecall}(q) = 0.0$ if the denominator is zero. An ablation `pool_mode="bm25only"` returns solely `b2_top[:100]` (`pool.py:63-64`).

---

## 3.12 Exact 41-Feature Schema, Normalization, Leakage Isolation, and Exploratory Features

Every `(query_id, doc_id)` pair in $\mathcal{P}(q)$ maps to a 41-dimensional feature vector $\mathbf{x}(q, d) = (\mathbf{x}_L, \mathbf{x}_C, \mathbf{x}_G, \mathbf{x}_R) \in \mathbb{R}^{41}$ frozen under `FEATURE_VERSION = "1.0.2"` with canonical schema hash `81860d5e8db45b9e` (`src/repolens/features/schema.py`, `[src: docs/FEATURES.md]`). Four core guarantees enforce construct validity:
1. **Zero Label Leakage (`extractor.py:124`):** `extract_query_candidate_features` accepts zero label/qrel inputs or split markers; outputs are SHA-256 identical with or without `qrels` on disk.
2. **Lexical Purity (`O16`, `lexical.py:1`):** Computing $\mathbf{x}_L$ (`L1`–`L8`) imports zero graph edges, edge views, or file-level PPR structures. Any Aider-style file-level PPR score (`file_ppr`) is isolated outside the 41 columns under exploratory family `F` (`RESERVED_SYSTEMS["B6f"]`/`["B7f"]`, `families.py:20,48-49`).
3. **Typed-Graph Structural Isolation (`O23` / `D-5-12`, `graph_features.py:1-25`):** Computing $\mathbf{x}_G$ (`G1`–`G14`) takes strictly projected `GraphFeatureEdge(src_idx, dst_idx, cand_idxs, kind, status, candidate_count)` tuples over the active `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:...`, `shuffled:...`), with zero access to `loc_code`, `cyclomatic`, `CONTAINS` edges, or `file_path`. Consequently, comparing `B6 = L+C+R` (27 features) against `B7 = L+C+R+G` (41 features) isolates the marginal contribution of typed graph topology.
4. **Version Restoration History (`v1.0.1` $\to$ `v1.0.2`):** Audit `OD-1` uncovered drift in schema `1.0.1` (`58a3ada6e322a016`: lexical BM25 scores inside `C1`–`C7`, `cyclomatic` inside `G13`, `loc_code` inside graph code); `D-5-12` (`O23`) restored exact orthogonality into `1.0.2` (`81860d5e8db45b9e`) before any human labeling or `--stage final` run.

Let $\mathcal{S}_{10}(q)$ denote the top-$10$ `B2` seeds, $s^*(q)$ the rank-1 `B2` seed, and $\mathcal{E}_{\text{core}} = \{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}\}$, $\mathcal{E}_{\text{typed}} = \{\text{INHERITS}, \text{IMPLEMENTS}, \text{REFERENCES}\}$ (`graph_features.py:11-12`). Explicit closed-form definitions for key non-BM25 lexical and graph features follow before Tables 3.3–3.6 list all 41 columns verbatim.

**Key Lexical Formulas (`lexical.py:34-219`):**
- **`L5` (`tfidf_cosine`):** Over fields $\mathcal{F}_{\text{ndb}} = \{\text{identifier}, \text{docstring}, \text{body}\}$ within $\mathcal{P}(q)$, let $\text{tf}_{\text{ndb}}(t, d) = \sum_{f \in \mathcal{F}_{\text{ndb}}} \text{tf}_f(t, d)$, document weight $w_{t,d} = (1 + \ln \text{tf}_{\text{ndb}}(t, d))\cdot\text{idf}_{\text{ndb}}(t)$ with $\text{idf}_{\text{ndb}}(t) = \ln((N + 1)/(\text{df}_{\text{ndb}}(t) + 1)) + 1.0$, and query weight $w_{t,q} = (1 + \ln \text{qtf}(t))\cdot\text{idf}_{\text{ndb}}(t)$:
$$
\text{L5}(q, d) = \min\!\left(1.0,\; \frac{\sum_{t} w_{t,q}\, w_{t,d}}{\|\mathbf{w}_q\|_2 \, \|\mathbf{w}_d\|_2}\right) \tag{25}
$$
- **`L6` (`query_token_coverage`):** Let $U(q)$ be the distinct query stems (`max(1, |U(q)|)`):
$$
\text{L6}(q, d) = \frac{|\{t \in U(q) : \exists f \in \mathcal{F},\; \text{tf}_f(t, d) > 0\}|}{\max(1, |U(q)|)} \tag{26}
$$
- **`L7` (`exact_ident_match`):** Indicator $\mathbb{I}[\text{q\_low} \in \{\text{nm\_low}, \text{qn\_low}\} \lor \exists t \in T_{\text{ex}}(q) : t \in \{\text{nm\_low}, \text{qn\_low}\}]$ (where `lexical.py:194-199` checks lowercase equality or substring containment against `name.lower()` and `qualified_name.lower()`).
- **`L8` (`name_fuzzy_score`):** Splitting identifiers into lowercase subtokens $A = \text{split\_code\_identifier}(q)$, $B = \text{split\_code\_identifier}(\text{name}(d))$, let $w_{\max}$ scan $w \in \{q_{\text{low}}\} \cup \text{words}(q_{\text{low}})$ truncated at 96 characters for Levenshtein distance `lev`:
$$
\text{L8}(q, d) = 0.5 \, \frac{|A \cap B|}{|A \cup B|} + 0.5 \, \max_{w} \left(1 - \frac{\text{lev}(w_{[:96]}, \text{nm\_low}_{[:96]})}{\max(1, |w_{[:96]}|, |\text{nm\_low}_{[:96]}|)}\right) \tag{27}
$$

**TABLE 3.3.** Lexical Feature Family `x_L` (`L1`–`L8`, 8 Features; `src/repolens/features/lexical.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing Policy | Code Location |
|---|---|---|---|---|---|
| `L1` | `bm25_body` | Single-field BM25 on `body` ($k_1=1.2, b=0.75$) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:143` |
| `L2` | `bm25_name` | Single-field BM25 on `identifier` (`name`, `qname`, `sig`) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:144` |
| `L3` | `bm25_doc` | Single-field BM25 on `docstring` / leading comment | $[0, \infty)$ | `0.0` if missing/no match | `bm25.py:347`, `lexical.py:145` |
| `L4` | `bm25_path` | Single-field BM25 on `repo_rel_path` | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:146` |
| `L5` | `tfidf_cosine` | Eq. (25) over `identifier + docstring + body` | $[0, 1]$ | `0.0` if empty norm | `lexical.py:65-124` |
| `L6` | `query_token_coverage` | Eq. (26) distinct stemmed $U(q)$ hit fraction across $\mathcal{F}$ | $[0, 1]$ | `0.0` if $U(q)=\emptyset$ | `lexical.py:186-187` |
| `L7` | `exact_ident_match` | Binary indicator on exact/substring `q_ex` vs `name`/`qname` | $\{0, 1\}$ | `0.0` if empty query | `lexical.py:191-202` |
| `L8` | `name_fuzzy_score` | Eq. (27) $0.5\,\text{Jaccard} + 0.5\,(1 - \text{norm\_lev})$ | $[0, 1]$ | `0.0` if empty inputs | `lexical.py:34-62` |

**TABLE 3.4.** Code-Field Feature Family `x_C` (`C1`–`C12`, 12 Features; `src/repolens/features/extractor.py:290-305`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `C1` | `kind_id` | `1.0` if `doc_class_id[u]` non-empty else `0.0` | $\{0, 1\}$ | *Discrepancy:* `FEATURES.md:30` documents `{0,1,2,3}`; `extractor.py:291` emits `{0,1}` (methods vs free functions) since retrieval universe is functions only | `extractor.py:291` |
| `C2` | `loc_code` | `fm.loc_code` (`function_metrics`) | $\mathbb{Z}_{\ge 1}$ | Fallback `max(1, end_line - start_line + 1)` if metrics missing | `extractor.py:292-294` |
| `C3` | `loc_comment` | `fm.loc_comment` inside function span | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:295` |
| `C4` | `cyclomatic` | `fm.cyclomatic` $= 1 + \sum \text{decisions}$ | $\mathbb{Z}_{\ge 1}$ | `1.0` if metrics missing | `extractor.py:296` |
| `C5` | `max_nesting` | `fm.max_nesting` control-flow depth | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:297` |
| `C6` | `param_count` | `fm.param_count` formal parameter count | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:298` |
| `C7` | `return_count` | `fm.return_count` return/yield statements | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:299` |
| `C8` | `call_count` | `fm.call_count` syntactic call AST nodes | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:300` |
| `C9` | `is_test` | `1.0` if `doc.is_test` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:301` |
| `C10` | `visibility_ordinal` | Map `{unknown:0, private:1, internal:2, package:3, protected:4, public:5}` | $\{0..5\}$ | `0.0` if unknown/missing node | `extractor.py:34-41,302` |
| `C11` | `has_docstring` | `1.0` if `doc.docstring.strip()` non-empty else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:303` |
| `C12` | `is_trivial` | `1.0` if `loc_code <= 3.0 and call_count <= 1.0` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:304` |

**Typed-Graph Distance and Best-Path Formulas (`graph_features.py:54-234`):**
For candidate $c$, let $k_{\max} = 3$ (cap distance $k_{\max} + 1 = 4.0$) and `path_cap = 50`:
- **`G1`–`G3`:** Shortest BFS hop distances up to $k_{\max}=3$ from $\mathcal{S}_{10}(q)$ over `resolved` edges in $\mathcal{E}_{\text{core}}$: undirected (`G1`), directed $\text{seed} \to c$ (`G2`), and directed $c \to \text{seed}$ (`G3`), returning $4.0$ if unreachable or $\mathcal{S}_{10}(q) = \emptyset$.
- **`G13` (`best_path_resolved_frac`):** Over directed simple paths $\pi = (e_1, \dots, e_L)$ ($1 \le L \le 3$) from any $s \in \mathcal{S}_{10}(q)$ to $c$ over `resolved` ($\rho(e_j)=1$) and `ambiguous` ($\rho(e_j)=0$) edges in $\mathcal{E}_{\text{core}}$, `G13` selects the path minimizing the tuple $(\text{len}(\pi),\, -\sum_{e \in \pi} \rho(e))$:
$$
\text{G13}(q, c) = \begin{cases} 1.0 & \text{if } c \in \mathcal{S}_{10}(q), \\ \dfrac{1}{|\pi^*|} \sum_{e \in \pi^*} \mathbb{I}[\sigma(e) = \text{resolved}] & \text{if such } \pi^* \text{ exists with } |\pi^*| \le 3, \\ 0.0 & \text{otherwise.} \end{cases} \tag{28}
$$

**TABLE 3.5.** Typed-Graph Feature Family `x_G` (`G1`–`G14`, 14 Features; `src/repolens/features/graph_features.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Code Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `G1` | `undir_seed_dist` | Min undirected BFS dist $\mathcal{S}_{10} \leftrightarrow c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if $>3$ or unreachable | `graph_features.py:135,218` |
| `G2` | `dir_seed_to_cand_dist` | Min directed BFS dist $\mathcal{S}_{10} \to c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:136,219` |
| `G3` | `dir_cand_to_seed_dist` | Min directed BFS dist $c \to \mathcal{S}_{10}$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:137,220` |
| `G4` | `resolved_in_degree` | Count of resolved non-`CONTAINS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | *Discrepancy:* counts all resolved non-`CONTAINS` (incl. `TESTS`/`IMPORTS`) vs `FEATURES.md:50` | `graph_features.py:98-100` |
| `G5` | `resolved_out_degree` | Count of resolved non-`CONTAINS` edges leaving $c$ | $\mathbb{Z}_{\ge 0}$ | Same as `G4` for outgoing edges | `graph_features.py:98-99` |
| `G6` | `weighted_in_degree` | $\sum_{\text{in resolved}} 1.0 + \sum_{\text{in ambig}} 1/\max(c\_\text{cnt}, |\text{cand}|)$ | $[0, \infty)$ | `0.0` if none | `graph_features.py:102,122` |
| `G7` | `weighted_out_degree` | $\sum_{\text{out resolved}} 1.0 + \sum_{\text{out ambig}} 1.0$ | $[0, \infty)$ | *Discrepancy:* adds `+1.0` per outgoing ambiguous edge rather than `+1/c` (`FEATURES.md:53`) | `graph_features.py:101,118` |
| `G8` | `typed_degree` | Incident $\mathcal{E}_{\text{typed}}$ (`INHERITS+IMPLEMENTS+REFERENCES`), resolved+ambiguous | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:103-105,119-124` |
| `G9` | `unresolved_dyn_out_frac` | $(N_{\text{unres\_calls}} + N_{\text{dyn\_calls}}) / N_{\text{total\_out\_calls}}$ | $[0, 1]$ | `0.0` if denominator $0$; no `call_count` fallback (`FEATURES.md:55`) | `graph_features.py:198-207` |
| `G10` | `seeds_within_k_hops` | $|\{s \in \mathcal{S}_{10} : \text{undir\_dist}(s, c) \le 3\}|$ | $\{0..10\}$ | `0.0` if disconnected | `graph_features.py:140-146` |
| `G11` | `simple_paths_from_seeds` | Count of simple directed paths $\mathcal{S}_{10} \to c$ of length $\le 3$ over resolved+ambiguous $\mathcal{E}_{\text{core}}$ | $\{0..50\}$ | Capped at `50`; `simple_paths_capped` returned in memory/meta (`extractor.py:366`) | `graph_features.py:153-194` |
| `G12` | `graph_b4_ppr_score` | Max-normalized B4 PPR score ($\alpha=0.85$, top-20 B2 seeds) | $[0, 1]$ | `0.0` if empty graph/seeds | `extractor.py:172-173`, `graph_features.py:229` |
| `G13` | `best_path_resolved_frac` | Eq. (28) resolved fraction on shortest, highest-resolved path | $[0, 1]$ | `1.0` if $c \in \mathcal{S}_{10}$; `0.0` if unreachable | `graph_features.py:209-215` |
| `G14` | `tests_in_degree` | Count of `resolved` `TESTS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:106-107` |

**TABLE 3.6.** Repository-Context Feature Family `x_R` (`R1`–`R7`, 7 Features; `src/repolens/features/extractor.py:306-352`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `R1` | `same_file_best_seed` | $\mathbb{I}[\text{file}(c) = \text{file}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing seed/file | `extractor.py:307` |
| `R2` | `same_class_best_seed` | $\mathbb{I}[\text{class}(c) = \text{class}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing class | `extractor.py:308` |
| `R3` | `dir_tree_dist_best_seed` | $\min(10,\, |\text{dirs}(c) \setminus \text{LCP}| + |\text{dirs}(s^*) \setminus \text{LCP}|)$ | $\{0..10\}$ | `10.0` if seed missing | `extractor.py:58-69,309` |
| `R4` | `parent_module_bm25f` | $\max_{d' \in \text{parent}(c)} S_{\text{B2}}(q, d')$ (enclosing class else file) | $[0, \infty)$ | `0.0` if empty | `extractor.py:314-315` |
| `R5` | `sibling_max_name_bm25` | $\max_{d' \in \text{parent}(c) \setminus \{c\}} S_{\text{bm25\_name}}(q, d')$ | $[0, \infty)$ | `0.0` if no siblings | `extractor.py:316-317` |
| `R6` | `import_graph_hop_dist` | Min undirected BFS dist over resolved `IMPORTS` between $\text{file}(s^*)$ and $\text{file}(c)$ ($\text{max\_hops}=5$) | $\{0..6\}$ | `6.0` if disconnected or distance $>5$ | `extractor.py:72-105,318-323` |
| `R7` | `linked_test_max_name_bm25` | $\max_{t \in \text{tests}(c)} S_{\text{bm25\_name}}(q, t)$ | $[0, \infty)$ | *Discrepancy:* `extractor.py:214-218` collects both resolved and candidate `TESTS` edges (vs resolved-only in `FEATURES.md:72`) | `extractor.py:214-218,324` |

**Per-Query Min–Max Normalization, Within-Fold Standardization, and Exploratory Features:**
Every emitted feature $x_j$ also emits a query-normalized twin `norm_<name>` across $\mathcal{P}(q)$ (`_min_max_norm_column`, `extractor.py:47-55`):
$$
\text{norm\_}x_j(q, d) = \begin{cases} \dfrac{x_j(q, d) - \min_{d' \in \mathcal{P}(q)} x_j(q, d')}{\max_{d' \in \mathcal{P}(q)} x_j(q, d') - \min_{d' \in \mathcal{P}(q)} x_j(q, d')} & \text{if } \max - \min > 0, \\ 0.0 & \text{otherwise.} \end{cases} \tag{29}
$$
Separately, outside the 41 frozen features (`families.py:11-21`), two exploratory channels exist:
- **`D1` (`dense_pool_cosine`) & `D2` (`dense_pool_zscore`):** Computed strictly over $\mathcal{P}(q)$ (`score_pool_dense`, `dense.py:196-234`) for systems `B6d` (`L+C+R+D`) and `B8` (`L+C+R+G+D`). *(Discrepancy note: despite its column name `dense_pool_zscore` retained from `ANALYSIS_PLAN.md:46`, `dense.py:231-233`, `dataset.py:356-359`, and `cv.py:594-597` compute reciprocal rank $D_2 = 1.0 / (\text{rk} + 1)$ for dense rank $\text{rk} \ge 1$ within $\mathcal{P}(q)$, so $D_2 \in (0, 0.5]$ rather than a z-score.)*
- **`file_ppr` (Family `F`):** Optional Aider-style `score_b4a_aider_file_ppr` feature for exploratory experiment `X8` (`B6f`, `B7f`).

---

## 3.13 Learning to Rank, Hyperparameter Grids, and Nested CV (`src/repolens/rank/`)

Supervised rankers (`src/repolens/rank/learners.py`, `cv.py`, `families.py`) compare feature systems on identical pools (`O9`–`O10`, `O15`). System families span `B6` (`L+C+R`, 27 features), `B7` (`L+C+R+G`, 41 features), `B6a` (`L+C`, 20), `B7a` (`L+C+G`, 34), `B6d` (`L+C+R+D`, 29), `B8` (`L+C+R+G+D`, 43), the 8-subset `X2` lattice, and exploratory `B6f`/`B7f`.

### Model Objectives and Determinism Settings

Three O10 learners (`O10_LEARNERS = ("lr", "lgbm_gbdt", "lgbm_ranker")`, plus optional regression `lgbm_reg`) are implemented with fixed master seed `DEFAULT_SEED = 20260101` (`learners.py:18-21,206-381`):

1. **Logistic Regression (`lr`, Pointwise Classification):** Binary targets $y_{\text{bin}} = \mathbb{I}[\text{rel} > 0]$. Features are standardized strictly within the training split using `StandardScaler`: $\tilde{x}_{ij} = (x_{ij} - \mu_j)/\sigma_j$ (replacing $\sigma_j=0$ with $1.0$). Optimization minimizes L2-regularized class-weighted binary cross-entropy via `lbfgs` (`max_iter=1000`, `class_weight="balanced"`, positive weight $n / (2 n_+)$ and negative weight $n / (2 n_-)$):
$$
\mathcal{L}_{\text{LR}}(\mathbf{w}, b) = \frac{1}{2C}\|\mathbf{w}\|_2^2 + \sum_{i=1}^{n_{\text{tr}}} \omega_{y_i}\left[-y_i \ln \sigma(z_i) - (1-y_i)\ln(1-\sigma(z_i))\right], \quad z_i = \tilde{\mathbf{x}}_i^\top \mathbf{w} + b \tag{30}
$$
Prediction scores emit clipped probabilities $\sigma(\text{clip}(z_i, -50, 50))$. Grid: $C \in \{0.01, 0.1, 1.0, 10.0\}$ (4 configurations).

2. **LightGBM GBDT (`lgbm_gbdt`, Binary Pointwise Boosting):** Additive ensemble $F_T(\mathbf{x}) = \sum_{t=1}^{T} f_t(\mathbf{x})$ (`objective="binary"`, $T_{\max} = 300$, early stopping patience $20$ rounds on validation log-loss when validation has $\ge 2$ classes). At step $t$, each leaf $j$ receives Newton weight from binary log-loss gradients $g_i = \hat{p}_i - y_i$ and Hessians $h_i = \hat{p}_i(1 - \hat{p}_i)$:
$$
w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda_{L2}} \tag{31}
$$

3. **LightGBM LambdaRank / LambdaMART (`lgbm_ranker`, Listwise Pairwise Ranking):** Minimizes smooth pairwise cross-entropy weighted by the NDCG swap delta (`objective="lambdarank"`, `label_gain=[0, 1, 3]`, `lambdarank_truncation_level=20`, `eval_at=[10]`, early stopping `20` rounds on inner-validation NDCG@10 when validation contains $\ge 2$ grades). For every same-query pair $(i, j)$ with $\text{rel}_i > \text{rel}_j$ and gain $G(r) = 2^r - 1 \in \{0, 1, 3\}$:
$$
\Delta \text{NDCG}_{ij} = \frac{|G(\text{rel}_i) - G(\text{rel}_j)|}{\text{IDCG}@20} \left|\frac{1}{\log_2(\text{rank}_i + 1)} - \frac{1}{\log_2(\text{rank}_j + 1)}\right|, \qquad \lambda_{ij} = \frac{-\sigma_{\text{L}}}{1 + e^{\sigma_{\text{L}}(s_i - s_j)}}\, \Delta \text{NDCG}_{ij} \tag{32}
$$
Summing $\lambda_i = \sum_{j : \text{rel}_i > \text{rel}_j} \lambda_{ij} - \sum_{k : \text{rel}_k > \text{rel}_i} \lambda_{ki}$ and second derivatives $h_{ij} = -\sigma_{\text{L}}\lambda_{ij}(1 + \lambda_{ij}/\Delta\text{NDCG}_{ij})$ yields exact leaf updates analogous to Eq. (31).

Both `lgbm_gbdt` and `lgbm_ranker` search the exact 32-point Cartesian grid (`learners.py:29-47`):
`num_leaves` $\in \{4, 8\}$, `min_data_in_leaf` $\in \{20, 50\}$, `learning_rate` $\in \{0.03, 0.1\}$, `feature_fraction` $\in \{0.7, 1.0\}$, `lambda_l2` $\in \{1.0, 10.0\}$. Bitwise reproducibility sets `num_threads=1`, `deterministic=True`, `force_col_wise=True`, `random_state = feature_fraction_seed = bagging_seed = data_random_seed = seed`, and outer fold $f$ uses `seed + out_f`.

### Repo-Grouped Nested Cross-Validation, Primary Learner Selection, and `O15`

Nested CV (`run_nested_cv`, `src/repolens/rank/cv.py:209-401`) excludes all `test` and `weak_only` repositories (asserting zero repo overlap at every inner and outer fold via `assert_repo_disjoint`), groups 22 `TRAINVAL` repositories into 5 stratified folds, and selects the single primary learner per `O10` (`select_primary_learner`, `cv.py:404-428`) via maximum mean inner-CV NDCG@10 averaged equally across `B6` and `B7` (`0.5 * (b6_inner_ndcg10 + b7_inner_ndcg10)`). Out-of-fold predictions apply **`O15` end-to-end scoring** (`score_query_end_to_end`, `cv.py:36-49`): pool candidates are ordered by `(-model_score, -b2_bm25f_score, doc_id)`, and any unpooled `B2` tail documents append in their `B2` rank order. Pathological single-class training slices fall back cleanly to log-odds prior intercept (`learners.py:255-260`), and zero-positive queries receive `ndcg=0.0` (with an explicit count logged cleanly rather than dropped).

```
Algorithm 5: Strict Repo-Grouped 5x4 Nested Cross-Validation (run_nested_cv)
Input: RankDataset dataset, system S, learners L=("lr","lgbm_gbdt","lgbm_ranker"),
       folds_by_repo F, optional extra_train_rows (non-val only), seed=20260101
Output: Per-learner OOF predictions, fold records, inner/OOF NDCG@10

1. cv_repos <- sorted(repos in dataset \ (dataset.test_repos union dataset.weak_only_repos))
2. outer_folds <- group cv_repos by F[r]  // 5 folds over 22 TRAINVAL repos
3. For each learner lname in L:
     For each out_f in outer_folds:
       test_r <- outer_folds[out_f]; train_r <- cv_repos \ test_r
       assert_repo_disjoint(train_r, test_r)
       // Inner <=4-fold CV tuning over train_r
       For each cfg in hyperparameter_grid(lname):
         For each val_f in folds(train_r):
           tr_in <- train_r \ val_f; val_in <- val_f
           assert_repo_disjoint(tr_in, val_in)
           tr_rows <- split_rows(tr_in) + extra_train_rows (if disjoint from val_in)
           val_rows <- split_rows(val_in)
           model <- fit_learner(lname, cfg, tr_rows, val_rows, seed=seed+out_f)
           val_ndcg <- mean(NDCG@10 on score_query_end_to_end(predict(model, val_rows)))
           record val_ndcg and model.n_estimators_used
         Select cfg* maximizing mean(val_ndcg); n_est* <- median(best_iterations)
       // Refit on full outer train_r (including optional disjoint extra_train_rows)
       model* <- fit_learner(lname, cfg*, tr_outer, n_estimators=n_est*, seed=seed+out_f)
       Predict OOF scores on test_r; evaluate O15 end-to-end & fixed-pool metrics
4. Return learner summaries, OOF predictions, and SHA-256 model_hashes
```
*Complexity of Algorithm 5:* For $|\text{outer}| = 5$, $|\text{inner}| = 4$, and $|G| \in \{4, 32\}$ grid configs, each run executes $5 \cdot (4|G| + 1)$ model fits ($85$ LR fits; $645$ LGBM fits).

---

## 3.14 Deterministic Evidence Bundles and Audit Protocol (`src/repolens/evidence/`, `audit/`)

Every ranked hit $d$ returned for query $q$ can emit a schema-validated, byte-deterministic evidence bundle (`src/repolens/evidence/builder.py`, `schema.json` `1.0.0`, `O17`–`O18`) built purely from `GraphIR`, `RetrievalIndex`, verified disk slices, and optional ranker feature attributions—using **zero generative models (`I2`) and zero free text**.

### Lexicographic Path Selection (`O17`)

Given top-$10$ `B2` seeds $\mathcal{S}_{10}(q)$ and target node $v_d$ over allowed edge kinds $\{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}, \text{TESTS}, \text{IMPORTS}\}$, undirected adjacency (`paths.py:91-126`) retains up to `MAX_NEIGHBORS_PER_NODE = 64` edges sorted by `(-conf_rank, edge.id, neighbor)`. Bounded cycle-free BFS (`max_hops = 3`, `MAX_COLLECTED_PATHS = 64`, `max_results = 4`) runs in two tiers (`builder.py:323-329`, `paths.py:129-173`):
1. **Tier 1 (`resolved` only):** Explores strictly `status == resolved` edges. If one or more paths exist, Tier 1 succeeds.
2. **Tier 2 (`ambiguous` fallback):** Only if Tier 1 yields zero paths, searches including `status == ambiguous` edges capped at `candidate_count <= 3` (`paths.py:109`).
3. **Abstention (`NO_RESOLVED_PATH`):** If neither tier finds a path (or if $v_d \in \mathcal{S}_{10}(q)$, yielding direct seed status), the bundle explicitly emits statement `no_resolved_path` (`tier = "none"`).

Every candidate path $\pi = (s_1, \dots, s_L)$ minimizes the lexicographic path objective (`_path_sort_key`, `paths.py:83-88`):
$$
\kappa(\pi) = \Big(|\pi|,\;\; -|\{s \in \pi : \text{conf}(s) = \text{HIGH}\}|,\;\; |\{s \in \pi : \text{conf}(s) \ne \text{HIGH}\}|,\;\; \big(\text{id}(s_1), \dots, \text{id}(s_{|\pi|})\big)\Big) \tag{33}
$$
*(Code/doc discrepancy note: `docs/VIVA_QA.md:112` states that `MEDIUM` confidence beats `LOW` confidence in path tie-breaking; `_path_sort_key` in `paths.py:85-88` explicitly distinguishes `HIGH` vs non-`HIGH` via `-high_cnt` and `non_high_cnt = len - high_cnt`, treating `MEDIUM` and `LOW` identically before edge-ID tie-breaking, although neighbor adjacency sorting at line 123 sorts `HIGH > MEDIUM > LOW`.)*

### Statement Labels, Templated Explanations, and ML Attribution

All natural-language explanations render strictly through slot-filled templates in `src/repolens/evidence/templates/en.yaml` (`_format_statement`, `builder.py:51-73`), each carrying one structural epistemic label:
- **`VERIFIED`:** Direct definition byte span verified via `SourceReader` against file SHA-256 (`definition`), `CONTAINS` hierarchy (`containment`), lexical field match counts/tokens (`lexical_match`), or `RESOLVED` graph edge (`call_resolved`, `import_resolved`, `inherits_implements_resolved`, `references_resolved`, `tests_resolved`).
- **`INFERRED`:** Graph edges with `status == AMBIGUOUS` (`call_ambiguous`, stating candidate count and up to 5 target labels; note `en.yaml:18-20` wording `"Possible {kind} from ... to one of ..."` vs `"Ambiguous reference"` in `VIVA_QA.md:115`) or linear/TreeSHAP model attribution (`ml_attribution`).
- **`HEURISTIC` / `LIMITATION`:** Partial-parse file warning (`partial_file_warning`), per-language `capability_caveat` (`resolution_depth` + static limitation), or `no_resolved_path` (`LIMITATION`). Label **`OBSERVED`** is explicitly guarded as unused at runtime (`builder.py:62-63`).

When a supervised ranker supplies per-feature contributions $\phi_j$ (`TrainedRanker.explain_contributions`, `learners.py:134-158`)—exact standardized contributions $\phi_j = \tilde{x}_j w_j$ for `lr` and exact TreeSHAP `pred_contrib=True` excluding bias for LightGBM—the bundle records family totals $\Phi_F = \sum_{j \in F} \phi_j$ ($F \in \{L, C, R, G, D\}$) and the top-$5$ features ranked by $(-|\phi_j|, \text{name}_j)$ (`builder.py:361-386`).

---

## 3.15 Comprehension Cards, Structural Analysis, and Implemented UI (`comprehend/`, `ui/`, `ask/`)

Beyond per-query evidence, RepoLens implements a deterministic multi-level comprehension subsystem (`src/repolens/comprehend/cards.py`, `render.py`) generating structured JSON/Markdown views at **five granularity levels**:
1. **Line (`line`):** Maps line `[l_a, l_b]` within a file to its enclosing AST node (`NodeRecord`), overlapping `CALLS`/`REFERENCES` call sites, and AST syntactic construct tags (control-flow keywords, branches).
2. **Function (`function`):** Summarizes signature, complexity/nesting/LOC/parameter/return/call metrics, callers, callees (with ambiguity counts), references, linked `TESTS` functions (explicitly static structural linkage, **not** runtime code coverage), and containing hierarchy.
3. **File (`file`):** Summarizes `loc_total`/`loc_code`/`parse_status`, contained classes and functions, resolved/unresolved `IMPORTS`, imported-by dependents, test links, and top local functions by cyclomatic complexity or degree.
4. **Module (`module`):** Aggregates directory prefixes (`module` prefix depth), internal vs cross-module dependencies, module-level static test links, and fan-in/fan-out counts.
5. **Project (`project`):** Computes repository-wide language mix, parse health, strongly connected **import/call cycles** via deterministic Tarjan SCC (`_tarjan_scc`, `cards.py:43-83`, reporting all components of size $\ge 2$ or self-loops), and architectural **hubs** ranked by global Personalized PageRank (`_run_power_ppr` with uniform personalization $p_i = 1/N$ at $\alpha=0.85$).

In Phase 6 (`src/repolens/ui/server.py`, `intake.py`, `security.py`, `src/repolens/ask/`), an implemented localhost web server (`repolens ui`) exposes a minimal landing page (`ui/static/index.html`) supporting local directory scanning, ZIP archive upload, or read-only GitHub URL clone intake (`git clone --depth 1`) alongside a rule-based deterministic question router (`ask/rules.yaml`, `ask/router.py`, `ask/answer.py`). Advanced educational features (predict-then-reveal quizzes, improvement findings, system-design prompts) remain **DESIGNED / NOT EVALUATED** (detailed in Section 6.4).

---

## 3.16 Benchmark Selection, Splits, Annotation Protocol, and Safeguards (`src/repolens/qa/`)

### Corpus Quotas (`O1`) and Frozen Split Construction (`O2`)

From the 42-repository master manifest (`corpus/manifest.yaml`, Section 3.3 and Appendix I), `select_benchmark_corpus` (`src/repolens/qa/splits.py:125-210`) deterministically selects $30$ benchmark repositories honoring frozen per-language quotas (`O1_QUOTAS`: Python 5, Java 5, Go 5, JavaScript 4, TypeScript 4, C++ 4, C 3) using seeded SHA-256 tie-breaking (`seed = 20260301`) preferring $5\text{K} \le \text{LOC}_{\text{code}} \le 100\text{K}$, `clean_parse_rate >= 0.9`, and `func_count >= 200`; the remaining $12$ repositories enter `weak_only` for weak-supervision experiments (`X5`).

`freeze_ml_splits` (`splits.py:212-317`) locks `bench/splits.json` (lock hash validated by `verify_splits_lock`):
- **`TEST` split (8 repositories):** Drawn strictly from `eval_role=heldout` matching `O2_TEST_QUOTAS` (`python`: 2 [`rich`, `typer`]; 1 each for `c` [`libuv`], `cpp` [`spdlog`], `go` [`cobra`], `java` [`javapoet`], `javascript` [`axios`], `typescript` [`ky`]). Note two audited interventions recorded in Decisions `D-5-13` and `D-5-14` (`[src: bench/splits.json]`, `[src: results/audit/OWNER_DECISIONS.md]`): (1) C++ test candidate `spdlog` has macro-heavy `clean_parse_rate = 0.1899` (`tier1_files_parsed = 60`, `tier1_files_partial = 128`, `funcs_extracted = 2651`, `funcs_in_partial_files = 2575`) and carries an explicit documented `clean_parse_exceptions` exemption (`D-5-13`) preserving partial-parse generalization testing; and (2) `fmt` (`train_fold_4`) and `spdlog` (`test`) were swapped under `D-5-14` so `spdlog` sits in `test` without parser/resolver tuning.
- **`TRAINVAL` split (22 repositories):** Partitioned via language-stratified round-robin modulo 5 into `train_fold_0..4` (`{0:5, 1:5, 2:4, 3:4, 4:4}` repos).

### Question Taxonomy, Blind Pooling, Inter-Rater Agreement, and Freeze Guardrails

Target human queries (`qa/benchmark.py:22-29`, planned total 240–300 across 30 repos, ~8–10/repo, `PENDING-HUMAN-LABELS`) follow six taxonomy categories (`exact_symbol` target 20%, `behaviour_how` 25%, `control_flow` 15%, `dependency` 15%, `error_path` 15%, `test_coverage` 10%) authored strictly by human engineers without LLM generation (`bench/questions/*.yaml` currently empty stubs). For each query, `build_annotation_pool` (`benchmark.py:212-328`) forms the blind union of top-$10$ (`top_s=10`) hits across `("B1", "B2", "B3", "B4", "B5")` (plus a planned supplementary pool depth 5 from rankers if pool diversity requires expansion), strips all `system_ranks`/scores, shuffles candidates deterministically per `(seed, qid)`, and exports self-contained JSONL/HTML annotation packs (`generate_label_pack`, `benchmark.py:331-450`).

Human raters score every candidate on a 3-point ordinal scale: **`0` = Irrelevant**, **`1` = Supporting** (helpful context/caller/callee/helper), **`2` = Direct Evidence** (directly implements/answers the query). Inter-rater agreement on double-annotated overlaps computes exact agreement, Cohen's $\kappa$, and **quadratic weighted $\kappa$** on $\{0,1,2\}$ (`compute_inter_rater_agreement`, `benchmark.py:540-593`):
$$
w_{ij} = \frac{(i - j)^2}{4}, \qquad \kappa_w = 1 - \frac{\sum_{i,j=0}^2 w_{ij} O_{ij}}{\sum_{i,j=0}^2 w_{ij} E_{ij}} \tag{34}
$$
Disagreements route blindly to `generate_adjudication_pack`, and `verify_qrels` asserts every judged `doc_id` maps to a live snapshot `FUNCTION`.

Strict **`TEST` isolation** (`guard_test_split`, `splits.py:354-420`) raises `PermissionError` on any training, tuning, or pool command touching `test` repos unless `--final` is explicitly supplied, and appends every permitted `TEST` access to `bench/test_access.log`. *(Historical note, `[src: docs/EVAL_PROTOCOL.md:88]`): `bench/test_access.log` currently contains one 164-byte log line from a transient Phase 3 smoke run of `qa pool --final` executed before labels existed (`docs/LIMITATIONS_AND_FUTURE_WORK.md:12` inaccurately states `0 bytes`); no labels existed then or now.* Secondary weak supervision (`src/repolens/qa/weak.py`) harvests docstring lead sentences, descriptive single-commit diffs touching 1–4 functions (`_git_commit_weak_pairs`), and resolved call-neighbor pairs strictly from `train` + `weak_only` splits, while E9 transfer (`src/repolens/exp/swebench_e9.py`) screens SWE-bench Verified (`<= 350 KLOC`, non-test repos) yielding **11 qualified repositories and 425 instances** audited without clones present (`[src: results/phase4/dev/e9.json]`; zero-shot execution `[PENDING: target repos not cloned]`).

---

# 4. Evaluation Methodology and Threats to Validity

Evaluating an offline, polyglot code-understanding and retrieval pipeline requires separating deterministic structural measurements (RQ-A1–RQ-A3) from confirmatory machine-learning retrieval hypotheses (RQ-B). This section specifies every metric formula, statistical inference procedure, experimental control, and threat to validity governing Sections 5 and 6. Unless explicitly noted as `POST-HOC/EXPLORATORY`, statistical designs follow the frozen protocol in `docs/ANALYSIS_PLAN.md` and `docs/EVAL_PROTOCOL.md`.

---

## 4.1 Metrics and Formal Specifications

### Definition-Set Parity and Oracle Matching

Let $\mathcal{S}_A(R) = \{(f, \text{name}, \ell_{\text{start}})\}$ and $\mathcal{S}_B(R)$ denote deduplicated definition sets extracted by tools $A$ and $B$ over identical file lists (`collect_repolens_file_list`, `src/repolens/eval/tools/common.py`). Under line-offset tolerance $\tau \in \{0, 1, 3\}$ (`_match_symbol_sets`, `src/repolens/eval/runner.py:112-160`), an element $(f, n, \ell) \in \mathcal{S}_A$ matches an unmatched element $(f, n, \ell') \in \mathcal{S}_B$ if $|\ell - \ell'| \le \tau$ (case-insensitive normalized path/identifier match; strict matching uses $\tau=0$ and lenient default matching uses $\tau=3$). Let $M_\tau(A, B)$ denote the maximum bipartite match cardinality within matching `(file, name)` buckets:
$$
P_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_A|}, \qquad R_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_B|}, \qquad J^{(\tau)}(A, B) = \frac{M_\tau(A, B)}{|\mathcal{S}_A| + |\mathcal{S}_B| - M_\tau(A, B)} \tag{35}
$$
**Construct distinction:** Comparing two heuristic extractors measures **inter-tool agreement**, not ground-truth accuracy; only when $\mathcal{S}_B$ is the exact standard-library Python `ast` oracle (`ast_oracle_wrapper.py`) does $R$ measure parser recall (`IMPLEMENTED+MEASURED` on the 7 Python corpus repositories and 2 `dev` Python repositories).

### Call-Resolution Outcome Taxonomy and Quality Metrics

Automated structural runs record corpus resolution distributions over all emitted edges (`T3_call_resolution.csv`, `T4_import_and_tests.csv`), whereas accuracy requires human-verified oracles (`score_human_gold_jsonl`, `src/repolens/eval/metrics.py:133-227`):
- **Micro-benchmark precision/recall/$F_1$:** Over exact category-level call pairs `(src_qname, dst_qname)`, Eq. (36) defines `precision_recall_f1` (`metrics.py:13-25`):
$$
\text{Prec} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \qquad \text{Rec} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \qquad F_1 = \frac{2\,\text{Prec}\cdot \text{Rec}}{\text{Prec} + \text{Rec}} \tag{36}
$$
- **Human gold call-audit taxonomy (`score_human_gold_jsonl`, `metrics.py:168-208`):** Audited call-site items carry gold labels $\in \{\text{EXACT}/\text{RESOLVED},\; \text{EXTERNAL}/\text{UNRESOLVED},\; \text{DYNAMIC},\; \text{AMBIGUOUS},\; \text{CANNOT\_DETERMINE}\}$. `CANNOT_DETERMINE` items are excluded from precision/recall denominators, triggering an explicit quality warning (`cannot_determine_guard_triggered`) whenever their fraction exceeds $5\%$ (`cd_rate > 0.05`, `metrics.py:151`). A prediction `pred` earns: (i) `TP` under `EXACT` iff `status="resolved"` and target matches `gold_target` (`FP` and `FN` if wrong target; `FN` if non-resolved); (ii) exact status correctness under `EXTERNAL` (`unresolved`) and `DYNAMIC` (`dynamic`), with any over-confident `resolved` prediction counted as `FP`; and (iii) `AMBIGUOUS` correctness iff `status="ambiguous"` and `gold_target` lies inside `candidate_qnames` (`candidate recall@k`). Currently, human gold call precision across the 42-repo corpus remains **`PENDING-HUMAN-LABELS`**.

### Cyclomatic Complexity Agreement and Bland–Altman Dispersion

For matched functions $(m_i^{\text{RL}}, m_i^{\text{BL}})_{i=1}^{n_R}$ within repository $R$ matched by `(file_path, name, start_line)` (`run_complexity_eval`), tie-aware Spearman rank correlation (`spearman_rank_corr`, `src/repolens/eval/metrics.py:102-130`) assigns average ranks $r_x, r_y$ to ties and computes:
$$
\rho_S = \frac{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)(r_{y,i} - \bar{r}_y)}{\sqrt{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)^2}\sqrt{\sum_{i=1}^{n_R} (r_{y,i} - \bar{r}_y)^2}} \tag{37}
$$
alongside exact-match rate $\frac{1}{n_R}\sum_i \mathbb{I}[m_i^{\text{RL}} = m_i^{\text{BL}}]$ and mean absolute difference $\text{MAD} = \frac{1}{n_R}\sum_i |m_i^{\text{RL}} - m_i^{\text{BL}}|$. In the exploratory Bland–Altman comparison on the 16 `dev` repositories (`calc_exploratory_summary.py`), letting $\delta_i = m_i^{\text{RL}} - m_i^{\text{BL}}$, mean signed bias $\bar{\delta}$, sample standard deviation $s_\delta$, and 95% Limits of Agreement (`LoA`) are computed as $\bar{\delta} \pm 1.96\, s_\delta$.

### Efficiency, Scaling Laws, Amdahl Decomposition, and Break-Even Analysis

Every runtime measurement executes inside a fresh isolated subprocess (`measure_subprocess`, `common.py:111-180`) using monotonic wall clock and `psutil` process-tree peak resident set size (RSS summed across the parent process and recursive children sampled at $20\text{ ms}$ intervals, OS note: measured strictly on Windows 11). Cold-start vs. warm indexing separates Run 1 (cold) from repeated warm runs ($\ge 3$ repeats; summary statistics use repository medians and interquartile ranges IQR $= Q_{75} - Q_{25}$). Derived metrics computed deterministically by `docs/paper_source/calc/calc_efficiency_and_scaling.py` are:
1. **Throughput & normalized volume:** $T_R = \text{KLOC}_{\text{code}}(R) / t_R$ ($\text{KLOC}_{\text{code}}/\text{s}$), output rates $\text{defs/s}$ and $\text{edges/s}$, and disk efficiency $S_R = \text{DB\_KB}(R) / \text{KLOC}_{\text{code}}(R)$.
2. **Power-law log–log scaling (`OLS`):** Across all $N$ repositories with $\text{LOC}_{\text{code}} = L_i > 0$ and metric $y_i$ (median wall time in ms or peak RSS in MB):
$$
\log_{10} y_i = a + b \log_{10} L_i + \varepsilon_i, \qquad b \pm t_{0.975,\, N-2}\,\text{SE}(\hat{b}) \tag{38}
$$
where $b < 1$ indicates sub-linear scaling (dominated by constant startup/interpreter overhead on small repos), $b \approx 1$ linear scaling, and $b > 1$ super-linear scaling (cross-file graph resolution/store writes).
3. **Matched-pair cost ratios & capability normalization:** For comparator tool $X$ applicable on repo set $\mathcal{R}_X$, paired ratio $\rho_{t}(R) = t_{\text{RL}}(R) / t_X(R)$ avoids confounding repo-size distributions, aggregated by median, IQR, and 10,000-replicate bootstrap 95% CI across $\mathcal{R}_X$. Cost per capability divides median time by the Capability Coverage Index $\text{CCI}(X)$ or distinct nonzero dimensions $|\{d : s_{X,d} > 0\}|$ (Section 5.2).
4. **Query latency break-even ($Q^*$):** Comparing scan-per-query latency $t_{\text{scan}}(R)$ (`ripgrep` CLI) against indexed RepoLens index cost $t_{\text{index}}(R)$ plus per-query latency $t_{\text{query}}(R)$ (`B0..B4a`), break-even query count is:
$$
Q^*(R) = \frac{t_{\text{index}}(R)}{\max\big(\epsilon,\; t_{\text{scan}}(R) - t_{\text{query}}(R)\big)} \tag{39}
$$
reported with median and 95% bootstrap CI over the measured retrieval subset ($n=22$ `TRAINVAL` repos; $n=19$ for `B4` `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`).

### Retrieval Quality Metrics (`src/repolens/eval/retrieval/metrics.py`)

For a ranked candidate sequence $(d_1, d_2, \dots, d_m)$ and graded human relevance map $\text{rel}_q(d) \in \{0, 1, 2\}$ (with unjudged documents conservatively assigned $\text{rel}_q(d) = 0$):
$$
\text{DCG}@k(q) = \sum_{i=1}^{\min(k, m)} \frac{2^{\text{rel}_q(d_i)} - 1}{\log_2(i + 1)}, \qquad \text{NDCG}@k(q) = \frac{\text{DCG}@k(q)}{\text{IDCG}@k(q)} \tag{40}
$$
where $\text{IDCG}@k(q)$ sorts all positive gold documents $\{d : \text{rel}_q(d) > 0\}$ descending (`ndcg_at_k`, `metrics.py:10-22`, returning `0.0` if $\text{IDCG}@k = 0$). Gain values are exact: $2^0 - 1 = 0$, $2^1 - 1 = 1$, $2^2 - 1 = 3$. Primary cutoff is **`NDCG@10`**. Secondary retrieval metrics (`metrics.py:25-110`) are:
- **$\text{MRR}_{\ge \tau}$:** Reciprocal rank $1 / \min\{i : \text{rel}_q(d_i) \ge \tau\}$ (`0.0` if none found), evaluated at both $\tau=1$ (`mrr_rel1`, all judged positives) and $\tau=2$ (`mrr_rel2`, direct evidence only).
- **$\text{Recall}@k$ ($k \in \{10, 20\}$):** $|\{d_1,\dots,d_k\} \cap \{d : \text{rel}_q(d) \ge 1\}| / |\{d : \text{rel}_q(d) \ge 1\}|$.
- **Precision@5 ($P@5$):** $|\{d_1,\dots,d_5\} \cap \{d : \text{rel}_q(d) \ge 1\}| / 5$.
- **$\text{Judged}@10$:** $|\{d_1,\dots,d_{10}\} \cap \text{dom}(\text{rel}_q)| / \min(10, m)$ quantifying unjudged tail concentration outside the blind union pool.
- **`end_to_end` vs. `fixed_pool` (`evaluate_query_metrics`, `metrics.py:88-110`):** Primary `end_to_end` scores the full repository sequence (pool re-ranked + `B2` tail per `O15`); `fixed_pool` restricts the ranked list strictly to pooled candidates $d \in \mathcal{P}(q)$ to separate ranking accuracy from pool recall ceilings (`E6`). Sensitivity checks re-evaluate `grade == 2 only` (`cv.py:79-82`) and exclude repositories where `unindexed_gold / total_gold > 0.30` (`ANALYSIS_PLAN.md:95`).

---

## 4.2 Statistical Inference Framework (`src/repolens/exp/stats.py`)

Queries within the same repository share identifier vocabularies, coding conventions, file layouts, and parse-error profiles, violating i.i.d. query assumptions. RepoLens therefore treats the **repository** as the primary sampling unit.

### Two-Stage Paired Cluster Bootstrap and Multiplicity Control

```
Algorithm 6: Two-Stage Paired Cluster Bootstrap & Holm Test (compare_systems_paired)
Input: Paired query observations {(repo_i, s_A,i, s_B,i)}_{i=1}^n across K repos,
       resamples B=10000, master seed=20260101
Output: Point estimate diff, rel_gain%, 95% CI [ci_lo, ci_hi], boot_p, wilcoxon_p, cohens_d

1. Group paired differences d_{c,j} = s_{A,c,j} - s_{B,c,j} by repo c in 1..K (size m_c)
2. Compute observed overall query mean delta_obs = sum_{c,j} d_{c,j} / n
3. Seed numpy PCG64 RNG with master seed; Allocate boot_diffs[B]
4. For b = 1 .. B:
     Draw K cluster indices c*_1 .. c*_K uniformly with replacement from {1..K}
     For each picked cluster c*_r (with m = m_{c*_r} queries):
       Draw m query indices j*_1 .. j*_m uniformly with replacement from {0..m-1}
     boot_diffs[b] <- (sum_{r=1}^K sum_{u=1}^{m_{c*_r}} d_{c*_r, j*_u}) / (sum_{r=1}^K m_{c*_r})
5. Sort boot_diffs ascending:
     ci_lo <- percentile(boot_diffs, 2.5); ci_hi <- percentile(boot_diffs, 97.5)
     p_boot <- min(1.0, max(1/(B+1), 2 * min(mean(boot_diffs <= 0), mean(boot_diffs >= 0))))
6. Compute per-repo mean paired deltas delta_bar_c = (1/m_c) sum_j d_{c,j} for c = 1..K:
     cohens_d_repo <- mean(delta_bar) / sample_sd(delta_bar)
     p_wilcoxon <- two_sided_paired_wilcoxon(mean_A_c, mean_B_c across c=1..K)
7. Across confirmatory family {H1, H1b, H1c}, apply Holm step-down correction to p_wilcoxon (and p_boot)
8. Return summary record
```
*Design details (`stats.py:25-205`):* Resampling both clusters (Stage 1) and queries within clusters (Stage 2) captures both cross-repository heterogeneity and within-repository finite-sample noise. Paired Cohen's $d$ and the exact/normal two-sided Wilcoxon signed-rank test (`paired_wilcoxon`, `eval/retrieval/metrics.py:161-183`) operate strictly on the $K$ **per-repository mean deltas** (`means_a`, `means_b`), eliminating query-level pseudoreplication. For the confirmatory family $\mathcal{H} = \{H_1, H_{1b}, H_{1c}\}$ ($m=3$), Holm–Bonferroni (`holm_adjust`) sorts unadjusted $p$-values $p_{(1)} \le \dots \le p_{(m)}$ and enforces monotonicity:
$$
p_{(j)}^{\text{Holm}} = \max_{1 \le i \le j} \min\!\big(1.0,\; (m - i + 1)\, p_{(i)}\big) \tag{41}
$$
rejecting at family-wise error rate $\alpha = 0.05$ iff $p_{(j)}^{\text{Holm}} < 0.05$.

### Interaction Contrasts (`H2`), Wilson Intervals (`E8`), and Power / MDE Calibration

For secondary hypothesis `H2` (heterogeneous gain on non-identifier vs. identifier-bearing queries, and multi-file vs. single-file evidence queries), `interaction_contrast_ci` (`stats.py:208-274`, `seed + 17`) resamples repositories at Stage 1 and queries separately within high and low strata at Stage 2, forming 95% CIs on:
$$
\hat{\Delta}_{\text{IC}} = \big(\bar{\delta}_{\text{non-id}} - \bar{\delta}_{\text{id}}\big) \quad \text{and} \quad \big(\bar{\delta}_{\text{multi-file}} - \bar{\delta}_{\text{single-file}}\big) \tag{42}
$$
For human evidence-audit proportions $\hat{p} = x/n$ in `E8` (`audit/score.py`), confidence bounds report the two-sided **Wilson score 95% interval** ($z = 1.959964$) alongside repo-clustered bootstrap CIs:
$$
\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}} \tag{43}
$$

To quantify sensitivity before human labels exist (`compute_mde_power`, `stats.py:277-313`), let $K = 22$ `TRAINVAL` clusters, $\bar{m} = 8$ queries/repo ($N = 176$), intraclass correlation $\text{ICC} = 0.10$, per-query difference standard deviation $\sigma_\delta = 0.18$, two-sided Holm-Bonferroni per-test $\alpha = 0.05 / 3$, and target power $1 - \beta = 0.80$:
$$
\text{DEFF} = 1 + (\bar{m} - 1)\,\text{ICC} = 1.70, \qquad N_{\text{eff}} = \frac{K\bar{m}}{\text{DEFF}} = 103.53, \qquad \text{MDE} = (z_{1-\alpha/2} + z_{0.80})\frac{\sigma_\delta}{\sqrt{N_{\text{eff}}}} = 0.057\text{ NDCG@10} \tag{44}
$$
Notice that `0.057` (`[src: paper/generated/numbers.tex]`, `[src: results/phase4/dev/simulate_stats.json]`) is strictly a **pre-data planning figure** under those assumed variance/ICC parameters; if realized ICC exceeds $0.10$ or per-repo queries drop below $8$, `stats.py:295` raises an explicit caution whenever realized $\text{MDE} > 0.07$. Monte Carlo simulation calibration (`simulate_statistics`, $120$ runs under identical assumptions at `effect_planted = 0.08`, `[src: results/phase4/dev/simulate_stats.json]`) observed empirical Type-I rejection under $H_0$ of **`0.025`** (`2.5%`, 95% CI coverage **`0.9667`**) for the two-stage cluster bootstrap, vs. **`0.075`** (**`7.5%`**, slightly above nominal $5\%$) for the per-repo Wilcoxon signed-rank test on $K=22$ clusters; under planted $H_1$ ($\Delta = 0.08$), cluster bootstrap achieved **`0.9583`** power (`CI coverage = 0.9583`) and Wilcoxon achieved **`0.975`** power.

---

## 4.3 Experimental Design and Fairness Controls

Experiments span two distinct epistemic regimes—implemented/measured structural validation plus post-hoc comparative measurements (RQ-A), and pre-registered supervised evaluation pending human annotations (RQ-B)—summarized in Tables 4.1 and 4.2. All automated corpus comparisons split `eval_role` into `16 dev` (used for resolver tuning and `D-7-01` exploratory comparisons) and `26 heldout` (`eval_role=heldout`), while `22 TRAINVAL / 8 TEST / 12 WEAK_ONLY` locks supervised cross-validation and single-shot final testing (`bench/splits.json`, SHA-256 verified).

**TABLE 4.1.** Structural, Resolution, Complexity, and Comparative Efficiency Experiments (RQ-A; `IMPLEMENTED+MEASURED` vs. `EXPLORATORY/POST-HOC`).

| Exp ID | Scope / Population | Comparators | Status & Label | Fairness Controls |
|---|---|---|---|---|
| **A-Sym-42** | All 42 corpus repos (7 languages, `19,039` seen files) | RepoLens P1 vs. `ripgrep`, `ctags`, `tree-sitter tags`, `Python ast` oracle (7 Py) | `IMPLEMENTED+MEASURED` (`[src: results/phase2/tables/T2_symbol_parity.csv]`) | Identical `collect_repolens_file_list` inputs; $\tau \in \{0,1,3\}$ |
| **A-Sym-Dev** | 16 `eval_role=dev` repos only (pairwise all-vs-all) | RepoLens, `tree-sitter tags`, `ctags`, `ripgrep`, `Python ast` (2 Py) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: exploratory_dev_study.json]`) | Identical file list + raw `ctags` kind auditing; no held-out/TEST |
| **A-Call-42** | All 42 corpus repos (`666,187` calls) + Python micro suite | `native` vs. `naive_name`; Python micro vs. `PyCG 0.0.8` (26 gold calls) | `IMPLEMENTED+MEASURED` (precision on corpus `PENDING`) | Shared AST calls; micro suite isolated in `.eval_venvs/pycg` |
| **A-Call-Dev** | 16 `dev` repos (`275,103` calls) + 2 Py dev (`click`, `pytest-dev`) | `native` vs. `naive_name` & `pycg` edge confusion matrices | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: exploratory_dev_summary.json]`) | Matched call-site source lines; exact target `dst_qname` checks |
| **A-Rank-Dev** | 16 `dev` repos (`632` proxy/seeded queries + static file PPR) | RepoLens `B4` / `B3` / `B2` vs. Aider-style file PPR (`B4a` / static) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: exploratory_dev_summary.json]`) | Same `FunctionGraphAdj` weights & alpha `0.85`; agreement only |
| **A-Comp-42** | All 42 corpus repos (`75,917` Lizard; `11,827` Radon matched) | RepoLens vs. `lizard 1.26.1` (42) and `radon 6.0.1` (7 Py) | `IMPLEMENTED+MEASURED` + Bland–Altman on 16 `dev` `EXPLORATORY` | Identical function matching `(file, name, start_line)` |
| **A-Eff-42** | All 42 corpus repos (Windows 11, CPU-only, $\ge 3$ warm repeats) | RepoLens P1/P2 vs. `ripgrep`, `ctags`, `ts_tags`, `lizard`, `radon`, `aider_style`, `pycg` (2) | `IMPLEMENTED+MEASURED` + derived scaling/CIs/Pareto/Q* (`[calc: calc_*.py]`) | Fresh subprocess per run; `psutil` tree RSS; index vs. query separated |
| **A-Incr-Rob** | Incremental (3 git20 + 4 synthetic on `click`); Robustness (`degrade` + `shuffle`) | Full vs. warm incremental; `10/25/50%` dropout (`kind/status/random`) | `IMPLEMENTED+MEASURED` (`[src: results/phase2/tables/T8*,T9*]`) | Hash-identical graph check; fixed seeds |

**TABLE 4.2.** Pre-Registered Retrieval, Learning-to-Rank, and Evidence Experiments (RQ-B & `O18`).

| Exp ID | Protocol Reference | Hypothesis / Objective | Controls / Baselines | Status |
|---|---|---|---|---|
| **E1** (`T-B2`, `T-B3`) | `ANALYSIS_PLAN.md` §1.1 | Main `B0`–`B7` end-to-end eval (`H1`, `H1b`, `H1c` Holm-corrected) | Nested 5x4 CV on `22 TRAINVAL`; single-shot `8 TEST` (`--final`) | `PENDING-HUMAN-LABELS` |
| **E2** (`T-B4`) | `O10` / `C1`, `C1b` | Structural placebo: permute 14 `x_G` columns within query (5 seeds) / across pool | Identical `A5` pool vs. `B6`, `B7` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E3** (`T-B5`) | Single-kind / leave-one-out | Marginal contribution of `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS` | Matched pools vs. `ALL` & `B6` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E4** (`T-B6`) | Degradation + cross-resolver | Dropout `{0,20,40,60}%` (`random`, `by_kind`, `by_status`); `native`/`naive_name`/`pycg` | Both `P-deploy` (rebuilt pool) and `P-same` (fixed pool) | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E5** (`T-B7`, `T-B8`) | Query & language strata (`H2`) | Non-identifier vs. identifier; multi-file vs. single-file; language & parser tertiles | Interaction contrast bootstrap CI (`seed+17`) | `PENDING-HUMAN-LABELS` |
| **E6** (`T-B12`) | Pool ceiling & `C2` (`bm25only`) | Separates pool expansion vs. ranking (`K in {20,50,100,300}`, `fixed_pool` vs `end_to_end`, `>30%` unindexed flag) | Identical learners on `bm25only` vs. `A5` | `PENDING-HUMAN-LABELS` |
| **E7** (`T-B11`) | `H3_dense` dense hybrid | `B8` (`B7+D`) vs. `B6d` (`B6+D`) & `B5` (`e5-small-v2`) | Pool-restricted `D1, D2` so pool stays identical | `PENDING-HUMAN-LABELS` |
| **E8** (`O18`, `H3`) | Descriptive evidence audit | 150 sampled `TRAINVAL` top-3 `B7` bundles (min 100), 25% dual overlap | Blind edge & statement verdicts (`CORRECT`/`SUPPORTED`) | `IMPLEMENTED+TOOLCHAIN-READY` (`PENDING` bundles) |
| **E9** (`T-B15`) | Zero-shot SWE-bench transfer | Check `B7` vs `B6` Recall@10 on `<=350` KLOC SWE-bench Verified Python hunks | Non-`TEST` screen verified: 11 repos / 425 instances (`[src: e9.json]`) | `PENDING` (clones absent & labels) |
| **X1–X8** (`T-B9..14`) | Robustness & exploratory grid | `X1` learners, `X2` 8-subset grid, `X3` LOLO, `X4` sample curve, `X5` weak, `X6` perm imp, `X7` errors, `X8` `file_ppr` | Strictly secondary/exploratory outside Holm family | `PENDING-HUMAN-LABELS` (`X8` extra `F` isolated) |

---

## 4.4 Threats to Validity

We catalog internal, construct, external, and conclusion threats openly in accordance with pre-registered scientific transparency.

### Construct Validity
- **Agreement vs. Ground-Truth Accuracy:** Symbol Jaccard overlap (`tree-sitter tags`, `Universal Ctags`, `ripgrep`), `native` vs. `naive_name` call differences, rank correlation against Aider-style file PPR, and Bland–Altman agreement against `lizard`/`radon` measure **consistency** between static heuristics rather than semantic truth. True ground-truth symbol recall is established solely against the exact Python `ast` oracle (`python_ast_oracle`), and true call-resolution precision is measured only on the 26-call Python micro-benchmark (`T6`) while multi-language call accuracy and retrieval relevance remain `[PENDING-HUMAN-LABELS]`.
- **Dense Baseline Representativeness (`B5` / `E7`):** Pre-registered `e5-small-v2` (MIT, 33.4M parameters, `max_seq_length=256`, selected via 484 docstring proxy queries) is a general-text English encoder rather than a code-pretrained bi-encoder (`eval_protocol.md`). Moreover, truncation at 256 tokens drops long function bodies beyond `_doc_text_for_dense` character caps (`docstring[:400]`, `body[:500]`). Stronger domain-pretrained local code encoders could narrow the `B8 - B6d` structural gap.
- **Residual Leakage & Naming Discrepancies:** While `O16` and `O23` eliminated cross-family leakage in schema `1.0.2` (`81860d5e8db45b9e`), code audits identified bounded implementation discrepancies relative to earlier design docs: `D2` (`dense_pool_zscore`) computes reciprocal rank `1/(rk+1)` rather than a standardized z-score; `G4`/`G5` include resolved `TESTS`/`IMPORTS` in in/out degrees (`graph_features.py:98-100`); `G7` weights outgoing ambiguous calls by `1.0` rather than `1/candidate_count` (`graph_features.py:118`); and `C1` emits binary `0/1` (`extractor.py:291`). None of these leak labels or cross `x_G` boundaries, because `L` and `C` remain identically shared between `B6` and `B7`.
- **Pooling Ceiling & Unjudged Documents:** `build_annotation_pool` takes union top-10 across `B1`–`B5` (`top_s=10`); relevant documents never surfaced in top-10 of unsupervised baselines or supplementary rankers risk being treated as `rel=0`, biasing end-to-end recall downward unless `Judged@10` and `PoolRecall` (`E6`) are inspected jointly.

### Internal Validity
- **Partial Parsing in Preprocessor-Heavy C/C++:** Clean-parse rates drop sharply on C (`0.783`) and C++ (`0.505`), notably hitting `0.1899` on `TEST` repository `spdlog` (`128/189` partial files, `D-5-13`). Although macro-neutralized retry preserves byte offsets and salvages `2,575 / 2,651` functions in `spdlog`, fragmented translation units cause false `UNRESOLVED` or missed calls on macro-expanded DSLs. C++ cross-file resolution remains labeled `experimental` (`83.8%`, `31/37` synthetic fixtures, vs. `>=85%` in other languages).
- **Historical Bug Remediation:** During Phase 5 auditing (`D-5-15`), `shuffle_edges_in_memory` was discovered to have contained a no-op edge rewiring bug that passed unchanged edges downstream; the Maslov–Sneppen within-kind swap implementation was repaired and verified before this technical report (`0.55–0.90` rewired fractions across dev repos; Section 3.8). Earlier synthetic checks (`simulate_stats.json`, `synthetic_controls.json`) validate pipeline plumbing only and must **never** be interpreted as empirical evidence for RQ-B.
- **Measurement Noise & Platform Specificity:** All timing, RSS, parallel scaling, and incremental benchmarks were collected on Windows 11 (`AMD64`, 12 logical cores, 16 GB RAM, NTFS). Process creation (`CreateProcess` vs. POSIX `fork`), defender scanning, SQLite WAL flushing, and filesystem caching inflate short-lived Python subprocess startup (`~685 ms`) and ingest I/O relative to Linux hosts. External CLI tools (`ripgrep`, `ctags`) run in native C/Rust binaries while RepoLens runs in interpreted Python 3.13, confounding algorithmic complexity with runtime language overhead.
- **Heterogeneous Tool Scope & Failure Rates:** Comparisons restrict strictly to applicable cells (Section 5.3); `ctags` raw emissions include `24,300` constants, `20,813` properties, and `9,492` variables on the 16 `dev` repos requiring wrapper filtering, while `PyCG 0.0.8` failed on 5 of 7 Python corpus repos (`click`, `rich`, `fastapi`, `typer`, `attrs`) and emitted `0` edges on `click` in our dev exploratory run (`NOT-RUN` / failed runs excluded from matched-pair medians where failed, explicitly penalized via applicability reporting).

### External Validity
- **Corpus Size, Domain, and Language Coverage:** The 42-repository corpus spans 7 popular GitHub open-source ecosystems capped below large monorepo scale (`5K–100K` target band for benchmark selection, though Java `picocli`/`retrofit` and C++ `yaml-cpp` exceed 100K LOC). Proprietary enterprise monorepos, build-generated codebases (Protobuf/Bazel), dynamically meta-programmed frameworks, and languages outside the 7 supported grammars (Rust, Ruby, C#, PHP, Kotlin) remain unmeasured.
- **Post-Hoc Restriction to `dev` Subset (`D-7-01`):** Pairwise tool-vs-tool Jaccard, call-graph confusion tables (`native` vs. `naive_name` & `pycg`), Aider-vs-RepoLens ranking correlations (`632` proxy/BM25F queries), Bland–Altman intervals, and 7-stage Amdahl timings were executed strictly on the **16 `eval_role=dev` repositories** to protect `heldout` and `TEST` blind validity. Their generalizability to `heldout` repos—especially macro-dense C++ repos like `spdlog`—is inferred rather than directly re-measured here.
- **External Transfer Benchmark (`E9`):** Screening of SWE-bench Verified (`<=350 KLOC`, non-overlapping `TEST`) identified 11 repositories (`425` instances), but disk clones and gold hunk evaluations remain absent (`[PENDING]`).

### Conclusion Validity
- **Cluster Power Boundaries ($K=22$ `TRAINVAL`, $K=8$ `TEST`):** With $K=22$ repositories, the planning Minimum Detectable Effect is `0.057` NDCG@10 (`ICC=0.10, sd=0.18`), meaning subtle improvements ($\Delta \approx 0.02\text{--}0.03$) risk Type-II errors (false negatives), while `TEST` ($K=8$) serves purely as a directional single-shot replication rather than an independently powered hypothesis test.
- **Wilcoxon Test Calibration on $K=22$ Clusters:** Monte Carlo calibration (`[src: results/phase4/dev/simulate_stats.json]`) showed that applying the two-sided Wilcoxon signed-rank test on $K=22$ per-repo means yielded a **`7.5%`** null rejection rate ($0.075 > 0.05$), whereas two-stage cluster bootstrap stayed conservative at **`2.5%`** ($0.025$). Reporting both side by side guards against marginal over-rejection.
- **Status Separation:** All `D-7-01` comparative additions and `X8` (`B6f`/`B7f`) file-PPR analyses are strictly labeled `EXPLORATORY/POST-HOC` (excluded from Holm confirmation), all synthetic outputs carry `[SYNTHETIC]` tags, and all unavailable/licence-restricted external platforms (`CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, `aider-chat`) are explicitly marked **`NOT-RUN`** rather than extrapolated.

---

# 5. Comparative Study Against Existing Offline Code-Understanding Methods

This section addresses Research Questions **RQ-A1**, **RQ-A2**, and **RQ-A3**: precisely *what* RepoLens does differently from existing offline code-understanding tools, *how different* its structural outputs and disagreements are across 42 repositories in 7 languages, and *how efficient* it is in both absolute cost and capability-normalized trade-offs. Results combine frozen 42-repository Phase 2–3 measurements (`[src: results/phase2/...]`), deterministic derived calculations (`[calc: ...]`), and post-hoc exploratory comparisons restricted strictly to the 16 `eval_role=dev` repositories (`D-7-01`, labeled **`EXPLORATORY/POST-HOC`**). External tools that could not be installed cleanly offline or carry third-party benchmarking licence limits are marked **`NOT-RUN`** with explicit documentation-verified cells cited only where directly observed in reviewed sources.

---

## 5.1 Method Taxonomy and Operational Scope

We define an **offline code-understanding method** as any static tool or pipeline that, given local source files and **zero** network access or generative LLM inference at analysis time, derives lexical indices, symbol tables, cross-reference/call graphs, complexity metrics, importance rankings, or traceable code explanations. Table 5.1 organizes sixteen representative tools spanning all relevant offline families alongside twoRepoLens configurations: **`RepoLens P1`** (parse + AST + metric + containment graph ingestion, schema Phase 1) and **`RepoLens Full`** (full pipeline including cross-file edge resolution, BM25F/PPR retrieval indexing, and deterministic evidence readiness).

**TABLE 5.1.** Taxonomy of Offline Code-Understanding Methods Considered in This Study.

| Family | Representative Tool(s) | Input Required | Internal Representation | Primary Output | Ref. Resol.? | Ranks? | Explains? | Determinism Guarantee | Languages (in study/tool) | Incremental Support |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical search | `ripgrep` (`rg 16.0`) | Raw files | Streaming NFA/DFA byte matcher | Line matches & regex hits | No | No | No (match lines) | Deterministic file-order flags | All text | N/A (rescan) |
| 1. Lexical index | `OpenGrok`, `Zoekt` | Raw repo | Inverted trigram/ctags index | Web/CLI hit snippets | Limited (`ctags` links) | TF-IDF/recency heuristics | No (snippets) | Index deterministic | Polyglot | Documented (`NOT-RUN`) |
| 2. Symbol taggers | `Universal Ctags 6.1.0` | Source files | Regex + hand-written scanners | Flat line-tagged symbol table | No | No | No | Sorted tag output | >100 langs (7 tested) | File append (wrapper full) |
| 2. CST taggers | `tree-sitter` tags | Source files | Concrete syntax trees + `.scm` | Filtered symbol tag list | Heuristic tags only | No | No | Deterministic per file | Polyglot (7 tested) | Re-parse tree (wrapper full) |
| 2. Compiler indexers | `SCIP` indexers | Compiler env / AST | Language-specific semantic AST | Typed occurrence protobufs | Full compiler | No | Hover types only | Build-env dependent | Per-language (`NOT-RUN`) | Documented per-pkg |
| 3. Ref-graph ranking | `Aider` repo map (`aider_style`) | Source files + TS tags | Undirected file-level ref multigraph | PageRank-ranked context snippet | Name-match heuristic | File PageRank | No (snippet only) | Seeded/fixed graph PPR | Polyglot (7 tested) | None in static map |
| 4. Python call graph | `PyCG 0.0.8` | Python `.py` AST | Interprocedural assignment graph | JSON caller $\to$ callee pairs | Flow/class-sensitive Py | No | No | Deterministic per run | Python only (2/7 ran) | None (whole program) |
| 5. Code-as-data | `CodeQL`, `Joern`, `Semgrep` | Source + build DB (CodeQL) | Relational/CPG/AST database | Query matches / taint alerts | Compiler (`CodeQL`) / intra-proc | Rule severity | Alert flow paths | Deterministic per DB | Polyglot (`NOT-RUN`) | Partial (`Semgrep`/`CodeQL`) |
| 6. Comprehension IDEs | `Understand`, `Sourcetrail` | Project + build/compdb | Entity-relation GUI database | Call/ref browser & metrics | Full / partial per lang | None | UI edge list | Deterministic DB | Polyglot (`NOT-RUN`) | Project incremental |
| 7. Metrics counters | `lizard 1.26.1`, `radon 6.0.1` | Source files | Token state machine (`lizard`) / Py AST (`radon`) | Function CC, NLOC, tokens | No | No | No | Deterministic | Polyglot (`lizard`), Py (`radon`) | Stateless rescan |
| **RepoLens P1** | `repolens index` (Phase 1) | Source files (no build req.) | SQLite `GraphIR` (`FILE/CLASS/FUNC`) + FTS5 | Normalized defs, AST metrics, `CONTAINS` | No (containment only) | Via `BM25F` index | Def metadata | SHA-256 `graph_hash` + byte offsets | 7 languages (native) | Parse-cache skip (`1.09–1.22x`) |
| **RepoLens Full** | `repolens index` + retrieve + evidence | Source files (+ optional `compile_commands`) | Polyglot typed `GraphIR` + `EdgeResolutionRecord` | Typed graph, BM25F/PPR/LTR ranks, O17 bundles | Status-labeled multi-method | `B0..B8` (`O10` CV LTR) | Templated `VERIFIED`/`INFERRED`/`LIMITATION` | Byte-deterministic JSON/SQLite | 7 languages (`C++` experimental) | Parse-cache skip (`1.09–1.22x`) |

---

## 5.2 Nine-Dimensional Architectural Comparison and Capability Coverage Index (`D1`–`D9`)

To evaluate **RQ-A1** (*what RepoLens does differently*) systematically without cherry-picking strengths, we score all sixteen offline methods across nine architectural dimensions `D1`–`D9` (`D-7-02`, `[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`) using discrete scores $s_{t,d} \in \{0.0 (\circ),\; 0.5 (\◐),\; 1.0 (\bullet)\}$ anchored to verified runs or reviewed documentation:
- **`D1` Internal Representation:** `0.0` stateless text/per-function stream; `0.5` flat tag list, file ref-graph, or single-kind call map; `1.0` persistent multi-entity typed graph / CPG / relational database.
- **`D2` Reference Resolution Semantics:** `0.0` none; `0.5` heuristic name/local matching without explicit epistemic status; `1.0` compiler-accurate binding or explicit multi-status resolution labeling (`RESOLVED / AMBIGUOUS / DYNAMIC / UNRESOLVED`) with reason codes and candidate sets.
- **`D3` Relevance Ranking:** `0.0` none; `0.5` lexical scoring (`BM25`/`regex`) or static centrality (`Aider` file PPR); `1.0` joint lexical, typed graph, and supervised cross-validated learning-to-rank (`B6`–`B8`) on a unified pool.
- **`D4` Traceable Explanation / Evidence:** `0.0` none; `0.5` file/line spans or raw flow matches without abstention logic; `1.0` deterministic byte-verified statement templates (`VERIFIED` / `INFERRED` / `LIMITATION` + `NO_RESOLVED_PATH` abstention).
- **`D5` Reproducibility & Determinism:** `0.0` non-deterministic or online-dependent; `0.5` deterministic output on single invocation; `1.0` content-addressed canonical IDs, SHA-256 `graph_hash`, locked schema hash (`81860d5e8db45b9e`), and seeded CV determinism.
- **`D6` Polyglot Coverage & Capability Honesty:** `0.0` single-language only without failure taxonomy; `0.5` multi-language without machine-readable partial-parse/depth caveats; `1.0` polyglot with per-language capability manifests, partial-parse rates, and explicit experimental labels.
- **`D7` Incremental Indexing:** `0.0` full rescan; `0.5` documented/partial incremental DB update (`CodeQL`, `Semgrep`, `SCIP`, `Sourcetrail`, `Understand`, `OpenGrok`); `1.0` content-hash incremental parse cache verified to emit bit-identical `graph_hash` (`T8`).
- **`D8` Query Model Flexibility:** `0.0` fixed batch dump only (`lizard`, `radon`, `pycg`); `0.5` regex/tag lookup or snippet map (`ripgrep`, `ctags`, `tree-sitter tags`, `aider_style`); `1.0` structural graph/rule queries OR multi-mode NL + symbol + structural queries (`CodeQL`, `Joern`, `Semgrep`, `RepoLens`).
- **`D9` Local Offline Deployment & Licence:** `0.0` proprietary or restrictive source-available/build-coupled (`CodeQL`, `Understand`); `0.5` server/JVM/heavy or archived standalone (`OpenGrok`, `Joern`, `Sourcetrail`, `SCIP`, `Semgrep`, `PyCG` unmaintained); `1.0` lightweight single-command FOSS local execution (`MIT`/`BSD`/`Apache`/`GPL`).

**TABLE 5.2.** Architectural Capability Matrix (`●` = 1.0 Full, `◐` = 0.5 Partial, `○` = 0.0 Absent) and Capability Coverage Index (`CCI`) with Sensitivity Bounds (`[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`).

| Tool / Method | `D1` Repr | `D2` Resol | `D3` Rank | `D4` Evid | `D5` Repro | `D6` Lang | `D7` Incr | `D8` Query | `D9` Deploy | $\text{CCI}_{\text{eq}}$ | $\text{CCI}_{\text{prio}}$ | MC Mean [P05, P95] | MC Rank Med [Min–Max] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`repolens_full`** | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | **1.000** | **1.000** | 1.000 [1.000, 1.000] | 1.0 [1–1] |
| **`repolens_p1`** | `●` | `○` | `○` | `◐` | `●` | `●` | `●` | `◐` | `●` | **0.667** | 0.577 | 0.664 [0.444, 0.860] | 2.0 [2–10] |
| `codeql` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `○` | **0.556** | 0.577 | 0.553 [0.364, 0.742] | 3.0 [2–15] |
| `scip_indexers` (`NOT-RUN`, docs) | `◐` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.501 [0.376, 0.635] | 7.0 [2–13] |
| `semgrep` (`NOT-RUN`, docs) | `◐` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `◐` | **0.500** | 0.462 | 0.499 [0.371, 0.624] | 7.0 [2–13] |
| `understand_scitools` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | **0.500** | 0.539 | 0.498 [0.329, 0.668] | 6.0 [3–16] |
| `aider_style` (measured) | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.500** | 0.500 | 0.498 [0.366, 0.616] | 7.0 [2–10] |
| `sourcetrail` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.497 [0.377, 0.618] | 7.0 [3–13] |
| `joern_cpg` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `○` | `●` | `◐` | **0.500** | 0.500 | 0.494 [0.320, 0.658] | 7.0 [2–15] |
| `opengrok_zoekt` (`NOT-RUN`, docs) | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.444** | 0.423 | 0.443 [0.336, 0.497] | 9.0 [2–16] |
| `tree_sitter_tags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 11.0 [4–12] |
| `universal_ctags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 12.0 [5–13] |
| `ripgrep` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.333** | 0.269 | 0.333 [0.172, 0.512] | 13.0 [6–14] |
| `lizard` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `○` | `●` | **0.278** | 0.231 | 0.278 [0.118, 0.470] | 14.0 [7–15] |
| `pycg` (measured Python subset) | `◐` | `◐` | `○` | `◐` | `◐` | `○` | `○` | `○` | `◐` | **0.278** | 0.308 | 0.275 [0.145, 0.405] | 14.0 [9–16] |
| `radon` (measured Python) | `○` | `○` | `○` | `◐` | `◐` | `○` | `○` | `○` | `●` | **0.222** | 0.192 | 0.221 [0.073, 0.425] | 16.0 [8–16] |

![Capability heatmap](paper_source/calc/out/figures/F_C1_capability_heatmap.png)
*Fig. 1. Architectural capability scores ($s_{t,d} \in \{0, 0.5, 1\}$) across dimensions `D1`–`D9` for 16 offline code-understanding tools/modes (`[calc: calc_capability_and_pareto.py -> out/figures/F_C1_capability_heatmap.png]`).*

Let $\mathbf{w} = (w_1, \dots, w_9) > 0$ be any non-negative dimension weight vector. The **Capability Coverage Index** is defined descriptively as:
$$
\text{CCI}(t; \mathbf{w}) = \frac{\sum_{d=1}^{9} w_d\, s_{t,d}}{\sum_{d=1}^{9} w_d} \in [0, 1] \tag{45}
$$
In Table 5.2, **Equal weights** set $w_d = 1$ ($\text{CCI}_{\text{eq}}$); **Priority weights** double the four core RepoLens research axes (`D1–D4`: $w_{1..4} = 2$, $w_{5..9} = 1$, $\text{CCI}_{\text{prio}}$); and a **Dirichlet Monte Carlo sensitivity check** draws $1,000$ normalized positive weight vectors (`seed=20260101`, Symmetric Dirichlet $\alpha=1$). Across all $1,000$ weight vectors, `RepoLens Full` stays rank 1 (`1.000` by design because no unimplemented negative cells exist along these 9 capability axes, **explicitly acknowledging that $\text{CCI}$ is an architectural scope rubric designed around this problem framing rather than an empirical performance test**), while the middle tier (`codeql` 0.556, `scip` 0.500, `aider_style` 0.500, `joern` 0.500, `sourcetrail` 0.500, `understand` 0.500, `semgrep` 0.500) exhibits strong rank sensitivity (`rank min 2` to `max 16`; mean Spearman rank stability vs. equal weights $\rho = 0.8549$, 5th percentile $0.4162$, minimum $0.0621$ when extreme weights concentrate on `D8` or `D9`). Note that single-purpose tools like `codeql` and `understand` exceed RepoLens in semantic *precision/depth* for compiled C++/Java when build systems are present—an advantage invisible to a pure breadth indicator like CCI and reflected explicitly in Section 5.4 and Section 5.7.

---

## 5.3 Applicability Matrix and Fair-Comparison Controls

We compare RepoLens empirically *only* against tools applicable to each language $\times$ task cell (`collect_repolens_file_list` supplies identical filtered source paths and ignore rules to every runnable wrapper). Missing/inapplicable cells are never zero-imputed or benchmarked.

**TABLE 5.3.** Tool Applicability Matrix Across Languages and Tasks (`Supported`, `Partial`, `N/A`, or `NOT-RUN` with Explicit Reason).

| Tool | Symbols (All 7 Langs) | Refs / Calls | Complexity Metrics | Function Ranking | Status & Reason (`[src: T10_tool_availability.csv]`, `D-7-03`) |
|---|---|---|---|---|---|
| **`RepoLens Full / P1`** | **Supported** (7 langs) | **Supported** (Full; C++ `exp`) | **Supported** (7 langs) | **Supported** (`B0..B8`) | Measured on 42 repos (365s total CPU suite) |
| `ripgrep 16.0.0` | Partial (regex defs) | N/A | N/A | N/A | Measured on 42 repos |
| `Universal Ctags 6.1.0` | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`--fields=+KnS`) |
| `tree-sitter` tags | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`tree-sitter 0.25.2`) |
| `python_ast_oracle` | Exact (Python only) | N/A | N/A | N/A | Measured on 7 Python repos |
| `lizard 1.26.1` | N/A | N/A | **Supported** (7 langs) | N/A | Measured on 42 repos (`75,917` funcs) |
| `radon 6.0.1` | N/A | N/A | **Supported** (Python only) | N/A | Measured on 7 Python repos (`11,827` funcs) |
| `aider_style` (`nx 3.7`) | Via TS tags | Partial (file ref-graph) | N/A | File PPR (`B4a` / static) | Measured on 42 repos; `aider-chat` CLI `NOT-RUN` (no pkg / needs LLM API) |
| `PyCG 0.0.8` | N/A | **Partial** (Python only) | N/A | N/A | Micro-suite + `2/7` Python repos (`pytest-dev`, `httpx`); **crashed/failed on 5/7** (`click`, `rich`, `fastapi`, `typer`, `attrs`) |
| `SCIP` indexers | `NOT-RUN` | `NOT-RUN` | N/A | N/A | Not installed (compiler-specific node/go/jvm/clang toolchains outside bundled offline env) |
| `CodeQL` CLI | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Not installed; GitHub CodeQL licence prohibits third-party competitive benchmarking |
| `Joern` / `Semgrep` / `OpenGrok` | `NOT-RUN` | `NOT-RUN` | N/A / `NOT-RUN` | N/A | Heavy JVM/external analyzers not installed in offline benchmark image (`D-7-03`) |
| `Understand` / `Sourcetrail` | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Proprietary (`Understand`) / archived IDE (`Sourcetrail`), headless CLI unavailable |

---

## 5.4 Quantitative Difference Analysis ("How Different")

### (a) Definition-Set Overlap Across Languages, Oracle Verification, and Kind Ontology

Using strict/lenient line matching ($\tau=3$ default, Section 4.1), Table 5.4 reports official corpus-wide parity across all 42 repositories (`91,754` RepoLens definitions: functions, methods, classes, structs, interfaces, enums), and Table 5.5 adds the `EXPLORATORY/POST-HOC` all-pairs comparison across the 16 `dev` repositories (`[exp: exploratory_dev_study.json]`).

**TABLE 5.4.** Corpus-Wide Definition-Set Overlap vs. RepoLens Across All 42 Repositories (`[src: eval_symbols_final.json]`, `[calc: symbols_and_complexity.json]`).

| Baseline Tool | Scope ($K$ Repos) | RepoLens Syms | Baseline Syms | Matched ($\tau=3$) | $\text{BL\_Cov}(\text{RL})$ [95% Boot CI] | $\text{RL\_Cov}(\text{BL})$ [95% Boot CI] | Jaccard $J^{(3)}$ [95% Boot CI] |
|---|---|---|---|---|---|---|---|
| **`python_ast_oracle`** | 7 Python | 18,339 | 18,181 | **18,181** | **0.9914** [0.9751, 0.9984] | **1.0000** [1.0000, 1.0000] | **0.9914** [0.9753, 0.9984] |
| **`tree_sitter_tags`** | 42 (all 7 langs) | 91,754 | 88,257 | 83,495 | **0.9100** [0.8604, 0.9429] | **0.9460** [0.8915, 0.9872] | **0.8651** [0.7967, 0.9211] |
| **`Universal Ctags`** | 42 (all 7 langs) | 91,754 | 101,113 | 74,732 | **0.8145** [0.7565, 0.8691] | **0.7391** [0.6564, 0.8273] | **0.6326** [0.5567, 0.7231] |
| **`ripgrep`** (regex) | 42 (all 7 langs) | 91,754 | 40,684 | 35,878 | **0.3910** [0.2560, 0.5671] | **0.8819** [0.7797, 0.9527] | **0.3716** [0.2434, 0.5381] |

![Symbol overlap Jaccard by language](paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png)
*Fig. 2. Definition-set Jaccard overlap vs. RepoLens across 7 languages and 42 corpus repositories with 95% repo-cluster bootstrap CIs (`[calc: calc_capability_and_pareto.py -> out/figures/F_C5_symbol_overlap_jaccard.png]`).*

**TABLE 5.5.** `EXPLORATORY/POST-HOC` Pairwise Tool-vs-Tool Definition Overlap ($\tau=3$) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Pair ($A$ vs. $B$) | Scope ($n$) | Total $A$ | Total $B$ | Matched | Mean Jaccard [95% CI] | Mean Prec $P_{A\to B}$ [95% CI] | Mean Rec $R_{A\to B}$ [95% CI] |
|---|---|---|---|---|---|---|---|
| `python_ast_oracle` vs `repolens` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `python_ast_oracle` vs `tree_sitter_tags` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `ctags` vs `python_ast_oracle` | 2 Py | 3,099 | 3,098 | 3,098 | **0.9998** [0.9995, 1.0000] | 0.9998 [0.9995, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `repolens` vs `tree_sitter_tags` | 16 dev | 34,566 | 32,090 | 30,910 | **0.8137** [0.7161, 0.8946] | 0.8281 [0.7293, 0.9097] | 0.9791 [0.9519, 0.9994] |
| `ctags` vs `tree_sitter_tags` | 16 dev | 40,976 | 32,090 | 25,655 | **0.5892** [0.4492, 0.7291] | 0.6811 [0.5323, 0.8110] | 0.8107 [0.6990, 0.9044] |
| `ctags` vs `repolens` | 16 dev | 40,976 | 34,566 | 25,980 | **0.5361** [0.4013, 0.6792] | 0.7024 [0.5608, 0.8305] | 0.7295 [0.6021, 0.8458] |
| `ripgrep` vs `tree_sitter_tags` | 16 dev | 11,719 | 32,090 | 9,789 | **0.4821** [0.3091, 0.6602] | 0.8274 [0.7222, 0.9154] | 0.5591 [0.3685, 0.7497] |
| `repolens` vs `ripgrep` | 16 dev | 34,566 | 11,719 | 9,645 | **0.4505** [0.2730, 0.6425] | 0.4712 [0.2903, 0.6510] | 0.7992 [0.6800, 0.9060] |
| `ctags` vs `ripgrep` | 16 dev | 40,976 | 11,719 | 8,363 | **0.3524** [0.1773, 0.5427] | 0.4307 [0.2631, 0.6174] | 0.6950 [0.5482, 0.8338] |

![Dev symbol Jaccard heatmap](paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png)
*Fig. 3. `EXPLORATORY/POST-HOC` per-language mean definition Jaccard vs. RepoLens ($\tau=3$) across 16 `dev` repositories (`[calc: calc_exploratory_summary.py -> out/figures/F_C8_dev_symbol_jaccard_heatmap.png]`).*

*Interpretation of Symbol Differences:* Against the independent exact Python `ast` oracle (`T2`), RepoLens achieves **100.0% recall** (`18,181 / 18,181` corpus; `3,098 / 3,098` dev) with slight over-extraction in edge-case corpus decorators (`158` extra definitions, Jaccard `0.9914 [0.9753, 0.9984]`). Across all 7 languages, differences stem cleanly from **ontology boundaries** rather than random noise:
1. **Universal Ctags over- and under-extraction (`J = 0.6326` corpus / `0.5361` dev):** Before wrapper filtering across the 16 `dev` repos, `ctags` emits `24,300` `constant` tags, `20,813` `property` tags, `9,492` `variable` tags, `3,327` `member` tags, `2,964` `macro` tags, `2,921` `field` tags, `1,239` `alias` tags, `849` `namespace` tags, and `847` `typedef` tags (`[exp: exploratory_dev_summary.json]`). Even after filtering to function/class equivalents, `ctags` still emits `6,435` JavaScript property/constant tags vs. RepoLens's `1,142` true functions/classes (`dev` JS mean Jaccard `0.205`) and `13,443` vs. `12,149` C++ symbols (`cpp` `0.408`), yet misses **`1,875` TypeScript arrow functions** (`dev` TS `ctags` recall vs. RepoLens `0.387`, Jaccard `0.376`).
2. **Tree-sitter tags vs. RepoLens (`J = 0.8651` corpus / `0.8137` dev):** Nearly identical on Python (`0.9998` corpus), Java (`0.9914`), and Go (`0.8534`), diverging primarily where RepoLens extracts anonymous/assigned TypeScript arrow functions (`J = 0.6665` corpus) and C preprocessor function-like declarations/macros (`J = 0.5739` corpus).
3. **Regex (`ripgrep`, `J = 0.3716` corpus):** Line-anchored regular expressions miss multi-line signatures, Java visibility-annotated methods (`0.041` vs `ctags` in dev Java), and TypeScript arrow definitions (`0.324` corpus). Tolerance $\tau$ sensitivity (`dev` mean Jaccard) is modest: tightening $\tau=3 \to \tau=0$ leaves `tree_sitter_tags` unchanged (`0.8137` $\to$ `0.8135`) and shifts `ctags` by `0.051` (`0.5360` $\to$ `0.4847`) due to decorator/doc-comment line conventions.

### (b) Output Volume and Structural Density per KLOC

Across all 42 corpus repositories (`2,596,622` code LOC / `3,274,156` total LOC; `17,547` parsed files out of `19,039`), RepoLens produces **`129,039` nodes** (`49.70` nodes/KLOC_code, of which `91,754` are symbol definitions = `35.34` defs/KLOC) and **`1,016,046` typed edges** (`391.30` edges/KLOC_code, including `666,187` calls, `456,401` resolved edges across all kinds, `45,658` imports, and `141,578` static `TESTS` links, `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). By contrast, `ctags` and `tree_sitter_tags` emit `0` edges, `0` complexity metrics, and `0` test links; `lizard` and `radon` emit `0` graph nodes/edges. Table 5.6 details the `EXPLORATORY/POST-HOC` per-language edge-kind and epistemic-status breakdown across the 16 `dev` repositories.

**TABLE 5.6.** `EXPLORATORY/POST-HOC` RepoLens Graph Output Volume per KLOC by Language Across the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n_{\text{dev}}$) | Code LOC | Nodes (/KLOC) | Total Edges (/KLOC) | Semantic Edges (/KLOC) | `CALLS` | `CONTAINS` | `TESTS` | `IMPORTS` | `REF` / `INH` / `IMP` | Resolved / Ambig / Dyn / Unres |
|---|---|---|---|---|---|---|---|---|---|---|
| C (2) | 32,722 | 1,531 (46.8) | 8,837 (270.1) | 7,377 (225.4) | 6,306 | 1,460 | 754 | 306 | 9 / 2 / 0 | 5,396 / 61 / 17 / 3,363 |
| C++ (2) | 143,040 | 13,899 (97.2) | 74,497 (520.8) | 60,973 (426.3) | 56,260 | 13,524 | 1,999 | 2,169 | 5 / 540 / 0 | 31,240 / 10,391 / 53 / 32,813 |
| Go (2) | 17,571 | 1,393 (79.3) | 9,248 (526.3) | 7,935 (451.6) | 6,516 | 1,313 | 888 | 516 | 0 / 0 / 15 | 4,229 / 1,472 / 14 / 3,533 |
| Java (2) | 618,860 | 17,511 (28.3) | 112,256 (181.4) | 95,502 (154.3) | 78,404 | 16,754 | 8,515 | 6,884 | 913 / 197 / 589 | 40,882 / 13,501 / 1,453 / 56,420 |
| JavaScript (3) | 84,834 | 3,115 (36.7) | 45,175 (532.5) | 42,210 (497.5) | 37,118 | 2,966 | 799 | 1,450 | 2,831 / 10 / 1 | 11,731 / 1,343 / 376 / 31,725 |
| Python (2) | 38,795 | 3,629 (93.5) | 18,651 (480.8) | 15,124 (389.8) | 8,995 | 3,527 | 2,727 | 953 | 2,276 / 173 / 0 | 10,941 / 3,210 / 63 / 4,437 |
| TypeScript (3) | 246,241 | 10,579 (43.0) | 127,620 (518.3) | 117,260 (476.2) | 81,504 | 10,360 | 22,631 | 7,424 | 5,266 / 427 / 8 | 60,699 / 11,209 / 456 / 55,256 |
| **Total Dev (16)** | **1,182,063** | **51,657 (43.7)** | **396,284 (335.2)** | **346,380 (293.0)** | **275,103** | **49,904** | **38,313** | **19,702** | **11,300 / 1,349 / 613** | **165,118 / 41,187 / 2,432 / 187,547** |

### (c) Reference and Call-Graph Disagreement: Native vs. `naive_name` vs. `PyCG`

Across all **`666,187` syntactic call sites** in the 42-repo corpus (`[src: eval_calls_final.json]`, `[calc: symbols_and_complexity.json]`), `native` resolution produces **`155,386` resolved (`23.32%`)**, **`102,762` ambiguous (`15.43%`)**, **`4,164` dynamic (`0.63%`)**, and **`403,875` unresolved (`60.62%`)** edges—whereas `naive_name` emits `108,737` resolved, `136,370` ambiguous, and `421,080` unresolved edges. Per-language `native` resolved fractions range from `41.0%` (C), `36.7%` (Python), and `33.5%` (Go) down to `22.3%` (Java), `21.3%` (JavaScript), `18.5%` (TypeScript), and `18.5%` (C++, where resolution remains `experimental`). Critically, the majority of unresolved calls carry explicit typed explanations rather than silent failure: `NO_CANDIDATE` (`155,604`), `EXTERNAL_PACKAGE` (`91,768`), `BUILTIN_OR_STDLIB` (`62,430`), `MACRO` (`58,993`), `PARSE_PARTIAL` (`20,337`), `TEMPLATE_OR_GENERIC` (`14,743`), `THIS_REBINDING` (`1,752`), `REFLECTION` (`965`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `DYNAMIC_IMPORT` (`464`), and `EVAL_OR_EXEC` (`19`). Additionally, `native` resolves `17,476 / 45,658` imports (`38.28%`, `T4`) and links `141,578` static `TESTS` edges across all 7 languages.

On the controlled 26-call Python micro-benchmark (`T6_pycg_micro.csv`), `native` attains **$F_1 = 0.9286$** (`Prec=1.000`, `Rec=0.867`, `TP=13, FP=0, FN=2`), outperforming `PyCG 0.0.8` ($F_1 = 0.7857$, `Prec=0.846`, `Rec=0.733`, `TP=11, FP=2, FN=4`) and `naive_name` ($F_1 = 0.7500$, `Prec=1.000`, `Rec=0.600`, `TP=9, FP=0, FN=6`): `native` captures decorator and class-inheritance dispatch where `PyCG` missed them (`decorators 1.0 vs 0.667`, `inheritance 1.0 vs 0.0`), while `PyCG` handled higher-order callback arguments (`1.0 vs 0.667`).

**`EXPLORATORY/POST-HOC` Call-Site Confusion (`16 dev` repos, `275,103` calls, Table 5.7):** Paired call-by-call matching on the `dev` subset uncovers exact mechanics masked by aggregate counts (`[calc: exploratory_dev_summary.json]`):
- **Where `native` gains valid disambiguation:** `native` uniquely resolves **`12,242` calls** where `naive_name` stalls at `ambiguous` (using imports, `self/this`, class scope, and arity) plus **`6,490` calls** where `naive_name` returns `unresolved` (qualified aliases, constructors, header decls, chained calls).
- **Where `naive_name` over-links:** Conversely, `naive_name` emits `resolved` on **`4,965` calls** that `native` abstains on as `unresolved`, **`167` calls** that `native` flags `dynamic`, and **`157` calls** that `native` keeps `ambiguous`, plus **`458` exact destination conflicts** (`both_resolved_diff_dst`: 220 C++, 219 Java, 19 TypeScript) where a globally distinct same-named function happens to exist in an unrelated package/module!
- **Real-repo `PyCG 0.0.8` comparison (`click` & `pytest-dev`):** Even on the 2 Python `dev` repos where `PyCG` did not crash, `PyCG` emitted **`0` resolved edges on `click`** (vs. `1,876` distinct resolved `(src, dst)` pairs in `native`, `2,487` call edges) because Click's CLI decorator/entry-point architecture receives no external caller script; on `pytest-dev`, `PyCG` emitted only `82` call edges (`69` distinct pairs vs. `570` in `native`), yielding pair-set Jaccard **`0.0998`** (`58` shared, `11` destination conflicts). Full human-gold accuracy on real corpus edges remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 5.7.** `EXPLORATORY/POST-HOC` `native` vs. `naive_name` Call-Resolution Matrix Across `275,103` Calls on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n$) | Total Calls | `native` Res (%) | `naive` Res (%) | Agree Same-Dst | Both Res Diff-Dst | `nat` Res / `nai` Amb | `nat` Res / `nai` Unres | `nai` Res / `nat` Unres | `nai` Res / `nat` Dyn |
|---|---|---|---|---|---|---|---|---|---|
| C (2) | 6,306 | 3,079 (48.8%) | 2,133 (33.8%) | 2,124 | 0 | 922 | 33 | 0 | 0 |
| C++ (2) | 56,260 | 14,679 (26.1%) | 10,342 (18.4%) | 9,244 | 220 | 4,503 | 712 | 830 | 1 |
| Go (2) | 6,516 | 2,006 (30.8%) | 1,462 (22.4%) | 1,225 | 0 | 657 | 124 | 235 | 0 |
| Java (2) | 78,404 | 14,373 (18.3%) | 11,912 (15.2%) | 9,061 | 219 | 3,032 | 2,061 | 2,446 | 90 |
| JavaScript (3) | 37,118 | 5,397 (14.5%) | 5,687 (15.3%) | 5,061 | 0 | 303 | 33 | 548 | 76 |
| Python (2) | 8,995 | 3,267 (36.3%) | 1,877 (20.9%) | 1,846 | 0 | 587 | 834 | 30 | 0 |
| TypeScript (3) | 81,504 | 18,613 (22.8%) | 14,558 (17.9%) | 13,663 | 19 | 2,238 | 2,693 | 876 | 0 |
| **Dev Total (16)** | **275,103** | **61,414 (22.3%)** | **47,971 (17.4%)** | **42,224** | **458** | **12,242** | **6,490** | **4,965** | **167** |

### (d) Ranking Agreement: Function-Graph `B4` vs. Aider File-PPR `B4a` (`EXPLORATORY/POST-HOC`)

To quantify how differently function-level typed PageRank (`B4`) ranks code compared to Aider-style file-level reference PageRank (`B4a`), we compare both on the 16 `dev` repositories across two lenses (`[calc: exploratory_dev_summary.json]`): (i) **static global centrality** over files without queries, and (ii) **query-conditioned retrieval rankings** across `632` synthetic/docstring dev queries over identical pools. Note that these measure **structural rank agreement** only; retrieval effectiveness against human judgments remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 5.8.** `EXPLORATORY/POST-HOC` Rank Agreement Between RepoLens Retrieval Systems and Aider-Style File-PPR Across 16 `dev` Repositories (`632` queries, `[calc: exploratory_dev_summary.json]`).

| Comparison Pair | Granularity | Mean Kendall $\tau$ [95% CI] | Mean Spearman $\rho$ [95% CI] | Top-5 Overlap [95% CI] | Top-10 Overlap [95% CI] | Top-20 Overlap [95% CI] |
|---|---|---|---|---|---|---|
| Static File PPR (`RL file_adj` vs `aider_style`) | File ($n=16$) | **0.5131** [0.4739, 0.5515] | **0.5742** [0.5317, 0.6156] | 0.3625 [0.2625, 0.4625] | 0.4250 [0.3500, 0.5000] | 0.4656 [0.4031, 0.5313] |
| Query `B4` (fn PPR) vs `B2` (BM25F) | Function (`632` q) | **0.4553** [0.3875, 0.5306] | **0.5121** [0.4386, 0.5857] | 0.6151 [0.5700, 0.6604] | 0.6795 [0.6250, 0.7381] | 0.7479 [0.6834, 0.8133] |
| Query `B4` (fn PPR) vs `B3` (1-hop) | Function (`632` q) | **0.4407** [0.3948, 0.4896] | **0.5144** [0.4600, 0.5708] | 0.6077 [0.5577, 0.6582] | 0.6433 [0.5892, 0.6976] | 0.6658 [0.6124, 0.7202] |
| Query `B4a` (Aider PPR) vs `B2` (BM25F) | Function (`632` q) | **0.3980** [0.3294, 0.4643] | **0.4402** [0.3684, 0.5146] | 0.5530 [0.5183, 0.5944] | 0.5983 [0.5536, 0.6460] | 0.6463 [0.5979, 0.6994] |
| **Query `B4` (fn PPR) vs `B4a` (Aider PPR)** | **Function (`632` q)** | **-0.0716** [-0.1549, 0.0118] | **-0.0697** [-0.1667, 0.0285] | **0.4551** [0.4215, 0.4887] | **0.4833** [0.4468, 0.5223] | **0.4976** [0.4493, 0.5498] |

*Interpretation:* At file granularity, RepoLens's typed cross-file PPR exhibits moderate concordance with `aider_style` ($\tau = 0.5131$, $\rho = 0.5742$), because major architectural hubs attract references under both typed links and tag matches. Once conditioned on a specific query at function granularity, however, **`B4` and `B4a` diverge sharply** ($\tau = -0.0716$, top-10 overlap only `48.3%`). Why? In `B4a`, every function sitting inside a central utility file (`utils.py` or `index.ts`) inherits identical high `fppr_norm`, reordering pool tails indiscriminately by file popularity, whereas `B4` concentrates diffusion along specific caller–callee and inheritance chains anchored in the query seeds. Whether `B4` improves accuracy over `B4a` awaits human ground truth (`[PENDING-HUMAN-LABELS]`).

### (e) Cyclomatic Complexity Agreement and Counting-Rule Explanations

Across all 42 corpus repositories (`75,917` matched functions against `lizard 1.26.1` and `11,827` across 7 Python repos against `radon 6.0.1`, `[src: T5_complexity_agreement.csv]`, `[calc: symbols_and_complexity.json]`), RepoLens achieves strong pooled agreement with `lizard` (**$\rho_S = 0.8803$**, **exact match `90.9%`**, **MAD `0.3066`**; repo-weighted bootstrap $\rho_S = 0.9076$ `[0.8740, 0.9353]`, exact match **`92.5%` `[0.9018, 0.9442]`**), peaking in Go (`97.3%` exact, $\rho_S = 0.9485$) and Python (`94.8%` exact, $\rho_S = 0.9477$) and dipping lowest in Java (`83.2%` exact, $\rho_S = 0.7686$, MAD `0.7604`). Against Python `radon`, agreement drops to $\rho_S = 0.4252$, **`48.5%` exact**, MAD `1.2598` (repo bootstrap $\rho_S = 0.3899$ `[0.2417, 0.5071]`, exact `42.5%`).

**TABLE 5.9.** `EXPLORATORY/POST-HOC` Bland–Altman Complexity Dispersion (`RepoLens - Baseline`) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Tool & Language | Matched Funcs ($n$) | Mean Bias $\bar{\delta}$ | SD $s_\delta$ | 95% LoA (`[low, high]`) | MAE | Exact Match | `% RL > BL` | `% RL < BL` |
|---|---|---|---|---|---|---|---|---|
| **`lizard` — Overall (16 dev)** | 29,740 | **+0.0164** (mean repo) | — | **[-1.7490, +1.7817]** | 0.2456 | **91.26%** | 3.30% | 5.44% |
| `lizard` — C (2 dev) | 654 | -0.1546 | 0.7755 | [-1.6745, +1.3654] | 0.1569 | 91.50% | 0.12% | 8.39% |
| `lizard` — C++ (2 dev) | 8,855 | -0.0716 | 0.4733 | [-0.9992, +0.8561] | 0.0811 | 95.64% | 0.29% | 4.08% |
| `lizard` — Go (2 dev) | 944 | +0.0669 | 0.8743 | [-1.6466, +1.7805] | 0.2339 | 91.72% | 4.15% | 4.13% |
| `lizard` — Java (2 dev) | 11,064 | **+0.5644** | **2.4800** | **[-4.2966, +5.4253]** | **1.0283** | **77.66%** | **17.36%** | 4.98% |
| `lizard` — JS (3 dev) | 1,389 | -0.0548 | 0.3362 | [-0.7139, +0.6043] | 0.0720 | 94.30% | 0.64% | 5.05% |
| `lizard` — Python (2 dev) | 2,571 | -0.0646 | 0.3276 | [-0.7068, +0.5776] | 0.0651 | 94.76% | 0.03% | 5.21% |
| `lizard` — TypeScript (3 dev) | 4,263 | -0.0850 | 1.1802 | [-2.3982, +2.2282] | 0.1945 | 91.56% | 2.33% | 6.11% |
| **`radon` — Python (2 dev)** | 1,670 | **-1.2208** | 2.0076 | **[-5.1559, +2.7142]** | 1.2224 | **49.32%** | 0.04% | **50.64%** |

![Bland-Altman complexity differences](paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png)
*Fig. 4. `EXPLORATORY/POST-HOC` Bland–Altman mean bias and 95% Limits of Agreement (`RepoLens - Baseline`) across `dev` repos (`[calc: calc_capability_and_pareto.py -> out/figures/F_C7_complexity_bland_altman_dev.png]`).*

*Counting-Rule Sources of Disagreement (`[src: decision_points.yaml]` vs. `lizard`/`radon`):*
1. **Why RepoLens > Lizard in Java (`+0.564`, `LoA [-4.30, +5.43]`):** `picocli` and `retrofit` contain dense Java nested anonymous classes, lambdas, and multi-way ternary expressions inside outer methods. `decision_points.yaml` enforces a strict nested-boundary stop at inner `function`/`class` scopes (`boundary_types`), yet counts `ternary_expression`, `catch_clause`, `&&`, and `||` directly on AST subtrees, whereas `lizard`'s token scanner attributes or resets scopes differently around chained Java builder lambdas and generics.
2. **Why RepoLens < Radon in Python (`-1.221`, `50.6%` lower):** Initially, our wrapper aggregates `radon` class blocks whose AST method nesting `radon` adds when summarizing class vs. function blocks, and second, `radon` increments CC for every comprehension `for`/`if` generator clause, whereas `decision_points.yaml` (`python`) excludes comprehensions (`list_comprehension` omitted) and counts `elif_clause`, `except_clause`, `boolean_operator`, and `conditional_expression` per function body.

### (f) Failure-Mode and Partial-Parse Comparison

Tools diverge sharply when encountering real-world unbuildable or macro-heavy code (`T1_corpus_summary.csv`, `T9_robustness.csv`):
- **Preprocessor & Macro Failure (`C/C++`):** Pure `tree-sitter` without a C preprocessor sees **`739` partial files** across the corpus (`4.2%` of `17,547` parsed files), concentrated in **C (`clean_parse_rate = 0.783`)** and **C++ (`0.505`)**—reaching `0.1899` on held-out `spdlog` (`128/189` partial). `T9` documents the exact breakdown across audited partial units: `macro_invocation_at_decl` (`100` C++, `20` C), `other_syntax_or_macro` (`50` C++, `3` C), `preprocessor_conditional` (`45` C++, `6` C), `attribute_or_export_macro` (`4` C++, `3` C), and `grammar_limitation_ts_variance` (`4` TS). RepoLens's deterministic macro-neutralization retry cuts raw parse errors across the corpus from **`1,096` files down to `235` partial files** (e.g., `699 -> 161` dev C++, `257 -> 38` held-out C++, `97 -> 31` held-out C, `[calc: efficiency_and_scaling.json]`), rescuing AST spans while recording `PARSE_PARTIAL` explicitly on downstream edges (`20,337` unresolved calls attributed directly to `PARSE_PARTIAL`). By contrast, regex-based `ctags` silently emits corrupt or truncated tags across preprocessor `#ifdef` blocks, and AST-strict `radon` fails outright on syntax errors (`0` fallback).
- **Dynamic Language Interprocedural Failures (`PyCG` vs. RepoLens):** Whole-program assignment-graph solver `PyCG 0.0.8` crashed or timed out on **5 of 7 Python corpus repositories** (`click`, `rich`, `fastapi`, `typer`, `attrs`) due to unsupported Python 3.12+ syntax / metaprogramming / memory explosions, and produced `0` edges on `click` when run standalone (`[exp: exploratory_dev_study.json]`). RepoLens processes **all 42/42 repositories** without crash or timeout (`1.000` `coverage_code` across all 7 languages).

---

## 5.5 Efficiency, Scaling, Amdahl Decomposition, Break-Even $Q^*$, and Pareto Frontiers ("How Efficient")

All efficiency measurements obeyed uniform fairness rules: **identical file lists** (`collect_repolens_file_list`), **fresh subprocess per measurement**, **$\ge 3$ warm repeats** separated from cold Run 1, **process-tree peak RSS** (`psutil` 20 ms sampling), and explicit reporting of index/build vs. query phases. **Machine caveat:** every timing was recorded on **Windows 11 (`AMD64`, 12 logical CPUs, 16 GB RAM, Python 3.13.3)**; native CLI binaries (`ripgrep` Rust, `ctags` C) avoid Python interpreter startup (`~685 ms`) and Windows NTFS `CreateProcess` overhead that fall disproportionately on RepoLens.

### Absolute, Output-Normalized, Capability-Normalized, and Matched-Pair Cost Ratios

Across all 42 corpus repositories (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`), **RepoLens Full** exhibits a median warm indexing time of **`2,291.2 ms`** (`IQR 13,113 ms`, min `137.3 ms`, max `50,625.4 ms`; Phase 2 official `T7` median `2,262.0 ms`, **note:** Section 5.4/code discrepancy note: `eval_efficiency_final.json` reports `median_wall_ms = 2291.2` across all runs while `T7_efficiency_baselines.csv` reports `warm_median_wall_ms = 2262.0`—a `29.2 ms` difference; both are cited cleanly), median **Phase 1 (`repolens_p1`)** time **`1,356.2 ms`** (`53.6%` median share of Full, IQR `14.3%`), cold/warm ratio **`1.014`**, startup overhead **`685.4 ms`**, median throughput **`7.597` $\text{KLOC}_{\text{code}}/\text{s}$** (`IQR 4.375`, max `27.63`), median **peak RSS `83.4` MB** (`max 318.1` MB on large Java/TS/C++), and median SQLite index density **`402.6` KB/$\text{KLOC}_{\text{code}}$** (`12.68` MB median DB; P1 `221.5` KB/KLOC). Normalized by emitted graph volume, RepoLens produces a median of **`365.9` definitions/s** and **`3,779.2` typed edges/s**.

**TABLE 5.10.** Overall Wall-Clock, Memory, Throughput, and Capability-Normalized Cost Across Measured Offline Tools (`[src: eval_efficiency_final.json]`, `[calc: efficiency_and_scaling.json, capability_and_pareto.json]`).

| Tool / Mode | Measured Subset ($n$) | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) [IQR] | Output Rate (items/s) | $\text{ms} / \text{nonzero dim}$ | $\text{ms} / \text{CCI}_{\text{eq}}$ |
|---|---|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 matched | **57.0** [42.9] | **503.6** | **6.9** [—] | 6,905.6 | 11.40 | 171.09 |
| `Universal Ctags 6.1` | 42 matched | **168.3** [243.6] | **154.1** | **7.8** [—] | 9,289.1 | 28.05 | 432.75 |
| `radon 6.0.1` | 7 Python | 667.2 [491.2] | 56.2 | 36.2 [—] | 1,817.3 | 222.39 | 3,002.51 |
| `tree_sitter_tags` | 42 matched | 742.7 [409.1] | 38.3 | 34.9 [—] | 1,506.1 | 123.78 | 1,909.67 |
| `lizard 1.26.1` | 42 matched | 1,066.1 [1,303.2] | 25.3 | 31.0 [—] | 1,634.2 | 266.53 | 3,837.78 |
| `aider_style` (reimpl.) | 42 matched | 1,204.6 [2,258.9] | 20.6 | N/A | 844.1 | 150.57 | 2,409.11 |
| **`repolens_p1`** (ingest+AST+DB) | 42 all | **1,356.2** [—] | — | **74.2** [—] | — | 226.03 | 2,034.21 |
| **`repolens_full`** (all stages) | 42 all | **2,291.2** [13,113] | **7.60** [4.38] | **83.4** [97.9] | 365.9 defs / 3,779.2 edges | 254.58 | **2,291.23** |
| `pycg 0.0.8` | 2 Python dev (5 failed) | **24,292.1** [—] | **0.77** | 70.3 [—] | 82.4 | 4,858.41 | 87,444.46 |

**TABLE 5.11.** RepoLens Full Indexing Performance Stratified by Language and Codebase Size Bin (`42` repos, `[calc: efficiency_and_scaling.json]`).

| Stratum ($n$) | Total $\text{LOC}_{\text{code}}$ | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) | Clean Parse Rate | DB Density (KB/KLOC) |
|---|---|---|---|---|---|---|
| C (5) | 149,509 | 1,070.7 [1,230.1] | **13.35** | 62.8 | **0.764** | 244.8 |
| C++ (5) | 515,009 | 16,216.1 | **4.37** | 153.6 | **0.578** | 385.7 |
| Go (6) | 93,859 | 1,643.1 | 9.33 | 72.1 | 1.000 | 439.9 |
| Java (6) | 716,322 | 9,813.4 | 7.02 | 123.5 | 1.000 | 391.0 |
| JavaScript (7) | 188,001 | 2,051.4 | 9.56 | 79.9 | 1.000 | 451.1 |
| Python (7) | 474,227 | 5,181.4 | 6.52 | 95.6 | 1.000 | 334.2 |
| TypeScript (6) | 459,695 | 15,569.4 | 6.04 | 168.5 | 0.988 | 434.8 |
| Size `< 15K` (small) / `15K–50K` (med) / `> 50K` (large, $n=12$) | `>50K`: 1,946,549 | `>50K`: **27,012.1** [13,232] | `>50K`: **5.46** [2.53] | `>50K`: **246.7** [117.8] | `>50K`: 0.994 | `>50K`: 307.4 |

**Matched-Pair Cost Ratios (`Table 5.12` & `Fig. 5`):** To compare like-for-like without aggregate-median distortion, we compute per-repository paired ratios $\rho_t(R) = t_{\text{RL}}(R) / t_X(R)$ with 10,000-replicate bootstrap 95% CIs (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). Unambiguously, **RepoLens Full is far slower** than pure taggers and regex scanners (`54.37x` vs. `ripgrep`, `19.40x` vs. `ctags`, `3.43x` vs. `tree-sitter tags`, `3.13x` vs. `lizard`, `2.45x` vs. `aider_style`). Even isolating `RepoLens P1` (stripping cross-file resolution) remains `8.90x` slower than `ctags` and `1.91x` slower than `tree-sitter tags`, because RepoLens runs SQLite persistence, FTS5 indexing, metrics extraction, and Python file-discovery I/O. Conversely, on the 2 Python `dev` repositories where `PyCG` ran cleanly (`pytest-dev`, `httpx`), **RepoLens Full is `12.8x` faster** than `PyCG` (`rho_t = 0.0779 [0.0509, 0.1049]`; `PyCG` takes `14.58x` RepoLens time) while avoiding `PyCG`'s 5/7 crash rate. *(Discrepancy note: official `T7b_like_for_like_pairs.csv` lists `pycg` median ratio `0.08x` vs. `"2 Python dev"` when the 2 succeeding repos in `eval_efficiency_final.json` are `pytest-dev` [`dev`] and `httpx` [`heldout`].)*

**TABLE 5.12.** Matched-Pair Wall-Time and Memory Ratios (`RepoLens / Baseline`) with 95% Bootstrap CIs (`[calc: efficiency_and_scaling.json]`).

| Baseline $X$ | Subset ($n$) | Full Wall Ratio $\rho_t$ Med [95% CI] | P1 Wall Ratio Med [95% CI] | Parse+Graph Ratio Med [95% CI] | RSS Memory Ratio Med [95% CI] |
|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 (all) | **54.37x** [35.64, 94.00] | 26.49x [19.34, 35.98] | 42.23x [31.21, 73.30] | 19.68x [14.72, 28.48] |
| `Universal Ctags 6.1` | 42 (all) | **19.40x** [14.80, 27.25] | 8.90x [7.38, 12.48] | 16.34x [11.97, 19.18] | 11.03x [10.27, 13.10] |
| `radon 6.0.1` | 7 (Python) | **7.77x** [4.04, 12.13] | 2.59x [2.06, 3.86] | 10.48x [3.91, 14.34] | 2.54x [2.06, 5.63] |
| `tree_sitter_tags` | 42 (all) | **3.43x** [2.72, 7.85] | 1.91x [1.53, 2.63] | 3.03x [2.47, 5.24] | 2.44x [2.29, 2.90] |
| `lizard 1.26.1` | 42 (all) | **3.13x** [2.35, 4.12] | 1.48x [1.20, 1.96] | 2.47x [1.85, 3.26] | 2.69x [2.42, 3.24] |
| `aider_style` | 42 (all) | **2.45x** [2.23, 3.09] | 1.27x [1.18, 1.47] | 2.05x [1.73, 2.45] | — |
| `pycg 0.0.8` | 2 (Py subset) | **0.078x** [0.051, 0.105] (`12.8x` faster) | 0.041x [0.026, 0.057] | 0.117x [0.103, 0.132] | 0.984x [0.894, 1.074] |

![Speed ratio forest plot](paper_source/calc/out/figures/F_C4_speed_ratio_forest.png)
*Fig. 5. Matched-pair indexing time ratios (`RepoLens Full / Baseline`, log scale) with 95% bootstrap CIs (`[calc: calc_capability_and_pareto.py -> out/figures/F_C4_speed_ratio_forest.png]`).*

### Power-Law Scaling, Amdahl Stage Decomposition, Parallelism, and Incremental Speedup

Ordinary least squares on $\log_{10} t = a + b \log_{10} \text{LOC}_{\text{code}}$ (`Eq. (38)`, Table 5.13, **Fig. 6**) distinguishes fixed-startup-bound scanners (`tree_sitter_tags` $b=0.342$, `ripgrep` $b=0.422$, `lizard` $b=0.631$, `ctags` $b=0.717$) from global graph builders (`aider_style` $b=0.922$, `RepoLens P1` $b=1.049$, **`RepoLens Full` $b=1.150$ `[1.017, 1.284]`, $R^2=0.883$**). Peak RSS scales sub-linearly at $b_{\text{RSS}} = 0.407$ (`[0.336, 0.478]`, $R^2=0.772$). The slightly super-linear exponent $1.150$ in `RepoLens Full` reflects cross-file symbol resolution and SQLite index insertion overhead growing faster than pure linear scanning on $>50\text{ KLOC}$ Java, TypeScript, and C++ repositories.

**TABLE 5.13.** Log–Log Code-Size Scaling Exponents ($\log_{10} y = a + b \log_{10} L$) Across 42 Repositories (`[calc: efficiency_and_scaling.json]`).

| System & Metric | Repos ($n$) | Intercept $a$ | Slope $b$ | 95% CI on $b$ | $R^2$ | Residual $\text{SD}_{\log_{10}}$ |
|---|---|---|---|---|---|---|
| `repolens_full` (Wall ms) | 42 | -1.5620 | **1.1504** | [1.0166, 1.2841] | **0.8831** | 0.2235 |
| `repolens_p1` (Wall ms) | 42 | -1.4143 | **1.0486** | [0.9402, 1.1570] | **0.9053** | 0.1812 |
| `aider_style` (Wall ms) | 42 | -0.9889 | **0.9221** | [0.8187, 1.0254] | **0.8905** | 0.1727 |
| `ctags` (Wall ms) | 42 | -0.9209 | **0.7167** | [0.6128, 0.8205] | **0.8295** | 0.1736 |
| `lizard` (Wall ms) | 42 | +0.2721 | **0.6311** | [0.5104, 0.7518] | **0.7363** | 0.2017 |
| `radon` (Wall ms) | 7 Py | +0.2341 | **0.5771** | [0.1719, 0.9824] | **0.7283** | 0.1830 |
| `ripgrep` (Wall ms) | 42 | -0.0791 | **0.4223** | [0.3263, 0.5183] | **0.6639** | 0.1605 |
| `tree_sitter_tags` (Wall ms) | 42 | +1.4186 | **0.3422** | [0.2846, 0.3999] | **0.7824** | 0.0964 |
| `repolens_full` (Peak RSS MB) | 42 | +0.2110 | **0.4069** | [0.3362, 0.4776] | **0.7718** | 0.1182 |

![Scaling exponent comparison](paper_source/calc/out/figures/F_C3_scaling_exponents.png)
*Fig. 6. Empirical wall-clock scaling exponents $b$ ($\log_{10} t = a + b\log_{10}\text{LOC}_{\text{code}}$) with 95% OLS CIs (`[calc: calc_capability_and_pareto.py -> out/figures/F_C3_scaling_exponents.png]`).*

**`EXPLORATORY/POST-HOC` Amdahl Decomposition (`16 dev` repos, Fig. 7):** Dissecting cold indexing time across RepoLens's six pipeline stages reveals why raw taggers remain faster (`[calc: exploratory_dev_summary.json]`):
- **`ingest`: `43.0%` mean (`47.6%` pooled, 95% CI `[35.3%, 50.8%]`)** — pure-Python line scanning, SHA-256 hashing, decoding, and test-path classification; `ripgrep` executes file scanning in multi-threaded compiled Rust.
- **`store_write`: `19.9%` mean (`18.1%` pooled, CI `[16.9%, 23.1%]`)** — atomic SQLite inserts (`nodes`, `edges`, `edge_resolutions`, `function_metrics`) + FTS5 triggers; `ctags`, `lizard`, `radon`, and `aider_style` do not persist relational SQLite + FTS5 indices.
- **`resolve`: `18.3%` mean (`17.9%` pooled, CI `[15.6%, 21.2%]`)** — import resolution, C3 MRO, CHA, receiver-type propagation, and `TESTS` linkage (`0%` of work in `ctags`/`tree-sitter tags`/`lizard`).
- **`metrics`: `6.9%` mean**, **`parse`: `6.8%` mean**, **`graph_build`: `4.9%` mean**. Notice that `parse + graph_build + metrics` (the direct AST computation comparable to `tree-sitter tags` + `lizard`) totals only **`18.6%` of RepoLens runtime**! By Amdahl's Law, speeding parsing up to infinity cannot accelerate RepoLens beyond $1 / (1 - 0.068) = 1.07\times$ unless Python `ingest` I/O and whole-graph SQLite serialization/resolution become incremental.

This Amdahl profile directly explains RepoLens's **parallel (`f1_jobs_scaling.csv`)** and **incremental (`T8_incremental_summary.csv`)** behavior (`[calc: efficiency_and_scaling.json]`):
1. **Parallel workers (`jobs in {1, 2, 4, 8}`):** Because Windows Python `ProcessPoolExecutor` incurs multi-hundred-millisecond spawn overhead, parallel parsing *slows down* small repos (`chi`: 109 files, `parse` speedup `0.22x` at 2–8 workers; total speedup `0.71x–0.73x`) and medium repos (`click`: 176 files, total `0.82x–0.92x`; `doctest`: 287 files, total `0.96x–1.01x`), yielding positive parse speedup only when parsing $\ge 500$ files (`hono`: 553 files, parse **`1.28x`** at 4 jobs; `picocli`: 1,415 files, parse **`1.32x`** at 4 jobs; total wall `0.99x` because `ingest`+`resolve`+`store_write` remain serial). This justifies the `auto` parallel threshold (`<=24` files serial).
2. **Incremental commits (`20` consecutive git commits + synthetic mutations):** Warm `ParseCache` hits slash parse latency down (`click` parse `371.0 ms`, `chi` `110.3 ms`, `doctest` `936.4 ms`) and produce **100% SHA-256 identical `graph_hash`**, yet overall end-to-end speedup caps at **`1.086x`** (`click`), **`0.988x`** (`chi`), **`1.149x`** (`doctest`), and **`1.07x–1.22x`** on synthetic edits on `click` (`T8`)—because `resolve` (`3,793.6 ms` on `click`) and `store_write` (`2,859.0 ms`) rebuild the full snapshot deterministically (`Section 3.9`).

![Stage timing Amdahl breakdown](paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png)
*Fig. 7. `EXPLORATORY/POST-HOC` Amdahl stage share breakdown across 16 `dev` repositories with 95% bootstrap CIs (`[calc: calc_exploratory_summary.py -> out/figures/F_C9_dev_stage_amdahl.png]`).*

### Interactive Query Latency and Break-Even Analysis ($Q^*$)

Whereas indexing pays an upfront build cost ($2.29\text{ s}$ median full; $1.36\text{ s}$ P1), interactive querying shifts the balance (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`): across `990` queries on 22 `TRAINVAL` repositories, `B1` (`0.191 ms` p50), **`B2` (`0.216 ms` p50, `4.13 ms` p99)**, and `B3` (`0.418 ms` p50) execute **three orders of magnitude faster** than a fresh `ripgrep` CLI scan (`176.8 ms` p50, `568.7 ms` p95), while `B4` (`28.2 ms` p50) and `B4a` (`10.7 ms` p50) trade milliseconds for full-graph power iteration. Feature extraction over $M \le 300$ candidates (`91` runs / `199,098` rows) requires `477.1 ms/query` median. Applying Eq. (39), **break-even against repeated `ripgrep` scans occurs at median $Q^* = 14.06$ queries `[7.97, 29.38]`** for `B2` under full Phase 2 indexing (**`8.22` queries `[4.71, 11.05]`** under `repolens_p1`), `14.39` for `B0`, `14.58` for `B4a`, and **`16.42` `[8.61, 31.89]`** for `B4` (**Fig. 8**). In multi-query interactive exploration, audit sessions, or batched offline evaluation ($Q \approx 8\text{--}20$ per repo), upfront indexing amortizes below repeated CLI scanning; for $1\text{--}5$ ad-hoc grep queries, `ripgrep` dominates strictly.

![Break-even query count](paper_source/calc/out/figures/F_C6_retrieval_breakeven.png)
*Fig. 8. Break-even query count $Q^*$ required for RepoLens retrieval systems to amortize full Phase 2 or P1 indexing cost vs. repeated `ripgrep` CLI scans across 22 `TRAINVAL` repos (`B4` $n=19$; `[calc: calc_capability_and_pareto.py -> out/figures/F_C6_retrieval_breakeven.png]`).*

### Pareto Frontier Analysis: Cost vs. Capability and Cost vs. Agreement

Plotting median wall-clock time against capability coverage $\text{CCI}_{\text{eq}}$ across all 9 locally benchmarked tools (**Fig. 9**, `[calc: capability_and_pareto.json]`) cleanly separates non-dominated trade-offs from strictly dominated baselines:
1. **Capability–Cost Pareto Frontier:** Five configurations lie on the non-dominated frontier: **`ripgrep`** (`57.0 ms`, `CCI=0.333`), **`Universal Ctags`** (`168.3 ms`, `0.389`), **`aider_style`** (`1,204.6 ms`, `0.500`), **`repolens_p1`** (`1,356.2 ms`, `0.667`), and **`repolens_full`** (`2,291.2 ms`, `1.000`). Four tools are **strictly dominated** on this two-axis trade-off: `tree_sitter_tags` (`742.7 ms`, equal `0.389` CCI to `ctags` at $4.4\times$ higher wall time), `lizard` (`1,066.1 ms`, lower `0.278` CCI than `ctags` at $6.3\times$ cost), `radon` (`667.2 ms`, `0.222` on Python subset), and `pycg` (`24,292 ms`, `0.278` CCI on 2 Python repos—dominated simultaneously in time and capability).
2. **Symbol-Agreement–Cost Pareto Frontier:** When restricting evaluation strictly to syntactic symbol extraction parity vs. RepoLens (`35,878`–`83,495` matches), `ripgrep` (`57.0 ms`, `0.391`), `ctags` (`168.3 ms`, `0.815`), `tree_sitter_tags` (`742.7 ms`, `0.910`), and `repolens_p1` (`1,356.2 ms`, `1.000`) form an ascending frontier where higher AST fidelity purchases consistent increases in extraction precision/coverage (especially for TS arrow functions and Python exact oracle parity).

![Pareto cost vs capability](paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png)
*Fig. 9. Cost vs. descriptive capability coverage ($\text{CCI}_{\text{eq}}$) and Pareto frontier across measured offline tools (`[calc: calc_capability_and_pareto.py -> out/figures/F_C2_pareto_cost_vs_capability.png]`).*

---

## 5.6 Synthesis: What Is Different, How Different, and How Efficient

Table 5.14 distills the entire comparative study into plain-language findings, followed by an explicit accounting of where RepoLens performs **worse**, **equal**, and **better** relative to existing offline methods.

**TABLE 5.14.** Three-Column Synthesis of What Is Different, How Different, and How Efficient Across All Compared Methods.

| Comparator Tool / Family | What Is Different | How Different (Measured / `EXPLORATORY`) | How Efficient (42-Repo Corpus, Matched CIs) |
|---|---|---|---|
| **`ripgrep`** (`16.0.0`) | Regex line matcher; zero AST, zero graph edges, zero persistent index or ranking | Regex symbol misses (`39.1%` RL coverage; Jaccard `0.372` corpus / `0.451` dev); `0` calls/metrics | **RepoLens `54.37x` slower** upfront `[35.64, 94.00]` (`57.0 ms`); breaks even at **$Q^* = 14.06$ queries** (`0.216 ms` `B2` vs `176.8 ms` `rg` query) |
| **`Universal Ctags`** (`6.1.0`) | Flat regex/scanner tags with non-function bloat; zero edges, metrics, or ranking | Corpus `J=0.633`, dev `J=0.536`: `ctags` emits `54K+` const/prop/var tags on dev repos, yet misses `1,875` TS arrow functions | **RepoLens `19.40x` slower** `[14.80, 27.25]` (`168.3 ms`; `11.03x` RSS); `ctags` is Pareto-optimal for fast pure tag extraction |
| **`tree-sitter` tags** | AST tag emission without cross-file graph, edge status, metrics, or persistence | Closest symbol alignment (`J=0.865` corpus / `0.814` dev); differs mainly on TS arrow functions & C macro recovery | **RepoLens `3.43x` slower** `[2.72, 7.85]` (`742.7 ms`); `1.91x` slower for `P1`; parsing alone is only `6.8%` of RepoLens time |
| **`Python ast` oracle** | Standard-library single-language exact definition oracle; no cross-file graph | RepoLens achieves **`100.0%` recall** (`18,181/18,181` corpus; `3,098/3,098` dev, `J=0.9914` corpus / `1.000` dev) | Reference ground-truth check (negligible standalone Python AST cost) |
| **`lizard`** (`1.26.1`) & **`radon`** (`6.0.1`) | Standalone cyclomatic complexity counters; zero symbols/edges/retrieval | `lizard` matches **`90.9%` exact** ($\rho=0.880$; dev Java bias `+0.564` on nested lambdas/ternaries); `radon` `48.5%` exact ($\rho=0.425$, dev `-1.221` comprehensions/nesting) | **RepoLens `3.13x` slower** vs `lizard` `[2.35, 4.12]` and **`7.77x` slower** vs `radon` `[4.04, 12.13]`, while emitting full Graph IR + SQLite + FTS5 |
| **`aider_style`** (`nx 3.7`) | Unlabelled cross-file ref-graph PageRank for LLM prompt packing (`B4a`) | File-level static PPR agrees moderately ($\tau=0.513$), but query-level **`B4` vs `B4a` disagrees ($\tau=-0.072$**, top-10 `48.3%`); retrieval accuracy `PENDING` | **RepoLens `2.45x` slower** `[2.23, 3.09]` (`1,204.6 ms` matched); `1.27x` vs `P1` while producing typed function edges, complexity, and evidence |
| **`PyCG`** (`0.0.8`) | Whole-program Python flow/assignment solver; crashes on heavy modern repos | Micro-benchmark: `native` **$F_1=0.929$ vs `PyCG` $0.786$**; on dev repos `PyCG` crashed `5/7` corpus repos and emitted `0` edges on `click` | **RepoLens `12.8x` faster** (`0.078x` wall time `[0.051, 0.105]`, `24,292 ms` on 2 Py repos), equal RSS (`0.984x`) |
| **`naive_name`** (ablation) | Naive global symbol-name resolution inside RepoLens (no scopes/imports/types) | Micro $F_1=0.750$ vs `native` $0.929$; on 16 dev repos `naive` misses `18,732` `native` resolutions while over-linking `5,132` unres/dyn calls + `458` conflicts | Negligible resolver delta inside identical Phase 2 pipeline |
| **`CodeQL`/`Joern`/`Semgrep`/`SCIP`/`Understand`/`Sourcetrail`** | Compiler-backed (`CodeQL`, `SCIP`, `Understand`), CPG (`Joern`), or pattern (`Semgrep`) platforms | Higher compiler precision (`CodeQL`, `SCIP`, `Understand`), but lack built-in `BM25F`/LTR function retrieval & abstaining evidence bundles; `NOT-RUN` | Build-coupled & multi-GB DB overhead (`CodeQL`/`Joern` documented); RepoLens runs build-free under 83.4 MB median RSS |

### Explicit Accounting: Worse, Equal, and Better

- **Where RepoLens Is Worse (Measured with CIs):**
  1. **Raw symbol/regex/complexity scanning speed:** On 42 repos, `RepoLens Full` is **`54.37x` slower than `ripgrep`** (`[35.64, 94.00]`), **`19.40x` slower than `ctags`** (`[14.80, 27.25]`), **`3.43x` slower than `tree-sitter tags`** (`[2.72, 7.85]`), **`3.13x` slower than `lizard`** (`[2.35, 4.12]`), and uses `11.03x`–`19.68x` higher peak RSS (`83.4 MB` vs `7.8/6.9 MB`). Scaling is mildly super-linear ($b=1.150$ vs `0.342–0.717`). For small $Q < 8$ ad-hoc searches, `ripgrep` wins strictly.
  2. **Incremental rebuild amortization:** Despite `ParseCache` hashing, full-snapshot graph resolution & SQLite storage keep incremental git commits at only **`0.99x–1.15x`** speedup (`click`, `chi`, `doctest`).
  3. **Preprocessor-heavy C/C++ clean parse & semantics:** C clean parse (`0.783`) and C++ clean parse (`0.505`; `spdlog` `0.1899`) lag compiler-driven tools (`CodeQL`/`clang`), and C++ resolution remains `experimental` (`83.8%` synthetic fixture rate).
- **Where RepoLens Is Equal:**
  1. **Python syntactic symbol extraction:** Matches the exact Python `ast` oracle with **`100.0%` recall** across all 7 corpus repos (`J=0.9914`) and `1.0000` Jaccard on the dev subset—statistically tied with `tree-sitter tags` and `ctags`.
  2. **Cyclomatic complexity vs. `lizard`:** On 75,917 matched functions across 42 repos, achieves `90.9%` exact match (`92.5%` repo mean, `rho = 0.908`), essentially equivalent in Go (`97.3%`), Python (`94.8%`), and C++ (`93.6%`).
- **Where RepoLens Is Better:**
  1. **Unified multi-capability offline delivery on a single Pareto frontier (`CCI=1.000`):** Delivers polyglot symbol tables, status-labeled typed graphs (`CALLS/IMPORTS/INHERITS/IMPLEMENTS/REFERENCES/TESTS`), AST complexity, BM25F/PPR/LTR ranking (`0.216 ms` `B2` median query latency, breaking even vs `ripgrep` at $Q^* \approx 14.1$ queries), and deterministic templated evidence in one build-free FOSS pipeline (`83.4 MB` median RSS).
  2. **Robustness and efficiency vs. Python interprocedural analyzer (`PyCG`):** Succeeds on `42/42` repos including all `7/7` Python repos where `PyCG 0.0.8` failed on `5/7`, runs **`12.8x` faster** on the `2` succeeded Python repos (`[0.051, 0.105]` ratio), and achieves higher $F_1$ than both `PyCG` (`0.786`) and `naive_name` (`0.750`) on the 26-call Python micro-benchmark ($F_1 = 0.929$).
  3. **Epistemic transparency vs. heuristic ref-graphs (`naive_name`, `aider_style`):** Instead of collapsing all references into unlabeled file weights or over-confident name matches (`5,132` false `naive_name` resolutions/dynamic hits prevented in dev), RepoLens isolates `ambiguous`, `dynamic`, and typed `unresolved` reasons alongside `41.0%–18.5%` resolved calls and static `TESTS` links (`141,578` edges). *(Crucial caveat: whether this structural fidelity improves human-judged retrieval `NDCG@10` or corpus call precision awaits `PENDING-HUMAN-LABELS`.)*

---

## 5.7 Threats Specific to the Comparative Study

1. **Tool-Scope & Pipeline Mismatch:** Comparing end-to-end RepoLens (I/O discovery, AST, complexity, resolution, SQLite FTS5) against stateless single-purpose CLIs (`ripgrep`, `ctags`, `lizard`) compares dissimilar scopes; we mitigate this via `repolens_p1`, parse+graph isolation, Amdahl stage shares, and capability normalization ($\text{ms/CCI}$), yet Python interpreter startup (`~685 ms`) remains inseparable from pure subprocess comparisons.
2. **Kind Mapping Harmonization:** Filtering `ctags` raw tags (`24,300` constants, `20,813` properties) into comparable `function`/`class` buckets penalizes `ctags` precision whenever object properties or macros overlap syntactic ranges; conversely, RepoLens counts arrow expressions as functions in TS while `ctags` does not.
3. **Unrun External Platforms (`NOT-RUN`):** Omitting `CodeQL` (licence restriction), `SCIP`, `Joern`, `Semgrep`, `OpenGrok`, `Understand`, and `Sourcetrail` from live runtime measurements limits empirical Pareto plotting to 9 installed modes; qualitative Table 5.2 cells rely strictly on verified documentation rather than measured local timings.
4. **Subset & Small-$N$ Constraints:** Only Python has an exact AST oracle (`7` repos; `2` in `dev`), `radon` applies only to Python (`7` repos), and `PyCG` completed on only `2` Python repos (`n=2` wide CI `[0.051, 0.105]`), preventing corpus-wide cross-tool call-graph extrapolation beyond Python.
5. **Post-Hoc `dev`-Only Fine-Grained Comparisons:** Pairwise tool Jaccard, `native` vs `naive_name` & `pycg` edge overlaps, `B4` vs `B4a` correlations, Bland–Altman LoAs, and Amdahl stage splits (`D-7-01`) were performed after Phase 2–3 results strictly on the 16 `dev` repos; generalization to held-out repos is inferred, not directly re-benchmarked, and both corpus call precision and retrieval `NDCG@10` remain **`[PENDING-HUMAN-LABELS]`**.
6. **Configuration & OS Bias:** Default CLI flags (`ctags --fields=+KnS --extras=+q`, `lizard` defaults, `aider_style` reimplemented over `tree-sitter` tags + `networkx 3.7` rather than live `aider-chat`) on Windows 11 NTFS cannot predict Linux build-server performance or tuned multi-daemon server deployments.

---

# 6. RQ-B Protocol Status, Evidence Audit Design, Application Vision, and Discussion

Whereas Section 5 reported measured comparisons on structural extraction, complexity, and efficiency (RQ-A1–RQ-A3), **RQ-B** investigates whether typed repository graph features ($\mathbf{x}_G$) measurably improve supervised function-level retrieval (`NDCG@10`), and **H3 (`E8`)** evaluates the factual accuracy of deterministic evidence bundles. Because human benchmark labels (`bench/labels/final.jsonl`) have not yet been collected (`ready_for_final = false`, `[src: results/phase4/dev/preconditions_status.json]`), **zero empirical RQ-B retrieval or H3 human-audit accuracy numbers exist**. This section records verified synthetic plumbing validations (`IMPLEMENTED+SYNTHETIC-ONLY`), presents the pre-registered `T-B1`–`T-B15` reporting templates (`[PENDING: human labels required]`), details the offline student comprehension tool vision (`DESIGNED / UI v1 — NOT EVALUATED`), and synthesizes findings, limitations, ethics, and reproducibility.

---

## 6.1 RQ-B Pre-Registered Experimental Status and Templates (`T-B1`–`T-B15`)

### Infrastructure Status and Synthetic Sanity Validation (`[SYNTHETIC]`)

Every component required to execute Phase 4—the frozen 41-feature schema (`1.0.2`, hash `81860d5e8db45b9e`), candidate pool (`A5`, `max_candidates=300`), `TRAINVAL`/`TEST`/`WEAK_ONLY` splits (`22/8/12`, `bench/splits.json`), nested 5×4 repo-grouped CV, three learners (`lr`, `lgbm_gbdt`, `lgbm_ranker`), permutation controls (`C1`, `C1b`), degradation/resolver views (`E4`), cluster bootstrap/Holm/MDE engine, and Task F freeze guards—is implemented in `src/repolens/`. Table 6.1 records verified **plumbing sanity tests** (`[src: results/phase4/dev/synthetic_controls.json]`) constructed over planted synthetic feature matrices (`lr` learner). **These synthetic numbers validate pipeline invariants only and must never be cited as empirical evidence for RQ-B.**

**TABLE 6.1.** `[SYNTHETIC]` Plumbing Sanity Verification of Phase 4 Controls, Edge-Kind Ablation (`E3`), and Degradation (`E4`) (`[src: results/phase4/dev/synthetic_controls.json]`).

| Synthetic Regime / Condition | Primary Metric (`NDCG@10`) `[SYNTHETIC]` | Delta vs. `B6` `[SYNTHETIC]` | Diagnostic Check Verified |
|---|---|---|---|
| `planted`: `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** | 0.3821 vs **0.8984** | **+0.5162** | Learner recovers planted structural signal in `x_G` |
| `planted`: `C1` (within-query `x_G` shuffle) / `C1b` (cross-pool) | 0.4052 / 0.4185 | +0.0231 / +0.0364 | Placebo collapse confirms no label/row memorization |
| `null` (zero true signal): `B6` vs `B7` (`C1 = 0.4052`) | 0.4403 vs 0.4227 | -0.0177 | No spurious positive bias under null |
| `label_shuffled`: `B6` vs `B7` (`C1 = 0.4515`) | 0.4211 vs 0.4356 | +0.0145 | Permutation symmetry verified |
| `planted E3`: `CALLS`-only (`delta_vs_all = 0.000`) | **0.8984** (`MRR1=1.000`) | +0.5162 (`[0.460, 0.570]`) | Selective recovery of decisive edge kind (`CALLS`) |
| `planted E3`: `IMPORTS`-only (`delta_vs_all = -0.4757`) | 0.4227 (`MRR1=0.394`) | +0.0405 (`[-0.047, +0.136]`) | Edge-kind masking cleanly isolates inactive channel |
| `planted E4`: dropout `0%` $\to$ `20%` $\to$ `40%` (`n=40` q) | `0.8984` $\to$ `0.8657` $\to$ `0.7985` | `+0.516` $\to$ `+0.484` $\to$ `+0.416` | Monotonic degradation curve verified |

### Pre-Registered RQ-B Reporting Templates (`T-B1`–`T-B15`)

Tables `T-B1` through `T-B15` (`[src: results/phase4/dev/tables/T-B*.csv]`) define the locked schema populated by `repolens exp --stage final`. All metric cells carry **`[PENDING: human labels required]`** until human annotation (`bench/labels/final.jsonl`), split locking (`bench/FROZEN.lock`), and signed plan hash verification complete.

**TABLE 6.2 (`T-B1`).** Benchmark Corpus Composition, Frozen Split Allocation (`22 TRAINVAL / 8 TEST`), and Pending Annotation Counts (`[src: results/phase4/dev/tables/T-B1_benchmark_summary.csv]`).

| Split Cohort & Language Breakdown | Repositories | Questions Authored | Judged Queries |
|---|---|---|---|
| **`TRAINVAL` Folds 0–4 (`22` repos)** | `c`: `jansson` (f1), `llhttp` (f0); `cpp`: `doctest` (f3), `yaml-cpp` (f2), `fmt` (f4); `go`: `testify` (f0), `chi` (f1), `viper` (f2), `zap` (f3); `java`: `retrofit` (f0), `spark` (f1), `moshi` (f2), `gson` (f4); `js`: `sinon` (f0), `express` (f3), `yargs` (f4); `py`: `click` (f1), `httpx` (f2), `pytest-dev` (f3); `ts`: `zustand` (f0), `immer` (f1), `hono` (f4) | `0` `[PENDING]` | `0` `[PENDING]` |
| **`TEST` Held-Out (`8` repos)** | `c`: `libuv`; `cpp`: `spdlog` (`D-5-13` partial exc.); `go`: `cobra`; `java`: `javapoet`; `js`: `axios`; `py`: `rich`, `typer`; `ts`: `ky` | `0` `[PENDING]` | `0` `[PENDING]` |
| **Total Benchmark (`30` repos)** | 5 Python, 5 Java, 5 Go, 4 JS, 4 TS, 4 C++, 3 C (+12 `WEAK_ONLY` omitted from human pool) | `0` (Target 240–300) | `0` `[PENDING]` |

**TABLE 6.3 (`T-B2`, `T-B3`, `T-B4`).** Consolidated Pre-Registered Confirmatory Endpoints (`E1` Main Comparison, Holm–Bonferroni Tests, and `E2` Placebos).

| Table / Group | System / Hypothesis | Queries | `NDCG@10` | `MRR@all` / `d` | `Recall@10` / Boot 95% CI | `Recall@20` / Wilcoxon $p$ | `P@5` / Holm $p$ |
|---|---|---|---|---|---|---|---|
| **`T-B2` (`E1`)** | `B0` / `B1` / `B2` / `B3` / `B4` / `B4a` / `B5` (unsupervised) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B2` (`E1`)** | `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** (OOF `TRAINVAL` & `TEST`) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B3` (Holm)** | `H1` (`B7 - B6`) / `H1b` (`B7 - B3`) / `H1c` (`B7 - B4`) | `[PENDING]` | $\Delta=$ `[PENDING]` | $d=$ `[PENDING]` | CI `[PENDING]` | $p=$ `[PENDING]` | $p_{\text{Holm}}=$ `[PENDING]` |
| **`T-B4` (`E2`)** | Controls: `B6`, `B7`, `C1` (5-seed within-query `x_G` perm.), `C1b` | `[PENDING]` | `[PENDING]` | $\Delta_{\text{B6}}=$ `[PENDING]` | — | — | — |

**TABLE 6.4 (`T-B5`–`T-B15`).** Pre-Registered Ablation, Stratification, Dense, Pooling, Robustness, and Transfer Table Inventory (All Performance Cells **`[PENDING: human labels required]`**).

| Template ID | Columns in Locked CSV Schema (`results/phase4/dev/tables/`) | Planned Strata / Rows | Status |
|---|---|---|---|
| **`T-B5`** (`E3` Edge Kinds) | `Variant`, `NDCG@10`, `Delta_vs_ALL`, `CI_vs_ALL`, `Delta_vs_B6` | Single-kind & leave-one-out (`CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS`; note `OVERRIDES` absent per `D-7-03`) | `[PENDING]` |
| **`T-B6`** (`E4` Degradation) | `View_Condition`, `NDCG@10`, `MRR`, `Delta_vs_B6`, `CI_vs_B6` | Dropout `{0%,20%,40%,60%}` $\times$ `{random, by_kind, by_status}` + `{native, naive_name, pycg}` (`P-same` & `P-deploy`) | `[PENDING]` |
| **`T-B7`** (`E5` Query Strata / `H2`) | `Stratum`, `Queries`, `B7_NDCG10`, `B6_NDCG10`, `Delta`, `Boot_95CI` | `identifier_bearing` vs `non_id`; `single_file` vs `multi_file` (`>=2` gold files); 6 categories + interaction contrast CI | `[PENDING]` |
| **`T-B8`** (`E5` Language Strata) | `Stratum`, `Queries`, `B7_NDCG10`, `B6_NDCG10`, `Delta`, `Boot_95CI` | All 7 languages + resolution-quality tertiles | `[PENDING]` |
| **`T-B9`** (`X2` Feature Grid) | `Subset`, `Features`, `NDCG@10`, `MRR`, `Recall@10` | `{L, L+C, L+R, L+G, L+C+R, L+C+G, L+R+G, L+C+R+G}` (`8` to `41` features) | `[PENDING]` |
| **`T-B10`** (`X3` LOLO Transfer) | `HeldOut_Language`, `Repos`, `Queries`, `B6_NDCG10`, `B7_NDCG10`, `Delta` | Languages with $\ge 3$ `TRAINVAL` repos (`go, java, js, py, ts`) | `[PENDING]` |
| **`T-B11`** (`E7` Dense / `H3_dense`) | `System`, `NDCG@10`, `MRR`, `Delta_vs_B6d` | `B5` (`e5-small-v2`), `B6d` (`L+C+R+D`), `B8` (`L+C+R+G+D`) | `[PENDING]` |
| **`T-B12`** (`E6` Pooling Bounds) | `Metric_or_Condition`, `Value`, `Note` | `PoolRecall@K` ($K\in\{20,50,100,300\}$), `C2` (`bm25only`), `fixed_pool` vs `end_to_end`, `unindexed_gold > 30%`, `Judged@10` | `[PENDING]` |
| **`T-B13`** (`X1`/`X5` Learners) | `Learner_or_Regime`, `B6_NDCG10`, `B7_NDCG10`, `Delta`, `B7_MRR`, `Scope` | `lr`, `lgbm_gbdt`, `lgbm_ranker`, `lgbm_reg`, plus `X5` weak supervision on `train+weak_only` & `X8` exploratory `B6f/B7f` | `[PENDING]` |
| **`T-B14`** (`X6` Importance) | `Method`, `Family_or_Feature`, `Importance_or_Drop`, `Detail` | Grouped family permutation drop (`L,C,R,G`), LR standardized coefs, LGBM gain importance | `[PENDING]` |
| **`T-B15`** (`E9` & `X7`) | `Section`, `ID_or_Status`, `Repo_or_Repos`, `Baseline`, `Target_or_B7` | `E9` SWE-bench screened (`11` repos / `425` instances verified; evaluation `[PENDING: clones absent]`) + `X7` top-10 wins/losses | `[PENDING]` |

### Conditional Interpretation Commitments (Pre-Registered Decision Criteria)

1. **Conditional Scenario A — Hypotheses Supported:** Should `H1` (`B7 > B6`), `H1b` (`B7 > B3`), and `H1c` (`B7 > B4`) all reject their nulls after Holm correction ($p_{\text{Holm}} < 0.05$) on 22 `TRAINVAL` repositories with concordant positive sign on the 8 held-out `TEST` repositories, while `C1` within-query `x_G` permutation collapses $\Delta(\text{C1} - \text{B6})$ toward zero and `E6` fixed-pool gains remain intact above lexical pooling expansion (`C2`), we will conclude that typed polyglot graph structure provides non-redundant signal beyond identifier/field heuristics (`L, C, R`), graph diffusion (`B3, B4`), and feature dimensionality. Edge-kind ablations (`E3`) and degradation curves (`E4`) will then localize which relation types (`CALLS` vs. `IMPORTS`/`TESTS`/`INHERITS`) sustain those gains under partial static analysis.
2. **Conditional Scenario B — Mixed / Regime-Conditional Evidence:** Should overall `H1` fall short of confirmatory rejection ($p_{\text{Holm}} \ge 0.05$ or marginal magnitude below the planning MDE $0.057$), or should `B8` vs. `B6d` shrink graph marginal gain once dense similarity `D1/D2` enters the pool (`H3_dense`), we will report the overall aggregate transparently as inconclusive/conditional and inspect the pre-registered `H2` interaction contrasts (`T-B7`, `E5`). Strong positive separation restricted to non-identifier-bearing or multi-file queries would support targeted invocation of typed graph features specifically where surface lexical signals under-determine architectural relevance.
3. **Conditional Scenario C — Hypotheses Not Supported / Null Result:** Should `B7` fail to surpass `B6`, `B3`, or `B4` across both OOF `TRAINVAL` and `TEST` splits, fail to separate from `C1` dimensionality placebos, or owe all observed gains to `A5` multi-channel pooling rather than supervised `x_G` scoring (`E6`), we will publish the null finding without post-hoc feature additions, threshold tuning on `TEST`, or unplanned model changes—noting that lexical BM25F plus AST/file context (`B6`) or unsupervised diffusion (`B4`) suffices for function retrieval even while RepoLens's typed Graph IR retains its structural utility for navigation, dependency auditing, and deterministic evidence bundles.

---

## 6.2 Deterministic Evidence Bundle Validity (`H3` / `E8`)

Independent of retrieval ranking gains, pre-registered secondary question **`H3` (`E8`, `O18`)** evaluates the factual fidelity of RepoLens's deterministic evidence bundles (`Section 3.14`). All sampling, blind export, and statistical scoring software exists (`src/repolens/audit/sample.py`, `pack.py`, `score.py`), awaiting populated `B7` OOF top-3 predictions (`PENDING-HUMAN-LABELS`):
- **Sampling stratification (`audit/sample.py`):** Draws `150` bundles (minimum acceptable floor `100`) strictly from `TRAINVAL` OOF top-3 `B7` ranked items stratified cleanly across `language` $\times$ `path_length in {1, 2, 3, none}` $\times$ `weakest_edge_confidence in {high, medium, low}` $\times$ `tier in {resolved, possible, none}`, with `25%` blind dual-auditor overlap for inter-auditor Cohen's $\kappa$.
- **Blind auditing & metrics (`audit/score.py`):** Human auditors verify every path edge against live repository source lines (`CORRECT`, `WRONG_TARGET`, `NO_SUCH_EDGE`, `CANNOT_DETERMINE`) and every slot-filled statement (`SUPPORTED`, `UNSUPPORTED`, `CANNOT_DETERMINE`), computing edge precision by confidence tier (`high`/`medium`/`low`), path validity rate, unsupported-statement rate, and `NO_RESOLVED_PATH` abstention accuracy with Wilson score 95% CIs (`Eq. (43)`) and cluster-bootstrap CIs.

---

## 6.3 Retrieval Query Efficiency Summary (`R5`, Coupled to Section 5.5)

Measured across `990` queries over 22 `TRAINVAL` repositories (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`), RepoLens decouples indexing from interactive serving:
- **Lexical/BM25F retrieval latency (`p50` / `p95` / `p99`):** `B1` (`0.191 / 1.760 / 3.237 ms`), **`B2` (`0.216 / 1.891 / 4.125 ms`)**, `B3` (`0.418 / 3.110 / 6.244 ms`), and `B0` (`5.961 / 33.451 / 58.078 ms`).
- **Graph-diffusion PPR latency:** `B4a` file PPR (`10.660 / 68.530 / 86.292 ms`) and **`B4` function PPR (`28.211 / 360.245 / 539.904 ms`)**—significantly slower at `p99` on dense Java/TS graphs due to `max_iter=40` power iteration over `|V_fn|` nodes.
- **Supervised feature extraction batch latency:** Extracting all 41 features (`+B2` scores) across a `<=300`-candidate pool (`91` batch runs / `199,098` rows) consumes a median **`477.13 ms/query`**. For a 10–30 query repository exploration session, fast `B2/B3` lookup breaks even with repeated `ripgrep` CLI scans (`176.8 ms` median per scan) at **$Q^* = 14.06$ queries** (full index) or **$8.22$ queries** (P1 index), whereas per-query supervised reranking (`B7`) adds `~0.48 s` of feature-engineering latency per query unless cached on disk.

---

## 6.4 Offline Code-Comprehension and Interview-Prep Application Vision (`DESIGNED / PARTIAL UI v1 — NOT EVALUATED`)

A long-term motivating application for RepoLens is helping students and engineers inspect unfamiliar or AI-generated codebases offline without leaking proprietary source code to external LLM APIs (`Section 1.3`). We explicitly distinguish **what is implemented in Phase 6 (`UI v1` & `ask/`)** from **planned educational extensions (`DESIGNED, NOT EVALUATED`)**, making **zero empirical learning-benefit claims**.

### Implemented Today (`UI v1` Landing Page and Deterministic Q&A Router)

The Phase 6 web server (`repolens ui`, `src/repolens/ui/server.py`, `intake.py`, `security.py`, `ui/static/index.html`) and intent router (`src/repolens/ask/`) are functional local software:
1. **Three intake workflows (`ui/static/index.html`):** (i) browser drag-and-drop **folder / `.zip` upload** (with heavy build/vendor exclusion and server-side zip-bomb byte-ratio limits), (ii) direct **local filesystem folder scan** (`path` containment validation), and (iii) optional online/local **GitHub repository import** (`git clone --depth 1`) alongside a built-in multi-language demo project.
2. **Deterministic Q&A & graph explorer (`ask/rules.yaml`, `ask/router.py`):** Pattern matches user queries across 8 deterministic intents without generative AI (`OVERVIEW`, `HOTSPOTS` [dead candidates, untested, hubs, largest, complex], `TESTS`, `IMPORTS`, `CALLERS`, `CALLEES`, `EXPLAIN`, `DEFINE`), renders clickable edge views (`native` vs. `naive_name`) and rankers (`B1..B4a`, `B7` if trained weights exist), and links directly to `SourceReader`-verified source lines.

### Planned Educational Extensions (`DESIGNED, NOT EVALUATED`)

Five pedagogical modules are designed over RepoLens's deterministic graph primitives (`GraphIR`, AST metrics, Tarjan SCC, static `TESTS`), each bounded by explicit verification guarantees and limits:

| Proposed Module (`DESIGNED`) | Deterministic Underlying Mechanism | What It Verifies Strictly | What It Strictly Cannot Verify |
|---|---|---|---|
| **1. Byte-Anchored Code Explanations** | Maps tree-sitter AST node kinds, cyclomatic branch points, resolved calls, and parameter/return counts through `templates/en.yaml`-style fixed schemas anchored to `SourceReader` spans. | Exact syntactic structure, line/byte spans, resolved target locations, static branch count, explicit `[PARTIAL]`/`[UNRESOLVED]` warnings. | Programmer high-level intent, domain semantics, algorithm optimality, or undocumented business invariants. |
| **2. Architecture & Request-Flow Views** | Runs Tarjan SCC cycle detection (`_tarjan_scc`), global PPR hub ranking (`cards.py`), framework route/decorator signature matching, and `O17` bounded call paths. | Structural module dependency DAGs, import cycles, entry-to-handler static call chains when edges are `RESOLVED`. | Dynamic dependency injection, runtime event-bus callbacks, reflective routing tables, or cross-service RPC calls. |
| **3. Rule-Based Improvement Findings** | Deterministic threshold rules over `GraphIR` + `function_metrics`: high cyclomatic complexity, excessive nesting depth, AST subtree/token hash duplication, multi-node import cycles (SCC $|C|\ge 2$), untested PageRank hubs (`tests_in_degree==0`), zero-caller unexported dead-code candidates, and syntactic risk patterns (`eval`, `exec`, dynamic shell). | Syntactic complexity counts, static graph in-degree zero status, exact duplicate AST blocks, presence of risk AST nodes. | Runtime reachability (uncalled helpers invoked via reflection/CLI registration/callbacks), true dynamic test coverage, or exploitability. |
| **4. Predict-Then-Reveal Graph Quizzes** | Deterministically masks a callee, exception branch, return value path, or downstream caller on a verified subgraph (`status == RESOLVED`), asks the learner to trace the flow, then reveals the `O17` evidence path. | Exact correspondence between learner-selected symbol/path and static `GraphIR` ground-truth topology (`callees`, `tests`, branch count). | Deep conceptual refactoring judgment, subtle race/concurrency reasoning, or open-ended prose answers. |
| **5. Building-Block System-Design Prompts** | Maps detected structural motifs (middleware pipelines, retry/backoff loops, cache lookups, observer/callback registries, adapter class hierarchies) to curated architectural discussion prompts and trade-off checklists. | Presence of the structural motif in `GraphIR` (inheritance/call/loop topology). | Suitability of the architecture under real production traffic, SLAs, or free-form verbal interview grading. |

### Proposed Exploratory Learning-Outcome Evaluation (`DESIGNED`)

To test whether deterministic graph-backed comprehension aides improve developer/student understanding without hallucination risk, future work can deploy the already-implemented **O21 Usability Pilot Kit** (`[src: docs/usability_pilot/PROTOCOL.md]`, `TASKS.md`, `QUESTIONNAIRE.md`, `score_pilot.py`): a within-subject counterbalanced (Latin square) offline study with $N = 12$ volunteer participants (~25 minutes each, ~5.0 moderator hours total) on two medium `TRAINVAL` repositories (`click` Python, `chi` Go; **zero `TEST` repos permitted**), comparing Baseline (`ripgrep`/editor) vs. RepoLens (`repolens explain` / `ui` / O17 bundles) on binary task correctness, time-to-correct-answer (`<=360 s`), and 5-point provenance-clarity Likert ratings. **No usability trial has been conducted to date, and no educational benefit is claimed in this report.**

---

## 6.5 Synthesis Discussion, Limitations, Ethics, Future Work, and Availability

### What the Comparative Study Establishes vs. What Remains Open

The comparative evidence in Section 5 resolves **RQ-A1–RQ-A3** cleanly: RepoLens occupies a distinct, non-dominated region on the offline tool trade-off surface (`CCI = 1.000`, `2.29 s` median warm wall time, `83.4 MB` peak RSS), delivering build-free multi-language symbols (`100.0%` Python `ast` oracle recall), `lizard`-concordant complexity (`90.9%` exact across 75,917 functions), status-labeled call/import/inheritance/test graphs, sub-millisecond `BM25F` retrieval (`0.216 ms` median, breaking even vs. repeated `ripgrep` CLI scans at $Q^* \approx 14.1$ queries), and schema-validated deterministic evidence bundles. Equally plainly, single-purpose native scanners remain far faster (`ripgrep` `54.4x`, `ctags` `19.4x`) and lighter (`<8 MB` RSS) when users need only grep matches or flat identifier tags, incremental rebuilds gain little overall speedup (`1.09–1.22x`) because full resolution and SQLite persistence rerun per snapshot, and C++ preprocessor parsing (`0.505` corpus clean parse) limits static precision without a compilation database. Meanwhile, **two core scientific questions remain open (`PENDING-HUMAN-LABELS`)**: human-audited real-corpus call precision across all 7 languages (`T3`) and whether `x_G` graph features improve learned function retrieval `NDCG@10` over non-graph and dense baselines (`RQ-B`, `T-B2`–`T-B15`).

### Consolidated Limitations

1. **Pending Human Ground Truth:** RQ-B (`E1`–`E9`, `X1`–`X8`) and `H3` (`E8`) lack human-annotated labels; only Python (`T6` micro-benchmark + Python `ast` oracle) has ground-truth structural validation.
2. **Macro-Heavy C/C++ Parse & Resolution Ceiling:** Pure AST parsing struggles on macro-heavy C (`0.783`) and C++ (`0.505`; `spdlog` `0.1899`), and C++ cross-file resolution remains `experimental` (`83.8%` fixture rate).
3. **Host OS and External Benchmark Exclusions:** All runtime/RSS measurements are Windows 11 single-host numbers (`Section 5.5`), and heavy/commercial/licence-restricted systems (`CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, `aider-chat`) are `NOT-RUN` (`Section 5.3`).
4. **General-Domain Dense Baseline (`B5`):** `intfloat/e5-small-v2` (`33.4M`, `256` tokens) reflects offline CPU constraints rather than large code-specific bi-encoders.
5. **Non-Incremental Graph Store & Single-Thread Python Ingest:** Ingest (`43.0%` mean dev runtime) and whole-graph SQLite/resolution serialization (`38.2%` combined) limit incremental git commit speedups (`0.99–1.15x`) and small-repo parallelism.

### Ethics, Security, Privacy, and Corpus Licensing

- **No Corpus Redistribution:** All 42 open-source repositories carry audited permissive/standard licences (MIT, Apache-2.0, BSD-2/3-Clause, Zlib, EPL-2.0; Appendix I) and are cloned locally by pinned SHA-256 commit hashes without redistributing third-party source trees inside RepoLens release archives.
- **Offline Privacy & GitHub Token Handling (`ui/security.py`):** Core CLI indexing/retrieval executes strictly with `HF_HUB_OFFLINE=1` and zero outbound network sockets. When the optional Phase 6 UI GitHub importer is used with private/authenticated repositories, personal access tokens (`ghp_`, `github_pat_`, Bearer, URL credentials) are held strictly ephemerally for clone execution, never written to `repolens.db` or disk logs, and scrubbed from all HTTP/error/log streams by `SecretRedactor`.
- **Anti-Cherry-Picking Governance:** `bench/test_access.log`, `bench/splits.json` lock digests, and the `--final` refusal gate structurally prevent repeated tuning on the 8 `TEST` repositories.

### Future Work Roadmap

1. **Human Benchmark Completion & `--stage final`:** Execute Task C human authoring (`240–300` queries across 30 repos), dual blind annotation ($\kappa_w \ge 0.60$), adjudication, `ANALYSIS_PLAN.md` SHA-256 signing, single-shot `--stage final` RQ-B reporting, and `E8` 150-bundle audit.
2. **Comparative Expansion:** Re-run the full benchmark suite on Linux containers alongside permissive offline `SCIP` indexers, `Semgrep` OSS, and `Joern` CPGs where licences allow third-party publication, plus code-pretrained dense retrievers (`B5`/`E7`).
3. **Performance & Language Upgrades:** Port file `ingest` / LOC counting to native extensions or multiprocessing batches, implement delta-incremental SQLite graph updates and resolution invalidation, elevate C++ out-of-line/namespace resolution via deeper `compile_commands.json` macro expansion, and expand grammar coverage (Rust, C#).
4. **Educational Tool Implementation & Pilot:** Build the rule-based improvement engine, predict-then-reveal quizzes, and system-design motif prompts on top of `GraphIR`, then run the counterbalanced O21 usability study (`12` learners, `TRAINVAL` only).

### Reproducibility Statement and Data/Code Availability

- **Exact Commands & Locked Artifacts:** Full offline reproduction instructions reside in `REPRODUCE.md` (corpus pinning in `corpus/manifest.yaml`, frozen schema `1.0.2` / `81860d5e8db45b9e`, split lock `b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`, seeds `20260101` / `20260301`). Every quantitative derived calculation and figure in Sections 5 and 6 is generated deterministically from committed JSON/CSV/raw files by scripts under `docs/paper_source/calc/` (indexed in Appendix O and audited via `docs/paper_source/check_numbers.py`).
- **Code & Data Availability Placeholder:** **[PENDING: Public archival repository URL, release tag, and Zenodo dataset/artifact DOI to be inserted upon manuscript submission; third-party repository clones will be referenced via pinned GitHub commit SHAs only.]**

---

# 7. Technical Appendices (Appendices A–O)

---

## Appendix A: Complete Mathematical Notation Reference

Every mathematical symbol appearing across Sections 3–6 and Equations `(1)`–`(45)` is defined strictly below (`docs/paper_source/` unified symbol table).

**TABLE 7.1 (Appendix A).** Comprehensive Mathematical Notation Table (`Eq. (1)–(45)`).

| Symbol | Domain / Type | Definition | Introduced Eq. |
|---|---|---|---|
| $q$, $\mathcal{R}$, $\mathcal{U}(\mathcal{R})$, $u$ | Query, repo, set, node | Developer natural-language/symbol query $q$; target repository $\mathcal{R}$; candidate function universe $\mathcal{U}(\mathcal{R})$; node $u \in \mathcal{U}(\mathcal{R})$ | (1) |
| $G_\nu$, $s_\theta(q, u \mid G_\nu)$ | Graph view, scalar | Repository graph under edge view $\nu \in \{\text{native}, \text{naive\_name}, \text{pycg}, \text{degrade}, \text{shuffled}\}$; real-valued ranker score $s_\theta$ | (1) |
| $\mathcal{F}$, $\mathcal{F}_{\text{code}}$, $\text{status}(f)$ | File sets, enum | All ingested non-ignored files $\mathcal{F}$; source code files parsed at Tier $\ge 1$ $\mathcal{F}_{\text{code}}$; parse status $\in \{\texttt{parsed}, \texttt{partial}, \texttt{skipped}, \texttt{error}\}$ | (2)–(4) |
| $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ | Typed property multigraph | Node set $V$, edge set $E$, kind maps $\kappa_V : V \to \mathcal{K}_V$, $\kappa_E : E \to \mathcal{K}_E$, status $\sigma : E \to \{\text{resolved}, \text{ambiguous}, \text{unresolved}, \text{dynamic}\}$, metadata $\pi$ | (5) |
| $H_{32}(\cdot)$, $\text{SHA256}_{64}(\cdot)$ | Cryptographic digests | Lowercase hex prefixes of UTF-8 SHA-256 (`32` hex chars for IDs via length-prefixed encoding `ascii(|x|):x`, `64` chars for `graph_hash`) | (6)–(11) |
| $\text{id}_{\text{node}}, \text{id}_{\text{ext}}, \text{id}_{\text{edge}}, \text{id}_{\text{snap}}$ | 32-char hex strings | Deterministic node, external-symbol, edge (excluding `dst`/status), and snapshot identifiers; canonical $\text{graph\_hash}(G)$ | (7)–(11) |
| $L[C]$, $P_1 \dots P_n$, $\text{merge}(\cdot)$ | Sequences, classes | C3 method resolution linearization of class $C$ with parent bases $P_1, \dots, P_n$; standard Python C3 merge operator | (12) |
| $\mathcal{C}_{\text{CHA}}(C, m)$, $\text{BFS}_{\text{sub}}(C)$ | Method set, traversal | Class Hierarchy Analysis candidate method set across $C$ and all subclasses reachable via `INHERITS`/`IMPLEMENTS` | (13) |
| $M(f)$, $\mathcal{D}_{\text{lang}}$, $c_k(f)$ | Integers | Function $f$ cyclomatic complexity ($1 + \sum$ decision points in YAML set $\mathcal{D}_{\text{lang}}$); CFG equivalent $E_{\text{cfg}} - N_{\text{cfg}} + 2P$ | (14) |
| $\text{cache\_key}(f)$ | 64-char hex string | Incremental `ParseCache` key hashing relative path, raw file content hash, extractor version, query hash, and schema version | (15) |
| $\text{doc\_id}(v)$, $\mathcal{D}(R)$ | String ID, doc set | Retrieval unit ID `repo@rel_path:name:start_line`; document universe of `FUNCTION` nodes | (16), (24) |
| $N$, $\text{df}(t)$, $\text{df}_\cup(t)$, $\text{IDF}(t)$ | Counts, float | Total indexed functions $N=|\mathcal{D}(R)|$; document frequency of stem $t$ (or union across $\mathcal{F}$); Robertson–Spärck Jones non-negative IDF | (17), (20) |
| $w_q(t)$, $\text{qtf}(t)$, $\text{tf}_f(t, d)$ | Scalars | Sublinear query term weight $1 + \ln(1 + (\text{qtf}-1))$; raw term frequency of stem $t$ in field $f$ of document $d$ | (18)–(20) |
| $k_1, b, b_f, w_f, \mathcal{F}$ | BM25/BM25F params | Saturation $k_1=1.2$, length norms $b=b_f=0.75$, field set $\mathcal{F}=\{\text{identifier, docstring, filepath, body}\}$, weights $(3.0, 2.0, 1.5, 1.0)$ | (18)–(20) |
| $\text{dl}(d), \overline{\text{dl}}, \text{dl}_f(d), \overline{\text{dl}}_f, \widetilde{\text{tf}}(t, d)$ | Lengths, pseudo-TF | Document token length (flat and per-field), corpus mean lengths, weighted length-normalized pseudo-term-frequency | (18)–(20) |
| $S_{\text{B1}}, S_{\text{B2}}, S_{\text{B3}}, S_{\text{B4}}, \tilde{S}_{\text{B2}}$ | Ranking scores | Unfielded BM25 (`B1`), fielded BM25F (`B2`), 1-hop (`B3`), function PPR (`B4`), and max-normalized `B2` | (18)–(23) |
| $\mathcal{S}_{100}(q), \mathcal{S}_{10}(q), N(v), W^{\text{fn}}_{uv}, \lambda$ | Seed sets, weights | Top-$100$/top-$10$ `B2` seed sets; graph neighbors $N(v)$; undirected function edge weights (`CALLS=1.0`, etc.); 1-hop blend $\lambda=0.25$ | (21)–(28) |
| $r^{(t)}_v, r^{(t+1)}_v, p_v, d_u, \mathcal{Z}, \alpha, \beta, \tilde{r}(v)$ | PPR variables | Iterated PageRank mass at steps $t, t+1$; personalization $p$; weighted degree $d_u$; dangling nodes $\mathcal{Z}$; damping $\alpha=0.85$; blend $\beta=0.35$; max-norm $\tilde{r}$ | (22)–(23) |
| $\mathcal{P}(q), \text{rel}_q(d), \text{PoolRecall}(q)$ | Pool set, grade, ratio | Candidate pool ($|\mathcal{P}|\le 300$); human relevance $\{0,1,2\}$; fraction of $\text{rel}_q\ge 1$ documents inside $\mathcal{P}(q)$ | (24) |
| $\mathbf{w}_q, \mathbf{w}_d, \text{idf}_{\text{ndb}}, U(q)$ | Vectors, token set | Log-TF × smoothed-IDF vectors over `{identifier, docstring, body}` for `L5`; distinct stemmed query token set $U(q)$ for `L6` | (25)–(26) |
| $A, B, \text{lev}(\cdot), \text{nm\_low}, \text{L8}$ | Sets, edit distance | Identifier subtoken sets (`split_code_identifier`); Levenshtein distance truncated at 96 chars; lexical fuzzy score `L8` | (27) |
| $\pi^*, \sigma(e), \text{G13}$ | Path, edge status, ratio | Shortest then highest-resolved directed `seed->cand` path ($|\pi^*|\le 3$); `best_path_resolved_frac` feature `G13` | (28) |
| $x_j(q, d), \text{norm\_}x_j(q, d)$ | Raw/normalized feat | Raw $j$-th feature column (`L1..R7`) and per-query pool min-max normalized value in $[0, 1]$ | (29) |
| $\mathcal{L}_{\text{LR}}, C, \omega_{y_i}, \mathbf{w}, b, \tilde{\mathbf{x}}_i, z_i$ | LR objective & weights | L2 regularization strength $C$; balanced class weight $\omega_{y_i}$; coefficients/intercept; fold-standardized vector; logit $z_i$ | (30) |
| $w_j^*, g_i, h_i, \lambda_{L2}, I_j$ | GBDT parameters | Leaf $j$ optimal Newton weight; sample gradients $g_i$ & Hessians $h_i$; L2 leaf penalty $\lambda_{L2} \in \{1, 10\}$; leaf sample set $I_j$ | (31) |
| $\Delta\text{NDCG}_{ij}, \lambda_{ij}, G(\text{rel}), \text{IDCG}@20, \sigma_L$ | LambdaRank terms | NDCG swap delta; pairwise gradient weight; gain $2^{\text{rel}}-1 \in \{0,1,3\}$; ideal DCG at rank 20; sigmoid steepness $\sigma_L$ | (32) |
| $\kappa(\pi), c_{\text{high}}, \text{conf}(s), \text{id}(s)$ | Lexicographic key | Evidence path tuple $(|\pi|, -|\text{HIGH}|, |\text{non-HIGH}|, \text{edge\_ids})$ | (33) |
| $w_{ij}, \kappa_w, O_{ij}, E_{ij}$ | Agreement metrics | Quadratic disagreement weight $(i-j)^2/4$ on $\{0,1,2\}$; weighted Cohen's $\kappa_w$; observed $O_{ij}$ and expected $E_{ij}$ proportions | (34) |
| $\mathcal{S}_A, \mathcal{S}_B, \tau, M_\tau, P_{A\to B}, R_{A\to B}, J^{(\tau)}$ | Definition matching | Deduplicated `(file, name, start_line)` symbol sets; line tolerance $\tau\in\{0,1,3\}$; bipartite match count; Precision, Recall, Jaccard | (35) |
| $\text{TP}, \text{FP}, \text{FN}, \text{Prec}, \text{Rec}, F_1$ | Classification counts | True positive, false positive, false negative edge counts and harmonic mean $F_1$ | (36) |
| $\rho_S, r_{x,i}, r_{y,i}, \bar{r}_x, n_R$ | Rank correlation | Tie-aware Spearman $\rho_S$ over $n_R$ matched functions with average ranks $r_x, r_y$ | (37) |
| $L_i, y_i, a, b, \varepsilon_i, t_{0.975,N-2}, \text{SE}(\hat{b})$ | Power-law fit | Code LOC $L_i$; wall ms or RSS MB $y_i$; OLS $\log_{10}$ intercept $a$ and scaling exponent $b$; residual $\varepsilon_i$; 95% Student-$t$ CI | (38) |
| $Q^*(R), t_{\text{index}}, t_{\text{scan}}, t_{\text{query}}, \epsilon$ | Break-even metrics | Queries to amortize upfront RepoLens index ($t_{\text{index}}$) over per-query savings $t_{\text{scan}} - t_{\text{query}}$; small guard $\epsilon>0$ | (39) |
| $\text{DCG}@k, \text{NDCG}@k, \text{IDCG}@k$ | Retrieval metrics | Exponential-gain discounted cumulative gain at cutoff $k$ (`k=10` primary) normalized by ideal DCG | (40) |
| $p_{(j)}^{\text{Holm}}, p_{(i)}, m$ | Multiplicity control | Holm–Bonferroni step-down adjusted $p$-value across $m=3$ confirmatory hypotheses `{H1, H1b, H1c}` | (41) |
| $\hat{\Delta}_{\text{IC}}, \bar{\delta}_{\text{non-id}}, \bar{\delta}_{\text{multi-file}}$ | Interaction contrast | Difference of stratum mean paired deltas (`H2`) tested via cluster bootstrap (`seed+17`) | (42) |
| $\hat{p}, n, z$ | Wilson proportion | Observed fraction $\hat{p}=x/n$ and standard normal quantile $z = 1.959964$ for 95% Wilson score bounds (`E8`) | (43) |
| $\text{DEFF}, \bar{m}, K, \text{ICC}, N_{\text{eff}}, \text{MDE}, \sigma_\delta$ | Power parameters | Design effect $1 + (\bar{m}-1)\text{ICC}$; repo clusters $K=22$; mean queries/repo $\bar{m}$; intraclass correlation; effective $N$; min detectable effect | (44) |
| $\text{CCI}(t; \mathbf{w}), s_{t,d}, w_d$ | Descriptive index | Weighted normalized capability score over $d \in \{1..9\}$ dimensions ($s_{t,d} \in \{0, 0.5, 1\}$) | (45) |

---

## Appendix B: Complete Consolidated Feature Specification (`v1.0.2`, `81860d5e8db45b9e`)

Tables 3.3–3.6 (Section 3.12) detail every formula, range, and edge-case policy; Table 7.2 provides the canonical flat serialization order (`0`–`40`) emitted by `src/repolens/features/schema.py`, plus the 3 non-frozen exploratory columns isolated in `families.py`. All 41 frozen features emit both raw `<name>` and per-query pool min-max normalized `norm_<name>` variants.

**TABLE 7.2 (Appendix B).** Canonical Order and Metadata of All `41` Frozen Features + `3` Exploratory Columns (`FEATURE_VERSION = 1.0.2`).

| Slot | Column Name | Family | Data Type / Range | Excluded in `B6`? | Notes / Exploratory Designation |
|---|---|---|---|---|---|
| `0..7` | `bm25_body`, `bm25_name`, `bm25_doc`, `bm25_path`, `tfidf_cosine`, `query_token_coverage`, `exact_ident_match`, `name_fuzzy_score` | `L` (8) | float $\ge 0$ (`L5–L8 \in [0,1]$) | No | Pure lexical `O16`; imports zero graph structures (`lexical.py`) |
| `8..19` | `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial` | `C` (12) | float $\ge 0$ | No | AST & function-metric attributes (`extractor.py:290-305`) |
| `20..33` | `undir_seed_dist`, `dir_seed_to_cand_dist`, `dir_cand_to_seed_dist`, `resolved_in_degree`, `resolved_out_degree`, `weighted_in_degree`, `weighted_out_degree`, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, `simple_paths_from_seeds`, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree` | `G` (14) | float (`[0..4]`, `[0..50]`, `[0,1]`, $\mathbb{Z}_{\ge 0}$) | **Yes** | Pure topology (`O23`), respects active `--edge-view` (`graph_features.py`) |
| `34..40` | `same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25` | `R` (7) | float (`{0,1}`, `[0..10]`, `[0..6]`, $\ge 0$) | No | Seed-relative file/class/import/test context (`extractor.py:306-353`) |
| *Ext-1..2* | `dense_pool_cosine`, `dense_pool_zscore` | `D` (2) | float (`[-1,1]`, `(0,0.5]`) | `B6d`/`B8` only | Pool-restricted `e5-small-v2`; `D2` stores `1/(rk+1)` (`dense.py:232`) |
| *Ext-3* | `file_ppr` | `F` (1) | float `[0, 1]` | `X8` (`B6f/B7f`) only | Exploratory Aider-style file PPR isolated outside frozen 41 columns |

---

## Appendix C: Qualified-Name Grammar and Function Extraction Policy

Authoritative specification verified against `docs/LANGUAGE_SUPPORT.md` and `src/repolens/adapters/`. Duplicates sharing `(repo_rel_path, kind, qualified_name)` receive monotonic 0-indexed `ordinal` in source-position order `(start_line, start_col, start_byte)`.

**TABLE 7.3 (Appendix C).** Per-Language Qualified Name Construction and Function Policy.

| Language | Module Prefix | Container (`CLASS`) | Callable (`FUNCTION`) | Overloads / Anonymous Lambdas / Declarations |
|---|---|---|---|---|
| **Python** | Dotted module (`pkg.sub.mod`; `__init__.py` $\to$ `pkg.sub`) | `<mod>.<Class>` (nested `.Inner`) | `<mod>.<func>` / `<mod>.<Cls>.<meth>` | `@overload` via `ordinal`; inline `lambda` **not** extracted (calls folded to encloser) |
| **JavaScript / TypeScript** | POSIX path stem (`src/utils/index`) | `<mod>.<Cls>` / `<Interface>` / `<Enum>` | `<mod>.<func>`, arrow/func expr when named (`const f = ()=>`) | Inline `arr.map(x=>...)` folded to encloser; TS overload sigs via `ordinal` |
| **Java** | `<pkg>.<FileStem>` | `<pkg>.<Class>` (nested `.Inner`) | `<pkg>.<Cls>.<m>(<param_types>)` | Overloads distinct via param signature; Java `->` lambdas folded to encloser |
| **Go** | Directory module / pkg | `<mod>.<StructOrInterface>` | `<mod>.<Fn>` or `<mod>.(<Recv>).<Meth>` | Pointer `*T` stripped in receiver `(T)`; anonymous `func()` folded to encloser |
| **C** | POSIX path stem | `<mod>.<StructOrEnum>` | `<mod>.<func>` | Header prototypes extracted as `declaration` when body absent; duplicate via `ordinal` |
| **C++** | POSIX path stem | `<mod>::<ns>::<Cls>` (or `<ns>::<Cls>`) | `<mod>::<ns>::<fn>(<params>)` | Param list encodes overloads; `[](...){}` lambdas folded; templates extracted un-monomorphized |

---

## Appendix D: Per-Language Tier-2 Resolution Capabilities and Golden Fixture Rates

Measured via `tests/integration/test_resolver_goldens.py` (`[src: results/phase2/resolver_fixture_rates.json]`, `[src: docs/LANGUAGE_SUPPORT.md]`). Languages below the `85.0%` fixture pass gate carry mandatory `experimental` status (`O26`, `D-5-15`). Note one code discrepancy: `CppAdapter.capabilities()` (`src/repolens/adapters/c_cpp_adapter.py:493`) still emits `resolution_depth="partial"` rather than `"experimental"`, and structural `IMPLEMENTS` runs exclusively for Go in `native_provider.py:1157-1257` despite `LANGUAGE_SUPPORT.md:78` mentioning TS structural interfaces.

**TABLE 7.4 (Appendix D).** Resolution Mechanisms, Edge Coverage, and Golden Fixture Pass Rates (`O26`).

| Language | Doc Status (`O26`) | Fixture Pass Rate (`Pass/Total`) | Mechanisms Active | Key Static Limits |
|---|---|---|---|---|
| **TypeScript** | Supported | **100.0%** (`27/27`) | `tsconfig.json` `paths`/`baseUrl`, workspaces, annotations, return prop., explicit `IMPLEMENTS`, `TESTS` | Generic call instantiation & mapped conditional types un-evaluated |
| **JavaScript** | Supported | **97.1%** (`34/35`) | ESM imports, CommonJS `require()`, `new Ctor()` + `this`, CHA, `REFERENCES`, `TESTS` | Dynamic `module.exports = ...` mutations & deep promise chains |
| **Python** | Supported | **94.4%** (`34/36`) | Relative/pkg imports, aliases, annotations, `self`/`cls`, `__init__`, C3 MRO + CHA, `TESTS` | Higher-order callable params & dict dispatch remain `unresolved`/`ambiguous` |
| **C** | Supported | **91.2%** (`31/34`) | Quoted `#include`, same-stem `.h`/`.c` pairing, macro space-retry, fn-ptr `dynamic`, `TESTS` | Macro-generated declarations not expanded (`gcc -E` never run) |
| **Go** | Supported | **88.9%** (`32/36`) | Pkg-directory multi-file resolution, `NewX()`, receivers, **structural `IMPLEMENTS`** (`(name, arity)`), `TESTS` | `interface{}` / `any` skipped; dynamic interface dispatch uses CHA |
| **Java** | Supported | **85.2%** (`23/27`) | Package/static imports, field/param/return types, arity overload filter, DFS MRO + CHA, `@Test` | `Method.invoke` flagged `dynamic`; Spring DI / reflection unresolved |
| **C++** | **Experimental (`<85%`)** | **83.8%** (`31/37`) | Header/TU + `compile_commands.json` `-I`, `using namespace`, class/template/arity, `TEST`/`TEST_F` | Cross-TU namespace aliases, out-of-line overloads, ADL, SFINAE |

---

## Appendix E: Method-to-Confidence Taxonomy (`src/repolens/graph/enums.py`)

Table 7.5 records every `ResolutionMethod` and its mapped `Confidence` (`enums.py:99-137`). **Code/doc discrepancy:** `enums.py:132` maps `TESTS_BY_NAME` to `Confidence.MEDIUM`, whereas runtime emission in `src/repolens/resolve/native_provider.py:1585` sets `Confidence.LOW` (matching the low-confidence count `81,936` observed in `efficiency_and_scaling.json`).

**TABLE 7.5 (Appendix E).** `ResolutionMethod` $\to$ `Confidence` Mapping and Corpus Counts (`42` Repos, `[calc: efficiency_and_scaling.json]`).

| `ResolutionMethod` | Mapped `Confidence` (`enums.py`) | Runtime Check / Edge Kind | Corpus Emitted Count (Resolved + Ambig + Unres) |
|---|---|---|---|
| `local_binding`, `qualified_name`, `self_this_member`, `constructor` | `high` | Enclosing scope / explicit receiver / `__init__`/`new` | `33,881` + `21,692` + `11,106` + ... (`high`) |
| `import_binding` | `high` | Bound imported symbol (`calls` & `imports`) | `34,594` resolved; `133,249` external/unresolved |
| `tests_by_call` | `high` | Test directly calls SUT function (`TESTS`) | `23,058` |
| `tests_by_import`, `same_header_decl`, `inherited_member`, `same_package`, `structural_method_set`, `external_tool` | `medium` | Heuristic/structural cross-file (`structural_method_set` Go `IMPLEMENTS`) | `36,584` (`tests_by_import`), `12,590` (`same_header_decl`), `72` (`structural_method_set`) |
| `tests_by_name` | `medium` (`enums`) / **`low` (`native_provider.py:1585`)** | Name-similarity test linking (`TESTS`) | `81,936` (emitted `confidence=low`) |
| `global_unique_name`, `naive_name`, `raw_unresolved` | `low` | Fallback single- or multi-candidate name resolution / unresolved | `59,260` resolved + `106,833` ambig (`global_unique_name`), `300,065` (`raw_unresolved`) |

---

## Appendix F: Diagnostic, `UnresolvedReason`, and `DynamicReason` Taxonomies

Implemented in `src/repolens/graph/enums.py:77-97` (`edge_resolutions` `reason_code`), with full 42-repo observed counts from `[calc: symbols_and_complexity.json]`:
- **`UnresolvedReason` (7 codes):** `EXTERNAL_PACKAGE` (`91,768` calls — resolved to an `EXTERNAL` package/library node), `BUILTIN_OR_STDLIB` (`62,430` — known standard-library/builtin symbol), `NO_CANDIDATE` (`155,604` — zero repository symbol matches name/receiver), `MACRO` (`58,993` — preprocessor macro expansion/call-like macro invocation), `PARSE_PARTIAL` (`20,337` — call lies inside/references a file with `ParseStatus.PARTIAL`), `TEMPLATE_OR_GENERIC` (`14,743` — uninstantiated generic/template call), `UNSUPPORTED_CONSTRUCT` (`0` in audited summary; reserved for syntax outside Tier-1 adapter scope).
- **`DynamicReason` (5 codes, `4,164` calls corpus-wide):** `REFLECTION` (`965`), `EVAL_OR_EXEC` (`19`), `DYNAMIC_IMPORT` (`464`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `THIS_REBINDING` (`1,752`).
- **Parse Diagnostics (`ingest` / `adapters`):** `MACRO_NEUTRALISED_REPARSE`, `SYNTAX_ERROR_PARTIAL`, `SKIPPED_BINARY`, `SKIPPED_OVERSIZE`, `ENCODING_REPLACED`.

---

## Appendix G: Edge-View, Degradation, and Maslov–Sneppen Rewiring Parameters

Implemented in `src/repolens/store/views.py` and `src/repolens/store/degrade.py`:
- **Supported `--edge-view` strings:** `native` (primary Phase 2 resolver), `naive_name` (global name-only provider), `pycg` (Python external import view when indexed), `degrade:<drop>:<seed>:<mode>`, and `shuffled:<seed>`.
- **Degradation modes (`degrade_snapshot_edges`, `degrade.py:18-62`):** Creates read-only SQLite helper table `degraded_<out_view>` and SQL `VIEW <out_view>` (`degraded_edges`, noting `SCHEMA.md:312` called it `v_edges_degraded`). Modes: `random` (drops uniform fraction `drop` sorted by `edge.id`), `by_kind` (drops preferentially non-`CONTAINS` resolution kinds), `by_status` (degrades `resolved` $\to$ `unresolved` or removes resolved links). Corpus dropout grid: `drop in {0.10, 0.25, 0.50}` (Phase 2 `T9`: PageRank $\rho$ stays `0.988` at 10% and `0.922` at 50%), planned `E4` grid `{0.0, 0.2, 0.4, 0.6}` across 5 seeds.
- **Degree-preserving Maslov–Sneppen rewiring (`shuffle_edges_in_memory`, `views.py`):** Restricted strictly within identical `EdgeKind` buckets on `RESOLVED` non-`CONTAINS` edges with valid `dst`. Candidate endpoint swaps $(u_1, v_1), (u_2, v_2) \to (u_1, v_2), (u_2, v_1)$ reject any swap violating $u_1 \ne u_2 \land v_1 \ne v_2 \land u_1 \ne v_2 \land v_1 \ne u_2$ (no self-loops, no no-ops after `D-5-07`), preserving exact node out-degree and in-degree distributions (achieving `55%–90%` rewired edges post-fix).

---

## Appendix H: Hyperparameter Grids, Determinism Controls, and Master Seed Registry

Every pseudo-random operation across indexing, feature construction, evaluation, ML CV, and statistical reporting uses fixed explicit seeds (`src/repolens/` and `docs/paper_source/calc/`):

**TABLE 7.6 (Appendix H).** Complete Seed, Determinism Flag, and Hyperparameter Grid Registry.

| Component / Task | File / Function | Exact Seed(s) / Formula | Determinism & Grid Specification |
|---|---|---|---|
| **RQ-A Eval Bootstrap & Rewire** | `eval/metrics.py`, `eval/runner.py`, `views.py` | `20260101` | `10,000` cluster-bootstrap resamples; `shuffled:20260101` |
| **O1/O2 Corpus & Splits + Blind Pool** | `qa/splits.py`, `qa/benchmark.py` | `20260301` | SHA-256 `(seed, lang, name)` tie-break; `(seed, qid)` blind candidate shuffle |
| **Ranker Master Seed (`DEFAULT_SEED`)** | `rank/learners.py:21`, `rank/cv.py:277` | `20260101` (outer fold $f$ uses `seed + f`) | **`lr` grid (4):** `C in {0.01, 0.1, 1.0, 10.0}`, `lbfgs`, `max_iter=1000`, `class_weight="balanced"`, inner `StandardScaler`. **`lgbm_gbdt`/`lgbm_ranker` grid (32):** `num_leaves in {4, 8}`, `min_data_in_leaf in {20, 50}`, `learning_rate in {0.03, 0.1}`, `feature_fraction in {0.7, 1.0}`, `lambda_l2 in {1.0, 10.0}`, `n_estimators=300` (`early_stopping=20`), `num_threads=1`, `deterministic=True`, `force_col_wise=True` |
| **Two-Stage Cluster Bootstrap** | `exp/stats.py:28-29,243` | `20260101` (`H2` interaction uses `20260101 + 17`) | `10,000` paired cluster+within-cluster resamples |
| **Monte Carlo Power Sim (`O25`)** | `exp/stats.py:325` | `20260101` (`sim s` uses `seed + s + 1`) | `120` simulations (`results/phase4/dev/simulate_stats.json`) |
| **Exploratory & Derived Scripts (`D-7-01`, `D-7-02`)** | `docs/paper_source/calc/*.py` | `20260101` | `1,000` Dirichlet MC vectors (`calc_capability_and_pareto.py`); `10,000` corpus bootstrap (`calc_efficiency_and_scaling.py`, `calc_symbols_and_complexity.py`); `2,000` dev bootstrap (`calc_exploratory_summary.py`) |

---

## Appendix I: Complete 42-Repository Corpus Inventory

Table 7.7 lists all 42 pinned repositories across all 7 languages (`[calc: calc_corpus_table.py -> out/corpus_42_table.json]`). Repositories marked `WEAK_ONLY` never enter human QA or `TRAINVAL`/`TEST` pools. Licence `"unverified"` for `nlohmann-json` and `date-fns` reflects exact metadata field entries in `corpus/manifest.yaml`.

**TABLE 7.7 (Appendix I).** All 42 Pinned Corpus Repositories Sorted by Language and Repository Name (`LOC_code` Sum = `2,596,622`).

| Repo | Lang | $\text{LOC}_{\text{code}}$ | `eval_role` | `ml_split` (Fold) | Clean Parse | Licence | Commit (`[:10]`) |
|---|---|---|---|---|---|---|---|
| `cjson` | c | 17,237 | heldout | `WEAK_ONLY` (-) | 0.7636 | MIT | `6d9f2443ab` |
| `jansson` | c | 19,709 | dev | `TRAINVAL` (1) | 0.6863 | MIT | `02f54e2701` |
| `libuv` | c | 97,717 | heldout | `TEST` (-) | 0.8010 | MIT | `38a2ba8008` |
| `llhttp` | c | 13,013 | dev | `TRAINVAL` (0) | 0.9130 | MIT | `2c4ac104bc` |
| `sds` | c | 1,833 | heldout | `WEAK_ONLY` (-) | 0.7500 | BSD-2-Clause | `5347739b15` |
| `doctest` | cpp | 38,622 | dev | `TRAINVAL` (3) | 0.4254 | MIT | `d44d4f6e66` |
| `fmt` | cpp | 62,110 | heldout | `TRAINVAL` (4) | 0.5783 | MIT | `7914b746bb` |
| `nlohmann-json` | cpp | 281,996 | heldout | `WEAK_ONLY` (-) | 0.6345 | unverified | `322063822f` |
| `spdlog` | cpp | 27,863 | heldout | `TEST` (-) | 0.1899 | MIT | `71ab85cdcd` |
| `yaml-cpp` | cpp | 104,418 | dev | `TRAINVAL` (2) | 0.6961 | MIT | `ea41c141de` |
| `chi` | go | 10,968 | dev | `TRAINVAL` (1) | 1.0000 | MIT | `c64ed7d663` |
| `cobra` | go | 15,045 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `adbc881390` |
| `gin` | go | 22,203 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `eb4d4b52e5` |
| `testify` | go | 21,184 | heldout | `TRAINVAL` (0) | 1.0000 | MIT | `87a7b9d576` |
| `viper` | go | 6,603 | dev | `TRAINVAL` (2) | 1.0000 | MIT | `528f7416c4` |
| `zap` | go | 17,856 | heldout | `TRAINVAL` (3) | 1.0000 | MIT | `4892335e05` |
| `gson` | java | 45,577 | heldout | `TRAINVAL` (4) | 1.0000 | Apache-2.0 | `33f760fa9e` |
| `javapoet` | java | 11,217 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `b9017a9503` |
| `moshi` | java | 28,114 | heldout | `TRAINVAL` (2) | 1.0000 | Apache-2.0 | `aa414fc545` |
| `picocli` | java | 479,622 | dev | `WEAK_ONLY` (-) | 0.9954 | Apache-2.0 | `10509c0af8` |
| `retrofit` | java | 139,238 | dev | `TRAINVAL` (0) | 1.0000 | Apache-2.0 | `6687f771fb` |
| `spark` | java | 12,554 | heldout | `TRAINVAL` (1) | 1.0000 | Apache-2.0 | `1973e402f5` |
| `axios` | javascript | 71,548 | heldout | `TEST` (-) | 1.0000 | MIT | `1ac7a189c4` |
| `chalk` | javascript | 1,267 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `72110019e1` |
| `commander` | javascript | 19,630 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `a5a7dc084d` |
| `express` | javascript | 20,666 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `43fca52d28` |
| `koa` | javascript | 10,722 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `2862e789fc` |
| `sinon` | javascript | 38,360 | dev | `TRAINVAL` (0) | 1.0000 | BSD-3-Clause | `c7b9529e6b` |
| `yargs` | javascript | 25,808 | dev | `TRAINVAL` (4) | 1.0000 | MIT | `86424913ad` |
| `attrs` | python | 23,837 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `024bf01402` |
| `click` | python | 31,003 | dev | `TRAINVAL` (1) | 1.0000 | BSD-3-Clause | `08b803cf32` |
| `fastapi` | python | 285,410 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `0ff563d328` |
| `httpx` | python | 27,737 | heldout | `TRAINVAL` (2) | 1.0000 | BSD-3-Clause | `e347fb5e93` |
| `pytest-dev` | python | 7,792 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `38e558f33f` |
| `rich` | python | 60,115 | heldout | `TEST` (-) | 1.0000 | MIT | `3a109ccdff` |
| `typer` | python | 38,333 | heldout | `TEST` (-) | 1.0000 | MIT | `ee53314c1a` |
| `date-fns` | typescript | 150,446 | dev | `WEAK_ONLY` (-) | 0.9972 | unverified | `a9739fb3e5` |
| `hono` | typescript | 84,355 | dev | `TRAINVAL` (4) | 0.9824 | MIT | `717dc17cb8` |
| `immer` | typescript | 49,441 | heldout | `TRAINVAL` (1) | 0.9836 | MIT | `b80ac34777` |
| `ky` | typescript | 34,439 | heldout | `TEST` (-) | 1.0000 | MIT | `3541888878` |
| `zod` | typescript | 129,574 | heldout | `WEAK_ONLY` (-) | 0.9924 | MIT | `9758cb66f4` |
| `zustand` | typescript | 11,440 | dev | `TRAINVAL` (0) | 0.9038 | MIT | `e76346b36c` |

---

## Appendix J: Human Annotation Protocol Summary (`docs/BENCHMARK_GUIDELINES.md`)

1. **Human-only authorship:** Queries (`bench/questions/<repo>.yaml`, min length `8` chars, validated by `validate_questions`) span `exact_symbol`, `behaviour_how`, `control_flow`, `dependency`, `error_path`, `test_coverage`; zero LLM generation or pasted line/ID spoilers allowed.
2. **Blind pooling (`qa pool`):** Union of top-10 candidates per query across `B1`–`B5`, hashed and deterministically shuffled (`seed=20260301`) with `system_ranks`, scores, and resolution internals stripped into `provenance.private.json`.
3. **Rubric `{0, 1, 2}`:** `2 = Direct Evidence / Primary Target`, `1 = Supporting / Contextual`, `0 = Irrelevant`. Graded offline in `label_pack.html`.
4. **Agreement & Refusal Gates:** Overlapping subsets compute Cohen's $\kappa$ and quadratic weighted $\kappa_w$ (`Eq. (34)`); `exp/guards.py` blocks `--stage final` unless `bench/FROZEN.lock` exists, `bench/labels/final.jsonl` passes `verify_qrels`, inter-rater agreement meets $\ge 0.60$, `ANALYSIS_PLAN.md` `SIGNED:` digest matches SHA-256, and git working tree is clean (`preconditions_status.json`).

---

## Appendix K: Decisions Log Summary and Corrections Timeline

All architecture, experimental, and audit-remediation choices are tracked chronologically in `docs/DECISIONS.md`:
- **Phase 1 (`D-1-01`–`D-1-08`):** Offline/no-LLM core guarantee (`ADR-001`), exclusion of `dst`/status from `id_edge` (`ADR-002`), byte-span + `content_hash` `SourceReader` (`ADR-003`), non-null module `src` (`ADR-004`), Python enrichment alignment (`ADR-006`), path-invariant `graph_hash` (`ADR-007`), subprocess isolation (`ADR-008`).
- **Phase 2 (`D-2-01`–`D-2-15`):** Default docstrings/signatures, macro-neutralized C/C++ space-preserving retry (`D-2-02`), `coverage_code` vs `coverage_all` (`D-2-03`), `AUTO_PARALLEL_MIN_FILES=300` (`D-2-06`).
- **Phase 3 (`D-3-01`–`D-3-06`):** Benchmark selection fallback notes (`D-3-01`), SWE-bench screening (`D-3-05`), `intfloat/e5-small-v2` selection on 484 proxy queries (`D-3-06`).
- **Phase 4 (`D-4-01`–`D-4-05`):** Initial `O2` `fmt` amendment (`D-4-01`), E5 query/passage prefix fix (`:e5v2` cache bump, `D-4-02`), zero-pickle JSON model serialization & nested CV early-stop design (`D-4-04`).
- **Phase 5 Audit Remediation Timeline (`D-5-01`–`D-5-15`, resolving `OD-1`–`OD-4`):**
  1. **`O16` / `D-5-01` (Lexical Purity):** Restored `L6` to pure-lexical `query_token_coverage`, isolated `x_L` from all graph imports (`features/lexical.py`), and moved Aider `file_ppr` outside the 41 frozen features (`X8`).
  2. **`D-5-07` & `O25` / `D-5-14` (`shuffle_edges_in_memory` Bug Fix):** Replaced always-true `v1 in (u2, v1)` predicate that caused zero actual swaps in Maslov–Sneppen rewiring; rebuilt all 22 `TRAINVAL` `shuffled:20260101` feature matrices cleanly (`tests/unit/test_views_v3.py` enforces `rewired_count > 0`).
  3. **`D-5-08`–`D-5-11`:** Fixed PyCG LaTeX macro extraction (`0.929 / 0.786 / 0.750`), lazy `[rank]` imports for zero-extra CLI execution, `weighted_kappa` key in `guards.py`, and Windows drive-relative path rejection (`C:...` -> `403`).
  4. **`O23` / `D-5-12` (Schema `1.0.1` $\to$ `1.0.2` Restoration):** Eliminated misplaced BM25/complexity/path leakage, isolated `x_G` (`G1`–`G14`) in `graph_features.py`, locked schema hash `81860d5e8db45b9e`, and regenerated all 22 `TRAINVAL` feature caches.
  5. **`O24` / `D-5-13` (`fmt` $\to$ `spdlog` Exemption):** Indexed all 8 `TEST` DBs, moved macro-tuned `fmt` to `TRAINVAL` fold 4, retained `spdlog` (`clean_parse_rate=0.1899`) under explicit `clean_parse_exceptions` in `bench/splits.json`.
  6. **`O26` / `D-5-15` (C++ `experimental` Classification):** Expanded Go (`36`), C (`34`), C++ (`37`) fixtures and graded C++ `83.8%` as `experimental`.
- **Phase 7 Comparative Technical Report (`D-7-01`–`D-7-03`):** Strictly `eval_role=dev` post-hoc comparative metrics (`D-7-01`), CCI sensitivity across 1,000 Dirichlet weights (`D-7-02`), and documented code-over-doc fidelity + `NOT-RUN` policy (`D-7-03`).

---

## Appendix L: Technical Glossary

- **`A5 Pool`:** Multi-channel deterministic candidate pool (`<= 300`) fusing `B2` (top-100), `B0` (top-100), `B5` (top-50), and up to 2-hop undirected typed neighbors (`O11`, `pool.py`).
- **`B0`–`B5`:** Unsupervised offline retrievers (`exact_match`, `flat_bm25`, `bm25f`, `bm25f_1hop`, `bm25f_ppr`, `aider_file_ppr`, `e5-small-v2`).
- **`B6` / `B7` / `B8`:** Supervised LTR systems (`L+C+R`, `L+C+R+G`, `L+C+R+G+D`). Exploratory `B6f`/`B7f` append `file_ppr` (`X8`).
- **`C1` / `C1b` / `C2`:** Structural placebo (5-seed `x_G` permutation within-query / across-pool) and pooling (`bm25only`) controls (`E2`, `E6`).
- **`CCI(t)`:** Normalized Capability Coverage Index over `D1`–`D9` (`Eq. (45)`), explicitly descriptive.
- **`O17` / `O18` (`E8`):** Byte-deterministic templated evidence bundles and their 150-bundle human factual validity audit protocol.
- **`O16` / `O23`:** Feature purity & `v1.0.2` (`81860d5e8db45b9e`) physical structural isolation guarantees.
- **`Tier 0 / Tier 1 / Tier 2`:** Progressive file metadata, Tree-sitter AST, and multi-method resolution capabilities.

---

## Appendix M: Comparative Study Tool Inventory (`eval/tools/` & External Platforms)

**TABLE 7.8 (Appendix M).** Full Inventory of Benchmarked and Reviewed Offline Tools (`[src: T10_tool_availability.csv]`, `THIRD_PARTY.md`, `D-7-03`).

| Tool Name | Version | Licence | Install / Execution Method | Benchmark Configuration Used | Language & Run Status |
|---|---|---|---|---|---|
| **`RepoLens`** | `0.1.0` | Project | Local editable `.venv` (Python `3.13.3`) | `IndexConfig(providers=("native","naive_name"), jobs="auto")` | All 7 langs (`42/42` ran cleanly) |
| **`ripgrep`** (`rg`) | `16.0.0` (`669cb4c755`) | MIT / Unlicense | WinGet binary (`rg.EXE`) | Fixed file list via temp target/args, regex def patterns | All 7 langs (`42/42` ran cleanly) |
| **`Universal Ctags`** | `6.1.0` (`v6.1.0`) | GPL-2.0 | WinGet binary (`ctags.EXE`) | `--fields=+KnS --output-format=json -L <filelist>` | All 7 langs (`42/42` ran cleanly) |
| **`tree-sitter` tags** | `0.25.2` | MIT | Bundled Python bindings subprocess | Bundled `.scm` tag extraction over `collect_repolens_file_list` | All 7 langs (`42/42` ran cleanly) |
| **`Python ast` oracle** | Python stdlib `3.13.3` | PSF | Subprocess `ast.parse` walker | Exact `FunctionDef`, `AsyncFunctionDef`, `ClassDef` | Python only (`7/7` corpus, `2/2` dev) |
| **`lizard`** | `1.26.1` | MIT | `.venv` Python CLI subprocess | Default CCN rules over exact filtered file list | All 7 langs (`42/42` ran cleanly) |
| **`radon`** | `6.0.1` | MIT | `.venv` Python CLI subprocess | `radon cc -j` over filtered `.py` file list | Python only (`7/7` corpus, `2/2` dev) |
| **`aider_style`** | `networkx 3.7` | Apache-2.0 (`ts` MIT) | Reimplemented file reference-graph + `nx` PPR | Undirected cross-file ref graph from `ts` tags + definitions, $\alpha=0.85$ | All 7 langs (`42/42` ran; `aider-chat` CLI `NOT-RUN`) |
| **`PyCG`** | `0.0.8` | Apache-2.0 | Isolated `.eval_venvs/pycg` venv | Default interprocedural entry over filtered `.py` files | Micro suite + **`2/7` Python** (`pytest-dev`, `httpx`; crashed/timeout on 5/7) |
| **`SCIP` indexers** | Various | Apache-2.0 | Not installed | Compiler-env `scip-{python,ts,java,go,clang}` | **`NOT-RUN`** (external compiler toolchains unavailable) |
| **`CodeQL` CLI** | External | GitHub CodeQL Terms | Not installed | Excluded per Rule `0.3` licence restrictions | **`NOT-RUN`** (restrictive third-party benchmark licence) |
| **`Joern` / `Semgrep` / `OpenGrok`** | External | Apache / LGPL / CDDL | Not installed | Heavy JVM / external engines outside offline benchmark env | **`NOT-RUN`** |
| **`Understand` / `Sourcetrail`** | External | Commercial / GPL (archived) | Not installed | Proprietary GUI/CLI (`Understand`); discontinued (`Sourcetrail`) | **`NOT-RUN`** |
| **`McCabe` standalone / `aider-chat`** | External | Commercial / Apache-2.0 | Not installed | Redundant / requires external LLM API | **`NOT-RUN`** |

---

## Appendix N: Evidence Audit Trail for Comparison Matrix Cells (`D1`–`D9`)

Every score `●` (`1.0`), `◐` (`0.5`), or `○` (`0.0`) in Table 5.2 reflects either direct verified execution (`Section 5.4–5.5`) or documented tool manuals cited in Section 2 (`Part 2`):
- **Measured Tools:** `RepoLens Full/P1` (`src/repolens/` code & 42-repo outputs), `ripgrep` (stateless NFA scanner; `D1–D3=0`, `D4=0.5` line span, `D9=1.0`), `Universal Ctags` & `tree-sitter tags` (`D1=0.5` flat tags, `D2–D3=0`, `D7=0` in full batch wrappers), `lizard` & `radon` (`D1–D3=0`, `D4=0.5` function metrics, `D6=0.5` polyglot `lizard` vs `0.0` Python-only `radon`), `aider_style` (`D1–D4=0.5` file graph PPR + snippet), `PyCG` (`D1–D2=0.5` Python call graph, `D6=0` crashes `5/7` Python repos).
- **Documented `NOT-RUN` Tools:** `CodeQL` (`D1–D2=1.0` relational AST/dataflow DB, `D3=0`, `D8=1.0` QL, `D9=0` source-available/benchmark restricted), `SCIP` (`D1=0.5`, `D2=1.0` compiler symbols, `D7=0.5`), `Joern` (`D1=1.0` CPG, `D2=0.5`, `D8=1.0`), `Semgrep` (`D1–D2=0.5`, `D8=1.0`), `OpenGrok/Zoekt` (`D1=0.5`, `D3=0.5` search scoring, `D7=0.5`), `Understand` (`D1–D2=1.0`, `D9=0` commercial), `Sourcetrail` (`D1=1.0`, `D2=0.5`, `D9=0.5` archived).

---

## Appendix O: Deterministic Calculation & Exploratory Scripts Index

All quantitative derived analyses, bootstrap intervals, scaling regressions, Pareto sets, and plots in Sections 5–7 are generated reproducibly by committed Python scripts under `docs/paper_source/calc/`, verified via double-run SHA-256 identity checks (`D-7-01`, `D-7-02`):

**TABLE 7.9 (Appendix O).** Calculation Scripts, Deterministic Seeds, Inputs, and Verified SHA-256 Output Artifacts.

| Script (`docs/paper_source/calc/`) | Seed | Primary Inputs Read | Output JSON / Figures | SHA-256 Repeat Match |
|---|---|---|---|---|
| `run_exploratory_dev.py` (`EXPLORATORY`) | `20260101` | `16` `eval_role=dev` cloned repos + local binaries/DBs | `raw/exploratory_dev_study.json` (142,215 B) | Deterministic read-only run |
| `calc_corpus_table.py` | — | `corpus/manifest.yaml`, `bench/splits.json`, `corpus_stats.csv`, `eval_calls_final.json` | `out/corpus_42_table.json` | Verified Identical (`57625D10...`) |
| `calc_efficiency_and_scaling.py` | `20260101` | `eval_efficiency_final.json`, `eval_incremental.json`, `f1_jobs_scaling.csv`, `eval_retrieval_efficiency.json`, `feature_views_summary.json`, `task0_audit.json` | `out/efficiency_and_scaling.json` | Verified Identical (`A55169BE...`) |
| `calc_symbols_and_complexity.py` | `20260101` | `eval_symbols_final.json`, `eval_complexity_final.json`, `eval_calls_final.json`, `eval_imports_final.json`, `eval_tests_final.json`, `eval_pycg_micro.json`, `eval_robustness_final.json` | `out/symbols_and_complexity.json` | Verified Identical (`FCC270DE...`) |
| `calc_capability_and_pareto.py` | `20260101` | `efficiency_and_scaling.json`, `symbols_and_complexity.json`, `exploratory_dev_study.json` + Phase 2 JSONs | `out/capability_and_pareto.json` + Figs `F_C1`–`F_C7` (`.png/.pdf`) | Verified Identical (`81D6320E...`) |
| `calc_exploratory_summary.py` (`EXPLORATORY`) | `20260101` | `raw/exploratory_dev_study.json` | `out/exploratory_dev_summary.json` + Figs `F_C8`, `F_C9` (`.png`) | Verified Identical (`7529A0DF...`) |

---

# 8. Consolidated IEEE Reference List (With Verification Status)

Per Section 0.5, **no author lists, venues, years, DOIs, or page numbers have been fabricated** beyond entries verified directly in `paper/refs.bib`, `paper/REFS_TODO.md`, `pyproject.toml`, and workspace `docs/`/`results/`. Every external reference carries a mandatory `TODO-VERIFY` column for bibliographic completion prior to submission.

| # | BibTeX / Tag Key | Short Citation / Title (Verified in Workspace) | Role in Manuscript | `TODO-VERIFY` Status & Fields to Verify |
|---|---|---|---|---|
| `[1]` | `treesitter` | *Tree-sitter: An incremental parsing system for programming tools* (`tree-sitter 0.25.2`, MIT) | Sections 2.2, 3.4, 5 | **`TODO-VERIFY`**: Confirm canonical author/maintainer (Max Brunsfeld / Tree-sitter team), release year, URL |
| `[2]` | `ctags` | *Universal Ctags* (`v6.1.0`, GPL-2.0) | Sections 2.2, 5 | **`TODO-VERIFY`**: Confirm maintainers citation, release year, repository URL |
| `[3]` | `ripgrep` | *ripgrep (`rg`)* (`16.0.0`, rev `669cb4c755`, MIT / Unlicense) | Sections 2.1, 5, 6.3 | **`TODO-VERIFY`**: Confirm Andrew Gallant citation, year, repository URL |
| `[4]` | `lizard` | *Lizard: Cyclomatic complexity analyzer* (`1.26.1`, MIT) | Sections 2.7, 5 | **`TODO-VERIFY`**: Confirm Terry Yin citation, year, repository URL |
| `[5]` | `radon` | *Radon: Python code metrics* (`6.0.1`, MIT) | Sections 2.7, 5 | **`TODO-VERIFY`**: Confirm Michele Lacchia citation, year, repository URL |
| `[6]` | `pycg` | *PyCG: Practical Call Graph Generation in Python* (`pycg 0.0.8`, Apache-2.0) | Sections 2.4, 5 | **`TODO-VERIFY`**: Confirm Vitalis Salis et al., ICSE year, venue pages, DOI |
| `[7]` | `aider` | *Aider Repository Map* (analogue reimplemented with `networkx 3.7`) | Sections 2.3, 3.10, 5 | **`TODO-VERIFY`**: Confirm Paul Gauthier / Aider docs URL and access date |
| `[8]` | `e5small` | *`intfloat/e5-small-v2` text embeddings* (`33.4M`, MIT, HuggingFace SHA `ffb93f3b...`) | Sections 2.8, 3.10, 4.4, 6 | **`TODO-VERIFY`**: Confirm Liang Wang et al. citation, year, HF model card/arXiv |
| `[9]` | `lightgbm` | *LightGBM: A Highly Efficient Gradient Boosting Decision Tree* (`lightgbm >= 4.5.0`, `4.7.0` measured, MIT) | Sections 2.10, 3.13 | **`TODO-VERIFY`**: Confirm Guolin Ke et al., NeurIPS 2017 pages & venue |
| `[10]` | `scikitlearn` | *Scikit-learn: Machine Learning in Python* (`scikit-learn >= 1.5.0`, `1.9.1` measured, BSD-3-Clause) | Sections 2.10, 3.13 | **`TODO-VERIFY`**: Confirm Pedregosa et al., JMLR 2011 volume/pages |
| `[11]` | `swebench` | *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* | Sections 2.11, 3.16, 4.3, 6.1 | **`TODO-VERIFY`**: Confirm Jimenez et al., ICLR 2024 authors & arXiv/OpenReview |
| `[12]` | `bm25` | *The Probabilistic Relevance Framework: BM25 and Beyond* (plus BM25F formulation) | Sections 2.10, 3.10 | **`TODO-VERIFY`**: Confirm Robertson & Zaragoza, FnTIR 2009 volume/pages (+ Robertson et al. BM25F CIKM 2004) |
| `[13]` | `pagerank` | *The PageRank Citation Ranking: Bringing Order to the Web* | Sections 2.3, 3.10, 3.12 | **`TODO-VERIFY`**: Confirm Page, Brin, Motwani, Winograd, Stanford InfoLab 1999 TR |
| `[14]` | `holm1979` | *A Simple Sequentially Rejective Multiple Test Procedure* | Sections 4.2, 6.1 | **`TODO-VERIFY`**: Confirm Sture Holm, Scand. J. Statist. 1979 volume/pages |
| `[15]` | `wilson1927` | *Probable Inference, the Law of Succession, and Statistical Inference* | Sections 4.2, 6.2 | **`TODO-VERIFY`**: Confirm Edwin B. Wilson, JASA 1927 volume/pages |
| `[16]` | `todo-grep` | POSIX / GNU `grep` pattern scanner | Section 2.1 | **`TODO-VERIFY`**: Verify canonical GNU `grep` / IEEE POSIX reference |
| `[17]` | `todo-opengrok` | `OpenGrok` source code search and cross-reference engine | Sections 2.1, 5 | **`TODO-VERIFY`**: Verify upstream project documentation, maintainer, licence (CDDL), URL |
| `[18]` | `todo-zoekt` | `Zoekt` fast trigram-based code search engine | Sections 2.1, 5 | **`TODO-VERIFY`**: Verify Han-Wen Nienhuys / Sourcegraph Zoekt repo URL & docs |
| `[19]` | `todo-scip` | `SCIP` Code Intelligence Protocol & language indexers (`scip-*`) | Sections 2.2, 5 | **`TODO-VERIFY`**: Verify Sourcegraph SCIP specification, repo URL, licence |
| `[20]` | `todo-sourcegraph` | `Sourcegraph` code search & navigation | Section 2.2 | **`TODO-VERIFY`**: Verify canonical documentation / engineering citation |
| `[21]` | `todo-jarvis` | `Jarvis` demand-driven Python call graph generator | Section 2.4 | **`TODO-VERIFY`**: Verify authors, ICSE/venue year, pages, DOI |
| `[22]` | `todo-codeql` | GitHub `CodeQL` semantic code analysis engine | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify GitHub CodeQL documentation, De Moor et al. Semmle papers, licence URL |
| `[23]` | `todo-joern` | `Joern` Code Property Graph (CPG) analysis platform | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify Yamaguchi et al. IEEE S&P 2014 CPG paper & Joern URL |
| `[24]` | `todo-semgrep` | `Semgrep` static syntactic/semantic pattern engine | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify Semgrep docs, repo URL, LGPL licence |
| `[25]` | `todo-understand` | SciTools `Understand` IDE & static metrics browser | Sections 2.6, 5 | **`TODO-VERIFY`**: Verify SciTools vendor documentation & version |
| `[26]` | `todo-sourcetrail` | `Sourcetrail` cross-platform source explorer | Sections 2.6, 5 | **`TODO-VERIFY`**: Verify Coati Software / Sourcetrail repo & archive note |
| `[27]` | `todo-mccabe` | McCabe cyclomatic complexity measure | Sections 2.7, 3.7 | **`TODO-VERIFY`**: Verify Thomas J. McCabe, IEEE TSE 1976 citation |
| `[28]` | `todo-copilot` | GitHub `Copilot` coding assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Chen et al. Codex / Copilot official citation |
| `[29]` | `todo-cursor` | `Cursor` AI-native code editor (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify official Cursor product/documentation reference |
| `[30]` | `todo-continue` | `Continue` open-source IDE assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Continue repository URL & Apache-2.0 metadata |
| `[31]` | `todo-cody` | Sourcegraph `Cody` retrieval-augmented assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Sourcegraph Cody architecture docs |
| `[32]` | `todo-locagent` | `LocAgent` graph-guided agent localization system | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[33]` | `todo-spider` | `SpIDER` code retrieval/ranking system | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[34]` | `todo-coret` | `CoRet` code retrieval framework | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[35]` | `todo-llmirq` | `LLmiRQ` code query/ranking framework | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[36]` | `todo-repograph` | `RepoGraph` repository graph construction/localization | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[37]` | `todo-codexgraph` | `CodexGraph` graph database + LLM interface | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[38]` | `todo-draco` | `DraCo` dataflow-guided repository completion | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[39]` | `todo-graphcoder` | `GraphCoder` graph-augmented code completion | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[40]` | `todo-repocoder` | `RepoCoder` iterative repository retrieval & generation | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify Zhang et al., EMNLP year, arXiv |
| `[41]` | `todo-bluir` | `BLUiR` structured bug localization (`Saha et al.`) + `Ye et al.` + `Shao & Smith` + `Bench4BL` | Section 2.10 | **`TODO-VERIFY`**: Not in workspace sources — verify Saha et al. ASE, Ye et al. FSE, Shao & Smith, Lee et al. Bench4BL |
| `[42]` | `todo-csn-cosqa` | `CodeSearchNet` & `CoSQA` snippet retrieval benchmarks | Section 2.11 | **`TODO-VERIFY`**: Verify Husain et al. (CodeSearchNet) and Huang et al. (CoSQA) venues/DOIs |
| `[43]` | `todo-c3-maslov` | C3 Superclass Linearization (`Barrett et al.`) & Maslov–Sneppen Degree-Preserving Rewiring | Sections 3.6, 3.8 | **`TODO-VERIFY`**: Verify Barrett et al. OOPSLA 1996 (C3) & Maslov–Sneppen Science 2002 citations |
| `[44]` | `todo-tarjan-porter` | Tarjan SCC algorithm & Porter Stemmer & Bland–Altman & Weighted Kappa | Sections 3.10, 3.15, 3.16, 4.1 | **`TODO-VERIFY`**: Verify Tarjan SICOMP 1972, Porter 1980, Bland & Altman Lancet 1986, Cohen Psychol. Bull. 1968 |
| `[45]` | `todo-minilm-bge` | `all-MiniLM-L6-v2` (Apache-2.0) & `BAAI/bge-small-en-v1.5` (MIT) dense screen candidates | Section 3.10 | **`TODO-VERIFY`**: Confirm Wang et al. MiniLM & Xiao et al. BGE model/paper citations |

---

# 9. Automated Self-Audit Report

Generated deterministically by `docs/paper_source/assemble_and_audit.py`.

1. **Word Counts by Source Component (`target 35,000–50,000`):**
   - Total assembled words prior to Section 9: **`36918`** words.
   - `part_01_front_matter.md`: `2182` words
   - `part_02_background_related_work.md`: `3430` words
   - `part_03a_methods_pipeline_graph_resolve.md`: `4168` words
   - `part_03b_methods_retrieve_rank_evidence_bench.md`: `5549` words
   - `part_04_evaluation_methodology.md`: `3310` words
   - `part_05_comparative_study.md`: `8855` words
   - `part_06_rqb_application_discussion.md`: `3152` words
   - `part_07_appendices.md`: `4918` words
   - `REFERENCES.md` (Section 8): `1346` words.
2. **Structural Element Counts:**
   - Numbered equations (`\tag{1}`–`\tag{45}`): **`45`** (`sequential=True`).
   - Numbered algorithms: **`6`** (`Algorithm 1`–`Algorithm 6`).
   - Numbered tables (`**TABLE ...`): **`36`**.
   - Numbered figures (`*Fig. ...`, all files verified present on disk: `True`): **`9`** (`Fig. 1`–`Fig. 9`, plus `F-B1`–`F-B7` planned).
   - IEEE Bibliography entries (`[1]`–`[45]`): **`45`**.
3. **Number Provenance Audit (`NUMBERS_INDEX.csv` & `check_numbers.py`):**
   - Tracked entries: **`111`** (`MEASURED=33`, `DERIVED=52`, `EXPLORATORY=12`, `SYNTHETIC=7`, `PENDING=7`).
4. **Forbidden-Word Scan (Rule 0.6):**
   - Prose occurrences outside inline code/fenced pseudocode: **`0`** (target: `0`).
   - Literal code-identifier / filename occurrences noted: `0`.
5. **Equation Symbol Coverage vs. Appendix A:**
   - Core mathematical symbol families verified in Appendix A Table 7.1: **`26 / 26`** (`missing=[]`).
6. **Bibliography & Pending Audit:**
   - `[TODO-VERIFY]` markers in Section 8 & manuscript: **`82`** (all 45 entries explicitly marked for pre-submission verification; zero fabricated DOIs/venues).
   - `[PENDING` markers across Section 6 & Table templates (`T-B1`–`T-B15`, `E8`, `E9`, call gold): **`53`**.
7. **Exploratory / Post-Hoc Additions (`D-7-01`, `D-7-02`):**
   1. `exploratory_dev_study.json` & `exploratory_dev_summary.json` (`D-7-01`, 16 `eval_role=dev` repos): pairwise symbol Jaccard/precision/recall + raw `ctags` kind breakdown (Section 5.4a, Table 5.5, Fig. 3); per-language dev output volume (Section 5.4b, Table 5.6); `native` vs. `naive_name` & `PyCG` call-edge confusion matrices (Section 5.4c, Table 5.7); static file-PPR and query-level `B4` vs. Aider `B4a` rank agreement over `632` dev queries (Section 5.4d, Table 5.8); complexity Bland–Altman bias & LoAs (Section 5.4e, Table 5.9, Fig. 4); 6-stage pipeline Amdahl shares (Section 5.5, Fig. 7).
   2. `capability_and_pareto.json` (`D-7-02`): Descriptive Capability Coverage Index `CCI(t)` across 9 dimensions (`D1`–`D9`) with 1,000-sample Dirichlet sensitivity check (Section 5.2, Table 5.2, Fig. 1) and cost-vs-capability / agreement Pareto frontier plots (Section 5.5, Fig. 9).
   3. `X8` (`B6f` / `B7f` with `file_ppr`) pre-registered as exploratory outside confirmatory Holm family (Section 3.12, Section 6.1 `T-B13`).
8. **Freeze & `TEST`-Isolation Integrity:**
   - Verified frozen corpus/schema/splits/results ledger (`481` baseline files): **`ALL_MATCH`** (`changed=0`).
   - `bench/test_access.log`: size = **`164` bytes**, SHA-256 = **`5E20F66225024E6603DD78C0EA56ACFDF384A3DC10AC04008793720D4B72A466`** (unchanged before and after).

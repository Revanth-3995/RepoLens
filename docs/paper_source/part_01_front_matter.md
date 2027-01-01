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
- [7. Appendices](#7-appendices)
- [8. Self-Audit Summary](#8-self-audit-summary)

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

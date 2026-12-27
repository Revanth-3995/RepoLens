# 1. Framing, Abstract, Contributions, and Research Questions

## 1.1 Title Options and IEEE Keywords

- **Title Option A (Comparative Systems & Verifiable Comprehension):**
  *RepoLens: Deterministic Offline Polyglot Code-Graph Construction, Capability-Normalised Comparison, and Evidence-Grounded Code Comprehension*
- **Title Option B (Empirical Software Engineering Focus):**
  *What Static Code Graphs Buy Offline: An Empirical Comparison of RepoLens Against Lexical, Tag, Metrics, and Call-Graph Tools Across 42 Repositories*
- **Title Option C (Retrieval, Provenance, and Learning-Application Focus):**
  *Typed Code Knowledge Graphs Without Execution or Language Models: Architecture, Comparative Efficiency, Pre-Registered Retrieval Evaluation, and Deterministic Comprehension Tooling*

**IEEE Keywords:**
Static program analysis, code comprehension, knowledge graphs, tree-sitter parsing, polyglot dependency resolution, cyclomatic complexity, information retrieval, learning to rank, software engineering education, reproducibility, empirical software engineering.

---

## 1.2 Abstract

Developers, security auditors, and students routinely need to understand unfamiliar or machine-generated codebases under constraints where cloud large language models (LLMs), network access, or full build environments are unavailable or disallowed. Existing offline tools split across narrow capabilities: lexical scanners (`ripgrep`) and syntactic taggers (`Universal Ctags`, `tree-sitter` tags) locate symbols rapidly without resolving cross-file edges or computing complexity; metrics tools (`lizard`, `radon`) omit persistent dependency graphs; and inter-procedural call-graph generators (`PyCG`) target single languages with high runtime cost and frequent failures on modern packages.

We present **RepoLens**, an offline, non-executing, deterministic static analysis, retrieval, and comprehension platform that compiles polyglot repositories (Python, JavaScript, TypeScript, Java, Go, C, and C++, plus Tier-0 inventory for arbitrary text files) into a content-addressed SQLite knowledge graph (`graph_hash` invariant across operating systems, worker counts, and incremental cache histories). Across 42 pinned open-source repositories totaling 3,274,156 LOC (2,596,622 code LOC) `[src: results/phase2/raw/eval_efficiency_final.json]`, RepoLens indexes codebases in a median wall time of 2,291.2 ms (IQR 13,113.3 ms; 7.60 KLOC/s; 83.4 MB median peak RSS; 402.6 KB/KLOC disk) `[calc: efficiency_and_scaling.json]`. It achieves 100.0% recall against the Python standard-library `ast` definition oracle (18,181/18,181), Jaccard 0.865 against `tree-sitter` tags and 0.633 against `Universal Ctags`, and 90.9% exact cyclomatic complexity agreement ($\rho_S = 0.880$) with `lizard` across 75,917 matched functions `[calc: symbols_and_complexity.json]`. Although 19.4$\times$ slower to index than `Universal Ctags` and 54.4$\times$ slower than `ripgrep`, RepoLens breaks even against repeated `ripgrep` scans at 14.1 queries (`BM25F` 0.216 ms median latency) while delivering status-labeled typed edges, `O17` evidence bundles, and a deterministic local learning/review workspace (69 static rules, 12 predict-then-reveal quiz generators, AST line/function explainers). Pre-registered learned retrieval (`RQ-B`, 41 features `v1.0.2`, 22 `TRAINVAL` / 8 `TEST` repos), held-out corpus call precision, `E8` bundle audits, and human usability trials remain **[PENDING: human annotations and evaluation]**.

---

## 1.3 Motivation and Problem Context

Engineers, code reviewers, and computer science students—particularly undergraduates and early-career engineers preparing for technical placements or onboarding onto unfamiliar repositories and AI-synthesized code—face four recurring questions when inspecting a codebase they did not author:
1. *Where are functions, classes, and module boundaries defined, and how do files depend on one another?*
2. *Which callers, callees, class hierarchies, imports, and tests connect to a target symbol?*
3. *How complex, tightly coupled, or risky are the core components—and where can static analysis not be certain?*
4. *Which exact source bytes justify a search result, architectural diagram, or code explanation?*

Two prevailing tool paradigms leave a wide practical gap:
- **Cloud or generative AI assistants** upload proprietary or student-assignment code off-machine (violating privacy, enterprise air-gapping, or academic-integrity policies), vary non-deterministically across prompts, and present plausible-sounding conjectures without distinguishing observed syntax from unverified inference.
- **Compiler-coupled static platforms and language-server indexers** attain high semantic fidelity only when a complete build toolchain, dependency registry, and compilation environment can execute—failing on unbuildable repositories, partial student projects, or untrusted code where build/test execution is unsafe.

RepoLens targets a strictly bounded, verifiable operating regime governed by four core invariants (`docs/ARCHITECTURE.md`, `D-1-01`):
1. **Offline-core execution (`HF_HUB_OFFLINE=1`):** Core indexing, resolution, retrieval, ranking, evidence generation, Q&A routing, and all Learning Workspace tools execute locally with zero outbound network sockets (`repolens doctor` and socket-blocked CLI tests pass). Any optional GitHub repository import or local localhost Ollama synthesis in the Studio UI is strictly opt-in, disabled by default (`"llm": false`), and completely blocked under `--offline` / `REPOLENS_OFFLINE=1`.
2. **Zero LLM required (and zero generative inference in core/learning engines):** All graph construction, `BM25F`/PPR/LTR retrieval, `O17` evidence templates, line/function/file narration, 69 review rules, 12 quiz generators, and walkthroughs are 100% deterministic.
3. **Zero execution of analyzed repositories:** Target code is never compiled, imported, or run.
4. **Byte-level determinism and explicit epistemic uncertainty:** Identical source bytes yield identical SHA-256 `graph_hash` snapshots across machines, line endings, worker counts, and incremental cache hits; static uncertainties carry explicit statuses (`resolved`, `ambiguous`, `unresolved`, `dynamic`), reason codes, partial-parse flags, and `PLAIN_LABELS` (`Observed in source` / `Inferred by static analysis` / `Ranked by learned model`).

---

## 1.4 Contributions and Explicit Non-Claims

### Contributions

- **(C1) Offline Deterministic Polyglot Graph Pipeline (`IMPLEMENTED+MEASURED`):** A five-stage static pipeline (`ingest`, `parse`, `graph_build`, `resolve` + `metrics`, `store_write`) across 7 Tier-1 languages plus Tier-0 text inventory, writing an immutable SQLite WAL `GraphIR` (`edges`) separated from Phase-2 provider predictions (`edge_resolutions`: `native`, `naive_name`, `pycg`), AST metrics (`function_metrics`), and Phase-3 read-only edge perturbation views (`degrade`, `shuffled`, `kinds`). Determinism holds across `--jobs` $\in \{1..8\}$ and 20-commit incremental histories (`eval_incremental.json`).
- **(C2) Measured Capability-Normalised Comparative Study (`IMPLEMENTED+MEASURED` + `EXPLORATORY` `dev`):** An empirical comparison across 42 pinned repositories (plus deeper edge-confusion, ranking-agreement, Bland–Altman, and Amdahl analyses on 16 `eval_role=dev` repositories) contrasting RepoLens against `ripgrep`, `Universal Ctags`, `tree-sitter` tags, Python `ast`, `lizard`, `radon`, `PyCG`, and `aider_style` on outputs, consistency, scaling exponents, break-even queries $Q^*$, and Pareto trade-offs.
- **(C3) Pre-Registered Controlled Design & Tooling for Learned Ranking (`IMPLEMENTED+SYNTHETIC-ONLY`, `PENDING-HUMAN-LABELS`):** A locked 41-feature schema (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) physically isolating lexical (`L`: 8), code-field (`C`: 12), repository-context (`R`: 7), and typed-graph (`G`: 14) families, paired with 5$\times$4 nested repo-grouped CV (`lr`, `lgbm_gbdt`, `lgbm_ranker`), two-stage cluster bootstrap, Holm control, MDE calibration, and `[SYNTHETIC]` placebo/dropout plumbing checks (`E1`–`E7`, `E9`, `X1`–`X8`).
- **(C4) Leakage-Guarded Benchmark and Annotation Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS`):** A stratified 30-repo benchmark (`22 TRAINVAL`, `8 TEST` with explicit `spdlog` exemption) plus `12 WEAK_ONLY` repos (`bench/splits.json`), blind HTML/JSONL pooling packs, quadratic weighted $\kappa_w$, and `bench/test_access.log` governance.
- **(C5) Deterministic Evidence-Bundle Model and Audit Protocol (`IMPLEMENTED`, `PENDING-HUMAN-LABELS` for `E8`):** Schema-validated (`v1.0.0`) `O17` bundles with two-tier lexicographic path selection (`resolved` $\to$ `possible` $\to$ `NO_RESOLVED_PATH`), templated provenance statements (`VERIFIED`, `INFERRED`, `HEURISTIC`, `LIMITATION`), and the pre-registered `150`-bundle `E8` dual-auditor protocol (`O18`).
- **(C6) Verifiable-Explanation Learning & Code-Intelligence Studio (`IMPLEMENTED+NOT-USER-EVALUATED`):** A local browser Studio and CLI built over the same `GraphIR`: three security-hardened intake paths, 8-intent Q&A router + Hybrid RRF search, AST line/range and 11-section function/class/file/module explainers, 7-framework request-flow & layer diagrams, 69-rule Improve scanner (SARIF/MD/JSON), 12 predict-then-reveal Leitner quiz generators, 160 premise-checked interview questions & 70 concept notes (`316` items tagged `draft-needs-review`), offline multi-page Wiki/TechDocs/Docs Studio, blast-radius & GraphDiff staleness tracking, and F1–F5 quality audit tooling—all implemented and **not yet user-evaluated**.

### Explicit "Not Claimed" List

To uphold strict scientific honesty, this document and the resulting paper explicitly **do not claim**:
1. **No `RQ-B` retrieval accuracy result:** Zero human questions or relevance labels (`bench/labels/final.jsonl`) exist (`0/30` repos). All `[SYNTHETIC]` runs validate pipeline code only.
2. **No multi-language corpus call-precision claim:** Corpus `resolved%` values report edge-status share, not verified accuracy, except on the 26-call Python micro-benchmark (`T6`) and synthetic resolver fixtures (`tests/fixtures/resolve/`). Human gold call precision across 7 languages remains **[PENDING: human annotations]**.
3. **No `E8` evidence-validity accuracy claim:** Human verdicts on sampled `O17` bundles remain **[PENDING: human E8 audit]**.
4. **No universal speed or parser completeness claim:** RepoLens is substantially slower than `ripgrep`, `ctags`, `tree-sitter` tags, `lizard`, `radon`, and `aider_style` on single-pass indexing; C (`0.783`) and C++ (`0.505`; `spdlog` `0.1899`) clean-parse rates reflect build-free AST limits; C++ resolution (`83.8%`) is explicitly `experimental`.
5. **No empirical learning-gain, code-understanding, grading, or AI-detection claim:** The Learning Workspace (`Understand`, `Improve`, `Prepare`) relies on mechanical AST/graph narration and static rules, **cannot** infer programmer intent, **never** grades free-text explanations (`explain_back.py` reports keyword coverage with `"not a grade"`), **never** detects AI-generated code, and has **no** executed human learning-outcome trial (`docs/pilot_study/PROTOCOL.md` and `docs/usability_pilot/PROTOCOL.md` are `DESIGNED` only).
6. **No code-specialized large embedding benchmark:** `B5` uses general-text `intfloat/e5-small-v2` (33.4M params, MIT) rather than a code-pretrained neural encoder.

---

## 1.5 Research Questions and Pre-Registered Hypotheses

- **RQ-A1 (Methodological and Output Differentiation):** *How does RepoLens differ in internal representation, reference-resolution semantics, ranking, evidence provenance, determinism, and capability coverage from existing offline code-understanding approaches?* (Sections 2 and 5.1–5.3.)
- **RQ-A2 (Analysis Agreement and Semantic Consistency):** *How consistent are RepoLens's extracted definitions, cyclomatic complexity scores, call/reference edges, and graph rankings with existing offline tools (`Universal Ctags`, `tree-sitter` tags, `ripgrep`, `lizard`, `radon`, `PyCG`, `aider_style`) and exact oracles (Python `ast`, Python call micro-benchmark, per-language resolver fixtures), and what causes observed divergences?* (Sections 5.4 and 5.6.)
- **RQ-A3 (Absolute and Capability-Normalised Efficiency):** *What are RepoLens's runtime, memory, storage footprint, size-scaling exponents, stage bottlenecks, parallel/incremental speedups, query break-even thresholds $Q^*$, and Pareto efficiency relative to existing offline tools?* (Sections 5.5 and 5.6.)
- **RQ-B (Pre-Registered Typed-Graph Retrieval & Evidence Validity, `docs/ANALYSIS_PLAN.md`):** *Does adding typed repository-graph features ($x_G$) to a supervised ranker improve retrieval of evidence-bearing functions on unseen repositories relative to lexical-only (`B0`–`B3`), lexical+context+structural non-graph (`B6`), and graph-diffusion baselines (`B4`/`B4a`); how much gain survives incomplete static analysis (`E4`); and is any gain genuinely structural (`E2`) rather than candidate-pool expansion (`E6`)?*

**TABLE 9.** Summary of Pre-Registered `RQ-B` Hypotheses (`docs/ANALYSIS_PLAN.md`, `SIGNED: PENDING`).

| ID | Role | Contrast | Null Hypothesis ($H_0$) | Primary Evaluation Population |
|---|---|---|---|---|
| `H1` | Confirmatory (Holm) | `B7` (`L+C+R+G`) vs. `B6` (`L+C+R`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B6}) = 0$ | 22 `TRAINVAL` OOF (primary) + 8 `TEST` (1$\times$ replication) |
| `H1b` | Confirmatory (Holm) | `B7` vs. `B3` (`BM25F + 1-hop`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B3}) = 0$ | Same (`A5` pool cap 300, `O15` end-to-end, `native` view) |
| `H1c` | Confirmatory (Holm) | `B7` vs. `B4` (`BM25F + Function PPR`) | $\Delta\text{NDCG@10}(\texttt{B7} - \texttt{B4}) = 0$ | Same (primary learner chosen in `TRAINVAL` inner CV) |
| `H2` | Secondary | Interaction contrast | $\Delta_{\text{non-id}}(\texttt{B7}-\texttt{B6}) - \Delta_{\text{id}}(\texttt{B7}-\texttt{B6}) = 0$; multi-file vs. single-file | Same (2-stage cluster bootstrap 95% CI, `seed+17`) |
| `H3_dense` (`E7`) | Secondary | `B8` (`B7 + D`) vs. `B6d` (`B6 + D`) | $\Delta\text{NDCG@10}(\texttt{B8} - \texttt{B6d}) = 0$ | Same (`D1, D2` computed inside `A5` pool) |
| `H3` (`E8`) | Descriptive | `O17` bundle factual audit | Descriptive precision, path validity, unsupported rate, $\kappa$ (no cutoff) | 150 `TRAINVAL` OOF top-3 `B7` bundles (25% dual overlap) |

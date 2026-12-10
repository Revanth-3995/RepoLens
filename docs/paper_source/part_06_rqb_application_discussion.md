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

# 6. RQ-B Protocol Status, Evidence Audit Design, Learning Application, and Discussion

Whereas Section 5 reported measured structural extraction, complexity, and efficiency findings (RQ-A1–RQ-A3), **RQ-B** tests whether typed repository graph features ($\mathbf{x}_G$) measurably improve supervised function-level retrieval (`NDCG@10`), and **H3 (`E8`)** evaluates the factual accuracy of deterministic `O17` evidence bundles. As verified at HEAD `9fb4c41` (`results/phase4/tables/T-B2_e1_main_systems.csv`, `bench/questions/*.yaml`, `repolens exp check-preconditions`: `ready_for_final = false`), **zero human-authored questions (`0/30` repos) and zero real-label RQ-B retrieval or H3 audit numbers exist**. Accordingly, Section 6.1 records verified synthetic plumbing checks (`IMPLEMENTED+SYNTHETIC-ONLY`) and presents the empty `T-B1`–`T-B15` reporting schemas (`[PENDING: human labels required]`); Section 6.2 summarizes the `H3`/`E8` evidence-audit protocol; Section 6.3 ties retrieval latency to interactive break-even $Q^*$; Section 6.4 documents the Phase 6–7 offline UI and Learning Workspace (`IMPLEMENTED+NOT-USER-EVALUATED`, with UI screenshots **Fig. 10**–**Fig. 15** and zero learning-outcome claims); and Section 6.5 provides the integrated discussion, limitations, ethics/privacy/licensing statement, future roadmap, reproducibility guide, and availability placeholder.

---

## 6.1 RQ-B Pre-Registered Experimental Status and Templates (`T-B1`–`T-B15`)

### Infrastructure Status and Synthetic Sanity Validation (`[SYNTHETIC]`)

All software machinery required to run Phase 4—locked 41-feature schema `1.0.2` (`81860d5e8db45b9e`), candidate pool `A5` (`max_candidates=300`), stratified splits `22 TRAINVAL / 8 TEST / 12 WEAK_ONLY` (`bench/splits.json`, `sha256: 98A770...`), nested 5×4 repo-grouped cross-validation, three learners (`lr`, `lgbm_gbdt`, `lgbm_ranker`), within-query and cross-pool permutation controls (`C1`, `C1b`), edge-dropout/cross-resolver degradation (`E4`), two-stage cluster bootstrap/Holm/MDE statistics, and `--final` guardrails—is implemented in `src/repolens/`. Table 40 reports synthetic pipeline checks (`[src: results/phase4/dev/synthetic_controls.json]`) generated over planted synthetic feature matrices using Logistic Regression (`lr`). **These synthetic metrics verify software plumbing and invariant checks only; they provide zero empirical evidence regarding RQ-B.** *(Note also that unit test execution of `tests/unit/test_rank.py`, `test_exp_stats.py`, and `tests/integration/test_phase4_synthetic_e2e.py` currently fails collection in `.venv` because `numpy`, `scipy`, `scikit-learn`, and `lightgbm` optional extras are absent in this environment; §0.8.)*

**TABLE 40.** `[SYNTHETIC]` Plumbing Sanity Verification of Phase 4 Controls, Edge-Kind Ablation (`E3`), and Degradation (`E4`) (`[src: results/phase4/dev/synthetic_controls.json]`).

| Synthetic Regime / Condition | Primary Metric (`NDCG@10`) `[SYNTHETIC]` | Delta vs. `B6` `[SYNTHETIC]` | Diagnostic Check Verified |
|---|---|---|---|
| `planted`: `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** | 0.3821 vs **0.8984** | **+0.5162** | Learner recovers planted structural signal in `x_G` |
| `planted`: `C1` (within-query `x_G` shuffle) / `C1b` (cross-pool) | 0.4052 / 0.4185 | +0.0231 / +0.0364 | Placebo collapse confirms no label/row memorization |
| `null` (zero true signal): `B6` vs `B7` (`C1 = 0.4052`) | 0.4403 vs 0.4227 | -0.0177 | No spurious positive bias under null |
| `label_shuffled`: `B6` vs `B7` (`C1 = 0.4515`) | 0.4211 vs 0.4356 | +0.0145 | Permutation symmetry verified |
| `planted E3`: `CALLS`-only (`delta_vs_all = 0.000`) | **0.8984** (`MRR1=1.000`) | +0.5162 (`[0.460, 0.570]`) | Selective recovery of decisive edge kind (`CALLS`) |
| `planted E3`: `IMPORTS`-only (`delta_vs_all = -0.4757`) | 0.4227 (`MRR1=0.394`) | +0.0405 (`[-0.047, +0.136]`) | Edge-kind masking isolates inactive structural channel |
| `planted E4`: dropout `0%` $\to$ `20%` $\to$ `40%` (`n=40` q) | `0.8984` $\to$ `0.8657` $\to$ `0.7985` | `+0.516` $\to$ `+0.484` $\to$ `+0.416` | Monotonic degradation curve verified |

### Pre-Registered RQ-B Reporting Templates (`T-B1`–`T-B15`)

Tables `T-B1` through `T-B15` (`[src: results/phase4/tables/T-B*.csv]` and `[src: results/phase4/dev/tables/T-B*.csv]`) define the exact locked reporting structure populated when `repolens exp --stage final` executes. Every empirical result cell remains **`[PENDING: human labels required]`** until external human authoring (`bench/questions/*.yaml`), blind relevance grading (`bench/labels/final.jsonl`), split freezing (`bench/FROZEN.lock`), and signed `docs/ANALYSIS_PLAN.md` verification complete (`test_access.log`: `164 B`, unchanged).

**TABLE 41 (`T-B1`).** Benchmark Corpus Composition, Frozen Split Allocation (`22 TRAINVAL / 8 TEST`), and Pending Annotation Counts (`[src: results/phase4/tables/T-B1_benchmark_summary.csv]`).

| Split Cohort & Language Breakdown | Repositories | Questions Authored | Judged Queries |
|---|---|---|---|
| **`TRAINVAL` Folds 0–4 (`22` repos)** | `c`: `jansson` (f1), `llhttp` (f0); `cpp`: `doctest` (f3), `yaml-cpp` (f2), `fmt` (f4); `go`: `testify` (f0), `chi` (f1), `viper` (f2), `zap` (f3); `java`: `retrofit` (f0), `spark` (f1), `moshi` (f2), `gson` (f4); `js`: `sinon` (f0), `express` (f3), `yargs` (f4); `py`: `click` (f1), `httpx` (f2), `pytest-dev` (f3); `ts`: `zustand` (f0), `immer` (f1), `hono` (f4) | `0` `[PENDING]` | `0` `[PENDING]` |
| **`TEST` Held-Out (`8` repos)** | `c`: `libuv`; `cpp`: `spdlog` (`D-5-13` partial exc.); `go`: `cobra`; `java`: `javapoet`; `js`: `axios`; `py`: `rich`, `typer`; `ts`: `ky` | `0` `[PENDING]` | `0` `[PENDING]` |
| **Total Benchmark (`30` repos)** | 5 Python, 5 Java, 5 Go, 4 JS, 4 TS, 4 C++, 3 C (+12 `WEAK_ONLY` omitted from human pool) | `0` (Target 240–300) | `0` `[PENDING]` |

**TABLE 42 (`T-B2`, `T-B3`, `T-B4`).** Consolidated Pre-Registered Confirmatory Endpoints (`E1` Main Comparison, Holm–Bonferroni Tests, and `E2` Placebos).

| Table / Group | System / Hypothesis | Queries | `NDCG@10` | `MRR@all` / `d` | `Recall@10` / Boot 95% CI | `Recall@20` / Wilcoxon $p$ | `P@5` / Holm $p$ |
|---|---|---|---|---|---|---|---|
| **`T-B2` (`E1`)** | `B0` / `B1` / `B2` / `B3` / `B4` / `B4a` / `B5` (unsupervised) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B2` (`E1`)** | `B6` (`L+C+R`) vs **`B7` (`L+C+R+G`)** (OOF `TRAINVAL` & `TEST`) | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` | `[PENDING]` |
| **`T-B3` (Holm)** | `H1` (`B7 - B6`) / `H1b` (`B7 - B3`) / `H1c` (`B7 - B4`) | `[PENDING]` | $\Delta=$ `[PENDING]` | $d=$ `[PENDING]` | CI `[PENDING]` | $p=$ `[PENDING]` | $p_{\text{Holm}}=$ `[PENDING]` |
| **`T-B4` (`E2`)** | Controls: `B6`, `B7`, `C1` (5-seed within-query `x_G` perm.), `C1b` | `[PENDING]` | `[PENDING]` | $\Delta_{\text{B6}}=$ `[PENDING]` | — | — | — |

**TABLE 43 (`T-B5`–`T-B15`).** Pre-Registered Ablation, Stratification, Dense, Pooling, Robustness, and Transfer Table Inventory (All Result Cells **`[PENDING: human labels required]`**).

| Template ID | Columns in Locked CSV Schema (`results/phase4/tables/`) | Planned Strata / Rows | Status |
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
| **`T-B15`** (`E9` & `X7`) | `Section`, `ID_or_Status`, `Repo_or_Repos`, `Baseline`, `Target_or_B7` | `E9` SWE-bench screened (`11` repos / `425` instances verified `[src: results/phase4/dev/e9.json]`; evaluation `[PENDING: clones absent]`) + `X7` error cases | `[PENDING]` |

### Conditional Interpretation Commitments (Pre-Registered Decision Criteria)

1. **Conditional Scenario A — Hypotheses Supported:** Should `H1` (`B7 > B6`), `H1b` (`B7 > B3`), and `H1c` (`B7 > B4`) all reject their nulls after Holm correction ($p_{\text{Holm}} < 0.05$) on the `22` `TRAINVAL` repositories with concordant positive differences on the `8` held-out `TEST` repositories, while `C1` within-query `x_G` permutation collapses toward `B6` and `E6` fixed-pool gains remain intact above lexical pool expansion (`C2`), we would conclude that typed polyglot graph structure provides non-redundant ranking signal beyond identifier/field matching (`L, C, R`), raw structural diffusion (`B3, B4`), and parameter count. Edge-kind ablations (`E3`) and degradation sweeps (`E4`) would then pinpoint which relations (`CALLS` vs. `IMPORTS`/`TESTS`/`INHERITS`) sustain ranking effectiveness under partial static analysis.
2. **Conditional Scenario B — Mixed / Regime-Conditional Evidence:** Should overall `H1` fail confirmatory Holm rejection ($p_{\text{Holm}} \ge 0.05$ or effect size below planning MDE $0.057$), or should `B8` vs. `B6d` narrow structural marginal gains once dense similarity (`D1/D2`) enters the feature vector (`H3_dense`), we will report the global hypothesis test cleanly as inconclusive/conditional and evaluate the pre-registered `H2` interaction contrasts (`T-B7`, `E5`). Positive gains confined to non-identifier queries or multi-file dependency chains would justify invoking graph features selectively where lexical signals under-specify architectural relevance.
3. **Conditional Scenario C — Hypotheses Not Supported / Null Result:** Should `B7` fail to surpass `B6`, `B3`, or `B4` across both OOF `TRAINVAL` and `TEST` cohorts, fail to separate from `C1` dimensionality controls, or derive its apparent lift entirely from `A5` union candidate expansion (`E6`), we will publish the null finding verbatim without post-hoc feature tuning or unplanned changes on `TEST`—recognizing that BM25F plus AST/file features (`B6`) or unsupervised diffusion (`B4`) suffice for function lookup while RepoLens's Graph IR retains structural value for dependency auditing, review rules, and evidence tracing.

---

## 6.2 Deterministic Evidence Bundle Validity (`H3` / `E8`)

Independent of retrieval ranking metrics, secondary hypothesis **`H3` (`E8`, `O18`)** evaluates the factual accuracy of RepoLens's deterministic evidence bundles (`Section 3.14`). All sampling, blind HTML audit packing, and scorer scripts exist (`src/repolens/audit/sample.py`, `pack.py`, `score.py`), awaiting `B7` OOF top-3 predictions (`PENDING-HUMAN-LABELS`):
- **Stratified sampling (`audit/sample.py`):** Draws `150` bundles (`100` minimum acceptable floor) strictly from `TRAINVAL` OOF top-3 `B7` candidates stratified by `language` $\times$ `path_length in {1, 2, 3, none}` $\times$ `weakest_edge_confidence in {high, medium, low}` $\times$ `tier in {resolved, possible, none}`, with `25%` double-annotated overlap for inter-auditor Cohen's $\kappa$.
- **Blind auditing & metrics (`audit/score.py`):** Human auditors grade every path edge against repository source lines (`CORRECT`, `WRONG_TARGET`, `NO_SUCH_EDGE`, `CANNOT_DETERMINE`) and every rendered template statement (`SUPPORTED`, `UNSUPPORTED`, `CANNOT_DETERMINE`), reporting edge precision by confidence tier (`high`/`medium`/`low`), path validity rate, unsupported-statement fraction, and `NO_RESOLVED_PATH` abstention precision with **Wilson score 95% intervals (`Eq. (53)`)** and repository-cluster bootstrap CIs.

---

## 6.3 Retrieval Query Efficiency Summary (`R5`, Coupled to Section 5.5)

Across `990` measured queries on the `22` `TRAINVAL` repositories (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`), RepoLens trades upfront indexing (`2,291.2 ms` full; `1,356.2 ms` P1) for fast offline querying:
- **Lexical/BM25F retrieval latency (`p50` / `p95` / `p99`):** `B1` (`0.191 / 1.760 / 3.237 ms`), **`B2` (`0.216 / 1.891 / 4.125 ms`)**, `B3` (`0.418 / 3.110 / 6.244 ms`), and `B0` (`5.961 / 33.451 / 58.078 ms`).
- **Graph-diffusion PPR latency:** `B4a` file PPR (`10.660 / 68.530 / 86.292 ms`) and **`B4` function PPR (`28.211 / 360.245 / 539.904 ms`)**—increasing steeply at `p99` on dense Java/TS graphs due to iterative PageRank (`max_iter=40`) over `|V_fn|` nodes.
- **Supervised feature extraction batch latency:** Extracting all 41 features (`+B2` score) over $M \le 300$ pooled candidates (`91` batch runs / `199,098` candidate rows) takes median **`477.13 ms/query`**. Under repeated multi-query analysis, `B2`/`B3` break even against repeated `ripgrep` CLI scans (`176.8 ms` p50) at **$Q^* = 14.06$ queries** (full index, `Eq. (49)`) or **$8.22$ queries** (P1 index), whereas interactive per-query LTR (`B7`) incurs an additional `~0.48 s` of feature-engineering work unless cached on disk—mirroring the elevated `501.80 ms` p95 latency observed on `tests/integration/test_ui_scale.py` (`Section 3.17k`).

---

## 6.4 The Learning Application: Verification Boundaries, Status, UI Screenshots, and Pedagogy

Extending Section 3.17, the Phase 6–7 local web application (`repolens ui`, `repolens demo`) turns the immutable `GraphIR` into an interactive learning environment structured around active pedagogy—**predict-then-reveal quizzes**, **spaced repetition with immediate evidence feedback**, and **self-explanation checklists (`explain_back`)**—explicitly framed around students and newcomers studying unfamiliar or AI-assisted codebases locally without leaking code to external LLM APIs. Crucially, **all educational and interactive capabilities hold status `IMPLEMENTED+NOT-USER-EVALUATED`**, and RepoLens strictly refrains from claiming machine "understanding" of programmer intent, AI-authorship detection, automated essay grading, or demonstrated educational improvement without running `F4` / `O21` (`[PENDING]`).

### Verification Guarantees vs. Strict Boundaries

Table 44 enumerates exactly what each product-layer subsystem verifies deterministically from `GraphIR` versus what it strictly cannot verify, and Table 45 summarizes the current verification status of every Phase 6–7 feature.

**TABLE 44.** Strict Capability Boundary: What Each Phase 6–7 Feature Verifies Deterministically vs. What It Cannot Verify (`src/repolens/learn/`, `ask/`).

| Feature / Workspace Tab | Deterministic Mechanism | What It Verifies Strictly (`GraphIR` / AST) | What It Strictly Cannot Verify or Claim |
|---|---|---|---|
| **Line & Range Explainer (`explain_line.py`)** | Deepest `tree-sitter` node dispatch + scope chain + AST reads/writes templates (`0.00%–3.34%` generic fallback on `7 dev` repos). | Syntactic AST node kind, exact byte/line range, enclosing scope hierarchy, syntactic variable reads/writes, `PARSE_PARTIAL` flags. | Developer design intent, domain correctness, algorithmic complexity bounds, or semantic preconditions not written in syntax. |
| **Function, Class & File Lessons (`explain_function.py`, `explain_file.py`)** | 11-section lesson builder: verbatim signature/docstring, heuristic role tags, side-effect lists, callers/callees by resolution status, PageRank & complexity share (`Eq. (39)`). | Verbatim source signature/docstring, deterministic metrics (`CCN`, `max_nesting`, `LOC`), resolved vs. unresolved/ambiguous call inventories. | True runtime side effects across indirect/aliased dispatch, business invariants, or complete test coverage beyond static `TESTS` links. |
| **Architecture, Flow Tracer & Wiki (`architecture.py`, `wiki.py`, `impact.py`)** | 7-layer inference (`path`/decorator rules), bounded flow BFS (`max_depth=5`, `max_steps=24`) across `7` web frameworks, guided curriculum ordering (`Eq. (41)`), `Fragility` score (`Eq. (42)`). | Static directory/import layer dependencies, resolved handler-to-helper call chains, Tarjan SCC import cycles, deterministic reading order. | Dynamic DI containers, reflection/event-bus routing, distributed RPC hops, or frameworks outside the `7` supported rule tables. |
| **Review Rules ("Improve", `rules/engine.py`)** | `69` static rules across `10` categories, tokenized $5$-shingle clone Jaccard (`>=0.75`, `Eq. (43)`), regex `_SECRET_PATTERNS`, suppression SHA-256 fingerprints. | Structural AST patterns, high complexity/nesting thresholds, normalized token-shingle similarity, regex secret shapes (`repolens:ignore` tracking). | Runtime exploitability, reachability of reflection-called "dead code", Shannon entropy (not implemented!), or upward-layer defects (`DEP-002` emits `0` findings due to dict key bug). |
| **Practice Quizzes & Leitner (`quiz/engine.py`, `store.py`)** | `12` deterministic generators (`seed=42`) with ambiguity-skip guards over resolved Graph IR edges + 5-box Leitner intervals (`1/2/4/7/14` d). | Strict structural match to resolved Graph IR edges/metrics (2–4 distinct options, 1 gold choice) under ambiguity exclusion. | Open-ended conceptual transfer, code refactoring taste, or genuine comprehension gain (note distractor formatting mismatch `Item 15`). |
| **Interview, Design & Explain-Back (`interview/`, `design/`, `explain_back.py`)** | `70` concept notes, `160` interview questions (`prerequisite` checks on `GraphIR`), `10` system-design prompts + `7` language template files (`444` AST nodes), keyword-overlap ratio (`explain_back`). | Presence of premise constructs in `GraphIR` (cycles, routes, hotspots) and exact surface keyword matches (`callers`/`metrics` — `callees` bug `Item 14`). | Holistic interview performance, essay/prose grading (`"not a grade"` policy), domain trade-off optimality, or copy-edited accuracy (`316` items `draft-needs-review`). |

**TABLE 45.** Phase 6–7 Feature Status Registry (`commit 9fb4c41`, §0.5 & §0.8 Verification Status).

| Component / Artifact | Implementation Status | Quality / Verification State | Blocking Dependencies / Known Defects |
|---|---|---|---|
| Intake (`upload`, `zip`, `scan`, `github`), Security ASGI, `learn.db` v2 | **`IMPLEMENTED+MEASURED`** (unit/integration tests) | Security/intake unit suite passes (`197` total passed); CSP/traversal/zip-bomb tests verified. | Interactive Playwright E2E skipped (`playwright` missing in `.venv`). |
| Interactive `/ask` Router & Hybrid RRF (`ask/`) | **`IMPLEMENTED+NOT-USER-EVALUATED`** (`100K` perf failed) | Unit intent routing passes; **live 100 KLOC `/ask` test measured `501.80 ms` > `300.0 ms` budget** (`test_ui_scale.py`). | `PLAIN_LABELS` badge mismatch (`Item 17`); UI screenshot renders `"Observed in source"` (`Item 19`). |
| Line Explainer (`explain_line.py`) & 11-Section Lessons | **`IMPLEMENTED+NOT-USER-EVALUATED`** | `0.00%–3.34%` generic fallback **`MEASURED`** across `7 dev` repos (`D-7-04`). | Human accuracy audit (`F1`, `SUPPORTED`/`UNSUPPORTED`/`MISLEADING`/`CANNOT_DETERMINE`) `[PENDING]`; `audit.py:59` key bug (`Item 16`). |
| Architecture, Flow Tracer, Wiki, Docs Studio, Fragility | **`IMPLEMENTED+NOT-USER-EVALUATED`** | Synthetic & dev fixture checks pass (`12` `mypy --strict` errors in `architecture.py`). | `architecture.png` screenshot shows raw `flowchart TD` fallback when empty; zero user evaluation. |
| Static Review Engine (`rules/engine.py`, `69` rules) | **`IMPLEMENTED+SYNTHETIC-ONLY`** | Synthetic per-rule fixtures verified (`115` `mypy --strict` errors in `rules/engine.py`). | Human rule precision audit (`F2`) `[PENDING]`; `DEP-002` broken (`Item 12`); zero Shannon entropy (`Item 13`). |
| Practice Engine (`12` generators, Leitner) & Concept/Interview/Design (`316` drafts) | **`IMPLEMENTED+SYNTHETIC-ONLY`** / **`NOT-USER-EVALUATED`** | `verify_quiz_generators` passes on synthetic/dev fixtures (`20` `mypy --strict` errors in `quiz/engine.py`). | `316` items marked `draft-needs-review`; `quiz` distractor underscore mismatch (`Item 15`); `explain_back` callee bug (`Item 14`). |
| Proposed Usability & Learning Studies (`F4`, `O21`) | **`DESIGNED`** | `PROTOCOL.md`, `TASKS.md`, `score_pilot.py`, `analyze_pilot.py` committed. | `0` participants run; `analyze_pilot.py` lacks Wilcoxon/effect-size implementation promised in docstring. |

### UI, Intake, Security Architecture, and Documented Screenshots (`Fig. 10`–`Fig. 15`)

All client-side screens operate over localhost HTTP (`127.0.0.1:8765`, loopback default), enforcing strict `Host`/`Origin`/CSRF headers, strict `_CSP_POLICY`, `safe_canonical_file` double-URL-decoded traversal protection, `SecretRedactor`, and in-memory `GitHubTokenStore` (`1800 s` idle TTL). Figures 10–15 reproduce and describe the six committed interface captures under `docs/img/`, including visible UI artifacts observed directly in the committed images:

![RepoLens Landing View](img/phase6_landing.png)
*Fig. 10. Phase 6 local UI landing screen ([docs/img/phase6_landing.png](img/phase6_landing.png)), showing the `Static Analysis · No AI` badge, built-in multi-language demo shortcut, three intake workflows (`1. Upload codebase` offline folder/zip, `2. Open a folder on this PC` zero-copy scan, `3. Connect GitHub` optional authenticated import), and local `Recent projects` storage indicator (`Managed disk usage: 0 B`).*

![Indexing Progress Complete](img/phase6_progress_complete.png)
*Fig. 11. Asynchronous indexing completion view ([docs/img/phase6_progress_complete.png](img/phase6_progress_complete.png)) on `acme/secret-repo`, displaying `ready` state badge, deterministic extraction summary (`Indexed 2 files · 2 language(s) · 1 functions · 4 relationships · 0% of calls resolved`), progress bar (`Seen 2 · Parsed 2 · Partial 0 · Skipped 0`, `Elapsed: 0.2s · ETA: ~0s`), `Start asking questions →` action, cancellation/reset controls, and expandable log drawer.*

![Workspace Ask View](img/phase6_workspace_ask.png)
*Fig. 12. Interactive three-pane Ask workspace ([docs/img/phase6_workspace_ask.png](img/phase6_workspace_ask.png)) on `student_app` (`view=native`, `Ranker=auto`), showing the `Files & Symbols` navigator (left), tabbed workspace (`Ask | Learn | Read | Architecture | Improve | Practice | Interview | System Design | Overview | Graph | Cards`, center) answering `"who calls verify_user?"` in `113.47 ms`, and byte-anchored `Source Inspector` highlighting `verify_user` (`auth.py:1-3`, right). Note candid screenshot evidence of `Item 19`: the rendered pill reads `"Observed in source"`, reflecting legacy UI badge phrasing distinct from `O22` CLI rules barring `OBSERVED` (`evidence/builder.py`).*

![Architecture View](img/phase7_architecture.png)
*Fig. 13. Architecture tab view ([docs/img/phase7_architecture.png](img/phase7_architecture.png)) on `acme/secret-repo`, depicting the `Layers` dropdown selector, `Detected frameworks: none`, `Request flows traced: 0`, `Layer Dependency Map` box (`other (200 files)`), and an unrendered raw `flowchart TD` Mermaid source block below when no multi-layer flow edges exist.*

![Learn Overview View](img/phase7_learn_overview.png)
*Fig. 14. Learn tab overview ([docs/img/phase7_learn_overview.png](img/phase7_learn_overview.png)), displaying the policy banner (`"Answered from static analysis and curated rules. No AI model."`), progress telemetry counters (`Studied: 0`, `Quiz attempts: 0`, explicit `Draft items: 316` disclosure pill), action buttons (`Refresh path`, `Export progress JSON`, `Reset progress`), and a captured frontend card rendering defect (`"undefined. undefined"`, recorded honestly as `Item 19b` in Appendix Y) on an empty lesson step.*

![Practice Tab View](img/phase7_practice.png)
*Fig. 15. Adaptive Practice quiz interface ([docs/img/phase7_practice.png](img/phase7_practice.png)), rendering `New adaptive quiz (5)` (`5 questions ready`) with deterministic architectural layer classification items (`m_101.py`, `m_100.py`, `m_1.py`, `m_10.py`, `m_0.py`) and four discrete multiple-choice options per item.*

---

## 6.5 Synthesis Discussion, Limitations, Ethics, Future Work, and Reproducibility

### What the Comparative Study Establishes vs. What Remains Open

Empirical comparison across 42 repositories settles **RQ-A1–RQ-A3** within explicit scope limits: RepoLens spans all 9 architectural axes (`CCI = 1.000`, `2.29 s` median warm wall time, `83.4 MB` peak RSS), achieving `100.0%` Python `ast` oracle symbol recall, `90.9%` exact complexity agreement with `lizard` across `75,917` functions, explicit `666,187`-call resolution uncertainty labeling, sub-millisecond `BM25F` retrieval (`0.216 ms`, breaking even vs. repeated `ripgrep` CLI scans at $Q^* \approx 14.1$ queries), and deterministic evidence generation without requiring target-repo builds or external model calls. Conversely, dedicated native utilities remain substantially faster (`ripgrep` `54.37x`, `ctags` `19.40x`) and lighter (`<8 MB` RSS) for ad-hoc grep or tag emission; incremental commits yield limited total wall speedup (`0.99–1.15x`) due to full-graph serialization/resolution; macro-heavy C++ (`0.505` corpus clean parse; `spdlog` `0.1899`) limits static certainty (`experimental`); and live synthetic `/ask` scale testing on this Windows laptop exceeded its 300 ms budget (`501.80 ms`). Meanwhile, **three empirical pillars remain open**: human-audited multi-language corpus call precision (`T3`), confirmatory retrieval hypothesis testing (`RQ-B`, `T-B2`–`T-B15`, and `E8` evidence audits), and human audits/usability studies (`F1`, `F2`, `F4`, `O21`) for the Phase 6–7 product layer.

### Consolidated Limitations

1. **Pending Human Ground Truth (`RQ-B`, `H3`, `T3`, `F1/F2/F4`):** Zero human labels exist for retrieval (`0/30` benchmark repos authored), multi-language call accuracy, `E8` evidence bundles, explanation accuracy (`F1`), rule precision (`F2`), or student usability/learning pilots (`F4`, `O21`).
2. **Macro-Heavy C/C++ Parse & Resolution Ceiling:** Pure AST parsing struggles on C (`0.783`) and C++ (`0.505`; `spdlog` `0.1899`), keeping C++ cross-file resolution `experimental` (`83.8%` fixture pass rate) without full build-system preprocessing.
3. **Host OS, Failed Scale Budget, and External Tool Exclusions:** Runtime metrics come strictly from one Windows 11 laptop (`Python 3.13.3`), where synthetic 100 KLOC `/ask` measured `501.80 ms > 300.0 ms`; `CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, and upstream UI/RAG references (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) were `NOT-RUN`.
4. **General-Domain Dense Baseline (`B5`):** `intfloat/e5-small-v2` (`33.4M`, `256` tokens) reflects offline CPU constraints rather than code-specialized neural encoders.
5. **Phase-7 Static Typing & Implementation Gaps:** Six Phase-7 `learn/` modules carry `150` `mypy --strict` errors alongside disclosed defects (`DEP-002` key mismatch, absence of Shannon entropy secret filtering, `explain_back` callee key mismatch, `quiz` distractor formatting mismatch, `audit.py` interview key fallback, `"Observed in source"` / `"undefined. undefined"` UI screenshot states, and `316` `draft-needs-review` content items).

### Ethics, Privacy, and Corpus / Software Licensing

- **No Source Redistribution of Corpus Repositories:** All `42` open-source benchmark repositories carry audited permissive/standard licences (MIT, Apache-2.0, BSD-2/3-Clause, Zlib, EPL-2.0; full table in Appendix I) and are fetched cleanly at pinned commit hashes without redistributing third-party code inside RepoLens packages.
- **Privacy & Token Safety in Local Execution:** CLI evaluation (`HF_HUB_OFFLINE=1`) runs offline without outbound sockets. In `repolens ui`, private GitHub tokens remain strictly ephemeral inside RAM (`GitHubTokenStore`, 30-min idle TTL, `atexit` clear, stripped from `.git/config` and `SecretRedactor`-scrubbed from logs); user learning history (`learn.db`) stays solely on the local filesystem with zero analytics or telemetry transmission.
- **Anti-Cherry-Picking Integrity:** `bench/test_access.log`, SHA-256 `bench/splits.json` lock verification, `repolens eval guard`, and the `--final` gate guard prevent iterative tuning on the `8` `TEST` repositories.
- **Licensing Status:** Third-party code/asset attributions are recorded in `THIRD_PARTY.md`, while final publication licence terms for any distributed manuscript dataset/software release remain **`OWNERS TO DECIDE`** (`[PENDING: explicit owner licence selection]`).

### Future Work Roadmap

1. **Human Annotation & `--stage final` (`RQ-B` & `H3`):** Complete human question authoring (`240–300` queries across `30` repos), dual blind grading ($\kappa_w \ge 0.60$), adjudication, `ANALYSIS_PLAN.md` cryptographic signing, single-shot `--stage final` execution, and `E8` `150`-bundle audit.
2. **Product-Layer Bug Remediation & User Audits:** Resolve disclosed Phase-7 defects (`150` strict type errors, `DEP-002`, `explain_back`/`quiz`/`audit` schema mismatches, `501.8 ms` 100 KLOC `/ask` latency hotspot, UI badge consistency), copy-edit the `316` `draft-needs-review` educational items, and run `F1`/`F2`/`F4`/`O21` human audits and crossover studies on `TRAINVAL` repos.
3. **Comparative & Language Expansion:** Benchmark RepoLens on Linux containers against permissive `SCIP` indexers, `Semgrep`, `Joern`, and local code-pretrained dense retrievers; parallelize `ingest` I/O and add incremental Graph IR delta updates; expand grammars (Rust, C#) and deeper `compile_commands.json` C++ expansion. Never claim or rely on opaque cloud LLMs to substitute for verified static evidence.

### Reproducibility Statement and Availability Placeholder

- **Locked Artifacts & Commands:** Full offline CLI workflows reside in `REPRODUCE.md` (`corpus/manifest.yaml`, frozen schema `1.0.2` / `81860d5e8db45b9e`, `PoolConfig` hash `3e3679f70bbe043d`, `bench/splits.json` hash `98A770...`, fixed master seeds `20260101` / `20260301`). All derived comparative computations and Phase 6–7 inventories are generated deterministically by scripts in `docs/paper_source/calc/` (verified twice for byte-identical JSON outputs; Appendix O) and checked by `verify_master_numbers.py` (Section 9). Exact linter/test verification status in the current environment (`ruff` pass, `166` `mypy --strict` errors, `197` pytest pass / `3` fail / `2` skip / `3` numpy collection errors) is documented transparently in Section 0.8 and Section 9.
- **Code & Data Availability Placeholder:** **`[PENDING: Public archival repository URL, Zenodo artifact DOI, release tag, and owner-selected licence terms (OWNERS TO DECIDE) to be inserted upon manuscript submission; third-party benchmark repos remain referenced exclusively via pinned GitHub commit SHAs.]`**

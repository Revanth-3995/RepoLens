# 4. Evaluation Methodology and Threats to Validity

Evaluating an offline, polyglot code-understanding, retrieval, and educational platform requires separating three distinct evidentiary planes: (i) deterministic structural and runtime comparisons (RQ-A1–RQ-A3), (ii) pre-registered supervised learning-to-rank and evidence-audit hypotheses (RQ-B), and (iii) product-layer explanation accuracy, static rule precision, quiz generator integrity, and proposed user-study designs (Phases 6–7). This section defines every metric equation, inference algorithm, experimental matrix, and validity threat governing Sections 5 and 6. Unless explicitly tagged `EXPLORATORY/POST-HOC` or `SYNTHETIC`, statistical rules conform to `docs/ANALYSIS_PLAN.md` (`sha256: A15414...`, `SIGNED: PENDING`) and `docs/EVAL_PROTOCOL.md`.

---

## 4.1 Structural, Efficiency, and Retrieval Metrics

### Definition-Set Parity and Oracle Matching (`H1`, RQ-A2)

Let $\mathcal{S}_A(R) = \{(f, \text{name}, \ell_{\text{start}})\}$ and $\mathcal{S}_B(R)$ denote deduplicated definition sets extracted by tools $A$ and $B$ over identical repository file lists (`collect_repolens_file_list`, `src/repolens/eval/tools/common.py`). Under line-offset tolerance $\tau \in \{0, 1, 3\}$ (`_match_symbol_sets`, `src/repolens/eval/runner.py:112-160`), an element $(f, n, \ell) \in \mathcal{S}_A$ matches an unmatched element $(f, n, \ell') \in \mathcal{S}_B$ when normalized file path and symbol identifier agree and $|\ell - \ell'| \le \tau$ ($\tau = 0$ defines strict matching; $\tau = 3$ defines lenient default parity). Letting $M_\tau(A, B)$ denote maximum bipartite match cardinality within matching `(file, name)` buckets:
$$
P_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_A|}, \qquad R_{A \to B}^{(\tau)} = \frac{M_\tau(A, B)}{|\mathcal{S}_B|}, \qquad J^{(\tau)}(A, B) = \frac{M_\tau(A, B)}{|\mathcal{S}_A| + |\mathcal{S}_B| - M_\tau(A, B)} \tag{45}
$$
**Construct boundary:** Pairwise comparison against heuristic extractors (`ctags`, `tree-sitter tags`, `ripgrep`) quantifies **inter-tool consistency**, never semantic correctness; exact oracle recall is established only where $\mathcal{S}_B$ comes from the standard-library Python `ast` oracle (`ast_oracle_wrapper.py`) across the 7 Python corpus repositories (`IMPLEMENTED+MEASURED`).

### Call-Resolution Outcome Taxonomy and Quality Metrics

Automated corpus profiling logs aggregate status fractions across all call, import, and test edges (`results/phase2/tables/T3_call_resolution.csv`, `T4_import_and_tests.csv`), whereas accuracy evaluation requires exact fixtures or human-adjudicated ground truth (`score_human_gold_jsonl`, `src/repolens/eval/metrics.py:133-227`):
- **Fixture & Micro-Benchmark Precision / Recall / $F_1$:** Over exact source–target pairs `(src_qname, dst_qname)`, Eq. (46) computes `precision_recall_f1` (`metrics.py:13-25`):
  $$
  \text{Prec} = \frac{\text{TP}}{\text{TP} + \text{FP}}, \qquad \text{Rec} = \frac{\text{TP}}{\text{TP} + \text{FN}}, \qquad F_1 = \frac{2\,\text{Prec}\cdot \text{Rec}}{\text{Prec} + \text{Rec}} \tag{46}
  $$
- **Human Gold Call-Audit Taxonomy (`EVAL_PROTOCOL.md §3`, `metrics.py:168-208`):** Sampled edges carry blind gold verdicts in $\{\text{EXACT},\; \text{EXTERNAL},\; \text{DYNAMIC},\; \text{AMBIGUOUS},\; \text{CANNOT\_DETERMINE}\}$. Items marked `CANNOT_DETERMINE` are excluded from denominators, triggering `cannot_determine_guard_triggered` if `cd_rate > 0.05` (`metrics.py:151`). Outcomes partition into `CORRECT_RESOLVED` (`status="resolved"` matching internal gold node), `WRONG_RESOLVED` (wrong target or non-internal gold), `MISSED` (unresolved/dynamic when gold is internal), `AMBIGUOUS_HIT` (`status="ambiguous"` with gold in top-10 `candidates`), `AMBIGUOUS_MISS`, and `CORRECT_NONTARGET` (non-resolved status consistent with `EXTERNAL`/`BUILTIN`/`DYNAMIC`). Multi-language corpus human call-resolution precision remains **`PENDING-HUMAN-LABELS`**.

### Cyclomatic Complexity Agreement and Bland–Altman Dispersion

For matched functions $(m_i^{\text{RL}}, m_i^{\text{BL}})_{i=1}^{n_R}$ paired by `(file_path, name, start_line)` (`run_complexity_eval`), tie-aware Spearman correlation (`spearman_rank_corr`, `src/repolens/eval/metrics.py:102-130`) assigns average tied ranks $r_x, r_y$ and evaluates:
$$
\rho_S = \frac{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)(r_{y,i} - \bar{r}_y)}{\sqrt{\sum_{i=1}^{n_R} (r_{x,i} - \bar{r}_x)^2}\sqrt{\sum_{i=1}^{n_R} (r_{y,i} - \bar{r}_y)^2}} \tag{47}
$$
paired with exact-match fraction $\frac{1}{n_R}\sum_i \mathbb{I}[m_i^{\text{RL}} = m_i^{\text{BL}}]$ and mean absolute difference $\text{MAD} = \frac{1}{n_R}\sum_i |m_i^{\text{RL}} - m_i^{\text{BL}}|$. In the exploratory Bland–Altman analysis on the `16 dev` repositories (`calc_exploratory_summary.py`), with $\delta_i = m_i^{\text{RL}} - m_i^{\text{BL}}$, mean bias $\bar{\delta}$, and sample standard deviation $s_\delta$, 95% Limits of Agreement (`LoA`) equal $\bar{\delta} \pm 1.96\, s_\delta$.

### Efficiency, Scaling Laws, Amdahl Decomposition, and Break-Even Analysis

Every runtime benchmark executes inside a fresh isolated subprocess (`measure_subprocess`, `common.py:111-180`) recording monotonic wall time and `psutil` process-tree peak resident set size (RSS summed recursively across parent and children sampled every $20\text{ ms}$; host OS: Windows 11). Run 1 measures `cold_wall_ms` while repeats $2..N$ ($N \ge 3$) yield median `warm_median_wall_ms` and $\text{IQR} = Q_{75} - Q_{25}$. Derived quantities generated deterministically by `docs/paper_source/calc/calc_efficiency_and_scaling.py` are:
1. **Throughput & Storage Normalization:** Code throughput $T_R = \text{KLOC}_{\text{code}}(R) / t_R$ ($\text{KLOC}_{\text{code}}/\text{s}$), emission rates ($\text{defs/s}$, $\text{edges/s}$), and disk footprint $S_R = \text{DB\_KB}(R) / \text{KLOC}_{\text{code}}(R)$.
2. **Power-Law Log–Log Scaling (OLS):** Across $N$ repositories with $\text{LOC}_{\text{code}} = L_i > 0$ and metric $y_i$ (median wall time in ms or peak RSS in MB):
   $$
   \log_{10} y_i = a + b \log_{10} L_i + \varepsilon_i, \qquad b \pm t_{0.975,\, N-2}\,\text{SE}(\hat{b}) \tag{48}
   $$
   where $b < 1$ reflects startup-dominated sub-linear scaling, $b \approx 1$ linear scaling, and $b > 1$ super-linear graph/index overhead.
3. **Matched-Pair Ratios & Capability Normalization:** Over common applicable repositories $\mathcal{R}_X$, paired ratio $\rho_t(R) = t_{\text{RL}}(R)/t_X(R)$ is summarized by median, IQR, and 10,000-resample bootstrap 95% CI, alongside capability-normalized cost $t_X / \text{CCI}(X)$ (Section 5.2).
4. **Query Break-Even Count ($Q^*$):** Comparing unindexed scan latency $t_{\text{scan}}(R)$ (`ripgrep` CLI) against persistent RepoLens indexing time $t_{\text{index}}(R)$ plus per-query latency $t_{\text{query}}(R)$ (`B0..B4a`), break-even query count is:
   $$
   Q^*(R) = \frac{t_{\text{index}}(R)}{\max\!\big(\epsilon,\; t_{\text{scan}}(R) - t_{\text{query}}(R)\big)} \tag{49}
   $$
   evaluated on the measured retrieval subset ($n=22$ `TRAINVAL`; $n=19$ for `B4` `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`).

### Retrieval Quality Metrics (`src/repolens/eval/retrieval/metrics.py`)

For ranked candidates $(d_1, \dots, d_m)$ and graded human labels $\text{rel}_q(d) \in \{0, 1, 2\}$ (unjudged candidates conservatively treated as $\text{rel}_q(d) = 0$):
$$
\text{DCG}@k(q) = \sum_{i=1}^{\min(k, m)} \frac{2^{\text{rel}_q(d_i)} - 1}{\log_2(i + 1)}, \qquad \text{NDCG}@k(q) = \frac{\text{DCG}@k(q)}{\text{IDCG}@k(q)} \tag{50}
$$
returning `0.0` when $\text{IDCG}@k = 0$ (`ndcg_at_k`, `metrics.py:10-22`). Primary confirmatory endpoint is **`NDCG@10`**, paired with secondary metrics (`metrics.py:25-110`):
- **$\text{MRR}_{\ge \tau}$:** $1 / \min\{i : \text{rel}_q(d_i) \ge \tau\}$ evaluated at $\tau=1$ (`mrr_rel1`) and $\tau=2$ (`mrr_rel2`);
- **$\text{Recall}@k$ ($k \in \{10, 20\}$):** fraction of all positives returned in top-$k$;
- **Precision@5 ($P@5$):** fraction of top-5 ranked candidates having $\text{rel}_q \ge 1$;
- **$\text{Judged}@10$:** fraction of top-10 ranked items present in the blind judged pool, exposing pool-tail sensitivity;
- **`end_to_end` vs. `fixed_pool` (`metrics.py:88-110`):** Confirmatory `end_to_end` scores the full list (re-ranked pool followed by `B2` tail per `O15`), whereas `fixed_pool` restricts ranking strictly to $\mathcal{P}(q)$ to isolate ranker ordering quality from candidate pool recall (`E6`). Sensitivity checks also test `grade == 2` strict direct evidence (`cv.py:79-82`) and exclude repositories where `unindexed_gold / total_gold > 0.30` (`ANALYSIS_PLAN.md:95`).

---

## 4.2 Statistical Inference Framework (`src/repolens/exp/stats.py`)

Because queries sharing a repository share identifiers, file structure, and parse characteristics, RepoLens treats the **repository** as the primary cluster sampling unit rather than assuming i.i.d. queries.

```
Algorithm 8 Two-Stage Paired Cluster Bootstrap & Holm Test (compare_systems_paired, stats.py)
Input: Paired query observations {(repo_i, s_A,i, s_B,i)}_{i=1}^n across K repos, resamples B=10000, seed=20260101
Output: Point estimate diff, rel_gain%, 95% CI [ci_lo, ci_hi], boot_p, wilcoxon_p, cohens_d
1. Group paired query differences d_{c,j} = s_{A,c,j} - s_{B,c,j} by repo c in {1..K} (size m_c).
2. Compute observed overall query mean delta_obs = (sum_{c,j} d_{c,j}) / n.
3. Seed numpy PCG64 RNG with master seed; allocate boot_diffs[B].
4. For b = 1 .. B:
     Sample K cluster indices c*_1 .. c*_K uniformly with replacement from {1..K}.
     For each drawn cluster c*_r (with m = m_{c*_r} queries):
       Sample m query indices j*_1 .. j*_m uniformly with replacement from {0..m-1}.
     boot_diffs[b] <- (sum_{r=1}^K sum_{u=1}^{m_{c*_r}} d_{c*_r, j*_u}) / (sum_{r=1}^K m_{c*_r}).
5. Sort boot_diffs ascending:
     ci_lo <- percentile(boot_diffs, 2.5); ci_hi <- percentile(boot_diffs, 97.5).
     p_boot <- min(1.0, max(1/(B+1), 2 * min(mean(boot_diffs <= 0), mean(boot_diffs >= 0)))).
6. Compute per-repo mean deltas delta_bar_c = (1/m_c) sum_j d_{c,j} for c = 1..K:
     cohens_d_repo <- mean(delta_bar) / sample_sd(delta_bar).
     p_wilcoxon <- two_sided_paired_wilcoxon(mean_A_c, mean_B_c across c=1..K).
7. Across confirmatory family {H1, H1b, H1c}, compute Holm step-down adjusted p-values via Eq. (51).
8. Return summary structure.
```

Across the confirmatory family $\mathcal{H} = \{H_1, H_{1b}, H_{1c}\}$ ($m=3$), `holm_adjust` sorts unadjusted $p$-values $p_{(1)} \le p_{(2)} \le p_{(3)}$ and computes:
$$
p_{(j)}^{\text{Holm}} = \max_{1 \le i \le j} \min\!\big(1.0,\; (m - i + 1)\, p_{(i)}\big) \tag{51}
$$
rejecting at family-wise error rate $\alpha = 0.05$ iff $p_{(j)}^{\text{Holm}} < 0.05$.

For secondary interaction contrasts (`H2`, `interaction_contrast_ci`, `stats.py:208-274`, `seed + 17`), Stage 1 resamples repositories and Stage 2 resamples queries within high and low strata separately to form 95% CIs on:
$$
\hat{\Delta}_{\text{IC}} = \big(\bar{\delta}_{\text{non-id}} - \bar{\delta}_{\text{id}}\big) \quad \text{and} \quad \big(\bar{\delta}_{\text{multi-file}} - \bar{\delta}_{\text{single-file}}\big) \tag{52}
$$
For proportion audits in `E8` (`audit/score.py`) and product-layer audits `F1`/`F2` (`learn/audit.py:23-30`), two-sided **Wilson score 95% confidence intervals** ($z = 1.96$ in `learn/audit.py`, $z = 1.959964$ in `exp/stats.py`) are given by:
$$
\text{CI}_{95}^{\text{Wilson}}(\hat{p}, n) = \frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}} \tag{53}
$$

**Planning Power, MDE, and Wilcoxon Calibration (`simulate_stats.json`):** Assuming $K = 22$ `TRAINVAL` clusters, $\bar{m} = 8$ queries/repo ($N = 176$), intraclass correlation $\text{ICC} = 0.10$, paired difference standard deviation $\sigma_\delta = 0.18$, two-sided Holm-Bonferroni per-test $\alpha = 0.05/3$, and target power $0.80$ (`compute_mde_power`, `stats.py:277-313`):
$$
\text{DEFF} = 1 + (\bar{m} - 1)\,\text{ICC} = 1.70, \qquad N_{\text{eff}} = \frac{K\bar{m}}{\text{DEFF}} = 103.53, \qquad \text{MDE} = (z_{1-\alpha/2} + z_{0.80})\frac{\sigma_\delta}{\sqrt{N_{\text{eff}}}} = 0.057\text{ NDCG@10} \tag{54}
$$
Monte Carlo calibration (`120` simulations, `seed=20260101`, `effect_planted=0.08`, `[src: results/phase4/dev/simulate_stats.json]`) measured empirical null ($H_0$) rejection rates of **`0.025`** (`2.5%`, 95% CI coverage **`0.9667`**) for two-stage cluster bootstrap versus **`0.075`** (**`7.5%`**, above nominal $5\%$) for the $K=22$ per-repo paired Wilcoxon signed-rank test; under $H_1$ ($\Delta=0.08$), empirical power reached **`0.9583`** (`CI coverage = 0.9583`) for cluster bootstrap and **`0.975`** for Wilcoxon. Two-stage cluster bootstrap is therefore primary, with Wilcoxon retained strictly as secondary sensitivity.

---

## 4.3 Product-Layer Evaluation Methodology (`DESIGNED` vs. Automated Checks)

Phases 6 and 7 introduced dedicated audit and study tooling for the interactive browser workspace and learning engine, summarized in Table 24. All human audits and user studies carry status **`DESIGNED`** (scripts and blank packs exist; **zero human judgments or user sessions have been recorded** as of HEAD `9fb4c41`).

**TABLE 22.** Product-Layer Evaluation Designs, Implemented Tooling, and Status (`src/repolens/learn/audit.py`, `docs/pilot_study/`, `docs/usability_pilot/`)

| Protocol ID | Construct Evaluated | Sample & Labels / Protocol Specification | Implemented Tooling vs. Spec Discrepancy | Status |
|---|---|---|---|---|
| **F1: Explanation Accuracy Audit** | Deterministic line, function, and file explanations | Seeded sampling (`sample_explanations`, `seed=20260701`, $n=30$ items split across functions and files); blind offline HTML review; documented protocol categories `SUPPORTED`, `UNSUPPORTED`, `MISLEADING`, `CANNOT_DETERMINE`; inter-annotator Cohen's $\kappa$ + Wilson 95% CI (Eq. 53). | `learn/audit.py:109-144` renders 3 radio labels (`CORRECT`, `PARTIAL`, `INCORRECT`) and computes Wilson 95% CI on `CORRECT`, without an in-module $\kappa$ helper (reuse `eval/metrics.py` `cohen_kappa`) and with `audit.py:59` reading mismatched `why_explain_in_interview` (`Item 16`). | **`DESIGNED`** (`[PENDING]`) |
| **F2: Rule Precision Audit** | Static `Improve` findings across 69 rules & 8 categories | Stratified finding sampling (`sample_findings`, `seed=20260702`, $n=50$ findings); protocol labels `TRUE_POSITIVE`, `FALSE_POSITIVE`, `ACCEPTABLE_PATTERN`; Wilson 95% CI per rule category. | `learn/audit.py:82-94,109-144` shuffles findings and exports identical `CORRECT` / `PARTIAL` / `INCORRECT` HTML pack + Wilson scorer. | **`DESIGNED`** (`[PENDING]`) |
| **F3: Quiz Integrity Verification** | All `12` deterministic quiz generators | Structural soundness checks (`run_quiz_integrity_report` -> `verify_quiz_generators`): `>= 2` distinct options (up to `4`) per question, single valid gold answer index, deterministic reproduction (`seed=42`), ambiguity-skip compliance on non-resolved edges. | Implemented and tested on synthetic/dev graphs (`tests/unit/test_learn_quiz.py`), subject to distractor underscore mismatch (`Item 15`, `quiz/engine.py:187`). | **`IMPLEMENTED+SYNTHETIC-ONLY`** |
| **F4: Learning-Outcome Pilot Study** | Pedagogical workflow (`Understand`, `Improve`, `Prepare`) vs. plain code reader + search | Within-subject crossover (`docs/pilot_study/PROTOCOL.md`), $n=12\text{--}16$ students (`P01..P16`), counterbalanced across Project A & Project B; 4 measures: (1) 5-item pre/post factual quiz accuracy, (2) blinded 2-min walkthrough rubric, (3) time to initial correct explanation (s), (4) 1–5 Likert confidence/workload; no PII. | `docs/pilot_study/analyze_pilot.py` docstring specifies "Paired Wilcoxon & effect-size analysis", whereas lines 12–22 implement only `n`, `mean_control`, `mean_repolens`, and `mean_diff`; `TEST` repos prohibited. | **`DESIGNED`** (`[PENDING]`) |
| **O21: Usability Pilot** | Interactive navigation & provenance traceability (`click`, `chi` `TRAINVAL`) | Counterbalanced Latin square (`docs/usability_pilot/PROTOCOL.md`), $n=12$ volunteers (~25 min/participant, `5.0` moderator hrs); `Tasks.md` Set A (`click`) & Set B (`chi`); measures 0/1 task correctness, time capped at `360 s`, and 5-pt Likert clarity. | `docs/usability_pilot/score_pilot.py` computes paired mean accuracy, median seconds, and mean clarity rating from JSONL (`pending usability study` when absent). | **`DESIGNED`** (`[PENDING]`) |

*Pedagogical scope discipline:* Neither `F4` nor `O21` justifies claiming automated grading of student essays (`explain_back.py` is strictly a keyword-overlap checklist) or autonomous "understanding" of software intent; the pilot measures human task accuracy and explanation latency on unfamiliar repositories relative to plain search.

---

## 4.4 Experimental Matrix (`RQ-A` and `RQ-B`)

Corpus repositories are partitioned identically across all confirmatory and comparative workflows (`bench/splits.json`, `3,419 B`, SHA-256 `98A770...`): **`16 dev` / `26 heldout`** for parser/resolver development (`eval_role`), and **`22 TRAINVAL` (5-fold stratified CV) / `8 TEST` (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer`) / `12 WEAK_ONLY`** (`corpus/manifest.yaml`). Note that 22 `TRAINVAL` + 8 `TEST` = `30` human-annotation benchmark repos (`[5K, 100K]` LOC band target), while 12 `WEAK_ONLY` repos extend automated RQ-A evaluation to all `42` repositories. Tables 23 and 24 consolidate the full RQ-A and RQ-B experimental matrices.

**TABLE 23.** Structural, Resolution, Complexity, and Efficiency Experiments (RQ-A; `IMPLEMENTED+MEASURED` vs. `EXPLORATORY/POST-HOC`)

| Exp ID | Scope / Population | Comparators | Status & Evidence Source | Fairness Controls |
|---|---|---|---|---|
| **A-Sym-42** | All 42 corpus repos (7 languages, `19,039` seen files) | RepoLens P1 vs. `ripgrep`, `ctags`, `tree-sitter tags`, Python `ast` oracle (7 Py) | `IMPLEMENTED+MEASURED` (`[src: results/phase2/tables/T2_symbol_parity.csv]`) | Identical `collect_repolens_file_list` inputs; $\tau \in \{0,1,3\}$ |
| **A-Sym-Dev** | 16 `eval_role=dev` repos only (pairwise all-vs-all) | RepoLens, `tree-sitter tags`, `ctags`, `ripgrep`, Python `ast` (2 Py) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: results/phase2/raw/exploratory_dev_study.json]`) | Identical file list + raw `ctags` kind filtering; zero `heldout`/`TEST` access |
| **A-Call-42** | All 42 corpus repos (`666,187` calls) + Python micro suite | `native` vs. `naive_name`; Python micro vs. `PyCG 0.0.8` (`26` gold calls) | `IMPLEMENTED+MEASURED` (corpus call precision `PENDING-HUMAN-LABELS`) | Shared AST calls; `PyCG` isolated in `.eval_venvs/pycg` |
| **A-Call-Dev** | 16 `dev` repos (`275,103` calls) + 2 Py `dev` (`click`, `pytest-dev`) | `native` vs. `naive_name` & `PyCG` edge confusion matrices | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: results/phase2/raw/exploratory_dev_summary.json]`) | Matched call-site source lines; exact `dst_qname` checks |
| **A-Rank-Dev** | 16 `dev` repos (`632` proxy/seeded queries + static file PPR) | RepoLens `B4`/`B3`/`B2` vs. Aider-style file PPR (`B4a`/static) | `EXPLORATORY/POST-HOC` (`D-7-01`, `[exp: exploratory_dev_summary.json]`) | Identical `FunctionGraphAdj` weights & $\alpha = 0.85$; agreement only |
| **A-Comp-42** | All 42 corpus repos (`75,917` Lizard; `11,827` Radon matched) | RepoLens vs. `lizard` (`42`) & `radon` (`7` Py); Bland–Altman on `16 dev` | `IMPLEMENTED+MEASURED` + `16 dev` `EXPLORATORY` (`T7_complexity_agreement.csv`) | Identical function pairing `(file, name, start_line)` |
| **A-Eff-42** | All 42 corpus repos (Windows 11, CPU, $\ge 3$ warm repeats) | RepoLens P1/P2 vs. `ripgrep`, `ctags`, `ts_tags`, `lizard`, `radon`, `aider_style`, `pycg` (2) | `IMPLEMENTED+MEASURED` + derived fits/CIs/Pareto/$Q^*$ (`[calc: calc_*.py]`) | Fresh subprocess; `psutil` tree RSS; index vs. query separated |
| **A-Incr-Rob** | Incremental (`3` git20 + `4` synthetic `click`); Robustness (`degrade`/`shuffle`) | Full vs. warm incremental; `10/25/50%` dropout (`kind`/`status`/`random`) | `IMPLEMENTED+MEASURED` (`[src: T8_incremental_and_cache.csv, T9_robustness.csv]`) | Hash-identical graph verification; fixed seeds |

**TABLE 24.** Pre-Registered Retrieval, Learning-to-Rank, and Evidence Experiments (RQ-B & `O18`)

| Exp ID | Protocol Ref | Hypothesis / Objective | Controls / Baselines | Current Status |
|---|---|---|---|---|
| **E1** (`T-B2`, `T-B3`) | `ANALYSIS_PLAN.md §1.1` | Main `B0`–`B7` end-to-end eval (`H1`, `H1b`, `H1c`, Holm-corrected) | Nested 5x4 CV (`22 TRAINVAL`); single-shot `8 TEST` (`--final`) | `PENDING-HUMAN-LABELS` |
| **E2** (`T-B4`) | `O10` / `C1`, `C1b` | Structural placebo: permute 14 `x_G` columns within query (5 seeds) / across pool | Identical `A5` pool vs. `B6`, `B7` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E3** (`T-B5`) | Single-kind / LOO | Marginal contribution of `CALLS`, `IMPORTS`, `INHERITS`, `IMPLEMENTS`, `REFERENCES`, `TESTS` | Matched pools vs. `ALL` & `B6` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E4** (`T-B6`) | Degradation + cross-resolver | Edge dropout `{0,20,40,60}%` (`random`, `by_kind`, `by_status`); `native`/`naive_name`/`pycg` | Dual mode `P-deploy` & `P-same` | `IMPLEMENTED+SYNTHETIC-ONLY` |
| **E5** (`T-B7`, `T-B8`) | Query & language strata (`H2`) | Non-identifier vs. identifier; multi-file vs. single-file; language & parser tertiles | Interaction contrast CI (`seed+17`) | `PENDING-HUMAN-LABELS` |
| **E6** (`T-B12`) | Pool ceiling & `C2` (`bm25only`) | Separates pool expansion vs. ranking (`K in {20,50,100,300}`, `fixed_pool` vs `end_to_end`, `>30%` filter) | Identical learners on `bm25only` vs. `A5` | `PENDING-HUMAN-LABELS` |
| **E7** (`T-B11`) | `H3_dense` dense hybrid | `B8` (`B7+D`) vs. `B6d` (`B6+D`) & `B5` (`e5-small-v2`) | Pool-restricted `D1, D2` keeping `A5` unchanged | `PENDING-HUMAN-LABELS` |
| **E8** (`O18`, `H3`) | Descriptive evidence audit | `150` sampled `TRAINVAL` top-3 `B7` bundles (min `100`), `25%` dual overlap | Blind edge & statement verdicts + Wilson CI | `DESIGNED` (`PENDING` bundles) |
| **E9** (`T-B15`) | Zero-shot SWE-bench transfer | Check `B7` vs `B6` Recall@10 on `<=350 KLOC` SWE-bench Verified hunks | Screened non-`TEST` `11` repos / `425` instances (`[src: e9.json]`) | `PENDING` (clones/labels absent) |
| **X1–X8** (`T-B9..14`) | Exploratory & sensitivity suite | `X1` learners, `X2` 8-subset grid, `X3` LOLO, `X4` learning curve, `X5` weak labels, `X6` perm imp, `X7` errors, `X8` `file_ppr` | Strictly exploratory outside Holm family | `PENDING-HUMAN-LABELS` (`X8` isolated) |

---

## 4.5 Threats to Validity

We organize internal, construct, external, and conclusion validity threats across both the benchmark infrastructure and the interactive product layer.

### Construct Validity
- **Inter-Tool Consistency vs. Ground-Truth Accuracy:** Definition overlap against `tree-sitter tags`, `Universal Ctags`, and `ripgrep`, edge differences between `native` and `naive_name`, rank agreement with Aider-style file PPR, and complexity agreement with `lizard`/`radon` quantify **alignment between static abstractions**, not ground-truth semantic correctness. Ground-truth parser recall is established only against the Python `ast` oracle (`ast_oracle_wrapper.py`), and verified call precision is established only on the `26`-call Python micro-benchmark (`T6`), leaving multi-language corpus call precision and retrieval NDCG **`[PENDING-HUMAN-LABELS]`**.
- **General-Text Dense Baseline (`B5` / `E7`):** Pre-registered `intfloat/e5-small-v2` (MIT, 33.4M parameters, `max_seq_length=256`, selected via 484 proxy queries) is a general-purpose English embedding encoder rather than a code-pretrained model (`docs/EVAL_PROTOCOL.md §10`), and its 256-token / 500-char body cap truncates longer functions. Strong local code embeddings could shrink the marginal delta of `B8` over `B6d`.
- **Feature Formula & Label Discrepancies:** Even with frozen schema `1.0.2` (`81860d5e8db45b9e`), code audits confirmed subtle formula differences relative to earlier docs (`D2` reciprocal rank instead of pool z-score, `G4`/`G5` including `TESTS`/`IMPORTS`, `G7` unit ambiguous weight, `C1` binary `0/1` indicator) and Phase 6/7 badge divergence (`ask/answer.py` `PLAIN_LABELS` vs. `evidence/builder.py` `VERIFIED`/`INFERRED`/`HEURISTIC`). Within RQ-B, identical `L` and `C` computations across `B6` and `B7` prevent confounding.
- **Product-Layer Construct Limits:** Mechanical template explanations, regex secret detection (without Shannon entropy, `learn/rules/engine.py:528-542`), and `explain_back.py` keyword-overlap checks capture surface structural facts only; they **do not** measure or infer developer design intent, business semantics, or student conceptual mastery. Furthermore, `quiz/engine.py:187` distractor formatting mismatches (`"presentation"` vs `"presentation_api"`) risk artifically raising mechanical guessing accuracy on role/layer quiz items until fixed.

### Internal Validity
- **Preprocessor Macro Loss in C/C++:** Clean-parse rates fall on C (`0.783`) and C++ (`0.505`), reaching `0.1899` on `TEST` repository `spdlog` (`128/189` partial files, `D-5-13`). Although macro-neutralized retry recovers `2,575 / 2,651` functions in `spdlog` (`D-2-02`), fragmented CST regions miss calls inside macros and keep C++ resolution classified `experimental` (`83.8%`, `31/37` synthetic fixtures).
- **Historical No-Op Rewiring Remediation & Broken Rule Wiring:** Earlier `shuffle_edges_in_memory` was discovered in Phase 5 (`D-5-15`) to be a no-op before repair (`0.55–0.90` verified rewired fractions afterwards). In Phase 7, rule `DEP-002` (`learn/rules/engine.py:441-451`) reads `"from_file"`/`"to_file"` while `architecture.py:235-239` emits `"src_file"`/`"dst_file"`, silently producing `0` findings (`Item 12`), and `explain_back.py:34` reads `"callees"` instead of `"callees_by_status"` (`Item 14`). Moreover, `src/repolens/learn/` exhibits `150` `mypy --strict` errors across `6` modules (`§0.8`).
- **Windows-Only Timing & Failed 100 KLOC Ask Budget:** All efficiency measurements executed on Windows 11 (`AMD64`, 12 logical cores, 16 GB RAM, NTFS), where `CreateProcess` overhead (`~685 ms` Python startup) and interpreter dispatch disadvantage Python relative to native Rust/C tools (`ripgrep`, `ctags`). Crucially, live verification on this workstation recorded `tests/integration/test_ui_scale.py::test_ui_ask_latency_budget_on_100kloc_project` at **`501.80 ms`**, failing its `<= 300.0 ms` latency budget (`+67.3%`).
- **Tool Failures & Filtering:** Raw `ctags` emits `24,300` constants, `20,813` properties, and `9,492` variables on `16 dev` repos requiring wrapper filtering; `PyCG 0.0.8` crashed/failed on 5 of 7 Python corpus repos (`click`, `rich`, `fastapi`, `typer`, `attrs`) and produced `0` edges on `click` in the dev comparison (`NOT-RUN` / failed runs excluded from matched-pair medians where failed).

### External Validity
- **Corpus Band, Language Scope, & `dev`-Restricted Exploration:** The 42-repository corpus spans 7 languages (`5K–100K` benchmark selection band plus larger exceptions like `nlohmann-json`, `picocli`, `retrofit`, `yaml-cpp`) and excludes Rust, Ruby, C#, PHP, Kotlin, dynamic metaprogramming DSLs, and enterprise Bazel/Protobuf monorepos. All `D-7-01` pairwise analyses were restricted strictly to the **`16 dev` repos** to avoid inspecting `heldout`/`TEST` repositories (`E9` SWE-bench clones also absent).
- **Unreviewed Draft Educational Content & Missing Framework Coverage:** Of the curated pedagogical items shipped under `src/repolens/learn/data/`, **`316` items remain marked `draft-needs-review`** (§3.17i), request-flow tracing covers `7` web frameworks (`architecture.py`), and **zero human user evaluations (`F4`, `O21`) or accuracy/precision audits (`F1`, `F2`) have been completed**, precluding any empirical claim of learning gains or real-world false-positive bounds.

### Conclusion Validity
- **Cluster Power Boundaries & Wilcoxon Over-Rejection ($K=22$):** Planning `MDE = 0.057` NDCG@10 assumes `ICC = 0.10, sd = 0.18`; smaller real effects ($\Delta \approx 0.02\text{--}0.03$) risk false negatives on `22 TRAINVAL` repos, and `8 TEST` serves strictly as directional replication. As demonstrated in `simulate_stats.json`, $K=22$ per-repo Wilcoxon signed-rank rejected `7.5%` under $H_0$ (`> 5%`) versus `2.5%` for two-stage cluster bootstrap.
- **Strict Provenance & Terminology Discipline:** All `D-7-01` analyses and `X8` (`file_ppr`) are tagged `EXPLORATORY/POST-HOC` outside Holm adjustment; synthetic pipeline tests carry `[SYNTHETIC]` tags; unavailable/licensing-blocked systems (`CodeQL`, `Joern`, `Semgrep`, `SCIP`, `Understand`, `Sourcetrail`, `OpenGrok`, `aider-chat`) stay marked **`NOT-RUN`** (`§0.5`).

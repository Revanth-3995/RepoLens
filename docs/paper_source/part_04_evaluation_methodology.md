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

# Figure and Table Inventory (`docs/PAPER_SOURCE.md`)

## 1. Figures

### Implemented & Generated Comparative Figures (`docs/paper_source/calc/out/figures/`)

| Figure ID | Paper Caption Draft | Source Script & Output File | Status |
|---|---|---|---|
| **Fig. 1** | Architectural capability scores ($s_{t,d} \in \{0, 0.5, 1\}$) across dimensions `D1`–`D9` for 16 offline code-understanding tools/modes. | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C1_capability_heatmap.png` (`.pdf`) | `DERIVED / GENERATED` |
| **Fig. 2** | Definition-set Jaccard overlap vs. RepoLens across 7 languages and 42 corpus repositories with 95% repo-cluster bootstrap CIs. | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png` (`.pdf`) | `DERIVED / GENERATED` |
| **Fig. 3** | `EXPLORATORY/POST-HOC` per-language mean definition Jaccard vs. RepoLens ($\tau=3$) across 16 `dev` repositories. | `calc_exploratory_summary.py` $\to$ `docs/paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png` | `EXPLORATORY / GENERATED` |
| **Fig. 4** | `EXPLORATORY/POST-HOC` Bland–Altman mean bias and 95% Limits of Agreement (`RepoLens - Baseline`) across `dev` repos. | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png` (`.pdf`) | `EXPLORATORY / GENERATED` |
| **Fig. 5** | Matched-pair indexing time ratios (`RepoLens Full / Baseline`, log scale) with 95% bootstrap CIs across measured corpus subsets. | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C4_speed_ratio_forest.png` (`.pdf`) | `DERIVED / GENERATED` |
| **Fig. 6** | Empirical wall-clock scaling exponents $b$ ($\log_{10} t = a + b\log_{10}\text{LOC}_{\text{code}}$) with 95% OLS CIs across 42 repositories (`7` for `radon`). | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C3_scaling_exponents.png` (`.pdf`) | `DERIVED / GENERATED` |
| **Fig. 7** | `EXPLORATORY/POST-HOC` Amdahl stage share breakdown across 16 `dev` repositories with 95% bootstrap CIs. | `calc_exploratory_summary.py` $\to$ `docs/paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png` | `EXPLORATORY / GENERATED` |
| **Fig. 8** | Break-even query count $Q^*$ required for RepoLens retrieval systems to amortize full Phase 2 or P1 indexing cost vs. repeated `ripgrep` CLI scans (`22 TRAINVAL` repos, `B4` $n=19$). | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C6_retrieval_breakeven.png` (`.pdf`) | `DERIVED / GENERATED` |
| **Fig. 9** | Cost vs. descriptive capability coverage ($\text{CCI}_{\text{eq}}$) and Pareto frontier across 9 measured offline tools/modes. | `calc_capability_and_pareto.py` $\to$ `docs/paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png` (`.pdf`) | `DERIVED / GENERATED` |

### Planned Pre-Registered RQ-B Figures (`ANALYSIS_PLAN.md`, `PENDING-HUMAN-LABELS`)

| Pre-Reg ID | Planned Caption Draft | Generating Module | Status |
|---|---|---|---|
| **F-B1** | End-to-end `NDCG@10` comparison (`B0`–`B8` + `C1`) with 95% two-stage cluster bootstrap CIs. | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B2** | `E4` edge degradation curves (`0%`–`60%` dropout) and cross-resolver (`native`, `naive_name`, `pycg`) sensitivity. | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B3** | `E3` single-kind/leave-one-out and `X2` 8-subset family-grid ablation bars. | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B4** | `E5` stratification (`H2` non-identifier / multi-file interaction contrasts and language strata). | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B5** | `X4` sample-efficiency learning curves (`25%`, `50%`, `75%`, `100%` train repos). | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B6** | `X6` grouped family permutation drop and TreeSHAP / LR gain importance. | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |
| **F-B7** | `E6` candidate pool recall ceiling (`K=20..300`) and `E7` dense-marginal plot. | `repolens exp report --stage final` | `[PENDING-HUMAN-LABELS]` |

---

## 2. Tables

| Table No. | Section | Summary Caption | Primary Data Source |
|---|---|---|---|
| **TABLE 1.1** | §1.5 | Summary of Pre-Registered RQ-B Hypotheses (`H1`, `H1b`, `H1c`, `H2`, `H3_dense`, `H3`, `C1`/`C1b`) | `docs/ANALYSIS_PLAN.md` |
| **TABLE 2.1** | §2.12 | Cross-Family Architectural Capability Overview across 11 tool families | Team docs + Section 5 |
| **TABLE 3.1** | §3.1 | Core Mathematical Notation Summary (full table in Appendix A) | Equations `(1)`–`(15)` |
| **TABLE 3.2** | §3.7 | Declarative Decision-Point and Boundary Rules across 7 languages | `src/repolens/metrics/decision_points.yaml` |
| **TABLE 3.3–3.6** | §3.12 | Authoritative 41-Feature Specifications (`L1–L8`, `C1–C12`, `G1–G14`, `R1–R7`) + code notes | `features/{lexical,graph_features,extractor}.py` |
| **TABLE 4.1–4.2** | §4.3 | Experimental Design Matrices for RQ-A (`IMPLEMENTED+MEASURED`/`EXPLORATORY`) and RQ-B (`PENDING`) | `ANALYSIS_PLAN.md`, `eval/`, `exp/` |
| **TABLE 5.1** | §5.1 | Taxonomy of 16 Offline Code-Understanding Tools and RepoLens Modes | Section 5.1 & `T10` |
| **TABLE 5.2** | §5.2 | Nine-Dimensional Matrix (`D1`–`D9`) & Capability Coverage Index ($\text{CCI}$) sensitivity | `calc_capability_and_pareto.py` |
| **TABLE 5.3** | §5.3 | Tool Applicability Matrix across Languages and Tasks (`Supported` / `NOT-RUN` reasons) | `T10_tool_availability.csv`, `D-7-03` |
| **TABLE 5.4–5.5** | §5.4a | Corpus-Wide (`42`) and `EXPLORATORY` `dev` (`16`) Pairwise Definition Overlap ($\tau=3$) | `eval_symbols_final.json`, `exploratory_dev_summary.json` |
| **TABLE 5.6** | §5.4b | `EXPLORATORY` `dev` Graph Output Volume per KLOC by Language, Kind, and Status | `exploratory_dev_summary.json` |
| **TABLE 5.7** | §5.4c | `EXPLORATORY` `native` vs `naive_name` Call-Resolution Confusion Matrix (`275,103` dev calls) | `exploratory_dev_summary.json` |
| **TABLE 5.8** | §5.4d | `EXPLORATORY` Rank Agreement: `B4`/`B3`/`B2` vs Aider File-PPR `B4a` (`632` queries) | `exploratory_dev_summary.json` |
| **TABLE 5.9** | §5.4e | `EXPLORATORY` Bland–Altman Complexity Dispersion (`RepoLens - Lizard/Radon`) on `16 dev` | `exploratory_dev_summary.json` |
| **TABLE 5.10–5.13** | §5.5 | Efficiency, Per-Lang/Size Stratification, Matched-Pair Ratios with CIs, Log–Log Scaling Exponents | `efficiency_and_scaling.json` |
| **TABLE 5.14** | §5.6 | Plain-Language Three-Column Synthesis (`What is Different / How Different / How Efficient`) | Section 5 consolidated |
| **TABLE 6.1** | §6.1 | `[SYNTHETIC]` Plumbing Sanity Verification of Controls, `E3`, and `E4` | `results/phase4/dev/synthetic_controls.json` |
| **TABLE 6.2–6.4** | §6.1 | Pre-Registered Reporting Templates (`T-B1`–`T-B15`) with `[PENDING]` Cells | `results/phase4/dev/tables/T-B*.csv` |
| **TABLE 7.1–7.9** | App. A–O | Notation (`45` eqs), 41+3 Features, QNames, Fixtures, Confidence, Seeds, 42-Repo Table, Tools, Scripts | `corpus_42_table.json`, `src/`, `calc/` |

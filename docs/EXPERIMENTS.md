# RepoLens Phase 4 Experiments & Statistical Protocol (`repolens.exp`)

This document describes the controlled experiment suite (`E1`–`E7`, `E9`), diagnostic analyses (`X1`–`X7`), two-stage cluster-bootstrap statistical validation, and Task F final-stage preconditions.

---

## 1. Experiment Catalog

| ID | Scope | Purpose | Key Command |
|---|---|---|---|
| `E1` | `TRAINVAL` OOF (primary) + `TEST` (1x final) | Main benchmark: `B6, B7, B6a, B7a` vs `B0–B4a`, Holm tests (`H1, H1b, H1c`), `grade==2` sensitivity, MDE check | `repolens exp e1` |
| `E2` | Structural placebos `C1`, `C1b` | Permutes `x_G` within queries (`C1`, 5 seeds) & across pool+features (`C1b`, 5 seeds) to verify gain is real graph signal | `repolens exp e2` |
| `E3` | Edge-kind ablations (`ALL`, `ONLY_<K>`, `NO_<K>`) | Isolates contributions of `CALLS`, `IMPORTS`, `INHERITS`, `TESTS`, `OVERRIDES` via `kinds:` / `exclude_kinds:` views | `repolens exp e3` |
| `E4` | Incomplete static analysis | Edge dropout (`0%, 20%, 40%, 60%`) + cross-resolver (`native`, `naive_name`, `pycg`) under `P-same` & `P-deploy` | `repolens exp e4` |
| `E5` | Query & repo stratification (`H2`) | Subgroups by `identifier_bearing`, `multi_file`, `category`, `language`, `resolution_quality` tertiles + interaction CIs | `repolens exp e5` |
| `E6` | Pooling vs ranking decomposition | `Pool Recall@{20,50,100,300}`, `C2` (`bm25only` pool), `fixed_pool vs end_to_end`, `unindexed_gold > 30%` sensitivity | `repolens exp e6` |
| `E7` | Dense hybrid (`P1`) | `B8` (`B7+D`) vs `B6d` (`B6+D`) testing marginal graph gain atop pool-only neural cosine features | `repolens exp e7` |
| `E9` | SWE-bench transfer (`P2`) | Zero-shot `B6/B7` evaluation on `<=350 KLOC`, `>=6` non-test SWE-bench Verified Python repos when clones present | `repolens exp e9` |
| `X1–X7` | Comprehensive diagnostics | `X1` all learners (`+lgbm_reg`), `X2` 8-subset grid, `X3` LOLO (`>=3` repos/lang), `X4` learning curves (`25..100%`), `X5` weak aug (`weak=true`), `X6` grouped permutation & gain (with multicollinearity note), `X7` top-10 win/loss casebook | `repolens exp x1-x7` |

---

## 2. Two-Stage Statistical Inference (`src/repolens/exp/stats.py`)

- **Two-stage paired cluster bootstrap** (`10,000` resamples, fixed seed `20260101`): Stage 1 resamples `K` repositories with replacement; Stage 2 resamples `n_r` queries with replacement inside each selected repository. Computes 95% percentile CI and two-sided bootstrap p-value.
- **Repository-level paired tests**: Per-repository mean deltas feed **two-sided Wilcoxon signed-rank p-values** and **Cohen's `d`**.
- **Holm–Bonferroni multiplicity (`alpha = 0.05`)**: Step-down correction across `{H1, H1b, H1c}`.
- **Power / MDE diagnostic (`repolens exp power`) & Monte Carlo calibration (`repolens exp simulate`)**: Estimates clustered Minimum Detectable Effect `MDE_NDCG@10`, emits an explicit caution whenever `MDE > 0.07`, and verifies nominal Type-I error (`~0.05`) under `H0` plus empirical power under planted `H1`.

---

## 3. BUILD/DEV Mode vs Single-Shot FINAL Mode (`Task F`)

By default, all commands run in **BUILD/DEV mode** (`--stage dev`): outputs targeting real paper paths (`results/phase4/tables/`, `results/phase4/FINDINGS.md`) contain `"pending human labels"` until human annotations arrive, while synthetic/simulation/plumbing outputs live strictly inside `results/phase4/dev/` clearly marked `[DEV / SYNTHETIC PLUMBING ONLY — NON-SCIENTIFIC]`.

`repolens exp final-test --final` and `--stage final` **refuse to run** unless all 5 Task F preconditions hold:
1. `bench/FROZEN.lock` exists and matches verified `bench/splits.json::splits_sha256`.
2. `bench/labels/final.jsonl` exists with `>= 100` adjudicated questions (containing `grade == 2` gold functions and passing `kappa >= 0.60` when dual-rater inputs exist).
3. `docs/ANALYSIS_PLAN.md` ends with `SIGNED: <sha256>` matching its body SHA-256.
4. Clean git working tree (`git status --porcelain` empty).
5. Frozen feature schema (`FEATURE_VERSION = 1.0.0`, `feature_schema_hash`) and `O11` pool config (`pool_cap = 300`) match.

Once `repolens exp final-test --final` completes, `results/phase4/final_test.lock` is written to forbid repeat runs on `TEST` unless explicitly overridden with `--unfreeze-with-reason "<reason>"`, which automatically logs to `docs/DECISIONS.md` and `docs/ANALYSIS_PLAN.md`.


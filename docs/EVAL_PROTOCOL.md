# RepoLens Phase 2 Evaluation Protocol (RQ-A)

> [!CAUTION]
> **HELD-OUT INTEGRITY RULE (STRICT)**
> Repositories assigned `eval_role: heldout` in `corpus/manifest.yaml` MUST NEVER be inspected, debugged against, used for fixture creation, or used for tuning resolvers or thresholds.
> - `repolens eval guard` fails if any held-out repo path appears inside `tests/` or `tests/fixtures/`.
> - Resolver development commands refuse held-out repositories unless `--final` is passed explicitly.
> - Gold labels for held-out repositories MUST NOT be created by the agent; `repolens eval sample` emits blind JSONL + HTML annotation packages for human annotators.
> - `ml_split` remains `unassigned` for all repositories throughout Phase 2 (reserved for Phase 3).

---

## 1. Dev / Held-Out Assignment Rule

Every repository in `corpus/manifest.yaml` is deterministically assigned via:

```python
eval_role = "heldout" if (sha256(repo_name + ":repolens-phase2-v1")[0] % 100) < 60 else "dev"
```

Stratified per `primary_language` (`python`, `javascript`, `typescript`, `java`, `go`, `c`, `cpp`), flipping the minimum number of repositories closest to threshold `60` (tie-broken by `repo_name`) so each language has **at least 2 `dev` and at least 3 `heldout`** repositories. Once locked, `eval_role` is frozen.

---

## 2. Definition Matching Rules (H1)

- **Strict match**: normalised kind class (`function-like`: `function`, `method`, `constructor`; `type-like`: `class`, `interface`, `struct`, `enum`, `record`) AND `repo_rel_path` AND `name` AND `start_line` are equal.
- **Lenient match (secondary)**: same normalised kind class, `repo_rel_path`, `name`, and `|start_line_a - start_line_b| <= 1`.
- **Duplicate/overload pairing**: matched one-to-one by `(repo_rel_path, name, start_line)`.

---

## 3. Edge Resolution Classification & Scoring (H1)

For a sampled call site, import, or test edge compared against gold truth:

| Outcome | Condition |
|---|---|
| `CORRECT_RESOLVED` | Provider returns `status = resolved` and single `dst` equals the gold internal node. |
| `WRONG_RESOLVED` | Provider returns `status = resolved` and single `dst` differs from gold target (or gold is non-internal). |
| `MISSED` | Provider returns `status in (unresolved, dynamic)` while gold target is an internal node. |
| `AMBIGUOUS_HIT` | Provider returns `status = ambiguous` and gold internal target appears in `candidates` (top-10). |
| `AMBIGUOUS_MISS` | Provider returns `status = ambiguous` and gold target is NOT in `candidates`. |
| `CORRECT_NONTARGET` | Gold is `EXTERNAL`, `BUILTIN`, or `DYNAMIC` and provider returns `unresolved`/`dynamic` with consistent reason. |

Metrics computed:
- **Resolved precision** = `CORRECT_RESOLVED / (CORRECT_RESOLVED + WRONG_RESOLVED)`
- **Resolved recall** = `CORRECT_RESOLVED / total_internal_gold_sites`
- **Resolved F1**, **Ambiguous rate**, **Candidate Recall@k** (`k in {1, 3, 10}`), **Resolved rate** (`resolved / total`), **Calibration** (precision grouped by `confidence in {high, medium, low}` and `method`).
- **Confidence intervals**: Cluster bootstrap (10,000 resamples, fixed seed `20260101`: resample repositories with replacement, then sites within repository) reporting 95% CIs.
- **Inter-annotator agreement**: Cohen's $\kappa$ on `--overlap 0.25` double-annotated subsets. Scoring flags and refuses unflagged annotation sheets with `> 5%` `CANNOT_DETERMINE`.

---

## 4. Coverage & Timing Definitions (Task A3 / A4)

- **`coverage_all`**: `(files_parsed + files_partial) / files_seen`.
- **`coverage_code`**: `(code_files_parsed + code_files_partial) / code_files_seen`, where `code_files` excludes Tier-0 text files and files skipped due to `.gitignore`, built-in lockfiles, binary extensions, or generated-code rules.
- **`startup_ms`**: Median subprocess wall time to launch Python, import `repolens.cli`, and load all compiled `tree-sitter` grammars.
- **`cold_wall_ms`**: First fresh-subprocess `repolens index` wall time.
- **`warm_median_wall_ms`**: Median wall time across fresh-subprocess repeats `2..N`.
- **Complexity agreement**: Exact-match %, Mean Absolute Error (MAE), and Spearman $\rho$ against `radon` (Python) and `lizard` (multi-language).
- **Scaling regression**: OLS fit of $\log_{10}(\text{time})$ and $\log_{10}(\text{RSS})$ vs $\log_{10}(\text{code KLOC})$ with $R^2$ and 95% confidence band.

---

## 5. Reproducibility Metadata

Every raw evaluation artifact under `results/phase2/raw/` records:
`repolens_commit`, `git_dirty`, `corpus_lock_hash`, `tool_versions`, `os_cpu_ram`, `python_version`, `seed`, and `timestamp`.

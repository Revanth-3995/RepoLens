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

---

## 9. Phase 2 Held-Out Exposure Disclosure & O2-AMENDMENT

Strict exposure log and split integrity across Phases 2–4:
- **Phase 2 development & profiling exposure** (all recorded in `docs/DECISIONS.md`):
  - **Task A2 (`D-2-02`)** macro-neutralisation error classification/before-after counts inspected partial-parse summaries on `doctest` (`dev`, `train`), `cjson` (`heldout`, `weak_only`), and `fmt` (`heldout`, originally `TEST`, now moved to `TRAINVAL fold 4` under `O2-AMENDMENT`).
  - **Task A3 (`D-2-03`)** skip-reason inspection on `httpx` (`heldout`, `train`: 10 binary doc images).
  - **Task A6 (`D-2-05`)** runtime `cProfile` hotspot profiling on `gson` (`heldout`, `train`), `fmt` (`heldout`, moved to `TRAINVAL fold 4`), `rich` (`heldout`, **`TEST`** — CPU timing/hotspot profiling only, no symbol/edge inspection), and `zod` (`heldout`, `weak_only`).
  - **Task F1 (`D-2-06`)** `--jobs` scaling strictly on `dev` repos (`click`, `chi`, `doctest`, `hono`, `picocli`).
- **O2-AMENDMENT & C++ Parse-Quality Exception (`O24`/`O26`) applied prior to Phase 4 human annotation** (`0` TEST questions/labels existed):
  - Replaced `fmt` in `TEST` with `spdlog` (`cpp`, `eval_role=heldout`, `2,651` functions extracted post-`D-2-02`, `60/189` Tier-1 files parsed cleanly, `128` partial files containing `2,575` functions, `clean_parse_rate=0.1899 < 0.2`); moved `fmt` into `TRAINVAL fold 4`. Recorded explicit `clean_parse_exceptions` ledger entry for `spdlog` in `bench/splits.json` (`splits_sha256: b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`, enforced by `verify_test_parse_quality`) and updated `corpus/manifest.yaml`.
  - **C++ Threat to Validity (`O24`/`O26`)**: Heavy macro headers cause low C++ clean parse rates (`spdlog`: `0.1899`) and native C++ call/overload/namespace-alias resolution scores `83.8%` (`31/37 < 85%`) on the expanded fixture suite (`tests/fixtures/resolve/cpp`); C++ Tier-2 resolution is therefore classified as `experimental` in `LANGUAGE_SUPPORT.md` without modifying parser/resolver code on held-out or `TEST` repos.
  - **Full `TEST` Exposure Log (all 8 `TEST` repos, `0` human questions/labels/metrics ever viewed or run)**:
    - `rich`: Phase 2 `cProfile` timing hotspot profiling only (`D-2-05`); zero rules tailored to `rich`.
    - `spdlog`: Phase 2 aggregate `corpus_stats.csv`, pre-amendment inclusion in initial Phase 3 `feature_views_summary.json` / `eval_retrieval_efficiency.json` prior to `O2-AMENDMENT` (purged from rebuilt Phase 3 `TRAINVAL` artifacts in `D-5-12`), and Phase 5 `D-5-13` partial-parse exception check.
    - All 8 `TEST` repos (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer`): indexed cleanly into `bench/dbs/` (`providers=native,naive_name`, Phase 1/2 counts only) plus a transient blind `repolens qa pool --final` smoke check on synthetic/temporary probe queries logged in `bench/test_access.log` and immediately deleted (with zero labels/scores generated or inspected).
- **Blind held-out sample items**: strip `status`, `dst`, `candidates`, `method`, and `provenance` cleanly prior to human annotation (`gold_scores: null`).

---

## 10. Phase 3–4 RQ-B Evaluation Protocol (O1–O15)

1. **Corpus & Split Isolation**:
   - `bench/splits.json` locks 8 `TEST` repos (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer` — all `eval_role=heldout`), 22 5-fold stratified `TRAINVAL` repos (including `fmt` in fold 4), and 12 `weak_only` repos under `splits_sha256`.
   - Every ML, tuning, and efficiency workflow blocks `ml_split=test` repos unless `--final` is passed, which logs an immutable entry to `bench/test_access.log`.
   - `repolens eval guard` fails CI if either `eval_role=heldout` or `ml_split=test` repos appear in `tests/`.
2. **Human-Only Gold Policy**:
   - Models and LLMs never author evaluation questions or relevance judgements. Automated tests use synthetic/fixture repos only (`tests/fixtures/`).
3. **Retrieval Metrics (O6)**:
   - Primary metric: graded `NDCG@10` with exponential gain $(2^{\text{rel}} - 1) / \log_2(\text{rank} + 1)$.
   - Secondary metrics: `MRR` (`rel >= 1` and strict `rel == 2`), `Recall@10`, `Recall@20`, `Precision@5`, `pool_recall`, and `judged@10`.
   - Evaluation settings: primary `end_to_end` (full corpus ranking), secondary `fixed_pool` (reranking within judged pool).
   - Inference: 10,000-resample repository-cluster bootstrap 95% CIs, two-sided paired Wilcoxon signed-rank tests, and Holm-Bonferroni adjustment across baselines.
4. **Offline Dense Model Protocol (O7 & Threat to Validity)**:
   - Optional `[dense]` extra only (`torch` CPU + `sentence-transformers`), never required in core. Candidate models evaluated strictly on `eval_role=dev` TRAIN repos by docstring-first-sentence proxy MRR (`local_files_only=True` at retrieval/eval time), choosing the smallest model within 2 MRR points (0.020) of the best.
   - *Dense Threat to Validity (Task 0.6)*: Code-specific `<150M` HuggingFace candidates were incompatible or unlicenced (`st-codesearch-distilroberta-base` lacked licence metadata; `codet5p-110m-embedding` failed with `AttributeError: CodeT5pEmbeddingConfig.is_decoder`; `jina-embeddings-v2-base-code` failed `find_pruneable_heads_and_indices` under `transformers==5.26.0`; `unixcoder-base` is 504M/unpooled). Consequently `B5`/`B6d`/`B8` rely on general-text `intfloat/e5-small-v2` with `"query: "`/`"passage: "` instruction prefixes, which may under-represent neural code retrieval compared with modern code-native encoders.
5. **Supervised Ranking, Confirmatory Testing & Final Gate (O9–O18, Task F)**:
   - See pre-registered [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md), [RANKING.md](RANKING.md), and [EXPERIMENTS.md](EXPERIMENTS.md). Confirmatory inference uses vectorized two-stage cluster bootstrap (10,000 resamples, `seed=20260101`), per-repo Cohen's `d`, and Holm–Bonferroni correction across `{H1, H1b, H1c}`. Under Monte Carlo null calibration (`22` repos, `8` queries/repo, `ICC=0.10`, `results/phase4/dev/simulate_stats.json`), two-stage cluster bootstrap rejected at `2.5%` whereas per-repo Wilcoxon rejected at `7.5%`; **per-repo Wilcoxon is therefore designated strictly a non-parametric sensitivity check, while two-stage cluster bootstrap confidence intervals and Holm-adjusted bootstrap p-values govern primary statistical inference**. Single-shot `TEST` evaluation is blocked unless all 5 Task F preconditions pass.

# RepoLens Team Runbook: BUILD/DEV Mode to Final Paper & Release

Follow these exact ordered steps once the team is ready to transition from verified `BUILD/DEV` state to `FINAL` publication mode. **Never skip split guards or alter `bench/splits.json` without updating `docs/DECISIONS.md`.**

---

## Step 1: Pre-Freeze Owner Decisions Status (`results/audit/OWNER_DECISIONS.md`)
- **`OD-1`–`OD-4` RESOLVED (`O23`–`O26`):**
  1. `OD-1` (`O23` / `D-5-12`): Authoritative 41-feature definitions restored (`FEATURE_VERSION = 1.0.2`, `feature_schema_hash = 81860d5e8db45b9e`), `x_G` isolated cleanly in `features/graph_features.py`, all 22 `TRAINVAL` caches rebuilt cleanly (`91` runs).
  2. `OD-2` (`O24` / `D-5-13`): `docs/ANALYSIS_PLAN.md:91` matches `bench/splits.json` (`spdlog`), all 8 `TEST` DBs are indexed in `bench/dbs/`, and `spdlog`'s explicit `clean_parse_rate=0.1899` exception is locked in `bench/splits.json` (`b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`).
  3. `OD-3` (`O25` / `D-5-14`): Shuffled feature matrices, `eval_retrieval_efficiency.json`, Phase 4 `dev` closeout & synthetic controls, and `paper/` macros regenerated after `views.py` fix.
  4. `OD-4` (`O26` / `D-5-15`): Go (`36` cases, `88.9%`), C (`34` cases, `91.2%`), and C++ (`37` cases, `83.8%` -> marked `experimental` in `LANGUAGE_SUPPORT.md` & `EVAL_PROTOCOL.md`) fixtures expanded to `>= 25` cases cleanly (`bench/questions/*.yaml` stay `questions: []` for human authoring in Step 4).
- **Remaining Owner Action (`OD-5` before final release/camera-ready):**
  - Set final software license & citation metadata in `LICENSE` and `CITATION.cff`, verify the 15 bibliography entries in `paper/refs.bib` (`paper/REFS_TODO.md`), and run `pdflatex`/`latexmk`, `docker build`, and Playwright on a host with those tools installed.

---

## Step 2: Verify Pre-Indexed DBs (`bench/dbs/`)
All `22` `TRAINVAL` and `8` `TEST` repositories already have up-to-date `repolens.db` snapshots (`O24`). Confirm split & parse-exception integrity before Step 3:
```bash
uv run repolens qa verify-splits
```

---

## Step 3: Phase 2 Held-Out Human Edge Evaluation (`RQ-A`)
1. Open the already-generated blind packs (`results/phase2/heldout_calls_sample.html`, `heldout_imports_sample.html`, `heldout_tests_sample.html`).
2. Annotate with >=25% independent dual-rater overlap; aim for `< 5%` `CANNOT_DETERMINE` and Cohen's $\kappa \ge 0.70$.
3. Score completed JSONL annotations and regenerate Phase 2 artifacts:
```bash
uv run repolens eval score --gold results/phase2/heldout_calls_annotated.jsonl --kind calls --out results/phase2/gold_scores.json
uv run repolens eval report --stage final
```

---

## Step 4: Phase 3 Human QA Question Authoring & Labelling (`RQ-B`)
1. Author **6–10 natural developer questions per repository** across all 30 files in `bench/questions/<repo>.yaml` (`>= 240` questions total, `>= 64` across the 8 `TEST` repos). Follow `docs/BENCHMARK_GUIDELINES.md` categories (`exact_symbol`, `behaviour_how`, `control_flow`, `dependency`, `error_path`, `test_coverage`). **Never inspect `TEST` source code beyond authoring valid natural questions or use any LLM.**
2. Validate & pool candidates blindly (`--final` required when including `TEST` questions):
```bash
uv run repolens qa validate --questions bench/questions --require-nonempty
uv run repolens qa pool --questions bench/questions --dbs bench/dbs --out bench/pool --final
uv run repolens qa label-pack --pool bench/pool/blind_pool.jsonl --out bench/label_pack
```
3. Distribute `bench/label_pack/label_pack.html` to two independent annotators (`rater_a.jsonl`, `rater_b.jsonl`) with overlap, measure agreement, and adjudicate disagreements:
```bash
uv run repolens qa agreement --rater-a bench/labels/rater_a.jsonl --rater-b bench/labels/rater_b.jsonl
uv run repolens qa adjudicate --rater-a bench/labels/rater_a.jsonl --rater-b bench/labels/rater_b.jsonl --out bench/adjudicate
uv run repolens qa label-merge --labels bench/labels/rater_a.jsonl bench/labels/adjudicated.jsonl --out-qrels bench/qrels/qrels.txt --out-audit bench/labels/final.jsonl
uv run repolens qa verify-qrels --qrels bench/qrels/qrels.txt --dbs bench/dbs
uv run repolens qa freeze --out bench/FROZEN.lock
```

---

## Step 5: Experiment `E8` Evidence Validity Audit (`O18`)
After fitting `TRAINVAL` OOF `B7` predictions (`repolens rank train`), run the blind E8 validity audit **strictly on `TRAINVAL` bundles** (25% dual-auditor overlap across 150 sampled bundles -> 188 total reviews):
```bash
uv run repolens audit sample --questions bench/questions --dbs bench/dbs --out bench/audit/sample.jsonl --n 150
uv run repolens audit pack --sample bench/audit/sample.jsonl --dbs bench/dbs --out bench/audit/pack
# Annotate offline HTML forms cleanly, then score:
uv run repolens audit score --audited bench/audit/audited_a.jsonl --overlap bench/audit/audited_b.jsonl --out bench/audit/scores.json
```

---

## Step 6: Sign Pre-Registered Plan & Execute Single-Shot `--stage final`
1. Ensure working tree has zero uncommitted changes (`git status --porcelain` clean) and human labels/locks match Step 4:
```bash
uv run repolens exp sign-plan --plan docs/ANALYSIS_PLAN.md
git add docs/ANALYSIS_PLAN.md bench/ && git commit -m "Freeze human benchmark, E8 audit, and signed analysis plan"
uv run repolens exp check-preconditions
```
2. Verify `ready_for_final: true`, then execute the single-shot final evaluation:
```bash
uv run repolens exp final-test --final
uv run repolens exp run-all --stage final
```

---

## Step 7: Final Paper Compilation, Reproducibility & Release
1. Update `paper/sections/07_results_rqb.tex` by selecting the matching pre-committed outcome prose from `paper/discussion_variants/{positive,mixed,null}.tex` according to `docs/ANALYSIS_PLAN.md` Section 7 rules.
2. Regenerate macros and verify zero pending claims or errors:
```bash
uv run repolens paper numbers
uv run repolens paper check
```
3. Compile the final camera-ready PDF on a machine with LaTeX (`pdflatex`/`latexmk`):
```bash
cd paper && latexmk -pdf -interaction=nonstopmode main.tex
```
4. Export environment manifest, verify checks, and build final non-draft release zip (`O22` verified):
```bash
uv run repolens release export-env
make all-checks
uv run repolens release build --out-dir dist/repolens-1.0.0
```
*(Optional on Docker host: `docker build -t repolens:1.0.0 .`)*

# RepoLens Independent End-to-End Verification Audit (Phases 1–5)

- **Audit Date:** 2026-12-06
- **Workspace:** `c:\Users\REVANTH VISHNU REDDY\Desktop\Repolens` (`git HEAD = 092f56c441fe414c669aff009043e520df0c2207` pre-Part-C; Python `3.13.3`, Windows 11 AMD64, 12 logical CPUs, 16 GB RAM, `uv 0.10.7`)
- **Scientific Lock Integrity:** `bench/test_access.log` verified `0` bytes (`SHA-256 = e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`) both before and after the audit. Zero `TEST`-split questions, labels, or E8 judgments were authored or inspected. `splits.json` (`c8d42d688c4883f2...`) and frozen schema (`1.0.1`, `58a3ada6e322a016`) remain completely untouched.

---

## 1. Executive Verdict

RepoLens Phases 1–5 demonstrate **solid core engineering across ingestion, polyglot tree-sitter AST extraction, typed SQLite graph IR storage, BM25/PPR retrieval, deterministic nested CV, template-grounded evidence generation (`O17`/`O18`), Explorer UI, and machine-checked paper generation**.  

However, **independent verification and negative mutation testing uncovered 5 concrete functional/packaging bugs, 1 security edge case, 2 vacuous/weak guard assertions, and several doc/spec discrepancies** — all of which were honestly documented, cleanly remediated in Part C (for bugs/security/tests/docs) with non-vacuous regression tests, or routed to `OWNER_DECISIONS.md` when involving scientific design choices.

---

## 2. Critical Bugs & Edge Cases Discovered (and Remediated in Part C)

1. **[CRITICAL BUG] No-op Maslov–Sneppen Edge Shuffle (`src/repolens/store/views.py:56`, `D-5-07`)**
   - **Before:** `if u1 in (u2, v2) or v1 in (u2, v1): continue` evaluated `v1 in (u2, v1)` as `True` on every iteration, yielding **`rewired=0`** on both `click` and `chi`. `tests/unit/test_views_v3.py` passed vacuously because it checked degree equality without asserting `rewired_count > 0`.
   - **Part C Fix:** Updated condition to `if u1 in (u2, v2) or v1 in (u2, v2): continue` and added non-vacuous `assert rewired_count > 0` in `tests/unit/test_views_v3.py`. Impact on historical Phase 3 CSVs logged in `OWNER_DECISIONS.md` (`OD-3`).

2. **[HIGH BUG] Precondition Kappa Key Mismatch (`src/repolens/exp/guards.py:159`, `D-5-10`)**
   - **Before:** `evaluate_final_preconditions` read `ag.get("cohen_kappa_weighted", 0.0)` while `compute_inter_rater_agreement` (`qa/benchmark.py`) returns `"weighted_kappa"` / `"cohen_kappa"`. Any dual-rater invocation of `--stage final` preconditions would always see `kappa=0.000` and fail! Also `REPRODUCE.md:45` documented `repolens exp sign-plan` before it was wired into CLI.
   - **Part C Fix:** Read `"weighted_kappa"` first cleanly with backwards-compatible fallbacks, added dual-rater pass/fail assertions to `test_phase4_synthetic_e2e.py`, and exposed `@exp_app.command("sign-plan")` in `src/repolens/exp/cli.py`.

3. **[PACKAGING BUG] Core CLI Crash Without `[rank]`/`[eval]` Extras (`D-5-09`)**
   - **Before:** Importing `repolens.cli` or `repolens.evidence.builder` eagerly triggered `repolens.rank` / `repolens.exp` `__init__.py` -> `lightgbm`, `sklearn`, `numpy`, crashing core-only environments (`ImportError` on blocked extras).
   - **Part C Fix:** Added PEP 562 lazy `__getattr__` modules in `src/repolens/rank/__init__.py` and `src/repolens/exp/__init__.py`, moved optional imports inside CLI handlers (`rank/cli.py`, `exp/cli.py`), and added `tests/unit/test_packaging.py::test_core_cli_imports_without_optional_extras`.

4. **[PAPER MACRO BUG] Real PyCG Micro F1 Scores Marked `PENDING` (`src/repolens/paper/generator.py:214`, `D-5-08`)**
   - **Before:** `eval_pycg_micro.json` uses top-level key `"overall"`, not `"summary_by_provider"`, causing `\RLPycgNatFOne`, `\RLPycgToolFOne`, and `\RLPycgNaiveFOne` in `paper/generated/numbers.tex` to render `\RLpending{pending human evaluation}`.
   - **Part C Fix:** Updated `generator.py` to read `"overall"` (with fallback), regenerated `numbers.tex` (`0.929`, `0.786`, `0.750` -> `64` verified macros, `10` human-pending macros), and added explicit assertions in `tests/unit/test_paper.py`.

5. **[SECURITY EDGE CASE] Windows Drive-Relative UI Path Bypass (`src/repolens/ui/server.py:119`, `D-5-11`)**
   - **Before:** Passing `file=C:secret.txt` bypassed `os.path.isabs` and `..` checks on Windows.
   - **Part C Fix:** Added `ntpath.splitdrive(rel_path)[0]` check returning HTTP `403`, plus `test_ui.py` regression coverage for `"C:secret.txt"` and `"D:\\secret.txt"`.

6. **[GUARD HARDENING] `eval guard` & `O16` AST Lexical Check (`D-5-11`)**
   - **Before:** Mutating `src/repolens/features/lexical.py` with `import repolens.store.views` passed `test_o16` vacuously because `"store"` and `"views"` weren't in `banned_substrings`; `check_heldout_leakage` only checked `corpus/repos/` and `tests/fixtures/` (`not bench/dbs/`).
   - **Part C Fix:** Hardened `tests/unit/test_features.py:109` (`banned_substrings` includes `"store"`, `"views"`) and `src/repolens/eval/corpus.py:142` (`bench[/\\]dbs[/\\]`).

7. **[DOC SYNC] `SCHEMA.md` & `VIVA_QA.md` Precision Fixes**
   - Added missing `PRAGMA cache_size = -64000;` to `docs/SCHEMA.md:11` and updated `docs/VIVA_QA.md:16` to accurately distinguish Node/Edge ID & span CRLF/LF invariance from raw-byte `content_hash`/`graph_hash` behavior (`--incremental` preserves identical `graph_hash`).

---

## 3. Verification Highlights Across Phases 1–5 & Cross-Cutting (`V1`–`V8`)

- **Phase 1:** CLI commands (`index`, `stats`, `export json|graphml`, `symbols`, `doctor`, `bench`) verified across git repo (`click`), folder, single file (`auth.py` -> `repo_rel_path=['auth.py']`), 8 edge cases, `SourceReader` CRLF + UTF-8 byte slicing, FK/WAL/integrity checks, and 210 sampled symbols (`30 x 7` languages).
- **Phase 2:** Schema `v1->v3` migration verified; all 42 corpus commits matched `manifest.lock.json` (`16 dev, 26 heldout`) and deterministic `eval_role` hashes; `AUTO_PARALLEL_MIN_FILES=300` & `.scm` `ParseCache` invalidation proven (`df6047d9d90a06b2 -> b1d8538b2b799b66`); blind samples (`700` calls, `350` imports, `210` tests) verified leak-free; `36/36` Phase 2 `MANIFEST.json` SHA-256 hashes matched; live `repolens eval pycg-micro` reproduced `F1 = 0.928571 / 0.785714 / 0.75`.
- **Phase 3 & 4:** Split SHA-256 lock (`splits.json`) valid, `22` TRAINVAL across 5 disjoint folds, `8` TEST (0 populated DBs prior to `--stage final`; `spdlog` noted in `OD-2`); `30` empty human stubs (0 AI text); 30 tokenizer cases; `(3,0,2)` NDCG@10 exact `0.9558`; full QA pipeline (`validate -> pool -> blind HTML -> agreement -> adjudicate -> merge -> freeze`) verified cleanly on temp fixture with 0 provenance leaks in HTML; inside-fold `StandardScaler` verified excluding held-out `1000.0` outlier; bit-identical repeat `model_hash()` verified for `lr`, `lgbm_gbdt`, and `lgbm_ranker`; label-shuffled control CI `[-0.0875, +0.1473]` spans zero; all 5 precondition gates enforce failure accurately.
- **Phase 5 & Cross-Cutting:** `55` real validated evidence bundles generated across all 7 non-TEST languages with `0` ambiguous-fact violations and `15/15` verified against disk source (`src_mismatches=[]`); `demo_repo` originality confirmed (`0` hash matches, max 5-gram Jaccard `0.0087` vs 42 corpus repos); network-blocked socket run proved zero runtime network calls (`NET_BLOCKED_OK`, `torch_imported=False`); `V7` from-scratch reproduction of `click`, `chi`, and `jansson` matched committed `bench/dbs/` bit-for-bit; offline wheel (`159` files) and draft release zip (`21` files, `0` DB/corpus leaks `O22`) verified; `repro-small` tests ran in `27.48s` (`47.15s` including `doctor`+`version`).
- **Environment-Blocked (`UNVERIFIABLE-HERE`) / Pending Human Inputs (`NOT-APPLICABLE-YET`):** LaTeX PDF compilation (`pdflatex`/`latexmk`), live Playwright UI rendering, and `Dockerfile` container execution cannot run on this host cleanly and are clearly marked; human QA annotations (`final.jsonl`), Phase 2 held-out edge labels, and `E8` real audit judgments remain gated per protocol (`OD-1`..`OD-5`).

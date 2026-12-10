# Phase 6 Documentation & Claim Precision Audit

Phase 6 introduces an **optional, click-triggered GitHub import** inside the product UI (`repolens ui`), disabled under `--offline` / `REPOLENS_OFFLINE=1`. All core indexing, parsing, retrieval, feature extraction, ranker evaluation, evidence bundles, comprehension cards, and local Q&A remain **100% offline** with zero runtime network calls.

## Files Updated for Claim Precision
1. `README.md`:
   - Updated quickstart and bullets to distinguish strictly offline core analysis/retrieval/Q&A (`repolens doctor`, `repolens index`, `repolens retrieve`, `repolens explain`, `repolens ui --offline`) from the optional click-triggered GitHub repository import in the product UI.
   - Documented `repolens ui` (landing page) and `repolens projects list|delete|clear`.
2. `paper/sections/08_results_evidence_ui.tex`:
   - Clarified in Subsection `Multi-Level Cards and Offline Browser UI` that analysis, indexing, retrieval, evidence rendering, and Q&A remain completely offline, while any optional GitHub repository import is strictly user-initiated and disabled under `--offline`.
   - Zero paper metrics, tables, or `paper/generated/numbers.tex` macros were altered.
3. `THIRD_PARTY.md`:
   - Added note for `src/repolens/ask/rules.yaml` and optional GitHub intake using Python stdlib `urllib` + system `git` (zero new third-party dependencies).
4. New Phase 6 Docs:
   - `docs/UI_GUIDE.md`, `docs/UI_API.md`, `docs/SECURITY.md`.

## Frozen Artifacts Verified Unchanged
- `docs/ANALYSIS_PLAN.md` body: unchanged (`a15414e4648695d512024e03e624fd8471a598eb2b647f641f19972e56a0dd9`).
- `bench/splits.json`, `bench/benchmark_repos.json`, `bench/test_access.log`, `bench/questions/`, `bench/labels/`: unchanged.
- `FEATURE_VERSION = 1.0.2` (`81860d5e8db45b9e`), `pool_config_hash = 3e3679f70bbe043d`, `results/phase2..4/`: unchanged.

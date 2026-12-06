# Resolution of Owner Decisions `OD-1`–`OD-4` (`O23`–`O26`)

All four pre-freeze owner decisions (`OD-1`–`OD-4`) raised in the independent audit have been executed cleanly (`docs/DECISIONS.md` `D-5-12`–`D-5-15`) prior to any human question authoring, human edge/QA grading, or `--stage final` execution.

---

## 1. `O23` (Resolves `OD-1`): Authoritative 41-Feature Restoration (`v1.0.2`)
- **Schema Update:** `src/repolens/features/schema.py` bumped to `FEATURE_VERSION = "1.0.2"`, `feature_schema_hash() = "81860d5e8db45b9e"` across exact authoritative family counts: **`x_L` (8)** + **`x_C` (12)** + **`x_G` (14)** + **`x_R` (7)** = **41** (`L6 = query_token_coverage` isolated in `features/lexical.py`; `x_G` isolated in `features/graph_features.py` with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path` inputs; exploratory `file_ppr` kept outside under `X8`).
- **Rebuild:** Rebuilt `results/phase3/features/` and `results/phase3/raw/feature_views_summary.json` across **ALL 22 `TRAINVAL` repos** (`91` runs across `native`, `naive_name`, `degrade:0.25:20260101:random`, `shuffled:20260101`, and Python `pycg`; `199,098` total rows, median `477.13 ms/query`), removing pre-amendment `spdlog` rows cleanly.
- **Verification:** `tests/unit/test_features.py` verifies AST/static `x_L` & `x_G` isolation and all 41 slots on a hand-built typed graph (`5/5` passed).

---

## 2. `O24` (Resolves `OD-2`): `TEST`-Set Indexing, `spdlog` Parse Exception & Pool Smoke Check
- **Indexed DBs:** Indexed all 8 `TEST` repos (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer`) into `bench/dbs/` (`providers = native, naive_name`, Phase 1/2 structural DBs only).
- **`O2-AMENDMENT` & `spdlog` Exception:** After excluding Phase-2 macro-tuned `fmt` (moved to `TRAINVAL` fold 4), `spdlog` (`clean_parse_rate = 0.1899`, `60/189` Tier-1 files parsed cleanly, `2,651` functions extracted, `2,575` inside `128` partial files) is the sole remaining `eval_role=heldout` C++ repo in the 30-repo `[5k, 100k]` benchmark (`nlohmann-json` at `281,996` LOC sits in `weak_only`). Recorded explicit `clean_parse_exceptions` for `spdlog` in `bench/splits.json` (`splits_sha256: b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`), updated `bench/benchmark_repos.json` (`spdlog.clean_parse_rate = 0.1899`), and added `verify_test_parse_quality` + negative test `test_test_split_parse_quality_requires_explicit_exception` (`tests/unit/test_qa.py`).
- **Exposure & Smoke Check:** Disclosed all Phase 2–4 `TEST` exposure (`rich`, `spdlog`, indexing, transient empty-probe pool check) across `EVAL_PROTOCOL.md`, `ANALYSIS_PLAN.md`, `VIVA_QA.md`, and `paper/`. Verified `repolens qa pool --final` on temporary synthetic probes (`8` questions, `90` blind pool rows, `0` leaked scores, temp files deleted, `30/30` `bench/questions/*.yaml` empty).

---

## 3. `O25` (Resolves `OD-3`): Refresh Shuffle-Affected Artifacts & Synthetic Controls
- **Shuffle Verification:** `shuffle_edges_in_memory(..., seed=20260101)` verified across all 7 languages (`click 93.6%`, `chi 94.8%`, `jansson 96.2%`, `express 48.3%`, `hono 98.1%`, `gson 97.7%`, `doctest 94.3%` non-`CONTAINS` edges rewired; `in_deg_ok = True`, `out_deg_ok = True`, `self_loops_added = 0`).
- **Regenerated Artifacts:** Re-ran `repolens eval retrieval-efficiency` (`22` `TRAINVAL` repos cleanly), `repolens eval report --phase 3`, `generate_closeout_report()` (`results/phase4/dev/task0_phase5_closeout.json`), Bernoulli-dropout `E4` + synthetic `planted` (`B6=0.3821 -> B7=0.8984, Delta=+0.5162, C1=0.4052, C1b=0.4185`), `null` (`B6=0.4403 -> B7=0.4227, Delta=-0.0177`), and `label_shuffled` (`B6=0.4211 -> B7=0.4356, Delta=+0.0145`) controls (`results/phase4/dev/synthetic_controls.json`), `repolens exp report --stage dev`, and `repolens paper numbers && repolens paper check` (`0` errors, `0` warnings).

---

## 4. `O26` (Resolves `OD-4`): Expanded `{go, c, cpp}` Resolver Fixtures & C++ Experimental Status
- **Fixtures Expanded:** `go` (`36` semantic edges, `27` calls -> `88.9%`), `c` (`34` semantic edges, `26` calls -> `91.2%`), and `cpp` (`37` semantic edges, `27` calls -> `83.8%`) added to `tests/fixtures/resolve/` + `tests/integration/test_resolver_goldens.py` (`9/9` passed).
- **Support Tier Update:** Because C++ scored `83.8% < 85%` on the expanded semantic fixture suite (namespace aliases, header-decl vs out-of-line overloads), C++ Tier-2 resolution is marked **`experimental`** in `docs/LANGUAGE_SUPPORT.md` and `docs/EVAL_PROTOCOL.md` without modifying parser/resolver code on held-out or `TEST` repos.

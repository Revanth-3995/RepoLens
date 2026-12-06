# Owner Decisions Status (`OD-1`–`OD-5`)

Decisions `OD-1` through `OD-4` have been **RESOLVED** (`O23`–`O26`, `docs/DECISIONS.md` `D-5-12`–`D-5-15`; see [RESOLUTION_OF_OD1-4.md](RESOLUTION_OF_OD1-4.md)) prior to any human question authoring, labeling, or `--stage final` execution. Only **`OD-5`** (legal license/citation + external LaTeX/Docker/Playwright verification) remains open before final camera-ready publication.

---

## OD-1: RESOLVED (`O23` / `D-5-12`) — Exact Authoritative 41 Features (`v1.0.2`, `81860d5e8db45b9e`)
- **Resolution:** Restored every slot across `L1`–`L8` (`8`), `C1`–`C12` (`12`), `G1`–`G14` (`14`), and `R1`–`R7` (`7`) to exact authoritative definitions; isolated `x_G` inside `src/repolens/features/graph_features.py` with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path` fields; preserved `O16` pure lexical isolation; bumped `FEATURE_VERSION = "1.0.2"` (`feature_schema_hash = 81860d5e8db45b9e`); rebuilt all 22 `TRAINVAL` cached feature matrices cleanly (`91` runs).

## OD-2: RESOLVED (`O24` / `D-5-13`) — `TEST`-Set Integrity, `spdlog` Exception & 8 TEST DBs
- **Resolution:** Verified `docs/ANALYSIS_PLAN.md:91` lists `spdlog`; indexed all 8 `TEST` repos (`axios`, `cobra`, `javapoet`, `ky`, `libuv`, `rich`, `spdlog`, `typer`) into `bench/dbs/`; confirmed `spdlog` (`clean_parse_rate=0.1899`, `2,651` functions, `2,575` across `128` partial files) is the sole eligible held-out C++ repo inside the `[5k, 100k]` benchmark quota after macro-tuned `fmt` moved to `TRAINVAL` fold 4 under `O2-AMENDMENT`; locked explicit `clean_parse_exceptions` for `spdlog` in `bench/splits.json` (`splits_sha256: b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`); added regression test `test_test_split_parse_quality_requires_explicit_exception`; documented full `TEST` exposure history; and verified `qa pool --final` cleanly on temporary synthetic queries (`bench/test_access.log`, `30/30` `bench/questions/*.yaml` empty).

## OD-3: RESOLVED (`O25` / `D-5-14`) — Refresh Shuffle-Affected & Synthetic Control Artifacts
- **Resolution:** Verified `shuffle_edges_in_memory` rewires edges with exact degree preservation and zero added self-loops across all 7 languages (`click 93.6%`, `chi 94.8%`, `jansson 96.2%`, `express 48.3%`, `hono 98.1%`, `gson 97.7%`, `doctest 94.3%`); regenerated Phase 3 shuffled feature runs (`91` `TRAINVAL` runs), `eval_retrieval_efficiency.json` (`22` `TRAINVAL` repos cleanly), Phase 4 `dev` closeout + planted/null/label-shuffled controls, and `paper/` macros.

## OD-4: RESOLVED (`O26` / `D-5-15`) — Expanded `{go,c,cpp}` Resolver Fixtures & C++ Experimental Status
- **Resolution:** Kept `bench/questions/*.yaml` empty (`questions: []`) for human authoring (`0` AI text), expanded `tests/fixtures/resolve/{go,c,cpp}` to `36`, `34`, `37` semantic cases (`>= 25` target), measured exact per-language fixture pass rates, and classified **C++ (`83.8% < 85%`) as `experimental`** in `docs/LANGUAGE_SUPPORT.md` and `docs/EVAL_PROTOCOL.md` without modifying parser/resolver code on held-out or `TEST` repos.

## OD-5: OPEN (Before Camera-Ready Release) — Legal Licensing, Bibliography & External Build Host
- **Action Needed Before Publication/Release:**
  1. Replace `"OWNERS TO DECIDE"` in `LICENSE` and `CITATION.cff` with chosen software license (e.g. MIT or Apache-2.0) and final author metadata.
  2. Populate real DOIs/pages/authors for all 15 `TODO-VERIFY` entries in `paper/refs.bib` tracked by `paper/REFS_TODO.md`.
  3. Run `pdflatex`/`latexmk` on `paper/main.tex` (and `docker build -t repolens:0.1.0 .` on a Docker host + Playwright browser smoke check on `repolens demo`) on a machine where those binaries exist.

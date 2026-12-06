# RepoLens Specification Deviations Register (Phases 1–5)

Tracked differences between the phase specifications and the codebase, updated after resolving `OD-1`–`OD-4` (`O23`–`O26`, `D-5-12`–`D-5-15`).

## 1. Logged Architectural Deviations (Accepted in `docs/DECISIONS.md`)
- **`D-1-03` / `P1-14` LF-vs-CRLF `graph_hash`**: `SourceReader` and file `content_hash` operate on raw bytes (`start_byte`/`end_byte`), so changing LF -> CRLF alters raw file byte lengths and `content_hash`, resulting in a different snapshot `graph_hash` (`3041057d...` vs `11845644...`), while Node IDs, Edge IDs, `start_line`, `start_col`, and `qualified_name` remain strictly invariant (`docs/VIVA_QA.md:16`).
- **`D-2-02` / `P2-06` Macro-Neutralised C/C++ Reparse**: Equal-length blanking retry on parse errors without running `gcc -E` preserves exact byte offsets for `SourceReader`.
- **`D-3-01` & `D-4-01` & `D-5-13` Quota Fallback, `O2-AMENDMENT`, and `spdlog` Parse Exception**: Boundary LOC repos (`retrofit` 139 KLOC Java, `yaml-cpp` 104 KLOC C++) fill exact Phase 3 language quotas; `fmt` moved from `TEST` to `TRAINVAL` fold 4 and replaced with `spdlog` (`clean_parse_rate=0.1899 < 0.2`, `2,651` functions extracted, `2,575` in `128` partial files), governed by an explicit `clean_parse_exceptions` entry in `bench/splits.json` (`b58b897e151821a11d9f48fc4f876403a87ec73fb108acf725a37129f0792663`, enforced by `verify_test_parse_quality`).
- **`D-5-01` (`O16`) & `D-5-12` (`O23`) Authoritative 41-Feature Schema (`1.0.2`, `81860d5e8db45b9e`)**: Eliminated prior `1.0.1` slot drift; restored all 41 authoritative slots across `L1`–`L8` (8), `C1`–`C12` (12), `G1`–`G14` (14, isolated in `features/graph_features.py` with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path`), and `R1`–`R7` (7), keeping exploratory `file_ppr` (`X8`) outside frozen columns.
- **`D-5-15` (`O26`) C++ Tier-2 Resolution Experimental Status**: Following expanded fixture evaluation (`37` semantic cases -> `83.8% < 85%`), C++ Tier-2 resolution is explicitly classified `experimental` in `LANGUAGE_SUPPORT.md` and `EVAL_PROTOCOL.md`.
- **`D-5-03` / `D-5-04` UI Graph Renderer & Test Client**: In-repo SVG renderer (`graph.js`); Windows sandbox async socket limitations use `_SyncASGITestClient`.
- **`D-5-05` TeX / Playwright / Docker Build Gaps (`OD-5`)**: Vector figures generated via `matplotlib`; `paper/refs.bib` carries explicit `TODO-VERIFY` annotations; `Dockerfile` marked `UNTESTED`.

---

## 2. Resolved Former Findings & Remaining Benign Items

### Resolved by `O23`–`O26`
- **Former §2A (`P3-07`, Feature Drift `1.0.1`) -> RESOLVED:** All 41 feature slots now match the authoritative specification (`1.0.2`, hash `81860d5e8db45b9e`); `91` `TRAINVAL` caches and Phase 3/4 dev artifacts regenerated.
- **Former §2C (`P2-05`, Go/C/C++ `< 25` Fixture Edges) -> RESOLVED:** Expanded Go (`36`), C (`34`), and C++ (`37`) fixtures; C++ marked `experimental` (`83.8% < 85%`) while Python/JS/TS/Java/Go/C achieve `85.2%`–`100.0%`.
- **Former §2D (`P4-01` `ANALYSIS_PLAN:91` & Missing `TEST` DBs) -> RESOLVED:** `docs/ANALYSIS_PLAN.md:91` accurately specifies `spdlog` + `clean_parse_exceptions`; all 8 `TEST` DBs indexed cleanly into `bench/dbs/`.

### Retained Design Notes
- **`P3-11` Empty Question YAML Stubs:** All 30 `bench/questions/<repo>.yaml` files hold `questions: []` with schema example comments at the top (`0` AI-generated questions).
- **`P3-02` Tokenizer Edge Cases (`afd405e8c9a4`):** `_WORD_CHUNK_RE = re.compile(r"[A-Za-z0-9_]+")` targets ASCII code identifiers and applies the versioned stoplist consistently across corpus and query parsing.

# RepoLens Human Benchmark Construction Guidelines

All retrieval queries and relevance judgements in `bench/` are **strictly human-authored** on real open-source repositories. Automated models, LLMs, or heuristic templates are **never** permitted to author evaluation questions or labels.

---

## 1. Corpus & Split Separation (O1–O2)

- **30 benchmark repositories** across 7 languages (`python`: 5, `javascript`: 4, `typescript`: 4, `java`: 5, `go`: 5, `c`: 3, `cpp`: 4) are frozen in [bench/benchmark_repos.json](../bench/benchmark_repos.json).
- **TEST split (8 repositories)**: Drawn strictly from `eval_role=heldout` (`python`: 2, `javascript`: 1, `typescript`: 1, `java`: 1, `go`: 1, `c`: 1 with >=200 functions, `cpp`: 1) and locked via SHA-256 in [bench/splits.json](../bench/splits.json). **Never** inspect, tune, or run ad-hoc queries against TEST repos unless `--final` is passed (logged to `bench/test_access.log`).
- **TRAINVAL split (22 repositories)**: Partitioned into 5 stratified repo-grouped folds (`0..4`).
- **Weak-only split (12 repositories)**: Excluded from human labelling; reserved exclusively for Phase 3 weak supervision extraction (`repolens qa weak-gen`).

---

## 2. Authoring Questions (`bench/questions/<repo>.yaml`)

- **Target scale**: >= 6–10 natural developer questions per repository (>= 64 TEST questions total across the 8 TEST repos to detect `MDE <= 0.05` NDCG@10 at 80% power).
- **Question categories**:
  - `exact_symbol`: Finding a known API/handler/parser function or class entrypoint.
  - `behaviour_how`: Understanding how a mechanism (retry, validation, serialization, routing) works end-to-end.
  - `control_flow`: Where branching/dispatch/fallback decisions occur.
  - `dependency`: Cross-module callers, callees, or interface implementations.
  - `error_path`: Exception handling, validation rejection, or recovery paths.
  - `test_coverage`: How specific behaviours are tested or asserted.
- **Anti-leakage rule**: Write natural questions describing developer intent without pasting internal line numbers or verbatim AST node IDs.

---

## 3. Blind Candidate Pooling & Grading Rubric (0 / 1 / 2)

1. Run `repolens qa pool` to collect top-`10` hits from `B1`, `B2`, `B3`, `B4`, and `B5`, deduplicate per question, and shuffle candidate order blindly (`system_ranks` stripped into `provenance.private.json`).
2. Annotate via `repolens qa label-pack` (`label_pack.html`):
   - **`2` — Direct evidence / Primary target**: Directly answers the question; contains the exact implementation, entry handler, or key logic requested.
   - **`1` — Supporting / Contextual**: Helpful context (direct caller/callee, shared helper, related overload, or test asserting the behaviour), though insufficient alone.
   - **`0` — Irrelevant**: Unrelated function or coincidental name collision.
3. Measure dual-rater agreement on overlapping items (`repolens qa agreement`, target Cohen's $\kappa \ge 0.70$) and adjudicate disagreements (`repolens qa adjudicate`) before `repolens qa merge` + `repolens qa freeze`.

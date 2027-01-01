# Ask development benchmark

Run from the repository root with the project virtual environment.

```powershell
.\.venv\Scripts\python.exe REPOLENS_PHASE_5_EVIDENCE/benchmarks/run_ask_benchmark.py --output REPOLENS_PHASE_5_EVIDENCE/benchmarks/ask_results_reproduced.json
```

The runner uses the bundled demo and local Typer, Express and Gin copies under
`corpus/repos`, plus the RepoLens `src` and `tests` trees. These local copies
must already exist. No downloads or research split access occur. The RepoLens
index excludes other top-level directories, including the corpus and prior
evidence. All databases and UI state are created in a temporary directory.
Windows may retain temporary files if handles remain open.

## Method

- All 48 original prompts and original ground-truth text come from the Phase 4
  development evidence file. Additional prompts and source anchors are defined
  in the runner. Some additional prompts deliberately repeat wording with a
  different prior symbol to test conversation context. The combined run has
  45 additional cases, including 30 distinct new repository/question pairs
  after removing exact overlaps with the original set.
- `ground_truth_review.md` records the source review of original expectations.
  Additional anchors refer to local source files. Source checks verify the
  selected fragment exists. They do not establish every proposition in an
  answer. The additional set was authored by the benchmark implementer and
  has no independent blinded annotation.
- Each prompt runs through `answer_question` and the real
  `POST /api/v1/ask` ASGI application using TestClient and its CSRF token.
  The API measurement includes serialization and in-process middleware.
  Neither measurement includes browser rendering or network transport.
- Intent is checked against the router vocabulary where specified. Flow and
  overview labels were corrected to the supported vocabulary after the first
  rubric run. Additional checks cover selected evidence terms, conservative
  summary fact groups, missing entities, ambiguity, premise caveats and
  follow-up targets where applicable.
- Citation checks verify that referenced files exist under the indexed root and
  that line numbers are readable. They do not verify that every cited line
  supports the specific claim. Answers with no references have no citation
  check. A passing line check does not demonstrate correct browser navigation.
- `proxy_pass` is the conjunction of the applicable checks. It is **not**
  independently adjudicated answer correctness. Keyword matches can accept
  unsupported or incomplete answers, and paraphrases can fail. In particular,
  architecture, impact, caller/callee completeness, inferred test coverage and
  premise explanations require human review. The 90% correctness target
  cannot be established from the proxy alone.
- Latencies are single observations per prompt, measured around the direct
  call or API request. Index construction and grading are excluded. Percentiles
  use the nearest ranked observation. Measurements include cold effects and
  may vary with machine load. Browser timings belong to browser evidence.

The initial rubric output is retained as `ask_results_initial_rubric.json`.
It predates the final implementation and rubric and is unsuitable for a
controlled before/after accuracy comparison.
The prior corrected-rubric run is retained in `ask_results_combined.json`.
The **final** run is `ask_results_post_grounding.json` and includes all 93
cases in one execution. It records 26/48 original and 28/45 additional proxy
passes in both modes, with zero request errors. The targeted run records the
four focused regression cases separately. See `review_findings.md` for
remaining failures and limitations.
The final run used the corrected intent vocabulary and source-summary checks.
The final combined results also include a separately executed batch of distinct
questions. The merge command is

```powershell
.\.venv\Scripts\python.exe REPOLENS_PHASE_5_EVIDENCE/benchmarks/merge_ask_runs.py REPOLENS_PHASE_5_EVIDENCE/benchmarks/ask_results_final.json REPOLENS_PHASE_5_EVIDENCE/benchmarks/ask_additional_unique.json --output REPOLENS_PHASE_5_EVIDENCE/benchmarks/ask_results_combined.json
```

All aggregate counts are calculated from stored per-question verdicts. The
original Phase 4 aggregate and its historical reviewer judgments are not used
as a baseline accuracy measurement for this rubric.

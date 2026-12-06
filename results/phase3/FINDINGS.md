# RepoLens Phase 3 Findings (RQ-B Groundwork)

Generated strictly from Phase 3 artifacts via `repolens eval report --phase 3`.

## Benchmark & Split Hygiene (O1–O2)
- Selected benchmark repos: 30 across 7 languages
- Frozen TEST repos (heldout): 8 -> axios, cobra, javapoet, ky, libuv, rich, spdlog, typer
- TRAINVAL folds (5-fold): 22 repos; Weak-only: 12 repos

## Retrieval Efficiency (R5)
- Repositories benchmarked: 22
- `B0`: P50=7.338ms, P95=43.489ms, P99=56.48ms (n=990)
- `B1`: P50=0.193ms, P95=1.756ms, P99=3.117ms (n=990)
- `B2`: P50=0.229ms, P95=2.327ms, P99=3.888ms (n=990)
- `B3`: P50=0.48ms, P95=3.225ms, P99=5.668ms (n=990)
- `B4`: P50=44.728ms, P95=425.229ms, P99=469.956ms (n=990)
- `B4a`: P50=13.716ms, P95=119.963ms, P99=140.285ms (n=990)
- `ripgrep_cli`: P50=113.67ms, P95=166.52ms, P99=534.39ms (n=22)

## Human-Annotated Qrels Status
- Evaluated human queries in `eval_retrieval_end_to_end.json`: pending human annotation

## Weak Supervision (P1)
- Total extracted weak pairs (strictly non-test): 2392

## Frozen 41-Feature Extraction Across Edge Views (Task B)
- Extracted 82 view runs (197190 rows), median=212.83 ms/query

## SWE-bench Verified Audit (Task F / P2)
- Total Verified instances: 500; <=100 KLOC repos: 5, instances: 40; meets_p2_threshold=False

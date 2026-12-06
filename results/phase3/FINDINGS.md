# RepoLens Phase 3 Findings (RQ-B Groundwork)

Generated strictly from Phase 3 artifacts via `repolens eval report --phase 3`.

## Benchmark & Split Hygiene (O1–O2)
- Selected benchmark repos: 30 across 7 languages
- Frozen TEST repos (heldout): 8 -> axios, cobra, javapoet, ky, libuv, rich, spdlog, typer
- TRAINVAL folds (5-fold): 22 repos; Weak-only: 12 repos

## Retrieval Efficiency (R5)
- Repositories benchmarked: 22
- `B0`: P50=5.961ms, P95=33.451ms, P99=58.078ms (n=990)
- `B1`: P50=0.191ms, P95=1.76ms, P99=3.237ms (n=990)
- `B2`: P50=0.216ms, P95=1.891ms, P99=4.125ms (n=990)
- `B3`: P50=0.418ms, P95=3.11ms, P99=6.244ms (n=990)
- `B4`: P50=28.211ms, P95=360.245ms, P99=539.904ms (n=990)
- `B4a`: P50=10.66ms, P95=68.53ms, P99=86.292ms (n=990)
- `ripgrep_cli`: P50=176.825ms, P95=568.69ms, P99=635.18ms (n=22)

## Human-Annotated Qrels Status
- Evaluated human queries in `eval_retrieval_end_to_end.json`: pending human annotation

## Weak Supervision (P1)
- Total extracted weak pairs (strictly non-test): 2392

## Frozen 41-Feature Extraction Across Edge Views (Task B)
- Extracted 91 view runs (199098 rows), median=477.13 ms/query

## SWE-bench Verified Audit (Task F / P2)
- Total Verified instances: 500; <=100 KLOC repos: 5, instances: 40; meets_p2_threshold=False

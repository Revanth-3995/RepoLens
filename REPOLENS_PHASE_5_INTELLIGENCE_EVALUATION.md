# Phase 5 intelligence evaluation

## Method

The development benchmark runs 48 historical questions and 45 additional cases across the bundled demo, Typer, Express, Gin and RepoLens. Thirty additional repository/question pairs are distinct from the original set. Some cases repeat wording with different conversation context. Each runs through the direct answer function and an in-process ASGI request with CSRF protection. Index construction is excluded from latency. Browser transport and rendering are excluded.

Ground truth comes from the Phase 4 development question file, inspected local source anchors and additional source-reviewed cases. The additional cases were authored by the implementer and lack blinded independent annotation. Checks cover selected intent, evidence terms, source anchors, selected summary facts, missing entities, ambiguity and follow-up targets where applicable. Readable citation lines do not establish claim support. A proxy pass can accept an incomplete answer and a fail can reflect wording. The 90% semantic correctness goal remains unverified.

## Results

| Set | Direct proxy | ASGI proxy | Direct median / p95 | ASGI median / p95 |
|---|---:|---:|---:|---:|
| Original | 26/48 | 26/48 | 107.03 / 2327.44 ms | 125.58 / 2557.38 ms |
| Additional | 28/45 | 28/45 | 114.23 / 2605.36 ms | 158.28 / 3582.56 ms |

Both paths completed without request errors. Citation readability and contextual checks are reported per case in the benchmark summary. These figures are evidence proxies and cannot be compared directly with historical human judgments. Phase 4 raw responses and manual verdicts also differ, so no controlled accuracy gain is claimed.

The selective review in `REPOLENS_PHASE_5_EVIDENCE/benchmarks/review_findings.md` identifies unresolved dynamic calls, incomplete explanations and remaining false matches. The latest run adds indirect test linkage and source-backed impact, ranking and architecture answers. Some lexical checks still reject these answers. Full source anchors, individual answers and reproducibility instructions are in the local benchmark directory. The archive includes a reduced per-case summary without source excerpts.

## Per-case results

| ID | Repository | Direct proxy | ASGI proxy | Failed direct checks |
|---|---|---|---|---|
| Q01 | demo_repo | Pass | Pass | None |
| Q02 | demo_repo | Pass | Pass | None |
| Q03 | demo_repo | Fail | Fail | summary_facts |
| Q04 | demo_repo | Pass | Pass | None |
| Q05 | demo_repo | Fail | Fail | summary_facts |
| Q06 | demo_repo | Pass | Pass | None |
| Q07 | demo_repo | Pass | Pass | None |
| Q08 | demo_repo | Pass | Pass | None |
| Q09 | demo_repo | Pass | Pass | None |
| Q10 | demo_repo | Pass | Pass | None |
| E01 | demo_repo | Fail | Fail | intent |
| E02 | demo_repo | Pass | Pass | None |
| E03 | demo_repo | Fail | Fail | intent |
| E04 | demo_repo | Fail | Fail | intent |
| E05 | demo_repo | Pass | Pass | None |
| E06 | demo_repo | Pass | Pass | None |
| E07 | demo_repo | Pass | Pass | None |
| E08 | demo_repo | Pass | Pass | None |
| E09 | demo_repo | Pass | Pass | None |
| E10 | demo_repo | Pass | Pass | None |
| E33 | demo_repo | Pass | Pass | None |
| E34 | demo_repo | Pass | Pass | None |
| E38 | demo_repo | Pass | Pass | None |
| E39 | demo_repo | Fail | Fail | intent |
| E40 | demo_repo | Pass | Pass | None |
| E41 | demo_repo | Pass | Pass | None |
| Q11 | typer | Fail | Fail | clarification |
| Q12 | typer | Pass | Pass | None |
| Q13 | typer | Pass | Pass | None |
| Q14 | typer | Pass | Pass | None |
| Q15 | typer | Pass | Pass | None |
| Q16 | typer | Fail | Fail | intent, summary_facts |
| Q17 | typer | Pass | Pass | None |
| Q18 | typer | Pass | Pass | None |
| Q19 | typer | Fail | Fail | summary_facts |
| Q20 | typer | Fail | Fail | summary_facts |
| Q21 | typer | Pass | Pass | None |
| Q22 | typer | Pass | Pass | None |
| E11 | typer | Fail | Fail | intent |
| E12 | typer | Pass | Pass | None |
| E13 | typer | Pass | Pass | None |
| E14 | typer | Fail | Fail | clarification |
| E15 | typer | Pass | Pass | None |
| E16 | typer | Fail | Fail | intent |
| Q23 | express | Pass | Pass | None |
| Q24 | express | Fail | Fail | summary_facts |
| Q25 | express | Fail | Fail | summary_facts |
| Q26 | express | Pass | Pass | None |
| Q27 | express | Fail | Fail | intent, summary_facts |
| Q28 | express | Fail | Fail | summary_facts |
| Q29 | express | Pass | Pass | None |
| Q30 | express | Fail | Fail | intent, summary_facts |
| Q31 | express | Fail | Fail | missing_entity |
| E17 | express | Pass | Pass | None |
| E18 | express | Pass | Pass | None |
| E19 | express | Pass | Pass | None |
| E20 | express | Fail | Fail | evidence_term, missing_entity |
| E21 | express | Pass | Pass | None |
| E22 | express | Fail | Fail | intent |
| E35 | express | Pass | Pass | None |
| E42 | express | Fail | Fail | intent |
| E45 | express | Fail | Fail | intent |
| Q32 | gin | Pass | Pass | None |
| Q33 | gin | Fail | Fail | intent, summary_facts |
| Q34 | gin | Fail | Fail | intent, evidence_term, summary_facts |
| Q35 | gin | Pass | Pass | None |
| Q36 | gin | Fail | Fail | summary_facts |
| Q37 | gin | Fail | Fail | summary_facts |
| Q38 | gin | Pass | Pass | None |
| E23 | gin | Pass | Pass | None |
| E24 | gin | Pass | Pass | None |
| E25 | gin | Fail | Fail | intent, evidence_term |
| E26 | gin | Fail | Fail | intent |
| E27 | gin | Pass | Pass | None |
| E43 | gin | Fail | Fail | intent, evidence_term |
| E44 | gin | Fail | Fail | intent |
| Q39 | repolens | Pass | Pass | None |
| Q40 | repolens | Fail | Fail | summary_facts |
| Q41 | repolens | Fail | Fail | intent, summary_facts |
| Q42 | repolens | Pass | Pass | None |
| Q43 | repolens | Pass | Pass | None |
| Q44 | repolens | Fail | Fail | summary_facts |
| Q45 | repolens | Fail | Fail | summary_facts |
| Q46 | repolens | Fail | Fail | summary_facts |
| Q47 | repolens | Pass | Pass | None |
| Q48 | repolens | Fail | Fail | summary_facts |
| E28 | repolens | Pass | Pass | None |
| E29 | repolens | Pass | Pass | None |
| E30 | repolens | Pass | Pass | None |
| E31 | repolens | Pass | Pass | None |
| E32 | repolens | Pass | Pass | None |
| E36 | repolens | Fail | Fail | summary_facts |
| E37 | repolens | Fail | Fail | summary_facts |

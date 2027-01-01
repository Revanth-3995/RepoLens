# Review of recorded answers

The observations below refer to the final direct answers in
`ask_results_post_grounding.json` and the source review in `ground_truth_review.md`.
They are selective review notes and do not constitute a complete independent
adjudication of every answer.

| Cases | Observation |
|---|---|
| Q01–Q04 | Definitions and direct Python relationships match the bundled source. Q03's proxy fails because the summary uses the qualified module name instead of the expected file spelling. |
| Q05–Q06 | Q05 lists the handler as an indirect caller but omits the demo test. Q06 identifies the resolved test → handler → authorization path and explicitly distinguishes static linkage from runtime coverage. |
| Q07–Q09 | The handler explanation and contextual caller target are supported. The PostgreSQL premise is appropriately unverified, although Redis is not explicitly addressed. |
| Q11, Q17 | The first selects the unrelated `verify_readme` substring. The second asks which `main` is intended. |
| Q19 | The answer lists some unresolved calls but omits the original hook and Rich traceback call from the source-grounded explanation. |
| Q20 | The static complexity ranking differs from the broad Phase 4 expectation. The displayed metric and indexed population matter when adjudicating this case. |
| Q24–Q25 | The answer exposes some unresolved calls for Q24. Q25's summary does not explain the prototype setup and initialization in full. |
| Q27–Q31 | Q27 fails to identify entry points. Q28 gives partial directory dependencies. Q29 identifies unresolved `mixin`, `Object.create` and `app.init` calls. Q30 does not explain routing adequately. Q31 selects an unrelated example for the absent Django adapter. |
| Q32–Q35 | Q32 locates `New`. Q33 and Q34 select unrelated Go symbols. Q35 identifies `http3.ListenAndServeQUIC` as unresolved/dynamic. |
| Q36–Q38 | Complexity and test answers state the static methodology. Q38 describes language and modules, with an image markup fragment in its introduction. |
| Q39–Q43 | Definition lookup works for Q39 and Q42. Q40 provides callers, though its short summary omits several requested examples. Q41 answers an explanation question instead of dependencies. Q43 asks for clarification. |
| Q44–Q46 | Q44 now reports reverse-reachable files within three hops and names representative dependants. Q45 shows the reciprocal-rank accumulation and ordering source lines. Q46 shows resolved cross-directory dependencies with source paths. These answers still need review for completeness. All three fail the lexical summary proxy because it expects particular terms. |
| Q47–Q48 | Q47 appropriately declines to verify OpenAI use. Q48 names discovery and resolution but its short summary does not establish the full orchestration sequence. |

The final run records 26/48 original and 28/45 additional proxy passes in both
direct and ASGI modes. The original set contains eight failed intent checks out
of 40 applicable checks. Each mode has zero request errors.

The proxies can fail a correct answer because of wording or limited summary
space. They can also pass an incomplete answer. No complete semantic accuracy
figure or claim of zero unsupported assertions follows from these results.

# Independent intelligence review

## Scope

Reviewed the Phase 4 development question JSON and current Ask implementation. No gated evaluation data was accessed. Direct backend checks used a freshly indexed copy of the bundled demo with global name fallback disabled. These checks do not establish HTTP or browser accuracy.

## Findings

- Q08 has a concrete follow-up contract failure. Passing the recorded session target ID `bc089143796f6cb2ef6927f77af73830` to `answer_question` with “who calls it?” returned CONCEPT and a not-found result for “calls”. Passing `authorize_request` or its qualified name returned CALLERS with `python.service.handle_api_call` at `python/service.py:13`. Normalize IDs against the current graph before routing, and reject stale IDs.
- The demo call edge resolves with global fallback disabled after the sibling-import correction. The direct answer identifies the actual call site. This checks source evidence rather than a global name guess.
- Q09 returned an unsupported-premise caveat for PostgreSQL. Q47 returned an unsupported-premise caveat for OpenAI. The premise check is lexical and can accept a dependency name appearing only in a comment or docstring. This remains a false-premise risk.
- Q21 and Q31 returned not-found for nonexistent symbols in the demo fixture. This is a targeted negative check, not a run against the original Typer and Express repositories.
- Q29 and Q48 also carry ID-shaped session targets in the original JSON. They need separate checks against their own isolated repository indexes after the ID contract is corrected.

## Limits

The 48-question JSON is a historical backend capture, not an independently graded current run. The report's individual UI verdicts and raw JSON may differ. Do not reuse the historical aggregate as a current accuracy score. Browser and API follow-up behavior require separate verification.

## Correction and retest

The session ID defect was corrected by validating the ID against the current
graph and resolving it to the qualified symbol. Focused tests passed. The live
demo subsequently returned the correct caller for a pronoun follow-up. The
benchmark recorded three successful contextual target checks in each execution
path. Separate API regression tests cover project and conversation isolation.

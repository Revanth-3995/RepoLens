# O21 Usability Pilot Protocol (Optional P2 Study)

- **Design:** Within-subjects counterbalanced (Latin square) offline comprehension study comparing Baseline (`ripgrep` / editor text search) vs.\ RepoLens (`repolens explain`, `repolens ui`, `O17` evidence bundles) across `12` volunteer student/engineer participants on `2` medium `TRAINVAL` repositories (`click` in Python, `chi` in Go). Zero `TEST` split repositories allowed.
- **Duration:** ~25 minutes per participant (`5.0` total moderator hours).
- **Primary Measures:**
  1. Task completion correctness (graded 0/1 against verified ground-truth call/symbol trace).
  2. Time-to-correct-answer (seconds, capped at 360 s per task).
  3. NASA-TLX / SUS-style 5-point Likert confidence & provenance-clarity ratings (`QUESTIONNAIRE.md`).
- **Offline Data Rule:** Participant logs use anonymized participant IDs (`P01..P12`) and store zero personally identifiable data (`CONSENT.md`). Score anonymized session CSV/JSONL via `python docs/usability_pilot/score_pilot.py <sessions.jsonl>`.

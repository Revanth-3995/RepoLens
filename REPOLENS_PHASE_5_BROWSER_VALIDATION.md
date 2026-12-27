# Phase 5 browser validation

## Environment

The in-app browser opened the local Studio in offline mode with isolated data.
The bundled demo was used for live checks. Temporary viewport overrides were
reset after testing. The theme was returned to System. No personal repository
was opened for validation.

## Observed journeys

| Journey | Result |
|---|---|
| Open demo | Passed. Intake indexed the bundled sample and opened Overview. The sample has no declared entry point, so Overview reported none. |
| Ask and follow up | Passed for `Who calls authorize_request?` followed by `Who calls it?`. The answer identified `handle_api_call` and linked the call site. |
| Inspect citation | Passed. A source inspector opened the cited service file and displayed its lines. |
| Filter findings | Passed on the demo. Text filtering changed the total from three to two and the displayed rows matched the filter. |
| Change finding status | Passed on disposable state. Marking one result reviewed updated the displayed status. |
| Generate documentation | Passed for a file preview of the demo service. The document included symbols and source links. The download attempt timed out in the browser tool, so downloaded contents remain unverified. |
| Responsive navigation | Checked at 390×844 and 1024×768. The first mobile Ask capture showed clipped content. A horizontal navigation row and wrapping were added, and the corrected view was inspected. Laptop Explore rendered the layer map. |
| Themes | Examined dark and light Overview and light architecture. The graph canvas retained a dark border in light mode. Its background was changed to a theme token and the corrected view was inspected. |
| Large public repository | Opened an isolated copy of Typer with 784 indexed files and 2,400 functions. Overview and Health & Security rendered. The scan returned 645 production findings. Filtering for DEP-003 returned 69 findings and Next advanced from 1–25 to 26–50. Cold scanning visibly showed a loading state before results appeared. |

## Screenshots

- [Historical Phase 4 Ask baseline](REPOLENS_PHASE_5_EVIDENCE/before/phase4-demo-ask.png)
- [Mobile before correction](REPOLENS_PHASE_5_EVIDENCE/before/demo-ask-390-before-fix.jpg)
- [Mobile after correction](REPOLENS_PHASE_5_EVIDENCE/mobile/demo-ask-390.jpg)
- [Ask on the default viewport](REPOLENS_PHASE_5_EVIDENCE/after/demo-ask.jpg)
- [Laptop Explore](REPOLENS_PHASE_5_EVIDENCE/after/demo-explore-1024.jpg)
- [Light Overview](REPOLENS_PHASE_5_EVIDENCE/light_mode/demo-overview-1440.jpg)
- [Light architecture](REPOLENS_PHASE_5_EVIDENCE/light_mode/demo-architecture-1024.jpg)
- [Dark Overview](REPOLENS_PHASE_5_EVIDENCE/dark_mode/demo-overview-1440.jpg)
- [Typer Overview](REPOLENS_PHASE_5_EVIDENCE/large_repositories/typer-overview.jpg)
- [Typer findings](REPOLENS_PHASE_5_EVIDENCE/large_repositories/typer-findings.jpg)

## Limits and corrections

Live checks did not cover all 26 requested journeys. Large-repository timing
was not measured systematically. Full theme coverage,
browser history, command-palette keyboard behavior, project switching, quiz
persistency and destructive-action dialogs remain unverified in the browser.
Automated tests separately cover API isolation, findings pagination, cache
behavior and legacy routing. The Playwright browser test skipped because its
optional dependency was unavailable.

The first live answer exposed duplicate caller names for multiple call sites.
The answer now counts distinct callers and reports call sites separately.
Findings status overlays return a status string and note separately. The mobile
layout and graph background corrections followed the visual checks above.

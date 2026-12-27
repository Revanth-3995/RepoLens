# Phase 3 browser validation

## Method

Ran `python tests/browser/phase3_browser_probe.py` with installed Microsoft Edge in headless mode and an isolated offline application state. The Playwright package was unavailable and the attempt to install it failed with a PyPI DNS error. Direct browser loopback navigation timed out in the sandbox. The probe therefore loads the application HTML and actual scripts/styles into Edge and bridges local fetch requests to the isolated server through the DevTools protocol. Browser history writes are stubbed because the document has an about:blank origin. This limits coverage of routing, navigation, browser origin protections and native network behavior.

## Observations

The bundled demo indexed and opened successfully. Overview displayed repository metrics and a deterministic summary. Explore rendered the architecture and the file tree. Expanding Python and selecting auth.py displayed the complete 33-line source in the inspector. Ask accepted a question and rendered its result. Ctrl+K displayed the palette and Escape was dispatched. Analyze showed change impact and risk rows. Docs showed its explorer and generator. Learn showed the guided path. The theme manager switched to light and the browser rendered the Ask screen. No runtime exceptions or failed network events were recorded in the successful bridged run.

Intake was inspected at 1920×1080, 1440×900, 1366×768, 1280×800, 1024×768 and 390×844. The reported document scroll widths were 1905, 1425, 1351, 1265, 1009 and 375 pixels respectively. Workspace activities were inspected at 1440×900 in dark mode. The Ask light screenshot was captured at 1440×900. Other theme and viewport combinations remain unverified.

At the sampled workspace states, visible buttons, inputs, selects and links numbered 42 for Overview, 32 for Explore, 45 for Ask, 54 for Analyze, 43 for Docs and 56 for Learn. Counts include shared navigation and depend on the selected file and expanded panels. Phase 2 recorded 206 static Studio controls, which is a different measure and cannot establish a reduction in visible controls. A matched baseline browser measurement remains outstanding.

## Journey coverage

| Journey | Result |
| --- | --- |
| Import, purpose, entry point, source, dependencies | Partial. Indexed demo, opened Overview and selected a source file. Entry-point and dependency traversal not fully exercised. |
| Ask, citation, full file, follow-up | Partial. Submitted a question and clicked its citation. Full source opened. A follow-up was submitted, but its displayed response was not confirmed. |
| Function, callers, relationships, impact | Partial. Explore and Analyze opened. Full function traversal not verified. |
| Finding, source, learning, status | Partial. Analyze risk rows and source visible. Status update not verified. |
| Module documentation and export | Partial. Generated a preview and verified the download produced a Markdown Blob. The actual download was intercepted. |
| File lesson and quiz progress | Partial. Opened the file lesson in Read. Quiz progression not verified. |
| Repository switching | Untested in browser. |
| Offline deterministic workflows | Partial. Demo, navigation and Ask ran with offline server. |
| Legacy deep links | Untested because history is stubbed. |
| Command palette | Partial. Opened with Ctrl+K, dispatched Escape, and selected a file from search results. |

## Evidence and limitations

Screenshots in [REPOLENS_PHASE_3_EVIDENCE](REPOLENS_PHASE_3_EVIDENCE/) include intake, Overview, Explore, source, Ask, light Ask, Analyze, Docs and Learn. Browser screenshots represent the bridged environment. No matched pre-change screenshot was captured. The Phase 2 evidence contains earlier product screenshots and the static control inventory.

The browser probe does not exercise every control, graph expansion, live GitHub, live local AI, file upload, browser Back/Forward, or real network failure handling. Finding status controls were visible, but mutation was unverified.

## Extended checks

The demo run clicked a citation and observed the source file, selected a file from the command palette, and opened the file lesson in the Read tab. Documentation generation exposed a Markdown download and its click produced a 1,147-byte Blob. The probe prevented the actual download. A follow-up was submitted, but the probe did not confirm its displayed response. Finding status buttons were visible, but status mutation remains unverified.

The `--large` run copied the Typer index into isolated state and opened Overview, Explore, Ask, Analyze, Docs and Learn in Edge. The index contained 784 files, with 476 displayed in the filtered Explorer. The Docs view showed 784 entries and generated a 5,461-byte Markdown Blob. The demo-specific auth.py selection did not match this repository, so its citation and palette checks do not establish successful selection for Typer. No runtime exceptions or failed network events were recorded. Large screenshots are in [the large evidence directory](REPOLENS_PHASE_3_EVIDENCE/large/).

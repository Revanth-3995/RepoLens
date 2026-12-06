# Usability Pilot Tasks (`TRAINVAL` Repositories Only)

## Task Set A (`click` — Python)
1. Trace which function normalizes CLI parameter environment variable prefixes and identify one direct caller (`Function Card` / `Search`).
2. Inspect a multi-hop command dispatch path between context setup and callback invocation (`Evidence Bundle` / `Graph Neighbourhood`), noting whether each hop is `EXTRACTED_FACT` or `STATIC_INFERENCE`.

## Task Set B (`chi` — Go)
1. Identify the highest fan-in middleware/router helper symbol in `chi` and state its cyclomatic complexity (`Module/Project Card`).
2. Locate an unresolved or ambiguous interface call site (`Next/ServeHTTP`) and verify why static analysis cannot resolve a unique target (`Source Inspector` + `Evidence Bundle`).

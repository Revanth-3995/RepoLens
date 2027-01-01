# Phase 5 feature mapping

Feature IDs follow the Phase 2 inventory and Phase 3 mapping. Verification describes the actual scope of checks.

| Feature | Previous location | Final location and access | Status | Integration | Verification |
|---|---|---|---|---|---|
| F-01 Polyglot indexer | CLI and intake | Open Repository or CLI | Retained | Automatic indexing | Demo and API tests |
| F-02 Website and docs hub | /, /docs | Landing and /docs | Retained | Studio entry links | ASGI routes |
| F-03 Folder and ZIP upload | Intake cards | Open Repository upload | Retained | Intake jobs | Existing tests |
| F-04 Local folder or file | Intake cards | Open Repository local path | Retained | Intake jobs | Existing tests |
| F-05 GitHub import | Intake cards | Open Repository GitHub | Retained | Intake and offline guard | Existing tests |
| F-06 Project registry | Recent projects and top selector | Repository switcher and intake | Retained | Project-scoped state | API isolation tests |
| F-07 Contextual Q&A | Ask | Ask and source actions | Improved | Contextual follow-ups | Live demo and benchmark |
| F-08 Saved chats and export | Ask | Ask conversation actions | Retained | Saved chats and export | API isolation tests |
| F-09 Hybrid search | Search tab | Ask search and Ctrl+K | Retained | Contextual search | Static and API checks |
| F-10 Dense vectors | Search configuration | Optional retrieval configuration | Retained | Optional backend | Not independently verified |
| F-11 Learned ranking | Search configuration and CLI | Optional ranking configuration | Retained | CLI and retrieval | Not independently verified |
| F-12 Evidence bundles | Ask and bundle endpoint | Ask evidence and source | Retained | Source inspection | Live citation navigation |
| F-13 Comprehension cards | Cards tab | Overview and Explore | Retained | Contextual actions | Demo and API tests |
| F-14 Dependency graph | Graph tab | Explore graph | Retained | Source inspection | Static checks |
| F-15 Source inspector and tree | Explorer panes | Explore and source peek | Improved | Shared source actions | Live source inspection |
| F-16 Wiki and TechDocs | Wiki | Docs explorer | Retained | Document source links | Live navigation |
| F-17 Documentation generation | Docs tab | Docs generator | Improved | Contextual file and function targets | Live file preview and API tests |
| F-18 Architecture and flows | Architecture tab | Explore architecture | Retained | Explore and source | Existing tests |
| F-19 Impact, diff and staleness | Impact and status | Analyze impact and changes | Retained | Contextual source actions | Existing tests |
| F-20 Health and security rules | Improve | Analyze Health & Security | Improved | Scoped search, status, pagination | Live status and API tests |
| F-21 Guided paths and lessons | Learn and Read | Learn path and lessons | Improved | Production-first recommendations | Focused tests |
| F-22 Adaptive practice | Practice | Learn practice | Retained | Project progress | Existing tests |
| F-23 Interview and glossary | Interview | Learn interview and glossary | Repaired | Learn resources | Existing API tests |
| F-24 Design and concept notes | Design | Learn design and notes | Repaired | Learn resources | Existing API tests |
| F-25 Optional local AI | AI configuration | Settings local AI | Retained | Optional loopback service | Existing security tests |
| F-26 Legacy API | Legacy HTTP routes | Legacy routes | Retained | Compatibility redirects | API redirect test |
| F-27 Research suite | CLI | Research CLI | Retained | Separate research tooling | Optional dependencies incomplete |

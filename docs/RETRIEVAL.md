# RepoLens Retrieval Architecture (`repolens retrieve` & `repolens features`)

RepoLens Phase 3 establishes deterministic, offline, LLM-free code retrieval baselines (`B0`–`B5`), a unified 41-feature candidate matrix (`repolens features`), human benchmark tooling (`repolens qa`), and the RQ-B evaluation harness (`repolens eval retrieval`).

---

## 1. Retrieval Universe (`src/repolens/retrieve/universe.py`)

- Every indexed document corresponds **strictly** to a `NodeKind.FUNCTION` node (functions, methods, constructors); directories, files, classes, and external nodes are excluded from retrieval outputs.
- **External Document ID**: `<repo>@<commit_short>:<repo_rel_path>:<qualified_name>:<start_line>`.
- **Verified Function Bodies**: Function body text is sliced cleanly from disk using `SourceReader` byte ranges (`[start_byte:end_byte]`) with per-file raw-byte `content_hash` verification.

---

## 2. Deterministic Code-Aware Tokenizer (`src/repolens/retrieve/tokenizer.py`)

- Splits identifiers across `snake_case`, `camelCase`, `PascalCase`, `kebab-case`, acronym boundaries (`HTMLParser` -> `html`, `parser`), and digits (`V2` -> `v`, `2`).
- Applies a deterministic pure-Python Porter stemmer (`porter_stem`) alongside explicit stop-lists (`stoplists.json`) separating:
  1. English function words (`english`)
  2. Language-specific syntactic keywords (`languages.<lang>`)
  3. Query-side natural-question stopwords (`query_stop`)
- Maintains an exact unsplit lowercased identifier channel (`__exact_<ident>`) alongside stemmed tokens and locks both under `tokenizer_hash` (`sha256[:16]`).

---

## 3. Baseline Systems (`B0`–`B5`) & Stable Tie-Breaking

Every ranking sorts by `(-round(score, 12), doc.node_id)` and emits standard 6-column TREC runs (`rank` `1..K`).

- **`B0` (`exact_match`)**: Exact function/qualified name, identifier overlap, and body literal matching.
- **`B1` (`flat_bm25`)**: Robertson-Walker BM25 (`k1=1.2, b=0.75`) over concatenated `(filepath, identifier, docstring, body)` text.
- **`B2` (`bm25f`)**: Fielded BM25F over 4 weighted fields (`identifier=3.0`, `docstring=2.0`, `filepath=1.5`, `body=1.0`), persisted atomically per `(graph_hash, tokenizer_hash)` inside `<out>/retrieval_cache/`.
- **`B3` (`bm25f_1hop`)**: Normalised `B2` boosted by weighted 1-hop typed neighbors (`CALLS=1.0`, `INHERITS/IMPLEMENTS=0.8`, `IMPORTS=0.5`, `REFERENCES=0.4`, `TESTS=0.2`).
- **`B4` (`bm25f_ppr`)**: Normalised `B2` blended with Personalized PageRank (`alpha=0.85`, `beta=0.35`) over the typed function graph seeded by top-`20` `B2` hits (`edge_view`-respecting).
- **`B4a` (`aider_file_ppr`)**: Aider-style file-graph Personalized PageRank seeded by file-level `B2` mass and projected back onto functions.
- **`B5` (`dense_local`, optional `[dense]`)**: Cosine similarity over L2-normalised local sentence-transformer embeddings (`local_files_only=True` during retrieval and evaluation).

---

## 4. Candidate Pool (`src/repolens/retrieve/pool.py`)

For each query, `build_candidate_pool` merges the top-`100` `B2` hits, top-`100` `B0` hits (and top-`50` `B5` hits if built), then expands deterministically up to `2` undirected hops capped at `M=300` candidates, frozen under `pool_hash`.

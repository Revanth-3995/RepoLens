# RepoLens Technical Glossary

- **A5 Pool:** Enlarged deterministic candidate pool (`K <= 300`) combining BM25F top-100, BM25 top-50, exact symbol matches, and `<= 2`-hop structural neighbours (`docs/RETRIEVAL.md`, `O11`).
- **`B0`–`B4a`:** Unsupervised offline retrieval systems: `B0` (`ripgrep`), `B1` (`BM25`), `B2` (4-field `BM25F`), `B3` (`BM25F + 1-hop`), `B4` (`BM25F + function PPR`), `B4a` (`Aider-style file PPR`).
- **`B5`:** Dense retrieval baseline (`intfloat/e5-small-v2`, CPU `local_files_only=True`).
- **`B6` / `B7` / `B8`:** Supervised learning-to-rank systems: `B6` (`x_L + x_C + x_R`, zero graph features after `O16`), `B7` (`x_L + x_C + x_R + x_G`, full typed graph), `B8` (`B7 + dense_cosine`). `B6f`/`B7f` are exploratory `X8` variants adding `file_ppr`.
- **`C1` / `C1b` / `C2`:** Placebo and expansion controls (`C1`: within-query `x_G` permutation; `C1b`: pool-wide `x_G` permutation; `C2`: fixed `bm25only` pool scoring).
- **`E8` (`O18`):** Stratified out-of-fold human validity audit over 150 `O17` evidence bundles with 25% dual-auditor overlap, reporting Wilson + cluster bootstrap CIs and Cohen's $\kappa$.
- **`EXTRACTED_FACT` vs `STATIC_INFERENCE`:** Strict `O17` provenance tags separating direct syntactic/local-binding extractions from heuristic fallbacks or statistical ranker attributions.
- **`graph_hash`:** Deterministic SHA-256 digest of canonicalized SQLite Graph IR nodes, edges, and metadata (`root_path` excluded for cross-machine invariance).
- **MDE:** Minimum Detectable Effect in `NDCG@10` computed under clustered repository variance (`ICC`, `n_repos`, `queries_per_repo`, Holm-Bonferroni $\alpha$).
- **`O16` / `O23`:** Feature purity & specification restoration fixes: `O16` isolated `x_L` (`L1..L8`) in `repolens/features/lexical.py` and restored `L6` to `query_token_coverage`; `O23` (`D-5-12`) restored all 41 authoritative slots (`FEATURE_VERSION = 1.0.2`, hash `81860d5e8db45b9e`) and physically isolated `x_G` (`G1..G14`) in `repolens/features/graph_features.py` with zero `loc`/`cyclomatic`/`CONTAINS`/`file_path`.
- **`O22`:** Redistribution hygiene rule guaranteeing zero source code or raw snippets from analyzed corpus repositories ship in wheels or release bundles.
- **`O24` / `O26`:** `TEST`-set C++ parse-quality exception ledger (`spdlog` `0.1899` in `bench/splits.json`, `verify_test_parse_quality`) and `experimental` classification of C++ Tier-2 resolution (`83.8% < 85%` on expanded 37-case fixture suite).
- **`Tier 0` / `Tier 1` / `Tier 2`:** Analysis honesty tiers: `Tier 0` (file/LOC metadata only), `Tier 1` (Tree-sitter AST extraction across 7 languages), `Tier 2` (resolved dependency edges via pluggable providers).
- **`TRAINVAL` / `TEST` / `WEAK`:** Cryptographically locked benchmark split roles (`22` 5-fold CV repos / `8` held-out sealed test repos / `12` auxiliary weak-supervision repos).

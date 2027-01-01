## 3.10 Retrieval Systems and Code-Aware Tokenization (`src/repolens/retrieve/`)

While the offline Graph IR (`GraphIR`) captures structural definitions and relationships, natural-language queries and identifier-based lookups must bridge surface text and typed graph topology. RepoLens implements a deterministic retrieval subsystem (`src/repolens/retrieve/`) spanning code-aware tokenization, six unsupervised lexical/graph baselines (`B0`, `B1`, `B2`, `B3`, `B4`, `B4a`), and one offline dense embedding baseline (`B5`).

### Deterministic Code-Aware Tokenization and Universe Definition

The retrieval universe $\mathcal{D}(R)$ (`build_retrieval_universe`, `src/repolens/retrieve/universe.py`) consists exclusively of `NodeRecord` entries with $\kappa_V(v) = \text{FUNCTION}$. Each document $d \in \mathcal{D}(R)$ receives a deterministic external identifier:
$$
\text{doc\_id}(v) = \text{repo} \mathbin{\|} \text{"@"} \mathbin{\|} \text{repo\_rel\_path} \mathbin{\|} \text{":"} \mathbin{\|} \text{name}(v) \mathbin{\|} \text{":"} \mathbin{\|} \text{start\_line}(v) \tag{16}
$$
where `doc_id` binds text fields (`identifier_text`, `docstring`, `repo_rel_path`, `body`) directly to the underlying node `node_id` (`NodeRecord.id`).

Tokenization (`tokenize_code_text`, `src/repolens/retrieve/tokenizer.py`, `_TOKENIZER_VERSION = "1.0.0"`) transforms raw strings deterministically without external NLP runtimes:
1. **Chunking and subtoken splitting:** `_WORD_CHUNK_RE` (`[A-Za-z0-9_]+`) extracts alphanumeric runs; snake/kebab delimiters split via `_`, and `_SUBTOKEN_RE` (`[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+`) decomposes `camelCase`, `PascalCase`, acronym boundaries (e.g., `HTTPServer` $\rightarrow$ `http`, `server`), and numeric spans.
2. **Case folding and stop-list filtering:** Tokens are lowercased and filtered against three frozen lists in `src/repolens/retrieve/stoplists.json` (`english`, `query_stop` for question words when `is_query=True`, and per-language/union keyword lists).
3. **Pure-Python Porter stemming:** `porter_stem` executes steps 1a–5b on alphabetic tokens of length $\ge 3$. Cache invalidation keys on `get_tokenizer_hash()` $=\text{SHA-256}(\text{"1.0.0"}:\text{SHA-256}(\text{stoplists.json}))_{[:16]}$.

Separately, `extract_exact_identifiers` retains unsplit alphanumeric identifiers matching `_EXACT_IDENT_RE` (`[A-Za-z_][A-Za-z0-9_]*`) in lowercase for exact matching.

### Lexical Baselines (`B0`, `B1`, `B2`) and Fielded Scoring

Let $N = |\mathcal{D}(R)|$ denote the function universe cardinality and $\text{df}(t)$ the document frequency of stem $t$. Across all BM25 variants (`src/repolens/retrieve/bm25.py`), RepoLens uses the non-negative Robertson–Spärck Jones IDF variant (`bm25.py:63,334`):
$$
\text{IDF}(t) = \ln\!\left(\frac{N - \text{df}(t) + 0.5}{\text{df}(t) + 0.5} + 1.0\right) \tag{17}
$$
and a sublinear query term-frequency factor $w_q(t) = 1.0 + \ln(1 + (\text{qtf}(t) - 1))$ when $\text{qtf}(t) > 1$ (and $1.0$ otherwise).

**Baseline `B0` (`score_b0_exact`, Exact Symbol / Identifier / Regex Match):** Matches stripped lowercase query string $q_{\text{low}}$ and exact query identifiers $T_{\text{ex}}(q)$ (`len >= 2`) against `doc.name`, `doc.qualified_name`, `doc_exact_idents`, and `doc.body` using fixed additive tiers: $+100.0$ for exact match on `name` or `qualified_name`, $+40.0$ for substring in `qualified_name`, $+30.0$ for substring in `name`, $+25.0$ per exact query identifier matching `name` or `qualified_name`, $+5.0$ per identifier overlap with `doc_exact_idents`, $+1.5$ per body substring hit if prior identifier checks were zero, or $+1.0$ for an escaped literal regex match in `doc.body` when $T_{\text{ex}}(q) = \emptyset$. (`score_b0_exact` in `bm25.py:201-250`).

**Baseline `B1` (`score_b1_bm25`, Unfielded Flat BM25):** Flattens all four document fields (`identifier`, `docstring`, `filepath`, `body`) into a bag of stems of length $\text{dl}(d)$ with corpus average length $\overline{\text{dl}}$, scoring with frozen parameters $k_1 = 1.2$, $b = 0.75$:
$$
S_{\text{B1}}(q, d) = \sum_{t \in q} \text{IDF}(t)\, w_q(t) \, \frac{\text{tf}(t, d)\,(k_1 + 1)}{\text{tf}(t, d) + k_1\left(1 - b + b\,\frac{\text{dl}(d)}{\overline{\text{dl}}}\right)} \tag{18}
$$

**Baseline `B2` (`score_b2_bm25f`, Fielded BM25F):** Maintains separate inverted postings over four fields $\mathcal{F} = \{\text{identifier}, \text{docstring}, \text{filepath}, \text{body}\}$ with frozen field weights $w_f \in \{3.0, 2.0, 1.5, 1.0\}$ (`DEFAULT_FIELD_WEIGHTS`, `bm25.py:24-29`) and length-normalization parameters $b_f = 0.75$ for all $f \in \mathcal{F}$:
$$
\widetilde{\text{tf}}(t, d) = \sum_{f \in \mathcal{F}} w_f \cdot \frac{\text{tf}_f(t, d)}{1 - b_f + b_f \, \frac{\text{dl}_f(d)}{\overline{\text{dl}}_f}} \tag{19}
$$
Combined with $\text{df}_{\cup}(t) = |\bigcup_{f \in \mathcal{F}} \{d : \text{tf}_f(t,d) > 0\}|$ and $k_1 = 1.2$:
$$
S_{\text{B2}}(q, d) = \sum_{t \in q : \text{df}_{\cup}(t) > 0} \text{IDF}_{\cup}(t)\, w_q(t)\, \frac{\widetilde{\text{tf}}(t, d)}{k_1 + \widetilde{\text{tf}}(t, d)} \tag{20}
$$
where `RetrievalIndex.load_or_build` caches indices in `.idx.pkl.gz` keyed by `(graph_hash, tokenizer_hash)` (`bm25.py:151-193`). *(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:49` lists an older nomenclature mapping `B0=ripgrep, B2=BM25_symbol, B3=BM25F, B4a=BM25F+TypedPageRank`; throughout all frozen `src/repolens/retrieve/systems.py` code, `B0=exact_match`, `B1=flat_bm25`, `B2=bm25f`, `B3=bm25f_1hop`, `B4=bm25f_ppr`, and `B4a=aider_file_ppr`.)*

### Graph-Expanded and PageRank Retrieval (`B3`, `B4`, `B4a`)

`FunctionGraphAdj.build` (`src/repolens/retrieve/systems.py:55-203`) constructs an undirected weighted function graph adjacency $W^{\text{fn}} \in \mathbb{R}_{\ge 0}^{N \times N}$ over `GraphIR` edges excluding `CONTAINS`, weighting by edge kind (`DEFAULT_EDGE_WEIGHTS`, `systems.py:13-20`):
`CALLS` $1.0$, `INHERITS` $0.8$, `IMPLEMENTS` $0.8$, `IMPORTS` $0.5$, `REFERENCES` $0.4$, `TESTS` $0.2$. Class-level `INHERITS` and `IMPLEMENTS` edges are projected onto pairs of same-named methods between subclass and superclass (`systems.py:167-176`). Note two code behaviors relative to earlier prose descriptions: (1) `FunctionGraphAdj` indexes all non-`CONTAINS` edges with both endpoints in $\mathcal{D}(R)$ (`dst` resolved; unresolved targets are absent, and no $1/c$ ambiguous splitting is applied in `FunctionGraphAdj.build`), and (2) `B3` adds a direct 1-hop neighbor average rather than a $\gamma^d$ multi-hop decay. Let $\tilde{S}_{\text{B2}}(q, d) = S_{\text{B2}}(q, d) / \max_{d'} S_{\text{B2}}(q, d')$ denote max-normalized `B2` scores (`0` if all zero).

**Baseline `B3` (`score_b3_1hop`, BM25F + 1-Hop Neighborhood Boost):** Taking the top-$100$ `B2` seeds $\mathcal{S}_{100}(q)$ sorted by $(-\tilde{S}_{\text{B2}}(q, u), \text{node\_id}(u))$, each candidate $v$ accumulates a weighted average of neighbor seed scores with frozen boost weight $\lambda = 0.25$ (`systems.py:316-342`):
$$
S_{\text{B3}}(q, v) = \tilde{S}_{\text{B2}}(q, v) + \lambda \, \frac{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}\, \tilde{S}_{\text{B2}}(q, u)}{\sum_{u \in \mathcal{S}_{100}(q) \cap N(v)} W^{\text{fn}}_{uv}} \tag{21}
$$

**Baseline `B4` (`score_b4_ppr`, BM25F + Typed Function Personalized PageRank):** Selects the top $k_{\text{seed}} = 20$ `B2` seeds (`systems.py:350`; *discrepancy note*: `paper/sections/05_retrieval_and_features.tex:7` describes top-10 seeds, whereas frozen `score_b4_ppr` sets `k_seed=20` while `G1–G3`/`G10` in feature extraction use top-10 seeds and `G12` matches `score_b4_ppr` with top-20 seeds). Normalizing $\tilde{S}_{\text{B2}}$ over the seed set yields personalization vector $p \in \Delta^{N-1}$. Let $d_u = \sum_v W^{\text{fn}}_{uv}$, $\mathcal{Z} = \{i : d_i \le 0\}$ be dangling nodes, and $\alpha = 0.85$. Power iteration (`_run_power_ppr`, `systems.py:264-295`, $T_{\max} = 40$, $\varepsilon = 10^{-7}$) updates:
$$
r^{(t+1)}_v = \left(1 - \alpha + \alpha \sum_{i \in \mathcal{Z}} r^{(t)}_i\right) p_v + \alpha \sum_{u \notin \mathcal{Z} : (u,v) \in E} \frac{W^{\text{fn}}_{uv}}{d_u}\, r^{(t)}_u \tag{22}
$$
stopping when $\|r^{(t+1)} - r^{(t)}\|_1 < 10^{-7}$. With max-normalized PPR score $\tilde{r}(v) = r_v / \max_{v'} r_{v'}$ and $\beta = 0.35$:
$$
S_{\text{B4}}(q, v) = (1 - \beta)\, \tilde{S}_{\text{B2}}(q, v) + \beta\, \tilde{r}(v) \tag{23}
$$

```
Algorithm 3: Personalized PageRank Retrieval over Typed Function Graph (score_b4_ppr)
Input: RetrievalIndex index, FunctionGraphAdj adj, query_text q,
       k_seed=20, alpha=0.85, beta=0.35, max_iter=40, tol=1e-7
Output: Deterministic map scores: doc_idx -> float

1. raw_b2 <- index.score_b2_bm25f(q)
2. norm_b2 <- max_normalize(raw_b2)
3. top_seeds <- sort_desc_then_node_id(norm_b2)[:k_seed]
4. p <- normalize_seed_vector(top_seeds, len(index.docs))  // uniform if all 0
5. r <- copy(p)
6. dangling <- {i : adj.undir_deg_sum[i] <= 0}
7. For iter = 1 .. max_iter:
     dang_mass <- sum(r[i] for i in dangling)
     nxt <- [(1 - alpha + alpha * dang_mass) * p[i] for i in 0..N-1]
     For each u with adj.undir_deg_sum[u] > 0:
       If r[u] <= 1e-12: continue
       share <- alpha * r[u] / adj.undir_deg_sum[u]
       For (v, w) in adj.undir_adj[u]:
         nxt[v] <- nxt[v] + share * w
     diff <- sum(|nxt[i] - r[i]| for i in 0..N-1)
     r <- nxt
     If diff < tol: break
8. ppr_norm <- max_normalize(r)
9. Return {i : (1 - beta)*norm_b2[i] + beta*ppr_norm[i] > 0}
```
*Complexity of Algorithm 3:* $O(N \log k_{\text{seed}} + T_{\max}(N + |E_{\text{fn}}|))$ time and $O(N + |E_{\text{fn}}|)$ space, where $|E_{\text{fn}}|$ is the count of undirected function-graph adjacency entries (`systems.py:264-370`).

**Baseline `B4a` (`score_b4a_aider_file_ppr`, Aider-Style Cross-File PPR):** `FunctionGraphAdj` also aggregates all cross-file resolved non-`CONTAINS` edges onto a file-level weighted undirected graph $W^{\text{file}}$ (`systems.py:141-147`). For a query $q$, seed personalization $p^{\text{file}}_f \propto \sum_{u \in \text{top\_20\_B2}(q),\, \text{file}(u)=f} \tilde{S}_{\text{B2}}(q, u)$ drives `_run_power_ppr` on $W^{\text{file}}$ (`alpha=0.85, max_iter=40, tol=1e-7`). Resulting max-normalized file scores $\tilde{r}^{\text{file}}_{\text{file}(v)}$ project uniformly back onto all functions inside each file via $(1-\beta)\tilde{S}_{\text{B2}}(q,v) + \beta \tilde{r}^{\text{file}}_{\text{file}(v)}$ (`beta=0.35`, `systems.py:373-407`).

### Dense Offline Embedding Baseline (`B5`) and Model Selection Protocol

To avoid external API calls (`I2`), dense retrieval (`src/repolens/retrieve/dense.py`) executes strictly on CPU with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` (`local_files_only=True`). Each document $d$ is serialized into `_doc_text_for_dense(d)` by concatenating `repo_rel_path`, `qualified_name`, `docstring[:400]`, and `body[:500]`, prefixed with `"passage: "` when `"e5-"` appears in the model identifier (`dense.py:59-74`, after D-4 fix captured by cache suffix `:e5v2`); queries receive `"query: "`. `SentenceTransformer` runs with `device="cpu"`, `max_seq_length=256`, `batch_size=64`, and `normalize_embeddings=True` (applying model default mean pooling plus L2 unit-norm scaling). Cosine scores are $\mathbf{e}_d^\top \mathbf{e}_q$ filtered to $> 0.0$ (`dense.py:191-193`). Embeddings are cached on disk per `(graph_hash, model_slug)` in float32 `.emb.npy` mmap files.

Three CPU-feasible permissive models were screened (`O7` proxy protocol, `D-3-06`) over $484$ automatically constructed docstring lead-sentence proxy queries on `train`-split repositories with zero test leakage (`[src: results/phase3/dense_proxy_selection.json]`):

| Model ID | Licence | Params | Proxy MRR@10 ($n=484$) | Throughput (docs/s) | Elapsed (s) | Status |
|---|---|---|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | Apache-2.0 | 22.7M | 0.6074 | 23.7 | 794.85 | Screened (`[src: results/phase3/dense_proxy_selection.json]`) |
| `BAAI/bge-small-en-v1.5` | MIT | 33.4M | 0.6393 | 10.9 | 1724.80 | Screened (`[src: results/phase3/dense_proxy_selection.json]`) |
| **`intfloat/e5-small-v2`** (frozen `B5`) | MIT | 33.4M | **0.6838** | 11.8 | 1595.75 | **Selected** (`sha: ffb93f3bd4047442299a41ebb6fa998a38507c52`) |

As acknowledged in Section 4.4 (`[src: docs/EVAL_PROTOCOL.md]`), `e5-small-v2` is a general English/text bi-encoder truncated at 256 tokens rather than a code-pretrained dense retriever, because open code-specific encoders would either remain heuristic without target-task tuning or breach hardware/latency constraints on a 16 GB CPU host.

---

## 3.11 Candidate Pool Construction (`A5`) and Pool Recall

Feature extraction and learned reranking operate over a bounded deterministic candidate pool $\mathcal{P}(q) \subseteq \mathcal{D}(R)$ of size $|\mathcal{P}(q)| \le M = 300$ (`PoolConfig`, `src/repolens/retrieve/pool.py:14-27`), frozen under version `"1.0.0"` with configuration hash `config_hash()`:
`k_bm25f = 100`, `k_exact = 100`, `k_dense = 50`, `k_hop = 2`, `max_candidates = 300`.
*(Code/doc discrepancy note: `docs/ANALYSIS_PLAN.md:77` describes A5 as `BM25F top-100 union B2 top-50 union 1-hop`; actual `pool.py:42-128` fuses `B2` top-100, `B0` top-100, and `B5` top-50 by minimum rank followed by up to 2-hop undirected graph expansion from the top-50 merged seeds.)*

```
Algorithm 4: Deterministic Multi-Channel Candidate Pool Builder (build_candidate_pool)
Input: RetrievalIndex index, FunctionGraphAdj adj, query q,
       PoolConfig cfg (k_bm25f=100, k_exact=100, k_dense=50, max_candidates=300, k_hop=2),
       optional dense_scores
Output: Ordered list pool of at most max_candidates doc indices

1. b2_top <- top k_bm25f sorted by (-round(score, 12), node_id)
2. b0_top <- top k_exact from score_b0_exact(q), same tie-break
3. dense_top <- top k_dense from dense_scores (if supplied), same tie-break
4. For each ranked list L in (b2_top, b0_top, dense_top):
     For rank rk, idx in enumerate(L):
       best_rank[idx] <- min(best_rank.get(idx, +inf), rk)
5. ordered_seeds <- sort(best_rank.keys(), key=(best_rank[idx], node_id(idx)))
6. pool <- deduplicate(ordered_seeds)[:max_candidates]; seen <- set(pool)
7. frontier <- ordered_seeds[:50]
8. For hop = 1 .. cfg.k_hop:
     If len(pool) >= cfg.max_candidates or frontier empty: break
     cand_weights <- max_u in frontier W_fn[u, v] for all unvisited v in adj.undir_adj[u]
     For v in sort(cand_weights, key=(-weight, node_id(v))):
       Append v to pool, seen, and next_frontier
       If len(pool) >= cfg.max_candidates: break
     frontier <- next_frontier[:100]
9. Return pool
```
*Complexity of Algorithm 4:* $O(|\mathcal{F}| \cdot |\text{postings}| + |E_{\text{seed-2hop}}|)$ per query in sparse execution. Pool recall for query $q$ with human relevance judgments $\text{rel}_q : \mathcal{D}(R) \to \{0,1,2\}$ is defined at binary threshold $\ge 1$ (`eval/retrieval/metrics.py:80-85`):
$$
\text{PoolRecall}(q) = \frac{|\mathcal{P}(q) \cap \{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|}{|\{d \in \mathcal{D}(R) : \text{rel}_q(d) \ge 1\}|} \tag{24}
$$
with the convention $\text{PoolRecall}(q) = 0.0$ if the denominator is zero. An ablation `pool_mode="bm25only"` returns solely `b2_top[:100]` (`pool.py:63-64`).

---

## 3.12 Exact 41-Feature Schema, Normalization, Leakage Isolation, and Exploratory Features

Every `(query_id, doc_id)` pair in $\mathcal{P}(q)$ maps to a 41-dimensional feature vector $\mathbf{x}(q, d) = (\mathbf{x}_L, \mathbf{x}_C, \mathbf{x}_G, \mathbf{x}_R) \in \mathbb{R}^{41}$ frozen under `FEATURE_VERSION = "1.0.2"` with canonical schema hash `81860d5e8db45b9e` (`src/repolens/features/schema.py`, `[src: docs/FEATURES.md]`). Four core guarantees enforce construct validity:
1. **Zero Label Leakage (`extractor.py:124`):** `extract_query_candidate_features` accepts zero label/qrel inputs or split markers; outputs are SHA-256 identical with or without `qrels` on disk.
2. **Lexical Purity (`O16`, `lexical.py:1`):** Computing $\mathbf{x}_L$ (`L1`–`L8`) imports zero graph edges, edge views, or file-level PPR structures. Any Aider-style file-level PPR score (`file_ppr`) is isolated outside the 41 columns under exploratory family `F` (`RESERVED_SYSTEMS["B6f"]`/`["B7f"]`, `families.py:20,48-49`).
3. **Typed-Graph Structural Isolation (`O23` / `D-5-12`, `graph_features.py:1-25`):** Computing $\mathbf{x}_G$ (`G1`–`G14`) takes strictly projected `GraphFeatureEdge(src_idx, dst_idx, cand_idxs, kind, status, candidate_count)` tuples over the active `--edge-view` (`native`, `naive_name`, `pycg`, `degrade:...`, `shuffled:...`), with zero access to `loc_code`, `cyclomatic`, `CONTAINS` edges, or `file_path`. Consequently, comparing `B6 = L+C+R` (27 features) against `B7 = L+C+R+G` (41 features) isolates the marginal contribution of typed graph topology.
4. **Version Restoration History (`v1.0.1` $\to$ `v1.0.2`):** Audit `OD-1` uncovered drift in schema `1.0.1` (`58a3ada6e322a016`: lexical BM25 scores inside `C1`–`C7`, `cyclomatic` inside `G13`, `loc_code` inside graph code); `D-5-12` (`O23`) restored exact orthogonality into `1.0.2` (`81860d5e8db45b9e`) before any human labeling or `--stage final` run.

Let $\mathcal{S}_{10}(q)$ denote the top-$10$ `B2` seeds, $s^*(q)$ the rank-1 `B2` seed, and $\mathcal{E}_{\text{core}} = \{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}\}$, $\mathcal{E}_{\text{typed}} = \{\text{INHERITS}, \text{IMPLEMENTS}, \text{REFERENCES}\}$ (`graph_features.py:11-12`). Explicit closed-form definitions for key non-BM25 lexical and graph features follow before Tables 3.3–3.6 list all 41 columns verbatim.

**Key Lexical Formulas (`lexical.py:34-219`):**
- **`L5` (`tfidf_cosine`):** Over fields $\mathcal{F}_{\text{ndb}} = \{\text{identifier}, \text{docstring}, \text{body}\}$ within $\mathcal{P}(q)$, let $\text{tf}_{\text{ndb}}(t, d) = \sum_{f \in \mathcal{F}_{\text{ndb}}} \text{tf}_f(t, d)$, document weight $w_{t,d} = (1 + \ln \text{tf}_{\text{ndb}}(t, d))\cdot\text{idf}_{\text{ndb}}(t)$ with $\text{idf}_{\text{ndb}}(t) = \ln((N + 1)/(\text{df}_{\text{ndb}}(t) + 1)) + 1.0$, and query weight $w_{t,q} = (1 + \ln \text{qtf}(t))\cdot\text{idf}_{\text{ndb}}(t)$:
$$
\text{L5}(q, d) = \min\!\left(1.0,\; \frac{\sum_{t} w_{t,q}\, w_{t,d}}{\|\mathbf{w}_q\|_2 \, \|\mathbf{w}_d\|_2}\right) \tag{25}
$$
- **`L6` (`query_token_coverage`):** Let $U(q)$ be the distinct query stems (`max(1, |U(q)|)`):
$$
\text{L6}(q, d) = \frac{|\{t \in U(q) : \exists f \in \mathcal{F},\; \text{tf}_f(t, d) > 0\}|}{\max(1, |U(q)|)} \tag{26}
$$
- **`L7` (`exact_ident_match`):** Indicator $\mathbb{I}[\text{q\_low} \in \{\text{nm\_low}, \text{qn\_low}\} \lor \exists t \in T_{\text{ex}}(q) : t \in \{\text{nm\_low}, \text{qn\_low}\}]$ (where `lexical.py:194-199` checks lowercase equality or substring containment against `name.lower()` and `qualified_name.lower()`).
- **`L8` (`name_fuzzy_score`):** Splitting identifiers into lowercase subtokens $A = \text{split\_code\_identifier}(q)$, $B = \text{split\_code\_identifier}(\text{name}(d))$, let $w_{\max}$ scan $w \in \{q_{\text{low}}\} \cup \text{words}(q_{\text{low}})$ truncated at 96 characters for Levenshtein distance `lev`:
$$
\text{L8}(q, d) = 0.5 \, \frac{|A \cap B|}{|A \cup B|} + 0.5 \, \max_{w} \left(1 - \frac{\text{lev}(w_{[:96]}, \text{nm\_low}_{[:96]})}{\max(1, |w_{[:96]}|, |\text{nm\_low}_{[:96]}|)}\right) \tag{27}
$$

**TABLE 3.3.** Lexical Feature Family `x_L` (`L1`–`L8`, 8 Features; `src/repolens/features/lexical.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing Policy | Code Location |
|---|---|---|---|---|---|
| `L1` | `bm25_body` | Single-field BM25 on `body` ($k_1=1.2, b=0.75$) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:143` |
| `L2` | `bm25_name` | Single-field BM25 on `identifier` (`name`, `qname`, `sig`) | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:144` |
| `L3` | `bm25_doc` | Single-field BM25 on `docstring` / leading comment | $[0, \infty)$ | `0.0` if missing/no match | `bm25.py:347`, `lexical.py:145` |
| `L4` | `bm25_path` | Single-field BM25 on `repo_rel_path` | $[0, \infty)$ | `0.0` if no match | `bm25.py:347`, `lexical.py:146` |
| `L5` | `tfidf_cosine` | Eq. (25) over `identifier + docstring + body` | $[0, 1]$ | `0.0` if empty norm | `lexical.py:65-124` |
| `L6` | `query_token_coverage` | Eq. (26) distinct stemmed $U(q)$ hit fraction across $\mathcal{F}$ | $[0, 1]$ | `0.0` if $U(q)=\emptyset$ | `lexical.py:186-187` |
| `L7` | `exact_ident_match` | Binary indicator on exact/substring `q_ex` vs `name`/`qname` | $\{0, 1\}$ | `0.0` if empty query | `lexical.py:191-202` |
| `L8` | `name_fuzzy_score` | Eq. (27) $0.5\,\text{Jaccard} + 0.5\,(1 - \text{norm\_lev})$ | $[0, 1]$ | `0.0` if empty inputs | `lexical.py:34-62` |

**TABLE 3.4.** Code-Field Feature Family `x_C` (`C1`–`C12`, 12 Features; `src/repolens/features/extractor.py:290-305`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Missing / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `C1` | `kind_id` | `1.0` if `doc_class_id[u]` non-empty else `0.0` | $\{0, 1\}$ | *Discrepancy:* `FEATURES.md:30` documents `{0,1,2,3}`; `extractor.py:291` emits `{0,1}` (methods vs free functions) since retrieval universe is functions only | `extractor.py:291` |
| `C2` | `loc_code` | `fm.loc_code` (`function_metrics`) | $\mathbb{Z}_{\ge 1}$ | Fallback `max(1, end_line - start_line + 1)` if metrics missing | `extractor.py:292-294` |
| `C3` | `loc_comment` | `fm.loc_comment` inside function span | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:295` |
| `C4` | `cyclomatic` | `fm.cyclomatic` $= 1 + \sum \text{decisions}$ | $\mathbb{Z}_{\ge 1}$ | `1.0` if metrics missing | `extractor.py:296` |
| `C5` | `max_nesting` | `fm.max_nesting` control-flow depth | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:297` |
| `C6` | `param_count` | `fm.param_count` formal parameter count | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:298` |
| `C7` | `return_count` | `fm.return_count` return/yield statements | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:299` |
| `C8` | `call_count` | `fm.call_count` syntactic call AST nodes | $\mathbb{Z}_{\ge 0}$ | `0.0` if metrics missing | `extractor.py:300` |
| `C9` | `is_test` | `1.0` if `doc.is_test` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:301` |
| `C10` | `visibility_ordinal` | Map `{unknown:0, private:1, internal:2, package:3, protected:4, public:5}` | $\{0..5\}$ | `0.0` if unknown/missing node | `extractor.py:34-41,302` |
| `C11` | `has_docstring` | `1.0` if `doc.docstring.strip()` non-empty else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:303` |
| `C12` | `is_trivial` | `1.0` if `loc_code <= 3.0 and call_count <= 1.0` else `0.0` | $\{0, 1\}$ | `0.0` | `extractor.py:304` |

**Typed-Graph Distance and Best-Path Formulas (`graph_features.py:54-234`):**
For candidate $c$, let $k_{\max} = 3$ (cap distance $k_{\max} + 1 = 4.0$) and `path_cap = 50`:
- **`G1`–`G3`:** Shortest BFS hop distances up to $k_{\max}=3$ from $\mathcal{S}_{10}(q)$ over `resolved` edges in $\mathcal{E}_{\text{core}}$: undirected (`G1`), directed $\text{seed} \to c$ (`G2`), and directed $c \to \text{seed}$ (`G3`), returning $4.0$ if unreachable or $\mathcal{S}_{10}(q) = \emptyset$.
- **`G13` (`best_path_resolved_frac`):** Over directed simple paths $\pi = (e_1, \dots, e_L)$ ($1 \le L \le 3$) from any $s \in \mathcal{S}_{10}(q)$ to $c$ over `resolved` ($\rho(e_j)=1$) and `ambiguous` ($\rho(e_j)=0$) edges in $\mathcal{E}_{\text{core}}$, `G13` selects the path minimizing the tuple $(\text{len}(\pi),\, -\sum_{e \in \pi} \rho(e))$:
$$
\text{G13}(q, c) = \begin{cases} 1.0 & \text{if } c \in \mathcal{S}_{10}(q), \\ \dfrac{1}{|\pi^*|} \sum_{e \in \pi^*} \mathbb{I}[\sigma(e) = \text{resolved}] & \text{if such } \pi^* \text{ exists with } |\pi^*| \le 3, \\ 0.0 & \text{otherwise.} \end{cases} \tag{28}
$$

**TABLE 3.5.** Typed-Graph Feature Family `x_G` (`G1`–`G14`, 14 Features; `src/repolens/features/graph_features.py`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Code Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `G1` | `undir_seed_dist` | Min undirected BFS dist $\mathcal{S}_{10} \leftrightarrow c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if $>3$ or unreachable | `graph_features.py:135,218` |
| `G2` | `dir_seed_to_cand_dist` | Min directed BFS dist $\mathcal{S}_{10} \to c$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:136,219` |
| `G3` | `dir_cand_to_seed_dist` | Min directed BFS dist $c \to \mathcal{S}_{10}$ over resolved $\mathcal{E}_{\text{core}}$ | $\{0,1,2,3,4\}$ | `4.0` if unreachable | `graph_features.py:137,220` |
| `G4` | `resolved_in_degree` | Count of resolved non-`CONTAINS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | *Discrepancy:* counts all resolved non-`CONTAINS` (incl. `TESTS`/`IMPORTS`) vs `FEATURES.md:50` | `graph_features.py:98-100` |
| `G5` | `resolved_out_degree` | Count of resolved non-`CONTAINS` edges leaving $c$ | $\mathbb{Z}_{\ge 0}$ | Same as `G4` for outgoing edges | `graph_features.py:98-99` |
| `G6` | `weighted_in_degree` | $\sum_{\text{in resolved}} 1.0 + \sum_{\text{in ambig}} 1/\max(c\_\text{cnt}, |\text{cand}|)$ | $[0, \infty)$ | `0.0` if none | `graph_features.py:102,122` |
| `G7` | `weighted_out_degree` | $\sum_{\text{out resolved}} 1.0 + \sum_{\text{out ambig}} 1.0$ | $[0, \infty)$ | *Discrepancy:* adds `+1.0` per outgoing ambiguous edge rather than `+1/c` (`FEATURES.md:53`) | `graph_features.py:101,118` |
| `G8` | `typed_degree` | Incident $\mathcal{E}_{\text{typed}}$ (`INHERITS+IMPLEMENTS+REFERENCES`), resolved+ambiguous | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:103-105,119-124` |
| `G9` | `unresolved_dyn_out_frac` | $(N_{\text{unres\_calls}} + N_{\text{dyn\_calls}}) / N_{\text{total\_out\_calls}}$ | $[0, 1]$ | `0.0` if denominator $0$; no `call_count` fallback (`FEATURES.md:55`) | `graph_features.py:198-207` |
| `G10` | `seeds_within_k_hops` | $|\{s \in \mathcal{S}_{10} : \text{undir\_dist}(s, c) \le 3\}|$ | $\{0..10\}$ | `0.0` if disconnected | `graph_features.py:140-146` |
| `G11` | `simple_paths_from_seeds` | Count of simple directed paths $\mathcal{S}_{10} \to c$ of length $\le 3$ over resolved+ambiguous $\mathcal{E}_{\text{core}}$ | $\{0..50\}$ | Capped at `50`; `simple_paths_capped` returned in memory/meta (`extractor.py:366`) | `graph_features.py:153-194` |
| `G12` | `graph_b4_ppr_score` | Max-normalized B4 PPR score ($\alpha=0.85$, top-20 B2 seeds) | $[0, 1]$ | `0.0` if empty graph/seeds | `extractor.py:172-173`, `graph_features.py:229` |
| `G13` | `best_path_resolved_frac` | Eq. (28) resolved fraction on shortest, highest-resolved path | $[0, 1]$ | `1.0` if $c \in \mathcal{S}_{10}$; `0.0` if unreachable | `graph_features.py:209-215` |
| `G14` | `tests_in_degree` | Count of `resolved` `TESTS` edges targeting $c$ | $\mathbb{Z}_{\ge 0}$ | `0.0` if none | `graph_features.py:106-107` |

**TABLE 3.6.** Repository-Context Feature Family `x_R` (`R1`–`R7`, 7 Features; `src/repolens/features/extractor.py:306-352`).

| ID | Column Name | Exact Formula & Inputs | Range | Zero / Cap / Discrepancy Note | Code Location |
|---|---|---|---|---|---|
| `R1` | `same_file_best_seed` | $\mathbb{I}[\text{file}(c) = \text{file}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing seed/file | `extractor.py:307` |
| `R2` | `same_class_best_seed` | $\mathbb{I}[\text{class}(c) = \text{class}(s^*(q)) \ne \text{""}]$ | $\{0, 1\}$ | `0.0` if missing class | `extractor.py:308` |
| `R3` | `dir_tree_dist_best_seed` | $\min(10,\, |\text{dirs}(c) \setminus \text{LCP}| + |\text{dirs}(s^*) \setminus \text{LCP}|)$ | $\{0..10\}$ | `10.0` if seed missing | `extractor.py:58-69,309` |
| `R4` | `parent_module_bm25f` | $\max_{d' \in \text{parent}(c)} S_{\text{B2}}(q, d')$ (enclosing class else file) | $[0, \infty)$ | `0.0` if empty | `extractor.py:314-315` |
| `R5` | `sibling_max_name_bm25` | $\max_{d' \in \text{parent}(c) \setminus \{c\}} S_{\text{bm25\_name}}(q, d')$ | $[0, \infty)$ | `0.0` if no siblings | `extractor.py:316-317` |
| `R6` | `import_graph_hop_dist` | Min undirected BFS dist over resolved `IMPORTS` between $\text{file}(s^*)$ and $\text{file}(c)$ ($\text{max\_hops}=5$) | $\{0..6\}$ | `6.0` if disconnected or distance $>5$ | `extractor.py:72-105,318-323` |
| `R7` | `linked_test_max_name_bm25` | $\max_{t \in \text{tests}(c)} S_{\text{bm25\_name}}(q, t)$ | $[0, \infty)$ | *Discrepancy:* `extractor.py:214-218` collects both resolved and candidate `TESTS` edges (vs resolved-only in `FEATURES.md:72`) | `extractor.py:214-218,324` |

**Per-Query Min–Max Normalization, Within-Fold Standardization, and Exploratory Features:**
Every emitted feature $x_j$ also emits a query-normalized twin `norm_<name>` across $\mathcal{P}(q)$ (`_min_max_norm_column`, `extractor.py:47-55`):
$$
\text{norm\_}x_j(q, d) = \begin{cases} \dfrac{x_j(q, d) - \min_{d' \in \mathcal{P}(q)} x_j(q, d')}{\max_{d' \in \mathcal{P}(q)} x_j(q, d') - \min_{d' \in \mathcal{P}(q)} x_j(q, d')} & \text{if } \max - \min > 0, \\ 0.0 & \text{otherwise.} \end{cases} \tag{29}
$$
Separately, outside the 41 frozen features (`families.py:11-21`), two exploratory channels exist:
- **`D1` (`dense_pool_cosine`) & `D2` (`dense_pool_zscore`):** Computed strictly over $\mathcal{P}(q)$ (`score_pool_dense`, `dense.py:196-234`) for systems `B6d` (`L+C+R+D`) and `B8` (`L+C+R+G+D`). *(Discrepancy note: despite its column name `dense_pool_zscore` retained from `ANALYSIS_PLAN.md:46`, `dense.py:231-233`, `dataset.py:356-359`, and `cv.py:594-597` compute reciprocal rank $D_2 = 1.0 / (\text{rk} + 1)$ for dense rank $\text{rk} \ge 1$ within $\mathcal{P}(q)$, so $D_2 \in (0, 0.5]$ rather than a z-score.)*
- **`file_ppr` (Family `F`):** Optional Aider-style `score_b4a_aider_file_ppr` feature for exploratory experiment `X8` (`B6f`, `B7f`).

---

## 3.13 Learning to Rank, Hyperparameter Grids, and Nested CV (`src/repolens/rank/`)

Supervised rankers (`src/repolens/rank/learners.py`, `cv.py`, `families.py`) compare feature systems on identical pools (`O9`–`O10`, `O15`). System families span `B6` (`L+C+R`, 27 features), `B7` (`L+C+R+G`, 41 features), `B6a` (`L+C`, 20), `B7a` (`L+C+G`, 34), `B6d` (`L+C+R+D`, 29), `B8` (`L+C+R+G+D`, 43), the 8-subset `X2` lattice, and exploratory `B6f`/`B7f`.

### Model Objectives and Determinism Settings

Three O10 learners (`O10_LEARNERS = ("lr", "lgbm_gbdt", "lgbm_ranker")`, plus optional regression `lgbm_reg`) are implemented with fixed master seed `DEFAULT_SEED = 20260101` (`learners.py:18-21,206-381`):

1. **Logistic Regression (`lr`, Pointwise Classification):** Binary targets $y_{\text{bin}} = \mathbb{I}[\text{rel} > 0]$. Features are standardized strictly within the training split using `StandardScaler`: $\tilde{x}_{ij} = (x_{ij} - \mu_j)/\sigma_j$ (replacing $\sigma_j=0$ with $1.0$). Optimization minimizes L2-regularized class-weighted binary cross-entropy via `lbfgs` (`max_iter=1000`, `class_weight="balanced"`, positive weight $n / (2 n_+)$ and negative weight $n / (2 n_-)$):
$$
\mathcal{L}_{\text{LR}}(\mathbf{w}, b) = \frac{1}{2C}\|\mathbf{w}\|_2^2 + \sum_{i=1}^{n_{\text{tr}}} \omega_{y_i}\left[-y_i \ln \sigma(z_i) - (1-y_i)\ln(1-\sigma(z_i))\right], \quad z_i = \tilde{\mathbf{x}}_i^\top \mathbf{w} + b \tag{30}
$$
Prediction scores emit clipped probabilities $\sigma(\text{clip}(z_i, -50, 50))$. Grid: $C \in \{0.01, 0.1, 1.0, 10.0\}$ (4 configurations).

2. **LightGBM GBDT (`lgbm_gbdt`, Binary Pointwise Boosting):** Additive ensemble $F_T(\mathbf{x}) = \sum_{t=1}^{T} f_t(\mathbf{x})$ (`objective="binary"`, $T_{\max} = 300$, early stopping patience $20$ rounds on validation log-loss when validation has $\ge 2$ classes). At step $t$, each leaf $j$ receives Newton weight from binary log-loss gradients $g_i = \hat{p}_i - y_i$ and Hessians $h_i = \hat{p}_i(1 - \hat{p}_i)$:
$$
w_j^* = -\frac{\sum_{i \in I_j} g_i}{\sum_{i \in I_j} h_i + \lambda_{L2}} \tag{31}
$$

3. **LightGBM LambdaRank / LambdaMART (`lgbm_ranker`, Listwise Pairwise Ranking):** Minimizes smooth pairwise cross-entropy weighted by the NDCG swap delta (`objective="lambdarank"`, `label_gain=[0, 1, 3]`, `lambdarank_truncation_level=20`, `eval_at=[10]`, early stopping `20` rounds on inner-validation NDCG@10 when validation contains $\ge 2$ grades). For every same-query pair $(i, j)$ with $\text{rel}_i > \text{rel}_j$ and gain $G(r) = 2^r - 1 \in \{0, 1, 3\}$:
$$
\Delta \text{NDCG}_{ij} = \frac{|G(\text{rel}_i) - G(\text{rel}_j)|}{\text{IDCG}@20} \left|\frac{1}{\log_2(\text{rank}_i + 1)} - \frac{1}{\log_2(\text{rank}_j + 1)}\right|, \qquad \lambda_{ij} = \frac{-\sigma_{\text{L}}}{1 + e^{\sigma_{\text{L}}(s_i - s_j)}}\, \Delta \text{NDCG}_{ij} \tag{32}
$$
Summing $\lambda_i = \sum_{j : \text{rel}_i > \text{rel}_j} \lambda_{ij} - \sum_{k : \text{rel}_k > \text{rel}_i} \lambda_{ki}$ and second derivatives $h_{ij} = -\sigma_{\text{L}}\lambda_{ij}(1 + \lambda_{ij}/\Delta\text{NDCG}_{ij})$ yields exact leaf updates analogous to Eq. (31).

Both `lgbm_gbdt` and `lgbm_ranker` search the exact 32-point Cartesian grid (`learners.py:29-47`):
`num_leaves` $\in \{4, 8\}$, `min_data_in_leaf` $\in \{20, 50\}$, `learning_rate` $\in \{0.03, 0.1\}$, `feature_fraction` $\in \{0.7, 1.0\}$, `lambda_l2` $\in \{1.0, 10.0\}$. Bitwise reproducibility sets `num_threads=1`, `deterministic=True`, `force_col_wise=True`, `random_state = feature_fraction_seed = bagging_seed = data_random_seed = seed`, and outer fold $f$ uses `seed + out_f`.

### Repo-Grouped Nested Cross-Validation, Primary Learner Selection, and `O15`

Nested CV (`run_nested_cv`, `src/repolens/rank/cv.py:209-401`) excludes all `test` and `weak_only` repositories (asserting zero repo overlap at every inner and outer fold via `assert_repo_disjoint`), groups 22 `TRAINVAL` repositories into 5 stratified folds, and selects the single primary learner per `O10` (`select_primary_learner`, `cv.py:404-428`) via maximum mean inner-CV NDCG@10 averaged equally across `B6` and `B7` (`0.5 * (b6_inner_ndcg10 + b7_inner_ndcg10)`). Out-of-fold predictions apply **`O15` end-to-end scoring** (`score_query_end_to_end`, `cv.py:36-49`): pool candidates are ordered by `(-model_score, -b2_bm25f_score, doc_id)`, and any unpooled `B2` tail documents append in their `B2` rank order. Pathological single-class training slices fall back cleanly to log-odds prior intercept (`learners.py:255-260`), and zero-positive queries receive `ndcg=0.0` (with an explicit count logged cleanly rather than dropped).

```
Algorithm 5: Strict Repo-Grouped 5x4 Nested Cross-Validation (run_nested_cv)
Input: RankDataset dataset, system S, learners L=("lr","lgbm_gbdt","lgbm_ranker"),
       folds_by_repo F, optional extra_train_rows (non-val only), seed=20260101
Output: Per-learner OOF predictions, fold records, inner/OOF NDCG@10

1. cv_repos <- sorted(repos in dataset \ (dataset.test_repos union dataset.weak_only_repos))
2. outer_folds <- group cv_repos by F[r]  // 5 folds over 22 TRAINVAL repos
3. For each learner lname in L:
     For each out_f in outer_folds:
       test_r <- outer_folds[out_f]; train_r <- cv_repos \ test_r
       assert_repo_disjoint(train_r, test_r)
       // Inner <=4-fold CV tuning over train_r
       For each cfg in hyperparameter_grid(lname):
         For each val_f in folds(train_r):
           tr_in <- train_r \ val_f; val_in <- val_f
           assert_repo_disjoint(tr_in, val_in)
           tr_rows <- split_rows(tr_in) + extra_train_rows (if disjoint from val_in)
           val_rows <- split_rows(val_in)
           model <- fit_learner(lname, cfg, tr_rows, val_rows, seed=seed+out_f)
           val_ndcg <- mean(NDCG@10 on score_query_end_to_end(predict(model, val_rows)))
           record val_ndcg and model.n_estimators_used
         Select cfg* maximizing mean(val_ndcg); n_est* <- median(best_iterations)
       // Refit on full outer train_r (including optional disjoint extra_train_rows)
       model* <- fit_learner(lname, cfg*, tr_outer, n_estimators=n_est*, seed=seed+out_f)
       Predict OOF scores on test_r; evaluate O15 end-to-end & fixed-pool metrics
4. Return learner summaries, OOF predictions, and SHA-256 model_hashes
```
*Complexity of Algorithm 5:* For $|\text{outer}| = 5$, $|\text{inner}| = 4$, and $|G| \in \{4, 32\}$ grid configs, each run executes $5 \cdot (4|G| + 1)$ model fits ($85$ LR fits; $645$ LGBM fits).

---

## 3.14 Deterministic Evidence Bundles and Audit Protocol (`src/repolens/evidence/`, `audit/`)

Every ranked hit $d$ returned for query $q$ can emit a schema-validated, byte-deterministic evidence bundle (`src/repolens/evidence/builder.py`, `schema.json` `1.0.0`, `O17`–`O18`) built purely from `GraphIR`, `RetrievalIndex`, verified disk slices, and optional ranker feature attributions—using **zero generative models (`I2`) and zero free text**.

### Lexicographic Path Selection (`O17`)

Given top-$10$ `B2` seeds $\mathcal{S}_{10}(q)$ and target node $v_d$ over allowed edge kinds $\{\text{CALLS}, \text{REFERENCES}, \text{INHERITS}, \text{IMPLEMENTS}, \text{TESTS}, \text{IMPORTS}\}$, undirected adjacency (`paths.py:91-126`) retains up to `MAX_NEIGHBORS_PER_NODE = 64` edges sorted by `(-conf_rank, edge.id, neighbor)`. Bounded cycle-free BFS (`max_hops = 3`, `MAX_COLLECTED_PATHS = 64`, `max_results = 4`) runs in two tiers (`builder.py:323-329`, `paths.py:129-173`):
1. **Tier 1 (`resolved` only):** Explores strictly `status == resolved` edges. If one or more paths exist, Tier 1 succeeds.
2. **Tier 2 (`ambiguous` fallback):** Only if Tier 1 yields zero paths, searches including `status == ambiguous` edges capped at `candidate_count <= 3` (`paths.py:109`).
3. **Abstention (`NO_RESOLVED_PATH`):** If neither tier finds a path (or if $v_d \in \mathcal{S}_{10}(q)$, yielding direct seed status), the bundle explicitly emits statement `no_resolved_path` (`tier = "none"`).

Every candidate path $\pi = (s_1, \dots, s_L)$ minimizes the lexicographic path objective (`_path_sort_key`, `paths.py:83-88`):
$$
\kappa(\pi) = \Big(|\pi|,\;\; -|\{s \in \pi : \text{conf}(s) = \text{HIGH}\}|,\;\; |\{s \in \pi : \text{conf}(s) \ne \text{HIGH}\}|,\;\; \big(\text{id}(s_1), \dots, \text{id}(s_{|\pi|})\big)\Big) \tag{33}
$$
*(Code/doc discrepancy note: `docs/VIVA_QA.md:112` states that `MEDIUM` confidence beats `LOW` confidence in path tie-breaking; `_path_sort_key` in `paths.py:85-88` explicitly distinguishes `HIGH` vs non-`HIGH` via `-high_cnt` and `non_high_cnt = len - high_cnt`, treating `MEDIUM` and `LOW` identically before edge-ID tie-breaking, although neighbor adjacency sorting at line 123 sorts `HIGH > MEDIUM > LOW`.)*

### Statement Labels, Templated Explanations, and ML Attribution

All natural-language explanations render strictly through slot-filled templates in `src/repolens/evidence/templates/en.yaml` (`_format_statement`, `builder.py:51-73`), each carrying one structural epistemic label:
- **`VERIFIED`:** Direct definition byte span verified via `SourceReader` against file SHA-256 (`definition`), `CONTAINS` hierarchy (`containment`), lexical field match counts/tokens (`lexical_match`), or `RESOLVED` graph edge (`call_resolved`, `import_resolved`, `inherits_implements_resolved`, `references_resolved`, `tests_resolved`).
- **`INFERRED`:** Graph edges with `status == AMBIGUOUS` (`call_ambiguous`, stating candidate count and up to 5 target labels; note `en.yaml:18-20` wording `"Possible {kind} from ... to one of ..."` vs `"Ambiguous reference"` in `VIVA_QA.md:115`) or linear/TreeSHAP model attribution (`ml_attribution`).
- **`HEURISTIC` / `LIMITATION`:** Partial-parse file warning (`partial_file_warning`), per-language `capability_caveat` (`resolution_depth` + static limitation), or `no_resolved_path` (`LIMITATION`). Label **`OBSERVED`** is explicitly guarded as unused at runtime (`builder.py:62-63`).

When a supervised ranker supplies per-feature contributions $\phi_j$ (`TrainedRanker.explain_contributions`, `learners.py:134-158`)—exact standardized contributions $\phi_j = \tilde{x}_j w_j$ for `lr` and exact TreeSHAP `pred_contrib=True` excluding bias for LightGBM—the bundle records family totals $\Phi_F = \sum_{j \in F} \phi_j$ ($F \in \{L, C, R, G, D\}$) and the top-$5$ features ranked by $(-|\phi_j|, \text{name}_j)$ (`builder.py:361-386`).

---

## 3.15 Comprehension Cards, Structural Analysis, and Implemented UI (`comprehend/`, `ui/`, `ask/`)

Beyond per-query evidence, RepoLens implements a deterministic multi-level comprehension subsystem (`src/repolens/comprehend/cards.py`, `render.py`) generating structured JSON/Markdown views at **five granularity levels**:
1. **Line (`line`):** Maps line `[l_a, l_b]` within a file to its enclosing AST node (`NodeRecord`), overlapping `CALLS`/`REFERENCES` call sites, and AST syntactic construct tags (control-flow keywords, branches).
2. **Function (`function`):** Summarizes signature, complexity/nesting/LOC/parameter/return/call metrics, callers, callees (with ambiguity counts), references, linked `TESTS` functions (explicitly static structural linkage, **not** runtime code coverage), and containing hierarchy.
3. **File (`file`):** Summarizes `loc_total`/`loc_code`/`parse_status`, contained classes and functions, resolved/unresolved `IMPORTS`, imported-by dependents, test links, and top local functions by cyclomatic complexity or degree.
4. **Module (`module`):** Aggregates directory prefixes (`module` prefix depth), internal vs cross-module dependencies, module-level static test links, and fan-in/fan-out counts.
5. **Project (`project`):** Computes repository-wide language mix, parse health, strongly connected **import/call cycles** via deterministic Tarjan SCC (`_tarjan_scc`, `cards.py:43-83`, reporting all components of size $\ge 2$ or self-loops), and architectural **hubs** ranked by global Personalized PageRank (`_run_power_ppr` with uniform personalization $p_i = 1/N$ at $\alpha=0.85$).

In Phase 6 (`src/repolens/ui/server.py`, `intake.py`, `security.py`, `src/repolens/ask/`), an implemented localhost web server (`repolens ui`) exposes a minimal landing page (`ui/static/index.html`) supporting local directory scanning, ZIP archive upload, or read-only GitHub URL clone intake (`git clone --depth 1`) alongside a rule-based deterministic question router (`ask/rules.yaml`, `ask/router.py`, `ask/answer.py`). Advanced educational features (predict-then-reveal quizzes, improvement findings, system-design prompts) remain **DESIGNED / NOT EVALUATED** (detailed in Section 6.4).

---

## 3.16 Benchmark Selection, Splits, Annotation Protocol, and Safeguards (`src/repolens/qa/`)

### Corpus Quotas (`O1`) and Frozen Split Construction (`O2`)

From the 42-repository master manifest (`corpus/manifest.yaml`, Section 3.3 and Appendix I), `select_benchmark_corpus` (`src/repolens/qa/splits.py:125-210`) deterministically selects $30$ benchmark repositories honoring frozen per-language quotas (`O1_QUOTAS`: Python 5, Java 5, Go 5, JavaScript 4, TypeScript 4, C++ 4, C 3) using seeded SHA-256 tie-breaking (`seed = 20260301`) preferring $5\text{K} \le \text{LOC}_{\text{code}} \le 100\text{K}$, `clean_parse_rate >= 0.9`, and `func_count >= 200`; the remaining $12$ repositories enter `weak_only` for weak-supervision experiments (`X5`).

`freeze_ml_splits` (`splits.py:212-317`) locks `bench/splits.json` (lock hash validated by `verify_splits_lock`):
- **`TEST` split (8 repositories):** Drawn strictly from `eval_role=heldout` matching `O2_TEST_QUOTAS` (`python`: 2 [`rich`, `typer`]; 1 each for `c` [`libuv`], `cpp` [`spdlog`], `go` [`cobra`], `java` [`javapoet`], `javascript` [`axios`], `typescript` [`ky`]). Note two audited interventions recorded in Decisions `D-5-13` and `D-5-14` (`[src: bench/splits.json]`, `[src: results/audit/OWNER_DECISIONS.md]`): (1) C++ test candidate `spdlog` has macro-heavy `clean_parse_rate = 0.1899` (`tier1_files_parsed = 60`, `tier1_files_partial = 128`, `funcs_extracted = 2651`, `funcs_in_partial_files = 2575`) and carries an explicit documented `clean_parse_exceptions` exemption (`D-5-13`) preserving partial-parse generalization testing; and (2) `fmt` (`train_fold_4`) and `spdlog` (`test`) were swapped under `D-5-14` so `spdlog` sits in `test` without parser/resolver tuning.
- **`TRAINVAL` split (22 repositories):** Partitioned via language-stratified round-robin modulo 5 into `train_fold_0..4` (`{0:5, 1:5, 2:4, 3:4, 4:4}` repos).

### Question Taxonomy, Blind Pooling, Inter-Rater Agreement, and Freeze Guardrails

Target human queries (`qa/benchmark.py:22-29`, planned total 240–300 across 30 repos, ~8–10/repo, `PENDING-HUMAN-LABELS`) follow six taxonomy categories (`exact_symbol` target 20%, `behaviour_how` 25%, `control_flow` 15%, `dependency` 15%, `error_path` 15%, `test_coverage` 10%) authored strictly by human engineers without LLM generation (`bench/questions/*.yaml` currently empty stubs). For each query, `build_annotation_pool` (`benchmark.py:212-328`) forms the blind union of top-$10$ (`top_s=10`) hits across `("B1", "B2", "B3", "B4", "B5")` (plus a planned supplementary pool depth 5 from rankers if pool diversity requires expansion), strips all `system_ranks`/scores, shuffles candidates deterministically per `(seed, qid)`, and exports self-contained JSONL/HTML annotation packs (`generate_label_pack`, `benchmark.py:331-450`).

Human raters score every candidate on a 3-point ordinal scale: **`0` = Irrelevant**, **`1` = Supporting** (helpful context/caller/callee/helper), **`2` = Direct Evidence** (directly implements/answers the query). Inter-rater agreement on double-annotated overlaps computes exact agreement, Cohen's $\kappa$, and **quadratic weighted $\kappa$** on $\{0,1,2\}$ (`compute_inter_rater_agreement`, `benchmark.py:540-593`):
$$
w_{ij} = \frac{(i - j)^2}{4}, \qquad \kappa_w = 1 - \frac{\sum_{i,j=0}^2 w_{ij} O_{ij}}{\sum_{i,j=0}^2 w_{ij} E_{ij}} \tag{34}
$$
Disagreements route blindly to `generate_adjudication_pack`, and `verify_qrels` asserts every judged `doc_id` maps to a live snapshot `FUNCTION`.

Strict **`TEST` isolation** (`guard_test_split`, `splits.py:354-420`) raises `PermissionError` on any training, tuning, or pool command touching `test` repos unless `--final` is explicitly supplied, and appends every permitted `TEST` access to `bench/test_access.log`. *(Historical note, `[src: docs/EVAL_PROTOCOL.md:88]`): `bench/test_access.log` currently contains one 164-byte log line from a transient Phase 3 smoke run of `qa pool --final` executed before labels existed (`docs/LIMITATIONS_AND_FUTURE_WORK.md:12` inaccurately states `0 bytes`); no labels existed then or now.* Secondary weak supervision (`src/repolens/qa/weak.py`) harvests docstring lead sentences, descriptive single-commit diffs touching 1–4 functions (`_git_commit_weak_pairs`), and resolved call-neighbor pairs strictly from `train` + `weak_only` splits, while E9 transfer (`src/repolens/exp/swebench_e9.py`) screens SWE-bench Verified (`<= 350 KLOC`, non-test repos) yielding **11 qualified repositories and 425 instances** audited without clones present (`[src: results/phase4/dev/e9.json]`; zero-shot execution `[PENDING: target repos not cloned]`).

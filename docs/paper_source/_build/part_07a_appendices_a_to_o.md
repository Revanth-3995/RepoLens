# 7. Technical Appendices (Appendices A–O)

---

## Appendix A: Complete Mathematical Notation Reference

Every mathematical symbol appearing across Sections 3–6 and Equations `(1)`–`(55)` is defined in Table 46 prior to and synchronized with its defining equation.

**TABLE 46 (Appendix A).** Comprehensive Mathematical Notation Table (`Eq. (1)`–`(55)`).

| Symbol | Domain / Type | Definition | Introduced Eq. |
|---|---|---|---|
| $q$, $\mathcal{R}$, $\mathcal{U}(\mathcal{R})$, $u$, $v$ | Query, repo, set, nodes | Developer natural-language/symbol query $q$; target repository $\mathcal{R}$; candidate function universe $\mathcal{U}(\mathcal{R})$; graph vertices $u, v \in V$ | (1) |
| $G_\nu$, $s_\theta(q, u \mid G_\nu)$ | Graph view, scalar | Repository graph under edge view $\nu \in \{\text{native}, \text{naive\_name}, \text{pycg}, \text{degrade}, \text{shuffled}\}$; real-valued ranker score $s_\theta$ | (1) |
| $\mathcal{F}$, $\mathcal{F}_{\text{code}}$, $\text{status}(f)$ | File sets, enum | All ingested non-ignored files $\mathcal{F}$; source code files parsed at Tier $\ge 1$ $\mathcal{F}_{\text{code}}$; parse status $\in \{\texttt{parsed}, \texttt{partial}, \texttt{skipped}, \texttt{error}\}$ | (2)–(4) |
| $G = (V, E, \kappa_V, \kappa_E, \sigma, \pi)$ | Typed property multigraph | Node set $V$, edge set $E$, kind maps $\kappa_V : V \to \mathcal{K}_V$, $\kappa_E : E \to \mathcal{K}_E$, status $\sigma : E \to \{\text{resolved}, \text{ambiguous}, \text{unresolved}, \text{dynamic}\}$, metadata $\pi$ | (5) |
| $H_{32}(\cdot)$, $\text{SHA256}_{64}(\cdot)$ | Cryptographic digests | Lowercase hex prefixes of UTF-8 SHA-256 (`32` hex chars for IDs via length-prefixed encoding `ascii(|x|):x`, `64` chars for `graph_hash`) | (6)–(11) |
| $\text{id}_{\text{node}}, \text{id}_{\text{ext}}, \text{id}_{\text{edge}}, \text{id}_{\text{snap}}$ | 32-char hex strings | Deterministic node, external-symbol, edge (excluding `dst`/status), and snapshot identifiers; canonical $\text{graph\_hash}(G)$ | (7)–(11) |
| $L[C]$, $P_1 \dots P_n$, $\text{merge}(\cdot)$ | Sequences, classes | C3 method resolution linearization of class $C$ with parent bases $P_1, \dots, P_n$; standard Python C3 merge operator | (12) |
| $\mathcal{C}_{\text{CHA}}(C, m)$, $\text{BFS}_{\text{sub}}(C)$ | Method set, traversal | Class Hierarchy Analysis candidate method set across $C$ and subclasses reachable via `INHERITS`/`IMPLEMENTS` | (13) |
| $M(f)$, $\mathcal{D}_{\text{lang}}$, $c_k(f)$ | Integers | Function $f$ cyclomatic complexity ($1 + \sum$ decision points in YAML set $\mathcal{D}_{\text{lang}}$); CFG equivalent $E_{\text{cfg}} - N_{\text{cfg}} + 2P$ | (14) |
| $\text{cache\_key}(f)$ | 64-char hex string | Incremental `ParseCache` key hashing relative path, raw file content hash, extractor version, query hash, and schema version | (15) |
| $\text{doc\_id}(v)$, $\mathcal{D}(R)$ | String ID, doc set | Retrieval unit ID `repo@rel_path:name:start_line`; document universe of `FUNCTION` nodes | (16), (24) |
| $N$, $\text{df}(t)$, $\text{df}_\cup(t)$, $\text{IDF}(t)$ | Counts, float | Total indexed functions $N=|\mathcal{D}(R)|$; document frequency of stem $t$ (or union across $\mathcal{F}$); Robertson–Spärck Jones non-negative IDF | (17), (20) |
| $w_q(t)$, $\text{qtf}(t)$, $\text{tf}_f(t, d)$ | Scalars | Sublinear query term weight $1 + \ln(1 + (\text{qtf}-1))$; raw term frequency of stem $t$ in field $f$ of document $d$ | (18)–(20) |
| $k_1, b, b_f, w_f, \mathcal{F}_{\text{fields}}$ | BM25/BM25F params | Saturation $k_1=1.2$, length norms $b=b_f=0.75$, field set $\{\text{identifier, docstring, filepath, body}\}$, weights $(3.0, 2.0, 1.5, 1.0)$ | (18)–(20) |
| $\text{dl}(d), \overline{\text{dl}}, \text{dl}_f(d), \overline{\text{dl}}_f, \widetilde{\text{tf}}(t, d)$ | Lengths, pseudo-TF | Document token length (flat and per-field), corpus mean lengths, weighted length-normalized pseudo-term-frequency | (18)–(20) |
| $S_{\text{B1}}, S_{\text{B2}}, S_{\text{B3}}, S_{\text{B4}}, \tilde{S}_{\text{B2}}$ | Ranking scores | Unfielded BM25 (`B1`), fielded BM25F (`B2`), 1-hop (`B3`), function PPR (`B4`), and max-normalized `B2` | (18)–(23) |
| $\mathcal{S}_{100}(q), \mathcal{S}_{10}(q), N(v), W^{\text{fn}}_{uv}, \lambda$ | Seed sets, weights | Top-100/top-10 `B2` seed sets; graph neighbors $N(v)$; undirected function edge weights (`CALLS=1.0`, etc.); 1-hop blend $\lambda=0.25$ | (21)–(28) |
| $r^{(t)}_v, r^{(t+1)}_v, p_v, d_u, \mathcal{Z}, \alpha, \beta, \tilde{r}(v)$ | PPR variables | Iterated PageRank mass at steps $t, t+1$; personalization $p$; weighted degree $d_u$; dangling nodes $\mathcal{Z}$; damping $\alpha=0.85$; blend $\beta=0.35$; max-norm $\tilde{r}$ | (22)–(23) |
| $\mathcal{P}(q), \text{rel}_q(d), \text{PoolRecall}(q)$ | Pool set, grade, ratio | Candidate pool ($|\mathcal{P}|\le 300$); human relevance $\{0,1,2\}$; fraction of $\text{rel}_q\ge 1$ documents inside $\mathcal{P}(q)$ | (24) |
| $\mathbf{w}_q, \mathbf{w}_d, \text{idf}_{\text{ndb}}, U(q)$ | Vectors, token set | Log-TF × smoothed-IDF vectors over `{identifier, docstring, body}` for `L5`; distinct stemmed query token set $U(q)$ for `L6` | (25)–(26) |
| $A, B, \text{lev}(\cdot), \text{nm\_low}, \text{L8}$ | Sets, edit distance | Identifier subtoken sets (`split_code_identifier`); Levenshtein distance truncated at 96 chars; lexical fuzzy score `L8` | (27) |
| $\pi^*, \sigma(e), \text{G13}$ | Path, edge status, ratio | Shortest then highest-resolved directed `seed->cand` path ($|\pi^*|\le 3$); `best_path_resolved_frac` feature `G13` | (28) |
| $x_j(q, d), \text{norm\_}x_j(q, d)$ | Raw/normalized feat | Raw $j$-th feature column (`L1..R7`) and per-query pool min-max normalized value in $[0, 1]$ | (29) |
| $\mathcal{L}_{\text{LR}}, C, \omega_{y_i}, \mathbf{w}, b, \tilde{\mathbf{x}}_i, z_i$ | LR objective & weights | L2 regularization strength $C$; balanced class weight $\omega_{y_i}$; coefficients/intercept; fold-standardized vector; logit $z_i$ | (30) |
| $w_j^*, g_i, h_i, \lambda_{L2}, I_j$ | GBDT parameters | Leaf $j$ optimal Newton weight; sample gradients $g_i$ & Hessians $h_i$; L2 leaf penalty $\lambda_{L2} \in \{1, 10\}$; leaf sample set $I_j$ | (31) |
| $\Delta\text{NDCG}_{ij}, \lambda_{ij}, G(\text{rel}), \text{IDCG}@20, \sigma_L$ | LambdaRank terms | NDCG swap delta; pairwise gradient weight; gain $2^{\text{rel}}-1 \in \{0,1,3\}$; ideal DCG at rank 20; sigmoid steepness $\sigma_L$ | (32) |
| $\kappa(\pi), c_{\text{high}}, \text{conf}(s), \text{id}(s)$ | Lexicographic key | Evidence path tuple $(|\pi|, -|\text{HIGH}|, |\text{non-HIGH}|, \text{edge\_ids})$ | (33) |
| $w_{ij}, \kappa_w, O_{ij}, E_{ij}$ | Agreement metrics | Quadratic disagreement weight $(i-j)^2/4$ on $\{0,1,2\}$; weighted Cohen's $\kappa_w$; observed $O_{ij}$ and expected $E_{ij}$ proportions | (34) |
| $\text{Path}_{\text{canon}}(m), P_{\text{dest}}, \text{validate}(m), \text{resolve}$ | Security paths | Canonicalized zip member destination path, workspace root directory, archive path validator (`intake.py`), filesystem symlink resolution | (35) |
| $R_{\text{zip}}(m), B_{\text{written}}(m), B_{\text{comp}}(m), R_{\text{zip}}^{\max}$ | Zip guardrails | Archive expansion ratio, streamed bytes written for member $m$, header compressed size, max allowed ratio ($25.0$ above $10^6$ B) | (36) |
| $\widehat{\text{ETA}}(s, B_{\text{hint}}), s, B_{\text{hint}}, v_{\text{KLOC/s}}$ | Job state estimator | Estimated seconds remaining in job stage $s$, source byte size hint (`300,000 B/s` baseline), live parse throughput (`jobs.py`) | (37) |
| $\text{Score}_{\text{RRF}}(v \mid q), w_s^{\text{RRF}}, \text{rank}_s(v \mid q)$ | Hybrid RAG RRF | Weighted Reciprocal Rank Fusion score ($k_{\text{RRF}}=40.0$) combining active Ask retrievers `B0/B2/B3/B5` (`hybrid_rag.py`) | (38) |
| $\text{complexity\_share\_pct}(v), \text{CCN}(v), V_{\text{fn}}$ | Lesson importance | Percentage share of total repository cyclomatic complexity $\text{CCN}(v)$ over all function nodes $V_{\text{fn}}$ (`explain_function.py`) | (39) |
| $t_{\text{read}}(f), \text{LOC}(f), t_{\text{total}}, \text{LOC}_{\text{total}}$ | Reading time | Estimated per-module (`min 0.5 min`) and repository (`min 1.0 min`) inspection time at `20 LOC/min` (`architecture.py`) | (40) |
| $\text{Key}_{\text{guide}}(v), r_{\text{hub}}(v), \text{qname}(v)$ | Guided path tuple | Deterministic 7-element ascending curriculum sort tuple ranking onboarding steps (`architecture.py`) | (41) |
| $\text{Fragility}(v), \mathcal{N}_{\text{dir}}, \mathcal{N}_{\text{trans}}, \text{CCN}_{\max}, \mathcal{T}$ | Impact blast radius | Weighted fragility score from direct/transitive caller sets, downstream max CCN, and untested call penalty (`impact.py`) | (42) |
| $J(S(u), S(v)), S(u), S(v), \tau_{\text{clone}}$ | Clone detection | Jaccard overlap over normalized $5$-token function shingle sets $S(u), S(v)$ ($\ge 25$ tokens, threshold $\tau_{\text{clone}}=0.75$, `rules/engine.py`) | (43) |
| $\text{Priority}(f), W_{\text{sev}}, W_{\text{conf}}, \text{callers\_count}$ | Finding priority | Severity $\times$ confidence product plus bounded fan-in bonus ($\le 30.0$, `rules/engine.py`) | (44) |
| $\mathcal{S}_A, \mathcal{S}_B, \tau, M_\tau, P_{A\to B}, R_{A\to B}, J^{(\tau)}$ | Definition matching | Deduplicated `(file, name, start_line)` symbol sets; line tolerance $\tau\in\{0,1,3\}$; bipartite match count; Precision, Recall, Jaccard | (45) |
| $\text{TP}, \text{FP}, \text{FN}, \text{Prec}, \text{Rec}, F_1$ | Classification counts | True positive, false positive, false negative edge counts and harmonic mean $F_1$ | (46) |
| $\rho_S, r_{x,i}, r_{y,i}, \bar{r}_x, n_R$ | Rank correlation | Tie-aware Spearman $\rho_S$ over $n_R$ matched functions with average ranks $r_x, r_y$ | (47) |
| $L_i, y_i, a, b, \varepsilon_i, t_{0.975,N-2}, \text{SE}(\hat{b})$ | Power-law fit | Code LOC $L_i$; wall ms or RSS MB $y_i$; OLS $\log_{10}$ intercept $a$ and scaling exponent $b$; residual $\varepsilon_i$; 95% Student-$t$ CI | (48) |
| $Q^*(R), t_{\text{index}}, t_{\text{scan}}, t_{\text{query}}, \epsilon$ | Break-even metrics | Queries to amortize upfront RepoLens index ($t_{\text{index}}$) over per-query savings $t_{\text{scan}} - t_{\text{query}}$; small guard $\epsilon>0$ | (49) |
| $\text{DCG}@k, \text{NDCG}@k, \text{IDCG}@k$ | Retrieval metrics | Exponential-gain discounted cumulative gain at cutoff $k$ (`k=10` primary) normalized by ideal DCG | (50) |
| $p_{(j)}^{\text{Holm}}, p_{(i)}, m$ | Multiplicity control | Holm–Bonferroni step-down adjusted $p$-value across $m=3$ confirmatory hypotheses `{H1, H1b, H1c}` | (51) |
| $\hat{\Delta}_{\text{IC}}, \bar{\delta}_{\text{non-id}}, \bar{\delta}_{\text{multi-file}}$ | Interaction contrast | Difference of stratum mean paired deltas (`H2`) tested via cluster bootstrap (`seed+17`) | (52) |
| $\hat{p}, n, z$ | Wilson proportion | Observed fraction $\hat{p}=x/n$ and normal quantile $z = 1.959964$ (`exp/stats.py`) / $1.96$ (`learn/audit.py`) for 95% Wilson CI (`E8`/`F1`/`F2`) | (53) |
| $\text{DEFF}, \bar{m}, K, \text{ICC}, N_{\text{eff}}, \text{MDE}, \sigma_\delta$ | Power parameters | Design effect $1 + (\bar{m}-1)\text{ICC}$; repo clusters $K=22$; mean queries/repo $\bar{m}$; intraclass correlation; effective $N$; min detectable effect | (54) |
| $\text{CCI}(t; \mathbf{w}), s_{t,d}, w_d$ | Descriptive index | Weighted normalized capability score over $d \in \{1..9\}$ dimensions ($s_{t,d} \in \{0, 0.5, 1\}$) | (55) |

---

## Appendix B: Complete Consolidated Feature Specification (`v1.0.2`, `81860d5e8db45b9e`)

Tables 13–16 (Section 3.12) detail every formula, range, and edge-case policy; Table 47 gives the canonical flat serialization order (`0`–`40`) emitted by `src/repolens/features/schema.py`, plus the 3 non-frozen exploratory columns isolated in `families.py`. All 41 frozen features emit both raw `<name>` and per-query pool min-max normalized `norm_<name>` variants.

**TABLE 47 (Appendix B).** Canonical Order and Metadata of All `41` Frozen Features + `3` Exploratory Columns (`FEATURE_VERSION = 1.0.2`).

| Slot | Column Name | Family | Data Type / Range | Excluded in `B6`? | Notes / Exploratory Designation |
|---|---|---|---|---|---|
| `0..7` | `bm25_body`, `bm25_name`, `bm25_doc`, `bm25_path`, `tfidf_cosine`, `query_token_coverage`, `exact_ident_match`, `name_fuzzy_score` | `L` (8) | float $\ge 0$ (`L5–L8` $\in [0,1]$) | No | Pure lexical `O16`; imports zero graph structures (`lexical.py`) |
| `8..19` | `kind_id`, `loc_code`, `loc_comment`, `cyclomatic`, `max_nesting`, `param_count`, `return_count`, `call_count`, `is_test`, `visibility_ordinal`, `has_docstring`, `is_trivial` | `C` (12) | float $\ge 0$ | No | AST & function-metric attributes (`extractor.py:290-305`) |
| `20..33` | `undir_seed_dist`, `dir_seed_to_cand_dist`, `dir_cand_to_seed_dist`, `resolved_in_degree`, `resolved_out_degree`, `weighted_in_degree`, `weighted_out_degree`, `typed_degree`, `unresolved_dyn_out_frac`, `seeds_within_k_hops`, `simple_paths_from_seeds`, `graph_b4_ppr_score`, `best_path_resolved_frac`, `tests_in_degree` | `G` (14) | float (`[0..4]`, `[0..50]`, `[0,1]`, $\mathbb{Z}_{\ge 0}$) | **Yes** | Pure topology (`O23`), respects active `--edge-view` (`graph_features.py`) |
| `34..40` | `same_file_best_seed`, `same_class_best_seed`, `dir_tree_dist_best_seed`, `parent_module_bm25f`, `sibling_max_name_bm25`, `import_graph_hop_dist`, `linked_test_max_name_bm25` | `R` (7) | float (`{0,1}`, `[0..10]`, `[0..6]`, $\ge 0$) | No | Seed-relative file/class/import/test context (`extractor.py:306-353`) |
| *Ext-1..2* | `dense_pool_cosine`, `dense_pool_zscore` | `D` (2) | float (`[-1,1]`, `(0,0.5]`) | `B6d`/`B8` only | Pool-restricted `e5-small-v2`; `D2` stores `1/(rk+1)` (`dense.py:232`) |
| *Ext-3* | `file_ppr` | `F` (1) | float `[0, 1]` | `X8` (`B6f/B7f`) only | Exploratory Aider-style file PPR isolated outside frozen 41 columns |

---

## Appendix C: Qualified-Name Grammar and Function Extraction Policy

Authoritative specification verified against `docs/LANGUAGE_SUPPORT.md` and `src/repolens/adapters/`. Duplicates sharing `(repo_rel_path, kind, qualified_name)` receive monotonic 0-indexed `ordinal` in source-position order `(start_line, start_col, start_byte)`.

**TABLE 48 (Appendix C).** Per-Language Qualified Name Construction and Function Policy.

| Language | Module Prefix | Container (`CLASS`) | Callable (`FUNCTION`) | Overloads / Anonymous Lambdas / Declarations |
|---|---|---|---|---|
| **Python** | Dotted module (`pkg.sub.mod`; `__init__.py` $\to$ `pkg.sub`) | `<mod>.<Class>` (nested `.Inner`) | `<mod>.<func>` / `<mod>.<Cls>.<meth>` | `@overload` via `ordinal`; inline `lambda` **not** extracted (calls folded to encloser) |
| **JavaScript / TypeScript** | POSIX path stem (`src/utils/index`) | `<mod>.<Cls>` / `<Interface>` / `<Enum>` | `<mod>.<func>`, arrow/func expr when named (`const f = ()=>`) | Inline `arr.map(x=>...)` folded to encloser; TS overload sigs via `ordinal` |
| **Java** | `<pkg>.<FileStem>` | `<pkg>.<Class>` (nested `.Inner`) | `<pkg>.<Cls>.<m>(<param_types>)` | Overloads distinct via param signature; Java `->` lambdas folded to encloser |
| **Go** | Directory module / pkg | `<mod>.<StructOrInterface>` | `<mod>.<Fn>` or `<mod>.(<Recv>).<Meth>` | Pointer `*T` stripped in receiver `(T)`; anonymous `func()` folded to encloser |
| **C** | POSIX path stem | `<mod>.<StructOrEnum>` | `<mod>.<func>` | Header prototypes extracted as `declaration` when body absent; duplicate via `ordinal` |
| **C++** | POSIX path stem | `<mod>::<ns>::<Cls>` (or `<ns>::<Cls>`) | `<mod>::<ns>::<fn>(<params>)` | Param list encodes overloads; `[](...){}` lambdas folded; templates extracted un-monomorphized |

---

## Appendix D: Per-Language Tier-2 Resolution Capabilities and Golden Fixture Rates

Measured via `tests/integration/test_resolver_goldens.py` (`[src: results/phase2/resolver_fixture_rates.json]`, `[src: docs/LANGUAGE_SUPPORT.md]`). Languages below the `85.0%` fixture pass gate carry mandatory `experimental` status (`O26`, `D-5-15`). Note code discrepancies (`Items 5–6`, Appendix Y): `CppAdapter.capabilities()` (`src/repolens/adapters/c_cpp_adapter.py:493`) still emits `resolution_depth="partial"` rather than `"experimental"`, and structural `IMPLEMENTS` runs exclusively for Go in `native_provider.py:1157-1257` despite `LANGUAGE_SUPPORT.md:78` mentioning TS structural interfaces.

**TABLE 49 (Appendix D).** Resolution Mechanisms, Edge Coverage, and Golden Fixture Pass Rates (`O26`).

| Language | Doc Status (`O26`) | Fixture Pass Rate (`Pass/Total`) | Mechanisms Active | Key Static Limits |
|---|---|---|---|---|
| **TypeScript** | Supported | **100.0%** (`27/27`) | `tsconfig.json` `paths`/`baseUrl`, workspaces, annotations, return prop., explicit `IMPLEMENTS`, `TESTS` | Generic call instantiation & mapped conditional types un-evaluated |
| **JavaScript** | Supported | **97.1%** (`34/35`) | ESM imports, CommonJS `require()`, `new Ctor()` + `this`, CHA, `REFERENCES`, `TESTS` | Dynamic `module.exports = ...` mutations & deep promise chains |
| **Python** | Supported | **94.4%** (`34/36`) | Relative/pkg imports, aliases, annotations, `self`/`cls`, `__init__`, C3 MRO + CHA, `TESTS` | Higher-order callable params & dict dispatch remain `unresolved`/`ambiguous` |
| **C** | Supported | **91.2%** (`31/34`) | Quoted `#include`, same-stem `.h`/`.c` pairing, macro space-retry, fn-ptr `dynamic`, `TESTS` | Macro-generated declarations not expanded (`gcc -E` never run) |
| **Go** | Supported | **88.9%** (`32/36`) | Pkg-directory multi-file resolution, `NewX()`, receivers, **structural `IMPLEMENTS`** (`(name, arity)`), `TESTS` | `interface{}` / `any` skipped; dynamic interface dispatch uses CHA |
| **Java** | Supported | **85.2%** (`23/27`) | Package/static imports, field/param/return types, arity overload filter, DFS MRO + CHA, `@Test` | `Method.invoke` flagged `dynamic`; Spring DI / reflection unresolved |
| **C++** | **Experimental (`<85%`)** | **83.8%** (`31/37`) | Header/TU + `compile_commands.json` `-I`, `using namespace`, class/template/arity, `TEST`/`TEST_F` | Cross-TU namespace aliases, out-of-line overloads, ADL, SFINAE |

---

## Appendix E: Method-to-Confidence Taxonomy (`src/repolens/graph/enums.py`)

Table 50 records every `ResolutionMethod` and its mapped `Confidence` (`enums.py:99-137`). **Code/doc discrepancy (`Item 7`, Appendix Y):** `enums.py:132` maps `TESTS_BY_NAME` to `Confidence.MEDIUM`, whereas runtime emission in `src/repolens/resolve/native_provider.py:1585` sets `Confidence.LOW` (matching the `81,936` low-confidence count observed in `efficiency_and_scaling.json`).

**TABLE 50 (Appendix E).** `ResolutionMethod` $\to$ `Confidence` Mapping and Corpus Counts (`42` Repos, `[calc: efficiency_and_scaling.json]`).

| `ResolutionMethod` | Mapped `Confidence` (`enums.py`) | Runtime Check / Edge Kind | Corpus Emitted Count (Resolved + Ambig + Unres) |
|---|---|---|---|
| `local_binding`, `qualified_name`, `self_this_member`, `constructor` | `high` | Enclosing scope / explicit receiver / `__init__`/`new` | `33,881` + `21,692` + `11,106` + `...` (`high`) |
| `import_binding` | `high` | Bound imported symbol (`calls` & `imports`) | `34,594` resolved; `133,249` external/unresolved |
| `tests_by_call` | `high` | Test directly calls SUT function (`TESTS`) | `23,058` |
| `tests_by_import`, `same_header_decl`, `inherited_member`, `same_package`, `structural_method_set`, `external_tool` | `medium` | Heuristic/structural cross-file (`structural_method_set` Go `IMPLEMENTS`) | `36,584` (`tests_by_import`), `12,590` (`same_header_decl`), `72` (`structural_method_set`) |
| `tests_by_name` | `medium` (`enums`) / **`low` (`native_provider.py:1585`)** | Name-similarity test linking (`TESTS`) | `81,936` (emitted `confidence=low`) |
| `global_unique_name`, `naive_name`, `raw_unresolved` | `low` | Fallback single- or multi-candidate name resolution / unresolved | `59,260` resolved + `106,833` ambig (`global_unique_name`), `300,065` (`raw_unresolved`) |

---

## Appendix F: Diagnostic, `UnresolvedReason`, and `DynamicReason` Taxonomies

Implemented in `src/repolens/graph/enums.py:77-97` (`edge_resolutions` `reason_code`), with full 42-repo observed counts from `[calc: symbols_and_complexity.json]`:
- **`UnresolvedReason` (7 codes):** `EXTERNAL_PACKAGE` (`91,768` calls — resolved to an `EXTERNAL` package/library node), `BUILTIN_OR_STDLIB` (`62,430` — known standard-library/builtin symbol), `NO_CANDIDATE` (`155,604` — zero repository symbol matches name/receiver), `MACRO` (`58,993` — preprocessor macro expansion/call-like macro invocation), `PARSE_PARTIAL` (`20,337` — call lies inside/references a file with `ParseStatus.PARTIAL`), `TEMPLATE_OR_GENERIC` (`14,743` — uninstantiated generic/template call), `UNSUPPORTED_CONSTRUCT` (`0` in audited summary; reserved for syntax outside Tier-1 adapter scope).
- **`DynamicReason` (5 codes, `4,164` calls corpus-wide):** `REFLECTION` (`965`), `EVAL_OR_EXEC` (`19`), `DYNAMIC_IMPORT` (`464`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `THIS_REBINDING` (`1,752`).
- **Parse Diagnostics (`ingest` / `adapters`):** `MACRO_NEUTRALISED_REPARSE`, `SYNTAX_ERROR_PARTIAL`, `SKIPPED_BINARY`, `SKIPPED_OVERSIZE`, `ENCODING_REPLACED`.

---

## Appendix G: Edge-View, Degradation, and Maslov–Sneppen Rewiring Parameters

Implemented in `src/repolens/store/views.py` and `src/repolens/store/degrade.py`:
- **Supported `--edge-view` strings:** `native` (primary Phase 2 resolver), `naive_name` (global name-only provider), `pycg` (Python external import view when indexed), `degrade:<drop>:<seed>:<mode>`, and `shuffled:<seed>`.
- **Degradation modes (`degrade_snapshot_edges`, `degrade.py:18-62`):** Creates read-only SQLite helper table `degraded_<out_view>` and SQL `VIEW <out_view>` (`degraded_edges`, noting `SCHEMA.md:312` called it `v_edges_degraded`). Modes: `random` (drops uniform fraction `drop` sorted by `edge.id`), `by_kind` (drops preferentially non-`CONTAINS` resolution kinds), `by_status` (degrades `resolved` $\to$ `unresolved` or removes resolved links). Corpus dropout grid: `drop in {0.10, 0.25, 0.50}` (Phase 2 `T9`: PageRank $\rho$ stays `0.988` at 10% and `0.922` at 50%), planned `E4` grid `{0.0, 0.2, 0.4, 0.6}` across 5 seeds.
- **Degree-preserving Maslov–Sneppen rewiring (`shuffle_edges_in_memory`, `views.py`):** Restricted strictly within identical `EdgeKind` buckets on `RESOLVED` non-`CONTAINS` edges with valid `dst`. Candidate endpoint swaps $(u_1, v_1), (u_2, v_2) \to (u_1, v_2), (u_2, v_1)$ reject any swap violating $u_1 \ne u_2 \land v_1 \ne v_2 \land u_1 \ne v_2 \land v_1 \ne u_2$ (no self-loops, no no-ops after `D-5-07`), preserving exact node out-degree and in-degree distributions (achieving `55%–90%` rewired edges post-fix).

---

## Appendix H: Hyperparameter Grids, Determinism Controls, and Master Seed Registry

Every pseudo-random operation across indexing, feature construction, evaluation, ML CV, product quizzes/audits, and statistical reporting uses explicit fixed seeds (`src/repolens/` and `docs/paper_source/calc/`):

**TABLE 51 (Appendix H).** Complete Seed, Determinism Flag, and Hyperparameter Grid Registry.

| Component / Task | File / Function | Exact Seed(s) / Formula | Determinism & Grid Specification |
|---|---|---|---|
| **RQ-A Eval Bootstrap & Rewire** | `eval/metrics.py`, `eval/runner.py`, `views.py` | `20260101` | `10,000` cluster-bootstrap resamples; `shuffled:20260101` |
| **O1/O2 Corpus & Splits + Blind Pool** | `qa/splits.py`, `qa/benchmark.py` | `20260301` | SHA-256 `(seed, lang, name)` tie-break; `(seed, qid)` blind candidate shuffle |
| **Ranker Master Seed (`DEFAULT_SEED`)** | `rank/learners.py:21`, `rank/cv.py:277` | `20260101` (outer fold $f$ uses `seed + f`) | **`lr` grid (4):** `C in {0.01, 0.1, 1.0, 10.0}`, `lbfgs`, `max_iter=1000`, `class_weight="balanced"`, inner `StandardScaler`. **`lgbm_gbdt`/`lgbm_ranker` grid (32):** `num_leaves in {4, 8}`, `min_data_in_leaf in {20, 50}`, `learning_rate in {0.03, 0.1}`, `feature_fraction in {0.7, 1.0}`, `lambda_l2 in {1.0, 10.0}`, `n_estimators=300` (`early_stopping=20`), `num_threads=1`, `deterministic=True`, `force_col_wise=True` |
| **Two-Stage Cluster Bootstrap** | `exp/stats.py:28-29,243` | `20260101` (`H2` interaction uses `20260101 + 17`) | `10,000` paired cluster+within-cluster resamples |
| **Monte Carlo Power Sim (`O25`)** | `exp/stats.py:325` | `20260101` (`sim s` uses `seed + s + 1`) | `120` simulations (`results/phase4/dev/simulate_stats.json`) |
| **Learning Quizzes & Audits (`F1`/`F2`/`F3`)** | `learn/quiz/engine.py`, `learn/audit.py` | `42` (quiz); `20260701` (`F1`); `20260702` (`F2`) | Deterministic option shuffling + Leitner sampling (`n=30` explain, `n=50` findings) |
| **Exploratory & Derived Scripts (`D-7-01`, `D-7-02`)** | `docs/paper_source/calc/*.py` | `20260101` | `1,000` Dirichlet MC vectors (`calc_capability_and_pareto.py`); `10,000` corpus bootstrap (`calc_efficiency_and_scaling.py`, `calc_symbols_and_complexity.py`); `2,000` dev bootstrap (`calc_exploratory_summary.py`) |

---

## Appendix I: Complete 42-Repository Corpus Inventory

Table 52 lists all 42 pinned repositories across all 7 languages (`[calc: calc_corpus_table.py -> out/corpus_42_table.json]`). Repositories marked `WEAK_ONLY` never enter human QA or `TRAINVAL`/`TEST` pools. Licence `"unverified"` for `nlohmann-json` and `date-fns` reflects exact metadata field entries in `corpus/manifest.yaml`.

**TABLE 52 (Appendix I).** All 42 Pinned Corpus Repositories Sorted by Language and Repository Name (`LOC_code` Sum = `2,596,622`).

| Repo | Lang | $\text{LOC}_{\text{code}}$ | `eval_role` | `ml_split` (Fold) | Clean Parse | Licence | Commit (`[:10]`) |
|---|---|---|---|---|---|---|---|
| `cjson` | c | 17,237 | heldout | `WEAK_ONLY` (-) | 0.7636 | MIT | `6d9f2443ab` |
| `jansson` | c | 19,709 | dev | `TRAINVAL` (1) | 0.6863 | MIT | `02f54e2701` |
| `libuv` | c | 97,717 | heldout | `TEST` (-) | 0.8010 | MIT | `38a2ba8008` |
| `llhttp` | c | 13,013 | dev | `TRAINVAL` (0) | 0.9130 | MIT | `2c4ac104bc` |
| `sds` | c | 1,833 | heldout | `WEAK_ONLY` (-) | 0.7500 | BSD-2-Clause | `5347739b15` |
| `doctest` | cpp | 38,622 | dev | `TRAINVAL` (3) | 0.4254 | MIT | `d44d4f6e66` |
| `fmt` | cpp | 62,110 | heldout | `TRAINVAL` (4) | 0.5783 | MIT | `7914b746bb` |
| `nlohmann-json` | cpp | 281,996 | heldout | `WEAK_ONLY` (-) | 0.6345 | unverified | `322063822f` |
| `spdlog` | cpp | 27,863 | heldout | `TEST` (-) | 0.1899 | MIT | `71ab85cdcd` |
| `yaml-cpp` | cpp | 104,418 | dev | `TRAINVAL` (2) | 0.6961 | MIT | `ea41c141de` |
| `chi` | go | 10,968 | dev | `TRAINVAL` (1) | 1.0000 | MIT | `c64ed7d663` |
| `cobra` | go | 15,045 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `adbc881390` |
| `gin` | go | 22,203 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `eb4d4b52e5` |
| `testify` | go | 21,184 | heldout | `TRAINVAL` (0) | 1.0000 | MIT | `87a7b9d576` |
| `viper` | go | 6,603 | dev | `TRAINVAL` (2) | 1.0000 | MIT | `528f7416c4` |
| `zap` | go | 17,856 | heldout | `TRAINVAL` (3) | 1.0000 | MIT | `4892335e05` |
| `gson` | java | 45,577 | heldout | `TRAINVAL` (4) | 1.0000 | Apache-2.0 | `33f760fa9e` |
| `javapoet` | java | 11,217 | heldout | `TEST` (-) | 1.0000 | Apache-2.0 | `b9017a9503` |
| `moshi` | java | 28,114 | heldout | `TRAINVAL` (2) | 1.0000 | Apache-2.0 | `aa414fc545` |
| `picocli` | java | 479,622 | dev | `WEAK_ONLY` (-) | 0.9954 | Apache-2.0 | `10509c0af8` |
| `retrofit` | java | 139,238 | dev | `TRAINVAL` (0) | 1.0000 | Apache-2.0 | `6687f771fb` |
| `spark` | java | 12,554 | heldout | `TRAINVAL` (1) | 1.0000 | Apache-2.0 | `1973e402f5` |
| `axios` | javascript | 71,548 | heldout | `TEST` (-) | 1.0000 | MIT | `1ac7a189c4` |
| `chalk` | javascript | 1,267 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `72110019e1` |
| `commander` | javascript | 19,630 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `a5a7dc084d` |
| `express` | javascript | 20,666 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `43fca52d28` |
| `koa` | javascript | 10,722 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `2862e789fc` |
| `sinon` | javascript | 38,360 | dev | `TRAINVAL` (0) | 1.0000 | BSD-3-Clause | `c7b9529e6b` |
| `yargs` | javascript | 25,808 | dev | `TRAINVAL` (4) | 1.0000 | MIT | `86424913ad` |
| `attrs` | python | 23,837 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `024bf01402` |
| `click` | python | 31,003 | dev | `TRAINVAL` (1) | 1.0000 | BSD-3-Clause | `08b803cf32` |
| `fastapi` | python | 285,410 | heldout | `WEAK_ONLY` (-) | 1.0000 | MIT | `0ff563d328` |
| `httpx` | python | 27,737 | heldout | `TRAINVAL` (2) | 1.0000 | BSD-3-Clause | `e347fb5e93` |
| `pytest-dev` | python | 7,792 | dev | `TRAINVAL` (3) | 1.0000 | MIT | `38e558f33f` |
| `rich` | python | 60,115 | heldout | `TEST` (-) | 1.0000 | MIT | `3a109ccdff` |
| `typer` | python | 38,333 | heldout | `TEST` (-) | 1.0000 | MIT | `ee53314c1a` |
| `date-fns` | typescript | 150,446 | dev | `WEAK_ONLY` (-) | 0.9972 | unverified | `a9739fb3e5` |
| `hono` | typescript | 84,355 | dev | `TRAINVAL` (4) | 0.9824 | MIT | `717dc17cb8` |
| `immer` | typescript | 49,441 | heldout | `TRAINVAL` (1) | 0.9836 | MIT | `b80ac34777` |
| `ky` | typescript | 34,439 | heldout | `TEST` (-) | 1.0000 | MIT | `3541888878` |
| `zod` | typescript | 129,574 | heldout | `WEAK_ONLY` (-) | 0.9924 | MIT | `9758cb66f4` |
| `zustand` | typescript | 11,440 | dev | `TRAINVAL` (0) | 0.9038 | MIT | `e76346b36c` |

---

## Appendix J: Human Annotation Protocol Summary (`docs/BENCHMARK_GUIDELINES.md`)

1. **Human-only authorship:** Queries (`bench/questions/<repo>.yaml`, min length `8` chars, validated by `validate_questions`) span `exact_symbol`, `behaviour_how`, `control_flow`, `dependency`, `error_path`, `test_coverage`; zero LLM generation or pasted line/ID spoilers allowed.
2. **Blind pooling (`qa pool`):** Union of top-10 candidates per query across `B1`–`B5`, hashed and deterministically shuffled (`seed=20260301`) with `system_ranks`, scores, and resolution internals stripped into `provenance.private.json`.
3. **Rubric `{0, 1, 2}`:** `2 = Direct Evidence / Primary Target`, `1 = Supporting / Contextual`, `0 = Irrelevant`. Graded offline in `label_pack.html`.
4. **Agreement & Refusal Gates:** Overlapping subsets compute Cohen's $\kappa$ and quadratic weighted $\kappa_w$ (`Eq. (34)`); `exp/guards.py` blocks `--stage final` unless `bench/FROZEN.lock` exists, `bench/labels/final.jsonl` passes `verify_qrels`, inter-rater agreement meets $\ge 0.60$, `ANALYSIS_PLAN.md` `SIGNED:` digest matches SHA-256, and git working tree is clean (`preconditions_status.json`).

---

## Appendix K: Decisions Log Summary and Corrections Timeline (`docs/DECISIONS.md`)

All architecture, experimental, product, and audit-remediation choices are tracked chronologically in `docs/DECISIONS.md`:
- **Phase 1 (`D-1-01`–`D-1-08`):** Offline/no-LLM core guarantee (`ADR-001`), exclusion of `dst`/status from `id_edge` (`ADR-002`), byte-span + `content_hash` `SourceReader` (`ADR-003`), non-null module `src` (`ADR-004`), Python enrichment alignment (`ADR-006`), path-invariant `graph_hash` (`ADR-007`), subprocess isolation (`ADR-008`).
- **Phase 2 (`D-2-01`–`D-2-15`):** Default docstrings/signatures, macro-neutralized C/C++ space-preserving retry (`D-2-02`), `coverage_code` vs `coverage_all` (`D-2-03`), `AUTO_PARALLEL_MIN_FILES=300` (`D-2-06`; runtime threshold later set `<=24` files in `runner.py:42`).
- **Phase 3 (`D-3-01`–`D-3-06`):** Benchmark selection fallback notes (`D-3-01`), SWE-bench screening (`D-3-05`), `intfloat/e5-small-v2` selection on 484 proxy queries (`D-3-06`).
- **Phase 4 (`D-4-01`–`D-4-05`):** Initial `O2` `fmt` amendment (`D-4-01`), E5 query/passage prefix fix (`:e5v2` cache bump, `D-4-02`), zero-pickle JSON model serialization & nested CV early-stop design (`D-4-04`), SWE-bench cap increase to `<=350 KLOC` (`D-4-05`, 425 instances).
- **Phase 5 Audit Remediation Timeline (`D-5-01`–`D-5-15`, resolving `OD-1`–`OD-4`):**
  1. **`O16` / `D-5-01` (Lexical Purity):** Restored `L6` to pure-lexical `query_token_coverage`, isolated `x_L` from all graph imports (`features/lexical.py`), and moved Aider `file_ppr` outside the 41 frozen features (`X8`).
  2. **`D-5-07` & `O25` / `D-5-14` (`shuffle_edges_in_memory` Bug Fix):** Replaced always-true `v1 in (u2, v1)` predicate that caused zero actual swaps in Maslov–Sneppen rewiring; rebuilt all 22 `TRAINVAL` `shuffled:20260101` feature matrices cleanly (`tests/unit/test_views_v3.py` enforces `rewired_count > 0`).
  3. **`D-5-08`–`D-5-11`:** Fixed PyCG LaTeX macro extraction (`0.929 / 0.786 / 0.750`), lazy `[rank]` imports for zero-extra CLI execution, `weighted_kappa` key in `guards.py`, and Windows drive-relative path rejection (`C:...` -> `403`).
  4. **`O23` / `D-5-12` (Schema `1.0.1` $\to$ `1.0.2` Restoration):** Eliminated misplaced BM25/complexity/path leakage, isolated `x_G` (`G1`–`G14`) in `graph_features.py`, locked schema hash `81860d5e8db45b9e`, and regenerated all 22 `TRAINVAL` feature caches.
  5. **`O24` / `D-5-13` (`fmt` $\to$ `spdlog` Exemption):** Indexed all 8 `TEST` DBs, moved macro-tuned `fmt` to `TRAINVAL` fold 4, retained `spdlog` (`clean_parse_rate=0.1899`) under explicit `clean_parse_exceptions` in `bench/splits.json`.
  6. **`O26` / `D-5-15` (C++ `experimental` Classification):** Expanded Go (`36`), C (`34`), C++ (`37`) fixtures and graded C++ `83.8%` as `experimental`.
- **Phase 6 Product UI & Security (`D-6-01`–`D-6-06`):**
  - `D-6-01`: Part-bounded pure-Python `parse_multipart_form_data` (`security.py`) without adding `python-multipart`.
  - `D-6-02`: Raw ASGI `_SecurityASGIMiddleware` + sync `/static/*` path checks compatible with Uvicorn and sync test clients.
  - `D-6-03`: Default zero-arg `repolens ui` opens Landing page (`offline=False` unless `--offline`/`REPOLENS_OFFLINE=1`), preserving direct `db_path`/`source_path` startup with `offline=True`.
  - `D-6-04`: Windows extended-length `\\?\` prefix (`_win_long_path` in `retrieve/bm25.py`) when `.idx.pkl.gz` paths reach `>= 240` chars, fixing `MAX_PATH` without mutating cache keys.
  - `D-6-05`: Strict loop `while norm.startswith("./")` in `validate_rel_archive_path` (`security.py`) fixing `"../../evil.py"` `.lstrip("./")` traversal risk.
  - `D-6-06`: `_looks_like_concept_target` guard (`ask/router.py`) preventing `DEFINE` regex from swallowing multi-word prose concept queries.
- **Phase 7 Comparative & Learning Workspace (`D-7-01`–`D-7-08`):**
  - `D-7-01`–`D-7-03`: Strictly `eval_role=dev` post-hoc comparative metrics, CCI sensitivity across 1,000 Dirichlet weights, and code-over-doc fidelity + `NOT-RUN` rules.
  - `D-7-04`: Line explainer delimiter filtering (`explain_line.py`), dropping generic fallback `<5%` on all `7 dev` repos (`0.00%–3.34%`).
  - `D-7-05`–`D-7-08`: Isolated `learn.db` Schema `v2` keyed by `(graph_hash, content_hash)`; mandatory `draft-needs-review` labeling (`316` items); zero-`innerHTML` DOM construction in `learn.js`; non-grading `explain_back` keyword check + premise-verified `interview/engine.py`.

---

## Appendix L: Technical Glossary

- **`A5 Pool`:** Multi-channel deterministic candidate pool (`<= 300`) fusing `B2` (top-100), `B0` (top-100), `B5` (top-50), and up to 2-hop undirected typed neighbors (`O11`, `pool.py`).
- **`B0`–`B5`:** Unsupervised offline retrievers (`exact_match`, `flat_bm25`, `bm25f`, `bm25f_1hop`, `bm25f_ppr`, `aider_file_ppr`, `e5-small-v2`).
- **`B6` / `B7` / `B8`:** Supervised LTR systems (`L+C+R`, `L+C+R+G`, `L+C+R+G+D`). Exploratory `B6f`/`B7f` append `file_ppr` (`X8`).
- **`C1` / `C1b` / `C2`:** Structural placebo (5-seed `x_G` permutation within-query / across-pool) and pooling (`bm25only`) controls (`E2`, `E6`).
- **`CCI(t)`:** Normalized Capability Coverage Index over `D1`–`D9` (`Eq. (55)`), explicitly descriptive.
- **`O17` / `O18` (`E8`):** Byte-deterministic templated evidence bundles and their 150-bundle human factual validity audit protocol.
- **`O16` / `O23`:** Feature purity & `v1.0.2` (`81860d5e8db45b9e`) physical structural isolation guarantees.
- **`Tier 0 / Tier 1 / Tier 2`:** Progressive file metadata, Tree-sitter AST, and multi-method resolution capabilities.

---

## Appendix M: Comparative Study Tool Inventory (`eval/tools/` & External Platforms)

**TABLE 53 (Appendix M).** Full Inventory of Benchmarked and Reviewed Offline Tools (`[src: T10_tool_availability.csv]`, `THIRD_PARTY.md`, `D-7-03`).

| Tool Name | Version | Licence | Install / Execution Method | Benchmark Configuration Used | Language & Run Status |
|---|---|---|---|---|---|
| **`RepoLens`** | `0.1.0` | `OWNERS TO DECIDE` | Local editable `.venv` (Python `3.13.3`) | `IndexConfig(providers=("native","naive_name"), jobs="auto")` | All 7 langs (`42/42` ran cleanly) |
| **`ripgrep`** (`rg`) | `16.0.0` (`669cb4c755`) | MIT / Unlicense | WinGet binary (`rg.EXE`) | Fixed file list via temp target/args, regex def patterns | All 7 langs (`42/42` ran cleanly) |
| **`Universal Ctags`** | `6.1.0` (`v6.1.0`) | GPL-2.0 | WinGet binary (`ctags.EXE`) | `--fields=+KnS --output-format=json -L <filelist>` | All 7 langs (`42/42` ran cleanly) |
| **`tree-sitter` tags** | `0.25.2` | MIT | Bundled Python bindings subprocess | Bundled `.scm` tag extraction over `collect_repolens_file_list` | All 7 langs (`42/42` ran cleanly) |
| **`Python ast` oracle** | Python stdlib `3.13.3` | PSF | Subprocess `ast.parse` walker | Exact `FunctionDef`, `AsyncFunctionDef`, `ClassDef` | Python only (`7/7` corpus, `2/2` dev) |
| **`lizard`** | `1.26.1` | MIT | `.venv` Python CLI subprocess | Default CCN rules over exact filtered file list | All 7 langs (`42/42` ran cleanly) |
| **`radon`** | `6.0.1` | MIT | `.venv` Python CLI subprocess | `radon cc -j` over filtered `.py` file list | Python only (`7/7` corpus, `2/2` dev) |
| **`aider_style`** | `networkx 3.7` | Apache-2.0 (`ts` MIT) | Reimplemented file reference-graph + `nx` PPR | Undirected cross-file ref graph from `ts` tags + definitions, $\alpha=0.85$ | All 7 langs (`42/42` ran; `aider-chat` CLI `NOT-RUN`) |
| **`PyCG`** | `0.0.8` | Apache-2.0 | Isolated `.eval_venvs/pycg` venv | Default interprocedural entry over filtered `.py` files | Micro suite + **`2/7` Python** (`pytest-dev`, `httpx`; crashed/timeout on 5/7) |
| **`SCIP` indexers** | Various | Apache-2.0 | Not installed | Compiler-env `scip-{python,ts,java,go,clang}` | **`NOT-RUN`** (external compiler toolchains unavailable) |
| **`CodeQL` CLI** | External | GitHub CodeQL Terms | Not installed | Excluded due to restrictive licence | **`NOT-RUN`** (restrictive third-party benchmark licence) |
| **`Joern` / `Semgrep` / `OpenGrok`** | External | Apache / LGPL / CDDL | Not installed | Heavy JVM / external engines outside offline benchmark env | **`NOT-RUN`** |
| **`Understand` / `Sourcetrail`** | External | Commercial / GPL (archived) | Not installed | Proprietary GUI/CLI (`Understand`); discontinued (`Sourcetrail`) | **`NOT-RUN`** |
| **`CodeWiki` / `local-ai-generate-docs` / `LocalRAG-Pro` / `LocalLLM`** | Upstream OSS | MIT / ISC | Inspected docs/architectural patterns only (`THIRD_PARTY.md`) | Deterministic patterns adapted (`wiki.py`, `impact.py`, `hybrid_rag.py`, `ollama_client.py`) | **`NOT-RUN`** (LLM upstream dependencies excluded) |

---

## Appendix N: Evidence Audit Trail for Comparison Matrix Cells (`D1`–`D9`)

Every score `●` (`1.0`), `◐` (`0.5`), or `○` (`0.0`) in Table 26 reflects either direct verified execution (Sections 5.4–5.5) or documented tool manuals cited in Section 2 (Part 2):
- **Measured Tools:** `RepoLens Full/P1` (`src/repolens/` code & 42-repo outputs), `ripgrep` (stateless NFA scanner; `D1–D3=0`, `D4=0.5` line span, `D9=1.0`), `Universal Ctags` & `tree-sitter tags` (`D1=0.5` flat tags, `D2–D3=0`, `D7=0` in full batch wrappers), `lizard` & `radon` (`D1–D3=0`, `D4=0.5` function metrics, `D6=0.5` polyglot `lizard` vs `0.0` Python-only `radon`), `aider_style` (`D1–D4=0.5` file graph PPR + snippet), `PyCG` (`D1–D2=0.5` Python call graph, `D6=0` crashes `5/7` Python repos).
- **Documented `NOT-RUN` Tools:** `CodeQL` (`D1–D2=1.0` relational AST/dataflow DB, `D3=0`, `D8=1.0` QL, `D9=0` source-available/benchmark restricted), `SCIP` (`D1=0.5`, `D2=1.0` compiler symbols, `D7=0.5`), `Joern` (`D1=1.0` CPG, `D2=0.5`, `D8=1.0`), `Semgrep` (`D1–D2=0.5`, `D8=1.0`), `OpenGrok/Zoekt` (`D1=0.5`, `D3=0.5` search scoring, `D7=0.5`), `Understand` (`D1–D2=1.0`, `D9=0` commercial), `Sourcetrail` (`D1=1.0`, `D2=0.5`, `D9=0.5` archived).

---

## Appendix O: Deterministic Calculation, Product Inventory, & Audit Scripts Index

All quantitative derived analyses, bootstrap intervals, scaling regressions, Pareto sets, product inventories, and verification checks in Sections 0, 3, 5, 6, and 7 are generated deterministically by Python scripts under `docs/paper_source/calc/`, verified via double-run byte identity checks (`sha256` identical across repeated executions):

**TABLE 54 (Appendix O).** Calculation, Product Inventory, and Master Verification Scripts (`docs/paper_source/calc/`).

| Script (`docs/paper_source/calc/`) | Seed | Primary Inputs Read | Output JSON / Markdown / Figures | Repeat Match Status |
|---|---|---|---|---|
| `run_exploratory_dev.py` (`EXPLORATORY`) | `20260101` | `16` `eval_role=dev` cloned repos + local binaries/DBs | `raw/exploratory_dev_study.json` (142,215 B) | Deterministic read-only run |
| `calc_corpus_table.py` | — | `corpus/manifest.yaml`, `bench/splits.json`, `corpus_stats.csv`, `eval_calls_final.json` | `out/corpus_42_table.json` | Verified Identical (`57625D10...`) |
| `calc_efficiency_and_scaling.py` | `20260101` | `eval_efficiency_final.json`, `eval_incremental.json`, `f1_jobs_scaling.csv`, `eval_retrieval_efficiency.json`, `feature_views_summary.json`, `task0_audit.json` | `out/efficiency_and_scaling.json` | Verified Identical (`A55169BE...`) |
| `calc_symbols_and_complexity.py` | `20260101` | `eval_symbols_final.json`, `eval_complexity_final.json`, `eval_calls_final.json`, `eval_imports_final.json`, `eval_tests_final.json`, `eval_pycg_micro.json`, `eval_robustness_final.json` | `out/symbols_and_complexity.json` | Verified Identical (`FCC270DE...`) |
| `calc_capability_and_pareto.py` | `20260101` | `efficiency_and_scaling.json`, `symbols_and_complexity.json`, `exploratory_dev_study.json` + Phase 2 JSONs | `out/capability_and_pareto.json` + Figs `F_C1`–`F_C7` (`.png/.pdf`) | Verified Identical (`81D6320E...`) |
| `calc_exploratory_summary.py` (`EXPLORATORY`) | `20260101` | `raw/exploratory_dev_study.json` | `out/exploratory_dev_summary.json` + Figs `F_C8`, `F_C9` (`.png`) | Verified Identical (`7529A0DF...`) |
| `calc_product_inventory.py` | — | `src/repolens/{ask/rules.yaml,learn/,ui/server.py}`, `pyproject.toml`, `docs/img/*`, `paper/figures/*` | `out/product_inventory.json` | Verified Identical twice (`f8451f0a...`) |
| `generate_product_appendices.py` | — | `out/product_inventory.json`, `src/repolens/ask/rules.yaml`, `docs/paper_source/NUMBERS_INDEX.csv` | `_build/part_07b_appendices_p_to_z.md` (Appendices P–T & NUMBERS INDEX rows) | Deterministic (run twice, byte-identical) |
| `verify_master_numbers.py` & `assemble_and_audit_master.py` | — | All `results/`, `bench/`, `out/*.json`, `_build/part_*.md`, `docs/REPOLENS_PAPER_MASTER.md` | Master file concatenation + Section 9 Automated Self-Audit | Deterministic verification pass |

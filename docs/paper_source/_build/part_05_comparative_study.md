# 5. Comparative Study Against Existing Offline Code-Understanding Methods

This section addresses Research Questions **RQ-A1**, **RQ-A2**, and **RQ-A3**: precisely *what* RepoLens does differently from existing offline code-understanding tools, *how different* its structural outputs and disagreements are across 42 repositories in 7 languages, and *how efficient* it is in both absolute cost and capability-normalized trade-offs. Results combine frozen 42-repository Phase 2–3 measurements (`[src: results/phase2/...]`), deterministic derived calculations (`[calc: ...]`), and post-hoc exploratory comparisons restricted strictly to the 16 `eval_role=dev` repositories (`D-7-01`, labeled **`EXPLORATORY/POST-HOC`**). External tools that could not be installed cleanly offline or carry third-party benchmarking licence limits are marked **`NOT-RUN`** with explicit documentation-verified cells cited only where directly observed in reviewed workspace sources. We also include a compact, documented-capability comparison of the Phase 6/7 Learning Workspace against workspace-documented comprehension aids (`CodeWiki`, `local-ai-generate-docs`, `LocalRAG-Pro`, `LocalLLM`) with zero user-performance claims (`IMPLEMENTED+NOT-USER-EVALUATED`).

---

## 5.1 Method Taxonomy and Operational Scope

We define an **offline code-understanding method** as any static tool or pipeline that, given local source files and **zero** network access or generative LLM inference at analysis time, derives lexical indices, symbol tables, cross-reference/call graphs, complexity metrics, importance rankings, or traceable code explanations. Table 25 organizes sixteen representative tools spanning all relevant offline families alongside two RepoLens configurations: **`RepoLens P1`** (parse + AST + metric + containment graph ingestion, schema Phase 1) and **`RepoLens Full`** (full pipeline including cross-file edge resolution, BM25F/PPR retrieval indexing, and deterministic evidence readiness).

**TABLE 25.** Taxonomy of Offline Code-Understanding Methods Considered in This Study.

| Family | Representative Tool(s) | Input Required | Internal Representation | Primary Output | Ref. Resol.? | Ranks? | Explains? | Determinism Guarantee | Languages (in study/tool) | Incremental Support |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Lexical search | `ripgrep` (`rg 16.0.0`) | Raw files | Streaming NFA/DFA byte matcher | Line matches & regex hits | No | No | No (match lines) | Deterministic file-order flags | All text | N/A (rescan) |
| 1. Lexical index | `OpenGrok`, `Zoekt` | Raw repo | Inverted trigram/ctags index | Web/CLI hit snippets | Limited (`ctags` links) | TF-IDF/recency heuristics | No (snippets) | Index deterministic | Polyglot | Documented (`NOT-RUN`) |
| 2. Symbol taggers | `Universal Ctags 6.1.0` | Source files | Regex + hand-written scanners | Flat line-tagged symbol table | No | No | No | Sorted tag output | >100 langs (7 tested) | File append (wrapper full) |
| 2. CST taggers | `tree-sitter` tags | Source files | Concrete syntax trees + `.scm` | Filtered symbol tag list | Heuristic tags only | No | No | Deterministic per file | Polyglot (7 tested) | Re-parse tree (wrapper full) |
| 2. Compiler indexers | `SCIP` indexers | Compiler env / AST | Language-specific semantic AST | Typed occurrence protobufs | Full compiler | No | Hover types only | Build-env dependent | Per-language (`NOT-RUN`) | Documented per-pkg |
| 3. Ref-graph ranking | `Aider` repo map (`aider_style`) | Source files + TS tags | Undirected file-level ref multigraph | PageRank-ranked context snippet | Name-match heuristic | File PageRank | No (snippet only) | Seeded/fixed graph PPR | Polyglot (7 tested) | None in static map |
| 4. Python call graph | `PyCG 0.0.8` | Python `.py` AST | Interprocedural assignment graph | JSON caller $\to$ callee pairs | Flow/class-sensitive Py | No | No | Deterministic per run | Python only (2/7 ran) | None (whole program) |
| 5. Code-as-data | `CodeQL`, `Joern`, `Semgrep` | Source + build DB (CodeQL) | Relational/CPG/AST database | Query matches / taint alerts | Compiler (`CodeQL`) / intra-proc | Rule severity | Alert flow paths | Deterministic per DB | Polyglot (`NOT-RUN`) | Partial (`Semgrep`/`CodeQL`) |
| 6. Comprehension IDEs | `Understand`, `Sourcetrail` | Project + build/compdb | Entity-relation GUI database | Call/ref browser & metrics | Full / partial per lang | None | UI edge list | Deterministic DB | Polyglot (`NOT-RUN`) | Project incremental |
| 7. Metrics counters | `lizard 1.26.1`, `radon 6.0.1` | Source files | Token state machine (`lizard`) / Py AST (`radon`) | Function CC, NLOC, tokens | No | No | No | Deterministic | Polyglot (`lizard`), Py (`radon`) | Stateless rescan |
| **RepoLens P1** | `repolens index` (Phase 1) | Source files (no build req.) | SQLite `GraphIR` (`FILE/CLASS/FUNC`) + FTS5 | Normalized defs, AST metrics, `CONTAINS` | No (containment only) | Via `BM25F` index | Def metadata | SHA-256 `graph_hash` + byte offsets | 7 languages (native) | Parse-cache skip (`1.09–1.22x`) |
| **RepoLens Full** | `repolens index` + retrieve + evidence | Source files (+ optional `compile_commands`) | Polyglot typed `GraphIR` + `EdgeResolutionRecord` | Typed graph, BM25F/PPR/LTR ranks, O17 bundles | Status-labeled multi-method | `B0..B8` (`O10` CV LTR) | Templated `VERIFIED`/`INFERRED`/`LIMITATION` | Byte-deterministic JSON/SQLite | 7 languages (`C++` experimental) | Parse-cache skip (`1.09–1.22x`) |

---

## 5.2 Nine-Dimensional Architectural Comparison and Capability Coverage Index (`D1`–`D9`)

To evaluate **RQ-A1** (*what RepoLens does differently*) systematically without cherry-picking strengths, we score all sixteen offline methods across nine architectural dimensions `D1`–`D9` (`D-7-02`, `[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`) using discrete scores $s_{t,d} \in \{0.0 (\circ),\; 0.5 (\◐),\; 1.0 (\bullet)\}$ anchored to verified runs or reviewed documentation:
- **`D1` Internal Representation:** `0.0` stateless text/per-function stream; `0.5` flat tag list, file ref-graph, or single-kind call map; `1.0` persistent multi-entity typed graph / CPG / relational database.
- **`D2` Reference Resolution Semantics:** `0.0` none; `0.5` heuristic name/local matching without explicit epistemic status; `1.0` compiler-accurate binding or explicit multi-status resolution labeling (`RESOLVED / AMBIGUOUS / DYNAMIC / UNRESOLVED`) with reason codes and candidate sets.
- **`D3` Relevance Ranking:** `0.0` none; `0.5` lexical scoring (`BM25`/`regex`) or static centrality (`Aider` file PPR); `1.0` joint lexical, typed graph, and supervised cross-validated learning-to-rank (`B6`–`B8`) on a unified pool.
- **`D4` Traceable Explanation / Evidence:** `0.0` none; `0.5` file/line spans or raw flow matches without abstention logic; `1.0` deterministic byte-verified statement templates (`VERIFIED` / `INFERRED` / `LIMITATION` + `NO_RESOLVED_PATH` abstention).
- **`D5` Reproducibility & Determinism:** `0.0` non-deterministic or online-dependent; `0.5` deterministic output on single invocation; `1.0` content-addressed canonical IDs, SHA-256 `graph_hash`, locked schema hash (`81860d5e8db45b9e`), and seeded CV determinism.
- **`D6` Polyglot Coverage & Capability Honesty:** `0.0` single-language only without failure taxonomy; `0.5` multi-language without machine-readable partial-parse/depth caveats; `1.0` polyglot with per-language capability manifests, partial-parse rates, and explicit experimental labels.
- **`D7` Incremental Indexing:** `0.0` full rescan; `0.5` documented/partial incremental DB update (`CodeQL`, `Semgrep`, `SCIP`, `Sourcetrail`, `Understand`, `OpenGrok`); `1.0` content-hash incremental parse cache verified to emit bit-identical `graph_hash` (`T8`).
- **`D8` Query Model Flexibility:** `0.0` fixed batch dump only (`lizard`, `radon`, `pycg`); `0.5` regex/tag lookup or snippet map (`ripgrep`, `ctags`, `tree-sitter tags`, `aider_style`); `1.0` structural graph/rule queries OR multi-mode NL + symbol + structural queries (`CodeQL`, `Joern`, `Semgrep`, `RepoLens`).
- **`D9` Local Offline Deployment & Licence:** `0.0` proprietary or restrictive source-available/build-coupled (`CodeQL`, `Understand`); `0.5` server/JVM/heavy or archived standalone (`OpenGrok`, `Joern`, `Sourcetrail`, `SCIP`, `Semgrep`, `PyCG` unmaintained); `1.0` lightweight single-command FOSS local execution (`MIT`/`BSD`/`Apache`/`GPL`).

**TABLE 26.** Architectural Capability Matrix (`●` = 1.0 Full, `◐` = 0.5 Partial, `○` = 0.0 Absent) and Capability Coverage Index (`CCI`) with Sensitivity Bounds (`[calc: calc_capability_and_pareto.py -> out/capability_and_pareto.json]`).

| Tool / Method | `D1` Repr | `D2` Resol | `D3` Rank | `D4` Evid | `D5` Repro | `D6` Lang | `D7` Incr | `D8` Query | `D9` Deploy | $\text{CCI}_{\text{eq}}$ | $\text{CCI}_{\text{prio}}$ | MC Mean [P05, P95] | MC Rank Med [Min–Max] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **`repolens_full`** | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | `●` | **1.000** | **1.000** | 1.000 [1.000, 1.000] | 1.0 [1–1] |
| **`repolens_p1`** | `●` | `○` | `○` | `◐` | `●` | `●` | `●` | `◐` | `●` | **0.667** | 0.577 | 0.664 [0.444, 0.860] | 2.0 [2–10] |
| `codeql` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `○` | **0.556** | 0.577 | 0.553 [0.364, 0.742] | 3.0 [2–15] |
| `scip_indexers` (`NOT-RUN`, docs) | `◐` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.501 [0.376, 0.635] | 7.0 [2–13] |
| `semgrep` (`NOT-RUN`, docs) | `◐` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `●` | `◐` | **0.500** | 0.462 | 0.499 [0.371, 0.624] | 7.0 [2–13] |
| `understand_scitools` (`NOT-RUN`, docs) | `●` | `●` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | **0.500** | 0.539 | 0.498 [0.329, 0.668] | 6.0 [3–16] |
| `aider_style` (measured) | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.500** | 0.500 | 0.498 [0.366, 0.616] | 7.0 [2–10] |
| `sourcetrail` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.500** | 0.500 | 0.497 [0.377, 0.618] | 7.0 [3–13] |
| `joern_cpg` (`NOT-RUN`, docs) | `●` | `◐` | `○` | `◐` | `◐` | `◐` | `○` | `●` | `◐` | **0.500** | 0.500 | 0.494 [0.320, 0.658] | 7.0 [2–15] |
| `opengrok_zoekt` (`NOT-RUN`, docs) | `◐` | `○` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | `◐` | **0.444** | 0.423 | 0.443 [0.336, 0.497] | 9.0 [2–16] |
| `tree_sitter_tags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 11.0 [4–12] |
| `universal_ctags` (measured) | `◐` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.389** | 0.346 | 0.385 [0.230, 0.552] | 12.0 [5–13] |
| `ripgrep` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `◐` | `●` | **0.333** | 0.269 | 0.333 [0.172, 0.512] | 13.0 [6–14] |
| `lizard` (measured) | `○` | `○` | `○` | `◐` | `◐` | `◐` | `○` | `○` | `●` | **0.278** | 0.231 | 0.278 [0.118, 0.470] | 14.0 [7–15] |
| `pycg` (measured Python subset) | `◐` | `◐` | `○` | `◐` | `◐` | `○` | `○` | `○` | `◐` | **0.278** | 0.308 | 0.275 [0.145, 0.405] | 14.0 [9–16] |
| `radon` (measured Python) | `○` | `○` | `○` | `◐` | `◐` | `○` | `○` | `○` | `●` | **0.222** | 0.192 | 0.221 [0.073, 0.425] | 16.0 [8–16] |

![Capability heatmap](paper_source/calc/out/figures/F_C1_capability_heatmap.png)
*Fig. 1. Architectural capability scores ($s_{t,d} \in \{0.0, 0.5, 1.0\}$) rendered as a 16-row (tool/mode) by 9-column (`D1`–`D9`) heatmap sorted by equal-weight Capability Coverage Index ($\text{CCI}_{\text{eq}} \in [0.222, 1.000]$); exact cell values match Table 26 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C1_capability_heatmap.png]`).*

Let $\mathbf{w} = (w_1, \dots, w_9) > 0$ be any non-negative dimension weight vector. The **Capability Coverage Index** is defined descriptively as:
$$
\text{CCI}(t; \mathbf{w}) = \frac{\sum_{d=1}^{9} w_d\, s_{t,d}}{\sum_{d=1}^{9} w_d} \in [0, 1] \tag{55}
$$
In Table 26, **Equal weights** set $w_d = 1$ ($\text{CCI}_{\text{eq}}$); **Priority weights** double the four core RepoLens research axes (`D1–D4`: $w_{1..4} = 2$, $w_{5..9} = 1$, $\text{CCI}_{\text{prio}}$); and a **Dirichlet Monte Carlo sensitivity check** draws $1,000$ normalized positive weight vectors (`seed=20260101`, Symmetric Dirichlet $\alpha=1$). Across all $1,000$ weight vectors, `RepoLens Full` stays rank 1 (`1.000` by design because no unimplemented negative cells exist along these 9 capability axes, **explicitly acknowledging that $\text{CCI}$ is an architectural scope rubric designed around this problem framing rather than an empirical performance test**), while the middle tier (`codeql` 0.556, `scip` 0.500, `aider_style` 0.500, `joern` 0.500, `sourcetrail` 0.500, `understand` 0.500, `semgrep` 0.500) exhibits strong rank sensitivity (`rank min 2` to `max 16`; mean Spearman rank stability vs. equal weights $\rho = 0.8549$, 5th percentile $0.4162$, minimum $0.0621$ when extreme weights concentrate on `D8` or `D9`). Note that single-purpose tools like `codeql` and `understand` exceed RepoLens in semantic *precision/depth* for compiled C++/Java when build systems are present—an advantage invisible to a pure breadth indicator like CCI and reflected explicitly in Sections 5.4 and 5.7.

---

## 5.3 Applicability Matrix and Fair-Comparison Controls

We compare RepoLens empirically *only* against tools applicable to each language $\times$ task cell (`collect_repolens_file_list` supplies identical filtered source paths and ignore rules to every runnable wrapper). Missing/inapplicable cells are never zero-imputed or benchmarked.

**TABLE 27.** Tool Applicability Matrix Across Languages and Tasks (`Supported`, `Partial`, `N/A`, or `NOT-RUN` with Explicit Reason).

| Tool | Symbols (All 7 Langs) | Refs / Calls | Complexity Metrics | Function Ranking | Status & Reason (`[src: T10_tool_availability.csv]`, `D-7-03`) |
|---|---|---|---|---|---|
| **`RepoLens Full / P1`** | **Supported** (7 langs) | **Supported** (Full; C++ `exp`) | **Supported** (7 langs) | **Supported** (`B0..B8`) | Measured on 42 repos (365s total CPU suite) |
| `ripgrep 16.0.0` | Partial (regex defs) | N/A | N/A | N/A | Measured on 42 repos |
| `Universal Ctags 6.1.0` | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`--fields=+KnS`) |
| `tree-sitter` tags | **Supported** (7 langs) | N/A | N/A | N/A | Measured on 42 repos (`tree-sitter 0.25.2`) |
| `python_ast_oracle` | Exact (Python only) | N/A | N/A | N/A | Measured on 7 Python repos |
| `lizard 1.26.1` | N/A | N/A | **Supported** (7 langs) | N/A | Measured on 42 repos (`75,917` funcs) |
| `radon 6.0.1` | N/A | N/A | **Supported** (Python only) | N/A | Measured on 7 Python repos (`11,827` funcs) |
| `aider_style` (`nx 3.7`) | Via TS tags | Partial (file ref-graph) | N/A | File PPR (`B4a` / static) | Measured on 42 repos; `aider-chat` CLI `NOT-RUN` (no pkg / needs LLM API) |
| `PyCG 0.0.8` | N/A | **Partial** (Python only) | N/A | N/A | Micro-suite + `2/7` Python repos (`pytest-dev`, `httpx`); **crashed/failed on 5/7** (`click`, `rich`, `fastapi`, `typer`, `attrs`) |
| `SCIP` indexers | `NOT-RUN` | `NOT-RUN` | N/A | N/A | Not installed (compiler-specific node/go/jvm/clang toolchains outside bundled offline env) |
| `CodeQL` CLI | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Not installed; GitHub CodeQL licence prohibits third-party competitive benchmarking |
| `Joern` / `Semgrep` / `OpenGrok` | `NOT-RUN` | `NOT-RUN` | N/A / `NOT-RUN` | N/A | Heavy JVM/external analyzers not installed in offline benchmark image (`D-7-03`) |
| `Understand` / `Sourcetrail` | `NOT-RUN` | `NOT-RUN` | `NOT-RUN` | N/A | Proprietary (`Understand`) / archived IDE (`Sourcetrail`), headless CLI unavailable |

---

## 5.4 Quantitative Difference Analysis ("How Different")

### (a) Definition-Set Overlap Across Languages, Oracle Verification, and Kind Ontology

Using strict/lenient line matching ($\tau=3$ default, Section 4.1), Table 28 reports official corpus-wide parity across all 42 repositories (`91,754` RepoLens definitions: functions, methods, classes, structs, interfaces, enums), and Table 29 adds the `EXPLORATORY/POST-HOC` all-pairs comparison across the 16 `dev` repositories (`[exp: exploratory_dev_study.json]`).

**TABLE 28.** Corpus-Wide Definition-Set Overlap vs. RepoLens Across All 42 Repositories (`[src: eval_symbols_final.json]`, `[calc: symbols_and_complexity.json]`).

| Baseline Tool | Scope ($K$ Repos) | RepoLens Syms | Baseline Syms | Matched ($\tau=3$) | $\text{BL\_Cov}(\text{RL})$ [95% Boot CI] | $\text{RL\_Cov}(\text{BL})$ [95% Boot CI] | Jaccard $J^{(3)}$ [95% Boot CI] |
|---|---|---|---|---|---|---|---|
| **`python_ast_oracle`** | 7 Python | 18,339 | 18,181 | **18,181** | **0.9914** [0.9751, 0.9984] | **1.0000** [1.0000, 1.0000] | **0.9914** [0.9753, 0.9984] |
| **`tree_sitter_tags`** | 42 (all 7 langs) | 91,754 | 88,257 | 83,495 | **0.9100** [0.8604, 0.9429] | **0.9460** [0.8915, 0.9872] | **0.8651** [0.7967, 0.9211] |
| **`Universal Ctags`** | 42 (all 7 langs) | 91,754 | 101,113 | 74,732 | **0.8145** [0.7565, 0.8691] | **0.7391** [0.6564, 0.8273] | **0.6326** [0.5567, 0.7231] |
| **`ripgrep`** (regex) | 42 (all 7 langs) | 91,754 | 40,684 | 35,878 | **0.3910** [0.2560, 0.5671] | **0.8819** [0.7797, 0.9527] | **0.3716** [0.2434, 0.5381] |

![Symbol overlap Jaccard by language](paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.png)
*Fig. 2. Grouped horizontal/vertical comparison of definition-set Jaccard overlap ($J^{(3)} \in [0, 1]$) vs. RepoLens across 7 languages and 42 corpus repositories with 95% repo-cluster bootstrap error bars; aggregate corpus means equal `0.9914` (`python_ast_oracle`), `0.8651` (`tree_sitter_tags`), `0.6326` (`ctags`), and `0.3716` (`ripgrep`) per Table 28 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C5_symbol_overlap_jaccard.png]`).*

**TABLE 29.** `EXPLORATORY/POST-HOC` Pairwise Tool-vs-Tool Definition Overlap ($\tau=3$) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Pair ($A$ vs. $B$) | Scope ($n$) | Total $A$ | Total $B$ | Matched | Mean Jaccard [95% CI] | Mean Prec $P_{A\to B}$ [95% CI] | Mean Rec $R_{A\to B}$ [95% CI] |
|---|---|---|---|---|---|---|---|
| `python_ast_oracle` vs `repolens` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `python_ast_oracle` vs `tree_sitter_tags` | 2 Py | 3,098 | 3,098 | 3,098 | **1.0000** [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `ctags` vs `python_ast_oracle` | 2 Py | 3,099 | 3,098 | 3,098 | **0.9998** [0.9995, 1.0000] | 0.9998 [0.9995, 1.0000] | 1.0000 [1.0000, 1.0000] |
| `repolens` vs `tree_sitter_tags` | 16 dev | 34,566 | 32,090 | 30,910 | **0.8137** [0.7161, 0.8946] | 0.8281 [0.7293, 0.9097] | 0.9791 [0.9519, 0.9994] |
| `ctags` vs `tree_sitter_tags` | 16 dev | 40,976 | 32,090 | 25,655 | **0.5892** [0.4492, 0.7291] | 0.6811 [0.5323, 0.8110] | 0.8107 [0.6990, 0.9044] |
| `ctags` vs `repolens` | 16 dev | 40,976 | 34,566 | 25,980 | **0.5361** [0.4013, 0.6792] | 0.7024 [0.5608, 0.8305] | 0.7295 [0.6021, 0.8458] |
| `ripgrep` vs `tree_sitter_tags` | 16 dev | 11,719 | 32,090 | 9,789 | **0.4821** [0.3091, 0.6602] | 0.8274 [0.7222, 0.9154] | 0.5591 [0.3685, 0.7497] |
| `repolens` vs `ripgrep` | 16 dev | 34,566 | 11,719 | 9,645 | **0.4505** [0.2730, 0.6425] | 0.4712 [0.2903, 0.6510] | 0.7992 [0.6800, 0.9060] |
| `ctags` vs `ripgrep` | 16 dev | 40,976 | 11,719 | 8,363 | **0.3524** [0.1773, 0.5427] | 0.4307 [0.2631, 0.6174] | 0.6950 [0.5482, 0.8338] |

![Dev symbol Jaccard heatmap](paper_source/calc/out/figures/F_C8_dev_symbol_jaccard_heatmap.png)
*Fig. 3. `EXPLORATORY/POST-HOC` matrix heatmap of per-language mean definition Jaccard ($\tau=3$, $J^{(3)} \in [0, 1]$) comparing RepoLens vs. `tree_sitter_tags`, `Universal Ctags`, and `ripgrep` across all 16 `dev` repositories (highlights include JS `ctags` `0.205`, TS `ctags` `0.376`, Python `ast` oracle `1.000`, `[calc: calc_exploratory_summary.py -> out/figures/F_C8_dev_symbol_jaccard_heatmap.png]`).*

*Interpretation of Symbol Differences:* Against the independent exact Python `ast` oracle (`T2`), RepoLens achieves **100.0% recall** (`18,181 / 18,181` corpus; `3,098 / 3,098` dev) with slight over-extraction in edge-case corpus decorators (`158` extra definitions, Jaccard `0.9914 [0.9753, 0.9984]`). Across all 7 languages, differences stem cleanly from **ontology boundaries** rather than random noise:
1. **Universal Ctags over- and under-extraction (`J = 0.6326` corpus / `0.5361` dev):** Before wrapper filtering across the 16 `dev` repos, `ctags` emits `24,300` `constant` tags, `20,813` `property` tags, `9,492` `variable` tags, `3,327` `member` tags, `2,964` `macro` tags, `2,921` `field` tags, `1,239` `alias` tags, `849` `namespace` tags, and `847` `typedef` tags (`[exp: exploratory_dev_summary.json]`). Even after filtering to function/class equivalents, `ctags` still emits `6,435` JavaScript property/constant tags vs. RepoLens's `1,142` true functions/classes (`dev` JS mean Jaccard `0.205`) and `13,443` vs. `12,149` C++ symbols (`cpp` `0.408`), yet misses **`1,875` TypeScript arrow functions** (`dev` TS `ctags` recall vs. RepoLens `0.387`, Jaccard `0.376`).
2. **Tree-sitter tags vs. RepoLens (`J = 0.8651` corpus / `0.8137` dev):** Nearly identical on Python (`0.9998` corpus), Java (`0.9914`), and Go (`0.8534`), diverging primarily where RepoLens extracts anonymous/assigned TypeScript arrow functions (`J = 0.6665` corpus) and C preprocessor function-like declarations/macros (`J = 0.5739` corpus).
3. **Regex (`ripgrep`, `J = 0.3716` corpus):** Line-anchored regular expressions miss multi-line signatures, Java visibility-annotated methods (`0.041` vs `ctags` in dev Java), and TypeScript arrow definitions (`0.324` corpus). Tolerance $\tau$ sensitivity (`dev` mean Jaccard) is modest: tightening $\tau=3 \to \tau=0$ leaves `tree_sitter_tags` unchanged (`0.8137` $\to$ `0.8135`) and shifts `ctags` by `0.051` (`0.5360` $\to$ `0.4847`) due to decorator/doc-comment line conventions.

### (b) Output Volume and Structural Density per KLOC

Across all 42 corpus repositories (`2,596,622` code LOC / `3,274,156` total LOC; `17,547` parsed files out of `19,039`), RepoLens produces **`129,039` nodes** (`49.70` nodes/KLOC_code, of which `91,754` are symbol definitions = `35.34` defs/KLOC) and **`1,016,046` typed edges** (`391.30` edges/KLOC_code, including `666,187` calls, `456,401` resolved edges across all kinds, `45,658` imports, and `141,578` static `TESTS` links, `[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). By contrast, `ctags` and `tree_sitter_tags` emit `0` edges, `0` complexity metrics, and `0` test links; `lizard` and `radon` emit `0` graph nodes/edges. Table 30 details the `EXPLORATORY/POST-HOC` per-language edge-kind and epistemic-status breakdown across the 16 `dev` repositories.

**TABLE 30.** `EXPLORATORY/POST-HOC` RepoLens Graph Output Volume per KLOC by Language Across the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n_{\text{dev}}$) | Code LOC | Nodes (/KLOC) | Total Edges (/KLOC) | Semantic Edges (/KLOC) | `CALLS` | `CONTAINS` | `TESTS` | `IMPORTS` | `REF` / `INH` / `IMP` | Resolved / Ambig / Dyn / Unres |
|---|---|---|---|---|---|---|---|---|---|---|
| C (2) | 32,722 | 1,531 (46.8) | 8,837 (270.1) | 7,377 (225.4) | 6,306 | 1,460 | 754 | 306 | 9 / 2 / 0 | 5,396 / 61 / 17 / 3,363 |
| C++ (2) | 143,040 | 13,899 (97.2) | 74,497 (520.8) | 60,973 (426.3) | 56,260 | 13,524 | 1,999 | 2,169 | 5 / 540 / 0 | 31,240 / 10,391 / 53 / 32,813 |
| Go (2) | 17,571 | 1,393 (79.3) | 9,248 (526.3) | 7,935 (451.6) | 6,516 | 1,313 | 888 | 516 | 0 / 0 / 15 | 4,229 / 1,472 / 14 / 3,533 |
| Java (2) | 618,860 | 17,511 (28.3) | 112,256 (181.4) | 95,502 (154.3) | 78,404 | 16,754 | 8,515 | 6,884 | 913 / 197 / 589 | 40,882 / 13,501 / 1,453 / 56,420 |
| JavaScript (3) | 84,834 | 3,115 (36.7) | 45,175 (532.5) | 42,210 (497.5) | 37,118 | 2,966 | 799 | 1,450 | 2,831 / 10 / 1 | 11,731 / 1,343 / 376 / 31,725 |
| Python (2) | 38,795 | 3,629 (93.5) | 18,651 (480.8) | 15,124 (389.8) | 8,995 | 3,527 | 2,727 | 953 | 2,276 / 173 / 0 | 10,941 / 3,210 / 63 / 4,437 |
| TypeScript (3) | 246,241 | 10,579 (43.0) | 127,620 (518.3) | 117,260 (476.2) | 81,504 | 10,360 | 22,631 | 7,424 | 5,266 / 427 / 8 | 60,699 / 11,209 / 456 / 55,256 |
| **Total Dev (16)** | **1,182,063** | **51,657 (43.7)** | **396,284 (335.2)** | **346,380 (293.0)** | **275,103** | **49,904** | **38,313** | **19,702** | **11,300 / 1,349 / 613** | **165,118 / 41,187 / 2,432 / 187,547** |

### (c) Reference and Call-Graph Disagreement: `native` vs. `naive_name` vs. `PyCG`

Across all **`666,187` syntactic call sites** in the 42-repo corpus (`[src: eval_calls_final.json]`, `[calc: symbols_and_complexity.json]`), `native` resolution produces **`155,386` resolved (`23.32%`)**, **`102,762` ambiguous (`15.43%`)**, **`4,164` dynamic (`0.63%`)**, and **`403,875` unresolved (`60.62%`)** edges—whereas `naive_name` emits `108,737` resolved, `136,370` ambiguous, and `421,080` unresolved edges. Per-language `native` resolved fractions range from `41.0%` (C), `36.7%` (Python), and `33.5%` (Go) down to `22.3%` (Java), `21.3%` (JavaScript), `18.5%` (TypeScript), and `18.5%` (C++, where resolution remains `experimental`). Critically, the majority of unresolved calls carry explicit typed explanations rather than silent failure: `NO_CANDIDATE` (`155,604`), `EXTERNAL_PACKAGE` (`91,768`), `BUILTIN_OR_STDLIB` (`62,430`), `MACRO` (`58,993`), `PARSE_PARTIAL` (`20,337`), `TEMPLATE_OR_GENERIC` (`14,743`), `THIS_REBINDING` (`1,752`), `REFLECTION` (`965`), `FUNCTION_POINTER_OR_CALLBACK` (`964`), `DYNAMIC_IMPORT` (`464`), and `EVAL_OR_EXEC` (`19`). Additionally, `native` resolves `17,476 / 45,658` imports (`38.28%`, `T4`) and links `141,578` static `TESTS` edges across all 7 languages.

On the controlled 26-call Python micro-benchmark (`[src: results/phase2/tables/T6_pycg_micro.csv]`), `native` attains point-estimate **$F_1 = 0.9286$** (`Prec=1.000`, `Rec=0.867`, `TP=13, FP=0, FN=2`), above `PyCG 0.0.8` ($F_1 = 0.7857$, `Prec=0.846`, `Rec=0.733`, `TP=11, FP=2, FN=4`) and `naive_name` ($F_1 = 0.7500$, `Prec=1.000`, `Rec=0.600`, `TP=9, FP=0, FN=6`; note this 26-call fixture has no bootstrap CIs): `native` resolves decorator and class-inheritance dispatch where `PyCG` missed them (`decorators 1.0 vs 0.667`, `inheritance 1.0 vs 0.0`), while `PyCG` handled higher-order callback arguments (`1.0 vs 0.667`).

**`EXPLORATORY/POST-HOC` Call-Site Confusion (`16 dev` repos, `275,103` calls, Table 31):** Paired call-by-call matching on the `dev` subset uncovers exact mechanics masked by aggregate counts (`[calc: exploratory_dev_summary.json]`):
- **Where `native` gains valid disambiguation:** `native` uniquely resolves **`12,242` calls** where `naive_name` stalls at `ambiguous` (using imports, `self/this`, class scope, and arity) plus **`6,490` calls** where `naive_name` returns `unresolved` (qualified aliases, constructors, header decls, chained calls).
- **Where `naive_name` over-links:** Conversely, `naive_name` emits `resolved` on **`4,965` calls** that `native` abstains on as `unresolved`, **`167` calls** that `native` flags `dynamic`, and **`157` calls** that `native` keeps `ambiguous`, plus **`458` exact destination conflicts** (`both_resolved_diff_dst`: 220 C++, 219 Java, 19 TypeScript) where a globally distinct same-named function happens to exist in an unrelated package/module.
- **Real-repo `PyCG 0.0.8` comparison (`click` & `pytest-dev`):** Even on the 2 Python `dev` repos where `PyCG` did not crash, `PyCG` emitted **`0` resolved edges on `click`** (vs. `1,876` distinct resolved `(src, dst)` pairs in `native`, `2,487` call edges) because Click's CLI decorator/entry-point architecture receives no external caller script; on `pytest-dev`, `PyCG` emitted only `82` call edges (`69` distinct pairs vs. `570` in `native`), yielding pair-set Jaccard **`0.0998`** (`58` shared, `11` destination conflicts). Full human-gold accuracy on real corpus edges remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 31.** `EXPLORATORY/POST-HOC` `native` vs. `naive_name` Call-Resolution Matrix Across `275,103` Calls on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Language ($n$) | Total Calls | `native` Res (%) | `naive` Res (%) | Agree Same-Dst | Both Res Diff-Dst | `nat` Res / `nai` Amb | `nat` Res / `nai` Unres | `nai` Res / `nat` Unres | `nai` Res / `nat` Dyn |
|---|---|---|---|---|---|---|---|---|---|
| C (2) | 6,306 | 3,079 (48.8%) | 2,133 (33.8%) | 2,124 | 0 | 922 | 33 | 0 | 0 |
| C++ (2) | 56,260 | 14,679 (26.1%) | 10,342 (18.4%) | 9,244 | 220 | 4,503 | 712 | 830 | 1 |
| Go (2) | 6,516 | 2,006 (30.8%) | 1,462 (22.4%) | 1,225 | 0 | 657 | 124 | 235 | 0 |
| Java (2) | 78,404 | 14,373 (18.3%) | 11,912 (15.2%) | 9,061 | 219 | 3,032 | 2,061 | 2,446 | 90 |
| JavaScript (3) | 37,118 | 5,397 (14.5%) | 5,687 (15.3%) | 5,061 | 0 | 303 | 33 | 548 | 76 |
| Python (2) | 8,995 | 3,267 (36.3%) | 1,877 (20.9%) | 1,846 | 0 | 587 | 834 | 30 | 0 |
| TypeScript (3) | 81,504 | 18,613 (22.8%) | 14,558 (17.9%) | 13,663 | 19 | 2,238 | 2,693 | 876 | 0 |
| **Dev Total (16)** | **275,103** | **61,414 (22.3%)** | **47,971 (17.4%)** | **42,224** | **458** | **12,242** | **6,490** | **4,965** | **167** |

### (d) Ranking Agreement: Function-Graph `B4` vs. Aider File-PPR `B4a` (`EXPLORATORY/POST-HOC`)

To quantify how differently function-level typed PageRank (`B4`) ranks code compared to Aider-style file-level reference PageRank (`B4a`), we compare both on the 16 `dev` repositories across two lenses (`[calc: exploratory_dev_summary.json]`): (i) **static global centrality** over files without queries, and (ii) **query-conditioned retrieval rankings** across `632` synthetic/docstring dev queries over identical pools. Note that these measure **structural rank agreement** only; retrieval effectiveness against human judgments remains **`[PENDING-HUMAN-LABELS]`**.

**TABLE 32.** `EXPLORATORY/POST-HOC` Rank Agreement Between RepoLens Retrieval Systems and Aider-Style File-PPR Across 16 `dev` Repositories (`632` queries, `[calc: exploratory_dev_summary.json]`).

| Comparison Pair | Granularity | Mean Kendall $\tau$ [95% CI] | Mean Spearman $\rho$ [95% CI] | Top-5 Overlap [95% CI] | Top-10 Overlap [95% CI] | Top-20 Overlap [95% CI] |
|---|---|---|---|---|---|---|
| Static File PPR (`RL file_adj` vs `aider_style`) | File ($n=16$) | **0.5131** [0.4739, 0.5515] | **0.5742** [0.5317, 0.6156] | 0.3625 [0.2625, 0.4625] | 0.4250 [0.3500, 0.5000] | 0.4656 [0.4031, 0.5313] |
| Query `B4` (fn PPR) vs `B2` (BM25F) | Function (`632` q) | **0.4553** [0.3875, 0.5306] | **0.5121** [0.4386, 0.5857] | 0.6151 [0.5700, 0.6604] | 0.6795 [0.6250, 0.7381] | 0.7479 [0.6834, 0.8133] |
| Query `B4` (fn PPR) vs `B3` (1-hop) | Function (`632` q) | **0.4407** [0.3948, 0.4896] | **0.5144** [0.4600, 0.5708] | 0.6077 [0.5577, 0.6582] | 0.6433 [0.5892, 0.6976] | 0.6658 [0.6124, 0.7202] |
| Query `B4a` (Aider PPR) vs `B2` (BM25F) | Function (`632` q) | **0.3980** [0.3294, 0.4643] | **0.4402** [0.3684, 0.5146] | 0.5530 [0.5183, 0.5944] | 0.5983 [0.5536, 0.6460] | 0.6463 [0.5979, 0.6994] |
| **Query `B4` (fn PPR) vs `B4a` (Aider PPR)** | **Function (`632` q)** | **-0.0716** [-0.1549, 0.0118] | **-0.0697** [-0.1667, 0.0285] | **0.4551** [0.4215, 0.4887] | **0.4833** [0.4468, 0.5223] | **0.4976** [0.4493, 0.5498] |

*Interpretation:* At file granularity, RepoLens's typed cross-file PPR exhibits moderate concordance with `aider_style` ($\tau = 0.5131$, $\rho = 0.5742$), because major architectural hubs attract references under both typed links and tag matches. Once conditioned on a specific query at function granularity, however, **`B4` and `B4a` diverge sharply** ($\tau = -0.0716$, top-10 overlap only `48.3%`). Why? In `B4a`, every function sitting inside a central utility file (`utils.py` or `index.ts`) inherits identical high `fppr_norm`, reordering pool tails indiscriminately by file popularity, whereas `B4` concentrates diffusion along specific caller–callee and inheritance chains anchored in the query seeds. Whether `B4` improves accuracy over `B4a` awaits human ground truth (`[PENDING-HUMAN-LABELS]`).

### (e) Cyclomatic Complexity Agreement and Counting-Rule Explanations

Across all 42 corpus repositories (`75,917` matched functions against `lizard 1.26.1` and `11,827` across 7 Python repos against `radon 6.0.1`, `[src: T5_complexity_agreement.csv]`, `[calc: symbols_and_complexity.json]`), RepoLens achieves strong pooled agreement with `lizard` (**$\rho_S = 0.8803$**, **exact match `90.9%`**, **MAD `0.3066`**; repo-weighted bootstrap $\rho_S = 0.9076$ `[0.8740, 0.9353]`, exact match **`92.5%` `[0.9018, 0.9442]`**), peaking in Go (`97.3%` exact, $\rho_S = 0.9485$) and Python (`94.8%` exact, $\rho_S = 0.9477$) and dipping lowest in Java (`83.2%` exact, $\rho_S = 0.7686$, MAD `0.7604`). Against Python `radon`, agreement drops to $\rho_S = 0.4252$, **`48.5%` exact**, MAD `1.2598` (repo bootstrap $\rho_S = 0.3899$ `[0.2417, 0.5071]`, exact `42.5%`).

**TABLE 33.** `EXPLORATORY/POST-HOC` Bland–Altman Complexity Dispersion (`RepoLens - Baseline`) on the 16 `dev` Repositories (`[calc: exploratory_dev_summary.json]`).

| Tool & Language | Matched Funcs ($n$) | Mean Bias $\bar{\delta}$ | SD $s_\delta$ | 95% LoA (`[low, high]`) | MAE | Exact Match | `% RL > BL` | `% RL < BL` |
|---|---|---|---|---|---|---|---|---|
| **`lizard` — Overall (16 dev)** | 29,740 | **+0.0164** (mean repo) | — | **[-1.7490, +1.7817]** | 0.2456 | **91.26%** | 3.30% | 5.44% |
| `lizard` — C (2 dev) | 654 | -0.1546 | 0.7755 | [-1.6745, +1.3654] | 0.1569 | 91.50% | 0.12% | 8.39% |
| `lizard` — C++ (2 dev) | 8,855 | -0.0716 | 0.4733 | [-0.9992, +0.8561] | 0.0811 | 95.64% | 0.29% | 4.08% |
| `lizard` — Go (2 dev) | 944 | +0.0669 | 0.8743 | [-1.6466, +1.7805] | 0.2339 | 91.72% | 4.15% | 4.13% |
| `lizard` — Java (2 dev) | 11,064 | **+0.5644** | **2.4800** | **[-4.2966, +5.4253]** | **1.0283** | **77.66%** | **17.36%** | 4.98% |
| `lizard` — JS (3 dev) | 1,389 | -0.0548 | 0.3362 | [-0.7139, +0.6043] | 0.0720 | 94.30% | 0.64% | 5.05% |
| `lizard` — Python (2 dev) | 2,571 | -0.0646 | 0.3276 | [-0.7068, +0.5776] | 0.0651 | 94.76% | 0.03% | 5.21% |
| `lizard` — TypeScript (3 dev) | 4,263 | -0.0850 | 1.1802 | [-2.3982, +2.2282] | 0.1945 | 91.56% | 2.33% | 6.11% |
| **`radon` — Python (2 dev)** | 1,670 | **-1.2208** | 2.0076 | **[-5.1559, +2.7142]** | 1.2224 | **49.32%** | 0.04% | **50.64%** |

![Bland-Altman complexity differences](paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.png)
*Fig. 4. `EXPLORATORY/POST-HOC` Bland–Altman scatter/interval plot of mean signed bias ($\bar{\delta} = m_{\text{RL}} - m_{\text{BL}}$ in cyclomatic complexity points) and 95% Limits of Agreement across 16 `dev` repositories (`lizard` overall `+0.0164`, Java `+0.5644`, Python `radon` `-1.2208`, `[calc: calc_capability_and_pareto.py -> out/figures/F_C7_complexity_bland_altman_dev.png]`).*

*Counting-Rule Sources of Disagreement (`[src: decision_points.yaml]` vs. `lizard`/`radon`):*
1. **Why RepoLens > Lizard in Java (`+0.564`, `LoA [-4.30, +5.43]`):** `picocli` and `retrofit` contain dense Java nested anonymous classes, lambdas, and multi-way ternary expressions inside outer methods. `decision_points.yaml` enforces a strict nested-boundary stop at inner `function`/`class` scopes (`boundary_types`), yet counts `ternary_expression`, `catch_clause`, `&&`, and `||` directly on AST subtrees, whereas `lizard`'s token scanner attributes or resets scopes differently around chained Java builder lambdas and generics.
2. **Why RepoLens < Radon in Python (`-1.221`, `50.6%` lower):** Primarily, our wrapper aggregates `radon` class blocks whose AST method nesting `radon` adds when summarizing class vs. function blocks, and secondarily, `radon` increments CC for every comprehension `for`/`if` generator clause, whereas `decision_points.yaml` (`python`) excludes comprehensions (`list_comprehension` omitted) and counts `elif_clause`, `except_clause`, `boolean_operator`, and `conditional_expression` per function body.

### (f) Failure-Mode and Partial-Parse Comparison

Tools diverge sharply when encountering real-world unbuildable or macro-heavy code (`T1_corpus_summary.csv`, `T9_robustness.csv`):
- **Preprocessor & Macro Failure (`C/C++`):** Pure `tree-sitter` without a C preprocessor sees **`739` partial files** across the corpus (`4.2%` of `17,547` parsed files), concentrated in **C (`clean_parse_rate = 0.783`)** and **C++ (`0.505`)**—reaching `0.1899` on held-out `spdlog` (`128/189` partial). `T9` documents the exact breakdown across audited partial units: `macro_invocation_at_decl` (`100` C++, `20` C), `other_syntax_or_macro` (`50` C++, `3` C), `preprocessor_conditional` (`45` C++, `6` C), `attribute_or_export_macro` (`4` C++, `3` C), and `grammar_limitation_ts_variance` (`4` TS). RepoLens's deterministic macro-neutralization retry cuts raw parse errors across the corpus from **`1,096` files down to `235` partial files** (e.g., `699 -> 161` dev C++, `257 -> 38` held-out C++, `97 -> 31` held-out C, `[calc: efficiency_and_scaling.json]`), rescuing AST spans while recording `PARSE_PARTIAL` explicitly on downstream edges (`20,337` unresolved calls attributed directly to `PARSE_PARTIAL`). By contrast, regex-based `ctags` silently emits corrupt or truncated tags across preprocessor `#ifdef` blocks, and AST-strict `radon` fails outright on syntax errors (`0` fallback).
- **Dynamic Language Interprocedural Failures (`PyCG` vs. RepoLens):** Whole-program assignment-graph solver `PyCG 0.0.8` crashed or timed out on **5 of 7 Python corpus repositories** (`click`, `rich`, `fastapi`, `typer`, `attrs`) due to unsupported Python 3.12+ syntax / metaprogramming / memory explosions, and produced `0` edges on `click` when run standalone (`[exp: exploratory_dev_study.json]`). RepoLens processes **all 42/42 repositories** without crash or timeout (`1.000` `coverage_code` across all 7 languages).

---

## 5.5 Efficiency, Scaling, Amdahl Decomposition, Break-Even $Q^*$, and Pareto Frontiers ("How Efficient")

All efficiency measurements obeyed uniform fairness rules: **identical file lists** (`collect_repolens_file_list`), **fresh subprocess per measurement**, **$\ge 3$ warm repeats** separated from cold Run 1, **process-tree peak RSS** (`psutil` 20 ms sampling), and explicit reporting of index/build vs. query phases. **Machine caveat:** every timing was recorded on **Windows 11 (`AMD64`, 12 logical CPUs, 16 GB RAM, Python 3.13.3)**; native CLI binaries (`ripgrep` Rust, `ctags` C) avoid Python interpreter startup (`~685 ms`) and Windows NTFS `CreateProcess` overhead that fall disproportionately on RepoLens.

### Absolute, Output-Normalized, Capability-Normalized, and Matched-Pair Cost Ratios

Across all 42 corpus repositories (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`), **RepoLens Full** exhibits a median warm indexing time of **`2,291.2 ms`** (`IQR 13,113 ms`, min `137.3 ms`, max `50,625.4 ms`; Phase 2 official `T7` row `repolens_p2` reports `2,262.0 ms`—a `29.2 ms` difference between `eval_efficiency_final.json` all-run aggregation and `T7_efficiency_baselines.csv` warm-median aggregation; both are reported transparently), median **Phase 1 (`repolens_p1`)** time **`1,356.2 ms`** (`53.6%` median share of Full, IQR `14.3%`), cold/warm ratio **`1.014`**, startup overhead **`685.4 ms`**, median throughput **`7.597` $\text{KLOC}_{\text{code}}/\text{s}$** (`IQR 4.375`, max `27.63`), median **peak RSS `83.4` MB** (`max 318.1` MB on large Java/TS/C++), and median SQLite index density **`402.6` KB/$\text{KLOC}_{\text{code}}$** (`12.68` MB median DB; P1 `221.5` KB/KLOC). Normalized by emitted graph volume, RepoLens produces a median of **`365.9` definitions/s** and **`3,779.2` typed edges/s**.

**TABLE 34.** Overall Wall-Clock, Memory, Throughput, and Capability-Normalized Cost Across Measured Offline Tools (`[src: eval_efficiency_final.json]`, `[calc: efficiency_and_scaling.json, capability_and_pareto.json]`).

| Tool / Mode | Measured Subset ($n$) | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) [IQR] | Output Rate (items/s) | $\text{ms} / \text{nonzero dim}$ | $\text{ms} / \text{CCI}_{\text{eq}}$ |
|---|---|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 matched | **57.0** [42.9] | **503.6** | **6.9** [—] | 6,905.6 | 11.40 | 171.09 |
| `Universal Ctags 6.1` | 42 matched | **168.3** [243.6] | **154.1** | **7.8** [—] | 9,289.1 | 28.05 | 432.75 |
| `radon 6.0.1` | 7 Python | 667.2 [491.2] | 56.2 | 36.2 [—] | 1,817.3 | 222.39 | 3,002.51 |
| `tree_sitter_tags` | 42 matched | 742.7 [409.1] | 38.3 | 34.9 [—] | 1,506.1 | 123.78 | 1,909.67 |
| `lizard 1.26.1` | 42 matched | 1,066.1 [1,303.2] | 25.3 | 31.0 [—] | 1,634.2 | 266.53 | 3,837.78 |
| `aider_style` (reimpl.) | 42 matched | 1,204.6 [2,258.9] | 20.6 | N/A | 844.1 | 150.57 | 2,409.11 |
| **`repolens_p1`** (ingest+AST+DB) | 42 all | **1,356.2** [—] | — | **74.2** [—] | — | 226.03 | 2,034.21 |
| **`repolens_full`** (all stages) | 42 all | **2,291.2** [13,113] | **7.60** [4.38] | **83.4** [97.9] | 365.9 defs / 3,779.2 edges | 254.58 | **2,291.23** |
| `pycg 0.0.8` | 2 Python dev (5 failed) | **24,292.1** [—] | **0.77** | 70.3 [—] | 82.4 | 4,858.41 | 87,444.46 |

**TABLE 35.** RepoLens Full Indexing Performance Stratified by Language and Codebase Size Bin (`42` repos, `[calc: efficiency_and_scaling.json]`).

| Stratum ($n$) | Total $\text{LOC}_{\text{code}}$ | Median Wall (ms) [IQR] | Throughput ($\text{KLOC}_{\text{code}}/\text{s}$) | Peak RSS (MB) | Clean Parse Rate | DB Density (KB/KLOC) |
|---|---|---|---|---|---|---|
| C (5) | 149,509 | 1,070.7 [1,230.1] | **13.35** | 62.8 | **0.764** | 244.8 |
| C++ (5) | 515,009 | 16,216.1 | **4.37** | 153.6 | **0.578** | 385.7 |
| Go (6) | 93,859 | 1,643.1 | 9.33 | 72.1 | 1.000 | 439.9 |
| Java (6) | 716,322 | 9,813.4 | 7.02 | 123.5 | 1.000 | 391.0 |
| JavaScript (7) | 188,001 | 2,051.4 | 9.56 | 79.9 | 1.000 | 451.1 |
| Python (7) | 474,227 | 5,181.4 | 6.52 | 95.6 | 1.000 | 334.2 |
| TypeScript (6) | 459,695 | 15,569.4 | 6.04 | 168.5 | 0.988 | 434.8 |
| Size `< 15K` / `15K–50K` / `> 50K` (large, $n=12$) | `>50K`: 1,946,549 | `>50K`: **27,012.1** [13,232] | `>50K`: **5.46** [2.53] | `>50K`: **246.7** [117.8] | `>50K`: 0.994 | `>50K`: 307.4 |

**Matched-Pair Cost Ratios (Table 36 & Fig. 5):** To compare like-for-like without aggregate-median distortion, we compute per-repository paired ratios $\rho_t(R) = t_{\text{RL}}(R) / t_X(R)$ with 10,000-replicate bootstrap 95% CIs (`[calc: calc_efficiency_and_scaling.py -> out/efficiency_and_scaling.json]`). Unambiguously, **RepoLens Full is substantially slower** than pure taggers and regex scanners (`54.37x` vs. `ripgrep`, `19.40x` vs. `ctags`, `3.43x` vs. `tree-sitter tags`, `3.13x` vs. `lizard`, `2.45x` vs. `aider_style`). Even isolating `RepoLens P1` (stripping cross-file resolution) remains `8.90x` slower than `ctags` and `1.91x` slower than `tree-sitter tags`, because RepoLens runs SQLite persistence, FTS5 indexing, metrics extraction, and Python file-discovery I/O. Conversely, on the 2 Python repositories where `PyCG` ran cleanly (`pytest-dev`, `httpx`), **RepoLens Full is `12.8x` faster** than `PyCG` (`rho_t = 0.0779 [0.0509, 0.1049]`; `PyCG` takes `14.58x` RepoLens time) while avoiding `PyCG`'s 5/7 crash rate. *(Discrepancy note: official `T7b_like_for_like_pairs.csv` lists `pycg` median ratio `0.08x` vs. `"2 Python dev"` when the 2 succeeding repos in `eval_efficiency_final.json` are `pytest-dev` [`dev`] and `httpx` [`heldout`].)*

**TABLE 36.** Matched-Pair Wall-Time and Memory Ratios (`RepoLens / Baseline`) with 95% Bootstrap CIs (`[calc: efficiency_and_scaling.json]`).

| Baseline $X$ | Subset ($n$) | Full Wall Ratio $\rho_t$ Med [95% CI] | P1 Wall Ratio Med [95% CI] | Parse+Graph Ratio Med [95% CI] | RSS Memory Ratio Med [95% CI] |
|---|---|---|---|---|---|
| `ripgrep 16.0` | 42 (all) | **54.37x** [35.64, 94.00] | 26.49x [19.34, 35.98] | 42.23x [31.21, 73.30] | 19.68x [14.72, 28.48] |
| `Universal Ctags 6.1` | 42 (all) | **19.40x** [14.80, 27.25] | 8.90x [7.38, 12.48] | 16.34x [11.97, 19.18] | 11.03x [10.27, 13.10] |
| `radon 6.0.1` | 7 (Python) | **7.77x** [4.04, 12.13] | 2.59x [2.06, 3.86] | 10.48x [3.91, 14.34] | 2.54x [2.06, 5.63] |
| `tree_sitter_tags` | 42 (all) | **3.43x** [2.72, 7.85] | 1.91x [1.53, 2.63] | 3.03x [2.47, 5.24] | 2.44x [2.29, 2.90] |
| `lizard 1.26.1` | 42 (all) | **3.13x** [2.35, 4.12] | 1.48x [1.20, 1.96] | 2.47x [1.85, 3.26] | 2.69x [2.42, 3.24] |
| `aider_style` | 42 (all) | **2.45x** [2.23, 3.09] | 1.27x [1.18, 1.47] | 2.05x [1.73, 2.45] | — |
| `pycg 0.0.8` | 2 (Py subset) | **0.078x** [0.051, 0.105] (`12.8x` faster) | 0.041x [0.026, 0.057] | 0.117x [0.103, 0.132] | 0.984x [0.894, 1.074] |

![Speed ratio forest plot](paper_source/calc/out/figures/F_C4_speed_ratio_forest.png)
*Fig. 5. Logarithmic forest plot of matched-pair indexing wall-time ratios ($\rho_t = t_{\text{RL\_Full}} / t_X \in [0.05, 100]$, vertical parity dashed line at $1.0\times$) with 95% bootstrap confidence intervals across 7 comparators matching Table 36 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C4_speed_ratio_forest.png]`).*

### Power-Law Scaling, Amdahl Stage Decomposition, Parallelism, and Incremental Speedup

Ordinary least squares on $\log_{10} t = a + b \log_{10} \text{LOC}_{\text{code}}$ (Eq. (48), Table 37, **Fig. 6**) distinguishes fixed-startup-bound scanners (`tree_sitter_tags` $b=0.342$, `ripgrep` $b=0.422$, `lizard` $b=0.631$, `ctags` $b=0.717$) from global graph builders (`aider_style` $b=0.922$, `RepoLens P1` $b=1.049$, **`RepoLens Full` $b=1.150$ `[1.017, 1.284]`, $R^2=0.883$**). Peak RSS scales sub-linearly at $b_{\text{RSS}} = 0.407$ (`[0.336, 0.478]`, $R^2=0.772$). The slightly super-linear exponent $1.150$ in `RepoLens Full` reflects cross-file symbol resolution and SQLite index insertion overhead growing faster than pure linear scanning on $>50\text{ KLOC}$ Java, TypeScript, and C++ repositories.

**TABLE 37.** Log–Log Code-Size Scaling Exponents ($\log_{10} y = a + b \log_{10} L$) Across 42 Repositories (`[calc: efficiency_and_scaling.json]`).

| System & Metric | Repos ($n$) | Intercept $a$ | Slope $b$ | 95% CI on $b$ | $R^2$ | Residual $\text{SD}_{\log_{10}}$ |
|---|---|---|---|---|---|---|
| `repolens_full` (Wall ms) | 42 | -1.5620 | **1.1504** | [1.0166, 1.2841] | **0.8831** | 0.2235 |
| `repolens_p1` (Wall ms) | 42 | -1.4143 | **1.0486** | [0.9402, 1.1570] | **0.9053** | 0.1812 |
| `aider_style` (Wall ms) | 42 | -0.9889 | **0.9221** | [0.8187, 1.0254] | **0.8905** | 0.1727 |
| `ctags` (Wall ms) | 42 | -0.9209 | **0.7167** | [0.6128, 0.8205] | **0.8295** | 0.1736 |
| `lizard` (Wall ms) | 42 | +0.2721 | **0.6311** | [0.5104, 0.7518] | **0.7363** | 0.2017 |
| `radon` (Wall ms) | 7 Py | +0.2341 | **0.5771** | [0.1719, 0.9824] | **0.7283** | 0.1830 |
| `ripgrep` (Wall ms) | 42 | -0.0791 | **0.4223** | [0.3263, 0.5183] | **0.6639** | 0.1605 |
| `tree_sitter_tags` (Wall ms) | 42 | +1.4186 | **0.3422** | [0.2846, 0.3999] | **0.7824** | 0.0964 |
| `repolens_full` (Peak RSS MB) | 42 | +0.2110 | **0.4069** | [0.3362, 0.4776] | **0.7718** | 0.1182 |

![Scaling exponent comparison](paper_source/calc/out/figures/F_C3_scaling_exponents.png)
*Fig. 6. Two-panel comparison showing OLS log–log wall-time scaling regressions ($\log_{10} t$ in ms vs. $\log_{10} \text{LOC}_{\text{code}}$ across 42 repositories) alongside estimated slope exponents $b \in [0.342, 1.150]$ with 95% $t$-intervals matching Table 37 (`[calc: calc_capability_and_pareto.py -> out/figures/F_C3_scaling_exponents.png]`).*

**`EXPLORATORY/POST-HOC` Amdahl Decomposition (`16 dev` repos, Fig. 7):** Dissecting cold indexing time across RepoLens's six pipeline stages reveals why raw taggers remain faster (`[calc: exploratory_dev_summary.json]`):
- **`ingest`: `43.0%` mean (`47.6%` pooled, 95% CI `[35.3%, 50.8%]`)** — pure-Python line scanning, SHA-256 hashing, decoding, and test-path classification; `ripgrep` executes file scanning in multi-threaded compiled Rust.
- **`store_write`: `19.9%` mean (`18.1%` pooled, CI `[16.9%, 23.1%]`)** — atomic SQLite inserts (`nodes`, `edges`, `edge_resolutions`, `function_metrics`) + FTS5 triggers; `ctags`, `lizard`, `radon`, and `aider_style` do not persist relational SQLite + FTS5 indices.
- **`resolve`: `18.3%` mean (`17.9%` pooled, CI `[15.6%, 21.2%]`)** — import resolution, C3 MRO, CHA, receiver-type propagation, and `TESTS` linkage (`0%` of work in `ctags`/`tree-sitter tags`/`lizard`).
- **`metrics`: `6.9%` mean**, **`parse`: `6.8%` mean**, **`graph_build`: `4.9%` mean**. Notice that `parse + graph_build + metrics` (the direct AST computation comparable to `tree-sitter tags` + `lizard`) totals only **`18.6%` of RepoLens runtime**. By Amdahl's Law, speeding parsing up to infinity cannot accelerate RepoLens beyond $1 / (1 - 0.068) = 1.07\times$ unless Python `ingest` I/O and whole-graph SQLite serialization/resolution become incremental.

This Amdahl profile directly explains RepoLens's **parallel (`f1_jobs_scaling.csv`)** and **incremental (`T8_incremental_summary.csv`)** behavior (`[calc: efficiency_and_scaling.json]`):
1. **Parallel workers (`jobs in {1, 2, 4, 8}`):** Because Windows Python `ProcessPoolExecutor` incurs multi-hundred-millisecond spawn overhead, parallel parsing *slows down* small repos (`chi`: 109 files, `parse` speedup `0.22x` at 2–8 workers; total speedup `0.71x–0.73x`) and medium repos (`click`: 176 files, total `0.82x–0.92x`; `doctest`: 287 files, total `0.96x–1.01x`), yielding positive parse speedup only when parsing $\ge 500$ files (`hono`: 553 files, parse **`1.28x`** at 4 jobs; `picocli`: 1,415 files, parse **`1.32x`** at 4 jobs; total wall `0.99x` because `ingest`+`resolve`+`store_write` remain serial). This justifies the `auto` parallel threshold (`<=24` files serial).
2. **Incremental commits (`20` consecutive git commits + synthetic mutations):** Warm `ParseCache` hits slash parse latency down (`click` parse `371.0 ms`, `chi` `110.3 ms`, `doctest` `936.4 ms`) and produce **100% SHA-256 identical `graph_hash`**, yet overall end-to-end speedup caps at **`1.086x`** (`click`), **`0.988x`** (`chi`), **`1.149x`** (`doctest`), and **`1.07x–1.22x`** on synthetic edits on `click` (`T8`)—because `resolve` (`3,793.6 ms` on `click`) and `store_write` (`2,859.0 ms`) rebuild the full snapshot deterministically (Section 3.9).

![Stage timing Amdahl breakdown](paper_source/calc/out/figures/F_C9_dev_stage_amdahl.png)
*Fig. 7. `EXPLORATORY/POST-HOC` stacked/grouped stage-share chart (`%` of cold indexing runtime) across six RepoLens pipeline stages (`ingest` 43.0%, `store_write` 19.9%, `resolve` 18.3%, `metrics` 6.9%, `parse` 6.8%, `graph_build` 4.9%) over 16 `dev` repositories with 95% bootstrap CIs (`[calc: calc_exploratory_summary.py -> out/figures/F_C9_dev_stage_amdahl.png]`).*

### Interactive Query Latency and Break-Even Analysis ($Q^*$)

Whereas indexing pays an upfront build cost ($2.29\text{ s}$ median full; $1.36\text{ s}$ P1), interactive querying shifts the balance (`[src: eval_retrieval_efficiency.json]`, `[calc: efficiency_and_scaling.json]`): across `990` queries on 22 `TRAINVAL` repositories, `B1` (`0.191 ms` p50), **`B2` (`0.216 ms` p50, `4.13 ms` p99)**, and `B3` (`0.418 ms` p50) execute **three orders of magnitude faster** than a fresh `ripgrep` CLI scan (`176.8 ms` p50, `568.7 ms` p95), while `B4` (`28.2 ms` p50) and `B4a` (`10.7 ms` p50) trade milliseconds for full-graph power iteration. Feature extraction over $M \le 300$ candidates (`91` runs / `199,098` rows) requires `477.1 ms/query` median. Applying Eq. (49), **break-even against repeated `ripgrep` scans occurs at median $Q^* = 14.06$ queries `[7.97, 29.38]`** for `B2` under full Phase 2 indexing (**`8.22` queries `[4.71, 11.05]`** under `repolens_p1`), `14.39` for `B0`, `14.58` for `B4a`, and **`16.42` `[8.61, 31.89]`** for `B4` (**Fig. 8**). In multi-query interactive exploration, audit sessions, or batched offline evaluation ($Q \approx 8\text{--}20$ per repo), upfront indexing amortizes below repeated CLI scanning; for $1\text{--}5$ ad-hoc grep queries, `ripgrep` dominates strictly.

![Break-even query count](paper_source/calc/out/figures/F_C6_retrieval_breakeven.png)
*Fig. 8. Break-even query count $Q^*$ (number of search invocations on log/linear vertical axis) required for RepoLens retrieval indices (`B0`, `B2`, `B4a`, `B4`) to amortize upfront Phase 2 Full or P1 indexing cost vs. repeated `ripgrep` CLI scans (`176.8 ms` p50) across 22 `TRAINVAL` repos (`B4` $n=19$; `[calc: calc_capability_and_pareto.py -> out/figures/F_C6_retrieval_breakeven.png]`).*

### Pareto Frontier Analysis: Cost vs. Capability and Cost vs. Agreement

Plotting median wall-clock time against capability coverage $\text{CCI}_{\text{eq}}$ across all 9 locally benchmarked tools (**Fig. 9**, `[calc: capability_and_pareto.json]`) cleanly separates non-dominated trade-offs from strictly dominated baselines:
1. **Capability–Cost Pareto Frontier:** Five configurations lie on the non-dominated frontier: **`ripgrep`** (`57.0 ms`, `CCI=0.333`), **`Universal Ctags`** (`168.3 ms`, `0.389`), **`aider_style`** (`1,204.6 ms`, `0.500`), **`repolens_p1`** (`1,356.2 ms`, `0.667`), and **`repolens_full`** (`2,291.2 ms`, `1.000`). Four tools are **strictly dominated** on this two-axis trade-off: `tree_sitter_tags` (`742.7 ms`, equal `0.389` CCI to `ctags` at $4.4\times$ higher wall time), `lizard` (`1,066.1 ms`, lower `0.278` CCI than `ctags` at $6.3\times$ cost), `radon` (`667.2 ms`, `0.222` on Python subset), and `pycg` (`24,292 ms`, `0.278` CCI on 2 Python repos—dominated simultaneously in time and capability).
2. **Symbol-Agreement–Cost Pareto Frontier:** When restricting evaluation strictly to syntactic symbol extraction parity vs. RepoLens (`35,878`–`83,495` matches), `ripgrep` (`57.0 ms`, `0.391`), `ctags` (`168.3 ms`, `0.815`), `tree_sitter_tags` (`742.7 ms`, `0.910`), and `repolens_p1` (`1,356.2 ms`, `1.000`) form an ascending frontier where higher AST fidelity purchases consistent increases in extraction precision/coverage (especially for TS arrow functions and Python exact oracle parity).

![Pareto cost vs capability](paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.png)
*Fig. 9. Cost (median indexing wall time in ms, horizontal axis) vs. descriptive Capability Coverage Index ($\text{CCI}_{\text{eq}} \in [0, 1]$, vertical axis) showing the five-point Pareto frontier (`ripgrep`, `Universal Ctags`, `aider_style`, `repolens_p1`, `repolens_full`) and four dominated tools (`radon`, `tree_sitter_tags`, `lizard`, `pycg`, `[calc: calc_capability_and_pareto.py -> out/figures/F_C2_pareto_cost_vs_capability.png]`).*

---

## 5.6 Synthesis: What Is Different, How Different, and How Efficient

Table 38 distills the core comparative study into plain-language findings, Table 39 contrasts the Phase 6/7 Learning Workspace against workspace-documented comprehension/documentation aids (`IMPLEMENTED+NOT-USER-EVALUATED`, documented capabilities only), and the summary below records where RepoLens performs **worse**, **equal**, and **better**.

**TABLE 38.** Three-Column Synthesis of What Is Different, How Different, and How Efficient Across All Core Offline Methods.

| Comparator Tool / Family | What Is Different | How Different (Measured / `EXPLORATORY`) | How Efficient (42-Repo Corpus, Matched CIs) |
|---|---|---|---|
| **`ripgrep`** (`16.0.0`) | Regex line matcher; zero AST, zero graph edges, zero persistent index or ranking | Regex symbol misses (`39.1%` RL coverage; Jaccard `0.372` corpus / `0.451` dev); `0` calls/metrics | **RepoLens `54.37x` slower** upfront `[35.64, 94.00]` (`57.0 ms`); breaks even at **$Q^* = 14.06$ queries** (`0.216 ms` `B2` vs `176.8 ms` `rg` query) |
| **`Universal Ctags`** (`6.1.0`) | Flat regex/scanner tags with non-function bloat; zero edges, metrics, or ranking | Corpus `J=0.633`, dev `J=0.536`: `ctags` emits `54K+` const/prop/var tags on dev repos, yet misses `1,875` TS arrow functions | **RepoLens `19.40x` slower** `[14.80, 27.25]` (`168.3 ms`; `11.03x` RSS); `ctags` is Pareto-optimal for fast pure tag extraction |
| **`tree-sitter` tags** | AST tag emission without cross-file graph, edge status, metrics, or persistence | Closest symbol alignment (`J=0.865` corpus / `0.814` dev); differs mainly on TS arrow functions & C macro recovery | **RepoLens `3.43x` slower** `[2.72, 7.85]` (`742.7 ms`); `1.91x` slower for `P1`; parsing alone is only `6.8%` of RepoLens time |
| **`Python ast` oracle** | Standard-library single-language exact definition oracle; no cross-file graph | RepoLens achieves **`100.0%` recall** (`18,181/18,181` corpus; `3,098/3,098` dev, `J=0.9914` corpus / `1.000` dev) | Reference ground-truth check (negligible standalone Python AST cost) |
| **`lizard`** (`1.26.1`) & **`radon`** (`6.0.1`) | Standalone cyclomatic complexity counters; zero symbols/edges/retrieval | `lizard` matches **`90.9%` exact** ($\rho=0.880$; dev Java bias `+0.564` on nested lambdas/ternaries); `radon` `48.5%` exact ($\rho=0.425$, dev `-1.221` comprehensions/nesting) | **RepoLens `3.13x` slower** vs `lizard` `[2.35, 4.12]` and **`7.77x` slower** vs `radon` `[4.04, 12.13]`, while emitting full Graph IR + SQLite + FTS5 |
| **`aider_style`** (`nx 3.7`) | Unlabelled cross-file ref-graph PageRank for LLM prompt packing (`B4a`) | File-level static PPR agrees moderately ($\tau=0.513$), but query-level **`B4` vs `B4a` disagrees ($\tau=-0.072$**, top-10 `48.3%`); retrieval accuracy `PENDING` | **RepoLens `2.45x` slower** `[2.23, 3.09]` (`1,204.6 ms` matched); `1.27x` vs `P1` while producing typed function edges, complexity, and evidence |
| **`PyCG`** (`0.0.8`) | Whole-program Python flow/assignment solver; crashes on heavy modern repos | Micro-benchmark: `native` **$F_1=0.929$ vs `PyCG` $0.786$**; on dev repos `PyCG` crashed `5/7` corpus repos and emitted `0` edges on `click` | **RepoLens `12.8x` faster** (`0.078x` wall time `[0.051, 0.105]`, `24,292 ms` on 2 Py repos), equal RSS (`0.984x`) |
| **`naive_name`** (ablation) | Naive global symbol-name resolution inside RepoLens (no scopes/imports/types) | Micro $F_1=0.750$ vs `native` $0.929$; on 16 dev repos `naive` misses `18,732` `native` resolutions while over-linking `5,132` unres/dyn calls + `458` conflicts | Negligible resolver delta inside identical Phase 2 pipeline |
| **`CodeQL`/`Joern`/`Semgrep`/`SCIP`/`Understand`/`Sourcetrail`** | Compiler-backed (`CodeQL`, `SCIP`, `Understand`), CPG (`Joern`), or pattern (`Semgrep`) platforms | Higher compiler precision (`CodeQL`, `SCIP`, `Understand`), but lack built-in `BM25F`/LTR function retrieval & abstaining evidence bundles; `NOT-RUN` | Build-coupled & multi-GB DB overhead (`CodeQL`/`Joern` documented); RepoLens runs build-free under 83.4 MB median RSS |

**TABLE 39.** Documented Capability Comparison: RepoLens Learning Workspace vs. Workspace-Referenced Comprehension & Documentation Tools (`NOT-RUN` External Aids; Zero Effectiveness Claims).

| Aid / Reference System | Zero-LLM Core Operation | Preserves Source Files (No Header Injection) | Deterministic Line/Fn/File Lessons | Static Review Rules (69) & Suppression | Predict-Then-Reveal Quiz + Leitner | Concept & Interview Prep + Premise Check | Audit / Study Status |
|---|---|---|---|---|---|---|---|
| `CodeWiki` (MIT, documented) | No (LLM doc agents) | Yes (generates wiki/TechDocs) | Generated LLM prose | No | No | No | `NOT-RUN` (inspected in `docs/FOUR_REPO_IMPLEMENTATION_REPORT.md`) |
| `local-ai-generate-docs` (ISC, documented) | No (local LLM prompts) | No (`write-to-beginning-files`) | LLM header blocks | No (fragile-file metrics) | No | No | `NOT-RUN` (documented reference only) |
| `LocalRAG-Pro` (MIT, documented) | No (RAG + LLM chat) | Yes | Chunk snippets only | No | No | No | `NOT-RUN` (documented reference only) |
| `LocalLLM` (documented) | No (Ollama/LlamaIndex) | Yes | LLM Q&A only | No | No | No | `NOT-RUN` (documented reference only) |
| **RepoLens Learning Workspace** | **Yes** (Ollama strictly opt-in) | **Yes** (read-only on target repo) | **Yes** (AST templates + 11 sections) | **Yes** (69 rules; `DEP-002` bug noted) | **Yes** (12 generators; 5 Leitner boxes) | **Yes** (70 concepts, 160 Qs, 316 draft) | `IMPLEMENTED+NOT-USER-EVALUATED` (`F1/F2/F4` `DESIGNED`) |

### Explicit Accounting: Worse, Equal, and Better

- **Where RepoLens Is Worse (Measured with CIs):**
  1. **Raw symbol/regex/complexity scanning speed:** On 42 repos, `RepoLens Full` is **`54.37x` slower than `ripgrep`** (`[35.64, 94.00]`), **`19.40x` slower than `ctags`** (`[14.80, 27.25]`), **`3.43x` slower than `tree-sitter tags`** (`[2.72, 7.85]`), **`3.13x` slower than `lizard`** (`[2.35, 4.12]`), and uses `11.03x`–`19.68x` higher peak RSS (`83.4 MB` vs `7.8/6.9 MB`). Scaling is mildly super-linear ($b=1.150$ vs `0.342–0.717`). For small $Q < 8$ ad-hoc searches, `ripgrep` dominates on latency.
  2. **Incremental rebuild amortization & 100 KLOC `/ask` budget:** Despite `ParseCache` hashing, full-snapshot graph resolution & SQLite storage keep incremental git commits at only **`0.99x–1.15x`** speedup (`click`, `chi`, `doctest`). Additionally, the synthetic 100 KLOC `/ask` latency test (`test_ui_scale.py`) measured **`501.80 ms`**, failing its `<= 300.0 ms` budget on the reference Windows laptop.
  3. **Preprocessor-heavy C/C++ clean parse & semantics:** C clean parse (`0.783`) and C++ clean parse (`0.505`; `spdlog` `0.1899`) lag compiler-driven tools (`CodeQL`/`clang`), and C++ resolution remains `experimental` (`83.8%` synthetic fixture rate).
- **Where RepoLens Is Equal:**
  1. **Python syntactic symbol extraction:** Matches the exact Python `ast` oracle with **`100.0%` recall** across all 7 corpus repos (`J=0.9914`) and `1.0000` Jaccard on the dev subset—statistically tied with `tree-sitter tags` and `ctags`.
  2. **Cyclomatic complexity vs. `lizard`:** On 75,917 matched functions across 42 repos, achieves `90.9%` exact match (`92.5%` repo mean, `rho = 0.908`), essentially equivalent in Go (`97.3%`), Python (`94.8%`), and C++ (`93.6%`).
- **Where RepoLens Is Better:**
  1. **Unified multi-capability offline delivery on a single Pareto frontier (`CCI=1.000`):** Delivers polyglot symbol tables, status-labeled typed graphs (`CALLS/IMPORTS/INHERITS/IMPLEMENTS/REFERENCES/TESTS`), AST complexity, BM25F/PPR/LTR ranking (`0.216 ms` `B2` median query latency, breaking even vs `ripgrep` at $Q^* \approx 14.1$ queries), deterministic evidence bundles, and educational inspection tools in one build-free FOSS pipeline (`83.4 MB` median RSS).
  2. **Robustness and efficiency vs. Python interprocedural analyzer (`PyCG`):** Succeeds on `42/42` repos including all `7/7` Python repos where `PyCG 0.0.8` failed on `5/7`, runs **`12.8x` faster** on the `2` succeeded Python repos (`[0.051, 0.105]` ratio), and achieves higher point-estimate $F_1$ than both `PyCG` (`0.786`) and `naive_name` (`0.750`) on the 26-call Python micro-benchmark ($F_1 = 0.929$).
  3. **Epistemic transparency vs. heuristic ref-graphs (`naive_name`, `aider_style`):** Instead of collapsing all references into unlabeled file weights or over-confident name matches (`5,132` false `naive_name` resolutions/dynamic hits prevented in dev), RepoLens isolates `ambiguous`, `dynamic`, and typed `unresolved` reasons alongside `41.0%–18.5%` resolved calls and static `TESTS` links (`141,578` edges). *(Crucial caveat: whether this structural fidelity improves human-judged retrieval `NDCG@10` or corpus call precision awaits `PENDING-HUMAN-LABELS`.)*

---

## 5.7 Threats Specific to the Comparative Study

1. **Tool-Scope & Pipeline Mismatch:** Comparing end-to-end RepoLens (I/O discovery, AST, complexity, resolution, SQLite FTS5) against stateless single-purpose CLIs (`ripgrep`, `ctags`, `lizard`) compares dissimilar scopes; we mitigate this via `repolens_p1`, parse+graph isolation, Amdahl stage shares, and capability normalization ($\text{ms/CCI}$), yet Python interpreter startup (`~685 ms`) remains inseparable from pure subprocess comparisons.
2. **Kind Mapping Harmonization:** Filtering `ctags` raw tags (`24,300` constants, `20,813` properties) into comparable `function`/`class` buckets penalizes `ctags` precision whenever object properties or macros overlap syntactic ranges; conversely, RepoLens counts arrow expressions as functions in TS while `ctags` does not.
3. **Unrun External Platforms (`NOT-RUN`):** Omitting `CodeQL` (licence restriction), `SCIP`, `Joern`, `Semgrep`, `OpenGrok`, `Understand`, `Sourcetrail`, and upstream `CodeWiki`/`LocalRAG-Pro`/`LocalLLM` from live runtime execution restricts empirical Pareto plotting to 9 locally measured modes; Table 26 and Table 39 qualitative cells reflect reviewed workspace documentation rather than local execution.
4. **Subset & Small-$N$ Constraints:** Only Python has an exact AST oracle (`7` repos; `2` in `dev`), `radon` applies only to Python (`7` repos), and `PyCG` completed on only `2` Python repos (`n=2` wide CI `[0.051, 0.105]`), preventing corpus-wide cross-tool call-graph extrapolation beyond Python.
5. **Post-Hoc `dev`-Only Fine-Grained Comparisons:** Pairwise tool Jaccard, `native` vs `naive_name` & `pycg` edge overlaps, `B4` vs `B4a` correlations, Bland–Altman LoAs, and Amdahl stage splits (`D-7-01`) were performed after Phase 2–3 results strictly on the 16 `dev` repos; generalization to held-out repos is inferred, not directly re-benchmarked, and corpus call precision, retrieval `NDCG@10`, and user learning outcomes remain **`[PENDING]`**.
6. **Configuration & OS Bias:** Default CLI flags (`ctags --fields=+KnS --extras=+q`, `lizard` defaults, `aider_style` reimplemented over `tree-sitter` tags + `networkx 3.7` rather than live `aider-chat`) on Windows 11 NTFS cannot predict Linux build-server performance or tuned multi-daemon server deployments.

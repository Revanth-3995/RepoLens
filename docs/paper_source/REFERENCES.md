# RepoLens Technical Source (v2) — Reference List & Verification Ledger

Per Section 0.5, **no author lists, venues, years, DOIs, or page numbers have been fabricated** beyond entries verified directly in `paper/refs.bib`, `paper/REFS_TODO.md`, `pyproject.toml`, and workspace `docs/`/`results/`. Every external reference carries a mandatory `TODO-VERIFY` column for bibliographic completion prior to submission.

| # | BibTeX / Tag Key | Short Citation / Title (Verified in Workspace) | Role in Manuscript | `TODO-VERIFY` Status & Fields to Verify |
|---|---|---|---|---|
| `[1]` | `treesitter` | *Tree-sitter: An incremental parsing system for programming tools* (`tree-sitter 0.25.2`, MIT) | Sections 2.2, 3.4, 5 | **`TODO-VERIFY`**: Confirm canonical author/maintainer (Max Brunsfeld / Tree-sitter team), release year, URL |
| `[2]` | `ctags` | *Universal Ctags* (`v6.1.0`, GPL-2.0) | Sections 2.2, 5 | **`TODO-VERIFY`**: Confirm maintainers citation, release year, repository URL |
| `[3]` | `ripgrep` | *ripgrep (`rg`)* (`16.0.0`, rev `669cb4c755`, MIT / Unlicense) | Sections 2.1, 5, 6.3 | **`TODO-VERIFY`**: Confirm Andrew Gallant citation, year, repository URL |
| `[4]` | `lizard` | *Lizard: Cyclomatic complexity analyzer* (`1.26.1`, MIT) | Sections 2.7, 5 | **`TODO-VERIFY`**: Confirm Terry Yin citation, year, repository URL |
| `[5]` | `radon` | *Radon: Python code metrics* (`6.0.1`, MIT) | Sections 2.7, 5 | **`TODO-VERIFY`**: Confirm Michele Lacchia citation, year, repository URL |
| `[6]` | `pycg` | *PyCG: Practical Call Graph Generation in Python* (`pycg 0.0.8`, Apache-2.0) | Sections 2.4, 5 | **`TODO-VERIFY`**: Confirm Vitalis Salis et al., ICSE year, venue pages, DOI |
| `[7]` | `aider` | *Aider Repository Map* (analogue reimplemented with `networkx 3.7`) | Sections 2.3, 3.10, 5 | **`TODO-VERIFY`**: Confirm Paul Gauthier / Aider docs URL and access date |
| `[8]` | `e5small` | *`intfloat/e5-small-v2` text embeddings* (`33.4M`, MIT, HuggingFace SHA `ffb93f3b...`) | Sections 2.8, 3.10, 4.4, 6 | **`TODO-VERIFY`**: Confirm Liang Wang et al. citation, year, HF model card/arXiv |
| `[9]` | `lightgbm` | *LightGBM: A Highly Efficient Gradient Boosting Decision Tree* (`lightgbm >= 4.5.0`, `4.7.0` measured, MIT) | Sections 2.10, 3.13 | **`TODO-VERIFY`**: Confirm Guolin Ke et al., NeurIPS 2017 pages & venue |
| `[10]` | `scikitlearn` | *Scikit-learn: Machine Learning in Python* (`scikit-learn >= 1.5.0`, `1.9.1` measured, BSD-3-Clause) | Sections 2.10, 3.13 | **`TODO-VERIFY`**: Confirm Pedregosa et al., JMLR 2011 volume/pages |
| `[11]` | `swebench` | *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* | Sections 2.11, 3.16, 4.3, 6.1 | **`TODO-VERIFY`**: Confirm Jimenez et al., ICLR 2024 authors & arXiv/OpenReview |
| `[12]` | `bm25` | *The Probabilistic Relevance Framework: BM25 and Beyond* (plus BM25F formulation) | Sections 2.10, 3.10 | **`TODO-VERIFY`**: Confirm Robertson & Zaragoza, FnTIR 2009 volume/pages (+ Robertson et al. BM25F CIKM 2004) |
| `[13]` | `pagerank` | *The PageRank Citation Ranking: Bringing Order to the Web* | Sections 2.3, 3.10, 3.12 | **`TODO-VERIFY`**: Confirm Page, Brin, Motwani, Winograd, Stanford InfoLab 1999 TR |
| `[14]` | `holm1979` | *A Simple Sequentially Rejective Multiple Test Procedure* | Sections 4.2, 6.1 | **`TODO-VERIFY`**: Confirm Sture Holm, Scand. J. Statist. 1979 volume/pages |
| `[15]` | `wilson1927` | *Probable Inference, the Law of Succession, and Statistical Inference* | Sections 4.2, 6.2 | **`TODO-VERIFY`**: Confirm Edwin B. Wilson, JASA 1927 volume/pages |
| `[16]` | `todo-grep` | POSIX / GNU `grep` pattern scanner | Section 2.1 | **`TODO-VERIFY`**: Verify canonical GNU `grep` / IEEE POSIX reference |
| `[17]` | `todo-opengrok` | `OpenGrok` source code search and cross-reference engine | Sections 2.1, 5 | **`TODO-VERIFY`**: Verify upstream project documentation, maintainer, licence (CDDL), URL |
| `[18]` | `todo-zoekt` | `Zoekt` fast trigram-based code search engine | Sections 2.1, 5 | **`TODO-VERIFY`**: Verify Han-Wen Nienhuys / Sourcegraph Zoekt repo URL & docs |
| `[19]` | `todo-scip` | `SCIP` Code Intelligence Protocol & language indexers (`scip-*`) | Sections 2.2, 5 | **`TODO-VERIFY`**: Verify Sourcegraph SCIP specification, repo URL, licence |
| `[20]` | `todo-sourcegraph` | `Sourcegraph` code search & navigation | Section 2.2 | **`TODO-VERIFY`**: Verify canonical documentation / engineering citation |
| `[21]` | `todo-jarvis` | `Jarvis` demand-driven Python call graph generator | Section 2.4 | **`TODO-VERIFY`**: Verify authors, ICSE/venue year, pages, DOI |
| `[22]` | `todo-codeql` | GitHub `CodeQL` semantic code analysis engine | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify GitHub CodeQL documentation, De Moor et al. Semmle papers, licence URL |
| `[23]` | `todo-joern` | `Joern` Code Property Graph (CPG) analysis platform | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify Yamaguchi et al. IEEE S&P 2014 CPG paper & Joern URL |
| `[24]` | `todo-semgrep` | `Semgrep` static syntactic/semantic pattern engine | Sections 2.5, 5 | **`TODO-VERIFY`**: Verify Semgrep docs, repo URL, LGPL licence |
| `[25]` | `todo-understand` | SciTools `Understand` IDE & static metrics browser | Sections 2.6, 5 | **`TODO-VERIFY`**: Verify SciTools vendor documentation & version |
| `[26]` | `todo-sourcetrail` | `Sourcetrail` cross-platform source explorer | Sections 2.6, 5 | **`TODO-VERIFY`**: Verify Coati Software / Sourcetrail repo & archive note |
| `[27]` | `todo-mccabe` | McCabe cyclomatic complexity measure | Sections 2.7, 3.7 | **`TODO-VERIFY`**: Verify Thomas J. McCabe, IEEE TSE 1976 citation |
| `[28]` | `todo-copilot` | GitHub `Copilot` coding assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Chen et al. Codex / Copilot official citation |
| `[29]` | `todo-cursor` | `Cursor` AI-native code editor (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify official Cursor product/documentation reference |
| `[30]` | `todo-continue` | `Continue` open-source IDE assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Continue repository URL & Apache-2.0 metadata |
| `[31]` | `todo-cody` | Sourcegraph `Cody` retrieval-augmented assistant (context contrast) | Section 2.8 | **`TODO-VERIFY`**: Verify Sourcegraph Cody architecture docs |
| `[32]` | `todo-locagent` | `LocAgent` graph-guided agent localization system | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[33]` | `todo-spider` | `SpIDER` code retrieval/ranking system | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[34]` | `todo-coret` | `CoRet` code retrieval framework | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[35]` | `todo-llmirq` | `LLmiRQ` code query/ranking framework | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[36]` | `todo-repograph` | `RepoGraph` repository graph construction/localization | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[37]` | `todo-codexgraph` | `CodexGraph` graph database + LLM interface | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[38]` | `todo-draco` | `DraCo` dataflow-guided repository completion | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[39]` | `todo-graphcoder` | `GraphCoder` graph-augmented code completion | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify authors, year, venue, DOI/arXiv |
| `[40]` | `todo-repocoder` | `RepoCoder` iterative repository retrieval & generation | Section 2.9 | **`TODO-VERIFY`**: Not in workspace sources — verify Zhang et al., EMNLP year, arXiv |
| `[41]` | `todo-bluir` | `BLUiR` structured bug localization (`Saha et al.`) + `Ye et al.` + `Shao & Smith` + `Bench4BL` | Section 2.10 | **`TODO-VERIFY`**: Not in workspace sources — verify Saha et al. ASE, Ye et al. FSE, Shao & Smith, Lee et al. Bench4BL |
| `[42]` | `todo-csn-cosqa` | `CodeSearchNet` & `CoSQA` snippet retrieval benchmarks | Section 2.11 | **`TODO-VERIFY`**: Verify Husain et al. (CodeSearchNet) and Huang et al. (CoSQA) venues/DOIs |
| `[43]` | `todo-c3-maslov` | C3 Superclass Linearization (`Barrett et al.`) & Maslov–Sneppen Degree-Preserving Rewiring | Sections 3.6, 3.8 | **`TODO-VERIFY`**: Verify Barrett et al. OOPSLA 1996 (C3) & Maslov–Sneppen Science 2002 citations |
| `[44]` | `todo-tarjan-porter` | Tarjan SCC algorithm & Porter Stemmer & Bland–Altman & Weighted Kappa | Sections 3.10, 3.15, 3.16, 4.1 | **`TODO-VERIFY`**: Verify Tarjan SICOMP 1972, Porter 1980, Bland & Altman Lancet 1986, Cohen Psychol. Bull. 1968 |
| `[45]` | `todo-minilm-bge` | `all-MiniLM-L6-v2` (Apache-2.0) & `BAAI/bge-small-en-v1.5` (MIT) dense screen candidates | Section 3.10 | **`TODO-VERIFY`**: Confirm Wang et al. MiniLM & Xiao et al. BGE model/paper citations |

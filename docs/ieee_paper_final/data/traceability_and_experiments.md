# RepoLens IEEE Research Paper — Claim Traceability Matrix & Experiment Log

Supporting artifact for `RepoLens_IEEE_Research_Paper_Final.docx` / `.pdf`.
All code symbols verified directly against `src/repolens/` and all measurements derived strictly from committed `results/` or `docs/ieee_paper_final/data/` JSON/CSV files.

---

## 1. Research Claim-to-Code & Data Traceability Matrix

| Paper Claim / Formulation | Primary Source Module (`src/repolens/`) | Exact Function / Symbol | Experimental / Data Evidence |
|---|---|---|---|
| **Offline, zero-execution, byte-addressed determinism** (`GraphIR`, `graph_hash`) | `pipeline.py`, `graph/builder.py`, `graph/ids.py`, `ingest/discovery.py`, `ingest/decoding.py` | `index_codebase`, `make_node_id`, `make_edge_id`, `compute_graph_hash`, `is_binary_bytes` | `results/audit/AUDIT_REPORT.md`; `exp3_staleness.repeatability_trials` (`5/5` identical hashes on `click`, `chi`, `jansson`) |
| **Epistemic multigraph `G=(V,E,κ_V,κ_E,σ,π)` & 4-state edge classification** (Eq. 1–2) | `graph/enums.py`, `graph/ir.py`, `resolve/native_provider.py`, `adapters/c_cpp_adapter.py` | `NodeKind`, `EdgeKind`, `EdgeStatus`, `ReasonCode`, `NativeResolverProvider`, C/C++ macro retry | `results/phase2/tables/T3_call_resolution.csv` (`666,187` calls: `23.32%` resolved, `15.43%` ambig, `0.63%` dyn, `60.62%` unres); `resolver_fixture_rates.json` (`83.8%–100%`) |
| **Declarative McCabe complexity with closure-boundary stopping** (Eq. 3) | `metrics/complexity.py`, `metrics/decision_points.yaml` | `compute_function_complexity`, `load_decision_point_rules` | `results/phase2/tables/T5_complexity_agreement.csv` (`75,917` funcs, `90.9%` exact vs `lizard`, `rho=0.880`; `48.5%` vs `radon` across `11,827` Py funcs) |
| **42-Repo symbol extraction parity & Python `ast` oracle** | `adapters/ts_utils.py`, `adapters/python_adapter.py` | `PythonAdapter` + `ast` enrichment, 7 Tree-sitter `0.25.2` grammars | `results/phase2/tables/T2_symbol_parity.csv` (`18,181/18,181` Py `ast` = `100%` recall, Jaccard `0.991`; `0.865` TS tags, `0.633` Ctags, `0.372` ripgrep) |
| **Indexing efficiency, Amdahl stage shares, & Break-Even `Q*`** (Eq. 7) | `store/sqlite_store.py`, `retrieve/bm25.py` | `SQLiteStore`, `RetrievalIndex` | `docs/paper_source/calc/out/efficiency_and_scaling.json` (`2,291.2 ms` med, `83.4 MB` RSS, `402.6 KB/KLOC`, `b=1.150`, `Q*=14.1` [8.0, 29.4]); `dev` Amdahl shares (`43.0%` ingest, `19.9%` SQLite, `18.3%` resolve, `6.8%` parse) |
| **`B2` BM25F, `B3` 1-Hop Boost, `B4` Fn PPR & `HYBRID_RRF` Fusion** (Eq. 4–5) | `retrieve/systems.py`, `ask/hybrid_rag.py` | `run_system_query`, `FunctionGraphAdj`, `hybrid_search` (`k=40, w_B0=1.35, w_B2=1.0, w_B3=1.15`) | `docs/ieee_paper_final/data/dev_experiments_results.json` (`exp1_retrieval`: `180` queries across `16 dev` repos; `B3 +64.3%` Hit@5 on `Q_hop`; uncalibrated `w_B0=1.35` degrades `HYBRID_RRF`) |
| **Reverse `k`-hop Blast Radius & File Fragility Score `S_frag(f)`** (Eq. 6) | `learn/impact.py` | `_file_dependency_maps`, `_bfs_hops`, `compute_fragile_files`, `analyze_target_blast_radius`, `analyze_git_impact` | `dev_experiments_results.json` (`exp2_fragility`: `16 dev` repos, `4,926` files, `1,196` high-risk, `222` untested, `4.9% -> 13.9% -> 20.3% -> 23.5%` blast radius, `59.3 ms` median, `100%` deterministic) |
| **Architecture Layer Recovery, Flow Tracer, Wiki & `GraphDiff` Staleness** (Alg. 1) | `learn/architecture.py`, `learn/diff_stale.py`, `comprehend/wiki.py` | `infer_layers`, `trace_request_flows`, `_discover_modules`, `generate_repo_wiki`, `analyze_workspace_diff_and_stale_docs` | `dev_experiments_results.json` (`549` flows, `56` violations; `exp3_staleness`: `6` repos, `223` Wiki pages, Prec `0.9877`, Rec `1.000`, `F1=0.9937`, `92.2 ms`; C return-type regex limitation on `jansson`) |
| **`O17` Lexicographic Evidence Paths & Explicit Abstention** (Alg. 1) | `evidence/paths.py`, `evidence/builder.py` | `_path_sort_key`, `_build_undirected_adj` (`MAX_HOPS=3`, `branch<=64`, `NO_RESOLVED_PATH`) | `tests/unit/test_evidence*.py`; schema-validated bundles (human `E8` 150-bundle audit pending) |
| **41-Feature Controlled LTR Framework (`1.0.2` / `81860d5e8db45b9e`)** | `features/{schema,lexical,graph_features,extractor}.py`, `rank/cv.py`, `exp/stats.py` | `feature_schema_hash`, `nested_cv_rank`, `cluster_bootstrap` | `bench/splits.json` (`22/8/12`), `results/phase4/dev/simulate_stats.json` (`2.5%` bootstrap vs `7.5%` Wilcoxon null rejection); **human relevance labels pending** |
| **Live Studio UI Workspaces & Scale Caveats** | `ui/{server,cli,security}.py`, `ui/static/*` | `create_ui_app`, `_SecurityASGIMiddleware` | Live `1600x1000` Studio screenshots on `pallets/click` (`fig4`, `fig5`); `test_ui_scale.py` (`501.8–531.9 ms > 300 ms` budget on `100 KLOC` synthetic `/ask`) |

---

## 2. Concise Log of Experiments Executed for Final Transformation

1. **`docs/ieee_paper_final/scripts/run_dev_experiments.py`** (`.venv\Scripts\python.exe`, Windows 11, i7-1255U, Python 3.13.3, seed `20260301`, strictly `eval_role=dev` repos—zero `TEST` repos touched):
   - **Exp 1 (`180` queries, `16` dev repos):** `Q_doc` (`n=98`) + `Q_hop` (`n=82`), comparing `B0`, `B2`, `B3`, `B4`, `B4A`, `HYBRID_RRF` with 2,000-rep repo-cluster bootstrap 95% CIs.
   - **Exp 2 (`4,926` non-test files, `16` dev repos, `5` repeats/repo):** Fragility tiers, untested high-risk count, `k=1..4` blast radius, layers, upward violations, flows, runtime mean ± std, determinism check (`16/16` pass).
   - **Exp 3 (`6` multi-language repos, `223` Wiki pages + `3x5` repeatability):** Baseline clean check (`0` false positives) + controlled mutations + `N=5` cold re-index trials (`click`, `chi`, `jansson`).
2. **Chart & Figure Scripts (`docs/ieee_paper_final/scripts/`):**
   - `make_arch_diagram.py` -> `figures/fig1_architecture.png`
   - `make_phase2_chart.py` -> `figures/fig2_scaling_breakeven.png`
   - `make_dev_experiments_chart.py` -> `figures/fig3_epistemic_retrieval_impact.png`
   - `compose_screenshots.py` -> `figures/fig4_studio_explore_arch.png`, `figures/fig5_studio_impact_search.png` (from live `pallets/click` Studio captures in `screenshots/`).
3. **Document Builder (`docs/ieee_paper_final/scripts/build_ieee_paper.py`):**
   - Produces editable IEEE DOCX + Word-exported PDF in `Downloads/RepoLens_IEEE_Research_Paper_Final.{docx,pdf}` and renders per-page PNGs for visual inspection.

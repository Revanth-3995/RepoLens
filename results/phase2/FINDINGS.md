# RepoLens Phase 2 Findings (final)

Generated strictly from raw evaluation JSON/CSV artifacts via `repolens eval report`.

## Corpus & Efficiency
- Evaluated repositories in this report: 42
- Cold CLI startup_ms: 685.394

## Symbol Parity (T2)
- `ctags`: RepoLens matched 74732/101113 (73.9%) baseline symbols
- `python_ast_oracle`: RepoLens matched 18181/18181 (100.0%) baseline symbols
- `ripgrep`: RepoLens matched 35878/40684 (88.2%) baseline symbols
- `tree_sitter_tags`: RepoLens matched 83495/88257 (94.6%) baseline symbols

## PyCG Micro-Benchmark (T6)
- `naive_name`: P=1.000, R=0.600, F1=0.750
- `native`: P=1.000, R=0.867, F1=0.929
- `pycg`: P=0.846, R=0.733, F1=0.786

## Cyclomatic Complexity Agreement (T5)
- `lizard`: Spearman rho=0.880295, exact=90.9%, MAD=0.3066 (n=75917)
- `radon`: Spearman rho=0.425162, exact=48.5%, MAD=1.2598 (n=11827)

## Human-Annotated Held-Out Gold Status
- Calls gold: pending annotations
- Imports gold: pending annotations
- Tests gold: pending annotations

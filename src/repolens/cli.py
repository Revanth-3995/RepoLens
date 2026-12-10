"""Typer CLI for RepoLens (Phase 1 + Phase 2)."""

from __future__ import annotations

import json
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import typer
import yaml

from repolens import __version__
from repolens.adapters.base import SourceFile
from repolens.adapters.registry import AdapterRegistry
from repolens.adapters.ts_utils import get_grammar_versions
from repolens.audit.cli import register_audit_commands
from repolens.comprehend.cli import register_explain_command
from repolens.config import DEFAULT_MAX_FILE_SIZE_BYTES, DEFAULT_RANDOM_SEED, IndexConfig
from repolens.eval.cli import register_eval_commands
from repolens.eval.corpus import check_heldout_leakage, load_manifest_roles
from repolens.evidence.cli import register_evidence_commands
from repolens.exp.cli import register_exp_commands
from repolens.features.cli import register_features_commands
from repolens.learn.cli import register_learn_commands
from repolens.metrics.report import compare_bench_csvs, write_bench_csv
from repolens.paper.cli import register_paper_commands
from repolens.pipeline import index_codebase
from repolens.qa.cli import register_qa_commands
from repolens.rank.cli import register_rank_commands
from repolens.release.cli import register_release_commands
from repolens.resolve.base import ResolutionOptions
from repolens.resolve.registry import ProviderRegistry, resolve_database
from repolens.retrieve.cli import register_retrieve_commands
from repolens.store import SQLiteStore, get_snapshot_stats, search_symbols
from repolens.store.degrade import degrade_snapshot_edges
from repolens.store.queries import get_function_metrics_summary
from repolens.store.views import shuffle_snapshot_edges
from repolens.ui.cli import register_ui_commands

app = typer.Typer(
    name="repolens",
    help="Deterministic offline polyglot codebase knowledge-graph indexer.",
    no_args_is_help=True,
)
providers_app = typer.Typer(name="providers", help="Inspect resolution providers.")
graph_app = typer.Typer(name="graph", help="Read-only graph views and transformations.")
retrieve_app = typer.Typer(name="retrieve", help="Deterministic offline code retrieval engine.")
features_app = typer.Typer(name="features", help="Frozen 41-feature candidate matrix extractor.")
qa_app = typer.Typer(name="qa", help="Human-annotated retrieval benchmark & split guardrails.")
rank_app = typer.Typer(name="rank", help="Supervised ranker dataset, CV training, and inference.")
exp_app = typer.Typer(name="exp", help="Phase 4 controlled experiments, guards, and paper outputs.")
evidence_app = typer.Typer(name="evidence", help="Deterministic evidence bundles and statistics.")
audit_app = typer.Typer(name="audit", help="E8 evidence-validity audit sampling, packs, and scoring.")
paper_app = typer.Typer(name="paper", help="Generate paper macros and run LaTeX claim/consistency audits.")
release_app = typer.Typer(name="release", help="Reproducibility release bundle builder & env export.")
eval_app = typer.Typer(name="eval", help="RQ-A/RQ-B evaluation harness and paper artifacts.")
app.add_typer(providers_app, name="providers")
app.add_typer(graph_app, name="graph")
app.add_typer(retrieve_app, name="retrieve")
app.add_typer(features_app, name="features")
app.add_typer(qa_app, name="qa")
app.add_typer(rank_app, name="rank")
app.add_typer(exp_app, name="exp")
app.add_typer(evidence_app, name="evidence")
app.add_typer(audit_app, name="audit")
app.add_typer(paper_app, name="paper")
app.add_typer(release_app, name="release")
app.add_typer(eval_app, name="eval")
register_retrieve_commands(retrieve_app)
register_features_commands(features_app)
register_qa_commands(qa_app)
register_rank_commands(rank_app)
register_exp_commands(exp_app)
register_evidence_commands(evidence_app)
register_audit_commands(audit_app)
register_paper_commands(paper_app)
register_release_commands(release_app)
register_explain_command(app)
register_learn_commands(app)
register_ui_commands(app)
register_eval_commands(eval_app)


@app.command("index")
def cmd_index(
    path: Path = typer.Argument(..., help="Path to git repo, directory, or single file."),
    out: Path = typer.Option(Path(".repolens"), "--out", help="Output directory for DB & report."),
    languages: str | None = typer.Option(
        None, "--languages", help="Comma-separated language filter (e.g. python,go)."
    ),
    max_file_size: int = typer.Option(
        DEFAULT_MAX_FILE_SIZE_BYTES, "--max-file-size", help="Max file size in bytes."
    ),
    seed: int = typer.Option(DEFAULT_RANDOM_SEED, "--seed", help="Random seed for run report."),
    store_docstrings: str = typer.Option(
        "full", "--store-docstrings", help="Docstring storage: full, truncated(N), or none."
    ),
    store_signatures: bool = typer.Option(
        True, "--store-signatures/--no-store-signatures", help="Store symbol signatures."
    ),
    providers: str = typer.Option(
        "native", "--providers", help="Comma-separated resolution providers (or 'none')."
    ),
    fallback_name_match: str = typer.Option(
        "unique", "--fallback-name-match", help="Global name fallback: off | unique | all."
    ),
    jobs: str = typer.Option("1", "--jobs", help="Worker processes: integer >= 1 or 'auto'."),
    incremental: bool = typer.Option(
        False, "--incremental", help="Reuse cached ExtractedFacts from cache.db."
    ),
    cache_dir: Path | None = typer.Option(
        None, "--cache-dir", help="Optional directory for parse cache.db."
    ),
    compile_commands: Path | None = typer.Option(
        None, "--compile-commands", help="Optional compile_commands.json path for C/C++ -I dirs."
    ),
) -> None:
    """Index a repository, directory, or single file into SQLite and emit run_report.json."""
    lang_set = (
        frozenset(part.strip().lower() for part in languages.split(",") if part.strip())
        if languages
        else None
    )
    prov_tuple = (
        ()
        if providers.strip().lower() in ("", "none")
        else tuple(p.strip() for p in providers.split(",") if p.strip())
    )
    jobs_val: int | str = "auto" if jobs.strip().lower() == "auto" else max(1, int(jobs))

    cfg = IndexConfig(
        target_path=path,
        out_dir=out,
        languages=lang_set,
        max_file_size_bytes=max_file_size,
        random_seed=seed,
        store_docstrings=store_docstrings,
        store_signatures=store_signatures,
        providers=prov_tuple,
        fallback_name_match=fallback_name_match,
        jobs=jobs_val,
        incremental=incremental,
        cache_dir=cache_dir,
        compile_commands=compile_commands,
    )
    result = index_codebase(cfg)
    r = result.report
    typer.echo(
        json.dumps(
            {
                "snapshot_id": r["snapshot_id"],
                "graph_hash": r["graph_hash"],
                "files_seen": r["files_seen"],
                "files_parsed": r["files_parsed"],
                "coverage": r["coverage"],
                "coverage_all": r["coverage_all"],
                "coverage_code": r["coverage_code"],
                "nodes_count": r["nodes_count"],
                "edges_count": r["edges_count"],
                "total_wall_ms": r["timings_ms"]["total"],
                "kloc_per_sec": r["throughput"]["kloc_per_sec"],
                "db_path": str(result.db_path),
                "report_path": str(result.report_path),
            },
            indent=2,
        )
    )


@app.command("resolve")
def cmd_resolve(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    providers: str = typer.Option(
        "native", "--providers", help="Comma-separated providers (e.g. native,naive_name)."
    ),
    fallback_name_match: str = typer.Option(
        "unique", "--fallback-name-match", help="Global name fallback: off | unique | all."
    ),
    compile_commands: Path | None = typer.Option(
        None, "--compile-commands", help="Optional compile_commands.json path."
    ),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
    final: bool = typer.Option(
        False, "--final", help="Required flag to resolve a held-out repository snapshot."
    ),
) -> None:
    """Run Tier-2 resolution providers idempotently on an existing SQLite snapshot."""
    with SQLiteStore(db) as store:
        snap = store.load_snapshot(snapshot)
    manifest_path = Path("corpus/manifest.yaml")
    if not final and manifest_path.is_file():
        roles = load_manifest_roles(manifest_path)
        if roles.get(snap.root_name) == "heldout":
            typer.echo(
                f"Refusing to run dev resolve on held-out repo '{snap.root_name}' without --final.",
                err=True,
            )
            raise typer.Exit(code=2)

    prov_tuple = tuple(p.strip() for p in providers.split(",") if p.strip())
    opts = ResolutionOptions(
        fallback_name_match=fallback_name_match,
        compile_commands=compile_commands,
        emit_extras=True,
    )
    summary = resolve_database(db, provider_names=prov_tuple, options=opts, snapshot_id=snapshot)
    typer.echo(json.dumps(summary, indent=2, sort_keys=True))


@providers_app.command("list")
def cmd_providers_list() -> None:
    """List registered resolution providers, capabilities, and availability."""
    reg = ProviderRegistry()
    typer.echo(json.dumps(reg.list_providers(), indent=2, sort_keys=True))


@app.command("metrics")
def cmd_metrics(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    top: int = typer.Option(20, "--top", help="Show top-N complex functions."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
) -> None:
    """Show function complexity metrics summary and top-N complex functions."""
    with SQLiteStore(db) as store:
        summary = get_function_metrics_summary(store, top_n=top, snapshot_id=snapshot)
    typer.echo(json.dumps(summary, indent=2, sort_keys=True))


@app.command("degrade")
def cmd_degrade(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    drop: float = typer.Option(0.2, "--drop", help="Fraction of semantic edges to drop (0..1)."),
    seed: int = typer.Option(42, "--seed", help="Deterministic seed."),
    mode: str = typer.Option("random", "--mode", help="random | by_kind | by_status"),
    out: str = typer.Option("degraded_edges", "--out", help="SQLite VIEW name to create."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
    out_json: Path | None = typer.Option(None, "--out-json", help="Optional JSON output path."),
) -> None:
    """Create a deterministic read-only degraded view of surviving edges."""
    res = degrade_snapshot_edges(
        db,
        drop=drop,
        seed=seed,
        mode=mode,
        out_view=out,
        snapshot_id=snapshot,
        out_json=out_json,
    )
    typer.echo(json.dumps(res, indent=2, sort_keys=True))


@app.command("stats")
def cmd_stats(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
) -> None:
    """Show files by language/tier, nodes/edges by kind & status, coverage, and diagnostics."""
    with SQLiteStore(db) as store:
        stats = get_snapshot_stats(store, snapshot_id=snapshot)
    typer.echo(json.dumps(stats, indent=2, sort_keys=True))


@app.command("export")
def cmd_export(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    fmt: str = typer.Option("json", "--format", help="Export format: json or graphml."),
    out: Path | None = typer.Option(None, "--out", help="Output file path (defaults to stdout)."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
    provider: str | None = typer.Option(
        None, "--provider", help="Overlay provider view (e.g. native, naive_name, pycg, merged)."
    ),
) -> None:
    """Export the knowledge graph as JSON or GraphML."""
    fmt_lower = fmt.lower()
    if fmt_lower not in ("json", "graphml"):
        raise typer.BadParameter("Format must be 'json' or 'graphml'.")
    with SQLiteStore(db) as store:
        payload = (
            store.export_json(snapshot_id=snapshot, provider=provider)
            if fmt_lower == "json"
            else store.export_graphml(snapshot_id=snapshot, provider=provider)
        )
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(payload, encoding="utf-8")
        typer.echo(f"Wrote {fmt_lower} export to {out}")
    else:
        typer.echo(payload)


@app.command("symbols")
def cmd_symbols(
    db: Path = typer.Argument(..., help="Path to repolens.db."),
    query: str = typer.Argument(..., help="Symbol name or qualified_name substring."),
    limit: int = typer.Option(50, "--limit", help="Maximum matches to return."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
) -> None:
    """Search indexed symbols by name or qualified_name."""
    with SQLiteStore(db) as store:
        matches = search_symbols(store, query=query, limit=limit, snapshot_id=snapshot)
    typer.echo(json.dumps(matches, indent=2))


@app.command("version")
def cmd_version(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show Python, schema, feature, grammar, and installed extra versions."),
) -> None:
    """Print RepoLens version and optional environment/schema metadata."""
    if not verbose:
        typer.echo(__version__)
        return
    from repolens.features.schema import FEATURE_VERSION, feature_schema_hash
    from repolens.store.migrations import CURRENT_SCHEMA_VERSION

    payload: dict[str, Any] = {
        "repolens_version": __version__,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "sqlite_schema_version": CURRENT_SCHEMA_VERSION,
        "feature_schema_version": FEATURE_VERSION,
        "feature_schema_hash": feature_schema_hash(),
        "grammar_versions": get_grammar_versions(),
        "optional_packages": {},
    }
    for pkg in ("jsonschema", "fastapi", "uvicorn", "lightgbm", "scikit-learn", "sentence-transformers", "torch"):
        try:
            from importlib.metadata import version as pkg_version

            payload["optional_packages"][pkg] = pkg_version(pkg)
        except Exception:
            payload["optional_packages"][pkg] = "not-installed"
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))


@app.command("doctor")
def cmd_doctor() -> None:
    """Verify Python, SQLite WAL mode, and offline loading of all tree-sitter grammars."""
    registry = AdapterRegistry()
    samples: dict[str, tuple[str, bytes]] = {
        "python": ("doc.py", b"def ping():\n    return 1\n"),
        "javascript": ("doc.js", b"function ping() { return 1; }\n"),
        "typescript": ("doc.ts", b"export function ping(): number { return 1; }\n"),
        "java": ("Doc.java", b"public class Doc { public int ping() { return 1; } }\n"),
        "go": ("doc.go", b"package doc\nfunc Ping() int { return 1 }\n"),
        "c": ("doc.c", b"int ping(void) { return 1; }\n"),
        "cpp": ("doc.cpp", b"int ping() { return 1; }\n"),
    }

    checks: dict[str, str] = {}
    all_ok = True
    checks["python"] = f"OK ({platform.python_version()})"

    try:
        conn = sqlite3.connect(":memory:")
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.close()
        checks["sqlite"] = f"OK ({sqlite3.sqlite_version})"
    except Exception as exc:
        checks["sqlite"] = f"FAIL ({exc})"
        all_ok = False

    for adapter in registry.all_adapters():
        cap = adapter.capabilities()
        fname, sample_bytes = samples[cap.language]
        try:
            facts = adapter.extract(
                SourceFile(
                    file_id="doctor",
                    repo_rel_path=fname,
                    language=cap.language,
                    content=sample_bytes.decode("utf-8"),
                    raw_bytes=sample_bytes,
                    encoding="utf-8",
                    is_test=False,
                )
            )
            if len(facts.symbols) >= 1:
                checks[f"adapter:{cap.language}"] = f"OK (resolution_depth={cap.resolution_depth})"
            else:
                checks[f"adapter:{cap.language}"] = "FAIL (0 symbols)"
                all_ok = False
        except Exception as exc:
            checks[f"adapter:{cap.language}"] = f"FAIL ({exc})"
            all_ok = False

    output = {
        "repolens_version": __version__,
        "status": "ok" if all_ok else "failed",
        "checks": checks,
        "grammars": get_grammar_versions(),
    }
    typer.echo(json.dumps(output, indent=2, sort_keys=True))
    if not all_ok:
        raise typer.Exit(code=1)


@app.command("bench")
def cmd_bench(
    manifest: Path = typer.Option(
        Path("corpus/manifest.yaml"), "--manifest", help="Path to corpus manifest YAML."
    ),
    repos_dir: Path = typer.Option(
        Path("corpus/repos"), "--repos-dir", help="Directory containing cloned corpus repos."
    ),
    out: Path = typer.Option(
        Path("bench_out"), "--out", help="Output directory for CSV and reports."
    ),
    repeats: int = typer.Option(
        3, "--repeats", min=1, help="Subprocess runs per repo (cold and warm)."
    ),
    limit: int | None = typer.Option(None, "--limit", help="Optional cap on repos to benchmark."),
    repos: str | None = typer.Option(
        None, "--repos", help="Optional comma-separated repo names from manifest."
    ),
    max_file_size: int = typer.Option(
        DEFAULT_MAX_FILE_SIZE_BYTES, "--max-file-size", help="Max file size in bytes."
    ),
    compare: Path | None = typer.Option(
        None, "--compare", help="Previous bench_results.csv to flag >15% regressions."
    ),
    providers: str = typer.Option(
        "native", "--providers", help="Providers passed to index subprocesses."
    ),
) -> None:
    """Benchmark RepoLens on corpus repos in fresh subprocesses and emit bench_results.csv."""
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = data.get("repos", []) if isinstance(data, dict) else []

    if repos:
        wanted = {r.strip() for r in repos.split(",") if r.strip()}
        entries = [e for e in entries if e.get("name") in wanted]
    if limit is not None:
        entries = entries[:limit]

    startup_ms = _measure_startup_ms()
    out.mkdir(parents=True, exist_ok=True)
    csv_rows: list[dict[str, Any]] = []

    for entry in entries:
        name = str(entry["name"])
        primary_lang = str(entry.get("primary_language", "unknown"))
        repo_path = repos_dir / name
        if not repo_path.is_dir():
            typer.echo(f"[SKIP] {name}: not found at {repo_path}", err=True)
            continue

        run_reports: list[dict[str, Any]] = []
        for r_idx in range(1, repeats + 1):
            run_out = out / name / f"run_{r_idx}"
            if run_out.exists():
                shutil.rmtree(run_out)
            cmd = [
                sys.executable,
                "-m",
                "repolens.cli",
                "index",
                str(repo_path),
                "--out",
                str(run_out),
                "--max-file-size",
                str(max_file_size),
                "--providers",
                providers,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if proc.returncode != 0:
                typer.echo(
                    f"[FAIL] {name} run {r_idx}: exit={proc.returncode}\n{proc.stderr}",
                    err=True,
                )
                break
            report_file = run_out / "run_report.json"
            run_reports.append(json.loads(report_file.read_text(encoding="utf-8")))

        if len(run_reports) != repeats:
            continue

        walls = [float(r["timings_ms"]["total"]) for r in run_reports]
        rss_vals = [int(r["peak_rss_bytes"]) for r in run_reports]
        fps_vals = [float(r["throughput"]["files_per_sec"]) for r in run_reports]
        kloc_vals = [float(r["throughput"]["kloc_per_sec"]) for r in run_reports]
        warm_walls = walls[1:] if len(walls) > 1 else walls
        last = run_reports[-1]

        csv_rows.append(
            {
                "repo": name,
                "language": primary_lang,
                "repeats": repeats,
                "files_seen": last["files_seen"],
                "files_parsed": last["files_parsed"],
                "files_partial": last["files_partial"],
                "files_skipped": last["files_skipped"],
                "files_errored": last["files_errored"],
                "code_files_seen": last.get("code_files_seen", last["files_seen"]),
                "code_files_parsed": last.get("code_files_parsed", last["files_parsed"]),
                "code_files_clean_parsed": last.get(
                    "code_files_clean_parsed", last["files_parsed"]
                ),
                "coverage_all": last.get("coverage_all", last["coverage"]),
                "coverage_code": last.get("coverage_code", last["coverage"]),
                "clean_parse_rate": last.get(
                    "clean_parse_rate", last.get("coverage_code", last["coverage"])
                ),
                "loc_total": last["loc"]["total"],
                "loc_code": last["loc"]["code"],
                "loc_comment": last["loc"]["comment"],
                "loc_blank": last["loc"]["blank"],
                "nodes_count": last["nodes_count"],
                "edges_count": last["edges_count"],
                "diagnostics_count": last["diagnostics_count"],
                "startup_ms": startup_ms,
                "cold_wall_ms": round(walls[0], 3),
                "warm_median_wall_ms": round(statistics.median(warm_walls), 3),
                "median_wall_ms": round(statistics.median(walls), 3),
                "median_peak_rss_mb": round(statistics.median(rss_vals) / (1024 * 1024), 2),
                "median_files_per_sec": round(statistics.median(fps_vals), 2),
                "median_kloc_per_sec": round(statistics.median(kloc_vals), 3),
                "db_size_bytes": last["db_size_bytes"],
                "graph_hash": last["graph_hash"],
            }
        )
        typer.echo(
            f"[OK] {name} ({primary_lang}): {last['files_parsed']}/{last['files_seen']} files, "
            f"median={round(statistics.median(walls), 1)}ms, "
            f"kloc/s={round(statistics.median(kloc_vals), 2)}"
        )

    csv_path = out / "bench_results.csv"
    write_bench_csv(csv_rows, csv_path)
    typer.echo(f"Wrote benchmark CSV ({len(csv_rows)} repos, startup={startup_ms}ms) to {csv_path}")

    if compare is not None and compare.is_file():
        regressions = compare_bench_csvs(compare, csv_rows, threshold_pct=15.0)
        if regressions:
            typer.echo(f"[REGRESSION >15%] {json.dumps(regressions, indent=2)}", err=True)
            raise typer.Exit(code=1)
        typer.echo(f"[COMPARE OK] No >15% time/RSS regressions vs {compare}")


@eval_app.command("guard")
def cmd_eval_guard(
    manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
    tests_dir: Path = typer.Option(Path("tests"), "--tests-dir"),
) -> None:
    """Verify no held-out or test-split repository paths appear inside tests/ or tests/fixtures/."""
    violations = check_heldout_leakage(manifest, tests_dir)
    if violations:
        for v in violations:
            typer.echo(f"[LEAKAGE VIOLATION] {v}", err=True)
        raise typer.Exit(code=1)
    typer.echo("OK: zero held-out/test-split repository references found in tests/.")


@graph_app.command("shuffle")
def cmd_graph_shuffle(
    db: Path = typer.Option(..., "--db", help="Path to repolens.db."),
    seed: int = typer.Option(20260101, "--seed"),
    out_view: str = typer.Option("shuffled_edges", "--out-view"),
    snapshot: str | None = typer.Option(None, "--snapshot"),
    out_json: Path | None = typer.Option(None, "--out-json"),
) -> None:
    """Create a degree-preserving shuffled edge VIEW without mutating snapshots or `edges`."""
    res = shuffle_snapshot_edges(
        db,
        seed=seed,
        out_view=out_view,
        snapshot_id=snapshot,
        out_json=out_json,
    )
    typer.echo(json.dumps(res, indent=2, sort_keys=True))


@app.command("impact")
def cmd_impact(
    db: Path = typer.Argument(..., help="Path to repolens.db or .repolens dir."),
    target: str | None = typer.Option(
        None, "--target", help="Optional file path or symbol for k-hop change impact analysis."
    ),
    git_diff: bool = typer.Option(
        False, "--git-diff", help="Analyze uncommitted/working-tree code change impact."
    ),
    staged: bool = typer.Option(False, "--staged", help="Analyze staged git diff (--cached)."),
    base_ref: str | None = typer.Option(
        None, "--base-ref", help="Compare HEAD against git base ref."
    ),
    top: int = typer.Option(20, "--top", help="Top high-risk files to show."),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
) -> None:
    """Inspect high-risk files, k-hop change impact dependents, and code change impact."""
    from repolens.learn.impact import (
        analyze_git_impact,
        analyze_target_blast_radius,
        compute_fragile_files,
    )

    db_file = db / "repolens.db" if db.is_dir() else db
    with SQLiteStore(db_file) as store:
        graph = store.load_graph(snapshot)

    payload: dict[str, Any] = {"fragile": compute_fragile_files(graph, top_k=top)}
    if target:
        payload["target_blast_radius"] = analyze_target_blast_radius(graph, target=target)
    if git_diff or staged or base_ref:
        payload["git_impact"] = analyze_git_impact(graph, base_ref=base_ref, staged=staged)
    typer.echo(json.dumps(payload, indent=2, sort_keys=True))


@app.command("wiki")
def cmd_wiki(
    db: Path = typer.Argument(..., help="Path to repolens.db or .repolens dir."),
    out: Path = typer.Option(Path(".repolens_wiki"), "--out", help="Output wiki directory."),
    html: bool = typer.Option(
        True, "--html/--no-html", help="Generate self-contained offline index.html viewer."
    ),
    techdocs: Path | None = typer.Option(
        None, "--techdocs", help="Optional directory to export Backstage TechDocs mkdocs.yml + docs/."
    ),
    snapshot: str | None = typer.Option(None, "--snapshot", help="Optional snapshot ID."),
) -> None:
    """Generate deterministic multi-page Markdown wiki, offline HTML viewer, and TechDocs site."""
    from repolens.comprehend.wiki import generate_repo_wiki

    db_file = db / "repolens.db" if db.is_dir() else db
    with SQLiteStore(db_file) as store:
        graph = store.load_graph(snapshot)

    res = generate_repo_wiki(
        graph,
        out_dir=out,
        include_html=html,
        techdocs_dir=techdocs,
    )
    typer.echo(
        json.dumps(
            {
                "out_dir": str(res.out_dir),
                "modules_count": res.modules_count,
                "pages": res.pages,
                "html_path": str(res.html_path) if res.html_path else None,
                "techdocs_dir": str(res.techdocs_dir) if res.techdocs_dir else None,
            },
            indent=2,
            sort_keys=True,
        )
    )


def _measure_startup_ms(repeats: int = 3) -> float:
    """Measure Python + RepoLens CLI + grammar load overhead in a subprocess."""
    probe = (
        "import repolens.cli; "
        "from repolens.adapters.ts_utils import get_ts_language; "
        "[get_ts_language(k) for k in "
        "('python','javascript','typescript','tsx','java','go','c','cpp')]"
    )
    times: list[float] = []
    for _ in range(repeats):
        t0 = time.perf_counter_ns()
        subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            check=False,
        )
        times.append((time.perf_counter_ns() - t0) / 1_000_000.0)
    return round(statistics.median(times), 3)


if __name__ == "__main__":
    app()

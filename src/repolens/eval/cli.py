"""Typer CLI subcommands for `repolens eval ...` (Tasks G, H, and I)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

import typer

from repolens.config import IndexConfig
from repolens.eval.metadata import detect_all_baseline_tools
from repolens.eval.metrics import score_human_gold_jsonl
from repolens.eval.micro import run_eval_pycg_micro
from repolens.eval.report import generate_phase2_report
from repolens.eval.retrieval import benchmark_retrieval_efficiency, run_eval_retrieval
from repolens.eval.retrieval.report import generate_phase3_report
from repolens.eval.runner import (
    run_eval_all,
    run_eval_complexity,
    run_eval_edge_quality,
    run_eval_efficiency,
    run_eval_incremental,
    run_eval_robustness,
    run_eval_symbols,
)
from repolens.eval.sample_viewer import generate_blind_sample
from repolens.graph.enums import EdgeKind
from repolens.pipeline import index_codebase


def register_eval_commands(eval_app: typer.Typer) -> None:
    """Attach all Phase 2 evaluation and reporting subcommands to `eval_app`."""

    @eval_app.command("doctor")
    def cmd_eval_doctor() -> None:
        """Check availability and versions of all offline baseline tools."""
        tools = [asdict(t) for t in detect_all_baseline_tools()]
        typer.echo(json.dumps({"tools": tools}, indent=2))

    @eval_app.command("symbols")
    def cmd_eval_symbols(
        stage: str = typer.Option("dev", "--stage", help="dev | heldout | all"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_symbols.json"), "--out"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Compare symbol extraction against Universal Ctags, tree-sitter tags, and ripgrep."""
        res = run_eval_symbols(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"stage": stage, "summary_tools": res["summary_tools"]}, indent=2))

    @eval_app.command("calls")
    def cmd_eval_calls(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_calls.json"), "--out"),
        gold: Path | None = typer.Option(None, "--gold"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Evaluate CALLS edge resolution statistics and optional human gold JSONL."""
        res = run_eval_edge_quality(
            kind="calls",
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            gold_path=gold,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"by_language": res["by_language_status"]}, indent=2))

    @eval_app.command("imports")
    def cmd_eval_imports(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_imports.json"), "--out"),
        gold: Path | None = typer.Option(None, "--gold"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Evaluate IMPORTS resolution rates and optional human gold JSONL."""
        res = run_eval_edge_quality(
            kind="imports",
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            gold_path=gold,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"by_language": res["by_language_status"]}, indent=2))

    @eval_app.command("tests")
    def cmd_eval_tests(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_tests.json"), "--out"),
        gold: Path | None = typer.Option(None, "--gold"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Evaluate static TESTS links and optional human gold JSONL."""
        res = run_eval_edge_quality(
            kind="tests",
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            gold_path=gold,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"by_language": res["by_language_status"]}, indent=2))

    @eval_app.command("complexity")
    def cmd_eval_complexity(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_complexity.json"), "--out"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Validate cyclomatic complexity against Radon (Python) and Lizard (polyglot)."""
        res = run_eval_complexity(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"summary_tools": res["summary_tools"]}, indent=2))

    @eval_app.command("efficiency")
    def cmd_eval_efficiency(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_efficiency.json"), "--out"),
        corpus_csv: Path | None = typer.Option(None, "--corpus-csv"),
        repeats: int = typer.Option(3, "--repeats", min=1),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Benchmark wall time, psutil peak RSS, and DB size against baseline tools."""
        res = run_eval_efficiency(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            corpus_stats_csv=corpus_csv,
            repeats=repeats,
            limit=limit,
            seed=seed,
        )
        typer.echo(
            json.dumps(
                {"repos_evaluated": res["repos_evaluated"], "startup_ms": res["startup_ms"]},
                indent=2,
            )
        )

    @eval_app.command("incremental")
    def cmd_eval_incremental(
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_incremental.json"), "--out"),
        commits: int = typer.Option(20, "--commits", min=2),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Benchmark incremental cache vs full re-index across dev git history and edits."""
        res = run_eval_incremental(
            manifest=manifest, repos_dir=repos_dir, out_path=out, commits=commits, seed=seed
        )
        typer.echo(
            json.dumps(
                {
                    "git_history": [
                        {k: g[k] for k in ("repo", "speedup_ratio", "all_graph_hashes_identical")}
                        for g in res["git_history_results"]
                    ],
                    "synthetic": res["synthetic_results"],
                },
                indent=2,
            )
        )

    @eval_app.command("robustness")
    def cmd_eval_robustness(
        stage: str = typer.Option("dev", "--stage"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_robustness.json"), "--out"),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Run graph degradation PageRank stability curves and partial-parse cause summary."""
        res = run_eval_robustness(
            stage=stage,
            manifest=manifest,
            repos_dir=repos_dir,
            out_path=out,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps({"curve_summary": res["curve_summary"]}, indent=2))

    @eval_app.command("pycg-micro")
    def cmd_eval_pycg_micro(
        micro_dir: Path = typer.Option(Path("tests/fixtures/pycg_micro"), "--micro-dir"),
        out: Path = typer.Option(Path("results/phase2/raw/eval_pycg_micro.json"), "--out"),
    ) -> None:
        """Run Python call-graph micro-benchmark comparison across native, naive_name, and PyCG."""
        res = run_eval_pycg_micro(micro_dir=micro_dir, out_path=out)
        typer.echo(json.dumps(res["overall"], indent=2))

    @eval_app.command("sample")
    def cmd_eval_sample(
        kind: str = typer.Option("calls", "--kind", help="calls | imports | tests"),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("results/phase2/heldout_calls_sample.jsonl"), "--out"),
        seed: int = typer.Option(20260101, "--seed"),
        per_language: int | None = typer.Option(
            None,
            "--per-language",
            help="Items per language (defaults: calls=100, imports=50, tests=30).",
        ),
        overlap: float = typer.Option(0.25, "--overlap"),
    ) -> None:
        """Draw a blind stratified annotation sample strictly from held-out repositories."""
        default_per_lang = {"calls": 100, "imports": 50, "tests": 30}.get(kind, 50)
        eff_per_lang = per_language if per_language is not None else default_per_lang
        summary = generate_blind_sample(
            manifest_path=manifest,
            repos_dir=repos_dir,
            out_jsonl=out,
            kind=kind,
            seed=seed,
            per_language=eff_per_lang,
            overlap_fraction=overlap,
        )
        typer.echo(json.dumps(summary, indent=2))

    @eval_app.command("score")
    def cmd_eval_score(
        gold: Path = typer.Option(..., "--gold", help="Annotated JSONL file path."),
        kind: str = typer.Option("calls", "--kind", help="calls | imports | tests"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        provider: str = typer.Option("native", "--provider"),
        out: Path | None = typer.Option(None, "--out"),
        seed: int = typer.Option(20260101, "--seed"),
        resamples: int = typer.Option(10000, "--resamples"),
    ) -> None:
        """Score annotated held-out JSONL against RepoLens predictions with 95% CIs & kappa."""
        rows = [
            json.loads(line)
            for line in gold.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        target_ek = {
            "calls": EdgeKind.CALLS,
            "imports": EdgeKind.IMPORTS,
            "tests": EdgeKind.TESTS,
        }[kind]
        preds: dict[str, dict[str, Any]] = {}
        import tempfile

        with tempfile.TemporaryDirectory(prefix="rl_score_") as td:
            for rname in sorted({str(r["repo"]) for r in rows}):
                rdir = repos_dir / rname
                if not rdir.is_dir():
                    continue
                res = index_codebase(
                    IndexConfig(
                        target_path=rdir,
                        out_dir=Path(td) / rname,
                        providers=(provider,),
                    )
                )
                nodes_by_id = {n.id: n for n in res.graph.nodes}
                for e in res.graph.edges:
                    if e.kind != target_ek:
                        continue
                    iid = hashlib.sha256(f"{kind}:{rname}:{e.id}".encode()).hexdigest()[:16]
                    dst_n = nodes_by_id.get(e.dst) if e.dst else None
                    preds[iid] = {
                        "status": e.status.value,
                        "dst_qname": dst_n.qualified_name if dst_n else None,
                        "candidate_qnames": [
                            nodes_by_id[c].qualified_name for c in e.candidates if c in nodes_by_id
                        ],
                    }
        scored = score_human_gold_jsonl(gold, preds, seed=seed, n_resamples=resamples)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(scored, indent=2, sort_keys=True), encoding="utf-8")
        typer.echo(json.dumps(scored, indent=2))

    @eval_app.command("run-all")
    def cmd_eval_run_all(
        stage: str = typer.Option("dev", "--stage", help="dev | final"),
        final: bool = typer.Option(False, "--final", help="Shortcut for --stage all."),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        raw_dir: Path = typer.Option(Path("results/phase2/raw"), "--raw-dir"),
        results_dir: Path = typer.Option(Path("results/phase2"), "--results-dir"),
        repeats: int = typer.Option(3, "--repeats", min=1),
        limit: int | None = typer.Option(None, "--limit"),
        seed: int = typer.Option(20260101, "--seed"),
    ) -> None:
        """Run full Phase 2 evaluation pipeline (`dev` or `--final` across all 42 repos)."""
        eff_stage = "all" if final or stage == "final" else stage
        summary = run_eval_all(
            stage=eff_stage,
            manifest=manifest,
            repos_dir=repos_dir,
            raw_dir=raw_dir,
            results_dir=results_dir,
            repeats=repeats,
            limit=limit,
            seed=seed,
        )
        typer.echo(json.dumps(summary, indent=2))

    @eval_app.command("report")
    def cmd_eval_report(
        phase: int = typer.Option(2, "--phase", help="Paper phase report: 2, 3, or 4."),
        results_dir: Path | None = typer.Option(None, "--results-dir"),
        stage: str = typer.Option("final", "--stage", help="dev | final"),
    ) -> None:
        """Regenerate paper tables, figures, MANIFEST.json, and FINDINGS.md for Phase 2, 3, or 4."""
        if phase == 4:
            from repolens.exp.guards import require_final_preconditions
            from repolens.exp.report import generate_phase4_report
            from repolens.qa.benchmark import qa_status_dashboard

            if stage.lower() == "final":
                try:
                    require_final_preconditions()
                except Exception as exc:
                    typer.echo(str(exc), err=True)
                    raise typer.Exit(code=2) from exc
            rdir = results_dir if results_dir is not None else Path("results/phase4")
            qa_st = qa_status_dashboard() if Path("bench/splits.json").is_file() else None
            res = generate_phase4_report(out_dir=rdir, stage=stage, qa_status=qa_st)
        elif phase == 3:
            rdir = results_dir if results_dir is not None else Path("results/phase3")
            res = generate_phase3_report(results_dir=rdir)
        else:
            rdir = results_dir if results_dir is not None else Path("results/phase2")
            res = generate_phase2_report(results_dir=rdir, stage=stage)
        typer.echo(json.dumps(res, indent=2))

    @eval_app.command("retrieval")
    def cmd_eval_retrieval(
        run: list[str] = typer.Option(..., "--run", help="SYSTEM=path/to/run.trec entries."),
        qrels: Path = typer.Option(..., "--qrels"),
        questions: Path = typer.Option(..., "--questions"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        setting: str = typer.Option("end_to_end", "--setting", help="end_to_end | fixed_pool"),
        out: Path = typer.Option(Path("results/phase3/raw/eval_retrieval.json"), "--out"),
        seed: int = typer.Option(20260101, "--seed"),
        resamples: int = typer.Option(10000, "--resamples"),
        final: bool = typer.Option(False, "--final"),
    ) -> None:
        """Evaluate TREC retrieval runs against human qrels with cluster-bootstrap 95% CIs."""
        run_map: dict[str, Path] = {}
        for item in run:
            if "=" not in item:
                raise typer.BadParameter(f"Expected SYSTEM=path format, got '{item}'")
            sname, rpath = item.split("=", 1)
            run_map[sname.strip()] = Path(rpath.strip())
        res = run_eval_retrieval(
            runs=run_map,
            qrels_path=qrels,
            questions_path=questions,
            splits_path=splits,
            setting=setting,
            out_path=out,
            seed=seed,
            n_resamples=resamples,
            final=final,
        )
        typer.echo(json.dumps(res, indent=2))

    @eval_app.command("retrieval-efficiency")
    def cmd_eval_retrieval_efficiency(
        bench_repos: Path = typer.Option(Path("bench/benchmark_repos.json"), "--bench-repos"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        n_queries: int = typer.Option(1000, "--n-queries"),
        out: Path = typer.Option(
            Path("results/phase3/raw/eval_retrieval_efficiency.json"), "--out"
        ),
        seed: int = typer.Option(20260301, "--seed"),
        final: bool = typer.Option(False, "--final"),
    ) -> None:
        """Run 1000-query latency & index-size efficiency benchmark across retrieval baselines."""
        res = benchmark_retrieval_efficiency(
            bench_repos_path=bench_repos,
            dbs_dir=dbs_dir,
            repos_dir=repos_dir,
            splits_path=splits,
            n_queries=n_queries,
            out_path=out,
            seed=seed,
            final=final,
        )
        typer.echo(
            json.dumps(
                {
                    "repos_measured": res["repos_measured"],
                    "summary_latencies_ms": res["summary_latencies_ms"],
                },
                indent=2,
            )
        )

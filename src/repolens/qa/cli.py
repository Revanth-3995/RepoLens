"""Typer CLI subcommands for `repolens qa ...` (Task C + Task E weak-gen)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.qa.benchmark import (
    build_annotation_pool,
    compute_benchmark_stats,
    compute_inter_rater_agreement,
    compute_statistical_power,
    freeze_benchmark,
    generate_adjudication_pack,
    generate_label_pack,
    init_question_stubs,
    merge_labels,
    qa_status_dashboard,
    validate_questions,
    verify_qrels,
)
from repolens.qa.splits import (
    freeze_ml_splits,
    select_benchmark_corpus,
    verify_splits_lock,
    verify_test_parse_quality,
)
from repolens.qa.weak import generate_weak_supervision


def register_qa_commands(qa_app: typer.Typer) -> None:
    """Attach `repolens qa ...` commands cleanly."""

    @qa_app.command("select")
    def cmd_qa_select(
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        corpus_csv: Path | None = typer.Option(
            Path("results/phase2/corpus_stats.csv"), "--corpus-csv"
        ),
        dbs_dir: Path | None = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        seed: int = typer.Option(20260301, "--seed"),
        out: Path = typer.Option(Path("bench/benchmark_repos.json"), "--out"),
    ) -> None:
        """Select 30 benchmark repositories deterministically per O1 quotas."""
        res = select_benchmark_corpus(
            manifest, corpus_stats_csv=corpus_csv, dbs_dir=dbs_dir, seed=seed, out_path=out
        )
        typer.echo(
            json.dumps(
                {
                    "selected": res["selected_count"],
                    "weak_only": res["weak_only_count"],
                    "out": str(out),
                },
                indent=2,
            )
        )

    @qa_app.command("splits")
    def cmd_qa_splits(
        benchmark_repos: Path = typer.Option(
            Path("bench/benchmark_repos.json"), "--benchmark-repos"
        ),
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        lock: Path = typer.Option(Path("corpus/manifest.lock.json"), "--lock"),
        seed: int = typer.Option(20260301, "--seed"),
        folds: int = typer.Option(5, "--folds", min=2),
        out: Path = typer.Option(Path("bench/splits.json"), "--out"),
    ) -> None:
        """Freeze O2 TEST (8 heldout) and 5-fold stratified TRAINVAL (22) + update manifest.yaml."""
        res = freeze_ml_splits(
            benchmark_repos, manifest, lock, seed=seed, n_folds=folds, out_splits_path=out
        )
        typer.echo(
            json.dumps(
                {
                    "test": res["test"],
                    "trainval_count": len(res["trainval"]),
                    "weak_only_count": len(res["weak_only"]),
                    "splits_sha256": res["splits_sha256"],
                },
                indent=2,
            )
        )

    @qa_app.command("verify-splits")
    def cmd_qa_verify_splits(
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        benchmark_repos: Path = typer.Option(
            Path("bench/benchmark_repos.json"), "--benchmark-repos"
        ),
    ) -> None:
        """Verify SHA-256 lock and parse-quality exception ledger on bench/splits.json."""
        ok = verify_splits_lock(splits)
        low_parse = (
            verify_test_parse_quality(splits, benchmark_repos)
            if benchmark_repos.is_file()
            else []
        )
        typer.echo(
            json.dumps(
                {
                    "splits": str(splits),
                    "sha256_valid": ok,
                    "unexcepted_low_parse_test_repos": low_parse,
                },
                indent=2,
            )
        )
        if not ok or low_parse:
            raise typer.Exit(code=1)

    @qa_app.command("init")
    def cmd_qa_init(
        benchmark_repos: Path = typer.Option(
            Path("bench/benchmark_repos.json"), "--benchmark-repos"
        ),
        out: Path = typer.Option(Path("bench/questions"), "--out"),
    ) -> None:
        """Initialize empty human-authorable YAML question stubs for all 30 benchmark repos."""
        res = init_question_stubs(benchmark_repos, out)
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("validate")
    def cmd_qa_validate(
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        require_nonempty: bool = typer.Option(False, "--require-nonempty"),
    ) -> None:
        """Validate schema, unique qids, and categories of question YAML files."""
        res = validate_questions(questions, require_nonempty=require_nonempty)
        typer.echo(json.dumps(res, indent=2))
        if not res["valid"]:
            raise typer.Exit(code=1)

    @qa_app.command("status")
    def cmd_qa_status(
        benchmark_repos: Path = typer.Option(
            Path("bench/benchmark_repos.json"), "--benchmark-repos"
        ),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        qrels: Path = typer.Option(Path("bench/qrels/qrels.txt"), "--qrels"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
    ) -> None:
        """Print annotation and indexing coverage dashboard across the 30 benchmark repos."""
        res = qa_status_dashboard(
            benchmark_repos_path=benchmark_repos,
            splits_path=splits,
            questions_dir=questions,
            qrels_path=qrels,
            dbs_dir=dbs_dir,
        )
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("pool")
    def cmd_qa_pool(
        questions: Path = typer.Option(..., "--questions"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        out: Path = typer.Option(Path("bench/pools"), "--out"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        top_s: int = typer.Option(10, "--top-s"),
        seed: int = typer.Option(20260301, "--seed"),
        final: bool = typer.Option(False, "--final"),
    ) -> None:
        """Generate blind shuffled annotation pool from union of B1-B5 top-S hits."""
        res = build_annotation_pool(
            questions_path=questions,
            dbs_dir=dbs_dir,
            out_dir=out,
            splits_path=splits,
            top_s=top_s,
            seed=seed,
            final=final,
        )
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("label-pack")
    def cmd_qa_label_pack(
        pool: Path = typer.Option(..., "--pool"),
        out: Path = typer.Option(..., "--out"),
    ) -> None:
        """Create offline blind HTML+JSONL annotation package."""
        res = generate_label_pack(pool_jsonl=pool, out_dir=out)
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("label-merge")
    def cmd_qa_label_merge(
        labels: list[Path] = typer.Option(..., "--labels", help="Annotated JSONL file(s)."),
        out: Path = typer.Option(Path("bench/qrels/qrels.txt"), "--out"),
        audit: Path | None = typer.Option(None, "--audit"),
    ) -> None:
        """Merge human-annotated JSONL files into canonical 4-column TREC qrels."""
        res = merge_labels(labels, out_qrels=out, audit_out=audit)
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("verify-qrels")
    def cmd_qa_verify_qrels(
        qrels: Path = typer.Option(..., "--qrels"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
    ) -> None:
        """Verify every qrel doc_id maps cleanly to an indexed Function node."""
        res = verify_qrels(qrels, dbs_dir)
        typer.echo(json.dumps(res, indent=2))
        if not res["valid"]:
            raise typer.Exit(code=1)

    @qa_app.command("agreement")
    def cmd_qa_agreement(
        rater_a: Path = typer.Option(..., "--rater-a"),
        rater_b: Path = typer.Option(..., "--rater-b"),
    ) -> None:
        """Compute Cohen's kappa, weighted kappa, and confusion matrix across two raters."""
        res = compute_inter_rater_agreement(rater_a, rater_b)
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("adjudicate")
    def cmd_qa_adjudicate(
        rater_a: Path = typer.Option(..., "--rater-a"),
        rater_b: Path = typer.Option(..., "--rater-b"),
        out: Path = typer.Option(..., "--out"),
    ) -> None:
        """Generate blind disagreement adjudication JSONL+HTML pack."""
        res = generate_adjudication_pack(rater_a, rater_b, out)
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("stats")
    def cmd_qa_stats(
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        qrels: Path = typer.Option(Path("bench/qrels/qrels.txt"), "--qrels"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
    ) -> None:
        """Show distribution stats across splits, question categories, and grades."""
        res = compute_benchmark_stats(
            questions_path=questions, qrels_path=qrels, splits_path=splits
        )
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("freeze")
    def cmd_qa_freeze(
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        qrels: Path = typer.Option(Path("bench/qrels/qrels.txt"), "--qrels"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        out: Path = typer.Option(Path("bench/BENCHMARK_LOCK.json"), "--out"),
    ) -> None:
        """Freeze validated non-empty benchmark questions, qrels, and splits SHA-256 checksums."""
        res = freeze_benchmark(
            splits_path=splits,
            questions_dir=questions,
            qrels_path=qrels,
            dbs_dir=dbs_dir,
            out_lock=out,
        )
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("power")
    def cmd_qa_power(
        sd_diff: float = typer.Option(0.14, "--sd-diff"),
        icc: float = typer.Option(0.08, "--icc"),
        queries_per_repo: int = typer.Option(8, "--queries-per-repo"),
    ) -> None:
        """Report cluster-design sample size targets across NDCG@10 MDE levels."""
        res = compute_statistical_power(
            sd_diff=sd_diff, intra_repo_corr=icc, queries_per_repo=queries_per_repo
        )
        typer.echo(json.dumps(res, indent=2))

    @qa_app.command("weak-gen")
    def cmd_qa_weak_gen(
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        out: Path = typer.Option(Path("bench/weak/weak_queries.jsonl"), "--out"),
        max_per_repo: int = typer.Option(60, "--max-per-repo"),
    ) -> None:
        """Generate weakly supervised training pairs strictly from train and weak_only repos."""
        res = generate_weak_supervision(
            splits_path=splits,
            dbs_dir=dbs_dir,
            repos_dir=repos_dir,
            out_jsonl=out,
            max_per_repo_per_kind=max_per_repo,
        )
        typer.echo(json.dumps(res, indent=2))

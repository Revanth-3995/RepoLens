"""CLI subcommands `repolens paper numbers|check` (Task F)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.paper.checker import check_paper
from repolens.paper.generator import generate_paper_numbers


def register_paper_commands(paper_app: typer.Typer) -> None:
    """Attach `repolens paper numbers|check` commands."""

    @paper_app.command("numbers")
    def cmd_numbers(
        paper_dir: Path = typer.Option(Path("paper"), "--paper-dir"),
        results_dir: Path = typer.Option(Path("results"), "--results-dir"),
        bench_dir: Path = typer.Option(Path("bench"), "--bench-dir"),
    ) -> None:
        """Generate paper/generated/numbers.tex, claims_register.csv, and vector figures."""
        res = generate_paper_numbers(
            paper_dir=paper_dir,
            results_dir=results_dir,
            bench_dir=bench_dir,
        )
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

    @paper_app.command("check")
    def cmd_check(
        paper_dir: Path = typer.Option(Path("paper"), "--paper-dir"),
    ) -> None:
        """Audit LaTeX paper macros, inputs, citations, forbidden words, numeric literals, and claim hashes."""
        res = check_paper(paper_dir=paper_dir)
        typer.echo(json.dumps(res, indent=2, sort_keys=True))
        if not res["ok"]:
            raise typer.Exit(code=1)

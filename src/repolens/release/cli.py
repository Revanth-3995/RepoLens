"""CLI subcommands for `repolens release` (Task G)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.release.builder import build_release_bundle, capture_requirements_export


def register_release_commands(release_app: typer.Typer) -> None:
    """Attach `repolens release build|export-env` subcommands."""

    @release_app.command("export-env")
    def cmd_export_env(
        out: Path = typer.Option(Path("requirements-export.txt"), "--out"),
    ) -> None:
        """Write deterministically sorted pinned packages to `requirements-export.txt`."""
        p = capture_requirements_export(out)
        typer.echo(json.dumps({"requirements_export": str(p)}, indent=2))

    @release_app.command("build")
    def cmd_build(
        out_dir: Path = typer.Option(Path("dist/repolens_release"), "--out-dir"),
        draft: bool = typer.Option(
            False, "--draft", help="Allow draft release when FINAL preconditions are pending."
        ),
    ) -> None:
        """Build O22-clean reproducibility release bundle, DATASHEET.md, and SHA256SUMS.txt."""
        try:
            res = build_release_bundle(out_dir=out_dir, draft=draft)
        except PermissionError as exc:
            typer.echo(f"[REFUSED] {exc}", err=True)
            raise typer.Exit(code=1) from exc
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

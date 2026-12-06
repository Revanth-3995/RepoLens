"""Typer CLI subcommands for `repolens audit` (E8 evidence validity pipeline)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.audit.pack import build_e8_audit_pack
from repolens.audit.sample import sample_e8_bundles
from repolens.audit.score import score_e8_audit


def register_audit_commands(audit_app: typer.Typer) -> None:
    """Attach `repolens audit sample|pack|score` subcommands."""

    @audit_app.command("sample")
    def cmd_sample(
        questions: Path = typer.Option(..., "--questions"),
        run: Path | None = typer.Option(None, "--run"),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        out: Path = typer.Option(Path("bench/audit/sample.jsonl"), "--out"),
        system: str = typer.Option("B7", "--system"),
        edge_view: str = typer.Option("native", "--edge-view"),
        n: int = typer.Option(150, "--n"),
        seed: int = typer.Option(20260401, "--seed"),
        top: int = typer.Option(3, "--top"),
    ) -> None:
        res = sample_e8_bundles(
            run_path=run,
            questions_path=questions,
            dbs_dir=dbs,
            splits_path=splits,
            out_path=out,
            system=system,
            edge_view=edge_view,
            n=n,
            seed=seed,
            top=top,
        )
        typer.echo(json.dumps(res, indent=2))

    @audit_app.command("pack")
    def cmd_pack(
        sample: Path = typer.Option(Path("bench/audit/sample.jsonl"), "--sample"),
        auditor: str = typer.Option(..., "--auditor"),
        primary_auditor: str | None = typer.Option(None, "--primary-auditor"),
        overlap: float = typer.Option(0.25, "--overlap"),
        out_dir: Path = typer.Option(Path("bench/audit/packs"), "--out-dir"),
        seed: int = typer.Option(20260401, "--seed"),
    ) -> None:
        res = build_e8_audit_pack(
            sample_path=sample,
            auditor=auditor,
            primary_auditor=primary_auditor,
            overlap=overlap,
            out_dir=out_dir,
            seed=seed,
        )
        typer.echo(json.dumps(res, indent=2))

    @audit_app.command("score")
    def cmd_score(
        judgments: list[Path] = typer.Option(..., "--judgments"),
        sample: Path | None = typer.Option(None, "--sample"),
        phase2_gold: Path | None = typer.Option(None, "--phase2-gold"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        res = score_e8_audit(
            judgments,
            sample_path=sample,
            phase2_gold_scores_path=phase2_gold,
        )
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

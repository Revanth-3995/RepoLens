"""Typer CLI subcommands for `repolens evidence` (Task A6)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.evidence.builder import build_evidence_bundle, load_evidence_schema
from repolens.evidence.render import render_bundle_markdown, render_bundle_text
from repolens.evidence.stats import compute_evidence_stats_for_run
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def register_evidence_commands(evidence_app: typer.Typer) -> None:
    """Attach `repolens evidence bundle|stats|schema|render` subcommands."""

    @evidence_app.command("schema")
    def cmd_schema() -> None:
        typer.echo(json.dumps(load_evidence_schema(), indent=2))

    @evidence_app.command("bundle")
    def cmd_bundle(
        db: Path = typer.Option(..., "--db"),
        query: str = typer.Option(..., "--query"),
        doc_id: str | None = typer.Option(None, "--doc-id"),
        system: str = typer.Option("B2", "--system"),
        edge_view: str = typer.Option("native", "--edge-view"),
        fmt: str = typer.Option("json", "--format", help="json | md | txt"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        db_file = db / "repolens.db" if db.is_dir() else db
        with SQLiteStore(db_file) as store:
            graph = load_graph_for_edge_view(store, edge_view=edge_view)
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_file.parent / "retrieval_cache")
        adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
        target_id = doc_id
        score = 1.0
        rank = 1
        if target_id is None:
            hits, _ = run_system_query(system, idx, adj, "q0", query, top_k=1)
            if not hits:
                raise typer.BadParameter("Query produced zero hits for this repository.")
            target_id = hits[0].doc_id
            score = hits[0].score
        b = build_evidence_bundle(
            graph,
            idx,
            query_id="q0",
            query_text=query,
            system=system,
            edge_view=edge_view,
            target_doc_id=target_id,
            rank=rank,
            score=score,
        )
        if fmt == "md":
            txt = render_bundle_markdown(b)
        elif fmt == "txt":
            txt = render_bundle_text(b)
        else:
            txt = json.dumps(b, indent=2, sort_keys=True) + "\n"
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(txt, encoding="utf-8")
        typer.echo(txt, nl=False)

    @evidence_app.command("render")
    def cmd_render(
        bundle_json: Path = typer.Argument(...),
        fmt: str = typer.Option("md", "--format", help="md | txt"),
    ) -> None:
        bundle = json.loads(bundle_json.read_text(encoding="utf-8"))
        txt = render_bundle_text(bundle) if fmt == "txt" else render_bundle_markdown(bundle)
        typer.echo(txt, nl=False)

    @evidence_app.command("stats")
    def cmd_stats(
        questions: Path = typer.Option(..., "--questions"),
        dbs: Path = typer.Option(Path("bench/dbs"), "--dbs"),
        run: Path | None = typer.Option(None, "--run"),
        system: str = typer.Option("B2", "--system"),
        edge_view: str = typer.Option("native", "--edge-view"),
        top_k: int = typer.Option(3, "--top-k"),
        limit: int | None = typer.Option(None, "--limit"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        res = compute_evidence_stats_for_run(
            run_path=run,
            questions_path=questions,
            dbs_dir=dbs,
            system=system,
            edge_view=edge_view,
            top_k=top_k,
            limit_queries=limit,
        )
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

"""Typer CLI command for `repolens explain` (Task C multi-level comprehension cards)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.comprehend.cards import (
    build_file_card,
    build_function_card,
    build_line_card,
    build_module_card,
    build_project_card,
)
from repolens.comprehend.render import render_card_markdown
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def register_explain_command(app: typer.Typer) -> None:
    """Attach `repolens explain` command onto the root Typer app."""

    @app.command("explain")
    def cmd_explain(
        db: Path = typer.Argument(..., help="Path to repolens.db or output directory."),
        level: str = typer.Option(
            "project",
            "--level",
            help="Card level: line | function | file | module | project.",
        ),
        target: str = typer.Option(
            ".",
            "--target",
            help="Target identifier: file:line, symbol/node_id, file path, or directory.",
        ),
        edge_view: str = typer.Option("native", "--edge-view"),
        fmt: str = typer.Option("md", "--format", help="md | json"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        """Explain code deterministically at line, function, file, module, or project level."""
        db_file = db / "repolens.db" if db.is_dir() else db
        with SQLiteStore(db_file) as store:
            graph = load_graph_for_edge_view(store, edge_view=edge_view)

        lvl = level.strip().lower()
        if lvl == "line":
            card = build_line_card(graph, target=target)
        elif lvl == "function":
            card = build_function_card(graph, target=target)
        elif lvl == "file":
            card = build_file_card(graph, target=target)
        elif lvl == "module":
            card = build_module_card(graph, target=target)
        elif lvl == "project":
            card = build_project_card(graph)
        else:
            raise typer.BadParameter(
                f"Unknown level '{level}'. Expected line | function | file | module | project."
            )

        txt = (
            json.dumps(card, indent=2, sort_keys=True) + "\n"
            if fmt.strip().lower() == "json"
            else render_card_markdown(card)
        )
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(txt, encoding="utf-8")
        typer.echo(txt, nl=False)

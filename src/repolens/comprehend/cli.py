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
            help="Card level: line | function | class | file | module | project.",
        ),
        target: str = typer.Option(
            ".",
            "--target",
            help="Target identifier: file:line, symbol/node_id, file path, or directory.",
        ),
        lines: str | None = typer.Option(
            None,
            "--lines",
            help="Optional 1-based line range START:END for --level line.",
        ),
        lesson: bool = typer.Option(
            False,
            "--lesson",
            help="Emit Phase 7 Learning lesson payload instead of basic comprehension card.",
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
        if lvl == "class":
            from repolens.learn.explain_function import build_class_lesson

            card = build_class_lesson(graph, target=target)
        elif lesson and lvl in ("line", "function", "file", "module"):
            if lvl == "line":
                from repolens.learn.explain_line import explain_lines

                f_part = target.split(":", 1)[0]
                frec = next((f for f in graph.files if f.repo_rel_path == f_part), None)
                s_ln, e_ln = 1, 1
                if lines and ":" in lines:
                    a, b = lines.split(":", 1)
                    s_ln, e_ln = int(a), int(b)
                elif ":" in target:
                    s_ln = int(target.split(":", 1)[1])
                    e_ln = s_ln
                base = Path(graph.snapshot.root_path) if graph.snapshot.root_path else None
                src_txt = ""
                if frec and base:
                    fp = base if graph.snapshot.input_kind == "single_file" else base / frec.repo_rel_path
                    if fp.is_file():
                        src_txt = fp.read_text(encoding="utf-8", errors="replace")
                card = explain_lines(
                    graph,
                    language=frec.language if frec else "text",
                    rel_path=f_part,
                    source_text=src_txt,
                    start_line=s_ln,
                    end_line=e_ln,
                    file_record=frec,
                )
            elif lvl == "function":
                from repolens.learn.explain_function import build_function_lesson

                card = build_function_lesson(graph, target=target)
            elif lvl == "file":
                from repolens.learn.explain_file import build_file_lesson

                card = build_file_lesson(graph, target=target)
            else:
                from repolens.learn.explain_file import build_module_lesson

                card = build_module_lesson(graph, target=target)
        elif lvl == "line":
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
                f"Unknown level '{level}'. Expected line | function | class | file | module | project."
            )

        txt = (
            json.dumps(card, indent=2, sort_keys=True) + "\n"
            if (fmt.strip().lower() == "json" or lesson or lvl == "class")
            else render_card_markdown(card)
        )
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(txt, encoding="utf-8")
        typer.echo(txt, nl=False)

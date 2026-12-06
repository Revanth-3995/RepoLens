"""CLI commands `repolens ui` and `repolens demo` (Task D)."""

from __future__ import annotations

import threading
import webbrowser
from pathlib import Path

import typer

from repolens.ui.server import create_ui_app

_DEMO_REPO_DIR = Path(__file__).resolve().parent.parent / "demo_repo"


def _launch_server(
    *,
    target: Path,
    out_dir: Path | None,
    host: str,
    port: int,
    no_browser: bool,
) -> None:
    if host not in ("127.0.0.1", "localhost", "::1"):
        typer.echo(
            f"WARNING: Binding to non-loopback host '{host}' exposes local code inspection on your network!",
            err=True,
        )
    if target.is_file() and target.suffix == ".db":
        db_file = target
        src_path = None
        effective_out = target.parent
    elif (target / "repolens.db").is_file():
        db_file = target / "repolens.db"
        src_path = None
        effective_out = target
    elif (target / ".repolens" / "repolens.db").is_file():
        db_file = target / ".repolens" / "repolens.db"
        src_path = target
        effective_out = target / ".repolens"
    else:
        effective_out = out_dir or (target / ".repolens")
        db_file = effective_out / "repolens.db"
        src_path = target

    app = create_ui_app(
        db_path=db_file,
        source_path=src_path,
        out_dir=effective_out,
        background_index=False,
    )
    url = f"http://{host}:{port}/"
    typer.echo(f"RepoLens Explorer offline UI ready at {url} (Ctrl+C to stop)")
    if not no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()

    import uvicorn

    uvicorn.run(app, host=host, port=port, log_level="warning")


def register_ui_commands(app: typer.Typer) -> None:
    """Attach `repolens ui` and `repolens demo` onto the root Typer app."""

    @app.command("ui")
    def cmd_ui(
        target: Path = typer.Argument(
            ..., help="Path to repolens.db, output dir, or source folder to index & browse."
        ),
        out_dir: Path | None = typer.Option(
            None, "--out-dir", help="Where to write DB if indexing."
        ),
        host: str = typer.Option(
            "127.0.0.1", "--host", help="Bind host (default loopback 127.0.0.1)."
        ),
        port: int = typer.Option(8765, "--port", help="TCP port for local server."),
        no_browser: bool = typer.Option(False, "--no-browser", help="Do not auto-open browser."),
    ) -> None:
        """Start the local offline RepoLens Explorer UI."""
        _launch_server(
            target=target,
            out_dir=out_dir,
            host=host,
            port=port,
            no_browser=no_browser,
        )

    @app.command("demo")
    def cmd_demo(
        host: str = typer.Option("127.0.0.1", "--host"),
        port: int = typer.Option(8765, "--port"),
        no_browser: bool = typer.Option(False, "--no-browser"),
        out_dir: Path = typer.Option(Path(".repolens_demo"), "--out-dir"),
    ) -> None:
        """Index the bundled tiny multi-language demo repository and open the UI."""
        _launch_server(
            target=_DEMO_REPO_DIR,
            out_dir=out_dir,
            host=host,
            port=port,
            no_browser=no_browser,
        )

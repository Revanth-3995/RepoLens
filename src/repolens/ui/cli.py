"""CLI commands `repolens ui`, `repolens demo`, and `repolens projects` (Phase 6)."""

from __future__ import annotations

import json
import secrets
import socket
import threading
import webbrowser
from pathlib import Path

import typer

from repolens.ui.storage import ProjectStore

_DEMO_REPO_DIR = Path(__file__).resolve().parent.parent / "demo_repo"


def _pick_free_port(host: str, preferred_port: int) -> int:
    """Return `preferred_port` if bindable, else allocate an OS-assigned free port."""
    bind_host = "127.0.0.1" if host in ("0.0.0.0", "::", "") else host
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((bind_host, preferred_port))
            return preferred_port
        except OSError:
            pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s2:
        s2.bind((bind_host, 0))
        return int(s2.getsockname()[1])


def _is_loopback(host: str) -> bool:
    return host.strip().lower() in ("127.0.0.1", "localhost", "::1")


def _resolve_target_paths(
    target: Path | None,
    *,
    out_dir: Path | None,
) -> tuple[Path | None, Path | None, Path | None]:
    if target is None:
        return None, None, out_dir
    if target.is_file() and target.suffix == ".db":
        return target, None, out_dir or target.parent
    if (target / "repolens.db").is_file():
        return target / "repolens.db", None, out_dir or target
    if (target / ".repolens" / "repolens.db").is_file():
        return target / ".repolens" / "repolens.db", target, out_dir or (target / ".repolens")
    eff_out = out_dir or (target / ".repolens")
    return eff_out / "repolens.db", target, eff_out


def launch_ui_server(
    *,
    target: Path | None = None,
    db_opt: Path | None = None,
    out_dir: Path | None = None,
    data_dir: Path | None = None,
    host: str = "127.0.0.1",
    port: int = 8765,
    allow_remote: bool = False,
    offline: bool = False,
    no_browser: bool = False,
    model_path: Path | None = None,
    ollama_url: str | None = None,
    ollama_model: str | None = None,
) -> None:
    """Validate bind policy, build FastAPI app, and run uvicorn."""
    if not _is_loopback(host) and not allow_remote:
        typer.echo(
            f"Refusing to bind non-loopback host '{host}' without --allow-remote.",
            err=True,
        )
        raise typer.Exit(code=2)

    remote_token: str | None = None
    if not _is_loopback(host) and allow_remote:
        remote_token = secrets.token_urlsafe(18)
        typer.echo(
            f"WARNING: Binding to non-loopback host '{host}' exposes local code inspection on your network!",
            err=True,
        )

    eff_target = target
    if db_opt is not None:
        db_file: Path | None = db_opt
        src_path: Path | None = eff_target
        eff_out: Path | None = out_dir or db_opt.parent
    else:
        db_file, src_path, eff_out = _resolve_target_paths(eff_target, out_dir=out_dir)

    actual_port = _pick_free_port(host, port)
    from repolens.ui.server import create_ui_app

    app = create_ui_app(
        db_path=db_file,
        source_path=src_path,
        out_dir=eff_out,
        data_dir=data_dir,
        offline=(True if offline else None),
        bound_host=host,
        allow_remote=allow_remote,
        remote_access_token=remote_token,
        ranker_model_path=model_path,
        ollama_url=ollama_url,
        ollama_model=ollama_model,
    )
    url = f"http://{host}:{actual_port}/"
    start_path = "app" if (eff_target is not None or db_opt is not None) else ""
    if remote_token:
        typer.echo(f"Access token required for remote clients: {url}{start_path}?token={remote_token}")
        open_url = f"{url}{start_path}?token={remote_token}"
    else:
        open_url = f"{url}{start_path}"
    typer.echo(f"RepoLens UI ready at {url} (Studio at {url}app) (Ctrl+C to stop)")
    if not no_browser:
        threading.Timer(0.8, lambda: webbrowser.open(open_url)).start()

    import uvicorn

    uvicorn.run(app, host=host, port=actual_port, log_level="warning")


def register_ui_commands(app: typer.Typer) -> None:
    """Attach `repolens ui`, `repolens demo`, and `repolens projects` onto the CLI app."""
    projects_app = typer.Typer(name="projects", help="Manage locally stored RepoLens UI projects.")
    app.add_typer(projects_app, name="projects")

    @app.command("ui")
    def cmd_ui(
        target: Path | None = typer.Argument(
            None,
            help="Optional repo/folder/file/repolens.db path. Omit to open the Landing start page.",
        ),
        path: Path | None = typer.Option(
            None, "--path", help="Optional local folder or single file to open directly."
        ),
        db: Path | None = typer.Option(
            None, "--db", help="Optional pre-indexed repolens.db to open directly."
        ),
        out_dir: Path | None = typer.Option(
            None, "--out-dir", help="Where to write DB when indexing an explicit target."
        ),
        data_dir: Path | None = typer.Option(
            None, "--data-dir", help="Override user data directory (default OS app-data dir)."
        ),
        host: str = typer.Option(
            "127.0.0.1", "--host", help="Bind host (default loopback 127.0.0.1)."
        ),
        port: int = typer.Option(8765, "--port", help="Preferred TCP port (falls back if busy)."),
        allow_remote: bool = typer.Option(
            False,
            "--allow-remote",
            help="Required to bind to a non-loopback host; enforces a per-run access token.",
        ),
        offline: bool = typer.Option(
            False, "--offline", help="Disable optional GitHub intake card and endpoints."
        ),
        no_browser: bool = typer.Option(False, "--no-browser", help="Do not auto-open browser."),
        model: Path | None = typer.Option(
            None, "--model", help="Optional trained ranker JSON artifact for B7 concept ranking."
        ),
        ollama_url: str | None = typer.Option(
            None,
            "--ollama-url",
            help="Optional local Ollama URL (e.g. http://127.0.0.1:11434) for opt-in draft synthesis.",
        ),
        ollama_model: str | None = typer.Option(
            None,
            "--ollama-model",
            help="Optional local Ollama model name (disabled by default; ignored in --offline mode).",
        ),
    ) -> None:
        """Start the RepoLens product UI (landing page by default, or direct workspace)."""
        launch_ui_server(
            target=path or target,
            db_opt=db,
            out_dir=out_dir,
            data_dir=data_dir,
            host=host,
            port=port,
            allow_remote=allow_remote,
            offline=offline,
            no_browser=no_browser,
            model_path=model,
            ollama_url=ollama_url,
            ollama_model=ollama_model,
        )

    @app.command("demo")
    def cmd_demo(
        host: str = typer.Option("127.0.0.1", "--host"),
        port: int = typer.Option(8765, "--port"),
        no_browser: bool = typer.Option(False, "--no-browser"),
        offline: bool = typer.Option(False, "--offline"),
        out_dir: Path = typer.Option(Path(".repolens_demo"), "--out-dir"),
        data_dir: Path | None = typer.Option(None, "--data-dir"),
    ) -> None:
        """Index the bundled tiny multi-language demo repository and open the UI."""
        launch_ui_server(
            target=_DEMO_REPO_DIR,
            out_dir=out_dir,
            data_dir=data_dir,
            host=host,
            port=port,
            offline=offline,
            no_browser=no_browser,
        )

    @projects_app.command("list")
    def cmd_projects_list(
        data_dir: Path | None = typer.Option(None, "--data-dir", help="Data directory override."),
    ) -> None:
        """List stored RepoLens UI projects and total disk footprint."""
        store = ProjectStore(data_dir)
        items = store.list_projects()
        typer.echo(
            json.dumps(
                {
                    "data_dir": str(store.data_dir),
                    "total_disk_bytes": sum(int(p.get("disk_bytes", 0)) for p in items),
                    "projects": items,
                },
                indent=2,
            )
        )

    @projects_app.command("delete")
    def cmd_projects_delete(
        project_id: str = typer.Argument(..., help="Project ID to delete."),
        data_dir: Path | None = typer.Option(None, "--data-dir", help="Data directory override."),
    ) -> None:
        """Delete one managed project DB and copied workspace (never deletes local folders)."""
        store = ProjectStore(data_dir)
        ok = store.delete_project(project_id)
        if not ok:
            typer.echo(f"Project not found: {project_id}", err=True)
            raise typer.Exit(code=1)
        typer.echo(f"Deleted project '{project_id}'.")

    @projects_app.command("clear")
    def cmd_projects_clear(
        data_dir: Path | None = typer.Option(None, "--data-dir", help="Data directory override."),
    ) -> None:
        """Delete all managed projects stored in RepoLens UI data directory."""
        store = ProjectStore(data_dir)
        removed = store.clear_all()
        typer.echo(f"Cleared {removed} project(s) from {store.data_dir}.")

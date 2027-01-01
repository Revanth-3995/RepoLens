"""Task E: Phase 7 CLI commands (improve, architecture, path, quiz, interview, design, learn, content)."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from repolens.learn.architecture import (
    build_diagram,
    build_guided_learning_path,
    detect_technology_profile,
    infer_layers,
    trace_request_flows,
)
from repolens.learn.audit import (
    build_learn_report,
    export_audit_pack_html,
    sample_explanations,
    sample_findings,
    score_audit_judgments,
)
from repolens.learn.content import get_content_stats, verify_content_packs
from repolens.learn.design import (
    build_scale_it_drills,
    detect_building_blocks,
    map_design_prompts,
)
from repolens.learn.interview import (
    build_mock_session,
    build_walkthrough,
    select_project_questions,
)
from repolens.learn.quiz import build_quiz_session
from repolens.learn.rules import (
    analyze_findings,
    format_findings_json,
    format_findings_markdown,
    format_findings_sarif,
)
from repolens.learn.store import LearnStore
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def _load_graph(db: Path, edge_view: str = "native"):
    db_file = db / "repolens.db" if db.is_dir() else db
    with SQLiteStore(db_file) as st:
        return load_graph_for_edge_view(st, edge_view=edge_view)


def register_learn_commands(app: typer.Typer) -> None:
    """Attach all Phase 7 Learning Workspace CLI commands onto `app`."""
    learn_app = typer.Typer(name="learn", help="Learning progress, audits, and reporting.")
    learn_audit_app = typer.Typer(name="audit", help="Explanation & rule precision audit tooling.")
    content_app = typer.Typer(name="content", help="Curated learning content pack verification.")
    learn_app.add_typer(learn_audit_app, name="audit")
    app.add_typer(learn_app, name="learn")
    app.add_typer(content_app, name="content")

    @app.command("improve")
    def cmd_improve(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        fmt: str = typer.Option("json", "--format", help="json | md | sarif"),
        category: str | None = typer.Option(None, "--category"),
        severity: str | None = typer.Option(None, "--severity"),
        include_suppressed: bool = typer.Option(False, "--include-suppressed"),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        """Run deterministic Improve rules & pre-interview checklist."""
        g = _load_graph(db)
        cats = {c.strip() for c in category.split(",")} if category else None
        sevs = {s.strip() for s in severity.split(",")} if severity else None
        rep = analyze_findings(g, include_suppressed=include_suppressed, categories=cats, severities=sevs)
        f = fmt.strip().lower()
        if f == "sarif":
            txt = format_findings_sarif(rep)
        elif f in ("md", "markdown"):
            txt = format_findings_markdown(rep)
        else:
            txt = format_findings_json(rep)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(txt, encoding="utf-8")
        typer.echo(txt)

    @app.command("architecture")
    def cmd_architecture(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        diagram: str | None = typer.Option(None, "--diagram", help="layers | flow | classes | cycles | er"),
        fmt: str = typer.Option("json", "--format", help="json | mermaid | svg"),
    ) -> None:
        """Inspect technology profile, layers, request flows, or architecture diagrams."""
        g = _load_graph(db)
        if diagram:
            res = build_diagram(g, kind=diagram)
            if fmt.strip().lower() == "mermaid":
                typer.echo(res["mermaid"])
            elif fmt.strip().lower() == "svg":
                typer.echo(res["svg"])
            else:
                typer.echo(json.dumps(res, indent=2, sort_keys=True))
            return
        payload = {
            "technology_profile": detect_technology_profile(g),
            "layers": infer_layers(g),
            "request_flows": trace_request_flows(g),
        }
        typer.echo(json.dumps(payload, indent=2, sort_keys=True))

    @app.command("path")
    def cmd_path(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
    ) -> None:
        """Build a deterministic Guided Learning Path for the repository."""
        g = _load_graph(db)
        typer.echo(json.dumps(build_guided_learning_path(g), indent=2, sort_keys=True))

    @app.command("quiz")
    def cmd_quiz(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        n: int = typer.Option(5, "--n"),
        mode: str = typer.Option("adaptive", "--mode"),
        seed: int = typer.Option(42, "--seed"),
    ) -> None:
        """Generate a deterministic predict-then-reveal quiz session."""
        g = _load_graph(db)
        typer.echo(json.dumps(build_quiz_session(g, n=n, mode=mode, seed=seed), indent=2, sort_keys=True))

    @app.command("interview")
    def cmd_interview(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        walkthrough: int | None = typer.Option(None, "--walkthrough", help="2 or 5 minutes"),
        role: str = typer.Option("backend", "--role"),
        level: str = typer.Option("entry", "--level"),
        mock: bool = typer.Option(False, "--mock"),
        count: int = typer.Option(8, "--count"),
        seed: int = typer.Option(42, "--seed"),
    ) -> None:
        """Build interview walkthroughs, premise-checked questions, or mock sessions."""
        g = _load_graph(db)
        if walkthrough is not None:
            typer.echo(json.dumps(build_walkthrough(g, minutes=walkthrough), indent=2, sort_keys=True))
        elif mock:
            typer.echo(json.dumps(build_mock_session(g, role=role, level=level, count=count, seed=seed), indent=2, sort_keys=True))
        else:
            typer.echo(json.dumps(select_project_questions(g, role=role, level=level, count=count), indent=2, sort_keys=True))

    @app.command("design")
    def cmd_design(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
    ) -> None:
        """Detect system-design building blocks, Scale-it drills, and classic prompts."""
        g = _load_graph(db)
        payload = {
            "building_blocks": detect_building_blocks(g),
            "scale_drills": build_scale_it_drills(g),
            "classic_prompts": map_design_prompts(g),
        }
        typer.echo(json.dumps(payload, indent=2, sort_keys=True))

    @learn_app.command("export-progress")
    def cmd_export_progress(
        learn_db: Path = typer.Argument(..., help="Path to learn.db"),
        out: Path = typer.Option(..., "--out"),
    ) -> None:
        with LearnStore(learn_db) as ls:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(ls.export_progress_json(), encoding="utf-8")
        typer.echo(str(out))

    @learn_app.command("import-progress")
    def cmd_import_progress(
        learn_db: Path = typer.Argument(..., help="Path to learn.db"),
        inp: Path = typer.Option(..., "--in"),
    ) -> None:
        with LearnStore(learn_db) as ls:
            summary = ls.import_progress_json(inp.read_text(encoding="utf-8"))
        typer.echo(json.dumps(summary, indent=2, sort_keys=True))

    @learn_app.command("reset")
    def cmd_reset_progress(
        learn_db: Path = typer.Argument(..., help="Path to learn.db"),
    ) -> None:
        with LearnStore(learn_db) as ls:
            ls.reset_progress()
        typer.echo("reset ok")

    @learn_app.command("report")
    def cmd_learn_report(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        out: Path | None = typer.Option(None, "--out"),
    ) -> None:
        g = _load_graph(db)
        rep = build_learn_report(g)
        txt = json.dumps(rep, indent=2, sort_keys=True)
        if out is not None:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(txt, encoding="utf-8")
        typer.echo(txt)

    @learn_audit_app.command("sample")
    def cmd_audit_sample(
        db: Path = typer.Argument(..., help="Path to repolens.db or output dir."),
        kind: str = typer.Option("explanations", "--kind", help="explanations | findings"),
        n: int = typer.Option(30, "--n"),
        seed: int = typer.Option(20260701, "--seed"),
        out: Path = typer.Option(..., "--out"),
    ) -> None:
        g = _load_graph(db)
        items = sample_findings(g, n=n, seed=seed) if kind == "findings" else sample_explanations(g, n=n, seed=seed)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(json.dumps(it, sort_keys=True) for it in items) + "\n", encoding="utf-8")
        typer.echo(f"Wrote {len(items)} items to {out}")

    @learn_audit_app.command("pack")
    def cmd_audit_pack(
        sample: Path = typer.Argument(..., help="Sample JSONL path."),
        kind: str = typer.Option("explanations", "--kind"),
        out: Path = typer.Option(..., "--out"),
    ) -> None:
        items = [json.loads(ln) for ln in sample.read_text(encoding="utf-8").splitlines() if ln.strip()]
        html_txt = export_audit_pack_html(items, kind=kind, title=f"RepoLens {kind} audit")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_txt, encoding="utf-8")
        typer.echo(str(out))

    @learn_audit_app.command("score")
    def cmd_audit_score(
        judgments: Path = typer.Argument(..., help="Judgments JSONL path."),
    ) -> None:
        typer.echo(json.dumps(score_audit_judgments(judgments), indent=2, sort_keys=True))

    @content_app.command("verify")
    def cmd_content_verify() -> None:
        """Validate all curated Learning Workspace content packs."""
        res = verify_content_packs()
        typer.echo(json.dumps({"ok": res["ok"], "content_hash": res["content_hash"], "counts": res["counts"], "errors": res["errors"]}, indent=2, sort_keys=True))
        if not res["ok"]:
            raise typer.Exit(code=1)

    @content_app.command("stats")
    def cmd_content_stats() -> None:
        """Show counts and draft-review breakdown of Learning content packs."""
        typer.echo(json.dumps(get_content_stats(), indent=2, sort_keys=True))

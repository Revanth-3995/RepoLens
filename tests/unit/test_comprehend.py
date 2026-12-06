"""Unit tests for Task C: multi-level comprehension cards across all 7 languages."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from repolens.cli import app
from repolens.comprehend.cards import (
    build_file_card,
    build_function_card,
    build_line_card,
    build_module_card,
    build_project_card,
)
from repolens.comprehend.render import render_card_markdown
from repolens.config import IndexConfig
from repolens.graph.enums import NodeKind
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view

SEVEN_LANGS = ("python", "javascript", "typescript", "java", "go", "c", "cpp")


@pytest.mark.parametrize("lang", SEVEN_LANGS)
def test_five_card_levels_across_seven_languages(tmp_path: Path, lang: str) -> None:
    fix = Path("tests/fixtures") / lang
    out_db = tmp_path / lang / "db"
    index_codebase(IndexConfig(target_path=fix, out_dir=out_db, providers=("native",)))
    with SQLiteStore(out_db / "repolens.db") as store:
        graph = load_graph_for_edge_view(store, edge_view="native")

    assert len(graph.files) >= 1
    fns = [n for n in graph.nodes if n.kind == NodeKind.FUNCTION]
    assert len(fns) >= 1

    # 1. Project card
    proj = build_project_card(graph)
    assert proj["level"] == "project"
    assert lang in proj["languages"]
    assert all(f["label"] in ("EXTRACTED_FACT", "STATIC_INFERENCE") for f in proj["facts"])
    assert "Top-10 hubs" in render_card_markdown(proj) or proj["files_total"] >= 1

    # 2. Module card ('.' root covers fixture files cleanly)
    mod = build_module_card(graph, target=".")
    assert mod["level"] == "module"
    assert mod["file_count"] == len(graph.files)
    assert render_card_markdown(mod).startswith("## Module Card:")

    # 3. File card
    f0 = sorted(graph.files, key=lambda x: x.repo_rel_path)[0]
    fcard = build_file_card(graph, target=f0.repo_rel_path)
    assert fcard["level"] == "file"
    assert fcard["repo_rel_path"] == f0.repo_rel_path
    assert "Provenance Statements" in render_card_markdown(fcard)

    # 4. Function card
    fn0 = fns[0]
    fncard = build_function_card(graph, target=fn0.id)
    assert fncard["level"] == "function"
    assert fncard["qualified_name"] == fn0.qualified_name
    assert fncard["docstring"] != ""
    md_fn = render_card_markdown(fncard)
    assert "## Function Card:" in md_fn
    assert "[EXTRACTED_FACT]" in md_fn

    # 5. Line card
    fn_file = next(f for f in graph.files if f.id == fn0.file_id)
    lcard = build_line_card(graph, target=f"{fn_file.repo_rel_path}:{fn0.start_line}")
    assert lcard["level"] == "line"
    assert lcard["line"] == fn0.start_line
    assert len(lcard["enclosing_symbols"]) >= 1
    assert "[EXTRACTED_FACT]" in render_card_markdown(lcard)


def test_module_card_detects_scc_cycle_and_cli_explain(tmp_path: Path) -> None:
    repo = tmp_path / "cyc_repo"
    pkg = repo / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "a.py").write_text(
        "from pkg.b import fb\n\ndef fa():\n    return fb()\n", encoding="utf-8"
    )
    (pkg / "b.py").write_text(
        "from pkg.a import fa\n\ndef fb():\n    return fa()\n", encoding="utf-8"
    )

    out_db = tmp_path / "db"
    index_codebase(IndexConfig(target_path=repo, out_dir=out_db, providers=("native",)))
    with SQLiteStore(out_db / "repolens.db") as store:
        graph = load_graph_for_edge_view(store, edge_view="native")

    mcard = build_module_card(graph, target="pkg")
    assert any(len(c) >= 2 for c in mcard["file_sccs"])

    runner = CliRunner()
    res = runner.invoke(
        app,
        ["explain", str(out_db), "--level", "function", "--target", "fa", "--format", "json"],
    )
    assert res.exit_code == 0
    payload = json.loads(res.stdout)
    assert payload["level"] == "function"
    assert payload["docstring"] == "No docstring present"
    assert any(f["label"] == "EXTRACTED_FACT" for f in payload["facts"])

    res_proj = runner.invoke(app, ["explain", str(out_db), "--level", "project", "--format", "md"])
    assert res_proj.exit_code == 0
    assert "## Project Card:" in res_proj.stdout

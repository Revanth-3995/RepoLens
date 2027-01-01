"""Regression tests for shared explanation source and parse cache inputs."""

from pathlib import Path
from types import SimpleNamespace
from typing import cast

from repolens.comprehend.source import read_source, source_lines
from repolens.graph.ir import GraphIR
from repolens.store.parse_cache import make_parse_cache_key


def test_source_reader_respects_root(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "module.py").write_text("def example():\n    return 1\n", encoding="utf-8")
    (tmp_path / "outside.py").write_text("secret", encoding="utf-8")
    graph = cast(GraphIR, SimpleNamespace(snapshot=SimpleNamespace(
        root_path=str(root), input_kind="directory"
    )))
    assert source_lines(graph, "module.py") == ["def example():", "    return 1"]
    assert read_source(graph, "../outside.py") is None


def test_parse_cache_distinguishes_extractor_options() -> None:
    args = dict(repo_rel_path="module.cpp", content_hash="abc", extractor_name="cpp",
                extractor_version="1", query_hash="q")
    assert make_parse_cache_key(**args, options_key="['TEST']") != make_parse_cache_key(
        **args, options_key="[]"
    )

def test_schema_check_handles_uri_characters(tmp_path: Path) -> None:
    import sqlite3

    from repolens.ui.storage import SCHEMA_VERSION, check_db_schema_version

    db = tmp_path / "repo#1%.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE schema_migrations (version INTEGER)")
        conn.execute("INSERT INTO schema_migrations VALUES (?)", (SCHEMA_VERSION,))
    assert check_db_schema_version(db) == (True, SCHEMA_VERSION)

def test_python_package_reexport(tmp_path: Path) -> None:
    from repolens.config import IndexConfig
    from repolens.graph.enums import EdgeKind, EdgeStatus
    from repolens.pipeline import index_codebase
    from repolens.store.sqlite_store import SQLiteStore

    root = tmp_path / "project"
    package = root / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("from .impl import run\n", encoding="utf-8")
    (package / "impl.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    (root / "main.py").write_text("from pkg import run\n\ndef main():\n    return run()\n", encoding="utf-8")
    result = index_codebase(IndexConfig(target_path=root, out_dir=tmp_path / "idx", providers=("native",), fallback_name_match="off"))
    with SQLiteStore(result.db_path) as store:
        graph = store.load_graph()
    nodes = {node.id: node for node in graph.nodes}
    assert any(
        edge.kind == EdgeKind.CALLS and edge.status == EdgeStatus.RESOLVED
        and edge.dst in nodes and nodes[edge.dst].name == "run"
        for edge in graph.edges
    )

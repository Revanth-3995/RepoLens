"""Regression tests for production-oriented repository intelligence."""
from pathlib import Path

from repolens.knowledge_roles import declared_entries, file_scope


def test_scopes_use_path_segments() -> None:
    assert file_scope("src/latest_testimony.py") == "production"
    assert file_scope("src/documentation_service.py") == "production"
    assert file_scope("docs_src/tutorial001/main.py") == "tutorial"
    assert file_scope("tests/fixtures/app.py") == "fixture"
    assert file_scope("vendor/pkg/main.go") == "vendored"
    assert file_scope("src/pkg/foo_test.go") == "test"


def test_declared_python_and_package_entries(tmp_path: Path) -> None:
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "cli.py").write_text("def main(): pass", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[project.scripts]\ncommand = "pkg.cli:main"\n', encoding="utf-8"
    )
    (tmp_path / "package.json").write_text(
        '{"exports": {".": "./src/index.js", "./bad": "../outside.js"}}', encoding="utf-8"
    )
    entries = declared_entries(str(tmp_path), "fixture")
    assert entries["src/pkg/cli.py"][0] == "main"
    assert entries["src/index.js"][1] == "Package exports declaration"
    assert "../outside.js" not in entries
def test_sibling_import_resolves_without_global_fallback(tmp_path: Path) -> None:
    from repolens.config import IndexConfig
    from repolens.graph.enums import EdgeKind, EdgeStatus
    from repolens.pipeline import index_codebase
    from repolens.store.sqlite_store import SQLiteStore

    root = tmp_path / "repo"
    (root / "one").mkdir(parents=True)
    (root / "two").mkdir()
    (root / "one" / "auth.py").write_text("def authorize(): return True\n", encoding="utf-8")
    (root / "two" / "auth.py").write_text("def authorize(): return False\n", encoding="utf-8")
    (root / "one" / "service.py").write_text(
        "from auth import authorize\ndef handle(): return authorize()\n", encoding="utf-8"
    )
    (root / "two" / "service.py").write_text(
        "from missing import authorize\ndef other(): return authorize()\n", encoding="utf-8"
    )
    result = index_codebase(IndexConfig(
        target_path=root, out_dir=tmp_path / "index", providers=("native",), fallback_name_match="off"
    ))
    with SQLiteStore(result.db_path) as store:
        graph = store.load_graph()
    nodes = {n.id: n for n in graph.nodes}
    files = {f.id: f.repo_rel_path for f in graph.files}
    calls = [e for e in graph.edges if e.kind == EdgeKind.CALLS and e.src in nodes]
    handle = next(e for e in calls if nodes[e.src].name == "handle")
    assert handle.status == EdgeStatus.RESOLVED
    assert handle.dst in nodes
    assert files[nodes[handle.dst].file_id] == "one/auth.py"
    other = next(e for e in calls if nodes[e.src].name == "other")
    assert other.status != EdgeStatus.RESOLVED

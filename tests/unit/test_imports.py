"""Unit tests for Phase 1 intra-repo import resolution."""

from repolens.adapters.base import ImportFact
from repolens.graph.enums import EdgeStatus, ParseStatus, Tier
from repolens.graph.imports import RepoImportIndex, parse_go_module_name
from repolens.graph.ir import FileRecord


def _file(path: str, lang: str) -> FileRecord:
    return FileRecord(
        id=path,
        repo_rel_path=path,
        language=lang,
        tier=Tier.TIER_1,
        size_bytes=10,
        content_hash="0" * 64,
        encoding="utf-8",
        loc_total=1,
        loc_code=1,
        loc_comment=0,
        loc_blank=0,
        parse_status=ParseStatus.PARSED,
        is_test=False,
    )


def test_python_relative_and_src_imports() -> None:
    files = [
        _file("src/pkg/__init__.py", "python"),
        _file("src/pkg/sub/a.py", "python"),
        _file("src/pkg/sub/b.py", "python"),
    ]
    idx = RepoImportIndex(files)
    r1 = idx.resolve(
        files[1],
        ImportFact(
            "from . import b", "", imported_names=("b",), is_relative=True, relative_level=1
        ),
    )
    assert r1.status == EdgeStatus.RESOLVED
    assert r1.target_paths == ("src/pkg/sub/b.py",)

    r2 = idx.resolve(files[1], ImportFact("import pkg.sub.b", "pkg.sub.b"))
    assert r2.status == EdgeStatus.RESOLVED
    assert r2.target_paths == ("src/pkg/sub/b.py",)


def test_js_ts_index_and_ext_mapping() -> None:
    files = [_file("src/app.ts", "typescript"), _file("src/ui/index.tsx", "typescript")]
    idx = RepoImportIndex(files)
    r = idx.resolve(files[0], ImportFact("import './ui'", "./ui", is_relative=True))
    assert r.status == EdgeStatus.RESOLVED
    assert r.target_paths == ("src/ui/index.tsx",)


def test_go_module_multi_file_package_ambiguous() -> None:
    go_mod = "module github.com/acme/proj\n\ngo 1.22\n"
    mod_name = parse_go_module_name(go_mod)
    assert mod_name == "github.com/acme/proj"

    files = [
        _file("cmd/main.go", "go"),
        _file("pkg/util/a.go", "go"),
        _file("pkg/util/b.go", "go"),
    ]
    idx = RepoImportIndex(files, go_module_path=mod_name)
    r = idx.resolve(
        files[0],
        ImportFact('"github.com/acme/proj/pkg/util"', "github.com/acme/proj/pkg/util"),
    )
    assert r.status == EdgeStatus.AMBIGUOUS
    assert r.target_paths == ("pkg/util/a.go", "pkg/util/b.go")

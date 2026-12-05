"""Golden fixture tests for language adapters."""

from __future__ import annotations

import json
from pathlib import Path

from repolens.adapters.base import LanguageAdapter, SourceFile
from repolens.adapters.c_cpp_adapter import CAdapter, CppAdapter
from repolens.adapters.go_adapter import GoAdapter
from repolens.adapters.java_adapter import JavaAdapter
from repolens.adapters.js_ts_adapter import JavaScriptAdapter, TypeScriptAdapter
from repolens.adapters.python_adapter import PythonAdapter
from repolens.config import IndexConfig
from repolens.graph.builder import build_graph
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind, ParseStatus, Tier
from repolens.graph.ir import GraphIR
from repolens.ingest import discover_codebase

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
GOLDEN_DIR = Path(__file__).resolve().parent.parent / "golden"


def _index_fixture(fixture_name: str, adapters: dict[str, LanguageAdapter]) -> GraphIR:
    target = FIXTURES_DIR / fixture_name
    tier_lookup = {lang: ad.capabilities().tier for lang, ad in adapters.items()}
    discovery = discover_codebase(IndexConfig(target_path=target), tier_lookup=tier_lookup)
    facts_by_file = {}
    for src in discovery.sources:
        adapter = adapters.get(src.file_record.language)
        if adapter is None:
            continue
        sf = SourceFile(
            file_id=src.file_record.id,
            repo_rel_path=src.file_record.repo_rel_path,
            language=src.file_record.language,
            content=src.content,
            raw_bytes=src.raw_bytes,
            encoding=src.file_record.encoding,
            is_test=src.file_record.is_test,
        )
        facts_by_file[src.file_record.id] = adapter.extract(sf)
    return build_graph(discovery, facts_by_file)


def _assert_matches_golden(graph: GraphIR, golden_name: str) -> None:
    expected = json.loads((GOLDEN_DIR / golden_name).read_text(encoding="utf-8"))
    nodes_by_id = {n.id: n for n in graph.nodes}
    files_by_id = {f.id: f for f in graph.files}

    # Property: every edge's endpoints exist (or dst is null with non-resolved status)
    for edge in graph.edges:
        assert edge.src in nodes_by_id, f"Missing src node {edge.src} for edge {edge}"
        if edge.dst is None:
            assert edge.status in (
                EdgeStatus.UNRESOLVED,
                EdgeStatus.AMBIGUOUS,
                EdgeStatus.DYNAMIC,
            )
        else:
            assert edge.dst in nodes_by_id, f"Missing dst node {edge.dst} for edge {edge}"

    # Check expected symbols
    actual_symbols = {
        (
            files_by_id[n.file_id].repo_rel_path if n.file_id else "",
            n.kind.value,
            n.qualified_name,
        ): n
        for n in graph.nodes
        if n.kind in (NodeKind.CLASS, NodeKind.FUNCTION)
    }
    for exp_sym in expected["symbols"]:
        key = (exp_sym["file"], exp_sym["kind"], exp_sym["qualified_name"])
        assert key in actual_symbols, f"Missing symbol {key}; got {sorted(actual_symbols)}"
        if "docstring" in exp_sym:
            assert actual_symbols[key].docstring == exp_sym["docstring"]

    # Check expected imports
    actual_imports = [
        (
            nodes_by_id[e.src].qualified_name,
            e.target_name,
            e.status.value,
            nodes_by_id[e.dst].kind.value if e.dst else None,
            nodes_by_id[e.dst].qualified_name if e.dst else None,
        )
        for e in graph.edges
        if e.kind == EdgeKind.IMPORTS
    ]
    for exp_imp in expected["imports"]:
        found = any(
            src_m == exp_imp["src_module"]
            and tgt == exp_imp["target_name"]
            and st == exp_imp["status"]
            and (
                ("dst_kind" not in exp_imp or dk == exp_imp["dst_kind"])
                and ("dst_qname" not in exp_imp or dq == exp_imp["dst_qname"])
            )
            for src_m, tgt, st, dk, dq in actual_imports
        )
        assert found, f"Missing import {exp_imp} in {actual_imports}"

    # Check expected inheritances / implements
    actual_inh = [
        (
            nodes_by_id[e.src].qualified_name,
            e.kind.value,
            e.status.value,
            nodes_by_id[e.dst].qualified_name if e.dst else None,
            e.target_name,
        )
        for e in graph.edges
        if e.kind in (EdgeKind.INHERITS, EdgeKind.IMPLEMENTS)
    ]
    for exp_inh in expected["inheritances"]:
        found = any(
            sq == exp_inh["src_qname"]
            and ek == exp_inh["kind"]
            and st == exp_inh["status"]
            and (
                ("dst_qname" not in exp_inh or dq == exp_inh["dst_qname"])
                and ("target_name" not in exp_inh or tn == exp_inh["target_name"])
            )
            for sq, ek, st, dq, tn in actual_inh
        )
        assert found, f"Missing inheritance {exp_inh} in {actual_inh}"

    # Check expected call sites
    actual_calls = {
        (nodes_by_id[e.src].qualified_name, e.target_name)
        for e in graph.edges
        if e.kind == EdgeKind.CALLS
    }
    for exp_call in expected["calls"]:
        pair = (exp_call["src_qname"], exp_call["target_name"])
        assert pair in actual_calls, f"Missing call {pair} in {sorted(actual_calls)}"
    for edge in graph.edges:
        if edge.kind == EdgeKind.CALLS:
            assert edge.status in (EdgeStatus.UNRESOLVED, EdgeStatus.AMBIGUOUS)


def test_python_golden_fixture() -> None:
    graph = _index_fixture("python", {"python": PythonAdapter()})
    _assert_matches_golden(graph, "python.json")


def test_javascript_golden_fixture() -> None:
    graph = _index_fixture("javascript", {"javascript": JavaScriptAdapter()})
    _assert_matches_golden(graph, "javascript.json")


def test_typescript_golden_fixture() -> None:
    graph = _index_fixture("typescript", {"typescript": TypeScriptAdapter()})
    _assert_matches_golden(graph, "typescript.json")


def test_java_golden_fixture() -> None:
    graph = _index_fixture("java", {"java": JavaAdapter()})
    _assert_matches_golden(graph, "java.json")


def test_go_golden_fixture() -> None:
    graph = _index_fixture("go", {"go": GoAdapter()})
    _assert_matches_golden(graph, "go.json")


def test_c_golden_fixture() -> None:
    graph = _index_fixture("c", {"c": CAdapter()})
    _assert_matches_golden(graph, "c.json")


def test_cpp_golden_fixture() -> None:
    graph = _index_fixture("cpp", {"cpp": CppAdapter()})
    _assert_matches_golden(graph, "cpp.json")


def test_python_ast_syntax_error_fallback() -> None:
    bad_src = "class Broken(Base):\n    def ok(self):\n        foo()\n    def broken(:\n"
    raw = bad_src.encode("utf-8")
    sf = SourceFile(
        file_id="f1",
        repo_rel_path="broken.py",
        language="python",
        content=bad_src,
        raw_bytes=raw,
        encoding="utf-8",
        is_test=False,
    )
    facts = PythonAdapter().extract(sf)
    assert facts.tier == Tier.TIER_1
    assert facts.parse_status == ParseStatus.PARTIAL
    assert any(s.name == "Broken" for s in facts.symbols)
    assert any(s.name == "ok" for s in facts.symbols)
    assert any(c.callee_name == "foo" for c in facts.calls)
    assert any(d.reason_code == "SYNTAX_ERROR_PARTIAL" for d in facts.diagnostics)

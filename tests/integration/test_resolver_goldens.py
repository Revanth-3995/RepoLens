"""Golden resolver fixture tests, property invariants, and structural extra checks."""

from __future__ import annotations

from pathlib import Path

import pytest

from repolens.config import IndexConfig
from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.pipeline import index_codebase
from repolens.resolve.registry import resolve_database
from repolens.store import SQLiteStore

RESOLVE_FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "resolve"


def _assert_graph_invariants(graph: object) -> None:
    from repolens.graph.ir import GraphIR

    assert isinstance(graph, GraphIR)
    nodes_by_id = {n.id: n for n in graph.nodes}
    allowed_internal = {NodeKind.FUNCTION, NodeKind.CLASS, NodeKind.MODULE}

    for e in graph.edges:
        assert e.src in nodes_by_id
        if e.status == EdgeStatus.RESOLVED:
            assert e.dst is not None and e.dst in nodes_by_id
            if e.kind in (
                EdgeKind.CALLS,
                EdgeKind.INHERITS,
                EdgeKind.IMPLEMENTS,
                EdgeKind.REFERENCES,
                EdgeKind.TESTS,
            ):
                assert nodes_by_id[e.dst].kind in allowed_internal
        elif e.status == EdgeStatus.AMBIGUOUS:
            assert e.dst is None
            assert 2 <= len(e.candidates) <= 10
            for cid in e.candidates:
                assert cid in nodes_by_id
        elif e.dst is not None:
            assert e.dst in nodes_by_id


@pytest.mark.parametrize(
    "lang",
    ["python", "javascript", "typescript", "java", "go", "c", "cpp"],
)
def test_resolver_fixtures_and_invariants(tmp_path: Path, lang: str) -> None:
    target = RESOLVE_FIXTURES / lang
    # Index raw Phase 1 first, then resolve with native + naive_name to check call-site conservation
    raw_res = index_codebase(
        IndexConfig(target_path=target, out_dir=tmp_path / f"{lang}_raw", providers=())
    )
    raw_call_ids = sorted(e.id for e in raw_res.graph.edges if e.kind == EdgeKind.CALLS)
    assert len(raw_call_ids) >= 12 or lang in ("c", "cpp")

    resolved_res = index_codebase(
        IndexConfig(
            target_path=target,
            out_dir=tmp_path / f"{lang}_res",
            providers=("native", "naive_name"),
        )
    )
    _assert_graph_invariants(resolved_res.graph)

    resolved_call_ids = sorted(e.id for e in resolved_res.graph.edges if e.kind == EdgeKind.CALLS)
    # Call-site count and Edge IDs are strictly conserved!
    assert resolved_call_ids == raw_call_ids

    # Check total semantic cases (calls + imports + inherits/implements) >= 20
    sem_edges = [
        e
        for e in resolved_res.graph.edges
        if e.kind in (EdgeKind.CALLS, EdgeKind.IMPORTS, EdgeKind.INHERITS, EdgeKind.IMPLEMENTS)
    ]
    assert len(sem_edges) >= 20

    # Verify provider idempotence and edge_resolutions population
    with SQLiteStore(resolved_res.db_path) as store:
        native_res = store.load_resolutions(provider="native")
        naive_res = store.load_resolutions(provider="naive_name")
        assert len(native_res) > 0
        assert len(naive_res) == len(raw_call_ids)
        assert len(store.load_function_metrics()) >= 3

    # Running resolve_database twice must be idempotent
    before_hash = resolved_res.graph.snapshot.graph_hash
    summary = resolve_database(resolved_res.db_path, provider_names=("native", "naive_name"))
    assert summary["graph_hash"] == before_hash


def test_python_specific_golden_resolutions(tmp_path: Path) -> None:
    res = index_codebase(
        IndexConfig(target_path=RESOLVE_FIXTURES / "python", out_dir=tmp_path / "py")
    )
    nodes = {n.id: n for n in res.graph.nodes}
    calls_by_target: dict[tuple[str, str], tuple[str, str | None]] = {}
    for e in res.graph.edges:
        if e.kind == EdgeKind.CALLS and e.target_name:
            src_q = nodes[e.src].qualified_name
            dst_q = nodes[e.dst].qualified_name if e.dst else e.reason
            calls_by_target[(src_q, e.target_name)] = (e.status.value, dst_q)

    assert calls_by_target[("pkg.main.run_all", "svc.save")] == (
        "resolved",
        "pkg.sub.ExportedService.save",
    )
    assert calls_by_target[("pkg.main.run_all", "svc2.save")] == (
        "resolved",
        "pkg.sub.ExportedService.save",
    )
    assert calls_by_target[("pkg.main.run_all", "svc_param.save")] == (
        "resolved",
        "pkg.sub.ExportedService.save",
    )
    assert calls_by_target[("pkg.sub.ExportedService.save", "super().save")] == (
        "resolved",
        "pkg.sub.BaseRepo.save",
    )
    assert calls_by_target[("pkg.main.run_all", "h_alias")] == ("resolved", "pkg.sub.helper_a")
    assert calls_by_target[("pkg.main.run_all", "fn_ref")] == ("resolved", "pkg.sub.helper_a")
    assert calls_by_target[("pkg.main.run_all", "inner_work")] == (
        "resolved",
        "pkg.main.run_all.inner_work",
    )
    assert calls_by_target[("pkg.main.run_all", "getattr")] == ("dynamic", "REFLECTION")
    assert calls_by_target[("pkg.main.run_all", "importlib.import_module")] == (
        "dynamic",
        "DYNAMIC_IMPORT",
    )
    assert calls_by_target[("pkg.main.run_all", "json.dumps")] == (
        "unresolved",
        "BUILTIN_OR_STDLIB",
    )


def test_ts_java_go_cpp_specific_golden_resolutions(tmp_path: Path) -> None:
    ts_res = index_codebase(
        IndexConfig(target_path=RESOLVE_FIXTURES / "typescript", out_dir=tmp_path / "ts")
    )
    ts_nodes = {n.id: n for n in ts_res.graph.nodes}
    ts_imps = {
        e.target_name: (e.status.value, ts_nodes[e.dst].qualified_name if e.dst else None)
        for e in ts_res.graph.edges
        if e.kind == EdgeKind.IMPORTS
    }
    assert ts_imps["@mono/core"] == ("resolved", "packages/core/src/index")
    assert ts_imps["@core/index"] == ("resolved", "packages/core/src/index")

    go_res = index_codebase(
        IndexConfig(target_path=RESOLVE_FIXTURES / "go", out_dir=tmp_path / "go")
    )
    go_nodes = {n.id: n for n in go_res.graph.nodes}
    go_impls = {
        (go_nodes[e.src].qualified_name, go_nodes[e.dst].qualified_name)
        for e in go_res.graph.edges
        if e.kind == EdgeKind.IMPLEMENTS and e.dst is not None
    }
    assert ("pkg/store.FileStore", "pkg/store.Reader") in go_impls

    cpp_res = index_codebase(
        IndexConfig(target_path=RESOLVE_FIXTURES / "cpp", out_dir=tmp_path / "cpp")
    )
    cpp_nodes = {n.id: n for n in cpp_res.graph.nodes}
    assert any(n.raw_kind == "test_macro" and n.is_test for n in cpp_res.graph.nodes)
    assert any(
        e.kind == EdgeKind.TESTS and cpp_nodes[e.src].is_test and not cpp_nodes[e.dst].is_test
        for e in cpp_res.graph.edges
        if e.dst is not None
    )

"""Regression coverage for exact Ask target resolution."""
from types import SimpleNamespace
from typing import cast

from repolens.ask.answer import _resolve_symbol_matches
from repolens.graph.enums import NodeKind
from repolens.graph.ir import GraphIR


def test_exact_identifier_never_substitutes_substrings() -> None:
    nodes = [
        SimpleNamespace(id="a", name="verify_readme", qualified_name="docs.verify_readme",
                        kind=NodeKind.FUNCTION, is_test=False),
        SimpleNamespace(id="b", name="verify", qualified_name="auth.verify",
                        kind=NodeKind.FUNCTION, is_test=False),
    ]
    graph = cast(GraphIR, SimpleNamespace(nodes=nodes))
    matches, _ = _resolve_symbol_matches(graph, "verify")
    assert [n.id for n in matches] == ["b"]
    assert _resolve_symbol_matches(graph, "verif")[0] == []
    assert _resolve_symbol_matches(graph, "auth.verify")[0][0].id == "b"


def test_ambiguous_identifier_remains_multiple() -> None:
    nodes = [
        SimpleNamespace(id=str(i), name="run", qualified_name=f"module{i}.run",
                        kind=NodeKind.FUNCTION, is_test=False)
        for i in range(2)
    ]
    graph = cast(GraphIR, SimpleNamespace(nodes=nodes))
    matches, tier = _resolve_symbol_matches(graph, "run")
    assert len(matches) == 2
    assert tier == 1

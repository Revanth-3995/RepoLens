"""Unit tests for deterministic question routing and 7-language Q&A engine (no LLM)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from repolens.ask import (
    answer_question,
    generate_example_questions,
    route_question,
    router_rules_hash,
)
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store.sqlite_store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view

# 65+ diverse phrasings covering every intent + edge cases
_PHRASING_CASES: list[tuple[str, str, str | None]] = [
    # OVERVIEW
    ("what does this project do?", "OVERVIEW", None),
    ("What does the codebase do", "OVERVIEW", None),
    ("project overview", "OVERVIEW", None),
    ("overview", "OVERVIEW", None),
    ("architecture", "OVERVIEW", None),
    ("what is this repo?", "OVERVIEW", None),
    ("where does it start?", "OVERVIEW", None),
    ("where does execution start", "OVERVIEW", None),
    ("entry points", "OVERVIEW", None),
    ("what are the entry points?", "OVERVIEW", None),
    ("how is this codebase structured?", "OVERVIEW", None),
    # HOTSPOTS
    ("which functions are the most complex?", "HOTSPOTS", "complex"),
    ("most complex functions", "HOTSPOTS", "complex"),
    ("highest cyclomatic complexity", "HOTSPOTS", "complex"),
    ("who is most called", "HOTSPOTS", "called"),
    ("top hub functions", "HOTSPOTS", "called"),
    ("central functions in repo", "HOTSPOTS", "called"),
    ("which functions are untested?", "HOTSPOTS", "untested"),
    ("functions without tests", "HOTSPOTS", "untested"),
    ("show largest functions", "HOTSPOTS", "largest"),
    ("biggest methods", "HOTSPOTS", "largest"),
    ("find dead code candidates", "HOTSPOTS", "dead_candidates"),
    ("unused functions", "HOTSPOTS", "dead_candidates"),
    ("functions with no callers", "HOTSPOTS", "dead_candidates"),
    # TESTS
    ("tests for authorize_request", "TESTS", "authorize_request"),
    ("what tests cover verify_token?", "TESTS", "verify_token"),
    ("which tests exercise parse_config", "TESTS", "parse_config"),
    ("is verify_token tested?", "TESTS", "verify_token"),
    ("are tokens covered by tests?", "TESTS", "tokens"),
    ("test coverage for check_auth", "TESTS", "check_auth"),
    # IMPORTS
    ("what imports auth.py?", "IMPORTS", "auth.py"),
    ("who imports utils.go", "IMPORTS", "utils.go"),
    ("who depends on module core.ts?", "IMPORTS", "core.ts"),
    ("importers of router.py", "IMPORTS", "router.py"),
    ("what does file src/app.py import?", "IMPORTS", "src/app.py"),
    ("imports of main.py", "IMPORTS", "main.py"),
    # CALLERS
    ("who calls authorize_request?", "CALLERS", "authorize_request"),
    ("what calls parse_line", "CALLERS", "parse_line"),
    ("callers of verify_token", "CALLERS", "verify_token"),
    ("where is hash_pw called?", "CALLERS", "hash_pw"),
    ("where is `emit` used", "CALLERS", "emit"),
    ("usages of build_index", "CALLERS", "build_index"),
    ("references to handle_err", "CALLERS", "handle_err"),
    # CALLEES
    ("what does authorize_request call?", "CALLEES", "authorize_request"),
    ("what does parse_cfg invoke", "CALLEES", "parse_cfg"),
    ("what does Engine.run depend on?", "CALLEES", "Engine.run"),
    ("callees of handle_login", "CALLEES", "handle_login"),
    ("calls from process_batch", "CALLEES", "process_batch"),
    ("dependencies of worker", "CALLEES", "worker"),
    # EXPLAIN
    ("what does authorize_request do?", "EXPLAIN", "authorize_request"),
    ("explain verify_token", "EXPLAIN", "verify_token"),
    ("describe `TokenService.issue`", "EXPLAIN", "TokenService.issue"),
    ("summarize build_graph", "EXPLAIN", "build_graph"),
    # DEFINE
    ("where is authorize_request defined?", "DEFINE", "authorize_request"),
    ("where is parse_config?", "DEFINE", "parse_config"),
    ("find TokenStore", "DEFINE", "TokenStore"),
    ("show Foo::bar", "DEFINE", "Foo::bar"),
    ("locate pkg/server.go", "DEFINE", "pkg/server.go"),
    ("definition of compute_hash", "DEFINE", "compute_hash"),
    ("jump to dispatch", "DEFINE", "dispatch"),
    # CONCEPT
    ("where is authentication checked?", "CONCEPT", "where is authentication checked?"),
    ("how are database retries configured across modules", "CONCEPT", "how are database retries configured across modules"),
    ("token expiration and rate limiting flow", "CONCEPT", "token expiration and rate limiting flow"),
    ("find how errors get logged cleanly", "CONCEPT", "find how errors get logged cleanly"),
    ("?", "CONCEPT", "?"),
    ("", "CONCEPT", ""),
]


@pytest.mark.parametrize(("question", "expected_intent", "expected_target"), _PHRASING_CASES)
def test_router_65_phrasings_deterministic(
    question: str, expected_intent: str, expected_target: str | None
) -> None:
    d1 = route_question(question)
    d2 = route_question(question)
    assert d1 == d2
    assert d1.intent == expected_intent
    assert d1.rules_hash == router_rules_hash()
    if expected_target is not None:
        if expected_intent in ("HOTSPOTS",):
            assert d1.sub_intent == expected_target
        else:
            assert d1.target == expected_target


def test_router_pronoun_session_and_search_override() -> None:
    d_pron = route_question("what does it call?", session_target="authorize_request")
    assert d_pron.intent == "CALLEES"
    assert d_pron.target == "authorize_request"

    d_over = route_question("who calls authorize_request?", force_intent="CONCEPT")
    assert d_over.intent == "CONCEPT"


def _build_seven_language_fixture(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text(
        "# Polyglot Sample Service\nDeterministic offline test repository covering seven languages.\n",
        encoding="utf-8",
    )
    # 1. Python
    (root / "py_mod.py").write_text(
        '''"""Python auth helpers."""

def validate_secret(secret: str) -> bool:
    """Check non-empty secret token."""
    return len(secret) > 3

def parse(raw: str) -> str:
    return raw.strip()

def check_gateway(secret: str) -> bool:
    cleaned = parse(secret)
    if validate_secret(cleaned) and unknown_hook(cleaned):
        return True
    return False

def dead_helper() -> int:
    return 42
''',
        encoding="utf-8",
    )
    (root / "test_py_mod.py").write_text(
        "from py_mod import check_gateway\n\ndef test_gateway_ok():\n    assert check_gateway('abcd') is True\n",
        encoding="utf-8",
    )
    # 2. JavaScript
    (root / "js_auth.js").write_text(
        "function parse(input) {\n  return String(input).trim();\n}\n"
        "function verifySession(tok) {\n  return parse(tok).length > 2;\n}\n",
        encoding="utf-8",
    )
    # 3. TypeScript
    (root / "ts_router.ts").write_text(
        "export function routeDispatch(path: string): boolean {\n"
        "  if (path === '/health') { return true; }\n"
        "  return path.length > 1;\n}\n",
        encoding="utf-8",
    )
    # 4. Java
    (root / "Service.java").write_text(
        "package demo;\npublic class Service {\n"
        "  public int scoreToken(int x) {\n    if (x > 10) { return x + 1; }\n    return x;\n  }\n}\n",
        encoding="utf-8",
    )
    # 5. Go
    (root / "worker.go").write_text(
        "package main\nfunc main() { RunJob() }\nfunc RunJob() int { return 1 }\n",
        encoding="utf-8",
    )
    # 6. C
    (root / "native.c").write_text(
        "int c_checksum(int v) {\n  if (v < 0) return -v;\n  return v + 7;\n}\n",
        encoding="utf-8",
    )
    # 7. C++
    (root / "engine.cpp").write_text(
        "namespace core {\nint cppCompute(int a, int b) {\n  return a + b;\n}\n}\n",
        encoding="utf-8",
    )
    return root


def test_qa_seven_languages_determinism_and_guardrails(tmp_path: Path) -> None:
    repo = _build_seven_language_fixture(tmp_path / "poly7")
    out_dir = tmp_path / "idx"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out_dir, providers=("native",)))

    with SQLiteStore(res.db_path) as store:
        graph = load_graph_for_edge_view(store, edge_view="native")
    index, _ = RetrievalIndex.load_or_build(graph, cache_dir=out_dir / "retrieval_cache")
    adj = FunctionGraphAdj.build(graph, index, edge_view="native")

    # Example chips must strictly match fixture repo symbols (zero external corpus names)
    examples = generate_example_questions(graph)
    assert examples
    assert all("click" not in q.lower() and "flask" not in q.lower() for q in examples)

    allowed_labels = {"EXTRACTED_FACT", "STATIC_INFERENCE", "ML_PREDICTION"}

    queries = [
        "what does this project do?",
        "where is cppCompute defined?",
        "who calls parse?",
        "what does check_gateway call?",
        "what tests cover check_gateway?",
        "what does test_py_mod.py import?",
        "explain validate_secret",
        "explain dead_helper",
        "dead code candidates",
        "most complex functions",
        "check secret token authentication",
    ]
    for q in queries:
        a1 = answer_question(graph, index, adj, q, root_dir=repo)
        a2 = answer_question(graph, index, adj, q, root_dir=repo)
        a1.pop("wall_ms", None)
        a2.pop("wall_ms", None)
        assert json.dumps(a1, sort_keys=True) == json.dumps(a2, sort_keys=True)
        assert "No AI model" in a1["disclaimer"]
        assert a1["how_i_read_it"].startswith("How I read your question:")
        for st in a1["answer_statements"]:
            assert st["label"] in allowed_labels

    # Verify specific intent contracts
    ov = answer_question(graph, index, adj, "what does this project do?", root_dir=repo)
    assert ov["intent"] == "OVERVIEW"
    assert ov["sections"]["readme"]["file"] == "README.md"
    assert "Polyglot Sample Service" in "\n".join(ov["sections"]["readme"]["lines"])

    dis = answer_question(graph, index, adj, "who calls parse?", root_dir=repo)
    assert dis["disambiguation"] is not None
    cands = dis["disambiguation"]["candidates"]
    assert len(cands) >= 2
    py_parse_id = next(c["node_id"] for c in cands if c["file"] == "py_mod.py")
    dis_pick = answer_question(
        graph, index, adj, "who calls parse?", root_dir=repo, selected_node_id=py_parse_id
    )
    assert dis_pick["disambiguation"] is None
    assert any("check_gateway" in it["src_label"] for it in dis_pick["sections"]["resolved_items"])

    callees = answer_question(graph, index, adj, "what does check_gateway call?", root_dir=repo)
    assert callees["sections"]["unresolved_symbol_call_sites"] >= 1
    assert any("incomplete" in c.lower() for c in callees["caveats"])

    tst = answer_question(graph, index, adj, "what tests cover check_gateway?", root_dir=repo)
    assert "not runtime coverage" in tst["answer_summary"].lower()

    ex_nodoc = answer_question(graph, index, adj, "explain dead_helper", root_dir=repo)
    assert "no docstring present" in ex_nodoc["answer_summary"].lower()

    dead = answer_question(graph, index, adj, "dead code candidates", root_dir=repo)
    assert "may be called dynamically" in " ".join(dead["caveats"]).lower()

    concept = answer_question(graph, index, adj, "check secret token authentication", root_dir=repo)
    assert concept["intent"] == "CONCEPT"
    assert concept["results"]
    assert concept["results"][0]["evidence"] is not None

"""Automated verification tests for meaningful deterministic Q&A explanations."""

from __future__ import annotations

import json
from pathlib import Path

from repolens.ask import answer_question, route_question
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store.sqlite_store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def _build_explainer_fixture(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text(
        "# FlowKit\nDeterministic workflow and configuration validation toolkit.\n",
        encoding="utf-8",
    )
    (root / "config.py").write_text(
        '''"""Application configuration loader."""

def normalize_flag(val: str) -> str:
    cleaned = val.strip().lower()
    if cleaned in ("1", "true", "yes"):
        return "enabled"
    return "disabled"


def load_settings(raw: dict[str, str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for k, v in raw.items():
        if k.startswith("flag_"):
            out[k] = normalize_flag(v)
        else:
            out[k] = v.strip()
    return out
''',
        encoding="utf-8",
    )
    (root / "pipeline.py").write_text(
        '''"""Core execution pipeline."""

import ast
from config import load_settings, normalize_flag


def collect_flags(items: list[str]) -> list[str]:
    found: list[str] = []
    for item in items:
        if isinstance(item, str) and item.strip():
            found.append(item.strip())
    return found


def evaluate_policy(mode: str, retries: int, strict: bool, raw: dict[str, str]) -> str:
    cfg = load_settings(raw)
    if strict:
        if retries > 3:
            if mode == "fast" and cfg.get("flag_cache") == "enabled":
                return "fast-strict"
            elif mode == "safe":
                return "safe-strict"
            else:
                return "fallback-strict"
        elif retries > 0:
            return "retry-strict"
    elif mode == "dry":
        return "dry-run"
    for idx in range(retries):
        if idx > 1 and normalize_flag(mode) == "enabled":
            return "loop-enabled"
    return unknown_dynamic_hook(cfg)


def run_workflow(raw: dict[str, str]) -> str:
    """Orchestrate policy evaluation from incoming settings."""
    _ = ast.parse("x = 1")
    return evaluate_policy("fast", 4, True, raw)
''',
        encoding="utf-8",
    )
    (root / "broken_mod.py").write_text(
        "def broken_fn(x):\n    if x > 0\n        return x\n",
        encoding="utf-8",
    )
    (root / "test_config.py").write_text(
        '''from config import load_settings, normalize_flag


def test_normalize_flag_modes():
    assert normalize_flag("YES") == "enabled"
    assert normalize_flag("no") == "disabled"


def test_load_settings_parses_flags():
    res = load_settings({"flag_cache": "true", "env": " prod "})
    assert res["flag_cache"] == "enabled"
    assert res["env"] == "prod"
''',
        encoding="utf-8",
    )
    return root


def _load_fixture(tmp_path: Path):
    repo = _build_explainer_fixture(tmp_path / "flowkit")
    out_dir = tmp_path / "idx"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out_dir, providers=("native",)))
    with SQLiteStore(res.db_path) as store:
        graph = load_graph_for_edge_view(store, edge_view="native")
    index, _ = RetrievalIndex.load_or_build(graph, cache_dir=out_dir / "retrieval_cache")
    adj = FunctionGraphAdj.build(graph, index, edge_view="native")
    return repo, graph, index, adj


def test_all_question_categories_explain_rather_than_just_locate(tmp_path: Path) -> None:
    repo, graph, index, adj = _load_fixture(tmp_path)

    # 1. Function purpose (no docstring on collect_flags -> must explain AST body!)
    exp = answer_question(graph, index, adj, "What does collect_flags do?", root_dir=repo)
    assert exp["intent"] == "EXPLAIN"
    assert "collect_flags" in exp["answer_summary"]
    assert "found" in exp["answer_summary"]
    assert exp["sections"]["explanation"]["processing_steps"]
    assert "no docstring present" in exp["answer_summary"].lower()

    # 2. Direct AND indirect callers separated cleanly with call-site snippet
    callers = answer_question(graph, index, adj, "Who calls load_settings?", root_dir=repo)
    assert callers["intent"] == "CALLERS"
    res_callers = callers["sections"]["resolved_items"]
    assert any("evaluate_policy" in c["src_label"] for c in res_callers)
    assert any(c.get("call_site_snippet") for c in res_callers)
    indirect = callers["sections"]["indirect_items"]
    assert any(ic["name"] == "run_workflow" and ic["via"] == "evaluate_policy" for ic in indirect)
    assert "indirect" in callers["answer_summary"].lower()

    # 3. Callees with project vs built-in/method vs unresolved distinction
    leaf_callees = answer_question(graph, index, adj, "What does collect_flags call?", root_dir=repo)
    assert leaf_callees["intent"] == "CALLEES"
    assert "calls no other project-defined functions" in leaf_callees["answer_summary"]
    assert "isinstance" in leaf_callees["sections"]["call_groups"]["builtin_calls"]

    pipe_callees = answer_question(graph, index, adj, "What does evaluate_policy call?", root_dir=repo)
    cg = pipe_callees["sections"]["call_groups"]
    assert any(c["name"] == "load_settings" for c in cg["project_calls"])
    assert any(u["target"] == "unknown_dynamic_hook" for u in cg["unresolved_calls"])
    assert any("incomplete" in c.lower() for c in pipe_callees["caveats"])

    # 4. Definition location includes implementation behavior
    defn = answer_question(graph, index, adj, "Where is normalize_flag defined?", root_dir=repo)
    assert defn["intent"] == "DEFINE"
    assert "config.py" in defn["answer_summary"]
    assert "enabled" in defn["answer_summary"]

    # 5. Test discovery on module target (`config`) explains assertions & covered code
    tst = answer_question(graph, index, adj, "What tests cover config?", root_dir=repo)
    assert tst["intent"] == "TESTS"
    texps = tst["sections"]["test_explanations"]
    assert any(t["name"] == "test_normalize_flag_modes" for t in texps)
    assert any(t["assertions"] for t in texps)
    assert "not runtime coverage" in tst["answer_summary"].lower()

    # 6. Complexity ranking includes table metrics, accurate start_line, and why_complex
    comp = answer_question(graph, index, adj, "Which functions are the most complex?", root_dir=repo)
    assert comp["intent"] == "HOTSPOTS"
    items = comp["sections"]["items"]
    assert items[0]["name"] == "evaluate_policy"
    assert items[0]["start_line"] > 1
    assert items[0]["cyclomatic"] >= 6
    assert items[0]["why_complex"]

    # 7. Cross-file execution flow (`FLOW`)
    d_flow = route_question("How does evaluate_policy work?")
    assert d_flow.intent == "FLOW"
    flow = answer_question(graph, index, adj, "How does evaluate_policy work?", root_dir=repo)
    assert flow["intent"] == "FLOW"
    ef = flow["sections"]["execution_flow"]
    assert any(c["name"] == "run_workflow" for c in ef["direct_callers"])
    assert any(c["name"] == "load_settings" for c in ef["direct_callees"])

    # 8. Project overview includes packages, languages, entry/hub architecture
    ov = answer_question(graph, index, adj, "What does this project do?", root_dir=repo)
    assert ov["intent"] == "OVERVIEW"
    assert "flowkit" in ov["answer_summary"].lower()
    assert "deterministic workflow" in ov["answer_summary"].lower()
    assert ov["sections"]["overview_architecture"]["packages"]

    # 9. Missing symbol returns honest Not Found
    miss = answer_question(graph, index, adj, "where is quantum_blockchain_encryption handled?", root_dir=repo)
    assert miss["intent"] == "CONCEPT"
    assert miss["answer_summary"].startswith("Not found:")
    assert miss["results"] == []

    # 10. Partial parse warning preserved + strict determinism
    assert any("syntax errors" in c.lower() for c in exp["caveats"])
    exp2 = answer_question(graph, index, adj, "What does collect_flags do?", root_dir=repo)
    exp_cmp = dict(exp)
    exp2_cmp = dict(exp2)
    exp_cmp.pop("wall_ms", None)
    exp2_cmp.pop("wall_ms", None)
    assert json.dumps(exp_cmp, sort_keys=True) == json.dumps(exp2_cmp, sort_keys=True)


def test_multiturn_session_isolation_and_algorithmic_explanation(tmp_path: Path) -> None:
    from repolens.ask.hybrid_rag import resolve_followup_question

    repo = _build_explainer_fixture(tmp_path / "flowkit_multi")
    # Add an iterative worklist AST traversal function like _iter_def_nodes
    (repo / "ast_walk.py").write_text(
        '''import ast


def iter_defs(root: ast.AST) -> list[ast.AST]:
    found: list[ast.AST] = []
    stack: list[ast.AST] = [root]
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            found.append(node)
        for field_name in ("body", "orelse"):
            children = getattr(node, field_name, None)
            if isinstance(children, list):
                stack.extend(children)
    return found


def enrich_defs(code: str) -> int:
    return len(iter_defs(ast.parse(code)))
''',
        encoding="utf-8",
    )
    out_dir = tmp_path / "idx_multi"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out_dir, providers=("native",)))
    with SQLiteStore(res.db_path) as store:
        graph = load_graph_for_edge_view(store, edge_view="native")
    index, _ = RetrievalIndex.load_or_build(graph, cache_dir=out_dir / "retrieval_cache")
    adj = FunctionGraphAdj.build(graph, index, edge_view="native")

    # 1. Start session with stack-traversal question (like _iter_def_nodes)
    first = answer_question(graph, index, adj, "What does iter_defs do?", root_dir=repo)
    assert first["intent"] == "EXPLAIN"
    assert "depth-first" in first["answer_summary"].lower()
    assert "selectively descends" in first["answer_summary"].lower()
    assert "Initializes found" not in first["answer_summary"]
    assert "What does enrich_defs do?" in first["follow_up_chips"]

    # Realistic UI history carrying previous symbol and caller
    history = [
        {
            "question": "What does iter_defs do?",
            "summary": first["answer_summary"],
            "resolved_target": first["selected_symbol"]["qualified_name"],
            "primary_caller": "enrich_defs",
        }
    ]
    prev_session = first["selected_symbol"]["qualified_name"]

    # 2. Switch across 5 completely different questions in the SAME session; none may substitute iter_defs
    cases = [
        ("Who calls load_settings?", "CALLERS", "load_settings"),
        ("Where is normalize_flag defined?", "DEFINE", "normalize_flag"),
        ("What tests cover config?", "TESTS", "test_normalize_flag_modes"),
        ("Which functions are the most complex?", "HOTSPOTS", "evaluate_policy"),
        ("What does this project do?", "OVERVIEW", "deterministic workflow"),
    ]
    for q, exp_intent, exp_token in cases:
        eff_q, note = resolve_followup_question(q, history)
        assert eff_q == q, f"Query unexpectedly rewritten: {q} -> {eff_q} ({note})"
        ans = answer_question(graph, index, adj, eff_q, root_dir=repo, session_target=prev_session)
        assert ans["intent"] == exp_intent
        assert exp_token.lower() in ans["answer_summary"].lower() or any(
            exp_token.lower() in str(r.get("qualified_name", "")).lower() for r in ans["results"]
        )
        if exp_intent == "HOTSPOTS":
            assert ans["results"][0]["name"] == "evaluate_policy"
        else:
            assert "iter_defs" not in ans["answer_summary"].lower()
        history.append(
            {
                "question": q,
                "summary": ans["answer_summary"],
                "resolved_target": (ans.get("selected_symbol") or {}).get("qualified_name"),
                "primary_caller": None,
            }
        )

    # 3. Genuine pronoun follow-up after EXPLAIN resolves cleanly to the symbol or caller
    fu_self, _ = resolve_followup_question("Who calls it?", history[:1])
    assert "iter_defs" in fu_self
    fu_caller, _ = resolve_followup_question("What does its caller do?", history[:1])
    assert "enrich_defs" in fu_caller

    # 4. Overview follow-up questions are project-focused and route to OVERVIEW
    ov_chips = answer_question(graph, index, adj, "What does this project do?", root_dir=repo)["follow_up_chips"]
    assert "What are the main modules?" in ov_chips
    mod_ans = answer_question(graph, index, adj, "What are the main modules?", root_dir=repo)
    assert mod_ans["intent"] == "OVERVIEW"
    assert "package" in mod_ans["answer_summary"].lower()

def test_phase5_unsupported_premise_and_session_target(tmp_path: Path) -> None:
    repo, graph, index, adj = _load_fixture(tmp_path)
    answer = answer_question(graph, index, adj, "Why does normalize_flag use PostgreSQL?", root_dir=repo)
    assert "Could not verify" in answer["answer_summary"]
    first = answer_question(graph, index, adj, "Where is normalize_flag defined?", root_dir=repo)
    assert first["session_symbol"]["name"].endswith("normalize_flag")
    follow = answer_question(graph, index, adj, "Who calls it?", root_dir=repo,
                             session_target=first["session_symbol"]["name"])
    assert follow["intent"] == "CALLERS"
    assert follow["selected_symbol"]["name"] == "normalize_flag"

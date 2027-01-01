from pathlib import Path

from test_ask_explainer import _load_fixture

from repolens.ask.answer import answer_question


def test_followup_resolves_graph_node_id(tmp_path: Path) -> None:
    repo, graph, index, adj = _load_fixture(tmp_path)
    first = answer_question(graph, index, adj, "Where is normalize_flag defined?", root_dir=repo)
    node_id = first["selected_symbol"]["node_id"]
    follow = answer_question(graph, index, adj, "Who calls it?", root_dir=repo, session_target=node_id)
    assert follow["intent"] == "CALLERS"
    assert follow["selected_symbol"]["node_id"] == node_id
    assert follow["selected_symbol"]["qualified_name"] == first["selected_symbol"]["qualified_name"]
    assert follow["sections"]["resolved_items"]


def test_unknown_session_id_does_not_select_a_graph_node(tmp_path: Path) -> None:
    repo, graph, index, adj = _load_fixture(tmp_path)
    follow = answer_question(graph, index, adj, "Who calls it?", root_dir=repo, session_target="missing-node-id")
    assert not follow.get("selected_symbol")

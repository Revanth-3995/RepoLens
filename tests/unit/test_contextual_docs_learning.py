from pathlib import Path

from test_ask_explainer import _build_explainer_fixture

from repolens.comprehend.docs_studio import generate_studio_document
from repolens.config import IndexConfig
from repolens.learn.architecture import build_guided_learning_path
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore


def _graph(tmp_path: Path):
    repo = _build_explainer_fixture(tmp_path / "repo")
    (repo / "tutorials").mkdir()
    (repo / "tutorials" / "demo.py").write_text("def main():\n    return 1\n", encoding="utf-8")
    result = index_codebase(IndexConfig(target_path=repo, out_dir=tmp_path / "index", providers=("native",)))
    with SQLiteStore(result.db_path) as store:
        return repo, store.load_graph()


def test_function_document_uses_selected_node(tmp_path: Path) -> None:
    repo, graph = _graph(tmp_path)
    node = next(n for n in graph.nodes if n.name == "normalize_flag")
    doc = generate_studio_document(graph, doc_type="function_block", target=node.id, root_dir=repo)
    assert doc["extra"]["node_id"] == node.id
    assert node.qualified_name in doc["markdown"]
    assert doc["source_refs"][0]["start_line"] == node.start_line
    assert "## Relationships" in doc["markdown"]


def test_guided_path_prefers_production_and_tracks_next_step(tmp_path: Path) -> None:
    repo, graph = _graph(tmp_path)
    first = build_guided_learning_path(graph, root_dir=repo)
    assert first["steps"]
    assert all(s["scope"] == "production" for s in first["steps"])
    step = first["steps"][0]
    finding = {"file": step["file"], "start_line": step["start_line"], "title": "Review"}
    resumed = build_guided_learning_path(graph, root_dir=repo, studied_ids={step["node_id"]}, findings=[finding])
    assert resumed["steps"][0]["studied"] is True
    assert finding in resumed["steps"][0]["related_findings"]
    assert resumed["next_step"]["node_id"] != step["node_id"]

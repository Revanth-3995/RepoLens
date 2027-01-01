"""Source-grounded repository questions and indirect test linkage."""
from pathlib import Path

import pytest

from repolens.ask.answer import answer_question
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj


@pytest.fixture
def indexed_project(tmp_path: Path) -> tuple:
    root = tmp_path / "project"
    package = root / "sample"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "core.py").write_text(
        "def transform(value):\n    return value + 1\n\n"
        "def rank_records(records):\n"
        "    scores = {key: value * 2 for key, value in records}\n"
        "    return sorted(scores, key=scores.get, reverse=True)\n",
        encoding="utf-8",
    )
    (package / "service.py").write_text(
        "from sample.core import transform\n\n"
        "def handle(value):\n    return transform(value)\n", encoding="utf-8",
    )
    application = root / "app"
    application.mkdir()
    (application / "__init__.py").write_text("", encoding="utf-8")
    (application / "entry.py").write_text(
        "from sample.service import handle\n\ndef start():\n    return handle(1)\n",
        encoding="utf-8",
    )
    tests = root / "tests"
    tests.mkdir()
    (tests / "test_service.py").write_text(
        "from sample.service import handle\n\n"
        "def test_handle():\n    assert handle(1) == 2\n", encoding="utf-8",
    )
    result = index_codebase(IndexConfig(target_path=root, out_dir=tmp_path / "index"))
    index = RetrievalIndex.build(result.graph)
    return root, result.graph, index, FunctionGraphAdj.build(result.graph, index)


def test_indirect_test_paths_are_distinguished(indexed_project: tuple) -> None:
    root, graph, index, adjacency = indexed_project
    answer = answer_question(graph, index, adjacency, "Which tests cover transform?", root_dir=root)
    paths = answer["sections"]["resolved_test_paths"]
    assert any(p["hops"] == 2 and p["path"][0].endswith("test_handle") for p in paths)
    assert "Indirect call paths" in answer["answer_summary"]
    assert "not runtime coverage" in answer["answer_summary"]


def test_change_impact_uses_reverse_dependencies(indexed_project: tuple) -> None:
    root, graph, index, adjacency = indexed_project
    answer = answer_question(
        graph, index, adjacency, "What breaks if I modify sample/core.py?", root_dir=root
    )
    assert answer["intent"] == "IMPACT"
    impact = answer["sections"]["impact"]
    assert "sample/service.py" in impact["direct_dependants"]
    assert "runtime effects require verification" in answer["answer_summary"]
    alternate = answer_question(
        graph, index, adjacency, "What is the impact of sample/core.py?", root_dir=root
    )
    assert alternate["sections"]["impact"]["direct_dependants"] == impact["direct_dependants"]


def test_architecture_and_ranking_use_source_evidence(indexed_project: tuple) -> None:
    root, graph, index, adjacency = indexed_project
    architecture = answer_question(
        graph, index, adjacency, "Explain the architecture of this project.", root_dir=root
    )
    assert architecture["intent"] == "OVERVIEW"
    dependencies = architecture["sections"]["overview_architecture"]["dependencies"]
    assert any(d["source_directory"] == "app" and d["target_directory"] == "sample" for d in dependencies)
    ranking = answer_question(
        graph, index, adjacency, "How does rank_records sort results?", root_dir=root
    )
    evidence = ranking["sections"]["ranking_source"]
    assert any("sorted(scores" in e["text"] for e in evidence)
    assert all((root / e["file"]).is_file() for e in evidence)

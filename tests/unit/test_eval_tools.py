"""Offline unit tests for Task G baseline wrappers & PyCG mapping (recorded outputs)."""

from __future__ import annotations

from pathlib import Path

from repolens.eval.tools.ctags_wrapper import parse_ctags_json_output
from repolens.eval.tools.lizard_wrapper import parse_lizard_csv_output
from repolens.eval.tools.pycg_wrapper import map_pycg_qname_to_node_ids, parse_pycg_json_output
from repolens.eval.tools.radon_wrapper import parse_radon_json_output
from repolens.eval.tools.ripgrep_wrapper import parse_rg_json_output
from repolens.eval.tools.ts_defs_wrapper import extract_ts_defs_for_files
from repolens.graph.enums import NodeKind, Tier
from repolens.graph.ir import NodeRecord


def test_parse_rg_json_output() -> None:
    sample_ndjson = "\n".join(
        [
            '{"type":"begin","data":{"path":{"text":"pkg/app.py"}}}',
            '{"type":"match","data":{"path":{"text":"pkg\\\\app.py"},'
            '"lines":{"text":"def hello(x):\\n"},"line_number":12}}',
            '{"type":"match","data":{"path":{"text":"pkg/app.py"},'
            '"lines":{"text":"class Service:\\n"},"line_number":20}}',
            '{"type":"end","data":{}}',
        ]
    )
    syms = parse_rg_json_output(sample_ndjson)
    assert [(s.file_path, s.name, s.kind, s.start_line) for s in syms] == [
        ("pkg/app.py", "hello", "function", 12),
        ("pkg/app.py", "Service", "class", 20),
    ]


def test_parse_ctags_json_output() -> None:
    sample = "\n".join(
        [
            '{"_type":"tag","name":"Service","path":"pkg/app.py","line":5,"end":18,"kind":"class"}',
            '{"_type":"tag","name":"run","path":"pkg\\\\app.py","line":7,"end":11,"kind":"method","signature":"(self)"}',
            '{"_type":"tag","name":"ignored_var","path":"pkg/app.py","line":2,"kind":"variable"}',
        ]
    )
    syms = parse_ctags_json_output(sample)
    assert [(s.file_path, s.name, s.kind, s.start_line, s.end_line) for s in syms] == [
        ("pkg/app.py", "Service", "class", 5, 18),
        ("pkg/app.py", "run", "method", 7, 11),
    ]


def test_parse_lizard_csv_and_radon_json() -> None:
    lizard_csv = (
        '10,3,40,2,12,"foo@10-21@pkg/app.py","pkg\\app.py","foo","foo(a, b)",10,21\n'
        '5,1,20,0,5,"bar@30-34@pkg/app.py","pkg/app.py","bar","bar()",30,34\n'
    )
    liz = parse_lizard_csv_output(lizard_csv)
    assert [
        (x.file_path, x.function_name, x.start_line, x.cyclomatic, x.loc_code) for x in liz
    ] == [
        ("pkg/app.py", "foo", 10, 3, 10),
        ("pkg/app.py", "bar", 30, 1, 5),
    ]

    radon_json = """
    {
      "pkg\\\\app.py": [
        {"type": "method", "name": "save", "classname": "Repo", "lineno": 15, "complexity": 4},
        {"type": "class", "name": "Repo", "lineno": 10, "complexity": 5}
      ]
    }
    """
    rad = parse_radon_json_output(radon_json)
    assert [(x.file_path, x.function_name, x.start_line, x.cyclomatic) for x in rad] == [
        ("pkg/app.py", "Repo.save", 15, 4)
    ]


def test_extract_ts_defs_for_files() -> None:
    fixture_dir = Path("tests/fixtures/resolve/python").resolve()
    syms = extract_ts_defs_for_files(fixture_dir, ["pkg/main.py", "pkg/sub.py"])
    names = {(s.file_path, s.name, s.kind) for s in syms}
    assert ("pkg/main.py", "run_all", "function") in names
    assert ("pkg/sub.py", "ExportedService", "class") in names


def test_pycg_parser_and_node_id_mapping() -> None:
    raw_pycg = '{"pkg.main.run_all": ["pkg.sub.helper_a", "<builtin>.len"]}'
    parsed = parse_pycg_json_output(raw_pycg)
    assert parsed == {"pkg.main.run_all": ["<builtin>.len", "pkg.sub.helper_a"]}

    n1 = NodeRecord(
        id="nid_run",
        kind=NodeKind.FUNCTION,
        raw_kind="function_definition",
        name="run_all",
        qualified_name="pkg.main.run_all",
        language="python",
        file_id="f1",
        start_line=1,
        start_col=0,
        end_line=5,
        end_col=0,
        start_byte=0,
        end_byte=10,
        signature="def run_all()",
        docstring=None,
        visibility=None,
        is_test=False,
        content_hash=None,
        tier=Tier.TIER_1,
        extractor_name="python",
        extractor_version="0.1",
    )
    n2 = NodeRecord(
        id="nid_helper",
        kind=NodeKind.FUNCTION,
        raw_kind="function_definition",
        name="helper_a",
        qualified_name="pkg.sub.helper_a",
        language="python",
        file_id="f2",
        start_line=1,
        start_col=0,
        end_line=3,
        end_col=0,
        start_byte=0,
        end_byte=10,
        signature="def helper_a()",
        docstring=None,
        visibility=None,
        is_test=False,
        content_hash=None,
        tier=Tier.TIER_1,
        extractor_name="python",
        extractor_version="0.1",
    )
    by_q = {"pkg.main.run_all": [n1], "pkg.sub.helper_a": [n2]}
    assert map_pycg_qname_to_node_ids("src.pkg.main.run_all", by_q) == ["nid_run"]
    assert map_pycg_qname_to_node_ids("pkg.sub.helper_a", by_q) == ["nid_helper"]
    assert map_pycg_qname_to_node_ids("<builtin>.len", by_q) == []

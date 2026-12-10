"""Unit & property tests for Phase 7 Task A (Understand) + LearnStore + Content Packs."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from repolens.config import IndexConfig
from repolens.learn.architecture import (
    build_diagram,
    build_guided_learning_path,
    detect_technology_profile,
    infer_layers,
    trace_request_flows,
)
from repolens.learn.content import (
    get_content_stats,
    verify_content_packs,
)
from repolens.learn.explain_file import build_file_lesson, build_module_lesson
from repolens.learn.explain_function import build_class_lesson, build_function_lesson
from repolens.learn.explain_line import explain_lines
from repolens.learn.store import LearnStore
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore


def test_content_packs_verify_and_draft_badges() -> None:
    res = verify_content_packs()
    assert res["ok"], res["errors"]
    assert res["counts"]["templates"] == 7
    assert res["counts"]["rules"] >= 60
    assert res["counts"]["concepts"] >= 50
    assert res["counts"]["interview_questions"] >= 150
    stats = get_content_stats()
    assert stats["counts"]["draft_items_total"] >= 250


def test_learn_store_epoch_and_progress_roundtrip(tmp_path: Path) -> None:
    db = tmp_path / "learn.db"
    with LearnStore(db) as ls:
        assert ls.ensure_cache_epoch("g1", "c1") is True
        ls.put_cached_explanation("function", "pkg.fn", {"ok": True}, graph_hash="g1", content_hash="c1")
        assert ls.get_cached_explanation("function", "pkg.fn", graph_hash="g1", content_hash="c1") == {"ok": True}
        # Epoch change invalidates explanation cache, preserves user progress
        ls.mark_studied("function", "pkg.fn")
        assert ls.ensure_cache_epoch("g2", "c1") is True
        assert ls.get_cached_explanation("function", "pkg.fn", graph_hash="g2", content_hash="c1") is None
        assert len(ls.get_progress_summary()["studied_items"]) == 1

        # Quiz Leitner progression
        res = ls.record_quiz_answer("q1", "predict_callee", True)
        assert res["box"] == 2
        res2 = ls.record_quiz_answer("q1", "predict_callee", False)
        assert res2["box"] == 1

        exported = ls.export_progress_json()
        ls.reset_progress()
        assert ls.get_progress_summary()["studied_items"] == []
        ls.import_progress_json(exported)
        assert len(ls.get_progress_summary()["studied_items"]) == 1

        with pytest.raises(ValueError):
            ls.import_progress_json("not json")


_LANG_SAMPLES: dict[str, tuple[str, str]] = {
    "python": (
        "app.py",
        "\n".join(
            [
                "import os",
                "from pathlib import Path",
                "MAX_RETRIES = 3",
                "@staticmethod",
                "def process(items, flag=True):",
                "    total = 0",
                "    for x in items:",
                "        if x > 0:",
                "            total += x",
                "        elif x == 0:",
                "            continue",
                "        else:",
                "            break",
                "    while total > 100:",
                "        total -= 10",
                "    try:",
                "        res = helper(total)",
                "    except ValueError as err:",
                "        raise RuntimeError(err)",
                "    finally:",
                "        pass",
                "    with open('a.txt') as fh:",
                "        data = fh.read()",
                "    fn = lambda y: y + 1",
                "    assert total >= 0",
                "    # done",
                "    return data",
                "class Box:",
                "    def __init__(self, v):",
                "        self.v = v",
                "async def fetch():",
                "    val = await get_remote()",
                "    return val",
                "items_list = [1, 2, 3]",
                "mapping = {'a': 1, 'b': 2}",
                "del items_list[0]",
                "global MAX_RETRIES",
                "yield_fn = (i for i in range(3))",
                "ok = True and False",
                "s = f'val={MAX_RETRIES}'",
            ]
        ),
    ),
    "javascript": (
        "app.js",
        "\n".join(
            [
                "import fs from 'fs';",
                "const LIMIT = 10;",
                "let count = 0;",
                "function compute(items) {",
                "  for (const x of items) {",
                "    if (x > 0) { count += x; } else { continue; }",
                "  }",
                "  while (count > 50) { count -= 5; }",
                "  try { helper(count); } catch (e) { throw e; } finally { }",
                "  switch (count) { case 0: break; default: break; }",
                "  const fn = (y) => y * 2;",
                "  const arr = [1, 2, 3];",
                "  const obj = { a: 1, b: 2 };",
                "  return fn(count);",
                "}",
                "class Service { run() { return this.val; } }",
                "export default compute;",
                "// end",
            ]
        ),
    ),
    "typescript": (
        "app.ts",
        "\n".join(
            [
                "import { Request } from 'express';",
                "interface User { id: number; name: string; }",
                "type UserId = number | string;",
                "export function greet(u: User): string {",
                "  const msg = `hi ${u.name}`;",
                "  if (u.id > 0) { return msg; }",
                "  for (let i = 0; i < 3; i++) { continue; }",
                "  try { helper(u.id); } catch (err) { throw err; }",
                "  const list = [1, 2];",
                "  return 'guest';",
                "}",
                "class Repo { save(u: User): void { } }",
                "// ts end",
            ]
        ),
    ),
    "java": (
        "App.java",
        "\n".join(
            [
                "package demo;",
                "import java.util.List;",
                "public class App {",
                "  private int count = 0;",
                "  public App(int c) { this.count = c; }",
                "  public int sum(List<Integer> xs) {",
                "    int total = 0;",
                "    for (int x : xs) {",
                "      if (x > 0) { total += x; } else { continue; }",
                "    }",
                "    while (total > 100) { total -= 1; }",
                "    try { helper(total); } catch (Exception e) { throw new RuntimeException(e); }",
                "    return total;",
                "  }",
                "}",
            ]
        ),
    ),
    "go": (
        "app.go",
        "\n".join(
            [
                "package main",
                'import "fmt"',
                "type Item struct { ID int }",
                "func Sum(xs []int) int {",
                "  total := 0",
                "  for _, x := range xs {",
                "    if x > 0 { total += x } else { continue }",
                "  }",
                "  defer fmt.Println(total)",
                "  switch total { case 0: return 0; default: return total }",
                "}",
                "// end",
            ]
        ),
    ),
    "c": (
        "app.c",
        "\n".join(
            [
                "#include <stdio.h>",
                "#define MAX 10",
                "struct Node { int val; };",
                "int sum(int n) {",
                "  int total = 0;",
                "  for (int i = 0; i < n; i++) {",
                "    if (i > 0) { total += i; } else { continue; }",
                "  }",
                "  while (total > 50) { total--; }",
                "  switch (total) { case 0: break; default: break; }",
                "  return total;",
                "}",
            ]
        ),
    ),
    "cpp": (
        "app.cpp",
        "\n".join(
            [
                "#include <vector>",
                "namespace demo {",
                "class Box {",
                "public:",
                "  int val;",
                "  Box(int v) : val(v) {}",
                "  int compute(int n) {",
                "    int total = 0;",
                "    for (int i = 0; i < n; i++) {",
                "      if (i > 0) { total += i; } else { continue; }",
                "    }",
                "    try { return total; } catch (...) { throw; }",
                "  }",
                "};",
                "}",
            ]
        ),
    ),
}


@pytest.mark.parametrize("lang", sorted(_LANG_SAMPLES.keys()))
def test_line_explainer_all_7_languages_and_names_in_source(lang: str) -> None:
    rel, src = _LANG_SAMPLES[lang]
    lines = src.splitlines()
    r1 = explain_lines(None, language=lang, rel_path=rel, source_text=src, start_line=1, end_line=len(lines))
    r2 = explain_lines(None, language=lang, rel_path=rel, source_text=src, start_line=1, end_line=len(lines))
    assert r1 == r2  # Deterministic
    assert r1["fallback_rate"] < 0.20  # Small snippets stay well-covered
    for item in r1["lines"]:
        if item["is_blank"]:
            continue
        assert item["narration"].strip()
        assert item["label"] == "EXTRACTED_FACT"
        # Property: every reported read/write variable appears in source line
        for var in item["reads"] + item["writes"]:
            assert re.search(rf"\b{re.escape(var)}\b", item["source_line"])


def test_understand_function_class_file_module_and_architecture(tmp_path: Path) -> None:
    proj = tmp_path / "sample_proj"
    (proj / "routes").mkdir(parents=True)
    (proj / "services").mkdir(parents=True)
    (proj / "tests").mkdir(parents=True)
    (proj / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")
    (proj / "requirements.txt").write_text("flask==3.0.0\nsqlite3\n", encoding="utf-8")
    (proj / "routes" / "api.py").write_text(
        '''from flask import Flask
from services.calc import compute_total

app = Flask(__name__)

@app.get("/total")
def get_total(x: int = 1):
    """Handle /total route."""
    return compute_total(x)
''',
        encoding="utf-8",
    )
    (proj / "services" / "calc.py").write_text(
        '''class Calculator:
    def __init__(self, base: int):
        self.base = base

    def add(self, n: int) -> int:
        return self.base + n

def compute_total(x: int, unused_flag: bool = False) -> int:
    if x < 0:
        return 0
    print(x)
    return Calculator(10).add(x)
''',
        encoding="utf-8",
    )
    (proj / "tests" / "test_calc.py").write_text(
        "from services.calc import compute_total\ndef test_compute():\n    assert compute_total(2) == 12\n",
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    res = index_codebase(IndexConfig(target_path=proj, out_dir=out_dir))
    with SQLiteStore(res.db_path) as st:
        g = st.load_graph()

    fn_lesson = build_function_lesson(g, target="compute_total", root_dir=proj)
    assert fn_lesson["identity"]["name"] == "compute_total"
    assert any(p["name"] == "unused_flag" and p.get("unused") for p in fn_lesson["inputs"])
    assert len(fn_lesson["outputs"]["returns"]) >= 2
    assert any(se["category"] == "logging" for se in fn_lesson["side_effects"])

    cls_lesson = build_class_lesson(g, target="Calculator", root_dir=proj)
    assert cls_lesson["name"] == "Calculator"
    assert len(cls_lesson["methods"]) >= 2

    file_lesson = build_file_lesson(g, target="routes/api.py", root_dir=proj)
    assert len(file_lesson["roles"]) >= 1

    mod_lesson = build_module_lesson(g, target="services")
    assert mod_lesson["file_count"] >= 1

    tech = detect_technology_profile(g, root_dir=proj)
    assert any(fw["name"] == "flask" for fw in tech["detected_libraries"])
    flows = trace_request_flows(g, root_dir=proj)
    assert len(flows["flows"]) >= 1
    layers = infer_layers(g)
    assert "presentation_api" in layers["layers"]

    for kind in ("layers", "flow", "classes", "cycles", "er"):
        diag = build_diagram(g, kind=kind, root_dir=proj)
        assert "<svg" in diag["svg"]
        assert diag["mermaid"].strip()

    gp = build_guided_learning_path(g, root_dir=proj)
    assert len(gp["steps"]) >= 3

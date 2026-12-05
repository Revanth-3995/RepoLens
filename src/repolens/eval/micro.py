"""PyCG micro-benchmark evaluation comparing native, naive_name, and PyCG (Task H2)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from repolens.config import IndexConfig
from repolens.eval.metrics import precision_recall_f1
from repolens.eval.tools.pycg_wrapper import detect_pycg_availability, run_pycg_callgraph
from repolens.graph.enums import EdgeKind, EdgeStatus
from repolens.pipeline import index_codebase

MICRO_CATEGORIES: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "direct_calls": (
        "def callee():\n    return 1\ndef caller():\n    return callee()\n",
        [("direct_calls.caller", "direct_calls.callee")],
    ),
    "arguments": (
        "def target(x):\n    return x + 1\ndef apply(fn, v):\n    return fn(v)\n"
        "def caller():\n    return apply(target, 5)\n",
        [
            ("arguments.caller", "arguments.apply"),
            ("arguments.apply", "arguments.target"),
        ],
    ),
    "assignments": (
        "def impl():\n    return 42\ndef caller():\n    alias = impl\n    return alias()\n",
        [("assignments.caller", "assignments.impl")],
    ),
    "builtins": (
        "def caller(xs):\n    return len(xs) + sum(xs)\n",
        [],
    ),
    "classes": (
        "class Box:\n    def get(self):\n        return 1\n"
        "def caller():\n    b = Box()\n    return b.get()\n",
        [("classes.caller", "classes.Box"), ("classes.caller", "classes.Box.get")],
    ),
    "decorators": (
        "def wrap(f):\n    return f\n@wrap\ndef work():\n    return 7\n"
        "def caller():\n    return work()\n",
        [("decorators.caller", "decorators.work")],
    ),
    "dicts": (
        "def on_a():\n    return 1\n"
        "def caller(k):\n    table = {'a': on_a}\n    return table[k]()\n",
        [("dicts.caller", "dicts.on_a")],
    ),
    "imports": (
        "from direct_calls import callee\ndef caller():\n    return callee()\n",
        [("imports.caller", "direct_calls.callee")],
    ),
    "inheritance": (
        "class Base:\n    def run(self):\n        return 1\n"
        "class Child(Base):\n    def run(self):\n        return super().run()\n",
        [("inheritance.Child.run", "inheritance.Base.run")],
    ),
    "lambdas": (
        "def caller():\n    fn = lambda x: x + 1\n    return fn(2)\n",
        [],
    ),
    "mro": (
        "class A:\n    def ping(self):\n        return 1\n"
        "class B(A):\n    pass\n"
        "class C(B):\n    def use(self):\n        return self.ping()\n",
        [("mro.C.use", "mro.A.ping")],
    ),
    "nested_functions": (
        "def outer():\n    def inner():\n        return 3\n    return inner()\n",
        [("nested_functions.outer", "nested_functions.outer.inner")],
    ),
    "returns": (
        "class Maker:\n    def build(self):\n        return 9\n"
        "def make_maker() -> Maker:\n    return Maker()\n"
        "def caller():\n    m = make_maker()\n    return m.build()\n",
        [
            ("returns.make_maker", "returns.Maker"),
            ("returns.caller", "returns.make_maker"),
            ("returns.caller", "returns.Maker.build"),
        ],
    ),
}


def materialize_pycg_micro_suite(root: Path) -> Path:
    """Create deterministic offline Python micro-benchmark fixture + ground_truth.json."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "__init__.py").write_text("", encoding="utf-8")
    gt: dict[str, list[list[str]]] = {}
    for cat, (src, edges) in sorted(MICRO_CATEGORIES.items()):
        (root / f"{cat}.py").write_text(src, encoding="utf-8")
        gt[cat] = [[s, d] for s, d in edges]
    (root / "ground_truth.json").write_text(
        json.dumps(gt, indent=2, sort_keys=True), encoding="utf-8"
    )
    return root


def _norm_qname(q: str) -> str:
    return q.replace("\\", ".").replace("/", ".").removeprefix("pycg_micro.")


def run_eval_pycg_micro(
    *,
    micro_dir: Path = Path("tests/fixtures/pycg_micro"),
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Run RepoLens `native`, `naive_name`, and external `PyCG` on the micro-benchmark suite."""
    micro_dir = micro_dir.resolve()
    materialize_pycg_micro_suite(micro_dir)
    gt: dict[str, list[tuple[str, str]]] = {
        k: [(a, b) for a, b in v]
        for k, v in json.loads(
            (micro_dir / "ground_truth.json").read_text(encoding="utf-8")
        ).items()
    }

    with tempfile.TemporaryDirectory(prefix="rl_pycg_micro_") as td:
        tmp = Path(td)
        res = index_codebase(
            IndexConfig(
                target_path=micro_dir,
                out_dir=tmp / "repolens",
                providers=("native", "naive_name"),
            )
        )
        nodes_by_id = {n.id: n for n in res.graph.nodes}

        # Collect predicted call pairs per provider (native & naive_name)
        by_provider_pairs: dict[str, dict[str, set[tuple[str, str]]]] = {
            "native": {k: set() for k in gt},
            "naive_name": {k: set() for k in gt},
        }
        edges_by_id = {e.id: e for e in res.graph.edges}
        for r in res.graph.edge_resolutions:
            if r.provider not in by_provider_pairs:
                continue
            edge = edges_by_id.get(r.edge_id)
            if edge is None or edge.kind != EdgeKind.CALLS:
                continue
            if r.status != EdgeStatus.RESOLVED or r.dst is None:
                continue
            src_n = nodes_by_id.get(edge.src)
            dst_n = nodes_by_id.get(r.dst)
            if src_n is None or dst_n is None:
                continue
            cat = _norm_qname(src_n.qualified_name).split(".", 1)[0]
            if cat in gt:
                by_provider_pairs[r.provider][cat].add(
                    (_norm_qname(src_n.qualified_name), _norm_qname(dst_n.qualified_name))
                )

        # Also run external PyCG CLI on micro_dir
        avail = detect_pycg_availability()
        py_files = [f"{cat}.py" for cat in sorted(gt)]
        if avail.available:
            pycg_calls, _, _ = run_pycg_callgraph(micro_dir, py_files, package_root=micro_dir)
            by_provider_pairs["pycg"] = {k: set() for k in gt}
            for c in pycg_calls:
                if not c.dst_qname or c.dst_qname.startswith("<"):
                    continue
                sq = _norm_qname(c.src_qname)
                dq = _norm_qname(c.dst_qname)
                cat = sq.split(".", 1)[0]
                if cat in gt:
                    by_provider_pairs["pycg"][cat].add((sq, dq))

    per_category: dict[str, dict[str, dict[str, float]]] = {}
    totals: dict[str, dict[str, int]] = {p: {"tp": 0, "fp": 0, "fn": 0} for p in by_provider_pairs}
    for cat, expected_list in sorted(gt.items()):
        expected = set(expected_list)
        per_category[cat] = {}
        for pname, cats_map in sorted(by_provider_pairs.items()):
            pred = cats_map.get(cat, set())
            tp = len(pred & expected)
            fp = len(pred - expected)
            fn = len(expected - pred)
            totals[pname]["tp"] += tp
            totals[pname]["fp"] += fp
            totals[pname]["fn"] += fn
            per_category[cat][pname] = precision_recall_f1(tp, fp, fn)

    overall = {
        pname: precision_recall_f1(v["tp"], v["fp"], v["fn"]) for pname, v in sorted(totals.items())
    }
    payload = {
        "micro_dir": str(micro_dir),
        "pycg_available": avail.available,
        "categories": sorted(gt),
        "overall": overall,
        "per_category": per_category,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return payload

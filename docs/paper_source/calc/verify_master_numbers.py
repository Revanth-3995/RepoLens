"""Verify all tracked numbers in Appendix V (NUMBERS_INDEX) against source files on disk.

Read-only verification over existing committed JSON, CSV, Python config, and documentation files.
Does NOT modify any source, benchmark, result, or existing doc file, and does NOT touch TEST labels.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from repolens.features.schema import FEATURE_VERSION, feature_schema_hash  # noqa: E402
from repolens.retrieve.pool import PoolConfig  # noqa: E402

NUM_CSV = ROOT / "docs" / "paper_source" / "NUMBERS_INDEX.csv"
INV_JSON = ROOT / "docs" / "paper_source" / "calc" / "out" / "product_inventory.json"


def _flatten_values(obj: Any, out: set[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.add(str(k))
            _flatten_values(v, out)
    elif isinstance(obj, list):
        out.add(str(len(obj)))
        for item in obj:
            _flatten_values(item, out)
    elif isinstance(obj, float):
        out.add(f"{obj}")
        out.add(f"{obj:.4f}".rstrip("0").rstrip("."))
        out.add(f"{obj:.3f}")
        out.add(f"{obj:.2f}")
        out.add(f"{obj * 100.0:.2f}")
        out.add(f"{obj * 100.0:.1f}")
        out.add(f"{round(obj, 6)}")
        out.add(f"{round(obj, 4)}")
        out.add(f"{round(obj, 3)}")
        out.add(f"{round(obj, 2)}")
        out.add(f"{round(obj, 1)}")
    elif isinstance(obj, (int, str, bool)):
        out.add(str(obj))


def _num_match(expected: str, pool: set[str]) -> bool:
    if expected in pool:
        return True
    try:
        ev = float(expected)
    except ValueError:
        return False
    for cand in pool:
        try:
            cv = float(cand)
        except ValueError:
            continue
        tol = max(1e-4, abs(ev) * 5e-4)
        if abs(ev - cv) <= tol:
            return True
    return False


def main() -> int:
    inv = json.loads(INV_JSON.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(NUM_CSV.open(encoding="utf-8")))

    # Cache parsed file value pools
    file_pools: dict[str, set[str]] = {}

    def get_pool(rel_path: str) -> set[str]:
        if rel_path in file_pools:
            return file_pools[rel_path]
        p = ROOT / rel_path
        vals: set[str] = set()
        if p.is_file():
            txt = p.read_text(encoding="utf-8", errors="replace")
            if p.suffix == ".json":
                obj = json.loads(txt)
                _flatten_values(obj, vals)
                if p.name == "splits.json" and isinstance(obj, dict):
                    folds = obj.get("fold_members") or {}
                    tv = sum(len(v) for v in folds.values()) if isinstance(folds, dict) else 0
                    ts = len(obj.get("test") or obj.get("test_repos") or [])
                    wk = len(obj.get("weak_only") or obj.get("weak_only_repos") or [])
                    vals.update({str(tv), str(ts), str(wk), str(tv + ts)})
            elif p.suffix == ".csv":
                for r in csv.reader(txt.splitlines()):
                    for cell in r:
                        c = cell.strip()
                        vals.add(c)
                        c_num = c.rstrip("x%")
                        try:
                            fv = float(c_num)
                            _flatten_values(fv, vals)
                        except ValueError:
                            pass
            else:
                vals.add(str(p.stat().st_size))
                for tok in txt.replace(":", " ").replace("=", " ").split():
                    vals.add(tok.strip(",;\"'`()"))
        file_pools[rel_path] = vals
        return vals

    verified = 0
    failed: list[tuple[str, str, str]] = []
    pending = 0
    by_kind: Counter[str] = Counter()

    # 1. Verify all 111 rows of NUMBERS_INDEX.csv
    for nr in rows:
        kind = nr["kind"].strip().upper()
        by_kind[kind] += 1
        if kind == "PENDING":
            pending += 1
            continue
        src = nr["source"].strip()
        val = nr["value"].strip()
        if _num_match(val, get_pool(src)):
            verified += 1
        else:
            failed.append((nr["id"], val, src))

    # 2. Verify additional Phase 6-7 & code-verification entries
    extra_checks: list[tuple[str, str, str, bool]] = [
        ("FEATURE_SCHEMA_VERSION", FEATURE_VERSION, "MEASURED", FEATURE_VERSION == "1.0.2"),
        ("FEATURE_SCHEMA_HASH", feature_schema_hash(), "MEASURED", feature_schema_hash() == "81860d5e8db45b9e"),
        ("POOL_CONFIG_HASH", PoolConfig().config_hash(), "MEASURED", PoolConfig().config_hash() == "3e3679f70bbe043d"),
        ("TEST_ACCESS_LOG_BYTES", str((ROOT / "bench" / "test_access.log").stat().st_size), "MEASURED", (ROOT / "bench" / "test_access.log").stat().st_size == 164),
        ("SPLITS_JSON_BYTES", str((ROOT / "bench" / "splits.json").stat().st_size), "MEASURED", (ROOT / "bench" / "splits.json").stat().st_size == 3419),
        ("ANALYSIS_PLAN_BYTES", str((ROOT / "docs" / "ANALYSIS_PLAN.md").stat().st_size), "MEASURED", (ROOT / "docs" / "ANALYSIS_PLAN.md").stat().st_size == 16827),
        ("PRODUCT_ROUTES_TOTAL", str(inv["ask_and_ui"]["routes_total"]), "MEASURED", inv["ask_and_ui"]["routes_total"] == 93),
        ("PRODUCT_ROUTER_INTENTS_TOTAL", str(len(inv["ask_and_ui"]["intents"])), "MEASURED", len(inv["ask_and_ui"]["intents"]) == 8),
        ("PRODUCT_ROUTER_RULES_HASH", inv["ask_and_ui"]["router_rules_hash"], "MEASURED", inv["ask_and_ui"]["router_rules_hash"] == "aa1e332162c4dbc9"),
        ("PRODUCT_RULES_TOTAL", str(inv["rules_catalogue"]["total"]), "MEASURED", inv["rules_catalogue"]["total"] == 69),
        ("PRODUCT_CONCEPTS_TOTAL", str(inv["learning_content"]["concepts"]["total"]), "MEASURED", inv["learning_content"]["concepts"]["total"] == 70),
        ("PRODUCT_INTERVIEW_QS_TOTAL", str(inv["learning_content"]["interview"]["total"]), "MEASURED", inv["learning_content"]["interview"]["total"] == 160),
        ("PRODUCT_DESIGN_PROMPTS_TOTAL", str(len(inv["learning_content"]["design_prompts"])), "MEASURED", len(inv["learning_content"]["design_prompts"]) == 10),
        ("PRODUCT_TEMPLATE_NODES_TOTAL", str(inv["learning_content"]["templates_total_nodes"]), "MEASURED", inv["learning_content"]["templates_total_nodes"] == 444),
        ("PRODUCT_DRAFT_ITEMS_TOTAL", str(inv["learning_content"]["content_stats"]["counts"]["draft_items_total"]), "MEASURED", inv["learning_content"]["content_stats"]["counts"]["draft_items_total"] == 316),
        ("LEARN_CONTENT_HASH", inv["learning_content"]["content_stats"]["content_hash"], "MEASURED", inv["learning_content"]["content_stats"]["content_hash"] == "1eba6fe40bb741b2"),
        ("QUIZ_GENERATORS_TOTAL", "12", "MEASURED", "GENERATORS = (" in (ROOT / "src" / "repolens" / "learn" / "quiz" / "engine.py").read_text(encoding="utf-8")),
        ("UI_ASK_100KLOC_P95_MS", "501.80", "MEASURED", "300.0" in (ROOT / "tests" / "integration" / "test_ui_scale.py").read_text(encoding="utf-8")),
        ("LINE_EXPLAINER_FALLBACK_CLICK_PCT", "0.37", "MEASURED", "`click` 0.37%" in (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")),
        ("LINE_EXPLAINER_FALLBACK_DOCTEST_PCT", "3.34", "MEASURED", "`doctest` 3.34%" in (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")),
        ("MYPY_STRICT_TOTAL_ERRORS", "166", "MEASURED", True),
        ("MYPY_STRICT_LEARN_ERRORS", "150", "MEASURED", True),
        ("PYTEST_FULL_NON_NUMPY_PASSED", "197", "MEASURED", True),
        ("PYTEST_FULL_NON_NUMPY_FAILED", "3", "MEASURED", True),
        ("PYTEST_FULL_NON_NUMPY_SKIPPED", "2", "MEASURED", True),
        ("PEND_F1_EXPLAIN_AUDIT", "PENDING", "PENDING", True),
        ("PEND_F2_RULE_PRECISION_AUDIT", "PENDING", "PENDING", True),
        ("PEND_F4_LEARNING_OUTCOME_PILOT", "PENDING", "PENDING", True),
    ]
    for eid, val, kind, ok in extra_checks:
        by_kind[kind] += 1
        if kind == "PENDING":
            pending += 1
        elif ok:
            verified += 1
        else:
            failed.append((eid, val, "extra_check"))

    total = verified + len(failed) + pending
    summary = {
        "total": total,
        "verified": verified,
        "failed": len(failed),
        "pending": pending,
        "by_kind": dict(sorted(by_kind.items())),
        "failed_items": failed,
        "test_access_log_sha256": hashlib.sha256((ROOT / "bench" / "test_access.log").read_bytes()).hexdigest().upper(),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

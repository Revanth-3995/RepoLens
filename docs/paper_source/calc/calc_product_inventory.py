"""Deterministic inventory & summary calculator for RepoLens Phases 1-7 and Transformation.

Outputs `docs/paper_source/calc/out/product_inventory.json` using stdlib + PyYAML only,
with zero timestamps or nondeterministic ordering so repeat runs are SHA-256 identical.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from repolens.ask.router import load_router_rules, router_rules_hash
from repolens.features.schema import FEATURE_VERSION, feature_schema_hash
from repolens.learn.content import (
    compute_learn_content_hash,
    get_content_stats,
    load_all_rules,
    load_concept_notes,
    load_interview_bank,
    load_line_templates,
    load_yaml_pack,
)
from repolens.retrieve.pool import PoolConfig

ROOT = Path(__file__).resolve().parents[3]
OUT_JSON = Path(__file__).resolve().parent / "out" / "product_inventory.json"

_TEXT_EXTS = frozenset(
    {".py", ".js", ".css", ".html", ".yaml", ".yml", ".md", ".json", ".scm", ".txt"}
)


def _sha256_info(rel_path: str) -> dict[str, Any]:
    fp = ROOT / rel_path
    if not fp.is_file():
        return {"path": rel_path, "present": False, "size_bytes": 0, "sha256": None}
    data = fp.read_bytes()
    return {
        "path": rel_path,
        "present": True,
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def _package_layout() -> dict[str, Any]:
    src_root = ROOT / "src" / "repolens"
    pkgs: dict[str, dict[str, int]] = {}
    for fp in sorted(src_root.rglob("*")):
        if not fp.is_file() or "__pycache__" in fp.parts:
            continue
        rel = fp.relative_to(src_root)
        top = rel.parts[0] if len(rel.parts) > 1 else "(root)"
        if top == "demo_repo":
            continue
        lines = (
            len(fp.read_text(encoding="utf-8", errors="replace").splitlines())
            if fp.suffix in _TEXT_EXTS
            else 0
        )
        rec = pkgs.setdefault(top, {"files": 0, "py_files": 0, "lines": 0, "py_lines": 0})
        rec["files"] += 1
        rec["lines"] += lines
        if fp.suffix == ".py":
            rec["py_files"] += 1
            rec["py_lines"] += lines
    totals = {
        "packages": len(pkgs),
        "files": sum(v["files"] for v in pkgs.values()),
        "py_files": sum(v["py_files"] for v in pkgs.values()),
        "lines": sum(v["lines"] for v in pkgs.values()),
        "py_lines": sum(v["py_lines"] for v in pkgs.values()),
    }
    return {"by_package": dict(sorted(pkgs.items())), "totals": totals}


def _test_inventory() -> dict[str, Any]:
    troot = ROOT / "tests"
    unit_files = sorted((troot / "unit").glob("test_*.py"))
    integ_files = sorted((troot / "integration").glob("test_*.py"))
    return {
        "unit_test_files": len(unit_files),
        "integration_test_files": len(integ_files),
        "total_test_files": len(unit_files) + len(integ_files),
        "unit_names": [p.name for p in unit_files],
        "integration_names": [p.name for p in integ_files],
    }


def _rules_catalogue() -> dict[str, Any]:
    rules = load_all_rules()
    rows: list[dict[str, Any]] = []
    by_cat: Counter[str] = Counter()
    by_sev: Counter[str] = Counter()
    by_conf: Counter[str] = Counter()
    by_det: Counter[str] = Counter()
    for r in rules:
        cat = str(r.get("category", ""))
        sev = str(r.get("severity", ""))
        conf = str(r.get("confidence", ""))
        det_kind = str((r.get("detector") or {}).get("kind", ""))
        by_cat[cat] += 1
        by_sev[sev] += 1
        by_conf[conf] += 1
        by_det[det_kind] += 1
        rows.append(
            {
                "id": str(r.get("id", "")),
                "title": str(r.get("title", "")),
                "category": cat,
                "severity": sev,
                "confidence": conf,
                "languages": list(r.get("languages", [])),
                "detector_kind": det_kind,
                "status": str(r.get("status", "draft-needs-review")),
                "source_file": str(r.get("_source_file", "")),
            }
        )
    return {
        "total": len(rows),
        "by_category": dict(sorted(by_cat.items())),
        "by_severity": dict(sorted(by_sev.items())),
        "by_confidence": dict(sorted(by_conf.items())),
        "by_detector_kind": dict(sorted(by_det.items())),
        "rules": rows,
    }


def _interview_and_concepts() -> dict[str, Any]:
    iqs = load_interview_bank()
    by_cat = Counter(str(q.get("category", "")) for q in iqs)
    by_diff = Counter(str(q.get("difficulty", "")) for q in iqs)
    by_prem = Counter(str(q.get("requires_premise", "")) for q in iqs)
    notes = load_concept_notes()
    tag_cnt: Counter[str] = Counter()
    for n in notes:
        for t in n.tags:
            tag_cnt[t] += 1

    tpls: dict[str, Any] = {}
    for lg in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
        d, h = load_line_templates(lg)
        tpls[lg] = {
            "nodes": len(d.get("nodes", {})),
            "hash": h,
            "status": str(d.get("status", "draft-needs-review")),
        }

    dp = load_yaml_pack("design_prompts.yaml")
    se = load_yaml_pack("side_effects.yaml")
    pkgs = load_yaml_pack("packages.yaml")
    verbs = load_yaml_pack("verbs.yaml")
    glossary = load_yaml_pack("glossary.yaml")

    return {
        "content_stats": get_content_stats(),
        "templates": tpls,
        "templates_total_nodes": sum(v["nodes"] for v in tpls.values()),
        "interview": {
            "total": len(iqs),
            "by_category": dict(sorted(by_cat.items())),
            "by_difficulty": dict(sorted(by_diff.items())),
            "by_premise": dict(sorted(by_prem.items())),
        },
        "concepts": {
            "total": len(notes),
            "by_tag": dict(sorted(tag_cnt.items())),
            "items": [
                {
                    "id": n.id,
                    "title": n.title,
                    "tags": n.tags,
                    "prerequisites": n.prerequisites,
                    "related": n.related,
                    "status": n.status,
                    "source_file": n.source_file,
                }
                for n in notes
            ],
        },
        "design_prompts": [
            {
                "id": str(p.get("id", "")),
                "title": str(p.get("title", "")),
                "building_blocks": list(p.get("building_blocks", [])),
                "status": str(p.get("status", dp.get("status", "draft-needs-review"))),
            }
            for p in dp.get("prompts", [])
            if isinstance(p, dict)
        ],
        "auxiliary_counts": {
            "side_effect_categories": len(se.get("categories", {}) or {}),
            "curated_packages": len(pkgs.get("packages", {}) or {}),
            "naming_verbs": len(verbs.get("verbs", {}) or {}),
            "glossary_terms": len(glossary.get("terms", {}) or glossary.get("items", {}) or {}),
        },
    }


def _router_and_routes() -> dict[str, Any]:
    rules, rhash = load_router_rules()
    intents_out: list[dict[str, Any]] = []
    for it in sorted(rules.get("intents", []), key=lambda x: int(x.get("priority", 999))):
        subs = []
        if "sub_intents" in it:
            subs = [str(s["sub"]) for s in it["sub_intents"]]
            pcount = sum(len(s.get("patterns", [])) for s in it["sub_intents"])
        elif "sub_patterns" in it:
            subs = [str(s["sub"]) for s in it["sub_patterns"]]
            pcount = sum(len(s.get("patterns", [])) for s in it["sub_patterns"])
        else:
            pcount = len(it.get("patterns", []))
        intents_out.append(
            {
                "name": str(it["name"]),
                "priority": int(it["priority"]),
                "sub_intents": subs,
                "pattern_count": pcount,
            }
        )

    srv = (ROOT / "src" / "repolens" / "ui" / "server.py").read_text(encoding="utf-8")
    raw_routes = re.findall(r'@app\.(get|post|patch|delete)\("([^"]+)"', srv)
    routes = [{"method": m.upper(), "path": p} for m, p in raw_routes]

    static_files = {}
    sdir = ROOT / "src" / "repolens" / "ui" / "static"
    for fp in sorted(sdir.iterdir()):
        if fp.is_file():
            static_files[fp.name] = {
                "bytes": fp.stat().st_size,
                "lines": len(fp.read_text(encoding="utf-8", errors="replace").splitlines()),
            }

    return {
        "router_rules_version": str(rules.get("version", "")),
        "router_rules_hash": rhash,
        "intents": intents_out,
        "routes_total": len(routes),
        "routes": routes,
        "static_assets": static_files,
    }


def _media_inventory() -> dict[str, Any]:
    def _scan(rel_dir: str) -> list[dict[str, Any]]:
        d = ROOT / rel_dir
        if not d.is_dir():
            return []
        return [
            {
                "path": p.relative_to(ROOT).as_posix(),
                "bytes": p.stat().st_size,
            }
            for p in sorted(d.rglob("*"))
            if p.is_file()
        ]

    return {
        "docs_img": _scan("docs/img"),
        "paper_figures": _scan("paper/figures"),
        "phase2_figures": _scan("results/phase2/figures"),
        "phase4_figures": _scan("results/phase4/figures"),
        "calc_figures": _scan("docs/paper_source/calc/out/figures"),
    }


def main() -> None:
    payload = {
        "hashes": {
            "feature_version": FEATURE_VERSION,
            "feature_schema_hash": feature_schema_hash(),
            "pool_config_hash": PoolConfig().config_hash(),
            "router_rules_hash": router_rules_hash(),
            "learn_content_hash": compute_learn_content_hash(),
            "files": {
                "bench/test_access.log": _sha256_info("bench/test_access.log"),
                "bench/splits.json": _sha256_info("bench/splits.json"),
                "bench/FROZEN.lock": _sha256_info("bench/FROZEN.lock"),
                "docs/ANALYSIS_PLAN.md": _sha256_info("docs/ANALYSIS_PLAN.md"),
                "results/phase6/frozen_baseline.json": _sha256_info("results/phase6/frozen_baseline.json"),
            },
        },
        "package_layout": _package_layout(),
        "test_inventory": _test_inventory(),
        "rules_catalogue": _rules_catalogue(),
        "learning_content": _interview_and_concepts(),
        "ask_and_ui": _router_and_routes(),
        "media_inventory": _media_inventory(),
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    digest = hashlib.sha256(OUT_JSON.read_bytes()).hexdigest()
    print(f"WROTE {OUT_JSON} sha256={digest}")


if __name__ == "__main__":
    main()

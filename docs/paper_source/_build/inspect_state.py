"""Inspect current repository layout, content packs, rules, routes, and schemas."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from repolens.ask.router import router_rules_hash
from repolens.learn.content import (
    get_content_stats,
    load_all_rules,
    load_concept_notes,
    load_interview_bank,
    load_line_templates,
    load_yaml_pack,
)

ROOT = Path(__file__).resolve().parents[3]

stats = get_content_stats()
print("CONTENT_STATS:", json.dumps(stats, indent=2))
print("ROUTER_RULES_HASH:", router_rules_hash())

rules = load_all_rules()
print("RULES_COUNT:", len(rules))
print("RULES_BY_CAT:", dict(Counter(r.get("category") for r in rules)))
print("RULES_BY_SEV:", dict(Counter(r.get("severity") for r in rules)))
print("RULES_BY_CONF:", dict(Counter(r.get("confidence") for r in rules)))
print("RULES_BY_STATUS:", dict(Counter(r.get("status") for r in rules)))

iqs = load_interview_bank()
print("INTERVIEW_COUNT:", len(iqs))
print("INTERVIEW_BY_CAT:", dict(Counter(q.get("category") for q in iqs)))
print("INTERVIEW_BY_DIFF:", dict(Counter(q.get("difficulty") for q in iqs)))
print("INTERVIEW_BY_PREM:", dict(Counter(q.get("requires_premise") for q in iqs)))
print("INTERVIEW_BY_STATUS:", dict(Counter(q.get("status") for q in iqs)))

notes = load_concept_notes()
print("CONCEPT_NOTES_COUNT:", len(notes))
print("CONCEPT_STATUS:", dict(Counter(n.status for n in notes)))
tag_cnt: Counter[str] = Counter()
for n in notes:
    for t in n.tags:
        tag_cnt[t] += 1
print("CONCEPT_TOP_TAGS:", dict(tag_cnt.most_common(20)))

tpl_counts = {}
for lg in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
    d, h = load_line_templates(lg)
    tpl_counts[lg] = {"nodes": len(d.get("nodes", {})), "hash": h, "status": d.get("status")}
print("TEMPLATES:", json.dumps(tpl_counts, indent=2))

dp = load_yaml_pack("design_prompts.yaml")
print("DESIGN_PROMPTS:", len(dp.get("prompts", [])), "status:", dp.get("status"))

srv = (ROOT / "src" / "repolens" / "ui" / "server.py").read_text(encoding="utf-8")
routes = re.findall(r'@app\.(get|post|patch|delete)\("([^"]+)"', srv)
print("ROUTES_COUNT:", len(routes))
for m, p in routes:
    print(f"  {m.upper():6s} {p}")

# Package line counts excluding __pycache__ and demo_repo
src_root = ROOT / "src" / "repolens"
pkg_stats = {}
for fp in sorted(src_root.rglob("*")):
    if not fp.is_file() or "__pycache__" in fp.parts:
        continue
    rel = fp.relative_to(src_root)
    top = rel.parts[0] if len(rel.parts) > 1 else "(root)"
    if top == "demo_repo":
        continue
    lines = len(fp.read_text(encoding="utf-8", errors="replace").splitlines()) if fp.suffix in (".py", ".js", ".css", ".html", ".yaml", ".yml", ".md", ".json", ".scm", ".txt") else 0
    s = pkg_stats.setdefault(top, {"files": 0, "py_files": 0, "lines": 0, "py_lines": 0})
    s["files"] += 1
    s["lines"] += lines
    if fp.suffix == ".py":
        s["py_files"] += 1
        s["py_lines"] += lines
print("PKG_STATS:", json.dumps(pkg_stats, indent=2))

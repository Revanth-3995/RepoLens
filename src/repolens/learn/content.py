"""Versioned, hashed content pack loader and validator (`repolens content verify|stats`)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

LEARN_DATA_DIR = Path(__file__).resolve().parent / "data"
ALLOWED_REVIEW_STATUSES = frozenset({"draft-needs-review", "reviewed"})


@dataclass(frozen=True, slots=True)
class ConceptNote:
    """One curated Markdown concept note parsed from `data/concepts/*.md`."""

    id: str
    title: str
    status: str
    reviewed_by: list[str]
    prerequisites: list[str]
    related: list[str]
    tags: list[str]
    detectors: list[str]
    body_markdown: str
    source_file: str


def compute_learn_content_hash(data_dir: Path = LEARN_DATA_DIR) -> str:
    """Compute canonical 16-char SHA-256 hash over all files in `learn/data/`."""
    if not data_dir.is_dir():
        return "0" * 16
    h = hashlib.sha256()
    for fp in sorted(p for p in data_dir.rglob("*") if p.is_file()):
        rel = fp.relative_to(data_dir).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(fp.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()[:16]


def _parse_front_matter(raw_text: str, rel_name: str) -> tuple[dict[str, Any], str]:
    lines = raw_text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{rel_name}: missing YAML front-matter opening '---'")
    end_idx = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx == -1:
        raise ValueError(f"{rel_name}: missing YAML front-matter closing '---'")
    fm_raw = "\n".join(lines[1:end_idx])
    fm = yaml.safe_load(fm_raw)
    if not isinstance(fm, dict):
        raise ValueError(f"{rel_name}: front-matter must be a mapping")
    body = "\n".join(lines[end_idx + 1 :]).strip()
    return dict(fm), body


@lru_cache(maxsize=4)
def load_line_templates(lang: str, data_dir: Path = LEARN_DATA_DIR) -> tuple[dict[str, Any], str]:
    """Load per-language line narration templates and return `(data, sha256_16)`."""
    fp = data_dir / "templates" / f"{lang.lower()}.yaml"
    if not fp.is_file():
        return {"version": "1.0.0", "language": lang, "status": "draft-needs-review", "reviewed_by": [], "nodes": {}}, "missing"
    raw = fp.read_bytes()
    data = yaml.safe_load(raw.decode("utf-8")) or {}
    return dict(data), hashlib.sha256(raw).hexdigest()[:16]


@lru_cache(maxsize=2)
def load_yaml_pack(rel_path: str, data_dir: Path = LEARN_DATA_DIR) -> dict[str, Any]:
    fp = data_dir / rel_path
    if not fp.is_file():
        return {}
    data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
    return dict(data) if isinstance(data, dict) else {"items": data}


def load_all_rules(data_dir: Path = LEARN_DATA_DIR) -> list[dict[str, Any]]:
    """Load all declarative Improve rules from `data/rules/*.yaml` deterministically."""
    rdir = data_dir / "rules"
    if not rdir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for fp in sorted(rdir.glob("*.yaml")):
        raw = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        for item in raw.get("rules", []):
            if isinstance(item, dict):
                rec = dict(item)
                rec.setdefault("status", raw.get("status", "draft-needs-review"))
                rec.setdefault("reviewed_by", raw.get("reviewed_by", []))
                rec["_source_file"] = fp.name
                out.append(rec)
    out.sort(key=lambda r: str(r.get("id", "")))
    return out


def load_interview_bank(data_dir: Path = LEARN_DATA_DIR) -> list[dict[str, Any]]:
    """Load all curated interview questions from `data/interview/*.yaml`."""
    idir = data_dir / "interview"
    if not idir.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for fp in sorted(idir.glob("*.yaml")):
        raw = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        for item in raw.get("questions", []):
            if isinstance(item, dict):
                rec = dict(item)
                rec.setdefault("status", raw.get("status", "draft-needs-review"))
                rec.setdefault("reviewed_by", raw.get("reviewed_by", []))
                rec["_source_file"] = fp.name
                out.append(rec)
    out.sort(key=lambda q: str(q.get("id", "")))
    return out


def load_concept_notes(data_dir: Path = LEARN_DATA_DIR) -> list[ConceptNote]:
    """Load all system-design / engineering concept notes from `data/concepts/*.md`."""
    cdir = data_dir / "concepts"
    if not cdir.is_dir():
        return []
    notes: list[ConceptNote] = []
    for fp in sorted(cdir.glob("*.md")):
        fm, body = _parse_front_matter(fp.read_text(encoding="utf-8"), fp.name)
        notes.append(
            ConceptNote(
                id=str(fm.get("id", fp.stem)),
                title=str(fm.get("title", fp.stem)),
                status=str(fm.get("status", "draft-needs-review")),
                reviewed_by=[str(x) for x in (fm.get("reviewed_by") or [])],
                prerequisites=[str(x) for x in (fm.get("prerequisites") or [])],
                related=[str(x) for x in (fm.get("related") or [])],
                tags=[str(x) for x in (fm.get("tags") or [])],
                detectors=[str(x) for x in (fm.get("detectors") or [])],
                body_markdown=body,
                source_file=fp.name,
            )
        )
    notes.sort(key=lambda n: n.id)
    return notes


def verify_content_packs(data_dir: Path = LEARN_DATA_DIR) -> dict[str, Any]:
    """Validate schemas, duplicate IDs, cross-links, and draft/reviewed flags across all packs."""
    errors: list[str] = []
    drafts: list[dict[str, str]] = []

    # 1. Line templates (7 languages)
    tpl_dir = data_dir / "templates"
    tpl_count = 0
    if tpl_dir.is_dir():
        for fp in sorted(tpl_dir.glob("*.yaml")):
            tpl_count += 1
            data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
            st = str(data.get("status", ""))
            if st not in ALLOWED_REVIEW_STATUSES:
                errors.append(f"templates/{fp.name}: invalid status '{st}'")
            if st == "draft-needs-review":
                drafts.append({"kind": "template", "id": fp.stem, "status": st})

    # 2. Concept notes
    concepts: list[ConceptNote] = []
    concept_ids: set[str] = set()
    try:
        concepts = load_concept_notes(data_dir)
    except Exception as exc:
        errors.append(f"concepts load error: {exc}")
    for c in concepts:
        if c.id in concept_ids:
            errors.append(f"Duplicate concept id: {c.id}")
        concept_ids.add(c.id)
        if c.status not in ALLOWED_REVIEW_STATUSES:
            errors.append(f"Concept '{c.id}': invalid status '{c.status}'")
        if c.status == "reviewed" and not c.reviewed_by:
            errors.append(f"Concept '{c.id}': status='reviewed' requires non-empty reviewed_by")
        if c.status == "draft-needs-review":
            drafts.append({"kind": "concept", "id": c.id, "status": c.status})
        if not c.body_markdown.strip():
            errors.append(f"Concept '{c.id}': empty markdown body")

    for c in concepts:
        for ref in c.prerequisites + c.related:
            if ref not in concept_ids:
                errors.append(f"Concept '{c.id}' links to missing concept '{ref}'")

    # 3. Improve rules
    rules = load_all_rules(data_dir)
    rule_ids: set[str] = set()
    for r in rules:
        rid = str(r.get("id", ""))
        if not rid:
            errors.append(f"Rule missing id in {r.get('_source_file')}")
            continue
        if rid in rule_ids:
            errors.append(f"Duplicate rule id: {rid}")
        rule_ids.add(rid)
        st = str(r.get("status", ""))
        if st not in ALLOWED_REVIEW_STATUSES:
            errors.append(f"Rule '{rid}': invalid status '{st}'")
        if st == "draft-needs-review":
            drafts.append({"kind": "rule", "id": rid, "status": st})
        for field in ("title", "category", "severity", "confidence", "why_it_matters", "how_to_improve"):
            if not r.get(field):
                errors.append(f"Rule '{rid}' missing required field '{field}'")
        for cref in r.get("concepts", []) or []:
            if str(cref) not in concept_ids:
                errors.append(f"Rule '{rid}' references unknown concept '{cref}'")

    # 4. Interview questions
    questions = load_interview_bank(data_dir)
    q_ids: set[str] = set()
    for q in questions:
        qid = str(q.get("id", ""))
        if not qid:
            errors.append(f"Interview question missing id in {q.get('_source_file')}")
            continue
        if qid in q_ids:
            errors.append(f"Duplicate interview question id: {qid}")
        q_ids.add(qid)
        st = str(q.get("status", ""))
        if st not in ALLOWED_REVIEW_STATUSES:
            errors.append(f"Question '{qid}': invalid status '{st}'")
        if st == "draft-needs-review":
            drafts.append({"kind": "interview_question", "id": qid, "status": st})
        for field in ("text", "category", "difficulty", "model_answer_outline"):
            if not q.get(field):
                errors.append(f"Question '{qid}' missing required field '{field}'")

    # 5. Design prompts & auxiliary packs
    dp = load_yaml_pack("design_prompts.yaml", data_dir)
    for item in dp.get("prompts", []) or []:
        if isinstance(item, dict) and item.get("status", "draft-needs-review") == "draft-needs-review":
            drafts.append({"kind": "design_prompt", "id": str(item.get("id", "")), "status": "draft-needs-review"})

    return {
        "ok": len(errors) == 0,
        "content_hash": compute_learn_content_hash(data_dir),
        "counts": {
            "templates": tpl_count,
            "rules": len(rules),
            "concepts": len(concepts),
            "interview_questions": len(questions),
            "design_prompts": len(dp.get("prompts", []) or []),
            "draft_items_total": len(drafts),
        },
        "errors": errors,
        "drafts": drafts,
    }


def get_content_stats(data_dir: Path = LEARN_DATA_DIR) -> dict[str, Any]:
    """Return summary counts and draft breakdown across all Phase 7 content packs."""
    res = verify_content_packs(data_dir)
    by_kind: dict[str, int] = {}
    for d in res["drafts"]:
        by_kind[d["kind"]] = by_kind.get(d["kind"], 0) + 1
    return {
        "ok": res["ok"],
        "content_hash": res["content_hash"],
        "counts": res["counts"],
        "draft_counts_by_kind": by_kind,
        "errors_count": len(res["errors"]),
    }

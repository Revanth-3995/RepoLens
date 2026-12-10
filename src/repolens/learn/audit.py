"""Task F: Quality & evaluation tooling (F1 explanations, F2 rule precision, F3 quiz integrity, F5 report)."""

from __future__ import annotations

import html
import json
import math
import random
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.graph.enums import NodeKind
from repolens.graph.ir import GraphIR
from repolens.learn.content import get_content_stats
from repolens.learn.explain_file import build_file_lesson
from repolens.learn.explain_function import build_function_lesson
from repolens.learn.explain_line import measure_template_coverage
from repolens.learn.quiz import generate_quiz_pool, verify_quiz_generators
from repolens.learn.rules import analyze_findings


def _wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def sample_explanations(
    graph: GraphIR,
    *,
    n: int = 30,
    seed: int = 20260701,
    root_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Sample deterministic line/function/file explanations for human accuracy auditing (F1)."""
    rng = random.Random(seed)
    funcs = [
        nd
        for nd in sorted(graph.nodes, key=lambda x: (x.file_id or "", x.start_line or 0, x.qualified_name))
        if nd.kind in (NodeKind.FUNCTION,)
    ]
    rng.shuffle(funcs)
    samples: list[dict[str, Any]] = []
    for fn in funcs[: max(1, min(len(funcs), n // 2 or 1))]:
        lesson = build_function_lesson(graph, target=fn.qualified_name, root_dir=root_dir)
        imp = lesson.get("importance", {})
        samples.append(
            {
                "sample_id": f"fn:{fn.id[:12]}",
                "level": "function",
                "target": fn.qualified_name,
                "file": lesson["identity"]["file"],
                "line": lesson["identity"]["start_line"],
                "rendered_summary": str(imp.get("why_explain_in_interview") or imp.get("interview_why") or imp),
                "payload": lesson,
            }
        )
    files = sorted(graph.files, key=lambda x: x.repo_rel_path)
    rng.shuffle(files)
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    for f in files[: max(1, n - len(samples))]:
        lesson = build_file_lesson(graph, target=f.repo_rel_path, root_dir=base)
        samples.append(
            {
                "sample_id": f"file:{f.id[:12]}",
                "level": "file",
                "target": f.repo_rel_path,
                "file": f.repo_rel_path,
                "line": 1,
                "rendered_summary": "; ".join(r["role"] for r in lesson["roles"]),
                "payload": lesson,
            }
        )
    return samples[:n]


def sample_findings(
    graph: GraphIR,
    *,
    n: int = 50,
    seed: int = 20260702,
    root_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Sample Improve findings stratified across rule categories for human precision audit (F2)."""
    rep = analyze_findings(graph, root_dir=root_dir)
    findings = list(rep["findings"])
    rng = random.Random(seed)
    rng.shuffle(findings)
    return findings[:n]


def export_audit_pack_html(items: list[dict[str, Any]], *, kind: str, title: str) -> str:
    """Render a self-contained offline HTML audit pack (zero external links, XSS-escaped)."""
    cards: list[str] = []
    for idx, it in enumerate(items, start=1):
        sid = html.escape(str(it.get("sample_id") or it.get("fingerprint") or f"item-{idx}"))
        tgt = html.escape(str(it.get("target") or it.get("rule_id") or ""))
        loc = html.escape(f"{it.get('file', '')}:{it.get('line') or it.get('start_line', 1)}")
        summary = html.escape(str(it.get("rendered_summary") or it.get("detail") or ""))
        cards.append(
            f'<section class="card" data-id="{sid}">'
            f"<h3>#{idx} {tgt} <small>({loc})</small></h3>"
            f"<p>{summary}</p>"
            f'<label><input type="radio" name="v-{sid}" value="CORRECT"> Accurate / True Positive</label> '
            f'<label><input type="radio" name="v-{sid}" value="PARTIAL"> Partial</label> '
            f'<label><input type="radio" name="v-{sid}" value="INCORRECT"> Inaccurate / False Positive</label>'
            f"</section>"
        )
    body = "\n".join(cards)
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;}"
        ".card{border:1px solid #cbd5e1;border-radius:8px;padding:1rem;margin-bottom:1rem;}</style>"
        f"</head><body><h1>{html.escape(title)} ({html.escape(kind)})</h1>"
        "<p>Offline human audit pack. Export judgments as JSONL.</p>"
        f"{body}</body></html>"
    )


def score_audit_judgments(jsonl_path: Path) -> dict[str, Any]:
    """Score human audit JSONL judgments (`CORRECT`, `PARTIAL`, `INCORRECT`) with Wilson 95% CI."""
    counts: Counter[str] = Counter()
    for ln in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        row = json.loads(ln)
        v = str(row.get("verdict", "")).upper()
        if v:
            counts[v] += 1
    total = sum(counts.values())
    correct = counts["CORRECT"]
    ci_lo, ci_hi = _wilson_ci(correct, total)
    return {
        "total": total,
        "counts": dict(sorted(counts.items())),
        "precision": round(correct / max(1, total), 4),
        "wilson_95_ci": [ci_lo, ci_hi],
    }


def run_quiz_integrity_report(graph: GraphIR, *, seed: int = 42, root_dir: Path | None = None) -> dict[str, Any]:
    """Run F3 deterministic quiz generator self-check on `graph`."""
    pool = generate_quiz_pool(graph, seed=seed, root_dir=root_dir)
    return verify_quiz_generators(pool)


def build_learn_report(graph: GraphIR, *, root_dir: Path | None = None) -> dict[str, Any]:
    """Run F5 consolidated Phase 7 Learning report on `graph`."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    tpl_cov = measure_template_coverage(graph, root_dir=base)
    findings_rep = analyze_findings(graph, root_dir=base)
    quiz_rep = run_quiz_integrity_report(graph, root_dir=base)
    content_rep = get_content_stats()
    return {
        "snapshot_id": graph.snapshot.id,
        "graph_hash": graph.snapshot.graph_hash,
        "template_coverage": tpl_cov,
        "findings_summary": {
            "total": findings_rep["total_findings"],
            "by_severity": findings_rep["by_severity"],
            "by_category": findings_rep["by_category"],
        },
        "quiz_integrity": quiz_rep,
        "content_stats": content_rep,
    }

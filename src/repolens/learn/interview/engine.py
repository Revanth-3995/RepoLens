"""C2: Deterministic interview walkthroughs, premise-checked questions, mock sessions."""

from __future__ import annotations

import random
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind, EdgeStatus, NodeKind
from repolens.graph.ir import GraphIR
from repolens.learn.architecture import (
    detect_technology_profile,
    infer_layers,
    trace_request_flows,
)
from repolens.learn.content import load_interview_bank


def _project_premises(graph: GraphIR, root_dir: Path | None) -> set[str]:
    """Compute factual premises true of `graph` so ungrounded questions are filtered out."""
    tech = detect_technology_profile(graph, root_dir=root_dir)
    layers = infer_layers(graph)
    flows = trace_request_flows(graph, root_dir=root_dir)
    premises: set[str] = {"general", "code_quality"}
    for lang in tech.get("languages", {}):
        premises.add(f"lang:{lang.lower()}")
    for fw in tech.get("detected_libraries", []):
        cat = str(fw.get("category", "")).lower()
        premises.add(f"cat:{cat}")
        if cat in ("web_framework", "http_client"):
            premises.add("has_network_or_api")
        if cat in ("orm", "database"):
            premises.add("has_database")
        if cat == "cache":
            premises.add("has_cache")
        if cat == "queue":
            premises.add("has_queue")
        if cat == "auth":
            premises.add("has_auth")
        if cat == "testing":
            premises.add("has_tests")
    if any(n.kind == NodeKind.CLASS for n in graph.nodes):
        premises.add("has_classes")
    if any(
        "async " in (n.signature or "") or "async" in n.name.lower()
        for n in graph.nodes
    ):
        premises.add("has_async")
    if flows.get("flows"):
        premises.add("has_routes")
    if any(e.kind == EdgeKind.TESTS for e in graph.edges):
        premises.add("has_tests")
    if len(layers.get("layers", {})) >= 2:
        premises.add("has_layers")
    return premises


def build_walkthrough(
    graph: GraphIR,
    *,
    minutes: int = 2,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Assemble a deterministic 2-minute or 5-minute project walkthrough from graph facts."""
    tech = detect_technology_profile(graph, root_dir=root_dir)
    layers = infer_layers(graph)
    flows = trace_request_flows(graph, root_dir=root_dir)

    callers: Counter[str] = Counter()
    for e in graph.edges:
        if e.kind == EdgeKind.CALLS and e.status == EdgeStatus.RESOLVED and e.dst:
            callers[e.dst] += 1
    nodes_by_id = {n.id: n for n in graph.nodes}
    top_hubs = [
        {
            "qualified_name": nodes_by_id[nid].qualified_name,
            "callers": cnt,
        }
        for nid, cnt in callers.most_common(5)
        if nid in nodes_by_id
    ]
    langs = ", ".join(f"{k} ({v} files)" for k, v in sorted(tech.get("languages", {}).items()))
    fws = ", ".join(fw["name"] for fw in tech.get("detected_libraries", [])[:6]) or "standard library only"

    sections: list[dict[str, Any]] = [
        {
            "title": "1. Elevator Pitch & Tech Stack (30s)",
            "label": "EXTRACTED_FACT",
            "points": [
                f"Languages: {langs or 'none detected'}.",
                f"Detected frameworks/libraries: {fws}.",
                f"Scale: {len(graph.files)} files, {sum(1 for n in graph.nodes if n.kind in (NodeKind.FUNCTION,))} functions.",
            ],
        },
        {
            "title": "2. Architecture & Layers (45s)",
            "label": "STATIC_INFERENCE",
            "points": [
                f"Active layers: {', '.join(sorted(layers.get('layers', {}).keys())) or 'flat structure'}.",
                f"Layer observations: {len(layers.get('observations', []))} cross-layer dependencies flagged.",
            ],
        },
        {
            "title": "3. Core Hubs & Request Flow (45s)",
            "label": "STATIC_INFERENCE",
            "points": (
                [f"Hub `{h['qualified_name']}` ({h['callers']} callers)" for h in top_hubs[:3]]
                + [
                    f"Route `{fl['route']}` -> `{fl['handler']}`"
                    for fl in flows.get("flows", [])[:3]
                ]
            )
            or ["No resolved hubs or route handlers detected yet."],
        },
    ]
    if int(minutes) >= 5:
        sections.append(
            {
                "title": "4. Trade-offs, Testing & Next Improvements (2m)",
                "label": "STATIC_INFERENCE",
                "points": [
                    f"Tests: {sum(1 for e in graph.edges if e.kind == EdgeKind.TESTS)} statically linked test edges.",
                    "Mention one area you would refactor (e.g., high-complexity hubs or missing test coverage) and why.",
                ],
            }
        )
    return {
        "minutes": 5 if int(minutes) >= 5 else 2,
        "sections": sections,
        "notice": "Assembled deterministically from static graph facts. Verify claims against your actual runtime behaviour.",
    }


def select_project_questions(
    graph: GraphIR,
    *,
    role: str = "backend",
    level: str = "entry",
    count: int = 12,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Select curated interview questions whose premises are actually satisfied by `graph`."""
    bank_questions = load_interview_bank()
    premises = _project_premises(graph, root_dir)

    matched: list[dict[str, Any]] = []
    skipped_ungrounded = 0
    for q in bank_questions:
        req_prem = str(q.get("requires_premise", "general"))
        if req_prem not in premises:
            skipped_ungrounded += 1
            continue
        roles = {str(r).lower() for r in q.get("roles", ["backend", "fullstack"])}
        levels = {str(lv).lower() for lv in q.get("levels", ["entry", "intern", "mid"])}
        if role.lower() != "all" and role.lower() not in roles and "all" not in roles:
            continue
        if level.lower() != "all" and level.lower() not in levels and "all" not in levels:
            continue
        matched.append(
            {
                **q,
                "grounded_premise": req_prem,
                "status": q.get("status", "draft-needs-review"),
                "reviewed_by": q.get("reviewed_by", []),
            }
        )

    matched.sort(key=lambda x: (0 if x.get("grounded_premise") != "general" else 1, str(x.get("id", ""))))
    return {
        "total_bank": len(bank_questions),
        "status": "draft-needs-review",
        "premises_detected": sorted(premises),
        "skipped_ungrounded": skipped_ungrounded,
        "count": len(matched[:count]),
        "questions": matched[:count],
    }


def build_mock_session(
    graph: GraphIR,
    *,
    role: str = "backend",
    level: str = "entry",
    count: int = 5,
    seed: int = 42,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Create a deterministic mock interview session."""
    sel = select_project_questions(graph, role=role, level=level, count=50, root_dir=root_dir)
    pool = list(sel["questions"])
    rng = random.Random(seed)
    rng.shuffle(pool)
    chosen = pool[: max(1, int(count))]
    return {
        "role": role,
        "level": level,
        "seed": seed,
        "status": sel["status"],
        "count": len(chosen),
        "questions": chosen,
        "notice": "Curated questions (draft-needs-review). RepoLens does not grade your spoken or written answers.",
    }

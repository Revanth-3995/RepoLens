"""C4: Deterministic system-design building-block detector, Scale-it drills, and concept notes."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from repolens.graph.enums import NodeKind
from repolens.graph.ir import GraphIR
from repolens.learn.architecture import detect_technology_profile
from repolens.learn.content import load_concept_notes, load_yaml_pack

_BLOCK_PATTERNS: tuple[tuple[str, str, str, list[str]], ...] = (
    ("caching", "Caching", "cache", [r"\blru_cache\b", r"\bredis\b", r"\bmemcached\b", r"\bcache\b"]),
    ("queues", "Message Queues / Background Jobs", "queue", [r"\bcelery\b", r"\bbullmq\b", r"\bkafka\b", r"\brabbitmq\b", r"\bqueue\b"]),
    ("rate_limiting", "Rate Limiting / Throttling", "rate_limit", [r"\brate_?limit\b", r"\bthrottle\b", r"\btoken_?bucket\b"]),
    ("auth", "Authentication & Authorization", "auth", [r"\bjwt\b", r"\boauth\b", r"\bbcrypt\b", r"\bargon2\b", r"\blogin\b", r"\btoken\b"]),
    ("persistence", "Database / Persistence / ORM", "database", [r"\bsqlalchemy\b", r"\bprisma\b", r"\bsequelize\b", r"\bsqlite3\b", r"\bpsycopg\b", r"\bselect\b.*\bfrom\b"]),
    ("retries", "Retries & Timeouts", "resilience", [r"\bretry\b", r"\bbackoff\b", r"\btimeout\b", r"\bcircuit_?breaker\b"]),
    ("pagination", "Pagination & Batching", "api_design", [r"\bpage_size\b", r"\boffset\b", r"\bcursor\b", r"\blimit\b"]),
    ("observability", "Logging & Metrics", "observability", [r"\blogging\b", r"\blogger\b", r"\bprometheus\b", r"\bmetrics\b"]),
    ("concurrency", "Async / Concurrency", "concurrency", [r"\basync\s+def\b", r"\basync\s+function\b", r"\bgoroutine\b", r"\bThreadPool\b", r"\bmutex\b"]),
)


def list_concept_notes() -> list[dict[str, Any]]:
    """Return all curated Markdown concept notes as serializable dicts."""
    notes = load_concept_notes()
    return [
        {
            "id": n.id,
            "title": n.title,
            "status": n.status,
            "reviewed_by": n.reviewed_by,
            "prerequisites": n.prerequisites,
            "related": n.related,
            "tags": n.tags,
            "detectors": n.detectors,
            "body_markdown": n.body_markdown,
            "source_file": n.source_file,
        }
        for n in notes
    ]


def detect_building_blocks(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Detect architectural building blocks in `graph` with concrete file/symbol citations."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    tech = detect_technology_profile(graph, root_dir=base)
    fw_cats = {str(fw.get("category", "")).lower(): fw for fw in tech.get("detected_libraries", [])}

    detected: list[dict[str, Any]] = []
    files_sorted = sorted(graph.files, key=lambda x: x.repo_rel_path)

    for block_id, title, fw_cat, regexes in _BLOCK_PATTERNS:
        citations: list[dict[str, Any]] = []
        if fw_cat in fw_cats:
            fw = fw_cats[fw_cat]
            citations.append({"file": "manifest/imports", "line": 1, "evidence": f"Package `{fw['name']}` ({fw['purpose']})", "label": "EXTRACTED_FACT"})
        compiled = [re.compile(rx, re.IGNORECASE) for rx in regexes]
        if base is not None:
            for f in files_sorted:
                fp = base if graph.snapshot.input_kind == "single_file" else base / f.repo_rel_path
                if not fp.is_file():
                    continue
                for idx, ln in enumerate(fp.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                    if any(rx.search(ln) for rx in compiled):
                        citations.append({"file": f.repo_rel_path, "line": idx, "evidence": ln.strip()[:100], "label": "EXTRACTED_FACT"})
                        break
                if len(citations) >= 5:
                    break
        if not citations:
            for n in graph.nodes:
                if n.kind in (NodeKind.FUNCTION, NodeKind.CLASS) and any(rx.search(n.name) for rx in compiled):
                    f = next((x for x in graph.files if x.id == n.file_id), None)
                    citations.append({"file": f.repo_rel_path if f else "", "line": n.start_line, "evidence": n.qualified_name, "label": "EXTRACTED_FACT"})
                    if len(citations) >= 5:
                        break
        detected.append(
            {
                "id": block_id,
                "title": title,
                "present": len(citations) > 0,
                "citations": citations,
            }
        )

    return {
        "present_count": sum(1 for d in detected if d["present"]),
        "blocks": detected,
    }


def build_scale_it_drills(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Generate deterministic 'What breaks at 10x / 100x / multi-instance?' drills."""
    blocks = detect_building_blocks(graph, root_dir=root_dir)
    present = {b["id"]: b for b in blocks["blocks"] if b["present"]}
    drills: list[dict[str, Any]] = []

    if "caching" in present:
        drills.append(
            {
                "id": "scale-cache",
                "title": "In-process cache across multiple workers",
                "grounded_in": present["caching"]["citations"][:2],
                "prompt": "If you run 4 instances behind a load balancer, what happens to cached state and cache invalidation?",
                "discussion_points": [
                    "Process-local caches diverge across instances on writes.",
                    "Consider shared cache (Redis) or TTL + explicit invalidation keys.",
                ],
            }
        )
    if "persistence" in present:
        drills.append(
            {
                "id": "scale-db",
                "title": "Database connection & query growth at 100x",
                "grounded_in": present["persistence"]["citations"][:2],
                "prompt": "Which queries or writes become bottlenecks at 100x data volume, and how would you index or shard?",
                "discussion_points": [
                    "Check connection pooling limits and N+1 query patterns inside loops.",
                    "Add composite indexes for filter+sort columns; consider read replicas.",
                ],
            }
        )
    if "rate_limiting" not in present:
        drills.append(
            {
                "id": "scale-ratelimit",
                "title": "Missing rate limiting under traffic spikes",
                "grounded_in": [],
                "prompt": "No rate-limiting pattern was detected. What happens if a single client sends 1,000 requests/second?",
                "discussion_points": [
                    "Token bucket or sliding-window limiter at API gateway or middleware.",
                    "Return HTTP 429 with `Retry-After` and protect expensive endpoints first.",
                ],
            }
        )
    drills.append(
        {
            "id": "scale-single-node",
            "title": "Single-node failure & graceful shutdown",
            "grounded_in": [],
            "prompt": "If the process restarts mid-request, what in-flight work or state could be lost?",
            "discussion_points": [
                "Use idempotency keys for mutations and drain connections on SIGTERM.",
                "Move long-running tasks to a durable background queue.",
            ],
        }
    )
    return drills


def map_design_prompts(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
) -> dict[str, Any]:
    """Map classic system-design prompts to the project's detected blocks."""
    pack = load_yaml_pack("design_prompts.yaml")
    blocks = detect_building_blocks(graph, root_dir=root_dir)
    present_ids = {b["id"] for b in blocks["blocks"] if b["present"]}
    prompts = []
    for p in pack.get("prompts", []):
        req = list(p.get("building_blocks", []))
        overlap = [b for b in req if b in present_ids]
        prompts.append(
            {
                **p,
                "status": p.get("status", pack.get("status", "draft-needs-review")),
                "reviewed_by": p.get("reviewed_by", pack.get("reviewed_by", [])),
                "matched_blocks": overlap,
                "match_score": len(overlap),
            }
        )
    prompts.sort(key=lambda x: (-x["match_score"], str(x.get("id", ""))))
    return {
        "status": pack.get("status", "draft-needs-review"),
        "prompts": prompts,
    }

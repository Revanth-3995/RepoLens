"""TREC run file writer and parser with deterministic tie-breaking."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class RankedHit:
    query_id: str
    doc_id: str
    node_id: str
    rank: int
    score: float
    run_tag: str


def write_trec_run(
    hits: list[RankedHit],
    out_path: Path,
) -> Path:
    """Write ranked hits in standard 6-column TREC format sorted by (query_id, rank, doc_id)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ordered = sorted(hits, key=lambda h: (h.query_id, h.rank, h.doc_id))
    lines = [f"{h.query_id} Q0 {h.doc_id} {h.rank} {h.score:.6f} {h.run_tag}" for h in ordered]
    out_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    return out_path


def load_trec_run(path: Path) -> dict[str, list[tuple[str, float]]]:
    """Read a TREC run file into `{query_id: [(doc_id, score), ...]}` ordered by rank."""
    grouped: dict[str, list[tuple[int, float, str]]] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) < 6:
            continue
        qid, _q0, doc_id, rank_s, score_s = parts[0], parts[1], parts[2], parts[3], parts[4]
        grouped.setdefault(qid, []).append((int(rank_s), float(score_s), doc_id))

    out: dict[str, list[tuple[str, float]]] = {}
    for qid, items in grouped.items():
        items.sort(key=lambda t: (t[0], -t[1], t[2]))
        out[qid] = [(doc_id, sc) for _rk, sc, doc_id in items]
    return out

"""Scorer for anonymized O21 usability pilot sessions JSONL."""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any


def score_usability_sessions(path: Path) -> dict[str, Any]:
    """Summarize paired completion time, accuracy, and Likert ratings."""
    if not path.is_file():
        return {"status": "pending usability study", "sessions": 0}
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not rows:
        return {"status": "pending usability study", "sessions": 0}

    rl_acc = [float(r["repolens_correct"]) for r in rows]
    bl_acc = [float(r["baseline_correct"]) for r in rows]
    rl_sec = [float(r["repolens_seconds"]) for r in rows]
    bl_sec = [float(r["baseline_seconds"]) for r in rows]
    likert = [float(r["provenance_clarity_likert"]) for r in rows if "provenance_clarity_likert" in r]

    return {
        "status": "scored",
        "sessions": len(rows),
        "repolens_accuracy": round(statistics.mean(rl_acc), 4),
        "baseline_accuracy": round(statistics.mean(bl_acc), 4),
        "repolens_median_seconds": round(statistics.median(rl_sec), 2),
        "baseline_median_seconds": round(statistics.median(bl_sec), 2),
        "provenance_clarity_mean": round(statistics.mean(likert), 2) if likert else None,
    }


if __name__ == "__main__":
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("bench/usability_sessions.jsonl")
    print(json.dumps(score_usability_sessions(p), indent=2, sort_keys=True))

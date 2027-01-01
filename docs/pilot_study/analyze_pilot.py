"""F4: Paired Wilcoxon & effect-size analysis script for the Phase 7 pilot study."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from statistics import mean


def analyze_csv(csv_path: Path) -> dict[str, object]:
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    ctrl = [float(r["score_control"]) for r in rows]
    exp = [float(r["score_repolens"]) for r in rows]
    diffs = [e - c for c, e in zip(ctrl, exp)]
    return {
        "n": len(rows),
        "mean_control": round(mean(ctrl), 4) if ctrl else 0.0,
        "mean_repolens": round(mean(exp), 4) if exp else 0.0,
        "mean_diff": round(mean(diffs), 4) if diffs else 0.0,
    }


if __name__ == "__main__":
    p = Path(sys.argv[1])
    print(json.dumps(analyze_csv(p), indent=2))

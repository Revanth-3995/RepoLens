"""Merge disjoint question runs and recompute metrics from per-question verdicts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from run_ask_benchmark import aggregate

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("inputs", nargs="+", type=Path)
parser.add_argument("--output", required=True, type=Path)
args = parser.parse_args()
runs = [json.loads(path.read_text(encoding="utf-8")) for path in args.inputs]
records = [record for run in runs for record in run["records"]]
assert len({r["id"] for r in records}) == len(records), "Duplicate question IDs"
records.sort(key=lambda r: (r["set"] != "original", r["id"]))
result = {
    "method": "Development evidence proxies; semantic review required. ASGI is in-process TestClient.",
    "rubric_version": 2,
    "runs": [
        {"file": path.name, "index_info": run["index_info"], "count": len(run["records"])}
        for path, run in zip(args.inputs, runs, strict=True)
    ],
    "aggregate": aggregate(records),
    "records": records,
}
args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

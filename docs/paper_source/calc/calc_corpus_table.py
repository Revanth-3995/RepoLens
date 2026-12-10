"""Deterministic 42-repository corpus table builder (Appendix I).

Reads:
  - corpus/manifest.yaml
  - corpus/manifest.lock.json
  - bench/splits.json
  - results/phase2/corpus_stats.csv

Writes:
  - docs/paper_source/calc/out/corpus_42_table.json
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

import yaml

OUT_PATH = Path("docs/paper_source/calc/out/corpus_42_table.json")


def main() -> None:
    manifest = yaml.safe_load(Path("corpus/manifest.yaml").read_text(encoding="utf-8"))
    lock = json.loads(Path("corpus/manifest.lock.json").read_text(encoding="utf-8"))
    splits = json.loads(Path("bench/splits.json").read_text(encoding="utf-8"))
    stats_rows = {
        r["repo"]: r
        for r in csv.DictReader(Path("results/phase2/corpus_stats.csv").open(encoding="utf-8"))
    }

    test_set = set(splits.get("test", []))
    trainval_set = set(splits.get("trainval", []))
    weak_set = set(splits.get("weak_only", []))
    folds = splits.get("folds", {})

    rows: list[dict[str, Any]] = []
    for entry in manifest["repos"]:
        name = str(entry["name"])
        st = stats_rows[name]
        if name in test_set:
            split = "TEST"
            fold = "-"
        elif name in trainval_set:
            split = "TRAINVAL"
            fold = str(folds[name])
        elif name in weak_set:
            split = "WEAK_ONLY"
            fold = "-"
        else:
            split = "UNASSIGNED"
            fold = "-"
        commit = lock.get(name, {}).get("resolved_commit") or entry.get("pinned_commit", "")
        rows.append(
            {
                "repo": name,
                "language": str(entry["primary_language"]),
                "eval_role": str(entry["eval_role"]),
                "ml_split": split,
                "ml_fold": fold,
                "licence": str(entry.get("licence", "")),
                "pinned_commit": str(commit),
                "commit_short": str(commit)[:10],
                "loc_code": int(st["loc_code"]),
                "loc_total": int(st["loc_total"]),
                "files_seen": int(st["files_seen"]),
                "files_parsed": int(st["files_parsed"]),
                "files_partial": int(st["files_partial"]),
                "clean_parse_rate": float(st["clean_parse_rate"]),
                "coverage_code": float(st["coverage_code"]),
                "nodes_count": int(st["nodes_count"]),
                "definitions_count": int(st["definitions_count"]),
                "edges_count": int(st["edges_count"]),
                "calls_total": int(st["calls_total"]),
                "resolved_edges": int(st["resolved_edges"]),
                "median_wall_ms": float(st["median_wall_ms"]),
                "kb_per_kloc": float(st["kb_per_kloc"]),
            }
        )

    rows.sort(key=lambda x: (x["language"], x["repo"]))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(
        json.dumps({"repos_count": len(rows), "repos": rows}, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(f"Wrote {OUT_PATH} ({len(rows)} repos)")


if __name__ == "__main__":
    main()

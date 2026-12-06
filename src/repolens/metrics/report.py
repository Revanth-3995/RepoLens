"""Machine-readable RunReport builder and benchmark CSV writer."""

from __future__ import annotations

import csv
import json
import platform
import sqlite3
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens import __version__
from repolens.adapters.ts_utils import get_grammar_versions
from repolens.graph.enums import ParseStatus, Tier
from repolens.graph.ir import GraphIR
from repolens.metrics.memory import get_cpu_count, get_peak_rss_bytes

_IGNORED_VENDOR_CODES: frozenset[str] = frozenset(
    {
        "IGNORED_GITIGNORE",
        "IGNORED_GENERATED",
        "IGNORED_LOCKFILE",
        "IGNORED_BINARY_EXT",
        "LANGUAGE_FILTERED",
    }
)


def compute_coverages(graph: GraphIR) -> tuple[float, float, float, int, int, int]:
    """Return coverage_all, coverage_code, clean_parse_rate, and file counts."""
    files = graph.files
    files_seen = len(files)
    covered_all = sum(
        1 for f in files if f.parse_status in (ParseStatus.PARSED, ParseStatus.PARTIAL)
    )
    coverage_all = round(covered_all / files_seen, 4) if files_seen > 0 else 0.0

    ignored_paths = {
        d.file_path for d in graph.diagnostics if d.reason_code in _IGNORED_VENDOR_CODES
    }
    code_files = [
        f for f in files if f.tier >= Tier.TIER_1 and f.repo_rel_path not in ignored_paths
    ]
    code_seen = len(code_files)
    code_parsed = sum(
        1 for f in code_files if f.parse_status in (ParseStatus.PARSED, ParseStatus.PARTIAL)
    )
    clean_parsed = sum(1 for f in code_files if f.parse_status == ParseStatus.PARSED)
    coverage_code = round(code_parsed / code_seen, 4) if code_seen > 0 else 1.0
    clean_parse_rate = round(clean_parsed / code_seen, 4) if code_seen > 0 else 1.0
    return (coverage_all, coverage_code, clean_parse_rate, code_seen, code_parsed, clean_parsed)


def build_run_report(
    *,
    graph: GraphIR,
    timings_ms: dict[str, float],
    db_path: Path,
    seed: int,
    started_at: str | None = None,
    startup_ms: float = 0.0,
    store_docstrings: str = "full",
    store_signatures: bool = True,
    jobs: int | str = 1,
    incremental: bool = False,
    cache_hits: int = 0,
    cache_misses: int = 0,
    providers: tuple[str, ...] = ("native",),
    stage_peak_rss_bytes: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Build a complete machine-readable JSON run report for an index run."""
    files = graph.files
    files_seen = len(files)
    files_parsed = sum(1 for f in files if f.parse_status == ParseStatus.PARSED)
    files_partial = sum(1 for f in files if f.parse_status == ParseStatus.PARTIAL)
    files_skipped = sum(1 for f in files if f.parse_status == ParseStatus.SKIPPED)
    files_errored = sum(1 for f in files if f.parse_status == ParseStatus.ERROR)

    covered = files_parsed + files_partial
    coverage_all, coverage_code, clean_parse_rate, code_seen, code_parsed, clean_parsed = (
        compute_coverages(graph)
    )

    loc_total = sum(f.loc_total for f in files)
    loc_code = sum(f.loc_code for f in files)
    loc_comment = sum(f.loc_comment for f in files)
    loc_blank = sum(f.loc_blank for f in files)

    total_sec = max(timings_ms.get("total", 0.0) / 1000.0, 1e-6)
    files_per_sec = round(covered / total_sec, 2)
    kloc_per_sec = round((loc_code / 1000.0) / total_sec, 3)

    db_size_bytes = _measure_sqlite_bytes(db_path)
    peak_rss_bytes = get_peak_rss_bytes()

    return {
        "run_id": uuid.uuid4().hex[:16],
        "snapshot_id": graph.snapshot.id,
        "graph_hash": graph.snapshot.graph_hash,
        "started_at": started_at or datetime.now(tz=UTC).isoformat(),
        "seed": seed,
        "startup_ms": round(startup_ms, 3),
        "timings_ms": timings_ms,
        "peak_rss_bytes": peak_rss_bytes,
        "stage_peak_rss_bytes": stage_peak_rss_bytes or {},
        "files_seen": files_seen,
        "files_parsed": files_parsed,
        "files_partial": files_partial,
        "files_skipped": files_skipped,
        "files_errored": files_errored,
        "code_files_seen": code_seen,
        "code_files_parsed": code_parsed,
        "code_files_clean_parsed": clean_parsed,
        "coverage": coverage_all,
        "coverage_all": coverage_all,
        "coverage_code": coverage_code,
        "clean_parse_rate": clean_parse_rate,
        "loc": {
            "total": loc_total,
            "code": loc_code,
            "comment": loc_comment,
            "blank": loc_blank,
        },
        "throughput": {
            "files_per_sec": files_per_sec,
            "kloc_per_sec": kloc_per_sec,
        },
        "nodes_count": len(graph.nodes),
        "edges_count": len(graph.edges),
        "edges_by_kind": {
            k: sum(1 for e in graph.edges if e.kind.value == k)
            for k in sorted({e.kind.value for e in graph.edges})
        },
        "edge_status_counts": {
            s: sum(1 for e in graph.edges if e.status.value == s)
            for s in sorted({e.status.value for e in graph.edges})
        },
        "diagnostics_count": len(graph.diagnostics),
        "db_size_bytes": db_size_bytes,
        "options": {
            "store_docstrings": store_docstrings,
            "store_signatures": store_signatures,
            "jobs": jobs,
            "incremental": incremental,
            "cache_hits": cache_hits,
            "cache_misses": cache_misses,
            "providers": list(providers),
        },
        "environment": {
            "os": platform.system(),
            "os_release": platform.release(),
            "machine": platform.machine(),
            "processor": platform.processor() or "unknown",
            "cpu_count": get_cpu_count(),
            "python_version": platform.python_version(),
            "python_implementation": platform.python_implementation(),
            "sqlite_version": sqlite3.sqlite_version,
            "platform": sys.platform,
            "repolens_version": __version__,
            "grammars": get_grammar_versions(),
        },
    }


def write_run_report(report: dict[str, Any], out_path: Path) -> None:
    """Write RunReport JSON deterministically formatted to disk."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def write_bench_csv(rows: list[dict[str, Any]], out_path: Path) -> None:
    """Write benchmark summary rows to CSV."""
    fieldnames = [
        "repo",
        "language",
        "repeats",
        "files_seen",
        "files_parsed",
        "files_partial",
        "files_skipped",
        "files_errored",
        "code_files_seen",
        "code_files_parsed",
        "code_files_clean_parsed",
        "coverage_all",
        "coverage_code",
        "clean_parse_rate",
        "loc_total",
        "loc_code",
        "loc_comment",
        "loc_blank",
        "nodes_count",
        "edges_count",
        "diagnostics_count",
        "startup_ms",
        "cold_wall_ms",
        "warm_median_wall_ms",
        "median_wall_ms",
        "median_peak_rss_mb",
        "median_files_per_sec",
        "median_kloc_per_sec",
        "db_size_bytes",
        "graph_hash",
    ]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def compare_bench_csvs(
    old_csv: Path,
    new_rows: list[dict[str, Any]],
    threshold_pct: float = 15.0,
) -> list[dict[str, Any]]:
    """Compare new benchmark rows against an old CSV and flag regressions > threshold_pct."""
    with old_csv.open("r", encoding="utf-8") as fh:
        old_by_repo = {r["repo"]: r for r in csv.DictReader(fh)}

    regressions: list[dict[str, Any]] = []
    for new_r in new_rows:
        repo = str(new_r["repo"])
        if repo not in old_by_repo:
            continue
        old_r = old_by_repo[repo]
        old_ms = float(old_r.get("median_wall_ms") or 0.0)
        new_ms = float(new_r.get("median_wall_ms") or 0.0)
        old_rss = float(old_r.get("median_peak_rss_mb") or 0.0)
        new_rss = float(new_r.get("median_peak_rss_mb") or 0.0)

        time_delta_pct = ((new_ms - old_ms) / old_ms * 100.0) if old_ms > 0 else 0.0
        rss_delta_pct = ((new_rss - old_rss) / old_rss * 100.0) if old_rss > 0 else 0.0

        if time_delta_pct > threshold_pct or rss_delta_pct > threshold_pct:
            regressions.append(
                {
                    "repo": repo,
                    "old_ms": old_ms,
                    "new_ms": new_ms,
                    "time_delta_pct": round(time_delta_pct, 2),
                    "old_rss_mb": old_rss,
                    "new_rss_mb": new_rss,
                    "rss_delta_pct": round(rss_delta_pct, 2),
                }
            )
    return regressions


def _measure_sqlite_bytes(db_path: Path) -> int:
    total = 0
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{db_path}{suffix}")
        if p.exists():
            total += p.stat().st_size
    return total

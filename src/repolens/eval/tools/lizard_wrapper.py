"""Offline `lizard` polyglot complexity & function baseline wrapper."""

from __future__ import annotations

import csv
import importlib.util
import io
import sys
from pathlib import Path

from repolens.eval.tools.common import (
    NormalizedComplexity,
    SubprocessStats,
    ToolAvailability,
    chunk_file_args,
    collect_repolens_file_list,
    find_binary,
    measure_subprocess,
)


def detect_lizard() -> ToolAvailability:
    """Detect `lizard` CLI or Python module cleanly."""
    exe = find_binary("lizard")
    has_mod = importlib.util.find_spec("lizard") is not None
    if exe is None and not has_mod:
        return ToolAvailability("lizard", False, "unavailable", None, "lizard not installed")
    cmd = [exe, "--version"] if exe else [sys.executable, "-m", "lizard", "--version"]
    stats = measure_subprocess(cmd, timeout_sec=10.0)
    ver = stats.stdout.strip() or stats.stderr.strip() or "unknown"
    return ToolAvailability("lizard", stats.returncode == 0, ver, exe or sys.executable)


def parse_lizard_csv_output(
    stdout: str, repo_path: Path | None = None
) -> list[NormalizedComplexity]:
    """Parse `lizard --csv` output rows into NormalizedComplexity records.

    Lizard CSV columns (no header by default):
      0: NLOC, 1: CCN, 2: token, 3: PARAM, 4: length,
      5: location ('name@start-end@file'), 6: file, 7: function, 8: long_name,
      9: start_line, 10: end_line
    """
    records: list[NormalizedComplexity] = []
    reader = csv.reader(io.StringIO(stdout))
    root_prefix = (str(repo_path.resolve()).replace("\\", "/") + "/") if repo_path else ""
    for row in reader:
        if len(row) < 10:
            continue
        if not row[0].strip().isdigit() or not row[1].strip().isdigit():
            continue
        nloc = int(row[0].strip())
        ccn = int(row[1].strip())
        fpath = row[6].strip().replace("\\", "/")
        if root_prefix and fpath.startswith(root_prefix):
            fpath = fpath[len(root_prefix) :]
        fname = row[7].strip()
        start_line = int(row[9].strip()) if row[9].strip().isdigit() else 0
        if fpath and fname and start_line > 0:
            records.append(
                NormalizedComplexity(
                    tool="lizard",
                    file_path=fpath,
                    function_name=fname,
                    start_line=start_line,
                    cyclomatic=ccn,
                    loc_code=nloc,
                )
            )
    return sorted(records, key=lambda r: (r.file_path, r.start_line, r.function_name))


def run_lizard_complexity(
    repo_path: Path,
    files: list[str] | None = None,
) -> tuple[list[NormalizedComplexity], SubprocessStats | None, ToolAvailability]:
    """Run `lizard --csv` over the exact RepoLens file list in a subprocess."""
    avail = detect_lizard()
    if not avail.available:
        return ([], None, avail)
    target_files = files if files is not None else collect_repolens_file_list(repo_path)
    if not target_files:
        return ([], SubprocessStats(0.0, 0, 0, "", ""), avail)
    base_cmd = (
        [avail.binary_path]
        if avail.binary_path and avail.binary_path != sys.executable
        else [sys.executable, "-m", "lizard"]
    )
    all_recs: list[NormalizedComplexity] = []
    tot_wall = 0.0
    max_rss = 0
    rc = 0
    for batch in chunk_file_args(target_files):
        stats = measure_subprocess(
            [*base_cmd, "--csv", *batch],
            cwd=repo_path,
            timeout_sec=180.0,
        )
        tot_wall += stats.wall_ms
        max_rss = max(max_rss, stats.peak_rss_bytes)
        if stats.returncode != 0:
            rc = stats.returncode
        all_recs.extend(parse_lizard_csv_output(stats.stdout, repo_path))
    agg = SubprocessStats(round(tot_wall, 3), max_rss, rc, "", "")
    return (
        sorted(all_recs, key=lambda r: (r.file_path, r.start_line, r.function_name)),
        agg,
        avail,
    )

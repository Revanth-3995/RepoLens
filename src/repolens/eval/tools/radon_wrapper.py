"""Offline `radon` Python cyclomatic complexity baseline wrapper."""

from __future__ import annotations

import importlib.util
import json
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


def detect_radon() -> ToolAvailability:
    """Detect `radon` CLI or Python module cleanly."""
    exe = find_binary("radon")
    has_mod = importlib.util.find_spec("radon") is not None
    if exe is None and not has_mod:
        return ToolAvailability("radon", False, "unavailable", None, "radon not installed")
    cmd = [exe, "--version"] if exe else [sys.executable, "-m", "radon", "--version"]
    stats = measure_subprocess(cmd, timeout_sec=10.0)
    ver = stats.stdout.strip() or stats.stderr.strip() or "unknown"
    return ToolAvailability("radon", stats.returncode == 0, ver, exe or sys.executable)


def parse_radon_json_output(stdout: str) -> list[NormalizedComplexity]:
    """Parse `radon cc --json` output into NormalizedComplexity records."""
    try:
        data = json.loads(stdout)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    records: list[NormalizedComplexity] = []
    for raw_file, blocks in data.items():
        if not isinstance(blocks, list):
            continue
        rel = str(raw_file).replace("\\", "/")
        for blk in blocks:
            if not isinstance(blk, dict):
                continue
            btype = str(blk.get("type", ""))
            if btype not in ("function", "method"):
                continue
            name = str(blk.get("name", "")).strip()
            classname = blk.get("classname")
            full_name = f"{classname}.{name}" if classname else name
            ccn = int(blk.get("complexity", 1))
            lineno = int(blk.get("lineno", 0))
            if rel and full_name and lineno > 0:
                records.append(
                    NormalizedComplexity(
                        tool="radon",
                        file_path=rel,
                        function_name=full_name,
                        start_line=lineno,
                        cyclomatic=ccn,
                    )
                )
    return sorted(records, key=lambda r: (r.file_path, r.start_line, r.function_name))


def run_radon_complexity(
    repo_path: Path,
    files: list[str] | None = None,
) -> tuple[list[NormalizedComplexity], SubprocessStats | None, ToolAvailability]:
    """Run `radon cc --json` over Python files in the RepoLens file list."""
    avail = detect_radon()
    if not avail.available:
        return ([], None, avail)
    target_files = (
        files if files is not None else collect_repolens_file_list(repo_path, languages=("python",))
    )
    py_files = [f for f in target_files if f.endswith((".py", ".pyi"))]
    if not py_files:
        return ([], SubprocessStats(0.0, 0, 0, "", ""), avail)
    base_cmd = (
        [avail.binary_path]
        if avail.binary_path and avail.binary_path != sys.executable
        else [sys.executable, "-m", "radon"]
    )
    all_recs: list[NormalizedComplexity] = []
    tot_wall = 0.0
    max_rss = 0
    rc = 0
    for batch in chunk_file_args(py_files):
        stats = measure_subprocess(
            [*base_cmd, "cc", "--json", *batch],
            cwd=repo_path,
            timeout_sec=120.0,
        )
        tot_wall += stats.wall_ms
        max_rss = max(max_rss, stats.peak_rss_bytes)
        if stats.returncode != 0:
            rc = stats.returncode
        all_recs.extend(parse_radon_json_output(stats.stdout))
    agg = SubprocessStats(round(tot_wall, 3), max_rss, rc, "", "")
    return (
        sorted(all_recs, key=lambda r: (r.file_path, r.start_line, r.function_name)),
        agg,
        avail,
    )

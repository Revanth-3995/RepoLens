"""Offline Ripgrep (`rg`) wrapper for symbol grep baseline & efficiency comparison."""

from __future__ import annotations

import json
import re
from pathlib import Path

from repolens.eval.tools.common import (
    NormalizedSymbol,
    SubprocessStats,
    ToolAvailability,
    chunk_file_args,
    collect_repolens_file_list,
    find_binary,
    measure_subprocess,
)

# Simple lexical definition patterns per language for grep-based symbol baseline
RG_SYMBOL_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "python": [
        ("function", r"^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)\s*\("),
        ("class", r"^\s*class\s+([A-Za-z_][A-Za-z0-9_]*)\b"),
    ],
    "javascript": [
        ("function", r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\("),
        ("class", r"^\s*(?:export\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]*)\b"),
    ],
    "typescript": [
        (
            "function",
            r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*[(<]",
        ),
        (
            "class",
            r"^\s*(?:export\s+)?(?:class|interface|enum|type)\s+([A-Za-z_$][A-Za-z0-9_$]*)\b",
        ),
    ],
    "java": [
        (
            "class",
            r"^\s*(?:public|private|protected|\s)*(?:class|interface|enum|record)\s+([A-Za-z_][A-Za-z0-9_]*)\b",
        ),
    ],
    "go": [
        ("function", r"^\s*func\s+(?:\([^)]+\)\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*\("),
        ("class", r"^\s*type\s+([A-Za-z_][A-Za-z0-9_]*)\s+(?:struct|interface)\b"),
    ],
    "c": [
        ("class", r"^\s*(?:typedef\s+)?(?:struct|enum|union)\s+([A-Za-z_][A-Za-z0-9_]*)\b"),
    ],
    "cpp": [
        ("class", r"^\s*(?:class|struct|enum)\s+([A-Za-z_][A-Za-z0-9_]*)\b"),
    ],
}

_IDENT_EXTRACT = re.compile(
    r"(?P<kw>def|class|function|interface|enum|type|record|struct|union|func)"
    r"(?:\s*\([^)]*\))?\s+(?P<name>[A-Za-z_$][A-Za-z0-9_$]*)"
)


def detect_ripgrep() -> ToolAvailability:
    """Detect `rg` CLI binary and read its version string."""
    exe = find_binary("rg")
    if exe is None:
        return ToolAvailability("ripgrep", False, "unavailable", None, "rg not found")
    stats = measure_subprocess([exe, "--version"], timeout_sec=10.0)
    first_line = stats.stdout.splitlines()[0].strip() if stats.stdout else "unknown"
    return ToolAvailability("ripgrep", stats.returncode == 0, first_line, exe)


def parse_rg_json_output(stdout: str, *, default_kind: str = "function") -> list[NormalizedSymbol]:
    """Parse `rg --json` NDJSON match lines into NormalizedSymbol records."""
    symbols: list[NormalizedSymbol] = []
    for raw_line in stdout.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            evt = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if evt.get("type") != "match":
            continue
        data = evt.get("data", {})
        path_obj = data.get("path", {})
        rel = str(path_obj.get("text", "")).replace("\\", "/")
        line_no = int(data.get("line_number", 0))
        line_txt = str(data.get("lines", {}).get("text", ""))
        m = _IDENT_EXTRACT.search(line_txt)
        if not m or not rel or line_no <= 0:
            continue
        kw = m.group("kw")
        kind = (
            "class"
            if kw in ("class", "interface", "enum", "struct", "union", "record", "type")
            else default_kind
        )
        symbols.append(
            NormalizedSymbol(
                tool="ripgrep",
                file_path=rel,
                name=m.group("name"),
                kind=kind,
                start_line=line_no,
            )
        )
    return sorted(symbols, key=lambda s: (s.file_path, s.start_line, s.name))


def run_ripgrep_symbols(
    repo_path: Path,
    files: list[str] | None = None,
) -> tuple[list[NormalizedSymbol], SubprocessStats | None, ToolAvailability]:
    """Run `rg --json` over the exact RepoLens file list for lexical symbol baseline."""
    avail = detect_ripgrep()
    if not avail.available or avail.binary_path is None:
        return ([], None, avail)
    target_files = files if files is not None else collect_repolens_file_list(repo_path)
    if not target_files:
        return ([], SubprocessStats(0.0, 0, 0, "", ""), avail)
    pattern = (
        r"^\s*(?:export\s+)?(?:async\s+)?"
        r"(?:def|class|function|interface|enum|record|type|func|struct)\b"
    )
    all_syms: list[NormalizedSymbol] = []
    tot_wall = 0.0
    max_rss = 0
    rc = 0
    for batch in chunk_file_args(target_files):
        stats = measure_subprocess(
            [avail.binary_path, "--json", "--no-config", "-n", "-e", pattern, *batch],
            cwd=repo_path,
            timeout_sec=120.0,
        )
        tot_wall += stats.wall_ms
        max_rss = max(max_rss, stats.peak_rss_bytes)
        if stats.returncode not in (0, 1):
            rc = stats.returncode
        all_syms.extend(parse_rg_json_output(stats.stdout))
    agg = SubprocessStats(round(tot_wall, 3), max_rss, rc, "", "")
    return (sorted(all_syms, key=lambda s: (s.file_path, s.start_line, s.name)), agg, avail)

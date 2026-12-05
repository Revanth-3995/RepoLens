"""Offline Universal Ctags (`ctags`) JSON wrapper."""

from __future__ import annotations

import json
from pathlib import Path

from repolens.eval.tools.common import (
    NormalizedSymbol,
    SubprocessStats,
    ToolAvailability,
    collect_repolens_file_list,
    find_binary,
    measure_subprocess,
)

_KIND_MAP = {
    "class": "class",
    "struct": "class",
    "interface": "class",
    "enum": "class",
    "record": "class",
    "union": "class",
    "function": "function",
    "func": "function",
    "method": "method",
    "member": "method",
    "prototype": "function",
}


def detect_ctags() -> ToolAvailability:
    """Detect Universal Ctags (`ctags`) binary and confirm JSON output support."""
    exe = find_binary("ctags")
    if exe is None:
        return ToolAvailability("ctags", False, "unavailable", None, "ctags not found")
    stats = measure_subprocess([exe, "--version"], timeout_sec=10.0)
    out = stats.stdout.splitlines()[0].strip() if stats.stdout else "unknown"
    is_uctags = "Universal Ctags" in stats.stdout
    return ToolAvailability(
        "ctags",
        stats.returncode == 0 and is_uctags,
        out,
        exe,
        "" if is_uctags else "Non-Universal ctags lacks --output-format=json",
    )


def parse_ctags_json_output(stdout: str) -> list[NormalizedSymbol]:
    """Parse `ctags --output-format=json` NDJSON tag records."""
    symbols: list[NormalizedSymbol] = []
    for raw_line in stdout.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            tag = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if tag.get("_type") != "tag":
            continue
        raw_kind = str(tag.get("kind", "")).lower()
        norm_kind = _KIND_MAP.get(raw_kind)
        if norm_kind is None:
            continue
        name = str(tag.get("name", "")).strip()
        rel = str(tag.get("path", "")).replace("\\", "/")
        line_no = int(tag.get("line", 0))
        end_no = int(tag["end"]) if isinstance(tag.get("end"), int) else None
        sig = str(tag["signature"]) if tag.get("signature") else None
        if name and rel and line_no > 0:
            symbols.append(
                NormalizedSymbol(
                    tool="ctags",
                    file_path=rel,
                    name=name,
                    kind=norm_kind,
                    start_line=line_no,
                    end_line=end_no,
                    signature=sig,
                )
            )
    return sorted(symbols, key=lambda s: (s.file_path, s.start_line, s.name))


def run_ctags_symbols(
    repo_path: Path,
    files: list[str] | None = None,
) -> tuple[list[NormalizedSymbol], SubprocessStats | None, ToolAvailability]:
    """Run Universal Ctags over the identical RepoLens file list via `-L -`."""
    avail = detect_ctags()
    if not avail.available or avail.binary_path is None:
        return ([], None, avail)
    target_files = files if files is not None else collect_repolens_file_list(repo_path)
    if not target_files:
        return ([], SubprocessStats(0.0, 0, 0, "", ""), avail)
    stdin_payload = "\n".join(target_files) + "\n"
    stats = measure_subprocess(
        [
            avail.binary_path,
            "--output-format=json",
            "--fields=+n+e+S+K+s",
            "-L",
            "-",
        ],
        cwd=repo_path,
        stdin_text=stdin_payload,
        timeout_sec=180.0,
    )
    return (parse_ctags_json_output(stats.stdout), stats, avail)

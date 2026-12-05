"""Shared schemas, file-list helper, and psutil subprocess profiler for eval baselines."""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from repolens.adapters.registry import AdapterRegistry
from repolens.config import IndexConfig
from repolens.ingest import discover_codebase


@dataclass(frozen=True, slots=True)
class ToolAvailability:
    """Offline availability & version metadata for one baseline tool."""

    name: str
    available: bool
    version: str
    binary_path: str | None = None
    note: str = ""


@dataclass(frozen=True, slots=True)
class NormalizedSymbol:
    """Baseline-normalised symbol record for RQ-A symbol parity comparison."""

    tool: str
    file_path: str
    name: str
    kind: str  # "class" | "function" | "method" | "module" | "variable"
    start_line: int
    end_line: int | None = None
    signature: str | None = None


@dataclass(frozen=True, slots=True)
class NormalizedCall:
    """Baseline-normalised call edge record."""

    tool: str
    src_file: str
    src_qname: str
    dst_file: str | None
    dst_qname: str | None
    start_line: int = 0
    status: str = "resolved"


@dataclass(frozen=True, slots=True)
class NormalizedComplexity:
    """Baseline-normalised function complexity record."""

    tool: str
    file_path: str
    function_name: str
    start_line: int
    cyclomatic: int
    loc_code: int | None = None


@dataclass(slots=True)
class SubprocessStats:
    """Measured wall-clock time and peak RSS (via psutil process-tree sampler) of a subprocess."""

    wall_ms: float
    peak_rss_bytes: int
    returncode: int
    stdout: str
    stderr: str
    extra: dict[str, object] = field(default_factory=dict)


def find_binary(name: str, *, extra_roots: tuple[Path, ...] = ()) -> str | None:
    """Find executable on PATH, inside project .venv, or inside isolated .eval_venvs."""
    direct = shutil.which(name)
    if direct:
        return direct
    candidates: list[Path] = [Path(".venv"), *extra_roots]
    eval_venvs = Path(".eval_venvs")
    if eval_venvs.is_dir():
        candidates.extend(sorted(p for p in eval_venvs.iterdir() if p.is_dir()))
    if os.name == "nt":
        winget_links = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Links"
        if winget_links.is_dir():
            candidates.append(winget_links)
    suffixes = (".exe", ".cmd", ".bat", "") if os.name == "nt" else ("",)
    sub_bin = "Scripts" if os.name == "nt" else "bin"
    for root in candidates:
        for suf in suffixes:
            p = root / sub_bin / f"{name}{suf}"
            if p.is_file():
                return str(p.resolve())
            p2 = root / f"{name}{suf}"
            if p2.is_file():
                return str(p2.resolve())
    if os.name == "nt":
        winget_pkgs = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
        if winget_pkgs.is_dir():
            for hit in sorted(winget_pkgs.rglob(f"{name}.exe")):
                if hit.is_file():
                    return str(hit.resolve())
    return None


def get_process_tree_rss_bytes(pid: int) -> int:
    """Return sum of RSS across process `pid` and any child processes using psutil if available."""
    try:
        import psutil  # type: ignore[import-untyped]
    except ImportError:
        return 0
    try:
        proc = psutil.Process(pid)
        total = int(proc.memory_info().rss)
        for child in proc.children(recursive=True):
            try:
                total += int(child.memory_info().rss)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return total
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return 0


def measure_subprocess(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    stdin_text: str | None = None,
    timeout_sec: float = 300.0,
) -> SubprocessStats:
    """Run subprocess while sampling process-tree peak RSS every 20ms."""
    peak_rss = 0
    stop_evt = threading.Event()
    t0 = time.perf_counter_ns()
    proc = subprocess.Popen(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        stdin=subprocess.PIPE if stdin_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    def _poll() -> None:
        nonlocal peak_rss
        while not stop_evt.is_set():
            rss = get_process_tree_rss_bytes(proc.pid)
            if rss > peak_rss:
                peak_rss = rss
            stop_evt.wait(0.02)

    th = threading.Thread(target=_poll, daemon=True)
    th.start()
    try:
        stdout, stderr = proc.communicate(input=stdin_text, timeout=timeout_sec)
    except subprocess.TimeoutExpired:
        proc.kill()
        stdout, stderr = proc.communicate()
        stop_evt.set()
        th.join(timeout=1.0)
        dt_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        return SubprocessStats(
            wall_ms=round(dt_ms, 3),
            peak_rss_bytes=peak_rss,
            returncode=-1,
            stdout=stdout,
            stderr=f"TIMEOUT after {timeout_sec}s\n{stderr}",
        )
    stop_evt.set()
    th.join(timeout=1.0)
    dt_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
    return SubprocessStats(
        wall_ms=round(dt_ms, 3),
        peak_rss_bytes=peak_rss,
        returncode=int(proc.returncode or 0),
        stdout=stdout,
        stderr=stderr,
    )


def collect_repolens_file_list(
    repo_path: Path,
    *,
    languages: tuple[str, ...] | None = None,
    max_file_size_bytes: int = 1024 * 1024,
) -> list[str]:
    """Return sorted POSIX repo-relative code file paths matching RepoLens ingestion rules."""
    reg = AdapterRegistry()
    cfg = IndexConfig(
        target_path=repo_path,
        languages=frozenset(languages) if languages is not None else None,
        max_file_size_bytes=max_file_size_bytes,
    )
    disc = discover_codebase(cfg, tier_lookup=reg.tier_lookup())
    return sorted(
        src.file_record.repo_rel_path
        for src in disc.sources
        if reg.get(src.file_record.language) is not None
    )


def chunk_file_args(files: list[str], *, max_chars: int = 24000) -> list[list[str]]:
    """Split file lists so Windows CreateProcess 32KB command-line limit is never exceeded."""
    chunks: list[list[str]] = []
    cur: list[str] = []
    cur_len = 0
    for f in files:
        add = len(f) + 3
        if cur and cur_len + add > max_chars:
            chunks.append(cur)
            cur = []
            cur_len = 0
        cur.append(f)
        cur_len += add
    if cur:
        chunks.append(cur)
    return chunks or [[]]

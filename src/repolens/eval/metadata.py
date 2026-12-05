"""Reproducibility stamp, tool availability doctor, and keyed eval cache (Task H)."""

from __future__ import annotations

import hashlib
import os
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens import __version__
from repolens.eval.tools.aider_wrapper import detect_aider_installed, detect_aider_ppr
from repolens.eval.tools.common import ToolAvailability
from repolens.eval.tools.ctags_wrapper import detect_ctags
from repolens.eval.tools.lizard_wrapper import detect_lizard
from repolens.eval.tools.pycg_wrapper import detect_pycg_availability
from repolens.eval.tools.radon_wrapper import detect_radon
from repolens.eval.tools.ripgrep_wrapper import detect_ripgrep
from repolens.eval.tools.scip_wrapper import detect_scip_indexers
from repolens.eval.tools.ts_defs_wrapper import detect_ts_defs


def detect_all_baseline_tools() -> list[ToolAvailability]:
    """Probe every baseline tool cleanly offline without substituting tools."""
    tools = [
        detect_ripgrep(),
        detect_ctags(),
        detect_ts_defs(),
        detect_lizard(),
        detect_radon(),
        detect_aider_ppr(),
        detect_aider_installed(),
        detect_pycg_availability(),
        *detect_scip_indexers(),
    ]
    return tools


def _git_commit_and_dirty(cwd: Path) -> tuple[str | None, bool]:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        dirty = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        commit = sha.stdout.strip() if sha.returncode == 0 else None
        is_dirty = bool(dirty.stdout.strip()) if dirty.returncode == 0 else False
        return (commit, is_dirty)
    except OSError:
        return (None, False)


def _total_ram_bytes() -> int:
    try:
        import psutil  # type: ignore[import-untyped]

        return int(psutil.virtual_memory().total)
    except ImportError:
        return 0


def build_reproducibility_stamp(
    *,
    manifest_lock_path: Path = Path("corpus/manifest.lock.json"),
    seed: int = 20260101,
    workspace_root: Path | None = None,
) -> dict[str, Any]:
    """Generate mandatory reproducibility metadata attached to every Task H eval output."""
    root = workspace_root or Path(".")
    commit, dirty = _git_commit_and_dirty(root)
    lock_sha: str | None = None
    if manifest_lock_path.is_file():
        lock_sha = hashlib.sha256(manifest_lock_path.read_bytes()).hexdigest()

    tools = detect_all_baseline_tools()
    return {
        "repolens_version": __version__,
        "git_commit": commit,
        "git_dirty": dirty,
        "corpus_lock_sha256": lock_sha,
        "python_version": platform.python_version(),
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count() or 1,
        "ram_bytes": _total_ram_bytes(),
        "seed": seed,
        "timestamp_utc": datetime.now(tz=UTC).isoformat(),
        "tools": {
            t.name: {
                "available": t.available,
                "version": t.version,
                "binary_path": t.binary_path,
                "note": t.note,
            }
            for t in tools
        },
    }

"""Reproducibility release builder and O22 source-hygiene guard (`repolens.release.builder`)."""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens import __version__
from repolens.features.schema import FEATURE_VERSION, feature_schema_hash

_RELEASE_FILES: tuple[str, ...] = (
    "README.md",
    "CHANGELOG.md",
    "CITATION.cff",
    "LICENSE",
    "THIRD_PARTY.md",
    "REPRODUCE.md",
    "requirements-export.txt",
    "corpus/manifest.yaml",
    "corpus/manifest.lock.json",
    "bench/splits.json",
    "bench/benchmark_repos.json",
    "results/phase2/FINDINGS.md",
    "results/phase4/dev/FINDINGS_DEV.md",
    "results/phase4/dev/simulate_stats.json",
    "results/phase4/dev/e9.json",
    "results/phase4/dev/task0_phase5_closeout.json",
    "paper/generated/numbers.tex",
    "paper/generated/status.json",
    "paper/claims_register.csv",
)


def capture_requirements_export(out_path: Path = Path("requirements-export.txt")) -> Path:
    """Export pinned package list deterministically from the active Python environment."""
    res = subprocess.run(
        [sys.executable, "-m", "pip", "freeze"],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode == 0 and res.stdout.strip():
        lines = sorted(
            {
                ln.strip()
                for ln in res.stdout.splitlines()
                if ln.strip() and not ln.strip().startswith("-e ")
            }
        )
    else:
        from importlib.metadata import distributions

        lines = sorted(
            {f"{d.metadata['Name']}=={d.version}" for d in distributions() if "Name" in d.metadata}
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def _generate_datasheet(
    *,
    draft: bool,
    included_paths: list[str],
    status_data: dict[str, Any],
) -> str:
    return f"""# RepoLens Artifact Datasheet

- **Version:** `{__version__}` (`draft={draft}`)
- **Generated (UTC):** `{datetime.now(tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}`
- **Python / OS:** `{platform.python_version()}` / `{platform.platform()}`
- **Feature Schema:** `{FEATURE_VERSION}` (`{feature_schema_hash()}`)
- **Pending Paper Macros:** `{status_data.get("pending_macros", "unknown")}` / `{status_data.get("total_macros", "unknown")}`

## Composition & O22 Redistribution Hygiene

- **Contains external corpus source code (`corpus/repos/*`):** `False` (enforced by O22 guard).
- **Contains SQLite raw databases (`*.db`):** `False` (excluded to preserve clean source-free metadata redistribution; regenerate locally via `corpus/fetch.py` and `repolens index`).
- **Contains frozen split locks & manifest SHAs:** `True` (`corpus/manifest.lock.json`, `bench/splits.json`).
- **Included files ({len(included_paths)}):**
""" + "".join(f"  - `{p}`\n" for p in included_paths)


def build_release_bundle(
    *,
    out_dir: Path = Path("dist/repolens_release"),
    draft: bool = False,
    preconditions_path: Path = Path("results/phase4/dev/preconditions_status.json"),
) -> dict[str, Any]:
    """Assemble verified reproducibility release directory + zip + DATASHEET + SHA256SUMS."""
    pre = (
        json.loads(preconditions_path.read_text(encoding="utf-8"))
        if preconditions_path.is_file()
        else {}
    )
    all_ready = bool(pre.get("all_satisfied", False))
    if not all_ready and not draft:
        raise PermissionError(
            "Refusing non-draft release while FINAL labels/preconditions are pending "
            "(pass `--draft` to build a draft reproducibility package)."
        )

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    included: list[str] = []
    for rel in _RELEASE_FILES:
        src = Path(rel)
        if not src.is_file():
            continue
        # O22 hard check
        posix = rel.replace("\\", "/")
        if posix.startswith("corpus/repos/") or posix.endswith(".db"):
            raise ValueError(f"O22 violation: refusing to include {posix} in release bundle")
        dst = out_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        included.append(posix)

    status_p = Path("paper/generated/status.json")
    status_d = json.loads(status_p.read_text(encoding="utf-8")) if status_p.is_file() else {}
    ds_path = out_dir / "DATASHEET.md"
    ds_path.write_text(
        _generate_datasheet(draft=draft, included_paths=included, status_data=status_d),
        encoding="utf-8",
    )
    included.append("DATASHEET.md")

    sums_lines: list[str] = []
    for rel in sorted(included):
        digest = hashlib.sha256((out_dir / rel).read_bytes()).hexdigest()
        sums_lines.append(f"{digest}  {rel}")
    (out_dir / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    zip_path = out_dir.parent / f"{out_dir.name}.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in sorted(included) + ["SHA256SUMS.txt"]:
            zf.write(out_dir / rel, arcname=rel)

    return {
        "draft": draft,
        "out_dir": str(out_dir),
        "zip_path": str(zip_path),
        "files_included": len(included),
        "o22_clean": True,
    }

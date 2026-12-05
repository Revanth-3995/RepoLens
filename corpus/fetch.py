"""Clone corpus repositories at pinned commits, verify licences, and lock split roles."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

import yaml

from repolens.eval.corpus import assign_eval_roles, save_manifest_and_lock

CORPUS_DIR = Path(__file__).resolve().parent
DEFAULT_MANIFEST = CORPUS_DIR / "manifest.yaml"
DEFAULT_LOCK = CORPUS_DIR / "manifest.lock.json"
DEFAULT_REPOS_DIR = CORPUS_DIR / "repos"


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def detect_licence_from_repo(repo_dir: Path) -> str:
    """Inspect LICENSE / COPYING files on disk and classify SPDX licence honestly."""
    candidates = [
        "LICENSE",
        "LICENSE.txt",
        "LICENSE.md",
        "LICENSE-MIT",
        "LICENSE-APACHE",
        "COPYING",
        "COPYING.txt",
        "Licence.txt",
    ]
    import contextlib

    texts: list[str] = []
    for fname in candidates:
        p = repo_dir / fname
        if p.is_file():
            with contextlib.suppress(OSError):
                texts.append(p.read_text(encoding="utf-8", errors="replace"))
    if not texts:
        return "unverified"

    combined = "\n".join(texts)
    lower = combined.lower()
    if "apache license" in lower and "version 2.0" in lower:
        return "Apache-2.0"
    if "permission is hereby granted, free of charge" in lower or "mit license" in lower:
        return "MIT"
    if "redistribution and use in source and binary forms" in lower:
        if "neither the name of" in lower or "names of its contributors" in lower:
            return "BSD-3-Clause"
        return "BSD-2-Clause"
    if "permission to use, copy, modify, and/or distribute this software" in lower:
        return "ISC"
    if "mozilla public license" in lower and "2.0" in lower:
        return "MPL-2.0"
    if "zlib" in lower and "altered source versions" in lower:
        return "Zlib"
    return "unverified"


def fetch_corpus(
    manifest_path: Path,
    lock_path: Path,
    repos_dir: Path,
    *,
    limit: int | None = None,
    names: set[str] | None = None,
) -> dict[str, Any]:
    """Clone repositories from manifest, verify licences, and lock commits + eval_role."""
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    all_entries: list[dict[str, Any]] = data.get("repos", []) if isinstance(data, dict) else []

    # Assign deterministic dev/heldout roles once (never mutate existing assigned eval_role)
    if any("eval_role" not in e for e in all_entries):
        computed = {str(e["name"]): e["eval_role"] for e in assign_eval_roles(all_entries)}
        for e in all_entries:
            if "eval_role" not in e:
                e["eval_role"] = computed[str(e["name"])]
            e["ml_split"] = "unassigned"

    lock_data: dict[str, Any] = {}
    if lock_path.is_file():
        lock_data = json.loads(lock_path.read_text(encoding="utf-8"))

    repos_dir.mkdir(parents=True, exist_ok=True)
    selected = [e for e in all_entries if (names is None or e.get("name") in names)]
    if limit is not None:
        selected = selected[:limit]

    for entry in selected:
        name = str(entry["name"])
        url = str(entry["url"])
        pinned = str(entry.get("pinned_commit", "unverified")).strip()
        locked_commit = lock_data.get(name, {}).get("commit")
        target_commit = (
            pinned if pinned and pinned.lower() not in ("unverified", "todo", "") else locked_commit
        )

        dest = repos_dir / name
        if not dest.exists():
            if target_commit:
                _run_git(["clone", "--no-checkout", url, str(dest)])
                _run_git(["fetch", "--depth", "1", "origin", target_commit], cwd=dest)
                _run_git(["checkout", target_commit], cwd=dest)
            else:
                _run_git(["clone", "--depth", "1", url, str(dest)])
        elif target_commit:
            current = _run_git(["rev-parse", "HEAD"], cwd=dest)
            if current != target_commit:
                _run_git(["fetch", "--depth", "1", "origin", target_commit], cwd=dest)
                _run_git(["checkout", target_commit], cwd=dest)

        head_commit = _run_git(["rev-parse", "HEAD"], cwd=dest)
        detected_lic = detect_licence_from_repo(dest)
        entry["pinned_commit"] = head_commit
        entry["licence"] = detected_lic
        entry["ml_split"] = "unassigned"
        print(f"[FETCHED] {name} @ {head_commit[:10]} ({detected_lic}, {entry['eval_role']})")

    save_manifest_and_lock(manifest_path, lock_path, all_entries)
    return json.loads(lock_path.read_text(encoding="utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch RepoLens benchmark corpus repositories.")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    parser.add_argument("--repos-dir", type=Path, default=DEFAULT_REPOS_DIR)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--repos", type=str, default=None, help="Comma-separated repo names.")
    args = parser.parse_args()

    names = {part.strip() for part in args.repos.split(",") if part.strip()} if args.repos else None
    fetch_corpus(
        args.manifest,
        args.lock,
        args.repos_dir,
        limit=args.limit,
        names=names,
    )


if __name__ == "__main__":
    main()

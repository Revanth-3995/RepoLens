"""Deterministic dev/held-out corpus split assignment and held-out leakage guard."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml

MIN_DEV_PER_LANG = 2
MIN_HELDOUT_PER_LANG = 3
SPLIT_SALT = ":repolens-phase2-v1"


def raw_eval_score(repo_name: str) -> int:
    """Return sha256(repo_name + ':repolens-phase2-v1')[0] % 100."""
    digest = hashlib.sha256((repo_name + SPLIT_SALT).encode("utf-8")).digest()
    return int(digest[0]) % 100


def assign_eval_roles(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign deterministic dev/heldout roles per language stratum, enforcing >=2 dev & >=3 heldout.

    Also enforces `ml_split = 'unassigned'` on every entry.
    """
    by_lang: dict[str, list[dict[str, Any]]] = {}
    roles: dict[str, str] = {}

    for entry in entries:
        name = str(entry["name"])
        lang = str(entry["primary_language"])
        score = raw_eval_score(name)
        roles[name] = "heldout" if score < 60 else "dev"
        by_lang.setdefault(lang, []).append(entry)

    for _lang, group in sorted(by_lang.items()):
        if len(group) < MIN_DEV_PER_LANG + MIN_HELDOUT_PER_LANG:
            continue
        heldout = [e for e in group if roles[str(e["name"])] == "heldout"]
        dev = [e for e in group if roles[str(e["name"])] == "dev"]

        # Minimum flips sorted by closeness to threshold (60), then name
        if len(dev) < MIN_DEV_PER_LANG:
            need = MIN_DEV_PER_LANG - len(dev)
            candidates = sorted(
                heldout,
                key=lambda e: (60 - raw_eval_score(str(e["name"])), str(e["name"])),
            )
            for c in candidates[:need]:
                roles[str(c["name"])] = "dev"
        elif len(heldout) < MIN_HELDOUT_PER_LANG:
            need = MIN_HELDOUT_PER_LANG - len(heldout)
            candidates = sorted(
                dev,
                key=lambda e: (raw_eval_score(str(e["name"])) - 60, str(e["name"])),
            )
            for c in candidates[:need]:
                roles[str(c["name"])] = "heldout"

    updated: list[dict[str, Any]] = []
    for entry in entries:
        item = dict(entry)
        item["eval_role"] = roles[str(entry["name"])]
        item["ml_split"] = "unassigned"
        updated.append(item)
    return updated


def load_manifest_roles(manifest_path: Path) -> dict[str, str]:
    """Return mapping of repo_name -> eval_role ('dev' | 'heldout')."""
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = data.get("repos", []) if isinstance(data, dict) else []
    roles: dict[str, str] = {}
    has_missing = any("eval_role" not in e for e in entries)
    resolved = assign_eval_roles(entries) if has_missing else entries
    for e in resolved:
        roles[str(e["name"])] = str(e["eval_role"])
    return roles


def save_manifest_and_lock(
    manifest_path: Path,
    lock_path: Path,
    entries: list[dict[str, Any]],
) -> None:
    """Persist updated manifest.yaml and manifest.lock.json deterministically."""
    manifest_path.write_text(
        yaml.safe_dump({"repos": entries}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    lock_data: dict[str, Any] = {}
    if lock_path.is_file():
        lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
    for e in entries:
        name = str(e["name"])
        existing = dict(lock_data.get(name, {}))
        existing.update(
            {
                "url": e["url"],
                "commit": e.get("pinned_commit", existing.get("commit", "unverified")),
                "primary_language": e["primary_language"],
                "licence": e.get("licence", "unverified"),
                "eval_role": e["eval_role"],
                "ml_split": e.get("ml_split", "unassigned"),
            }
        )
        lock_data[name] = existing
    lock_path.write_text(json.dumps(lock_data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def check_heldout_leakage(
    manifest_path: Path,
    tests_dir: Path,
) -> list[str]:
    """Return violation messages if any held-out or ml_split=test repo appears inside tests/."""
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    entries: list[dict[str, Any]] = data.get("repos", []) if isinstance(data, dict) else []
    roles = load_manifest_roles(manifest_path)
    protected: dict[str, str] = {}
    for e in entries:
        name = str(e["name"])
        reasons: list[str] = []
        if roles.get(name) == "heldout":
            reasons.append("eval_role=heldout")
        if str(e.get("ml_split", "unassigned")) == "test":
            reasons.append("ml_split=test")
        if reasons:
            protected[name] = "+".join(reasons)
    heldout_names = sorted(protected.keys())
    if not heldout_names or not tests_dir.is_dir():
        return []

    violations: list[str] = []
    # Match corpus/repos/<heldout> or explicit heldout path strings in tests/
    patterns = [
        (
            name,
            re.compile(
                rf"(?:corpus[/\\]repos[/\\]|tests[/\\]fixtures[/\\]|bench[/\\]dbs[/\\]){re.escape(name)}\b",
                re.IGNORECASE,
            ),
        )
        for name in heldout_names
    ]

    for p in sorted(tests_dir.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix.lower() not in (
            ".py",
            ".json",
            ".yaml",
            ".yml",
            ".md",
            ".txt",
            ".cfg",
            ".toml",
        ):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for name, pat in patterns:
            if pat.search(text):
                violations.append(f"Held-out repo '{name}' referenced in {p.as_posix()}")
    return violations

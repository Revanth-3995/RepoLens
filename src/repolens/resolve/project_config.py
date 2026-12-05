"""Offline project config parsers: tsconfig.json, package.json, compile_commands.json."""

from __future__ import annotations

import json
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_JSON_LINE_COMMENT_RE = re.compile(r"(?m)//.*$")
_JSON_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_JSON_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")


@dataclass(slots=True)
class TsConfigPaths:
    """Resolved tsconfig baseUrl and path alias mappings."""

    base_url: str = ""
    paths: dict[str, list[str]] = field(default_factory=dict)


@dataclass(slots=True)
class ProjectConfigs:
    """Repository-level config metadata parsed purely offline."""

    tsconfig: TsConfigPaths = field(default_factory=TsConfigPaths)
    workspace_packages: dict[str, str] = field(default_factory=dict)  # pkg_name -> entry_rel_path
    c_include_dirs: list[str] = field(default_factory=list)


def _load_json_relaxed(path: Path) -> dict[str, Any] | None:
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    cleaned = _JSON_BLOCK_COMMENT_RE.sub("", raw)
    cleaned = _JSON_LINE_COMMENT_RE.sub("", cleaned)
    cleaned = _JSON_TRAILING_COMMA_RE.sub(r"\1", cleaned)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def load_project_configs(
    root_dir: Path,
    all_repo_paths: set[str],
    compile_commands_path: Path | None = None,
) -> ProjectConfigs:
    """Load tsconfig.json, package.json workspaces, and compile_commands.json offline."""
    cfg = ProjectConfigs()
    if not root_dir.is_dir():
        return cfg

    # 1. tsconfig.json (with single-repo extends resolution)
    ts_path = root_dir / "tsconfig.json"
    if ts_path.is_file():
        cfg.tsconfig = _parse_tsconfig(ts_path, root_dir, seen=set())

    # 2. package.json workspaces & root package entry
    pkg_json = root_dir / "package.json"
    if pkg_json.is_file():
        _collect_workspace_packages(pkg_json, root_dir, "", all_repo_paths, cfg.workspace_packages)

    # 3. compile_commands.json (-I include dirs)
    cc_path = compile_commands_path or (root_dir / "compile_commands.json")
    if cc_path.is_file():
        cfg.c_include_dirs = _parse_compile_commands(cc_path, root_dir)

    return cfg


def _parse_tsconfig(path: Path, root_dir: Path, seen: set[Path]) -> TsConfigPaths:
    resolved = path.resolve()
    if resolved in seen:
        return TsConfigPaths()
    seen.add(resolved)

    data = _load_json_relaxed(path)
    if data is None:
        return TsConfigPaths()

    result = TsConfigPaths()
    ext = data.get("extends")
    if isinstance(ext, str) and ext.startswith("."):
        parent_p = path.parent / ext
        if not parent_p.is_file() and parent_p.with_suffix(".json").is_file():
            parent_p = parent_p.with_suffix(".json")
        if parent_p.is_file():
            result = _parse_tsconfig(parent_p, root_dir, seen)

    comp = data.get("compilerOptions")
    if isinstance(comp, dict):
        base_url = comp.get("baseUrl")
        if isinstance(base_url, str):
            try:
                rel_dir = (path.parent / base_url).resolve().relative_to(root_dir.resolve())
                result.base_url = rel_dir.as_posix().strip(".")
            except ValueError:
                result.base_url = base_url.strip("./")
        paths = comp.get("paths")
        if isinstance(paths, dict):
            merged = dict(result.paths)
            for k, v in paths.items():
                if isinstance(k, str) and isinstance(v, list):
                    merged[k] = [str(item) for item in v]
            result.paths = merged
    return result


def _collect_workspace_packages(
    pkg_path: Path,
    root_dir: Path,
    rel_dir: str,
    all_repo_paths: set[str],
    out: dict[str, str],
) -> None:
    data = _load_json_relaxed(pkg_path)
    if data is None:
        return
    name = data.get("name")
    if isinstance(name, str) and name:
        entry = _pick_pkg_entry(data, rel_dir, all_repo_paths)
        if entry is not None:
            out[name] = entry

    workspaces = data.get("workspaces")
    ws_patterns: list[str] = []
    if isinstance(workspaces, list):
        ws_patterns = [str(w) for w in workspaces]
    elif isinstance(workspaces, dict) and isinstance(workspaces.get("packages"), list):
        ws_patterns = [str(w) for w in workspaces["packages"]]

    for pat in ws_patterns:
        clean_pat = pat.strip().rstrip("/")
        if clean_pat.endswith("/*"):
            parent_rel = clean_pat[:-2].strip("./")
            parent_dir = root_dir / parent_rel
            if parent_dir.is_dir():
                for child in sorted(parent_dir.iterdir(), key=lambda p: p.name):
                    sub_pkg = child / "package.json"
                    if sub_pkg.is_file():
                        sub_rel = f"{parent_rel}/{child.name}" if parent_rel else child.name
                        _collect_workspace_packages(sub_pkg, root_dir, sub_rel, all_repo_paths, out)
        elif "*" not in clean_pat:
            sub_dir = root_dir / clean_pat
            sub_pkg = sub_dir / "package.json"
            if sub_pkg.is_file():
                _collect_workspace_packages(
                    sub_pkg, root_dir, clean_pat.strip("./"), all_repo_paths, out
                )


def _pick_pkg_entry(
    data: dict[str, Any],
    rel_dir: str,
    all_repo_paths: set[str],
) -> str | None:
    candidates: list[str] = []
    for key in ("types", "typings", "module", "main"):
        val = data.get(key)
        if isinstance(val, str):
            candidates.append(val)
    exports = data.get("exports")
    if isinstance(exports, str):
        candidates.append(exports)
    elif isinstance(exports, dict):
        dot = exports.get(".")
        if isinstance(dot, str):
            candidates.append(dot)
        elif isinstance(dot, dict):
            for subk in ("import", "default", "require", "types"):
                if isinstance(dot.get(subk), str):
                    candidates.append(str(dot[subk]))

    candidates.extend(["src/index.ts", "src/index.tsx", "src/index.js", "index.ts", "index.js"])
    for cand in candidates:
        norm = (
            posixpath.normpath(posixpath.join(rel_dir, cand))
            if rel_dir
            else posixpath.normpath(cand)
        )
        if norm in all_repo_paths:
            return norm
        for ext in (".ts", ".tsx", ".js", ".jsx"):
            if f"{norm}{ext}" in all_repo_paths:
                return f"{norm}{ext}"
    return None


def _parse_compile_commands(cc_path: Path, root_dir: Path) -> list[str]:
    try:
        data = json.loads(cc_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return []
    if not isinstance(data, list):
        return []

    dirs: list[str] = []
    seen: set[str] = set()
    root_res = root_dir.resolve()

    for entry in data:
        if not isinstance(entry, dict):
            continue
        base_dir = Path(str(entry.get("directory", root_dir)))
        args: list[str] = []
        if isinstance(entry.get("arguments"), list):
            args = [str(a) for a in entry["arguments"]]
        elif isinstance(entry.get("command"), str):
            args = str(entry["command"]).split()

        i = 0
        while i < len(args):
            a = args[i]
            inc: str | None = None
            if a == "-I" and i + 1 < len(args):
                inc = args[i + 1]
                i += 2
            elif a.startswith("-I") and len(a) > 2:
                inc = a[2:]
                i += 1
            elif a == "-isystem" and i + 1 < len(args):
                inc = args[i + 1]
                i += 2
            else:
                i += 1
            if inc:
                inc_path = Path(inc)
                resolved = (
                    inc_path.resolve()
                    if inc_path.is_absolute()
                    else (base_dir / inc_path).resolve()
                )
                try:
                    rel = resolved.relative_to(root_res).as_posix()
                    if rel not in seen:
                        seen.add(rel)
                        dirs.append(rel)
                except ValueError:
                    pass
    return dirs

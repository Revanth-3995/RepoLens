"""Deterministic Artifact-Aware Build, CI, Container, Manifest & Schema Analyzer.

Inspired by CodeWiki's `artifact.py` (MIT License, Copyright (c) 2025 FSoft-AI4Code),
implemented cleanly over RepoLens's GraphIR and on-disk workspace without mutating
Phase 1-4 SQLite snapshots or `graph_hash`.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.graph.ir import FileRecord, GraphIR

CLASS_PRIORITY: tuple[str, ...] = (
    "manifest",
    "build",
    "container",
    "ci",
    "packaging",
    "test_infra",
    "schema",
    "config",
    "script",
)

_CI_NAMES = frozenset(
    {
        ".gitlab-ci.yml",
        "jenkinsfile",
        ".travis.yml",
        "azure-pipelines.yml",
        "appveyor.yml",
        ".appveyor.yml",
        "bitbucket-pipelines.yml",
        "cloudbuild.yaml",
        "cloudbuild.yml",
        ".drone.yml",
    }
)

_MANIFEST_NAMES = frozenset(
    {
        "package.json",
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "cargo.toml",
        "go.mod",
        "gemfile",
        "pnpm-workspace.yaml",
        "lerna.json",
        "nx.json",
        "turbo.json",
        "composer.json",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "settings.gradle",
        "settings.gradle.kts",
        "build.sbt",
        "package.swift",
        "build.zig.zon",
        "pubspec.yaml",
        "pipfile",
        "environment.yml",
        "environment.yaml",
        "manifest.in",
        "procfile",
    }
)

_MANIFEST_EXTS = frozenset({".gemspec", ".csproj", ".fsproj", ".vbproj", ".sln", ".podspec"})
_MANIFEST_RES = (
    re.compile(r"^requirements[\w.-]*\.txt$", re.IGNORECASE),
    re.compile(r"^tsconfig[\w.-]*\.json$", re.IGNORECASE),
)

_BUILD_NAMES = frozenset(
    {
        "makefile",
        "gnumakefile",
        "build.rs",
        "cmakelists.txt",
        "rakefile",
        "build",
        "build.gn",
        "build.bazel",
        "workspace",
        "meson.build",
        "sconstruct",
        "sconscript",
        "build.xml",
        "gulpfile.js",
        "gruntfile.js",
        "build.zig",
    }
)
_BUILD_EXTS = frozenset({".gn", ".gni", ".gradle", ".rake", ".mk", ".cmake", ".bzl", ".ninja"})
_BUILD_CONFIG_RE = re.compile(
    r"^(webpack|rollup|vite|esbuild|tsup|babel)\.config\.[cm]?[jt]s$", re.IGNORECASE
)

_TEST_INFRA_NAMES = frozenset(
    {"pytest.ini", "tox.ini", "conftest.py", ".coveragerc", "codecov.yml", "noxfile.py"}
)
_TEST_INFRA_RE = re.compile(
    r"^(jest|vitest|playwright|cypress|wdio|mocha)\.(config|workspace)\.[\w.]+$", re.IGNORECASE
)
_SCHEMA_EXTS = frozenset({".proto", ".fbs", ".avsc", ".thrift", ".graphql", ".gql", ".capnp", ".xsd"})
_SCHEMA_RE = re.compile(r"^(openapi|swagger)[\w.-]*\.(ya?ml|json)$", re.IGNORECASE)
_CONFIG_EXTS = frozenset({".toml", ".yml", ".yaml", ".ini", ".cfg", ".conf", ".properties", ".tf", ".nix"})
_SCRIPT_EXTS = frozenset({".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd"})

_PATH_TOKEN_RE = re.compile(
    r"(?<![\w@:/$-])((?:[\w.-]+/)*[\w.-]+\.(?:py|sh|bash|js|mjs|cjs|ts|tsx|jsx|rb|ps1|mk|toml|ya?ml|json|cfg|ini|java|kt|go|rs|c|cc|cpp|h|hpp|cs|php|proto))\b"
)
_PY_MOD_RE = re.compile(r"\bpython[0-9.]*\s+-m\s+([A-Za-z_][\w.]*)")
_MAKE_TARGET_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:(?![=:])", re.MULTILINE)
_DOCKER_STAGE_RE = re.compile(r"^\s*FROM\s+([^\s]+)(?:\s+AS\s+([A-Za-z0-9_.-]+))?", re.IGNORECASE | re.MULTILINE)
_CI_JOB_RE = re.compile(r"^  ([A-Za-z0-9_.-]+):\s*$", re.MULTILINE)


def classify_artifact(rel_path: str) -> str | None:
    """Classify a repository-relative path into an artifact category, or None if plain code/asset."""
    norm = rel_path.replace("\\", "/").lstrip("/")
    name = posixpath.basename(norm)
    low = name.lower()
    parts = [p.lower() for p in norm.split("/") if p]
    ext = posixpath.splitext(low)[1]

    if any(seg in {".git", "node_modules", "__pycache__", "dist", "build", "venv", ".venv"} for seg in parts[:-1]):
        return None
    if low in {"dockerfile"} or low.startswith("dockerfile.") or low.startswith("docker-compose") or low.startswith("compose."):
        return "container"
    if ".github" in parts and "workflows" in parts and ext in {".yml", ".yaml"}:
        return "ci"
    if ".circleci" in parts and low == "config.yml":
        return "ci"
    if low in _CI_NAMES:
        return "ci"
    if low in _MANIFEST_NAMES or ext in _MANIFEST_EXTS or any(p.match(low) for p in _MANIFEST_RES):
        return "manifest"
    if low in _TEST_INFRA_NAMES or _TEST_INFRA_RE.match(low):
        return "test_infra"
    if low in _BUILD_NAMES or ext in _BUILD_EXTS or _BUILD_CONFIG_RE.match(low):
        return "build"
    if ext in _SCHEMA_EXTS or _SCHEMA_RE.match(low):
        return "schema"
    if ext in _SCRIPT_EXTS:
        return "script"
    if ext in _CONFIG_EXTS or low in {".pre-commit-config.yaml", ".editorconfig", ".env.example"}:
        return "config"
    return None


def _extract_units(artifact_class: str, rel_path: str, text: str) -> list[dict[str, str]]:
    """Extract structured units (CI jobs, Makefile targets, package scripts, Docker stages)."""
    units: list[dict[str, str]] = []
    name = posixpath.basename(rel_path).lower()

    if artifact_class == "manifest" and name == "package.json":
        try:
            data = json.loads(text)
            scripts = data.get("scripts")
            if isinstance(scripts, dict):
                for k, v in sorted(scripts.items())[:25]:
                    units.append({"kind": "npm_script", "name": str(k), "detail": str(v)[:120]})
        except Exception:
            pass
    elif artifact_class == "manifest" and name == "pyproject.toml":
        try:
            data = tomllib.loads(text)
            scripts = data.get("project", {}).get("scripts", {})
            if isinstance(scripts, dict):
                for k, v in sorted(scripts.items())[:25]:
                    units.append({"kind": "cli_entrypoint", "name": str(k), "detail": str(v)[:120]})
        except Exception:
            pass
    elif artifact_class == "build" and ("makefile" in name or name.endswith(".mk")):
        seen: set[str] = set()
        for m in _MAKE_TARGET_RE.finditer(text):
            tgt = m.group(1)
            if tgt.startswith(".") or tgt in seen:
                continue
            seen.add(tgt)
            units.append({"kind": "make_target", "name": tgt, "detail": f"Makefile target `{tgt}`"})
            if len(units) >= 25:
                break
    elif artifact_class == "container" and "dockerfile" in name:
        for m in _DOCKER_STAGE_RE.finditer(text):
            base_img = m.group(1)
            alias = m.group(2) or base_img
            units.append({"kind": "docker_stage", "name": alias, "detail": f"FROM {base_img}"})
    elif artifact_class == "ci":
        in_jobs = False
        for line in text.splitlines():
            s = line.strip()
            if s == "jobs:":
                in_jobs = True
                continue
            if in_jobs and line and not line.startswith(" ") and not line.startswith("#"):
                break
            if in_jobs:
                jm = re.match(r"^  ([A-Za-z0-9_.-]+):\s*$", line)
                if jm:
                    units.append({"kind": "ci_job", "name": jm.group(1), "detail": f"CI job `{jm.group(1)}`"})
                    if len(units) >= 25:
                        break
    return units


def _read_artifact_head(
    graph: GraphIR, rel_path: str, root_dir: Path | None, max_bytes: int = 24_576
) -> str:
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None:
        return ""
    fp = base if graph.snapshot.input_kind == "single_file" else base / rel_path
    if not fp.is_file():
        return ""
    try:
        with fp.open("rb") as fh:
            raw = fh.read(max_bytes)
        if b"\x00" in raw:
            return ""
        return raw.decode("utf-8", errors="replace")
    except OSError:
        return ""


def analyze_artifacts(
    graph: GraphIR,
    *,
    root_dir: Path | None = None,
    max_files: int = 200,
) -> dict[str, Any]:
    """Discover build, CI, container, manifest, schema & config artifacts and link them to code."""
    indexed_paths = {f.repo_rel_path: f for f in graph.files}
    by_basename: dict[str, list[str]] = {}
    for p in indexed_paths:
        by_basename.setdefault(posixpath.basename(p).lower(), []).append(p)

    # Also scan root_dir for dot-files/CI files that might have been skipped or Tier-0
    candidate_paths: set[str] = set(indexed_paths.keys())
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is not None and base.is_dir():
        for root, dirs, files in os.walk(base, followlinks=False):
            dirs[:] = sorted(
                d
                for d in dirs
                if d not in {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".repolens"}
            )
            for fn in sorted(files):
                rel = Path(root, fn).relative_to(base).as_posix()
                if classify_artifact(rel) is not None:
                    candidate_paths.add(rel)
            if len(candidate_paths) > len(indexed_paths) + max_files:
                break

    artifacts: list[dict[str, Any]] = []
    edges: list[dict[str, str]] = []
    class_counts: Counter[str] = Counter()

    for rel in sorted(candidate_paths):
        cat = classify_artifact(rel)
        if cat is None:
            continue
        frec: FileRecord | None = indexed_paths.get(rel)
        text = _read_artifact_head(graph, rel, root_dir)
        units = _extract_units(cat, rel, text) if text else []

        # Link path/module references from artifact text to indexed repository files
        linked_files: set[str] = set()
        if text:
            for m in _PATH_TOKEN_RE.finditer(text):
                tok = m.group(1).lstrip("./")
                if tok in indexed_paths and tok != rel:
                    linked_files.add(tok)
                else:
                    bname = posixpath.basename(tok).lower()
                    for cand in by_basename.get(bname, []):
                        if cand != rel and cand.endswith(tok):
                            linked_files.add(cand)
            for m in _PY_MOD_RE.finditer(text):
                mod_rel = m.group(1).replace(".", "/") + ".py"
                for cand in indexed_paths:
                    if cand.endswith(mod_rel):
                        linked_files.add(cand)

        for lf in sorted(linked_files)[:20]:
            edges.append({"src": rel, "dst": lf, "kind": f"artifact_{cat}"})

        class_counts[cat] += 1
        artifacts.append(
            {
                "path": rel,
                "category": cat,
                "language": frec.language if frec else posixpath.splitext(rel)[1].lstrip(".") or "config",
                "loc_total": frec.loc_total if frec else (len(text.splitlines()) if text else 0),
                "units": units,
                "linked_files": sorted(linked_files)[:20],
            }
        )
        if len(artifacts) >= max_files:
            break

    priority_idx = {c: i for i, c in enumerate(CLASS_PRIORITY)}
    artifacts.sort(key=lambda a: (priority_idx.get(a["category"], 99), a["path"]))

    return {
        "total_artifacts": len(artifacts),
        "by_category": dict(sorted(class_counts.items())),
        "artifacts": artifacts,
        "edges": edges,
        "label": "EXTRACTED_FACT",
        "note": "Build, CI, container, manifest, schema, and config files linked statically to source paths.",
    }

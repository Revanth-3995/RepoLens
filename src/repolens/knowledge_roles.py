"""Shared path roles and declared repository entry points."""
from __future__ import annotations

import json
import tomllib
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any


def file_scope(path: str, is_test: bool = False) -> str:
    parts = PurePosixPath(path.replace("\\", "/").lower()).parts
    if not parts:
        return "unknown"
    dirs, name = set(parts[:-1]), parts[-1]
    if dirs & {"vendor", "node_modules", "third_party", "third-party"}:
        return "vendored"
    if dirs & {"generated", "__generated__", "dist", "build"} or name.endswith((".pb.go", "_pb2.py", ".generated.ts")):
        return "generated"
    if dirs & {"bench", "benchmarks", "benchmark", "research", "paper", "results", "bench_out", "corpus"}:
        return "research"
    if dirs & {"fixtures", "__fixtures__", "testdata"}:
        return "fixture"
    if is_test or dirs & {"tests", "test", "__tests__", "spec", "specs"} or name.startswith("test_") or name.endswith(("_test.go", ".test.ts", ".spec.ts", ".test.js", ".spec.js")):
        return "test"
    if dirs & {"tutorial", "tutorials", "docs_src"}:
        return "tutorial"
    if dirs & {"example", "examples", "samples"}:
        return "example"
    if PurePosixPath(name).suffix in {".md", ".rst", ".adoc"} or dirs & {"docs", "documentation"}:
        return "documentation"
    if dirs & {"scripts", "tools", "devtools"}:
        return "development"
    if name in {"pyproject.toml", "package.json", "go.mod", "pom.xml", "makefile", "dockerfile"}:
        return "configuration"
    return "production"


@lru_cache(maxsize=32)
def declared_entries(root: str, graph_hash: str) -> dict[str, tuple[str, str]]:
    """Map repository paths to declared symbol and evidence for this snapshot."""
    del graph_hash
    base = Path(root)
    out: dict[str, tuple[str, str]] = {}
    try:
        p = base / "pyproject.toml"
        data = tomllib.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
        project = data.get("project", {})
        scripts = project.get("scripts", {})
        for command, target in scripts.items():
            if not isinstance(target, str):
                continue
            module, _, symbol = target.partition(":")
            rel = module.replace(".", "/")
            for candidate in (f"src/{rel}.py", f"{rel}.py", f"src/{rel}/__init__.py", f"{rel}/__init__.py"):
                if (base / candidate).is_file():
                    out[candidate] = (symbol or module, f"Declared CLI command {command} in pyproject.toml")
                    break
    except (OSError, ValueError, AttributeError):
        pass
    try:
        p = base / "package.json"
        data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
        def add(value: Any, label: str) -> None:
            if isinstance(value, str) and value.startswith(("./", "src/", "lib/")):
                rel = value.removeprefix("./")
                if ".." not in PurePosixPath(rel).parts:
                    out.setdefault(rel, ("", f"Package {label} declaration"))
            elif isinstance(value, dict):
                for item in value.values():
                    add(item, label)
        for key in ("main", "exports", "bin"):
            add(data.get(key), key)
    except (OSError, ValueError, AttributeError):
        pass
    return out

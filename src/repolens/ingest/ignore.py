"""Ignore rule matching (.gitignore + built-in excludes) and test-path heuristics."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pathspec

from repolens.config import (
    BUILTIN_IGNORE_DIRS,
    BUILTIN_IGNORE_FILENAMES,
    BUILTIN_IGNORE_SUFFIXES,
)

_TEST_DIR_NAMES: frozenset[str] = frozenset(
    {"test", "tests", "__tests__", "spec", "specs", "testdata"}
)

_GENERATED_SUFFIXES: frozenset[str] = frozenset(
    {
        ".min.js",
        ".min.mjs",
        ".min.cjs",
        ".min.css",
        ".bundle.js",
        ".chunk.js",
        ".map",
        ".pb.go",
        ".pb2.py",
        "_pb2.py",
        "_pb2_grpc.py",
        ".g.dart",
        ".freezed.dart",
        ".generated.ts",
        ".generated.go",
    }
)


class IgnoreMatcher:
    """Combines built-in excludes with hierarchical .gitignore rules."""

    def __init__(
        self,
        root_dir: Path,
        respect_gitignore: bool = True,
        extra_ignore_dirs: frozenset[str] = frozenset(),
    ) -> None:
        self.root_dir = root_dir
        self.respect_gitignore = respect_gitignore
        self.ignore_dirs = BUILTIN_IGNORE_DIRS | extra_ignore_dirs
        self._specs: list[tuple[str, pathspec.PathSpec[Any]]] = []
        if respect_gitignore:
            self.load_gitignore(root_dir, "")

    def load_gitignore(self, directory: Path, rel_dir_posix: str) -> None:
        """Load a .gitignore file inside `directory` if present."""
        if not self.respect_gitignore:
            return
        gi_path = directory / ".gitignore"
        if not gi_path.is_file():
            return
        try:
            lines = gi_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return
        spec = pathspec.PathSpec.from_lines("gitignore", lines)
        self._specs.append((rel_dir_posix, spec))

    def is_dir_ignored(self, rel_posix: str, dirname: str) -> bool:
        """Return True if a directory should be pruned from traversal."""
        if dirname in self.ignore_dirs:
            return True
        return self._matches_gitignore(rel_posix, is_dir=True)

    def is_file_ignored(self, rel_posix: str, filename: str) -> str | None:
        """Return an ignore reason string if the file is ignored, else None."""
        lower_name = filename.lower()
        if filename in BUILTIN_IGNORE_FILENAMES or lower_name in BUILTIN_IGNORE_FILENAMES:
            return "IGNORED_LOCKFILE"
        for suffix in BUILTIN_IGNORE_SUFFIXES:
            if lower_name.endswith(suffix):
                if suffix in _GENERATED_SUFFIXES:
                    return "IGNORED_GENERATED"
                return "IGNORED_BINARY_EXT"
        if self._matches_gitignore(rel_posix, is_dir=False):
            return "IGNORED_GITIGNORE"
        return None

    def _matches_gitignore(self, rel_posix: str, is_dir: bool) -> bool:
        if not self.respect_gitignore:
            return False
        for base_rel, spec in self._specs:
            if base_rel == "":
                candidate = rel_posix
            elif rel_posix == base_rel:
                continue
            elif rel_posix.startswith(base_rel + "/"):
                candidate = rel_posix[len(base_rel) + 1 :]
            else:
                continue
            target = f"{candidate}/" if is_dir else candidate
            if spec.match_file(target):
                return True
        return False


def is_test_path(repo_rel_path: str) -> bool:
    """Heuristic test-file detector from canonical POSIX repo-relative path."""
    parts = [p.lower() for p in repo_rel_path.split("/") if p]
    if any(part in _TEST_DIR_NAMES for part in parts[:-1]):
        return True
    filename = parts[-1] if parts else ""
    return (
        filename.startswith("test_")
        or filename.endswith("_test.py")
        or filename.endswith("_test.go")
        or filename.endswith("_test.c")
        or filename.endswith("_test.cpp")
        or filename.endswith("_test.cc")
        or filename.endswith(".test.js")
        or filename.endswith(".spec.js")
        or filename.endswith(".test.jsx")
        or filename.endswith(".spec.jsx")
        or filename.endswith(".test.ts")
        or filename.endswith(".spec.ts")
        or filename.endswith(".test.tsx")
        or filename.endswith(".spec.tsx")
        or filename.endswith("test.java")
        or filename.endswith("tests.java")
    )

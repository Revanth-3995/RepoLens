"""Offline tree-sitter grammar loading, query caching, and byte-span helpers."""

from __future__ import annotations

import importlib.metadata
from functools import lru_cache
from pathlib import Path
from typing import Any

import tree_sitter
import tree_sitter_c
import tree_sitter_cpp
import tree_sitter_go
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_typescript

QUERIES_DIR = Path(__file__).resolve().parent / "queries"

GRAMMAR_PACKAGES: tuple[str, ...] = (
    "tree-sitter",
    "tree-sitter-python",
    "tree-sitter-javascript",
    "tree-sitter-typescript",
    "tree-sitter-java",
    "tree-sitter-go",
    "tree-sitter-c",
    "tree-sitter-cpp",
)


@lru_cache(maxsize=16)
def get_ts_language(grammar_key: str) -> Any:
    """Load a pinned compiled tree-sitter Language purely offline."""
    loaders = {
        "python": tree_sitter_python.language,
        "javascript": tree_sitter_javascript.language,
        "typescript": tree_sitter_typescript.language_typescript,
        "tsx": tree_sitter_typescript.language_tsx,
        "java": tree_sitter_java.language,
        "go": tree_sitter_go.language,
        "c": tree_sitter_c.language,
        "cpp": tree_sitter_cpp.language,
    }
    if grammar_key not in loaders:
        raise KeyError(f"Unsupported tree-sitter grammar key: {grammar_key}")
    return tree_sitter.Language(loaders[grammar_key]())


def make_parser(grammar_key: str) -> Any:
    """Create a fresh tree-sitter Parser instance for stateless per-file use."""
    return tree_sitter.Parser(get_ts_language(grammar_key))


@lru_cache(maxsize=16)
def load_query(grammar_key: str, query_filename: str) -> Any:
    """Load and compile an .scm query file once per grammar."""
    lang = get_ts_language(grammar_key)
    scm_path = QUERIES_DIR / query_filename
    scm_text = scm_path.read_text(encoding="utf-8")
    return tree_sitter.Query(lang, scm_text)


def run_query(
    grammar_key: str,
    query_filename: str,
    root_node: Any,
) -> list[tuple[int, dict[str, list[Any]]]]:
    """Execute a compiled .scm query against a tree-sitter AST node."""
    query = load_query(grammar_key, query_filename)
    cursor = tree_sitter.QueryCursor(query)
    matches: list[tuple[int, dict[str, list[Any]]]] = cursor.matches(root_node)
    return matches


def node_text(node: Any, raw_bytes: bytes) -> str:
    """Decode a tree-sitter node's exact byte span as UTF-8 (with replacement)."""
    return raw_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def node_span(node: Any) -> tuple[int, int, int, int, int, int]:
    """Return (start_line, start_col_byte, end_line, end_col_byte, start_byte, end_byte)."""
    s_row, s_col = node.start_point
    e_row, e_col = node.end_point
    return (
        int(s_row) + 1,
        int(s_col),
        int(e_row) + 1,
        int(e_col),
        int(node.start_byte),
        int(node.end_byte),
    )


def get_grammar_versions() -> dict[str, str]:
    """Return installed package versions for tree-sitter and all grammar packages."""
    versions: dict[str, str] = {}
    for pkg in GRAMMAR_PACKAGES:
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            versions[pkg] = "missing"
    return versions

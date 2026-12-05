"""Language-aware blank/comment/code LOC counter."""

from __future__ import annotations

_HASH_COMMENT_LANGS: frozenset[str] = frozenset(
    {
        "python",
        "shell",
        "yaml",
        "toml",
        "ruby",
        "perl",
        "r",
        "makefile",
        "dockerfile",
        "cmake",
    }
)

_SLASH_COMMENT_LANGS: frozenset[str] = frozenset(
    {
        "javascript",
        "typescript",
        "java",
        "go",
        "c",
        "cpp",
        "rust",
        "csharp",
        "kotlin",
        "swift",
        "scala",
        "php",
        "css",
        "scss",
    }
)


def count_loc(content: str, language: str) -> tuple[int, int, int, int]:
    """Count (total, code, comment, blank) lines deterministically."""
    if not content:
        return (0, 0, 0, 0)

    lines = content.splitlines()
    total = len(lines)
    blank = 0
    comment = 0
    code = 0

    use_hash = language in _HASH_COMMENT_LANGS
    use_slash = language in _SLASH_COMMENT_LANGS
    in_block_comment = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank += 1
            continue

        if use_slash:
            if in_block_comment:
                comment += 1
                if "*/" in stripped:
                    in_block_comment = False
                continue

            if stripped.startswith("//"):
                comment += 1
                continue

            if stripped.startswith("/*"):
                comment += 1
                if "*/" not in stripped[2:]:
                    in_block_comment = True
                continue

        if use_hash and stripped.startswith("#"):
            comment += 1
            continue

        code += 1

    return (total, code, comment, blank)

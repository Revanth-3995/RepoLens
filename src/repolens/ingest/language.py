"""Language detection by extension, filename, C/C++ header heuristic, and shebang."""

from __future__ import annotations

from pathlib import PurePosixPath

_EXTENSION_MAP: dict[str, str] = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".go": "go",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".hh": "cpp",
    ".hxx": "cpp",
    ".ipp": "cpp",
    ".tpp": "cpp",
    ".md": "markdown",
    ".rst": "rst",
    ".txt": "text",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sql": "sql",
    ".sh": "shell",
    ".bash": "shell",
    ".zsh": "shell",
    ".rs": "rust",
    ".rb": "ruby",
    ".php": "php",
    ".kt": "kotlin",
    ".swift": "swift",
    ".cs": "csharp",
    ".ini": "ini",
    ".cfg": "ini",
    ".cmake": "cmake",
}

_FILENAME_MAP: dict[str, str] = {
    "makefile": "makefile",
    "gnumakefile": "makefile",
    "dockerfile": "dockerfile",
    "cmakelists.txt": "cmake",
    "license": "text",
    "readme": "text",
    "go.mod": "gomod",
}

_CPP_HEADER_MARKERS: tuple[bytes, ...] = (
    b"namespace ",
    b"class ",
    b"template<",
    b"template <",
    b"public:",
    b"private:",
    b"protected:",
    b"#include <iostream>",
    b"#include <vector>",
    b"#include <string>",
    b"constexpr ",
    b"noexcept",
    b"nullptr",
    b"typename ",
    b"decltype(",
    b"std::",
    b"FMT_BEGIN_NAMESPACE",
    b"DOCTEST_",
)


def detect_language(repo_rel_path: str, raw_bytes: bytes | None = None) -> str:
    """Detect canonical language identifier for a file."""
    path = PurePosixPath(repo_rel_path)
    name_lower = path.name.lower()

    if name_lower in _FILENAME_MAP:
        return _FILENAME_MAP[name_lower]

    ext = path.suffix.lower()
    if ext == ".h" and raw_bytes is not None:
        head = raw_bytes[:32768]
        if any(marker in head for marker in _CPP_HEADER_MARKERS):
            return "cpp"
        return "c"

    if ext in _EXTENSION_MAP:
        return _EXTENSION_MAP[ext]

    if raw_bytes:
        first_line = raw_bytes.split(b"\n", 1)[0].strip()
        if first_line.startswith(b"#!"):
            shebang = first_line.lower()
            if b"python" in shebang:
                return "python"
            if b"node" in shebang or b"deno" in shebang or b"bun" in shebang:
                return "javascript"
            if (
                b"bash" in shebang
                or b"zsh" in shebang
                or shebang.endswith(b"/sh")
                or b" sh" in shebang
            ):
                return "shell"
            if b"ruby" in shebang:
                return "ruby"

    return "text"

"""Runtime configuration, defaults, ignore rules, and limits for RepoLens."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_MAX_FILE_SIZE_BYTES: int = 1 * 1024 * 1024  # 1 MiB default (configurable)
DEFAULT_RANDOM_SEED: int = 42

# Directories excluded by default during traversal (matched by directory basename).
BUILTIN_IGNORE_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".bzr",
        "node_modules",
        "vendor",
        "dist",
        "build",
        "target",
        "out",
        ".next",
        ".nuxt",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".venv",
        "venv",
        "env",
        ".tox",
        ".nox",
        ".eggs",
        ".repolens",
        "coverage",
        ".gradle",
        ".idea",
        ".vscode",
    }
)

# Exact filenames excluded as lockfiles or noisy generated artifacts.
BUILTIN_IGNORE_FILENAMES: frozenset[str] = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "uv.lock",
        "poetry.lock",
        "Pipfile.lock",
        "Cargo.lock",
        "Gemfile.lock",
        "composer.lock",
        "go.sum",
        "flake.lock",
        "bun.lockb",
        "bun.lock",
        "shrinkwrap.yaml",
        ".DS_Store",
        "Thumbs.db",
    }
)

# Suffixes for minified/bundled/generated/compiled/binary files.
BUILTIN_IGNORE_SUFFIXES: tuple[str, ...] = (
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
    ".pyc",
    ".pyo",
    ".pyd",
    ".so",
    ".dll",
    ".dylib",
    ".exe",
    ".bin",
    ".obj",
    ".o",
    ".a",
    ".lib",
    ".class",
    ".jar",
    ".war",
    ".ear",
    ".wasm",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".bmp",
    ".tiff",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".tgz",
    ".bz2",
    ".xz",
    ".7z",
    ".rar",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".eot",
    ".mp3",
    ".mp4",
    ".wav",
    ".avi",
    ".mov",
    ".sqlite",
    ".db",
)


@dataclass(frozen=True, slots=True)
class IndexConfig:
    """Configuration for a single RepoLens indexing run."""

    target_path: Path
    out_dir: Path = Path(".repolens")
    languages: frozenset[str] | None = None
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES
    random_seed: int = DEFAULT_RANDOM_SEED
    respect_gitignore: bool = True
    extra_ignore_dirs: frozenset[str] = field(default_factory=frozenset)
    store_docstrings: str = "full"  # "full" | "truncated(N)" | "none"
    store_signatures: bool = True
    providers: tuple[str, ...] = ("native",)
    fallback_name_match: str = "unique"  # "off" | "unique" | "all"
    jobs: int | str = 1  # int >= 1 or "auto"
    incremental: bool = False
    cache_dir: Path | None = None
    compile_commands: Path | None = None
    macro_ignore: frozenset[str] = field(default_factory=frozenset)

"""Shared access to indexed repository source for explanations and lessons."""

from pathlib import Path

from repolens.graph.ir import GraphIR


def read_source(graph: GraphIR, rel_path: str, root_dir: Path | None = None) -> bytes | None:
    """Read a repository file when it remains inside the indexed root."""
    base = root_dir or (Path(graph.snapshot.root_path) if graph.snapshot.root_path else None)
    if base is None or not rel_path:
        return None
    try:
        root = base.resolve()
        path = root if graph.snapshot.input_kind == "single_file" else (root / rel_path).resolve()
        if graph.snapshot.input_kind != "single_file" and not path.is_relative_to(root):
            return None
        return path.read_bytes() if path.is_file() else None
    except OSError:
        return None


def source_lines(graph: GraphIR, rel_path: str, root_dir: Path | None = None) -> list[str] | None:
    raw = read_source(graph, rel_path, root_dir)
    return raw.decode("utf-8", errors="replace").splitlines() if raw is not None else None

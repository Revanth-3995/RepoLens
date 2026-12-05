"""Robustness tests: edge cases (syntax errors, empty, binary, >max size, loops, unicode)."""

import contextlib
import os
from pathlib import Path

from repolens.config import IndexConfig
from repolens.graph.enums import EdgeStatus, NodeKind, ParseStatus
from repolens.pipeline import index_codebase


def test_robustness_edge_cases_and_edge_invariants(tmp_path: Path) -> None:
    repo = tmp_path / "edge_repo"
    repo.mkdir()

    # 1. Empty file
    (repo / "empty.py").write_bytes(b"")

    # 2. Non-UTF8 Python file
    (repo / "latin.py").write_bytes(b"# caf\xe9\ndef f():\n    return 1\n")

    # 3. Binary file (extension not in built-in binary list)
    (repo / "blob.dat").write_bytes(b"\x00\xff\xfe\x01\x02")

    # 4. 5MB+ file (default max_file_size_bytes is 1 MiB)
    (repo / "huge.py").write_bytes(b"x = 1\n" * 950_000)

    # 5. Syntax error Python file
    (repo / "broken.py").write_text("def ok():\n    pass\ndef bad(:\n", encoding="utf-8")

    # 6. Unicode identifiers across languages
    (repo / "unicode_id.py").write_text(
        "def café_func(α: int) -> int:\n    return α + 1\n",
        encoding="utf-8",
    )

    # 7. Deeply nested directory
    deep = repo
    for i in range(15):
        deep = deep / f"d{i}"
    deep.mkdir(parents=True)
    (deep / "leaf.js").write_text("export function leaf() { return 1; }\n", encoding="utf-8")

    # 8. Symlink loop (best-effort on Windows)
    with contextlib.suppress(OSError, NotImplementedError):
        os.symlink(repo, repo / "cycle", target_is_directory=True)

    res = index_codebase(IndexConfig(target_path=repo, out_dir=tmp_path / "out"))
    graph = res.graph

    by_path = {f.repo_rel_path: f for f in graph.files}
    assert by_path["empty.py"].parse_status == ParseStatus.PARSED
    assert by_path["latin.py"].parse_status == ParseStatus.PARSED
    assert by_path["blob.dat"].parse_status == ParseStatus.SKIPPED
    assert by_path["huge.py"].parse_status == ParseStatus.SKIPPED
    assert by_path["broken.py"].parse_status == ParseStatus.PARTIAL
    assert by_path["unicode_id.py"].parse_status == ParseStatus.PARSED

    # Unicode function symbol captured cleanly
    fn_names = {n.name for n in graph.nodes if n.kind == NodeKind.FUNCTION}
    assert "café_func" in fn_names
    assert "leaf" in fn_names
    assert "ok" in fn_names

    # Invariant: every edge's src exists; dst exists OR dst is None with non-resolved status
    node_ids = {n.id for n in graph.nodes}
    for edge in graph.edges:
        assert edge.src in node_ids
        if edge.dst is None:
            assert edge.status in (
                EdgeStatus.UNRESOLVED,
                EdgeStatus.AMBIGUOUS,
                EdgeStatus.DYNAMIC,
            )
        else:
            assert edge.dst in node_ids

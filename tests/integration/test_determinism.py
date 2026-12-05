"""Determinism tests: repeat runs and CRLF-vs-LF invariance."""

import json
import shutil
from pathlib import Path

from repolens.config import IndexConfig
from repolens.graph.enums import NodeKind
from repolens.ingest import SourceReader
from repolens.pipeline import index_codebase
from repolens.store import SQLiteStore

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


def test_repeat_indexing_is_byte_identical(tmp_path: Path) -> None:
    repo = FIXTURES_DIR / "python"
    r1 = index_codebase(IndexConfig(target_path=repo, out_dir=tmp_path / "run1"))
    r2 = index_codebase(IndexConfig(target_path=repo, out_dir=tmp_path / "run2"))

    assert r1.graph.snapshot.graph_hash == r2.graph.snapshot.graph_hash
    assert r1.graph.snapshot.id == r2.graph.snapshot.id

    with SQLiteStore(r1.db_path) as s1, SQLiteStore(r2.db_path) as s2:
        j1 = json.loads(s1.export_json())
        j2 = json.loads(s2.export_json())

    # created_at is timestamped; everything else in exported JSON must match identically.
    j1["snapshot"].pop("created_at")
    j2["snapshot"].pop("created_at")
    assert j1 == j2


def test_crlf_vs_lf_symbol_and_edge_id_determinism(tmp_path: Path) -> None:
    lf_dir = tmp_path / "lf" / "python"
    crlf_dir = tmp_path / "crlf" / "python"
    shutil.copytree(FIXTURES_DIR / "python", lf_dir)
    shutil.copytree(FIXTURES_DIR / "python", crlf_dir)

    for dir_path, newline in ((lf_dir, b"\n"), (crlf_dir, b"\r\n")):
        for p in dir_path.rglob("*.py"):
            raw = p.read_bytes().replace(b"\r\n", b"\n")
            if newline == b"\r\n":
                raw = raw.replace(b"\n", b"\r\n")
            p.write_bytes(raw)

    res_lf = index_codebase(IndexConfig(target_path=lf_dir, out_dir=tmp_path / "out_lf"))
    res_crlf = index_codebase(IndexConfig(target_path=crlf_dir, out_dir=tmp_path / "out_crlf"))

    # Node IDs and Edge IDs (and line/col) are invariant under LF vs CRLF;
    # raw-byte content_hash and byte offsets reflect actual on-disk bytes.
    lf_nodes = [
        (n.id, n.kind, n.qualified_name, n.start_line, n.start_col) for n in res_lf.graph.nodes
    ]
    crlf_nodes = [
        (n.id, n.kind, n.qualified_name, n.start_line, n.start_col) for n in res_crlf.graph.nodes
    ]
    assert lf_nodes == crlf_nodes

    lf_edges = [(e.id, e.src, e.dst, e.kind, e.status, e.target_name) for e in res_lf.graph.edges]
    crlf_edges = [
        (e.id, e.src, e.dst, e.kind, e.status, e.target_name) for e in res_crlf.graph.edges
    ]
    assert lf_edges == crlf_edges

    # Verify SourceReader slices exact CRLF function body using stored start_byte/end_byte
    reader = SourceReader()
    files_by_id = {f.id: f for f in res_crlf.graph.files}
    greet_node = next(
        n for n in res_crlf.graph.nodes if n.kind == NodeKind.FUNCTION and n.name == "greet"
    )
    assert greet_node.file_id is not None
    assert greet_node.start_byte is not None and greet_node.end_byte is not None
    body = reader.read_text(
        res_crlf.graph.snapshot,
        files_by_id[greet_node.file_id],
        greet_node.start_byte,
        greet_node.end_byte,
    )
    assert body.startswith("def greet(")
    assert "return json.dumps" in body

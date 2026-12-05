"""Determinism tests for parallel extraction (--jobs) and incremental cache.db."""

import shutil
from pathlib import Path

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"


def test_parallel_jobs_produces_identical_graph_hash(tmp_path: Path) -> None:
    target = FIXTURES_DIR / "resolve" / "python"
    r1 = index_codebase(IndexConfig(target_path=target, out_dir=tmp_path / "j1", jobs=1))
    r2 = index_codebase(IndexConfig(target_path=target, out_dir=tmp_path / "j2", jobs=2))
    r4 = index_codebase(IndexConfig(target_path=target, out_dir=tmp_path / "j4", jobs=4))
    ra = index_codebase(IndexConfig(target_path=target, out_dir=tmp_path / "ja", jobs="auto"))

    assert r1.graph.snapshot.graph_hash == r2.graph.snapshot.graph_hash
    assert r1.graph.snapshot.graph_hash == r4.graph.snapshot.graph_hash
    assert r1.graph.snapshot.graph_hash == ra.graph.snapshot.graph_hash


def test_incremental_cache_matches_full_rebuild_across_edits(tmp_path: Path) -> None:
    repo = tmp_path / "py_repo"
    shutil.copytree(FIXTURES_DIR / "resolve" / "python", repo)
    cache_dir = tmp_path / "cache"

    # Run 1: populate cache
    inc1 = index_codebase(
        IndexConfig(
            target_path=repo,
            out_dir=tmp_path / "inc1",
            incremental=True,
            cache_dir=cache_dir,
        )
    )
    assert (cache_dir / "cache.db").is_file()
    assert inc1.report["options"]["cache_hits"] == 0
    assert inc1.report["options"]["cache_misses"] > 0

    # Run 2: warm 0-change cache hit
    inc2 = index_codebase(
        IndexConfig(
            target_path=repo,
            out_dir=tmp_path / "inc2",
            incremental=True,
            cache_dir=cache_dir,
        )
    )
    assert inc2.report["options"]["cache_hits"] > 0
    assert inc2.report["options"]["cache_misses"] == 0
    assert inc2.graph.snapshot.graph_hash == inc1.graph.snapshot.graph_hash

    # Modify one file, compare incremental vs fresh full rebuild
    sub_py = repo / "pkg" / "sub.py"
    sub_py.write_text(
        sub_py.read_text(encoding="utf-8") + "\ndef added_helper() -> int:\n    return 99\n",
        encoding="utf-8",
    )
    inc3 = index_codebase(
        IndexConfig(
            target_path=repo,
            out_dir=tmp_path / "inc3",
            incremental=True,
            cache_dir=cache_dir,
        )
    )
    full3 = index_codebase(
        IndexConfig(
            target_path=repo,
            out_dir=tmp_path / "full3",
            incremental=False,
        )
    )
    assert inc3.report["options"]["cache_hits"] >= 3
    assert inc3.report["options"]["cache_misses"] == 1
    assert inc3.graph.snapshot.graph_hash == full3.graph.snapshot.graph_hash

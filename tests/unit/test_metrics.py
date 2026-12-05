"""Unit tests for metrics: LOC counter, StageTimer, peak RSS, and RunReport."""

from pathlib import Path

from repolens.config import IndexConfig
from repolens.metrics import count_loc, get_peak_rss_bytes
from repolens.pipeline import index_codebase


def test_count_loc_variants() -> None:
    py_src = "# comment\n\ndef f():\n    return 1\n"
    assert count_loc(py_src, "python") == (4, 2, 1, 1)

    c_src = "/* block\ncomment */\n// line\nint main() { return 0; }\n\n"
    assert count_loc(c_src, "c") == (5, 1, 3, 1)


def test_pipeline_run_report_fields(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("def hello():\n    return 42\n", encoding="utf-8")
    out_dir = tmp_path / "out"
    res = index_codebase(IndexConfig(target_path=tmp_path, out_dir=out_dir))
    r = res.report
    assert r["files_seen"] == 1
    assert r["files_parsed"] == 1
    assert r["coverage"] == 1.0
    assert r["timings_ms"]["total"] >= 0.0
    assert r["db_size_bytes"] > 0
    assert get_peak_rss_bytes() >= 0
    assert "python_version" in r["environment"]
    assert "grammars" in r["environment"]
    assert res.report_path.is_file()

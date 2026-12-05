"""Unit tests for codebase discovery, ignore rules, language detection, and robustness."""

import contextlib
import os
from pathlib import Path

from repolens.config import IndexConfig
from repolens.graph.enums import ParseStatus, Tier
from repolens.ingest import discover_codebase


def test_single_file_uses_filename_as_repo_rel_path(tmp_path: Path) -> None:
    target = tmp_path / "sample.py"
    target.write_text("def hello():\n    return 1\n", encoding="utf-8")

    res = discover_codebase(IndexConfig(target_path=target), tier_lookup={"python": Tier.TIER_1})
    assert res.input_kind == "single_file"
    assert res.root_name == "sample.py"
    assert len(res.files) == 1
    assert res.files[0].repo_rel_path == "sample.py"
    assert res.files[0].language == "python"
    assert res.files[0].tier == Tier.TIER_1
    assert res.files[0].parse_status == ParseStatus.PARSED


def test_gitignore_builtin_excludes_and_edge_cases(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("ignored.py\nsecret_dir/\n", encoding="utf-8")
    (tmp_path / "ignored.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "secret_dir").mkdir()
    (tmp_path / "secret_dir" / "hidden.py").write_text("y = 2\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "pkg.js").write_text("console.log(1)\n", encoding="utf-8")

    (tmp_path / "main.py").write_text("print('ok')\n", encoding="utf-8")
    (tmp_path / "empty.py").write_bytes(b"")
    (tmp_path / "latin.py").write_bytes(b"# caf\xe9\nx = 1\n")
    (tmp_path / "image.bin").write_bytes(b"\x00\x01\x02\x03")
    (tmp_path / "raw_data.dat").write_bytes(b"\x00\x01\x02\x03")
    (tmp_path / "huge.py").write_bytes(b"a = 1\n" * 500)
    (tmp_path / "shebang_script").write_text("#!/usr/bin/env python3\nx = 1\n", encoding="utf-8")

    # Symlink loop test (skip gracefully if OS denies symlink privilege)
    with contextlib.suppress(OSError, NotImplementedError):
        os.symlink(tmp_path, tmp_path / "loop_dir", target_is_directory=True)

    cfg = IndexConfig(target_path=tmp_path, max_file_size_bytes=500)
    res = discover_codebase(cfg, tier_lookup={"python": Tier.TIER_1})

    by_path = {f.repo_rel_path: f for f in res.files}
    assert "secret_dir/hidden.py" not in by_path
    assert "node_modules/pkg.js" not in by_path
    assert by_path["ignored.py"].parse_status == ParseStatus.SKIPPED
    assert by_path["image.bin"].parse_status == ParseStatus.SKIPPED
    assert by_path["raw_data.dat"].parse_status == ParseStatus.SKIPPED
    assert by_path["huge.py"].parse_status == ParseStatus.SKIPPED
    assert by_path["empty.py"].parse_status == ParseStatus.PARSED
    assert by_path["latin.py"].parse_status == ParseStatus.PARSED
    assert by_path["shebang_script"].language == "python"

    reasons = {d.reason_code for d in res.diagnostics}
    expected = {
        "IGNORED_GITIGNORE",
        "IGNORED_BINARY_EXT",
        "BINARY_FILE",
        "TOO_LARGE",
        "EMPTY_FILE",
        "NON_UTF8_FALLBACK",
    }
    assert expected <= reasons

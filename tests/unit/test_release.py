"""Unit tests for Task G: release builder, O22 guard, and FINAL gating."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from typer.testing import CliRunner

from repolens.cli import app
from repolens.release.builder import build_release_bundle, capture_requirements_export


def test_release_build_refuses_non_draft_and_builds_clean_draft(tmp_path: Path) -> None:
    pre = tmp_path / "pre.json"
    pre.write_text(json.dumps({"all_satisfied": False}), encoding="utf-8")

    with pytest.raises(PermissionError, match="FINAL"):
        build_release_bundle(out_dir=tmp_path / "rel_fail", draft=False, preconditions_path=pre)

    req = capture_requirements_export(tmp_path / "req.txt")
    assert req.is_file() and req.read_text(encoding="utf-8").strip()

    res = build_release_bundle(out_dir=tmp_path / "rel_ok", draft=True, preconditions_path=pre)
    assert res["draft"] is True
    assert res["o22_clean"] is True
    assert res["files_included"] >= 5

    out_dir = Path(res["out_dir"])
    assert (out_dir / "DATASHEET.md").is_file()
    assert (out_dir / "SHA256SUMS.txt").is_file()
    with zipfile.ZipFile(res["zip_path"], "r") as zf:
        names = zf.namelist()
        assert "DATASHEET.md" in names
        assert "SHA256SUMS.txt" in names
        assert not any("corpus/repos/" in n or n.endswith(".db") for n in names)

    runner = CliRunner()
    cli_fail = runner.invoke(app, ["release", "build", "--out-dir", str(tmp_path / "cli_fail")])
    assert cli_fail.exit_code == 1

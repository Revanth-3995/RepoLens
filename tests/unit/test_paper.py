"""Unit tests for Task F: paper macro generation, claims verification, and prose lint."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from typer.testing import CliRunner

from repolens.cli import app
from repolens.paper.checker import check_paper
from repolens.paper.generator import generate_paper_numbers


def test_paper_numbers_and_check_clean() -> None:
    st = generate_paper_numbers()
    assert st["total_macros"] >= 35
    assert st["verified_macros"] >= 25
    assert st["pending_macros"] >= 1  # Human QA / E8 / gold edge annotations are still pending
    assert Path("paper/figures/arch_pipeline.pdf").is_file()
    assert Path("paper/figures/evidence_example.pdf").is_file()

    res = check_paper(Path("paper"))
    assert res["ok"], f"Paper check errors: {res['errors']}"

    nums_txt = Path("paper/generated/numbers.tex").read_text(encoding="utf-8")
    for macro in ("RLPycgNatFOne", "RLPycgToolFOne", "RLPycgNaiveFOne"):
        assert f"\\newcommand{{\\{macro}}}{{0." in nums_txt
        assert f"\\newcommand{{\\{macro}}}{{\\RLpending" not in nums_txt


def test_paper_checker_catches_forbidden_word_and_stray_number(tmp_path: Path) -> None:
    pdir = tmp_path / "paper"
    shutil.copytree("paper", pdir)
    sec = pdir / "sections" / "01_introduction.tex"
    sec.write_text(
        sec.read_text(encoding="utf-8")
        + "\nThis is the first novel system reporting 99.942 percent gain.\n",
        encoding="utf-8",
    )
    res = check_paper(pdir)
    assert res["ok"] is False
    joined = "\n".join(res["errors"])
    assert "forbidden word" in joined
    assert "99.942" in joined


def test_paper_cli_commands() -> None:
    runner = CliRunner()
    r1 = runner.invoke(app, ["paper", "numbers"])
    assert r1.exit_code == 0
    assert json.loads(r1.stdout)["verified_macros"] >= 25

    r2 = runner.invoke(app, ["paper", "check"])
    assert r2.exit_code == 0
    assert json.loads(r2.stdout)["ok"] is True

"""Integration tests covering multi-repo indexing, git repos, single files, and CLI."""

import json
import subprocess
from pathlib import Path

from typer.testing import CliRunner

from repolens.cli import app
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures"
runner = CliRunner()


def test_index_multiple_fixture_repos_across_languages(tmp_path: Path) -> None:
    for lang in ("python", "typescript", "go", "java", "c", "cpp"):
        res = index_codebase(
            IndexConfig(
                target_path=FIXTURES_DIR / lang,
                out_dir=tmp_path / f"out_{lang}",
            )
        )
        assert res.report["files_parsed"] >= 2
        assert res.report["coverage"] == 1.0
        assert res.db_path.is_file()


def test_git_repo_and_single_file_modes(tmp_path: Path) -> None:
    git_repo = tmp_path / "git_proj"
    git_repo.mkdir()
    (git_repo / "main.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=git_repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=git_repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Tester"],
        cwd=git_repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "add", "main.py"], cwd=git_repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=git_repo,
        check=True,
        capture_output=True,
    )

    res_git = index_codebase(IndexConfig(target_path=git_repo, out_dir=tmp_path / "out_git"))
    assert res_git.graph.snapshot.input_kind == "git_repo"
    assert res_git.graph.snapshot.git_commit is not None
    assert len(res_git.graph.snapshot.git_commit) == 40

    single_file = git_repo / "main.py"
    res_single = index_codebase(
        IndexConfig(target_path=single_file, out_dir=tmp_path / "out_single")
    )
    assert res_single.graph.snapshot.input_kind == "single_file"
    assert res_single.graph.files[0].repo_rel_path == "main.py"


def test_cli_end_to_end(tmp_path: Path) -> None:
    out_dir = tmp_path / "cli_out"
    res_idx = runner.invoke(
        app,
        ["index", str(FIXTURES_DIR / "python"), "--out", str(out_dir)],
    )
    assert res_idx.exit_code == 0, res_idx.output
    db_path = out_dir / "repolens.db"
    assert db_path.is_file()

    res_stats = runner.invoke(app, ["stats", str(db_path)])
    assert res_stats.exit_code == 0
    stats = json.loads(res_stats.output)
    assert stats["snapshot"]["coverage"] == 1.0

    res_syms = runner.invoke(app, ["symbols", str(db_path), "greet"])
    assert res_syms.exit_code == 0
    syms = json.loads(res_syms.output)
    assert any(s["name"] == "greet" for s in syms)

    json_out = tmp_path / "graph.json"
    res_exp_json = runner.invoke(
        app,
        ["export", str(db_path), "--format", "json", "--out", str(json_out)],
    )
    assert res_exp_json.exit_code == 0
    assert json_out.is_file()

    xml_out = tmp_path / "graph.graphml"
    res_exp_xml = runner.invoke(
        app,
        ["export", str(db_path), "--format", "graphml", "--out", str(xml_out)],
    )
    assert res_exp_xml.exit_code == 0
    assert "<graphml" in xml_out.read_text(encoding="utf-8")

    res_doc = runner.invoke(app, ["doctor"])
    assert res_doc.exit_code == 0
    assert json.loads(res_doc.output)["status"] == "ok"


def test_bench_cli_subprocess_repeats(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "repos:\n"
        "  - name: python\n    primary_language: python\n"
        "  - name: go\n    primary_language: go\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "bench_out"
    res = runner.invoke(
        app,
        [
            "bench",
            "--manifest",
            str(manifest),
            "--repos-dir",
            str(FIXTURES_DIR),
            "--out",
            str(out_dir),
            "--repeats",
            "2",
        ],
    )
    assert res.exit_code == 0, res.output
    csv_file = out_dir / "bench_results.csv"
    assert csv_file.is_file()
    csv_text = csv_file.read_text(encoding="utf-8")
    assert "python" in csv_text
    assert "go" in csv_text
    assert "cold_wall_ms" in csv_text
    assert "warm_median_wall_ms" in csv_text

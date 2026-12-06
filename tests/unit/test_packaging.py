"""Unit tests for Task E: packaging metadata, CLI version/doctor, and release hygiene."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from typer.testing import CliRunner

from repolens.cli import app
from repolens.evidence.builder import load_evidence_schema, load_evidence_templates


def test_version_verbose_and_doctor_cli() -> None:
    runner = CliRunner()
    res_v = runner.invoke(app, ["version", "--verbose"])
    assert res_v.exit_code == 0
    data = json.loads(res_v.stdout)
    assert data["repolens_version"] == "0.1.0"
    assert data["feature_schema_version"] == "1.0.2"
    assert data["feature_schema_hash"] == "81860d5e8db45b9e"
    assert data["sqlite_schema_version"] == 3
    assert "tree-sitter-python" in data["grammar_versions"]

    res_doc = runner.invoke(app, ["doctor"])
    assert res_doc.exit_code == 0


def test_pyproject_extras_and_bundled_offline_assets() -> None:
    pp = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    deps = pp["project"]["dependencies"]
    assert any(d.startswith("jsonschema>=") for d in deps)
    extras = pp["project"]["optional-dependencies"]
    assert "ui" in extras
    assert any(d.startswith("fastapi>=") for d in extras["ui"])

    arts = pp["tool"]["hatch"]["build"]["artifacts"]
    for req in (
        "src/repolens/evidence/templates/*.yaml",
        "src/repolens/evidence/schema.json",
        "src/repolens/ui/static/*",
        "src/repolens/demo_repo/**/*",
    ):
        assert req in arts


def test_core_cli_imports_without_optional_extras(tmp_path: Path) -> None:
    """Verify core `repolens.cli` and indexing/doctor work cleanly with optional extras blocked."""
    import subprocess
    import sys

    probe = (
        "import builtins\n"
        "real_import = builtins.__import__\n"
        "BLOCKED = {'lightgbm', 'sklearn', 'scikit_learn', 'scipy', 'matplotlib', 'networkx', 'fastapi', 'uvicorn', 'httpx', 'torch', 'sentence_transformers', 'numpy'}\n"
        "def guard(name, globals=None, locals=None, fromlist=(), level=0):\n"
        "    if name.split('.')[0] in BLOCKED:\n"
        "        raise ImportError(f'blocked optional extra: {name}')\n"
        "    return real_import(name, globals, locals, fromlist, level)\n"
        "builtins.__import__ = guard\n"
        "from typer.testing import CliRunner\n"
        "from repolens.cli import app\n"
        "from repolens.evidence.builder import load_evidence_schema\n"
        "r = CliRunner().invoke(app, ['doctor'])\n"
        "assert r.exit_code == 0, r.output\n"
        "load_evidence_schema()\n"
        "print('CORE_ONLY_OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", probe],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert "CORE_ONLY_OK" in proc.stdout

    # Verify bundled templates, schema, UI static assets, and demo_repo exist offline cleanly
    assert load_evidence_templates()
    assert "$schema" in load_evidence_schema()
    static_dir = Path("src/repolens/ui/static")
    for fn in ("index.html", "app.js", "graph.js", "style.css"):
        assert (static_dir / fn).is_file()
    assert Path("src/repolens/demo_repo/python/auth.py").is_file()

    # O22 hygiene: no corpus or TEST repo code inside src/repolens
    src_files = [str(p).replace("\\", "/") for p in Path("src/repolens").rglob("*") if p.is_file()]
    assert not any("corpus/repos" in p for p in src_files)
    assert "OWNERS TO DECIDE" in Path("LICENSE").read_text(encoding="utf-8")
    assert "OWNERS TO DECIDE" in Path("CITATION.cff").read_text(encoding="utf-8")

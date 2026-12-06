"""Unit tests for Task E weak-gen verifying strict exclusion of ml_split=test repos."""

from __future__ import annotations

import json
from pathlib import Path

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.qa.weak import generate_weak_supervision


def test_weak_gen_excludes_test_split_and_marks_weak_supervision(tmp_path: Path) -> None:
    dbs = tmp_path / "dbs"
    index_codebase(
        IndexConfig(
            target_path=Path("tests/fixtures/python").resolve(),
            out_dir=dbs / "syn_train",
            providers=("native",),
        )
    )
    index_codebase(
        IndexConfig(
            target_path=Path("tests/fixtures/go").resolve(),
            out_dir=dbs / "syn_test_forbidden",
            providers=("native",),
        )
    )

    splits_p = tmp_path / "splits.json"
    splits_p.write_text(
        json.dumps(
            {
                "test": ["syn_test_forbidden"],
                "trainval": ["syn_train"],
                "weak_only": [],
            }
        ),
        encoding="utf-8",
    )
    out_p = tmp_path / "weak.jsonl"
    summary = generate_weak_supervision(
        splits_path=splits_p,
        dbs_dir=dbs,
        repos_dir=tmp_path / "no_git",
        out_jsonl=out_p,
    )
    assert summary["test_repos_excluded"] == 1
    rows = [
        json.loads(line) for line in out_p.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    for r in rows:
        assert r["weak_supervision"] is True
        assert r["repo"] != "syn_test_forbidden"

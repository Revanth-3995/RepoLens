"""Unit tests for deterministic dev/held-out split assignment and leakage guard."""

from pathlib import Path

from repolens.eval.corpus import assign_eval_roles, check_heldout_leakage


def test_assign_eval_roles_is_deterministic_and_stratified() -> None:
    entries = []
    for lang in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
        for i in range(6):
            entries.append({"name": f"repo_{lang}_{i}", "primary_language": lang})

    r1 = assign_eval_roles(entries)
    r2 = assign_eval_roles(entries)
    assert r1 == r2

    for lang in ("python", "javascript", "typescript", "java", "go", "c", "cpp"):
        sub = [e for e in r1 if e["primary_language"] == lang]
        devs = sum(1 for e in sub if e["eval_role"] == "dev")
        held = sum(1 for e in sub if e["eval_role"] == "heldout")
        assert devs >= 2
        assert held >= 3
        assert all(e["ml_split"] == "unassigned" for e in sub)


def test_check_heldout_leakage_detects_synthetic_path(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "repos:\n"
        "  - name: synthetic_alpha\n    primary_language: python\n    eval_role: heldout\n"
        "  - name: synthetic_beta\n    primary_language: python\n    eval_role: dev\n",
        encoding="utf-8",
    )
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_bad.py").write_text(
        'PATH = "corpus/repos/synthetic_alpha/app.py"\n', encoding="utf-8"
    )
    violations = check_heldout_leakage(manifest, tests_dir)
    assert len(violations) == 1
    assert "synthetic_alpha" in violations[0]

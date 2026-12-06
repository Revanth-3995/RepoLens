"""Unit tests for Task B: E8 evidence-validity sampling, blind packs, and scoring."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from repolens.audit.pack import build_e8_audit_pack
from repolens.audit.sample import sample_e8_bundles
from repolens.audit.score import score_e8_audit, wilson_ci
from repolens.config import IndexConfig
from repolens.pipeline import index_codebase


def _make_sample_fixture(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    """Create two small TRAINVAL repos + one forbidden TEST split setup."""
    dbs_dir = tmp_path / "dbs"
    for rname, body_a, body_b in [
        (
            "repo_py",
            "def validate_token(tok):\n    return tok.startswith('ok')\n\n"
            "def handle_auth(tok):\n    return validate_token(tok)\n",
            "def run_session(tok):\n    return handle_auth(tok)\n",
        ),
        (
            "repo_go",
            "package auth\n\nfunc VerifyKey(k string) bool {\n    return len(k) > 2\n}\n\n"
            "func CheckAccess(k string) bool {\n    return VerifyKey(k)\n}\n",
            "package auth\n\nfunc Serve(k string) bool {\n    return CheckAccess(k)\n}\n",
        ),
    ]:
        src_dir = tmp_path / "repos" / rname
        src_dir.mkdir(parents=True)
        ext = "py" if rname == "repo_py" else "go"
        (src_dir / f"a.{ext}").write_text(body_a, encoding="utf-8")
        (src_dir / f"b.{ext}").write_text(body_b, encoding="utf-8")
        index_codebase(
            IndexConfig(
                target_path=src_dir,
                out_dir=dbs_dir / rname,
                providers=("native",),
            )
        )

    splits_path = tmp_path / "splits.json"
    splits_path.write_text(
        json.dumps(
            {
                "trainval": ["repo_py", "repo_go"],
                "test": ["secret_test_repo"],
                "folds": {"0": ["repo_py"], "1": ["repo_go"]},
            }
        ),
        encoding="utf-8",
    )

    q_path = tmp_path / "questions.jsonl"
    rows = [
        {"qid": "q1", "repo": "repo_py", "text": "validate auth token session", "qtype": "how"},
        {"qid": "q2", "repo": "repo_py", "text": "handle auth check", "qtype": "where"},
        {"qid": "q3", "repo": "repo_go", "text": "verify key check access", "qtype": "how"},
        {"qid": "q4", "repo": "repo_go", "text": "serve check access", "qtype": "trace"},
    ]
    q_path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return dbs_dir, splits_path, q_path, tmp_path / "test_access.log"


def test_audit_sample_refuses_test_repos(tmp_path: Path) -> None:
    dbs_dir, splits_path, _, log_path = _make_sample_fixture(tmp_path)
    bad_q = tmp_path / "bad_q.jsonl"
    bad_q.write_text(
        json.dumps({"qid": "qt1", "repo": "secret_test_repo", "text": "secret", "qtype": "how"})
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(PermissionError):
        sample_e8_bundles(
            run_path=None,
            questions_path=bad_q,
            dbs_dir=dbs_dir,
            splits_path=splits_path,
            out_path=tmp_path / "sample.jsonl",
            log_path=log_path,
        )


def test_audit_sample_and_pack_offline_self_contained(tmp_path: Path) -> None:
    dbs_dir, splits_path, q_path, log_path = _make_sample_fixture(tmp_path)
    sample_out = tmp_path / "audit_sample.jsonl"
    res = sample_e8_bundles(
        run_path=None,
        questions_path=q_path,
        dbs_dir=dbs_dir,
        splits_path=splits_path,
        out_path=sample_out,
        system="B2",
        edge_view="native",
        n=6,
        seed=20260401,
        top=2,
        log_path=log_path,
    )
    assert res["sampled_count"] == 6
    assert res["strata_count"] >= 2

    lines = [
        json.loads(ln) for ln in sample_out.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    assert len(lines) == 6
    assert all(r["repo"] in {"repo_py", "repo_go"} for r in lines)

    # Identical primary_auditor must be refused cleanly
    with pytest.raises(ValueError, match="differ"):
        build_e8_audit_pack(
            sample_path=sample_out,
            auditor="Alice",
            primary_auditor="alice",
            out_dir=tmp_path / "packs",
        )

    p1 = build_e8_audit_pack(
        sample_path=sample_out,
        auditor="Auditor One",
        out_dir=tmp_path / "packs",
    )
    p2 = build_e8_audit_pack(
        sample_path=sample_out,
        auditor="Auditor Two",
        primary_auditor="Auditor One",
        overlap=0.25,
        out_dir=tmp_path / "packs",
    )
    assert p1["assigned_items"] == 6
    assert p2["assigned_items"] == 2  # round(6 * 0.25) = 2

    html_text = Path(p1["html"]).read_text(encoding="utf-8")
    assert not re.search(r"https?://", html_text)
    assert "CANNOT_DETERMINE" in html_text
    assert "NO_SUCH_EDGE" in html_text
    assert "UNSUPPORTED" in html_text
    assert "gold" not in html_text.lower()


def test_audit_score_empty_returns_pending_and_known_truth(tmp_path: Path) -> None:
    empty_res = score_e8_audit([tmp_path / "missing.jsonl"])
    assert empty_res["status"] == "pending audit"
    assert empty_res["audited_items"] == 0

    # Synthetic known-truth scoring (wilson CI, cluster bootstrap, kappa, Phase 2 join)
    sample_file = tmp_path / "sample.jsonl"
    s_items = [
        {
            "audit_item_id": "a1",
            "qid": "q1",
            "repo": "r1",
            "language": "python",
            "bundle": {
                "no_resolved_path": False,
                "selected_path": [
                    {
                        "edge_id": "e1",
                        "method": "same_module_call",
                        "confidence": "high",
                        "kind": "calls",
                    },
                    {
                        "edge_id": "e2",
                        "method": "fallback_unique",
                        "confidence": "low",
                        "kind": "calls",
                    },
                ],
                "statements": [{"statement_id": "s1"}, {"statement_id": "s2"}],
            },
        },
        {
            "audit_item_id": "a2",
            "qid": "q2",
            "repo": "r2",
            "language": "go",
            "bundle": {
                "no_resolved_path": False,
                "selected_path": [
                    {
                        "edge_id": "e3",
                        "method": "import_symbol",
                        "confidence": "high",
                        "kind": "calls",
                    }
                ],
                "statements": [{"statement_id": "s3"}],
            },
        },
        {
            "audit_item_id": "a3",
            "qid": "q3",
            "repo": "r2",
            "language": "go",
            "bundle": {"no_resolved_path": True, "selected_path": [], "statements": []},
        },
    ]
    sample_file.write_text("\n".join(json.dumps(x) for x in s_items) + "\n", encoding="utf-8")

    j1 = tmp_path / "j1.jsonl"
    j2 = tmp_path / "j2.jsonl"
    j1.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "audit_item_id": "a1",
                        "auditor": "aud1",
                        "repo": "r1",
                        "language": "python",
                        "edge_verdicts": {"e1": "CORRECT", "e2": "WRONG_TARGET"},
                        "statement_verdicts": {"s1": "SUPPORTED", "s2": "UNSUPPORTED"},
                    }
                ),
                json.dumps(
                    {
                        "audit_item_id": "a2",
                        "auditor": "aud1",
                        "repo": "r2",
                        "language": "go",
                        "edge_verdicts": {"e3": "CORRECT"},
                        "statement_verdicts": {"s3": "CANNOT_DETERMINE"},
                    }
                ),
                json.dumps(
                    {
                        "audit_item_id": "a3",
                        "auditor": "aud1",
                        "repo": "r2",
                        "language": "go",
                        "edge_verdicts": {},
                        "statement_verdicts": {},
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    j2.write_text(
        json.dumps(
            {
                "audit_item_id": "a1",
                "auditor": "aud2",
                "repo": "r1",
                "language": "python",
                "edge_verdicts": {"e1": "CORRECT", "e2": "WRONG_TARGET"},
                "statement_verdicts": {"s1": "SUPPORTED", "s2": "UNSUPPORTED"},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    p2_cal = tmp_path / "p2.json"
    p2_cal.write_text(json.dumps({"native_precision": 0.91}), encoding="utf-8")

    scored = score_e8_audit(
        [j1, j2],
        sample_path=sample_file,
        phase2_gold_scores_path=p2_cal,
        n_resamples=200,
    )
    assert scored["status"] == "scored"
    assert scored["audited_items"] == 3
    # 2 correct out of 3 decided edges
    assert scored["edge_precision"]["correct"] == 2
    assert scored["edge_precision"]["decided"] == 3
    assert scored["edge_precision"]["precision"] == round(2 / 3, 6)
    assert scored["edge_precision"]["wilson_95ci"] == list(wilson_ci(2, 3))
    # 1 valid path (a2) out of 2 decided paths (a1 failed e2, a3 was no_resolved_path)
    assert scored["path_validity_rate"]["valid"] == 1
    assert scored["path_validity_rate"]["decided"] == 2
    assert scored["no_resolved_path_rate"] == round(1 / 3, 6)
    # 1 unsupported out of 2 decided statements (s3 was CANNOT_DETERMINE)
    assert scored["unsupported_statement_rate"]["unsupported"] == 1
    assert scored["unsupported_statement_rate"]["decided"] == 2
    # 1 CANNOT_DETERMINE out of 6 total verdicts -> 16.67% > 5% -> flagged
    assert scored["cannot_determine_flag"] is True
    assert scored["overlap_kappa"]["overlap_items"] == 1
    assert scored["overlap_kappa"]["edge_kappa"] == 1.0
    assert scored["overlap_kappa"]["statement_kappa"] == 1.0
    assert scored["by_confidence"]["high"]["precision"] == 1.0
    assert scored["by_confidence"]["low"]["precision"] == 0.0
    assert scored["phase2_calibration_comparison"] == {"native_precision": 0.91}

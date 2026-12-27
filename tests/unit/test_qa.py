"""Unit and pilot-flow tests for Task C QA tooling, splits lock, and test-split guards."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.qa import (
    build_annotation_pool,
    compute_inter_rater_agreement,
    compute_statistical_power,
    generate_adjudication_pack,
    generate_label_pack,
    guard_test_split,
    merge_labels,
    validate_questions,
    verify_qrels,
    verify_splits_lock,
    verify_test_parse_quality,
)


def test_qa_pilot_workflow_on_synthetic_fixture(tmp_path: Path) -> None:
    repo = Path("tests/fixtures/python").resolve()
    dbs = tmp_path / "dbs"
    index_codebase(IndexConfig(target_path=repo, out_dir=dbs / "python", providers=("native",)))

    # Synthetic questions strictly for fixture repo
    q_dir = tmp_path / "questions"
    q_dir.mkdir()
    qfile = q_dir / "python.yaml"
    qfile.write_text(
        yaml.safe_dump(
            {
                "repo": "python",
                "language": "python",
                "questions": [
                    {
                        "qid": "syn_py_001",
                        "text": "How are helper calls executed?",
                        "category": "behaviour_how",
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    v = validate_questions(q_dir, require_nonempty=True)
    assert v["valid"] is True
    assert v["total_questions"] == 1

    # Guardrail: ml_split=test blocks without --final and logs when --final=True
    splits_p = tmp_path / "splits.json"
    splits_p.write_text(
        json.dumps(
            {
                "test": ["python"],
                "trainval": [],
                "weak_only": [],
                "folds": {},
                "splits_sha256": "deadbeef",
            }
        ),
        encoding="utf-8",
    )
    assert verify_splits_lock(splits_p) is False

    log_p = tmp_path / "test_access.log"
    try:
        guard_test_split(
            ["python"], splits_path=splits_p, final=False, caller="test", log_path=log_p
        )
        raise AssertionError("Expected PermissionError without --final")
    except PermissionError:
        pass

    pool_res = build_annotation_pool(
        questions_path=q_dir,
        dbs_dir=dbs,
        out_dir=tmp_path / "pools",
        splits_path=splits_p,
        top_s=5,
        seed=20260301,
        final=True,
        log_path=log_p,
    )
    assert pool_res["blind_candidates"] > 0
    log_entries = [
        json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]
    assert any(e["caller"] == "qa pool" and e["test_repos"] == ["python"] for e in log_entries)
    # Zero scores emitted in blind pool or label pack
    blind_pool_rows = [
        json.loads(ln)
        for ln in Path(pool_res["blind_pool"]).read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    for row in blind_pool_rows:
        assert "score" not in row and "scores" not in row
        assert row["relevance"] is None

    # Verify blind pack strips system provenance and HTML is self-contained
    pack = generate_label_pack(pool_jsonl=Path(pool_res["blind_pool"]), out_dir=tmp_path / "packs")
    blind_lines = [
        json.loads(ln)
        for ln in Path(pack["jsonl"]).read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert blind_lines
    for item in blind_lines:
        assert "system_ranks" not in item
        assert "provenance" not in item

    html_txt = Path(pack["html"]).read_text(encoding="utf-8")
    assert "http://" not in html_txt and "https://" not in html_txt

    # Simulate dual-rater grading + kappa + adjudication + merge + verify_qrels
    ra_path = tmp_path / "rater_a.jsonl"
    rb_path = tmp_path / "rater_b.jsonl"
    ra_rows, rb_rows = [], []
    for i, it in enumerate(blind_lines):
        ra_rows.append(json.dumps({**it, "relevance": 2 if i == 0 else 0, "rater_id": "A"}))
        rb_rows.append(
            json.dumps({**it, "relevance": 2 if i == 0 else (1 if i == 1 else 0), "rater_id": "B"})
        )
    ra_path.write_text("\n".join(ra_rows) + "\n", encoding="utf-8")
    rb_path.write_text("\n".join(rb_rows) + "\n", encoding="utf-8")

    ag = compute_inter_rater_agreement(ra_path, rb_path)
    assert ag["shared_items"] == len(blind_lines)
    if len(blind_lines) > 1:
        assert len(ag["disagreements"]) == 1
        adj_res = generate_adjudication_pack(ra_path, rb_path, tmp_path / "adj")
        assert adj_res["disagreements"] == 1

    qrels_p = tmp_path / "qrels.txt"
    m_res = merge_labels([ra_path], out_qrels=qrels_p, audit_out=tmp_path / "audit.jsonl")
    assert m_res["qrels_entries"] == len(blind_lines)
    vq = verify_qrels(qrels_p, dbs)
    assert vq["valid"] is True

    pw = compute_statistical_power()
    assert len(pw["scenarios"]) >= 4


def test_test_split_parse_quality_requires_explicit_exception(tmp_path: Path) -> None:
    """O24: Fail if any TEST repo has clean_parse_rate < 0.2 without documented exception."""
    if Path("bench/splits.json").is_file() and Path("bench/benchmark_repos.json").is_file():
        assert verify_splits_lock(Path("bench/splits.json")) is True
        assert (
            verify_test_parse_quality(Path("bench/splits.json"), Path("bench/benchmark_repos.json"))
            == []
        )

    bench_p = tmp_path / "benchmark_repos.json"
    bench_p.write_text(
        json.dumps(
            {
                "selected": [
                    {"name": "clean_repo", "language": "python", "clean_parse_rate": 0.95},
                    {"name": "noisy_cpp", "language": "cpp", "clean_parse_rate": 0.1899},
                ]
            }
        ),
        encoding="utf-8",
    )
    sp_no_exc = tmp_path / "splits_no_exc.json"
    sp_no_exc.write_text(
        json.dumps({"test": ["clean_repo", "noisy_cpp"], "clean_parse_exceptions": {}}),
        encoding="utf-8",
    )
    failures = verify_test_parse_quality(sp_no_exc, bench_p)
    assert failures == [{"repo": "noisy_cpp", "clean_parse_rate": 0.1899}]

    sp_with_exc = tmp_path / "splits_with_exc.json"
    sp_with_exc.write_text(
        json.dumps(
            {
                "test": ["clean_repo", "noisy_cpp"],
                "clean_parse_exceptions": {
                    "noisy_cpp": {
                        "clean_parse_rate": 0.1899,
                        "reason": "Sole eligible heldout repo after macro-tuned exclusion.",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    assert verify_test_parse_quality(sp_with_exc, bench_p) == []


def test_concept_rerank_prioritizes_subject_code_over_tests_and_generic_verbs() -> None:
    from types import SimpleNamespace

    from repolens.ask.answer import _rerank_concept_hits
    from repolens.retrieve.tokenizer import tokenize_code_text

    assert tokenize_code_text("what is responsible for ast generation?", is_query=True) == [
        "ast",
        "gener",
    ]

    docs = [
        SimpleNamespace(
            doc_id="doc_gen",
            identifier_text="generate_figures",
            repo_rel_path="src/paper/generator.py",
            docstring="Draw paper figures.",
            language="python",
        ),
        SimpleNamespace(
            doc_id="doc_test",
            identifier_text="test_ast_response",
            repo_rel_path="tests/unit/test_ast.py",
            docstring="Test AST output.",
            language="python",
        ),
        SimpleNamespace(
            doc_id="doc_ast",
            identifier_text="_build_ast_enrichment",
            repo_rel_path="src/adapters/python_adapter.py",
            docstring="Extract AST node enrichment.",
            language="python",
        ),
    ]
    fake_index = SimpleNamespace(
        docs=docs,
        doc_idx_by_external={d.doc_id: i for i, d in enumerate(docs)},
    )
    raw_hits = [("doc_gen", 3.58), ("doc_test", 3.52), ("doc_ast", 3.42)]
    ranked = _rerank_concept_hits(
        "what is responsible for ast generation?",
        raw_hits,
        fake_index,  # type: ignore[arg-type]
        top_k=3,
    )
    assert [did for did, _ in ranked] == ["doc_ast", "doc_gen", "doc_test"]

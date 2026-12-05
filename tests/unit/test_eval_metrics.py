"""Unit tests for Task H metrics (bootstrap CI, kappa, Spearman) and blind sample guard."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from repolens.eval.metrics import (
    cluster_bootstrap_ci,
    cohens_kappa,
    precision_recall_f1,
    score_human_gold_jsonl,
    spearman_rank_corr,
)
from repolens.eval.sample_viewer import FORBIDDEN_BLIND_KEYS, build_annotation_html


def test_metrics_math_and_synthetic_gold(tmp_path: Path) -> None:
    prf = precision_recall_f1(8, 2, 1)
    assert prf["precision"] == pytest.approx(0.8, rel=1e-5)
    assert prf["recall"] == pytest.approx(8 / 9, rel=1e-5)

    assert cohens_kappa(["A", "B", "A", "C"], ["A", "B", "A", "C"]) == 1.0
    assert (
        cohens_kappa(
            ["EXACT", "AMBIGUOUS", "EXTERNAL", "EXACT"], ["EXACT", "EXTERNAL", "EXTERNAL", "EXACT"]
        )
        > 0.3
    )

    assert spearman_rank_corr([1, 2, 3, 4, 5], [10, 20, 30, 40, 50]) == 1.0
    assert spearman_rank_corr([1, 2, 3, 4], [4, 3, 2, 1]) == -1.0

    ci = cluster_bootstrap_ci(
        [("r1", 1.0), ("r1", 1.0), ("r2", 0.0), ("r3", 1.0)],
        n_resamples=500,
        seed=42,
    )
    assert 0.0 <= ci["ci_low"] <= ci["mean"] <= ci["ci_high"] <= 1.0
    assert ci["n_clusters"] == 3.0

    gold = tmp_path / "gold.jsonl"
    gold.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "item_id": "i1",
                        "repo": "r1",
                        "language": "python",
                        "gold_label": "EXACT",
                        "gold_target": "pkg.a",
                        "label_a": "EXACT",
                        "label_b": "EXACT",
                    }
                ),
                json.dumps(
                    {
                        "item_id": "i2",
                        "repo": "r2",
                        "language": "go",
                        "gold_label": "CANNOT_DETERMINE",
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    preds = {"i1": {"status": "resolved", "dst_qname": "pkg.a"}}
    scored = score_human_gold_jsonl(gold, preds, n_resamples=200, seed=7)
    assert scored["metrics"]["precision"] == 1.0
    assert scored["metrics"]["recall"] == 1.0
    assert scored["cohens_kappa"] == 1.0
    assert scored["cannot_determine_guard_triggered"] is True  # 1/2 = 50% > 5%


def test_blind_viewer_has_zero_leaked_predictions() -> None:
    items = [
        {
            "item_id": "x1",
            "repo": "sample_pkg",
            "language": "python",
            "kind": "calls",
            "src_file": "sample_pkg/_client.py",
            "src_line": 42,
            "src_col": 8,
            "end_line": 42,
            "src_qname": "sample_pkg._client.Client.get",
            "target_name": "self.request",
            "code_snippet": ">> 42 | return self.request('GET', url)",
            "in_overlap": True,
            "annotator_slots": ["A", "B"],
            "gold_label": "",
            "gold_target": "",
            "notes": "",
        }
    ]
    doc = build_annotation_html(items, kind="calls", seed=20260101)
    for forbidden in FORBIDDEN_BLIND_KEYS:
        assert forbidden not in doc

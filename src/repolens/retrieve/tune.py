"""Task A tuning harness (`repolens retrieve tune --folds`) strictly on TRAINVAL folds."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query


def _ndcg_at_k(ranked_doc_ids: list[str], qrels: dict[str, int], k: int = 10) -> float:
    """Compute graded NDCG@k with exponential gain `(2^rel - 1) / log2(rank + 1)`."""
    if not qrels:
        return 0.0
    dcg = 0.0
    for rk, doc_id in enumerate(ranked_doc_ids[:k], start=1):
        rel = int(qrels.get(doc_id, 0))
        if rel > 0:
            dcg += ((2**rel) - 1) / math.log2(rk + 1)

    ideal_rels = sorted((r for r in qrels.values() if r > 0), reverse=True)[:k]
    idcg = sum(((2**rel) - 1) / math.log2(rk + 1) for rk, rel in enumerate(ideal_rels, start=1))
    return (dcg / idcg) if idcg > 0.0 else 0.0


def tune_system_on_trainval(
    system: str,
    repo_graphs: dict[str, tuple[RetrievalIndex, FunctionGraphAdj]],
    questions: list[dict[str, Any]],
    qrels_by_qid: dict[str, dict[str, int]],
    *,
    folds_map: dict[str, int] | None = None,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Grid-search B2/B3/B4 hyperparameters strictly on non-test labelled TRAINVAL folds."""
    sys_up = system.upper()
    if sys_up == "B2":
        grid: list[dict[str, Any]] = [
            {
                "k1": k1,
                "field_weights": {
                    "identifier": wid,
                    "docstring": 2.0,
                    "filepath": 1.5,
                    "body": 1.0,
                },
            }
            for k1 in (0.9, 1.2, 1.6)
            for wid in (2.0, 3.0, 4.0)
        ]
    elif sys_up == "B3":
        grid = [{"lambda_1hop": lam} for lam in (0.10, 0.25, 0.40, 0.60)]
    elif sys_up in ("B4", "B4A"):
        grid = [
            {"beta": beta, "k_seed": ks, "alpha": 0.85}
            for beta in (0.15, 0.30, 0.45, 0.60)
            for ks in (10, 20, 40)
        ]
    else:
        grid = [{}]

    labelled_qs = [
        q
        for q in questions
        if q.get("qid") in qrels_by_qid and any(v > 0 for v in qrels_by_qid[q["qid"]].values())
    ]
    if not labelled_qs:
        return {
            "system": system,
            "tuned": False,
            "reason": "no human-labelled TRAINVAL queries present yet; using spec defaults",
            "best_params": grid[0],
        }

    fold_ids = sorted({folds_map.get(str(q["repo"]), 0) for q in labelled_qs}) if folds_map else [0]
    best_cfg = grid[0]
    best_mean = -1.0
    trials: list[dict[str, Any]] = []

    for cfg in grid:
        fold_means: list[float] = []
        for fid in fold_ids:
            val_qs = (
                [q for q in labelled_qs if folds_map.get(str(q["repo"]), 0) == fid]
                if folds_map and len(fold_ids) > 1
                else labelled_qs
            )
            scores: list[float] = []
            for q in val_qs:
                rname = str(q["repo"])
                if rname not in repo_graphs:
                    continue
                idx, adj = repo_graphs[rname]
                hits, _ = run_system_query(
                    system,
                    idx,
                    adj,
                    str(q["qid"]),
                    str(q["text"]),
                    top_k=10,
                    params=cfg,
                )
                scores.append(
                    _ndcg_at_k([h.doc_id for h in hits], qrels_by_qid[str(q["qid"])], k=10)
                )
            if scores:
                fold_means.append(sum(scores) / len(scores))
        overall = sum(fold_means) / len(fold_means) if fold_means else 0.0
        trials.append({"params": cfg, "mean_ndcg10": round(overall, 6)})
        if overall > best_mean:
            best_mean = overall
            best_cfg = cfg

    res = {
        "system": system,
        "tuned": True,
        "num_labelled_queries": len(labelled_qs),
        "best_ndcg10": round(best_mean, 6),
        "best_params": best_cfg,
        "trials": trials,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return res

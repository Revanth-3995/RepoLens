"""Statistical evaluation helpers: P/R/F1, cluster bootstrap CIs, kappa, Spearman."""

from __future__ import annotations

import json
import random
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any


def precision_recall_f1(tp: int, fp: int, fn: int) -> dict[str, float]:
    """Compute exact precision, recall, F1 cleanly handling zero denominators."""
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    return {
        "precision": round(prec, 6),
        "recall": round(rec, 6),
        "f1": round(f1, 6),
        "tp": float(tp),
        "fp": float(fp),
        "fn": float(fn),
    }


def cluster_bootstrap_ci(
    clustered_values: Sequence[tuple[str, float]],
    *,
    n_resamples: int = 10000,
    seed: int = 20260101,
    ci: float = 0.95,
) -> dict[str, float]:
    """Compute percentile bootstrap CI resampling at cluster (repo) level.

    `clustered_values` contains `(cluster_id, binary_or_numeric_score)` tuples.
    """
    if not clustered_values:
        return {"mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n_items": 0.0, "n_clusters": 0.0}

    by_cluster: dict[str, list[float]] = {}
    for cid, val in clustered_values:
        by_cluster.setdefault(cid, []).append(float(val))
    cluster_keys = sorted(by_cluster.keys())
    k = len(cluster_keys)
    all_vals = [v for _, v in clustered_values]
    observed_mean = sum(all_vals) / len(all_vals)
    if k == 1:
        return {
            "mean": round(observed_mean, 6),
            "ci_low": round(observed_mean, 6),
            "ci_high": round(observed_mean, 6),
            "n_items": float(len(clustered_values)),
            "n_clusters": 1.0,
        }

    # Precompute cluster sums and counts for fast 10,000 resamples in pure Python
    c_sums = [sum(by_cluster[ck]) for ck in cluster_keys]
    c_cnts = [len(by_cluster[ck]) for ck in cluster_keys]
    rng = random.Random(seed)
    means: list[float] = []
    for _ in range(n_resamples):
        tot_sum = 0.0
        tot_cnt = 0
        for _idx in range(k):
            pick = rng.randrange(k)
            tot_sum += c_sums[pick]
            tot_cnt += c_cnts[pick]
        means.append(tot_sum / tot_cnt if tot_cnt > 0 else 0.0)
    means.sort()
    alpha = (1.0 - ci) / 2.0
    lo_idx = max(0, min(n_resamples - 1, int(alpha * n_resamples)))
    hi_idx = max(0, min(n_resamples - 1, int((1.0 - alpha) * n_resamples) - 1))
    return {
        "mean": round(observed_mean, 6),
        "ci_low": round(means[lo_idx], 6),
        "ci_high": round(means[hi_idx], 6),
        "n_items": float(len(clustered_values)),
        "n_clusters": float(k),
    }


def cohens_kappa(labels_a: Sequence[str], labels_b: Sequence[str]) -> float:
    """Compute unweighted Cohen's kappa between two aligned annotation label sequences."""
    if len(labels_a) != len(labels_b):
        raise ValueError("Annotation sequences must have identical length")
    n = len(labels_a)
    if n == 0:
        return 0.0
    agree = sum(1 for a, b in zip(labels_a, labels_b, strict=True) if a == b)
    p_o = agree / n
    ca = Counter(labels_a)
    cb = Counter(labels_b)
    vocab = set(ca.keys()) | set(cb.keys())
    p_e = sum((ca[lbl] / n) * (cb[lbl] / n) for lbl in vocab)
    if abs(1.0 - p_e) < 1e-12:
        return 1.0 if abs(1.0 - p_o) < 1e-12 else 0.0
    return round((p_o - p_e) / (1.0 - p_e), 6)


def _average_ranks(values: Sequence[float]) -> list[float]:
    indexed = sorted(enumerate(values), key=lambda kv: kv[1])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(indexed):
        j = i + 1
        while j < len(indexed) and indexed[j][1] == indexed[i][1]:
            j += 1
        avg_rank = (i + j - 1) / 2.0 + 1.0
        for pos in range(i, j):
            ranks[indexed[pos][0]] = avg_rank
        i = j
    return ranks


def spearman_rank_corr(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Compute exact tie-aware Spearman rank correlation offline."""
    if len(xs) != len(ys) or len(xs) < 2:
        return 0.0
    rx = _average_ranks(xs)
    ry = _average_ranks(ys)
    mx = sum(rx) / len(rx)
    my = sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    if denx == 0.0 or deny == 0.0:
        return 0.0
    return float(round(num / (denx * deny), 6))


def score_human_gold_jsonl(
    gold_path: Path,
    predictions_by_item_id: dict[str, dict[str, Any]],
    *,
    seed: int = 20260101,
    n_resamples: int = 10000,
) -> dict[str, Any]:
    """Score human-annotated gold JSONL against predictions with overlap kappa & CIs."""
    records = [
        json.loads(line)
        for line in gold_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    total = len(records)
    cannot_det = sum(
        1 for r in records if str(r.get("gold_label", "")).upper() == "CANNOT_DETERMINE"
    )
    cd_rate = (cannot_det / total) if total > 0 else 0.0
    cd_warning = cd_rate > 0.05

    overlap_a: list[str] = []
    overlap_b: list[str] = []
    tp = fp = fn = 0
    correct_flags: list[tuple[str, float]] = []
    by_lang: dict[str, list[tuple[str, float]]] = {}
    confusion: dict[str, Counter[str]] = {}

    for rec in records:
        item_id = str(rec["item_id"])
        repo = str(rec.get("repo", "unknown"))
        lang = str(rec.get("language", "unknown"))
        if rec.get("label_a") and rec.get("label_b"):
            overlap_a.append(str(rec["label_a"]))
            overlap_b.append(str(rec["label_b"]))

        gold_label = str(rec.get("gold_label", "")).upper()
        if not gold_label or gold_label == "CANNOT_DETERMINE":
            continue

        pred = predictions_by_item_id.get(item_id, {})
        pred_status = str(pred.get("status", "unresolved")).lower()
        pred_dst = str(pred.get("dst_qname") or "")
        gold_target = str(rec.get("gold_target") or "")

        gold_status = str(rec.get("gold_status") or gold_label.lower()).lower()
        confusion.setdefault(gold_status, Counter())[pred_status] += 1

        is_correct = False
        if gold_label in ("EXACT", "RESOLVED"):
            if pred_status == "resolved":
                if not gold_target or pred_dst == gold_target:
                    tp += 1
                    is_correct = True
                else:
                    fp += 1
                    fn += 1
            else:
                fn += 1
        elif gold_label in ("EXTERNAL", "BUILTIN_OR_STDLIB", "UNRESOLVED"):
            if pred_status == "unresolved":
                is_correct = True
            elif pred_status == "resolved":
                fp += 1
        elif gold_label == "DYNAMIC":
            is_correct = pred_status == "dynamic"
            if pred_status == "resolved":
                fp += 1
        elif gold_label == "AMBIGUOUS":
            cands = [str(c) for c in pred.get("candidate_qnames", [])]
            is_correct = pred_status == "ambiguous" and (not gold_target or gold_target in cands)
            if pred_status == "resolved" and gold_target and pred_dst != gold_target:
                fp += 1

        correct_flags.append((repo, 1.0 if is_correct else 0.0))
        by_lang.setdefault(lang, []).append((repo, 1.0 if is_correct else 0.0))

    kappa = cohens_kappa(overlap_a, overlap_b) if overlap_a else None
    overall_ci = cluster_bootstrap_ci(correct_flags, n_resamples=n_resamples, seed=seed)
    per_lang_ci = {
        lg: cluster_bootstrap_ci(vals, n_resamples=n_resamples, seed=seed)
        for lg, vals in sorted(by_lang.items())
    }
    return {
        "total_items": total,
        "scored_items": len(correct_flags),
        "cannot_determine_count": cannot_det,
        "cannot_determine_rate": round(cd_rate, 6),
        "cannot_determine_guard_triggered": cd_warning,
        "overlap_count": len(overlap_a),
        "cohens_kappa": kappa,
        "metrics": precision_recall_f1(tp, fp, fn),
        "accuracy_ci": overall_ci,
        "by_language": per_lang_ci,
        "confusion": {k: dict(v) for k, v in sorted(confusion.items())},
    }

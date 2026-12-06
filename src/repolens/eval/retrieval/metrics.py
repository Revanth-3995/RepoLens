"""Task D retrieval metrics (O6): NDCG, MRR, Recall, Precision, bootstrap, Wilcoxon, Holm."""

from __future__ import annotations

import hashlib
import math
import random


def ndcg_at_k(ranked_doc_ids: list[str], qrels: dict[str, int], k: int = 10) -> float:
    """Compute graded NDCG@k with exponential gain `(2^rel - 1) / log2(rank + 1)`."""
    if not qrels or k <= 0:
        return 0.0
    dcg = 0.0
    for rk, did in enumerate(ranked_doc_ids[:k], start=1):
        rel = int(qrels.get(did, 0))
        if rel > 0:
            dcg += ((2**rel) - 1) / math.log2(rk + 1)

    ideal_rels = sorted((int(r) for r in qrels.values() if int(r) > 0), reverse=True)[:k]
    idcg = sum(((2**rel) - 1) / math.log2(rk + 1) for rk, rel in enumerate(ideal_rels, start=1))
    return (dcg / idcg) if idcg > 0.0 else 0.0


def mrr_at_k(
    ranked_doc_ids: list[str],
    qrels: dict[str, int],
    *,
    min_rel: int = 1,
    k: int | None = None,
) -> float:
    """Compute Reciprocal Rank of first hit with `rel >= min_rel`."""
    subset = ranked_doc_ids[:k] if k is not None else ranked_doc_ids
    for rk, did in enumerate(subset, start=1):
        if int(qrels.get(did, 0)) >= min_rel:
            return 1.0 / rk
    return 0.0


def recall_at_k(
    ranked_doc_ids: list[str],
    qrels: dict[str, int],
    *,
    k: int = 10,
    min_rel: int = 1,
) -> float:
    """Compute fraction of relevant docs (`rel >= min_rel`) found in top `k`."""
    positives = {did for did, r in qrels.items() if int(r) >= min_rel}
    if not positives:
        return 0.0
    hits = len(set(ranked_doc_ids[:k]) & positives)
    return hits / len(positives)


def precision_at_k(
    ranked_doc_ids: list[str],
    qrels: dict[str, int],
    *,
    k: int = 5,
    min_rel: int = 1,
) -> float:
    """Compute fraction of top-`k` hits that are relevant (`rel >= min_rel`)."""
    if k <= 0:
        return 0.0
    top = ranked_doc_ids[:k]
    if not top:
        return 0.0
    pos = sum(1 for did in top if int(qrels.get(did, 0)) >= min_rel)
    return pos / k


def judged_at_k(ranked_doc_ids: list[str], qrels: dict[str, int], *, k: int = 10) -> float:
    """Fraction of top-`k` hits present in `qrels` (judged completeness check)."""
    top = ranked_doc_ids[:k]
    if not top:
        return 0.0
    return sum(1 for did in top if did in qrels) / len(top)


def pool_recall(pool_doc_ids: list[str], qrels: dict[str, int], *, min_rel: int = 1) -> float:
    """Fraction of positive qrel docs covered by candidate pool."""
    positives = {did for did, r in qrels.items() if int(r) >= min_rel}
    if not positives:
        return 0.0
    return len(set(pool_doc_ids) & positives) / len(positives)


def evaluate_query_metrics(
    ranked_doc_ids: list[str],
    qrels: dict[str, int],
    *,
    setting: str = "end_to_end",
    pool_doc_ids: set[str] | None = None,
) -> dict[str, float]:
    """Compute all O6 retrieval metrics for one query under `end_to_end` or `fixed_pool`."""
    if setting == "fixed_pool":
        allowed = pool_doc_ids if pool_doc_ids is not None else set(qrels.keys())
        eff_ranked = [d for d in ranked_doc_ids if d in allowed]
    else:
        eff_ranked = list(ranked_doc_ids)

    return {
        "ndcg_10": ndcg_at_k(eff_ranked, qrels, k=10),
        "mrr_rel1": mrr_at_k(eff_ranked, qrels, min_rel=1),
        "mrr_rel2": mrr_at_k(eff_ranked, qrels, min_rel=2),
        "recall_10": recall_at_k(eff_ranked, qrels, k=10, min_rel=1),
        "recall_20": recall_at_k(eff_ranked, qrels, k=20, min_rel=1),
        "precision_5": precision_at_k(eff_ranked, qrels, k=5, min_rel=1),
        "judged_10": judged_at_k(eff_ranked, qrels, k=10),
    }


def cluster_bootstrap_ci(
    items: list[tuple[str, float]],
    *,
    n_resamples: int = 10000,
    seed: int = 20260101,
) -> dict[str, float]:
    """Non-parametric cluster bootstrap CI resampling repositories cleanly."""
    if not items:
        return {"mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0, "clusters": 0}
    by_cluster: dict[str, list[float]] = {}
    for repo, val in items:
        by_cluster.setdefault(repo, []).append(float(val))
    clusters = sorted(by_cluster.keys())
    obs_mean = sum(v for _, v in items) / len(items)
    if len(clusters) <= 1 or n_resamples <= 0:
        return {
            "mean": round(obs_mean, 6),
            "ci_low": round(obs_mean, 6),
            "ci_high": round(obs_mean, 6),
            "n": len(items),
            "clusters": len(clusters),
        }

    rng_seed = int.from_bytes(hashlib.sha256(f"cboot:{seed}".encode()).digest()[:8], "big")
    rng = random.Random(rng_seed)
    c_vals = [by_cluster[c] for c in clusters]
    k = len(c_vals)
    boot_means: list[float] = []
    for _ in range(n_resamples):
        tot = 0.0
        cnt = 0
        for _j in range(k):
            grp = c_vals[rng.randrange(k)]
            tot += sum(grp)
            cnt += len(grp)
        boot_means.append(tot / cnt if cnt else 0.0)
    boot_means.sort()
    lo_idx = max(0, int(0.025 * len(boot_means)))
    hi_idx = min(len(boot_means) - 1, int(0.975 * len(boot_means)))
    return {
        "mean": round(obs_mean, 6),
        "ci_low": round(boot_means[lo_idx], 6),
        "ci_high": round(boot_means[hi_idx], 6),
        "n": len(items),
        "clusters": k,
    }


def paired_wilcoxon(a: list[float], b: list[float]) -> float:
    """Two-sided paired Wilcoxon signed-rank p-value across queries."""
    if len(a) != len(b) or not a:
        return 1.0
    diffs = [x - y for x, y in zip(a, b, strict=True) if abs(x - y) > 1e-12]
    if not diffs:
        return 1.0
    try:
        from scipy.stats import wilcoxon  # type: ignore[import-untyped]

        _stat, pval = wilcoxon(diffs, alternative="two-sided", zero_method="wilcox")
        return float(pval) if not math.isnan(float(pval)) else 1.0
    except Exception:
        # Normal approximation fallback without ties correction when scipy unavailable
        n = len(diffs)
        ranked = sorted((abs(d), 1 if d > 0 else -1) for d in diffs)
        w_plus = sum((i + 1) for i, (_, s) in enumerate(ranked) if s > 0)
        mean_w = n * (n + 1) / 4.0
        sd_w = math.sqrt(n * (n + 1) * (2 * n + 1) / 24.0)
        if sd_w <= 0:
            return 1.0
        z = abs(w_plus - mean_w) / sd_w
        return math.erfc(z / math.sqrt(2.0))


def holm_adjust(p_values: list[float]) -> list[float]:
    """Apply Holm-Bonferroni step-down multiplicity correction preserving original order."""
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda kv: kv[1])
    adjusted = [1.0] * m
    running_max = 0.0
    for step, (orig_idx, p) in enumerate(indexed):
        adj = min(1.0, p * (m - step))
        running_max = max(running_max, adj)
        adjusted[orig_idx] = running_max
    return adjusted

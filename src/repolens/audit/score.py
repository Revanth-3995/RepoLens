"""E8 evidence validity scorer: Wilson 95% CIs, cluster bootstrap, kappa, Phase 2 calibration."""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.eval.retrieval.metrics import cluster_bootstrap_ci


def wilson_ci(successes: int, total: int, *, z: float = 1.959963984540054) -> tuple[float, float]:
    """Return 95% Wilson score binomial confidence interval."""
    if total <= 0:
        return 0.0, 0.0
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half), 6), round(min(1.0, center + half), 6)


def _cohens_kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    if n == 0:
        return 0.0
    po = sum(1 for a, b in pairs if a == b) / n
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    labels = set(ca.keys()) | set(cb.keys())
    pe = sum((ca[k] / n) * (cb[k] / n) for k in labels)
    if pe >= 1.0 - 1e-12:
        return 1.0 if po >= 1.0 - 1e-12 else 0.0
    return round((po - pe) / (1.0 - pe), 6)


def _load_sample_index(sample_path: Path | None) -> dict[str, dict[str, Any]]:
    if sample_path is None or not sample_path.is_file():
        return {}
    out: dict[str, dict[str, Any]] = {}
    for ln in sample_path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            obj = json.loads(ln)
            out[str(obj["audit_item_id"])] = obj
    return out


def score_e8_audit(
    judgments_paths: list[Path],
    *,
    sample_path: Path | None = None,
    phase2_gold_scores_path: Path | None = None,
    seed: int = 20260401,
    n_resamples: int = 2000,
) -> dict[str, Any]:
    """Compute O18 E8 validity metrics with Wilson + repo-cluster bootstrap CIs and kappa."""
    existing = [p for p in judgments_paths if p.is_file()]
    if not existing:
        return {
            "status": "pending audit",
            "audited_items": 0,
            "cannot_determine_flag": False,
        }

    sample_idx = _load_sample_index(sample_path)
    by_auditor: dict[str, list[dict[str, Any]]] = {}
    all_rows: list[dict[str, Any]] = []
    for p in existing:
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                r = json.loads(ln)
                all_rows.append(r)
                by_auditor.setdefault(str(r.get("auditor", p.stem)), []).append(r)

    if not all_rows:
        return {"status": "pending audit", "audited_items": 0, "cannot_determine_flag": False}

    # Deduplicate primary verdict per item (first auditor deterministically for point estimates)
    first_auditor = sorted(by_auditor.keys())[0]
    primary_rows = by_auditor[first_auditor]

    edge_ok = 0
    edge_decided = 0
    edge_cd = 0
    edge_total = 0
    edge_cluster_items: list[tuple[str, float]] = []

    by_dim: dict[str, dict[str, dict[str, int]]] = {
        "method": {},
        "confidence": {},
        "language": {},
        "kind": {},
    }

    path_valid = 0
    path_decided = 0
    no_path_cnt = 0
    stmt_unsup = 0
    stmt_decided = 0
    stmt_cd = 0
    stmt_total = 0

    for r in primary_rows:
        aid = str(r["audit_item_id"])
        repo = str(r.get("repo", ""))
        lang = str(r.get("language", ""))
        s_obj = sample_idx.get(aid, {})
        bundle = s_obj.get("bundle", {})
        edges_meta = {
            str(ed["edge_id"]): ed
            for ed in (bundle.get("selected_path") or r.get("selected_path") or [])
        }
        ev_map: dict[str, str] = r.get("edge_verdicts", {})
        sv_map: dict[str, str] = r.get("statement_verdicts", {})

        if not edges_meta and (bundle.get("no_resolved_path") or not ev_map):
            no_path_cnt += 1
        elif ev_map:
            vals = list(ev_map.values())
            if all(v != "CANNOT_DETERMINE" for v in vals):
                path_decided += 1
                if all(v == "CORRECT" for v in vals):
                    path_valid += 1

        for eid, verdict in sorted(ev_map.items()):
            edge_total += 1
            if verdict == "CANNOT_DETERMINE":
                edge_cd += 1
                continue
            is_cor = 1 if verdict == "CORRECT" else 0
            edge_ok += is_cor
            edge_decided += 1
            edge_cluster_items.append((repo, float(is_cor)))

            meta = edges_meta.get(eid, {})
            for dkey, mval in (
                ("method", str(meta.get("method", "unknown"))),
                ("confidence", str(meta.get("confidence", "unknown"))),
                ("language", lang or "unknown"),
                ("kind", str(meta.get("kind", "unknown"))),
            ):
                slot = by_dim[dkey].setdefault(mval, {"correct": 0, "total": 0})
                slot["correct"] += is_cor
                slot["total"] += 1

        for _sid, sver in sorted(sv_map.items()):
            stmt_total += 1
            if sver == "CANNOT_DETERMINE":
                stmt_cd += 1
                continue
            stmt_decided += 1
            if sver == "UNSUPPORTED":
                stmt_unsup += 1

    def _finalize_group(dmap: dict[str, dict[str, int]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in sorted(dmap.items()):
            lo, hi = wilson_ci(v["correct"], v["total"])
            out[k] = {
                "correct": v["correct"],
                "total": v["total"],
                "precision": round(v["correct"] / max(1, v["total"]), 6),
                "wilson_95ci": [lo, hi],
            }
        return out

    # Overlap kappa across auditors
    kappa_edge = None
    kappa_stmt = None
    overlap_items = 0
    if len(by_auditor) >= 2:
        auds = sorted(by_auditor.keys())[:2]
        m1 = {str(x["audit_item_id"]): x for x in by_auditor[auds[0]]}
        m2 = {str(x["audit_item_id"]): x for x in by_auditor[auds[1]]}
        common = sorted(set(m1.keys()) & set(m2.keys()))
        overlap_items = len(common)
        epairs: list[tuple[str, str]] = []
        spairs: list[tuple[str, str]] = []
        for aid in common:
            ev1, ev2 = m1[aid].get("edge_verdicts", {}), m2[aid].get("edge_verdicts", {})
            for eid in sorted(set(ev1.keys()) & set(ev2.keys())):
                epairs.append((str(ev1[eid]), str(ev2[eid])))
            sv1, sv2 = m1[aid].get("statement_verdicts", {}), m2[aid].get("statement_verdicts", {})
            for sid in sorted(set(sv1.keys()) & set(sv2.keys())):
                spairs.append((str(sv1[sid]), str(sv2[sid])))
        if epairs:
            kappa_edge = _cohens_kappa(epairs)
        if spairs:
            kappa_stmt = _cohens_kappa(spairs)

    cd_rate = round((edge_cd + stmt_cd) / max(1, edge_total + stmt_total), 6)
    e_wil = wilson_ci(edge_ok, edge_decided)
    e_boot = cluster_bootstrap_ci(edge_cluster_items, n_resamples=n_resamples, seed=seed)
    p_wil = wilson_ci(path_valid, path_decided)
    s_wil = wilson_ci(stmt_unsup, stmt_decided)

    # Optional Phase 2 calibration comparison
    p2_cal: Any = "pending held-out edge annotations"
    if phase2_gold_scores_path and phase2_gold_scores_path.is_file():
        p2_cal = json.loads(phase2_gold_scores_path.read_text(encoding="utf-8"))

    return {
        "status": "scored",
        "audited_items": len(primary_rows),
        "edge_precision": {
            "correct": edge_ok,
            "decided": edge_decided,
            "precision": round(edge_ok / max(1, edge_decided), 6),
            "wilson_95ci": list(e_wil),
            "cluster_bootstrap_95ci": [e_boot["ci_low"], e_boot["ci_high"]],
        },
        "path_validity_rate": {
            "valid": path_valid,
            "decided": path_decided,
            "rate": round(path_valid / max(1, path_decided), 6),
            "wilson_95ci": list(p_wil),
        },
        "unsupported_statement_rate": {
            "unsupported": stmt_unsup,
            "decided": stmt_decided,
            "rate": round(stmt_unsup / max(1, stmt_decided), 6),
            "wilson_95ci": list(s_wil),
        },
        "no_resolved_path_rate": round(no_path_cnt / max(1, len(primary_rows)), 6),
        "cannot_determine_rate": cd_rate,
        "cannot_determine_flag": cd_rate > 0.05,
        "by_method": _finalize_group(by_dim["method"]),
        "by_confidence": _finalize_group(by_dim["confidence"]),
        "by_language": _finalize_group(by_dim["language"]),
        "by_kind": _finalize_group(by_dim["kind"]),
        "overlap_kappa": {
            "overlap_items": overlap_items,
            "edge_kappa": kappa_edge,
            "statement_kappa": kappa_stmt,
        },
        "phase2_calibration_comparison": p2_cal,
    }

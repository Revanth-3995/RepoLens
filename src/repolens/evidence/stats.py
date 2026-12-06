"""Evidence path, method, and confidence mix statistics (Task A5)."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from repolens.evidence.builder import build_evidence_bundle
from repolens.qa.benchmark import _load_questions_raw
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.trec import load_trec_run
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def compute_evidence_stats_from_bundles(bundles: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate path tiers, hop lengths, edge methods/confidence, and per-language shares."""
    n = len(bundles)
    tier_counts: Counter[str] = Counter()
    length_counts: Counter[str] = Counter()
    method_counts: Counter[str] = Counter()
    conf_counts: Counter[str] = Counter()
    lang_counts: Counter[str] = Counter()
    lang_tiers: dict[str, Counter[str]] = {}

    for b in bundles:
        tier = str(b.get("path_tier", "none"))
        path = list(b.get("selected_path", []))
        plen = str(len(path)) if path else "none"
        lang = str(b.get("result", {}).get("language", "unknown"))
        tier_counts[tier] += 1
        length_counts[plen] += 1
        lang_counts[lang] += 1
        lang_tiers.setdefault(lang, Counter())[tier] += 1
        for ed in path:
            method_counts[str(ed.get("method", "unknown"))] += 1
            conf_counts[str(ed.get("confidence", "low"))] += 1

    return {
        "total_bundles": n,
        "tier_counts": dict(sorted(tier_counts.items())),
        "tier_shares": {k: round(v / max(1, n), 4) for k, v in sorted(tier_counts.items())},
        "no_resolved_path_rate": round(tier_counts.get("none", 0) / max(1, n), 4),
        "path_length_distribution": dict(sorted(length_counts.items())),
        "edge_method_mix": dict(sorted(method_counts.items())),
        "edge_confidence_mix": dict(sorted(conf_counts.items())),
        "by_language": {
            lg: {
                "total": cnt,
                "tiers": dict(sorted(lang_tiers[lg].items())),
            }
            for lg, cnt in sorted(lang_counts.items())
        },
    }


def compute_evidence_stats_for_run(
    *,
    run_path: Path | None = None,
    questions_path: Path,
    dbs_dir: Path,
    system: str = "B2",
    edge_view: str = "native",
    top_k: int = 3,
    limit_queries: int | None = None,
) -> dict[str, Any]:
    """Build bundles for top-K results of a TREC run (or live retrieval) and summarize Task A5 stats."""
    qs = _load_questions_raw(questions_path)
    if limit_queries is not None:
        qs = qs[:limit_queries]
    run_map = load_trec_run(run_path) if (run_path and run_path.is_file()) else {}

    by_repo: dict[str, list[dict[str, Any]]] = {}
    for q in qs:
        by_repo.setdefault(str(q["repo"]), []).append(q)

    bundles: list[dict[str, Any]] = []
    for rname, rqs in sorted(by_repo.items()):
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            continue
        with SQLiteStore(db_p) as store:
            graph = load_graph_for_edge_view(store, edge_view=edge_view)
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_p.parent / "retrieval_cache")
        adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
        for q in rqs:
            qid = str(q["qid"])
            qtext = str(q["text"])
            if qid in run_map:
                pairs = [(did, sc) for did, sc in run_map[qid][:top_k]]
            else:
                hits, _ = run_system_query(system, idx, adj, qid, qtext, top_k=top_k)
                pairs = [(h.doc_id, h.score) for h in hits]
            for rk, (did, sc) in enumerate(pairs, start=1):
                if did not in idx.doc_idx_by_external:
                    continue
                bundles.append(
                    build_evidence_bundle(
                        graph,
                        idx,
                        query_id=qid,
                        query_text=qtext,
                        system=system,
                        edge_view=edge_view,
                        target_doc_id=did,
                        rank=rk,
                        score=float(sc),
                    )
                )
    return {
        **compute_evidence_stats_from_bundles(bundles),
        "edge_view": edge_view,
        "system": system,
        "top_k": top_k,
    }

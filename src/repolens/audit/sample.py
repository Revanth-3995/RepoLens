"""E8 evidence validity stratified sampler (O18, strictly TRAINVAL OOF only)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from repolens.evidence.builder import build_evidence_bundle
from repolens.qa.benchmark import _load_questions_raw
from repolens.qa.splits import guard_test_split
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.trec import load_trec_run
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view

_CONF_ORDER = {"low": 0, "medium": 1, "high": 2}


def _read_context_lines(
    root_path: str,
    rel_path: str,
    center_line: int | None,
    *,
    radius: int = 10,
) -> dict[str, Any]:
    if not root_path or not rel_path or not center_line:
        return {"file": rel_path, "start_line": 1, "highlight_line": center_line or 1, "lines": []}
    fp = Path(root_path) / Path(rel_path)
    if not fp.is_file():
        return {"file": rel_path, "start_line": 1, "highlight_line": center_line, "lines": []}
    raw_lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
    lo = max(1, center_line - radius)
    hi = min(len(raw_lines), center_line + radius)
    return {
        "file": rel_path,
        "start_line": lo,
        "highlight_line": center_line,
        "lines": [{"line": ln, "text": raw_lines[ln - 1]} for ln in range(lo, hi + 1)],
    }


def _weakest_confidence(edges: list[dict[str, Any]]) -> str:
    if not edges:
        return "none"
    return min(
        (str(e.get("confidence", "low")) for e in edges), key=lambda c: _CONF_ORDER.get(c, 0)
    )


def sample_e8_bundles(
    *,
    run_path: Path | None,
    questions_path: Path,
    dbs_dir: Path = Path("bench/dbs"),
    splits_path: Path = Path("bench/splits.json"),
    out_path: Path = Path("bench/audit/sample.jsonl"),
    system: str = "B7",
    edge_view: str = "native",
    n: int = 150,
    seed: int = 20260401,
    top: int = 3,
    log_path: Path = Path("bench/test_access.log"),
) -> dict[str, Any]:
    """Sample `n` top-`top` bundles stratified by language x path_len x weakest_conf x tier."""
    qs = _load_questions_raw(questions_path)
    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_repos = {str(r) for r in splits.get("test", [])}

    # Refuse TEST repositories cleanly
    repos_in_q = sorted({str(q["repo"]) for q in qs})
    guard_test_split(
        repos_in_q, splits_path=splits_path, final=False, caller="audit sample", log_path=log_path
    )
    trainval_qs = [q for q in qs if str(q["repo"]) not in test_repos]

    run_map = load_trec_run(run_path) if (run_path and run_path.is_file()) else {}

    by_repo: dict[str, list[dict[str, Any]]] = {}
    for q in trainval_qs:
        by_repo.setdefault(str(q["repo"]), []).append(q)

    candidates: list[dict[str, Any]] = []
    for rname, rqs in sorted(by_repo.items()):
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            continue
        with SQLiteStore(db_p) as store:
            graph = load_graph_for_edge_view(store, edge_view=edge_view)
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_p.parent / "retrieval_cache")
        adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
        nodes_by_id = {nd.id: nd for nd in graph.nodes}
        files_by_id = {fl.id: fl for fl in graph.files}
        root = graph.snapshot.root_path

        for q in sorted(rqs, key=lambda x: str(x["qid"])):
            qid = str(q["qid"])
            qtext = str(q["text"])
            if qid in run_map:
                top_pairs = [(did, sc) for did, sc in run_map[qid][:top]]
            else:
                hits, _ = run_system_query(system, idx, adj, qid, qtext, top_k=top)
                top_pairs = [(h.doc_id, h.score) for h in hits]

            for rk, (did, sc) in enumerate(top_pairs, start=1):
                if did not in idx.doc_idx_by_external:
                    continue
                bundle = build_evidence_bundle(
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
                sel_path = bundle["selected_path"]
                plen = str(len(sel_path)) if sel_path else "none"
                wconf = _weakest_confidence(sel_path)
                ptier = str(bundle["path_tier"])
                lang = str(bundle["result"]["language"])
                stratum = f"{lang}|{plen}|{wconf}|{ptier}"

                # Collect endpoint + call-site source context (+/- 10 lines) for auditors cleanly
                edge_contexts: list[dict[str, Any]] = []
                for ed in sel_path:
                    src_nd = nodes_by_id.get(ed["src_node_id"])
                    dst_nd = nodes_by_id.get(ed["dst_node_id"]) if ed["dst_node_id"] else None
                    edge_contexts.append(
                        {
                            "edge_id": ed["edge_id"],
                            "kind": ed["kind"],
                            "direction": ed["direction"],
                            "call_site_context": _read_context_lines(
                                root, ed["call_site_file"], ed["call_site_line"], radius=10
                            ),
                            "src_context": _read_context_lines(
                                root,
                                files_by_id[src_nd.file_id].repo_rel_path
                                if (src_nd and src_nd.file_id in files_by_id)
                                else "",
                                src_nd.start_line if src_nd else None,
                                radius=10,
                            ),
                            "dst_context": _read_context_lines(
                                root,
                                files_by_id[dst_nd.file_id].repo_rel_path
                                if (dst_nd and dst_nd.file_id in files_by_id)
                                else "",
                                dst_nd.start_line if dst_nd else None,
                                radius=10,
                            ),
                        }
                    )

                sort_key = hashlib.sha256(f"{seed}:{qid}:{did}".encode()).hexdigest()
                item_id = hashlib.sha256(f"e8:{qid}:{did}".encode()).hexdigest()[:16]
                candidates.append(
                    {
                        "audit_item_id": item_id,
                        "qid": qid,
                        "question": qtext,
                        "repo": rname,
                        "language": lang,
                        "rank": rk,
                        "path_length": plen,
                        "weakest_confidence": wconf,
                        "path_tier": ptier,
                        "stratum": stratum,
                        "sort_key": sort_key,
                        "bundle": bundle,
                        "edge_contexts": edge_contexts,
                    }
                )

    # Balanced round-robin stratified sampling across strata up to `n`
    buckets: dict[str, list[dict[str, Any]]] = {}
    for c in candidates:
        buckets.setdefault(str(c["stratum"]), []).append(c)
    for sk in buckets:
        buckets[sk].sort(key=lambda x: str(x["sort_key"]))

    strata_keys = sorted(buckets.keys())
    selected: list[dict[str, Any]] = []
    pos = 0
    while len(selected) < n:
        added_round = False
        for sk in strata_keys:
            if pos < len(buckets[sk]):
                rec = dict(buckets[sk][pos])
                rec.pop("sort_key", None)
                selected.append(rec)
                added_round = True
                if len(selected) >= n:
                    break
        if not added_round:
            break
        pos += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        "".join(json.dumps(it, sort_keys=True) + "\n" for it in selected),
        encoding="utf-8",
    )
    return {
        "sample_path": str(out_path),
        "candidates_total": len(candidates),
        "sampled_count": len(selected),
        "strata_count": len(strata_keys),
        "target_n": n,
        "seed": seed,
    }

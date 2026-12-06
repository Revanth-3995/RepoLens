"""E9 (P2 secondary): SWE-bench Verified <=350 KLOC screening & zero-shot hunk transfer audit."""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

from repolens.config import IndexConfig
from repolens.features.extractor import extract_query_candidate_features
from repolens.pipeline import index_codebase
from repolens.rank.cv import score_query_end_to_end
from repolens.rank.learners import TrainedRanker, rows_to_matrix
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, build_candidate_pool
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store import SQLiteStore

SWEBENCH_API = (
    "https://datasets-server.huggingface.co/rows"
    "?dataset=princeton-nlp%2FSWE-bench_Verified&config=default&split=test"
)
KNOWN_REPO_APPROX_KLOC: dict[str, int] = {
    "astropy/astropy": 320,
    "django/django": 310,
    "matplotlib/matplotlib": 210,
    "mwaskom/seaborn": 32,
    "pallets/flask": 15,
    "psf/requests": 9,
    "pydata/xarray": 140,
    "pylint-dev/pylint": 75,
    "pytest-dev/pytest": 65,
    "scikit-learn/scikit-learn": 240,
    "sphinx-doc/sphinx": 155,
    "sympy/sympy": 490,
}
_PATCH_FILE_RE = re.compile(r"^\+\+\+ b/(.+)$", re.MULTILINE)
_PATCH_DEF_RE = re.compile(
    r"^@@ .*? @@\s*(?:def|async def|class)\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE
)


def _fetch_swebench_raw(raw_jsonl_path: Path) -> None:
    all_rows: list[dict[str, Any]] = []
    for offset in (0, 100, 200, 300, 400):
        with urllib.request.urlopen(
            f"{SWEBENCH_API}&offset={offset}&length=100", timeout=30
        ) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        for r in payload.get("rows", []):
            all_rows.append(r["row"])
    raw_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    raw_jsonl_path.write_bytes(
        ("\n".join(json.dumps(r, sort_keys=True) for r in all_rows) + "\n").encode("utf-8")
    )


def run_e9_swebench_transfer(
    *,
    raw_jsonl_path: Path = Path("bench/secondary/swebench_verified_raw.jsonl"),
    splits_path: Path = Path("bench/splits.json"),
    out_dir: Path = Path("bench/secondary"),
    repos_cache_dir: Path = Path("bench/secondary/repos"),
    dbs_out_dir: Path = Path("bench/secondary/dbs"),
    model_b6: TrainedRanker | None = None,
    model_b7: TrainedRanker | None = None,
    max_kloc: int = 350,
    min_repos: int = 6,
    max_instances_per_repo: int = 5,
    allow_download: bool = False,
) -> dict[str, Any]:
    """Screen SWE-bench <=350 KLOC non-test repos and run zero-shot eval when cloned."""
    if not raw_jsonl_path.is_file():
        if not allow_download:
            return {
                "status": "deferred_no_network",
                "reason": (
                    f"Missing {raw_jsonl_path}; pass --allow-download to fetch SWE-bench."
                ),
                "max_kloc": max_kloc,
            }
        _fetch_swebench_raw(raw_jsonl_path)

    rows = [
        json.loads(ln)
        for ln in raw_jsonl_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_names = {str(n).lower() for n in splits.get("test", [])}

    by_repo = Counter(str(r["repo"]) for r in rows)
    screened: list[dict[str, Any]] = []
    qualified_repos: set[str] = set()
    for slug, cnt in sorted(by_repo.items()):
        kloc = KNOWN_REPO_APPROX_KLOC.get(slug, 999)
        short = slug.split("/")[-1].lower()
        overlaps_test = short in test_names
        qualifies = (kloc <= max_kloc) and (not overlaps_test)
        screened.append(
            {
                "repo": slug,
                "instances": cnt,
                "approx_kloc": kloc,
                "overlaps_test": overlaps_test,
                "qualifies": qualifies,
            }
        )
        if qualifies:
            qualified_repos.add(slug)

    qualified_instances: list[dict[str, Any]] = []
    for r in rows:
        if r["repo"] not in qualified_repos:
            continue
        patch = str(r.get("patch", ""))
        files = sorted(set(_PATCH_FILE_RE.findall(patch)))
        hunks = sorted(set(_PATCH_DEF_RE.findall(patch)))
        if not files and not hunks:
            continue
        qualified_instances.append(
            {
                "instance_id": str(r["instance_id"]),
                "repo": str(r["repo"]),
                "base_commit": str(r.get("base_commit", "")),
                "problem_statement": str(r.get("problem_statement", "")),
                "patch_files": files,
                "patch_hunk_symbols": hunks,
            }
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    subset_path = out_dir / "swebench_e9_350kloc.jsonl"
    raw_bytes = (
        "\n".join(json.dumps(x, sort_keys=True) for x in qualified_instances) + "\n"
    ).encode("utf-8")
    subset_path.write_bytes(raw_bytes)
    subset_sha = hashlib.sha256(raw_bytes).hexdigest()

    # Zero-shot evaluation on locally checked-out repos if present in bench/secondary/repos/<short>
    evaluated_instances: list[dict[str, Any]] = []
    repos_evaluated: set[str] = set()
    if model_b6 is not None and model_b7 is not None and repos_cache_dir.is_dir():
        by_q_repo: dict[str, list[dict[str, Any]]] = {}
        for inst in qualified_instances:
            by_q_repo.setdefault(inst["repo"], []).append(inst)

        for repo_slug, inst_list in sorted(by_q_repo.items()):
            short = repo_slug.replace("/", "__")
            checkout = repos_cache_dir / short
            if not checkout.is_dir():
                alt = repos_cache_dir / repo_slug.split("/")[-1]
                checkout = alt if alt.is_dir() else checkout
            if not checkout.is_dir():
                continue

            db_dir = dbs_out_dir / short
            if not (db_dir / "repolens.db").is_file():
                index_codebase(
                    IndexConfig(target_path=checkout, out_dir=db_dir, providers=("native",))
                )
            with SQLiteStore(db_dir / "repolens.db") as store:
                graph = store.load_graph(provider="native")
            idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=db_dir / "retrieval_cache")
            adj = FunctionGraphAdj.build(graph, idx, edge_view="native")
            m_map = {m.node_id: m for m in graph.function_metrics}
            n_map = {n.id: n for n in graph.nodes}

            for inst in inst_list[:max_instances_per_repo]:
                qid = inst["instance_id"]
                qtext = inst["problem_statement"][:1500]
                patch_files = set(inst["patch_files"])
                patch_syms = set(inst["patch_hunk_symbols"])
                gold_docs = {
                    d.doc_id
                    for d in idx.docs
                    if d.repo_rel_path in patch_files and (not patch_syms or d.name in patch_syms)
                }
                if not gold_docs:
                    gold_docs = {d.doc_id for d in idx.docs if d.repo_rel_path in patch_files}
                if not gold_docs:
                    continue

                cand_idx = build_candidate_pool(idx, adj, qtext, config=DEFAULT_POOL_CONFIG)
                f_rows = extract_query_candidate_features(
                    graph,
                    idx,
                    adj,
                    query_id=qid,
                    query_text=qtext,
                    candidate_indices=cand_idx,
                    metric_by_node=m_map,
                    node_by_id=n_map,
                )
                b2_hits, _ = run_system_query(
                    "B2", idx, adj, qid, qtext, top_k=max(1, len(idx.docs))
                )
                b2_order = [h.doc_id for h in b2_hits]

                rec: dict[str, Any] = {
                    "instance_id": qid,
                    "repo": repo_slug,
                    "gold_count": len(gold_docs),
                }
                for tag, mdl in (("B6", model_b6), ("B7", model_b7)):
                    x_mat = rows_to_matrix(f_rows, mdl.feature_names)
                    scs = mdl.predict_scores(x_mat)
                    ranked = score_query_end_to_end(
                        [
                            (str(fr["doc_id"]), float(s), float(fr.get("b2_bm25f_score", 0.0)))
                            for fr, s in zip(f_rows, scs, strict=True)
                        ],
                        b2_order,
                        setting="end_to_end",
                    )
                    r10 = len(set(ranked[:10]) & gold_docs) / len(gold_docs)
                    rr = next((1.0 / (k + 1) for k, d in enumerate(ranked) if d in gold_docs), 0.0)
                    rec[tag] = {"recall_10": round(r10, 6), "mrr": round(rr, 6)}
                evaluated_instances.append(rec)
                repos_evaluated.add(repo_slug)

    n_ev = len(evaluated_instances)
    b6_r10 = (sum(x["B6"]["recall_10"] for x in evaluated_instances) / n_ev) if n_ev else None
    b7_r10 = (sum(x["B7"]["recall_10"] for x in evaluated_instances) / n_ev) if n_ev else None

    return {
        "status": "evaluated" if n_ev > 0 else "audit_only_clones_not_present",
        "max_kloc": max_kloc,
        "min_repos_target": min_repos,
        "qualified_repos": sorted(qualified_repos),
        "qualified_repos_count": len(qualified_repos),
        "meets_repo_threshold": len(qualified_repos) >= min_repos,
        "qualified_instances_count": len(qualified_instances),
        "subset_jsonl": str(subset_path),
        "subset_sha256": subset_sha,
        "screened_repos": screened,
        "evaluated_instances_count": n_ev,
        "evaluated_repos": sorted(repos_evaluated),
        "b6_recall_10": round(b6_r10, 6) if b6_r10 is not None else None,
        "b7_recall_10": round(b7_r10, 6) if b7_r10 is not None else None,
        "instances": evaluated_instances,
    }

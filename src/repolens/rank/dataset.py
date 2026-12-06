"""Leak-proof ranker dataset construction (the ONLY module joining features with qrels)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from repolens.features.extractor import extract_query_candidate_features
from repolens.features.schema import FEATURE_NAMES, FEATURE_VERSION, feature_schema_hash
from repolens.qa.splits import guard_test_split
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import DEFAULT_DENSE_MODEL, score_pool_dense
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, PoolConfig, build_candidate_pool
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


@dataclass(slots=True)
class RankDataset:
    """Joined candidate-level supervised dataset with repo-grouped fold metadata."""

    rows: list[dict[str, Any]]
    folds_by_repo: dict[str, int]
    test_repos: set[str]
    weak_only_repos: set[str]
    # Full qrels map (qid -> {doc_id: grade}) retained ONLY inside RankDataset for OOF/eval scoring
    qrels_by_qid: dict[str, dict[str, int]]
    # Deterministic B2 ranking outside candidate pools (qid -> [doc_id, ...]) for O15 scoring
    b2_order_by_qid: dict[str, list[str]] = field(default_factory=dict)
    query_meta: dict[str, dict[str, Any]] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def dataset_hash(self) -> str:
        payload = json.dumps(
            {
                "rows": [
                    (
                        r["query_id"],
                        r["doc_id"],
                        r["repo"],
                        int(r["relevance"]),
                        [round(float(r.get(c, 0.0)), 8) for c in FEATURE_NAMES],
                    )
                    for r in self.rows
                ],
                "schema_hash": self.metadata.get("feature_schema_hash", feature_schema_hash()),
                "edge_view": self.metadata.get("edge_view", "native"),
            },
            sort_keys=True,
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:16]

    def queries_for_repos(self, repos: set[str] | list[str]) -> list[str]:
        rset = set(repos)
        return sorted({str(r["query_id"]) for r in self.rows if str(r["repo"]) in rset})

    def split_rows_by_repo(
        self,
        repos: set[str] | list[str],
        *,
        for_training: bool,
    ) -> list[dict[str, Any]]:
        """Return rows in `repos`. Zero-positive queries dropped only when `for_training`."""
        rset = set(repos)
        selected = [r for r in self.rows if str(r["repo"]) in rset]
        if not for_training:
            return selected
        pos_qids: set[str] = set()
        for r in selected:
            if int(r["relevance"]) > 0:
                pos_qids.add(str(r["query_id"]))
        return [r for r in selected if str(r["query_id"]) in pos_qids]

    def save(self, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "metadata": {**self.metadata, "dataset_hash": self.dataset_hash},
            "folds_by_repo": self.folds_by_repo,
            "test_repos": sorted(self.test_repos),
            "weak_only_repos": sorted(self.weak_only_repos),
            "qrels_by_qid": self.qrels_by_qid,
            "b2_order_by_qid": self.b2_order_by_qid,
            "query_meta": self.query_meta,
            "rows": self.rows,
        }
        out_path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return out_path

    @classmethod
    def load(cls, path: Path) -> RankDataset:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            rows=list(data["rows"]),
            folds_by_repo={str(k): int(v) for k, v in data.get("folds_by_repo", {}).items()},
            test_repos=set(data.get("test_repos", [])),
            weak_only_repos=set(data.get("weak_only_repos", [])),
            qrels_by_qid={
                str(q): {str(d): int(g) for d, g in dm.items()}
                for q, dm in data.get("qrels_by_qid", {}).items()
            },
            b2_order_by_qid={
                str(q): [str(d) for d in dl] for q, dl in data.get("b2_order_by_qid", {}).items()
            },
            query_meta={str(q): dict(m) for q, m in data.get("query_meta", {}).items()},
            metadata=dict(data.get("metadata", {})),
        )


def _load_qrels(qrels_path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    if not qrels_path.is_file():
        return out
    text = qrels_path.read_text(encoding="utf-8")
    if qrels_path.suffix == ".jsonl":
        for line in text.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            qid = str(obj["qid"])
            did = str(obj["doc_id"])
            rel = obj.get("relevance")
            if rel is not None:
                out.setdefault(qid, {})[did] = int(rel)
    else:
        for line in text.splitlines():
            parts = line.strip().split()
            if len(parts) >= 4:
                out.setdefault(parts[0], {})[parts[2]] = int(parts[3])
    return out


def _load_questions_files(questions_path: Path) -> list[dict[str, Any]]:
    files = sorted(questions_path.glob("*.yaml")) if questions_path.is_dir() else [questions_path]
    out: list[dict[str, Any]] = []
    for fp in files:
        if not fp.is_file():
            continue
        data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        repo = str(data.get("repo", fp.stem))
        lang = str(data.get("language", ""))
        for q in data.get("questions", []) or []:
            item = dict(q)
            item.setdefault("repo", repo)
            item.setdefault("language", lang)
            out.append(item)
    return out


def load_feature_rows(features_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load extracted feature JSONL or directory of feature JSONLs and validate schema hash."""
    files = (
        sorted(features_path.glob("*.features.jsonl")) + sorted(features_path.glob("*.jsonl"))
        if features_path.is_dir()
        else [features_path]
    )
    seen_files: list[Path] = []
    seen_set: set[Path] = set()
    for f in files:
        if f.is_file() and f not in seen_set:
            seen_set.add(f)
            seen_files.append(f)

    rows: list[dict[str, Any]] = []
    expected_schema = feature_schema_hash()
    for fp in seen_files:
        for line in fp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "schema_hash" in row and row["schema_hash"] != expected_schema:
                raise ValueError(
                    f"Feature schema hash mismatch in {fp}: got {row['schema_hash']}, "
                    f"expected {expected_schema} ({FEATURE_VERSION})."
                )
            rows.append(row)
    return rows, {"feature_schema_hash": expected_schema, "feature_version": FEATURE_VERSION}


def _compute_pool_dense_features(
    query_text: str,
    candidate_rows: list[dict[str, Any]],
    docs_by_id: dict[str, Any],
    *,
    model_id: str,
    local_files_only: bool,
) -> dict[str, tuple[float, float]]:
    pool_docs = [
        docs_by_id[str(r["doc_id"])] for r in candidate_rows if str(r["doc_id"]) in docs_by_id
    ]
    cos_map, norm_map = score_pool_dense(
        query_text,
        pool_docs,
        model_id=model_id,
        local_files_only=local_files_only,
    )
    return {
        did: (float(cos_map.get(did, 0.0)), float(norm_map.get(did, 0.0)))
        for did in (str(r["doc_id"]) for r in candidate_rows)
    }


def build_rank_dataset(
    *,
    questions_path: Path,
    qrels_path: Path,
    dbs_dir: Path,
    splits_path: Path = Path("bench/splits.json"),
    edge_view: str = "native",
    pool_mode: str = "primary",
    pool_config: PoolConfig = DEFAULT_POOL_CONFIG,
    preextracted_features_path: Path | None = None,
    include_dense_pool: bool = False,
    include_file_ppr: bool = False,
    dense_model_id: str = DEFAULT_DENSE_MODEL,
    dense_local_only: bool = True,
    allowed_splits: tuple[str, ...] = ("trainval",),
    weak: bool = False,
    final: bool = False,
    source_tag: str = "pilot",
    test_log_path: Path = Path("bench/test_access.log"),
) -> RankDataset:
    """Build deterministic supervised dataset joining label-free features with qrels."""
    splits_raw = (
        json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    )
    test_repos = {str(x) for x in splits_raw.get("test", [])}
    trainval_repos = {str(x) for x in splits_raw.get("trainval", [])}
    weak_only_repos = {str(x) for x in splits_raw.get("weak_only", [])}
    folds_by_repo = {str(k): int(v) for k, v in splits_raw.get("folds", {}).items()}

    allowed_repos: set[str] = set()
    for sp in allowed_splits:
        sp_low = sp.lower()
        if sp_low == "trainval":
            allowed_repos |= trainval_repos
        elif sp_low == "weak_only":
            allowed_repos |= weak_only_repos
        elif sp_low == "test":
            allowed_repos |= test_repos
        else:
            raise ValueError(f"Unknown split selector '{sp}'")

    questions = _load_questions_files(questions_path)
    if allowed_repos:
        questions = [q for q in questions if str(q.get("repo", "")) in allowed_repos]

    repos_present = sorted({str(q["repo"]) for q in questions})
    guard_test_split(
        repos_present,
        splits_path=splits_path,
        final=final,
        caller="rank dataset",
        log_path=test_log_path,
    )

    qrels_all = _load_qrels(qrels_path)
    pre_rows_by_repo_qid: dict[tuple[str, str], list[dict[str, Any]]] = {}
    if preextracted_features_path is not None:
        raw_pre, _ = load_feature_rows(preextracted_features_path)
        for pr in raw_pre:
            pre_rows_by_repo_qid.setdefault((str(pr["repo"]), str(pr["query_id"])), []).append(pr)

    by_repo: dict[str, list[dict[str, Any]]] = {}
    for q in questions:
        by_repo.setdefault(str(q["repo"]), []).append(q)

    joined_rows: list[dict[str, Any]] = []
    b2_order_by_qid: dict[str, list[str]] = {}
    query_meta: dict[str, dict[str, Any]] = {}
    judged_qids: set[str] = set()

    for repo_name in sorted(by_repo):
        db_path = dbs_dir / repo_name / "repolens.db"
        if not db_path.is_file():
            raise FileNotFoundError(f"Missing indexed DB for repo '{repo_name}': {db_path}")
        with SQLiteStore(db_path) as store:
            graph = load_graph_for_edge_view(store, edge_view=edge_view)

        cdir = db_path.parent / "retrieval_cache"
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
        adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
        metric_by_node = {m.node_id: m for m in graph.function_metrics}
        node_by_id = {n.id: n for n in graph.nodes}
        docs_by_id = {d.doc_id: d for d in idx.docs}

        for q in sorted(by_repo[repo_name], key=lambda x: str(x["qid"])):
            qid = str(q["qid"])
            qtext = str(q["text"])
            qrel_map = qrels_all.get(qid, {})
            if qrel_map:
                judged_qids.add(qid)

            # B2 full universe ordering for deterministic O15 fallback scoring
            b2_hits, _ = run_system_query("B2", idx, adj, qid, qtext, top_k=max(1, len(idx.docs)))
            b2_score_map = {h.doc_id: float(h.score) for h in b2_hits}
            b2_docs = [h.doc_id for h in b2_hits]
            seen_b2 = set(b2_docs)
            if len(seen_b2) < len(idx.docs):
                for d in sorted(idx.docs, key=lambda x: x.doc_id):
                    if d.doc_id not in seen_b2:
                        b2_docs.append(d.doc_id)
            b2_order_by_qid[qid] = b2_docs

            key = (repo_name, qid)
            if key in pre_rows_by_repo_qid:
                feat_rows = [dict(r) for r in pre_rows_by_repo_qid[key]]
            else:
                cand_indices = build_candidate_pool(
                    idx, adj, qtext, config=pool_config, pool_mode=pool_mode
                )
                feat_rows = extract_query_candidate_features(
                    graph,
                    idx,
                    adj,
                    query_id=qid,
                    query_text=qtext,
                    candidate_indices=cand_indices,
                    pool_config=pool_config,
                    dense_index=None,
                    metric_by_node=metric_by_node,
                    node_by_id=node_by_id,
                    include_file_ppr=include_file_ppr,
                )

            dense_feats: dict[str, tuple[float, float]] = {}
            if include_dense_pool and feat_rows:
                dense_feats = _compute_pool_dense_features(
                    qtext,
                    feat_rows,
                    docs_by_id,
                    model_id=dense_model_id,
                    local_files_only=dense_local_only,
                )

            has_pos = False
            max_grade = 0
            for fr in feat_rows:
                did = str(fr["doc_id"])
                grade = int(qrel_map.get(did, 0))
                if grade > 0:
                    has_pos = True
                if grade > max_grade:
                    max_grade = grade
                fr["relevance"] = grade
                fr["fold"] = folds_by_repo.get(repo_name, -1)
                fr.setdefault("b2_bm25f_score", b2_score_map.get(did, 0.0))
                if include_dense_pool:
                    dc, dz = dense_feats.get(did, (0.0, 0.0))
                    fr["dense_pool_cosine"] = dc
                    fr["dense_pool_zscore"] = dz
                    fr["norm_dense_pool_cosine"] = dz
                    fr["norm_dense_pool_zscore"] = dz
                joined_rows.append(fr)

            gold_max = max(qrel_map.values(), default=0)
            query_meta[qid] = {
                "repo": repo_name,
                "language": str(q.get("language", "")),
                "category": str(q.get("category", "")),
                "identifier_bearing": bool(q.get("identifier_bearing", False)),
                "gold_files_count": len(
                    {
                        docs_by_id[d].repo_rel_path
                        for d, g in qrel_map.items()
                        if g > 0 and d in docs_by_id
                    }
                ),
                "has_positive_in_pool": has_pos,
                "max_pool_grade": max_grade,
                "max_gold_grade": gold_max,
                "unindexed_gold": sum(
                    1 for d, g in qrel_map.items() if g > 0 and d not in docs_by_id
                ),
                "total_gold_pos": sum(1 for g in qrel_map.values() if g > 0),
                "fold": folds_by_repo.get(repo_name, -1),
            }

    pilot_flag = bool(weak or ("final" not in source_tag.lower()) or (len(judged_qids) < 100))
    meta = {
        "feature_version": FEATURE_VERSION,
        "feature_schema_hash": feature_schema_hash(),
        "edge_view": edge_view,
        "pool_mode": pool_mode,
        "pool_cap": int(pool_config.max_candidates),
        "include_dense_pool": include_dense_pool,
        "include_file_ppr": include_file_ppr,
        "dense_model_id": dense_model_id if include_dense_pool else None,
        "weak": weak,
        "pilot": pilot_flag,
        "source_tag": source_tag,
        "repos_count": len(by_repo),
        "questions_count": len(query_meta),
        "judged_questions_count": len(judged_qids),
        "rows_count": len(joined_rows),
    }

    return RankDataset(
        rows=joined_rows,
        folds_by_repo=folds_by_repo,
        test_repos=test_repos,
        weak_only_repos=weak_only_repos,
        qrels_by_qid=qrels_all,
        b2_order_by_qid=b2_order_by_qid,
        query_meta=query_meta,
        metadata=meta,
    )

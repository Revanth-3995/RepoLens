"""Typer CLI subcommands for `repolens retrieve ...` (Task A)."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import typer
import yaml

from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import (
    DEFAULT_DENSE_MODEL,
    DenseIndex,
    benchmark_dense_proxy,
    detect_dense_availability,
)
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.trec import RankedHit, write_trec_run
from repolens.retrieve.tune import tune_system_on_trainval
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def _default_cache_dir(db_path: Path, cache_dir: Path | None) -> Path:
    return cache_dir if cache_dir is not None else (db_path.parent / "retrieval_cache")


def _load_queries_file(path: Path) -> list[dict[str, Any]]:
    if path.is_dir():
        out: list[dict[str, Any]] = []
        for p in sorted(path.glob("*.yaml")):
            data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            out.extend(data.get("questions", []) if isinstance(data, dict) else data)
        return out
    if path.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return list(data.get("questions", []) if isinstance(data, dict) else data)
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def register_retrieve_commands(retrieve_app: typer.Typer) -> None:
    """Attach `repolens retrieve ...` subcommands."""

    @retrieve_app.command("index")
    def cmd_retrieve_index(
        db: Path = typer.Option(..., "--db", help="Path to repolens.db."),
        dense: bool = typer.Option(False, "--dense", help="Also build local dense [dense] cache."),
        model: str = typer.Option(DEFAULT_DENSE_MODEL, "--model"),
        cache_dir: Path | None = typer.Option(None, "--cache-dir"),
        snapshot: str | None = typer.Option(None, "--snapshot"),
        rebuild: bool = typer.Option(False, "--rebuild"),
        allow_download: bool = typer.Option(
            False, "--allow-download", help="Allow HuggingFace fetch if model not cached yet."
        ),
    ) -> None:
        """Build (or load cached) deterministic BM25F (+ optional dense) retrieval index."""
        t0 = time.perf_counter()
        cdir = _default_cache_dir(db, cache_dir)
        with SQLiteStore(db) as store:
            graph = store.load_graph(snapshot, provider="native")
            idx, cache_hit = RetrievalIndex.load_or_build(graph, cache_dir=cdir, rebuild=rebuild)
            bm25_path = idx.cache_file_path(cdir)
            now_iso = datetime.now(tz=UTC).isoformat()
            with store.connection:
                store.connection.execute(
                    """
                    INSERT OR REPLACE INTO retrieval_caches (
                        snapshot_id, cache_kind, tokenizer_hash, model_id,
                        cache_path, doc_count, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        graph.snapshot.id,
                        "bm25",
                        idx.tokenizer_hash,
                        "",
                        str(bm25_path),
                        len(idx.docs),
                        now_iso,
                    ),
                )
            dense_info: dict[str, Any] = {"built": False}
            if dense:
                ok, reason = detect_dense_availability()
                if not ok:
                    dense_info = {"built": False, "reason": reason}
                else:
                    didx, d_hit = DenseIndex.load_or_build(
                        graph.snapshot.graph_hash,
                        idx.docs,
                        cache_dir=cdir,
                        model_id=model,
                        local_files_only=not allow_download,
                    )
                    with store.connection:
                        store.connection.execute(
                            """
                            INSERT OR REPLACE INTO retrieval_caches (
                                snapshot_id, cache_kind, tokenizer_hash, model_id,
                                cache_path, doc_count, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                graph.snapshot.id,
                                "dense",
                                didx.model_sha,
                                didx.model_id,
                                str(cdir),
                                len(idx.docs),
                                datetime.now(tz=UTC).isoformat(),
                            ),
                        )
                    dense_info = {
                        "built": True,
                        "cache_hit": d_hit,
                        "model_id": didx.model_id,
                        "model_sha": didx.model_sha,
                        "licence": didx.licence,
                    }

        typer.echo(
            json.dumps(
                {
                    "snapshot_id": graph.snapshot.id,
                    "graph_hash": graph.snapshot.graph_hash,
                    "tokenizer_hash": idx.tokenizer_hash,
                    "doc_count": len(idx.docs),
                    "cache_hit": cache_hit,
                    "bm25_cache": str(bm25_path),
                    "dense": dense_info,
                    "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                },
                indent=2,
                sort_keys=True,
            )
        )

    @retrieve_app.command("query")
    def cmd_retrieve_query(
        db: Path = typer.Option(..., "--db"),
        query: str = typer.Option(..., "--query"),
        system: str = typer.Option(
            "B2", "--system", help="B0 | B1 | B2 | B3 | B4 | B4a | B5 | B6 | B7 | B6d | B8"
        ),
        edge_view: str = typer.Option("native", "--edge-view"),
        top_k: int = typer.Option(10, "--top-k", min=1),
        explain: bool = typer.Option(False, "--explain"),
        model: str = typer.Option(DEFAULT_DENSE_MODEL, "--model"),
        ranker_model: Path | None = typer.Option(
            None, "--ranker-model", help="Path to trained Phase 4 model JSON for B6/B7/B6d/B8."
        ),
        cache_dir: Path | None = typer.Option(None, "--cache-dir"),
        snapshot: str | None = typer.Option(None, "--snapshot"),
        evidence: str = typer.Option("none", "--evidence", help="none | json | md"),
    ) -> None:
        """Query a repository snapshot interactively via any retrieval system or ranker."""
        from repolens.evidence.builder import build_evidence_bundle
        from repolens.evidence.render import render_bundle_markdown

        t0 = time.perf_counter()
        cdir = _default_cache_dir(db, cache_dir)
        with SQLiteStore(db) as store:
            graph = load_graph_for_edge_view(store, snapshot, edge_view=edge_view)
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
        sys_up = system.upper()
        if sys_up in ("B6", "B7", "B6A", "B7A", "B6D", "B8") or ranker_model is not None:
            from repolens.rank.cv import score_repo_queries_with_ranker
            from repolens.rank.learners import TrainedRanker

            mpath = ranker_model or Path(f"results/phase4/models/{system.lower()}.json")
            if not mpath.is_file():
                raise typer.BadParameter(
                    f"Trained ranker model required for {system}: missing {mpath}"
                )
            rmodel = TrainedRanker.load(mpath)
            scored = score_repo_queries_with_ranker(
                db,
                rmodel,
                [("q_interactive", query)],
                edge_view=edge_view,
                top_k=top_k,
                explain=explain,
                dense_model_id=model,
                cache_dir=cdir,
            )
            hits_list = scored[0]["hits"] if scored else []
            if evidence in ("json", "md"):
                bundles = [
                    build_evidence_bundle(
                        graph,
                        idx,
                        query_id="q_interactive",
                        query_text=query,
                        system=system,
                        edge_view=edge_view,
                        target_doc_id=str(h["doc_id"]),
                        rank=int(h["rank"]),
                        score=float(h["score"]),
                        model_hash=rmodel.model_hash(),
                        feature_contributions=h.get("explain"),
                        learner_name=rmodel.learner,
                    )
                    for h in hits_list
                ]
                if evidence == "md":
                    typer.echo("\n---\n".join(render_bundle_markdown(b) for b in bundles))
                    return
                typer.echo(json.dumps({"system": system, "bundles": bundles}, indent=2))
                return
            typer.echo(
                json.dumps(
                    {
                        "system": system,
                        "edge_view": edge_view,
                        "model_hash": rmodel.model_hash(),
                        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                        "hits": hits_list,
                    },
                    indent=2,
                )
            )
            return

        adj: FunctionGraphAdj | None = (
            FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
            if sys_up in ("B3", "B4", "B4A")
            else None
        )
        didx = None
        if sys_up == "B5":
            didx, _ = DenseIndex.load_or_build(
                graph.snapshot.graph_hash,
                idx.docs,
                cache_dir=cdir,
                model_id=model,
                local_files_only=True,
            )
        hits, meta = run_system_query(
            system, idx, adj, "q_interactive", query, top_k=top_k, dense_index=didx, explain=explain
        )
        rows: list[dict[str, Any]] = []
        exp_map = meta.get("field_explanations", {})
        for h in hits:
            doc_i = idx.doc_idx_by_external[h.doc_id]
            doc = idx.docs[doc_i]
            item = {
                "rank": h.rank,
                "score": round(h.score, 6),
                "doc_id": h.doc_id,
                "qualified_name": doc.qualified_name,
                "file": doc.repo_rel_path,
                "line": doc.start_line,
            }
            if explain and doc_i in exp_map:
                item["explain"] = exp_map[doc_i]
            rows.append(item)

        if evidence in ("json", "md"):
            bundles = [
                build_evidence_bundle(
                    graph,
                    idx,
                    query_id="q_interactive",
                    query_text=query,
                    system=system,
                    edge_view=edge_view,
                    target_doc_id=str(r["doc_id"]),
                    rank=int(r["rank"]),
                    score=float(r["score"]),
                )
                for r in rows
            ]
            if evidence == "md":
                typer.echo("\n---\n".join(render_bundle_markdown(b) for b in bundles))
                return
            typer.echo(json.dumps({"system": system, "bundles": bundles}, indent=2))
            return

        typer.echo(
            json.dumps(
                {
                    "system": system,
                    "edge_view": edge_view,
                    "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                    "hits": rows,
                },
                indent=2,
            )
        )

    @retrieve_app.command("run")
    def cmd_retrieve_run(
        db: Path = typer.Option(..., "--db"),
        queries: Path = typer.Option(..., "--queries"),
        system: str = typer.Option("B2", "--system"),
        out: Path = typer.Option(..., "--out"),
        edge_view: str = typer.Option("native", "--edge-view"),
        top_k: int = typer.Option(100, "--top-k", min=1),
        model: str = typer.Option(DEFAULT_DENSE_MODEL, "--model"),
        ranker_model: Path | None = typer.Option(
            None, "--ranker-model", help="Path to trained Phase 4 model JSON for B6/B7/B6d/B8."
        ),
        cache_dir: Path | None = typer.Option(None, "--cache-dir"),
        snapshot: str | None = typer.Option(None, "--snapshot"),
    ) -> None:
        """Batch-run a query file against a DB and write a deterministic TREC run file."""
        cdir = _default_cache_dir(db, cache_dir)
        qlist = _load_queries_file(queries)
        with SQLiteStore(db) as store:
            graph = load_graph_for_edge_view(store, snapshot, edge_view=edge_view)
        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
        sys_up = system.upper()
        if sys_up in ("B6", "B7", "B6A", "B7A", "B6D", "B8") or ranker_model is not None:
            from repolens.rank.cv import score_repo_queries_with_ranker
            from repolens.rank.learners import TrainedRanker

            mpath = ranker_model or Path(f"results/phase4/models/{system.lower()}.json")
            if not mpath.is_file():
                raise typer.BadParameter(
                    f"Trained ranker model required for {system}: missing {mpath}"
                )
            rmodel = TrainedRanker.load(mpath)
            matching_qs = [
                (str(q["qid"]), str(q["text"]))
                for q in qlist
                if not q.get("repo") or str(q.get("repo")) == idx.repo_name
            ]
            scored = score_repo_queries_with_ranker(
                db,
                rmodel,
                matching_qs,
                edge_view=edge_view,
                top_k=top_k,
                explain=False,
                dense_model_id=model,
                cache_dir=cdir,
            )
            all_hits = [
                RankedHit(
                    query_id=str(qres["query_id"]),
                    doc_id=str(h["doc_id"]),
                    node_id=str(h["node_id"]),
                    rank=int(h["rank"]),
                    score=float(h["score"]),
                    run_tag=system,
                )
                for qres in scored
                for h in qres["hits"]
            ]
            write_trec_run(all_hits, out)
            typer.echo(
                json.dumps(
                    {"queries": len(qlist), "hits_written": len(all_hits), "out": str(out)},
                    indent=2,
                )
            )
            return

        adj: FunctionGraphAdj | None = (
            FunctionGraphAdj.build(graph, idx, edge_view=edge_view)
            if sys_up in ("B3", "B4", "B4A")
            else None
        )
        didx = None
        if sys_up == "B5":
            didx, _ = DenseIndex.load_or_build(
                graph.snapshot.graph_hash,
                idx.docs,
                cache_dir=cdir,
                model_id=model,
                local_files_only=True,
            )
        all_hits = []
        for q in qlist:
            q_repo = q.get("repo")
            if q_repo and str(q_repo) != idx.repo_name:
                continue
            hits, _ = run_system_query(
                system, idx, adj, str(q["qid"]), str(q["text"]), top_k=top_k, dense_index=didx
            )
            all_hits.extend(hits)
        write_trec_run(all_hits, out)
        typer.echo(
            json.dumps(
                {"queries": len(qlist), "hits_written": len(all_hits), "out": str(out)}, indent=2
            )
        )

    @retrieve_app.command("tune")
    def cmd_retrieve_tune(
        questions: Path = typer.Option(Path("bench/questions"), "--questions"),
        qrels: Path = typer.Option(Path("bench/qrels/qrels.txt"), "--qrels"),
        splits: Path = typer.Option(Path("bench/splits.json"), "--splits"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        system: str = typer.Option("B4", "--system"),
        out: Path = typer.Option(Path("results/phase3/tuned_params.json"), "--out"),
    ) -> None:
        """Tune retrieval hyperparameters via repo-grouped CV strictly on TRAINVAL folds."""
        split_data = json.loads(splits.read_text(encoding="utf-8")) if splits.is_file() else {}
        test_repos = set(split_data.get("test", []))
        folds_map: dict[str, int] = {
            str(r): int(f) for r, f in split_data.get("folds", {}).items() if r not in test_repos
        }
        q_rows = [
            q for q in _load_queries_file(questions) if str(q.get("repo", "")) not in test_repos
        ]
        qrels_map: dict[str, dict[str, int]] = {}
        if qrels.is_file():
            for line in qrels.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) >= 4:
                    qrels_map.setdefault(parts[0], {})[parts[2]] = int(parts[3])

        repo_graphs: dict[str, tuple[RetrievalIndex, FunctionGraphAdj]] = {}
        for rname in sorted({str(q["repo"]) for q in q_rows if q.get("qid") in qrels_map}):
            db_p = dbs_dir / rname / "repolens.db"
            if db_p.is_file():
                with SQLiteStore(db_p) as store:
                    g = store.load_graph(provider="native")
                idx, _ = RetrievalIndex.load_or_build(g, cache_dir=db_p.parent / "retrieval_cache")
                adj = FunctionGraphAdj.build(g, idx, edge_view="native")
                repo_graphs[rname] = (idx, adj)

        res = tune_system_on_trainval(
            system, repo_graphs, q_rows, qrels_map, folds_map=folds_map, out_path=out
        )
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

    @retrieve_app.command("select-dense")
    def cmd_retrieve_select_dense(
        manifest: Path = typer.Option(Path("corpus/manifest.yaml"), "--manifest"),
        repos_dir: Path = typer.Option(Path("corpus/repos"), "--repos-dir"),
        dbs_dir: Path = typer.Option(Path("bench/dbs"), "--dbs-dir"),
        out: Path = typer.Option(Path("results/phase3/dense_proxy_selection.json"), "--out"),
        allow_download: bool = typer.Option(False, "--allow-download"),
    ) -> None:
        """Run O7 proxy MRR selection strictly on eval_role=dev AND ml_split=train repos."""
        from repolens.config import IndexConfig
        from repolens.pipeline import index_codebase

        mdata = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
        dev_repos = sorted(
            str(e["name"])
            for e in mdata.get("repos", [])
            if str(e.get("eval_role")) == "dev"
            and str(e.get("ml_split", "train")) == "train"
            and (repos_dir / str(e["name"])).is_dir()
        )
        graphs: list[tuple[str, str, list[Any]]] = []
        for rname in dev_repos:
            db_p = dbs_dir / rname / "repolens.db"
            if not db_p.is_file():
                index_codebase(
                    IndexConfig(
                        target_path=repos_dir / rname,
                        out_dir=dbs_dir / rname,
                        providers=("native",),
                    )
                )
            with SQLiteStore(db_p) as store:
                g = store.load_graph(provider="native")
            idx, _ = RetrievalIndex.load_or_build(g, cache_dir=db_p.parent / "retrieval_cache")
            graphs.append((rname, g.snapshot.graph_hash, idx.docs))

        res = benchmark_dense_proxy(
            graphs, cache_dir=dbs_dir / ".dense_proxy_cache", allow_download=allow_download
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(res, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        typer.echo(json.dumps(res, indent=2, sort_keys=True))

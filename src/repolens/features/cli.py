"""Typer CLI subcommands for `repolens features ...` (Task B)."""

from __future__ import annotations

import json
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import typer
import yaml

from repolens.features.extractor import extract_query_candidate_features, write_feature_table
from repolens.features.schema import FEATURE_VERSION
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import DEFAULT_DENSE_MODEL, DenseIndex, detect_dense_availability
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG
from repolens.retrieve.systems import FunctionGraphAdj
from repolens.store import SQLiteStore
from repolens.store.views import load_graph_for_edge_view


def _load_queries(path: Path) -> list[dict[str, Any]]:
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


def register_features_commands(features_app: typer.Typer) -> None:
    """Attach `repolens features ...` subcommands."""

    @features_app.command("build")
    def cmd_features_build(
        db: Path = typer.Option(..., "--db", help="Path to repolens.db."),
        queries: Path = typer.Option(
            ..., "--queries", help="YAML/JSONL queries file or directory."
        ),
        edge_view: str = typer.Option("native", "--edge-view"),
        out: Path = typer.Option(..., "--out", help="Output CSV or Parquet feature matrix."),
        use_dense: bool = typer.Option(False, "--dense"),
        model: str = typer.Option(DEFAULT_DENSE_MODEL, "--model"),
        cache_dir: Path | None = typer.Option(None, "--cache-dir"),
        snapshot: str | None = typer.Option(None, "--snapshot"),
    ) -> None:
        """Extract all 41 frozen raw+normalised features per (query, candidate) without labels."""
        t0 = time.perf_counter()
        cdir = cache_dir if cache_dir is not None else (db.parent / "retrieval_cache")
        qrows = _load_queries(queries)

        with SQLiteStore(db) as store:
            graph = load_graph_for_edge_view(store, snapshot, edge_view=edge_view)

        idx, _ = RetrievalIndex.load_or_build(graph, cache_dir=cdir)
        adj = FunctionGraphAdj.build(graph, idx, edge_view=edge_view)

        didx = None
        if use_dense:
            ok, _ = detect_dense_availability()
            if ok:
                didx, _ = DenseIndex.load_or_build(
                    graph.snapshot.graph_hash,
                    idx.docs,
                    cache_dir=cdir,
                    model_id=model,
                    local_files_only=True,
                )

        node_map = {n.id: n for n in graph.nodes}
        metric_map = {m.node_id: m for m in graph.function_metrics}

        all_rows: list[dict[str, Any]] = []
        matched_q = 0
        for q in qrows:
            q_repo = q.get("repo")
            if q_repo and str(q_repo) != idx.repo_name:
                continue
            matched_q += 1
            all_rows.extend(
                extract_query_candidate_features(
                    graph,
                    idx,
                    adj,
                    query_id=str(q["qid"]),
                    query_text=str(q["text"]),
                    pool_config=DEFAULT_POOL_CONFIG,
                    dense_index=didx,
                    metric_by_node=metric_map,
                    node_by_id=node_map,
                )
            )

        manifest = write_feature_table(
            all_rows,
            out,
            snapshot_id=graph.snapshot.id,
            edge_view=edge_view,
            pool_hash=DEFAULT_POOL_CONFIG.config_hash(),
        )
        with SQLiteStore(db) as store, store.connection:
            store.connection.execute(
                """
                INSERT OR REPLACE INTO feature_runs (
                    run_id, snapshot_id, edge_view, feature_version,
                    query_count, row_count, output_path, manifest_hash, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uuid.uuid4().hex[:16],
                    graph.snapshot.id,
                    edge_view,
                    FEATURE_VERSION,
                    matched_q,
                    len(all_rows),
                    str(out),
                    manifest["output_sha256"],
                    datetime.now(tz=UTC).isoformat(),
                ),
            )

        manifest["wall_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        typer.echo(json.dumps(manifest, indent=2, sort_keys=True))

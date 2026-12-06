"""Deterministic read-only edge views (`degrade`, `shuffle`, and provider views) for Schema v3."""

from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens.graph.enums import EdgeKind
from repolens.graph.ir import EdgeRecord, GraphIR
from repolens.store.degrade import select_surviving_edge_ids
from repolens.store.sqlite_store import SQLiteStore

_VALID_VIEW_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def shuffle_edges_in_memory(edges: list[EdgeRecord], *, seed: int) -> list[EdgeRecord]:
    """Deterministically rewire non-CONTAINS edges per kind preserving per-node degrees.

    Every node retains its exact in-degree and out-degree for every ``EdgeKind``, and no new
    self-loops (``src == dst``) are created by edge swaps.
    """
    by_id: dict[str, EdgeRecord] = {e.id: e for e in edges}
    by_kind: dict[EdgeKind, list[EdgeRecord]] = {}
    for e in sorted(edges, key=lambda x: x.id):
        if e.kind == EdgeKind.CONTAINS or e.dst is None:
            continue
        by_kind.setdefault(e.kind, []).append(e)

    for kind, group in sorted(by_kind.items(), key=lambda kv: kv[0].value):
        if len(group) < 2:
            continue
        pairs: list[tuple[str, str]] = [(e.src, str(e.dst)) for e in group]
        if len({u for u, _ in pairs}) < 2 or len({v for _, v in pairs}) < 2:
            continue

        rng_seed = int.from_bytes(
            hashlib.sha256(f"shuffle:{seed}:{kind.value}:{len(group)}".encode()).digest()[:8],
            "big",
        )
        rng = random.Random(rng_seed)
        n = len(pairs)
        n_swaps = 5 * n
        for _ in range(n_swaps):
            i = rng.randrange(n)
            j = rng.randrange(n)
            if i == j:
                continue
            u1, v1 = pairs[i]
            u2, v2 = pairs[j]
            if u1 in (u2, v2) or v1 in (u2, v2):
                continue
            pairs[i] = (u1, v2)
            pairs[j] = (u2, v1)

        for e, (_u, new_dst) in zip(group, pairs, strict=True):
            if new_dst != e.dst:
                by_id[e.id] = replace(e, dst=new_dst, provenance=f"{e.provenance}+shuffled:{seed}")

    return [by_id[e.id] for e in sorted(edges, key=lambda x: x.id)]


def shuffle_snapshot_edges(
    db_path: Path,
    *,
    seed: int,
    out_view: str = "shuffled_edges",
    snapshot_id: str | None = None,
    out_json: Path | None = None,
) -> dict[str, Any]:
    """Create a deterministic degree-preserving shuffled edge VIEW without mutating `edges`."""
    if not _VALID_VIEW_RE.match(out_view):
        raise ValueError(f"Invalid SQL view name '{out_view}'")

    with SQLiteStore(db_path) as store:
        graph = store.load_graph(snapshot_id, provider="native")
        sid = graph.snapshot.id
        shuffled = shuffle_edges_in_memory(graph.edges, seed=seed)
        rewired_count = sum(
            1
            for orig, shuf in zip(sorted(graph.edges, key=lambda x: x.id), shuffled, strict=True)
            if orig.dst != shuf.dst
        )

        table_name = f"shuffled_{out_view}"
        now_iso = datetime.now(tz=UTC).isoformat()
        with store.connection:
            store.connection.execute(f"DROP VIEW IF EXISTS {out_view};")
            store.connection.execute(f"DROP TABLE IF EXISTS {table_name};")
            store.connection.execute(
                f"CREATE TABLE {table_name} (edge_id TEXT PRIMARY KEY, dst TEXT, provenance TEXT);"
            )
            store.connection.executemany(
                f"INSERT INTO {table_name} (edge_id, dst, provenance) VALUES (?, ?, ?);",
                [(e.id, e.dst, e.provenance) for e in shuffled],
            )
            store.connection.execute(
                f"""
                CREATE VIEW {out_view} AS
                SELECT
                    e.id, e.snapshot_id, e.src, s.dst AS dst, e.kind, e.status,
                    s.provenance AS provenance, e.call_site_file_id,
                    e.call_site_start_line, e.call_site_start_col,
                    e.call_site_end_line, e.call_site_end_col,
                    e.call_site_start_byte, e.call_site_end_byte,
                    e.target_name, e.candidates_json, e.ordinal,
                    e.method, e.reason, e.candidate_count, e.provider
                FROM edges e
                INNER JOIN {table_name} s ON e.id = s.edge_id
                WHERE e.snapshot_id = '{sid}';
                """
            )
            store.connection.execute(
                """
                INSERT OR REPLACE INTO edge_views (
                    snapshot_id, view_name, view_kind, params_json, edge_count, created_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    sid,
                    out_view,
                    "shuffled",
                    json.dumps({"seed": seed}, sort_keys=True),
                    len(shuffled),
                    now_iso,
                ),
            )

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "snapshot_id": sid,
            "view": out_view,
            "seed": seed,
            "total_edges": len(shuffled),
            "rewired_edges": rewired_count,
        }
        out_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "snapshot_id": sid,
        "view": out_view,
        "seed": seed,
        "total_edges": len(shuffled),
        "rewired_edges": rewired_count,
    }


def load_graph_for_edge_view(
    store: SQLiteStore,
    snapshot_id: str | None = None,
    *,
    edge_view: str = "native",
) -> GraphIR:
    """Load a GraphIR applying a deterministic composable edge view without mutating SQLite.

    Supported stage tokens (composable via ``|``):
    - Base provider (first stage): ``native``, ``naive_name``, ``pycg``, or ``view:<name>``.
    - ``degrade:<drop>:<seed>:<mode>`` (e.g. ``degrade:0.25:20260101:random``).
    - ``shuffled:<seed>`` (or ``shuffled`` using default seed ``20260101``).
    - ``kinds:<k1+k2+...>`` (keeps structural ``CONTAINS`` + listed semantic edge kinds).
    - ``exclude_kinds:<k1+k2+...>`` (drops listed non-``CONTAINS`` edge kinds).
    """
    raw_spec = edge_view.strip()
    if raw_spec in ("", "default"):
        return store.load_graph(snapshot_id, provider="native")

    stages = [s.strip() for s in raw_spec.split("|") if s.strip()]
    base_spec = stages[0]
    if base_spec in ("native", "naive_name", "pycg"):
        graph = store.load_graph(snapshot_id, provider=base_spec)
        rem_stages = stages[1:]
    elif base_spec.startswith("view:"):
        vname = base_spec.split(":", 1)[1]
        if not _VALID_VIEW_RE.match(vname):
            raise ValueError(f"Invalid SQL view name '{vname}'")
        base = store.load_graph(snapshot_id, provider=None)
        rows = store.connection.execute(
            f"SELECT * FROM {vname} WHERE snapshot_id = ? ORDER BY id ASC",
            (base.snapshot.id,),
        ).fetchall()
        graph = replace(base, edges=[store._row_to_edge(r) for r in rows])
        rem_stages = stages[1:]
    else:
        graph = store.load_graph(snapshot_id, provider="native")
        rem_stages = stages

    valid_kinds = {k.value for k in EdgeKind if k != EdgeKind.CONTAINS}
    for stage in rem_stages:
        if stage.startswith("degrade:"):
            parts = stage.split(":")
            if len(parts) not in (2, 3, 4):
                raise ValueError(f"Invalid degrade edge-view stage: '{stage}'")
            drop = float(parts[1])
            seed = int(parts[2]) if len(parts) >= 3 else 20260101
            mode = parts[3] if len(parts) == 4 else "random"
            keep_ids = select_surviving_edge_ids(graph.edges, drop=drop, seed=seed, mode=mode)
            graph = replace(graph, edges=[e for e in graph.edges if e.id in keep_ids])
        elif stage == "shuffled" or stage.startswith("shuffled:"):
            seed = int(stage.split(":", 1)[1]) if ":" in stage else 20260101
            graph = replace(graph, edges=shuffle_edges_in_memory(graph.edges, seed=seed))
        elif stage.startswith("kinds:"):
            raw_k = stage.split(":", 1)[1].strip()
            allowed = {k.strip().lower() for k in raw_k.replace(",", "+").split("+") if k.strip()}
            unknown = allowed - valid_kinds
            if unknown:
                raise ValueError(f"Unsupported edge kinds in '{stage}': {sorted(unknown)}")
            graph = replace(
                graph,
                edges=[
                    e for e in graph.edges if e.kind == EdgeKind.CONTAINS or e.kind.value in allowed
                ],
            )
        elif stage.startswith("exclude_kinds:"):
            raw_k = stage.split(":", 1)[1].strip()
            blocked = {k.strip().lower() for k in raw_k.replace(",", "+").split("+") if k.strip()}
            unknown = blocked - valid_kinds
            if unknown:
                raise ValueError(f"Unsupported edge kinds in '{stage}': {sorted(unknown)}")
            graph = replace(
                graph,
                edges=[
                    e
                    for e in graph.edges
                    if e.kind == EdgeKind.CONTAINS or e.kind.value not in blocked
                ],
            )
        else:
            raise ValueError(
                f"Unsupported edge_view stage '{stage}' in '{edge_view}'; expected "
                "native|naive_name|pycg|degrade:<drop>:<seed>:<mode>|"
                "shuffled:<seed>|kinds:<k1+k2>|exclude_kinds:<k1+k2>|view:<name>"
            )

    return graph

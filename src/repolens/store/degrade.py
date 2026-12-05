"""Read-only deterministic graph degradation utility for Phase 4 experiments (Task C5)."""

from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

from repolens.graph.enums import EdgeKind
from repolens.graph.ir import EdgeRecord
from repolens.store.sqlite_store import SQLiteStore

_VALID_VIEW_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def degrade_snapshot_edges(
    db_path: Path,
    *,
    drop: float,
    seed: int,
    mode: str = "random",
    out_view: str = "degraded_edges",
    snapshot_id: str | None = None,
    out_json: Path | None = None,
) -> dict[str, object]:
    """Create a deterministic read-only SQLite VIEW/table without mutating snapshot."""
    if not (0.0 <= drop <= 1.0):
        raise ValueError(f"drop must be in [0.0, 1.0], got {drop}")
    if mode not in ("random", "by_kind", "by_status"):
        raise ValueError(f"Invalid mode '{mode}'; expected random, by_kind, or by_status")
    if not _VALID_VIEW_RE.match(out_view):
        raise ValueError(f"Invalid SQL view name '{out_view}'")

    with SQLiteStore(db_path) as store:
        graph = store.load_graph(snapshot_id)
        sid = graph.snapshot.id
        edges = sorted(graph.edges, key=lambda e: e.id)

        surviving_ids = select_surviving_edge_ids(edges, drop=drop, seed=seed, mode=mode)

        # Materialize surviving edge IDs in a helper table and expose a VIEW over `edges`
        # so the source snapshot tables remain strictly unmodified.
        table_name = f"degraded_{out_view}"
        with store.connection:
            store.connection.execute(f"DROP VIEW IF EXISTS {out_view};")
            store.connection.execute(f"DROP TABLE IF EXISTS {table_name};")
            store.connection.execute(f"CREATE TABLE {table_name} (edge_id TEXT PRIMARY KEY);")
            store.connection.executemany(
                f"INSERT INTO {table_name} (edge_id) VALUES (?);",
                [(eid,) for eid in sorted(surviving_ids)],
            )
            store.connection.execute(
                f"""
                CREATE VIEW {out_view} AS
                SELECT e.* FROM edges e
                INNER JOIN {table_name} d ON e.id = d.edge_id
                WHERE e.snapshot_id = '{sid}';
                """
            )

    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "snapshot_id": sid,
            "mode": mode,
            "drop": drop,
            "seed": seed,
            "original_edges": len(edges),
            "surviving_edges": len(surviving_ids),
            "surviving_edge_ids": sorted(surviving_ids),
        }
        out_json.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    return {
        "snapshot_id": sid,
        "view": out_view,
        "mode": mode,
        "drop": drop,
        "seed": seed,
        "original_edges": len(edges),
        "surviving_edges": len(surviving_ids),
    }


def select_surviving_edge_ids(
    edges: list[EdgeRecord],
    *,
    drop: float,
    seed: int,
    mode: str,
) -> set[str]:
    """Deterministically select surviving edge IDs given drop fraction, seed, and mode."""
    # Always preserve structural CONTAINS edges so the tree hierarchy stays intact;
    # degrade semantic/call/import/reference/test/inheritance edges, or all non-CONTAINS.
    candidates = [e for e in edges if e.kind != EdgeKind.CONTAINS]
    fixed = {e.id for e in edges if e.kind == EdgeKind.CONTAINS}

    if drop <= 0.0 or not candidates:
        return {e.id for e in edges}
    if drop >= 1.0:
        return fixed

    def _keep_subset(group: list[EdgeRecord]) -> set[str]:
        n_keep = max(0, round(len(group) * (1.0 - drop)))
        rng = random.Random(
            int.from_bytes(
                hashlib.sha256(f"{seed}:{mode}:{len(group)}".encode()).digest()[:8], "big"
            )
        )
        ordered = sorted(group, key=lambda e: e.id)
        rng.shuffle(ordered)
        return {e.id for e in ordered[:n_keep]}

    surviving = set(fixed)
    if mode == "random":
        surviving |= _keep_subset(candidates)
    elif mode == "by_kind":
        by_kind: dict[str, list[EdgeRecord]] = {}
        for e in candidates:
            by_kind.setdefault(e.kind.value, []).append(e)
        for k in sorted(by_kind):
            surviving |= _keep_subset(by_kind[k])
    elif mode == "by_status":
        by_status: dict[str, list[EdgeRecord]] = {}
        for e in candidates:
            by_status.setdefault(e.status.value, []).append(e)
        for st in sorted(by_status):
            surviving |= _keep_subset(by_status[st])
    return surviving

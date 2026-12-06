"""Task A5 candidate pool generator with frozen pool configuration & SHA-256."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj


@dataclass(frozen=True, slots=True)
class PoolConfig:
    """Frozen candidate pool parameters for Task A5."""

    k_bm25f: int = 100
    k_exact: int = 100
    k_dense: int = 50
    max_candidates: int = 300
    k_hop: int = 2
    version: str = "1.0.0"

    def config_hash(self) -> str:
        payload = json.dumps(asdict(self), sort_keys=True).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:16]


DEFAULT_POOL_CONFIG = PoolConfig()


def save_pool_config(out_path: Path, config: PoolConfig = DEFAULT_POOL_CONFIG) -> str:
    """Persist pool_config.json with its SHA-256 lock hash and return the hash."""
    h = config.config_hash()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {**asdict(config), "pool_hash": h}
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return h


def build_candidate_pool(
    index: RetrievalIndex,
    adj: FunctionGraphAdj,
    query_text: str,
    *,
    config: PoolConfig = DEFAULT_POOL_CONFIG,
    dense_scores: dict[int, float] | None = None,
    pool_mode: str = "primary",
) -> list[int]:
    """Build deterministic candidate pool doc indices (`primary` A5 or `bm25only` top-100)."""
    if not index.docs:
        return []

    b2_raw, _ = index.score_b2_bm25f(query_text)
    b2_top = [
        idx
        for idx, _sc in sorted(
            b2_raw.items(),
            key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
        )[: config.k_bm25f]
    ]
    if pool_mode == "bm25only":
        return b2_top[: config.k_bm25f]

    b0_raw = index.score_b0_exact(query_text)
    b0_top = [
        idx
        for idx, _sc in sorted(
            b0_raw.items(),
            key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
        )[: config.k_exact]
    ]

    dense_top: list[int] = []
    if dense_scores:
        dense_top = [
            idx
            for idx, _sc in sorted(
                dense_scores.items(),
                key=lambda kv: (-round(kv[1], 12), index.docs[kv[0]].node_id),
            )[: config.k_dense]
        ]

    # Seed union sorted deterministically by merged best rank & node_id
    best_rank: dict[int, int] = {}
    for ranked in (b2_top, b0_top, dense_top):
        for rk, idx in enumerate(ranked):
            if idx not in best_rank or rk < best_rank[idx]:
                best_rank[idx] = rk

    ordered_seeds = sorted(
        best_rank.keys(),
        key=lambda idx: (best_rank[idx], index.docs[idx].node_id),
    )

    pool: list[int] = []
    seen: set[int] = set()
    for idx in ordered_seeds:
        if idx not in seen:
            seen.add(idx)
            pool.append(idx)
        if len(pool) >= config.max_candidates:
            return pool[: config.max_candidates]

    # Deterministic BFS k-hop graph expansion (k_hop <= 2) prioritizing top B2/B0 seeds
    frontier = list(ordered_seeds[:50])
    for _hop in range(max(0, config.k_hop)):
        if len(pool) >= config.max_candidates or not frontier:
            break
        next_frontier: list[int] = []
        cand_weights: dict[int, float] = {}
        for u in frontier:
            for v, w in adj.undir_adj[u]:
                if v not in seen:
                    cand_weights[v] = max(cand_weights.get(v, 0.0), w)
        for v, _w in sorted(
            cand_weights.items(),
            key=lambda kv: (-kv[1], index.docs[kv[0]].node_id),
        ):
            seen.add(v)
            pool.append(v)
            next_frontier.append(v)
            if len(pool) >= config.max_candidates:
                break
        frontier = next_frontier[:100]

    return pool

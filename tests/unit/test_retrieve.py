"""Unit tests for Task A retrieval tokenizer, universe, BM25/BM25F, B3/B4/B4a, pool, and cache."""

from __future__ import annotations

import json
from pathlib import Path

from repolens.config import IndexConfig
from repolens.pipeline import index_codebase
from repolens.retrieve import (
    DEFAULT_POOL_CONFIG,
    DenseIndex,
    FunctionGraphAdj,
    RetrievalIndex,
    build_candidate_pool,
    detect_dense_availability,
    get_tokenizer_hash,
    load_trec_run,
    porter_stem,
    run_system_query,
    split_code_identifier,
    tokenize_code_text,
    write_trec_run,
)
from repolens.store import SQLiteStore


def test_code_aware_tokenizer_and_stemmer() -> None:
    assert split_code_identifier("getHTTPResponseV2") == ["get", "http", "response", "v", "2"]
    assert split_code_identifier("parse_user-token") == ["parse", "user", "token"]
    assert porter_stem("connections") == porter_stem("connected")
    toks = tokenize_code_text("def handleAuthToken(self, user_id): return parseHTTP()")
    assert "self" not in toks
    assert "def" not in toks
    assert "return" not in toks
    assert "__exact_handleauthtoken" in toks
    assert len(get_tokenizer_hash()) == 16


def test_retrieval_systems_and_pool_determinism(tmp_path: Path) -> None:
    repo = Path("tests/fixtures/python").resolve()
    out = tmp_path / "idx"
    res = index_codebase(IndexConfig(target_path=repo, out_dir=out, providers=("native",)))
    cache_dir = out / "retrieval_cache"

    with SQLiteStore(res.db_path) as store:
        graph = store.load_graph(provider="native")

    idx1, hit1 = RetrievalIndex.load_or_build(graph, cache_dir=cache_dir)
    idx2, hit2 = RetrievalIndex.load_or_build(graph, cache_dir=cache_dir)
    assert hit1 is False
    assert hit2 is True
    assert len(idx1.docs) == len(idx2.docs)
    assert all("::" not in d.doc_id or "@" in d.doc_id for d in idx1.docs)
    assert all(d.node_id for d in idx1.docs)

    adj = FunctionGraphAdj.build(graph, idx1, edge_view="native")
    q_text = idx1.docs[0].name
    for sys_name in ("B0", "B1", "B2", "B3", "B4", "B4a"):
        hits_a, _ = run_system_query(sys_name, idx1, adj, "q1", q_text, top_k=20)
        hits_b, _ = run_system_query(sys_name, idx2, adj, "q1", q_text, top_k=20)
        assert [(h.doc_id, round(h.score, 9)) for h in hits_a] == [
            (h.doc_id, round(h.score, 9)) for h in hits_b
        ]
        # Verify strictly monotonic rank & tie-breaking order
        assert [h.rank for h in hits_a] == list(range(1, len(hits_a) + 1))

    # TREC round-trip
    trec_path = tmp_path / "run.trec"
    hits_b2, exp_meta = run_system_query("B2", idx1, adj, "q1", q_text, top_k=10, explain=True)
    assert hits_b2
    assert "field_explanations" in exp_meta
    write_trec_run(hits_b2, trec_path)
    loaded = load_trec_run(trec_path)
    assert [d for d, _ in loaded["q1"]] == [h.doc_id for h in hits_b2]

    # Candidate pool respects bounds and determinism
    p1 = build_candidate_pool(idx1, adj, q_text, config=DEFAULT_POOL_CONFIG)
    p2 = build_candidate_pool(idx1, adj, q_text, config=DEFAULT_POOL_CONFIG)
    assert p1 == p2
    assert 0 < len(p1) <= DEFAULT_POOL_CONFIG.max_candidates


def test_dense_optional_availability_check() -> None:
    ok, msg = detect_dense_availability()
    assert isinstance(ok, bool)
    assert isinstance(msg, str)
    # If optional [dense] is absent, calling load_or_build must fail clearly without crashing import
    if not ok:
        try:
            DenseIndex.load_or_build("abc", [])
            raise AssertionError("Expected RuntimeError when [dense] is unavailable")
        except RuntimeError as exc:
            assert "dense" in str(exc).lower()
    else:
        assert json.dumps({"ok": ok})

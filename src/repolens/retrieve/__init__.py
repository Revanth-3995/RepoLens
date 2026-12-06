"""RepoLens Phase 3 retrieval engine (`B0`–`B5`, candidate pool, tokenizer, TREC runs)."""

from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.dense import DenseIndex, benchmark_dense_proxy, detect_dense_availability
from repolens.retrieve.pool import DEFAULT_POOL_CONFIG, PoolConfig, build_candidate_pool
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.tokenizer import (
    get_tokenizer_hash,
    porter_stem,
    split_code_identifier,
    tokenize_code_text,
)
from repolens.retrieve.trec import RankedHit, load_trec_run, write_trec_run
from repolens.retrieve.universe import RetrievalDoc, build_retrieval_universe, make_external_doc_id

__all__ = [
    "DEFAULT_POOL_CONFIG",
    "DenseIndex",
    "FunctionGraphAdj",
    "PoolConfig",
    "RankedHit",
    "RetrievalDoc",
    "RetrievalIndex",
    "benchmark_dense_proxy",
    "build_candidate_pool",
    "build_retrieval_universe",
    "detect_dense_availability",
    "get_tokenizer_hash",
    "load_trec_run",
    "make_external_doc_id",
    "porter_stem",
    "run_system_query",
    "split_code_identifier",
    "tokenize_code_text",
    "write_trec_run",
]

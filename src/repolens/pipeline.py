"""End-to-end offline indexing pipeline (parallel parse, incremental cache, resolution, metrics)."""

from __future__ import annotations

import dataclasses
import os
import re
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from repolens.adapters.base import EdgeProvider, ExtractedFacts, SourceFile, SymbolFact
from repolens.adapters.c_cpp_adapter import _BaseCCppAdapter
from repolens.adapters.registry import AdapterRegistry
from repolens.config import IndexConfig
from repolens.graph.builder import build_graph
from repolens.graph.ir import GraphIR
from repolens.ingest import DiscoveredSource, discover_codebase
from repolens.metrics import (
    StageMemorySampler,
    StageTimer,
    build_run_report,
    compute_function_metrics_for_graph,
    write_run_report,
)
from repolens.resolve.base import ResolutionOptions
from repolens.resolve.registry import resolve_graph_in_memory
from repolens.store import SQLiteStore
from repolens.store.parse_cache import (
    ParseCache,
    compute_query_hash,
    make_parse_cache_key,
)

_TRUNCATED_RE = re.compile(r"^truncated[:\(](\d+)\)?$")
# Empirically tuned threshold (`eval/F1`): below 300 files Windows spawn cost > parse gain.
AUTO_PARALLEL_MIN_FILES = 300


@dataclass(slots=True)
class IndexRunResult:
    """Artifacts produced by one complete `index_codebase` run."""

    graph: GraphIR
    db_path: Path
    report_path: Path
    report: dict[str, Any]


def _worker_extract(
    task: tuple[SourceFile, frozenset[str]],
) -> tuple[str, ExtractedFacts | None]:
    """Top-level picklable worker function for ProcessPoolExecutor."""
    sf, macro_ignore = task
    reg = AdapterRegistry()
    adapter = reg.get(sf.language)
    if adapter is None:
        return (sf.file_id, None)
    if isinstance(adapter, _BaseCCppAdapter) and macro_ignore:
        return (sf.file_id, adapter.extract(sf, extra_macros=macro_ignore))
    return (sf.file_id, adapter.extract(sf))


def _resolve_job_count(jobs: int | str, parse_file_count: int) -> int:
    if isinstance(jobs, str):
        if jobs.strip().lower() == "auto":
            if parse_file_count < AUTO_PARALLEL_MIN_FILES:
                return 1
            return min(4, os.cpu_count() or 1)
        return max(1, int(jobs))
    return max(1, int(jobs))


def _apply_storage_toggles(facts: ExtractedFacts, config: IndexConfig) -> None:
    """Apply --store-docstrings and --store-signatures policy before graph build."""
    doc_mode = config.store_docstrings.strip().lower()
    trunc_limit: int | None = None
    if doc_mode == "none":
        trunc_limit = 0
    elif doc_mode != "full":
        m = _TRUNCATED_RE.match(doc_mode)
        if m:
            trunc_limit = int(m.group(1))
        else:
            raise ValueError(
                f"Invalid store_docstrings='{config.store_docstrings}'; "
                "expected full, truncated(N), or none."
            )

    if trunc_limit is None and config.store_signatures:
        return

    updated: list[SymbolFact] = []
    for sym in facts.symbols:
        new_doc = sym.docstring
        if trunc_limit is not None:
            if trunc_limit == 0:
                new_doc = None
            elif new_doc is not None and len(new_doc) > trunc_limit:
                new_doc = new_doc[:trunc_limit]
        new_sig = sym.signature if config.store_signatures else None
        if new_doc != sym.docstring or new_sig != sym.signature:
            updated.append(dataclasses.replace(sym, docstring=new_doc, signature=new_sig))
        else:
            updated.append(sym)
    facts.symbols = updated


def index_codebase(
    config: IndexConfig,
    *,
    registry: AdapterRegistry | None = None,
    edge_providers: Sequence[EdgeProvider] = (),
    startup_ms: float = 0.0,
) -> IndexRunResult:
    """Run deterministic offline indexing: ingest -> parse -> graph -> resolve -> metrics."""
    started_at = datetime.now(tz=UTC).isoformat()
    timer = StageTimer()
    mem_sampler = StageMemorySampler(interval_sec=0.05)
    mem_sampler.start()

    reg = registry or AdapterRegistry()
    tier_lookup = reg.tier_lookup()
    out_dir = config.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    db_path = out_dir / "repolens.db"
    report_path = out_dir / "run_report.json"

    cache_hits = 0
    cache_misses = 0

    try:
        with timer.stage("ingest"), mem_sampler.stage("ingest"):
            discovery = discover_codebase(config, tier_lookup=tier_lookup)

        facts_by_file_id: dict[str, ExtractedFacts] = {}
        raw_bytes_by_file_id: dict[str, bytes] = {}
        to_parse: list[DiscoveredSource] = []

        cache_db_path = (
            (config.cache_dir / "cache.db")
            if config.cache_dir is not None
            else (out_dir / "cache.db")
        )
        qhashes: dict[str, str] = {}
        cache_keys_for_miss: dict[str, str] = {}

        with timer.stage("parse"), mem_sampler.stage("parse"):
            cache_conn: ParseCache | None = (
                ParseCache(cache_db_path) if config.incremental else None
            )
            try:
                for src in discovery.sources:
                    raw_bytes_by_file_id[src.file_record.id] = src.raw_bytes
                    adapter = reg.get(src.file_record.language)
                    if adapter is None:
                        continue
                    if cache_conn is not None:
                        lang = src.file_record.language
                        if lang not in qhashes:
                            qhashes[lang] = compute_query_hash(lang)
                        cap = adapter.capabilities()
                        ckey = make_parse_cache_key(
                            repo_rel_path=src.file_record.repo_rel_path,
                            content_hash=src.file_record.content_hash,
                            extractor_name=cap.extractor_name,
                            extractor_version=cap.extractor_version,
                            query_hash=qhashes[lang],
                            options_key=repr(sorted(config.macro_ignore)) if lang in ("c", "cpp") else "",
                        )
                        cached = cache_conn.get(ckey)
                        if cached is not None:
                            cache_hits += 1
                            _apply_storage_toggles(cached, config)
                            facts_by_file_id[src.file_record.id] = cached
                            continue
                        cache_misses += 1
                        cache_keys_for_miss[src.file_record.id] = ckey
                    else:
                        cache_misses += 1
                    to_parse.append(src)

                n_jobs = _resolve_job_count(config.jobs, len(to_parse))
                newly_parsed: list[tuple[str, str, str, str, str, str, ExtractedFacts]] = []

                if n_jobs > 1 and len(to_parse) > 1:
                    worker_tasks = [
                        (
                            SourceFile(
                                file_id=src.file_record.id,
                                repo_rel_path=src.file_record.repo_rel_path,
                                language=src.file_record.language,
                                content=src.content,
                                raw_bytes=src.raw_bytes,
                                encoding=src.file_record.encoding,
                                is_test=src.file_record.is_test,
                            ),
                            config.macro_ignore,
                        )
                        for src in to_parse
                    ]
                    src_by_fid = {s.file_record.id: s for s in to_parse}
                    with ProcessPoolExecutor(max_workers=n_jobs) as pool:
                        for fid, facts in pool.map(_worker_extract, worker_tasks, chunksize=8):
                            if facts is None:
                                continue
                            if cache_conn is not None and fid in cache_keys_for_miss:
                                srec = src_by_fid[fid].file_record
                                newly_parsed.append(
                                    (
                                        cache_keys_for_miss[fid],
                                        srec.repo_rel_path,
                                        srec.content_hash,
                                        srec.language,
                                        facts.extractor_name,
                                        facts.extractor_version,
                                        facts,
                                    )
                                )
                            _apply_storage_toggles(facts, config)
                            facts_by_file_id[fid] = facts
                else:
                    for src in to_parse:
                        adapter = reg.get(src.file_record.language)
                        if adapter is None:
                            continue
                        sf = SourceFile(
                            file_id=src.file_record.id,
                            repo_rel_path=src.file_record.repo_rel_path,
                            language=src.file_record.language,
                            content=src.content,
                            raw_bytes=src.raw_bytes,
                            encoding=src.file_record.encoding,
                            is_test=src.file_record.is_test,
                        )
                        if isinstance(adapter, _BaseCCppAdapter) and config.macro_ignore:
                            facts = adapter.extract(sf, extra_macros=config.macro_ignore)
                        else:
                            facts = adapter.extract(sf)
                        fid = src.file_record.id
                        if cache_conn is not None and fid in cache_keys_for_miss:
                            srec = src.file_record
                            newly_parsed.append(
                                (
                                    cache_keys_for_miss[fid],
                                    srec.repo_rel_path,
                                    srec.content_hash,
                                    srec.language,
                                    facts.extractor_name,
                                    facts.extractor_version,
                                    facts,
                                )
                            )
                        _apply_storage_toggles(facts, config)
                        facts_by_file_id[fid] = facts

                if cache_conn is not None and newly_parsed:
                    cache_conn.put_many(newly_parsed)
            finally:
                if cache_conn is not None:
                    cache_conn.close()

        with timer.stage("graph_build"), mem_sampler.stage("graph_build"):
            graph = build_graph(discovery, facts_by_file_id, edge_providers=edge_providers)

        if config.providers:
            with timer.stage("resolve"), mem_sampler.stage("resolve"):
                res_opts = ResolutionOptions(
                    fallback_name_match=config.fallback_name_match,
                    compile_commands=config.compile_commands,
                    emit_extras=True,
                )
                graph, _ = resolve_graph_in_memory(
                    graph,
                    provider_names=config.providers,
                    options=res_opts,
                )

        with timer.stage("metrics"), mem_sampler.stage("metrics"):
            graph.function_metrics = compute_function_metrics_for_graph(
                graph, sources_by_file_id=raw_bytes_by_file_id
            )

        with (
            timer.stage("store_write"),
            mem_sampler.stage("store_write"),
            SQLiteStore(db_path) as store,
        ):
            store.save_graph(graph)
            store.connection.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    finally:
        mem_sampler.stop()

    timings_ms = timer.timings_ms()
    report = build_run_report(
        graph=graph,
        timings_ms=timings_ms,
        db_path=db_path,
        seed=config.random_seed,
        started_at=started_at,
        startup_ms=startup_ms,
        store_docstrings=config.store_docstrings,
        store_signatures=config.store_signatures,
        jobs=config.jobs,
        incremental=config.incremental,
        cache_hits=cache_hits,
        cache_misses=cache_misses,
        providers=config.providers,
        stage_peak_rss_bytes=mem_sampler.stage_peaks(),
    )
    with SQLiteStore(db_path) as store:
        store.save_run_report(report)
        store.connection.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    report["db_size_bytes"] = db_path.stat().st_size if db_path.exists() else 0
    write_run_report(report, report_path)

    return IndexRunResult(
        graph=graph,
        db_path=db_path,
        report_path=report_path,
        report=report,
    )

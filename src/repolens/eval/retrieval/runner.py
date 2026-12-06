"""Task D retrieval evaluation runner & 1000-query latency benchmark."""

from __future__ import annotations

import hashlib
import json
import statistics
import time
from pathlib import Path
from typing import Any

import yaml

from repolens.eval.retrieval.metrics import (
    cluster_bootstrap_ci,
    evaluate_query_metrics,
    holm_adjust,
    paired_wilcoxon,
)
from repolens.eval.tools.common import collect_repolens_file_list, find_binary, measure_subprocess
from repolens.eval.tools.ctags_wrapper import detect_ctags, run_ctags_symbols
from repolens.qa.splits import guard_test_split
from repolens.retrieve.bm25 import RetrievalIndex
from repolens.retrieve.systems import FunctionGraphAdj, run_system_query
from repolens.retrieve.trec import load_trec_run
from repolens.store import SQLiteStore

GENERIC_BENCH_TERMS: tuple[str, ...] = (
    "parse",
    "init",
    "config",
    "handle",
    "error",
    "read",
    "write",
    "build",
    "check",
    "format",
    "validate",
    "resolve",
    "encode",
    "decode",
    "create",
    "delete",
    "update",
    "merge",
    "filter",
    "search",
    "render",
    "close",
    "open",
    "load",
    "save",
    "flush",
    "reset",
    "clone",
    "match",
    "split",
    "join",
    "sort",
    "hash",
    "verify",
    "dispatch",
    "route",
    "stream",
    "buffer",
    "timeout",
    "retry",
)


def _load_questions_meta(path: Path) -> dict[str, dict[str, Any]]:
    files = sorted(path.glob("*.yaml")) if path.is_dir() else [path]
    out: dict[str, dict[str, Any]] = {}
    for fp in files:
        if not fp.is_file():
            continue
        data = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
        r_def = str(data.get("repo", fp.stem)) if isinstance(data, dict) else fp.stem
        lang_def = str(data.get("language", "")) if isinstance(data, dict) else ""
        for q in data.get("questions", []) if isinstance(data, dict) else data:
            item = dict(q)
            item.setdefault("repo", r_def)
            item.setdefault("language", lang_def)
            out[str(item["qid"])] = item
    return out


def _load_qrels(path: Path) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if len(parts) >= 4:
            out.setdefault(parts[0], {})[parts[2]] = int(parts[3])
    return out


def run_eval_retrieval(
    *,
    runs: dict[str, Path],
    qrels_path: Path,
    questions_path: Path,
    splits_path: Path = Path("bench/splits.json"),
    setting: str = "end_to_end",
    out_path: Path | None = None,
    seed: int = 20260101,
    n_resamples: int = 10000,
    final: bool = False,
) -> dict[str, Any]:
    """Evaluate one or more TREC run files against human qrels cleanly with CIs & significance."""
    qmeta = _load_questions_meta(questions_path)
    qrels = _load_qrels(qrels_path)
    eval_qids = sorted(q for q in qmeta if q in qrels and any(r > 0 for r in qrels[q].values()))

    repos_touched = sorted({str(qmeta[q]["repo"]) for q in eval_qids})
    guard_test_split(repos_touched, splits_path=splits_path, final=final, caller="eval retrieval")

    sys_results: dict[str, Any] = {}
    per_sys_ndcg: dict[str, list[float]] = {}

    for sys_name, run_p in sorted(runs.items()):
        trec = load_trec_run(run_p)
        per_query: dict[str, dict[str, float]] = {}
        metric_clusters: dict[str, list[tuple[str, float]]] = {}
        by_lang: dict[str, list[tuple[str, float]]] = {}
        by_cat: dict[str, list[tuple[str, float]]] = {}

        ndcg_vec: list[float] = []
        for qid in eval_qids:
            repo = str(qmeta[qid]["repo"])
            lang = str(qmeta[qid].get("language", ""))
            cat = str(qmeta[qid].get("category", "uncategorized"))
            ranked = [d for d, _ in trec.get(qid, [])]
            qm = evaluate_query_metrics(ranked, qrels[qid], setting=setting)
            per_query[qid] = qm
            ndcg_vec.append(qm["ndcg_10"])
            for mname, val in qm.items():
                metric_clusters.setdefault(mname, []).append((repo, val))
            if lang:
                by_lang.setdefault(lang, []).append((repo, qm["ndcg_10"]))
            by_cat.setdefault(cat, []).append((repo, qm["ndcg_10"]))

        per_sys_ndcg[sys_name] = ndcg_vec
        sys_results[sys_name] = {
            "setting": setting,
            "queries_evaluated": len(eval_qids),
            "metrics": {
                m: cluster_bootstrap_ci(vals, n_resamples=n_resamples, seed=seed)
                for m, vals in sorted(metric_clusters.items())
            },
            "ndcg10_by_language": {
                lg: cluster_bootstrap_ci(vals, n_resamples=min(2000, n_resamples), seed=seed)
                for lg, vals in sorted(by_lang.items())
            },
            "ndcg10_by_category": {
                ct: cluster_bootstrap_ci(vals, n_resamples=min(2000, n_resamples), seed=seed)
                for ct, vals in sorted(by_cat.items())
            },
        }

    # Pairwise significance tests against B2 (if present) + Holm correction
    pairwise: list[dict[str, Any]] = []
    if "B2" in per_sys_ndcg and len(eval_qids) > 0:
        b2_vec = per_sys_ndcg["B2"]
        raw_pvals: list[float] = []
        comp_names: list[str] = []
        for sys_name in sorted(per_sys_ndcg.keys()):
            if sys_name == "B2":
                continue
            pv = paired_wilcoxon(per_sys_ndcg[sys_name], b2_vec)
            raw_pvals.append(pv)
            comp_names.append(sys_name)
        adj_pvals = holm_adjust(raw_pvals)
        for sys_name, rp, ap in zip(comp_names, raw_pvals, adj_pvals, strict=True):
            diff = sum(x - y for x, y in zip(per_sys_ndcg[sys_name], b2_vec, strict=True)) / len(
                eval_qids
            )
            pairwise.append(
                {
                    "system": sys_name,
                    "baseline": "B2",
                    "delta_ndcg10": round(diff, 6),
                    "p_wilcoxon": round(rp, 6),
                    "p_holm": round(ap, 6),
                }
            )

    report = {
        "setting": setting,
        "queries_evaluated": len(eval_qids),
        "repos_evaluated": len(repos_touched),
        "systems": sys_results,
        "pairwise_vs_B2": pairwise,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def benchmark_retrieval_efficiency(
    *,
    bench_repos_path: Path = Path("bench/benchmark_repos.json"),
    dbs_dir: Path = Path("bench/dbs"),
    repos_dir: Path = Path("corpus/repos"),
    splits_path: Path = Path("bench/splits.json"),
    n_queries: int = 1000,
    out_path: Path = Path("results/phase3/raw/eval_retrieval_efficiency.json"),
    seed: int = 20260301,
    final: bool = False,
) -> dict[str, Any]:
    """Measure 1000-query latency percentiles across B0, B1, B2, B3, B4, B4a (+ rg/ctags speed)."""
    bdata = json.loads(bench_repos_path.read_text(encoding="utf-8"))
    splits = json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    test_set = set(splits.get("test", []))

    repos = [dict(r) for r in bdata["selected"]]
    if not final:
        repos = [r for r in repos if r["name"] not in test_set]
    else:
        guard_test_split(
            [r["name"] for r in repos],
            splits_path=splits_path,
            final=True,
            caller="eval retrieval-efficiency",
        )

    per_repo: list[dict[str, Any]] = []
    agg_latencies: dict[str, list[float]] = {
        s: [] for s in ("B0", "B1", "B2", "B3", "B4", "B4a", "ripgrep_cli")
    }
    rg_bin = find_binary("rg")
    rg_avail = rg_bin is not None
    ctags_avail = detect_ctags().available

    queries_per_repo = max(10, n_queries // max(1, len(repos)))

    for r in repos:
        rname = str(r["name"])
        db_p = dbs_dir / rname / "repolens.db"
        if not db_p.is_file():
            continue
        with SQLiteStore(db_p) as store:
            g = store.load_graph(provider="native")
        t_idx0 = time.perf_counter()
        idx, hit = RetrievalIndex.load_or_build(g, cache_dir=db_p.parent / "retrieval_cache")
        idx_ms = (time.perf_counter() - t_idx0) * 1000.0
        adj = FunctionGraphAdj.build(g, idx, edge_view="native")

        # Deterministic generic probes (never inspect test source content)
        off = int(hashlib.sha256(rname.encode()).hexdigest()[:4], 16)
        n_terms = len(GENERIC_BENCH_TERMS)
        probes = [
            f"{GENERIC_BENCH_TERMS[(i * 7 + off) % n_terms]} "
            f"{GENERIC_BENCH_TERMS[(i * 13 + 3) % n_terms]}"
            for i in range(queries_per_repo)
        ]
        sys_lats: dict[str, dict[str, float]] = {}
        for sname in ("B0", "B1", "B2", "B3", "B4", "B4a"):
            lats: list[float] = []
            for qi, qtxt in enumerate(probes):
                tq0 = time.perf_counter()
                run_system_query(sname, idx, adj, f"bench_{rname}_{qi}", qtxt, top_k=20)
                lats.append((time.perf_counter() - tq0) * 1000.0)
            lats.sort()
            agg_latencies[sname].extend(lats)
            sys_lats[sname] = {
                "p50_ms": round(statistics.median(lats), 3),
                "p95_ms": round(lats[int(0.95 * (len(lats) - 1))], 3),
                "p99_ms": round(lats[int(0.99 * (len(lats) - 1))], 3),
            }

        # Single-probe subprocess comparison against ripgrep CLI (3 repeats median)
        rg_ms: float | None = None
        ctags_ms: float | None = None
        rdir = repos_dir / rname
        if rdir.is_dir():
            if rg_bin is not None:
                t_rg = time.perf_counter()
                measure_subprocess(
                    [rg_bin, "-n", "--no-heading", GENERIC_BENCH_TERMS[0], str(rdir)],
                    timeout_sec=30.0,
                )
                rg_ms = round((time.perf_counter() - t_rg) * 1000.0, 2)
                agg_latencies["ripgrep_cli"].append(rg_ms)
            if ctags_avail:
                flist = collect_repolens_file_list(rdir)
                _syms, c_stat, _av = run_ctags_symbols(rdir, flist)
                if c_stat:
                    ctags_ms = round(c_stat.wall_ms, 2)

        cpath = idx.cache_file_path(db_p.parent / "retrieval_cache")
        per_repo.append(
            {
                "repo": rname,
                "language": r["language"],
                "doc_count": len(idx.docs),
                "bm25_cache_hit": hit,
                "bm25_load_or_build_ms": round(idx_ms, 2),
                "bm25_cache_bytes": cpath.stat().st_size if cpath.is_file() else 0,
                "latencies_ms": sys_lats,
                "ripgrep_single_query_ms": rg_ms,
                "ctags_full_scan_ms": ctags_ms,
                "ctags_available": ctags_avail,
                "ripgrep_available": rg_avail,
            }
        )

    summary_lat: dict[str, dict[str, Any]] = {}
    for sname, vals in sorted(agg_latencies.items()):
        if not vals:
            continue
        sv = sorted(vals)
        summary_lat[sname] = {
            "queries_measured": len(sv),
            "p50_ms": round(statistics.median(sv), 3),
            "p95_ms": round(sv[int(0.95 * (len(sv) - 1))], 3),
            "p99_ms": round(sv[int(0.99 * (len(sv) - 1))], 3),
        }

    out = {
        "seed": seed,
        "final": final,
        "repos_measured": len(per_repo),
        "summary_latencies_ms": summary_lat,
        "per_repo": per_repo,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out

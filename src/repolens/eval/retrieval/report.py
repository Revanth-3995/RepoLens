"""Task G: Regenerate Phase 3 tables (R1-R7 CSV+TeX), figures, MANIFEST.json, FINDINGS.md."""

from __future__ import annotations

import hashlib
import json
import statistics
from pathlib import Path
from typing import Any

from repolens.eval.report import _COLORS, _save_fig, _write_table


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text(encoding="utf-8")))


def generate_phase3_report(
    *,
    results_dir: Path = Path("results/phase3"),
    bench_repos_path: Path = Path("bench/benchmark_repos.json"),
    splits_path: Path = Path("bench/splits.json"),
    weak_summary_path: Path = Path("bench/weak/summary.json"),
) -> dict[str, Any]:
    """Generate R1-R7 tables (CSV+TeX), plots (PNG+PDF), MANIFEST.json, and FINDINGS.md."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    raw_dir = results_dir / "raw"
    tables_dir = results_dir / "tables"
    figures_dir = results_dir / "figures"

    bdata = _read_json(bench_repos_path)
    splits = _read_json(splits_path)
    eff = _read_json(raw_dir / "eval_retrieval_efficiency.json")
    ret_e2e = _read_json(raw_dir / "eval_retrieval_end_to_end.json")
    dense_sel = _read_json(results_dir / "dense_proxy_selection.json")
    weak_sum = _read_json(weak_summary_path)
    feat_sum = _read_json(raw_dir / "feature_views_summary.json")
    swe_audit = _read_json(Path("bench/secondary/swebench_audit.json"))

    generated: list[Path] = []
    test_set = set(splits.get("test", []))

    # R1: Benchmark corpus & split summary
    by_lang: dict[str, dict[str, int]] = {}
    for r in bdata.get("selected", []):
        lg = str(r["language"])
        b = by_lang.setdefault(
            lg, {"total": 0, "trainval": 0, "test": 0, "loc_code": 0, "funcs": 0}
        )
        b["total"] += 1
        if r["name"] in test_set:
            b["test"] += 1
        else:
            b["trainval"] += 1
        b["loc_code"] += int(r.get("loc_code", 0))
        b["funcs"] += int(r.get("func_count", 0))

    r1_rows = [
        [lg, v["total"], v["trainval"], v["test"], v["loc_code"], v["funcs"]]
        for lg, v in sorted(by_lang.items())
    ]
    generated.extend(
        _write_table(
            tables_dir,
            "R1_benchmark_corpus",
            ["Language", "SelectedRepos", "TrainVal", "Test", "CodeLOC", "Functions"],
            r1_rows or [["no_data", 0, 0, 0, 0, 0]],
            "Phase 3 30-Repository Stratified Benchmark Splits and Universe Size",
        )
    )

    # R2: Retrieval main table
    r2_rows: list[list[Any]] = []
    pairwise_map = {p["system"]: p for p in ret_e2e.get("pairwise_vs_B2", [])}
    for sname, sdata in sorted(ret_e2e.get("systems", {}).items()):
        m = sdata.get("metrics", {})
        nd = m.get("ndcg_10", {})
        ci_s = (
            f"{nd.get('mean', 0.0):.3f} [{nd.get('ci_low', 0.0):.3f}, {nd.get('ci_high', 0.0):.3f}]"
            if nd
            else "-"
        )
        pw = pairwise_map.get(sname, {})
        r2_rows.append(
            [
                sname,
                sdata.get("queries_evaluated", 0),
                ci_s,
                round(float(m.get("mrr_rel1", {}).get("mean", 0.0)), 4),
                round(float(m.get("mrr_rel2", {}).get("mean", 0.0)), 4),
                round(float(m.get("recall_10", {}).get("mean", 0.0)), 4),
                round(float(m.get("recall_20", {}).get("mean", 0.0)), 4),
                round(float(m.get("precision_5", {}).get("mean", 0.0)), 4),
                pw.get("p_holm", "-"),
            ]
        )
    generated.extend(
        _write_table(
            tables_dir,
            "R2_retrieval_main",
            [
                "System",
                "Queries",
                "NDCG@10 [95% CI]",
                "MRR(>=1)",
                "MRR(==2)",
                "R@10",
                "R@20",
                "P@5",
                "p_Holm",
            ],
            r2_rows or [["pending_human_qrels", 0, "pending", "-", "-", "-", "-", "-", "-"]],
            "End-to-End Retrieval Accuracy Across Baselines (95% Cluster-Bootstrap CIs)",
        )
    )

    # R3 & R4: Per-language and per-category NDCG@10
    r3_rows: list[list[Any]] = []
    r4_rows: list[list[Any]] = []
    for sname, sdata in sorted(ret_e2e.get("systems", {}).items()):
        for lg, vals in sorted(sdata.get("ndcg10_by_language", {}).items()):
            r3_rows.append([sname, lg, vals["n"], round(float(vals["mean"]), 4)])
        for cat, vals in sorted(sdata.get("ndcg10_by_category", {}).items()):
            r4_rows.append([sname, cat, vals["n"], round(float(vals["mean"]), 4)])
    generated.extend(
        _write_table(
            tables_dir,
            "R3_retrieval_by_language",
            ["System", "Language", "Queries", "NDCG@10"],
            r3_rows or [["pending_human_qrels", "-", 0, "pending"]],
            "Per-Language End-to-End NDCG@10 Breakdown",
        )
    )
    generated.extend(
        _write_table(
            tables_dir,
            "R4_retrieval_by_category",
            ["System", "Category", "Queries", "NDCG@10"],
            r4_rows or [["pending_human_qrels", "-", 0, "pending"]],
            "Per-Question-Category End-to-End NDCG@10 Breakdown",
        )
    )

    # R5: Retrieval latency, index build time, and break-even vs ripgrep
    p2_eff = _read_json(Path("results/phase2/raw/eval_efficiency_final.json"))
    p2_by_repo = {
        str(r["repo"]): float(r.get("warm_median_wall_ms", 0.0)) for r in p2_eff.get("per_repo", [])
    }
    trainval_repos = [str(r["repo"]) for r in eff.get("per_repo", [])]
    idx_builds = [
        p2_by_repo.get(rn, 0.0) + float(r.get("bm25_load_or_build_ms", 0.0))
        for rn, r in zip(trainval_repos, eff.get("per_repo", []), strict=True)
        if p2_by_repo.get(rn, 0.0) > 0.0
    ]
    med_index_ms = round(statistics.median(idx_builds), 1) if idx_builds else 0.0
    rg_p50 = float(eff.get("summary_latencies_ms", {}).get("ripgrep_cli", {}).get("p50_ms", 0.0))

    r5_rows: list[list[Any]] = []
    for sname, st in sorted(eff.get("summary_latencies_ms", {}).items()):
        p50 = float(st["p50_ms"])
        if sname == "ripgrep_cli":
            r5_rows.append(
                [
                    sname,
                    "22 TRAINVAL",
                    st["queries_measured"],
                    0.0,
                    p50,
                    st["p95_ms"],
                    st["p99_ms"],
                    "-",
                ]
            )
        else:
            gain = rg_p50 - p50
            be = int(-(-med_index_ms // gain)) if (med_index_ms > 0.0 and gain > 0.0) else "-"
            r5_rows.append(
                [
                    sname,
                    "22 TRAINVAL",
                    st["queries_measured"],
                    med_index_ms,
                    p50,
                    st["p95_ms"],
                    st["p99_ms"],
                    be,
                ]
            )
    generated.extend(
        _write_table(
            tables_dir,
            "R5_retrieval_efficiency",
            [
                "System",
                "RepoSubset",
                "Measurements",
                "MedIndexMs",
                "P50_ms",
                "P95_ms",
                "P99_ms",
                "BreakEvenQueriesVsRg",
            ],
            r5_rows or [["no_data", "-", 0, 0.0, 0.0, 0.0, 0.0, "-"]],
            "Retrieval Query Latency, Index Build Time, and Break-Even Queries vs Ripgrep",
        )
    )

    # R6: O7 Dense proxy model selection
    chosen_id = (dense_sel.get("chosen") or {}).get("model_id", "")
    r6_rows = [
        [
            c.get("model_id", ""),
            c.get("params", ""),
            c.get("licence", ""),
            c.get("mrr10", c.get("error", "uninstalled")),
            c.get("docs_per_sec", "-"),
            c.get("model_id") == chosen_id,
        ]
        for c in dense_sel.get("candidates", [])
    ]
    generated.extend(
        _write_table(
            tables_dir,
            "R6_dense_proxy_selection",
            ["Model", "Params", "Licence", "ProxyMRR10", "DocsPerSec", "Chosen"],
            r6_rows or [["optional_dense_unavailable", "-", "-", "N/A", "-", False]],
            "Offline Dense Embedding Proxy Selection on Dev Repositories (O7)",
        )
    )

    # R7: Weak supervision summary
    r7_rows: list[list[Any]] = []
    for k, v in sorted(weak_sum.get("by_kind", {}).items()):
        r7_rows.append(["by_kind", k, v])
    for sp, v in sorted(weak_sum.get("by_split", {}).items()):
        r7_rows.append(["by_split", sp, v])
    generated.extend(
        _write_table(
            tables_dir,
            "R7_weak_supervision",
            ["Group", "Key", "PairsCount"],
            r7_rows or [["no_data", "-", 0]],
            "Weakly Supervised Training Pairs Extracted Strictly From Non-Test Splits",
        )
    )

    # Figures (F_R1: Benchmark split breakdown, F_R2: Query Latency comparison)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    if by_lang:
        langs = sorted(by_lang.keys())
        tv = [by_lang[lg]["trainval"] for lg in langs]
        te = [by_lang[lg]["test"] for lg in langs]
        ax.bar(langs, tv, label="TRAINVAL (5-fold CV)", color=_COLORS[0])
        ax.bar(langs, te, bottom=tv, label="Frozen TEST (heldout)", color=_COLORS[4])
        ax.legend(fontsize=8)
    ax.set_ylabel("Repositories")
    ax.set_title("Phase 3 30-Repo Benchmark Split Allocation by Language")
    generated.extend(_save_fig(fig, figures_dir, "F_R1_split_allocation"))
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    lat_map = eff.get("summary_latencies_ms", {})
    if lat_map:
        snames = [s for s in ("B0", "B1", "B2", "B3", "B4", "B4a", "ripgrep_cli") if s in lat_map]
        p50s = [float(lat_map[s]["p50_ms"]) for s in snames]
        p95s = [float(lat_map[s]["p95_ms"]) for s in snames]
        x = list(range(len(snames)))
        w = 0.35
        ax.bar([i - w / 2 for i in x], p50s, width=w, label="P50 (ms)", color=_COLORS[0])
        ax.bar([i + w / 2 for i in x], p95s, width=w, label="P95 (ms)", color=_COLORS[1])
        ax.set_xticks(x)
        ax.set_xticklabels(snames, rotation=15)
        ax.set_yscale("log")
        ax.legend(fontsize=8)
    ax.set_ylabel("Query Latency ms (log scale)")
    ax.set_title("Retrieval Latency (P50 / P95) Across RepoLens Baselines & Ripgrep")
    ax.grid(True, axis="y", alpha=0.3)
    generated.extend(_save_fig(fig, figures_dir, "F_R2_latency_percentiles"))
    plt.close(fig)

    # MANIFEST & FINDINGS
    manifest_entries = {
        p.as_posix(): {
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in sorted(generated)
    }
    manifest_path = results_dir / "MANIFEST.json"
    manifest_path.write_text(
        json.dumps({"phase": 3, "artifacts": manifest_entries}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    findings = [
        "# RepoLens Phase 3 Findings (RQ-B Groundwork)",
        "",
        "Generated strictly from Phase 3 artifacts via `repolens eval report --phase 3`.",
        "",
        "## Benchmark & Split Hygiene (O1–O2)",
        f"- Selected benchmark repos: {bdata.get('selected_count', 0)} across 7 languages",
        f"- Frozen TEST repos (heldout): {len(test_set)} -> {', '.join(sorted(test_set))}",
        (
            f"- TRAINVAL folds (5-fold): {len(splits.get('trainval', []))} repos; "
            f"Weak-only: {len(splits.get('weak_only', []))} repos"
        ),
        "",
        "## Retrieval Efficiency (R5)",
        f"- Repositories benchmarked: {eff.get('repos_measured', 0)}",
        *[
            (
                f"- `{sn}`: P50={v['p50_ms']}ms, P95={v['p95_ms']}ms, "
                f"P99={v['p99_ms']}ms (n={v['queries_measured']})"
            )
            for sn, v in sorted(eff.get("summary_latencies_ms", {}).items())
        ],
        "",
        "## Human-Annotated Qrels Status",
        (
            f"- Evaluated human queries in `eval_retrieval_end_to_end.json`: "
            f"{ret_e2e.get('queries_evaluated', 'pending human annotation')}"
        ),
        "",
        "## Weak Supervision (P1)",
        f"- Total extracted weak pairs (strictly non-test): {weak_sum.get('total_weak_pairs', 0)}",
        "",
        "## Frozen 41-Feature Extraction Across Edge Views (Task B)",
        *(
            [
                (
                    f"- Extracted {len(feat_sum['runs'])} view runs "
                    f"({sum(r['rows'] for r in feat_sum['runs'])} rows), median="
                    f"{round(statistics.median(r['ms_per_query'] for r in feat_sum['runs']), 2)}"
                    " ms/query"
                )
            ]
            if feat_sum.get("runs")
            else ["- No multi-view feature summary present."]
        ),
        "",
        "## SWE-bench Verified Audit (Task F / P2)",
        *(
            [
                (
                    f"- Total Verified instances: {swe_audit.get('total_swebench_verified', 0)}; "
                    f"<=100 KLOC repos: {swe_audit.get('qualified_repos_count', 0)}, "
                    f"instances: {swe_audit.get('qualified_instances_count', 0)}; "
                    f"meets_p2_threshold={swe_audit.get('meets_p2_threshold', False)}"
                )
            ]
            if swe_audit
            else ["- No SWE-bench audit present."]
        ),
        "",
    ]
    findings_path = results_dir / "FINDINGS.md"
    findings_path.write_text("\n".join(findings), encoding="utf-8")

    return {
        "phase": 3,
        "artifacts_count": len(generated),
        "manifest_path": str(manifest_path),
        "findings_path": str(findings_path),
    }

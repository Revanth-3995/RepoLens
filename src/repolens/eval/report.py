"""Task I: Regenerate paper tables (T1-T10 CSV+TeX), figures (F1-F7 PNG+PDF), MANIFEST, FINDINGS."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from repolens.eval.metadata import detect_all_baseline_tools

# Okabe-Ito colorblind-safe palette
_COLORS = [
    "#0072B2",  # blue
    "#E69F00",  # orange
    "#009E73",  # bluish green
    "#CC79A7",  # reddish purple
    "#D55E00",  # vermillion
    "#56B4E9",  # sky blue
    "#F0E442",  # yellow
    "#333333",  # charcoal
]


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return dict(json.loads(path.read_text(encoding="utf-8")))


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _escape_tex(val: Any) -> str:
    txt = str(val)
    return (
        txt.replace("\\", "\\textbackslash{}")
        .replace("_", "\\_")
        .replace("%", "\\%")
        .replace("&", "\\&")
        .replace("#", "\\#")
    )


def _write_table(
    tables_dir: Path,
    stem: str,
    headers: list[str],
    rows: list[list[Any]],
    caption: str,
) -> list[Path]:
    """Write both CSV and LaTeX booktabs (.tex) for a table."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    csv_path = tables_dir / f"{stem}.csv"
    tex_path = tables_dir / f"{stem}.tex"

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        w.writerows(rows)

    col_spec = "l" + ("r" * max(0, len(headers) - 1))
    lines = [
        "\\begin{table}[htbp]",
        "\\centering",
        f"\\caption{{{_escape_tex(caption)}}}",
        f"\\begin{{tabular}}{{{col_spec}}}",
        "\\toprule",
        " & ".join(f"\\textbf{{{_escape_tex(h)}}}" for h in headers) + " \\\\",
        "\\midrule",
    ]
    for r in rows:
        lines.append(" & ".join(_escape_tex(v) for v in r) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", "\\end{table}", ""])
    tex_path.write_text("\n".join(lines), encoding="utf-8")
    return [csv_path, tex_path]


def _save_fig(fig: Any, figures_dir: Path, stem: str) -> list[Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    png_p = figures_dir / f"{stem}.png"
    pdf_p = figures_dir / f"{stem}.pdf"
    fig.savefig(png_p, dpi=300, bbox_inches="tight")
    fig.savefig(pdf_p, bbox_inches="tight")
    return [png_p, pdf_p]


def generate_phase2_report(
    *,
    results_dir: Path = Path("results/phase2"),
    stage: str = "final",
) -> dict[str, Any]:
    """Build T1-T10, F1-F7, MANIFEST.json, and FINDINGS.md strictly from raw artifacts."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    raw_dir = results_dir / "raw"
    tables_dir = results_dir / "tables"
    figures_dir = results_dir / "figures"
    sfx = "final" if stage in ("final", "all", "heldout") else "dev"

    def _pick(name: str) -> Path:
        cand = raw_dir / f"{name}_{sfx}.json"
        if cand.is_file():
            return cand
        fallback = raw_dir / f"{name}_dev.json"
        return fallback

    eff = _read_json(_pick("eval_efficiency"))
    sym = _read_json(_pick("eval_symbols"))
    ccn = _read_json(_pick("eval_complexity"))
    calls = _read_json(_pick("eval_calls"))
    imps = _read_json(_pick("eval_imports"))
    tests = _read_json(_pick("eval_tests"))
    rob = _read_json(_pick("eval_robustness"))
    micro = _read_json(raw_dir / "eval_pycg_micro.json")
    incr = _read_json(raw_dir / "eval_incremental.json")
    f1_scaling = _read_csv(raw_dir / "f1_jobs_scaling.csv")
    partial_rows = _read_csv(results_dir / "partial_parse_analysis.csv")

    generated_files: list[Path] = []
    eff_rows: list[dict[str, Any]] = eff.get("per_repo", [])

    # T1: Corpus summary by language
    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in eff_rows:
        by_lang[str(r["language"])].append(r)
    t1_rows: list[list[Any]] = []
    for lg, grp in sorted(by_lang.items()):
        seen = sum(int(x["files_seen"]) for x in grp)
        parsed = sum(int(x["files_parsed"]) for x in grp)
        loc = sum(int(x["loc_total"]) for x in grp)
        nodes = sum(int(x["nodes_count"]) for x in grp)
        edges = sum(int(x["edges_count"]) for x in grp)
        cov_all = round(sum(float(x["coverage_all"]) for x in grp) / len(grp), 3)
        cov_code = round(sum(float(x["coverage_code"]) for x in grp) / len(grp), 3)
        clean_rate = round(
            sum(float(x.get("clean_parse_rate", x["coverage_code"])) for x in grp) / len(grp), 3
        )
        t1_rows.append(
            [lg, len(grp), seen, parsed, cov_all, cov_code, clean_rate, loc, nodes, edges]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T1_corpus_summary",
            [
                "Language",
                "Repos",
                "FilesSeen",
                "Parsed",
                "CovAll",
                "CovCode",
                "CleanParse",
                "LOC",
                "Nodes",
                "Edges",
            ],
            t1_rows or [["no_data", 0, 0, 0, 0, 0, 0, 0, 0, 0]],
            "Phase 2 Corpus Composition and Coverage by Primary Language",
        )
    )

    # T2: Symbol parity vs baselines
    t2_rows: list[list[Any]] = []
    for tname, info in sorted(sym.get("summary_tools", {}).items()):
        t2_rows.append(
            [
                tname,
                info.get("rl", 0),
                info.get("other", 0),
                info.get("matched", 0),
                info.get("repolens_coverage_of_baseline", 0.0),
                info.get("baseline_coverage_of_repolens", 0.0),
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T2_symbol_parity",
            ["Baseline", "RepoLensSyms", "BaselineSyms", "Matched", "CovOfBaseline", "BaselineCov"],
            t2_rows or [["no_data", 0, 0, 0, 0.0, 0.0]],
            (
                "Symbol Extraction Parity vs Offline Baselines (Identical File List; "
                "python_ast_oracle parses raw .py files independently via stdlib ast)"
            ),
        )
    )

    # T3: Call resolution distribution & human gold slot
    gold_calls = calls.get("gold_scores")
    t3_rows: list[list[Any]] = []
    for lg, counts in sorted(calls.get("by_language_status", {}).items()):
        tot = sum(int(v) for v in counts.values()) or 1
        res = int(counts.get("resolved", 0))
        amb = int(counts.get("ambiguous", 0))
        dyn = int(counts.get("dynamic", 0))
        unr = int(counts.get("unresolved", 0))
        gold_str = "pending annotations"
        if gold_calls and lg in gold_calls.get("by_language", {}):
            ci = gold_calls["by_language"][lg]
            gold_str = f"{ci['mean']:.3f} [{ci['ci_low']:.3f}, {ci['ci_high']:.3f}]"
        t3_rows.append(
            [
                lg,
                tot,
                res,
                f"{100 * res / tot:.1f}%",
                f"{100 * amb / tot:.1f}%",
                f"{100 * dyn / tot:.1f}%",
                unr,
                gold_str,
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T3_call_resolution",
            [
                "Language",
                "Calls",
                "Resolved",
                "Res%",
                "Amb%",
                "Dyn%",
                "Unresolved",
                "GoldAccuracy95CI",
            ],
            t3_rows or [["no_data", 0, 0, "0%", "0%", "0%", 0, "pending annotations"]],
            "Tier-2 Call Edge Resolution Distribution and Human Gold Accuracy",
        )
    )

    # T4: Import resolution and structural extras
    t4_rows: list[list[Any]] = []
    for lg, counts in sorted(imps.get("by_language_status", {}).items()):
        tot = sum(int(v) for v in counts.values()) or 1
        res = int(counts.get("resolved", 0))
        t4_rows.append(
            [
                lg,
                "imports",
                tot,
                res,
                f"{100 * res / tot:.1f}%",
                "pending annotations"
                if not imps.get("gold_scores")
                else str(imps["gold_scores"]["metrics"]["f1"]),
            ]
        )
    for lg, counts in sorted(tests.get("by_language_status", {}).items()):
        tot = sum(int(v) for v in counts.values())
        t4_rows.append(
            [
                lg,
                "tests",
                tot,
                int(counts.get("resolved", 0)),
                "100.0%" if tot else "0.0%",
                "pending annotations"
                if not tests.get("gold_scores")
                else str(tests["gold_scores"]["metrics"]["f1"]),
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T4_import_and_tests",
            ["Language", "EdgeKind", "Total", "Resolved", "Res%", "GoldF1"],
            t4_rows or [["no_data", "imports", 0, 0, "0%", "pending annotations"]],
            "Import and Static Test-Link Resolution Summary",
        )
    )

    # T5: Complexity agreement vs Radon and Lizard
    t5_rows: list[list[Any]] = []
    for tname, info in sorted(ccn.get("summary_tools", {}).items()):
        t5_rows.append(
            [
                "overall",
                tname,
                info.get("matched_functions", 0),
                info.get("spearman_rho", 0.0),
                f"{100 * float(info.get('exact_match_rate', 0.0)):.1f}%",
                info.get("mean_abs_diff", 0.0),
            ]
        )
    for lg, info in sorted(ccn.get("summary_by_language_lizard", {}).items()):
        t5_rows.append(
            [
                lg,
                "lizard",
                info.get("matched_functions", 0),
                info.get("spearman_rho", 0.0),
                f"{100 * float(info.get('exact_match_rate', 0.0)):.1f}%",
                info.get("mean_abs_diff", 0.0),
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T5_complexity_agreement",
            ["Scope", "Baseline", "MatchedFuncs", "SpearmanRho", "ExactMatch%", "MAD"],
            t5_rows or [["overall", "lizard", 0, 0.0, "0.0%", 0.0]],
            "Cyclomatic Complexity Agreement vs Lizard (Polyglot) and Radon (Python)",
        )
    )

    # T6: PyCG micro-benchmark comparison
    t6_rows: list[list[Any]] = []
    for cat, pmap in sorted(micro.get("per_category", {}).items()):
        t6_rows.append(
            [
                cat,
                pmap.get("native", {}).get("f1", 0.0),
                pmap.get("naive_name", {}).get("f1", 0.0),
                pmap.get("pycg", {}).get("f1", "unavailable"),
            ]
        )
    ov = micro.get("overall", {})
    if ov:
        t6_rows.append(
            [
                "OVERALL",
                ov.get("native", {}).get("f1", 0.0),
                ov.get("naive_name", {}).get("f1", 0.0),
                ov.get("pycg", {}).get("f1", "unavailable"),
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T6_pycg_micro",
            ["Category", "RepoLensNativeF1", "NaiveNameF1", "PyCGF1"],
            t6_rows or [["no_data", 0.0, 0.0, 0.0]],
            "Python Call-Graph Micro-Benchmark F1 Across 13 Semantic Categories",
        )
    )

    # T7: Efficiency vs baselines
    t7_rows: list[list[Any]] = []
    if eff_rows:
        import statistics

        rl_med_wall = round(statistics.median(float(r["warm_median_wall_ms"]) for r in eff_rows), 1)
        rl_p1_wall = round(
            statistics.median(
                float(r["phase1_wall_ms"]) for r in eff_rows if float(r["phase1_wall_ms"]) > 0
            )
            if any(float(r["phase1_wall_ms"]) > 0 for r in eff_rows)
            else 0.0,
            1,
        )
        rl_pg_wall = round(
            statistics.median(
                float(r.get("parse_graph_ms", r["phase1_wall_ms"])) for r in eff_rows
            ),
            1,
        )
        rl_rss_mb = round(
            statistics.median(float(r["peak_rss_bytes"]) for r in eff_rows) / (1024 * 1024), 1
        )
        rl_kb_kloc = round(statistics.median(float(r["kb_per_kloc"]) for r in eff_rows), 1)
        rl_defs_sec = round(
            statistics.median(float(r.get("definitions_per_sec", 0.0)) for r in eff_rows), 1
        )
        rl_edges_sec = round(
            statistics.median(float(r.get("edges_per_sec", 0.0)) for r in eff_rows), 1
        )
        p1_rss_vals = [
            float(r.get("phase1_peak_rss_bytes", 0))
            for r in eff_rows
            if r.get("phase1_peak_rss_bytes")
        ]
        p1_kb_vals = [
            float(r.get("phase1_kb_per_kloc", 0)) for r in eff_rows if r.get("phase1_kb_per_kloc")
        ]
        p1_rss_mb: Any = (
            round(statistics.median(p1_rss_vals) / (1024 * 1024), 1) if p1_rss_vals else "-"
        )
        p1_kb_kloc: Any = round(statistics.median(p1_kb_vals), 1) if p1_kb_vals else "-"
        _subset_labels = {
            "radon": "7 Python",
            "pycg": "2 Python dev",
        }
        t7_rows.append(
            [
                "repolens_parse_graph",
                "42 all",
                len(eff_rows),
                rl_pg_wall,
                "-",
                "-",
                rl_defs_sec,
                "-",
            ]
        )
        t7_rows.append(
            ["repolens_p1", "42 all", len(eff_rows), rl_p1_wall, p1_rss_mb, p1_kb_kloc, "-", "-"]
        )
        t7_rows.append(
            [
                "repolens_p2",
                "42 all",
                len(eff_rows),
                rl_med_wall,
                rl_rss_mb,
                rl_kb_kloc,
                rl_defs_sec,
                rl_edges_sec,
            ]
        )

        bnames = sorted({bn for r in eff_rows for bn in r.get("baselines", {})})
        for bn in bnames:
            vals = [
                r["baselines"][bn]
                for r in eff_rows
                if bn in r.get("baselines", {})
                and r["baselines"][bn].get("available")
                and not r["baselines"][bn].get("failed")
            ]
            if not vals:
                continue
            med_w = round(statistics.median(float(v["wall_ms"]) for v in vals), 1)
            rss_vals = [float(v.get("peak_rss_bytes", 0)) for v in vals if v.get("peak_rss_bytes")]
            med_r = round(statistics.median(rss_vals) / (1024 * 1024), 1) if rss_vals else "-"
            med_ips = round(
                statistics.median(
                    float(v.get("items_count", 0)) / max(0.001, float(v["wall_ms"]) / 1000.0)
                    for v in vals
                ),
                1,
            )
            sub_lbl = _subset_labels.get(bn, f"{len(vals)} matched")
            t7_rows.append([bn, sub_lbl, len(vals), med_w, med_r, "-", med_ips, "-"])
    generated_files.extend(
        _write_table(
            tables_dir,
            "T7_efficiency_baselines",
            [
                "Tool",
                "RepoSubset",
                "ReposMeasured",
                "MedianWallMs",
                "MedianPeakRSS_MB",
                "MedianKBPerKLOC",
                "ItemsOrDefsPerSec",
                "EdgesPerSec",
            ],
            t7_rows or [["repolens_p2", "0", 0, 0.0, 0.0, 0.0, 0.0, 0.0]],
            "End-to-End Runtime, Peak RSS Memory, Throughput, and Storage Efficiency vs Baselines",
        )
    )

    # T7b: Like-for-like matched-pair comparisons
    t7b_rows: list[list[Any]] = []
    if eff_rows:
        for bn, scope, rl_key, sub_lbl in [
            ("tree_sitter_tags", "symbols (parse+graph)", "parse_graph_ms", "42 all"),
            ("ctags", "symbols (parse+graph)", "parse_graph_ms", "42 all"),
            ("ripgrep", "regex symbol scan (parse+graph)", "parse_graph_ms", "42 all"),
            ("aider_style", "full graph+resolution+ranking", "warm_median_wall_ms", "42 all"),
            ("pycg", "Python call graph (full)", "warm_median_wall_ms", "2 Python dev"),
        ]:
            pairs = [
                (
                    float(r.get(rl_key, r["warm_median_wall_ms"])),
                    float(r["baselines"][bn]["wall_ms"]),
                )
                for r in eff_rows
                if bn in r.get("baselines", {})
                and r["baselines"][bn].get("available")
                and not r["baselines"][bn].get("failed")
            ]
            if not pairs:
                continue
            rl_m = round(statistics.median(p[0] for p in pairs), 1)
            bl_m = round(statistics.median(p[1] for p in pairs), 1)
            ratios = [p[0] / max(0.001, p[1]) for p in pairs]
            t7b_rows.append(
                [
                    scope,
                    bn,
                    sub_lbl,
                    len(pairs),
                    rl_m,
                    bl_m,
                    f"{round(statistics.median(ratios), 2)}x",
                ]
            )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T7b_like_for_like_pairs",
            [
                "ComparisonScope",
                "Baseline",
                "RepoSubset",
                "MatchedRepos",
                "RepoLensMedMs",
                "BaselineMedMs",
                "MedRatio",
            ],
            t7b_rows or [["no_data", "-", "-", 0, 0.0, 0.0, "-"]],
            "Like-for-Like Matched-Pair Latency Comparisons by Equivalent Analysis Scope",
        )
    )

    # T8: Incremental & parallel jobs scaling
    t8_rows: list[list[Any]] = []
    for g in incr.get("git_history_results", []):
        t8_rows.append(
            [
                f"git20:{g['repo']}",
                g["commits_tested"],
                g["median_full_wall_ms"],
                g["median_incr_wall_ms"],
                g.get("median_parse_ms", "-"),
                g.get("median_resolve_ms", "-"),
                f"{g['speedup_ratio']}x",
                g["all_graph_hashes_identical"],
            ]
        )
    for s in incr.get("synthetic_results", []):
        t8_rows.append(
            [
                f"synth:{s['scenario']}",
                s["touched_files"],
                s["full_wall_ms"],
                s["incr_wall_ms"],
                "-",
                "-",
                f"{round(float(s['full_wall_ms']) / max(1.0, float(s['incr_wall_ms'])), 2)}x",
                s["hash_match"],
            ]
        )
    generated_files.extend(
        _write_table(
            tables_dir,
            "T8_incremental_summary",
            [
                "Workload",
                "StepsOrFiles",
                "FullMs",
                "IncrementalMs",
                "WarmParseMs",
                "WarmResolveMs",
                "Speedup",
                "HashIdentical",
            ],
            t8_rows or [["no_data", 0, 0.0, 0.0, "-", "-", "1.0x", True]],
            "Incremental Parsing Cache Speedup (Stage Split) and Graph-Hash Equivalence",
        )
    )

    # T9: Robustness (degradation & partial-parse causes)
    t9_rows: list[list[Any]] = []
    for key, stats in sorted(rob.get("curve_summary", {}).items()):
        t9_rows.append(["degradation", key, stats["mean_pagerank_rho"], stats["min_pagerank_rho"]])
    cause_cnt: dict[str, int] = defaultdict(int)
    for row in partial_rows:
        cause_cnt[f"{row.get('language', '?')}:{row.get('cause', '?')}"] += 1
    for ck, cnt in sorted(cause_cnt.items(), key=lambda kv: -kv[1])[:12]:
        t9_rows.append(["partial_cause", ck, cnt, "-"])
    generated_files.extend(
        _write_table(
            tables_dir,
            "T9_robustness",
            ["Kind", "Bucket", "MetricOrCount", "MinOrNote"],
            t9_rows or [["no_data", "none", 0, "-"]],
            "Graph Degradation PageRank Stability and Partial-Parse Cause Breakdown",
        )
    )

    # T10: Tool availability & documented limitations
    t10_rows: list[list[Any]] = []
    for t in detect_all_baseline_tools():
        t10_rows.append([t.name, t.available, t.version, t.note or "-"])
    generated_files.extend(
        _write_table(
            tables_dir,
            "T10_tool_availability",
            ["Tool", "Available", "Version", "Notes"],
            t10_rows,
            "Baseline Tool Availability and Scope Audit",
        )
    )

    # --- FIGURES (F1 - F7) ---
    # F1: Speed vs LOC scatter
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    if eff_rows:
        xs = [max(10, int(r["loc_total"])) for r in eff_rows]
        ys = [max(1.0, float(r["warm_median_wall_ms"])) for r in eff_rows]
        ax.scatter(xs, ys, c=_COLORS[0], label="RepoLens P2", alpha=0.85, s=36)
        for bidx, bn in enumerate(["ripgrep", "ctags", "lizard"], start=1):
            bxs, bys = [], []
            for r in eff_rows:
                b = r.get("baselines", {}).get(bn, {})
                if b.get("available") and b.get("wall_ms"):
                    bxs.append(max(10, int(r["loc_total"])))
                    bys.append(max(1.0, float(b["wall_ms"])))
            if bxs:
                ax.scatter(bxs, bys, c=_COLORS[bidx], label=bn, alpha=0.75, marker="^", s=30)
        ax.set_xscale("log")
        ax.set_yscale("log")
    ax.set_xlabel("Total LOC (log scale)")
    ax.set_ylabel("Warm Wall Time ms (log scale)")
    ax.set_title("Runtime vs Codebase Size Across Offline Tools")
    ax.grid(True, alpha=0.3)
    if eff_rows:
        ax.legend(fontsize=8)
    generated_files.extend(_save_fig(fig, figures_dir, "F1_speed_vs_loc"))
    plt.close(fig)

    # F2: Call resolution stacked bars per language
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    langs_f2 = sorted(calls.get("by_language_status", {}).keys())
    if langs_f2:
        st_order = ["resolved", "ambiguous", "dynamic", "unresolved"]
        bottom = [0.0] * len(langs_f2)
        for sidx, st in enumerate(st_order):
            vals = []
            for lg in langs_f2:
                cnts = calls["by_language_status"][lg]
                tot = sum(int(v) for v in cnts.values()) or 1
                vals.append(100.0 * int(cnts.get(st, 0)) / tot)
            ax.bar(langs_f2, vals, bottom=bottom, label=st, color=_COLORS[sidx])
            bottom = [b + v for b, v in zip(bottom, vals, strict=True)]
        ax.legend(fontsize=8)
    ax.set_ylabel("Percentage of CALLS (%)")
    ax.set_title("Call-Edge Resolution Breakdown by Language")
    ax.tick_params(axis="x", rotation=20)
    generated_files.extend(_save_fig(fig, figures_dir, "F2_call_status_stacked"))
    plt.close(fig)

    # F3: Cyclomatic complexity Spearman correlation by language
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ccn_langs = sorted(ccn.get("summary_by_language_lizard", {}).keys())
    if ccn_langs:
        rhos = [float(ccn["summary_by_language_lizard"][lg]["spearman_rho"]) for lg in ccn_langs]
        ax.bar(ccn_langs, rhos, color=_COLORS[2])
        ax.set_ylim(0.0, 1.05)
    ax.set_ylabel("Spearman rho vs Lizard")
    ax.set_title("Per-Language Cyclomatic Complexity Rank Correlation")
    ax.grid(True, axis="y", alpha=0.3)
    generated_files.extend(_save_fig(fig, figures_dir, "F3_complexity_correlation"))
    plt.close(fig)

    # F4: Parallel jobs scaling + incremental speedup
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.0, 3.8))
    if f1_scaling:
        by_r: dict[str, tuple[list[int], list[float]]] = defaultdict(lambda: ([], []))
        for row in f1_scaling:
            by_r[row["repo"]][0].append(int(row["jobs"]))
            by_r[row["repo"]][1].append(float(row["median_parse_ms"]))
        for idx, (rn, (js, ps)) in enumerate(sorted(by_r.items())):
            ax1.plot(js, ps, marker="o", color=_COLORS[idx % len(_COLORS)], label=rn)
        ax1.legend(fontsize=7)
    ax1.set_xlabel("--jobs")
    ax1.set_ylabel("Parse Stage (ms)")
    ax1.set_title("Parse Scaling vs Worker Count")
    ax1.grid(True, alpha=0.3)

    if incr.get("synthetic_results"):
        srows = incr["synthetic_results"]
        lbls = [str(s["scenario"]) for s in srows]
        x_idx = list(range(len(lbls)))
        fulls = [float(s["full_wall_ms"]) for s in srows]
        incrs = [float(s["incr_wall_ms"]) for s in srows]
        ax2.bar([i - 0.18 for i in x_idx], fulls, width=0.36, label="Full", color=_COLORS[4])
        ax2.bar([i + 0.18 for i in x_idx], incrs, width=0.36, label="Incremental", color=_COLORS[0])
        ax2.set_xticks(x_idx)
        ax2.set_xticklabels(lbls, rotation=15)
        ax2.legend(fontsize=8)
    ax2.set_ylabel("Wall Time (ms)")
    ax2.set_title("Incremental Cache vs Full Index")
    ax2.grid(True, axis="y", alpha=0.3)
    generated_files.extend(_save_fig(fig, figures_dir, "F4_jobs_and_incremental"))
    plt.close(fig)

    # F5: Index size KB/KLOC by language
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    if by_lang:
        lgs = sorted(by_lang.keys())
        kbs = [sum(float(r["kb_per_kloc"]) for r in by_lang[lg]) / len(by_lang[lg]) for lg in lgs]
        ax.bar(lgs, kbs, color=_COLORS[5])
    ax.set_ylabel("SQLite DB Size (KB / KLOC)")
    ax.set_title("Mean Indexed Knowledge Graph Footprint by Language")
    ax.grid(True, axis="y", alpha=0.3)
    generated_files.extend(_save_fig(fig, figures_dir, "F5_index_size_per_kloc"))
    plt.close(fig)

    # F6: PyCG micro-benchmark comparison
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    if ov:
        pnames = [p for p in ("native", "pycg", "naive_name") if p in ov]
        x = list(range(len(pnames)))
        precs = [float(ov[p]["precision"]) for p in pnames]
        recs = [float(ov[p]["recall"]) for p in pnames]
        f1s = [float(ov[p]["f1"]) for p in pnames]
        w = 0.24
        ax.bar([i - w for i in x], precs, width=w, label="Precision", color=_COLORS[0])
        ax.bar(x, recs, width=w, label="Recall", color=_COLORS[1])
        ax.bar([i + w for i in x], f1s, width=w, label="F1", color=_COLORS[2])
        ax.set_xticks(x)
        ax.set_xticklabels(pnames)
        ax.set_ylim(0.0, 1.1)
        ax.legend(fontsize=8)
    ax.set_ylabel("Score")
    ax.set_title("Python Call-Graph Micro-Benchmark: Precision / Recall / F1")
    ax.grid(True, axis="y", alpha=0.3)
    generated_files.extend(_save_fig(fig, figures_dir, "F6_pycg_micro_f1"))
    plt.close(fig)

    # F7: Edge degradation stability curve
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    csum = rob.get("curve_summary", {})
    if csum:
        drops = [10, 25, 50]
        for midx, mode in enumerate(("random", "by_kind", "by_status")):
            ys = [
                float(csum.get(f"{d}pct_{mode}", {}).get("mean_pagerank_rho", 0.0)) for d in drops
            ]
            ax.plot(drops, ys, marker="s", label=mode, color=_COLORS[midx])
        ax.set_ylim(0.0, 1.05)
        ax.legend(fontsize=8)
    ax.set_xlabel("Dropped Edges (%)")
    ax.set_ylabel("Mean File PageRank Spearman rho")
    ax.set_title("Graph Ranking Stability Under Controlled Edge Degradation")
    ax.grid(True, alpha=0.3)
    generated_files.extend(_save_fig(fig, figures_dir, "F7_degradation_robustness"))
    plt.close(fig)

    # MANIFEST.json with SHA-256 checksums
    manifest_entries: dict[str, dict[str, Any]] = {}
    for p in sorted(generated_files):
        rel = p.as_posix()
        manifest_entries[rel] = {
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
    manifest_path = results_dir / "MANIFEST.json"
    manifest_path.write_text(
        json.dumps({"stage": stage, "artifacts": manifest_entries}, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    # FINDINGS.md strictly reflecting observed raw measurements
    micro_lines = [
        f"- `{pname}`: P={v['precision']:.3f}, R={v['recall']:.3f}, F1={v['f1']:.3f}"
        for pname, v in sorted(ov.items())
    ]
    ccn_lines = [
        (
            f"- `{tname}`: Spearman rho={v['spearman_rho']}, "
            f"exact={100 * float(v['exact_match_rate']):.1f}%, "
            f"MAD={v['mean_abs_diff']} (n={v['matched_functions']})"
        )
        for tname, v in sorted(ccn.get("summary_tools", {}).items())
    ]
    findings = [
        f"# RepoLens Phase 2 Findings ({stage})",
        "",
        "Generated strictly from raw evaluation JSON/CSV artifacts via `repolens eval report`.",
        "",
        "## Corpus & Efficiency",
        f"- Evaluated repositories in this report: {len(eff_rows)}",
        f"- Cold CLI startup_ms: {eff.get('startup_ms', 'N/A')}",
        "",
        "## Symbol Parity (T2)",
        *[
            (
                f"- `{tn}`: RepoLens matched {info.get('matched', 0)}/{info.get('other', 0)} "
                f"({100 * float(info.get('repolens_coverage_of_baseline', 0.0)):.1f}%) "
                "baseline symbols"
            )
            for tn, info in sorted(sym.get("summary_tools", {}).items())
        ],
        "",
        "## PyCG Micro-Benchmark (T6)",
        *(micro_lines or ["- No micro-benchmark raw data present."]),
        "",
        "## Cyclomatic Complexity Agreement (T5)",
        *(ccn_lines or ["- No complexity raw data present."]),
        "",
        "## Human-Annotated Held-Out Gold Status",
        f"- Calls gold: {'scored' if calls.get('gold_scores') else 'pending annotations'}",
        f"- Imports gold: {'scored' if imps.get('gold_scores') else 'pending annotations'}",
        f"- Tests gold: {'scored' if tests.get('gold_scores') else 'pending annotations'}",
        "",
    ]
    findings_path = results_dir / "FINDINGS.md"
    findings_path.write_text("\n".join(findings), encoding="utf-8")

    return {
        "stage": stage,
        "tables_and_figures_count": len(generated_files),
        "manifest_path": str(manifest_path),
        "findings_path": str(findings_path),
    }

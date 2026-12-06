"""Phase 4 paper artifact generator: T-B1..T-B15, F-B1..F-B7, MANIFEST, FINDINGS."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from repolens.features.schema import FEATURE_VERSION, feature_schema_hash

# Okabe-Ito colorblind-safe palette
OKABE_ITO = (
    "#0072B2",  # blue
    "#D55E00",  # vermillion
    "#009E73",  # bluish green
    "#E69F00",  # orange
    "#CC79A7",  # reddish purple
    "#56B4E9",  # sky blue
    "#F0E442",  # yellow
    "#000000",  # black
)


def _tex_escape(s: str) -> str:
    return (
        s.replace("\\", "\\textbackslash{}")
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
    *,
    caption: str,
    non_scientific_banner: bool = False,
) -> tuple[Path, Path]:
    tables_dir.mkdir(parents=True, exist_ok=True)
    csv_path = tables_dir / f"{stem}.csv"
    tex_path = tables_dir / f"{stem}.tex"

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        for r in rows:
            writer.writerow(["" if v is None else v for v in r])

    col_spec = "l" + "r" * max(0, len(headers) - 1)
    cap_txt = f"{'[DEV/SYNTHETIC PLUMBING ONLY] ' if non_scientific_banner else ''}{caption}"
    lines = [
        f"% {_tex_escape(cap_txt)}",
        f"\\begin{{tabular}}{{{col_spec}}}",
        "\\toprule",
        " & ".join(_tex_escape(str(h)) for h in headers) + " \\\\",
        "\\midrule",
    ]
    for r in rows:
        lines.append(" & ".join(_tex_escape(str("" if v is None else v)) for v in r) + " \\\\")
    lines.extend(["\\bottomrule", "\\end{tabular}", ""])
    tex_path.write_text("\n".join(lines), encoding="utf-8")
    return csv_path, tex_path


def _save_fig(fig: Any, figures_dir: Path, stem: str) -> tuple[Path, Path]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    png_p = figures_dir / f"{stem}.png"
    pdf_p = figures_dir / f"{stem}.pdf"
    fig.tight_layout()
    fig.savefig(png_p, dpi=300)
    fig.savefig(pdf_p)
    return png_p, pdf_p


def _placeholder_fig(figures_dir: Path, stem: str, title: str, subtitle: str) -> tuple[Path, Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.axis("off")
    ax.text(
        0.5,
        0.58,
        title,
        ha="center",
        va="center",
        fontsize=12,
        fontweight="bold",
        color=OKABE_ITO[0],
    )
    ax.text(0.5, 0.40, subtitle, ha="center", va="center", fontsize=10, color="#444444", wrap=True)
    paths = _save_fig(fig, figures_dir, stem)
    plt.close(fig)
    return paths


def _generate_figures(
    results: dict[str, Any],
    figures_dir: Path,
    *,
    has_data: bool,
    non_scientific: bool,
) -> list[Path]:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    banner = " [DEV/SYNTHETIC ONLY]" if non_scientific else ""
    out_paths: list[Path] = []
    if not has_data:
        specs = [
            (
                "F-B1_e1_ndcg_ci",
                "F-B1: End-to-End NDCG@10 (B0-B8)",
                "Pending human labels (bench/labels/final.jsonl)",
            ),
            (
                "F-B2_e4_degradation",
                "F-B2: Incomplete Static Analysis Degradation",
                "Pending human labels",
            ),
            (
                "F-B3_e3_x2_ablations",
                "F-B3: Edge-Kind & Feature-Family Ablations",
                "Pending human labels",
            ),
            (
                "F-B4_e5_stratification",
                "F-B4: Query & Language Stratification (H2)",
                "Pending human labels",
            ),
            (
                "F-B5_x4_learning_curves",
                "F-B5: Sample Efficiency Learning Curves",
                "Pending human labels",
            ),
            (
                "F-B6_x6_importance",
                "F-B6: Grouped Family Permutation Importance",
                "Pending human labels",
            ),
            (
                "F-B7_e6_e7_pooling_dense",
                "F-B7: Pooling Ceiling vs Dense Hybrid (E6/E7)",
                "Pending human labels",
            ),
        ]
        for stem, ttl, sub in specs:
            p_png, p_pdf = _placeholder_fig(figures_dir, stem, ttl, sub)
            out_paths.extend([p_png, p_pdf])
        return out_paths

    e1 = results.get("E1") or {}
    e4 = results.get("E4") or {}
    e3 = results.get("E3") or {}
    e5 = results.get("E5") or {}
    e6 = results.get("E6") or {}
    e7 = results.get("E7") or {}
    diag = results.get("X_diagnostics") or {}

    # F-B1: E1 systems NDCG@10
    sys_rows = e1.get("systems_summary", [])
    fig, ax = plt.subplots(figsize=(7.5, 4.0))
    if sys_rows:
        labels = [r["system"] for r in sys_rows]
        vals = [float(r["ndcg_10"]) for r in sys_rows]
        cols = [
            OKABE_ITO[1] if lbl == "B7" else (OKABE_ITO[2] if lbl == "B6" else OKABE_ITO[0])
            for lbl in labels
        ]
        ax.bar(labels, vals, color=cols, edgecolor="#222222", linewidth=0.6)
        ax.set_ylabel("NDCG@10")
        ax.set_ylim(0.0, min(1.05, max(vals + [0.1]) * 1.15))
    ax.set_title(f"F-B1: Retrieval Performance Across Systems{banner}")
    ax.grid(axis="y", alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B1_e1_ndcg_ci"))
    plt.close(fig)

    # F-B2: E4 degradation curve
    e4_rows = e4.get("conditions", [])
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    if e4_rows:
        xlabs = [str(r["view"]) for r in e4_rows]
        yvals = [float(r["ndcg_10"]) for r in e4_rows]
        ax.plot(range(len(xlabs)), yvals, marker="o", color=OKABE_ITO[0], linewidth=2.0, label="B7")
        b6_ref = float(e4.get("b6_ndcg10", 0.0))
        ax.axhline(
            b6_ref, linestyle="--", color=OKABE_ITO[1], linewidth=1.5, label="B6 (non-graph)"
        )
        ax.set_xticks(range(len(xlabs)))
        ax.set_xticklabels(xlabs, rotation=20, ha="right", fontsize=8)
        ax.set_ylabel("NDCG@10")
        ax.legend(frameon=False)
    ax.set_title(f"F-B2: Graph Degradation & Cross-Resolver Sensitivity{banner}")
    ax.grid(alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B2_e4_degradation"))
    plt.close(fig)

    # F-B3: E3 edge-kind + X2 family grid
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.8))
    e3_vars = e3.get("variants", [])
    if e3_vars:
        axes[0].barh(
            [r["variant"] for r in e3_vars],
            [float(r["ndcg_10"]) for r in e3_vars],
            color=OKABE_ITO[0],
        )
    axes[0].set_title("E3: Edge-Kind Ablations")
    axes[0].set_xlabel("NDCG@10")
    x2_rows = diag.get("X2_ablation_grid", [])
    if x2_rows:
        axes[1].barh(
            [r["subset"] for r in x2_rows],
            [float(r["ndcg_10"]) for r in x2_rows],
            color=OKABE_ITO[2],
        )
    axes[1].set_title(f"X2: Feature Grid{banner}")
    axes[1].set_xlabel("NDCG@10")
    out_paths.extend(_save_fig(fig, figures_dir, "F-B3_e3_x2_ablations"))
    plt.close(fig)

    # F-B4: E5 stratification delta (B7 - B6)
    e5_strata = e5.get("strata", [])
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    if e5_strata:
        s_names = [r["stratum"] for r in e5_strata]
        deltas = [float(r["mean_diff"]) for r in e5_strata]
        lo_err = [max(0.0, float(r["mean_diff"]) - float(r["ci_low"])) for r in e5_strata]
        hi_err = [max(0.0, float(r["ci_high"]) - float(r["mean_diff"])) for r in e5_strata]
        y_pos = range(len(s_names))
        ax.errorbar(deltas, y_pos, xerr=[lo_err, hi_err], fmt="o", color=OKABE_ITO[0], capsize=3)
        ax.axvline(0.0, linestyle="--", color="#555555", linewidth=1.0)
        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(s_names, fontsize=8)
        ax.set_xlabel("Delta NDCG@10 (B7 - B6)")
    ax.set_title(f"F-B4: Stratified Gain & 95% Cluster Bootstrap CI{banner}")
    ax.grid(axis="x", alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B4_e5_stratification"))
    plt.close(fig)

    # F-B5: X4 learning curves
    x4_rows = diag.get("X4_learning_curves", [])
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    if x4_rows:
        xs = [float(r["fraction"]) * 100.0 for r in x4_rows]
        ax.plot(
            xs, [float(r["b6_ndcg10"]) for r in x4_rows], marker="s", color=OKABE_ITO[1], label="B6"
        )
        ax.plot(
            xs, [float(r["b7_ndcg10"]) for r in x4_rows], marker="o", color=OKABE_ITO[0], label="B7"
        )
        ax.set_xlabel("% of TRAINVAL Repositories")
        ax.set_ylabel("OOF NDCG@10")
        ax.legend(frameon=False)
    else:
        ax.text(0.5, 0.5, "Insufficient >=4 repos in run", ha="center", va="center")
    ax.set_title(f"F-B5: Sample-Efficiency Learning Curve{banner}")
    ax.grid(alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B5_x4_learning_curves"))
    plt.close(fig)

    # F-B6: X6 grouped family permutation drop
    fam_rows = (diag.get("X6_importance") or {}).get("grouped_family_permutation", [])
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    if fam_rows:
        ax.bar(
            [r["family"] for r in fam_rows],
            [float(r["ndcg10_drop"]) for r in fam_rows],
            color=OKABE_ITO[3],
        )
        ax.set_ylabel("NDCG@10 Drop When Permuted")
    ax.set_title(f"F-B6: Grouped Family Permutation Importance{banner}")
    ax.grid(axis="y", alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B6_x6_importance"))
    plt.close(fig)

    # F-B7: E6 pool recall curve + E7 dense check
    pr_curve = e6.get("pool_recall_curve", {})
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    if pr_curve:
        ks = list(pr_curve.keys())
        vs = [float(pr_curve[k]) for k in ks]
        ax.plot(ks, vs, marker="o", color=OKABE_ITO[4], linewidth=2.0, label="Pool Recall@K")
        if e7.get("available"):
            ax.axhline(
                float(e7["b6d_summary"]["ndcg_10"]),
                linestyle="--",
                color=OKABE_ITO[1],
                label="B6d NDCG@10",
            )
            ax.axhline(
                float(e7["b8_summary"]["ndcg_10"]),
                linestyle=":",
                color=OKABE_ITO[2],
                label="B8 NDCG@10",
            )
        ax.legend(frameon=False)
    ax.set_title(f"F-B7: Pool Upper Bounds & Dense Hybrid{banner}")
    ax.grid(alpha=0.25)
    out_paths.extend(_save_fig(fig, figures_dir, "F-B7_e6_e7_pooling_dense"))
    plt.close(fig)

    return out_paths


def generate_phase4_report(
    *,
    out_dir: Path = Path("results/phase4"),
    stage: str = "dev",
    results: dict[str, Any] | None = None,
    qa_status: dict[str, Any] | None = None,
    splits_path: Path = Path("bench/splits.json"),
) -> dict[str, Any]:
    """Emit all T-B1..T-B15, F-B1..F-B7, MANIFEST.json, and FINDINGS.md honestly."""
    res = results or {}
    is_final = stage.lower() == "final"
    non_scientific = not is_final
    target_dir = out_dir if is_final else (out_dir / "dev")

    # Also ensure main results/phase4/ carries explicit "pending labels" summary if final hasn't run
    splits_doc = (
        json.loads(splits_path.read_text(encoding="utf-8")) if splits_path.is_file() else {}
    )
    has_data = bool(res.get("E1"))
    created_files: list[Path] = []

    # Generate pending-labels T-B1..T-B15 at results/phase4/tables/ when stage != final
    if non_scientific:
        _emit_tables_and_findings(
            base_dir=out_dir,
            res={},
            qa_status=qa_status,
            splits_doc=splits_doc,
            has_data=False,
            non_scientific=False,
            pending_mode=True,
        )

    all_paths = _emit_tables_and_findings(
        base_dir=target_dir,
        res=res,
        qa_status=qa_status,
        splits_doc=splits_doc,
        has_data=has_data,
        non_scientific=non_scientific,
        pending_mode=not has_data,
    )
    created_files.extend(all_paths)

    return {
        "stage": stage,
        "target_dir": str(target_dir),
        "non_scientific": non_scientific,
        "has_data": has_data,
        "artifacts_count": len(created_files),
        "manifest_path": str(target_dir / "MANIFEST.json"),
        "findings_path": str(target_dir / ("FINDINGS.md" if is_final else "FINDINGS_DEV.md")),
    }


def _emit_tables_and_findings(
    *,
    base_dir: Path,
    res: dict[str, Any],
    qa_status: dict[str, Any] | None,
    splits_doc: dict[str, Any],
    has_data: bool,
    non_scientific: bool,
    pending_mode: bool,
) -> list[Path]:
    tables_dir = base_dir / "tables"
    figures_dir = base_dir / "figures"
    files: list[Path] = []

    # Helper to unwrap pending rows
    def _p(rows: list[list[Any]], width: int) -> list[list[Any]]:
        if rows:
            return rows
        return [["pending human labels"] + ["--"] * (width - 1)]

    # T-B1: Benchmark summary
    tb1_rows: list[list[Any]] = []
    if qa_status and qa_status.get("repos"):
        for r in qa_status["repos"]:
            tb1_rows.append(
                [
                    r["repo"],
                    r["language"],
                    r["ml_split"],
                    r["questions_count"],
                    r["judged_questions"],
                ]
            )
    files.extend(
        _write_table(
            tables_dir,
            "T-B1_benchmark_summary",
            ["Repo", "Language", "ML_Split", "Questions", "Judged"],
            _p(tb1_rows, 5),
            caption="Phase 4 benchmark composition by repository and split.",
            non_scientific_banner=non_scientific,
        )
    )

    e1 = res.get("E1") or {}
    e2 = res.get("E2") or {}
    e3 = res.get("E3") or {}
    e4 = res.get("E4") or {}
    e5 = res.get("E5") or {}
    e6 = res.get("E6") or {}
    e7 = res.get("E7") or {}
    e9 = res.get("E9") or {}
    diag = res.get("X_diagnostics") or {}

    # T-B2: E1 main systems
    tb2 = [
        [
            r["system"],
            r["n_queries"],
            r["ndcg_10"],
            r["mrr_rel1"],
            r["recall_10"],
            r["recall_20"],
            r["precision_5"],
        ]
        for r in e1.get("systems_summary", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B2_e1_main_systems",
            ["System", "Queries", "NDCG@10", "MRR@all", "Recall@10", "Recall@20", "P@5"],
            _p(tb2, 7),
            caption="E1 main retrieval performance across baselines and supervised rankers.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B3: Holm confirmatory family
    tb3 = [
        [
            h["hypothesis"],
            f"{h['system_a']} vs {h['system_b']}",
            h["mean_diff"],
            f"[{h['ci_low']}, {h['ci_high']}]",
            h["cohens_d_repo"],
            h["wilcoxon_p_value"],
            h["holm_wilcoxon_p"],
            h["reject_holm_wilcoxon"],
        ]
        for h in e1.get("confirmatory_holm_family", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B3_holm_confirmatory",
            [
                "Hypothesis",
                "Contrast",
                "Delta_NDCG10",
                "Boot_95CI",
                "Cohens_d",
                "Wilcoxon_p",
                "Holm_p",
                "Reject_0.05",
            ],
            _p(tb3, 8),
            caption="Pre-registered confirmatory Holm-Bonferroni family tests (O12).",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B4: E2 controls
    tb4: list[list[Any]] = []
    if e2:
        for nm, val in (
            ("B6 (L+C+R)", e2["b6_summary"]["ndcg_10"]),
            ("C1 (within-query G shuffle x5)", e2["c1_mean_ndcg10"]),
            ("C1b (across-pool G shuffle x5)", e2["c1b_mean_ndcg10"]),
            ("B7 (L+C+R+G)", e2["b7_summary"]["ndcg_10"]),
        ):
            tb4.append([nm, val, round(val - e2["b6_summary"]["ndcg_10"], 6)])
    files.extend(
        _write_table(
            tables_dir,
            "T-B4_e2_controls",
            ["Condition", "NDCG@10", "Delta_vs_B6"],
            _p(tb4, 3),
            caption="E2 structural placebo controls C1 and C1b.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B5: E3 edge kinds
    tb5 = [
        [v["variant"], v["ndcg_10"], v["delta_vs_all"], v["ci_vs_all"], v["delta_vs_b6"]]
        for v in e3.get("variants", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B5_e3_edge_kinds",
            ["Variant", "NDCG@10", "Delta_vs_ALL", "CI_vs_ALL", "Delta_vs_B6"],
            _p(tb5, 5),
            caption="E3 leave-one-in / leave-one-out typed edge ablations.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B6: E4 degradation & resolvers
    tb6 = [
        [c["view"], c["ndcg_10"], c["mrr_rel1"], c["delta_vs_b6"], c["ci_vs_b6"]]
        for c in e4.get("conditions", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B6_e4_degradation",
            ["View_Condition", "NDCG@10", "MRR", "Delta_vs_B6", "CI_vs_B6"],
            _p(tb6, 5),
            caption="E4 edge degradation (0-60%) and cross-resolver sensitivity.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B7 & T-B8: E5 stratification
    tb7 = [
        [
            s["stratum"],
            s["n_queries"],
            s["mean_a"],
            s["mean_b"],
            s["mean_diff"],
            [s["ci_low"], s["ci_high"]],
        ]
        for s in e5.get("strata", [])
        if not s["stratum"].startswith("language=") and not s["stratum"].startswith("res_quality=")
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B7_e5_query_stratification",
            ["Stratum", "Queries", "B7_NDCG10", "B6_NDCG10", "Delta", "Boot_95CI"],
            _p(tb7, 6),
            caption="E5 stratification by identifier, multi-file, and question category (H2).",
            non_scientific_banner=non_scientific,
        )
    )
    tb8 = [
        [
            s["stratum"],
            s["n_queries"],
            s["mean_a"],
            s["mean_b"],
            s["mean_diff"],
            [s["ci_low"], s["ci_high"]],
        ]
        for s in e5.get("strata", [])
        if s["stratum"].startswith("language=") or s["stratum"].startswith("res_quality=")
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B8_e5_language_resolution",
            ["Stratum", "Queries", "B7_NDCG10", "B6_NDCG10", "Delta", "Boot_95CI"],
            _p(tb8, 6),
            caption="E5 stratification by language and resolution-quality tertiles.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B9: X2 feature grid
    tb9 = [
        [r["subset"], r["features_count"], r["ndcg_10"], r["mrr_rel1"], r["recall_10"]]
        for r in diag.get("X2_ablation_grid", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B9_x2_feature_grid",
            ["Subset", "Features", "NDCG@10", "MRR", "Recall@10"],
            _p(tb9, 5),
            caption="X2 8-subset feature-family ablation grid (L, C, R, G).",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B10: X3 LOLO
    tb10 = [
        [
            r["held_out_language"],
            r["held_out_repos"],
            r["eval_queries"],
            r["b6_ndcg10"],
            r["b7_ndcg10"],
            r["delta"],
        ]
        for r in diag.get("X3_lolo", [])
    ]
    files.extend(
        _write_table(
            tables_dir,
            "T-B10_x3_lolo",
            ["HeldOut_Language", "Repos", "Queries", "B6_NDCG10", "B7_NDCG10", "Delta"],
            _p(tb10, 6),
            caption="X3 leave-one-language-out cross-lingual generalization (>=3 repos).",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B11: E7 dense hybrid
    tb11: list[list[Any]] = []
    if e7.get("available"):
        tb11.append(
            ["B6d (B6+2 dense)", e7["b6d_summary"]["ndcg_10"], e7["b6d_summary"]["mrr_rel1"], "--"]
        )
        tb11.append(
            [
                "B8 (B7+2 dense)",
                e7["b8_summary"]["ndcg_10"],
                e7["b8_summary"]["mrr_rel1"],
                e7["b8_vs_b6d"]["mean_diff"],
            ]
        )
    files.extend(
        _write_table(
            tables_dir,
            "T-B11_e7_dense_hybrid",
            ["System", "NDCG@10", "MRR", "Delta_vs_B6d"],
            _p(tb11, 4),
            caption="E7 marginal graph value over L+C+R+2 pool dense features (B8 vs B6d).",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B12: E6 pooling ceiling & C2
    tb12: list[list[Any]] = []
    if e6:
        for k, v in e6.get("pool_recall_curve", {}).items():
            tb12.append([k, v, ""])
        tb12.append(["B7 end_to_end", e6["primary_end_to_end"]["ndcg_10"], ""])
        tb12.append(["B7 fixed_pool", e6["primary_fixed_pool"]["ndcg_10"], ""])
        if e6.get("c2_bm25only"):
            tb12.append(["C2 (bm25only pool)", e6["c2_bm25only"]["ndcg_10"], ""])
        if e6.get("unindexed_gold_gt30pct_repos"):
            tb12.append(
                ["flagged_gt30pct_unindexed", ",".join(e6["unindexed_gold_gt30pct_repos"]), ""]
            )
    files.extend(
        _write_table(
            tables_dir,
            "T-B12_e6_pooling_bounds",
            ["Metric_or_Condition", "Value", "Note"],
            _p(tb12, 3),
            caption="E6 pooling upper bounds, C2 BM25-only comparison, and unindexed sensitivity.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B13: X1 learners & X5 weak
    tb13: list[list[Any]] = [
        [r["learner"], r["b6_ndcg10"], r["b7_ndcg10"], r["delta_b7_b6"], r["b7_mrr1"], "human_cv"]
        for r in diag.get("X1_learners", [])
    ]
    x5 = diag.get("X5_weak_supervision") or {}
    if x5.get("available"):
        tb13.append(
            [
                "B7+weak_only (weak=true)",
                "--",
                x5["b7_with_weak"]["ndcg_10"],
                round(x5["b7_with_weak"]["ndcg_10"] - x5["b7_human_only"]["ndcg_10"], 6),
                x5["b7_with_weak"]["mrr_rel1"],
                "weak_augmented",
            ]
        )
    files.extend(
        _write_table(
            tables_dir,
            "T-B13_x1_x5_learners_weak",
            ["Learner_or_Regime", "B6_NDCG10", "B7_NDCG10", "Delta", "B7_MRR", "Scope"],
            _p(tb13, 6),
            caption="X1 learner family sensitivity and X5 weak-supervision check.",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B14: X6 importance
    tb14: list[list[Any]] = []
    imp = diag.get("X6_importance") or {}
    for fp in imp.get("grouped_family_permutation", []):
        tb14.append(["family_perm", fp["family"], fp["ndcg10_drop"], fp["permuted_ndcg10"]])
    for lg in imp.get("lgbm_gain_top15", [])[:10]:
        tb14.append(["lgbm_gain", lg["feature"], lg["gain"], ""])
    files.extend(
        _write_table(
            tables_dir,
            "T-B14_x6_feature_importance",
            ["Method", "Family_or_Feature", "Importance_or_Drop", "Detail"],
            _p(tb14, 4),
            caption="X6 grouped family permutation & tree gain (multicollinearity noted).",
            non_scientific_banner=non_scientific,
        )
    )

    # T-B15: E9 SWE-bench + X7 casebook
    tb15: list[list[Any]] = []
    if e9:
        tb15.append(
            [
                "E9_SWEbench",
                e9.get("status", ""),
                e9.get("qualified_repos_count", 0),
                e9.get("qualified_instances_count", 0),
                e9.get("b7_recall_10", "pending"),
            ]
        )
    for row in (diag.get("X7_casebook") or {}).get("top_10_improved", [])[:5]:
        tb15.append(["X7_win", row["qid"], row["repo"], row["b6_ndcg10"], row["b7_ndcg10"]])
    for row in (diag.get("X7_casebook") or {}).get("top_10_degraded", [])[:5]:
        tb15.append(["X7_loss", row["qid"], row["repo"], row["b6_ndcg10"], row["b7_ndcg10"]])
    files.extend(
        _write_table(
            tables_dir,
            "T-B15_e9_x7_transfer_casebook",
            ["Section", "ID_or_Status", "Repo_or_Repos", "Baseline", "Target_or_B7"],
            _p(tb15, 5),
            caption="E9 SWE-bench P2 transfer summary and X7 OOF win/loss casebook.",
            non_scientific_banner=non_scientific,
        )
    )

    # Figures
    files.extend(
        _generate_figures(res, figures_dir, has_data=has_data, non_scientific=non_scientific)
    )

    # FINDINGS markdown
    f_name = "FINDINGS_DEV.md" if non_scientific else "FINDINGS.md"
    f_path = base_dir / f_name
    banner = (
        "[DEV/SYNTHETIC — NON-SCIENTIFIC]"
        if non_scientific
        else ("(Pending Labels)" if pending_mode else "(RQ-B)")
    )
    stage_label = (
        "dev/plumbing"
        if non_scientific
        else ("pending_labels (awaiting --stage final)" if pending_mode else "final")
    )
    lines = [
        f"# RepoLens Phase 4 Findings {banner}",
        "",
        f"- **Stage**: `{stage_label}`",
        f"- **Splits SHA-256**: `{splits_doc.get('splits_sha256', 'unknown')}`",
        f"- **Feature Schema**: `{FEATURE_VERSION}` (`{feature_schema_hash()}`)",
        "",
    ]
    if pending_mode:
        lines.extend(
            [
                "> [!NOTE]",
                "> **Human QA labels (`bench/labels/final.jsonl`) are pending.** Main Phase 4 ",
                "> scientific tables remain `pending human labels` until Task F preconditions ",
                "> pass and `repolens exp final-test --final` + `--stage final` are run.",
                "",
            ]
        )
    else:
        holm_rows = e1.get("confirmatory_holm_family", [])
        lines.append("## Confirmatory Summary (`E1`)")
        lines.append(f"- Primary learner (`O10`): `{e1.get('primary_learner', 'unknown')}`")
        for h in holm_rows:
            lines.append(
                f"- `{h['hypothesis']}` ({h['system_a']} vs {h['system_b']}): "
                f"delta={h['mean_diff']} (95% CI [{h['ci_low']}, {h['ci_high']}]), "
                f"Cohen_d={h['cohens_d_repo']}, Holm_p={h['holm_wilcoxon_p']}"
            )
        pw = e1.get("power_diagnostic") or {}
        if pw:
            lines.append(f"- Power / MDE: `{pw.get('caution_message', '')}`")
        lines.append("")
    f_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    files.append(f_path)

    # MANIFEST.json with SHA-256 of every generated artifact
    manifest = {
        "stage": "dev" if non_scientific else "final",
        "non_scientific": non_scientific,
        "pending_labels": pending_mode,
        "splits_sha256": splits_doc.get("splits_sha256", ""),
        "feature_schema_hash": feature_schema_hash(),
        "artifacts": {
            str(p.relative_to(base_dir)).replace("\\", "/"): hashlib.sha256(
                p.read_bytes()
            ).hexdigest()
            for p in sorted(set(files))
            if p.is_file()
        },
    }
    m_path = base_dir / "MANIFEST.json"
    m_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    files.append(m_path)
    return files

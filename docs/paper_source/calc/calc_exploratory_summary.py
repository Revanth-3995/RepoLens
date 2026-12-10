"""Deterministic summarizer for EXPLORATORY/POST-HOC dev-cohort measurements.

Reads docs/paper_source/calc/raw/exploratory_dev_study.json (16 dev repos only;
no heldout, no TEST) and produces docs/paper_source/calc/out/exploratory_dev_summary.json
plus publication figures under docs/paper_source/calc/out/figures/.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

SEED = 20260101
N_BOOT = 2000

ROOT = Path(__file__).resolve().parents[3]
RAW_PATH = ROOT / "docs" / "paper_source" / "calc" / "raw" / "exploratory_dev_study.json"
OUT_DIR = ROOT / "docs" / "paper_source" / "calc" / "out"
FIG_DIR = OUT_DIR / "figures"
OUT_JSON = OUT_DIR / "exploratory_dev_summary.json"


def bootstrap_mean_ci(values: list[float], rng: np.random.Generator) -> dict[str, Any]:
    if not values:
        return {"n": 0}
    arr = np.asarray(values, dtype=float)
    n = len(arr)
    mean = float(np.mean(arr))
    med = float(np.median(arr))
    q25 = float(np.percentile(arr, 25))
    q75 = float(np.percentile(arr, 75))
    if n == 1:
        return {"n": 1, "mean": round(mean, 6), "median": round(med, 6), "ci_low": round(mean, 6), "ci_high": round(mean, 6), "q25": round(q25, 6), "q75": round(q75, 6)}
    idx = rng.integers(0, n, size=(N_BOOT, n))
    boots = np.mean(arr[idx], axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {
        "n": int(n),
        "mean": round(mean, 6),
        "median": round(med, 6),
        "ci_low": round(float(lo), 6),
        "ci_high": round(float(hi), 6),
        "q25": round(q25, 6),
        "q75": round(q75, 6),
    }


def summarize_pairwise_symbols(raw: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    rows = raw["symbols_pairwise_dev"]
    by_pair_all: dict[str, list[dict[str, float]]] = defaultdict(list)
    by_pair_lang: dict[str, dict[str, list[dict[str, float]]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        lang = r["language"]
        for pair_key, metrics in r["pairwise_tol3"].items():
            by_pair_all[pair_key].append(metrics)
            by_pair_lang[pair_key][lang].append(metrics)

    overall: dict[str, Any] = {}
    for pair_key, items in sorted(by_pair_all.items()):
        overall[pair_key] = {
            "jaccard": bootstrap_mean_ci([x["jaccard"] for x in items], rng),
            "prec_a_vs_b": bootstrap_mean_ci([x["prec_a_vs_b"] for x in items], rng),
            "rec_a_vs_b": bootstrap_mean_ci([x["rec_a_vs_b"] for x in items], rng),
            "total_matched": int(sum(x["matched"] for x in items)),
            "total_a": int(sum(x["n_a"] for x in items)),
            "total_b": int(sum(x["n_b"] for x in items)),
        }

    per_lang: dict[str, Any] = {}
    for pair_key, langs in sorted(by_pair_lang.items()):
        per_lang[pair_key] = {}
        for lang, items in sorted(langs.items()):
            per_lang[pair_key][lang] = {
                "n_repos": len(items),
                "mean_jaccard": round(float(np.mean([x["jaccard"] for x in items])), 6),
                "mean_prec_a_vs_b": round(float(np.mean([x["prec_a_vs_b"] for x in items])), 6),
                "mean_rec_a_vs_b": round(float(np.mean([x["rec_a_vs_b"] for x in items])), 6),
                "total_matched": int(sum(x["matched"] for x in items)),
                "total_a": int(sum(x["n_a"] for x in items)),
                "total_b": int(sum(x["n_b"] for x in items)),
            }

    # Tolerance sensitivity (tol0 vs tol1 vs tol3)
    tol_sens: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for bl, tols in r["repolens_tolerances"].items():
            for tname, m in tols.items():
                tol_sens[bl][tname].append(m["jaccard"])
    tol_summary = {
        bl: {tname: round(float(np.mean(vals)), 6) for tname, vals in sorted(tdict.items())}
        for bl, tdict in sorted(tol_sens.items())
    }

    return {
        "overall_tol3": overall,
        "by_language_tol3": per_lang,
        "repolens_tolerance_sensitivity": tol_summary,
        "ctags_raw_kinds_by_lang": raw["ctags_raw_kinds_by_lang"],
        "repolens_raw_kinds_by_lang": raw["repolens_raw_kinds_by_lang"],
    }


def summarize_output_volume(raw: dict[str, Any]) -> dict[str, Any]:
    rows = raw["output_volume_dev"]
    by_lang: dict[str, list[dict[str, Any]]] = defaultdict(list)
    tot_loc = 0
    tot_nodes = 0
    tot_edges = 0
    tot_by_kind: dict[str, int] = defaultdict(int)
    tot_by_status: dict[str, int] = defaultdict(int)
    for r in rows:
        by_lang[r["language"]].append(r)
        tot_loc += int(r["loc_code"])
        tot_nodes += int(r["nodes_total"])
        tot_edges += int(r["edges_total"])
        for k, v in r["edges_by_kind"].items():
            tot_by_kind[k] += int(v)
        for s, v in r["edges_by_status"].items():
            tot_by_status[s] += int(v)

    per_lang_out: dict[str, Any] = {}
    for lang, items in sorted(by_lang.items()):
        l_loc = sum(int(x["loc_code"]) for x in items)
        l_nodes = sum(int(x["nodes_total"]) for x in items)
        l_edges = sum(int(x["edges_total"]) for x in items)
        l_kinds: dict[str, int] = defaultdict(int)
        l_status: dict[str, int] = defaultdict(int)
        for x in items:
            for k, v in x["edges_by_kind"].items():
                l_kinds[k] += int(v)
            for s, v in x["edges_by_status"].items():
                l_status[s] += int(v)
        sem_edges = l_edges - l_kinds.get("contains", 0)
        per_lang_out[lang] = {
            "n_repos": len(items),
            "loc_code": l_loc,
            "nodes_total": l_nodes,
            "edges_total": l_edges,
            "nodes_per_kloc": round(l_nodes / (l_loc / 1000.0), 4),
            "edges_per_kloc": round(l_edges / (l_loc / 1000.0), 4),
            "semantic_edges_per_kloc": round(sem_edges / (l_loc / 1000.0), 4),
            "edges_by_kind": dict(sorted(l_kinds.items())),
            "edges_by_status": dict(sorted(l_status.items())),
        }

    sem_tot = tot_edges - tot_by_kind.get("contains", 0)
    return {
        "aggregate_16_dev": {
            "n_repos": len(rows),
            "loc_code": tot_loc,
            "nodes_total": tot_nodes,
            "edges_total": tot_edges,
            "nodes_per_kloc": round(tot_nodes / (tot_loc / 1000.0), 4),
            "edges_per_kloc": round(tot_edges / (tot_loc / 1000.0), 4),
            "semantic_edges_per_kloc": round(sem_tot / (tot_loc / 1000.0), 4),
            "edges_by_kind": dict(sorted(tot_by_kind.items())),
            "edges_by_status": dict(sorted(tot_by_status.items())),
        },
        "by_language": per_lang_out,
        "per_repo": rows,
    }


def summarize_call_resolution(raw: dict[str, Any]) -> dict[str, Any]:
    nv = raw["call_comparison_native_vs_naive_dev"]
    agg = nv["aggregate"]
    total = int(sum(agg.values()))
    native_res = (
        agg.get("both_resolved_same_dst", 0)
        + agg.get("both_resolved_diff_dst", 0)
        + agg.get("native_resolved_naive_ambiguous", 0)
        + agg.get("native_resolved_naive_unresolved", 0)
    )
    naive_res = (
        agg.get("both_resolved_same_dst", 0)
        + agg.get("both_resolved_diff_dst", 0)
        + agg.get("naive_resolved_native_ambiguous", 0)
        + agg.get("naive_resolved_native_dynamic", 0)
        + agg.get("naive_resolved_native_unresolved", 0)
    )
    exact_both = agg.get("both_resolved_same_dst", 0)
    diff_both = agg.get("both_resolved_diff_dst", 0)
    union_res = native_res + naive_res - exact_both - diff_both
    # Per-language aggregation
    lang_bd: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    lang_tot: dict[str, int] = defaultdict(int)
    for r in nv["per_repo"]:
        lang = r["language"]
        lang_tot[lang] += int(r["total_calls"])
        for k, v in r["breakdown"].items():
            lang_bd[lang][k] += int(v)
    per_lang = {}
    for lang, bd in sorted(lang_bd.items()):
        t = lang_tot[lang]
        same = bd.get("both_resolved_same_dst", 0)
        diff = bd.get("both_resolved_diff_dst", 0)
        nat_r = same + diff + bd.get("native_resolved_naive_ambiguous", 0) + bd.get("native_resolved_naive_unresolved", 0)
        nai_r = same + diff + bd.get("naive_resolved_native_ambiguous", 0) + bd.get("naive_resolved_native_dynamic", 0) + bd.get("naive_resolved_native_unresolved", 0)
        per_lang[lang] = {
            "total_calls": t,
            "native_resolved": nat_r,
            "naive_resolved": nai_r,
            "both_resolved_same_dst": same,
            "both_resolved_diff_dst": diff,
            "native_resolved_naive_ambiguous": bd.get("native_resolved_naive_ambiguous", 0),
            "native_resolved_naive_unresolved": bd.get("native_resolved_naive_unresolved", 0),
            "naive_resolved_native_unresolved": bd.get("naive_resolved_native_unresolved", 0),
            "naive_resolved_native_dynamic": bd.get("naive_resolved_native_dynamic", 0),
            "native_resolved_pct": round(100.0 * nat_r / t, 4),
            "naive_resolved_pct": round(100.0 * nai_r / t, 4),
        }

    return {
        "native_vs_naive_dev": {
            "total_calls": total,
            "aggregate_breakdown": agg,
            "native_resolved": native_res,
            "naive_resolved": naive_res,
            "both_resolved_same_dst": exact_both,
            "both_resolved_diff_dst": diff_both,
            "resolved_jaccard_same_dst": round(exact_both / float(union_res), 6) if union_res else 0.0,
            "native_resolved_naive_ambiguous": agg.get("native_resolved_naive_ambiguous", 0),
            "native_resolved_naive_unresolved": agg.get("native_resolved_naive_unresolved", 0),
            "naive_resolved_native_unresolved": agg.get("naive_resolved_native_unresolved", 0),
            "naive_resolved_native_dynamic": agg.get("naive_resolved_native_dynamic", 0),
            "by_language": per_lang,
            "per_repo": nv["per_repo"],
        },
        "native_vs_pycg_dev": raw["call_comparison_native_vs_pycg_dev"],
    }


def summarize_ranking_agreement(raw: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    static_rows = raw["ranking_agreement_static_file_ppr_dev"]
    static_out = {
        "n_repos": len(static_rows),
        "kendall": bootstrap_mean_ci([r["kendall"] for r in static_rows], rng),
        "spearman": bootstrap_mean_ci([r["spearman"] for r in static_rows], rng),
        "top5_overlap": bootstrap_mean_ci([r["top5_overlap"] for r in static_rows], rng),
        "top10_overlap": bootstrap_mean_ci([r["top10_overlap"] for r in static_rows], rng),
        "top20_overlap": bootstrap_mean_ci([r["top20_overlap"] for r in static_rows], rng),
        "per_repo": static_rows,
    }

    q_rows = raw["ranking_agreement_queries_dev"]
    pairs: dict[str, list[dict[str, float]]] = defaultdict(list)
    total_queries = 0
    for r in q_rows:
        qa = r["query_agreement"]
        if qa:
            first_pair = next(iter(qa.values()))
            total_queries += int(first_pair["n_queries"])
        for pkey, vals in qa.items():
            pairs[pkey].append(vals)

    q_summary: dict[str, Any] = {}
    for pkey, items in sorted(pairs.items()):
        q_summary[pkey] = {
            "n_repos": len(items),
            "total_queries": int(sum(x["n_queries"] for x in items)),
            "kendall": bootstrap_mean_ci([x["kendall"] for x in items], rng),
            "spearman": bootstrap_mean_ci([x["spearman"] for x in items], rng),
            "top5_overlap": bootstrap_mean_ci([x["top5_overlap"] for x in items], rng),
            "top10_overlap": bootstrap_mean_ci([x["top10_overlap"] for x in items], rng),
            "top20_overlap": bootstrap_mean_ci([x["top20_overlap"] for x in items], rng),
        }

    return {
        "static_file_ppr_repolens_vs_aider": static_out,
        "query_level_bm25f_graph_vs_aider": {
            "total_dev_queries": total_queries,
            "pairs": q_summary,
            "per_repo": q_rows,
        },
    }


def summarize_complexity_bland_altman(raw: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    ba = raw["complexity_bland_altman_dev"]
    per_repo = ba["per_repo"]
    by_tool: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_tool_lang: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in per_repo:
        by_tool[r["tool"]].append(r)
        by_tool_lang[r["tool"]][r["language"]].append(r)

    overall: dict[str, Any] = {}
    for tool, items in sorted(by_tool.items()):
        overall[tool] = {
            "n_repos": len(items),
            "total_matched_functions": int(sum(x["n_matched"] for x in items)),
            "mean_diff_rl_minus_bl": bootstrap_mean_ci([x["mean_diff_rl_minus_bl"] for x in items], rng),
            "mae": bootstrap_mean_ci([x["mae"] for x in items], rng),
            "spearman_rho": bootstrap_mean_ci([x["spearman_rho"] for x in items], rng),
            "exact_match_rate": bootstrap_mean_ci([x["exact_match_rate"] for x in items], rng),
            "loa_low_mean": round(float(np.mean([x["loa_low"] for x in items])), 4),
            "loa_high_mean": round(float(np.mean([x["loa_high"] for x in items])), 4),
            "pct_rl_gt_bl_mean": round(float(np.mean([x["pct_rl_gt_bl"] for x in items])), 6),
            "pct_rl_lt_bl_mean": round(float(np.mean([x["pct_rl_lt_bl"] for x in items])), 6),
        }

    per_lang: dict[str, Any] = {}
    for tool, langs in sorted(by_tool_lang.items()):
        per_lang[tool] = {}
        for lang, items in sorted(langs.items()):
            per_lang[tool][lang] = {
                "n_repos": len(items),
                "total_matched_functions": int(sum(x["n_matched"] for x in items)),
                "mean_diff_rl_minus_bl": round(float(np.mean([x["mean_diff_rl_minus_bl"] for x in items])), 4),
                "sd_diff_mean": round(float(np.mean([x["sd_diff"] for x in items])), 4),
                "loa_low_mean": round(float(np.mean([x["loa_low"] for x in items])), 4),
                "loa_high_mean": round(float(np.mean([x["loa_high"] for x in items])), 4),
                "mae_mean": round(float(np.mean([x["mae"] for x in items])), 4),
                "exact_match_mean": round(float(np.mean([x["exact_match_rate"] for x in items])), 6),
                "spearman_mean": round(float(np.mean([x["spearman_rho"] for x in items])), 6),
                "pct_rl_gt_bl_mean": round(float(np.mean([x["pct_rl_gt_bl"] for x in items])), 6),
                "pct_rl_lt_bl_mean": round(float(np.mean([x["pct_rl_lt_bl"] for x in items])), 6),
            }

    return {"overall": overall, "by_language": per_lang, "raw_summary": ba["summary"], "per_repo": per_repo}


def summarize_stage_timings(raw: dict[str, Any], rng: np.random.Generator) -> dict[str, Any]:
    rows = raw["stage_timings_dev"]
    stages = ["ingest", "parse", "graph_build", "metrics", "resolve", "store_write"]
    share_lists: dict[str, list[float]] = {s: [] for s in stages}
    ms_lists: dict[str, list[float]] = {s: [] for s in stages}
    other_shares: list[float] = []
    tot_by_stage: dict[str, float] = defaultdict(float)
    tot_all = 0.0
    for r in rows:
        tm = r["timings_ms"]
        t = float(tm["total"])
        tot_all += t
        s_sum = 0.0
        for s in stages:
            v = float(tm[s])
            tot_by_stage[s] += v
            ms_lists[s].append(v)
            share_lists[s].append(v / t)
            s_sum += v
        other_shares.append((t - s_sum) / t)

    summary_stages = {}
    for s in stages:
        st = bootstrap_mean_ci(share_lists[s], rng)
        mt = bootstrap_mean_ci(ms_lists[s], rng)
        summary_stages[s] = {
            "share_mean": st["mean"],
            "share_median": st["median"],
            "share_ci_low": st["ci_low"],
            "share_ci_high": st["ci_high"],
            "pooled_share": round(tot_by_stage[s] / tot_all, 6),
            "ms_median": mt["median"],
            "ms_mean": mt["mean"],
            "total_ms_sum": round(tot_by_stage[s], 3),
        }

    # Group into Phase 1 equivalent (ingest+parse+graph_build+metrics) vs resolve vs store_write
    p1_equiv = []
    parse_plus_graph = []
    for r in rows:
        tm = r["timings_ms"]
        t = float(tm["total"])
        p1_equiv.append((tm["ingest"] + tm["parse"] + tm["graph_build"] + tm["metrics"]) / t)
        parse_plus_graph.append((tm["ingest"] + tm["parse"] + tm["graph_build"]) / t)

    return {
        "n_repos": len(rows),
        "total_ms_sum": round(tot_all, 3),
        "stages": summary_stages,
        "overhead_unattributed_share_mean": round(float(np.mean(other_shares)), 6),
        "phase1_stages_share": bootstrap_mean_ci(p1_equiv, rng),
        "ingest_parse_graph_share": bootstrap_mean_ci(parse_plus_graph, rng),
        "per_repo": rows,
    }


def make_figures(out: dict[str, Any]) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    # F_C8: Symbol Jaccard heatmap by language (RepoLens vs 3 baselines + python_ast_oracle)
    lang_order = ["c", "cpp", "go", "java", "javascript", "python", "typescript"]
    baselines = ["tree_sitter_tags", "ctags", "ripgrep", "python_ast_oracle"]
    bl_labels = ["tree-sitter tags", "Universal Ctags", "ripgrep", "Python AST (Py only)"]
    mat = np.full((len(baselines), len(lang_order)), np.nan)
    by_lang = out["symbols_pairwise_dev"]["by_language_tol3"]
    for i, bl in enumerate(baselines):
        pkey = "__vs__".join(sorted([bl, "repolens"]))
        for j, lang in enumerate(lang_order):
            if pkey in by_lang and lang in by_lang[pkey]:
                mat[i, j] = by_lang[pkey][lang]["mean_jaccard"]

    fig, ax = plt.subplots(figsize=(8.6, 3.8), dpi=200)
    cmap = plt.get_cmap("YlGnBu").copy()
    cmap.set_bad(color="#eeeeee")
    im = ax.imshow(mat, cmap=cmap, vmin=0.0, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(lang_order)))
    ax.set_xticklabels([l.upper() if l in ("c", "cpp") else l.capitalize() for l in lang_order], fontsize=9)
    ax.set_yticks(range(len(bl_labels)))
    ax.set_yticklabels(bl_labels, fontsize=9)
    for i in range(len(baselines)):
        for j in range(len(lang_order)):
            v = mat[i, j]
            if np.isnan(v):
                ax.text(j, i, "N/A", ha="center", va="center", color="#666666", fontsize=8)
            else:
                ax.text(j, i, f"{v:.3f}", ha="center", va="center", color="white" if v > 0.65 else "#111111", fontsize=8.5, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.03)
    cbar.set_label("Mean Symbol Jaccard vs RepoLens (tol=3)", fontsize=9)
    ax.set_title("Exploratory Dev-Cohort Definition-Set Agreement (16 dev repos)", fontsize=10.5, pad=8)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "F_C8_dev_symbol_jaccard_heatmap.png")
    plt.close(fig)

    # F_C9: Stage Timing Amdahl Breakdown (16 dev repos)
    st = out["stage_timings_dev"]["stages"]
    stage_keys = ["ingest", "parse", "graph_build", "metrics", "resolve", "store_write"]
    stage_names = ["Ingest", "Parse (TS+AST)", "Graph Build", "Metrics", "Resolution", "SQLite Store"]
    shares = [st[k]["share_mean"] * 100.0 for k in stage_keys]
    cis_lo = [(st[k]["share_mean"] - st[k]["share_ci_low"]) * 100.0 for k in stage_keys]
    cis_hi = [(st[k]["share_ci_high"] - st[k]["share_mean"]) * 100.0 for k in stage_keys]

    fig, ax = plt.subplots(figsize=(7.8, 3.8), dpi=200)
    y = np.arange(len(stage_keys))
    colors = ["#4c78a8", "#54a24b", "#72b7b2", "#eeca3b", "#e45756", "#b279a2"]
    ax.barh(y, shares, xerr=[cis_lo, cis_hi], color=colors, edgecolor="#222222", linewidth=0.6, capsize=3)
    ax.set_yticks(y)
    ax.set_yticklabels(stage_names, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Mean Share of Total Indexing Time (%) with 95% Bootstrap CI", fontsize=9)
    ax.set_title("Amdahl Stage Decomposition Across 16 Dev Repositories (Exploratory)", fontsize=10.5)
    for i, val in enumerate(shares):
        ax.text(val + cis_hi[i] + 0.8, i, f"{val:.1f}%", va="center", fontsize=8.5)
    ax.set_xlim(0, max(shares) + 12)
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "F_C9_dev_stage_amdahl.png")
    plt.close(fig)


def main() -> None:
    with open(RAW_PATH, encoding="utf-8") as f:
        raw = json.load(f)

    rng = np.random.default_rng(SEED)
    out = {
        "exploratory_disclaimer": "POST-HOC / EXPLORATORY ON 16 eval_role=dev REPOS ONLY (no heldout, no TEST).",
        "seed": SEED,
        "n_boot": N_BOOT,
        "metadata": raw["metadata"],
        "symbols_pairwise_dev": summarize_pairwise_symbols(raw, rng),
        "output_volume_dev": summarize_output_volume(raw),
        "call_resolution_dev": summarize_call_resolution(raw),
        "ranking_agreement_dev": summarize_ranking_agreement(raw, rng),
        "complexity_bland_altman_dev": summarize_complexity_bland_altman(raw, rng),
        "stage_timings_dev": summarize_stage_timings(raw, rng),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    make_figures(out)
    print(f"Wrote {OUT_JSON}")


if __name__ == "__main__":
    main()

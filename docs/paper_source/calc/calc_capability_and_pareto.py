"""Deterministic Capability Coverage Index (CCI), 1000-seed weight sensitivity, Pareto frontiers, and comparative plots.

Reads:
  - results/phase2/raw/eval_efficiency_final.json
  - results/phase2/raw/eval_symbols_final.json
  - results/phase2/raw/eval_complexity_final.json
  - docs/paper_source/calc/out/efficiency_and_scaling.json (when available)
  - docs/paper_source/calc/raw/exploratory_dev_study.json (when available, optional for Fig C7)

Writes:
  - docs/paper_source/calc/out/capability_and_pareto.json
  - docs/paper_source/calc/out/figures/F_C1_capability_heatmap.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C2_pareto_cost_vs_capability.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C3_scaling_exponents.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C4_speed_ratio_forest.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C5_symbol_overlap_jaccard.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C6_retrieval_breakeven.{png,pdf}
  - docs/paper_source/calc/out/figures/F_C7_complexity_bland_altman_dev.{png,pdf}
"""

from __future__ import annotations

import json
import math
import random
import statistics
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

SEED = 20260101
N_WEIGHT_VECS = 1000
OUT_PATH = Path("docs/paper_source/calc/out/capability_and_pareto.json")
FIG_DIR = Path("docs/paper_source/calc/out/figures")

# Okabe-Ito palette
COLORS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#D55E00", "#56B4E9", "#333333", "#F0E442"]

# Dimensions D1..D9:
# D1 Representation, D2 RefResolution, D3 Ranking, D4 Evidence/Explanation,
# D5 Determinism/Repro, D6 Language/Honesty, D7 Incrementality, D8 QueryModel, D9 Offline/Openness
DIMENSIONS = [
    "D1_repr",
    "D2_resolve",
    "D3_rank",
    "D4_evidence",
    "D5_repro",
    "D6_lang_honesty",
    "D7_incremental",
    "D8_query",
    "D9_deploy",
]

# Scores in {0.0, 0.5, 1.0} grounded in tool docs and RepoLens verification.
# For tools not installed on this machine, cells reflect documented capabilities (marked NOT-RUN for measurements).
TOOL_MATRIX: dict[str, dict[str, float]] = {
    "ripgrep":             {"D1_repr": 0.0, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 0.5, "D9_deploy": 1.0},
    "universal_ctags":     {"D1_repr": 0.5, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 0.5, "D9_deploy": 1.0},
    "tree_sitter_tags":    {"D1_repr": 0.5, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 0.5, "D9_deploy": 1.0},
    "lizard":              {"D1_repr": 0.0, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 0.0, "D9_deploy": 1.0},
    "radon":               {"D1_repr": 0.0, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.0, "D7_incremental": 0.0, "D8_query": 0.0, "D9_deploy": 1.0},
    "pycg":                {"D1_repr": 0.5, "D2_resolve": 0.5, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.0, "D7_incremental": 0.0, "D8_query": 0.0, "D9_deploy": 0.5},
    "aider_style_repomap": {"D1_repr": 0.5, "D2_resolve": 0.5, "D3_rank": 0.5, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 0.5, "D9_deploy": 1.0},
    "scip_indexers":       {"D1_repr": 0.5, "D2_resolve": 1.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 0.5, "D9_deploy": 0.5},
    "semgrep":             {"D1_repr": 0.5, "D2_resolve": 0.5, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 1.0, "D9_deploy": 0.5},
    "codeql":              {"D1_repr": 1.0, "D2_resolve": 1.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 1.0, "D9_deploy": 0.0},
    "joern_cpg":           {"D1_repr": 1.0, "D2_resolve": 0.5, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.0, "D8_query": 1.0, "D9_deploy": 0.5},
    "understand_scitools": {"D1_repr": 1.0, "D2_resolve": 1.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 0.5, "D9_deploy": 0.0},
    "sourcetrail":         {"D1_repr": 1.0, "D2_resolve": 0.5, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 0.5, "D9_deploy": 0.5},
    "opengrok_zoekt":      {"D1_repr": 0.5, "D2_resolve": 0.0, "D3_rank": 0.5, "D4_evidence": 0.5, "D5_repro": 0.5, "D6_lang_honesty": 0.5, "D7_incremental": 0.5, "D8_query": 0.5, "D9_deploy": 0.5},
    "repolens_p1":         {"D1_repr": 1.0, "D2_resolve": 0.0, "D3_rank": 0.0, "D4_evidence": 0.5, "D5_repro": 1.0, "D6_lang_honesty": 1.0, "D7_incremental": 1.0, "D8_query": 0.5, "D9_deploy": 1.0},
    "repolens_full":       {"D1_repr": 1.0, "D2_resolve": 1.0, "D3_rank": 1.0, "D4_evidence": 1.0, "D5_repro": 1.0, "D6_lang_honesty": 1.0, "D7_incremental": 1.0, "D8_query": 1.0, "D9_deploy": 1.0},
}

# Capability-tier weight vector emphasizing core understanding dimensions (D1,D2,D3,D4=2.0, others=1.0)
PRIORITY_WEIGHTS: dict[str, float] = {
    "D1_repr": 2.0,
    "D2_resolve": 2.0,
    "D3_rank": 2.0,
    "D4_evidence": 2.0,
    "D5_repro": 1.0,
    "D6_lang_honesty": 1.0,
    "D7_incremental": 1.0,
    "D8_query": 1.0,
    "D9_deploy": 1.0,
}


def _cci(scores: dict[str, float], weights: dict[str, float]) -> float:
    num = sum(weights[d] * scores[d] for d in DIMENSIONS)
    den = sum(weights[d] for d in DIMENSIONS)
    return num / den if den > 0 else 0.0


def _pareto_frontier_min_cost_max_gain(points: list[dict[str, Any]], cost_key: str, gain_key: str) -> list[str]:
    """Return names of non-dominated tools minimizing cost_key and maximizing gain_key."""
    frontier: list[str] = []
    for p in points:
        dominated = False
        for q in points:
            if q["tool"] == p["tool"]:
                continue
            if q[cost_key] <= p[cost_key] and q[gain_key] >= p[gain_key]:
                if q[cost_key] < p[cost_key] or q[gain_key] > p[gain_key]:
                    dominated = True
                    break
        if not dominated:
            frontier.append(p["tool"])
    return sorted(frontier)


def _save(fig: Any, stem: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300, bbox_inches="tight")
    fig.savefig(FIG_DIR / f"{stem}.pdf", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    eff = json.loads(Path("results/phase2/raw/eval_efficiency_final.json").read_text(encoding="utf-8"))
    sym = json.loads(Path("results/phase2/raw/eval_symbols_final.json").read_text(encoding="utf-8"))
    ccn = json.loads(Path("results/phase2/raw/eval_complexity_final.json").read_text(encoding="utf-8"))
    eff_calc_p = Path("docs/paper_source/calc/out/efficiency_and_scaling.json")
    sym_calc_p = Path("docs/paper_source/calc/out/symbols_and_complexity.json")
    exp_dev_p = Path("docs/paper_source/calc/raw/exploratory_dev_study.json")

    eff_calc = json.loads(eff_calc_p.read_text(encoding="utf-8")) if eff_calc_p.is_file() else {}
    sym_calc = json.loads(sym_calc_p.read_text(encoding="utf-8")) if sym_calc_p.is_file() else {}
    exp_dev = json.loads(exp_dev_p.read_text(encoding="utf-8")) if exp_dev_p.is_file() else {}

    # 1. Equal-weight & priority-weight CCI + 1000-seed Dirichlet(1,...,1) weight sensitivity
    equal_w = {d: 1.0 for d in DIMENSIONS}
    tools = list(TOOL_MATRIX.keys())
    equal_cci = {t: round(_cci(TOOL_MATRIX[t], equal_w), 4) for t in tools}
    prio_cci = {t: round(_cci(TOOL_MATRIX[t], PRIORITY_WEIGHTS), 4) for t in tools}

    rng = random.Random(SEED)
    ranks_by_tool: dict[str, list[int]] = {t: [] for t in tools}
    ccis_by_tool: dict[str, list[float]] = {t: [] for t in tools}
    rank_rhos: list[float] = []
    eq_order = [equal_cci[t] for t in tools]

    for _ in range(N_WEIGHT_VECS):
        # Exp(1) draws normalized -> uniform on simplex (Dirichlet(1,...,1))
        raw_w = [-math.log(max(1e-12, rng.random())) for _ in DIMENSIONS]
        s_w = sum(raw_w)
        w_vec = {d: raw_w[i] / s_w for i, d in enumerate(DIMENSIONS)}
        cur_cci = {t: _cci(TOOL_MATRIX[t], w_vec) for t in tools}
        ordered = sorted(tools, key=lambda t: (-cur_cci[t], t))
        for rk, t in enumerate(ordered, start=1):
            ranks_by_tool[t].append(rk)
            ccis_by_tool[t].append(cur_cci[t])
        rho, _ = spearmanr(eq_order, [cur_cci[t] for t in tools])
        if not math.isnan(float(rho)):
            rank_rhos.append(float(rho))

    cci_summary: list[dict[str, Any]] = []
    for t in sorted(tools, key=lambda x: (-equal_cci[x], x)):
        rks = sorted(ranks_by_tool[t])
        cs = sorted(ccis_by_tool[t])
        # Count active/partial capabilities (score > 0) and full capabilities (score == 1)
        n_active = sum(1 for d in DIMENSIONS if TOOL_MATRIX[t][d] > 0)
        n_full = sum(1 for d in DIMENSIONS if TOOL_MATRIX[t][d] == 1.0)
        cci_summary.append(
            {
                "tool": t,
                "cci_equal": equal_cci[t],
                "cci_priority": prio_cci[t],
                "cci_mc_mean": round(statistics.mean(cs), 4),
                "cci_mc_p05": round(cs[int(0.05 * len(cs))], 4),
                "cci_mc_p95": round(cs[int(0.95 * len(cs))], 4),
                "rank_mc_mean": round(statistics.mean(rks), 2),
                "rank_mc_median": statistics.median(rks),
                "rank_mc_min": rks[0],
                "rank_mc_max": rks[-1],
                "n_dims_nonzero": n_active,
                "n_dims_full": n_full,
            }
        )

    # 2. Capability-normalized cost & Pareto frontiers over measured tools
    rows = eff["per_repo"]
    med_wall_rl_full = statistics.median(float(r["median_wall_ms"]) for r in rows)
    med_wall_rl_p1 = statistics.median(float(r["phase1_wall_ms"]) for r in rows)

    measured_points: list[dict[str, Any]] = [
        {
            "tool": "repolens_full",
            "subset": "42 all",
            "median_wall_ms": round(med_wall_rl_full, 2),
            "cci_equal": equal_cci["repolens_full"],
            "n_dims_nonzero": sum(1 for d in DIMENSIONS if TOOL_MATRIX["repolens_full"][d] > 0),
            "ms_per_cci": round(med_wall_rl_full / equal_cci["repolens_full"], 2),
            "ms_per_cap": round(med_wall_rl_full / 9.0, 2),
        },
        {
            "tool": "repolens_p1",
            "subset": "42 all",
            "median_wall_ms": round(med_wall_rl_p1, 2),
            "cci_equal": equal_cci["repolens_p1"],
            "n_dims_nonzero": sum(1 for d in DIMENSIONS if TOOL_MATRIX["repolens_p1"][d] > 0),
            "ms_per_cci": round(med_wall_rl_p1 / equal_cci["repolens_p1"], 2),
            "ms_per_cap": round(med_wall_rl_p1 / 6.0, 2),
        },
    ]
    map_to_matrix = {
        "ripgrep": "ripgrep",
        "ctags": "universal_ctags",
        "tree_sitter_tags": "tree_sitter_tags",
        "lizard": "lizard",
        "radon": "radon",
        "aider_style": "aider_style_repomap",
        "pycg": "pycg",
    }
    for bn, mkey in map_to_matrix.items():
        vals = [
            float(r["baselines"][bn]["wall_ms"])
            for r in rows
            if bn in r.get("baselines", {})
            and r["baselines"][bn].get("available")
            and not r["baselines"][bn].get("failed")
        ]
        if not vals:
            continue
        mw = statistics.median(vals)
        nz = sum(1 for d in DIMENSIONS if TOOL_MATRIX[mkey][d] > 0)
        measured_points.append(
            {
                "tool": bn,
                "subset": f"{len(vals)} matched",
                "median_wall_ms": round(mw, 2),
                "cci_equal": equal_cci[mkey],
                "n_dims_nonzero": nz,
                "ms_per_cci": round(mw / equal_cci[mkey], 2),
                "ms_per_cap": round(mw / max(1, nz), 2),
            }
        )

    # Full 42-repo Pareto (excluding python-only radon/pycg for apples-to-apples corpus scope, plus all-tool Pareto)
    all42_points = [p for p in measured_points if p["tool"] not in ("radon", "pycg")]
    pareto_42 = _pareto_frontier_min_cost_max_gain(all42_points, "median_wall_ms", "cci_equal")
    pareto_all = _pareto_frontier_min_cost_max_gain(measured_points, "median_wall_ms", "cci_equal")

    # Symbol agreement Pareto (42-repo symbol tools vs python_ast_oracle/ctags/ts_tags)
    sym_tools_summary = sym["summary_tools"]
    sym_pareto_pts: list[dict[str, Any]] = []
    for bn in ("ripgrep", "ctags", "tree_sitter_tags"):
        mw = next(p["median_wall_ms"] for p in measured_points if p["tool"] == bn)
        cov = float(sym_tools_summary[bn]["baseline_coverage_of_repolens"])
        sym_pareto_pts.append({"tool": bn, "median_wall_ms": mw, "agreement_vs_rl": round(cov, 4)})
    sym_pareto_pts.append({"tool": "repolens_p1", "median_wall_ms": round(med_wall_rl_p1, 2), "agreement_vs_rl": 1.0})
    pareto_sym = _pareto_frontier_min_cost_max_gain(sym_pareto_pts, "median_wall_ms", "agreement_vs_rl")

    # --- GENERATE FIGURES ---
    # F_C1: Capability Heatmap
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    ordered_tools = [x["tool"] for x in cci_summary]
    mat = [[TOOL_MATRIX[t][d] for d in DIMENSIONS] for t in ordered_tools]
    im = ax.imshow(mat, aspect="auto", cmap="YlGnBu", vmin=0.0, vmax=1.0)
    ax.set_xticks(range(len(DIMENSIONS)))
    ax.set_xticklabels([d.replace("_", "\n") for d in DIMENSIONS], fontsize=8)
    ax.set_yticks(range(len(ordered_tools)))
    ax.set_yticklabels([f"{t} ({equal_cci[t]:.2f})" for t in ordered_tools], fontsize=8)
    for i in range(len(ordered_tools)):
        for j in range(len(DIMENSIONS)):
            val = mat[i][j]
            sym_ch = "●" if val == 1.0 else ("◐" if val == 0.5 else "○")
            ax.text(j, i, sym_ch, ha="center", va="center", color=("white" if val >= 0.8 else "black"), fontsize=9)
    ax.set_title("Capability Matrix (D1–D9) and Equal-Weight CCI(t)")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    _save(fig, "F_C1_capability_heatmap")

    # F_C2: Pareto Cost vs Capability
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for p in measured_points:
        is_p = p["tool"] in pareto_42
        ax.scatter(
            p["median_wall_ms"],
            p["cci_equal"],
            s=80 if is_p else 45,
            marker="D" if is_p else "o",
            color=COLORS[0] if "repolens" in p["tool"] else (COLORS[2] if is_p else COLORS[6]),
            zorder=4 if is_p else 3,
        )
        ax.annotate(p["tool"], (p["median_wall_ms"], p["cci_equal"]), textcoords="offset points", xytext=(6, 4), fontsize=8)
    p42_sorted = sorted((p for p in all42_points if p["tool"] in pareto_42), key=lambda x: x["median_wall_ms"])
    ax.plot([p["median_wall_ms"] for p in p42_sorted], [p["cci_equal"] for p in p42_sorted], "--", color=COLORS[2], alpha=0.7, label="42-repo Pareto frontier")
    ax.set_xscale("log")
    ax.set_xlabel("Median Wall Time ms (log scale)")
    ax.set_ylabel("Capability Coverage Index CCI(t)")
    ax.set_title("Cost vs. Capability Coverage (Measured Offline Tools)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    _save(fig, "F_C2_pareto_cost_vs_capability")

    # F_C3: Scaling Exponents (from eff_calc)
    if eff_calc:
        sc = eff_calc["scaling_log10_regressions"]
        keys = [
            ("ripgrep_wall_vs_loc_code", "ripgrep"),
            ("ctags_wall_vs_loc_code", "ctags"),
            ("tree_sitter_tags_wall_vs_loc_code", "ts_tags"),
            ("lizard_wall_vs_loc_code", "lizard"),
            ("aider_style_wall_vs_loc_code", "aider_style"),
            ("repolens_p1_wall_vs_loc_code", "RepoLens P1"),
            ("repolens_full_wall_vs_loc_code", "RepoLens Full"),
        ]
        fig, ax = plt.subplots(figsize=(7.0, 4.0))
        y_pos = list(range(len(keys)))
        bs = [sc[k]["exponent_b"] for k, _ in keys]
        lo = [sc[k]["exponent_b"] - sc[k]["b_ci_low"] for k, _ in keys]
        hi = [sc[k]["b_ci_high"] - sc[k]["exponent_b"] for k, _ in keys]
        ax.errorbar(bs, y_pos, xerr=[lo, hi], fmt="o", color=COLORS[0], ecolor=COLORS[6], capsize=4)
        ax.axvline(1.0, linestyle="--", color=COLORS[4], alpha=0.7, label="Linear scaling (b = 1.0)")
        ax.set_yticks(y_pos)
        ax.set_yticklabels([f"{lbl} (R²={sc[k]['r2']:.2f})" for k, lbl in keys], fontsize=8)
        ax.set_xlabel("OLS Scaling Exponent b in log10(t) = a + b log10(LOC_code)")
        ax.set_title("Empirical Size-Scaling Exponents with 95% CIs")
        ax.grid(True, axis="x", alpha=0.3)
        ax.legend(fontsize=8)
        _save(fig, "F_C3_scaling_exponents")

    # F_C4: Speed Ratio Forest Plot
    if eff_calc:
        mr = eff_calc["matched_pair_ratios_bootstrap_95ci"]
        items = [
            ("ripgrep", "vs ripgrep (Full / rg)"),
            ("ctags", "vs ctags (Full / ctags)"),
            ("tree_sitter_tags", "vs ts_tags (Full / ts)"),
            ("lizard", "vs lizard (Full / lizard)"),
            ("aider_style", "vs aider_style (Full / aider)"),
            ("radon", "vs radon (Full / radon, Py=7)"),
            ("pycg", "vs pycg (Full / pycg, Py=2)"),
        ]
        fig, ax = plt.subplots(figsize=(7.2, 4.0))
        ys = list(range(len(items)))
        meds = [mr[k]["rl_full_over_tool"]["median"] for k, _ in items]
        los = [mr[k]["rl_full_over_tool"]["median"] - mr[k]["rl_full_over_tool"]["ci_low"] for k, _ in items]
        his = [mr[k]["rl_full_over_tool"]["ci_high"] - mr[k]["rl_full_over_tool"]["median"] for k, _ in items]
        ax.errorbar(meds, ys, xerr=[los, his], fmt="s", color=COLORS[1], ecolor=COLORS[6], capsize=4)
        ax.axvline(1.0, linestyle="--", color=COLORS[2], alpha=0.8, label="Parity (1.0x)")
        ax.set_xscale("log")
        ax.set_yticks(ys)
        ax.set_yticklabels([lbl for _, lbl in items], fontsize=8)
        ax.set_xlabel("Median Wall-Time Ratio (RepoLens Full / Tool, log scale, 95% Bootstrap CI)")
        ax.set_title("Matched-Pair Wall-Time Ratios Across Offline Baselines")
        ax.grid(True, axis="x", alpha=0.3)
        ax.legend(fontsize=8)
        _save(fig, "F_C4_speed_ratio_forest")

    # F_C5: Symbol Jaccard Heatmap by Language
    if sym_calc:
        sbl = sym_calc["symbol_parity_by_language_ci"]
        langs = ["c", "cpp", "go", "java", "javascript", "python", "typescript"]
        tlist = ["tree_sitter_tags", "ctags", "ripgrep"]
        fig, ax = plt.subplots(figsize=(6.8, 4.2))
        jmat = [[sbl[t][lg]["jaccard"]["value"] for lg in langs] for t in tlist]
        im = ax.imshow(jmat, cmap="viridis", vmin=0.0, vmax=1.0, aspect="auto")
        ax.set_xticks(range(len(langs)))
        ax.set_xticklabels(langs, fontsize=8)
        ax.set_yticks(range(len(tlist)))
        ax.set_yticklabels(tlist, fontsize=8)
        for i in range(len(tlist)):
            for j in range(len(langs)):
                v = jmat[i][j]
                ax.text(j, i, f"{v:.3f}", ha="center", va="center", color=("black" if v > 0.6 else "white"), fontsize=8)
        ax.set_title("Definition-Set Jaccard Overlap: RepoLens vs. Baselines (42 Repos)")
        fig.colorbar(im, ax=ax, fraction=0.03, pad=0.03)
        _save(fig, "F_C5_symbol_overlap_jaccard")

    # F_C6: Retrieval Break-Even Q* Plot
    if eff_calc:
        be = eff_calc["retrieval_efficiency_and_breakeven"]["breakeven_queries_vs_ripgrep"]
        syss = ["B1", "B2", "B3", "B0", "B4a", "B4"]
        fig, ax = plt.subplots(figsize=(7.0, 4.0))
        x = list(range(len(syss)))
        meds_p2 = [be[s]["q_star_full_p2_plus_bm25"]["median"] for s in syss]
        lo_p2 = [be[s]["q_star_full_p2_plus_bm25"]["median"] - be[s]["q_star_full_p2_plus_bm25"]["ci_low"] for s in syss]
        hi_p2 = [be[s]["q_star_full_p2_plus_bm25"]["ci_high"] - be[s]["q_star_full_p2_plus_bm25"]["median"] for s in syss]
        meds_p1 = [be[s]["q_star_p1_plus_bm25"]["median"] for s in syss]
        ax.bar([i - 0.18 for i in x], meds_p1, width=0.35, label="RepoLens P1 + BM25F build", color=COLORS[5])
        ax.bar([i + 0.18 for i in x], meds_p2, width=0.35, yerr=[lo_p2, hi_p2], capsize=3, label="RepoLens Full + BM25F build (95% CI)", color=COLORS[0])
        ax.set_xticks(x)
        ax.set_xticklabels(syss)
        ax.set_ylabel("Break-Even Queries Q* vs. ripgrep Scan")
        ax.set_title("Query Break-Even Threshold Q* Across 22 TRAINVAL Repositories")
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(fontsize=8)
        _save(fig, "F_C6_retrieval_breakeven")

    # F_C7: Complexity Bland-Altman Summary on 16 Dev Repos (EXPLORATORY)
    if exp_dev and "complexity_bland_altman_dev" in exp_dev:
        l_by_lg = exp_dev["complexity_bland_altman_dev"]["summary"]["lizard_by_language"]
        langs = sorted(l_by_lg.keys())
        fig, ax = plt.subplots(figsize=(7.0, 4.0))
        x = list(range(len(langs)))
        means = [l_by_lg[lg]["mean_diff"] for lg in langs]
        lows = [l_by_lg[lg]["mean_diff"] - l_by_lg[lg]["loa_low"] for lg in langs]
        highs = [l_by_lg[lg]["loa_high"] - l_by_lg[lg]["mean_diff"] for lg in langs]
        ax.errorbar(x, means, yerr=[lows, highs], fmt="o", color=COLORS[4], ecolor=COLORS[6], capsize=4, label="Mean Bias ± 95% LoA (RL - Lizard)")
        ax.axhline(0.0, linestyle="--", color=COLORS[2], alpha=0.7)
        ax.set_xticks(x)
        ax.set_xticklabels(langs)
        ax.set_ylabel("CCN Difference (RepoLens - Lizard)")
        ax.set_title("[EXPLORATORY dev=16] Bland-Altman Bias & 95% Limits of Agreement vs. Lizard")
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend(fontsize=8)
        _save(fig, "F_C7_complexity_bland_altman_dev")

    payload = {
        "source_inputs": [
            "results/phase2/raw/eval_efficiency_final.json",
            "results/phase2/raw/eval_symbols_final.json",
            "results/phase2/raw/eval_complexity_final.json",
        ],
        "seed": SEED,
        "n_weight_vectors": N_WEIGHT_VECS,
        "dimensions": DIMENSIONS,
        "priority_weights": PRIORITY_WEIGHTS,
        "tool_matrix": TOOL_MATRIX,
        "cci_and_sensitivity": {
            "tools": cci_summary,
            "spearman_rank_vs_equal_mean": round(statistics.mean(rank_rhos), 4),
            "spearman_rank_vs_equal_min": round(min(rank_rhos), 4),
            "spearman_rank_vs_equal_p05": round(sorted(rank_rhos)[int(0.05 * len(rank_rhos))], 4),
        },
        "measured_pareto_capability": {
            "points": measured_points,
            "pareto_frontier_42_repos": pareto_42,
            "pareto_frontier_all_measured": pareto_all,
        },
        "measured_pareto_symbol_agreement": {
            "points": sym_pareto_pts,
            "pareto_frontier": pareto_sym,
        },
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()

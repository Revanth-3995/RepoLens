"""Generate Fig. 2: 42-Repo Log-Log Scaling & Query Break-Even Amortization Chart."""
from __future__ import annotations

import json
import math
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "data" / "phase2_42repo_bundle.json"
OUT = ROOT / "figures" / "fig2_scaling_breakeven.png"


def main():
    d = json.loads(BUNDLE.read_text(encoding="utf-8"))
    pts = d["repo_scaling_points"]
    ceff = d["calc_eff"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.85), dpi=300)

    # Panel (a): Log-log indexing wall time vs code LOC across 42 repositories
    locs = np.array([p["loc_code"] for p in pts], dtype=float)
    series = [
        ("repolens_ms", "RepoLens Full (b=1.15)", "#1D4ED8", "o", 2.0, 0.90),
        ("lizard_ms", "lizard 1.26", "#D97706", "^", 1.5, 0.72),
        ("tree_sitter_ms", "tree-sitter tags", "#0F766E", "s", 1.5, 0.72),
        ("ctags_ms", "Universal Ctags 6.1", "#7C3AED", "D", 1.5, 0.72),
        ("ripgrep_ms", "ripgrep 16.0", "#DC2626", "v", 1.6, 0.72),
    ]
    x_grid = np.geomspace(locs.min() * 0.85, locs.max() * 1.15, 100)
    for key, label, col, mkr, lw, al in series:
        ys = np.array([p[key] for p in pts], dtype=float)
        mask = np.isfinite(ys) & (ys > 0)
        lx = np.log10(locs[mask])
        ly = np.log10(ys[mask])
        slope, intercept = np.polyfit(lx, ly, 1)
        ax1.scatter(locs[mask] / 1000.0, ys[mask] / 1000.0, s=18, color=col, marker=mkr, alpha=0.55, edgecolors="none")
        ax1.plot(x_grid / 1000.0, (10 ** (intercept + slope * np.log10(x_grid))) / 1000.0,
                 color=col, linewidth=lw, alpha=al, label=f"{label}")

    ax1.set_xscale("log")
    ax1.set_yscale("log")
    ax1.set_xlabel("Repository Size (KLOC, log scale)", fontsize=9.5, fontweight="bold")
    ax1.set_ylabel("Indexing / Scan Wall Time (s, log scale)", fontsize=9.5, fontweight="bold")
    ax1.set_title("(a) Wall-Time Scaling Across 42 Repositories (2.60M LOC)", fontsize=9.8, fontweight="bold", pad=6)
    ax1.grid(True, which="major", linestyle=":", linewidth=0.6, alpha=0.65)
    ax1.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.92, borderpad=0.35)
    ax1.tick_params(labelsize=8.5)

    # Panel (b): Break-Even Query Amortization Curve (Cumulative seconds vs queries Q)
    qs = np.linspace(0, 35, 200)
    ro = ceff["repolens_overall_42"]
    rb = ceff["retrieval_efficiency_and_breakeven"]
    lats = rb["summary_latencies_ms"]
    bq = rb["breakeven_queries_vs_ripgrep"]["B2"]

    t_full_idx = ro["median_wall_ms"]["median"] / 1000.0
    t_p1_idx = ro["phase1_wall_ms"]["median"] / 1000.0
    t_b2_q = lats["B2"]["p50_ms"] / 1000.0
    t_rg_q = lats["ripgrep_cli"]["p50_ms"] / 1000.0
    qstar_full = bq["q_star_full_p2_plus_bm25"]["median"]
    qstar_p1 = bq["q_star_p1_plus_bm25"]["median"]

    y_rg = qs * t_rg_q
    y_full = t_full_idx + qs * t_b2_q
    y_p1 = t_p1_idx + qs * t_b2_q

    ax2.plot(qs, y_rg, color="#DC2626", linewidth=2.1, linestyle="-", label=f"Repeated ripgrep ({t_rg_q*1000:.1f} ms/q)")
    ax2.plot(qs, y_full, color="#1D4ED8", linewidth=2.1, label=f"RepoLens Full + BM25F ({t_b2_q*1000:.2f} ms/q)")
    ax2.plot(qs, y_p1, color="#0F766E", linewidth=1.8, linestyle="--", label="RepoLens Phase-1 + BM25F")

    # Annotate exact intersection points using line-intersection of plotted curves
    q_cross_full = t_full_idx / (t_rg_q - t_b2_q)
    q_cross_p1 = t_p1_idx / (t_rg_q - t_b2_q)
    ax2.scatter([q_cross_full], [q_cross_full * t_rg_q], color="#1D4ED8", s=48, zorder=6)
    ax2.scatter([q_cross_p1], [q_cross_p1 * t_rg_q], color="#0F766E", s=44, zorder=6)
    ax2.annotate(f"Corpus median cross: {q_cross_full:.1f}\nPaired 22-repo Q* = {qstar_full:.1f} [8.0, 29.4]",
                 xy=(q_cross_full, q_cross_full * t_rg_q),
                 xytext=(14.6, 4.45),
                 arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.1),
                 fontsize=7.6, fontweight="bold", color="#1E3A8A",
                 bbox=dict(boxstyle="round,pad=0.25", fc="#EFF6FF", ec="#93C5FD"))
    ax2.annotate(f"Phase-1 cross: {q_cross_p1:.1f} (paired Q*={qstar_p1:.1f})",
                 xy=(q_cross_p1, q_cross_p1 * t_rg_q),
                 xytext=(9.4, 0.78),
                 arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.0),
                 fontsize=7.4, color="#0F766E")

    # Subtle inset text on Amdahl shares (dev subset)
    ax2.text(0.97, 0.04,
             "Stage share (dev): Ingest 43.0% | SQLite 19.9% | Resolve 18.3% | Parse 6.8%",
             transform=ax2.transAxes, ha="right", va="bottom",
             fontsize=6.9, color="#334155",
             bbox=dict(boxstyle="round,pad=0.22", fc="#F1F5F9", ec="#CBD5E1"))

    ax2.set_xlim(0, 35)
    ax2.set_ylim(0, 6.2)
    ax2.set_xlabel("Interactive Search Queries in Session (Q)", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("Cumulative Session Wall Time (s)", fontsize=9.5, fontweight="bold")
    ax2.set_title("(b) Indexing Amortization vs. Repeated Lexical Scans", fontsize=9.8, fontweight="bold", pad=6)
    ax2.grid(True, linestyle=":", linewidth=0.6, alpha=0.65)
    ax2.legend(loc="upper left", fontsize=7.6, frameon=True, framealpha=0.92, borderpad=0.35)
    ax2.tick_params(labelsize=8.5)

    plt.tight_layout(w_pad=2.0)
    fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("Saved Fig. 2:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

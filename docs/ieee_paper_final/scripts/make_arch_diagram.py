"""Generate publication-quality IEEE architecture diagram (Fig. 1) from verified source architecture."""
from __future__ import annotations

import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = pathlib.Path(__file__).resolve().parents[1] / "figures" / "fig1_architecture.png"
OUT.parent.mkdir(parents=True, exist_ok=True)


def box(ax, x, y, w, h, title, sub="", fc="#F4F6F9", ec="#2B4162", lw=1.3, title_c="#101828", sub_c="#475467", dashed=False):
    ls = "--" if dashed else "-"
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.06,rounding_size=0.14",
        facecolor=fc, edgecolor=ec, linewidth=lw, linestyle=ls, zorder=3
    )
    ax.add_patch(p)
    if sub:
        ax.text(x + w / 2, y + h * 0.68, title, ha="center", va="center",
                fontsize=8.6, fontweight="bold", color=title_c, family="DejaVu Sans", zorder=4)
        ax.text(x + w / 2, y + h * 0.30, sub, ha="center", va="center",
                fontsize=7.1, color=sub_c, family="DejaVu Sans", linespacing=1.28, zorder=4)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=8.6, fontweight="bold", color=title_c, family="DejaVu Sans", zorder=4)


def arrow(ax, x1, y1, x2, y2, color="#344054", dashed=False, lw=1.3):
    ls = "--" if dashed else "-"
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>,head_width=3.6,head_length=5.2",
                        linewidth=lw, linestyle=ls, color=color, zorder=5)
    ax.add_patch(a)


def main():
    fig, ax = plt.subplots(figsize=(10.6, 4.75), dpi=300)
    ax.set_xlim(0, 14.0)
    ax.set_ylim(0, 6.2)
    ax.axis("off")

    # Background Zone Containers with clean bus channel between y=2.95 and y=3.30
    z1 = FancyBboxPatch((0.20, 3.40), 13.60, 2.55, boxstyle="round,pad=0.06,rounding_size=0.18",
                        facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=1.2, zorder=1)
    z2 = FancyBboxPatch((0.20, 0.20), 9.65, 2.65, boxstyle="round,pad=0.06,rounding_size=0.18",
                        facecolor="#F2F9F9", edgecolor="#84B6B9", linewidth=1.2, zorder=1)
    z3 = FancyBboxPatch((10.08, 0.20), 3.72, 2.65, boxstyle="round,pad=0.06,rounding_size=0.18",
                        facecolor="#FFF8F3", edgecolor="#E2A885", linewidth=1.2, zorder=1)
    ax.add_patch(z1)
    ax.add_patch(z2)
    ax.add_patch(z3)

    ax.text(0.42, 5.74, "(a) Deterministic Offline Ingestion, Parsing & Epistemic Graph Construction (Zero Code Execution)",
            fontsize=8.8, fontweight="bold", color="#1E293B", family="DejaVu Sans")
    ax.text(0.42, 2.63, "(b) Graph-Grounded Reasoning, Hybrid Retrieval & Change-Impact Engines",
            fontsize=8.8, fontweight="bold", color="#0F4C5C", family="DejaVu Sans",
            bbox=dict(boxstyle="round,pad=0.15", fc="#F2F9F9", ec="none"), zorder=6)
    ax.text(10.28, 2.63, "(c) Studio & Optional Local AI",
            fontsize=8.8, fontweight="bold", color="#9A3412", family="DejaVu Sans")

    # Zone (a) pipeline nodes
    box(ax, 0.42, 4.35, 2.15, 1.05, "1. Repository Intake", "Walk, .gitignore, SHA-256\n7 langs + Tier-0 text", fc="#FFFFFF", ec="#3B82F6")
    box(ax, 2.98, 4.35, 2.38, 1.05, "2. Polyglot Parsing", "Tree-sitter 0.25.2 + Py ast\nC/C++ macro retry + cache", fc="#FFFFFF", ec="#3B82F6")
    box(ax, 5.78, 4.35, 2.38, 1.05, "3. Static Resolution", "C3 MRO, CHA, ts/go/clang\nMcCabe CCN + Test Links", fc="#FFFFFF", ec="#2563EB")
    box(ax, 8.58, 4.35, 2.62, 1.05, "4. Epistemic GraphIR", "G = (V, E, \u03ba, \u03c3, \u03c0)\n\u03c3 \u2208 {resolved, ambig, unres, dyn}", fc="#EFF6FF", ec="#1D4ED8", lw=1.6)
    box(ax, 11.62, 4.35, 1.96, 1.05, "5. SQLite WAL Store", "Content-addressed IDs\nCanonical graph_hash (v3)", fc="#DBEAFE", ec="#1E40AF", lw=1.6)

    arrow(ax, 2.63, 4.88, 2.92, 4.88)
    arrow(ax, 5.42, 4.88, 5.72, 4.88)
    arrow(ax, 8.22, 4.88, 8.52, 4.88)
    arrow(ax, 11.26, 4.88, 11.56, 4.88)

    ax.text(6.9, 3.74,
            "Core Invariants:  Offline (no sockets)  |  Analyzed code never compiled or executed  |  Identical bytes \u2192 identical graph_hash",
            ha="center", va="center", fontsize=7.4, style="italic", color="#334155",
            bbox=dict(boxstyle="round,pad=0.22", fc="#E2E8F0", ec="none"))

    # Continuous graph-read bus in open whitespace channel y=3.12 (never crosses labels!)
    bus_y = 3.12
    xs = [1.50, 3.88, 6.26, 8.64]
    ax.plot([12.60, 12.60], [4.29, bus_y], color="#1E40AF", linewidth=1.6, zorder=4)
    ax.plot([xs[0], 12.60], [bus_y, bus_y], color="#1E40AF", linewidth=1.6, zorder=4)
    ax.text(10.85, bus_y + 0.12, "Reads persisted GraphIR", ha="center", va="center",
            fontsize=7.0, fontweight="bold", color="#1E40AF",
            bbox=dict(boxstyle="round,pad=0.10", fc="white", ec="none"))
    for bx in xs:
        ax.plot([bx, bx], [bus_y, 2.40], color="#0F4C5C", linewidth=1.4, zorder=4)
        arrow(ax, bx, 2.55, bx, 2.28, color="#0F4C5C", lw=1.4)

    # Zone (b) four reasoning engines (below header y=2.63 cleanly!)
    box(ax, 0.40, 0.42, 2.20, 1.80, "Hybrid Search & LTR", "B0 (Exact) + B2 (BM25F)\n+ B3 (1-Hop) RRF (k=40)\nOptional E5 / 41-feat LTR", fc="#FFFFFF", ec="#0F766E")
    box(ax, 2.78, 0.42, 2.20, 1.80, "Change Impact & Risk", "k-hop Reverse BFS Blast\nWeighted Fragility S_frag(f)\nGit Diff Hunk \u2192 Symbol", fc="#FFFFFF", ec="#0F766E")
    box(ax, 5.16, 0.42, 2.20, 1.80, "Architecture & Docs", "7-Layer + Flow Tracer\nCoalesced Wiki & Topo\nGraphDiff Stale-Doc Scan", fc="#FFFFFF", ec="#0F766E")
    box(ax, 7.54, 0.42, 2.12, 1.80, "O17 Evidence & Rules", "Shortest Verified Path\nExplicit Abstention Flag\n69 Static Review Rules", fc="#FFFFFF", ec="#0F766E")

    # Zone (c) interfaces
    box(ax, 10.30, 1.44, 3.28, 0.92, "Local Studio Web UI & CLI", "FastAPI (127.0.0.1), CSP\nGraph, Impact, Search, Wiki", fc="#FFFFFF", ec="#C2410C", lw=1.4)
    box(ax, 10.30, 0.42, 3.28, 0.80, "Optional Local Ollama LLM", "Strict Opt-In (--llm=true only)\nBlocked under --offline mode", fc="#FFF7ED", ec="#EA580C", lw=1.2, dashed=True)

    arrow(ax, 9.72, 1.88, 10.22, 1.88, color="#C2410C", lw=1.4)
    arrow(ax, 11.94, 1.38, 11.94, 1.28, color="#EA580C", dashed=True, lw=1.2)

    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("Saved polished architecture diagram:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

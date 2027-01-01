"""Generate Fig. 3: Epistemic Call Classification (42 repos), Dev Retrieval Ablation, and k-Hop Blast Radius."""
from __future__ import annotations

import json
import pathlib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
P2 = ROOT / "data" / "phase2_42repo_bundle.json"
DEV = ROOT / "data" / "dev_experiments_results.json"
OUT = ROOT / "figures" / "fig3_epistemic_retrieval_impact.png"


def main():
    p2 = json.loads(P2.read_text(encoding="utf-8"))
    dev = json.loads(DEV.read_text(encoding="utf-8"))

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(11.4, 3.55), dpi=300)

    # Panel (a): 42-Repo Call-Site Epistemic Classification by Language (T3)
    t3 = p2["tables"]["T3_call_resolution"]
    langs = [r["Language"].upper() if r["Language"] in ("c", "cpp") else r["Language"].capitalize() for r in t3]
    langs = ["C" if l == "C" else ("C++" if l == "CPP" else ("JS" if l == "Javascript" else ("TS" if l == "Typescript" else l))) for l in langs]
    res_p = np.array([float(r["Res%"].rstrip("%")) for r in t3])
    amb_p = np.array([float(r["Amb%"].rstrip("%")) for r in t3])
    dyn_p = np.array([float(r["Dyn%"].rstrip("%")) for r in t3])
    unr_p = 100.0 - res_p - amb_p - dyn_p

    x = np.arange(len(langs))
    w = 0.62
    ax1.bar(x, res_p, w, label="Resolved", color="#1D4ED8")
    ax1.bar(x, amb_p, w, bottom=res_p, label="Ambiguous", color="#F59E0B")
    ax1.bar(x, dyn_p, w, bottom=res_p + amb_p, label="Dynamic", color="#7C3AED")
    ax1.bar(x, unr_p, w, bottom=res_p + amb_p + dyn_p, label="Unresolved", color="#CBD5E1")
    ax1.set_xticks(x)
    ax1.set_xticklabels(langs, fontsize=8.2, fontweight="bold")
    ax1.set_ylim(0, 122)
    ax1.set_ylabel("Call Sites (%)", fontsize=9.0, fontweight="bold")
    ax1.set_title("(a) 666k Call Sites (42 Repos)", fontsize=9.4, fontweight="bold", pad=6)
    ax1.legend(loc="upper right", fontsize=7.0, ncol=2, frameon=True, framealpha=0.92)
    ax1.grid(axis="y", linestyle=":", alpha=0.6)
    ax1.tick_params(labelsize=8.0)

    # Panel (b): Exp 1 Retrieval Ablation on Q_doc vs Q_hop (180 queries, 16 dev repos)
    sys_order = ["B0", "B2", "B3", "B4", "B4A", "HYBRID_RRF"]
    sys_labels = ["B0\nExact", "B2\nBM25F", "B3\n1-Hop", "B4\nFn-PR", "B4a\nFile-PR", "Hybrid\nRRF"]
    reg_doc = dev["exp1_retrieval"]["by_regime"]["Q_doc"]["systems"]
    reg_hop = dev["exp1_retrieval"]["by_regime"]["Q_hop"]["systems"]

    doc_mrr = [reg_doc[s]["mrr10"] for s in sys_order]
    hop_mrr = [reg_hop[s]["mrr10"] for s in sys_order]
    hop_h5 = [reg_hop[s]["hit5"] for s in sys_order]

    x2 = np.arange(len(sys_order))
    bw = 0.27
    b1 = ax2.bar(x2 - bw, doc_mrr, bw, label="Q_doc MRR@10", color="#0F766E")
    b2 = ax2.bar(x2, hop_h5, bw, label="Q_hop Hit@5", color="#2563EB")
    b3 = ax2.bar(x2 + bw, hop_mrr, bw, label="Q_hop MRR@10", color="#93C5FD", edgecolor="#1D4ED8", linewidth=0.7)

    # Highlight best Q_hop (B3) and RRF drop
    ax2.annotate("B3 +64% Hit@5\nvs. B2", xy=(2, hop_h5[2] + 0.005), xytext=(1.65, 0.72),
                 arrowprops=dict(arrowstyle="->", color="#1D4ED8", lw=1.0),
                 fontsize=7.0, fontweight="bold", color="#1E3A8A",
                 bbox=dict(boxstyle="round,pad=0.18", fc="#EFF6FF", ec="#93C5FD"))

    ax2.set_xticks(x2)
    ax2.set_xticklabels(sys_labels, fontsize=7.6, fontweight="bold")
    ax2.set_ylim(0, 0.94)
    ax2.set_ylabel("Score (0–1)", fontsize=9.0, fontweight="bold")
    ax2.set_title("(b) Dev Retrieval Ablation (180 Queries)", fontsize=9.4, fontweight="bold", pad=6)
    ax2.legend(loc="upper right", fontsize=6.9, frameon=True, framealpha=0.92)
    ax2.grid(axis="y", linestyle=":", alpha=0.6)
    ax2.tick_params(labelsize=8.0)

    # Panel (c): Exp 2 k-Hop Transitive File Blast Radius Across 16 dev Repos
    repos_e2 = dev["exp2_fragility"]["repos"]
    ks = [1, 2, 3, 4]
    mean_k = [dev["exp2_fragility"]["summary"]["mean_blast_frac_by_hop"][str(k)] * 100.0 for k in ks]
    med_k = [float(np.median([r[f"mean_blast_frac_k{k}"] * 100.0 for r in repos_e2])) for k in ks]
    q25_k = [float(np.percentile([r[f"mean_blast_frac_k{k}"] * 100.0 for r in repos_e2], 25)) for k in ks]
    q75_k = [float(np.percentile([r[f"mean_blast_frac_k{k}"] * 100.0 for r in repos_e2], 75)) for k in ks]

    ax3.fill_between(ks, q25_k, q75_k, color="#BFDBFE", alpha=0.45, label="IQR across 16 dev repos")
    ax3.plot(ks, mean_k, marker="o", linewidth=2.1, color="#1D4ED8", label="Mean % files impacted")
    ax3.plot(ks, med_k, marker="s", linewidth=1.7, linestyle="--", color="#0F766E", label="Median % files impacted")
    for k, mv in zip(ks, mean_k):
        ax3.text(k, mv + 1.8, f"{mv:.1f}%", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1E3A8A")

    ax3.set_xticks(ks)
    ax3.set_xticklabels([f"k={k}" for k in ks], fontsize=8.5, fontweight="bold")
    ax3.set_ylim(0, 36)
    ax3.set_xlabel("Reverse-Dependency Traversal Depth (Hops)", fontsize=9.0, fontweight="bold")
    ax3.set_ylabel("Non-Test Files Impacted (%)", fontsize=9.0, fontweight="bold")
    ax3.set_title("(c) k-Hop Blast-Radius Growth (4,926 Files)", fontsize=9.4, fontweight="bold", pad=6)
    ax3.legend(loc="upper left", fontsize=7.1, frameon=True, framealpha=0.92)
    ax3.grid(True, linestyle=":", alpha=0.6)
    ax3.tick_params(labelsize=8.0)

    plt.tight_layout(w_pad=1.6)
    fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("Saved Fig. 3:", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

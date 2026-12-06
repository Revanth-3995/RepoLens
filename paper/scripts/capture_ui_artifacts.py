"""Generate deterministic offline UI preview artifacts (`paper/figures/ui/`) from `demo_repo`.

Note: Playwright/headless browser binary is NOT installed on this environment, so live DOM
PNG screenshots cannot be captured automatically here. Instead, this script renders:
1) Live FastAPI API responses (`/api/health`, `/api/search`, `/api/neighbourhood`, `/api/card`)
   against `src/repolens/demo_repo`.
2) A clean publication-quality vector PDF + raster PNG visualization of the returned
   neighbourhood subgraph & evidence statements (`paper/figures/ui/demo_ui_neighbourhood.pdf/.png`)
   using matplotlib so the paper figure renders cleanly offline without mock data.
"""

from __future__ import annotations

import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from repolens.ui.server import create_ui_app


def _asgi_get(app: Any, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    qs = urlencode(params or {}).encode("latin-1")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("latin-1"),
        "query_string": qs,
        "root_path": "",
        "headers": [(b"host", b"127.0.0.1:8765")],
        "client": ("127.0.0.1", 12345),
        "server": ("127.0.0.1", 8765),
    }
    chunks: list[bytes] = []

    async def _receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def _send(msg: dict[str, Any]) -> None:
        if msg["type"] == "http.response.body":
            chunks.append(bytes(msg.get("body", b"")))

    coro = app(scope, _receive, _send)
    try:
        while True:
            coro.send(None)
    except StopIteration:
        pass
    payload: dict[str, Any] = json.loads(b"".join(chunks).decode("utf-8"))
    return payload


def main() -> None:
    out_dir = Path("paper/figures/ui")
    out_dir.mkdir(parents=True, exist_ok=True)
    demo_dir = Path("src/repolens/demo_repo").resolve()

    tmp_db = Path(tempfile.mkdtemp(prefix="repolens_ui_art_"))
    try:
        app = create_ui_app(
            db_path=tmp_db / "repolens.db",
            source_path=demo_dir,
            out_dir=tmp_db,
        )
        search_res = _asgi_get(app, "/api/search", {"q": "authorize token", "system": "B2"})
        hit = search_res["hits"][0]
        nb_res = _asgi_get(
            app, "/api/neighbourhood", {"node_id": hit["node_id"], "depth": 2, "max_nodes": 50}
        )
        card_res = _asgi_get(app, "/api/card", {"level": "project", "target": "."})

        snapshot_json = {
            "source": "src/repolens/demo_repo",
            "search_hit": hit,
            "neighbourhood": nb_res,
            "project_card": card_res["card"],
            "playwright_screenshot_status": "skipped (playwright not installed)",
        }
        (out_dir / "demo_ui_snapshot.json").write_text(
            json.dumps(snapshot_json, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        # Render neighbourhood + evidence preview PDF/PNG with matplotlib
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, (ax_g, ax_txt) = plt.subplots(1, 2, figsize=(11.0, 4.4), gridspec_kw={"width_ratios": [1.15, 1.0]})
        nodes = nb_res.get("nodes", [])
        edges = nb_res.get("edges", [])
        pos: dict[str, tuple[float, float]] = {}
        center = next((n for n in nodes if n.get("is_center")), nodes[0])
        pos[center["id"]] = (0.0, 0.0)
        others = [n for n in nodes if n["id"] != center["id"]]
        for i, nd in enumerate(others):
            ang = 2.0 * math.pi * i / max(1, len(others))
            pos[nd["id"]] = (1.6 * math.cos(ang), 1.3 * math.sin(ang))

        style_map = {"resolved": "-", "ambiguous": "--", "unresolved": ":", "dynamic": ":"}
        color_map = {"calls": "#1d4ed8", "imports": "#0d9488", "inherits": "#7c3aed", "tests": "#16a34a"}
        for e in edges:
            a, b = pos.get(e["src"]), pos.get(e["dst"])
            if not a or not b:
                continue
            ax_g.annotate(
                "",
                xy=b,
                xytext=a,
                arrowprops=dict(
                    arrowstyle="-|>",
                    lw=1.4,
                    color=color_map.get(e["kind"], "#475569"),
                    linestyle=style_map.get(e["status"], "-"),
                ),
            )
        for nd in nodes:
            x, y = pos[nd["id"]]
            is_c = nd.get("is_center", False)
            ax_g.scatter([x], [y], s=260 if is_c else 140, color="#1d4ed8" if is_c else "#ffffff", edgecolors="#0f172a", zorder=4)
            ax_g.text(x, y - 0.19, nd["label"], ha="center", va="top", fontsize=8.5, fontweight="bold" if is_c else "normal")
        ax_g.set_xlim(-2.3, 2.3)
        ax_g.set_ylim(-1.9, 1.9)
        ax_g.axis("off")
        ax_g.set_title(f"Offline Neighbourhood: {center['qualified_name']}", fontsize=10, fontweight="bold")

        stmts = hit.get("evidence", {}).get("statements", [])
        lines = [
            f"Query: \"authorize token\" | System: B2 | Rank #1 ({hit['score']})",
            f"Target: {hit['qualified_name']} ({hit['file']}:{hit['start_line']})",
            "",
            "Template Evidence Statements (O17):",
        ]
        for s in stmts[:6]:
            lines.append(f"  [{s['label']}] {s['text'][:72]}")
        ax_txt.axis("off")
        ax_txt.text(
            0.02,
            0.96,
            "\n".join(lines),
            va="top",
            ha="left",
            fontsize=8.2,
            family="monospace",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8fafc", edgecolor="#cbd5e1"),
        )
        ax_txt.set_title("Deterministic Evidence Bundle (No LLM)", fontsize=10, fontweight="bold")
        fig.tight_layout()
        fig.savefig(out_dir / "demo_ui_neighbourhood.pdf", dpi=200)
        fig.savefig(out_dir / "demo_ui_neighbourhood.png", dpi=200)
        plt.close(fig)
    finally:
        shutil.rmtree(tmp_db, ignore_errors=True)


if __name__ == "__main__":
    main()

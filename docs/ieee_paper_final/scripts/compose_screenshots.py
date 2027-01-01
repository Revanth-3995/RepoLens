"""Compose uncropped, unstretched side-by-side Studio screenshot figures (Fig. 4 & Fig. 5)."""
from __future__ import annotations

import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHOTS = ROOT / "screenshots"
FIGS = ROOT / "figures"


def make_pair(left_path: pathlib.Path, right_path: pathlib.Path, left_lbl: str, right_lbl: str, out_path: pathlib.Path):
    im1 = Image.open(left_path).convert("RGB")
    im2 = Image.open(right_path).convert("RGB")
    w1, h1 = im1.size
    w2, h2 = im2.size
    gap = 36
    hdr = 42
    border = 4
    total_w = w1 + gap + w2 + 2 * border
    total_h = max(h1, h2) + hdr + 2 * border
    canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # Subtle crisp 1px border around each full workspace screenshot
    draw.rectangle([0, 0, w1 + border, h1 + border], outline=(148, 163, 184), width=2)
    canvas.paste(im1, (2, 2))
    draw.rectangle([w1 + gap, 0, w1 + gap + w2 + border, h2 + border], outline=(148, 163, 184), width=2)
    canvas.paste(im2, (w1 + gap + 2, 2))

    # Crisp panel labels centered below each full screenshot
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 24)
    except Exception:
        font = ImageFont.load_default()

    for cx, lbl in [(w1 // 2, left_lbl), (w1 + gap + w2 // 2, right_lbl)]:
        bbox = draw.textbbox((0, 0), lbl, font=font)
        tw = bbox[2] - bbox[0]
        draw.text((cx - tw // 2, max(h1, h2) + 10), lbl, fill=(15, 23, 42), font=font)

    canvas.save(out_path, dpi=(300, 300))
    print("Saved Studio composite:", out_path.name, canvas.size, out_path.stat().st_size, "bytes")


def main():
    make_pair(
        SHOTS / "shot1_dependency_graph.png",
        SHOTS / "shot2_architecture_layers.png",
        "(a) Dependency Graph Explorer (src/click/core.py)",
        "(b) Layered Architecture & Flow Tracer (416 Flows)",
        FIGS / "fig4_studio_explore_arch.png",
    )
    make_pair(
        SHOTS / "shot3_change_impact.png",
        SHOTS / "shot4_hybrid_search.png",
        "(a) Change Impact & Blast Radius (83 Impacted, 19 Tests)",
        "(b) Hybrid RRF Code Search & Score Attribution",
        FIGS / "fig5_studio_impact_search.png",
    )


if __name__ == "__main__":
    main()

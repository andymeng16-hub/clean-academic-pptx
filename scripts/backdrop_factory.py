#!/usr/bin/env python3
"""
Editorial Backdrop & Color-Card Texture Generator (backdrop_factory.py)

Natural & architectural color cards (e.g., Lotus Nocturne, Bistre Atelier,
Orchard Spring, Alpine Violet) look flat on default stark white. This utility
produces matched, anti-AI-slop editorial backdrops:
1. `paper_grain`         : Ultra-subtle tactile archival cotton-paper grain matched
                           to the palette's paper tint (zero gradients, zero clutter).
2. `dark_matte_grain`    : Rich museum-matte dark canvas sampled from the palette's
                           `dark_canvas` anchor for high-gravity covers & section dividers.
3. `asymmetric_photo`    : Cleanly crops and frames a real photographic backdrop into
                           an asymmetric right-hand editorial panel (Cols 9-12) while
                           leaving Cols 1-8 as solid matched paper for 100% legibility.
4. `render_swatch_sheet` : Generates a visual reference card of all curated palettes
                           showing Primary, Accent, Matched Paper, and Dark Canvas.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from design_tokens import PALETTES, Palette, hex_to_rgb


def generate_archival_paper_backdrop(
    base_hex: str,
    out_path: Path,
    width_px: int = 1600,
    height_px: int = 900,
    grain_amplitude: float = 2.8,
    seed: int = 42,
) -> Path:
    """
    Generate a flat, zero-gradient archival cotton-paper texture matched exactly to
    `base_hex` with subtle tactile micro-grain (imperceptible clutter, museum print feel).
    """
    rng = np.random.default_rng(seed)
    r, g, b = hex_to_rgb(base_hex)
    base = np.zeros((height_px, width_px, 3), dtype=np.float32)
    base[:, :, 0] = r
    base[:, :, 1] = g
    base[:, :, 2] = b

    # Subtle monochromatic fiber grain (same offset across R/G/B so zero color drift!)
    noise = rng.normal(0.0, grain_amplitude, size=(height_px, width_px, 1)).astype(np.float32)
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def prepare_asymmetric_photo_panel(
    photo_path: Path,
    target_w_px: int,
    target_h_px: int,
    out_path: Path,
    desaturate: float = 0.12,
) -> Path:
    """Center-crop a user-supplied photograph cleanly to exact grid panel aspect ratio."""
    im = Image.open(photo_path).convert("RGB")
    src_w, src_h = im.size
    target_ratio = target_w_px / max(1, target_h_px)
    src_ratio = src_w / max(1, src_h)

    if src_ratio > target_ratio:
        new_w = int(round(src_h * target_ratio))
        left = (src_w - new_w) // 2
        im = im.crop((left, 0, left + new_w, src_h))
    else:
        new_h = int(round(src_w / target_ratio))
        top = (src_h - new_h) // 2
        im = im.crop((0, top, src_w, top + new_h))

    im = im.resize((target_w_px, target_h_px), Image.Resampling.LANCZOS)
    if desaturate > 0.0:
        gray = im.convert("L").convert("RGB")
        im = Image.blend(im, gray, min(0.5, desaturate))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="PNG")
    return out_path


def render_color_card_catalog(out_path: Path) -> Path:
    """Render a clean editorial swatch reference sheet for all 10 curated nature & fashion tonal color cards."""
    card_ids = [
        "orchard_spring",
        "woodland_glaucous",
        "meadow_olive",
        "lotus_nocturne",
        "bistre_atelier",
        "alpine_violet",
        "riviera_celadon",
        "fjord_ultramarine",
        "normandy_periwinkle",
        "lagoon_impressionist",
    ]
    w, h = 1920, 1080
    img = Image.new("RGB", (w, h), (248, 247, 244))
    draw = ImageDraw.Draw(img)

    def _load_ofl_font(serif: bool, bold: bool, sz: int) -> ImageFont.ImageFont:
        import matplotlib
        mpl_ttf = Path(matplotlib.get_data_path()) / "fonts/ttf"
        if serif:
            cands = [
                ("/System/Library/Fonts/Supplemental/PTSerif.ttc", 3 if bold else 0),
                (str(mpl_ttf / ("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf")), 0),
            ]
        else:
            cands = [
                ("/System/Library/Fonts/Supplemental/PTSans.ttc", 7 if bold else 0),
                (str(mpl_ttf / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), 0),
            ]
        for fp, idx_f in cands:
            if Path(fp).exists():
                try:
                    return ImageFont.truetype(fp, sz, index=idx_f)
                except Exception:
                    continue
        return ImageFont.load_default()

    f_title = _load_ofl_font(True, True, 28)
    f_name = _load_ofl_font(False, True, 15)
    f_small = _load_ofl_font(False, False, 11)

    draw.text((48, 28), "Curated Editorial & International Fashion Color Cards (70-25-5 Proportion System)", font=f_title, fill=(28, 30, 33))
    draw.line([(48, 70), (w - 48, 70)], fill=(210, 206, 198), width=1)

    cols, rows = 5, 2
    pad_x, pad_y = 48, 92
    gap_x, gap_y = 24, 34
    card_w = (w - 2 * pad_x - (cols - 1) * gap_x) // cols
    card_h = (h - pad_y - 44 - (rows - 1) * gap_y) // rows

    for idx, cid in enumerate(card_ids):
        pal: Palette = PALETTES[cid]
        c = idx % cols
        r = idx // cols
        x0 = pad_x + c * (card_w + gap_x)
        y0 = pad_y + r * (card_h + gap_y)

        draw.line([(x0, y0), (x0 + card_w, y0)], fill=hex_to_rgb(pal.primary), width=3)
        draw.text((x0, y0 + 8), cid.replace("_", " ").title(), font=f_name, fill=hex_to_rgb(pal.primary))

        if pal.chart_ramp:
            swatches: List[Tuple[str, str]] = [
                ("Primary", pal.primary),
                ("Accent", pal.accent),
                ("Ramp Mid", pal.chart_ramp[2]),
                ("Ramp Soft", pal.chart_ramp[4]),
                ("Matched Paper", pal.paper),
                ("Dark Cover", pal.dark_canvas or pal.primary),
            ]
        else:
            swatches = [
                ("Primary", pal.primary),
                ("Accent", pal.accent),
                ("Matched Paper", pal.paper),
                ("Dark Cover", pal.dark_canvas or pal.primary),
                ("Muted / Rail", pal.muted),
            ]
        sw_top = y0 + 36
        sw_h = (card_h - 44) // len(swatches)
        for s_idx, (role, hx) in enumerate(swatches):
            sy = sw_top + s_idx * sw_h
            rgb = hex_to_rgb(hx)
            draw.rectangle([x0, sy, x0 + card_w, sy + sw_h - 4], fill=rgb, outline=(220, 218, 212), width=1)
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
            tcol = (248, 246, 240) if lum < 135 else (28, 30, 33)
            draw.text((x0 + 10, sy + (sw_h - 15) // 2), f"{role}: {hx}", font=f_small, fill=tcol)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate matched editorial paper backdrops or color-card catalog.")
    parser.add_argument("--catalog", type=Path, default=None, help="Output path for 6-palette visual swatch catalog PNG")
    parser.add_argument("--palette", default="lotus_nocturne", help="Palette preset ID")
    parser.add_argument("--dark", action="store_true", help="Generate dark cover matte backdrop instead of paper backdrop")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output backdrop PNG path")
    args = parser.parse_args()

    if args.catalog:
        render_color_card_catalog(args.catalog)
        print(f"[OK] Rendered color-card catalog -> {args.catalog}")
        return 0

    pal = PALETTES[args.palette]
    target_hex = (pal.dark_canvas or pal.primary) if args.dark else pal.paper
    out = args.output or Path(f"{args.palette}_{'dark' if args.dark else 'paper'}.png")
    generate_archival_paper_backdrop(target_hex, out)
    print(f"[OK] Generated archival backdrop ({args.palette}, {target_hex}) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

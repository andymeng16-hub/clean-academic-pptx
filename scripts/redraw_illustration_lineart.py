#!/usr/bin/env python3
"""
Editorial Line-Art Illustration Redraw Engine (redraw_illustration_lineart.py)

De-AI-ifies glossy, gradient-heavy, or visually cluttered AI illustrations /
schematics into crisp, flat, palette-matched Swiss editorial line-art drawings
(Primary ink contours + optional subtle flat Accent/Tint wash on pure paper).

Uses ONLY Pillow + NumPy (zero extra dependencies beyond core skill stack).
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageFilter

from design_tokens import VisualSystem, get_visual_system, hex_to_rgb


def _sobel_magnitude(gray: np.ndarray) -> np.ndarray:
    """Compute normalized 2D Sobel gradient magnitude on a float32 [0..1] array."""
    p = np.pad(gray, 1, mode="edge")
    gx = (
        -p[:-2, :-2] + p[:-2, 2:]
        - 2.0 * p[1:-1, :-2] + 2.0 * p[1:-1, 2:]
        - p[2:, :-2] + p[2:, 2:]
    )
    gy = (
        -p[:-2, :-2] - 2.0 * p[:-2, 1:-1] - p[:-2, 2:]
        + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
    )
    mag = np.hypot(gx, gy)
    mx = float(np.percentile(mag, 99.5)) or 1.0
    return np.clip(mag / mx, 0.0, 1.0)


def redraw_illustration_as_lineart(
    input_path: Path,
    output_path: Path,
    vs: VisualSystem,
    *,
    edge_threshold: float = 0.14,
    soft_tint_wash: bool = True,
    max_width_px: int = 1800,
) -> Path:
    """
    Convert an AI-glossy illustration or cluttered raster schematic into a flat,
    editorial stroke-only (or subtle flat-tinted) line-art graphic locked to `vs.palette`:
      - Pure `vs.palette.paper` background (zero muddy grey/gradient backdrop)
      - Crisp `vs.palette.primary` ink contours extracted via multi-scale Sobel + DoG edges
      - Optional ultra-subtle flat `vs.palette.table_tint` interior shading (zero AI gradients)
    """
    im = Image.open(input_path).convert("RGB")
    if im.width > max_width_px:
        scale = max_width_px / float(im.width)
        im = im.resize((max_width_px, max(1, int(round(im.height * scale)))), Image.Resampling.LANCZOS)

    # Pre-smooth to suppress JPEG artifacts and fake AI micro-texture noise
    smooth = im.filter(ImageFilter.GaussianBlur(radius=1.0))
    gray_im = smooth.convert("L")
    gray = np.asarray(gray_im, dtype=np.float32) / 255.0

    # Combine fine Sobel gradient edges + Difference-of-Gaussians (DoG) structural lines
    edge_sobel = _sobel_magnitude(gray)
    blur_wide = np.asarray(gray_im.filter(ImageFilter.GaussianBlur(radius=3.2)), dtype=np.float32) / 255.0
    dog = np.clip((blur_wide - gray) * 3.8, 0.0, 1.0)
    combined = np.maximum(edge_sobel, dog)

    # Smooth thresholding -> crisp anti-aliased editorial ink strength in [0, 1]
    lo = max(0.05, edge_threshold)
    hi = min(0.95, lo + 0.24)
    ink_alpha = np.clip((combined - lo) / max(0.05, hi - lo), 0.0, 1.0)
    # Gently deepen strong structural strokes while keeping paper 100% pure white
    ink_alpha = np.where(ink_alpha < 0.08, 0.0, np.power(ink_alpha, 0.82))

    # Optional subtle flat tint inside darker subject silhouettes (replaces glossy 3D shading!)
    paper_rgb = np.array(hex_to_rgb(vs.palette.paper), dtype=np.float32)
    primary_rgb = np.array(hex_to_rgb(vs.palette.primary), dtype=np.float32)
    tint_rgb = np.array(hex_to_rgb(vs.palette.table_tint), dtype=np.float32)

    canvas = np.broadcast_to(paper_rgb, (*gray.shape, 3)).copy()
    if soft_tint_wash:
        # Detect whether source background is light or dark via border median luminance
        border_vals = np.concatenate([gray[0, :], gray[-1, :], gray[:, 0], gray[:, -1]])
        border_lum = float(np.median(border_vals))
        if border_lum < 0.50:
            subject_mask = (gray > min(0.85, border_lum + 0.14)).astype(np.float32)
        else:
            subject_mask = (gray < max(0.25, border_lum - 0.16)).astype(np.float32)
        # Smooth the binary wash slightly at edges (strictly ONE flat wash, zero gradient!)
        wash_im = Image.fromarray((subject_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=0.8))
        wash_a = (np.asarray(wash_im, dtype=np.float32) / 255.0)[..., None] * 0.88
        canvas = canvas * (1.0 - wash_a) + tint_rgb * wash_a

    # Composite crisp Primary ink strokes on top
    a3 = ink_alpha[..., None]
    out_arr = np.clip(canvas * (1.0 - a3) + primary_rgb * a3, 0, 255).astype(np.uint8)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(out_arr, mode="RGB").save(output_path, dpi=(300, 300))
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Redraw glossy/AI raster illustrations into flat Swiss editorial line art.")
    parser.add_argument("input", type=Path, help="Input raster image (.png/.jpg/.webp)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output line-art PNG path")
    parser.add_argument("--palette", default="grant_cobalt_crimson", help="Locked palette name from design_tokens.py")
    parser.add_argument("--threshold", type=float, default=0.14, help="Contour sensitivity threshold (default 0.14)")
    parser.add_argument("--no-wash", action="store_true", help="Pure ink strokes on pure paper (no flat interior tint)")
    args = parser.parse_args()

    vs = get_visual_system(palette_name=args.palette)
    out = redraw_illustration_as_lineart(
        args.input,
        args.output,
        vs,
        edge_threshold=args.threshold,
        soft_tint_wash=not args.no_wash,
    )
    print(f"[OK] Editorial line-art redraw saved -> {out} (palette={args.palette})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

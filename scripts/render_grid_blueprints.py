#!/usr/bin/env python3
"""
16:9 12x8 Grid & Geometric Construction Blueprint Generator (render_grid_blueprints.py)

Strictly dogfoods ALL 6 rules of `clean-academic-pptx`:
  - Rule 01: Open card-free typography, zero solid dark banner boxes, zero repeated card frames,
             zero shadows, pure #FFFFFF paper, hairline rules and whitespace hierarchy only.
  - Rule 02: Zero AI slop, zero decorative fills, zero gradients.
  - Rule 03: True 12x8 grid alignment, exact inch dimensioning, comfortable legible labels.
  - Rule 04: Strictly 1 Primary (#162B49) + 1 Accent (#B83A2D) + Neutrals (#1B1F24, #5F6670,
             #D6DCE3, #F4F6F9) from `oxford_editorial` and <= 2 font families.
  - Rule 05: Independent clean structure for each architectural view.
  - Rule 06: Strict ST-06 clean punctuation (zero slashes, arrows, dashes, semicolons, pipes),
             Every-Word-Capitalized English phrases, complete sentences with periods, and leading zeros.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import PALETTES  # noqa: E402
from grid_engine import EditorialGrid, Rect  # noqa: E402


# Strictly locked to `oxford_editorial`: 1 Primary + 1 Accent + Neutrals ONLY (Rule 04)
OXFORD = PALETTES["oxford_editorial"]
PRIMARY_HEX = OXFORD.primary    # #162B49 Deep Oxford Navy
ACCENT_HEX = OXFORD.accent      # #B83A2D Editorial Crimson
PAPER_HEX = OXFORD.paper        # #FFFFFF Pure White
INK_HEX = OXFORD.ink            # #1B1F24 Charcoal Ink
MUTED_HEX = OXFORD.muted        # #5F6670 Neutral Slate
HAIR_HEX = OXFORD.hairline      # #D6DCE3 Whisper Hairline
TINT_HEX = OXFORD.table_tint    # #F4F6F9 Whisper Tint (Primary neutral wash)
ACCENT_WASH_HEX = "#FAF3F2"     # Ultra-light tint of the single Accent for focal exhibits only


def _hex_rgb(h: str) -> Tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


PRIMARY_RGB = _hex_rgb(PRIMARY_HEX)
ACCENT_RGB = _hex_rgb(ACCENT_HEX)
PAPER_RGB = _hex_rgb(PAPER_HEX)
INK_RGB = _hex_rgb(INK_HEX)
MUTED_RGB = _hex_rgb(MUTED_HEX)
HAIR_RGB = _hex_rgb(HAIR_HEX)
TINT_RGB = _hex_rgb(TINT_HEX)
ACCENT_WASH_RGB = _hex_rgb(ACCENT_WASH_HEX)

# Strictly monochromatic + single Accent role styles (zero rainbow colors!)
ZONE_STYLES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]] = {
    # role -> (fill_rgb, border_rgb, text_rgb)
    "title":  (TINT_RGB,        PRIMARY_RGB, PRIMARY_RGB),
    "figure": (ACCENT_WASH_RGB, ACCENT_RGB,  ACCENT_RGB),
    "table":  (PAPER_RGB,       PRIMARY_RGB, PRIMARY_RGB),
    "text":   (PAPER_RGB,       MUTED_RGB,   INK_RGB),
    "kpi":    (TINT_RGB,        ACCENT_RGB,  ACCENT_RGB),
    "void":   (PAPER_RGB,       HAIR_RGB,    MUTED_RGB),
    "chrome": (PAPER_RGB,       HAIR_RGB,    MUTED_RGB),
    "gap":    (ACCENT_WASH_RGB, ACCENT_RGB,  ACCENT_RGB),
}


def _load_font(bold: bool, size: int, serif: bool = False, cjk: bool = False) -> ImageFont.ImageFont:
    import matplotlib
    mpl_ttf = Path(matplotlib.get_data_path()) / "fonts/ttf"
    if cjk:
        candidates = [
            (str(Path.home() / "Library/Fonts/NotoSansCJKsc-Regular.otf"), 0),
            (str(Path.home() / "Library/Fonts/SourceHanSansSC-Regular.otf"), 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
        ]
    elif serif and bold:
        candidates = [
            ("/System/Library/Fonts/Supplemental/PTSerif.ttc", 3),
            (str(mpl_ttf / "DejaVuSerif-Bold.ttf"), 0),
        ]
    elif bold:
        candidates = [
            ("/System/Library/Fonts/Supplemental/PTSans.ttc", 7),
            (str(mpl_ttf / "DejaVuSans-Bold.ttf"), 0),
        ]
    else:
        candidates = [
            ("/System/Library/Fonts/Supplemental/PTSans.ttc", 0),
            (str(mpl_ttf / "DejaVuSans.ttf"), 0),
        ]
    for p, face_idx in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, max(8, size), index=face_idx)
            except Exception:
                pass
    return ImageFont.load_default()


def _dashed_line(
    draw: ImageDraw.ImageDraw,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: Tuple[int, int, int],
    width: int = 1,
    dash: int = 8,
    gap: int = 5,
) -> None:
    dx, dy = x2 - x1, y2 - y1
    dist = max(1.0, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        draw.line([(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)], fill=color, width=width)
        pos += dash + gap


def _draw_blueprint_slide(
    g: EditorialGrid,
    layout_id: str,
    subtitle_cn: str,
    zones: Sequence[Dict[str, Any]],
    *,
    width_px: int = 1600,
    show_r2_mid: bool = False,
    show_2g_callout: bool = False,
    gap_2g_bottom_in: Optional[float] = None,
    show_top_ban: bool = True,
    detailed: bool = True,
) -> Image.Image:
    """Render one 16:9 architectural 12x8 grid blueprint in pure Oxford Editorial palette."""
    dpi = width_px / g.spec.slide_width
    height_px = int(round(g.spec.slide_height * dpi))
    img = Image.new("RGB", (width_px, height_px), PAPER_RGB)
    draw = ImageDraw.Draw(img)

    def px(val_in: float) -> float:
        return val_in * dpi

    s = width_px / 1600.0
    f_rail = _load_font(True, max(9, int(round(13 * s))))
    f_zone_h = _load_font(True, max(10, int(round(16 * s if detailed else 15 * s))), serif=True)
    f_zone_b = _load_font(False, max(9, int(round(13 * s if detailed else 12 * s))))
    f_micro = _load_font(True, max(8, int(round(11 * s))))
    f_banner = _load_font(True, max(10, int(round(14 * s))), cjk=True)

    # 1. Hairline 16:9 Slide Perimeter
    draw.rectangle([0, 0, width_px - 1, height_px - 1], outline=HAIR_RGB, width=max(1, int(round(1.5 * s))))

    # 2. Whisper-Neutral 12x8 Grid Column & Row Rails (zero extra rainbow hues)
    col_fill = (249, 250, 252)
    col_line = (224, 229, 236)
    row_line = (232, 235, 240)

    for c in range(1, 13):
        x0, x1 = px(g.col_left(c)), px(g.col_right(c))
        draw.rectangle([x0, px(g.spec.content_top), x1, px(g.spec.content_bottom)], fill=col_fill)
        draw.line([(x0, px(0.45)), (x0, px(g.spec.content_bottom + 0.08))], fill=col_line, width=1)
        draw.line([(x1, px(0.45)), (x1, px(g.spec.content_bottom + 0.08))], fill=col_line, width=1)
        lbl = f"C{c}"
        tw = draw.textlength(lbl, font=f_rail)
        draw.text(((x0 + x1 - tw) / 2.0, px(0.49)), lbl, fill=MUTED_RGB, font=f_rail)

    for r in range(1, 9):
        y0, y1 = px(g.row_top(r)), px(g.row_bottom(r))
        draw.line([(px(0.36), y0), (px(g.spec.slide_width - 0.36), y0)], fill=row_line, width=1)
        draw.line([(px(0.36), y1), (px(g.spec.slide_width - 0.36), y1)], fill=row_line, width=1)
        lbl = f"R{r}"
        draw.text((px(0.14), (y0 + y1) / 2.0 - 7 * s), lbl, fill=MUTED_RGB, font=f_rail)

    # Optional R2 50% (R2.5), R4.5, R6.5 half-row dashed rails — labeled cleanly on RIGHT margin
    if show_r2_mid:
        for r_mid_idx in (2, 4, 6):
            ym = px(g.row_mid(r_mid_idx))
            is_primary_rail = r_mid_idx == 2
            _dashed_line(
                draw, px(0.46), ym, px(g.col_right(12) + 0.08), ym,
                color=ACCENT_RGB if is_primary_rail else MUTED_RGB,
                width=max(1, int(round(2 * s))) if is_primary_rail else 1,
                dash=max(4, int(round(8 * s))),
                gap=max(3, int(round(5 * s))),
            )
            if detailed:
                r_lbl = f"R{r_mid_idx}.5"
                r_col = ACCENT_RGB if is_primary_rail else MUTED_RGB
                draw.text((px(g.col_right(12) + 0.12), ym - 10 * s if is_primary_rail else ym - 6 * s), r_lbl, fill=r_col, font=f_micro)
                if is_primary_rail:
                    draw.text((px(g.col_right(12) + 0.12), ym + 3 * s), "1.63\"", fill=r_col, font=f_micro)

    # 3. Clean Top Margin Caption (strict ST-06: zero slashes, zero pipes)
    if show_top_ban:
        hdr_txt = f"{layout_id}    {subtitle_cn}"
        draw.text((px(g.col_left(1)), px(0.13)), hdr_txt, fill=PRIMARY_RGB, font=f_banner)
        ban_txt = "Pure White Canvas, Zero Top Header, Zero Slide Subtitle, Zero Shadow"
        bw = draw.textlength(ban_txt, font=f_micro)
        draw.text((px(g.col_right(12)) - bw, px(0.16)), ban_txt, fill=ACCENT_RGB, font=f_micro)

    # 4. Architectural Layout Zones (pure open hairline wireframe, 1 Primary + 1 Accent + Neutrals)
    for z in zones:
        rect: Rect = z["rect"]
        role = z.get("role", "text")
        fill_c, edge_c, txt_c = ZONE_STYLES.get(role, ZONE_STYLES["text"])
        x0, y0, x1, y1 = px(rect.left), px(rect.top), px(rect.right), px(rect.bottom)
        bw_px = max(1, int(round(1.6 * s)))

        if role == "void":
            _dashed_line(draw, x0, y0, x1, y0, edge_c, 1)
            _dashed_line(draw, x1, y0, x1, y1, edge_c, 1)
            _dashed_line(draw, x1, y1, x0, y1, edge_c, 1)
            _dashed_line(draw, x0, y1, x0, y0, edge_c, 1)
        elif role == "text":
            # Open typography block: crisp top anchor rule + subtle side guide ticks (no heavy card border!)
            draw.rectangle([x0, y0, x1, y1], fill=PAPER_RGB, outline=HAIR_RGB, width=1)
            draw.line([(x0, y0), (x1, y0)], fill=PRIMARY_RGB, width=max(1, int(round(2 * s))))
        else:
            draw.rectangle([x0, y0, x1, y1], fill=fill_c, outline=edge_c, width=bw_px)

        if role == "figure" and (x1 - x0) > 80 * s and (y1 - y0) > 60 * s:
            _dashed_line(draw, x0 + 6 * s, y0 + 6 * s, x1 - 6 * s, y1 - 6 * s, (226, 198, 194), 1, dash=6, gap=6)
            _dashed_line(draw, x1 - 6 * s, y0 + 6 * s, x0 + 6 * s, y1 - 6 * s, (226, 198, 194), 1, dash=6, gap=6)

        if role == "table" and (y1 - y0) > 50 * s:
            draw.rectangle([x0, y0, x1, y1], fill=PAPER_RGB)
            draw.line([(x0, y0 + 2 * s), (x1, y0 + 2 * s)], fill=PRIMARY_RGB, width=max(2, int(round(3 * s))))
            draw.line([(x0, y0 + (y1 - y0) * 0.24), (x1, y0 + (y1 - y0) * 0.24)], fill=PRIMARY_RGB, width=1)
            draw.line([(x0, y1 - 2 * s), (x1, y1 - 2 * s)], fill=PRIMARY_RGB, width=max(2, int(round(3 * s))))

        title_line = str(z.get("label", ""))
        sub_lines = list(z.get("details") or [])
        if not detailed and len(sub_lines) > 1:
            sub_lines = sub_lines[:1]

        pad_in = 8 * s
        avail_w = max(20.0, (x1 - x0) - 2 * pad_in)
        avail_h = max(14.0, (y1 - y0) - 2 * pad_in)
        lh_h = 19 * s
        lh_b = 16 * s

        cur_fh = f_zone_h if avail_h >= 34 * s and avail_w >= 110 * s else f_micro
        cur_fb = f_zone_b if avail_h >= 54 * s and avail_w >= 120 * s else f_micro
        if cur_fh == f_micro:
            lh_h = 13 * s
        if cur_fb == f_micro:
            lh_b = 13 * s

        visible_subs = []
        used_h = lh_h
        for sl in sub_lines:
            if used_h + lh_b <= avail_h + 2 * s:
                visible_subs.append(sl)
                used_h += lh_b

        start_y = y0 + max(3 * s, ((y1 - y0) - used_h) / 2.0)
        tw = draw.textlength(title_line, font=cur_fh)
        tx = x0 + max(4 * s, ((x1 - x0) - tw) / 2.0)
        draw.text((tx, start_y), title_line, fill=txt_c, font=cur_fh)
        cy = start_y + lh_h
        for sl in visible_subs:
            sw_t = draw.textlength(sl, font=cur_fb)
            sx = x0 + max(4 * s, ((x1 - x0) - sw_t) / 2.0)
            draw.text((sx, cy), sl, fill=MUTED_RGB if role != "figure" else ACCENT_RGB, font=cur_fb)
            cy += lh_b

    # 5. Optional 2-Gutter Split Gap Callout between C8 (-1g) and C9
    if show_2g_callout:
        gx0 = px(g.col_right(8) - g.spec.col_gutter)
        gx1 = px(g.col_left(9))
        gy0 = px(g.row_mid(2))
        gy1 = px(gap_2g_bottom_in if gap_2g_bottom_in is not None else g.row_bottom(8))
        draw.rectangle([gx0, gy0, gx1, gy1], fill=ACCENT_WASH_RGB)
        _dashed_line(draw, gx0, gy0, gx0, gy1, ACCENT_RGB, 1)
        _dashed_line(draw, gx1, gy0, gx1, gy1, ACCENT_RGB, 1)
        g_lbl = "2g"
        gw = draw.textlength(g_lbl, font=f_micro)
        draw.text(((gx0 + gx1 - gw) / 2.0, (gy0 + gy1) / 2.0 - 14 * s), g_lbl, fill=ACCENT_RGB, font=f_micro)
        if detailed:
            g_lbl2 = "0.40\""
            gw2 = draw.textlength(g_lbl2, font=f_micro)
            draw.text(((gx0 + gx1 - gw2) / 2.0, (gy0 + gy1) / 2.0 + 2 * s), g_lbl2, fill=ACCENT_RGB, font=f_micro)

    # 6. Universal Open Footer Rail (y=7.03 in): Bold Source: (C1..C10) + Page # (C11..C12)
    fy0 = px(g.spec.footer_top)
    draw.line([(px(g.col_left(1)), fy0 - 3 * s), (px(g.col_right(12)), fy0 - 3 * s)], fill=HAIR_RGB, width=1)
    src_b = "Source: "
    src_r = "Bold Prefix And Regular Citation Text (10.5 pt, C1 To C10)" if detailed else "Bold Prefix And Regular Note (C1 To C10)"
    draw.text((px(g.col_left(1)), fy0 + 4 * s), src_b, fill=PRIMARY_RGB, font=f_micro)
    sb_w = draw.textlength(src_b, font=f_micro)
    draw.text((px(g.col_left(1)) + sb_w, fy0 + 4 * s), src_r, fill=MUTED_RGB, font=f_zone_b if detailed else f_micro)

    pg_txt = "01 (11 pt)" if detailed else "01"
    pw = draw.textlength(pg_txt, font=f_micro)
    draw.text((px(g.col_right(12)) - pw, fy0 + 4 * s), pg_txt, fill=PRIMARY_RGB, font=f_micro)

    return img


def _build_all_23_specs(g: EditorialGrid) -> List[Dict[str, Any]]:
    rg = g.spec.row_gutter
    cg = g.spec.col_gutter
    c1 = g.col_left(1)
    c9 = g.col_left(9)

    return [
        # --- SHEET 1: Academic Core Layouts (01-06) ---
        {
            "id": "cover_editorial",
            "sheet": 1,
            "subtitle_cn": "01 学术封面（唯一允许副标题，右上大留白）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "chrome", "label": "Kicker (C1 To C9, R1, 11.5 pt)"},
                {"rect": g.cell(1, 9, 2, 3), "role": "title", "label": "Cover Display Title", "details": ["C1 To C9, R2 To R4, 44 pt Serif Bold"]},
                {"rect": g.cell(1, 8, 5, 2), "role": "text", "label": "Cover Subtitle (Optional)", "details": ["C1 To C8, R5 To R6, 18 pt"]},
                {"rect": g.cell(1, 7, 7, 2), "role": "chrome", "label": "Author And Affiliation (C1 To C7, R7 To R8)"},
                {"rect": g.cell(9, 4, 7, 2), "role": "chrome", "label": "Venue And Date (C9 To C12, R7 To R8)"},
                {"rect": g.cell(10, 3, 1, 6), "role": "void", "label": "Open Void", "details": ["C10 To C12, R1 To R6", "Negative Space"]},
            ],
        },
        {
            "id": "section_monolith",
            "sheet": 1,
            "subtitle_cn": "02 章节巨型编号过渡页（高留白节奏呼吸）",
            "zones": [
                {"rect": g.cell(1, 3, 2, 4), "role": "kpi", "label": "01", "details": ["C1 To C3, R2 To R5", "88 pt Display Numeral"]},
                {"rect": g.cell(4, 1, 2, 5), "role": "void", "label": "C4 Void", "details": ["0.75 pt Line"]},
                {"rect": g.cell(5, 7, 2, 3), "role": "title", "label": "Section Title", "details": ["C5 To C11, R2 To R4, 36 pt Bold"]},
                {"rect": g.cell(5, 7, 5, 3), "role": "text", "label": "Scope Beamer Bullets (Optional)", "details": ["C5 To C11, R5 To R7, 16.5 pt"]},
            ],
        },
        {
            "id": "thesis_asymmetric_split",
            "sheet": 1,
            "subtitle_cn": "03 非对称论点页（左四列论点与右七列要点）",
            "zones": [
                {"rect": g.cell(1, 4, 1, 4), "role": "title", "label": "Left Rail Thesis", "details": ["C1 To C4, R1 To R4", "27 pt Serif Bold"]},
                {"rect": g.cell(1, 4, 6, 3), "role": "chrome", "label": "Meta Phrases", "details": ["C1 To C4, R6 To R8, 11.5 pt"]},
                {"rect": g.cell(5, 1, 1, 8), "role": "void", "label": "C5", "details": ["Void", "No Wall"]},
                {"rect": g.cell(6, 7, 1, 1), "role": "kpi", "label": "Right Heading And Subheading (18 pt And 12.5 pt)"},
                {"rect": g.cell(6, 7, 2, 7), "role": "text", "label": "LaTeX Beamer Bullets", "details": ["C6 To C12, R2 To R8, 16.5 pt And 14.5 pt", "Native Hanging Indent, At Most Four Bullets"]},
            ],
        },
        {
            "id": "empirical_figure_dominant",
            "sheet": 1,
            "subtitle_cn": "04 主图与因果回路分栏页（R1 居中标题与 R2.5 起排）",
            "show_r2_mid": True,
            "show_2g_callout": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Single-Line Slide Title (R1 Vertically Centered, 28.0 To 32.0 pt, C1 To C12)"},
                {"rect": Rect(c1, g.row_mid(2), g.span_width(8) - cg, g.row_bottom(8) - g.row_mid(2)), "role": "figure", "label": "Main Empirical Exhibit Or Orthogonal Diagram", "details": ["C1 To C8 Minus One Gutter (7.73 in) By R2.5 To R8 (5.17 in)", "Starts At R2.5 (1.63 in), Chart Fonts 11.5 To 14.5 pt"]},
                {"rect": Rect(c9, g.row_mid(2), g.span_width(4), g.row_mid(4) - g.row_mid(2) - rg), "role": "text", "label": "Side Block 1 Heading And Subheading", "details": ["C9 To C12, R2.5 To R4.3", "18 pt Head, 12.5 pt Sub, 15 pt Body"]},
                {"rect": Rect(c9, g.row_mid(4), g.span_width(4), g.row_mid(6) - g.row_mid(4) - rg), "role": "text", "label": "Side Block 2 Or Bullets", "details": ["C9 To C12, R4.5 To R6.3", "0.50 pt Whisper Divider"]},
                {"rect": Rect(c9, g.row_mid(6), g.span_width(4), g.row_mid(8) - g.row_mid(6) - rg), "role": "text", "label": "Side Block 3 Or Bullets", "details": ["C9 To C12, R6.5 To R8.3", "Zero Orphan Tail Words"]},
            ],
        },
        {
            "id": "booktabs_table_spread",
            "sheet": 1,
            "subtitle_cn": "05 学术三线表页（R2.5 起排与右侧双指标锁平）",
            "show_r2_mid": True,
            "show_2g_callout": True,
            "gap_2g_bottom_in": g.row_mid(6) - rg,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Single-Line Slide Title (R1 Vertically Centered, 28.0 To 32.0 pt, C1 To C12)"},
                {"rect": Rect(c1, g.row_mid(2), g.span_width(8) - cg, g.row_mid(6) - rg - g.row_mid(2)), "role": "table", "label": "Booktabs Three-Line Table", "details": ["C1 To C8 Minus One Gutter By R2.5 To R5.8 (Full C1 To C12 Without Side Metrics)", "15 pt And 14.5 pt Spacious, Zero Vertical Rules"]},
                {"rect": Rect(c9, g.row_mid(2), g.span_width(4), g.row_mid(4) - g.row_mid(2) - rg), "role": "kpi", "label": "Side Metric 1 (83%)", "details": ["C9 To C12, R2.5 To R4.3", "38 pt And 14 pt Top Lock"]},
                {"rect": Rect(c9, g.row_mid(4), g.span_width(4), g.row_mid(6) - rg - g.row_mid(4)), "role": "kpi", "label": "Side Metric 2 (89%)", "details": ["C9 To C12, R4.5 To R5.8", "Bottom Locked To Table"]},
                {"rect": Rect(c1, g.row_mid(6), g.span_width(12), g.row_bottom(8) - g.row_mid(6)), "role": "text", "label": "Analytical Beamer Takeaways (C1 To C12, R6.5 To R8, 15.5 pt)"},
            ],
        },
        {
            "id": "equation_derivation",
            "sheet": 1,
            "subtitle_cn": "06 计量模型与识别假设推导页（左公式符号与右假设）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Slide Title (C1 To C10, R1, 26 pt)"},
                {"rect": g.cell(1, 7, 2, 2), "role": "figure", "label": "LaTeX Display Equation (300 DPI)", "details": ["C1 To C7, R2 To R3, 19 pt Math"]},
                {"rect": g.cell(1, 7, 4, 1), "role": "kpi", "label": "Notation Heading (C1 To C7, R4, 18 pt)"},
                {"rect": g.cell(1, 7, 5, 4), "role": "text", "label": "Model Notation Bullets", "details": ["C1 To C7, R5 To R8, 15.5 pt"]},
                {"rect": g.cell(8, 5, 2, 1), "role": "kpi", "label": "Assumptions Heading (C8 To C12, R2)"},
                {"rect": g.cell(8, 5, 3, 6), "role": "text", "label": "Identifying Assumptions", "details": ["C8 To C12, R3 To R8, 15.5 pt"]},
            ],
        },
        # --- SHEET 2: Academic Analytical Archetypes (07-12) ---
        {
            "id": "two_column_contrast",
            "sheet": 2,
            "subtitle_cn": "07 非对称双栏对比页（C6 整列留白，零中墙线）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "Slide Title (C1 To C9, R1, 26 pt)"},
                {"rect": g.cell(1, 5, 2, 1), "role": "chrome", "label": "Baseline Heading And Subheading (C1 To C5, R2)"},
                {"rect": g.cell(1, 5, 3, 6), "role": "text", "label": "Left Contrast Bullets", "details": ["C1 To C5, R3 To R8, 15.5 pt"]},
                {"rect": g.cell(6, 1, 2, 7), "role": "void", "label": "C6", "details": ["Void"]},
                {"rect": g.cell(7, 6, 2, 1), "role": "kpi", "label": "Focal Heading And Subheading (C7 To C12, R2)"},
                {"rect": g.cell(7, 6, 3, 6), "role": "text", "label": "Right Focal Bullets", "details": ["C7 To C12, R3 To R8, 16.5 pt"]},
            ],
        },
        {
            "id": "horizontal_ledger",
            "sheet": 2,
            "subtitle_cn": "08 水平编辑台账页（替代三栏卡片，横线分隔三行）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 2), "role": "title", "label": "Slide Title (C1 To C9, R1 To R2, 26 pt)"},
                {"rect": g.cell(10, 3, 1, 2), "role": "chrome", "label": "Meta Phrase (C10 To C12)"},
                {"rect": g.cell(1, 1, 3, 2), "role": "kpi", "label": "01"},
                {"rect": g.cell(2, 3, 3, 2), "role": "table", "label": "Row 1 Label (16.5 pt)"},
                {"rect": g.cell(5, 8, 3, 2), "role": "text", "label": "Row 1 Beamer Sentence (C5 To C12, R3 To R4, 16.5 pt)"},
                {"rect": g.cell(1, 1, 5, 2), "role": "kpi", "label": "02"},
                {"rect": g.cell(2, 3, 5, 2), "role": "table", "label": "Row 2 Label (16.5 pt)"},
                {"rect": g.cell(5, 8, 5, 2), "role": "text", "label": "Row 2 Beamer Sentence (C5 To C12, R5 To R6, 16.5 pt)"},
                {"rect": g.cell(1, 1, 7, 2), "role": "kpi", "label": "03"},
                {"rect": g.cell(2, 3, 7, 2), "role": "table", "label": "Row 3 Label (16.5 pt)"},
                {"rect": g.cell(5, 8, 7, 2), "role": "text", "label": "Row 3 Beamer Sentence (C5 To C12, R7 To R8, 16.5 pt)"},
            ],
        },
        {
            "id": "kpi_metric_lead",
            "sheet": 2,
            "subtitle_cn": "09 核心量化页（左侧最多两个数字，右侧解读）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 2), "role": "title", "label": "Slide Title (C1 To C10, R1 To R2, 26 pt)"},
                {"rect": g.cell(1, 5, 3, 3), "role": "kpi", "label": "Hero Metric 1", "details": ["C1 To C5, R3 To R5", "42 pt And 15 pt Label"]},
                {"rect": g.cell(1, 5, 6, 3), "role": "kpi", "label": "Hero Metric 2 (Maximum Two)", "details": ["C1 To C5, R6 To R8", "Zero Box Lines"]},
                {"rect": g.cell(6, 1, 3, 6), "role": "void", "label": "C6", "details": ["Void"]},
                {"rect": g.cell(7, 6, 3, 1), "role": "table", "label": "Right Heading (C7 To C12, R3, 18 pt)"},
                {"rect": g.cell(7, 6, 4, 5), "role": "text", "label": "Empirical Interpretation", "details": ["C7 To C12, R4 To R8, 16.5 pt"]},
            ],
        },
        {
            "id": "matrix_framework",
            "sheet": 2,
            "subtitle_cn": "10 开放式十字象限矩阵（细线十字轴，零卡片框）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Slide Title (C1 To C10, R1, 26 pt)"},
                {"rect": g.cell(2, 11, 2, 1), "role": "chrome", "label": "Horizontal Axis Label (C2 To C12, R2, 11 pt)"},
                {"rect": g.cell(1, 1, 3, 6), "role": "chrome", "label": "Y Axis", "details": ["C1"]},
                {"rect": g.cell(2, 5, 3, 3), "role": "text", "label": "Quadrant 1", "details": ["C2 To C6, R3 To R5, 16 pt And 14.5 pt"]},
                {"rect": g.cell(8, 5, 3, 3), "role": "kpi", "label": "Quadrant 2 (Focal)", "details": ["C8 To C12, R3 To R5, Accent"]},
                {"rect": g.cell(2, 5, 6, 3), "role": "text", "label": "Quadrant 3", "details": ["C2 To C6, R6 To R8, 16 pt And 14.5 pt"]},
                {"rect": g.cell(8, 5, 6, 3), "role": "text", "label": "Quadrant 4", "details": ["C8 To C12, R6 To R8, 16 pt And 14.5 pt"]},
            ],
        },
        {
            "id": "timeline_process",
            "sheet": 2,
            "subtitle_cn": "11 水平时间轴与四阶段演进页（单水平主轴）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Slide Title (C1 To C10, R1, 26 pt)"},
                {"rect": g.cell(1, 3, 2, 2), "role": "kpi", "label": "Stage 1 (C1 To C3)", "details": ["R2 Period, R3 Heading"]},
                {"rect": g.cell(4, 3, 2, 2), "role": "figure", "label": "Stage 2 Focal", "details": ["C4 To C6, R2 To R3"]},
                {"rect": g.cell(7, 3, 2, 2), "role": "kpi", "label": "Stage 3 (C7 To C9)", "details": ["R2 Period, R3 Heading"]},
                {"rect": g.cell(10, 3, 2, 2), "role": "kpi", "label": "Stage 4 (C10 To C12)", "details": ["R2 Period, R3 Heading"]},
                {"rect": g.cell(1, 3, 4, 5), "role": "text", "label": "Bullets 1", "details": ["R4 To R8, 14.5 pt"]},
                {"rect": g.cell(4, 3, 4, 5), "role": "text", "label": "Bullets 2", "details": ["R4 To R8, 14.5 pt"]},
                {"rect": g.cell(7, 3, 4, 5), "role": "text", "label": "Bullets 3", "details": ["R4 To R8, 14.5 pt"]},
                {"rect": g.cell(10, 3, 4, 5), "role": "text", "label": "Bullets 4", "details": ["R4 To R8, 14.5 pt"]},
            ],
        },
        {
            "id": "conclusion_synthesis",
            "sheet": 2,
            "subtitle_cn": "12 结论与局限收尾页（替代纯致谢页，右上安静留白）",
            "zones": [
                {"rect": g.cell(1, 7, 1, 2), "role": "title", "label": "Closing Title (C1 To C7, R1 To R2, 30 pt)"},
                {"rect": g.cell(1, 7, 3, 6), "role": "text", "label": "Takeaways And Limitations", "details": ["C1 To C7, R3 To R8, 16.5 pt Beamer Bullets"]},
                {"rect": g.cell(8, 1, 1, 8), "role": "void", "label": "C8", "details": ["Void"]},
                {"rect": g.cell(9, 4, 1, 4), "role": "void", "label": "Quiet Upper Void", "details": ["C9 To C12, R1 To R4"]},
                {"rect": g.cell(9, 4, 5, 4), "role": "chrome", "label": "Author, Contact And Code", "details": ["C9 To C12, R5 To R8, 13.5 pt And 11.5 pt"]},
            ],
        },
        # --- SHEET 3: Project Management Native Vector Archetypes (13-17) ---
        {
            "id": "gantt_roadmap",
            "sheet": 3,
            "subtitle_cn": "13 原生矢量甘特图（左四列任务与右八列周期一对一锁列）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "Gantt Title (C1 To C9, R1, 23.5 pt)"},
                {"rect": g.cell(10, 3, 1, 1), "role": "chrome", "label": "Horizon (C10 To C12)"},
                {"rect": g.cell(1, 4, 2, 1), "role": "table", "label": "Work Package (C1 To C4, R2)"},
                {"rect": g.cell(5, 8, 2, 1), "role": "table", "label": "Periods Q1 To Q8 Locked One To One To C5 To C12 (R2)"},
                {"rect": g.cell(1, 4, 3, 4), "role": "text", "label": "Task Labels", "details": ["C1 To C4, R3 To R6"]},
                {"rect": g.cell(5, 8, 3, 4), "role": "figure", "label": "Flat Vector Bars And Diamonds", "details": ["C5 To C12, R3 To R6 (Or R3 To R8)", "Accent Critical Path, Diamonds At Most 0.18 in"]},
                {"rect": g.cell(1, 12, 7, 2), "role": "text", "label": "Schedule Takeaways (C1 To C12, R7 To R8, 12 pt)"},
            ],
        },
        {
            "id": "wbs_hierarchy",
            "sheet": 3,
            "subtitle_cn": "14 原生矢量工作分解树（零卡片正交细线）",
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Work Breakdown Title (C1 To C12, R1, 22.5 pt)"},
                {"rect": g.cell(4, 6, 2, 1), "role": "kpi", "label": "Level-0 Program Root (C4 To C9, R2, 13.5 pt)"},
                {"rect": g.cell(1, 4, 3, 6), "role": "text", "label": "Package 1.1 Deliverables", "details": ["C1 To C4, R3 To R8, 10.8 pt"]},
                {"rect": g.cell(5, 4, 3, 6), "role": "text", "label": "Package 1.2 Deliverables", "details": ["C5 To C8, R3 To R8, 10.8 pt"]},
                {"rect": g.cell(9, 4, 3, 6), "role": "text", "label": "Package 1.3 Deliverables", "details": ["C9 To C12, R3 To R8, 10.8 pt"]},
            ],
        },
        {
            "id": "cpm_network",
            "sheet": 3,
            "subtitle_cn": "15 关键路径依赖网络（四阶段与双泳道正交折线）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "Critical Path Title (C1 To C9, R1, 24 pt)"},
                {"rect": g.cell(10, 3, 1, 1), "role": "chrome", "label": "Critical Path Meta"},
                {"rect": g.cell(1, 3, 2, 2), "role": "figure", "label": "A1 Critical", "details": ["Stage 0, Lane 0"]},
                {"rect": g.cell(4, 3, 2, 2), "role": "figure", "label": "A2 Critical", "details": ["Stage 1, Lane 0"]},
                {"rect": g.cell(7, 3, 2, 2), "role": "figure", "label": "A4 Critical", "details": ["Stage 2, Lane 0"]},
                {"rect": g.cell(10, 3, 2, 2), "role": "figure", "label": "A6 Critical", "details": ["Stage 3, Lane 0"]},
                {"rect": g.cell(4, 3, 4, 3), "role": "text", "label": "A3 Float", "details": ["Stage 1, Lane 1"]},
                {"rect": g.cell(7, 3, 4, 3), "role": "text", "label": "A5 Float", "details": ["Stage 2, Lane 1"]},
                {"rect": g.cell(1, 12, 7, 2), "role": "text", "label": "Critical Path Takeaways (C1 To C12, R7 To R8, 12 pt)"},
            ],
        },
        {
            "id": "raci_matrix",
            "sheet": 3,
            "subtitle_cn": "16 治理职责矩阵（三线表着色编码，零胶囊标签）",
            "zones": [
                {"rect": g.cell(1, 8, 1, 1), "role": "title", "label": "Governance Title (C1 To C8, R1, 24 pt)"},
                {"rect": g.cell(9, 4, 1, 1), "role": "chrome", "label": "R, A, C And I Legend (C9 To C12)"},
                {"rect": g.cell(1, 12, 2, 5), "role": "table", "label": "Booktabs Responsibility Matrix", "details": ["C1 To C12, R2 To R6, R In Accent Bold, A In Primary Bold"]},
                {"rect": g.cell(1, 10, 7, 2), "role": "text", "label": "Governance Takeaways (C1 To C10, R7 To R8, 12 pt)"},
            ],
        },
        {
            "id": "stage_gate",
            "sheet": 3,
            "subtitle_cn": "17 阶段门控审批页（强调色竖门线分隔阶段）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Stage-Gate Title (C1 To C10, R1, 24 pt)"},
                {"rect": g.cell(1, 4, 2, 7), "role": "text", "label": "Stage 01", "details": ["C1 To C4, R2 To R8", "Gate Tag And Criteria"]},
                {"rect": g.cell(5, 4, 2, 7), "role": "kpi", "label": "Stage 02 (Gate 1)", "details": ["C5 To C8, R2 To R8", "1.40 pt Accent Gate Line"]},
                {"rect": g.cell(9, 4, 2, 7), "role": "text", "label": "Stage 03 (Gate 2)", "details": ["C9 To C12, R2 To R8", "1.40 pt Accent Gate Line"]},
            ],
        },
        # --- SHEET 4: Multi-Panel, Architecture & Consulting Strategy Matrices (18-23) ---
        {
            "id": "multi_panel_charts",
            "sheet": 4,
            "subtitle_cn": "18 多图联动页（双栏、三栏或左栏加双图）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Multi-Panel Title (C1 To C10, R1, 24 pt)"},
                {"rect": g.cell(1, 6, 2, 1), "role": "kpi", "label": "Panel 1 Heading (C1 To C6, R2, 13.8 pt)"},
                {"rect": g.cell(7, 6, 2, 1), "role": "kpi", "label": "Panel 2 Heading (C7 To C12, R2, 13.8 pt)"},
                {"rect": g.cell(1, 6, 3, 4), "role": "figure", "label": "Chart Panel 1", "details": ["C1 To C6, R3 To R6 (5.90 By 2.92 in)"]},
                {"rect": g.cell(7, 6, 3, 4), "role": "figure", "label": "Chart Panel 2", "details": ["C7 To C12, R3 To R6 (5.90 By 2.92 in)"]},
                {"rect": g.cell(1, 6, 7, 2), "role": "text", "label": "Panel 1 Takeaways (R7 To R8, 11.6 pt)"},
                {"rect": g.cell(7, 6, 7, 2), "role": "text", "label": "Panel 2 Takeaways (R7 To R8, 11.6 pt)"},
            ],
        },
        {
            "id": "kpi_architecture_split",
            "sheet": 4,
            "subtitle_cn": "19 左栏加右水平分层架构页（C4 留白通道，零卡片）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Architecture Title (C1 To C10, R1, 24 pt)"},
                {"rect": g.cell(1, 3, 2, 7), "role": "kpi", "label": "Left Metric Rail", "details": ["C1 To C3, R2 To R8", "At Most Two Metrics"]},
                {"rect": g.cell(4, 1, 2, 7), "role": "void", "label": "C4", "details": ["Void"]},
                {"rect": g.cell(5, 8, 2, 1), "role": "table", "label": "Right Architecture Heading (C5 To C12, R2, 14 pt)"},
                {"rect": g.cell(5, 8, 3, 2), "role": "text", "label": "Layer 1 Label And Sub-Columns (R3 To R4)"},
                {"rect": g.cell(5, 8, 5, 2), "role": "figure", "label": "Layer 2 Focal Band (R5 To R6)"},
                {"rect": g.cell(5, 8, 7, 2), "role": "text", "label": "Layer 3 Label And Sub-Columns (R7 To R8)"},
            ],
        },
        {
            "id": "small_multiples_grid",
            "sheet": 4,
            "subtitle_cn": "20 同尺度四宫格小多图页（统一坐标轴对比异质性）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Small Multiples Title (C1 To C10, R1, 24 pt)"},
                {"rect": g.cell(1, 12, 2, 1), "role": "text", "label": "Top Synthesis Bullet (C1 To C12, R2, 11.6 pt)"},
                {"rect": g.cell(1, 6, 3, 3), "role": "figure", "label": "Cohort 1 (C1 To C6, R3 To R5)"},
                {"rect": g.cell(7, 6, 3, 3), "role": "figure", "label": "Cohort 2 (C7 To C12, R3 To R5)"},
                {"rect": g.cell(1, 6, 6, 3), "role": "figure", "label": "Cohort 3 (C1 To C6, R6 To R8)"},
                {"rect": g.cell(7, 6, 6, 3), "role": "figure", "label": "Cohort 4 (C7 To C12, R6 To R8)"},
            ],
        },
        {
            "id": "executive_matrix_summary",
            "sheet": 4,
            "subtitle_cn": "21 咨询高管上下同轨矩阵（上三诊断对齐下三模块）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Executive Matrix Title (C1 To C10, R1, 23 pt)"},
                {"rect": g.cell(1, 4, 2, 3), "role": "text", "label": "Top Column 1 (C1 To C4)", "details": ["R2 Head, R3 To R4"]},
                {"rect": g.cell(5, 4, 2, 3), "role": "text", "label": "Top Column 2 (C5 To C8)", "details": ["R2 Head, R3 To R4"]},
                {"rect": g.cell(9, 4, 2, 3), "role": "text", "label": "Top Column 3 (C9 To C12)", "details": ["R2 Head, R3 To R4"]},
                {"rect": g.cell(1, 12, 5, 1), "role": "kpi", "label": "R5 Matrix Thesis Band (1.50 pt Accent Top Rule, 14.5 pt)"},
                {"rect": g.cell(1, 4, 6, 2), "role": "figure", "label": "Track 1 (C1 To C4, R6 To R7)"},
                {"rect": g.cell(5, 4, 6, 2), "role": "figure", "label": "Track 2 (C5 To C8, R6 To R7)"},
                {"rect": g.cell(9, 4, 6, 2), "role": "figure", "label": "Track 3 (C9 To C12, R6 To R7)"},
                {"rect": g.cell(1, 12, 8, 1), "role": "table", "label": "R8 Spanning Row (C1 To C4 Label And C5 To C12 Text)"},
            ],
        },
        {
            "id": "strategy_evidence_split",
            "sheet": 4,
            "subtitle_cn": "22 证据与方案拆分页（紧凑三线表与三圆交集图）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Strategy Split Title (C1 To C10, R1, 23 pt)"},
                {"rect": g.cell(1, 5, 2, 3), "role": "table", "label": "Left Top Table (C1 To C5, R2 To R4)"},
                {"rect": g.cell(1, 5, 5, 4), "role": "table", "label": "Left Bottom Table Or Bullets (R5 To R8)"},
                {"rect": g.cell(6, 1, 2, 7), "role": "void", "label": "C6", "details": ["Void"]},
                {"rect": g.cell(7, 6, 2, 3), "role": "table", "label": "Right Top Table (C7 To C12, R2 To R4)"},
                {"rect": g.cell(7, 3, 5, 4), "role": "text", "label": "Bullets", "details": ["C7 To C9, R5 To R8"]},
                {"rect": g.cell(10, 3, 5, 4), "role": "figure", "label": "Venn Diagram", "details": ["C10 To C12, R5 To R8"]},
            ],
        },
        {
            "id": "swimlane_strategy_matrix",
            "sheet": 4,
            "subtitle_cn": "23 横向泳道策略矩阵（左三等高泳道与右双模块）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "Swimlane Title (C1 To C10, R1, 23 pt)"},
                {"rect": g.cell(1, 7, 2, 1), "role": "kpi", "label": "Left Swimlane Heading (C1 To C7, R2, 13.2 pt)"},
                {"rect": g.cell(1, 2, 3, 2), "role": "table", "label": "Track 01"},
                {"rect": g.cell(3, 5, 3, 2), "role": "text", "label": "Lane 1 Content (C3 To C7, R3 To R4)"},
                {"rect": g.cell(1, 2, 5, 2), "role": "figure", "label": "Track 02"},
                {"rect": g.cell(3, 5, 5, 2), "role": "text", "label": "Lane 2 Content (C3 To C7, R5 To R6)"},
                {"rect": g.cell(1, 2, 7, 2), "role": "table", "label": "Track 03"},
                {"rect": g.cell(3, 5, 7, 2), "role": "text", "label": "Lane 3 Content (C3 To C7, R7 To R8)"},
                {"rect": g.cell(8, 1, 2, 7), "role": "void", "label": "C8", "details": ["Void"]},
                {"rect": g.cell(9, 4, 2, 3), "role": "kpi", "label": "Right Top Block", "details": ["C9 To C12, R2 To R4"]},
                {"rect": g.cell(9, 4, 5, 4), "role": "text", "label": "Right Bottom Block", "details": ["C9 To C12, R5 To R8"]},
            ],
        },
        {
            "id": "research_report_synthesis",
            "sheet": 4,
            "subtitle_cn": "24 研报与答辩三段式综合页（论点先行，中图，细线结论）",
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Single-Line Slide Title (R1 Vertically Centered, 26 To 29 pt, C1 To C12)"},
                {"rect": g.cell(1, 12, 2, 1), "role": "text", "label": "Argument-First Synthesis Lead Bullets (C1 To C12, R2, 13.8 pt, Max Two)"},
                {"rect": g.cell(1, 12, 3, 5), "role": "figure", "label": "Research-Report Flowchart Or Line-Art Redrawn Exhibit", "details": ["C1 To C12, R3 To R7 (12.00 By 3.88 in)", "Five-Tier Box Grammar: Solid Header, Accent Hub, Soft Tint, Hairline Steps"]},
                {"rect": g.cell(1, 12, 8, 1), "role": "kpi", "label": "Hairline-Anchored Conclusion Takeaway (C1 To C12, R8, 13.5 pt, Zero Dark Bar)"},
            ],
        },
        {
            "id": "team_platform_grid",
            "sheet": 4,
            "subtitle_cn": "25 团队与科研平台开放栅格页（无卡片无胶囊标签）",
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Team And Research Platform Title (C1 To C12, R1, 26 To 29 pt)"},
                {"rect": g.cell(1, 12, 2, 1), "role": "text", "label": "Lead Synthesis Bullets (C1 To C12, R2, 13.6 pt)"},
                {"rect": g.cell(1, 3, 3, 4), "role": "kpi", "label": "Lead PI", "details": ["C1 To C3, R3 To R6", "Accent Top Rule"]},
                {"rect": g.cell(4, 3, 3, 4), "role": "text", "label": "Co-PI 02", "details": ["C4 To C6, R3 To R6", "Primary Top Rule"]},
                {"rect": g.cell(7, 3, 3, 4), "role": "text", "label": "Co-PI 03", "details": ["C7 To C9, R3 To R6", "Primary Top Rule"]},
                {"rect": g.cell(10, 3, 3, 4), "role": "text", "label": "Co-PI 04", "details": ["C10 To C12, R3 To R6", "Primary Top Rule"]},
                {"rect": g.cell(1, 12, 7, 2), "role": "table", "label": "Hairline-Anchored Facility And Platform Strip (C1 To C12, R7 To R8)"},
            ],
        },
        {
            "id": "regression_visual_split",
            "sheet": 4,
            "subtitle_cn": "26 极简双栏实证拆分页（悬垂基线柱图加圆环连线图）",
            "show_r2_mid": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Empirical Findings Display Title (C1 To C12, R1, 26 To 28 pt)"},
                {"rect": g.cell(1, 3, 3, 2), "role": "kpi", "label": "Metric 01", "details": ["C1 To C3, R3 To R4"]},
                {"rect": g.cell(4, 3, 3, 2), "role": "kpi", "label": "Metric 02", "details": ["C4 To C6, R3 To R4"]},
                {"rect": g.cell(1, 6, 5, 4), "role": "figure", "label": "Hanging Baseline Bar Chart", "details": ["C1 To C6, R5 To R8"]},
                {"rect": g.cell(7, 6, 3, 4), "role": "figure", "label": "Circular Node-Link Metrics", "details": ["C7 To C12, R3 To R6"]},
                {"rect": g.cell(7, 6, 7, 2), "role": "text", "label": "Interpretive Takeaway (C7 To C12, R7 To R8, 12.5 pt)"},
            ],
        },
        {
            "id": "table_chart_diagnosis",
            "sheet": 4,
            "subtitle_cn": "27 多视图联合诊断页（赢家高亮表加气泡图加四格诊断）",
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Multi-View Diagnosis Title (C1 To C12, R1, 26 To 27.5 pt)"},
                {"rect": g.cell(1, 12, 2, 3), "role": "table", "label": "Winner-Cell Highlighted Booktabs Table (C1 To C12, R2 To R4)"},
                {"rect": g.cell(1, 6, 5, 4), "role": "figure", "label": "Entity-Locked Bubble Matrix", "details": ["C1 To C6, R5 To R8"]},
                {"rect": g.cell(7, 3, 5, 2), "role": "kpi", "label": "Entity 1", "details": ["C7 To C9, R5 To R6"]},
                {"rect": g.cell(10, 3, 5, 2), "role": "kpi", "label": "Entity 2", "details": ["C10 To C12, R5 To R6"]},
                {"rect": g.cell(7, 3, 7, 2), "role": "kpi", "label": "Entity 3", "details": ["C7 To C9, R7 To R8"]},
                {"rect": g.cell(10, 3, 7, 2), "role": "kpi", "label": "Entity 4", "details": ["C10 To C12, R7 To R8"]},
            ],
        },
        {
            "id": "curve_minibar_dashboard",
            "sheet": 4,
            "subtitle_cn": "28 三栏留存与赢家仪表页（衰减曲线加迷你柱加结论）",
            "show_r2_mid": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Retention And Stage Winners Title (C1 To C12, R1, 26 To 27.5 pt)"},
                {"rect": g.cell(1, 6, 3, 6), "role": "figure", "label": "Multi-Curve With Callouts", "details": ["C1 To C6, R3 To R8", "R2.5 Mist Header Strip"]},
                {"rect": g.cell(7, 3, 3, 6), "role": "figure", "label": "Winner Mini-Bars", "details": ["C7 To C9, R3 To R8"]},
                {"rect": g.cell(10, 3, 3, 3), "role": "kpi", "label": "Takeaway 01", "details": ["C10 To C12, R3 To R5"]},
                {"rect": g.cell(10, 3, 6, 3), "role": "kpi", "label": "Takeaway 02", "details": ["C10 To C12, R6 To R8"]},
            ],
        },
        {
            "id": "dark_sidebar_split",
            "sheet": 4,
            "subtitle_cn": "29 深色主色侧栏研报页（左实底指标侧栏加右纯白图与启示）",
            "zones": [
                {"rect": g.cell(1, 4, 1, 8), "role": "kpi", "label": "Solid Primary Sidebar", "details": ["C1 To C4, R1 To R8", "White Title + 3 KPIs"]},
                {"rect": g.cell(5, 8, 1, 6), "role": "figure", "label": "Primary Exhibit / Bar + Callout", "details": ["C5 To C12, R1 To R6"]},
                {"rect": g.cell(5, 3, 7, 2), "role": "kpi", "label": "Focal Ratio", "details": ["C5 To C7, R7 To R8"]},
                {"rect": g.cell(8, 5, 7, 2), "role": "text", "label": "Implication Strip", "details": ["C8 To C12, R7 To R8"]},
            ],
        },
        {
            "id": "composed_grid",
            "sheet": 4,
            "subtitle_cn": "30 四维组合范式页（构图×分隔×面线×证据自由组合）",
            "show_r2_mid": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Compositional Paradigm Title (C1 To C12, R1)"},
                {"rect": g.cell(1, 7, 3, 5), "role": "figure", "label": "Zone 1 (Chart / Table / Open)", "details": ["composition x divider x surface"]},
                {"rect": g.cell(8, 5, 3, 5), "role": "text", "label": "Zone 2 (Evidence / Metrics / Layers)", "details": ["Zero Template Cloning"]},
                {"rect": g.cell(1, 12, 8, 1), "role": "kpi", "label": "Optional Bottom Strip (Hairline / Outlined / Solid)"},
            ],
        },
        {
            "id": "magazine_spread",
            "sheet": 4,
            "subtitle_cn": "31 国际杂志跨页版式（超大主数据或引语加右栏实证）",
            "show_r2_mid": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "Magazine Spread Title (C1 To C12, R1, 28.5 pt)"},
                {"rect": g.cell(1, 5, 3, 4), "role": "kpi", "label": "Monumental Pull-Stat Or Pull-Quote", "details": ["C1 To C5, R2.5 To R6 (63 To 72 pt)"]},
                {"rect": g.cell(1, 5, 7, 2), "role": "text", "label": "Comparison Sub-Metrics (R7 To R8)"},
                {"rect": g.cell(7, 6, 3, 3), "role": "figure", "label": "Right Exhibit Chart (C7 To C12, R2.5 To R5)"},
                {"rect": g.cell(7, 6, 6, 3), "role": "table", "label": "Booktabs Table Or Bullets (R6 To R8)"},
            ],
        },
    ]


def _draw_grid_spec_card(g: EditorialGrid, width_px: int = 1120) -> Image.Image:
    """Open editorial typographic specification block (zero card box, pure hairline anchor rules)."""
    dpi = width_px / g.spec.slide_width
    height_px = int(round(g.spec.slide_height * dpi))
    img = Image.new("RGB", (width_px, height_px), PAPER_RGB)
    draw = ImageDraw.Draw(img)
    s = width_px / 1120.0

    f_title = _load_font(True, int(round(20 * s)), serif=True)
    f_sec = _load_font(True, int(round(13 * s)), cjk=True)
    f_body = _load_font(False, int(round(12 * s)), cjk=True)
    f_mono = _load_font(True, int(round(12 * s)))

    pad = int(round(32 * s))
    # Single crisp top Booktabs anchor line only (zero outer card border!)
    draw.line([(pad, int(round(16 * s))), (width_px - pad, int(round(16 * s)))], fill=PRIMARY_RGB, width=2)
    draw.text((pad, int(round(28 * s))), "12x8 Grid Constants And Hard Constraints", fill=PRIMARY_RGB, font=f_title)
    draw.line([(pad, int(round(62 * s))), (width_px - pad, int(round(62 * s)))], fill=HAIR_RGB, width=1)

    col1_x = pad
    col2_x = int(round(width_px * 0.52))
    y = int(round(80 * s))
    lh = int(round(26 * s))

    draw.text((col1_x, y), "1. Canvas And Grid Geometry", fill=ACCENT_RGB, font=f_sec)
    y1 = y + int(round(28 * s))
    geom_rows = [
        ("Slide Canvas:", "13.333 By 7.500 in (16:9 Widescreen)"),
        ("Paper Default:", "#FFFFFF Pure White Canvas"),
        ("Outer Margin X:", "0.667 in Left And Right (12.00 in Width)"),
        ("Twelve Columns:", "0.817 in Width, 0.200 in Single Gutter"),
        ("Split Channel:", "0.400 in Double Gutter Between C8 And C9"),
        ("Content Band Y:", "0.500 in (R1 Top) To 6.800 in (R8 Bottom)"),
        ("Eight Rows:", "0.656 in Height, 0.150 in Row Gutter"),
        ("Half-Row Rails:", "R2.5 1.634 in, R4.5 3.247 in, R6.5 4.859 in"),
        ("Footer Rail:", "y = 7.028 in, Bold Source And Page Number"),
    ]
    for k, v in geom_rows:
        draw.text((col1_x, y1), k, fill=PRIMARY_RGB, font=f_mono)
        draw.text((col1_x + int(round(138 * s)), y1), v, fill=INK_RGB, font=f_body)
        y1 += lh

    draw.text((col2_x, y), "2. Typography And Hard Bans", fill=ACCENT_RGB, font=f_sec)
    y2 = y + int(round(28 * s))
    rule_rows = [
        ("Slide Title:", "28.0 To 32.0 pt Serif Bold Centered In R1"),
        ("Side Heading:", "18.0 pt Heading, 12.5 pt Accent Subheading"),
        ("Side Body:", "15.0 pt Block Copy, 15.5 pt Beamer L1"),
        ("Chart Fonts:", "14.5 pt Title, 12.5 pt Axis, 11.5 pt Tick"),
        ("Table Scale:", "15.0 And 14.5 pt Spacious, Zero Vert Rules"),
        ("Ban 01:", "Zero Top Header, Running Footer Or Shadow"),
        ("Ban 02:", "Zero Slide Subtitle Or Title Underline"),
        ("Ban 03:", "Zero Cards, Pills, Or Low-DPI Upscaling"),
        ("Ban 04:", "Zero Orphan Words, Auto OOXML Alt Text"),
    ]
    for k, v in rule_rows:
        col_k = ACCENT_RGB if k.startswith("Ban") else PRIMARY_RGB
        draw.text((col2_x, y2), k, fill=col_k, font=f_mono)
        draw.text((col2_x + int(round(118 * s)), y2), v, fill=INK_RGB, font=f_body)
        y2 += lh

    by = height_px - int(round(56 * s))
    draw.line([(pad, by - int(round(10 * s))), (width_px - pad, by - int(round(10 * s)))], fill=HAIR_RGB, width=1)
    draw.text((pad, by), "Source: Machine-Readable Coordinates Stored In templates/grid_blueprint_registry.json (v4.0.0).", fill=MUTED_RGB, font=f_body)
    draw.line([(pad, height_px - int(round(16 * s))), (width_px - pad, height_px - int(round(16 * s)))], fill=PRIMARY_RGB, width=2)
    return img


def _setup_cad_matplotlib() -> Any:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [
                "Noto Sans CJK SC",
                "Source Han Sans SC",
                "Hiragino Sans GB",
                "STHeiti",
                "PT Sans",
                "DejaVu Sans",
            ],
            "font.serif": [
                "PT Serif",
                "Source Serif 4",
                "Noto Serif",
                "DejaVu Serif",
            ],
            "axes.unicode_minus": False,
            "figure.facecolor": PAPER_HEX,
            "savefig.facecolor": PAPER_HEX,
        }
    )
    return plt


def _cad_dim_h(ax, x1: float, x2: float, y_dim: float, y_ref: float, label: str, color: str = MUTED_HEX, fs: float = 8.4) -> None:
    """ISO 128 horizontal dimension line in strictly restrained editorial neutral/primary."""
    sgn = 1.0 if y_dim >= y_ref else -1.0
    ax.plot([x1, x1], [y_ref, y_dim + sgn * 0.14], color=color, lw=0.65, alpha=0.85)
    ax.plot([x2, x2], [y_ref, y_dim + sgn * 0.14], color=color, lw=0.65, alpha=0.85)
    ax.annotate(
        "", xy=(x2, y_dim), xytext=(x1, y_dim),
        arrowprops={"arrowstyle": "<->,head_width=0.16,head_length=0.26", "color": color, "lw": 0.85},
        zorder=8,
    )
    ax.text(
        (x1 + x2) / 2.0, y_dim, f" {label} ",
        ha="center", va="center", fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.10", "facecolor": PAPER_HEX, "edgecolor": "none"},
        zorder=9,
    )


def _cad_dim_v(ax, y1: float, y2: float, x_dim: float, x_ref: float, label: str, color: str = MUTED_HEX, fs: float = 8.2) -> None:
    """ISO 128 vertical dimension line in strictly restrained editorial neutral/primary."""
    sgn = 1.0 if x_dim >= x_ref else -1.0
    ax.plot([x_ref, x_dim + sgn * 0.14], [y1, y1], color=color, lw=0.65, alpha=0.85)
    ax.plot([x_ref, x_dim + sgn * 0.14], [y2, y2], color=color, lw=0.65, alpha=0.85)
    ax.annotate(
        "", xy=(x_dim, y2), xytext=(x_dim, y1),
        arrowprops={"arrowstyle": "<->,head_width=0.16,head_length=0.26", "color": color, "lw": 0.85},
        zorder=8,
    )
    ax.text(
        x_dim, (y1 + y2) / 2.0, f" {label} ",
        ha="center", va="center", rotation=90, fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.09", "facecolor": PAPER_HEX, "edgecolor": "none"},
        zorder=9,
    )


def _cad_anchor(ax, x: float, y: float, tag: str, dx: float = 0.14, dy: float = -0.14, color: str = ACCENT_HEX, fs: float = 7.2) -> None:
    """Draw engineering crosshair datum node `⊕` with exact coordinate label."""
    from matplotlib.patches import Circle
    r = 0.08
    ax.add_patch(Circle((x, y), r, facecolor=PAPER_HEX, edgecolor=color, lw=1.0, zorder=10))
    ax.plot([x - r * 1.45, x + r * 1.45], [y, y], color=color, lw=0.85, zorder=11)
    ax.plot([x, x], [y - r * 1.45, y + r * 1.45], color=color, lw=0.85, zorder=11)
    ha = "left" if dx >= 0 else "right"
    va = "bottom" if dy >= 0 else "top"
    ax.text(
        x + dx, y + dy, tag, ha=ha, va=va, fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.06", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.92},
        zorder=12,
    )


def _render_slide_grid_spec(g: EditorialGrid, out_path: Path) -> Path:
    """
    Slide Blueprint 01: 16:9 Slide Grid Layout And Side-Rail Typography Specification.
    Strictly dogfoods Rules 01-06: pure white paper, 1 Primary + 1 Accent + Neutrals,
    zero card frames, commanding editorial display title.
    """
    plt = _setup_cad_matplotlib()
    from matplotlib.patches import Arc, Rectangle

    fig = plt.figure(figsize=(15.5, 10.8), dpi=180)
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg.set_xlim(0, 100)
    bg.set_ylim(0, 100)
    bg.axis("off")

    # Commanding display title (enlarged to 23.5 pt Georgia Bold — unmistakable hierarchy!)
    bg.text(
        3.2, 95.4,
        "16:9 Slide Grid Layout And Side-Rail Typography Specification",
        fontsize=23.5, fontweight="bold", color=PRIMARY_HEX, va="center",
        fontfamily="PT Serif",
    )
    bg.text(
        96.8, 95.4,
        "Guide 01",
        fontsize=12.0, fontweight="bold", color=ACCENT_HEX, ha="right", va="center",
    )

    # --- TOP MAIN VIEW: 16:9 Slide (0..13.333 in x 0..7.5 in, y inverted) ---
    ax = fig.add_axes([0.035, 0.360, 0.93, 0.545])
    ax.set_xlim(-1.45, 14.75)
    ax.set_ylim(8.25, -1.25)
    ax.set_aspect("equal")
    ax.axis("off")

    sw, sh = g.spec.slide_width, g.spec.slide_height
    cg, rg = g.spec.col_gutter, g.spec.row_gutter
    c1, c8_in, c9, c12_r = g.col_left(1), g.col_right(8) - cg, g.col_left(9), g.col_right(12)
    r1_t, r1_b, r2_m = g.row_top(1), g.row_bottom(1), g.row_mid(2)
    r4_m, r6_m, r8_b = g.row_mid(4), g.row_mid(6), g.row_bottom(8)
    ft_t = g.spec.footer_top

    # Slide paper perimeter
    ax.add_patch(Rectangle((0, 0), sw, sh, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.4, zorder=1))

    # 12x8 neutral construction grid (strictly neutral grey hairlines)
    for c in range(1, 13):
        x0, x1 = g.col_left(c), g.col_right(c)
        ax.add_patch(Rectangle((x0, g.spec.content_top), x1 - x0, g.spec.content_bottom - g.spec.content_top, facecolor="#F8F9FB", edgecolor="none", zorder=0))
        ax.plot([x0, x0], [0.42, 6.94], color=HAIR_HEX, lw=0.55, ls=":", zorder=2)
        ax.plot([x1, x1], [0.42, 6.94], color=HAIR_HEX, lw=0.55, ls=":", zorder=2)
        ax.text((x0 + x1) / 2.0, 0.56, f"C{c}", ha="center", va="center", fontsize=8.0, fontweight="bold", color=MUTED_HEX, zorder=4)

    for r in range(1, 9):
        y0, y1 = g.row_top(r), g.row_bottom(r)
        ax.plot([0.30, sw - 0.30], [y0, y0], color="#E4E8EE", lw=0.45, ls=":", zorder=2)
        ax.plot([0.30, sw - 0.30], [y1, y1], color="#E4E8EE", lw=0.45, ls=":", zorder=2)
        ax.text(0.28, (y0 + y1) / 2.0, f"R{r}", ha="center", va="center", fontsize=8.0, fontweight="bold", color=MUTED_HEX, zorder=4)

    # Half-row rails (R2.5 in Accent, R4.5 and R6.5 in Muted)
    for r_i, ym in ((2, r2_m), (4, r4_m), (6, r6_m)):
        col_r = ACCENT_HEX if r_i == 2 else MUTED_HEX
        ax.plot([0.42, sw + 0.04], [ym, ym], color=col_r, lw=1.1 if r_i == 2 else 0.7, ls="--", zorder=3)
        ax.text(c12_r + 0.08, ym - 0.06, f"R{r_i}.5", ha="left", va="bottom", fontsize=7.2, fontweight="bold", color=col_r, zorder=5)

    # Title slot (R1 centered — whisper tint, single Primary outline, larger commanding title text)
    ax.add_patch(Rectangle((c1, r1_t), c12_r - c1, r1_b - r1_t, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=1.2, zorder=4))
    ax.text((c1 + c12_r) / 2.0, (r1_t + r1_b) / 2.0, "Slide Main Title (C1 To C12, R1 Centered, 28.0 To 32.0 pt Serif Bold)", ha="center", va="center", fontsize=10.2, fontweight="bold", color=PRIMARY_HEX, fontfamily="PT Serif", zorder=5)

    # Main Exhibit Zone (single Accent focal tint)
    ax.add_patch(Rectangle((c1, r2_m), c8_in - c1, r8_b - r2_m, facecolor=ACCENT_WASH_HEX, edgecolor=ACCENT_HEX, lw=1.4, zorder=4))
    ax.text(
        (c1 + c8_in) / 2.0, (r2_m + r8_b) / 2.0,
        "Main Empirical Exhibit Or Orthogonal Diagram\nWidth 7.73 in (C1 To C8 Minus 1g) By Height 5.17 in (R2.5 To R8)\nChart Fonts: Title 14.5 pt, Axis And Node 12.5 pt, Tick 11.5 pt",
        ha="center", va="center", fontsize=8.3, fontweight="bold", color=PRIMARY_HEX, linespacing=1.48,
        bbox={"boxstyle": "square,pad=0.25", "facecolor": ACCENT_WASH_HEX, "edgecolor": "none", "alpha": 0.90},
        zorder=6,
    )

    # 2g Double-Gutter Channel (0.40 in)
    ax.plot([c8_in, c8_in], [r2_m, r8_b], color=ACCENT_HEX, lw=0.8, ls=":", zorder=4)
    ax.plot([c9, c9], [r2_m, r8_b], color=ACCENT_HEX, lw=0.8, ls=":", zorder=4)
    ax.text((c8_in + c9) / 2.0, (r2_m + r8_b) / 2.0, "2g\n0.40\"", ha="center", va="center", fontsize=6.9, fontweight="bold", color=ACCENT_HEX, zorder=5)

    # 3 Equal Open Side-Rail Blocks (top anchor hairline only — zero boxed cards!)
    b_h = r4_m - r2_m - rg
    blk_specs = [
        (r2_m, "Side Block 1 (Detail A 2:1)", "18.0 pt Head, 12.5 pt Sub, 15.0 pt Body"),
        (r4_m, "Side Block 2 Or Bullets (R4.5)", "0.50 pt Whisper Rule At y = 3.37 in"),
        (r6_m, "Side Block 3 Or Bullets (R6.5)", "0.50 pt Whisper Rule, Zero Orphan Words"),
    ]
    for idx_b, (by0, b_lbl, b_sub) in enumerate(blk_specs):
        ax.add_patch(Rectangle((c9, by0), c12_r - c9, b_h, facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.8, zorder=4))
        ax.plot([c9, c12_r], [by0, by0], color=PRIMARY_HEX, lw=1.3, zorder=5)
        if idx_b > 0:
            hy = by0 - rg * 0.5
            ax.plot([c9, c12_r], [hy, hy], color=HAIR_HEX, lw=0.8, zorder=5)
        ax.text((c9 + c12_r) / 2.0, by0 + b_h * 0.40, b_lbl, ha="center", va="center", fontsize=7.8, fontweight="bold", color=PRIMARY_HEX, zorder=5)
        ax.text((c9 + c12_r) / 2.0, by0 + b_h * 0.68, b_sub, ha="center", va="center", fontsize=6.8, color=MUTED_HEX, zorder=5)

    # Dashed Accent callout around Side Block 1 -> Detail A
    ax.add_patch(Rectangle((c9 - 0.08, r2_m - 0.08), (c12_r - c9) + 0.16, b_h + 0.16, facecolor="none", edgecolor=ACCENT_HEX, lw=1.2, ls="--", zorder=8))
    ax.text(c12_r, r2_m - 0.14, "Detail A (2:1)", ha="right", va="bottom", fontsize=7.4, fontweight="bold", color=ACCENT_HEX, zorder=9)

    # Open Footer Rail (no heavy boxes!)
    ax.plot([c1, c12_r], [ft_t - 0.04, ft_t - 0.04], color=HAIR_HEX, lw=0.7, zorder=4)
    ax.text(c1 + 0.16, ft_t + g.spec.footer_height * 0.62, "Source:", ha="left", va="center", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, zorder=5)
    ax.text(c1 + 0.88, ft_t + g.spec.footer_height * 0.62, "Bold Prefix And Regular Citation Text (10.5 pt, C1 To C10, y = 7.03 in)", ha="left", va="center", fontsize=7.8, color=MUTED_HEX, zorder=5)
    ax.text(c12_r, ft_t + g.spec.footer_height * 0.62, "01 (11 pt)", ha="right", va="center", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, zorder=5)

    # Exterior ISO Dimension Chains (strictly Primary & Muted — zero extra colors!)
    _cad_dim_h(ax, 0.0, c1, -0.40, 0.0, "0.67\"", fs=7.5)
    _cad_dim_h(ax, c1, c8_in, -0.40, r2_m, "7.73\" (C1 To C8 Minus 1g)", color=PRIMARY_HEX, fs=8.0)
    ax.plot([c8_in, c8_in], [r2_m, -0.54], color=ACCENT_HEX, lw=0.65, alpha=0.85)
    ax.plot([c9, c9], [r2_m, -0.54], color=ACCENT_HEX, lw=0.65, alpha=0.85)
    ax.annotate("", xy=(c9, -0.40), xytext=(c8_in, -0.40), arrowprops={"arrowstyle": "<->,head_width=0.14,head_length=0.18", "color": ACCENT_HEX, "lw": 0.85}, zorder=8)
    ax.text((c8_in + c9) / 2.0, -0.64, "0.40\"", ha="center", va="center", fontsize=7.4, fontweight="bold", color=ACCENT_HEX, zorder=9)
    _cad_dim_h(ax, c9, c12_r, -0.40, r2_m, "3.87\" (C9 To C12)", color=PRIMARY_HEX, fs=8.0)
    _cad_dim_h(ax, c12_r, sw, -0.40, 0.0, "0.67\"", fs=7.5)
    _cad_dim_h(ax, 0.0, sw, -0.98, 0.0, "Total 16:9 Canvas Width 13.333 in (Printable 12.000 in)", color=PRIMARY_HEX, fs=8.4)

    _cad_dim_v(ax, 0.0, r1_t, -0.45, 0.0, "0.50\"", fs=7.4)
    _cad_dim_v(ax, r1_t, r1_b, -0.45, c1, "0.66\"", fs=7.4)
    _cad_dim_v(ax, r2_m, r8_b, -0.45, c1, "5.17\" (R2.5 To R8)", color=PRIMARY_HEX, fs=8.0)
    _cad_dim_v(ax, 0.0, sh, -1.05, 0.0, "Total Canvas Height 7.500 in", color=PRIMARY_HEX, fs=8.2)

    _cad_dim_v(ax, r2_m, r2_m + b_h, sw + 0.45, c12_r, "1.46\"", fs=7.4)
    _cad_dim_v(ax, r4_m, r4_m + b_h, sw + 0.45, c12_r, "1.46\"", fs=7.4)
    _cad_dim_v(ax, r6_m, r6_m + b_h, sw + 0.45, c12_r, "1.46\"", fs=7.4)
    _cad_dim_v(ax, 0.0, r2_m, sw + 1.02, sw, "R2.5 = 1.63\"", color=ACCENT_HEX, fs=7.8)

    # Coordinate Anchor Crosshairs + Subtle Primary/Muted Euclidean Golden Construction Overlay
    _cad_anchor(ax, c1, r1_t, "P0 (0.67, 0.50)", dx=0.14, dy=-0.16, color=PRIMARY_HEX)
    _cad_anchor(ax, c1, r2_m, "P1 (0.67, 1.63)", dx=0.14, dy=0.14, color=ACCENT_HEX)
    _cad_anchor(ax, c8_in, r2_m, "P2 (8.40, 1.63)", dx=-0.16, dy=0.14, color=ACCENT_HEX)
    _cad_anchor(ax, c9, r2_m, "P3 (8.80, 1.63)", dx=0.14, dy=0.14, color=PRIMARY_HEX)
    _cad_anchor(ax, c1, ft_t, "P4 (0.67, 7.03)", dx=0.14, dy=-0.30, color=PRIMARY_HEX)

    gc = g.golden_construction()
    eyes = g.harmonic_eye_points()
    ax_p, ay_p = gc["A"]
    bx_p, by_p = gc["B"]
    kx_p, ky_p = gc["K"]
    gx_p, gy_p = gc["G_phi"]
    ax.plot([ax_p, bx_p], [ay_p, by_p], color=MUTED_HEX, lw=0.8, ls="-.", alpha=0.55, zorder=5)
    ang_b_k = math.degrees(math.atan2(ky_p - by_p, kx_p - bx_p))
    ax.add_patch(Arc((bx_p, by_p), 2 * gc["R1"], 2 * gc["R1"], angle=0, theta1=90.0, theta2=ang_b_k, edgecolor=MUTED_HEX, lw=0.95, ls="--", alpha=0.65, zorder=5))
    ang_a_k = math.degrees(math.atan2(ky_p - ay_p, kx_p - ax_p))
    ax.add_patch(Arc((ax_p, ay_p), 2 * gc["R2"], 2 * gc["R2"], angle=0, theta1=ang_a_k, theta2=0.0, edgecolor=ACCENT_HEX, lw=1.05, ls="--", alpha=0.72, zorder=5))
    ax.scatter([kx_p, gx_p, eyes["NE"][0]], [ky_p, gy_p, eyes["NE"][1]], s=24, color=ACCENT_HEX, zorder=9)
    ax.text(kx_p - 0.14, ky_p - 0.14, "K", ha="right", va="bottom", fontsize=7.2, fontweight="bold", color=ACCENT_HEX, zorder=10)
    ax.text(gx_p, gy_p - 0.12, f"G_phi ({gx_p:.2f}\")", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color=ACCENT_HEX,
            bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=10)
    ax.text(eyes["NE"][0] + 0.10, eyes["NE"][1] + 0.14, "E2", ha="left", va="top", fontsize=6.9, fontweight="bold", color=ACCENT_HEX, zorder=10)

    # --- OPEN BOTTOM EDITORIAL TIER (ZERO BOXED CARDS! Pure Top Hairline + Whitespace!) ---
    # Column 1 (left 41%): Detail A (2:1) Side-Rail Heading + Subheading + Body Anatomy
    ax_a = fig.add_axes([0.032, 0.045, 0.415, 0.295])
    ax_a.set_xlim(0, 10)
    ax_a.set_ylim(0, 6.2)
    ax_a.axis("off")
    ax_a.plot([0, 10], [6.05, 6.05], color=PRIMARY_HEX, lw=1.4)
    ax_a.text(0.0, 5.52, "01   Side Heading And Subheading Scale", fontsize=12.6, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")

    bx0, bx1 = 0.15, 5.35
    ax_a.plot([0.0, 5.55], [4.92, 4.92], color=ACCENT_HEX, lw=0.95, ls="--")
    ax_a.text(0.0, 5.04, "R2.5 Start (1.63 in)", fontsize=7.4, fontweight="bold", color=ACCENT_HEX)

    # Open typography specimen (zero enclosing boxes!)
    ax_a.text(bx0, 4.46, "Manage Boarding Interface", fontsize=13.0, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")
    ax_a.annotate("Side Heading: 18.0 pt\nSerif Bold, Primary, LH 1.06", xy=(bx1, 4.46), xytext=(5.95, 4.46),
                  arrowprops={"arrowstyle": "->", "color": PRIMARY_HEX, "lw": 0.85}, fontsize=7.8, fontweight="bold", color=PRIMARY_HEX, va="center")

    ax_a.text(bx0, 3.74, "ACTS AT PLATFORM", fontsize=9.8, fontweight="bold", color=ACCENT_HEX, va="center")
    ax_a.annotate("Side Subheading: 12.5 pt\nSans Bold, Accent, +60 Track", xy=(bx1, 3.74), xytext=(5.95, 3.70),
                  arrowprops={"arrowstyle": "->", "color": ACCENT_HEX, "lw": 0.95}, fontsize=7.8, fontweight="bold", color=ACCENT_HEX, va="center")

    ax_a.text(bx0, 2.86, "Train-load indicators and batch release", fontsize=10.0, color=INK_HEX, va="center")
    ax_a.text(bx0, 2.34, "shorten dwell time for peak crowds.", fontsize=10.0, color=INK_HEX, va="center")
    ax_a.annotate("Side Body: 15.0 pt (Beamer 15.5 pt)\nSans Regular, Ink, Zero Orphans", xy=(bx1, 2.60), xytext=(5.95, 2.58),
                  arrowprops={"arrowstyle": "->", "color": MUTED_HEX, "lw": 0.85}, fontsize=7.8, color=INK_HEX, va="center")

    ax_a.plot([bx0, bx1], [1.60, 1.60], color=HAIR_HEX, lw=1.0)
    ax_a.annotate("0.50 pt Whisper Divider\nAt R4.5 Minus 0.5 rg (3.37 in)", xy=(bx1, 1.60), xytext=(5.95, 1.56),
                  arrowprops={"arrowstyle": "->", "color": MUTED_HEX, "lw": 0.75}, fontsize=7.5, color=MUTED_HEX, va="center")

    ax_a.text(0.0, 0.55, "注：顶标题下方严禁副标题，侧栏模块允许用 side_blocks.subhead 或 right_subtitle 放置 12.5 pt 强调色侧边副标题。", fontsize=7.8, color=MUTED_HEX, va="center", wrap=True)

    # Column 2 (middle 27%): Detail B — Chart Projection Font Scale (open Booktabs three-line table!)
    ax_b = fig.add_axes([0.475, 0.045, 0.255, 0.295])
    ax_b.set_xlim(0, 10)
    ax_b.set_ylim(0, 6.2)
    ax_b.axis("off")
    ax_b.plot([0, 10], [6.05, 6.05], color=PRIMARY_HEX, lw=1.4)
    ax_b.text(0.0, 5.52, "02   Chart Projection Fonts", fontsize=12.6, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")
    ax_b.plot([0, 10], [5.05, 5.05], color=PRIMARY_HEX, lw=0.75)

    rows_b = [
        ("Chart Panel Title", "14.5 pt", PRIMARY_HEX, 4.45),
        ("Axis Label And Diagram Node", "12.5 pt", PRIMARY_HEX, 3.60),
        ("Tick, Direct Value And Legend", "11.5 pt", ACCENT_HEX, 2.75),
        ("Sub-Node Unit And Cell Note", "10.8 pt", MUTED_HEX, 1.90),
        ("Export Resolution (Min 110)", "300 DPI", PRIMARY_HEX, 1.05),
    ]
    for lbl, sz, col, yy in rows_b:
        ax_b.text(0.0, yy, lbl, fontsize=8.2, color=INK_HEX, va="center")
        ax_b.text(10.0, yy, sz, fontsize=9.2, fontweight="bold", color=col, ha="right", va="center")
    ax_b.plot([0, 10], [0.55, 0.55], color=PRIMARY_HEX, lw=1.3)

    # Column 3 (right 21%): Open Specification Ledger (zero heavy box!)
    ax_t = fig.add_axes([0.758, 0.045, 0.210, 0.295])
    ax_t.set_xlim(0, 10)
    ax_t.set_ylim(0, 6.2)
    ax_t.axis("off")
    ax_t.plot([0, 10], [6.05, 6.05], color=ACCENT_HEX, lw=1.4)
    ax_t.text(0.0, 5.52, "03   Grid Constants", fontsize=12.6, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")
    ax_t.plot([0, 10], [5.05, 5.05], color=HAIR_HEX, lw=0.75)

    tb_rows = [
        ("Version", "v2.16.0 (Oxford)"),
        ("Canvas", "13.333 By 7.500 in"),
        ("Paper", "#FFFFFF Pure White"),
        ("Grid", "12 Cols By 8 Rows"),
        ("Gutters", "0.20, 0.40, 0.15 in"),
        ("Rails", "1.63, 3.25, 4.86 in"),
    ]
    for i_t, (k, v) in enumerate(tb_rows):
        yy = 4.45 - i_t * 0.72
        ax_t.text(0.0, yy, k, fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, va="center")
        ax_t.text(10.0, yy, v, fontsize=8.0, color=MUTED_HEX, ha="right", va="center")
    ax_t.plot([0, 10], [0.55, 0.55], color=PRIMARY_HEX, lw=1.3)

    # Minimal clean folio footer (Rule 01: bold Source: prefix + regular text + page #)
    bg.text(3.2, 1.8, "Source:", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, va="center")
    bg.text(7.2, 1.8, "12x8 Editorial Grid Engine (grid_engine.py) And Design Tokens (design_tokens.py).", fontsize=8.0, color=MUTED_HEX, va="center")
    bg.text(96.8, 1.8, "01", fontsize=8.6, fontweight="bold", color=PRIMARY_HEX, ha="right", va="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor=PAPER_HEX)
    plt.close(fig)
    return out_path


def _render_page_geometry_guide(g: EditorialGrid, out_path: Path) -> Path:
    """
    Slide Blueprint 02: 16:9 Slide Page Geometric Layout Guide.
    6-Panel compass-and-straightedge slide layout guide in pure Oxford Editorial typography.
    """
    from matplotlib.patches import Arc, Circle, Rectangle

    plt = _setup_cad_matplotlib()
    fig = plt.figure(figsize=(16.5, 11.4), dpi=180)
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg.set_xlim(0, 100)
    bg.set_ylim(0, 100)
    bg.axis("off")

    bg.text(
        2.6, 95.3,
        "16:9 Slide Page Geometric Layout Guide",
        fontsize=24.0, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif",
    )
    bg.text(
        97.4, 95.3,
        "Guide 02",
        fontsize=12.0, fontweight="bold", color=ACCENT_HEX, ha="right", va="center",
    )

    sw, sh = g.spec.slide_width, g.spec.slide_height
    x0, x1 = g.spec.margin_x, sw - g.spec.margin_x
    y0, y1 = g.spec.content_top, g.spec.content_bottom
    gc = g.golden_construction()
    eyes = g.harmonic_eye_points()

    def make_open_slide_panel(idx: int, num_str: str, title_txt: str, steps_txt: str):
        r, c = divmod(idx, 3)
        px0 = 0.026 + c * 0.324
        py0 = 0.488 if r == 0 else 0.052
        pw, ph = 0.300, 0.410

        hdr = fig.add_axes([px0, py0, pw, ph])
        hdr.set_xlim(0, 10)
        hdr.set_ylim(0, 10)
        hdr.axis("off")
        hdr.plot([0, 10], [9.90, 9.90], color=PRIMARY_HEX, lw=1.4)
        hdr.text(0.0, 9.20, num_str, fontsize=13.0, fontweight="bold", color=ACCENT_HEX, va="center", fontfamily="PT Serif")
        hdr.text(1.05, 9.20, title_txt, fontsize=11.6, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")
        hdr.text(0.0, 0.72, steps_txt, fontsize=7.8, color=MUTED_HEX, va="center", linespacing=1.42)

        ax = fig.add_axes([px0, py0 + 0.072, pw, ph - 0.138])
        ax.set_xlim(-0.25, sw + 0.25)
        ax.set_ylim(sh + 0.35, -0.28)
        ax.set_aspect("equal")
        ax.axis("off")

        ax.add_patch(Rectangle((0, 0), sw, sh, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.1, zorder=1))
        for ci in range(1, 13):
            ax.plot([g.col_left(ci), g.col_left(ci)], [y0, y1], color="#EBEEF2", lw=0.45, zorder=0)
            ax.plot([g.col_right(ci), g.col_right(ci)], [y0, y1], color="#EBEEF2", lw=0.45, zorder=0)
        for ri in range(1, 9):
            ax.plot([x0, x1], [g.row_top(ri), g.row_top(ri)], color="#F1F3F6", lw=0.40, zorder=0)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="none", edgecolor=HAIR_HEX, lw=0.65, ls=":", zorder=2))
        return ax

    # 01 Euclidean Double-Circle Golden Split Page
    ax1 = make_open_slide_panel(
        0, "01", "Euclidean Golden Split Page",
        "1. 在 12×6 版心连对角线 AB，以 B 为圆心 R1=6.00\" 画圆 C1 交于 K。\n2. 以 A 为圆心 R2=7.42\" 画圆 C2 落底边得黄金点 G_phi，垂线眼 E2 锁 R2.5。",
    )
    ax_p, ay_p = gc["A"]
    bx_p, by_p = gc["B"]
    kx_p, ky_p = gc["K"]
    gx_p, gy_p = gc["G_phi"]
    ax1.plot([ax_p, bx_p], [ay_p, by_p], color=MUTED_HEX, lw=0.95, ls="-.", zorder=3)
    ax1.plot([bx_p, eyes["NE"][0]], [ay_p, eyes["NE"][1]], color=MUTED_HEX, lw=0.75, ls=":", zorder=3)
    ang_bk = math.degrees(math.atan2(ky_p - by_p, kx_p - bx_p))
    ax1.add_patch(Arc((bx_p, by_p), 2 * gc["R1"], 2 * gc["R1"], angle=0, theta1=90, theta2=ang_bk, edgecolor=MUTED_HEX, lw=1.2, ls="--", zorder=4))
    ang_ak = math.degrees(math.atan2(ky_p - ay_p, kx_p - ax_p))
    ax1.add_patch(Arc((ax_p, ay_p), 2 * gc["R2"], 2 * gc["R2"], angle=0, theta1=ang_ak, theta2=0, edgecolor=ACCENT_HEX, lw=1.35, ls="--", zorder=4))
    ax1.plot([gx_p, gx_p], [y0, y1], color=ACCENT_HEX, lw=0.9, ls=":", zorder=4)
    ax1.add_patch(Rectangle((x0, g.row_top(1)), x1 - x0, g.row_height, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=0.95, alpha=0.65, zorder=2))
    ax1.add_patch(Rectangle((x0, g.row_mid(2)), g.span_width(8) - g.spec.col_gutter, y1 - g.row_mid(2), facecolor=ACCENT_WASH_HEX, edgecolor=ACCENT_HEX, lw=1.15, alpha=0.55, zorder=2))
    ax1.add_patch(Rectangle((g.col_left(9), g.row_mid(2)), g.span_width(4), y1 - g.row_mid(2), facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.0, zorder=2))
    for px, py, lbl, dx_l, dy_l, col_l in (
        (ax_p, ay_p, "A", -0.25, 0.25, PRIMARY_HEX),
        (bx_p, by_p, "B", 0.22, -0.15, PRIMARY_HEX),
        (kx_p, ky_p, "K", -0.40, -0.38, ACCENT_HEX),
        (gx_p, gy_p, "G_phi (8.08\")", 0.0, 0.44, ACCENT_HEX),
        (eyes["NE"][0], eyes["NE"][1], "E2 (R2.5)", 0.25, 0.55, ACCENT_HEX),
    ):
        ax1.scatter([px], [py], s=26, color=col_l, zorder=8)
        ax1.text(px + dx_l, py + dy_l, lbl, ha="center", va="center", fontsize=6.8, fontweight="bold", color=col_l,
                 bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=9)
    ax1.text(10.8, 5.15, "C1 (R = 6.00\")", fontsize=6.5, fontweight="bold", color=MUTED_HEX, ha="center")
    ax1.text(5.70, 5.75, "C2 (R = 7.42\")", fontsize=6.5, fontweight="bold", color=ACCENT_HEX, ha="center")

    # 02 Villard Thirds + Inscribed Circle Cover Page
    ax2 = make_open_slide_panel(
        1, "02", "Villard Thirds Cover Page",
        "1. 全页对角线与半幅对角线交于三分视觉眼 V1，锚定主标题区。\n2. 左侧画内切圆 C_in 定重心，右上画留白圆 C_void 锁定高负空间。",
    )
    ax2.plot([0, sw], [0, sh], color=MUTED_HEX, lw=0.85, ls="-.", zorder=3)
    ax2.plot([0, sw / 2.0], [sh, 0], color=MUTED_HEX, lw=0.85, ls="--", zorder=3)
    ax2.plot([sw, sw / 2.0], [sh, 0], color=HAIR_HEX, lw=0.75, ls=":", zorder=3)
    v1x, v1y = sw / 3.0, sh / 3.0
    ax2.add_patch(Circle((x0 + 3.0, y0 + 3.0), 3.0, facecolor="none", edgecolor=MUTED_HEX, lw=1.15, ls="--", zorder=4))
    ax2.add_patch(Circle((11.15, 2.75), 1.48, facecolor=PAPER_HEX, edgecolor=ACCENT_HEX, lw=1.15, ls="--", zorder=4))
    ax2.text(11.15, 2.75, "Void\n45% Min", ha="center", va="center", fontsize=6.8, fontweight="bold", color=ACCENT_HEX, zorder=6)
    ax2.add_patch(Rectangle((x0, g.row_top(2)), g.span_width(9), g.span_height(3), facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=1.15, alpha=0.65, zorder=2))
    ax2.add_patch(Rectangle((x0, g.row_top(5)), g.span_width(8), g.span_height(2), facecolor=PAPER_HEX, edgecolor=MUTED_HEX, lw=0.85, zorder=2))
    ax2.add_patch(Rectangle((x0, g.row_top(7)), g.span_width(7), g.span_height(2), facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.8, zorder=2))
    ax2.add_patch(Rectangle((g.col_left(9), g.row_top(7)), g.span_width(4), g.span_height(2), facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.8, zorder=2))
    ax2.scatter([v1x, x0 + 3.0], [v1y, y0 + 3.0], s=26, color=ACCENT_HEX, zorder=8)
    ax2.text(v1x + 0.55, v1y - 0.55, "V1 (Thirds Eye)", fontsize=6.7, fontweight="bold", color=ACCENT_HEX,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=9)
    ax2.text(x0 + 3.0, y0 + 3.0 + 0.65, "C_in (R = 3.00\")", ha="center", fontsize=6.7, fontweight="bold", color=MUTED_HEX, zorder=9)

    # 03 Tangent Dual Circles Asymmetric Split Page
    ax3 = make_open_slide_panel(
        2, "03", "Tangent Dual-Circle Split",
        "1. 以左右两栏重心画相切辅助圆 C_L 与 C_R，锁定切点 T。\n2. 沿切点撑开整列无墙留白通道（C5 或 C6），形成非对称张力。",
    )
    cx_l, cx_r, cy_m = 2.60, 9.20, 3.83
    rl, rr, tx_c = 1.95, 3.45, 5.14
    ax3.add_patch(Circle((cx_l, cy_m), rl, facecolor="none", edgecolor=MUTED_HEX, lw=1.15, ls="--", zorder=4))
    ax3.add_patch(Circle((cx_r, cy_m), rr, facecolor="none", edgecolor=MUTED_HEX, lw=1.15, ls="--", zorder=4))
    ax3.plot([cx_l, cx_r], [cy_m, cy_m], color=MUTED_HEX, lw=0.8, ls="-.", zorder=3)
    ax3.add_patch(Rectangle((x0, y0), g.span_width(4), g.span_height(4), facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=1.15, alpha=0.65, zorder=2))
    ax3.add_patch(Rectangle((x0, g.row_top(6)), g.span_width(4), g.span_height(3), facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.8, zorder=2))
    ax3.add_patch(Rectangle((g.col_left(5), y0), g.col_width, y1 - y0, facecolor=ACCENT_WASH_HEX, edgecolor=ACCENT_HEX, lw=1.0, ls="--", alpha=0.75, zorder=3))
    ax3.add_patch(Rectangle((g.col_left(6), y0), g.span_width(7), y1 - y0, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.15, zorder=2))
    ax3.scatter([cx_l, cx_r, tx_c], [cy_m, cy_m, cy_m], s=24, color=ACCENT_HEX, zorder=8)
    ax3.text(cx_l, cy_m - 0.55, "O_L (4 Cols)", ha="center", fontsize=6.7, fontweight="bold", color=PRIMARY_HEX, zorder=9)
    ax3.text(cx_r, cy_m - 0.55, "O_R (7 Cols)", ha="center", fontsize=6.7, fontweight="bold", color=PRIMARY_HEX, zorder=9)
    ax3.text(tx_c, 1.55, "C5\nVoid", ha="center", va="center", fontsize=6.7, fontweight="bold", color=ACCENT_HEX, zorder=9)
    ax3.text(tx_c, cy_m + 0.65, "Tangent T", ha="center", fontsize=6.8, fontweight="bold", color=ACCENT_HEX,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=9)

    # 04 Polar Concentric Open Crosshair Matrix Page
    ax4 = make_open_slide_panel(
        3, "04", "Polar Concentric Crosshair",
        "1. 连 R3 至 R8 双对角线定极心 M，画双层同心圆校十字轴端点。\n2. 四象限取各自对角重心 Q1 至 Q4，右上焦点象限使用强调色。",
    )
    mx0, mx1 = g.col_left(2), x1
    my0, my1 = g.row_top(3), y1
    mcx = g.col_left(7) + g.col_width * 0.5
    mcy = g.gutter_y(5)
    ax4.plot([mx0, mx1], [my0, my1], color=MUTED_HEX, lw=0.8, ls="-.", zorder=3)
    ax4.plot([mx0, mx1], [my1, my0], color=MUTED_HEX, lw=0.8, ls="-.", zorder=3)
    ax4.add_patch(Circle((mcx, mcy), 1.30, facecolor="none", edgecolor=MUTED_HEX, lw=0.95, ls="--", zorder=4))
    ax4.add_patch(Circle((mcx, mcy), 2.10, facecolor="none", edgecolor=MUTED_HEX, lw=1.1, ls="--", zorder=4))
    ax4.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=0.95, alpha=0.65, zorder=2))
    q_cells = [
        (2, 5, 3, 3, PAPER_HEX, MUTED_HEX, "Q1"),
        (8, 5, 3, 3, ACCENT_WASH_HEX, ACCENT_HEX, "Q2 Focal"),
        (2, 5, 6, 3, PAPER_HEX, MUTED_HEX, "Q3"),
        (8, 5, 6, 3, PAPER_HEX, MUTED_HEX, "Q4"),
    ]
    for cs, sp, rs, rsp, fc, ec, qlbl in q_cells:
        qr = g.cell(cs, sp, rs, rsp)
        ax4.add_patch(Rectangle((qr.left, qr.top), qr.width, qr.height, facecolor=fc, edgecolor=HAIR_HEX, lw=0.8, ls=":", zorder=2))
        qcx, qcy = qr.left + qr.width / 2.0, qr.top + qr.height / 2.0
        ax4.scatter([qcx], [qcy], s=20, color=ec, zorder=7)
        ax4.text(qcx, qcy - 0.35, qlbl, ha="center", fontsize=6.8, fontweight="bold", color=ec, zorder=8)
    ax4.plot([mcx, mcx], [my0, my1], color=PRIMARY_HEX, lw=1.4, zorder=6)
    ax4.plot([mx0, mx1], [mcy, mcy], color=PRIMARY_HEX, lw=1.4, zorder=6)
    ax4.scatter([mcx], [mcy], s=30, color=ACCENT_HEX, zorder=9)
    ax4.text(mcx + 0.55, mcy - 0.42, "Pole M", fontsize=6.8, fontweight="bold", color=ACCENT_HEX,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=10)

    # 05 Equal-Radius Rhythm Circles Page
    ax5 = make_open_slide_panel(
        4, "05", "Equal Rhythm Circles Axis",
        "1. 沿主轴等分找圆心 T1 至 T4，画等径辅助圆校验等距韵律。\n2. 单水平主轴串联各阶段要点，仅在焦点阶段使用强调色。",
    )
    axis_y = g.gutter_y(3)
    ax5.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=0.95, alpha=0.65, zorder=2))
    ax5.plot([x0, x1], [axis_y, axis_y], color=PRIMARY_HEX, lw=1.4, zorder=5)
    for si, (cs, sp) in enumerate(((1, 3), (4, 3), (7, 3), (10, 3)), 1):
        sr = g.cell(cs, sp, 4, 5)
        scx, scy = sr.left + sr.width / 2.0, axis_y
        is_f = si == 2
        col_s = ACCENT_HEX if is_f else PRIMARY_HEX
        ax5.add_patch(Circle((scx, scy), 1.32, facecolor="none", edgecolor=ACCENT_HEX if is_f else MUTED_HEX, lw=1.1, ls="--", zorder=4))
        ax5.add_patch(Rectangle((sr.left, sr.top), sr.width, sr.height, facecolor=ACCENT_WASH_HEX if is_f else PAPER_HEX, edgecolor=ACCENT_HEX if is_f else HAIR_HEX, lw=0.95, zorder=2))
        ax5.scatter([scx], [scy], s=26, color=col_s, zorder=8)
        ax5.text(scx, scy - 0.50, f"T{si}", ha="center", fontsize=6.8, fontweight="bold", color=col_s, zorder=9)
        ax5.text(scx, sr.top + sr.height * 0.58, f"Stage {si}\nEqual Pitch", ha="center", va="center", fontsize=6.4, color=col_s, zorder=6)
    ax5.text(6.67, 7.15, "Equal Rhythm Circles (Pitch 3.05 in)", ha="center", va="center", fontsize=6.6, fontweight="bold", color=MUTED_HEX, zorder=9)

    # 06 Villard Thirds + R5 Waist Symmetry Matrix Page
    ax6 = make_open_slide_panel(
        5, "06", "Thirds Waist Symmetry Matrix",
        "1. 维拉尔三分交点导出三条等宽竖轴，沿 R5 中腰轴上下对称。\n2. 上三诊断与下三模块共享圆心轴 A1 至 A3，R8 通栏底托合拢。",
    )
    ax6.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=0.95, alpha=0.65, zorder=2))
    r5r = g.cell(1, 12, 5, 1)
    r8r = g.cell(1, 12, 8, 1)
    r5_mid = r5r.top + r5r.height / 2.0
    ax6.add_patch(Rectangle((r5r.left, r5r.top), r5r.width, r5r.height, facecolor=ACCENT_WASH_HEX, edgecolor=ACCENT_HEX, lw=1.0, zorder=3))
    ax6.add_patch(Rectangle((r8r.left, r8r.top), r8r.width, r8r.height, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=0.95, zorder=3))
    ax6.plot([x0 - 0.15, x1 + 0.15], [r5_mid, r5_mid], color=ACCENT_HEX, lw=1.0, ls="-.", zorder=5)
    ax6.text(x1 + 0.10, r5_mid, "R5", ha="left", va="center", fontsize=6.7, fontweight="bold", color=ACCENT_HEX, zorder=9)
    for pi, cs in enumerate((1, 5, 9), 1):
        top_r = g.cell(cs, 4, 2, 3)
        bot_r = g.cell(cs, 4, 6, 2)
        acx = top_r.left + top_r.width / 2.0
        ax6.plot([acx, acx], [top_r.top - 0.15, bot_r.bottom + 0.15], color=MUTED_HEX, lw=0.9, ls="-.", zorder=4)
        ax6.add_patch(Circle((acx, r5_mid), 1.40, facecolor="none", edgecolor=MUTED_HEX, lw=0.9, ls="--", zorder=4))
        ax6.add_patch(Rectangle((top_r.left, top_r.top), top_r.width, top_r.height, facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.9, zorder=2))
        ax6.add_patch(Rectangle((bot_r.left, bot_r.top), bot_r.width, bot_r.height, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=0.95, zorder=2))
        ax6.scatter([acx], [r5_mid], s=24, color=ACCENT_HEX, zorder=8)
        ax6.text(acx, r5_mid, f"A{pi}", ha="center", va="center", fontsize=6.7, fontweight="bold", color=ACCENT_HEX,
                 bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.90}, zorder=9)
        ax6.text(acx, top_r.top + top_r.height * 0.45, f"Top {pi}", ha="center", fontsize=6.6, fontweight="bold", color=MUTED_HEX, zorder=6)
        ax6.text(acx, bot_r.top + bot_r.height * 0.55, f"Track {pi}", ha="center", fontsize=6.6, fontweight="bold", color=PRIMARY_HEX, zorder=6)
    ax6.text(6.67, r8r.top + r8r.height / 2.0, "R8 Spanning Row (C1 To C12)", ha="center", va="center", fontsize=6.6, fontweight="bold", color=PRIMARY_HEX, zorder=6)

    bg.text(2.6, 1.8, "Source:", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, va="center")
    bg.text(6.4, 1.8, "Compass-And-Straightedge Constructions Derived From Exact 12.00 By 6.00 in Printable Ratio (grid_engine.py).", fontsize=8.0, color=MUTED_HEX, va="center")
    bg.text(97.4, 1.8, "02", fontsize=8.6, fontweight="bold", color=PRIMARY_HEX, ha="right", va="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor=PAPER_HEX)
    plt.close(fig)
    return out_path


def _render_chart_geometry_guide(out_path: Path) -> Path:
    """
    Slide Blueprint 03: Chart And Diagram Geometric Drafting Guide.
    6-Panel compass-and-straightedge chart drafting guide in pure Oxford Editorial typography.
    """
    import numpy as np
    from matplotlib.patches import Arc, Circle, Polygon, Rectangle, Wedge

    plt = _setup_cad_matplotlib()
    fig = plt.figure(figsize=(16.5, 11.4), dpi=180)
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg.set_xlim(0, 100)
    bg.set_ylim(0, 100)
    bg.axis("off")

    bg.text(
        2.6, 95.3,
        "Chart And Diagram Geometric Drafting Guide",
        fontsize=24.0, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif",
    )
    bg.text(
        97.4, 95.3,
        "Guide 03",
        fontsize=12.0, fontweight="bold", color=ACCENT_HEX, ha="right", va="center",
    )

    def make_open_chart_panel(idx: int, num_str: str, title_txt: str, steps_txt: str):
        r, c = divmod(idx, 3)
        px0 = 0.026 + c * 0.324
        py0 = 0.488 if r == 0 else 0.052
        pw, ph = 0.300, 0.410

        hdr = fig.add_axes([px0, py0, pw, ph])
        hdr.set_xlim(0, 10)
        hdr.set_ylim(0, 10)
        hdr.axis("off")
        hdr.plot([0, 10], [9.90, 9.90], color=PRIMARY_HEX, lw=1.4)
        hdr.text(0.0, 9.20, num_str, fontsize=13.0, fontweight="bold", color=ACCENT_HEX, va="center", fontfamily="PT Serif")
        hdr.text(1.05, 9.20, title_txt, fontsize=11.6, fontweight="bold", color=PRIMARY_HEX, va="center", fontfamily="PT Serif")
        hdr.text(0.0, 0.72, steps_txt, fontsize=7.8, color=MUTED_HEX, va="center", linespacing=1.42)

        ax = fig.add_axes([px0 + 0.006, py0 + 0.072, pw - 0.012, ph - 0.138])
        ax.set_facecolor(PAPER_HEX)
        return ax

    # 01 Three-Way Venn Diagram
    ax1 = make_open_chart_panel(
        0, "01", "Three-Way Venn Construction",
        "1. 定中心 O(0.50, 0.50)，画辅助定位圆 C_p (r_p = 0.165)。\n2. 沿 90°、210°、330° 找圆心 P1 至 P3，以 R = 0.285 画三主圆。",
    )
    ax1.set_xlim(0.0, 1.0)
    ax1.set_ylim(0.0, 1.0)
    ax1.set_aspect("equal")
    ax1.axis("off")
    for v in np.linspace(0.1, 0.9, 9):
        ax1.plot([v, v], [0.02, 0.98], color="#F0F2F5", lw=0.45, zorder=0)
        ax1.plot([0.02, 0.98], [v, v], color="#F0F2F5", lw=0.45, zorder=0)
    ox, oy, rp, R = 0.50, 0.48, 0.165, 0.285
    ax1.plot([0.06, 0.94], [oy, oy], color=HAIR_HEX, lw=0.75, ls="-.")
    ax1.plot([ox, ox], [0.04, 0.96], color=HAIR_HEX, lw=0.75, ls="-.")
    ax1.add_patch(Circle((ox, oy), rp, facecolor="none", edgecolor=MUTED_HEX, lw=1.2, ls="--", zorder=3))
    ax1.annotate("C_p (r_p = 0.165)", xy=(ox - rp * 0.72, oy + rp * 0.68), xytext=(0.04, 0.88),
                 arrowprops={"arrowstyle": "->", "color": MUTED_HEX, "lw": 0.85}, fontsize=7.3, fontweight="bold", color=MUTED_HEX, zorder=9)
    ax1.add_patch(Arc((ox, oy), rp * 1.1, rp * 1.1, angle=0, theta1=90, theta2=210, color=ACCENT_HEX, lw=1.0))
    ax1.text(ox - 0.11, oy + 0.08, "120°", fontsize=7.4, fontweight="bold", color=ACCENT_HEX)

    pts = []
    for k, deg in enumerate((90, 210, 330), 1):
        rad = math.radians(deg)
        px_i, py_i = ox + rp * math.cos(rad), oy + rp * math.sin(rad)
        pts.append((px_i, py_i))
        ax1.plot([ox, ox + 0.42 * math.cos(rad)], [oy, oy + 0.42 * math.sin(rad)], color=HAIR_HEX, lw=0.85, ls="--", zorder=2)
        ax1.add_patch(Circle((px_i, py_i), R, facecolor=ACCENT_WASH_HEX if k == 1 else TINT_HEX, edgecolor=ACCENT_HEX if k == 1 else PRIMARY_HEX, lw=1.35, alpha=0.55, zorder=4))
        ax1.add_patch(Circle((px_i, py_i), R, facecolor="none", edgecolor=ACCENT_HEX if k == 1 else PRIMARY_HEX, lw=1.35, zorder=5))
        ax1.scatter([px_i], [py_i], s=28, color=ACCENT_HEX, zorder=7)
        if k == 1:
            ax1.text(px_i - 0.03, py_i + 0.055, "P1 (90°)", ha="right", fontsize=7.3, fontweight="bold", color=ACCENT_HEX, zorder=8)
        elif k == 2:
            ax1.text(px_i - 0.05, py_i - 0.02, "P2 (210°)", ha="right", va="top", fontsize=7.3, fontweight="bold", color=ACCENT_HEX, zorder=8)
        else:
            ax1.text(px_i + 0.05, py_i - 0.02, "P3 (330°)", ha="left", va="top", fontsize=7.3, fontweight="bold", color=ACCENT_HEX, zorder=8)
    p1x, p1y = pts[0]
    rx_e, ry_e = p1x + R * math.cos(math.radians(32)), p1y + R * math.sin(math.radians(32))
    ax1.annotate("", xy=(rx_e, ry_e), xytext=(p1x, p1y), arrowprops={"arrowstyle": "->", "color": PRIMARY_HEX, "lw": 1.0}, zorder=8)
    ax1.text(rx_e + 0.02, ry_e + 0.02, "R = 0.285", fontsize=7.4, fontweight="bold", color=PRIMARY_HEX, zorder=9)
    ax1.scatter([ox], [oy], s=38, marker="+", color=PRIMARY_HEX, lw=1.5, zorder=9)
    ax1.text(ox, oy - 0.06, "O", ha="center", fontsize=7.4, fontweight="bold", color=PRIMARY_HEX, zorder=9)
    for i, j, mlbl, dy_m in ((0, 1, "M12", 0.02), (1, 2, "M23", -0.055), (0, 2, "M13", 0.02)):
        mx, my = (pts[i][0] + pts[j][0]) / 2.0, (pts[i][1] + pts[j][1]) / 2.0
        ax1.scatter([mx], [my], s=16, color=PRIMARY_HEX, zorder=8)
        ax1.text(mx, my + dy_m, mlbl, fontsize=6.7, fontweight="bold", color=MUTED_HEX, ha="center", zorder=9)

    # 02 Orthogonal Causal Loop Diagram (Strict 1:1 Equal Aspect — Zero Oval Distortion)
    ax2 = make_open_chart_panel(
        1, "02", "Orthogonal Causal Loop Grid",
        "1. 划整数正交中心网并锁节点四向端口，箭线严格 0° 或 90°。\n2. 连对角辅助线定位回路重心 L，画纵横比补偿实心正圆。",
    )
    ax2.set_xlim(0.0, 10.2)
    ax2.set_ylim(0.0, 6.8)
    ax2.set_aspect("equal")
    ax2.axis("off")
    xs_g, ys_g = [2.95, 7.65], [5.05, 1.65]
    bw, bh = 2.80, 1.32
    for xg in xs_g:
        ax2.plot([xg, xg], [0.35, 6.32], color=HAIR_HEX, lw=0.85, ls="-.", zorder=1)
    for yg in ys_g:
        ax2.plot([0.95, 9.85], [yg, yg], color=HAIR_HEX, lw=0.85, ls="-.", zorder=1)
    ax2.text(xs_g[0], 6.42, "col = 0", ha="center", fontsize=7.4, fontweight="bold", color=MUTED_HEX)
    ax2.text(xs_g[1], 6.42, "col = 1", ha="center", fontsize=7.4, fontweight="bold", color=MUTED_HEX)
    ax2.text(0.10, ys_g[0], "row = 0", ha="left", va="center", fontsize=7.2, fontweight="bold", color=MUTED_HEX)
    ax2.text(0.10, ys_g[1], "row = 1", ha="left", va="center", fontsize=7.2, fontweight="bold", color=MUTED_HEX)

    ax2.plot([xs_g[0], xs_g[1]], [ys_g[0], ys_g[1]], color=HAIR_HEX, lw=0.9, ls="--", zorder=1)
    ax2.plot([xs_g[0], xs_g[1]], [ys_g[1], ys_g[0]], color=HAIR_HEX, lw=0.9, ls="--", zorder=1)
    lx_c, ly_c = (xs_g[0] + xs_g[1]) / 2.0, (ys_g[0] + ys_g[1]) / 2.0
    ax2.add_patch(Circle((lx_c, ly_c), 0.62, facecolor=PRIMARY_HEX, edgecolor=PRIMARY_HEX, lw=1.4, zorder=5))
    ax2.text(lx_c, ly_c, "B1", ha="center", va="center", fontsize=10.2, fontweight="bold", color=PAPER_HEX, zorder=6)
    ax2.text(lx_c, ly_c - 0.84, "Centroid L (Circle)", ha="center", fontsize=7.1, fontweight="bold", color=ACCENT_HEX,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": PAPER_HEX, "edgecolor": "none", "alpha": 0.92}, zorder=7)

    node_lbls = {(0, 0): "Node A (12.5 pt)", (1, 0): "Node B (Focal)", (0, 1): "Node D", (1, 1): "Node C"}
    for ci, xg in enumerate(xs_g):
        for ri, yg in enumerate(ys_g):
            ec = ACCENT_HEX if (ci == 1 and ri == 0) else PRIMARY_HEX
            ax2.add_patch(Rectangle((xg - bw / 2, yg - bh / 2), bw, bh, facecolor=PAPER_HEX, edgecolor=ec, lw=1.3, zorder=3))
            ax2.text(xg, yg, node_lbls[(ci, ri)], ha="center", va="center", fontsize=7.8, fontweight="bold", color=ec, zorder=4)
            for px_p, py_p in ((xg, yg + bh / 2), (xg, yg - bh / 2), (xg - bw / 2, yg), (xg + bw / 2, yg)):
                ax2.scatter([px_p], [py_p], s=14, color=ACCENT_HEX, zorder=6)
    ax2.annotate("Port E", xy=(xs_g[0] + bw / 2, ys_g[0]), xytext=(lx_c - 0.15, ys_g[0] - 0.88),
                 arrowprops={"arrowstyle": "->", "color": ACCENT_HEX, "lw": 0.85}, ha="center", fontsize=7.0, fontweight="bold", color=ACCENT_HEX, zorder=8)

    ax2.annotate("", xy=(xs_g[1] - bw / 2 - 0.12, ys_g[0]), xytext=(xs_g[0] + bw / 2 + 0.12, ys_g[0]),
                 arrowprops={"arrowstyle": "-|>", "color": PRIMARY_HEX, "lw": 1.35}, zorder=5)
    ax2.text(lx_c, ys_g[0] + 0.30, "+ (0° Ray)", ha="center", fontsize=7.6, fontweight="bold", color=PRIMARY_HEX)
    ax2.annotate("", xy=(xs_g[1], ys_g[1] + bh / 2 + 0.12), xytext=(xs_g[1], ys_g[0] - bh / 2 - 0.12),
                 arrowprops={"arrowstyle": "-|>", "color": ACCENT_HEX, "lw": 1.35}, zorder=5)
    ax2.text(xs_g[1] + 0.28, ly_c, "- (Side Offset)", ha="left", va="center", fontsize=7.4, fontweight="bold", color=ACCENT_HEX)
    ax2.annotate("", xy=(xs_g[0] + bw / 2 + 0.12, ys_g[1]), xytext=(xs_g[1] - bw / 2 - 0.12, ys_g[1]),
                 arrowprops={"arrowstyle": "-|>", "color": PRIMARY_HEX, "lw": 1.35}, zorder=5)
    ax2.text(lx_c, ys_g[1] - 0.34, "+ (0° Ray)", ha="center", fontsize=7.6, fontweight="bold", color=PRIMARY_HEX)
    ax2.annotate("", xy=(xs_g[0], ys_g[0] - bh / 2 - 0.12), xytext=(xs_g[0], ys_g[1] + bh / 2 + 0.12),
                 arrowprops={"arrowstyle": "-|>", "color": ACCENT_HEX, "lw": 1.35}, zorder=5)
    ax2.text(xs_g[0] - 0.32, ly_c, "-", ha="right", va="center", fontsize=10.5, fontweight="bold", color=ACCENT_HEX)

    # 03 Polar Radar Chart
    ax3 = make_open_chart_panel(
        2, "03", "Polar Radar Construction",
        "1. 定极点 O，画四层同心辅助圆与 1.15R 外标字净空环。\n2. 按等分角划放射线找顶点 V_k，沿射线比例连多边形。",
    )
    ax3.set_xlim(-1.66, 1.66)
    ax3.set_ylim(-1.44, 1.48)
    ax3.set_aspect("equal")
    ax3.axis("off")
    for rad_c in (0.25, 0.50, 0.75, 1.00):
        ax3.add_patch(Circle((0, 0), rad_c, facecolor="none", edgecolor=MUTED_HEX if rad_c == 1.0 else HAIR_HEX, lw=0.95 if rad_c == 1.0 else 0.75, ls="--", zorder=2))
    ax3.add_patch(Circle((0, 0), 1.18, facecolor="none", edgecolor=ACCENT_HEX, lw=0.8, ls=":", zorder=2))
    ax3.text(0.88, 1.14, "1.15R Ring", fontsize=7.2, fontweight="bold", color=ACCENT_HEX)
    ax3.add_patch(Arc((0, 0), 0.56, 0.56, angle=0, theta1=18, theta2=90, color=PRIMARY_HEX, lw=1.0))
    ax3.text(0.24, 0.25, "72°", fontsize=7.4, fontweight="bold", color=PRIMARY_HEX)
    vals_r = [0.88, 0.80, 0.72, 0.86, 0.76]
    poly_pts = []
    for k in range(5):
        th = math.radians(90 - k * 72)
        ux, uy = math.cos(th), math.sin(th)
        ax3.plot([0, ux], [0, uy], color=HAIR_HEX, lw=0.85, ls="--", zorder=2)
        ax3.scatter([ux], [uy], s=20, color=PRIMARY_HEX, zorder=5)
        ax3.text(ux * 1.36, uy * 1.32, f"V{k} (11.5 pt)", ha="center", va="center", fontsize=7.2, fontweight="bold", color=PRIMARY_HEX)
        px_r, py_r = ux * vals_r[k], uy * vals_r[k]
        poly_pts.append((px_r, py_r))
        ax3.scatter([px_r], [py_r], s=24, color=ACCENT_HEX, zorder=7)
    ax3.add_patch(Polygon(poly_pts, closed=True, facecolor=ACCENT_WASH_HEX, edgecolor=ACCENT_HEX, lw=1.5, alpha=0.72, zorder=4))
    ax3.add_patch(Polygon(poly_pts, closed=True, facecolor="none", edgecolor=ACCENT_HEX, lw=1.5, zorder=6))
    ax3.scatter([0], [0], s=38, marker="+", color=PRIMARY_HEX, lw=1.4, zorder=8)
    ax3.text(0.06, -0.10, "O", fontsize=7.6, fontweight="bold", color=PRIMARY_HEX, zorder=8)

    # 04 Harvey-Ball Evaluation Matrix (Strict 1:1 Equal Aspect — True Geometric Circles!)
    ax4 = make_open_chart_panel(
        3, "04", "Harvey-Ball Matrix Centroids",
        "1. 列中线与行中线交叉求格心 G，纵横比补偿消除椭圆畸变。\n2. 从 12 点钟 90° 顺时针扫扇区填充评分（0.00 至 1.00）。",
    )
    ax4.set_xlim(0.0, 10.2)
    ax4.set_ylim(0.0, 6.8)
    ax4.set_aspect("equal")
    ax4.axis("off")
    ax4.plot([0.25, 5.55], [5.65, 5.65], color=PRIMARY_HEX, lw=1.4)
    ax4.plot([0.25, 5.55], [4.85, 4.85], color=PRIMARY_HEX, lw=0.75)
    ax4.text(2.90, 5.25, "Option Columns (12.0 pt)", ha="center", va="center", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX)
    col_cs = [1.15, 2.90, 4.65]
    row_cs = [3.70, 1.85]
    for xc in col_cs:
        ax4.plot([xc, xc], [0.85, 4.85], color=HAIR_HEX, lw=0.85, ls="-.", zorder=2)
    for yr in row_cs:
        ax4.plot([0.25, 5.55], [yr, yr], color=HAIR_HEX, lw=0.85, ls="-.", zorder=2)
    ax4.plot([0.25, 5.55], [0.85, 0.85], color=PRIMARY_HEX, lw=1.3)
    scores_m = [[0.25, 0.75, 1.0], [0.50, 0.75, 0.0]]
    for ri, yr in enumerate(row_cs):
        for ci, xc in enumerate(col_cs):
            sc = scores_m[ri][ci]
            ax4.add_patch(Circle((xc, yr), 0.44, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.2, zorder=4))
            if sc > 0:
                ax4.add_patch(Wedge((xc, yr), 0.44, 90 - 360 * sc, 90, facecolor=PRIMARY_HEX if ri == 0 else MUTED_HEX, edgecolor="none", zorder=5))
            ax4.scatter([xc], [yr], s=14, marker="+", color=ACCENT_HEX, zorder=6)
    ax4.text(2.90, 0.35, "Column And Row Bisectors At G", ha="center", fontsize=7.3, fontweight="bold", color=MUTED_HEX)

    zx, zy, zr = 7.90, 3.35, 1.56
    ax4.plot([zx - 1.92, zx + 1.92], [zy, zy], color=HAIR_HEX, lw=0.85, ls="-.")
    ax4.plot([zx, zx], [zy - 1.92, zy + 1.92], color=HAIR_HEX, lw=0.85, ls="-.")
    ax4.add_patch(Circle((zx, zy), zr, facecolor=PAPER_HEX, edgecolor=PRIMARY_HEX, lw=1.5, zorder=4))
    ax4.add_patch(Wedge((zx, zy), zr, 90 - 270, 90, facecolor=TINT_HEX, edgecolor=PRIMARY_HEX, lw=1.0, zorder=5))
    ax4.annotate("", xy=(zx, zy + zr + 0.18), xytext=(zx, zy), arrowprops={"arrowstyle": "->", "color": ACCENT_HEX, "lw": 1.15}, zorder=7)
    ax4.text(zx + 0.12, zy + zr + 0.28, "Start 90° (12h)", fontsize=7.3, fontweight="bold", color=ACCENT_HEX)
    ax4.add_patch(Arc((zx, zy), zr * 1.15, zr * 1.15, angle=0, theta1=-180, theta2=90, color=ACCENT_HEX, lw=1.15))
    ax4.text(zx + 0.56, zy - 0.54, "s = 0.75\n270° CW", fontsize=7.4, fontweight="bold", color=PRIMARY_HEX, ha="center", zorder=8)
    ax4.text(zx, 0.85, "Aspect Lock: rx = r/sx, ry = r/sy", ha="center", fontsize=7.2, fontweight="bold", color=MUTED_HEX)

    # 05 Event Study Econometric Plot
    ax5 = make_open_chart_panel(
        4, "05", "Event-Study Datum Construction",
        "1. 框定四边留白净空，建立 y = 0 水平基准与 t = -0.5 政策竖线。\n2. 锚定点估计与 95% 置信误差棒，图题 14.5 pt，刻度 11.5 pt。",
    )
    ax5.set_xlim(0, 10)
    ax5.set_ylim(0, 7.6)
    ax5.axis("off")
    ax5.add_patch(Rectangle((0.25, 0.25), 9.5, 7.1, facecolor=PAPER_HEX, edgecolor=HAIR_HEX, lw=0.9, ls="--"))
    ax5.plot([1.45, 1.45, 9.20], [6.30, 1.35, 1.35], color=PRIMARY_HEX, lw=1.1)
    ax5.text(1.45, 6.62, "Chart Title (14.5 pt Bold Primary)", fontsize=8.3, fontweight="bold", color=PRIMARY_HEX)
    ax5.text(0.85, 3.82, "Axis 12.5 pt", fontsize=7.5, fontweight="bold", color=PRIMARY_HEX, rotation=90, ha="center", va="center")
    ax5.text(5.32, 0.62, "Event Time Axis (12.5 pt), Ticks (11.5 pt)", ha="center", fontsize=7.5, fontweight="bold", color=PRIMARY_HEX)

    y0_d, x_pol = 2.70, 4.65
    ax5.plot([1.45, 9.20], [y0_d, y0_d], color=PRIMARY_HEX, lw=0.95)
    ax5.plot([x_pol, x_pol], [1.35, 6.30], color=ACCENT_HEX, lw=1.15, ls="--")
    ax5.text(x_pol + 0.16, 2.08, "Policy Datum\n(t = -0.5)", fontsize=7.2, fontweight="bold", color=ACCENT_HEX, va="center")
    ax5.text(9.05, y0_d - 0.14, "y = 0.00", ha="right", va="top", fontsize=7.3, fontweight="bold", color=PRIMARY_HEX)

    ex_x = [2.2, 3.2, 4.1, 5.3, 6.4, 7.5, 8.6]
    ex_y = [2.75, 2.62, 2.74, 3.25, 4.10, 4.85, 5.45]
    for xi, yi in zip(ex_x, ex_y):
        is_p = xi > x_pol
        col = ACCENT_HEX if is_p else PRIMARY_HEX
        ci = 0.62 if is_p else 0.48
        ax5.plot([xi, xi], [yi - ci, yi + ci], color=col, lw=1.3)
        ax5.plot([xi - 0.12, xi + 0.12], [yi - ci, yi - ci], color=col, lw=1.05)
        ax5.plot([xi - 0.12, xi + 0.12], [yi + ci, yi + ci], color=col, lw=1.05)
        ax5.scatter([xi], [yi], s=26, marker="s" if is_p else "o", color=col, zorder=5)
    ax5.plot(ex_x[3:], ex_y[3:], color=ACCENT_HEX, lw=1.15, alpha=0.75)
    ax5.annotate("Estimate And 95% CI", xy=(6.4, 4.72), xytext=(1.75, 5.55),
                 arrowprops={"arrowstyle": "->", "color": MUTED_HEX, "lw": 0.9}, fontsize=7.4, fontweight="bold", color=MUTED_HEX)
    ax5.annotate("", xy=(1.45, 0.95), xytext=(0.25, 0.95), arrowprops={"arrowstyle": "<->", "color": MUTED_HEX, "lw": 0.85})
    ax5.text(0.85, 1.15, "L 11%", ha="center", fontsize=6.8, fontweight="bold", color=MUTED_HEX)

    # 06 Waterfall Decomposition Bridge
    ax6 = make_open_chart_panel(
        5, "06", "Waterfall Cumulative Corners",
        "1. 定 y = 0 基线与等距柱槽，推导累积角点 B_i 与 T_i。\n2. 水平虚线衔接相邻阶梯，顶部留 +6% 净空带标注 11.5 pt 数值。",
    )
    ax6.set_xlim(0, 10)
    ax6.set_ylim(0, 7.6)
    ax6.axis("off")
    base_y = 1.25
    ax6.plot([0.5, 9.5], [base_y, base_y], color=PRIMARY_HEX, lw=1.25)
    ax6.text(0.55, base_y - 0.25, "Baseline Datum (y = 0.00)", fontsize=7.3, fontweight="bold", color=PRIMARY_HEX, va="top")

    ax6.add_patch(Rectangle((0.5, 5.45), 9.0, 1.15, facecolor=TINT_HEX, edgecolor=HAIR_HEX, lw=0.85, ls="--", zorder=1))
    ax6.text(5.0, 6.26, "Top Clearance Band (+6% Span, 11.5 pt Direct Labels)", ha="center", va="center", fontsize=7.3, fontweight="bold", color=MUTED_HEX)

    bars = [
        (1.6, base_y, 3.55, PRIMARY_HEX, "1.00", "Base"),
        (3.8, 3.55, 4.35, ACCENT_HEX, "+0.09", "Step 1"),
        (6.0, 4.35, 5.05, ACCENT_HEX, "+0.06", "Step 2"),
        (8.2, base_y, 5.05, PRIMARY_HEX, "1.14", "Total"),
    ]
    bw6 = 1.15
    for idx_w, (xc, yb, yt, col, vlbl, xlbl) in enumerate(bars):
        ax6.add_patch(Rectangle((xc - bw6 / 2, yb), bw6, yt - yb, facecolor=col, edgecolor="none", alpha=0.88, zorder=3))
        ax6.text(xc, yt + 0.16, vlbl, ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=col, zorder=5)
        ax6.text(xc, base_y - 0.55, xlbl, ha="center", va="top", fontsize=7.5, fontweight="bold", color=PRIMARY_HEX)
        ax6.scatter([xc - bw6 / 2, xc + bw6 / 2], [yb, yt], s=16, color=ACCENT_HEX, zorder=6)
        if idx_w < len(bars) - 1:
            nx_l = bars[idx_w + 1][0] - bw6 / 2
            ax6.plot([xc + bw6 / 2, nx_l], [yt, yt], color=MUTED_HEX, lw=1.0, ls="--", zorder=4)
    ax6.annotate("Step Connector", xy=(4.9, 4.35), xytext=(4.9, 2.55),
                 arrowprops={"arrowstyle": "->", "color": MUTED_HEX, "lw": 0.95}, fontsize=7.3, fontweight="bold", color=MUTED_HEX, ha="center")
    ax6.annotate("Corner Anchor\n(x_i, T_i)", xy=(3.22, 4.35), xytext=(0.65, 4.78),
                 arrowprops={"arrowstyle": "->", "color": PRIMARY_HEX, "lw": 0.85}, fontsize=7.1, fontweight="bold", color=PRIMARY_HEX)

    bg.text(2.6, 1.8, "Source:", fontsize=8.0, fontweight="bold", color=PRIMARY_HEX, va="center")
    bg.text(6.4, 1.8, "Parametric Chart Drafting Specifications In chart_factory.py (300 DPI, 11.5 To 14.5 pt Projection Fonts).", fontsize=8.0, color=MUTED_HEX, va="center")
    bg.text(97.4, 1.8, "03", fontsize=8.6, fontweight="bold", color=PRIMARY_HEX, ha="right", va="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor=PAPER_HEX)
    plt.close(fig)
    return out_path


def render_all_blueprints(out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    g = EditorialGrid()
    all_specs = _build_all_23_specs(g)
    spec_map = {s["id"]: s for s in all_specs}
    written: List[Path] = []

    # 0. Three Open-Typography Oxford Editorial Slide & Chart Layout Guides
    written.append(_render_slide_grid_spec(g, out_dir / "blueprint_slide_grid_spec.png"))
    written.append(_render_page_geometry_guide(g, out_dir / "blueprint_page_geometry.png"))
    written.append(_render_chart_geometry_guide(out_dir / "blueprint_chart_geometry.png"))

    # 1. Two Full-Size 1600x900 16:9 Hero Blueprints
    for hero_id, fname in (
        ("empirical_figure_dominant", "blueprint_hero_figure_split.png"),
        ("booktabs_table_spread", "blueprint_hero_table_metrics.png"),
    ):
        sp = spec_map[hero_id]
        im = _draw_blueprint_slide(
            g,
            sp["id"],
            sp["subtitle_cn"],
            sp["zones"],
            width_px=1600,
            show_r2_mid=bool(sp.get("show_r2_mid", False)),
            show_2g_callout=bool(sp.get("show_2g_callout", False)),
            gap_2g_bottom_in=sp.get("gap_2g_bottom_in"),
            detailed=True,
        )
        p = out_dir / fname
        im.save(p)
        written.append(p)

    # 2. Four 2x3 Architectural Blueprint Atlas Sheets (zero slashes/dashes, strictly Oxford Editorial)
    sheet_meta = {
        1: ("blueprint_sheet_01_academic_core.png", "16:9 12x8 Grid Blueprints: Sheet 1 Of 4, Academic Core Layouts (01 To 06)"),
        2: ("blueprint_sheet_02_academic_analytical.png", "16:9 12x8 Grid Blueprints: Sheet 2 Of 4, Academic Analytical Layouts (07 To 12)"),
        3: ("blueprint_sheet_03_pm_vectors.png", "16:9 12x8 Grid Blueprints: Sheet 3 Of 4, Project Management Layouts (13 To 17)"),
        4: ("blueprint_sheet_04_multipanel_consulting.png", "16:9 12x8 Grid Blueprints: Sheet 4 Of 4, Multi-Panel And Data-Viz Layouts (18 To 28)"),
    }
    f_hdr = _load_font(True, 46, serif=True)
    f_leg = _load_font(False, 18)

    for s_num, (fname, title_txt) in sheet_meta.items():
        group = [sp for sp in all_specs if sp["sheet"] == s_num]
        cols, rows = 2, (len(group) + 1) // 2
        tile_w = 1120
        tile_h = int(round(tile_w * 9.0 / 16.0))
        pad_x, pad_y, top_bar = 44, 36, 138
        W = cols * tile_w + (cols + 1) * pad_x
        H = top_bar + rows * tile_h + (rows + 1) * pad_y
        canvas = Image.new("RGB", (W, H), PAPER_RGB)
        draw = ImageDraw.Draw(canvas)
        draw.text((pad_x, 26), title_txt, fill=PRIMARY_RGB, font=f_hdr)

        # Restrained Oxford Editorial Legend Strip (only Primary + Accent + Neutrals!)
        lx = pad_x
        ly = 92
        for rkey, rlbl in (
            ("title", "Title In R1"),
            ("figure", "Focal Exhibit"),
            ("table", "Booktabs Table"),
            ("text", "Open Typography"),
            ("kpi", "Metric Or Heading"),
            ("void", "Open Void"),
            ("gap", "Double Gutter (0.40 in)"),
        ):
            fc, ec, _ = ZONE_STYLES[rkey]
            draw.rectangle([lx, ly + 2, lx + 16, ly + 18], fill=fc, outline=ec, width=2)
            draw.text((lx + 22, ly), rlbl, fill=MUTED_RGB, font=f_leg)
            lx += int(draw.textlength(rlbl, font=f_leg)) + 44

        for idx, sp in enumerate(group):
            r, c = divmod(idx, cols)
            x0 = pad_x + c * (tile_w + pad_x)
            y0 = top_bar + r * (tile_h + pad_y)
            tile = _draw_blueprint_slide(
                g,
                sp["id"],
                sp["subtitle_cn"],
                sp["zones"],
                width_px=tile_w,
                show_r2_mid=bool(sp.get("show_r2_mid", False)),
                show_2g_callout=bool(sp.get("show_2g_callout", False)),
                gap_2g_bottom_in=sp.get("gap_2g_bottom_in"),
                detailed=False,
            )
            canvas.paste(tile, (x0, y0))

        if len(group) % 2 == 1:
            r, c = divmod(len(group), cols)
            x0 = pad_x + c * (tile_w + pad_x)
            y0 = top_bar + r * (tile_h + pad_y)
            canvas.paste(_draw_grid_spec_card(g, width_px=tile_w), (x0, y0))

        out_p = out_dir / fname
        canvas.save(out_p)
        written.append(out_p)

    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate 16:9 12x8 Grid Blueprint PNGs for all 28 layouts.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=SCRIPTS_DIR.parent / "assets/grid_blueprints",
        help="Destination folder for generated blueprint PNGs",
    )
    args = parser.parse_args()
    paths = render_all_blueprints(args.out_dir)
    print(f"[OK] Rendered {len(paths)} dogfooded 16:9 12x8 Grid Blueprint PNG(s) -> {args.out_dir}")
    for p in paths:
        print(f"  - {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

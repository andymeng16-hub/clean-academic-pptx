#!/usr/bin/env python3
"""
16:9 Swiss 12x8 Grid Visual Layout Blueprint Generator (render_grid_blueprints.py)

Draws crisp, architectural 16:9 wireframe blueprints directly on top of the exact
12-column x 8-row Swiss Editorial Grid (C1..C12, R1..R8, R2.5/R4.5/R6.5 half-row
rails, 2x col_gutter split gap, R1-centered title, bold Source: + page number) for
ALL 23 layout archetypes, saving both full-size 16:9 hero blueprints and 4 thematic
6-up atlas sheets into `assets/grid_blueprints/`.

Zero external dependencies beyond Pillow + grid_engine.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from grid_engine import EditorialGrid, Rect  # noqa: E402


# Color-coded architectural blueprint roles (high-contrast on pure #FFFFFF)
ZONE_STYLES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]] = {
    # role -> (fill_rgb, border_rgb, text_rgb)
    "title":   ((232, 238, 247), (22, 43, 73),   (22, 43, 73)),    # Deep Oxford Navy
    "figure":  ((251, 236, 234), (184, 58, 45),  (155, 38, 28)),   # Editorial Crimson
    "table":   ((248, 238, 230), (166, 93, 46),  (132, 68, 28)),   # Warm Sienna
    "text":    ((232, 243, 244), (32, 92, 108),  (22, 72, 86)),    # Slate Teal
    "kpi":     ((243, 236, 247), (102, 58, 128), (82, 42, 106)),   # Editorial Plum
    "void":    ((246, 247, 248), (168, 174, 182),(112, 118, 126)), # Deliberate Whitespace Void
    "chrome":  ((240, 241, 244), (90, 96, 104),  (68, 74, 82)),    # Source / Folio Chrome
    "gap":     ((255, 246, 224), (196, 134, 24), (150, 96, 10)),   # 2-Gutter / Gap Annotation
}


def _load_font(bold: bool, size: int, cjk: bool = False) -> ImageFont.ImageFont:
    if cjk:
        candidates = [
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/Library/Fonts/Arial Unicode.ttf",
        ]
    elif bold:
        candidates = [
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/HelveticaNeue.ttc",
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
        ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, max(8, size))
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
    """Render one exact 16:9 architectural Swiss grid blueprint slide."""
    dpi = width_px / g.spec.slide_width
    height_px = int(round(g.spec.slide_height * dpi))
    img = Image.new("RGB", (width_px, height_px), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    def px(val_in: float) -> float:
        return val_in * dpi

    s = width_px / 1600.0
    f_rail = _load_font(True, max(9, int(round(13 * s))))
    f_zone_h = _load_font(True, max(10, int(round(16 * s if detailed else 15 * s))))
    f_zone_b = _load_font(False, max(9, int(round(13 * s if detailed else 12 * s))))
    f_micro = _load_font(True, max(8, int(round(11 * s))))
    f_banner = _load_font(True, max(10, int(round(14 * s))), cjk=True)

    # 1. Outer 16:9 Canvas Border
    draw.rectangle([0, 0, width_px - 1, height_px - 1], outline=(180, 186, 196), width=max(1, int(round(2 * s))))

    # 2. Subtle 12x8 Swiss Grid Column & Row Rails
    col_fill = (247, 250, 253)
    col_line = (210, 224, 238)
    row_line = (232, 214, 218)

    for c in range(1, 13):
        x0, x1 = px(g.col_left(c)), px(g.col_right(c))
        draw.rectangle([x0, px(g.spec.content_top), x1, px(g.spec.content_bottom)], fill=col_fill)
        draw.line([(x0, px(0.45)), (x0, px(g.spec.content_bottom + 0.10))], fill=col_line, width=1)
        draw.line([(x1, px(0.45)), (x1, px(g.spec.content_bottom + 0.10))], fill=col_line, width=1)
        lbl = f"C{c}"
        tw = draw.textlength(lbl, font=f_rail)
        draw.text(((x0 + x1 - tw) / 2.0, px(0.49)), lbl, fill=(58, 102, 146), font=f_rail)

    for r in range(1, 9):
        y0, y1 = px(g.row_top(r)), px(g.row_bottom(r))
        draw.line([(px(0.36), y0), (px(g.spec.slide_width - 0.36), y0)], fill=row_line, width=1)
        draw.line([(px(0.36), y1), (px(g.spec.slide_width - 0.36), y1)], fill=row_line, width=1)
        lbl = f"R{r}"
        draw.text((px(0.14), (y0 + y1) / 2.0 - 7 * s), lbl, fill=(166, 68, 86), font=f_rail)

    # Optional R2 50% (R2.5), R4.5, R6.5 half-row dashed rails — labeled cleanly on RIGHT margin (zero overlap with R1..R8!)
    if show_r2_mid:
        for r_mid_idx in (2, 4, 6):
            ym = px(g.row_mid(r_mid_idx))
            is_primary_rail = r_mid_idx == 2
            _dashed_line(
                draw, px(0.46), ym, px(g.col_right(12) + 0.08), ym,
                color=(184, 58, 45) if is_primary_rail else (196, 136, 146),
                width=max(1, int(round(2 * s))) if is_primary_rail else 1,
                dash=max(4, int(round(8 * s))),
                gap=max(3, int(round(5 * s))),
            )
            if detailed:
                r_lbl = f"R{r_mid_idx}.5"
                r_col = (184, 58, 45) if is_primary_rail else (150, 88, 98)
                draw.text((px(g.col_right(12) + 0.12), ym - 10 * s if is_primary_rail else ym - 6 * s), r_lbl, fill=r_col, font=f_micro)
                if is_primary_rail:
                    draw.text((px(g.col_right(12) + 0.12), ym + 3 * s), "1.91\"", fill=r_col, font=f_micro)

    # 3. Top Margin Ban Ribbon (0.00..0.44 in)
    if show_top_ban:
        hdr_txt = f"LAYOUT: {layout_id}   |   {subtitle_cn}"
        draw.text((px(g.col_left(1)), px(0.13)), hdr_txt, fill=(22, 43, 73), font=f_banner)
        ban_txt = "NO TOP HEADER / NO SUBTITLE / NO TITLE LINE / NO SHADOW  (#FFFFFF)"
        bw = draw.textlength(ban_txt, font=f_micro)
        draw.text((px(g.col_right(12)) - bw, px(0.16)), ban_txt, fill=(184, 58, 45), font=f_micro)

    # 4. Architectural Layout Zones
    for z in zones:
        rect: Rect = z["rect"]
        role = z.get("role", "text")
        fill_c, edge_c, txt_c = ZONE_STYLES.get(role, ZONE_STYLES["text"])
        x0, y0, x1, y1 = px(rect.left), px(rect.top), px(rect.right), px(rect.bottom)
        bw_px = max(1, int(round(2 * s)))

        if role == "void":
            draw.rectangle([x0, y0, x1, y1], fill=fill_c)
            _dashed_line(draw, x0, y0, x1, y0, edge_c, bw_px)
            _dashed_line(draw, x1, y0, x1, y1, edge_c, bw_px)
            _dashed_line(draw, x1, y1, x0, y1, edge_c, bw_px)
            _dashed_line(draw, x0, y1, x0, y0, edge_c, bw_px)
        else:
            draw.rectangle([x0, y0, x1, y1], fill=fill_c, outline=edge_c, width=bw_px)

        # Diagonal light cross inside figure/chart boxes to clearly signify "VISUAL EXHIBIT"
        if role == "figure" and (x1 - x0) > 80 * s and (y1 - y0) > 60 * s:
            _dashed_line(draw, x0 + 6 * s, y0 + 6 * s, x1 - 6 * s, y1 - 6 * s, (230, 185, 178), 1, dash=6, gap=6)
            _dashed_line(draw, x1 - 6 * s, y0 + 6 * s, x0 + 6 * s, y1 - 6 * s, (230, 185, 178), 1, dash=6, gap=6)

        # Horizontal booktabs rules inside table zones
        if role == "table" and (y1 - y0) > 50 * s:
            draw.line([(x0 + 4 * s, y0 + 3 * s), (x1 - 4 * s, y0 + 3 * s)], fill=edge_c, width=max(2, int(round(3 * s))))
            draw.line([(x0 + 4 * s, y0 + (y1 - y0) * 0.24), (x1 - 4 * s, y0 + (y1 - y0) * 0.24)], fill=edge_c, width=1)
            draw.line([(x0 + 4 * s, y1 - 3 * s), (x1 - 4 * s, y1 - 3 * s)], fill=edge_c, width=max(2, int(round(3 * s))))

        # Centered multi-line label inside each zone
        title_line = str(z.get("label", ""))
        sub_lines = list(z.get("details") or [])
        if not detailed and len(sub_lines) > 1:
            sub_lines = sub_lines[:1]

        pad_in = 8 * s
        avail_w = max(20.0, (x1 - x0) - 2 * pad_in)
        avail_h = max(14.0, (y1 - y0) - 2 * pad_in)
        lh_h = 19 * s
        lh_b = 16 * s

        # Pick compact font if zone is small
        cur_fh = f_zone_h if avail_h >= 34 * s and avail_w >= 110 * s else f_micro
        cur_fb = f_zone_b if avail_h >= 54 * s and avail_w >= 120 * s else f_micro
        if cur_fh == f_micro:
            lh_h = 13 * s
        if cur_fb == f_micro:
            lh_b = 13 * s

        # Filter sub_lines so they never overflow short boxes
        visible_subs = []
        used_h = lh_h
        for sl in sub_lines:
            if used_h + lh_b <= avail_h + 2 * s:
                visible_subs.append(sl)
                used_h += lh_b

        start_y = y0 + max(3 * s, ((y1 - y0) - used_h) / 2.0)
        # Draw main zone title centered
        tw = draw.textlength(title_line, font=cur_fh)
        tx = x0 + max(4 * s, ((x1 - x0) - tw) / 2.0)
        draw.text((tx, start_y), title_line, fill=txt_c, font=cur_fh)
        cy = start_y + lh_h
        for sl in visible_subs:
            sw = draw.textlength(sl, font=cur_fb)
            sx = x0 + max(4 * s, ((x1 - x0) - sw) / 2.0)
            draw.text((sx, cy), sl, fill=txt_c, font=cur_fb)
            cy += lh_b

    # 5. Optional 2-Gutter Split Gap Callout between C8 (-1g) and C9
    if show_2g_callout:
        gx0 = px(g.col_right(8) - g.spec.col_gutter)
        gx1 = px(g.col_left(9))
        gy0 = px(g.row_mid(2))
        gy1 = px(gap_2g_bottom_in if gap_2g_bottom_in is not None else g.row_bottom(8))
        gf, ge, gt = ZONE_STYLES["gap"]
        draw.rectangle([gx0, gy0, gx1, gy1], fill=gf, outline=ge, width=1)
        g_lbl = "2g"
        gw = draw.textlength(g_lbl, font=f_micro)
        draw.text(((gx0 + gx1 - gw) / 2.0, (gy0 + gy1) / 2.0 - 14 * s), g_lbl, fill=gt, font=f_micro)
        if detailed:
            g_lbl2 = "0.40\""
            gw2 = draw.textlength(g_lbl2, font=f_micro)
            draw.text(((gx0 + gx1 - gw2) / 2.0, (gy0 + gy1) / 2.0 + 2 * s), g_lbl2, fill=gt, font=f_micro)

    # 6. Universal Footer Chrome Rail (y=7.03 in): Bold Source: (C1..C10) + Page # (C11..C12)
    fy0 = px(g.spec.footer_top)
    fy1 = px(g.spec.footer_top + g.spec.footer_height)
    cf, ce, ct = ZONE_STYLES["chrome"]
    draw.rectangle([px(g.col_left(1)), fy0, px(g.col_right(10)), fy1], fill=cf, outline=ce, width=1)
    src_b = "Source: "
    src_r = "Bold prefix + regular citation/note (10.5pt, C1..C10)" if detailed else "Bold prefix + regular note (C1..C10)"
    draw.text((px(g.col_left(1)) + 8 * s, fy0 + 5 * s), src_b, fill=(22, 43, 73), font=f_micro)
    sb_w = draw.textlength(src_b, font=f_micro)
    draw.text((px(g.col_left(1)) + 8 * s + sb_w, fy0 + 5 * s), src_r, fill=ct, font=f_zone_b if detailed else f_micro)

    draw.rectangle([px(g.col_left(11)), fy0, px(g.col_right(12)), fy1], fill=cf, outline=ce, width=1)
    pg_txt = "01 (11pt)" if detailed else "01"
    pw = draw.textlength(pg_txt, font=f_micro)
    draw.text((px(g.col_right(12)) - pw - 8 * s, fy0 + 5 * s), pg_txt, fill=(22, 43, 73), font=f_micro)

    return img


def _build_all_23_specs(g: EditorialGrid) -> List[Dict[str, Any]]:
    rg = g.spec.row_gutter
    cg = g.spec.col_gutter
    c1 = g.col_left(1)
    c9 = g.col_left(9)

    return [
        # --- SHEET 1: Academic Narrative Core (01-06) ---
        {
            "id": "cover_editorial",
            "sheet": 1,
            "subtitle_cn": "01 学术封面（唯一允许副标题，右上大留白）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "chrome", "label": "Kicker (C1..C9 R1, 11.5pt)"},
                {"rect": g.cell(1, 9, 2, 3), "role": "title", "label": "COVER DISPLAY TITLE", "details": ["C1..C9 x R2..R4 | 44pt Serif Bold"]},
                {"rect": g.cell(1, 8, 5, 2), "role": "text", "label": "Cover Subtitle (Optional)", "details": ["C1..C8 x R5..R6 | 18pt"]},
                {"rect": g.cell(1, 7, 7, 2), "role": "chrome", "label": "Author / Affiliation (C1..C7 R7..R8)"},
                {"rect": g.cell(9, 4, 7, 2), "role": "chrome", "label": "Venue / Date (C9..C12 R7..R8)"},
                {"rect": g.cell(10, 3, 1, 6), "role": "void", "label": "OPEN VOID", "details": ["C10..C12 R1..R6", "(or Bleed Photo)"]},
            ],
        },
        {
            "id": "section_monolith",
            "sheet": 1,
            "subtitle_cn": "02 章节巨型编号过渡页（高留白节奏呼吸）",
            "zones": [
                {"rect": g.cell(1, 3, 2, 4), "role": "kpi", "label": "01", "details": ["C1..C3 x R2..R5", "88pt Display Numeral"]},
                {"rect": g.cell(4, 1, 2, 5), "role": "void", "label": "C4 Void", "details": ["0.75pt line"]},
                {"rect": g.cell(5, 7, 2, 3), "role": "title", "label": "SECTION TITLE", "details": ["C5..C11 x R2..R4 | 36pt Bold"]},
                {"rect": g.cell(5, 7, 5, 3), "role": "text", "label": "Scope Beamer Bullets (Optional)", "details": ["C5..C11 x R5..R7 | 16.5pt"]},
            ],
        },
        {
            "id": "thesis_asymmetric_split",
            "sheet": 1,
            "subtitle_cn": "03 非对称论点页（左4列论点 + C5留白 + 右7列要点）",
            "zones": [
                {"rect": g.cell(1, 4, 1, 4), "role": "title", "label": "LEFT RAIL THESIS", "details": ["C1..C4 x R1..R4", "27pt Serif Bold"]},
                {"rect": g.cell(1, 4, 6, 3), "role": "chrome", "label": "Meta Phrases", "details": ["C1..C4 x R6..R8 | 11.5pt"]},
                {"rect": g.cell(5, 1, 1, 8), "role": "void", "label": "C5", "details": ["VOID", "No Wall"]},
                {"rect": g.cell(6, 7, 1, 1), "role": "kpi", "label": "Right Header (C6..C12 R1 | 18pt)"},
                {"rect": g.cell(6, 7, 2, 7), "role": "text", "label": "LATEX BEAMER BULLETS", "details": ["C6..C12 x R2..R8 | 16.5pt L1 / 14.5pt L2", "Native OOXML hanging indent, <= 4 bullets"]},
            ],
        },
        {
            "id": "empirical_figure_dominant",
            "sheet": 1,
            "subtitle_cn": "04 主图/CLD/哈维球主导页（R1居中标题 + R2.5起排 + 双间隔）",
            "show_r2_mid": True,
            "show_2g_callout": True,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "1-LINE SLIDE TITLE (R1 Vertically Centered, 26.5-29pt, C1..C12)"},
                {"rect": Rect(c1, g.row_mid(2), g.span_width(8) - cg, g.row_bottom(8) - g.row_mid(2)), "role": "figure", "label": "MAIN FIGURE / CHART / GRID-CLD", "details": ["C1..C8 (-1 col_gutter = 7.73 in) x R2.5..R8 (4.92 in)", "Starts at R2 50% (y=1.91 in) | Full C1..C12 if no rail"]},
                {"rect": Rect(c9, g.row_mid(2), g.span_width(4), g.row_mid(4) - g.row_mid(2) - rg), "role": "text", "label": "Side Block 1 / Heading + Sub", "details": ["C9..C12 x R2.5..R4.3", "18pt Hdr / 12.5pt Sub / 15pt Body"]},
                {"rect": Rect(c9, g.row_mid(4), g.span_width(4), g.row_mid(6) - g.row_mid(4) - rg), "role": "text", "label": "Side Block 2 / Bullets", "details": ["C9..C12 x R4.5..R6.3", "0.5pt whisper divider"]},
                {"rect": Rect(c9, g.row_mid(6), g.span_width(4), g.row_mid(8) - g.row_mid(6) - rg), "role": "text", "label": "Side Block 3 / Bullets", "details": ["C9..C12 x R6.5..R8.3", "Zero orphan words"]},
            ],
        },
        {
            "id": "booktabs_table_spread",
            "sheet": 1,
            "subtitle_cn": "05 学术三线表页（R2.5起排 + 可选右侧<=2指标锁平）",
            "show_r2_mid": True,
            "show_2g_callout": True,
            "gap_2g_bottom_in": g.row_mid(6) - rg,
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "1-LINE SLIDE TITLE (R1 Vertically Centered, 26.5-29pt, C1..C12)"},
                {"rect": Rect(c1, g.row_mid(2), g.span_width(8) - cg, g.row_mid(6) - rg - g.row_mid(2)), "role": "table", "label": "BOOKTABS THREE-LINE TABLE", "details": ["C1..C8 (-1g) x R2.5..R5.8 (or full C1..C12 w/o side_metrics)", "15/14.5pt (<=4 rows) | 13/12pt (>=5 rows) | Zero vertical lines"]},
                {"rect": Rect(c9, g.row_mid(2), g.span_width(4), g.row_mid(4) - g.row_mid(2) - rg), "role": "kpi", "label": "Side Metric 1 (83%)", "details": ["C9..C12 x R2.5..R4.3", "38pt + 14pt (Top Lock)"]},
                {"rect": Rect(c9, g.row_mid(4), g.span_width(4), g.row_mid(6) - rg - g.row_mid(4)), "role": "kpi", "label": "Side Metric 2 (89%)", "details": ["C9..C12 x R4.5..R5.8", "Bottom-Locked to Table"]},
                {"rect": Rect(c1, g.row_mid(6), g.span_width(12), g.row_bottom(8) - g.row_mid(6)), "role": "text", "label": "ANALYTICAL BEAMER TAKEAWAYS (C1..C12 x R6.5..R8 | 15.5pt)"},
            ],
        },
        {
            "id": "equation_derivation",
            "sheet": 1,
            "subtitle_cn": "06 计量模型与识别假设推导页（左公式符号 + 右假设）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "SLIDE TITLE (C1..C10 x R1 | 23-28pt)"},
                {"rect": g.cell(1, 7, 2, 2), "role": "figure", "label": "LATEX EQUATION (300-DPI PNG)", "details": ["C1..C7 x R2..R3 | 19pt Math Display"]},
                {"rect": g.cell(1, 7, 4, 1), "role": "kpi", "label": "Notation Header (C1..C7 R4 | 18pt)"},
                {"rect": g.cell(1, 7, 5, 4), "role": "text", "label": "MODEL NOTATION BULLETS", "details": ["C1..C7 x R5..R8 | 15.5pt"]},
                {"rect": g.cell(8, 5, 2, 1), "role": "kpi", "label": "Assumptions Hdr (C8..C12 R2)"},
                {"rect": g.cell(8, 5, 3, 6), "role": "text", "label": "IDENTIFYING ASSUMPTIONS", "details": ["C8..C12 x R3..R8 | 15.5pt"]},
            ],
        },
        # --- SHEET 2: Academic Analytical Archetypes (07-12) ---
        {
            "id": "two_column_contrast",
            "sheet": 2,
            "subtitle_cn": "07 非对称 5:6 双栏对比页（C6 整列留白，零中墙线）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "SLIDE TITLE (C1..C9 x R1 | 26pt)"},
                {"rect": g.cell(1, 5, 2, 1), "role": "chrome", "label": "Baseline Header (C1..C5 R2 | 18pt)"},
                {"rect": g.cell(1, 5, 3, 6), "role": "text", "label": "LEFT CONTRAST BULLETS", "details": ["C1..C5 x R3..R8 | 15.5pt"]},
                {"rect": g.cell(6, 1, 2, 7), "role": "void", "label": "C6", "details": ["VOID"]},
                {"rect": g.cell(7, 6, 2, 1), "role": "kpi", "label": "Focal Header (C7..C12 R2 | 18pt Accent)"},
                {"rect": g.cell(7, 6, 3, 6), "role": "text", "label": "RIGHT FOCAL BULLETS", "details": ["C7..C12 x R3..R8 | 16.5pt"]},
            ],
        },
        {
            "id": "horizontal_ledger",
            "sheet": 2,
            "subtitle_cn": "08 水平编辑台账页（替代三栏卡片，横线分隔 3 行）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 2), "role": "title", "label": "SLIDE TITLE (C1..C9 x R1..R2 | 26pt)"},
                {"rect": g.cell(10, 3, 1, 2), "role": "chrome", "label": "Meta (C10..C12)"},
                {"rect": g.cell(1, 1, 3, 2), "role": "kpi", "label": "01"},
                {"rect": g.cell(2, 3, 3, 2), "role": "table", "label": "Row 1 Label (16.5pt)"},
                {"rect": g.cell(5, 8, 3, 2), "role": "text", "label": "Row 1 Beamer Sentence (C5..C12 R3..R4 | 16.5pt)"},
                {"rect": g.cell(1, 1, 5, 2), "role": "kpi", "label": "02"},
                {"rect": g.cell(2, 3, 5, 2), "role": "table", "label": "Row 2 Label (16.5pt)"},
                {"rect": g.cell(5, 8, 5, 2), "role": "text", "label": "Row 2 Beamer Sentence (C5..C12 R5..R6 | 16.5pt)"},
                {"rect": g.cell(1, 1, 7, 2), "role": "kpi", "label": "03"},
                {"rect": g.cell(2, 3, 7, 2), "role": "table", "label": "Row 3 Label (16.5pt)"},
                {"rect": g.cell(5, 8, 7, 2), "role": "text", "label": "Row 3 Beamer Sentence (C5..C12 R7..R8 | 16.5pt)"},
            ],
        },
        {
            "id": "kpi_metric_lead",
            "sheet": 2,
            "subtitle_cn": "09 核心量化锚点页（左<=2个大数字 + 右解读，禁3+堆砌）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 2), "role": "title", "label": "SLIDE TITLE (C1..C10 x R1..R2 | 26pt)"},
                {"rect": g.cell(1, 5, 3, 3), "role": "kpi", "label": "HERO METRIC 1", "details": ["C1..C5 x R3..R5", "42-46pt + 15pt Label"]},
                {"rect": g.cell(1, 5, 6, 3), "role": "kpi", "label": "HERO METRIC 2 (Max 2)", "details": ["C1..C5 x R6..R8", "Zero cage lines"]},
                {"rect": g.cell(6, 1, 3, 6), "role": "void", "label": "C6", "details": ["VOID"]},
                {"rect": g.cell(7, 6, 3, 1), "role": "table", "label": "Right Header (C7..C12 R3 | 18pt)"},
                {"rect": g.cell(7, 6, 4, 5), "role": "text", "label": "EMPIRICAL INTERPRETATION", "details": ["C7..C12 x R4..R8 | 16.5pt"]},
            ],
        },
        {
            "id": "matrix_framework",
            "sheet": 2,
            "subtitle_cn": "10 开放式 2x2 十字象限矩阵（细线十字轴，零卡片框）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "SLIDE TITLE (C1..C10 x R1 | 26pt)"},
                {"rect": g.cell(2, 11, 2, 1), "role": "chrome", "label": "X-AXIS LABEL (C2..C12 x R2 | 11pt)"},
                {"rect": g.cell(1, 1, 3, 6), "role": "chrome", "label": "Y-AXIS", "details": ["C1"]},
                {"rect": g.cell(2, 5, 3, 3), "role": "text", "label": "Quadrant 1", "details": ["C2..C6 x R3..R5 | 16/14.5pt"]},
                {"rect": g.cell(8, 5, 3, 3), "role": "kpi", "label": "Quadrant 2 (Focal)", "details": ["C8..C12 x R3..R5 | Accent"]},
                {"rect": g.cell(2, 5, 6, 3), "role": "text", "label": "Quadrant 3", "details": ["C2..C6 x R6..R8 | 16/14.5pt"]},
                {"rect": g.cell(8, 5, 6, 3), "role": "text", "label": "Quadrant 4", "details": ["C8..C12 x R6..R8 | 16/14.5pt"]},
            ],
        },
        {
            "id": "timeline_process",
            "sheet": 2,
            "subtitle_cn": "11 水平时间轴与阶段演进页（R3/R4 水平主轴 + 4阶段）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "SLIDE TITLE (C1..C10 x R1 | 26pt)"},
                {"rect": g.cell(1, 3, 2, 2), "role": "kpi", "label": "Stage 1 (C1..C3)", "details": ["R2 Period / R3 Title"]},
                {"rect": g.cell(4, 3, 2, 2), "role": "figure", "label": "Stage 2 Focal", "details": ["C4..C6 R2..R3"]},
                {"rect": g.cell(7, 3, 2, 2), "role": "kpi", "label": "Stage 3 (C7..C9)", "details": ["R2 Period / R3 Title"]},
                {"rect": g.cell(10, 3, 2, 2), "role": "kpi", "label": "Stage 4 (C10..C12)", "details": ["R2 Period / R3 Title"]},
                {"rect": g.cell(1, 3, 4, 5), "role": "text", "label": "Bullets 1", "details": ["R4..R8 14.5pt"]},
                {"rect": g.cell(4, 3, 4, 5), "role": "text", "label": "Bullets 2", "details": ["R4..R8 14.5pt"]},
                {"rect": g.cell(7, 3, 4, 5), "role": "text", "label": "Bullets 3", "details": ["R4..R8 14.5pt"]},
                {"rect": g.cell(10, 3, 4, 5), "role": "text", "label": "Bullets 4", "details": ["R4..R8 14.5pt"]},
            ],
        },
        {
            "id": "conclusion_synthesis",
            "sheet": 2,
            "subtitle_cn": "12 结论与局限收尾页（替代 Thank You 页，右上安静留白）",
            "zones": [
                {"rect": g.cell(1, 7, 1, 2), "role": "title", "label": "CLOSING TITLE (C1..C7 R1..R2 | 30pt)"},
                {"rect": g.cell(1, 7, 3, 6), "role": "text", "label": "TAKEAWAYS & LIMITATIONS", "details": ["C1..C7 x R3..R8 | 16.5pt Beamer Bullets"]},
                {"rect": g.cell(8, 1, 1, 8), "role": "void", "label": "C8", "details": ["VOID"]},
                {"rect": g.cell(9, 4, 1, 4), "role": "void", "label": "QUIET UPPER VOID", "details": ["C9..C12 x R1..R4"]},
                {"rect": g.cell(9, 4, 5, 4), "role": "chrome", "label": "Author / Contact / Code", "details": ["C9..C12 x R5..R8 | 13.5/11.5pt"]},
            ],
        },
        # --- SHEET 3: Project Management Native Vector Archetypes (13-17) ---
        {
            "id": "gantt_roadmap",
            "sheet": 3,
            "subtitle_cn": "13 原生矢量甘特图（C1-4 任务列 + C5-12 八周期一对一锁列）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "GANTT TITLE (C1..C9 R1 | 23.5pt)"},
                {"rect": g.cell(10, 3, 1, 1), "role": "chrome", "label": "Horizon (C10..C12)"},
                {"rect": g.cell(1, 4, 2, 1), "role": "table", "label": "Work Package (C1..C4 R2)"},
                {"rect": g.cell(5, 8, 2, 1), "role": "table", "label": "PERIODS Q1..Q8 LOCKED 1-TO-1 TO C5..C12 (R2)"},
                {"rect": g.cell(1, 4, 3, 4), "role": "text", "label": "Task Labels", "details": ["C1..C4 x R3..R6"]},
                {"rect": g.cell(5, 8, 3, 4), "role": "figure", "label": "FLAT VECTOR BARS + DIAMONDS", "details": ["C5..C12 x R3..R6 (or R3..R8)", "Accent critical path | <=0.18in milestones"]},
                {"rect": g.cell(1, 12, 7, 2), "role": "text", "label": "SCHEDULE TAKEAWAYS (C1..C12 x R7..R8 | 12pt)"},
            ],
        },
        {
            "id": "wbs_hierarchy",
            "sheet": 3,
            "subtitle_cn": "14 原生矢量 WBS 工作分解树（零卡片正交细线）",
            "zones": [
                {"rect": g.cell(1, 12, 1, 1), "role": "title", "label": "WBS TITLE (C1..C12 x R1 | 22.5pt)"},
                {"rect": g.cell(4, 6, 2, 1), "role": "kpi", "label": "LEVEL-0 ROOT (C4..C9 x R2 | 13.5pt)"},
                {"rect": g.cell(1, 4, 3, 6), "role": "text", "label": "WP 1.1 + Deliverables", "details": ["C1..C4 x R3..R8 | 10.8pt"]},
                {"rect": g.cell(5, 4, 3, 6), "role": "text", "label": "WP 1.2 + Deliverables", "details": ["C5..C8 x R3..R8 | 10.8pt"]},
                {"rect": g.cell(9, 4, 3, 6), "role": "text", "label": "WP 1.3 + Deliverables", "details": ["C9..C12 x R3..R8 | 10.8pt"]},
            ],
        },
        {
            "id": "cpm_network",
            "sheet": 3,
            "subtitle_cn": "15 关键路径 CPM 依赖网络（4阶段 x 2泳道正交折线）",
            "zones": [
                {"rect": g.cell(1, 9, 1, 1), "role": "title", "label": "CPM TITLE (C1..C9 R1 | 24pt)"},
                {"rect": g.cell(10, 3, 1, 1), "role": "chrome", "label": "Critical Path Meta"},
                {"rect": g.cell(1, 3, 2, 2), "role": "figure", "label": "A1 Critical", "details": ["Stage 0 Lane 0"]},
                {"rect": g.cell(4, 3, 2, 2), "role": "figure", "label": "A2 Critical", "details": ["Stage 1 Lane 0"]},
                {"rect": g.cell(7, 3, 2, 2), "role": "figure", "label": "A4 Critical", "details": ["Stage 2 Lane 0"]},
                {"rect": g.cell(10, 3, 2, 2), "role": "figure", "label": "A6 Critical", "details": ["Stage 3 Lane 0"]},
                {"rect": g.cell(4, 3, 4, 3), "role": "text", "label": "A3 Float", "details": ["Stage 1 Lane 1"]},
                {"rect": g.cell(7, 3, 4, 3), "role": "text", "label": "A5 Float", "details": ["Stage 2 Lane 1"]},
                {"rect": g.cell(1, 12, 7, 2), "role": "text", "label": "CRITICAL PATH TAKEAWAYS (C1..C12 x R7..R8 | 12pt)"},
            ],
        },
        {
            "id": "raci_matrix",
            "sheet": 3,
            "subtitle_cn": "16 RACI 治理职责矩阵（三线表着色编码，零胶囊标签）",
            "zones": [
                {"rect": g.cell(1, 8, 1, 1), "role": "title", "label": "RACI TITLE (C1..C8 R1 | 24pt)"},
                {"rect": g.cell(9, 4, 1, 1), "role": "chrome", "label": "R / A / C / I Legend (C9..C12)"},
                {"rect": g.cell(1, 12, 2, 5), "role": "table", "label": "BOOKTABS RACI MATRIX", "details": ["C1..C12 x R2..R6 | R=Accent Bold, A=Primary Bold, C/I=Muted"]},
                {"rect": g.cell(1, 10, 7, 2), "role": "text", "label": "GOVERNANCE TAKEAWAYS (C1..C10 x R7..R8 | 12pt)"},
            ],
        },
        {
            "id": "stage_gate",
            "sheet": 3,
            "subtitle_cn": "17 阶段门控审批页（强调色竖门线分隔 3-4 阶段）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "STAGE-GATE TITLE (C1..C10 R1 | 24pt)"},
                {"rect": g.cell(1, 4, 2, 7), "role": "text", "label": "STAGE 01", "details": ["C1..C4 x R2..R8", "Gate tag + Criteria"]},
                {"rect": g.cell(5, 4, 2, 7), "role": "kpi", "label": "STAGE 02 (GATE 1)", "details": ["C5..C8 x R2..R8", "1.4pt Accent Gate Line"]},
                {"rect": g.cell(9, 4, 2, 7), "role": "text", "label": "STAGE 03 (GATE 2)", "details": ["C9..C12 x R2..R8", "1.4pt Accent Gate Line"]},
            ],
        },
        # --- SHEET 4: Multi-Panel, Architecture & Consulting Strategy Matrices (18-23) ---
        {
            "id": "multi_panel_charts",
            "sheet": 4,
            "subtitle_cn": "18 多图联动页（columns_2 / columns_3 / rail_plus_panels）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "MULTI-PANEL TITLE (C1..C10 R1 | 24pt)"},
                {"rect": g.cell(1, 6, 2, 1), "role": "kpi", "label": "Panel 1 Header (C1..C6 R2 | 13.8pt)"},
                {"rect": g.cell(7, 6, 2, 1), "role": "kpi", "label": "Panel 2 Header (C7..C12 R2 | 13.8pt)"},
                {"rect": g.cell(1, 6, 3, 4), "role": "figure", "label": "CHART PANEL 1", "details": ["C1..C6 x R3..R6 (5.90 x 2.92 in)"]},
                {"rect": g.cell(7, 6, 3, 4), "role": "figure", "label": "CHART PANEL 2", "details": ["C7..C12 x R3..R6 (5.90 x 2.92 in)"]},
                {"rect": g.cell(1, 6, 7, 2), "role": "text", "label": "Panel 1 Takeaways (R7..R8 | 11.6pt)"},
                {"rect": g.cell(7, 6, 7, 2), "role": "text", "label": "Panel 2 Takeaways (R7..R8 | 11.6pt)"},
            ],
        },
        {
            "id": "kpi_architecture_split",
            "sheet": 4,
            "subtitle_cn": "19 左锚点＋右水平分层架构页（C4 留白通道，零卡片）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "ARCHITECTURE TITLE (C1..C10 R1 | 24pt)"},
                {"rect": g.cell(1, 3, 2, 7), "role": "kpi", "label": "LEFT ANCHOR RAIL", "details": ["C1..C3 x R2..R8", "<=2 KPIs or Bullets"]},
                {"rect": g.cell(4, 1, 2, 7), "role": "void", "label": "C4", "details": ["VOID"]},
                {"rect": g.cell(5, 8, 2, 1), "role": "table", "label": "Right Architecture Header (C5..C12 R2 | 14pt)"},
                {"rect": g.cell(5, 8, 3, 2), "role": "text", "label": "Layer 1: C5..C6 Label + C7..C12 Sub-Cols (R3..R4)"},
                {"rect": g.cell(5, 8, 5, 2), "role": "figure", "label": "Layer 2 (Focal): C5..C6 + C7..C12 (R5..R6)"},
                {"rect": g.cell(5, 8, 7, 2), "role": "text", "label": "Layer 3: C5..C6 Label + C7..C12 Sub-Cols (R7..R8)"},
            ],
        },
        {
            "id": "small_multiples_grid",
            "sheet": 4,
            "subtitle_cn": "20 2x2 同尺度小多图队列页（统一坐标轴对比异质性）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "SMALL MULTIPLES TITLE (C1..C10 R1 | 24pt)"},
                {"rect": g.cell(1, 12, 2, 1), "role": "text", "label": "Top Synthesis Bullet (C1..C12 R2 | 11.6pt)"},
                {"rect": g.cell(1, 6, 3, 3), "role": "figure", "label": "Cohort 1 (C1..C6 R3..R5)"},
                {"rect": g.cell(7, 6, 3, 3), "role": "figure", "label": "Cohort 2 (C7..C12 R3..R5)"},
                {"rect": g.cell(1, 6, 6, 3), "role": "figure", "label": "Cohort 3 (C1..C6 R6..R8)"},
                {"rect": g.cell(7, 6, 6, 3), "role": "figure", "label": "Cohort 4 (C7..C12 R6..R8)"},
            ],
        },
        {
            "id": "executive_matrix_summary",
            "sheet": 4,
            "subtitle_cn": "21 咨询高管上下同轨矩阵（上3诊断对齐下3支柱 + R8底座）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "EXECUTIVE MATRIX TITLE (C1..C10 R1 | 21-24pt)"},
                {"rect": g.cell(1, 4, 2, 3), "role": "text", "label": "Top Col 1 (C1..C4)", "details": ["R2 Hdr / R3..R4"]},
                {"rect": g.cell(5, 4, 2, 3), "role": "text", "label": "Top Col 2 (C5..C8)", "details": ["R2 Hdr / R3..R4"]},
                {"rect": g.cell(9, 4, 2, 3), "role": "text", "label": "Top Col 3 (C9..C12)", "details": ["R2 Hdr / R3..R4"]},
                {"rect": g.cell(1, 12, 5, 1), "role": "kpi", "label": "R5 MATRIX THESIS BAND (1.5pt Accent Top Rule | 14.5pt)"},
                {"rect": g.cell(1, 4, 6, 2), "role": "figure", "label": "Pillar 1 (C1..C4 R6..R7)"},
                {"rect": g.cell(5, 4, 6, 2), "role": "figure", "label": "Pillar 2 (C5..C8 R6..R7)"},
                {"rect": g.cell(9, 4, 6, 2), "role": "figure", "label": "Pillar 3 (C9..C12 R6..R7)"},
                {"rect": g.cell(1, 12, 8, 1), "role": "table", "label": "R8 SPANNING FOUNDATION (C1..C4 Label + C5..C12 Text)"},
            ],
        },
        {
            "id": "strategy_evidence_split",
            "sheet": 4,
            "subtitle_cn": "22 5:6 证据与策略拆分页（紧凑三线表 + 三圆 Venn 图）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "STRATEGY SPLIT TITLE (C1..C10 R1 | 21-24pt)"},
                {"rect": g.cell(1, 5, 2, 3), "role": "table", "label": "Left Top Table (C1..C5 R2..R4)"},
                {"rect": g.cell(1, 5, 5, 4), "role": "table", "label": "Left Bottom Table/Bullets (R5..R8)"},
                {"rect": g.cell(6, 1, 2, 7), "role": "void", "label": "C6", "details": ["VOID"]},
                {"rect": g.cell(7, 6, 2, 3), "role": "table", "label": "Right Top Table (C7..C12 R2..R4)"},
                {"rect": g.cell(7, 3, 5, 4), "role": "text", "label": "Bullets", "details": ["C7..C9 R5..R8"]},
                {"rect": g.cell(10, 3, 5, 4), "role": "figure", "label": "VENN 3-WAY", "details": ["C10..C12 R5..R8"]},
            ],
        },
        {
            "id": "swimlane_strategy_matrix",
            "sheet": 4,
            "subtitle_cn": "23 横向泳道策略矩阵（左3等高泳道 + C8留白 + 右双模块）",
            "zones": [
                {"rect": g.cell(1, 10, 1, 1), "role": "title", "label": "SWIMLANE TITLE (C1..C10 R1 | 21-24pt)"},
                {"rect": g.cell(1, 7, 2, 1), "role": "kpi", "label": "Left Swimlane Header (C1..C7 R2 | 13.2pt)"},
                {"rect": g.cell(1, 2, 3, 2), "role": "table", "label": "Track 01"},
                {"rect": g.cell(3, 5, 3, 2), "role": "text", "label": "Lane 1 Content (C3..C7 R3..R4)"},
                {"rect": g.cell(1, 2, 5, 2), "role": "figure", "label": "Track 02"},
                {"rect": g.cell(3, 5, 5, 2), "role": "text", "label": "Lane 2 Content (C3..C7 R5..R6)"},
                {"rect": g.cell(1, 2, 7, 2), "role": "table", "label": "Track 03"},
                {"rect": g.cell(3, 5, 7, 2), "role": "text", "label": "Lane 3 Content (C3..C7 R7..R8)"},
                {"rect": g.cell(8, 1, 2, 7), "role": "void", "label": "C8", "details": ["VOID"]},
                {"rect": g.cell(9, 4, 2, 3), "role": "kpi", "label": "Right Top Block", "details": ["C9..C12 R2..R4"]},
                {"rect": g.cell(9, 4, 5, 4), "role": "text", "label": "Right Bottom Block", "details": ["C9..C12 R5..R8"]},
            ],
        },
    ]


def _draw_grid_spec_card(g: EditorialGrid, width_px: int = 1120) -> Image.Image:
    """Render a crisp Swiss 12x8 Grid Geometry & Hard Constraints Quick-Reference card."""
    dpi = width_px / g.spec.slide_width
    height_px = int(round(g.spec.slide_height * dpi))
    img = Image.new("RGB", (width_px, height_px), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    s = width_px / 1120.0

    f_title = _load_font(True, int(round(20 * s)))
    f_sec = _load_font(True, int(round(13 * s)), cjk=True)
    f_body = _load_font(False, int(round(12 * s)), cjk=True)
    f_mono = _load_font(True, int(round(12 * s)))

    draw.rectangle([0, 0, width_px - 1, height_px - 1], outline=(180, 186, 196), width=max(1, int(round(2 * s))))
    pad = int(round(36 * s))
    draw.text((pad, int(round(24 * s))), "12×8 SWISS EDITORIAL GRID — EXACT CONSTANTS & HARD RULES", fill=(22, 43, 73), font=f_title)
    draw.line([(pad, int(round(56 * s))), (width_px - pad, int(round(56 * s)))], fill=(22, 43, 73), width=2)

    col1_x = pad
    col2_x = int(round(width_px * 0.52))
    y = int(round(74 * s))
    lh = int(round(24 * s))

    draw.text((col1_x, y), "1. 16:9 Grid Geometry (grid_engine.py)", fill=(184, 58, 45), font=f_sec)
    y1 = y + int(round(26 * s))
    geom_rows = [
        ("Slide Canvas:", "13.3333 × 7.5000 in (16:9 Widescreen)"),
        ("Paper Default:", "#FFFFFF Pure White (All 7 Standard Palettes)"),
        ("Outer Margin X:", "0.6667 in left & right (Content W = 12.00 in)"),
        ("12 Columns:", "Width = 0.8167 in  |  1g Gutter = 0.2000 in"),
        ("Split Channel:", "2g = 0.4000 in between C8 (-1g) & C9"),
        ("Content Band Y:", "0.8333 in (R1 top) to 6.8333 in (R8 bottom)"),
        ("8 Rows:", "Height = 0.6188 in  |  Row Gutter = 0.1500 in"),
        ("Half-Row Rails:", "R2.5 = 1.912\" | R4.5 = 3.449\" | R6.5 = 4.987\""),
        ("Footer Chrome:", "y = 7.028\" | Bold Source: (C1..C10) + Page (C11..C12)"),
    ]
    for k, v in geom_rows:
        draw.text((col1_x, y1), k, fill=(22, 43, 73), font=f_mono)
        draw.text((col1_x + int(round(138 * s)), y1), v, fill=(45, 50, 58), font=f_body)
        y1 += lh

    draw.text((col2_x, y), "2. Typography Scale & Zero-Tolerance Bans", fill=(184, 58, 45), font=f_sec)
    y2 = y + int(round(26 * s))
    rule_rows = [
        ("Slide Title:", "26.5–29 pt Serif Bold, 1-line R1 vertically centered"),
        ("Beamer Body:", "16.5 pt L1 / 15.5 pt compact / 14.5 pt L2 (<= 4 bullets)"),
        ("Booktabs Table:", "15/14.5 pt (<=4 rows) | 13/12 pt (>=5 rows), 0 vert rules"),
        ("Side Blocks:", "18 pt head / 12.5 pt subhead / 15 pt body (R2.5/4.5/6.5)"),
        ("Chart Fonts:", "14.5 pt title / 12.5 pt axis&node / 11.5 pt tick&label"),
        ("Source / Folio:", "10.5 pt Bold Source: prefix + regular note | 11 pt page #"),
        ("BAN 01:", "NO top header / running footer / title underline / shadow"),
        ("BAN 02:", "NO slide-top subtitles (cover_editorial only; side sub=12.5pt)"),
        ("BAN 03:", "NO cards, pill tags, upscaled <110 DPI imgs, or 3+ KPIs"),
        ("BAN 04:", "NO orphan 1-word tails (R03-ORPHAN-LINE + Auto Alt Text)"),
    ]
    for k, v in rule_rows:
        col_k = (184, 58, 45) if k.startswith("BAN") else (22, 43, 73)
        draw.text((col2_x, y2), k, fill=col_k, font=f_mono)
        draw.text((col2_x + int(round(126 * s)), y2), v, fill=(45, 50, 58), font=f_body)
        y2 += lh

    # Bottom verification bar
    by = height_px - int(round(68 * s))
    draw.line([(pad, by - int(round(12 * s))), (width_px - pad, by - int(round(12 * s)))], fill=(210, 224, 238), width=1)
    draw.text(
        (pad, by),
        "Machine-Readable Spec: templates/grid_blueprint_registry.json  |  23 Layouts + 23 Charts  |  5-Gate Strict Pipeline Enforced",
        fill=(32, 92, 108),
        font=f_sec,
    )
    draw.text(
        (pad, by + int(round(22 * s))),
        "Regenerate anytime: python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints",
        fill=(90, 96, 104),
        font=f_body,
    )
    return img


def _setup_cad_matplotlib() -> Any:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": [
                "Hiragino Sans GB",
                "PingFang SC",
                "STHeiti",
                "Helvetica Neue",
                "Arial",
                "DejaVu Sans",
            ],
            "axes.unicode_minus": False,
            "figure.facecolor": "#FFFFFF",
            "savefig.facecolor": "#FFFFFF",
        }
    )
    return plt


def _cad_dim_h(ax, x1: float, x2: float, y_dim: float, y_ref: float, label: str, color: str = "#8C580A", fs: float = 8.8) -> None:
    """Draw ISO 128 horizontal dimension line with extension witness lines and arrowheads."""
    # Witness lines from object edge y_ref to slightly past y_dim
    sgn = 1.0 if y_dim >= y_ref else -1.0
    ax.plot([x1, x1], [y_ref, y_dim + sgn * 0.14], color=color, lw=0.7, alpha=0.8)
    ax.plot([x2, x2], [y_ref, y_dim + sgn * 0.14], color=color, lw=0.7, alpha=0.8)
    ax.annotate(
        "", xy=(x2, y_dim), xytext=(x1, y_dim),
        arrowprops={"arrowstyle": "<->,head_width=0.18,head_length=0.28", "color": color, "lw": 0.9},
        zorder=8,
    )
    ax.text(
        (x1 + x2) / 2.0, y_dim, f" {label} ",
        ha="center", va="center", fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.12", "facecolor": "#FFFFFF", "edgecolor": "none"},
        zorder=9,
    )


def _cad_dim_v(ax, y1: float, y2: float, x_dim: float, x_ref: float, label: str, color: str = "#8C580A", fs: float = 8.6) -> None:
    """Draw ISO 128 vertical dimension line with witness lines and arrowheads."""
    sgn = 1.0 if x_dim >= x_ref else -1.0
    ax.plot([x_ref, x_dim + sgn * 0.14], [y1, y1], color=color, lw=0.7, alpha=0.8)
    ax.plot([x_ref, x_dim + sgn * 0.14], [y2, y2], color=color, lw=0.7, alpha=0.8)
    ax.annotate(
        "", xy=(x_dim, y2), xytext=(x_dim, y1),
        arrowprops={"arrowstyle": "<->,head_width=0.18,head_length=0.28", "color": color, "lw": 0.9},
        zorder=8,
    )
    ax.text(
        x_dim, (y1 + y2) / 2.0, f" {label} ",
        ha="center", va="center", rotation=90, fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.10", "facecolor": "#FFFFFF", "edgecolor": "none"},
        zorder=9,
    )


def _cad_anchor(ax, x: float, y: float, tag: str, dx: float = 0.14, dy: float = -0.14, color: str = "#B83A2D", fs: float = 8.0) -> None:
    """Draw engineering crosshair datum node `⊕` with coordinate label."""
    from matplotlib.patches import Circle
    r = 0.085
    ax.add_patch(Circle((x, y), r, facecolor="#FFFFFF", edgecolor=color, lw=1.1, zorder=10))
    ax.plot([x - r * 1.45, x + r * 1.45], [y, y], color=color, lw=0.9, zorder=11)
    ax.plot([x, x], [y - r * 1.45, y + r * 1.45], color=color, lw=0.9, zorder=11)
    ha = "left" if dx >= 0 else "right"
    va = "bottom" if dy >= 0 else "top"
    ax.text(
        x + dx, y + dy, tag, ha=ha, va=va, fontsize=fs, fontweight="bold", color=color,
        bbox={"boxstyle": "square,pad=0.10", "facecolor": "#FFFFFF", "edgecolor": color, "lw": 0.5, "alpha": 0.94},
        zorder=12,
    )


def _render_engineering_page_cad(g: EditorialGrid, out_path: Path) -> Path:
    """
    Sheet A: True ISO 128 Engineering Drafting Blueprint of the 16:9 Master Page
    with exterior dimension chains, `⊕ P0..P7` coordinate anchors, DETAIL A (2:1)
    zoomed Side-Rail Heading/Subheading/Body anatomy, DETAIL B Chart Font Scale,
    and ISO Engineering Title Block.
    """
    plt = _setup_cad_matplotlib()
    from matplotlib.patches import Rectangle, FancyBboxPatch

    fig = plt.figure(figsize=(15.5, 10.6), dpi=180)
    # Outer drawing border frame
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg_ax.set_xlim(0, 100)
    bg_ax.set_ylim(0, 100)
    bg_ax.axis("off")
    bg_ax.add_patch(Rectangle((1.0, 1.0), 98.0, 98.0, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.8))
    bg_ax.add_patch(Rectangle((1.4, 1.4), 97.2, 97.2, facecolor="none", edgecolor="#162B49", lw=0.6))
    bg_ax.text(
        2.4, 96.4,
        "ENGINEERING BLUEPRINT A  |  16:9 SWISS 12×8 CAD DIMENSIONS + SIDE SUBHEADING (DETAIL A 2:1)",
        fontsize=10.5, fontweight="bold", color="#162B49", va="center",
    )
    bg_ax.text(
        97.6, 96.4,
        "DWG AEPPT-CAD-01  |  INCHES / PT  |  TOL ±0.02\"",
        fontsize=8.6, fontweight="bold", color="#B83A2D", ha="right", va="center",
    )

    # --- TOP MAIN VIEW: 16:9 Slide (0..13.333 in x 0..7.5 in, y inverted so top=0) ---
    ax = fig.add_axes([0.04, 0.365, 0.92, 0.565])
    ax.set_xlim(-1.45, 14.75)
    ax.set_ylim(8.45, -1.30)  # Inverted Y: 0.0 at top, 7.5 at bottom!
    ax.set_aspect("equal")
    ax.axis("off")

    sw, sh = g.spec.slide_width, g.spec.slide_height
    cg, rg = g.spec.col_gutter, g.spec.row_gutter
    c1, c8_in, c9, c12_r = g.col_left(1), g.col_right(8) - cg, g.col_left(9), g.col_right(12)
    r1_t, r1_b, r2_m = g.row_top(1), g.row_bottom(1), g.row_mid(2)
    r4_m, r6_m, r8_b = g.row_mid(4), g.row_mid(6), g.row_bottom(8)
    ft_t = g.spec.footer_top

    # Slide paper outline
    ax.add_patch(Rectangle((0, 0), sw, sh, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.6, zorder=1))

    # 12x8 cyan construction grid
    for c in range(1, 13):
        x0, x1 = g.col_left(c), g.col_right(c)
        ax.add_patch(Rectangle((x0, g.spec.content_top), x1 - x0, g.spec.content_bottom - g.spec.content_top, facecolor="#F3F8FC", edgecolor="none", zorder=0))
        ax.plot([x0, x0], [0.42, 6.94], color="#A9C8E0", lw=0.55, ls=":", zorder=2)
        ax.plot([x1, x1], [0.42, 6.94], color="#A9C8E0", lw=0.55, ls=":", zorder=2)
        ax.text((x0 + x1) / 2.0, 0.56, f"C{c}", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#2D6A96", zorder=4)

    for r in range(1, 9):
        y0, y1 = g.row_top(r), g.row_bottom(r)
        ax.plot([0.30, sw - 0.30], [y0, y0], color="#DFB8C0", lw=0.5, ls=":", zorder=2)
        ax.plot([0.30, sw - 0.30], [y1, y1], color="#DFB8C0", lw=0.5, ls=":", zorder=2)
        ax.text(0.28, (y0 + y1) / 2.0, f"R{r}", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#9E3B4F", zorder=4)

    # Half-row crimson dashed construction datums (labeled cleanly in right outer margin outside C12)
    for r_i, ym in ((2, r2_m), (4, r4_m), (6, r6_m)):
        ax.plot([0.42, sw + 0.04], [ym, ym], color="#B83A2D" if r_i == 2 else "#C97E88", lw=1.15 if r_i == 2 else 0.75, ls="--", zorder=3)
        ax.text(c12_r + 0.07, ym - 0.08, f"R{r_i}.5", ha="left", va="bottom", fontsize=7.0, fontweight="bold", color="#B83A2D" if r_i == 2 else "#9E4B5A", zorder=5)

    # Title Zone (R1 centered)
    ax.add_patch(Rectangle((c1, r1_t), c12_r - c1, r1_b - r1_t, facecolor="#E8EEF7", edgecolor="#162B49", lw=1.4, zorder=4))
    ax.text((c1 + c12_r) / 2.0, (r1_t + r1_b) / 2.0, "SLIDE MAIN TITLE  |  C1..C12 × R1 Vertically Centered  |  26.5-29pt Serif Bold (1 Line, Zero Slide Subtitle)", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#162B49", zorder=5)

    # Main Exhibit Zone (C1..C8 - 1g x R2.5..R8)
    ax.add_patch(Rectangle((c1, r2_m), c8_in - c1, r8_b - r2_m, facecolor="#FBECEA", edgecolor="#B83A2D", lw=1.5, zorder=4))
    ax.plot([c1, c8_in], [r2_m, r8_b], color="#E2B2AA", lw=0.7, ls="--", zorder=4)
    ax.plot([c1, c8_in], [r8_b, r2_m], color="#E2B2AA", lw=0.7, ls="--", zorder=4)
    ax.text(
        (c1 + c8_in) / 2.0, (r2_m + r8_b) / 2.0,
        "MAIN EXHIBIT / CHART / CLD / BOOKTABS TABLE\nWidth = 7.73\" (C1..C8 - 1g)  ×  Height = 4.92\" (R2.5..R8)\nInternal Fonts: Title 14.5pt | Axis & Node 12.5pt | Tick 11.5pt\n(Full C1..C12 = 12.00\" when no side rail)",
        ha="center", va="center", fontsize=8.2, fontweight="bold", color="#8F261D", linespacing=1.45,
        bbox={"boxstyle": "square,pad=0.30", "facecolor": "#FBECEA", "edgecolor": "none", "alpha": 0.92},
        zorder=6,
    )

    # 2g Double-Gutter Channel (0.40")
    ax.add_patch(Rectangle((c8_in, r2_m), c9 - c8_in, r8_b - r2_m, facecolor="#FFF6DF", edgecolor="#C48618", lw=1.0, zorder=4))
    ax.text((c8_in + c9) / 2.0, (r2_m + r8_b) / 2.0, "2g\n0.40\"", ha="center", va="center", fontsize=6.8, fontweight="bold", color="#8C580A", zorder=5)

    # 3 Equal Side-Rail Blocks (C9..C12 x R2.5 / R4.5 / R6.5)
    b_h = r4_m - r2_m - rg
    blk_specs = [
        (r2_m, "Side Block 1 (DETAIL A 2:1)", "18pt Hdr / 12.5pt Sub / 15pt Body"),
        (r4_m, "Side Block 2 / Bullets (R4.5)", "0.5pt whisper rule at y = 3.37\""),
        (r6_m, "Side Block 3 / Bullets (R6.5)", "0.5pt whisper rule | Zero orphans"),
    ]
    for idx_b, (by0, b_lbl, b_sub) in enumerate(blk_specs):
        ax.add_patch(Rectangle((c9, by0), c12_r - c9, b_h, facecolor="#E8F3F4", edgecolor="#205C6C", lw=1.3, zorder=4))
        if idx_b > 0:
            hy = by0 - rg * 0.5
            ax.plot([c9, c12_r], [hy, hy], color="#7A8694", lw=0.9, zorder=5)
        ax.text((c9 + c12_r) / 2.0, by0 + b_h * 0.40, b_lbl, ha="center", va="center", fontsize=7.8, fontweight="bold", color="#164856", zorder=5)
        ax.text((c9 + c12_r) / 2.0, by0 + b_h * 0.68, b_sub, ha="center", va="center", fontsize=6.9, color="#205C6C", zorder=5)

    # Dashed red Zoom Callout Box around Side Block 1 -> DETAIL A
    ax.add_patch(Rectangle((c9 - 0.08, r2_m - 0.08), (c12_r - c9) + 0.16, b_h + 0.16, facecolor="none", edgecolor="#B83A2D", lw=1.4, ls="--", zorder=8))
    ax.text(c12_r, r2_m - 0.14, "DETAIL A (2:1)", ha="right", va="bottom", fontsize=7.4, fontweight="bold", color="#B83A2D", zorder=9)

    # Footer Source + Page Number
    ax.add_patch(Rectangle((c1, ft_t), g.col_right(10) - c1, g.spec.footer_height, facecolor="#F0F1F4", edgecolor="#5A6068", lw=0.9, zorder=4))
    ax.text(c1 + 0.12, ft_t + g.spec.footer_height / 2.0, "Source: Bold prefix (10.5pt) + Regular citation/note (C1..C10, y=7.03\")", ha="left", va="center", fontsize=8.0, fontweight="bold", color="#2B323C", zorder=5)
    ax.add_patch(Rectangle((g.col_left(11), ft_t), c12_r - g.col_left(11), g.spec.footer_height, facecolor="#F0F1F4", edgecolor="#5A6068", lw=0.9, zorder=4))
    ax.text(c12_r - 0.10, ft_t + g.spec.footer_height / 2.0, "01 (11pt)", ha="right", va="center", fontsize=8.0, fontweight="bold", color="#162B49", zorder=5)

    # Exterior ISO Dimension Chains (Top Horizontal + Bottom Total + Left & Right Vertical)
    _cad_dim_h(ax, 0.0, c1, -0.42, 0.0, "0.67\"", fs=7.6)
    _cad_dim_h(ax, c1, c8_in, -0.42, r2_m, "7.73\" (C1..C8 - 1g)", fs=8.2)
    ax.plot([c8_in, c8_in], [r2_m, -0.56], color="#8C580A", lw=0.7, alpha=0.8)
    ax.plot([c9, c9], [r2_m, -0.56], color="#8C580A", lw=0.7, alpha=0.8)
    ax.annotate("", xy=(c9, -0.42), xytext=(c8_in, -0.42), arrowprops={"arrowstyle": "<->,head_width=0.14,head_length=0.18", "color": "#8C580A", "lw": 0.9}, zorder=8)
    ax.text((c8_in + c9) / 2.0, -0.66, "0.40\"", ha="center", va="center", fontsize=7.4, fontweight="bold", color="#8C580A", zorder=9)
    _cad_dim_h(ax, c9, c12_r, -0.42, r2_m, "3.87\" (C9..C12)", fs=8.2)
    _cad_dim_h(ax, c12_r, sw, -0.42, 0.0, "0.67\"", fs=7.6)
    _cad_dim_h(ax, 0.0, sw, -1.04, 0.0, "TOTAL 16:9 CANVAS WIDTH = 13.333\" (960 pt)  |  PRINTABLE = 12.000\"", color="#162B49", fs=8.5)

    _cad_dim_v(ax, 0.0, r1_t, -0.45, 0.0, "0.83\"", fs=7.5)
    _cad_dim_v(ax, r1_t, r1_b, -0.45, c1, "0.62\"", fs=7.5)
    _cad_dim_v(ax, r2_m, r8_b, -0.45, c1, "4.92\" (R2.5..R8)", fs=8.3)
    _cad_dim_v(ax, 0.0, sh, -1.05, 0.0, "CANVAS H = 7.500\" (540 pt)", color="#162B49", fs=8.4)

    _cad_dim_v(ax, r2_m, r2_m + b_h, sw + 0.45, c12_r, "1.39\"", fs=7.6)
    _cad_dim_v(ax, r4_m, r4_m + b_h, sw + 0.45, c12_r, "1.39\"", fs=7.6)
    _cad_dim_v(ax, r6_m, r6_m + b_h, sw + 0.45, c12_r, "1.39\"", fs=7.6)
    _cad_dim_v(ax, 0.0, r2_m, sw + 1.02, sw, "R2.5 = 1.91\"", color="#B83A2D", fs=8.0)

    # Coordinate Anchor Crosshairs `⊕ P0..P5`
    _cad_anchor(ax, c1, r1_t, "P0 (0.67, 0.83)", dx=0.14, dy=-0.16, fs=7.2)
    _cad_anchor(ax, c1, r2_m, "P1 (0.67, 1.91)", dx=0.14, dy=0.14, fs=7.2)
    _cad_anchor(ax, c8_in, r2_m, "P2 (8.40, 1.91)", dx=-0.16, dy=0.14, fs=7.2)
    _cad_anchor(ax, c9, r2_m, "P3 (8.80, 1.91)", dx=0.14, dy=0.14, fs=7.2)
    _cad_anchor(ax, c1, ft_t, "P4 (0.67, 7.03)", dx=0.14, dy=-0.24, fs=7.2)

    # Subtle Cyan Euclidean Golden Construction Overlay directly on the 16:9 Page!
    import math as _math
    from matplotlib.patches import Arc as _Arc
    gc = g.golden_construction()
    eyes = g.harmonic_eye_points()
    ax_p, ay_p = gc["A"]
    bx_p, by_p = gc["B"]
    kx_p, ky_p = gc["K"]
    gx_p, gy_p = gc["G_phi"]
    ax.plot([ax_p, bx_p], [ay_p, by_p], color="#2A84B5", lw=0.85, ls="-.", alpha=0.55, zorder=5)
    ang_b_k = _math.degrees(_math.atan2(ky_p - by_p, kx_p - bx_p))
    ax.add_patch(_Arc((bx_p, by_p), 2 * gc["R1"], 2 * gc["R1"], angle=0, theta1=90.0, theta2=ang_b_k, edgecolor="#2A84B5", lw=1.0, ls="--", alpha=0.65, zorder=5))
    ang_a_k = _math.degrees(_math.atan2(ky_p - ay_p, kx_p - ax_p))
    ax.add_patch(_Arc((ax_p, ay_p), 2 * gc["R2"], 2 * gc["R2"], angle=0, theta1=ang_a_k, theta2=0.0, edgecolor="#2A84B5", lw=1.1, ls="--", alpha=0.72, zorder=5))
    ax.scatter([kx_p, gx_p, eyes["NE"][0]], [ky_p, gy_p, eyes["NE"][1]], s=24, color="#2A84B5", zorder=9)
    ax.text(kx_p - 0.14, ky_p - 0.14, "K (C1∩AB)", ha="right", va="bottom", fontsize=6.8, fontweight="bold", color="#2A84B5", zorder=10)
    ax.text(gx_p, gy_p - 0.12, f"G_φ ({gx_p:.2f}\")", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#2A84B5",
            bbox={"boxstyle": "square,pad=0.06", "facecolor": "#FFFFFF", "edgecolor": "#2A84B5", "lw": 0.4, "alpha": 0.9}, zorder=10)
    ax.text(eyes["NE"][0] + 0.10, eyes["NE"][1] + 0.16, "E2", ha="left", va="top", fontsize=6.9, fontweight="bold", color="#2A84B5", zorder=10)

    # --- BOTTOM LEFT: DETAIL A (SCALE 2:1) — SIDE-RAIL HEADING + SUBHEADING + BODY ANATOMY ---
    ax_a = fig.add_axes([0.032, 0.032, 0.405, 0.305])
    ax_a.set_xlim(0, 10)
    ax_a.set_ylim(0, 6.4)
    ax_a.axis("off")
    ax_a.add_patch(Rectangle((0, 0), 10, 6.4, facecolor="#FAFBFD", edgecolor="#162B49", lw=1.2))
    ax_a.add_patch(Rectangle((0, 5.55), 10, 0.85, facecolor="#162B49", edgecolor="none"))
    ax_a.text(0.25, 5.97, "DETAIL A (SCALE 2:1) — 侧栏标题 + 侧边副标题 + 正文精确字号与行距规范", fontsize=9.4, fontweight="bold", color="#FFFFFF", va="center")

    # Draw zoomed open-typography side block inside DETAIL A
    bx0, bx1 = 0.45, 5.65
    # Top datum line (R2.5)
    ax_a.plot([0.2, 6.0], [5.10, 5.10], color="#B83A2D", lw=1.0, ls="--")
    ax_a.text(0.22, 5.20, "R2.5 Start (y = 1.91\")", fontsize=7.6, fontweight="bold", color="#B83A2D")

    # 1. Side Heading (18pt)
    ax_a.add_patch(Rectangle((bx0, 4.35), bx1 - bx0, 0.72, facecolor="#E8EEF7", edgecolor="#162B49", lw=0.7, ls=":"))
    ax_a.text(bx0 + 0.12, 4.71, "Manage Boarding Interface", fontsize=13.2, fontweight="bold", color="#162B49", va="center")
    ax_a.annotate("Side Heading  18.0 pt\nSerif Bold · Primary · LH 1.06", xy=(bx1, 4.71), xytext=(6.25, 4.75),
                  arrowprops={"arrowstyle": "->", "color": "#162B49", "lw": 0.9}, fontsize=8.0, fontweight="bold", color="#162B49", va="center")

    # 2. Side Subheading (12.5pt)
    ax_a.add_patch(Rectangle((bx0, 3.68), bx1 - bx0, 0.56, facecolor="#FBECEA", edgecolor="#B83A2D", lw=0.7, ls=":"))
    ax_a.text(bx0 + 0.12, 3.96, "ACTS AT PLATFORM  |  站台登乘接口", fontsize=9.6, fontweight="bold", color="#B83A2D", va="center")
    ax_a.annotate("Side Subheading  12.5 pt (NEW)\nSans Bold · Accent · +60 Track\n(>=12.5pt 投影清晰底线)", xy=(bx1, 3.96), xytext=(6.25, 3.85),
                  arrowprops={"arrowstyle": "->", "color": "#B83A2D", "lw": 1.0}, fontsize=8.0, fontweight="bold", color="#B83A2D", va="center")

    # 3. Side Body (15.0pt / Beamer 15.5pt)
    ax_a.add_patch(Rectangle((bx0, 1.95), bx1 - bx0, 1.56, facecolor="#E8F3F4", edgecolor="#205C6C", lw=0.7, ls=":"))
    ax_a.text(bx0 + 0.12, 3.12, "Train-load indicators and batch release", fontsize=10.2, color="#1F242B", va="center")
    ax_a.text(bx0 + 0.12, 2.55, "shorten dwell time for peak crowds.", fontsize=10.2, color="#1F242B", va="center")
    ax_a.annotate("Side Body  15.0 pt (Beamer 15.5pt)\nSans Regular · Ink · LH 1.16\n(零卡片框 · 零尾行单孤词)", xy=(bx1, 2.75), xytext=(6.25, 2.55),
                  arrowprops={"arrowstyle": "->", "color": "#205C6C", "lw": 0.9}, fontsize=8.0, fontweight="bold", color="#205C6C", va="center")

    # 4. Whisper inter-block divider (0.5pt at R4.5 - 0.5*rg)
    ax_a.plot([bx0, bx1], [1.45, 1.45], color="#7A8694", lw=1.1)
    ax_a.annotate("0.5 pt Whisper Divider\nat R4.5 - 0.5*rg (y = 3.37\")", xy=(bx1, 1.45), xytext=(6.25, 1.45),
                  arrowprops={"arrowstyle": "->", "color": "#5A6068", "lw": 0.8}, fontsize=7.8, fontweight="bold", color="#5A6068", va="center")

    ax_a.text(0.45, 0.55, "注：顶标题区严禁副标题（R05-CONTENT-SUBTITLE）；侧栏模块允许用\n`side_blocks.subhead` 或 `right_subtitle` 放 12.5 pt 强调色侧边副标题！", fontsize=8.2, color="#333B46", va="center", linespacing=1.3)

    # --- BOTTOM CENTER: DETAIL B — CHART & DIAGRAM INTERNAL FONT SCALE ---
    ax_b = fig.add_axes([0.452, 0.032, 0.285, 0.305])
    ax_b.set_xlim(0, 10)
    ax_b.set_ylim(0, 6.4)
    ax_b.axis("off")
    ax_b.add_patch(Rectangle((0, 0), 10, 6.4, facecolor="#FAFBFD", edgecolor="#162B49", lw=1.2))
    ax_b.add_patch(Rectangle((0, 5.55), 10, 0.85, facecolor="#205C6C", edgecolor="none"))
    ax_b.text(0.25, 5.97, "DETAIL B — 图表与流程图内部投影字号规范", fontsize=9.4, fontweight="bold", color="#FFFFFF", va="center")

    rows_b = [
        ("Chart Panel Title (图表主标题)", "14.5 pt", "Bold Primary", "#162B49", 4.92),
        ("Axis Label / Diagram Node (轴题/节点)", "12.5 pt", "Bold/Reg Ink", "#162B49", 4.02),
        ("Tick / Direct Value / Legend (刻度/数标)", "11.5 pt", "Bold Accent/Ink", "#B83A2D", 3.12),
        ("Sub-Node Unit / Cell Note (副单位/注释)", "10.8 pt", "Muted (>=10.4)", "#5A6068", 2.22),
        ("Figure Export Resolution (输出清晰度)", "300 DPI", "Audited >=110", "#205C6C", 1.32),
    ]
    for lbl, sz, sty, col, yy in rows_b:
        ax_b.plot([0.3, 9.7], [yy - 0.38, yy - 0.38], color="#E1E6EC", lw=0.6)
        ax_b.text(0.35, yy + 0.06, lbl, fontsize=8.2, fontweight="bold", color="#1F242B", va="center")
        ax_b.text(9.65, yy + 0.06, sz, fontsize=10.0, fontweight="bold", color=col, ha="right", va="center")
        ax_b.text(0.35, yy - 0.20, sty, fontsize=7.4, color="#5A6068", va="center")
    ax_b.text(0.35, 0.44, "按实际英寸 1:1 渲染（figsize=7.73×4.92\"），\n杜绝印刷级 7.5–9.0pt 微小图字！", fontsize=8.0, color="#205C6C", va="center", linespacing=1.3)

    # --- BOTTOM RIGHT: ISO ENGINEERING DRAWING TITLE BLOCK ---
    ax_t = fig.add_axes([0.752, 0.032, 0.216, 0.305])
    ax_t.set_xlim(0, 10)
    ax_t.set_ylim(0, 6.4)
    ax_t.axis("off")
    ax_t.add_patch(Rectangle((0, 0), 10, 6.4, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.4))
    ax_t.add_patch(Rectangle((0, 5.15), 10, 1.25, facecolor="#162B49", edgecolor="none"))
    ax_t.text(5.0, 5.95, "academic-editorial-ppt", fontsize=11.0, fontweight="bold", color="#FFFFFF", ha="center", va="center")
    ax_t.text(5.0, 5.45, "SWISS 12×8 + ISO DRAFTING SPEC", fontsize=8.0, color="#D8E4F2", ha="center", va="center")

    tb_rows = [
        ("DWG NO.", "AEPPT-CAD-01 (v2.12.0)"),
        ("CANVAS", "13.333 × 7.500 in (16:9)"),
        ("PAPER", "#FFFFFF Pure White Default"),
        ("GRID", "12 Col (0.817\") × 8 Row (0.619\")"),
        ("GUTTERS", "1g = 0.20\" | 2g = 0.40\" | rg = 0.15\""),
        ("RAILS", "R2.5 = 1.91\" | R4.5 = 3.45\" | R6.5 = 4.99\""),
        ("CHROME", "Bold Source: (C1-10) + Page # ONLY"),
        ("BANS", "0 Header/Sub/Line/Shadow/Card"),
    ]
    for i_t, (k, v) in enumerate(tb_rows):
        yy = 4.78 - i_t * 0.62
        ax_t.plot([0, 10], [yy - 0.30, yy - 0.30], color="#CBD5E1", lw=0.6)
        ax_t.plot([3.1, 3.1], [yy - 0.30, yy + 0.32], color="#CBD5E1", lw=0.6)
        ax_t.text(0.25, yy, k, fontsize=7.6, fontweight="bold", color="#162B49", va="center")
        ax_t.text(3.35, yy, v, fontsize=7.5, color="#2B323C", va="center")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor="#FFFFFF")
    plt.close(fig)
    return out_path


def _render_engineering_chart_constructions(out_path: Path) -> Path:
    """
    Sheet B: 6-Panel Compass-and-Straightedge Geometric Construction Sheet
    ("网格法工程制图：先画辅助圆/正交网 -> 找交点/切点 -> 描深实线 -> 标注字号净空")
    for the 6 canonical diagram & chart constructions in chart_factory.py.
    """
    import math
    import numpy as np
    from matplotlib.patches import Circle, Arc, Rectangle, Polygon, Wedge

    plt = _setup_cad_matplotlib()
    fig = plt.figure(figsize=(16.5, 11.2), dpi=180)
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg.set_xlim(0, 100)
    bg.set_ylim(0, 100)
    bg.axis("off")
    bg.add_patch(Rectangle((0.8, 0.8), 98.4, 98.4, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.8))
    bg.add_patch(Rectangle((1.2, 1.2), 97.6, 97.6, facecolor="none", edgecolor="#162B49", lw=0.55))
    bg.text(
        2.0, 96.8,
        "ENGINEERING BLUEPRINT B  |  GEOMETRIC CONSTRUCTIONS (先画圆/定轴网 -> 找交点/切点 -> 描轮廓)",
        fontsize=10.6, fontweight="bold", color="#162B49", va="center",
    )
    bg.text(
        98.0, 96.8,
        "AEPPT-CAD-02  |  CYAN=Construction  |  RED=Anchors  |  NAVY=Final Object",
        fontsize=8.3, fontweight="bold", color="#2D7EA8", ha="right", va="center",
    )

    CYAN = "#2A84B5"
    RED = "#B83A2D"
    NAVY = "#162B49"
    GOLD = "#9A620E"

    def make_panel(idx: int, title_txt: str, steps_txt: str):
        r, c = divmod(idx, 3)
        x0 = 0.024 + c * 0.322
        y0 = 0.505 if r == 0 else 0.032
        w, h = 0.308, 0.435
        frame = fig.add_axes([x0, y0, w, h])
        frame.set_xlim(0, 10)
        frame.set_ylim(0, 10)
        frame.axis("off")
        frame.add_patch(Rectangle((0, 0), 10, 10, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.1))
        frame.add_patch(Rectangle((0, 9.05), 10, 0.95, facecolor="#162B49", edgecolor="none"))
        frame.text(0.25, 9.52, title_txt, fontsize=9.2, fontweight="bold", color="#FFFFFF", va="center")
        frame.add_patch(Rectangle((0, 0), 10, 1.35, facecolor="#F5F8FB", edgecolor="none"))
        frame.plot([0, 10], [1.35, 1.35], color="#CBD5E1", lw=0.7)
        frame.text(0.25, 0.68, steps_txt, fontsize=7.6, color="#1F242B", va="center", linespacing=1.35)
        ax = fig.add_axes([x0 + 0.012, y0 + 0.068, w - 0.024, h - 0.118])
        ax.set_facecolor("#FFFFFF")
        return ax

    # ------------------------------------------------------------------
    # PANEL 1: venn_three_way — 先画定位辅助圆 -> 120° 找三圆心 -> 描三主圆
    # ------------------------------------------------------------------
    ax1 = make_panel(
        0,
        "01  venn_three_way — 先画辅助圆再找三圆心",
        "① 定中心 ⊕O(0.50,0.50)  ② 画虚线定位圆 C_p (r_p=0.165)\n③ 沿 90°/210°/330° 射线找交点 P1,P2,P3  ④ 以 R=0.285 画三主圆并求交心",
    )
    ax1.set_xlim(0.0, 1.0)
    ax1.set_ylim(0.0, 1.0)
    ax1.set_aspect("equal")
    ax1.axis("off")
    # Subtle construction grid
    for v in np.linspace(0.1, 0.9, 9):
        ax1.plot([v, v], [0.02, 0.98], color="#EBF2F7", lw=0.5, zorder=0)
        ax1.plot([0.02, 0.98], [v, v], color="#EBF2F7", lw=0.5, zorder=0)
    ox, oy, rp, R = 0.50, 0.48, 0.165, 0.285
    # Step 1 & 2: Pitch construction circle + axes
    ax1.plot([0.06, 0.94], [oy, oy], color=CYAN, lw=0.75, ls="-.", alpha=0.7)
    ax1.plot([ox, ox], [0.04, 0.96], color=CYAN, lw=0.75, ls="-.", alpha=0.7)
    ax1.add_patch(Circle((ox, oy), rp, facecolor="none", edgecolor=CYAN, lw=1.3, ls="--", zorder=3))
    ax1.annotate("② C_p (r_p=0.165)", xy=(ox - rp * 0.72, oy + rp * 0.68), xytext=(0.04, 0.88),
                 arrowprops={"arrowstyle": "->", "color": CYAN, "lw": 0.9}, fontsize=7.4, fontweight="bold", color=CYAN, zorder=9)
    # Angle arc 120 deg
    ax1.add_patch(Arc((ox, oy), rp * 1.1, rp * 1.1, angle=0, theta1=90, theta2=210, color=GOLD, lw=1.1))
    ax1.text(ox - 0.11, oy + 0.08, "120°", fontsize=7.6, fontweight="bold", color=GOLD)

    angles = [90, 210, 330]
    pts = []
    for k, deg in enumerate(angles, 1):
        rad = math.radians(deg)
        px_i, py_i = ox + rp * math.cos(rad), oy + rp * math.sin(rad)
        pts.append((px_i, py_i))
        # Construction ray from O through P_k
        ax1.plot([ox, ox + 0.42 * math.cos(rad)], [oy, oy + 0.42 * math.sin(rad)], color=CYAN, lw=0.9, ls="--", zorder=2)
        # Final Venn circle
        ax1.add_patch(Circle((px_i, py_i), R, facecolor="#E8EEF7" if k > 1 else "#FBECEA", edgecolor=RED if k == 1 else NAVY, lw=1.5, alpha=0.45, zorder=4))
        ax1.add_patch(Circle((px_i, py_i), R, facecolor="none", edgecolor=RED if k == 1 else NAVY, lw=1.5, zorder=5))
        # Anchor point P_k
        ax1.scatter([px_i], [py_i], s=32, color=RED, zorder=7)
        if k == 1:
            ax1.text(px_i - 0.03, py_i + 0.055, "③ P1 (90°)", ha="right", fontsize=7.4, fontweight="bold", color=RED, zorder=8)
        elif k == 2:
            ax1.text(px_i - 0.05, py_i - 0.02, "③ P2 (210°)", ha="right", va="top", fontsize=7.4, fontweight="bold", color=RED, zorder=8)
        else:
            ax1.text(px_i + 0.05, py_i - 0.02, "③ P3 (330°)", ha="left", va="top", fontsize=7.4, fontweight="bold", color=RED, zorder=8)
    # Radius callout R = 0.285 on circle 1
    p1x, p1y = pts[0]
    rx_end, ry_end = p1x + R * math.cos(math.radians(32)), p1y + R * math.sin(math.radians(32))
    ax1.annotate("", xy=(rx_end, ry_end), xytext=(p1x, p1y), arrowprops={"arrowstyle": "->", "color": GOLD, "lw": 1.1}, zorder=8)
    ax1.text(rx_end + 0.02, ry_end + 0.02, "④ R=0.285", fontsize=7.5, fontweight="bold", color=GOLD, zorder=9)
    # Pairwise centroids M12, M23, M31 + Master Center O
    ax1.scatter([ox], [oy], s=42, marker="+", color=NAVY, lw=1.6, zorder=9)
    ax1.text(ox, oy - 0.06, "① O", ha="center", fontsize=7.5, fontweight="bold", color=NAVY, zorder=9)
    for (i, j, mlbl, dy_m) in ((0, 1, "M12", 0.02), (1, 2, "M23", -0.055), (0, 2, "M13", 0.02)):
        mx = (pts[i][0] + pts[j][0]) / 2.0
        my = (pts[i][1] + pts[j][1]) / 2.0
        ax1.scatter([mx], [my], s=18, color=GOLD, zorder=8)
        ax1.text(mx, my + dy_m, mlbl, fontsize=6.8, fontweight="bold", color=GOLD, ha="center", zorder=9)

    # ------------------------------------------------------------------
    # PANEL 2: causal_loop_diagram — M×N 正交网 + N/S/E/W 端口 + 对角找回路圆心
    # ------------------------------------------------------------------
    ax2 = make_panel(
        1,
        "02  causal_loop_diagram — 正交网 + 端口切点 + 回路圆心",
        "① 划 M×N 整数正交中心网  ② 节点按中心锁格并定 N/S/E/W 端口\n③ 0°/90° 箭线留净空 Δ 与侧偏符号  ④ 连对角辅助线找回路重心 ⊕L 画正圆",
    )
    ax2.set_xlim(0, 10)
    ax2.set_ylim(0, 7.6)
    ax2.axis("off")
    xs_g, ys_g = [2.85, 7.55], [5.75, 1.85]
    bw, bh = 2.85, 1.45
    for xg in xs_g:
        ax2.plot([xg, xg], [0.4, 7.15], color=CYAN, lw=0.85, ls="-.", zorder=1)
    for yg in ys_g:
        ax2.plot([0.95, 9.65], [yg, yg], color=CYAN, lw=0.85, ls="-.", zorder=1)
    ax2.text(xs_g[0], 7.22, "① col=0", ha="center", fontsize=7.5, fontweight="bold", color=CYAN)
    ax2.text(xs_g[1], 7.22, "col=1", ha="center", fontsize=7.5, fontweight="bold", color=CYAN)
    ax2.text(0.12, ys_g[0], "row=0", ha="left", va="center", fontsize=7.3, fontweight="bold", color=CYAN)
    ax2.text(0.12, ys_g[1], "row=1", ha="left", va="center", fontsize=7.3, fontweight="bold", color=CYAN)

    # Diagonal construction X to locate exact loop centroid L
    ax2.plot([xs_g[0], xs_g[1]], [ys_g[0], ys_g[1]], color=CYAN, lw=0.9, ls="--", zorder=1)
    ax2.plot([xs_g[0], xs_g[1]], [ys_g[1], ys_g[0]], color=CYAN, lw=0.9, ls="--", zorder=1)
    lx_c, ly_c = (xs_g[0] + xs_g[1]) / 2.0, (ys_g[0] + ys_g[1]) / 2.0
    ax2.add_patch(Circle((lx_c, ly_c), 0.68, facecolor=NAVY, edgecolor=NAVY, lw=1.4, zorder=5))
    ax2.text(lx_c, ly_c, "B1", ha="center", va="center", fontsize=10.2, fontweight="bold", color="#FFFFFF", zorder=6)
    ax2.text(lx_c, ly_c - 1.02, "④ L + Exact Circle", ha="center", fontsize=7.3, fontweight="bold", color=RED,
             bbox={"boxstyle": "square,pad=0.08", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9}, zorder=7)

    # 4 wireframe nodes + red N/S/E/W port dots
    node_lbls = {(0, 0): "Node A (12.5pt)", (1, 0): "Node B (Focal)", (0, 1): "Node D", (1, 1): "Node C"}
    for ci, xg in enumerate(xs_g):
        for ri, yg in enumerate(ys_g):
            ec = RED if (ci == 1 and ri == 0) else NAVY
            ax2.add_patch(Rectangle((xg - bw / 2, yg - bh / 2), bw, bh, facecolor="#FFFFFF", edgecolor=ec, lw=1.35, zorder=3))
            ax2.text(xg, yg, node_lbls[(ci, ri)], ha="center", va="center", fontsize=7.8, fontweight="bold", color=ec, zorder=4)
            for px_p, py_p in ((xg, yg + bh / 2), (xg, yg - bh / 2), (xg - bw / 2, yg), (xg + bw / 2, yg)):
                ax2.scatter([px_p], [py_p], s=14, color=RED, zorder=6)
    ax2.annotate("② Port E", xy=(xs_g[0] + bw / 2, ys_g[0]), xytext=(lx_c - 0.15, ys_g[0] - 0.95),
                 arrowprops={"arrowstyle": "->", "color": RED, "lw": 0.85}, ha="center", fontsize=7.0, fontweight="bold", color=RED, zorder=8)

    # Orthogonal 0°/90° arrows + side-offset polarity signs (ASCII '-' zero tofu!)
    ax2.annotate("", xy=(xs_g[1] - bw / 2 - 0.12, ys_g[0]), xytext=(xs_g[0] + bw / 2 + 0.12, ys_g[0]),
                 arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 1.4}, zorder=5)
    ax2.text(lx_c, ys_g[0] + 0.34, "+  (0° Ray)", ha="center", fontsize=7.8, fontweight="bold", color=NAVY)
    ax2.annotate("", xy=(xs_g[1], ys_g[1] + bh / 2 + 0.12), xytext=(xs_g[1], ys_g[0] - bh / 2 - 0.12),
                 arrowprops={"arrowstyle": "-|>", "color": RED, "lw": 1.4}, zorder=5)
    ax2.text(xs_g[1] + 0.32, ly_c, "- (Side Offset)", ha="left", va="center", fontsize=7.5, fontweight="bold", color=RED)
    ax2.annotate("", xy=(xs_g[0] + bw / 2 + 0.12, ys_g[1]), xytext=(xs_g[1] - bw / 2 - 0.12, ys_g[1]),
                 arrowprops={"arrowstyle": "-|>", "color": NAVY, "lw": 1.4}, zorder=5)
    ax2.text(lx_c, ys_g[1] - 0.36, "+  (0° Ray)", ha="center", fontsize=7.8, fontweight="bold", color=NAVY)
    ax2.annotate("", xy=(xs_g[0], ys_g[0] - bh / 2 - 0.12), xytext=(xs_g[0], ys_g[1] + bh / 2 + 0.12),
                 arrowprops={"arrowstyle": "-|>", "color": RED, "lw": 1.4}, zorder=5)
    ax2.text(xs_g[0] - 0.34, ly_c, "-", ha="right", va="center", fontsize=11.0, fontweight="bold", color=RED)

    # ------------------------------------------------------------------
    # PANEL 3: radar_multi_dim — 极点 O -> 4 层同心辅助圆 -> 72° 放射线 -> 1.15R 标字环
    # ------------------------------------------------------------------
    ax3 = make_panel(
        2,
        "03  radar_multi_dim — 同心辅助圆 + 放射线 + 外环标字",
        "① 定极点 ⊕O  ② 画 25/50/75/100% 四层同心辅助圆与 1.15R 外标字环\n③ 按 θ_k=90°-k*(360°/K) 划放射线定顶点 V_k  ④ 按比例 r_k 连多边形",
    )
    ax3.set_xlim(-1.48, 1.48)
    ax3.set_ylim(-1.35, 1.42)
    ax3.set_aspect("equal")
    ax3.axis("off")
    for rad_c, lbl_c in ((0.25, "25%"), (0.50, "50%"), (0.75, "75%"), (1.00, "100%")):
        ax3.add_patch(Circle((0, 0), rad_c, facecolor="none", edgecolor=CYAN, lw=1.0 if rad_c == 1.0 else 0.75, ls="--", zorder=2))
    # Outer 1.15R label clearance ring
    ax3.add_patch(Circle((0, 0), 1.18, facecolor="none", edgecolor=GOLD, lw=0.85, ls=":", zorder=2))
    ax3.text(0.84, 1.12, "② 1.15R Ring", fontsize=7.2, fontweight="bold", color=GOLD)

    ax3.add_patch(Arc((0, 0), 0.56, 0.56, angle=0, theta1=18, theta2=90, color=GOLD, lw=1.1))
    ax3.text(0.24, 0.25, "72°", fontsize=7.6, fontweight="bold", color=GOLD)

    vals_r = [0.88, 0.80, 0.72, 0.86, 0.76]
    poly_pts = []
    for k in range(5):
        th = math.radians(90 - k * 72)
        ux, uy = math.cos(th), math.sin(th)
        ax3.plot([0, ux], [0, uy], color=CYAN, lw=0.85, ls="--", zorder=2)
        ax3.scatter([ux], [uy], s=22, color=NAVY, zorder=5)
        ax3.text(ux * 1.24, uy * 1.24, f"V{k} (11.5pt)", ha="center", va="center", fontsize=7.4, fontweight="bold", color=NAVY)
        px_r, py_r = ux * vals_r[k], uy * vals_r[k]
        poly_pts.append((px_r, py_r))
        ax3.scatter([px_r], [py_r], s=26, color=RED, zorder=7)
    ax3.add_patch(Polygon(poly_pts, closed=True, facecolor="#FBECEA", edgecolor=RED, lw=1.6, alpha=0.62, zorder=4))
    ax3.add_patch(Polygon(poly_pts, closed=True, facecolor="none", edgecolor=RED, lw=1.6, zorder=6))
    ax3.scatter([0], [0], s=42, marker="+", color=NAVY, lw=1.5, zorder=8)
    ax3.text(0.06, -0.10, "① O", fontsize=7.8, fontweight="bold", color=NAVY, zorder=8)

    # ------------------------------------------------------------------
    # PANEL 4: harvey_ball_matrix — 格心十字交点 + 纵横比补偿圆 + 12点扇区
    # ------------------------------------------------------------------
    ax4 = make_panel(
        3,
        "04  harvey_ball_matrix — 格心交点 + 补偿正圆 + 12点扇区",
        "① 定列中线与行中线交叉求格心 ⊕G_{i,j}  ② 纵横比补偿 rx=r/sx, ry=r/sy\n③ 12点钟 90° 起顺时针扫 θ=90°-360°*s 填扇区 (0/0.25/0.5/0.75/1.0)",
    )
    ax4.set_xlim(0, 10)
    ax4.set_ylim(0, 7.6)
    ax4.axis("off")
    # Mini 2x3 matrix wireframe on left
    ax4.add_patch(Rectangle((0.3, 4.9), 5.3, 1.0, facecolor=NAVY, edgecolor="none"))
    ax4.text(2.95, 5.4, "Option Columns (12.0 pt)", ha="center", va="center", fontsize=8.0, fontweight="bold", color="#FFFFFF")
    col_cs = [1.2, 3.0, 4.8]
    row_cs = [3.7, 1.8]
    for xc in col_cs:
        ax4.plot([xc, xc], [0.7, 5.1], color=CYAN, lw=0.85, ls="-.", zorder=2)
    for yr in row_cs:
        ax4.plot([0.3, 5.6], [yr, yr], color=CYAN, lw=0.85, ls="-.", zorder=2)
    scores_m = [[0.25, 0.75, 1.0], [0.50, 0.75, 0.0]]
    for ri, yr in enumerate(row_cs):
        for ci, xc in enumerate(col_cs):
            sc = scores_m[ri][ci]
            ax4.add_patch(Circle((xc, yr), 0.42, facecolor="#FFFFFF", edgecolor=NAVY, lw=1.3, zorder=4))
            if sc > 0:
                ax4.add_patch(Wedge((xc, yr), 0.42, 90 - 360 * sc, 90, facecolor=NAVY if ri == 0 else "#6B7280", edgecolor="none", zorder=5))
            ax4.scatter([xc], [yr], s=14, marker="+", color=RED, zorder=6)
    ax4.text(2.95, 0.35, "① Column & Row Bisectors → ⊕G_{i,j}", ha="center", fontsize=7.4, fontweight="bold", color=CYAN)

    # Enlarged Geometric Wedge Construction on right (x=7.8, y=3.6)
    zx, zy, zr = 7.75, 3.65, 1.65
    ax4.plot([zx - 2.0, zx + 2.0], [zy, zy], color=CYAN, lw=0.85, ls="-.")
    ax4.plot([zx, zx], [zy - 2.0, zy + 2.0], color=CYAN, lw=0.85, ls="-.")
    ax4.add_patch(Circle((zx, zy), zr, facecolor="#FFFFFF", edgecolor=NAVY, lw=1.6, zorder=4))
    ax4.add_patch(Wedge((zx, zy), zr, 90 - 270, 90, facecolor="#DCE5F2", edgecolor=NAVY, lw=1.1, zorder=5))
    ax4.annotate("", xy=(zx, zy + zr + 0.15), xytext=(zx, zy), arrowprops={"arrowstyle": "->", "color": RED, "lw": 1.2}, zorder=7)
    ax4.text(zx + 0.10, zy + zr + 0.25, "③ Start 90° (12h)", fontsize=7.4, fontweight="bold", color=RED)
    ax4.add_patch(Arc((zx, zy), zr * 1.15, zr * 1.15, angle=0, theta1=-180, theta2=90, color=GOLD, lw=1.3))
    ax4.text(zx + 0.55, zy - 0.55, "s=0.75\n(270° CW)", fontsize=7.5, fontweight="bold", color=GOLD, ha="center", zorder=8)
    ax4.text(zx, 0.72, "② Aspect Lock:\nrx=r/sx, ry=r/sy", ha="center", fontsize=7.4, fontweight="bold", color=NAVY)

    # ------------------------------------------------------------------
    # PANEL 5: event_study — 四边净空框 + 双基准轴 + 95% CI 误差棒与字号标注
    # ------------------------------------------------------------------
    ax5 = make_panel(
        4,
        "05  event_study — 四边净空 + 双基准轴 + 误差棒作图",
        "① 外框 7.73×4.92\" 留四边净空 (L11% R6% T14% B14%)  ② 划 y=0 与 t=-0.5 基准轴\n③ 锚定 (t_k, β_k) 与 95% CI 竖棒  ④ 锁定图题 14.5pt / 轴 12.5pt / 刻度 11.5pt",
    )
    ax5.set_xlim(0, 10)
    ax5.set_ylim(0, 7.6)
    ax5.axis("off")
    # Outer figure margin box + inner axes box
    ax5.add_patch(Rectangle((0.25, 0.25), 9.5, 7.1, facecolor="#FAFBFD", edgecolor=CYAN, lw=1.0, ls="--"))
    ax5.add_patch(Rectangle((1.45, 1.35), 7.75, 4.95, facecolor="#FFFFFF", edgecolor=NAVY, lw=1.1))
    ax5.text(1.45, 6.62, "④ Title: 14.5 pt Bold Primary", fontsize=8.4, fontweight="bold", color=NAVY)
    ax5.text(0.85, 3.82, "Axis 12.5 pt", fontsize=7.6, fontweight="bold", color=NAVY, rotation=90, ha="center", va="center")
    ax5.text(5.32, 0.62, "Event Time Axis (12.5 pt)  |  Ticks 11.5 pt", ha="center", fontsize=7.6, fontweight="bold", color=NAVY)

    # y=0 horizontal datum & t=-0.5 vertical policy datum
    y0_d, x_pol = 2.70, 4.65
    ax5.plot([1.45, 9.20], [y0_d, y0_d], color=NAVY, lw=1.0)
    ax5.plot([x_pol, x_pol], [1.35, 6.30], color=RED, lw=1.2, ls="--")
    ax5.text(x_pol + 0.16, 2.08, "② Policy Datum\n(t = -0.5)", fontsize=7.3, fontweight="bold", color=RED, va="center")
    ax5.text(9.05, y0_d - 0.14, "y = 0", ha="right", va="top", fontsize=7.4, fontweight="bold", color=NAVY)

    # Points + 95% CI bars
    ex_x = [2.2, 3.2, 4.1, 5.3, 6.4, 7.5, 8.6]
    ex_y = [2.75, 2.62, 2.74, 3.25, 4.10, 4.85, 5.45]
    for xi, yi in zip(ex_x, ex_y):
        is_p = xi > x_pol
        col = RED if is_p else NAVY
        ci = 0.62 if is_p else 0.48
        ax5.plot([xi, xi], [yi - ci, yi + ci], color=col, lw=1.35)
        ax5.plot([xi - 0.12, xi + 0.12], [yi - ci, yi - ci], color=col, lw=1.1)
        ax5.plot([xi - 0.12, xi + 0.12], [yi + ci, yi + ci], color=col, lw=1.1)
        ax5.scatter([xi], [yi], s=28, marker="s" if is_p else "o", color=col, zorder=5)
    ax5.plot(ex_x[3:], ex_y[3:], color=RED, lw=1.2, alpha=0.7)
    ax5.annotate("③ (t_k, β_k) ± 95% CI", xy=(6.4, 4.72), xytext=(1.75, 5.55),
                 arrowprops={"arrowstyle": "->", "color": GOLD, "lw": 0.95}, fontsize=7.5, fontweight="bold", color=GOLD)
    # Dimension markers for margins
    ax5.annotate("", xy=(1.45, 0.95), xytext=(0.25, 0.95), arrowprops={"arrowstyle": "<->", "color": CYAN, "lw": 0.9})
    ax5.text(0.85, 1.15, "L=11%", ha="center", fontsize=6.9, fontweight="bold", color=CYAN)

    # ------------------------------------------------------------------
    # PANEL 6: waterfall_bridge — 基线零轴 + 累积角点 + 水平虚线 + 顶空标注带
    # ------------------------------------------------------------------
    ax6 = make_panel(
        5,
        "06  waterfall_bridge — 基线 + 累积角点 + 虚连接 + 顶空带",
        "① 定 y=0 基线与等距柱槽 x_i  ② 计算累积角点 B_i 与 T_i=B_i+Δ_i\n③ 画水平虚连接线 (T_i -> B_{i+1})  ④ 顶部留 +6% 净空带放 11.5pt 数值",
    )
    ax6.set_xlim(0, 10)
    ax6.set_ylim(0, 7.6)
    ax6.axis("off")
    base_y = 1.25
    ax6.plot([0.5, 9.5], [base_y, base_y], color=NAVY, lw=1.3)
    ax6.text(0.55, base_y - 0.25, "① Baseline Datum (y = 0)", fontsize=7.4, fontweight="bold", color=NAVY, va="top")

    # Shaded top label clearance band (+6% span) cleanly above all bar tops
    ax6.add_patch(Rectangle((0.5, 5.45), 9.0, 1.15, facecolor="#FFF6DF", edgecolor=GOLD, lw=0.85, ls="--", zorder=1))
    ax6.text(5.0, 6.28, "④ Top Clearance Band (+6% Span) — Direct 11.5 pt Signed Value Labels", ha="center", va="center", fontsize=7.4, fontweight="bold", color=GOLD)

    bars = [
        (1.6, base_y, 3.55, NAVY, "1.00", "Base"),
        (3.8, 3.55, 4.35, RED, "+0.09", "+Δ1"),
        (6.0, 4.35, 5.05, RED, "+0.06", "+Δ2"),
        (8.2, base_y, 5.05, NAVY, "1.14", "Total"),
    ]
    bw6 = 1.15
    for idx_w, (xc, yb, yt, col, vlbl, xlbl) in enumerate(bars):
        ax6.add_patch(Rectangle((xc - bw6 / 2, yb), bw6, yt - yb, facecolor=col, edgecolor="none", alpha=0.88, zorder=3))
        ax6.text(xc, yt + 0.16, vlbl, ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=col, zorder=5)
        ax6.text(xc, base_y - 0.55, xlbl, ha="center", va="top", fontsize=7.6, fontweight="bold", color=NAVY)
        ax6.scatter([xc - bw6 / 2, xc + bw6 / 2], [yb, yt], s=18, color=GOLD, zorder=6)
        if idx_w < len(bars) - 1:
            nx_l = bars[idx_w + 1][0] - bw6 / 2
            ax6.plot([xc + bw6 / 2, nx_l], [yt, yt], color=CYAN, lw=1.1, ls="--", zorder=4)
    ax6.annotate("③ Connector\nT_i -> B_{i+1}", xy=(4.9, 4.35), xytext=(4.9, 2.55),
                 arrowprops={"arrowstyle": "->", "color": CYAN, "lw": 1.0}, fontsize=7.4, fontweight="bold", color=CYAN, ha="center")
    ax6.annotate("② Corner Anchor\n(x_i, T_i = B_i + Δ_i)", xy=(3.22, 4.35), xytext=(0.65, 4.78),
                 arrowprops={"arrowstyle": "->", "color": GOLD, "lw": 0.9}, fontsize=7.2, fontweight="bold", color=GOLD)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor="#FFFFFF")
    plt.close(fig)
    return out_path


def _render_engineering_page_constructions(g: EditorialGrid, out_path: Path) -> Path:
    """
    Sheet C (DWG AEPPT-CAD-03): 6-Panel 16:9 Page-Layout Compass-and-Straightedge
    Geometric Construction Sheet ("16:9 页面排版几何作图法：先画圆/对角线 -> 找黄金点/三分眼/极心 -> 落 12×8 版式")
    covering all 6 architectural layout families (all 23 layouts).
    """
    import math
    from matplotlib.patches import Circle, Arc, Rectangle

    plt = _setup_cad_matplotlib()
    fig = plt.figure(figsize=(16.8, 11.4), dpi=180)
    bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg.set_xlim(0, 100)
    bg.set_ylim(0, 100)
    bg.axis("off")
    bg.add_patch(Rectangle((0.8, 0.8), 98.4, 98.4, facecolor="#FFFFFF", edgecolor="#162B49", lw=1.8))
    bg.add_patch(Rectangle((1.2, 1.2), 97.6, 97.6, facecolor="none", edgecolor="#162B49", lw=0.55))
    bg.text(
        2.0, 96.8,
        "ENGINEERING BLUEPRINT C  |  16:9 PAGE GEOMETRIC CONSTRUCTIONS (页面排版工程作图法：先画圆/对角线 -> 找交点 -> 定版式)",
        fontsize=10.2, fontweight="bold", color="#162B49", va="center",
    )
    bg.text(
        98.0, 96.8,
        "AEPPT-CAD-03  |  CYAN=Circles/Diagonals  |  RED=Points  |  NAVY=Layout",
        fontsize=8.0, fontweight="bold", color="#2A84B5", ha="right", va="center",
    )

    CYAN = "#2A84B5"
    RED = "#B83A2D"
    NAVY = "#162B49"
    GOLD = "#9A620E"
    TEAL = "#205C6C"

    sw, sh = g.spec.slide_width, g.spec.slide_height
    x0, x1 = g.spec.margin_x, sw - g.spec.margin_x
    y0, y1 = g.spec.content_top, g.spec.content_bottom
    gc = g.golden_construction()
    eyes = g.harmonic_eye_points()

    def make_slide_panel(idx: int, title_txt: str, steps_txt: str):
        r, c = divmod(idx, 3)
        px0 = 0.022 + c * 0.324
        py0 = 0.505 if r == 0 else 0.032
        pw, ph = 0.310, 0.435
        frame = fig.add_axes([px0, py0, pw, ph])
        frame.set_xlim(0, 10)
        frame.set_ylim(0, 10)
        frame.axis("off")
        frame.add_patch(Rectangle((0, 0), 10, 10, facecolor="#FFFFFF", edgecolor=NAVY, lw=1.1))
        frame.add_patch(Rectangle((0, 9.05), 10, 0.95, facecolor=NAVY, edgecolor="none"))
        frame.text(0.24, 9.52, title_txt, fontsize=8.8, fontweight="bold", color="#FFFFFF", va="center")
        frame.add_patch(Rectangle((0, 0), 10, 1.48, facecolor="#F5F8FB", edgecolor="none"))
        frame.plot([0, 10], [1.48, 1.48], color="#CBD5E1", lw=0.7)
        frame.text(0.24, 0.74, steps_txt, fontsize=7.3, color="#1F242B", va="center", linespacing=1.35)

        ax = fig.add_axes([px0 + 0.012, py0 + 0.080, pw - 0.024, ph - 0.130])
        ax.set_xlim(-0.35, sw + 0.35)
        ax.set_ylim(sh + 0.35, -0.35)
        ax.set_aspect("equal")
        ax.axis("off")

        ax.add_patch(Rectangle((0, 0), sw, sh, facecolor="#FFFFFF", edgecolor=NAVY, lw=1.25, zorder=1))
        for ci in range(1, 13):
            ax.plot([g.col_left(ci), g.col_left(ci)], [y0, y1], color="#E3EEF6", lw=0.45, zorder=0)
            ax.plot([g.col_right(ci), g.col_right(ci)], [y0, y1], color="#E3EEF6", lw=0.45, zorder=0)
        for ri in range(1, 9):
            ax.plot([x0, x1], [g.row_top(ri), g.row_top(ri)], color="#F2E4E7", lw=0.40, zorder=0)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="none", edgecolor="#C5D8E8", lw=0.65, ls=":", zorder=2))
        return ax

    # 1. Euclidean Double-Circle Golden Split Page
    ax1 = make_slide_panel(
        0,
        "01  黄金双圆分栏页 (Figure Split / Booktabs Table)",
        "① 在 12×6(2:1) 版心画对角线 AB  ② 以 B 为圆心 R1=6.0\" 画圆 C1 交 AB 于 K\n③ 以 A 为圆心 R2=|AK|=7.42\" 画圆 C2 落底边 G_φ(8.08\") 锁 C8|2g|C9；垂线眼 E2 锁 R2.5",
    )
    ax_p, ay_p = gc["A"]
    bx_p, by_p = gc["B"]
    kx_p, ky_p = gc["K"]
    gx_p, gy_p = gc["G_phi"]
    ax1.plot([ax_p, bx_p], [ay_p, by_p], color=CYAN, lw=1.0, ls="-.", zorder=3)
    ax1.plot([bx_p, eyes["NE"][0]], [ay_p, eyes["NE"][1]], color=CYAN, lw=0.8, ls=":", zorder=3)
    ang_bk = math.degrees(math.atan2(ky_p - by_p, kx_p - bx_p))
    ax1.add_patch(Arc((bx_p, by_p), 2 * gc["R1"], 2 * gc["R1"], angle=0, theta1=90, theta2=ang_bk, edgecolor=CYAN, lw=1.3, ls="--", zorder=4))
    ang_ak = math.degrees(math.atan2(ky_p - ay_p, kx_p - ax_p))
    ax1.add_patch(Arc((ax_p, ay_p), 2 * gc["R2"], 2 * gc["R2"], angle=0, theta1=ang_ak, theta2=0, edgecolor=GOLD, lw=1.4, ls="--", zorder=4))
    ax1.plot([gx_p, gx_p], [y0, y1], color=GOLD, lw=0.95, ls=":", zorder=4)
    ax1.add_patch(Rectangle((x0, g.row_top(1)), x1 - x0, g.row_height, facecolor="#E8EEF7", edgecolor=NAVY, lw=1.0, alpha=0.55, zorder=2))
    ax1.add_patch(Rectangle((x0, g.row_mid(2)), g.span_width(8) - g.spec.col_gutter, y1 - g.row_mid(2), facecolor="#FBECEA", edgecolor=RED, lw=1.2, alpha=0.45, zorder=2))
    ax1.add_patch(Rectangle((g.col_left(9), g.row_mid(2)), g.span_width(4), y1 - g.row_mid(2), facecolor="#E8F3F4", edgecolor=TEAL, lw=1.1, alpha=0.50, zorder=2))
    for px, py, lbl, dx_l, dy_l, col_l in (
        (ax_p, ay_p, "A", -0.25, 0.25, NAVY),
        (bx_p, by_p, "B", 0.22, -0.15, NAVY),
        (kx_p, ky_p, "② K", -0.55, -0.45, RED),
        (gx_p, gy_p, "③ G_φ(8.08\")", 0.0, 0.44, GOLD),
        (eyes["NE"][0], eyes["NE"][1], "④ E2(R2.5)", 0.25, 0.55, RED),
    ):
        ax1.scatter([px], [py], s=26, color=col_l, zorder=8)
        ax1.text(px + dx_l, py + dy_l, lbl, ha="center", va="center", fontsize=6.7, fontweight="bold", color=col_l,
                 bbox={"boxstyle": "square,pad=0.05", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.88}, zorder=9)
    ax1.text(10.8, 5.15, "C1 (R=6.0\")", fontsize=6.5, fontweight="bold", color=CYAN, ha="center")
    ax1.text(5.75, 5.75, "C2 (R=7.42\")", fontsize=6.5, fontweight="bold", color=GOLD, ha="center")

    # 2. Villard Thirds + Inscribed Circle Cover Page
    ax2 = make_slide_panel(
        1,
        "02  内切圆＋三分视觉眼封面页 (Cover / Monolith)",
        "① 全页对角线 × 半幅对角线交于 1/3 视觉眼 V1(4.44,2.50) 定主标题起点\n② 左侧版心画内切圆 C_in(R=3.0\") 定标题重区  ③ 右上画负空间圆 C_void 保 >=45% 留白",
    )
    ax2.plot([0, sw], [0, sh], color=CYAN, lw=0.9, ls="-.", zorder=3)
    ax2.plot([0, sw / 2.0], [sh, 0], color=CYAN, lw=0.9, ls="--", zorder=3)
    ax2.plot([sw, sw / 2.0], [sh, 0], color=CYAN, lw=0.75, ls=":", zorder=3)
    v1x, v1y = sw / 3.0, sh / 3.0
    ax2.add_patch(Circle((x0 + 3.0, y0 + 3.0), 3.0, facecolor="none", edgecolor=CYAN, lw=1.25, ls="--", zorder=4))
    ax2.add_patch(Circle((11.15, 2.75), 1.50, facecolor="#F5F7FA", edgecolor=GOLD, lw=1.2, ls="--", zorder=4))
    ax2.text(11.15, 2.75, "③ VOID\n>=45%", ha="center", va="center", fontsize=6.8, fontweight="bold", color=GOLD, zorder=6)
    ax2.add_patch(Rectangle((x0, g.row_top(2)), g.span_width(9), g.span_height(3), facecolor="#E8EEF7", edgecolor=NAVY, lw=1.2, alpha=0.55, zorder=2))
    ax2.add_patch(Rectangle((x0, g.row_top(5)), g.span_width(8), g.span_height(2), facecolor="#E8F3F4", edgecolor=TEAL, lw=0.9, alpha=0.45, zorder=2))
    ax2.add_patch(Rectangle((x0, g.row_top(7)), g.span_width(7), g.span_height(2), facecolor="#F0F1F4", edgecolor="#5A6068", lw=0.8, alpha=0.65, zorder=2))
    ax2.add_patch(Rectangle((g.col_left(9), g.row_top(7)), g.span_width(4), g.span_height(2), facecolor="#F0F1F4", edgecolor="#5A6068", lw=0.8, alpha=0.65, zorder=2))
    ax2.scatter([v1x, x0 + 3.0], [v1y, y0 + 3.0], s=28, color=RED, zorder=8)
    ax2.text(v1x + 0.50, v1y - 0.55, "① V1 (1/3 Eye)", fontsize=6.7, fontweight="bold", color=RED,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.88}, zorder=9)
    ax2.text(x0 + 3.0, y0 + 3.0 + 0.65, "② C_in (R=3.0\")", ha="center", fontsize=6.7, fontweight="bold", color=CYAN, zorder=9)

    # 3. Tangent Dual Circles Asymmetric Split + Void Canyon Page
    ax3 = make_slide_panel(
        2,
        "03  双圆相切非对称留白沟页 (4:1:7 / 5:1:6 Split)",
        "① 以左区与右区几何中心画相切构造圆 C_L(R=1.95\")、C_R(R=3.45\") 定切点 ⊕T\n② 在切点 ⊕T 处撑开整列无墙呼吸沟（C5 或 C6 留白柱）建立非对称主次张力",
    )
    cx_l, cx_r, cy_m = 2.60, 9.20, 3.83
    rl, rr, tx_c = 1.95, 3.45, 5.14
    ax3.add_patch(Circle((cx_l, cy_m), rl, facecolor="none", edgecolor=CYAN, lw=1.25, ls="--", zorder=4))
    ax3.add_patch(Circle((cx_r, cy_m), rr, facecolor="none", edgecolor=CYAN, lw=1.25, ls="--", zorder=4))
    ax3.plot([cx_l, cx_r], [cy_m, cy_m], color=CYAN, lw=0.85, ls="-.", zorder=3)
    ax3.add_patch(Rectangle((x0, y0), g.span_width(4), g.span_height(4), facecolor="#E8EEF7", edgecolor=NAVY, lw=1.2, alpha=0.55, zorder=2))
    ax3.add_patch(Rectangle((x0, g.row_top(6)), g.span_width(4), g.span_height(3), facecolor="#F0F1F4", edgecolor="#5A6068", lw=0.8, alpha=0.55, zorder=2))
    ax3.add_patch(Rectangle((g.col_left(5), y0), g.col_width, y1 - y0, facecolor="#FFF6DF", edgecolor=GOLD, lw=1.1, ls="--", alpha=0.75, zorder=3))
    ax3.add_patch(Rectangle((g.col_left(6), y0), g.span_width(7), y1 - y0, facecolor="#E8F3F4", edgecolor=TEAL, lw=1.2, alpha=0.45, zorder=2))
    ax3.scatter([cx_l, cx_r, tx_c], [cy_m, cy_m, cy_m], s=26, color=RED, zorder=8)
    ax3.text(cx_l, cy_m - 0.55, "① O_L", ha="center", fontsize=6.8, fontweight="bold", color=NAVY, zorder=9)
    ax3.text(cx_r, cy_m - 0.55, "① O_R (7 Cols)", ha="center", fontsize=6.8, fontweight="bold", color=TEAL, zorder=9)
    ax3.text(tx_c, 1.55, "② C5\nVOID", ha="center", va="center", fontsize=6.7, fontweight="bold", color=GOLD, zorder=9)
    ax3.text(tx_c, cy_m + 0.65, "⊕ T", ha="center", fontsize=6.9, fontweight="bold", color=RED,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9}, zorder=9)

    # 4. Polar Concentric Open Crosshair Matrix Page
    ax4 = make_slide_panel(
        3,
        "04  极心同心圆开放十字页 (2×2 Matrix / Multiples)",
        "① 连 R3..R8 内容区双对角线定极心 ⊕M (C7中线, R5/R6槽)\n② 以 ⊕M 画同心辅助圆定十字轴端点，再找四象限重心 Q1..Q4（右上 Q2 强调色聚焦）",
    )
    mx0, mx1 = g.col_left(2), x1
    my0, my1 = g.row_top(3), y1
    mcx = g.col_left(7) + g.col_width * 0.5
    mcy = g.gutter_y(5)
    ax4.plot([mx0, mx1], [my0, my1], color=CYAN, lw=0.85, ls="-.", zorder=3)
    ax4.plot([mx0, mx1], [my1, my0], color=CYAN, lw=0.85, ls="-.", zorder=3)
    ax4.add_patch(Circle((mcx, mcy), 1.30, facecolor="none", edgecolor=CYAN, lw=1.0, ls="--", zorder=4))
    ax4.add_patch(Circle((mcx, mcy), 2.10, facecolor="none", edgecolor=CYAN, lw=1.2, ls="--", zorder=4))
    ax4.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor="#E8EEF7", edgecolor=NAVY, lw=1.0, alpha=0.55, zorder=2))
    q_cells = [(2, 5, 3, 3, "#E8F3F4", TEAL, "Q1"), (8, 5, 3, 3, "#FBECEA", RED, "Q2 Focal"),
               (2, 5, 6, 3, "#E8F3F4", TEAL, "Q3"), (8, 5, 6, 3, "#E8F3F4", TEAL, "Q4")]
    for cs, sp, rs, rsp, fc, ec, qlbl in q_cells:
        qr = g.cell(cs, sp, rs, rsp)
        ax4.add_patch(Rectangle((qr.left, qr.top), qr.width, qr.height, facecolor=fc, edgecolor=ec, lw=0.95, ls=":", alpha=0.50, zorder=2))
        qcx, qcy = qr.left + qr.width / 2.0, qr.top + qr.height / 2.0
        ax4.scatter([qcx], [qcy], s=20, color=ec, zorder=7)
        ax4.text(qcx, qcy - 0.35, qlbl, ha="center", fontsize=6.8, fontweight="bold", color=ec, zorder=8)
    ax4.plot([mcx, mcx], [my0, my1], color=NAVY, lw=1.45, zorder=6)
    ax4.plot([mx0, mx1], [mcy, mcy], color=NAVY, lw=1.45, zorder=6)
    ax4.scatter([mcx], [mcy], s=32, color=RED, zorder=9)
    ax4.text(mcx + 0.55, mcy - 0.42, "① ⊕M", fontsize=6.9, fontweight="bold", color=RED,
             bbox={"boxstyle": "square,pad=0.05", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9}, zorder=10)

    # 5. Equal-Radius Rhythm Circles Page
    ax5 = make_slide_panel(
        4,
        "05  等径节奏圆串联页 (Timeline / Ledger / Stage-Gate)",
        "① 按 1/4 等分在主轴 R3/R4 找四个等距圆心 ⊕T1..T4（或纵向三等分台账）\n② 以等径节奏辅助圆校验各段视觉重心等距；单水平主轴串联，零卡片套壳",
    )
    axis_y = g.gutter_y(3)
    ax5.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor="#E8EEF7", edgecolor=NAVY, lw=1.0, alpha=0.55, zorder=2))
    ax5.plot([x0, x1], [axis_y, axis_y], color=NAVY, lw=1.5, zorder=5)
    stage_spans = [(1, 3), (4, 3), (7, 3), (10, 3)]
    for si, (cs, sp) in enumerate(stage_spans, 1):
        sr = g.cell(cs, sp, 4, 5)
        scx, scy = sr.left + sr.width / 2.0, axis_y
        is_f = si == 2
        col_s = RED if is_f else TEAL
        ax5.add_patch(Circle((scx, scy), 1.32, facecolor="none", edgecolor=GOLD if is_f else CYAN, lw=1.15, ls="--", zorder=4))
        ax5.add_patch(Rectangle((sr.left, sr.top), sr.width, sr.height, facecolor="#FBECEA" if is_f else "#E8F3F4", edgecolor=col_s, lw=1.0, alpha=0.45, zorder=2))
        ax5.scatter([scx], [scy], s=28, color=RED if is_f else NAVY, zorder=8)
        ax5.text(scx, scy - 0.50, f"⊕T{si}", ha="center", fontsize=6.8, fontweight="bold", color=RED if is_f else NAVY, zorder=9)
        ax5.text(scx, sr.top + sr.height * 0.58, f"Stage {si}\nEqual Pitch", ha="center", va="center", fontsize=6.4, color=col_s, zorder=6)
    ax5.text(6.67, 7.15, "② Equal Rhythm Circles (Pitch = 3.05\")", ha="center", va="center", fontsize=6.6, fontweight="bold", color=CYAN, zorder=9)

    # 6. Villard Thirds + R5 Waist Symmetry Consulting Matrix Page
    ax6 = make_slide_panel(
        5,
        "06  三分竖轴＋中腰对称矩阵页 (Consulting Strategy)",
        "① 由半对角线求 1/3、2/3 交点导出三条等宽竖轴 C1..C4 | C5..C8 | C9..C12\n② 沿 R5 中腰轴令上三诊断与下三支柱共享竖轴圆心 ⊕A1..A3，底部 R8 通栏合拢",
    )
    ax6.add_patch(Rectangle((x0, y0), g.span_width(10), g.row_height, facecolor="#E8EEF7", edgecolor=NAVY, lw=1.0, alpha=0.55, zorder=2))
    r5r = g.cell(1, 12, 5, 1)
    r8r = g.cell(1, 12, 8, 1)
    r5_mid = r5r.top + r5r.height / 2.0
    ax6.add_patch(Rectangle((r5r.left, r5r.top), r5r.width, r5r.height, facecolor="#F3ECF7", edgecolor="#663A80", lw=1.1, alpha=0.65, zorder=3))
    ax6.add_patch(Rectangle((r8r.left, r8r.top), r8r.width, r8r.height, facecolor="#F8EEE6", edgecolor="#A65D2E", lw=1.0, alpha=0.70, zorder=3))
    ax6.plot([x0 - 0.15, x1 + 0.15], [r5_mid, r5_mid], color=RED, lw=1.1, ls="-.", zorder=5)
    ax6.text(x1 + 0.10, r5_mid, "R5", ha="left", va="center", fontsize=6.7, fontweight="bold", color=RED, zorder=9)
    for pi, cs in enumerate((1, 5, 9), 1):
        top_r = g.cell(cs, 4, 2, 3)
        bot_r = g.cell(cs, 4, 6, 2)
        acx = top_r.left + top_r.width / 2.0
        ax6.plot([acx, acx], [top_r.top - 0.15, bot_r.bottom + 0.15], color=CYAN, lw=1.0, ls="-.", zorder=4)
        ax6.add_patch(Circle((acx, r5_mid), 1.40, facecolor="none", edgecolor=CYAN, lw=0.95, ls="--", zorder=4))
        ax6.add_patch(Rectangle((top_r.left, top_r.top), top_r.width, top_r.height, facecolor="#E8F3F4", edgecolor=TEAL, lw=1.0, alpha=0.45, zorder=2))
        ax6.add_patch(Rectangle((bot_r.left, bot_r.top), bot_r.width, bot_r.height, facecolor="#FBECEA", edgecolor=RED, lw=1.0, alpha=0.45, zorder=2))
        ax6.scatter([acx], [r5_mid], s=26, color=RED, zorder=8)
        ax6.text(acx, r5_mid, f"⊕A{pi}", ha="center", va="center", fontsize=6.7, fontweight="bold", color=RED,
                 bbox={"boxstyle": "square,pad=0.05", "facecolor": "#FFFFFF", "edgecolor": "none", "alpha": 0.9}, zorder=9)
        ax6.text(acx, top_r.top + top_r.height * 0.45, f"Top {pi}", ha="center", fontsize=6.6, fontweight="bold", color=TEAL, zorder=6)
        ax6.text(acx, bot_r.top + bot_r.height * 0.55, f"Pillar {pi}", ha="center", fontsize=6.6, fontweight="bold", color=RED, zorder=6)
    ax6.text(6.67, r8r.top + r8r.height / 2.0, "③ R8 Spanning Foundation (C1..C12)", ha="center", va="center", fontsize=6.6, fontweight="bold", color="#84441C", zorder=6)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=180, facecolor="#FFFFFF")
    plt.close(fig)
    return out_path


def render_all_blueprints(out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    g = EditorialGrid()
    all_specs = _build_all_23_specs(g)
    spec_map = {s["id"]: s for s in all_specs}
    written: List[Path] = []

    # 0. Three ISO 128 Engineering CAD Blueprints (Master Page CAD + 6-Panel Page Geometric Constructions + 6-Panel Chart Constructions)
    written.append(_render_engineering_page_cad(g, out_dir / "blueprint_engineering_page_cad.png"))
    written.append(_render_engineering_page_constructions(g, out_dir / "blueprint_engineering_page_constructions.png"))
    written.append(_render_engineering_chart_constructions(out_dir / "blueprint_engineering_chart_constructions.png"))

    # 1. Two Full-Size 1600x900 16:9 Hero Blueprints showing EVERY coordinate, rail & rule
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

    # 2. Four 2x3 Architectural Blueprint Atlas Sheets covering ALL 23 layouts!
    sheet_meta = {
        1: ("blueprint_sheet_01_academic_core.png", "16:9 Swiss 12x8 Grid Blueprints — Sheet 1 / 4: Academic Core Layouts (01–06)"),
        2: ("blueprint_sheet_02_academic_analytical.png", "16:9 Swiss 12x8 Grid Blueprints — Sheet 2 / 4: Academic Analytical Layouts (07–12)"),
        3: ("blueprint_sheet_03_pm_vectors.png", "16:9 Swiss 12x8 Grid Blueprints — Sheet 3 / 4: Project Management Native Vector Layouts (13–17) + Spec Card"),
        4: ("blueprint_sheet_04_multipanel_consulting.png", "16:9 Swiss 12x8 Grid Blueprints — Sheet 4 / 4: Multi-Panel & Consulting Matrix Layouts (18–23)"),
    }
    f_hdr = _load_font(True, 32)
    f_leg = _load_font(False, 17)

    for s_num, (fname, title_txt) in sheet_meta.items():
        group = [sp for sp in all_specs if sp["sheet"] == s_num]
        cols, rows = 2, (len(group) + 1) // 2
        tile_w = 1120
        tile_h = int(round(tile_w * 9.0 / 16.0))
        pad_x, pad_y, top_bar = 44, 36, 118
        W = cols * tile_w + (cols + 1) * pad_x
        H = top_bar + rows * tile_h + (rows + 1) * pad_y
        canvas = Image.new("RGB", (W, H), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        draw.text((pad_x, 28), title_txt, fill=(22, 43, 73), font=f_hdr)

        # Compact color legend strip across top
        lx = pad_x
        ly = 78
        for rkey, rlbl in (
            ("title", "Title (R1)"),
            ("figure", "Figure / Chart / Diagram"),
            ("table", "Booktabs Table"),
            ("text", "Beamer Text / Side Blocks"),
            ("kpi", "KPI / Section Header"),
            ("void", "Open Whitespace Void"),
            ("gap", "2-Gutter Gap (0.40 in)"),
            ("chrome", "Source: (Bold) + Page #"),
        ):
            fc, ec, tc = ZONE_STYLES[rkey]
            draw.rectangle([lx, ly + 2, lx + 18, ly + 18], fill=fc, outline=ec, width=2)
            draw.text((lx + 24, ly), rlbl, fill=(45, 50, 58), font=f_leg)
            lx += int(draw.textlength(rlbl, font=f_leg)) + 48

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

        # Balance Sheet 3 slot 6 (bottom-right) with the Grid Constants & Hard Rules Quick-Reference Card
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
    parser = argparse.ArgumentParser(description="Generate 16:9 Swiss 12x8 Grid Blueprint PNGs for all 23 layouts.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=SCRIPTS_DIR.parent / "assets/grid_blueprints",
        help="Destination folder for generated blueprint PNGs",
    )
    args = parser.parse_args()
    paths = render_all_blueprints(args.out_dir)
    print(f"[OK] Rendered {len(paths)} 16:9 Swiss 12x8 Grid Blueprint PNG(s) -> {args.out_dir}")
    for p in paths:
        print(f"  - {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

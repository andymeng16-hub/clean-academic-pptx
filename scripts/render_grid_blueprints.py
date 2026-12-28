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
                {"rect": Rect(c9, g.row_mid(2), g.span_width(4), g.row_mid(4) - g.row_mid(2) - rg), "role": "text", "label": "Side Block 1 / KPI", "details": ["C9..C12 x R2.5..R4.3", "17.5/14.5pt (2 lines)"]},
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
        ("Side Blocks:", "17.5 pt head / 10.5 pt tag / 14.5 pt body (R2.5/4.5/6.5)"),
        ("Source / Folio:", "10.5 pt Bold Source: prefix + regular note | 11 pt page #"),
        ("BAN 01:", "NO top header / running footer / title underline / shadow"),
        ("BAN 02:", "NO content-slide subtitles (cover_editorial only)"),
        ("BAN 03:", "NO cards, pill tags, drop shadows, or 3+ KPI grids"),
        ("BAN 04:", "NO orphan 1-word line tails (R03-ORPHAN-LINE enforced)"),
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


def render_all_blueprints(out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    g = EditorialGrid()
    all_specs = _build_all_23_specs(g)
    spec_map = {s["id"]: s for s in all_specs}
    written: List[Path] = []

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

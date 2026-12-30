#!/usr/bin/env python3
"""
Slide Proof & 12x8 Grid Contact-Sheet Renderer (render_preview.py)

Renders per-slide PNG proofs and a multi-slide editorial contact sheet directly
from any generated .pptx file using Pillow (works completely offline without
LibreOffice), OR delegates to LibreOffice + pdftoppm when `--backend libreoffice`
is selected and installed.

Supports `--grid-overlay` to visualize exact 12-column x 8-row editorial grid
alignment directly on top of rendered slides.
"""

from __future__ import annotations

import argparse
import io
import math
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn

from grid_engine import EMU_PER_INCH, EditorialGrid


def _mpl_dejavu(name: str) -> str:
    try:
        import matplotlib
        return str(Path(matplotlib.get_data_path()) / "fonts/ttf" / name)
    except Exception:
        return ""


# Open-source SIL OFL 1.1 / DejaVu font paths prioritized first (with OS CJK fallback only if Noto/Source Han is not installed)
_SERIF_REG = [
    (str(Path.home() / "Library/Fonts/SourceSerif4-Regular.ttf"), 0),
    ("/Library/Fonts/SourceSerif4-Regular.ttf", 0),
    ("/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf", 0),
    ("/System/Library/Fonts/Supplemental/PTSerif.ttc", 0),
    (_mpl_dejavu("DejaVuSerif.ttf"), 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 0),
]
_SERIF_BOLD = [
    (str(Path.home() / "Library/Fonts/SourceSerif4-Bold.ttf"), 0),
    ("/Library/Fonts/SourceSerif4-Bold.ttf", 0),
    ("/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf", 0),
    ("/System/Library/Fonts/Supplemental/PTSerif.ttc", 3),
    (_mpl_dejavu("DejaVuSerif-Bold.ttf"), 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 0),
]
_SANS_REG = [
    (str(Path.home() / "Library/Fonts/SourceSans3-Regular.ttf"), 0),
    ("/Library/Fonts/SourceSans3-Regular.ttf", 0),
    (str(Path.home() / "Library/Fonts/Inter-Regular.ttf"), 0),
    ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", 0),
    ("/System/Library/Fonts/Supplemental/PTSans.ttc", 0),
    (_mpl_dejavu("DejaVuSans.ttf"), 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0),
]
_SANS_BOLD = [
    (str(Path.home() / "Library/Fonts/SourceSans3-Bold.ttf"), 0),
    ("/Library/Fonts/SourceSans3-Bold.ttf", 0),
    (str(Path.home() / "Library/Fonts/Inter-Bold.ttf"), 0),
    ("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf", 0),
    ("/System/Library/Fonts/Supplemental/PTSans.ttc", 7),
    (_mpl_dejavu("DejaVuSans-Bold.ttf"), 0),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0),
]
_CJK_SERIF_REG = [
    (str(Path.home() / "Library/Fonts/NotoSerifCJKsc-Regular.otf"), 0),
    (str(Path.home() / "Library/Fonts/SourceHanSerifSC-Regular.otf"), 0),
    ("/Library/Fonts/NotoSerifCJKsc-Regular.otf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 2),
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
]
_CJK_SERIF_BOLD = [
    (str(Path.home() / "Library/Fonts/NotoSerifCJKsc-Bold.otf"), 0),
    (str(Path.home() / "Library/Fonts/SourceHanSerifSC-Bold.otf"), 0),
    ("/Library/Fonts/NotoSerifCJKsc-Bold.otf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 2),
    ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
]
_CJK_SANS_REG = [
    (str(Path.home() / "Library/Fonts/NotoSansCJKsc-Regular.otf"), 0),
    (str(Path.home() / "Library/Fonts/SourceHanSansSC-Regular.otf"), 0),
    ("/Library/Fonts/NotoSansCJKsc-Regular.otf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
    ("/System/Library/Fonts/STHeiti Light.ttc", 0),
]
_CJK_SANS_BOLD = [
    (str(Path.home() / "Library/Fonts/NotoSansCJKsc-Bold.otf"), 0),
    (str(Path.home() / "Library/Fonts/SourceHanSansSC-Bold.otf"), 0),
    ("/Library/Fonts/NotoSansCJKsc-Bold.otf", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 2),
    ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
    ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
]

FONT_CANDIDATES: Dict[Tuple[str, bool], List[Tuple[str, int]]] = {
    ("source serif 4", False): _SERIF_REG,
    ("source serif 4", True): _SERIF_BOLD,
    ("libre baskerville", False): _SERIF_REG,
    ("libre baskerville", True): _SERIF_BOLD,
    ("pt serif", False): _SERIF_REG,
    ("pt serif", True): _SERIF_BOLD,
    ("dejavu serif", False): _SERIF_REG,
    ("dejavu serif", True): _SERIF_BOLD,
    ("source sans 3", False): _SANS_REG,
    ("source sans 3", True): _SANS_BOLD,
    ("inter", False): _SANS_REG,
    ("inter", True): _SANS_BOLD,
    ("pt sans", False): _SANS_REG,
    ("pt sans", True): _SANS_BOLD,
    ("dejavu sans", False): [(_mpl_dejavu("DejaVuSans.ttf"), 0)] + _SANS_REG,
    ("dejavu sans", True): [(_mpl_dejavu("DejaVuSans-Bold.ttf"), 0)] + _SANS_BOLD,
    ("noto serif cjk sc", False): _CJK_SERIF_REG,
    ("noto serif cjk sc", True): _CJK_SERIF_BOLD,
    ("source han serif sc", False): _CJK_SERIF_REG,
    ("source han serif sc", True): _CJK_SERIF_BOLD,
    ("noto sans cjk sc", False): _CJK_SANS_REG,
    ("noto sans cjk sc", True): _CJK_SANS_BOLD,
    ("source han sans sc", False): _CJK_SANS_REG,
    ("source han sans sc", True): _CJK_SANS_BOLD,
}

_FONT_CACHE: Dict[Tuple[str, bool, int], ImageFont.ImageFont] = {}


def _load_font(family: str, bold: bool, px_size: int) -> ImageFont.ImageFont:
    key = (family.lower().strip(), bold, max(8, px_size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    paths = FONT_CANDIDATES.get((key[0], bold)) or (_SERIF_BOLD if ("serif" in key[0] and bold) else (_SERIF_REG if "serif" in key[0] else (_SANS_BOLD if bold else _SANS_REG)))
    for p, face_idx in paths:
        if p and Path(p).exists():
            try:
                f = ImageFont.truetype(p, key[2], index=face_idx)
                _FONT_CACHE[key] = f
                return f
            except Exception:
                continue
    return ImageFont.load_default()


def _hex_to_rgba(hex_str: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha


def _extract_slide_bg(slide) -> Tuple[int, int, int]:
    try:
        rgb = slide.background.fill.fore_color.rgb
        return (rgb[0], rgb[1], rgb[2])
    except Exception:
        return (250, 249, 246)


def _extract_run_color(run, default=(28, 30, 33)) -> Tuple[int, int, int, int]:
    """Return (r, g, b, alpha_0_to_255) honoring OOXML <a:alpha val='0'/> for phantom star alignment."""
    try:
        rpr = run._r.find(qn("a:rPr"))
        alpha_byte = 255
        if rpr is not None:
            sf = rpr.find(qn("a:solidFill"))
            if sf is not None:
                srgb = sf.find(qn("a:srgbClr"))
                if srgb is not None:
                    al = srgb.find(qn("a:alpha"))
                    if al is not None and al.get("val") is not None:
                        alpha_byte = int(round((int(al.get("val")) / 100000.0) * 255))
        rgb = run.font.color.rgb
        if rgb is not None:
            return (rgb[0], rgb[1], rgb[2], alpha_byte)
    except Exception:
        pass
    return (default[0], default[1], default[2], 255)


def _extract_line_color(shape, default=(180, 180, 180)) -> Tuple[int, int, int]:
    try:
        rgb = shape.line.color.rgb
        if rgb is not None:
            return (rgb[0], rgb[1], rgb[2])
    except Exception:
        pass
    return default


def _wrap_runs_to_lines(
    draw: ImageDraw.ImageDraw,
    tokens: List[Tuple[str, ImageFont.ImageFont, Tuple[int, int, int]]],
    max_width_px: int,
) -> List[List[Tuple[str, ImageFont.ImageFont, Tuple[int, int, int]]]]:
    """Wrap styled text tokens (word-by-word for Latin, char-by-char for CJK) into visual lines."""
    lines: List[List[Tuple[str, ImageFont.ImageFont, Tuple[int, int, int]]]] = [[]]
    curr_w = 0.0

    for text, font, color in tokens:
        # Split preserving spaces; CJK chars split cleanly while keeping CJK closing punctuation (Kinsoku) attached
        cjk_no_start = set("。，、；：！？）》】」』”’.,;:!?)")
        chunks: List[str] = []
        buf = ""
        for idx_c, ch in enumerate(text):
            # Keep decimal numbers like 1.5 or 0.04 glued as a single unbreakable token
            if ch in (".", ",") and buf and buf[-1].isdigit() and idx_c + 1 < len(text) and text[idx_c + 1].isdigit():
                buf += ch
            elif ch in cjk_no_start:
                if buf:
                    chunks.append(buf + ch)
                    buf = ""
                elif chunks:
                    chunks[-1] += ch
                else:
                    chunks.append(ch)
            elif "\u4e00" <= ch <= "\u9fff":
                if buf:
                    chunks.append(buf)
                    buf = ""
                chunks.append(ch)
            elif ch == " ":
                buf += ch
                chunks.append(buf)
                buf = ""
            else:
                buf += ch
        if buf:
            chunks.append(buf)

        for chunk in chunks:
            w = draw.textlength(chunk, font=font)
            if curr_w + w > max_width_px and lines[-1]:
                lines.append([(chunk.lstrip(" "), font, color)])
                curr_w = draw.textlength(chunk.lstrip(" "), font=font)
            else:
                lines[-1].append((chunk, font, color))
                curr_w += w
    return lines


def _render_text_frame(
    draw: ImageDraw.ImageDraw,
    tf,
    x: float,
    y: float,
    w: float,
    h: float,
    dpi: float,
    default_anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
) -> None:
    # Honor OOXML text_frame left/right/top/bottom margins for faithful PowerPoint geometry
    ml_px = ((tf.margin_left / EMU_PER_INCH) * dpi) if getattr(tf, "margin_left", None) else 0.0
    mr_px = ((tf.margin_right / EMU_PER_INCH) * dpi) if getattr(tf, "margin_right", None) else 0.0
    x = x + ml_px
    w = max(20.0, w - ml_px - mr_px)

    # Two-pass layout: measure total height first to honor vertical_anchor (MIDDLE / BOTTOM)
    parsed_blocks = []
    total_text_h = 0.0
    for p in tf.paragraphs:
        if not p.runs:
            continue
        ppr = p._p.find(qn("a:pPr"))
        mar_l_px = 0.0
        indent_px = 0.0
        bu_char: Optional[str] = None
        bu_col: Tuple[int, int, int] = (28, 30, 33)
        bu_sz_scale = 0.92
        if ppr is not None:
            if ppr.get("marL"):
                mar_l_px = (int(ppr.get("marL")) / EMU_PER_INCH) * dpi
            if ppr.get("indent"):
                indent_px = (int(ppr.get("indent")) / EMU_PER_INCH) * dpi
            bu_el = ppr.find(qn("a:buChar"))
            if bu_el is not None and bu_el.get("char"):
                bu_char = bu_el.get("char")
            bu_clr_el = ppr.find(qn("a:buClr"))
            if bu_clr_el is not None:
                srgb = bu_clr_el.find(qn("a:srgbClr"))
                if srgb is not None and srgb.get("val"):
                    bu_col = _hex_to_rgba(srgb.get("val"))[:3]
            bu_sz_el = ppr.find(qn("a:buSzPct"))
            if bu_sz_el is not None and bu_sz_el.get("val"):
                try:
                    bu_sz_scale = int(bu_sz_el.get("val")) / 100000.0
                except ValueError:
                    pass

        tokens: List[Tuple[str, ImageFont.ImageFont, Tuple[int, int, int]]] = []
        max_pt = 12.0
        first_fam = "PT Sans"
        for r in p.runs:
            if not r.text:
                continue
            pt = r.font.size.pt if r.font.size is not None else 13.0
            max_pt = max(max_pt, pt)
            px = max(8, int(round(pt * dpi / 72.0)))
            fam = r.font.name or "PT Sans"
            first_fam = fam
            has_cjk = any("\u4e00" <= ch <= "\u9fff" or ord(ch) >= 0x3000 for ch in r.text)
            has_greek_math = any(ch in "αβγδεζηθλμρστφχψωΔΣΩ²³±≤≥≠≈" for ch in r.text)
            if has_cjk:
                ea_el = r._r.find(qn("a:rPr") + "/" + qn("a:ea"))
                ea_fam = ea_el.get("typeface") if (ea_el is not None and ea_el.get("typeface")) else ""
                if ea_fam and any(k in ea_fam.lower() for k in ("cjk", "han", "song", "hei", "pingfang", "hiragino", "yahei")):
                    cjk_fam = ea_fam
                else:
                    cjk_fam = "Noto Serif CJK SC" if "serif" in fam.lower() else "Noto Sans CJK SC"
                fnt = _load_font(cjk_fam, bool(r.font.bold), px)
            elif has_greek_math:
                fnt = _load_font("DejaVu Sans", bool(r.font.bold), px)
            else:
                fnt = _load_font(fam, bool(r.font.bold), px)
            col = _extract_run_color(r)
            tokens.append((r.text, fnt, col))
        if not tokens:
            continue

        bullet_x = x + max(0.0, mar_l_px + indent_px)
        text_x = x + max(0.0, mar_l_px)
        avail_w = max(20.0, (x + w) - text_x)
        lines = _wrap_runs_to_lines(draw, tokens, int(avail_w))
        ls = float(p.line_spacing) if isinstance(p.line_spacing, (int, float)) else 1.18
        line_h = (max_pt * dpi / 72.0) * ls
        after_px = (p.space_after.pt if p.space_after is not None else 4.0) * dpi / 72.0
        parsed_blocks.append((p, lines, line_h, after_px, bullet_x, text_x, bu_char, bu_col, bu_sz_scale, max_pt, first_fam))
        total_text_h += len(lines) * line_h + after_px

    if not parsed_blocks:
        return

    # Honor OOXML text_frame top/bottom margins for faithful PowerPoint geometry
    mt_px = ((tf.margin_top / EMU_PER_INCH) * dpi) if getattr(tf, "margin_top", None) else 0.0
    mb_px = ((tf.margin_bottom / EMU_PER_INCH) * dpi) if getattr(tf, "margin_bottom", None) else 0.0
    inner_y = y + mt_px
    inner_h = max(8.0, h - mt_px - mb_px)

    # Remove trailing after_px for clean vertical centering
    content_h = max(0.0, total_text_h - parsed_blocks[-1][3])
    anchor = getattr(tf, "vertical_anchor", None) or default_anchor
    if anchor == MSO_ANCHOR.MIDDLE and content_h < inner_h:
        cursor_y = inner_y + (inner_h - content_h) / 2.0
    elif anchor == MSO_ANCHOR.BOTTOM and content_h < inner_h:
        cursor_y = inner_y + (inner_h - content_h)
    else:
        cursor_y = inner_y
    box_bottom = inner_y + inner_h

    for p, lines, line_h, after_px, bullet_x, text_x, bu_char, bu_col, bu_sz_scale, max_pt, first_fam in parsed_blocks:
        for l_idx, line_tokens in enumerate(lines):
            if cursor_y > box_bottom + line_h * 0.4:
                break
            # Trim trailing space at wrapped line end so right-aligned 2-line table headers sit flush on the right edge
            trimmed_tokens = list(line_tokens)
            while trimmed_tokens and trimmed_tokens[-1][0].endswith(" "):
                lt_txt, lt_f, lt_c = trimmed_tokens[-1]
                lt_stripped = lt_txt.rstrip(" ")
                if lt_stripped:
                    trimmed_tokens[-1] = (lt_stripped, lt_f, lt_c)
                    break
                trimmed_tokens.pop()
            line_w = sum(draw.textlength(t, font=f) for t, f, _ in trimmed_tokens)
            if p.alignment == PP_ALIGN.RIGHT:
                draw_x = (x + w) - line_w
            elif p.alignment == PP_ALIGN.CENTER:
                draw_x = x + (w - line_w) / 2.0
            else:
                draw_x = text_x

            if l_idx == 0 and bu_char and p.alignment == PP_ALIGN.LEFT:
                bu_px = max(8, int(round(max_pt * bu_sz_scale * dpi / 72.0)))
                bu_font = _load_font(first_fam, True, bu_px)
                draw.text((bullet_x, cursor_y), bu_char, font=bu_font, fill=bu_col)

            for t, f, col in trimmed_tokens:
                if len(col) < 4 or col[3] > 0:
                    draw.text((draw_x, cursor_y), t, font=f, fill=col[:3])
                draw_x += draw.textlength(t, font=f)
            cursor_y += line_h
        cursor_y += after_px


def _draw_booktabs_table_preview(draw: ImageDraw.ImageDraw, shape, dpi: float) -> None:
    tbl = shape.table
    x0 = (shape.left / EMU_PER_INCH) * dpi
    y0 = (shape.top / EMU_PER_INCH) * dpi
    col_ws = [(c.width / EMU_PER_INCH) * dpi for c in tbl.columns]
    total_h = (shape.height / EMU_PER_INCH) * dpi
    n_rows = len(tbl.rows)
    raw_rh = [(r.height / EMU_PER_INCH) * dpi if getattr(r, "height", None) else 0.0 for r in tbl.rows]
    if all(rh > 1.0 for rh in raw_rh) and sum(raw_rh) > 0:
        scale_h = total_h / sum(raw_rh)
        row_hs = [rh * scale_h for rh in raw_rh]
    else:
        row_hs = [total_h / max(1, n_rows)] * n_rows

    ry = y0
    for r_idx, row in enumerate(tbl.rows):
        row_h = row_hs[r_idx]
        cx = x0
        for c_idx, cell in enumerate(row.cells):
            cw = col_ws[c_idx]
            tc_pr = cell._tc.find(qn("a:tcPr"))
            if tc_pr is not None:
                sf = tc_pr.find(qn("a:solidFill"))
                if sf is not None:
                    srgb = sf.find(qn("a:srgbClr"))
                    if srgb is not None and srgb.get("val"):
                        fill_rgb = _hex_to_rgba(srgb.get("val"))[:3]
                        draw.rectangle([cx, ry, cx + cw, ry + row_h], fill=fill_rgb)
                # Horizontal rules
                for side, y_line in (("lnT", ry), ("lnB", ry + row_h)):
                    ln = tc_pr.find(qn(f"a:{side}"))
                    if ln is not None:
                        ln_sf = ln.find(qn("a:solidFill"))
                        if ln_sf is not None:
                            srgb = ln_sf.find(qn("a:srgbClr"))
                            if srgb is not None and srgb.get("val"):
                                w_emu = int(ln.get("w", "12700"))
                                w_px = max(1, int(round((w_emu / 12700.0) * dpi / 72.0)))
                                col_rgb = _hex_to_rgba(srgb.get("val"))[:3]
                                draw.line([(cx, y_line), (cx + cw, y_line)], fill=col_rgb, width=w_px)

            pad_l = 0 if c_idx == 0 else 6
            _render_text_frame(
                draw,
                cell.text_frame,
                cx + pad_l,
                ry + 4,
                cw - pad_l - 6,
                max(8.0, row_h - 8),
                dpi,
                default_anchor=MSO_ANCHOR.MIDDLE,
            )
            cx += cw
        ry += row_h


def _draw_grid_overlay(img: Image.Image, grid: EditorialGrid, dpi: float) -> Image.Image:
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    band_fill = (14, 145, 195, 22)
    rail_line = (14, 145, 195, 90)
    row_line = (195, 55, 95, 70)
    label_font = _load_font("helvetica neue", True, max(10, int(round(9 * dpi / 72.0))))

    y_top = grid.spec.content_top * dpi
    y_bot = grid.spec.content_bottom * dpi
    for c in range(1, grid.spec.cols + 1):
        xl = grid.col_left(c) * dpi
        xr = grid.col_right(c) * dpi
        odraw.rectangle([xl, y_top, xr, y_bot], fill=band_fill)
        odraw.line([(xl, 0), (xl, img.height)], fill=rail_line, width=1)
        odraw.line([(xr, 0), (xr, img.height)], fill=rail_line, width=1)
        odraw.text((xl + 4, 4), f"C{c}", font=label_font, fill=(14, 120, 165, 190))

    for r in range(1, grid.spec.rows + 1):
        yt = grid.row_top(r) * dpi
        yb = grid.row_bottom(r) * dpi
        odraw.line([(0, yt), (img.width, yt)], fill=row_line, width=1)
        odraw.line([(0, yb), (img.width, yb)], fill=row_line, width=1)
        odraw.text((6, yt + 2), f"R{r}", font=label_font, fill=(175, 45, 85, 190))

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def render_with_pillow(
    pptx_path: Path,
    out_dir: Path,
    width_px: int = 1600,
    grid_overlay: bool = False,
) -> Tuple[List[Path], Path]:
    prs = Presentation(str(pptx_path))
    grid = EditorialGrid()
    dpi = width_px / grid.spec.slide_width
    height_px = int(round(grid.spec.slide_height * dpi))
    out_dir.mkdir(parents=True, exist_ok=True)

    rendered_paths: List[Path] = []
    slide_imgs: List[Image.Image] = []

    for idx, slide in enumerate(prs.slides, start=1):
        bg = _extract_slide_bg(slide)
        img = Image.new("RGB", (width_px, height_px), bg)
        draw = ImageDraw.Draw(img)

        for shape in slide.shapes:
            x = (shape.left / EMU_PER_INCH) * dpi
            y = (shape.top / EMU_PER_INCH) * dpi
            w = (shape.width / EMU_PER_INCH) * dpi
            h = (shape.height / EMU_PER_INCH) * dpi

            if shape.shape_type == MSO_SHAPE_TYPE.LINE:
                col = _extract_line_color(shape)
                lw_pt = shape.line.width.pt if shape.line.width is not None else 0.75
                lw_px = max(1, int(round(lw_pt * dpi / 72.0)))
                # Connectors span from (left, top) to (left+width, top+height)
                draw.line([(x, y), (x + w, y + h)], fill=col, width=lw_px)
                sp_pr = shape._element.find(qn("p:spPr"))
                ln_el = sp_pr.find(qn("a:ln")) if sp_pr is not None else None
                tail = ln_el.find(qn("a:tailEnd")) if ln_el is not None else None
                if tail is not None and tail.get("type") in ("triangle", "arrow", "stealth"):
                    dx, dy = w, h
                    dist = max(1e-6, math.hypot(dx, dy))
                    ux, uy = dx / dist, dy / dist
                    nx, ny = -uy, ux
                    ah_len = max(8.0, lw_px * 4.2)
                    ah_hw = max(4.5, lw_px * 2.4)
                    tip = (x + w, y + h)
                    b1 = (tip[0] - ux * ah_len + nx * ah_hw, tip[1] - uy * ah_len + ny * ah_hw)
                    b2 = (tip[0] - ux * ah_len - nx * ah_hw, tip[1] - uy * ah_len - ny * ah_hw)
                    draw.polygon([tip, b1, b2], fill=col)
            elif shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    blob = shape.image.blob
                    pic_im = Image.open(io.BytesIO(blob)).convert("RGBA")
                    pic_im = pic_im.resize((max(1, int(round(w))), max(1, int(round(h)))), Image.Resampling.LANCZOS)
                    img.paste(pic_im, (int(round(x)), int(round(y))), pic_im)
                except Exception:
                    draw.rectangle([x, y, x + w, y + h], outline=(180, 180, 180), width=2)
            elif shape.has_table:
                _draw_booktabs_table_preview(draw, shape, dpi)
            elif getattr(shape, "has_chart", False):
                # Render crisp visual schematic of native PowerPoint `<c:chart>` objects in Pillow roundtrip
                try:
                    ch = shape.chart
                    cats = [str(c) for c in ch.plots[0].categories]
                    vals = [float(v) for v in ch.series[0].values]
                    n_b = max(1, len(vals))
                    max_v = max((abs(v) for v in vals), default=1.0)
                    f_c = _load_font("Noto Sans CJK SC", False, max(10, int(round(10.5 * dpi / 72.0))))
                    f_cb = _load_font("Noto Sans CJK SC", True, max(11, int(round(11.5 * dpi / 72.0))))
                    px0, py0 = x + w * 0.08, y + h * 0.14
                    pw, ph = w * 0.84, h * 0.68
                    draw.line([(px0, py0 + ph), (px0 + pw, py0 + ph)], fill=(34, 37, 42), width=2)
                    slot = pw / n_b
                    bw = min(slot * 0.56, 72.0)
                    for bi, (cat, val) in enumerate(zip(cats, vals)):
                        cx = px0 + (bi + 0.5) * slot
                        bh = max(6.0, (abs(val) / (max_v * 1.15)) * ph)
                        col = (182, 188, 196)
                        try:
                            pt_rgb = ch.series[0].points[bi].format.fill.fore_color.rgb
                            if pt_rgb is not None:
                                col = (pt_rgb[0], pt_rgb[1], pt_rgb[2])
                        except Exception:
                            pass
                        draw.rectangle([cx - bw / 2, py0 + ph - bh, cx + bw / 2, py0 + ph], fill=col)
                        draw.text((cx - bw * 0.4, py0 + ph - bh - 18), f"{val:.2f}", fill=col, font=f_cb)
                        draw.text((cx - bw * 0.45, py0 + ph + 6), cat[:12], fill=(34, 37, 42), font=f_c)
                    draw.text((x + 6, y + 4), "[Native Editable PPTX Chart]", fill=(120, 126, 136), font=f_c)
                except Exception:
                    draw.rectangle([x, y, x + w, y + h], outline=(180, 180, 180), width=1)
            else:
                # Render crisp flat Gantt data bars & tiny milestone diamonds
                sp_pr = shape._element.find(qn("p:spPr"))
                if sp_pr is not None:
                    sf = sp_pr.find(qn("a:solidFill"))
                    pg = sp_pr.find(qn("a:prstGeom"))
                    prst = pg.get("prst") if pg is not None else "rect"
                    if sf is not None:
                        srgb = sf.find(qn("a:srgbClr"))
                        if srgb is not None and srgb.get("val"):
                            fill_rgb = _hex_to_rgba(srgb.get("val"))[:3]
                            if prst == "diamond":
                                pts = [
                                    (x + w / 2.0, y),
                                    (x + w, y + h / 2.0),
                                    (x + w / 2.0, y + h),
                                    (x, y + h / 2.0),
                                ]
                                draw.polygon(pts, fill=fill_rgb, outline=(250, 249, 246))
                            else:
                                draw.rectangle([x, y, x + w, y + h], fill=fill_rgb)
                    # Render crisp dashed or solid outline on unfilled placeholder frames (e.g. image_placeholder)
                    ln = sp_pr.find(qn("a:ln"))
                    if ln is not None:
                        ln_sf = ln.find(qn("a:solidFill"))
                        if ln_sf is not None:
                            ln_rgb_el = ln_sf.find(qn("a:srgbClr"))
                            if ln_rgb_el is not None and ln_rgb_el.get("val"):
                                o_col = _hex_to_rgba(ln_rgb_el.get("val"))[:3]
                                o_w = max(1, int(round((int(ln.get("w", "11430")) / 12700.0) * dpi / 72.0)))
                                dash_el = ln.find(qn("a:prstDash"))
                                is_dash = dash_el is not None and dash_el.get("val", "solid") != "solid"
                                if is_dash:
                                    dash_len, gap_len = max(6, int(8 * dpi / 120.0)), max(4, int(6 * dpi / 120.0))
                                    step = dash_len + gap_len
                                    # Top & bottom dashed edges
                                    px_i = x
                                    while px_i < x + w:
                                        x_end = min(x + w, px_i + dash_len)
                                        draw.line([(px_i, y), (x_end, y)], fill=o_col, width=o_w)
                                        draw.line([(px_i, y + h), (x_end, y + h)], fill=o_col, width=o_w)
                                        px_i += step
                                    # Left & right dashed edges
                                    py_i = y
                                    while py_i < y + h:
                                        y_end = min(y + h, py_i + dash_len)
                                        draw.line([(x, py_i), (x, y_end)], fill=o_col, width=o_w)
                                        draw.line([(x + w, py_i), (x + w, y_end)], fill=o_col, width=o_w)
                                        py_i += step
                                else:
                                    draw.rectangle([x, y, x + w, y + h], outline=o_col, width=o_w)
                if shape.has_text_frame:
                    _render_text_frame(draw, shape.text_frame, x, y, w, h, dpi)

        if grid_overlay:
            img = _draw_grid_overlay(img, grid, dpi)

        out_p = out_dir / f"slide_{idx:02d}.png"
        img.save(out_p)
        rendered_paths.append(out_p)
        slide_imgs.append(img)

    # Assemble 3-column editorial contact sheet
    sheet_path = out_dir / "contact_sheet.png"
    cols = min(3, max(1, len(slide_imgs)))
    rows = math.ceil(len(slide_imgs) / cols) if slide_imgs else 1
    thumb_w = 560
    thumb_h = int(round(thumb_w * height_px / width_px))
    pad = 24
    sheet = Image.new("RGB", (cols * thumb_w + (cols + 1) * pad, rows * thumb_h + (rows + 1) * pad), (235, 233, 228))
    sdraw = ImageDraw.Draw(sheet)
    for i, simg in enumerate(slide_imgs):
        r = i // cols
        c = i % cols
        tx = pad + c * (thumb_w + pad)
        ty = pad + r * (thumb_h + pad)
        thumb = simg.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (tx, ty))
        sdraw.rectangle([tx, ty, tx + thumb_w, ty + thumb_h], outline=(190, 186, 178), width=1)
    sheet.save(sheet_path)
    return rendered_paths, sheet_path


def render_with_libreoffice(pptx_path: Path, out_dir: Path) -> List[Path]:
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        raise RuntimeError("LibreOffice ('soffice') and 'pdftoppm' are required for --backend libreoffice.")
    out_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", td, str(pptx_path)], check=True)
        pdf_path = Path(td) / f"{pptx_path.stem}.pdf"
        prefix = str(out_dir / "slide")
        subprocess.run([pdftoppm, "-png", "-r", "150", str(pdf_path), prefix], check=True)
    return sorted(out_dir.glob("slide-*.png"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Render visual PNG slide proofs and contact sheet from .pptx.")
    parser.add_argument("pptx_path", type=Path, help="Input .pptx file")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directory for output PNGs")
    parser.add_argument("--width", type=int, default=1600, help="Slide preview width in pixels (Pillow backend)")
    parser.add_argument("--grid-overlay", action="store_true", help="Overlay 12x8 editorial grid rails")
    parser.add_argument("--backend", choices=["pillow", "libreoffice"], default="pillow")
    args = parser.parse_args()

    if args.backend == "libreoffice":
        paths = render_with_libreoffice(args.pptx_path, args.out_dir)
        print(f"[OK] Rendered {len(paths)} slide(s) via LibreOffice -> {args.out_dir}")
    else:
        paths, sheet = render_with_pillow(
            args.pptx_path, args.out_dir, width_px=args.width, grid_overlay=args.grid_overlay
        )
        print(
            f"[OK] Rendered {len(paths)} slide proof(s) + contact sheet -> {sheet} "
            f"(grid_overlay={args.grid_overlay})"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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

from design_tokens import (
    PALETTE_FAMILIES,
    PALETTE_LABELS_ZH,
    PALETTES,
    Palette,
    hex_to_rgb,
    resolve_palette_name,
)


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


def _load_bilingual_font(sz: int, bold: bool = False, serif: bool = False, cjk: bool = False) -> ImageFont.ImageFont:
    """Load crisp free/system Latin or CJK font without tofu boxes."""
    import matplotlib

    mpl_ttf = Path(matplotlib.get_data_path()) / "fonts/ttf"
    if cjk:
        cands = [
            (str(Path.home() / ("Library/Fonts/NotoSansCJKsc-Bold.otf" if bold else "Library/Fonts/NotoSansCJKsc-Regular.otf")), 0),
            (str(Path.home() / ("Library/Fonts/SourceHanSansSC-Bold.otf" if bold else "Library/Fonts/SourceHanSansSC-Regular.otf")), 0),
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2 if bold else 0),
            ("/System/Library/Fonts/STHeiti Medium.ttc" if bold else "/System/Library/Fonts/STHeiti Light.ttc", 0),
            ("/System/Library/Fonts/PingFang.ttc", 8 if bold else 0),
        ]
    elif serif:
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


def _auto_ink(rgb: Tuple[int, int, int]) -> Tuple[int, int, int]:
    lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return (248, 248, 248) if lum < 140 else (28, 30, 34)


def render_palette_families_catalog(out_path: Path) -> Path:
    """
    Render a 16:9 (2560x1440, 192 DPI) palette-families reference plate strictly dogfooding
    ALL 6 rules of `clean-academic-pptx` on `grid_engine.EditorialGrid()`:
      - R01: Pure #FFFFFF canvas, zero top header chrome, zero cards/shadows, bold `注：` + folio `01` only.
      - R02: Zero horizontal title underline, zero 3-column summary banner, Booktabs hairlines only.
      - R03: Exact 12x8 grid (`R1` centered title, `R2.5` start, `2g = 0.40 in` split channel, `R5.5` lower rail).
      - R04: Locked `editorial_monograph` single-palette chrome (`#22252A` + `#C43A32` + neutrals);
             only the literal swatch specimens display each palette's colors.
      - R05: Zero content subtitle; compact open Booktabs canvas-mode block under Family 04 for balance.
      - R06: Strict ST-06 clean punctuation (zero slashes, pipes, arrows, dashes, or semicolons).
    """
    from grid_engine import EditorialGrid

    grid = EditorialGrid()
    dpi = 192.0
    w = int(round(grid.spec.slide_width * dpi))   # 2560 (exact 16:9)
    h = int(round(grid.spec.slide_height * dpi))  # 1440 (exact 16:9)

    def px(inches: float) -> int:
        return int(round(inches * dpi))

    # Locked editorial chrome strictly from `editorial_monograph` (Rule 04)
    chrome = PALETTES["editorial_monograph"]
    pri_rgb = hex_to_rgb(chrome.primary)    # #22252A
    acc_rgb = hex_to_rgb(chrome.accent)     # #C43A32
    ink_rgb = hex_to_rgb(chrome.ink)        # #22252A
    mut_rgb = hex_to_rgb(chrome.muted)      # #626873
    hair_rgb = hex_to_rgb(chrome.hairline)  # #DDE1E6
    tint_rgb = hex_to_rgb(chrome.table_tint)  # #F2F4F7

    img = Image.new("RGB", (w, h), hex_to_rgb(chrome.paper))
    draw = ImageDraw.Draw(img)

    # <= 2 Font Families (CJK Sans Bold/Regular + PT Sans)
    f_title = _load_bilingual_font(56, bold=True, cjk=True)
    f_num = _load_bilingual_font(30, bold=True, serif=False, cjk=False)
    f_fam = _load_bilingual_font(30, bold=True, cjk=True)
    f_desc = _load_bilingual_font(18, bold=False, cjk=True)
    f_th = _load_bilingual_font(16, bold=True, cjk=True)
    f_pid = _load_bilingual_font(19, bold=True, cjk=False)
    f_pzh = _load_bilingual_font(16, bold=False, cjk=True)
    f_hex = _load_bilingual_font(14, bold=True, cjk=False)
    f_wcag = _load_bilingual_font(14, bold=False, cjk=False)
    f_foot_b = _load_bilingual_font(20, bold=True, cjk=True)
    f_foot = _load_bilingual_font(20, bold=False, cjk=True)
    f_folio = _load_bilingual_font(21, bold=False, cjk=False)

    # 1. R1 Centered Main Title (C1..C12, ZERO top kicker, ZERO subtitle, ZERO title underline!)
    c1_x = px(grid.col_left(1))
    c12_r = px(grid.col_right(12))
    r1_mid = px((grid.row_top(1) + grid.row_bottom(1)) * 0.50)
    title_str = "配色体系：四大精选色系与十九套出版级色板"
    tb_t = draw.textbbox((0, 0), title_str, font=f_title)
    draw.text((c1_x, r1_mid - (tb_t[3] - tb_t[1]) // 2 - tb_t[1]), title_str, font=f_title, fill=pri_rgb)

    # 2. Exact 12x8 Grid 2x2 Halves with 2g = 0.40 in Center Breathing Channel (C1..C6 vs C7..C12)
    half_gutter_in = grid.spec.col_gutter * 0.50  # adds 0.10 in each side onto existing 0.20 in gutter = 0.40 in (2g)!
    left_x0 = c1_x
    left_x1 = px(grid.col_right(6) - half_gutter_in)
    right_x0 = px(grid.col_left(7) + half_gutter_in)
    right_x1 = c12_r
    panel_w = left_x1 - left_x0  # 1114 px on both sides!

    y_row_top = px(grid.row_mid(2))   # R2.5 exact content-start rail (1.634 in -> 314 px)
    y_row_bot = px(grid.row_mid(5))   # R5.5 exact lower-half rail (4.053 in -> 778 px)

    # Clean ST-06 punctuation family metadata (zero slashes, pipes, dashes, or semicolons)
    fam_specs = [
        ("01", "minimalist_monochrome", left_x0, y_row_top, "纯白画廊底，适用现代经管实证、数据叙事与工程答辩"),
        ("02", "classic_academic", right_x0, y_row_top, "纯白权威底，适用顶刊论文研讨、学位答辩与基金申报"),
        ("03", "botanical_archival", left_x0, y_row_bot, "纯白或暖纸底，适用双碳气候、生命科学与人文建筑"),
        ("04", "tonal_azure", right_x0, y_row_bot, "亚麻浅雾底，内置六级同色阶梯，适用高定战略简报"),
    ]

    # Column geometry inside panel_w (~1114 px)
    c_id_x = 0
    c_pri_x, c_pri_w = 342, 134
    c_acc_x, c_acc_w = 486, 134
    c_lad_x, c_lad_w = 630, 158
    c_pap_x, c_pap_w = 798, 114
    c_drk_x, c_drk_w = 922, 100
    c_wcg_x = 1032

    row_h = 65
    sw_h = 40

    for num_str, fam_id, x0, y0, desc_zh in fam_specs:
        fam = PALETTE_FAMILIES[fam_id]

        # Open editorial family header (Rule 04: Accent ordinal + Primary heading, ZERO thick colored card bars)
        draw.text((x0, y0), num_str, font=f_num, fill=acc_rgb)
        draw.text((x0 + 48, y0 - 2), fam.name_zh, font=f_fam, fill=pri_rgb)
        tb_f = draw.textbbox((x0 + 48, y0 - 2), fam.name_zh, font=f_fam)
        draw.text((tb_f[2] + 16, y0 + 8), fam.id, font=f_pid, fill=mut_rgb)
        draw.text((x0, y0 + 38), desc_zh, font=f_desc, fill=mut_rgb)

        # Booktabs Table Header (top rule 2px Primary, midrule 1px Primary, zero vertical borders!)
        hy = y0 + 68
        draw.line([(x0, hy), (x0 + panel_w, hy)], fill=pri_rgb, width=2)
        draw.line([(x0, hy + 30), (x0 + panel_w, hy + 30)], fill=pri_rgb, width=1)
        for hx_off, hlabel in (
            (c_id_x + 4, "色板标识"),
            (c_pri_x + 2, "主色"),
            (c_acc_x + 2, "强调色"),
            (c_lad_x + 2, "同色阶梯"),
            (c_pap_x + 2, "底色"),
            (c_drk_x + 2, "暗底"),
            (c_wcg_x, "对比度"),
        ):
            draw.text((x0 + hx_off, hy + 6), hlabel, font=f_th, fill=pri_rgb)

        for idx_p, pid in enumerate(fam.palettes):
            pal = PALETTES[pid]
            is_hero = pid == fam.default_palette
            ry = hy + 32 + idx_p * row_h

            # Subtle neutral tint ONLY on default flagship row (standard Booktabs focal row tint)
            if is_hero:
                draw.rectangle([x0, ry, x0 + panel_w, ry + row_h - 1], fill=tint_rgb)
            if idx_p < len(fam.palettes) - 1:
                draw.line([(x0, ry + row_h - 1), (x0 + panel_w, ry + row_h - 1)], fill=hair_rgb, width=1)

            # Palette ID + concise Chinese name
            ty = ry + 9
            if is_hero:
                draw.text((x0 + 4, ty), "★", font=f_pzh, fill=acc_rgb)
                draw.text((x0 + 26, ty - 1), pid, font=f_pid, fill=pri_rgb)
                draw.text((x0 + 26, ty + 24), PALETTE_LABELS_ZH.get(pid, ""), font=f_pzh, fill=mut_rgb)
            else:
                draw.text((x0 + 6, ty - 1), pid, font=f_pid, fill=ink_rgb)
                draw.text((x0 + 6, ty + 24), PALETTE_LABELS_ZH.get(pid, ""), font=f_pzh, fill=mut_rgb)

            sy0 = ry + (row_h - sw_h) // 2
            sy1 = sy0 + sw_h

            # Swatch 1: Primary
            p_rgb = hex_to_rgb(pal.primary)
            draw.rectangle([x0 + c_pri_x, sy0, x0 + c_pri_x + c_pri_w, sy1], fill=p_rgb)
            tb = draw.textbbox((0, 0), pal.primary, font=f_hex)
            draw.text(
                (x0 + c_pri_x + (c_pri_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - tb[1]),
                pal.primary,
                font=f_hex,
                fill=_auto_ink(p_rgb),
            )

            # Swatch 2: Accent
            a_rgb = hex_to_rgb(pal.accent)
            draw.rectangle([x0 + c_acc_x, sy0, x0 + c_acc_x + c_acc_w, sy1], fill=a_rgb)
            tb = draw.textbbox((0, 0), pal.accent, font=f_hex)
            draw.text(
                (x0 + c_acc_x + (c_acc_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - tb[1]),
                pal.accent,
                font=f_hex,
                fill=_auto_ink(a_rgb),
            )

            # Swatch 3: Tonal Ladder (chart_ramp or 4-step Rule 04 entity ladder)
            ladder = pal.chart_ramp if pal.chart_ramp else pal.get_entity_colors()
            step_w = c_lad_w / len(ladder)
            for li, lhex in enumerate(ladder):
                lx0 = int(round(x0 + c_lad_x + li * step_w))
                lx1 = int(round(x0 + c_lad_x + (li + 1) * step_w))
                draw.rectangle([lx0, sy0, lx1, sy1], fill=hex_to_rgb(lhex))
            draw.rectangle([x0 + c_lad_x, sy0, x0 + c_lad_x + c_lad_w, sy1], outline=hair_rgb, width=1)

            # Swatch 4: Paper Ground
            bg_rgb = hex_to_rgb(pal.paper)
            draw.rectangle([x0 + c_pap_x, sy0, x0 + c_pap_x + c_pap_w, sy1], fill=bg_rgb, outline=(196, 202, 210), width=1)
            tb = draw.textbbox((0, 0), pal.paper, font=f_hex)
            draw.text(
                (x0 + c_pap_x + (c_pap_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - tb[1]),
                pal.paper,
                font=f_hex,
                fill=_auto_ink(bg_rgb),
            )

            # Swatch 5: Dark Anchor + slim bottom dark_accent indicator
            dk_hex = pal.dark_canvas or pal.primary
            dk_acc = pal.dark_accent or pal.accent
            dk_rgb = hex_to_rgb(dk_hex)
            draw.rectangle([x0 + c_drk_x, sy0, x0 + c_drk_x + c_drk_w, sy1], fill=dk_rgb)
            draw.rectangle([x0 + c_drk_x, sy1 - 4, x0 + c_drk_x + c_drk_w, sy1], fill=hex_to_rgb(dk_acc))
            tb = draw.textbbox((0, 0), dk_hex, font=f_hex)
            draw.text(
                (x0 + c_drk_x + (c_drk_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - 4 - (tb[3] - tb[1])) // 2 - tb[1]),
                dk_hex,
                font=f_hex,
                fill=_auto_ink(dk_rgb),
            )

            # WCAG contrast values (leading-zero safe)
            ratios = pal.check_wcag_legibility()
            draw.text((x0 + c_wcg_x, sy0 + 3), f"{ratios['primary_on_paper']:.1f}:1", font=f_wcag, fill=ink_rgb)
            draw.text((x0 + c_wcg_x, sy0 + 21), f"{ratios['accent_on_paper']:.1f}:1", font=f_wcag, fill=mut_rgb)

        # Booktabs closing rule (2px Primary)
        end_y = hy + 32 + len(fam.palettes) * row_h
        draw.line([(x0, end_y), (x0 + panel_w, end_y)], fill=pri_rgb, width=2)

        # Compact open Booktabs Canvas-Modes table beneath Family 04, bottom-rule locked ±0 px to Family 03!
        if fam_id == "tonal_azure":
            target_bot = hy + 32 + 6 * row_h  # Exact bottom-rule Y of 6-row Family 03!
            m_rh = 24
            m_hdr = 24
            m_top = target_bot - (m_hdr + 3 * m_rh)
            my = m_top - 22
            draw.text((x0, my), "底面模式与搭配规范", font=f_th, fill=acc_rgb)
            draw.line([(x0, m_top), (x0 + panel_w, m_top)], fill=pri_rgb, width=2)
            draw.line([(x0, m_top + m_hdr), (x0 + panel_w, m_top + m_hdr)], fill=pri_rgb, width=1)
            for mx_off, mlbl in ((4, "底面模式"), (220, "参数设置"), (560, "适用说明")):
                draw.text((x0 + mx_off, m_top + 4), mlbl, font=f_th, fill=pri_rgb)
            mode_rows = [
                ("纯白画廊底", "backdrop_mode: solid", "默认纯白画布，投影对比度最高。"),
                ("馆藏棉纸底", "backdrop_mode: paper_grain", "单色微细纹理，适配暖纸馆藏色卡。"),
                ("深色锚点页", "dark_canvas: true", "封面、章节或侧栏采用暗底，正文回亮底。"),
            ]
            f_mode = _load_bilingual_font(15, bold=False, cjk=True)
            for mi, (m_name, m_arg, m_note) in enumerate(mode_rows):
                mry = m_top + m_hdr + mi * m_rh
                if mi < len(mode_rows) - 1:
                    draw.line([(x0, mry + m_rh - 1), (x0 + panel_w, mry + m_rh - 1)], fill=hair_rgb, width=1)
                draw.text((x0 + 4, mry + 4), m_name, font=f_mode, fill=pri_rgb)
                draw.text((x0 + 220, mry + 5), m_arg, font=f_hex, fill=ink_rgb)
                draw.text((x0 + 560, mry + 4), m_note, font=f_mode, fill=mut_rgb)
            draw.line([(x0, target_bot), (x0 + panel_w, target_bot)], fill=pri_rgb, width=2)

    # 3. Clean Footer Chrome ONLY (Rule 01): bold `注：` at C1 bottom-left + folio `01` at C12 bottom-right
    fy = px(grid.spec.footer_top)
    prefix = "注："
    body_note = "全套幻灯片锁定单一主色阶梯与唯一强调色，支持直接传入色系标识或具体色板标识，星标表示该色系默认旗舰。"
    draw.text((c1_x, fy), prefix, font=f_foot_b, fill=pri_rgb)
    tb_p = draw.textbbox((c1_x, fy), prefix, font=f_foot_b)
    draw.text((tb_p[2] + 4, fy), body_note, font=f_foot, fill=mut_rgb)
    folio_txt = "01"
    tb_f0 = draw.textbbox((0, 0), folio_txt, font=f_folio)
    draw.text((c12_r - (tb_f0[2] - tb_f0[0]), fy), folio_txt, font=f_folio, fill=mut_rgb)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate matched editorial paper backdrops or color-family catalogs.")
    parser.add_argument("--catalog", type=Path, default=None, help="Output path for 10-palette nature/fashion color-card swatch PNG")
    parser.add_argument("--families-catalog", type=Path, default=None, help="Output path for full 4-Family x 19-Palette visual selector PNG")
    parser.add_argument("--palette", default="lotus_nocturne", help="Palette preset ID or Color Family ID")
    parser.add_argument("--dark", action="store_true", help="Generate dark cover matte backdrop instead of paper backdrop")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output backdrop PNG path")
    args = parser.parse_args()

    if args.families_catalog:
        render_palette_families_catalog(args.families_catalog)
        print(f"[OK] Rendered 4-Family x 19-Palette selector catalog -> {args.families_catalog}")
        return 0

    if args.catalog:
        render_color_card_catalog(args.catalog)
        print(f"[OK] Rendered color-card catalog -> {args.catalog}")
        return 0

    resolved_pal = resolve_palette_name(args.palette)
    pal = PALETTES[resolved_pal]
    target_hex = (pal.dark_canvas or pal.primary) if args.dark else pal.paper
    out = args.output or Path(f"{resolved_pal}_{'dark' if args.dark else 'paper'}.png")
    generate_archival_paper_backdrop(target_hex, out)
    print(f"[OK] Generated archival backdrop ({resolved_pal}, {target_hex}) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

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
    Render a publication-grade 2400x1580 visual selector board grouping ALL 19 WCAG palettes
    into 4 Curated Color Families (plus 3 Canvas Surface Modes) strictly adhering to Rules 01-04.
    """
    w, h = 2400, 1580
    img = Image.new("RGB", (w, h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    f_kicker = _load_bilingual_font(15, bold=True, serif=False, cjk=False)
    f_title_zh = _load_bilingual_font(36, bold=True, cjk=True)
    f_sub_zh = _load_bilingual_font(18, bold=False, cjk=True)
    f_fam_num = _load_bilingual_font(26, bold=True, serif=True, cjk=False)
    f_fam_zh = _load_bilingual_font(24, bold=True, cjk=True)
    f_fam_en = _load_bilingual_font(17, bold=False, cjk=False)
    f_meta_zh = _load_bilingual_font(15, bold=False, cjk=True)
    f_col_hdr = _load_bilingual_font(13, bold=True, cjk=True)
    f_pal_id = _load_bilingual_font(16, bold=True, cjk=False)
    f_pal_zh = _load_bilingual_font(14, bold=False, cjk=True)
    f_hex = _load_bilingual_font(13, bold=True, cjk=False)
    f_wcag = _load_bilingual_font(12, bold=False, cjk=False)
    f_foot_t = _load_bilingual_font(16, bold=True, cjk=True)
    f_foot_b = _load_bilingual_font(14, bold=False, cjk=True)

    ink = (28, 30, 34)
    muted = (92, 99, 110)
    hairline = (216, 220, 226)
    soft_hdr = (245, 247, 250)

    pad_x = 76
    # Header band
    draw.text((pad_x, 42), "CLEAN ACADEMIC PPTX  ·  STRICT RULE 04 SINGLE-PALETTE ARCHITECTURE", font=f_kicker, fill=(140, 146, 156))
    draw.text((pad_x, 68), "四大精选配色系与十九套出版级色板  ·  Four Curated Color Families", font=f_title_zh, fill=ink)
    draw.text(
        (pad_x, 120),
        "全套严格锁定 1 主色阶梯 + 1 焦点强调色 + 中性色（零彩虹混色）  ·  支持直接指定色系 ID（自动匹配 ★ 旗舰）或任一具体色板 ID",
        font=f_sub_zh,
        fill=muted,
    )
    draw.line([(pad_x, 160), (w - pad_x, 160)], fill=hairline, width=2)

    fam_order = [
        ("01", "minimalist_monochrome", 0, 0),
        ("02", "classic_academic", 1, 0),
        ("03", "botanical_archival", 0, 1),
        ("04", "tonal_azure", 1, 1),
    ]
    gap_x = 72
    panel_w = (w - 2 * pad_x - gap_x) // 2  # 1088px
    row_tops = [184, 780]
    row_heights = [566, 624]

    # Column geometry inside panel_w = 1088
    c_id_x = 0
    c_pri_x, c_pri_w = 342, 138
    c_acc_x, c_acc_w = 490, 138
    c_lad_x, c_lad_w = 638, 156
    c_pap_x, c_pap_w = 804, 108
    c_drk_x, c_drk_w = 922, 92
    c_wcg_x = 1022

    for num_str, fam_id, col_i, row_i in fam_order:
        fam = PALETTE_FAMILIES[fam_id]
        hero = PALETTES[fam.default_palette]
        x0 = pad_x + col_i * (panel_w + gap_x)
        y0 = row_tops[row_i]
        pri_rgb = hex_to_rgb(hero.primary)
        acc_rgb = hex_to_rgb(hero.accent)

        # Architectural top rule (3px) in hero Primary + short 96px Accent anchor segment
        draw.rectangle([x0, y0, x0 + panel_w, y0 + 3], fill=pri_rgb)
        draw.rectangle([x0, y0, x0 + 96, y0 + 3], fill=acc_rgb)

        # Family Title Line
        draw.text((x0, y0 + 16), num_str, font=f_fam_num, fill=acc_rgb)
        draw.text((x0 + 46, y0 + 16), fam.name_zh, font=f_fam_zh, fill=pri_rgb)
        zh_bbox = draw.textbbox((x0 + 46, y0 + 16), fam.name_zh, font=f_fam_zh)
        draw.text((zh_bbox[2] + 14, y0 + 23), f"·  {fam.name_en}", font=f_fam_en, fill=muted)

        # Family ID & Best-For line
        draw.text(
            (x0, y0 + 54),
            f"色系 ID：{fam.id}   |   默认底面：{fam.canvas_mode_zh}",
            font=f_meta_zh,
            fill=ink,
        )
        draw.text(
            (x0, y0 + 78),
            f"适用场景：{fam.best_for_zh}",
            font=f_meta_zh,
            fill=muted,
        )

        # Table Column Header Band
        hy = y0 + 108
        draw.rectangle([x0, hy, x0 + panel_w, hy + 28], fill=soft_hdr)
        draw.line([(x0, hy), (x0 + panel_w, hy)], fill=pri_rgb, width=1)
        draw.line([(x0, hy + 28), (x0 + panel_w, hy + 28)], fill=hairline, width=1)
        for hx_off, hlabel in (
            (c_id_x + 6, "色板 ID / 中文释义（★ 默认旗舰）"),
            (c_pri_x + 4, "Primary 主色"),
            (c_acc_x + 4, "Accent 强调色"),
            (c_lad_x + 4, "Tonal 同色阶梯"),
            (c_pap_x + 4, "Paper 底色"),
            (c_drk_x + 4, "Dark 暗底"),
            (c_wcg_x, "WCAG"),
        ):
            draw.text((x0 + hx_off, hy + 6), hlabel, font=f_col_hdr, fill=muted)

        # Palette rows
        n_pals = len(fam.palettes)
        avail_h = row_heights[row_i] - 142
        row_h = min(84, avail_h // max(n_pals, 1))
        sw_h = min(46, row_h - 20)

        for idx_p, pid in enumerate(fam.palettes):
            pal = PALETTES[pid]
            is_hero = pid == fam.default_palette
            ry = hy + 30 + idx_p * row_h

            # Subtle wash ONLY behind hero row (Rule 01: flat hairline table row, never rounded cards)
            if is_hero:
                draw.rectangle([x0, ry, x0 + panel_w, ry + row_h - 1], fill=(250, 251, 253))
            draw.line([(x0, ry + row_h - 1), (x0 + panel_w, ry + row_h - 1)], fill=(235, 238, 242), width=1)

            # Label column
            id_y = ry + (row_h - 42) // 2
            if is_hero:
                draw.text((x0 + 6, id_y), "★", font=f_pal_zh, fill=hex_to_rgb(pal.accent))
                draw.text((x0 + 26, id_y), pid, font=f_pal_id, fill=hex_to_rgb(pal.primary))
            else:
                draw.text((x0 + 10, id_y), pid, font=f_pal_id, fill=ink)
            zh_lbl = PALETTE_LABELS_ZH.get(pid, "")
            draw.text((x0 + (26 if is_hero else 10), id_y + 23), zh_lbl, font=f_pal_zh, fill=muted)

            sy0 = ry + (row_h - sw_h) // 2
            sy1 = sy0 + sw_h

            # Primary swatch
            p_rgb = hex_to_rgb(pal.primary)
            draw.rectangle([x0 + c_pri_x, sy0, x0 + c_pri_x + c_pri_w, sy1], fill=p_rgb)
            tb = draw.textbbox((0, 0), pal.primary, font=f_hex)
            draw.text(
                (x0 + c_pri_x + (c_pri_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - 1),
                pal.primary,
                font=f_hex,
                fill=_auto_ink(p_rgb),
            )

            # Accent swatch
            a_rgb = hex_to_rgb(pal.accent)
            draw.rectangle([x0 + c_acc_x, sy0, x0 + c_acc_x + c_acc_w, sy1], fill=a_rgb)
            tb = draw.textbbox((0, 0), pal.accent, font=f_hex)
            draw.text(
                (x0 + c_acc_x + (c_acc_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - 1),
                pal.accent,
                font=f_hex,
                fill=_auto_ink(a_rgb),
            )

            # Tonal Ladder (chart_ramp if present, else 4-step Rule 04 entity tonal ladder)
            ladder = pal.chart_ramp if pal.chart_ramp else pal.get_entity_colors()
            step_w = c_lad_w / len(ladder)
            for li, lhex in enumerate(ladder):
                lx0 = int(round(x0 + c_lad_x + li * step_w))
                lx1 = int(round(x0 + c_lad_x + (li + 1) * step_w))
                draw.rectangle([lx0, sy0, lx1, sy1], fill=hex_to_rgb(lhex))
            draw.rectangle([x0 + c_lad_x, sy0, x0 + c_lad_x + c_lad_w, sy1], outline=hairline, width=1)

            # Paper swatch (with crisp border so #FFFFFF stands out sharply)
            bg_rgb = hex_to_rgb(pal.paper)
            draw.rectangle([x0 + c_pap_x, sy0, x0 + c_pap_x + c_pap_w, sy1], fill=bg_rgb, outline=(196, 202, 210), width=1)
            tb = draw.textbbox((0, 0), pal.paper, font=f_hex)
            draw.text(
                (x0 + c_pap_x + (c_pap_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - (tb[3] - tb[1])) // 2 - 1),
                pal.paper,
                font=f_hex,
                fill=_auto_ink(bg_rgb),
            )

            # Dark anchor swatch (dark_canvas or primary) + slim accent bar along bottom 5px
            dk_hex = pal.dark_canvas or pal.primary
            dk_acc = pal.dark_accent or pal.accent
            dk_rgb = hex_to_rgb(dk_hex)
            draw.rectangle([x0 + c_drk_x, sy0, x0 + c_drk_x + c_drk_w, sy1], fill=dk_rgb)
            draw.rectangle([x0 + c_drk_x, sy1 - 5, x0 + c_drk_x + c_drk_w, sy1], fill=hex_to_rgb(dk_acc))
            tb = draw.textbbox((0, 0), dk_hex, font=f_hex)
            draw.text(
                (x0 + c_drk_x + (c_drk_w - (tb[2] - tb[0])) // 2, sy0 + (sw_h - 5 - (tb[3] - tb[1])) // 2 - 1),
                dk_hex,
                font=f_hex,
                fill=_auto_ink(dk_rgb),
            )

            # WCAG contrast ratios (Primary / Accent on Paper)
            ratios = pal.check_wcag_legibility()
            draw.text((x0 + c_wcg_x, sy0 + 4), f"P {ratios['primary_on_paper']:.1f}:1", font=f_wcag, fill=ink)
            draw.text((x0 + c_wcg_x, sy0 + 23), f"A {ratios['accent_on_paper']:.1f}:1", font=f_wcag, fill=muted)

        # Crisp bottom closing rule under each family's table (Booktabs style)
        end_y = hy + 30 + n_pals * row_h
        draw.line([(x0, end_y), (x0 + panel_w, end_y)], fill=pri_rgb, width=1)

        # Optical balance beneath Family 04 (4 rows vs Family 03's 6 rows): crisp 70-25-5 proportion bar
        if fam_id == "tonal_azure":
            by = end_y + 28
            draw.text(
                (x0, by),
                "国际编辑配色比例律 · 70-25-5 Visual Balance Rule (Strict Rule 04)",
                font=f_foot_t,
                fill=pri_rgb,
            )
            bar_y0, bar_y1 = by + 30, by + 64
            w70 = int(round(panel_w * 0.70))
            w25 = int(round(panel_w * 0.25))
            w05 = panel_w - w70 - w25
            draw.rectangle([x0, bar_y0, x0 + w70, bar_y1], fill=hex_to_rgb(hero.paper), outline=(196, 202, 210), width=1)
            draw.rectangle([x0 + w70, bar_y0, x0 + w70 + w25, bar_y1], fill=pri_rgb)
            draw.rectangle([x0 + w70 + w25, bar_y0, x0 + panel_w, bar_y1], fill=acc_rgb)
            draw.text((x0 + 14, bar_y0 + 9), "70% 开放呼吸底色（Paper / Whitespace）", font=f_pal_zh, fill=ink)
            draw.text((x0 + w70 + 12, bar_y0 + 9), "25% 主色结构与数据", font=f_pal_zh, fill=_auto_ink(pri_rgb))
            draw.text((x0 + w70 + w25 + 10, bar_y0 + 9), "5%", font=f_hex, fill=_auto_ink(acc_rgb))
            draw.text(
                (x0, bar_y1 + 14),
                "一键切换色系命令：python3 scripts/run_strict_pipeline.py deck.json -o out.pptx --palette tonal_azure",
                font=f_meta_zh,
                fill=muted,
            )

    # Bottom Strip: 3 Canvas Surface Modes (三种底色与明暗搭配模式)
    fy = 1430
    draw.line([(pad_x, fy), (w - pad_x, fy)], fill=hairline, width=2)
    modes = [
        (
            "底图模式 A · 纯白画廊底（默认）",
            "backdrop_mode: \"solid\"",
            "纯白 #FFFFFF 高对比画布，投影清晰锐利，适配绝大多数答辩与数据叙事。",
        ),
        (
            "底图模式 B · 馆藏暖纸肌理底",
            "backdrop_mode: \"paper_grain\"",
            "叠加单色微细棉纸肌理（零渐变），专配自然森系与暖纸馆藏色板。",
        ),
        (
            "底图模式 C · 深色扉页与侧栏锚点",
            "dark_canvas: true  |  divider: \"sidebar_solid\"",
            "封面、章节页或 1–2 页核心锚点采用暗底，正文回归亮底，形成视觉张力。",
        ),
    ]
    col3_w = (w - 2 * pad_x) // 3
    for mi, (mt, mcode, mb) in enumerate(modes):
        mx = pad_x + mi * col3_w
        if mi > 0:
            draw.line([(mx - 18, fy + 18), (mx - 18, h - 26)], fill=hairline, width=1)
        tx = mx + (10 if mi > 0 else 0)
        draw.text((tx, fy + 20), mt, font=f_foot_t, fill=ink)
        draw.text((tx, fy + 50), mcode, font=f_pal_id, fill=(58, 66, 78))
        draw.text((tx, fy + 78), mb, font=f_foot_b, fill=muted)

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

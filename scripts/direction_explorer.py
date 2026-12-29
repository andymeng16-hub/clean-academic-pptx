#!/usr/bin/env python3
"""
Stage 2 · 3-Direction Visual Taste Board Explorer (scripts/direction_explorer.py)

Breaks "single default aesthetic face" by rendering 2 representative slides from the user's
real `deck.json` (Cover + 1 Key Empirical/Logic Slide) across 3 genuinely contrasting
academic visual directions side-by-side into `direction_board.png`, prioritizing fresh
palette families from `AppearanceLedger` so the presenter picks A / B / C in 5 seconds
before compiling the full presentation!
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from asset_intake import AppearanceLedger  # noqa: E402
from design_tokens import PALETTE_FAMILIES, PALETTES  # noqa: E402

DIRECTION_CATALOG: Dict[str, Dict[str, str]] = {
    "minimalist_monochrome": {
        "label_en": "Direction A · Minimalist Gallery",
        "label_zh": "极简画廊炭灰系（纯白底 · 现代无衬线）",
        "palette": "editorial_monograph",
        "font_pairing": "clean_sans",
        "backdrop_mode": "solid",
    },
    "classic_academic": {
        "label_en": "Direction B · Classic Academic Authority",
        "label_zh": "经典学院蓝红系（纯白底 · 出版衬线）",
        "palette": "oxford_editorial",
        "font_pairing": "editorial_serif_sans",
        "backdrop_mode": "solid",
    },
    "botanical_archival": {
        "label_en": "Direction C · Archival Monograph",
        "label_zh": "馆藏森系暖纸风（编辑衬线 · 雅致墨绿）",
        "palette": "botanical_archive",
        "font_pairing": "editorial_serif_sans",
        "backdrop_mode": "solid",
    },
    "tonal_azure": {
        "label_en": "Direction D · Quiet-Luxury Tonal Azure",
        "label_zh": "静谧蓝青同色阶（70-25-5 高定比例）",
        "palette": "normandy_periwinkle",
        "font_pairing": "clean_sans",
        "backdrop_mode": "solid",
    },
}


def _load_board_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = [
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc" if bold else "/System/Library/Fonts/STHeiti Light.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/Supplemental/PTSans.ttc",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _pick_representative_slides(slides: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Pick Slide 1 (Cover) + the most visually expressive non-cover slide (max 2 slides)."""
    if len(slides) <= 2:
        return copy.deepcopy(slides)
    first = slides[0]
    preferred_layouts = ("magazine_spread", "empirical_figure_dominant", "composed_grid", "dark_sidebar_split")
    best = slides[1]
    for sl in slides[1:]:
        if str(sl.get("layout") or "") in preferred_layouts:
            best = sl
            if sl.get("layout") == "magazine_spread" or (isinstance(sl.get("chart_spec"), dict) and str(sl["chart_spec"].get("type", "")).startswith("editorial_")):
                break
    return [copy.deepcopy(first), copy.deepcopy(best)]


def build_direction_board(
    spec: Dict[str, Any],
    out_dir: Path,
    *,
    base_dir: Optional[Path] = None,
    use_ledger: bool = True,
    renderer: str = "auto",
) -> Dict[str, Any]:
    """
    Render 3 distinct academic visual directions (2 slides each = 6 thumbnails) into
    `out_dir/direction_board.png` + `out_dir/direction_summary.json`.
    """
    import build_academic_deck
    import deck_to_html
    import html_to_pptx
    import render_preview

    out_dir = out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    rep_slides = _pick_representative_slides(list(spec.get("slides") or []))
    if not rep_slides:
        raise ValueError("Cannot build direction board from an empty `slides` list.")

    fams = AppearanceLedger().recommend_fresh_families(k=3) if use_ledger else ["minimalist_monochrome", "classic_academic", "botanical_archival"]
    use_html = (renderer == "html") or (renderer == "auto" and html_to_pptx.playwright_html_available())

    rows_data: List[Dict[str, Any]] = []
    tags = ("A", "B", "C")

    with tempfile.TemporaryDirectory(prefix="aeppt_explore_") as td:
        td_path = Path(td)
        for idx, fam_id in enumerate(fams[:3]):
            cfg = DIRECTION_CATALOG[fam_id]
            d_spec = copy.deepcopy(spec)
            d_spec["palette"] = cfg["palette"]
            d_spec["font_pairing"] = cfg["font_pairing"]
            d_spec["backdrop_mode"] = cfg["backdrop_mode"]
            d_spec["slides"] = copy.deepcopy(rep_slides)
            sub_dir = td_path / f"dir_{tags[idx]}"
            sub_dir.mkdir(parents=True, exist_ok=True)

            pngs: List[Path] = []
            if use_html:
                h_path = sub_dir / "sample.html"
                p_path = sub_dir / "sample.pptx"
                deck_to_html.build_html_from_deck_spec(d_spec, h_path, base_dir=base_dir or out_dir)
                rep = html_to_pptx.compile_html_to_pptx(
                    h_path, p_path, palette_name=cfg["palette"], chrome_preview_dir=sub_dir, strict_audit=False
                )
                pngs = [Path(p) for p in (rep.get("chrome_pngs") or [])]
            else:
                p_path = sub_dir / "sample.pptx"
                builder = build_academic_deck.EditorialDeckBuilder(d_spec, base_dir=base_dir or out_dir)
                builder.build(p_path)
                pngs, _ = render_preview.render_with_pillow(p_path, sub_dir / "pv", width_px=1280)

            rows_data.append(
                {
                    "choice": tags[idx],
                    "family": fam_id,
                    "palette": cfg["palette"],
                    "font_pairing": cfg["font_pairing"],
                    "label_zh": cfg["label_zh"],
                    "cli_flag": f"--palette {fam_id}",
                    "pngs": pngs[:2],
                }
            )

        # Composite razor-sharp 3-row x 2-col direction comparison board (pure white editorial layout!)
        tw, th = 640, 360
        pad_x, pad_y = 44, 28
        hdr_h = 84
        row_hdr_h = 46
        n_cols = max(1, max(len(r["pngs"]) for r in rows_data))
        W = pad_x * 2 + n_cols * tw + (n_cols - 1) * 28
        H = hdr_h + len(rows_data) * (row_hdr_h + th + pad_y) + 24

        board = Image.new("RGB", (W, H), (255, 255, 255))
        draw = ImageDraw.Draw(board)
        f_h1 = _load_board_font(28, bold=True)
        f_sub = _load_board_font(15, bold=False)
        f_rh = _load_board_font(19, bold=True)
        f_cmd = _load_board_font(14, bold=False)

        draw.text((pad_x, 20), "视觉方向对比板（三选一确认风格后输出全稿）", fill=(28, 31, 36), font=f_h1)
        draw.text((pad_x, 56), "相同内容自动渲染 3 套学术色系与字族方向 · 任选 A / B / C 后带对应 --palette 参数生成完整 PPTX", fill=(95, 102, 114), font=f_sub)
        draw.line([(pad_x, hdr_h - 4), (W - pad_x, hdr_h - 4)], fill=(28, 31, 36), width=2)

        y_cur = hdr_h + 14
        for row in rows_data:
            pal = PALETTES[row["palette"]]
            pr_rgb = tuple(int(pal.primary.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
            ac_rgb = tuple(int(pal.accent.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
            # Crisp 2-square color swatch indicator + Direction label + exact CLI flag
            draw.rectangle([pad_x, y_cur + 6, pad_x + 20, y_cur + 26], fill=pr_rgb)
            draw.rectangle([pad_x + 24, y_cur + 6, pad_x + 44, y_cur + 26], fill=ac_rgb)
            draw.text((pad_x + 56, y_cur + 3), f"方向 {row['choice']}｜{row['label_zh']}", fill=(28, 31, 36), font=f_rh)
            draw.text((W - pad_x - 290, y_cur + 7), f"选用参数：{row['cli_flag']}", fill=ac_rgb, font=f_cmd)

            y_img = y_cur + row_hdr_h
            for ci, p_img in enumerate(row["pngs"]):
                x_img = pad_x + ci * (tw + 28)
                im = Image.open(p_img).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                board.paste(im, (x_img, y_img))
                draw.rectangle([x_img, y_img, x_img + tw - 1, y_img + th - 1], outline=(212, 216, 222), width=1)
            y_cur = y_img + th + pad_y
            draw.line([(pad_x, y_cur - 12), (W - pad_x, y_cur - 12)], fill=(230, 233, 238), width=1)

        board_path = out_dir / "direction_board.png"
        board.save(board_path)

    summary = {
        "direction_board": str(board_path),
        "directions": [{k: v for k, v in r.items() if k != "pngs"} for r in rows_data],
    }
    (out_dir / "direction_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser(description="Stage 2: Render a 3-direction visual taste board from deck.json.")
    ap.add_argument("deck_json", type=Path, help="Input deck.json")
    ap.add_argument("-o", "--output-dir", type=Path, required=True, help="Directory for direction_board.png")
    ap.add_argument("--no-ledger", action="store_true", help="Ignore local appearance ledger")
    ap.add_argument("--renderer", default="auto", choices=("auto", "html", "python"))
    args = ap.parse_args()

    spec = json.loads(args.deck_json.read_text(encoding="utf-8"))
    res = build_direction_board(spec, args.output_dir, base_dir=args.deck_json.parent, use_ledger=not args.no_ledger, renderer=args.renderer)
    print(f"[EXPLORE READY] 3-Direction Visual Board -> {res['direction_board']}")
    for d in res["directions"]:
        print(f"  - Direction {d['choice']}: {d['label_zh']} ({d['cli_flag']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

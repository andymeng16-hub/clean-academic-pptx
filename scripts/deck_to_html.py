#!/usr/bin/env python3
"""
Deterministic WorkBuddy-Safe `deck.json` -> Single-Palette Editorial HTML + Parametric SVG Compiler
(scripts/deck_to_html.py — clean-academic-pptx v5.0.0)

Solves the weak-model / WorkBuddy dilemma:
- Weak or fast LLMs continue authoring ONLY safe, whitelisted `deck.json` (zero raw CSS or SVG math!).
- `deck_to_html.py` deterministically renders `deck.json` into a strictly single-palette-locked,
  16:9 (1280x720) Editorial HTML + Parametric Inline SVG deck (`svg_factory.py`), which
  `html_to_pptx.py` then measures in real Chromium and compiles into 100% native editable `.pptx`.
- Enforces ONE locked palette via `:root` CSS variables across EVERY slide (zero mixed themes!).
"""

from __future__ import annotations

import argparse
import base64
import html as _html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import VisualSystem, resolve_visual_system_for_spec, spec_has_cjk  # noqa: E402
from illustration_engine import render_illustration_spec  # noqa: E402
from ooxml_kit import is_native_chart_eligible  # noqa: E402
from svg_factory import _blend, render_chart_html_snippet, svg_editorial_schematic  # noqa: E402

HTML_FLAGSHIP_CHARTS = {
    "editorial_cover_plate",
    "sankey_flow",
    "thin_ring_donut",
    "regional_corridor_map",
    "tonal_chevron_flow",
    "radar_multi_dim",
    "editorial_parallel",
    "editorial_hub",
    "editorial_process",
    "editorial_cycle",
    "editorial_pyramid",
}

HTML_NATIVE_LAYOUTS = {
    "cover_editorial",
    "section_monolith",
    "dark_sidebar_split",
    "thesis_asymmetric_split",
    "empirical_figure_dominant",
    "booktabs_table_spread",
    "two_column_contrast",
    "conclusion_synthesis",
    "timeline_process",
    "multi_panel_charts",
    "kpi_architecture_split",
    "small_multiples_grid",
    "strategy_evidence_split",
    "regression_visual_split",
    "table_chart_diagnosis",
    "curve_minibar_dashboard",
    "research_report_synthesis",
    "composed_grid",
    "magazine_spread",
}

NATIVE_STRUCTURAL_CHARTS = {
    "editorial_parallel",
    "editorial_process",
    "editorial_hub",
    "editorial_pyramid",
}


def _esc(s: Any) -> str:
    return _html.escape(str(s), quote=True)


def _format_source_html(source: str) -> str:
    s = (source or "").strip()
    if not s:
        return ""
    m = re.match(r"^((?:Data\s+)?Sources?:|Notes?\.|数据来源：|资料来源：|来源：|注[:：])\s*(.*)$", s, re.I | re.S)
    if m:
        pref = m.group(1)
        sep = "" if pref.endswith("：") else " "
        return f"<strong>{_esc(pref)}{sep}</strong>{_esc(m.group(2))}"
    return _esc(s)


def _render_bullets_html(bullets: Sequence[Any], vs: VisualSystem, extra_cls: str = "") -> str:
    items: List[str] = []
    for b in bullets:
        if isinstance(b, str):
            lead, txt = "", b.strip()
        else:
            lead = str(b.get("lead_in") or "").strip()
            txt = str(b.get("text") or "").strip()
        if lead:
            is_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in lead)
            sep = "：" if is_cjk else ": "
            lead_html = f"<strong>{_esc(lead.rstrip(':：') + sep)}</strong>"
        else:
            lead_html = ""
        items.append(
            f'<li data-bullet="•" data-bullet-color="{vs.palette.accent}">{lead_html}{_esc(txt)}</li>'
        )
    cls = f"beamer-list {extra_cls}".strip()
    return f'<ul class="{cls}">' + "".join(items) + "</ul>"


def _render_booktabs_table_html(table_spec: Dict[str, Any], vs: VisualSystem, compact: bool = False) -> str:
    headers: List[str] = list(table_spec.get("headers") or [])
    rows: List[List[Any]] = list(table_spec.get("rows") or [])
    n_cols = len(headers)
    alignments: List[str] = list(table_spec.get("alignments") or [])
    highlight_rows = set(table_spec.get("highlight_rows") or [])
    entity_rows = list(table_spec.get("entity_rows") or [])
    winner_map: Dict[tuple, int] = {}
    for wc in (table_spec.get("winner_cells") or []):
        try:
            winner_map[(int(wc["row"]), int(wc["col"]))] = int(wc.get("entity", 0))
        except Exception:
            pass

    num_re = re.compile(
        r"^(?:[\(\[\{]?\s*[+\-−±<>≤≥~≈$€£¥]?\s*\d[\d,]*(?:\.\d+)?\s*"
        r"(?:[%‰x×]|pp|bp|M|B|K|k|m|b|万|亿|年|月|天|元)?\s*[\)\]\}]?\s*\*{0,3}|[—–\-]|n\.?a\.?|N/A)$"
    )
    col_aligns: List[str] = []
    for ci in range(n_cols):
        if ci < len(alignments) and alignments[ci]:
            col_aligns.append(str(alignments[ci]).lower())
        elif ci == 0:
            col_aligns.append("left")
        else:
            vals = [str(r[ci]).strip() for r in rows if ci < len(r) and str(r[ci]).strip()]
            hits = sum(1 for v in vals if num_re.match(v))
            col_aligns.append("right" if (vals and hits / len(vals) >= 0.6) else "left")

    e_cols = vs.palette.get_entity_colors()
    e_tints = vs.palette.get_entity_tints()
    cls = "booktabs-tbl compact" if compact else "booktabs-tbl"
    parts = [f'<table class="{cls}"><thead><tr>']
    for ci, h in enumerate(headers):
        parts.append(f'<th style="text-align:{col_aligns[ci]};">{_esc(h)}</th>')
    parts.append("</tr></thead><tbody>")

    for ri, row in enumerate(rows):
        row_ent = entity_rows[ri] if (ri < len(entity_rows) and entity_rows[ri] is not None) else None
        is_hi = ri in highlight_rows
        parts.append("<tr>")
        for ci, val in enumerate(row[:n_cols]):
            win_ent = winner_map.get((ri, ci))
            styles = [f"text-align:{col_aligns[ci]};"]
            if win_ent is not None:
                wc_col = e_cols[win_ent % len(e_cols)]
                txt_col = vs.palette.accent if wc_col.upper() == vs.palette.accent.upper() else vs.palette.primary
                styles.append(f"background:{e_tints[win_ent % len(e_tints)]};color:{txt_col};font-weight:700;")
            elif ci == 0 and row_ent is not None:
                styles.append(f"background:{e_tints[int(row_ent) % len(e_tints)]};color:{e_cols[int(row_ent) % len(e_cols)]};font-weight:700;")
            elif is_hi:
                styles.append(f"background:{vs.palette.table_tint};font-weight:700;")
                if ci > 0:
                    styles.append(f"color:{vs.palette.accent};")
            parts.append(f'<td style="{"".join(styles)}">{_esc(val)}</td>')
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)


def _pptx_arrow_html(direction: str, color: str, width_px: int = 34, height_px: int = 24, stroke_px: float = 2.2) -> str:
    """
    Emit a Direction B orthogonal connector arrow that:
      - Renders crisply in Chromium 3x Retina previews (flat CSS stem + sharp CSS border triangle)
      - Compiles via `data-pptx-arrow` in `html_to_pptx.py` into a 100% NATIVE editable PowerPoint
        `MSO_CONNECTOR.STRAIGHT` with `<a:tailEnd type="triangle"/>` (ZERO PNG bitmap!).
    """
    d = direction.lower()
    if d == "down":
        inner = (
            f'<div style="width:{stroke_px}px;height:{max(8, height_px - 10)}px;background:{color};margin:0 auto;"></div>'
            f'<div style="width:0;height:0;margin:0 auto;border-left:5.5px solid transparent;border-right:5.5px solid transparent;border-top:9px solid {color};"></div>'
        )
        return f'<div class="db-arrow-v" style="width:{width_px}px;height:{height_px}px;" data-pptx-arrow="down" data-arrow-color="{color}" data-arrow-width="{stroke_px}">{inner}</div>'
    inner = (
        f'<div style="height:{stroke_px}px;flex:1;background:{color};"></div>'
        f'<div style="width:0;height:0;border-top:5.5px solid transparent;border-bottom:5.5px solid transparent;border-left:9px solid {color};"></div>'
    )
    return f'<div class="db-arrow-h" style="width:{width_px}px;height:{height_px}px;" data-pptx-arrow="right" data-arrow-color="{color}" data-arrow-width="{stroke_px}">{inner}</div>'


def _img_data_uri_pure_white(fp: Path) -> Tuple[str, str]:
    """Encode an illustration cleanly as PNG, snapping faint near-white JPEG compression haze to pure #FFFFFF."""
    import io
    from PIL import Image
    import numpy as np

    im = Image.open(fp).convert("RGB")
    arr = np.asarray(im, dtype=np.uint8).copy()
    # Snap near-white background pixels (all channels >= 245) to exact #FFFFFF so illustrations blend invisibly!
    mask = (arr[:, :, 0] >= 245) & (arr[:, :, 1] >= 245) & (arr[:, :, 2] >= 245)
    arr[mask] = 255
    # Gently crop excessive uniform white outer margins while preserving balanced 4% breathing room
    non_w = np.where(~mask)
    if non_w[0].size > 64:
        y0, y1 = int(non_w[0].min()), int(non_w[0].max()) + 1
        x0, x1 = int(non_w[1].min()), int(non_w[1].max()) + 1
        H, W = arr.shape[:2]
        pad_y = max(8, int((y1 - y0) * 0.04))
        pad_x = max(8, int((x1 - x0) * 0.04))
        arr = arr[max(0, y0 - pad_y):min(H, y1 + pad_y), max(0, x0 - pad_x):min(W, x1 + pad_x)]
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG", optimize=True)
    return "image/png", base64.b64encode(buf.getvalue()).decode("ascii")


def _render_module_visual(
    obj: Dict[str, Any],
    vs: VisualSystem,
    w_px: int,
    h_px: int,
    base_dir: Path,
    wrap_cls: str = "db-mod-vis",
    deck_art_style: str = "",
    stage_hint: Optional[int] = None,
) -> str:
    """Render an optional per-module editorial artwork (`figure_path`, pure-Python `illustration_spec`, or flat `schematic`)."""
    if obj.get("figure_path"):
        fp = Path(obj["figure_path"])
        if not fp.is_absolute():
            fp = base_dir / fp
        if fp.exists():
            mime, b64 = _img_data_uri_pure_white(fp)
            alt = _esc(obj.get("alt_text") or obj.get("title") or obj.get("header") or fp.stem)
            img_tag = (
                f'<img data-genuine-figure="1" src="data:{mime};base64,{b64}" '
                f'style="display:block;max-width:{w_px}px;max-height:{h_px}px;width:auto;height:auto;object-fit:contain;" alt="{alt}"/>'
            )
            return f'<div class="{wrap_cls}" style="height:{h_px}px;">{img_tag}</div>'
    if isinstance(obj.get("illustration_spec"), dict):
        ispec = dict(obj["illustration_spec"])
        if stage_hint is not None and "stage" not in ispec:
            ispec["stage"] = stage_hint
        svg_s = render_illustration_spec(ispec, vs, w=w_px, h=h_px, default_art_style=deck_art_style)
        return f'<div class="{wrap_cls}" style="height:{h_px}px;">{svg_s}</div>'
    if obj.get("schematic"):
        svg_s = svg_editorial_schematic(
            str(obj["schematic"]), vs, w=w_px, h=h_px, alt_text=str(obj.get("alt_text") or obj.get("title") or "")
        )
        return f'<div class="{wrap_cls}" style="height:{h_px}px;">{svg_s}</div>'
    return ""


def _render_native_direction_b_structure(
    cs: Dict[str, Any],
    vs: VisualSystem,
    w_px: int,
    h_px: int,
    base_dir: Optional[Path] = None,
    deck_art_style: str = "",
) -> str:
    """
    Direction B Structural Research-Report / Grant-Defense Native DOM Renderer (v8.0.0):
    Compiles `editorial_parallel`, `editorial_process`, `editorial_hub`, and `editorial_pyramid`
    into 100% native clickable/editable PowerPoint rectangles, textboxes, and orthogonal arrows
    (ZERO whole-slide PNG bitmaps, ZERO pastel slop cards, ZERO VS diamonds, ZERO side stripes!).
    """
    kind = str(cs.get("type") or "")
    p = vs.palette
    bdir = base_dir or Path(".")

    if kind == "editorial_parallel":
        items = [it for it in (cs.get("items") or cs.get("columns") or []) if isinstance(it, dict)][:6]
        n = max(1, len(items))
        variant = str(cs.get("variant") or ("versus" if n <= 2 else ("columns" if n <= 5 else "matrix"))).lower()
        bot_cap = str(cs.get("bottom_caption") or cs.get("summary_note") or "").strip()
        cap_html = f'<div class="db-bot-cap">{_esc(bot_cap)}</div>' if bot_cap else ""

        if variant == "versus" or n == 2:
            cols_html: List[str] = []
            for idx, it in enumerate(items[:2]):
                is_f = bool(it.get("focal", idx == 1))
                hdr_cls = "db-mod-hdr accent" if is_f else "db-mod-hdr"
                box_cls = "db-mod accent" if is_f else "db-mod"
                tag_tok = str(it.get("stat") or it.get("kicker") or it.get("subtitle") or it.get("code") or f"{idx + 1:02d}")
                title_s = str(it.get("title") or "")
                inner_p: List[str] = []
                vis_h = _render_module_visual(it, vs, 480, 168, bdir, wrap_cls="db-mod-vis", deck_art_style=deck_art_style)
                if vis_h:
                    inner_p.append(vis_h)
                if it.get("subtitle") and tag_tok != str(it.get("subtitle")):
                    inner_p.append(f'<div class="db-mod-sub">{_esc(it["subtitle"])}</div>')
                if it.get("bullets"):
                    inner_p.append(_render_bullets_html(it["bullets"][:4], vs, extra_cls="db-bullets"))
                elif it.get("detail") or it.get("text"):
                    inner_p.append(f'<div class="db-mod-txt">{_esc(it.get("detail") or it.get("text") or "")}</div>')
                cols_html.append(
                    f'<div class="{box_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
                    f'<div class="{hdr_cls}" data-pptx-name="STRUCTURAL_SOLID_BAR">'
                    f'<span>{_esc(title_s)}</span><span class="db-mod-tag">{_esc(tag_tok)}</span></div>'
                    f'<div class="db-mod-body">{"".join(inner_p)}</div></div>'
                )
            return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="db-grid-2">{"".join(cols_html)}</div>{cap_html}</div>'

        if variant == "matrix" or n >= 4:
            cols = 3 if n > 4 else 2
            grid_cls = "db-mat-3" if cols == 3 else "db-mat-2"
            cells: List[str] = []
            for idx, it in enumerate(items):
                is_f = bool(it.get("focal", False))
                box_cls = "db-mod accent" if is_f else "db-mod"
                hdr_cls = "db-mod-hdr compact accent" if is_f else "db-mod-hdr compact"
                code = str(it.get("code") or f"{idx + 1:02d}")
                stat = str(it.get("stat") or "")
                hdr_l = f"{code}  {it.get('title', '')}".strip()
                body_s = str(it.get("detail") or it.get("text") or "")
                inner_b = _render_bullets_html(it["bullets"][:3], vs, extra_cls="compact") if it.get("bullets") else f'<div class="db-mod-txt compact">{_esc(body_s)}</div>'
                cells.append(
                    f'<div class="{box_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
                    f'<div class="{hdr_cls}" data-pptx-name="STRUCTURAL_SOLID_BAR">'
                    f'<span>{_esc(hdr_l)}</span>'
                    f'{f"<span class=db-mod-tag>{_esc(stat)}</span>" if stat else ""}</div>'
                    f'<div class="db-mod-body compact">{inner_b}</div></div>'
                )
            return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="{grid_cls}">{"".join(cells)}</div>{cap_html}</div>'

        # 3-item structured horizontal banded research ledger (ZERO banned 01/02/03 3-column AI cards!)
        bands: List[str] = []
        for idx, it in enumerate(items):
            is_f = bool(it.get("focal", False))
            row_cls = "db-band accent" if is_f else "db-band"
            tab_cls = "db-band-tab accent" if is_f else "db-band-tab"
            code = str(it.get("stat") or it.get("code") or f"{idx + 1:02d}")
            sub = str(it.get("subtitle") or it.get("kicker") or "")
            title_s = str(it.get("title") or "")
            detail_s = str(it.get("detail") or it.get("text") or "")
            bands.append(
                f'<div class="{row_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
                f'<div class="{tab_cls}" data-pptx-name="STRUCTURAL_SOLID_BAR">'
                f'<div class="db-band-code">{_esc(code)}</div>'
                f'<div class="db-band-title">{_esc(title_s)}</div>'
                f'{f"<div class=db-band-sub>{_esc(sub)}</div>" if sub else ""}</div>'
                f'<div class="db-band-body">{_render_bullets_html(it["bullets"][:3], vs, extra_cls="compact") if it.get("bullets") else f"<div class=db-mod-txt>{_esc(detail_s)}</div>"}</div>'
                f"</div>"
            )
        return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="db-band-stack">{"".join(bands)}</div>{cap_html}</div>'

    if kind == "editorial_process":
        steps = [s for s in (cs.get("steps") or cs.get("milestones") or []) if isinstance(s, dict)][:5]
        n = max(1, len(steps))
        summary_bar = str(cs.get("summary_arrow") or cs.get("bottom_takeaway") or "").strip()
        row_parts: List[str] = []
        for idx, st in enumerate(steps):
            is_f = bool(st.get("focal", idx == n - 1))
            box_cls = "db-step accent" if is_f else "db-step"
            hdr_cls = "db-step-hdr accent" if is_f else "db-step-hdr"
            phase = str(st.get("phase") or st.get("period") or f"Stage {idx + 1}")
            code = str(st.get("code") or f"{idx + 1:02d}")
            hdr_txt = phase if code in phase else f"{code}  {phase}"
            title_s = str(st.get("title") or st.get("label") or "")
            detail_s = str(st.get("detail") or st.get("text") or "")
            out_s = str(st.get("output") or st.get("metric") or st.get("stat") or "").strip()
            txt_cls = "db-step-txt dense" if n >= 5 else "db-step-txt"
            vis_w = 224 if n >= 4 else 300
            vis_h_st = 144 if n >= 4 else 156
            vis_s = _render_module_visual(st, vs, vis_w, vis_h_st, bdir, wrap_cls="db-step-vis", deck_art_style=deck_art_style, stage_hint=idx + 1)
            out_html = f'<div class="db-step-out {"accent" if is_f else ""}">{_esc(out_s)}</div>' if out_s else ""
            row_parts.append(
                f'<div class="{box_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
                f'<div class="{hdr_cls}" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(hdr_txt)}</div>'
                f'<div class="db-step-body">'
                f'<div><div class="db-step-title">{_esc(title_s)}</div>'
                f'{vis_s if vis_s else "<div class=db-step-rule style=margin:10px 0 12px 0;></div>"}'
                f'<div class="{txt_cls}">{_esc(detail_s)}</div></div>'
                f"{out_html}</div></div>"
            )
            if idx < n - 1:
                arr_c = p.accent if is_f else p.primary
                row_parts.append(_pptx_arrow_html("right", arr_c, width_px=28 if n >= 4 else 36, height_px=24, stroke_px=2.2))
        bot_html = (
            f'<div class="db-proc-bar" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(summary_bar)}</div>'
            if summary_bar
            else ""
        )
        return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="db-proc-row">{"".join(row_parts)}</div>{bot_html}</div>'

    if kind == "editorial_hub":
        direction = str(cs.get("direction") or "diverge").lower()
        is_div = direction != "converge"
        hub = cs.get("hub") if isinstance(cs.get("hub"), dict) else {"title": str(cs.get("hub") or cs.get("title") or "")}
        branches = [b for b in (cs.get("branches") or cs.get("items") or []) if isinstance(b, dict)][:5]

        hub_tag = str(hub.get("code") or hub.get("kicker") or ("CORE SYNTHESIS" if not is_div else "CORE ARCHITECTURE"))
        hub_vis = _render_module_visual(hub, vs, 316, 216, bdir, wrap_cls="db-hub-vis", deck_art_style=deck_art_style)
        hub_cls = "db-hub-box has-vis" if hub_vis else "db-hub-box"
        hub_html = (
            f'<div class="{hub_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
            f'<div class="db-hub-hdr" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(hub_tag)}</div>'
            f'<div class="db-hub-body">'
            f'<div class="db-hub-title">{_esc(str(hub.get("title") or ""))}</div>'
            f'{hub_vis if hub_vis else "<div class=db-step-rule></div>"}'
            f'<div class="db-hub-txt">{_esc(str(hub.get("detail") or hub.get("text") or ""))}</div>'
            f"</div></div>"
        )

        br_rows: List[str] = []
        dense_br = len(branches) >= 5
        for idx, br in enumerate(branches):
            is_f = bool(br.get("focal", False))
            r_cls = "db-br accent" if is_f else "db-br"
            c_cls = "db-br-code accent" if is_f else "db-br-code"
            code = str(br.get("code") or f"{idx + 1:02d}")
            title_s = str(br.get("title") or "")
            metric_s = str(br.get("metric") or br.get("stat") or "")
            detail_s = str(br.get("detail") or br.get("text") or "")
            m_html = f'<span class="db-br-metric">{_esc(metric_s)}</span>' if metric_s else ""
            br_rows.append(
                f'<div class="{r_cls}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
                f'<div class="{c_cls}" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(code)}</div>'
                f'<div class="db-br-body {"dense" if dense_br else ""}">'
                f'<div class="db-br-top"><span class="db-br-title">{_esc(title_s)}</span>{m_html}</div>'
                f'<div class="db-br-txt {"dense" if dense_br else ""}">{_esc(detail_s)}</div>'
                f"</div></div>"
            )
        br_col = f'<div class="db-br-stack">{"".join(br_rows)}</div>'
        # Clean orthogonal converging/diverging bracket bus (100% native OOXML hairlines + native arrow!)
        bus_bracket = '<div class="db-bus-bracket"></div>' if len(branches) >= 2 else ""
        if is_div:
            arrow_col = (
                f'<div class="db-hub-bus">'
                f'{_pptx_arrow_html("right", p.primary, width_px=42, height_px=26, stroke_px=2.2)}'
                f"{bus_bracket}</div>"
            )
            inner_lr = f"{hub_html}{arrow_col}{br_col}"
        else:
            arrow_col = (
                f'<div class="db-hub-bus">{bus_bracket}'
                f'{_pptx_arrow_html("right", p.accent, width_px=44, height_px=26, stroke_px=2.4)}'
                f"</div>"
            )
            inner_lr = f"{br_col}{arrow_col}{hub_html}"
        return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="db-hub-wrap {"diverge" if is_div else "converge"}">{inner_lr}</div></div>'

    # editorial_pyramid -> Direction B Stepped Native Hierarchy / Screening Funnel
    direction = str(cs.get("direction") or "up").lower()
    is_down = direction == "down"
    layers = [ly for ly in (cs.get("layers") or cs.get("tiers") or cs.get("steps") or []) if isinstance(ly, dict)][:5]
    n = max(2, len(layers))
    has_f = any(bool(ly.get("focal")) for ly in layers)
    default_f = (n - 1) if is_down else 0
    alphas = (0.28, 0.48, 0.68, 0.86, 1.0) if is_down else (1.0, 0.82, 0.64, 0.46, 0.30)
    rows_p: List[str] = []
    for i, ly in enumerate(layers):
        frac = i / max(1, n - 1)
        bar_w = int(round((390 - frac * 170) if is_down else (220 + frac * 170)))
        is_f = bool(ly.get("focal")) if has_f else (i == default_f)
        if is_f:
            bg, fg, bdr = p.accent, p.paper, p.accent
        else:
            a = alphas[min(i, len(alphas) - 1)]
            bg = _blend(p.primary, p.paper, a)
            fg = p.paper if a >= 0.48 else p.primary
            bdr = p.primary
        in_lbl = str(ly.get("label") or ly.get("stat") or ly.get("code") or f"L{i + 1}")
        title_s = str(ly.get("title") or "")
        detail_s = str(ly.get("detail") or ly.get("text") or "")
        rows_p.append(
            f'<div class="db-pyr-row">'
            f'<div class="db-pyr-bar-wrap"><div class="db-pyr-bar" style="width:{bar_w}px;background:{bg};color:{fg};" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(in_lbl)}</div></div>'
            f'{_pptx_arrow_html("right", bdr, width_px=38, height_px=22, stroke_px=1.8)}'
            f'<div class="db-pyr-desc" style="border-color:{bdr};" data-pptx-name="STRUCTURAL_OUTLINE_BOX">'
            f'<div class="db-pyr-title" style="color:{bdr};">{_esc(title_s)}</div>'
            f'<div class="db-pyr-txt">{_esc(detail_s)}</div></div></div>'
        )
    return f'<div class="db-stage" style="width:{w_px}px;height:{h_px}px;"><div class="db-pyr-stack">{"".join(rows_p)}</div></div>'


def _mark_genuine_figure(snippet: str) -> str:
    """Tag true data/scientific SVG or <img> outputs so Gate H8 distinguishes genuine plots from text-slide bitmaps."""
    if snippet.startswith("<svg"):
        return snippet.replace("<svg", '<svg data-genuine-figure="1"', 1)
    if snippet.startswith("<img"):
        return snippet.replace("<img", '<img data-genuine-figure="1"', 1)
    return snippet


def _figure_or_svg(
    sdata: Dict[str, Any],
    vs: VisualSystem,
    w_px: int,
    h_px: int,
    base_dir: Path,
    *,
    deck_native_charts: bool = False,
    deck_art_style: str = "",
) -> str:
    if sdata.get("chart_spec"):
        cs = sdata["chart_spec"]
        ctype = str(cs.get("type") or "")
        if ctype in NATIVE_STRUCTURAL_CHARTS:
            return _render_native_direction_b_structure(cs, vs, w_px, h_px, base_dir=base_dir, deck_art_style=deck_art_style)
        inner_svg = _mark_genuine_figure(render_chart_html_snippet(cs, vs, w_px, h_px))
        if is_native_chart_eligible(cs, deck_native_charts=deck_native_charts):
            b64_spec = base64.b64encode(json.dumps(cs, ensure_ascii=False).encode("utf-8")).decode("ascii")
            alt = _esc(cs.get("alt_text") or cs.get("title") or cs.get("type") or "chart")
            return f'<div class="native-chart-slot" style="width:{w_px}px;height:{h_px}px;" data-native-chart-b64="{b64_spec}" data-alt="{alt}">{inner_svg}</div>'
        return inner_svg
    if sdata.get("figure_path"):
        fp = Path(sdata["figure_path"])
        if not fp.is_absolute():
            fp = base_dir / fp
        if fp.exists():
            mime, b64 = _img_data_uri_pure_white(fp) if fp.suffix.lower() in (".jpg", ".jpeg", ".png") else ("image/png", base64.b64encode(fp.read_bytes()).decode("ascii"))
            alt = _esc(sdata.get("alt_text") or sdata.get("title") or fp.stem)
            return f'<img data-genuine-figure="1" src="data:{mime};base64,{b64}" style="display:block;max-width:{w_px}px;max-height:{h_px}px;width:auto;height:auto;margin:0 auto;object-fit:contain;" alt="{alt}"/>'
    if isinstance(sdata.get("illustration_spec"), dict):
        return render_illustration_spec(sdata["illustration_spec"], vs, w=w_px, h=h_px, default_art_style=deck_art_style)
    if sdata.get("schematic"):
        return svg_editorial_schematic(str(sdata["schematic"]), vs, w=w_px, h=h_px, alt_text=str(sdata.get("alt_text") or sdata.get("title") or ""))
    return ""


def _footer_html(sdata: Dict[str, Any], idx: int) -> str:
    src = _format_source_html(sdata.get("source") or "")
    return (
        f'<div class="slide-footer">'
        f'<div class="slide-source">{src}</div>'
        f'<div class="slide-folio">{idx:02d}</div>'
        f"</div>"
    )


def _build_css(vs: VisualSystem) -> str:
    p = vs.palette
    e_cols = p.get_entity_colors()
    e_tints = p.get_entity_tints()
    is_sans_display = any(k in vs.fonts.display.lower() for k in ("sans", "inter"))
    body_stack = f'"{vs.fonts.body}", "Hiragino Sans GB", "PT Sans", sans-serif'
    disp_stack = body_stack if is_sans_display else f'"{vs.fonts.display}", "Songti SC", "PT Serif", serif'
    h1_cover_font = disp_stack
    subtle_rule = _blend(p.hairline, p.paper, 0.85)

    return f"""
  :root {{
    --font-display: {disp_stack};
    --font-cover: {h1_cover_font};
    --font-body: {body_stack};
    --paper: {p.paper};
    --primary: {p.primary};
    --accent: {p.accent};
    --ink: {p.ink};
    --muted: {p.muted};
    --hairline: {p.hairline};
    --rule-soft: {subtle_rule};
    --mist: {p.table_tint};
    --e0: {e_cols[0]}; --e0-bg: {e_tints[0]};
    --e1: {e_cols[1]}; --e1-bg: {e_tints[1]};
    --e2: {e_cols[2]}; --e2-bg: {e_tints[2]};
    --e3: {e_cols[3]}; --e3-bg: {e_tints[3]};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: #E8EAEE;
    font-family: var(--font-body);
    color: var(--ink);
    -webkit-font-smoothing: antialiased;
    font-variant-numeric: tabular-nums;
  }}
  section.slide {{
    width: 1280px;
    height: 720px;
    position: relative;
    overflow: hidden;
    background: var(--paper);
    margin: 24px auto;
  }}
  .slide-title {{
    position: absolute; left: 64px; right: 64px; top: 48px; height: 63px;
    display: flex; align-items: center;
    font-family: var(--font-display);
    font-size: 40px; font-weight: 700; line-height: 1.14; letter-spacing: -0.4px;
    color: var(--primary);
  }}
  .slide-footer {{
    position: absolute; left: 64px; right: 64px; top: 675px; height: 24px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .slide-source {{ font-size: 15px; line-height: 1.22; color: var(--muted); max-width: 1030px; }}
  .slide-source strong {{ font-weight: 700; color: var(--ink); }}
  .slide-folio {{ font-size: 15px; font-weight: 600; letter-spacing: 1.2px; color: var(--muted); text-align: right; }}

  /* Native-synced Beamer Bullets — Direction B High-Readability Scale (14.6-16.1 pt real PPTX!) */
  ul.beamer-list {{ list-style: none; display: flex; flex-direction: column; gap: 15px; }}
  ul.beamer-list.compact {{ gap: 11px; }}
  ul.beamer-list.db-bullets {{ gap: 14px; }}
  ul.beamer-list li {{ position: relative; padding-left: 20px; font-size: 21.5px; line-height: 1.46; color: var(--ink); }}
  ul.beamer-list.compact li {{ font-size: 19.5px; line-height: 1.42; }}
  ul.beamer-list.db-bullets li {{ font-size: 20px; line-height: 1.44; }}
  ul.beamer-list li strong {{ color: var(--primary); font-weight: 700; }}
  ul.beamer-list li[data-bullet]::before {{
    content: attr(data-bullet); position: absolute; left: 0; top: 0; color: var(--accent); font-weight: 700;
  }}
  /* Scoped tighter scale inside dense multi-panel/dashboard tiles to guarantee 0 overflows */
  .mp-grid22 ul.beamer-list.compact li,
  .smg-top ul.beamer-list.compact li,
  .smg-grid ul.beamer-list.compact li,
  .reg-notes ul.beamer-list.compact li {{ font-size: 16px; line-height: 1.38; }}
  .mp-grid22 ul.beamer-list.compact,
  .smg-top ul.beamer-list.compact,
  .reg-notes ul.beamer-list.compact {{ gap: 8px; }}

  /* Booktabs Table — High-Readability Scale (13.9-15.0 pt real PPTX!) */
  table.booktabs-tbl {{ width: 100%; border-collapse: collapse; font-size: 20px; }}
  table.booktabs-tbl.compact {{ font-size: 18.5px; }}
  .tcd-table table.booktabs-tbl.compact,
  .mp-grid22 table.booktabs-tbl.compact {{ font-size: 15px; }}
  table.booktabs-tbl th {{
    border-top: 2.2px solid var(--primary); border-bottom: 1.2px solid var(--primary);
    padding: 10px 14px; font-weight: 700; color: var(--primary);
  }}
  table.booktabs-tbl td {{
    border-bottom: 1px solid var(--rule-soft); padding: 9.5px 14px; color: var(--ink);
  }}
  .tcd-table table.booktabs-tbl th, .tcd-table table.booktabs-tbl td {{ padding: 6.5px 12px; }}
  table.booktabs-tbl tbody tr:first-child td {{ border-top: 1.2px solid var(--primary); }}
  table.booktabs-tbl tr:last-child td {{ border-bottom: 2.2px solid var(--primary); }}

  /* Cover Editorial — Authoritative Direction B Masthead (45pt H1, 18pt Sub, 15pt Meta, ZERO micro-labels/dashes!) */
  .cov-left {{ position: absolute; left: 64px; top: 64px; width: 644px; height: 588px; }}
  .cov-left.wide {{ width: 1152px; }}
  .cov-kicker {{ font-size: 18.5px; font-weight: 700; letter-spacing: 2.0px; color: var(--accent); margin-bottom: 20px; }}
  .cov-h1 {{ font-family: var(--font-cover); font-size: 60px; font-weight: 700; line-height: 1.18; color: var(--primary); margin-bottom: 24px; text-wrap: balance; }}
  .cov-left.wide .cov-h1 {{ max-width: 1040px; }}
  .cov-sub {{ font-size: 24px; line-height: 1.48; color: var(--muted); max-width: 628px; }}
  .cov-left.wide .cov-sub {{ max-width: 960px; }}
  .cov-meta {{
    position: absolute; left: 0; right: 0; bottom: 0;
    border-top: 1.5px solid var(--primary); padding-top: 18px;
    display: flex; justify-content: space-between; align-items: flex-end; gap: 18px;
  }}
  .cov-meta-col {{ display: flex; flex-direction: column; gap: 6px; }}
  .cov-meta-v {{ font-size: 19px; font-weight: 700; color: var(--primary); white-space: nowrap; }}
  .cov-meta-s {{ font-size: 18px; color: var(--muted); }}
  .cov-art {{
    position: absolute; left: 730px; top: 48px; width: 486px; height: 608px;
    border-left: 1px solid var(--hairline); padding-left: 24px;
    display: flex; flex-direction: column; justify-content: center; align-items: center;
  }}
  .cov-plate-hdr {{
    font-size: 14.5px; font-weight: 700; letter-spacing: 1.4px; color: var(--muted);
    display: flex; justify-content: space-between;
    border-bottom: 1px solid var(--hairline); padding-bottom: 8px;
  }}

  /* Empirical Figure Dominant + Optional Bottom KPI Strip (Locked to R2=125px .. R8=653px) */
  .emp-full {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; }}
  .emp-full.with-kpis {{ height: 424px; }}
  .emp-split-fig {{ position: absolute; left: 64px; top: 125px; width: 736px; height: 528px; }}
  .emp-split-rail {{ position: absolute; left: 836px; top: 125px; width: 380px; height: 528px; display: flex; flex-direction: column; gap: 20px; }}
  .side-blk {{ padding-bottom: 14px; border-bottom: 1px solid var(--rule-soft); }}
  .side-blk:last-child {{ border-bottom: none; }}
  .side-blk-h {{ font-size: 22.5px; font-weight: 700; color: var(--primary); margin-bottom: 5px; }}
  .side-blk-sub {{ font-size: 18px; font-weight: 700; letter-spacing: 0.4px; color: var(--accent); margin-bottom: 6px; }}
  .side-blk-p {{ font-size: 19.5px; line-height: 1.44; color: var(--ink); }}

  .bot-kpi-strip {{
    position: absolute; left: 64px; right: 64px; top: 558px; height: 96px;
    border-top: 1.2px solid var(--hairline); display: flex; justify-content: space-between; padding-top: 14px;
  }}
  .bot-kpi-item {{ width: 360px; display: flex; align-items: flex-start; gap: 16px; }}
  .bot-kpi-num {{ font-size: 42px; font-weight: 700; line-height: 1.05; color: var(--primary); white-space: nowrap; }}
  .bot-kpi-num.accent {{ color: var(--accent); }}
  .bot-kpi-head {{ font-size: 18px; font-weight: 700; color: var(--primary); margin-bottom: 4px; }}
  .bot-kpi-desc {{ font-size: 16.5px; line-height: 1.36; color: var(--muted); }}

  /* Multi-Panel 2x2 Institutional Grid */
  .mp-grid22 {{
    position: absolute; left: 64px; top: 125px; width: 1152px; height: 472px;
    border-top: 2px solid var(--primary);
    display: grid; grid-template-columns: 520px 632px; grid-template-rows: 236px 236px;
  }}
  .mp-grid22.tall {{ height: 528px; grid-template-rows: 264px 264px; }}
  .mp-cell {{ position: relative; padding: 12px 18px 8px 18px; }}
  .mp-tl {{ border-right: 1px solid var(--hairline); border-bottom: 1px solid var(--hairline); padding-left: 0; }}
  .mp-tr {{ border-bottom: 1px solid var(--hairline); padding-right: 0; }}
  .mp-bl {{ border-right: 1px solid var(--hairline); padding-left: 0; }}
  .mp-br {{ padding-right: 0; }}
  .mp-hdr {{ font-size: 15px; font-weight: 700; letter-spacing: 0.3px; color: var(--primary); margin-bottom: 6px; }}
  .bottom-bar-solid {{
    position: absolute; left: 64px; right: 64px; top: 607px; height: 46px;
    background: var(--primary); display: flex; align-items: center; padding: 0 22px;
    font-size: 18.5px; font-weight: 600; color: var(--paper);
  }}
  .bottom-bar-solid strong {{ color: {_blend(p.accent, "#FFFFFF", 0.35)}; font-weight: 700; }}
  .bottom-bar-outlined {{
    position: absolute; left: 64px; right: 64px; top: 607px; height: 46px;
    background: var(--paper); border: 1.4px solid var(--primary); display: flex; align-items: center; padding: 0 22px;
    font-size: 18.5px; color: var(--primary); font-weight: 600;
  }}

  /* Table + Chart + 2x2 Diagnosis Compound Slide */
  .tcd-table {{ position: absolute; left: 64px; top: 122px; width: 1152px; }}
  .tcd-chart {{ position: absolute; left: 64px; top: 326px; width: 696px; height: 326px; }}
  .tcd-diag {{
    position: absolute; left: 786px; top: 326px; width: 430px; height: 326px;
    display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 14px;
  }}
  .diag-tile {{ display: flex; flex-direction: column; }}
  .diag-hdr {{ height: 34px; display: flex; align-items: center; padding: 0 12px; font-size: 14.5px; font-weight: 700; color: var(--paper); }}
  .diag-body {{ flex: 1; display: flex; align-items: center; padding: 10px 12px; font-size: 15px; font-weight: 600; line-height: 1.44; color: var(--ink); }}

  /* Regression Visual Split */
  .reg-split {{
    position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px;
    border-top: 1px solid var(--hairline);
    display: grid; grid-template-columns: 564px 588px;
  }}
  .reg-left {{ border-right: 1px solid var(--hairline); padding: 16px 28px 0 0; display: flex; flex-direction: column; }}
  .reg-right {{ padding: 16px 0 0 32px; display: flex; flex-direction: column; }}
  .reg-tag {{ font-size: 14.5px; font-weight: 700; letter-spacing: 1.2px; color: var(--muted); margin-bottom: 14px; }}
  .reg-kpis {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; padding-bottom: 16px; border-bottom: 1px solid var(--rule-soft); margin-bottom: 12px; }}
  .reg-val {{ font-size: 40px; font-weight: 700; color: var(--primary); line-height: 1.05; margin-bottom: 6px; }}
  .reg-lbl {{ font-size: 16px; font-weight: 700; color: var(--ink); margin-bottom: 4px; }}
  .reg-note {{ font-size: 14.5px; line-height: 1.40; color: var(--muted); }}
  .reg-notes {{ margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--rule-soft); }}

  /* Curve + Minibar 3-Column Dashboard */
  .cmd-hdrs {{ position: absolute; left: 64px; top: 125px; width: 1152px; display: grid; grid-template-columns: 564px 274px 274px; gap: 20px; }}
  .cmd-hdr {{ height: 38px; background: var(--mist); display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 700; color: var(--primary); }}
  .cmd-body {{ position: absolute; left: 64px; top: 176px; width: 1152px; height: 476px; display: grid; grid-template-columns: 564px 274px 274px; gap: 20px; }}
  .cmd-cards {{ display: flex; flex-direction: column; gap: 16px; }}
  .cmd-card {{ flex: 1; padding: 16px; display: flex; flex-direction: column; justify-content: center; gap: 6px; }}
  .cmd-code {{ font-size: 14.5px; font-weight: 700; }}
  .cmd-ctitle {{ font-size: 18px; font-weight: 700; color: var(--primary); }}
  .cmd-ctext {{ font-size: 15px; line-height: 1.44; color: var(--ink); }}

  /* Two-Column Contrast (Direction B Sharp-90 Framed OR Open) */
  .tcc-grid {{ position: absolute; left: 64px; top: 125px; width: 1152px; display: grid; grid-template-columns: 552px 552px; gap: 48px; align-items: start; }}
  .tcc-box {{ border: 1.4px solid var(--primary); background: var(--paper); }}
  .tcc-box.accent {{ border-color: var(--accent); }}
  .tcc-hdr {{ padding: 12px 20px; background: var(--primary); color: var(--paper); font-size: 20.5px; font-weight: 700; }}
  .tcc-hdr.accent {{ background: var(--accent); }}
  .tcc-open-hdr {{ font-size: 24px; font-weight: 700; color: var(--primary); margin-bottom: 16px; }}
  .tcc-open-hdr.accent {{ color: var(--accent); }}
  .tcc-body {{ padding: 20px 22px 22px 22px; }}

  /* Direction B Research-Report / Grant-Defense Native Structural Grammar (v8.0.0 — 100% Native Editable!) */
  .db-stage {{ display: flex; flex-direction: column; justify-content: space-between; gap: 14px; }}
  .db-grid-2 {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 36px; align-items: stretch; }}
  .db-mat-2 {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 18px 28px; }}
  .db-mat-3 {{ flex: 1; display: grid; grid-template-columns: repeat(3, 1fr); grid-template-rows: 1fr 1fr; gap: 16px 22px; }}
  .db-mod {{
    border: 1.4px solid var(--primary); background: var(--paper);
    display: flex; flex-direction: column; min-width: 0;
  }}
  .db-mod.accent {{ border-color: var(--accent); }}
  .db-mod-hdr {{
    height: 46px; padding: 0 20px; background: var(--primary); color: var(--paper);
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    font-size: 20px; font-weight: 700; flex-shrink: 0; white-space: nowrap;
  }}
  .db-mod-hdr.compact {{ height: 40px; padding: 0 16px; font-size: 18.5px; }}
  .db-mod-hdr.accent {{ background: var(--accent); }}
  .db-mod-tag {{ font-size: 16.5px; font-weight: 700; color: {_blend(p.paper, p.primary, 0.85)}; white-space: nowrap; }}
  .db-mod-hdr.accent .db-mod-tag {{ color: var(--paper); }}
  .db-mod-body {{ flex: 1; padding: 18px 22px; display: flex; flex-direction: column; gap: 12px; background: var(--paper); }}
  .db-mod-body.has-vis {{ padding: 8px 20px 10px 20px; gap: 8px; }}
  .db-mod-body.has-vis ul.beamer-list.db-bullets {{ gap: 8px; }}
  .db-mod-body.has-vis ul.beamer-list.db-bullets li {{ font-size: 18.8px; line-height: 1.36; }}
  .db-mod-body.compact {{ padding: 14px 16px; gap: 8px; }}
  .db-mod-vis {{
    display: flex; align-items: center; justify-content: center;
    padding: 2px 2px 8px 2px; border-bottom: 1px solid var(--rule-soft); margin-bottom: 2px; flex-shrink: 0;
  }}
  .db-step-vis {{
    display: flex; align-items: center; justify-content: center;
    padding: 4px 0 6px 0; margin: 6px 0 10px 0;
    border-top: 1px solid var(--rule-soft); border-bottom: 1px solid var(--rule-soft);
  }}
  .db-hub-vis {{
    display: flex; align-items: center; justify-content: center;
    padding: 4px 0 8px 0; border-bottom: 1px solid var(--rule-soft); flex-shrink: 0;
  }}
  .db-mod-sub {{ font-size: 18px; font-weight: 700; color: var(--muted); }}
  .db-mod-txt {{ font-size: 19.5px; line-height: 1.46; color: var(--ink); }}
  .db-mod-txt.compact {{ font-size: 18px; line-height: 1.42; }}
  .db-bot-cap {{
    border-top: 1.4px solid var(--primary); padding-top: 10px;
    font-size: 19px; font-weight: 700; color: var(--primary); flex-shrink: 0;
  }}
  .db-band-stack {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 16px; }}
  .db-band {{
    flex: 1; border: 1.3px solid var(--primary); background: var(--paper);
    display: grid; grid-template-columns: 276px 1fr; align-items: stretch;
  }}
  .db-band.accent {{ border-color: var(--accent); }}
  .db-band-tab {{
    background: var(--primary); color: var(--paper); padding: 16px 20px;
    display: flex; flex-direction: column; justify-content: center; gap: 6px;
  }}
  .db-band-tab.accent {{ background: var(--accent); }}
  .db-band-code {{ font-family: var(--font-display); font-size: 26px; font-weight: 700; line-height: 1.05; color: var(--paper); }}
  .db-band-title {{ font-size: 20px; font-weight: 700; line-height: 1.26; color: var(--paper); }}
  .db-band-sub {{ font-size: 16px; color: {_blend(p.paper, p.primary, 0.82)}; }}
  .db-band-body {{ padding: 16px 24px; display: flex; align-items: center; background: var(--paper); }}

  /* Direction B Native Process Flowchart (100% Native Boxes + Native OOXML Arrows) */
  .db-proc-row {{ flex: 1; display: flex; align-items: stretch; gap: 0; }}
  .db-step {{
    flex: 1; min-width: 0; border: 1.4px solid var(--primary); background: var(--paper);
    display: flex; flex-direction: column;
  }}
  .db-step.accent {{ border-color: var(--accent); }}
  .db-step-hdr {{
    height: 44px; padding: 0 16px; background: var(--primary); color: var(--paper);
    display: flex; align-items: center; font-size: 18.5px; font-weight: 700; flex-shrink: 0;
  }}
  .db-step-hdr.accent {{ background: var(--accent); }}
  .db-step-body {{ flex: 1; padding: 18px 18px 16px 18px; display: flex; flex-direction: column; justify-content: space-between; gap: 14px; background: var(--paper); }}
  .db-step-title {{ font-size: 20.5px; font-weight: 700; line-height: 1.28; color: var(--primary); }}
  .db-step.accent .db-step-title {{ color: var(--accent); }}
  .db-step-rule {{ height: 1px; background: var(--hairline); flex-shrink: 0; }}
  .db-step-txt {{ font-size: 19px; line-height: 1.46; color: var(--ink); }}
  .db-step-txt.dense {{ font-size: 17px; line-height: 1.40; }}
  .db-step-out {{
    border-top: 1.2px solid var(--primary); padding-top: 10px;
    font-size: 17px; font-weight: 700; color: var(--primary);
  }}
  .db-step-out.accent {{ border-top-color: var(--accent); color: var(--accent); }}
  .db-proc-bar {{
    height: 46px; padding: 0 22px; background: var(--primary); color: var(--paper);
    display: flex; align-items: center; font-size: 18.5px; font-weight: 600; flex-shrink: 0;
  }}
  .db-arrow-h {{ display: flex; align-items: center; align-self: center; flex-shrink: 0; padding: 0 3px; }}
  .db-arrow-v {{ display: flex; flex-direction: column; align-items: center; justify-content: center; flex-shrink: 0; }}

  /* Direction B Native Hub Architecture (Converge / Diverge — ZERO side-accent slop cards!) */
  .db-hub-wrap {{ flex: 1; display: flex; align-items: stretch; gap: 0; }}
  .db-hub-box {{
    width: 364px; flex-shrink: 0; border: 1.8px solid var(--primary); background: var(--paper);
    display: flex; flex-direction: column; align-self: center; min-height: 344px;
  }}
  .db-hub-box.has-vis {{ align-self: stretch; }}
  .db-hub-hdr {{
    height: 46px; padding: 0 20px; background: var(--primary); color: var(--paper);
    display: flex; align-items: center; font-size: 18.5px; font-weight: 700; letter-spacing: 0.6px; flex-shrink: 0;
  }}
  .db-hub-body {{ flex: 1; padding: 18px 20px 20px 20px; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; background: var(--paper); }}
  .db-hub-title {{ font-family: var(--font-display); font-size: 25px; font-weight: 700; line-height: 1.26; color: var(--primary); }}
  .db-hub-txt {{ font-size: 19px; line-height: 1.48; color: var(--ink); }}
  .db-hub-bus {{ width: 68px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; gap: 0; }}
  .db-bus-bracket {{ width: 16px; height: 74%; border-top: 1.6px solid var(--primary); border-bottom: 1.6px solid var(--primary); border-right: 1.6px solid var(--primary); flex-shrink: 0; }}
  .db-hub-wrap.diverge .db-bus-bracket {{ border-right: none; border-left: 1.6px solid var(--primary); }}
  .db-br-stack {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 14px; }}
  .db-br {{
    flex: 1; border: 1.3px solid var(--primary); background: var(--paper);
    display: grid; grid-template-columns: 62px 1fr; align-items: stretch;
  }}
  .db-br.accent {{ border-color: var(--accent); }}
  .db-br-code {{
    background: var(--primary); color: var(--paper);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--font-display); font-size: 22px; font-weight: 700;
  }}
  .db-br-code.accent {{ background: var(--accent); }}
  .db-br-body {{ padding: 12px 18px; display: flex; flex-direction: column; justify-content: center; gap: 5px; background: var(--paper); }}
  .db-br-body.dense {{ padding: 8px 14px; gap: 3px; }}
  .db-br-top {{ display: flex; align-items: baseline; justify-content: space-between; gap: 12px; }}
  .db-br-title {{ font-size: 20px; font-weight: 700; color: var(--primary); }}
  .db-br.accent .db-br-title {{ color: var(--accent); }}
  .db-br-metric {{ font-size: 19px; font-weight: 700; color: var(--accent); white-space: nowrap; }}
  .db-br-txt {{ font-size: 18.5px; line-height: 1.40; color: var(--ink); }}
  .db-br-txt.dense {{ font-size: 16.5px; line-height: 1.34; }}

  /* Direction B Native Pyramid / Screening Funnel */
  .db-pyr-stack {{ flex: 1; display: flex; flex-direction: column; justify-content: space-between; gap: 12px; }}
  .db-pyr-row {{ flex: 1; display: flex; align-items: center; gap: 10px; }}
  .db-pyr-bar-wrap {{ width: 400px; flex-shrink: 0; display: flex; justify-content: center; align-items: stretch; height: 100%; }}
  .db-pyr-bar {{
    height: 100%; display: flex; align-items: center; justify-content: center; padding: 0 14px;
    font-family: var(--font-display); font-size: 21px; font-weight: 700; text-align: center;
  }}
  .db-pyr-desc {{
    flex: 1; height: 100%; border: 1.3px solid var(--primary); background: var(--paper);
    padding: 10px 18px; display: flex; flex-direction: column; justify-content: center; gap: 4px;
  }}
  .db-pyr-title {{ font-size: 19.5px; font-weight: 700; color: var(--primary); }}
  .db-pyr-txt {{ font-size: 18px; line-height: 1.38; color: var(--ink); }}

  /* Direction B Research Report Synthesis (`research_report_synthesis` — Pure Flex Column: ZERO overlap possible!) */
  .rrs-wrap {{
    position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px;
    display: flex; flex-direction: column; gap: 14px;
  }}
  .rrs-lead {{
    flex-shrink: 0; border-bottom: 1.2px solid var(--hairline); padding-bottom: 10px;
  }}
  .rrs-lead ul.beamer-list {{ gap: 7px; }}
  .rrs-lead ul.beamer-list li {{ font-size: 19.5px; line-height: 1.38; }}
  .rrs-stage {{ flex: 1; min-height: 0; }}
  .rrs-bot-solid {{
    flex-shrink: 0; height: 46px; background: var(--primary); color: var(--paper);
    display: flex; align-items: center; padding: 0 22px; font-size: 18px; font-weight: 600;
  }}
  .rrs-bot-solid strong {{ color: {_blend(p.accent, "#FFFFFF", 0.35)}; font-weight: 700; }}
  .rrs-bot-outlined {{
    flex-shrink: 0; height: 46px; background: var(--paper); border: 1.4px solid var(--primary);
    color: var(--primary); display: flex; align-items: center; padding: 0 22px; font-size: 18px; font-weight: 600;
  }}
  .rrs-bot-hair {{
    flex-shrink: 0; height: 44px; border-top: 1.5px solid var(--primary);
    color: var(--primary); display: flex; align-items: center; font-size: 18px; font-weight: 600;
  }}
  .rrs-zones-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 32px; height: 100%; align-items: stretch; }}
  .rrs-zones-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; height: 100%; align-items: stretch; }}
  .rrs-zones-65-35 {{ display: grid; grid-template-columns: 726px 394px; gap: 32px; height: 100%; align-items: stretch; }}

  /* Dark Primary Sidebar Split (`dark_sidebar_split`) */
  .dsb-left {{
    position: absolute; left: 0; top: 0; width: 396px; height: 720px;
    background: var(--primary); padding: 48px 36px 42px 44px;
    display: flex; flex-direction: column; justify-content: flex-start;
  }}
  .dsb-title {{ font-family: var(--font-display); font-size: 33px; font-weight: 700; line-height: 1.22; color: var(--paper); margin-bottom: 26px; }}
  .dsb-kpis {{ display: flex; flex-direction: column; }}
  .dsb-kpi {{ border-top: 1px solid {_blend(p.paper, p.primary, 0.24)}; padding: 16px 0; }}
  .dsb-kpi-lbl {{ font-size: 15.5px; color: {_blend(p.paper, p.primary, 0.76)}; margin-bottom: 4px; }}
  .dsb-kpi-val {{ font-family: var(--font-display); font-size: 40px; font-weight: 700; line-height: 1.10; color: var(--paper); margin-bottom: 4px; }}
  .dsb-kpi-note {{ font-size: 14.5px; line-height: 1.42; color: {_blend(p.paper, p.primary, 0.74)}; }}
  .dsb-right {{ position: absolute; left: 436px; top: 42px; width: 780px; height: 618px; display: flex; flex-direction: column; justify-content: space-between; }}
  .dsb-exhibit {{ width: 780px; height: 424px; }}
  .dsb-exhibit.full {{ height: 590px; }}
  .dsb-bot {{
    border-top: 1px solid var(--hairline); padding-top: 16px;
    display: grid; grid-template-columns: 290px 1fr; gap: 28px; align-items: start;
  }}
  .dsb-bot.single {{ grid-template-columns: 1fr; }}
  .dsb-bm-lbl {{ font-size: 15.5px; font-weight: 700; color: var(--primary); margin-bottom: 4px; }}
  .dsb-bm-val {{ font-size: 44px; font-weight: 700; line-height: 1.04; color: var(--accent); margin-bottom: 6px; }}
  .dsb-bm-note {{ font-size: 14.5px; line-height: 1.42; color: var(--muted); }}
  .dsb-imp {{ border-left: 1px solid var(--hairline); padding-left: 24px; font-size: 17px; line-height: 1.54; color: var(--ink); }}
  .dsb-imp strong {{ color: var(--primary); font-weight: 700; }}
  .dsb-footer {{ position: absolute; left: 436px; right: 64px; top: 676px; height: 24px; display: flex; align-items: center; justify-content: space-between; }}

  /* Editorial Monograph Spread (`section_monolith`) */
  .sec-spread {{ position: absolute; left: 64px; top: 60px; width: 1152px; height: 590px; display: grid; grid-template-columns: 472px 1fr; }}
  .sec-left {{ border-right: 1px solid var(--hairline); padding: 20px 46px 20px 0; display: flex; flex-direction: column; justify-content: space-between; }}
  .sec-num {{ font-family: var(--font-cover); font-size: 124px; font-weight: 400; line-height: 1.0; color: var(--accent); margin-bottom: 20px; }}
  .sec-rule {{ width: 48px; height: 2.5px; background: var(--primary); margin-bottom: 20px; }}
  .sec-h1 {{ font-family: var(--font-cover); font-size: 42px; font-weight: 700; line-height: 1.22; color: var(--primary); margin-bottom: 16px; }}
  .sec-sub {{ font-size: 19px; line-height: 1.56; color: var(--muted); }}
  .sec-seal {{ width: 36px; height: 36px; background: var(--accent); color: var(--paper); display: flex; align-items: center; justify-content: center; font-size: 15px; font-weight: 700; }}
  .sec-right {{ padding: 36px 0 20px 52px; display: grid; grid-template-columns: 1fr 208px; gap: 36px; align-content: start; }}
  .sec-right.no-marg {{ grid-template-columns: 1fr; }}
  .sec-marg {{ border-left: 1px solid var(--rule-soft); padding-left: 18px; display: flex; flex-direction: column; gap: 22px; }}
  .sec-marg-k {{ font-size: 15px; font-weight: 700; letter-spacing: 0.6px; color: var(--accent); margin-bottom: 4px; }}
  .sec-marg-v {{ font-size: 15.5px; line-height: 1.50; color: var(--muted); }}

  /* Small Multiples + Solid Key Takeaway Anchor (`small_multiples_grid`) */
  .smg-top {{ position: absolute; left: 64px; top: 125px; width: 1152px; min-height: 98px; display: grid; grid-template-columns: 142px 1fr; gap: 24px; align-items: stretch; }}
  .smg-anchor {{ background: var(--primary); color: var(--paper); padding: 14px 16px; display: flex; flex-direction: column; justify-content: center; font-size: 18px; font-weight: 700; line-height: 1.25; }}
  .smg-lead {{ border-top: 1px solid var(--hairline); border-bottom: 1px solid var(--hairline); padding: 10px 0; display: flex; align-items: center; }}
  .smg-grid {{ position: absolute; left: 64px; top: 238px; width: 1152px; height: 414px; display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 16px 26px; }}
  .smg-grid.tall {{ top: 125px; height: 528px; }}
  .smg-panel {{ display: flex; flex-direction: column; border: 1px solid var(--rule-soft); }}
  .smg-phdr {{ height: 32px; background: var(--mist); padding: 0 14px; display: flex; align-items: center; font-size: 14.5px; font-weight: 700; color: var(--primary); }}
  .smg-phdr.focal {{ background: var(--accent); color: var(--paper); }}
  .smg-pbody {{ flex: 1; padding: 8px 10px 4px 10px; display: flex; align-items: center; justify-content: center; }}

  /* KPI -> Arrow -> Dashed Layered Architecture (`kpi_architecture_split`) */
  .kas-wrap {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; display: grid; grid-template-columns: 360px 64px 728px; align-items: center; }}
  .kas-kpis {{ display: flex; flex-direction: column; gap: 20px; }}
  .kas-kpi-row {{ display: grid; grid-template-columns: 122px 1fr; gap: 14px; align-items: center; padding-bottom: 16px; border-bottom: 1px solid var(--rule-soft); }}
  .kas-kpi-row:last-child {{ border-bottom: none; }}
  .kas-num {{ font-family: var(--font-display); font-size: 32px; font-weight: 700; color: var(--accent); line-height: 1.05; }}
  .kas-desc-h {{ font-size: 16.5px; font-weight: 700; color: var(--primary); margin-bottom: 3px; }}
  .kas-desc-p {{ font-size: 15px; line-height: 1.38; color: var(--muted); }}
  .kas-arch {{ border: 1.4px dashed var(--accent); padding: 20px 22px; display: flex; flex-direction: column; gap: 14px; }}
  .kas-arch-title {{ font-size: 18px; font-weight: 700; color: var(--primary); text-align: center; }}
  .kas-layer {{ border: 1.2px solid var(--primary); padding: 14px 18px; background: var(--paper); }}
  .kas-layer.solid {{ background: var(--primary); color: var(--paper); border-color: var(--primary); }}
  .kas-layer.tint {{ background: var(--paper); border-color: var(--hairline); }}
  .kas-layer-h {{ font-size: 17px; font-weight: 700; margin-bottom: 4px; color: var(--primary); }}
  .kas-layer.solid .kas-layer-h {{ color: var(--paper); }}
  .kas-layer-d {{ font-size: 15px; line-height: 1.42; color: var(--ink); }}
  .kas-layer.solid .kas-layer-d {{ color: {_blend(p.paper, p.primary, 0.84)}; }}

  /* Strategy / Table + Radar Evidence Split (`strategy_evidence_split`) */
  .ses-wrap {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; display: grid; grid-template-columns: 580px 524px; gap: 48px; align-items: start; }}
  .ses-sub {{ font-size: 16px; font-weight: 700; letter-spacing: 0.6px; color: var(--accent); margin-bottom: 12px; }}

  /* Clean Asymmetric Thesis, Booktabs Table Spread & Conclusion Synthesis */
  .th-wrap {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; display: grid; grid-template-columns: 380px 716px; gap: 56px; }}
  .th-left {{ border-right: 1px solid var(--hairline); padding-right: 36px; display: flex; flex-direction: column; justify-content: space-between; }}
  .th-q {{ font-family: var(--font-display); font-size: 29px; font-weight: 700; line-height: 1.36; color: var(--primary); }}
  .bts-wrap {{ position: absolute; left: 64px; top: 125px; width: 1152px; display: grid; grid-template-columns: 760px 344px; gap: 48px; align-items: start; }}
  .bts-wrap.full {{ grid-template-columns: 1fr; }}
  .con-wrap {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; display: grid; grid-template-columns: 730px 366px; gap: 56px; }}
  .con-item {{ display: grid; grid-template-columns: 56px 1fr; gap: 16px; padding-bottom: 18px; margin-bottom: 18px; border-bottom: 1px solid var(--rule-soft); }}
  .con-item:last-child {{ border-bottom: none; }}
  .con-idx {{ font-family: var(--font-display); font-size: 38px; font-weight: 700; color: var(--accent); line-height: 1.04; }}
  .con-side {{ border-left: 1px solid var(--hairline); padding-left: 30px; }}

  /* Magazine Spread (`magazine_spread`) — Exact R2..R8 Bounds & Readable 13.5-15pt Metadata */
  .mag-wrap {{
    position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px;
    display: grid; grid-template-columns: 492px 612px; gap: 48px; align-items: stretch;
  }}
  .mag-left {{
    border-right: 1px solid var(--hairline); padding: 4px 40px 6px 0;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .mag-hero-val {{
    font-family: var(--font-cover); font-size: 92px; font-weight: 700; line-height: 0.96;
    letter-spacing: -2.0px; color: var(--accent); margin-bottom: 14px;
  }}
  .mag-hero-lbl {{ font-size: 24px; font-weight: 700; line-height: 1.28; color: var(--primary); margin-bottom: 10px; }}
  .mag-hero-cap {{ font-size: 19.5px; line-height: 1.46; color: var(--ink); }}
  .mag-quote-box {{
    border-left: 3.5px solid var(--accent); padding-left: 24px; margin-top: 6px;
  }}
  .mag-quote {{
    font-family: var(--font-cover); font-size: 30px; font-weight: 700; line-height: 1.36;
    color: var(--primary); margin-bottom: 16px;
  }}
  .mag-qattr {{ font-size: 17.5px; font-weight: 700; letter-spacing: 0.4px; color: var(--accent); }}
  .mag-submetrics {{
    border-top: 1.2px solid var(--primary); padding-top: 14px;
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px;
  }}
  .mag-sm-val {{ font-family: var(--font-display); font-size: 34px; font-weight: 700; line-height: 1.04; color: var(--primary); }}
  .mag-sm-lbl {{ font-size: 18px; font-weight: 700; color: var(--ink); margin-top: 4px; }}
  .mag-sm-note {{ font-size: 16.5px; line-height: 1.36; color: var(--muted); margin-top: 3px; }}
  .mag-right {{
    padding-top: 4px; display: flex; flex-direction: column; justify-content: flex-start; gap: 14px;
  }}
  .mag-right table.booktabs-tbl.compact {{ font-size: 17.5px; }}
  .mag-right table.booktabs-tbl.compact th,
  .mag-right table.booktabs-tbl.compact td {{ padding: 7px 12px; }}
  .mag-rhdr {{ font-size: 21px; font-weight: 700; color: var(--primary); letter-spacing: 0.2px; }}

  /* Compositional Visual Design Paradigm (`composed_grid` — Locked R2=125px .. R8=653px) */
  .cg-stage {{ position: absolute; left: 64px; top: 125px; width: 1152px; height: 528px; }}
  .cg-stage.with-strip {{ height: 468px; }}
  .cg-stage.div-hairline {{ padding-top: 6px; }}
  .cg-split-65-35 {{ display: grid; grid-template-columns: 726px 386px; gap: 40px; height: 100%; align-items: start; }}
  .cg-split-35-65 {{ display: grid; grid-template-columns: 386px 726px; gap: 40px; height: 100%; align-items: start; }}
  .cg-split-50-50 {{ display: grid; grid-template-columns: 556px 556px; gap: 40px; height: 100%; align-items: start; }}
  .cg-columns-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 36px; height: 100%; align-items: start; }}
  .cg-columns-3.open-hair {{ grid-template-columns: 360px 396px 396px; gap: 0; }}
  .cg-grid-2x2 {{ display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 22px 34px; height: 100%; }}
  .cg-stack {{ display: flex; flex-direction: column; gap: 22px; height: 100%; }}
  .cg-stack-bot {{ flex: 1; display: grid; grid-template-columns: 1fr 1fr; gap: 36px; align-items: start; }}
  .cg-div-right {{ border-right: 1px solid var(--hairline); padding-right: 26px; }}
  .cg-div-left {{ border-left: 1px solid var(--hairline); padding-left: 26px; }}
  .cg-col3-mid {{ border-left: 1px solid var(--hairline); padding-left: 24px; padding-right: 12px; }}
  .cg-col3-last {{ border-left: 1px solid var(--hairline); padding-left: 24px; }}
  .cg-col3-first {{ padding-right: 12px; }}
  .cg-zone {{ display: flex; flex-direction: column; gap: 14px; }}
  .cg-zone.cg-align-pad {{ padding-top: 20px; padding-bottom: 20px; }}
  .cg-zone.s-tinted {{ background: var(--paper); border: 1.3px solid var(--primary); padding: 20px 22px; }}
  .cg-zone.s-tinted.focal {{ background: var(--paper); border: 1.5px solid var(--accent); }}
  .cg-zone.s-outlined {{ background: var(--paper); border: 1.3px solid var(--primary); padding: 20px 22px; }}
  .cg-zone.s-outlined.focal {{ border-color: var(--accent); }}
  .cg-zone.s-framed {{ background: var(--paper); border: 1.4px solid var(--primary); padding: 0; gap: 0; }}
  .cg-zone.s-framed.focal {{ border-color: var(--accent); }}
  .cg-zone.s-dashed {{ background: var(--paper); border: 1.4px dashed var(--accent); padding: 20px 22px; }}
  .cg-zone.s-solid {{ background: var(--primary); color: var(--paper); padding: 20px 22px; }}
  .cg-zhdr {{ font-size: 21px; font-weight: 700; letter-spacing: 0.2px; color: var(--primary); }}
  .cg-zhdr.focal {{ color: var(--accent); }}
  .cg-zone.s-solid .cg-zhdr {{ color: var(--paper); }}
  .cg-zsub {{ font-size: 18px; font-weight: 700; letter-spacing: 0.3px; color: var(--accent); margin-top: -6px; }}
  .cg-ztxt {{ font-size: 19.5px; line-height: 1.48; color: var(--ink); }}
  .cg-zone.s-solid .cg-ztxt {{ color: var(--paper); }}
  .cg-mstack {{ display: flex; flex-direction: column; gap: 16px; }}
  .cg-mitem {{ border-top: 1px solid var(--rule-soft); padding-top: 14px; }}
  .cg-mitem:first-child {{ border-top: none; padding-top: 0; }}
  .cg-zone.s-solid .cg-mitem {{ border-top-color: {_blend(p.paper, p.primary, 0.24)}; }}
  .cg-mval {{ font-family: var(--font-display); font-size: 46px; font-weight: 700; line-height: 1.04; color: var(--accent); }}
  .cg-zone.s-solid .cg-mval {{ color: var(--paper); }}
  .cg-mlbl {{ font-size: 18.5px; font-weight: 700; color: var(--primary); margin-top: 5px; }}
  .cg-zone.s-solid .cg-mlbl {{ color: {_blend(p.paper, p.primary, 0.88)}; }}
  .cg-mnote {{ font-size: 17px; line-height: 1.40; color: var(--muted); margin-top: 3px; }}
  .cg-zone.s-solid .cg-mnote {{ color: {_blend(p.paper, p.primary, 0.78)}; }}
  .cg-strip-hair {{
    position: absolute; left: 64px; right: 64px; top: 605px; height: 48px;
    border-top: 1.5px solid var(--primary); display: flex; align-items: center;
    font-size: 18.5px; font-weight: 600; color: var(--primary);
  }}
  .cg-strip-hair strong {{ color: var(--accent); font-weight: 700; }}
"""


def _slide_meta_attrs(sdata: Dict[str, Any], deck_spec: Optional[Dict[str, Any]] = None) -> str:
    ds = deck_spec or {}
    attrs: List[str] = []
    notes = str(sdata.get("speaker_notes") or "").strip()
    if notes:
        b64_n = base64.b64encode(notes.encode("utf-8")).decode("ascii")
        attrs.append(f'data-speaker-notes-b64="{b64_n}"')
    rev = bool(sdata.get("progressive_reveal", ds.get("progressive_reveal", False)))
    if rev:
        attrs.append('data-progressive-reveal="1"')
        if bool(sdata.get("dim_after_reveal", ds.get("dim_after_reveal", False))):
            attrs.append('data-dim-after-reveal="1"')
        rmode = str(sdata.get("reveal_mode") or "auto")
        attrs.append(f'data-reveal-mode="{_esc(rmode)}"')
    return (" " + " ".join(attrs)) if attrs else ""


def _render_slide_html(
    sdata: Dict[str, Any],
    idx: int,
    vs: VisualSystem,
    base_dir: Path,
    deck_frame_style: str,
    *,
    deck_spec: Optional[Dict[str, Any]] = None,
) -> str:
    layout = str(sdata.get("layout", "empirical_figure_dominant"))
    deck_native_charts = bool((deck_spec or {}).get("native_charts", False))
    deck_art_style = str((deck_spec or {}).get("art_style") or "").strip().lower()
    s_attrs = _slide_meta_attrs(sdata, deck_spec)
    e_cols = vs.palette.get_entity_colors()
    e_tints = vs.palette.get_entity_tints()
    body_parts: List[str] = []

    def _fig(obj: Dict[str, Any], w_px: int, h_px: int) -> str:
        return _figure_or_svg(obj, vs, w_px, h_px, base_dir, deck_native_charts=deck_native_charts, deck_art_style=deck_art_style)

    if layout == "cover_editorial":
        has_plate = bool(sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"))
        left_cls = "cov-left" if has_plate else "cov-left wide"
        kicker_html = f'<div class="cov-kicker">{_esc(sdata["kicker"].upper())}</div>' if sdata.get("kicker") else ""
        raw_title = str(sdata.get("title", ""))
        if "\n" in raw_title:
            title_html = _esc(raw_title).replace("\n", "<br/>")
        elif "：" in raw_title and len(raw_title) >= 14:
            p1, p2 = raw_title.split("：", 1)
            title_html = f"{_esc(p1)}：<br/>{_esc(p2)}"
        else:
            title_html = _esc(raw_title)
        sub_html = f'<p class="cov-sub">{_esc(sdata["subtitle"])}</p>' if sdata.get("subtitle") else ""
        metas = list(sdata.get("meta_phrases") or [])
        m_left_v = _esc(metas[0]) if len(metas) > 0 else ""
        m_left_s = _esc(metas[1]) if len(metas) > 1 else ""
        m_right_v = _esc(sdata.get("meta_phrase", ""))
        m_right_s = _esc(metas[2]) if len(metas) > 2 else ""
        left_col = (
            f'<div class="cov-meta-col">'
            f'{f"<div class=cov-meta-v>{m_left_v}</div>" if m_left_v else ""}'
            f'{f"<div class=cov-meta-s>{m_left_s}</div>" if m_left_s else ""}'
            f"</div>"
        )
        right_col = (
            f'<div class="cov-meta-col" style="text-align:right;">'
            f'{f"<div class=cov-meta-v>{m_right_v}</div>" if m_right_v else ""}'
            f'{f"<div class=cov-meta-s>{m_right_s}</div>" if m_right_s else ""}'
            f"</div>"
        )
        meta_html = f'<div class="cov-meta">{left_col}{right_col}</div>' if (m_left_v or m_left_s or m_right_v or m_right_s) else ""
        body_parts.append(f'<div class="{left_cls}">{kicker_html}<h1 class="cov-h1">{title_html}</h1>{sub_html}{meta_html}</div>')
        if has_plate:
            plate_h = 540 if sdata.get("chart_spec") else 594
            plate_w = 432 if sdata.get("chart_spec") else 460
            plate_svg = _figure_or_svg(sdata, vs, plate_w, plate_h, base_dir, deck_art_style=deck_art_style)
            if sdata.get("chart_spec"):
                plate_cap = _esc((sdata.get("chart_spec") or {}).get("plate_title", "FIG. 01 — ARCHITECTURAL PLATE"))
                plate_scale = _esc((sdata.get("chart_spec") or {}).get("plate_scale", "1 : 200"))
                body_parts.append(f'<div class="cov-art" style="justify-content:space-between;align-items:stretch;"><div class="cov-plate-hdr"><span>{plate_cap}</span><span>{plate_scale}</span></div>{plate_svg}</div>')
            else:
                body_parts.append(f'<div class="cov-art">{plate_svg}</div>')

    elif layout == "empirical_figure_dominant":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        side_blocks = list(sdata.get("side_blocks") or [])
        side_bullets = list(sdata.get("bullets") or [])
        bottom_metrics = list(sdata.get("bottom_metrics") or [])
        if side_blocks or side_bullets:
            fig_html = _fig(sdata, 742, 520)
            body_parts.append(f'<div class="emp-split-fig">{fig_html}</div>')
            rail_items: List[str] = []
            for sb in side_blocks[:3]:
                sub_h = f'<div class="side-blk-sub">{_esc(sb["subhead"])}</div>' if sb.get("subhead") else ""
                rail_items.append(f'<div class="side-blk"><div class="side-blk-h">{_esc(sb.get("title", ""))}</div>{sub_h}<p class="side-blk-p">{_esc(sb.get("text", ""))}</p></div>')
            if side_bullets:
                if sdata.get("right_title"):
                    rail_items.append(f'<div class="side-blk-h">{_esc(sdata["right_title"])}</div>')
                rail_items.append(_render_bullets_html(side_bullets, vs))
            body_parts.append(f'<div class="emp-split-rail">{"".join(rail_items)}</div>')
        else:
            has_k = bool(bottom_metrics)
            fig_html = _fig(sdata, 1152, 432 if has_k else 532)
            body_parts.append(f'<div class="emp-full {"with-kpis" if has_k else ""}">{fig_html}</div>')
            if has_k:
                k_items = []
                for bm in bottom_metrics[:3]:
                    acc = " accent" if bm.get("focal") else ""
                    k_items.append(
                        f'<div class="bot-kpi-item"><div class="bot-kpi-num{acc}">{_esc(bm.get("value", ""))}</div>'
                        f'<div><div class="bot-kpi-head">{_esc(bm.get("label", ""))}</div>'
                        f'<div class="bot-kpi-desc">{_esc(bm.get("note", ""))}</div></div></div>'
                    )
                body_parts.append(f'<div class="bot-kpi-strip">{"".join(k_items)}</div>')

    elif layout == "multi_panel_charts":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        panels = list(sdata.get("panels") or [])[:4]
        bottom_take = str(sdata.get("bottom_takeaway") or "").strip()
        grid_cls = "mp-grid22" if bottom_take else "mp-grid22 tall"
        slot_meta = [("mp-tl", 498, 192), ("mp-tr", 608, 192), ("mp-bl", 498, 188), ("mp-br", 608, 188)]
        cells_html: List[str] = []
        for idx_p, (pan, (c_cls, pw, ph)) in enumerate(zip(panels, slot_meta)):
            hdr = f'<div class="mp-hdr">{_esc(pan.get("title", ""))}</div>' if pan.get("title") else ""
            if pan.get("chart_spec") or pan.get("figure_path") or pan.get("illustration_spec") or pan.get("schematic"):
                inner = _figure_or_svg(pan, vs, pw, ph, base_dir)
            elif pan.get("bullets"):
                inner = _render_bullets_html(pan["bullets"], vs, extra_cls="compact")
            elif pan.get("table"):
                inner = _render_booktabs_table_html(pan["table"], vs, compact=True)
            else:
                inner = ""
            cells_html.append(f'<div class="mp-cell {c_cls}">{hdr}{inner}</div>')
        body_parts.append(f'<div class="{grid_cls}">{"".join(cells_html)}</div>')
        if bottom_take:
            bt_style = str(sdata.get("bottom_takeaway_style") or "solid")
            m_lead = re.match(r"^([^：:]{2,12}[：:])\s*(.*)$", bottom_take)
            sep_bt = "" if m_lead and m_lead.group(1).endswith("：") else " "
            bt_inner = f"<span><strong>{_esc(m_lead.group(1))}{sep_bt}</strong>{_esc(m_lead.group(2))}</span>" if m_lead else f"<span>{_esc(bottom_take)}</span>"
            bar_cls = "bottom-bar-outlined" if bt_style == "outlined" else "bottom-bar-solid"
            body_parts.append(f'<div class="{bar_cls}">{bt_inner}</div>')

    elif layout == "table_chart_diagnosis":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        if sdata.get("table"):
            body_parts.append(f'<div class="tcd-table">{_render_booktabs_table_html(sdata["table"], vs, compact=True)}</div>')
        fig_html = _figure_or_svg(sdata, vs, 696, 336, base_dir)
        body_parts.append(f'<div class="tcd-chart">{fig_html}</div>')
        tiles = []
        for i_d, blk in enumerate((sdata.get("diagnosis_blocks") or [])[:4]):
            ei = int(blk.get("entity", i_d)) % len(e_cols)
            col_e, tint_e = e_cols[ei], e_tints[ei]
            hdr_lbl = f"{blk.get('code', '')} {blk.get('tag') or blk.get('title') or ''}".strip()
            tiles.append(
                f'<div class="diag-tile" style="background:{tint_e};border:1px solid {col_e};">'
                f'<div class="diag-hdr" style="background:{col_e};">{_esc(hdr_lbl)}</div>'
                f'<div class="diag-body">{_esc(blk.get("text", ""))}</div></div>'
            )
        body_parts.append(f'<div class="tcd-diag">{"".join(tiles)}</div>')

    elif layout == "regression_visual_split":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        l_tag = f'<div class="reg-tag">{_esc(str(sdata.get("left_title", "")).upper())}</div>' if sdata.get("left_title") else ""
        kpis_html = ""
        l_ms = list(sdata.get("left_metrics") or sdata.get("metrics") or [])[:2]
        if l_ms:
            ks = [
                f'<div><div class="reg-val">{_esc(m.get("value", ""))}</div><div class="reg-lbl">{_esc(m.get("label", ""))}</div><div class="reg-note">{_esc(m.get("note", ""))}</div></div>'
                for m in l_ms
            ]
            kpis_html = f'<div class="reg-kpis">{"".join(ks)}</div>'
        l_fig = _mark_genuine_figure(render_chart_html_snippet(sdata["left_chart_spec"], vs, 536, 308)) if sdata.get("left_chart_spec") else ""

        r_tag = f'<div class="reg-tag">{_esc(str(sdata.get("right_title", "")).upper())}</div>' if sdata.get("right_title") else ""
        r_cs = sdata.get("right_chart_spec") or sdata.get("chart_spec")
        r_fig = _mark_genuine_figure(render_chart_html_snippet(r_cs, vs, 556, 316)) if r_cs else ""
        r_notes = list(sdata.get("takeaways") or sdata.get("bullets") or [])[:2]
        r_notes_html = f'<div class="reg-notes">{_render_bullets_html(r_notes, vs, extra_cls="compact")}</div>' if r_notes else ""
        body_parts.append(
            f'<div class="reg-split">'
            f'<div class="reg-left">{l_tag}{kpis_html}{l_fig}</div>'
            f'<div class="reg-right">{r_tag}{r_fig}{r_notes_html}</div>'
            f"</div>"
        )

    elif layout == "curve_minibar_dashboard":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        body_parts.append(
            '<div class="cmd-hdrs">'
            f'<div class="cmd-hdr">{_esc(sdata.get("left_title", "Trend"))}</div>'
            f'<div class="cmd-hdr">{_esc(sdata.get("mid_title", "Breakdown"))}</div>'
            f'<div class="cmd-hdr">{_esc(sdata.get("right_title", "Key Pattern"))}</div>'
            "</div>"
        )
        l_fig = _mark_genuine_figure(render_chart_html_snippet(sdata["left_chart_spec"], vs, 564, 476)) if sdata.get("left_chart_spec") else ""
        m_fig = _mark_genuine_figure(render_chart_html_snippet(sdata["mid_chart_spec"], vs, 274, 476)) if sdata.get("mid_chart_spec") else ""
        cards = []
        for it, tb in enumerate((sdata.get("takeaway_blocks") or [])[:3]):
            ei = int(tb.get("entity", it)) % len(e_cols)
            col_e, tint_e = e_cols[ei], e_tints[ei]
            cards.append(
                f'<div class="cmd-card" style="background:{tint_e};border:1px solid {col_e};">'
                f'<div class="cmd-code" style="color:{col_e};">{_esc(tb.get("code", ""))}</div>'
                f'<div class="cmd-ctitle">{_esc(tb.get("title", ""))}</div>'
                f'<div class="cmd-ctext">{_esc(tb.get("text", ""))}</div></div>'
            )
        body_parts.append(f'<div class="cmd-body"><div>{l_fig}</div><div>{m_fig}</div><div class="cmd-cards">{"".join(cards)}</div></div>')

    elif layout == "two_column_contrast":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        framed = str(sdata.get("frame_style") or deck_frame_style).lower() == "framed"
        lh = str(sdata.get("left_title", "")) + (f"（{sdata['left_subtitle']}）" if sdata.get("left_subtitle") else "")
        rh = str(sdata.get("right_title", "")) + (f"（{sdata['right_subtitle']}）" if sdata.get("right_subtitle") else "")
        lb = _render_bullets_html(sdata.get("left_bullets") or [], vs)
        rb = _render_bullets_html(sdata.get("right_bullets") or [], vs)
        if framed:
            body_parts.append(
                '<div class="tcc-grid">'
                f'<div class="tcc-box" data-pptx-name="STRUCTURAL_OUTLINE_BOX"><div class="tcc-hdr" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(lh)}</div><div class="tcc-body">{lb}</div></div>'
                f'<div class="tcc-box accent" data-pptx-name="STRUCTURAL_OUTLINE_BOX"><div class="tcc-hdr accent" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(rh)}</div><div class="tcc-body">{rb}</div></div>'
                "</div>"
            )
        else:
            body_parts.append(
                '<div class="tcc-grid">'
                f'<div><div class="tcc-open-hdr">{_esc(lh)}</div>{lb}</div>'
                f'<div><div class="tcc-open-hdr accent">{_esc(rh)}</div>{rb}</div>'
                "</div>"
            )

    elif layout == "dark_sidebar_split":
        s_metrics = list(sdata.get("sidebar_metrics") or sdata.get("metrics") or [])[:3]
        k_html = []
        for m in s_metrics:
            note_h = f'<div class="dsb-kpi-note">{_esc(m["note"])}</div>' if m.get("note") else ""
            k_html.append(
                f'<div class="dsb-kpi"><div class="dsb-kpi-lbl">{_esc(m.get("label", ""))}</div>'
                f'<div class="dsb-kpi-val">{_esc(m.get("value", ""))}</div>{note_h}</div>'
            )
        body_parts.append(
            f'<div class="dsb-left" data-pptx-name="STRUCTURAL_SOLID_BAR">'
            f'<h1 class="dsb-title">{_esc(sdata.get("title", ""))}</h1>'
            f'<div class="dsb-kpis">{"".join(k_html)}</div></div>'
        )
        bm = sdata.get("bottom_metric") or {}
        imp = str(sdata.get("implication") or sdata.get("bottom_takeaway") or "").strip()
        has_bot = bool(bm or imp)
        ex_h = 432 if has_bot else 586
        if sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"):
            ex_inner = _fig(sdata, 780, ex_h)
        elif sdata.get("table"):
            ex_inner = _render_booktabs_table_html(sdata["table"], vs, compact=True)
        else:
            ex_inner = _render_bullets_html(sdata.get("bullets") or [], vs)
        bot_html = ""
        if has_bot:
            bm_h = ""
            if bm:
                bm_h = (
                    f'<div><div class="dsb-bm-lbl">{_esc(bm.get("label", ""))}</div>'
                    f'<div class="dsb-bm-val">{_esc(bm.get("value", ""))}</div>'
                    f'<div class="dsb-bm-note">{_esc(bm.get("note", ""))}</div></div>'
                )
            imp_h = ""
            if imp:
                m_imp = re.match(r"^([^：:]{2,14}[：:])\s*(.*)$", imp)
                imp_inner = f"<strong>{_esc(m_imp.group(1))}</strong>{_esc(m_imp.group(2))}" if m_imp else _esc(imp)
                imp_h = f'<div class="dsb-imp">{imp_inner}</div>' if bm else f'<div style="font-size:15px;line-height:1.54;color:var(--ink);">{imp_inner}</div>'
            bot_html = f'<div class="dsb-bot {"single" if not bm else ""}">{bm_h}{imp_h}</div>'
        body_parts.append(f'<div class="dsb-right"><div class="dsb-exhibit {"full" if not has_bot else ""}">{ex_inner}</div>{bot_html}</div>')
        src = _format_source_html(sdata.get("source") or "")
        return (
            f'<section class="slide slide-{idx:02d}"{s_attrs}>\n' + "\n".join(body_parts) + "\n"
            f'<div class="dsb-footer"><div class="slide-source" style="max-width:680px;">{src}</div><div class="slide-folio">{idx:02d}</div></div>\n</section>'
        )

    elif layout == "section_monolith":
        sec_num = str(sdata.get("section_number") or f"{idx:02d}")
        sub_h = f'<p class="sec-sub">{_esc(sdata["subtitle"])}</p>' if sdata.get("subtitle") else ""
        seal_txt = str(sdata.get("seal_mark") or ("章" if spec_has_cjk(sdata) else sec_num))
        scope = list(sdata.get("scope_bullets") or sdata.get("bullets") or [])
        margs = list(sdata.get("marginalia") or [])[:3]
        marg_html = ""
        if margs:
            m_items = []
            for mi, mg in enumerate(margs, start=1):
                mk = mg.get("label", f"注 {mi:02d}") if isinstance(mg, dict) else f"注 {mi:02d}"
                mv = mg.get("text", "") if isinstance(mg, dict) else str(mg)
                m_items.append(f'<div><div class="sec-marg-k">{_esc(mk)}</div><div class="sec-marg-v">{_esc(mv)}</div></div>')
            marg_html = f'<div class="sec-marg">{"".join(m_items)}</div>'
        body_parts.append(
            '<div class="sec-spread">'
            f'<div class="sec-left"><div><div class="sec-num">{_esc(sec_num)}</div>'
            f'<h1 class="sec-h1">{_esc(sdata.get("title", ""))}</h1>{sub_h}</div>'
            f'<div class="sec-seal">{_esc(seal_txt)}</div></div>'
            f'<div class="sec-right {"no-marg" if not marg_html else ""}">'
            f'<div>{_render_bullets_html(scope, vs) if scope else ""}</div>{marg_html}</div>'
            "</div>"
        )

    elif layout == "small_multiples_grid":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        kt_bullets = list(sdata.get("key_takeaway_bullets") or sdata.get("lead_bullets") or sdata.get("bullets") or [])
        has_kt = bool(kt_bullets)
        if has_kt:
            kt_title = str(sdata.get("key_takeaway_title") or ("核心洞察" if spec_has_cjk(sdata) else "Key Takeaway"))
            body_parts.append(
                f'<div class="smg-top"><div class="smg-anchor" data-pptx-name="STRUCTURAL_SOLID_BAR">{_esc(kt_title)}</div>'
                f'<div class="smg-lead">{_render_bullets_html(kt_bullets[:3], vs, extra_cls="compact")}</div></div>'
            )
        panels = list(sdata.get("panels") or [])[:4]
        ph = 158 if has_kt else 212
        p_html = []
        for pan in panels:
            is_f = bool(pan.get("focal", False))
            hdr = _esc(pan.get("title", ""))
            inner = _figure_or_svg(pan, vs, 536, ph, base_dir) if (pan.get("chart_spec") or pan.get("figure_path") or pan.get("illustration_spec") or pan.get("schematic")) else _render_bullets_html(pan.get("bullets") or [], vs, extra_cls="compact")
            p_html.append(f'<div class="smg-panel"><div class="smg-phdr {"focal" if is_f else ""}">{hdr}</div><div class="smg-pbody">{inner}</div></div>')
        body_parts.append(f'<div class="smg-grid {"tall" if not has_kt else ""}">{"".join(p_html)}</div>')

    elif layout == "kpi_architecture_split":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        kpis = list(sdata.get("metrics") or sdata.get("left_metrics") or [])[:4]
        k_rows = []
        for m in kpis:
            lbl = _esc(m.get("label", ""))
            note = _esc(m.get("note", ""))
            note_h = f'<div class="kas-desc-p">{note}</div>' if note else ""
            k_rows.append(f'<div class="kas-kpi-row"><div class="kas-num">{_esc(m.get("value", ""))}</div><div><div class="kas-desc-h">{lbl}</div>{note_h}</div></div>')
        arrow_svg = _pptx_arrow_html("right", vs.palette.accent, width_px=52, height_px=28, stroke_px=2.4)
        layers = list(sdata.get("layers") or [])[:4]
        l_html = []
        for li, ly in enumerate(layers):
            cls_l = "solid" if li == 0 else ("tint" if li == len(layers) - 1 else "")
            if isinstance(ly, dict):
                lh = _esc(ly.get("title") or ly.get("name") or "")
                ld = _esc(ly.get("detail") or ly.get("description") or " · ".join(ly.get("items") or []))
            else:
                lh, ld = _esc(str(ly)), ""
            l_html.append(f'<div class="kas-layer {cls_l}"><div class="kas-layer-h">{lh}</div><div class="kas-layer-d">{ld}</div></div>')
        arch_title = _esc(sdata.get("right_title") or ("系统架构层级" if spec_has_cjk(sdata) else "System Architecture"))
        body_parts.append(
            f'<div class="kas-wrap"><div class="kas-kpis">{"".join(k_rows)}</div><div>{arrow_svg}</div>'
            f'<div class="kas-arch" data-pptx-name="STRUCTURAL_OUTLINE_BOX"><div class="kas-arch-title">{arch_title}</div>{"".join(l_html)}</div></div>'
        )

    elif layout == "timeline_process":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        cs = sdata.get("chart_spec") or {
            "type": "editorial_process",
            "steps": list(sdata.get("milestones") or sdata.get("stages") or []),
            "summary_arrow": sdata.get("bottom_takeaway") or "",
        }
        if str(cs.get("type") or "") in NATIVE_STRUCTURAL_CHARTS:
            body_parts.append(f'<div class="emp-full">{_render_native_direction_b_structure(cs, vs, 1152, 520, base_dir=base_dir, deck_art_style=deck_art_style)}</div>')
        else:
            body_parts.append(f'<div class="emp-full">{_mark_genuine_figure(render_chart_html_snippet(cs, vs, 1152, 480))}</div>')

    elif layout == "research_report_synthesis":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        lead_bs = list(sdata.get("lead_bullets") or [])[:2]
        bottom_take = str(sdata.get("bottom_takeaway") or "").strip()
        rrs_parts: List[str] = []
        if lead_bs:
            rrs_parts.append(f'<div class="rrs-lead">{_render_bullets_html(lead_bs, vs, extra_cls="compact")}</div>')
        est_stage_h = 528 - (96 if len(lead_bs) >= 2 else (56 if len(lead_bs) == 1 else 0)) - (60 if bottom_take else 0)

        zones_rrs = [z for z in (sdata.get("zones") or []) if isinstance(z, dict)][:3]
        if zones_rrs:
            n_z = len(zones_rrs)
            comp_r = str(sdata.get("composition") or "").lower()
            z_grid_cls = "rrs-zones-65-35" if (n_z == 2 and comp_r == "split_65_35") else ("rrs-zones-3" if n_z >= 3 else "rrs-zones-2")
            z_cards: List[str] = []
            for zi, zn in enumerate(zones_rrs):
                is_f = bool(zn.get("focal", False))
                box_c = "db-mod accent" if is_f else "db-mod"
                hdr_c = "db-mod-hdr accent" if is_f else "db-mod-hdr"
                z_w = (726 if zi == 0 else 394) if z_grid_cls == "rrs-zones-65-35" else (368 if n_z >= 3 else 560)
                hdr_txt = str(zn.get("header") or zn.get("title") or "")
                sub_tag = str(zn.get("subhead") or "")
                z_inner: List[str] = []
                has_vis = False
                if zn.get("chart_spec"):
                    z_inner.append(_fig(zn, max(200, z_w - 44), max(140, est_stage_h - (180 if zn.get("bullets") else 96))))
                    has_vis = True
                elif zn.get("figure_path") or zn.get("illustration_spec") or zn.get("schematic"):
                    vis_h_px = 162 if (zn.get("bullets") or zn.get("text")) else max(220, est_stage_h - 96)
                    z_inner.append(_render_module_visual(zn, vs, max(220, z_w - 56), vis_h_px, base_dir, wrap_cls="db-mod-vis", deck_art_style=deck_art_style))
                    has_vis = True
                if zn.get("table"):
                    z_inner.append(_render_booktabs_table_html(zn["table"], vs, compact=True))
                if zn.get("metrics"):
                    ms_h = []
                    for m in list(zn["metrics"])[:3]:
                        nt = f'<div class="cg-mnote">{_esc(m["note"])}</div>' if m.get("note") else ""
                        ms_h.append(f'<div class="cg-mitem"><div class="cg-mval">{_esc(m.get("value", ""))}</div><div class="cg-mlbl">{_esc(m.get("label", ""))}</div>{nt}</div>')
                    z_inner.append(f'<div class="cg-mstack">{"".join(ms_h)}</div>')
                if zn.get("bullets"):
                    z_inner.append(_render_bullets_html(zn["bullets"], vs, extra_cls="db-bullets" if n_z <= 2 else "compact"))
                if zn.get("text"):
                    z_inner.append(f'<div class="db-mod-txt">{_esc(zn["text"])}</div>')
                hdr_html = (
                    f'<div class="{hdr_c}" data-pptx-name="STRUCTURAL_SOLID_BAR">'
                    f'<span>{_esc(hdr_txt)}</span>'
                    f'{f"<span class=db-mod-tag>{_esc(sub_tag)}</span>" if sub_tag else ""}</div>'
                ) if hdr_txt else ""
                z_cards.append(
                    f'<div class="{box_c}" data-pptx-name="STRUCTURAL_OUTLINE_BOX">{hdr_html}'
                    f'<div class="db-mod-body {"has-vis" if has_vis else ""}">{"".join(z_inner)}</div></div>'
                )
            rrs_parts.append(f'<div class="rrs-stage"><div class="{z_grid_cls}">{"".join(z_cards)}</div></div>')
        elif sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"):
            rrs_parts.append(f'<div class="rrs-stage">{_fig(sdata, 1152, max(240, est_stage_h))}</div>')
        elif sdata.get("table"):
            rrs_parts.append(f'<div class="rrs-stage">{_render_booktabs_table_html(sdata["table"], vs)}</div>')

        if bottom_take:
            bt_style = str(sdata.get("bottom_takeaway_style") or "solid").lower()
            m_lead = re.match(r"^([^：:]{2,22}[：:])\s*(.*)$", bottom_take)
            bt_inner = f"<span><strong>{_esc(m_lead.group(1))} </strong>{_esc(m_lead.group(2))}</span>" if m_lead else f"<span>{_esc(bottom_take)}</span>"
            if bt_style == "hairline":
                rrs_parts.append(f'<div class="rrs-bot-hair">{bt_inner}</div>')
            elif bt_style == "outlined":
                rrs_parts.append(f'<div class="rrs-bot-outlined" data-pptx-name="STRUCTURAL_OUTLINE_BOX">{bt_inner}</div>')
            else:
                rrs_parts.append(f'<div class="rrs-bot-solid" data-pptx-name="STRUCTURAL_SOLID_BAR">{bt_inner}</div>')
        body_parts.append(f'<div class="rrs-wrap">{"".join(rrs_parts)}</div>')

    elif layout == "strategy_evidence_split":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        l_hdr = f'<div class="ses-sub">{_esc(sdata["left_title"])}</div>' if sdata.get("left_title") else ""
        r_hdr = f'<div class="ses-sub">{_esc(sdata["right_title"])}</div>' if sdata.get("right_title") else ""
        if sdata.get("table"):
            l_in = _render_booktabs_table_html(sdata["table"], vs, compact=True)
        elif sdata.get("left_top_table"):
            l_in = _render_booktabs_table_html(sdata["left_top_table"], vs, compact=True)
        else:
            l_in = _render_bullets_html(sdata.get("left_bullets") or sdata.get("bullets") or [], vs)
        if sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"):
            r_in = _figure_or_svg(sdata, vs, 524, 460, base_dir)
        elif sdata.get("right_chart_spec"):
            r_in = _mark_genuine_figure(render_chart_html_snippet(sdata["right_chart_spec"], vs, 524, 460))
        else:
            r_in = _render_bullets_html(sdata.get("right_bullets") or sdata.get("takeaways") or [], vs)
        body_parts.append(f'<div class="ses-wrap"><div>{l_hdr}{l_in}</div><div>{r_hdr}{r_in}</div></div>')

    elif layout == "thesis_asymmetric_split":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        q_txt = _esc(sdata.get("left_title") or sdata.get("subtitle") or "")
        side_m = list(sdata.get("side_metrics") or sdata.get("metrics") or [])[:2]
        sm_h = "".join(
            f'<div style="border-top:1px solid var(--hairline);padding-top:14px;"><div style="font-size:34px;font-weight:700;color:var(--accent);">{_esc(m.get("value", ""))}</div>'
            f'<div style="font-size:14px;color:var(--muted);">{_esc(m.get("label", ""))}</div></div>'
            for m in side_m
        )
        r_h = _render_bullets_html(sdata.get("bullets") or sdata.get("right_bullets") or [], vs)
        body_parts.append(f'<div class="th-wrap"><div class="th-left"><div class="th-q">{q_txt}</div><div>{sm_h}</div></div><div>{r_h}</div></div>')

    elif layout == "booktabs_table_spread":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        side_b = list(sdata.get("bullets") or sdata.get("takeaways") or [])
        side_m = list(sdata.get("side_metrics") or sdata.get("metrics") or [])[:2]
        has_side = bool(side_b or side_m)
        t_html = _render_booktabs_table_html(sdata.get("table") or {}, vs)
        r_html = ""
        if has_side:
            m_h = "".join(
                f'<div style="padding-bottom:16px;margin-bottom:16px;border-bottom:1px solid var(--rule-soft);">'
                f'<div style="font-size:36px;font-weight:700;color:var(--accent);">{_esc(m.get("value", ""))}</div>'
                f'<div style="font-size:14px;font-weight:700;color:var(--primary);">{_esc(m.get("label", ""))}</div></div>'
                for m in side_m
            )
            r_html = f'<div>{m_h}{_render_bullets_html(side_b, vs, extra_cls="compact") if side_b else ""}</div>'
        body_parts.append(f'<div class="bts-wrap {"full" if not has_side else ""}"><div>{t_html}</div>{r_html}</div>')

    elif layout == "conclusion_synthesis":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        items = list(sdata.get("bullets") or sdata.get("takeaways") or [])[:4]
        c_rows = []
        for ci, b in enumerate(items, start=1):
            lead = str(b.get("lead_in") or "").strip() if isinstance(b, dict) else ""
            txt = str(b.get("text") or "").strip() if isinstance(b, dict) else str(b).strip()
            h_part = f'<div style="font-size:21px;font-weight:700;color:var(--primary);margin-bottom:5px;">{_esc(lead)}</div>' if lead else ""
            c_rows.append(f'<div class="con-item"><div class="con-idx">{ci:02d}</div><div>{h_part}<div style="font-size:18.8px;line-height:1.5;color:var(--ink);">{_esc(txt)}</div></div></div>')
        r_b = list(sdata.get("right_bullets") or sdata.get("scope_bullets") or [])
        r_hdr = _esc(sdata.get("right_title") or ("研究局限与后续工作" if spec_has_cjk(sdata) else "Limitations And Next Steps"))
        side_h = f'<div class="con-side"><div class="side-blk-h" style="margin-bottom:14px;">{r_hdr}</div>{_render_bullets_html(r_b, vs, extra_cls="compact")}</div>' if r_b else ""
        body_parts.append(f'<div class="con-wrap"><div>{"".join(c_rows)}</div>{side_h}</div>')

    elif layout == "magazine_spread":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        left_top_parts: List[str] = []
        if sdata.get("hero_stat") or sdata.get("kpi_value"):
            hv = str(sdata.get("hero_stat") or sdata.get("kpi_value") or "")
            hl = str(sdata.get("hero_label") or sdata.get("kpi_label") or "")
            hc = str(sdata.get("hero_caption") or "")
            hv_fs = "84px" if len(hv) >= 6 else "98px"
            left_top_parts.append(f'<div class="mag-hero-val" style="font-size:{hv_fs};">{_esc(hv)}</div>')
            if hl:
                left_top_parts.append(f'<div class="mag-hero-lbl">{_esc(hl)}</div>')
            if hc:
                left_top_parts.append(f'<div class="mag-hero-cap">{_esc(hc)}</div>')
        elif sdata.get("pull_quote"):
            pq = str(sdata.get("pull_quote") or "")
            qa = str(sdata.get("quote_attribution") or "")
            qa_h = f'<div class="mag-qattr">{_esc(qa)}</div>' if qa else ""
            left_top_parts.append(f'<div class="mag-quote-box"><div class="mag-quote">{_esc(pq)}</div>{qa_h}</div>')

        sm_list = list(sdata.get("side_metrics") or sdata.get("metrics") or [])[:2]
        sm_html = ""
        if sm_list:
            sm_cells = []
            for m in sm_list:
                mn = f'<div class="mag-sm-note">{_esc(m["note"])}</div>' if m.get("note") else ""
                sm_cells.append(
                    f'<div><div class="mag-sm-val">{_esc(m.get("value", ""))}</div>'
                    f'<div class="mag-sm-lbl">{_esc(m.get("label", ""))}</div>{mn}</div>'
                )
            sm_html = f'<div class="mag-submetrics">{"".join(sm_cells)}</div>'

        right_parts: List[str] = []
        if sdata.get("right_title"):
            right_parts.append(f'<div class="mag-rhdr">{_esc(sdata["right_title"])}</div>')
        has_fig = bool(sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"))
        has_tbl = bool(sdata.get("table"))
        r_bullets = list(sdata.get("bullets") or sdata.get("takeaways") or sdata.get("right_bullets") or [])
        if has_fig:
            fh = 276 if (has_tbl or r_bullets) else 472
            right_parts.append(_fig(sdata, 608, fh))
        if has_tbl:
            right_parts.append(_render_booktabs_table_html(sdata["table"], vs, compact=bool(has_fig or r_bullets)))
        if r_bullets:
            right_parts.append(_render_bullets_html(r_bullets, vs, extra_cls="compact" if (has_fig or has_tbl) else ""))

        body_parts.append(
            f'<div class="mag-wrap">'
            f'<div class="mag-left"><div>{"".join(left_top_parts)}</div>{sm_html}</div>'
            f'<div class="mag-right">{"".join(right_parts)}</div>'
            f"</div>"
        )

    elif layout == "composed_grid":
        comp = str(sdata.get("composition") or "split_65_35").lower()
        div = str(sdata.get("divider") or "whitespace").lower()
        zones: List[Dict[str, Any]] = [z for z in (sdata.get("zones") or []) if isinstance(z, dict)][:4]
        b_strip = sdata.get("bottom_strip")
        if not b_strip and sdata.get("bottom_takeaway"):
            b_strip = {"surface": str(sdata.get("bottom_takeaway_style") or "hairline"), "text": str(sdata["bottom_takeaway"])}
        has_strip = bool(isinstance(b_strip, dict) and str(b_strip.get("text") or "").strip())

        def render_zone(zn: Dict[str, Any], zw: int, zh: int, extra_cls: str = "", force_solid: bool = False) -> str:
            surf = "solid_primary" if force_solid else str(zn.get("surface") or "open").lower()
            is_f = bool(zn.get("focal", False))
            s_cls = {"tinted": "s-tinted", "outlined": "s-outlined", "framed": "s-framed", "dashed": "s-dashed", "solid_primary": "s-solid"}.get(surf, "")
            f_cls = "focal" if is_f else ""
            pptx_attr = ' data-pptx-name="STRUCTURAL_OUTLINE_BOX"' if surf in ("outlined", "framed", "dashed", "tinted") else (' data-pptx-name="STRUCTURAL_SOLID_BAR"' if surf == "solid_primary" else "")
            pad_sub = 44 if s_cls else 0
            in_w, in_h = max(180, zw - pad_sub), max(120, zh - pad_sub - (44 if zn.get("header") else 0))
            parts_z: List[str] = []
            framed_hdr_html = ""
            if surf == "framed" and zn.get("header"):
                sub_t = str(zn.get("subhead") or "")
                framed_hdr_html = (
                    f'<div class="db-mod-hdr {"accent" if is_f else ""}" data-pptx-name="STRUCTURAL_SOLID_BAR">'
                    f'<span>{_esc(zn["header"])}</span>'
                    f'{f"<span class=db-mod-tag>{_esc(sub_t)}</span>" if sub_t else ""}</div>'
                )
            else:
                if zn.get("header"):
                    parts_z.append(f'<div class="cg-zhdr {f_cls}">{_esc(zn["header"])}</div>')
                if zn.get("subhead"):
                    parts_z.append(f'<div class="cg-zsub">{_esc(zn["subhead"])}</div>')
            if zn.get("chart_spec") or zn.get("figure_path") or zn.get("illustration_spec") or zn.get("schematic"):
                fig_h = in_h - (110 if (zn.get("bullets") or zn.get("text")) else 0)
                if zn.get("chart_spec"):
                    parts_z.append(_fig(zn, in_w, max(140, fig_h)))
                else:
                    parts_z.append(_render_module_visual(zn, vs, in_w, max(120, min(180, fig_h)), base_dir, wrap_cls="db-mod-vis", deck_art_style=deck_art_style))
            if zn.get("table"):
                parts_z.append(_render_booktabs_table_html(zn["table"], vs, compact=True))
            if zn.get("metrics"):
                ms_h = []
                for m in list(zn["metrics"])[:4]:
                    nt = f'<div class="cg-mnote">{_esc(m["note"])}</div>' if m.get("note") else ""
                    ms_h.append(f'<div class="cg-mitem"><div class="cg-mval">{_esc(m.get("value", ""))}</div><div class="cg-mlbl">{_esc(m.get("label", ""))}</div>{nt}</div>')
                parts_z.append(f'<div class="cg-mstack">{"".join(ms_h)}</div>')
            if zn.get("layers"):
                l_h = []
                for li, ly in enumerate(list(zn["layers"])[:4]):
                    c_l = "solid" if li == 0 else ("tint" if li == len(zn["layers"]) - 1 else "")
                    lh = _esc(ly.get("title") or "") if isinstance(ly, dict) else _esc(str(ly))
                    ld = _esc(ly.get("detail") or "") if isinstance(ly, dict) else ""
                    l_h.append(f'<div class="kas-layer {c_l}"><div class="kas-layer-h">{lh}</div><div class="kas-layer-d">{ld}</div></div>')
                parts_z.append(f'<div style="display:flex;flex-direction:column;gap:12px;">{"".join(l_h)}</div>')
            if zn.get("bullets"):
                parts_z.append(_render_bullets_html(zn["bullets"], vs, extra_cls="compact"))
            if zn.get("marginalia"):
                m_h = "".join(
                    f'<div><div class="sec-marg-k">{_esc(mg.get("label", ""))}</div><div class="sec-marg-v">{_esc(mg.get("text", ""))}</div></div>'
                    for mg in list(zn["marginalia"])[:3] if isinstance(mg, dict)
                )
                parts_z.append(f'<div class="sec-marg">{m_h}</div>')
            if zn.get("text"):
                parts_z.append(f'<div class="cg-ztxt">{_esc(zn["text"])}</div>')
            cls_all = f"cg-zone {s_cls} {f_cls} {extra_cls}".strip()
            if framed_hdr_html:
                return f'<div class="{cls_all}"{pptx_attr}>{framed_hdr_html}<div class="db-mod-body">{"".join(parts_z)}</div></div>'
            return f'<div class="{cls_all}"{pptx_attr}>{"".join(parts_z)}</div>'

        if div == "sidebar_solid" and comp in ("split_35_65", "split_30_70") and len(zones) >= 2:
            z0 = zones[0]
            sb_m = list(z0.get("metrics") or [])[:3]
            sb_b = list(z0.get("bullets") or [])[:3]
            k_h = "".join(
                f'<div class="dsb-kpi"><div class="dsb-kpi-lbl">{_esc(m.get("label", ""))}</div>'
                f'<div class="dsb-kpi-val">{_esc(m.get("value", ""))}</div>'
                f'{"<div class=dsb-kpi-note>" + _esc(m["note"]) + "</div>" if m.get("note") else ""}</div>'
                for m in sb_m
            )
            if not k_h and sb_b:
                k_h = "".join(
                    f'<div class="dsb-kpi"><div class="dsb-kpi-lbl">{_esc(b.get("lead_in", "") if isinstance(b, dict) else "")}</div>'
                    f'<div class="dsb-kpi-note" style="font-size:14.5px;color:var(--paper);">{_esc(b.get("text", b) if isinstance(b, dict) else b)}</div></div>'
                    for b in sb_b
                )
            body_parts.append(
                f'<div class="dsb-left" data-pptx-name="DARK_SIDEBAR_MONOLITH">'
                f'<h1 class="dsb-title">{_esc(sdata.get("title", ""))}</h1><div class="dsb-kpis">{k_h}</div></div>'
            )
            r_parts = [render_zone(zones[1], 780, 410 if len(zones) > 2 else 560)]
            if len(zones) >= 3:
                r_parts.append(f'<div style="border-top:1px solid var(--hairline);padding-top:16px;">{render_zone(zones[2], 780, 150)}</div>')
            body_parts.append(f'<div class="dsb-right">{"".join(r_parts)}</div>')
            src = _format_source_html(sdata.get("source") or "")
            return (
                f'<section class="slide slide-{idx:02d}"{s_attrs}>\n' + "\n".join(body_parts) + "\n"
                f'<div class="dsb-footer"><div class="slide-source" style="max-width:680px;">{src}</div><div class="slide-folio">{idx:02d}</div></div>\n</section>'
            )

        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        stage_h = 468 if has_strip else 528
        stage_cls = f'cg-stage {"with-strip" if has_strip else ""} {"div-hairline" if div == "hairline" else ""}'.strip()

        def _is_boxed(zn: Dict[str, Any]) -> bool:
            return str(zn.get("surface") or "open").lower() != "open"

        def _row_pad(zn: Dict[str, Any], row_zones: List[Dict[str, Any]]) -> str:
            # Lock sibling header/content top baseline across mixed open + tinted/outlined/dashed/solid zones!
            return "cg-align-pad" if (not _is_boxed(zn) and any(_is_boxed(rz) for rz in row_zones)) else ""

        def _cls_join(*parts: str) -> str:
            return " ".join(p for p in parts if p)

        if comp == "split_65_35" and len(zones) >= 2:
            rz = zones[:2]
            c0 = _cls_join("cg-div-right" if (div == "hairline" and not _is_boxed(rz[0])) else "", _row_pad(rz[0], rz))
            c1 = _row_pad(rz[1], rz)
            inner_s = f'<div class="cg-split-65-35">{render_zone(rz[0], 710, stage_h, c0)}{render_zone(rz[1], 380, stage_h, c1)}</div>'
        elif comp in ("split_35_65", "split_30_70") and len(zones) >= 2:
            rz = zones[:2]
            c0 = _cls_join("cg-div-right" if (div == "hairline" and not _is_boxed(rz[0])) else "", _row_pad(rz[0], rz))
            c1 = _row_pad(rz[1], rz)
            inner_s = f'<div class="cg-split-35-65">{render_zone(rz[0], 380, stage_h, c0)}{render_zone(rz[1], 710, stage_h, c1)}</div>'
        elif comp == "split_50_50" and len(zones) >= 2:
            rz = zones[:2]
            c0 = _cls_join("cg-div-right" if (div == "hairline" and not _is_boxed(rz[0])) else "", _row_pad(rz[0], rz))
            c1 = _row_pad(rz[1], rz)
            inner_s = f'<div class="cg-split-50-50">{render_zone(rz[0], 536, stage_h, c0)}{render_zone(rz[1], 536, stage_h, c1)}</div>'
        elif comp == "columns_3" and len(zones) >= 3:
            rz = zones[:3]
            any_boxed = any(_is_boxed(z) for z in rz)
            if div == "hairline" and not any_boxed:
                # All-open 3-column hairline: symmetrical inner text widths & bisecting gutters
                inner_s = (
                    f'<div class="cg-columns-3 open-hair">'
                    f'{render_zone(rz[0], 348, stage_h, "cg-col3-first")}'
                    f'{render_zone(rz[1], 348, stage_h, "cg-col3-mid")}'
                    f'{render_zone(rz[2], 348, stage_h, "cg-col3-last")}'
                    f"</div>"
                )
            else:
                # Mixed open + tinted/outlined columns: lock ALL 3 top baselines to exact y=18px with equal 36px gutters!
                inner_s = (
                    f'<div class="cg-columns-3">'
                    f'{render_zone(rz[0], 350, stage_h, _row_pad(rz[0], rz))}'
                    f'{render_zone(rz[1], 350, stage_h, _row_pad(rz[1], rz))}'
                    f'{render_zone(rz[2], 350, stage_h, _row_pad(rz[2], rz))}'
                    f"</div>"
                )
        elif comp == "grid_2x2" and len(zones) >= 2:
            r_top = zones[:2]
            r_bot = zones[2:4]
            cells_html = [render_zone(z, 540, stage_h // 2 - 14, _row_pad(z, r_top)) for z in r_top]
            cells_html.extend(render_zone(z, 540, stage_h // 2 - 14, _row_pad(z, r_bot)) for z in r_bot)
            inner_s = '<div class="cg-grid-2x2">' + "".join(cells_html) + "</div>"
        elif comp == "stack_top_bottom" and len(zones) >= 2:
            top_h = 200 if zones[0].get("table") else 180
            bot_h = max(210, stage_h - top_h - 24)
            if len(zones) >= 3:
                rb = zones[1:3]
                c_b0 = _cls_join("cg-div-right" if (div == "hairline" and not _is_boxed(rb[0])) else "", _row_pad(rb[0], rb))
                c_b1 = _row_pad(rb[1], rb)
                bot_html = f'<div class="cg-stack-bot">{render_zone(rb[0], 544, bot_h, c_b0)}{render_zone(rb[1], 544, bot_h, c_b1)}</div>'
            else:
                bot_html = render_zone(zones[1], 1152, bot_h)
            inner_s = f'<div class="cg-stack">{render_zone(zones[0], 1152, top_h)}{bot_html}</div>'
        else:
            inner_s = render_zone(zones[0], 1152, stage_h) if zones else ""
        body_parts.append(f'<div class="{stage_cls}">{inner_s}</div>')

        if has_strip and isinstance(b_strip, dict):
            s_surf = str(b_strip.get("surface") or "hairline").lower()
            s_txt = _esc(b_strip.get("text") or "")
            if s_surf == "solid_primary":
                body_parts.append(f'<div class="bottom-bar-solid" data-pptx-name="STRUCTURAL_SOLID_BAR">{s_txt}</div>')
            elif s_surf == "outlined":
                body_parts.append(f'<div class="bottom-bar-outlined" data-pptx-name="STRUCTURAL_OUTLINE_BOX">{s_txt}</div>')
            else:
                body_parts.append(f'<div class="cg-strip-hair">{s_txt}</div>')

    else:
        # Clean generic editorial layout fallback for booktabs_table_spread, thesis_asymmetric_split, conclusion_synthesis, etc.
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        inner: List[str] = []
        if sdata.get("table"):
            inner.append(_render_booktabs_table_html(sdata["table"], vs))
        if sdata.get("chart_spec") or sdata.get("figure_path") or sdata.get("illustration_spec") or sdata.get("schematic"):
            inner.append(_figure_or_svg(sdata, vs, 1152, 420, base_dir))
        bs = sdata.get("bullets") or sdata.get("takeaways") or sdata.get("lead_bullets") or []
        if bs:
            inner.append(_render_bullets_html(bs, vs))
        body_parts.append(f'<div style="position:absolute;left:64px;top:118px;width:1152px;display:flex;flex-direction:column;gap:20px;">{"".join(inner)}</div>')

    return f'<section class="slide slide-{idx:02d}"{s_attrs}>\n' + "\n".join(body_parts) + "\n" + _footer_html(sdata, idx) + "\n</section>"


def build_html_from_deck_spec(spec: Dict[str, Any], out_html: Path, base_dir: Optional[Path] = None) -> Path:
    vs = resolve_visual_system_for_spec(spec, default_palette="editorial_monograph", default_font="clean_sans")
    html_lang = "zh-CN" if spec_has_cjk(spec) else "en"
    bdir = base_dir or out_html.parent
    deck_frame_style = str(spec.get("frame_style") or "open")
    slides_html = [
        _render_slide_html(sl, idx, vs, bdir, deck_frame_style, deck_spec=spec)
        for idx, sl in enumerate(spec.get("slides") or [], start=1)
    ]
    doc = f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
<meta charset="UTF-8" />
<title>{_esc(spec.get("short_title") or "Clean Academic PPTX")}</title>
<style>
{_build_css(vs)}
</style>
</head>
<body data-palette="{_esc(vs.palette.name)}">
{"".join(slides_html)}
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(doc, encoding="utf-8")
    return out_html


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile deck.json into Single-Palette Editorial HTML + Parametric SVG.")
    ap.add_argument("deck_json", type=Path, help="Input validated deck.json")
    ap.add_argument("-o", "--output", type=Path, required=True, help="Output .html path")
    args = ap.parse_args()
    spec = json.loads(args.deck_json.read_text(encoding="utf-8"))
    out = build_html_from_deck_spec(spec, args.output, base_dir=args.deck_json.parent)
    print(f"[OK] Generated Single-Palette Editorial HTML+SVG -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

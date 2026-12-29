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
from typing import Any, Dict, List, Optional, Sequence

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import VisualSystem, resolve_visual_system_for_spec, spec_has_cjk  # noqa: E402
from svg_factory import _blend, render_chart_html_snippet  # noqa: E402

HTML_FLAGSHIP_CHARTS = {
    "editorial_cover_plate",
    "sankey_flow",
    "thin_ring_donut",
    "regional_corridor_map",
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


def _figure_or_svg(sdata: Dict[str, Any], vs: VisualSystem, w_px: int, h_px: int, base_dir: Path) -> str:
    if sdata.get("chart_spec"):
        return render_chart_html_snippet(sdata["chart_spec"], vs, w_px, h_px)
    if sdata.get("figure_path"):
        fp = Path(sdata["figure_path"])
        if not fp.is_absolute():
            fp = base_dir / fp
        if fp.exists():
            mime = "image/png" if fp.suffix.lower() == ".png" else "image/jpeg"
            b64 = base64.b64encode(fp.read_bytes()).decode("ascii")
            alt = _esc(sdata.get("alt_text") or sdata.get("title") or fp.stem)
            return f'<img src="data:{mime};base64,{b64}" width="{w_px}" height="{h_px}" style="display:block;width:{w_px}px;height:{h_px}px;object-fit:contain;" alt="{alt}"/>'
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
    position: absolute; left: 64px; right: 64px; top: 42px; height: 52px;
    display: flex; align-items: center;
    font-family: var(--font-display);
    font-size: 32px; font-weight: 700; line-height: 1.15; letter-spacing: -0.3px;
    color: var(--primary);
  }}
  .slide-footer {{
    position: absolute; left: 64px; right: 64px; top: 676px; height: 24px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .slide-source {{ font-size: 13px; line-height: 1.2; color: var(--muted); max-width: 1030px; }}
  .slide-source strong {{ font-weight: 700; color: var(--ink); }}
  .slide-folio {{ font-size: 13.5px; font-weight: 600; letter-spacing: 1.2px; color: var(--muted); text-align: right; }}

  /* Native-synced Beamer Bullets */
  ul.beamer-list {{ list-style: none; display: flex; flex-direction: column; gap: 13px; }}
  ul.beamer-list.compact {{ gap: 9px; }}
  ul.beamer-list li {{ position: relative; padding-left: 17px; font-size: 16px; line-height: 1.5; color: var(--ink); }}
  ul.beamer-list.compact li {{ font-size: 15px; line-height: 1.44; }}
  ul.beamer-list li strong {{ color: var(--primary); font-weight: 700; }}
  ul.beamer-list li[data-bullet]::before {{
    content: attr(data-bullet); position: absolute; left: 0; top: 0; color: var(--accent); font-weight: 700;
  }}

  /* Booktabs Table */
  table.booktabs-tbl {{ width: 100%; border-collapse: collapse; font-size: 15px; }}
  table.booktabs-tbl.compact {{ font-size: 14.5px; }}
  table.booktabs-tbl th {{
    border-top: 2px solid var(--primary); border-bottom: 1px solid var(--primary);
    padding: 8px 14px; font-weight: 700; color: var(--primary);
  }}
  table.booktabs-tbl td {{
    border-bottom: 1px solid var(--rule-soft); padding: 7.5px 14px; color: var(--ink);
  }}
  table.booktabs-tbl tr:last-child td {{ border-bottom: 2px solid var(--primary); }}

  /* Cover Editorial */
  .cov-left {{ position: absolute; left: 64px; top: 68px; width: 656px; height: 580px; }}
  .cov-left.wide {{ width: 920px; }}
  .cov-kicker {{ font-size: 13px; font-weight: 700; letter-spacing: 2.6px; color: var(--accent); margin-bottom: 28px; }}
  .cov-h1 {{ font-family: var(--font-cover); font-size: 46px; font-weight: 700; line-height: 1.24; color: var(--primary); margin-bottom: 24px; }}
  .cov-rule {{ width: 56px; height: 2px; background: var(--accent); margin-bottom: 24px; }}
  .cov-sub {{ font-size: 18px; line-height: 1.6; color: var(--muted); max-width: 610px; }}
  .cov-meta {{
    position: absolute; left: 0; right: 0; bottom: 0;
    border-top: 1px solid var(--hairline); padding-top: 18px;
    display: flex; justify-content: space-between; align-items: flex-end;
  }}
  .cov-meta-col {{ display: flex; flex-direction: column; gap: 4px; }}
  .cov-meta-k {{ font-size: 12px; font-weight: 700; letter-spacing: 1.5px; color: var(--muted); }}
  .cov-meta-v {{ font-size: 15px; font-weight: 700; color: var(--primary); }}
  .cov-meta-s {{ font-size: 13.5px; color: var(--muted); }}
  .cov-art {{
    position: absolute; left: 756px; top: 56px; width: 460px; height: 596px;
    border-left: 1px solid var(--hairline); padding-left: 28px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .cov-plate-hdr {{
    font-size: 12px; font-weight: 700; letter-spacing: 1.8px; color: var(--muted);
    display: flex; justify-content: space-between;
    border-bottom: 1px solid var(--hairline); padding-bottom: 8px;
  }}

  /* Empirical Figure Dominant + Optional Bottom KPI Strip */
  .emp-full {{ position: absolute; left: 64px; top: 112px; width: 1152px; height: 536px; }}
  .emp-full.with-kpis {{ height: 432px; }}
  .emp-split-fig {{ position: absolute; left: 64px; top: 118px; width: 742px; height: 530px; }}
  .emp-split-rail {{ position: absolute; left: 844px; top: 118px; width: 372px; height: 530px; display: flex; flex-direction: column; gap: 22px; }}
  .side-blk {{ padding-bottom: 16px; border-bottom: 1px solid var(--rule-soft); }}
  .side-blk:last-child {{ border-bottom: none; }}
  .side-blk-h {{ font-size: 19px; font-weight: 700; color: var(--primary); margin-bottom: 4px; }}
  .side-blk-sub {{ font-size: 12.5px; font-weight: 700; letter-spacing: 0.9px; color: var(--accent); margin-bottom: 8px; }}
  .side-blk-p {{ font-size: 15.5px; line-height: 1.5; color: var(--ink); }}

  .bot-kpi-strip {{
    position: absolute; left: 64px; right: 64px; top: 560px; height: 98px;
    border-top: 1px solid var(--hairline); display: flex; justify-content: space-between; padding-top: 16px;
  }}
  .bot-kpi-item {{ width: 356px; display: flex; align-items: flex-start; gap: 16px; }}
  .bot-kpi-num {{ font-size: 36px; font-weight: 700; line-height: 1.05; color: var(--primary); white-space: nowrap; }}
  .bot-kpi-num.accent {{ color: var(--accent); }}
  .bot-kpi-head {{ font-size: 15px; font-weight: 700; color: var(--primary); margin-bottom: 4px; }}
  .bot-kpi-desc {{ font-size: 13.5px; line-height: 1.38; color: var(--muted); }}

  /* Multi-Panel 2x2 Institutional Grid */
  .mp-grid22 {{
    position: absolute; left: 64px; top: 110px; width: 1152px; height: 486px;
    border-top: 2px solid var(--primary);
    display: grid; grid-template-columns: 520px 632px; grid-template-rows: 244px 242px;
  }}
  .mp-grid22.tall {{ height: 540px; grid-template-rows: 270px 270px; }}
  .mp-cell {{ position: relative; padding: 14px 18px 10px 18px; }}
  .mp-tl {{ border-right: 1px solid var(--hairline); border-bottom: 1px solid var(--hairline); padding-left: 0; }}
  .mp-tr {{ border-bottom: 1px solid var(--hairline); padding-right: 0; }}
  .mp-bl {{ border-right: 1px solid var(--hairline); padding-left: 0; }}
  .mp-br {{ padding-right: 0; }}
  .mp-hdr {{ font-size: 14px; font-weight: 700; letter-spacing: 0.4px; color: var(--primary); margin-bottom: 8px; }}
  .bottom-bar-solid {{
    position: absolute; left: 64px; right: 64px; top: 612px; height: 46px;
    background: var(--primary); display: flex; align-items: center; padding: 0 20px;
    font-size: 15.5px; color: var(--paper);
  }}
  .bottom-bar-solid strong {{ color: {_blend(p.accent, "#FFFFFF", 0.35)}; font-weight: 700; }}
  .bottom-bar-outlined {{
    position: absolute; left: 64px; right: 64px; top: 612px; height: 46px;
    background: var(--mist); border: 1px solid var(--primary); display: flex; align-items: center; padding: 0 20px;
    font-size: 15.5px; color: var(--primary); font-weight: 600;
  }}

  /* Table + Chart + 2x2 Diagnosis Compound Slide */
  .tcd-table {{ position: absolute; left: 64px; top: 108px; width: 1152px; }}
  .tcd-chart {{ position: absolute; left: 64px; top: 318px; width: 696px; height: 336px; }}
  .tcd-diag {{
    position: absolute; left: 786px; top: 318px; width: 430px; height: 336px;
    display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 14px;
  }}
  .diag-tile {{ display: flex; flex-direction: column; }}
  .diag-hdr {{ height: 34px; display: flex; align-items: center; padding: 0 12px; font-size: 13.5px; font-weight: 700; color: var(--paper); }}
  .diag-body {{ flex: 1; display: flex; align-items: center; padding: 10px 12px; font-size: 14.5px; font-weight: 600; line-height: 1.48; color: var(--ink); }}

  /* Regression Visual Split */
  .reg-split {{
    position: absolute; left: 64px; top: 118px; width: 1152px; height: 536px;
    border-top: 1px solid var(--hairline);
    display: grid; grid-template-columns: 564px 588px;
  }}
  .reg-left {{ border-right: 1px solid var(--hairline); padding: 18px 28px 0 0; display: flex; flex-direction: column; }}
  .reg-right {{ padding: 18px 0 0 32px; display: flex; flex-direction: column; }}
  .reg-tag {{ font-size: 12.5px; font-weight: 700; letter-spacing: 1.8px; color: var(--muted); margin-bottom: 18px; }}
  .reg-kpis {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; padding-bottom: 20px; border-bottom: 1px solid var(--rule-soft); margin-bottom: 14px; }}
  .reg-val {{ font-size: 40px; font-weight: 700; color: var(--primary); line-height: 1.05; margin-bottom: 8px; }}
  .reg-lbl {{ font-size: 15px; font-weight: 700; color: var(--ink); margin-bottom: 4px; }}
  .reg-note {{ font-size: 13.5px; line-height: 1.42; color: var(--muted); }}
  .reg-notes {{ margin-top: 16px; padding-top: 14px; border-top: 1px solid var(--rule-soft); }}

  /* Curve + Minibar 3-Column Dashboard */
  .cmd-hdrs {{ position: absolute; left: 64px; top: 118px; width: 1152px; display: grid; grid-template-columns: 564px 274px 274px; gap: 20px; }}
  .cmd-hdr {{ height: 38px; background: var(--mist); display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 700; color: var(--primary); }}
  .cmd-body {{ position: absolute; left: 64px; top: 170px; width: 1152px; height: 482px; display: grid; grid-template-columns: 564px 274px 274px; gap: 20px; }}
  .cmd-cards {{ display: flex; flex-direction: column; gap: 16px; }}
  .cmd-card {{ flex: 1; padding: 18px; display: flex; flex-direction: column; justify-content: center; gap: 8px; }}
  .cmd-code {{ font-size: 13px; font-weight: 700; }}
  .cmd-ctitle {{ font-size: 18px; font-weight: 700; color: var(--primary); }}
  .cmd-ctext {{ font-size: 14.5px; line-height: 1.48; color: var(--ink); }}

  /* Two-Column Contrast (Content-Hugging Framed OR Open!) */
  .tcc-grid {{ position: absolute; left: 64px; top: 122px; width: 1152px; display: grid; grid-template-columns: 540px 560px; gap: 52px; align-items: start; }}
  .tcc-box {{ border: 1.2px solid var(--primary); background: var(--paper); }}
  .tcc-box.accent {{ border-color: var(--accent); }}
  .tcc-hdr {{ padding: 11px 18px; background: var(--primary); color: var(--paper); font-size: 16px; font-weight: 700; }}
  .tcc-hdr.accent {{ background: var(--accent); }}
  .tcc-open-hdr {{ font-size: 20px; font-weight: 700; color: var(--primary); margin-bottom: 14px; }}
  .tcc-open-hdr.accent {{ color: var(--accent); }}
  .tcc-body {{ padding: 18px 20px 20px 20px; }}
"""


def _render_slide_html(sdata: Dict[str, Any], idx: int, vs: VisualSystem, base_dir: Path, deck_frame_style: str) -> str:
    layout = str(sdata.get("layout", "empirical_figure_dominant"))
    e_cols = vs.palette.get_entity_colors()
    e_tints = vs.palette.get_entity_tints()
    body_parts: List[str] = []

    if layout == "cover_editorial":
        has_plate = bool(sdata.get("chart_spec") or sdata.get("figure_path"))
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
        is_zh_cov = spec_has_cjk(sdata)
        k_left = "研究团队" if is_zh_cov else "RESEARCH TEAM"
        k_right = "汇报场次" if is_zh_cov else "SEMINAR EDITION"
        meta_html = (
            '<div class="cov-meta">'
            f'<div class="cov-meta-col"><div class="cov-meta-k">{k_left}</div><div class="cov-meta-v">{m_left_v}</div><div class="cov-meta-s">{m_left_s}</div></div>'
            f'<div class="cov-meta-col" style="text-align:right;"><div class="cov-meta-k">{k_right}</div><div class="cov-meta-v">{m_right_v}</div><div class="cov-meta-s">{m_right_s}</div></div>'
            "</div>"
        )
        body_parts.append(f'<div class="{left_cls}">{kicker_html}<h1 class="cov-h1">{title_html}</h1><div class="cov-rule"></div>{sub_html}{meta_html}</div>')
        if has_plate:
            plate_svg = _figure_or_svg(sdata, vs, 432, 540, base_dir)
            plate_cap = _esc((sdata.get("chart_spec") or {}).get("plate_title", "FIG. 01 — ARCHITECTURAL PLATE"))
            plate_scale = _esc((sdata.get("chart_spec") or {}).get("plate_scale", "1 : 200"))
            body_parts.append(f'<div class="cov-art"><div class="cov-plate-hdr"><span>{plate_cap}</span><span>{plate_scale}</span></div>{plate_svg}</div>')

    elif layout == "empirical_figure_dominant":
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        side_blocks = list(sdata.get("side_blocks") or [])
        side_bullets = list(sdata.get("bullets") or [])
        bottom_metrics = list(sdata.get("bottom_metrics") or [])
        if side_blocks or side_bullets:
            fig_html = _figure_or_svg(sdata, vs, 742, 520, base_dir)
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
            fig_html = _figure_or_svg(sdata, vs, 1152, 432 if has_k else 532, base_dir)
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
            if pan.get("chart_spec") or pan.get("figure_path"):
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
            bt_inner = f"<strong>{_esc(m_lead.group(1))}</strong>{_esc(m_lead.group(2))}" if m_lead else _esc(bottom_take)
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
        l_fig = render_chart_html_snippet(sdata["left_chart_spec"], vs, 536, 308) if sdata.get("left_chart_spec") else ""

        r_tag = f'<div class="reg-tag">{_esc(str(sdata.get("right_title", "")).upper())}</div>' if sdata.get("right_title") else ""
        r_cs = sdata.get("right_chart_spec") or sdata.get("chart_spec")
        r_fig = render_chart_html_snippet(r_cs, vs, 556, 316) if r_cs else ""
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
        l_fig = render_chart_html_snippet(sdata["left_chart_spec"], vs, 564, 476) if sdata.get("left_chart_spec") else ""
        m_fig = render_chart_html_snippet(sdata["mid_chart_spec"], vs, 274, 476) if sdata.get("mid_chart_spec") else ""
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
                f'<div class="tcc-box"><div class="tcc-hdr">{_esc(lh)}</div><div class="tcc-body">{lb}</div></div>'
                f'<div class="tcc-box accent"><div class="tcc-hdr accent">{_esc(rh)}</div><div class="tcc-body">{rb}</div></div>'
                "</div>"
            )
        else:
            body_parts.append(
                '<div class="tcc-grid">'
                f'<div><div class="tcc-open-hdr">{_esc(lh)}</div>{lb}</div>'
                f'<div><div class="tcc-open-hdr accent">{_esc(rh)}</div>{rb}</div>'
                "</div>"
            )

    else:
        # Clean generic editorial layout fallback for booktabs_table_spread, thesis_asymmetric_split, conclusion_synthesis, etc.
        body_parts.append(f'<h1 class="slide-title">{_esc(sdata.get("title", ""))}</h1>')
        inner: List[str] = []
        if sdata.get("table"):
            inner.append(_render_booktabs_table_html(sdata["table"], vs))
        if sdata.get("chart_spec") or sdata.get("figure_path"):
            inner.append(_figure_or_svg(sdata, vs, 1152, 420, base_dir))
        bs = sdata.get("bullets") or sdata.get("takeaways") or sdata.get("lead_bullets") or []
        if bs:
            inner.append(_render_bullets_html(bs, vs))
        body_parts.append(f'<div style="position:absolute;left:64px;top:118px;width:1152px;display:flex;flex-direction:column;gap:20px;">{"".join(inner)}</div>')

    return f'<section class="slide slide-{idx:02d}">\n' + "\n".join(body_parts) + "\n" + _footer_html(sdata, idx) + "\n</section>"


def build_html_from_deck_spec(spec: Dict[str, Any], out_html: Path, base_dir: Optional[Path] = None) -> Path:
    vs = resolve_visual_system_for_spec(spec, default_palette="editorial_monograph", default_font="clean_sans")
    html_lang = "zh-CN" if spec_has_cjk(spec) else "en"
    bdir = base_dir or out_html.parent
    deck_frame_style = str(spec.get("frame_style") or "open")
    slides_html = [
        _render_slide_html(sl, idx, vs, bdir, deck_frame_style)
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

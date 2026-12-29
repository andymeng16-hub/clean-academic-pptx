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
from ooxml_kit import is_native_chart_eligible  # noqa: E402
from svg_factory import _blend, render_chart_html_snippet  # noqa: E402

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
    "composed_grid",
    "magazine_spread",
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


def _figure_or_svg(
    sdata: Dict[str, Any],
    vs: VisualSystem,
    w_px: int,
    h_px: int,
    base_dir: Path,
    *,
    deck_native_charts: bool = False,
) -> str:
    if sdata.get("chart_spec"):
        cs = sdata["chart_spec"]
        inner_svg = render_chart_html_snippet(cs, vs, w_px, h_px)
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
    position: absolute; left: 64px; right: 64px; top: 36px; height: 58px;
    display: flex; align-items: center;
    font-family: var(--font-display);
    font-size: 38px; font-weight: 700; line-height: 1.14; letter-spacing: -0.4px;
    color: var(--primary);
  }}
  .slide-footer {{
    position: absolute; left: 64px; right: 64px; top: 676px; height: 24px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .slide-source {{ font-size: 14.5px; line-height: 1.22; color: var(--muted); max-width: 1030px; }}
  .slide-source strong {{ font-weight: 700; color: var(--ink); }}
  .slide-folio {{ font-size: 15px; font-weight: 600; letter-spacing: 1.2px; color: var(--muted); text-align: right; }}

  /* Native-synced Beamer Bullets — International Editorial Magazine Scale (14-15.5 pt real PPTX!) */
  ul.beamer-list {{ list-style: none; display: flex; flex-direction: column; gap: 16px; }}
  ul.beamer-list.compact {{ gap: 11px; }}
  ul.beamer-list li {{ position: relative; padding-left: 20px; font-size: 20.5px; line-height: 1.50; color: var(--ink); }}
  ul.beamer-list.compact li {{ font-size: 18.5px; line-height: 1.44; }}
  ul.beamer-list li strong {{ color: var(--primary); font-weight: 700; }}
  ul.beamer-list li[data-bullet]::before {{
    content: attr(data-bullet); position: absolute; left: 0; top: 0; color: var(--accent); font-weight: 700;
  }}
  /* Scoped tighter scale inside dense multi-panel/dashboard tiles to guarantee 0 overflows */
  .mp-grid22 ul.beamer-list.compact li,
  .smg-top ul.beamer-list.compact li,
  .smg-grid ul.beamer-list.compact li,
  .reg-notes ul.beamer-list.compact li {{ font-size: 15.5px; line-height: 1.40; }}
  .mp-grid22 ul.beamer-list.compact,
  .smg-top ul.beamer-list.compact,
  .reg-notes ul.beamer-list.compact {{ gap: 8px; }}

  /* Booktabs Table — Magazine Legibility (13.1-13.9 pt real PPTX!) */
  table.booktabs-tbl {{ width: 100%; border-collapse: collapse; font-size: 18.5px; }}
  table.booktabs-tbl.compact {{ font-size: 17.5px; }}
  .tcd-table table.booktabs-tbl.compact,
  .mp-grid22 table.booktabs-tbl.compact {{ font-size: 14.5px; }}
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

  /* Cover Editorial — Monumental Magazine Masthead Scale */
  .cov-left {{ position: absolute; left: 64px; top: 64px; width: 656px; height: 588px; }}
  .cov-left.wide {{ width: 960px; }}
  .cov-kicker {{ font-size: 15px; font-weight: 700; letter-spacing: 2.4px; color: var(--accent); margin-bottom: 24px; }}
  .cov-h1 {{ font-family: var(--font-cover); font-size: 54px; font-weight: 700; line-height: 1.22; color: var(--primary); margin-bottom: 26px; text-wrap: balance; }}
  .cov-left.wide .cov-h1 {{ max-width: 780px; }}
  .cov-rule {{ width: 64px; height: 3px; background: var(--accent); margin-bottom: 26px; }}
  .cov-sub {{ font-size: 21.5px; line-height: 1.56; color: var(--muted); max-width: 630px; }}
  .cov-left.wide .cov-sub {{ max-width: 820px; }}
  .cov-meta {{
    position: absolute; left: 0; right: 0; bottom: 0;
    border-top: 1px solid var(--hairline); padding-top: 18px;
    display: flex; justify-content: space-between; align-items: flex-end;
  }}
  .cov-meta-col {{ display: flex; flex-direction: column; gap: 4px; }}
  .cov-meta-k {{ font-size: 13px; font-weight: 700; letter-spacing: 1.5px; color: var(--muted); }}
  .cov-meta-v {{ font-size: 17px; font-weight: 700; color: var(--primary); }}
  .cov-meta-s {{ font-size: 15px; color: var(--muted); }}
  .cov-art {{
    position: absolute; left: 756px; top: 56px; width: 460px; height: 596px;
    border-left: 1px solid var(--hairline); padding-left: 28px;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .cov-plate-hdr {{
    font-size: 13px; font-weight: 700; letter-spacing: 1.8px; color: var(--muted);
    display: flex; justify-content: space-between;
    border-bottom: 1px solid var(--hairline); padding-bottom: 8px;
  }}

  /* Empirical Figure Dominant + Optional Bottom KPI Strip */
  .emp-full {{ position: absolute; left: 64px; top: 112px; width: 1152px; height: 536px; }}
  .emp-full.with-kpis {{ height: 432px; }}
  .emp-split-fig {{ position: absolute; left: 64px; top: 116px; width: 742px; height: 532px; }}
  .emp-split-rail {{ position: absolute; left: 844px; top: 116px; width: 372px; height: 532px; display: flex; flex-direction: column; gap: 22px; }}
  .side-blk {{ padding-bottom: 16px; border-bottom: 1px solid var(--rule-soft); }}
  .side-blk:last-child {{ border-bottom: none; }}
  .side-blk-h {{ font-size: 22px; font-weight: 700; color: var(--primary); margin-bottom: 5px; }}
  .side-blk-sub {{ font-size: 14.5px; font-weight: 700; letter-spacing: 0.8px; color: var(--accent); margin-bottom: 8px; }}
  .side-blk-p {{ font-size: 18px; line-height: 1.5; color: var(--ink); }}

  .bot-kpi-strip {{
    position: absolute; left: 64px; right: 64px; top: 558px; height: 100px;
    border-top: 1.2px solid var(--hairline); display: flex; justify-content: space-between; padding-top: 16px;
  }}
  .bot-kpi-item {{ width: 360px; display: flex; align-items: flex-start; gap: 16px; }}
  .bot-kpi-num {{ font-size: 42px; font-weight: 700; line-height: 1.05; color: var(--primary); white-space: nowrap; }}
  .bot-kpi-num.accent {{ color: var(--accent); }}
  .bot-kpi-head {{ font-size: 17px; font-weight: 700; color: var(--primary); margin-bottom: 4px; }}
  .bot-kpi-desc {{ font-size: 15px; line-height: 1.38; color: var(--muted); }}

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
  .tcc-grid {{ position: absolute; left: 64px; top: 120px; width: 1152px; display: grid; grid-template-columns: 540px 560px; gap: 52px; align-items: start; }}
  .tcc-box {{ border: 1.2px solid var(--primary); background: var(--paper); }}
  .tcc-box.accent {{ border-color: var(--accent); }}
  .tcc-hdr {{ padding: 13px 20px; background: var(--primary); color: var(--paper); font-size: 20px; font-weight: 700; }}
  .tcc-hdr.accent {{ background: var(--accent); }}
  .tcc-open-hdr {{ font-size: 24px; font-weight: 700; color: var(--primary); margin-bottom: 16px; }}
  .tcc-open-hdr.accent {{ color: var(--accent); }}
  .tcc-body {{ padding: 20px 22px 22px 22px; }}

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
  .sec-marg-k {{ font-size: 14px; font-weight: 700; letter-spacing: 0.8px; color: var(--accent); margin-bottom: 4px; }}
  .sec-marg-v {{ font-size: 14.5px; line-height: 1.52; color: var(--muted); }}

  /* XHS 3 — 铁人张进喜 Small Multiples + Solid Key Takeaway Anchor (`small_multiples_grid`) */
  .smg-top {{ position: absolute; left: 64px; top: 110px; width: 1152px; min-height: 102px; display: grid; grid-template-columns: 136px 1fr; gap: 24px; align-items: stretch; }}
  .smg-anchor {{ background: var(--primary); color: var(--paper); padding: 14px 16px; display: flex; flex-direction: column; justify-content: center; font-size: 18px; font-weight: 700; line-height: 1.25; }}
  .smg-lead {{ border-top: 1px solid var(--hairline); border-bottom: 1px solid var(--hairline); padding: 10px 0; display: flex; align-items: center; }}
  .smg-grid {{ position: absolute; left: 64px; top: 230px; width: 1152px; height: 424px; display: grid; grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 18px 26px; }}
  .smg-grid.tall {{ top: 116px; height: 538px; }}
  .smg-panel {{ display: flex; flex-direction: column; border: 1px solid var(--rule-soft); }}
  .smg-phdr {{ height: 32px; background: var(--mist); padding: 0 14px; display: flex; align-items: center; font-size: 13.5px; font-weight: 700; color: var(--primary); }}
  .smg-phdr.focal {{ background: {_blend(p.accent, p.paper, 0.13)}; color: var(--accent); }}
  .smg-pbody {{ flex: 1; padding: 8px 10px 4px 10px; display: flex; align-items: center; justify-content: center; }}

  /* XHS 4 — Red.coco KPI -> Arrow -> Dashed Layered Architecture (`kpi_architecture_split`) */
  .kas-wrap {{ position: absolute; left: 64px; top: 122px; width: 1152px; height: 528px; display: grid; grid-template-columns: 360px 64px 728px; align-items: center; }}
  .kas-kpis {{ display: flex; flex-direction: column; gap: 20px; }}
  .kas-kpi-row {{ display: grid; grid-template-columns: 122px 1fr; gap: 14px; align-items: center; padding-bottom: 16px; border-bottom: 1px solid var(--rule-soft); }}
  .kas-kpi-row:last-child {{ border-bottom: none; }}
  .kas-num {{ font-family: var(--font-display); font-size: 32px; font-weight: 700; color: var(--accent); line-height: 1.05; }}
  .kas-desc-h {{ font-size: 15px; font-weight: 700; color: var(--primary); margin-bottom: 3px; }}
  .kas-desc-p {{ font-size: 13.5px; line-height: 1.38; color: var(--muted); }}
  .kas-arch {{ border: 1.4px dashed var(--accent); padding: 20px 22px; display: flex; flex-direction: column; gap: 14px; }}
  .kas-arch-title {{ font-size: 16px; font-weight: 700; color: var(--primary); text-align: center; }}
  .kas-layer {{ border: 1px solid var(--primary); padding: 14px 18px; background: var(--paper); }}
  .kas-layer.solid {{ background: var(--primary); color: var(--paper); border-color: var(--primary); }}
  .kas-layer.tint {{ background: var(--mist); border-color: var(--hairline); }}
  .kas-layer-h {{ font-size: 15px; font-weight: 700; margin-bottom: 4px; color: var(--primary); }}
  .kas-layer.solid .kas-layer-h {{ color: var(--paper); }}
  .kas-layer-d {{ font-size: 13.5px; line-height: 1.42; color: var(--ink); }}
  .kas-layer.solid .kas-layer-d {{ color: {_blend(p.paper, p.primary, 0.84)}; }}

  /* XHS 5 — Strategy / Table + Radar Evidence Split (`strategy_evidence_split`) */
  .ses-wrap {{ position: absolute; left: 64px; top: 122px; width: 1152px; height: 526px; display: grid; grid-template-columns: 580px 524px; gap: 48px; align-items: start; }}
  .ses-sub {{ font-size: 14px; font-weight: 700; letter-spacing: 0.8px; color: var(--accent); margin-bottom: 12px; }}

  /* Clean Asymmetric Thesis, Booktabs Table Spread & Conclusion Synthesis */
  .th-wrap {{ position: absolute; left: 64px; top: 120px; width: 1152px; height: 526px; display: grid; grid-template-columns: 380px 716px; gap: 56px; }}
  .th-left {{ border-right: 1px solid var(--hairline); padding-right: 36px; display: flex; flex-direction: column; justify-content: space-between; }}
  .th-q {{ font-family: var(--font-display); font-size: 28px; font-weight: 700; line-height: 1.36; color: var(--primary); }}
  .bts-wrap {{ position: absolute; left: 64px; top: 118px; width: 1152px; display: grid; grid-template-columns: 760px 344px; gap: 48px; align-items: start; }}
  .bts-wrap.full {{ grid-template-columns: 1fr; }}
  .con-wrap {{ position: absolute; left: 64px; top: 118px; width: 1152px; height: 528px; display: grid; grid-template-columns: 730px 366px; gap: 56px; }}
  .con-item {{ display: grid; grid-template-columns: 56px 1fr; gap: 16px; padding-bottom: 18px; margin-bottom: 18px; border-bottom: 1px solid var(--rule-soft); }}
  .con-item:last-child {{ border-bottom: none; }}
  .con-idx {{ font-family: var(--font-display); font-size: 38px; font-weight: 700; color: var(--accent); line-height: 1.04; }}
  .con-side {{ border-left: 1px solid var(--hairline); padding-left: 30px; }}

  /* International Magazine Spread (`magazine_spread` — Monocle / Cereal / FT Weekend) */
  .mag-wrap {{
    position: absolute; left: 64px; top: 112px; width: 1152px; height: 526px;
    display: grid; grid-template-columns: 500px 604px; gap: 48px; align-items: stretch;
  }}
  .mag-left {{
    border-right: 1px solid var(--hairline); padding: 4px 42px 6px 0;
    display: flex; flex-direction: column; justify-content: space-between;
  }}
  .mag-hero-val {{
    font-family: var(--font-cover); font-size: 92px; font-weight: 700; line-height: 0.96;
    letter-spacing: -2.0px; color: var(--accent); margin-bottom: 16px;
  }}
  .mag-hero-rule {{ width: 58px; height: 3px; background: var(--primary); margin-bottom: 16px; }}
  .mag-hero-lbl {{ font-size: 24px; font-weight: 700; line-height: 1.30; color: var(--primary); margin-bottom: 10px; }}
  .mag-hero-cap {{ font-size: 18px; line-height: 1.50; color: var(--ink); }}
  .mag-quote-box {{
    border-left: 4px solid var(--accent); padding-left: 26px; margin-top: 6px;
  }}
  .mag-quote {{
    font-family: var(--font-cover); font-size: 30px; font-weight: 700; line-height: 1.36;
    color: var(--primary); margin-bottom: 16px;
  }}
  .mag-qattr {{ font-size: 16px; font-weight: 700; letter-spacing: 0.6px; color: var(--accent); }}
  .mag-submetrics {{
    border-top: 1px solid var(--hairline); padding-top: 14px;
    display: grid; grid-template-columns: repeat(2, 1fr); gap: 20px;
  }}
  .mag-sm-val {{ font-family: var(--font-display); font-size: 32px; font-weight: 700; line-height: 1.04; color: var(--primary); }}
  .mag-sm-lbl {{ font-size: 15px; font-weight: 700; color: var(--ink); margin-top: 4px; }}
  .mag-sm-note {{ font-size: 13.5px; line-height: 1.36; color: var(--muted); margin-top: 3px; }}
  .mag-right {{
    padding-top: 4px; display: flex; flex-direction: column; justify-content: flex-start; gap: 14px;
  }}
  .mag-right table.booktabs-tbl.compact {{ font-size: 16.5px; }}
  .mag-right table.booktabs-tbl.compact th,
  .mag-right table.booktabs-tbl.compact td {{ padding: 7px 12px; }}
  .mag-rhdr {{ font-size: 20.5px; font-weight: 700; color: var(--primary); letter-spacing: 0.3px; }}

  /* Compositional Visual Design Paradigm (`composed_grid` — 4 Orthogonal Axes, ZERO Template Cloning!) */
  .cg-stage {{ position: absolute; left: 64px; top: 114px; width: 1152px; height: 538px; }}
  .cg-stage.with-strip {{ height: 472px; }}
  .cg-stage.div-hairline {{ padding-top: 8px; }}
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
  .cg-zone.s-tinted {{ background: var(--mist); padding: 20px 22px; }}
  .cg-zone.s-tinted.focal {{ background: {_blend(p.accent, p.paper, 0.10)}; }}
  .cg-zone.s-outlined {{ background: var(--paper); border: 1.2px solid var(--primary); padding: 20px 22px; }}
  .cg-zone.s-outlined.focal {{ border-color: var(--accent); }}
  .cg-zone.s-dashed {{ background: var(--paper); border: 1.4px dashed var(--accent); padding: 20px 22px; }}
  .cg-zone.s-solid {{ background: var(--primary); color: var(--paper); padding: 20px 22px; }}
  .cg-zhdr {{ font-size: 20px; font-weight: 700; letter-spacing: 0.3px; color: var(--primary); }}
  .cg-zhdr.focal {{ color: var(--accent); }}
  .cg-zone.s-solid .cg-zhdr {{ color: {_blend(p.paper, p.primary, 0.84)}; }}
  .cg-zsub {{ font-size: 15.5px; font-weight: 700; letter-spacing: 0.5px; color: var(--accent); margin-top: -6px; }}
  .cg-ztxt {{ font-size: 19.5px; line-height: 1.54; color: var(--ink); }}
  .cg-zone.s-solid .cg-ztxt {{ color: var(--paper); }}
  .cg-mstack {{ display: flex; flex-direction: column; gap: 16px; }}
  .cg-mitem {{ border-top: 1px solid var(--rule-soft); padding-top: 14px; }}
  .cg-mitem:first-child {{ border-top: none; padding-top: 0; }}
  .cg-zone.s-solid .cg-mitem {{ border-top-color: {_blend(p.paper, p.primary, 0.24)}; }}
  .cg-mval {{ font-family: var(--font-display); font-size: 46px; font-weight: 700; line-height: 1.04; color: var(--accent); }}
  .cg-zone.s-solid .cg-mval {{ color: var(--paper); }}
  .cg-mlbl {{ font-size: 17px; font-weight: 700; color: var(--primary); margin-top: 5px; }}
  .cg-zone.s-solid .cg-mlbl {{ color: {_blend(p.paper, p.primary, 0.82)}; }}
  .cg-mnote {{ font-size: 15px; line-height: 1.44; color: var(--muted); margin-top: 3px; }}
  .cg-zone.s-solid .cg-mnote {{ color: {_blend(p.paper, p.primary, 0.72)}; }}
  .cg-strip-hair {{
    position: absolute; left: 64px; right: 64px; top: 604px; height: 50px;
    border-top: 1.5px solid var(--primary); display: flex; align-items: center;
    font-size: 17.5px; font-weight: 600; color: var(--primary);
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
    s_attrs = _slide_meta_attrs(sdata, deck_spec)
    e_cols = vs.palette.get_entity_colors()
    e_tints = vs.palette.get_entity_tints()
    body_parts: List[str] = []

    def _fig(obj: Dict[str, Any], w_px: int, h_px: int) -> str:
        return _figure_or_svg(obj, vs, w_px, h_px, base_dir, deck_native_charts=deck_native_charts)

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
        if sdata.get("chart_spec") or sdata.get("figure_path"):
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
            f'<div class="sec-left"><div><div class="sec-num">{_esc(sec_num)}</div><div class="sec-rule"></div>'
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
            inner = _figure_or_svg(pan, vs, 536, ph, base_dir) if (pan.get("chart_spec") or pan.get("figure_path")) else _render_bullets_html(pan.get("bullets") or [], vs, extra_cls="compact")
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
        arrow_svg = (
            f'<svg viewBox="0 0 64 48" width="64" height="48" aria-label="架构传导箭头">'
            f'<line x1="6" y1="24" x2="46" y2="24" stroke="{vs.palette.accent}" stroke-width="2.4"/>'
            f'<polygon points="58,24 44,16 44,32" fill="{vs.palette.accent}"/></svg>'
        )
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
            "type": "tonal_chevron_flow",
            "steps": list(sdata.get("milestones") or sdata.get("stages") or []),
            "summary_arrow": sdata.get("bottom_takeaway") or "",
        }
        body_parts.append(f'<div class="emp-full">{render_chart_html_snippet(cs, vs, 1152, 480)}</div>')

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
        if sdata.get("chart_spec") or sdata.get("figure_path"):
            r_in = _figure_or_svg(sdata, vs, 524, 460, base_dir)
        elif sdata.get("right_chart_spec"):
            r_in = render_chart_html_snippet(sdata["right_chart_spec"], vs, 524, 460)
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
            left_top_parts.append(f'<div class="mag-hero-val" style="font-size:{hv_fs};">{_esc(hv)}</div><div class="mag-hero-rule"></div>')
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
        has_fig = bool(sdata.get("chart_spec") or sdata.get("figure_path"))
        has_tbl = bool(sdata.get("table"))
        r_bullets = list(sdata.get("bullets") or sdata.get("takeaways") or sdata.get("right_bullets") or [])
        if has_fig:
            fh = 224 if (has_tbl or r_bullets) else 468
            right_parts.append(_fig(sdata, 604, fh))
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
            s_cls = {"tinted": "s-tinted", "outlined": "s-outlined", "dashed": "s-dashed", "solid_primary": "s-solid"}.get(surf, "")
            f_cls = "focal" if is_f else ""
            pptx_attr = ' data-pptx-name="STRUCTURAL_OUTLINE_BOX"' if surf in ("outlined", "dashed") else (' data-pptx-name="STRUCTURAL_SOLID_BAR"' if surf == "solid_primary" else "")
            pad_sub = 40 if s_cls else 0
            in_w, in_h = max(180, zw - pad_sub), max(120, zh - pad_sub - (30 if zn.get("header") else 0))
            parts_z: List[str] = []
            if zn.get("header"):
                parts_z.append(f'<div class="cg-zhdr {f_cls}">{_esc(zn["header"])}</div>')
            if zn.get("subhead"):
                parts_z.append(f'<div class="cg-zsub">{_esc(zn["subhead"])}</div>')
            if zn.get("chart_spec") or zn.get("figure_path"):
                fig_h = in_h - (80 if (zn.get("bullets") or zn.get("text")) else 0)
                parts_z.append(_fig(zn, in_w, max(140, fig_h)))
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
        if sdata.get("chart_spec") or sdata.get("figure_path"):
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

#!/usr/bin/env python3
"""
Parametric Editorial SVG Illustration & Data-Visualization Factory (svg_factory.py)

Generates razor-sharp, zero-collision, single-palette-locked inline `<svg>` graphics
for both Track A (Art-Directed HTML+SVG) and Track B (WorkBuddy `deck.json` -> HTML -> PPTX).

Every color inside every SVG is derived strictly from the deck's locked `VisualSystem`
(`palette.primary`, `palette.accent`, `palette.paper`, `palette.ink`, `palette.muted`,
`palette.hairline`, `palette.table_tint`, `palette.get_entity_colors()` / `get_entity_tints()`),
guaranteeing 100% palette unity across the entire presentation with zero AI slop,
zero gradients, zero shadows, and zero manual Bézier guesswork for weak models.

Supported native SVG chart/illustration types:
  - editorial_cover_plate  : Minimalist architectural / research technical line-art plate
  - sankey_flow            : 3-stage smooth cubic Bézier Sankey diagram with 1 focal accent path
  - thin_ring_donut        : Crisp thin-ring donut with centered tabular-nums total + callout rows
  - regional_corridor_map  : Minimalist geometric corridor pin map with proportional focal pin
  - bar_comparison         : Crisp horizontal or vertical editorial bar chart
  - area_line_combo        : Smooth cubic Bézier multi-entity wave + lagged curve + curved callouts
  - hanging_baseline_bar   : Dashed expectation band + accent y=0 baseline + hanging bars
  - node_link_metrics      : Aspect-exact circular cause-effect pairs + flat tapered bridges
  - treemap_drivers        : Squarified flat treemap (cold-gray anchors vs. entity-colored levers)
  - stacked_winner_minibars: Multi-panel horizontal mini-bars lighting up ONLY stage winners
  - line_series            : Multi-entity crisp SVG curves with curved-arrow annotations
  - bubble_matrix          : 3-variable SVG bubble diagnostic matrix with median hairlines
"""

from __future__ import annotations

import base64
import html as _html
import math
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from design_tokens import VisualSystem, format_decimal, hex_to_rgb, normalize_hex

NATIVE_SVG_TYPES = {
    "editorial_cover_plate",
    "sankey_flow",
    "thin_ring_donut",
    "regional_corridor_map",
    "bar_comparison",
    "area_line_combo",
    "hanging_baseline_bar",
    "node_link_metrics",
    "treemap_drivers",
    "stacked_winner_minibars",
    "line_series",
    "bubble_matrix",
}


def _wrap_svg_lines(text: str, max_units: float, max_lines: int = 5) -> List[str]:
    """Wrap EN/ZH SVG callout/step text without orphan punctuation (。，、%) or broken numbers."""
    s = " ".join(str(text or "").split()).strip()
    if not s:
        return []
    no_start = set("。，、；：！？）》】」』%‰.,;:!?)")
    lines: List[str] = []
    cur, cur_u = "", 0.0
    i = 0
    while i < len(s):
        ch = s[i]
        # Keep ASCII alphanumeric + decimal + % tokens atomic so '14.6%' or '5%' never splits across lines
        if ch.isascii() and (ch.isalnum() or ch in "+-."):
            j = i + 1
            while j < len(s) and s[j].isascii() and (s[j].isalnum() or s[j] in ".,%+-"):
                j += 1
            tok = s[i:j]
            tu = len(tok) * 0.56
            if cur and cur_u + tu > max_units:
                lines.append(cur.strip())
                cur, cur_u = tok, tu
            else:
                cur += tok
                cur_u += tu
            i = j
            continue
        cu = 1.0 if (ord(ch) >= 0x3000) else (0.62 if not ch.isascii() else 0.54)
        if cur and cur_u + cu > max_units and ch not in no_start:
            lines.append(cur.strip())
            cur, cur_u = ch, cu
        else:
            cur += ch
            cur_u += cu
        i += 1
    if cur.strip():
        lines.append(cur.strip())
    return lines[:max_lines]


def _esc(s: Any) -> str:
    return _html.escape(str(s), quote=True)


def _blend(hex_fg: str, hex_bg: str, alpha: float) -> str:
    fr, fg, fb = hex_to_rgb(hex_fg)
    br, bg, bb = hex_to_rgb(hex_bg)
    a = max(0.0, min(1.0, float(alpha)))
    r = int(round(fr * a + br * (1.0 - a)))
    g = int(round(fg * a + bg * (1.0 - a)))
    b = int(round(fb * a + bb * (1.0 - a)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _font_sans_css(vs: VisualSystem) -> str:
    return f"{vs.fonts.body}, Hiragino Sans GB, PT Sans, sans-serif"


def _font_serif_css(vs: VisualSystem) -> str:
    return f"{vs.fonts.display}, Songti SC, PT Serif, serif"


# =============================================================================
# 1. EDITORIAL ARCHITECTURAL / RESEARCH COVER LINE-ART PLATE
# =============================================================================

def svg_editorial_cover_plate(spec: Dict[str, Any], vs: VisualSystem, w: int = 432, h: int = 540) -> str:
    """Bespoke architectural / technical monograph line-art plate locked 100% to `vs.palette`."""
    p = vs.palette
    sans = _font_sans_css(vs)
    mono = "PT Mono, monospace"

    grid_c = _blend(p.hairline, p.paper, 0.72)
    ring_c = _blend(p.muted, p.paper, 0.40)
    stone_fill = _blend(p.primary, p.paper, 0.08)
    pav_fill = _blend(p.table_tint, p.paper, 0.55)
    roof_fill = _blend(p.primary, p.paper, 0.05)
    sub_ink = _blend(p.ink, p.paper, 0.72)

    badge_kicker = _esc(spec.get("badge_kicker", "POLICY SIGNAL · 机制传导"))
    badge_value = _esc(spec.get("badge_value", "核心指标 +14.6% (p < 0.01)"))
    meta_l1 = _esc(spec.get("meta_left_1", "N = 48,600"))
    meta_l2 = _esc(spec.get("meta_left_2", "COHORTS: 2013 – 2023"))
    meta_r1 = _esc(spec.get("meta_right_1", "METHOD: CS-DiD"))
    meta_r2 = _esc(spec.get("meta_right_2", "PRE-TREND p = 0.72"))
    alt = _esc(spec.get("alt_text", "极简编辑风建筑与清洁能源系统线稿插画"))

    # Compute dynamic badge width so text never clips right edge
    est_bw = max(176, int(max(len(str(spec.get("badge_kicker", ""))) * 8.2, len(str(spec.get("badge_value", ""))) * 8.8) + 28))
    est_bw = min(230, est_bw)

    return f"""<svg viewBox="0 0 432 540" width="{w}" height="{h}" aria-label="{alt}">
  <title>{alt}</title>
  <g stroke="{grid_c}" stroke-width="0.75">
    <line x1="20" y1="70" x2="412" y2="70"/>
    <line x1="20" y1="180" x2="412" y2="180"/>
    <line x1="20" y1="290" x2="412" y2="290"/>
    <line x1="20" y1="400" x2="412" y2="400"/>
    <line x1="112" y1="22" x2="112" y2="508"/>
    <line x1="216" y1="22" x2="216" y2="508"/>
    <line x1="320" y1="22" x2="320" y2="508"/>
  </g>

  <circle cx="296" cy="144" r="104" fill="none" stroke="{ring_c}" stroke-width="1" stroke-dasharray="3 4"/>
  <circle cx="296" cy="144" r="66" fill="{stone_fill}" stroke="{ring_c}" stroke-width="1"/>
  <circle cx="296" cy="144" r="24" fill="{_blend(p.accent, p.paper, 0.14)}" stroke="{p.accent}" stroke-width="1.25"/>
  <circle cx="296" cy="144" r="4.5" fill="{p.accent}"/>

  <g stroke="{sub_ink}" stroke-width="1.15" fill="none" stroke-linecap="square">
    <line x1="350" y1="400" x2="350" y2="214"/>
    <line x1="350" y1="214" x2="350" y2="152"/>
    <line x1="350" y1="214" x2="402" y2="244"/>
    <line x1="350" y1="214" x2="300" y2="248"/>
    <circle cx="350" cy="214" r="3.5" fill="{p.paper}" stroke="{p.primary}" stroke-width="1.2"/>
  </g>

  <rect x="64" y="216" width="128" height="184" fill="{stone_fill}" stroke="{p.primary}" stroke-width="1.3"/>
  <g stroke="{p.muted}" stroke-width="0.85">
    <line x1="84" y1="234" x2="84" y2="384"/>
    <line x1="104" y1="234" x2="104" y2="384"/>
    <line x1="124" y1="234" x2="124" y2="384"/>
    <line x1="144" y1="234" x2="144" y2="384"/>
    <line x1="164" y1="234" x2="164" y2="384"/>
  </g>
  <line x1="64" y1="264" x2="192" y2="264" stroke="{p.primary}" stroke-width="1"/>
  <line x1="64" y1="316" x2="192" y2="316" stroke="{p.primary}" stroke-width="1"/>

  <rect x="148" y="286" width="164" height="114" fill="{pav_fill}" stroke="{p.primary}" stroke-width="1.45"/>
  <polyline points="148,286 176,262 176,286 204,262 204,286 232,262 232,286 260,262 260,286 288,262 288,286 312,266 312,286"
            fill="{roof_fill}" stroke="{p.primary}" stroke-width="1.2" stroke-linejoin="miter"/>
  <rect x="166" y="314" width="128" height="24" fill="{stone_fill}" stroke="{p.primary}" stroke-width="1"/>
  <line x1="208" y1="314" x2="208" y2="338" stroke="{p.primary}" stroke-width="0.9"/>
  <line x1="252" y1="314" x2="252" y2="338" stroke="{p.primary}" stroke-width="0.9"/>
  <rect x="212" y="356" width="36" height="44" fill="{p.primary}"/>

  <rect x="34" y="336" width="114" height="64" fill="{p.paper}" stroke="{p.primary}" stroke-width="1.3"/>
  <line x1="48" y1="358" x2="134" y2="358" stroke="{p.primary}" stroke-width="1"/>
  <line x1="48" y1="376" x2="134" y2="376" stroke="{p.primary}" stroke-width="0.85" stroke-dasharray="6 4"/>

  <line x1="16" y1="400" x2="416" y2="400" stroke="{p.primary}" stroke-width="1.8"/>
  <line x1="16" y1="408" x2="416" y2="408" stroke="{ring_c}" stroke-width="0.75"/>

  <path d="M 90 216 L 90 144 L 268 144" fill="none" stroke="{p.accent}" stroke-width="1.3" stroke-dasharray="4 3"/>
  <circle cx="90" cy="216" r="3.5" fill="{p.accent}"/>
  <rect x="20" y="70" width="{est_bw}" height="50" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.15"/>
  <text x="32" y="90" font-family="{sans}" font-size="11.5" font-weight="700" fill="{p.accent}">{badge_kicker}</text>
  <text x="32" y="109" font-family="{sans}" font-size="12.5" font-weight="700" fill="{p.primary}">{badge_value}</text>

  <g font-family="{mono}" font-size="10.5" fill="{p.muted}">
    <line x1="34" y1="448" x2="154" y2="448" stroke="{p.primary}" stroke-width="1.2"/>
    <line x1="34" y1="442" x2="34" y2="454" stroke="{p.primary}" stroke-width="1.2"/>
    <line x1="94" y1="444" x2="94" y2="452" stroke="{p.primary}" stroke-width="1"/>
    <line x1="154" y1="442" x2="154" y2="454" stroke="{p.primary}" stroke-width="1.2"/>
    <text x="34" y="470">{meta_l1}</text>
    <text x="34" y="490">{meta_l2}</text>
    <text x="236" y="470">{meta_r1}</text>
    <text x="236" y="490">{meta_r2}</text>
  </g>
</svg>"""


# =============================================================================
# 2. EDITORIAL 3-STAGE SMOOTH BEZIER SANKEY FLOW
# =============================================================================

def svg_sankey_flow(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 432) -> str:
    """
    3-Stage Mathematical Conservation Bézier Sankey Diagram (diagram-design caliber):
    spec = {
      "stage_headers": ["01 BUDGET", "02 STAGE", "03 OUTCOME"],
      "legend_normal": "有效流向",
      "legend_focal": "低效损耗 (11.0%)",
      "source_node": {"label": "绿色研发财政补贴", "sub": "12,000 万元（年度总盘）", "value": 12000},
      "mid_nodes": [{"id": "a", "label": "...", "sub": "...", "value": 4800, "focal": false}, ...],
      "end_nodes": [{"id": "p", "label": "...", "sub": "...", "note": "...", "value": 7680, "focal": false}, ...],
      "links": [{"from": "a", "to": "p", "value": 4080, "focal": false}, ...]
    }
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    vb_w, vb_h = 1152.0, 432.0

    headers = list(spec.get("stage_headers") or ["01 资金总额 · BUDGET", "02 研发投向 · STAGE", "03 产出评估 · OUTCOME"])
    src = spec.get("source_node") or {"label": "Total Budget", "sub": "100%", "value": 100.0}
    mids: List[Dict[str, Any]] = list(spec.get("mid_nodes") or [])
    ends: List[Dict[str, Any]] = list(spec.get("end_nodes") or [])
    links: List[Dict[str, Any]] = list(spec.get("links") or [])

    total_v = float(src.get("value") or sum(float(m["value"]) for m in mids) or 100.0)
    bar_w = 18.0
    x1, x2, x3 = 16.0, 444.0, 884.0
    usable_h = 296.0
    top_y = 56.0
    gap_mid = 18.0
    gap_end = 22.0

    scale = usable_h / max(1e-6, total_v)

    # Layout source node centered vertically to match mid stack
    mid_total_h = sum(float(m["value"]) * scale for m in mids) + gap_mid * max(0, len(mids) - 1)
    src_h = total_v * scale
    src_y0 = top_y + max(0.0, (mid_total_h - src_h) * 0.16)

    mid_pos: Dict[str, Tuple[float, float, bool]] = {}
    cur_y = top_y
    for m in mids:
        mh = max(14.0, float(m["value"]) * scale)
        mid_pos[str(m["id"])] = (cur_y, cur_y + mh, bool(m.get("focal", False)))
        cur_y += mh + gap_mid

    end_pos: Dict[str, Tuple[float, float, bool]] = {}
    cur_y = top_y
    for e in ends:
        eh = max(14.0, float(e["value"]) * scale)
        end_pos[str(e["id"])] = (cur_y, cur_y + eh, bool(e.get("focal", False)))
        cur_y += eh + gap_end

    # Snap focal leak outcome straight across if single focal mid -> single focal end
    focal_mids = [m for m in mids if m.get("focal")]
    focal_ends = [e for e in ends if e.get("focal")]
    if len(focal_mids) == 1 and len(focal_ends) == 1:
        fm_id = str(focal_mids[0]["id"])
        fe_id = str(focal_ends[0]["id"])
        fy0, fy1, _ = mid_pos[fm_id]
        ey0, ey1, _ = end_pos[fe_id]
        if fy0 > ey0:
            end_pos[fe_id] = (fy0, fy0 + (ey1 - ey0), True)

    parts: List[str] = []
    alt = _esc(spec.get("alt_text") or spec.get("title") or "三阶段贝塞尔桑基流向图")
    parts.append(f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}">')
    parts.append(f"<title>{alt}</title>")

    # Stage headers + zero-collision inline legend in wide open corridor x=224..420
    parts.append(f'<g font-family="{sans}" font-size="12.5" font-weight="700" letter-spacing="1.4" fill="{p.muted}">')
    parts.append(f'  <text x="{x1}" y="24">{_esc(headers[0])}</text>')
    if len(headers) > 1:
        parts.append(f'  <text x="{x2}" y="24">{_esc(headers[1])}</text>')
    if len(headers) > 2:
        parts.append(f'  <text x="{x3}" y="24">{_esc(headers[2])}</text>')
    parts.append("</g>")
    parts.append(f'<line x1="{x1}" y1="36" x2="{vb_w - 16:.0f}" y2="36" stroke="{p.hairline}" stroke-width="1"/>')

    leg_norm = _esc(spec.get("legend_normal", "有效流向"))
    leg_foc = _esc(spec.get("legend_focal", "焦点损耗路径"))
    norm_rib = _blend(p.primary, p.paper, 0.14)
    parts.append(f'<rect x="596" y="13" width="11" height="11" fill="{norm_rib}"/>')
    parts.append(f'<text x="612" y="23" font-family="{sans}" font-size="12" fill="{p.muted}">{leg_norm}</text>')
    parts.append(f'<rect x="684" y="13" width="11" height="11" fill="{p.accent}"/>')
    parts.append(f'<text x="700" y="23" font-family="{sans}" font-size="12" font-weight="700" fill="{p.accent}">{leg_foc}</text>')

    # Stage 1 -> Stage 2 ribbons
    src_cursor = src_y0
    cx12 = (x1 + bar_w + x2) / 2.0
    rib_shades = (_blend(p.primary, p.paper, 0.13), _blend(p.primary, p.paper, 0.10), _blend(p.primary, p.paper, 0.08))
    for i, m in enumerate(mids):
        mid_id = str(m["id"])
        my0, my1, is_f = mid_pos[mid_id]
        dh = float(m["value"]) * scale
        sy0, sy1 = src_cursor, src_cursor + dh
        src_cursor = sy1
        fill = _blend(p.accent, p.paper, 0.24) if is_f else rib_shades[i % len(rib_shades)]
        parts.append(
            f'<path d="M {x1 + bar_w:.1f} {sy0:.1f} C {cx12:.1f} {sy0:.1f}, {cx12:.1f} {my0:.1f}, {x2:.1f} {my0:.1f} '
            f'L {x2:.1f} {my1:.1f} C {cx12:.1f} {my1:.1f}, {cx12:.1f} {sy1:.1f}, {x1 + bar_w:.1f} {sy1:.1f} Z" '
            f'fill="{fill}" fill-opacity="0.82"/>'
        )

    # Stage 2 -> Stage 3 ribbons
    mid_out_cur: Dict[str, float] = {k: v[0] for k, v in mid_pos.items()}
    end_in_cur: Dict[str, float] = {k: v[0] for k, v in end_pos.items()}
    cx23 = (x2 + bar_w + x3) / 2.0
    for idx_l, lk in enumerate(links):
        fid, tid = str(lk["from"]), str(lk["to"])
        if fid not in mid_pos or tid not in end_pos:
            continue
        lv = float(lk["value"]) * scale
        y_a0 = mid_out_cur[fid]
        y_a1 = min(mid_pos[fid][1], y_a0 + lv)
        mid_out_cur[fid] = y_a1
        y_b0 = end_in_cur[tid]
        y_b1 = min(end_pos[tid][1], y_b0 + lv)
        end_in_cur[tid] = y_b1
        is_f = bool(lk.get("focal", False)) or mid_pos[fid][2] or end_pos[tid][2]
        fill = _blend(p.accent, p.paper, 0.28) if is_f else rib_shades[idx_l % len(rib_shades)]
        parts.append(
            f'<path d="M {x2 + bar_w:.1f} {y_a0:.1f} C {cx23:.1f} {y_a0:.1f}, {cx23:.1f} {y_b0:.1f}, {x3:.1f} {y_b0:.1f} '
            f'L {x3:.1f} {y_b1:.1f} C {cx23:.1f} {y_b1:.1f}, {cx23:.1f} {y_a1:.1f}, {x2 + bar_w:.1f} {y_a1:.1f} Z" '
            f'fill="{fill}" fill-opacity="0.78"/>'
        )
        if is_f and abs((y_a0 + y_a1) - (y_b0 + y_b1)) < 6.0:
            ym = (y_a0 + y_a1) / 2.0
            parts.append(f'<line x1="{x2 + bar_w:.1f}" y1="{ym:.1f}" x2="{x3:.1f}" y2="{ym:.1f}" stroke="{p.accent}" stroke-width="1.2" stroke-dasharray="5 4"/>')

    # Crisp Vertical Node Bars
    parts.append(f'<rect x="{x1}" y="{src_y0:.1f}" width="{bar_w}" height="{src_h:.1f}" fill="{p.primary}"/>')
    node_shades = (p.primary, _blend(p.primary, p.paper, 0.78), _blend(p.primary, p.paper, 0.56))
    for i, m in enumerate(mids):
        my0, my1, is_f = mid_pos[str(m["id"])]
        col = p.accent if is_f else node_shades[i % len(node_shades)]
        parts.append(f'<rect x="{x2}" y="{my0:.1f}" width="{bar_w}" height="{my1 - my0:.1f}" fill="{col}"/>')
    for i, e in enumerate(ends):
        ey0, ey1, is_f = end_pos[str(e["id"])]
        col = p.accent if is_f else (p.primary if i == 0 else _blend(p.primary, p.paper, 0.52))
        parts.append(f'<rect x="{x3}" y="{ey0:.1f}" width="{bar_w}" height="{ey1 - ey0:.1f}" fill="{col}"/>')

    # Crisp Labels
    parts.append(f'<g font-family="{sans}">')
    parts.append(f'  <text x="{x1 + bar_w + 14:.1f}" y="{src_y0 + 48:.1f}" font-size="16" font-weight="700" fill="{p.primary}">{_esc(src.get("label", ""))}</text>')
    if src.get("sub"):
        parts.append(f'  <text x="{x1 + bar_w + 14:.1f}" y="{src_y0 + 72:.1f}" font-size="13.5" font-weight="600" fill="{p.muted}">{_esc(src["sub"])}</text>')

    for m in mids:
        my0, my1, is_f = mid_pos[str(m["id"])]
        ym = (my0 + my1) / 2.0
        col_t = p.accent if is_f else p.primary
        col_s = p.accent if is_f else p.muted
        parts.append(f'  <text x="{x2 - 12:.1f}" y="{ym - 3:.1f}" text-anchor="end" font-size="15" font-weight="700" fill="{col_t}">{_esc(m.get("label", ""))}</text>')
        if m.get("sub"):
            parts.append(f'  <text x="{x2 - 12:.1f}" y="{ym + 17:.1f}" text-anchor="end" font-size="13" font-weight="{"600" if is_f else "400"}" fill="{col_s}">{_esc(m["sub"])}</text>')

    for e in ends:
        ey0, ey1, is_f = end_pos[str(e["id"])]
        ym = (ey0 + ey1) / 2.0
        col_t = p.accent if is_f else p.primary
        col_s = p.accent if is_f else p.muted
        parts.append(f'  <text x="{x3 + bar_w + 14:.1f}" y="{ym - 4:.1f}" font-size="15.5" font-weight="700" fill="{col_t}">{_esc(e.get("label", ""))}</text>')
        if e.get("sub"):
            parts.append(f'  <text x="{x3 + bar_w + 14:.1f}" y="{ym + 17:.1f}" font-size="13.5" font-weight="600" fill="{col_s}">{_esc(e["sub"])}</text>')
        if e.get("note") and (ey1 - ey0) >= 85:
            parts.append(f'  <text x="{x3 + bar_w + 14:.1f}" y="{ym + 37:.1f}" font-size="12" fill="{p.muted}">{_esc(e["note"])}</text>')
    parts.append("</g></svg>")
    return "\n".join(parts)


# =============================================================================
# 3. THIN-RING DONUT SVG (Institutional Proportion Exhibit)
# =============================================================================

def svg_thin_ring_donut(spec: Dict[str, Any], vs: VisualSystem, w: int = 498, h: int = 192) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    slices: List[Dict[str, Any]] = list(spec.get("slices") or [])[:4]
    total = sum(float(s["value"]) for s in slices) or 1.0
    center_val = _esc(spec.get("center_value", ""))
    center_sub = _esc(spec.get("center_sub", ""))
    alt = _esc(spec.get("alt_text") or spec.get("title") or "样本构成环形图")

    cx, cy, r = 128.0, 96.0, 64.0
    circ = 2.0 * math.pi * r
    ring_cols = (p.primary, _blend(p.primary, p.paper, 0.24), _blend(p.primary, p.paper, 0.45), p.accent)

    parts = [f'<svg viewBox="0 0 498 192" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    # Base ring
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{_blend(p.primary, p.paper, 0.16)}" stroke-width="22"/>')

    # Draw segments clockwise from 12 o'clock (offset = circ * 0.25)
    acc_len = 0.0
    for idx, sl in enumerate(slices):
        frac = float(sl["value"]) / total
        seg_len = frac * circ
        col = p.accent if sl.get("focal") else ring_cols[idx % len(ring_cols)]
        offset = circ * 0.25 - acc_len
        if seg_len > 1.0:
            parts.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="22" '
                f'stroke-dasharray="{seg_len - 1.5:.2f} {circ - seg_len + 1.5:.2f}" stroke-dashoffset="{offset:.2f}"/>'
            )
        acc_len += seg_len

    if center_val:
        parts.append(f'<text x="{cx}" y="{cy + 2:.1f}" text-anchor="middle" font-family="{sans}" font-size="22" font-weight="700" fill="{p.primary}">{center_val}</text>')
    if center_sub:
        parts.append(f'<text x="{cx}" y="{cy + 21:.1f}" text-anchor="middle" font-family="{sans}" font-size="11.5" fill="{p.muted}">{center_sub}</text>')

    # Direct right-hand callout rows (zero floating legend box)
    y_start = 42.0 if len(slices) <= 2 else 24.0
    step_y = 66.0 if len(slices) <= 2 else 46.0
    for idx, sl in enumerate(slices):
        col = p.accent if sl.get("focal") else ring_cols[idx % len(ring_cols)]
        y0 = y_start + idx * step_y
        pct = format_decimal(100.0 * float(sl["value"]) / total, 1, suffix="%")
        parts.append(f'<rect x="234" y="{y0:.1f}" width="12" height="12" fill="{col}"/>')
        parts.append(f'<text x="254" y="{y0 + 11:.1f}" font-family="{sans}" font-size="14.5" font-weight="700" fill="{p.primary if idx == 0 else p.ink}">{_esc(sl.get("label", ""))} · {pct}</text>')
        if sl.get("detail"):
            parts.append(f'<text x="254" y="{y0 + 31:.1f}" font-family="{sans}" font-size="12.5" fill="{p.muted}">{_esc(sl["detail"])}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 4. MINIMALIST GEOMETRIC REGIONAL PIN MAP SVG
# =============================================================================

def svg_regional_corridor_map(spec: Dict[str, Any], vs: VisualSystem, w: int = 608, h: int = 192) -> str:
    """Clean editorial geometric corridor pin map locked to `vs.palette`."""
    p = vs.palette
    sans = _font_sans_css(vs)
    pins: List[Dict[str, Any]] = list(spec.get("pins") or [])[:4]
    alt = _esc(spec.get("alt_text") or spec.get("title") or "区域分布极简打点地图")
    grid_c = _blend(p.hairline, p.paper, 0.55)
    land_fill = _blend(p.primary, p.paper, 0.07)
    land_edge = _blend(p.primary, p.paper, 0.30)

    # Canonical clean 4-corridor anchor slots (x_pin, y_pin, x_txt, y_txt, align)
    default_slots = [
        (360, 62, 444, 38, "start"),
        (402, 110, 448, 106, "start"),
        (350, 152, 444, 158, "start"),
        (218, 110, 20, 150, "start"),
    ]
    parts = [
        f'<svg viewBox="0 0 608 192" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>',
        f'<g stroke="{grid_c}" stroke-width="0.9">'
        f'<line x1="16" y1="48" x2="592" y2="48"/><line x1="16" y1="96" x2="592" y2="96"/><line x1="16" y1="144" x2="592" y2="144"/>'
        f'<line x1="150" y1="10" x2="150" y2="182"/><line x1="300" y1="10" x2="300" y2="182"/><line x1="450" y1="10" x2="450" y2="182"/>'
        f"</g>",
        f'<path d="M 104 68 L 190 42 L 296 34 L 386 24 L 444 46 L 424 88 L 446 116 L 418 154 L 352 172 L 284 166 L 214 148 L 136 138 L 94 108 Z" '
        f'fill="{land_fill}" stroke="{land_edge}" stroke-width="1.2"/>',
        f'<polyline points="280,38 308,94 294,164" fill="none" stroke="{p.paper}" stroke-width="1.4"/>',
        f'<polyline points="140,104 308,94 436,104" fill="none" stroke="{p.paper}" stroke-width="1.4"/>',
    ]

    for idx, pin in enumerate(pins):
        px, py, tx, ty, align = default_slots[idx]
        px = float(pin.get("x", px))
        py = float(pin.get("y", py))
        is_f = bool(pin.get("focal", False))
        col = p.accent if is_f else (p.primary if idx == 0 else _blend(p.primary, p.paper, 0.70 if idx == 2 else 0.50))
        if is_f:
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="14" fill="{_blend(p.accent, p.paper, 0.18)}"/>')
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{6.5 if is_f else 5.5}" fill="{col}"/>')
        lx2 = tx - 6 if tx > px else tx + 114
        parts.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{lx2:.1f}" y2="{ty + 2:.1f}" stroke="{col}" stroke-width="{1.2 if is_f else 1.0}"/>')
        lbl = f"{pin.get('label', '')} {pin.get('value', '')}".strip()
        parts.append(f'<text x="{tx}" y="{ty}" text-anchor="{align}" font-family="{sans}" font-size="{14 if is_f else 13.5}" font-weight="700" fill="{col}">{_esc(lbl)}</text>')
        if pin.get("note"):
            parts.append(f'<text x="{tx}" y="{ty + 17}" text-anchor="{align}" font-family="{sans}" font-size="11.5" fill="{p.muted}">{_esc(pin["note"])}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 5. CRISP EDITORIAL HORIZONTAL / VERTICAL BAR SVG
# =============================================================================

def svg_bar_comparison(spec: Dict[str, Any], vs: VisualSystem, w: int = 498, h: int = 192) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    labels = list(spec.get("labels") or [])
    values = [float(v) for v in (spec.get("values") or [])]
    n = max(1, len(labels))
    max_v = max((abs(v) for v in values), default=1.0)
    focal_idx = spec.get("focal_index", 0)
    dec = int(spec.get("decimals", 1))
    sfx = str(spec.get("suffix", spec.get("value_suffix", "%")))
    signed = bool(spec["signed"]) if "signed" in spec else any(v < 0 for v in values)
    orient = str(spec.get("orientation") or ("vertical" if spec.get("callout_box") else "horizontal")).lower()
    callout = spec.get("callout_box") if isinstance(spec.get("callout_box"), dict) else None
    ring_spec = spec.get("highlight_ring")
    ring_idx: Optional[int] = None
    if ring_spec is True:
        ring_idx = int(focal_idx) if focal_idx is not None else 0
    elif isinstance(ring_spec, dict) and ring_spec.get("index") is not None:
        ring_idx = int(ring_spec["index"])
    alt = _esc(spec.get("alt_text") or spec.get("title") or "分项对比柱状图")

    vb_w, vb_h = float(w), float(h)
    grid_c = _blend(p.hairline, p.paper, 0.55)
    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    if orient == "vertical":
        # Vertical editorial bar chart with optional XHS curved chart-to-callout arrow & Red.coco focal Accent ring!
        pl = 36.0
        pr = (vb_w * 0.62) if callout else (vb_w - 18.0)
        pt = 34.0 if spec.get("title") else 24.0
        pb = vb_h - 38.0
        pw, ph = max(140.0, pr - pl), max(80.0, pb - pt)
        if spec.get("title"):
            parts.append(f'  <text x="{pl:.1f}" y="18" font-size="14" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')
        for frac in (0.5, 1.0):
            gy = pb - ph * frac
            parts.append(f'  <line x1="{pl:.1f}" y1="{gy:.1f}" x2="{pr:.1f}" y2="{gy:.1f}" stroke="{grid_c}" stroke-width="1"/>')
        parts.append(f'  <line x1="{pl:.1f}" y1="{pb:.1f}" x2="{pr:.1f}" y2="{pb:.1f}" stroke="{p.primary}" stroke-width="1.2"/>')

        slot_w = pw / n
        bw = min(56.0, slot_w * 0.58)
        muted_bar = _blend(p.primary, p.paper, 0.28)
        bar_tops: List[Tuple[float, float]] = []
        for i, (lbl, val) in enumerate(zip(labels, values)):
            is_f = (focal_idx is not None and i == int(focal_idx))
            xc = pl + (i + 0.5) * slot_w
            bh = max(8.0, (abs(val) / (max_v * 1.15)) * ph)
            yt = pb - bh
            bar_tops.append((xc, yt))
            col = p.accent if is_f else muted_bar
            v_txt = format_decimal(val, dec, signed=signed, suffix=sfx)
            parts.append(f'  <rect x="{xc - bw / 2:.1f}" y="{yt:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
            parts.append(f'  <text x="{xc:.1f}" y="{yt - 9:.1f}" text-anchor="middle" font-size="13" font-weight="{"700" if is_f else "600"}" fill="{p.accent if is_f else p.primary}">{_esc(v_txt)}</text>')
            if ring_idx is not None and i == ring_idx:
                rx = max(24.0, len(v_txt) * 5.2 + 8.0)
                parts.append(f'  <ellipse cx="{xc:.1f}" cy="{yt - 13.5:.1f}" rx="{rx:.1f}" ry="13.5" fill="none" stroke="{p.accent}" stroke-width="2.1"/>')
            parts.append(f'  <text x="{xc:.1f}" y="{pb + 20:.1f}" text-anchor="middle" font-size="12" font-weight="{"700" if is_f else "400"}" fill="{p.primary if is_f else p.ink}">{_esc(lbl)}</text>')

        # XHS Curved Chart-to-Callout Connector Arrow (content-hugging height, zero dead air!)
        if callout and bar_tops:
            c_idx_raw = callout.get("index", callout.get("target_index", focal_idx if focal_idx is not None else 0))
            ci = int(c_idx_raw) % len(bar_tops)
            bx_t, by_t = bar_tops[ci]
            cb_x = pr + 38.0
            cb_w = max(140.0, vb_w - cb_x - 8.0)
            cb_y = pt + 22.0
            c_title = str(callout.get("title") or "")
            c_text = str(callout.get("text") or "")
            c_lines = _wrap_svg_lines(c_text, max_units=max(10.0, (cb_w - 30.0) / 12.6), max_lines=6)
            natural_h = (48.0 if c_title else 24.0) + len(c_lines) * 19.0 + 14.0
            cb_h = min(pb - cb_y - 16.0, max(78.0, natural_h))
            parts.append(f'  <rect x="{cb_x:.1f}" y="{cb_y:.1f}" width="{cb_w:.1f}" height="{cb_h:.1f}" fill="{_blend(p.accent, p.paper, 0.06)}" stroke="{p.accent}" stroke-width="1.35"/>')
            cy_txt = cb_y + 26.0
            if c_title:
                parts.append(f'  <text x="{cb_x + 14:.1f}" y="{cy_txt:.1f}" font-size="13.5" font-weight="700" fill="{p.accent}">{_esc(c_title)}</text>')
                cy_txt += 22.0
            for li, ln in enumerate(c_lines):
                parts.append(f'  <text x="{cb_x + 14:.1f}" y="{cy_txt + li * 19:.1f}" font-size="12" fill="{p.ink}">{_esc(ln)}</text>')
            # Smooth cubic Bézier Accent arc arriving cleanly from outside left of the callout box (zero crossover!)
            sx, sy = bx_t + bw * 0.28, max(pt + 6.0, by_t - 26.0)
            ex, ey = cb_x - 6.0, cb_y + 28.0
            c1x, c1y = sx + (ex - sx) * 0.36, min(sy, ey) - 24.0
            c2x, c2y = ex - 24.0, ey - 10.0
            parts.append(f'  <path d="M {sx:.1f} {sy:.1f} C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {ex:.1f} {ey:.1f}" fill="none" stroke="{p.accent}" stroke-width="2.1"/>')
            parts.append(f'  <polygon points="{cb_x - 1:.1f},{ey + 1:.1f} {ex - 8:.1f},{ey - 5:.1f} {ex - 7:.1f},{ey + 5:.1f}" fill="{p.accent}"/>')
        parts.append("</g></svg>")
        return "\n".join(parts)

    axis_x = 118.0
    bar_max_w = max(120.0, vb_w - axis_x - 94.0)
    top_pad = 16.0
    row_step = (vb_h - top_pad - 12.0) / n
    bar_h = min(26.0, row_step * 0.58)

    parts.append(f'  <line x1="{axis_x:.1f}" y1="10" x2="{axis_x:.1f}" y2="{vb_h - 10:.1f}" stroke="{p.primary}" stroke-width="1.2"/>')
    for frac in (0.5, 1.0):
        gx = axis_x + bar_max_w * frac
        parts.append(f'  <line x1="{gx:.1f}" y1="10" x2="{gx:.1f}" y2="{vb_h - 10:.1f}" stroke="{grid_c}" stroke-width="1"/>')

    shades = (p.primary, _blend(p.primary, p.paper, 0.68), _blend(p.primary, p.paper, 0.44), _blend(p.primary, p.paper, 0.25))
    for i, (lbl, val) in enumerate(zip(labels, values)):
        is_f = (focal_idx is not None and i == int(focal_idx))
        yc = top_pad + (i + 0.5) * row_step
        bw = max(6.0, (abs(val) / max_v) * bar_max_w)
        col = p.accent if (is_f and spec.get("accent_focal_bar")) else shades[i % len(shades)]
        v_txt = format_decimal(val, dec, signed=signed, suffix=sfx)
        parts.append(f'  <text x="{axis_x - 10:.1f}" y="{yc + 5:.1f}" text-anchor="end" font-size="13.8" font-weight="{"700" if is_f else "400"}" fill="{p.primary if is_f else p.ink}">{_esc(lbl)}</text>')
        parts.append(f'  <rect x="{axis_x + 1:.1f}" y="{yc - bar_h / 2:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" fill="{col}"/>')
        vx = axis_x + bw + 9.0
        parts.append(f'  <text x="{vx:.1f}" y="{yc + 5:.1f}" font-size="13.8" font-weight="{"700" if is_f else "600"}" fill="{p.accent if is_f else p.muted}">{_esc(v_txt)}</text>')
        if ring_idx is not None and i == ring_idx:
            rx = max(24.0, len(v_txt) * 5.0 + 7.0)
            parts.append(f'  <ellipse cx="{vx + rx - 8:.1f}" cy="{yc + 0.5:.1f}" rx="{rx:.1f}" ry="13.5" fill="none" stroke="{p.accent}" stroke-width="2.0"/>')
    parts.append("</g></svg>")
    return "\n".join(parts)


# =============================================================================
# 6. SMOOTH CUBIC BEZIER MULTI-ENTITY AREA-LINE WAVE SVG
# =============================================================================

def _catmull_rom_svg_path(pts: Sequence[Tuple[float, float]]) -> str:
    """Convert ordered (x, y) control points into a smooth SVG cubic Bézier path."""
    if len(pts) < 2:
        return ""
    d = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d.append(f"C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {p2[0]:.1f} {p2[1]:.1f}")
    return " ".join(d)


def svg_area_line_combo(spec: Dict[str, Any], vs: VisualSystem, w: int = 696, h: int = 336) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    e_tints = p.get_entity_tints()
    x_labels = [str(x) for x in (spec.get("x_labels") or spec.get("periods") or [])]
    entities: List[Dict[str, Any]] = list(spec.get("entities") or [])
    if not entities and spec.get("area_values") and spec.get("line_values"):
        entities = [{"label": spec.get("line_label", "Series"), "entity": 0, "area_values": spec["area_values"], "line_values": spec["line_values"]}]

    n_x = max(2, len(x_labels))
    vb_w, vb_h = float(w), float(h)
    pl, pr, pt, pb = 46.0, vb_w - 22.0, 48.0, vb_h - 40.0
    pw, ph = pr - pl, pb - pt
    xs = [pl + 12.0 + (pw - 24.0) * (i / max(1, n_x - 1)) for i in range(n_x)]

    max_a = max((float(v) for e in entities for v in (e.get("area_values") or [0])), default=1.0)
    max_l = max((float(v) for e in entities for v in (e.get("line_values") or [0])), default=1.0)
    y_a_top = max_a * 1.25
    y_l_top = max_l * 1.32

    def map_ya(v: float) -> float:
        return pb - (max(0.0, v) / max(1e-6, y_a_top)) * ph

    def map_yl(v: float) -> float:
        return pb - (max(0.0, v) / max(1e-6, y_l_top)) * ph

    alt = _esc(spec.get("alt_text") or spec.get("title") or "双编码面积波与折线图")
    grid_c = _blend(p.hairline, p.paper, 0.65)
    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']

    # Title + Inline Legend with distinct stroke-style swatches (100% readable in strict 1-Primary + 1-Accent!)
    dash_styles = ("", "6 3", "", "2 3")
    stroke_ws = (2.2, 2.0, 2.7, 1.8)
    if spec.get("title"):
        parts.append(f'<text x="0" y="18" font-family="{sans}" font-size="14" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')
    lx = vb_w - max(210.0, len(entities) * 62.0)
    for idx, ent in enumerate(entities):
        ei = int(ent.get("entity", idx)) % len(e_cols)
        col = e_cols[ei]
        ds = dash_styles[ei % len(dash_styles)]
        da = f' stroke-dasharray="{ds}"' if ds else ""
        parts.append(f'<line x1="{lx:.1f}" y1="13" x2="{lx + 18:.1f}" y2="13" stroke="{col}" stroke-width="{stroke_ws[ei % 4]}"{da}/>')
        parts.append(f'<text x="{lx + 23:.1f}" y="17.5" font-family="{sans}" font-size="12" font-weight="700" fill="{col}">{_esc(ent.get("label", f"E{idx+1}"))}</text>')
        lx += 58.0

    # Whisper horizontal grid + clean L-axes
    for k in range(1, 5):
        gy = pb - ph * (k / 4.0)
        parts.append(f'<line x1="{pl:.1f}" y1="{gy:.1f}" x2="{pr:.1f}" y2="{gy:.1f}" stroke="{grid_c}" stroke-width="1"/>')
        tv = y_a_top * (k / 4.0)
        parts.append(f'<text x="{pl - 8:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="{sans}" font-size="11" fill="{p.muted}">{format_decimal(tv, int(spec.get("area_decimals", 0)))}</text>')
    parts.append(f'<text x="{pl - 8:.1f}" y="{pb + 4:.1f}" text-anchor="end" font-family="{sans}" font-size="11" fill="{p.muted}">0</text>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pt:.1f}" x2="{pl:.1f}" y2="{pb:.1f}" stroke="{p.muted}" stroke-width="1"/>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pb:.1f}" x2="{pr:.1f}" y2="{pb:.1f}" stroke="{p.ink}" stroke-width="1.1"/>')

    step_t = max(1, n_x // 7)
    for i in range(0, n_x, step_t):
        parts.append(f'<text x="{xs[i]:.1f}" y="{pb + 21:.1f}" text-anchor="middle" font-family="{sans}" font-size="11" fill="{p.muted}">{_esc(x_labels[i])}</text>')

    # Area waves (focal Accent entity highlighted slightly stronger; neutral peers calm translucent mist)
    for idx, ent in enumerate(entities):
        ei = int(ent.get("entity", idx)) % len(e_cols)
        col = e_cols[ei]
        is_acc = (col.upper() == p.accent.upper())
        av = [float(v) for v in (ent.get("area_values") or [])]
        pts = [(xs[i], map_ya(av[i])) for i in range(min(len(xs), len(av)))]
        if len(pts) >= 2:
            line_d = _catmull_rom_svg_path(pts)
            area_d = f"{line_d} L {pts[-1][0]:.1f} {pb:.1f} L {pts[0][0]:.1f} {pb:.1f} Z"
            op = "0.18" if is_acc else ("0.11" if ei == 0 else "0.08")
            parts.append(f'<path d="{area_d}" fill="{col}" fill-opacity="{op}" stroke="{col}" stroke-width="0.9" stroke-opacity="0.42"/>')

    # Overlaid conversion curves with distinct stroke styles (solid / dashed / bold focal Accent / dotted)
    for idx, ent in enumerate(entities):
        ei = int(ent.get("entity", idx)) % len(e_cols)
        col = e_cols[ei]
        ds = dash_styles[ei % len(dash_styles)]
        da = f' stroke-dasharray="{ds}"' if ds else ""
        sw = stroke_ws[ei % len(stroke_ws)]
        lv = [float(v) for v in (ent.get("line_values") or [])]
        pts = [(xs[i], map_yl(lv[i])) for i in range(min(len(xs), len(lv)))]
        if len(pts) >= 2:
            parts.append(f'<path d="{_catmull_rom_svg_path(pts)}" fill="none" stroke="{col}" stroke-width="{sw}"{da}/>')
            pk_i = max(range(len(lv)), key=lambda j: lv[j])
            if pk_i < len(pts):
                parts.append(f'<circle cx="{pts[pk_i][0]:.1f}" cy="{pts[pk_i][1]:.1f}" r="{5.0 if col.upper() == p.accent.upper() else 4.2}" fill="{col}" stroke="{p.paper}" stroke-width="1.5"/>')

    # Curved-arrow callout annotations
    for ann in (spec.get("annotations") or []):
        ax_i = float(ann["x"])
        ay_v = float(ann["y"])
        tx_i = float(ann.get("tx", ax_i + 1.2))
        ty_v = float(ann.get("ty", ay_v * 1.15))
        ei = int(ann.get("entity", 0)) % len(e_cols) if ann.get("entity") is not None else None
        col = e_cols[ei] if ei is not None else p.accent
        tint = e_tints[ei] if ei is not None else p.table_tint
        x_pt = pl + 12.0 + (pw - 24.0) * (ax_i / max(1, n_x - 1))
        y_pt = map_yl(ay_v)
        x_bx = max(pl + 74.0, min(pr - 74.0, pl + 12.0 + (pw - 24.0) * (tx_i / max(1, n_x - 1))))
        y_bx = max(pt + 22.0, min(pb - 36.0, map_yl(ty_v)))
        lines = str(ann.get("text", "")).splitlines() or [""]
        bw = max(116.0, max(len(ln) for ln in lines) * 11.5 + 18.0)
        bh = 22.0 if len(lines) == 1 else 40.0
        parts.append(f'<rect x="{x_bx - bw / 2:.1f}" y="{y_bx - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{tint}" stroke="{col}" stroke-width="1"/>')
        for li, ln in enumerate(lines[:2]):
            ly = y_bx + (4.0 if len(lines) == 1 else (-4.0 if li == 0 else 12.0))
            parts.append(f'<text x="{x_bx:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="{sans}" font-size="11" font-weight="{"700" if li == 0 else "400"}" fill="{p.ink}">{_esc(ln)}</text>')
        # Smooth quadratic leader curve to peak
        sx = x_bx - bw / 2 if x_pt < x_bx - bw * 0.25 else (x_bx + bw / 2 if x_pt > x_bx + bw * 0.25 else x_bx)
        sy = y_bx + bh / 2 if y_pt > y_bx else y_bx - bh / 2
        qcx = (sx + x_pt) / 2.0 - (14.0 if x_pt < sx else -14.0)
        qcy = (sy + y_pt) / 2.0 - 8.0
        parts.append(f'<path d="M {sx:.1f} {sy:.1f} Q {qcx:.1f} {qcy:.1f} {x_pt:.1f} {y_pt - 7:.1f}" fill="none" stroke="{col}" stroke-width="1.25"/>')
        parts.append(f'<circle cx="{x_pt:.1f}" cy="{y_pt - 7:.1f}" r="2.2" fill="{col}"/>')

    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 7. HANGING BASELINE BAR SVG
# =============================================================================

def svg_hanging_baseline_bar(spec: Dict[str, Any], vs: VisualSystem, w: int = 536, h: int = 308) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    labels = list(spec.get("labels") or [])
    vals = [float(v) for v in (spec.get("values") or [])]
    hang = [-abs(v) if v > 0 and spec.get("force_downward", True) else v for v in vals]
    n = max(1, len(labels))
    max_abs = max((abs(v) for v in hang), default=10.0)
    focal_idx = spec.get("focal_index")
    dec = int(spec.get("decimals", 1))
    sfx = str(spec.get("suffix", "%"))
    alt = _esc(spec.get("alt_text") or spec.get("title") or "悬垂基线柱图")

    vb_w, vb_h = float(w), float(h)
    base_y = 94.0
    max_bar_h = vb_h - base_y - 44.0
    band_l, band_r = 34.0, vb_w - 14.0
    bar_grays = (_blend(p.primary, p.paper, 0.16), _blend(p.primary, p.paper, 0.28), _blend(p.primary, p.paper, 0.40))

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    if spec.get("title"):
        parts.append(f'<text x="0" y="20" font-family="{sans}" font-size="15" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')
    parts.append(f'<line x1="28" y1="42" x2="28" y2="{vb_h - 38:.1f}" stroke="{p.muted}" stroke-width="1.1"/>')
    if spec.get("ylabel"):
        parts.append(f'<text x="14" y="{(42 + vb_h - 38) / 2:.1f}" transform="rotate(-90 14 {(42 + vb_h - 38) / 2:.1f})" text-anchor="middle" font-family="{sans}" font-size="12" fill="{p.muted}">{_esc(spec["ylabel"])}</text>')

    parts.append(f'<rect x="{band_l}" y="44" width="{band_r - band_l:.1f}" height="50" fill="{p.table_tint}" stroke="{p.hairline}" stroke-width="1" stroke-dasharray="4 3"/>')
    if spec.get("expected_label"):
        parts.append(f'<text x="{band_l + 14:.1f}" y="73" font-family="{sans}" font-size="12" font-style="italic" fill="{p.muted}">{_esc(spec["expected_label"])}</text>')
    if spec.get("baseline_label"):
        parts.append(f'<text x="{band_r - 10:.1f}" y="84" text-anchor="end" font-family="{sans}" font-size="12" font-weight="700" fill="{p.accent}">{_esc(spec["baseline_label"])}</text>')
    parts.append(f'<line x1="28" y1="{base_y}" x2="{band_r + 4:.1f}" y2="{base_y}" stroke="{p.accent}" stroke-width="2"/>')

    slot_w = (band_r - band_l - 24.0) / n
    bw = min(116.0, slot_w * 0.72)
    for i, (lbl, hv) in enumerate(zip(labels, hang)):
        is_f = (focal_idx is not None and i == int(focal_idx))
        xc = band_l + 12.0 + (i + 0.5) * slot_w
        bh = max(36.0, (abs(hv) / max_abs) * max_bar_h)
        fc = p.accent if is_f else bar_grays[i % len(bar_grays)]
        tc = p.paper if is_f else p.ink
        v_str = format_decimal(hv, dec, signed=True, suffix=sfx)
        parts.append(f'<rect x="{xc - bw / 2:.1f}" y="{base_y + 1:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{fc}"/>')
        parts.append(f'<text x="{xc:.1f}" y="{base_y + min(bh * 0.48, 72.0):.1f}" text-anchor="middle" font-family="{sans}" font-size="13.5" font-weight="700" fill="{tc}">{_esc(lbl)}</text>')
        parts.append(f'<text x="{xc:.1f}" y="{base_y + bh + 22:.1f}" text-anchor="middle" font-family="{sans}" font-size="15" font-weight="700" fill="{p.accent if is_f else p.primary}">{_esc(v_str)}</text>')

    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 8. ASPECT-EXACT CIRCULAR NODE-LINK METRICS SVG
# =============================================================================

def svg_node_link_metrics(spec: Dict[str, Any], vs: VisualSystem, w: int = 556, h: int = 320) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    pairs: List[Dict[str, Any]] = list(spec.get("pairs") or [])[:3]
    n = max(1, len(pairs))
    vb_w, vb_h = float(w), float(h)
    row_h = vb_h / n
    r_l = min(60.0, row_h * 0.37)
    r_r = r_l * 1.07
    cx_l, cx_r = vb_w * 0.25, vb_w * 0.75
    stroke_c = _blend(p.muted, p.paper, 0.55)
    alt = _esc(spec.get("alt_text") or spec.get("title") or "圆环连线指标传导信息图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    for idx, pr in enumerate(pairs):
        cy = (idx + 0.5) * row_h
        parts.append(
            f'<polygon points="{cx_l:.1f},{cy - r_l:.1f} {cx_r:.1f},{cy - r_r:.1f} '
            f'{cx_r:.1f},{cy + r_r:.1f} {cx_l:.1f},{cy + r_l:.1f}" '
            f'fill="{p.table_tint}" stroke="{p.hairline}" stroke-width="1"/>'
        )
        for cx_c, rad_c, lk, vk, is_r in (
            (cx_l, r_l, "left_label", "left_value", False),
            (cx_r, r_r, "right_label", "right_value", True),
        ):
            val_s = str(pr.get(vk, ""))
            is_neg = is_r and val_s.strip().startswith("-")
            val_col = p.accent if is_neg else p.primary
            est_half = len(val_s) * 8.4
            txt_x = cx_c + 7.0
            dot_x = max(cx_c - rad_c * 0.78, txt_x - est_half - 11.0)
            parts.append(f'<circle cx="{cx_c:.1f}" cy="{cy:.1f}" r="{rad_c:.1f}" fill="{p.paper}" stroke="{stroke_c}" stroke-width="1.35"/>')
            parts.append(f'<text x="{cx_c:.1f}" y="{cy - 15:.1f}" text-anchor="middle" font-family="{sans}" font-size="13.5" font-weight="700" fill="{p.muted}">{_esc(pr.get(lk, ""))}</text>')
            parts.append(f'<circle cx="{dot_x:.1f}" cy="{cy + 13:.1f}" r="4" fill="{p.accent}"/>')
            parts.append(f'<text x="{txt_x:.1f}" y="{cy + 20:.1f}" text-anchor="middle" font-family="{sans}" font-size="24" font-weight="700" fill="{val_col}">{_esc(val_s)}</text>')

        mx = (cx_l + cx_r) / 2.0
        if pr.get("bridge_note"):
            parts.append(f'<text x="{mx:.1f}" y="{cy - 10:.1f}" text-anchor="middle" font-family="{sans}" font-size="13" font-weight="600" fill="{p.muted}">{_esc(pr["bridge_note"])}</text>')
        parts.append(f'<line x1="{mx - 28:.1f}" y1="{cy + 6:.1f}" x2="{mx + 24:.1f}" y2="{cy + 6:.1f}" stroke="{p.muted}" stroke-width="1.3"/>')
        parts.append(f'<polygon points="{mx + 30:.1f},{cy + 6:.1f} {mx + 22:.1f},{cy + 2:.1f} {mx + 22:.1f},{cy + 10:.1f}" fill="{p.muted}"/>')

    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 9. TREEMAP, STACKED WINNER MINIBARS, LINE SERIES & BUBBLE MATRIX SVGs
# =============================================================================

def _squarify(items: List[Dict[str, Any]], x: float, y: float, w: float, h: float) -> List[Dict[str, Any]]:
    if not items:
        return []
    if len(items) == 1:
        d = dict(items[0])
        d.update({"x": x, "y": y, "w": w, "h": h})
        return [d]
    tot = sum(float(i["weight"]) for i in items) or 1.0
    acc, split = 0.0, 1
    for i, it in enumerate(items[:-1], start=1):
        acc += float(it["weight"])
        split = i
        if acc >= tot / 2.0:
            break
    l_it, r_it = items[:split], items[split:]
    frac = sum(float(i["weight"]) for i in l_it) / tot
    if w >= h:
        w1 = w * frac
        return _squarify(l_it, x, y, w1, h) + _squarify(r_it, x + w1, y, w - w1, h)
    h1 = h * frac
    return _squarify(l_it, x, y, w, h1) + _squarify(r_it, x, y + h1, w, h - h1)


def svg_treemap_drivers(spec: Dict[str, Any], vs: VisualSystem, w: int = 742, h: int = 496) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    raw = sorted(spec.get("items") or [], key=lambda d: float(d["weight"]), reverse=True)
    rects = _squarify(raw, 0.0, 0.0, float(w), float(h))
    grays = (_blend(p.primary, p.paper, 0.05), _blend(p.primary, p.paper, 0.09), _blend(p.primary, p.paper, 0.13))
    alt = _esc(spec.get("alt_text") or spec.get("title") or "矩形树图驱动拆解")
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    gi = 0
    for r in rects:
        role = r.get("role", "anchor")
        ent = r.get("entity")
        if role == "lever":
            if ent is not None:
                ei = int(ent) % len(e_cols)
                fill = e_cols[ei]
                tcol = p.paper
            else:
                fill, tcol = p.accent, p.paper
            vcol = tcol
        else:
            fill = grays[gi % len(grays)]
            gi += 1
            tcol = p.ink
            vcol = p.accent if r.get("negative") else p.muted
        val_txt = r.get("value_label") or format_decimal(float(r["weight"]), int(spec.get("decimals", 1)), suffix=str(spec.get("suffix", "%")))
        parts.append(f'<rect x="{r["x"]:.1f}" y="{r["y"]:.1f}" width="{r["w"]:.1f}" height="{r["h"]:.1f}" fill="{fill}" stroke="{p.paper}" stroke-width="3"/>')
        cx, cy = r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0
        if r["w"] * r["h"] >= 4200:
            parts.append(f'<text x="{cx:.1f}" y="{cy - 6:.1f}" text-anchor="middle" font-family="{sans}" font-size="14.5" font-weight="700" fill="{tcol}">{_esc(r.get("label", ""))}</text>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 16:.1f}" text-anchor="middle" font-family="{sans}" font-size="14" font-weight="700" fill="{vcol}">{_esc(val_txt)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_stacked_winner_minibars(spec: Dict[str, Any], vs: VisualSystem, w: int = 274, h: int = 468) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    panels: List[Dict[str, Any]] = list(spec.get("panels") or [])[:4]
    n_p = max(1, len(panels))
    alt = _esc(spec.get("alt_text") or "分节点赢家迷你柱图")
    pan_h = (float(h) - 16.0 * (n_p - 1)) / n_p
    muted_bar = _blend(p.primary, p.paper, 0.16)
    parts = [f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']

    for pi, pan in enumerate(panels):
        y0 = pi * (pan_h + 16.0)
        parts.append(f'<text x="0" y="{y0 + 14:.1f}" font-family="{sans}" font-size="13.5" font-weight="700" fill="{p.primary}">{_esc(pan.get("title", ""))}</text>')
        box_y, box_h = y0 + 22.0, pan_h - 24.0
        parts.append(f'<rect x="34" y="{box_y:.1f}" width="{w - 34}" height="{box_h:.1f}" fill="{p.table_tint}"/>')
        labels = list(pan.get("labels") or [])
        vals = [float(v) for v in (pan.get("values") or [])]
        winners = set(int(wi) for wi in (pan.get("winners") or []))
        max_v = max(vals) if vals else 1.0
        sfx = str(pan.get("suffix", "%"))
        dec = int(pan.get("decimals", 0))
        rh = box_h / max(1, len(labels))
        bh = min(18.0, rh * 0.62)
        for i, (lbl, v) in enumerate(zip(labels, vals)):
            is_w = i in winners
            yc = box_y + (i + 0.5) * rh
            bw = max(4.0, (v / max_v) * (w - 94.0))
            col = e_cols[i % len(e_cols)] if is_w else muted_bar
            parts.append(f'<text x="26" y="{yc + 4.5:.1f}" text-anchor="end" font-family="{sans}" font-size="12.5" font-weight="700" fill="{p.ink}">{_esc(lbl)}</text>')
            parts.append(f'<rect x="36" y="{yc - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
            parts.append(f'<text x="{42 + bw:.1f}" y="{yc + 4.5:.1f}" font-family="{sans}" font-size="12" font-weight="{"700" if is_w else "400"}" fill="{p.ink if is_w else p.muted}">{_esc(format_decimal(v, dec, suffix=sfx))}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_line_series(spec: Dict[str, Any], vs: VisualSystem, w: int = 560, h: int = 468) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    e_tints = p.get_entity_tints()
    x_labels = [str(x) for x in (spec.get("x_labels") or spec.get("x") or [])]
    series: List[Dict[str, Any]] = list(spec.get("series") or [])
    n_x = max(2, len(x_labels))
    vb_w, vb_h = float(w), float(h)
    pl, pr, pt, pb = 54.0, vb_w - 22.0, 26.0, vb_h - 36.0
    pw, ph = pr - pl, pb - pt
    xs = [pl + 6.0 + (pw - 12.0) * (i / max(1, n_x - 1)) for i in range(n_x)]
    all_y = [float(v) for s in series for v in (s.get("y") or [])]
    ylim = spec.get("ylim")
    y_lo = float(ylim[0]) if ylim else min(0.0, min(all_y, default=0.0))
    y_hi = float(ylim[1]) if ylim else max(1.0, max(all_y, default=1.0) * 1.12)
    dec = int(spec.get("decimals", 0))
    sfx = str(spec.get("suffix", "%"))

    def map_y(v: float) -> float:
        return pb - ((v - y_lo) / max(1e-6, y_hi - y_lo)) * ph

    alt = _esc(spec.get("alt_text") or spec.get("title") or "多系列趋势曲线图")
    grid_c = _blend(p.hairline, p.paper, 0.65)
    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    for k in range(5):
        yv = y_lo + (y_hi - y_lo) * (k / 4.0)
        gy = map_y(yv)
        if k > 0:
            parts.append(f'<line x1="{pl:.1f}" y1="{gy:.1f}" x2="{pr:.1f}" y2="{gy:.1f}" stroke="{grid_c}" stroke-width="1"/>')
        parts.append(f'<text x="{pl - 8:.1f}" y="{gy + 4:.1f}" text-anchor="end" font-family="{sans}" font-size="11.5" fill="{p.muted}">{format_decimal(yv, dec, suffix=sfx)}</text>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pt:.1f}" x2="{pl:.1f}" y2="{pb:.1f}" stroke="{p.muted}" stroke-width="1"/>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pb:.1f}" x2="{pr:.1f}" y2="{pb:.1f}" stroke="{p.ink}" stroke-width="1.1"/>')
    for i, xl in enumerate(x_labels):
        parts.append(f'<text x="{xs[i]:.1f}" y="{pb + 20:.1f}" text-anchor="middle" font-family="{sans}" font-size="11.5" fill="{p.muted}">{_esc(xl)}</text>')

    dash_styles = ("", "6 3", "", "2 3")
    stroke_ws = (2.3, 2.0, 2.7, 1.8)
    for idx, s in enumerate(series):
        ent = s.get("entity")
        ei = int(ent) % len(e_cols) if ent is not None else (2 if s.get("focal") else 0)
        col = e_cols[ei] if ent is not None else (p.accent if s.get("focal") else p.primary)
        ds = dash_styles[ei % 4]
        da = f' stroke-dasharray="{ds}"' if ds else ""
        ys = [float(v) for v in (s.get("y") or [])]
        pts = [(xs[i], map_y(ys[i])) for i in range(min(len(xs), len(ys)))]
        if len(pts) >= 2:
            d_pts = " ".join(f"{'M' if i == 0 else 'L'} {pt_i[0]:.1f} {pt_i[1]:.1f}" for i, pt_i in enumerate(pts))
            parts.append(f'<path d="{d_pts}" fill="none" stroke="{col}" stroke-width="{stroke_ws[ei % 4]}"{da}/>')
            for px_i, py_i in pts:
                parts.append(f'<circle cx="{px_i:.1f}" cy="{py_i:.1f}" r="3.4" fill="{col}" stroke="{p.paper}" stroke-width="1.1"/>')
            # Optional Red.coco Focal Accent Ring (`highlight_ring`) circling a peak point + direct value!
            hr = spec.get("highlight_ring")
            if isinstance(hr, dict) and int(hr.get("series", 0)) == idx:
                hi_i = int(hr.get("index", len(pts) - 1))
                if hi_i < 0:
                    hi_i = len(pts) + hi_i
                if 0 <= hi_i < len(pts):
                    hx, hy = pts[hi_i]
                    hv_txt = str(hr.get("label") or format_decimal(ys[hi_i], dec, suffix=sfx))
                    parts.append(f'<ellipse cx="{hx:.1f}" cy="{hy - 12:.1f}" rx="34" ry="18" fill="none" stroke="{p.accent}" stroke-width="2.1"/>')
                    parts.append(f'<text x="{hx:.1f}" y="{hy - 14:.1f}" text-anchor="middle" font-family="{sans}" font-size="12" font-weight="700" fill="{p.accent}">{_esc(hv_txt)}</text>')

    for ann in (spec.get("annotations") or []):
        ax_i, ay_v = float(ann["x"]), float(ann["y"])
        tx_i, ty_v = float(ann.get("tx", ax_i + 1.0)), float(ann.get("ty", ay_v + 15.0))
        ei = int(ann["entity"]) % len(e_cols) if ann.get("entity") is not None else None
        col = e_cols[ei] if ei is not None else p.accent
        tint = e_tints[ei] if ei is not None else p.table_tint
        xp = pl + 6.0 + (pw - 12.0) * (ax_i / max(1, n_x - 1))
        yp = map_y(ay_v)
        xb = max(pl + 68.0, min(pr - 68.0, pl + 6.0 + (pw - 12.0) * (tx_i / max(1, n_x - 1))))
        yb = max(pt + 22.0, min(pb - 24.0, map_y(ty_v)))
        lines = str(ann.get("text", "")).splitlines() or [""]
        bw = max(106.0, max(len(ln) for ln in lines) * 11.5 + 16.0)
        bh = 24.0 if len(lines) == 1 else 40.0
        parts.append(f'<rect x="{xb - bw / 2:.1f}" y="{yb - bh / 2:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{tint}" stroke="{col}" stroke-width="1"/>')
        for li, ln in enumerate(lines[:2]):
            ly = yb + (4.0 if len(lines) == 1 else (-4.0 if li == 0 else 12.0))
            parts.append(f'<text x="{xb:.1f}" y="{ly:.1f}" text-anchor="middle" font-family="{sans}" font-size="11.5" font-weight="{"700" if li == 0 else "400"}" fill="{p.ink}">{_esc(ln)}</text>')
        sy = yb + bh / 2 if yp > yb else yb - bh / 2
        parts.append(f'<path d="M {xb:.1f} {sy:.1f} Q {(xb + xp) / 2 + 10:.1f} {(sy + yp) / 2:.1f} {xp:.1f} {yp + (-6 if yp > sy else 6):.1f}" fill="none" stroke="{col}" stroke-width="1.25"/>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_bubble_matrix(spec: Dict[str, Any], vs: VisualSystem, w: int = 560, h: int = 336) -> str:
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    points: List[Dict[str, Any]] = list(spec.get("points") or [])
    xs = [float(pt["x"]) for pt in points] or [0.0, 1.0]
    ys = [float(pt["y"]) for pt in points] or [0.0, 1.0]
    szs = [float(pt.get("size", 100.0)) for pt in points] or [100.0]
    max_s = max(szs) or 1.0
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    x_pad = max(0.5, (x_max - x_min) * 0.25)
    y_pad = max(0.5, (y_max - y_min) * 0.28)
    x0, x1 = x_min - x_pad, x_max + x_pad
    y0, y1 = y_min - y_pad, y_max + y_pad * 1.15
    vb_w, vb_h = float(w), float(h)
    pl, pr, pt_y, pb = 54.0, vb_w - 22.0, 34.0, vb_h - 42.0

    def mx(v: float) -> float:
        return pl + ((v - x0) / max(1e-6, x1 - x0)) * (pr - pl)

    def my(v: float) -> float:
        return pb - ((v - y0) / max(1e-6, y1 - y0)) * (pb - pt_y)

    alt = _esc(spec.get("alt_text") or spec.get("title") or "气泡四象限诊断图")
    grid_c = _blend(p.hairline, p.paper, 0.65)
    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    if spec.get("title"):
        parts.append(f'<text x="0" y="18" font-family="{sans}" font-size="14.5" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pt_y:.1f}" x2="{pl:.1f}" y2="{pb:.1f}" stroke="{p.muted}" stroke-width="1"/>')
    parts.append(f'<line x1="{pl:.1f}" y1="{pb:.1f}" x2="{pr:.1f}" y2="{pb:.1f}" stroke="{p.ink}" stroke-width="1.1"/>')
    # Median quadrant crosshairs
    med_x = sorted(xs)[len(xs) // 2]
    med_y = sorted(ys)[len(ys) // 2]
    parts.append(f'<line x1="{mx(med_x):.1f}" y1="{pt_y:.1f}" x2="{mx(med_x):.1f}" y2="{pb:.1f}" stroke="{p.muted}" stroke-width="1" stroke-dasharray="4 3"/>')
    parts.append(f'<line x1="{pl:.1f}" y1="{my(med_y):.1f}" x2="{pr:.1f}" y2="{my(med_y):.1f}" stroke="{p.muted}" stroke-width="1" stroke-dasharray="4 3"/>')

    for i, pt_d in enumerate(points):
        ent = pt_d.get("entity")
        col = e_cols[int(ent) % len(e_cols)] if ent is not None else (p.accent if pt_d.get("focal") else p.primary)
        r_px = 10.0 + 18.0 * math.sqrt(float(pt_d.get("size", 100.0)) / max_s)
        cx_p, cy_p = mx(float(pt_d["x"])), my(float(pt_d["y"]))
        parts.append(f'<circle cx="{cx_p:.1f}" cy="{cy_p:.1f}" r="{r_px:.1f}" fill="{_blend(col, p.paper, 0.45)}" stroke="{col}" stroke-width="1.8"/>')
        parts.append(f'<text x="{cx_p:.1f}" y="{cy_p - r_px - 6:.1f}" text-anchor="middle" font-family="{sans}" font-size="13" font-weight="700" fill="{col}">{_esc(pt_d.get("label", ""))}</text>')

    if spec.get("xlabel"):
        parts.append(f'<text x="{(pl + pr) / 2:.1f}" y="{vb_h - 8:.1f}" text-anchor="middle" font-family="{sans}" font-size="12" fill="{p.muted}">{_esc(spec["xlabel"])}</text>')
    if spec.get("size_note"):
        parts.append(f'<text x="{pr:.1f}" y="{pb - 8:.1f}" text-anchor="end" font-family="{sans}" font-size="11.5" fill="{p.muted}">{_esc(spec["size_note"])}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# =============================================================================
# 10. XHS HIGH-CRAFT SVGs: MONOCHROME TONAL CHEVRON RAMP & RADAR SPIDERWEB
# =============================================================================

def svg_tonal_chevron_flow(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 440) -> str:
    """
    Red.coco-inspired Monochrome Primary Tonal Ramp Chamfered Process Flow:
    - 4-6 sharp chamfered architectural steps ramping smoothly down Primary tones (100% -> 82% -> 66% -> 50% -> 34%)
    - Final/focal culmination outlined crisply in Focal Accent on pure white canvas (zero gradients, zero shadows!)
    - Anchored by a full-width bottom Accent directional summary arrow bar.
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    steps: List[Dict[str, Any]] = list(spec.get("steps") or spec.get("milestones") or [])[:6]
    n = max(1, len(steps))
    vb_w, vb_h = float(w), float(h)
    gap = 18.0
    sw = (vb_w - gap * (n - 1)) / n
    top_y = 14.0
    slope_dy = 42.0
    bot_y = vb_h - (76.0 if spec.get("summary_arrow") else 18.0)
    alphas = (1.0, 0.82, 0.66, 0.50, 0.34, 0.22)
    alt = _esc(spec.get("alt_text") or spec.get("title") or "同色阶梯流程推进图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')
    for i, st in enumerate(steps):
        x0 = i * (sw + gap)
        x1 = x0 + sw
        is_f = bool(st.get("focal", i == n - 1))
        pts_str = f"{x0:.1f},{top_y:.1f} {x1:.1f},{top_y + slope_dy:.1f} {x1:.1f},{bot_y:.1f} {x0:.1f},{bot_y:.1f}"
        if is_f:
            fill, stroke, sw_b = p.paper, p.accent, "2.0"
            num_c, title_c, body_c = p.accent, p.accent, p.ink
        else:
            a = alphas[min(i, len(alphas) - 1)]
            fill = _blend(p.primary, p.paper, a)
            stroke, sw_b = "none", "0"
            dark_bg = a >= 0.48
            num_c = _blend(p.paper, fill, 0.72) if dark_bg else p.muted
            title_c = p.paper if dark_bg else p.primary
            body_c = _blend(p.paper, fill, 0.90) if dark_bg else p.ink

        parts.append(f'  <polygon points="{pts_str}" fill="{fill}" stroke="{stroke}" stroke-width="{sw_b}"/>')
        idx_lbl = str(st.get("code") or st.get("period") or f"{i + 1:02d}")
        parts.append(f'  <text x="{x0 + 18:.1f}" y="{top_y + 44:.1f}" font-size="14" font-weight="700" fill="{num_c}" letter-spacing="1.2">{_esc(idx_lbl)}</text>')
        parts.append(f'  <line x1="{x0 + 18:.1f}" y1="{top_y + 58:.1f}" x2="{x0 + 48:.1f}" y2="{top_y + 58:.1f}" stroke="{p.accent if is_f else num_c}" stroke-width="1.6"/>')

        t_str = str(st.get("title") or st.get("label") or "")
        t_lines = _wrap_svg_lines(t_str, max_units=max(7.0, (sw - 34.0) / 17.5), max_lines=3)
        ty = top_y + 92.0
        for li, ln in enumerate(t_lines):
            parts.append(f'  <text x="{x0 + 18:.1f}" y="{ty + li * 25:.1f}" font-size="17" font-weight="700" fill="{title_c}">{_esc(ln)}</text>')

        d_str = str(st.get("detail") or st.get("text") or "")
        if d_str:
            dy = ty + len(t_lines) * 25 + 16.0
            max_fit_lines = max(6, int((bot_y - dy - 16.0) // 20.0))
            d_lines = _wrap_svg_lines(d_str, max_units=max(8.5, (sw - 36.0) / 13.4), max_lines=max_fit_lines)
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{x0 + 18:.1f}" y="{dy + li * 20:.1f}" font-size="13.0" fill="{body_c}">{_esc(ln)}</text>')

        if is_f:
            # Crisp editorial checkmark / accent bar at bottom of culmination step
            parts.append(f'  <rect x="{x0:.1f}" y="{bot_y - 6:.1f}" width="{sw:.1f}" height="6" fill="{p.accent}"/>')

    if spec.get("summary_arrow"):
        ay = bot_y + 44.0
        parts.append(f'  <text x="{vb_w / 2:.1f}" y="{ay - 12:.1f}" text-anchor="middle" font-size="13.5" font-weight="700" fill="{p.primary}" letter-spacing="0.8">{_esc(spec["summary_arrow"])}</text>')
        parts.append(f'  <line x1="0" y1="{ay + 6:.1f}" x2="{vb_w - 14:.1f}" y2="{ay + 6:.1f}" stroke="{p.accent}" stroke-width="2.4"/>')
        parts.append(f'  <polygon points="{vb_w:.1f},{ay + 6:.1f} {vb_w - 16:.1f},{ay - 1:.1f} {vb_w - 16:.1f},{ay + 13:.1f}" fill="{p.accent}"/>')

    parts.append("</g></svg>")
    return "\n".join(parts)


def svg_radar_multi_dim(spec: Dict[str, Any], vs: VisualSystem, w: int = 520, h: int = 400) -> str:
    """
    Clean Concentric Multi-Dimensional Radar SVG (strict Rule 04: Primary tonal ladder + 1 Focal Accent):
    - Concentric hairline webs + radial spokes + non-clipped polar axis labels
    - Flat translucent polygons (focal series in Accent, baseline peers in Primary tonal ladder) + inline legend
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    e_cols = p.get_entity_colors()
    axes_lbls = [str(a) for a in (spec.get("dimensions") or spec.get("axes") or spec.get("labels") or [])]
    series = list(spec.get("series") or [])
    n_ax = max(3, len(axes_lbls))
    max_v = float(spec.get("max_value") or max((float(v) for s in series for v in (s.get("values") or [1.0])), default=1.0))
    vb_w, vb_h = float(w), float(h)
    cx = vb_w * 0.50
    cy = vb_h * (0.45 if vb_h < 280 else 0.50)
    rad = min(vb_w * 0.30, vb_h * (0.29 if vb_h < 280 else 0.33))
    alt = _esc(spec.get("alt_text") or spec.get("title") or "多维雷达对比图")
    grid_c = _blend(p.hairline, p.paper, 0.72)

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')
    if spec.get("title"):
        parts.append(f'  <text x="0" y="18" font-size="14" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')

    angles = [(-math.pi / 2.0) + (2.0 * math.pi * i / n_ax) for i in range(n_ax)]
    # 4 concentric web rings
    for ring in (0.25, 0.50, 0.75, 1.00):
        pts = " ".join(f"{cx + rad * ring * math.cos(a):.1f},{cy + rad * ring * math.sin(a):.1f}" for a in angles)
        parts.append(f'  <polygon points="{pts}" fill="none" stroke="{grid_c}" stroke-width="1"/>')
    for i, a in enumerate(angles):
        ex, ey = cx + rad * math.cos(a), cy + rad * math.sin(a)
        parts.append(f'  <line x1="{cx:.1f}" y1="{cy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{grid_c}" stroke-width="1"/>')
        lx, ly = cx + (rad + 22.0) * math.cos(a), cy + (rad + 18.0) * math.sin(a)
        anc = "middle" if abs(math.cos(a)) < 0.2 else ("start" if math.cos(a) > 0 else "end")
        parts.append(f'  <text x="{lx:.1f}" y="{ly + 4:.1f}" text-anchor="{anc}" font-size="12.5" font-weight="600" fill="{p.ink}">{_esc(axes_lbls[i])}</text>')

    dash_styles = ("", "5 3", "", "2 3")
    for idx, s in enumerate(series):
        is_f = bool(s.get("focal", False))
        ent = s.get("entity")
        col = p.accent if is_f else (e_cols[int(ent) % len(e_cols)] if ent is not None else e_cols[idx % len(e_cols)])
        ds = "" if is_f else dash_styles[idx % len(dash_styles)]
        da = f' stroke-dasharray="{ds}"' if ds else ""
        vals = [float(v) for v in (s.get("values") or [])][:n_ax]
        pts = " ".join(
            f"{cx + rad * (min(max_v, max(0.0, vals[i])) / max_v) * math.cos(angles[i]):.1f},"
            f"{cy + rad * (min(max_v, max(0.0, vals[i])) / max_v) * math.sin(angles[i]):.1f}"
            for i in range(len(vals))
        )
        parts.append(f'  <polygon points="{pts}" fill="{col}" fill-opacity="{"0.22" if is_f else "0.10"}" stroke="{col}" stroke-width="{"2.4" if is_f else "1.6"}"{da}/>')

    # Clean bottom inline legend strip
    if series:
        tot_w = len(series) * 110.0
        lx0 = max(8.0, (vb_w - tot_w) / 2.0)
        ly0 = vb_h - 12.0
        for idx, s in enumerate(series):
            is_f = bool(s.get("focal", False))
            ent = s.get("entity")
            col = p.accent if is_f else (e_cols[int(ent) % len(e_cols)] if ent is not None else e_cols[idx % len(e_cols)])
            lx = lx0 + idx * 114.0
            parts.append(f'  <rect x="{lx:.1f}" y="{ly0 - 9:.1f}" width="14" height="8" fill="{col}" fill-opacity="{"0.85" if is_f else "0.55"}"/>')
            parts.append(f'  <text x="{lx + 20:.1f}" y="{ly0:.1f}" font-size="12" font-weight="{"700" if is_f else "400"}" fill="{col if is_f else p.ink}">{_esc(s.get("label", f"S{idx+1}"))}</text>')

    parts.append("</g></svg>")
    return "\n".join(parts)


# =============================================================================
# UNIFIED DISPATCHER (Inline SVG OR 300-DPI Matplotlib Base64 Fallback)
# =============================================================================

def render_chart_html_snippet(
    chart_spec: Dict[str, Any],
    vs: VisualSystem,
    width_px: int,
    height_px: int,
) -> str:
    """
    Return either a razor-sharp palette-locked inline `<svg>` (preferred for modern editorial
    infographics & illustrations) OR a 300-DPI Matplotlib base64 `<img>` fallback for complex
    econometric/think-cell/research-roadmap charts.
    """
    kind = str(chart_spec.get("type", ""))
    dispatch = {
        "editorial_cover_plate": svg_editorial_cover_plate,
        "sankey_flow": svg_sankey_flow,
        "thin_ring_donut": svg_thin_ring_donut,
        "regional_corridor_map": svg_regional_corridor_map,
        "tonal_chevron_flow": svg_tonal_chevron_flow,
        "radar_multi_dim": svg_radar_multi_dim,
        "bar_comparison": svg_bar_comparison,
        "area_line_combo": svg_area_line_combo,
        "hanging_baseline_bar": svg_hanging_baseline_bar,
        "node_link_metrics": svg_node_link_metrics,
        "treemap_drivers": svg_treemap_drivers,
        "stacked_winner_minibars": svg_stacked_winner_minibars,
        "line_series": svg_line_series,
        "bubble_matrix": svg_bubble_matrix,
    }
    if kind in dispatch:
        return dispatch[kind](chart_spec, vs, width_px, height_px)

    # Seamless 300-DPI Matplotlib fallback for econometric / think-cell / flowchart specs
    import chart_factory

    with tempfile.TemporaryDirectory() as td:
        out_png = Path(td) / "chart.png"
        chart_factory.render_chart_from_spec(
            chart_spec, vs, width_in=width_px / 96.0, height_in=height_px / 96.0, out_path=out_png
        )
        b64 = base64.b64encode(out_png.read_bytes()).decode("ascii")
        alt = _esc(chart_spec.get("alt_text") or chart_spec.get("title") or kind)
        return f'<img src="data:image/png;base64,{b64}" width="{width_px}" height="{height_px}" style="display:block;width:{width_px}px;height:{height_px}px;object-fit:contain;" alt="{alt}"/>'

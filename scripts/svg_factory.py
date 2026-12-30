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
  - tonal_chevron_flow     : Monochrome Primary tonal ramp chamfered process flow
  - radar_multi_dim        : Concentric multi-dimensional radar chart
  - editorial_parallel     : Parallel logic graphic (2-pole versus / 3-5 numeral columns / 4-6 matrix)
  - editorial_hub          : Hub-and-spoke diverge/converge logic graphic (2-6 branches)
  - editorial_process      : Architectural horizontal milestone track process (3-6 stages)
  - editorial_cycle        : Geometric concentric orbital loop with crisp outer callouts (3-5 nodes)
  - editorial_pyramid      : Stepped architectural trapezoid pyramid or inverted screening funnel (3-5 tiers)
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
    "tonal_chevron_flow",
    "radar_multi_dim",
    "editorial_parallel",
    "editorial_hub",
    "editorial_process",
    "editorial_cycle",
    "editorial_pyramid",
}


def _wrap_svg_lines(text: str, max_units: float, max_lines: int = 5) -> List[str]:
    """Wrap EN/ZH SVG callout/step text without orphan punctuation (。，、%) or broken numbers."""
    s = " ".join(str(text or "").split()).strip()
    if not s:
        return []
    no_start = set("。，、；：！？）》】」』%‰.,;:!?)")
    no_end = set("（(《【「『")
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
            tu = sum(0.54 if (c.isupper() or c.isdigit()) else 0.45 for c in tok)
            if cur and cur_u + tu > max_units:
                if cur[-1] in no_end:
                    brk = cur[-1]
                    lines.append(cur[:-1].strip())
                    cur, cur_u = brk + tok, 1.0 + tu
                else:
                    lines.append(cur.strip())
                    cur, cur_u = tok, tu
            else:
                cur += tok
                cur_u += tu
            i = j
            continue
        cu = 1.0 if (ord(ch) >= 0x3000) else (0.62 if not ch.isascii() else (0.28 if ch == " " else 0.46))
        if cur and cur_u + cu > max_units and ch not in no_start:
            if cur[-1] in no_end:
                brk = cur[-1]
                lines.append(cur[:-1].strip())
                cur, cur_u = brk + ch, 1.0 + cu
            else:
                lines.append(cur.strip())
                cur, cur_u = ch, cu
        else:
            cur += ch
            cur_u += cu
        i += 1
    if cur.strip():
        lines.append(cur.strip())
    # Smart magazine widow/orphan avoidance: if wrapping yields 2+ lines and the final line is
    # a lonely 1-2 CJK char widow (<= 2.2 units, e.g. '据' or '边界。'), rebalance the last break!
    if len(lines) >= 2 and max_units >= 6.0:
        def _u_len(st: str) -> float:
            return sum(1.0 if ord(c) >= 0x3000 else (0.62 if not c.isascii() else 0.54) for c in st)
        if _u_len(lines[-1]) <= 2.3 and _u_len(lines[-2]) >= 5.5 and len(lines) <= max_lines:
            combined = lines[-2] + ("" if (ord(lines[-2][-1]) >= 0x3000 or ord(lines[-1][0]) >= 0x3000) else " ") + lines[-1]
            # Re-wrap just the tail with ~72% target width so the break lands cleanly in the middle
            half_u = max(4.5, _u_len(combined) * 0.58)
            if half_u < max_units:
                re_tail: List[str] = []
                tc, tu_c = "", 0.0
                for ch in combined:
                    cu = 1.0 if ord(ch) >= 0x3000 else (0.62 if not ch.isascii() else 0.54)
                    if tc and tu_c + cu > half_u and ch not in no_start and (not ch.isascii() or ch == " "):
                        re_tail.append(tc.strip())
                        tc, tu_c = ("" if ch == " " else ch), (0.0 if ch == " " else cu)
                    else:
                        tc += ch
                        tu_c += cu
                if tc.strip():
                    re_tail.append(tc.strip())
                if len(re_tail) == 2 and all(_u_len(x) <= max_units + 0.4 for x in re_tail):
                    lines = lines[:-2] + re_tail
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
        # Vertical editorial bar chart with optional curved chart-to-callout arrow & focal Accent ring
        pl = 38.0
        pr = (vb_w * 0.61) if callout else (vb_w - 18.0)
        pt = 38.0 if spec.get("title") else 26.0
        pb = vb_h - 42.0
        pw, ph = max(140.0, pr - pl), max(80.0, pb - pt)
        if spec.get("title"):
            parts.append(f'  <text x="{pl:.1f}" y="20" font-size="16" font-weight="700" fill="{p.primary}">{_esc(spec["title"])}</text>')
        for frac in (0.5, 1.0):
            gy = pb - ph * frac
            parts.append(f'  <line x1="{pl:.1f}" y1="{gy:.1f}" x2="{pr:.1f}" y2="{gy:.1f}" stroke="{grid_c}" stroke-width="1"/>')
        parts.append(f'  <line x1="{pl:.1f}" y1="{pb:.1f}" x2="{pr:.1f}" y2="{pb:.1f}" stroke="{p.primary}" stroke-width="1.3"/>')

        slot_w = pw / n
        bw = min(62.0, slot_w * 0.56)
        muted_bar = _blend(p.primary, p.paper, 0.28)
        bar_tops: List[Tuple[float, float]] = []
        for i, (lbl, val) in enumerate(zip(labels, values)):
            is_f = (focal_idx is not None and i == int(focal_idx))
            xc = pl + (i + 0.5) * slot_w
            bh = max(8.0, (abs(val) / (max_v * 1.18)) * ph)
            yt = pb - bh
            bar_tops.append((xc, yt))
            col = p.accent if is_f else muted_bar
            v_txt = format_decimal(val, dec, signed=signed, suffix=sfx)
            parts.append(f'  <rect x="{xc - bw / 2:.1f}" y="{yt:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
            parts.append(f'  <text x="{xc:.1f}" y="{yt - 10:.1f}" text-anchor="middle" font-size="15.5" font-weight="{"700" if is_f else "600"}" fill="{p.accent if is_f else p.primary}">{_esc(v_txt)}</text>')
            if ring_idx is not None and i == ring_idx:
                rx = max(28.0, len(v_txt) * 5.8 + 10.0)
                parts.append(f'  <ellipse cx="{xc:.1f}" cy="{yt - 15.0:.1f}" rx="{rx:.1f}" ry="15.0" fill="none" stroke="{p.accent}" stroke-width="2.2"/>')
            parts.append(f'  <text x="{xc:.1f}" y="{pb + 24:.1f}" text-anchor="middle" font-size="14.5" font-weight="{"700" if is_f else "400"}" fill="{p.primary if is_f else p.ink}">{_esc(lbl)}</text>')

        # Curved Chart-to-Callout Connector Arrow (content-hugging height, magazine font scale)
        if callout and bar_tops:
            c_idx_raw = callout.get("index", callout.get("target_index", focal_idx if focal_idx is not None else 0))
            ci = int(c_idx_raw) % len(bar_tops)
            bx_t, by_t = bar_tops[ci]
            cb_x = pr + 36.0
            cb_w = max(160.0, vb_w - cb_x - 8.0)
            cb_y = pt + 18.0
            c_title = str(callout.get("title") or "")
            c_text = str(callout.get("text") or "")
            c_lines = _wrap_svg_lines(c_text, max_units=max(9.0, (cb_w - 30.0) / 14.5), max_lines=7)
            natural_h = (52.0 if c_title else 26.0) + len(c_lines) * 22.0 + 16.0
            cb_h = min(pb - cb_y - 10.0, max(92.0, natural_h))
            parts.append(f'  <rect x="{cb_x:.1f}" y="{cb_y:.1f}" width="{cb_w:.1f}" height="{cb_h:.1f}" fill="{_blend(p.accent, p.paper, 0.06)}" stroke="{p.accent}" stroke-width="1.4"/>')
            cy_txt = cb_y + 28.0
            if c_title:
                parts.append(f'  <text x="{cb_x + 15:.1f}" y="{cy_txt:.1f}" font-size="16" font-weight="700" fill="{p.accent}">{_esc(c_title)}</text>')
                cy_txt += 26.0
            for li, ln in enumerate(c_lines):
                parts.append(f'  <text x="{cb_x + 15:.1f}" y="{cy_txt + li * 22:.1f}" font-size="14" fill="{p.ink}">{_esc(ln)}</text>')
            sx, sy = bx_t + bw * 0.28, max(pt + 6.0, by_t - 30.0)
            ex, ey = cb_x - 6.0, cb_y + 30.0
            c1x, c1y = sx + (ex - sx) * 0.36, min(sy, ey) - 24.0
            c2x, c2y = ex - 24.0, ey - 10.0
            parts.append(f'  <path d="M {sx:.1f} {sy:.1f} C {c1x:.1f} {c1y:.1f}, {c2x:.1f} {c2y:.1f}, {ex:.1f} {ey:.1f}" fill="none" stroke="{p.accent}" stroke-width="2.1"/>')
            parts.append(f'  <polygon points="{cb_x - 1:.1f},{ey + 1:.1f} {ex - 8:.1f},{ey - 5:.1f} {ex - 7:.1f},{ey + 5:.1f}" fill="{p.accent}"/>')
        parts.append("</g></svg>")
        return "\n".join(parts)

    axis_x = max(124.0, min(176.0, vb_w * 0.24))
    bar_max_w = max(120.0, vb_w - axis_x - 106.0)
    top_pad = 16.0
    row_step = (vb_h - top_pad - 12.0) / n
    bar_h = min(30.0, row_step * 0.56)

    parts.append(f'  <line x1="{axis_x:.1f}" y1="10" x2="{axis_x:.1f}" y2="{vb_h - 10:.1f}" stroke="{p.primary}" stroke-width="1.3"/>')
    for frac in (0.5, 1.0):
        gx = axis_x + bar_max_w * frac
        parts.append(f'  <line x1="{gx:.1f}" y1="10" x2="{gx:.1f}" y2="{vb_h - 10:.1f}" stroke="{grid_c}" stroke-width="1"/>')

    shades = (p.primary, _blend(p.primary, p.paper, 0.68), _blend(p.primary, p.paper, 0.44), _blend(p.primary, p.paper, 0.25))
    lbl_fs = 15.5 if vb_h >= 220 else 14.2
    for i, (lbl, val) in enumerate(zip(labels, values)):
        is_f = (focal_idx is not None and i == int(focal_idx))
        yc = top_pad + (i + 0.5) * row_step
        bw = max(6.0, (abs(val) / max_v) * bar_max_w)
        col = p.accent if (is_f and spec.get("accent_focal_bar")) else shades[i % len(shades)]
        v_txt = format_decimal(val, dec, signed=signed, suffix=sfx)
        parts.append(f'  <text x="{axis_x - 12:.1f}" y="{yc + 5.5:.1f}" text-anchor="end" font-size="{lbl_fs}" font-weight="{"700" if is_f else "400"}" fill="{p.primary if is_f else p.ink}">{_esc(lbl)}</text>')
        parts.append(f'  <rect x="{axis_x + 1:.1f}" y="{yc - bar_h / 2:.1f}" width="{bw:.1f}" height="{bar_h:.1f}" fill="{col}"/>')
        vx = axis_x + bw + 10.0
        parts.append(f'  <text x="{vx:.1f}" y="{yc + 5.5:.1f}" font-size="{lbl_fs}" font-weight="{"700" if is_f else "600"}" fill="{p.accent if is_f else p.muted}">{_esc(v_txt)}</text>')
        if ring_idx is not None and i == ring_idx:
            rx = max(26.0, len(v_txt) * 5.6 + 8.0)
            parts.append(f'  <ellipse cx="{vx + rx - 8:.1f}" cy="{yc + 0.5:.1f}" rx="{rx:.1f}" ry="14.5" fill="none" stroke="{p.accent}" stroke-width="2.1"/>')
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
        parts.append(f'  <text x="{x0 + 20:.1f}" y="{top_y + 46:.1f}" font-size="15.5" font-weight="700" fill="{num_c}" letter-spacing="1.2">{_esc(idx_lbl)}</text>')
        parts.append(f'  <line x1="{x0 + 20:.1f}" y1="{top_y + 60:.1f}" x2="{x0 + 52:.1f}" y2="{top_y + 60:.1f}" stroke="{p.accent if is_f else num_c}" stroke-width="1.8"/>')

        t_str = str(st.get("title") or st.get("label") or "")
        t_fs = 20.0 if n <= 4 else 18.0
        t_lh = 28.0 if n <= 4 else 25.0
        t_lines = _wrap_svg_lines(t_str, max_units=max(6.5, (sw - 38.0) / (t_fs * 1.03)), max_lines=3)
        ty = top_y + 96.0
        for li, ln in enumerate(t_lines):
            parts.append(f'  <text x="{x0 + 20:.1f}" y="{ty + li * t_lh:.1f}" font-size="{t_fs}" font-weight="700" fill="{title_c}">{_esc(ln)}</text>')

        d_str = str(st.get("detail") or st.get("text") or "")
        if d_str:
            d_fs = 15.5 if n <= 4 else 14.0
            d_lh = 23.0 if n <= 4 else 21.0
            dy = ty + len(t_lines) * t_lh + 18.0
            max_fit_lines = max(5, int((bot_y - dy - 16.0) // d_lh))
            d_lines = _wrap_svg_lines(d_str, max_units=max(7.5, (sw - 40.0) / (d_fs * 1.04)), max_lines=max_fit_lines)
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{x0 + 20:.1f}" y="{dy + li * d_lh:.1f}" font-size="{d_fs}" fill="{body_c}">{_esc(ln)}</text>')

        if is_f:
            # Crisp editorial accent bar at bottom of culmination step
            parts.append(f'  <rect x="{x0:.1f}" y="{bot_y - 6:.1f}" width="{sw:.1f}" height="6" fill="{p.accent}"/>')

    if spec.get("summary_arrow"):
        ay = bot_y + 46.0
        parts.append(f'  <text x="{vb_w / 2:.1f}" y="{ay - 12:.1f}" text-anchor="middle" font-size="15.5" font-weight="700" fill="{p.primary}" letter-spacing="0.6">{_esc(spec["summary_arrow"])}</text>')
        parts.append(f'  <line x1="0" y1="{ay + 6:.1f}" x2="{vb_w - 14:.1f}" y2="{ay + 6:.1f}" stroke="{p.accent}" stroke-width="2.5"/>')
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
# 11. SIGNATURE EDITORIAL LOGIC-TO-GRAPHIC SYSTEM (v6.0.0 — 5 LOGIC FAMILIES)
#     Zero rounded slop, zero shadows, zero gradients, International Magazine
#     Typography Scale (18–26px graphic text, 52–68px display numerals).
# =============================================================================

def svg_editorial_parallel(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 496) -> str:
    """
    Parallel Editorial Logic Graphic (`editorial_parallel` — 并列逻辑):
      - variant='versus'  (default for 2 items): Two-pole editorial spread with central fulcrum diamond & bold contrast
      - variant='columns' (default for 3-5 items): Magazine columns anchored by monumental 52-64px Serif numerals
      - variant='matrix'  (default for 6 items, or explicit 4-6 items): Architectural 2x2 / 3x2 crosshair grid
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    serif = _font_serif_css(vs)
    items: List[Dict[str, Any]] = [it for it in (spec.get("items") or spec.get("columns") or []) if isinstance(it, dict)][:6]
    n = max(1, len(items))
    variant = str(spec.get("variant") or ("versus" if n <= 2 else ("columns" if n <= 5 else "matrix"))).lower()
    vb_w, vb_h = float(w), float(h)
    bot_cap = str(spec.get("bottom_caption") or spec.get("summary_note") or "").strip()
    stage_h = vb_h - (54.0 if bot_cap else 12.0)
    alt = _esc(spec.get("alt_text") or spec.get("title") or "编辑级并列逻辑图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    if variant == "versus" and n >= 2:
        # Direction B Two-Module Structural Comparison (ZERO VS diamond, ZERO pastel card wash, ZERO short dashes!)
        gap_mid = 36.0
        col_w = (vb_w - gap_mid) / 2.0
        y_top = 8.0
        y_bot = stage_h - 8.0
        hdr_h = 44.0

        for idx, it in enumerate(items[:2]):
            x0 = 0.0 if idx == 0 else (col_w + gap_mid)
            is_f = bool(it.get("focal", idx == 1))
            pad_x = 24.0
            bar_col = p.accent if is_f else p.primary
            parts.append(f'  <rect x="{x0:.1f}" y="{y_top:.1f}" width="{col_w:.1f}" height="{y_bot - y_top:.1f}" fill="{p.paper}" stroke="{bar_col}" stroke-width="1.4"/>')
            parts.append(f'  <rect x="{x0:.1f}" y="{y_top:.1f}" width="{col_w:.1f}" height="{hdr_h:.1f}" fill="{bar_col}"/>')

            tx = x0 + pad_x
            tw = col_w - pad_x * 2
            title_s = str(it.get("title") or "")
            tag_tok = str(it.get("stat") or it.get("kicker") or it.get("code") or f"{idx + 1:02d}")
            parts.append(f'  <text x="{tx:.1f}" y="{y_top + 29:.1f}" font-size="20" font-weight="700" fill="{p.paper}">{_esc(title_s)}</text>')
            parts.append(f'  <text x="{x0 + col_w - pad_x:.1f}" y="{y_top + 28:.1f}" text-anchor="end" font-size="16" font-weight="700" fill="{p.paper}">{_esc(tag_tok)}</text>')

            cur_y = y_top + hdr_h + 34.0
            bullets = list(it.get("bullets") or [])
            if bullets:
                for b in bullets[:4]:
                    b_lead = str(b.get("lead_in") or "").strip() if isinstance(b, dict) else ""
                    b_txt = str(b.get("text") or "").strip() if isinstance(b, dict) else str(b).strip()
                    lead_pref = (f"{b_lead}：" if any("\u4e00" <= ch <= "\u9fff" for ch in b_lead) else f"{b_lead}: ") if b_lead else ""
                    full_b = f"{lead_pref}{b_txt}" if lead_pref else b_txt
                    b_lines = _wrap_svg_lines(full_b, max_units=max(10.0, (tw - 22.0) / 18.6), max_lines=5)
                    if b_lines and cur_y < y_bot - 14.0:
                        parts.append(f'  <rect x="{tx:.1f}" y="{cur_y - 11:.1f}" width="6" height="6" fill="{bar_col}"/>')
                        for li, ln in enumerate(b_lines):
                            if cur_y + li * 27.0 > y_bot - 8.0:
                                break
                            if li == 0 and lead_pref and ln.startswith(lead_pref):
                                rest_ln = ln[len(lead_pref):]
                                parts.append(
                                    f'  <text x="{tx + 18:.1f}" y="{cur_y + li * 27.0:.1f}" font-size="18.5" fill="{p.ink}">'
                                    f'<tspan font-weight="700" fill="{p.primary}">{_esc(lead_pref)}</tspan>{_esc(rest_ln)}</text>'
                                )
                            else:
                                parts.append(f'  <text x="{tx + 18:.1f}" y="{cur_y + li * 27.0:.1f}" font-size="18.5" fill="{p.ink}">{_esc(ln)}</text>')
                        cur_y += len(b_lines) * 27.0 + 16.0
            elif it.get("detail") or it.get("text"):
                d_lines = _wrap_svg_lines(str(it.get("detail") or it.get("text") or ""), max_units=max(10.0, tw / 19.2), max_lines=8)
                for li, ln in enumerate(d_lines):
                    if cur_y + li * 30 < y_bot - 10.0:
                        parts.append(f'  <text x="{tx:.1f}" y="{cur_y + li * 30:.1f}" font-size="19" fill="{p.ink}">{_esc(ln)}</text>')

    elif variant == "matrix" or n >= 6:
        # Direction B Crisp Sharp-90 Architectural Module Grid (ZERO tinted cards!)
        cols = 3 if n > 4 else 2
        rows = math.ceil(n / cols)
        gap_x, gap_y = 24.0, 18.0
        cw = (vb_w - gap_x * (cols - 1)) / cols
        rh = (stage_h - 14.0 - gap_y * (rows - 1)) / rows
        y0_m = 8.0
        hdr_h = 38.0

        for idx, it in enumerate(items):
            r, c = divmod(idx, cols)
            x0, y0 = c * (cw + gap_x), y0_m + r * (rh + gap_y)
            is_f = bool(it.get("focal", False))
            bar_col = p.accent if is_f else p.primary
            parts.append(f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{rh:.1f}" fill="{p.paper}" stroke="{bar_col}" stroke-width="1.3"/>')
            parts.append(f'  <rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{hdr_h:.1f}" fill="{bar_col}"/>')
            pad_l, pad_r = 16.0, 16.0
            tw = cw - pad_l - pad_r
            num_tok = str(it.get("code") or f"{idx + 1:02d}")
            hdr_t = f"{num_tok}  {it.get('title', '')}".strip()
            parts.append(f'  <text x="{x0 + pad_l:.1f}" y="{y0 + 25:.1f}" font-size="18" font-weight="700" fill="{p.paper}">{_esc(hdr_t)}</text>')
            if it.get("stat"):
                parts.append(f'  <text x="{x0 + cw - pad_r:.1f}" y="{y0 + 25:.1f}" text-anchor="end" font-size="17" font-weight="700" fill="{p.paper}">{_esc(it["stat"])}</text>')
            dy = y0 + hdr_h + 28.0
            d_lines = _wrap_svg_lines(str(it.get("detail") or it.get("text") or ""), max_units=max(8.0, tw / 17.5), max_lines=max(2, int((y0 + rh - dy - 10.0) // 25.0)))
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{x0 + pad_l:.1f}" y="{dy + li * 25:.1f}" font-size="17.5" fill="{p.ink}">{_esc(ln)}</text>')

    else:
        # Direction B Horizontal Banded Research Modules (ZERO banned 01/02/03 3-column pastel cards!)
        gap = 16.0
        rh = (stage_h - 14.0 - gap * (n - 1)) / n
        tab_w = 270.0
        for idx, it in enumerate(items):
            y0 = 8.0 + idx * (rh + gap)
            is_f = bool(it.get("focal", False))
            bar_col = p.accent if is_f else p.primary
            parts.append(f'  <rect x="0" y="{y0:.1f}" width="{vb_w:.1f}" height="{rh:.1f}" fill="{p.paper}" stroke="{bar_col}" stroke-width="1.3"/>')
            parts.append(f'  <rect x="0" y="{y0:.1f}" width="{tab_w:.1f}" height="{rh:.1f}" fill="{bar_col}"/>')
            big_tok = str(it.get("stat") or it.get("code") or f"{idx + 1:02d}")
            parts.append(f'  <text x="20" y="{y0 + rh * 0.40:.1f}" font-family="{serif}" font-size="26" font-weight="700" fill="{p.paper}">{_esc(big_tok)}</text>')
            parts.append(f'  <text x="20" y="{y0 + rh * 0.72:.1f}" font-size="19.5" font-weight="700" fill="{p.paper}">{_esc(str(it.get("title") or ""))}</text>')
            d_str = str(it.get("detail") or it.get("text") or "")
            d_lines = _wrap_svg_lines(d_str, max_units=max(14.0, (vb_w - tab_w - 48.0) / 19.0), max_lines=3)
            sy = y0 + (rh - (len(d_lines) - 1) * 27.0) / 2.0 + 6.0
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{tab_w + 24:.1f}" y="{sy + li * 27:.1f}" font-size="19" fill="{p.ink}">{_esc(ln)}</text>')

    if bot_cap:
        parts.append(f'  <line x1="0" y1="{stage_h + 6:.1f}" x2="{vb_w:.1f}" y2="{stage_h + 6:.1f}" stroke="{p.primary}" stroke-width="1.4"/>')
        parts.append(f'  <text x="0" y="{stage_h + 34:.1f}" font-size="16.5" font-weight="700" fill="{p.primary}">{_esc(bot_cap)}</text>')

    parts.append("</g></svg>")
    return "\n".join(parts)


def svg_editorial_hub(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 496) -> str:
    """
    Hub-and-Spoke Editorial Logic Graphic (`editorial_hub` — 总分 / 分总逻辑, 2-6 branches):
      - direction='diverge'  (总→分): Solid Primary architectural monolith on left radiating orthogonal bus lines to right branches
      - direction='converge' (分→总): Left input branches converging via orthogonal bus arrows into Solid Primary synthesis monolith
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    serif = _font_serif_css(vs)
    direction = str(spec.get("direction") or "diverge").lower()
    hub = spec.get("hub") if isinstance(spec.get("hub"), dict) else {"title": str(spec.get("hub") or spec.get("title") or "")}
    branches: List[Dict[str, Any]] = [b for b in (spec.get("branches") or spec.get("items") or []) if isinstance(b, dict)][:6]
    n = max(1, len(branches))
    vb_w, vb_h = float(w), float(h)
    alt = _esc(spec.get("alt_text") or hub.get("title") or "编辑级总分结构图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    hub_w = 324.0
    bus_w = 96.0
    br_w = vb_w - hub_w - bus_w
    is_div = (direction != "converge")

    hub_x = 0.0 if is_div else (br_w + bus_w)
    br_x = (hub_w + bus_w) if is_div else 0.0
    bus_x0 = hub_w if is_div else br_w
    bus_mid = bus_x0 + bus_w * 0.48
    bus_x1 = (hub_w + bus_w - 8.0) if is_div else (br_w + bus_w)

    y_top, y_bot = 10.0, vb_h - 10.0
    row_h = (y_bot - y_top) / n
    row_centers = [y_top + (i + 0.5) * row_h for i in range(n)]

    # Architectural Solid Primary Monolith Hub (vertically centered across active span)
    hub_h = min(y_bot - y_top - 24.0, max(230.0, (y_bot - y_top) * 0.72))
    hub_y = (y_top + y_bot - hub_h) / 2.0
    parts.append(f'  <rect x="{hub_x:.1f}" y="{hub_y:.1f}" width="{hub_w:.1f}" height="{hub_h:.1f}" fill="{p.primary}"/>')
    accent_bar_x = hub_x if is_div else (hub_x + hub_w - 6.0)
    parts.append(f'  <rect x="{accent_bar_x:.1f}" y="{hub_y:.1f}" width="6" height="{hub_h:.1f}" fill="{p.accent}"/>')

    hx_t = hub_x + (30.0 if is_div else 24.0)
    htw = hub_w - 54.0
    hy_cur = hub_y + 42.0
    if hub.get("code") or hub.get("kicker"):
        parts.append(f'  <text x="{hx_t:.1f}" y="{hy_cur:.1f}" font-size="13.5" font-weight="700" fill="{_blend(p.paper, p.primary, 0.72)}" letter-spacing="1.6">{_esc(str(hub.get("code") or hub.get("kicker")).upper())}</text>')
        hy_cur += 34.0
    else:
        hy_cur += 14.0
    ht_lines = _wrap_svg_lines(str(hub.get("title") or ""), max_units=max(7.0, htw / 26.0), max_lines=3)
    for li, ln in enumerate(ht_lines):
        parts.append(f'  <text x="{hx_t:.1f}" y="{hy_cur + li * 34:.1f}" font-family="{serif}" font-size="25" font-weight="700" fill="{p.paper}">{_esc(ln)}</text>')
    hy_cur += len(ht_lines) * 34 + 14.0
    parts.append(f'  <line x1="{hx_t:.1f}" y1="{hy_cur:.1f}" x2="{hx_t + 54:.1f}" y2="{hy_cur:.1f}" stroke="{p.accent}" stroke-width="2.4"/>')
    hy_cur += 28.0
    if hub.get("detail") or hub.get("text"):
        hd_lines = _wrap_svg_lines(str(hub.get("detail") or hub.get("text") or ""), max_units=max(8.0, htw / 17.2), max_lines=7)
        for li, ln in enumerate(hd_lines):
            if hy_cur + li * 24.5 < hub_y + hub_h - 14.0:
                parts.append(f'  <text x="{hx_t:.1f}" y="{hy_cur + li * 24.5:.1f}" font-size="16.5" fill="{_blend(p.paper, p.primary, 0.88)}">{_esc(ln)}</text>')

    # Orthogonal Bus Lines
    hub_cy = hub_y + hub_h / 2.0
    if is_div:
        parts.append(f'  <line x1="{hub_w:.1f}" y1="{hub_cy:.1f}" x2="{bus_mid:.1f}" y2="{hub_cy:.1f}" stroke="{p.primary}" stroke-width="2.0"/>')
    else:
        parts.append(f'  <line x1="{bus_mid:.1f}" y1="{hub_cy:.1f}" x2="{hub_x - 8:.1f}" y2="{hub_cy:.1f}" stroke="{p.accent}" stroke-width="2.2"/>')
        parts.append(f'  <polygon points="{hub_x - 1:.1f},{hub_cy:.1f} {hub_x - 13:.1f},{hub_cy - 6:.1f} {hub_x - 13:.1f},{hub_cy + 6:.1f}" fill="{p.accent}"/>')

    if len(row_centers) > 1:
        parts.append(f'  <line x1="{bus_mid:.1f}" y1="{row_centers[0]:.1f}" x2="{bus_mid:.1f}" y2="{row_centers[-1]:.1f}" stroke="{p.primary}" stroke-width="1.6"/>')

    # Branches (spacious editorial horizontal bands)
    t_fs = 21.0 if n <= 4 else (19.0 if n == 5 else 17.5)
    d_fs = 16.8 if n <= 4 else (15.5 if n == 5 else 14.5)
    d_lh = d_fs * 1.44

    for i, br in enumerate(branches):
        ry0 = y_top + i * row_h
        rcy = row_centers[i]
        is_f = bool(br.get("focal", False))
        col_b = p.accent if is_f else p.primary

        # Feeder arm + crisp geometric junction marker
        if is_div:
            parts.append(f'  <line x1="{bus_mid:.1f}" y1="{rcy:.1f}" x2="{br_x - 10:.1f}" y2="{rcy:.1f}" stroke="{col_b}" stroke-width="{2.0 if is_f else 1.5}"/>')
            parts.append(f'  <rect x="{br_x - 14:.1f}" y="{rcy - 4:.1f}" width="8" height="8" fill="{col_b}"/>')
        else:
            parts.append(f'  <line x1="{br_w + 6:.1f}" y1="{rcy:.1f}" x2="{bus_mid:.1f}" y2="{rcy:.1f}" stroke="{col_b}" stroke-width="{2.0 if is_f else 1.5}"/>')
            parts.append(f'  <rect x="{br_w + 2:.1f}" y="{rcy - 4:.1f}" width="8" height="8" fill="{col_b}"/>')

        if is_f:
            parts.append(f'  <rect x="{br_x:.1f}" y="{ry0 + 5:.1f}" width="{br_w:.1f}" height="{row_h - 10:.1f}" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.4"/>')
        else:
            parts.append(f'  <rect x="{br_x:.1f}" y="{ry0 + 5:.1f}" width="{br_w:.1f}" height="{row_h - 10:.1f}" fill="{p.paper}" stroke="{p.primary}" stroke-width="1.1"/>')

        pad_l = 22.0 if is_f else 12.0
        num_w = 50.0
        code_tok = str(br.get("code") or f"{i + 1:02d}")
        parts.append(f'  <text x="{br_x + pad_l:.1f}" y="{rcy + 7:.1f}" font-family="{serif}" font-size="{28 if n <= 4 else 24}" font-weight="700" fill="{col_b}">{_esc(code_tok)}</text>')

        tx = br_x + pad_l + num_w
        metric_txt = str(br.get("metric") or br.get("stat") or "").strip()
        metric_reserve = (len(metric_txt) * 14.0 + 26.0) if metric_txt else 16.0
        tw = br_w - (pad_l + num_w + 18.0)

        t_str = str(br.get("title") or "")
        d_str = str(br.get("detail") or br.get("text") or "")
        d_lines = _wrap_svg_lines(d_str, max_units=max(10.0, tw / (d_fs * 1.03)), max_lines=2 if n >= 5 else 3) if d_str else []
        block_h = t_fs + (10.0 + len(d_lines) * d_lh if d_lines else 0.0)
        start_y = rcy - block_h / 2.0 + t_fs * 0.82

        parts.append(f'  <text x="{tx:.1f}" y="{start_y:.1f}" font-size="{t_fs}" font-weight="700" fill="{p.primary}">{_esc(t_str)}</text>')
        if metric_txt:
            parts.append(f'  <text x="{br_x + br_w - 16:.1f}" y="{start_y:.1f}" text-anchor="end" font-size="{t_fs - 1}" font-weight="700" fill="{p.accent}">{_esc(metric_txt)}</text>')
        for li, ln in enumerate(d_lines):
            parts.append(f'  <text x="{tx:.1f}" y="{start_y + 26.0 + li * d_lh:.1f}" font-size="{d_fs}" fill="{p.ink}">{_esc(ln)}</text>')

    parts.append("</g></svg>")
    return "\n".join(parts)


def svg_editorial_process(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 496) -> str:
    """
    Horizontal Architectural Station Process Track (`editorial_process` — 流程逻辑, 3-6 steps):
    - Clean open magazine track (zero heavy blocks!) with solid square numbered stations,
      directional track arrowheads, phase kickers above, and crisp large-type editorial columns below.
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    serif = _font_serif_css(vs)
    steps: List[Dict[str, Any]] = [s for s in (spec.get("steps") or spec.get("milestones") or []) if isinstance(s, dict)][:6]
    n = max(1, len(steps))
    vb_w, vb_h = float(w), float(h)
    summary_arrow = str(spec.get("summary_arrow") or "").strip()
    bot_y = vb_h - (68.0 if summary_arrow else 16.0)
    alt = _esc(spec.get("alt_text") or spec.get("title") or "编辑级流程演进图")

    gap = 24.0 if n <= 4 else 16.0
    cw = (vb_w - gap * (n - 1)) / n
    track_y = 92.0
    node_sz = 46.0 if n <= 4 else 40.0

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    # Continuous architectural track connecting station centers
    x_first = node_sz / 2.0
    x_last = (n - 1) * (cw + gap) + node_sz / 2.0
    if n > 1:
        parts.append(f'  <line x1="{x_first:.1f}" y1="{track_y:.1f}" x2="{x_last:.1f}" y2="{track_y:.1f}" stroke="{p.hairline}" stroke-width="2.2"/>')

    t_fs = 21.5 if n <= 4 else (19.0 if n == 5 else 17.5)
    t_lh = t_fs * 1.32
    d_fs = 17.0 if n <= 4 else (15.5 if n == 5 else 14.5)
    d_lh = d_fs * 1.48

    for i, st in enumerate(steps):
        x0 = i * (cw + gap)
        is_f = bool(st.get("focal", i == n - 1))
        col_s = p.accent if is_f else p.primary

        # Segment highlight & directional inline chevron between stations
        if i < n - 1:
            nx0 = (i + 1) * (cw + gap)
            ax_mid = (x0 + node_sz + nx0) / 2.0
            parts.append(f'  <polygon points="{ax_mid + 7:.1f},{track_y:.1f} {ax_mid - 5:.1f},{track_y - 6:.1f} {ax_mid - 5:.1f},{track_y + 6:.1f}" fill="{p.accent if is_f else p.primary}"/>')

        # Phase kicker above track
        phase = str(st.get("phase") or st.get("period") or "")
        if phase:
            parts.append(f'  <text x="{x0:.1f}" y="{track_y - node_sz / 2 - 18:.1f}" font-size="14.5" font-weight="700" fill="{col_s}" letter-spacing="0.8">{_esc(phase)}</text>')

        # Crisp square architectural station node
        ny0 = track_y - node_sz / 2.0
        parts.append(f'  <rect x="{x0:.1f}" y="{ny0:.1f}" width="{node_sz:.1f}" height="{node_sz:.1f}" fill="{col_s}"/>')
        code = str(st.get("code") or f"{i + 1:02d}")
        parts.append(f'  <text x="{x0 + node_sz / 2:.1f}" y="{track_y + 6.5:.1f}" text-anchor="middle" font-family="{serif}" font-size="{20 if n <= 4 else 18}" font-weight="700" fill="{p.paper}">{_esc(code)}</text>')

        # Vertical drop hairline + clean focal tint panel below track
        col_top = track_y + node_sz / 2.0 + 22.0
        parts.append(f'  <line x1="{x0 + 2:.1f}" y1="{track_y + node_sz / 2:.1f}" x2="{x0 + 2:.1f}" y2="{col_top - 4:.1f}" stroke="{col_s}" stroke-width="1.6"/>')
        if is_f:
            parts.append(f'  <rect x="{x0:.1f}" y="{col_top:.1f}" width="{cw:.1f}" height="{bot_y - col_top:.1f}" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.4"/>')
        else:
            parts.append(f'  <rect x="{x0:.1f}" y="{col_top:.1f}" width="{cw:.1f}" height="{bot_y - col_top:.1f}" fill="{p.paper}" stroke="{p.primary}" stroke-width="1.1"/>')

        px = x0 + (16.0 if is_f else 2.0)
        tw = cw - (32.0 if is_f else 8.0)
        # Lock ALL sibling station column titles on the EXACT same horizontal Y baseline (zero focal drop-down!)
        cur_y = col_top + 30.0
        t_lines = _wrap_svg_lines(str(st.get("title") or st.get("label") or ""), max_units=max(6.0, tw / (t_fs * 1.04)), max_lines=3)
        for li, ln in enumerate(t_lines):
            parts.append(f'  <text x="{px:.1f}" y="{cur_y + li * t_lh:.1f}" font-size="{t_fs}" font-weight="700" fill="{p.primary}">{_esc(ln)}</text>')
        cur_y += len(t_lines) * t_lh + 14.0
        d_str = str(st.get("detail") or st.get("text") or "")
        if d_str:
            max_dl = max(3, int((bot_y - cur_y - 12.0) // d_lh))
            d_lines = _wrap_svg_lines(d_str, max_units=max(7.0, tw / (d_fs * 1.04)), max_lines=max_dl)
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{px:.1f}" y="{cur_y + li * d_lh:.1f}" font-size="{d_fs}" fill="{p.ink}">{_esc(ln)}</text>')

    if summary_arrow:
        ay = bot_y + 42.0
        parts.append(f'  <text x="{vb_w / 2:.1f}" y="{ay - 12:.1f}" text-anchor="middle" font-size="16" font-weight="700" fill="{p.primary}">{_esc(summary_arrow)}</text>')
        parts.append(f'  <line x1="0" y1="{ay + 6:.1f}" x2="{vb_w - 14:.1f}" y2="{ay + 6:.1f}" stroke="{p.accent}" stroke-width="2.5"/>')
        parts.append(f'  <polygon points="{vb_w:.1f},{ay + 6:.1f} {vb_w - 16:.1f},{ay - 1:.1f} {vb_w - 16:.1f},{ay + 13:.1f}" fill="{p.accent}"/>')

    parts.append("</g></svg>")
    return "\n".join(parts)


def svg_editorial_cycle(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 496) -> str:
    """
    Concentric Architectural Orbital Loop (`editorial_cycle` — 循环闭环逻辑, 3-5 nodes):
    - N=4: Iconic bilateral magazine symmetry (center ring + 2 spacious left callouts + 2 right callouts).
    - N=3: Balanced 3-pole editorial triangle orbit (left + right + wide bottom anchor).
    - N=5: Left precision orbital ring + 5 crisp right-side aligned ledger rows (zero text collision!).
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    serif = _font_serif_css(vs)
    core = spec.get("core") if isinstance(spec.get("core"), dict) else {"title": str(spec.get("core") or spec.get("title") or "")}
    nodes: List[Dict[str, Any]] = [nd for nd in (spec.get("nodes") or spec.get("steps") or []) if isinstance(nd, dict)][:5]
    n = max(3, len(nodes))
    vb_w, vb_h = float(w), float(h)
    alt = _esc(spec.get("alt_text") or core.get("title") or "编辑级循环闭环图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    if n == 5:
        cx, cy, rad = 248.0, vb_h * 0.50, min(168.0, vb_h * 0.36)
        angles_deg = [-90.0 + i * 72.0 for i in range(5)]
    elif n == 3:
        cx, cy, rad = vb_w * 0.50, vb_h * 0.42, min(132.0, vb_h * 0.28)
        angles_deg = [-148.0, -32.0, 90.0]
    else:  # N == 4 iconic bilateral magazine orbit
        cx, cy, rad = vb_w * 0.50, vb_h * 0.50, min(156.0, vb_h * 0.33)
        angles_deg = [-138.0, -42.0, 42.0, 138.0]  # NW, NE, SE, SW clockwise

    angles = [math.radians(a) for a in angles_deg]
    core_r = rad * 0.62

    # Central architectural core disk
    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{core_r:.1f}" fill="{p.table_tint}" stroke="{p.primary}" stroke-width="1.5"/>')
    parts.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{core_r - 7:.1f}" fill="none" stroke="{_blend(p.hairline, p.paper, 0.85)}" stroke-width="1"/>')
    c_lbl = str(core.get("label") or core.get("kicker") or "").strip()
    c_title = str(core.get("title") or "").strip()
    c_sub = str(core.get("sub") or core.get("detail") or "").strip()
    ct_lines = _wrap_svg_lines(c_title, max_units=max(6.0, (core_r * 1.62) / 19.5), max_lines=3)
    ct_y0 = cy - (len(ct_lines) - 1) * 11.5 + (6.0 if c_lbl else 4.0) - (8.0 if c_sub else 0.0)
    if c_lbl:
        parts.append(f'  <text x="{cx:.1f}" y="{ct_y0 - 26:.1f}" text-anchor="middle" font-size="13" font-weight="700" fill="{p.accent}" letter-spacing="1.2">{_esc(c_lbl)}</text>')
    for li, ln in enumerate(ct_lines):
        parts.append(f'  <text x="{cx:.1f}" y="{ct_y0 + li * 24:.1f}" text-anchor="middle" font-family="{serif}" font-size="19.5" font-weight="700" fill="{p.primary}">{_esc(ln)}</text>')
    if c_sub:
        parts.append(f'  <text x="{cx:.1f}" y="{ct_y0 + len(ct_lines) * 24 + 4:.1f}" text-anchor="middle" font-size="13.5" fill="{p.muted}">{_esc(c_sub)}</text>')

    # Segmented clockwise orbital arcs with exact midpoint directional arrowheads
    pad_ang = math.radians(17.5 if n <= 4 else 15.0)
    for i in range(n):
        a1 = angles[i] + pad_ang
        a2 = angles[(i + 1) % n] - pad_ang
        if a2 <= a1:
            a2 += 2.0 * math.pi
        x1, y1 = cx + rad * math.cos(a1), cy + rad * math.sin(a1)
        x2, y2 = cx + rad * math.cos(a2), cy + rad * math.sin(a2)
        large = 1 if (a2 - a1) > math.pi else 0
        next_f = bool(nodes[(i + 1) % len(nodes)].get("focal", False))
        arc_c = p.accent if next_f else p.primary
        parts.append(f'  <path d="M {x1:.1f} {y1:.1f} A {rad:.1f} {rad:.1f} 0 {large} 1 {x2:.1f} {y2:.1f}" fill="none" stroke="{arc_c}" stroke-width="{2.6 if next_f else 2.0}"/>')
        # Tangent arrowhead at arc end (pointing clockwise)
        tx_u, ty_u = -math.sin(a2), math.cos(a2)
        nx_u, ny_u = math.cos(a2), math.sin(a2)
        tip_x, tip_y = x2 + tx_u * 4.0, y2 + ty_u * 4.0
        b1x, b1y = x2 - tx_u * 9.0 + nx_u * 5.5, y2 - ty_u * 9.0 + ny_u * 5.5
        b2x, b2y = x2 - tx_u * 9.0 - nx_u * 5.5, y2 - ty_u * 9.0 - ny_u * 5.5
        parts.append(f'  <polygon points="{tip_x:.1f},{tip_y:.1f} {b1x:.1f},{b1y:.1f} {b2x:.1f},{b2y:.1f}" fill="{arc_c}"/>')

    # Station circles on orbit
    node_r = 25.0 if n <= 4 else 22.0
    node_pts: List[Tuple[float, float]] = []
    for i, nd in enumerate(nodes[:n]):
        a = angles[i]
        nx, ny = cx + rad * math.cos(a), cy + rad * math.sin(a)
        node_pts.append((nx, ny))
        is_f = bool(nd.get("focal", False))
        col_n = p.accent if is_f else p.primary
        parts.append(f'  <circle cx="{nx:.1f}" cy="{ny:.1f}" r="{node_r:.1f}" fill="{col_n}"/>')
        code = str(nd.get("code") or f"{i + 1:02d}")
        parts.append(f'  <text x="{nx:.1f}" y="{ny + 6.5:.1f}" text-anchor="middle" font-family="{serif}" font-size="{19 if n <= 4 else 17}" font-weight="700" fill="{p.paper}">{_esc(code)}</text>')

    # Outer Callout Blocks (zero collision, large 20.5px / 16.8px magazine typography!)
    if n == 5:
        rx0 = 492.0
        rw = vb_w - rx0
        rh = (vb_h - 16.0) / 5.0
        for i, nd in enumerate(nodes[:5]):
            ry = 8.0 + i * rh
            is_f = bool(nd.get("focal", False))
            col_n = p.accent if is_f else p.primary
            if is_f:
                parts.append(f'  <rect x="{rx0:.1f}" y="{ry + 3:.1f}" width="{rw:.1f}" height="{rh - 6:.1f}" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.4"/>')
            elif i > 0:
                parts.append(f'  <line x1="{rx0:.1f}" y1="{ry:.1f}" x2="{vb_w:.1f}" y2="{ry:.1f}" stroke="{_blend(p.hairline, p.paper, 0.85)}" stroke-width="1"/>')
            code = str(nd.get("code") or f"{i + 1:02d}")
            parts.append(f'  <text x="{rx0 + 18:.1f}" y="{ry + 32:.1f}" font-family="{serif}" font-size="22" font-weight="700" fill="{col_n}">{_esc(code)}</text>')
            parts.append(f'  <text x="{rx0 + 62:.1f}" y="{ry + 31:.1f}" font-size="19.5" font-weight="700" fill="{p.primary}">{_esc(str(nd.get("title") or ""))}</text>')
            d_lines = _wrap_svg_lines(str(nd.get("detail") or nd.get("text") or ""), max_units=max(10.0, (rw - 76.0) / 16.2), max_lines=2)
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{rx0 + 62:.1f}" y="{ry + 57 + li * 22:.1f}" font-size="15.8" fill="{p.ink}">{_esc(ln)}</text>')
    else:
        for i, nd in enumerate(nodes[:n]):
            nx, ny = node_pts[i]
            is_f = bool(nd.get("focal", False))
            col_n = p.accent if is_f else p.primary
            t_str = str(nd.get("title") or "")
            d_str = str(nd.get("detail") or nd.get("text") or "")

            if n == 3 and i == 2:
                # Bottom wide centered anchor block below South node
                bx, by, bw_c = cx - 280.0, cy + rad + node_r + 22.0, 560.0
                parts.append(f'  <line x1="{nx:.1f}" y1="{ny + node_r:.1f}" x2="{nx:.1f}" y2="{by - 6:.1f}" stroke="{col_n}" stroke-width="1.5"/>')
                if is_f:
                    parts.append(f'  <rect x="{bx:.1f}" y="{by - 4:.1f}" width="{bw_c:.1f}" height="{vb_h - by - 2:.1f}" fill="{_blend(p.accent, p.paper, 0.065)}"/>')
                parts.append(f'  <text x="{cx:.1f}" y="{by + 20:.1f}" text-anchor="middle" font-size="21" font-weight="700" fill="{col_n if is_f else p.primary}">{_esc(t_str)}</text>')
                d_lines = _wrap_svg_lines(d_str, max_units=max(12.0, bw_c / 17.0), max_lines=2)
                for li, ln in enumerate(d_lines):
                    parts.append(f'  <text x="{cx:.1f}" y="{by + 48 + li * 24:.1f}" text-anchor="middle" font-size="16.8" fill="{p.ink}">{_esc(ln)}</text>')
                continue

            is_right = (nx >= cx)
            if is_right:
                bx, bw_c = cx + rad + 56.0, vb_w - (cx + rad + 56.0) - 4.0
                lx_start, lx_end = nx + node_r + 2.0, bx - 10.0
                parts.append(f'  <line x1="{lx_start:.1f}" y1="{ny:.1f}" x2="{lx_end:.1f}" y2="{ny:.1f}" stroke="{col_n}" stroke-width="1.5"/>')
                parts.append(f'  <rect x="{lx_end - 3:.1f}" y="{ny - 3:.1f}" width="6" height="6" fill="{col_n}"/>')
                pad_in = 14.0 if is_f else 4.0
            else:
                bx, bw_c = 4.0, (cx - rad - 56.0) - 4.0
                lx_start, lx_end = nx - node_r - 2.0, bx + bw_c + 10.0
                parts.append(f'  <line x1="{lx_start:.1f}" y1="{ny:.1f}" x2="{lx_end:.1f}" y2="{ny:.1f}" stroke="{col_n}" stroke-width="1.5"/>')
                parts.append(f'  <rect x="{lx_end - 3:.1f}" y="{ny - 3:.1f}" width="6" height="6" fill="{col_n}"/>')
                pad_in = 14.0 if is_f else 4.0

            t_lines = _wrap_svg_lines(t_str, max_units=max(7.0, (bw_c - pad_in * 2) / 21.5), max_lines=2)
            d_lines = _wrap_svg_lines(d_str, max_units=max(8.0, (bw_c - pad_in * 2) / 17.2), max_lines=4)
            blk_h = len(t_lines) * 28.0 + 10.0 + len(d_lines) * 24.5 + (24.0 if is_f else 0.0)
            by = max(12.0, min(vb_h - blk_h - 10.0, ny - blk_h * 0.45))

            if is_f:
                parts.append(f'  <rect x="{bx:.1f}" y="{by:.1f}" width="{bw_c:.1f}" height="{blk_h:.1f}" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.4"/>')

            tx = bx + pad_in
            ty = by + (30.0 if is_f else 22.0)
            for li, ln in enumerate(t_lines):
                parts.append(f'  <text x="{tx:.1f}" y="{ty + li * 28:.1f}" font-size="20.5" font-weight="700" fill="{col_n if is_f else p.primary}">{_esc(ln)}</text>')
            dy = ty + len(t_lines) * 28 + 8.0
            for li, ln in enumerate(d_lines):
                parts.append(f'  <text x="{tx:.1f}" y="{dy + li * 24.5:.1f}" font-size="16.8" fill="{p.ink}">{_esc(ln)}</text>')

    parts.append("</g></svg>")
    return "\n".join(parts)


def svg_editorial_pyramid(spec: Dict[str, Any], vs: VisualSystem, w: int = 1152, h: int = 496) -> str:
    """
    Stepped Architectural Trapezoid Pyramid / Screening Funnel (`editorial_pyramid` — 金字塔 / 漏斗逻辑, 3-5 tiers):
      - direction='up'   (classic pyramid: narrow Accent apex top -> broad Primary base bottom)
      - direction='down' (screening funnel: broad light-Primary top -> narrow Solid Accent final core bottom)
      - Exact horizontal leader hairlines from each tier's sloped right edge to spacious right-hand explanations.
    """
    p = vs.palette
    sans = _font_sans_css(vs)
    serif = _font_serif_css(vs)
    direction = str(spec.get("direction") or "up").lower()
    layers: List[Dict[str, Any]] = [ly for ly in (spec.get("layers") or spec.get("tiers") or spec.get("steps") or []) if isinstance(ly, dict)][:5]
    n = max(2, len(layers))
    vb_w, vb_h = float(w), float(h)
    alt = _esc(spec.get("alt_text") or spec.get("title") or "编辑级金字塔层级图")

    parts = [f'<svg viewBox="0 0 {int(vb_w)} {int(vb_h)}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>']
    parts.append(f'<g font-family="{sans}">')

    pyr_cx = 236.0
    max_half_w = 224.0
    min_half_w = 68.0
    y_top, y_bot = 14.0, vb_h - 14.0
    kerf = 7.0
    tier_h = (y_bot - y_top - kerf * (n - 1)) / n
    right_x = 532.0
    right_w = vb_w - right_x

    is_down = (direction == "down")
    default_focal_idx = (n - 1) if is_down else 0
    has_explicit_focal = any(bool(ly.get("focal")) for ly in layers)
    # Tonal ladder ramping smoothly from light to deep Primary
    alphas_up = (0.95, 0.78, 0.56, 0.36, 0.22)
    alphas_dn = (0.22, 0.42, 0.64, 0.84, 0.96)

    t_fs = 21.0 if n <= 4 else 19.0
    d_fs = 16.8 if n <= 4 else 15.2
    d_lh = d_fs * 1.44

    for i, ly in enumerate(layers):
        yt = y_top + i * (tier_h + kerf)
        yb = yt + tier_h
        ym = (yt + yb) / 2.0
        f0 = i / n
        f1 = (i + 1) / n
        if is_down:
            hw_top = max_half_w - f0 * (max_half_w - min_half_w)
            hw_bot = max_half_w - f1 * (max_half_w - min_half_w)
        else:
            hw_top = min_half_w + f0 * (max_half_w - min_half_w)
            hw_bot = min_half_w + f1 * (max_half_w - min_half_w)
        hw_mid = (hw_top + hw_bot) / 2.0

        is_f = bool(ly.get("focal")) if has_explicit_focal else (i == default_focal_idx)
        if is_f:
            fill = p.accent
            in_txt_c = p.paper
            col_r = p.accent
        else:
            a = (alphas_dn if is_down else alphas_up)[min(i, 4)]
            fill = _blend(p.primary, p.paper, a)
            in_txt_c = p.paper if a >= 0.48 else p.primary
            col_r = p.primary

        pts = f"{pyr_cx - hw_top:.1f},{yt:.1f} {pyr_cx + hw_top:.1f},{yt:.1f} {pyr_cx + hw_bot:.1f},{yb:.1f} {pyr_cx - hw_bot:.1f},{yb:.1f}"
        parts.append(f'  <polygon points="{pts}" fill="{fill}"/>')

        # Centered label inside trapezoid (metric or short tier name)
        in_lbl = str(ly.get("label") or ly.get("stat") or ly.get("code") or f"L{i + 1}")
        in_sub = str(ly.get("inner_sub") or "").strip()
        if in_sub and tier_h >= 72.0:
            parts.append(f'  <text x="{pyr_cx:.1f}" y="{ym - 4:.1f}" text-anchor="middle" font-family="{serif}" font-size="{22 if n <= 4 else 19}" font-weight="700" fill="{in_txt_c}">{_esc(in_lbl)}</text>')
            parts.append(f'  <text x="{pyr_cx:.1f}" y="{ym + 19:.1f}" text-anchor="middle" font-size="13.5" fill="{in_txt_c}" opacity="0.9">{_esc(in_sub)}</text>')
        else:
            parts.append(f'  <text x="{pyr_cx:.1f}" y="{ym + 7:.1f}" text-anchor="middle" font-family="{serif}" font-size="{22 if n <= 4 else 19}" font-weight="700" fill="{in_txt_c}">{_esc(in_lbl)}</text>')

        # Exact horizontal leader hairline from sloped right midpoint to right-hand explanation block
        lx0 = pyr_cx + hw_mid + 6.0
        lx1 = right_x - 14.0
        parts.append(f'  <line x1="{lx0:.1f}" y1="{ym:.1f}" x2="{lx1:.1f}" y2="{ym:.1f}" stroke="{col_r}" stroke-width="{2.0 if is_f else 1.3}"/>')
        parts.append(f'  <rect x="{lx1 - 3:.1f}" y="{ym - 3:.1f}" width="6" height="6" fill="{col_r}"/>')

        # Right-hand explanation band
        if is_f:
            parts.append(f'  <rect x="{right_x:.1f}" y="{yt:.1f}" width="{right_w:.1f}" height="{tier_h:.1f}" fill="{p.paper}" stroke="{p.accent}" stroke-width="1.4"/>')
        elif i > 0:
            parts.append(f'  <line x1="{right_x:.1f}" y1="{yt - kerf / 2:.1f}" x2="{vb_w:.1f}" y2="{yt - kerf / 2:.1f}" stroke="{_blend(p.hairline, p.paper, 0.85)}" stroke-width="1"/>')

        pad_l = 20.0 if is_f else 8.0
        code_tok = str(ly.get("code") or f"{i + 1:02d}")
        parts.append(f'  <text x="{right_x + pad_l:.1f}" y="{ym + 7:.1f}" font-family="{serif}" font-size="{26 if n <= 4 else 22}" font-weight="700" fill="{col_r}">{_esc(code_tok)}</text>')

        tx = right_x + pad_l + 48.0
        tw = right_w - (pad_l + 60.0)
        t_str = str(ly.get("title") or "")
        d_str = str(ly.get("detail") or ly.get("text") or "")
        d_lines = _wrap_svg_lines(d_str, max_units=max(10.0, tw / (d_fs * 1.03)), max_lines=2 if n >= 5 else 3) if d_str else []
        block_h = t_fs + (10.0 + len(d_lines) * d_lh if d_lines else 0.0)
        sy = ym - block_h / 2.0 + t_fs * 0.82
        parts.append(f'  <text x="{tx:.1f}" y="{sy:.1f}" font-size="{t_fs}" font-weight="700" fill="{col_r if is_f else p.primary}">{_esc(t_str)}</text>')
        for li, ln in enumerate(d_lines):
            parts.append(f'  <text x="{tx:.1f}" y="{sy + 26.0 + li * d_lh:.1f}" font-size="{d_fs}" fill="{p.ink}">{_esc(ln)}</text>')

    parts.append("</g></svg>")
    return "\n".join(parts)


# =============================================================================
# 12. BUILT-IN EDITORIAL TECHNICAL & CONCEPTUAL ILLUSTRATIONS (v8.1.0)
#     100% local, palette-locked, flat architectural pen-and-ink SVG art
#     (zero 3D gloss, zero gradients, zero shadows, zero external API needed).
# =============================================================================

EDITORIAL_SCHEMATIC_KINDS = {
    "cover_lookup_recompute",
    "registry_lookup",
    "physical_recompute",
    "corpus_docs",
    "ml_tree_embed",
    "llm_schema_gate",
    "taxonomy_split",
    "equilibrium_scale",
    "law_monitoring",
    "cert_audit_seal",
    "causal_shock",
    "network_nodes",
}


def svg_editorial_schematic(kind: str, vs: VisualSystem, w: int = 240, h: int = 120, alt_text: str = "") -> str:
    """
    Render a crisp, palette-locked flat architectural pen-and-ink editorial illustration
    (Monocle / Nature Reviews / Economist technical drafting aesthetic) on pure paper canvas.
    """
    p = vs.palette
    ink = p.primary
    acc = p.accent
    tint1 = _blend(p.primary, p.paper, 0.08)
    tint2 = _blend(p.primary, p.paper, 0.16)
    acc_tint = _blend(p.accent, p.paper, 0.14)
    line_soft = _blend(p.primary, p.paper, 0.35)
    k = str(kind or "corpus_docs").strip().lower()
    alt = _esc(alt_text or f"Editorial technical illustration: {k.replace('_', ' ')}")

    if k == "cover_lookup_recompute":
        # Portrait 420x520 bespoke editorial plate: Upper Lookup Registry + Lower Physical Recomputation
        vw, vh = 420, 520
        body = f"""
  <!-- Subtle architectural blueprint coordinate ticks (top/bottom corners only) -->
  <line x1="12" y1="22" x2="28" y2="22" stroke="{line_soft}" stroke-width="1"/>
  <line x1="20" y1="14" x2="20" y2="30" stroke="{line_soft}" stroke-width="1"/>
  <line x1="392" y1="498" x2="408" y2="498" stroke="{line_soft}" stroke-width="1"/>
  <line x1="400" y1="490" x2="400" y2="506" stroke="{line_soft}" stroke-width="1"/>

  <!-- UPPER HALF: Institutional Registry Lookup (Open Folio + Seal + Magnifying Lens) -->
  <g transform="translate(0, 12)">
    <!-- Open Registry Ledger Book -->
    <rect x="44" y="48" width="128" height="142" fill="{tint1}" stroke="{ink}" stroke-width="1.8"/>
    <rect x="172" y="48" width="128" height="142" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
    <line x1="172" y1="42" x2="172" y2="196" stroke="{ink}" stroke-width="2.4"/>
    <!-- Left page ruled entries -->
    <rect x="60" y="68" width="66" height="9" fill="{ink}"/>
    <line x1="60" y1="92" x2="154" y2="92" stroke="{line_soft}" stroke-width="1.3"/>
    <line x1="60" y1="108" x2="146" y2="108" stroke="{line_soft}" stroke-width="1.3"/>
    <line x1="60" y1="124" x2="154" y2="124" stroke="{line_soft}" stroke-width="1.3"/>
    <line x1="60" y1="140" x2="132" y2="140" stroke="{line_soft}" stroke-width="1.3"/>
    <rect x="60" y="156" width="88" height="18" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
    <line x1="68" y1="165" x2="136" y2="165" stroke="{ink}" stroke-width="1.5"/>
    <!-- Right page certificate register + rosette seal -->
    <line x1="190" y1="74" x2="282" y2="74" stroke="{ink}" stroke-width="1.6"/>
    <line x1="190" y1="90" x2="270" y2="90" stroke="{line_soft}" stroke-width="1.2"/>
    <line x1="190" y1="104" x2="278" y2="104" stroke="{line_soft}" stroke-width="1.2"/>
    <!-- Embossed Certificate Seal & Ribbon -->
    <polygon points="222,158 214,186 226,178 234,188 238,158" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
    <polygon points="244,158 248,188 256,178 268,186 260,158" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
    <circle cx="241" cy="142" r="24" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
    <circle cx="241" cy="142" r="18" fill="{tint1}" stroke="{ink}" stroke-width="1.1" stroke-dasharray="3 2"/>
    <polyline points="232,142 239,149 252,134" fill="none" stroke="{acc}" stroke-width="2.6" stroke-linecap="square"/>
    <!-- Precision Magnifying Glass overlapping right edge -->
    <circle cx="322" cy="112" r="42" fill="{p.paper}" fill-opacity="0.92" stroke="{ink}" stroke-width="2.4"/>
    <circle cx="322" cy="112" r="34" fill="none" stroke="{line_soft}" stroke-width="1.0"/>
    <line x1="302" y1="106" x2="342" y2="106" stroke="{ink}" stroke-width="1.4"/>
    <line x1="302" y1="118" x2="334" y2="118" stroke="{line_soft}" stroke-width="1.3"/>
    <circle cx="342" cy="118" r="5" fill="{acc}"/>
    <line x1="352" y1="142" x2="384" y2="176" stroke="{ink}" stroke-width="5.5" stroke-linecap="square"/>
    <line x1="265" y1="142" x2="280" y2="112" stroke="{ink}" stroke-width="1.1" stroke-dasharray="3 3"/>
  </g>

  <!-- Central Crisp Architectural Separator Line -->
  <line x1="28" y1="248" x2="392" y2="248" stroke="{line_soft}" stroke-width="1.2" stroke-dasharray="5 4"/>
  <rect x="204" y="242" width="12" height="12" fill="{acc}"/>

  <!-- LOWER HALF: Physical Emissions Monitoring & Mechanical Recomputation -->
  <g transform="translate(0, 266)">
    <!-- Industrial Smokestack & Inline Sensor Pipe -->
    <rect x="42" y="128" width="104" height="72" fill="{tint1}" stroke="{ink}" stroke-width="1.8"/>
    <polygon points="58,128 66,46 92,46 100,128" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
    <line x1="64" y1="68" x2="94" y2="68" stroke="{ink}" stroke-width="1.4"/>
    <line x1="62" y1="90" x2="96" y2="90" stroke="{ink}" stroke-width="1.4"/>
    <!-- Calibrated emission sampling wave lines above stack -->
    <path d="M 70 36 Q 82 24 96 28 T 124 18" fill="none" stroke="{line_soft}" stroke-width="1.4" stroke-dasharray="4 3"/>
    <path d="M 76 22 Q 92 10 112 12" fill="none" stroke="{line_soft}" stroke-width="1.2" stroke-dasharray="3 3"/>
    <!-- Inline sensor probe collar & orthogonal conduit -->
    <rect x="96" y="76" width="22" height="12" fill="{acc}"/>
    <polyline points="118,82 162,82 162,102" fill="none" stroke="{ink}" stroke-width="1.6" stroke-dasharray="4 3"/>
    <!-- Windows on plant -->
    <rect x="56" y="148" width="22" height="22" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
    <rect x="90" y="148" width="22" height="22" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
    <rect x="122" y="148" width="12" height="52" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>

    <!-- Precision Circular Flow / Emissions Dial Gauge -->
    <circle cx="212" cy="112" r="46" fill="{p.paper}" stroke="{ink}" stroke-width="2.2"/>
    <circle cx="212" cy="112" r="38" fill="{tint1}" stroke="{line_soft}" stroke-width="1.0"/>
    <!-- Radial ticks around dial -->
    <line x1="212" y1="76" x2="212" y2="85" stroke="{ink}" stroke-width="1.6"/>
    <line x1="248" y1="112" x2="239" y2="112" stroke="{ink}" stroke-width="1.6"/>
    <line x1="176" y1="112" x2="185" y2="112" stroke="{ink}" stroke-width="1.6"/>
    <line x1="237" y1="87" x2="231" y2="93" stroke="{ink}" stroke-width="1.3"/>
    <line x1="187" y1="87" x2="193" y2="93" stroke="{ink}" stroke-width="1.3"/>
    <!-- Crimson active gauge needle -->
    <line x1="212" y1="112" x2="236" y2="86" stroke="{acc}" stroke-width="2.8"/>
    <circle cx="212" cy="112" r="5.5" fill="{ink}"/>
    <rect x="192" y="132" width="40" height="12" fill="{p.paper}" stroke="{ink}" stroke-width="1.1"/>

    <!-- Orthogonal wire from gauge to precision balance scale -->
    <line x1="258" y1="112" x2="290" y2="112" stroke="{ink}" stroke-width="1.5"/>
    <polygon points="295,112 287,108 287,116" fill="{ink}"/>

    <!-- Mechanical Balance & Calibration Grid Sheet -->
    <rect x="296" y="42" width="84" height="158" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
    <rect x="296" y="42" width="84" height="22" fill="{ink}"/>
    <!-- Calibrated grid ticks inside calculation ledger -->
    <line x1="310" y1="82" x2="366" y2="82" stroke="{line_soft}" stroke-width="1.1"/>
    <line x1="310" y1="100" x2="366" y2="100" stroke="{line_soft}" stroke-width="1.1"/>
    <line x1="310" y1="118" x2="366" y2="118" stroke="{line_soft}" stroke-width="1.1"/>
    <line x1="338" y1="74" x2="338" y2="128" stroke="{line_soft}" stroke-width="1.1"/>
    <!-- Mini proportional bar calibration -->
    <rect x="312" y="140" width="14" height="44" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
    <rect x="331" y="156" width="14" height="28" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
    <rect x="350" y="168" width="14" height="16" fill="{acc}"/>
    <line x1="306" y1="184" x2="370" y2="184" stroke="{ink}" stroke-width="1.6"/>
    <!-- Ground baseline -->
    <line x1="28" y1="200" x2="392" y2="200" stroke="{ink}" stroke-width="2.0"/>
  </g>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "registry_lookup":
        vw, vh = 460, 152
        body = f"""
  <!-- Left: Corporate Filing Page -->
  <rect x="24" y="22" width="106" height="110" fill="{tint1}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="36" y="34" width="54" height="8" fill="{ink}"/>
  <line x1="36" y1="54" x2="116" y2="54" stroke="{line_soft}" stroke-width="1.4"/>
  <line x1="36" y1="68" x2="108" y2="68" stroke="{line_soft}" stroke-width="1.4"/>
  <rect x="36" y="80" width="80" height="20" fill="{p.paper}" stroke="{ink}" stroke-width="1.4"/>
  <line x1="44" y1="90" x2="106" y2="90" stroke="{acc}" stroke-width="2.2"/>
  <line x1="36" y1="114" x2="98" y2="114" stroke="{line_soft}" stroke-width="1.4"/>

  <!-- Center: Dotted Verification Beam & Magnifying Lens -->
  <line x1="130" y1="90" x2="294" y2="90" stroke="{ink}" stroke-width="1.6" stroke-dasharray="5 4"/>
  <polygon points="302,90 292,85 292,95" fill="{ink}"/>
  <circle cx="218" cy="72" r="32" fill="{p.paper}" stroke="{ink}" stroke-width="2.2"/>
  <circle cx="218" cy="72" r="25" fill="{tint1}" stroke="{line_soft}" stroke-width="1.0"/>
  <polyline points="207,72 215,80 231,62" fill="none" stroke="{acc}" stroke-width="3.0" stroke-linecap="square"/>
  <line x1="241" y1="95" x2="262" y2="118" stroke="{ink}" stroke-width="4.5" stroke-linecap="square"/>

  <!-- Right: Official Public Registry Cabinet & Embossed Seal -->
  <rect x="310" y="20" width="124" height="112" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="310" y="20" width="124" height="22" fill="{ink}"/>
  <rect x="324" y="52" width="52" height="14" fill="{tint1}" stroke="{ink}" stroke-width="1.2"/>
  <rect x="324" y="74" width="52" height="14" fill="{tint1}" stroke="{ink}" stroke-width="1.2"/>
  <rect x="324" y="96" width="52" height="14" fill="{tint1}" stroke="{ink}" stroke-width="1.2"/>
  <!-- Certificate Rosette Seal -->
  <polygon points="396,96 390,122 400,115 406,123 410,96" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <circle cx="403" cy="82" r="19" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <circle cx="403" cy="82" r="13" fill="{acc_tint}" stroke="{acc}" stroke-width="1.4"/>
  <circle cx="403" cy="82" r="4" fill="{acc}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "physical_recompute":
        vw, vh = 460, 152
        body = f"""
  <!-- Left: Industrial Stack + Sensor Probe -->
  <line x1="18" y1="130" x2="146" y2="130" stroke="{ink}" stroke-width="1.8"/>
  <rect x="28" y="78" width="96" height="52" fill="{tint1}" stroke="{ink}" stroke-width="1.8"/>
  <polygon points="44,78 52,24 72,24 80,78" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <line x1="49" y1="42" x2="75" y2="42" stroke="{ink}" stroke-width="1.2"/>
  <path d="M 58 18 Q 72 8 92 14 T 122 10" fill="none" stroke="{line_soft}" stroke-width="1.4" stroke-dasharray="4 3"/>
  <rect x="78" y="48" width="18" height="10" fill="{acc}"/>
  <rect x="42" y="94" width="18" height="18" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
  <rect x="70" y="94" width="18" height="18" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
  <rect x="98" y="94" width="14" height="36" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>

  <!-- Center: Calibrated Dial Gauge & Leader Conduit -->
  <polyline points="96,53 162,53 162,74" fill="none" stroke="{ink}" stroke-width="1.6" stroke-dasharray="4 3"/>
  <circle cx="216" cy="76" r="42" fill="{p.paper}" stroke="{ink}" stroke-width="2.2"/>
  <circle cx="216" cy="76" r="34" fill="{tint1}" stroke="{line_soft}" stroke-width="1.0"/>
  <line x1="216" y1="44" x2="216" y2="52" stroke="{ink}" stroke-width="1.5"/>
  <line x1="184" y1="76" x2="192" y2="76" stroke="{ink}" stroke-width="1.5"/>
  <line x1="248" y1="76" x2="240" y2="76" stroke="{ink}" stroke-width="1.5"/>
  <line x1="216" y1="76" x2="239" y2="54" stroke="{acc}" stroke-width="2.8"/>
  <circle cx="216" cy="76" r="5" fill="{ink}"/>
  <rect x="196" y="94" width="40" height="11" fill="{p.paper}" stroke="{ink}" stroke-width="1.1"/>
  <line x1="258" y1="76" x2="300" y2="76" stroke="{ink}" stroke-width="1.6"/>
  <polygon points="308,76 298,71 298,81" fill="{ink}"/>

  <!-- Right: Precision Recomputation Balance & Unit Grid -->
  <rect x="314" y="22" width="122" height="108" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="314" y="22" width="122" height="20" fill="{acc}"/>
  <!-- Precision Beam Scale inside sheet -->
  <line x1="375" y1="54" x2="375" y2="112" stroke="{ink}" stroke-width="2.0"/>
  <line x1="353" y1="112" x2="397" y2="112" stroke="{ink}" stroke-width="2.2"/>
  <line x1="336" y1="68" x2="414" y2="62" stroke="{ink}" stroke-width="2.0"/>
  <polygon points="375,58 369,68 381,68" fill="{acc}"/>
  <!-- Left & Right Suspended Measurement Pans -->
  <line x1="340" y1="68" x2="332" y2="92" stroke="{line_soft}" stroke-width="1.2"/>
  <line x1="340" y1="68" x2="348" y2="92" stroke="{line_soft}" stroke-width="1.2"/>
  <rect x="328" y="92" width="24" height="7" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <line x1="410" y1="62" x2="402" y2="86" stroke="{line_soft}" stroke-width="1.2"/>
  <line x1="410" y1="62" x2="418" y2="86" stroke="{line_soft}" stroke-width="1.2"/>
  <rect x="398" y="86" width="24" height="7" fill="{ink}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "corpus_docs":
        vw, vh = 220, 108
        body = f"""
  <!-- Layered Annual Report Corpus Stack -->
  <rect x="18" y="14" width="66" height="80" fill="{tint1}" stroke="{line_soft}" stroke-width="1.3"/>
  <rect x="28" y="20" width="66" height="80" fill="{tint1}" stroke="{ink}" stroke-width="1.4"/>
  <rect x="38" y="26" width="66" height="80" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="48" y="36" width="38" height="6" fill="{ink}"/>
  <line x1="48" y1="50" x2="94" y2="50" stroke="{line_soft}" stroke-width="1.3"/>
  <rect x="48" y="58" width="46" height="10" fill="{acc_tint}" stroke="{acc}" stroke-width="1.2"/>
  <line x1="48" y1="76" x2="90" y2="76" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="48" y1="86" x2="82" y2="86" stroke="{line_soft}" stroke-width="1.3"/>
  <!-- Screening Funnel & Output Candidate Bars -->
  <polygon points="118,30 156,30 144,64 144,86 130,86 130,64" fill="{tint1}" stroke="{ink}" stroke-width="1.6"/>
  <line x1="104" y1="63" x2="124" y2="63" stroke="{acc}" stroke-width="1.8" stroke-dasharray="3 2"/>
  <rect x="166" y="34" width="36" height="8" fill="{ink}"/>
  <rect x="166" y="50" width="36" height="8" fill="{acc}"/>
  <rect x="166" y="66" width="28" height="8" fill="{tint2}" stroke="{ink}" stroke-width="1.1"/>
  <rect x="166" y="82" width="32" height="8" fill="{tint2}" stroke="{ink}" stroke-width="1.1"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "ml_tree_embed":
        vw, vh = 220, 108
        body = f"""
  <!-- Left: 128-PC Embedding Space -->
  <line x1="16" y1="90" x2="104" y2="90" stroke="{ink}" stroke-width="1.5"/>
  <line x1="16" y1="16" x2="16" y2="90" stroke="{ink}" stroke-width="1.5"/>
  <path d="M 24 84 Q 58 58 98 20" fill="none" stroke="{acc}" stroke-width="1.6" stroke-dasharray="4 3"/>
  <circle cx="32" cy="36" r="4" fill="{ink}"/>
  <circle cx="46" cy="48" r="4" fill="{ink}"/>
  <circle cx="38" cy="60" r="4" fill="{ink}"/>
  <circle cx="56" cy="32" r="4" fill="{ink}"/>
  <circle cx="74" cy="70" r="4.5" fill="{acc}"/>
  <circle cx="88" cy="58" r="4.5" fill="{acc}"/>
  <circle cx="82" cy="78" r="4.5" fill="{acc}"/>
  <!-- Right: Orthogonal GBDT Decision Tree -->
  <line x1="162" y1="24" x2="136" y2="54" stroke="{ink}" stroke-width="1.5"/>
  <line x1="162" y1="24" x2="188" y2="54" stroke="{ink}" stroke-width="1.5"/>
  <line x1="136" y1="54" x2="122" y2="84" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="136" y1="54" x2="150" y2="84" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="188" y1="54" x2="174" y2="84" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="188" y1="54" x2="202" y2="84" stroke="{acc}" stroke-width="2.0"/>
  <rect x="152" y="16" width="20" height="14" fill="{ink}"/>
  <rect x="126" y="47" width="20" height="14" fill="{tint2}" stroke="{ink}" stroke-width="1.3"/>
  <rect x="178" y="47" width="20" height="14" fill="{ink}"/>
  <circle cx="122" cy="86" r="6" fill="{tint1}" stroke="{ink}" stroke-width="1.3"/>
  <circle cx="150" cy="86" r="6" fill="{tint1}" stroke="{ink}" stroke-width="1.3"/>
  <circle cx="174" cy="86" r="6" fill="{tint1}" stroke="{ink}" stroke-width="1.3"/>
  <circle cx="202" cy="86" r="7" fill="{acc}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "llm_schema_gate":
        vw, vh = 220, 108
        body = f"""
  <!-- Left: Borderline Probability Band [0.05..0.95] -->
  <rect x="34" y="22" width="54" height="66" fill="{acc_tint}"/>
  <line x1="34" y1="22" x2="34" y2="88" stroke="{acc}" stroke-width="1.3" stroke-dasharray="3 2"/>
  <line x1="88" y1="22" x2="88" y2="88" stroke="{acc}" stroke-width="1.3" stroke-dasharray="3 2"/>
  <path d="M 14 86 C 24 86, 26 26, 36 26 C 48 26, 52 72, 62 72 C 74 72, 80 28, 92 28 C 100 28, 102 86, 110 86" fill="none" stroke="{ink}" stroke-width="2.0"/>
  <line x1="12" y1="88" x2="112" y2="88" stroke="{ink}" stroke-width="1.5"/>
  <!-- Routing arrow into Fixed Schema Checklist -->
  <line x1="94" y1="54" x2="128" y2="54" stroke="{acc}" stroke-width="1.8"/>
  <polygon points="134,54 126,50 126,58" fill="{acc}"/>
  <!-- Fixed Schema Card -->
  <rect x="138" y="16" width="68" height="78" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="138" y="16" width="68" height="16" fill="{ink}"/>
  <rect x="147" y="42" width="10" height="10" fill="{acc}"/>
  <line x1="163" y1="47" x2="196" y2="47" stroke="{ink}" stroke-width="1.5"/>
  <rect x="147" y="59" width="10" height="10" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <line x1="163" y1="64" x2="192" y2="64" stroke="{line_soft}" stroke-width="1.4"/>
  <rect x="147" y="76" width="10" height="10" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <line x1="163" y1="81" x2="188" y2="81" stroke="{line_soft}" stroke-width="1.4"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "taxonomy_split":
        vw, vh = 220, 108
        body = f"""
  <!-- Precision Three-Tier Calibrated Funnel / Sieve Bars -->
  <line x1="20" y1="14" x2="20" y2="96" stroke="{ink}" stroke-width="1.8"/>
  <!-- Tier 1: Raw hits -->
  <rect x="20" y="20" width="174" height="18" fill="{tint2}" stroke="{ink}" stroke-width="1.3"/>
  <line x1="194" y1="38" x2="108" y2="48" stroke="{line_soft}" stroke-width="1.2" stroke-dasharray="3 2"/>
  <!-- Tier 2: Citation anchors -->
  <rect x="20" y="48" width="88" height="18" fill="{ink}"/>
  <line x1="108" y1="66" x2="58" y2="76" stroke="{acc}" stroke-width="1.4" stroke-dasharray="3 2"/>
  <!-- Tier 3: Conservative measurement focal core -->
  <rect x="20" y="76" width="38" height="18" fill="{acc}"/>
  <circle cx="72" cy="85" r="4" fill="{acc}"/>
  <line x1="80" y1="85" x2="192" y2="85" stroke="{acc}" stroke-width="1.4" stroke-dasharray="4 3"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "equilibrium_scale":
        vw, vh = 296, 146
        body = f"""
  <!-- Precision Scientific Analytical Beam Balance -->
  <line x1="36" y1="132" x2="260" y2="132" stroke="{ink}" stroke-width="2.0"/>
  <rect x="112" y="122" width="72" height="10" fill="{ink}"/>
  <line x1="148" y1="32" x2="148" y2="122" stroke="{ink}" stroke-width="2.6"/>
  <!-- Tilted Beam (Left lighter cert rises, Right denser measurement lowers) -->
  <line x1="56" y1="42" x2="240" y2="66" stroke="{ink}" stroke-width="2.8"/>
  <polygon points="148,42 138,58 158,58" fill="{acc}"/>
  <!-- Left Suspended Pan: Lightweight Certificate Rosette -->
  <line x1="64" y1="43" x2="46" y2="88" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="64" y1="43" x2="82" y2="88" stroke="{line_soft}" stroke-width="1.3"/>
  <rect x="38" y="88" width="52" height="7" fill="{ink}"/>
  <circle cx="64" cy="72" r="14" fill="{p.paper}" stroke="{ink}" stroke-width="1.6"/>
  <circle cx="64" cy="72" r="8" fill="{tint1}" stroke="{ink}" stroke-width="1.1"/>
  <!-- Right Suspended Pan: Heavy Physical Cube & Dial Sensor -->
  <line x1="232" y1="65" x2="214" y2="108" stroke="{line_soft}" stroke-width="1.3"/>
  <line x1="232" y1="65" x2="250" y2="108" stroke="{line_soft}" stroke-width="1.3"/>
  <rect x="206" y="108" width="52" height="7" fill="{acc}"/>
  <rect x="216" y="82" width="32" height="26" fill="{tint2}" stroke="{ink}" stroke-width="1.8"/>
  <circle cx="232" cy="95" r="7" fill="{p.paper}" stroke="{ink}" stroke-width="1.2"/>
  <line x1="232" y1="95" x2="237" y2="90" stroke="{acc}" stroke-width="1.8"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "law_monitoring":
        vw, vh = 220, 108
        body = f"""
  <!-- Regulatory Pillars + Monitoring Waveform -->
  <rect x="18" y="18" width="76" height="10" fill="{ink}"/>
  <rect x="24" y="28" width="12" height="54" fill="{tint1}" stroke="{ink}" stroke-width="1.4"/>
  <rect x="50" y="28" width="12" height="54" fill="{tint1}" stroke="{ink}" stroke-width="1.4"/>
  <rect x="76" y="28" width="12" height="54" fill="{tint1}" stroke="{ink}" stroke-width="1.4"/>
  <rect x="14" y="82" width="84" height="10" fill="{ink}"/>
  <rect x="114" y="22" width="90" height="70" fill="{p.paper}" stroke="{ink}" stroke-width="1.6"/>
  <line x1="120" y1="42" x2="198" y2="42" stroke="{acc}" stroke-width="1.2" stroke-dasharray="4 3"/>
  <polyline points="122,74 138,66 150,72 164,38 178,56 196,48" fill="none" stroke="{ink}" stroke-width="2.0"/>
  <circle cx="164" cy="38" r="4.5" fill="{acc}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "cert_audit_seal":
        vw, vh = 220, 108
        body = f"""
  <!-- Audit Checklist + Official Rosette Seal -->
  <rect x="22" y="16" width="82" height="78" fill="{p.paper}" stroke="{ink}" stroke-width="1.8"/>
  <rect x="44" y="10" width="38" height="12" fill="{ink}"/>
  <polyline points="34,40 38,44 46,35" fill="none" stroke="{ink}" stroke-width="1.8"/>
  <line x1="54" y1="40" x2="92" y2="40" stroke="{ink}" stroke-width="1.4"/>
  <polyline points="34,58 38,62 46,53" fill="none" stroke="{ink}" stroke-width="1.8"/>
  <line x1="54" y1="58" x2="88" y2="58" stroke="{line_soft}" stroke-width="1.4"/>
  <polyline points="34,76 38,80 46,71" fill="none" stroke="{acc}" stroke-width="2.0"/>
  <line x1="54" y1="76" x2="90" y2="76" stroke="{line_soft}" stroke-width="1.4"/>
  <line x1="104" y1="54" x2="132" y2="54" stroke="{ink}" stroke-width="1.5" stroke-dasharray="3 2"/>
  <polygon points="154,66 146,96 158,88 166,96 170,66" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <polygon points="172,66 176,96 184,88 196,96 188,66" fill="{tint2}" stroke="{ink}" stroke-width="1.2"/>
  <circle cx="171" cy="52" r="24" fill="{p.paper}" stroke="{ink}" stroke-width="2.0"/>
  <circle cx="171" cy="52" r="16" fill="{acc_tint}" stroke="{acc}" stroke-width="1.5"/>
  <circle cx="171" cy="52" r="5" fill="{acc}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if k == "causal_shock":
        vw, vh = 220, 108
        body = f"""
  <!-- Policy Shock Trajectory Plot -->
  <line x1="20" y1="90" x2="202" y2="90" stroke="{ink}" stroke-width="1.6"/>
  <line x1="20" y1="16" x2="20" y2="90" stroke="{ink}" stroke-width="1.6"/>
  <line x1="104" y1="16" x2="104" y2="90" stroke="{acc}" stroke-width="1.5" stroke-dasharray="4 3"/>
  <polygon points="104,58 148,38 194,24 194,44 148,54 104,66" fill="{acc_tint}"/>
  <polyline points="28,66 64,64 104,62 148,60 194,58" fill="none" stroke="{line_soft}" stroke-width="1.8" stroke-dasharray="4 3"/>
  <polyline points="28,64 64,62 104,60 148,44 194,32" fill="none" stroke="{acc}" stroke-width="2.4"/>
  <circle cx="104" cy="60" r="4.5" fill="{ink}"/>
  <circle cx="194" cy="32" r="5" fill="{acc}"/>"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    # Default / network_nodes
    vw, vh = 220, 108
    body = f"""
  <!-- Orthogonal Institutional Network Graph -->
  <line x1="40" y1="30" x2="110" y2="54" stroke="{line_soft}" stroke-width="1.5"/>
  <line x1="40" y1="80" x2="110" y2="54" stroke="{line_soft}" stroke-width="1.5"/>
  <line x1="110" y1="54" x2="180" y2="28" stroke="{ink}" stroke-width="1.8"/>
  <line x1="110" y1="54" x2="180" y2="80" stroke="{acc}" stroke-width="2.0"/>
  <line x1="40" y1="30" x2="40" y2="80" stroke="{line_soft}" stroke-width="1.2" stroke-dasharray="3 2"/>
  <rect x="26" y="20" width="28" height="20" fill="{tint1}" stroke="{ink}" stroke-width="1.5"/>
  <rect x="26" y="70" width="28" height="20" fill="{tint1}" stroke="{ink}" stroke-width="1.5"/>
  <circle cx="110" cy="54" r="18" fill="{p.paper}" stroke="{acc}" stroke-width="2.2"/>
  <circle cx="110" cy="54" r="7" fill="{acc}"/>
  <rect x="166" y="18" width="28" height="20" fill="{ink}"/>
  <rect x="166" y="70" width="28" height="20" fill="{acc}"/>"""
    return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" aria-label="{alt}"><title>{alt}</title>{body}</svg>'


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
        "editorial_parallel": svg_editorial_parallel,
        "editorial_hub": svg_editorial_hub,
        "editorial_process": svg_editorial_process,
        "editorial_cycle": svg_editorial_cycle,
        "editorial_pyramid": svg_editorial_pyramid,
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

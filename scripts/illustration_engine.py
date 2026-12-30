#!/usr/bin/env python3
"""
Pure-Python Compositional Editorial Pen-and-Ink Illustration Engine
(scripts/illustration_engine.py — clean-academic-pptx v9.0.0)

Solves the universal-LLM / zero-external-image-model problem:
- ANY LLM (including text-only, lightweight, or offline models without Nano Banana / DALL-E / Midjourney)
  can generate cohesive, Monocle / Nature / Economist architectural pen-and-ink illustrations simply by
  emitting a tiny declarative `illustration_spec` JSON object (ZERO raw SVG coordinate math!).
- Enforces strict single-palette lock (`vs.palette.primary` + pale structural tint + ONE restrained
  `vs.palette.accent` focal point on pure `#FFFFFF`), 3-weight technical pen hierarchy, fine parallel
  architectural hatching, ZERO drop shadows, ZERO gradients, and STRICTLY ZERO embedded text inside art.

6 Compositional Scenes (`VALID_SCENES`):
  1. `cover_duet`     — Portrait 3:4 editorial cover plate (upper vignette + drafting ticks + lower vignette)
  2. `split_flow`     — Wide 16:9 left-to-right verification/transformation flow (+ optional center lens)
  3. `trio_chain`     — Wide 16:9 3-stage instrument/mechanism chain (left -> center focal -> right)
  4. `balance_scale`  — Analytical beam balance weighing ANY `left_motif` vs. `right_motif` (`tilt` control)
  5. `stage_vignette` — Compact 3:2 single-motif technical illustration for multi-stage pipelines
  6. `hub_orbit`      — Central focal motif wired orthogonally to 3-4 peripheral motifs

28 Reusable Architectural Pen-and-Ink Motifs (`VALID_MOTIFS`) across 5 domains:
  - Documents & Institutions : document_book, report_page, archive_folder, certificate_seal, audit_clipboard, statute_pillars
  - Instruments & Auditing   : magnifier, dial_gauge, vernier_caliper, balance_pan_tool, microscope, flask_beaker
  - Industry, Energy & Move  : factory_stack, power_grid, battery_pack, transit_bus, solar_wind, supply_ship
  - Data, ML & Quantitative  : corpus_stack_funnel, embedding_tree, probability_schema_gate, calibrated_sieve, server_database, network_mesh
  - Finance, Policy & Urban  : policy_shock_chart, market_ledger, urban_skyline, human_cohort
"""

from __future__ import annotations

import argparse
import html as _html
import json
import math
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import VisualSystem, get_visual_system  # noqa: E402
from generative_art_engine import (  # noqa: E402
    ALL_ART_STYLES,
    GENERATIVE_ART_SCENES,
    GENERATIVE_ART_STYLES,
    render_generative_art,
)


def _esc(s: Any) -> str:
    return _html.escape(str(s), quote=True)


def _blend(hex_fg: str, hex_bg: str, alpha: float) -> str:
    f = hex_fg.lstrip("#")
    b = hex_bg.lstrip("#")
    fr, fg, fb = int(f[0:2], 16), int(f[2:4], 16), int(f[4:6], 16)
    br, bg, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    r = int(round(fr * alpha + br * (1.0 - alpha)))
    g = int(round(fg * alpha + bg * (1.0 - alpha)))
    bl = int(round(fb * alpha + bb * (1.0 - alpha)))
    return f"#{r:02X}{g:02X}{bl:02X}"


@dataclass(frozen=True)
class PenStyle:
    """3-weight architectural technical pen palette derived strictly from VisualSystem."""
    ink: str       # Primary ink (main silhouettes, 2.0px)
    mid: str       # Secondary technical ink (inner detail, 1.25px)
    hatch: str     # Fine parallel architectural hatching (0.75px)
    tint1: str     # Subtle pale structural wash (8% Primary on paper)
    tint2: str     # Mid architectural structural shade (16% Primary on paper)
    acc: str       # Single restrained focal Accent (<= 5% visual area)
    acc_tint: str  # Very faint Accent band tint (12% Accent on paper)
    paper: str     # Pure white canvas (#FFFFFF)

    @classmethod
    def from_vs(cls, vs: VisualSystem) -> "PenStyle":
        p = vs.palette
        return cls(
            ink=p.primary,
            mid=_blend(p.primary, p.paper, 0.72),
            hatch=_blend(p.primary, p.paper, 0.36),
            tint1=_blend(p.primary, p.paper, 0.08),
            tint2=_blend(p.primary, p.paper, 0.17),
            acc=p.accent,
            acc_tint=_blend(p.accent, p.paper, 0.13),
            paper=p.paper,
        )


# =============================================================================
# ARCHITECTURAL PEN-AND-INK DRAWING PRIMITIVES
# =============================================================================

def _hatch_horizontal(x: float, y: float, w: float, h: float, step: float, st: PenStyle) -> str:
    """Fine horizontal pen-hatching shading inside architectural cylinders/spines."""
    lines: List[str] = []
    cy = y + step * 0.6
    while cy < y + h - 1.0:
        lines.append(f'<line x1="{x:.1f}" y1="{cy:.1f}" x2="{x + w:.1f}" y2="{cy:.1f}" stroke="{st.hatch}" stroke-width="0.75"/>')
        cy += step
    return "".join(lines)


def _hatch_diag(x: float, y: float, w: float, h: float, step: float, st: PenStyle) -> str:
    """Fine 45-degree architectural cross-section hatching clipped cleanly inside a box."""
    lines: List[str] = []
    d = step
    while d < w + h:
        x1 = x + max(0.0, d - h)
        y1 = y + min(h, d)
        x2 = x + min(w, d)
        y2 = y + max(0.0, d - w)
        lines.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{st.hatch}" stroke-width="0.7"/>')
        d += step
    return "".join(lines)


def _drafting_crosshair(cx: float, cy: float, arm: float, st: PenStyle) -> str:
    return (
        f'<line x1="{cx - arm:.1f}" y1="{cy:.1f}" x2="{cx + arm:.1f}" y2="{cy:.1f}" stroke="{st.hatch}" stroke-width="0.9"/>'
        f'<line x1="{cx:.1f}" y1="{cy - arm:.1f}" x2="{cx:.1f}" y2="{cy + arm:.1f}" stroke="{st.hatch}" stroke-width="0.9"/>'
    )


def _rosette_path(cx: float, cy: float, r_outer: float, r_inner: float, lobes: int = 16) -> str:
    pts: List[str] = []
    for i in range(lobes * 2):
        ang = (math.pi * i) / lobes
        r = r_outer if (i % 2 == 0) else r_inner
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    return " ".join(pts)


# =============================================================================
# 28 REUSABLE ARCHITECTURAL PEN-AND-INK MOTIFS (NORMALIZED 160x140 LOCAL BOX)
# Every motif renders crisply inside [0..160] x [0..140] with `accent: bool`
# controlling whether its ONE focal element lights up in `st.acc`.
# =============================================================================

def _motif_document_book(st: PenStyle, accent: bool = True) -> str:
    """Isometric-perspective open institutional ledger with spine hatching & embossed check seal."""
    chk_c = st.acc if accent else st.ink
    return f"""
  <!-- Open Perspective Registry Book Cover & Page Stack -->
  <polygon points="8,58 76,20 150,54 82,122" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <polyline points="10,64 82,126 148,60" fill="none" stroke="{st.ink}" stroke-width="1.4"/>
  <!-- Left open page -->
  <polygon points="14,52 76,20 82,110 18,86" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <!-- Right open page (clean quad, zero stray fold crease) -->
  <polygon points="76,20 144,50 138,84 82,110" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <!-- Spine crease & fine architectural page lines -->
  <line x1="76" y1="20" x2="82" y2="110" stroke="{st.ink}" stroke-width="2.2"/>
  <line x1="26" y1="53" x2="68" y2="32" stroke="{st.hatch}" stroke-width="1.15"/>
  <line x1="28" y1="62" x2="70" y2="41" stroke="{st.hatch}" stroke-width="1.15"/>
  <line x1="30" y1="71" x2="72" y2="50" stroke="{st.hatch}" stroke-width="1.15"/>
  <line x1="34" y1="79" x2="74" y2="59" stroke="{st.hatch}" stroke-width="1.15"/>
  <line x1="88" y1="35" x2="128" y2="52" stroke="{st.hatch}" stroke-width="1.15"/>
  <line x1="88" y1="44" x2="124" y2="60" stroke="{st.hatch}" stroke-width="1.15"/>
  <!-- Embossed Rosette Verification Seal on right page -->
  <polygon points="{_rosette_path(109, 76, 16, 13.5, 12)}" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.45"/>
  <circle cx="109" cy="76" r="10.5" fill="{st.tint1}" stroke="{st.mid}" stroke-width="1.0"/>
  <polyline points="103,76 107.5,80.5 116,71" fill="none" stroke="{chk_c}" stroke-width="2.6" stroke-linecap="square"/>"""


def _motif_report_page(st: PenStyle, accent: bool = False) -> str:
    """Open spread corporate annual report with structured tables & highlighted evidence band."""
    hi_c = st.acc if accent else st.ink
    return f"""
  <rect x="14" y="18" width="132" height="104" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="18" y="14" width="62" height="104" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="80" y="14" width="62" height="104" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <line x1="80" y1="12" x2="80" y2="122" stroke="{st.ink}" stroke-width="2.2"/>
  <!-- Left page structured grid & ruled prose -->
  <rect x="26" y="24" width="38" height="7" fill="{st.ink}"/>
  <line x1="26" y1="39" x2="72" y2="39" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="26" y1="47" x2="66" y2="47" stroke="{st.hatch}" stroke-width="1.2"/>
  <rect x="26" y="56" width="20" height="22" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="26" y1="56" x2="46" y2="78" stroke="{st.mid}" stroke-width="0.9"/>
  <line x1="46" y1="56" x2="26" y2="78" stroke="{st.mid}" stroke-width="0.9"/>
  <rect x="50" y="56" width="22" height="22" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="61" y1="56" x2="61" y2="78" stroke="{st.mid}" stroke-width="0.9"/>
  <line x1="50" y1="67" x2="72" y2="67" stroke="{st.mid}" stroke-width="0.9"/>
  <line x1="26" y1="88" x2="72" y2="88" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="26" y1="96" x2="70" y2="96" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="26" y1="104" x2="60" y2="104" stroke="{st.hatch}" stroke-width="1.2"/>
  <!-- Right page data callout + text -->
  <rect x="88" y="24" width="22" height="24" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="115" y1="28" x2="134" y2="28" stroke="{st.ink}" stroke-width="1.3"/>
  <line x1="115" y1="36" x2="134" y2="36" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="115" y1="44" x2="130" y2="44" stroke="{st.hatch}" stroke-width="1.2"/>
  <rect x="88" y="58" width="46" height="16" fill="{st.acc_tint if accent else st.tint1}" stroke="{hi_c}" stroke-width="1.3"/>
  <line x1="94" y1="66" x2="128" y2="66" stroke="{hi_c}" stroke-width="1.8"/>
  <line x1="88" y1="84" x2="134" y2="84" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="88" y1="93" x2="132" y2="93" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="88" y1="102" x2="120" y2="102" stroke="{st.hatch}" stroke-width="1.2"/>"""


def _motif_archive_folder(st: PenStyle, accent: bool = True) -> str:
    """Institutional archive folder with document tab, embossed rosette ribbon seal & inspection lens."""
    chk_c = st.acc if accent else st.ink
    return f"""
  <!-- Back Folder Tab & Sheet -->
  <path d="M 14 34 L 54 34 L 62 44 L 122 44 L 122 114 L 14 114 Z" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.8"/>
  <polygon points="56,16 106,16 116,26 116,58 56,58" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.6"/>
  <polyline points="106,16 106,26 116,26" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.3"/>
  <rect x="64" y="26" width="28" height="5" fill="{st.ink}"/>
  <line x1="64" y1="38" x2="104" y2="38" stroke="{st.hatch}" stroke-width="1.2"/>
  <!-- Front Folder Flap -->
  <polygon points="14,114 26,54 134,54 122,114" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  {_hatch_horizontal(18, 96, 48, 16, 4.5, st)}
  <!-- Embossed Certificate Seal & Twin Ribbons -->
  <polygon points="98,96 90,130 103,121 112,131 116,96" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.4"/>
  <polygon points="116,96 120,131 129,121 142,130 134,96" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.4"/>
  <polygon points="{_rosette_path(116, 80, 26, 22, 16)}" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <circle cx="116" cy="80" r="18" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <polyline points="108,80 114,86 125,73" fill="none" stroke="{chk_c}" stroke-width="3.0" stroke-linecap="square"/>"""


def _motif_certificate_seal(st: PenStyle, accent: bool = True) -> str:
    """Official embossed institutional rosette badge with twin ribbons."""
    c_in = st.acc if accent else st.ink
    return f"""
  <polygon points="62,82 48,128 67,117 78,130 82,82" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <polygon points="82,82 86,130 97,117 116,128 102,82" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <polygon points="{_rosette_path(82, 58, 38, 32, 16)}" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <circle cx="82" cy="58" r="27" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.5"/>
  <circle cx="82" cy="58" r="20" fill="{st.paper}" stroke="{st.hatch}" stroke-width="1.1" stroke-dasharray="3 2"/>
  <polyline points="72,58 79,65 93,49" fill="none" stroke="{c_in}" stroke-width="3.2" stroke-linecap="square"/>"""


def _motif_audit_clipboard(st: PenStyle, accent: bool = True) -> str:
    """Structured multi-stage verification clipboard with ticked criteria."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="34" y="20" width="92" height="106" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <rect x="58" y="10" width="44" height="18" fill="{st.ink}"/>
  <circle cx="80" cy="18" r="3" fill="{st.paper}"/>
  <rect x="46" y="42" width="14" height="14" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <polyline points="49,49 52.5,52.5 58,45.5" fill="none" stroke="{st.ink}" stroke-width="2.0"/>
  <line x1="68" y1="49" x2="114" y2="49" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="46" y="68" width="14" height="14" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <polyline points="49,75 52.5,78.5 58,71.5" fill="none" stroke="{st.ink}" stroke-width="2.0"/>
  <line x1="68" y1="75" x2="110" y2="75" stroke="{st.mid}" stroke-width="1.5"/>
  <rect x="46" y="94" width="14" height="14" fill="{st.acc_tint if accent else st.tint1}" stroke="{hi}" stroke-width="1.6"/>
  <polyline points="49,101 52.5,104.5 58,97.5" fill="none" stroke="{hi}" stroke-width="2.3"/>
  <line x1="68" y1="101" x2="114" y2="101" stroke="{hi}" stroke-width="1.7"/>"""


def _motif_statute_pillars(st: PenStyle, accent: bool = True) -> str:
    """Classical legal/regulatory architectural facade with pediment & monitoring line."""
    hi = st.acc if accent else st.ink
    return f"""
  <polygon points="80,14 20,42 140,42" fill="{st.tint1}" stroke="{st.ink}" stroke-width="2.0"/>
  <circle cx="80" cy="31" r="4.5" fill="{hi}"/>
  <rect x="24" y="42" width="112" height="9" fill="{st.ink}"/>
  <rect x="34" y="51" width="16" height="58" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.7"/>
  {_hatch_horizontal(44, 53, 5, 54, 5, st)}
  <rect x="72" y="51" width="16" height="58" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.7"/>
  {_hatch_horizontal(82, 53, 5, 54, 5, st)}
  <rect x="110" y="51" width="16" height="58" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.7"/>
  {_hatch_horizontal(120, 53, 5, 54, 5, st)}
  <rect x="22" y="109" width="116" height="9" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="14" y="118" width="132" height="10" fill="{st.ink}"/>"""


def _motif_magnifier(st: PenStyle, accent: bool = True) -> str:
    """Precision beveled magnifying lens with architectural glint & focal checkmark."""
    hi = st.acc if accent else st.ink
    return f"""
  <circle cx="68" cy="58" r="38" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.4"/>
  <circle cx="68" cy="58" r="31" fill="{st.tint1}" stroke="{st.mid}" stroke-width="1.2"/>
  <path d="M 46 46 A 26 26 0 0 1 66 33" fill="none" stroke="{st.paper}" stroke-width="3.0"/>
  <polyline points="55,58 64,67 82,47" fill="none" stroke="{hi}" stroke-width="3.4" stroke-linecap="square"/>
  <polygon points="92,86 100,78 136,114 128,122" fill="{st.tint2}" stroke="{st.ink}" stroke-width="2.0"/>
  <line x1="99" y1="85" x2="128" y2="114" stroke="{st.hatch}" stroke-width="1.2"/>"""


def _motif_dial_gauge(st: PenStyle, accent: bool = True) -> str:
    """Calibrated precision circular pressure/emissions dial gauge with radial ticks & Crimson needle."""
    nd = st.acc if accent else st.ink
    ticks: List[str] = []
    for deg in range(-210, 40, 18):
        rad = math.radians(deg)
        r_out = 40.0
        r_in = 32.0 if (deg % 36 == 0) else 35.5
        sw = 1.6 if (deg % 36 == 0) else 1.0
        ticks.append(
            f'<line x1="{80 + r_in * math.cos(rad):.1f}" y1="{70 + r_in * math.sin(rad):.1f}" '
            f'x2="{80 + r_out * math.cos(rad):.1f}" y2="{70 + r_out * math.sin(rad):.1f}" stroke="{st.ink}" stroke-width="{sw}"/>'
        )
    return f"""
  {_drafting_crosshair(80, 70, 62, st)}
  <circle cx="80" cy="70" r="50" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.3"/>
  <circle cx="80" cy="70" r="44" fill="{st.tint1}" stroke="{st.mid}" stroke-width="1.2"/>
  <circle cx="80" cy="70" r="39" fill="{st.paper}" stroke="{st.hatch}" stroke-width="0.9"/>
  {"".join(ticks)}
  <!-- Active Crimson Calibration Needle -->
  <polygon points="80,70 76,68 99,36 83,72" fill="{nd}" stroke="{st.ink}" stroke-width="1.0"/>
  <circle cx="80" cy="70" r="6" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <circle cx="80" cy="70" r="2.2" fill="{nd}"/>
  <rect x="64" y="92" width="32" height="10" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.1"/>"""


def _motif_vernier_caliper(st: PenStyle, accent: bool = False) -> str:
    """Drafting precision vernier caliper with fine graduated scale ticks."""
    hi = st.acc if accent else st.ink
    ticks = "".join(
        f'<line x1="{46 + i * 8}" y1="54" x2="{46 + i * 8}" y2="{62 if i % 2 == 0 else 59}" stroke="{st.ink}" stroke-width="1.0"/>'
        for i in range(12)
    )
    return f"""
  <g transform="rotate(-18 80 70)">
    <!-- Main graduated beam -->
    <rect x="18" y="54" width="128" height="14" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
    {ticks}
    <!-- Fixed jaw -->
    <polygon points="18,54 36,54 36,96 24,86 18,68" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
    <polygon points="18,54 30,54 24,34 18,40" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.6"/>
    <!-- Sliding vernier carriage -->
    <rect x="52" y="50" width="32" height="22" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.8"/>
    <polygon points="52,72 68,72 58,96 52,88" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
    <circle cx="68" cy="46" r="4.5" fill="{hi}"/>
  </g>"""


def _motif_balance_pan_tool(st: PenStyle, accent: bool = True) -> str:
    """Compact mechanical two-pan precision laboratory scale."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="26" y="106" width="108" height="14" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.9"/>
  {_hatch_horizontal(30, 108, 100, 10, 4.0, st)}
  <rect x="73" y="42" width="14" height="64" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <polygon points="80,32 72,46 88,46" fill="{hi}" stroke="{st.ink}" stroke-width="1.3"/>
  <!-- Crossbeam -->
  <line x1="28" y1="54" x2="132" y2="44" stroke="{st.ink}" stroke-width="2.4"/>
  <!-- Left pan -->
  <line x1="34" y1="54" x2="34" y2="82" stroke="{st.ink}" stroke-width="1.6"/>
  <path d="M 16 82 Q 34 94 52 82 Z" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.7"/>
  <!-- Right pan -->
  <line x1="126" y1="45" x2="126" y2="73" stroke="{st.ink}" stroke-width="1.6"/>
  <path d="M 108 73 Q 126 85 144 73 Z" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.7"/>"""


def _motif_microscope(st: PenStyle, accent: bool = True) -> str:
    """Scientific optical laboratory microscope in technical pen-and-ink line art."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="30" y="114" width="100" height="12" fill="{st.tint2}" stroke="{st.ink}" stroke-width="2.0"/>
  <path d="M 96 114 C 122 102, 122 52, 92 42" fill="none" stroke="{st.ink}" stroke-width="6.5"/>
  <path d="M 96 114 C 122 102, 122 52, 92 42" fill="none" stroke="{st.paper}" stroke-width="2.8"/>
  <!-- Optical barrel -->
  <g transform="rotate(24 74 52)">
    <rect x="64" y="16" width="20" height="58" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.9"/>
    {_hatch_horizontal(76, 18, 6, 54, 5, st)}
    <rect x="61" y="12" width="26" height="8" fill="{st.ink}"/>
    <rect x="68" y="74" width="12" height="10" fill="{hi}"/>
  </g>
  <!-- Specimen stage & mirror -->
  <rect x="36" y="88" width="54" height="7" fill="{st.ink}"/>
  <rect x="48" y="83" width="28" height="5" fill="{st.acc_tint if accent else st.tint1}" stroke="{hi}" stroke-width="1.2"/>
  <circle cx="104" cy="76" r="8" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <circle cx="104" cy="76" r="3" fill="{hi}"/>"""


def _motif_flask_beaker(st: PenStyle, accent: bool = True) -> str:
    """Graduated laboratory Erlenmeyer flask & volumetric cylinder."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Erlenmeyer Flask -->
  <polygon points="50,22 72,22 72,52 100,116 22,116 50,52" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <polygon points="34,88 88,88 98,114 24,114" fill="{st.acc_tint if accent else st.tint1}" stroke="{hi}" stroke-width="1.4"/>
  <rect x="46" y="18" width="30" height="6" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.5"/>
  <line x1="56" y1="68" x2="66" y2="68" stroke="{st.mid}" stroke-width="1.2"/>
  <line x1="52" y1="80" x2="64" y2="80" stroke="{st.mid}" stroke-width="1.2"/>
  <circle cx="52" cy="100" r="3.5" fill="{hi}"/>
  <circle cx="68" cy="104" r="2.5" fill="{hi}"/>
  <!-- Volumetric Cylinder -->
  <rect x="108" y="34" width="28" height="82" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="109" y="68" width="26" height="47" fill="{st.tint1}"/>
  {_hatch_horizontal(126, 36, 8, 78, 6, st)}
  <line x1="104" y1="116" x2="140" y2="116" stroke="{st.ink}" stroke-width="2.2"/>"""


def _motif_factory_stack(st: PenStyle, accent: bool = True) -> str:
    """Architectural industrial smokestack cylinder with inspection catwalks, ladder & inline sensor probe."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Vertical drafting centerline -->
  <line x1="62" y1="8" x2="62" y2="136" stroke="{st.hatch}" stroke-width="0.9" stroke-dasharray="4 3"/>
  <!-- Tapered cylindrical stack with right-side pen hatching -->
  <polygon points="44,24 80,24 88,128 36,128" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <polygon points="68,24 80,24 88,128 72,128" fill="{st.tint1}"/>
  {_hatch_horizontal(70, 28, 12, 96, 4.8, st)}
  <!-- Top rim ellipse -->
  <ellipse cx="62" cy="24" rx="18" ry="6" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.8"/>
  <ellipse cx="62" cy="24" rx="12" ry="3.5" fill="{st.paper}" stroke="{st.mid}" stroke-width="1.1"/>
  <!-- Upper & Lower Maintenance Catwalk Rings -->
  <rect x="38" y="36" width="48" height="7" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="32" y="88" width="60" height="8" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.5"/>
  <!-- Vertical steel ladder -->
  <line x1="48" y1="36" x2="42" y2="128" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="53" y1="36" x2="47" y2="128" stroke="{st.ink}" stroke-width="1.2"/>
  {_hatch_horizontal(44, 40, 7, 84, 6.5, st)}
  <!-- Inline Continuous Emissions Sensor Probe Collar -->
  <rect x="78" y="54" width="16" height="20" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <polygon points="94,59 124,52 126,57 94,68" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.7"/>
  <circle cx="126" cy="54" r="4.5" fill="{hi}"/>
  <path d="M 94 70 Q 108 82 110 62" fill="none" stroke="{st.ink}" stroke-width="1.3"/>
  <line x1="22" y1="128" x2="104" y2="128" stroke="{st.ink}" stroke-width="2.0"/>"""


def _motif_power_grid(st: PenStyle, accent: bool = True) -> str:
    """High-voltage transmission pylon & substation bus in crisp architectural truss line art."""
    hi = st.acc if accent else st.ink
    return f"""
  <polygon points="80,14 54,124 106,124" fill="{st.tint1}" stroke="{st.ink}" stroke-width="2.0"/>
  <!-- Cross-arms -->
  <line x1="34" y1="38" x2="126" y2="38" stroke="{st.ink}" stroke-width="2.4"/>
  <line x1="24" y1="64" x2="136" y2="64" stroke="{st.ink}" stroke-width="2.4"/>
  <!-- Internal truss X-bracing -->
  <line x1="68" y1="64" x2="98" y2="94" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="92" y1="64" x2="62" y2="94" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="62" y1="94" x2="106" y2="124" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="98" y1="94" x2="54" y2="124" stroke="{st.mid}" stroke-width="1.3"/>
  <!-- Insulators & catenary power lines -->
  <circle cx="34" cy="44" r="3.5" fill="{hi}"/>
  <circle cx="126" cy="44" r="3.5" fill="{hi}"/>
  <circle cx="24" cy="70" r="3.5" fill="{st.ink}"/>
  <circle cx="136" cy="70" r="3.5" fill="{st.ink}"/>
  <path d="M 8 52 Q 21 58 34 44" fill="none" stroke="{st.hatch}" stroke-width="1.2"/>
  <path d="M 126 44 Q 140 58 154 52" fill="none" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="20" y1="124" x2="140" y2="124" stroke="{st.ink}" stroke-width="2.0"/>"""


def _motif_battery_pack(st: PenStyle, accent: bool = True) -> str:
    """Modular traction battery pack with isometric cells & charge-level indicator."""
    hi = st.acc if accent else st.ink
    cells = "".join(
        f'<rect x="{30 + i * 25}" y="46" width="19" height="58" fill="{st.acc_tint if (accent and i == 3) else st.tint1}" stroke="{hi if (accent and i == 3) else st.ink}" stroke-width="1.4"/>'
        for i in range(4)
    )
    return f"""
  <rect x="20" y="34" width="116" height="82" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.2"/>
  <rect x="136" y="58" width="10" height="34" fill="{st.ink}"/>
  <rect x="34" y="24" width="22" height="10" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="100" y="24" width="22" height="10" fill="{hi}" stroke="{st.ink}" stroke-width="1.6"/>
  {cells}
  <polygon points="82,52 68,78 80,78 74,98 94,70 81,70" fill="{hi}"/>"""


def _motif_transit_bus(st: PenStyle, accent: bool = True) -> str:
    """Architectural orthographic side-elevation electric transit bus with roof battery unit."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Roof traction battery pod -->
  <rect x="44" y="34" width="76" height="11" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="102" y="36" width="14" height="7" fill="{hi}"/>
  <!-- Bus body shell -->
  <rect x="16" y="45" width="128" height="58" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.1"/>
  <rect x="16" y="84" width="128" height="19" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <!-- Panorama windows -->
  <rect x="24" y="53" width="24" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="54" y="53" width="26" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="86" y="53" width="26" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="118" y="53" width="20" height="24" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.4"/>
  <!-- Wheels & roadway baseline -->
  <circle cx="44" cy="103" r="14" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.2"/>
  <circle cx="44" cy="103" r="6" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.4"/>
  <circle cx="116" cy="103" r="14" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.2"/>
  <circle cx="116" cy="103" r="6" fill="{hi}" stroke="{st.ink}" stroke-width="1.4"/>
  <line x1="8" y1="117" x2="152" y2="117" stroke="{st.ink}" stroke-width="2.0"/>"""


def _motif_solar_wind(st: PenStyle, accent: bool = True) -> str:
    """Clean-energy turbine & angled photovoltaic array in technical elevation."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Wind turbine mast & 3 blades -->
  <polygon points="52,50 56,50 60,122 48,122" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
  <polygon points="54,48 51,12 57,16" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.6"/>
  <polygon points="54,48 22,64 26,56" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.6"/>
  <polygon points="54,48 84,68 76,72" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.6"/>
  <circle cx="54" cy="48" r="5" fill="{hi}" stroke="{st.ink}" stroke-width="1.4"/>
  <!-- Angled Solar PV Panel -->
  <polygon points="82,84 142,72 150,104 90,114" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <line x1="102" y1="80" x2="110" y2="111" stroke="{st.mid}" stroke-width="1.1"/>
  <line x1="122" y1="76" x2="130" y2="107" stroke="{st.mid}" stroke-width="1.1"/>
  <line x1="86" y1="98" x2="146" y2="87" stroke="{st.mid}" stroke-width="1.1"/>
  <line x1="116" y1="109" x2="116" y2="122" stroke="{st.ink}" stroke-width="2.0"/>
  <line x1="16" y1="122" x2="152" y2="122" stroke="{st.ink}" stroke-width="2.0"/>"""


def _motif_supply_ship(st: PenStyle, accent: bool = True) -> str:
    """Maritime container freight vessel with modular cargo stacks."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Container stacks -->
  <rect x="34" y="64" width="24" height="16" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="58" y="64" width="24" height="16" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="82" y="64" width="24" height="16" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="46" y="48" width="24" height="16" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="70" y="48" width="24" height="16" fill="{hi}" stroke="{st.ink}" stroke-width="1.4"/>
  <!-- Bridge superstructure -->
  <rect x="108" y="34" width="20" height="46" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="112" y="42" width="12" height="8" fill="{st.ink}"/>
  <!-- Hull -->
  <polygon points="14,80 144,80 132,108 26,108" fill="{st.tint2}" stroke="{st.ink}" stroke-width="2.0"/>
  {_hatch_horizontal(30, 88, 96, 16, 4.5, st)}
  <path d="M 10 116 Q 34 110 58 116 T 106 116 T 150 116" fill="none" stroke="{st.ink}" stroke-width="1.6"/>"""


def _motif_corpus_stack_funnel(st: PenStyle, accent: bool = True) -> str:
    """Stacked corporate reports feeding a precision screening funnel into candidate output bars."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="10" y="20" width="48" height="80" fill="{st.tint1}" stroke="{st.hatch}" stroke-width="1.2"/>
  <rect x="18" y="26" width="48" height="80" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.4"/>
  <rect x="26" y="32" width="48" height="80" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="33" y="42" width="28" height="6" fill="{st.ink}"/>
  <line x1="33" y1="56" x2="66" y2="56" stroke="{st.hatch}" stroke-width="1.2"/>
  <rect x="33" y="64" width="34" height="10" fill="{st.acc_tint if accent else st.tint2}" stroke="{hi}" stroke-width="1.3"/>
  <line x1="33" y1="84" x2="64" y2="84" stroke="{st.hatch}" stroke-width="1.2"/>
  <line x1="33" y1="94" x2="58" y2="94" stroke="{st.hatch}" stroke-width="1.2"/>
  <!-- Funnel -->
  <polygon points="84,36 118,36 108,70 108,96 94,96 94,70" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
  {_hatch_horizontal(96, 72, 10, 20, 4.5, st)}
  <line x1="74" y1="69" x2="90" y2="69" stroke="{hi}" stroke-width="1.8" stroke-dasharray="3 2"/>
  <!-- Screened bars -->
  <rect x="124" y="40" width="28" height="8" fill="{st.ink}"/>
  <rect x="124" y="56" width="28" height="8" fill="{hi}"/>
  <rect x="124" y="72" width="22" height="8" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.1"/>
  <rect x="124" y="88" width="25" height="8" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.1"/>"""


def _motif_embedding_tree(st: PenStyle, accent: bool = True) -> str:
    """Vector embedding scatter plane paired with an orthogonal GBDT decision tree."""
    hi = st.acc if accent else st.ink
    return f"""
  <line x1="10" y1="108" x2="76" y2="108" stroke="{st.ink}" stroke-width="1.7"/>
  <line x1="10" y1="24" x2="10" y2="108" stroke="{st.ink}" stroke-width="1.7"/>
  <path d="M 16 102 Q 44 72 72 28" fill="none" stroke="{hi}" stroke-width="1.7" stroke-dasharray="4 3"/>
  <circle cx="24" cy="44" r="3.8" fill="{st.ink}"/>
  <circle cx="36" cy="58" r="3.8" fill="{st.ink}"/>
  <circle cx="28" cy="72" r="3.8" fill="{st.ink}"/>
  <circle cx="44" cy="40" r="3.8" fill="{st.ink}"/>
  <circle cx="52" cy="84" r="4.2" fill="{hi}"/>
  <circle cx="64" cy="70" r="4.2" fill="{hi}"/>
  <circle cx="62" cy="94" r="4.2" fill="{hi}"/>
  <!-- Orthogonal GBDT Tree -->
  <line x1="118" y1="30" x2="98" y2="66" stroke="{st.ink}" stroke-width="1.6"/>
  <line x1="118" y1="30" x2="138" y2="66" stroke="{st.ink}" stroke-width="1.6"/>
  <line x1="98" y1="66" x2="88" y2="102" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="98" y1="66" x2="108" y2="102" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="138" y1="66" x2="128" y2="102" stroke="{st.mid}" stroke-width="1.3"/>
  <line x1="138" y1="66" x2="148" y2="102" stroke="{hi}" stroke-width="2.1"/>
  <rect x="110" y="22" width="16" height="14" fill="{st.ink}"/>
  <rect x="90" y="59" width="16" height="14" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.3"/>
  <rect x="130" y="59" width="16" height="14" fill="{st.ink}"/>
  <circle cx="88" cy="104" r="5.5" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.3"/>
  <circle cx="108" cy="104" r="5.5" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.3"/>
  <circle cx="128" cy="104" r="5.5" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.3"/>
  <circle cx="148" cy="104" r="6.5" fill="{hi}"/>"""


def _motif_probability_schema_gate(st: PenStyle, accent: bool = True) -> str:
    """Bimodal score density with shaded borderline band routing to a structured schema card."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="26" y="28" width="42" height="78" fill="{st.acc_tint if accent else st.tint1}"/>
  <line x1="26" y1="28" x2="26" y2="106" stroke="{hi}" stroke-width="1.3" stroke-dasharray="3 2"/>
  <line x1="68" y1="28" x2="68" y2="106" stroke="{hi}" stroke-width="1.3" stroke-dasharray="3 2"/>
  <path d="M 8 104 C 16 104, 18 34, 27 34 C 37 34, 40 86, 48 86 C 57 86, 62 36, 72 36 C 78 36, 80 104, 86 104" fill="none" stroke="{st.ink}" stroke-width="2.1"/>
  <line x1="6" y1="106" x2="88" y2="106" stroke="{st.ink}" stroke-width="1.6"/>
  <line x1="72" y1="68" x2="96" y2="68" stroke="{hi}" stroke-width="1.9"/>
  <polygon points="102,68 94,64 94,72" fill="{hi}"/>
  <rect x="104" y="22" width="48" height="90" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.9"/>
  <rect x="104" y="22" width="48" height="16" fill="{st.ink}"/>
  <rect x="111" y="48" width="9" height="9" fill="{hi}"/>
  <line x1="125" y1="52.5" x2="145" y2="52.5" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="111" y="68" width="9" height="9" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="125" y1="72.5" x2="142" y2="72.5" stroke="{st.mid}" stroke-width="1.4"/>
  <rect x="111" y="88" width="9" height="9" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.2"/>
  <line x1="125" y1="92.5" x2="140" y2="92.5" stroke="{st.mid}" stroke-width="1.4"/>"""


def _motif_calibrated_sieve(st: PenStyle, accent: bool = True) -> str:
    """Three-tier calibrated horizontal funnel bars highlighting the conservative focal share."""
    hi = st.acc if accent else st.ink
    return f"""
  <line x1="16" y1="18" x2="16" y2="120" stroke="{st.ink}" stroke-width="2.0"/>
  <rect x="16" y="26" width="130" height="22" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.5"/>
  {_hatch_diag(18, 28, 126, 18, 8, st)}
  <line x1="146" y1="48" x2="86" y2="60" stroke="{st.mid}" stroke-width="1.2" stroke-dasharray="3 2"/>
  <rect x="16" y="60" width="70" height="22" fill="{st.ink}"/>
  <line x1="86" y1="82" x2="48" y2="94" stroke="{hi}" stroke-width="1.4" stroke-dasharray="3 2"/>
  <rect x="16" y="94" width="32" height="22" fill="{hi}"/>
  <circle cx="62" cy="105" r="4.5" fill="{hi}"/>
  <line x1="70" y1="105" x2="146" y2="105" stroke="{hi}" stroke-width="1.5" stroke-dasharray="4 3"/>"""


def _motif_server_database(st: PenStyle, accent: bool = True) -> str:
    """Cylindrical database stack with architectural shading & active sync indicator."""
    hi = st.acc if accent else st.ink
    return f"""
  <path d="M 34 34 L 34 106 A 46 14 0 0 0 126 106 L 126 34 Z" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  {_hatch_horizontal(100, 42, 22, 66, 5, st)}
  <ellipse cx="80" cy="34" rx="46" ry="14" fill="{st.tint2}" stroke="{st.ink}" stroke-width="2.0"/>
  <path d="M 34 58 A 46 14 0 0 0 126 58" fill="none" stroke="{st.ink}" stroke-width="1.6"/>
  <path d="M 34 82 A 46 14 0 0 0 126 82" fill="none" stroke="{st.ink}" stroke-width="1.6"/>
  <circle cx="52" cy="49" r="3.5" fill="{st.ink}"/>
  <circle cx="52" cy="73" r="3.5" fill="{st.ink}"/>
  <circle cx="52" cy="97" r="4.2" fill="{hi}"/>"""


def _motif_network_mesh(st: PenStyle, accent: bool = True) -> str:
    """Orthogonal multi-node institutional / supply-chain graph with focal hub."""
    hi = st.acc if accent else st.ink
    return f"""
  <line x1="30" y1="34" x2="80" y2="70" stroke="{st.mid}" stroke-width="1.6"/>
  <line x1="30" y1="106" x2="80" y2="70" stroke="{st.mid}" stroke-width="1.6"/>
  <line x1="80" y1="70" x2="130" y2="34" stroke="{st.ink}" stroke-width="1.8"/>
  <line x1="80" y1="70" x2="130" y2="106" stroke="{hi}" stroke-width="2.1"/>
  <line x1="30" y1="34" x2="30" y2="106" stroke="{st.hatch}" stroke-width="1.2" stroke-dasharray="3 2"/>
  <rect x="18" y="22" width="24" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
  <rect x="18" y="94" width="24" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
  <circle cx="80" cy="70" r="21" fill="{st.paper}" stroke="{hi}" stroke-width="2.3"/>
  <circle cx="80" cy="70" r="8" fill="{hi}"/>
  <rect x="118" y="22" width="24" height="24" fill="{st.ink}"/>
  <rect x="118" y="94" width="24" height="24" fill="{hi}"/>"""


def _motif_policy_shock_chart(st: PenStyle, accent: bool = True) -> str:
    """Difference-in-differences policy shock schematic with pre-trend parity & post-policy divergence."""
    hi = st.acc if accent else st.ink
    return f"""
  <line x1="16" y1="112" x2="146" y2="112" stroke="{st.ink}" stroke-width="1.8"/>
  <line x1="16" y1="22" x2="16" y2="112" stroke="{st.ink}" stroke-width="1.8"/>
  <line x1="76" y1="22" x2="76" y2="112" stroke="{hi}" stroke-width="1.6" stroke-dasharray="4 3"/>
  <polygon points="76,74 110,48 142,30 142,56 110,68 76,82" fill="{st.acc_tint if accent else st.tint1}"/>
  <polyline points="22,82 48,80 76,78 110,76 142,74" fill="none" stroke="{st.mid}" stroke-width="1.8" stroke-dasharray="4 3"/>
  <polyline points="22,80 48,78 76,76 110,56 142,42" fill="none" stroke="{hi}" stroke-width="2.5"/>
  <circle cx="76" cy="76" r="4.5" fill="{st.ink}"/>
  <circle cx="142" cy="42" r="5" fill="{hi}"/>"""


def _motif_market_ledger(st: PenStyle, accent: bool = True) -> str:
    """Capital market valuation candlestick/bar ledger sheet."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="18" y="18" width="124" height="104" fill="{st.paper}" stroke="{st.ink}" stroke-width="2.0"/>
  <rect x="18" y="18" width="124" height="18" fill="{st.ink}"/>
  <line x1="30" y1="106" x2="130" y2="106" stroke="{st.ink}" stroke-width="1.6"/>
  <rect x="34" y="76" width="16" height="30" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.3"/>
  <rect x="58" y="64" width="16" height="42" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.3"/>
  <rect x="82" y="82" width="16" height="24" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.3"/>
  <rect x="106" y="48" width="16" height="58" fill="{hi}"/>
  <polyline points="42,70 66,58 90,74 114,42" fill="none" stroke="{st.ink}" stroke-width="1.6" stroke-dasharray="3 2"/>"""


def _motif_urban_skyline(st: PenStyle, accent: bool = True) -> str:
    """Architectural city-panel elevation representing municipal/regional cross-sections."""
    hi = st.acc if accent else st.ink
    return f"""
  <rect x="20" y="62" width="28" height="56" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.7"/>
  <rect x="48" y="30" width="34" height="88" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.9"/>
  {_hatch_horizontal(68, 34, 10, 80, 6, st)}
  <rect x="82" y="48" width="30" height="70" fill="{st.acc_tint if accent else st.tint1}" stroke="{hi}" stroke-width="1.8"/>
  <rect x="112" y="72" width="28" height="46" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.7"/>
  <line x1="10" y1="118" x2="150" y2="118" stroke="{st.ink}" stroke-width="2.2"/>"""


def _motif_human_cohort(st: PenStyle, accent: bool = True) -> str:
    """Minimal geometric cohort silhouette group (control vs. focal treated individual)."""
    hi = st.acc if accent else st.ink
    return f"""
  <!-- Left peer -->
  <circle cx="42" cy="44" r="13" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <path d="M 22 108 C 22 76, 62 76, 62 108 Z" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <!-- Right peer -->
  <circle cx="118" cy="44" r="13" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <path d="M 98 108 C 98 76, 138 76, 138 108 Z" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <!-- Center focal individual -->
  <circle cx="80" cy="36" r="15" fill="{st.paper}" stroke="{hi}" stroke-width="2.2"/>
  <path d="M 56 114 C 56 76, 104 76, 104 114 Z" fill="{st.acc_tint if accent else st.tint2}" stroke="{hi}" stroke-width="2.2"/>"""


MOTIF_REGISTRY: Dict[str, Callable[[PenStyle, bool], str]] = {
    "document_book": _motif_document_book,
    "report_page": _motif_report_page,
    "archive_folder": _motif_archive_folder,
    "certificate_seal": _motif_certificate_seal,
    "audit_clipboard": _motif_audit_clipboard,
    "statute_pillars": _motif_statute_pillars,
    "magnifier": _motif_magnifier,
    "dial_gauge": _motif_dial_gauge,
    "vernier_caliper": _motif_vernier_caliper,
    "balance_pan_tool": _motif_balance_pan_tool,
    "microscope": _motif_microscope,
    "flask_beaker": _motif_flask_beaker,
    "factory_stack": _motif_factory_stack,
    "power_grid": _motif_power_grid,
    "battery_pack": _motif_battery_pack,
    "transit_bus": _motif_transit_bus,
    "solar_wind": _motif_solar_wind,
    "supply_ship": _motif_supply_ship,
    "corpus_stack_funnel": _motif_corpus_stack_funnel,
    "embedding_tree": _motif_embedding_tree,
    "probability_schema_gate": _motif_probability_schema_gate,
    "calibrated_sieve": _motif_calibrated_sieve,
    "server_database": _motif_server_database,
    "network_mesh": _motif_network_mesh,
    "policy_shock_chart": _motif_policy_shock_chart,
    "market_ledger": _motif_market_ledger,
    "urban_skyline": _motif_urban_skyline,
    "human_cohort": _motif_human_cohort,
}

VALID_MOTIFS: Set[str] = set(MOTIF_REGISTRY.keys())
PEN_AND_INK_SCENES: Set[str] = {
    "cover_duet",
    "split_flow",
    "trio_chain",
    "balance_scale",
    "stage_vignette",
    "hub_orbit",
}
VALID_SCENES: Set[str] = PEN_AND_INK_SCENES | GENERATIVE_ART_SCENES


def _place_motif(name: str, x: float, y: float, scale: float, st: PenStyle, accent: bool = False) -> str:
    fn = MOTIF_REGISTRY.get(str(name or "").strip().lower(), _motif_report_page)
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.3f})">{fn(st, accent)}</g>'


def _connector_svg(x1: float, y1: float, x2: float, y2: float, kind: str, st: PenStyle) -> str:
    k = str(kind or "dotted_line").lower()
    dash = ' stroke-dasharray="5 4"' if "dotted" in k or "dashed" in k else ""
    col = st.acc if "accent" in k else st.ink
    out = [f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2 - (8 if "arrow" in k else 0):.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="1.8"{dash}/>']
    if "arrow" in k:
        out.append(f'<polygon points="{x2:.1f},{y2:.1f} {x2 - 9:.1f},{y2 - 5:.1f} {x2 - 9:.1f},{y2 + 5:.1f}" fill="{col}"/>')
    return "".join(out)


# =============================================================================
# 6 COMPOSITIONAL EDITORIAL SCENE SOLVERS
# =============================================================================

def render_illustration_spec(
    spec: Dict[str, Any],
    vs: VisualSystem,
    w: int = 460,
    h: int = 168,
    default_art_style: str = "",
) -> str:
    """
    Compile a declarative `illustration_spec` JSON object into either:
      - High-Craft Generative Editorial Art / FMCG Kinetic Posters (`bauhaus_gallery`,
        `fmcg_pop_kinetic`, `editorial_risograph`, `topo_guilloche`), OR
      - Architectural Pen-and-Ink Technical Schematics (`pen_and_ink` legacy scenes).
    100% pure Python, single-palette locked, zero gradients, zero shadows, zero embedded text.
    """
    scene = str(spec.get("scene") or "stage_vignette").strip().lower()
    eff_style = str(spec.get("art_style") or default_art_style or "").strip().lower()
    if scene in GENERATIVE_ART_SCENES or eff_style in GENERATIVE_ART_STYLES:
        return render_generative_art(spec, vs, w=w, h=h, default_art_style=eff_style or "bauhaus_gallery")

    st = PenStyle.from_vs(vs)
    alt = _esc(spec.get("alt_text") or f"Architectural editorial illustration ({scene})")

    if scene == "cover_duet":
        # Vertical 460x594 museum-grade architectural cover plate with blueprint drafting lines
        vw, vh = 460, 594
        top_m = str(spec.get("top_motif") or (spec.get("top") or {}).get("motif") or "document_book")
        top_c = str(spec.get("top_companion") or (spec.get("top") or {}).get("companion") or "magnifier")
        bot_m = str(spec.get("bottom_motif") or (spec.get("bottom") or {}).get("motif") or "factory_stack")
        bot_c = str(spec.get("bottom_companion") or (spec.get("bottom") or {}).get("companion") or "dial_gauge")
        bot_s = str(spec.get("bottom_secondary") or (spec.get("bottom") or {}).get("secondary") or "balance_pan_tool")
        body = f"""
  <!-- Crisp Architectural Blueprint Drafting Lines (zero text, pure geometric calibration) -->
  <polyline points="268,94 358,94 358,246" fill="none" stroke="{st.hatch}" stroke-width="1.15" stroke-dasharray="4 3"/>
  {_drafting_crosshair(358, 94, 14, st)}
  <polyline points="54,284 54,484 128,484" fill="none" stroke="{st.hatch}" stroke-width="1.15" stroke-dasharray="4 3"/>
  {_drafting_crosshair(54, 484, 14, st)}
  <line x1="22" y1="274" x2="438" y2="274" stroke="{st.tint2}" stroke-width="1.0"/>
  <circle cx="268" cy="94" r="2.8" fill="{st.hatch}"/>
  <circle cx="358" cy="246" r="2.8" fill="{st.hatch}"/>
  <circle cx="54" cy="284" r="2.8" fill="{st.hatch}"/>

  <!-- UPPER ARCHITECTURAL VIGNETTE (Zero overlap between main subject & companion lens) -->
  {_place_motif(top_m, 14, 24, 1.66, st, accent=True)}
  {_place_motif(top_c, 286, 98, 0.94, st, accent=False)}

  <!-- LOWER ARCHITECTURAL VIGNETTE (Asymmetric industrial-metrology triad) -->
  {_place_motif(bot_m, 46, 314, 1.76, st, accent=False)}
  <!-- Dashed sensor conduits from lower-left apparatus to dial gauge & secondary tool -->
  <polyline points="266,408 286,408 286,348 308,348" fill="none" stroke="{st.hatch}" stroke-width="1.25" stroke-dasharray="4 3"/>
  <polyline points="248,478 286,478 304,506" fill="none" stroke="{st.hatch}" stroke-width="1.25" stroke-dasharray="4 3"/>
  {_place_motif(bot_c, 294, 282, 0.98, st, accent=True)}
  {_place_motif(bot_s, 290, 444, 0.98, st, accent=False)}"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if scene == "split_flow":
        vw, vh = 480, 176
        lm = str(spec.get("left_motif") or (spec.get("left") or {}).get("motif") or "report_page")
        rm = str(spec.get("right_motif") or (spec.get("right") or {}).get("motif") or "archive_folder")
        cm = str(spec.get("center_motif") or (spec.get("center") or {}).get("motif") or "")
        conn = str(spec.get("connector") or "dotted_line")
        l_acc = bool((spec.get("left") or {}).get("focal", False))
        r_acc = bool((spec.get("right") or {}).get("focal", not bool(cm)))
        parts = [
            _place_motif(lm, 22, 16, 1.04, st, accent=l_acc),
            _place_motif(rm, 294, 16, 1.04, st, accent=r_acc),
        ]
        if cm:
            parts.append(_connector_svg(184, 88, 206, 88, conn, st))
            parts.append(_place_motif(cm, 198, 40, 0.64, st, accent=True))
            parts.append(_connector_svg(280, 88, 302, 88, conn, st))
        else:
            parts.append(_connector_svg(184, 88, 296, 88, conn, st))
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{"".join(parts)}</svg>'

    if scene == "trio_chain":
        vw, vh = 480, 176
        nodes = list(spec.get("nodes") or [])
        if len(nodes) < 3:
            nodes = [
                {"motif": spec.get("left_motif") or "factory_stack"},
                {"motif": spec.get("center_motif") or "dial_gauge", "focal": True},
                {"motif": spec.get("right_motif") or "balance_pan_tool"},
            ]
        conn = str(spec.get("connector") or "dotted_line")
        xs = (14.0, 178.0, 340.0)
        parts = []
        for idx, nd in enumerate(nodes[:3]):
            m_name = nd.get("motif") if isinstance(nd, dict) else str(nd)
            is_f = bool(nd.get("focal", idx == 1)) if isinstance(nd, dict) else (idx == 1)
            parts.append(_place_motif(m_name, xs[idx], 22, 0.88, st, accent=is_f))
        parts.append(_connector_svg(152, 88, 182, 88, conn, st))
        parts.append(_connector_svg(314, 88, 344, 88, conn, st))
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{"".join(parts)}</svg>'

    if scene == "balance_scale":
        vw, vh = 320, 224
        lm = str(spec.get("left_motif") or "certificate_seal")
        rm = str(spec.get("right_motif") or "factory_stack")
        tilt = str(spec.get("tilt") or "right_heavier").lower()
        ly, ry = (64.0, 42.0) if tilt == "left_heavier" else ((52.0, 52.0) if tilt == "balanced" else (42.0, 64.0))
        l_pan_y, r_pan_y = ly + 86.0, ry + 86.0
        body = f"""
  <!-- Pedestal & Precision Analytical Column -->
  <line x1="22" y1="210" x2="298" y2="210" stroke="{st.ink}" stroke-width="2.0"/>
  <rect x="64" y="200" width="192" height="10" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.8"/>
  <rect x="148" y="60" width="24" height="140" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.9"/>
  {_hatch_horizontal(161, 64, 9, 132, 6, st)}
  <rect x="138" y="184" width="44" height="16" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.6"/>
  <!-- Beam & Restrained Crimson Fulcrum -->
  <polygon points="50,{ly:.1f} 270,{ry:.1f} 270,{ry + 9:.1f} 50,{ly + 9:.1f}" fill="{st.tint1}" stroke="{st.ink}" stroke-width="2.0"/>
  <polygon points="160,32 146,62 174,62" fill="{st.acc}" stroke="{st.ink}" stroke-width="1.6"/>
  <circle cx="160" cy="50" r="5" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.6"/>
  <!-- Left Precision Stirrup Cradle + Motif (zero string crossing over motif!) -->
  <line x1="60" y1="{ly + 8:.1f}" x2="60" y2="{ly + 20:.1f}" stroke="{st.ink}" stroke-width="1.7"/>
  <path d="M 16 {l_pan_y:.1f} C 16 {ly + 18:.1f}, 104 {ly + 18:.1f}, 104 {l_pan_y:.1f}" fill="none" stroke="{st.mid}" stroke-width="1.45"/>
  <path d="M 12 {l_pan_y:.1f} Q 60 {l_pan_y + 15:.1f} 108 {l_pan_y:.1f} Z" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.8"/>
  {_place_motif(lm, 23, l_pan_y - 64, 0.46, st, accent=False)}
  <!-- Right Precision Stirrup Cradle + Motif -->
  <line x1="260" y1="{ry + 8:.1f}" x2="260" y2="{ry + 20:.1f}" stroke="{st.ink}" stroke-width="1.7"/>
  <path d="M 216 {r_pan_y:.1f} C 216 {ry + 18:.1f}, 304 {ry + 18:.1f}, 304 {r_pan_y:.1f}" fill="none" stroke="{st.mid}" stroke-width="1.45"/>
  <path d="M 212 {r_pan_y:.1f} Q 260 {r_pan_y + 15:.1f} 308 {r_pan_y:.1f} Z" fill="{st.tint2}" stroke="{st.ink}" stroke-width="1.8"/>
  {_place_motif(rm, 223, r_pan_y - 64, 0.46, st, accent=False)}"""
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{body}</svg>'

    if scene == "hub_orbit":
        vw, vh = 420, 260
        cm = str(spec.get("center_motif") or "network_mesh")
        sats = list(spec.get("satellites") or ["document_book", "factory_stack", "dial_gauge", "certificate_seal"])[:4]
        coords = [(20, 18), (316, 18), (20, 168), (316, 168)]
        parts = [
            f'<line x1="104" y1="56" x2="174" y2="126" stroke="{st.hatch}" stroke-width="1.4" stroke-dasharray="4 3"/>',
            f'<line x1="316" y1="56" x2="246" y2="126" stroke="{st.hatch}" stroke-width="1.4" stroke-dasharray="4 3"/>',
            f'<line x1="104" y1="204" x2="174" y2="134" stroke="{st.hatch}" stroke-width="1.4" stroke-dasharray="4 3"/>',
            f'<line x1="316" y1="204" x2="246" y2="134" stroke="{st.hatch}" stroke-width="1.4" stroke-dasharray="4 3"/>',
            f'<circle cx="210" cy="130" r="64" fill="{st.tint1}" stroke="{st.ink}" stroke-width="1.6"/>',
            _place_motif(cm, 152, 80, 0.72, st, accent=True),
        ]
        for idx, sm in enumerate(sats):
            sx, sy = coords[idx]
            m_name = sm.get("motif") if isinstance(sm, dict) else str(sm)
            parts.append(f'<rect x="{sx - 4}" y="{sy - 4}" width="88" height="78" fill="{st.paper}" stroke="{st.ink}" stroke-width="1.3"/>')
            parts.append(_place_motif(m_name, sx, sy, 0.50, st, accent=False))
        return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{"".join(parts)}</svg>'

    # Default: stage_vignette (compact 224x148 pipeline stage illustration)
    vw, vh = 224, 148
    m_name = str(spec.get("motif") or "corpus_stack_funnel")
    is_f = bool(spec.get("focal", True))
    body = _place_motif(m_name, 30, 6, 1.02, st, accent=is_f)
    return f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid meet" aria-label="{alt}"><title>{alt}</title>{body}</svg>'


ALLOWED_ILLUSTRATION_KEYS: Set[str] = {
    "art_style",
    "scene",
    "stage",
    "motif",
    "focal",
    "left_motif",
    "right_motif",
    "center_motif",
    "top_motif",
    "top_companion",
    "bottom_motif",
    "bottom_companion",
    "bottom_secondary",
    "left",
    "right",
    "center",
    "top",
    "bottom",
    "nodes",
    "satellites",
    "connector",
    "tilt",
    "alt_text",
}

BANNED_ILLUSTRATION_KEY_HINTS: Dict[str, str] = {
    "text": "ZERO text is allowed inside editorial illustrations (Rule 02/06). Move words into slide titles or bullets.",
    "label": "ZERO text labels inside illustrations. Put captions in slide bullets or module headers.",
    "labels": "ZERO text labels inside illustrations. Put captions in slide bullets or module headers.",
    "color": "Freehand colors are forbidden inside illustration_spec. Palette locks automatically to deck.palette.",
    "colors": "Freehand colors are forbidden inside illustration_spec. Palette locks automatically to deck.palette.",
    "gradient": "Gradients are strictly forbidden. Pure-Python engine uses flat architectural pen-and-ink + hatching.",
    "shadow": "Drop shadows are strictly forbidden.",
    "svg": "Do NOT hand-write raw SVG paths. Select declarative `scene` (6) + `motif` (28) IDs only.",
    "path": "Do NOT hand-write raw SVG paths. Select declarative `scene` (6) + `motif` (28) IDs only.",
}

MOTIF_GROUPS: List[Tuple[str, List[str]]] = [
    ("Documents & Institutions", ["document_book", "report_page", "archive_folder", "certificate_seal", "audit_clipboard", "statute_pillars"]),
    ("Instruments & Auditing", ["magnifier", "dial_gauge", "vernier_caliper", "balance_pan_tool", "microscope", "flask_beaker"]),
    ("Industry, Energy & Move", ["factory_stack", "power_grid", "battery_pack", "transit_bus", "solar_wind", "supply_ship"]),
    ("Data, ML & Quantitative", ["corpus_stack_funnel", "embedding_tree", "probability_schema_gate", "calibrated_sieve", "server_database", "network_mesh"]),
    ("Finance, Policy & Urban", ["policy_shock_chart", "market_ledger", "urban_skyline", "human_cohort"]),
]

VALID_CONNECTORS: Set[str] = {"dotted_line", "solid_line", "arrow", "dotted_arrow", "accent_arrow", "accent_dotted_arrow"}
VALID_TILTS: Set[str] = {"left_heavier", "balanced", "right_heavier"}


def validate_illustration_spec(spec: Any, loc: str) -> List[Tuple[str, str, str]]:
    """Return list of `(code, location, message)` errors for invalid keys, scene, or motif names."""
    errs: List[Tuple[str, str, str]] = []
    if not isinstance(spec, dict):
        return [("SCHEMA-ILLUSTRATION", loc, "`illustration_spec` must be a JSON object.")]
    for k in spec.keys():
        if k not in ALLOWED_ILLUSTRATION_KEYS:
            hint = BANNED_ILLUSTRATION_KEY_HINTS.get(str(k).lower(), f"Allowed keys: {sorted(ALLOWED_ILLUSTRATION_KEYS)}.")
            errs.append(("SCHEMA-ILLUSTRATION-KEY", f"{loc}.{k}", f"Disallowed key '{k}' in illustration_spec. {hint}"))
    scene = str(spec.get("scene") or "stage_vignette").strip().lower()
    if scene not in VALID_SCENES:
        errs.append(("SCHEMA-ILLUSTRATION-SCENE", f"{loc}.scene", f"Unknown scene '{scene}'. Choose from: {sorted(VALID_SCENES)}."))
    if spec.get("art_style") and str(spec["art_style"]).strip().lower() not in ALL_ART_STYLES:
        errs.append(("SCHEMA-ILLUSTRATION-STYLE", f"{loc}.art_style", f"Unknown art_style '{spec['art_style']}'. Choose from: {sorted(ALL_ART_STYLES)}."))
    if spec.get("stage") is not None:
        try:
            st_n = int(spec["stage"])
            if st_n < 1 or st_n > 4:
                raise ValueError()
        except Exception:
            errs.append(("SCHEMA-ILLUSTRATION-STAGE", f"{loc}.stage", f"Invalid stage '{spec['stage']}'. Use integer 1, 2, 3, or 4."))
    if spec.get("connector") and str(spec["connector"]).strip().lower() not in VALID_CONNECTORS:
        errs.append(("SCHEMA-ILLUSTRATION-CONNECTOR", f"{loc}.connector", f"Unknown connector '{spec['connector']}'. Choose from: {sorted(VALID_CONNECTORS)}."))
    if spec.get("tilt") and str(spec["tilt"]).strip().lower() not in VALID_TILTS:
        errs.append(("SCHEMA-ILLUSTRATION-TILT", f"{loc}.tilt", f"Unknown tilt '{spec['tilt']}'. Choose from: {sorted(VALID_TILTS)}."))
    motif_fields: List[Tuple[str, Any]] = []
    for k in ("motif", "left_motif", "right_motif", "center_motif", "top_motif", "top_companion", "bottom_motif", "bottom_companion", "bottom_secondary"):
        if spec.get(k):
            motif_fields.append((f"{loc}.{k}", spec[k]))
    for sub_k in ("left", "right", "center", "top", "bottom"):
        sub = spec.get(sub_k)
        if isinstance(sub, dict):
            for mk in ("motif", "companion", "secondary"):
                if sub.get(mk):
                    motif_fields.append((f"{loc}.{sub_k}.{mk}", sub[mk]))
    for list_k in ("nodes", "satellites"):
        for idx, item in enumerate(spec.get(list_k) or [], start=1):
            val = item.get("motif") if isinstance(item, dict) else item
            if val:
                motif_fields.append((f"{loc}.{list_k}[{idx}]", val))
    for mloc, mval in motif_fields:
        m = str(mval).strip().lower()
        if m not in VALID_MOTIFS:
            errs.append(("SCHEMA-ILLUSTRATION-MOTIF", mloc, f"Unknown motif '{m}'. Choose from: {sorted(VALID_MOTIFS)}."))
    return errs


def format_illustration_catalog_text() -> str:
    """Print an ultra-concise machine/LLM-friendly catalog of Art Directions & Scenes."""
    lines = [
        "=== Pure-Python Generative Editorial Art & FMCG Kinetic Engine (v9.1.0) ===",
        "Zero external image APIs · Zero clipart icons · Zero raw SVG math · Single-palette locked",
        "",
        "4 Generative Art Directions (`deck.art_style` or `--art-style` or `illustration_spec.art_style`):",
        "  1. bauhaus_gallery     — MOMA / Bauhaus constructive geometry, bold arches, op-art line sweeps (default art)",
        "  2. fmcg_pop_kinetic    — High-energy FMCG brand campaign: diagonal slashes, variable-radius halftone waves, kinetic cuts",
        "  3. editorial_risograph — Indie art magazine silkscreen: 2-plate duotone registration offset, stipple screening, cut-paper forms",
        "  4. topo_guilloche      — Nature / Businessweek parametric topographic contour waves & guilloche orbital rings",
        "  (+ pen_and_ink         — Optional architectural pen-and-ink technical schematics across 28 domain motifs)",
        "",
        "6 Generative Poster Scenes (ZERO clipart, work seamlessly across ALL 4 Art Directions):",
        '  1. cover_poster       -> {"scene":"cover_poster"}',
        '  2. contrast_order     -> {"scene":"contrast_order"}',
        '  3. contrast_tension   -> {"scene":"contrast_tension"}',
        '  4. stage_series       -> {"scene":"stage_series","stage":1}  (stages 1, 2, 3, 4 form a continuous 4-poster gallery sequence!)',
        '  5. equilibrium_poster -> {"scene":"equilibrium_poster","tilt":"right_heavier"}  (left_heavier | balanced | right_heavier)',
        '  6. orbital_matrix     -> {"scene":"orbital_matrix"}',
        "",
        f"Legacy Architectural Pen-and-Ink Mode (`art_style: 'pen_and_ink'`, scenes: cover_duet, split_flow, trio_chain, balance_scale, stage_vignette, hub_orbit; {len(VALID_MOTIFS)} motifs):",
    ]
    for grp, ms in MOTIF_GROUPS:
        lines.append(f"  - {grp}: {', '.join(ms)}")
    return "\n".join(lines)


def render_illustration_catalog(out_png: Path, palette_name: str = "oxford_editorial") -> Path:
    """Render a crisp high-DPI visual swatch sheet of all 6 Scenes + all 28 Motifs via Playwright Chrome."""
    import html_to_pptx

    vs = get_visual_system(palette_name, "clean_sans")
    p = vs.palette

    scene_demos: List[Tuple[str, Dict[str, Any], int, int]] = [
        (
            "cover_duet",
            {
                "scene": "cover_duet",
                "top_motif": "document_book",
                "top_companion": "magnifier",
                "bottom_motif": "factory_stack",
                "bottom_companion": "dial_gauge",
                "bottom_secondary": "balance_pan_tool",
            },
            154,
            198,
        ),
        (
            "split_flow",
            {"scene": "split_flow", "left_motif": "report_page", "connector": "dotted_line", "right_motif": "archive_folder"},
            274,
            104,
        ),
        (
            "trio_chain",
            {
                "scene": "trio_chain",
                "nodes": [{"motif": "factory_stack"}, {"motif": "dial_gauge", "focal": True}, {"motif": "balance_pan_tool"}],
                "connector": "dotted_line",
            },
            274,
            104,
        ),
        (
            "balance_scale",
            {"scene": "balance_scale", "left_motif": "certificate_seal", "right_motif": "factory_stack", "tilt": "right_heavier"},
            240,
            168,
        ),
        (
            "stage_vignette",
            {"scene": "stage_vignette", "motif": "embedding_tree", "focal": True},
            224,
            148,
        ),
        (
            "hub_orbit",
            {
                "scene": "hub_orbit",
                "center_motif": "network_mesh",
                "satellites": ["document_book", "factory_stack", "dial_gauge", "certificate_seal"],
            },
            262,
            162,
        ),
    ]

    scene_cards: List[str] = []
    for s_name, s_spec, sw, sh in scene_demos:
        svg = render_illustration_spec(s_spec, vs, w=sw, h=sh)
        scene_cards.append(
            f'<div class="sc-card"><div class="sc-hdr">{_esc(s_name)}</div><div class="sc-body">{svg}</div></div>'
        )

    motif_cards: List[str] = []
    for grp, ms in MOTIF_GROUPS:
        for m_name in ms:
            svg = render_illustration_spec({"scene": "stage_vignette", "motif": m_name, "focal": True}, vs, w=176, h=118)
            motif_cards.append(
                f'<div class="mt-card"><div class="mt-vis">{svg}</div>'
                f'<div class="mt-id">{_esc(m_name)}</div>'
                f'<div class="mt-grp">{_esc(grp)}</div></div>'
            )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1920px; background: {p.paper}; color: {p.ink};
    font-family: "Arial", "Helvetica Neue", sans-serif;
    padding: 40px 56px 44px 56px;
  }}
  .hdr {{
    display: flex; justify-content: space-between; align-items: flex-end;
    border-bottom: 2.5px solid {p.primary}; padding-bottom: 14px; margin-bottom: 24px;
  }}
  .hdr h1 {{ font-family: "Georgia", serif; font-size: 36px; font-weight: 700; color: {p.primary}; letter-spacing: -0.4px; }}
  .hdr .sub {{ font-size: 16px; color: {p.muted}; margin-top: 6px; }}
  .hdr .badge {{
    background: {p.accent}; color: {p.paper}; padding: 8px 16px;
    font-size: 14px; font-weight: 700; letter-spacing: 1px;
  }}
  .sec-lbl {{
    font-size: 15px; font-weight: 700; letter-spacing: 1.4px; text-transform: uppercase;
    color: {p.primary}; margin-bottom: 12px; display: flex; align-items: center; gap: 10px;
  }}
  .sec-lbl span {{ color: {p.accent}; }}
  .sc-grid {{
    display: grid; grid-template-columns: repeat(6, 1fr); gap: 16px; margin-bottom: 30px;
  }}
  .sc-card {{
    border: 1.5px solid {p.primary}; background: {p.paper};
    display: flex; flex-direction: column; height: 256px;
  }}
  .sc-hdr {{
    height: 34px; background: {p.primary}; color: {p.paper};
    display: flex; align-items: center; justify-content: center;
    font-family: "Menlo", "Consolas", monospace; font-size: 13.5px; font-weight: 700;
  }}
  .sc-body {{
    flex: 1; display: flex; align-items: center; justify-content: center; padding: 8px;
  }}
  .mt-grid {{
    display: grid; grid-template-columns: repeat(7, 1fr); gap: 14px;
  }}
  .mt-card {{
    border: 1px solid {p.hairline}; background: {p.paper};
    padding: 8px 8px 10px 8px; display: flex; flex-direction: column; align-items: center;
  }}
  .mt-vis {{ height: 118px; display: flex; align-items: center; justify-content: center; }}
  .mt-id {{
    margin-top: 6px; font-family: "Menlo", "Consolas", monospace;
    font-size: 12.5px; font-weight: 700; color: {p.primary}; text-align: center;
  }}
  .mt-grp {{
    margin-top: 2px; font-size: 10.5px; color: {p.muted}; text-align: center;
  }}
</style>
</head>
<body>
  <div class="hdr">
    <div>
      <h1>Pure-Python Editorial Pen-And-Ink Illustration Engine</h1>
      <div class="sub">Zero External Image APIs · Declarative JSON DSL (illustration_spec) · Single-Palette Architectural Hatching · Zero Text Inside Art</div>
    </div>
    <div class="badge">6 SCENES × 28 MOTIFS</div>
  </div>
  <div class="sec-lbl"><span>01</span> 6 Compositional Editorial Scenes (scene)</div>
  <div class="sc-grid">{"".join(scene_cards)}</div>
  <div class="sec-lbl"><span>02</span> 28 Reusable Domain Pen-And-Ink Motifs (motif)</div>
  <div class="mt-grid">{"".join(motif_cards)}</div>
</body>
</html>
"""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="illus_cat_") as td:
        tmp_html = Path(td) / "catalog.html"
        tmp_html.write_text(html_doc, encoding="utf-8")
        from playwright.sync_api import sync_playwright

        exe = html_to_pptx.find_chrome_executable()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=exe, headless=True) if exe else pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1920, "height": 1220}, device_scale_factor=2)
            page.goto(tmp_html.resolve().as_uri(), wait_until="load")
            page.screenshot(path=str(out_png), full_page=True)
            browser.close()
    return out_png


def main() -> int:
    ap = argparse.ArgumentParser(description="Pure-Python Compositional Editorial Pen-and-Ink Illustration Engine (v9.0.0).")
    ap.add_argument("spec_json", type=Path, nargs="?", default=None, help="Optional single illustration_spec JSON file to compile to SVG")
    ap.add_argument("-o", "--output", type=Path, default=None, help="Output .svg path (for single spec)")
    ap.add_argument("--list", action="store_true", help="Print all 6 Scenes x 28 Motifs with copy-ready JSON examples")
    ap.add_argument("--catalog", type=Path, default=None, help="Render a visual PNG catalog of all 6 Scenes x 28 Motifs")
    ap.add_argument("--palette", type=str, default="oxford_editorial", help="Palette preset (default: oxford_editorial)")
    ap.add_argument("--width", type=int, default=480)
    ap.add_argument("--height", type=int, default=200)
    args = ap.parse_args()

    if args.list:
        print(format_illustration_catalog_text())
        return 0
    if args.catalog is not None:
        out = render_illustration_catalog(args.catalog, palette_name=args.palette)
        print(f"[CATALOG READY] {out}")
        return 0
    if args.spec_json is not None and args.output is not None:
        spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
        errs = validate_illustration_spec(spec, "spec")
        if errs:
            for c, l, m in errs:
                print(f"[ERROR] {c} @ {l}: {m}")
            return 1
        vs = get_visual_system(args.palette, "clean_sans")
        svg = render_illustration_spec(spec, vs, w=args.width, h=args.height)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(svg, encoding="utf-8")
        print(f"[OK] Rendered standalone editorial SVG -> {args.output}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

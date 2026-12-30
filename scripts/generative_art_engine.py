#!/usr/bin/env python3
"""
Pure-Python High-Craft Generative Editorial Art & FMCG Kinetic Engine
(scripts/generative_art_engine.py — clean-academic-pptx v9.1.0)

Eliminates the "AI clipart / enlarged UI icon" look completely while remaining
100% pure Python (ZERO external image APIs, ZERO raw SVG coordinate math for any LLM,
ZERO gradients, ZERO drop shadows, ZERO embedded text, 100% locked to single WCAG palette).

4 Expressive Art Directions (`GENERATIVE_ART_STYLES`):
  1. `bauhaus_gallery`     — MOMA / Bauhaus constructive geometry, bold massing, op-art line sweeps
  2. `fmcg_pop_kinetic`    — High-energy FMCG brand campaign: diagonal energy cuts, variable-radius halftone waves, kinetic slices
  3. `editorial_risograph` — Indie art magazine silkscreen: 2-plate duotone offset registration, stippled screening, cut-paper forms
  4. `topo_guilloche`      — Nature / Businessweek parametric topographic contour fields & guilloche orbital geometry

6 Generative Poster Scenes (`GENERATIVE_ART_SCENES`):
  1. `cover_poster`        — Full-bleed vertical cover art (460 x 594)
  2. `contrast_order`      — Wide plate expressing order, surface baseline, or lookup structure (504 x 162)
  3. `contrast_tension`    — Wide plate expressing depth, physical intensity, or breakthrough mechanism (504 x 162)
  4. `stage_series`        — Continuous 4-poster progressive graphic series (`stage`: 1..4) for pipelines (224 x 148)
  5. `equilibrium_poster`  — Asymmetric cantilever / weighted duality synthesis poster (`tilt`: left/balanced/right) (320 x 224)
  6. `orbital_matrix`      — Concentric gravity field & radial convergence matrix (420 x 260)
"""

from __future__ import annotations

import html as _html
import itertools
import math
from typing import Any, Dict, List, Set

from design_tokens import VisualSystem

GENERATIVE_ART_STYLES: Set[str] = {
    "bauhaus_gallery",
    "fmcg_pop_kinetic",
    "editorial_risograph",
    "topo_guilloche",
}

ALL_ART_STYLES: Set[str] = GENERATIVE_ART_STYLES | {"pen_and_ink"}

GENERATIVE_ART_SCENES: Set[str] = {
    "cover_poster",
    "contrast_order",
    "contrast_tension",
    "stage_series",
    "equilibrium_poster",
    "orbital_matrix",
}

_CLIP_SEQ = itertools.count(1)


def _esc(s: Any) -> str:
    return _html.escape(str(s), quote=True)


def _blend(hex_fg: str, hex_bg: str, alpha: float) -> str:
    f, b = hex_fg.lstrip("#"), hex_bg.lstrip("#")
    fr, fg, fb = int(f[0:2], 16), int(f[2:4], 16), int(f[4:6], 16)
    br, bg, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    r = int(round(fr * alpha + br * (1.0 - alpha)))
    g = int(round(fg * alpha + bg * (1.0 - alpha)))
    bl = int(round(fb * alpha + bb * (1.0 - alpha)))
    return f"#{r:02X}{g:02X}{bl:02X}"


def _wrap_svg(
    vw: int,
    vh: int,
    w: int,
    h: int,
    inner: str,
    bg: str,
    alt: str,
    border_col: str = "",
) -> str:
    cid = f"ga_clip_{next(_CLIP_SEQ)}"
    bdr = f'<rect x="0.6" y="0.6" width="{vw - 1.2:.1f}" height="{vh - 1.2:.1f}" fill="none" stroke="{border_col}" stroke-width="1.2"/>' if border_col else ""
    return (
        f'<svg data-genuine-figure="1" viewBox="0 0 {vw} {vh}" width="{w}" height="{h}" '
        f'style="display:block;max-width:100%;max-height:100%;" preserveAspectRatio="xMidYMid slice" aria-label="{_esc(alt)}">'
        f"<title>{_esc(alt)}</title>"
        f'<defs><clipPath id="{cid}"><rect x="0" y="0" width="{vw}" height="{vh}"/></clipPath></defs>'
        f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{bg}"/>'
        f'<g clip-path="url(#{cid})">{inner}</g>{bdr}</svg>'
    )


# =============================================================================
# 1. COVER POSTER (460 x 594) — 4 DISTINCT ART DIRECTIONS
# =============================================================================

def _cover_bauhaus(p, w: int, h: int, alt: str) -> str:
    vw, vh = 460, 594
    t1 = _blend(p.primary, p.paper, 0.10)
    t2 = _blend(p.primary, p.paper, 0.24)
    t3 = _blend(p.primary, p.paper, 0.55)
    parts: List[str] = [
        f'<rect x="0" y="0" width="230" height="297" fill="{t1}"/>',
        f'<rect x="230" y="297" width="230" height="297" fill="{p.primary}"/>',
        # Monumental quarter-circle arch
        f'<path d="M 0 297 A 230 230 0 0 1 230 67 L 230 297 Z" fill="{p.primary}"/>',
    ]
    # Top-right op-art modulated vertical stripe field
    for i in range(18):
        x = 242 + i * 12.2
        sw = 1.2 + 5.8 * (0.5 + 0.5 * math.sin(i * 0.36 - 0.6))
        parts.append(f'<line x1="{x:.1f}" y1="20" x2="{x:.1f}" y2="277" stroke="{p.primary}" stroke-width="{sw:.2f}"/>')
    # Negative-space cutout semicircle + concentric etched arcs in lower-right
    parts.append(f'<path d="M 230 594 A 184 184 0 0 1 414 410 L 414 594 Z" fill="{p.paper}"/>')
    for r in (42, 68, 94, 120, 146, 172):
        parts.append(f'<path d="M {414 - r} 594 A {r} {r} 0 0 1 414 {594 - r}" fill="none" stroke="{p.primary}" stroke-width="1.6"/>')
    # Lower-left cantilevered Bauhaus stepped bars
    for idx in range(7):
        y = 324 + idx * 36
        bw = 54 + idx * 24
        parts.append(f'<rect x="24" y="{y}" width="{bw}" height="18" fill="{t2 if idx % 2 == 0 else p.primary}"/>')
    # Focal Accent sun bisected by Swiss negative-space crosshair
    parts.extend([
        f'<circle cx="230" cy="297" r="74" fill="{p.accent}"/>',
        f'<circle cx="230" cy="297" r="24" fill="{p.paper}"/>',
        f'<line x1="0" y1="297" x2="460" y2="297" stroke="{p.paper}" stroke-width="2.4"/>',
        f'<line x1="230" y1="0" x2="230" y2="594" stroke="{p.paper}" stroke-width="2.4"/>',
        f'<circle cx="230" cy="297" r="10" fill="{p.primary}"/>',
    ])
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t3)


def _cover_fmcg(p, w: int, h: int, alt: str) -> str:
    vw, vh = 460, 594
    t1 = _blend(p.primary, p.paper, 0.10)
    t2 = _blend(p.primary, p.paper, 0.24)
    parts: List[str] = [
        f'<polygon points="0,0 460,0 460,340 0,480" fill="{p.primary}"/>',
        f'<polygon points="0,480 460,340 460,594 0,594" fill="{t1}"/>',
    ]
    # Sweeping variable-radius Pop-Art halftone wave across dark upper field
    for gx in range(14, vw - 8, 16):
        y_slash = 480.0 - (140.0 / 460.0) * gx
        for gy in range(18, 460, 16):
            if gy > y_slash - 14:
                continue
            wave_c = 180.0 + 78.0 * math.sin(gx * 0.015 - 0.5)
            dist = abs(gy - wave_c)
            if dist < 135:
                r = max(1.0, 6.2 * (1.0 - dist / 135.0) ** 1.4)
                parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.paper}" opacity="{0.92 if r > 3.2 else 0.55:.2f}"/>')
    # Bold diagonal speed ribbons
    parts.append(f'<polygon points="0,446 460,306 460,342 0,482" fill="{p.accent}"/>')
    parts.append(f'<polygon points="0,494 460,354 460,370 0,510" fill="{p.primary}"/>')
    # Giant cropped sliced focal sun breaking both planes
    parts.append(f'<circle cx="318" cy="242" r="112" fill="{p.paper}"/>')
    parts.append(f'<circle cx="318" cy="242" r="88" fill="{p.accent}"/>')
    for idx in range(5):
        parts.append(f'<rect x="220" y="{188 + idx * 24}" width="196" height="{5 + idx * 2}" fill="{p.paper}"/>')
    # Lower-right kinetic slanted optical stripe burst
    for i in range(15):
        x = 224 + i * 17
        parts.append(f'<line x1="{x}" y1="428" x2="{x - 54}" y2="594" stroke="{p.primary}" stroke-width="{2.0 + (i % 3) * 1.4:.1f}"/>')
    # Edge-cropped bold stepped kinetic bars anchoring lower-left cleanly to the frame edge
    for k in range(4):
        y = 508 + k * 21
        bw = 180 - k * 28
        parts.append(f'<rect x="0" y="{y}" width="{bw}" height="12" fill="{p.accent if k == 0 else (p.primary if k % 2 == 1 else t2)}"/>')
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt)


def _cover_risograph(p, w: int, h: int, alt: str) -> str:
    vw, vh = 460, 594
    t_bg = _blend(p.primary, p.paper, 0.04)
    p_soft = _blend(p.primary, p.paper, 0.28)
    a_soft = _blend(p.accent, p.paper, 0.26)
    t_bdr = _blend(p.primary, p.paper, 0.45)
    parts: List[str] = [
        # Misregistered offset duotone silkscreen arch back-plates
        f'<path d="M 52 548 L 52 248 A 144 144 0 0 1 340 248 L 340 548 Z" fill="{a_soft}"/>',
        f'<path d="M 42 538 L 42 238 A 144 144 0 0 1 330 238 L 330 538 Z" fill="{p_soft}"/>',
    ]
    # Variable-density halftone silkscreen dot matrix inside arch
    for gx in range(54, 322, 11):
        for gy in range(110, 530, 11):
            if (gy >= 238) or ((gx - 186) ** 2 + (gy - 238) ** 2 <= 136 ** 2):
                dens = ((gy - 100) / 440.0) * 0.7 + ((330 - gx) / 300.0) * 0.3
                r = 0.8 + 3.1 * max(0.0, min(1.0, dens))
                parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.primary}"/>')
    # Cut-paper intersecting eclipse orb + offset ink outline
    parts.extend([
        f'<circle cx="316" cy="186" r="88" fill="{p.accent}"/>',
        f'<circle cx="304" cy="176" r="88" fill="none" stroke="{p.primary}" stroke-width="2.4"/>',
        f'<path d="M 226 186 A 88 88 0 0 1 316 98 A 66 88 0 0 0 316 274 A 88 88 0 0 1 226 186 Z" fill="{p.paper}"/>',
        f'<polygon points="154,368 426,368 426,538 154,538" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.4"/>',
    ])
    for i in range(6):
        parts.append(f'<rect x="174" y="{384 + i * 24}" width="{228 - i * 26}" height="12" fill="{p.accent if i == 0 else p.primary}"/>')
    # 4-corner printmaker registration marks
    for (cx, cy) in ((26, 26), (434, 26), (26, 568), (434, 568)):
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="none" stroke="{p.primary}" stroke-width="1.2"/>')
        parts.append(f'<line x1="{cx - 10}" y1="{cy}" x2="{cx + 10}" y2="{cy}" stroke="{p.primary}" stroke-width="1.0"/>')
        parts.append(f'<line x1="{cx}" y1="{cy - 10}" x2="{cx}" y2="{cy + 10}" stroke="{p.primary}" stroke-width="1.0"/>')
    return _wrap_svg(vw, vh, w, h, "".join(parts), t_bg, alt, border_col=t_bdr)


def _cover_topo(p, w: int, h: int, alt: str) -> str:
    vw, vh = 460, 594
    t_mid = _blend(p.primary, p.paper, 0.45)
    parts: List[str] = [f'<rect x="0" y="0" width="{vw}" height="248" fill="{p.primary}"/>']
    for row in range(30):
        t = row / 29.0
        y0 = 26 + row * 18.8
        pts: List[str] = []
        for xi in range(0, vw + 12, 12):
            nx = xi / float(vw)
            bump = math.exp(-((nx - 0.60) ** 2) / 0.075 - ((t - 0.62) ** 2) / 0.09) * (-96.0)
            ridge = math.sin(nx * math.pi * 2.4 + t * 2.8) * (6.0 + 18.0 * t)
            pts.append(f"{xi},{y0 + bump + ridge:.1f}")
        is_dark = y0 < 248
        is_ridge = row in (17, 18, 19)
        if is_ridge:
            col, sw = p.accent, 2.4 if row == 18 else 1.5
        elif is_dark:
            col, sw = p.paper, 1.05
        else:
            col, sw = p.primary, 1.15 + 0.6 * t
        parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="{sw:.2f}" opacity="{0.72 if is_dark else 0.92:.2f}"/>')
    cx, cy = 276, 304
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="58" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.0"/>')
    for k in range(18):
        ang = math.radians(k * 10)
        rx, ry = 50 * abs(math.cos(ang)) + 14, 50 * abs(math.sin(ang)) + 14
        parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.1f}" ry="{ry:.1f}" fill="none" stroke="{t_mid}" stroke-width="0.7" transform="rotate({k * 10} {cx} {cy})"/>')
    parts.extend([
        f'<circle cx="{cx}" cy="{cy}" r="18" fill="{p.accent}"/>',
        f'<circle cx="{cx}" cy="{cy}" r="6" fill="{p.paper}"/>',
        f'<line x1="{cx}" y1="0" x2="{cx}" y2="{cy - 58}" stroke="{p.paper}" stroke-width="1.3" stroke-dasharray="4 4"/>',
        f'<line x1="{cx}" y1="{cy + 58}" x2="{cx}" y2="{vh}" stroke="{p.accent}" stroke-width="1.6" stroke-dasharray="4 4"/>',
    ])
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t_mid)


# =============================================================================
# 2. WIDE CONTRAST PLATES (`contrast_order` & `contrast_tension`, 504 x 162)
# =============================================================================

def _contrast_plate(style: str, is_tension: bool, p, w: int, h: int, alt: str) -> str:
    vw, vh = 504, 162
    t1 = _blend(p.primary, p.paper, 0.11)
    t2 = _blend(p.primary, p.paper, 0.26)
    a_soft = _blend(p.accent, p.paper, 0.24)
    parts: List[str] = []

    if style == "fmcg_pop_kinetic":
        if not is_tension:
            parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{t1}"/>')
            for x in range(18, vw, 31):
                parts.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{vh}" stroke="{p.primary}" stroke-width="1.3" opacity="0.24"/>')
            for y in range(18, vh, 32):
                parts.append(f'<line x1="0" y1="{y}" x2="{vw}" y2="{y}" stroke="{p.primary}" stroke-width="1.3" opacity="0.24"/>')
            parts.append(f'<polygon points="0,0 242,0 202,{vh} 0,{vh}" fill="{p.primary}"/>')
            for gx in range(22, 198, 18):
                for gy in range(22, vh - 14, 18):
                    parts.append(f'<circle cx="{gx}" cy="{gy}" r="3.4" fill="{p.paper}" opacity="0.84"/>')
            parts.extend([
                f'<line x1="222" y1="81" x2="310" y2="81" stroke="{p.primary}" stroke-width="2.5" stroke-dasharray="6 5"/>',
                f'<circle cx="358" cy="81" r="46" fill="{p.paper}" stroke="{p.primary}" stroke-width="3.0"/>',
                f'<circle cx="358" cy="81" r="24" fill="{p.primary}"/>',
                f'<polyline points="348,81 355,88 369,73" fill="none" stroke="{p.paper}" stroke-width="3.4" stroke-linecap="square"/>',
            ])
            return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
        for gx in range(12, vw - 6, 13):
            yc = 81 + 44 * math.sin(gx * 0.021)
            for gy in range(12, vh - 6, 13):
                d = abs(gy - yc)
                if d < 58:
                    r = max(1.0, 5.2 * (1.0 - d / 58.0) ** 1.3)
                    parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.paper}" opacity="{0.95 if r > 2.8 else 0.50:.2f}"/>')
        parts.extend([
            f'<path d="M 0 132 Q 160 12 310 92 T 504 38" fill="none" stroke="{p.accent}" stroke-width="6.5"/>',
            f'<circle cx="310" cy="86" r="34" fill="{p.accent}"/>',
            f'<circle cx="310" cy="86" r="14" fill="{p.paper}"/>',
            f'<circle cx="310" cy="86" r="5" fill="{p.primary}"/>',
        ])
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.primary, alt)

    if style == "editorial_risograph":
        t_bg = _blend(p.primary, p.paper, 0.04)
        if not is_tension:
            # Ordered offset silkscreen ledger bands + calm index arch
            parts.append(f'<rect x="24" y="24" width="212" height="114" fill="{a_soft}"/>')
            parts.append(f'<rect x="16" y="16" width="212" height="114" fill="{t2}"/>')
            for k in range(5):
                parts.append(f'<rect x="30" y="{30 + k * 19}" width="{176 - k * 16}" height="9" fill="{p.primary}"/>')
            # Right stippled half-arch
            parts.append(f'<path d="M 304 146 A 84 84 0 0 1 472 146 Z" fill="{t1}" stroke="{p.primary}" stroke-width="1.8"/>')
            for gx in range(314, 464, 12):
                for gy in range(70, 142, 12):
                    if (gx - 388) ** 2 + (gy - 146) ** 2 <= 78 ** 2:
                        parts.append(f'<circle cx="{gx}" cy="{gy}" r="2.2" fill="{p.primary}"/>')
            parts.append(f'<circle cx="388" cy="108" r="18" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.2"/>')
            return _wrap_svg(vw, vh, w, h, "".join(parts), t_bg, alt, border_col=t2)
        # Tension: bold misregistered silkscreen twin waves + Accent eclipse
        parts.append(f'<rect x="0" y="0" width="286" height="{vh}" fill="{t1}"/>')
        for gx in range(14, 282, 11):
            for gy in range(14, vh - 8, 11):
                r = 1.0 + 3.0 * (gx / 282.0)
                parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.primary}" opacity="0.82"/>')
        parts.extend([
            f'<circle cx="294" cy="86" r="58" fill="{p.accent}"/>',
            f'<circle cx="284" cy="76" r="58" fill="none" stroke="{p.primary}" stroke-width="2.4"/>',
            f'<path d="M 236 86 A 58 58 0 0 1 294 28 A 42 58 0 0 0 294 144 A 58 58 0 0 1 236 86 Z" fill="{p.paper}"/>',
            f'<rect x="374" y="24" width="106" height="114" fill="{p.primary}"/>',
            f'<circle cx="427" cy="81" r="24" fill="{p.paper}"/>',
            f'<circle cx="427" cy="81" r="9" fill="{p.accent}"/>',
        ])
        return _wrap_svg(vw, vh, w, h, "".join(parts), t_bg, alt, border_col=t2)

    if style == "topo_guilloche":
        if not is_tension:
            # Calm flat parallel indexed strata + clean calibration circle
            for row in range(12):
                y = 14 + row * 12.2
                pts = " ".join(f"{x},{y + 2.2 * math.sin(x * 0.025):.1f}" for x in range(0, vw + 16, 16))
                parts.append(f'<polyline points="{pts}" fill="none" stroke="{p.primary}" stroke-width="1.15" opacity="0.65"/>')
            parts.extend([
                f'<rect x="260" y="0" width="244" height="{vh}" fill="{p.primary}"/>',
                f'<circle cx="382" cy="81" r="46" fill="none" stroke="{p.paper}" stroke-width="1.8"/>',
                f'<circle cx="382" cy="81" r="24" fill="{p.paper}"/>',
                f'<line x1="260" y1="81" x2="504" y2="81" stroke="{p.paper}" stroke-width="1.2" stroke-dasharray="4 3"/>',
            ])
            return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)
        # Deep undulating physical topography with Crimson peak ridge & guilloche node
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
        for row in range(14):
            t = row / 13.0
            y0 = 14 + row * 10.6
            pts_l: List[str] = []
            for xi in range(0, vw + 12, 12):
                nx = xi / float(vw)
                bump = math.exp(-((nx - 0.62) ** 2) / 0.05 - ((t - 0.55) ** 2) / 0.16) * (-48.0)
                wave = math.sin(nx * math.pi * 3.0 + t * 2.5) * 9.0
                pts_l.append(f"{xi},{y0 + bump + wave:.1f}")
            is_f = row in (6, 7, 8)
            parts.append(f'<polyline points="{" ".join(pts_l)}" fill="none" stroke="{p.accent if is_f else p.paper}" stroke-width="{2.2 if row == 7 else 1.15}" opacity="{0.98 if is_f else 0.55}"/>')
        parts.extend([
            f'<circle cx="312" cy="76" r="28" fill="{p.paper}"/>',
            f'<circle cx="312" cy="76" r="14" fill="{p.accent}"/>',
            f'<circle cx="312" cy="76" r="4.5" fill="{p.paper}"/>',
        ])
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.primary, alt)

    # Default: bauhaus_gallery
    if not is_tension:
        # Clean geometric Bauhaus index: stepped horizontal bars + vertical split semicircle (zero accidental eye!)
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{t1}"/>')
        for k in range(6):
            parts.append(f'<rect x="20" y="{16 + k * 23}" width="{218 - k * 14}" height="12" fill="{p.primary if k % 2 == 0 else t2}"/>')
        parts.append(f'<line x1="274" y1="0" x2="274" y2="{vh}" stroke="{p.primary}" stroke-width="2.0"/>')
        parts.append(f'<path d="M 358 18 A 63 63 0 0 0 358 144 Z" fill="{p.primary}"/>')
        parts.append(f'<path d="M 358 18 A 63 63 0 0 1 358 144 Z" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.0"/>')
        for idx in range(5):
            x = 374 + idx * 14
            parts.append(f'<line x1="{x}" y1="30" x2="{x}" y2="132" stroke="{p.primary}" stroke-width="1.3" opacity="0.55"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)
    # Tension: deep concentric Navy rings + slanted optical burst + bold Crimson focal sun
    parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
    for r in range(26, 260, 18):
        parts.append(f'<circle cx="168" cy="81" r="{r}" fill="none" stroke="{p.paper}" stroke-width="1.35" opacity="0.55"/>')
    parts.append(f'<polygon points="300,0 504,0 504,162 246,162" fill="{p.paper}"/>')
    for i in range(14):
        x = 290 + i * 16
        parts.append(f'<line x1="{x}" y1="0" x2="{x - 42}" y2="162" stroke="{p.primary}" stroke-width="{1.2 + (i % 4) * 1.1:.1f}"/>')
    parts.extend([
        f'<circle cx="246" cy="81" r="52" fill="{p.accent}"/>',
        f'<circle cx="246" cy="81" r="18" fill="{p.paper}"/>',
    ])
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.primary, alt)


# =============================================================================
# 3. CONTINUOUS 4-POSTER PIPELINE SERIES (`stage_series`, 224 x 148, stage=1..4)
# =============================================================================

def _stage_series_art(style: str, stage: int, p, w: int, h: int, alt: str) -> str:
    vw, vh = 224, 148
    st_i = max(1, min(4, int(stage)))
    t1 = _blend(p.primary, p.paper, 0.10)
    t2 = _blend(p.primary, p.paper, 0.28)
    a_soft = _blend(p.accent, p.paper, 0.22)
    parts: List[str] = []

    if style == "fmcg_pop_kinetic":
        if st_i == 1:
            # Stage 1: Full dense unfiltered Pop-Art halftone storm
            parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
            for gx in range(12, vw - 4, 14):
                for gy in range(12, vh - 4, 14):
                    r = 1.6 + 3.2 * (0.5 + 0.5 * math.sin(gx * 0.05 + gy * 0.04))
                    parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.paper}" opacity="0.88"/>')
        elif st_i == 2:
            # Stage 2: Razor diagonal slash partitioning raw field into structured bands
            parts.append(f'<polygon points="0,0 144,0 82,{vh} 0,{vh}" fill="{p.primary}"/>')
            parts.append(f'<polygon points="144,0 {vw},0 {vw},{vh} 82,{vh}" fill="{t1}"/>')
            for gx in range(14, 134, 16):
                for gy in range(14, vh - 8, 16):
                    if gx < 144 - (62.0 / vh) * gy - 6:
                        parts.append(f'<circle cx="{gx}" cy="{gy}" r="3.2" fill="{p.paper}" opacity="0.85"/>')
            for i in range(6):
                parts.append(f'<line x1="{148 + i * 14}" y1="0" x2="{86 + i * 14}" y2="{vh}" stroke="{p.primary}" stroke-width="2.2"/>')
            parts.append(f'<line x1="144" y1="0" x2="82" y2="{vh}" stroke="{p.accent}" stroke-width="5.0"/>')
        elif st_i == 3:
            # Stage 3: High-contrast vertical optical inspection gate catching Accent wave
            parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{t1}"/>')
            parts.append(f'<rect x="76" y="0" width="72" height="{vh}" fill="{p.primary}"/>')
            parts.append(f'<path d="M 0 112 Q 56 18 112 74 T 224 44" fill="none" stroke="{p.accent}" stroke-width="5.5"/>')
            parts.append(f'<circle cx="112" cy="74" r="24" fill="{p.paper}"/>')
            parts.append(f'<circle cx="112" cy="74" r="10" fill="{p.accent}"/>')
        else:
            # Stage 4: Distilled singular Crimson monolith breaking clean out of Navy dark field
            parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
            for r in (28, 46, 66, 88):
                parts.append(f'<circle cx="112" cy="74" r="{r}" fill="none" stroke="{p.paper}" stroke-width="1.3" opacity="0.48"/>')
            parts.append(f'<polygon points="0,116 224,96 224,148 0,148" fill="{p.paper}"/>')
            parts.append(f'<circle cx="112" cy="74" r="34" fill="{p.accent}"/>')
            parts.append(f'<circle cx="112" cy="74" r="11" fill="{p.paper}"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)

    if style == "editorial_risograph":
        t_bg = _blend(p.primary, p.paper, 0.04)
        if st_i == 1:
            # Stage 1: Overlapping offset Risograph paper sheets + stipple density
            for k in range(3):
                ox, oy = 18 + k * 24, 14 + k * 14
                parts.append(f'<rect x="{ox + 6}" y="{oy + 6}" width="118" height="96" fill="{a_soft if k == 2 else t2}"/>')
                parts.append(f'<rect x="{ox}" y="{oy}" width="118" height="96" fill="{p.paper}" stroke="{p.primary}" stroke-width="1.8"/>')
            for gx in range(76, 174, 11):
                for gy in range(52, 130, 11):
                    parts.append(f'<circle cx="{gx}" cy="{gy}" r="2.2" fill="{p.primary}"/>')
        elif st_i == 2:
            # Stage 2: Split geometric halftone arch + crisp vertical divider
            parts.append(f'<path d="M 18 134 L 18 68 A 54 54 0 0 1 126 68 L 126 134 Z" fill="{t2}"/>')
            parts.append(f'<path d="M 102 14 L 102 80 A 54 54 0 0 0 210 80 L 210 14 Z" fill="{a_soft}"/>')
            parts.append(f'<line x1="112" y1="8" x2="112" y2="140" stroke="{p.primary}" stroke-width="2.4"/>')
            parts.append(f'<circle cx="112" cy="74" r="24" fill="{p.primary}"/>')
            parts.append(f'<circle cx="112" cy="74" r="9" fill="{p.paper}"/>')
        elif st_i == 3:
            # Stage 3: Twin eclipse filter circles + silkscreen band
            parts.append(f'<rect x="74" y="12" width="76" height="124" fill="{a_soft}"/>')
            parts.append(f'<circle cx="76" cy="74" r="44" fill="{t2}" stroke="{p.primary}" stroke-width="1.8"/>')
            parts.append(f'<circle cx="148" cy="74" r="44" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.0"/>')
            parts.append(f'<circle cx="112" cy="74" r="18" fill="{p.accent}"/>')
        else:
            # Stage 4: Distilled Risograph crimson eclipse medallion over clean ink plinth
            parts.append(f'<rect x="20" y="96" width="184" height="36" fill="{p.primary}"/>')
            parts.append(f'<circle cx="118" cy="64" r="42" fill="{p.accent}"/>')
            parts.append(f'<circle cx="108" cy="56" r="42" fill="none" stroke="{p.primary}" stroke-width="2.2"/>')
            parts.append(f'<path d="M 76 64 A 42 42 0 0 1 118 22 A 28 42 0 0 0 118 106 A 42 42 0 0 1 76 64 Z" fill="{p.paper}"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), t_bg, alt, border_col=t2)

    if style == "topo_guilloche":
        if st_i == 1:
            for row in range(11):
                y0 = 14 + row * 12
                pts = " ".join(f"{x},{y0 + 7 * math.sin(x * 0.045 + row * 0.7):.1f}" for x in range(0, vw + 12, 12))
                parts.append(f'<polyline points="{pts}" fill="none" stroke="{p.primary}" stroke-width="1.2" opacity="0.72"/>')
        elif st_i == 2:
            for row in range(11):
                y0 = 14 + row * 12
                pts = " ".join(f"{x},{y0 + 18 * math.tanh((x - 112) / 36.0) * (0.4 if row % 2 else -0.4):.1f}" for x in range(0, vw + 12, 12))
                parts.append(f'<polyline points="{pts}" fill="none" stroke="{p.primary}" stroke-width="1.25"/>')
            parts.append(f'<line x1="112" y1="0" x2="112" y2="{vh}" stroke="{p.accent}" stroke-width="2.2" stroke-dasharray="4 3"/>')
        elif st_i == 3:
            parts.append(f'<rect x="70" y="0" width="84" height="{vh}" fill="{t1}"/>')
            for row in range(10):
                y0 = 16 + row * 12.5
                pts = " ".join(f"{x},{y0 - 28 * math.exp(-((x - 112) ** 2) / 1400.0):.1f}" for x in range(0, vw + 10, 10))
                parts.append(f'<polyline points="{pts}" fill="none" stroke="{p.accent if row in (4, 5) else p.primary}" stroke-width="{2.0 if row == 5 else 1.1}"/>')
        else:
            parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
            for k in range(14):
                ang = math.radians(k * 13)
                parts.append(f'<ellipse cx="112" cy="74" rx="{54 * abs(math.cos(ang)) + 16:.1f}" ry="{54 * abs(math.sin(ang)) + 16:.1f}" fill="none" stroke="{p.paper}" stroke-width="0.8" opacity="0.65" transform="rotate({k * 13} 112 74)"/>')
            parts.append(f'<circle cx="112" cy="74" r="22" fill="{p.accent}"/>')
            parts.append(f'<circle cx="112" cy="74" r="7" fill="{p.paper}"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)

    # Default: bauhaus_gallery 4-stage progressive constructive poster sequence!
    if st_i == 1:
        # Stage 1: Full dense modulated vertical bar field (unscreened corpus)
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{t1}"/>')
        for i in range(17):
            x = 12 + i * 12.5
            sw = 1.6 + 5.2 * (0.5 + 0.5 * math.sin(i * 0.55))
            parts.append(f'<line x1="{x:.1f}" y1="12" x2="{x:.1f}" y2="136" stroke="{p.primary}" stroke-width="{sw:.2f}"/>')
    elif st_i == 2:
        # Stage 2: Intersecting Bauhaus split circles & bold diagonal classifier beam
        parts.append(f'<rect x="0" y="0" width="112" height="{vh}" fill="{p.primary}"/>')
        parts.append(f'<rect x="112" y="0" width="112" height="{vh}" fill="{t1}"/>')
        parts.append(f'<path d="M 112 22 A 52 52 0 0 0 112 126 Z" fill="{p.paper}"/>')
        parts.append(f'<path d="M 112 22 A 52 52 0 0 1 112 126 Z" fill="{p.primary}"/>')
        parts.append(f'<line x1="20" y1="136" x2="204" y2="12" stroke="{p.accent}" stroke-width="3.6"/>')
    elif st_i == 3:
        # Stage 3: Dual negative-space gate framing central Accent aperture
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
        parts.append(f'<rect x="52" y="18" width="120" height="112" fill="{p.paper}"/>')
        for i in range(4):
            parts.append(f'<rect x="64" y="{28 + i * 24}" width="96" height="10" fill="{t2 if i != 2 else p.accent}"/>')
        parts.append(f'<circle cx="112" cy="74" r="24" fill="{p.accent}"/>')
        parts.append(f'<circle cx="112" cy="74" r="8" fill="{p.paper}"/>')
    else:
        # Stage 4: Iconic focal Bauhaus Crimson sun crowned over stepped monolith base!
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{t1}"/>')
        parts.append(f'<rect x="0" y="102" width="{vw}" height="46" fill="{p.primary}"/>')
        parts.append(f'<rect x="36" y="84" width="152" height="18" fill="{t2}"/>')
        parts.append(f'<circle cx="112" cy="68" r="40" fill="{p.accent}"/>')
        parts.append(f'<line x1="0" y1="68" x2="{vw}" y2="68" stroke="{p.paper}" stroke-width="2.0"/>')
        parts.append(f'<circle cx="112" cy="68" r="11" fill="{p.paper}"/>')
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)


# =============================================================================
# 4. EQUILIBRIUM POSTER (`equilibrium_poster`, 320 x 224) — ZERO CLIPART SCALES!
# =============================================================================

def _equilibrium_art(style: str, tilt: str, p, w: int, h: int, alt: str) -> str:
    vw, vh = 320, 224
    t1 = _blend(p.primary, p.paper, 0.10)
    t2 = _blend(p.primary, p.paper, 0.25)
    a_soft = _blend(p.accent, p.paper, 0.24)
    # Tilt angles: right_heavier tilts beam down-right (+10 deg), left_heavier (-10 deg), balanced (0 deg)
    ang = -11.0 if tilt == "left_heavier" else (0.0 if tilt == "balanced" else 11.0)
    parts: List[str] = []

    if style == "fmcg_pop_kinetic":
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
        for gx in range(14, vw - 8, 16):
            for gy in range(14, 128, 16):
                r = max(1.0, 4.0 * (1.0 - gy / 136.0))
                parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.paper}" opacity="0.58"/>')
        parts.append(f'<rect x="0" y="176" width="{vw}" height="48" fill="{p.paper}"/>')
        parts.append(f'<polygon points="160,122 126,184 194,184" fill="{p.accent}"/>')
        parts.append(
            f'<g transform="rotate({ang:.1f} 160 120)">'
            f'<rect x="30" y="114" width="260" height="12" fill="{p.paper}"/>'
            # Light left geometric sphere (hollow outline) vs heavy solid Crimson/Navy right mass
            f'<circle cx="66" cy="78" r="28" fill="none" stroke="{p.paper}" stroke-width="3.2"/>'
            f'<circle cx="66" cy="78" r="10" fill="{p.paper}"/>'
            f'<circle cx="246" cy="68" r="42" fill="{p.accent}"/>'
            f'<rect x="206" y="62" width="80" height="10" fill="{p.paper}"/>'
            f'</g>'
        )
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.primary, alt)

    if style == "editorial_risograph":
        t_bg = _blend(p.primary, p.paper, 0.04)
        parts.append(f'<polygon points="166,128 134,196 198,196" fill="{a_soft}"/>')
        parts.append(f'<polygon points="160,122 128,190 192,190" fill="{p.primary}"/>')
        parts.append(
            f'<g transform="rotate({ang:.1f} 160 120)">'
            f'<rect x="26" y="115" width="268" height="10" fill="{p.primary}"/>'
            f'<circle cx="68" cy="82" r="26" fill="{t2}" stroke="{p.primary}" stroke-width="2.0"/>'
            f'<circle cx="246" cy="68" r="40" fill="{p.accent}"/>'
            f'<circle cx="238" cy="60" r="40" fill="none" stroke="{p.primary}" stroke-width="2.2"/>'
            f'</g>'
        )
        parts.append(f'<line x1="20" y1="194" x2="300" y2="194" stroke="{p.primary}" stroke-width="2.2"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), t_bg, alt, border_col=t2)

    if style == "topo_guilloche":
        for row in range(13):
            y0 = 16 + row * 16.2
            pts = " ".join(f"{x},{y0 + 8 * math.sin(x * 0.024 + row * 0.4):.1f}" for x in range(0, vw + 16, 16))
            parts.append(f'<polyline points="{pts}" fill="none" stroke="{t2}" stroke-width="1.05"/>')
        parts.append(f'<polygon points="160,126 132,196 188,196" fill="{p.primary}"/>')
        parts.append(
            f'<g transform="rotate({ang:.1f} 160 124)">'
            f'<line x1="28" y1="124" x2="292" y2="124" stroke="{p.primary}" stroke-width="4.5"/>'
            f'<circle cx="68" cy="88" r="28" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.2"/>'
            f'<circle cx="68" cy="88" r="14" fill="none" stroke="{p.primary}" stroke-width="1.2" stroke-dasharray="3 2"/>'
            f'<circle cx="248" cy="74" r="40" fill="{p.primary}"/>'
            f'<circle cx="248" cy="74" r="24" fill="none" stroke="{p.paper}" stroke-width="1.4"/>'
            f'<circle cx="248" cy="74" r="13" fill="{p.accent}"/>'
            f'</g>'
        )
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)

    # Default: bauhaus_gallery — Bold cantilevered gallery equilibrium sculpture!
    parts.extend([
        f'<rect x="0" y="0" width="160" height="{vh}" fill="{t1}"/>',
        f'<rect x="160" y="0" width="160" height="{vh}" fill="{p.paper}"/>',
        # Crisp vertical op-art plinth behind right half
        f'<rect x="0" y="188" width="{vw}" height="36" fill="{p.primary}"/>',
        # Bold triangular Crimson architectural fulcrum
        f'<polygon points="160,118 124,188 196,188" fill="{p.accent}"/>',
        f'<circle cx="160" cy="156" r="10" fill="{p.paper}"/>',
        f'<g transform="rotate({ang:.1f} 160 116)">'
        f'<rect x="26" y="110" width="268" height="12" fill="{p.primary}"/>'
        # Left light hollow split-circle vs Right heavy solid mass monolith + concentric ring
        f'<circle cx="68" cy="76" r="28" fill="{p.paper}" stroke="{p.primary}" stroke-width="2.6"/>'
        f'<path d="M 68 48 A 28 28 0 0 0 68 104 Z" fill="{t2}"/>'
        f'<rect x="210" y="42" width="76" height="66" fill="{p.primary}"/>'
        f'<circle cx="248" cy="75" r="22" fill="{p.accent}"/>'
        f'<circle cx="248" cy="75" r="7" fill="{p.paper}"/>'
        f'</g>',
    ])
    return _wrap_svg(vw, vh, w, h, "".join(parts), p.paper, alt, border_col=t2)


# =============================================================================
# 5. ORBITAL MATRIX (`orbital_matrix`, 420 x 260) — CONCENTRIC CONVERGENCE ART
# =============================================================================

def _orbital_art(style: str, p, w: int, h: int, alt: str) -> str:
    vw, vh = 420, 260
    t1 = _blend(p.primary, p.paper, 0.10)
    t2 = _blend(p.primary, p.paper, 0.26)
    cx, cy = 210, 130
    parts: List[str] = []
    if style == "fmcg_pop_kinetic":
        parts.append(f'<rect x="0" y="0" width="{vw}" height="{vh}" fill="{p.primary}"/>')
        for gx in range(14, vw - 8, 18):
            for gy in range(14, vh - 8, 18):
                dist = math.hypot(gx - cx, gy - cy)
                if 54 < dist < 190:
                    r = max(1.0, 4.6 * (1.0 - (dist - 54) / 140.0))
                    parts.append(f'<circle cx="{gx}" cy="{gy}" r="{r:.2f}" fill="{p.paper}" opacity="0.72"/>')
        parts.extend([
            f'<circle cx="{cx}" cy="{cy}" r="58" fill="{p.paper}"/>',
            f'<circle cx="{cx}" cy="{cy}" r="36" fill="{p.accent}"/>',
            f'<circle cx="{cx}" cy="{cy}" r="12" fill="{p.paper}"/>',
        ])
        for ang_d in (35, 145, 215, 325):
            rad = math.radians(ang_d)
            x2, y2 = cx + 118 * math.cos(rad), cy + 92 * math.sin(rad)
            parts.append(f'<line x1="{cx + 58 * math.cos(rad):.1f}" y1="{cy + 58 * math.sin(rad):.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{p.accent}" stroke-width="2.4"/>')
            parts.append(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="14" fill="{p.paper}"/>')
        return _wrap_svg(vw, vh, w, h, "".join(parts), p.primary, alt)

    # Bauhaus / Risograph / Topo orbital convergence
    bg = t1 if style == "bauhaus_gallery" else p.paper
    for r in (44, 72, 102, 134, 168):
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{p.primary}" stroke-width="{1.8 if r == 72 else 1.0}" opacity="0.65"/>')
    parts.append(f'<line x1="0" y1="{cy}" x2="{vw}" y2="{cy}" stroke="{t2}" stroke-width="1.3"/>')
    parts.append(f'<line x1="{cx}" y1="0" x2="{cx}" y2="{vh}" stroke="{t2}" stroke-width="1.3"/>')
    for ang_d in (30, 150, 210, 330):
        rad = math.radians(ang_d)
        sx, sy = cx + 124 * math.cos(rad), cy + 88 * math.sin(rad)
        parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="20" fill="{p.primary}"/>')
        parts.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="7" fill="{p.paper}"/>')
    parts.extend([
        f'<circle cx="{cx}" cy="{cy}" r="42" fill="{p.accent}"/>',
        f'<circle cx="{cx}" cy="{cy}" r="14" fill="{p.paper}"/>',
    ])
    return _wrap_svg(vw, vh, w, h, "".join(parts), bg, alt, border_col=t2)


# =============================================================================
# PUBLIC ROUTER
# =============================================================================

def render_generative_art(
    spec: Dict[str, Any],
    vs: VisualSystem,
    w: int = 460,
    h: int = 168,
    default_art_style: str = "bauhaus_gallery",
) -> str:
    """Compile a declarative generative art `illustration_spec` into a pure-Python SVG poster."""
    p = vs.palette
    style = str(spec.get("art_style") or default_art_style or "bauhaus_gallery").strip().lower()
    if style not in GENERATIVE_ART_STYLES:
        style = "bauhaus_gallery"
    scene = str(spec.get("scene") or "cover_poster").strip().lower()
    alt = str(spec.get("alt_text") or f"Generative editorial art ({style}: {scene})")

    # Smooth upgrade mapping if a deck sets `art_style` globally with legacy scene names
    scene_alias = {
        "cover_duet": "cover_poster",
        "split_flow": "contrast_order",
        "trio_chain": "contrast_tension",
        "balance_scale": "equilibrium_poster",
        "stage_vignette": "stage_series",
        "hub_orbit": "orbital_matrix",
    }
    scene = scene_alias.get(scene, scene)

    if scene == "cover_poster":
        if style == "fmcg_pop_kinetic":
            return _cover_fmcg(p, w, h, alt)
        if style == "editorial_risograph":
            return _cover_risograph(p, w, h, alt)
        if style == "topo_guilloche":
            return _cover_topo(p, w, h, alt)
        return _cover_bauhaus(p, w, h, alt)

    if scene == "contrast_order":
        return _contrast_plate(style, False, p, w, h, alt)

    if scene == "contrast_tension":
        return _contrast_plate(style, True, p, w, h, alt)

    if scene == "stage_series":
        stage = int(spec.get("stage") or 1)
        return _stage_series_art(style, stage, p, w, h, alt)

    if scene == "equilibrium_poster":
        tilt = str(spec.get("tilt") or "right_heavier").strip().lower()
        return _equilibrium_art(style, tilt, p, w, h, alt)

    return _orbital_art(style, p, w, h, alt)

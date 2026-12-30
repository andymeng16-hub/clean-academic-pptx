#!/usr/bin/env python3
"""
Publication-Grade Academic, think-cell & Project Management Chart Factory (chart_factory.py)

Generates 300-DPI Tufte-minimalist Matplotlib figures and LaTeX mathtext
equation images locked strictly to the deck's VisualSystem (1 Primary +
1 Accent + Neutrals, <= 2 font families, zero top/right spines, zero chartjunk,
strict leading-zero decimal formatting like 0.04 / -0.04).

Supported chart types:
Academic Quantitative:
  - event_study         : DiD / Staggered Event-Study with 95% CIs
  - bar_comparison      : Horizontal/vertical minimalist bar comparison
  - line_series         : Multi-series trend lines with direct end labels

think-cell Analytical Charts:
  - waterfall_bridge    : Bridge / Waterfall chart with step connectors & total delta arrow
  - stacked_bar_cagr    : Stacked column chart with total labels, CAGR & level-difference arrows
  - clustered_diff_bar  : Clustered bars with orthogonal pairwise delta brackets
  - marimekko           : Variable-width Mekko (Marimekko) 100% composition chart
  - butterfly_tornado   : Centered sensitivity / tornado / decomposition chart

Project Management Analytics:
  - evm_burndown        : Earned Value Management (PV / EV / AC) & SPI/CPI tracking
  - risk_matrix         : Quantitative Likelihood (0.00-1.00) x Impact Risk Matrix
"""

from __future__ import annotations

import argparse
import math
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Sequence

if "MPLCONFIGDIR" not in os.environ:
    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "mpl_editorial_cache")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np

from design_tokens import VisualSystem, format_decimal, get_visual_system, hex_to_rgb


def _blend_hex(hex_a: str, hex_b: str, weight_a: float) -> str:
    """Create a restrained tonal tint strictly between Primary/Muted and Paper (no new hues)."""
    ra, ga, ba = hex_to_rgb(hex_a)
    rb, gb, bb = hex_to_rgb(hex_b)
    r = int(round(ra * weight_a + rb * (1.0 - weight_a)))
    g = int(round(ga * weight_a + gb * (1.0 - weight_a)))
    b = int(round(ba * weight_a + bb * (1.0 - weight_a)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _series_tonal_palette(vs: VisualSystem, n: int, focal_idx: int | None = None) -> List[str]:
    """
    Generate tone-on-tone monochromatic series shades strictly within the locked visual system.
    When the palette defines an explicit fashion `chart_ramp` (e.g., Riviera Celadon, Normandy
    Periwinkle, Fjord Ultramarine), sample cleanly along its luminance ladder while keeping
    the focal series pinned to the highest-contrast anchor/accent stop.
    """
    if vs.palette.chart_ramp:
        ramp = list(vs.palette.chart_ramp)
        # Distribute n non-focal series cleanly along mid-to-light tonal steps
        non_focal_steps = ramp[2:] if len(ramp) >= 4 else ramp[1:]
        colors: List[str] = []
        nf_ptr = 0
        for i in range(n):
            if focal_idx is not None and i == focal_idx:
                colors.append(ramp[0])
            else:
                colors.append(non_focal_steps[nf_ptr % len(non_focal_steps)])
                nf_ptr += 1
        return colors

    base_shades = [
        vs.palette.primary,
        _blend_hex(vs.palette.primary, vs.palette.paper, 0.65),
        vs.palette.muted,
        _blend_hex(vs.palette.muted, vs.palette.paper, 0.55),
        vs.palette.hairline,
    ]
    colors = [base_shades[i % len(base_shades)] for i in range(n)]
    if focal_idx is not None and 0 <= focal_idx < n:
        colors[focal_idx] = vs.palette.accent
    return colors


def _apply_editorial_rc(vs: VisualSystem) -> None:
    # Unified EN + CJK font fallback chain (zero EN/ZH branching; full CJK coverage + ASCII minus avoids U+2212 warnings)
    sans_chain: List[str] = []
    for fam in (
        vs.fonts.body,
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "Hiragino Sans GB",
        "PingFang SC",
        "Microsoft YaHei",
        "STHeiti",
        "Source Sans 3",
        "Inter",
        "PT Sans",
        "DejaVu Sans",
    ):
        if fam and fam not in sans_chain:
            sans_chain.append(fam)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": sans_chain,
            "axes.unicode_minus": False,
            "mathtext.fontset": "stix",
            "axes.edgecolor": vs.palette.muted,
            "axes.linewidth": 0.7,
            "axes.labelcolor": vs.palette.ink,
            "axes.titlesize": 14.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 12.5,
            "xtick.color": vs.palette.muted,
            "ytick.color": vs.palette.muted,
            "xtick.labelsize": 11.5,
            "ytick.labelsize": 11.5,
            "legend.fontsize": 11.2,
            "figure.facecolor": vs.palette.paper,
            "axes.facecolor": vs.palette.paper,
            "savefig.facecolor": vs.palette.paper,
            "savefig.edgecolor": "none",
            "axes.unicode_minus": False,
        }
    )


def _clean_axes(ax: plt.Axes, vs: VisualSystem, y_grid: bool = True, x_grid: bool = False) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(vs.palette.muted)
    ax.spines["bottom"].set_color(vs.palette.muted)
    ax.tick_params(axis="both", which="both", length=3.5, width=0.7, color=vs.palette.muted)
    if y_grid:
        ax.yaxis.grid(True, linestyle="-", linewidth=0.45, color=vs.palette.hairline, alpha=0.85)
        ax.set_axisbelow(True)
    if x_grid:
        ax.xaxis.grid(True, linestyle="-", linewidth=0.45, color=vs.palette.hairline, alpha=0.85)
        ax.set_axisbelow(True)


def _leading_zero_formatter(decimals: int = 2, suffix: str = "") -> FuncFormatter:
    return FuncFormatter(lambda v, _: format_decimal(v, decimals=decimals, signed=False, suffix=suffix))


def _draw_thinkcell_level_arrow(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    y_bridge: float,
    label: str,
    vs: VisualSystem,
    color: str | None = None,
) -> None:
    """Draw a signature think-cell orthogonal level-difference / CAGR arrow cleanly above bars."""
    col = color or vs.palette.accent
    # Vertical leg from bar 1 top up to bridge, horizontal bridge, vertical arrow down to bar 2 top
    ax.plot([x1, x1], [y1, y_bridge], color=col, linewidth=1.1, zorder=5)
    ax.plot([x1, x2], [y_bridge, y_bridge], color=col, linewidth=1.1, zorder=5)
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x2, y_bridge),
        arrowprops={"arrowstyle": "-|>,head_length=0.45,head_width=0.25", "color": col, "lw": 1.1},
        zorder=5,
    )
    mid_x = (x1 + x2) / 2.0
    ax.text(
        mid_x,
        y_bridge,
        f"  {label}  ",
        color=col,
        fontsize=11.5,
        fontweight="bold",
        ha="center",
        va="center",
        bbox={"boxstyle": "square,pad=0.14", "facecolor": vs.palette.paper, "edgecolor": col, "linewidth": 0.75},
        zorder=6,
    )


# =============================================================================
# 1. ACADEMIC QUANTITATIVE CHARTS
# =============================================================================

def render_event_study(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    periods = np.asarray(spec["periods"], dtype=float)
    estimates = np.asarray(spec["estimates"], dtype=float)
    ci_low = np.asarray(spec["ci_low"], dtype=float)
    ci_high = np.asarray(spec["ci_high"], dtype=float)
    cutoff = float(spec.get("cutoff", -0.5))
    decimals = int(spec.get("decimals", 2))

    ax.axhline(0.0, color=vs.palette.muted, linewidth=0.85, linestyle="-", zorder=1)
    ax.axvline(cutoff, color=vs.palette.accent, linewidth=1.0, linestyle="--", alpha=0.85, zorder=1)

    pre_mask = periods < cutoff
    post_mask = periods >= cutoff

    if np.any(pre_mask):
        yerr_pre = np.vstack([estimates[pre_mask] - ci_low[pre_mask], ci_high[pre_mask] - estimates[pre_mask]])
        ax.errorbar(
            periods[pre_mask], estimates[pre_mask], yerr=yerr_pre, fmt="o",
            color=vs.palette.primary, ecolor=vs.palette.muted, elinewidth=1.2, capsize=3.0, markersize=5.2, zorder=3,
        )

    if np.any(post_mask):
        yerr_post = np.vstack([estimates[post_mask] - ci_low[post_mask], ci_high[post_mask] - estimates[post_mask]])
        ax.errorbar(
            periods[post_mask], estimates[post_mask], yerr=yerr_post, fmt="s",
            color=vs.palette.accent, ecolor=vs.palette.accent, elinewidth=1.4, capsize=3.2, markersize=5.6, zorder=4,
        )
        ax.plot(periods[post_mask], estimates[post_mask], color=vs.palette.accent, linewidth=1.1, alpha=0.65, zorder=2)

    y_top = ax.get_ylim()[1]
    ax.text(
        cutoff + 0.14, y_top * 0.92, spec.get("cutoff_label", "Policy Adoption (t = 0)"),
        color=vs.palette.accent, fontsize=11.5, fontweight="bold", va="top", ha="left",
    )

    # ABS 4* Event-Study Non-Negotiable: explicitly annotate joint pre-trend p-value & omitted reference period
    if spec.get("pretrend_p") is not None:
        p_txt = f"Joint Pre-Trend Wald p = {format_decimal(float(spec['pretrend_p']), 2)}"
        ax.text(
            0.02, 0.96, p_txt, transform=ax.transAxes,
            fontsize=11.5, fontweight="bold", color=vs.palette.primary, va="top", ha="left",
        )
    if spec.get("ref_period") is not None:
        ref_t = float(spec["ref_period"])
        ax.annotate(
            spec.get("ref_label", f"Ref. (t = {int(ref_t)})"),
            xy=(ref_t, 0.0),
            xytext=(ref_t - 0.15, ax.get_ylim()[0] * 0.65),
            fontsize=11.0, color=vs.palette.muted, ha="center",
            arrowprops={"arrowstyle": "->", "color": vs.palette.muted, "lw": 0.7},
        )

    if spec.get("highlight_annotation"):
        ha = spec["highlight_annotation"]
        ax.annotate(
            ha["text"],
            xy=(ha["x"], ha["y"]),
            xytext=(ha.get("tx", ha["x"] - 1.2), ha.get("ty", ha["y"] + 0.04)),
            fontsize=11.5,
            color=vs.palette.primary,
            fontweight="bold",
            arrowprops={"arrowstyle": "->", "color": vs.palette.muted, "lw": 0.8},
        )

    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals))
    ax.set_xlabel(spec.get("xlabel", "Event Time Relative To Policy Adoption (Quarters)"), labelpad=7)
    ax.set_ylabel(spec.get("ylabel", "Treatment Effect Estimate (95% CI)"), labelpad=7)
    ax.set_xticks(periods)
    if spec.get("xtick_labels"):
        ax.set_xticklabels(spec["xtick_labels"])
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_bar_comparison(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    horizontal = bool(spec.get("horizontal", True))
    _clean_axes(ax, vs, y_grid=not horizontal, x_grid=horizontal)

    labels: Sequence[str] = spec["labels"]
    values = np.asarray(spec["values"], dtype=float)
    focal_idx = set(spec.get("focal_indices", [len(labels) - 1]))
    colors = [vs.palette.accent if i in focal_idx else vs.palette.primary for i in range(len(labels))]
    decimals = int(spec.get("decimals", 2))
    signed = bool(spec.get("signed", False))
    suffix = spec.get("suffix", "")
    val_fmt = spec.get("value_format")

    pos = np.arange(len(labels))
    if horizontal:
        bars = ax.barh(pos, values, height=0.52, color=colors, edgecolor="none")
        ax.set_yticks(pos)
        ax.set_yticklabels(labels, color=vs.palette.ink, fontsize=12.0)
        ax.invert_yaxis()
        max_v = float(np.max(np.abs(values))) if len(values) else 1.0
        ax.set_xlim(0, max_v * 1.22)
        ax.xaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
        for i, (bar, v) in enumerate(zip(bars, values)):
            lbl = val_fmt.format(v) if val_fmt else format_decimal(v, decimals=decimals, signed=signed, suffix=suffix)
            ax.text(
                v + max_v * 0.025, bar.get_y() + bar.get_height() / 2.0, lbl,
                va="center", ha="left", fontsize=11.5,
                fontweight="bold" if i in focal_idx else "normal",
                color=vs.palette.accent if i in focal_idx else vs.palette.ink,
            )
        ax.set_xlabel(spec.get("xlabel", ""), labelpad=6)
    else:
        bars = ax.bar(pos, values, width=0.52, color=colors, edgecolor="none")
        ax.set_xticks(pos)
        ax.set_xticklabels(labels, color=vs.palette.ink, fontsize=11.5)
        max_v = float(np.max(values)) if len(values) else 1.0
        ax.set_ylim(0, max_v * 1.22)
        ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
        for i, (bar, v) in enumerate(zip(bars, values)):
            lbl = val_fmt.format(v) if val_fmt else format_decimal(v, decimals=decimals, signed=signed, suffix=suffix)
            ax.text(
                bar.get_x() + bar.get_width() / 2.0, v + max_v * 0.025, lbl,
                va="bottom", ha="center", fontsize=11.5,
                fontweight="bold" if i in focal_idx else "normal",
                color=vs.palette.accent if i in focal_idx else vs.palette.ink,
            )
        ax.set_ylabel(spec.get("ylabel", ""), labelpad=6)

    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    if spec.get("annotations"):
        _draw_chart_annotations(ax, spec["annotations"], vs)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def _draw_chart_annotations(ax, annotations: Sequence[Dict[str, Any]], vs: VisualSystem) -> None:
    """Draw crisp sharp-cornered in-chart storytelling callouts with smooth curved leader arrows."""
    e_cols = vs.palette.get_entity_colors()
    e_tints = vs.palette.get_entity_tints()
    for ann in annotations:
        x = float(ann["x"])
        y = float(ann["y"])
        tx = float(ann.get("tx", x))
        ty = float(ann.get("ty", y))
        rad = float(ann.get("rad", 0.22))
        ent = ann.get("entity")
        if ent is not None:
            e_idx = int(ent) % len(e_cols)
            col = e_cols[e_idx]
            bg = e_tints[e_idx]
        else:
            col = vs.palette.accent
            bg = _blend_hex(vs.palette.accent, vs.palette.paper, 0.12)
        filled = bool(ann.get("filled", True))
        ax.annotate(
            str(ann.get("text", "")),
            xy=(x, y),
            xytext=(tx, ty),
            ha=ann.get("ha", "center"),
            va=ann.get("va", "center"),
            fontsize=float(ann.get("fontsize", 10.2)),
            fontweight="bold",
            color=vs.palette.ink if filled else col,
            bbox={
                "boxstyle": "square,pad=0.34",
                "facecolor": bg if filled else vs.palette.paper,
                "edgecolor": col,
                "linewidth": 0.95,
            },
            arrowprops={
                "arrowstyle": "-|>,head_width=0.22,head_length=0.34",
                "color": col,
                "lw": 1.15,
                "connectionstyle": f"arc3,rad={rad}",
                "shrinkA": 2,
                "shrinkB": 4,
            },
            zorder=8,
        )


def render_line_series(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    x_labels = spec.get("x_labels")
    if x_labels:
        x = np.arange(len(x_labels), dtype=float)
    else:
        x = np.asarray(spec["x"], dtype=float)
    series_list = spec["series"]
    x_span = float(np.max(x) - np.min(x)) if len(x) > 1 else 1.0
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")
    e_cols = vs.palette.get_entity_colors()
    hide_end = bool(spec.get("hide_end_labels", False))

    for idx, s in enumerate(series_list):
        y = np.asarray(s["y"], dtype=float)
        is_baseline = bool(s.get("baseline", False))
        ent = s.get("entity")
        is_focal = bool(s.get("focal", idx == 0 and ent is None and not is_baseline))
        if is_baseline:
            color = _blend_hex(vs.palette.muted, vs.palette.paper, 0.42)
            lw = 1.25
            ls = "-"
            ms = 0.0
        elif ent is not None:
            ei = int(ent) % len(e_cols)
            color = e_cols[ei]
            _lws = (2.2, 1.9, 2.5, 1.7)
            _lss = ("-", "--", "-", ":")
            lw = _lws[ei % 4]
            ls = _lss[ei % 4]
            ms = 3.8 if len(x) <= 12 else 0.0
        else:
            color = vs.palette.accent if is_focal else (vs.palette.primary if idx == 1 else vs.palette.muted)
            lw = 2.2 if is_focal else 1.4
            ls = "-" if is_focal else ("--" if idx >= 2 else "-")
            ms = 4.0 if is_focal else 3.2
        ax.plot(
            x, y, color=color, linewidth=lw, linestyle=ls,
            marker="o" if ms > 0 else None, markersize=ms,
            zorder=2 if is_baseline else (4 if (is_focal or ent is not None) else 3),
        )
        if not hide_end and not is_baseline and s.get("label"):
            ax.text(
                x[-1] + x_span * 0.03, y[-1], s["label"],
                color=color, fontsize=11.0, fontweight="bold" if (is_focal or ent is not None) else "normal", va="center", ha="left",
            )

    if x_labels:
        ax.set_xticks(x)
        ax.set_xticklabels(x_labels, fontsize=10.8)
    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
    if spec.get("ylim"):
        ax.set_ylim(float(spec["ylim"][0]), float(spec["ylim"][1]))
    right_pad = 0.06 if hide_end else 0.25
    ax.set_xlim(float(np.min(x)), float(np.max(x)) + x_span * right_pad)
    if spec.get("xlabel"):
        ax.set_xlabel(spec["xlabel"], labelpad=6)
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)
    if spec.get("annotations"):
        _draw_chart_annotations(ax, spec["annotations"], vs)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 2. THINK-CELL ANALYTICAL CHARTS
# =============================================================================

def render_waterfall_bridge(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    think-cell Style Waterfall / Bridge Chart:
    - Step items: [{"label": "Baseline", "value": 0.42, "kind": "total"},
                   {"label": "Reallocation", "value": 0.14, "kind": "delta"},
                   {"label": "Spillover", "value": -0.04, "kind": "delta"},
                   {"label": "Post-Policy", "value": 0.52, "kind": "total"}]
    - Draws exact hairline step connectors, signed leading-zero labels (0.04, -0.04),
      and optional overall delta / bridge arrow across start and end totals.
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False)
    ax.spines["left"].set_visible(False)
    ax.yaxis.set_visible(False)

    steps = spec["steps"]
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")
    n = len(steps)
    xs = np.arange(n, dtype=float)
    bar_w = 0.54

    running = 0.0
    bottoms: List[float] = []
    heights: List[float] = []
    tops: List[float] = []
    colors: List[str] = []

    for s in steps:
        kind = s.get("kind", "delta")
        val = float(s["value"])
        if kind == "total":
            b = 0.0
            h = val
            running = val
            col = vs.palette.primary
        else:
            if val >= 0:
                b = running
                h = val
                col = vs.palette.accent
            else:
                b = running + val
                h = -val
                col = _blend_hex(vs.palette.muted, vs.palette.paper, 0.78)
            running += val
        bottoms.append(b)
        heights.append(h)
        tops.append(running)
        colors.append(col)

    all_y_vals = bottoms + [b + h for b, h in zip(bottoms, heights)] + [0.0]
    y_min = min(all_y_vals)
    y_max = max(all_y_vals)
    y_span = max(0.05, y_max - y_min)

    if y_min < 0.0:
        ax.axhline(0.0, color=vs.palette.primary, linewidth=0.9, zorder=2)
    else:
        ax.spines["bottom"].set_color(vs.palette.primary)
        ax.spines["bottom"].set_linewidth(0.95)

    for i, s in enumerate(steps):
        ax.bar(xs[i], heights[i], bottom=bottoms[i], width=bar_w, color=colors[i], edgecolor="none", zorder=3)
        val = float(s["value"])
        kind = s.get("kind", "delta")
        lbl = format_decimal(val, decimals=decimals, signed=(kind == "delta"), suffix=suffix)

        if kind == "delta" and val < 0:
            ty = bottoms[i] - y_span * 0.045
            va = "top"
            tcol = vs.palette.muted
        else:
            ty = bottoms[i] + heights[i] + y_span * 0.032
            va = "bottom"
            tcol = vs.palette.accent if (kind == "delta" and val > 0) else vs.palette.primary

        ax.text(xs[i], ty, lbl, ha="center", va=va, fontsize=11.5, fontweight="bold", color=tcol, zorder=5)

        # Hairline step connector linking end of bar i to start of bar i+1
        if i < n - 1:
            conn_y = tops[i]
            ax.plot(
                [xs[i] + bar_w / 2.0, xs[i + 1] - bar_w / 2.0],
                [conn_y, conn_y],
                color=vs.palette.muted,
                linewidth=0.7,
                linestyle="--",
                zorder=2,
            )

    # Signature think-cell bridge arrow from first total to last total
    bridge_label = spec.get("bridge_label")
    top_margin = 0.20
    if bridge_label and n >= 2:
        y_start = bottoms[0] + heights[0] + y_span * 0.13
        y_end = bottoms[-1] + heights[-1] + y_span * 0.13
        y_bridge = y_max + y_span * 0.25
        _draw_thinkcell_level_arrow(ax, xs[0], y_start, xs[-1], y_end, y_bridge, bridge_label, vs)
        top_margin = 0.38

    y_bottom_lim = (y_min - y_span * 0.14) if y_min < 0.0 else 0.0
    ax.set_ylim(y_bottom_lim, y_max + y_span * top_margin)
    ax.set_xticks(xs)
    ax.set_xticklabels([s["label"] for s in steps], color=vs.palette.ink, fontsize=11.5)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_stacked_bar_cagr(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    think-cell Stacked Column Chart with:
    - Totals directly above every column
    - Direct segment values inside segments
    - Direct right-hand series labels (no legend box!)
    - Signature think-cell CAGR / level-difference arrows spanning specified bar indices
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False)
    ax.spines["left"].set_visible(False)
    ax.yaxis.set_visible(False)

    categories: Sequence[str] = spec["categories"]
    series = spec["series"]  # [{"label": "...", "values": [...], "focal": bool}]
    decimals = int(spec.get("decimals", 1))
    suffix = spec.get("suffix", "")
    n_cat = len(categories)
    xs = np.arange(n_cat, dtype=float)
    bar_w = 0.50

    focal_idx = next((i for i, s in enumerate(series) if s.get("focal")), len(series) - 1)
    colors = _series_tonal_palette(vs, len(series), focal_idx=focal_idx)

    bottoms = np.zeros(n_cat, dtype=float)
    totals = np.sum([np.asarray(s["values"], dtype=float) for s in series], axis=0)
    max_total = float(np.max(totals)) if n_cat else 1.0

    for s_idx, s in enumerate(series):
        vals = np.asarray(s["values"], dtype=float)
        col = colors[s_idx]
        ax.bar(xs, vals, bottom=bottoms, width=bar_w, color=col, edgecolor=vs.palette.paper, linewidth=0.8, zorder=3)
        # Segment labels inside bars where tall enough
        text_col = vs.palette.paper if s_idx in (0, focal_idx) else vs.palette.ink
        for i, v in enumerate(vals):
            if v >= max_total * 0.11:
                ax.text(
                    xs[i], bottoms[i] + v / 2.0, format_decimal(v, decimals=decimals, suffix=suffix),
                    ha="center", va="center", fontsize=11.0, fontweight="bold" if s_idx == focal_idx else "normal",
                    color=text_col, zorder=4,
                )
        # Direct right-hand series label aligned to final bar segment center
        ax.text(
            xs[-1] + bar_w / 2.0 + 0.14,
            bottoms[-1] + vals[-1] / 2.0,
            s["label"],
            ha="left", va="center", fontsize=11.5,
            fontweight="bold" if s_idx == focal_idx else "normal",
            color=vs.palette.accent if s_idx == focal_idx else vs.palette.primary,
        )
        bottoms += vals

    # Column total labels directly above each bar
    for i, tot in enumerate(totals):
        ax.text(
            xs[i], tot + max_total * 0.028, format_decimal(tot, decimals=decimals, suffix=suffix),
            ha="center", va="bottom", fontsize=12.0, fontweight="bold", color=vs.palette.primary, zorder=5,
        )

    # Signature think-cell CAGR or delta arrows
    arrows = spec.get("arrows") or []
    top_pad = 0.18
    for a_idx, arr in enumerate(arrows):
        i1 = int(arr.get("from", 0))
        i2 = int(arr.get("to", n_cat - 1))
        y_b = max_total * (1.20 + a_idx * 0.16)
        _draw_thinkcell_level_arrow(
            ax,
            xs[i1], totals[i1] + max_total * 0.10,
            xs[i2], totals[i2] + max_total * 0.10,
            y_b,
            arr["label"],
            vs,
            color=vs.palette.accent if a_idx == 0 else vs.palette.primary,
        )
        top_pad = max(top_pad, 0.34 + a_idx * 0.16)

    ax.set_xlim(-0.55, xs[-1] + 1.45)
    ax.set_ylim(0.0, max_total * (1.0 + top_pad))
    ax.set_xticks(xs)
    ax.set_xticklabels(categories, color=vs.palette.ink, fontsize=11.5)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_clustered_diff_bar(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    think-cell Clustered Bar Chart with Pairwise Orthogonal Difference Arrows:
    Compares Baseline vs. Focal series across groups with direct values & delta callouts.
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    categories = spec["categories"]
    baseline = np.asarray(spec["baseline"], dtype=float)
    focal = np.asarray(spec["focal"], dtype=float)
    base_lbl = spec.get("baseline_label", "Baseline")
    focal_lbl = spec.get("focal_label", "Treated")
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")
    diff_labels = spec.get("diff_labels")

    n = len(categories)
    xs = np.arange(n, dtype=float)
    w = 0.32
    max_v = float(max(np.max(baseline), np.max(focal))) if n else 1.0

    ax.bar(xs - w / 2.0, baseline, width=w, color=vs.palette.primary, label=base_lbl, zorder=3)
    ax.bar(xs + w / 2.0, focal, width=w, color=vs.palette.accent, label=focal_lbl, zorder=3)

    for i in range(n):
        ax.text(
            xs[i] - w / 2.0, baseline[i] + max_v * 0.02, format_decimal(baseline[i], decimals=decimals, suffix=suffix),
            ha="center", va="bottom", fontsize=11.0, color=vs.palette.primary,
        )
        ax.text(
            xs[i] + w / 2.0, focal[i] + max_v * 0.02, format_decimal(focal[i], decimals=decimals, suffix=suffix),
            ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=vs.palette.accent,
        )
        dlbl = diff_labels[i] if (diff_labels and i < len(diff_labels)) else format_decimal(focal[i] - baseline[i], decimals=decimals, signed=True, suffix=suffix)
        y_hi = max(baseline[i], focal[i])
        _draw_thinkcell_level_arrow(
            ax,
            xs[i] - w / 2.0, baseline[i] + max_v * 0.095,
            xs[i] + w / 2.0, focal[i] + max_v * 0.095,
            y_hi + max_v * 0.20,
            dlbl,
            vs,
        )

    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
    ax.set_ylim(0.0, max_v * 1.38)
    ax.set_xticks(xs)
    ax.set_xticklabels(categories, color=vs.palette.ink, fontsize=11.5)
    # Clean borderless inline series key at top-right (zero box!)
    ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=11.5)
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_marimekko(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    think-cell Marimekko (Mekko) Chart:
    Variable column widths encode category share; stacked heights sum to 100%.
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_yticks([])

    columns = spec["columns"]  # [{"label": "Small", "weight": 30, "segments": [20, 50, 30]}]
    seg_labels = spec["segment_labels"]
    focal_seg = int(spec.get("focal_segment", 0))
    colors = _series_tonal_palette(vs, len(seg_labels), focal_idx=focal_seg)

    total_w = sum(float(c["weight"]) for c in columns)
    gap = total_w * 0.012
    x_cursor = 0.0
    x_centers: List[float] = []
    x_tick_labels: List[str] = []

    for c in columns:
        w = float(c["weight"])
        segs = [float(v) for v in c["segments"]]
        seg_sum = sum(segs) or 1.0
        y_cursor = 0.0
        for s_idx, sval in enumerate(segs):
            h = (sval / seg_sum) * 100.0
            rect = Rectangle(
                (x_cursor, y_cursor), w, h,
                facecolor=colors[s_idx], edgecolor=vs.palette.paper, linewidth=1.2,
            )
            ax.add_patch(rect)
            if h >= 12.0 and (w / total_w) >= 0.10:
                tcol = vs.palette.paper if s_idx in (0, focal_seg) else vs.palette.ink
                ax.text(
                    x_cursor + w / 2.0, y_cursor + h / 2.0,
                    f"{format_decimal(h, 0)}%",
                    ha="center", va="center", fontsize=11.5,
                    fontweight="bold" if s_idx == focal_seg else "normal",
                    color=tcol,
                )
            y_cursor += h

        # Column top total/weight share
        share_pct = (w / total_w) * 100.0
        ax.text(
            x_cursor + w / 2.0, 102.5,
            c.get("top_label") or f"{format_decimal(share_pct, 1)}%",
            ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=vs.palette.primary,
        )
        x_centers.append(x_cursor + w / 2.0)
        x_tick_labels.append(c["label"])
        x_cursor += w + gap

    # Direct right-side segment labels aligned to rightmost column
    last_segs = [float(v) for v in columns[-1]["segments"]]
    last_sum = sum(last_segs) or 1.0
    y_c = 0.0
    for s_idx, sval in enumerate(last_segs):
        h = (sval / last_sum) * 100.0
        ax.text(
            x_cursor + total_w * 0.02, y_c + h / 2.0, seg_labels[s_idx],
            ha="left", va="center", fontsize=11.5,
            fontweight="bold" if s_idx == focal_seg else "normal",
            color=vs.palette.accent if s_idx == focal_seg else vs.palette.primary,
        )
        y_c += h

    ax.set_xlim(-total_w * 0.02, x_cursor + total_w * 0.24)
    ax.set_ylim(-4.0, 114.0)
    ax.set_xticks(x_centers)
    ax.set_xticklabels(x_tick_labels, color=vs.palette.ink, fontsize=11.5)
    ax.tick_params(axis="x", length=0)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_butterfly_tornado(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    think-cell Tornado / Sensitivity Chart centered around 0.00 (or baseline value).
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False, x_grid=True)
    ax.spines["left"].set_visible(False)

    labels = spec["labels"]
    low_vals = np.asarray(spec["low_values"], dtype=float)
    high_vals = np.asarray(spec["high_values"], dtype=float)
    base = float(spec.get("baseline", 0.0))
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")

    pos = np.arange(len(labels))
    ax.axvline(base, color=vs.palette.primary, linewidth=1.0, zorder=4)
    ax.barh(pos, low_vals - base, left=base, height=0.52, color=vs.palette.primary, label=spec.get("low_label", "Downside"), zorder=3)
    ax.barh(pos, high_vals - base, left=base, height=0.52, color=vs.palette.accent, label=spec.get("high_label", "Upside"), zorder=3)

    span = max(0.05, float(np.max(high_vals) - np.min(low_vals)))
    for i in range(len(labels)):
        ax.text(
            low_vals[i] - span * 0.025, pos[i], format_decimal(low_vals[i], decimals=decimals, signed=(base == 0.0), suffix=suffix),
            ha="right", va="center", fontsize=11.5, color=vs.palette.primary,
        )
        ax.text(
            high_vals[i] + span * 0.025, pos[i], format_decimal(high_vals[i], decimals=decimals, signed=(base == 0.0), suffix=suffix),
            ha="left", va="center", fontsize=11.5, fontweight="bold", color=vs.palette.accent,
        )

    ax.set_yticks(pos)
    ax.set_yticklabels(labels, color=vs.palette.ink, fontsize=11.5)
    ax.invert_yaxis()
    ax.set_xlim(float(np.min(low_vals)) - span * 0.20, float(np.max(high_vals)) + span * 0.20)
    ax.xaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
    ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.0, 1.09), ncol=2, fontsize=11.5)
    if spec.get("xlabel"):
        ax.set_xlabel(spec["xlabel"], labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=18)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 3. PROJECT MANAGEMENT ANALYTICAL CHARTS (EVM & RISK MATRIX)
# =============================================================================

def render_evm_burndown(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Earned Value Management (PV, EV, AC) tracking curve with SPI/CPI indices."""
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    periods = spec["periods"]
    xs = np.arange(len(periods), dtype=float)
    pv = np.asarray(spec["planned_value"], dtype=float)
    ev = np.asarray(spec["earned_value"], dtype=float)
    ac = np.asarray(spec["actual_cost"], dtype=float)
    status_idx = len(ev) - 1
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")

    ax.plot(xs, pv, color=vs.palette.muted, linewidth=1.5, linestyle="--", marker="o", markersize=3.2)
    ax.plot(xs[: len(ev)], ev, color=vs.palette.accent, linewidth=2.2, marker="s", markersize=4.5)
    ax.plot(xs[: len(ac)], ac, color=vs.palette.primary, linewidth=1.7, marker="^", markersize=4.0)
    ax.axvline(status_idx, color=vs.palette.hairline, linewidth=1.0, linestyle=":")

    # Direct labels with anti-collision vertical nudge (zero legend clutter)
    y_range = max(0.1, float(np.max(pv)))
    ev_y = float(ev[-1])
    ac_y = float(ac[-1])
    if abs(ev_y - ac_y) < y_range * 0.075:
        mid = (ev_y + ac_y) / 2.0
        half = y_range * 0.042
        if ev_y >= ac_y:
            ev_y, ac_y = mid + half, mid - half
        else:
            ev_y, ac_y = mid - half, mid + half

    ax.text(xs[-1] + 0.14, pv[-1], "Planned Value (PV)", color=vs.palette.muted, fontsize=11.5, va="center")
    ax.text(xs[status_idx] + 0.14, ev_y, f"Earned Value (EV = {format_decimal(ev[-1], decimals, suffix=suffix)})", color=vs.palette.accent, fontsize=11.5, fontweight="bold", va="center")
    ax.text(xs[len(ac) - 1] + 0.14, ac_y, f"Actual Cost (AC = {format_decimal(ac[-1], decimals, suffix=suffix)})", color=vs.palette.primary, fontsize=11.5, va="center")

    spi = ev[-1] / pv[status_idx] if pv[status_idx] else 1.0
    cpi = ev[-1] / ac[-1] if ac[-1] else 1.0
    ax.text(
        0.02, 0.94,
        f"SPI = {format_decimal(spi, 2)}   |   CPI = {format_decimal(cpi, 2)}",
        transform=ax.transAxes,
        fontsize=11.5, fontweight="bold", color=vs.palette.primary, va="top",
    )

    ax.set_xticks(xs)
    ax.set_xticklabels(periods, fontsize=11.5)
    ax.set_xlim(-0.3, xs[-1] + 2.3)
    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals=decimals, suffix=suffix))
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_risk_matrix(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Quantitative Probability (0.00-1.00) x Impact (0.00-1.00) Editorial Risk Matrix."""
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False, x_grid=False)

    # 4x4 hairline risk grid; subtle tint ONLY in upper-right critical exposure quadrant
    for v in (0.25, 0.50, 0.75, 1.00):
        ax.axhline(v, color=vs.palette.hairline, linewidth=0.6, zorder=1)
        ax.axvline(v, color=vs.palette.hairline, linewidth=0.6, zorder=1)
    ax.add_patch(
        Rectangle((0.50, 0.50), 0.50, 0.50, facecolor=_blend_hex(vs.palette.accent, vs.palette.paper, 0.11), edgecolor="none", zorder=0)
    )
    ax.text(0.98, 0.97, "High Exposure Zone", ha="right", va="top", fontsize=11.0, fontweight="bold", color=vs.palette.accent)

    for r in spec["risks"]:
        px = float(r["impact"])
        py = float(r["probability"])
        is_hi = px >= 0.50 and py >= 0.50
        col = vs.palette.accent if is_hi else vs.palette.primary
        ax.scatter([px], [py], s=58, color=col, marker="s" if is_hi else "o", zorder=4)
        align_r = px >= 0.65
        ax.text(
            px + (-0.022 if align_r else 0.022), py + 0.015,
            f"{r['id']}: {r['label']}",
            fontsize=11.0, fontweight="bold" if is_hi else "normal", color=col,
            va="bottom", ha="right" if align_r else "left", zorder=5,
        )

    ax.set_xlim(0.0, 1.05)
    ax.set_ylim(0.0, 1.05)
    ax.set_xticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.xaxis.set_major_formatter(_leading_zero_formatter(2))
    ax.yaxis.set_major_formatter(_leading_zero_formatter(2))
    ax.set_xlabel(spec.get("xlabel", "Schedule And Scope Impact Index (0.00-1.00)"), labelpad=6)
    ax.set_ylabel(spec.get("ylabel", "Occurrence Probability (0.00-1.00)"), labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 4. EDITORIAL DATA-VIZ EXTENSIONS (AREA+LINE, COMBO, TARGET BAND, RADAR, BUBBLE, TREEMAP, DONUT)
# =============================================================================

def render_area_line_combo(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Dual-variable Area (driver/input intensity) + Line (response/outcome) chart.
    Supports both single-entity legacy mode (`area_values`, `line_values`) and
    multi-entity storytelling mode (`entities` with translucent area waves + overlaid curves + peak callouts).
    """
    _apply_editorial_rc(vs)
    fig, ax1 = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax1, vs, y_grid=True)

    x_labels = spec["x_labels"]
    xs = np.arange(len(x_labels), dtype=float)
    area_dec = int(spec.get("area_decimals", 1))
    line_dec = int(spec.get("line_decimals", 2))

    entities = spec.get("entities")
    if entities:
        e_cols = vs.palette.get_entity_colors()
        ax2 = ax1.twinx()
        ax2.spines["top"].set_visible(False)
        ax2.spines["left"].set_visible(False)
        ax2.spines["right"].set_color(vs.palette.hairline)
        ax2.spines["right"].set_linewidth(0.75)

        max_a, max_l = 1.0, 1.0
        legend_items = []
        _lws = (2.1, 1.9, 2.5, 1.7)
        _lss = ("-", "--", "-", ":")
        for idx, ent in enumerate(entities):
            ec_idx = int(ent.get("entity", idx)) % len(e_cols)
            col = e_cols[ec_idx]
            is_acc = col.upper() == vs.palette.accent.upper()
            a_vals = np.asarray(ent["area_values"], dtype=float)
            l_vals = np.asarray(ent["line_values"], dtype=float)
            if len(a_vals):
                max_a = max(max_a, float(np.max(a_vals)))
            if len(l_vals):
                max_l = max(max_l, float(np.max(l_vals)))
            ax1.fill_between(xs, 0.0, a_vals, color=col, alpha=0.18 if is_acc else 0.10, zorder=1)
            ax1.plot(xs, a_vals, color=col, linewidth=0.90, alpha=0.45, zorder=2)
            ax2.plot(
                xs, l_vals, color=col, linewidth=_lws[ec_idx % 4], linestyle=_lss[ec_idx % 4],
                marker="o", markersize=3.8 if len(xs) <= 16 else 0.0, zorder=4,
            )
            legend_items.append((ent.get("label", f"S{idx+1}"), col))

        ax1.set_ylabel(spec.get("area_label", "Driver Intensity"), color=vs.palette.muted, labelpad=6)
        ax1.yaxis.set_major_formatter(_leading_zero_formatter(area_dec))
        ax1.set_ylim(0.0, max_a * 1.28)
        ax2.set_ylabel(spec.get("line_label", "Response Metric"), color=vs.palette.ink, labelpad=6)
        ax2.tick_params(axis="y", colors=vs.palette.ink, length=3.5, width=0.7)
        ax2.yaxis.set_major_formatter(_leading_zero_formatter(line_dec))
        ax2.set_ylim(0.0, max_l * 1.32)

        if spec.get("annotations"):
            _draw_chart_annotations(ax2, spec["annotations"], vs)

        # Clean inline legend strip at top (zero box)
        lx = 0.01
        ax1.text(lx, 1.035, f"■ {spec.get('area_label', 'Area')}", transform=ax1.transAxes, fontsize=10.2, color=vs.palette.muted, fontweight="bold")
        lx += 0.22
        ax1.text(lx, 1.035, f"●— {spec.get('line_label', 'Line')}", transform=ax1.transAxes, fontsize=10.2, color=vs.palette.ink, fontweight="bold")
        lx += 0.24
        for lbl_e, col_e in legend_items:
            ax1.text(lx, 1.035, f"● {lbl_e}", transform=ax1.transAxes, fontsize=10.2, color=col_e, fontweight="bold")
            lx += max(0.10, len(lbl_e) * 0.025 + 0.06)

        step_tick = max(1, len(xs) // 8)
        ax1.set_xticks(xs[::step_tick])
        ax1.set_xticklabels([x_labels[i] for i in range(0, len(x_labels), step_tick)], fontsize=10.8)
        if spec.get("xlabel"):
            ax1.set_xlabel(spec["xlabel"], labelpad=6)
        if spec.get("title"):
            ax1.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=30)

        fig.tight_layout(pad=0.65)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
        plt.close(fig)
        return out_path

    area_vals = np.asarray(spec["area_values"], dtype=float)
    line_vals = np.asarray(spec["line_values"], dtype=float)

    # Tonal area fill (driver)
    area_fill = _blend_hex(vs.palette.primary, vs.palette.paper, 0.22)
    ax1.fill_between(xs, 0.0, area_vals, color=area_fill, zorder=1)
    ax1.plot(xs, area_vals, color=vs.palette.primary, linewidth=1.2, alpha=0.85, zorder=2)
    ax1.set_ylabel(spec.get("area_label", "Driver Intensity"), color=vs.palette.primary, labelpad=6)
    ax1.tick_params(axis="y", colors=vs.palette.primary)
    ax1.yaxis.set_major_formatter(_leading_zero_formatter(area_dec))
    ax1.set_ylim(0.0, float(np.max(area_vals)) * 1.24 if len(area_vals) else 1.0)

    # Secondary crisp Accent line (outcome / lagged response)
    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_color(vs.palette.accent)
    ax2.spines["right"].set_linewidth(0.75)
    ax2.plot(xs, line_vals, color=vs.palette.accent, linewidth=2.2, marker="o", markersize=4.6, zorder=4)
    ax2.set_ylabel(spec.get("line_label", "Response Metric"), color=vs.palette.accent, labelpad=6)
    ax2.tick_params(axis="y", colors=vs.palette.accent, length=3.5, width=0.7)
    ax2.yaxis.set_major_formatter(_leading_zero_formatter(line_dec))
    ax2.set_ylim(0.0, float(np.max(line_vals)) * 1.28 if len(line_vals) else 1.0)

    # Optional peak/lag annotation
    if spec.get("annotation"):
        ann = spec["annotation"]
        ax2.annotate(
            ann["text"],
            xy=(float(ann["x"]), float(ann["y"])),
            xytext=(float(ann.get("tx", ann["x"] - 1.2)), float(ann.get("ty", float(ann["y"]) * 1.15))),
            fontsize=11.5,
            fontweight="bold",
            color=vs.palette.accent,
            arrowprops={"arrowstyle": "->", "color": vs.palette.accent, "lw": 0.9},
            zorder=6,
        )

    # Direct clean top-right inline key (no box)
    ax1.text(0.01, 1.03, f"■ {spec.get('area_label', 'Driver')}", transform=ax1.transAxes, fontsize=11.0, color=vs.palette.primary, fontweight="bold")
    ax1.text(0.32, 1.03, f"— {spec.get('line_label', 'Response')}", transform=ax1.transAxes, fontsize=11.0, color=vs.palette.accent, fontweight="bold")

    ax1.set_xticks(xs)
    ax1.set_xticklabels(x_labels, fontsize=11.5)
    if spec.get("xlabel"):
        ax1.set_xlabel(spec["xlabel"], labelpad=6)
    if spec.get("title"):
        ax1.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=22)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_combo_bar_line(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Consulting-style Bar + Line combo chart (monochromatic tonal ramp bars + Accent trend line)."""
    _apply_editorial_rc(vs)
    fig, ax1 = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax1, vs, y_grid=True)

    categories = spec["categories"]
    bar_vals = np.asarray(spec["bar_values"], dtype=float)
    line_vals = np.asarray(spec["line_values"], dtype=float)
    xs = np.arange(len(categories), dtype=float)
    bar_dec = int(spec.get("bar_decimals", 2))
    line_dec = int(spec.get("line_decimals", 2))
    bar_sfx = spec.get("bar_suffix", "")
    line_sfx = spec.get("line_suffix", "")

    # Subtle monochromatic ramp across bars (light -> deep primary, or focal highlight)
    n = len(categories)
    bar_colors = [_blend_hex(vs.palette.primary, vs.palette.paper, 0.38 + 0.52 * (i / max(1, n - 1))) for i in range(n)]
    bars = ax1.bar(xs, bar_vals, width=0.48, color=bar_colors, edgecolor="none", zorder=2)
    b_max = float(np.max(bar_vals)) if n else 1.0
    ax1.set_ylim(0.0, b_max * 1.45)
    ax1.yaxis.set_major_formatter(_leading_zero_formatter(bar_dec, suffix=bar_sfx))
    ax1.set_ylabel(spec.get("bar_label", ""), color=vs.palette.primary, labelpad=6)

    for b, v in zip(bars, bar_vals):
        # Place bar value cleanly inside upper bar (zero collision with overlaid trend line!)
        if v >= b_max * 0.35:
            ax1.text(
                b.get_x() + b.get_width() / 2.0, v - b_max * 0.08,
                format_decimal(v, bar_dec, suffix=bar_sfx),
                ha="center", va="top", fontsize=11.0, fontweight="bold", color=vs.palette.paper, zorder=3,
            )
        else:
            ax1.text(
                b.get_x() + b.get_width() / 2.0, v + b_max * 0.025,
                format_decimal(v, bar_dec, suffix=bar_sfx),
                ha="center", va="bottom", fontsize=11.0, color=vs.palette.primary, zorder=3,
            )

    ax2 = ax1.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["right"].set_color(vs.palette.accent)
    ax2.spines["right"].set_linewidth(0.75)
    ax2.plot(xs, line_vals, color=vs.palette.accent, linewidth=2.1, marker="o", markersize=4.5, zorder=5)
    l_max = float(np.max(line_vals)) if n else 1.0
    l_min = min(0.0, float(np.min(line_vals))) if n else 0.0
    ax2.set_ylim(l_min, l_max * 1.24)
    ax2.yaxis.set_major_formatter(_leading_zero_formatter(line_dec, suffix=line_sfx))
    ax2.set_ylabel(spec.get("line_label", ""), color=vs.palette.accent, labelpad=6)
    ax2.tick_params(axis="y", colors=vs.palette.accent, length=3.5, width=0.7)

    for x_i, lv in zip(xs, line_vals):
        ax2.text(
            x_i, lv + (l_max - l_min) * 0.04, format_decimal(lv, line_dec, suffix=line_sfx),
            ha="center", va="bottom", fontsize=11.0, fontweight="bold", color=vs.palette.accent,
        )

    ax1.set_xticks(xs)
    ax1.set_xticklabels(categories, fontsize=11.5)
    if spec.get("title"):
        ax1.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_line_target_band(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Consulting-grade Line Chart with Horizontal Target Band + Focal Endpoint Ring Callout
    (inspired by ROCE / Capital Structure executive spreads).
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False)

    x_labels = spec["x_labels"]
    xs = np.arange(len(x_labels), dtype=float)
    vals = np.asarray(spec["values"], dtype=float)
    decimals = int(spec.get("decimals", 2))
    suffix = spec.get("suffix", "")
    y_min_val = float(np.min(vals))
    y_max_val = float(np.max(vals))

    # Optional horizontal Target Band (subtle neutral tint, zero garish fill)
    if spec.get("target_band"):
        tb_lo, tb_hi = float(spec["target_band"][0]), float(spec["target_band"][1])
        y_min_val = min(y_min_val, tb_lo)
        y_max_val = max(y_max_val, tb_hi)
        ax.axhspan(tb_lo, tb_hi, color=_blend_hex(vs.palette.muted, vs.palette.paper, 0.16), zorder=0)
        ax.axhline(tb_lo, color=vs.palette.hairline, linewidth=0.6, linestyle="--", zorder=1)
        ax.axhline(tb_hi, color=vs.palette.hairline, linewidth=0.6, linestyle="--", zorder=1)
        band_lbl = spec.get("target_label") or f"Target {format_decimal(tb_lo, decimals, suffix=suffix)}-{format_decimal(tb_hi, decimals, suffix=suffix)}"
        ax.text(xs[-1] + 0.12, (tb_lo + tb_hi) / 2.0, band_lbl, fontsize=11.0, color=vs.palette.muted, va="center", ha="left")

    span = max(0.05, y_max_val - y_min_val)
    ax.plot(xs, vals, color=vs.palette.accent, linewidth=2.0, marker="o", markersize=4.4, zorder=3)

    focal_idx = int(spec.get("focal_index", len(vals) - 1))
    for i, v in enumerate(vals):
        is_f = (i == focal_idx)
        dy = span * (0.09 if is_f else 0.06)
        ax.text(
            xs[i], v + dy, format_decimal(v, decimals, suffix=suffix),
            ha="center", va="bottom",
            fontsize=11.8 if is_f else 10.8,
            fontweight="bold" if is_f else "normal",
            color=vs.palette.accent if is_f else vs.palette.ink,
            zorder=5,
        )

    # Signature crisp Accent ring circling the focal endpoint + label
    if bool(spec.get("circle_focal", True)) and 0 <= focal_idx < len(vals):
        ring_w = max(0.55, len(xs) * 0.14)
        ring_h = span * 0.28
        ring = Ellipse(
            (xs[focal_idx], vals[focal_idx] + span * 0.07),
            width=ring_w,
            height=ring_h,
            facecolor="none",
            edgecolor=vs.palette.accent,
            linewidth=1.35,
            zorder=6,
        )
        ax.add_patch(ring)

    ax.set_xlim(-0.4, xs[-1] + (1.55 if spec.get("target_band") else 0.6))
    ax.set_ylim(max(0.0, y_min_val - span * 0.20) if y_min_val >= 0 else y_min_val - span * 0.20, y_max_val + span * 0.34)
    ax.set_xticks(xs)
    ax.set_xticklabels(x_labels, fontsize=11.5)
    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals, suffix=suffix))
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_radar_multi_dim(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Restrained multi-dimensional Radar Chart (Primary/Muted baselines + ONE Accent focal series)."""
    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_subplot(111, polar=True, facecolor=vs.palette.paper)

    dims = list(spec.get("dimensions") or spec.get("axes") or spec.get("labels") or [])
    series = spec["series"]  # [{"label": "...", "values": [...], "focal": bool}]
    n_dims = len(dims)
    angles = np.linspace(0, 2 * np.pi, n_dims, endpoint=False).tolist()
    angles_closed = angles + [angles[0]]

    max_r = float(spec.get("max_value", 1.0))
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles)
    ax.set_xticklabels(dims, fontsize=11.5, color=vs.palette.ink, fontweight="bold")
    ax.set_ylim(0.0, max_r)
    grid_vals = [max_r * f for f in (0.25, 0.50, 0.75, 1.00)]
    ax.set_yticks(grid_vals)
    ax.set_yticklabels([format_decimal(v, 2) for v in grid_vals], fontsize=10.4, color=vs.palette.muted)
    ax.spines["polar"].set_color(vs.palette.hairline)
    ax.spines["polar"].set_linewidth(0.7)
    ax.grid(color=vs.palette.hairline, linewidth=0.55)

    for idx, s in enumerate(series):
        vals = list(s["values"]) + [s["values"][0]]
        is_focal = bool(s.get("focal", False))
        col = vs.palette.accent if is_focal else (vs.palette.primary if idx == 0 else vs.palette.muted)
        lw = 2.2 if is_focal else 1.25
        ls = "-" if is_focal else ("--" if idx >= 2 else "-")
        alpha_fill = 0.18 if is_focal else 0.06
        ax.plot(angles_closed, vals, color=col, linewidth=lw, linestyle=ls, label=s["label"], zorder=4 if is_focal else 2)
        ax.fill(angles_closed, vals, color=col, alpha=alpha_fill, zorder=3 if is_focal else 1)

    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=min(3, len(series)), fontsize=11.0)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=18, fontsize=13.8, fontweight="bold")

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_bubble_matrix(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Three-variable Bubble Diagnostic Matrix (X x Y x Bubble Size) with threshold quadrant hairlines."""
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True, x_grid=True)

    points = spec["points"]  # [{"label": "...", "x": 0.12, "y": 0.65, "size": 1200, "focal": bool}]
    x_dec = int(spec.get("x_decimals", 2))
    y_dec = int(spec.get("y_decimals", 2))
    x_sfx = spec.get("x_suffix", "")
    y_sfx = spec.get("y_suffix", "")

    xs = np.asarray([float(p["x"]) for p in points], dtype=float)
    ys = np.asarray([float(p["y"]) for p in points], dtype=float)
    sz = np.asarray([float(p["size"]) for p in points], dtype=float)
    max_sz = float(np.max(sz)) if len(sz) else 1.0
    area_pts = 120.0 + 780.0 * (sz / max_sz)

    # Quadrant threshold reference hairlines (opt-out when clean grid suffices)
    if not spec.get("hide_quadrant_lines", False):
        x_thr = float(spec.get("x_threshold", float(np.median(xs))))
        y_thr = float(spec.get("y_threshold", float(np.median(ys))))
        ax.axvline(x_thr, color=vs.palette.muted, linewidth=0.80, linestyle="--", alpha=0.65, zorder=1)
        ax.axhline(y_thr, color=vs.palette.muted, linewidth=0.80, linestyle="--", alpha=0.65, zorder=1)

    x_pad = max(0.05, (float(np.max(xs)) - float(np.min(xs))) * 0.24)
    y_pad = max(0.06, (float(np.max(ys)) - float(np.min(ys))) * 0.28)
    y_span = max(0.1, (float(np.max(ys)) - float(np.min(ys))) + 2.0 * y_pad)
    e_cols = vs.palette.get_entity_colors()

    for i, p in enumerate(points):
        is_f = bool(p.get("focal", False))
        ent = p.get("entity")
        if ent is not None:
            col = e_cols[int(ent) % len(e_cols)]
            fc = _blend_hex(col, vs.palette.paper, 0.58)
            lw = 1.4
        else:
            col = vs.palette.accent if is_f else vs.palette.primary
            fc = _blend_hex(col, vs.palette.paper, 0.72 if is_f else 0.35)
            lw = 1.5 if is_f else 1.0
        ax.scatter(
            [xs[i]], [ys[i]], s=[area_pts[i]],
            facecolor=fc, edgecolor=col, linewidth=lw, zorder=4 if (is_f or ent is not None) else 3,
        )
        # Scale label clearance from exact visual bubble radius (pt) + subtle paper halo so gridlines never cut text
        rad_pt = math.sqrt(float(area_pts[i]) / math.pi)
        ax.annotate(
            p["label"],
            xy=(xs[i], ys[i]),
            xytext=(0, rad_pt + 4.5),
            textcoords="offset points",
            ha="center", va="bottom",
            fontsize=10.8, fontweight="bold" if (is_f or ent is not None) else "normal",
            color=col if (is_f or ent is not None) else vs.palette.ink,
            bbox={"facecolor": vs.palette.paper, "edgecolor": "none", "pad": 0.9, "alpha": 0.88},
            zorder=6,
        )

    ax.set_xlim(float(np.min(xs)) - x_pad, float(np.max(xs)) + x_pad)
    ax.set_ylim(float(np.min(ys)) - y_pad, float(np.max(ys)) + y_pad * 1.15)
    ax.xaxis.set_major_formatter(_leading_zero_formatter(x_dec, suffix=x_sfx))
    ax.yaxis.set_major_formatter(_leading_zero_formatter(y_dec, suffix=y_sfx))
    if spec.get("size_note"):
        ax.text(0.99, 0.02, spec["size_note"], transform=ax.transAxes, ha="right", va="bottom", fontsize=11.0, color=vs.palette.muted)
    ax.set_xlabel(spec.get("xlabel", ""), labelpad=6)
    ax.set_ylabel(spec.get("ylabel", ""), labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def _squarify_slice(items: List[Dict[str, Any]], x: float, y: float, w: float, h: float) -> List[Dict[str, Any]]:
    """Deterministic binary recursive treemap layout (zero third-party deps, clean aspect ratios)."""
    if not items:
        return []
    if len(items) == 1:
        out = dict(items[0])
        out.update({"x": x, "y": y, "w": w, "h": h})
        return [out]
    total = sum(float(i["weight"]) for i in items)
    if total <= 0:
        return []
    acc = 0.0
    split_idx = 1
    half = total / 2.0
    for idx, item in enumerate(items[:-1], start=1):
        acc += float(item["weight"])
        split_idx = idx
        if acc >= half:
            break
    left_items = items[:split_idx]
    right_items = items[split_idx:]
    frac = sum(float(i["weight"]) for i in left_items) / total
    if w >= h:
        w1 = w * frac
        return _squarify_slice(left_items, x, y, w1, h) + _squarify_slice(right_items, x + w1, y, w - w1, h)
    else:
        h1 = h * frac
        return _squarify_slice(left_items, x, y + (h - h1), w, h1) + _squarify_slice(right_items, x, y, w, h - h1)


def render_treemap_drivers(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Editorial Treemap (Anchor neutral grey vs. Lever Accent/Primary highlight)
    encoding weight + driver category with zero external dependencies.
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    raw_items = sorted(spec["items"], key=lambda d: float(d["weight"]), reverse=True)
    decimals = int(spec.get("decimals", 1))
    suffix = spec.get("suffix", "%")
    rects = _squarify_slice(raw_items, 0.0, 0.0, 100.0, 100.0)
    e_cols = vs.palette.get_entity_colors()
    anchor_grays = ("#F3F4F6", "#EAECEF", "#E1E4E8")
    anchor_i = 0

    for r in rects:
        role = r.get("role", "anchor")  # "lever" (Accent/entity), "primary" (Primary), "anchor" (Graduated neutral grey)
        ent = r.get("entity")
        if role == "lever":
            if ent is not None:
                fill = e_cols[int(ent) % len(e_cols)]
                tcol = vs.palette.paper
                vcol = tcol
            else:
                fill = vs.palette.accent
                tcol = vs.palette.paper
                vcol = vs.palette.paper
        elif role == "primary":
            fill = _blend_hex(vs.palette.primary, vs.palette.paper, 0.85)
            tcol = vs.palette.paper
            vcol = vs.palette.paper
        else:
            fill = anchor_grays[anchor_i % len(anchor_grays)]
            anchor_i += 1
            tcol = vs.palette.ink
            vcol = vs.palette.accent if r.get("negative") else vs.palette.muted

        ax.add_patch(
            Rectangle((r["x"], r["y"]), r["w"], r["h"], facecolor=fill, edgecolor=vs.palette.paper, linewidth=2.2)
        )
        val_txt = r.get("value_label") or format_decimal(float(r["weight"]), decimals=decimals, suffix=suffix)
        area = r["w"] * r["h"]
        if area >= 220.0:
            ax.text(
                r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0 + 2.4, r["label"],
                ha="center", va="center", fontsize=11.2 if area >= 600 else 10.2, fontweight="bold", color=tcol,
            )
            ax.text(
                r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0 - 4.2, val_txt,
                ha="center", va="center", fontsize=10.6, fontweight="bold", color=vcol, alpha=0.95,
            )
        elif area >= 80.0:
            ax.text(
                r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0, f"{r['label']}\n{val_txt}",
                ha="center", va="center", fontsize=9.8, fontweight="bold", color=tcol,
            )

    if spec.get("hide_header", False):
        ax.set_xlim(0.0, 100.0)
        ax.set_ylim(0.0, 100.0)
        fig.tight_layout(pad=0.15)
    else:
        ax.text(0.0, 103.0, spec.get("title", ""), ha="left", va="bottom", fontsize=13.5, fontweight="bold", color=vs.palette.primary)
        ax.text(78.0, 103.0, f"■ {spec.get('lever_label', 'Actionable Lever')}", ha="right", va="bottom", fontsize=10.8, color=vs.palette.accent, fontweight="bold")
        ax.text(100.0, 103.0, f"■ {spec.get('anchor_label', 'Structural Anchor')}", ha="right", va="bottom", fontsize=10.8, color=vs.palette.muted, fontweight="bold")
        ax.set_xlim(0.0, 100.0)
        ax.set_ylim(0.0, 109.0)
        fig.tight_layout(pad=0.55)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_donut_small_multiples(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Consulting-style Multi-Donut Composition Strip (center period label, direct labels, zero legend box)."""
    _apply_editorial_rc(vs)
    donuts = spec["donuts"]  # [{"title": "Geography", "center": "FY 2026", "slices": [{"label": "...", "value": 42, "focal": bool}]}]
    n = max(1, len(donuts))
    fig, axes = plt.subplots(1, n, figsize=(width_in, height_in), dpi=300)
    if n == 1:
        axes = [axes]

    for ax, d in zip(axes, donuts):
        ax.set_facecolor(vs.palette.paper)
        slices = d["slices"]
        vals = [float(s["value"]) for s in slices]
        tot = sum(vals) or 1.0
        focal_idx = next((i for i, s in enumerate(slices) if s.get("focal")), 0)
        cols = _series_tonal_palette(vs, len(slices), focal_idx=focal_idx)
        labels = [f"{s['label']}\n{format_decimal(100.0 * float(s['value']) / tot, 1)}%" for s in slices]
        wedges, texts = ax.pie(
            vals,
            labels=labels,
            colors=cols,
            startangle=90,
            counterclock=False,
            labeldistance=1.18,
            wedgeprops={"width": 0.34, "edgecolor": vs.palette.paper, "linewidth": 1.6},
            textprops={"fontsize": 7.8, "color": vs.palette.ink},
        )
        for idx, t in enumerate(texts):
            if idx == focal_idx:
                t.set_color(vs.palette.accent)
                t.set_fontweight("bold")
        if d.get("center"):
            ax.text(0.0, 0.0, d["center"], ha="center", va="center", fontsize=11.5, fontweight="bold", color=vs.palette.primary)
        ax.set_title(d.get("title", ""), fontsize=12.0, fontweight="bold", color=vs.palette.primary, pad=10)

    if spec.get("title"):
        fig.suptitle(spec["title"], x=0.02, ha="left", fontsize=13.8, fontweight="bold", color=vs.palette.primary, y=0.98)

    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.92 if spec.get("title") else 1.0), pad=0.6)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 4B. ABS 4* / UTD24 ECONOMETRIC FIGURES (JOHNSON-NEYMAN, INVERTED-U, FOREST)
# =============================================================================

def render_marginal_effects_jn(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    ABS 4* Johnson-Neyman Marginal Effects Moderation Plot (Brambor et al. 2006; Busenbark et al. 2022):
    - Marginal effect dY/dX across full observed range of moderator Z
    - 95% CI ribbon + dashed 0.00 line + overlaid density histogram of Z
    - Annotated Johnson-Neyman significance cutoff Z* and sample support %
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    z = np.asarray(spec["z_grid"], dtype=float)
    me = np.asarray(spec["marginal_effect"], dtype=float)
    ci_lo = np.asarray(spec["ci_low"], dtype=float)
    ci_hi = np.asarray(spec["ci_high"], dtype=float)
    decimals = int(spec.get("decimals", 2))

    # Optional moderator distribution histogram along lower 22% of plot
    if spec.get("z_density"):
        dens = np.asarray(spec["z_density"], dtype=float)
        ax_d = ax.twinx()
        ax_d.spines["top"].set_visible(False)
        ax_d.spines["right"].set_visible(False)
        ax_d.spines["left"].set_visible(False)
        ax_d.set_yticks([])
        w_bin = (z[-1] - z[0]) / max(1, len(dens)) * 0.84
        z_bins = np.linspace(z[0], z[-1], len(dens))
        ax_d.bar(z_bins, dens, width=w_bin, color=_blend_hex(vs.palette.muted, vs.palette.paper, 0.25), edgecolor="none", zorder=0)
        ax_d.set_ylim(0.0, float(np.max(dens)) * 4.5 if len(dens) else 1.0)
        ax.set_zorder(ax_d.get_zorder() + 1)
        ax.patch.set_visible(False)

    ax.axhline(0.0, color=vs.palette.muted, linewidth=0.9, linestyle="--", zorder=2)
    ax.fill_between(z, ci_lo, ci_hi, color=_blend_hex(vs.palette.accent, vs.palette.paper, 0.22), edgecolor="none", zorder=2)
    ax.plot(z, me, color=vs.palette.accent, linewidth=2.2, zorder=4)
    ax.plot(z, ci_lo, color=vs.palette.accent, linewidth=0.8, linestyle=":", zorder=3)
    ax.plot(z, ci_hi, color=vs.palette.accent, linewidth=0.8, linestyle=":", zorder=3)

    if spec.get("jn_cutoff") is not None:
        zc = float(spec["jn_cutoff"])
        ax.axvline(zc, color=vs.palette.primary, linewidth=1.1, linestyle="-.", zorder=3)
        jn_lbl = spec.get("jn_label") or f"J-N Cutoff Z* = {format_decimal(zc, decimals)}"
        ax.text(
            zc + (z[-1] - z[0]) * 0.02, ax.get_ylim()[1] * 0.92, jn_lbl,
            fontsize=11.5, fontweight="bold", color=vs.palette.primary, va="top", ha="left",
        )

    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals))
    ax.xaxis.set_major_formatter(_leading_zero_formatter(decimals))
    ax.set_xlabel(spec.get("xlabel", "Observed Range Of Moderator Z"), labelpad=6)
    ax.set_ylabel(spec.get("ylabel", "Marginal Effect dY/dX (95% CI)"), labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_inverted_u(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    ABS 4* Curvilinear / Inverted-U Plot (Haans et al. 2016 SMJ):
    - Predicted Y across observed [X_min, X_max] with 95% CI ribbon
    - Explicit Turning Point X* with Fieller 95% CI bracket + Lind-Mehlum U-test p-value
    - Overlaid histogram of X showing data support on both sides of X*
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=True)

    x = np.asarray(spec["x_grid"], dtype=float)
    y = np.asarray(spec["y_pred"], dtype=float)
    ci_lo = np.asarray(spec["ci_low"], dtype=float)
    ci_hi = np.asarray(spec["ci_high"], dtype=float)
    decimals = int(spec.get("decimals", 2))

    if spec.get("x_density"):
        dens = np.asarray(spec["x_density"], dtype=float)
        ax_d = ax.twinx()
        for sp in ("top", "right", "left"):
            ax_d.spines[sp].set_visible(False)
        ax_d.set_yticks([])
        w_bin = (x[-1] - x[0]) / max(1, len(dens)) * 0.84
        ax_d.bar(np.linspace(x[0], x[-1], len(dens)), dens, width=w_bin, color=_blend_hex(vs.palette.muted, vs.palette.paper, 0.24), zorder=0)
        ax_d.set_ylim(0.0, float(np.max(dens)) * 4.5 if len(dens) else 1.0)
        ax.set_zorder(ax_d.get_zorder() + 1)
        ax.patch.set_visible(False)

    ax.fill_between(x, ci_lo, ci_hi, color=_blend_hex(vs.palette.primary, vs.palette.paper, 0.20), zorder=2)
    ax.plot(x, y, color=vs.palette.primary, linewidth=2.2, zorder=4)

    if spec.get("turning_point") is not None:
        tp = float(spec["turning_point"])
        tp_y = float(np.interp(tp, x, y))
        ax.axvline(tp, color=vs.palette.accent, linewidth=1.1, linestyle="--", zorder=3)
        ax.scatter([tp], [tp_y], color=vs.palette.accent, s=46, zorder=5)
        if spec.get("fieller_ci"):
            fl, fh = float(spec["fieller_ci"][0]), float(spec["fieller_ci"][1])
            ax.plot([fl, fh], [tp_y, tp_y], color=vs.palette.accent, linewidth=2.4, zorder=4)
        tp_lbl = f"Turning Point X* = {format_decimal(tp, decimals)}"
        if spec.get("lind_mehlum_p") is not None:
            tp_lbl += f"\nLind-Mehlum p = {format_decimal(float(spec['lind_mehlum_p']), 3)}"
        ax.text(
            0.03, 0.95, tp_lbl, transform=ax.transAxes,
            fontsize=11.0, fontweight="bold", color=vs.palette.accent, va="top", ha="left",
        )

    ax.yaxis.set_major_formatter(_leading_zero_formatter(decimals))
    ax.xaxis.set_major_formatter(_leading_zero_formatter(decimals))
    ax.set_xlabel(spec.get("xlabel", "Observed Range Of Predictor X"), labelpad=6)
    ax.set_ylabel(spec.get("ylabel", "Predicted Outcome Y (95% CI)"), labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_forest_robustness(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    ABS 4* Robustness Coefficient / Forest ('Rope-Ladder') Plot:
    Compares baseline beta + 95% CIs across alternative estimators/samples horizontally.
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    _clean_axes(ax, vs, y_grid=False, x_grid=True)

    models = spec.get("models") or spec.get("estimates") or []  # [{"label": "Baseline CS-DiD", "est": 0.136, "ci_low": 0.089, "ci_high": 0.183, "focal": True}]
    decimals = int(spec.get("decimals", 3))
    ys = np.arange(len(models), dtype=float)
    def _m_est(md: Dict[str, Any]) -> float:
        return float(md.get("est", md.get("estimate", md.get("value", 0.0))))

    ax.axvline(0.0, color=vs.palette.muted, linewidth=0.95, linestyle="-", zorder=1)
    raw_ref = spec.get("baseline_ref", _m_est(models[0]))
    if raw_ref is not False and raw_ref is not None:
        ax.axvline(float(raw_ref), color=vs.palette.accent, linewidth=0.9, linestyle="--", alpha=0.75, zorder=1)

    max_x = max(float(m["ci_high"]) for m in models)
    min_x = min(0.0, min(float(m["ci_low"]) for m in models))
    span = max(0.05, max_x - min_x)

    has_explicit_focal = any("focal" in m for m in models)
    for i, m in enumerate(models):
        est = _m_est(m)
        lo = float(m["ci_low"])
        hi = float(m["ci_high"])
        is_f = bool(m.get("focal", False)) if has_explicit_focal else (i == 0)
        col = vs.palette.accent if is_f else vs.palette.primary
        ax.errorbar(
            [est], [ys[i]], xerr=[[est - lo], [hi - est]],
            fmt="s" if is_f else "o", color=col, ecolor=col,
            elinewidth=1.6 if is_f else 1.2, capsize=3.2, markersize=5.8 if is_f else 4.8, zorder=4,
        )
        ax.text(
            hi + span * 0.03, ys[i],
            f"{format_decimal(est, decimals)} [{format_decimal(lo, decimals)}, {format_decimal(hi, decimals)}]",
            va="center", ha="left", fontsize=11.0,
            fontweight="bold" if is_f else "normal", color=col,
            bbox={"facecolor": vs.palette.paper, "edgecolor": "none", "pad": 1.1, "alpha": 0.92},
            zorder=6,
        )

    ax.set_yticks(ys)
    ax.set_yticklabels([m["label"] for m in models], fontsize=11.5, color=vs.palette.ink)
    ax.invert_yaxis()
    ax.set_xlim(min_x - span * 0.06, max_x + span * 0.42)
    ax.xaxis.set_major_formatter(_leading_zero_formatter(2))
    ax.set_xlabel(spec.get("xlabel", "Estimated Treatment Effect (95% Confidence Interval)"), labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, pad=10)

    fig.tight_layout(pad=0.65)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 5. LATEX EQUATION RENDERER & DISPATCH
# =============================================================================

def render_equation_png(
    latex_expr: str,
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
    fontsize: float = 16.5,
) -> Path:
    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    expr = latex_expr.strip()
    if not expr.startswith("$"):
        expr = f"${expr}$"
    fig.text(0.02, 0.50, expr, fontsize=fontsize, color=vs.palette.primary, va="center", ha="left")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_venn_three_way(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Clean Editorial 3-Way Venn Intersection Diagram (zero heavy strokes, zero colliding labels).
    Uses locked palette tone-on-tone translucent fills with focal intersection callout.
    """
    from matplotlib.patches import Circle

    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax.set_facecolor(vs.palette.paper)
    ax.set_aspect("equal")
    ax.axis("off")

    sets = spec.get("sets") or [
        {"label": "Factor A"},
        {"label": "Factor B"},
        {"label": "Factor C"},
    ]
    overlaps = spec.get("overlaps") or {}  # {"ab": "A", "ac": "B", "bc": "C", "abc": "Target"}
    # Exact symmetric equilateral triangle geometry
    r = 0.86
    centers = [
        (0.0, 0.46),       # Top circle (focal / primary)
        (-0.52, -0.34),    # Bottom-left circle
        (0.52, -0.34),     # Bottom-right circle
    ]
    fills = _series_tonal_palette(vs, 3, focal_idx=0)
    alphas = [0.24, 0.22, 0.18]

    for idx in range(min(3, len(sets))):
        cx, cy = centers[idx]
        circ = Circle(
            (cx, cy), r,
            facecolor=fills[idx],
            edgecolor=fills[idx],
            linewidth=1.1,
            alpha=alphas[idx],
            zorder=2,
        )
        ax.add_patch(circ)
        # Crisp subtle outline at higher opacity for geometric precision
        edge = Circle((cx, cy), r, facecolor="none", edgecolor=fills[idx], linewidth=0.9, alpha=0.65, zorder=3)
        ax.add_patch(edge)

    # Outer set labels positioned in clean non-overlapping outer crescents
    label_pos = [
        (0.0, 0.88),
        (-0.88, -0.52),
        (0.88, -0.52),
    ]
    for idx, s in enumerate(sets[:3]):
        lx, ly = label_pos[idx]
        ax.text(
            lx, ly, str(s.get("label", "")),
            ha="center", va="center",
            fontsize=11.0, fontweight="bold",
            color=vs.palette.primary if idx > 0 else vs.palette.accent,
            zorder=5,
        )

    # Optional pairwise intersection markers (ab, ac, bc) & focal center (abc)
    pair_coords = {
        "ab": (-0.36, 0.16),
        "ac": (0.36, 0.16),
        "bc": (0.0, -0.58),
    }
    for key, (px, py) in pair_coords.items():
        if overlaps.get(key):
            ax.text(
                px, py, str(overlaps[key]),
                ha="center", va="center",
                fontsize=10.4, fontweight="bold",
                color=vs.palette.ink, zorder=6,
            )
    if overlaps.get("abc"):
        ax.text(
            0.0, -0.06, str(overlaps["abc"]),
            ha="center", va="center",
            fontsize=11.5, fontweight="bold",
            color=vs.palette.primary, zorder=7,
        )

    ax.set_xlim(-1.55, 1.55)
    ax.set_ylim(-1.32, 1.48)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", color=vs.palette.primary, fontsize=12.0, fontweight="bold", pad=6)

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_causal_loop_diagram(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Grid-Locked System Dynamics Causal Loop Diagram (CLD).

    Supports BOTH:
    - Exact orthogonal `(col, row, col_span)` grid coordinates (`grid_cols`, `grid_rows`):
      guarantees IDENTICAL widths per column, IDENTICAL heights per row, 0.00-degree vertical
      and horizontal arrows, flush-left alignment at x=0, flush-top alignment with the right
      rail, and mathematically exact loop-badge centroids!
    - Explicit `(x, y, w, h)` coordinates for custom topologies.

    Enforces Rule 01 hygiene: ZERO rounded-pill AI cards, ZERO colored top/side accent bars,
    ZERO grey card fills, and ZERO drop shadows.
    """
    import textwrap
    from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle

    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    # Full-bleed axes (0..1) so leftmost/topmost nodes align pixel-flush to the 12x8 slide grid!
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=vs.palette.paper)
    ax.axis("off")

    nodes = spec.get("nodes") or []
    edges = spec.get("edges") or []
    loops = spec.get("loops") or []
    zones = spec.get("zones") or []  # Optional PwC-style dotted architectural zone frames
    node_style = str(spec.get("node_style", "wireframe")).lower()        # "wireframe" | "open"
    loop_style = str(spec.get("loop_style", "solid")).lower()            # "solid" | "outline"
    edge_color_mode = str(spec.get("edge_color_mode", "uniform")).lower()  # "uniform" | "polarity"
    label_pt = float(spec.get("label_fontsize", 11.6))
    sublabel_pt = float(spec.get("sublabel_fontsize", 9.6))

    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.2)

    # Optional orthogonal grid calculator when nodes specify integer `col` / `row`
    has_grid_nodes = any("col" in nd and "row" in nd for nd in nodes)
    col_bounds: Dict[int, Tuple[float, float]] = {}  # col -> (x_left, x_right)
    row_bounds: Dict[int, Tuple[float, float]] = {}  # row -> (y_bottom, y_top)
    if has_grid_nodes:
        n_cols = int(spec.get("grid_cols", max(int(nd.get("col", 0)) + int(nd.get("col_span", 1)) for nd in nodes)))
        n_rows = int(spec.get("grid_rows", max(int(nd.get("row", 0)) + 1 for nd in nodes)))
        has_cap = bool(spec.get("caption"))
        y_floor = 0.72 if has_cap else 0.08
        y_ceil = 6.14
        gap_x = float(spec.get("grid_gap_x", 1.18))
        gap_y = float(spec.get("grid_gap_y", 1.12))
        x_start, x_end = 0.02, 9.94
        cell_w = (x_end - x_start - gap_x * max(0, n_cols - 1)) / max(1, n_cols)
        cell_h = (y_ceil - y_floor - gap_y * max(0, n_rows - 1)) / max(1, n_rows)
        for c in range(n_cols):
            xl = x_start + c * (cell_w + gap_x)
            col_bounds[c] = (xl, xl + cell_w)
        for r in range(n_rows):
            yt = y_ceil - r * (cell_h + gap_y)
            row_bounds[r] = (yt - cell_h, yt)

    # Optional PwC-style dotted subsystem zone rectangles behind nodes
    for zn in zones:
        zx, zy, zw, zh = float(zn["x"]), float(zn["y"]), float(zn["w"]), float(zn["h"])
        zrect = Rectangle(
            (zx, zy), zw, zh,
            facecolor="none", edgecolor=vs.palette.muted,
            linewidth=0.95, linestyle=(0, (3, 3)), zorder=1,
        )
        ax.add_patch(zrect)
        if zn.get("label"):
            ax.text(
                zx + 0.14, zy + zh - 0.12, str(zn["label"]),
                ha="left", va="top", fontsize=11.5, fontweight="bold",
                color=vs.palette.primary, zorder=2,
            )

    node_map: Dict[str, Dict[str, Any]] = {}
    for nd in nodes:
        nid = nd["id"]
        if "col" in nd and "row" in nd and has_grid_nodes:
            c0 = int(nd["col"])
            c_span = int(nd.get("col_span", 1))
            r0 = int(nd["row"])
            xl = col_bounds[c0][0]
            # Optional half-column span (e.g. col_span_end_mid=True aligns right edge to next col's exact center!)
            if nd.get("end_at_col_center") is not None:
                c_mid = int(nd["end_at_col_center"])
                xr = (col_bounds[c_mid][0] + col_bounds[c_mid][1]) / 2.0
            else:
                xr = col_bounds[min(max(col_bounds.keys()), c0 + c_span - 1)][1]
            yb, yt = row_bounds[r0]
            nw = xr - xl
            nh = yt - yb
            box_cx = (xl + xr) / 2.0
            cy = (yb + yt) / 2.0
            tx = box_cx if node_style == "wireframe" else xl
            ha = "center" if node_style == "wireframe" else "left"
        else:
            cx, cy = float(nd["x"]), float(nd["y"])
            nw, nh = float(nd.get("w", 2.55)), float(nd.get("h", 0.96))
            align = nd.get("align", "center")
            if align == "left":
                box_cx = cx + nw / 2.0
                tx = box_cx if node_style == "wireframe" else cx
                ha = "center" if node_style == "wireframe" else "left"
            else:
                box_cx = cx
                tx = cx
                ha = "center"
        node_map[nid] = {"cx": box_cx, "cy": cy, "w": nw, "h": nh}

        is_focal = bool(nd.get("focal", False))
        label_col = vs.palette.accent if is_focal else vs.palette.primary
        label = str(nd.get("label", ""))
        sublabel = str(nd.get("sublabel", "")).strip()

        if node_style == "wireframe":
            frame = Rectangle(
                (box_cx - nw / 2.0, cy - nh / 2.0),
                nw,
                nh,
                facecolor=vs.palette.paper,
                edgecolor=vs.palette.accent if is_focal else vs.palette.primary,
                linewidth=1.15,
                zorder=3,
            )
            ax.add_patch(frame)

        if sublabel:
            ax.text(
                tx, cy + nh * 0.16, label,
                ha=ha, va="center",
                fontsize=label_pt, fontweight="bold",
                color=label_col, linespacing=1.12, zorder=5,
            )
            ax.text(
                tx, cy - nh * 0.24, sublabel,
                ha=ha, va="center",
                fontsize=sublabel_pt, color=vs.palette.muted, linespacing=1.08, zorder=5,
            )
        else:
            ax.text(
                tx, cy, label,
                ha=ha, va="center",
                fontsize=label_pt, fontweight="bold",
                color=label_col, linespacing=1.14, zorder=5,
            )

    def _anchor(nid: str, side: str, offset: float = 0.0) -> Tuple[float, float]:
        b = node_map[nid]
        cx, cy, hw, hh = b["cx"], b["cy"], b["w"] / 2.0, b["h"] / 2.0
        pad = 0.05 if node_style == "wireframe" else 0.14
        if side == "right":
            return (cx + hw + pad, cy + offset)
        if side == "left":
            return (cx - hw - pad, cy + offset)
        if side == "top":
            return (cx + offset, cy + hh + pad)
        if side == "bottom":
            return (cx + offset, cy - hh - pad)
        return (cx, cy)

    for ed in edges:
        src, dst = ed["from"], ed["to"]
        if src not in node_map or dst not in node_map:
            continue
        p1 = _anchor(src, ed.get("from_side", "right"), float(ed.get("from_offset", 0.0)))
        p2 = _anchor(dst, ed.get("to_side", "left"), float(ed.get("to_offset", 0.0)))
        rad = float(ed.get("rad", 0.0))
        sign = str(ed.get("sign", "+")).strip()
        is_neg = sign in ("-", "−")
        is_focal_e = bool(ed.get("focal", False))
        if edge_color_mode == "polarity":
            col = vs.palette.accent if (is_focal_e or is_neg) else vs.palette.primary
        else:
            col = vs.palette.accent if is_focal_e else vs.palette.primary

        arr = FancyArrowPatch(
            p1, p2,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=6.2,head_width=3.6",
            linewidth=1.5 if is_focal_e else 1.35,
            color=col,
            zorder=2,
        )
        ax.add_patch(arr)

        mx = (p1[0] + p2[0]) / 2.0
        my = (p1[1] + p2[1]) / 2.0
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        seg_len = max(1e-6, float(np.hypot(dx, dy)))
        nx, ny = -dy / seg_len, dx / seg_len
        curve_shift = -0.5 * rad * seg_len
        cm_x = mx + nx * curve_shift
        cm_y = my + ny * curve_shift

        default_soff = [0.28, 0.0] if abs(dy) > abs(dx) * 1.4 else [0.0, 0.24]
        soff = ed.get("sign_offset") or default_soff
        sign_pos = ed.get("sign_pos")
        if sign_pos:
            sx, sy = float(sign_pos[0]), float(sign_pos[1])
        else:
            sx, sy = cm_x + float(soff[0]), cm_y + float(soff[1])
        ax.text(
            sx, sy, "−" if is_neg else "+",
            ha="center", va="center",
            fontsize=14.5, fontweight="bold",
            color=vs.palette.accent if is_neg else vs.palette.primary,
            zorder=6,
        )

        # System Dynamics delay hash mark ('||') perpendicular to link
        if ed.get("delay"):
            ux, uy = dx / seg_len, dy / seg_len
            d_frac = float(ed.get("delay_frac", 0.50))
            local_shift = 4.0 * d_frac * (1.0 - d_frac) * curve_shift
            dcx = p1[0] + dx * d_frac + nx * local_shift
            dcy = p1[1] + dy * d_frac + ny * local_shift
            half_bar = 0.21
            gap = 0.085
            for sgn in (-1.0, 1.0):
                bx = dcx + ux * (sgn * gap)
                by = dcy + uy * (sgn * gap)
                ax.plot(
                    [bx - nx * half_bar, bx + nx * half_bar],
                    [by - ny * half_bar, by + ny * half_bar],
                    color=vs.palette.primary,
                    linewidth=2.0,
                    zorder=5,
                )
            if ed.get("delay_label"):
                if ed.get("delay_label_pos"):
                    dlx, dly = float(ed["delay_label_pos"][0]), float(ed["delay_label_pos"][1])
                else:
                    doff = ed.get("delay_label_offset") or [0.42, -0.36]
                    dlx, dly = dcx + float(doff[0]), dcy + float(doff[1])
                ax.text(
                    dlx, dly,
                    str(ed["delay_label"]),
                    ha="center", va="center",
                    fontsize=12.4, style="italic",
                    color=vs.palette.muted, zorder=6,
                )

    # High-Contrast Loop Badges — aspect-compensated mathematically exact circles
    # Supports `between_cols: [c1, c2]` + `between_rows: [r1, r2]` OR `align_col` / `align_row` for zero-drift centering!
    x_in_per_u = width_in / 10.0
    y_in_per_u = height_in / 6.2
    diam_in = 0.52
    w_u = diam_in / x_in_per_u
    h_u = diam_in / y_in_per_u
    for lp in loops:
        if has_grid_nodes and "between_cols" in lp:
            c_a, c_b = int(lp["between_cols"][0]), int(lp["between_cols"][1])
            lx = (col_bounds[c_a][1] + col_bounds[c_b][0]) / 2.0 + float(lp.get("dx", 0.0))
        elif has_grid_nodes and "align_col" in lp:
            c_a = int(lp["align_col"])
            lx = (col_bounds[c_a][0] + col_bounds[c_a][1]) / 2.0 + float(lp.get("dx", 0.0))
        else:
            lx = float(lp["x"])
        if has_grid_nodes and "between_rows" in lp:
            r_a, r_b = int(lp["between_rows"][0]), int(lp["between_rows"][1])
            ly = (row_bounds[r_a][0] + row_bounds[r_b][1]) / 2.0 + float(lp.get("dy", 0.0))
        elif has_grid_nodes and "align_row" in lp:
            r_a = int(lp["align_row"])
            ly = (row_bounds[r_a][0] + row_bounds[r_a][1]) / 2.0 + float(lp.get("dy", 0.0))
        else:
            ly = float(lp["y"])

        is_reinf = lp.get("kind", "balancing") == "reinforcing"
        lcol = vs.palette.accent if is_reinf else vs.palette.primary
        if loop_style == "outline":
            ring = Ellipse((lx, ly), width=w_u, height=h_u, facecolor="none", edgecolor=lcol, linewidth=1.5, zorder=5)
            txt_col = lcol
        else:
            ring = Ellipse((lx, ly), width=w_u, height=h_u, facecolor=lcol, edgecolor="none", zorder=5)
            txt_col = "#FFFFFF"
        ax.add_patch(ring)
        ax.text(
            lx, ly, str(lp.get("id", "R1")),
            ha="center", va="center",
            fontsize=13.8, fontweight="bold",
            color=txt_col, zorder=6,
        )
        if lp.get("side_label"):
            ax.text(
                lx - w_u * 0.65, ly, str(lp["side_label"]),
                ha="right", va="center",
                fontsize=12.4, style="italic",
                color=vs.palette.muted, zorder=6,
            )

    if spec.get("caption"):
        cap_txt = str(spec["caption"]).strip()
        if "\n" not in cap_txt and len(cap_txt) > 95:
            cap_txt = textwrap.fill(cap_txt, width=92)
        ax.text(
            0.02, 0.02, cap_txt,
            ha="left", va="bottom",
            fontsize=11.5, color=vs.palette.muted, linespacing=1.18, zorder=6,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_harvey_ball_matrix(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    PwC Strategy& Style Evaluation Matrix with Harvey Balls (0, 0.25, 0.5, 0.75, 1.0).

    Features exact column alignment, uniform column headers (`0 / A / B / C`), vertical
    grouped criterion tabs (`Key criteria` / `Supporting criteria`), dotted horizontal row
    hairlines (zero vertical cell borders), dead-centered Harvey balls, and optional text
    cells (`"n.a."` or explanatory verdict note).
    """
    from matplotlib.patches import Ellipse, Rectangle, Wedge

    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=vs.palette.paper)
    ax.axis("off")
    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 6.2)

    columns = spec.get("columns") or []  # [{"code": "A", "label": "Legal Obligations", "muted": bool}]
    groups = spec.get("groups") or []    # [{"label": "Key Criteria", "focal": bool, "rows": [{"criterion": "...", "values": [0.5, 1.0, 1.0, 1.0]}]}]
    n_cols = max(1, len(columns))
    flat_rows: List[Tuple[int, Dict[str, Any]]] = []
    for g_idx, g in enumerate(groups):
        for r in (g.get("rows") or []):
            flat_rows.append((g_idx, r))
    n_rows = max(1, len(flat_rows))

    tab_w = 0.42
    crit_w = 2.88
    gap_c = 0.08
    col_area_w = 10.0 - tab_w - crit_w - gap_c * n_cols
    col_w = col_area_w / n_cols

    hdr_h = 0.74
    body_top = 6.12 - hdr_h
    body_bot = 0.14
    row_h = (body_top - body_bot) / n_rows

    # Criterion header label
    ax.text(
        tab_w + 0.12, body_top + 0.10, str(spec.get("criterion_header", "Criterion")),
        ha="left", va="bottom", fontsize=12.4, fontweight="bold", color=vs.palette.primary,
    )

    # Uniform top column header blocks (0, A, B, C)
    col_xs: List[float] = []
    for c_idx, col in enumerate(columns):
        x0 = tab_w + crit_w + gap_c + c_idx * (col_w + gap_c)
        col_xs.append(x0)
        is_muted = bool(col.get("muted", False))
        fill_c = _blend_hex(vs.palette.muted, vs.palette.paper, 0.65) if is_muted else vs.palette.primary
        ax.add_patch(Rectangle((x0, body_top + 0.04), col_w, hdr_h - 0.04, facecolor=fill_c, edgecolor="none", zorder=2))
        if col.get("code") is not None:
            ax.text(
                x0 + 0.08, body_top + hdr_h - 0.06, str(col["code"]),
                ha="left", va="top", fontsize=11.0, fontweight="bold", color="#FFFFFF", zorder=3,
            )
        ax.text(
            x0 + col_w / 2.0, body_top + hdr_h * 0.44, str(col.get("label", "")),
            ha="center", va="center", fontsize=12.4, fontweight="bold", color="#FFFFFF", linespacing=1.12, zorder=3,
        )

    # Header baseline rule
    ax.plot([0.0, 10.0], [body_top, body_top], color=vs.palette.primary, linewidth=1.2, zorder=4)

    # Group vertical tabs + subtle row tints
    r_cursor = 0
    for g_idx, g in enumerate(groups):
        g_rows = g.get("rows") or []
        if not g_rows:
            continue
        is_focal_g = bool(g.get("focal", g_idx == 0))
        y_top_g = body_top - r_cursor * row_h
        y_bot_g = body_top - (r_cursor + len(g_rows)) * row_h
        tab_col = _blend_hex(vs.palette.accent, vs.palette.paper, 0.78) if is_focal_g else vs.palette.primary
        ax.add_patch(Rectangle((0.0, y_bot_g), tab_w, y_top_g - y_bot_g, facecolor=tab_col, edgecolor="none", zorder=2))
        ax.text(
            tab_w / 2.0, (y_top_g + y_bot_g) / 2.0, str(g.get("label", "")),
            ha="center", va="center", rotation=90, fontsize=12.0, fontweight="bold",
            color="#FFFFFF", zorder=3,
        )
        # Subtle tint strictly on criterion stub column (matching PwC Strategy& Slide 1)
        stub_tint = _blend_hex(vs.palette.accent, vs.palette.paper, 0.14) if is_focal_g else vs.palette.table_tint
        ax.add_patch(Rectangle((tab_w, y_bot_g), crit_w, y_top_g - y_bot_g, facecolor=stub_tint, edgecolor="none", zorder=1))
        r_cursor += len(g_rows)

    # Harvey ball aspect compensation so every ball is a mathematically exact circle!
    x_in_per_u = width_in / 10.0
    y_in_per_u = height_in / 6.2
    rad_in = min(0.14, (row_h * y_in_per_u) * 0.24)
    rx = rad_in / x_in_per_u
    ry = rad_in / y_in_per_u

    for r_idx, (g_idx, r) in enumerate(flat_rows):
        y_top_r = body_top - r_idx * row_h
        y_bot_r = y_top_r - row_h
        cy = (y_top_r + y_bot_r) / 2.0
        is_focal_row = bool(groups[g_idx].get("focal", g_idx == 0))
        ball_col = vs.palette.primary if is_focal_row else vs.palette.muted

        ax.text(
            tab_w + 0.12, cy, str(r.get("criterion", "")),
            ha="left", va="center", fontsize=12.0, fontweight="bold" if is_focal_row else "normal",
            color=vs.palette.ink, linespacing=1.15, zorder=3,
        )

        vals = r.get("values") or []
        for c_idx, val in enumerate(vals[:n_cols]):
            cx = col_xs[c_idx] + col_w / 2.0
            if isinstance(val, str):
                is_na = val.strip().lower() in ("n.a.", "n/a", "-")
                if not is_na:
                    ax.add_patch(
                        Rectangle(
                            (col_xs[c_idx], y_bot_r + 0.03), col_w, row_h - 0.06,
                            facecolor=_blend_hex(vs.palette.accent, vs.palette.paper, 0.16),
                            edgecolor="none", zorder=1,
                        )
                    )
                ax.text(
                    cx, cy, val,
                    ha="center", va="center",
                    fontsize=10.6 if not is_na else 11.2,
                    style="italic" if is_na else "normal",
                    color=vs.palette.ink, linespacing=1.12, zorder=3,
                )
            else:
                score = max(0.0, min(1.0, float(val)))
                # Outer ring
                ax.add_patch(Ellipse((cx, cy), width=2 * rx, height=2 * ry, facecolor=vs.palette.paper, edgecolor=ball_col, linewidth=1.2, zorder=3))
                # Filled Harvey sector (clockwise from 12 o'clock)
                if score >= 0.99:
                    ax.add_patch(Ellipse((cx, cy), width=2 * rx, height=2 * ry, facecolor=ball_col, edgecolor="none", zorder=4))
                elif score > 0.01:
                    # Parametric polygon in aspect-corrected coordinates so wedge matches Ellipse exactly
                    n_pts = 48
                    theta_start = np.pi / 2.0
                    theta_end = theta_start - 2.0 * np.pi * score
                    thetas = np.linspace(theta_start, theta_end, n_pts)
                    xs = np.concatenate([[cx], cx + rx * np.cos(thetas), [cx]])
                    ys = np.concatenate([[cy], cy + ry * np.sin(thetas), [cy]])
                    ax.fill(xs, ys, facecolor=ball_col, edgecolor="none", zorder=4)

        # Dotted horizontal divider between rows
        if r_idx < n_rows - 1:
            ax.plot([tab_w, 10.0], [y_bot_r, y_bot_r], color=vs.palette.hairline, linewidth=0.7, linestyle=(0, (2, 2)), zorder=2)
    ax.plot([0.0, 10.0], [body_bot, body_bot], color=vs.palette.primary, linewidth=1.0, zorder=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 4B. RESEARCH-REPORT & GRANT-DEFENSE ORTHOGONAL FLOWCHARTS (5-TIER BOX GRAMMAR)
#   Tier 1: Solid Primary Header/Anchor (<=15% area, sharp 90deg corners, 0 shadow)
#   Tier 2: Solid Accent Focal Hub/Bottleneck (<=5% area, 1-2 max per figure)
#   Tier 3: Soft Tinted Grouping Zone (table_tint, optional 0.7pt dashed outline)
#   Tier 4: Crisp Hairline Outlined White Node (0.9-1.1pt Primary/Muted, or dashed)
#   Tier 5: Open Typography Notes & Orthogonal Connectors (0deg / 90deg ONLY)
# =============================================================================

def _wrap_diagram_text(text: str, max_units: float) -> str:
    """Wrap EN/CJK diagram box labels cleanly by proportional visual width."""
    s = " ".join(str(text or "").split()).strip()
    if not s:
        return ""
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in s)
    if not has_cjk:
        words = s.split(" ")
        lines, cur, cur_u = [], [], 0.0
        for w in words:
            wu = len(w) * 0.56
            if cur and cur_u + 0.30 + wu > max_units:
                lines.append(" ".join(cur))
                cur, cur_u = [w], wu
            else:
                cur.append(w)
                cur_u = (cur_u + 0.30 + wu) if cur[:-1] else wu
        if cur:
            lines.append(" ".join(cur))
        return "\n".join(lines)
    total_u = sum(1.0 if "\u4e00" <= ch <= "\u9fff" else 0.54 for ch in s)
    if total_u <= max_units:
        return s
    no_start = set("。，、；：！？）》】」』.,;:!?)")
    # Balanced 2-line split prevents 1-2 character CJK widows inside diagram boxes
    if total_u <= max_units * 1.92:
        target = total_u * 0.52
        best_i, best_diff, acc = None, 1e9, 0.0
        for i, ch in enumerate(s[:-1], start=1):
            acc += 1.0 if "\u4e00" <= ch <= "\u9fff" else 0.54
            if s[i] in no_start or acc > max_units:
                continue
            # Never split inside an ASCII word or number (e.g., '14', '0.04', 'eV')
            if ch.isascii() and (ch.isalnum() or ch == ".") and s[i].isascii() and (s[i].isalnum() or s[i] == "."):
                continue
            rem = total_u - acc
            if rem <= max_units:
                diff = abs(acc - target)
                if diff < best_diff:
                    best_diff, best_i = diff, i
        if best_i is not None:
            return s[:best_i].strip() + "\n" + s[best_i:].strip()
    lines_c, cur_s, cur_u = [], "", 0.0
    for ch in s:
        cu = 1.0 if "\u4e00" <= ch <= "\u9fff" else 0.54
        if cur_s and cur_u + cu > max_units and ch not in no_start:
            lines_c.append(cur_s)
            cur_s, cur_u = ch, cu
        else:
            cur_s += ch
            cur_u += cu
    if cur_s:
        lines_c.append(cur_s)
    return "\n".join(lines_c)


def _draw_ortho_arrow(ax, x1: float, y1: float, x2: float, y2: float, color: str, lw: float = 1.15, dashed: bool = False) -> None:
    ax.annotate(
        "",
        xy=(x2, y2),
        xytext=(x1, y1),
        arrowprops={
            "arrowstyle": "-|>,head_width=0.22,head_length=0.34",
            "color": color,
            "lw": lw,
            "linestyle": "--" if dashed else "-",
            "shrinkA": 0,
            "shrinkB": 0,
        },
        zorder=6,
    )


def render_research_roadmap_flow(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Research-Report Coupled Task-Decomposition / Technical-Roadmap Flowchart:
    - Top Upstream Tracks (Solid Primary Header + Hairline Outlined Steps)
    - Optional Central Converging Hub (Solid Accent Focal Node)
    - Optional Bottom Downstream Synthesis Band (Soft Tinted Zone + Outlined Step Chain)
    - Optional Right Verification Ladder (Stacked Outlined Modules + Dashed Feedback Loop)
    100% sharp 90-degree corners, zero shadows, zero gradients, 11.5-13pt projection fonts.
    """
    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.0, 0.01, 1.0, 0.98])
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.0, 6.4)
    ax.axis("off")

    upstream: List[Dict[str, Any]] = (spec.get("upstream_tracks") or [])[:3]
    hub: Optional[Dict[str, Any]] = spec.get("central_hub")
    downstream: Optional[Dict[str, Any]] = spec.get("downstream")
    right_ladder: Optional[Dict[str, Any]] = spec.get("right_ladder")

    has_right = bool(right_ladder and right_ladder.get("steps"))
    has_down = bool(downstream)
    main_r = 8.18 if has_right else 11.97
    main_l = 0.03
    up_top = 6.24
    up_bot = 2.86 if has_down else 0.30

    # --- 1. UPSTREAM PARALLEL TRACKS + OPTIONAL CENTRAL HUB ---
    n_up = max(1, len(upstream))
    has_hub = bool(hub and n_up == 2)
    hub_w = 1.65 if has_hub else 0.0
    gap_x = 0.34 if has_hub else 0.36
    avail_up_w = (main_r - main_l) - (hub_w + 2 * gap_x if has_hub else (n_up - 1) * gap_x)
    track_w = avail_up_w / n_up

    track_boxes: List[Tuple[float, float, float, float]] = []
    for idx, tr in enumerate(upstream):
        if has_hub and idx == 1:
            tx = main_l + track_w + gap_x + hub_w + gap_x
        else:
            tx = main_l + idx * (track_w + gap_x)
        is_f = bool(tr.get("focal", False))
        hdr_col = vs.palette.accent if is_f else vs.palette.primary

        # Subtle outer hairline grouping frame (dashed if auxiliary, solid hairline if core)
        ax.add_patch(
            Rectangle(
                (tx, up_bot), track_w, up_top - up_bot,
                facecolor=vs.palette.paper, edgecolor=vs.palette.hairline,
                linewidth=0.85, linestyle="--" if tr.get("dashed") else "-", zorder=1,
            )
        )
        # Tier 1: Solid Primary/Accent Header Bar
        hdr_h = 0.56
        ax.add_patch(
            Rectangle((tx, up_top - hdr_h), track_w, hdr_h, facecolor=hdr_col, edgecolor="none", zorder=3)
        )
        ax.text(
            tx + track_w / 2.0, up_top - hdr_h / 2.0,
            str(tr.get("header", f"Track {idx + 1}")),
            ha="center", va="center", fontsize=11.8, fontweight="bold", color=vs.palette.paper, zorder=4,
        )

        # Tier 4: Crisp Hairline Outlined White Step Boxes inside the track
        steps = list(tr.get("steps") or [])[:3]
        if steps:
            inner_pad_x = 0.18
            inner_top = up_top - hdr_h - 0.22
            inner_bot = up_bot + 0.18
            step_gap = 0.28
            step_h = (inner_top - inner_bot - (len(steps) - 1) * step_gap) / len(steps)
            sw_box = track_w - 2 * inner_pad_x
            max_u = max(8.0, sw_box * (width_in / 12.0) * 4.4)
            for s_i, st in enumerate(steps):
                sy_top = inner_top - s_i * (step_h + step_gap)
                sy_bot = sy_top - step_h
                st_txt = st.get("text", "") if isinstance(st, dict) else str(st)
                st_dashed = bool(st.get("dashed", False)) if isinstance(st, dict) else False
                ax.add_patch(
                    Rectangle(
                        (tx + inner_pad_x, sy_bot), sw_box, step_h,
                        facecolor=vs.palette.table_tint if s_i == 0 else vs.palette.paper,
                        edgecolor=vs.palette.primary if not st_dashed else vs.palette.muted,
                        linewidth=0.95, linestyle="--" if st_dashed else "-", zorder=3,
                    )
                )
                ax.text(
                    tx + track_w / 2.0, (sy_top + sy_bot) / 2.0,
                    _wrap_diagram_text(st_txt, max_u),
                    ha="center", va="center", fontsize=11.0,
                    fontweight="bold" if s_i == 0 else "normal",
                    color=vs.palette.primary if s_i == 0 else vs.palette.ink,
                    linespacing=1.24, zorder=4,
                )
                if s_i < len(steps) - 1:
                    _draw_ortho_arrow(
                        ax, tx + track_w / 2.0, sy_bot - 0.02, tx + track_w / 2.0, sy_bot - step_gap + 0.02,
                        vs.palette.primary, lw=1.05,
                    )
        track_boxes.append((tx, tx + track_w, up_bot, up_top))

    # Tier 2: Central Converging Hub (Solid Accent or Primary)
    hub_cx = (main_l + main_r) / 2.0
    hub_cy = (up_bot + up_top) / 2.0 - 0.15
    if has_hub and hub is not None:
        hx = main_l + track_w + gap_x
        hh = 1.48
        hy = hub_cy - hh / 2.0
        h_col = vs.palette.accent if hub.get("focal", True) else vs.palette.primary
        ax.add_patch(Rectangle((hx, hy), hub_w, hh, facecolor=h_col, edgecolor="none", zorder=4))
        hub_lbl = _wrap_diagram_text(hub.get("label", ""), max(6.0, hub_w * (width_in / 12.0) * 4.2))
        hub_sub = str(hub.get("sublabel") or "").strip()
        if hub_sub:
            ax.text(hx + hub_w / 2.0, hy + hh * 0.62, hub_lbl, ha="center", va="center", fontsize=11.5, fontweight="bold", color=vs.palette.paper, linespacing=1.20, zorder=5)
            ax.text(hx + hub_w / 2.0, hy + hh * 0.24, hub_sub, ha="center", va="center", fontsize=9.8, color=vs.palette.paper, alpha=0.92, zorder=5)
        else:
            ax.text(hx + hub_w / 2.0, hy + hh / 2.0, hub_lbl, ha="center", va="center", fontsize=11.6, fontweight="bold", color=vs.palette.paper, linespacing=1.22, zorder=5)
        # Converging horizontal arrows from left & right tracks into Hub
        _draw_ortho_arrow(ax, track_boxes[0][1] + 0.02, hub_cy, hx - 0.03, hub_cy, h_col, lw=1.35)
        _draw_ortho_arrow(ax, track_boxes[1][0] - 0.02, hub_cy, hx + hub_w + 0.03, hub_cy, h_col, lw=1.35)
        if has_down:
            _draw_ortho_arrow(ax, hx + hub_w / 2.0, hy - 0.02, hx + hub_w / 2.0, 2.38, h_col, lw=1.35)
    elif has_down:
        # Clean converging vertical arrows from each upstream track down into downstream band
        for tx0, tx1, _, _ in track_boxes:
            _draw_ortho_arrow(ax, (tx0 + tx1) / 2.0, up_bot - 0.02, (tx0 + tx1) / 2.0, 2.38, vs.palette.primary, lw=1.2)

    # --- 2. DOWNSTREAM SYNTHESIS BAND (Tier 3 Soft Tinted Zone + Tier 4 Step Chain) ---
    if has_down and downstream is not None:
        dn_top, dn_bot = 2.32, 0.22
        ax.add_patch(
            Rectangle(
                (main_l, dn_bot), main_r - main_l, dn_top - dn_bot,
                facecolor=vs.palette.table_tint, edgecolor=vs.palette.primary,
                linewidth=0.95, linestyle="--", zorder=1,
            )
        )
        dn_hdr_h = 0.50
        ax.add_patch(Rectangle((main_l, dn_top - dn_hdr_h), main_r - main_l, dn_hdr_h, facecolor=vs.palette.primary, edgecolor="none", zorder=3))
        ax.text(
            (main_l + main_r) / 2.0, dn_top - dn_hdr_h / 2.0,
            str(downstream.get("header", "Downstream Integration")),
            ha="center", va="center", fontsize=11.6, fontweight="bold", color=vs.palette.paper, zorder=4,
        )
        d_steps = list(downstream.get("steps") or [])[:4]
        if d_steps:
            pad_d = 0.20
            d_gap = 0.34
            n_d = len(d_steps)
            dw = ((main_r - main_l) - 2 * pad_d - (n_d - 1) * d_gap) / n_d
            dy_bot = dn_bot + 0.20
            dy_top = dn_top - dn_hdr_h - 0.20
            max_du = max(7.0, dw * (width_in / 12.0) * 4.5)
            for di, ds in enumerate(d_steps):
                dx = main_l + pad_d + di * (dw + d_gap)
                is_df = isinstance(ds, dict) and bool(ds.get("focal", False))
                d_txt = ds.get("text", "") if isinstance(ds, dict) else str(ds)
                ax.add_patch(
                    Rectangle(
                        (dx, dy_bot), dw, dy_top - dy_bot,
                        facecolor=vs.palette.accent if is_df else vs.palette.paper,
                        edgecolor=vs.palette.accent if is_df else vs.palette.primary,
                        linewidth=1.05, zorder=3,
                    )
                )
                ax.text(
                    dx + dw / 2.0, (dy_bot + dy_top) / 2.0,
                    _wrap_diagram_text(d_txt, max_du),
                    ha="center", va="center", fontsize=10.8,
                    fontweight="bold" if is_df else "normal",
                    color=vs.palette.paper if is_df else vs.palette.ink,
                    linespacing=1.22, zorder=4,
                )
                if di < n_d - 1:
                    _draw_ortho_arrow(ax, dx + dw + 0.02, (dy_bot + dy_top) / 2.0, dx + dw + d_gap - 0.02, (dy_bot + dy_top) / 2.0, vs.palette.primary, lw=1.15)

    # --- 3. RIGHT VERTICAL VERIFICATION / APPLICATION LADDER ---
    if has_right and right_ladder is not None:
        rl_l, rl_r = 8.68, 11.97
        rl_w = rl_r - rl_l
        rl_top, rl_bot = 6.24, 0.22
        # Horizontal bridge arrow from main block into right ladder
        bridge_y = 3.25
        _draw_ortho_arrow(ax, main_r + 0.04, bridge_y, rl_l - 0.04, bridge_y, vs.palette.accent, lw=1.45)

        ax.add_patch(Rectangle((rl_l, rl_bot), rl_w, rl_top - rl_bot, facecolor=vs.palette.paper, edgecolor=vs.palette.hairline, linewidth=0.9, zorder=1))
        rl_hdr_h = 0.56
        ax.add_patch(Rectangle((rl_l, rl_top - rl_hdr_h), rl_w, rl_hdr_h, facecolor=vs.palette.primary, edgecolor="none", zorder=3))
        ax.text(
            rl_l + rl_w / 2.0, rl_top - rl_hdr_h / 2.0,
            str(right_ladder.get("header", "Verification & Delivery")),
            ha="center", va="center", fontsize=11.6, fontweight="bold", color=vs.palette.paper, zorder=4,
        )
        r_steps = list(right_ladder.get("steps") or [])[:4]
        n_r = len(r_steps)
        r_pad_x = 0.18
        r_in_top = rl_top - rl_hdr_h - 0.24
        r_in_bot = rl_bot + (0.62 if right_ladder.get("dashed_feedback") else 0.20)
        r_gap = 0.34
        rh = (r_in_top - r_in_bot - (n_r - 1) * r_gap) / max(1, n_r)
        rw_in = rl_w - 2 * r_pad_x
        max_ru = max(8.0, rw_in * (width_in / 12.0) * 4.5)
        for ri, rs in enumerate(r_steps):
            ry_top = r_in_top - ri * (rh + r_gap)
            ry_bot = ry_top - rh
            is_rf = isinstance(rs, dict) and bool(rs.get("focal", False))
            r_title = rs.get("title", "") if isinstance(rs, dict) else str(rs)
            r_det = rs.get("detail", "") if isinstance(rs, dict) else ""
            ax.add_patch(
                Rectangle(
                    (rl_l + r_pad_x, ry_bot), rw_in, rh,
                    facecolor=vs.palette.table_tint if is_rf else vs.palette.paper,
                    edgecolor=vs.palette.accent if is_rf else vs.palette.primary,
                    linewidth=1.1 if is_rf else 0.95, zorder=3,
                )
            )
            if r_det:
                ax.text(rl_l + rl_w / 2.0, ry_bot + rh * 0.68, _wrap_diagram_text(r_title, max_ru), ha="center", va="center", fontsize=11.2, fontweight="bold", color=vs.palette.accent if is_rf else vs.palette.primary, linespacing=1.18, zorder=4)
                ax.text(rl_l + rl_w / 2.0, ry_bot + rh * 0.28, _wrap_diagram_text(r_det, max_ru), ha="center", va="center", fontsize=10.2, color=vs.palette.ink, linespacing=1.20, zorder=4)
            else:
                ax.text(rl_l + rl_w / 2.0, (ry_top + ry_bot) / 2.0, _wrap_diagram_text(r_title, max_ru), ha="center", va="center", fontsize=11.0, fontweight="bold", color=vs.palette.primary, linespacing=1.22, zorder=4)
            if ri < n_r - 1:
                _draw_ortho_arrow(ax, rl_l + rl_w / 2.0, ry_bot - 0.02, rl_l + rl_w / 2.0, ry_bot - r_gap + 0.02, vs.palette.primary, lw=1.1)

        if right_ladder.get("dashed_feedback"):
            fb_y = rl_bot + 0.30
            ax.plot([rl_l + r_pad_x, rl_r - r_pad_x], [fb_y + 0.16, fb_y + 0.16], color=vs.palette.accent, lw=0.85, ls="--", zorder=3)
            ax.text(rl_l + rl_w / 2.0, fb_y - 0.04, str(right_ladder["dashed_feedback"]), ha="center", va="center", fontsize=9.8, fontweight="bold", color=vs.palette.accent, zorder=4)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_mechanism_architecture_flow(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Dual-Zone Brokerage Research-Report Mechanism / System Architecture Flowchart:
    - Two parallel structured zones (Left & Right) separated by a clean channel & optional orthogonal bridge arrow
    - Each zone combines:
        * Tier 1 Solid Primary Header Bar (+ optional inline Soft Tinted Subhead)
        * Tier 4 Crisp Hairline Outlined step chains (`kind='chain'`) & parallel module boxes (`kind='parallel'`)
        * Tier 2 Single Solid Accent focal highlight bar (`kind='banner'`, <= 1 per zone)
        * Tier 5 Open typography explanatory note (`kind='note'`)
    """
    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.0, 0.01, 1.0, 0.98])
    ax.set_xlim(0.0, 12.0)
    ax.set_ylim(0.0, 6.4)
    ax.axis("off")

    zones: List[Dict[str, Any]] = (spec.get("zones") or [])[:2]
    n_z = max(1, len(zones))
    bridge_lbl = str(spec.get("bridge_label") or "").strip()
    gap_w = 1.08 if (n_z == 2 and bridge_lbl) else 0.44
    zw = (11.94 - (n_z - 1) * gap_w) / n_z

    for z_idx, z in enumerate(zones):
        zx = 0.03 + z_idx * (zw + gap_w)
        z_top, z_bot = 6.24, 0.16
        # Outer light hairline boundary (zero heavy card fill!)
        ax.add_patch(Rectangle((zx, z_bot), zw, z_top - z_bot, facecolor=vs.palette.paper, edgecolor=vs.palette.hairline, linewidth=0.9, zorder=1))

        # Tier 1 Solid Primary Header Bar (+ optional Tinted Subhead bar beside it)
        hdr_h = 0.56
        sub_txt = str(z.get("subhead") or "").strip()
        if sub_txt:
            tag_w = min(zw * 0.34, 2.05)
            ax.add_patch(Rectangle((zx, z_top - hdr_h), tag_w, hdr_h, facecolor=vs.palette.primary, edgecolor="none", zorder=3))
            ax.text(zx + tag_w / 2.0, z_top - hdr_h / 2.0, str(z.get("header", "")), ha="center", va="center", fontsize=11.6, fontweight="bold", color=vs.palette.paper, zorder=4)
            ax.add_patch(Rectangle((zx + tag_w, z_top - hdr_h), zw - tag_w, hdr_h, facecolor=vs.palette.table_tint, edgecolor="none", zorder=2))
            ax.plot([zx, zx + zw], [z_top - hdr_h, z_top - hdr_h], color=vs.palette.primary, lw=0.85, zorder=4)
            ax.text(zx + tag_w + 0.16, z_top - hdr_h / 2.0, sub_txt, ha="left", va="center", fontsize=11.0, fontweight="bold", color=vs.palette.primary, zorder=4)
        else:
            ax.add_patch(Rectangle((zx, z_top - hdr_h), zw, hdr_h, facecolor=vs.palette.primary, edgecolor="none", zorder=3))
            ax.text(zx + zw / 2.0, z_top - hdr_h / 2.0, str(z.get("header", "")), ha="center", va="center", fontsize=11.8, fontweight="bold", color=vs.palette.paper, zorder=4)

        stages: List[Dict[str, Any]] = list(z.get("stages") or [])[:4]
        if not stages:
            continue
        pad_x = 0.22
        in_w = zw - 2 * pad_x
        cur_top = z_top - hdr_h - 0.22
        avail_h = cur_top - (z_bot + 0.18)
        weights = [0.68 if st.get("kind") in ("banner", "note") else 1.25 for st in stages]
        gap_y = 0.28
        usable_h = max(0.8, avail_h - (len(stages) - 1) * gap_y)
        w_sum = sum(weights)

        y_cursor = cur_top
        for s_idx, st in enumerate(stages):
            sh = usable_h * (weights[s_idx] / w_sum)
            sy_bot = y_cursor - sh
            kind = st.get("kind", "chain")
            max_u_full = max(12.0, in_w * (width_in / 12.0) * 4.6)

            if kind == "banner":
                is_acc = bool(st.get("focal", True))
                b_fc = vs.palette.accent if is_acc else vs.palette.table_tint
                b_tc = vs.palette.paper if is_acc else vs.palette.primary
                ax.add_patch(Rectangle((zx + pad_x, sy_bot), in_w, sh, facecolor=b_fc, edgecolor="none" if is_acc else vs.palette.primary, lw=0.8, zorder=3))
                ax.text(zx + zw / 2.0, (y_cursor + sy_bot) / 2.0, _wrap_diagram_text(st.get("text", ""), max_u_full), ha="center", va="center", fontsize=11.0, fontweight="bold", color=b_tc, linespacing=1.18, zorder=4)
            elif kind == "note":
                note_u = max(16.0, in_w * (width_in / 12.0) * 5.6)
                ax.text(zx + pad_x, (y_cursor + sy_bot) / 2.0, _wrap_diagram_text(st.get("text", ""), note_u), ha="left", va="center", fontsize=10.5, color=vs.palette.ink, linespacing=1.28, zorder=4)
            elif kind == "chain":
                items = list(st.get("items") or [])[:4]
                n_it = max(1, len(items))
                cg = 0.30
                cw = (in_w - (n_it - 1) * cg) / n_it
                f_idx = st.get("focal_index")
                max_cu = max(5.5, cw * (width_in / 12.0) * 4.4)
                for ci, it in enumerate(items):
                    cx0 = zx + pad_x + ci * (cw + cg)
                    is_cf = (f_idx is not None and ci == int(f_idx))
                    ax.add_patch(
                        Rectangle(
                            (cx0, sy_bot), cw, sh,
                            facecolor=vs.palette.accent if is_cf else vs.palette.paper,
                            edgecolor=vs.palette.accent if is_cf else vs.palette.primary,
                            linewidth=1.05, zorder=3,
                        )
                    )
                    ax.text(cx0 + cw / 2.0, (y_cursor + sy_bot) / 2.0, _wrap_diagram_text(str(it), max_cu), ha="center", va="center", fontsize=10.6, fontweight="bold" if is_cf else "normal", color=vs.palette.paper if is_cf else vs.palette.ink, linespacing=1.20, zorder=4)
                    if ci < n_it - 1:
                        _draw_ortho_arrow(ax, cx0 + cw + 0.02, (y_cursor + sy_bot) / 2.0, cx0 + cw + cg - 0.02, (y_cursor + sy_bot) / 2.0, vs.palette.primary, lw=1.1)
            else:
                # kind == "parallel": 2-3 outlined or dashed side-by-side boxes
                items = list(st.get("items") or [])[:3]
                n_it = max(1, len(items))
                pg = 0.22
                pw = (in_w - (n_it - 1) * pg) / n_it
                max_pu = max(6.5, pw * (width_in / 12.0) * 4.4)
                for pi, it in enumerate(items):
                    px0 = zx + pad_x + pi * (pw + pg)
                    p_title = it.get("title", "") if isinstance(it, dict) else str(it)
                    p_det = it.get("detail", "") if isinstance(it, dict) else ""
                    p_dashed = isinstance(it, dict) and bool(it.get("dashed", False))
                    p_focal = isinstance(it, dict) and bool(it.get("focal", False))
                    ax.add_patch(
                        Rectangle(
                            (px0, sy_bot), pw, sh,
                            facecolor=vs.palette.table_tint if p_focal else vs.palette.paper,
                            edgecolor=vs.palette.accent if p_focal else (vs.palette.muted if p_dashed else vs.palette.primary),
                            linewidth=1.05 if p_focal else 0.90,
                            linestyle="--" if p_dashed else "-", zorder=3,
                        )
                    )
                    if p_det:
                        ax.text(px0 + pw / 2.0, sy_bot + sh * 0.69, _wrap_diagram_text(p_title, max_pu), ha="center", va="center", fontsize=10.8, fontweight="bold", color=vs.palette.accent if p_focal else vs.palette.primary, linespacing=1.16, zorder=4)
                        ax.text(px0 + pw / 2.0, sy_bot + sh * 0.28, _wrap_diagram_text(p_det, max_pu), ha="center", va="center", fontsize=9.8, color=vs.palette.ink, linespacing=1.18, zorder=4)
                    else:
                        ax.text(px0 + pw / 2.0, (y_cursor + sy_bot) / 2.0, _wrap_diagram_text(p_title, max_pu), ha="center", va="center", fontsize=10.6, fontweight="bold" if p_focal else "normal", color=vs.palette.primary, linespacing=1.20, zorder=4)

            if s_idx < len(stages) - 1 and st.get("connect_next", True) and stages[s_idx + 1].get("kind") != "note":
                _draw_ortho_arrow(ax, zx + zw / 2.0, sy_bot - 0.02, zx + zw / 2.0, sy_bot - gap_y + 0.02, vs.palette.primary, lw=1.05)
            y_cursor = sy_bot - gap_y

    # Optional horizontal bridge arrow between Zone 1 and Zone 2
    if n_z == 2 and bridge_lbl:
        bx1 = 0.03 + zw + 0.08
        bx2 = 0.03 + zw + gap_w - 0.08
        by = 3.20
        _draw_ortho_arrow(ax, bx1, by, bx2, by, vs.palette.accent, lw=1.45)
        ax.text(
            (bx1 + bx2) / 2.0, by + 0.24, _wrap_diagram_text(bridge_lbl, 4.5),
            ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=vs.palette.accent,
            linespacing=1.18,
            bbox={"facecolor": vs.palette.paper, "edgecolor": "none", "pad": 1.2}, zorder=7,
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


# =============================================================================
# 7. MODERN ARCHITECTURAL INFOGRAPHIC CHARTS (v4.0: HANGING BAR, NODE-LINK, WINNER MINIBARS)
# =============================================================================

def render_hanging_baseline_bar(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Baseline-Hanging Bar Chart (inspired by modern editorial regression slides):
    - Crisp Accent horizontal BASELINE rule at y = 0.0
    - Subtle dashed upper zone (`expected_note`, e.g. 'Expected premium (not observed)')
    - Flat muted neutral/focal bars hanging DOWNWARD from baseline showing negative/missing effects
    """
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300)
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color(vs.palette.muted)
    ax.spines["left"].set_linewidth(0.85)
    ax.set_xticks([])

    labels = list(spec["labels"])
    values = [float(v) for v in spec["values"]]
    # Ensure hanging direction (negative values hang down; positive input magnitudes also supported via negative display)
    hang_vals = [-abs(v) if v > 0 and spec.get("force_downward", True) else v for v in values]
    xs = np.arange(len(labels), dtype=float)
    min_v = min(hang_vals) if hang_vals else -10.0
    span = max(1.0, abs(min_v))
    decimals = int(spec.get("decimals", 1))
    suffix = spec.get("suffix", "%")
    focal_idx = spec.get("focal_index")

    # Subtle upper dashed zone ("Expected premium (not observed)")
    exp_h = span * 0.28
    band_left = -0.48
    band_right = len(labels) - 0.52
    ax.add_patch(
        Rectangle((band_left, 0.0), band_right - band_left, exp_h, facecolor=vs.palette.table_tint, edgecolor=vs.palette.hairline, linewidth=0.75, linestyle="--", zorder=1)
    )
    if spec.get("expected_label"):
        ax.text(
            band_left + 0.10, exp_h * 0.50, str(spec["expected_label"]),
            ha="left", va="center", fontsize=9.8, color=vs.palette.muted, style="italic", zorder=3,
        )

    # Crisp Accent horizontal BASELINE rule aligned cleanly to the band bounds
    ax.plot([band_left - 0.07, band_right + 0.04], [0.0, 0.0], color=vs.palette.accent, linewidth=1.45, zorder=4)
    if spec.get("baseline_label"):
        ax.text(
            band_right - 0.04, exp_h * 0.18, str(spec["baseline_label"]),
            ha="right", va="bottom", fontsize=9.5, fontweight="bold", color=vs.palette.accent, zorder=5,
        )

    # Hanging bars (graduated calm gray or single focal accent)
    bar_grays = ("#D7DBE2", "#BFC5CF", "#A4ACB8", "#8B94A3")
    bar_w = 0.58
    for i, (x_i, hv, lbl) in enumerate(zip(xs, hang_vals, labels)):
        is_f = (focal_idx is not None and i == int(focal_idx))
        fc = vs.palette.accent if is_f else bar_grays[i % len(bar_grays)]
        ax.bar([x_i], [hv], width=bar_w, color=fc, edgecolor="none", zorder=3)
        # Category label tucked cleanly inside upper bar near baseline
        t_col = vs.palette.paper if is_f else vs.palette.ink
        ax.text(
            x_i, hv * 0.36, _wrap_diagram_text(lbl, 8.0),
            ha="center", va="center", fontsize=9.8, fontweight="bold", color=t_col, linespacing=1.15, zorder=5,
        )
        # Numeric value cleanly below bar bottom
        v_str = format_decimal(hv, decimals=decimals, signed=True, suffix=suffix)
        ax.text(
            x_i, hv - span * 0.07, v_str,
            ha="center", va="top", fontsize=10.4, fontweight="bold",
            color=vs.palette.accent if is_f else vs.palette.primary, zorder=5,
        )

    ax.set_xlim(-0.55, band_right + 0.08)
    ax.set_ylim(min_v - span * 0.24, exp_h * 1.25)
    ax.spines["left"].set_bounds(min_v - span * 0.04, exp_h)
    ax.set_yticks([])
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], fontsize=10.2, color=vs.palette.muted, labelpad=6)
    if spec.get("title"):
        ax.set_title(spec["title"], loc="left", fontsize=11.8, fontweight="bold", color=vs.palette.primary, pad=8)

    fig.tight_layout(pad=0.35)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_node_link_metrics(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Editorial Circular Node-Link Metric Infographic (e.g., Rating 0.4 -> Price +3.5%; Reviews 95 -> Price +1.3%):
    - Pure aspect-equal circular nodes (never squashed ovals!) connected by flat architectural mist bands
    - Tiny Accent signal dot beside each focal value; zero gradients, zero shadows
    """
    from matplotlib.patches import Circle, Polygon

    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    pairs: List[Dict[str, Any]] = list(spec.get("pairs") or [])[:3]
    n_p = max(1, len(pairs))
    # Maintain natural aspect proportional to width_in / height_in
    H = 6.0
    W = H * (width_in / max(0.5, height_in))
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)

    row_h = H / n_p
    r_left = min(row_h * 0.38, W * 0.19)
    r_right = r_left * 1.08
    cx_l = W * 0.28
    cx_r = W * 0.72

    for idx, pr in enumerate(pairs):
        cy = H - (idx + 0.5) * row_h
        # Flat tapered geometric connecting band tangent to left and right circles (zero gradient!)
        band_pts = [
            (cx_l, cy + r_left * 0.98),
            (cx_r, cy + r_right * 0.98),
            (cx_r, cy - r_right * 0.98),
            (cx_l, cy - r_left * 0.98),
        ]
        ax.add_patch(
            Polygon(band_pts, closed=True, facecolor=vs.palette.table_tint, edgecolor=vs.palette.hairline, linewidth=0.85, zorder=1)
        )
        # Left & right crisp white circles with subtle hairline perimeter
        for cx_c, rad_c, lbl_k, val_k, is_right in (
            (cx_l, r_left, "left_label", "left_value", False),
            (cx_r, r_right, "right_label", "right_value", True),
        ):
            ax.add_patch(
                Circle((cx_c, cy), rad_c, facecolor=vs.palette.paper, edgecolor="#C5CBD4", linewidth=1.15, zorder=3)
            )
            lbl_s = _wrap_diagram_text(str(pr.get(lbl_k, "")), 10.0)
            val_s = str(pr.get(val_k, ""))
            fs_val = 15.8 if is_right else 15.0
            # Estimate exact data-unit half-width of val_s so the coral accent dot NEVER touches '+' or '-'!
            data_per_in = W / max(0.5, width_in * 0.96)
            est_val_w = len(val_s) * (fs_val / 72.0) * 0.58 * data_per_in
            dot_r = rad_c * 0.062
            dot_gap = rad_c * 0.14
            # Shift text slightly right so dot + gap + text stay optically centered inside the circle
            txt_x = cx_c + dot_r + dot_gap * 0.45
            dot_x = max(cx_c - rad_c * 0.78, txt_x - est_val_w * 0.50 - dot_gap)
            ax.text(
                cx_c, cy + rad_c * 0.32, lbl_s,
                ha="center", va="center", fontsize=10.2, fontweight="bold", color=vs.palette.muted, linespacing=1.12, zorder=5,
            )
            ax.text(
                txt_x, cy - rad_c * 0.22, val_s,
                ha="center", va="center", fontsize=fs_val, fontweight="bold",
                color=vs.palette.primary, zorder=5,
            )
            ax.add_patch(Circle((dot_x, cy - rad_c * 0.20), dot_r, facecolor=vs.palette.accent, edgecolor="none", zorder=6))

        # Subtle center directional arrow inside the tapered band
        mid_x = (cx_l + cx_r) / 2.0
        _draw_ortho_arrow(ax, mid_x - 0.22, cy, mid_x + 0.22, cy, vs.palette.muted, lw=1.0)
        if pr.get("bridge_note"):
            ax.text(mid_x, cy + 0.22, str(pr["bridge_note"]), ha="center", va="bottom", fontsize=8.8, color=vs.palette.muted, zorder=5)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_stacked_winner_minibars(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Vertically Stacked Mini Horizontal Bar Charts where ONLY Winning Entity Bars Light Up:
    - Non-winning peer bars stay calm neutral #DCDFE5 gray
    - Winning indices light up in locked palette.get_entity_colors()[i]
    - Directly answers 'who leads at each stage?' without color rainbow noise
    """
    _apply_editorial_rc(vs)
    panels: List[Dict[str, Any]] = list(spec.get("panels") or [])[:4]
    n_p = max(1, len(panels))
    fig, axes = plt.subplots(n_p, 1, figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    if n_p == 1:
        axes = [axes]

    e_cols = vs.palette.get_entity_colors()
    muted_bar = "#DCDFE5"

    for ax, pan in zip(axes, panels):
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_facecolor(vs.palette.table_tint)
        labels = list(pan.get("labels") or [])
        vals = [float(v) for v in (pan.get("values") or [])]
        winners = set(int(w) for w in (pan.get("winners") or []))
        suffix = str(pan.get("suffix", "%"))
        decimals = int(pan.get("decimals", 0))
        max_v = max(vals) if vals else 1.0

        ys = np.arange(len(labels), dtype=float)
        cols = [e_cols[i % len(e_cols)] if i in winners else muted_bar for i in range(len(labels))]
        bars = ax.barh(ys, vals, height=0.62, color=cols, edgecolor="none", zorder=3)
        ax.invert_yaxis()
        ax.set_yticks(ys)
        ax.set_yticklabels(labels, fontsize=9.8, fontweight="bold", color=vs.palette.ink)
        ax.tick_params(axis="y", length=0, pad=4)
        ax.set_xticks([])
        ax.set_xlim(0.0, max_v * 1.32)

        for i, (b, v) in enumerate(zip(bars, vals)):
            is_w = i in winners
            v_str = format_decimal(v, decimals=decimals, suffix=suffix)
            ax.text(
                v + max_v * 0.04, b.get_y() + b.get_height() / 2.0, v_str,
                ha="left", va="center", fontsize=9.4,
                fontweight="bold" if is_w else "normal",
                color=vs.palette.ink if is_w else vs.palette.muted,
                zorder=5,
            )
        ax.set_title(str(pan.get("title", "")), loc="left", fontsize=10.5, fontweight="bold", color=vs.palette.primary, pad=6)

    fig.tight_layout(pad=0.45, h_pad=0.95)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_editorial_cover_plate(
    spec: Dict[str, Any], vs: VisualSystem, width_in: float, height_in: float, out_path: Path
) -> Path:
    """Clean Matplotlib fallback for editorial_cover_plate when pure-Python renderer is used."""
    from matplotlib.patches import Circle
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax.set_facecolor(vs.palette.paper)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis("off")
    ax.add_patch(Circle((6.8, 8.8), 2.1, fill=False, edgecolor=vs.palette.hairline, linestyle="--", lw=1.0))
    ax.add_patch(Circle((6.8, 8.8), 0.55, facecolor=_blend_hex(vs.palette.accent, vs.palette.paper, 0.16), edgecolor=vs.palette.accent, lw=1.2))
    ax.add_patch(Rectangle((1.6, 3.0), 3.0, 4.2, facecolor=vs.palette.table_tint, edgecolor=vs.palette.primary, lw=1.2))
    ax.add_patch(Rectangle((3.6, 3.0), 4.0, 2.8, facecolor=vs.palette.paper, edgecolor=vs.palette.primary, lw=1.3))
    ax.plot([0.5, 9.5], [3.0, 3.0], color=vs.palette.primary, lw=1.6)
    ax.text(1.0, 10.6, str(spec.get("badge_value", "")), fontsize=10.5, fontweight="bold", color=vs.palette.accent)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_sankey_flow(
    spec: Dict[str, Any], vs: VisualSystem, width_in: float, height_in: float, out_path: Path
) -> Path:
    """Clean Matplotlib fallback for sankey_flow (full smooth cubic Bézier version lives in svg_factory.py)."""
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax.set_facecolor(vs.palette.paper)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")
    mids = list(spec.get("mid_nodes") or [])
    ends = list(spec.get("end_nodes") or [])
    ax.add_patch(Rectangle((0.4, 0.8), 0.25, 4.4, facecolor=vs.palette.primary))
    for i, m in enumerate(mids):
        y = 4.6 - i * (4.0 / max(1, len(mids)))
        col = vs.palette.accent if m.get("focal") else vs.palette.primary
        ax.add_patch(Rectangle((5.2, y - 0.5), 0.25, 0.8, facecolor=col))
        ax.text(5.0, y - 0.1, str(m.get("label", "")), ha="right", va="center", fontsize=10.0, fontweight="bold", color=col)
    for i, e in enumerate(ends):
        y = 4.4 - i * (3.8 / max(1, len(ends)))
        col = vs.palette.accent if e.get("focal") else vs.palette.primary
        ax.add_patch(Rectangle((9.2, y - 0.5), 0.25, 0.9, facecolor=col))
        ax.text(9.6, y - 0.1, str(e.get("label", "")), ha="left", va="center", fontsize=10.0, fontweight="bold", color=col)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_thin_ring_donut(
    spec: Dict[str, Any], vs: VisualSystem, width_in: float, height_in: float, out_path: Path
) -> Path:
    """Clean Matplotlib fallback for thin_ring_donut."""
    return render_donut_small_multiples(
        {"donuts": [{"title": spec.get("title", ""), "center": spec.get("center_value", ""), "slices": spec.get("slices") or []}]},
        vs, width_in, height_in, out_path,
    )


def render_regional_corridor_map(
    spec: Dict[str, Any], vs: VisualSystem, width_in: float, height_in: float, out_path: Path
) -> Path:
    """Clean Matplotlib fallback for regional_corridor_map (bespoke SVG version lives in svg_factory.py)."""
    _apply_editorial_rc(vs)
    fig, ax = plt.subplots(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax.set_facecolor(vs.palette.paper)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    pins = list(spec.get("pins") or [])[:4]
    coords = [(6.2, 4.4), (7.0, 2.8), (6.0, 1.4), (3.4, 2.8)]
    for i, pin in enumerate(pins):
        px, py = coords[i]
        col = vs.palette.accent if pin.get("focal") else vs.palette.primary
        ax.scatter([px], [py], s=90 if pin.get("focal") else 55, color=col, zorder=4)
        ax.text(px + 0.35, py, f"{pin.get('label', '')} {pin.get('value', '')}", va="center", fontsize=10.5, fontweight="bold", color=col)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_tonal_chevron_flow(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """Monochrome Primary tonal ramp chamfered chevron sequence + Accent culmination + bottom arrow."""
    from matplotlib.patches import Polygon

    _apply_editorial_rc(vs)
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.92])
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")

    steps = list(spec.get("steps") or [])[:6]
    n = max(1, len(steps))
    gap = 0.22
    sw = (11.6 - gap * (n - 1)) / n
    alphas = [1.0, 0.84, 0.68, 0.54, 0.40, 0.26]
    for i, st in enumerate(steps):
        x0 = 0.2 + i * (sw + gap)
        is_last = bool(st.get("focal", i == n - 1))
        pts = [(x0, 1.35), (x0 + sw, 1.35), (x0 + sw, 4.95), (x0, 5.55)]
        if is_last:
            fc, ec, tc, sc = vs.palette.paper, vs.palette.accent, vs.palette.accent, vs.palette.ink
            lw = 1.6
        else:
            a = alphas[min(i, len(alphas) - 1)]
            fc = _blend_hex(vs.palette.primary, vs.palette.paper, a)
            ec, lw = "none", 0.0
            tc = vs.palette.paper if a >= 0.52 else vs.palette.primary
            sc = vs.palette.paper if a >= 0.52 else vs.palette.ink
        ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2))
        ax.text(x0 + 0.14, 4.68, f"{i + 1:02d}", fontsize=11.5, fontweight="bold", color=tc, alpha=0.85, zorder=3)
        ax.text(x0 + 0.14, 4.05, _wrap_diagram_text(str(st.get("title", "")), max(6.0, sw * 4.2)), fontsize=11.5, fontweight="bold", color=tc, va="top", linespacing=1.18, zorder=3)
        if st.get("detail"):
            ax.text(x0 + 0.14, 2.75, _wrap_diagram_text(str(st["detail"]), max(7.0, sw * 4.6)), fontsize=9.8, color=sc, va="top", linespacing=1.22, zorder=3)

    if spec.get("summary_arrow"):
        ax.text(6.0, 0.72, str(spec["summary_arrow"]), ha="center", va="bottom", fontsize=11.0, fontweight="bold", color=vs.palette.primary)
        ax.annotate("", xy=(11.8, 0.42), xytext=(0.2, 0.42), arrowprops={"arrowstyle": "-|>,head_width=0.25,head_length=0.45", "color": vs.palette.accent, "lw": 2.2})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_editorial_logic_fallback(
    spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    """
    Pure-Python 300-DPI Matplotlib fallback for the 5 v6.0.0 Editorial Logic-to-Graphic types
    (`editorial_parallel`, `editorial_hub`, `editorial_process`, `editorial_cycle`, `editorial_pyramid`)
    when running without Chromium/Playwright (`--renderer python`).
    """
    from matplotlib.patches import Circle, Polygon, Rectangle

    _apply_editorial_rc(vs)
    kind = str(spec.get("type") or "editorial_parallel")
    fig = plt.figure(figsize=(width_in, height_in), dpi=300, facecolor=vs.palette.paper)
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.92])
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis("off")
    p = vs.palette

    if kind == "editorial_pyramid":
        layers = list(spec.get("layers") or spec.get("tiers") or spec.get("steps") or [])[:5]
        n = max(2, len(layers))
        is_dn = str(spec.get("direction") or "up").lower() == "down"
        th = 5.2 / n
        for i, ly in enumerate(layers):
            yt = 5.6 - i * th
            yb = yt - th + 0.12
            ym = (yt + yb) / 2.0
            f0, f1 = i / n, (i + 1) / n
            hw0 = (2.1 - f0 * 1.45) if is_dn else (0.65 + f0 * 1.45)
            hw1 = (2.1 - f1 * 1.45) if is_dn else (0.65 + f1 * 1.45)
            is_f = bool(ly.get("focal", i == (n - 1 if is_dn else 0)))
            fc = p.accent if is_f else _blend_hex(p.primary, p.paper, 0.28 + 0.16 * i)
            tc = p.paper if (is_f or i >= 2) else p.primary
            pts = [(2.5 - hw0, yt), (2.5 + hw0, yt), (2.5 + hw1, yb), (2.5 - hw1, yb)]
            ax.add_patch(Polygon(pts, closed=True, facecolor=fc, edgecolor="none", zorder=2))
            ax.text(2.5, ym, str(ly.get("label") or ly.get("code") or f"L{i+1}"), ha="center", va="center", fontsize=12.5, fontweight="bold", color=tc, zorder=3)
            ax.plot([2.5 + (hw0 + hw1) / 2 + 0.1, 5.2], [ym, ym], color=p.accent if is_f else p.primary, lw=1.2)
            ax.text(5.4, ym + 0.16, str(ly.get("title") or ""), va="center", fontsize=12.5, fontweight="bold", color=p.accent if is_f else p.primary)
            ax.text(5.4, ym - 0.20, _wrap_diagram_text(str(ly.get("detail") or ly.get("text") or ""), 34), va="center", fontsize=10.5, color=p.ink)
    elif kind == "editorial_hub":
        hub = spec.get("hub") if isinstance(spec.get("hub"), dict) else {"title": str(spec.get("hub") or "")}
        branches = list(spec.get("branches") or spec.get("items") or [])[:6]
        n = max(1, len(branches))
        ax.add_patch(Rectangle((0.2, 1.0), 3.1, 4.0, facecolor=p.primary, edgecolor="none", zorder=2))
        ax.add_patch(Rectangle((0.2, 1.0), 0.1, 4.0, facecolor=p.accent, edgecolor="none", zorder=3))
        ax.text(0.55, 3.3, _wrap_diagram_text(str(hub.get("title") or ""), 12), fontsize=14, fontweight="bold", color=p.paper, va="center", zorder=4)
        ax.text(0.55, 2.0, _wrap_diagram_text(str(hub.get("detail") or ""), 16), fontsize=10.5, color=p.paper, va="center", zorder=4)
        rh = 5.2 / n
        ax.plot([3.3, 3.9], [3.0, 3.0], color=p.primary, lw=1.5)
        ax.plot([3.9, 3.9], [5.6 - rh * 0.5, 0.4 + rh * 0.5], color=p.primary, lw=1.3)
        for i, br in enumerate(branches):
            ym = 5.6 - (i + 0.5) * rh
            is_f = bool(br.get("focal", False))
            ax.plot([3.9, 4.4], [ym, ym], color=p.accent if is_f else p.primary, lw=1.3)
            ax.text(4.6, ym + 0.15, f"{i+1:02d}  {br.get('title', '')}", va="center", fontsize=12.5, fontweight="bold", color=p.accent if is_f else p.primary)
            ax.text(4.6, ym - 0.18, _wrap_diagram_text(str(br.get("detail") or ""), 38), va="center", fontsize=10.2, color=p.ink)
    elif kind == "editorial_cycle":
        core = spec.get("core") if isinstance(spec.get("core"), dict) else {"title": str(spec.get("core") or "")}
        nodes = list(spec.get("nodes") or spec.get("steps") or [])[:5]
        n = max(3, len(nodes))
        cx, cy, r = 6.0, 3.0, 1.85
        ax.add_patch(Circle((cx, cy), r, facecolor="none", edgecolor=p.primary, lw=1.8, zorder=2))
        ax.add_patch(Circle((cx, cy), r * 0.55, facecolor=p.table_tint, edgecolor=p.primary, lw=1.2, zorder=2))
        ax.text(cx, cy, _wrap_diagram_text(str(core.get("title") or ""), 10), ha="center", va="center", fontsize=12.5, fontweight="bold", color=p.primary, zorder=4)
        for i, nd in enumerate(nodes):
            ang = math.radians(-135 + i * (360.0 / n))
            nx, ny = cx + r * math.cos(ang), cy + r * math.sin(ang)
            is_f = bool(nd.get("focal", False))
            ax.add_patch(Circle((nx, ny), 0.30, facecolor=p.accent if is_f else p.primary, edgecolor="none", zorder=4))
            ax.text(nx, ny, f"{i+1:02d}", ha="center", va="center", fontsize=10.5, fontweight="bold", color=p.paper, zorder=5)
            side_x = (cx + r + 0.75) if nx >= cx else (cx - r - 0.75)
            ha = "left" if nx >= cx else "right"
            ax.text(side_x, ny + 0.16, str(nd.get("title") or ""), ha=ha, va="center", fontsize=12, fontweight="bold", color=p.accent if is_f else p.primary)
            ax.text(side_x, ny - 0.20, _wrap_diagram_text(str(nd.get("detail") or ""), 18), ha=ha, va="center", fontsize=9.8, color=p.ink)
    else:  # editorial_parallel & editorial_process
        items = list(spec.get("items") or spec.get("steps") or spec.get("milestones") or [])[:6]
        n = max(1, len(items))
        gap = 0.28
        cw = (11.6 - gap * (n - 1)) / n
        for i, it in enumerate(items):
            x0 = 0.2 + i * (cw + gap)
            is_f = bool(it.get("focal", False))
            col = p.accent if is_f else p.primary
            ax.add_patch(Rectangle((x0, 5.45), cw, 0.08, facecolor=col, edgecolor="none"))
            ax.text(x0 + 0.1, 4.95, str(it.get("stat") or it.get("code") or f"{i+1:02d}"), fontsize=24, fontweight="bold", color=col, va="top")
            ax.text(x0 + 0.1, 3.85, _wrap_diagram_text(str(it.get("title") or ""), max(6.0, cw * 4.5)), fontsize=12.5, fontweight="bold", color=p.primary, va="top")
            ax.text(x0 + 0.1, 2.75, _wrap_diagram_text(str(it.get("detail") or it.get("text") or ""), max(8.0, cw * 5.2)), fontsize=10.5, color=p.ink, va="top", linespacing=1.28)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor=vs.palette.paper)
    plt.close(fig)
    return out_path


def render_chart_from_spec(
    chart_spec: Dict[str, Any],
    vs: VisualSystem,
    width_in: float,
    height_in: float,
    out_path: Path,
) -> Path:
    dispatch = {
        "event_study": render_event_study,
        "bar_comparison": render_bar_comparison,
        "line_series": render_line_series,
        "waterfall_bridge": render_waterfall_bridge,
        "stacked_bar_cagr": render_stacked_bar_cagr,
        "clustered_diff_bar": render_clustered_diff_bar,
        "marimekko": render_marimekko,
        "butterfly_tornado": render_butterfly_tornado,
        "evm_burndown": render_evm_burndown,
        "risk_matrix": render_risk_matrix,
        "area_line_combo": render_area_line_combo,
        "combo_bar_line": render_combo_bar_line,
        "line_target_band": render_line_target_band,
        "radar_multi_dim": render_radar_multi_dim,
        "bubble_matrix": render_bubble_matrix,
        "treemap_drivers": render_treemap_drivers,
        "donut_small_multiples": render_donut_small_multiples,
        "marginal_effects_jn": render_marginal_effects_jn,
        "inverted_u": render_inverted_u,
        "forest_robustness": render_forest_robustness,
        "venn_three_way": render_venn_three_way,
        "causal_loop_diagram": render_causal_loop_diagram,
        "harvey_ball_matrix": render_harvey_ball_matrix,
        "research_roadmap_flow": render_research_roadmap_flow,
        "mechanism_architecture_flow": render_mechanism_architecture_flow,
        "hanging_baseline_bar": render_hanging_baseline_bar,
        "node_link_metrics": render_node_link_metrics,
        "stacked_winner_minibars": render_stacked_winner_minibars,
        "editorial_cover_plate": render_editorial_cover_plate,
        "sankey_flow": render_sankey_flow,
        "thin_ring_donut": render_thin_ring_donut,
        "regional_corridor_map": render_regional_corridor_map,
        "tonal_chevron_flow": render_tonal_chevron_flow,
        "editorial_parallel": render_editorial_logic_fallback,
        "editorial_hub": render_editorial_logic_fallback,
        "editorial_process": render_editorial_logic_fallback,
        "editorial_cycle": render_editorial_logic_fallback,
        "editorial_pyramid": render_editorial_logic_fallback,
    }
    kind = chart_spec.get("type", "event_study")
    if kind not in dispatch:
        raise ValueError(f"Unsupported chart type {kind!r}. Choose from: {sorted(dispatch.keys())}")
    return dispatch[kind](chart_spec, vs, width_in, height_in, out_path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render editorial academic / think-cell / PM chart from JSON spec.")
    parser.add_argument("spec_json", type=Path, help="Path to chart JSON specification")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output PNG path")
    parser.add_argument("--palette", default="oxford_editorial", help="Palette preset ID")
    parser.add_argument("--fonts", default="editorial_serif_sans", help="Font pairing ID")
    parser.add_argument("--width", type=float, default=7.8, help="Figure width in inches")
    parser.add_argument("--height", type=float, default=4.8, help="Figure height in inches")
    args = parser.parse_args()

    spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
    vs = get_visual_system(args.palette, args.fonts)
    render_chart_from_spec(spec, vs, args.width, args.height, args.output)
    print(f"[OK] Rendered chart ({spec.get('type', 'event_study')}) -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

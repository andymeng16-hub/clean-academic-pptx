#!/usr/bin/env python3
"""
Strict OOXML, Geometry, Visual System & Rhythm Auditor (audit_pptx_design.py)

Audits any .pptx presentation against Rules 01-06 of clean-academic-pptx:
- R01: Zero left-accent cards, zero rounded rectangles, zero repeated card grids,
       zero floating drop shadows, zero filled boxes around text.
- R02: Zero gradients, zero glow/softEdge/reflection, zero glassmorphism alpha,
       zero decorative geometry, zero capsule tags, zero emoji/icon slop.
- R03: 12x8 grid rail alignment, zero bounding-box collisions, conscious
       negative-space floor, high-tension title/body typographic contrast.
- R04: Strict color restraint (locked 1 Primary + 1 Accent + Neutrals, or <=2
       chromatic hue families on unannotated external decks) and <= 2 font families.
- R05: Zero consecutive duplicate layout archetypes, minimum deck layout diversity,
       and detection of the banned "Title + 3 Equal Columns + Bottom Summary" cliche.
- R06: Integrated Academic Humanizer & Binary Text-Form audit (via --spec or direct
       PPTX text extraction).
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import re
import statistics
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn

from audit_slide_text import OMITTED_LEADING_ZERO_RE, audit_deck_spec, scan_humanizer_tells
from design_tokens import PALETTES, get_visual_system, is_valid_palette_or_family, resolve_palette_name, resolve_visual_system_for_spec
from grid_engine import EMU_PER_INCH, EditorialGrid, Rect


ROUNDED_PRESETS = {
    "roundRect",
    "round1Rect",
    "round2SameRect",
    "round2DiagRect",
    "snip1Rect",
    "snip2SameRect",
    "snip2DiagRect",
    "snipRoundRect",
    "plaque",
    "flowChartAlternateProcess",
}

DECORATIVE_PRESETS = {
    "ellipse",
    "oval",
    "triangle",
    "rtTriangle",
    "diamond",
    "pentagon",
    "hexagon",
    "heptagon",
    "octagon",
    "star4",
    "star5",
    "star6",
    "star8",
    "chevron",
    "homePlate",
    "cloud",
    "donut",
    "arc",
    "pie",
    "wave",
    "doubleWave",
    "heart",
    "lightningBolt",
    "sun",
    "moon",
    "ribbon",
    "ribbon2",
    "callout1",
    "callout2",
    "callout3",
    "wedgeRectCallout",
    "wedgeRoundRectCallout",
    "wedgeEllipseCallout",
}

META_TAG_RE = re.compile(r"\[AEPPT-META\s+([^\]]+)\]")


@dataclass
class AuditIssue:
    severity: str  # "ERROR" or "WARN"
    code: str
    slide: int
    message: str


@dataclass
class PptxAuditReport:
    pptx_path: str
    issues: List[AuditIssue] = field(default_factory=list)
    metrics: Dict[str, Any] = field(default_factory=dict)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "ERROR")

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARN")

    @property
    def passed(self) -> bool:
        return self.error_count == 0


def _emu_to_in(emu: int | None) -> float:
    return float(emu or 0) / EMU_PER_INCH


def _is_chromatic(hex6: str) -> Tuple[bool, float]:
    """Return (is_chromatic, hue_deg) distinguishing neutral greys/paper from chromatic hues."""
    r = int(hex6[0:2], 16) / 255.0
    g = int(hex6[2:4], 16) / 255.0
    b = int(hex6[4:6], 16) / 255.0
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    # Warm papers/greys have low saturation (< 0.16) or very low lightness (< 0.12)
    is_chr = s >= 0.16 and v >= 0.14
    return is_chr, h * 360.0


def _cluster_hue_count(hex_codes: Set[str], hue_tol_deg: float = 28.0) -> int:
    """Count distinct chromatic hue families among raw hex codes (used on external PPTX without palette metadata)."""
    hues: List[float] = []
    for hx in sorted(hex_codes):
        is_chr, h = _is_chromatic(hx)
        if not is_chr:
            continue
        if not any(min(abs(h - prev), 360.0 - abs(h - prev)) <= hue_tol_deg for prev in hues):
            hues.append(h)
    return len(hues)


def _parse_meta_from_notes(slide) -> Dict[str, str]:
    meta: Dict[str, str] = {}
    try:
        txt = slide.notes_slide.notes_text_frame.text or ""
    except Exception:
        return meta
    m = META_TAG_RE.search(txt)
    if not m:
        return meta
    for pair in m.group(1).split():
        if "=" in pair:
            k, v = pair.split("=", 1)
            meta[k.strip()] = v.strip()
    return meta


def _shape_has_solid_fill(sp_elem) -> Tuple[bool, Optional[str], Optional[int]]:
    """Inspect p:spPr solidFill and optional alpha (0..100000)."""
    sp_pr = sp_elem.find(qn("p:spPr"))
    if sp_pr is None:
        return False, None, None
    sf = sp_pr.find(qn("a:solidFill"))
    if sf is None:
        return False, None, None
    srgb = sf.find(qn("a:srgbClr"))
    hex_val = srgb.get("val").upper() if srgb is not None and srgb.get("val") else None
    alpha_val = None
    if srgb is not None:
        a = srgb.find(qn("a:alpha"))
        if a is not None and a.get("val"):
            try:
                alpha_val = int(a.get("val"))
            except ValueError:
                alpha_val = None
    return True, hex_val, alpha_val


def _estimate_textframe_height_in(tf, box_w_in: float) -> float:
    """
    Conservative mathematical line-wrap & height estimator (in inches) for textboxes.
    Enables blind / non-vision WorkBuddy models to catch clipped text deterministically.
    """
    mt_in = _emu_to_in(getattr(tf, "margin_top", 0))
    mb_in = _emu_to_in(getattr(tf, "margin_bottom", 0))
    ml_in = _emu_to_in(getattr(tf, "margin_left", 0))
    mr_in = _emu_to_in(getattr(tf, "margin_right", 0))
    total_pt = 0.0
    last_after_pt = 0.0
    any_para = False

    for p in tf.paragraphs:
        txt = p.text or ""
        if not txt.strip():
            continue
        any_para = True
        ppr = p._p.find(qn("a:pPr"))
        mar_l_in = _emu_to_in(int(ppr.get("marL"))) if (ppr is not None and ppr.get("marL")) else 0.0
        avail_w_pt = max(36.0, (box_w_in - ml_in - mr_in - mar_l_in) * 72.0)

        max_pt = max((r.font.size.pt for r in p.runs if r.font.size is not None), default=12.0)
        ls = float(p.line_spacing) if isinstance(p.line_spacing, (int, float)) else 1.18
        after_pt = p.space_after.pt if p.space_after is not None else 0.0

        n_lines = 0
        for seg in txt.split("\n"):
            if not seg.strip():
                n_lines += 1
                continue
            # Conservative proportional width calibrated to wider open-source fonts (DejaVu / Source Sans / Inter)
            latin_em = 0.50 if max_pt >= 18.0 else 0.55
            seg_w_pt = sum((1.02 if "\u4e00" <= ch <= "\u9fff" else latin_em) * max_pt for ch in seg)
            n_lines += max(1, int(math.ceil(seg_w_pt / avail_w_pt)))

        total_pt += n_lines * max_pt * ls + after_pt
        last_after_pt = after_pt

    if not any_para:
        return 0.0
    return mt_in + mb_in + max(0.0, total_pt - last_after_pt) / 72.0


def _detect_orphan_line(txt: str, box_w_in: float, mar_l_in: float, font_pt: float) -> Optional[str]:
    """
    Simulate greedy proportional word-wrap to detect typographic orphan/widow final lines
    (a lone short word like 'crowd.' or 1-2 CJK chars stranded alone on the last line).
    Returns the stranded tail string if detected, else None.
    """
    avail_pt = max(36.0, (box_w_in - mar_l_in) * 72.0)
    clean = " ".join(txt.split())
    if not clean or box_w_in < 2.2:
        return None
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in clean)

    def _str_w(s: str) -> float:
        return sum((1.00 if "\u4e00" <= ch <= "\u9fff" else 0.50) * font_pt for ch in s)

    if _str_w(clean) <= avail_pt:
        return None  # Fits on 1 line

    if not has_cjk:
        words = clean.split(" ")
        lines: List[List[str]] = [[]]
        cur_w = 0.0
        sp_w = 0.28 * font_pt
        for w in words:
            ww = _str_w(w)
            if lines[-1] and (cur_w + sp_w + ww) > avail_pt:
                lines.append([w])
                cur_w = ww
            else:
                cur_w = (cur_w + sp_w + ww) if lines[-1] else ww
                lines[-1].append(w)
        if len(lines) >= 2 and len(lines[-1]) == 1:
            orphan = lines[-1][0]
            if len(orphan) <= 10 and _str_w(orphan) < avail_pt * 0.22:
                return orphan
    else:
        # CJK character-wise greedy wrap
        lines_s: List[str] = [""]
        cur_w = 0.0
        for ch in clean:
            cw = (1.00 if "\u4e00" <= ch <= "\u9fff" else 0.50) * font_pt
            if lines_s[-1] and (cur_w + cw) > avail_pt:
                lines_s.append(ch)
                cur_w = cw
            else:
                lines_s[-1] += ch
                cur_w += cw
        if len(lines_s) >= 2:
            raw_tail = lines_s[-1].strip()
            tail = raw_tail.strip("。，、；：！？.,;:!?)）]】 ")
            # Catch both lone trailing punctuation (e.g. '。') and 1-2 stranded CJK characters
            if raw_tail and len(tail) <= 2 and _str_w(raw_tail) < avail_pt * 0.18:
                return raw_tail
    return None


def _shape_preset(sp_elem) -> Optional[str]:
    sp_pr = sp_elem.find(qn("p:spPr"))
    if sp_pr is None:
        return None
    pg = sp_pr.find(qn("a:prstGeom"))
    return pg.get("prst") if pg is not None else None


def audit_pptx(
    pptx_path: Path,
    spec: Optional[Dict[str, Any]] = None,
    palette_name: Optional[str] = None,
    mode: str = "paper_seminar",
) -> PptxAuditReport:
    report = PptxAuditReport(pptx_path=str(pptx_path))
    grid = EditorialGrid()
    prs = Presentation(str(pptx_path))

    # Determine locked visual system if declared
    detected_palette = palette_name or (spec.get("palette") if spec else None)
    detected_mode = (spec.get("mode") if spec else None) or mode
    all_fonts: Set[str] = set()
    latin_fonts: Set[str] = set()
    ea_fonts: Set[str] = set()
    all_colors: Set[str] = set()
    slide_layouts: List[str] = []
    neg_spaces: List[float] = []

    # Pre-scan speaker notes for palette/mode metadata
    for slide in prs.slides:
        meta = _parse_meta_from_notes(slide)
        if not detected_palette and is_valid_palette_or_family(str(meta.get("palette") or "")):
            detected_palette = resolve_palette_name(str(meta["palette"]))
        if meta.get("mode"):
            detected_mode = meta["mode"]

    allowed_hex: Optional[Set[str]] = None
    if detected_palette and is_valid_palette_or_family(str(detected_palette)):
        detected_palette = resolve_palette_name(str(detected_palette))
        vs = (
            resolve_visual_system_for_spec(spec, default_palette=detected_palette)
            if spec
            else get_visual_system(palette_name=detected_palette)
        )
        allowed_hex = vs.palette.allowed_hex_codes()

    # Raw XML slide-level checks via zipfile
    with zipfile.ZipFile(pptx_path, "r") as zf:
        slide_xml_names = sorted(
            [n for n in zf.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)],
            key=lambda s: int(re.search(r"slide(\d+)\.xml$", s).group(1)),
        )
        slide_xml_roots = [etree.fromstring(zf.read(n)) for n in slide_xml_names]

    for s_idx, (slide, root) in enumerate(zip(prs.slides, slide_xml_roots), start=1):
        meta = _parse_meta_from_notes(slide)
        layout_name = meta.get("layout", "unknown")
        slide_layouts.append(layout_name)

        # --- Raw XML Scans for R01, R02, R04 ---
        # Gradients (R02)
        if root.xpath(".//a:gradFill", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
            report.issues.append(
                AuditIssue("ERROR", "R02-GRADIENT", s_idx, "Gradient fill (a:gradFill) detected; flat solid paper/ink required.")
            )

        # Shadows on slide shapes & inherited theme effectRef shadows on any shape/connector (R01)
        for shdw_tag in ("outerShdw", "innerShdw", "prstShdw"):
            if root.xpath(f".//a:{shdw_tag}", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
                report.issues.append(
                    AuditIssue("ERROR", "R01-SHADOW", s_idx, f"Floating drop shadow (a:{shdw_tag}) detected; zero shadows permitted on any graphic.")
                )
        for styled_el in root.xpath(".//p:sp | .//p:cxnSp | .//p:pic", namespaces={"p": "http://schemas.openxmlformats.org/presentationml/2006/main"}):
            eff_refs = styled_el.xpath("./p:style/a:effectRef/@idx", namespaces={"p": "http://schemas.openxmlformats.org/presentationml/2006/main", "a": "http://schemas.openxmlformats.org/drawingml/2006/main"})
            has_empty_eff = bool(styled_el.xpath("./p:spPr/a:effectLst[not(*)]", namespaces={"p": "http://schemas.openxmlformats.org/presentationml/2006/main", "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}))
            if eff_refs and str(eff_refs[0]) not in ("0", "") and not has_empty_eff:
                report.issues.append(
                    AuditIssue("ERROR", "R01-THEME-SHADOW", s_idx, f"Shape/connector inherits non-zero theme shadow effectRef idx='{eff_refs[0]}'; zero shadows permitted on any graphic.")
                )
                break

        # Glow / SoftEdge / Reflection / Blur (R02)
        for eff_tag in ("glow", "softEdge", "reflection", "blur"):
            if root.xpath(f".//a:{eff_tag}", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
                report.issues.append(
                    AuditIssue("ERROR", "R02-GLOW-EFFECT", s_idx, f"AI-slop visual effect (a:{eff_tag}) detected.")
                )

        # Colors & Fonts collection (R04)
        for clr in root.xpath(".//a:srgbClr/@val", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
            hx = str(clr).upper()
            all_colors.add(hx)
            if allowed_hex is not None and hx not in allowed_hex:
                report.issues.append(
                    AuditIssue(
                        "ERROR",
                        "R04-COLOR-DRIFT",
                        s_idx,
                        f"Unauthorized color #{hx} outside locked palette '{detected_palette}'.",
                    )
                )

        for tf_el in root.xpath(".//a:latin/@typeface", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
            fname = str(tf_el).strip()
            if fname and not fname.startswith("+"):
                latin_fonts.add(fname)
                all_fonts.add(fname)
        for tf_el in root.xpath(".//a:ea/@typeface", namespaces={"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}):
            fname = str(tf_el).strip()
            if fname and not fname.startswith("+"):
                ea_fonts.add(fname)
                all_fonts.add(fname)

        # --- Shape-Level Geometry & Semantic Inspection ---
        content_rects: List[Rect] = []
        filled_non_hairline_rects: List[Rect] = []
        structural_outline_rects: List[Rect] = []
        narrow_accent_stripes: List[Rect] = []
        small_icon_pics = 0
        line_count = 0
        big_kpi_boxes = 0
        font_sizes_on_slide: List[float] = []
        body_sizes_on_slide: List[float] = []

        for sh_idx, shape in enumerate(slide.shapes, start=1):
            left = _emu_to_in(shape.left)
            top = _emu_to_in(shape.top)
            width = _emu_to_in(shape.width)
            height = _emu_to_in(shape.height)
            rect = Rect(left, top, width, height, label=f"s{s_idx}_sh{sh_idx}")

            # Connectors (structural hairlines) are counted for R02-LINE-CLUTTER, R01-HEADER-CHROME, and R02-TITLE-UNDERLINE
            if shape.shape_type == MSO_SHAPE_TYPE.LINE:
                line_count += 1
                is_horiz = height <= 0.05 and width >= 0.40
                if is_horiz and top < 0.45:
                    report.issues.append(
                        AuditIssue("ERROR", "R01-HEADER-CHROME", s_idx, f"Top header horizontal rule detected at y={top:.2f} in; remove all header rules and chrome.")
                    )
                elif is_horiz and 0.45 <= top <= 1.48 and layout_name not in ("gantt_roadmap", "wbs_hierarchy", "timeline_process"):
                    report.issues.append(
                        AuditIssue("ERROR", "R02-TITLE-UNDERLINE", s_idx, f"Horizontal rule directly beneath title detected at y={top:.2f} in; zero title underlines permitted.")
                    )
                continue

            # Pictures (exclude full-bleed archival paper texture backdrops from foreground overlap/coverage math)
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                is_full_backdrop = (
                    width >= grid.spec.slide_width * 0.96
                    and height >= grid.spec.slide_height * 0.96
                )
                if not is_full_backdrop:
                    content_rects.append(rect)
                    if width < 0.75 and height < 0.75:
                        small_icon_pics += 1

                    # UCSD / WCAG Digital Accessibility: every content figure must carry meaningful OOXML alt text (`descr`), not empty or raw filename
                    cnv_nodes = shape._element.xpath(".//p:nvPicPr/p:cNvPr")
                    is_marked_dec = bool(shape._element.xpath(".//*[local-name()='decorative' and @val='1']"))
                    alt_desc = (cnv_nodes[0].get("descr") or "").strip() if cnv_nodes else ""
                    is_raw_filename = bool(
                        re.match(
                            r"^(?:[^\s]+\.(?:png|jpe?g|gif|bmp|webp|svg|tiff?)|(?:image|picture)\s*\d+)$",
                            alt_desc,
                            re.IGNORECASE,
                        )
                    )
                    if (not alt_desc or is_raw_filename) and not is_marked_dec:
                        report.issues.append(
                            AuditIssue(
                                "WARN",
                                "R04-ALT-TEXT",
                                s_idx,
                                f"Content figure at ({left:.2f}, {top:.2f}) in is missing descriptive OOXML alt text (`descr`={alt_desc!r}) for digital accessibility (UCSD/WCAG). Add `alt_text` or rebuild via build_academic_deck.py.",
                            )
                        )

                    # UCSD High-Resolution Rule: never upscale raster images noticeably beyond native resolution (< 110 DPI)
                    try:
                        px_w, px_h = shape.image.size
                        eff_dpi = min(px_w / max(0.05, width), px_h / max(0.05, height))
                        if eff_dpi < 110.0:
                            report.issues.append(
                                AuditIssue(
                                    "WARN",
                                    "R03-IMAGE-UPSCALE",
                                    s_idx,
                                    f"Raster image is upscaled / low resolution ({px_w}x{px_h} px over {width:.2f}x{height:.2f} in -> {eff_dpi:.0f} DPI < 110 DPI; UCSD never-upscale rule). Provide higher-resolution source or faithfully redraw via chart_spec.",
                                )
                            )
                    except Exception:
                        pass

                    # 2D X+Y grid check on primary figure blocks (exclude right-bleed cover photo panel)
                    is_bleed_panel = (top <= 0.02 and height >= grid.spec.slide_height * 0.96)
                    if not is_bleed_panel and layout_name not in ("equation_derivation",):
                        x_ok, y_ok, x_err, y_err = grid.is_2d_grid_aligned(rect, tol_in=0.10)
                        if not x_ok:
                            report.issues.append(AuditIssue("WARN", "R03-GRID-X-OFF", s_idx, f"Figure left edge ({left:.2f} in) is {x_err:.2f} in off C1-C12 rails."))
                        if not y_ok:
                            report.issues.append(AuditIssue("WARN", "R03-GRID-Y-OFF", s_idx, f"Figure top edge ({top:.2f} in) is {y_err:.2f} in off R1-R8 row rails."))
                continue

            # Tables (Booktabs check + leading-zero check)
            if shape.has_table:
                content_rects.append(rect)
                vert_borders = shape._element.xpath(
                    ".//a:tcPr/a:lnL/a:solidFill | .//a:tcPr/a:lnR/a:solidFill"
                )
                if vert_borders:
                    report.issues.append(
                        AuditIssue("WARN", "R03-TABLE-VBORDER", s_idx, "Table uses vertical borders; academic booktabs three-line tables require zero vertical rules.")
                    )
                if spec is None:
                    for tr in shape.table.rows:
                        for tc in tr.cells:
                            ct = tc.text.strip()
                            m_lz = OMITTED_LEADING_ZERO_RE.search(ct)
                            if m_lz:
                                report.issues.append(
                                    AuditIssue("ERROR", "R06-LEADING-ZERO", s_idx, f"Table cell omits leading zero ('{m_lz.group(0)}' in '{ct}'); write '0{m_lz.group(0)}'.")
                                )
                continue

            # AutoShapes & TextBoxes
            prst = _shape_preset(shape._element)
            sh_name = (getattr(shape, "name", "") or "").strip()
            has_fill, fill_hex, fill_alpha = _shape_has_solid_fill(shape._element)
            txt = shape.text_frame.text.strip() if shape.has_text_frame else ""

            # R01: Rounded rectangles (ALWAYS banned — even on structural frames!)
            if prst in ROUNDED_PRESETS:
                report.issues.append(
                    AuditIssue("ERROR", "R01-ROUNDED", s_idx, f"Rounded/snipped rectangle container (prst='{prst}') is strictly banned.")
                )

            # R02: Decorative geometries (allow tiny <= 0.18 in quantitative diamond milestone markers strictly on gantt_roadmap)
            is_gantt_milestone = (layout_name == "gantt_roadmap" and prst == "diamond" and not txt and width <= 0.18 and height <= 0.18)
            if prst in DECORATIVE_PRESETS and not is_gantt_milestone:
                report.issues.append(
                    AuditIssue("ERROR", "R02-DECORATIVE-GEOM", s_idx, f"Decorative geometric shape (prst='{prst}') is banned.")
                )

            # R02: Glassmorphism semi-transparent overlay
            if has_fill and fill_alpha is not None and fill_alpha < 95000:
                report.issues.append(
                    AuditIssue("ERROR", "R02-GLASSMORPHISM", s_idx, f"Semi-transparent glassmorphism fill (alpha={fill_alpha/1000:.0f}%) detected.")
                )

            # Sanctioned sharp 90-degree flat architectural frames (pure outlined or flat solid header/conclusion bar;
            # STILL strictly subject to R01-ROUNDED, R01-SHADOW, R02-GRADIENT, R04-COLOR-DRIFT, and R03-TEXT-OVERFLOW!)
            is_structural_outline = (prst == "rect" and sh_name.startswith("STRUCTURAL_OUTLINE_BOX") and not txt)
            is_structural_solid_bar = (
                prst == "rect"
                and sh_name.startswith("STRUCTURAL_SOLID_BAR")
                and height <= 0.72
                and (fill_alpha is None or fill_alpha >= 95000)
            )
            if is_structural_outline:
                structural_outline_rects.append(rect)

            # R01 / R02: Filled rectangles (cards, left-accent bars, capsule badges)
            is_hairline_rect = min(width, height) <= 0.03
            is_gantt_data_bar = (layout_name == "gantt_roadmap" and not txt and 0.08 <= height <= 0.28 and width >= 0.06)
            if has_fill and not is_hairline_rect and not is_gantt_data_bar and not is_gantt_milestone and not is_structural_outline and not is_structural_solid_bar:
                # Ignore full-slide background rectangle if someone drew one instead of slide.background
                is_full_bg = width >= grid.spec.slide_width * 0.95 and height >= grid.spec.slide_height * 0.95
                if not is_full_bg:
                    # Capsule / pill badge
                    if txt and height <= 0.48 and width <= 2.6:
                        report.issues.append(
                            AuditIssue("ERROR", "R02-CAPSULE-TAG", s_idx, f"Filled capsule/tag badge detected around '{txt[:35]}'.")
                        )
                    # Text box with solid background card fill
                    elif txt:
                        report.issues.append(
                            AuditIssue("ERROR", "R01-TEXT-BOX-CARD", s_idx, f"Filled rectangle card wrapping text '{txt[:40]}'; use open typography + hairlines or sharp flat structural frames instead.")
                        )
                    # Narrow vertical accent stripe (left-accent-bar card signature)
                    elif 0.03 < width <= 0.16 and height >= 0.55:
                        narrow_accent_stripes.append(rect)
                        report.issues.append(
                            AuditIssue("ERROR", "R01-ACCENT-CARD", s_idx, f"Left-accent vertical stripe ({width:.2f}x{height:.2f} in) detected; side-accent cards are banned.")
                        )
                    elif shape.name == "DARK_SIDEBAR_MONOLITH" and left <= 0.05 and height >= 7.0:
                        pass  # Full-bleed dark-sidebar split canvas (not a floating card)
                    else:
                        filled_non_hairline_rects.append(rect)

            # Collect text geometry & typography metrics
            if shape.has_text_frame and txt:
                # Flag any top header text chrome above R1 content_top (0.50 in) — keep ONLY bottom source + page number!
                if top < 0.44 and layout_name != "cover_editorial":
                    report.issues.append(
                        AuditIssue("ERROR", "R01-HEADER-CHROME", s_idx, f"Top header text '{txt[:30]}' at y={top:.2f} in; strip all headers/footers except bottom source and page number.")
                    )
                # Exclude bottom footer chrome (source + page number) from content negative-space overlap math
                is_chrome = (top < grid.spec.header_rule_y) or (top >= grid.spec.footer_top - 0.06)
                if not is_chrome:
                    content_rects.append(rect)
                    # True 2D Grid Check (Horizontal X columns AND Vertical Y rows) across ALL archetypes
                    # Exempt ONLY tiny quantitative bar-end micro-labels inside Gantt timelines (height <= 0.44 in)
                    is_gantt_micro = (layout_name == "gantt_roadmap" and height <= 0.44)
                    # Allow body text nested cleanly beneath a flush 0.36-0.55 in STRUCTURAL_SOLID_BAR inside a STRUCTURAL_OUTLINE_BOX
                    is_framed_inner_body = any(
                        fr.left - 0.05 <= left and right_edge <= fr.right + 0.05 and fr.top + 0.30 <= top <= fr.bottom
                        for fr in structural_outline_rects
                        for right_edge in (left + width,)
                    )
                    if not is_gantt_micro:
                        x_ok, y_ok, x_err, y_err = grid.is_2d_grid_aligned(rect, tol_in=0.10)
                        if not x_ok:
                            report.issues.append(
                                AuditIssue(
                                    "WARN",
                                    "R03-GRID-X-OFF",
                                    s_idx,
                                    f"Block '{txt[:30]}' left ({left:.2f} in) is {x_err:.2f} in off C1-C12 column rails.",
                                )
                            )
                        if not y_ok and not is_framed_inner_body:
                            report.issues.append(
                                AuditIssue(
                                    "WARN",
                                    "R03-GRID-Y-OFF",
                                    s_idx,
                                    f"Block '{txt[:30]}' top ({top:.2f} in) is {y_err:.2f} in off R1-R8 row rails.",
                                )
                            )

                # Detect AI dashboard stacked oversized KPI stat callouts (>= 26pt pure/short numeric token)
                if not is_chrome and layout_name not in ("section_monolith", "horizontal_ledger"):
                    first_p = shape.text_frame.paragraphs[0]
                    first_txt = first_p.text.strip()
                    first_sz = max((r.font.size.pt for r in first_p.runs if r.font.size is not None), default=0.0)
                    if first_sz >= 26.0 and len(first_txt) <= 14 and re.search(r"\d", first_txt):
                        big_kpi_boxes += 1

                # Mathematical Text-Overflow Check (protects non-vision / WorkBuddy models & wider OFL fonts from clipped text!)
                if not is_chrome and height >= 0.40 and layout_name not in ("gantt_roadmap",):
                    est_h = _estimate_textframe_height_in(shape.text_frame, width)
                    if est_h > height * 1.07 and (est_h - height) > 0.11:
                        trim_pct = min(60, max(10, int(round((1.0 - height / est_h) * 100))))
                        report.issues.append(
                            AuditIssue(
                                "ERROR",
                                "R03-TEXT-OVERFLOW",
                                s_idx,
                                f"Text block '{txt[:34]}' overflows its grid cell (est. {est_h:.2f} in > {height:.2f} in box); trim ~{trim_pct}% of copy or split across slides.",
                            )
                        )

                # Font sizes & inline AI-tell check (when auditing without --spec)
                for p in shape.text_frame.paragraphs:
                    ptxt = p.text.strip()
                    if not ptxt:
                        continue
                    for r in p.runs:
                        if r.font.size is not None:
                            sz = r.font.size.pt
                            font_sizes_on_slide.append(sz)
                            if not is_chrome and sz <= 18.5:
                                body_sizes_on_slide.append(sz)
                    p_max_pt = max((r.font.size.pt for r in p.runs if r.font.size is not None), default=12.0)
                    ppr_el = p._p.find(qn("a:pPr"))
                    has_bu = ppr_el is not None and ppr_el.find(qn("a:buChar")) is not None

                    # International back-row lecture-hall readability floor on main Beamer bullet prose
                    dense_layouts = {
                        "multi_panel_charts", "executive_matrix_summary", "strategy_evidence_split",
                        "swimlane_strategy_matrix", "small_multiples_grid", "gantt_roadmap",
                        "wbs_hierarchy", "cpm_network", "raci_matrix", "stage_gate", "kpi_architecture_split",
                        "research_report_synthesis", "team_platform_grid",
                        "regression_visual_split", "table_chart_diagnosis", "curve_minibar_dashboard",
                    }
                    err_floor = 10.5 if layout_name in dense_layouts else 12.5
                    if not is_chrome and has_bu and p_max_pt < err_floor:
                        report.issues.append(
                            AuditIssue(
                                "ERROR",
                                "R03-MIN-FONT",
                                s_idx,
                                f"Main bullet font size ({p_max_pt:.1f} pt < {err_floor:.1f} pt) fails international back-row projection readability floor.",
                            )
                        )

                    # Typographic widow/orphan word detection on body prose (e.g. lone 'crowd.' on line 3)
                    is_note_p = ptxt.startswith(("Note.", "Notes.", "注：", "注:", "数据来源：", "Source:", "图 ", "表 "))
                    if not is_chrome and not is_note_p and 12.0 <= p_max_pt <= 17.5 and layout_name not in ("cover_editorial", "section_monolith"):
                        mar_l_in = _emu_to_in(int(ppr_el.get("marL"))) if (ppr_el is not None and ppr_el.get("marL")) else 0.0
                        orphan_tok = _detect_orphan_line(ptxt, width, mar_l_in, p_max_pt)
                        if orphan_tok:
                            report.issues.append(
                                AuditIssue(
                                    "WARN",
                                    "R03-ORPHAN-LINE",
                                    s_idx,
                                    f"Typographic orphan word '{orphan_tok}' stranded alone on final line of '{ptxt[:44]}'; trim 1 filler word (e.g. an unnecessary 'the') to pull cleanly onto N-1 balanced lines.",
                                )
                            )

                    if spec is None and not is_chrome:
                        # Strip structural bold Beamer lead_in run (e.g., "Pre-Trend Diagnostic: ") so body prose is audited cleanly
                        audit_body = ptxt
                        if len(p.runs) >= 2 and p.runs[0].font.bold and p.runs[0].text.strip().endswith((":", "：")):
                            lead_txt = p.runs[0].text
                            audit_body = ptxt[len(lead_txt):].strip() if ptxt.startswith(lead_txt) else ptxt
                        is_note_line = ptxt.startswith(("Note.", "Notes.", "注：", "注:", "数据来源：", "Source:", "图 ", "表 "))
                        is_display_title = p_max_pt >= 17.5 and not has_bu
                        cjk_chars = sum(1 for ch in audit_body if "\u4e00" <= ch <= "\u9fff")
                        # Never classify neutral section-signpost display titles ("Introduction: ...", "引言：...") as bullet prose
                        is_bullet_line = (not is_note_line) and (not is_display_title) and (has_bu or len(audit_body.split()) >= 10 or cjk_chars >= 18)
                        for f in scan_humanizer_tells(audit_body, f"slide[{s_idx}]", mode=detected_mode, is_bullet=is_bullet_line):
                            report.issues.append(AuditIssue(f.severity, f.code, s_idx, f"{f.message} ('{f.excerpt[:60]}')"))

        # R01: Repeated card clusters (2+ filled rectangles of similar dimensions)
        if len(filled_non_hairline_rects) >= 2:
            for i in range(len(filled_non_hairline_rects)):
                for j in range(i + 1, len(filled_non_hairline_rects)):
                    a, b = filled_non_hairline_rects[i], filled_non_hairline_rects[j]
                    if abs(a.width - b.width) <= 0.35 and abs(a.height - b.height) <= 0.35:
                        report.issues.append(
                            AuditIssue(
                                "ERROR",
                                "R01-REPEATED-CARDS",
                                s_idx,
                                f"Repeated rectangular card containers detected ({a.width:.2f}x{a.height:.2f} in).",
                            )
                        )
                        break
                else:
                    continue
                break

        # R01: Filled rectangle spatially enclosing a textbox (two-layer card hack)
        for card_r in filled_non_hairline_rects:
            for c_r in content_rects:
                if card_r.intersection_area(c_r, tolerance=0.02) >= 0.4 * c_r.area and c_r.area > 0.1:
                    report.issues.append(
                        AuditIssue(
                            "ERROR",
                            "R01-ENCLOSED-CARD",
                            s_idx,
                            f"Filled container ({card_r.width:.2f}x{card_r.height:.2f} in) encloses text/content; open layout required.",
                        )
                    )
                    break

        # R02: Small linear icon proliferation
        if small_icon_pics > 2:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R02-ICON-SLOP",
                    s_idx,
                    f"{small_icon_pics} small icon graphics detected on one slide; avoid decorative icon clutter.",
                )
            )

        # R02: Stacked AI KPI dashboard stat-dumping (>= 3 oversized numeric callout blocks on one slide)
        if big_kpi_boxes >= 3:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R02-AI-KPI-STACK",
                    s_idx,
                    f"{big_kpi_boxes} oversized numeric KPI callouts stacked on one slide; replace AI dashboard stat dumps with <= 1 focal anchor or Beamer sentences / Booktabs tables.",
                )
            )

        # R02: Excessive structural hairlines recreating wireframe cages on non-diagram slides
        diagram_layouts = {"gantt_roadmap", "wbs_hierarchy", "cpm_network", "timeline_process", "matrix_framework"}
        if layout_name not in diagram_layouts and line_count > 6:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R02-LINE-CLUTTER",
                    s_idx,
                    f"{line_count} divider hairlines on '{layout_name}' slide (> 6 max); remove cage lines and separate modules with whitespace and 2D grid alignment.",
                )
            )

        # R05: Detect banned "3 Equal Columns + Bottom Summary" structural pattern
        equal_mid_cols = [
            r for r in (filled_non_hairline_rects + content_rects)
            if 2.6 <= r.width <= 4.1 and r.height >= 2.2 and 1.3 <= r.top <= 3.2
        ]
        if len(equal_mid_cols) >= 3:
            widths = [r.width for r in equal_mid_cols[:3]]
            if max(widths) - min(widths) <= 0.25:
                has_bottom_bar = any(
                    r.width >= 9.5 and r.height <= 1.2 and r.top >= 5.5
                    for r in (filled_non_hairline_rects + content_rects)
                )
                if has_bottom_bar and layout_name not in ("booktabs_table_spread", "timeline_process", "team_platform_grid", "research_report_synthesis", "curve_minibar_dashboard", "table_chart_diagnosis"):
                    report.issues.append(
                        AuditIssue(
                            "ERROR",
                            "R05-CLICHE-3COL-BANNER",
                            s_idx,
                            "Detected banned template structure: 3 equal columns + full-width bottom summary bar.",
                        )
                    )

        # R03: Overlaps among content shapes
        collisions = grid.find_overlaps(content_rects, min_overlap_sq_in=0.08)
        for a_lbl, b_lbl, ov_area in collisions:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R03-OVERLAP",
                    s_idx,
                    f"Bounding-box overlap ({ov_area:.2f} sq in) between {a_lbl} and {b_lbl}.",
                )
            )

        # R03: PwC-grade Split Envelope Top-Alignment Lock on figure/table-plus-rail slides
        if layout_name in ("empirical_figure_dominant", "booktabs_table_spread"):
            left_body = [r for r in content_rects if r.left <= 1.2 and r.top >= 1.30 and r.height >= 1.6]
            right_body = [r for r in content_rects if r.left >= 7.5 and r.top >= 1.30 and r.height >= 0.55]
            if left_body and right_body:
                top_l = min(r.top for r in left_body)
                top_r = min(r.top for r in right_body)
                if abs(top_l - top_r) > 0.14:
                    report.issues.append(
                        AuditIssue(
                            "WARN",
                            "R03-ENVELOPE-DRIFT",
                            s_idx,
                            f"Left exhibit top ({top_l:.2f} in) and right rail top ({top_r:.2f} in) drift by {abs(top_l - top_r):.2f} in; lock both modules to the same horizontal baseline.",
                        )
                    )

        # R03: Negative space ratio
        neg = grid.negative_space_ratio(content_rects, resolution=120)
        neg_spaces.append(neg)
        is_breather = layout_name in ("cover_editorial", "section_monolith")
        min_neg = 0.40 if is_breather else 0.22
        if neg < min_neg:
            report.issues.append(
                AuditIssue(
                    "ERROR" if neg < (min_neg - 0.05) else "WARN",
                    "R03-LOW-WHITESPACE",
                    s_idx,
                    f"Negative space ratio is {neg*100:.1f}% (minimum {min_neg*100:.0f}% required for editorial breathing room).",
                )
            )

        # R03: Typographic scale tension (title vs body >= 1.38x under 15-18pt international body sizing)
        if font_sizes_on_slide and body_sizes_on_slide and not is_breather:
            max_sz = max(font_sizes_on_slide)
            med_body = statistics.median(body_sizes_on_slide)
            if med_body > 0 and (max_sz / med_body) < 1.38:
                report.issues.append(
                    AuditIssue(
                        "WARN",
                        "R03-WEAK-CONTRAST",
                        s_idx,
                        f"Weak typographic scale contrast ({max_sz:.1f}pt vs {med_body:.1f}pt = {max_sz/med_body:.2f}x < 1.38x).",
                    )
                )

    # --- Deck-Wide Checks (R04 & R05 & R06) ---
    # R04: Font family cap (<= 2 per script: <= 2 Latin families AND <= 2 East-Asian families)
    if len(latin_fonts) > 2 or len(ea_fonts) > 2:
        report.issues.append(
            AuditIssue(
                "ERROR",
                "R04-FONT-LIMIT",
                0,
                f"Deck uses too many font families (latin={sorted(latin_fonts)}, ea={sorted(ea_fonts)}); Rule 04 caps font families at <= 2 per script.",
            )
        )

    # R04: Chromatic hue restraint on unannotated external decks
    if allowed_hex is None:
        hue_clusters = _cluster_hue_count(all_colors)
        if hue_clusters > 2:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R04-COLOR-BLOAT",
                    0,
                    f"Deck uses {hue_clusters} distinct chromatic hue families; Rule 04 permits at most 1 Primary + 1 Accent (+ neutrals).",
                )
            )

    # R05: Consecutive duplicate layouts & deck diversity
    known_layouts = [l for l in slide_layouts if l != "unknown"]
    if len(known_layouts) == len(slide_layouts) and len(slide_layouts) >= 2:
        for i in range(1, len(slide_layouts)):
            if slide_layouts[i] == slide_layouts[i - 1]:
                report.issues.append(
                    AuditIssue(
                        "ERROR",
                        "R05-CONSECUTIVE-DUP",
                        i + 1,
                        f"Consecutive slides {i} and {i+1} repeat identical layout archetype '{slide_layouts[i]}'.",
                    )
                )
        distinct_layouts = set(slide_layouts)
        if len(slide_layouts) >= 9 and len(distinct_layouts) < 6:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R05-LOW-DIVERSITY",
                    0,
                    f"{len(slide_layouts)}-slide deck uses only {len(distinct_layouts)} distinct layout archetypes (need >= 6).",
                )
            )
        elif len(slide_layouts) >= 6 and len(distinct_layouts) < 4:
            report.issues.append(
                AuditIssue(
                    "ERROR",
                    "R05-LOW-DIVERSITY",
                    0,
                    f"{len(slide_layouts)}-slide deck uses only {len(distinct_layouts)} distinct layout archetypes (need >= 4).",
                )
            )

    # R06: Full spec text audit if spec provided
    if spec is not None:
        text_report = audit_deck_spec(spec, mode_override=detected_mode)
        for tf in text_report.findings:
            m_slide = re.search(r"slide\[(\d+)", tf.location)
            s_num = int(m_slide.group(1)) if m_slide else 0
            report.issues.append(AuditIssue(tf.severity, tf.code, s_num, f"{tf.location}: {tf.message}"))

    report.metrics = {
        "slides": len(prs.slides),
        "palette": detected_palette or "external",
        "font_families": sorted(all_fonts),
        "distinct_colors": len(all_colors),
        "layouts": slide_layouts,
        "distinct_layouts": len(set(known_layouts)) if known_layouts else 0,
        "avg_negative_space_pct": round(100.0 * statistics.mean(neg_spaces), 1) if neg_spaces else 0.0,
        "min_negative_space_pct": round(100.0 * min(neg_spaces), 1) if neg_spaces else 0.0,
        "errors": report.error_count,
        "warnings": report.warn_count,
    }
    return report


def format_audit_report(report: PptxAuditReport, fmt: str = "text") -> str:
    if fmt == "json":
        return json.dumps(
            {
                "passed": report.passed,
                "pptx_path": report.pptx_path,
                "metrics": report.metrics,
                "issues": [i.__dict__ for i in report.issues],
            },
            indent=2,
            ensure_ascii=False,
        )

    status = "PASS" if report.passed else "FAIL"
    m = report.metrics
    lines = [
        f"[{status}] Academic Editorial PPTX Design Audit (Rules 01-06)",
        f"  File     : {report.pptx_path}",
        f"  Slides   : {m['slides']} | Distinct Layouts: {m['distinct_layouts']} | Palette: {m['palette']}",
        f"  Fonts    : {m['font_families']} ({len(m['font_families'])}/2 max)",
        f"  NegSpace : avg {m['avg_negative_space_pct']}% (min {m['min_negative_space_pct']}%)",
        f"  Verdict  : {report.error_count} error(s), {report.warn_count} warning(s)",
    ]
    for issue in report.issues:
        loc = f"Slide {issue.slide}" if issue.slide > 0 else "Deck"
        lines.append(f"  [{issue.severity}] {issue.code} ({loc}): {issue.message}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit .pptx against Academic Editorial Design Rules 01-06.")
    parser.add_argument("pptx_path", type=Path, help="Path to .pptx file")
    parser.add_argument("--spec", type=Path, default=None, help="Optional deck.json for full Rule 06 text audit")
    parser.add_argument("--palette", default=None, help="Optional expected palette preset ID")
    parser.add_argument("--mode", choices=["paper_seminar", "grant_proposal"], default="paper_seminar")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8")) if args.spec else None
    report = audit_pptx(args.pptx_path, spec=spec, palette_name=args.palette, mode=args.mode)
    print(format_audit_report(report, fmt=args.format))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

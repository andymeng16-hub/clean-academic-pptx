#!/usr/bin/env python3
"""
12x8 Grid-Positioned Academic Editorial PPTX Builder (build_academic_deck.py)

Generates open, card-free, anti-AI-slop academic presentations from a structured
deck.json specification using:
- 12-column x 8-row Editorial Grid + 8pt baseline (grid_engine.py)
- Strictly restrained 1 Primary + 1 Accent + Neutrals palette & <= 2 font families (design_tokens.py)
- 12 independent narrative layout archetypes (zero repeated card templates)
- Authentic LaTeX Beamer hanging-indent bullet lists
- True LaTeX booktabs three-line tables (zero vertical borders)
- Publication-grade 300-DPI Matplotlib empirical charts & LaTeX equations (chart_factory.py)
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from backdrop_factory import generate_archival_paper_backdrop, prepare_asymmetric_photo_panel
from chart_factory import render_chart_from_spec, render_equation_png
from design_tokens import (
    TYPE_SCALE,
    VisualSystem,
    blend_hex,
    finalize_pptx_mac_fonts,
    get_visual_system,
    hex_to_rgb,
    resolve_visual_system_for_spec,
)
from grid_engine import EditorialGrid, Rect, inches_to_emu
from redraw_illustration_lineart import redraw_illustration_as_lineart


def _rgb(hex_color: str) -> RGBColor:
    r, g, b = hex_to_rgb(hex_color)
    return RGBColor(r, g, b)


def _disable_shadow(shape) -> None:
    """
    Explicitly kill shadows in PowerPoint/Keynote by BOTH:
    1. Setting an explicit empty <a:effectLst/> inside <p:spPr> (preventing theme fallback)
    2. Zeroing <p:style><a:effectRef idx="0"/> (PowerPoint defaults connectors to effectRef idx=2!)
    """
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    el = shape._element
    sp_pr = el.find(qn("p:spPr"))
    if sp_pr is not None:
        eff = sp_pr.find(qn("a:effectLst"))
        if eff is not None:
            sp_pr.remove(eff)
        etree.SubElement(sp_pr, qn("a:effectLst"))
    style = el.find(qn("p:style"))
    if style is not None:
        eff_ref = style.find(qn("a:effectRef"))
        if eff_ref is not None:
            eff_ref.set("idx", "0")


def _set_run_tracking(run, hundredths_pt: int) -> None:
    """Set OOXML character spacing (e.g. +100 = +1.0pt editorial uppercase tracking)."""
    rpr = run._r.get_or_add_rPr()
    rpr.set("spc", str(hundredths_pt))


def _set_paragraph_indent(
    p,
    mar_l_in: float,
    indent_in: float,
    bullet_char: Optional[str] = None,
    bullet_color_hex: Optional[str] = None,
    bullet_font: Optional[str] = None,
    bullet_sz_pct: int = 95000,
) -> None:
    """
    Apply exact OOXML hanging indent with either <a:buNone/> or native OOXML
    <a:buChar/> in strict ECMA-376 child element order so Line 1 and all wrapped
    continuation lines share the exact same X-coordinate (pixel-perfect alignment).
    """
    ppr = p._p.get_or_add_pPr()
    ppr.set("marL", str(inches_to_emu(mar_l_in)))
    ppr.set("indent", str(inches_to_emu(indent_in)))
    for tag in (
        "a:buClrTx",
        "a:buClr",
        "a:buSzTx",
        "a:buSzPct",
        "a:buSzPts",
        "a:buFontTx",
        "a:buFont",
        "a:buNone",
        "a:buAutoNum",
        "a:buChar",
        "a:buBlip",
    ):
        existing = ppr.find(qn(tag))
        if existing is not None:
            ppr.remove(existing)

    if not bullet_char:
        etree.SubElement(ppr, qn("a:buNone"))
    else:
        if bullet_color_hex:
            bu_clr = etree.SubElement(ppr, qn("a:buClr"))
            srgb = etree.SubElement(bu_clr, qn("a:srgbClr"))
            srgb.set("val", bullet_color_hex.lstrip("#").upper())
        bu_sz = etree.SubElement(ppr, qn("a:buSzPct"))
        bu_sz.set("val", str(bullet_sz_pct))
        if bullet_font:
            bu_fnt = etree.SubElement(ppr, qn("a:buFont"))
            bu_fnt.set("typeface", bullet_font)
        bu_ch = etree.SubElement(ppr, qn("a:buChar"))
        bu_ch.set("char", bullet_char)


def _set_picture_alt_text(pic, alt_text: str = "", *, decorative: bool = False) -> None:
    """
    Attach WCAG / UCSD accessible OOXML Alt Text (`p:cNvPr[@descr]`) to every
    picture shape, or explicitly mark full-slide texture backdrops as decorative
    via the Microsoft Office accessibility extension so screen readers skip them.
    """
    cnv_list = pic._element.xpath(".//p:nvPicPr/p:cNvPr")
    if not cnv_list:
        return
    cnv = cnv_list[0]
    if decorative:
        cnv.set("descr", "")
        ext_lst = cnv.find(qn("a:extLst"))
        if ext_lst is None:
            ext_lst = etree.SubElement(cnv, qn("a:extLst"))
        ext = etree.SubElement(ext_lst, qn("a:ext"))
        ext.set("uri", "{C183D7F6-B498-43B3-948B-1728B52AA6E4}")
        adec_ns = "http://schemas.microsoft.com/office/drawing/2017/decorative"
        dec = etree.SubElement(ext, f"{{{adec_ns}}}decorative")
        dec.set("val", "1")
    else:
        clean = " ".join(str(alt_text or "").split()).strip()
        if clean:
            cnv.set("descr", clean[:320])


def _infer_figure_alt_text(item: Dict[str, Any], fallback_title: str = "") -> str:
    """Synthesize a concise, screen-reader-friendly alt description when explicit `alt_text` is omitted."""
    explicit = str(item.get("alt_text") or "").strip()
    if explicit:
        return explicit
    cs = item.get("chart_spec") or {}
    if isinstance(cs, dict) and cs:
        ctype = str(cs.get("type") or "chart").replace("_", " ")
        ctitle = str(cs.get("title") or item.get("title") or fallback_title or "").strip()
        return f"{ctype.title()} figure: {ctitle}" if ctitle else f"{ctype.title()} analytical figure"
    cap = str(item.get("figure_caption") or "").strip()
    if cap:
        return cap
    title = str(item.get("title") or fallback_title or "").strip()
    return f"Academic visual exhibit: {title}" if title else "Academic analytical figure"


def _set_cell_margins(cell, left_in: float = 0.08, right_in: float = 0.08, top_in: float = 0.06, bottom_in: float = 0.06) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.set("marL", str(inches_to_emu(left_in)))
    tc_pr.set("marR", str(inches_to_emu(right_in)))
    tc_pr.set("marT", str(inches_to_emu(top_in)))
    tc_pr.set("marB", str(inches_to_emu(bottom_in)))
    tc_pr.set("anchor", "ctr")


def _set_cell_border(cell, side: str, pt_width: Optional[float], hex_color: Optional[str]) -> None:
    """Set or clear an individual OOXML table cell border (side in lnL, lnR, lnT, lnB)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tag = qn(f"a:{side}")
    old = tc_pr.find(tag)
    if old is not None:
        tc_pr.remove(old)
    ln = etree.SubElement(tc_pr, tag)
    if not pt_width or not hex_color:
        ln.set("w", "0")
        etree.SubElement(ln, qn("a:noFill"))
    else:
        ln.set("w", str(int(round(pt_width * 12700))))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", hex_color.lstrip("#").upper())


def _set_cell_fill(cell, hex_color: Optional[str]) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("a:solidFill", "a:noFill", "a:gradFill"):
        old = tc_pr.find(qn(tag))
        if old is not None:
            tc_pr.remove(old)
    if not hex_color:
        etree.SubElement(tc_pr, qn("a:noFill"))
    else:
        sf = etree.SubElement(tc_pr, qn("a:solidFill"))
        clr = etree.SubElement(sf, qn("a:srgbClr"))
        clr.set("val", hex_color.lstrip("#").upper())


class EditorialDeckBuilder:
    """Builds 16:9 grid-positioned academic editorial PowerPoint presentations."""

    def __init__(
        self,
        deck_spec: Dict[str, Any],
        base_dir: Path,
        debug_grid: bool = False,
    ) -> None:
        self.spec = deck_spec
        self.base_dir = base_dir
        self.debug_grid = debug_grid
        self.grid = EditorialGrid()
        self.vs: VisualSystem = resolve_visual_system_for_spec(
            deck_spec,
            default_palette="oxford_editorial",
            default_font="editorial_serif_sans",
        )
        self.prs = Presentation()
        self.prs.slide_width = Inches(self.grid.spec.slide_width)
        self.prs.slide_height = Inches(self.grid.spec.slide_height)
        self._strip_theme_shadows()
        self.blank_layout = self.prs.slide_layouts[6]
        self._tmp_dir = Path(tempfile.mkdtemp(prefix="aeppt_assets_"))
        self._asset_counter = 0
        self.backdrop_mode = deck_spec.get("backdrop_mode", "solid")  # "solid" or "paper_grain"
        self._backdrop_cache: Dict[str, Path] = {}

    def _strip_theme_shadows(self) -> None:
        """
        Eliminate ALL default Office theme shadow/3D effects inside ppt/theme/theme*.xml
        (handling both raw Part theme1.xml and XmlPart notes-master theme2.xml) so
        PowerPoint, Keynote, WPS, and Google Slides can NEVER apply inherited drop shadows
        to any shape, connector, chart, picture, or table.
        """
        ns_a = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        for part in self.prs.part.package.iter_parts():
            if "theme" in str(part.partname).lower() and str(part.partname).lower().endswith(".xml"):
                try:
                    xml_el = getattr(part, "_element", None)
                    root = xml_el if xml_el is not None else etree.fromstring(part.blob)
                    changed = False
                    # Use local-name() / QName so lxml works cleanly on both BaseOxmlElement and raw _Element
                    a_eff_lst = qn("a:effectLst")
                    a_eff_style_lst = qn("a:effectStyleLst")
                    a_scene3d = qn("a:scene3d")
                    a_sp3d = qn("a:sp3d")
                    a_obj_def = qn("a:objectDefaults")
                    a_eff_ref = qn("a:effectRef")

                    for esl in root.iter(a_eff_style_lst):
                        for eff_lst in esl.iter(a_eff_lst):
                            if len(eff_lst):
                                for child in list(eff_lst):
                                    eff_lst.remove(child)
                                changed = True
                        for tag in (a_scene3d, a_sp3d):
                            for el in list(esl.iter(tag)):
                                parent = el.getparent()
                                if parent is not None:
                                    parent.remove(el)
                                    changed = True
                    for obj_def in root.iter(a_obj_def):
                        for eff_ref in obj_def.iter(a_eff_ref):
                            if eff_ref.get("idx") != "0":
                                eff_ref.set("idx", "0")
                                changed = True
                    if changed and xml_el is None:
                        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                except Exception:
                    pass

    def _get_grain_backdrop(self, hex_color: str) -> Path:
        key = hex_color.upper()
        if key not in self._backdrop_cache:
            out = self._tmp_dir / f"backdrop_{key.lstrip('#')}.png"
            generate_archival_paper_backdrop(hex_color, out, grain_amplitude=2.6)
            self._backdrop_cache[key] = out
        return self._backdrop_cache[key]

    # --- Primitive Drawing Helpers (Open Typography + Hairlines ONLY) ---

    def _new_slide(self, layout_name: str, slide_idx: int, total_slides: int, slide_data: Dict[str, Any]):
        slide = self.prs.slides.add_slide(self.blank_layout)
        use_dark = bool(slide_data.get("dark_canvas", False)) and layout_name in ("cover_editorial", "section_monolith")
        canvas_hex = (self.vs.palette.dark_canvas or self.vs.palette.primary) if use_dark else self.vs.palette.paper

        # Flat solid editorial canvas (zero gradients)
        bg = slide.background
        fill = bg.fill
        fill.solid()
        fill.fore_color.rgb = _rgb(canvas_hex)

        # Optional archival cotton-paper micro-grain backdrop (recommended for rich nature color cards)
        if self.backdrop_mode == "paper_grain" or slide_data.get("backdrop_mode") == "paper_grain":
            grain_png = self._get_grain_backdrop(canvas_hex)
            bg_pic = slide.shapes.add_picture(
                str(grain_png),
                Inches(0.0),
                Inches(0.0),
                width=Inches(self.grid.spec.slide_width),
                height=Inches(self.grid.spec.slide_height),
            )
            _disable_shadow(bg_pic)
            _set_picture_alt_text(bg_pic, decorative=True)

        # Optional asymmetric right-rail photographic backdrop (Cols 9-12 full bleed, zero glassmorphism)
        if slide_data.get("backdrop_photo") and layout_name in ("cover_editorial", "section_monolith"):
            photo_src = Path(slide_data["backdrop_photo"])
            if not photo_src.is_absolute():
                photo_src = (self.base_dir / photo_src).resolve()
            if photo_src.exists():
                self._asset_counter += 1
                panel_x = self.grid.col_left(9)
                panel_w = self.grid.spec.slide_width - panel_x
                cropped = self._tmp_dir / f"photo_panel_{self._asset_counter:02d}.png"
                prepare_asymmetric_photo_panel(
                    photo_src,
                    int(round(panel_w * 150)),
                    int(round(self.grid.spec.slide_height * 150)),
                    cropped,
                    desaturate=float(slide_data.get("photo_desaturate", 0.10)),
                )
                pic = slide.shapes.add_picture(
                    str(cropped),
                    Inches(panel_x),
                    Inches(0.0),
                    width=Inches(panel_w),
                    height=Inches(self.grid.spec.slide_height),
                )
                _disable_shadow(pic)
                _set_picture_alt_text(
                    pic,
                    slide_data.get("alt_text") or f"Editorial cover photograph: {slide_data.get('title', 'Title slide')}",
                )
                self._add_hairline(
                    slide, panel_x, 0.0, panel_x, self.grid.spec.slide_height, 0.75,
                    self.vs.palette.dark_accent if use_dark else self.vs.palette.hairline,
                )

        # Record structured archetype metadata in speaker notes for deterministic auditing
        notes = slide.notes_slide.notes_text_frame
        meta_tag = f"[AEPPT-META layout={layout_name} mode={self.spec.get('mode', 'paper_seminar')} palette={self.vs.palette.name} fonts={self.vs.fonts.name}]"
        user_notes = (slide_data.get("speaker_notes") or "").strip()
        notes.text = f"{meta_tag}\n{user_notes}" if user_notes else meta_tag

        if self.debug_grid:
            self._draw_debug_grid(slide)

        # Add subtle editorial folio chrome on all non-cover slides
        if layout_name not in ("cover_editorial",):
            self._draw_folio_chrome(slide, slide_idx, total_slides, slide_data, dark_mode=use_dark)
        return slide

    def _draw_debug_grid(self, slide) -> None:
        """Draw non-final debug 12x8 grid guide hairlines when --debug-grid is enabled."""
        for c in range(1, self.grid.spec.cols + 1):
            x_l = self.grid.col_left(c)
            x_r = self.grid.col_right(c)
            self._add_hairline(slide, x_l, self.grid.spec.content_top, x_l, self.grid.spec.content_bottom, 0.35, self.vs.palette.hairline)
            self._add_hairline(slide, x_r, self.grid.spec.content_top, x_r, self.grid.spec.content_bottom, 0.35, self.vs.palette.hairline)
        for r in range(1, self.grid.spec.rows + 1):
            y_t = self.grid.row_top(r)
            self._add_hairline(slide, self.grid.col_left(1), y_t, self.grid.col_right(12), y_t, 0.35, self.vs.palette.hairline)

    def _add_image_placeholder(
        self,
        slide,
        rect: Rect,
        placeholder: Any,
        grid_tag: str,
    ):
        """
        Render a clean, zero-fill, dashed hairline architectural image-slot guide
        (opt-in via `image_placeholder`) so authors know the exact grid-locked box
        for dropping in a photo, diagram, or QR code inside PowerPoint/Keynote.
        """
        box = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(rect.left),
            Inches(rect.top),
            Inches(rect.width),
            Inches(rect.height),
        )
        box.fill.background()  # Explicit <a:noFill/> — zero card fill!
        box.line.color.rgb = _rgb(self.vs.palette.muted)
        box.line.width = Pt(0.9)
        ln = box._element.find(f".//{qn('a:ln')}")
        if ln is not None:
            old_dash = ln.find(qn("a:prstDash"))
            if old_dash is not None:
                ln.remove(old_dash)
            dash = etree.SubElement(ln, qn("a:prstDash"))
            dash.set("val", "dash")
        _disable_shadow(box)

        if isinstance(placeholder, dict):
            hint = str(placeholder.get("label") or placeholder.get("text") or "").strip()
        elif isinstance(placeholder, str):
            hint = placeholder.strip()
        else:
            hint = ""

        is_zh = any("\u4e00" <= ch <= "\u9fff" for ch in hint)
        kicker_txt = "插图预留框（可选）" if is_zh else "OPTIONAL IMAGE FRAME"
        if not hint:
            hint = "可在此处拖入实拍图、框架图或二维码" if is_zh else "Drop Photo, Diagram, Or QR Code Here"
        dim_txt = (
            f"{grid_tag}，尺寸 {rect.width:.2f} × {rect.height:.2f} in"
            if is_zh
            else f"{grid_tag}, {rect.width:.2f} By {rect.height:.2f} in"
        )

        tf = box.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = tf.margin_right = Inches(0.18)
        tf.margin_top = tf.margin_bottom = Inches(0.12)

        spec_lines = [
            (kicker_txt, 9.5, True, self.vs.palette.accent, 80 if not is_zh else 0, 0.0),
            (hint, 11.5, False, self.vs.palette.primary, 0, 5.0),
            (dim_txt, 9.0, False, self.vs.palette.muted, 0, 4.0),
        ]
        for idx, (txt, sz, bld, col, trk, sb) in enumerate(spec_lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            p.line_spacing = 1.18
            p.space_before = Pt(sb)
            p.space_after = Pt(0)
            _set_paragraph_indent(p, 0.0, 0.0)
            r = p.add_run()
            r.text = txt
            r.font.name = self.vs.fonts.body
            r.font.size = Pt(sz)
            r.font.bold = bld
            r.font.color.rgb = _rgb(col)
            if trk:
                _set_run_tracking(r, trk)
        return box

    def _place_side_media_or_placeholder(
        self,
        slide,
        data: Dict[str, Any],
        rect: Rect,
        grid_tag: str,
    ) -> bool:
        """Place an optional `side_figure_path` photo/figure OR an opt-in dashed `image_placeholder` frame."""
        if data.get("side_figure_path"):
            p = Path(data["side_figure_path"])
            if not p.is_absolute():
                p = (self.base_dir / p).resolve()
            if p.exists():
                if str(data.get("figure_style") or "").lower() == "line_art":
                    self._asset_counter += 1
                    la_png = self._tmp_dir / f"lineart_side_{self._asset_counter:02d}.png"
                    p = redraw_illustration_as_lineart(p, la_png, self.vs)
                pic = slide.shapes.add_picture(
                    str(p),
                    Inches(rect.left),
                    Inches(rect.top),
                    width=Inches(rect.width),
                    height=Inches(rect.height),
                )
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text(data))
                return True
        if data.get("image_placeholder"):
            self._add_image_placeholder(slide, rect, data["image_placeholder"], grid_tag)
            return True
        return False

    def _add_hairline(
        self,
        slide,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        pt_width: float = 0.6,
        hex_color: Optional[str] = None,
    ):
        color = hex_color or self.vs.palette.hairline
        conn = slide.shapes.add_connector(
            MSO_CONNECTOR.STRAIGHT,
            Inches(x1),
            Inches(y1),
            Inches(x2),
            Inches(y2),
        )
        conn.line.color.rgb = _rgb(color)
        conn.line.width = Pt(pt_width)
        _disable_shadow(conn)
        return conn

    def _is_framed(self, data: Dict[str, Any], default: bool = False) -> bool:
        """Resolve per-slide or deck-level `frame_style` ('framed' vs 'open')."""
        fs = str(data.get("frame_style") or self.spec.get("frame_style") or "").strip().lower()
        if fs == "framed":
            return True
        if fs == "open":
            return False
        return default

    def _add_outlined_frame(
        self,
        slide,
        rect: Rect,
        *,
        border_hex: Optional[str] = None,
        width_pt: float = 0.95,
        dashed: bool = False,
        fill_hex: Optional[str] = None,
    ):
        """
        Sharp 90-degree flat architectural frame (pure outlined or subtle flat table_tint).
        Strictly ZERO rounded corners, ZERO drop shadows, ZERO gradients.
        """
        shp = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(rect.left),
            Inches(rect.top),
            Inches(rect.width),
            Inches(rect.height),
        )
        shp.name = "STRUCTURAL_OUTLINE_BOX"
        if fill_hex:
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(fill_hex)
        else:
            shp.fill.background()
        shp.line.color.rgb = _rgb(border_hex or self.vs.palette.primary)
        shp.line.width = Pt(width_pt)
        if dashed:
            sp_pr = shp._element.find(qn("p:spPr"))
            if sp_pr is not None:
                ln = sp_pr.find(qn("a:ln"))
                if ln is not None:
                    for old_d in ln.findall(qn("a:prstDash")):
                        ln.remove(old_d)
                    dash_el = etree.SubElement(ln, qn("a:prstDash"))
                    dash_el.set("val", "dash")
        _disable_shadow(shp)
        return shp

    def _add_solid_bar(
        self,
        slide,
        rect: Rect,
        text: str,
        *,
        fill_hex: Optional[str] = None,
        text_hex: Optional[str] = None,
        font_family: Optional[str] = None,
        font_size: float = 13.5,
        bold: bool = True,
        align: PP_ALIGN = PP_ALIGN.LEFT,
        pad_x_in: float = 0.14,
    ):
        """
        Sharp 90-degree flat solid structural bar (module header or bottom conclusion anchor).
        Strictly ZERO rounded corners, ZERO drop shadows, ZERO gradients, locked palette colors only.
        """
        shp = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(rect.left),
            Inches(rect.top),
            Inches(rect.width),
            Inches(rect.height),
        )
        shp.name = "STRUCTURAL_SOLID_BAR"
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(fill_hex or self.vs.palette.primary)
        shp.line.fill.background()
        _disable_shadow(shp)

        tf = shp.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.margin_left = Inches(pad_x_in)
        tf.margin_right = Inches(pad_x_in)
        tf.margin_top = Inches(0.03)
        tf.margin_bottom = Inches(0.03)
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = 1.10
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = text
        run.font.name = font_family or self.vs.fonts.body
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.color.rgb = _rgb(text_hex or self.vs.palette.paper)
        return shp

    def _render_bottom_takeaway(self, slide, b_rect: Rect, text: str, style: str = "solid") -> None:
        """Render R8 conclusion anchor in crisp sharp 90-degree 'solid', 'outlined', or 'hairline' form."""
        st = (style or "solid").strip().lower()
        if st == "solid":
            bar_h = min(0.56, b_rect.height)
            bar_rect = Rect(b_rect.left, b_rect.bottom - bar_h, b_rect.width, bar_h)
            self._add_solid_bar(
                slide,
                bar_rect,
                text,
                fill_hex=self.vs.palette.primary,
                text_hex=self.vs.palette.paper,
                font_size=13.0,
                bold=True,
                align=PP_ALIGN.CENTER,
                pad_x_in=0.18,
            )
        elif st == "outlined":
            bar_h = min(0.58, b_rect.height)
            bar_rect = Rect(b_rect.left, b_rect.bottom - bar_h, b_rect.width, bar_h)
            self._add_outlined_frame(
                slide,
                bar_rect,
                border_hex=self.vs.palette.primary,
                width_pt=1.05,
                fill_hex=self.vs.palette.table_tint,
            )
            self._add_rich_cell_textbox(
                slide,
                bar_rect,
                [
                    {
                        "text": text,
                        "font_family": self.vs.fonts.body,
                        "font_size": 13.0,
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "align": PP_ALIGN.CENTER,
                        "line_spacing": 1.12,
                    }
                ],
                valign=MSO_ANCHOR.MIDDLE,
                margin_top_in=0.04,
                margin_bottom_in=0.04,
                margin_left_in=0.16,
                margin_right_in=0.16,
            )
        else:
            self._add_hairline(slide, b_rect.left, b_rect.top, b_rect.right, b_rect.top, 1.25, self.vs.palette.primary)
            self._add_textbox(
                slide,
                b_rect,
                text,
                font_family=self.vs.fonts.body,
                font_size=13.5,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.MIDDLE,
                margin_top_in=0.06,
            )

    def _add_textbox(
        self,
        slide,
        rect: Rect,
        text: str,
        *,
        font_family: Optional[str] = None,
        font_size: float = 14.0,
        bold: bool = False,
        italic: bool = False,
        color_hex: Optional[str] = None,
        align: PP_ALIGN = PP_ALIGN.LEFT,
        valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
        line_spacing: float = 1.15,
        tracking: int = 0,
        indent_left_in: float = 0.0,
        margin_top_in: float = 0.0,
        margin_bottom_in: float = 0.0,
    ):
        tb = slide.shapes.add_textbox(
            Inches(rect.left),
            Inches(rect.top),
            Inches(rect.width),
            Inches(rect.height),
        )
        _disable_shadow(tb)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = Inches(0.0)
        tf.margin_right = Inches(0.0)
        tf.margin_top = Inches(margin_top_in)
        tf.margin_bottom = Inches(margin_bottom_in)

        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        _set_paragraph_indent(p, indent_left_in, 0.0)

        run = p.add_run()
        run.text = text
        run.font.name = font_family or self.vs.fonts.body
        run.font.size = Pt(font_size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.color.rgb = _rgb(color_hex or self.vs.palette.ink)
        if tracking:
            _set_run_tracking(run, tracking)
        return tb

    def _add_rich_cell_textbox(
        self,
        slide,
        rect: Rect,
        paragraphs: Sequence[Dict[str, Any]],
        *,
        valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
        margin_top_in: float = 0.06,
        margin_bottom_in: float = 0.04,
        margin_left_in: float = 0.0,
        margin_right_in: float = 0.0,
    ):
        """Render a single 2D-grid-locked multi-paragraph textbox (zero floating sub-textboxes)."""
        tb = slide.shapes.add_textbox(
            Inches(rect.left), Inches(rect.top), Inches(rect.width), Inches(rect.height)
        )
        _disable_shadow(tb)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = Inches(margin_left_in)
        tf.margin_right = Inches(margin_right_in)
        tf.margin_top = Inches(margin_top_in)
        tf.margin_bottom = Inches(margin_bottom_in)

        # Overflow-safe proportional auto-fit (calibrated at 0.56em Latin for DejaVu / Source Sans / Inter)
        eff_paras = [dict(sp) for sp in paragraphs]
        avail_h = max(0.20, rect.height - margin_top_in - margin_bottom_in)
        avail_w_in = max(0.50, rect.width - margin_left_in - margin_right_in)

        def _est_rich_h(p_list: List[Dict[str, Any]]) -> float:
            tot_pt = 0.0
            last_af = 0.0
            for sp in p_list:
                txt = str(sp.get("text", "")).strip()
                if not txt:
                    continue
                fs = float(sp.get("font_size", 11.5))
                ls = float(sp.get("line_spacing", 1.14))
                sb = float(sp.get("space_before", 0.0))
                sa = float(sp.get("space_after", 0.0))
                il = float(sp.get("indent_left_in", 0.0))
                w_pt = max(36.0, (avail_w_in - il) * 72.0)
                em = 0.52 if fs >= 18.0 else 0.56
                str_pt = sum((1.02 if "\u4e00" <= ch <= "\u9fff" else em) * fs for ch in txt)
                n_ln = max(1, int(math.ceil(str_pt / w_pt)))
                tot_pt += sb + n_ln * fs * ls + sa
                last_af = sa
            return max(0.0, tot_pt - last_af) / 72.0

        if len(eff_paras) >= 2 and rect.height >= 0.85:
            for _ in range(8):
                if _est_rich_h(eff_paras) <= avail_h * 0.94:
                    break
                shrunk = False
                for sp in eff_paras:
                    fs = float(sp.get("font_size", 11.5))
                    # Gently shrink body copy first (down to 12.0pt) and headings only slightly (down to 15.5pt)
                    floor = 15.5 if fs >= 17.0 else (11.0 if fs <= 13.0 else 12.0)
                    if fs > floor:
                        sp["font_size"] = round(max(floor, fs - 0.6), 1)
                        shrunk = True
                    if float(sp.get("line_spacing", 1.14)) > 1.10:
                        sp["line_spacing"] = round(max(1.10, float(sp.get("line_spacing", 1.14)) - 0.02), 3)
                    if float(sp.get("space_after", 0.0)) > 2.0:
                        sp["space_after"] = round(max(2.0, float(sp.get("space_after", 0.0)) - 0.5), 1)
                if not shrunk:
                    break

        for idx, spec in enumerate(eff_paras):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = spec.get("align", PP_ALIGN.LEFT)
            p.line_spacing = spec.get("line_spacing", 1.14)
            p.space_before = Pt(spec.get("space_before", 0.0))
            p.space_after = Pt(spec.get("space_after", 0.0))
            _set_paragraph_indent(p, spec.get("indent_left_in", 0.0), 0.0)
            run = p.add_run()
            run.text = str(spec.get("text", ""))
            run.font.name = spec.get("font_family") or self.vs.fonts.body
            run.font.size = Pt(spec.get("font_size", 11.5))
            run.font.bold = bool(spec.get("bold", False))
            run.font.italic = bool(spec.get("italic", False))
            run.font.color.rgb = _rgb(spec.get("color_hex") or self.vs.palette.ink)
            if spec.get("tracking"):
                _set_run_tracking(run, int(spec["tracking"]))
        return tb

    def _place_content_title(
        self,
        slide,
        title_text: str,
        *,
        col_span: int = 12,
        max_pt: float = 30.0,
        min_1line_pt: float = 25.0,
        two_line_pt: float = 26.5,
        meta_phrase: Optional[str] = None,
        meta_cols: int = 2,
    ) -> Tuple[int, float]:
        """
        Unified Editorial Title Rail across all top-title content layouts:
        - Single-line titles ALWAYS sit vertically centered in R1 (MSO_ANCHOR.MIDDLE)
          at 25-30pt so slide titles NEVER jump vertically when advancing slides, and
          true content starts consistently at R2.5 (grid.row_mid(2) = 1.9115 in).
        - Genuine 2-line titles expand cleanly into R1..R2 (MSO_ANCHOR.TOP), starting
          content at R3 (grid.row_top(3) = 2.3708 in).
        Returns (t_rows, content_top_y).
        """
        clean_meta = (meta_phrase or "").strip()
        t_cols = max(6, col_span - meta_cols) if clean_meta else col_span
        eff_em = sum(1.02 if "\u4e00" <= c <= "\u9fff" else 0.56 for c in title_text)
        avail_w_pt = self.grid.span_width(t_cols) * 72.0
        fit_1line_pt = avail_w_pt / max(1.0, eff_em)
        if fit_1line_pt >= min_1line_pt:
            t_sz = round(min(max_pt, fit_1line_pt), 1)
            t_rows = 1
        else:
            t_sz = two_line_pt
            t_rows = 2

        self._add_textbox(
            slide,
            self.grid.cell(1, t_cols, 1, t_rows),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
            valign=MSO_ANCHOR.MIDDLE if t_rows == 1 else MSO_ANCHOR.TOP,
        )
        if clean_meta:
            self._add_textbox(
                slide,
                self.grid.cell(t_cols + 1, col_span - t_cols, 1, t_rows),
                clean_meta,
                font_family=self.vs.fonts.body,
                font_size=11.0,
                color_hex=self.vs.palette.muted,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.MIDDLE if t_rows == 1 else MSO_ANCHOR.BOTTOM,
            )

        content_top_y = self.grid.row_mid(2) if t_rows == 1 else self.grid.row_top(3)
        return t_rows, content_top_y

    def _title_row_span(self, title: str, col_span: int, font_size: float = 24.0) -> int:
        """
        Return exact integer grid row span (1 or 2) calibrated to real PowerPoint Georgia/Helvetica
        proportional glyph widths so 1-line titles never leave an awkward empty R2 dead band.
        """
        span_in = self.grid.span_width(col_span)
        chars_per_line = max(18, int((span_in * 72.0) / (font_size * 0.46)))
        weighted_len = sum(2.05 if "\u4e00" <= ch <= "\u9fff" else 1.0 for ch in title)
        return 2 if weighted_len > chars_per_line else 1

    def _estimate_bullets_height_in(
        self,
        bullets: Sequence[Any],
        box_w_in: float,
        font_size: float,
        sub_font_size: float,
        space_after_pt: float,
        sub_space_after_pt: float,
        line_spacing: float,
        top_pad_in: float,
    ) -> float:
        """Mirror audit_pptx_design._estimate_textframe_height_in so big comfortable fonts never clip."""
        total_pt = 0.0
        last_after = 0.0
        any_p = False

        def _lines_for(txt: str, pt: float, mar_l: float) -> int:
            avail_pt = max(36.0, (box_w_in - mar_l) * 72.0)
            latin_em = 0.50 if pt >= 18.0 else 0.56
            w_pt = sum((1.02 if "\u4e00" <= ch <= "\u9fff" else latin_em) * pt for ch in txt)
            return max(1, int(math.ceil(w_pt / avail_pt)))

        for item in bullets:
            if isinstance(item, str):
                lead_in, body, subs = "", item.strip(), []
            else:
                lead_in = (item.get("lead_in") or "").strip()
                body = (item.get("text") or "").strip()
                subs = item.get("sub_bullets") or []
            is_cjk_lead = any("\u4e00" <= ch <= "\u9fff" for ch in lead_in)
            full_txt = (lead_in.rstrip(":：") + ("：" if is_cjk_lead else ": ") + body) if lead_in else body
            if not full_txt.strip():
                continue
            any_p = True
            after_p = space_after_pt if not subs else max(4.0, space_after_pt - 4.0)
            total_pt += _lines_for(full_txt, font_size, 0.20) * font_size * line_spacing + after_p
            last_after = after_p
            for s_idx, sub in enumerate(subs):
                if isinstance(sub, dict):
                    s_lead = (sub.get("lead_in") or "").strip()
                    s_body = (sub.get("text") or "").strip()
                else:
                    s_lead, s_body = "", str(sub).strip()
                is_cjk_s = any("\u4e00" <= ch <= "\u9fff" for ch in s_lead)
                stxt = (s_lead.rstrip(":：") + ("：" if is_cjk_s else ": ") + s_body) if s_lead else s_body
                if not stxt.strip():
                    continue
                s_after = space_after_pt if s_idx == len(subs) - 1 else sub_space_after_pt
                total_pt += _lines_for(stxt, sub_font_size, 0.40) * sub_font_size * max(1.14, line_spacing - 0.04) + s_after
                last_after = s_after

        if not any_p:
            return 0.0
        return top_pad_in + max(0.0, total_pt - last_after) / 72.0

    def _add_beamer_bullets(
        self,
        slide,
        rect: Rect,
        bullets: Sequence[Any],
        *,
        font_size: float = TYPE_SCALE["body_l1"],
        sub_font_size: float = TYPE_SCALE["body_l2"],
        space_after_pt: float = 10.0,
        sub_space_after_pt: float = 6.0,
        line_spacing: float = 1.22,
        marker_char: str = "•",
        sub_marker_char: str = "–",
        top_pad_in: float = 0.0,
        min_font_size: Optional[float] = None,
        pad_x_in: float = 0.0,
    ):
        """Render strict LaTeX Beamer 1-2 level bullet points with overflow-safe comfortable sizing."""
        eff_fs = float(font_size)
        eff_sub = float(sub_font_size)
        eff_after = float(space_after_pt)
        eff_ls = float(line_spacing)
        floor_fs = float(min_font_size) if min_font_size is not None else min(eff_fs, 12.5 if eff_fs >= 13.0 else 10.5)
        avail_w = max(0.6, rect.width - 2.0 * pad_x_in)
        while eff_fs > floor_fs and self._estimate_bullets_height_in(
            bullets, avail_w, eff_fs, eff_sub, eff_after, sub_space_after_pt, eff_ls, top_pad_in
        ) > rect.height * 0.92:
            eff_fs = round(eff_fs - 0.5, 1)
            eff_sub = max(10.5, round(eff_fs - 1.5, 1))
            eff_after = max(5.0, round(eff_after - 0.8, 1))
            eff_ls = max(1.14, round(eff_ls - 0.015, 3))
        font_size = eff_fs
        sub_font_size = eff_sub
        space_after_pt = eff_after
        line_spacing = eff_ls

        tb = slide.shapes.add_textbox(
            Inches(rect.left),
            Inches(rect.top),
            Inches(rect.width),
            Inches(rect.height),
        )
        _disable_shadow(tb)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.TOP
        tf.margin_left = Inches(pad_x_in)
        tf.margin_right = Inches(pad_x_in)
        tf.margin_top = Inches(top_pad_in)
        tf.margin_bottom = Inches(0.0)

        first_para = True
        for item in bullets:
            if isinstance(item, str):
                lead_in = ""
                body = item.strip()
                sub_bullets: List[Any] = []
            else:
                lead_in = (item.get("lead_in") or "").strip()
                body = (item.get("text") or "").strip()
                sub_bullets = item.get("sub_bullets") or []

            p = tf.paragraphs[0] if first_para else tf.add_paragraph()
            first_para = False
            p.alignment = PP_ALIGN.LEFT
            p.line_spacing = line_spacing
            p.space_before = Pt(0)
            p.space_after = Pt(space_after_pt if not sub_bullets else max(4.0, space_after_pt - 4.0))
            # Native OOXML bullet: bullet sits at x+0.00 in; Line 1 & ALL wrapped lines align at x+0.20 in!
            _set_paragraph_indent(
                p,
                mar_l_in=0.20,
                indent_in=-0.20,
                bullet_char=marker_char,
                bullet_color_hex=self.vs.palette.accent,
                bullet_font=self.vs.fonts.body,
                bullet_sz_pct=92000,
            )

            if lead_in:
                r_lead = p.add_run()
                is_cjk_lead = any("\u4e00" <= ch <= "\u9fff" for ch in lead_in)
                clean_lead = lead_in.rstrip(":：") + ("：" if is_cjk_lead else ": ")
                r_lead.text = clean_lead
                r_lead.font.name = self.vs.fonts.body
                r_lead.font.size = Pt(font_size)
                r_lead.font.bold = True
                r_lead.font.color.rgb = _rgb(self.vs.palette.primary)

            r_body = p.add_run()
            r_body.text = body
            r_body.font.name = self.vs.fonts.body
            r_body.font.size = Pt(font_size)
            r_body.font.bold = False
            r_body.font.color.rgb = _rgb(self.vs.palette.ink)

            # Beamer Level-2 sub-bullets
            for s_idx, sub in enumerate(sub_bullets):
                sp = tf.add_paragraph()
                sp.alignment = PP_ALIGN.LEFT
                sp.line_spacing = max(1.14, line_spacing - 0.04)
                sp.space_before = Pt(0)
                is_last_sub = s_idx == len(sub_bullets) - 1
                sp.space_after = Pt(space_after_pt if is_last_sub else sub_space_after_pt)
                _set_paragraph_indent(
                    sp,
                    mar_l_in=0.40,
                    indent_in=-0.18,
                    bullet_char=sub_marker_char,
                    bullet_color_hex=self.vs.palette.muted,
                    bullet_font=self.vs.fonts.body,
                    bullet_sz_pct=95000,
                )

                if isinstance(sub, dict):
                    s_lead = (sub.get("lead_in") or "").strip()
                    s_body = (sub.get("text") or "").strip()
                else:
                    s_lead = ""
                    s_body = str(sub).strip()

                if s_lead:
                    sr_lead = sp.add_run()
                    is_cjk_slead = any("\u4e00" <= ch <= "\u9fff" for ch in s_lead)
                    sr_lead.text = s_lead.rstrip(":：") + ("：" if is_cjk_slead else ": ")
                    sr_lead.font.name = self.vs.fonts.body
                    sr_lead.font.size = Pt(sub_font_size)
                    sr_lead.font.bold = True
                    sr_lead.font.color.rgb = _rgb(self.vs.palette.primary)

                sr_body = sp.add_run()
                sr_body.text = s_body
                sr_body.font.name = self.vs.fonts.body
                sr_body.font.size = Pt(sub_font_size)
                sr_body.font.color.rgb = _rgb(self.vs.palette.muted)

        return tb

    def _add_phrase_list(
        self,
        slide,
        rect: Rect,
        phrases: Sequence[str],
        *,
        font_size: float = 13.0,
        color_hex: Optional[str] = None,
        space_after_pt: float = 7.0,
        valign: MSO_ANCHOR = MSO_ANCHOR.TOP,
        align: PP_ALIGN = PP_ALIGN.LEFT,
    ):
        tb = slide.shapes.add_textbox(
            Inches(rect.left), Inches(rect.top), Inches(rect.width), Inches(rect.height)
        )
        _disable_shadow(tb)
        tf = tb.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.0)
        n_p = len(phrases)
        for idx, phrase in enumerate(phrases):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align
            p.space_before = Pt(0)
            p.space_after = Pt(0.0 if idx == n_p - 1 else space_after_pt)
            p.line_spacing = 1.18
            _set_paragraph_indent(p, 0.0, 0.0)
            r = p.add_run()
            r.text = phrase
            r.font.name = self.vs.fonts.body
            r.font.size = Pt(font_size)
            r.font.bold = (idx == 0)
            r.font.color.rgb = _rgb(color_hex or (self.vs.palette.primary if idx == 0 else self.vs.palette.muted))
        return tb

    def _draw_folio_chrome(
        self,
        slide,
        slide_idx: int,
        total_slides: int,
        slide_data: Dict[str, Any],
        dark_mode: bool = False,
    ) -> None:
        """
        Minimal editorial chrome: ZERO top header text, ZERO top header rule, ZERO running footer.
        Preserves ONLY bottom-left `source` / `Note.` and bottom-right slide page number.
        """
        chrome_col = (self.vs.palette.dark_ink or self.vs.palette.paper) if dark_mode else self.vs.palette.muted

        # Bottom-left: source / Note. ONLY — bold the prefix ('Source:', 'Note.', '来源：', '注：'), keep body regular!
        source_note = (slide_data.get("source") or "").strip()
        if source_note:
            import re as _re
            is_abs_note = source_note.startswith(("Note.", "Notes.", "注："))
            foot_rect = Rect(
                self.grid.col_left(1),
                self.grid.spec.footer_top - (0.04 if is_abs_note else 0.0),
                self.grid.span_width(10),
                0.42 if is_abs_note else self.grid.spec.footer_height,
                label="footer_left",
            )
            f_sz = 10.0 if is_abs_note else TYPE_SCALE["footer"]
            m_pref = _re.match(r"^((?:Data\s+)?Sources?:|Notes?\.|数据来源：|资料来源：|来源：|注[:：])\s*(.*)$", source_note, _re.I | _re.S)
            if m_pref:
                tb = slide.shapes.add_textbox(
                    Inches(foot_rect.left), Inches(foot_rect.top), Inches(foot_rect.width), Inches(foot_rect.height)
                )
                _disable_shadow(tb)
                tf = tb.text_frame
                tf.word_wrap = True
                tf.vertical_anchor = MSO_ANCHOR.TOP
                tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.0)
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT
                p.line_spacing = 1.12
                p.space_before = p.space_after = Pt(0)
                _set_paragraph_indent(p, 0.0, 0.0)
                r1 = p.add_run()
                pref_txt = m_pref.group(1)
                sep_sp = "" if pref_txt.endswith("：") else " "
                r1.text = pref_txt + sep_sp
                r1.font.name = self.vs.fonts.body
                r1.font.size = Pt(f_sz)
                r1.font.bold = True
                r1.font.color.rgb = _rgb(chrome_col)
                r2 = p.add_run()
                r2.text = m_pref.group(2)
                r2.font.name = self.vs.fonts.body
                r2.font.size = Pt(f_sz)
                r2.font.bold = False
                r2.font.color.rgb = _rgb(chrome_col)
            else:
                self._add_textbox(
                    slide,
                    foot_rect,
                    source_note,
                    font_family=self.vs.fonts.body,
                    font_size=f_sz,
                    color_hex=chrome_col,
                    align=PP_ALIGN.LEFT,
                    line_spacing=1.12,
                )

        # Bottom-right: clean slide page number ONLY (zero running footer text)
        folio_rect = Rect(
            self.grid.col_left(11),
            self.grid.spec.footer_top,
            self.grid.span_width(2),
            self.grid.spec.footer_height,
            label="footer_page_num",
        )
        self._add_textbox(
            slide,
            folio_rect,
            f"{slide_idx:02d}",
            font_family=self.vs.fonts.body,
            font_size=TYPE_SCALE["kicker"],
            bold=False,
            color_hex=chrome_col,
            align=PP_ALIGN.RIGHT,
            tracking=80,
        )

    @staticmethod
    def _infer_booktabs_col_alignments(
        n_cols: int,
        rows: Sequence[Sequence[str]],
        explicit_alignments: Sequence[str],
    ) -> List[str]:
        """
        Editorial Booktabs column alignment solver:
        - Col 0 (stub) defaults to LEFT.
        - Subsequent columns auto-detect numeric/statistical content (>= 60% numeric,
          SE in parentheses, percentages, p-values, stars, or dashes) -> RIGHT-aligned;
          qualitative text columns (Chinese or English prose/labels) -> LEFT-aligned!
        """
        num_re = re.compile(
            r"^(?:[\(\[\{]?\s*[+\-−±<>≤≥~≈$€£¥]?\s*\d[\d,]*(?:\.\d+)?\s*"
            r"(?:[%‰x×]|pp|bp|M|B|K|k|m|b|万|亿|年|月|天|元)?\s*[\)\]\}]?\s*\*{0,3}"
            r"|[—–\-]|n\.?a\.?|N/A)$"
        )
        resolved: List[str] = []
        for c_idx in range(n_cols):
            if c_idx < len(explicit_alignments) and explicit_alignments[c_idx]:
                resolved.append(str(explicit_alignments[c_idx]).lower())
                continue
            if c_idx == 0:
                resolved.append("left")
                continue
            vals = [str(r[c_idx]).strip() for r in rows if c_idx < len(r) and str(r[c_idx]).strip()]
            if not vals:
                resolved.append("left")
                continue
            num_hits = sum(1 for v in vals if num_re.match(v))
            resolved.append("right" if (num_hits / len(vals)) >= 0.60 else "left")
        return resolved

    def _add_booktabs_table(self, slide, rect: Rect, table_spec: Dict[str, Any], compact: bool = False) -> None:
        headers: List[str] = table_spec["headers"]
        rows: List[List[str]] = table_spec["rows"]
        col_widths_frac: Optional[List[float]] = table_spec.get("col_widths")
        highlight_rows = set(table_spec.get("highlight_rows") or [])
        summary_divider_before: Optional[int] = table_spec.get("summary_divider_before")
        alignments = self._infer_booktabs_col_alignments(len(headers), rows, table_spec.get("alignments") or [])

        n_rows = 1 + len(rows)
        n_cols = len(headers)
        shape = slide.shapes.add_table(
            n_rows, n_cols, Inches(rect.left), Inches(rect.top), Inches(rect.width), Inches(rect.height)
        )
        _disable_shadow(shape)
        tbl = shape.table

        # Disable PowerPoint's built-in banded/first-row auto-styling
        tbl_pr = tbl._tbl.tblPr
        if tbl_pr is not None:
            for attr in ("bandRow", "bandCol", "firstRow", "lastRow", "firstCol", "lastCol"):
                tbl_pr.set(attr, "0")
            style_id = tbl_pr.find(qn("a:tableStyleId"))
            if style_id is not None:
                tbl_pr.remove(style_id)

        # Column widths: explicit fractions, else smart content-weighted proportional widths
        if col_widths_frac and len(col_widths_frac) == n_cols:
            s = sum(col_widths_frac)
            for c_idx, frac in enumerate(col_widths_frac):
                tbl.columns[c_idx].width = Inches(rect.width * (frac / s))
        elif n_cols > 1:
            def _vis_w(txt: str) -> float:
                return sum(1.85 if "\u4e00" <= ch <= "\u9fff" else 1.0 for ch in str(txt).strip())

            has_num_cols = any(a == "right" for a in alignments[1:])
            raw_w: List[float] = []
            for c_idx in range(n_cols):
                hdr_w = _vis_w(headers[c_idx])
                body_peak = max((_vis_w(r[c_idx]) for r in rows if c_idx < len(r)), default=4.0)
                # Numeric columns wrap long 2-word headers cleanly onto 2 lines so stub Col 0 never cramps
                if c_idx > 0 and alignments[c_idx] == "right":
                    peak = max(body_peak + 1.5, hdr_w * 0.62)
                else:
                    peak = max(hdr_w, body_peak)
                boost = 1.24 if (c_idx == 0 and has_num_cols) else (1.12 if c_idx == 0 else 1.0)
                raw_w.append(max(7.5, peak + 2.5) * boost)
            tot_w = sum(raw_w)
            max_cap = 0.45 if has_num_cols else 0.42
            fracs = [max(0.14, min(max_cap, w / tot_w)) for w in raw_w]
            f_sum = sum(fracs)
            for c_idx, fr in enumerate(fracs):
                tbl.columns[c_idx].width = Inches(rect.width * (fr / f_sum))
        else:
            tbl.columns[0].width = Inches(rect.width)

        # Scan max trailing significance stars (*, **, ***) per right-aligned numeric column for true decimal alignment!
        star_re = re.compile(r"^(.*?)(\*{1,3})$")
        col_max_stars: List[int] = [0] * n_cols
        for c_idx in range(n_cols):
            if c_idx < len(alignments) and alignments[c_idx] == "right":
                for row_vals in rows:
                    if c_idx < len(row_vals):
                        m_st = star_re.match(str(row_vals[c_idx]).strip())
                        if m_st:
                            col_max_stars[c_idx] = max(col_max_stars[c_idx], len(m_st.group(2)))

        spacious_tbl = (not compact) and len(rows) <= 4 and n_cols <= 4
        dense_tbl = (not compact) and len(rows) >= 5
        hdr_pt = 11.2 if compact else (15.0 if spacious_tbl else (13.0 if dense_tbl else TYPE_SCALE["table_header"]))
        cell_pt = 10.8 if compact else (14.5 if spacious_tbl else (12.0 if dense_tbl else TYPE_SCALE["table_cell"]))

        # Balanced row heights so spacious 3-4 row tables never clip wrapped lines
        if spacious_tbl:
            hdr_h = min(0.56, rect.height * 0.22)
            body_h = (rect.height - hdr_h) / max(1, len(rows))
            tbl.rows[0].height = Inches(hdr_h)
            for r_i in range(len(rows)):
                tbl.rows[r_i + 1].height = Inches(body_h)

        # Header row
        for c_idx, text in enumerate(headers):
            cell = tbl.cell(0, c_idx)
            _set_cell_fill(cell, None)
            _set_cell_margins(cell, left_in=0.0 if c_idx == 0 else 0.08, right_in=0.06, top_in=0.06, bottom_in=0.06)
            _set_cell_border(cell, "lnL", None, None)
            _set_cell_border(cell, "lnR", None, None)
            _set_cell_border(cell, "lnT", 1.5, self.vs.palette.primary)
            _set_cell_border(cell, "lnB", 0.75, self.vs.palette.primary)

            p = cell.text_frame.paragraphs[0]
            col_align = alignments[c_idx] if c_idx < len(alignments) else ("left" if c_idx == 0 else "right")
            p.alignment = PP_ALIGN.LEFT if col_align == "left" else (PP_ALIGN.CENTER if col_align == "center" else PP_ALIGN.RIGHT)
            r = p.add_run()
            r.text = str(text)
            r.font.name = self.vs.fonts.body
            r.font.size = Pt(hdr_pt)
            r.font.bold = True
            r.font.color.rgb = _rgb(self.vs.palette.primary)

        # Optional cell-level Winner Highlighting (entity-locked pastel cell tint on winning metrics only!)
        # and optional entity-colored Col 0 row badges (`entity_rows: [0, 1, 2, 3]`)
        e_cols = self.vs.palette.get_entity_colors()
        e_tints = self.vs.palette.get_entity_tints()
        winner_map: Dict[Tuple[int, int], int] = {}
        for wc in (table_spec.get("winner_cells") or []):
            try:
                winner_map[(int(wc["row"]), int(wc["col"]))] = int(wc.get("entity", 0))
            except Exception:
                pass
        entity_rows: List[Optional[int]] = list(table_spec.get("entity_rows") or [])

        # Data rows
        for r_idx, row_vals in enumerate(rows):
            is_last = r_idx == len(rows) - 1
            is_hi = r_idx in highlight_rows
            is_se_row = bool(row_vals and str(row_vals[0]).strip() == "")
            row_ent = entity_rows[r_idx] if (r_idx < len(entity_rows) and entity_rows[r_idx] is not None) else None
            for c_idx, val in enumerate(row_vals):
                cell = tbl.cell(r_idx + 1, c_idx)
                win_ent = winner_map.get((r_idx, c_idx))
                if win_ent is not None:
                    cell_bg = e_tints[win_ent % len(e_tints)]
                elif c_idx == 0 and row_ent is not None:
                    cell_bg = e_tints[int(row_ent) % len(e_tints)]
                elif is_hi:
                    cell_bg = self.vs.palette.table_tint
                else:
                    cell_bg = None
                _set_cell_fill(cell, cell_bg)
                _set_cell_margins(
                    cell,
                    left_in=0.06 if (c_idx == 0 and cell_bg) else (0.0 if c_idx == 0 else 0.08),
                    right_in=0.06,
                    top_in=0.02 if is_se_row else 0.05,
                    bottom_in=0.05 if is_se_row else 0.04,
                )
                _set_cell_border(cell, "lnL", None, None)
                _set_cell_border(cell, "lnR", None, None)
                if r_idx == 0:
                    _set_cell_border(cell, "lnT", 0.75, self.vs.palette.primary)
                elif summary_divider_before is not None and r_idx == summary_divider_before:
                    _set_cell_border(cell, "lnT", 0.5, self.vs.palette.hairline)
                elif winner_map and r_idx > 0:
                    _set_cell_border(cell, "lnT", 0.5, self.vs.palette.hairline)
                else:
                    _set_cell_border(cell, "lnT", None, None)
                if is_last:
                    _set_cell_border(cell, "lnB", 1.5, self.vs.palette.primary)
                else:
                    _set_cell_border(cell, "lnB", None, None)

                p = cell.text_frame.paragraphs[0]
                col_align = alignments[c_idx] if c_idx < len(alignments) else ("left" if c_idx == 0 else "right")
                p.alignment = PP_ALIGN.LEFT if col_align == "left" else (PP_ALIGN.CENTER if col_align == "center" else PP_ALIGN.RIGHT)
                sval = str(val).strip()
                run_pt = cell_pt - (1.0 if is_se_row else 0.0)
                r = p.add_run()
                r.text = sval
                r.font.name = self.vs.fonts.body
                r.font.size = Pt(run_pt)
                r.font.bold = is_hi or (win_ent is not None) or (c_idx == 0 and row_ent is not None)
                if is_se_row:
                    r.font.color.rgb = _rgb(self.vs.palette.muted)
                elif c_idx == 0 and row_ent is not None:
                    r.font.color.rgb = _rgb(e_cols[int(row_ent) % len(e_cols)])
                elif win_ent is not None:
                    wc_col = e_cols[win_ent % len(e_cols)]
                    r.font.color.rgb = _rgb(self.vs.palette.accent if wc_col.upper() == self.vs.palette.accent.upper() else self.vs.palette.primary)
                elif is_hi and c_idx > 0:
                    r.font.color.rgb = _rgb(self.vs.palette.accent)
                else:
                    r.font.color.rgb = _rgb(self.vs.palette.ink)

                # Decimal-point & significance-star gutter lock: pad missing stars with invisible (<a:alpha val='0'/>) stars!
                if col_align == "right" and col_max_stars[c_idx] > 0 and sval:
                    m_st = star_re.match(sval)
                    cur_stars = len(m_st.group(2)) if m_st else 0
                    missing_stars = col_max_stars[c_idx] - cur_stars
                    if missing_stars > 0:
                        r_pad = p.add_run()
                        r_pad.text = "*" * missing_stars
                        r_pad.font.name = self.vs.fonts.body
                        r_pad.font.size = Pt(run_pt)
                        r_pad.font.bold = is_hi or (win_ent is not None)
                        bg_hex = cell_bg or self.vs.palette.paper
                        r_pad.font.color.rgb = _rgb(bg_hex)
                        rpr = r_pad._r.get_or_add_rPr()
                        sf = rpr.find(qn("a:solidFill"))
                        if sf is not None:
                            srgb = sf.find(qn("a:srgbClr"))
                            if srgb is not None:
                                alpha_el = etree.SubElement(srgb, qn("a:alpha"))
                                alpha_el.set("val", "0")

    def _resolve_figure(self, slide_data: Dict[str, Any], target_rect: Rect) -> Optional[Path]:
        if slide_data.get("figure_path"):
            p = Path(slide_data["figure_path"])
            if not p.is_absolute():
                p = (self.base_dir / p).resolve()
            if p.exists():
                if str(slide_data.get("figure_style") or "").lower() == "line_art":
                    self._asset_counter += 1
                    la_png = self._tmp_dir / f"lineart_{self._asset_counter:02d}.png"
                    return redraw_illustration_as_lineart(p, la_png, self.vs)
                return p
        if slide_data.get("chart_spec"):
            self._asset_counter += 1
            out_png = self._tmp_dir / f"chart_{self._asset_counter:02d}.png"
            return render_chart_from_spec(
                slide_data["chart_spec"], self.vs, target_rect.width, target_rect.height, out_png
            )
        return None

    # =========================================================================
    # THE 12 EDITORIAL ARCHETYPE RENDERERS
    # =========================================================================

    def _render_cover_editorial(self, slide, data: Dict[str, Any]) -> None:
        dark = bool(data.get("dark_canvas", False))
        has_photo = bool(data.get("backdrop_photo"))
        has_ph = (not has_photo) and bool(data.get("image_placeholder"))
        title_cols = 8 if (has_photo or has_ph) else 9
        sub_cols = 7 if (has_photo or has_ph) else 8
        rule_right_col = 8 if (has_photo or has_ph) else 12

        title_col_hex = (self.vs.palette.dark_ink or self.vs.palette.paper) if dark else self.vs.palette.primary
        accent_hex = (self.vs.palette.dark_accent or self.vs.palette.accent) if dark else self.vs.palette.accent
        sub_hex = (self.vs.palette.dark_accent or self.vs.palette.paper) if dark else self.vs.palette.muted
        meta_hex = (self.vs.palette.dark_ink or self.vs.palette.paper) if dark else self.vs.palette.muted
        hair_hex = (self.vs.palette.dark_accent or self.vs.palette.hairline) if dark else self.vs.palette.hairline

        # Optional top-left venue kicker
        kicker = (data.get("kicker") or "").strip()
        if kicker:
            self._add_textbox(
                slide,
                self.grid.cell(1, title_cols, 1, 1),
                kicker.upper(),
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["kicker"] + 0.5,
                bold=True,
                color_hex=accent_hex,
                tracking=130,
            )

        # Massive asymmetric Serif display title (Cols 1-8/9, Rows 2-4; right cols void or photo backdrop)
        self._add_textbox(
            slide,
            self.grid.cell(1, title_cols, 2, 3),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=float(data.get("title_size", TYPE_SCALE["cover_title"])),
            bold=True,
            color_hex=title_col_hex,
            line_spacing=1.08,
        )

        # Capitalized Subtitle Phrase (Cols 1-7/8, Row 5-6) — zero horizontal underline beneath title
        if data.get("subtitle"):
            self._add_textbox(
                slide,
                self.grid.cell(1, sub_cols, 5, 2),
                data["subtitle"],
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["cover_subtitle"],
                color_hex=sub_hex,
                line_spacing=1.25,
            )

        # Left lower rail: Author & Affiliation — bottom-locked to R8 baseline (matching right rail!)
        author_lines = data.get("meta_phrases") or ([data["author"]] if data.get("author") else [])
        if author_lines:
            self._add_phrase_list(
                slide,
                self.grid.cell(1, 6 if has_photo else 7, 7, 2),
                author_lines,
                font_size=12.0,
                color_hex=meta_hex if dark else None,
                space_after_pt=4.0,
                valign=MSO_ANCHOR.BOTTOM,
            )

        # Right lower rail: Venue / Date — bottom-locked cleanly to R8 (1-row tight box avoids false low-whitespace)
        venue_phrase = (data.get("meta_phrase") or data.get("venue") or "").strip()
        if venue_phrase and not has_photo:
            self._add_textbox(
                slide,
                self.grid.cell(9, 4, 8, 1),
                venue_phrase,
                font_family=self.vs.fonts.body,
                font_size=12.0,
                color_hex=meta_hex,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.BOTTOM,
                line_spacing=1.18,
            )
        elif venue_phrase and has_photo:
            self._add_textbox(
                slide,
                self.grid.cell(6, 3, 7, 2),
                venue_phrase,
                font_family=self.vs.fonts.body,
                font_size=11.0,
                color_hex=meta_hex,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.BOTTOM,
                line_spacing=1.18,
            )

        # Optional right-side dashed image slot aligned to R2 cover display title top (4:3 editorial ratio)
        if has_ph:
            ph_rows = 4 if venue_phrase else 5
            ph_tag = "C9 To C12, R2 To R5" if venue_phrase else "C9 To C12, R2 To R6"
            self._add_image_placeholder(
                slide,
                self.grid.cell(9, 4, 2, ph_rows),
                data["image_placeholder"],
                ph_tag,
            )

    def _render_section_monolith(self, slide, data: Dict[str, Any]) -> None:
        dark = bool(data.get("dark_canvas", False))
        title_hex = (self.vs.palette.dark_ink or self.vs.palette.paper) if dark else self.vs.palette.primary
        accent_hex = (self.vs.palette.dark_accent or self.vs.palette.accent) if dark else self.vs.palette.accent
        sub_hex = (self.vs.palette.dark_ink or self.vs.palette.paper) if dark else self.vs.palette.muted
        hair_hex = (self.vs.palette.dark_accent or self.vs.palette.hairline) if dark else self.vs.palette.hairline

        numeral = str(data.get("section_number", "01"))
        # Monumental Serif section numeral in Cols 1-3
        self._add_textbox(
            slide,
            self.grid.cell(1, 3, 2, 4),
            numeral,
            font_family=self.vs.fonts.display,
            font_size=TYPE_SCALE["monolith_numeral"],
            bold=False,
            color_hex=accent_hex,
            line_spacing=0.95,
        )

        # Single crisp vertical hairline between Col 3 and Col 4
        vx = self.grid.gutter_x(3)
        self._add_hairline(
            slide,
            vx,
            self.grid.row_top(2),
            vx,
            self.grid.row_bottom(6),
            pt_width=0.75,
            hex_color=hair_hex,
        )

        # Display Section Title Phrase in Cols 5-11 (or 5-8 if photo backdrop present)
        t_span = 4 if data.get("backdrop_photo") else 7
        self._add_textbox(
            slide,
            self.grid.cell(5, t_span, 2, 3),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=TYPE_SCALE["section_title"],
            bold=True,
            color_hex=title_hex,
            line_spacing=1.12,
        )

        if data.get("scope_bullets") and not dark:
            self._add_beamer_bullets(
                slide,
                self.grid.cell(5, t_span, 5, 3),
                data["scope_bullets"],
                font_size=TYPE_SCALE["body_l1"],
                space_after_pt=10.0,
            )

    def _render_thesis_asymmetric_split(self, slide, data: Dict[str, Any]) -> None:
        has_side_slot = bool(data.get("side_figure_path") or data.get("image_placeholder"))
        # Left editorial thesis rail (Cols 1-4; shrinks cleanly to R1..R3 when optional R4..R6 image slot is active)
        self._add_textbox(
            slide,
            self.grid.cell(1, 4, 1, 3 if has_side_slot else 4),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=TYPE_SCALE["rail_title"],
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.15,
        )

        if has_side_slot:
            self._place_side_media_or_placeholder(
                slide, data, self.grid.cell(1, 4, 4, 3), "C1 To C4, R4 To R6"
            )

        # Optional concise metadata phrase(s) bottom-anchored cleanly onto R8 baseline in left rail
        meta_row_start, meta_row_span = (7, 2) if has_side_slot else (6, 3)
        if data.get("meta_phrases"):
            self._add_phrase_list(
                slide,
                self.grid.cell(1, 4, meta_row_start, meta_row_span),
                data["meta_phrases"],
                font_size=11.5,
                space_after_pt=5.0,
                valign=MSO_ANCHOR.BOTTOM,
            )
        elif data.get("meta_phrase"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 4, meta_row_start, meta_row_span),
                data["meta_phrase"],
                font_family=self.vs.fonts.body,
                font_size=11.5,
                color_hex=self.vs.palette.muted,
                valign=MSO_ANCHOR.BOTTOM,
                line_spacing=1.22,
            )

        # Open Col 5 negative-space channel separates Left (C1-4) from Right (C6-12) without a vertical wall line!
        # Right wide analytical canvas (Cols 6-12 — leaving Col 5 as breathing space)
        if data.get("right_title"):
            hdr_paras = [
                {
                    "text": str(data["right_title"]),
                    "font_family": self.vs.fonts.body,
                    "font_size": TYPE_SCALE["side_heading"],
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "space_after": 2.0 if data.get("right_subtitle") else 0.0,
                    "line_spacing": 1.06,
                }
            ]
            if data.get("right_subtitle"):
                hdr_paras.append(
                    {
                        "text": str(data["right_subtitle"]).upper(),
                        "font_family": self.vs.fonts.body,
                        "font_size": TYPE_SCALE["side_subheading"],
                        "bold": True,
                        "color_hex": self.vs.palette.accent,
                        "tracking": 60,
                        "line_spacing": 1.06,
                    }
                )
            # Subtle 0.08 in optical cap-line pad aligns 18pt Sans header flush with 29pt Serif left rail title
            self._add_rich_cell_textbox(
                slide, self.grid.cell(6, 7, 1, 1), hdr_paras, valign=MSO_ANCHOR.TOP, margin_top_in=0.08
            )
            bullet_rect = self.grid.cell(6, 7, 2, 7)
        else:
            bullet_rect = self.grid.cell(6, 7, 1, 8)

        self._add_beamer_bullets(
            slide,
            bullet_rect,
            data.get("bullets") or [],
            font_size=TYPE_SCALE["body_l1"],
            space_after_pt=11.0,
        )

    def _render_empirical_figure_dominant(self, slide, data: Dict[str, Any]) -> None:
        mirror = bool(data.get("mirror", False))
        t_rows, content_top_y = self._place_content_title(
            slide, data["title"], col_span=12, max_pt=30.0, min_1line_pt=24.5, two_line_pt=26.5
        )
        b_row = 1 + t_rows
        content_bot_y = self.grid.row_bottom(8)
        content_h = content_bot_y - content_top_y

        has_side_rail = bool(data.get("side_blocks") or data.get("bullets") or data.get("kpi_value"))
        # Two-gutter breathing channel (2 * col_gutter = 0.40 in) between figure (C1..C8) and side rail (C9..C12)
        if not has_side_rail:
            fig_rect = Rect(self.grid.col_left(1), content_top_y, self.grid.span_width(12), content_h, label="figure_main")
            side_col = 9
            side_w = self.grid.span_width(4)
        elif not mirror:
            fig_rect = Rect(
                self.grid.col_left(1),
                content_top_y,
                self.grid.span_width(8) - self.grid.spec.col_gutter,
                content_h,
                label="figure_main",
            )
            side_col = 9
            side_w = self.grid.span_width(4)
        else:
            fig_rect = Rect(
                self.grid.col_left(5),
                content_top_y,
                self.grid.span_width(8),
                content_h,
                label="figure_main",
            )
            side_col = 1
            side_w = self.grid.span_width(4) - self.grid.spec.col_gutter

        fig_path = self._resolve_figure(data, fig_rect)
        if fig_path is not None:
            pic = slide.shapes.add_picture(
                str(fig_path),
                Inches(fig_rect.left),
                Inches(fig_rect.top),
                width=Inches(fig_rect.width),
                height=Inches(fig_rect.height),
            )
            _disable_shadow(pic)
            _set_picture_alt_text(pic, _infer_figure_alt_text(data))
        elif data.get("image_placeholder"):
            fig_tag = "C1 To C12, R2.5 To R8" if not has_side_rail else ("C5 To C12, R2.5 To R8" if mirror else "C1 To C8, R2.5 To R8")
            self._add_image_placeholder(slide, fig_rect, data["image_placeholder"], fig_tag)

        if not has_side_rail:
            return

        # Structured open-typography side blocks — equal bands starting at R2 50% (R2.5 / R4.5 / R6.5)!
        side_blocks: List[Dict[str, Any]] = data.get("side_blocks") or []
        if side_blocks:
            n_b = max(1, min(3, len(side_blocks)))
            rg = self.grid.spec.row_gutter
            if t_rows == 1:
                band_rects = {
                    1: [Rect(self.grid.col_left(side_col), self.grid.row_mid(2), side_w, content_h)],
                    2: [
                        Rect(self.grid.col_left(side_col), self.grid.row_mid(2), side_w, self.grid.row_mid(5) - self.grid.row_mid(2) - rg),
                        Rect(self.grid.col_left(side_col), self.grid.row_mid(5), side_w, content_bot_y - self.grid.row_mid(5)),
                    ],
                    3: [
                        Rect(self.grid.col_left(side_col), self.grid.row_mid(2), side_w, self.grid.row_mid(4) - self.grid.row_mid(2) - rg),
                        Rect(self.grid.col_left(side_col), self.grid.row_mid(4), side_w, self.grid.row_mid(6) - self.grid.row_mid(4) - rg),
                        Rect(self.grid.col_left(side_col), self.grid.row_mid(6), side_w, self.grid.row_mid(8) - self.grid.row_mid(6) - rg),
                    ],
                }[n_b]
            else:
                blk_bands = {1: [(3, 6)], 2: [(3, 3), (6, 3)], 3: [(3, 2), (5, 2), (7, 2)]}[n_b]
                band_rects = [
                    Rect(self.grid.col_left(side_col), self.grid.row_top(rs), side_w, self.grid.span_height(rspan))
                    for rs, rspan in blk_bands
                ]
            for idx, (blk, b_rect) in enumerate(zip(side_blocks[:n_b], band_rects)):
                if idx > 0:
                    hy = b_rect.top - rg * 0.5
                    self._add_hairline(
                        slide,
                        b_rect.left,
                        hy,
                        b_rect.right,
                        hy,
                        0.5,
                        self.vs.palette.hairline,
                    )
                head_paras = [
                    {
                        "text": str(blk.get("title", "")),
                        "font_family": self.vs.fonts.display,
                        "font_size": TYPE_SCALE["side_heading"],
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "space_after": 2.0,
                        "line_spacing": 1.06,
                    }
                ]
                if blk.get("subhead"):
                    head_paras.append(
                        {
                            "text": str(blk["subhead"]).upper(),
                            "font_family": self.vs.fonts.body,
                            "font_size": TYPE_SCALE["side_subheading"],
                            "bold": True,
                            "color_hex": self.vs.palette.accent,
                            "tracking": 60,
                            "space_after": 4.0,
                            "line_spacing": 1.06,
                        }
                    )
                if blk.get("text"):
                    head_paras.append(
                        {
                            "text": str(blk["text"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": TYPE_SCALE["side_body"],
                            "bold": False,
                            "color_hex": self.vs.palette.ink,
                            "line_spacing": 1.16,
                        }
                    )
                self._add_rich_cell_textbox(
                    slide,
                    b_rect,
                    head_paras,
                    valign=MSO_ANCHOR.TOP,
                )
            return

        # Open 2-gutter whitespace separates figure from analytical rail (zero full-height cage lines)
        if data.get("kpi_value"):
            rg = self.grid.spec.row_gutter
            kpi_h = (self.grid.row_mid(4) - self.grid.row_mid(2) - rg) if t_rows == 1 else self.grid.span_height(2)
            kpi_paras = [
                {
                    "text": str(data["kpi_value"]),
                    "font_family": self.vs.fonts.display,
                    "font_size": 40.0,
                    "bold": True,
                    "color_hex": self.vs.palette.accent,
                    "space_after": 3.0,
                    "line_spacing": 1.0,
                }
            ]
            if data.get("kpi_label"):
                kpi_paras.append(
                    {
                        "text": str(data["kpi_label"]),
                        "font_family": self.vs.fonts.body,
                        "font_size": 13.5,
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "line_spacing": 1.12,
                    }
                )
            self._add_rich_cell_textbox(
                slide,
                Rect(self.grid.col_left(side_col), content_top_y, side_w, kpi_h),
                kpi_paras,
                valign=MSO_ANCHOR.TOP,
            )
            bu_top = self.grid.row_mid(4) if t_rows == 1 else self.grid.row_top(b_row + 2)
            side_bullet_rect = Rect(self.grid.col_left(side_col), bu_top, side_w, content_bot_y - bu_top)
        elif data.get("right_title") or data.get("right_subtitle"):
            hdr_paras = []
            if data.get("right_title"):
                hdr_paras.append(
                    {
                        "text": str(data["right_title"]),
                        "font_family": self.vs.fonts.display,
                        "font_size": TYPE_SCALE["side_heading"],
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "space_after": 5.0 if data.get("right_subtitle") else 0.0,
                        "line_spacing": 1.06,
                    }
                )
            if data.get("right_subtitle"):
                hdr_paras.append(
                    {
                        "text": str(data["right_subtitle"]).upper(),
                        "font_family": self.vs.fonts.body,
                        "font_size": TYPE_SCALE["side_subheading"],
                        "bold": True,
                        "color_hex": self.vs.palette.accent,
                        "tracking": 60,
                        "line_spacing": 1.06,
                    }
                )
            bu_top = self.grid.row_top(4) if t_rows == 1 else self.grid.row_top(b_row + 1)
            hdr_h = max(0.44, bu_top - content_top_y - self.grid.spec.row_gutter)
            self._add_rich_cell_textbox(
                slide,
                Rect(self.grid.col_left(side_col), content_top_y, side_w, hdr_h),
                hdr_paras,
                valign=MSO_ANCHOR.TOP,
            )
            side_bullet_rect = Rect(self.grid.col_left(side_col), bu_top, side_w, content_bot_y - bu_top)
        else:
            side_bullet_rect = Rect(self.grid.col_left(side_col), content_top_y, side_w, content_h)

        self._add_beamer_bullets(
            slide,
            side_bullet_rect,
            data.get("bullets") or [],
            font_size=TYPE_SCALE["body_compact"],
            sub_font_size=TYPE_SCALE["body_l2"],
            space_after_pt=9.0,
        )

    def _render_booktabs_table_spread(self, slide, data: Dict[str, Any]) -> None:
        t_rows, _ = self._place_content_title(
            slide,
            data["title"],
            col_span=12,
            max_pt=30.0,
            min_1line_pt=25.0,
            two_line_pt=26.5,
            meta_phrase=data.get("meta_phrase"),
            meta_cols=2,
        )
        b_row = 1 + t_rows

        table_spec = data["table"]
        side_metrics: List[Dict[str, Any]] = (data.get("side_metrics") or [])[:2]
        has_take = bool(data.get("takeaways"))
        has_note = bool((table_spec.get("note") or "").strip())
        rg = self.grid.spec.row_gutter

        if t_rows == 1:
            # Start true content cleanly at R2 50% midpoint (1.91 in); 2-gutter gap between table (C1..C8) and side_metrics (C9..C12)
            tbl_top = self.grid.row_mid(2)
            tbl_bot = (self.grid.row_mid(6) - rg) if (has_take or has_note) else self.grid.row_bottom(8)
            tbl_w = (self.grid.span_width(8) - self.grid.spec.col_gutter) if side_metrics else self.grid.span_width(12)
            table_rect = Rect(self.grid.col_left(1), tbl_top, tbl_w, tbl_bot - tbl_top, label="booktabs_table")
            note_rect = Rect(self.grid.col_left(1), self.grid.row_mid(6), tbl_w, 0.38 if has_take else self.grid.row_height)
            take_top = self.grid.row_top(7) if has_note else self.grid.row_mid(6)
            take_rect = Rect(self.grid.col_left(1), take_top, self.grid.span_width(12 if side_metrics else 10), self.grid.row_bottom(8) - take_top)
            sm_rects = [
                Rect(self.grid.col_left(9), self.grid.row_mid(2), self.grid.span_width(4), self.grid.row_mid(4) - self.grid.row_mid(2) - rg),
                Rect(self.grid.col_left(9), self.grid.row_mid(4), self.grid.span_width(4), tbl_bot - self.grid.row_mid(4)),
            ] if len(side_metrics) == 2 else [
                Rect(self.grid.col_left(9), tbl_top, self.grid.span_width(4), tbl_bot - tbl_top)
            ]
        else:
            tbl_span = 3 if (has_take and has_note) else (4 if (has_take or has_note) else 6)
            note_row = b_row + tbl_span
            take_row = note_row + (1 if has_note else 0)
            take_span = max(1, 9 - take_row)
            tbl_w = (self.grid.span_width(8) - self.grid.spec.col_gutter) if side_metrics else self.grid.span_width(12)
            table_rect = Rect(self.grid.col_left(1), self.grid.row_top(b_row), tbl_w, self.grid.span_height(tbl_span), label="booktabs_table")
            note_rect = Rect(self.grid.col_left(1), self.grid.row_top(note_row), tbl_w, self.grid.row_height)
            take_rect = self.grid.cell(1, 12 if side_metrics else 10, take_row, take_span) if take_row <= 8 else None
            sm_rects = [
                self.grid.cell(9, 4, b_row, 2),
                self.grid.cell(9, 4, b_row + 2, 2),
            ] if len(side_metrics) == 2 else [self.grid.cell(9, 4, b_row, tbl_span)]

        self._add_booktabs_table(slide, table_rect, table_spec)

        # Optional 1-2 focal KPI side callouts (C9..C12) strictly envelope-locked to [table_rect.top, table_rect.bottom]!
        if side_metrics:
            for idx, (sm, s_rect) in enumerate(zip(side_metrics, sm_rects)):
                if idx > 0:
                    hy = s_rect.top - rg * 0.5
                    self._add_hairline(
                        slide,
                        s_rect.left,
                        hy,
                        s_rect.right,
                        hy,
                        0.5,
                        self.vs.palette.hairline,
                    )
                self._add_rich_cell_textbox(
                    slide,
                    s_rect,
                    [
                        {
                            "text": str(sm.get("value", "")),
                            "font_family": self.vs.fonts.display,
                            "font_size": 38.0,
                            "bold": True,
                            "color_hex": self.vs.palette.primary if idx == 0 else self.vs.palette.accent,
                            "space_after": 8.0,
                            "line_spacing": 1.08,
                        },
                        {
                            "text": str(sm.get("label", "")),
                            "font_family": self.vs.fonts.body,
                            "font_size": 14.0,
                            "bold": False,
                            "color_hex": self.vs.palette.ink,
                            "line_spacing": 1.16,
                        },
                    ],
                    valign=MSO_ANCHOR.TOP,
                )

        if has_note:
            self._add_textbox(
                slide,
                note_rect,
                table_spec["note"].strip(),
                font_family=self.vs.fonts.body,
                font_size=10.5,
                italic=True,
                color_hex=self.vs.palette.muted,
                valign=MSO_ANCHOR.TOP,
            )

        if has_take and take_rect is not None:
            self._add_beamer_bullets(
                slide,
                take_rect,
                data["takeaways"],
                font_size=TYPE_SCALE["body_compact"],
                space_after_pt=6.0,
                top_pad_in=0.06,
            )

    def _render_equation_derivation(self, slide, data: Dict[str, Any]) -> None:
        # Slide Title Cols 1-10, Row 1 (auto-fit font so neutral Section: Topic titles never overflow R1)
        t_sz = 23.0 if self._title_row_span(data["title"], 10, TYPE_SCALE["slide_title"]) > 1 else TYPE_SCALE["slide_title"]
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            valign=MSO_ANCHOR.MIDDLE,
        )

        # Equation band (Cols 1-7, Rows 2-3): framed purely by whitespace (zero horizontal rule below title)
        eq_top = self.grid.row_top(2)
        eq_bot = self.grid.row_bottom(3)

        if data.get("equation_label"):
            self._add_textbox(
                slide,
                self.grid.cols_band(1, 7, eq_top + 0.07, 0.25, snap=False),
                data["equation_label"].upper(),
                font_family=self.vs.fonts.body,
                font_size=8.8,
                bold=True,
                color_hex=self.vs.palette.accent,
                tracking=100,
            )

        eq_rect = Rect(
            left=self.grid.col_left(1),
            top=eq_top + 0.34,
            width=self.grid.span_width(7),
            height=(eq_bot - eq_top) - 0.44,
            label="equation_main",
        )
        if data.get("equation_latex"):
            self._asset_counter += 1
            eq_png = self._tmp_dir / f"eq_{self._asset_counter:02d}.png"
            render_equation_png(data["equation_latex"], self.vs, eq_rect.width, eq_rect.height, eq_png)
            pic = slide.shapes.add_picture(
                str(eq_png),
                Inches(eq_rect.left),
                Inches(eq_rect.top),
                width=Inches(eq_rect.width),
                height=Inches(eq_rect.height),
            )
            _disable_shadow(pic)
            _set_picture_alt_text(
                pic,
                data.get("alt_text") or f"Mathematical equation: {str(data.get('equation_latex', '')).strip()}",
            )
        elif data.get("equation_text"):
            self._add_textbox(
                slide,
                eq_rect,
                data["equation_text"],
                font_family=self.vs.fonts.display,
                font_size=TYPE_SCALE["equation"],
                italic=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.MIDDLE,
            )

        # Variable definitions below equation (Cols 1-7, Rows 4-8)
        if data.get("left_title"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 7, 4, 1),
                data["left_title"],
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["column_header"],
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.BOTTOM,
            )
            not_rect = self.grid.cell(1, 7, 5, 4)
        else:
            not_rect = self.grid.cell(1, 7, 4, 5)
        self._add_beamer_bullets(
            slide,
            not_rect,
            data.get("notation_bullets") or [],
            font_size=TYPE_SCALE["body_compact"],
            space_after_pt=8.0,
        )

        # Right column: Identifying assumptions (Cols 8-12, Rows 2-8); open gutter separates without a vertical wall line
        if data.get("right_title"):
            self._add_textbox(
                slide,
                self.grid.cell(8, 5, 2, 1),
                data["right_title"],
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["column_header"],
                bold=True,
                color_hex=self.vs.palette.primary,
            )
            assump_rect = self.grid.cell(8, 5, 3, 6)
        else:
            assump_rect = self.grid.cell(8, 5, 2, 7)
        self._add_beamer_bullets(
            slide,
            assump_rect,
            data.get("assumptions") or [],
            font_size=TYPE_SCALE["body_compact"],
            space_after_pt=10.0,
        )

    def _render_two_column_contrast(self, slide, data: Dict[str, Any]) -> None:
        t_rows, content_top_y = self._place_content_title(slide, data["title"], col_span=12, max_pt=30.0)
        b_row = 1 + t_rows
        has_sub = bool(data.get("left_subtitle") or data.get("right_subtitle"))
        bot_y = self.grid.row_bottom(8)
        framed = self._is_framed(data, default=False)

        if framed:
            col_top = content_top_y if t_rows == 1 else self.grid.row_top(b_row)
            max_col_h = bot_y - col_top
            bar_h = 0.46
            # Content-hugging synchronized box height — eliminates awkward hollow dead air at bottom of boxes!
            w_l = self.grid.span_width(5)
            w_r = self.grid.span_width(6)
            est_l = self._estimate_bullets_height_in(data.get("left_bullets") or [], max(1.0, w_l - 0.32), TYPE_SCALE["body_compact"], TYPE_SCALE["body_l2"], 10.0, 6.0, 1.22, 0.04)
            est_r = self._estimate_bullets_height_in(data.get("right_bullets") or [], max(1.0, w_r - 0.32), TYPE_SCALE["body_compact"], TYPE_SCALE["body_l2"], 10.0, 6.0, 1.22, 0.04)
            tight_h = min(max_col_h, max(2.15, max(est_l, est_r) + bar_h + 0.50))
            for cs, sp, title_k, def_t, sub_k, bu_k, is_focal in (
                (1, 5, "left_title", "Prior Literature", "left_subtitle", "left_bullets", False),
                (7, 6, "right_title", "This Study", "right_subtitle", "right_bullets", True),
            ):
                box_r = Rect(self.grid.col_left(cs), col_top, self.grid.span_width(sp), tight_h)
                col_hex = self.vs.palette.accent if is_focal else self.vs.palette.primary
                self._add_outlined_frame(slide, box_r, border_hex=col_hex, width_pt=1.05 if is_focal else 0.90)
                t_str = str(data.get(title_k, def_t))
                if data.get(sub_k):
                    sub_s = str(data[sub_k])
                    is_cjk_t = any("\u4e00" <= ch <= "\u9fff" for ch in t_str + sub_s)
                    t_str = f"{t_str}（{sub_s}）" if is_cjk_t else f"{t_str}  ({sub_s})"
                self._add_solid_bar(
                    slide,
                    Rect(box_r.left, box_r.top, box_r.width, bar_h),
                    t_str,
                    fill_hex=col_hex,
                    text_hex=self.vs.palette.paper,
                    font_size=14.5,
                    bold=True,
                    pad_x_in=0.16,
                )
                self._add_beamer_bullets(
                    slide,
                    Rect(box_r.left, box_r.top + bar_h + 0.12, box_r.width, max(1.0, box_r.height - bar_h - 0.22)),
                    data.get(bu_k) or [],
                    font_size=TYPE_SCALE["body_compact"],
                    space_after_pt=10.0,
                    top_pad_in=0.04,
                    pad_x_in=0.16,
                )
            return

        if t_rows == 1:
            hdr_top = content_top_y  # R2.5 (1.9115 in) — generous air below R1 centered title
            bu_top = self.grid.row_mid(3) if has_sub else self.grid.row_top(3)
            hdr_h = bu_top - hdr_top
        else:
            hdr_top = self.grid.row_top(b_row)
            bu_top = self.grid.row_top(b_row + 1)
            hdr_h = self.grid.row_height
        bu_h = bot_y - bu_top

        # Asymmetric 5 : 6 open split (Cols 1-5 vs Cols 7-12; Col 6 is open breath — zero vertical wall line)
        l_paras = [
            {
                "text": data.get("left_title", "Prior Literature"),
                "font_family": self.vs.fonts.body,
                "font_size": TYPE_SCALE["side_heading"],
                "bold": True,
                "color_hex": self.vs.palette.muted,
                "space_after": 3.0 if data.get("left_subtitle") else 0.0,
                "line_spacing": 1.06,
            }
        ]
        if data.get("left_subtitle"):
            l_paras.append(
                {
                    "text": str(data["left_subtitle"]).upper(),
                    "font_family": self.vs.fonts.body,
                    "font_size": TYPE_SCALE["side_subheading"],
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "tracking": 60,
                    "line_spacing": 1.06,
                }
            )
        self._add_rich_cell_textbox(
            slide,
            Rect(self.grid.col_left(1), hdr_top, self.grid.span_width(5), hdr_h),
            l_paras,
            valign=MSO_ANCHOR.TOP,
            margin_top_in=0.0,
        )
        self._add_beamer_bullets(
            slide,
            Rect(self.grid.col_left(1), bu_top, self.grid.span_width(5), bu_h),
            data.get("left_bullets") or [],
            font_size=TYPE_SCALE["body_compact"],
            space_after_pt=10.0,
            top_pad_in=0.04 if not has_sub else 0.0,
        )

        # Right focal column header + bullets share EXACT same hdr_top, bu_top, and body font size!
        r_paras = [
            {
                "text": data.get("right_title", "This Study"),
                "font_family": self.vs.fonts.body,
                "font_size": TYPE_SCALE["side_heading"],
                "bold": True,
                "color_hex": self.vs.palette.accent,
                "space_after": 3.0 if data.get("right_subtitle") else 0.0,
                "line_spacing": 1.06,
            }
        ]
        if data.get("right_subtitle"):
            r_paras.append(
                {
                    "text": str(data["right_subtitle"]).upper(),
                    "font_family": self.vs.fonts.body,
                    "font_size": TYPE_SCALE["side_subheading"],
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "tracking": 60,
                    "line_spacing": 1.06,
                }
            )
        self._add_rich_cell_textbox(
            slide,
            Rect(self.grid.col_left(7), hdr_top, self.grid.span_width(6), hdr_h),
            r_paras,
            valign=MSO_ANCHOR.TOP,
            margin_top_in=0.0,
        )
        self._add_beamer_bullets(
            slide,
            Rect(self.grid.col_left(7), bu_top, self.grid.span_width(6), bu_h),
            data.get("right_bullets") or [],
            font_size=TYPE_SCALE["body_compact"],
            space_after_pt=10.0,
            top_pad_in=0.04 if not has_sub else 0.0,
        )

    def _render_horizontal_ledger(self, slide, data: Dict[str, Any]) -> None:
        rows: List[Dict[str, Any]] = data.get("rows") or []
        n = max(1, min(4, len(rows)))
        t_rows, _ = self._place_content_title(
            slide,
            data["title"],
            col_span=12,
            max_pt=30.0,
            meta_phrase=data.get("meta_phrase"),
            meta_cols=3,
        )
        rg = self.grid.spec.row_gutter

        # Equal-pitch 2D grid row bands starting cleanly at R2.5 (1-line title) or R3 (2-line title)
        if t_rows == 1 and n <= 3:
            if n == 1:
                bands = [(self.grid.row_mid(2), self.grid.row_bottom(8) - self.grid.row_mid(2), None)]
                closing_y = self.grid.row_bottom(8)
            elif n == 2:
                y0, y1 = self.grid.row_mid(2), self.grid.row_mid(5)
                bands = [
                    (y0, y1 - y0 - rg, None),
                    (y1, self.grid.row_bottom(8) - y1, y1 - rg * 0.5),
                ]
                closing_y = self.grid.row_bottom(8)
            else:
                # 3 perfectly equal 2-row pitch bands (1.3875 in each): R2.5, R4.5, R6.5!
                y0, y1, y2 = self.grid.row_mid(2), self.grid.row_mid(4), self.grid.row_mid(6)
                band_h = y1 - y0 - rg
                bands = [
                    (y0, band_h, None),
                    (y1, band_h, y1 - rg * 0.5),
                    (y2, band_h, y2 - rg * 0.5),
                ]
                closing_y = y2 + band_h + rg * 0.5
        else:
            band_map = {
                1: [(3, 6)],
                2: [(3, 3), (6, 3)],
                3: [(3, 2), (5, 2), (7, 2)],
                4: [(2, 2), (4, 2), (6, 2), (8, 1)] if t_rows == 1 else [(3, 2), (5, 1), (6, 1), (7, 2)],
            }[n]
            bands = [
                (
                    self.grid.row_top(rs),
                    self.grid.span_height(rsp),
                    self.grid.gutter_y(rs - 1) if idx > 0 else None,
                )
                for idx, (rs, rsp) in enumerate(band_map)
            ]
            closing_y = self.grid.row_bottom(8)

        for idx, (row, (by, bh, rule_y)) in enumerate(zip(rows[:n], bands)):
            if rule_y is not None:
                self._add_hairline(
                    slide,
                    self.grid.col_left(1),
                    rule_y,
                    self.grid.col_right(12),
                    rule_y,
                    pt_width=0.5,
                    hex_color=self.vs.palette.hairline,
                )

            # TOP-align all 3 columns onto ONE razor-straight horizontal baseline (optical cap-height matched!)
            top_pad = 0.14 if n <= 3 else 0.08
            idx_pad = max(0.02, top_pad - 0.09)
            index_str = str(row.get("index", f"{idx + 1:02d}"))
            self._add_textbox(
                slide,
                Rect(self.grid.col_left(1), by, self.grid.span_width(1), bh),
                index_str,
                font_family=self.vs.fonts.display,
                font_size=TYPE_SCALE["ledger_index"] if n <= 3 else 20.0,
                bold=False,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=idx_pad,
            )
            self._add_textbox(
                slide,
                Rect(self.grid.col_left(2), by, self.grid.span_width(3), bh),
                row.get("label", ""),
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["ledger_label"] if n <= 3 else 15.0,
                bold=True,
                color_hex=self.vs.palette.primary,
                line_spacing=1.18,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=top_pad,
            )
            row_bullets = row.get("bullets") or ([{"text": row["text"]}] if row.get("text") else [])
            self._add_beamer_bullets(
                slide,
                Rect(self.grid.col_left(5), by, self.grid.span_width(8), bh),
                row_bullets,
                font_size=TYPE_SCALE["body_l1"] if n <= 3 else 14.5,
                space_after_pt=7.0,
                top_pad_in=top_pad,
            )

        self._add_hairline(
            slide,
            self.grid.col_left(1),
            closing_y,
            self.grid.col_right(12),
            closing_y,
            pt_width=1.0,
            hex_color=self.vs.palette.primary,
        )

    def _render_kpi_metric_lead(self, slide, data: Dict[str, Any]) -> None:
        t_rows, content_top_y = self._place_content_title(slide, data["title"], col_span=12, max_pt=30.0)
        b_row = 1 + t_rows
        rg = self.grid.spec.row_gutter
        bot_y = self.grid.row_bottom(8)

        metrics: List[Dict[str, Any]] = data.get("metrics") or []
        # Cap hero display callouts at <= 2 (ban 3-4 stacked AI dashboard stat dumps) and omit inter-KPI cage lines!
        n_m = max(1, min(2, len(metrics)))
        if t_rows == 1:
            m_rects = (
                [Rect(self.grid.col_left(1), content_top_y, self.grid.span_width(5), bot_y - content_top_y)]
                if n_m == 1
                else [
                    Rect(self.grid.col_left(1), self.grid.row_mid(2), self.grid.span_width(5), self.grid.row_mid(5) - self.grid.row_mid(2) - rg),
                    Rect(self.grid.col_left(1), self.grid.row_mid(5), self.grid.span_width(5), bot_y - self.grid.row_mid(5)),
                ]
            )
        else:
            m_bands = {1: [(3, 6)], 2: [(3, 3), (6, 3)]}[n_m]
            m_rects = [self.grid.cell(1, 5, rs, rsp) for rs, rsp in m_bands]

        for idx, (m, m_rect) in enumerate(zip(metrics[:n_m], m_rects)):
            m_paras = [
                {
                    "text": str(m.get("value", "")),
                    "font_family": self.vs.fonts.display,
                    "font_size": 46.0 if n_m == 1 else 42.0,
                    "bold": True,
                    "color_hex": self.vs.palette.accent if idx == 0 else self.vs.palette.primary,
                    "line_spacing": 1.0,
                    "space_after": 6.0,
                },
                {
                    "text": m.get("label", ""),
                    "font_family": self.vs.fonts.body,
                    "font_size": 15.5,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "line_spacing": 1.15,
                    "space_after": 4.0 if m.get("note") else 0.0,
                },
            ]
            if m.get("note"):
                m_paras.append(
                    {
                        "text": m["note"],
                        "font_family": self.vs.fonts.body,
                        "font_size": 12.5,
                        "color_hex": self.vs.palette.muted,
                        "line_spacing": 1.18,
                    }
                )
            self._add_rich_cell_textbox(slide, m_rect, m_paras, valign=MSO_ANCHOR.TOP, margin_top_in=0.0)

        if data.get("right_title"):
            hdr_top = content_top_y if t_rows == 1 else self.grid.row_top(b_row)
            bu_top = self.grid.row_top(3) if t_rows == 1 else self.grid.row_top(b_row + 1)
            self._add_textbox(
                slide,
                Rect(self.grid.col_left(7), hdr_top, self.grid.span_width(6), bu_top - hdr_top),
                data["right_title"],
                font_family=self.vs.fonts.body,
                font_size=TYPE_SCALE["column_header"],
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.TOP,
            )
            b_rect = Rect(self.grid.col_left(7), bu_top, self.grid.span_width(6), bot_y - bu_top)
        else:
            b_rect = Rect(self.grid.col_left(7), content_top_y, self.grid.span_width(6), bot_y - content_top_y)

        self._add_beamer_bullets(
            slide, b_rect, data.get("bullets") or [], font_size=TYPE_SCALE["body_l1"], space_after_pt=11.0
        )

    def _render_matrix_framework(self, slide, data: Dict[str, Any]) -> None:
        t_rows, _ = self._place_content_title(slide, data["title"], col_span=12, max_pt=30.0)
        if data.get("x_axis_label"):
            x_lbl_rect = (
                Rect(self.grid.col_left(2), self.grid.row_mid(2), self.grid.span_width(11), self.grid.row_top(3) - self.grid.row_mid(2))
                if t_rows == 1
                else self.grid.cell(2, 11, 2, 1)
            )
            self._add_textbox(
                slide,
                x_lbl_rect,
                data["x_axis_label"].upper(),
                font_family=self.vs.fonts.body,
                font_size=12.0,
                bold=True,
                color_hex=self.vs.palette.muted,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
                tracking=90,
            )
        if data.get("y_axis_label"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 1, 3, 6),
                data["y_axis_label"],
                font_family=self.vs.fonts.body,
                font_size=10.5,
                bold=True,
                color_hex=self.vs.palette.muted,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.MIDDLE,
                line_spacing=1.22,
            )

        # Intersecting 2D grid crosshair: vertical at Col 7 midpoint, horizontal at gutter_y(5)
        cx = self.grid.col_left(7) + self.grid.col_width * 0.5
        cy = self.grid.gutter_y(5)
        self._add_hairline(slide, cx, self.grid.row_top(3), cx, self.grid.row_bottom(8), 0.75, self.vs.palette.primary)
        self._add_hairline(slide, self.grid.col_left(2), cy, self.grid.col_right(12), cy, 0.75, self.vs.palette.primary)

        # Four open quadrants with 100% symmetric spacing around the crosshair: (C2-6 | C8-12) x (R3-5 | R6-8)
        quad_cells = [(2, 5, 3), (8, 5, 3), (2, 5, 6), (8, 5, 6)]
        quads = data.get("quadrants") or []
        q_w_pt = self.grid.span_width(5) * 72.0
        any_2line_q = any(
            sum(1.02 if "\u4e00" <= ch <= "\u9fff" else 0.55 for ch in str(q.get("title", ""))) * 16.5 > q_w_pt
            for q in quads[:4]
        )
        for q, (cs, sp, rs) in zip(quads[:4], quad_cells):
            is_focal = bool(q.get("focal", False))
            q_top = self.grid.row_top(rs)
            q_bot = self.grid.row_bottom(rs + 2)
            if any_2line_q:
                hdr_rect = self.grid.cell(cs, sp, rs, 1)
                bu_rect = self.grid.cell(cs, sp, rs + 1, 2)
                bu_pad = 0.04
            else:
                # Top-half heading (row_top -> row_mid) + bottom-aligned bullets starting at row_mid (0.00 overlap, 100% symmetric!)
                mid_y = self.grid.row_mid(rs)
                hdr_rect = Rect(self.grid.col_left(cs), q_top, self.grid.span_width(sp), mid_y - q_top)
                bu_rect = Rect(self.grid.col_left(cs), mid_y, self.grid.span_width(sp), q_bot - mid_y)
                bu_pad = 0.14
            self._add_textbox(
                slide,
                hdr_rect,
                q.get("title", ""),
                font_family=self.vs.fonts.body,
                font_size=16.5,
                bold=True,
                color_hex=self.vs.palette.accent if is_focal else self.vs.palette.primary,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.08,
            )
            q_bullets = q.get("bullets") or ([{"text": q["text"]}] if q.get("text") else [])
            self._add_beamer_bullets(
                slide,
                bu_rect,
                q_bullets,
                font_size=14.5,
                space_after_pt=6.0,
                top_pad_in=bu_pad,
            )

    def _render_timeline_process(self, slide, data: Dict[str, Any]) -> None:
        self._place_content_title(slide, data["title"], col_span=12, max_pt=30.0)

        milestones: List[Dict[str, Any]] = data.get("milestones") or []
        n = max(1, min(4, len(milestones)))
        axis_y = self.grid.gutter_y(3)
        self._add_hairline(slide, self.grid.col_left(1), axis_y, self.grid.col_right(12), axis_y, 1.25, self.vs.palette.primary)

        col_spans = {1: [(1, 12)], 2: [(1, 6), (7, 6)], 3: [(1, 4), (5, 4), (9, 4)], 4: [(1, 3), (4, 3), (7, 3), (10, 3)]}[n]

        for step, (c_start, c_span) in zip(milestones[:n], col_spans):
            x_tick = self.grid.col_left(c_start)
            is_focal = bool(step.get("focal", False))
            tick_color = self.vs.palette.accent if is_focal else self.vs.palette.primary
            self._add_hairline(slide, x_tick, axis_y - 0.08, x_tick, axis_y + 0.08, 2.0 if is_focal else 1.25, tick_color)

            hdr_paras: List[Dict[str, Any]] = []
            if step.get("period"):
                hdr_paras.append(
                    {
                        "text": step["period"].upper(),
                        "font_family": self.vs.fonts.body,
                        "font_size": 10.0,
                        "bold": True,
                        "color_hex": tick_color,
                        "tracking": 90,
                        "space_after": 5.0,
                        "line_spacing": 1.06,
                    }
                )
            hdr_paras.append(
                {
                    "text": step.get("title", ""),
                    "font_family": self.vs.fonts.body,
                    "font_size": 13.8,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "line_spacing": 1.14,
                }
            )
            # Unified period + title block sitting cleanly 0.14 in ABOVE the timeline tick marks!
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(c_start, c_span, 2, 2),
                hdr_paras,
                valign=MSO_ANCHOR.BOTTOM,
                margin_top_in=0.0,
                margin_bottom_in=0.14,
            )
            s_bullets = step.get("bullets") or ([{"text": step["text"]}] if step.get("text") else [])
            self._add_beamer_bullets(
                slide,
                self.grid.cell(c_start, c_span, 4, 5),
                s_bullets,
                font_size=14.5 if n == 4 else TYPE_SCALE["body_compact"],
                space_after_pt=7.0,
                top_pad_in=0.12,
            )

    def _render_conclusion_synthesis(self, slide, data: Dict[str, Any]) -> None:
        # Unified R1-centered 1-line title + R2.5 content start (zero jump vs. preceding slides!)
        t_rows, content_top_y = self._place_content_title(slide, data["title"], col_span=12, max_pt=30.0)
        bot_y = self.grid.row_bottom(8)

        # Left wide editorial takeaways (Cols 1-7, R2.5..R8 when 1-line title, else R3..R8)
        self._add_beamer_bullets(
            slide,
            Rect(self.grid.col_left(1), content_top_y, self.grid.span_width(7), bot_y - content_top_y),
            data.get("takeaways") or data.get("bullets") or [],
            font_size=TYPE_SCALE["body_l1"],
            space_after_pt=12.0,
        )

        # Right rail (Cols 9-12): optional upper image/placeholder (R2.5..R5) + bottom-locked metadata (R6..R8 or R5..R8)
        has_side_slot = bool(data.get("side_figure_path") or data.get("image_placeholder"))
        r_heading = (data.get("right_title") or data.get("contact_heading") or "").strip()
        r_lines = list(data.get("meta_phrases") or data.get("contact_lines") or [])
        if has_side_slot:
            slot_bot = self.grid.row_bottom(5) if (r_heading or r_lines) else bot_y
            slot_rect = Rect(
                self.grid.col_left(9),
                content_top_y,
                self.grid.span_width(4),
                slot_bot - content_top_y,
                label="conclusion_side_slot",
            )
            slot_tag = "C9 To C12, R2.5 To R5" if (r_heading or r_lines) else "C9 To C12, R2.5 To R8"
            self._place_side_media_or_placeholder(slide, data, slot_rect, slot_tag)

        if r_heading or r_lines:
            rail_paras: List[Dict[str, Any]] = []
            if r_heading:
                rail_paras.append(
                    {
                        "text": r_heading,
                        "font_family": self.vs.fonts.body,
                        "font_size": 14.0,
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "space_after": 8.0 if r_lines else 0.0,
                        "line_spacing": 1.12,
                    }
                )
            for idx, line in enumerate(r_lines):
                rail_paras.append(
                    {
                        "text": str(line),
                        "font_family": self.vs.fonts.body,
                        "font_size": 12.0,
                        "bold": False,
                        "color_hex": self.vs.palette.muted,
                        "space_after": 0.0 if idx == len(r_lines) - 1 else 5.0,
                        "line_spacing": 1.20,
                    }
                )
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(9, 4, 6 if has_side_slot else 5, 3 if has_side_slot else 4),
                rail_paras,
                valign=MSO_ANCHOR.BOTTOM,
                margin_top_in=0.0,
                margin_bottom_in=0.0,
            )

    # =========================================================================
    # PROJECT MANAGEMENT GRID ARCHETYPES (13-17: GANTT, WBS, CPM, RACI, STAGE-GATE)
    # =========================================================================

    def _add_data_bar(self, slide, left: float, top: float, width: float, height: float, hex_color: str) -> None:
        """Draw a razor-flat quantitative Gantt duration bar (zero rounded corners, zero shadows, zero text)."""
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(max(0.06, width)), Inches(height)
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = _rgb(hex_color)
        bar.line.fill.background()
        _disable_shadow(bar)

    def _render_gantt_roadmap(self, slide, data: Dict[str, Any]) -> None:
        """
        True 2D Grid Gantt Roadmap:
        - Title strictly R1 (C1-9) + Meta (C10-12)
        - Period Header strictly R2 (C1-4 Stub | C5-12 Q1..Q8 locked 1-to-1 to columns)
        - Task Matrix strictly R3..R6 (with takeaways on R7-8) or R3..R8 (no takeaways)
        """
        title_text = data["title"]
        t_sz = 21.0 if self._title_row_span(title_text, 9, 25.5) > 1 else 25.5
        self._add_textbox(
            slide,
            self.grid.cell(1, 9, 1, 1),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
            valign=MSO_ANCHOR.MIDDLE,
        )
        if data.get("meta_phrase"):
            self._add_textbox(
                slide,
                self.grid.cell(10, 3, 1, 1),
                data["meta_phrase"],
                font_family=self.vs.fonts.body,
                font_size=10.5,
                color_hex=self.vs.palette.muted,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.BOTTOM,
            )

        periods: List[str] = data.get("periods") or ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]
        tasks: List[Dict[str, Any]] = data.get("tasks") or []
        n_p = max(1, len(periods))
        n_t = max(1, len(tasks))

        has_takeaways = bool(data.get("takeaways"))
        # Period Header strictly locked to R2; Task Rows strictly span R3..R6 (4 rows) or R3..R7 (5 rows)
        hdr_rect = self.grid.cell(1, 12, 2, 1)
        top_y = hdr_rect.top
        rows_top = self.grid.row_top(3)
        mat_end_row = 6 if has_takeaways else 8
        bot_y = self.grid.row_bottom(mat_end_row)
        use_integer_rows = (n_t <= (mat_end_row - 2))
        row_h = (bot_y - rows_top) / n_t

        task_left = self.grid.col_left(1)
        task_w = self.grid.span_width(4)
        chart_left = self.grid.col_left(5)
        chart_w = self.grid.span_width(8)
        unit_w = chart_w / n_p

        self._add_hairline(slide, task_left, top_y, self.grid.col_right(12), top_y, 1.4, self.vs.palette.primary)
        self._add_hairline(slide, task_left, rows_top - 0.06, self.grid.col_right(12), rows_top - 0.06, 0.75, self.vs.palette.primary)

        self._add_textbox(
            slide,
            self.grid.cell(1, 4, 2, 1),
            data.get("left_title", "Work Package And Deliverable"),
            font_family=self.vs.fonts.body,
            font_size=10.5,
            bold=True,
            color_hex=self.vs.palette.primary,
            valign=MSO_ANCHOR.MIDDLE,
        )

        for p_idx, p_lbl in enumerate(periods):
            px = self.grid.col_left(5 + p_idx) if n_p == 8 else (chart_left + p_idx * unit_w)
            pw = self.grid.col_width if n_p == 8 else unit_w
            v_rule_x = self.grid.gutter_x(4 + p_idx) if (n_p == 8 and p_idx > 0) else (self.grid.gutter_x(4) if p_idx == 0 else px)
            self._add_hairline(slide, v_rule_x, top_y, v_rule_x, bot_y, 0.4, self.vs.palette.hairline)
            self._add_textbox(
                slide,
                Rect(px, top_y, pw, hdr_rect.height),
                str(p_lbl),
                font_family=self.vs.fonts.body,
                font_size=9.5,
                bold=True,
                color_hex=self.vs.palette.primary,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
            )

        bar_h = min(0.20, max(0.12, (self.grid.row_height if use_integer_rows else row_h) * 0.34))
        for t_idx, task in enumerate(tasks):
            if use_integer_rows:
                t_row = 3 + t_idx
                ry = self.grid.row_top(t_row)
                rh = self.grid.row_height
                rule_y = self.grid.gutter_y(t_row - 1)
            else:
                ry = rows_top + t_idx * row_h
                rh = row_h
                rule_y = ry
            if t_idx > 0:
                self._add_hairline(slide, task_left, rule_y, self.grid.col_right(12), rule_y, 0.4, self.vs.palette.hairline)

            is_crit = bool(task.get("critical", False))
            status = task.get("status", "active")
            bar_col = self.vs.palette.accent if is_crit else (self.vs.palette.muted if status == "done" else self.vs.palette.primary)

            code = f"{task['id']}  " if task.get("id") else ""
            owner = f" ({task['owner']})" if task.get("owner") else ""
            # Compact centered height (0.36 in when subdivided, full row_height when 1-to-1 integer row)
            lbl_h = rh if use_integer_rows else min(0.38, rh)
            lbl_y = ry if use_integer_rows else (ry + (rh - lbl_h) / 2.0)
            self._add_textbox(
                slide,
                Rect(task_left, lbl_y, task_w, lbl_h),
                f"{code}{task.get('name', '')}{owner}",
                font_family=self.vs.fonts.body,
                font_size=10.6 if n_t <= 7 else 9.6,
                bold=is_crit,
                color_hex=self.vs.palette.primary if is_crit else self.vs.palette.ink,
                valign=MSO_ANCHOR.MIDDLE,
            )

            if "start" in task and "end" in task:
                st = max(0.0, float(task["start"]))
                en = min(float(n_p), float(task["end"]))
                bx = chart_left + st * unit_w
                bw = max(0.08, (en - st) * unit_w)
                by = ry + (rh - bar_h) / 2.0
                self._add_data_bar(slide, bx, by, bw, bar_h, bar_col)
                if task.get("duration_label"):
                    lbl_x = bx + bw + 0.06
                    if lbl_x + 0.72 <= self.grid.col_right(12):
                        dur_h = 0.24
                        self._add_textbox(
                            slide,
                            Rect(lbl_x, ry + (rh - dur_h) / 2.0, 0.90, dur_h),
                            str(task["duration_label"]),
                            font_family=self.vs.fonts.body,
                            font_size=8.6,
                            bold=is_crit,
                            color_hex=bar_col,
                            valign=MSO_ANCHOR.MIDDLE,
                        )

            if task.get("milestone_at") is not None:
                m_size = 0.14
                mx = chart_left + float(task["milestone_at"]) * unit_w - m_size / 2.0
                my = ry + (rh - m_size) / 2.0
                dia = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, Inches(mx), Inches(my), Inches(m_size), Inches(m_size))
                dia.fill.solid()
                dia.fill.fore_color.rgb = _rgb(self.vs.palette.accent)
                dia.line.color.rgb = _rgb(self.vs.palette.paper)
                dia.line.width = Pt(1.0)
                _disable_shadow(dia)
                if task.get("milestone_label"):
                    m_val = float(task["milestone_at"])
                    inside_bar = ("start" in task and "end" in task and float(task["start"]) <= m_val < float(task["end"]))
                    ml_y = (ry + 0.01) if inside_bar else (ry + (rh - 0.24) / 2.0)
                    ml_h = 0.20 if inside_bar else 0.24
                    self._add_textbox(
                        slide,
                        Rect(mx + m_size + 0.05, ml_y, 1.55, ml_h),
                        str(task["milestone_label"]),
                        font_family=self.vs.fonts.body,
                        font_size=8.2,
                        bold=True,
                        color_hex=self.vs.palette.accent,
                        valign=MSO_ANCHOR.TOP if inside_bar else MSO_ANCHOR.MIDDLE,
                    )

        if data.get("review_at") is not None:
            r_val = float(data["review_at"])
            rx = self.grid.gutter_x(4 + int(r_val)) if (n_p == 8 and r_val == int(r_val) and 1 <= int(r_val) <= 7) else (chart_left + r_val * unit_w)
            self._add_hairline(slide, rx, top_y, rx, bot_y, 1.25, self.vs.palette.accent)
            if data.get("review_label"):
                self._add_textbox(
                    slide,
                    Rect(min(rx + 0.05, self.grid.col_right(12) - 1.5), top_y - 0.22, 1.6, 0.22),
                    str(data["review_label"]).upper(),
                    font_family=self.vs.fonts.body,
                    font_size=8.0,
                    bold=True,
                    color_hex=self.vs.palette.accent,
                    tracking=80,
                )

        self._add_hairline(slide, task_left, bot_y, self.grid.col_right(12), bot_y, 1.4, self.vs.palette.primary)

        if has_takeaways:
            self._add_beamer_bullets(
                slide, self.grid.cell(1, 12, 7, 2), data["takeaways"], font_size=12.0, space_after_pt=6.0
            )

    def _render_wbs_hierarchy(self, slide, data: Dict[str, Any]) -> None:
        """True 2D Grid Work Breakdown Structure (R1 Title | R2 Root | R3-R4 Packages | R5-R8 Deliverables)."""
        self._add_textbox(
            slide,
            self.grid.cell(1, 12, 1, 1),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=22.5,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )

        # Level-0 Root strictly in C4-9, R2
        framed = self._is_framed(data, default=False)
        root_rect = self.grid.cell(4, 6, 2, 1)
        root_mid = root_rect.left + root_rect.width / 2.0
        if framed:
            self._add_solid_bar(
                slide,
                root_rect,
                data.get("root_title", "1.0 Research Program Architecture"),
                fill_hex=self.vs.palette.primary,
                text_hex=self.vs.palette.paper,
                font_size=13.5,
                bold=True,
                align=PP_ALIGN.CENTER,
                pad_x_in=0.14,
            )
        else:
            self._add_hairline(slide, root_rect.left, root_rect.top, root_rect.right, root_rect.top, 1.6, self.vs.palette.primary)
            self._add_hairline(slide, root_rect.left, root_rect.bottom, root_rect.right, root_rect.bottom, 0.6, self.vs.palette.hairline)
            self._add_textbox(
                slide,
                root_rect,
                data.get("root_title", "1.0 Research Program Architecture"),
                font_family=self.vs.fonts.body,
                font_size=13.5,
                bold=True,
                color_hex=self.vs.palette.primary,
                align=PP_ALIGN.CENTER,
                valign=MSO_ANCHOR.MIDDLE,
            )

        packages: List[Dict[str, Any]] = data.get("work_packages") or []
        n = max(1, min(4, len(packages)))
        col_spans = {1: [(1, 12)], 2: [(1, 6), (7, 6)], 3: [(1, 4), (5, 4), (9, 4)], 4: [(1, 3), (4, 3), (7, 3), (10, 3)]}[n]

        # Orthogonal bus strictly inside gutter_y(2) between R2 and R3
        bus_y = self.grid.gutter_y(2)
        pkg_top = self.grid.row_top(3)
        self._add_hairline(slide, root_mid, root_rect.bottom, root_mid, bus_y, 0.85, self.vs.palette.primary)

        centers = [self.grid.col_left(cs) + self.grid.span_width(sp) / 2.0 for cs, sp in col_spans]
        if len(centers) >= 2:
            self._add_hairline(slide, centers[0], bus_y, centers[-1], bus_y, 0.85, self.vs.palette.primary)

        for idx, (pkg, (c_start, c_span), cx) in enumerate(zip(packages[:n], col_spans, centers)):
            is_focal = bool(pkg.get("focal", False))
            accent_col = self.vs.palette.accent if is_focal else self.vs.palette.primary
            pl = self.grid.col_left(c_start)
            pw = self.grid.span_width(c_span)

            self._add_hairline(slide, cx, bus_y, cx, pkg_top, 0.85, accent_col)
            code = str(pkg.get("code", f"1.{idx + 1}")).upper()
            delivs = pkg.get("deliverables") or []

            if framed:
                pkg_box = self.grid.cell(c_start, c_span, 3, 6)
                self._add_outlined_frame(slide, pkg_box, border_hex=accent_col, width_pt=1.05 if is_focal else 0.90)
                hdr_h = 0.50
                self._add_solid_bar(
                    slide,
                    Rect(pkg_box.left, pkg_box.top, pkg_box.width, hdr_h),
                    f"{code}  {pkg.get('title', '')}".strip(),
                    fill_hex=accent_col,
                    text_hex=self.vs.palette.paper,
                    font_size=12.0 if n <= 3 else 11.2,
                    bold=True,
                    align=PP_ALIGN.CENTER,
                    pad_x_in=0.10,
                )
                d_items = [
                    {"text": d if isinstance(d, str) else f"{d.get('code', '')} {d.get('title', '')}".strip()}
                    for d in delivs[:4]
                ]
                self._add_beamer_bullets(
                    slide,
                    Rect(pkg_box.left, pkg_box.top + hdr_h + 0.10, pkg_box.width, max(1.0, pkg_box.height - hdr_h - 0.16)),
                    d_items,
                    font_size=11.5 if n <= 3 else 10.8,
                    space_after_pt=8.0,
                    min_font_size=10.5,
                    pad_x_in=0.14,
                )
                continue

            self._add_hairline(slide, pl, pkg_top, pl + pw, pkg_top, 1.6 if is_focal else 1.1, accent_col)

            # Unified Level-1 Package Code + Title strictly on grid.cell(c_start, c_span, 3, 2)
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(c_start, c_span, 3, 2),
                [
                    {"text": code, "font_size": 9.2, "bold": True, "color_hex": accent_col, "tracking": 80, "space_after": 5.0},
                    {"text": pkg.get("title", ""), "font_size": 12.5 if n <= 3 else 11.8, "bold": True, "color_hex": self.vs.palette.primary, "line_spacing": 1.15},
                ],
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.10,
            )

            # Deliverables locked strictly onto integer 2D grid cells R5, R6, R7, R8 (left edge = col_left, indented via OOXML marL!)
            n_d = min(4, len(delivs))
            if n_d > 0:
                last_d_row = 4 + n_d
                self._add_hairline(
                    slide, pl + 0.04, self.grid.row_top(5), pl + 0.04, self.grid.row_top(last_d_row) + 0.22, 0.5, self.vs.palette.hairline
                )
            for d_idx, d in enumerate(delivs[:4]):
                d_row = 5 + d_idx
                dy = self.grid.row_top(d_row)
                self._add_hairline(slide, pl + 0.04, dy + 0.16, pl + 0.15, dy + 0.16, 0.5, self.vs.palette.hairline)
                d_txt = d if isinstance(d, str) else f"{d.get('code', '')} {d.get('title', '')}".strip()
                self._add_textbox(
                    slide,
                    self.grid.cell(c_start, c_span, d_row, 1),
                    d_txt,
                    font_family=self.vs.fonts.body,
                    font_size=10.8 if n <= 3 else 10.0,
                    color_hex=self.vs.palette.ink,
                    line_spacing=1.16,
                    indent_left_in=0.20,
                )

    def _render_cpm_network(self, slide, data: Dict[str, Any]) -> None:
        """
        True 2D Grid Critical Path Network:
        - Horizontal: equal 3-col stages (C1-3 | C4-6 | C7-9 | C10-12) or 4-col stages (C1-4 | C5-8 | C9-12)
        - Vertical  : Title R1-R2 | Lane 0 strictly R3-R4 | Lane 1 strictly R5-R6 | Takeaways R7-R8
        - Unified 3-paragraph activity cells locked 100% to (C, R) grid rails + gutter-routed orthogonal connectors!
        """
        title_text = data["title"]
        t_rows = 2
        self._add_textbox(
            slide,
            self.grid.cell(1, 9, 1, t_rows),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )
        if data.get("meta_phrase"):
            self._add_textbox(
                slide,
                self.grid.cell(10, 3, 1, t_rows),
                data["meta_phrase"],
                font_family=self.vs.fonts.body,
                font_size=10.5,
                bold=True,
                color_hex=self.vs.palette.accent,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.BOTTOM,
            )

        activities: List[Dict[str, Any]] = data.get("activities") or []
        edges: List[Dict[str, Any]] = data.get("edges") or []
        max_stage = max((int(a.get("stage", 0)) for a in activities), default=3) + 1
        max_lane = max((int(a.get("lane", 0)) for a in activities), default=1) + 1
        has_take = bool(data.get("takeaways"))

        stage_cols = {
            2: [(1, 6), (7, 6)],
            3: [(1, 4), (5, 4), (9, 4)],
            4: [(1, 3), (4, 3), (7, 3), (10, 3)],
        }.get(max_stage, [(1, 3), (4, 3), (7, 3), (10, 3)])

        if has_take:
            lane_rows = [(3, 2), (5, 2)] if max_lane <= 2 else [(3, 1), (4, 1), (5, 2)]
        else:
            lane_rows = [(3, 3), (6, 3)] if max_lane <= 2 else [(3, 2), (5, 2), (7, 2)]

        node_anchors: Dict[str, Tuple[float, float, float, int]] = {}
        crit_ids = {a["id"] for a in activities if a.get("critical")}

        for act in activities:
            st = min(len(stage_cols) - 1, int(act.get("stage", 0)))
            ln = min(len(lane_rows) - 1, int(act.get("lane", 0)))
            c_start, c_span = stage_cols[st]
            r_start, r_span = lane_rows[ln]
            cell_rect = self.grid.cell(c_start, c_span, r_start, r_span)

            # Locked strictly to (col_left, row_top, row_bottom); slight right trim on interior stages leaves crisp connector clearance
            nl = cell_rect.left
            nr = cell_rect.right - (0.14 if st < len(stage_cols) - 1 else 0.0)
            nw = nr - nl
            nt = cell_rect.top
            nb = cell_rect.bottom
            is_crit = bool(act.get("critical", False))
            top_col = self.vs.palette.accent if is_crit else self.vs.palette.primary

            # Top status anchor rule ONLY (no bottom box rule — lets whitespace frame each activity cleanly)
            self._add_hairline(slide, nl, nt, nr, nt, 2.0 if is_crit else 1.0, top_col)

            node_paras = [
                {
                    "text": f"{act['id']}   {act.get('duration', '')}".strip(),
                    "font_size": 9.2,
                    "bold": True,
                    "color_hex": top_col,
                    "tracking": 60,
                    "space_after": 6.0,
                },
                {
                    "text": act.get("name", ""),
                    "font_size": 12.0,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "line_spacing": 1.14,
                    "space_after": 8.0,
                },
            ]
            if act.get("timing"):
                node_paras.append(
                    {
                        "text": str(act["timing"]),
                        "font_size": 9.0,
                        "color_hex": self.vs.palette.muted,
                    }
                )
            self._add_rich_cell_textbox(
                slide,
                Rect(nl, nt, nw, cell_rect.height),
                node_paras,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.10,
                margin_bottom_in=0.06,
            )
            node_anchors[act["id"]] = (nl, nr, (nt + nb) / 2.0, st)

        # Orthogonal dependency connectors strictly snapped to column gutter midpoints
        for edge in edges:
            src = edge.get("from")
            dst = edge.get("to")
            if src not in node_anchors or dst not in node_anchors:
                continue
            _, x1, y1, st1 = node_anchors[src]
            x2, _, y2, _ = node_anchors[dst]
            is_crit_edge = bool(edge.get("critical", (src in crit_ids and dst in crit_ids)))
            ecol = self.vs.palette.accent if is_crit_edge else self.vs.palette.muted
            ew = 1.6 if is_crit_edge else 0.75
            c_end_col = stage_cols[st1][0] + stage_cols[st1][1] - 1
            mid_x = self.grid.gutter_x(c_end_col) if c_end_col < 12 else (x1 + x2) / 2.0
            self._add_hairline(slide, x1 + 0.02, y1, mid_x, y1, ew, ecol)
            if abs(y2 - y1) > 0.02:
                self._add_hairline(slide, mid_x, min(y1, y2), mid_x, max(y1, y2), ew, ecol)
            self._add_hairline(slide, mid_x, y2, x2 - 0.04, y2, ew, ecol)

        if has_take:
            self._add_beamer_bullets(
                slide, self.grid.cell(1, 12, 7, 2), data["takeaways"], font_size=12.0, space_after_pt=6.0
            )

    def _render_raci_matrix(self, slide, data: Dict[str, Any]) -> None:
        """True 2D Grid Booktabs RACI Matrix (R1-R2 Header | R3-R6 Table | R7-R8 Takeaways)."""
        title_text = data["title"]
        t_rows = self._title_row_span(title_text, 8, 24.0)
        b_row = 1 + t_rows

        self._add_textbox(
            slide,
            self.grid.cell(1, 8, 1, t_rows),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )
        self._add_textbox(
            slide,
            self.grid.cell(9, 4, 1, t_rows),
            data.get("meta_phrase", "R Responsible, A Accountable, C Consulted, I Informed"),
            font_family=self.vs.fonts.body,
            font_size=9.5,
            color_hex=self.vs.palette.muted,
            align=PP_ALIGN.RIGHT,
            valign=MSO_ANCHOR.BOTTOM,
        )

        table_spec = data["table"]
        headers = table_spec["headers"]
        rows = table_spec["rows"]
        n_rows = 1 + len(rows)
        n_cols = len(headers)

        has_take = bool(data.get("takeaways"))
        tbl_span = (7 - b_row) if has_take else (9 - b_row)
        rect = self.grid.cell(1, 12, b_row, tbl_span)

        shape = slide.shapes.add_table(n_rows, n_cols, Inches(rect.left), Inches(rect.top), Inches(rect.width), Inches(rect.height))
        _disable_shadow(shape)
        tbl = shape.table
        tbl_pr = tbl._tbl.tblPr
        if tbl_pr is not None:
            for attr in ("bandRow", "bandCol", "firstRow", "lastRow", "firstCol", "lastCol"):
                tbl_pr.set(attr, "0")
            style_id = tbl_pr.find(qn("a:tableStyleId"))
            if style_id is not None:
                tbl_pr.remove(style_id)

        stub_w = rect.width * 0.36
        other_w = (rect.width - stub_w) / max(1, n_cols - 1)
        tbl.columns[0].width = Inches(stub_w)
        for c_idx in range(1, n_cols):
            tbl.columns[c_idx].width = Inches(other_w)

        for c_idx, text in enumerate(headers):
            cell = tbl.cell(0, c_idx)
            _set_cell_fill(cell, None)
            _set_cell_margins(cell, 0.06, 0.06, 0.06, 0.06)
            _set_cell_border(cell, "lnL", None, None)
            _set_cell_border(cell, "lnR", None, None)
            _set_cell_border(cell, "lnT", 1.5, self.vs.palette.primary)
            _set_cell_border(cell, "lnB", 0.75, self.vs.palette.primary)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = str(text)
            r.font.name = self.vs.fonts.body
            r.font.size = Pt(11.0)
            r.font.bold = True
            r.font.color.rgb = _rgb(self.vs.palette.primary)

        for r_idx, row_vals in enumerate(rows):
            is_last = r_idx == len(rows) - 1
            for c_idx, val in enumerate(row_vals):
                cell = tbl.cell(r_idx + 1, c_idx)
                _set_cell_fill(cell, None)
                _set_cell_margins(cell, 0.06, 0.06, 0.05, 0.05)
                _set_cell_border(cell, "lnL", None, None)
                _set_cell_border(cell, "lnR", None, None)
                _set_cell_border(cell, "lnT", 0.4 if r_idx > 0 else None, self.vs.palette.hairline if r_idx > 0 else None)
                _set_cell_border(cell, "lnB", 1.5 if is_last else None, self.vs.palette.primary if is_last else None)
                p = cell.text_frame.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if c_idx == 0 else PP_ALIGN.CENTER
                r = p.add_run()
                sval = str(val).strip()
                r.text = sval
                r.font.name = self.vs.fonts.body
                r.font.size = Pt(11.0)
                if c_idx == 0:
                    r.font.bold = False
                    r.font.color.rgb = _rgb(self.vs.palette.ink)
                elif sval.upper().startswith("R"):
                    r.font.bold = True
                    r.font.color.rgb = _rgb(self.vs.palette.accent)
                elif sval.upper().startswith("A"):
                    r.font.bold = True
                    r.font.color.rgb = _rgb(self.vs.palette.primary)
                else:
                    r.font.bold = False
                    r.font.color.rgb = _rgb(self.vs.palette.muted)

        if has_take:
            self._add_beamer_bullets(
                slide, self.grid.cell(1, 10, 7, 2), data["takeaways"], font_size=12.0, space_after_pt=6.0
            )

    def _render_stage_gate(self, slide, data: Dict[str, Any]) -> None:
        """True 2D Grid Stage-Gate Framework (R1-2 Title | R3 Gate & Title | R4-8 Criteria)."""
        title_text = data["title"]
        t_rows = self._title_row_span(title_text, 10, 24.0)
        b_row = 1 + t_rows

        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, t_rows),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )

        stages: List[Dict[str, Any]] = data.get("stages") or []
        n = max(1, min(4, len(stages)))
        col_spans = {1: [(1, 12)], 2: [(1, 6), (7, 6)], 3: [(1, 4), (5, 4), (9, 4)], 4: [(1, 3), (4, 3), (7, 3), (10, 3)]}[n]

        top_y = self.grid.row_top(b_row)
        bot_y = self.grid.row_bottom(8)

        for idx, (st, (c_start, c_span)) in enumerate(zip(stages[:n], col_spans)):
            sl = self.grid.col_left(c_start)
            sw = self.grid.span_width(c_span)

            if idx > 0:
                gx = self.grid.gutter_x(c_start - 1)
                self._add_hairline(slide, gx, top_y, gx, bot_y, 1.4, self.vs.palette.accent)

            gate_lbl = st.get("gate_label") or f"Stage {idx + 1:02d}"
            self._add_textbox(
                slide,
                self.grid.cell(c_start, c_span, b_row, 1),
                str(gate_lbl).upper(),
                font_family=self.vs.fonts.body,
                font_size=9.5,
                bold=True,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.BOTTOM,
                tracking=100,
            )
            self._add_textbox(
                slide,
                self.grid.cell(c_start, c_span, b_row + 1, 1),
                st.get("title", ""),
                font_family=self.vs.fonts.display,
                font_size=15.0 if n <= 3 else 13.0,
                bold=True,
                color_hex=self.vs.palette.primary,
                line_spacing=1.14,
            )

            self._add_beamer_bullets(
                slide,
                self.grid.cell(c_start, c_span, b_row + 2, 9 - (b_row + 2)),
                st.get("bullets") or [],
                font_size=12.0 if n <= 3 else 11.2,
                sub_font_size=10.8,
                space_after_pt=8.0,
            )

    # =========================================================================
    # MULTI-PANEL ANALYTICS & LAYERED ARCHITECTURE ARCHETYPES (18-20, 2D GRID LOCKED)
    # =========================================================================

    def _render_multi_panel_charts(self, slide, data: Dict[str, Any]) -> None:
        title_text = data["title"]
        t_rows = self._title_row_span(title_text, 10, 24.0)
        b_row = 1 + t_rows

        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, t_rows),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )

        variant = data.get("variant", "columns_2")
        panels: List[Dict[str, Any]] = data.get("panels") or []
        top_y = self.grid.row_top(b_row)
        bot_y = self.grid.row_bottom(8)

        if variant == "rail_plus_panels":
            if data.get("left_title"):
                self._add_textbox(
                    slide,
                    self.grid.cell(1, 4, b_row, 1),
                    data["left_title"],
                    font_family=self.vs.fonts.body,
                    font_size=14.0,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.MIDDLE,
                )
                rail_b_row = b_row + 1
            else:
                rail_b_row = b_row
            self._add_beamer_bullets(
                slide,
                self.grid.cell(1, 4, rail_b_row, 9 - rail_b_row),
                data.get("left_bullets") or data.get("bullets") or [],
                font_size=12.0,
                space_after_pt=8.0,
            )

            n_p = max(1, min(2, len(panels)))
            spans = [(5, 8)] if n_p == 1 else [(5, 4), (9, 4)]
            for idx, (panel, (cs, sp)) in enumerate(zip(panels[:n_p], spans)):
                self._add_textbox(
                    slide,
                    self.grid.cell(cs, sp, b_row, 1),
                    panel.get("title", ""),
                    font_family=self.vs.fonts.body,
                    font_size=13.0,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.MIDDLE,
                )
                has_b = bool(panel.get("bullets"))
                fig_span = (6 - b_row) if has_b else (8 - b_row)
                frect = self.grid.cell(cs, sp, b_row + 1, fig_span, label=f"panel_fig_{idx}")
                fpath = self._resolve_figure(panel, frect)
                if fpath is not None:
                    pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                    _disable_shadow(pic)
                    _set_picture_alt_text(pic, _infer_figure_alt_text(panel, data.get("title", "")))
                if has_b:
                    self._add_beamer_bullets(
                        slide, self.grid.cell(cs, sp, 7, 2), panel["bullets"], font_size=11.4, space_after_pt=5.0
                    )
        elif variant == "columns_3":
            spans = [(1, 4), (5, 4), (9, 4)]
            for idx, (panel, (cs, sp)) in enumerate(zip(panels[:3], spans)):
                self._add_textbox(
                    slide,
                    self.grid.cell(cs, sp, b_row, 1),
                    panel.get("title", ""),
                    font_family=self.vs.fonts.body,
                    font_size=13.0,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.MIDDLE,
                )
                if panel.get("bullets"):
                    self._add_beamer_bullets(
                        slide, self.grid.cell(cs, sp, b_row + 1, 1), panel["bullets"], font_size=10.8, space_after_pt=4.0
                    )
                    fig_row = b_row + 2
                else:
                    fig_row = b_row + 1
                frect = self.grid.cell(cs, sp, fig_row, 9 - fig_row, label=f"col3_fig_{idx}")
                fpath = self._resolve_figure(panel, frect)
                if fpath is not None:
                    pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                    _disable_shadow(pic)
                    _set_picture_alt_text(pic, _infer_figure_alt_text(panel, data.get("title", "")))
        else:
            # columns_2: C1-6 | C7-12, Panel Header R[b_row], Chart R[b_row+1..6], Bullets R7..R8 (zero lines under title)
            spans = [(1, 6), (7, 6)]
            for idx, (panel, (cs, sp)) in enumerate(zip(panels[:2], spans)):
                self._add_textbox(
                    slide,
                    self.grid.cell(cs, sp, b_row, 1),
                    panel.get("title", ""),
                    font_family=self.vs.fonts.body,
                    font_size=13.8,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.MIDDLE,
                )
                has_b = bool(panel.get("bullets"))
                fig_row = b_row + 1
                fig_span = (7 - fig_row) if has_b else (9 - fig_row)
                frect = self.grid.cell(cs, sp, fig_row, fig_span, label=f"col2_fig_{idx}")
                fpath = self._resolve_figure(panel, frect)
                if fpath is not None:
                    pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                    _disable_shadow(pic)
                    _set_picture_alt_text(pic, _infer_figure_alt_text(panel, data.get("title", "")))
                if has_b:
                    self._add_beamer_bullets(
                        slide, self.grid.cell(cs, sp, 7, 2), panel["bullets"], font_size=11.6, space_after_pt=5.0
                    )

    def _render_kpi_architecture_split(self, slide, data: Dict[str, Any]) -> None:
        """
        Ultra-Clean 2D Grid Editorial Architecture Split (ZERO wireframe cage lines, ZERO AI 4-KPI dashboard stack!):
        - Title strictly R1 (C1-10)
        - Left Rail (C1-3, with C4 as open negative-space canyon):
            * Preferred: `left_title` (R2) + crisp scholarly Beamer `left_bullets` / `bullets` (R3-8) integrating numbers naturally in sentences
            * Optional legacy fallback: <= 2 clean metrics with ZERO internal lines
        - Right Architecture (C5-12 = C5-6 Header | C7-8 Block 1 | C9-10 Block 2 | C11-12 Block 3):
            * Strictly locked to R3-4, R5-6, R7-8
            * ONLY 3 horizontal top anchor rules total (ZERO bottom lines, ZERO vertical dividers between blocks!)
        """
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )

        # Left Rail strictly in C1-3 (leaving C4 as pure breathing void — zero vertical divider needed!)
        left_bullets = data.get("left_bullets") or data.get("bullets") or []
        if left_bullets:
            if data.get("left_title"):
                self._add_textbox(
                    slide,
                    self.grid.cell(1, 3, 2, 1),
                    data["left_title"],
                    font_family=self.vs.fonts.body,
                    font_size=14.0,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.BOTTOM,
                )
            self._add_beamer_bullets(
                slide,
                self.grid.cell(1, 3, 3, 6),
                left_bullets,
                font_size=11.8,
                sub_font_size=10.8,
                space_after_pt=11.0,
            )
        else:
            # Restrained fallback: at most 2 focal numbers with zero divider lines
            metrics: List[Dict[str, Any]] = data.get("metrics") or []
            n_m = max(1, min(2, len(metrics)))
            kpi_cells = {1: [(1, 3, 3, 6)], 2: [(1, 3, 3, 3), (1, 3, 6, 3)]}[n_m]
            for idx, (m, (cs, sp, rs, rsp)) in enumerate(zip(metrics[:n_m], kpi_cells)):
                self._add_rich_cell_textbox(
                    slide,
                    self.grid.cell(cs, sp, rs, rsp),
                    [
                        {
                            "text": str(m.get("value", "")),
                            "font_family": self.vs.fonts.display,
                            "font_size": 36.0 if n_m == 1 else 30.0,
                            "bold": True,
                            "color_hex": self.vs.palette.accent if idx == 0 else self.vs.palette.primary,
                            "space_after": 6.0,
                        },
                        {
                            "text": m.get("label", ""),
                            "font_size": 11.2,
                            "color_hex": self.vs.palette.ink,
                            "line_spacing": 1.22,
                        },
                    ],
                    valign=MSO_ANCHOR.TOP,
                    margin_top_in=0.06,
                )

        if data.get("right_title"):
            self._add_textbox(
                slide,
                self.grid.cell(5, 8, 2, 1),
                data["right_title"],
                font_family=self.vs.fonts.body,
                font_size=14.0,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.BOTTOM,
            )

        # Right Layered Architecture: 3 clean top anchor hairlines ONLY (zero bottom lines, zero internal vertical bars!)
        layers: List[Dict[str, Any]] = data.get("layers") or []
        n_l = max(1, min(3, len(layers)))
        layer_rows = {1: [(3, 6)], 2: [(3, 3), (6, 3)], 3: [(3, 2), (5, 2), (7, 2)]}[n_l]
        arch_l = self.grid.col_left(5)
        arch_r = self.grid.col_right(12)

        for l_idx, (layer, (r_start, r_span)) in enumerate(zip(layers[:n_l], layer_rows)):
            l_rect = self.grid.cell(5, 8, r_start, r_span)
            ly = l_rect.top
            is_focal = bool(layer.get("focal", False))
            bar_col = self.vs.palette.accent if is_focal else self.vs.palette.primary
            self._add_hairline(slide, arch_l, ly, arch_r, ly, 1.5 if is_focal else 0.7, bar_col if is_focal else self.vs.palette.hairline)

            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(5, 2, r_start, r_span),
                [
                    {
                        "text": (layer.get("kicker") or f"Layer {l_idx + 1:02d}").upper(),
                        "font_size": 8.4,
                        "bold": True,
                        "color_hex": bar_col,
                        "tracking": 75,
                        "space_after": 5.0,
                    },
                    {
                        "text": layer.get("title", ""),
                        "font_size": 12.2,
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "line_spacing": 1.14,
                    },
                ],
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.12,
            )

            blocks = layer.get("blocks") or []
            n_b = max(1, min(3, len(blocks)))
            blk_cols = {
                1: [(7, 6)],
                2: [(7, 3), (10, 3)],
                3: [(7, 2), (9, 2), (11, 2)],
            }[n_b]

            for blk, (b_cs, b_sp) in zip(blocks[:n_b], blk_cols):
                if isinstance(blk, str):
                    b_title, b_note = blk, ""
                else:
                    b_title, b_note = blk.get("title", ""), blk.get("note", "")
                b_paras = [
                    {
                        "text": b_title,
                        "font_size": 11.4,
                        "bold": True,
                        "color_hex": bar_col if is_focal else self.vs.palette.ink,
                        "line_spacing": 1.12,
                        "space_after": 5.0 if b_note else 0.0,
                    }
                ]
                if b_note:
                    b_paras.append(
                        {
                            "text": b_note,
                            "font_size": 9.5,
                            "color_hex": self.vs.palette.muted,
                            "line_spacing": 1.18,
                        }
                    )
                self._add_rich_cell_textbox(
                    slide,
                    self.grid.cell(b_cs, b_sp, r_start, r_span),
                    b_paras,
                    valign=MSO_ANCHOR.TOP,
                    margin_top_in=0.12,
                )

    def _render_small_multiples_grid(self, slide, data: Dict[str, Any]) -> None:
        """True 2D Grid 2x2 Small Multiples (pure whitespace separation — zero cage crosshairs)."""
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            data["title"],
            font_family=self.vs.fonts.display,
            font_size=24.0,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
        )

        if data.get("takeaways"):
            self._add_beamer_bullets(
                slide, self.grid.cell(1, 12, 2, 1), data["takeaways"][:1], font_size=11.6, space_after_pt=3.0
            )
            r_bands = [(3, 3), (6, 3)]
        else:
            r_bands = [(2, 3), (6, 3)]

        panels: List[Dict[str, Any]] = data.get("panels") or []
        cells = [(1, 6, r_bands[0][0], r_bands[0][1]), (7, 6, r_bands[0][0], r_bands[0][1]),
                 (1, 6, r_bands[1][0], r_bands[1][1]), (7, 6, r_bands[1][0], r_bands[1][1])]
        for idx, (panel, (cs, sp, rs, rsp)) in enumerate(zip(panels[:4], cells)):
            if panel.get("title"):
                # Place panel title directly inside the chart's own top margin so the figure Rect stays 100% locked to grid.cell()!
                chart_copy = dict(panel.get("chart_spec") or {})
                if chart_copy and not chart_copy.get("title"):
                    chart_copy["title"] = panel["title"]
                panel_render = dict(panel)
                panel_render["chart_spec"] = chart_copy
            else:
                panel_render = panel
            frect = self.grid.cell(cs, sp, rs, rsp, label=f"sm_{idx}")
            fpath = self._resolve_figure(panel_render, frect)
            if fpath is not None:
                pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text(panel_render, data.get("title", "")))

    # =========================================================================
    # CONSULTING STRATEGY MATRIX ARCHETYPES (21-23: 100% 2D GRID LOCKED, ZERO BANNERS/BOXES)
    # =========================================================================

    def _render_executive_matrix_summary(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 21: Consulting Executive Summary on Strict 2D Grid:
        - Title strictly R1 (C1-10)
        - Top Context Tier (R2-R4): 3 equal 4-col MECE pillars locked to C1-4 | C5-8 | C9-12
        - Bottom Strategy Matrix (R5-R8): locked to the EXACT SAME vertical rails C1-4 | C5-8 | C9-12!
          * R5: Crisp single accent band rule + strategic thesis phrase (ZERO solid purple banners!)
          * R6-R7: 3 numbered strategic pillars (01, 02, 03) in unified grid cells (ZERO grey cards!)
          * R8: Optional spanning foundation/enabler row across C1-12
        """
        title_text = data["title"]
        t_sz = 20.5 if self._title_row_span(title_text, 10, 25.0) > 1 else 25.0
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
            valign=MSO_ANCHOR.MIDDLE,
        )
        if data.get("meta_phrase"):
            self._add_textbox(
                slide,
                self.grid.cell(11, 2, 1, 1),
                data["meta_phrase"],
                font_family=self.vs.fonts.body,
                font_size=9.5,
                color_hex=self.vs.palette.muted,
                align=PP_ALIGN.RIGHT,
                valign=MSO_ANCHOR.BOTTOM,
            )

        # Top Context Tier: 3 MECE pillars locked strictly to C1-4 | C5-8 | C9-12 on R2-R4 (zero horizontal lines below title)
        top_cols = data.get("top_columns") or []
        col_spans = [(1, 4), (5, 4), (9, 4)]
        for col_item, (cs, sp) in zip(top_cols[:3], col_spans):
            self._add_textbox(
                slide,
                self.grid.cell(cs, sp, 2, 1),
                col_item.get("title", ""),
                font_family=self.vs.fonts.body,
                font_size=13.0,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.MIDDLE,
            )
            self._add_beamer_bullets(
                slide,
                self.grid.cell(cs, sp, 3, 2),
                col_item.get("bullets") or [],
                font_size=11.0,
                sub_font_size=10.0,
                space_after_pt=6.0,
            )

        # Bottom Strategy Matrix Band: R5 Thesis Header + R6-R7 Three Aligned Pillars + R8 Spanning Foundation
        band_y = self.grid.row_top(5)
        self._add_hairline(slide, self.grid.col_left(1), band_y, self.grid.col_right(12), band_y, 1.5, self.vs.palette.accent)
        if data.get("matrix_title"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 12, 5, 1),
                data["matrix_title"],
                font_family=self.vs.fonts.display,
                font_size=14.5,
                bold=True,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.MIDDLE,
            )

        pillars = data.get("pillars") or []
        has_foundation = bool(data.get("foundation"))
        pillar_r_span = 2 if has_foundation else 3
        for idx, (pil, (cs, sp)) in enumerate(zip(pillars[:3], col_spans)):
            code = str(pil.get("index") or f"{idx + 1:02d}")
            p_title = pil.get("title", "")
            p_body = pil.get("text", "")
            paras = [
                {
                    "text": f"{code}   {p_title}".strip(),
                    "font_size": 12.2,
                    "bold": True,
                    "color_hex": self.vs.palette.accent if pil.get("focal") else self.vs.palette.primary,
                    "space_after": 5.0,
                }
            ]
            if p_body:
                paras.append(
                    {
                        "text": p_body,
                        "font_size": 10.8,
                        "color_hex": self.vs.palette.ink,
                        "line_spacing": 1.20,
                    }
                )
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(cs, sp, 6, pillar_r_span),
                paras,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.04,
            )

        if has_foundation:
            fnd = data["foundation"]
            fy = self.grid.row_top(8)
            self._add_hairline(slide, self.grid.col_left(1), fy, self.grid.col_right(12), fy, 0.5, self.vs.palette.hairline)
            f_label = f"{fnd.get('index', '04')}   {fnd.get('title', '')}".strip()
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(1, 4, 8, 1),
                [{"text": f_label, "font_size": 11.2, "bold": True, "color_hex": self.vs.palette.primary}],
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.10,
            )
            f_bullets = fnd.get("bullets") or ([{"text": fnd["text"]}] if fnd.get("text") else [])
            self._add_beamer_bullets(
                slide,
                self.grid.cell(5, 8, 8, 1),
                f_bullets,
                font_size=11.0,
                space_after_pt=3.0,
                top_pad_in=0.10,
            )

    def _render_strategy_evidence_split(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 22: Dual-Zone Strategy & Evidence Synthesis on Strict 2D Grid:
        - Title strictly R1 (C1-10)
        - Asymmetric 5 : 6 Split: Left Evidence C1-5 | Open Breath Void C6 | Right Execution C7-12 (ZERO vertical wall!)
        - Left Upper (C1-5, R2-R4): Section Title + Compact Booktabs Benchmark Table
        - Left Lower (C1-5, R5-R8): Section Title + Secondary Booktabs Table (R6-R7) & Beamer Synthesis (R8) OR Beamer Bullets (R6-R8)
        - Right Upper (C7-12, R2-R4): Section Title + Phased Progression Booktabs Table
        - Right Lower (C7-12, R5-R8): Section Title + Optional Split (C7-9 Beamer Sequence | C10-12 3-Way Venn/Chart) or Full C7-12 Chart
        """
        title_text = data["title"]
        t_sz = 20.5 if self._title_row_span(title_text, 10, 25.0) > 1 else 25.0
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
            valign=MSO_ANCHOR.MIDDLE,
        )

        # Left Upper: C1-5, R2 Title + R3-R4 Compact Booktabs Table
        if data.get("left_top_title"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 5, 2, 1),
                data["left_top_title"],
                font_family=self.vs.fonts.body,
                font_size=12.8,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.BOTTOM,
            )
        if data.get("left_top_table"):
            self._add_booktabs_table(slide, self.grid.cell(1, 5, 3, 2, label="left_top_tbl"), data["left_top_table"], compact=True)

        # Left Lower: C1-5, R5 Title + R6-R7 Table + R8 Bullets (or R6-R8 Bullets)
        if data.get("left_bottom_title"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 5, 5, 1),
                data["left_bottom_title"],
                font_family=self.vs.fonts.body,
                font_size=12.8,
                bold=True,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.BOTTOM,
            )
        if data.get("left_bottom_table"):
            has_lb_b = bool(data.get("left_bottom_bullets"))
            self._add_booktabs_table(
                slide,
                self.grid.cell(1, 5, 6, 2 if has_lb_b else 3, label="left_bot_tbl"),
                data["left_bottom_table"],
                compact=True,
            )
            if has_lb_b:
                self._add_beamer_bullets(
                    slide, self.grid.cell(1, 5, 8, 1), data["left_bottom_bullets"], font_size=10.6, space_after_pt=4.0, top_pad_in=0.06
                )
        elif data.get("left_bottom_bullets"):
            self._add_beamer_bullets(
                slide, self.grid.cell(1, 5, 6, 3), data["left_bottom_bullets"], font_size=11.4, space_after_pt=7.0
            )

        # Right Upper: C7-12, R2 Title + R3-R4 Phased Progression Booktabs Table
        if data.get("right_top_title"):
            self._add_textbox(
                slide,
                self.grid.cell(7, 6, 2, 1),
                data["right_top_title"],
                font_family=self.vs.fonts.body,
                font_size=12.8,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.BOTTOM,
            )
        if data.get("right_top_table"):
            self._add_booktabs_table(slide, self.grid.cell(7, 6, 3, 2, label="right_top_tbl"), data["right_top_table"], compact=True)

        # Right Lower: C7-12, R5 Title + Split (C7-9 Bullets | C10-12 Venn/Chart) OR Full C7-12 Chart/Bullets
        if data.get("right_bottom_title"):
            self._add_textbox(
                slide,
                self.grid.cell(7, 6, 5, 1),
                data["right_bottom_title"],
                font_family=self.vs.fonts.body,
                font_size=12.8,
                bold=True,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.BOTTOM,
            )

        has_rb_bullets = bool(data.get("right_bottom_bullets"))
        has_rb_chart = bool(data.get("chart_spec") or data.get("figure_path"))
        if has_rb_bullets and has_rb_chart:
            self._add_beamer_bullets(
                slide, self.grid.cell(7, 3, 6, 3), data["right_bottom_bullets"], font_size=10.8, space_after_pt=7.0
            )
            frect = self.grid.cell(10, 3, 6, 3, label="right_bot_fig")
            fpath = self._resolve_figure(data, frect)
            if fpath is not None:
                pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text(data))
        elif has_rb_chart:
            frect = self.grid.cell(7, 6, 6, 3, label="right_bot_fig")
            fpath = self._resolve_figure(data, frect)
            if fpath is not None:
                pic = slide.shapes.add_picture(str(fpath), Inches(frect.left), Inches(frect.top), width=Inches(frect.width), height=Inches(frect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text(data))
        elif has_rb_bullets:
            self._add_beamer_bullets(
                slide, self.grid.cell(7, 6, 6, 3), data["right_bottom_bullets"], font_size=11.4, space_after_pt=7.0
            )

    def _render_swimlane_strategy_matrix(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 23: Horizontal Swimlane Strategy Matrix + Conceptual Synthesis (Strict 2D Grid):
        - Title strictly R1 (C1-10)
        - Left Swimlanes (C1-7): R2 Header + 3 horizontal tracks strictly on R3-4, R5-6, R7-8
          * C1-2: Upright bold category label (NO rotated sidebar boxes!)
          * C3-7: Structured Beamer bullets (ONLY 3 thin horizontal top anchor rules, ZERO boxes!)
        - Open Breath Canyon: C8 (zero vertical wall!)
        - Right Conceptual Synthesis (C9-12):
          * R2: Right Header
          * R3-R5: Top principle contrast (single 1.5pt accent top rule + Beamer bullets, ZERO WordArt!)
          * R6-R8: Action pillars (R6 subheader + R7-R8 Beamer bullets)
        """
        title_text = data["title"]
        t_sz = 20.5 if self._title_row_span(title_text, 10, 25.0) > 1 else 25.0
        self._add_textbox(
            slide,
            self.grid.cell(1, 10, 1, 1),
            title_text,
            font_family=self.vs.fonts.display,
            font_size=t_sz,
            bold=True,
            color_hex=self.vs.palette.primary,
            line_spacing=1.08,
            valign=MSO_ANCHOR.MIDDLE,
        )

        if data.get("left_title"):
            self._add_textbox(
                slide,
                self.grid.cell(1, 7, 2, 1),
                data["left_title"],
                font_family=self.vs.fonts.body,
                font_size=13.2,
                bold=True,
                color_hex=self.vs.palette.primary,
                valign=MSO_ANCHOR.BOTTOM,
            )

        lanes = data.get("swimlanes") or []
        n_l = max(1, min(3, len(lanes)))
        lane_rows = {1: [(3, 6)], 2: [(3, 3), (6, 3)], 3: [(3, 2), (5, 2), (7, 2)]}[n_l]
        left_x = self.grid.col_left(1)
        left_r = self.grid.col_right(7)

        for idx, (lane, (r_start, r_span)) in enumerate(zip(lanes[:n_l], lane_rows)):
            ly = self.grid.row_top(r_start)
            is_focal = bool(lane.get("focal", False))
            bar_col = self.vs.palette.accent if is_focal else self.vs.palette.hairline
            self._add_hairline(slide, left_x, ly, left_r, ly, 1.5 if is_focal else 0.7, bar_col)

            l_paras = [
                {
                    "text": (lane.get("kicker") or f"Track {idx + 1:02d}").upper(),
                    "font_size": 8.4,
                    "bold": True,
                    "color_hex": self.vs.palette.accent if is_focal else self.vs.palette.muted,
                    "tracking": 75,
                    "space_after": 4.0,
                },
                {
                    "text": lane.get("title", ""),
                    "font_size": 12.2,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "line_spacing": 1.15,
                },
            ]
            self._add_rich_cell_textbox(
                slide,
                self.grid.cell(1, 2, r_start, r_span),
                l_paras,
                valign=MSO_ANCHOR.TOP,
                margin_top_in=0.10,
            )
            self._add_beamer_bullets(
                slide,
                Rect(
                    self.grid.col_left(3),
                    self.grid.row_top(r_start),
                    self.grid.span_width(5),
                    self.grid.span_height(r_span),
                ),
                lane.get("bullets") or [],
                font_size=11.0,
                sub_font_size=10.2,
                space_after_pt=5.0,
                top_pad_in=0.10,
            )

        # Right Conceptual Synthesis strictly in C9-12 (open C8 canyon separates Left & Right!)
        if data.get("right_title"):
            self._add_textbox(
                slide,
                self.grid.cell(9, 4, 2, 1),
                data["right_title"],
                font_family=self.vs.fonts.body,
                font_size=13.2,
                bold=True,
                color_hex=self.vs.palette.accent,
                valign=MSO_ANCHOR.BOTTOM,
            )

        has_rb = bool(data.get("right_bottom_bullets") or data.get("right_bottom_title"))
        top_r_span = 2 if has_rb else 6
        self._add_beamer_bullets(
            slide,
            self.grid.cell(9, 4, 3, top_r_span),
            data.get("right_bullets") or [],
            font_size=10.8,
            sub_font_size=9.8,
            space_after_pt=5.0,
            top_pad_in=0.10,
        )
        if has_rb:
            if data.get("right_bottom_title"):
                self._add_textbox(
                    slide,
                    self.grid.cell(9, 4, 5, 1),
                    data["right_bottom_title"],
                    font_family=self.vs.fonts.body,
                    font_size=12.4,
                    bold=True,
                    color_hex=self.vs.palette.primary,
                    valign=MSO_ANCHOR.BOTTOM,
                )
            self._add_beamer_bullets(
                slide,
                self.grid.cell(9, 4, 6, 3),
                data.get("right_bottom_bullets") or [],
                font_size=10.6,
                sub_font_size=9.8,
                space_after_pt=6.0,
                top_pad_in=0.06,
            )

    # =========================================================================
    # RESEARCH-REPORT & GRANT DEFENSE SYNTHESIS ARCHETYPES (24-25)
    # =========================================================================

    def _render_research_report_synthesis(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 24: Argument-First Research-Report / Grant Defense Synthesis Slide:
        - R1 (0.50 in): Commanding neutral display title (centered)
        - R2: Optional 1-2 concise synthesis lead bullets establishing the core argument BEFORE the visual
        - R3..R7 (or R2.5..R7 / R3..R8): Full-width research-report flowchart (`research_roadmap_flow`,
          `mechanism_architecture_flow`), line-art redrawn illustration (`figure_style='line_art'`),
          or paired dual visual panels (`panels`)
        - R8: Optional hairline-anchored bottom conclusion sentence (ZERO heavy solid dark bottom banner!)
        """
        t_rows, content_top_y = self._place_content_title(slide, data["title"], col_span=12, max_pt=29.0)
        lead_bullets = list(data.get("lead_bullets") or data.get("bullets") or [])[:2]
        bottom_take = str(data.get("bottom_takeaway") or "").strip()

        if lead_bullets and t_rows == 1:
            self._add_beamer_bullets(
                slide,
                self.grid.cell(1, 12, 2, 1),
                lead_bullets,
                font_size=13.8,
                sub_font_size=12.5,
                space_after_pt=3.5,
                line_spacing=1.16,
                min_font_size=11.5,
            )
            fig_top = self.grid.row_top(3)
        else:
            fig_top = content_top_y

        fig_bot = self.grid.row_bottom(7) if bottom_take else self.grid.row_bottom(8)
        fig_h = max(1.8, fig_bot - fig_top)

        panels = list(data.get("panels") or [])[:2]
        if panels:
            spans = [(1, 6), (7, 6)] if len(panels) == 2 else [(1, 12)]
            for idx_p, (panel, (cs, sp)) in enumerate(zip(panels, spans)):
                p_rect = Rect(self.grid.col_left(cs), fig_top, self.grid.span_width(sp), fig_h, label=f"rr_panel_{idx_p}")
                p_path = self._resolve_figure(panel, p_rect)
                if p_path is not None:
                    pic = slide.shapes.add_picture(str(p_path), Inches(p_rect.left), Inches(p_rect.top), width=Inches(p_rect.width), height=Inches(p_rect.height))
                    _disable_shadow(pic)
                    _set_picture_alt_text(pic, _infer_figure_alt_text(panel, data.get("title", "")))
                elif panel.get("image_placeholder"):
                    self._add_image_placeholder(slide, p_rect, panel["image_placeholder"], f"C{cs} To C{cs + sp - 1}")
        else:
            hero_rect = Rect(self.grid.col_left(1), fig_top, self.grid.span_width(12), fig_h, label="rr_hero")
            fig_path = self._resolve_figure(data, hero_rect)
            if fig_path is not None:
                pic = slide.shapes.add_picture(str(fig_path), Inches(hero_rect.left), Inches(hero_rect.top), width=Inches(hero_rect.width), height=Inches(hero_rect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text(data))
            elif data.get("image_placeholder"):
                self._add_image_placeholder(slide, hero_rect, data["image_placeholder"], "C1 To C12, R3 To R7")

        if bottom_take:
            b_rect = self.grid.cell(1, 12, 8, 1)
            bt_style = str(data.get("bottom_takeaway_style") or ("solid" if self._is_framed(data, default=True) else "hairline"))
            self._render_bottom_takeaway(slide, b_rect, bottom_take, style=bt_style)

    def _render_team_platform_grid(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 25: Structured Team & Research Platform Slide (Grant / Project Defense):
        - R1: Commanding neutral title
        - R2: Optional 1-2 concise synthesis lead bullets
        - R3..R6: 3 or 4 equal-column member profiles — defaults to sharp 90-degree flat solid header bars
          + crisp hairline-outlined white boxes (ZERO gradients, ZERO shadows, ZERO rounded cards/pills;
          pass `frame_style: 'open'` for minimal top-hairline mode)
        - R7..R8: Sharp 90-degree hairline-outlined flat-tinted facility/platform boxes OR bottom conclusion bar
        """
        t_rows, _ = self._place_content_title(slide, data["title"], col_span=12, max_pt=29.0)
        lead_bullets = list(data.get("lead_bullets") or data.get("bullets") or [])[:2]
        members: List[Dict[str, Any]] = list(data.get("members") or [])[:4]
        platforms: List[Dict[str, Any]] = list(data.get("platforms") or [])[:4]
        bottom_take = str(data.get("bottom_takeaway") or "").strip()
        framed = self._is_framed(data, default=True)

        if lead_bullets and t_rows == 1:
            self._add_beamer_bullets(
                slide,
                self.grid.cell(1, 12, 2, 1),
                lead_bullets,
                font_size=13.6,
                space_after_pt=3.0,
                line_spacing=1.15,
                min_font_size=11.5,
            )
            mem_r_start = 3
        else:
            mem_r_start = 2 if t_rows == 1 else 3

        has_plat = bool(platforms)
        mem_r_end = 6 if has_plat else (7 if bottom_take else 8)
        mem_r_span = max(2, mem_r_end - mem_r_start + 1)

        n_m = max(1, len(members))
        col_spans = {1: [(1, 12)], 2: [(1, 6), (7, 6)], 3: [(1, 4), (5, 4), (9, 4)], 4: [(1, 3), (4, 3), (7, 3), (10, 3)]}[n_m]

        # Content-hugging height for framed member cards (eliminates hollow dead air below 2 short bullets!)
        framed_mem_h: Optional[float] = None
        plat_start_row = 7
        if framed:
            max_cell_h = self.grid.cell(1, 3, mem_r_start, mem_r_span).height
            est_needed = 1.85
            for m, (cs, sp) in zip(members, col_spans):
                bw_m = self.grid.span_width(sp)
                h_acc = 0.42 + 0.10  # solid header + top gap
                if m.get("photo_path"):
                    h_acc += 1.24
                if m.get("role") or m.get("affiliation"):
                    h_acc += 0.62 if (m.get("role") and m.get("affiliation")) else 0.36
                if m.get("bullets"):
                    h_acc += 0.06 + self._estimate_bullets_height_in(
                        m["bullets"], max(0.8, bw_m - 0.22), 11.8 if n_m <= 3 else 11.0, 10.5, 5.0, 4.0, 1.20, 0.04
                    )
                est_needed = max(est_needed, h_acc + 0.28)
            framed_mem_h = min(max_cell_h, max(1.90, est_needed))
            if has_plat and (self.grid.row_top(mem_r_start) + framed_mem_h + 0.28) <= self.grid.row_top(6):
                plat_start_row = 6

        for idx, (m, (cs, sp)) in enumerate(zip(members, col_spans)):
            base_rect = self.grid.cell(cs, sp, mem_r_start, mem_r_span)
            m_rect = Rect(base_rect.left, base_rect.top, base_rect.width, framed_mem_h) if (framed and framed_mem_h is not None) else base_rect
            is_f = bool(m.get("focal", idx == 0))
            top_col = self.vs.palette.accent if is_f else self.vs.palette.primary
            m_bullets = list(m.get("bullets") or [])

            if framed:
                # Sharp 90-degree flat solid header bar + crisp hairline-outlined pure white box (zero gradient/shadow)
                self._add_outlined_frame(slide, m_rect, border_hex=top_col, width_pt=1.05 if is_f else 0.90)
                bar_h = 0.42
                self._add_solid_bar(
                    slide,
                    Rect(m_rect.left, m_rect.top, m_rect.width, bar_h),
                    str(m.get("name", "")),
                    fill_hex=top_col,
                    text_hex=self.vs.palette.paper,
                    font_family=self.vs.fonts.display,
                    font_size=14.5 if n_m <= 3 else 13.5,
                    bold=True,
                    align=PP_ALIGN.LEFT,
                    pad_x_in=0.11,
                )
                inner_top = m_rect.top + bar_h + 0.08
                if m.get("photo_path"):
                    pp = Path(m["photo_path"])
                    if not pp.is_absolute():
                        pp = (self.base_dir / pp).resolve()
                    if pp.exists():
                        pic = slide.shapes.add_picture(
                            str(pp),
                            Inches(m_rect.left + 0.11),
                            Inches(inner_top),
                            width=Inches(min(m_rect.width - 0.22, 1.15)),
                            height=Inches(1.15),
                        )
                        _disable_shadow(pic)
                        _set_picture_alt_text(pic, f"Portrait of {m.get('name', 'Team Member')}")
                        inner_top += 1.22

                meta_paras: List[Dict[str, Any]] = []
                if m.get("role"):
                    meta_paras.append(
                        {
                            "text": str(m["role"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 11.5,
                            "bold": True,
                            "color_hex": top_col,
                            "space_after": 3.0,
                            "line_spacing": 1.12,
                        }
                    )
                if m.get("affiliation"):
                    meta_paras.append(
                        {
                            "text": str(m["affiliation"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 10.5,
                            "color_hex": self.vs.palette.muted,
                            "line_spacing": 1.14,
                        }
                    )
                if meta_paras:
                    meta_h = 0.62 if (m.get("role") and m.get("affiliation")) else 0.36
                    self._add_rich_cell_textbox(
                        slide,
                        Rect(m_rect.left, inner_top, m_rect.width, meta_h),
                        meta_paras,
                        valign=MSO_ANCHOR.TOP,
                        margin_top_in=0.02,
                        margin_bottom_in=0.02,
                        margin_left_in=0.11,
                        margin_right_in=0.11,
                    )
                    inner_top += meta_h + 0.04
                if m_bullets and (m_rect.bottom - inner_top) >= 0.65:
                    self._add_beamer_bullets(
                        slide,
                        Rect(m_rect.left, inner_top, m_rect.width, max(0.65, m_rect.bottom - inner_top - 0.08)),
                        m_bullets,
                        font_size=11.8 if n_m <= 3 else 11.0,
                        space_after_pt=5.0,
                        min_font_size=10.5,
                        top_pad_in=0.04,
                        pad_x_in=0.11,
                    )
                continue

            # Open mode (`frame_style: "open"`) — crisp top hairline + open typography
            self._add_hairline(slide, m_rect.left, m_rect.top, m_rect.right, m_rect.top, 1.5 if is_f else 0.9, top_col)

            text_r_start = mem_r_start
            if m.get("photo_path"):
                pp = Path(m["photo_path"])
                if not pp.is_absolute():
                    pp = (self.base_dir / pp).resolve()
                if pp.exists():
                    p_box = self.grid.cell(cs, sp, mem_r_start, 2)
                    pic = slide.shapes.add_picture(str(pp), Inches(p_box.left), Inches(p_box.top + 0.08), width=Inches(min(p_box.width, 1.25)), height=Inches(1.25))
                    _disable_shadow(pic)
                    _set_picture_alt_text(pic, f"Portrait of {m.get('name', 'Team Member')}")
                    text_r_start = mem_r_start + 2

            hdr_paras: List[Dict[str, Any]] = [
                {
                    "text": str(m.get("name", "")),
                    "font_family": self.vs.fonts.display,
                    "font_size": 16.0 if n_m <= 3 else 14.5,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "space_after": 2.0,
                    "line_spacing": 1.08,
                }
            ]
            if m.get("role"):
                hdr_paras.append(
                    {
                        "text": str(m["role"]),
                        "font_family": self.vs.fonts.body,
                        "font_size": 11.5,
                        "bold": True,
                        "color_hex": self.vs.palette.accent,
                        "space_after": 4.0,
                        "line_spacing": 1.12,
                    }
                )
            if m.get("affiliation"):
                hdr_paras.append(
                    {
                        "text": str(m["affiliation"]),
                        "font_family": self.vs.fonts.body,
                        "font_size": 10.5,
                        "color_hex": self.vs.palette.muted,
                        "line_spacing": 1.14,
                    }
                )
            if m_bullets and (mem_r_end - text_r_start >= 2):
                split_row = text_r_start + 1
                split_y = self.grid.row_mid(split_row) if split_row <= 6 else self.grid.row_top(split_row)
                hdr_rect = Rect(
                    self.grid.col_left(cs),
                    self.grid.row_top(text_r_start),
                    self.grid.span_width(sp),
                    max(0.95, split_y - self.grid.row_top(text_r_start) - 0.05),
                )
                bu_rect = Rect(
                    self.grid.col_left(cs),
                    split_y,
                    self.grid.span_width(sp),
                    max(0.85, self.grid.row_bottom(mem_r_end) - split_y),
                )
                self._add_rich_cell_textbox(
                    slide,
                    hdr_rect,
                    hdr_paras,
                    valign=MSO_ANCHOR.TOP,
                    margin_top_in=0.10 if text_r_start == mem_r_start else 0.04,
                )
                self._add_beamer_bullets(
                    slide,
                    bu_rect,
                    m_bullets,
                    font_size=12.5 if n_m <= 3 else 11.5,
                    space_after_pt=5.0,
                    min_font_size=10.5,
                    top_pad_in=0.04,
                )
            else:
                self._add_rich_cell_textbox(
                    slide,
                    self.grid.cell(cs, sp, text_r_start, max(1, mem_r_end - text_r_start + 1)),
                    hdr_paras,
                    valign=MSO_ANCHOR.TOP,
                    margin_top_in=0.10 if text_r_start == mem_r_start else 0.04,
                )

        if has_plat:
            n_p = len(platforms)
            p_spans = {1: [(1, 12)], 2: [(1, 6), (7, 6)], 3: [(1, 4), (5, 4), (9, 4)], 4: [(1, 3), (4, 3), (7, 3), (10, 3)]}[n_p]
            p_top_y = self.grid.row_top(plat_start_row)
            if not framed:
                self._add_hairline(slide, self.grid.col_left(1), p_top_y, self.grid.col_right(12), p_top_y, 1.1, self.vs.palette.primary)
            for plat, (cs, sp) in zip(platforms, p_spans):
                p_cell = self.grid.cell(cs, sp, plat_start_row, 2)
                p_rect = Rect(p_cell.left, p_cell.top, p_cell.width, min(1.22, p_cell.height)) if framed else p_cell
                if framed:
                    self._add_outlined_frame(
                        slide,
                        p_rect,
                        border_hex=self.vs.palette.primary,
                        width_pt=0.90,
                        fill_hex=self.vs.palette.table_tint,
                    )
                p_paras = [
                    {
                        "text": str(plat.get("title", "")),
                        "font_family": self.vs.fonts.body,
                        "font_size": 12.2,
                        "bold": True,
                        "color_hex": self.vs.palette.primary,
                        "space_after": 4.0,
                        "line_spacing": 1.10,
                    }
                ]
                if plat.get("detail"):
                    p_paras.append(
                        {
                            "text": str(plat["detail"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 10.8,
                            "color_hex": self.vs.palette.ink if framed else self.vs.palette.muted,
                            "line_spacing": 1.18,
                        }
                    )
                self._add_rich_cell_textbox(
                    slide,
                    p_rect,
                    p_paras,
                    valign=MSO_ANCHOR.MIDDLE if framed else MSO_ANCHOR.TOP,
                    margin_top_in=0.10 if framed else 0.12,
                    margin_bottom_in=0.10 if framed else 0.04,
                    margin_left_in=0.11 if framed else 0.0,
                    margin_right_in=0.11 if framed else 0.0,
                )
        elif bottom_take:
            b_rect = self.grid.cell(1, 12, 8, 1)
            bt_style = str(data.get("bottom_takeaway_style") or ("solid" if framed else "hairline"))
            self._render_bottom_takeaway(slide, b_rect, bottom_take, style=bt_style)

    # =========================================================================
    # COMPOUND DATA-STORYTELLING & ARCHITECTURAL VISUAL ARCHETYPES (26-28, v4.0)
    # =========================================================================

    def _render_regression_visual_split(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 26: Modern Architectural 2-Column Data Storytelling Split
        (inspired by minimalist regression/interpretation magazine spreads):
        - R1: Clean restrained display title (zero underline)
        - R2.5..R8: Hairline architectural split (C1..C6 left | C7..C12 right)
          * Left: Uppercase tracked section tag -> 1-2 side-by-side oversized KPI stats (R3..R4)
                  -> whisper horizontal divider -> hanging_baseline_bar or compact left chart (R5..R8)
          * Right: Uppercase tracked section tag -> circular node_link_metrics or right chart (R3..R6)
                   -> tight 2-3 line interpretive takeaway (R7..R8)
        """
        self._place_content_title(slide, data["title"], col_span=12, max_pt=28.0)

        # Architectural whisper grid hairlines starting cleanly at R2.5 (1.63 in > 1.48 in)
        top_y = self.grid.row_mid(2)
        bot_y = self.grid.row_bottom(8)
        div_x = self.grid.gutter_x(6)
        self._add_hairline(slide, self.grid.col_left(1), top_y, self.grid.col_right(12), top_y, 0.65, self.vs.palette.hairline)
        self._add_hairline(slide, div_x, top_y, div_x, bot_y, 0.65, self.vs.palette.hairline)

        # --- LEFT ZONE (C1..C6) ---
        if data.get("left_title"):
            self._add_textbox(
                slide,
                Rect(self.grid.col_left(1), top_y, self.grid.span_width(6), self.grid.row_top(3) - top_y),
                str(data["left_title"]).upper(),
                font_family=self.vs.fonts.body,
                font_size=10.5,
                bold=True,
                color_hex=self.vs.palette.muted,
                valign=MSO_ANCHOR.MIDDLE,
                tracking=80,
            )

        left_metrics: List[Dict[str, Any]] = list(data.get("left_metrics") or data.get("metrics") or [])[:2]
        if left_metrics:
            m_spans = [(1, 3), (4, 3)] if len(left_metrics) == 2 else [(1, 6)]
            for idx_m, (m, (cs, sp)) in enumerate(zip(left_metrics, m_spans)):
                m_paras = [
                    {
                        "text": str(m.get("value", "")),
                        "font_family": self.vs.fonts.display,
                        "font_size": 28.0,
                        "bold": True,
                        "color_hex": self.vs.palette.accent if m.get("focal") else self.vs.palette.primary,
                        "space_after": 3.0,
                        "line_spacing": 1.04,
                    },
                    {
                        "text": str(m.get("label", "")),
                        "font_family": self.vs.fonts.body,
                        "font_size": 11.2,
                        "bold": True,
                        "color_hex": self.vs.palette.ink,
                        "space_after": 2.0 if m.get("note") else 0.0,
                        "line_spacing": 1.14,
                    },
                ]
                if m.get("note"):
                    m_paras.append(
                        {
                            "text": str(m["note"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 10.2,
                            "color_hex": self.vs.palette.muted,
                            "line_spacing": 1.16,
                        }
                    )
                self._add_rich_cell_textbox(slide, self.grid.cell(cs, sp, 3, 2), m_paras, valign=MSO_ANCHOR.TOP, margin_top_in=0.04)

        left_cs = data.get("left_chart_spec")
        if left_cs:
            # Whisper divider separating upper KPIs from lower visual exhibit
            self._add_hairline(slide, self.grid.col_left(1), self.grid.row_mid(4) + 0.14, self.grid.col_right(6) - 0.10, self.grid.row_mid(4) + 0.14, 0.50, self.vs.palette.hairline)
            lc_rect = Rect(self.grid.col_left(1), self.grid.row_top(5), self.grid.span_width(6) - 0.10, self.grid.row_bottom(8) - self.grid.row_top(5), label="reg_left_chart")
            lc_path = self._resolve_figure({"chart_spec": left_cs}, lc_rect)
            if lc_path is not None:
                pic = slide.shapes.add_picture(str(lc_path), Inches(lc_rect.left), Inches(lc_rect.top), width=Inches(lc_rect.width), height=Inches(lc_rect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text({"chart_spec": left_cs}, data.get("title", "")))

        # --- RIGHT ZONE (C7..C12) ---
        if data.get("right_title"):
            self._add_textbox(
                slide,
                Rect(self.grid.col_left(7), top_y, self.grid.span_width(6), self.grid.row_top(3) - top_y),
                str(data["right_title"]).upper(),
                font_family=self.vs.fonts.body,
                font_size=10.5,
                bold=True,
                color_hex=self.vs.palette.muted,
                valign=MSO_ANCHOR.MIDDLE,
                tracking=80,
            )

        right_cs = data.get("right_chart_spec") or data.get("chart_spec")
        has_r_note = bool(data.get("takeaways") or data.get("bullets"))
        if right_cs:
            rc_rows = 4 if has_r_note else 6
            rc_rect = self.grid.cell(7, 6, 3, rc_rows, label="reg_right_chart")
            rc_path = self._resolve_figure({"chart_spec": right_cs}, rc_rect)
            if rc_path is not None:
                pic = slide.shapes.add_picture(str(rc_path), Inches(rc_rect.left), Inches(rc_rect.top), width=Inches(rc_rect.width), height=Inches(rc_rect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text({"chart_spec": right_cs}, data.get("title", "")))

        r_notes = list(data.get("takeaways") or data.get("bullets") or [])
        if r_notes:
            self._add_beamer_bullets(
                slide,
                self.grid.cell(7, 6, 7, 2),
                r_notes[:2],
                font_size=12.5,
                space_after_pt=5.0,
                min_font_size=10.8,
                top_pad_in=0.06,
            )

    def _render_table_chart_diagnosis(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 27: Multi-View Compound Evidence Slide (Winner-Cell Table + Linked Chart + 2x2 Micro-Diagnosis):
        - R1: Clean display title
        - R2..R4: Compact Winner-Cell-Highlighted Booktabs Table (C1..C12)
        - R5..R8 Left (C1..C6): Linked Bubble/Scatter/Empirical Chart using identical entity colors
        - R5..R8 Right (C7..C12): Tight 2x2 grid of sharp 90-degree flat pastel-tinted diagnosis micro-tiles
        """
        self._place_content_title(slide, data["title"], col_span=12, max_pt=27.5)

        # Top Band: Compact Winner-Cell Table (C1..C12, R2..R4)
        tbl_spec = data.get("table")
        if tbl_spec:
            tbl_rect = Rect(
                self.grid.col_left(1),
                self.grid.row_top(2),
                self.grid.span_width(12),
                self.grid.row_bottom(4) - self.grid.row_top(2) - 0.08,
                label="tcd_table",
            )
            self._add_booktabs_table(slide, tbl_rect, tbl_spec, compact=True)

        # Bottom-Left: Linked Chart (C1..C6, R5..R8)
        ch_rect = self.grid.cell(1, 6, 5, 4, label="tcd_chart")
        ch_path = self._resolve_figure(data, ch_rect)
        if ch_path is not None:
            pic = slide.shapes.add_picture(str(ch_path), Inches(ch_rect.left), Inches(ch_rect.top), width=Inches(ch_rect.width), height=Inches(ch_rect.height))
            _disable_shadow(pic)
            _set_picture_alt_text(pic, _infer_figure_alt_text(data))

        # Bottom-Right: Crisp 2x2 Entity-Coded Diagnosis Micro-Tiles (C7..C9 & C10..C12 x R5..R6 & R7..R8)
        diag_blocks: List[Dict[str, Any]] = list(data.get("diagnosis_blocks") or [])[:4]
        e_cols = self.vs.palette.get_entity_colors()
        e_tints = self.vs.palette.get_entity_tints()
        slots = [(7, 3, 5, 2), (10, 3, 5, 2), (7, 3, 7, 2), (10, 3, 7, 2)]
        for idx_d, (blk, (cs, sp, rs, r_sp)) in enumerate(zip(diag_blocks, slots)):
            ent = int(blk.get("entity", idx_d)) % len(e_cols)
            col_e = e_cols[ent]
            tint_e = e_tints[ent]
            b_rect = self.grid.cell(cs, sp, rs, r_sp)
            self._add_outlined_frame(slide, b_rect, border_hex=col_e, width_pt=0.90, fill_hex=tint_e)
            hdr_h = 0.36
            code_txt = str(blk.get("code", f"E{idx_d + 1}")).strip()
            tag_txt = str(blk.get("tag") or blk.get("title") or "").strip()
            hdr_lbl = f"{code_txt}  {tag_txt}".strip() if tag_txt else code_txt
            self._add_solid_bar(
                slide,
                Rect(b_rect.left, b_rect.top, b_rect.width, hdr_h),
                hdr_lbl,
                fill_hex=col_e,
                text_hex=self.vs.palette.paper,
                font_size=11.0,
                bold=True,
                pad_x_in=0.10,
            )
            body_txt = str(blk.get("text") or "").strip()
            if body_txt:
                self._add_rich_cell_textbox(
                    slide,
                    Rect(b_rect.left, b_rect.top + hdr_h + 0.04, b_rect.width, max(0.55, b_rect.height - hdr_h - 0.08)),
                    [
                        {
                            "text": body_txt,
                            "font_family": self.vs.fonts.body,
                            "font_size": 11.5,
                            "bold": True,
                            "color_hex": self.vs.palette.ink,
                            "line_spacing": 1.18,
                        }
                    ],
                    valign=MSO_ANCHOR.MIDDLE,
                    margin_top_in=0.04,
                    margin_bottom_in=0.04,
                    margin_left_in=0.11,
                    margin_right_in=0.11,
                )

    def _render_curve_minibar_dashboard(self, slide, data: Dict[str, Any]) -> None:
        """
        Archetype 28: 3-Column Visual Storytelling Dashboard (Hero Curve + Stacked Winner Mini-Bars + Takeaways):
        - R1: Clean display title
        - R2: 3 restrained flat architectural mist header strips (C1..C6 | C7..C9 | C10..C12)
        - R3..R8 Left (C1..C6): Multi-curve / retention trend with in-chart callout annotations
        - R3..R8 Middle (C7..C9): Stacked winner-highlighted horizontal mini bar charts
        - R3..R8 Right (C10..C12): 2-3 stacked sharp 90-degree flat pastel takeaway blocks
        """
        self._place_content_title(slide, data["title"], col_span=12, max_pt=27.5)

        hdr_top = self.grid.row_mid(2)
        hdr_h = max(0.34, self.grid.row_top(3) - hdr_top - 0.06)
        for cs, sp, key_t, fallback_t in (
            (1, 6, "left_title", "Primary Trend Analysis"),
            (7, 3, "mid_title", "Stage Breakdown"),
            (10, 3, "right_title", "Key Pattern"),
        ):
            self._add_solid_bar(
                slide,
                Rect(self.grid.col_left(cs), hdr_top, self.grid.span_width(sp), hdr_h),
                str(data.get(key_t, fallback_t)),
                fill_hex=self.vs.palette.table_tint,
                text_hex=self.vs.palette.primary,
                font_size=11.5,
                bold=True,
                align=PP_ALIGN.CENTER,
                pad_x_in=0.08,
            )

        # Left Hero Curve (C1..C6, R3..R8)
        left_cs = data.get("left_chart_spec") or data.get("chart_spec")
        if left_cs:
            l_rect = self.grid.cell(1, 6, 3, 6, label="cmd_left_curve")
            l_path = self._resolve_figure({"chart_spec": left_cs}, l_rect)
            if l_path is not None:
                pic = slide.shapes.add_picture(str(l_path), Inches(l_rect.left), Inches(l_rect.top), width=Inches(l_rect.width), height=Inches(l_rect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text({"chart_spec": left_cs}, data.get("title", "")))

        # Middle Stacked Winner Mini-Bars (C7..C9, R3..R8)
        mid_cs = data.get("mid_chart_spec")
        if mid_cs:
            m_rect = self.grid.cell(7, 3, 3, 6, label="cmd_mid_minibars")
            m_path = self._resolve_figure({"chart_spec": mid_cs}, m_rect)
            if m_path is not None:
                pic = slide.shapes.add_picture(str(m_path), Inches(m_rect.left), Inches(m_rect.top), width=Inches(m_rect.width), height=Inches(m_rect.height))
                _disable_shadow(pic)
                _set_picture_alt_text(pic, _infer_figure_alt_text({"chart_spec": mid_cs}, data.get("title", "")))

        # Right Stacked Entity Takeaway Blocks (C10..C12, R3..R8)
        t_blocks: List[Dict[str, Any]] = list(data.get("takeaway_blocks") or [])[:3]
        e_cols = self.vs.palette.get_entity_colors()
        e_tints = self.vs.palette.get_entity_tints()
        if t_blocks:
            n_tb = len(t_blocks)
            row_specs = {1: [(3, 6)], 2: [(3, 3), (6, 3)], 3: [(3, 2), (5, 2), (7, 2)]}[n_tb]
            for idx_t, (tb_item, (rs, r_sp)) in enumerate(zip(t_blocks, row_specs)):
                ent = int(tb_item.get("entity", idx_t)) % len(e_cols)
                col_e = e_cols[ent]
                tint_e = e_tints[ent]
                t_rect = self.grid.cell(10, 3, rs, r_sp)
                self._add_outlined_frame(slide, t_rect, border_hex=col_e, width_pt=0.95, fill_hex=tint_e)
                paras: List[Dict[str, Any]] = []
                if tb_item.get("code"):
                    paras.append(
                        {
                            "text": str(tb_item["code"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 10.8,
                            "bold": True,
                            "color_hex": col_e,
                            "space_after": 4.0,
                            "line_spacing": 1.10,
                        }
                    )
                if tb_item.get("title"):
                    paras.append(
                        {
                            "text": str(tb_item["title"]),
                            "font_family": self.vs.fonts.display,
                            "font_size": 14.5 if n_tb <= 2 else 12.5,
                            "bold": True,
                            "color_hex": self.vs.palette.primary,
                            "space_after": 6.0 if tb_item.get("text") else 0.0,
                            "line_spacing": 1.14,
                        }
                    )
                if tb_item.get("text"):
                    paras.append(
                        {
                            "text": str(tb_item["text"]),
                            "font_family": self.vs.fonts.body,
                            "font_size": 11.2,
                            "color_hex": self.vs.palette.ink,
                            "line_spacing": 1.18,
                        }
                    )
                self._add_rich_cell_textbox(
                    slide,
                    t_rect,
                    paras,
                    valign=MSO_ANCHOR.MIDDLE,
                    margin_top_in=0.10,
                    margin_bottom_in=0.10,
                    margin_left_in=0.13,
                    margin_right_in=0.13,
                )

    def _apply_progressive_reveal(self, slide, *, dim_after: bool = False) -> None:
        """
        Opt-in ECMA-376 OOXML `<p:timing>` builder grounded in UCSD Multimedia /
        Mayer (2009) Temporal Contiguity Principle & Kosslyn (2007) Salience:
        - Reveals native OOXML Beamer bullet paragraphs one-by-one on click using
          subtle instant Appear (`presetID="1" presetClass="entr"` — zero swooshes).
        - When `dim_after=True`, dims each previously discussed bullet smoothly to
          low-contrast neutral gray (`#B8BDC6`) as the next bullet appears.
        """
        targets: List[Tuple[int, int]] = []  # (shape_id, para_idx)
        bld_spids: List[int] = []
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            bu_indices = [
                p_i
                for p_i, p in enumerate(sh.text_frame.paragraphs)
                if p._p.find(qn("a:pPr")) is not None and p._p.find(qn("a:pPr")).find(qn("a:buChar")) is not None
            ]
            if bu_indices:
                spid = int(sh.shape_id)
                if spid not in bld_spids:
                    bld_spids.append(spid)
                for p_i in bu_indices:
                    targets.append((spid, p_i))

        if len(targets) < 2:
            return

        # Remove any existing <p:timing> before inserting cleanly before <p:extLst>
        sld_el = slide._element
        existing_timing = sld_el.find(qn("p:timing"))
        if existing_timing is not None:
            sld_el.remove(existing_timing)

        nid = 0

        def next_id() -> str:
            nonlocal nid
            nid += 1
            return str(nid)

        timing = etree.Element(qn("p:timing"))
        tn_lst = etree.SubElement(timing, qn("p:tnLst"))
        root_par = etree.SubElement(tn_lst, qn("p:par"))
        root_ctn = etree.SubElement(root_par, qn("p:cTn"), id=next_id(), dur="indefinite", restart="never", nodeType="tmRoot")
        root_children = etree.SubElement(root_ctn, qn("p:childTnLst"))

        seq = etree.SubElement(root_children, qn("p:seq"), concurrent="1", nextAc="seek")
        seq_ctn = etree.SubElement(seq, qn("p:cTn"), id=next_id(), dur="indefinite", nodeType="mainSeq")
        seq_children = etree.SubElement(seq_ctn, qn("p:childTnLst"))

        dim_hex = self.vs.palette.hairline.lstrip("#").upper()

        for step_idx, (spid, p_idx) in enumerate(targets):
            click_par = etree.SubElement(seq_children, qn("p:par"))
            click_ctn = etree.SubElement(click_par, qn("p:cTn"), id=next_id(), fill="hold")
            st_cond = etree.SubElement(click_ctn, qn("p:stCondLst"))
            etree.SubElement(st_cond, qn("p:cond"), delay="indefinite")
            click_children = etree.SubElement(click_ctn, qn("p:childTnLst"))

            grp_par = etree.SubElement(click_children, qn("p:par"))
            grp_ctn = etree.SubElement(grp_par, qn("p:cTn"), id=next_id(), fill="hold")
            grp_st = etree.SubElement(grp_ctn, qn("p:stCondLst"))
            etree.SubElement(grp_st, qn("p:cond"), delay="0")
            grp_children = etree.SubElement(grp_ctn, qn("p:childTnLst"))

            # 1) Appear current bullet paragraph on click
            eff_par = etree.SubElement(grp_children, qn("p:par"))
            eff_ctn = etree.SubElement(
                eff_par,
                qn("p:cTn"),
                id=next_id(),
                presetID="1",
                presetClass="entr",
                presetSubtype="0",
                fill="hold",
                nodeType="clickEffect",
            )
            eff_st = etree.SubElement(eff_ctn, qn("p:stCondLst"))
            etree.SubElement(eff_st, qn("p:cond"), delay="0")
            eff_children = etree.SubElement(eff_ctn, qn("p:childTnLst"))

            set_el = etree.SubElement(eff_children, qn("p:set"))
            cbhvr = etree.SubElement(set_el, qn("p:cBhvr"))
            etree.SubElement(cbhvr, qn("p:cTn"), id=next_id(), dur="1", fill="hold")
            tgt = etree.SubElement(cbhvr, qn("p:tgtEl"))
            sp_tgt = etree.SubElement(tgt, qn("p:spTgt"), spid=str(spid))
            tx_el = etree.SubElement(sp_tgt, qn("p:txEl"))
            etree.SubElement(tx_el, qn("p:pRg"), st=str(p_idx), end=str(p_idx))
            attr_lst = etree.SubElement(cbhvr, qn("p:attrNameLst"))
            attr_nm = etree.SubElement(attr_lst, qn("p:attrName"))
            attr_nm.text = "style.visibility"
            to_el = etree.SubElement(set_el, qn("p:to"))
            etree.SubElement(to_el, qn("p:strVal"), val="visible")

            # 2) Optional Kosslyn Salience dim on previously discussed bullet paragraph
            if dim_after and step_idx > 0:
                prev_spid, prev_p_idx = targets[step_idx - 1]
                dim_par = etree.SubElement(grp_children, qn("p:par"))
                dim_ctn = etree.SubElement(
                    dim_par,
                    qn("p:cTn"),
                    id=next_id(),
                    presetID="19",
                    presetClass="emph",
                    presetSubtype="0",
                    fill="hold",
                    nodeType="withEffect",
                )
                dim_st = etree.SubElement(dim_ctn, qn("p:stCondLst"))
                etree.SubElement(dim_st, qn("p:cond"), delay="0")
                dim_children = etree.SubElement(dim_ctn, qn("p:childTnLst"))

                anim_clr = etree.SubElement(dim_children, qn("p:animClr"), clrSpc="rgb")
                d_cbhvr = etree.SubElement(anim_clr, qn("p:cBhvr"))
                etree.SubElement(d_cbhvr, qn("p:cTn"), id=next_id(), dur="250", fill="hold")
                d_tgt = etree.SubElement(d_cbhvr, qn("p:tgtEl"))
                d_sp = etree.SubElement(d_tgt, qn("p:spTgt"), spid=str(prev_spid))
                d_tx = etree.SubElement(d_sp, qn("p:txEl"))
                etree.SubElement(d_tx, qn("p:pRg"), st=str(prev_p_idx), end=str(prev_p_idx))
                d_attr_lst = etree.SubElement(d_cbhvr, qn("p:attrNameLst"))
                d_attr_nm = etree.SubElement(d_attr_lst, qn("p:attrName"))
                d_attr_nm.text = "style.color"
                d_to = etree.SubElement(anim_clr, qn("p:to"))
                etree.SubElement(d_to, qn("a:srgbClr"), val=dim_hex)

        prev_cond = etree.SubElement(seq, qn("p:prevCondLst"))
        etree.SubElement(prev_cond, qn("p:cond"), evt="onPrev", delay="0")
        next_cond = etree.SubElement(seq, qn("p:nextCondLst"))
        etree.SubElement(next_cond, qn("p:cond"), evt="onNext", delay="0")

        bld_lst = etree.SubElement(timing, qn("p:bldLst"))
        for spid in bld_spids:
            etree.SubElement(bld_lst, qn("p:bldP"), spid=str(spid), grpId="0", build="p", uiExpand="1")

        ext_lst = sld_el.find(qn("p:extLst"))
        if ext_lst is not None:
            sld_el.insert(list(sld_el).index(ext_lst), timing)
        else:
            sld_el.append(timing)

    def _render_dark_sidebar_split(self, slide, sdata: Dict[str, Any]) -> None:
        """
        Institutional dark-sidebar analytical spread (29th layout, snapped 100% to 12x8 grid rails):
        Left C1..C4 full-height solid Primary monolith sidebar (white stacked title + hairline-separated KPIs);
        Right C5..C12 pure white canvas (top R1..R6 exhibit + bottom R7..R8 focal ratio & implication).
        """
        sb_rect = self.grid.cell(1, 4, 1, 8, label="DARK_SIDEBAR")
        sh_bg = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(0.0), Inches(0.0), Inches(sb_rect.right + 0.16), Inches(self.grid.spec.slide_height),
        )
        sh_bg.name = "DARK_SIDEBAR_MONOLITH"
        sh_bg.fill.solid()
        sh_bg.fill.fore_color.rgb = _rgb(self.vs.palette.primary)
        sh_bg.line.fill.background()
        _disable_shadow(sh_bg)

        # Left white stacked title locked strictly to C1 x R1..R3
        t_box = self.grid.cell(1, 4, 1, 3, label="SIDEBAR_TITLE")
        self._add_textbox(
            slide, t_box, str(sdata.get("title", "")),
            font_family=self.vs.fonts.display, font_size=22.0, bold=True,
            color_hex=self.vs.palette.paper, line_spacing=1.18, valign=MSO_ANCHOR.TOP,
        )
        # Hairline-separated sidebar KPIs cleanly stacked strictly on C1 x R4..R8
        s_metrics = list(sdata.get("sidebar_metrics") or sdata.get("metrics") or [])[:3]
        slot_rows = [(4, 1), (6, 1), (7, 1)]
        for idx_m, m in enumerate(s_metrics):
            r_start, _ = slot_rows[idx_m]
            m_rect = self.grid.cell(1, 4, r_start, 2, label=f"SIDEBAR_KPI_{idx_m + 1}")
            self._add_hairline(slide, m_rect.left, m_rect.top, m_rect.right, m_rect.top, pt_width=0.55, hex_color=self.vs.palette.hairline)
            tb = slide.shapes.add_textbox(Inches(m_rect.left), Inches(m_rect.top), Inches(m_rect.width), Inches(1.24))
            _disable_shadow(tb)
            tf = tb.text_frame
            tf.word_wrap = True
            tf.margin_left = tf.margin_right = tf.margin_bottom = Inches(0.0)
            tf.margin_top = Inches(0.10)
            p_lbl = tf.paragraphs[0]
            r_lbl = p_lbl.add_run()
            r_lbl.text = str(m.get("label", ""))
            r_lbl.font.name = self.vs.fonts.body
            r_lbl.font.size = Pt(11.5)
            r_lbl.font.color.rgb = _rgb(self.vs.palette.hairline)
            p_val = tf.add_paragraph()
            p_val.space_before = Pt(2)
            r_val = p_val.add_run()
            r_val.text = str(m.get("value", ""))
            r_val.font.name = self.vs.fonts.display
            r_val.font.size = Pt(22.0)
            r_val.font.bold = True
            r_val.font.color.rgb = _rgb(self.vs.palette.paper)
            if m.get("note"):
                p_nt = tf.add_paragraph()
                p_nt.space_before = Pt(2)
                r_nt = p_nt.add_run()
                r_nt.text = str(m["note"])
                r_nt.font.name = self.vs.fonts.body
                r_nt.font.size = Pt(11.5)
                r_nt.font.color.rgb = _rgb(self.vs.palette.hairline)

        # Right pure white analytical exhibit (C5..C12 x R1..R6, or R1..R8 if no bottom strip)
        bm = sdata.get("bottom_metric") or {}
        imp = str(sdata.get("implication") or sdata.get("bottom_takeaway") or "").strip()
        has_bot = bool(bm or imp)
        ex_rect = self.grid.cell(5, 8, 1, 6 if has_bot else 8, label="SIDEBAR_EXHIBIT")
        fig_path = self._resolve_figure(sdata, ex_rect)
        if fig_path is not None:
            pic = slide.shapes.add_picture(str(fig_path), Inches(ex_rect.left), Inches(ex_rect.top), width=Inches(ex_rect.width), height=Inches(ex_rect.height))
            _disable_shadow(pic)
            alt_s = str(sdata.get("alt_text") or sdata.get("title") or "Empirical exhibit").strip()
            pic._element.xpath(".//p:cNvPr")[0].set("descr", alt_s)
        elif sdata.get("table"):
            self._add_booktabs_table(slide, ex_rect, sdata["table"], compact=True)

        if has_bot:
            bot_top = self.grid.row_top(7)
            self._add_hairline(slide, ex_rect.left, bot_top, ex_rect.right, bot_top, pt_width=0.75, hex_color=self.vs.palette.hairline)
            if bm:
                bm_rect = self.grid.cell(5, 3, 7, 2, label="BOTTOM_RATIO")
                bm_txt = f"{bm.get('label', '')}\n{bm.get('value', '')}" + (f"\n{bm['note']}" if bm.get("note") else "")
                self._add_textbox(
                    slide, bm_rect, bm_txt,
                    font_family=self.vs.fonts.body, font_size=13.5, bold=True,
                    color_hex=self.vs.palette.accent, line_spacing=1.22, valign=MSO_ANCHOR.TOP,
                )
            if imp:
                imp_rect = self.grid.cell(8, 5, 7, 2, label="BOTTOM_IMPLICATION") if bm else self.grid.cell(5, 8, 7, 2, label="BOTTOM_IMPLICATION")
                self._add_textbox(
                    slide, imp_rect, imp,
                    font_family=self.vs.fonts.body, font_size=13.5,
                    color_hex=self.vs.palette.ink, line_spacing=1.25, valign=MSO_ANCHOR.TOP,
                )

    def _render_composed_grid(self, slide, sdata: Dict[str, Any]) -> None:
        """Pure-Python 12x8 grid fallback for the 4-axis `composed_grid` paradigm with strict sibling baseline lock."""
        self._place_content_title(slide, sdata["title"])
        comp = str(sdata.get("composition") or "split_65_35").lower()
        zones = [z for z in (sdata.get("zones") or []) if isinstance(z, dict)][:4]
        has_strip = bool(sdata.get("bottom_strip") or sdata.get("bottom_takeaway"))
        row_span = 5 if has_strip else 6

        if comp in ("split_35_65", "split_30_70") and len(zones) >= 2:
            rects = [self.grid.cell(1, 4, 3, row_span), self.grid.cell(5, 8, 3, row_span)]
            row_groups = [[0, 1]]
        elif comp == "split_50_50" and len(zones) >= 2:
            rects = [self.grid.cell(1, 6, 3, row_span), self.grid.cell(7, 6, 3, row_span)]
            row_groups = [[0, 1]]
        elif comp == "columns_3" and len(zones) >= 3:
            rects = [self.grid.cell(1, 4, 3, row_span), self.grid.cell(5, 4, 3, row_span), self.grid.cell(9, 4, 3, row_span)]
            row_groups = [[0, 1, 2]]
        elif comp == "grid_2x2" and len(zones) >= 2:
            rects = [
                self.grid.cell(1, 6, 3, 2), self.grid.cell(7, 6, 3, 2),
                self.grid.cell(1, 6, 6, 3), self.grid.cell(7, 6, 6, 3),
            ][: len(zones)]
            row_groups = [[0, 1], [2, 3]]
        elif comp == "stack_top_bottom" and len(zones) >= 3:
            rects = [self.grid.cell(1, 12, 3, 2), self.grid.cell(1, 6, 5, 3), self.grid.cell(7, 6, 5, 3)]
            row_groups = [[0], [1, 2]]
        elif len(zones) >= 2:
            rects = [self.grid.cell(1, 8, 3, row_span), self.grid.cell(9, 4, 3, row_span)]
            row_groups = [[0, 1]]
        else:
            rects = [self.grid.cell(1, 12, 3, row_span)]
            row_groups = [[0]]

        # Lock top text baseline across every row that mixes open & tinted/outlined/dashed/solid zones!
        boxed_row_indices: set[int] = set()
        for grp in row_groups:
            if any(
                i < len(zones) and str(zones[i].get("surface") or "open").lower() != "open"
                for i in grp
            ):
                boxed_row_indices.update(grp)

        for idx_z, (zn, rc) in enumerate(zip(zones, rects)):
            surf = str(zn.get("surface") or "open").lower()
            is_boxed = surf != "open"
            is_focal = bool(zn.get("focal", False))
            top_pad = 0.16 if idx_z in boxed_row_indices else 0.0
            side_pad = 0.16 if is_boxed else 0.0

            if is_boxed:
                bg_sh = slide.shapes.add_shape(
                    MSO_SHAPE.RECTANGLE, Inches(rc.left), Inches(rc.top), Inches(rc.width), Inches(rc.height)
                )
                bg_sh.name = "STRUCTURAL_SOLID_BAR" if surf == "solid_primary" else "STRUCTURAL_OUTLINE_BOX"
                _disable_shadow(bg_sh)
                if surf == "solid_primary":
                    bg_sh.fill.solid()
                    bg_sh.fill.fore_color.rgb = _rgb(self.vs.palette.primary)
                    bg_sh.line.fill.background()
                elif surf == "tinted":
                    bg_sh.fill.solid()
                    fill_hx = self.vs.palette.get_entity_tints()[2] if is_focal else self.vs.palette.table_tint
                    bg_sh.fill.fore_color.rgb = _rgb(fill_hx)
                    bg_sh.line.fill.background()
                else:
                    bg_sh.fill.solid()
                    bg_sh.fill.fore_color.rgb = _rgb(self.vs.palette.paper)
                    bg_sh.line.color.rgb = _rgb(self.vs.palette.accent if (is_focal or surf == "dashed") else self.vs.palette.primary)
                    bg_sh.line.width = Pt(1.1)
                    if surf == "dashed":
                        ln = bg_sh._element.xpath(".//a:ln")
                        if ln:
                            prst = etree.SubElement(ln[0], qn("a:prstDash"))
                            prst.set("val", "dash")

            fig_p = self._resolve_figure(zn, rc)
            if fig_p is not None:
                pic = slide.shapes.add_picture(str(fig_p), Inches(rc.left), Inches(rc.top), width=Inches(rc.width), height=Inches(rc.height))
                _disable_shadow(pic)
                pic._element.xpath(".//p:cNvPr")[0].set("descr", str(zn.get("header") or sdata.get("title") or "Figure"))
            elif zn.get("table"):
                self._add_booktabs_table(slide, rc, zn["table"], compact=True)
            else:
                # Render unified single-frame header + subhead + metrics + bullets/text anchored at rc.top
                # with identical `margin_top_in = top_pad` across all sibling columns so headers lock flush!
                ink_col = self.vs.palette.paper if surf == "solid_primary" else self.vs.palette.ink
                hdr_col = self.vs.palette.paper if surf == "solid_primary" else (self.vs.palette.accent if is_focal else self.vs.palette.primary)
                sub_col = self.vs.palette.dark_accent or self.vs.palette.paper if surf == "solid_primary" else self.vs.palette.accent
                tb = slide.shapes.add_textbox(Inches(rc.left), Inches(rc.top), Inches(rc.width), Inches(rc.height))
                _disable_shadow(tb)
                tf = tb.text_frame
                tf.word_wrap = True
                tf.vertical_anchor = MSO_ANCHOR.TOP
                tf.margin_left = Inches(side_pad)
                tf.margin_right = Inches(side_pad)
                tf.margin_top = Inches(top_pad)
                tf.margin_bottom = Inches(0.08)
                first_p = True

                def _next_p():
                    nonlocal first_p
                    p_obj = tf.paragraphs[0] if first_p else tf.add_paragraph()
                    first_p = False
                    return p_obj

                if zn.get("header"):
                    p_h = _next_p()
                    p_h.space_after = Pt(4)
                    rh = p_h.add_run()
                    rh.text = str(zn["header"])
                    rh.font.name = self.vs.fonts.body
                    rh.font.size = Pt(14.5)
                    rh.font.bold = True
                    rh.font.color.rgb = _rgb(hdr_col)
                if zn.get("subhead"):
                    p_s = _next_p()
                    p_s.space_after = Pt(8)
                    rs = p_s.add_run()
                    rs.text = str(zn["subhead"])
                    rs.font.name = self.vs.fonts.body
                    rs.font.size = Pt(12.0)
                    rs.font.bold = True
                    rs.font.color.rgb = _rgb(sub_col)
                for m in list(zn.get("metrics") or [])[:4]:
                    p_mv = _next_p()
                    p_mv.space_before = Pt(4)
                    p_mv.space_after = Pt(1)
                    rmv = p_mv.add_run()
                    rmv.text = str(m.get("value", ""))
                    rmv.font.name = self.vs.fonts.display
                    rmv.font.size = Pt(28.0)
                    rmv.font.bold = True
                    rmv.font.color.rgb = _rgb(self.vs.palette.paper if surf == "solid_primary" else self.vs.palette.accent)
                    if m.get("label"):
                        p_ml = _next_p()
                        p_ml.space_after = Pt(2)
                        rml = p_ml.add_run()
                        rml.text = str(m["label"])
                        rml.font.name = self.vs.fonts.body
                        rml.font.size = Pt(13.0)
                        rml.font.bold = True
                        rml.font.color.rgb = _rgb(hdr_col)
                    if m.get("note"):
                        p_mn = _next_p()
                        p_mn.space_after = Pt(6)
                        rmn = p_mn.add_run()
                        rmn.text = str(m["note"])
                        rmn.font.name = self.vs.fonts.body
                        rmn.font.size = Pt(12.0)
                        rmn.font.color.rgb = _rgb(self.vs.palette.muted if surf != "solid_primary" else self.vs.palette.paper)
                for b in list(zn.get("bullets") or [])[:4]:
                    p_b = _next_p()
                    p_b.space_before = Pt(3)
                    p_b.space_after = Pt(5)
                    p_b.line_spacing = 1.25
                    _set_paragraph_indent(
                        p_b,
                        0.20,
                        -0.20,
                        bullet_char="•",
                        bullet_color_hex=self.vs.palette.accent if surf != "solid_primary" else self.vs.palette.paper,
                        bullet_font=self.vs.fonts.body,
                    )
                    if isinstance(b, dict):
                        if b.get("lead_in"):
                            rl = p_b.add_run()
                            sep = "：" if any("\u4e00" <= ch <= "\u9fff" for ch in str(b["lead_in"])) else ": "
                            rl.text = f"{b['lead_in']}{sep}"
                            rl.font.name = self.vs.fonts.body
                            rl.font.size = Pt(13.5)
                            rl.font.bold = True
                            rl.font.color.rgb = _rgb(hdr_col)
                        rt = p_b.add_run()
                        rt.text = str(b.get("text", ""))
                        rt.font.name = self.vs.fonts.body
                        rt.font.size = Pt(13.5)
                        rt.font.bold = False
                        rt.font.color.rgb = _rgb(ink_col)
                    else:
                        rt = p_b.add_run()
                        rt.text = str(b)
                        rt.font.name = self.vs.fonts.body
                        rt.font.size = Pt(13.5)
                        rt.font.bold = False
                        rt.font.color.rgb = _rgb(ink_col)
                if zn.get("text"):
                    p_t = _next_p()
                    p_t.line_spacing = 1.28
                    rt = p_t.add_run()
                    rt.text = str(zn["text"])
                    rt.font.name = self.vs.fonts.body
                    rt.font.size = Pt(14.0)
                    rt.font.color.rgb = _rgb(ink_col)

        if has_strip:
            b_st = sdata.get("bottom_strip")
            b_txt = str(b_st.get("text") if isinstance(b_st, dict) else sdata.get("bottom_takeaway") or "").strip()
            if b_txt:
                rc_b = self.grid.cell(1, 12, 8, 1)
                self._add_hairline(slide, rc_b.left, rc_b.top, rc_b.right, rc_b.top, pt_width=1.0, hex_color=self.vs.palette.primary)
                self._add_textbox(slide, rc_b, b_txt, font_family=self.vs.fonts.body, font_size=13.5, bold=True, color_hex=self.vs.palette.primary, margin_top_in=0.06)

    def _render_magazine_spread(self, slide, sdata: Dict[str, Any]) -> None:
        """Pure-Python 12x8 grid fallback for International Magazine Spread (`magazine_spread`)."""
        self._place_content_title(slide, sdata["title"], col_span=12, max_pt=30.0)
        rc_left = self.grid.cell(1, 5, 3, 6)
        rc_right = self.grid.cell(7, 6, 3, 6)
        vx = (rc_left.right + rc_right.left) / 2.0
        self._add_hairline(slide, vx, rc_left.top, vx, rc_left.bottom, pt_width=0.75, hex_color=self.vs.palette.hairline)

        l_paras: List[Dict[str, Any]] = []
        if sdata.get("hero_stat") or sdata.get("kpi_value"):
            l_paras.append({
                "text": str(sdata.get("hero_stat") or sdata.get("kpi_value") or ""),
                "font_family": self.vs.fonts.display,
                "font_size": 68.0,
                "bold": True,
                "color_hex": self.vs.palette.accent,
                "line_spacing": 0.98,
                "space_after": 10.0,
            })
            if sdata.get("hero_label") or sdata.get("kpi_label"):
                l_paras.append({
                    "text": str(sdata.get("hero_label") or sdata.get("kpi_label") or ""),
                    "font_family": self.vs.fonts.body,
                    "font_size": 18.0,
                    "bold": True,
                    "color_hex": self.vs.palette.primary,
                    "line_spacing": 1.25,
                    "space_after": 8.0,
                })
            if sdata.get("hero_caption"):
                l_paras.append({
                    "text": str(sdata["hero_caption"]),
                    "font_family": self.vs.fonts.body,
                    "font_size": 14.5,
                    "color_hex": self.vs.palette.ink,
                    "line_spacing": 1.35,
                })
        elif sdata.get("pull_quote"):
            l_paras.append({
                "text": str(sdata["pull_quote"]),
                "font_family": self.vs.fonts.display,
                "font_size": 24.0,
                "bold": True,
                "color_hex": self.vs.palette.primary,
                "line_spacing": 1.32,
                "space_after": 12.0,
            })
            if sdata.get("quote_attribution"):
                l_paras.append({
                    "text": str(sdata["quote_attribution"]),
                    "font_family": self.vs.fonts.body,
                    "font_size": 13.5,
                    "bold": True,
                    "color_hex": self.vs.palette.accent,
                })
        if l_paras:
            self._add_rich_cell_textbox(slide, rc_left, l_paras, valign=MSO_ANCHOR.TOP)

        if sdata.get("chart_spec") or sdata.get("figure_path"):
            fig_h = rc_right.height * (0.55 if (sdata.get("table") or sdata.get("bullets")) else 1.0)
            self._place_visual_into_rect(slide, Rect(rc_right.left, rc_right.top, rc_right.width, fig_h), sdata)
            rem_top = rc_right.top + fig_h + 0.14
        else:
            rem_top = rc_right.top
        r_bullets = list(sdata.get("bullets") or sdata.get("takeaways") or sdata.get("right_bullets") or [])
        if r_bullets and rem_top < rc_right.bottom - 0.5:
            self._add_beamer_bullets(
                slide,
                Rect(rc_right.left, rem_top, rc_right.width, rc_right.bottom - rem_top),
                r_bullets,
                font_size=15.0,
                space_after_pt=8.0,
            )

    # =========================================================================
    # BUILD ORCHESTRATOR
    # =========================================================================

    def build(self, output_path: Path) -> Path:
        slides_data: List[Dict[str, Any]] = self.spec.get("slides") or []
        total = len(slides_data)
        dispatch = {
            "cover_editorial": self._render_cover_editorial,
            "section_monolith": self._render_section_monolith,
            "thesis_asymmetric_split": self._render_thesis_asymmetric_split,
            "empirical_figure_dominant": self._render_empirical_figure_dominant,
            "booktabs_table_spread": self._render_booktabs_table_spread,
            "equation_derivation": self._render_equation_derivation,
            "two_column_contrast": self._render_two_column_contrast,
            "horizontal_ledger": self._render_horizontal_ledger,
            "kpi_metric_lead": self._render_kpi_metric_lead,
            "matrix_framework": self._render_matrix_framework,
            "timeline_process": self._render_timeline_process,
            "conclusion_synthesis": self._render_conclusion_synthesis,
            "gantt_roadmap": self._render_gantt_roadmap,
            "wbs_hierarchy": self._render_wbs_hierarchy,
            "cpm_network": self._render_cpm_network,
            "raci_matrix": self._render_raci_matrix,
            "stage_gate": self._render_stage_gate,
            "multi_panel_charts": self._render_multi_panel_charts,
            "kpi_architecture_split": self._render_kpi_architecture_split,
            "small_multiples_grid": self._render_small_multiples_grid,
            "executive_matrix_summary": self._render_executive_matrix_summary,
            "strategy_evidence_split": self._render_strategy_evidence_split,
            "swimlane_strategy_matrix": self._render_swimlane_strategy_matrix,
            "research_report_synthesis": self._render_research_report_synthesis,
            "team_platform_grid": self._render_team_platform_grid,
            "regression_visual_split": self._render_regression_visual_split,
            "table_chart_diagnosis": self._render_table_chart_diagnosis,
            "curve_minibar_dashboard": self._render_curve_minibar_dashboard,
            "dark_sidebar_split": self._render_dark_sidebar_split,
            "composed_grid": self._render_composed_grid,
            "magazine_spread": self._render_magazine_spread,
        }

        deck_reveal = bool(self.spec.get("progressive_reveal", False))
        deck_dim = bool(self.spec.get("dim_after_reveal", False))
        _editorial_logic_types = {
            "editorial_parallel",
            "editorial_hub",
            "editorial_process",
            "editorial_cycle",
            "editorial_pyramid",
            "tonal_chevron_flow",
        }

        for idx, sdata in enumerate(slides_data, start=1):
            layout_name = sdata.get("layout", "thesis_asymmetric_split")
            if layout_name not in dispatch:
                raise ValueError(
                    f"Slide {idx}: unknown layout archetype {layout_name!r}. Valid: {sorted(dispatch.keys())}"
                )
            cs_obj = sdata.get("chart_spec") if isinstance(sdata.get("chart_spec"), dict) else {}
            cs_type = str(cs_obj.get("type") or "")
            if layout_name == "composed_grid":
                layout_sig = f"composed_grid:{sdata.get('composition', 'split_65_35')}:{sdata.get('divider', 'whitespace')}"
            elif layout_name == "empirical_figure_dominant" and cs_type in _editorial_logic_types:
                sub_v = str(cs_obj.get("variant") or cs_obj.get("direction") or "std").lower()
                layout_sig = f"logic_graphic:{cs_type}:{sub_v}"
            else:
                layout_sig = layout_name
            slide = self._new_slide(layout_sig, idx, total, sdata)
            dispatch[layout_name](slide, sdata)
            if bool(sdata.get("progressive_reveal", deck_reveal)):
                self._apply_progressive_reveal(slide, dim_after=bool(sdata.get("dim_after_reveal", deck_dim)))

        # Strip shadows across ALL themes AND synchronize macOS-native OOXML fonts (<a:latin>/<a:ea>/<a:cs>, lang, endParaRPr, theme fontScheme)
        self._strip_theme_shadows()
        finalize_pptx_mac_fonts(self.prs, self.vs.fonts.display, self.vs.fonts.body)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(output_path))
        return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Build grid-positioned academic editorial PPTX from deck.json.")
    parser.add_argument("deck_json", type=Path, help="Input deck JSON specification")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output .pptx file path")
    parser.add_argument("--debug-grid", action="store_true", help="Overlay 12x8 grid guide hairlines (debug only)")
    args = parser.parse_args()

    spec = json.loads(args.deck_json.read_text(encoding="utf-8"))
    builder = EditorialDeckBuilder(spec, base_dir=args.deck_json.parent, debug_grid=args.debug_grid)
    out = builder.build(args.output)
    print(
        f"[OK] Built academic editorial deck -> {out} | "
        f"slides={len(spec.get('slides', []))} | palette={builder.vs.palette.name} | fonts={builder.vs.fonts.name}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

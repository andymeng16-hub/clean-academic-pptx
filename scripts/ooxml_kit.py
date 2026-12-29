#!/usr/bin/env python3
"""
Shared OOXML Primitives & Native Chart / Progressive Reveal Kit (scripts/ooxml_kit.py)

Single Source of Truth for Stage 4 OOXML features shared across BOTH:
  - HTML+SVG Playwright Engine (`html_to_pptx.py`)
  - Pure-Python 12x8 Grid Engine (`build_academic_deck.py`)

Provides:
  1. `add_native_editable_chart`: Builds 100% native PowerPoint `<c:chart>` XML
     (embedded Excel sheet for right-click "Edit Data") for bar_comparison,
     line_series, clustered_diff_bar, and stacked_bar_cagr — stripped of all
     Office default clutter and locked strictly to the deck's WCAG palette.
  2. `apply_progressive_reveal`: Unified ECMA-376 `<p:timing>` builder supporting
     BOTH multi-paragraph Beamer frames (Python engine) AND per-bullet / per-zone
     native shapes (HTML->PPTX engine), with subtle Appear + optional `dim_after`.
  3. `set_slide_speaker_notes` & `set_shape_alt_text`: Consistent metadata hooks.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from lxml import etree
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from design_tokens import VisualSystem, hex_to_rgb

NATIVE_EDITABLE_CHART_TYPES = {
    "bar_comparison",
    "line_series",
    "clustered_diff_bar",
    "stacked_bar_cagr",
}


def _rgb(hex_color: str) -> RGBColor:
    return RGBColor(*hex_to_rgb(hex_color))


def _blend_hex(fg_hex: str, bg_hex: str, alpha: float) -> str:
    fr, fg, fb = hex_to_rgb(fg_hex)
    br, bg, bb = hex_to_rgb(bg_hex)
    a = max(0.0, min(1.0, float(alpha)))
    return f"#{int(round(fr * a + br * (1 - a))):02X}{int(round(fg * a + bg * (1 - a))):02X}{int(round(fb * a + bb * (1 - a))):02X}"


def set_shape_alt_text(shape: Any, alt_text: str) -> None:
    """Stamp WCAG / UCSD accessible `descr` Alt Text onto any Picture, Shape, or GraphicFrame."""
    clean = " ".join(str(alt_text or "").split()).strip()
    if not clean:
        return
    el = shape._element
    for tag in ("p:nvPicPr", "p:nvSpPr", "p:nvGraphicFramePr"):
        nv = el.find(qn(tag))
        if nv is not None:
            cnv = nv.find(qn("p:cNvPr"))
            if cnv is not None:
                cnv.set("descr", clean)
                return


def set_slide_speaker_notes(slide: Any, notes_text: str) -> None:
    """Attach presenter speaker notes cleanly to a slide's notes pane."""
    txt = str(notes_text or "").strip()
    if not txt:
        return
    try:
        tf = slide.notes_slide.notes_text_frame
        tf.text = txt
    except Exception:
        pass


def is_native_chart_eligible(chart_spec: Optional[Dict[str, Any]], deck_native_charts: bool = False) -> bool:
    """
    Return True when a chart should be emitted as a native PowerPoint `<c:chart>`
    (right-click editable Excel data) rather than a static vector/SVG graphic.
    Custom curved callout boxes / oval highlight rings / inline annotations keep SVG fidelity
    unless the author explicitly forces `chart_spec.native_chart = True`.
    """
    if not isinstance(chart_spec, dict):
        return False
    ctype = str(chart_spec.get("type") or "")
    if ctype not in NATIVE_EDITABLE_CHART_TYPES:
        return False
    if chart_spec.get("native_chart") is False:
        return False
    if chart_spec.get("native_chart") is True:
        return True
    if not deck_native_charts:
        return False
    # Auto-opt-in only when no bespoke SVG-only callout overlays would be lost
    if chart_spec.get("callout_box") or chart_spec.get("annotations"):
        return False
    return True


def _strip_chart_line_and_fill(chart_space_el: etree._Element) -> None:
    """Remove default PowerPoint outer chart frame border & drop shadow."""
    sp_pr = chart_space_el.find(qn("c:spPr"))
    if sp_pr is None:
        sp_pr = etree.SubElement(chart_space_el, qn("c:spPr"))
    for child in list(sp_pr):
        sp_pr.remove(child)
    etree.SubElement(sp_pr, qn("a:noFill"))
    ln = etree.SubElement(sp_pr, qn("a:ln"))
    etree.SubElement(ln, qn("a:noFill"))
    etree.SubElement(sp_pr, qn("a:effectLst"))


def _style_axis(axis: Any, vs: VisualSystem, *, show_gridlines: bool, show_line: bool, num_fmt: Optional[str] = None) -> None:
    try:
        axis.tick_labels.font.name = vs.fonts.body
        axis.tick_labels.font.size = Pt(11.5)
        axis.tick_labels.font.color.rgb = _rgb(vs.palette.ink)
        if num_fmt:
            axis.tick_labels.number_format = num_fmt
            axis.tick_labels.number_format_is_linked = False
    except Exception:
        pass
    try:
        axis.has_major_gridlines = show_gridlines
        if show_gridlines:
            gl = axis.major_gridlines
            gl.format.line.color.rgb = _rgb(vs.palette.hairline)
            gl.format.line.width = Pt(0.55)
    except Exception:
        pass
    try:
        if show_line:
            axis.format.line.color.rgb = _rgb(vs.palette.primary)
            axis.format.line.width = Pt(0.95)
        else:
            axis.format.line.fill.background()
    except Exception:
        pass


def add_native_editable_chart(
    slide: Any,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    chart_spec: Dict[str, Any],
    vs: VisualSystem,
) -> Any:
    """
    Insert a 100% native PowerPoint `<c:chart>` with embedded Excel workbook so
    presenters can right-click "Edit Data" directly in PowerPoint / Keynote / WPS,
    styled strictly to the locked single-palette Rule 04 editorial system.
    """
    ctype = str(chart_spec.get("type") or "bar_comparison")
    p = vs.palette
    e_cols = p.get_entity_colors()
    chart_data = CategoryChartData()

    # Determine chart type & populate data cleanly
    if ctype == "bar_comparison":
        labels = [str(x) for x in (chart_spec.get("labels") or [])]
        values = [float(v) for v in (chart_spec.get("values") or [])]
        orient = str(chart_spec.get("orientation") or "horizontal").lower()
        xl_type = XL_CHART_TYPE.COLUMN_CLUSTERED if orient == "vertical" else XL_CHART_TYPE.BAR_CLUSTERED
        chart_data.categories = labels
        chart_data.add_series(str(chart_spec.get("series_label") or chart_spec.get("title") or "Value"), values)
    elif ctype == "line_series":
        labels = [str(x) for x in (chart_spec.get("x_labels") or chart_spec.get("periods") or chart_spec.get("labels") or [])]
        series_list = list(chart_spec.get("series") or [])
        xl_type = XL_CHART_TYPE.LINE_MARKERS if len(labels) <= 10 else XL_CHART_TYPE.LINE
        chart_data.categories = labels
        for idx, s in enumerate(series_list):
            ys = [float(v) for v in (s.get("y") or s.get("values") or [])]
            chart_data.add_series(str(s.get("label") or f"Series {idx + 1}"), ys)
    elif ctype == "clustered_diff_bar":
        labels = [str(x) for x in (chart_spec.get("categories") or chart_spec.get("labels") or [])]
        series_list = list(chart_spec.get("series") or [])
        xl_type = XL_CHART_TYPE.COLUMN_CLUSTERED
        chart_data.categories = labels
        for idx, s in enumerate(series_list):
            ys = [float(v) for v in (s.get("values") or [])]
            chart_data.add_series(str(s.get("label") or f"Group {idx + 1}"), ys)
    elif ctype == "stacked_bar_cagr":
        labels = [str(x) for x in (chart_spec.get("periods") or chart_spec.get("labels") or [])]
        series_list = list(chart_spec.get("series") or [])
        xl_type = XL_CHART_TYPE.COLUMN_STACKED
        chart_data.categories = labels
        for idx, s in enumerate(series_list):
            ys = [float(v) for v in (s.get("values") or [])]
            chart_data.add_series(str(s.get("label") or f"Segment {idx + 1}"), ys)
    else:
        raise ValueError(f"Unsupported native editable chart type: {ctype!r}")

    graphic_frame = slide.shapes.add_chart(
        xl_type,
        Inches(left_in),
        Inches(top_in),
        Inches(max(1.2, width_in)),
        Inches(max(0.9, height_in)),
        chart_data,
    )
    graphic_frame.name = f"NATIVE_CHART_{ctype.upper()}"
    chart = graphic_frame.chart
    _strip_chart_line_and_fill(chart._chartSpace)

    # Chart title (only when explicitly requested)
    if chart_spec.get("title"):
        chart.has_title = True
        tf_t = chart.chart_title.text_frame
        tf_t.text = str(chart_spec["title"])
        for para in tf_t.paragraphs:
            for r in para.runs:
                r.font.name = vs.fonts.body
                r.font.size = Pt(13.5)
                r.font.bold = True
                r.font.color.rgb = _rgb(p.primary)
    else:
        chart.has_title = False

    # Global font baseline
    chart.font.name = vs.fonts.body
    chart.font.size = Pt(11.5)

    # Leading-zero number format
    dec = int(chart_spec.get("decimals", 1))
    sfx = str(chart_spec.get("suffix", chart_spec.get("value_suffix", "")))
    zero_dec = ("0." + "0" * dec) if dec > 0 else "0"
    num_fmt = f'{zero_dec}"{sfx}"' if sfx else zero_dec

    # Legend only for multi-series charts
    multi = len(chart.series) > 1
    chart.has_legend = multi
    if multi:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.name = vs.fonts.body
        chart.legend.font.size = Pt(11.0)
        chart.legend.font.color.rgb = _rgb(p.ink)

    # Style plot & series strictly under Rule 04 single locked palette
    plot = chart.plots[0]
    if ctype == "bar_comparison":
        plot.gap_width = 78
        plot.has_data_labels = True
        dls = plot.data_labels
        dls.font.name = vs.fonts.body
        dls.font.size = Pt(12.0)
        dls.font.bold = True
        dls.font.color.rgb = _rgb(p.primary)
        dls.number_format = num_fmt
        dls.number_format_is_linked = False
        try:
            dls.position = XL_LABEL_POSITION.OUTSIDE_END
        except Exception:
            pass
        focal_idx = chart_spec.get("focal_index", 0)
        muted_hex = _blend_hex(p.primary, p.paper, 0.34)
        s0 = chart.series[0]
        for pt_i in range(len(chart_spec.get("values") or [])):
            pt = s0.points[pt_i]
            is_f = (focal_idx is not None and pt_i == int(focal_idx))
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = _rgb(p.accent if is_f else muted_hex)
            pt.format.line.fill.background()
    elif ctype == "line_series":
        series_list = list(chart_spec.get("series") or [])
        for s_i, ser in enumerate(chart.series):
            s_spec = series_list[s_i] if s_i < len(series_list) else {}
            is_f = bool(s_spec.get("focal", False))
            ent = s_spec.get("entity")
            col_hex = p.accent if is_f else (e_cols[int(ent) % len(e_cols)] if ent is not None else e_cols[s_i % len(e_cols)])
            ser.format.line.color.rgb = _rgb(col_hex)
            ser.format.line.width = Pt(2.4 if is_f else 1.8)
            ser.smooth = False
    else:
        plot.gap_width = 72
        plot.has_data_labels = True
        plot.data_labels.font.name = vs.fonts.body
        plot.data_labels.font.size = Pt(11.0)
        plot.data_labels.number_format = num_fmt
        plot.data_labels.number_format_is_linked = False
        series_list = list(chart_spec.get("series") or [])
        for s_i, ser in enumerate(chart.series):
            s_spec = series_list[s_i] if s_i < len(series_list) else {}
            is_f = bool(s_spec.get("focal", s_i == len(chart.series) - 1))
            col_hex = p.accent if is_f else e_cols[s_i % len(e_cols)]
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = _rgb(col_hex)
            ser.format.line.fill.background()

    # Clean Tufte axes
    is_horiz = (ctype == "bar_comparison" and str(chart_spec.get("orientation") or "horizontal").lower() != "vertical")
    _style_axis(chart.category_axis, vs, show_gridlines=False, show_line=True)
    _style_axis(chart.value_axis, vs, show_gridlines=True, show_line=False, num_fmt=num_fmt)
    if is_horiz:
        try:
            chart.category_axis.reverse_order = True
        except Exception:
            pass

    alt = str(chart_spec.get("alt_text") or chart_spec.get("title") or f"Native editable {ctype} chart")
    set_shape_alt_text(graphic_frame, alt)
    return graphic_frame


def apply_progressive_reveal(
    slide: Any,
    vs: VisualSystem,
    *,
    dim_after: bool = False,
    reveal_mode: str = "auto",
) -> int:
    """
    Unified ECMA-376 OOXML `<p:timing>` Progressive Reveal builder working identically on
    BOTH `html_to_pptx.py` AND `build_academic_deck.py`:
      - Mode 1 (Paragraph-level): Multi-paragraph Beamer bullet boxes reveal paragraph-by-paragraph.
      - Mode 2 (Shape-level): Individual bullet `<li>` textboxes (HTML->PPTX) or distinct content
        zones below the R1 title rail reveal one-by-one in clean reading order.
      - Uses subtle instant Appear (`presetID="1" presetClass="entr"`) — zero fly-ins or bounces.
      - When `dim_after=True`, dims each completed bullet smoothly to muted `palette.hairline`.
    Returns the number of timed reveal steps applied (0 if fewer than 2 targets).
    """
    # Collect targets as (spid, para_idx_or_None)
    # 1) First check for bulleted paragraphs (covers BOTH Python multi-para boxes AND HTML per-<li> boxes!)
    bullet_targets: List[Tuple[int, Optional[int], float, float]] = []
    bld_para_spids: List[int] = []
    seen_para_spids: set = set()

    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        top_in = (sh.top or 0) / 914400.0
        left_in = (sh.left or 0) / 914400.0
        if top_in < 1.05 or top_in > 6.72:
            continue  # Never hide R1 slide title or bottom Source/Folio rail!
        bu_indices = [
            p_i
            for p_i, para in enumerate(sh.text_frame.paragraphs)
            if para._p.find(qn("a:pPr")) is not None and para._p.find(qn("a:pPr")).find(qn("a:buChar")) is not None
        ]
        if bu_indices:
            spid = int(sh.shape_id)
            if len(bu_indices) > 1:
                if spid not in seen_para_spids:
                    seen_para_spids.add(spid)
                    bld_para_spids.append(spid)
                for p_i in bu_indices:
                    bullet_targets.append((spid, p_i, left_in, top_in + p_i * 0.01))
            else:
                # Single-bullet textbox (HTML->PPTX emits one native shape per <li>): target whole shape!
                bullet_targets.append((spid, None, left_in, top_in))

    targets: List[Tuple[int, Optional[int]]] = []
    if len(bullet_targets) >= 2 and reveal_mode != "zones":
        # Sort by column band (left half vs right half) then top-to-bottom for natural reading rhythm
        bullet_targets.sort(key=lambda t: (0 if t[2] < 6.4 else 1, round(t[3], 2), t[2]))
        targets = [(t[0], t[1]) for t in bullet_targets]
    elif reveal_mode in ("auto", "zones"):
        # Fallback for visual/table/metric slides without bullets: reveal main content exhibits/tables/metrics
        zone_targets: List[Tuple[int, float, float]] = []
        for sh in slide.shapes:
            top_in = (sh.top or 0) / 914400.0
            left_in = (sh.left or 0) / 914400.0
            w_in = (sh.width or 0) / 914400.0
            h_in = (sh.height or 0) / 914400.0
            if top_in < 1.15 or top_in > 6.65:
                continue
            if w_in < 0.45 or h_in < 0.25:
                continue  # Skip thin hairlines/rules/decorative ticks
            nm = (sh.name or "").upper()
            if "DARK_SIDEBAR" in nm or "STRUCTURAL_" in nm:
                continue
            if sh.has_table or sh.has_chart or sh.shape_type == 13:  # Table, Native Chart, Picture
                zone_targets.append((int(sh.shape_id), left_in, top_in))
        if len(zone_targets) >= 2:
            zone_targets.sort(key=lambda t: (0 if t[1] < 6.2 else 1, round(t[2], 2)))
            targets = [(t[0], None) for t in zone_targets]

    if len(targets) < 2:
        return 0

    sld_el = slide._element
    existing = sld_el.find(qn("p:timing"))
    if existing is not None:
        sld_el.remove(existing)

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

    dim_hex = vs.palette.hairline.lstrip("#").upper()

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

        # 1) Subtle Appear entrance on click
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
        if p_idx is not None:
            tx_el = etree.SubElement(sp_tgt, qn("p:txEl"))
            etree.SubElement(tx_el, qn("p:pRg"), st=str(p_idx), end=str(p_idx))
        attr_lst = etree.SubElement(cbhvr, qn("p:attrNameLst"))
        attr_nm = etree.SubElement(attr_lst, qn("p:attrName"))
        attr_nm.text = "style.visibility"
        to_el = etree.SubElement(set_el, qn("p:to"))
        etree.SubElement(to_el, qn("p:strVal"), val="visible")

        # 2) Optional subtle Kosslyn Salience dim on previously discussed bullet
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
            if prev_p_idx is not None:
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

    if bld_para_spids:
        bld_lst = etree.SubElement(timing, qn("p:bldLst"))
        for spid in bld_para_spids:
            etree.SubElement(bld_lst, qn("p:bldP"), spid=str(spid), grpId="0", build="p", uiExpand="1")

    ext_lst = sld_el.find(qn("p:extLst"))
    if ext_lst is not None:
        sld_el.insert(list(sld_el).index(ext_lst), timing)
    else:
        sld_el.append(timing)
    return len(targets)

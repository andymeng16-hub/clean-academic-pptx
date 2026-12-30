#!/usr/bin/env python3
"""
Art-Directed HTML + CSS + Inline SVG -> Playwright Chromium -> Native Editable PPTX Compiler
(scripts/html_to_pptx.py — clean-academic-pptx v5.0.0)

Supports BOTH:
  - Track A (Strong Models: Antigravity / Claude Code / Codex): Author bespoke 16:9 HTML + Inline SVG
    slides directly and compile via `html_to_pptx.py deck.html -o out.pptx --palette editorial_monograph --strict`
  - Track B (WorkBuddy / Fast Models): Author safe whitelisted `deck.json` -> `deck_to_html.py` -> `html_to_pptx.py`

Hard Mechanical Gates Enforced in `--strict` Mode:
  - Gate H1 (`R03-DOM-OVERFLOW`): Real Chromium `scrollHeight > 722` / `scrollWidth > 1282` & clipped-text check
  - Gate H2 (`R01/R02-CSS-SLOP`): Bans CSS `box-shadow`, CSS `gradient`, and rounded container cards
  - Gate H3 (`R04-HTML-COLOR-DRIFT`): Single-Palette Unified Color Lock across ALL slides (checks BOTH computed
    CSS colors AND every inline `<svg>` `fill`/`stroke` hex against `design_tokens.PALETTES[palette]`)
  - Gate H4 (`R06-ACADEMIC-VOICE`, optional `--audit-text`): Runs `audit_slide_text` checks on extracted DOM prose
  - Strips all hidden Office theme shadows (`ppt/theme/theme*.xml`) and embeds OOXML `alt_text` (`descr`)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from lxml import etree
from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import (  # noqa: E402
    PALETTES,
    Palette,
    finalize_pptx_mac_fonts,
    hex_to_rgb,
    is_valid_palette_or_family,
    resolve_palette_name,
)

SLIDE_W_PX = 1280.0
SLIDE_H_PX = 720.0
SLIDE_W_IN = 13.333333
SLIDE_H_IN = 7.5
PX_TO_IN = SLIDE_W_IN / SLIDE_W_PX
PX_TO_PT = 0.75  # Exact 960pt / 1280px = 0.75 pt / px

OFL_FONT_CANONICAL = {
    "noto serif cjk sc": "Noto Serif CJK SC",
    "source han serif sc": "Source Han Serif SC",
    "songti sc": "Noto Serif CJK SC",
    "hiragino mincho pron": "Noto Serif CJK SC",
    "noto sans cjk sc": "Noto Sans CJK SC",
    "source han sans sc": "Source Han Sans SC",
    "hiragino sans gb": "Noto Sans CJK SC",
    "pingfang sc": "Noto Sans CJK SC",
    "pingfang hk": "Noto Sans CJK SC",
    "source serif 4": "Source Serif 4",
    "source sans 3": "Source Sans 3",
    "pt serif": "PT Serif",
    "pt sans": "PT Sans",
    "pt mono": "PT Mono",
    "inter": "Inter",
    "libre baskerville": "Libre Baskerville",
    "baskerville": "Libre Baskerville",
}


def find_chrome_executable() -> Optional[str]:
    env_bin = os.environ.get("CLEAN_PPTX_CHROME")
    if env_bin and os.path.exists(env_bin):
        return env_bin
    for path in (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ):
        if os.path.exists(path):
            return path
    return None


def playwright_html_available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
    except ImportError:
        return False
    return find_chrome_executable() is not None


def _parse_rgba(css_color: Optional[str]) -> Tuple[int, int, int, float]:
    if not css_color or css_color in ("transparent", "none"):
        return (255, 255, 255, 0.0)
    s = css_color.strip()
    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        if len(h) == 6:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0)
    m = re.match(r"rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)", s)
    if not m:
        return (30, 33, 38, 1.0)
    r, g, b = int(round(float(m.group(1)))), int(round(float(m.group(2)))), int(round(float(m.group(3))))
    a = float(m.group(4)) if m.group(4) is not None else 1.0
    return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)), max(0.0, min(1.0, a)))


def _blend_on_bg(rgba: Tuple[int, int, int, float], bg_rgb: Tuple[int, int, int]) -> Tuple[int, int, int]:
    r, g, b, a = rgba
    if a >= 0.995:
        return (r, g, b)
    return (
        int(round(r * a + bg_rgb[0] * (1.0 - a))),
        int(round(g * a + bg_rgb[1] * (1.0 - a))),
        int(round(b * a + bg_rgb[2] * (1.0 - a))),
    )


def _rgb_to_hex(rgb: Tuple[int, int, int]) -> str:
    return f"{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"


def _color_belongs_to_palette(rgb: Tuple[int, int, int], pal: Palette) -> bool:
    """
    Verify that an RGB color belongs strictly to ONE locked palette:
    - Exact token or close blend (`t * token + (1-t) * paper/ink`) of primary, accent, chart_ramp, or entity_colors
    - Achromatic / architectural neutral grays (`max - min <= 20`)
    """
    r, g, b = rgb
    # Pure achromatic neutral grays (white, black, slate, mist, hairlines)
    if (max(r, g, b) - min(r, g, b)) <= 20:
        return True

    allowed_rgbs = [hex_to_rgb("#" + hx) for hx in pal.allowed_hex_codes()]
    paper_rgb = hex_to_rgb(pal.paper)
    ink_rgb = hex_to_rgb(pal.ink)

    for ar, ag, ab in allowed_rgbs:
        # Exact or near-exact token match
        if max(abs(r - ar), abs(g - ag), abs(b - ab)) <= 18:
            return True
        # Linear tint toward paper or shade toward ink (e.g. fill-opacity or blended tint)
        for anchor in (paper_rgb, ink_rgb):
            dr, dg, db = ar - anchor[0], ag - anchor[1], ab - anchor[2]
            denom = dr * dr + dg * dg + db * db
            if denom < 50:
                continue
            t = ((r - anchor[0]) * dr + (g - anchor[1]) * dg + (b - anchor[2]) * db) / denom
            if -0.05 <= t <= 1.08:
                tc = max(0.0, min(1.0, t))
                pr = anchor[0] + tc * dr
                pg = anchor[1] + tc * dg
                pb = anchor[2] + tc * db
                if max(abs(r - pr), abs(g - pg), abs(b - pb)) <= 22:
                    return True
    return False


def _clean_font_name(css_family: str) -> str:
    if not css_family:
        return "Noto Sans CJK SC"
    parts = [p.strip().strip("\"'") for p in css_family.split(",") if p.strip()]
    for p in parts:
        low = p.lower()
        if low in OFL_FONT_CANONICAL:
            return OFL_FONT_CANONICAL[low]
    for p in parts:
        low = p.lower()
        if low not in ("sans-serif", "serif", "monospace", "system-ui", "-apple-system", "blinkmacsystemfont"):
            return p
    return "Noto Sans CJK SC"


def _disable_shadow(shape) -> None:
    try:
        shape.shadow.inherit = False
    except Exception:
        pass
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is None:
        return
    for old in list(sp_pr.findall(qn("a:effectLst"))):
        sp_pr.remove(old)
    sp_pr.append(etree.Element(qn("a:effectLst")))


def _strip_theme_shadows(prs: Presentation) -> None:
    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    for rel in list(prs.part.package.iter_parts()):
        if "theme/theme" not in str(rel.partname):
            continue
        try:
            root = etree.fromstring(rel.blob)
        except Exception:
            continue
        changed = False
        for tag in ("a:outerShdw", "a:innerShdw", "a:prstShdw", "a:glow", "a:softEdge", "a:reflection"):
            for el in root.xpath(f".//{tag}", namespaces=ns):
                parent = el.getparent()
                if parent is not None:
                    parent.remove(el)
                    changed = True
        if changed:
            rel._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _set_picture_alt_text(pic, alt_text: str) -> None:
    if not alt_text:
        return
    nv = pic._element.xpath(".//p:nvPicPr/p:cNvPr")
    if nv:
        nv[0].set("descr", alt_text.strip())


def _set_cell_fill(cell, rgb: Optional[Tuple[int, int, int]]) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("a:noFill", "a:solidFill", "a:gradFill"):
        for old in list(tc_pr.findall(qn(tag))):
            tc_pr.remove(old)
    if rgb is None:
        tc_pr.append(etree.Element(qn("a:noFill")))
    else:
        sf = etree.SubElement(tc_pr, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val=_rgb_to_hex(rgb))


def _set_cell_border(cell, edge: str, width_pt: Optional[float], rgb: Optional[Tuple[int, int, int]], dashed: bool = False) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in list(tc_pr.findall(qn(f"a:{edge}"))):
        tc_pr.remove(old)
    ln = etree.SubElement(tc_pr, qn(f"a:{edge}"))
    if width_pt is None or width_pt <= 0.05 or rgb is None:
        etree.SubElement(ln, qn("a:noFill"))
        return
    ln.set("w", str(int(round(width_pt * 12700))))
    ln.set("cap", "flat")
    ln.set("cmpd", "sng")
    ln.set("algn", "ctr")
    sf = etree.SubElement(ln, qn("a:solidFill"))
    etree.SubElement(sf, qn("a:srgbClr"), val=_rgb_to_hex(rgb))
    etree.SubElement(ln, qn("a:prstDash"), val="dash" if dashed else "solid")


def _set_cell_margins(cell, left_in: float, right_in: float, top_in: float, bottom_in: float) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.set("marL", str(int(round(max(0.0, left_in) * 914400))))
    tc_pr.set("marR", str(int(round(max(0.0, right_in) * 914400))))
    tc_pr.set("marT", str(int(round(max(0.0, top_in) * 914400))))
    tc_pr.set("marB", str(int(round(max(0.0, bottom_in) * 914400))))


def _set_paragraph_bullet(p, bullet_char: str, bullet_rgb: Tuple[int, int, int], font_name: str) -> None:
    p_pr = p._p.get_or_add_pPr()
    p_pr.set("marL", str(int(round(0.18 * 914400))))
    p_pr.set("indent", str(int(round(-0.18 * 914400))))
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum", "a:buClr", "a:buFont", "a:buSzPct"):
        for old in list(p_pr.findall(qn(tag))):
            p_pr.remove(old)
    bu_clr = etree.SubElement(p_pr, qn("a:buClr"))
    etree.SubElement(bu_clr, qn("a:srgbClr"), val=_rgb_to_hex(bullet_rgb))
    etree.SubElement(p_pr, qn("a:buSzPct"), val="95000")
    etree.SubElement(p_pr, qn("a:buFont"), typeface=font_name)
    etree.SubElement(p_pr, qn("a:buChar"), char=bullet_char)


def _set_no_bullet(p) -> None:
    p_pr = p._p.get_or_add_pPr()
    p_pr.set("marL", "0")
    p_pr.set("indent", "0")
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for old in list(p_pr.findall(qn(tag))):
            p_pr.remove(old)
    etree.SubElement(p_pr, qn("a:buNone"))


DOM_EXTRACT_JS = r"""
(slideIndex) => {
  const slides = Array.from(document.querySelectorAll('section.slide, .slide'));
  const slide = slides[slideIndex];
  if (!slide) return null;

  const sRect = slide.getBoundingClientRect();
  const sStyle = window.getComputedStyle(slide);
  const INLINE_TAGS = new Set([
    'SPAN','STRONG','B','EM','I','U','SMALL','SUB','SUP','CODE','BR','A','MARK','ABBR','TIME','CITE'
  ]);

  const audits = { overflows: [], slop: [] };
  const observedColors = new Set();
  observedColors.add(sStyle.backgroundColor);

  if (slide.scrollHeight > sRect.height + 2 || slide.scrollWidth > sRect.width + 2) {
    audits.overflows.push(`Slide canvas overflow: scroll=${slide.scrollWidth}x${slide.scrollHeight} > box=${Math.round(sRect.width)}x${Math.round(sRect.height)}`);
  }

  let rasterCounter = 0;
  const items = [];

  function parseAlpha(col) {
    if (!col || col === 'transparent' || col === 'none') return 0;
    const m = col.match(/rgba?\([^,]+,[^,]+,[^,]+(?:,\s*([\d.]+))?\)/);
    if (!m) return 1;
    return m[1] !== undefined ? parseFloat(m[1]) : 1;
  }

  function isVisible(el, st) {
    if (!st) st = window.getComputedStyle(el);
    if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) < 0.02) return false;
    const r = el.getBoundingClientRect();
    if (r.width < 0.4 && r.height < 0.4) return false;
    return true;
  }

  function hasBlockChild(el) {
    const pst = window.getComputedStyle(el);
    const hasDirectText = Array.from(el.childNodes).some(
      n => n.nodeType === Node.TEXT_NODE && (n.nodeValue || '').trim().length > 0
    );
    if (!hasDirectText && el.children.length >= 2 && (pst.display.includes('flex') || pst.display.includes('grid'))) {
      return true;
    }
    for (const ch of el.children) {
      const tag = ch.tagName.toUpperCase();
      if (!INLINE_TAGS.has(tag)) return true;
      const cst = window.getComputedStyle(ch);
      if (cst.display === 'flex' || cst.display === 'inline-flex' || cst.display === 'grid' || cst.display === 'table') {
        return true;
      }
    }
    return false;
  }

  function extractRuns(rootEl) {
    const paragraphs = [[]];
    function walkInline(node) {
      if (node.nodeType === Node.TEXT_NODE) {
        const collapsed = (node.nodeValue || '').replace(/\s+/g, ' ');
        if (!collapsed) return;
        const parent = node.parentElement || rootEl;
        const pst = window.getComputedStyle(parent);
        observedColors.add(pst.color);
        paragraphs[paragraphs.length - 1].push({
          text: collapsed,
          fontFamily: pst.fontFamily,
          fontSizePx: parseFloat(pst.fontSize) || 16,
          fontWeight: parseInt(pst.fontWeight, 10) || 400,
          italic: pst.fontStyle === 'italic' || pst.fontStyle === 'oblique',
          color: pst.color,
          letterSpacingPx: pst.letterSpacing === 'normal' ? 0 : (parseFloat(pst.letterSpacing) || 0),
        });
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        const tag = node.tagName.toUpperCase();
        if (tag === 'BR') { paragraphs.push([]); return; }
        const nst = window.getComputedStyle(node);
        if (nst.display === 'none' || nst.visibility === 'hidden') return;
        for (const ch of node.childNodes) walkInline(ch);
      }
    }
    walkInline(rootEl);
    const cleaned = [];
    for (const runs of paragraphs) {
      if (!runs.length) continue;
      while (runs.length && !runs[0].text.trim()) runs.shift();
      while (runs.length && !runs[runs.length - 1].text.trim()) runs.pop();
      if (!runs.length) continue;
      runs[0].text = runs[0].text.replace(/^\s+/, '');
      runs[runs.length - 1].text = runs[runs.length - 1].text.replace(/\s+$/, '');
      if (runs.some(r => r.text.length > 0)) cleaned.push(runs);
    }
    return cleaned;
  }

  function extractTable(tblEl) {
    const tr = tblEl.getBoundingClientRect();
    const rows = Array.from(tblEl.querySelectorAll('tr'));
    if (!rows.length) return null;
    const firstCells = Array.from(rows[0].children).filter(c => c.tagName === 'TH' || c.tagName === 'TD');
    const colWidths = firstCells.map(c => c.getBoundingClientRect().width);
    const rowData = rows.map(row => {
      const rr = row.getBoundingClientRect();
      const cells = Array.from(row.children).filter(c => c.tagName === 'TH' || c.tagName === 'TD').map(cell => {
        const cst = window.getComputedStyle(cell);
        if (parseAlpha(cst.backgroundColor) > 0.02) observedColors.add(cst.backgroundColor);
        return {
          bg: cst.backgroundColor,
          bgAlpha: parseAlpha(cst.backgroundColor),
          borders: {
            top: { w: parseFloat(cst.borderTopWidth) || 0, c: cst.borderTopColor, a: parseAlpha(cst.borderTopColor), s: cst.borderTopStyle },
            bottom: { w: parseFloat(cst.borderBottomWidth) || 0, c: cst.borderBottomColor, a: parseAlpha(cst.borderBottomColor), s: cst.borderBottomStyle },
            left: { w: parseFloat(cst.borderLeftWidth) || 0, c: cst.borderLeftColor, a: parseAlpha(cst.borderLeftColor), s: cst.borderLeftStyle },
            right: { w: parseFloat(cst.borderRightWidth) || 0, c: cst.borderRightColor, a: parseAlpha(cst.borderRightColor), s: cst.borderRightStyle },
          },
          padL: parseFloat(cst.paddingLeft) || 0,
          padR: parseFloat(cst.paddingRight) || 0,
          padT: parseFloat(cst.paddingTop) || 0,
          padB: parseFloat(cst.paddingBottom) || 0,
          textAlign: cst.textAlign,
          verticalAlign: cst.verticalAlign,
          paragraphs: extractRuns(cell),
        };
      });
      return { height: rr.height, cells };
    });
    return { kind: 'table', x: tr.left - sRect.left, y: tr.top - sRect.top, w: tr.width, h: tr.height, colWidths, rows: rowData };
  }

  function walk(el, isRoot = false) {
    const st = window.getComputedStyle(el);
    if (!isVisible(el, st)) return;
    const tag = el.tagName.toUpperCase();
    const r = el.getBoundingClientRect();
    const relX = r.left - sRect.left;
    const relY = r.top - sRect.top;

    if (!isRoot && tag !== 'SVG') {
      if (st.boxShadow && st.boxShadow !== 'none') {
        audits.slop.push(`[R01-CSS-SHADOW] box-shadow on <${tag.toLowerCase()} class="${el.className}">`);
      }
      if (st.backgroundImage && st.backgroundImage.includes('gradient')) {
        audits.slop.push(`[R02-CSS-GRADIENT] CSS gradient on <${tag.toLowerCase()} class="${el.className}">`);
      }
      const br = parseFloat(st.borderTopLeftRadius) || 0;
      const isCircle = Math.abs(r.width - r.height) <= 3 && br >= Math.min(r.width, r.height) * 0.42;
      if (br > 2.5 && !isCircle && r.width > 24 && r.height > 24) {
        audits.slop.push(`[R01-CSS-ROUNDED] Rounded container (${br}px) on <${tag.toLowerCase()} class="${el.className}">`);
      }
    }

    if (el.hasAttribute('data-native-chart-b64')) {
      const innerSvg = el.querySelector('svg');
      if (innerSvg) {
        for (const node of innerSvg.querySelectorAll('*')) {
          const f = node.getAttribute('fill');
          const s = node.getAttribute('stroke');
          if (f && f.startsWith('#')) observedColors.add(f);
          if (s && s.startsWith('#')) observedColors.add(s);
        }
      }
      items.push({
        kind: 'native_chart',
        x: relX, y: relY, w: r.width, h: r.height,
        specB64: el.getAttribute('data-native-chart-b64'),
        altText: (el.getAttribute('data-alt') || '').trim(),
      });
      return;
    }

    if (el.hasAttribute('data-pptx-arrow')) {
      const dir = (el.getAttribute('data-pptx-arrow') || 'right').toLowerCase();
      const col = el.getAttribute('data-arrow-color') || st.color || st.borderTopColor || '#162B49';
      const sw = parseFloat(el.getAttribute('data-arrow-width') || '2.0') || 2.0;
      observedColors.add(col);
      items.push({
        kind: 'arrow',
        dir,
        x: relX, y: relY, w: r.width, h: r.height,
        c: col,
        strokeW: sw,
      });
      return;
    }

    if (tag === 'SVG' || tag === 'CANVAS' || tag === 'IMG' || el.getAttribute('data-pptx-raster') === 'true') {
      const rid = `s${slideIndex}_r${rasterCounter++}`;
      el.setAttribute('data-export-rid', rid);
      if (tag === 'SVG') {
        // Audit all inline SVG fill & stroke colors for single-palette lock!
        for (const node of el.querySelectorAll('*')) {
          const f = node.getAttribute('fill');
          const s = node.getAttribute('stroke');
          if (f && f.startsWith('#')) observedColors.add(f);
          if (s && s.startsWith('#')) observedColors.add(s);
        }
      }
      const titleNode = tag === 'SVG' ? el.querySelector('title') : null;
      const altText = el.getAttribute('aria-label') || el.getAttribute('alt') || el.getAttribute('data-alt') || (titleNode ? titleNode.textContent : '') || '';
      const genuineFigure = el.getAttribute('data-genuine-figure') === '1' || tag === 'IMG';
      items.push({ kind: 'raster', rid, tag: tag.toLowerCase(), x: relX, y: relY, w: r.width, h: r.height, altText: altText.trim(), genuineFigure });
      return;
    }

    if (tag === 'TABLE') {
      const tbl = extractTable(el);
      if (tbl) items.push(tbl);
      return;
    }

    if (!isRoot) {
      const bgAlpha = parseAlpha(st.backgroundColor);
      if (bgAlpha > 0.02) observedColors.add(st.backgroundColor);
      const bt = { w: parseFloat(st.borderTopWidth) || 0, c: st.borderTopColor, a: parseAlpha(st.borderTopColor), s: st.borderTopStyle };
      const bb = { w: parseFloat(st.borderBottomWidth) || 0, c: st.borderBottomColor, a: parseAlpha(st.borderBottomColor), s: st.borderBottomStyle };
      const bl = { w: parseFloat(st.borderLeftWidth) || 0, c: st.borderLeftColor, a: parseAlpha(st.borderLeftColor), s: st.borderLeftStyle };
      const br = { w: parseFloat(st.borderRightWidth) || 0, c: st.borderRightColor, a: parseAlpha(st.borderRightColor), s: st.borderRightStyle };

      const hasTop = bt.w >= 0.4 && bt.a > 0.02 && bt.s !== 'none';
      const hasBot = bb.w >= 0.4 && bb.a > 0.02 && bb.s !== 'none';
      const hasLeft = bl.w >= 0.4 && bl.a > 0.02 && bl.s !== 'none';
      const hasRight = br.w >= 0.4 && br.a > 0.02 && br.s !== 'none';
      for (const [hasB, bObj] of [[hasTop, bt], [hasBot, bb], [hasLeft, bl], [hasRight, br]]) {
        if (hasB) observedColors.add(bObj.c);
      }

      const allFourSame = hasTop && hasBot && hasLeft && hasRight &&
        Math.abs(bt.w - bb.w) < 0.2 && Math.abs(bt.w - bl.w) < 0.2 && bt.c === bb.c && bt.c === bl.c && bt.s === bb.s;
      const rad = parseFloat(st.borderTopLeftRadius) || 0;
      const isCircle = Math.abs(r.width - r.height) <= 3 && rad >= Math.min(r.width, r.height) * 0.42;

      const pptxName = el.getAttribute('data-pptx-name') || '';
      if (bgAlpha > 0.02 || allFourSame) {
        items.push({ kind: isCircle ? 'oval' : 'rect', x: relX, y: relY, w: r.width, h: r.height, bg: bgAlpha > 0.02 ? st.backgroundColor : null, border: allFourSame ? bt : null, name: pptxName });
      }
      if (!allFourSame) {
        if (hasTop)    items.push({ kind: 'line', x1: relX, y1: relY, x2: relX + r.width, y2: relY, w: bt.w, c: bt.c, dashed: bt.s === 'dashed' || bt.s === 'dotted' });
        if (hasBot)    items.push({ kind: 'line', x1: relX, y1: relY + r.height, x2: relX + r.width, y2: relY + r.height, w: bb.w, c: bb.c, dashed: bb.s === 'dashed' || bb.s === 'dotted' });
        if (hasLeft)   items.push({ kind: 'line', x1: relX, y1: relY, x2: relX, y2: relY + r.height, w: bl.w, c: bl.c, dashed: bl.s === 'dashed' || bl.s === 'dotted' });
        if (hasRight)  items.push({ kind: 'line', x1: relX + r.width, y1: relY, x2: relX + r.width, y2: relY + r.height, w: br.w, c: br.c, dashed: br.s === 'dashed' || br.s === 'dotted' });
      }
    }

    const blockKids = hasBlockChild(el);
    if (!isRoot && !blockKids) {
      const paragraphs = extractRuns(el);
      if (paragraphs.length) {
        if ((st.overflowY === 'hidden' || st.overflow === 'hidden') && el.scrollHeight > el.clientHeight + 3) {
          audits.overflows.push(`Clipped text in <${tag.toLowerCase()} class="${el.className}">: "${(el.innerText || '').slice(0, 32)}"`);
        }
        const padL = parseFloat(st.paddingLeft) || 0;
        const padR = parseFloat(st.paddingRight) || 0;
        const padT = parseFloat(st.paddingTop) || 0;
        const padB = parseFloat(st.paddingBottom) || 0;
        const fs = parseFloat(st.fontSize) || 16;
        const lhPx = parseFloat(st.lineHeight);
        const lineSpacing = (!isNaN(lhPx) && fs > 0) ? Math.max(1.0, Math.min(1.6, lhPx / fs)) : 1.2;

        let valign = 'top';
        if (st.display.includes('flex') && st.alignItems === 'center') valign = 'middle';
        else if (st.display.includes('flex') && st.alignItems === 'flex-end') valign = 'bottom';

        let bulletChar = el.getAttribute('data-bullet') || null;
        let bulletColor = el.getAttribute('data-bullet-color') || null;
        if (!bulletChar && tag === 'LI' && st.listStyleType !== 'none') bulletChar = '•';

        let textX = relX + padL;
        let textW = Math.max(8, r.width - padL - padR);
        if (bulletChar && tag === 'LI' && padL >= 12) {
          textX = relX;
          textW = Math.max(8, r.width - padR);
        }

        let isSingleLine = false;
        try {
          const rng = document.createRange();
          rng.selectNodeContents(el);
          const rects = Array.from(rng.getClientRects()).filter(cr => cr.width > 0.5 && cr.height > 0.5);
          if (rects.length) {
            isSingleLine = (Math.max(...rects.map(cr => cr.bottom)) - Math.min(...rects.map(cr => cr.top))) <= fs * 1.65;
          }
        } catch (e) {}

        items.push({
          kind: 'text', tag: tag.toLowerCase(),
          x: textX, y: relY + padT, w: textW, h: Math.max(8, r.height - padT - padB),
          textAlign: st.textAlign || 'left', valign, lineSpacing, isSingleLine,
          bulletChar, bulletColor, paragraphs,
        });
      }
      return;
    }

    for (const ch of el.children) walk(ch, false);
  }

  walk(slide, true);
  return {
    bg: sStyle.backgroundColor,
    items,
    audits,
    observedColors: Array.from(observedColors),
    bodyPalette: document.body.getAttribute('data-palette') || '',
    speakerNotesB64: slide.getAttribute('data-speaker-notes-b64') || '',
    progressiveReveal: slide.getAttribute('data-progressive-reveal') === '1',
    dimAfterReveal: slide.getAttribute('data-dim-after-reveal') === '1',
    revealMode: slide.getAttribute('data-reveal-mode') || 'auto',
  };
}
"""


def _render_contact_sheet(png_paths: Sequence[Path], out_path: Path, title_bar: str = "") -> Path:
    if not png_paths:
        return out_path
    cols = 2 if len(png_paths) <= 4 else 3
    rows = (len(png_paths) + cols - 1) // cols
    tw, th = 640, 360
    pad = 24
    top_h = 46 if title_bar else 0
    W = cols * tw + (cols + 1) * pad
    H = top_h + rows * th + (rows + 1) * pad
    sheet = Image.new("RGB", (W, H), (242, 243, 245))
    draw = ImageDraw.Draw(sheet)
    if title_bar:
        draw.text((pad, 14), title_bar, fill=(34, 37, 42))
    for i, p in enumerate(png_paths):
        r, c = divmod(i, cols)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        x0 = pad + c * (tw + pad)
        y0 = top_h + pad + r * (th + pad)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0, x0 + tw - 1, y0 + th - 1], outline=(205, 209, 216), width=1)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return out_path


def _add_native_text(slide, item: Dict[str, Any], bg_rgb: Tuple[int, int, int]) -> None:
    paragraphs = item.get("paragraphs") or []
    if not any((r.get("text") or "").strip() for para in paragraphs for r in para):
        return

    x_px = float(item["x"])
    y_px = float(item["y"])
    w_px = float(item["w"])
    h_px = float(item["h"])
    align_str = str(item.get("textAlign", "left")).lower()

    # Strictly clamp text boxes inside the 12x8 printable frame [64px .. 1216px] (0.667 .. 12.667 in)
    # whenever the source DOM element lives inside the printable canvas, eliminating right-margin bleed!
    in_printable = x_px >= 56.0 and (x_px + w_px) <= 1222.0
    min_left_px = 64.0 if (in_printable and x_px >= 63.0) else 0.0
    max_right_px = 1216.0 if in_printable else SLIDE_W_PX

    if item.get("isSingleLine"):
        extra_px = min(14.0, max(4.0, w_px * 0.018))
        if align_str in ("center", "-webkit-center"):
            new_x = max(min_left_px, x_px - extra_px * 0.5)
            new_r = min(max_right_px, x_px + w_px + extra_px * 0.5)
            x_px, w_px = new_x, max(w_px, new_r - new_x)
        elif align_str in ("right", "end"):
            new_x = max(min_left_px, x_px - extra_px)
            w_px = min(max_right_px - new_x, (x_px + w_px) - new_x)
            x_px = new_x
        else:
            w_px = min(max_right_px - x_px, w_px + extra_px)
    else:
        w_px = min(max_right_px - x_px, w_px + 2.0)
    h_px = min(SLIDE_H_PX - y_px, h_px + 3.0)

    tb = slide.shapes.add_textbox(
        Inches(x_px * PX_TO_IN),
        Inches(y_px * PX_TO_IN),
        Inches(max(0.08, w_px * PX_TO_IN)),
        Inches(max(0.08, h_px * PX_TO_IN)),
    )
    _disable_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE, "bottom": MSO_ANCHOR.BOTTOM}.get(
        item.get("valign", "top"), MSO_ANCHOR.TOP
    )
    pp_align = PP_ALIGN.CENTER if align_str in ("center", "-webkit-center") else (PP_ALIGN.RIGHT if align_str in ("right", "end") else PP_ALIGN.LEFT)

    line_sp = float(item.get("lineSpacing", 1.2))
    bullet_char = item.get("bulletChar")
    bullet_col_str = item.get("bulletColor")

    for p_idx, runs in enumerate(paragraphs):
        p = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
        p.alignment = pp_align
        p.line_spacing = line_sp
        p.space_before = p.space_after = Pt(0)
        if bullet_char and p_idx == 0:
            b_rgb = _blend_on_bg(_parse_rgba(bullet_col_str), bg_rgb) if bullet_col_str else _blend_on_bg(_parse_rgba(runs[0]["color"]), bg_rgb)
            _set_paragraph_bullet(p, bullet_char, b_rgb, _clean_font_name(runs[0].get("fontFamily", "")))
        else:
            _set_no_bullet(p)
        for r_spec in runs:
            r = p.add_run()
            r.text = r_spec["text"]
            r.font.name = _clean_font_name(r_spec.get("fontFamily", ""))
            r.font.size = Pt(round(float(r_spec["fontSizePx"]) * PX_TO_PT, 2))
            r.font.bold = int(r_spec.get("fontWeight", 400)) >= 600
            r.font.italic = bool(r_spec.get("italic", False))
            r.font.color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(r_spec.get("color")), bg_rgb))
            ls_px = float(r_spec.get("letterSpacingPx", 0.0))
            if abs(ls_px) >= 0.25:
                r._r.get_or_add_rPr().set("spc", str(int(round(ls_px * PX_TO_PT * 100))))


def _add_native_table(slide, item: Dict[str, Any], bg_rgb: Tuple[int, int, int]) -> None:
    rows = item.get("rows") or []
    if not rows:
        return
    n_rows, n_cols = len(rows), len(rows[0]["cells"])
    sh = slide.shapes.add_table(
        n_rows, n_cols,
        Inches(item["x"] * PX_TO_IN), Inches(item["y"] * PX_TO_IN),
        Inches(item["w"] * PX_TO_IN), Inches(item["h"] * PX_TO_IN),
    )
    _disable_shadow(sh)
    tbl = sh.table
    tbl_pr = tbl._tbl.tblPr
    if tbl_pr is not None:
        for attr in ("bandRow", "bandCol", "firstRow", "lastRow", "firstCol", "lastCol"):
            tbl_pr.set(attr, "0")
        sid = tbl_pr.find(qn("a:tableStyleId"))
        if sid is not None:
            tbl_pr.remove(sid)
    for ci, cw in enumerate((item.get("colWidths") or [])[:n_cols]):
        tbl.columns[ci].width = Inches(max(0.2, float(cw) * PX_TO_IN))
    for ri, r_obj in enumerate(rows):
        tbl.rows[ri].height = Inches(max(0.18, float(r_obj["height"]) * PX_TO_IN))
        for ci, c_obj in enumerate(r_obj["cells"][:n_cols]):
            cell = tbl.cell(ri, ci)
            if float(c_obj.get("bgAlpha", 0.0)) > 0.02:
                c_rgb = _blend_on_bg(_parse_rgba(c_obj["bg"]), bg_rgb)
                _set_cell_fill(cell, c_rgb)
                eff_bg = c_rgb
            else:
                _set_cell_fill(cell, None)
                eff_bg = bg_rgb
            _set_cell_margins(
                cell,
                float(c_obj.get("padL", 4.0)) * PX_TO_IN, float(c_obj.get("padR", 4.0)) * PX_TO_IN,
                float(c_obj.get("padT", 3.0)) * PX_TO_IN, float(c_obj.get("padB", 3.0)) * PX_TO_IN,
            )
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            borders = c_obj.get("borders") or {}
            for css_side, ox_edge in (("top", "lnT"), ("bottom", "lnB"), ("left", "lnL"), ("right", "lnR")):
                b = borders.get(css_side) or {}
                bw = float(b.get("w", 0.0))
                if bw >= 0.4 and float(b.get("a", 0.0)) > 0.02 and b.get("s") != "none":
                    _set_cell_border(cell, ox_edge, bw * PX_TO_PT, _blend_on_bg(_parse_rgba(b.get("c")), bg_rgb), dashed=(b.get("s") in ("dashed", "dotted")))
                else:
                    _set_cell_border(cell, ox_edge, None, None)
            align_str = str(c_obj.get("textAlign", "left")).lower()
            pp_align = PP_ALIGN.CENTER if align_str == "center" else (PP_ALIGN.RIGHT if align_str in ("right", "end") else PP_ALIGN.LEFT)
            tf = cell.text_frame
            tf.word_wrap = True
            for p_idx, runs in enumerate(c_obj.get("paragraphs") or []):
                p = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
                p.alignment = pp_align
                p.space_before = p.space_after = Pt(0)
                _set_no_bullet(p)
                for r_spec in runs:
                    r = p.add_run()
                    r.text = r_spec["text"]
                    r.font.name = _clean_font_name(r_spec.get("fontFamily", ""))
                    r.font.size = Pt(round(float(r_spec["fontSizePx"]) * PX_TO_PT, 2))
                    r.font.bold = int(r_spec.get("fontWeight", 400)) >= 600
                    r.font.italic = bool(r_spec.get("italic", False))
                    r.font.color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(r_spec.get("color")), eff_bg))


def compile_html_to_pptx(
    html_path: Path,
    output_pptx: Path,
    *,
    palette_name: Optional[str] = None,
    chrome_preview_dir: Optional[Path] = None,
    strict_audit: bool = False,
    audit_text: bool = False,
    mode: str = "paper_seminar",
) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright

    html_path = html_path.resolve()
    output_pptx = output_pptx.resolve()
    if chrome_preview_dir:
        chrome_preview_dir = chrome_preview_dir.resolve()
        chrome_preview_dir.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W_IN)
    prs.slide_height = Inches(SLIDE_H_IN)
    blank_layout = prs.slide_layouts[6]

    chrome_exe = find_chrome_executable()
    report: Dict[str, Any] = {
        "slides": [],
        "total_overflows": 0,
        "total_slop": 0,
        "color_drift": [],
        "text_issues": [],
        "chrome_pngs": [],
    }

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        with sync_playwright() as pw:
            launch_kwargs: Dict[str, Any] = {"headless": True}
            if chrome_exe:
                launch_kwargs["executable_path"] = chrome_exe
            browser = pw.chromium.launch(**launch_kwargs)
            page = browser.new_page(viewport={"width": int(SLIDE_W_PX), "height": int(SLIDE_H_PX)}, device_scale_factor=3)
            page.goto(html_path.as_uri(), wait_until="networkidle")
            page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")
            page.add_style_tag(
                content="""
                html, body { margin: 0 !important; padding: 0 !important; background: #FFFFFF !important; }
                section.slide, .slide {
                    width: 1280px !important; height: 720px !important;
                    margin: 0 !important; box-shadow: none !important;
                    position: relative !important; overflow: hidden !important;
                }
                """
            )
            n_slides = page.locator("section.slide, .slide").count()
            if n_slides == 0:
                browser.close()
                raise ValueError(f"No `<section class='slide'>` elements found in {html_path}")

            chrome_pngs: List[Path] = []
            resolved_pal: Optional[Palette] = (
                PALETTES[resolve_palette_name(palette_name)]
                if (palette_name and is_valid_palette_or_family(palette_name))
                else None
            )
            seen_drift: Set[str] = set()
            slide_bgs: Set[Tuple[int, int, int]] = set()

            for s_idx in range(n_slides):
                slide_loc = page.locator("section.slide, .slide").nth(s_idx)
                slide_loc.scroll_into_view_if_needed()
                if chrome_preview_dir:
                    c_png = chrome_preview_dir / f"chrome_slide_{s_idx + 1:02d}.png"
                    slide_loc.screenshot(path=str(c_png))
                    chrome_pngs.append(c_png)

                dom = page.evaluate(DOM_EXTRACT_JS, s_idx)
                if resolved_pal is None and is_valid_palette_or_family(str(dom.get("bodyPalette") or "")):
                    resolved_pal = PALETTES[resolve_palette_name(str(dom["bodyPalette"]))]

                slide = prs.slides.add_slide(blank_layout)
                bg_rgba = _parse_rgba(dom["bg"])
                bg_rgb = (bg_rgba[0], bg_rgba[1], bg_rgba[2]) if bg_rgba[3] > 0.02 else (255, 255, 255)
                slide_bgs.add(bg_rgb)
                fill = slide.background.fill
                fill.solid()
                fill.fore_color.rgb = RGBColor(*bg_rgb)

                # Single-Palette Unified Color Lock Audit (CSS + inline SVG)
                if resolved_pal is not None:
                    for raw_col in dom.get("observedColors") or []:
                        rgba = _parse_rgba(raw_col)
                        if rgba[3] < 0.03:
                            continue
                        blended = _blend_on_bg(rgba, bg_rgb)
                        if not _color_belongs_to_palette(blended, resolved_pal):
                            hx = "#" + _rgb_to_hex(blended)
                            key = f"S{s_idx + 1}:{hx}"
                            if key not in seen_drift:
                                seen_drift.add(key)
                                report["color_drift"].append(
                                    f"[R04-HTML-COLOR-DRIFT] Slide {s_idx + 1}: Color {hx} is outside locked palette '{resolved_pal.name}'."
                                )

                # Optional Academic Text / ST-06 Audit on extracted DOM text leaves
                if audit_text:
                    import audit_slide_text

                    for item in dom["items"]:
                        if item["kind"] == "text":
                            txt = " ".join(r["text"] for para in item["paragraphs"] for r in para).strip()
                            if txt:
                                findings = audit_slide_text.scan_humanizer_tells(
                                    txt, f"Slide {s_idx + 1}", mode=mode, is_bullet=False
                                )
                                for f in findings:
                                    if f.severity == "ERROR":
                                        report["text_issues"].append(f"[{f.code}] {f.location}: {f.message}")

                counts = {"text": 0, "table": 0, "shape": 0, "line": 0, "svg_img": 0, "native_chart": 0}
                import base64
                import design_tokens as _dt
                import ooxml_kit

                _slide_pal_name = resolved_pal.name if resolved_pal is not None else "editorial_monograph"
                _slide_vs = _dt.get_visual_system(_slide_pal_name, "clean_sans")

                for item in dom["items"]:
                    kind = item["kind"]
                    if kind == "native_chart":
                        c_spec = json.loads(base64.b64decode(item["specB64"]).decode("utf-8"))
                        ooxml_kit.add_native_editable_chart(
                            slide,
                            item["x"] * PX_TO_IN,
                            item["y"] * PX_TO_IN,
                            item["w"] * PX_TO_IN,
                            item["h"] * PX_TO_IN,
                            c_spec,
                            _slide_vs,
                        )
                        counts["native_chart"] += 1
                    elif kind in ("rect", "oval"):
                        sh = slide.shapes.add_shape(
                            MSO_SHAPE.OVAL if kind == "oval" else MSO_SHAPE.RECTANGLE,
                            Inches(item["x"] * PX_TO_IN), Inches(item["y"] * PX_TO_IN),
                            Inches(max(0.02, item["w"] * PX_TO_IN)), Inches(max(0.02, item["h"] * PX_TO_IN)),
                        )
                        if item.get("name"):
                            sh.name = str(item["name"])
                        if item.get("bg"):
                            sh.fill.solid()
                            sh.fill.fore_color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(item["bg"]), bg_rgb))
                        else:
                            sh.fill.background()
                        b = item.get("border")
                        if b and float(b.get("w", 0.0)) >= 0.4:
                            sh.line.color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(b["c"]), bg_rgb))
                            sh.line.width = Pt(float(b["w"]) * PX_TO_PT)
                            if b.get("s") in ("dashed", "dotted"):
                                ln_el = sh.line._get_or_add_ln()
                                for old in list(ln_el.findall(qn("a:prstDash"))):
                                    ln_el.remove(old)
                                etree.SubElement(ln_el, qn("a:prstDash"), val="dash")
                        else:
                            sh.line.fill.background()
                        _disable_shadow(sh)
                        counts["shape"] += 1
                    elif kind == "arrow":
                        d_dir = str(item.get("dir") or "right")
                        ax, ay, aw, ah = float(item["x"]), float(item["y"]), float(item["w"]), float(item["h"])
                        if d_dir == "down":
                            x1, y1, x2, y2 = ax + aw * 0.5, ay + 2.0, ax + aw * 0.5, ay + ah - 2.0
                        elif d_dir == "up":
                            x1, y1, x2, y2 = ax + aw * 0.5, ay + ah - 2.0, ax + aw * 0.5, ay + 2.0
                        elif d_dir == "left":
                            x1, y1, x2, y2 = ax + aw - 2.0, ay + ah * 0.5, ax + 2.0, ay + ah * 0.5
                        else:
                            x1, y1, x2, y2 = ax + 2.0, ay + ah * 0.5, ax + aw - 2.0, ay + ah * 0.5
                        conn = slide.shapes.add_connector(
                            MSO_CONNECTOR.STRAIGHT,
                            Inches(x1 * PX_TO_IN), Inches(y1 * PX_TO_IN),
                            Inches(x2 * PX_TO_IN), Inches(y2 * PX_TO_IN),
                        )
                        conn.line.color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(item["c"]), bg_rgb))
                        conn.line.width = Pt(max(1.0, float(item.get("strokeW", 2.0)) * PX_TO_PT))
                        ln_el = conn.line._get_or_add_ln()
                        for old in list(ln_el.findall(qn("a:tailEnd"))):
                            ln_el.remove(old)
                        etree.SubElement(ln_el, qn("a:tailEnd"), type="triangle", w="med", len="med")
                        _disable_shadow(conn)
                        counts["line"] += 1
                    elif kind == "line":
                        conn = slide.shapes.add_connector(
                            MSO_CONNECTOR.STRAIGHT,
                            Inches(item["x1"] * PX_TO_IN), Inches(item["y1"] * PX_TO_IN),
                            Inches(item["x2"] * PX_TO_IN), Inches(item["y2"] * PX_TO_IN),
                        )
                        conn.line.color.rgb = RGBColor(*_blend_on_bg(_parse_rgba(item["c"]), bg_rgb))
                        conn.line.width = Pt(max(0.45, float(item["w"]) * PX_TO_PT))
                        if item.get("dashed"):
                            ln_el = conn.line._get_or_add_ln()
                            for old in list(ln_el.findall(qn("a:prstDash"))):
                                ln_el.remove(old)
                            etree.SubElement(ln_el, qn("a:prstDash"), val="dash")
                        _disable_shadow(conn)
                        counts["line"] += 1
                    elif kind == "raster":
                        r_loc = page.locator(f'[data-export-rid="{item["rid"]}"]').first
                        r_png = td_path / f"{item['rid']}.png"
                        r_loc.screenshot(path=str(r_png), omit_background=(item["tag"] == "svg"))
                        pic = slide.shapes.add_picture(
                            str(r_png),
                            Inches(item["x"] * PX_TO_IN), Inches(item["y"] * PX_TO_IN),
                            width=Inches(max(0.05, item["w"] * PX_TO_IN)),
                            height=Inches(max(0.05, item["h"] * PX_TO_IN)),
                        )
                        _disable_shadow(pic)
                        if item.get("altText"):
                            _set_picture_alt_text(pic, item["altText"])
                        if item.get("genuineFigure"):
                            pic.name = "GENUINE_DATA_FIGURE"
                        counts["svg_img"] += 1
                    elif kind == "table":
                        _add_native_table(slide, item, bg_rgb)
                        counts["table"] += 1
                    elif kind == "text":
                        _add_native_text(slide, item, bg_rgb)
                        counts["text"] += 1

                # Stage 4 Unified Metadata & Progressive Reveal (matches Python engine 1:1!)
                if dom.get("speakerNotesB64"):
                    try:
                        n_txt = base64.b64decode(dom["speakerNotesB64"]).decode("utf-8")
                        ooxml_kit.set_slide_speaker_notes(slide, n_txt)
                    except Exception:
                        pass
                if dom.get("progressiveReveal"):
                    ooxml_kit.apply_progressive_reveal(
                        slide,
                        _slide_vs,
                        dim_after=bool(dom.get("dimAfterReveal")),
                        reveal_mode=str(dom.get("revealMode") or "auto"),
                    )

                ov = dom["audits"]["overflows"]
                slp = dom["audits"]["slop"]
                report["total_overflows"] += len(ov)
                report["total_slop"] += len(slp)
                report["slides"].append({"slide": s_idx + 1, "counts": counts, "overflows": ov, "slop": slp})

            # Enforce uniform paper canvas across all light slides (bans mixing white + beige inside 1 deck!)
            if resolved_pal is not None and len(slide_bgs) > 2:
                report["color_drift"].append(
                    f"[R04-HTML-MIXED-CANVAS] Deck uses {len(slide_bgs)} different slide backgrounds; unify onto ONE palette canvas."
                )

            browser.close()
            if chrome_preview_dir and chrome_pngs:
                sheet = _render_contact_sheet(
                    chrome_pngs,
                    chrome_preview_dir / "chrome_contact_sheet.png",
                    title_bar=f"Chromium 3x Retina Visual Master ({len(chrome_pngs)} slides, palette={resolved_pal.name if resolved_pal else 'custom'})",
                )
                report["chrome_contact_sheet"] = str(sheet)
                report["chrome_pngs"] = [str(p) for p in chrome_pngs]

    # Gate H5-H8: Post-Build Compiled OOXML Verification (closes Gate 4 HTML bypass permanently!)
    pptx_gate_issues: List[str] = []
    sw_in = prs.slide_width / 914400.0
    sh_in = prs.slide_height / 914400.0
    if abs(sw_in - SLIDE_W_IN) > 0.02 or abs(sh_in - SLIDE_H_IN) > 0.02:
        pptx_gate_issues.append(f"[R03-HTML-CANVAS] Slide canvas {sw_in:.3f}x{sh_in:.3f} in != 13.333x7.500 in (16:9).")

    for s_i, sl in enumerate(prs.slides, start=1):
        body_text_boxes = 0
        large_non_figure_pics = 0
        has_left_sidebar = any(
            (getattr(s, "name", "") or "").strip() in ("DARK_SIDEBAR_MONOLITH", "STRUCTURAL_SOLID_BAR")
            and (float(s.left or 0) / 914400.0) <= 0.06
            and (float(s.height or 0) / 914400.0) >= 6.90
            for s in sl.shapes
        )
        for sh in sl.shapes:
            l_in = float(sh.left or 0) / 914400.0
            t_in = float(sh.top or 0) / 914400.0
            w_in = float(sh.width or 0) / 914400.0
            h_in = float(sh.height or 0) / 914400.0
            r_in = l_in + w_in
            b_in = t_in + h_in
            sh_name = (getattr(sh, "name", "") or "").strip()
            is_full_bleed = (
                sh_name in ("DARK_SIDEBAR_MONOLITH", "STRUCTURAL_SOLID_BAR")
                and l_in <= 0.06
                and h_in >= 6.90
            )
            in_left_sidebar = has_left_sidebar and r_in <= 4.30
            # Bounds lock: no shape may bleed past the 12x8 printable margin C1..C12 (0.667..12.667 in)
            if not is_full_bleed and not in_left_sidebar and (l_in < 0.54 or r_in > 12.76 or t_in < 0.25 or b_in > 7.46):
                pptx_gate_issues.append(
                    f"[R03-HTML-BOUNDS] Slide {s_i}: Shape '{sh_name or sh.shape_type}' at ({l_in:.2f}..{r_in:.2f}, {t_in:.2f}..{b_in:.2f}) in bleeds outside 12x8 printable bounds (0.67..12.67 in)."
                )
            # Zero narrow side-accent stripe slop rectangles (0.032 < width <= 0.14 in and height >= 0.55 in)
            if sh.shape_type == 1:  # AUTO_SHAPE
                has_txt = sh.has_text_frame and bool(sh.text_frame.text.strip())
                if not has_txt and 0.032 < w_in <= 0.14 and h_in >= 0.55:
                    pptx_gate_issues.append(
                        f"[R01-HTML-ACCENT-STRIPE] Slide {s_i}: Narrow vertical accent-stripe bar ({w_in:.2f}x{h_in:.2f} in) detected; side-accent slop cards are banned."
                    )
            if sh.shape_type == 13:  # PICTURE
                if (w_in * h_in) >= 40.0 and sh_name != "GENUINE_DATA_FIGURE":
                    large_non_figure_pics += 1
            if sh.has_text_frame and sh.text_frame.text.strip():
                if 1.10 <= t_in <= 6.85:
                    body_text_boxes += 1
                # Real PowerPoint font-size readability floor on all non-footer content
                if t_in < 6.95:
                    for par in sh.text_frame.paragraphs:
                        ptxt = par.text.strip()
                        if not ptxt:
                            continue
                        for rn in par.runs:
                            if rn.font.size is not None and rn.text.strip():
                                pt_sz = rn.font.size.pt
                                if pt_sz < 10.2:
                                    pptx_gate_issues.append(
                                        f"[R03-HTML-MIN-FONT] Slide {s_i}: Sub-floor micro-text ({pt_sz:.1f} pt < 10.2 pt) in '{ptxt[:32]}'."
                                    )
        if large_non_figure_pics > 0 and body_text_boxes == 0:
            pptx_gate_issues.append(
                f"[R03-HTML-DEAD-BITMAP] Slide {s_i}: Whole-slide raster PNG ({large_non_figure_pics}) with 0 native body textboxes; structural layouts must compile to native editable PowerPoint shapes."
            )

    report["pptx_gate_issues"] = pptx_gate_issues
    total_blockers = (
        report["total_overflows"]
        + report["total_slop"]
        + len(report["color_drift"])
        + len(report["text_issues"])
        + len(pptx_gate_issues)
    )
    if strict_audit and total_blockers > 0:
        raise RuntimeError(
            f"[HTML GATE BLOCKED] {total_blockers} issue(s): "
            + json.dumps(
                {
                    "overflows": [m for s in report["slides"] for m in s["overflows"]],
                    "slop": [m for s in report["slides"] for m in s["slop"]],
                    "color_drift": report["color_drift"],
                    "text_issues": report["text_issues"],
                    "pptx_gate_issues": pptx_gate_issues,
                },
                ensure_ascii=False,
            )
        )

    _strip_theme_shadows(prs)
    # Infer deck display & body font from rendered slides so theme fontScheme + every run's <a:ea>/<a:cs>/lang sync cleanly on macOS
    obs_disp, obs_body = "PT Serif", "PT Sans"
    max_sz_seen = 0.0
    body_counts: Dict[str, int] = {}
    for sl in prs.slides:
        for sh in sl.shapes:
            if sh.has_text_frame:
                for par in sh.text_frame.paragraphs:
                    for rn in par.runs:
                        fn = rn.font.name
                        sz = rn.font.size.pt if rn.font.size is not None else 0.0
                        if fn:
                            if sz > max_sz_seen:
                                max_sz_seen = sz
                                obs_disp = fn
                            if 9.0 <= sz <= 18.0:
                                body_counts[fn] = body_counts.get(fn, 0) + 1
    if body_counts:
        obs_body = max(body_counts.items(), key=lambda kv: kv[1])[0]
    elif max_sz_seen > 0:
        obs_body = obs_disp
    finalize_pptx_mac_fonts(prs, obs_disp, obs_body)
    output_pptx.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_pptx))
    report["output_pptx"] = str(output_pptx)
    report["palette"] = resolved_pal.name if resolved_pal else ""
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile 16:9 HTML+SVG slides to Native Editable PPTX via Playwright.")
    ap.add_argument("html_file", type=Path, help="Input HTML deck containing <section class='slide'> elements")
    ap.add_argument("-o", "--output", type=Path, required=True, help="Output native editable .pptx path")
    ap.add_argument("--palette", default=None, help="Locked palette preset from design_tokens.py for single-palette audit")
    ap.add_argument("--preview-dir", type=Path, default=None, help="Optional directory to save 3x Chrome PNG proofs")
    ap.add_argument("--strict", action="store_true", help="Quarantine output if DOM overflow, CSS slop, or color drift occurs")
    ap.add_argument("--audit-text", action="store_true", help="Run Academic Humanizer / ST-06 text checks on DOM text")
    ap.add_argument("--mode", default="paper_seminar", choices=("paper_seminar", "grant_proposal"))
    args = ap.parse_args()

    try:
        rep = compile_html_to_pptx(
            args.html_file,
            args.output,
            palette_name=args.palette,
            chrome_preview_dir=args.preview_dir,
            strict_audit=args.strict,
            audit_text=args.audit_text,
            mode=args.mode,
        )
    except RuntimeError as exc:
        print(str(exc))
        return 1

    print(
        f"[OK] Compiled {len(rep['slides'])} HTML+SVG slides -> {rep['output_pptx']} | "
        f"palette={rep.get('palette') or 'auto'} | overflows={rep['total_overflows']} | "
        f"slop={rep['total_slop']} | color_drift={len(rep['color_drift'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

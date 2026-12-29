#!/usr/bin/env python3
"""
Stage 5 · Offline Single-File Interactive Rehearsal & Presenter Deck (scripts/web_rehearsal.py)

Companion deliverable (`--web-deck`) alongside the primary editable `.pptx`:
Wraps our compiled 16:9 Editorial HTML+SVG slides + `speaker_notes` + per-slide `duration_sec`
into a zero-CDN, 100% offline single-file HTML presentation player featuring:
  - Smooth responsive viewport scaling of the exact 1280x720 editorial slides
  - Keyboard navigation (Left/Right/Space/Home/End/F fullscreen/G overview grid/S Presenter View)
  - Subtle hairline progress bar + per-slide countdown pace indicator
  - Dual-window synchronized Presenter View (`BroadcastChannel` + built-in fallback drawer)
    showing current slide, next slide preview, large readable speaker notes, and elapsed timer!
"""

from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from asset_intake import compute_deck_pacing_summary  # noqa: E402
from deck_to_html import build_html_from_deck_spec  # noqa: E402


REHEARSAL_SHELL_CSS = """
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: #111317; overflow: hidden;
    font-family: var(--font-body);
  }
  #stage-root {
    position: fixed; inset: 0;
    display: flex; align-items: center; justify-content: center;
    background: #111317;
  }
  #slide-viewport {
    width: 1280px; height: 720px; position: relative;
    transform-origin: center center;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.45);
    overflow: hidden; background: var(--paper);
  }
  #slide-viewport section.slide {
    position: absolute !important; left: 0; top: 0; margin: 0 !important;
    display: none;
  }
  #slide-viewport section.slide.active { display: block; }
  #hud-bar {
    position: fixed; left: 0; right: 0; bottom: 0; height: 34px;
    background: rgba(17, 19, 23, 0.88); color: #D7DCE3;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 18px; font-size: 12.5px; letter-spacing: 0.4px;
    opacity: 0.92; transition: opacity 0.2s ease; z-index: 40;
  }
  #hud-bar .hud-btn {
    background: transparent; border: 1px solid rgba(255,255,255,0.22);
    color: #F2F4F8; padding: 2px 10px; font-size: 12px; cursor: pointer;
    margin-left: 8px;
  }
  #hud-bar .hud-btn:hover { border-color: var(--accent); color: #FFFFFF; }
  #hud-progress {
    position: fixed; left: 0; bottom: 34px; height: 2.5px;
    background: var(--accent); width: 0%; transition: width 0.22s ease; z-index: 41;
  }
  #pace-pill.over { color: #FF7B72; font-weight: 700; }

  /* Built-in Presenter Notes Drawer (S key toggles; also supports BroadcastChannel popup!) */
  #presenter-drawer {
    position: fixed; right: 0; top: 0; bottom: 34px; width: 390px;
    background: #181B21; color: #ECEFF4; border-left: 1px solid #2D323D;
    padding: 20px 22px; display: none; flex-direction: column; gap: 14px;
    z-index: 50; overflow-y: auto;
  }
  #presenter-drawer.open { display: flex; }
  .pd-k { font-size: 11px; font-weight: 700; letter-spacing: 1.4px; color: #9AA3B2; text-transform: uppercase; }
  .pd-timer-row { display: flex; justify-content: space-between; border-bottom: 1px solid #2D323D; padding-bottom: 12px; }
  .pd-clock { font-size: 26px; font-weight: 700; font-variant-numeric: tabular-nums; color: #FFFFFF; }
  .pd-notes { font-size: 16px; line-height: 1.65; color: #E5E9F0; white-space: pre-wrap; flex: 1; }
  .pd-next { border-top: 1px solid #2D323D; padding-top: 12px; font-size: 13.5px; color: #A6B0C0; }

  /* Slide Overview Grid (G key) */
  #grid-overlay {
    position: fixed; inset: 0 0 34px 0; background: rgba(17, 19, 23, 0.96);
    display: none; padding: 28px; overflow-y: auto; z-index: 60;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 18px; align-content: start;
  }
  #grid-overlay.open { display: grid; }
  .grid-item {
    border: 1px solid #303642; padding: 14px 16px; background: #1D2129; color: #F0F3F7;
    cursor: pointer; display: flex; flex-direction: column; gap: 6px;
  }
  .grid-item.cur { border-color: var(--accent); }
  .grid-item .gi-num { font-size: 12px; font-weight: 700; color: #9AA3B2; }
  .grid-item .gi-title { font-size: 15px; font-weight: 700; line-height: 1.35; }
  .grid-item .gi-dur { font-size: 12px; color: #8B95A5; }
"""


REHEARSAL_SHELL_JS = r"""
(function() {
  const META = window.__REHEARSAL_META__ || { slides: [], total_sec: 0 };
  const slides = Array.from(document.querySelectorAll('#slide-viewport section.slide'));
  const viewport = document.getElementById('slide-viewport');
  const prog = document.getElementById('hud-progress');
  const counter = document.getElementById('hud-counter');
  const pacePill = document.getElementById('pace-pill');
  const drawer = document.getElementById('presenter-drawer');
  const gridEl = document.getElementById('grid-overlay');
  const pdNotes = document.getElementById('pd-notes');
  const pdNext = document.getElementById('pd-next');
  const pdTotal = document.getElementById('pd-total');
  const pdSlideClock = document.getElementById('pd-slide-clock');

  let cur = 0;
  let totalElapsed = 0;
  let slideElapsed = 0;
  const chan = (typeof BroadcastChannel !== 'undefined') ? new BroadcastChannel('clean_academic_pptx_sync') : null;

  function fmt(sec) {
    const s = Math.max(0, Math.floor(sec));
    const m = Math.floor(s / 60);
    const r = s % 60;
    return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`;
  }

  function fitViewport() {
    const drawerW = drawer.classList.contains('open') ? 390 : 0;
    const availW = Math.max(320, window.innerWidth - drawerW - 24);
    const availH = Math.max(240, window.innerHeight - 54);
    const scale = Math.min(availW / 1280, availH / 720);
    viewport.style.transform = `translateX(${-drawerW / 2}px) scale(${scale})`;
  }

  function renderGrid() {
    gridEl.innerHTML = META.slides.map((m, i) => `
      <div class="grid-item ${i === cur ? 'cur' : ''}" data-idx="${i}">
        <div class="gi-num">SLIDE ${String(i + 1).padStart(2, '0')} · 计划 ${fmt(m.duration_sec)}</div>
        <div class="gi-title">${m.title || 'Untitled Slide'}</div>
        <div class="gi-dur">${(m.notes || '').slice(0, 68)}${(m.notes || '').length > 68 ? '…' : ''}</div>
      </div>
    `).join('');
    gridEl.querySelectorAll('.grid-item').forEach(el => {
      el.addEventListener('click', () => {
        goTo(parseInt(el.getAttribute('data-idx'), 10), true);
        gridEl.classList.remove('open');
      });
    });
  }

  function goTo(idx, broadcast) {
    cur = Math.max(0, Math.min(slides.length - 1, idx));
    slideElapsed = 0;
    slides.forEach((s, i) => s.classList.toggle('active', i === cur));
    const pct = slides.length > 1 ? ((cur + 1) / slides.length) * 100 : 100;
    prog.style.width = `${pct}%`;
    counter.textContent = `${String(cur + 1).padStart(2, '0')} / ${String(slides.length).padStart(2, '0')}`;
    const m = META.slides[cur] || {};
    const nxt = META.slides[cur + 1];
    pdNotes.textContent = m.notes || '（本页未填写演讲备注）';
    pdNext.textContent = nxt ? `下一页 (${String(cur + 2).padStart(2, '0')}): ${nxt.title}` : '已是最后一页（准备进入 Q&A 环节）';
    updateTimers();
    if (broadcast && chan) chan.postMessage({ type: 'goto', index: cur });
  }

  function updateTimers() {
    const m = META.slides[cur] || { duration_sec: 80 };
    const over = slideElapsed > m.duration_sec;
    pacePill.textContent = `本页 ${fmt(slideElapsed)} / ${fmt(m.duration_sec)}  ·  总计 ${fmt(totalElapsed)} / ${fmt(META.total_sec)}`;
    pacePill.classList.toggle('over', over);
    pdTotal.textContent = fmt(totalElapsed);
    pdSlideClock.textContent = `${fmt(slideElapsed)} / ${fmt(m.duration_sec)}`;
    pdSlideClock.style.color = over ? '#FF7B72' : '#FFFFFF';
  }

  setInterval(() => { totalElapsed += 1; slideElapsed += 1; updateTimers(); }, 1000);
  if (chan) {
    chan.onmessage = (ev) => {
      if (ev.data && ev.data.type === 'goto' && ev.data.index !== cur) goTo(ev.data.index, false);
    };
  }

  document.getElementById('btn-prev').onclick = () => goTo(cur - 1, true);
  document.getElementById('btn-next').onclick = () => goTo(cur + 1, true);
  document.getElementById('btn-notes').onclick = () => { drawer.classList.toggle('open'); fitViewport(); };
  document.getElementById('btn-grid').onclick = () => { renderGrid(); gridEl.classList.toggle('open'); };
  document.getElementById('btn-reset').onclick = () => { totalElapsed = 0; slideElapsed = 0; updateTimers(); };

  window.addEventListener('resize', fitViewport);
  window.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') { e.preventDefault(); goTo(cur + 1, true); }
    else if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); goTo(cur - 1, true); }
    else if (e.key === 'Home') { goTo(0, true); }
    else if (e.key === 'End') { goTo(slides.length - 1, true); }
    else if (e.key.toLowerCase() === 's') { drawer.classList.toggle('open'); fitViewport(); }
    else if (e.key.toLowerCase() === 'g') { renderGrid(); gridEl.classList.toggle('open'); }
    else if (e.key.toLowerCase() === 'f') {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(() => {});
      else document.exitFullscreen().catch(() => {});
    } else if (e.key === 'Escape') {
      gridEl.classList.remove('open');
    }
  });

  goTo(0, false);
  fitViewport();
})();
"""


def build_offline_rehearsal_html(
    spec: Dict[str, Any],
    out_html: Path,
    *,
    base_dir: Optional[Path] = None,
    compiled_html_path: Optional[Path] = None,
) -> Path:
    """
    Build a 100% offline single-file interactive rehearsal deck (`rehearsal.html`)
    wrapping our Editorial HTML+SVG slides with keyboard nav, speaker notes, pacing
    countdown timer, and dual-window BroadcastChannel presenter sync.
    """
    if compiled_html_path is not None and compiled_html_path.exists():
        raw_html = compiled_html_path.read_text(encoding="utf-8")
    else:
        tmp_path = out_html.with_suffix(".raw_tmp.html")
        build_html_from_deck_spec(spec, tmp_path, base_dir=base_dir or out_html.parent)
        raw_html = tmp_path.read_text(encoding="utf-8")
        tmp_path.unlink(missing_ok=True)

    m_style = re.search(r"<style>(.*?)</style>", raw_html, re.S)
    m_body = re.search(r"<body[^>]*>(.*?)</body>", raw_html, re.S)
    deck_css = m_style.group(1) if m_style else ""
    deck_slides_html = m_body.group(1) if m_body else ""

    pacing = compute_deck_pacing_summary(spec)
    slides_meta: List[Dict[str, Any]] = []
    for idx, sl in enumerate(spec.get("slides") or []):
        slides_meta.append(
            {
                "title": str(sl.get("title") or f"Slide {idx + 1}"),
                "notes": str(sl.get("speaker_notes") or "").strip(),
                "duration_sec": pacing["per_slide_sec"][idx] if idx < len(pacing["per_slide_sec"]) else 80,
            }
        )
    meta_json = json.dumps({"slides": slides_meta, "total_sec": pacing["total_sec"]}, ensure_ascii=False)
    doc_title = _html.escape(str(spec.get("short_title") or "Academic Rehearsal Deck"), quote=True)

    full_doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{doc_title} · 离线彩排模式</title>
<style>
{deck_css}
{REHEARSAL_SHELL_CSS}
</style>
</head>
<body>
<div id="stage-root">
  <div id="slide-viewport">
    {deck_slides_html}
  </div>
</div>

<div id="presenter-drawer" aria-label="Presenter Notes">
  <div class="pd-timer-row">
    <div><div class="pd-k">总耗时 Elapsed</div><div class="pd-clock" id="pd-total">00:00</div></div>
    <div style="text-align:right;"><div class="pd-k">本页配时 Slide Pace</div><div class="pd-clock" id="pd-slide-clock">00:00</div></div>
  </div>
  <div class="pd-k">演讲备注 Speaker Notes</div>
  <div class="pd-notes" id="pd-notes"></div>
  <div class="pd-next" id="pd-next"></div>
</div>

<div id="grid-overlay" aria-label="Slide Overview"></div>
<div id="hud-progress"></div>
<div id="hud-bar">
  <div>
    <strong id="hud-counter">01 / {len(slides_meta):02d}</strong>
    <span style="margin-left:14px;" id="pace-pill">00:00</span>
  </div>
  <div>
    <button class="hud-btn" id="btn-prev">← 上一页</button>
    <button class="hud-btn" id="btn-next">下一页 →</button>
    <button class="hud-btn" id="btn-notes">演讲备注 (S)</button>
    <button class="hud-btn" id="btn-grid">总览 (G)</button>
    <button class="hud-btn" id="btn-reset">重置计时</button>
  </div>
</div>

<script>window.__REHEARSAL_META__ = {meta_json};</script>
<script>
{REHEARSAL_SHELL_JS}
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(full_doc, encoding="utf-8")
    return out_html


def main() -> int:
    ap = argparse.ArgumentParser(description="Stage 5: Build offline single-file rehearsal & presenter deck.")
    ap.add_argument("deck_json", type=Path, help="Input deck.json")
    ap.add_argument("-o", "--output", type=Path, required=True, help="Output rehearsal .html path")
    args = ap.parse_args()
    spec = json.loads(args.deck_json.read_text(encoding="utf-8"))
    out = build_offline_rehearsal_html(spec, args.output, base_dir=args.deck_json.parent)
    print(f"[OK] Offline Interactive Rehearsal Deck -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

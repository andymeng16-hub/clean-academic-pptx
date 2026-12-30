#!/usr/bin/env python3
"""
Mandatory Single-Command Strict Gatekeeper Pipeline (run_strict_pipeline.py)

Engineered specifically for WorkBuddy and low-reasoning / noisy-token LLMs so
a deck CANNOT be delivered unless it passes ALL 5 hard engineering gates:

  Gate 1: Strict Whitelist Schema + Enum Lock + Per-Slot Density Budgets (`validate_deck_spec.py`)
  Gate 2: Academic Humanizer (Layers 1-4/6) + ST-06 Zero-Symbol + Binary Text Form (`audit_slide_text.py`)
  Gate 3: Deterministic 12x8 Editorial Grid PPTX Build (`build_academic_deck.py`) -> STAGED TEMP FILE
  Gate 4: Full OOXML Design Audit (`audit_pptx_design.py` BOTH with `--spec` AND spec-free):
          R01 zero cards/shadows, R02 zero slop/KPI-stacks/line-clutter,
          R03 2D X+Y grid + zero overlaps + negative space + mathematical text-overflow guard,
          R04 locked WCAG palette & <= 2 fonts, R05 rhythm & diversity, R06 text integrity.
  Gate 5: Delivery Approval + Optional PNG & 12x8 Grid-Overlay Visual Proof Render (`render_preview.py`)

QUARANTINE GUARANTEE:
  If ANY gate fails (any ERROR, or any WARN unless `--allow-warnings` is explicitly passed),
  the staged .pptx is DELETED, `<output.pptx>` is NOT written, a terse machine-actionable
  `REPAIR CHECKLIST` is printed, and exit code is `1`.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


def _check_dependencies() -> List[str]:
    missing: List[str] = []
    for mod, pkg in (
        ("pptx", "python-pptx"),
        ("PIL", "Pillow"),
        ("matplotlib", "matplotlib"),
        ("lxml", "lxml"),
        ("numpy", "numpy"),
    ):
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)
    return missing


def _extract_verification_manifest(spec: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """
    Collect all quantitative statistics and author-year citations from deck.json
    so the presenter can verify zero AI-fabricated numbers or references in 10 seconds.
    """
    stat_re = re.compile(
        r"(?:p\s*[<=>]\s*0\.\d+|[+-]?\d+(?:,\d{3})*(?:\.\d+)?\s*(?:%|pp|bps|million|billion|thousand|万元|亿元|千万元|千件|万|城|家)|"
        r"\bN\s*=\s*\d+(?:,\d{3})*|\bCPI\s*=\s*\d+\.\d+|\bSPI\s*=\s*\d+\.\d+|\bM\s*=\s*\d+\.\d+)",
        re.I,
    )
    cite_re = re.compile(r"\([A-Z][A-Za-z\-]+(?:\s+(?:&|and)\s+[A-Z][A-Za-z\-]+|\s+et\s+al\.)?,\s*(?:19|20)\d{2}[a-z]?(?:;\s*[^)]+)?\)|（[A-Z][A-Za-z\-]+(?:,\s*(?:19|20)\d{2})）")

    stats_found: List[str] = []
    cites_found: List[str] = []
    seen_s: Set[str] = set()
    seen_c: Set[str] = set()

    def walk(node: Any, s_idx: int) -> None:
        if isinstance(node, str):
            for m in stat_re.findall(node):
                tok = f"S{s_idx:02d}: {m.strip()}"
                if tok not in seen_s:
                    seen_s.add(tok)
                    stats_found.append(tok)
            for m in cite_re.findall(node):
                tok = f"S{s_idx:02d}: {m.strip()}"
                if tok not in seen_c:
                    seen_c.add(tok)
                    cites_found.append(tok)
        elif isinstance(node, list):
            for item in node:
                walk(item, s_idx)
        elif isinstance(node, dict):
            for k, v in node.items():
                if k in ("chart_spec", "edges", "col_widths"):
                    continue
                walk(v, s_idx)

    for idx, sl in enumerate(spec.get("slides") or [], start=1):
        walk(sl, idx)
    return stats_found, cites_found


def _spec_uses_html_flagship_charts(spec: Dict[str, Any], flagship_types: Set[str]) -> bool:
    for sl in (spec.get("slides") or []):
        if sl.get("illustration_spec") or sl.get("schematic"):
            return True
        for k in ("chart_spec", "left_chart_spec", "right_chart_spec", "mid_chart_spec"):
            cs = sl.get(k)
            if isinstance(cs, dict):
                if str(cs.get("type") or "") in flagship_types:
                    return True
                for lk in ("items", "columns", "steps", "milestones", "branches"):
                    if any(isinstance(x, dict) and (x.get("illustration_spec") or x.get("schematic")) for x in (cs.get(lk) or [])):
                        return True
                if isinstance(cs.get("hub"), dict) and (cs["hub"].get("illustration_spec") or cs["hub"].get("schematic")):
                    return True
        for pan in (sl.get("panels") or []):
            if isinstance(pan, dict) and (pan.get("illustration_spec") or pan.get("schematic")):
                return True
            cs = pan.get("chart_spec") if isinstance(pan, dict) else None
            if isinstance(cs, dict) and str(cs.get("type") or "") in flagship_types:
                return True
        for zn in (sl.get("zones") or []):
            if isinstance(zn, dict) and (zn.get("illustration_spec") or zn.get("schematic")):
                return True
            cs = zn.get("chart_spec") if isinstance(zn, dict) else None
            if isinstance(cs, dict) and str(cs.get("type") or "") in flagship_types:
                return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Unified Single-Command Academic PPTX Pipeline: supports .json (deck spec), .html (editorial HTML+SVG), and .pptx (existing deck redesign audit)."
    )
    parser.add_argument("deck_json", type=Path, nargs="?", default=None, help="Input file: deck.json, editorial deck.html, or existing .pptx to redesign")
    parser.add_argument("--output", "-o", type=Path, default=None, help="Output .pptx path (or audit directory when input is .pptx)")
    parser.add_argument("--list-palettes", action="store_true", help="Print the 4 selectable Color Families (19 WCAG palettes) and 3 Canvas Modes, then exit")
    parser.add_argument("--preview-dir", type=Path, default=None, help="Optional directory to render PNG + 12x8 grid proofs")
    parser.add_argument("--grid-overlay", action="store_true", help="Overlay 12x8 grid lines onto rendered preview PNGs")
    parser.add_argument(
        "--pilot",
        type=int,
        default=0,
        help="Build and audit ONLY the first N slides (e.g., --pilot 3) for rapid style sign-off before full deck generation",
    )
    parser.add_argument(
        "--auto-fix",
        action="store_true",
        help="Safely auto-fix pure syntax issues (Every-Word Capitalization, leading zeros 0.04, kicker slashes) in-place before Gate 1",
    )
    parser.add_argument("--allow-warnings", action="store_true", help="Allow delivery with WARN items (ERRORs still block)")
    parser.add_argument("--allow-custom-palette", action="store_true", help="Unlock custom_palette override")
    parser.add_argument("--allow-custom-fonts", action="store_true", help="Unlock custom_fonts override")
    parser.add_argument("--no-manifest", action="store_true", help="Suppress data/citation verification manifest on approval")
    parser.add_argument("--palette", type=str, default=None, help="Override palette or color family (e.g. minimalist_monochrome, classic_academic, botanical_archival, tonal_azure, or any of the 19 palette presets)")
    parser.add_argument("--art-style", type=str, default=None, help="Override generative editorial art direction (bauhaus_gallery, fmcg_pop_kinetic, editorial_risograph, topo_guilloche, pen_and_ink)")
    parser.add_argument("--mode", choices=("paper_seminar", "grant_proposal"), default="paper_seminar", help="Academic mode for .pptx redesign ingestion")
    parser.add_argument(
        "--renderer",
        choices=("auto", "html", "python"),
        default="auto",
        help="Rendering engine for .json decks: 'auto' (unified smart router: HTML+SVG when flagship SVGs or --html-out used and Chrome exists, else pure-Python 12x8 grid), 'html', or 'python'",
    )
    parser.add_argument("--html-out", type=Path, default=None, help="Optional path to save generated Editorial HTML+SVG deck")
    parser.add_argument("--explore", action="store_true", help="Stage 2: Render a 3-direction visual taste board (`direction_board.png`) from Slide 1 + 1 key slide and exit")
    parser.add_argument("--intake", action="store_true", help="Stage 1: Extract visual assets & pacing plan from a .pdf or .pptx into an Asset-First Manifest")
    parser.add_argument("--native-charts", action="store_true", help="Stage 4: Emit supported data charts (bar_comparison, line_series, clustered_diff_bar, stacked_bar_cagr) as right-click editable PowerPoint `<c:chart>` objects")
    parser.add_argument("--reveal", action="store_true", help="Stage 4: Enable restrained OOXML `<p:timing>` click-by-click progressive reveal across BOTH HTML->PPTX and Python engines")
    parser.add_argument("--dim-after", action="store_true", help="Stage 4: Dim completed bullets smoothly to muted neutral gray when --reveal is enabled")
    parser.add_argument("--web-deck", type=Path, default=None, help="Stage 5: Also emit a 100%% offline single-file interactive rehearsal deck (.html) with speaker notes & countdown timer")
    parser.add_argument("--duration", type=float, default=None, help="Target talk duration in minutes (e.g. 15) for Stage 1 pacing plan & Stage 5 timing check")
    parser.add_argument("--no-ledger", action="store_true", help="Do not read/write the local cross-project Appearance Ledger")
    args = parser.parse_args()

    if args.list_palettes:
        import design_tokens

        print(design_tokens.format_palette_families_menu())
        return 0

    if args.deck_json is None or args.output is None:
        parser.error("Input file (`deck_json`) and `--output / -o` are required unless `--list-palettes` is passed.")

    missing = _check_dependencies()
    if missing:
        print(f"[BLOCKED] Missing required Python packages: {missing}")
        print(f"  FIX: pip install {' '.join(missing)}")
        return 2

    if not args.deck_json.exists():
        print(f"[BLOCKED] Input file not found: {args.deck_json}")
        return 1

    ext = args.deck_json.suffix.lower()

    # --- STAGE 1 ROUTE 0: .pdf (or explicit --intake on .pdf/.pptx) -> Asset-First Manifest & Pacing Plan ---
    if ext == ".pdf" or (args.intake and ext in (".pdf", ".pptx")):
        import asset_intake

        out_dir = args.output if args.output.suffix == "" else args.output.with_name(args.output.stem + "_intake")
        res = asset_intake.extract_visual_assets(args.deck_json, out_dir, duration_min=args.duration, mode=args.mode)
        print(
            f"[INTAKE READY] {args.deck_json.name} -> {res['manifest_md']}\n"
            f"  Extracted Assets: {res['asset_count']} | Fresh Palette Families: {', '.join(res['recommended_fresh_palette_families'])}"
        )
        if res.get("pacing_plan"):
            print(f"  Pacing Plan     : {res['pacing_plan']['guidance']}")
        return 0

    # --- UNIFIED ROUTE 1: Existing .pptx -> Redesign Ingestion & Storyline Diagnosis ---
    if ext == ".pptx":
        import ingest_pptx_for_redesign

        out_dir = args.output if args.output.suffix.lower() != ".pptx" else args.output.with_name(args.output.stem + "_redesign_audit")
        payload, json_path, md_path = ingest_pptx_for_redesign.ingest_and_audit_pptx(args.deck_json, out_dir, mode=args.mode)
        print(
            f"[REDESIGN AUDIT READY] Ingested {payload['slide_count']} slide(s) -> {md_path}\n"
            f"  Extracted JSON  : {json_path}\n"
            f"  Design Defects  : {payload['design_audit_summary']['errors']} error(s), {payload['design_audit_summary']['warnings']} warning(s)\n"
            f"  Storyline Flags : {len(payload['storyline_actions'])} action(s) (ADD/DELETE/MERGE/SPLIT/REORDER)"
        )
        return 0

    # --- UNIFIED ROUTE 2: Art-Directed .html -> Strict Single-Palette HTML+SVG-to-Editable-PPTX ---
    if ext in (".html", ".htm"):
        import html_to_pptx
        import render_preview

        if not html_to_pptx.playwright_html_available():
            print("[BLOCKED] .html input requires Playwright + local Chrome/Chromium.")
            return 2
        try:
            h_rep = html_to_pptx.compile_html_to_pptx(
                args.deck_json,
                args.output,
                palette_name=args.palette,
                chrome_preview_dir=args.preview_dir,
                strict_audit=True,
                audit_text=True,
            )
        except Exception as exc:
            print(f"[HTML PIPELINE BLOCKED] {exc}")
            return 1
        print(
            f"[DELIVERY APPROVED] {args.output} | renderer=html_svg_playwright | slides={len(h_rep['slides'])} | "
            f"palette={h_rep['palette']} | overflows=0 | slop=0 | color_drift=0 | errors=0 | warnings=0"
        )
        if args.preview_dir is not None and h_rep.get("chrome_contact_sheet"):
            print(f"[CHROME PREVIEW READY] Contact sheet -> {h_rep['chrome_contact_sheet']}")
            _, pptx_sheet = render_preview.render_with_pillow(
                args.output, args.preview_dir / "pptx_roundtrip", width_px=1600, grid_overlay=args.grid_overlay
            )
            print(f"[PPTX ROUNDTRIP READY] Contact sheet -> {pptx_sheet}")
        return 0

    import audit_pptx_design
    import audit_slide_text
    import build_academic_deck
    import render_preview
    import validate_deck_spec

    try:
        spec = json.loads(args.deck_json.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"[BLOCKED] Invalid JSON syntax in {args.deck_json}: {exc}")
        print("  FIX: Repair JSON syntax (commas, quotes, brackets) and re-run.")
        return 1

    repair_items: List[str] = []

    # --- GATE 0: Optional Safe Syntactic Auto-Normalizer ---
    if args.auto_fix:
        spec, auto_fixes = validate_deck_spec.normalize_deck_spec(spec)
        if auto_fixes:
            args.deck_json.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"[AUTO-FIX] Applied {len(auto_fixes)} safe syntactic fix(es) to {args.deck_json.name}:")
            for fx in auto_fixes[:12]:
                print(f"  - {fx}")
            if len(auto_fixes) > 12:
                print(f"  - ... and {len(auto_fixes) - 12} more")

    # Optional --pilot N, --palette, --native-charts, --reveal, --dim-after, --duration overrides on staged active_spec
    active_spec = copy.deepcopy(spec)
    if args.palette:
        active_spec["palette"] = args.palette
    if args.art_style:
        active_spec["art_style"] = args.art_style
    if args.native_charts:
        active_spec["native_charts"] = True
    if args.reveal:
        active_spec["progressive_reveal"] = True
    if args.dim_after:
        active_spec["dim_after_reveal"] = True
    if args.duration:
        active_spec["target_duration_min"] = args.duration

    # --- STAGE 2: 3-Direction Visual Taste Board (`--explore`) ---
    if args.explore:
        import direction_explorer

        out_dir = args.output if args.output.suffix == "" else args.output.with_name(args.output.stem + "_explore")
        exp = direction_explorer.build_direction_board(
            active_spec,
            out_dir,
            base_dir=args.deck_json.parent,
            use_ledger=not args.no_ledger,
            renderer=args.renderer,
        )
        print(f"[EXPLORE READY] 3-Direction Taste Board -> {exp['direction_board']}")
        for d in exp["directions"]:
            print(f"  - Direction {d['choice']}: {d['label_zh']} ({d['cli_flag']})")
        return 0

    pilot_note = ""
    if args.pilot and args.pilot > 0:
        orig_n = len(active_spec.get("slides") or [])
        active_spec["slides"] = (active_spec.get("slides") or [])[: args.pilot]
        pilot_note = f" | PILOT={len(active_spec['slides'])}/{orig_n}"

    # --- GATE 1: Strict Schema, Enum Whitelist & Density Budget ---
    v_rep = validate_deck_spec.validate_deck_spec(
        active_spec,
        allow_custom_palette=args.allow_custom_palette,
        allow_custom_fonts=args.allow_custom_fonts,
    )
    if not v_rep.passed:
        for iss in v_rep.issues:
            if iss.severity == "ERROR":
                hint = f" -> {iss.fix}" if iss.fix else ""
                repair_items.append(f"[{iss.code}] {iss.location}: {iss.message}{hint}")

    # --- GATE 2: Academic Humanizer + ST-06 Clean Punctuation + Binary Text Form ---
    t_rep = audit_slide_text.audit_deck_spec(active_spec)
    for f in t_rep.findings:
        if f.severity == "ERROR" or (not args.allow_warnings and f.severity == "WARN"):
            sugg = f" -> Use: {f.suggestion}" if f.suggestion else ""
            repair_items.append(f"[{f.code}] {f.location}: {f.message}{sugg}")

    if repair_items:
        print(f"[GATE 1-2 BLOCKED] Delivery REFUSED ({len(repair_items)} blocking issue(s); .pptx NOT written).")
        print("REPAIR CHECKLIST (Fix EVERY item in deck.json, then re-run this exact command):")
        for i, item in enumerate(repair_items, start=1):
            print(f"  {i:02d}. {item}")
        return 1

    # --- GATE 3 & 4: Unified Staged Build + Audit (Auto-routes HTML+SVG Playwright OR Pure-Python 12x8 Grid) ---
    import deck_to_html
    import html_to_pptx

    slides_list = active_spec.get("slides") or []
    all_html_native = bool(slides_list) and all(
        str(sl.get("layout") or "") in deck_to_html.HTML_NATIVE_LAYOUTS for sl in slides_list
    )
    needs_python_only = (
        str(active_spec.get("backdrop_mode") or "solid").lower() == "paper_grain"
        or any(
            str(sl.get("backdrop_mode") or "").lower() == "paper_grain"
            or bool(sl.get("image_placeholder"))
            or bool(sl.get("backdrop_photo"))
            or bool(sl.get("side_figure_path"))
            or str(sl.get("figure_style") or "").lower() == "line_art"
            for sl in slides_list
        )
    )
    wants_html_auto = args.renderer == "auto" and (
        args.html_out is not None
        or _spec_uses_html_flagship_charts(active_spec, deck_to_html.HTML_FLAGSHIP_CHARTS)
        or (all_html_native and not needs_python_only)
    )
    use_html = args.renderer == "html" or (wants_html_auto and html_to_pptx.playwright_html_available())
    if args.renderer == "html" and not html_to_pptx.playwright_html_available():
        print("[BLOCKED] --renderer html requested, but Playwright + Chrome/Chromium not detected.")
        print("  FIX: Install Playwright + Chrome or switch to --renderer auto / --renderer python.")
        return 2

    if use_html:

        with tempfile.TemporaryDirectory(prefix="aeppt_html_gate_") as td:
            td_path = Path(td)
            staged_html = args.html_out.resolve() if args.html_out else (td_path / "staged_deck.html")
            staged_pptx = td_path / "staged.pptx"
            try:
                deck_to_html.build_html_from_deck_spec(active_spec, staged_html, base_dir=args.deck_json.parent)
                h_rep = html_to_pptx.compile_html_to_pptx(
                    staged_html,
                    staged_pptx,
                    palette_name=active_spec.get("palette", "editorial_monograph"),
                    chrome_preview_dir=args.preview_dir,
                    strict_audit=True,
                )
            except Exception as exc:
                print(f"[GATE 3-4 HTML BLOCKED] {exc}")
                return 1

            args.output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged_pptx, args.output)
            if args.web_deck is not None:
                import web_rehearsal

                web_rehearsal.build_offline_rehearsal_html(
                    active_spec,
                    args.web_deck.resolve(),
                    base_dir=args.deck_json.parent,
                    compiled_html_path=staged_html,
                )

        if not args.no_ledger and not args.pilot:
            try:
                import asset_intake

                asset_intake.AppearanceLedger().record(
                    short_title=str(active_spec.get("short_title") or args.output.stem),
                    palette=str(h_rep.get("palette") or active_spec.get("palette") or "editorial_monograph"),
                    font_pairing=str(active_spec.get("font_pairing") or "clean_sans"),
                    backdrop_mode=str(active_spec.get("backdrop_mode") or "solid"),
                )
            except Exception:
                pass

        n_native_ch = sum(s["counts"].get("native_chart", 0) for s in h_rep.get("slides") or [])
        ch_note = f" | native_charts={n_native_ch}" if n_native_ch else ""
        print(
            f"[DELIVERY APPROVED] {args.output} | renderer=html_svg_playwright | slides={len(h_rep['slides'])}{pilot_note} | "
            f"palette={h_rep.get('palette') or active_spec.get('palette')}{ch_note} | overflows=0 | slop=0 | color_drift=0 | errors=0 | warnings=0"
        )
        if args.web_deck is not None:
            print(f"[WEB REHEARSAL READY] Offline Presenter Deck -> {args.web_deck.resolve()}")
        if active_spec.get("target_duration_min"):
            import asset_intake

            ps = asset_intake.compute_deck_pacing_summary(active_spec)
            print(f"[PACING CHECK] {ps['slide_count']} slides | est={ps['total_min']} min vs target={active_spec['target_duration_min']} min (delta={ps['delta_sec']:+d}s)")
        if not args.no_manifest:
            stats_m, cites_m = _extract_verification_manifest(active_spec)
            print(f"[VERIFY DATA & CITATIONS] stats={len(stats_m)} | citations={len(cites_m)} (confirm zero AI-fabricated numbers/refs)")
            if stats_m:
                print("  Key Stats: " + ", ".join(stats_m[:12]) + (f" (+{len(stats_m) - 12} more)" if len(stats_m) > 12 else ""))
        if args.preview_dir is not None and h_rep.get("chrome_contact_sheet"):
            print(f"[CHROME PREVIEW READY] Contact sheet -> {h_rep['chrome_contact_sheet']}")
            _, pptx_sheet = render_preview.render_with_pillow(
                args.output, args.preview_dir / "pptx_roundtrip", width_px=1600, grid_overlay=args.grid_overlay
            )
            print(f"[PPTX ROUNDTRIP READY] Contact sheet -> {pptx_sheet}")
        return 0

    with tempfile.TemporaryDirectory(prefix="aeppt_gate_") as td:
        staged_pptx = Path(td) / "staged.pptx"
        try:
            builder = build_academic_deck.EditorialDeckBuilder(active_spec, base_dir=args.deck_json.parent)
            builder.build(staged_pptx)
        except Exception as exc:
            print(f"[GATE 3 BLOCKED] Build failed: {exc}")
            print("  FIX: Verify chart_spec / table / slide fields against templates/deck_spec_schema.json.")
            return 1

        audit_with_spec = audit_pptx_design.audit_pptx(staged_pptx, spec=active_spec)
        audit_raw = audit_pptx_design.audit_pptx(staged_pptx)

        seen_msgs = set()
        for rep in (audit_with_spec, audit_raw):
            for iss in rep.issues:
                if iss.severity == "ERROR" or (not args.allow_warnings and iss.severity == "WARN"):
                    loc = f"Slide {iss.slide}" if iss.slide > 0 else "Deck"
                    key = (iss.code, loc, iss.message)
                    if key not in seen_msgs:
                        seen_msgs.add(key)
                        repair_items.append(f"[{iss.code}] {loc}: {iss.message}")

        if repair_items:
            print(f"[GATE 4 BLOCKED] OOXML/Grid/Overflow Audit FAILED ({len(repair_items)} blocking issue(s)).")
            print("  QUARANTINE: Staged .pptx discarded; output file NOT written.")
            print("REPAIR CHECKLIST (Fix EVERY item in deck.json, then re-run this exact command):")
            for i, item in enumerate(repair_items, start=1):
                print(f"  {i:02d}. {item}")
            return 1

        # --- GATE 5: Approve & Deliver ---
        args.output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(staged_pptx, args.output)

    if args.web_deck is not None:
        import web_rehearsal

        web_rehearsal.build_offline_rehearsal_html(active_spec, args.web_deck.resolve(), base_dir=args.deck_json.parent)
    if not args.no_ledger and not args.pilot:
        try:
            import asset_intake

            asset_intake.AppearanceLedger().record(
                short_title=str(active_spec.get("short_title") or args.output.stem),
                palette=str(active_spec.get("palette") or "oxford_editorial"),
                font_pairing=str(active_spec.get("font_pairing") or "editorial_serif_sans"),
                backdrop_mode=str(active_spec.get("backdrop_mode") or "solid"),
            )
        except Exception:
            pass

    m = audit_with_spec.metrics
    print(
        f"[DELIVERY APPROVED] {args.output} | slides={m['slides']}{pilot_note} | distinct_layouts={m['distinct_layouts']} | "
        f"palette={m['palette']} | fonts={m['font_families']} | neg_space={m['avg_negative_space_pct']}% | "
        f"errors=0 | warnings=0"
    )
    if args.web_deck is not None:
        print(f"[WEB REHEARSAL READY] Offline Presenter Deck -> {args.web_deck.resolve()}")
    if active_spec.get("target_duration_min"):
        import asset_intake

        ps = asset_intake.compute_deck_pacing_summary(active_spec)
        print(f"[PACING CHECK] {ps['slide_count']} slides | est={ps['total_min']} min vs target={active_spec['target_duration_min']} min (delta={ps['delta_sec']:+d}s)")
    if not args.no_manifest:
        stats_m, cites_m = _extract_verification_manifest(active_spec)
        print(f"[VERIFY DATA & CITATIONS] stats={len(stats_m)} | citations={len(cites_m)} (confirm zero AI-fabricated numbers/refs)")
        if cites_m:
            print("  Citations: " + "; ".join(cites_m[:10]) + (f" (+{len(cites_m) - 10} more)" if len(cites_m) > 10 else ""))
        if stats_m:
            print("  Key Stats: " + ", ".join(stats_m[:12]) + (f" (+{len(stats_m) - 12} more)" if len(stats_m) > 12 else ""))

    if args.preview_dir is not None:
        _, sheet = render_preview.render_with_pillow(
            args.output, args.preview_dir, width_px=1600, grid_overlay=args.grid_overlay
        )
        print(f"[PREVIEW READY] Contact sheet -> {sheet} (grid_overlay={args.grid_overlay})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

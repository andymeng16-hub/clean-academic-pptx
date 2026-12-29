#!/usr/bin/env python3
"""
Stage 1 · Asset-First Intake, Pacing Calculator & Appearance Ledger (scripts/asset_intake.py)

Cleanly separates pre-production intake from rendering:
  1. `extract_visual_assets(input_path, out_dir)`:
     Scans an input `.pdf` paper or `.pptx` draft BEFORE authoring `deck.json`, extracts
     embedded high-resolution images losslessly, evaluates effective projection DPI, and
     writes `asset_manifest.json` + `asset_manifest.md` so genuine experimental figures
     are preserved rather than carelessly dropped into text boxes.
  2. `compute_pacing_plan(duration_min, mode)`:
     Maps target talk duration (e.g. 10 / 15 / 30 / 45 min) to disciplined academic slide
     counts and per-slide `duration_sec` pacing budgets.
  3. `AppearanceLedger`:
     Lightweight local-only anti-repetition ledger (`~/.cache/clean-academic-pptx/appearance_ledger.json`)
     tracking recently used palette families & covers so consecutive lab talks avoid
     reusing the exact same default look.
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from design_tokens import PALETTE_FAMILIES, resolve_palette_name  # noqa: E402

DEFAULT_LEDGER_PATH = Path.home() / ".cache" / "clean-academic-pptx" / "appearance_ledger.json"


# =============================================================================
# 1. TALK DURATION -> ACADEMIC SLIDE PACING CALCULATOR
# =============================================================================

def compute_pacing_plan(duration_min: float, mode: str = "paper_seminar") -> Dict[str, Any]:
    """
    Compute disciplined academic slide count & per-slide timing targets from talk duration.
    - paper_seminar: ~1.4 min/slide (10 min -> 7-8 slides, 15 min -> 10-11 slides, 30 min -> 20-21 slides)
    - grant_proposal: ~1.2 min/slide (15 min -> 12 slides, 30 min -> 24 slides)
    """
    mins = max(3.0, float(duration_min))
    sec_per_slide = 75 if mode == "grant_proposal" else 88
    rec_slides = max(4, min(36, int(round((mins * 60.0) / sec_per_slide))))
    cover_sec = 30
    rem_sec = max(60, int(round(mins * 60.0)) - cover_sec)
    per_body_sec = max(45, int(round(rem_sec / max(1, rec_slides - 1))))
    return {
        "target_duration_min": round(mins, 1),
        "target_duration_sec": int(round(mins * 60.0)),
        "mode": mode,
        "recommended_slides": rec_slides,
        "cover_duration_sec": cover_sec,
        "avg_body_slide_sec": per_body_sec,
        "guidance": (
            f"{mins:.0f} min {mode} -> target {rec_slides} slides "
            f"(~{cover_sec}s cover + ~{per_body_sec}s per content slide; leave 10-15% buffer for Q&A)."
        ),
    }


def compute_deck_pacing_summary(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Sum per-slide `duration_sec` (using smart defaults when omitted) against `target_duration_min`."""
    slides = list(spec.get("slides") or [])
    per_slide: List[int] = []
    for idx, sl in enumerate(slides):
        raw = sl.get("duration_sec")
        if raw is not None:
            per_slide.append(max(15, int(raw)))
        else:
            lay = str(sl.get("layout") or "")
            per_slide.append(30 if lay == "cover_editorial" else (25 if lay == "section_monolith" else 80))
    total_sec = sum(per_slide)
    target_min = spec.get("target_duration_min")
    target_sec = int(round(float(target_min) * 60.0)) if target_min else None
    delta_sec = (total_sec - target_sec) if target_sec is not None else None
    return {
        "slide_count": len(slides),
        "per_slide_sec": per_slide,
        "total_sec": total_sec,
        "total_min": round(total_sec / 60.0, 1),
        "target_sec": target_sec,
        "delta_sec": delta_sec,
    }


# =============================================================================
# 2. CROSS-PROJECT APPEARANCE LEDGER (LOCAL-ONLY ANTI-REPETITION)
# =============================================================================

class AppearanceLedger:
    """Tracks recent deck palettes/fonts locally so repeat talks avoid identical default styling."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or DEFAULT_LEDGER_PATH

    def load(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return list(data) if isinstance(data, list) else []
        except Exception:
            return []

    def record(self, *, short_title: str, palette: str, font_pairing: str, backdrop_mode: str = "solid") -> None:
        pal_id = resolve_palette_name(palette)
        fam_id = next((fid for fid, f in PALETTE_FAMILIES.items() if pal_id in f.palettes), "minimalist_monochrome")
        entries = self.load()
        entries.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "short_title": str(short_title or "")[:80],
                "palette": pal_id,
                "family": fam_id,
                "font_pairing": str(font_pairing or ""),
                "backdrop_mode": str(backdrop_mode or "solid"),
            }
        )
        entries = entries[-20:]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def recommend_fresh_families(self, k: int = 3) -> List[str]:
        """Return `k` distinct palette families, deprioritizing the most recently used family."""
        all_fams = list(PALETTE_FAMILIES.keys())
        entries = self.load()
        if not entries:
            return all_fams[:k]
        recent_last = entries[-1].get("family")
        recent_counts: Dict[str, int] = {f: 0 for f in all_fams}
        for e in entries[-6:]:
            fam = e.get("family")
            if fam in recent_counts:
                recent_counts[fam] += 1
        ordered = sorted(all_fams, key=lambda f: (1 if f == recent_last else 0, recent_counts[f], all_fams.index(f)))
        return ordered[:k]


# =============================================================================
# 3. ASSET-FIRST PDF / PPTX VISUAL INVENTORY EXTRACTOR
# =============================================================================

def _classify_image_asset(img_path: Path, hero_width_in: float = 7.73) -> Dict[str, Any]:
    with Image.open(img_path) as im:
        w, h = im.size
        mode = im.mode
        # Quick saturation / color-complexity heuristic to flag glossy illustrations
        small = im.convert("RGB").resize((64, 64))
        px = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
        sat_cnt = sum(1 for r, g, b in px if (max(r, g, b) - min(r, g, b)) > 55)
        sat_ratio = round(sat_cnt / max(1, len(px)), 3)
    eff_dpi = round(w / hero_width_in, 1)
    aspect = round(w / max(1, h), 2)
    if eff_dpi < 110.0:
        action = "REBUILD_NATIVE_CHART"
        reason = f"Low resolution ({w}x{h}, ~{eff_dpi} DPI at hero width < 110 DPI gate); rebuild cleanly as chart/SVG."
    elif sat_ratio > 0.45:
        action = "REDRAW_LINEART"
        reason = f"High-saturation illustration ({w}x{h}, sat={sat_ratio:.2f}); keep topology and optionally apply figure_style='line_art'."
    else:
        action = "KEEP_ORIGINAL"
        reason = f"Sharp original research asset ({w}x{h}, ~{eff_dpi} DPI); preserve directly via figure_path."
    return {
        "file": str(img_path),
        "name": img_path.name,
        "width_px": w,
        "height_px": h,
        "aspect_ratio": aspect,
        "color_mode": mode,
        "effective_hero_dpi": eff_dpi,
        "saturation_ratio": sat_ratio,
        "recommended_action": action,
        "reason": reason,
    }


def extract_visual_assets(input_path: Path, out_dir: Path, *, duration_min: Optional[float] = None, mode: str = "paper_seminar") -> Dict[str, Any]:
    """
    Asset-First Intake: inspect an input `.pdf` or `.pptx` and extract lossless visual
    assets + DPI classification + talk pacing plan BEFORE writing `deck.json`.
    """
    input_path = input_path.resolve()
    out_dir = out_dir.resolve()
    media_dir = out_dir / "extracted_assets"
    media_dir.mkdir(parents=True, exist_ok=True)
    ext = input_path.suffix.lower()

    assets: List[Dict[str, Any]] = []
    source_meta: Dict[str, Any] = {"input_file": str(input_path), "input_type": ext.lstrip(".")}

    if ext == ".pptx":
        with zipfile.ZipFile(input_path, "r") as zf:
            media_names = sorted(
                n for n in zf.namelist()
                if n.startswith("ppt/media/") and Path(n).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            )
            slide_names = [n for n in zf.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")]
            source_meta["slide_count"] = len(slide_names)
            for idx, mname in enumerate(media_names, start=1):
                raw = zf.read(mname)
                target = media_dir / f"asset_{idx:02d}_{Path(mname).name}"
                target.write_bytes(raw)
                try:
                    assets.append(_classify_image_asset(target))
                except Exception:
                    pass

    elif ext == ".pdf":
        # Prefer `pdfimages` (poppler) or `pypdf` / `fitz` if installed; never fail if optional extractor is absent!
        extracted_any = False
        if shutil.which("pdfimages"):
            res = subprocess.run(
                ["pdfimages", "-png", str(input_path), str(media_dir / "pdf_fig")],
                capture_output=True, text=True,
            )
            if res.returncode == 0:
                for p_img in sorted(media_dir.glob("pdf_fig-*.png")):
                    try:
                        with Image.open(p_img) as im:
                            if im.width < 120 or im.height < 80:
                                p_img.unlink(missing_ok=True)
                                continue
                        assets.append(_classify_image_asset(p_img))
                        extracted_any = True
                    except Exception:
                        pass

        if not extracted_any:
            try:
                import pypdf  # type: ignore

                reader = pypdf.PdfReader(str(input_path))
                source_meta["page_count"] = len(reader.pages)
                idx = 0
                for p_i, pg in enumerate(reader.pages, start=1):
                    for img_obj in getattr(pg, "images", []):
                        idx += 1
                        try:
                            im = Image.open(io.BytesIO(img_obj.data))
                            if im.width < 120 or im.height < 80:
                                continue
                            out_p = media_dir / f"p{p_i:02d}_fig_{idx:02d}.png"
                            im.save(out_p)
                            item = _classify_image_asset(out_p)
                            item["pdf_page"] = p_i
                            assets.append(item)
                            extracted_any = True
                        except Exception:
                            pass
            except Exception:
                source_meta["extractor_note"] = "No embedded raster images extracted (PDF figures may be vector-drawn; rebuild cleanly via native_chart or SVG)."

    pacing = compute_pacing_plan(duration_min, mode=mode) if duration_min else None
    ledger = AppearanceLedger()
    fresh_families = ledger.recommend_fresh_families(k=3)

    manifest = {
        "source": source_meta,
        "asset_count": len(assets),
        "assets": assets,
        "pacing_plan": pacing,
        "recommended_fresh_palette_families": fresh_families,
    }
    json_path = out_dir / "asset_manifest.json"
    json_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md_lines = [
        f"# Visual Asset & Intake Manifest — `{input_path.name}`",
        "",
        f"- **Input**: `{input_path}` ({source_meta.get('input_type', '').upper()})",
        f"- **Extracted Visual Assets**: {len(assets)}",
        f"- **Fresh Palette Family Recommendations (Anti-Repetition Ledger)**: `{', '.join(fresh_families)}`",
    ]
    if pacing:
        md_lines.append(f"- **Talk Pacing Plan**: {pacing['guidance']}")
    md_lines.append("")
    if assets:
        md_lines.extend([
            "## Extracted Figures & Preservation Classification",
            "",
            "| # | Asset | Dimensions | Hero DPI | Action | Guidance |",
            "|---|---|---|---|---|---|",
        ])
        for i, a in enumerate(assets, start=1):
            md_lines.append(
                f"| {i:02d} | `{a['name']}` | {a['width_px']}×{a['height_px']} | {a['effective_hero_dpi']} | **{a['recommended_action']}** | {a['reason']} |"
            )
    else:
        md_lines.append("> No standalone raster images extracted. Use native editable charts (`--native-charts`), econometric Matplotlib figures, or the 6 Editorial Logic Graphics (`editorial_parallel` / `editorial_hub` / `editorial_process` / `editorial_cycle` / `editorial_pyramid` / `magazine_spread`).")

    md_path = out_dir / "asset_manifest.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    manifest["manifest_json"] = str(json_path)
    manifest["manifest_md"] = str(md_path)
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="Stage 1 Asset-First Intake, Pacing Calculator & Fresh Palette Recommender.")
    ap.add_argument("input_file", type=Path, help="Input .pdf paper or .pptx draft")
    ap.add_argument("-o", "--output-dir", type=Path, required=True, help="Directory for asset_manifest.json/.md and extracted assets")
    ap.add_argument("--duration", type=float, default=None, help="Target talk duration in minutes (e.g. 15)")
    ap.add_argument("--mode", default="paper_seminar", choices=("paper_seminar", "grant_proposal"))
    args = ap.parse_args()

    res = extract_visual_assets(args.input_file, args.output_dir, duration_min=args.duration, mode=args.mode)
    print(f"[INTAKE READY] assets={res['asset_count']} | manifest={res['manifest_md']}")
    if res.get("pacing_plan"):
        print(f"  Pacing: {res['pacing_plan']['guidance']}")
    print(f"  Fresh Palette Families: {', '.join(res['recommended_fresh_palette_families'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

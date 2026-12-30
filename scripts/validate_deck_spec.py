#!/usr/bin/env python3
"""
Strict Deck Spec Schema, Density Budget & Safe Auto-Normalizer (validate_deck_spec.py)

Hard guardrails engineered specifically for WorkBuddy and low-reasoning / noisy-token LLMs:
1. STRICT KEY WHITELIST: Rejects hallucinated AI-slop keys (`cards`, `box_color`, `gradient`,
   `shadow`, `icon`, `badge`, `rounded`, `bg_color`, `custom_color`, etc.) immediately.
2. STRICT ENUM WHITELIST: Enforces exact valid `layout` (23), `palette` (17), `font_pairing` (6),
   and `chart_spec.type` (21) identifiers — zero invented names or arbitrary hex overrides.
3. HARD PER-SLOT DENSITY BUDGETS: Enforces deterministic character, word, bullet, and table-row
   caps BEFORE PPTX build so weak models cannot cram essays or overflow grid cells.
4. PRE-BUILD RHYTHM CHECK: Rejects consecutive duplicate layouts before rendering.
5. SAFE AUTO-NORMALIZER (`--auto-fix`): Mechanically repairs pure syntactic errors (Every-Word
   Capitalization on phrases, omitted leading zeros `.04` -> `0.04`, trailing phrase periods,
   decorative kicker slashes `01 / Title` -> `01  Title`) without touching numbers or meaning.

Zero external dependencies beyond Python 3.9+ stdlib + sibling skill modules.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from audit_slide_text import OMITTED_LEADING_ZERO_RE, auto_capitalize_phrase  # noqa: E402
from design_tokens import FONT_PAIRINGS, PALETTE_FAMILIES, PALETTES, is_valid_palette_or_family  # noqa: E402
from generative_art_engine import ALL_ART_STYLES  # noqa: E402
from illustration_engine import validate_illustration_spec  # noqa: E402


VALID_MODES: Set[str] = {"paper_seminar", "grant_proposal"}
VALID_BACKDROP_MODES: Set[str] = {"solid", "paper_grain"}

VALID_LAYOUTS: Set[str] = {
    "cover_editorial",
    "section_monolith",
    "thesis_asymmetric_split",
    "empirical_figure_dominant",
    "booktabs_table_spread",
    "equation_derivation",
    "two_column_contrast",
    "horizontal_ledger",
    "kpi_metric_lead",
    "matrix_framework",
    "timeline_process",
    "conclusion_synthesis",
    "gantt_roadmap",
    "wbs_hierarchy",
    "cpm_network",
    "raci_matrix",
    "stage_gate",
    "multi_panel_charts",
    "kpi_architecture_split",
    "small_multiples_grid",
    "executive_matrix_summary",
    "strategy_evidence_split",
    "swimlane_strategy_matrix",
    "research_report_synthesis",
    "team_platform_grid",
    "regression_visual_split",
    "table_chart_diagnosis",
    "curve_minibar_dashboard",
    "dark_sidebar_split",
    "composed_grid",
    "magazine_spread",
}

VALID_CHART_TYPES: Set[str] = {
    "event_study",
    "bar_comparison",
    "line_series",
    "waterfall_bridge",
    "stacked_bar_cagr",
    "clustered_diff_bar",
    "marimekko",
    "butterfly_tornado",
    "evm_burndown",
    "risk_matrix",
    "area_line_combo",
    "combo_bar_line",
    "line_target_band",
    "radar_multi_dim",
    "bubble_matrix",
    "treemap_drivers",
    "donut_small_multiples",
    "marginal_effects_jn",
    "inverted_u",
    "forest_robustness",
    "venn_three_way",
    "causal_loop_diagram",
    "harvey_ball_matrix",
    "research_roadmap_flow",
    "mechanism_architecture_flow",
    "hanging_baseline_bar",
    "node_link_metrics",
    "stacked_winner_minibars",
    "editorial_cover_plate",
    "sankey_flow",
    "thin_ring_donut",
    "regional_corridor_map",
    "tonal_chevron_flow",
    "editorial_parallel",
    "editorial_hub",
    "editorial_process",
    "editorial_cycle",
    "editorial_pyramid",
}

ALLOWED_TOP_KEYS: Set[str] = {
    "$comment",
    "mode",
    "palette",
    "font_pairing",
    "backdrop_mode",
    "short_title",
    "running_footer",
    "slides",
    "custom_palette",
    "custom_fonts",
    "progressive_reveal",
    "dim_after_reveal",
    "native_charts",
    "target_duration_min",
    "frame_style",
    "art_style",
}

ALLOWED_SLIDE_KEYS: Set[str] = {
    "layout",
    "kicker",
    "title",
    "title_size",
    "subtitle",
    "meta_phrase",
    "meta_phrases",
    "source",
    "speaker_notes",
    "narrative_brief",
    "dark_canvas",
    "backdrop_mode",
    "backdrop_photo",
    "photo_desaturate",
    "section_number",
    "scope_bullets",
    "mirror",
    "left_title",
    "left_subtitle",
    "right_title",
    "right_subtitle",
    "bullets",
    "left_bullets",
    "right_bullets",
    "takeaways",
    "kpi_value",
    "kpi_label",
    "hero_stat",
    "hero_label",
    "hero_caption",
    "pull_quote",
    "quote_attribution",
    "side_metrics",
    "side_blocks",
    "figure_path",
    "side_figure_path",
    "figure_style",
    "schematic",
    "illustration_spec",
    "image_placeholder",
    "figure_caption",
    "alt_text",
    "lead_bullets",
    "bottom_takeaway",
    "bottom_takeaway_style",
    "frame_style",
    "members",
    "platforms",
    "left_metrics",
    "left_chart_spec",
    "right_chart_spec",
    "mid_title",
    "mid_chart_spec",
    "diagnosis_blocks",
    "takeaway_blocks",
    "bottom_metrics",
    "sidebar_metrics",
    "bottom_metric",
    "implication",
    "key_takeaway_title",
    "key_takeaway_bullets",
    "marginalia",
    "seal_mark",
    "composition",
    "divider",
    "zones",
    "bottom_strip",
    "progressive_reveal",
    "dim_after_reveal",
    "reveal_mode",
    "duration_sec",
    "chart_spec",
    "table",
    "equation_label",
    "equation_latex",
    "equation_text",
    "notation_bullets",
    "assumptions",
    "rows",
    "metrics",
    "x_axis_label",
    "y_axis_label",
    "quadrants",
    "milestones",
    "periods",
    "review_at",
    "review_label",
    "tasks",
    "root_title",
    "work_packages",
    "activities",
    "edges",
    "stages",
    "variant",
    "panels",
    "layers",
    "top_columns",
    "matrix_title",
    "pillars",
    "foundation",
    "left_top_title",
    "left_top_table",
    "left_bottom_title",
    "left_bottom_table",
    "left_bottom_bullets",
    "right_top_title",
    "right_top_table",
    "right_bottom_title",
    "right_bottom_bullets",
    "swimlanes",
}

# Explicit AI-slop keys to give ultra-clear error messages when weak models hallucinate them
BANNED_SLOP_KEY_HINTS: Dict[str, str] = {
    "cards": "Cards are strictly banned (R01). Use `horizontal_ledger`, `executive_matrix_summary`, or `two_column_contrast`.",
    "card": "Cards are strictly banned (R01). Use open typography on the 12x8 grid.",
    "boxes": "Boxes are strictly banned (R01). Use open typography + at most 3 thin anchor rules.",
    "background_color": "Freehand colors are banned (R04). Lock ONE preset in top-level `palette`.",
    "bg_color": "Freehand colors are banned (R04). Lock ONE preset in top-level `palette`.",
    "accent_color": "Freehand colors are banned (R04). Lock ONE preset in top-level `palette`.",
    "color": "Freehand colors are banned (R04). Lock ONE preset in top-level `palette`.",
    "colors": "Freehand colors are banned (R04). Lock ONE preset in top-level `palette`.",
    "gradient": "Gradients are strictly banned (R02).",
    "shadow": "Shadows are strictly banned (R01).",
    "rounded": "Rounded containers are strictly banned (R01).",
    "icons": "Decorative icons are strictly banned (R02).",
    "icon": "Decorative icons are strictly banned (R02).",
    "badge": "Capsule badges/tags are strictly banned (R02).",
    "badges": "Capsule badges/tags are strictly banned (R02).",
    "tags": "Capsule tags are strictly banned (R02).",
    "paragraph": "Bare prose paragraphs are banned (R06). Convert to LaTeX Beamer `bullets`.",
    "paragraphs": "Bare prose paragraphs are banned (R06). Convert to LaTeX Beamer `bullets`.",
    "body_text": "Bare prose is banned (R06). Convert to LaTeX Beamer `bullets`.",
    "summary_banner": "Bottom summary banners are banned (R05).",
}

# Required keys per layout so weak models cannot produce empty/broken slides
LAYOUT_REQUIRED_ANY: Dict[str, List[Tuple[str, ...]]] = {
    "cover_editorial": [("title",)],
    "section_monolith": [("title",)],
    "thesis_asymmetric_split": [("title",), ("bullets",)],
    "empirical_figure_dominant": [("title",), ("chart_spec", "figure_path", "illustration_spec", "schematic", "image_placeholder")],
    "booktabs_table_spread": [("title",), ("table",)],
    "equation_derivation": [("title",), ("equation_latex", "equation_text")],
    "two_column_contrast": [("title",), ("left_bullets",), ("right_bullets",)],
    "horizontal_ledger": [("title",), ("rows",)],
    "kpi_metric_lead": [("title",), ("metrics",), ("bullets",)],
    "matrix_framework": [("title",), ("quadrants",)],
    "timeline_process": [("title",), ("milestones", "chart_spec")],
    "conclusion_synthesis": [("title",), ("takeaways", "bullets")],
    "gantt_roadmap": [("title",), ("tasks",)],
    "wbs_hierarchy": [("title",), ("work_packages",)],
    "cpm_network": [("title",), ("activities",)],
    "raci_matrix": [("title",), ("table",)],
    "stage_gate": [("title",), ("stages",)],
    "multi_panel_charts": [("title",), ("panels",)],
    "kpi_architecture_split": [("title",), ("layers",)],
    "research_report_synthesis": [("title",), ("chart_spec", "figure_path", "illustration_spec", "schematic", "panels", "zones", "table", "image_placeholder")],
    "team_platform_grid": [("title",), ("members",)],
    "regression_visual_split": [("title",), ("left_metrics", "left_chart_spec", "right_chart_spec", "chart_spec")],
    "table_chart_diagnosis": [("title",), ("table",), ("chart_spec", "figure_path")],
    "curve_minibar_dashboard": [("title",), ("left_chart_spec", "chart_spec")],
    "small_multiples_grid": [("title",), ("panels",)],
    "executive_matrix_summary": [("title",), ("top_columns",), ("pillars",)],
    "strategy_evidence_split": [("title",), ("table", "left_top_table", "left_bottom_table", "right_top_table")],
    "swimlane_strategy_matrix": [("title",), ("swimlanes",)],
    "dark_sidebar_split": [("title",), ("chart_spec", "figure_path", "illustration_spec", "schematic", "table", "bullets")],
    "composed_grid": [("title",), ("zones",)],
    "magazine_spread": [("title",), ("hero_stat", "kpi_value", "pull_quote")],
}

KICKER_SLASH_RE = re.compile(r"^(\d{1,2})\s*/\s*(.+)$")


@dataclass
class ValidationIssue:
    severity: str  # "ERROR" or "WARN"
    code: str
    location: str
    message: str
    fix: str = ""


@dataclass
class SpecValidationReport:
    issues: List[ValidationIssue] = field(default_factory=list)
    fixes_applied: List[str] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "ERROR")

    @property
    def warn_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == "WARN")

    @property
    def passed(self) -> bool:
        return self.error_count == 0


def _weighted_char_len(text: str) -> float:
    return sum(1.85 if "\u4e00" <= ch <= "\u9fff" else 1.0 for ch in text)


def _fix_leading_zeros(text: str) -> str:
    return OMITTED_LEADING_ZERO_RE.sub(lambda m: f"0{m.group(0)}", text)


def _safe_fix_phrase(text: str, is_kicker: bool = False) -> Tuple[str, bool]:
    orig = text
    s = text.strip()
    kicker_num = None
    if is_kicker:
        m = KICKER_SLASH_RE.match(s)
        if m:
            kicker_num = m.group(1)
            s = m.group(2).strip()
        else:
            m2 = re.match(r"^(\d{1,2})\s{2,}(.+)$", s)
            if m2:
                kicker_num = m2.group(1)
                s = m2.group(2).strip()
    s = _fix_leading_zeros(s)
    # Remove trailing sentence period except standard abbreviations
    if s.endswith("。") or (s.endswith(".") and not re.search(r"(?:et\s+al\.|[A-Z]\.|\bFig\.|\bEq\.|\bNo\.|\bvs\.)$", s)):
        s = s.rstrip(".。")
    s = auto_capitalize_phrase(s)
    if kicker_num is not None:
        s = f"{kicker_num}  {s}"
    return s, (s != orig)


def normalize_deck_spec(deck: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """
    Apply ONLY 100% safe syntactic fixes (zero semantic/numerical alterations):
    - Leading-zero restoration (`.04` -> `0.04`)
    - Strict Every-Word Capitalization on phrase slots
    - Decorative kicker slash removal (`01 / Title` -> `01  Title`)
    - Trailing period removal on phrase slots
    - Decorative pipe cleanup in footer/meta (`A | B` -> `A, B`)
    """
    fixed = copy.deepcopy(deck)
    changelog: List[str] = []

    if isinstance(fixed.get("running_footer"), str) and " | " in fixed["running_footer"]:
        old = fixed["running_footer"]
        fixed["running_footer"] = old.replace(" | ", ", ")
        changelog.append(f"running_footer: replaced pipe separator -> '{fixed['running_footer']}'")

    def fix_phrase_in_obj(obj: Dict[str, Any], key: str, loc: str, is_kicker: bool = False) -> None:
        val = obj.get(key)
        if isinstance(val, str) and val.strip():
            new_v, changed = _safe_fix_phrase(val, is_kicker=is_kicker)
            if changed:
                obj[key] = new_v
                changelog.append(f"{loc}.{key}: '{val}' -> '{new_v}'")

    def fix_bullets_lz(bullets: Any, loc: str) -> None:
        if not isinstance(bullets, list):
            return
        for idx, item in enumerate(bullets, start=1):
            if isinstance(item, dict):
                if item.get("lead_in"):
                    fix_phrase_in_obj(item, "lead_in", f"{loc}[{idx}]")
                if isinstance(item.get("text"), str):
                    new_t = _fix_leading_zeros(item["text"])
                    if new_t != item["text"]:
                        changelog.append(f"{loc}[{idx}].text: restored leading zero(s)")
                        item["text"] = new_t
                if isinstance(item.get("sub_bullets"), list):
                    for s_idx, sub in enumerate(item["sub_bullets"], start=1):
                        if isinstance(sub, str):
                            new_s = _fix_leading_zeros(sub)
                            if new_s != sub:
                                changelog.append(f"{loc}[{idx}].sub[{s_idx}]: restored leading zero(s)")
                                item["sub_bullets"][s_idx - 1] = new_s
                        elif isinstance(sub, dict):
                            if sub.get("lead_in"):
                                fix_phrase_in_obj(sub, "lead_in", f"{loc}[{idx}].sub[{s_idx}]")
                            if isinstance(sub.get("text"), str):
                                new_s = _fix_leading_zeros(sub["text"])
                                if new_s != sub["text"]:
                                    changelog.append(f"{loc}[{idx}].sub[{s_idx}].text: restored leading zero(s)")
                                    sub["text"] = new_s
            elif isinstance(item, str):
                new_t = _fix_leading_zeros(item)
                if new_t != item:
                    changelog.append(f"{loc}[{idx}]: restored leading zero(s)")
                    bullets[idx - 1] = new_t

    for s_idx, slide in enumerate(fixed.get("slides") or [], start=1):
        if not isinstance(slide, dict):
            continue
        sloc = f"slide[{s_idx}]"
        fix_phrase_in_obj(slide, "kicker", sloc, is_kicker=True)
        for pk in (
            "title", "subtitle", "meta_phrase", "left_title", "right_title",
            "matrix_title", "left_top_title", "left_bottom_title", "right_top_title",
            "right_bottom_title", "x_axis_label", "y_axis_label", "figure_caption", "equation_label",
        ):
            if isinstance(slide.get(pk), str) and " | " in slide[pk]:
                slide[pk] = slide[pk].replace(" | ", ", ")
                changelog.append(f"{sloc}.{pk}: replaced pipe separator")
            fix_phrase_in_obj(slide, pk, sloc)

        if isinstance(slide.get("meta_phrases"), list):
            for idx, mp in enumerate(slide["meta_phrases"]):
                if isinstance(mp, str):
                    mp2 = mp.replace(" | ", ", ").replace(" ｜ ", "，")
                    new_mp, ch = _safe_fix_phrase(mp2)
                    if new_mp != mp:
                        slide["meta_phrases"][idx] = new_mp
                        changelog.append(f"{sloc}.meta_phrases[{idx + 1}]: normalized phrase")

        for bk in (
            "bullets", "left_bullets", "right_bullets", "left_bottom_bullets",
            "right_bottom_bullets", "takeaways", "assumptions", "notation_bullets", "scope_bullets",
        ):
            fix_bullets_lz(slide.get(bk), f"{sloc}.{bk}")

        for tkey in ("table", "left_top_table", "left_bottom_table", "right_top_table"):
            tbl = slide.get(tkey)
            if isinstance(tbl, dict):
                if isinstance(tbl.get("headers"), list):
                    for h_idx, h in enumerate(tbl["headers"]):
                        if isinstance(h, str) and any(ch.isalpha() for ch in h):
                            nh, ch = _safe_fix_phrase(h)
                            if ch:
                                tbl["headers"][h_idx] = nh
                                changelog.append(f"{sloc}.{tkey}.headers[{h_idx + 1}]: capitalized phrase")
                if isinstance(tbl.get("rows"), list):
                    for r_idx, row in enumerate(tbl["rows"]):
                        if isinstance(row, list):
                            for c_idx, cell in enumerate(row):
                                if isinstance(cell, str):
                                    nc = _fix_leading_zeros(cell)
                                    if nc != cell:
                                        row[c_idx] = nc
                                        changelog.append(f"{sloc}.{tkey}.rows[{r_idx + 1}][{c_idx + 1}]: restored leading zero")

        if isinstance(slide.get("source"), str):
            ns = _fix_leading_zeros(slide["source"])
            if ns != slide["source"]:
                slide["source"] = ns
                changelog.append(f"{sloc}.source: restored leading zero(s)")

    return fixed, changelog


def validate_deck_spec(
    deck: Any,
    *,
    allow_custom_palette: bool = False,
    allow_custom_fonts: bool = False,
) -> SpecValidationReport:
    """Strictly validate structure, whitelists, enums, and per-slot density budgets."""
    report = SpecValidationReport()
    if not isinstance(deck, dict):
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-ROOT", "deck", "Root JSON must be an object.", "Wrap deck specification in `{...}`.")
        )
        return report

    # 1. Top-level key whitelist
    for k in deck.keys():
        if k not in ALLOWED_TOP_KEYS:
            hint = BANNED_SLOP_KEY_HINTS.get(k, f"Allowed top-level keys: {sorted(ALLOWED_TOP_KEYS)}.")
            report.issues.append(
                ValidationIssue("ERROR", "SCHEMA-UNKNOWN-KEY", f"deck.{k}", f"Disallowed top-level key '{k}'.", hint)
            )

    if deck.get("custom_palette") and not allow_custom_palette:
        report.issues.append(
            ValidationIssue(
                "ERROR",
                "R04-CUSTOM-PALETTE-LOCKED",
                "deck.custom_palette",
                "Custom arbitrary hex palettes are locked in strict mode to prevent AI color drift.",
                f"Remove `custom_palette` and pick one of the 4 Color Families ({list(PALETTE_FAMILIES.keys())}) or 19 WCAG-verified `palette` presets: {sorted(PALETTES.keys())}.",
            )
        )
    if deck.get("custom_fonts") and not allow_custom_fonts:
        report.issues.append(
            ValidationIssue(
                "ERROR",
                "R04-CUSTOM-FONT-LOCKED",
                "deck.custom_fonts",
                "Custom font overrides are locked in strict mode.",
                f"Remove `custom_fonts` and pick one of: {sorted(FONT_PAIRINGS.keys())}.",
            )
        )

    # 2. Enum checks
    mode = deck.get("mode", "paper_seminar")
    if mode not in VALID_MODES:
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-ENUM", "deck.mode", f"Invalid mode '{mode}'.", f"Use one of: {sorted(VALID_MODES)}.")
        )
    palette = deck.get("palette", "oxford_editorial")
    if not is_valid_palette_or_family(str(palette)):
        report.issues.append(
            ValidationIssue(
                "ERROR",
                "SCHEMA-ENUM",
                "deck.palette",
                f"Unknown palette or color family '{palette}'.",
                f"Choose a Color Family ({list(PALETTE_FAMILIES.keys())}) or palette preset ({sorted(PALETTES.keys())}).",
            )
        )
    fp = deck.get("font_pairing", "editorial_serif_sans")
    if fp not in FONT_PAIRINGS:
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-ENUM", "deck.font_pairing", f"Unknown font_pairing '{fp}'.", f"Choose one of: {sorted(FONT_PAIRINGS.keys())}.")
        )
    bm = deck.get("backdrop_mode", "solid")
    if bm not in VALID_BACKDROP_MODES:
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-ENUM", "deck.backdrop_mode", f"Invalid backdrop_mode '{bm}'.", f"Use one of: {sorted(VALID_BACKDROP_MODES)}.")
        )
    art_st = deck.get("art_style")
    if art_st is not None and str(art_st).strip().lower() not in ALL_ART_STYLES:
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-ENUM", "deck.art_style", f"Invalid art_style '{art_st}'.", f"Use one of: {sorted(ALL_ART_STYLES)}.")
        )

    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        report.issues.append(
            ValidationIssue("ERROR", "SCHEMA-SLIDES", "deck.slides", "`slides` must be a non-empty JSON array.", "Add at least 1 slide object inside `slides`.")
        )
        return report

    prev_layout = None
    layouts_seen: List[str] = []

    for idx, slide in enumerate(slides, start=1):
        sloc = f"slide[{idx}]"
        if not isinstance(slide, dict):
            report.issues.append(ValidationIssue("ERROR", "SCHEMA-SLIDE-TYPE", sloc, "Slide entry must be a JSON object."))
            continue

        # Unknown / hallucinated AI-slop keys
        for k in slide.keys():
            if k not in ALLOWED_SLIDE_KEYS:
                hint = BANNED_SLOP_KEY_HINTS.get(k, f"Remove '{k}'. Consult templates/deck_spec_schema.json for allowed keys.")
                report.issues.append(
                    ValidationIssue("ERROR", "SCHEMA-UNKNOWN-KEY", f"{sloc}.{k}", f"Disallowed slide key '{k}'.", hint)
                )

        layout = slide.get("layout")
        if slide.get("subtitle") and layout != "cover_editorial":
            report.issues.append(
                ValidationIssue(
                    "ERROR",
                    "R05-CONTENT-SUBTITLE",
                    f"{sloc}.subtitle",
                    f"Subtitles are disallowed on '{layout}' slides; keep ONE crisp slide title only.",
                    "Delete `subtitle` on content/section slides (only `cover_editorial` may carry a cover subtitle).",
                )
            )
        if layout not in VALID_LAYOUTS:
            report.issues.append(
                ValidationIssue(
                    "ERROR",
                    "SCHEMA-LAYOUT-ENUM",
                    f"{sloc}.layout",
                    f"Unknown layout archetype '{layout}'.",
                    f"Choose strictly from the {len(VALID_LAYOUTS)} registered layouts: {sorted(VALID_LAYOUTS)}.",
                )
            )
            continue

        _editorial_logic_types = {
            "editorial_parallel",
            "editorial_hub",
            "editorial_process",
            "editorial_cycle",
            "editorial_pyramid",
            "tonal_chevron_flow",
        }
        cs_obj = slide.get("chart_spec") if isinstance(slide.get("chart_spec"), dict) else {}
        cs_type = str(cs_obj.get("type") or "")
        if layout == "composed_grid":
            layout_sig = f"composed_grid:{slide.get('composition', 'split_65_35')}:{slide.get('divider', 'whitespace')}"
        elif layout == "empirical_figure_dominant" and cs_type in _editorial_logic_types:
            sub_v = str(cs_obj.get("variant") or cs_obj.get("direction") or "std").lower()
            layout_sig = f"logic_graphic:{cs_type}:{sub_v}"
        else:
            layout_sig = layout
        layouts_seen.append(layout_sig)
        # Consecutive duplicate layout pre-check (Rule 05)
        if prev_layout == layout_sig:
            report.issues.append(
                ValidationIssue(
                    "ERROR",
                    "R05-CONSECUTIVE-DUP",
                    f"{sloc}.layout",
                    f"Consecutive slides {idx - 1} and {idx} reuse identical layout '{layout_sig}'.",
                    "Switch one of the two slides to a different narrative archetype or `composition`.",
                )
            )
        prev_layout = layout_sig

        # Required fields for layout
        for req_group in LAYOUT_REQUIRED_ANY.get(layout, []):
            if not any(slide.get(k) for k in req_group):
                report.issues.append(
                    ValidationIssue(
                        "ERROR",
                        "SCHEMA-REQUIRED",
                        f"{sloc}:{layout}",
                        f"Layout '{layout}' requires at least one of {list(req_group)}.",
                        f"Provide '{req_group[0]}' on slide {idx}.",
                    )
                )

        # Chart spec enum check
        def check_chart_obj(cobj: Any, cloc: str) -> None:
            if not isinstance(cobj, dict):
                report.issues.append(ValidationIssue("ERROR", "SCHEMA-CHART", cloc, "`chart_spec` must be an object."))
                return
            ctype = cobj.get("type")
            if ctype not in VALID_CHART_TYPES:
                report.issues.append(
                    ValidationIssue(
                        "ERROR",
                        "SCHEMA-CHART-ENUM",
                        f"{cloc}.type",
                        f"Unsupported chart type '{ctype}'.",
                        f"Choose strictly from: {sorted(VALID_CHART_TYPES)}.",
                    )
                )

        if slide.get("chart_spec") is not None:
            check_chart_obj(slide["chart_spec"], f"{sloc}.chart_spec")
        for p_idx, p in enumerate(slide.get("panels") or [], start=1):
            if isinstance(p, dict) and p.get("chart_spec") is not None:
                check_chart_obj(p["chart_spec"], f"{sloc}.panels[{p_idx}].chart_spec")
        for z_idx, zn in enumerate(slide.get("zones") or [], start=1):
            if isinstance(zn, dict) and zn.get("chart_spec") is not None:
                check_chart_obj(zn["chart_spec"], f"{sloc}.zones[{z_idx}].chart_spec")

        # Pure-Python Compositional Editorial Illustration (`illustration_spec`) enum validation
        def check_illus_obj(iobj: Any, iloc: str) -> None:
            for code, err_loc, msg in validate_illustration_spec(iobj, iloc):
                report.issues.append(
                    ValidationIssue("ERROR", code, err_loc, msg, "Use `python3 scripts/illustration_engine.py --list` for the 6 Scenes x 28 Motifs catalog.")
                )

        if slide.get("illustration_spec") is not None:
            check_illus_obj(slide["illustration_spec"], f"{sloc}.illustration_spec")
        for z_idx, zn in enumerate(slide.get("zones") or [], start=1):
            if isinstance(zn, dict) and zn.get("illustration_spec") is not None:
                check_illus_obj(zn["illustration_spec"], f"{sloc}.zones[{z_idx}].illustration_spec")
        for p_idx, p in enumerate(slide.get("panels") or [], start=1):
            if isinstance(p, dict) and p.get("illustration_spec") is not None:
                check_illus_obj(p["illustration_spec"], f"{sloc}.panels[{p_idx}].illustration_spec")
        if isinstance(slide.get("chart_spec"), dict):
            cs_i = slide["chart_spec"]
            for list_k in ("items", "columns", "steps", "milestones", "branches"):
                for l_idx, l_item in enumerate(cs_i.get(list_k) or [], start=1):
                    if isinstance(l_item, dict) and l_item.get("illustration_spec") is not None:
                        check_illus_obj(l_item["illustration_spec"], f"{sloc}.chart_spec.{list_k}[{l_idx}].illustration_spec")
            if isinstance(cs_i.get("hub"), dict) and cs_i["hub"].get("illustration_spec") is not None:
                check_illus_obj(cs_i["hub"]["illustration_spec"], f"{sloc}.chart_spec.hub.illustration_spec")
        for m_idx, ms in enumerate(slide.get("milestones") or [], start=1):
            if isinstance(ms, dict) and ms.get("illustration_spec") is not None:
                check_illus_obj(ms["illustration_spec"], f"{sloc}.milestones[{m_idx}].illustration_spec")

        # --- HARD PER-SLOT DENSITY BUDGETS (Prevents weak-model text cramming & overflow!) ---
        title = str(slide.get("title") or "").strip()
        if title and layout not in ("cover_editorial", "section_monolith"):
            max_title_w = 88.0 if layout not in ("gantt_roadmap", "wbs_hierarchy", "executive_matrix_summary", "strategy_evidence_split", "swimlane_strategy_matrix") else 78.0
            if _weighted_char_len(title) > max_title_w:
                report.issues.append(
                    ValidationIssue(
                        "ERROR",
                        "BUDGET-TITLE-LEN",
                        f"{sloc}.title",
                        f"Slide title is too long ({_weighted_char_len(title):.0f} weighted chars > {max_title_w:.0f}); will overflow R1-R2 grid band.",
                        "Tighten title to one crisp Every-Word-Capitalized phrase (<= 11 EN words or <= 24 ZH chars).",
                    )
                )

        # Bullet count budgets per zone
        def check_bullet_budget(blist: Any, bloc: str, max_items: int) -> None:
            if isinstance(blist, list) and len(blist) > max_items:
                report.issues.append(
                    ValidationIssue(
                        "ERROR",
                        "BUDGET-BULLET-COUNT",
                        bloc,
                        f"{len(blist)} bullets exceed hard slot cap ({max_items}) for layout '{layout}'.",
                        f"Keep <= {max_items} concise bullets in this zone or split content across slides.",
                    )
                )

        if layout in ("empirical_figure_dominant", "thesis_asymmetric_split", "kpi_metric_lead"):
            check_bullet_budget(slide.get("bullets"), f"{sloc}.bullets", 4)
        elif layout == "two_column_contrast":
            check_bullet_budget(slide.get("left_bullets"), f"{sloc}.left_bullets", 4)
            check_bullet_budget(slide.get("right_bullets"), f"{sloc}.right_bullets", 4)
        elif layout == "conclusion_synthesis":
            check_bullet_budget(slide.get("takeaways") or slide.get("bullets"), f"{sloc}.takeaways", 4)
        elif layout in ("gantt_roadmap", "cpm_network", "raci_matrix", "booktabs_table_spread"):
            check_bullet_budget(slide.get("takeaways"), f"{sloc}.takeaways", 2)
        elif layout == "kpi_architecture_split":
            check_bullet_budget(slide.get("left_bullets") or slide.get("bullets"), f"{sloc}.left_bullets", 3)
            layers = slide.get("layers") or []
            if len(layers) > 3:
                report.issues.append(
                    ValidationIssue("ERROR", "BUDGET-LAYER-COUNT", f"{sloc}.layers", f"{len(layers)} layers exceed 3-layer 2D grid cap (R3-4, R5-6, R7-8).", "Consolidate into <= 3 architecture layers.")
                )
            for l_idx, ly in enumerate(layers, start=1):
                if isinstance(ly, dict) and len(ly.get("blocks") or []) > 3:
                    report.issues.append(
                        ValidationIssue("ERROR", "BUDGET-BLOCK-COUNT", f"{sloc}.layers[{l_idx}].blocks", "At most 3 horizontal blocks fit on C7-8 | C9-10 | C11-12.", "Consolidate to <= 3 blocks per layer.")
                    )
        elif layout == "executive_matrix_summary":
            for c_idx, col in enumerate(slide.get("top_columns") or [], start=1):
                if isinstance(col, dict):
                    check_bullet_budget(col.get("bullets"), f"{sloc}.top_columns[{c_idx}].bullets", 2)
            if len(slide.get("top_columns") or []) > 3:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-COL-COUNT", f"{sloc}.top_columns", "Max 3 top columns (C1-4, C5-8, C9-12)."))
            if len(slide.get("pillars") or []) > 3:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-PILLAR-COUNT", f"{sloc}.pillars", "Max 3 strategic pillars (C1-4, C5-8, C9-12)."))
        elif layout == "strategy_evidence_split":
            for tk, cap in (("left_top_table", 4), ("left_bottom_table", 3), ("right_top_table", 4)):
                tbl = slide.get(tk)
                if isinstance(tbl, dict) and len(tbl.get("rows") or []) > cap:
                    report.issues.append(
                        ValidationIssue("ERROR", "BUDGET-TABLE-ROWS", f"{sloc}.{tk}.rows", f"Compact sub-table has {len(tbl['rows'])} rows (> {cap} max).", f"Trim `{tk}` to <= {cap} data rows.")
                    )
            check_bullet_budget(slide.get("right_bottom_bullets"), f"{sloc}.right_bottom_bullets", 3)
            check_bullet_budget(slide.get("left_bottom_bullets"), f"{sloc}.left_bottom_bullets", 2 if slide.get("left_bottom_table") else 3)
        elif layout == "swimlane_strategy_matrix":
            lanes = slide.get("swimlanes") or []
            if len(lanes) > 3:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-SWIMLANE-COUNT", f"{sloc}.swimlanes", "Max 3 horizontal swimlanes (R3-4, R5-6, R7-8)."))
            for l_idx, ln in enumerate(lanes, start=1):
                if isinstance(ln, dict):
                    check_bullet_budget(ln.get("bullets"), f"{sloc}.swimlanes[{l_idx}].bullets", 2)
            check_bullet_budget(slide.get("right_bullets"), f"{sloc}.right_bullets", 2 if slide.get("right_bottom_bullets") else 4)
            check_bullet_budget(slide.get("right_bottom_bullets"), f"{sloc}.right_bottom_bullets", 3)
        elif layout == "gantt_roadmap":
            if len(slide.get("tasks") or []) > 7:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-TASK-COUNT", f"{sloc}.tasks", "Max 7 Gantt rows for crisp legibility.", "Group minor sub-tasks into <= 6-7 work packages."))
        elif layout == "horizontal_ledger":
            if len(slide.get("rows") or []) > 4:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-ROW-COUNT", f"{sloc}.rows", "Max 4 horizontal ledger rows.", "Consolidate into 3-4 rows."))
        elif layout == "booktabs_table_spread":
            tbl = slide.get("table")
            if isinstance(tbl, dict) and len(tbl.get("rows") or []) > 8:
                report.issues.append(ValidationIssue("ERROR", "BUDGET-TABLE-ROWS", f"{sloc}.table.rows", f"Table has {len(tbl['rows'])} rows (> 8 max on slide).", "Show key rows only (<= 8 rows incl. SE rows)."))

    # Deck-wide layout diversity pre-check (Rule 05)
    distinct = len(set(layouts_seen))
    if len(layouts_seen) >= 9 and distinct < 6:
        report.issues.append(
            ValidationIssue("ERROR", "R05-LOW-DIVERSITY", "deck.slides", f"{len(layouts_seen)}-slide deck uses only {distinct} distinct layouts (min 6).", "Diversify archetypes according to slide narrative roles.")
        )
    elif len(layouts_seen) >= 6 and distinct < 4:
        report.issues.append(
            ValidationIssue("ERROR", "R05-LOW-DIVERSITY", "deck.slides", f"{len(layouts_seen)}-slide deck uses only {distinct} distinct layouts (min 4).", "Diversify archetypes according to slide narrative roles.")
        )

    return report


def format_validation_report(report: SpecValidationReport) -> str:
    status = "PASS" if report.passed else "FAIL"
    lines = [
        f"[{status}] Strict Schema & Density Budget Validator | errors={report.error_count} | warnings={report.warn_count} | auto_fixes={len(report.fixes_applied)}"
    ]
    for fx in report.fixes_applied:
        lines.append(f"  [AUTO-FIX] {fx}")
    for iss in report.issues:
        lines.append(f"  [{iss.severity}] {iss.code} @ {iss.location}: {iss.message}")
        if iss.fix:
            lines.append(f"      FIX: {iss.fix}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate deck.json strict schema, enums, and density budgets.")
    parser.add_argument("deck_json", type=Path, help="Path to deck.json")
    parser.add_argument("--auto-fix", action="store_true", help="Apply safe syntactic normalizations in-place")
    parser.add_argument("--allow-custom-palette", action="store_true")
    parser.add_argument("--allow-custom-fonts", action="store_true")
    args = parser.parse_args()

    raw = json.loads(args.deck_json.read_text(encoding="utf-8"))
    fixes: List[str] = []
    if args.auto_fix:
        raw, fixes = normalize_deck_spec(raw)
        if fixes:
            args.deck_json.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    rep = validate_deck_spec(
        raw,
        allow_custom_palette=args.allow_custom_palette,
        allow_custom_fonts=args.allow_custom_fonts,
    )
    rep.fixes_applied = fixes
    print(format_validation_report(rep))
    return 0 if rep.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

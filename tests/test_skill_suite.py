#!/usr/bin/env python3
"""
Automated Test Suite for academic-editorial-ppt (tests/test_skill_suite.py)

Verifies:
1. Swiss 12x8 Editorial Grid math, baseline snapping, overlap detection, negative space
2. Academic Humanizer, Binary Text-Form, Leading-Zero, Semicolon, & ABS 4* Caption Linter (Rule 06)
3. All 16 palettes (6 Academic + 6 Nature Cards + 4 Fashion Tonal Cards) WCAG AA/AAA legibility
4. All 5 showcase decks (Academic 9p, PM/think-cell 10p, Chinese Crimson 12p, Lotus ABS4 4p, Normandy Fashion 4p)
5. Adversarial Anti-Slop tests proving audit_pptx_design.py rejects rounded cards, accent stripes,
   drop shadows, gradients, extra colors/fonts, and consecutive duplicate layouts
6. Pillow visual proof, contact-sheet, & 10-card swatch catalog rendering
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_pptx_design  # noqa: E402
import audit_slide_text   # noqa: E402
import backdrop_factory   # noqa: E402
import build_academic_deck  # noqa: E402
import chart_factory      # noqa: E402
import design_tokens      # noqa: E402
import grid_engine        # noqa: E402
import ingest_pptx_for_redesign  # noqa: E402
import render_grid_blueprints  # noqa: E402
import render_preview     # noqa: E402
import validate_deck_spec # noqa: E402


class TestEditorialGrid(unittest.TestCase):
    def setUp(self) -> None:
        self.grid = grid_engine.EditorialGrid()

    def test_12_column_span_covers_printable_width(self) -> None:
        full = self.grid.cell(1, 12, 1, 8)
        self.assertAlmostEqual(full.left, self.grid.spec.margin_x, places=4)
        self.assertAlmostEqual(full.right, self.grid.spec.slide_width - self.grid.spec.margin_x, places=4)
        self.assertAlmostEqual(full.width, 12.0, places=4)
        self.assertAlmostEqual(full.height, 6.0, places=4)

    def test_asymmetric_splits_non_overlapping_and_grid_aligned(self) -> None:
        left = self.grid.cell(1, 4, 1, 8, label="left")
        right = self.grid.cell(6, 7, 1, 8, label="right")
        self.assertEqual(self.grid.find_overlaps([left, right]), [])
        self.assertTrue(self.grid.is_grid_aligned(left)[0])
        self.assertTrue(self.grid.is_grid_aligned(right)[0])
        x_ok, y_ok, _, _ = self.grid.is_2d_grid_aligned(left)
        self.assertTrue(x_ok and y_ok)
        off_y = grid_engine.Rect(left.left, left.top + 0.34, left.width, left.height)
        x_ok2, y_ok2, _, _ = self.grid.is_2d_grid_aligned(off_y)
        self.assertTrue(x_ok2)
        self.assertFalse(y_ok2)
        self.assertGreater(self.grid.negative_space_ratio([left, right]), 0.30)

    def test_overlap_detection_catches_collision(self) -> None:
        a = self.grid.cell(1, 6, 1, 4, label="A")
        b = self.grid.cell(5, 4, 2, 4, label="B")
        collisions = self.grid.find_overlaps([a, b])
        self.assertEqual(len(collisions), 1)
        self.assertEqual(collisions[0][:2], ("A", "B"))

    def test_grid_blueprint_registry_covers_all_23_layouts_and_23_charts(self) -> None:
        reg_path = SKILL_ROOT / "templates/grid_blueprint_registry.json"
        md_path = SKILL_ROOT / "references/grid_layout_and_chart_blueprints.md"
        self.assertTrue(reg_path.exists())
        self.assertTrue(md_path.exists())
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        md_txt = md_path.read_text(encoding="utf-8")

        # Exact 1-to-1 parity with VALID_LAYOUTS (23) and VALID_CHART_TYPES (23)
        self.assertEqual(set(reg["layouts"].keys()), validate_deck_spec.VALID_LAYOUTS)
        self.assertEqual(set(reg["charts"].keys()), validate_deck_spec.VALID_CHART_TYPES)

        # Verify grid coordinates in JSON match EditorialGrid() solver within 0.001 in
        for c in range(1, 13):
            cl, cr = reg["canvas_and_grid"]["col_rails_in"][f"C{c}"]
            self.assertAlmostEqual(cl, self.grid.col_left(c), places=3)
            self.assertAlmostEqual(cr, self.grid.col_right(c), places=3)
        for r in range(1, 9):
            rr = reg["canvas_and_grid"]["row_rails_in"][f"R{r}"]
            self.assertAlmostEqual(rr["top"], self.grid.row_top(r), places=3)
            self.assertAlmostEqual(rr["mid"], self.grid.row_mid(r), places=3)
            self.assertAlmostEqual(rr["bottom"], self.grid.row_bottom(r), places=3)

        # Verify every layout and chart ID is documented in the Markdown blueprint bible
        for lid in validate_deck_spec.VALID_LAYOUTS:
            self.assertIn(f"`{lid}`", md_txt)
        for cid in validate_deck_spec.VALID_CHART_TYPES:
            self.assertIn(f"`{cid}`", md_txt)

    def test_visual_16x9_grid_blueprints_render_and_cover_all_23_layouts(self) -> None:
        specs = render_grid_blueprints._build_all_23_specs(self.grid)
        self.assertEqual({s["id"] for s in specs}, validate_deck_spec.VALID_LAYOUTS)
        expected_files = [
            "blueprint_hero_figure_split.png",
            "blueprint_hero_table_metrics.png",
            "blueprint_sheet_01_academic_core.png",
            "blueprint_sheet_02_academic_analytical.png",
            "blueprint_sheet_03_pm_vectors.png",
            "blueprint_sheet_04_multipanel_consulting.png",
        ]
        bp_dir = SKILL_ROOT / "assets/grid_blueprints"
        for fn in expected_files:
            p = bp_dir / fn
            self.assertTrue(p.exists(), f"Missing visual blueprint asset: {p}")
            self.assertGreater(p.stat().st_size, 20_000)
        with tempfile.TemporaryDirectory() as td:
            rendered = render_grid_blueprints.render_all_blueprints(Path(td))
            self.assertEqual(sorted(p.name for p in rendered), sorted(expected_files))


class TestHumanizerAndTextFormat(unittest.TestCase):
    def test_strict_every_word_capitalization_catches_lowercase_prepositions(self) -> None:
        findings = audit_slide_text.audit_phrase("Effect of Carbon Pricing on Innovation", "slide[1].title")
        self.assertIn("R06-PHRASE-CASE", {f.code for f in findings})
        fixed = audit_slide_text.auto_capitalize_phrase("Effect of Carbon Pricing on Innovation")
        self.assertEqual(fixed, "Effect Of Carbon Pricing On Innovation")
        self.assertEqual(audit_slide_text.audit_phrase(fixed, "slide[1].title"), [])

    def test_phrase_rejects_trailing_period_and_declarative_sentence(self) -> None:
        findings = audit_slide_text.audit_phrase("We Show That Carbon Pricing Raises Patents.", "slide[2].title")
        codes = {f.code for f in findings}
        self.assertIn("R06-PHRASE-PERIOD", codes)
        self.assertIn("R06-PHRASE-IS-SENTENCE", codes)

    def test_humanizer_catches_en_and_zh_ai_tells_and_emdash(self) -> None:
        bad_en = [
            {
                "lead_in": "Core Finding",
                "text": "In recent years, our novel framework delves into this pivotal problem — paving the way to significantly outperform baselines.",
            }
        ]
        codes = {f.code for f in audit_slide_text.audit_beamer_bullets(bad_en, "slide[3].bullets", mode="paper_seminar")}
        for expected in ("R06-DASH", "R06-L1-TELL", "R06-L2.2", "R06-L2.5", "R06-L4-UNBACKED-SIG"):
            self.assertIn(expected, codes)

        # ST-06 Clean Punctuation: ban arrows, prose slashes, dashes, semicolons, and mid-sentence colons
        bad_symbols = [
            {"lead_in": "Critical Chain", "text": "Sequence A1 -> A2 -> A4 fails Go/No-Go audit: output drops — see note."}
        ]
        sym_codes = {f.code for f in audit_slide_text.audit_beamer_bullets(bad_symbols, "slide[5].takeaways")}
        for expected in ("R06-ARROW", "R06-SLASH", "R06-PROSE-COLON", "R06-DASH"):
            self.assertIn(expected, sym_codes)
        self.assertIn("R06-SLASH", {f.code for f in audit_slide_text.audit_phrase("01 / Research Puzzle", "slide[1].kicker")})
        self.assertEqual(audit_slide_text.audit_phrase("Marginal Effect dY/dX Across Liquidity", "slide[1].ylabel"), [])
        self.assertEqual(audit_slide_text.audit_phrase("边际碳价合规强度（元/吨）", "slide[2].ylabel"), [])

        # Academic neutrality: ban consulting/tech metaphors while allowing plain section-signpost titles and literal financial leverage
        self.assertIn("R06-METAPHOR", {f.code for f in audit_slide_text.audit_phrase("Four-Pillar Identification Engine And Core Lever", "slide[1].title")})
        self.assertIn("R06-METAPHOR", {f.code for f in audit_slide_text.audit_phrase("数据基座与低碳材料赛道正向跃迁", "slide[2].title")})
        self.assertEqual(audit_slide_text.audit_phrase("Introduction: Municipal Carbon Pricing And Corporate Clean Patenting", "slide[1].title"), [])
        self.assertEqual(audit_slide_text.audit_phrase("引言：城市碳定价与企业财务杠杆效应", "slide[2].title"), [])

        bad_zh = [{"text": "近年来，随着人工智能的快速发展，本研究深刻揭示并赋能企业创新闭环，显著提升产出。"}]
        zh_codes = {f.code for f in audit_slide_text.audit_beamer_bullets(bad_zh, "slide[4].bullets", mode="paper_seminar")}
        self.assertIn("R06-L1-ZH-TELL", zh_codes)
        self.assertIn("R06-L4-UNBACKED-SIG", zh_codes)

    def test_grant_mode_preserves_calibrated_transformative_vision(self) -> None:
        grant_bullet = [
            {
                "lead_in": "Long-Term Goal",
                "text": "This framework establishes a transformative clinical calibration benchmark grounded in our preliminary ICU dataset (N = 12,400).",
            }
        ]
        paper_findings = audit_slide_text.audit_beamer_bullets(grant_bullet, "s1", mode="paper_seminar")
        grant_findings = audit_slide_text.audit_beamer_bullets(grant_bullet, "s1", mode="grant_proposal")
        self.assertTrue(any(f.code == "R06-L2.2" for f in paper_findings))
        self.assertFalse(any(f.code == "R06-L2.2" for f in grant_findings))

    def test_leading_zero_semicolon_and_generic_caption_rules(self) -> None:
        bad_lz = [{"lead_in": "Baseline Result", "text": "Estimated effect reaches .04 with SE (.012) and p < .01."}]
        self.assertTrue(any(f.code == "R06-LEADING-ZERO" for f in audit_slide_text.audit_beamer_bullets(bad_lz, "s1")))
        good_lz = [{"lead_in": "Baseline Result", "text": "Estimated effect reaches 0.04 with SE (0.012) and p < 0.01."}]
        self.assertEqual(audit_slide_text.audit_beamer_bullets(good_lz, "s1"), [])

        bad_semi = [{"lead_in": "Model Note", "text": "N = 4,860 firms; standard errors clustered by city."}]
        self.assertTrue(any(f.code == "R06-SEMICOLON" for f in audit_slide_text.audit_beamer_bullets(bad_semi, "s1")))
        good_apa = [{"lead_in": "Prior Evidence", "text": "Dynamic weighting creates bias under staggered adoption (Goodman-Bacon, 2021; Sun & Abraham, 2021)."}]
        self.assertEqual(audit_slide_text.audit_beamer_bullets(good_apa, "s1"), [])

        gen_deck = {
            "mode": "paper_seminar",
            "slides": [
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Dynamic Effects Of Carbon Pricing",
                    "chart_spec": {"type": "event_study", "title": "Event Study Plot"},
                }
            ],
        }
        gen_rep = audit_slide_text.audit_deck_spec(gen_deck)
        self.assertTrue(any(f.code == "R06-GENERIC-CAPTION" for f in gen_rep.findings))

        kpi_dump_deck = {
            "mode": "paper_seminar",
            "slides": [
                {
                    "layout": "kpi_architecture_split",
                    "title": "Empirical Architecture Overview",
                    "metrics": [
                        {"value": "48,600", "label": "Panel Observations"},
                        {"value": "+14.6%", "label": "Clean Patent Gain"},
                        {"value": "0.72", "label": "Pre-Trend Test"},
                        {"value": "0.04", "label": "Spillover Bound"},
                    ],
                }
            ],
        }
        kpi_rep = audit_slide_text.audit_deck_spec(kpi_dump_deck)
        self.assertTrue(any(f.code == "R02-AI-KPI-STACK" for f in kpi_rep.findings))


class TestPalettesAndEndToEndDecks(unittest.TestCase):
    def test_all_17_palettes_pass_wcag_legibility(self) -> None:
        self.assertGreaterEqual(len(design_tokens.PALETTES), 17)
        for name, pal in design_tokens.PALETTES.items():
            ratios = pal.check_wcag_legibility()
            self.assertGreaterEqual(ratios["primary_on_paper"], 5.5, f"{name} primary contrast too low: {ratios}")
            self.assertGreaterEqual(ratios["ink_on_paper"], 10.0, f"{name} ink contrast too low: {ratios}")
            self.assertGreaterEqual(ratios["accent_on_paper"], 4.5, f"{name} accent contrast too low: {ratios}")
            if "dark_ink_on_dark" in ratios:
                self.assertGreaterEqual(ratios["dark_ink_on_dark"], 7.5, f"{name} dark cover contrast too low: {ratios}")

    def test_sample_academic_deck_builds_audits_and_renders(self) -> None:
        spec_path = SKILL_ROOT / "examples/sample_academic_deck.json"
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "sample.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=spec_path.parent).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.metrics["slides"], 9)
            # Verify ALL ppt/theme/theme*.xml parts (incl. notes-master theme2.xml) contain ZERO shadow definitions!
            import zipfile
            with zipfile.ZipFile(out_pptx, "r") as zf:
                theme_files = [n for n in zf.namelist() if "theme" in n.lower() and n.endswith(".xml")]
                self.assertGreaterEqual(len(theme_files), 1)
                for name in theme_files:
                    xml_txt = zf.read(name).decode("utf-8", errors="ignore")
                    for bad_shdw in ("outerShdw", "innerShdw", "prstShdw"):
                        self.assertNotIn(bad_shdw, xml_txt, f"Residual theme shadow {bad_shdw} in {name}")
            slides_png, sheet_png = render_preview.render_with_pillow(out_pptx, td_path / "prev", width_px=800, grid_overlay=True)
            self.assertEqual(len(slides_png), 9)
            self.assertTrue(sheet_png.exists())

    def test_pm_and_thinkcell_showcase_deck_and_native_bullets(self) -> None:
        spec_path = SKILL_ROOT / "examples/sample_pm_and_thinkcell_deck.json"
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "pm_thinkcell.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=spec_path.parent).build(out_pptx)
            prs = Presentation(str(out_pptx))
            has_native_bu = False
            for sl in prs.slides:
                for sh in sl.shapes:
                    if sh.has_text_frame:
                        for p in sh.text_frame.paragraphs:
                            ppr = p._p.find(qn("a:pPr"))
                            if ppr is not None and ppr.find(qn("a:buChar")) is not None:
                                has_native_bu = True
                                self.assertEqual(int(ppr.get("marL")), -int(ppr.get("indent")))
            self.assertTrue(has_native_bu)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))

            vs = design_tokens.get_visual_system("oxford_editorial", "editorial_serif_sans")
            chart_factory.render_chart_from_spec(
                {
                    "type": "butterfly_tornado",
                    "title": "Sensitivity Bounds Around Baseline Estimate",
                    "labels": ["Donut Window", "Alt Controls", "No Multi-Plant"],
                    "low_values": [-0.04, -0.02, -0.03],
                    "high_values": [0.16, 0.14, 0.15],
                },
                vs, 7.6, 4.4, td_path / "tornado.png",
            )
            chart_factory.render_chart_from_spec(
                {
                    "type": "risk_matrix",
                    "title": "Program Risk Exposure Matrix",
                    "risks": [
                        {"id": "R1", "label": "Linkage Delay", "probability": 0.65, "impact": 0.80},
                        {"id": "R2", "label": "RA Turnover", "probability": 0.30, "impact": 0.45},
                    ],
                },
                vs, 7.6, 4.4, td_path / "risk.png",
            )
            chart_factory.render_chart_from_spec(
                {
                    "type": "harvey_ball_matrix",
                    "criterion_header": "Criterion",
                    "columns": [
                        {"code": "0", "label": "Status Quo", "muted": True},
                        {"code": "A", "label": "Mandate"},
                        {"code": "B", "label": "Utility Model"},
                    ],
                    "groups": [
                        {"label": "Key Criteria", "focal": True, "rows": [
                            {"criterion": "Public Interest", "values": [0.5, 1.0, 1.0]},
                            {"criterion": "Future Proof", "values": [0.0, 0.75, 1.0]},
                        ]},
                        {"label": "Supporting", "focal": False, "rows": [
                            {"criterion": "Transition Cost", "values": ["n.a.", 0.75, 0.5]},
                        ]},
                    ],
                },
                vs, 12.0, 4.46, td_path / "harvey.png",
            )
            chart_factory.render_chart_from_spec(
                {
                    "type": "causal_loop_diagram",
                    "grid_cols": 2,
                    "grid_rows": 2,
                    "nodes": [
                        {"id": "a", "label": "Peak Demand", "col": 0, "row": 0},
                        {"id": "b", "label": "Occupancy", "col": 1, "row": 0},
                        {"id": "c", "label": "Route Shift", "col": 0, "row": 1},
                        {"id": "d", "label": "Wait Time", "col": 1, "row": 1},
                    ],
                    "edges": [
                        {"from": "a", "to": "b", "from_side": "right", "to_side": "left", "sign": "+"},
                        {"from": "b", "to": "d", "from_side": "bottom", "to_side": "top", "sign": "+"},
                        {"from": "d", "to": "c", "from_side": "left", "to_side": "right", "sign": "+"},
                        {"from": "c", "to": "a", "from_side": "top", "to_side": "bottom", "sign": "-"},
                    ],
                    "loops": [{"id": "B1", "between_cols": [0, 1], "between_rows": [0, 1], "kind": "balancing"}],
                },
                vs, 7.9, 4.46, td_path / "cld_grid.png",
            )
            self.assertTrue((td_path / "tornado.png").exists())
            self.assertTrue((td_path / "risk.png").exists())
            self.assertTrue((td_path / "harvey.png").exists())
            self.assertTrue((td_path / "cld_grid.png").exists())

    def test_chinese_12_slide_crimson_deck_builds_audits_and_renders(self) -> None:
        spec_path = SKILL_ROOT / "examples/sample_chinese_academic_deck.json"
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "zh_showcase.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=spec_path.parent).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.metrics["slides"], 12)
            slides_png, sheet_png = render_preview.render_with_pillow(out_pptx, td_path / "zh_prev", width_px=960)
            self.assertEqual(len(slides_png), 12)
            self.assertTrue(sheet_png.exists())

    def test_lotus_abs4_and_normandy_fashion_tonal_decks_and_swatch_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            cat_png = backdrop_factory.render_color_card_catalog(td_path / "catalog.png")
            self.assertTrue(cat_png.exists())

            for fname in ("sample_color_card_abs4_deck.json", "sample_fashion_tonal_deck.json", "sample_consulting_grid_deck.json"):
                spec_path = SKILL_ROOT / "examples" / fname
                spec = json.loads(spec_path.read_text(encoding="utf-8"))
                out_pptx = td_path / f"{spec_path.stem}.pptx"
                build_academic_deck.EditorialDeckBuilder(spec, base_dir=spec_path.parent).build(out_pptx)
                audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
                self.assertTrue(audit.passed, f"{fname}: {audit_pptx_design.format_audit_report(audit)}")
                self.assertEqual(audit.warn_count, 0, f"{fname}: {audit_pptx_design.format_audit_report(audit)}")

    def test_remaining_archetypes_kpi_matrix_timeline(self) -> None:
        spec = {
            "mode": "paper_seminar",
            "palette": "botanical_archive",
            "font_pairing": "cjk_editorial",
            "short_title": "Additional Editorial Archetypes",
            "slides": [
                {
                    "layout": "kpi_metric_lead",
                    "kicker": "01  Effect Magnitude",
                    "title": "Headline Treatment Effects Across Subsamples",
                    "metrics": [
                        {"value": "+14.6%", "label": "Clean Patent Gain", "note": "Four-Year Pooled Estimate"},
                        {"value": "p = 0.72", "label": "Pre-Trend Joint Test", "note": "Four Lead Quarters"},
                    ],
                    "right_title": "Empirical Interpretation",
                    "bullets": [{"lead_in": "Magnitude Calibration", "text": "Effect sizes equal 0.34 standard deviations of annual municipal patent filings (Table 2)."}],
                },
                {
                    "layout": "matrix_framework",
                    "kicker": "02  Conceptual Typology",
                    "title": "Heterogeneity By Liquidity And Emissions Exposure",
                    "x_axis_label": "Financial Liquidity",
                    "y_axis_label": "Exposure",
                    "quadrants": [
                        {"title": "Low Liquidity High Exposure", "text": "Firms defer capital upgrades and rely on compliance permits (p = 0.58)."},
                        {"title": "High Liquidity High Exposure", "focal": True, "text": "Manufacturers reallocate internal R&D teams into clean patents (+22.8%, p < 0.01)."},
                        {"title": "Low Liquidity Low Exposure", "text": "Unregulated peers show zero change in R&D intensity (p = 0.81)."},
                        {"title": "High Liquidity Low Exposure", "text": "Placebo firms expand brown and clean filings proportionally (+1.2%, p = 0.49)."},
                    ],
                },
                {
                    "layout": "timeline_process",
                    "kicker": "03  Staggered Design",
                    "title": "Four-Stage Identification And Donut Protocol",
                    "milestones": [
                        {"period": "2013-2015", "title": "Pre-Policy Baseline", "text": "Match treated and never-treated firms on pre-2015 patent stock and assets."},
                        {"period": "t = -1", "title": "Donut Exclusion Window", "focal": True, "text": "Drop legislative announcement year to remove anticipation bias."},
                        {"period": "2016-2020", "title": "Staggered Cohort Entry", "text": "Estimate cohort-specific group-time ATT across four municipal waves."},
                        {"period": "2021-2023", "title": "Dynamic Horizon Check", "text": "Track four-year citation quality and survival persistence across cohorts."},
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            out_pptx = Path(td) / "extra.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=Path(td)).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))

    def test_adversarial_ai_slop_deck_is_rejected_by_auditor(self) -> None:
        prs = Presentation()
        prs.slide_width = Inches(13.3333)
        prs.slide_height = Inches(7.5)
        blank = prs.slide_layouts[6]

        for _ in range(2):
            slide = prs.slides.add_slide(blank)
            slide.notes_slide.notes_text_frame.text = "[AEPPT-META layout=thesis_asymmetric_split palette=oxford_editorial]"
            card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5), Inches(3.6), Inches(3.2))
            card.fill.solid()
            card.fill.fore_color.rgb = RGBColor(0xEE, 0xF2, 0xFF)
            card.text_frame.text = "Card With Rounded Container"
            card.text_frame.paragraphs[0].runs[0].font.name = "Georgia"
            sp_pr = card._element.find(qn("p:spPr"))
            eff = etree.SubElement(sp_pr, qn("a:effectLst"))
            etree.SubElement(eff, qn("a:outerShdw"))

            stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.75), Inches(1.5), Inches(0.08), Inches(3.2))
            stripe.fill.solid()
            stripe.fill.fore_color.rgb = RGBColor(0xFF, 0x00, 0xAA)

            pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.0), Inches(1.5), Inches(1.8), Inches(0.38))
            pill.fill.gradient()
            pill.text_frame.text = "AI TAG"
            pill.text_frame.paragraphs[0].runs[0].font.name = "Courier New"

            tb = slide.shapes.add_textbox(Inches(5.0), Inches(2.2), Inches(6.0), Inches(1.0))
            r = tb.text_frame.paragraphs[0].add_run()
            r.text = "In recent years this pivotal method delves into intricate synergies."
            r.font.name = "Verdana"
            r.font.size = Pt(14)

            # Inject banned top header chrome text + top header rule (y=0.58)
            hdr = slide.shapes.add_textbox(Inches(0.67), Inches(0.24), Inches(6.0), Inches(0.32))
            hr = hdr.text_frame.paragraphs[0].add_run()
            hr.text = "01 BANNED HEADER BANNER"
            hr.font.name = "Helvetica Neue"
            hr.font.size = Pt(10)

            # Inject 3 stacked oversized KPI dashboard callouts + 8 excessive wireframe hairlines (incl. title underline at y=1.0, 1.4)
            for k_idx, val in enumerate(("48,600", "+14.6%", "0.72")):
                ktb = slide.shapes.add_textbox(Inches(0.8), Inches(4.8 + k_idx * 0.5), Inches(2.0), Inches(0.4))
                kr = ktb.text_frame.paragraphs[0].add_run()
                kr.text = val
                kr.font.name = "Georgia"
                kr.font.size = Pt(32)
            for l_idx in range(8):
                from pptx.enum.shapes import MSO_CONNECTOR
                slide.shapes.add_connector(
                    MSO_CONNECTOR.STRAIGHT, Inches(0.7), Inches(1.0 + l_idx * 0.4), Inches(4.0), Inches(1.0 + l_idx * 0.4)
                )

        with tempfile.TemporaryDirectory() as td:
            bad_pptx = Path(td) / "bad_slop.pptx"
            prs.save(str(bad_pptx))
            audit = audit_pptx_design.audit_pptx(bad_pptx)
            codes = {i.code for i in audit.issues}
            self.assertFalse(audit.passed)
            for req in (
                "R01-ROUNDED",
                "R01-SHADOW",
                "R01-THEME-SHADOW",
                "R01-HEADER-CHROME",
                "R01-ACCENT-CARD",
                "R02-GRADIENT",
                "R02-TITLE-UNDERLINE",
                "R02-AI-KPI-STACK",
                "R02-LINE-CLUTTER",
                "R04-COLOR-DRIFT",
                "R04-FONT-LIMIT",
                "R05-CONSECUTIVE-DUP",
            ):
                self.assertIn(req, codes)

    def test_workbuddy_low_token_hard_constraints_and_quarantine(self) -> None:
        import subprocess

        # 1. Schema validator rejects hallucinated AI keys, invalid enums, custom_palette, content subtitles, and budget overflows
        bad_spec = {
            "palette": "rainbow_neon",
            "custom_palette": {"primary": "#FF00FF"},
            "slides": [
                {
                    "layout": "thesis_asymmetric_split",
                    "title": "A Very Long Wordy Title That Deliberately Exceeds Every Single Allowed Character Budget On The First Row Grid Band",
                    "subtitle": "Disallowed Content Subtitle",
                    "cards": [{"title": "Slop"}],
                    "bg_color": "#123456",
                    "bullets": [
                        {"text": "First bullet."},
                        {"text": "Second bullet."},
                        {"text": "Third bullet."},
                        {"text": "Fourth bullet."},
                        {"text": "Fifth bullet exceeds slot cap."},
                    ],
                },
                {
                    "layout": "thesis_asymmetric_split",
                    "title": "Duplicate Consecutive Layout",
                    "bullets": [{"text": "Repeats prior slide layout."}],
                },
            ],
        }
        v_rep = validate_deck_spec.validate_deck_spec(bad_spec)
        v_codes = {i.code for i in v_rep.issues}
        for req in ("SCHEMA-UNKNOWN-KEY", "SCHEMA-ENUM", "R04-CUSTOM-PALETTE-LOCKED", "R05-CONTENT-SUBTITLE", "BUDGET-TITLE-LEN", "BUDGET-BULLET-COUNT", "R05-CONSECUTIVE-DUP"):
            self.assertIn(req, v_codes)

        # 2. Safe auto-normalizer repairs capitalization, leading zeros, kicker slashes, and metadata pipes
        noisy_spec = {
            "mode": "paper_seminar",
            "palette": "oxford_editorial",
            "font_pairing": "editorial_serif_sans",
            "running_footer": "Author (2026) | Seminar",
            "slides": [
                {
                    "layout": "thesis_asymmetric_split",
                    "kicker": "01 / research puzzle",
                    "title": "effect of carbon pricing on firms.",
                    "bullets": [
                        {"lead_in": "baseline result", "text": "Estimated effect reaches .04 with SE (.012) and p < .01."}
                    ],
                }
            ],
        }
        fixed, fixes = validate_deck_spec.normalize_deck_spec(noisy_spec)
        self.assertGreaterEqual(len(fixes), 4)
        self.assertEqual(fixed["running_footer"], "Author (2026), Seminar")
        self.assertEqual(fixed["slides"][0]["kicker"], "01  Research Puzzle")
        self.assertEqual(fixed["slides"][0]["title"], "Effect Of Carbon Pricing On Firms")
        self.assertIn("0.04", fixed["slides"][0]["bullets"][0]["text"])
        self.assertEqual(audit_slide_text.audit_deck_spec(fixed).error_count, 0)

        # 3. Mathematical R03-TEXT-OVERFLOW catches clipped text even without vision
        prs = Presentation()
        prs.slide_width = Inches(13.3333)
        prs.slide_height = Inches(7.5)
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        sl.notes_slide.notes_text_frame.text = "[AEPPT-META layout=thesis_asymmetric_split palette=oxford_editorial]"
        tiny = sl.shapes.add_textbox(Inches(0.6667), Inches(0.8333), Inches(2.5), Inches(0.62))
        run = tiny.text_frame.paragraphs[0].add_run()
        run.text = " ".join(["Overflow"] * 45)
        run.font.name = "Helvetica Neue"
        run.font.size = Pt(14)
        with tempfile.TemporaryDirectory() as td:
            ov_pptx = Path(td) / "overflow.pptx"
            prs.save(str(ov_pptx))
            ov_audit = audit_pptx_design.audit_pptx(ov_pptx)
            self.assertIn("R03-TEXT-OVERFLOW", {i.code for i in ov_audit.issues})

            # 4. Gatekeeper script quarantines failing deck (output.pptx NOT created) and approves auto-fixed clean deck
            bad_json = Path(td) / "bad.json"
            bad_json.write_text(json.dumps(bad_spec), encoding="utf-8")
            bad_out = Path(td) / "should_not_exist.pptx"
            res_bad = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(bad_json), "-o", str(bad_out)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertFalse(bad_out.exists(), "Gatekeeper failed to quarantine invalid .pptx!")
            self.assertIn("REPAIR CHECKLIST", res_bad.stdout)

            clean_json = Path(td) / "noisy.json"
            clean_json.write_text(json.dumps(noisy_spec), encoding="utf-8")
            good_out = Path(td) / "approved.pptx"
            res_ok = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(clean_json), "-o", str(good_out), "--auto-fix"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            self.assertTrue(good_out.exists())
            self.assertIn("[DELIVERY APPROVED]", res_ok.stdout)
            self.assertIn("[VERIFY DATA & CITATIONS]", res_ok.stdout)

            # 5. --pilot 3 slices full 9-slide deck to 3 approved slides for rapid WorkBuddy style sign-off
            pilot_out = Path(td) / "pilot3.pptx"
            res_pilot = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(SKILL_ROOT / "examples/sample_academic_deck.json"), "-o", str(pilot_out), "--pilot", "3"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_pilot.returncode, 0, res_pilot.stdout + res_pilot.stderr)
            self.assertIn("PILOT=3/9", res_pilot.stdout)
            self.assertEqual(len(Presentation(str(pilot_out)).slides), 3)

    def test_mode_b_redesign_ingestion_detects_alignment_and_storyline_actions(self) -> None:
        prs = Presentation()
        prs.slide_width = Inches(13.3333)
        prs.slide_height = Inches(7.5)
        blank = prs.slide_layouts[6]

        def add_slide(title: str, body: str, left_in: float = 0.67, top_in: float = 0.83, add_card: bool = False):
            s = prs.slides.add_slide(blank)
            tb1 = s.shapes.add_textbox(Inches(left_in), Inches(top_in), Inches(10.0), Inches(0.8))
            r1 = tb1.text_frame.paragraphs[0].add_run()
            r1.text = title
            r1.font.name = "Georgia"
            r1.font.size = Pt(24)
            tb2 = s.shapes.add_textbox(Inches(left_in + 0.35), Inches(2.1), Inches(9.0), Inches(3.8))
            for idx, line in enumerate(body.split("\n")):
                p = tb2.text_frame.paragraphs[0] if idx == 0 else tb2.text_frame.add_paragraph()
                r2 = p.add_run()
                r2.text = line
                r2.font.name = "Helvetica Neue"
                r2.font.size = Pt(14)
            if add_card:
                c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(2.0), Inches(3.0), Inches(2.0))
                c.fill.solid()
                c.fill.fore_color.rgb = RGBColor(0xEE, 0xEE, 0xFF)
            return s

        # 1. Cover
        add_slide("Carbon Pricing And Corporate Patenting", "Author Name\nSample University")
        # 2. Redundant Agenda fluff on short deck -> DELETE
        add_slide("Agenda", "Introduction\nMethod\nResults\nConclusion")
        # 3. Main Results placed BEFORE Identification -> REORDER + rounded card + off-grid X + banned header/footer chrome
        s3 = add_slide(
            "Main Results: Dynamic Treatment Effects On Clean Patenting",
            "Regulated firms increase clean patent applications by 14.6 percent over four post-adoption years across treated cities.\nStandard errors cluster at the municipal level across 142 sample cities.",
            left_in=1.15,
            add_card=True,
        )
        h3 = s3.shapes.add_textbox(Inches(0.67), Inches(0.22), Inches(6.0), Inches(0.30))
        h3.text_frame.paragraphs[0].add_run().text = "SEMINAR RUNNING HEADER"
        f3_org = s3.shapes.add_textbox(Inches(8.5), Inches(6.95), Inches(4.0), Inches(0.30))
        f3_org.text_frame.paragraphs[0].add_run().text = "Sample University Running Footer"
        f3_src = s3.shapes.add_textbox(Inches(0.67), Inches(6.95), Inches(7.0), Inches(0.30))
        f3_src.text_frame.paragraphs[0].add_run().text = "Source: Municipal Patent Registry, 2013 to 2023."
        # 4. Overloaded Identification slide AFTER Results -> SPLIT + REORDER
        overloaded_body = "\n".join(
            [
                f"Point {i}: Municipal staggered difference-in-differences identification relies on conditional parallel trends across never-treated industrial peers matched on pre-policy patent stock and firm size over ten years."
                for i in range(1, 9)
            ]
        )
        add_slide("Identification Strategy: Difference-In-Differences Model", overloaded_body)
        # 5. Near-duplicate of Slide 3 -> MERGE
        add_slide(
            "Main Results: Clean Patenting Treatment Effects",
            "Regulated firms increase clean patent applications by 14.6 percent over four post-adoption years across treated cities.\nStandard errors cluster at the municipal level across 142 sample cities.",
        )
        # 6. Standalone Thank You slide -> DELETE + Missing Intro & Conclusion -> ADD
        add_slide("Thank You", "Questions?")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            messy_pptx = td_path / "messy_draft.pptx"
            prs.save(str(messy_pptx))
            payload, json_p, md_p = ingest_pptx_for_redesign.ingest_and_audit_pptx(
                messy_pptx, td_path / "audit_out", mode="paper_seminar"
            )
            self.assertTrue(json_p.exists())
            self.assertTrue(md_p.exists())
            actions = {a["action"] for a in payload["storyline_actions"]}
            for expected_action in ("DELETE", "SPLIT", "MERGE", "REORDER", "ADD"):
                self.assertIn(expected_action, actions, f"Missing {expected_action} in {payload['storyline_actions']}")
            # Verify alignment, card, chrome stripping, and source preservation
            s3_data = payload["slides"][2]
            s3_codes = s3_data["audit_codes"]
            self.assertIn("R01-ROUNDED", s3_codes)
            self.assertIn("R03-GRID-X-OFF", s3_codes)
            self.assertIn("R01-HEADER-CHROME", s3_codes)
            self.assertEqual(s3_data["extracted_source"], "Source: Municipal Patent Registry, 2013 to 2023.")
            self.assertTrue(any("Top header" in x for x in s3_data["stripped_chrome"]))
            self.assertTrue(any("Running footer" in x for x in s3_data["stripped_chrome"]))
            self.assertNotIn("SEMINAR RUNNING HEADER", s3_data["paragraphs"])
            self.assertNotIn("Sample University Running Footer", s3_data["paragraphs"])


if __name__ == "__main__":
    unittest.main()

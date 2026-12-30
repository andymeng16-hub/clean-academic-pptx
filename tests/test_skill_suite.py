#!/usr/bin/env python3
"""
Automated Test Suite for clean-academic-pptx (tests/test_skill_suite.py)

Verifies:
1. 12x8 Editorial Grid math, baseline snapping, overlap detection, negative space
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
import redraw_illustration_lineart  # noqa: E402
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
        self.assertAlmostEqual(full.height, 6.3, places=4)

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
        md_path = SKILL_ROOT / "references/layout_and_chart_guide.md"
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
            "blueprint_slide_grid_spec.png",
            "blueprint_page_geometry.png",
            "blueprint_chart_geometry.png",
            "blueprint_hero_figure_split.png",
            "blueprint_hero_table_metrics.png",
            "blueprint_sheet_01_academic_core.png",
            "blueprint_sheet_02_academic_analytical.png",
            "blueprint_sheet_03_pm_vectors.png",
            "blueprint_sheet_04_multipanel_consulting.png",
        ]
        # Verify Euclidean 2:1 Golden Ratio & Harmonic Eye geometric construction solver
        gc = self.grid.golden_construction()
        self.assertAlmostEqual(gc["phi_ratio"], 0.618034, places=4)
        self.assertAlmostEqual(gc["G_phi"][0], 8.0831, places=3)
        eyes = self.grid.harmonic_eye_points()
        self.assertAlmostEqual(eyes["NE"][0], 10.0738, places=3)
        self.assertAlmostEqual(eyes["NE"][1], 1.8612, places=3)
        vx, vy = self.grid.villard_divisions(3)
        self.assertEqual(len(vx), 2)
        self.assertEqual(len(vy), 2)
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
    def test_all_builtin_font_pairings_are_free_open_source_ofl(self) -> None:
        banned_proprietary = {
            "Georgia",
            "Helvetica Neue",
            "Helvetica",
            "Baskerville",
            "Avenir Next",
            "Arial",
            "Calibri",
            "Songti SC",
            "Hiragino Sans GB",
            "PingFang SC",
            "Microsoft YaHei",
            "SimSun",
        }
        for name, fp in design_tokens.FONT_PAIRINGS.items():
            self.assertIn("OFL", fp.license)
            self.assertNotIn(fp.display, banned_proprietary, f"{name} uses proprietary display font {fp.display}")
            self.assertNotIn(fp.body, banned_proprietary, f"{name} uses proprietary body font {fp.body}")

    def test_all_19_palettes_pass_wcag_legibility(self) -> None:
        self.assertGreaterEqual(len(design_tokens.PALETTES), 19)
        self.assertIn("grant_cobalt_crimson", design_tokens.PALETTES)
        self.assertIn("editorial_monograph", design_tokens.PALETTES)
        self.assertIn("cjk_modern_sans", design_tokens.FONT_PAIRINGS)
        for name, pal in design_tokens.PALETTES.items():
            ratios = pal.check_wcag_legibility()
            self.assertGreaterEqual(ratios["primary_on_paper"], 5.5, f"{name} primary contrast too low: {ratios}")
            self.assertGreaterEqual(ratios["ink_on_paper"], 10.0, f"{name} ink contrast too low: {ratios}")
            self.assertGreaterEqual(ratios["accent_on_paper"], 4.5, f"{name} accent contrast too low: {ratios}")
            if "dark_ink_on_dark" in ratios:
                self.assertGreaterEqual(ratios["dark_ink_on_dark"], 7.5, f"{name} dark cover contrast too low: {ratios}")

    def _synthetic_academic_en_spec(self) -> dict:
        return {
            "mode": "paper_seminar",
            "palette": "oxford_editorial",
            "font_pairing": "editorial_serif_sans",
            "short_title": "Carbon Pricing And Clean Patenting",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Department Research Seminar",
                    "title": "Carbon Pricing And Corporate Clean Patenting",
                    "subtitle": "Staggered Difference-In-Differences Evidence From Municipal Pilots",
                    "meta_phrases": ["Author Name", "Sample University"],
                    "meta_phrase": "Annual Strategy Conference, 2026",
                },
                {
                    "layout": "thesis_asymmetric_split",
                    "title": "Introduction: Policy Exposure And Patent Reallocation",
                    "meta_phrases": ["Balanced Panel 2013 To 2023", "Firm-Year Observations: 48,600"],
                    "right_title": "Core Research Questions",
                    "bullets": [
                        {"lead_in": "Empirical Question", "text": "Municipal carbon pricing shifts industrial R&D toward low-emission patent classes without lowering total filings."},
                        {"lead_in": "Identification", "text": "Staggered cohort adoption across 142 cities enables doubly robust group-time comparisons against never-treated peers."},
                    ],
                    "source": "Source: Municipal Patent Registry and Carbon Pilot Filings, 2013 to 2023.",
                },
                {
                    "layout": "section_monolith",
                    "section_number": "01",
                    "title": "Empirical Strategy And Main Estimates",
                    "scope_bullets": [
                        {"lead_in": "Estimator", "text": "Callaway-Sant'Anna doubly robust group-time averages handle staggered cohort timing."},
                    ],
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Main Results: Dynamic Clean Patent Treatment Effects",
                    "chart_spec": {
                        "type": "event_study",
                        "title": "Dynamic Event-Study Coefficients (Log Clean Patents)",
                        "y_label": "ATT Estimate",
                        "x_label": "Event Time (Years Relative To Adoption)",
                        "periods": [-4, -3, -2, 0, 1, 2, 3, 4],
                        "estimates": [0.004, -0.006, 0.005, 0.032, 0.089, 0.132, 0.161, 0.181],
                        "ci_low": [-0.031, -0.039, -0.028, -0.005, 0.045, 0.084, 0.111, 0.128],
                        "ci_high": [0.039, 0.027, 0.038, 0.069, 0.133, 0.180, 0.211, 0.234],
                    },
                    "kpi_value": "+14.6%",
                    "kpi_label": "Four-Year Pooled ATT (p < 0.01)",
                    "bullets": [
                        {"lead_in": "Pre-Trend Check", "text": "Lead coefficients stay near zero from t = -4 to t = -2 with joint Wald p = 0.72."},
                        {"lead_in": "Dynamic Profile", "text": "Clean patent responses rise at t = +1 (+0.089) and persist through t = +4 (+0.181)."},
                    ],
                    "source": "Note. Doubly robust event study with 95% simultaneous confidence bands and municipal clustering (N = 48,600).",
                },
                {
                    "layout": "booktabs_table_spread",
                    "title": "Robustness: Baseline And Alternative DiD Estimators",
                    "table": {
                        "headers": ["Estimator", "Pooled ATT", "Std Error", "Pre-Trend p"],
                        "rows": [
                            ["Callaway-Sant'Anna DR", "+0.146***", "(0.028)", "0.72"],
                            ["Sun-Abraham IW", "+0.141***", "(0.030)", "0.69"],
                            ["Stacked Cohort DiD", "+0.138***", "(0.031)", "0.65"],
                        ],
                        "highlight_rows": [0],
                    },
                    "side_metrics": [
                        {"value": "0.146", "label": "Baseline Log Point Gain"},
                        {"value": "0.72", "label": "Joint Pre-Trend Wald p"},
                    ],
                    "takeaways": [
                        {"lead_in": "Estimator Stability", "text": "All three heterogeneity-robust estimators lie within 0.008 log points of the primary specification."},
                    ],
                    "source": "Note. Standard errors clustered at the municipal level appear in parentheses (*** p < 0.01).",
                },
                {
                    "layout": "conclusion_synthesis",
                    "title": "Conclusion: Empirical Findings And Scope Conditions",
                    "bullets": [
                        {"lead_in": "Main Result", "text": "Municipal carbon pricing raises clean patent filings by 14.6 percent over four post-adoption years."},
                        {"lead_in": "Limitation", "text": "Estimates capture medium-run patent responses and do not measure long-run commercialization returns."},
                    ],
                    "right_title": "Replication Materials",
                    "meta_phrases": ["https://github.com/example/replication", "author@sample-univ.edu"],
                },
            ],
        }

    def test_sample_academic_deck_builds_audits_and_renders(self) -> None:
        spec = self._synthetic_academic_en_spec()
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "sample.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=td_path).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.metrics["slides"], 6)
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
            self.assertEqual(len(slides_png), 6)
            self.assertTrue(sheet_png.exists())

    def test_pm_and_thinkcell_showcase_deck_and_native_bullets(self) -> None:
        spec = {
            "mode": "paper_seminar",
            "palette": "oxford_editorial",
            "font_pairing": "editorial_serif_sans",
            "short_title": "Project Management And Quantitative Charts",
            "slides": [
                {
                    "layout": "gantt_roadmap",
                    "title": "Schedule: Eight-Quarter Research Execution Plan",
                    "meta_phrase": "2026 Q1 To 2027 Q4",
                    "periods": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"],
                    "tasks": [
                        {"name": "WP1 Data Linkage", "start": 0, "end": 2, "critical": True},
                        {"name": "WP2 Panel Estimation", "start": 2, "end": 5, "critical": True, "milestone_at": 5},
                        {"name": "WP3 Robustness Audit", "start": 4, "end": 7, "critical": False},
                        {"name": "WP4 Replication Package", "start": 6, "end": 8, "critical": True},
                    ],
                    "takeaways": [
                        {"lead_in": "Critical Sequence", "text": "Registry linkage in Q1 and Q2 gates baseline estimation across all treated cohorts."},
                    ],
                },
                {
                    "layout": "wbs_hierarchy",
                    "title": "Work Breakdown: Three Core Research Packages",
                    "root_title": "Empirical Research Program",
                    "work_packages": [
                        {"code": "WP 1.1", "title": "Data Ingestion", "deliverables": ["Patent Matching", "Financial Panel", "Quality Audit"]},
                        {"code": "WP 1.2", "title": "Causal Modeling", "deliverables": ["Staggered DiD", "Event Study", "Sensitivity Bounds"]},
                        {"code": "WP 1.3", "title": "Dissemination", "deliverables": ["Working Paper", "Replication Code", "Policy Brief"]},
                    ],
                },
                {
                    "layout": "cpm_network",
                    "title": "Dependency Network: Critical Path And Slack",
                    "meta_phrase": "Critical Path: 24 Weeks",
                    "activities": [
                        {"id": "A1", "name": "Data Extract", "duration": "6w", "stage": 0, "lane": 0, "critical": True},
                        {"id": "A2", "name": "Entity Match", "duration": "8w", "stage": 1, "lane": 0, "critical": True},
                        {"id": "A3", "name": "Codebook Draft", "duration": "4w", "stage": 1, "lane": 1, "critical": False},
                        {"id": "A4", "name": "Main Estimation", "duration": "6w", "stage": 2, "lane": 0, "critical": True},
                        {"id": "A5", "name": "Appendix Tables", "duration": "4w", "stage": 2, "lane": 1, "critical": False},
                        {"id": "A6", "name": "Final Submission", "duration": "4w", "stage": 3, "lane": 0, "critical": True},
                    ],
                    "edges": [
                        {"from": "A1", "to": "A2", "critical": True},
                        {"from": "A1", "to": "A3", "critical": False},
                        {"from": "A2", "to": "A4", "critical": True},
                        {"from": "A3", "to": "A5", "critical": False},
                        {"from": "A4", "to": "A6", "critical": True},
                        {"from": "A5", "to": "A6", "critical": False},
                    ],
                    "takeaways": [
                        {"lead_in": "Zero Float", "text": "Sequence A1, A2, A4, and A6 holds 0.00 weeks of slack across the 24-week schedule."},
                    ],
                },
                {
                    "layout": "raci_matrix",
                    "title": "Governance: Responsibility Matrix Across Roles",
                    "table": {
                        "headers": ["Workstream", "PI", "Lead Analyst", "Data Eng", "Reviewer"],
                        "rows": [
                            ["Panel Construction", "A", "C", "R", "I"],
                            ["Econometric Estimation", "A", "R", "C", "I"],
                            ["Replication Audit", "I", "C", "A", "R"],
                        ],
                    },
                    "takeaways": [
                        {"lead_in": "Single Accountability", "text": "Every workstream assigns exactly one Accountable owner to prevent review gaps."},
                    ],
                },
                {
                    "layout": "stage_gate",
                    "title": "Review Gates: Quality Checkpoints Before Release",
                    "stages": [
                        {"gate_label": "Gate 01", "title": "Data Freeze", "bullets": ["Match rate exceeds 94.0 percent.", "Zero missing key identifiers."]},
                        {"gate_label": "Gate 02", "title": "Model Lock", "bullets": ["Joint pre-trend Wald p exceeds 0.10.", "Estimator variance remains below 0.01."]},
                        {"gate_label": "Gate 03", "title": "Public Archive", "bullets": ["Replication scripts run cleanly.", "All tables match log files."]},
                    ],
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Decomposition: Drivers Of Clean Patent Growth",
                    "chart_spec": {
                        "type": "waterfall_bridge",
                        "title": "Clean Patent Growth Decomposition (Log Points)",
                        "steps": [
                            {"label": "Baseline", "value": 1.00, "kind": "total"},
                            {"label": "R&D Shift", "value": 0.09, "kind": "delta"},
                            {"label": "Supplier Pull", "value": 0.06, "kind": "delta"},
                            {"label": "Attrition", "value": -0.01, "kind": "delta"},
                            {"label": "Post Total", "value": 1.14, "kind": "total"},
                        ],
                    },
                    "bullets": [
                        {"lead_in": "Internal R&D", "text": "Within-firm project reallocation explains 61.6 percent of the total post-policy gain."},
                        {"lead_in": "Supply Chain", "text": "Upstream supplier co-patenting contributes another 0.06 log points over four years."},
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "pm_thinkcell.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=td_path).build(out_pptx)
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
        spec = {
            "mode": "paper_seminar",
            "palette": "crimson_consulting",
            "font_pairing": "cjk_editorial",
            "short_title": "城市碳定价与企业绿色专利",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "学术研讨会汇报",
                    "title": "城市碳定价与制造业企业绿色专利创新",
                    "subtitle": "基于多期双重差分与专利文本匹配的实证检验",
                    "author": "汇报人，示例大学经济管理学院",
                    "venue": "2026 年学术年会",
                },
                {
                    "layout": "horizontal_ledger",
                    "title": "研究设计：样本筛选、识别策略与机制检验",
                    "rows": [
                        {"index": "01", "label": "平衡面板", "text": "匹配 2013 至 2023 年 142 座地级市制造业企业，形成 48,600 条企业年度观测值。"},
                        {"index": "02", "label": "识别策略", "text": "采用 Callaway-Sant'Anna 双重稳健多期双重差分估计量，规避双向固定效应负权重偏误。"},
                        {"index": "03", "label": "机制检验", "text": "区分企业内部研发配置与外部融资约束两条传导渠道，验证异质性响应边界。"},
                    ],
                    "source": "注：样本覆盖中国 142 个地级市 2013 至 2023 年制造业企业，所有连续变量均做双侧 1% 缩尾处理。",
                },
                {
                    "layout": "booktabs_table_spread",
                    "title": "基准回归：多估计量稳健性检验结果",
                    "table": {
                        "headers": ["估计方法", "四年汇总效应", "标准误", "事前趋势 p 值"],
                        "rows": [
                            ["Callaway-Sant'Anna 双重稳健", "+0.146***", "(0.028)", "0.72"],
                            ["Sun-Abraham 交互加权", "+0.141***", "(0.030)", "0.69"],
                            ["堆叠队列双重差分", "+0.138***", "(0.031)", "0.65"],
                        ],
                        "highlight_rows": [0],
                    },
                    "takeaways": [
                        {"lead_in": "结果稳健", "text": "三类异质性稳健估计量均保持在 0.138 至 0.146 之间，且事前平行趋势联合检验 p 值均高于 0.65。"},
                    ],
                    "source": "注：括号内为城市层面聚类稳健标准误，*** 表示 p < 0.01。",
                },
                {
                    "layout": "conclusion_synthesis",
                    "title": "结论：主要发现与研究局限",
                    "bullets": [
                        {"lead_in": "核心结论", "text": "城市碳定价政策实施四年后，受规制制造业企业绿色专利申请量净增 14.6%。"},
                        {"lead_in": "研究局限", "text": "当前样本主要观测专利申请端变化，尚未覆盖更长周期的绿色技术商业化收益。"},
                    ],
                    "contact_heading": "复现与联系",
                    "contact_lines": ["数据与代码归档于开源仓库", "联系邮箱：author@sample-univ.edu"],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "zh_showcase.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=td_path).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.metrics["slides"], 4)
            slides_png, sheet_png = render_preview.render_with_pillow(out_pptx, td_path / "zh_prev", width_px=960)
            self.assertEqual(len(slides_png), 4)
            self.assertTrue(sheet_png.exists())

    def test_lotus_abs4_and_normandy_fashion_tonal_decks_and_swatch_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            cat_png = backdrop_factory.render_color_card_catalog(td_path / "catalog.png")
            self.assertTrue(cat_png.exists())

            synthetic_suites = {
                "lotus_abs4": {
                    "mode": "paper_seminar",
                    "palette": "lotus_nocturne",
                    "font_pairing": "editorial_serif_sans",
                    "backdrop_mode": "paper_grain",
                    "short_title": "Archival Color Card Empirical Deck",
                    "slides": [
                        {
                            "layout": "cover_editorial",
                            "dark_canvas": True,
                            "kicker": "Working Paper Presentation",
                            "title": "Marginal Treatment Effects Under Liquidity Constraints",
                            "author": "Research Team, Sample Business School",
                        },
                        {
                            "layout": "two_column_contrast",
                            "title": "Comparison: Traditional TWFE And Modern Cohort Estimators",
                            "left_title": "Two-Way Fixed Effects",
                            "left_bullets": [
                                {"lead_in": "Forbidden Comparisons", "text": "Already-treated units act as controls for late adopters and create negative weights."},
                            ],
                            "right_title": "Doubly Robust Cohort ATT",
                            "right_bullets": [
                                {"lead_in": "Clean Control Group", "text": "Each cohort compares strictly against never-treated units matched on pre-policy covariates."},
                            ],
                        },
                    ],
                },
                "normandy_fashion": {
                    "mode": "paper_seminar",
                    "palette": "normandy_periwinkle",
                    "font_pairing": "editorial_serif_sans",
                    "short_title": "Tonal Palette Synthesis",
                    "slides": [
                        {
                            "layout": "executive_matrix_summary",
                            "title": "Strategic Synthesis: Market Context And Operating Priorities",
                            "top_columns": [
                                {"title": "Market Context", "bullets": ["Aging cohorts expand service demand across regional cities."]},
                                {"title": "Competitive Gap", "bullets": ["Mid-tier care providers remain fragmented with uneven quality."]},
                                {"title": "Resident Profile", "bullets": ["Household willingness to pay rises with integrated insurance."]},
                            ],
                            "middle_band": "Integrated Care Delivery Aligns Service Quality With Sustainable Unit Economics",
                            "pillars": [
                                {"index": "1", "title": "Core Facility", "text": "Standardize nursing operations and clinical handoff protocols."},
                                {"index": "2", "title": "Continuum Care", "text": "Link home visits with community clinic triage."},
                                {"index": "3", "title": "Asset Reuse", "text": "Convert underutilized urban stock into senior residences."},
                            ],
                            "foundation": {"label": "Insurance Links", "text": "Coordinate long-term care insurance reimbursement with municipal care standards."},
                        },
                        {
                            "layout": "swimlane_strategy_matrix",
                            "title": "Operating Model: Three Parallel Service Tracks",
                            "left_header": "Core Delivery Tracks",
                            "lanes": [
                                {"track": "Track 01", "title": "Advisory", "text": "Deliver tailored retirement planning across participating insurers."},
                                {"track": "Track 02", "title": "Operations", "text": "Manage community facilities under audited service contracts."},
                                {"track": "Track 03", "title": "Equipment", "text": "Supply verified monitoring devices through regional clinics."},
                            ],
                            "right_top": {"title": "Shared Value Principle", "bullets": ["Combine clinical quality metrics with transparent cost controls."]},
                            "right_bottom": {"title": "Execution Scope", "bullets": ["Standardize staff training before expanding into secondary cities."]},
                        },
                    ],
                },
            }
            for name, spec in synthetic_suites.items():
                out_pptx = td_path / f"{name}.pptx"
                build_academic_deck.EditorialDeckBuilder(spec, base_dir=td_path).build(out_pptx)
                audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
                self.assertTrue(audit.passed, f"{name}: {audit_pptx_design.format_audit_report(audit)}")
                self.assertEqual(audit.warn_count, 0, f"{name}: {audit_pptx_design.format_audit_report(audit)}")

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

            # 5. --pilot 3 slices full 6-slide synthetic deck to 3 approved slides for rapid WorkBuddy style sign-off
            pilot_json = Path(td) / "pilot_src.json"
            pilot_json.write_text(json.dumps(self._synthetic_academic_en_spec()), encoding="utf-8")
            pilot_out = Path(td) / "pilot3.pptx"
            res_pilot = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(pilot_json), "-o", str(pilot_out), "--pilot", "3"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_pilot.returncode, 0, res_pilot.stdout + res_pilot.stderr)
            self.assertIn("PILOT=3/6", res_pilot.stdout)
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

    def test_ucsd_accessibility_alt_text_upscale_and_progressive_reveal(self) -> None:
        from PIL import Image

        # 1. Clean deck with explicit alt_text + opt-in progressive_reveal & dim_after_reveal
        spec = {
            "mode": "paper_seminar",
            "palette": "oxford_editorial",
            "font_pairing": "editorial_serif_sans",
            "progressive_reveal": True,
            "dim_after_reveal": True,
            "slides": [
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Main Results: Clean Patent Response Across Cohorts",
                    "right_title": "Key Empirical Findings",
                    "right_subtitle": "Post-Adoption Response",
                    "alt_text": "Line chart comparing treated and control clean patent applications from 2013 to 2023.",
                    "chart_spec": {
                        "type": "line_series",
                        "title": "Clean Patent Index By Group",
                        "x": [2013, 2015, 2017, 2019, 2021, 2023],
                        "series": [
                            {"label": "Treated", "y": [100, 102, 110, 118, 124, 130], "focal": True},
                            {"label": "Control", "y": [100, 101, 103, 104, 106, 108]},
                        ],
                    },
                    "bullets": [
                        {"lead_in": "Divergence Timing", "text": "Treated cities diverge immediately after carbon pilot enactment in 2016."},
                        {"lead_in": "Cumulative Gain", "text": "Clean filings finish 22.0 index points above control municipalities."},
                    ],
                    "speaker_notes": "Walk listeners through pre-2016 parallel movement before revealing the second bullet.",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            out_pptx = td_path / "ucsd_clean.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=td_path).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))

            prs = Presentation(str(out_pptx))
            sl = prs.slides[0]
            # Verify OOXML Alt Text written on picture
            pics = [s for s in sl.shapes if s.shape_type == 13]
            self.assertEqual(len(pics), 1)
            descr = pics[0]._element.xpath(".//p:nvPicPr/p:cNvPr")[0].get("descr")
            self.assertEqual(descr, spec["slides"][0]["alt_text"])

            # Verify side-rail heading (18.0 pt) + side subheading (12.5 pt) rendered cleanly
            side_pts = sorted(
                {
                    round(r.font.size.pt, 1)
                    for sh in sl.shapes
                    if sh.has_text_frame
                    for p in sh.text_frame.paragraphs
                    for r in p.runs
                    if r.font.size is not None
                }
            )
            self.assertIn(18.0, side_pts)
            self.assertIn(12.5, side_pts)

            # Verify valid OOXML <p:timing> click-to-appear + dim-after-reveal XML
            timing = sl._element.find(qn("p:timing"))
            self.assertIsNotNone(timing)
            click_nodes = timing.xpath(".//p:cTn[@nodeType='clickEffect']")
            dim_nodes = timing.xpath(".//p:animClr[@clrSpc='rgb']")
            self.assertEqual(len(click_nodes), 2)
            self.assertEqual(len(dim_nodes), 1)
            self.assertEqual(len(timing.xpath(".//p:bldP")), 1)

            # 2. Adversarial low-res upscaled image without alt text MUST trigger BOTH R04-ALT-TEXT & R03-IMAGE-UPSCALE
            tiny_img = td_path / "tiny_lowres.png"
            Image.new("RGB", (240, 140), (22, 43, 73)).save(tiny_img)
            bad_prs = Presentation()
            bad_prs.slide_width = Inches(13.3333)
            bad_prs.slide_height = Inches(7.5)
            bsl = bad_prs.slides.add_slide(bad_prs.slide_layouts[6])
            bsl.shapes.add_picture(str(tiny_img), Inches(0.6667), Inches(1.9115), width=Inches(7.73), height=Inches(4.5))
            bad_pptx = td_path / "bad_img.pptx"
            bad_prs.save(str(bad_pptx))
            bad_audit = audit_pptx_design.audit_pptx(bad_pptx)
            bad_codes = {i.code for i in bad_audit.issues}
            self.assertIn("R04-ALT-TEXT", bad_codes)
            self.assertIn("R03-IMAGE-UPSCALE", bad_codes)

    def test_cross_slide_alignment_ledger_booktabs_matrix_and_orphan_punctuation(self) -> None:
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

        spec = {
            "mode": "paper_seminar",
            "palette": "crimson_consulting",
            "font_pairing": "cjk_editorial",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "研究议程",
                    "title": "公交电力化的问题复杂度与主要约束",
                    "subtitle": "车队替换经济效益与充电调度",
                    "meta_phrases": ["研究笔记整理", "2026 年 12 月"],
                    "meta_phrase": "工作稿，待补充实证数据",
                },
                {
                    "layout": "horizontal_ledger",
                    "title": "分析框架：成本、退出与调度三个维度",
                    "rows": [
                        {"index": "01", "label": "电动梯队成本", "text": "比较购置、电池更换与充电设施投入的完整成本序列。"},
                        {"index": "02", "label": "柴油梯队退出", "text": "核算提前退役带来的残值损失、处置费用与合同调整成本。"},
                        {"index": "03", "label": "充电调度约束", "text": "识别线路班次、充电窗口、场站容量与电网接入之间的匹配约束。"},
                    ],
                },
                {
                    "layout": "two_column_contrast",
                    "title": "成本边界：电动化增量成本与柴油退出成本",
                    "left_title": "电动梯队增量成本",
                    "left_subtitle": "新增与持续投入",
                    "left_bullets": [{"lead_in": "购置与电池", "text": "车辆购置、动力电池更换与质保安排构成资本支出。"}],
                    "right_title": "柴油梯队退出成本",
                    "right_subtitle": "提前退出的代价",
                    "right_bullets": [{"lead_in": "残值损失", "text": "未到折旧年限的柴油车辆提前退出产生账面损失。"}],
                },
                {
                    "layout": "booktabs_table_spread",
                    "title": "证据缺口：评估所需数据与当前状态",
                    "table": {
                        "headers": ["评估环节", "核心变量", "数据需求", "当前状态"],
                        "rows": [
                            ["电动梯队成本", "购置、能耗、维保", "全生命周期车辆台账", "待补充"],
                            ["柴油梯队退出", "残值、处置、合同", "资产折旧与处置记录", "待补充"],
                        ],
                    },
                },
                {
                    "layout": "matrix_framework",
                    "title": "约束结构：技术、经济、制度与运行",
                    "x_axis_label": "约束属性：技术条件到制度安排",
                    "y_axis_label": "约束层级：车辆到电网",
                    "quadrants": [
                        {"title": "经济成本约束", "text": "车辆购置与柴油退出成本决定财务可行性。"},
                        {"title": "技术系统约束", "text": "充电功率与配电容量决定技术可行性。"},
                        {"title": "运行调度约束", "text": "班次时刻与充电窗口决定车队可用率。"},
                        {"title": "制度合同约束", "text": "采购规则与车辆处置要求决定实施节奏。"},
                    ],
                },
                {
                    "layout": "booktabs_table_spread",
                    "title": "基准回归：定量系数右对齐验证",
                    "table": {
                        "headers": ["估计方法", "汇总效应", "标准误", "事前 p 值"],
                        "rows": [
                            ["双重稳健", "+0.146***", "(0.028)", "0.72"],
                            ["交互加权", "+0.141***", "(0.030)", "0.69"],
                        ],
                    },
                },
                {
                    "layout": "conclusion_synthesis",
                    "title": "结论：核心判断与后续工作",
                    "bullets": [{"lead_in": "整体效益", "text": "电动梯队经济效益需要覆盖全生命周期成本。"}],
                    "right_title": "后续数据补充",
                    "meta_phrases": ["电动梯队成本台账", "柴油退出与处置记录"],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            out_pptx = Path(td) / "align_check.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=Path(td)).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))

            prs = Presentation(str(out_pptx))
            # 1. Cover bottom-left and bottom-right metadata both lock to BOTTOM anchor
            cover_bottom_anchors = [
                sh.text_frame.vertical_anchor
                for sh in prs.slides[0].shapes
                if sh.has_text_frame and ("研究笔记整理" in sh.text_frame.text or "工作稿" in sh.text_frame.text)
            ]
            self.assertEqual(cover_bottom_anchors, [MSO_ANCHOR.BOTTOM, MSO_ANCHOR.BOTTOM])

            # 2. All top-title content slides (Slides 2..7) share IDENTICAL R1 top & MIDDLE anchor!
            for s_idx in range(1, 7):
                t_shapes = [
                    sh for sh in prs.slides[s_idx].shapes
                    if sh.has_text_frame and any(r.font.size and r.font.size.pt >= 25.0 for p in sh.text_frame.paragraphs for r in p.runs)
                ]
                self.assertEqual(len(t_shapes), 1)
                self.assertEqual(t_shapes[0].text_frame.vertical_anchor, MSO_ANCHOR.MIDDLE)
                self.assertAlmostEqual(t_shapes[0].top / grid_engine.EMU_PER_INCH, self.grid_ref_r1(), places=3)

            # 3. horizontal_ledger: index '01', label '电动梯队成本', and row-1 bullet share IDENTICAL top & TOP anchor
            s_ledger = prs.slides[1]
            row1_boxes = [
                sh for sh in s_ledger.shapes
                if sh.has_text_frame and (
                    sh.text_frame.text.strip() in ("01", "电动梯队成本")
                    or "完整成本序列" in sh.text_frame.text
                )
            ]
            self.assertEqual(len(row1_boxes), 3)
            self.assertEqual(len({sh.top for sh in row1_boxes}), 1)
            for sh in row1_boxes:
                self.assertEqual(sh.text_frame.vertical_anchor, MSO_ANCHOR.TOP)

            # 4. Qualitative Chinese Booktabs table auto-LEFT-aligns all 4 columns; Numeric table auto-RIGHT-aligns cols 1..3
            qual_tbl = next(sh.table for sh in prs.slides[3].shapes if sh.has_table)
            for c_i in range(4):
                self.assertEqual(qual_tbl.cell(0, c_i).text_frame.paragraphs[0].alignment, PP_ALIGN.LEFT)
                self.assertEqual(qual_tbl.cell(1, c_i).text_frame.paragraphs[0].alignment, PP_ALIGN.LEFT)
            num_tbl = next(sh.table for sh in prs.slides[5].shapes if sh.has_table)
            self.assertEqual(num_tbl.cell(1, 0).text_frame.paragraphs[0].alignment, PP_ALIGN.LEFT)
            for c_i in range(1, 4):
                self.assertEqual(num_tbl.cell(1, c_i).text_frame.paragraphs[0].alignment, PP_ALIGN.RIGHT)

            # 5. conclusion_synthesis right rail combines heading + list into ONE bottom-locked textbox
            s_conc = prs.slides[6]
            rail_boxes = [sh for sh in s_conc.shapes if sh.has_text_frame and "后续数据补充" in sh.text_frame.text]
            self.assertEqual(len(rail_boxes), 1)
            self.assertIn("电动梯队成本台账", rail_boxes[0].text_frame.text)
            self.assertEqual(rail_boxes[0].text_frame.vertical_anchor, MSO_ANCHOR.BOTTOM)

            # 6. Orphan detector catches lone trailing CJK punctuation '。' stranded on final wrapped line
            orphan = audit_pptx_design._detect_orphan_line(
                "比较购置、电池更换、能源消耗、维护保养与充电设施投入的完整成本序列。",
                box_w_in=7.84,
                mar_l_in=0.20,
                font_pt=17.3,
            )
            self.assertEqual(orphan, "。")

    def test_optional_dashed_image_placeholder_and_side_figure_slot(self) -> None:
        spec = {
            "mode": "paper_seminar",
            "palette": "crimson_consulting",
            "font_pairing": "editorial_serif_sans",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Research Seminar",
                    "title": "Bus Electrification Economics",
                    "subtitle": "Fleet Replacement And Charging Scheduling",
                    "meta_phrases": ["Research Team", "December 2026"],
                    "meta_phrase": "Working Draft",
                    "image_placeholder": "Optional Electric Bus Depot Photo",
                },
                {
                    "layout": "thesis_asymmetric_split",
                    "title": "Core Question: Fleet Economics",
                    "meta_phrases": ["Unit: Full Fleet", "Scope: Life Cycle"],
                    "image_placeholder": "Optional Context Diagram",
                    "right_title": "Key Dimensions",
                    "bullets": [{"lead_in": "Fleet Scope", "text": "Evaluate electric adoption at full depot scale rather than single-bus price."}],
                },
                {
                    "layout": "conclusion_synthesis",
                    "title": "Conclusion: Findings And Next Steps",
                    "bullets": [{"lead_in": "Main Result", "text": "Life-cycle costs and charging windows jointly govern fleet replacement timing."}],
                    "image_placeholder": "Optional Depot Photo Or QR Code",
                    "right_title": "Follow-Up Inputs",
                    "meta_phrases": ["Fleet Cost Ledger", "Depot Load Records"],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            out_pptx = Path(td) / "ph_demo.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=Path(td)).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))
            prs = Presentation(str(out_pptx))
            for sl in prs.slides:
                dashed = sl._element.xpath(".//a:prstDash[@val='dash']")
                self.assertGreaterEqual(len(dashed), 1, "Expected dashed image_placeholder border on slide")

    def test_booktabs_decimal_star_phantom_alignment_and_raised_title_rail(self) -> None:
        spec = {
            "mode": "paper_seminar",
            "palette": "oxford_editorial",
            "font_pairing": "editorial_serif_sans",
            "slides": [
                {
                    "layout": "booktabs_table_spread",
                    "title": "Institutional Count Regressions: Panel Estimates",
                    "table": {
                        "headers": ["Institution", "Certification Names", "Conservative Measurement"],
                        "rows": [
                            ["Green-manufacturing certification", "+0.514***", "+0.039"],
                            ["Key pollutant discharge unit", "+0.048**", "+0.073***"],
                            ["Emission-trading inclusion", "-0.139", "-0.034"],
                        ],
                        "highlight_rows": [1],
                    },
                    "side_metrics": [
                        {"value": "+0.514***", "label": "Certification Names"},
                        {"value": "+0.073***", "label": "Measurement Anchors"},
                    ],
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "External Outcomes And Side-Block Auto-Fit",
                    "chart_spec": {
                        "type": "forest_robustness",
                        "baseline_ref": 0.0,
                        "models": [
                            {"label": "Inquiry Receipt: Citation", "est": -0.087, "ci_low": -0.192, "ci_high": 0.018, "focal": True},
                            {"label": "Inquiry Receipt: Measurement", "est": -0.286, "ci_low": -0.472, "ci_high": -0.100, "focal": True},
                        ],
                    },
                    "side_blocks": [
                        {"title": "Exchange Scrutiny", "subhead": "Negative Link", "text": "Measurement share links negatively to inquiry receipt at -0.286 while citation share sits at -0.087."},
                        {"title": "Market Valuation", "subhead": "Panel Pattern", "text": "Citation share is negative in the panel while measurement share stays imprecise across specifications."},
                        {"title": "Formal Difference", "subhead": "Gap Confirmed", "text": "Cross-specification tests separate citation shares from measurement shares across both horizons."},
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            out_pptx = Path(td) / "decimal_align.pptx"
            build_academic_deck.EditorialDeckBuilder(spec, base_dir=Path(td)).build(out_pptx)
            audit = audit_pptx_design.audit_pptx(out_pptx, spec=spec)
            self.assertTrue(audit.passed, audit_pptx_design.format_audit_report(audit))
            self.assertEqual(audit.warn_count, 0, audit_pptx_design.format_audit_report(audit))

            prs = Presentation(str(out_pptx))
            # 1. Raised R1 title sits cleanly at y = 0.50 in
            t_sh = next(sh for sh in prs.slides[0].shapes if sh.has_text_frame and "Institutional Count" in sh.text_frame.text)
            self.assertAlmostEqual(t_sh.top / grid_engine.EMU_PER_INCH, 0.50, places=3)

            # 2. Starred numeric columns append exact transparent (<a:alpha val='0'/>) phantom star runs for decimal alignment
            tbl = next(sh.table for sh in prs.slides[0].shapes if sh.has_table)
            # Row 1 col 1 ('+0.514***') has 0 missing stars -> 1 run; Row 2 col 1 ('+0.048**') has 1 phantom '*'; Row 3 col 1 ('-0.139') has 3 phantom '***'
            self.assertEqual(len(tbl.cell(1, 1).text_frame.paragraphs[0].runs), 1)
            r2_runs = tbl.cell(2, 1).text_frame.paragraphs[0].runs
            self.assertEqual(len(r2_runs), 2)
            self.assertEqual(r2_runs[1].text, "*")
            self.assertEqual(r2_runs[1]._r.xpath(".//a:alpha/@val"), ["0"])
            r3_runs = tbl.cell(3, 1).text_frame.paragraphs[0].runs
            self.assertEqual(len(r3_runs), 2)
            self.assertEqual(r3_runs[1].text, "***")
            self.assertEqual(r3_runs[1]._r.xpath(".//a:alpha/@val"), ["0"])

    def test_v3_research_report_flowcharts_team_grid_and_grant_palette(self) -> None:
        import subprocess
        from PIL import Image, ImageDraw

        # 1. Verify balanced diagram wrapper never splits inside numbers ('14', '0.04') or strands 1-char CJK widows
        wrapped_num = chart_factory._wrap_diagram_text("候选评估周期由 14 天缩至 1.5 天", 9.0)
        self.assertNotIn("1\n4", wrapped_num)
        self.assertIn("14", wrapped_num)
        wrapped_cjk = chart_factory._wrap_diagram_text("自动化初筛与稳定性评分", 8.5)
        self.assertEqual(len(wrapped_cjk.splitlines()), 2)
        self.assertGreaterEqual(min(len(ln) for ln in wrapped_cjk.splitlines()), 4)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            # Create synthetic glossy schematic for figure_style='line_art' integration test
            src_img = td_path / "glossy_in.png"
            im = Image.new("RGB", (1200, 750), (242, 236, 250))
            d = ImageDraw.Draw(im)
            d.rectangle([150, 480, 1050, 650], fill=(115, 80, 180), outline=(50, 30, 100), width=6)
            d.ellipse([480, 160, 720, 400], fill=(220, 95, 130), outline=(60, 25, 45), width=6)
            im.save(src_img, dpi=(300, 300))

            spec = {
                "mode": "grant_proposal",
                "palette": "grant_cobalt_crimson",
                "font_pairing": "cjk_editorial",
                "slides": [
                    {
                        "layout": "research_report_synthesis",
                        "title": "研究框架：多尺度计算与原位验证课题分解",
                        "lead_bullets": [
                            {"lead_in": "整体目标", "text": "统筹计算预测、材料制备与原型器件一致性检验。"},
                            {"lead_in": "协同逻辑", "text": "上游双课题汇入共性表征中枢并驱动下游筛选与验证。"},
                        ],
                        "chart_spec": {
                            "type": "research_roadmap_flow",
                            "upstream_tracks": [
                                {"header": "课题一：物理建模", "steps": ["电子结构与能带建模", "构效关联规律解析"]},
                                {"header": "课题二：智能计算", "steps": ["代理模型与搜索算法", "高维采样效率优化"]},
                            ],
                            "central_hub": {"label": "共性材料表征", "sublabel": "统一数据接口", "focal": True},
                            "downstream": {
                                "header": "课题三：智能设计与候选筛选",
                                "steps": ["候选结构生成", "自动化初筛评分", {"text": "输出目标体系", "focal": True}],
                            },
                            "right_ladder": {
                                "header": "右侧验证与交付",
                                "steps": [
                                    {"title": "课题四：机理验证", "detail": "结合表征解析微观演化"},
                                    {"title": "课题五：器件制备", "detail": "一致性测试与工艺定型", "focal": True},
                                ],
                                "dashed_feedback": "实测数据反演修正模型参数",
                            },
                        },
                        "bottom_takeaway": "各课题通过统一数据接口与实测反演衔接，保障理论预测与器件测试协同推进。",
                    },
                    {
                        "layout": "empirical_figure_dominant",
                        "title": "实验表征：原位扫描示意自动描边重绘",
                        "figure_path": str(src_img),
                        "figure_style": "line_art",
                        "alt_text": "Redrawn flat line-art schematic of experimental setup.",
                        "right_title": "插画去 AI 味描边重绘",
                        "right_subtitle": "Line-Art Redraw",
                        "bullets": [
                            {"lead_in": "去除高光", "text": "自动剥离彩色渐变背景与拟物高光，转为色板主色线稿。"},
                            {"lead_in": "保留拓扑", "text": "多尺度轮廓提取完整保留核心几何结构关系。"},
                        ],
                    },
                    {
                        "layout": "research_report_synthesis",
                        "title": "技术路径：机器学习驱动的逆向设计架构",
                        "lead_bullets": [
                            {"lead_in": "双区协同", "text": "左侧串联特征工程与不确定度评估，右侧耦合实验调控模块。"},
                        ],
                        "chart_spec": {
                            "type": "mechanism_architecture_flow",
                            "bridge_label": "置信度阈值切换",
                            "zones": [
                                {
                                    "header": "核心算法",
                                    "subhead": "数据驱动建模",
                                    "stages": [
                                        {"kind": "chain", "items": ["特征构建", "模型优化", "不确定度评估"], "focal_index": 2},
                                        {"kind": "banner", "text": "低置信样本触发高精度量子复核", "focal": False},
                                        {"kind": "parallel", "items": [
                                            {"title": "预测精度", "detail": "验证集误差低于 0.04 eV"},
                                            {"title": "筛选效率", "detail": "评估周期由 14 天缩至 1.5 天", "dashed": True},
                                        ]},
                                    ],
                                },
                                {
                                    "header": "协同系统",
                                    "subhead": "仿真与实验耦合",
                                    "stages": [
                                        {"kind": "parallel", "items": [
                                            {"title": "原位表征", "detail": "采集温度与光谱序列"},
                                            {"title": "环境调控", "detail": "修正反应腔室配比"},
                                            {"title": "迭代更新", "detail": "回写指标更新样本", "focal": True},
                                        ]},
                                        {"kind": "chain", "items": ["配方输出", "小批量制备", "复测定型"]},
                                        {"kind": "note", "text": "注：虚线框表示反馈修正模块，实线框表示主流程节点。"},
                                    ],
                                },
                            ],
                        },
                        "bottom_takeaway": "双区并行架构兼顾模型可解释性与实验迭代效率。",
                    },
                    {
                        "layout": "team_platform_grid",
                        "title": "团队分工：课题负责人与科研保障平台",
                        "lead_bullets": [
                            {"lead_in": "跨学科分工", "text": "整合材料物理、计算化学与微纳器件四个方向。"},
                        ],
                        "members": [
                            {"name": "王教授", "role": "项目总负责人", "affiliation": "示例大学材料学院", "focal": True, "bullets": ["统筹总体方案与进度协调。"]},
                            {"name": "李教授", "role": "课题二负责人", "affiliation": "示例大学化学学院", "bullets": ["主导第一性原理仿真建模。"]},
                            {"name": "何研究员", "role": "课题三负责人", "affiliation": "示例大学人工智能院", "bullets": ["负责不确定度量化算法。"]},
                            {"name": "秦教授", "role": "课题五负责人", "affiliation": "示例大学电子工程系", "bullets": ["主导原型器件制备验证。"]},
                        ],
                        "platforms": [
                            {"title": "球差透射电镜平台", "detail": "支持原子尺度晶格原位表征。"},
                            {"title": "扫描隧道显微镜", "detail": "提供低温表面电子态测量。"},
                            {"title": "高性能计算集群", "detail": "配备 256 节点并行算力。"},
                            {"title": "微纳器件测试室", "detail": "具备低温电输运测试条件。"},
                        ],
                    },
                ],
            }
            spec_p = td_path / "v3_spec.json"
            spec_p.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "v3_ok.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(spec_p), "-o", str(out_pptx)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            self.assertTrue(out_pptx.exists())

    def test_redraw_illustration_lineart_light_and_dark_backgrounds(self) -> None:
        import numpy as np
        from PIL import Image, ImageDraw

        vs = design_tokens.get_visual_system("grant_cobalt_crimson", "cjk_editorial")
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            for tag, bg_rgb, fg_rgb in (
                ("light_bg", (245, 240, 252), (160, 40, 120)),
                ("dark_bg", (20, 24, 48), (240, 185, 85)),
            ):
                in_p = td_path / f"{tag}.png"
                out_p = td_path / f"{tag}_lineart.png"
                im = Image.new("RGB", (600, 400), bg_rgb)
                dr = ImageDraw.Draw(im)
                dr.rectangle([120, 100, 480, 300], fill=fg_rgb, outline=(255, 255, 255) if tag == "dark_bg" else (30, 30, 60), width=6)
                im.save(in_p)

                redraw_illustration_lineart.redraw_illustration_as_lineart(in_p, out_p, vs)
                self.assertTrue(out_p.exists())
                arr = np.asarray(Image.open(out_p).convert("RGB"))
                # Border pixels MUST remain pure #FFFFFF paper for BOTH light-bg and dark-bg sources!
                self.assertGreaterEqual(float(arr[2, 2].mean()), 250.0, f"{tag} border was not pure paper!")
                # Crisp dark Primary ink contours must exist along the subject edge (x=120, y=200)
                edge_patch = arr[180:220, 114:128]
                self.assertLess(float(edge_patch.min()), 90.0, f"{tag} missing dark Primary contour ink!")

    def test_phase0_narrative_brief_and_deep_anti_ai_narrative_guards(self) -> None:
        # 1. Valid narrative_brief + non-echoing progressive conclusion + concrete domain nodes MUST PASS
        good_deck = {
            "mode": "grant_proposal",
            "palette": "grant_cobalt_crimson",
            "font_pairing": "cjk_editorial",
            "slides": [
                {
                    "layout": "research_report_synthesis",
                    "narrative_brief": {
                        "reviewer_question": "How do computation and experiment interlock?",
                        "core_bottleneck": "Prediction uncertainty under out-of-distribution materials",
                        "visual_topology": "dual_zone_uncertainty_switch",
                        "single_focal_point": "Perplexity threshold gate",
                    },
                    "title": "技术路径：机器学习驱动的材料逆向设计架构",
                    "lead_bullets": [
                        {"lead_in": "切换机制", "text": "依据预测不确定度阈值在快速初筛与高精度量子复核之间动态切换。"},
                    ],
                    "chart_spec": {
                        "type": "mechanism_architecture_flow",
                        "zones": [
                            {
                                "header": "核心算法",
                                "stages": [
                                    {"kind": "chain", "items": ["物理特征构建", "代理模型优化", "不确定度量化评估"], "focal_index": 2},
                                ],
                            }
                        ],
                    },
                    "bottom_takeaway": "双区并行架构兼顾模型可解释性与实验迭代效率，降低传统试错法的时间与材料损耗。",
                }
            ],
        }
        v_good = validate_deck_spec.validate_deck_spec(good_deck)
        self.assertTrue(v_good.passed, v_good.issues)
        t_good = audit_slide_text.audit_deck_spec(good_deck)
        self.assertTrue(t_good.passed, audit_slide_text.format_report(t_good))

        # 2. Adversarial AI-thinking deck: title-to-conclusion parroting + generic textbook flowchart boxes MUST FAIL
        lazy_ai_deck = {
            "mode": "grant_proposal",
            "palette": "grant_cobalt_crimson",
            "font_pairing": "cjk_editorial",
            "slides": [
                {
                    "layout": "research_report_synthesis",
                    "title": "研究框架：机器学习驱动的材料逆向设计架构",
                    "lead_bullets": [
                        {"lead_in": "整体说明", "text": "本页介绍机器学习驱动的材料逆向设计流程。"},
                    ],
                    "chart_spec": {
                        "type": "mechanism_architecture_flow",
                        "zones": [
                            {
                                "header": "流程模块",
                                "stages": [
                                    {"kind": "chain", "items": ["数据收集", "模型训练", "输出结果"]},
                                ],
                            }
                        ],
                    },
                    "bottom_takeaway": "本页展示了机器学习驱动的材料逆向设计架构。",
                },
                {
                    "layout": "research_report_synthesis",
                    "title": "Machine Learning Material Design Architecture",
                    "chart_spec": {
                        "type": "research_roadmap_flow",
                        "upstream_tracks": [
                            {"header": "Track One", "steps": ["Data Collection", "Final Output"]},
                        ],
                    },
                    "bottom_takeaway": "This slide presents the machine learning material design architecture.",
                },
            ],
        }
        t_bad = audit_slide_text.audit_deck_spec(lazy_ai_deck)
        bad_codes = [f.code for f in t_bad.findings]
        self.assertGreaterEqual(bad_codes.count("R06-ECHO-CHAMBER"), 2, audit_slide_text.format_report(t_bad))
        self.assertGreaterEqual(bad_codes.count("R06-GENERIC-NODE"), 5, audit_slide_text.format_report(t_bad))

    def test_v32_sharp_flat_solid_and_outlined_structural_frames(self) -> None:
        import subprocess

        spec = {
            "mode": "grant_proposal",
            "palette": "grant_cobalt_crimson",
            "font_pairing": "cjk_editorial",
            "frame_style": "framed",
            "slides": [
                {
                    "layout": "two_column_contrast",
                    "title": "瓶颈对比：传统单向试错与双循环逆向设计差异",
                    "left_title": "现有方法双端瓶颈",
                    "left_subtitle": "传统单向筛选",
                    "left_bullets": [
                        {"lead_in": "计算端瓶颈", "text": "百原子体系遍历计算开销过高，难以覆盖多维掺杂组合。"},
                        {"lead_in": "材料端瓶颈", "text": "高纯前驱体对温压高度敏感，离线表征难以及时修正工艺漂移。"},
                    ],
                    "right_title": "本项目双循环机制",
                    "right_subtitle": "不确定度驱动切换",
                    "right_bullets": [
                        {"lead_in": "代理模型加速", "text": "候选筛选耗时压缩至 1.5 天，验证误差低于 0.04 eV。"},
                        {"lead_in": "原位实测反演", "text": "在线采集温度与光谱序列实时回写训练集，持续校准工艺窗口。"},
                    ],
                },
                {
                    "layout": "wbs_hierarchy",
                    "title": "任务分解：三大核心工作包与交付物",
                    "root_title": "低维碳基材料智能设计总体系",
                    "work_packages": [
                        {"code": "WP 1.1", "title": "物理建模基础", "deliverables": ["能带结构数据库", "构效关联模型"]},
                        {"code": "WP 1.2", "title": "多目标智能筛选", "focal": True, "deliverables": ["不确定度代理模型", "高纯候选清单"]},
                        {"code": "WP 1.3", "title": "原位验证与器件", "deliverables": ["原位表征光谱", "原型器件测试"]},
                    ],
                },
                {
                    "layout": "research_report_synthesis",
                    "title": "架构总览：双区协同流程与描线结论框",
                    "lead_bullets": [
                        {"lead_in": "双区联动", "text": "左侧负责不确定度量化，右侧负责原位调控与复测。"},
                    ],
                    "chart_spec": {
                        "type": "mechanism_architecture_flow",
                        "zones": [
                            {
                                "header": "核心算法",
                                "stages": [
                                    {"kind": "chain", "items": ["特征提取", "代理优化", "置信度评估"], "focal_index": 2},
                                ],
                            }
                        ],
                    },
                    "bottom_takeaway": "双区并行机制降低传统试错法的时间与材料损耗。",
                    "bottom_takeaway_style": "outlined",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "framed_spec.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "framed_ok.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            prs = Presentation(str(out_pptx))
            names = [sh.name for sl in prs.slides for sh in sl.shapes]
            self.assertIn("STRUCTURAL_SOLID_BAR", names)
            self.assertIn("STRUCTURAL_OUTLINE_BOX", names)

    def test_v4_modern_dataviz_compound_layouts_and_content_hugging_frames(self) -> None:
        import subprocess

        spec = {
            "mode": "paper_seminar",
            "palette": "editorial_monograph",
            "font_pairing": "cjk_modern_sans",
            "slides": [
                {
                    "layout": "regression_visual_split",
                    "title": "实证发现：房东特征溢价消失与口碑声誉回报拆解",
                    "left_title": "HOST ATTRIBUTES",
                    "left_metrics": [
                        {"value": "+2.9%", "label": "接单率提升 (+1 SD)", "note": "履约稳定性提升带来溢价。"},
                        {"value": "+1.7%", "label": "超赞房东认证", "note": "平台资质认证提供温和溢价。"},
                    ],
                    "left_chart_spec": {
                        "type": "hanging_baseline_bar",
                        "title": "更快回复速度不再带来定价溢价",
                        "expected_label": "预期正向溢价（未观测到）",
                        "baseline_label": "基线：超过一日",
                        "labels": ["一日以内", "数小时内", "一小时内"],
                        "values": [-4.2, -9.5, -6.8],
                        "focal_index": 1,
                    },
                    "right_title": "REPUTATION",
                    "right_chart_spec": {
                        "type": "node_link_metrics",
                        "pairs": [
                            {"left_label": "评分提升", "left_value": "0.4", "right_label": "价格溢价", "right_value": "+3.5%", "bridge_note": "质量信号"},
                            {"left_label": "评论数增幅", "left_value": "95", "right_label": "价格变动", "right_value": "-1.3%", "bridge_note": "走量特征"},
                        ],
                    },
                    "takeaways": [{"lead_in": "声誉分化", "text": "高评分传递稀缺品质信号带动 3.5% 溢价。"}],
                },
                {
                    "layout": "table_chart_diagnosis",
                    "title": "质量信号：多指标赢家高亮表与气泡四象限诊断",
                    "table": {
                        "headers": ["内容组", "总曝光量", "点击率", "完播率", "涨粉转化"],
                        "entity_rows": [0, 1, 2, 3],
                        "rows": [
                            ["V1", "26,702", "16%", "5%", "6%"],
                            ["V2", "9,092", "14%", "10%", "11%"],
                            ["V3", "6,022", "18%", "7%", "12%"],
                            ["V4", "7,472", "13%", "5%", "11%"],
                        ],
                        "winner_cells": [
                            {"row": 0, "col": 1, "entity": 0},
                            {"row": 2, "col": 2, "entity": 2},
                            {"row": 1, "col": 3, "entity": 1},
                            {"row": 2, "col": 4, "entity": 2},
                        ],
                    },
                    "chart_spec": {
                        "type": "bubble_matrix",
                        "title": "点击率与完播率气泡诊断",
                        "xlabel": "完播率 (%)",
                        "ylabel": "点击率 (%)",
                        "points": [
                            {"label": "V1", "x": 5.0, "y": 16.0, "size": 26702, "entity": 0},
                            {"label": "V2", "x": 10.0, "y": 14.0, "size": 9092, "entity": 1},
                            {"label": "V3", "x": 7.0, "y": 18.0, "size": 6022, "entity": 2},
                            {"label": "V4", "x": 5.0, "y": 13.0, "size": 7472, "entity": 3},
                        ],
                    },
                    "diagnosis_blocks": [
                        {"entity": 0, "code": "V1", "tag": "高曝光浅留存", "text": "算法推流强势但中后段衰减较快。"},
                        {"entity": 1, "code": "V2", "tag": "强完播低估组", "text": "内容驱动 10% 最高完播，尚待推流。"},
                        {"entity": 2, "code": "V3", "tag": "高点击高转化", "text": "18% 点击与 12% 涨粉双料领先。"},
                        {"entity": 3, "code": "V4", "tag": "结构待重构", "text": "核心指标偏弱，建议重构开篇节奏。"},
                    ],
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "转化效率：四组曝光波峰与延迟涨粉双编码对比",
                    "chart_spec": {
                        "type": "area_line_combo",
                        "title": "72 小时曝光强度与新增关注节拍",
                        "area_label": "曝光量 (千次)",
                        "line_label": "新增关注 (人)",
                        "x_labels": ["0h", "12h", "24h", "36h", "48h", "60h", "72h"],
                        "entities": [
                            {"label": "V1", "entity": 0, "area_values": [1, 14, 2, 1, 0.4, 0.2, 0.1], "line_values": [0, 7, 1, 0.3, 0.1, 0, 0]},
                            {"label": "V2", "entity": 1, "area_values": [0.2, 0.8, 4.5, 1.8, 0.8, 0.4, 0.2], "line_values": [0, 0.4, 2.8, 4.2, 1.4, 0.4, 0.2]},
                        ],
                        "annotations": [
                            {"x": 1.0, "y": 7.0, "tx": 2.4, "ty": 7.5, "text": "短时脉冲转化", "entity": 0},
                        ],
                    },
                },
                {
                    "layout": "curve_minibar_dashboard",
                    "title": "受众体感：留存衰减曲线与分阶段赢家拆解",
                    "left_title": "全程留存衰减曲线",
                    "mid_title": "分节点留存赢家",
                    "right_title": "已验证有效结构",
                    "left_chart_spec": {
                        "type": "line_series",
                        "x_labels": ["0s", "30s", "60s", "End"],
                        "ylabel": "留存率 (%)",
                        "hide_end_labels": True,
                        "series": [
                            {"label": "V2", "entity": 1, "y": [100, 48, 34, 10]},
                            {"label": "V3", "entity": 2, "y": [100, 55, 36, 7]},
                        ],
                        "annotations": [
                            {"x": 1.0, "y": 55, "tx": 1.6, "ty": 72, "text": "V3 前 30s 领衔", "entity": 2},
                        ],
                    },
                    "mid_chart_spec": {
                        "type": "stacked_winner_minibars",
                        "panels": [
                            {"title": "30 秒留存率 (%)", "labels": ["V1", "V2", "V3", "V4"], "values": [39, 48, 55, 31], "winners": [2]},
                            {"title": "终局完播率 (%)", "labels": ["V1", "V2", "V3", "V4"], "values": [5, 10, 7, 5], "winners": [1]},
                        ],
                    },
                    "takeaway_blocks": [
                        {"entity": 1, "code": "V2 模式", "title": "尾部高回报结构", "text": "后半程密度抬升推动 10% 终局完播。"},
                        {"entity": 2, "code": "V3 模式", "title": "前十秒强钩子结构", "text": "前段稳节奏实现 18% 点击与 12% 转化。"},
                    ],
                },
                {
                    "layout": "two_column_contrast",
                    "frame_style": "framed",
                    "title": "紧贴框体验证：传统单向筛选与双循环机制对比",
                    "left_title": "现有单向瓶颈",
                    "left_bullets": [
                        {"lead_in": "计算端瓶颈", "text": "百原子体系遍历计算开销过高，难以覆盖多维掺杂组合。"},
                        {"lead_in": "反馈滞后", "text": "理论计算与表征实验长期脱节，单轮验证周期通常超过 14 天。"},
                    ],
                    "right_title": "双循环协同方案",
                    "right_bullets": [
                        {"lead_in": "代理模型加速", "text": "物理约束特征将筛选耗时压缩至 1.5 天，误差低于 0.04 eV。"},
                        {"lead_in": "原位实测反演", "text": "在线采集光谱序列实时回写训练集，持续校准工艺窗口范围。"},
                    ],
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "v4_spec.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "v4_ok.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)

            prs = Presentation(str(out_pptx))
            # 1. Verify Slide 2 Booktabs table preserves continuous top rule on Row 0 even over winner_cells fills
            tbl = next(sh.table for sh in prs.slides[1].shapes if sh.has_table)
            for c_i in range(5):
                lnT_solid = tbl.cell(1, c_i)._tc.xpath(".//a:tcPr/a:lnT/a:solidFill/a:srgbClr/@val")
                self.assertTrue(len(lnT_solid) >= 1, f"Row 0 col {c_i} missing continuous Booktabs header midrule")

            # 2. Verify Slide 5 framed two_column_contrast boxes hug content height (< 3.80 in, NOT stretched to full ~5.17 in!)
            outline_boxes = [sh for sh in prs.slides[4].shapes if sh.name == "STRUCTURAL_OUTLINE_BOX"]
            self.assertEqual(len(outline_boxes), 2)
            for bx in outline_boxes:
                bx_h_in = bx.height / grid_engine.EMU_PER_INCH
                self.assertLess(bx_h_in, 3.80, f"Framed contrast box stretched with dead air: {bx_h_in:.2f} in")

    def test_v5_tri_track_html_svg_to_editable_pptx_and_single_palette_lock(self) -> None:
        import subprocess
        import deck_to_html
        import html_to_pptx
        import svg_factory

        # 1. Verify all 4 new v5 chart types render cleanly in BOTH svg_factory (Track B) AND chart_factory (Track C fallback)
        vs = design_tokens.get_visual_system("editorial_monograph", "cjk_modern_sans")
        new_specs = [
            {"type": "editorial_cover_plate", "badge_value": "清洁专利 +14.6% (p < 0.01)"},
            {
                "type": "sankey_flow",
                "source_node": {"label": "补贴总额", "sub": "12,000 万", "value": 12000},
                "mid_nodes": [{"id": "a", "label": "基础研发", "value": 8000}, {"id": "b", "label": "重复申报", "value": 4000, "focal": True}],
                "end_nodes": [{"id": "p", "label": "专利产出", "value": 8000}, {"id": "l", "label": "低效损耗", "value": 4000, "focal": True}],
                "links": [{"from": "a", "to": "p", "value": 8000}, {"from": "b", "to": "l", "value": 4000, "focal": True}],
            },
            {"type": "thin_ring_donut", "center_value": "48,600", "slices": [{"label": "试点组", "value": 38.2}, {"label": "对照组", "value": 61.8}]},
            {"type": "regional_corridor_map", "pins": [{"label": "长三角", "value": "+18.4%", "focal": True}, {"label": "珠三角", "value": "+14.2%"}]},
        ]
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            for idx_n, cs in enumerate(new_specs):
                svg_str = svg_factory.render_chart_html_snippet(cs, vs, 500, 260)
                self.assertIn("<svg", svg_str)
                png_out = td_path / f"fallback_{idx_n}.png"
                chart_factory.render_chart_from_spec(cs, vs, 6.0, 3.5, png_out)
                self.assertTrue(png_out.exists() and png_out.stat().st_size > 1000)

            # 2. If Playwright + Chrome are installed locally, verify FULL Track B (deck.json -> HTML+SVG -> Native Editable PPTX)
            #    AND adversarial Single-Palette Color Drift + CSS Slop quarantine!
            if html_to_pptx.playwright_html_available():
                spec = {
                    "mode": "paper_seminar",
                    "palette": "editorial_monograph",
                    "font_pairing": "cjk_modern_sans",
                    "slides": [
                        {
                            "layout": "cover_editorial",
                            "kicker": "EMPIRICAL MONOGRAPH 2026",
                            "title": "城市碳定价与企业绿色创新：政策与技术转向",
                            "subtitle": "基于交错双重差分的专利结构实证研究",
                            "meta_phrases": ["示例研究团队", "示范大学商学院", "新加坡"],
                            "meta_phrase": "2026 年度研讨会",
                            "chart_spec": new_specs[0],
                        },
                        {
                            "layout": "empirical_figure_dominant",
                            "title": "机制诊断：财政研发补贴流向与低效损耗拆解",
                            "chart_spec": new_specs[1],
                            "bottom_metrics": [
                                {"value": "64.0%", "label": "有效转化占比", "note": "基础研发贡献核心增量。"},
                                {"value": "11.0%", "label": "重复立项损耗", "note": "跨部门申报未形成产出。", "focal": True},
                                {"value": "+0.146", "label": "试点专利弹性", "note": "碳价倒逼研发向高价值集中。"},
                            ],
                        },
                        {
                            "layout": "table_chart_diagnosis",
                            "title": "质量信号：赢家高亮表与双编码转化波形诊断",
                            "table": {
                                "headers": ["内容组", "曝光量", "点击率", "完播率"],
                                "entity_rows": [0, 1],
                                "rows": [["V1", "26,702", "16%", "5%"], ["V2", "9,092", "14%", "10%"]],
                                "winner_cells": [{"row": 0, "col": 1, "entity": 0}, {"row": 1, "col": 3, "entity": 1}],
                            },
                            "chart_spec": {
                                "type": "area_line_combo",
                                "x_labels": ["0h", "24h", "48h", "72h"],
                                "entities": [
                                    {"label": "V1", "entity": 0, "area_values": [1, 12, 2, 0.5], "line_values": [0, 7, 1, 0.2]},
                                    {"label": "V2", "entity": 1, "area_values": [0.2, 4, 6, 1], "line_values": [0, 2, 5, 0.8]},
                                ],
                            },
                            "diagnosis_blocks": [
                                {"entity": 0, "code": "V1", "tag": "高曝光组", "text": "算法推流强势但衰减偏快。"},
                                {"entity": 1, "code": "V2", "tag": "强完播组", "text": "内容驱动 10% 最高完播。"},
                            ],
                        },
                    ],
                }
                sp = td_path / "v5_spec.json"
                sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
                out_pptx = td_path / "v5_html_ok.pptx"
                out_html = td_path / "v5_html_ok.html"
                res = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPTS_DIR / "run_strict_pipeline.py"),
                        str(sp),
                        "-o",
                        str(out_pptx),
                        "--renderer",
                        "html",
                        "--html-out",
                        str(out_html),
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertIn("[DELIVERY APPROVED]", res.stdout)
                self.assertIn("color_drift=0", res.stdout)
                self.assertTrue(out_html.exists() and out_pptx.exists())

                # Verify native editability inside compiled .pptx (native textboxes + native table + crisp SVG pics)
                prs = Presentation(str(out_pptx))
                self.assertEqual(len(prs.slides), 3)
                self.assertTrue(any(sh.has_table for sh in prs.slides[2].shapes), "Expected native editable table on Slide 3")
                self.assertGreaterEqual(sum(1 for sh in prs.slides[0].shapes if sh.has_text_frame), 6)

                # Strict Rule 04 Entity Tonal Ladder Check (v5.0.1 — ZERO rainbow hues, ALL slots WCAG AA >= 4.5:1!)
                em_pal = design_tokens.PALETTES["editorial_monograph"]
                em_entities = em_pal.get_entity_colors()
                for forbidden_rainbow in ("#C98A1C", "#C84B73", "#2A8F85", "#3576B8"):
                    self.assertNotIn(forbidden_rainbow, em_entities)
                    self.assertNotIn(forbidden_rainbow.lstrip("#"), em_pal.allowed_hex_codes())
                self.assertIn("#22252A", em_entities)
                self.assertIn("#C43A32", em_entities)
                for ec in em_entities:
                    self.assertGreaterEqual(design_tokens.contrast_ratio("#FFFFFF", ec), 4.5, f"Entity slot {ec} below WCAG AA")

                # Adversarial 1: Rogue foreign color OR purged rainbow hue (#C98A1C / #2A8F85) inside CSS/SVG MUST trigger R04-HTML-COLOR-DRIFT quarantine!
                bad_col_html = td_path / "bad_color.html"
                bad_col_html.write_text(
                    '<!DOCTYPE html><html><body data-palette="editorial_monograph"><section class="slide" style="width:1280px;height:720px;background:#FFFFFF;"><div style="color:#C98A1C;font-size:28px;">Ochre Rainbow Leak</div><svg width="80" height="40"><rect width="80" height="40" fill="#2A8F85"/></svg></section></body></html>',
                    encoding="utf-8",
                )
                with self.assertRaises(RuntimeError) as cm_col:
                    html_to_pptx.compile_html_to_pptx(bad_col_html, td_path / "no1.pptx", palette_name="editorial_monograph", strict_audit=True)
                self.assertIn("R04-HTML-COLOR-DRIFT", str(cm_col.exception))

                # Adversarial 2: CSS box-shadow + gradient slop MUST be quarantined!
                bad_slop_html = td_path / "bad_slop.html"
                bad_slop_html.write_text(
                    '<!DOCTYPE html><html><body data-palette="editorial_monograph"><section class="slide" style="width:1280px;height:720px;background:#FFFFFF;"><div style="width:300px;height:120px;border-radius:16px;box-shadow:0 8px 20px rgba(0,0,0,0.2);background:linear-gradient(#22252A,#C43A32);">Slop</div></section></body></html>',
                    encoding="utf-8",
                )
                with self.assertRaises(RuntimeError) as cm_slop:
                    html_to_pptx.compile_html_to_pptx(bad_slop_html, td_path / "no2.pptx", palette_name="editorial_monograph", strict_audit=True)
                self.assertIn("R01-CSS-SHADOW", str(cm_slop.exception))
                self.assertIn("R02-CSS-GRADIENT", str(cm_slop.exception))

    def test_v51_unified_bilingual_auto_cjk_and_single_command_router(self) -> None:
        import subprocess
        import html_to_pptx

        # 1. Unified EN/ZH Auto-CJK Font Resolution:
        #    Chinese / bilingual deck using plain 'editorial_serif_sans' or 'clean_sans' (NO cjk_* branch!)
        #    automatically resolves to bilingual SIL OFL 1.1 CJK fonts and passes full 5-gate pipeline!
        zh_auto_spec = {
            "mode": "paper_seminar",
            "palette": "editorial_monograph",
            "font_pairing": "clean_sans",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "BILINGUAL AUTO CJK TEST",
                    "title": "碳定价与企业创新：中英统一自动字体校验",
                    "subtitle": "基于 142 座试点城市面板数据的实证检验",
                    "meta_phrases": ["示例研究团队", "2026 年 12 月"],
                },
                {
                    "layout": "two_column_contrast",
                    "title": "方法对照：英文术语与中文叙述同页混排测试",
                    "left_title": "Baseline Identification",
                    "left_bullets": [
                        {"lead_in": "识别假设", "text": "政策实施前处理组与对照组绿色专利增速无统计差异（p = 0.72）。"},
                    ],
                    "right_title": "Robustness Verification",
                    "right_bullets": [
                        {"lead_in": "异质稳健", "text": "采用 Callaway 与 Sant'Anna 估计量后净专利增幅维持在 +0.146。"},
                    ],
                },
            ],
        }
        vs_zh = design_tokens.resolve_visual_system_for_spec(zh_auto_spec)
        self.assertEqual(vs_zh.fonts.display, "Noto Sans CJK SC")
        self.assertEqual(vs_zh.fonts.body, "Noto Sans CJK SC")

        en_only_spec = {"palette": "editorial_monograph", "font_pairing": "clean_sans", "slides": [{"title": "Pure English Title"}]}
        vs_en = design_tokens.resolve_visual_system_for_spec(en_only_spec)
        self.assertEqual(vs_en.fonts.display, "PT Sans")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "bilingual_auto.json"
            sp.write_text(json.dumps(zh_auto_spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "bilingual_auto.pptx"
            # Unified command (NO --renderer needed!) builds .json cleanly
            res_json = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--auto-fix"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_json.returncode, 0, res_json.stdout + res_json.stderr)
            self.assertIn("[DELIVERY APPROVED]", res_json.stdout)

            # Same unified command routes existing .pptx directly to redesign audit!
            audit_dir = td_path / "redesign_out"
            res_pptx = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(out_pptx), "-o", str(audit_dir)],
                capture_output=True, text=True,
            )
            self.assertEqual(res_pptx.returncode, 0, res_pptx.stdout + res_pptx.stderr)
            self.assertIn("[REDESIGN AUDIT READY]", res_pptx.stdout)
            self.assertTrue((audit_dir / "storyline_and_alignment_report.md").exists())

            # Same unified command routes custom .html directly to strict HTML+SVG-to-PPTX compiler!
            if html_to_pptx.playwright_html_available():
                clean_html = td_path / "direct_art.html"
                clean_html.write_text(
                    '<!DOCTYPE html><html lang="zh-CN"><body data-palette="editorial_monograph">'
                    '<section class="slide" style="position:relative;width:1280px;height:720px;background:#FFFFFF;">'
                    '<h1 style="position:absolute;left:64px;top:40px;font-size:34px;color:#22252A;margin:0;">Direct Unified Route</h1>'
                    '</section></body></html>',
                    encoding="utf-8",
                )
                out_html_pptx = td_path / "direct_art.pptx"
                res_html = subprocess.run(
                    [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(clean_html), "-o", str(out_html_pptx)],
                    capture_output=True, text=True,
                )
                self.assertEqual(res_html.returncode, 0, res_html.stdout + res_html.stderr)
                self.assertIn("[DELIVERY APPROVED]", res_html.stdout)
                self.assertTrue(out_html_pptx.exists())

    def test_v52_xhs_editorial_layouts_svgs_and_default_html_auto_router(self) -> None:
        import subprocess
        import html_to_pptx
        import svg_factory

        vs = design_tokens.get_visual_system("editorial_monograph", "cjk_modern_sans")
        # 1. Verify new XHS parametric SVGs + chart_factory fallback render cleanly
        chev_spec = {
            "type": "tonal_chevron_flow",
            "steps": [
                {"code": "01", "title": "配额约束", "detail": "免费配额下调 5%。"},
                {"code": "02", "title": "工艺重构", "detail": "研发转向低碳材料。"},
                {"code": "03", "title": "专利产出", "detail": "增速抬升 14.6%。", "focal": True},
            ],
            "summary_arrow": "三阶单色阶梯推进",
        }
        bar_callout_spec = {
            "type": "bar_comparison",
            "orientation": "vertical",
            "labels": ["低组", "中组", "高约束组", "对照组"],
            "values": [6.2, 10.8, 18.4, 4.1],
            "focal_index": 2,
            "highlight_ring": {"index": 2},
            "callout_box": {"index": 2, "title": "高约束组居首", "text": "专利增幅较对照组高 14.3 个百分点。"},
        }
        radar_spec = {
            "type": "radar_multi_dim",
            "max_value": 100,
            "axes": ["研发", "专利", "减排", "碳管", "协同"],
            "series": [
                {"label": "传统组", "entity": 0, "values": [42, 38, 62, 54, 48]},
                {"label": "前沿组", "focal": True, "values": [92, 95, 91, 88, 86]},
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            self.assertIn("<polygon", svg_factory.render_chart_html_snippet(chev_spec, vs, 1152, 440))
            bar_svg = svg_factory.render_chart_html_snippet(bar_callout_spec, vs, 780, 420)
            self.assertIn("<ellipse", bar_svg)
            self.assertIn("C ", bar_svg)
            self.assertIn("<polygon", svg_factory.render_chart_html_snippet(radar_spec, vs, 520, 400))
            chart_factory.render_chart_from_spec(chev_spec, vs, 8.0, 4.0, td_path / "chev_py.png")
            self.assertTrue((td_path / "chev_py.png").exists())

            # 2. Verify full 4-slide XHS deck builds cleanly via default `auto` router (HTML+SVG when Chrome exists!)
            xhs_spec = {
                "mode": "paper_seminar",
                "palette": "editorial_monograph",
                "font_pairing": "clean_sans",
                "slides": [
                    {
                        "layout": "section_monolith",
                        "section_number": "01",
                        "title": "研究设计：碳定价与制造企业低碳转向",
                        "seal_mark": "壹",
                        "scope_bullets": [{"lead_in": "识别问题", "text": "检验城市碳试点对实质发明专利的净影响。"}],
                        "marginalia": [{"label": "注 01", "text": "样本区间覆盖 2013 至 2023 年工业企业专利面板。"}],
                    },
                    {
                        "layout": "dark_sidebar_split",
                        "title": "资本配置：碳约束推动企业加码绿色研发",
                        "sidebar_metrics": [
                            {"label": "绿色研发投入", "value": "3.6 亿元", "note": "同比上升 18.4 百分点"},
                            {"label": "累计发明专利", "value": "8,840 件", "note": "清洁技术占比 64 百分点"},
                        ],
                        "chart_spec": bar_callout_spec,
                        "bottom_metric": {"label": "研发转化倍比", "value": "1.34x", "note": "居四组首位。"},
                        "implication": "稳定碳价预期比短期补贴更能促成长期技术替代。",
                    },
                    {
                        "layout": "timeline_process",
                        "title": "机制演进：从碳价触发到专利产出的三阶传导",
                        "milestones": chev_spec["steps"],
                        "bottom_takeaway": "超 81% 的净专利增量集中出现在政策实施第 2 至第 4 年。",
                    },
                    {
                        "layout": "strategy_evidence_split",
                        "title": "集群对比：不同制造企业组别的五维低碳表现",
                        "left_title": "集群指标汇总",
                        "right_title": "五维雷达对比",
                        "left_top_table": {
                            "headers": ["集群", "占比", "专利增速"],
                            "entity_rows": [0, 2],
                            "rows": [["传统组", "60.0%", "+4.2%"], ["前沿组", "40.0%", "+18.4%"]],
                            "winner_cells": [{"row": 1, "col": 2, "entity": 2}],
                        },
                        "chart_spec": radar_spec,
                    },
                ],
            }
            sp = td_path / "xhs_v52.json"
            sp.write_text(json.dumps(xhs_spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "xhs_v52.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--auto-fix"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            if html_to_pptx.playwright_html_available():
                self.assertIn("renderer=html_svg_playwright", res.stdout)
            # Also verify pure-Python fallback builds dark_sidebar_split + tonal_chevron_flow with 0 errors
            out_py = td_path / "xhs_v52_py.pptx"
            res_py = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_py), "--renderer", "python"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_py.returncode, 0, res_py.stdout + res_py.stderr)
            self.assertIn("[DELIVERY APPROVED]", res_py.stdout)

    def test_v53_compositional_paradigm_and_meta_leak_gate(self) -> None:
        import subprocess
        import html_to_pptx

        # 1. Adversarial R06-META-LEAK: PPT design/production notes on slide content or Source footer MUST be blocked!
        leaky_spec = {
            "mode": "paper_seminar",
            "palette": "editorial_monograph",
            "font_pairing": "clean_sans",
            "slides": [
                {
                    "layout": "composed_grid",
                    "composition": "split_50_50",
                    "divider": "hairline",
                    "title": "研究框架：碳定价与企业创新检验",
                    "zones": [
                        {"surface": "open", "bullets": [{"lead_in": "识别假设", "text": "处理组与对照组满足事前平行趋势假设。"}]},
                        {"surface": "tinted", "text": "样本包含 142 座试点城市工业企业面板。"},
                    ],
                    "source": "注：全页采用单一色板、零渐变零阴影，由单命令直出原生可编辑 PPTX。",
                }
            ],
        }
        t_rep = audit_slide_text.audit_deck_spec(leaky_spec)
        self.assertTrue(any(f.code == "R06-META-LEAK" for f in t_rep.findings), "Expected R06-META-LEAK to catch PPT production notes in footer")

        # 2. Clean 3-slide composed_grid deck (distinct compositions back-to-back, ZERO meta-notes) MUST pass both HTML auto & Python!
        clean_paradigm = {
            "mode": "paper_seminar",
            "palette": "editorial_monograph",
            "font_pairing": "clean_sans",
            "slides": [
                {
                    "layout": "composed_grid",
                    "composition": "split_35_65",
                    "divider": "hairline",
                    "title": "异质响应：高碳价约束组专利增幅居首",
                    "zones": [
                        {"surface": "open", "metrics": [{"value": "+14.6%", "label": "平均净增幅", "note": "控制双向固定效应。"}]},
                        {
                            "surface": "open",
                            "chart_spec": {
                                "type": "bar_comparison",
                                "orientation": "vertical",
                                "labels": ["低约束组", "高约束组", "对照组"],
                                "values": [6.2, 18.4, 4.1],
                                "focal_index": 1,
                                "highlight_ring": {"index": 1},
                            },
                        },
                    ],
                    "source": "数据来源：工业企业发明专利匹配面板（2013 至 2023 年）。",
                },
                {
                    "layout": "composed_grid",
                    "composition": "columns_3",
                    "divider": "hairline",
                    "title": "政策启示：分阶段优化碳定价激励组合",
                    "zones": [
                        {"surface": "open", "header": "01 短期窗口", "bullets": [{"lead_in": "稳定预期", "text": "提前公布免费配额递减路线。"}]},
                        {"surface": "tinted", "focal": True, "header": "02 中期转向", "bullets": [{"lead_in": "定向激励", "text": "财政补贴向基础材料研发倾斜。"}]},
                        {"surface": "open", "header": "03 长期局限", "bullets": [{"lead_in": "外推检验", "text": "扩围至全国碳市场仍需后续评估。"}]},
                    ],
                    "source": "注：政策启示依据交错双重差分动态处理效应归纳。",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "paradigm.json"
            sp.write_text(json.dumps(clean_paradigm, ensure_ascii=False), encoding="utf-8")
            out_auto = td_path / "paradigm_auto.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_auto), "--auto-fix"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            if html_to_pptx.playwright_html_available():
                self.assertIn("renderer=html_svg_playwright", res.stdout)
            out_py = td_path / "paradigm_py.pptx"
            res_py = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_py), "--renderer", "python"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_py.returncode, 0, res_py.stdout + res_py.stderr)
            self.assertIn("[DELIVERY APPROVED]", res_py.stdout)

    def test_v54_palette_families_coverage_alias_and_catalog(self) -> None:
        """v5.4.0: 4 Color Families partition 100% of 19 palettes cleanly, resolve as aliases, and render visual catalog."""
        import subprocess
        from PIL import Image

        # 1. Exact 100% partition with zero overlap and valid defaults
        self.assertEqual(len(design_tokens.PALETTE_FAMILIES), 4)
        seen: list[str] = []
        for fam_id, fam in design_tokens.PALETTE_FAMILIES.items():
            self.assertEqual(fam.id, fam_id)
            self.assertIn(fam.default_palette, fam.palettes)
            self.assertEqual(design_tokens.resolve_palette_name(fam_id), fam.default_palette)
            self.assertTrue(design_tokens.is_valid_palette_or_family(fam_id))
            vs = design_tokens.get_visual_system(fam_id, "clean_sans")
            self.assertEqual(vs.palette.name, fam.default_palette)
            for pid in fam.palettes:
                self.assertIn(pid, design_tokens.PALETTES)
                self.assertEqual(design_tokens.get_palette_family(pid).id, fam_id)
                seen.append(pid)
        self.assertEqual(len(seen), len(set(seen)), "Palettes must not belong to multiple families")
        self.assertEqual(set(seen), set(design_tokens.PALETTES.keys()), "PALETTE_FAMILIES must cover 100% of PALETTES")

        # 2. Schema validation & pipeline CLI accept Color Family IDs and --list-palettes
        fam_spec = {
            "mode": "paper_seminar",
            "palette": "tonal_azure",
            "font_pairing": "clean_sans",
            "slides": [
                {
                    "layout": "composed_grid",
                    "composition": "split_35_65",
                    "divider": "sidebar_solid",
                    "title": "实证发现：碳定价约束提升绿色专利产出",
                    "zones": [
                        {"surface": "solid_primary", "metrics": [{"value": "+14.2%", "label": "绿色发明专利增量", "note": "交错双差分主估计，p < 0.01。"}]},
                        {
                            "surface": "open",
                            "chart_spec": {
                                "type": "bar_comparison",
                                "orientation": "vertical",
                                "labels": ["电力热力", "钢铁冶炼", "建材水泥", "化工石化"],
                                "values": [18.6, 15.2, 11.4, 9.8],
                                "focal_index": 0,
                                "highlight_ring": {"index": 0},
                            },
                        },
                    ],
                    "source": "数据来源：国家知识产权局绿色专利库（2013 至 2023 年）。",
                }
            ],
        }
        v_rep = validate_deck_spec.validate_deck_spec(fam_spec)
        self.assertTrue(v_rep.passed, v_rep.issues)

        res_list = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), "--list-palettes"],
            capture_output=True, text=True,
        )
        self.assertEqual(res_list.returncode, 0, res_list.stderr)
        for fid in design_tokens.PALETTE_FAMILIES:
            self.assertIn(fid, res_list.stdout)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            cat_png = td_path / "families_catalog.png"
            backdrop_factory.render_palette_families_catalog(cat_png)
            self.assertTrue(cat_png.exists())
            with Image.open(cat_png) as im:
                self.assertEqual(im.size, (2560, 1440))

            sp = td_path / "fam_spec.json"
            sp.write_text(json.dumps(fam_spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "fam_out.pptx"
            res_run = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--palette", "classic_academic"],
                capture_output=True, text=True,
            )
            self.assertEqual(res_run.returncode, 0, res_run.stdout + res_run.stderr)
            self.assertIn("[DELIVERY APPROVED]", res_run.stdout)
            self.assertIn("palette=oxford_editorial", res_run.stdout)

    def test_v541_composed_grid_baseline_alignment_and_macos_ooxml_fonts(self) -> None:
        """v5.4.1: Mixed open+tinted composed_grid headers lock on exact Y baseline, and OOXML runs/themes eliminate macOS faux-bold."""
        import html_to_pptx
        import subprocess
        import zipfile
        from lxml import etree
        from pptx import Presentation

        spec = {
            "mode": "paper_seminar",
            "palette": "editorial_monograph",
            "font_pairing": "editorial_serif_sans",
            "slides": [
                {
                    "layout": "composed_grid",
                    "composition": "columns_3",
                    "divider": "hairline",
                    "title": "政策启示：分阶段优化碳定价与绿色研发激励组合",
                    "zones": [
                        {
                            "surface": "open",
                            "header": "01 短期合规窗口",
                            "subhead": "政策实施第 1 年",
                            "bullets": [{"lead_in": "稳定配额预期", "text": "提前公布免费配额递减路线。"}],
                        },
                        {
                            "surface": "tinted",
                            "focal": True,
                            "header": "02 中期工艺转向",
                            "subhead": "政策实施第 2 至 4 年",
                            "bullets": [{"lead_in": "研发定向激励", "text": "财政资金向基础材料研发与工艺中试倾斜。"}],
                        },
                        {
                            "surface": "open",
                            "header": "03 长期研究局限",
                            "subhead": "后续检验方向",
                            "bullets": [{"lead_in": "全国市场外推", "text": "试点城市结果扩围仍需结合行业配额检验。"}],
                        },
                    ],
                    "source": "注：政策建议依据交错双重差分动态处理效应归纳。",
                },
                {
                    "layout": "thesis_asymmetric_split",
                    "title": "Related Literature: AI-Assisted Material Discovery",
                    "bullets": [
                        {"lead_in": "Core Finding", "text": "Three streams of prior literature examine screening efficiency across 142 laboratories."}
                    ],
                    "source": "Source: Author Synthesis Of Empirical Literature.",
                },
            ],
        }
        ns_a = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "mac_align_spec.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

            # Verify BOTH Pure-Python AND HTML+SVG Playwright outputs!
            targets = [("python", td_path / "out_py.pptx")]
            if html_to_pptx.playwright_html_available():
                # HTML-only 1-slide composed_grid deck + EN deck
                sp_html = td_path / "html_only.json"
                html_spec = {**spec, "slides": [spec["slides"][0]]}
                sp_html.write_text(json.dumps(html_spec, ensure_ascii=False), encoding="utf-8")
                targets.append(("html", td_path / "out_html.pptx"))

            for renderer, out_p in targets:
                in_p = sp if renderer == "python" else (td_path / "html_only.json")
                res = subprocess.run(
                    [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(in_p), "-o", str(out_p), "--renderer", renderer],
                    capture_output=True, text=True,
                )
                self.assertEqual(res.returncode, 0, f"[{renderer}] {res.stdout}\n{res.stderr}")
                self.assertIn("[DELIVERY APPROVED]", res.stdout)

                # 1. Verify 01, 02, 03 header Y coordinates are CO-LINEAR within 0.02 in!
                prs = Presentation(str(out_p))
                s1 = prs.slides[0]
                hdr_ys = {}
                for sh in s1.shapes:
                    if not sh.has_text_frame:
                        continue
                    txt = sh.text_frame.text.strip()
                    top_eff = (sh.top / 914400.0) + ((sh.text_frame.margin_top or 0) / 914400.0)
                    for key in ("01 短期合规窗口", "02 中期工艺转向", "03 长期研究局限"):
                        if txt.startswith(key):
                            hdr_ys[key] = top_eff
                self.assertEqual(len(hdr_ys), 3, f"[{renderer}] Missing column headers: {hdr_ys}")
                self.assertLessEqual(
                    max(hdr_ys.values()) - min(hdr_ys.values()),
                    0.02,
                    f"[{renderer}] Column 01/02/03 headers misaligned vertically: {hdr_ys}",
                )

                # 2. Verify macOS OOXML font integrity across EVERY <a:rPr>, <a:endParaRPr>, and theme1.xml!
                with zipfile.ZipFile(out_p, "r") as zf:
                    th_xml = zf.read("ppt/theme/theme1.xml").decode("utf-8")
                    self.assertNotIn('typeface="Calibri"', th_xml, f"[{renderer}] Stale Calibri left in theme1.xml")
                    self.assertNotIn('typeface="宋体"', th_xml, f"[{renderer}] Stale 宋体 (STSong faux-bold trap) left in theme1.xml")

                    for sname in sorted(n for n in zf.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml")):
                        root = etree.fromstring(zf.read(sname))
                        for r_el in root.xpath(".//a:r", namespaces=ns_a):
                            rpr = r_el.find("{http://schemas.openxmlformats.org/drawingml/2006/main}rPr")
                            self.assertIsNotNone(rpr, f"[{renderer}] Missing rPr in {sname}")
                            self.assertIn(rpr.get("lang"), ("en-US", "zh-CN"), f"[{renderer}] Missing lang on rPr")
                            self.assertEqual(rpr.get("dirty"), "0")
                            self.assertIn(rpr.get("b"), ("0", "1"))
                            lat = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}latin")
                            ea = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ea")
                            cs = rpr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}cs")
                            self.assertIsNotNone(lat, f"[{renderer}] Missing a:latin")
                            self.assertIsNotNone(ea, f"[{renderer}] Missing a:ea (macOS faux-bold cause)")
                            self.assertIsNotNone(cs, f"[{renderer}] Missing a:cs")
                            self.assertEqual(lat.get("typeface"), cs.get("typeface"))
                            # Bilingual CJK decks must map <a:latin> to macOS-preinstalled 4-weight SIL OFL PT Serif / PT Sans!
                            self.assertIn(lat.get("typeface"), ("PT Serif", "PT Sans"), f"[{renderer}] Latin font must be macOS true-bold PT Serif/PT Sans, got {lat.get('typeface')}")
                        for p_el in root.xpath(".//a:p[a:r]", namespaces=ns_a):
                            end_pr = p_el.find("{http://schemas.openxmlformats.org/drawingml/2006/main}endParaRPr")
                            self.assertIsNotNone(end_pr, f"[{renderer}] Missing endParaRPr on paragraph")
                            self.assertIsNotNone(end_pr.find("{http://schemas.openxmlformats.org/drawingml/2006/main}ea"))

        # 3. Verify EN default pairings resolve to macOS-preinstalled SIL OFL 1.1 PT Serif / PT Sans
        self.assertEqual(design_tokens.FONT_PAIRINGS["editorial_serif_sans"].display, "PT Serif")
        self.assertEqual(design_tokens.FONT_PAIRINGS["editorial_serif_sans"].body, "PT Sans")
        self.assertEqual(design_tokens.FONT_PAIRINGS["clean_sans"].display, "PT Sans")

    def test_v60_magazine_scale_and_editorial_logic_graphics(self) -> None:
        """v6.0.0: International Magazine font scale (>=26pt title, >=60pt hero stat, >=13.5pt body) + all 5 editorial logic SVGs + magazine_spread."""
        import subprocess
        import html_to_pptx
        import svg_factory
        from pptx import Presentation

        vs = design_tokens.resolve_visual_system_for_spec(
            {"palette": "editorial_monograph", "font_pairing": "clean_sans", "slides": [{"title": "中文测试"}]}
        )
        # 1. Verify all 5 editorial logic graphics render cleanly in BOTH svg_factory AND pure-Python chart_factory fallback
        logic_specs = [
            {
                "type": "editorial_parallel",
                "variant": "versus",
                "center_label": "对立",
                "items": [
                    {"code": "01", "title": "传统路径假设", "bullets": [{"lead_in": "基准设定", "text": "假设个体决策不受外部约束影响。"}]},
                    {"code": "02", "title": "制度约束假说", "focal": True, "bullets": [{"lead_in": "实证预期", "text": "碳配额收紧推动研发向基础工艺集中。"}]},
                ],
            },
            {
                "type": "editorial_parallel",
                "variant": "columns",
                "items": [
                    {"code": "01", "title": "样本覆盖充分", "detail": "跨十一年面板覆盖两百八十五座城市。", "focal": True},
                    {"code": "02", "title": "识别检验稳健", "detail": "事件研究前趋势检验未见显著偏离。"},
                    {"code": "03", "title": "外推边界清晰", "detail": "高耗能重工业结论需结合全国市场核验。"},
                ],
            },
            {
                "type": "editorial_parallel",
                "variant": "matrix",
                "items": [
                    {"code": "01", "title": "指标一", "detail": "覆盖企业研发投入强度。"},
                    {"code": "02", "title": "指标二", "detail": "跟踪绿色发明专利授权数。", "focal": True},
                    {"code": "03", "title": "指标三", "detail": "核验单位产值碳排放变化。"},
                    {"code": "04", "title": "指标四", "detail": "测度工艺改造资本支出比例。"},
                ],
            },
            {
                "type": "editorial_hub",
                "direction": "diverge",
                "hub": {"code": "核心", "title": "四维测度架构", "detail": "围绕识别、异质性与稳健性构建校验体系。"},
                "branches": [
                    {"code": "01", "title": "基准双重差分", "metric": "p < 0.01", "detail": "交错队列估计验证平均处理效应。", "focal": True},
                    {"code": "02", "title": "并行趋势检验", "metric": "p = 0.64", "detail": "事前四期系数联合检验无差异。"},
                    {"code": "03", "title": "安慰剂检验", "metric": "500 次", "detail": "随机抽样分布居中于零点附近。"},
                ],
            },
            {
                "type": "editorial_hub",
                "direction": "converge",
                "hub": {"code": "汇总", "title": "稳健因果结论", "detail": "多重敏感性分析一致支持主效应。"},
                "branches": [
                    {"code": "01", "title": "企业级固定效应", "detail": "控制不可观测时不变个体特征。"},
                    {"code": "02", "title": "行业年份交互项", "detail": "吸收行业周期与技术外生冲击。"},
                ],
            },
            {
                "type": "editorial_process",
                "steps": [
                    {"code": "01", "phase": "阶段一", "title": "样本构建", "detail": "匹配工商与专利数据库。"},
                    {"code": "02", "phase": "阶段二", "title": "变量清洗", "detail": "剔除金融与异常存续样本。"},
                    {"code": "03", "phase": "阶段三", "title": "因果识别", "detail": "执行交错队列双重差分估计。", "focal": True},
                ],
                "summary_arrow": "全流程数据可复现且核心参数经受多维稳健性核验",
            },
            {
                "type": "editorial_cycle",
                "core": {"label": "互证逻辑", "title": "激励传导机制", "sub": "研发至减排"},
                "nodes": [
                    {"code": "01", "title": "配额价格信号", "detail": "碳价预期提升高排放环节边际成本。"},
                    {"code": "02", "title": "研发资源倾斜", "detail": "企业增加低碳基础工艺研发经费。"},
                    {"code": "03", "title": "专利质量跃升", "detail": "发明专利占比提高且被引次数增长。", "focal": True},
                    {"code": "04", "title": "减排绩效兑现", "detail": "单位产值排放强度连续四年下行。"},
                ],
            },
            {
                "type": "editorial_pyramid",
                "direction": "down",
                "layers": [
                    {"code": "01", "label": "N = 12,480", "title": "全量上市公司观测值", "detail": "覆盖 2010 至 2022 年制造业年报面板。"},
                    {"code": "02", "label": "N = 9,320", "title": "剔除异常与缺失记录", "detail": "排除特殊处理及关键变量缺失样本。"},
                    {"code": "03", "label": "N = 4,860", "title": "最终平衡分析样本", "detail": "纳入主回归与机制检验核心面板。", "focal": True},
                ],
            },
        ]
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            for idx_l, lspec in enumerate(logic_specs):
                svg_out = svg_factory.render_chart_html_snippet(lspec, vs, 1152, 496)
                self.assertIn("<svg", svg_out)
                self.assertNotIn("linearGradient", svg_out)
                self.assertNotIn("feDropShadow", svg_out)
                png_out = td_path / f"logic_{idx_l}.png"
                chart_factory.render_chart_from_spec(lspec, vs, width_in=11.0, height_in=4.8, out_path=png_out)
                self.assertTrue(png_out.exists() and png_out.stat().st_size > 8000)

            # 2. Full 7-slide end-to-end build covering all 5 logic graphics + magazine_spread!
            deck_spec = {
                "mode": "paper_seminar",
                "palette": "minimalist_monochrome",
                "font_pairing": "clean_sans",
                "short_title": "国际杂志排版与六大逻辑图测试",
                "slides": [
                    {
                        "layout": "cover_editorial",
                        "kicker": "学术实证研究汇报",
                        "title": "碳排放交易试点与企业绿色工艺创新",
                        "subtitle": "基于交错双重差分与专利引文数据的经验证据",
                        "meta_phrases": ["研究团队", "实证经管课题组"],
                        "meta_phrase": "2026 年春季研讨会",
                    },
                    {"layout": "empirical_figure_dominant", "title": "理论对置：两类制度传导假设对比", "chart_spec": logic_specs[0], "source": "注：依据理论模型推导整理。"},
                    {"layout": "empirical_figure_dominant", "title": "样本筛选：三层平衡面板净化流程", "chart_spec": logic_specs[7], "source": "注：数据来源于制造业上市公司年报面板。"},
                    {"layout": "empirical_figure_dominant", "title": "识别设计：三类稳健性检验总分架构", "chart_spec": logic_specs[3], "source": "注：基于交错双重差分估计框架。"},
                    {
                        "layout": "magazine_spread",
                        "title": "核心发现：绿色发明专利产出增长 14.6%",
                        "hero_stat": "+14.6%",
                        "hero_label": "试点地区企业绿色发明专利均值增幅",
                        "hero_caption": "控制企业与行业年份固定效应后，政策激励效应在实施后第二年显现并持续扩大。",
                        "side_metrics": [
                            {"value": "p < 0.01", "label": "基准回归显著性", "note": "城市层聚类稳健标准误检验通过。"},
                            {"value": "0.64", "label": "事前并行趋势 p 值", "note": "事前四期系数联合检验无差异。"},
                        ],
                        "right_title": "分阶段基准估计结果汇总",
                        "table": {
                            "headers": ["指标口径", "处理组效应", "标准误"],
                            "rows": [
                                ["绿色发明专利", "+14.6%", "0.032"],
                                ["实用新型专利", "+3.1%", "0.041"],
                            ],
                            "highlight_rows": [0],
                        },
                        "bullets": [
                            {"lead_in": "结构升级特征", "text": "增幅集中于高质量绿色发明专利，常规实用新型未见明显变化。"}
                        ],
                        "source": "资料来源：作者基于匹配面板数据测算。",
                    },
                    {"layout": "empirical_figure_dominant", "title": "传导路径：价格信号到减排绩效的互证机制", "chart_spec": logic_specs[6], "source": "注：依据机制检验分步回归汇总。"},
                    {"layout": "empirical_figure_dominant", "title": "研究结论：核心判断与外推边界", "chart_spec": logic_specs[1], "source": "注：总结自基准回归与稳健性检验。"},
                ],
            }
            sp = td_path / "v60_deck.json"
            sp.write_text(json.dumps(deck_spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "v60_out.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx)],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)

            # 3. Verify real compiled PowerPoint font sizes on magazine_spread (Slide 5) honor International Magazine Scale!
            prs = Presentation(str(out_pptx))
            self.assertEqual(len(prs.slides), 7)
            s5 = prs.slides[4]
            sizes_by_text = {}
            for sh in s5.shapes:
                if sh.has_text_frame:
                    for para in sh.text_frame.paragraphs:
                        for run in para.runs:
                            t = run.text.strip()
                            if t and run.font.size is not None:
                                sizes_by_text[t] = run.font.size.pt
            if html_to_pptx.playwright_html_available():
                self.assertGreaterEqual(sizes_by_text.get("核心发现：绿色发明专利产出增长 14.6%", 0), 26.0)
                self.assertGreaterEqual(sizes_by_text.get("+14.6%", 0), 60.0)
                body_sz = max((v for k, v in sizes_by_text.items() if "高质量绿色发明专利" in k), default=0.0)
                self.assertGreaterEqual(body_sz, 13.5)

    def test_v70_stage1_asset_intake_pacing_and_appearance_ledger(self) -> None:
        """v7.0.0 Stage 1: Asset extraction from PPTX, hero DPI classification, pacing calculator, and AppearanceLedger."""
        import asset_intake
        from PIL import Image
        from pptx import Presentation
        from pptx.util import Inches

        plan_15 = asset_intake.compute_pacing_plan(15.0, mode="paper_seminar")
        self.assertGreaterEqual(plan_15["recommended_slides"], 9)
        self.assertLessEqual(plan_15["recommended_slides"], 12)
        self.assertEqual(plan_15["target_duration_sec"], 900)

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            # Test local anti-repetition AppearanceLedger
            ledger = asset_intake.AppearanceLedger(path=td_path / "ledger.json")
            ledger.record(short_title="Talk 1", palette="editorial_monograph", font_pairing="clean_sans")
            fresh = ledger.recommend_fresh_families(k=3)
            self.assertEqual(len(fresh), 3)
            self.assertNotEqual(fresh[0], "minimalist_monochrome", "Most recently used family should be deprioritized")

            # Build a mini .pptx containing 1 crisp high-DPI figure + 1 low-res thumbnail and run intake
            hi_img = td_path / "hi.png"
            lo_img = td_path / "lo.png"
            Image.new("RGB", (1200, 720), (245, 245, 245)).save(hi_img)
            Image.new("RGB", (320, 200), (240, 240, 240)).save(lo_img)
            prs = Presentation()
            sl = prs.slides.add_slide(prs.slide_layouts[6])
            sl.shapes.add_picture(str(hi_img), Inches(1), Inches(1), width=Inches(5))
            sl.shapes.add_picture(str(lo_img), Inches(6.5), Inches(1), width=Inches(2))
            draft_pptx = td_path / "draft.pptx"
            prs.save(str(draft_pptx))

            manifest = asset_intake.extract_visual_assets(draft_pptx, td_path / "intake_out", duration_min=15.0)
            self.assertEqual(manifest["asset_count"], 2)
            actions = {a["recommended_action"] for a in manifest["assets"]}
            self.assertIn("KEEP_ORIGINAL", actions)
            self.assertIn("REBUILD_NATIVE_CHART", actions)
            self.assertTrue(Path(manifest["manifest_md"]).exists())

    def test_v70_stage2_direction_explorer_renders_3_contrasting_directions(self) -> None:
        """v7.0.0 Stage 2: `--explore` renders 3 contrasting academic visual directions into direction_board.png."""
        import subprocess

        spec = {
            "mode": "paper_seminar",
            "palette": "minimalist_monochrome",
            "font_pairing": "clean_sans",
            "short_title": "方向探索测试",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "实证研讨",
                    "title": "绿色信贷与制造业技术升级",
                    "subtitle": "来自上市公司专利数据的经验证据",
                    "meta_phrases": ["课题组", "经管学院"],
                    "meta_phrase": "2026 年学术论坛",
                },
                {
                    "layout": "magazine_spread",
                    "title": "核心发现：绿色发明专利增长 14.6%",
                    "hero_stat": "+14.6%",
                    "hero_label": "试点企业绿色发明专利均值增幅",
                    "hero_caption": "控制多维固定效应后效应在政策实施次年显现。",
                    "bullets": [{"lead_in": "识别检验", "text": "事前四期并行趋势联合检验 p = 0.64。"}],
                    "source": "注：作者根据公开数据测算。",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "exp.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_dir = td_path / "explore_out"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_dir), "--explore", "--no-ledger"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[EXPLORE READY]", res.stdout)
            board = out_dir / "direction_board.png"
            summ = json.loads((out_dir / "direction_summary.json").read_text(encoding="utf-8"))
            self.assertTrue(board.exists() and board.stat().st_size > 25000)
            self.assertEqual(len(summ["directions"]), 3)
            self.assertEqual(len({d["family"] for d in summ["directions"]}), 3)

    def test_v70_stage4_native_editable_charts_and_unified_progressive_reveal(self) -> None:
        """v7.0.0 Stage 4: BOTH HTML->PPTX and Python engines emit native `<c:chart>` + Excel workbook + `<p:timing>` reveal + speaker notes."""
        import subprocess
        import zipfile
        import html_to_pptx

        spec = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "short_title": "Native Charts And Reveal Test",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Empirical Seminar",
                    "title": "Carbon Pricing And Clean Innovation",
                    "subtitle": "Evidence From Regional Pilot Audits",
                    "meta_phrases": ["Research Group", "School Of Economics"],
                    "meta_phrase": "Annual Conference 2026",
                    "speaker_notes": "Opening cover remarks introducing the research question.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Main Results: Regional Clean Patent Growth",
                    "chart_spec": {
                        "type": "bar_comparison",
                        "orientation": "vertical",
                        "labels": ["Pilot A", "Pilot B", "Pilot C", "Control"],
                        "values": [18.4, 14.6, 11.2, 3.1],
                        "focal_index": 0,
                        "value_suffix": "%",
                    },
                    "bullets": [
                        {"lead_in": "Lead Effect", "text": "Pilot A achieves an 18.4% increase in clean patent filings (p < 0.01)."},
                        {"lead_in": "Baseline Gap", "text": "Control cities average 3.1% annual growth over the same four-year window."},
                    ],
                    "source": "Source: Author Calculations From Matched Patent Panel.",
                    "speaker_notes": "Walk through the native bar chart first, then reveal both bullets sequentially.",
                },
            ],
        }
        renderers = ["python"]
        if html_to_pptx.playwright_html_available():
            renderers.append("html")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "native_rev.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            for rend in renderers:
                out_p = td_path / f"out_{rend}.pptx"
                res = subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPTS_DIR / "run_strict_pipeline.py"),
                        str(sp),
                        "-o",
                        str(out_p),
                        "--renderer",
                        rend,
                        "--native-charts",
                        "--reveal",
                        "--dim-after",
                        "--no-ledger",
                    ],
                    capture_output=True, text=True,
                )
                self.assertEqual(res.returncode, 0, f"[{rend}] {res.stdout}\n{res.stderr}")
                self.assertIn("[DELIVERY APPROVED]", res.stdout)
                with zipfile.ZipFile(out_p, "r") as zf:
                    names = zf.namelist()
                    self.assertTrue(any(n.startswith("ppt/charts/chart") for n in names), f"[{rend}] Missing native <c:chart> XML")
                    self.assertTrue(any(n.startswith("ppt/embeddings/") and n.endswith(".xlsx") for n in names), f"[{rend}] Missing embedded Excel workbook")
                    self.assertTrue(any(n.startswith("ppt/notesSlides/notesSlide") for n in names), f"[{rend}] Missing speaker notes slide")
                    s2_xml = zf.read("ppt/slides/slide2.xml")
                    self.assertIn(b"<p:timing", s2_xml, f"[{rend}] Missing <p:timing> progressive reveal on Slide 2")
                    self.assertIn(b"<p:animClr", s2_xml, f"[{rend}] Missing dim_after <p:animClr> on Slide 2")

    def test_v70_stage5_offline_web_rehearsal_deck_and_pacing_check(self) -> None:
        """v7.0.0 Stage 5: `--web-deck` emits 100% offline interactive rehearsal HTML with BroadcastChannel, notes, and pacing check."""
        import subprocess

        spec = {
            "mode": "paper_seminar",
            "palette": "minimalist_monochrome",
            "font_pairing": "clean_sans",
            "short_title": "离线彩排模式测试",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "学术组会",
                    "title": "实证研究的离线彩排验证",
                    "subtitle": "双窗提词与单页配时计时器检验",
                    "meta_phrases": ["研究团队", "统计系"],
                    "meta_phrase": "2026 年春季",
                    "duration_sec": 30,
                    "speaker_notes": "开场三十秒快速破题。",
                },
                {
                    "layout": "magazine_spread",
                    "title": "核心证据：处理组均值提高 12.5%",
                    "hero_stat": "12.5%",
                    "hero_label": "处理组样本主效应提升幅度",
                    "hero_caption": "所有稳健性检验在控制行业固定效应后保持一致。",
                    "bullets": [{"lead_in": "检验稳健", "text": "样本内与样本外误差均低于 0.04。"}],
                    "duration_sec": 90,
                    "speaker_notes": "重点讲解 12.5% 主效应与 0.04 误差边界。",
                    "source": "资料来源：作者实证测算。",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "reh.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "reh.pptx"
            out_web = td_path / "rehearsal.html"
            res = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "run_strict_pipeline.py"),
                    str(sp),
                    "-o",
                    str(out_pptx),
                    "--web-deck",
                    str(out_web),
                    "--duration",
                    "2",
                    "--no-ledger",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[WEB REHEARSAL READY]", res.stdout)
            self.assertIn("[PACING CHECK]", res.stdout)
            html_txt = out_web.read_text(encoding="utf-8")
            self.assertIn("BroadcastChannel", html_txt)
            self.assertIn("开场三十秒快速破题。", html_txt)
            self.assertIn("重点讲解 12.5% 主效应与 0.04 误差边界。", html_txt)
            self.assertNotIn("https://cdn.", html_txt, "Offline rehearsal deck must have zero CDN dependencies")

    def test_v80_direction_b_native_editability_exact_grid_bounds_and_zero_ai_slop(self) -> None:
        """v8.0.0 Direction B: structural slides compile to 100% native editable shapes + OOXML arrows (pics==0), exact [0.67..12.67in] bounds, readable >=12pt real fonts, and Gate H5-H8 blocks dead bitmaps/bleed."""
        import subprocess
        import zipfile
        import html_to_pptx
        from pptx import Presentation

        if not html_to_pptx.playwright_html_available():
            self.skipTest("Playwright Chrome not available")

        spec = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "short_title": "Direction B Native Editability Verification",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Working Paper Seminar",
                    "title": "Direction B Structural Precision Test",
                    "subtitle": "Native Editable Research Report Modules On Pure White Canvas",
                    "meta_phrases": ["Research Author", "Department Of Economics"],
                    "meta_phrase": "December 2026",
                },
                {
                    "layout": "research_report_synthesis",
                    "title": "Argument Synthesis: Two Distinct Verification Regimes",
                    "lead_bullets": [
                        {"lead_in": "Core Claim", "text": "Lookup citations and physical measurements impose asymmetric verification costs."}
                    ],
                    "zones": [
                        {
                            "header": "Citation Anchors",
                            "subhead": "Lookup",
                            "bullets": [{"lead_in": "Registry Check", "text": "Readers verify external certificate titles directly in public registries."}],
                        },
                        {
                            "header": "Measurement Anchors",
                            "subhead": "Recompute",
                            "focal": True,
                            "bullets": [{"lead_in": "Physical Audit", "text": "Auditors must reconcile denominators, units, and reporting boundaries."}],
                        },
                    ],
                    "bottom_takeaway": "Asymmetric verification costs separate certification citations from discharge measurements.",
                    "source": "Source: Synthetic Verification Deck.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Methodology: Three-Stage Native Process Pipeline",
                    "chart_spec": {
                        "type": "editorial_process",
                        "steps": [
                            {"code": "01", "phase": "Extract", "title": "Corpus Screening", "detail": "Extract candidate sentences from filings.", "output": "N = 344,440"},
                            {"code": "02", "phase": "Classify", "title": "GBDT Scoring", "detail": "Score embeddings with firm grouping.", "output": "AUC: 0.9941"},
                            {"code": "03", "phase": "Validate", "title": "Final Taxonomy", "detail": "Separate citations from measurements.", "output": "Share: 1.47%", "focal": True},
                        ],
                        "summary_arrow": "All Stages Compile To Native Editable Shapes And Native OOXML Arrows",
                    },
                    "source": "Source: Synthetic Pipeline Spec.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Mechanism: Converging Institutional Drivers",
                    "chart_spec": {
                        "type": "editorial_hub",
                        "direction": "converge",
                        "hub": {"code": "SYNTHESIS", "title": "Dual Verification Split", "detail": "Mandatory monitoring drives measurement reporting."},
                        "branches": [
                            {"code": "01", "title": "Statutory Mandate", "metric": "2014 Law", "detail": "Compels key pollutant emitters to disclose physical data."},
                            {"code": "02", "title": "Certification Audit", "metric": "+0.514***", "detail": "Third-party certification drives named-certificate citations.", "focal": True},
                        ],
                    },
                    "source": "Source: Synthetic Hub Spec.",
                },
            ],
        }

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "dir_b.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "dir_b.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--no-ledger"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)

            prs = Presentation(str(out_pptx))
            self.assertAlmostEqual(prs.slide_width / 914400.0, 13.3333, places=2)
            self.assertAlmostEqual(prs.slide_height / 914400.0, 7.5000, places=2)
            self.assertEqual(len(prs.slides), 4)

            for s_idx, sl in enumerate(prs.slides, start=1):
                pics = [sh for sh in sl.shapes if sh.shape_type == 13]
                self.assertEqual(len(pics), 0, f"Slide {s_idx} must be 100% native editable (pics == 0), got {len(pics)}")
                for sh in sl.shapes:
                    l_in = sh.left / 914400.0
                    r_in = (sh.left + sh.width) / 914400.0
                    self.assertGreaterEqual(l_in, 0.60, f"Slide {s_idx} left bleed: {l_in:.2f} in")
                    self.assertLessEqual(r_in, 12.72, f"Slide {s_idx} right bleed past C12: {r_in:.2f} in")
                    if sh.has_text_frame and (sh.top / 914400.0) < 6.95:
                        for par in sh.text_frame.paragraphs:
                            for rn in par.runs:
                                if rn.text.strip() and rn.font.size is not None:
                                    self.assertGreaterEqual(rn.font.size.pt, 12.0, f"Slide {s_idx} micro-text {rn.font.size.pt}pt in '{rn.text}'")

            # Verify native OOXML connector triangle arrowheads exist on process & hub slides (slides 3 & 4)
            with zipfile.ZipFile(out_pptx, "r") as zf:
                s3_xml = zf.read("ppt/slides/slide3.xml")
                s4_xml = zf.read("ppt/slides/slide4.xml")
                self.assertIn(b'tailEnd type="triangle"', s3_xml)
                self.assertIn(b'tailEnd type="triangle"', s4_xml)

            # Verify Gate H7 + H8 catch adversarial micro-text & whole-slide dead bitmap in raw HTML compilation!
            bad_html = td_path / "bad_bitmap.html"
            bad_html.write_text(
                """<!DOCTYPE html><html><body data-palette="oxford_editorial">
                <section class="slide" style="width:1280px;height:720px;position:relative;background:#FFFFFF;">
                  <div style="position:absolute;left:64px;top:48px;width:1152px;font-size:38px;color:#162B49;">Bad Whole-Slide Bitmap</div>
                  <svg style="position:absolute;left:64px;top:125px;width:1152px;height:520px;" viewBox="0 0 1152 520">
                    <rect x="0" y="0" width="1152" height="520" fill="#FFFFFF" stroke="#162B49"/>
                  </svg>
                </section></body></html>""",
                encoding="utf-8",
            )
            with self.assertRaises(RuntimeError) as ctx:
                html_to_pptx.compile_html_to_pptx(bad_html, td_path / "bad.pptx", palette_name="oxford_editorial", strict_audit=True)
            self.assertIn("R03-HTML-DEAD-BITMAP", str(ctx.exception))

    def test_v81_editorial_illustrations_and_builtin_schematics(self) -> None:
        """v8.1.0: All 12 built-in flat editorial vector schematics render cleanly and embed inside native Direction B modules alongside custom pure-white illustrations."""
        import subprocess
        import html_to_pptx
        import svg_factory
        from PIL import Image, ImageDraw
        from pptx import Presentation

        vs = design_tokens.get_visual_system("oxford_editorial", "editorial_serif_sans")
        self.assertGreaterEqual(len(svg_factory.EDITORIAL_SCHEMATIC_KINDS), 12)
        for kind in sorted(svg_factory.EDITORIAL_SCHEMATIC_KINDS):
            svg = svg_factory.svg_editorial_schematic(kind, vs, w=240, h=120)
            self.assertIn('data-genuine-figure="1"', svg)
            self.assertNotIn("linearGradient", svg)
            self.assertNotIn("feDropShadow", svg)

        if not html_to_pptx.playwright_html_available():
            self.skipTest("Playwright Chrome not available")

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            # Create a crisp synthetic pen-and-ink line-art JPEG with slight off-white 248 haze to verify pure-white snapping
            illus_p = td_path / "line_art.jpg"
            im = Image.new("RGB", (600, 360), (249, 249, 250))
            dr = ImageDraw.Draw(im)
            dr.rectangle([80, 60, 520, 300], outline=(22, 43, 73), width=6)
            dr.ellipse([240, 120, 360, 240], outline=(184, 58, 45), width=6)
            im.save(illus_p, format="JPEG", quality=92)

            spec = {
                "mode": "paper_seminar",
                "palette": "classic_academic",
                "font_pairing": "editorial_serif_sans",
                "short_title": "Illustrated Direction B Test",
                "slides": [
                    {
                        "layout": "cover_editorial",
                        "kicker": "Working Paper Seminar",
                        "title": "Illustrated Editorial Direction B Deck",
                        "subtitle": "Flat Architectural Line Art Inside Native Editable Modules",
                        "schematic": "cover_lookup_recompute",
                        "meta_phrases": ["Research Author", "Economics Department"],
                        "meta_phrase": "December 2026",
                    },
                    {
                        "layout": "research_report_synthesis",
                        "title": "Contrast: Bespoke Line Art And Built-In Schematics",
                        "lead_bullets": [
                            {"lead_in": "Visual Anchor", "text": "Each framed module pairs crisp line art with concise native text."}
                        ],
                        "zones": [
                            {
                                "header": "Custom Illustration",
                                "subhead": "Pure White Snap",
                                "figure_path": "line_art.jpg",
                                "bullets": [{"lead_in": "Clean Blend", "text": "Near-white JPEG haze snaps cleanly to pure white."}],
                            },
                            {
                                "header": "Built-In Schematic",
                                "subhead": "Zero API",
                                "focal": True,
                                "schematic": "physical_recompute",
                                "bullets": [{"lead_in": "Palette Lock", "text": "Vector schematic locks automatically to the active palette."}],
                            },
                        ],
                        "bottom_takeaway": "Editorial illustrations strengthen visual storytelling without sacrificing native PowerPoint editability.",
                        "source": "Source: Synthetic Verification Deck.",
                    },
                    {
                        "layout": "empirical_figure_dominant",
                        "title": "Workflow: Illustrated Three-Stage Pipeline",
                        "chart_spec": {
                            "type": "editorial_process",
                            "steps": [
                                {"code": "01", "phase": "Screen", "title": "Corpus Filter", "schematic": "corpus_docs", "detail": "Extract candidate sentences.", "output": "N = 344,440"},
                                {"code": "02", "phase": "Model", "title": "GBDT Tree", "schematic": "ml_tree_embed", "detail": "Score sentence embeddings.", "output": "AUC: 0.9941"},
                                {"code": "03", "phase": "Split", "title": "Final Share", "schematic": "taxonomy_split", "detail": "Isolate physical measurements.", "output": "1.47%", "focal": True},
                            ],
                        },
                        "source": "Source: Synthetic Pipeline Spec.",
                    },
                ],
            }
            sp = td_path / "illus.json"
            sp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "illus.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--no-ledger"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            prs = Presentation(str(out_pptx))
            self.assertEqual(len(prs.slides), 3)
            # Every slide has commanding editorial illustrations (enforcing v8.2 minimum size floors!) + native editable body textboxes within C1..C12 bounds
            s1_pics = [sh for sh in prs.slides[0].shapes if sh.shape_type == 13]
            s2_pics = [sh for sh in prs.slides[1].shapes if sh.shape_type == 13]
            s3_pics = [sh for sh in prs.slides[2].shapes if sh.shape_type == 13]
            self.assertEqual(len(s1_pics), 1)
            self.assertEqual(len(s2_pics), 2)
            self.assertEqual(len(s3_pics), 3)
            self.assertGreaterEqual(s1_pics[0].height / 914400.0, 5.0, "Cover editorial plate must be commanding (>= 5.0 in tall)")
            for pic in s2_pics:
                self.assertGreaterEqual(pic.height / 914400.0, 1.55, "Contrast module illustration must be >= 1.55 in tall")
            for pic in s3_pics:
                self.assertGreaterEqual(pic.height / 914400.0, 1.40, "Process stage schematic must be >= 1.40 in tall")
            for s_i, sl in enumerate(prs.slides, 1):
                self.assertGreaterEqual(sum(1 for sh in sl.shapes if sh.has_text_frame and sh.text_frame.text.strip()), 4, f"Slide {s_i} missing native editable textboxes")
                for sh in sl.shapes:
                    self.assertLessEqual((sh.left + sh.width) / 914400.0, 12.72)

    def test_v90_pure_python_compositional_illustration_engine(self) -> None:
        """v9.0.0: Universal-LLM pure-Python pen-and-ink illustration engine (6 scenes x 28 motifs, ZERO external image APIs, strict Gate-1 validation, commanding v8.2 size floors)."""
        import subprocess
        import html_to_pptx
        import illustration_engine
        from pptx import Presentation

        # 1. All 6 pen-and-ink + 6 generative art scenes (12 total) & all 28 motifs render valid, zero-text, zero-gradient, zero-shadow palette-locked SVGs
        self.assertEqual(len(illustration_engine.PEN_AND_INK_SCENES), 6)
        self.assertEqual(len(illustration_engine.VALID_SCENES), 12)
        self.assertEqual(len(illustration_engine.VALID_MOTIFS), 28)
        vs = design_tokens.get_visual_system("oxford_editorial", "editorial_serif_sans")

        for sc in sorted(illustration_engine.VALID_SCENES):
            svg = illustration_engine.render_illustration_spec({"scene": sc}, vs, w=460, h=180)
            self.assertIn('data-genuine-figure="1"', svg)
            self.assertIn('max-width:100%', svg)
            self.assertNotIn("<text", svg, f"Scene {sc} must contain ZERO embedded text")
            self.assertNotIn("linearGradient", svg)
            self.assertNotIn("feDropShadow", svg)

        for motif in sorted(illustration_engine.VALID_MOTIFS):
            svg = illustration_engine.render_illustration_spec({"scene": "stage_vignette", "motif": motif, "focal": True}, vs, w=224, h=148)
            self.assertIn('data-genuine-figure="1"', svg)
            self.assertNotIn("<text", svg, f"Motif {motif} must contain ZERO embedded text")
            self.assertNotIn("linearGradient", svg)
            self.assertNotIn("feDropShadow", svg)

        # 2. Adversarial Gate-1 validation rejects unknown scene, unknown motif, and banned slop keys (text/color/gradient)
        bad_spec = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "title": "Invalid Illustration Spec Audit",
                    "illustration_spec": {
                        "scene": "magic_3d_scene",
                        "top_motif": "fake_unicorn_icon",
                        "text": "Should Never Be Allowed Inside Art",
                        "color": "#FF00FF",
                    },
                }
            ],
        }
        v_rep = validate_deck_spec.validate_deck_spec(bad_spec)
        self.assertFalse(v_rep.passed)
        codes = {i.code for i in v_rep.issues}
        self.assertIn("SCHEMA-ILLUSTRATION-SCENE", codes)
        self.assertIn("SCHEMA-ILLUSTRATION-MOTIF", codes)
        self.assertIn("SCHEMA-ILLUSTRATION-KEY", codes)

        # 3. CLI --list works cleanly with zero external dependencies
        res_list = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "illustration_engine.py"), "--list"],
            capture_output=True, text=True,
        )
        self.assertEqual(res_list.returncode, 0, res_list.stderr)
        self.assertIn("cover_duet", res_list.stdout)
        self.assertIn("balance_scale", res_list.stdout)
        self.assertIn("factory_stack", res_list.stdout)

        if not html_to_pptx.playwright_html_available():
            self.skipTest("Playwright Chrome not available")

        # 4. End-to-end ZERO-external-image 4-slide deck compiles cleanly with exact 12x8 bounds & v8.2 size floors
        pure_spec = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "short_title": "Pure Python Zero API Illustrations",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Working Paper Seminar",
                    "title": "Zero-API Pure-Python Pen-And-Ink Deck",
                    "subtitle": "Compositional Editorial Illustrations Without External Image Models",
                    "illustration_spec": {
                        "scene": "cover_duet",
                        "top_motif": "document_book",
                        "top_companion": "magnifier",
                        "bottom_motif": "factory_stack",
                        "bottom_companion": "dial_gauge",
                        "bottom_secondary": "balance_pan_tool",
                    },
                    "meta_phrases": ["Research Author", "Department Of Economics"],
                    "meta_phrase": "December 2026",
                },
                {
                    "layout": "research_report_synthesis",
                    "title": "Contrast: Composed Split-Flow And Trio-Chain Plates",
                    "lead_bullets": [
                        {"lead_in": "Universal Grammar", "text": "Any text-only model composes domain illustrations from declarative JSON keys."}
                    ],
                    "zones": [
                        {
                            "header": "Registry Path",
                            "subhead": "Split Flow",
                            "illustration_spec": {
                                "scene": "split_flow",
                                "left_motif": "report_page",
                                "connector": "dotted_line",
                                "right_motif": "archive_folder",
                            },
                            "bullets": [{"lead_in": "Deterministic", "text": "Zero raw SVG coordinates or external image API calls."}],
                        },
                        {
                            "header": "Physical Path",
                            "subhead": "Trio Chain",
                            "focal": True,
                            "illustration_spec": {
                                "scene": "trio_chain",
                                "nodes": [{"motif": "factory_stack"}, {"motif": "dial_gauge", "focal": True}, {"motif": "balance_pan_tool"}],
                                "connector": "dotted_line",
                            },
                            "bullets": [{"lead_in": "Palette Locked", "text": "Pen hatching and focal accent derive strictly from the active palette."}],
                        },
                    ],
                    "bottom_takeaway": "Hypothesis: Pure-Python compositional scenes deliver consistent visual authority across every model tier.",
                    "source": "Source: Pure-Python Illustration Engine Verification.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Pipeline: Three-Stage Pure-Python Vignettes",
                    "chart_spec": {
                        "type": "editorial_process",
                        "steps": [
                            {"code": "01", "phase": "Screen", "title": "Corpus Extraction", "illustration_spec": {"scene": "stage_vignette", "motif": "corpus_stack_funnel", "focal": True}, "detail": "Extract candidate disclosure sentences.", "output": "N = 344,440"},
                            {"code": "02", "phase": "Classify", "title": "Embedding Tree", "illustration_spec": {"scene": "stage_vignette", "motif": "embedding_tree", "focal": True}, "detail": "Score sentence embeddings via GBDT.", "output": "AUC: 0.9941"},
                            {"code": "03", "phase": "Calibrate", "title": "Conservative Sieve", "illustration_spec": {"scene": "stage_vignette", "motif": "calibrated_sieve", "focal": True}, "detail": "Isolate unit-consistent measurements.", "output": "1.47%", "focal": True},
                        ],
                    },
                    "source": "Source: Pure-Python Pipeline Verification.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Mechanism: Pure-Python Analytical Balance Hub",
                    "chart_spec": {
                        "type": "editorial_hub",
                        "direction": "converge",
                        "hub": {
                            "code": "SYNTHESIS",
                            "title": "Asymmetric Equilibrium",
                            "illustration_spec": {
                                "scene": "balance_scale",
                                "left_motif": "certificate_seal",
                                "right_motif": "factory_stack",
                                "tilt": "right_heavier",
                            },
                            "detail": "Mandatory discharge oversight drives physical measurement while voluntary registries expand citations.",
                        },
                        "branches": [
                            {"code": "01", "title": "Statutory Law", "metric": "Mandatory", "detail": "Requires facility-level discharge monitoring."},
                            {"code": "02", "title": "Public Registry", "metric": "+0.514***", "detail": "Lowers verification cost for named awards.", "focal": True},
                        ],
                    },
                    "source": "Source: Pure-Python Hub Verification.",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "pure_v90.json"
            sp.write_text(json.dumps(pure_spec, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "pure_v90.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--no-ledger"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)

            prs = Presentation(str(out_pptx))
            self.assertEqual(len(prs.slides), 4)
            s1_pics = [sh for sh in prs.slides[0].shapes if sh.shape_type == 13]
            s2_pics = [sh for sh in prs.slides[1].shapes if sh.shape_type == 13]
            s3_pics = [sh for sh in prs.slides[2].shapes if sh.shape_type == 13]
            s4_pics = [sh for sh in prs.slides[3].shapes if sh.shape_type == 13]
            self.assertEqual(len(s1_pics), 1)
            self.assertEqual(len(s2_pics), 2)
            self.assertEqual(len(s3_pics), 3)
            self.assertEqual(len(s4_pics), 1)
            self.assertGreaterEqual(s1_pics[0].height / 914400.0, 5.0)
            for pic in s2_pics:
                self.assertGreaterEqual(pic.height / 914400.0, 1.50)
            for pic in s3_pics:
                self.assertGreaterEqual(pic.height / 914400.0, 1.40)
            self.assertGreaterEqual(s4_pics[0].height / 914400.0, 2.05)
            for s_i, sl in enumerate(prs.slides, 1):
                for sh in sl.shapes:
                    self.assertGreaterEqual(sh.left / 914400.0, 0.60, f"Slide {s_i} left bleed")
                    self.assertLessEqual((sh.left + sh.width) / 914400.0, 12.72, f"Slide {s_i} right bleed")

    def test_v91_generative_art_and_fmcg_kinetic_styles(self) -> None:
        """v9.1.0: All 4 non-clipart generative art styles (bauhaus_gallery, fmcg_pop_kinetic, editorial_risograph, topo_guilloche) x 6 poster scenes render single-palette zero-text SVGs and compile end-to-end via --art-style."""
        import subprocess
        import generative_art_engine
        import html_to_pptx
        import illustration_engine
        from pptx import Presentation

        self.assertEqual(
            generative_art_engine.GENERATIVE_ART_STYLES,
            {"bauhaus_gallery", "fmcg_pop_kinetic", "editorial_risograph", "topo_guilloche"},
        )
        self.assertEqual(len(generative_art_engine.GENERATIVE_ART_SCENES), 6)
        vs = design_tokens.get_visual_system("oxford_editorial", "editorial_serif_sans")

        # 1. Every style x every scene (plus stages 1..4) renders crisp, unique-clipId, zero-text, zero-gradient, zero-shadow SVGs
        clip_ids = set()
        for style in sorted(generative_art_engine.GENERATIVE_ART_STYLES):
            for sc in sorted(generative_art_engine.GENERATIVE_ART_SCENES):
                specs = [{"scene": sc, "art_style": style, "stage": st_n} for st_n in (1, 2, 3, 4)] if sc == "stage_series" else [{"scene": sc, "art_style": style}]
                for sp_i in specs:
                    svg = illustration_engine.render_illustration_spec(sp_i, vs, w=460, h=180)
                    self.assertIn('data-genuine-figure="1"', svg)
                    self.assertNotIn("<text", svg)
                    self.assertNotIn("linearGradient", svg)
                    self.assertNotIn("feDropShadow", svg)
                    import re as _re
                    m = _re.search(r'clipPath id="(ga_clip_\d+)"', svg)
                    self.assertIsNotNone(m, f"Missing unique clipPath id in {style}/{sc}")
                    self.assertNotIn(m.group(1), clip_ids, "Duplicate clipPath id across inline SVGs")
                    clip_ids.add(m.group(1))

        # 2. Gate-1 validation rejects invalid top-level art_style and invalid stage
        bad_art = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "art_style": "neon_cyberpunk_slop",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "title": "Bad Art Style Check",
                    "illustration_spec": {"scene": "stage_series", "stage": 9},
                }
            ],
        }
        v_rep = validate_deck_spec.validate_deck_spec(bad_art)
        self.assertFalse(v_rep.passed)
        codes = {i.code for i in v_rep.issues}
        self.assertIn("SCHEMA-ENUM", codes)
        self.assertIn("SCHEMA-ILLUSTRATION-STAGE", codes)

        if not html_to_pptx.playwright_html_available():
            self.skipTest("Playwright Chrome not available")

        # 3. End-to-end compile with --art-style fmcg_pop_kinetic using declarative poster scenes
        art_deck = {
            "mode": "paper_seminar",
            "palette": "classic_academic",
            "font_pairing": "editorial_serif_sans",
            "art_style": "fmcg_pop_kinetic",
            "short_title": "FMCG Kinetic Editorial Test",
            "slides": [
                {
                    "layout": "cover_editorial",
                    "kicker": "Working Paper Seminar",
                    "title": "FMCG Kinetic Editorial Art Deck",
                    "subtitle": "Zero-API Procedural Halftone And Geometric Poster Art",
                    "illustration_spec": {"scene": "cover_poster"},
                    "meta_phrases": ["Research Author", "Department Of Economics"],
                    "meta_phrase": "December 2026",
                },
                {
                    "layout": "research_report_synthesis",
                    "title": "Contrast: Surface Order Versus Physical Tension",
                    "lead_bullets": [
                        {"lead_in": "Art Direction", "text": "Full-bleed halftone geometry replaces literal clipart icons."}
                    ],
                    "zones": [
                        {
                            "header": "Surface Order",
                            "subhead": "Lookup Path",
                            "illustration_spec": {"scene": "contrast_order"},
                            "bullets": [{"lead_in": "Low Friction", "text": "Ordered halftone grid conveys rapid registry indexing."}],
                        },
                        {
                            "header": "Physical Depth",
                            "subhead": "Recompute Path",
                            "focal": True,
                            "illustration_spec": {"scene": "contrast_tension"},
                            "bullets": [{"lead_in": "High Rigor", "text": "Sweeping halftone wave conveys physical measurement intensity."}],
                        },
                    ],
                    "bottom_takeaway": "Hypothesis: Distinct visual massing clarifies asymmetric verification regimes immediately.",
                    "source": "Source: Generative Editorial Art Verification.",
                },
                {
                    "layout": "empirical_figure_dominant",
                    "title": "Pipeline: Continuous Four-Stage Art Sequence",
                    "chart_spec": {
                        "type": "editorial_process",
                        "steps": [
                            {"code": "01", "phase": "Raw Field", "title": "Corpus Extraction", "illustration_spec": {"scene": "stage_series"}, "detail": "Screen candidate corpus.", "output": "N = 344,440"},
                            {"code": "02", "phase": "Partition", "title": "Boundary Split", "illustration_spec": {"scene": "stage_series"}, "detail": "Separate structured claims.", "output": "AUC: 0.9941"},
                            {"code": "03", "phase": "Gate", "title": "Schema Audit", "illustration_spec": {"scene": "stage_series"}, "detail": "Inspect borderline cases.", "output": "Band: 0.05-0.95"},
                            {"code": "04", "phase": "Core", "title": "Focal Share", "illustration_spec": {"scene": "stage_series"}, "detail": "Distill physical measurements.", "output": "1.47%", "focal": True},
                        ],
                    },
                    "source": "Source: Generative Stage Sequence Verification.",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            sp = td_path / "fmcg_v91.json"
            sp.write_text(json.dumps(art_deck, ensure_ascii=False), encoding="utf-8")
            out_pptx = td_path / "fmcg_v91.pptx"
            res = subprocess.run(
                [sys.executable, str(SCRIPTS_DIR / "run_strict_pipeline.py"), str(sp), "-o", str(out_pptx), "--art-style", "bauhaus_gallery", "--no-ledger"],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("[DELIVERY APPROVED]", res.stdout)
            prs = Presentation(str(out_pptx))
            self.assertEqual(len(prs.slides), 3)
            for s_i, sl in enumerate(prs.slides, 1):
                for sh in sl.shapes:
                    self.assertGreaterEqual(sh.left / 914400.0, 0.60, f"Slide {s_i} left bleed")
                    self.assertLessEqual((sh.left + sh.width) / 914400.0, 12.72, f"Slide {s_i} right bleed")

    @staticmethod
    def grid_ref_r1() -> float:
        return grid_engine.EditorialGrid().row_top(1)


if __name__ == "__main__":
    unittest.main()

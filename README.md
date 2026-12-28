# `academic-editorial-ppt` (`v2.9.0`)

**Swiss 12×8 Editorial Grid, Academic Humanizer & Hard-Constraint PPTX Skill (EN / ZH)**

A self-contained, WorkBuddy- and low-reasoning-LLM-safe agent skill for **building from scratch (Mode A)** and **redesigning existing `.pptx` decks (Mode B)** for academic seminars, thesis defenses, job market talks, grant pitches, project management reviews, and consulting strategy syntheses.

> 中文完整说明：[README_ZH.md](./README_ZH.md) ｜ 中文执行指南：[SKILL_ZH.md](./SKILL_ZH.md) ｜ English Entry: [SKILL.md](./SKILL.md) ｜ **16:9 Grid Blueprints (23 Layouts + 23 Charts + 6 Visual PNGs)**: [references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) & [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

## Core Architecture & Hard Constraints (Rules 01–06)

| Rule | Mandate | Automated Gatekeeper |
|---|---|---|
| **01** | **Open Typography, Zero Cards, Zero Headers/Footers & Zero Shadows** — Zero rounded rectangles, side-accent cards, repeated card grids, top headers/running footers (keep **ONLY** bottom-left `source`/`Note.` and bottom-right slide page number; `R01-HEADER-CHROME`), or shadows on any graphic or Office theme (`ppt/theme/theme*.xml` stripped; `R01-SHADOW` + `R01-THEME-SHADOW`). | `build_academic_deck.py` + `audit_pptx_design.py` (`R01`) |
| **02** | **Zero AI Slop, Title Underlines, KPI Stacks & Line Cages** — Zero gradients, glow, glassmorphism, decorative geometry, capsules, emojis, icon spam, horizontal rules beneath titles (`R02-TITLE-UNDERLINE`), `>= 3` stacked KPI dashboards (`R02-AI-KPI-STACK`), or `> 6` divider hairlines on non-diagram slides (`R02-LINE-CLUTTER`). | `validate_deck_spec.py` + `audit_pptx_design.py` (`R02`) |
| **03** | **True 2D X+Y Swiss Grid + R1-Centered Titles + R2 50% Content Start + 2-Gutter Split + Orphan Guard** — Locks modules to integer `(C1..C12, R1..R8)` & `R2/R4/R6` 50% rails, centers bold `26–29 pt` titles in `R1`, starts content at `R2` 50% with a 2-gutter (`0.40 in`) gap between `C8` and `C9`, bolds **`Source:`**/**`Note.`** prefixes on `#FFFFFF` pure-white default paper, enforces PwC envelope alignment (`R03-ENVELOPE-DRIFT`), catches orphan words (`R03-ORPHAN-LINE`), and checks overflow (`R03-TEXT-OVERFLOW`). | `grid_engine.py` + `audit_pptx_design.py` (`R03`) |
| **04** | **17 WCAG-Verified Palettes & `<= 2` Fonts** — 7 academic/consulting palettes (incl. `oxford_editorial`, `crimson_consulting`, `mauve_monograph`), 6 archival nature color cards (`backdrop_mode: "paper_grain"`), and 4 Impressionist tonal fashion cards (`70-25-5` + `chart_ramp`). | `design_tokens.py` + `backdrop_factory.py` (`R04`) |
| **05** | **23 Independent Narrative Layouts & 23 Charts** — 12 academic layouts, 5 native-vector PM layouts (Gantt, WBS, CPM, RACI, Stage-Gate), 6 multi-panel/architecture/consulting matrix layouts + 23 publication-grade charts (ABS 4* econometrics, think-cell, Venn, grid-locked `causal_loop_diagram`, and PwC Strategy& `harvey_ball_matrix`). | `build_academic_deck.py` + `chart_factory.py` (`R05`) |
| **06** | **Academic Neutrality, Anti-Metaphor & `ST-06` Clean Text** — Built-in 6-layer Academic Humanizer (EN+ZH), plain neutral section-signpost titles (`Introduction: ...`, `引言：...`), bans metaphors (`R06-METAPHOR`), arrows (`R06-ARROW`), prose slashes (`R06-SLASH`), dashes (`R06-DASH`), prose semicolons (`R06-SEMICOLON`), mid-sentence colons (`R06-PROSE-COLON`), and enforces leading zeros (`0.04`, `R06-LEADING-ZERO`). | `audit_slide_text.py` + `run_strict_pipeline.py` (`R06`) |

## Quick Start (WorkBuddy / Low-Token Safe)

```bash
# Install dependencies
pip install python-pptx Pillow matplotlib lxml numpy

# Mode A: Mandatory 5-gate strict pipeline (quarantines .pptx on ANY error/warning)
# Step 1 (optional for >= 8 slides): verify 3-slide style pilot first
python3 scripts/run_strict_pipeline.py examples/sample_academic_deck.json \
  -o /tmp/pilot3.pptx --pilot 3 --auto-fix --preview-dir /tmp/previews --grid-overlay

# Step 2: Build, audit, verify Data/Citation Manifest, and approve full deck
python3 scripts/run_strict_pipeline.py examples/sample_academic_deck.json \
  -o /tmp/academic_deck.pptx --auto-fix --preview-dir /tmp/previews --grid-overlay

# Mode B: Redesign an EXISTING .pptx (extracts media/text + 2D alignment & Storyline ADD/DELETE/MERGE/SPLIT/REORDER audit)
python3 scripts/ingest_pptx_for_redesign.py existing_draft.pptx --out-dir /tmp/redesign_audit --mode paper_seminar

# Regenerate all 6 visual 16:9 Swiss 12x8 grid blueprint PNGs (all 23 layouts)
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# Validate skill integrity & run full 19-test suite
python3 scripts/validate_skill.py
python3 -m unittest discover -s tests -v
```

## Included Showcase Specs (6 Verified Decks, 0 Errors / 0 Warnings)

- [examples/sample_academic_deck.json](./examples/sample_academic_deck.json) — 9-slide English Empirical Strategy Seminar (`oxford_editorial`)
- [examples/sample_chinese_academic_deck.json](./examples/sample_chinese_academic_deck.json) — 12-slide Chinese Academic + PM + think-cell + Multi-Panel Suite (`crimson_consulting`)
- [examples/sample_pm_and_thinkcell_deck.json](./examples/sample_pm_and_thinkcell_deck.json) — 10-slide Project Management & think-cell Suite (`oxford_editorial`)
- [examples/sample_consulting_grid_deck.json](./examples/sample_consulting_grid_deck.json) — 3-slide Consulting Strategy Matrix Swiss-Grid Suite (`mauve_monograph`)
- [examples/sample_color_card_abs4_deck.json](./examples/sample_color_card_abs4_deck.json) — 4-slide ABS 4* Econometrics + Archival Paper Grain (`lotus_nocturne`)
- [examples/sample_fashion_tonal_deck.json](./examples/sample_fashion_tonal_deck.json) — 4-slide Quiet-Luxury `70-25-5` Monochromatic Tonal Deck (`normandy_periwinkle`)

## Attribution

The Layer 1–6 academic prose humanization methodology in [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md) and [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) adapts and builds upon [academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) (MIT License) and [blader/humanizer](https://github.com/blader/humanizer) (MIT License).

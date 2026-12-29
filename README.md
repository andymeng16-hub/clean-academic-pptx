# `clean-academic-pptx`

**Anti-AI-Slop 12×8 Grid PPTX Generator & Redesign Skill for Academic Talks, Thesis/Grant Defenses & Research Reports (EN / ZH)**

[![License: MIT](https://img.shields.io/badge/License-MIT-162B49.svg)](./LICENSE)
[![Version](https://img.shields.io/badge/Version-5.0.0-B83A2D.svg)](./SKILL.md)
[![Grid](https://img.shields.io/badge/Grid-12x8%202D%20Layout-205C6C.svg)](./references/grid_layout_and_chart_blueprints.md)

> **中文完整说明**: [README_ZH.md](./README_ZH.md) ｜ **English Skill Entry**: [SKILL.md](./SKILL.md) ｜ **中文执行指南**: [SKILL_ZH.md](./SKILL_ZH.md) ｜ **AI Contribution Record**: [AI_CONTRIBUTION.md](./AI_CONTRIBUTION.md) ｜ **Full Legal Disclaimer**: [DISCLAIMER.md](./DISCLAIMER.md)

---

## Open-Source Legal Disclaimer & Acceptance Notice

> [!IMPORTANT]
> **ACCEPTANCE BY USE**: **By downloading, cloning, installing, running, or using any part of this repository or its outputs, you acknowledge that you have read and unconditionally agreed to the [MIT License](./LICENSE) and the full bilingual legal & academic compliance terms in [DISCLAIMER.md](./DISCLAIMER.md). If you do not agree to any term, immediately cease use and delete all local copies.**

1. **Provided "AS IS" (MIT License)**: To the maximum extent permitted by applicable law, all code, blueprints, schemas, and documentation are released under the [MIT License](./LICENSE) **without warranty of any kind** (express, implied, or statutory). Authors and maintainers assume no liability for presentation outcomes, rejected manuscripts, failed defenses, declined grants, cross-platform font/rendering discrepancies across different operating systems or presentation software, or commercial disputes (subject to mandatory statutory non-excludable liability carve-outs).
2. **Strictly a Technical Layout & Editorial Aid**: This repository provides deterministic grid-layout and surface prose-checking utilities only. Users retain **sole and full responsibility** for empirical validity, statistical accuracy, citations, originality, third-party copyright clearance, and full compliance with institutional, conference, funder, or publisher AI-disclosure policies.
3. **Mandatory Human Verification of Data & Citations**: Automated checks cannot verify external factual truth. Users must manually verify every number, p-value, regression result, reference, and `[AUTHOR INPUT NEEDED]` marker against primary datasets and published sources prior to submission or presentation.
4. **No Third-Party Affiliation or Endorsement**: Any descriptive references to general typographic traditions, academic formatting conventions, chart types, presentation platforms, operating systems, AI models, or agent tools are strictly educational and explanatory. All third-party trademarks belong to their respective owners; this project has **no affiliation with, sponsorship from, or endorsement by** any third party.
5. **Local Execution & Data Privacy**: Bundled Python scripts execute strictly locally with zero telemetry. When invoking this repository via an external cloud AI model or agent service, users bear sole responsibility for sanitizing NDA-protected client files, unpublished manuscripts, or personal data prior to transmission.
6. **Free Open-Source Default Fonts & Commercial Font Licensing**: Built-in pairings default strictly to **free, commercially permitted SIL OFL 1.1 open-source fonts** (zero bundled font binaries). If a user's OS falls back to pre-installed fonts or the user specifies custom/third-party fonts, **commercial font licensing and copyright compliance are 100% the user's sole responsibility—authors assume zero liability**.

---

`clean-academic-pptx` is a self-contained, deterministic Python + Agent Skill toolkit for **building from scratch (Mode A)** and **redesigning existing `.pptx` decks (Mode B)** for academic seminars, thesis defenses, job-market talks, grant proposals, project management reviews, and executive strategy briefings.

Instead of letting an LLM improvise raw `python-pptx` coordinates—producing rounded cards, drop shadows, title underlines, clipped text, and "AI slop" prose—the skill restricts the model to authoring a strict declarative `deck.json` and enforces a **5-gate Python quarantine pipeline (`run_strict_pipeline.py`)** that blocks delivery until every layout, typography, grid, and linguistic rule passes with **0 errors and 0 warnings**.

---

## Layout for a prepared talk

`clean-academic-pptx` works best when you already have an outline, draft or existing presentation. Supply the intended slide order, wording to preserve, and source charts or data. Identify which slides may change. Use the skill for grid alignment, typography, evidence placement and layout checks.

If you start with just a topic, paper or dataset, establish the research question and speaking sequence before laying out slides. A successful build confirms the program's checks. Review the argument, source interpretation and transitions separately.

For redesign, you can specify a narrow scope such as preserving slide order, titles, values and sources while adjusting alignment, type and chart-to-text proportions. Include the backing workbook when the chart data must remain editable.

## Visual 16:9 12×8 Grid Blueprints

Every slide zone (`Title`, `Figure/Chart/CLD`, `Booktabs Table`, `Beamer Text / Side Blocks`, `KPI / Section Headers`, `Open Whitespace Voids`, **`2g = 0.40 in` split channel**, **`R2.5` half-row content start**, bold **`Source:`** prefix, and bottom-right page number) is explicitly locked onto a 16:9 `12×8` raster grid on pure **`#FFFFFF`** default paper.

### Guide 01 — 16:9 Slide Grid Layout & Side-Rail Typography Specification
![16:9 Slide Grid Layout And Side-Rail Typography Specification](./assets/grid_blueprints/blueprint_slide_grid_spec.png)

### Guide 02 — 16:9 Slide Page Geometric Layout Guide
![16:9 Slide Page Geometric Layout Guide](./assets/grid_blueprints/blueprint_page_geometry.png)

### Guide 03 — Chart & Diagram Geometric Drafting Guide
![Chart And Diagram Geometric Drafting Guide](./assets/grid_blueprints/blueprint_chart_geometry.png)

- **Hero Slide Blueprints & Full 28-Layout Visual Atlas (6 More Sheets)**:
  - [Hero Figure Split (`empirical_figure_dominant`)](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [Hero Booktabs Table + Side Metrics (`booktabs_table_spread`)](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [Sheet 1 / 4 — Academic Core Layouts (01–06)](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png)
  - [Sheet 2 / 4 — Academic Analytical Layouts (07–12)](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png)
  - [Sheet 3 / 4 — Project Management Native Vectors (13–17) + Spec Card](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png)
  - [Sheet 4 / 4 — Multi-Panel, Research-Report & Compound Data-Viz Layouts (18–28)](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **Complete Coordinate & Chart Drafting Bible**: [references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ **Machine-Readable JSON Registry**: [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## Core Design Philosophy & 6 Automated Rules

| Rule | Strict Design Mandate | Automated Enforcement |
|---|---|---|
| **01 — Open Typography & Clean Chrome** | Pure `#FFFFFF` default paper. Zero rounded cards, side-accent stripes, repeated card grids, top headers/running footers (keeps **ONLY** bottom-left bold **`Source:`**/**`Note.`** and bottom-right page number; `R01-HEADER-CHROME`), and **zero shadows** on any shape, picture, connector, or Office XML theme (`ppt/theme/theme*.xml` stripped; `R01-SHADOW` + `R01-THEME-SHADOW`). | `build_academic_deck.py` + `audit_pptx_design.py` |
| **02 — Zero AI Slop, Title Lines & KPI Stacks** | Zero gradients, glow, glassmorphism, decorative geometry, pill tags, emojis, icon spam, horizontal title underlines (`R02-TITLE-UNDERLINE`), `>= 3` stacked KPI dashboards (`R02-AI-KPI-STACK`), or `> 6` divider hairlines on non-diagram slides (`R02-LINE-CLUTTER`). | `validate_deck_spec.py` + `audit_pptx_design.py` |
| **03 — True 2D X+Y Grid, Image DPI & Orphan Guard** | Locks all blocks horizontally (`C1..C12`) and vertically (`R1..R8`), centers commanding 1-line display titles (`28.0–32.0 pt`) in `R1`, starts content at `R2.5` (`1.6344 in`) with a **`2g = 0.40 in`** breathing channel between `C8` exhibits and `C9` rails, supports side-rail subheadings (`18.0 pt` heading / `12.5 pt` accent subheading / `15.0 pt` body), enforces projection legibility (`R03-MIN-FONT`), envelope alignment (`R03-ENVELOPE-DRIFT`), raster upscaling guard (`R03-IMAGE-UPSCALE < 110 DPI`), orphan detection (`R03-ORPHAN-LINE`), and overflow detection (`R03-TEXT-OVERFLOW`). | `grid_engine.py` + `audit_pptx_design.py` |
| **04 — Strict Single-Palette Tonal Ladder & Accessibility** | Strictly 1 Primary (plus palette-derived neutral tonal ladder) + 1 Focal Accent + Neutrals (`v5.0.1` purged multi-hue rainbow entity colors; linked multi-series charts differentiate peers via Primary tonal steps + single Focal Accent + `solid / dashed / bold Accent / dotted` line styles) and `<= 2` font families across **19 WCAG-checked palettes** (incl. `editorial_monograph` & `grant_cobalt_crimson`) and **7 free SIL OFL 1.1 EN/CJK font pairings** (incl. `cjk_modern_sans`); automatically embeds OOXML screen-reader **Alt Text** (`R04-ALT-TEXT`) and supports opt-in Mayer/Kosslyn **`progressive_reveal`** + **`dim_after_reveal`**. | `design_tokens.py` + `html_to_pptx.py` + `build_academic_deck.py` |
| **05 — Tri-Track HTML+SVG-to-PPTX Engine, 28 Layouts & 32 Charts/SVGs** | Bans content-slide subtitles (`R05-CONTENT-SUBTITLE`) and consecutive duplicate layouts (`R05-CONSECUTIVE-DUP`). **Tri-Track Architecture (`v5.0.0`)**: **Track A** compiles bespoke 16:9 HTML + inline SVG directly via Playwright Chrome into 100% native editable `.pptx` (`html_to_pptx.py --palette <id> --strict` with single-palette CSS+SVG color lock `R04-HTML-COLOR-DRIFT`, DOM overflow & CSS slop audit); **Track B (WorkBuddy-Safe Default)** compiles whitelisted `deck.json` into Single-Palette Editorial HTML + Parametric SVG (`deck_to_html.py` + `svg_factory.py`: architectural cover plate, 3-stage Bézier Sankey, thin-ring donut, geometric corridor map, smooth waves, hanging bars, circular node-links) -> Playwright -> Native Editable `.pptx`; **Track C** keeps the pure-Python/Matplotlib zero-browser fallback intact across all **28 layouts** & **32 charts**. | `html_to_pptx.py` + `deck_to_html.py` + `svg_factory.py` + `build_academic_deck.py` |
| **06 — Deep Narrative Logic, Humanized Voice & Clean Punctuation** | **Phase 0 Pre-Slide Thinking Protocol** ([narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md)) guides LLMs through a skeptic-reviewer question chain, explicit bottleneck framing, evidence-topology mapping, and per-slide `narrative_brief` reasoning before JSON authoring; mechanically blocks title-to-conclusion parroting (`R06-ECHO-CHAMBER`) and empty textbook flowchart labels (`R06-GENERIC-NODE`), alongside the 6-layer Academic Humanizer (EN + ZH), anti-metaphor guard (`R06-METAPHOR`), strict binary text form, leading zeros (`0.04`), and `ST-06` punctuation. | `audit_slide_text.py` + `validate_deck_spec.py` + `run_strict_pipeline.py` |

---

## Installation & Quick Start

### 1. Install Python Dependencies (Python 3.9+)

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git
cd clean-academic-pptx
pip install python-pptx Pillow matplotlib lxml numpy
```

### 2. Install as an Agent Skill (Antigravity / WorkBuddy / Claude Code / Codex)

Clone the repository directly into your agent platform's global skills directory (for example, `~/.gemini/config/skills/clean-academic-pptx` for Antigravity, or your WorkBuddy / IDE skill directory):

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git \
  ~/.gemini/config/skills/clean-academic-pptx
```

### 3. Run the 5-Gate Strict Pipeline (CLI)

Author a declarative `deck.json` following [`templates/deck_spec_schema.json`](./templates/deck_spec_schema.json) and [`templates/grid_blueprint_registry.json`](./templates/grid_blueprint_registry.json), then build and verify through the mandatory gatekeeper:

```bash
# Track B (WorkBuddy-Safe Default when Chrome + Playwright are available):
# Safe whitelisted deck.json -> Single-Palette Editorial HTML + Parametric SVG -> Playwright -> Native Editable .pptx
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --renderer auto --html-out /tmp/final_deck.html --auto-fix --preview-dir /tmp/previews

# Track A (Strong Vision Models Only): Compile bespoke 16:9 HTML + custom SVG directly to native editable .pptx
python3 scripts/html_to_pptx.py path/to/art_directed_deck.html \
  -o /tmp/final_deck.pptx --palette editorial_monograph --strict --audit-text --preview-dir /tmp/previews

# Track C (Zero-Browser Pure-Python fallback or 3-slide style pilot for long decks)
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/pilot3.pptx --renderer python --pilot 3 --auto-fix --preview-dir /tmp/previews --grid-overlay

# Mode B — Redesign an existing .pptx (strips old chrome, extracts media/text, diagnoses 2D alignment
# and produces Storyline ADD / DELETE / MERGE / SPLIT / REORDER recommendations first)
python3 scripts/ingest_pptx_for_redesign.py existing_draft.pptx \
  --out-dir /tmp/redesign_audit --mode paper_seminar

# Optional — De-AI-ify a glossy illustration into crisp flat editorial line art
python3 scripts/redraw_illustration_lineart.py glossy_input.png \
  -o redrawn_lineart.png --palette grant_cobalt_crimson

# Regenerate all 9 visual 16:9 slide grid & geometric layout blueprint PNGs
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# Validate repository integrity and run the full automated test suite (30 tests)
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

> **Quarantine Behavior**: If ANY gate reports an `ERROR` or `WARN`, `run_strict_pipeline.py` refuses to write `<output.pptx>` and outputs a numbered `REPAIR CHECKLIST` so fast or low-reasoning models can repair `deck.json` deterministically without shipping broken slides.

---

## Repository Structure

```text
clean-academic-pptx/
├── SKILL.md                               # Primary English agent skill contract
├── SKILL_ZH.md                            # Chinese agent skill contract (中文执行指南)
├── README.md / README_ZH.md               # Bilingual documentation
├── AI_CONTRIBUTION.md                     # Transparent record of problems solved & AI contributions
├── DISCLAIMER.md                          # Detailed bilingual open-source & academic disclaimer
├── LICENSE                                # MIT License + third-party attribution
├── assets/grid_blueprints/                # 9 pre-rendered 16:9 slide grid & geometric layout guides
├── templates/
│   ├── deck_spec_schema.json              # Strict declarative JSON schema for deck.json
│   └── grid_blueprint_registry.json       # Machine-readable coordinates for 28 layouts + 32 charts/SVGs
├── references/
│   ├── html_svg_art_direction.md          # Tri-Track HTML+SVG art direction, single-palette lock & critique loop
│   ├── narrative_logic_and_visual_thinking.md # Phase 0 LLM narrative, bottleneck & topology thinking guide
│   ├── grid_layout_and_chart_blueprints.md # Master blueprint bible (all 28 layouts + 32 charts/SVGs)
│   ├── editorial_grid_system.md           # 12x8 2D grid math & negative-space budgets
│   ├── layout_archetypes.md               # Narrative selection & slide rhythm guide
│   ├── visual_system_and_anti_slop.md     # Anti-slop rules, 5-Tier Box Grammar & WCAG typography
│   ├── color_cards_and_backdrops.md       # 19 WCAG palettes & paper-grain backdrops
│   ├── academic_humanizer_slides.md       # 6-layer academic prose humanization methodology
│   ├── beamer_and_data_typography.md      # Native Beamer bullets, Booktabs tables & ABS 4* Note.
│   ├── pm_and_thinkcell_diagrams.md       # PM native vectors & quantitative chart guide
│   └── redesign_and_storyline_protocol.md # Mode B existing .pptx alignment, storyline & 3-way de-AI
├── examples/
│   └── humanizer_slide_before_after.md    # Academic slide prose before/after editing reference
├── scripts/
│   ├── run_strict_pipeline.py             # Mandatory 5-gate Tri-Track orchestrator (--renderer auto|html|python)
│   ├── html_to_pptx.py                    # Playwright Chrome DOM -> 100% Native Editable PPTX compiler + strict gates
│   ├── deck_to_html.py                    # WorkBuddy-safe deck.json -> Single-Palette Editorial HTML+SVG compiler
│   ├── svg_factory.py                     # Parametric palette-locked editorial SVG illustrations & charts
│   ├── validate_deck_spec.py              # Strict key/enum whitelist & slot-budget validator
│   ├── audit_slide_text.py                # 6-layer Humanizer, anti-metaphor & ST-06 linter
│   ├── build_academic_deck.py             # Deterministic 28-layout pure-Python OOXML PPTX builder
│   ├── audit_pptx_design.py               # Post-build XML geometry, overflow & anti-slop auditor
│   ├── chart_factory.py                   # 32 publication-grade Matplotlib chart & fallback engines
│   ├── redraw_illustration_lineart.py     # Deterministic editorial line-art illustration redraw engine
│   ├── grid_engine.py                     # 12x8 2D grid coordinate & half-row rail solver
│   ├── design_tokens.py                   # 19 WCAG palettes & 7 SIL OFL 1.1 EN/CJK font pairings
│   ├── backdrop_factory.py                # Procedural paper-grain & tonal backdrop renderer
│   ├── ingest_pptx_for_redesign.py        # Mode B existing .pptx extractor & storyline auditor
│   ├── render_preview.py                  # Pillow contact-sheet & 12x8 grid overlay renderer
│   ├── render_grid_blueprints.py          # 16:9 architectural blueprint diagram generator
│   └── validate_skill.py                  # Static hygiene, link & hardcoded-path validator
└── tests/
    └── test_skill_suite.py                # 30 end-to-end automated unit & adversarial tests
```

---

## Attribution & License

- Licensed under the **[MIT License](./LICENSE)**.
- The 6-layer academic prose humanization audit rules in [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md) and [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) adapt and build upon [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) (MIT License) and [blader/humanizer](https://github.com/blader/humanizer) (MIT License).

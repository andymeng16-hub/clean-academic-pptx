# `academic-editorial-ppt`

**Swiss 12×8 Editorial Grid, Publication-Grade Chart Engine, Academic Humanizer & 5-Gate Strict PPTX Skill (EN / ZH)**

[![License: MIT](https://img.shields.io/badge/License-MIT-162B49.svg)](./LICENSE)
[![Version](https://img.shields.io/badge/Version-2.12.0-B83A2D.svg)](./SKILL.md)
[![Grid](https://img.shields.io/badge/Grid-12x8%20Swiss%202D-205C6C.svg)](./references/grid_layout_and_chart_blueprints.md)

> **中文完整说明**: [README_ZH.md](./README_ZH.md) ｜ **English Skill Entry**: [SKILL.md](./SKILL.md) ｜ **中文执行指南**: [SKILL_ZH.md](./SKILL_ZH.md) ｜ **Open-Source Disclaimer**: [DISCLAIMER.md](./DISCLAIMER.md)

`academic-editorial-ppt` is a self-contained, deterministic Python + Agent Skill toolkit for **building from scratch (Mode A)** and **redesigning existing `.pptx` decks (Mode B)** for academic seminars, thesis defenses, job-market talks, grant proposals, project management reviews, and executive strategy briefings.

Instead of letting an LLM improvise raw `python-pptx` coordinates—producing rounded cards, drop shadows, title underlines, clipped text, and "AI slop" prose—the skill restricts the model to authoring a strict declarative `deck.json` and enforces a **5-gate Python quarantine pipeline (`run_strict_pipeline.py`)** that blocks delivery until every layout, typography, grid, and linguistic rule passes with **0 errors and 0 warnings**.

---

## Visual 16:9 Swiss 12×8 Grid Blueprints

Every slide zone (`Title`, `Figure/Chart/CLD`, `Booktabs Table`, `Beamer Text / Side Blocks`, `KPI / Section Headers`, `Open Whitespace Voids`, **`2g = 0.40 in` split channel**, **`R2.5` half-row content start**, bold **`Source:`** prefix, and bottom-right page number) is explicitly locked onto a 16:9 `12×8` raster grid on pure **`#FFFFFF`** default paper.

### Engineering CAD Blueprint A — 16:9 Dimensions, Euclidean Golden Overlay & Side-Rail Subheading (`DETAIL A 2:1`)
![Engineering CAD Blueprint A — 16:9 Dimensions & Detail A 2:1](./assets/grid_blueprints/blueprint_engineering_page_cad.png)

### Engineering CAD Blueprint C — 16:9 Page-Layout Compass-and-Straightedge Geometric Constructions
![Engineering CAD Blueprint C — 16:9 Page Geometric Constructions](./assets/grid_blueprints/blueprint_engineering_page_constructions.png)

### Engineering CAD Blueprint B — Compass-and-Straightedge Geometric Chart Constructions
![Engineering CAD Blueprint B — Geometric Chart Constructions](./assets/grid_blueprints/blueprint_engineering_chart_constructions.png)

- **Hero Slide Blueprints & Full 23-Layout Visual Atlas (6 More Sheets)**:
  - [Hero Figure Split (`empirical_figure_dominant`)](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [Hero Booktabs Table + Side Metrics (`booktabs_table_spread`)](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [Sheet 1 / 4 — Academic Core Layouts (01–06)](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png)
  - [Sheet 2 / 4 — Academic Analytical Layouts (07–12)](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png)
  - [Sheet 3 / 4 — Project Management Native Vectors (13–17) + Spec Card](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png)
  - [Sheet 4 / 4 — Multi-Panel & Consulting Matrix Layouts (18–23)](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **Complete Coordinate & Chart Drafting Bible**: [references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ **Machine-Readable JSON Registry**: [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## Core Design Philosophy & 6 Automated Rules

| Rule | Strict Design Mandate | Automated Enforcement |
|---|---|---|
| **01 — Open Typography & Clean Chrome** | Pure `#FFFFFF` default paper. Zero rounded cards, side-accent stripes, repeated card grids, top headers/running footers (keeps **ONLY** bottom-left bold **`Source:`**/**`Note.`** and bottom-right page number; `R01-HEADER-CHROME`), and **zero shadows** on any shape, picture, connector, or Office XML theme (`ppt/theme/theme*.xml` stripped; `R01-SHADOW` + `R01-THEME-SHADOW`). | `build_academic_deck.py` + `audit_pptx_design.py` |
| **02 — Zero AI Slop, Title Lines & KPI Stacks** | Zero gradients, glow, glassmorphism, decorative geometry, pill tags, emojis, icon spam, horizontal title underlines (`R02-TITLE-UNDERLINE`), `>= 3` stacked KPI dashboards (`R02-AI-KPI-STACK`), or `> 6` divider hairlines on non-diagram slides (`R02-LINE-CLUTTER`). | `validate_deck_spec.py` + `audit_pptx_design.py` |
| **03 — True 2D X+Y Grid, Image DPI & Orphan Guard** | Locks all blocks horizontally (`C1..C12`) and vertically (`R1..R8`), centers 1-line display titles (`26.5–29 pt`) in `R1`, starts content at `R2.5` (`1.9115 in`) with a **`2g = 0.40 in`** breathing channel between `C8` exhibits and `C9` rails, enforces Duarte/WCAG projection legibility (`R03-MIN-FONT`), envelope alignment (`R03-ENVELOPE-DRIFT`), raster upscaling guard (`R03-IMAGE-UPSCALE < 110 DPI`), orphan single-word line detection (`R03-ORPHAN-LINE`), and overflow detection (`R03-TEXT-OVERFLOW`). | `grid_engine.py` + `audit_pptx_design.py` |
| **04 — Restrained WCAG Palette, Accessibility & Cognitive Pacing** | Strictly 1 Primary + 1 Accent + Neutrals and `<= 2` font families across **17 WCAG-checked palettes** and **6 EN/CJK font pairings**; automatically embeds OOXML screen-reader **Alt Text** (`alt_text` / `R04-ALT-TEXT`) on every figure; supports opt-in Mayer/Kosslyn **`progressive_reveal`** + **`dim_after_reveal`** (`<p:timing>` click-to-appear & dim previous bullet) for live/video talks alongside `speaker_notes`. | `design_tokens.py` + `build_academic_deck.py` |
| **05 — 23 Independent Layouts & 23 Charts** | Bans content-slide subtitles (`R05-CONTENT-SUBTITLE`; allowed on `cover_editorial` only) and consecutive duplicate layouts (`R05-CONSECUTIVE-DUP`). Covers 12 academic layouts, 5 native-vector PM layouts (Gantt, WBS, CPM, RACI, Stage-Gate), 6 multi-panel & consulting strategy matrix layouts, and **23 publication-grade Matplotlib charts** (ABS 4* econometrics, think-cell bridges/bars, Venn, orthogonal grid-locked `causal_loop_diagram`, and `harvey_ball_matrix`). | `build_academic_deck.py` + `chart_factory.py` |
| **06 — Humanized Academic Voice & Clean Punctuation** | Built-in 6-layer Academic Humanizer (EN + ZH, `paper_seminar` / `grant_proposal`), neutral section-signpost titles (bans consulting metaphors via `R06-METAPHOR`), strict binary text form (Every-Word-Capitalized nominal phrases + native OOXML LaTeX Beamer hanging bullets), mandatory leading zeros (`0.04`), and bans arrows (`->`/`→`), prose slashes, em/en dashes, prose semicolons, and mid-sentence colons (`ST-06`). | `audit_slide_text.py` + `run_strict_pipeline.py` |

---

## Installation & Quick Start

### 1. Install Python Dependencies (Python 3.9+)

```bash
git clone https://github.com/andymeng16-hub/academic-editorial-ppt.git
cd academic-editorial-ppt
pip install python-pptx Pillow matplotlib lxml numpy
```

### 2. Install as an Agent Skill (Antigravity / WorkBuddy / Claude Code / Codex)

Clone the repository directly into your agent platform's global skills directory (for example, `~/.gemini/config/skills/academic-editorial-ppt` for Antigravity, or your WorkBuddy / IDE skill directory):

```bash
git clone https://github.com/andymeng16-hub/academic-editorial-ppt.git \
  ~/.gemini/config/skills/academic-editorial-ppt
```

### 3. Run the 5-Gate Strict Pipeline (CLI)

Author a declarative `deck.json` following [`templates/deck_spec_schema.json`](./templates/deck_spec_schema.json) and [`templates/grid_blueprint_registry.json`](./templates/grid_blueprint_registry.json), then build and verify through the mandatory gatekeeper:

```bash
# Mode A — Build from scratch: optional 3-slide style pilot for long decks (>= 8 slides)
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/pilot3.pptx --pilot 3 --auto-fix --preview-dir /tmp/previews --grid-overlay

# Mode A — Full 5-gate build, audit, visual proof, and Data & Citation Verification Manifest
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --auto-fix --preview-dir /tmp/previews --grid-overlay

# Mode B — Redesign an existing .pptx (strips old chrome, extracts media/text, diagnoses 2D alignment
# and produces Storyline ADD / DELETE / MERGE / SPLIT / REORDER recommendations first)
python3 scripts/ingest_pptx_for_redesign.py existing_draft.pptx \
  --out-dir /tmp/redesign_audit --mode paper_seminar

# Regenerate all 9 visual 16:9 Swiss 12x8 + ISO CAD grid blueprint PNGs
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# Validate repository integrity and run the full automated test suite (20 tests)
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

> **Quarantine Behavior**: If ANY gate reports an `ERROR` or `WARN`, `run_strict_pipeline.py` refuses to write `<output.pptx>` and outputs a numbered `REPAIR CHECKLIST` so fast or low-reasoning models can repair `deck.json` deterministically without shipping broken slides.

---

## Repository Structure

```text
academic-editorial-ppt/
├── SKILL.md                               # Primary English agent skill contract
├── SKILL_ZH.md                            # Chinese agent skill contract (中文执行指南)
├── README.md / README_ZH.md               # Bilingual documentation
├── DISCLAIMER.md                          # Detailed bilingual open-source & academic disclaimer
├── LICENSE                                # MIT License + third-party attribution
├── assets/grid_blueprints/                # 9 pre-rendered ISO CAD + 16:9 Swiss 12x8 blueprints
├── templates/
│   ├── deck_spec_schema.json              # Strict declarative JSON schema for deck.json
│   └── grid_blueprint_registry.json       # Machine-readable coordinates for 23 layouts + 23 charts
├── references/
│   ├── grid_layout_and_chart_blueprints.md # Master blueprint bible (all 23 layouts + 23 charts)
│   ├── editorial_grid_system.md           # 12x8 2D grid math & negative-space budgets
│   ├── layout_archetypes.md               # Narrative selection & slide rhythm guide
│   ├── visual_system_and_anti_slop.md     # Anti-slop rules & WCAG typography scale
│   ├── color_cards_and_backdrops.md       # 17 WCAG palettes & paper-grain backdrops
│   ├── academic_humanizer_slides.md       # 6-layer academic prose humanization methodology
│   ├── beamer_and_data_typography.md      # Native Beamer bullets, Booktabs tables & ABS 4* Note.
│   ├── pm_and_thinkcell_diagrams.md       # PM native vectors & quantitative chart guide
│   └── redesign_and_storyline_protocol.md # Mode B existing .pptx alignment + storyline protocol
├── examples/
│   └── humanizer_slide_before_after.md    # Academic slide prose before/after editing reference
├── scripts/
│   ├── run_strict_pipeline.py             # Mandatory 5-gate quarantine orchestrator
│   ├── validate_deck_spec.py              # Strict key/enum whitelist & slot-budget validator
│   ├── audit_slide_text.py                # 6-layer Humanizer, anti-metaphor & ST-06 linter
│   ├── build_academic_deck.py             # Deterministic 23-layout OOXML PPTX builder
│   ├── audit_pptx_design.py               # Post-build XML geometry, overflow & anti-slop auditor
│   ├── chart_factory.py                   # 23 publication-grade Matplotlib chart & diagram engines
│   ├── grid_engine.py                     # 12x8 Swiss 2D coordinate & half-row rail solver
│   ├── design_tokens.py                   # 17 WCAG palettes & 6 EN/CJK font pairings
│   ├── backdrop_factory.py                # Procedural paper-grain & tonal backdrop renderer
│   ├── ingest_pptx_for_redesign.py        # Mode B existing .pptx extractor & storyline auditor
│   ├── render_preview.py                  # Pillow contact-sheet & 12x8 grid overlay renderer
│   ├── render_grid_blueprints.py          # 16:9 architectural blueprint diagram generator
│   └── validate_skill.py                  # Static hygiene, link & hardcoded-path validator
└── tests/
    └── test_skill_suite.py                # 20 end-to-end automated unit & adversarial tests
```

---

## Open-Source Disclaimer & Academic Integrity Notice (Summary)

> Read the complete bilingual legal & academic compliance notice in **[DISCLAIMER.md](./DISCLAIMER.md)**.

1. **Provided "AS IS" (MIT License)**: All code, blueprints, schemas, and documentation are released under the [MIT License](./LICENSE) **without warranty of any kind**. Authors and maintainers assume zero liability for presentation outcomes, rejected manuscripts, failed defenses, declined grants, rendering differences across PowerPoint/Keynote/WPS/OS font sets, or commercial disputes.
2. **Strictly a Technical Layout & Editorial Aid**: This repository is a deterministic grid-layout and prose-linting aid only. Users retain **100% sole responsibility** for empirical validity, statistical accuracy, citations, originality, image copyright clearance, and full compliance with university, conference, funder, or journal AI-disclosure policies.
3. **Mandatory Human Verification of Data & Citations**: Automated gates cannot verify external empirical truth. Users must manually check every number, p-value, regression result, reference, and `[AUTHOR INPUT NEEDED]` marker against original datasets and published papers before presenting.
4. **No Third-Party Affiliation or Endorsement**: References to Swiss International Typographic Style, LaTeX Beamer, Booktabs, ABS 4*/UTD24, think-cell, PwC/Strategy&, Microsoft PowerPoint, Apple Keynote, LibreOffice, WPS, Google Antigravity, WorkBuddy, Claude Code, or Codex are purely descriptive/educational. All trademarks belong to their respective owners; this project has **no affiliation with or endorsement from** any of them.
5. **Local Execution & Data Privacy**: Bundled Python scripts execute strictly locally with zero telemetry. When invoking this skill through an external cloud LLM, users must sanitize NDA-protected client files, unpublished manuscripts, or personal data before transmission.

---

## Attribution & License

- Licensed under the **[MIT License](./LICENSE)**.
- The 6-layer academic prose humanization audit rules in [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md) and [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) adapt and build upon [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) (MIT License) and [blader/humanizer](https://github.com/blader/humanizer) (MIT License).

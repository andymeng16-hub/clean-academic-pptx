# `clean-academic-pptx`

**去 AI 味学术与研报 12×8 栅格 PPTX 生成与重排技能 ｜ Anti-AI-Slop 12×8 Grid PPTX Generator & Redesign Skill (Unified EN / ZH)**

[![License: MIT](https://img.shields.io/badge/License-MIT-162B49.svg)](./LICENSE)
[![Version](https://img.shields.io/badge/Version-5.4.1-B83A2D.svg)](./SKILL.md)
[![Grid](https://img.shields.io/badge/Grid-12x8%202D%20Layout-205C6C.svg)](./references/layout_and_chart_guide.md)

> **Unified Skill Entry / 智能体统一主入口**: [SKILL.md](./SKILL.md) ｜ **AI Contribution / 贡献披露**: [AI_CONTRIBUTION.md](./AI_CONTRIBUTION.md) ｜ **Legal Disclaimer / 完整双语免责声明**: [DISCLAIMER.md](./DISCLAIMER.md)

---

## Open-Source Legal Disclaimer & Acceptance Notice / 开源法律免责声明与认可提示

> [!IMPORTANT]
> **使用即认可（ACCEPTANCE BY USE）**：**您下载、克隆、安装、运行或使用本仓库及其任何产出物，即视为您已完整阅读并无条件认可 [MIT 许可证](./LICENSE) 与 [DISCLAIMER.md](./DISCLAIMER.md) 中的全部中英双语法律及学术合规条款；如不同意任何条款，请立即停止使用并删除本地副本。**
> **By downloading, cloning, installing, running, or using any part of this repository or its outputs, you acknowledge that you have read and unconditionally agreed to the [MIT License](./LICENSE) and the full bilingual terms in [DISCLAIMER.md](./DISCLAIMER.md). If you do not agree, immediately cease use and delete all local copies.**

1. **按“原样”提供 / Provided "AS IS" (MIT License)**: Released without warranty of any kind to the maximum extent permitted by law; authors assume zero liability for defense/review/grant outcomes, cross-platform rendering differences, or commercial disputes (subject to mandatory statutory carve-outs).
2. **仅作技术排版与语体辅助 / Technical Layout & Editorial Aid Only**: Users bear **sole and full responsibility** for empirical validity, statistical accuracy, citations, originality, image copyrights, and institutional/journal AI-disclosure compliance.
3. **数据与引用必须人工核实 / Mandatory Human Verification**: Verify every number, p-value, regression result, citation, and `[AUTHOR INPUT NEEDED]` marker against primary datasets and published sources before submission.
4. **无第三方关联或认可 / No Third-Party Affiliation**: Descriptive references to general conventions, chart types, software, or AI tools are strictly educational; all trademarks belong to their respective owners.
5. **本地执行与隐私 / Local Execution & Privacy**: Bundled Python scripts run 100% locally with zero telemetry; sanitize confidential/NDA files before passing them to external cloud LLMs.
6. **免费开源默认字体与商用授权自负 / Free SIL OFL 1.1 Default Fonts & Commercial Licensing**: Built-in pairings default strictly to **100% free SIL OFL 1.1 open-source fonts** (zero bundled font binaries). Any OS fallback or custom/third-party commercial font licensing is **100% the user's sole responsibility**.

---

## Overview & Best Practice / 项目简介与最佳实践

`clean-academic-pptx` is a unified bilingual (EN / ZH) Python + Agent Skill for **building academic, defense, grant, and research-report `.pptx` decks from scratch** and **redesigning existing `.pptx` drafts** without AI slop. Instead of letting an LLM improvise raw coordinates, it enforces a single unified CLI pipeline (`scripts/run_strict_pipeline.py`) that quarantines any `.json` or `.html` deck until all **6 design rules** pass with **0 errors and 0 warnings**.

- **已有大纲或初稿时效果最佳 / Best Used With a Prepared Outline or Draft**: Supply the intended slide order, wording to preserve, and source charts/data, and indicate which slides may change. For redesign, you can lock slide order, titles, values, and sources while upgrading alignment, typography, and chart-to-text balance. A clean build confirms mechanical checks; always review the argument, data interpretation, and transitions yourself.
- **中英统一、零冗余分支 (`v5.1.0`)**: Single bilingual `SKILL.md` & `README.md`, **4** consolidated reference guides, **auto-CJK free font resolution** (`editorial_serif_sans` and `clean_sans` automatically render English, Chinese, and mixed EN/ZH decks with zero tofu boxes), and **one unified command** routing `.json`, `.html`, and `.pptx` automatically.

---

## Visual 16:9 12×8 Grid Blueprints / 16:9 二维栅格定位与作图指南

Every slide element (`Title` centered in `R1`, content starting at `R2.5`, **`2g = 0.40 in`** breathing channel between `C1..C8` exhibit and `C9..C12` side rail, bold **`Source:`** prefix, bottom-right folio, pure **`#FFFFFF`** default canvas) is locked onto a 16:9 `12×8` grid:

### Guide 01 — 16:9 Slide Grid Layout & Side-Rail Typography (`R1` / `R2.5` / `2g`)
![16:9 Slide Grid Layout And Side-Rail Typography Specification](./assets/grid_blueprints/blueprint_slide_grid_spec.png)

### Guide 02 — 16:9 Page Geometric Layout Guide / 页面几何作图规范
![16:9 Slide Page Geometric Layout Guide](./assets/grid_blueprints/blueprint_page_geometry.png)

### Guide 03 — Chart & Diagram Geometric Drafting Guide / 图表几何作图规范
![Chart And Diagram Geometric Drafting Guide](./assets/grid_blueprints/blueprint_chart_geometry.png)

- **Hero Blueprints & Full 28-Layout Atlas (另附 6 张高清图)**:
  - [Hero Figure Split (`empirical_figure_dominant`)](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [Hero Booktabs Table (`booktabs_table_spread`)](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [Sheet 1/4 — Academic Core (01–06)](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png) · [Sheet 2/4 — Analytical (07–12)](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png) · [Sheet 3/4 — PM Vectors (13–17)](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png) · [Sheet 4/4 — Multi-Panel, Report & Data-Viz (18–28)](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **Unified Master Guide**: [references/layout_and_chart_guide.md](./references/layout_and_chart_guide.md) ｜ **JSON Coordinate Registry**: [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## Four Curated Color Families & 3 Canvas Modes / 四大精选配色系与三种底面模式 (`v5.4.0`)

Every deck strictly obeys **Rule 04** (1 Primary tonal ladder + 1 Focal Accent + Neutrals — zero rainbow multi-hue clutter). Pass **either a Color Family ID** (resolves to its `★` flagship) **or any of the 19 WCAG-verified Palette IDs** via `deck.json` or `--palette <id>` (run `python3 scripts/run_strict_pipeline.py --list-palettes` anytime):

![Four Curated Color Families And 19 WCAG Palettes](./assets/palette_families_catalog.png)

| Color Family ID / 色系 | Flagship (`★ Default`) | Included Palettes (19 Total) | Ideal Context / 适用场景 |
|---|---|---|---|
| **`minimalist_monochrome`**（极简画廊炭灰系） | `editorial_monograph` (`#22252A` + `#C43A32`) | `editorial_monograph`★, `slate_monograph`, `crimson_consulting`, `mauve_monograph`, `alpine_violet` | 现代经管实证、数据叙事、咨询汇报、CS/工程极简答辩 |
| **`classic_academic`**（经典学院蓝红系） | `oxford_editorial` (`#162B49` + `#B83A2D`) | `oxford_editorial`★, `grant_cobalt_crimson`, `cobalt_amber`, `burgundy_canon` | 顶刊论文宣讲、学位答辩、国自然/重点研发申报、政策金融报告 |
| **`botanical_archival`**（自然森系与暖纸馆藏系） | `botanical_archive` (`#1B3B32` + `#A65D2E`) | `botanical_archive`★, `lotus_nocturne`, `orchard_spring`, `woodland_glaucous`, `meadow_olive`, `bistre_atelier` | ESG/双碳/气候与生命科学、人文建筑、特邀主旨报告（可配 `paper_grain` 暖棉纸） |
| **`tonal_azure`**（静谧蓝青同色阶系） | `normandy_periwinkle` (`#27478C` + `#3F6CC4`) | `normandy_periwinkle`★, `riviera_celadon`, `fjord_ultramarine`, `lagoon_impressionist` | 70-25-5 静谧高定战略简报、多系列同色阶量化图（自带 6 级 `chart_ramp`） |

- **3 Canvas Surface Modes / 三种底面搭配**: **Pure White Gallery** (`backdrop_mode: "solid"`, default) ｜ **Archival Paper Grain** (`backdrop_mode: "paper_grain"`) ｜ **Dark Anchor Cover/Sidebar** (`dark_canvas: true` on cover/section or `divider: "sidebar_solid"` on 1–2 anchor slides).

---

## Six Automated Design Rules / 六大自动化硬约束闸门

| Rule / 规则 | Strict Mandate / 核心强制规范 | Enforcement / 自动化闸门 |
|---|---|---|
| **01 — Open Typography & Clean Chrome** | Pure `#FFFFFF` default canvas; zero rounded cards, side-accent stripes, repeated card grids, top headers/running footers (keeps **ONLY** bottom-left bold `Source:`/`Note.` and bottom-right page number), and **zero shadows** including Office XML themes (`ppt/theme/theme*.xml`). | `build_academic_deck.py` + `html_to_pptx.py` + `audit_pptx_design.py` |
| **02 — Zero AI Slop, Title Lines & KPI Stacks** | Zero gradients, glow, glassmorphism, decorative geometry, pill tags, emojis, icon spam, horizontal title underlines (`R02-TITLE-UNDERLINE`), `>= 3` stacked KPI dashboards (`R02-AI-KPI-STACK`), or `> 6` hairlines on non-diagram slides (`R02-LINE-CLUTTER`). | `validate_deck_spec.py` + `audit_pptx_design.py` |
| **03 — True 2D 12×8 Grid, DPI & Orphan Guard** | Locks X (`C1..C12`) & Y (`R1..R8`), `28–32 pt` R1 titles, `R2.5` start, `2g = 0.40 in` split gap, side-rail hierarchy (`18 / 12.5 / 15 pt`), projection comfort fonts (`R03-MIN-FONT`), `>= 110 DPI` raster guard (`R03-IMAGE-UPSCALE`), orphan line detection (`R03-ORPHAN-LINE`), and overflow prevention (`R03-TEXT-OVERFLOW` / `R03-DOM-OVERFLOW`). | `grid_engine.py` + `audit_pptx_design.py` + `html_to_pptx.py` |
| **04 — Strict Single-Palette Tonal Ladder & Auto-CJK Fonts** | Strictly **1 Primary (plus WCAG AA tonal ramp) + 1 Focal Accent + Neutrals** across the ENTIRE deck (`v5.0.1` purged all yellow/pink/teal/blue rainbow hues; multi-series views distinguish peers via Primary tonal steps + single Focal Accent + `solid / dashed / bold Accent / dotted` strokes, enforced by `R04-HTML-COLOR-DRIFT`), `<= 2` **auto-CJK free SIL OFL 1.1 fonts**, automatic OOXML **Alt Text** (`R04-ALT-TEXT`), and optional `progressive_reveal`. | `design_tokens.py` + `html_to_pptx.py` + `build_academic_deck.py` |
| **05 — 4-Axis Compositional Paradigm (Not Template Cloning), 30 Layouts & 33 Charts/SVGs** | Bans content subtitles (`R05-CONTENT-SUBTITLE`) and consecutive duplicate compositions (`R05-CONSECUTIVE-DUP`). **`v5.3.0` Compositional Paradigm (`composed_grid`)**: freely combine **Spatial Composition** (`split_65_35`, `split_35_65`, `split_50_50`, `stack_top_bottom`, `grid_2x2`, `columns_3`, `full`) × **Divider** (`whitespace`, `hairline`, `sidebar_solid`) × **Surface** (`open`, `tinted`, `outlined`, `dashed`, `solid_primary`) × **Focal Accent Cue** (`focal_fill`, `highlight_ring`, `callout_box`, `focal_tint`) from first principles instead of cloning fixed templates! **One unified command** (`run_strict_pipeline.py`) defaults to Editorial HTML+SVG -> Chrome -> 100% Native Editable `.pptx` across **17 HTML-native layouts**, with zero-browser pure-Python fallback across all **30 layouts** & **33 charts**. | `run_strict_pipeline.py` + `deck_to_html.py` + `svg_factory.py` + `html_to_pptx.py` + `build_academic_deck.py` |
| **06 — Phase 0 Reviewer Logic, Anti-Meta-Leak (`R06-META-LEAK`), Humanizer & ST-06** | Phase 0 skeptic-reviewer thinking protocol ([narrative_and_redesign_guide.md](./references/narrative_and_redesign_guide.md)), **hard anti-meta-note gate (`R06-META-LEAK` blocks any PPT production/design notes or palette jargon from leaking onto slide content or footers)**, anti-parroting (`R06-ECHO-CHAMBER`), concrete flowchart nodes (`R06-GENERIC-NODE`), 6-layer EN+ZH Academic Humanizer, anti-metaphor guard (`R06-METAPHOR`), strict binary text form, leading zeros (`0.04`), and `ST-06` clean punctuation. | `audit_slide_text.py` + `validate_deck_spec.py` + `run_strict_pipeline.py` |

---

## Installation & Quick Start / 安装与一键使用

### 1. Install Dependencies / 安装依赖 (Python 3.9+)

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git
cd clean-academic-pptx
pip install python-pptx Pillow matplotlib lxml numpy
# Optional (for Editorial HTML+SVG -> Chrome -> Native Editable PPTX rendering):
pip install playwright
```

### 2. Mount as an Agent Skill / 挂载为智能体 Skill

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git \
  ~/.gemini/config/skills/clean-academic-pptx
```

### 3. One Unified Command / 唯一统一命令行入口

```bash
# 1) Build from deck.json (EN, ZH, or bilingual — auto-CJK fonts & smart HTML+SVG / Python routing):
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --auto-fix --preview-dir /tmp/previews

#    Optional flags:
#      --list-palettes                 # Print the 4 selectable Color Families (19 palettes) & 3 Canvas Modes
#      --palette <family_or_palette>   # Switch palette cleanly (e.g. minimalist_monochrome, classic_academic, botanical_archival, tonal_azure)
#      --pilot 3 --grid-overlay        # 3-slide style sign-off with 12x8 grid overlay
#      --html-out /tmp/deck.html       # Also export HTML+SVG and compile via Playwright Chrome -> Native Editable PPTX
#      --renderer html | python        # Explicitly force HTML+SVG Chrome OR pure-Python fallback (default: auto)

# 2) Redesign an existing .pptx (extracts media/text, audits 2D alignment & proposes ADD/DELETE/MERGE/SPLIT/REORDER):
python3 scripts/run_strict_pipeline.py existing_draft.pptx \
  -o /tmp/redesign_audit --mode paper_seminar

# 3) Compile custom 16:9 HTML+SVG directly to native editable .pptx (strict single-palette + DOM overflow audit):
python3 scripts/run_strict_pipeline.py art_directed.html \
  -o /tmp/final_deck.pptx --palette editorial_monograph --preview-dir /tmp/previews

# 4) Optional utility — Convert glossy AI illustration to flat palette-matched line art:
python3 scripts/redraw_illustration_lineart.py glossy.png -o lineart.png --palette editorial_monograph

# 5) Validate repository hygiene & run the full automated test suite:
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

> **Quarantine Guarantee / 硬熔断保障**: If ANY gate emits an `ERROR` or `WARN`, `run_strict_pipeline.py` refuses to write `<output.pptx>` and outputs a numbered `REPAIR CHECKLIST` so even fast/low-reasoning LLMs (e.g. WorkBuddy) converge reliably to zero defects.

---

## Streamlined Repository Structure / 精简仓库结构

```text
clean-academic-pptx/
├── SKILL.md                               # Unified bilingual (EN/ZH) agent skill contract
├── README.md                              # Unified bilingual (EN/ZH) project documentation
├── AI_CONTRIBUTION.md                     # Transparent record of problems solved & AI contributions
├── DISCLAIMER.md                          # Full bilingual legal & academic compliance disclaimer
├── LICENSE                                # MIT License + third-party attributions
├── assets/
│   ├── palette_families_catalog.png       # 4 Color Families x 19 WCAG Palettes visual selector sheet
│   └── grid_blueprints/                   # 9 pre-rendered 16:9 grid & geometric layout blueprint PNGs
├── templates/
│   ├── deck_spec_schema.json              # Strict declarative deck.json whitelist schema
│   └── grid_blueprint_registry.json       # Machine-readable coordinates for 30 layouts + 33 charts/SVGs
├── references/                            # 4 consolidated, non-overlapping bilingual reference guides:
│   ├── layout_and_chart_guide.md          #   12x8 grid math, 30 layouts, 33 charts/SVGs & PM vectors
│   ├── visual_and_rendering_guide.md      #   19 WCAG palettes, Rule 04 tonal lock, auto-CJK fonts, 5-tier boxes & HTML+SVG
│   ├── writing_and_humanizer_guide.md     #   6-layer EN+ZH Academic Humanizer, ST-06, Beamer bullets & Booktabs tables
│   └── narrative_and_redesign_guide.md    #   Phase 0 reviewer thinking + existing .pptx redesign & storyline audit
├── examples/
│   └── humanizer_slide_before_after.md    # Before/after slide humanization examples
├── scripts/                               # 17 deterministic Python build, HTML+SVG, chart, audit & preview scripts
└── tests/
    └── test_skill_suite.py                # Automated end-to-end & adversarial test suite
```

---

## Attribution & License / 开源许可与致谢

- Released under the **[MIT License](./LICENSE)**.
- The 6-layer academic prose humanization audit rules in [references/writing_and_humanizer_guide.md](./references/writing_and_humanizer_guide.md) and [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) adapt and build upon [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) (MIT) and [blader/humanizer](https://github.com/blader/humanizer) (MIT).

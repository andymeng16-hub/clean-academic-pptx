---
name: clean-academic-pptx
description: >-
  Clean, anti-AI-slop 12x8 grid PPTX generator and redesign skill for academic talks, thesis
  defenses, grant pitches, research reports, and project briefings. Enforces strict 2D X+Y grid
  positioning, open card-free typography, locked WCAG palettes (<=2 free fonts), 5-tier box
  grammar, illustration line-art redraw, 6-layer Academic Humanizer, ST-06 clean punctuation,
  and a mandatory 5-gate Python gatekeeper (`run_strict_pipeline.py`) for reliable output even
  on fast or low-reasoning LLMs (e.g. WorkBuddy).
license: MIT
metadata:
  version: "5.0.0"
  architecture: "Tri-Track Rendering Architecture (Track A: Art-Directed HTML+Inline-SVG -> Playwright Chrome -> Native Editable PPTX; Track B: WorkBuddy-Safe deck.json -> Parametric SVG+HTML -> Playwright -> Native Editable PPTX; Track C: Pure-Python Zero-Browser Fallback) + Single-Palette CSS/SVG Color Lock (R04-HTML-COLOR-DRIFT) + Phase 0 Narrative Protocol + 5-Gate Quarantine + 28 Archetypes + 32 Charts/SVGs + 19 WCAG Palettes (EN/ZH)"
  standards: "12x8 Editorial Grid Design, Mayer Multimedia Learning (2009), Kosslyn Clear and to the Point (2007), UCSD Multimedia Best Practices, ABS 4* / UTD24 Empirical Standards, Tufte Data-Ink Discipline, think-cell Quantitative Clarity, LaTeX Beamer Structure, Academic Humanizer (MIT)"
---

# Clean Academic PPTX Skill (`clean-academic-pptx`)

## 0. PHASE 0 THINKING CONTRACT + IRONCLAD EXECUTION RULES (MANDATORY FOR ALL MODELS)

**THINK BEFORE TOUCHING `deck.json` (REAL DE-AI-IFICATION STARTS WITH LOGIC, NOT JUST FORMATTING)**:
Surface polish alone cannot turn robotic bullet dumps into reviewer-grade decks. Before authoring `deck.json`, read [references/narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md) and explicitly answer **4 thinking questions per slide** (optionally recording them in each slide's non-rendered `narrative_brief` field):
- **A. Skeptic-Reviewer Question Chain**: What critical question does this slide answer, and what **exact bottleneck / counter-evidence** makes our method or finding necessary (never flat textbook background)?
- **B. Non-Repetitive 4-Zone Job Split**: `R1` Title = neutral signpost; `R2` Lead Bullets = tension/mechanism; `R3..R7` Visual = structured proof; `R8` Takeaway = higher-level implication/transition (**NEVER echo the title in the conclusion** — audited by `R06-ECHO-CHAMBER`).
- **C. True Evidence Topology & Concrete Nodes**: Match layout/flowchart to the real logical relationship (coupled convergence + feedback loop vs. dual-zone mechanism switch vs. empirical curve) — **NEVER emit empty textbook flowchart boxes** like `"Data Collection"` / `"Model Training"` / `"数据收集"` / `"输出结果"` (`R06-GENERIC-NODE`). Mark missing author numbers `[AUTHOR INPUT NEEDED]`.
- **D. Single Visual Focal Point**: Assign ONE (max 2) Tier-2 Solid Accent focal point (`<=5%` area) so the audience knows instantly where to look first.

Follow these **5 unbreakable mechanical rules** verbatim. Do NOT improvise:

1. **NEVER WRITE CUSTOM `python-pptx` CODE & STRIP ALL CHROME / SHADOWS / TITLE LINES**:
   - You are ONLY permitted to author `deck.json` and run the bundled gatekeeper below.
   - **STRIP ALL HEADERS & FOOTERS FIRST & PURE WHITE DEFAULT**: Keep **ONLY** bottom-left `source` / `Note.` (bold prefix **`Source:`** / **`Note.`** + regular text) and bottom-right slide page number (`01`, `02`, ...) on a pure crisp `#FFFFFF` default canvas — zero top headers, zero header banners/logos, zero running footers (`R01-HEADER-CHROME`).
   - **R1-CENTERED LARGER TITLES, R2 50% CONTENT START & 2-GUTTER SPLIT BREATHING**: Commanding 1-line display titles (`28–32 pt`, vertically centered in `R1`), true content starting at the `R2` 50% midpoint (`row_mid(2)`), and a 2-gutter (`0.40 in`) breathing channel between left exhibits (`C1..C8`) and right rails (`C9..C12`).
   - **ZERO HORIZONTAL LINE UNDER TITLES** (`R02-TITLE-UNDERLINE`) and **ZERO SHADOWS ON ANY SHAPE, CONNECTOR, CHART, PICTURE, OR THEME** (`R01-SHADOW`, `R01-THEME-SHADOW`).
   - **CONSCIOUS NEGATIVE SPACE & OPT-IN IMAGE FRAMES**: Side voids on `cover_editorial`, `thesis_asymmetric_split`, and `conclusion_synthesis` are intentional breathing room (never fill them with decorative slop). Only when the user wants a real photo, diagram, or QR code in a side zone, attach `backdrop_photo` / `side_figure_path`, or set `"image_placeholder": "..."` to render an unfilled, zero-shadow dashed hairline guide box locked to exact grid coordinates.
2. **MANDATORY COMMANDS (TRI-TRACK ENGINE: HTML+SVG FLAGSHIP / WORKBUDDY SAFE / MODE B REDESIGN)**:
   ```bash
   # Track B (Recommended Default for WorkBuddy & Empirical Decks when Chrome is installed):
   # Safe whitelisted deck.json -> Single-Palette Editorial HTML + Parametric SVG -> Playwright Chrome -> Native Editable .pptx
   python3 scripts/run_strict_pipeline.py <deck.json> -o <output.pptx> --renderer auto --html-out <deck.html> --auto-fix --preview-dir <preview_dir>
   # Track A (Strong Vision Models Only — bespoke editorial illustrations / custom HTML+SVG layouts):
   python3 scripts/html_to_pptx.py <deck.html> -o <output.pptx> --palette editorial_monograph --strict --audit-text --preview-dir <preview_dir>
   # Track C (Zero-Browser Pure-Python fallback or >= 8-slide 3-slide style pilot):
   python3 scripts/run_strict_pipeline.py <deck.json> -o <pilot.pptx> --renderer python --pilot 3 --auto-fix --preview-dir <preview_dir> --grid-overlay
   # Mode B ONLY (when given an EXISTING .pptx): extract media/text + audit 2D alignment + diagnose Storyline ADD/DELETE/MERGE/SPLIT/REORDER FIRST!
   python3 scripts/ingest_pptx_for_redesign.py <input.pptx> --out-dir ./redesign_audit --mode paper_seminar
   ```
   *(Never mix multiple palettes inside ONE presentation — `html_to_pptx.py --strict` enforces single-palette color lock across both CSS and inline `<svg>`. Never blindly copy-paste an existing `.pptx` 1-to-1; review `storyline_and_alignment_report.md` first — see [references/redesign_and_storyline_protocol.md](./references/redesign_and_storyline_protocol.md) and [references/html_svg_art_direction.md](./references/html_svg_art_direction.md).)*
3. **HARD QUARANTINE & REPAIR LOOP**: If `run_strict_pipeline.py` exits non-zero, it **refuses to write `<output.pptx>`** and prints a numbered `REPAIR CHECKLIST`. Fix **every** item in `<deck.json>` and re-run until stdout prints **`[DELIVERY APPROVED]`** (exit code `0`). **NEVER** bypass the gatekeeper.
4. **STRICT KEY & ENUM WHITELIST (ZERO HALLUCINATED KEYS)**:
   - **FORBIDDEN KEYS**: Never emit `cards`, `boxes`, `bg_color`, `color`, `gradient`, `shadow`, `rounded`, `icon`, `badge`, `tags`, `paragraph`, `summary_banner`, or `custom_palette`.
   - **ALLOWED `palette` (pick ONE, 19 WCAG palettes)**: `editorial_monograph` *(modern architectural charcoal `#22252A` + coral `#C43A32` + gallery white + strict Rule 04 primary tonal ladder)*, `oxford_editorial`, `crimson_consulting`, `mauve_monograph`, `botanical_archive`, `slate_monograph`, `burgundy_canon`, `cobalt_amber`, `grant_cobalt_crimson`, `orchard_spring`, `woodland_glaucous`, `meadow_olive`, `lotus_nocturne`, `bistre_atelier`, `alpine_violet`, `riviera_celadon`, `fjord_ultramarine`, `normandy_periwinkle`, `lagoon_impressionist`.
   - **ALLOWED `font_pairing` (pick ONE, 100% Free SIL OFL 1.1)**: `editorial_serif_sans`, `clean_sans`, `classic_baskerville`, `cjk_editorial` (default for Chinese), `cjk_modern_sans` *(modern minimalist Chinese sans `Noto Sans CJK SC`)*, `cjk_source_han`, `cjk_crossplatform`.
   - **ALLOWED `layout` (28 exact enums, NEVER repeat consecutively)**: `cover_editorial`, `section_monolith`, `thesis_asymmetric_split`, `empirical_figure_dominant`, `booktabs_table_spread`, `equation_derivation`, `two_column_contrast`, `horizontal_ledger`, `kpi_metric_lead`, `matrix_framework`, `timeline_process`, `conclusion_synthesis`, `gantt_roadmap`, `wbs_hierarchy`, `cpm_network`, `raci_matrix`, `stage_gate`, `multi_panel_charts`, `kpi_architecture_split`, `small_multiples_grid`, `executive_matrix_summary`, `strategy_evidence_split`, `swimlane_strategy_matrix`, `research_report_synthesis`, `team_platform_grid`, **`regression_visual_split`**, **`table_chart_diagnosis`**, **`curve_minibar_dashboard`**.
   - **ALLOWED `chart_spec.type` (32 exact enums)**: `event_study`, `marginal_effects_jn`, `inverted_u`, `forest_robustness`, `bar_comparison`, `line_series`, `waterfall_bridge`, `stacked_bar_cagr`, `clustered_diff_bar`, `marimekko`, `butterfly_tornado`, `combo_bar_line`, `line_target_band`, `donut_small_multiples`, `area_line_combo`, `radar_multi_dim`, `bubble_matrix`, `treemap_drivers`, `evm_burndown`, `risk_matrix`, `venn_three_way`, `causal_loop_diagram`, `harvey_ball_matrix`, `research_roadmap_flow`, `mechanism_architecture_flow`, `hanging_baseline_bar`, `node_link_metrics`, `stacked_winner_minibars`, **`editorial_cover_plate`**, **`sankey_flow`**, **`thin_ring_donut`**, **`regional_corridor_map`**.
   - **Modern Data Storytelling & Strict Rule 04 Tonal Ladder (`v4.0.0–v5.0.1`)**: For empirical/business analytics, pair `editorial_monograph` + `cjk_modern_sans` (or `clean_sans`) with **Strict Rule 04 Entity Tonal Coding** (1 Primary tonal ladder + 1 Focal Accent + distinct `solid / dashed / bold focal Accent / dotted` line styles — **ZERO rainbow yellow/pink/teal/blue hues** — locked identically across `table.winner_cells` / `entity_rows`, `area_line_combo`, `bubble_matrix`, `line_series`, `stacked_winner_minibars`, and sharp 90° diagnosis tiles), **In-Chart Curved-Arrow Callouts** (`annotations`), and **Multi-View Compound Layouts** (`regression_visual_split`, `table_chart_diagnosis`, `curve_minibar_dashboard`). Framed containers (`frame_style: "framed"`) automatically **hug actual content height** (eliminating empty voids inside boxes); rounded cards, gradients, shadows, and left-accent stripes remain 100% banned.
5. **NON-NEGOTIABLE TEXT, ACADEMIC NEUTRALITY & DENSITY RULES**:
   - **Plain, Neutral Academic Titles (ZERO METAPHORS, `R06-METAPHOR`)**: Use clear, matter-of-fact academic section-signpost titles (`Introduction: Carbon Pricing And Clean Patenting`, `Empirical Model: Staggered Difference-In-Differences`, `Main Results: Dynamic Treatment Effects`, `Conclusion: Findings And Limitations`; Chinese `引言：...`, `识别策略：...`, `基准回归：...`, `机制检验：...`, `结论：...`). **Strictly ban consulting/tech metaphors**: `pillar`, `engine`, `lever`, `anchor`, `bridge`, `drag`, `bottleneck`, `roadmap`, `playbook`, `flywheel`, `赛道`, `基座/底座`, `引擎`, `跃迁`, `杠杆` (except literal `财务杠杆`), `锚点`, `画像`, `领跑`, `落地`, `双双突破`.
   - **Phrases (`title`, `kicker`, headers)**: Nominal phrase ONLY, **Every English Word Capitalized** (`Of/In/On/And/The`), zero trailing period.
   - **Sentences, Side Subheadings & Projection Font Sizes (`R03-MIN-FONT`)**: ONLY inside LaTeX Beamer `bullets` (`{"lead_in": "Phrase", "text": "Complete sentence ending with period."}`) or structured `side_blocks`, `<= 3–4` bullets per zone, `<= 28` EN words / `<= 55` ZH chars per bullet. Enforces Duarte/WCAG 16:9 projection legibility: main title `28.0–32.0 pt` (`R1` centered, ZERO slide-top subtitle), **side heading `18.0 pt` + side subheading (`side_blocks.subhead` / `right_subtitle` / `left_subtitle`) `12.5 pt` Bold Accent + side body `15.0–15.5 pt`**, spacious tables `15/14.5 pt`, **chart internal fonts `14.5 pt` title / `12.5 pt` axis&node / `11.5 pt` tick&value**, notes/folio `10.5–11 pt`.
   - **Original Figure & Diagram Fidelity (`Rule B-FIG`)**: When redesigning an existing `.pptx`, NEVER alter the visual grammar of an author's diagram (never bend straight arrows into curves, randomly recolor arrows, hollow out solid loop badges, or drop side KPI callouts). Either reuse high-res extracted figures untouched or perform a **Faithful Technical Redraw** preserving 100% of topology, straightness, badge contrast, and labels while upgrading only grid alignment, palette, font comfort, and card/shadow hygiene.
   - **Zero Symbols (`ST-06`)**: Always write leading zero (`0.04`, `-0.04`, `p < 0.01`, NEVER `.04`); **ZERO** arrows (`->`/`→`), **ZERO** prose/kicker slashes (`/`/`／`; allowed only for `dY/dX`, `元/吨`, URLs), **ZERO** dashes (`—`, `--`, `–`, ` - `), **ZERO** prose semicolons (`;` only in APA parenthetical citations), **ZERO** mid-sentence colons in bullets, **ZERO** AI tells (`delve`, `pivotal`, `leverage`, `paves the way`, `赋能`, `抓手`, `闭环`, `显著` without stats), **ZERO** 3+ stacked KPI dashboard numbers (`metrics <= 2`, prefer `<= 1` or Beamer sentences).

---

## 1. Six Core Design Rules Enforced Automatically by the 5-Gate Pipeline

| Rule | Hard Gate Enforced by `validate_deck_spec.py`, `audit_slide_text.py`, & `audit_pptx_design.py` |
|---|---|
| **R01 — Open Typography, Zero Cards, Zero Headers, Zero Shadows** | Blocks rounded rectangles (`R01-ROUNDED`), left-accent stripes (`R01-ACCENT-CARD`), filled text boxes (`R01-TEXT-BOX-CARD`), repeated card grids (`R01-REPEATED-CARDS`), top header chrome/banners (`R01-HEADER-CHROME`, keep ONLY bottom `source` & page number), and ALL shadows (`R01-SHADOW`, `R01-THEME-SHADOW`). |
| **R02 — Zero AI Slop, Title Underlines, KPI Stacks, or Line Cages** | Blocks gradients (`R02-GRADIENT`), glow/blur (`R02-GLOW-EFFECT`), glassmorphism (`R02-GLASSMORPHISM`), decorative shapes (`R02-DECORATIVE-GEOM`), capsules (`R02-CAPSULE-TAG`), emojis (`R02-EMOJI`), icon clutter (`R02-ICON-SLOP`), **horizontal rules below titles (`R02-TITLE-UNDERLINE`)**, **3+ stacked KPI numbers (`R02-AI-KPI-STACK`)**, and **>6 hairlines on non-diagram slides (`R02-LINE-CLUTTER`)**. |
| **R03 — True 2D 12×8 Grid + PwC Envelope Lock + Image DPI, Orphan & Overflow Guard** | Locks every block horizontally (`C1..C12`) AND vertically (`R1..R8`) (`R03-GRID-X-OFF`, `R03-GRID-Y-OFF`), enforces top/bottom envelope alignment (`R03-ENVELOPE-DRIFT`), flags upscaled/pixelated raster images (`R03-IMAGE-UPSCALE < 110 DPI`), detects orphan single-word final lines (`R03-ORPHAN-LINE`), blocks overlaps (`R03-OVERLAP`), enforces negative space (`>= 28%` content, `>= 45%` covers), and checks overflow (`R03-TEXT-OVERFLOW`). |
| **R04 — Restrained WCAG Visual System & Digital Accessibility** | Locks 1 Primary + 1 Accent + Neutrals (`R04-COLOR-DRIFT`, `R04-CUSTOM-PALETTE-LOCKED`) and `<= 2` font families (`R04-FONT-LIMIT`), automatically embeds OOXML screen-reader Alt Text (`alt_text` / `descr`, audited by `R04-ALT-TEXT`), and supports opt-in Mayer/Kosslyn `progressive_reveal` + `dim_after_reveal` (`<p:timing>`). |
| **R05 — Independent Narrative Layouts (Zero Content Subtitles)** | Blocks content/section subtitles (`R05-CONTENT-SUBTITLE` — ONE crisp slide title only), consecutive duplicate layouts (`R05-CONSECUTIVE-DUP`), low deck diversity (`R05-LOW-DIVERSITY`), and the banned 3-column-card + bottom-banner cliché (`R05-CLICHE-3COL-BANNER`). |
| **R06 — Humanized Academic Voice, Deep Narrative & Binary Form** | Built-in 6-layer Academic Humanizer (EN+ZH, `paper_seminar` / `grant_proposal`), strict Every-Word-Capitalized phrases + native OOXML Beamer bullets, **deep narrative guards (`R06-ECHO-CHAMBER` anti-parroting + `R06-GENERIC-NODE` anti-empty flowchart boxes)**, `R06-LEADING-ZERO`, `R06-ARROW`, `R06-SLASH`, `R06-DASH`, `R06-SEMICOLON`, `R06-PROSE-COLON`, `R06-GENERIC-CAPTION`. |

---

## 2. Progressive Disclosure Reference Map (Read Only When Needed)

| Need | File |
|---|---|
| **Tri-Track HTML+SVG Art Direction, Single-Palette Lock & Critique Loop (`v5.0.0`)** | [references/html_svg_art_direction.md](./references/html_svg_art_direction.md) |
| **Phase 0: Narrative Logic & Visual Thinking (Skeptic-Reviewer Chain, 4-Question Pre-Slide Check & 5 AI-Thinking Traps)** | [references/narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md) |
| **Master 12×8 Slide Grid & Geometric Layout Guides (28 Layouts + 32 Charts/SVGs + 9 Visual PNGs)** | [references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md), [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json), [assets/grid_blueprints/blueprint_slide_grid_spec.png](./assets/grid_blueprints/blueprint_slide_grid_spec.png), [assets/grid_blueprints/blueprint_page_geometry.png](./assets/grid_blueprints/blueprint_page_geometry.png), & [assets/grid_blueprints/blueprint_chart_geometry.png](./assets/grid_blueprints/blueprint_chart_geometry.png) |
| Copy-paste JSON schema & coordinate registry | [templates/deck_spec_schema.json](./templates/deck_spec_schema.json), [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json) |
| Open-source & academic integrity disclaimer | [DISCLAIMER.md](./DISCLAIMER.md) |
| Full Chinese manual (中文完整指南) | [SKILL_ZH.md](./SKILL_ZH.md) |
| 12×8 2D grid coordinates & negative space budgets | [references/editorial_grid_system.md](./references/editorial_grid_system.md) |
| 28 layout archetypes & deck rhythm guide | [references/layout_archetypes.md](./references/layout_archetypes.md) |
| 19 WCAG palettes, Entity-Locked Colors & 5-Tier Box Grammar | [references/visual_system_and_anti_slop.md](./references/visual_system_and_anti_slop.md), [references/color_cards_and_backdrops.md](./references/color_cards_and_backdrops.md) |
| 6-layer Academic Humanizer & before/after examples | [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md), [examples/humanizer_slide_before_after.md](./examples/humanizer_slide_before_after.md) |
| LaTeX Beamer bullets, Booktabs tables & ABS 4* `Note.` | [references/beamer_and_data_typography.md](./references/beamer_and_data_typography.md) |
| Existing `.pptx` redesign (2D alignment + storyline ADD/DELETE/MERGE/SPLIT/REORDER) | [references/redesign_and_storyline_protocol.md](./references/redesign_and_storyline_protocol.md) |
| PM diagrams (Gantt/WBS/CPM/RACI/Stage-Gate) & 21 charts | [references/pm_and_thinkcell_diagrams.md](./references/pm_and_thinkcell_diagrams.md) |

---

## 3. Standard Execution Loop (4 Steps)

1. **Phase 0 — Think Through Reviewer Logic & Visual Topology**: Map the deck's skeptic-reviewer question chain and answer the 4 pre-slide questions ([references/narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md)) BEFORE picking layouts. Choose `mode`, ONE `palette`, ONE `font_pairing`, and distinct `layout` per slide matching true evidence topology.
2. **Author `deck.json` (with optional `narrative_brief`)**: Follow [templates/deck_spec_schema.json](./templates/deck_spec_schema.json) and [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json), staying strictly within the whitelisted keys and per-slot density budgets (`validate_deck_spec.py`).
3. **Run Mandatory 5-Gate Pipeline**:
   ```bash
   python3 scripts/run_strict_pipeline.py deck.json -o final_deck.pptx --auto-fix --preview-dir ./previews --grid-overlay
   ```
   - `--auto-fix` safely repairs Every-Word Capitalization, leading zeros (`0.04`), kicker slashes, and metadata pipes without changing numbers or citations.
   - If blocked, fix EVERY numbered line in `REPAIR CHECKLIST` and re-run until `[DELIVERY APPROVED]`.
4. **Visual Inspection (When Vision Available)**: Inspect `previews/contact_sheet.png` and key slide PNGs before handing `<output.pptx>` to the user. (If running on a text-only WorkBuddy model, Gate 4's mathematical `R03-TEXT-OVERFLOW`, `R03-OVERLAP`, and 2D X+Y grid checks already guarantee spatial safety.)

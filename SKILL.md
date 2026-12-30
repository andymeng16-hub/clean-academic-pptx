---
name: clean-academic-pptx
description: >-
  Unified bilingual (EN/ZH) anti-AI-slop 12x8 grid PPTX generator and redesign skill for academic
  talks, thesis/grant defenses, research reports, and project briefings. Enforces strict 2D X+Y
  grid layout, zero cards/shadows/gradients, single-palette Rule 04 tonal ladder (<=2 auto-CJK
  free fonts), 6-layer EN+ZH Academic Humanizer, Phase 0 reviewer logic, and one unified 5-gate
  command (`run_strict_pipeline.py`) accepting .json, .html, or .pptx inputs safely on any LLM.
license: MIT
metadata:
  version: "8.1.0"
  architecture: "5-Stage Modular Architecture (`ARCHITECTURE.md`): Stage 1 Asset-First Intake & Pacing + Appearance Ledger (`asset_intake.py`) -> Stage 2 3-Direction Visual Taste Board (`direction_explorer.py`, `--explore`) -> Stage 3 Outcome-Only Contract & 6-Layer Humanizer Gates -> Stage 4 Direction B Native-Editable Research-Report / Grant-Defense Engine (`deck_to_html.py` + `html_to_pptx.py` + `ooxml_kit.py`: 100% Native Editable Structural Modules, Native OOXML Arrows, Right-Click Editable `<c:chart>`, Unified `<p:timing>` Reveal, Exact 12x8 Bounds Clamping & Post-Build Gate H5-H8 Verification) -> Stage 5 Hard Audit + Offline Interactive Rehearsal Deck (`web_rehearsal.py`, `--web-deck`)"
  standards: "International Editorial Magazine Typography, 12x8 Editorial Grid Design, Mayer Multimedia Learning (2009), Kosslyn Clear and to the Point (2007), UCSD Multimedia Best Practices, ABS 4* / UTD24 Empirical Standards, Tufte Data-Ink Discipline, think-cell Quantitative Clarity, LaTeX Beamer Structure, Academic Humanizer (MIT)"
---

# Clean Academic PPTX Skill (`clean-academic-pptx` · 研报级原生可编辑 12×8 架构 v8.0)

> **Architecture First (`v8.0.0`)** — Full 5-stage module map: [ARCHITECTURE.md](./ARCHITECTURE.md). Unified EN/ZH bilingual entry with auto-CJK free fonts, Direction B Research-Report / Grant-Defense 100% native-editable structural grammar (sharp 90° Solid Primary header bars + pure-white hairline modules + native OOXML arrows, ZERO pastel slop cards / side stripes / VS diamonds / whole-slide dead bitmaps), exact 12×8 margin clamping (`0.67..12.67 in`), and ONE command (`run_strict_pipeline.py`).

---

## 0. Minimal 3-Question Intake + Outcome-Only Contract (极简三问 + 窄桥底线分层)

**Before authoring `deck.json`**:
- **Minimal 3-Question Clarification** *(SKIP immediately if the user already supplied an outline, paper PDF, or constraints)*: ask at most once for (1) **audience & talk duration** (auto-maps pacing: `10 min ≈ 7–8 slides`, `15 min ≈ 10–11 slides`, `30 min ≈ 18–20 slides`), (2) **visual direction / palette family** (or run `--explore` to show 3 live directions), and (3) **must-keep original figures / hard constraints**.
- **Outcome-Only Contract (死红线 vs. 活手段)**:
  - **6 Unbreakable Dead Red Lines (ALL models)**: (1) 100% factual fidelity to source data; (2) zero rounded cards/shadows/gradients/title underlines; (3) ONE locked WCAG palette (`<= 2` free fonts); (4) International Magazine legibility with `0` overflow / `0` collision / `0` meta-note leaks; (5) 100% native editable `.pptx` passing all 5 gates; (6) visual inspection of rendered contact sheets before delivery.
  - **Dual Execution Track**: **Strong reasoning/vision models** compose freely across `composed_grid`, the 6 Editorial Logic Graphics, and `magazine_spread` (starting with `--explore` when aesthetic direction is open); **lightweight / text-only models** stay strictly on the **Steady Track** (human outline → whitelist `deck.json` → `run_strict_pipeline.py --auto-fix --pilot 3` → repair checklist loop).

Read [references/narrative_and_redesign_guide.md](./references/narrative_and_redesign_guide.md) and answer **4 thinking questions per slide** (stored in non-rendered `narrative_brief`):
- **A. Skeptic-Reviewer Chain (评委追问与显性瓶颈)**: What critical question does this slide answer, and what concrete bottleneck / counter-evidence motivates it (never flat textbook background)?
- **B. Non-Repetitive 4-Zone Split (四区不复读，`R06-ECHO-CHAMBER`)**: `R1` Title = neutral signpost; `R2` Lead Bullets = tension/mechanism; `R3..R7` Visual = structured proof; `R8` Takeaway = higher-level implication/transition (**NEVER paraphrase the title in the bottom takeaway**).
- **C. True Topology & Concrete Nodes (真实拓扑与具象节点，`R06-GENERIC-NODE`)**: Match layout/flowchart to the real causal or analytical structure. **NEVER write empty placeholder boxes** (`"Data Collection"`, `"Model Training"`, `"数据收集"`, `"输出结果"`). Mark missing author data `[AUTHOR INPUT NEEDED]`.
- **D. Single Visual Focal Point (唯一视觉第一落点)**: Assign ONE (max 2) Tier-2 Solid Accent focal point (`<=5%` area) so the audience knows immediately where to look.

Follow these **5 unbreakable mechanical rules** verbatim (NEVER improvise raw `python-pptx` code):

1. **ONE Unified 5-Stage Command For Everything (唯一统一入口命令 — 自动识别 `.pdf` / `.json` / `.html` / `.pptx`)**:
   ```bash
   # Stage 1 — Asset-First Intake from paper .pdf (extracts real figures, checks hero DPI, calculates talk pacing):
   python3 scripts/run_strict_pipeline.py paper.pdf -o <intake_dir> --duration 15 --mode paper_seminar

   # Stage 2 — 3-Direction Visual Taste Board (renders Cover + 1 Key Slide in 3 fresh academic styles side-by-side):
   python3 scripts/run_strict_pipeline.py <deck.json> -o <explore_dir> --explore

   # Stage 3-5 — Build Native Editable .pptx (auto-routes HTML+SVG Playwright or Pure-Python 12x8 Grid):
   python3 scripts/run_strict_pipeline.py <deck.json> -o <output.pptx> --auto-fix --preview-dir <preview_dir>

   # Power flags on the SAME command:
   #   --list-palettes                 # Print 4 Color Families (19 WCAG palettes) & 3 Canvas Modes
   #   --palette <family_or_palette>   # Lock direction (minimalist_monochrome, classic_academic, botanical_archival, tonal_azure)
   #   --native-charts                 # Emit supported bar/line/clustered/stacked charts as right-click editable PowerPoint <c:chart>
   #   --reveal --dim-after            # Enable restrained click-by-click <p:timing> progressive reveal (works on BOTH engines!)
   #   --web-deck <rehearsal.html>     # Also emit a 100% offline single-file interactive rehearsal deck (notes + timer + S-key view)
   #   --duration 15                   # Check per-slide duration_sec pacing sum against target talk length
   #   --pilot 3 --grid-overlay        # 3-slide style sign-off with 12x8 grid proof
   #   --renderer html | python        # Force HTML+SVG Chrome OR pure-Python zero-browser engine (default: auto)

   # Redesign an existing .pptx (extracts media/text, audits 2D alignment & diagnoses ADD/DELETE/MERGE/SPLIT/REORDER):
   python3 scripts/run_strict_pipeline.py <existing.pptx> -o <redesign_audit_dir> --mode paper_seminar

   # Compile custom art-directed 16:9 HTML+SVG directly (strong vision models; strict single-palette + DOM overflow audit):
   python3 scripts/run_strict_pipeline.py <art_directed.html> -o <output.pptx> --palette editorial_monograph --preview-dir <preview_dir>
   ```
   - **Hard Quarantine Loop (不达标即熔断拒交)**: If `run_strict_pipeline.py` exits non-zero, it deletes the staged file, refuses to write `<output.pptx>`, and prints a numbered `REPAIR CHECKLIST`. Fix **every** item and re-run until **`[DELIVERY APPROVED]`** (exit code `0`).
   - **Existing `.pptx` Redesign**: Never copy-paste slides 1-to-1; review `storyline_and_alignment_report.md` first and never alter the topology/straightness/meaning of an author's original diagram (`Rule B-FIG`).

2. **Pure White Default, Clean Chrome, Zero Shadows & Zero Title Underlines (纯白底・纯净页脚・零阴影・零标题横线)**:
   - Default canvas is pure `#FFFFFF`. Strip ALL top headers, banners, logos, and running footers — keep **ONLY** bottom-left bold **`Source:`** / **`Note.`** / **`注：`** and bottom-right page number (`01`, `02`, ...; `R01-HEADER-CHROME`).
   - **Zero shadows** on any shape, line, chart, image, or Office XML theme (`R01-SHADOW`, `R01-THEME-SHADOW`). **Zero horizontal lines under titles** (`R02-TITLE-UNDERLINE`). **Zero rounded cards, gradients, glows, pill tags, emojis, or 3+ KPI stacks** (`R02-AI-KPI-STACK`).
   - **2D Grid Geometry**: 1-line title (`28–32 pt`, zero content subtitle `R05-CONTENT-SUBTITLE`) centered in `R1`; content starts at `R2.5` (`row_mid(2)`); `2g = 0.40 in` breathing channel between `C1..C8` exhibit and `C9..C12` side rail (`18 pt` heading / `12.5 pt` Accent subheading / `15 pt` body). Preserve open negative space; use `image_placeholder` only when the author explicitly wants a dashed guide frame.

3. **Strict Whitelist, Unified EN/ZH Auto-CJK Fonts & Strict Rule 04 Single-Palette Lock (字段白名单・中英自动字体・严格单色板)**:
   - **FORBIDDEN KEYS**: Never emit `cards`, `boxes`, `bg_color`, `color`, `gradient`, `shadow`, `rounded`, `icon`, `badge`, `tags`, `paragraph`, `summary_banner`, or `custom_palette`.
   - **ONE `palette` or Color Family per deck (4 Selectable Color Families covering 19 WCAG Palettes — ZERO mixed palettes, ZERO rainbow hues!)**:
     When the user has not specified colors, either briefly offer these **4 Color Families** (visual chart: [palette_families_catalog.png](./assets/palette_families_catalog.png)) or auto-select the discipline-matched family. Both **Family IDs** (resolving to the `★` default) and **specific Palette IDs** are valid in `deck.json` and `--palette`:
     1. **`minimalist_monochrome`（极简画廊炭灰系 · 纯白默认）**: `editorial_monograph`★ (`#22252A` + `#C43A32`), `slate_monograph`, `crimson_consulting`, `mauve_monograph`, `alpine_violet` — modern empirical business/data storytelling, consulting, CS/engineering.
     2. **`classic_academic`（经典学院蓝红系 · 纯白权威）**: `oxford_editorial`★ (`#162B49` + `#B83A2D`), `grant_cobalt_crimson`, `cobalt_amber`, `burgundy_canon` — top-journal seminars, thesis/NSFC grant defenses, policy & finance.
     3. **`botanical_archival`（自然森系与暖纸馆藏系 · 可搭 `paper_grain`）**: `botanical_archive`★ (`#1B3B32` + `#A65D2E`), `lotus_nocturne`, `orchard_spring`, `woodland_glaucous`, `meadow_olive`, `bistre_atelier` — ESG/climate/life sciences, humanities, archival book-spread keynotes.
     4. **`tonal_azure`（静谧蓝青同色阶系 · 70-25-5 时尚比例）**: `normandy_periwinkle`★ (`#27478C` + `#3F6CC4`), `riviera_celadon`, `fjord_ultramarine`, `lagoon_impressionist` — quiet-luxury strategy briefings & multi-series tonal charts (`chart_ramp`).
     - **3 Canvas Surface Modes (三种底面模式)**: Pure White Gallery (`backdrop_mode: "solid"`, default) ｜ Archival Paper Grain (`backdrop_mode: "paper_grain"`) ｜ Dark Anchor Cover/Sidebar (`dark_canvas: true` on cover/section OR `divider: "sidebar_solid"` on 1–2 anchor slides).
     - **Strict Rule 04 Multi-Series Tonal Ladder (`v5.0.1`)**: Multi-cohort views (`table_chart_diagnosis`, `area_line_combo`, `line_series`, `bubble_matrix`, `treemap_drivers`) strictly use **1 Primary tonal ramp (`100% / 78% / 63%`, all WCAG AA) + 1 Focal Accent + `solid / dashed / bold Accent / dotted` line styles** — yellow/pink/teal/blue rainbow hues are blocked by `R04-HTML-COLOR-DRIFT`.
   - **Unified EN/ZH `font_pairing` (100% Free SIL OFL 1.1 — ZERO separate EN vs ZH branching!)**:
     - Just pick style: **`editorial_serif_sans`** (Serif Display + Sans Body, default) OR **`clean_sans`** (Modern All-Sans) OR **`classic_baskerville`**.
     - `resolve_visual_system_for_spec()` **automatically detects Chinese characters** in `deck.json` and resolves to bilingual CJK+Latin SIL OFL fonts (`Noto Serif CJK SC` + `Noto Sans CJK SC` / `Noto Sans CJK SC`), with unified CJK fallback in Matplotlib charts (`0` tofu squares). Legacy `cjk_*` keys (`cjk_editorial`, `cjk_modern_sans`, `cjk_source_han`, `cjk_crossplatform`) remain valid aliases.
   - **DIRECTION B NATIVE-EDITABLE RESEARCH-REPORT ENGINE (`v8.0.0` — 彻底清除 AI 卡片、死图截屏与尺寸错位)**:
     - **Exact 12×8 Bounds & Real PPTX Typography (`13.333 × 7.500 in`, `0.75 pt/px`)**: Clamps every shape strictly inside `C1..C12` (`0.67..12.67 in`), `R1` titles `30 pt`, cover `45 pt` (zero dashes / zero `9.8 pt` micro-labels), body `14.6–16.1 pt`, tables `13.9–15.0 pt`, footer `11.25 pt`.
     - **100% Native Editable Structural Layouts (`pics == 0`)**: `research_report_synthesis`, `editorial_parallel`, `editorial_process`, `editorial_hub`, and `editorial_pyramid` compile directly into native editable PowerPoint rectangles, textboxes, and OOXML `<a:tailEnd type="triangle"/>` arrows (ZERO whole-slide PNG screenshots, pastel slop cards, narrow side stripes, `VS` diamonds, or `01/02/03` card clichés). Only genuine empirical/scientific plots emit 300-DPI figures (`data-genuine-figure="1"`), enforced post-build by **Gates H5–H8** (`R03-HTML-BOUNDS`, `R01-HTML-ACCENT-STRIPE`, `R03-HTML-MIN-FONT`, `R03-HTML-DEAD-BITMAP`).
     - **Editorial Illustrations Inside Native Modules (`v8.1.0` — 告别纯文字空框!)**: Never build consecutive text-only box slides! Every cover, contrast module (`research_report_synthesis` / `editorial_parallel`), pipeline stage (`editorial_process`), and mechanism hub (`editorial_hub`) natively accepts **custom flat editorial pen-and-ink illustrations** (`figure_path` — auto-whitened onto `#FFFFFF` via `_img_data_uri_pure_white`, or harmonized via `redraw_illustration_lineart.py`) **OR** the 12 built-in zero-dependency palette-locked vector schematics (`schematic`: `cover_lookup_recompute`, `registry_lookup`, `physical_recompute`, `corpus_docs`, `ml_tree_embed`, `llm_schema_gate`, `taxonomy_split`, `equilibrium_scale`, `law_monitoring`, `cert_audit_seal`, `causal_shock`, `network_nodes`), keeping 100% of surrounding text, frames, and arrows natively editable.
     - **Logic × Native Direction B Structural Grammar**:
       - `research_report_synthesis`: `R1` title → flex `R2` `lead_bullets` → 2–3 sharp 90° Solid-Header white-hairline `zones` (or `table`/`chart_spec`) → optional `R8` Solid Primary bar.
       - `editorial_parallel`: `2` items (`versus`, dual framed modules), `3` items (horizontal banded research ledger), `4–6` items (`matrix`, sharp 90° grid).
       - `editorial_hub`: `diverge` / `converge` — white-hairline branch rows + Solid code blocks + orthogonal native OOXML bracket/arrow + framed Synthesis Hub.
       - `editorial_process` / `tonal_chevron_flow`: `3–5` native framed stages (+ optional bottom `output` strip) linked by native OOXML arrows + `R8` bar.
       - `editorial_pyramid`: `up` / `down` — stepped native Primary/Accent bars + native arrows + white-hairline tier boxes; `editorial_cycle`: concentric orbital ring.
       - `magazine_spread`: `43% / 57%` spread pairing `63–72 pt` `hero_stat` + `side_metrics` against right-side exhibits (`--native-charts` eligible).
       - `composed_grid`: compose `composition` (`split_65_35 | split_35_65 | split_50_50 | stack_top_bottom | grid_2x2 | columns_3 | full`) × `divider` (`whitespace | hairline | sidebar_solid`) × `zones[].surface` (`open | outlined | framed | dashed | solid_primary`) × payload + optional `bottom_strip`.
   - **31 Exact `layout` Enums (19 core layouts incl. `research_report_synthesis`, `magazine_spread`, & `composed_grid` auto-render via Native Editable HTML→Chrome→PPTX by default!)**: **`research_report_synthesis`**, **`magazine_spread`**, **`composed_grid`**, `cover_editorial`, `section_monolith`, `dark_sidebar_split`, `thesis_asymmetric_split`, `empirical_figure_dominant`, `booktabs_table_spread`, `equation_derivation`, `two_column_contrast`, `horizontal_ledger`, `kpi_metric_lead`, `matrix_framework`, `timeline_process`, `conclusion_synthesis`, `gantt_roadmap`, `wbs_hierarchy`, `cpm_network`, `raci_matrix`, `stage_gate`, `multi_panel_charts`, `kpi_architecture_split`, `small_multiples_grid`, `executive_matrix_summary`, `strategy_evidence_split`, `swimlane_strategy_matrix`, `team_platform_grid`, `regression_visual_split`, `table_chart_diagnosis`, `curve_minibar_dashboard`.
   - **38 Exact `chart_spec.type` Enums**: **`editorial_parallel`**, **`editorial_hub`**, **`editorial_process`**, **`editorial_cycle`**, **`editorial_pyramid`**, `editorial_cover_plate`, `sankey_flow`, `thin_ring_donut`, `regional_corridor_map`, **`tonal_chevron_flow`**, `radar_multi_dim`, `bar_comparison` *(supports `orientation: "vertical"`, curved chart-to-callout arrow `callout_box`, and focal Accent oval `highlight_ring`)*, `line_series` *(supports focal Accent oval `highlight_ring`)*, `event_study`, `marginal_effects_jn`, `inverted_u`, `forest_robustness`, `waterfall_bridge`, `stacked_bar_cagr`, `clustered_diff_bar`, `marimekko`, `butterfly_tornado`, `combo_bar_line`, `line_target_band`, `donut_small_multiples`, `area_line_combo`, `bubble_matrix`, `treemap_drivers`, `evm_burndown`, `risk_matrix`, `venn_three_way`, `causal_loop_diagram`, `harvey_ball_matrix`, `research_roadmap_flow`, `mechanism_architecture_flow`, `hanging_baseline_bar`, `node_link_metrics`, `stacked_winner_minibars`.
   - **5-Tier Sharp 90° Box Grammar**: Use `frame_style: "framed"` (content-hugging height, solid Primary/Accent header bar + crisp hairline white/tinted body; zero gradients/rounded corners/shadows) for grant/report synthesis, or `frame_style: "open"` for minimalist seminars. Set `figure_style: "line_art"` to de-AI-ify glossy illustrations into flat palette-matched line art.

4. **Humanized Neutral Academic Voice, Binary Text Form & Clean Punctuation (去 AI 化・学术中性・二元语体・洁净标点)**:
   - **Neutral Signpost Titles (ZERO Metaphors, `R06-METAPHOR`)**: Plain academic titles (`Introduction: ...`, `Main Results: ...`, `引言：...`, `基准回归：...`, `机制检验：...`, `结论：...`). Ban `pillar`, `engine`, `lever`, `anchor`, `bridge`, `drag`, `bottleneck`, `roadmap`, `赛道`, `基座/底座`, `引擎`, `跃迁`, `杠杆` (except `财务杠杆`), `锚点`, `画像`, `领跑`, `落地`.
   - **Strict Binary Form**: Phrases (`title`, `kicker`, headers) = nominal phrase ONLY, **Every English Word Capitalized**, no trailing period. Complete sentences ONLY inside LaTeX Beamer `bullets` (`{"lead_in": "Phrase", "text": "Complete sentence."}`) or `side_blocks`, `<= 4` bullets per zone, `<= 28` EN words / `<= 55` ZH chars. Fix orphan 1-word / 1–2-char trailing lines (`R03-ORPHAN-LINE`).
   - **ZERO Meta-Production / Design Notes on Slides (`R06-META-LEAK` — 严禁把 PPT 制作备注放到页面上!)**: Audience-facing slides (titles, bullets, marginalia, callouts, `source` footers) must contain **100% genuine scholarly/domain content and real data sources ONLY**. **NEVER** mention palettes, hex codes, fonts, grid rules, `"零渐变/零阴影"`, `"单一色板"`, `"自动编译为 PPTX"`, `"版式示范"`, `"示范数据"`, or tool names (`WorkBuddy`, `HTML+SVG`, `Playwright`) on any slide — put design reasoning ONLY in `narrative_brief` and speaker prompts ONLY in `speaker_notes`!
   - **Clean Punctuation (`ST-06`) & Leading Zeros**: Always write `0.04`, `-0.04`, `p < 0.01` (NEVER `.04`); **ZERO** arrows (`->`/`→`), prose slashes (`/`/`／`, allowed only for `dY/dX`, `元/吨`, URLs), dashes (`—`/`--`/`–`/` - `), prose semicolons (`;` only in APA multi-citations), mid-sentence bullet colons, or EN/ZH AI clichés (`delve`, `pivotal`, `leverage`, `赋能`, `抓手`, `闭环`, unsupported `显著`).

5. **Cognitive Accessibility & Visual Proof (投影舒适字号・无障碍・视觉回检)**:
   - Chart internals `14.5 pt` title / `12.5 pt` axis & nodes / `11.5 pt` ticks; raster images `>= 110 DPI` (`R03-IMAGE-UPSCALE`); automatic OOXML screen-reader `Alt Text` (`R04-ALT-TEXT`); optional `progressive_reveal` + `dim_after_reveal` (`<p:timing>`). Put full talk scripts in `speaker_notes`, never crammed onto slides.
   - Visually inspect `previews/contact_sheet.png` (or Chrome + PPTX round-trip sheets) before delivery; on text-only models, Gate 4's mathematical `R03-TEXT-OVERFLOW`, `R03-OVERLAP`, and 2D grid checks guarantee spatial safety.

---

## 1. Six Automated Rules & 4 Unified Reference Guides (六大自动化闸门与四份统一手册)

| Rule | Automated Hard Gates | Read On Demand |
|---|---|---|
| **R01–R02** Open Typography, Zero Cards/Shadows/Slop/Title Lines | `R01-ROUNDED`, `R01-SHADOW`, `R01-THEME-SHADOW`, `R01-HEADER-CHROME`, `R02-GRADIENT`, `R02-TITLE-UNDERLINE`, `R02-AI-KPI-STACK`, `R02-LINE-CLUTTER` | [references/visual_and_rendering_guide.md](./references/visual_and_rendering_guide.md) |
| **R03** 2D 12×8 Grid, DPI, Orphan & Overflow Guard | `R03-GRID-X-OFF`, `R03-GRID-Y-OFF`, `R03-ENVELOPE-DRIFT`, `R03-MIN-FONT`, `R03-IMAGE-UPSCALE`, `R03-ORPHAN-LINE`, `R03-OVERLAP`, `R03-TEXT-OVERFLOW`, `R03-DOM-OVERFLOW` | [references/layout_and_chart_guide.md](./references/layout_and_chart_guide.md) & [templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json) |
| **R04** Strict Single-Palette Tonal Lock, Auto-CJK Fonts & Alt Text | `R04-COLOR-DRIFT`, `R04-HTML-COLOR-DRIFT`, `R04-FONT-LIMIT`, `R04-ALT-TEXT` | [references/visual_and_rendering_guide.md](./references/visual_and_rendering_guide.md) |
| **R05** Independent Layouts & Zero Content Subtitles | `R05-CONTENT-SUBTITLE`, `R05-CONSECUTIVE-DUP`, `R05-LOW-DIVERSITY`, `R05-CLICHE-3COL-BANNER` | [references/layout_and_chart_guide.md](./references/layout_and_chart_guide.md) & [templates/deck_spec_schema.json](./templates/deck_spec_schema.json) |
| **R06** Phase 0 Logic, EN+ZH Humanizer & ST-06 Punctuation | `R06-ECHO-CHAMBER`, `R06-GENERIC-NODE`, `R06-METAPHOR`, `R06-LEADING-ZERO`, `R06-ARROW`, `R06-SLASH`, `R06-DASH`, `R06-SEMICOLON`, `R06-PROSE-COLON` | [references/writing_and_humanizer_guide.md](./references/writing_and_humanizer_guide.md), [references/narrative_and_redesign_guide.md](./references/narrative_and_redesign_guide.md), & [examples/humanizer_slide_before_after.md](./examples/humanizer_slide_before_after.md) |

- **16:9 Visual Grid & Drafting Guides**: [blueprint_slide_grid_spec.png](./assets/grid_blueprints/blueprint_slide_grid_spec.png) · [blueprint_page_geometry.png](./assets/grid_blueprints/blueprint_page_geometry.png) · [blueprint_chart_geometry.png](./assets/grid_blueprints/blueprint_chart_geometry.png)
- **Legal & Academic Compliance**: [DISCLAIMER.md](./DISCLAIMER.md)

# Master 12×8 Grid, 28 Layouts & 32 Charts/SVGs Guide (`layout_and_chart_guide.md`)

> **Unified Single Source of Truth (`v5.1.0`)** ｜ Consolidates the 12×8 grid math, all 28 layout archetypes, all 32 charts & parametric SVGs, and PM/think-cell diagrams into one authoritative reference.
> Machine-readable coordinate mirror: [templates/grid_blueprint_registry.json](../templates/grid_blueprint_registry.json) ｜ Visual 16:9 blueprint sheets: [assets/grid_blueprints/](../assets/grid_blueprints/)


---

## Part 1 — Master 12×8 Grid Blueprints, 28 Layouts & 32 Charts/SVGs (全局 12×8 网格定位与标准制图法)

> **Single Source of Truth (`v5.0.0`)** ｜ Machine-readable mirror: [templates/grid_blueprint_registry.json](../templates/grid_blueprint_registry.json) ｜ 16:9 Slide Grid & Geometric Layout Guides: [assets/grid_blueprints/](../assets/grid_blueprints/) (`scripts/render_grid_blueprints.py`)
>
> 本规范用**严格 12×8 二维栅格坐标法**永久固化了本 Skill 全部 **28 种页面版式** 与 **32 种图表/参数化编辑风 SVG** 的**标准定位坐标、五级方框语义语法、实体锁定语义配色、字号层级、间距留白与标准制图方法**。支持三轨渲染引擎（HTML+SVG 自由高定 / WorkBuddy `deck.json`→HTML+SVG / 纯 Python 兜底）。

---

### 1. Master 16:9 Canvas & 12×8 Grid Coordinate Table (基准画布与全局坐标表)

- **Canvas**: `13.3333 in × 7.5000 in` (`960 pt × 540 pt`, `16:9`) ｜ **Default Paper**: Pure White **`#FFFFFF`**
- **Horizontal Margins**: `margin_x = 0.6667 in` (`48 pt`) ｜ **Printable Width**: `12.0000 in`
- **Columns (`12`)**: `col_width = 0.8167 in` ｜ `col_gutter = 0.2000 in` ｜ **Split Two-Gutter Gap (`C8`–`C9`)**: **`2 × col_gutter = 0.4000 in`**
- **Rows (`8`)**: `content_top = 0.5000 in`, `content_bottom = 6.8000 in`, `row_height = 0.6563 in`, `row_gutter = 0.1500 in`
- **Half-Row Editorial Rails**: **`R2.5 = 1.6344 in`** (True content start — 50% midpoint of `R2`), **`R4.5 = 3.2469 in`**, **`R6.5 = 4.8594 in`**
- **Chrome Rules (Rule 0)**:
  - **Top Header**: **ZERO** (`R01-HEADER-CHROME` — no top kicker text, no top rule, no university banner/logo).
  - **Content Subtitle**: **ZERO** (`R05-CONTENT-SUBTITLE` — allowed ONLY on `cover_editorial`).
  - **Title Underline**: **ZERO** (`R02-TITLE-UNDERLINE`) ｜ **All Shadows**: **ZERO** (`R01-SHADOW`, `R01-THEME-SHADOW`, `theme*.xml` stripped).
  - **Footer (`y = 7.0278 in`)**: Left `C1..C10` **`Source:`** / **`Note.`** (prefix **Bold**, trailing prose Regular `10.0–10.5 pt`) ｜ Right `C11..C12` 2-digit page number (`01`, `02`, `11.0 pt`) ONLY.

#### Exact Column & Row Coordinates (`inches`)

| Column | Left | Right | Row | Top | 50% Mid (`row_mid`) | Bottom |
|---|---:|---:|---|---:|---:|---:|
| `C1` | `0.6667` | `1.4833` | `R1` (Title centered) | `0.5000` | `0.8281` | `1.1563` |
| `C2` | `1.6833` | `2.5000` | **`R2` (`R2.5` start)** | `1.3063` | **`1.6344`** | `1.9625` |
| `C3` | `2.7000` | `3.5167` | `R3` | `2.1125` | `2.4406` | `2.7688` |
| `C4` | `3.7167` | `4.5333` | **`R4` (`R4.5` rail)** | `2.9188` | **`3.2469`** | `3.5750` |
| `C5` | `4.7333` | `5.5500` | `R5` | `3.7250` | `4.0531` | `4.3813` |
| `C6` | `5.7500` | `6.5667` | **`R6` (`R6.5` rail)** | `4.5313` | **`4.8594`** | `5.1875` |
| `C7` | `6.7667` | `7.5833` | `R7` | `5.3375` | `5.6656` | `5.9938` |
| `C8` | `7.7833` | `8.6000` | `R8` | `6.1438` | `6.4719` | `6.8000` |
| `C9` | `8.8000` | `9.6167` | — | — | — | — |
| `C10` | `9.8167` | `10.6333` | — | — | — | — |
| `C11` | `10.8333` | `11.6500` | — | — | — | — |
| `C12` | `11.8500` | `12.6667` | — | — | — | — |

#### 16:9 Slide Grid, Side-Rail Subheading & Geometric Layout Guides (16:9 幻灯片网格与几何排版指南)

1. **Side-Rail Typography Hierarchy (侧栏副标题与正文精确字号规范)**:
   - Main slide title: **`28.0–32.0 pt`** Serif Bold (`R1` vertically centered, 1 line, zero slide-top subtitle via `R05-CONTENT-SUBTITLE`).
   - Inside **side rails (`C9..C12`) or split columns**, structured side-rail subheadings are explicitly supported via `side_blocks[*].subhead`, `right_subtitle`, or `left_subtitle`:
     - **Side Heading**: **`18.0 pt`** Display/Serif Bold (`Primary`, line-height `1.06`, `2 pt` after)
     - **Side Subheading**: **`12.5 pt`** Sans Bold (`Accent`, uppercase `+60` tracking EN / regular tracking ZH, `4 pt` after — meets the `>= 12.5 pt` Duarte/WCAG projection floor!)
     - **Side Body**: **`15.0 pt`** Sans Regular (`Ink`, line-height `1.16`; Beamer `bullets` **`15.5 pt` L1 / `14.5 pt` L2**)
     - **Inter-Block Divider**: **`0.50 pt`** whisper hairline at `R4.5 - 0.5·rg` (`3.37 in`) and `R6.5 - 0.5·rg` (`4.91 in`)
2. **Chart & Diagram Projection Typography (`chart_factory.py` at 1:1 physical inches, 300 DPI)**:
   - **Chart Panel Title**: **`14.5 pt`** Bold Primary ｜ **Axis Labels & Diagram Nodes**: **`12.5 pt`** ｜ **Ticks, Direct Values & Legends**: **`11.5 pt`** ｜ **Sub-Node Units / Dense Notes**: **`10.6–11.0 pt`**.
3. **Visual 16:9 Layout & Geometric Guides (`assets/grid_blueprints/`, generated via [`scripts/render_grid_blueprints.py`](../scripts/render_grid_blueprints.py))**:

- **Guide 01 — 16:9 Slide Grid Layout & Side-Rail Typography Specification**:
  ![Guide 01 — 16:9 Slide Grid Layout Specification](../assets/grid_blueprints/blueprint_slide_grid_spec.png)
- **Guide 02 — 16:9 Slide Page Geometric Layout Guide (Euclidean Golden Split, Villard Thirds, Tangent Circles, Polar Crosshair, Rhythm Circles, Waist Symmetry)**:
  ![Guide 02 — 16:9 Slide Page Geometric Layout Guide](../assets/grid_blueprints/blueprint_page_geometry.png)
- **Guide 03 — Chart & Diagram Geometric Drafting Guide (Venn, Causal Loop, Radar, Harvey Ball, Event Study, Waterfall)**:
  ![Guide 03 — Chart & Diagram Geometric Drafting Guide](../assets/grid_blueprints/blueprint_chart_geometry.png)
- **Hero Split-Exhibit Blueprint (`empirical_figure_dominant`, 1600×900)**:
  ![Hero Figure Split 16:9 Blueprint](../assets/grid_blueprints/blueprint_hero_figure_split.png)
- **Hero Booktabs Table + Side Metrics Blueprint (`booktabs_table_spread`, 1600×900)**:
  ![Hero Booktabs Table 16:9 Blueprint](../assets/grid_blueprints/blueprint_hero_table_metrics.png)
- **Sheet 1 / 4 — Academic Core Layouts (01–06)**:
  ![Sheet 1 Academic Core Blueprints](../assets/grid_blueprints/blueprint_sheet_01_academic_core.png)
- **Sheet 2 / 4 — Academic Analytical Layouts (07–12)**:
  ![Sheet 2 Academic Analytical Blueprints](../assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png)
- **Sheet 3 / 4 — Project Management Native Vector Layouts (13–17) + Spec Card**:
  ![Sheet 3 PM Vector Blueprints](../assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png)
- **Sheet 4 / 4 — Multi-Panel, Consulting Matrix, Research-Report & Compound Data-Viz Layouts (18–28)**:
  ![Sheet 4 Multi-Panel & Compound Blueprints](../assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)

---

### 2. Standard Grid Blueprints for ALL 28 Slide Layouts (28 种页面版式标准定位表)

#### A. Academic Narrative Archetypes (1–12)

| # | Layout ID | Title Slot (`Cols × Rows`, Size) | Primary Content Grid (`Cols × Rows`) | Secondary / Rail Grid (`Cols × Rows`) | Mandatory Grid & Typography Constraints |
|---|---|---|---|---|---|
| 1 | `cover_editorial` | `C1..C9 × R2..R4` (`44 pt`) | Optional Subtitle `C1..C8 × R5..R6` (`18 pt`); Author `C1..C7 × R7..R8` (`12.5 pt`) | Venue `C9..C12 × R7..R8` (`11.5 pt`) or Full-Bleed Photo `C9..C12` | ONLY layout allowed a `subtitle`; `>= 40%` negative space; zero cards/glassmorphism. |
| 2 | `section_monolith` | `C5..C11 × R2..R4` (`36 pt`) | Giant Numeral `C1..C3 × R2..R5` (`88 pt`) + `0.75 pt` vertical hairline at `gutter_x(3)` | Optional `scope_bullets` `C5..C11 × R5..R7` (`16.5 pt`) | Zero subtitle; visual breather `>= 40%` whitespace. |
| 3 | `thesis_asymmetric_split` | `C1..C4 × R1..R4` (`27 pt`) | Right Header `C6..C12 × R1` (`18 pt`) + Beamer Bullets `C6..C12 × R2..R8` (`16.5 pt` / `14.5 pt`) | Left Metadata `C1..C4 × R6..R8` (`11.5 pt`); **`C5` open void** | Zero vertical wall line in `C5`; `<= 4` bullets. |
| 4 | `empirical_figure_dominant` | `C1..C12 × R1` centered (`26.5–29 pt`) | Exhibit `C1..C8 (-1 gutter = 7.73 in) × R2.5..R8` (`4.92 in` tall); or `C1..C12` if no rail; or `C5..C12` if `mirror: true` | `C9..C12`: 3 equal `side_blocks` (`R2.5`, `R4.5`, `R6.5`, `17.5/10.5/14.5 pt`) OR KPI (`R2.5..R4.3`) + Bullets (`R4.5..R8`, `15.5 pt`) | **2-gutter (`0.40 in`) gap** between `C8` and `C9`; strict top envelope lock (`R03-ENVELOPE-DRIFT`); zero orphan words (`R03-ORPHAN-LINE`). |
| 5 | `booktabs_table_spread` | `C1..C12 × R1` centered (`26.5–29 pt`) | Three-Line Booktabs Table `C1..C12` (or `C1..C8 - 1 gutter` w/ `side_metrics`) × `R2.5..R5.8` (`15/14.5 pt` if `<= 4` rows, `13/12 pt` if `>= 5` rows) | Optional `<= 2` `side_metrics` `C9..C12` (`R2.5..R4.3` & `R4.5..R5.8`, `38/14 pt`); Takeaways `C1..C12 × R6.5..R8` (`15.5 pt`) | **2-gutter gap** between table & `side_metrics`; strict top & bottom envelope lock; zero vertical table borders. |
| 6 | `equation_derivation` | `C1..C10 × R1` (`23–28 pt`) | Equation `C1..C7 × R2..R3` (`19 pt` / 300-DPI LaTeX PNG) + Notation `C1..C7 × R4..R8` (`18/15.5 pt`) | Identifying Assumptions `C8..C12 × R2..R8` (`18/15.5 pt`) | Zero horizontal rule under title; zero vertical wall line. |
| 7 | `two_column_contrast` | `C1..C9 × R1` (`26 pt`) | Left Column `C1..C5 × R2..R8` (`18 pt` muted header, `15.5 pt` bullets) | Right Focal Column `C7..C12 × R2..R8` (`18 pt` accent header, `16.5 pt` bullets); **`C6` open void** | Asymmetric `5 : 6` polarity; zero vertical wall line in `C6`. |
| 8 | `horizontal_ledger` | `C1..C9 × R1..R2` (`26 pt`) | 2–4 Open Horizontal Rows across `C1..C12`: `C1` Index (`24 pt` accent), `C2..C4` Label (`16.5 pt`), `C5..C12` Bullets (`16.5 pt`) | Optional `meta_phrase` `C10..C12 × R1..R2` (`11.5 pt`) | Only `0.5 pt` inter-row hairlines (`idx > 0`) + `1.0 pt` bottom closure at `R8` (zero top line below title). |
| 9 | `kpi_metric_lead` | `C1..C10 × R1..R2` (`26 pt`) | Left `<= 2` Hero Metrics `C1..C5 × R3..R8` (`42–46 pt` value, `15 pt` label, `12.5 pt` note) | Right Narrative `C7..C12 × R3..R8` (`18 pt` header, `16.5 pt` bullets); **`C6` open void** | Strictly `<= 2` metrics (bans 3+ AI KPI stacks, `R02-AI-KPI-STACK`). |
| 10 | `matrix_framework` | `C1..C10 × R1` (`26 pt`) | 4 Open Quadrants `C2..C6 | C8..C12 × R3..R5 | R6..R8` (`16 pt` title, `14.5 pt` bullets) | X-axis `C2..C12 × R2`, Y-axis `C1 × R3..R8`; `0.75 pt` crosshair at `C7` center & `gutter_y(5)` | Zero enclosed card borders around quadrants. |
| 11 | `timeline_process` | `C1..C10 × R1` (`26 pt`) | 3–4 Equal Columns across `C1..C12`: Period `R2` (`9.5 pt`), Title `R3` (`13.5 pt`), Bullets `R4..R8` (`14.5–15.5 pt`) | Single `1.25 pt` Horizontal Axis at `gutter_y(3)` with focal accent tick marks | Linear left-to-right reading flow. |
| 12 | `conclusion_synthesis` | `C1..C7 × R1..R2` (`30 pt`) | Takeaways & Limitations `C1..C7 × R3..R8` (`16.5 pt` Beamer bullets) | Upper Void `C9..C12 × R1..R4`; Contact/Replication `C9..C12 × R5..R8` (`13.5/11.5 pt`); **`C8` void** | Replaces standalone "Thank You" slide so findings stay visible during Q&A. |

#### B. Native-Vector Project Management Archetypes (13–17)

| # | Layout ID | Title Slot | Primary Grid Composition | Constraints |
|---|---|---|---|---|
| 13 | `gantt_roadmap` | `C1..C9 × R1` (`19.5–23.5 pt`) | Header `R2` (`C1..C4` stub, `C5..C12` `Q1..Q8` locked 1-to-1); Task Bars `R3..R6` (or `R3..R8`); Takeaways `C1..C12 × R7..R8` (`12 pt`) | Flat rectangular duration bars (zero rounded corners/shadows); `<= 0.18 in` accent diamond milestones. |
| 14 | `wbs_hierarchy` | `C1..C12 × R1` (`22.5 pt`) | Root `C4..C9 × R2` (`13.5 pt`) + Orthogonal Stem & Bus + 3–4 Open Work Packages across `C1..C12 × R3..R8` (`10–10.8 pt`) | Zero boxed cards; pure orthogonal hairlines. |
| 15 | `cpm_network` | `C1..C9 × R1` (`24 pt`) | 4-Stage × 2–3-Lane Activity Nodes across `C1..C12 × R2..R6`; Takeaways `C1..C12 × R7..R8` (`12 pt`) | Orthogonal right-angle connectors (`1.6 pt` accent critical path, `0.75 pt` muted float). |
| 16 | `raci_matrix` | `C1..C8 × R1` (`24 pt`) | Booktabs Table `C1..C12 × R2..R6` + Legend `C9..C12 × R1` + Takeaways `C1..C10 × R7..R8` (`12 pt`) | `R` Bold Accent, `A` Bold Primary, `C/I` Muted; zero vertical borders or colored pills. |
| 17 | `stage_gate` | `C1..C10 × R1` (`24 pt`) | 3–4 Equal Stages across `C1..C12`: Gate Tag `R2` (`9.5 pt`), Title `R3` (`13–15 pt`), Criteria `R4..R8` (`11.2–12 pt`) | `1.4 pt` tall vertical accent Gate Hairlines in inter-stage gutters (`R2..R8`). |

#### C. Multi-Panel, Architecture, Consulting Strategy, Research-Report & Compound Data-Viz Archetypes (18–28)

| # | Layout ID | Title Slot | Primary Grid Composition | Constraints |
|---|---|---|---|---|
| 18 | `multi_panel_charts` | `C1..C10 × R1` (`24 pt`) | `columns_2`: `C1..C6 | C7..C12` (`R2` hdr, `R3..R6` fig, `R7..R8` bullets); `columns_3`: `C1..C4 | C5..C8 | C9..C12`; `rail_plus_panels`: `C1..C4` rail + `C5..C8 | C9..C12` charts | Identical y-axis/title baselines across sibling panels. |
| 19 | `kpi_architecture_split` | `C1..C10 × R1` (`24 pt`) | Left `C1..C3 × R2..R8` (`<= 2` KPIs or concise bullets, `C4` void); Right `C5..C12 × R2..R8` (3–4 horizontal open layers: `C5..C6` label + `C7..C12` sub-cols) | Zero shaded box cards; layers separated by top hairlines only. |
| 20 | `small_multiples_grid` | `C1..C10 × R1` (`24 pt`) | Optional Top Synthesis `C1..C12 × R2` (`11.6 pt`); 2×2 Equal-Scale Charts `C1..C6 | C7..C12 × R3..R5 | R6..R8` | Shared axis scales across all 4 panels. |
| 21 | `executive_matrix_summary` | `C1..C10 × R1` (`21–24 pt`) | Top 3 Diagnostics `C1..C4 | C5..C8 | C9..C12` (`R2..R4`) -> `R5` Thesis Band (`1.5 pt` accent rule) -> Bottom 3 Pillars on **exact same columns** (`R6..R7`) -> `R8` Spanning Foundation | Vertical column rails align 100% from top diagnostic through bottom pillar. |
| 22 | `strategy_evidence_split` | `C1..C10 × R1` (`21–24 pt`) | Left `C1..C5` (Top Table `R2..R4` + Bottom Table/Bullets `R5..R8`); **`C6` void**; Right `C7..C12` (Top Table `R2..R4` + Bottom `C7..C9` Bullets & `C10..C12` `venn_three_way`) | Compact booktabs tables (`11.2/10.8 pt`); zero vertical walls. |
| 23 | `swimlane_strategy_matrix` | `C1..C10 × R1` (`21–24 pt`) | Left `C1..C7` (`R2` header + 3 equal swimlanes `R3..R4`, `R5..R6`, `R7..R8`: `C1..C2` track label + `C3..C7` bullets); **`C8` void**; Right `C9..C12` (`R2..R4` + `R5..R8` dual strategy blocks) | Zero horizontal underline under right-rail title. |
| 24 | `research_report_synthesis` | `C1..C12 × R1` (`26–29 pt`) | **3-Part Argument-First Flow**: `R2` 1–2 concise synthesis lead bullets (`13.8 pt`) -> `R3..R7` full-width `research_roadmap_flow`, `mechanism_architecture_flow`, dual `panels`, or `figure_style: "line_art"` redrawn illustration -> `R8` hairline-anchored, outlined, or solid takeaway (`13.5 pt`) | Strictly **ZERO gradients, ZERO drop shadows, ZERO rounded corners**. |
| 25 | `team_platform_grid` | `C1..C12 × R1` (`26–29 pt`) | `R2` optional synthesis lead bullets (`13.6 pt`) -> `R3..R6` 3 or 4 equal open or content-hugging framed columns -> `R7..R8` hairline-anchored or framed facility/platform strip (`12.2/10.8 pt`) | Framed boxes automatically hug content height (zero empty dead-air voids); zero rounded cards/pills. |
| 26 | `regression_visual_split` | `C1..C12 × R1` (`26–28 pt`) | Minimalist architectural 2-column split (`R2.5` top rule + `gutter_x(6)` vertical rule): Left `C1..C6` (2 KPIs `R3..R4` + `hanging_baseline_bar` `R5..R8`); Right `C7..C12` (`node_link_metrics` `R3..R6` + interpretive takeaway `R7..R8`) | Pure gallery white canvas, whisper `0.65 pt` dividers, zero cards. |
| 27 | `table_chart_diagnosis` | `C1..C12 × R1` (`26–27.5 pt`) | Top `C1..C12 × R2..R4` winner-cell-highlighted Booktabs table -> Bottom-Left `C1..C6 × R5..R8` entity-locked `bubble_matrix` or `area_line_combo` -> Bottom-Right `C7..C12 × R5..R8` 2×2 sharp 90° diagnosis tiles | Strictly locked 1-Primary tonal ladder + 1 Focal Accent (`solid / dashed / bold Accent / dotted`, zero rainbow hues) synchronized across table, chart, and tiles; continuous Booktabs midrule. |
| 28 | `curve_minibar_dashboard` | `C1..C12 × R1` (`26–27.5 pt`) | `R2.5` 3 flat mist header bars -> Left `C1..C6 × R3..R8` multi-curve `line_series` with curved-arrow `annotations` -> Mid `C7..C9 × R3..R8` `stacked_winner_minibars` -> Right `C10..C12 × R3..R8` 2–3 entity-coded takeaway cards | Only stage winners light up in middle mini-bars while non-winning peers recede to `#DCDFE5`. |
| 29 | `dark_sidebar_split` | Left 31% full-bleed solid Primary sidebar (`0..4.10 in`) | Left solid Primary column (white stacked title + 2–3 hairline-separated KPI blocks) -> Right 69% pure white exhibit (`C5..C12 × R1..R6`) + bottom 2-column Accent focal ratio (`bottom_metric`) & `implication` strip | Institutional dark-sidebar analytical spread (`v5.2.0`, HTML+SVG native & Python fallback). |
| 30 | `composed_grid` | `C1..C12 × R1` (or left monolith in `sidebar_solid`) | **4-Axis Compositional Paradigm (`v5.3.0`)**: freely compose 2–4 `zones` across `composition` (`split_65_35`, `split_35_65`, `split_50_50`, `stack_top_bottom`, `grid_2x2`, `columns_3`, `full`) × `divider` (`whitespace`, `hairline`, `sidebar_solid`) × `zone.surface` (`open`, `tinted`, `outlined`, `dashed`, `solid_primary`) × evidence payload (`chart_spec`, `table`, `bullets`, `metrics`, `layers`, `marginalia`, `text`) + optional `bottom_strip`. | First-principles editorial composition — eliminates mechanical template cloning while locking 100% of Rule 01–06 constraints. |

---

### 3. Standard Grid Drafting Methods for ALL 32 Charts, Flowcharts & Parametric Editorial SVGs (32 种图表与编辑风 SVG 标准制图法与落位表)

All 32 charts render either as **single-palette-locked inline `<svg>` (3× Retina ~288–300 DPI via [scripts/svg_factory.py](../scripts/svg_factory.py) + Playwright Chrome)** or at **300 DPI via [scripts/chart_factory.py](../scripts/chart_factory.py)** with zero top/right spines, zero drop shadows, zero boxed legends, locked palette tokens, and strict leading-zero decimals (`0.04`, `-0.04`).

#### A. ABS 4* / UTD24 Econometric & Core Quantitative Charts (1–6)

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Drafting Method & Required Keys |
|---|---|---|---|
| 1 | `event_study` | `empirical_figure_dominant` (`C1..C8 - 1g × R2.5..R8`, `7.73 × 4.92 in`) | Dashed `0.00` line, vertical policy cutoff, 95% CI whiskers, muted pre-period vs accent post-period dots, direct Wald pre-trend `p` label. Keys: `periods`, `estimates`, `ci_low`, `ci_high`. |
| 2 | `marginal_effects_jn` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Brambor et al. (2006) marginal effect `dY/dX` + 95% CI ribbon + dashed `0.00` + lower-22% `twinx` moderator density histogram + vertical J-N cutoff `Z*`. Keys: `z_grid`, `marginal_effect`, `ci_low`, `ci_high`. |
| 3 | `inverted_u` | `empirical_figure_dominant` (`7.73 × 4.92 in`) or `multi_panel_charts` (`5.90 × 2.92 in`) | Haans et al. (2016) predicted curve + 95% CI ribbon + X density histogram + turning point `X*` with Fieller 95% CI bracket + Lind-Mehlum U-test `p`. Keys: `x_grid`, `y_pred`, `ci_low`, `ci_high`. |
| 4 | `forest_robustness` | `empirical_figure_dominant` or `multi_panel_charts` | Horizontal specification-curve forest plot around dashed `0.00` null line, 95% CI bars, accent baseline dot, right-aligned leading-zero estimates. Keys: `models`, `estimates`, `ci_low`, `ci_high`. |
| 5 | `bar_comparison` | `empirical_figure_dominant` or `multi_panel_charts` | Flat vertical/horizontal solid bars (zero border/shadow), muted peers vs 1 accent focal bar, direct value labels. Keys: `labels`, `values`. |
| 6 | `line_series` | `empirical_figure_dominant` or `small_multiples_grid` (`5.90 × 2.15 in`) | Clean multi-line series (`2.2 pt` accent focal vs `1.5 pt` muted peers), direct right-endpoint labels (no legend box). Keys: `x`, `series`. |

#### B. think-cell & PwC Strategy& Executive Models (7–15)

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Drafting Method & Required Keys |
|---|---|---|---|
| 7 | `waterfall_bridge` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Primary start/end totals, accent positive / muted negative steps, dashed step connectors, signed leading-zero labels (`+0.14`, `-0.04`), overhead total-delta orthogonal arrow. Keys: `steps`. |
| 8 | `stacked_bar_cagr` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Tonal/monochromatic stacked bars, totals above bars, interior segment labels, direct right-edge series labels, overhead orthogonal CAGR / level-difference arrows. Keys: `categories`, `series`. |
| 9 | `clustered_diff_bar` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Paired primary baseline vs accent treated bars with overhead pairwise orthogonal delta brackets (`+0.18***`). Keys: `categories`, `baseline`, `focal`. |
| 10 | `marimekko` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Variable-width 100% stacked Mekko columns (share `%` on top, composition inside), crisp paper-color hairlines, direct right labels. Keys: `columns`, `segments`. |
| 11 | `butterfly_tornado` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Centered `0.00` axis with horizontal downside (primary/muted) vs upside (accent) sensitivity bounds and direct endpoint values. Keys: `labels`, `low_values`, `high_values`. |
| 12 | `combo_bar_line` | `empirical_figure_dominant` or `multi_panel_charts` | Monochromatic primary columns (left axis) + overlaid accent line (`twinx` right axis) with direct callouts. Keys: `categories`, `bar_values`, `line_values`. |
| 13 | `line_target_band` | `empirical_figure_dominant` or `multi_panel_charts` | Single executive trend line over shaded horizontal `[band_low, band_high]` target zone + accent ring circling focal point. Keys: `x`, `y`, `band_low`, `band_high`. |
| 14 | `donut_small_multiples` | `empirical_figure_dominant` (`7.73` or `12.00 in`) | 2–3 side-by-side thin-ring donuts (`width=0.34`), bold centered period label, direct radial `%` labels (focal slice bold accent). Keys: `donuts`. |
| 15 | `harvey_ball_matrix` | `empirical_figure_dominant` **full-width (`C1..C12 × R2.5..R8`, `12.00 × 4.92 in`)** | **PwC Strategy& Evaluation Matrix**: full-bleed `[0,0,1,1]` axes (`10.0 × 6.2` space), uniform top dark column headers (`0 / A / B / C`), rotated 90° vertical left group tabs flush to row groups, dotted horizontal row hairlines (zero vertical walls), aspect-compensated mathematically exact Harvey balls (`0 / 0.25 / 0.5 / 0.75 / 1.0`) dead-centered in every column-row intersection. Keys: `columns`, `groups`. |

#### C. Business Diagnostics & Project Management Analytics (16–21)

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Drafting Method & Required Keys |
|---|---|---|---|
| 16 | `area_line_combo` | `empirical_figure_dominant` or `multi_panel_charts` | Subtle tinted primary driver area + bold accent lagged outcome line on shared x-axis with direct end labels. Keys: `x`, `area_y`, `line_y`. |
| 17 | `radar_multi_dim` | `empirical_figure_dominant` or `multi_panel_charts` | Polar hairline rings, muted baseline polygon + 1 focal accent polygon with direct axis labels. Keys: `axes`, `series`. |
| 18 | `bubble_matrix` | `empirical_figure_dominant` or `multi_panel_charts` | 3-variable scatter (`X × Y × Size`) with dashed threshold crosshairs, focal accent highlight, direct interior/offset labels. Keys: `points`. |
| 19 | `treemap_drivers` | `empirical_figure_dominant` or `multi_panel_charts` | Pure-Python flat squarified treemap separating neutral Anchor blocks from actionable accent/primary Lever blocks with interior `%`. Keys: `items`. |
| 20 | `evm_burndown` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Earned Value curves `PV` (dashed muted), `EV` (solid accent), `AC` (solid primary), direct end labels + leading-zero `SPI` / `CPI` readout (`SPI = 0.96`). Keys: `periods`, `pv`, `ev`, `ac`. |
| 21 | `risk_matrix` | `empirical_figure_dominant` (`7.73 × 4.92 in`) | Quantitative `0.00–1.00` Probability × Impact 4×4 hairline grid, subtle accent wash ONLY in `[0.50..1.00]²` high-risk quadrant, plotted Risk IDs. Keys: `risks`. |

#### D. Orthogonal Grid-Locked Systems, Conceptual & Research-Report Flowcharts (22–25)

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Grid-Locked Drafting Method & Required Keys |
|---|---|---|---|
| 22 | `venn_three_way` | `strategy_evidence_split` (`C10..C12 × R6..R8`, `2.85 × 2.15 in`) or `empirical_figure_dominant` | Full-bleed aspect-equal axes (`[0,0,1,1]`), 3 translucent tonal circles from locked `palette`/`chart_ramp`, crisp centered zone letters (`A/B/C`) + bold titles, zero shadows. Keys: `circles`. |
| 23 | `causal_loop_diagram` | `empirical_figure_dominant` (`C1..C8 - 1g × R2.5..R8`, `7.73 × 4.92 in`, paired w/ 3-band `side_blocks` on `C9..C12`) | **MANDATORY Orthogonal Grid Snap (`grid_cols`, `grid_rows`, integer `col`/`row`/`end_at_col_center`)** in full-bleed `[0,0,1,1]` axes (`10.0 × 6.2` space):<br>1. **Uniform Node Geometry**: identical width per column, identical height per row, left col flush at `x = 0.02` (`C1`), top row flush at `y = 6.14` (`R2.5`).<br>2. **Zero-Tilt Straight Arrows (`rad: 0.0`)**: uniform `primary` arrows (`edge_color_mode: "uniform"`), **`+` primary / `−` accent**, perpendicular `||` delay hash.<br>3. **Flat 0-Radius Wireframe (`node_style: "wireframe"`)**: sharp 90° `1.15 pt` frame, `#FFFFFF` interior — ZERO rounded corners, ZERO colored accent bars, ZERO card fill, ZERO shadows.<br>4. **Exact Geometric Centroid Badges (`loop_style: "solid"`)**: aspect-compensated exact solid circles (`R1` crimson, `B1`/`B2` primary, bold white text) placed via `between_cols`/`between_rows`/`align_col`/`align_row`. Keys: `nodes`, `edges`, `loops`. |
| 24 | `research_roadmap_flow` | `research_report_synthesis` (`C1..C12 × R3..R7`, `12.00 × 3.88 in`) | **Brokerage / Grant Coupled Technical Roadmap** using the **5-Tier Semantic Box Grammar** (`12.0 × 6.4` axes): Tier 1 solid primary upstream track headers (`<=15%` area) -> Tier 4 crisp hairline-outlined white step chains -> Tier 2 solid accent central converging hub (`<=5%` area) -> Tier 3 soft-tinted dashed downstream synthesis band -> optional right-hand verification ladder with dashed feedback loop. Zero rounded corners, zero gradients, zero shadows. Keys: `upstream_tracks`, optional `central_hub`, `downstream`, `right_ladder`. |
| 25 | `mechanism_architecture_flow` | `research_report_synthesis` (`C1..C12 × R3..R7`, `12.00 × 3.88 in`) | **Dual-Zone System / Mechanism Architecture Flowchart** (`12.0 × 6.4` axes): two structured side-by-side zones separated by an optional accent bridge arrow. Each zone mixes Tier 1 solid primary header (+ optional tinted inline subhead), Tier 4 horizontal step chains (`kind: "chain"`), parallel outlined/dashed module rows (`kind: "parallel"`), `<=1` Tier 2 accent highlight banner (`kind: "banner"`), and Tier 5 open typography notes (`kind: "note"`). Zero rounded corners, zero gradients, zero shadows. Keys: `zones`, optional `bridge_label`. |

#### E. Modern Architectural Data-Storytelling Infographics (26–28, `v4.0.0`)

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Grid-Locked Drafting Method & Required Keys |
|---|---|---|---|
| 26 | `hanging_baseline_bar` | `regression_visual_split` (`C1..C6 × R5..R8`, `5.80 × 3.08 in`) or `empirical_figure_dominant` | Crisp Accent horizontal baseline rule at `y = 0.0` paired with a subtle dashed upper expectation zone (`expected_label`) and flat graduated neutral/accent bars hanging downward with interior labels and leading-zero signed values beneath. Keys: `labels`, `values`. |
| 27 | `node_link_metrics` | `regression_visual_split` (`C7..C12 × R3..R6`, `5.90 × 3.08 in`) | Aspect-equal paired circular metric nodes connected by flat tapered mist bands (`Polygon`) with centered directional arrow and dynamically offset Accent micro-dot beside each focal digit (zero oval squash, zero gradients). Keys: `pairs`. |
| 28 | `stacked_winner_minibars` | `curve_minibar_dashboard` (`C7..C9 × R3..R8`, `2.85 × 4.69 in`) or `multi_panel_charts` | Vertically stacked horizontal mini bar panels on calm mist plot strips where ONLY winning indices (`winners`) light up in locked entity colors while all non-winning peer bars stay neutral `#DCDFE5` gray. Keys: `panels`. |

#### F. Parametric Editorial SVG Illustrations & Executive Visuals (29–32, `v5.0.0`, [scripts/svg_factory.py](../scripts/svg_factory.py))

| # | `chart_spec.type` | Recommended Host Layout & Target Grid Box | Standard Single-Palette SVG Drafting Method & Required Keys |
|---|---|---|---|
| 29 | `editorial_cover_plate` | `cover_editorial` (Right architectural plate `C8..C12`) | Minimalist architectural/technical engraving SVG plate (flat tonal planes, crisp `1.2–1.45 px` primary ink linework, concentric geometric calibration rings, single accent signal badge, drafting scale metadata) locked 100% to `palette`. Keys: `badge_value`. |
| 30 | `sankey_flow` | `empirical_figure_dominant` (Full-width `C1..C12` + optional `bottom_metrics`) | 3-stage mathematical flow-conservation smooth cubic Bézier Sankey diagram with calm graduated ribbons, ONE focal accent leak/bottleneck path, zero-collision stage headers, and inline legend. Keys: `source_node`, `mid_nodes`, `end_nodes`, `links`. |
| 31 | `thin_ring_donut` | `multi_panel_charts` (`2×2` quadrant) or `empirical_figure_dominant` | Crisp institutional thin-ring SVG donut with white slice gaps, centered `tabular-nums` total readout, and direct right-aligned callout rows (zero legend box). Keys: `slices`. |
| 32 | `regional_corridor_map` | `multi_panel_charts` (`2×2` quadrant) or `empirical_figure_dominant` | Minimalist geometric regional corridor SVG silhouette on subtle coordinate grid with proportional primary pins, ONE focal accent pin halo, and crisp leader callouts. Keys: `pins`. |
| 33 | `tonal_chevron_flow` | `timeline_process` or `empirical_figure_dominant` (`1152×460 px`) | 4–6 sharp chamfered blocks stepping smoothly down Primary monochrome tonal opacity (`100% -> 82% -> 66% -> 50% -> 34%`) culminating in a crisp Accent-outlined peak + full-width bottom Accent directional summary arrow bar. Keys: `steps`, `summary_arrow`. |

#### G. Editorial Logic-to-Graphic System (34–38, `v6.0.0`) + `magazine_spread` (31st Layout)

Pick the graphic from the slide's **logic relationship × item count** (all hosted in `empirical_figure_dominant` full-width `1152×532 px`, flat 90° vectors, single palette, `16–25px` in-diagram text):

| # | `chart_spec.type` | Logic | Items & Variants | Required Keys |
|---|---|---|---|---|
| 34 | `editorial_parallel` | 并列 | `2` → `variant: "versus"`; `3–5` → `"columns"`; `4–6` → `"matrix"` | `items` (+ optional `center_label`, `bottom_caption`) |
| 35 | `editorial_hub` | 总分 / 分总 | `2–6` branches, `direction: "diverge" \| "converge"` | `hub`, `branches` |
| 36 | `editorial_process` | 流程 | `3–6` stages (open station track) | `steps` (+ optional `summary_arrow`) |
| 37 | `editorial_cycle` | 循环 | `3–5` nodes (`N=4` bilateral symmetry) | `core`, `nodes` |
| 38 | `editorial_pyramid` | 金字塔 / 漏斗 | `3–5` tiers, `direction: "up" \| "down"` | `layers` |

- **`magazine_spread`**: left `C1..C5` monumental `hero_stat` (`63–72 pt`) or `pull_quote` + optional 2 `side_metrics`; right `C7..C12` `chart_spec` + `table` and/or `bullets`. Required: `title` + one of `hero_stat`, `kpi_value`, `pull_quote`.
- **Rhythm rule**: consecutive `empirical_figure_dominant` slides hosting different logic graphics count as distinct signatures (`logic_graphic:<type>:<variant>`).
- **Magazine typography scale (HTML path, 0.75 pt/px)**: title `38px`, cover `54px`, bullets `18.5–20.5px`, tables `17.5–18.5px`, metrics `46px`, hero stat `84–96px`.

---

### 4. Machine-Checkable Synchronization Guarantee

Every layout ID and chart ID in [templates/grid_blueprint_registry.json](../templates/grid_blueprint_registry.json) is **automatically asserted for 1-to-1 parity** against `validate_deck_spec.VALID_LAYOUTS` (28) and `VALID_CHART_TYPES` (32) inside [tests/test_skill_suite.py](../tests/test_skill_suite.py). Adding or modifying any layout or chart requires updating both the Python/SVG renderer and this canonical grid blueprint registry so specs, code, and audits never drift.


---

## Part 2 — Modular Grid Coordinates, Baseline Rhythm & Negative-Space Math (二维栅格数学常量与负空间预算)

Every element on every slide is positioned mathematically on a **12-column × 8-row modular grid** locked to an **8 pt vertical baseline**. Freehand coordinates and arbitrary centering are prohibited.

---

### 1. Canvas & Master Geometry (16:9 Widescreen)

| Parameter | Inches | Points (`pt`) | Notes |
|---|---|---|---|
| **Slide Width (`W`)** | `13.3333 in` | `960.0 pt` | Standard 16:9 PowerPoint canvas (`12192000 EMU`) |
| **Slide Height (`H`)** | `7.5000 in` | `540.0 pt` | Standard 16:9 PowerPoint canvas (`6858000 EMU`) |
| **Outer Margin Left / Right** | `0.6667 in` | `48.0 pt` | Generous editorial breathing margin (5% each side) |
| **Folio Rail Top (`y_folio`)** | `0.3333 in` | `24.0 pt` | Top kicker (left) & slide folio (right) |
| **Header Hairline (`y_rule`)** | `0.6111 in` | `44.0 pt` | `0.5 pt` horizontal structural rule across Cols 1–12 |
| **Content Area Top (`y_top`)** | `0.8333 in` | `60.0 pt` | Start of Row 1 |
| **Content Area Bottom (`y_bot`)** | `6.8333 in` | `492.0 pt` | End of Row 8 |
| **Footer Rail (`y_foot`)** | `7.0278 in` | `506.0 pt` | Source note / short running title (`8.5 pt`) |
| **Baseline Unit (`b`)** | `0.1111 in` | `8.0 pt` | All vertical offsets and spacing snap to multiples of `8 pt` |

---

### 2. 12-Column Horizontal Raster

- **Printable Grid Width**: `13.3333 - 2 × 0.6667 = 12.0000 in` (`864 pt`)
- **Columns (`N_c`)**: `12` (1-indexed: `col = 1..12`)
- **Column Gutter (`g_c`)**: `0.2000 in` (`14.4 pt`) × `11 gutters = 2.2000 in`
- **Single Column Width (`w_c`)**: `(12.0000 - 2.2000) / 12 = 0.81667 in` (`58.8 pt`)

#### Span Width Formula
For a block starting at 1-indexed column `c` spanning `s` columns:
- `left(c) = 0.6667 + (c - 1) × (0.81667 + 0.2000)`
- `width(s) = s × 0.81667 + (s - 1) × 0.2000`

#### Editorial Column Ratios (Preferred Asymmetric Splits)

| Split Name | Left / Primary Zone | Gutter / Whitespace | Right / Secondary Zone | Best Narrative Use |
|---|---|---|---|---|
| **Golden Asymmetric `5 : 7`** | Cols `1–5` (`4.88 in`) | `0.20 in` (or +1 empty col) | Cols `6–12` (`6.92 in`) | Thesis claim left + Beamer evidence right |
| **Editorial Rail `4 : 8`** | Cols `1–4` (`3.87 in`) | `0.20 in` | Cols `5–12` (`7.93 in`) | Research question / KPI anchor + detailed bullets or table |
| **Visual Dominant `8 : 4`** | Cols `1–8` (`7.93 in`) | `0.20 in` | Cols `9–12` (`3.87 in`) | High-DPI empirical plot/DAG left + Beamer takeaways right |
| **Reversed Visual `4 : 8`** | Cols `1–4` (`3.87 in`) | `0.20 in` | Cols `5–12` (`7.93 in`) | Alternate visual gravity from preceding slide |
| **Index Margin `3 : 9`** | Cols `1–3` (`2.85 in`) | `0.20 in` | Cols `4–12` (`8.95 in`) | Oversized section numeral or vertical metadata rail + wide canvas |
| **Wide Feature `9 : 3`** | Cols `1–9` (`8.95 in`) | `0.20 in` | Cols `10–12` (`2.85 in`) | Wide regression table / event-study + narrow footnote column |
| **Ledger `1 : 3 : 8`** | Col `1` (Index) | `0.20 in` | Cols `2–4` (Phrase) + Cols `5–12` (Beamer) | Replaces 3-column card rows with open horizontal ledger |
| **Deliberate Void `7 + 5 Void`** | Cols `1–7` (`6.92 in`) | — | Cols `8–12` (Open negative space) | Cover title, closing synthesis, high-gravity thesis statement |

> **Anti-Symmetry Warning**: Avoid `4 : 4 : 4` (three equal columns) unless explicitly rendering a 3-column booktabs comparison table with hairline separators. Never place three identical card rectangles in `1–4`, `5–8`, `9–12`.

---

### 3. 8-Row Vertical Raster

- **Printable Grid Height**: `6.8333 - 0.8333 = 6.0000 in` (`432 pt`)
- **Rows (`N_r`)**: `8` (1-indexed: `row = 1..8`)
- **Row Gutter (`g_r`)**: `0.1500 in` (`10.8 pt`) × `7 gutters = 1.0500 in`
- **Single Row Height (`h_r`)**: `(6.0000 - 1.0500) / 8 = 0.61875 in` (`44.55 pt`)

#### Row Span Formula
- `top(r) = 0.8333 + (r - 1) × (0.61875 + 0.1500)`
- `height(rs) = rs × 0.61875 + (rs - 1) × 0.1500`

#### Typical Vertical Banding
- **Rows `1–2`**: Slide Display Title / Section Thesis (or left-rail claim starting at Row `1`)
- **Rows `3–8`**: Main analytical zone (Beamer bullets, empirical figure, booktabs table, equation + notation, or horizontal ledger)
- **Horizontal Hairline Placement**: Place hairlines at exact gutter midpoints (`top(r) - g_r / 2`) or snapped to baseline multiples (`8 pt`) below display headlines.

---

### 4. Negative Space & Alignment Budgets

Measured automatically by `grid_engine.py` and `audit_pptx_design.py`:

| Metric | Content Slide Target | Cover / Section Divider Target | Hard Fail Threshold |
|---|---|---|---|
| **Negative Space Ratio** (`1 - union_bbox_area / slide_area`) | `32% – 55%` | `48% – 72%` | `< 28%` (content) or `< 40%` (cover/divider) |
| **2D X+Y Grid-Snap Tolerance** (`left` on `C1..C12` **AND** `top` on `R1..R8`) | `<= 0.03 in` (X & Y) | `<= 0.03 in` (X & Y) | `> 0.10 in` (`R03-GRID-X-OFF` / `R03-GRID-Y-OFF`) |
| **Element Overlap Area** | `0.00 sq in` | `0.00 sq in` | Any text/visual bounding-box collision |
| **Title-to-Body Scale Ratio** | `1.65× – 2.20×` | `2.50× – 4.00×` | `< 1.45×` |

> **True 2D Modular Enforcement (`v1.5.0`)**: Every content block, diagram node, WBS package/deliverable, CPM stage (`C1–3 | C4–6 | C7–9 | C10–12` × `R3–4 | R5–6 | R7–8`), and layered architecture block (`C5–6 | C7–8 | C9–10 | C11–12` × `R3–4 | R5–6 | R7–8`) MUST snap strictly to **integer `(col, col_span, row, row_span)` cells** via `grid.cell()`. Floating sub-textboxes offset by fractional inches (`+0.34 in`) or non-integer column splits (`5 cols / 3`) are forbidden and automatically flagged by `audit_pptx_design.py`.

---

### 5. Hairline Divider Rules (Structural Only)

- **Horizontal Folio Rule**: `0.5 pt`, `hairline` neutral color, `col 1..12`, `y = 0.611 in`.
- **Major Section / Accent Short Rule**: `1.5–2.0 pt`, `accent` color, short span (`0.75–1.25 in`) — acts as a focal typographical anchor (never a full-bleed heavy bar).
- **Column Separator Hairline**: `0.5–0.75 pt`, `hairline` neutral color, positioned at the exact horizontal center of the column gutter (`col_left(c) - gutter / 2`).
- **Ledger Row Hairlines**: `0.5–0.6 pt`, `hairline` neutral color, spanning full content width (`col 1..12`) between rows; never close the left/right edges into a box.


---

## Part 3 — Narrative Archetype Selection & Deck Rhythm (版式叙事选择与节奏规则)

Every slide layout must derive directly from its **academic narrative purpose**. Never force different types of evidence into one recurring template.

---

### 1. Forbidden Template Anti-Patterns

- **Banned Cliché #1**: `Top Title + Subtitle + 3 Equal Rounded/Shaded Cards + Bottom Summary Banner`.
- **Banned Cliché #2**: Identical layout archetype on two consecutive content slides.
- **Banned Cliché #3**: Centered title + centered body + centered 3-icon strip.
- **Banned Cliché #4**: Filling all 12 columns wall-to-wall with dense bullet text.

---

### 2. The 12 Open Academic Editorial Archetypes

Every archetype is implemented directly in [scripts/build_academic_deck.py](../scripts/build_academic_deck.py) and anchored to the 12×8 grid.

| # | Archetype ID | Grid Composition | Narrative Purpose | Visual Focal Point |
|---|---|---|---|---|
| 1 | `cover_editorial` | Title `C1–9 R2–4`; Accent short rule `C1–2`; Subtitle `C1–8 R5`; Meta `C1–6 R7–8`; Right `C10–12` deliberate void (or vertical venue rail `C10–12 R7–8`) | Opening Title Slide (Paper, Defense, Grant Pitch) | Oversized left-aligned Serif title + deliberate upper-right negative space |
| 2 | `section_monolith` | Giant Serif Numeral `C1–3 R2–5`; Vertical hairline between `C3`/`C4`; Section Phrase `C5–11 R3–4`; Scope Beamer cue `C5–10 R5–6` | Major Section Transition (`01`, `02`, `03`) | Monumental typographic section numeral |
| 3 | `thesis_asymmetric_split` | Left Rail `C1–4`: Title Case Thesis (`R1–4`), Accent short rule, optional compact Metadata Phrase (`R6–8`); Vertical hairline; Right Canvas `C6–12 R1–8`: LaTeX Beamer bullet hierarchy | Research Question, Theoretical Mechanism, Literature Gap, Core Argument | Strong left-column thesis tension driving eye rightward to structured proof |
| 4 | `empirical_figure_dominant` | Dominant Figure `C1–8 R2–8` (or mirrored `C5–12` via `mirror: true`); Slide Title `C1–12 R1`; Analytical Sidebar `C9–12 R2–8` (or `C1–4`) with 1 KPI callout + Beamer bullets | Event-Study Plot, Regression Discontinuity, DAG, Learning Curve, Microscopy/Evidence Image | High-DPI empirical visual dominating 2/3 of the canvas |
| 5 | `booktabs_table_spread` | Title `C1–7 R1–2`; Estimator/Sample Meta Phrase `C9–12 R1–2`; Three-Line Booktabs Table `C1–12 R3–6`; Bottom Beamer Analytical Takeaway `C1–9 R7–8` (open text, NO banner box) | Baseline Regressions, Benchmark Comparisons, Robustness Battery, Balance Table | Crisp typographic numbers with zero vertical borders |
| 6 | `equation_derivation` | Title `C1–12 R1`; Formal Specification `C1–7 R2–4` bounded top/bottom by thin `0.75 pt` hairlines + Variable Definitions `C1–7 R5–8`; Identifying Assumptions Beamer List `C9–12 R2–8` | Econometric Model, Theoretical Utility/Loss Function, Identification Proof | Clean horizontal-ruled equation block + parallel notation |
| 7 | `two_column_contrast` | Title `C1–9 R1–2`; Asymmetric `5 : 6` open split (`C1–5` vs. `C7–12`, `R3–8`) separated by single `0.5 pt` vertical hairline at `C6` center; Capitalized Column Headers + Beamer bullets | Prior Literature vs. This Study; Mechanism A vs. Mechanism B; Prediction vs. Finding | Clean typographic polarity without boxed containers |
| 8 | `horizontal_ledger` | Title `C1–8 R1–2`; 3–4 Horizontal Open Rows (`R3–8`) separated ONLY by `0.5 pt` horizontal hairlines across `C1–12`: `C1` Numeral (`01`), `C2–4` Capitalized Phrase Label, `C5–12` Beamer Long Sentence | Contributions, Hypotheses (`H1–H3`), Aims (`Aim 1–3`), Data Pipeline Stages, Robustness Summary | Horizontal editorial rhythm (the editorial replacement for 3-column cards) |
| 9 | `kpi_metric_lead` | Left Anchor `C1–5 R1–8`: Slide Title (`R1–2`) + 1–2 Monumental Numeric Metrics (`48–56 pt` Serif/Accent) with Capitalized Metric Labels separated by a hairline (`R3–8`); Right `C7–12 R2–8`: Beamer Empirical Interpretation | Headline Empirical Result, Sample Scale, Effect-Size Summary, Cost/Impact Magnitude | Giant typographic numbers creating immediate focal hierarchy |
| 10 | `matrix_framework` | Title `C1–8 R1–2`; Hairline Crosshair Matrix `C2–12 R3–8` (single vertical + horizontal `0.75 pt` axes, axis end labels in `C1` / top, 4 open quadrants with Capitalized Phrase + concise Beamer line) | 2×2 Theoretical Typology, Identification Scope Matrix, Treatment Heterogeneity Grid | Intersecting architectural hairlines + generous quadrant whitespace |
| 11 | `timeline_process` | Title `C1–9 R1–2`; Single `1.25 pt` Horizontal Axis at `R4` (`C1–12`) with crisp tick marks (3–5 milestones); Capitalized Milestone Phrases above axis (`R3`), Beamer analytical bullets below axis (`R5–8`) | Staggered DiD Timeline, Donut Window Design, Experimental Protocol, Grant Workplan | Linear temporal reading flow from left to right |
| 12 | `conclusion_synthesis` | Left Canvas `C1–7 R1–8`: Display Closing Title (`R1–2`) + 3–4 Concrete Beamer Takeaways (`R3–8`); Right Rail `C9–12`: Upper Void (`R1–4`) + Hairline + Author / Paper / Replication Metadata (`R5–8`) | Concluding Findings, Policy/Theory Implications, Limitations & Contact | Calm, asymmetric closing cadence with generous open space |

---

### 3. Deck Rhythm Choreography (Anti-Monotony Blueprint)

A compelling 9–15 slide academic talk alternates **visual weight**, **horizontal focal gravity (left vs. right)**, and **information density**.

#### Recommended 10-Slide Academic Seminar Arc
1. **Slide 1** (`cover_editorial`) — Calm, high negative space (`~52%`), strong left anchor.
2. **Slide 2** (`thesis_asymmetric_split`) — Motivation & Research Gap: Left thesis tension (`C1–4`) + right Beamer proof (`C6–12`).
3. **Slide 3** (`horizontal_ledger`) — Research Hypotheses / Core Contributions: Horizontal editorial lines (`01`, `02`, `03`).
4. **Slide 4** (`section_monolith`) — Visual breather (`01 / Identification & Data`, `~60%` negative space).
5. **Slide 5** (`timeline_process` or `equation_derivation`) — Research Design / Econometric Specification.
6. **Slide 6** (`empirical_figure_dominant`, `mirror: false`) — Primary Visual Proof (Event Study / Main Chart on **Left** `C1–8`, sidebar on Right).
7. **Slide 7** (`booktabs_table_spread`) — Main Regression / Benchmark Table (Three-Line Booktabs).
8. **Slide 8** (`kpi_metric_lead` or `empirical_figure_dominant`, `mirror: true`) — Mechanism / Heterogeneity (Flip visual gravity to **Right** or lead with monumental effect-size anchor).
9. **Slide 9** (`two_column_contrast` or `matrix_framework`) — Alternative Explanations / Theoretical Typology.
10. **Slide 10** (`conclusion_synthesis`) — Concrete Takeaways, Limitations, and Replication Link.

#### Hard Rhythm Rules Checked by `audit_pptx_design.py`
1. **Zero Consecutive Duplicates**: `slide[i].layout != slide[i-1].layout` for all slides.
2. **Diversity Floor**: A deck with `>= 6` slides must use at least `4` distinct archetypes; a deck with `>= 9` slides must use at least `6` distinct archetypes.
3. **Gravity Alternation**: Never place three text-only heavy layouts back-to-back without an empirical visual, table, equation, KPI anchor, or section breather.


---

## Part 4 — Project Management Vectors & think-cell Quantitative Specs (项目管理原生矢量与 think-cell 规范)

All project management diagrams and consulting-grade quantitative charts follow the exact same **12×8 Editorial Grid**, **1 Primary + 1 Accent + Neutrals** palette, **<= 2 font families**, **zero cards/rounded boxes/shadows**, **Every-Word-Capitalized labels**, and **Leading-Zero decimal formatting (`0.04`, `-0.04`, `0.96`, NEVER `.04`)**.

---

### 1. Native Grid-Positioned Project Management Archetypes (`build_academic_deck.py`)

Fully editable native PowerPoint vector shapes & hairlines snapped directly to the 12-column × 8-row grid:

| Archetype ID | PM / Research Use Case | Grid Composition & Editorial Visual Encoding |
|---|---|---|
| `gantt_roadmap` | Grant Workplan, R&D Roadmap, Thesis Schedule, think-cell Gantt | `C1–4` Work Packages; `C5–12` equal period columns with `0.4 pt` vertical hairlines; flat razor-sharp horizontal data bars (`Primary` baseline, `Accent` critical path, `Muted` completed); `◆` Accent milestone markers; optional vertical Review Gate line. |
| `wbs_hierarchy` | Work Breakdown Structure, Research Program Architecture | Level-0 Root centered on `C4–9` bounded by top/bottom hairlines; orthogonal vertical stem + horizontal bus connecting 3–4 open column Work Packages (`1.1`, `1.2`, ...) with hairline-guided Level-2 deliverables. Zero boxed cards. |
| `cpm_network` | Critical Path Method (CPM), PERT Dependency Graph | Open hairline-anchored activity nodes mapped to `(stage, lane)` grid channels with `ID | Duration | ES/EF | Float`; orthogonal right-angle dependency connectors (`1.6 pt` Accent for Critical Path, `0.75 pt` Muted for non-critical). |
| `raci_matrix` | Research Consortium / Cross-Functional Governance | True LaTeX `booktabs` three-line table (`\toprule`, `\midrule`, `\bottomrule`, zero vertical borders) coding `R` in **Bold Accent**, `A` in **Bold Primary**, `C`/`I` in Muted Slate. Zero colored badges. |
| `stage_gate` | Clinical Trial / Product / Grant Phase-Gate Governance | 3–4 open horizontal stages across `C1–12` separated by tall `1.4 pt` vertical Accent **Gate Hairlines** (`GATE 1`, `GATE 2`, ...), pairing Capitalized Stage Titles with Beamer Go/No-Go criteria. |

---

### 2. think-cell & Project Analytics Chart Library (`chart_factory.py`)

Plug any `chart_spec` directly into `empirical_figure_dominant` (set `mirror: true` to alternate Left/Right focal gravity) or render standalone at 300 DPI:

| `chart_spec.type` | Signature think-cell / PM Features |
|---|---|
| `waterfall_bridge` | Start Total (`Primary`) → Positive (`Accent`) / Negative (`Muted`) Deltas → End Total (`Primary`), dashed step connector lines, signed leading-zero values (`+0.14`, `-0.04`), and overhead orthogonal total-bridge arrow (`+0.18`). |
| `stacked_bar_cagr` | Totals printed directly above every column, interior segment values, direct right-hand series labels (zero legend box), and overhead orthogonal **CAGR / level-difference arrows** (`CAGR +12.4%`). |
| `clustered_diff_bar` | Paired Baseline (`Primary`) vs. Treated/Focal (`Accent`) bars with overhead **pairwise orthogonal difference brackets** (`+0.14***`). |
| `marimekko` | Variable-width Mekko columns encoding category share (`%` on top) × 100% stacked composition inside, with direct right-edge segment labels. |
| `butterfly_tornado` | Centered sensitivity / robustness tornado chart around `0.00` (or baseline) comparing downside (`Primary`) vs. upside (`Accent`) bounds. |
| `evm_burndown` | Earned Value Management (`PV`, `EV`, `AC`) progress curves with direct end-of-line labels and computed `SPI` / `CPI` indices (`SPI = 0.96`, `CPI = 1.04`). |
| `risk_matrix` | Quantitative `0.00–1.00` Probability × Impact 4×4 hairline grid with subtle Accent tint strictly in the `[0.50..1.00]²` High Exposure quadrant and plotted Risk IDs. |
| `area_line_combo` | Dual-variable Area (driver/input intensity in subtle Primary tint) + Line (Accent lagged outcome response) to show directional lead-lag relationships. |
| `combo_bar_line` | Monochromatic Primary tonal-ramp columns paired with an overlaid Accent line series and direct endpoint/point callouts. |
| `line_target_band` | Single-series executive line chart with horizontal shaded `Target Band` and thin Accent ring circling the focal/latest observation. |
| `radar_multi_dim` | Multi-dimensional (>3 axes) spider/radar comparison using restrained Primary/Muted baseline polygons and ONE Accent focal polygon. |
| `bubble_matrix` | Three-variable diagnostic scatter (`X × Y × Bubble Size`) with dashed median/threshold quadrant hairlines and direct interior labels. |
| `treemap_drivers` | Pure-Python squarified Treemap separating structural `Anchor` drivers (neutral grey) from actionable `Lever` drivers (Accent/Primary). |
| `donut_small_multiples` | 2–3 thin-ring composition donuts side-by-side with centered period label (`FY 2026`) and direct radial percentage labels (zero boxed legend). |

---

### 2B. Multi-Panel & Layered Architecture Archetypes (`build_academic_deck.py`)

| Archetype ID | Grid Composition & Use Case |
|---|---|
| `multi_panel_charts` | Supports `variant: "columns_2"` (side-by-side charts + bottom Beamer takeaways), `"columns_3"` (3 open hairline columns with micro-thesis + concise Beamer bullets + chart), and `"rail_plus_panels"` (Left 4-col Methodology Beamer rail + Right 8-col chart panels). |
| `kpi_architecture_split` | Left `C1–4` stacks 3–4 monumental KPI numerals + short labels separated by hairlines; Right `C6–12` renders an open horizontal Layered System/Theory Architecture with internal hairline sub-columns (zero shaded cards). |
| `small_multiples_grid` | 2×2 equal-scale Small Multiples grid (`C1–6 × C7–12`) separated by intersecting `0.5 pt` crosshair hairlines, with optional top synthesis Beamer bullets. |

---

### 3. Strict Numeric & Alignment Guarantees
- **Leading-Zero Retention**: Every decimal between `-1` and `1` MUST retain its leading zero (`0.04`, `-0.04`, `(0.024)`, `p < 0.01`, `SPI = 0.96`). Enforced by `design_tokens.format_decimal()` and `audit_slide_text.py` (`R06-LEADING-ZERO`).
- **Beamer Bullet Alignment**: All bullets use native ECMA-376 OOXML `<a:buChar>` + exact `marL = -indent` hanging indentation so Line 1 and every wrapped continuation line lock to the exact same vertical rail.

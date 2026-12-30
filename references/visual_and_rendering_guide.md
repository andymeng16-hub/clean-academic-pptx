# Visual System, Strict Rule 04 Single-Palette Lock & HTML+SVG Rendering Guide (`visual_and_rendering_guide.md`)

> **Unified Visual & Rendering Reference (`v5.4.0`)** ｜ Consolidates the **4 Curated Color Families + 3 Canvas Modes (`PALETTE_FAMILIES`, 19 WCAG palettes)**, **4-Axis Compositional Visual Design Paradigm** (`composed_grid`), Rule 01/02/04 anti-slop discipline, unified EN/ZH auto-CJK free SIL OFL 1.1 fonts, 5-tier box grammar, color cards/backdrops, and HTML+SVG-to-Editable-PPTX art direction.

---

## Part 0 — The 4-Axis Compositional Visual Design Paradigm (视觉设计范式，而非套模板)

Rather than memorizing or cloning fixed external slide templates, design **every** slide from first principles along **4 orthogonal axes** using `layout: "composed_grid"`:

| Design Axis | Orthogonal Choices | First-Principles Selection Rule |
|---|---|---|
| **1. Spatial Composition (`composition`)** | `full`, `split_65_35`, `split_35_65`, `split_50_50`, `stack_top_bottom`, `grid_2x2`, `columns_3` | Derive directly from evidence weight: asymmetric `65/35` when one chart/table dominates; `50/50` for paired contrasts; `stack_top_bottom` when a summary table precedes 2 linked visual/mechanism breakdowns; `columns_3` for 3 parallel stages/mechanisms. Never repeat the same `composition:divider` back-to-back. |
| **2. Structural Divider (`divider`)** | `whitespace` (default), `hairline`, `sidebar_solid` | Use `whitespace` (`2g` breathing channel) by default; `hairline` (`1px` architectural crosshairs) when aligning high-density quantitative zones; `sidebar_solid` (`split_35_65` left Primary monolith) sparingly (at most 1–2 anchor slides per deck) for high-contrast section/KPI framing. |
| **3. Surface Hierarchy & Focal Mechanism** | `zone.surface`: `open`, `tinted`, `outlined`, `dashed`, `solid_primary` (`<= 15%` area) + **1 Focal Accent Cue** (`focal_fill`, `highlight_ring`, `callout_box`, or `focal_tint`) | Leave `>= 75%` of each slide on open flat paper. Reserve the ONE Accent color for **at most 1–2 focal jobs per slide** (e.g., circling ONE peak with `highlight_ring` OR arcing ONE curved `callout_box` arrow — never piling multiple loud blocks). |
| **4. Content Purity (`R06-META-LEAK`)** | **100% Domain Content + Real Sources ONLY** | **NEVER** place PPT production notes, palette/font remarks, layout explanations, or tool names (`editorial_monograph`, `零渐变`, `单一色板`, `自动编译`, `版式示范`) inside visible titles, bullets, marginalia, callouts, or `Source:` footers. Keep design rationale strictly in `narrative_brief` and presenter remarks strictly in `speaker_notes`. |


---

## Part 0.5 — Pure-Python Generative Art, FMCG Kinetic & Pen-and-Ink Engine (`v9.1.0`)

Clean framing and alignment alone are NOT enough if conceptual, methodology, and mechanism slides remain walls of text-filled boxes—or rely on tiny enlarged clipart icons. To guarantee that **ANY LLM** (including lightweight, offline, or text-only models with **ZERO external image-generation API**) produces gallery-grade art or high-energy FMCG brand visuals with **ZERO raw SVG coordinate math**, `clean-academic-pptx` ships `scripts/generative_art_engine.py` + `scripts/illustration_engine.py`.

### 4 Zero-API Generative Art Directions (`deck.art_style` or `--art-style`)

| Art Direction (`art_style`) | Visual Character & Craft Signature | Best Fit |
|---|---|---|
| **`bauhaus_gallery`** *(Default Art)* | Monumental quarter-circle arches, op-art variable line-width sweeps, cantilevered stepped blocks, negative-space cutouts, crisp single Accent sun | Modern monograph talks, architecture/design, strategy & policy keynotes |
| **`fmcg_pop_kinetic`** | Full-bleed diagonal energy slashes, flowing variable-radius Pop-Art halftone dot waves, kinetic ribbon slices, slanted optical bursts | Fast-moving consumer / marketing / brand strategy / high-energy empirical launches |
| **`editorial_risograph`** | Authentic 2-plate offset silkscreen registration (`+8px` duotone shift), variable-density halftone dot screening, Matisse/cut-paper eclipse shapes, 4-corner printmaker marks | Indie magazine essays, humanities, social sciences, ESG & cultural talks |
| **`topo_guilloche`** | 24–30 mathematically interpolated topographic elevation contours, crimson peak ridges, precision Guilloché orbital eye & singularity | Nature/Science/Economist quantitative seminars, climate/energy, econometrics |
| **`pen_and_ink`** *(Technical Legacy)* | 3-weight architectural technical pen lines + parallel hatching across 28 concrete domain motifs | Engineering diagrams & institutional/instrument schematics |

### 6 Zero-Coordinate Generative Poster Scenes (`GENERATIVE_ART_SCENES`)

Set `"art_style": "fmcg_pop_kinetic"` (or any of the 4 styles) once at top level, then drop a 1-line `illustration_spec` into any visual slot:
- `{"scene": "cover_poster"}` — Full-bleed vertical cover hero poster (`460 × 594`)
- `{"scene": "contrast_order"}` — Wide module plate expressing surface order / lookup / status quo (`504 × 162`)
- `{"scene": "contrast_tension"}` — Wide module plate expressing depth / physical intensity / focal mechanism (`504 × 162`)
- `{"scene": "stage_series", "stage": 1}` *(1..4)* — Continuous 4-poster progressive graphic sequence across multi-stage pipelines (`224 × 148`, auto-numbered `1..4` inside `editorial_process`!)
- `{"scene": "equilibrium_poster", "tilt": "right_heavier"}` — Sculptural asymmetric cantilever equilibrium poster (`320 × 224`)
- `{"scene": "orbital_matrix"}` — Concentric gravity field & radial convergence matrix (`420 × 260`)

*(Reference pen-and-ink motif sheet below remains supported when `art_style: "pen_and_ink"` is chosen:)*

![Pure-Python Editorial Pen-and-Ink Illustration Engine Catalog](../assets/illustration_engine_catalog.png)

### The 6 Non-Negotiable Editorial Illustration Rules

1. **Illustration-First Anti-Text-Wall Discipline**: Never ship 3+ consecutive conceptual/methodology/mechanism slides as plain text boxes. Pair concise native editable prose (`<= 2` crisp lines per bullet) with a domain-matched **`illustration_spec`** (preferred universal pure-Python default), custom `figure_path`, or legacy `schematic` inside `cover_editorial`, `research_report_synthesis`, `editorial_parallel`, `editorial_process`, `editorial_hub`, and `composed_grid`—while keeping **100% of headers, borders, bullets, and arrows natively editable in PowerPoint**.
2. **Commanding Visual Presence (Minimum Size Floors — ZERO Shy Thumbnails)**: Illustrations must read effortlessly from the back row and occupy real visual authority inside their frames:

| Slide / Module Role | Minimum Rendered PowerPoint Size | Share of Slot |
|---|---|---|
| **Cover Editorial Plate (`cover_editorial`)** | `>= 4.5 × 5.5 in` (`460 × 594 px`) | `~36–40%` of slide width |
| **Dual-Module Contrast Illustration (`research_report_synthesis` / `editorial_parallel`)** | **`>= 1.55 in` tall** (`162–168 px`), spanning `65–85%` of module width | `~40–45%` of module body |
| **Multi-Stage Pipeline Vignette (`editorial_process`)** | **`>= 1.40 in` tall** (`144–156 px`) per stage | `~36–42%` of stage body |
| **Synthesis Hub Focal Illustration (`editorial_hub`)** | **`>= 2.10 in` tall** (`216 px`) inside full-height synthesis hub | `~42–48%` of hub body |
| **Magazine Spread Companion Chart (`magazine_spread`)** | **`>= 2.80 in` tall** (`276 px`) above concise takeaways | `~55%` of right rail |

3. **Flat Architectural Pen-and-Ink Rules (Enforced Automatically in Pure Python)**:
   - **Pure `#FFFFFF` edge-to-edge background** (no gray box, no border frame, no drop shadow, no gradient, no 3D shading).
   - **3-Weight Technical Pen Hierarchy & Parallel Architectural Hatching**: `2.0 px` outer silhouette ink (`Primary`), `1.25 px` inner detail (`72% Primary`), `0.75 px` fine parallel hatching (`36% Primary`), subtle `8–17%` flat structural wash, and **EXACTLY ONE restrained `Accent` focal point** (`<= 5%` visual area: dial needle, rosette check, or scale fulcrum).
   - **STRICTLY ZERO TEXT / LETTERS / NUMBERS inside illustrations**: Gate 1 (`validate_deck_spec.py`) explicitly rejects `text`, `label`, `labels`, `color`, `gradient`, `shadow`, `svg`, or `path` keys inside `illustration_spec`. ALL headings, metrics, and labels remain 100% native editable PowerPoint textboxes outside the artwork.
4. **Universal Pure-Python Declarative DSL (`illustration_spec` — ZERO External APIs, ZERO Raw SVG Math)**:
   Run `python3 scripts/illustration_engine.py --list` anytime. Any LLM simply picks **1 of 6 Compositional Scenes** × **any of 28 Reusable Domain Motifs**:

| Scene (`scene`) | Ideal Slide Slot | Copy-Ready Minimal JSON Template |
|---|---|---|
| `cover_duet` | `cover_editorial` right portrait plate | `{"scene":"cover_duet","top_motif":"document_book","top_companion":"magnifier","bottom_motif":"factory_stack","bottom_companion":"dial_gauge","bottom_secondary":"balance_pan_tool"}` |
| `split_flow` | Left/right contrast module (`research_report_synthesis` / `editorial_parallel`) | `{"scene":"split_flow","left_motif":"report_page","connector":"dotted_line","right_motif":"archive_folder"}` |
| `trio_chain` | 3-instrument/mechanism contrast module | `{"scene":"trio_chain","nodes":[{"motif":"factory_stack"},{"motif":"dial_gauge","focal":true},{"motif":"balance_pan_tool"}],"connector":"dotted_line"}` |
| `balance_scale` | Synthesis hub (`editorial_hub`) or tradeoff comparison | `{"scene":"balance_scale","left_motif":"certificate_seal","right_motif":"factory_stack","tilt":"right_heavier"}` |
| `stage_vignette` | Multi-stage pipeline (`editorial_process`) | `{"scene":"stage_vignette","motif":"embedding_tree","focal":true}` |
| `hub_orbit` | Central mechanism + 3–4 satellite institutions/drivers | `{"scene":"hub_orbit","center_motif":"network_mesh","satellites":["document_book","factory_stack","dial_gauge","certificate_seal"]}` |

   **28 Reusable Domain Motifs (`VALID_MOTIFS`, Gate-1 Whitelisted)**:
   - **Documents & Institutions (6)**: `document_book`, `report_page`, `archive_folder`, `certificate_seal`, `audit_clipboard`, `statute_pillars`
   - **Instruments & Auditing (6)**: `magnifier`, `dial_gauge`, `vernier_caliper`, `balance_pan_tool`, `microscope`, `flask_beaker`
   - **Industry, Energy & Mobility (6)**: `factory_stack`, `power_grid`, `battery_pack`, `transit_bus`, `solar_wind`, `supply_ship`
   - **Data, ML & Quantitative (6)**: `corpus_stack_funnel`, `embedding_tree`, `probability_schema_gate`, `calibrated_sieve`, `server_database`, `network_mesh`
   - **Finance, Policy & Urban (4)**: `policy_shock_chart`, `market_ledger`, `urban_skyline`, `human_cohort`
   - **Connectors (`connector`)**: `dotted_line`, `solid_line`, `arrow`, `dotted_arrow`, `accent_arrow`, `accent_dotted_arrow` · **Scale Tilt (`tilt`)**: `left_heavier`, `balanced`, `right_heavier`.

5. **Side-by-Side Aspect Harmony**: When pairing two illustrations inside twin horizontal modules (e.g., `split_flow` alongside `trio_chain`), both share identical `480 × 176` wide framing (`~2.7:1`) so neither side looks cramped next to its neighbor.
6. **Optional External Art & Legacy Schematic Fallbacks**:
   - **External Pure-White Art (`figure_path`)**: When an author supplies bespoke pen-and-ink artwork (or uses an optional external image generator with zero text and `#FFFFFF` background), `deck_to_html.py` automatically runs `_img_data_uri_pure_white()` to snap near-white JPEG haze (`RGB >= 245`) to exact `#FFFFFF` and trim dead outer margins cleanly. For glossy external figures, convert via `scripts/redraw_illustration_lineart.py` (`figure_style: "line_art"`).
   - **Legacy Preset Aliases (`schematic`)**: All 12 `svg_factory.py` preset schematics (`cover_lookup_recompute`, `registry_lookup`, `physical_recompute`, `corpus_docs`, `ml_tree_embed`, `llm_schema_gate`, `taxonomy_split`, `equilibrium_scale`, `law_monitoring`, `cert_audit_seal`, `causal_shock`, `network_nodes`) remain fully supported for backward compatibility.

---

## Part 1 — Restrained Visual System, Strict Rule 04 Tonal Ladder, Unified EN/ZH Fonts & 5-Tier Box Grammar

Enforces **Rule 01**, **Rule 02**, and **Rule 04**: strict color restraint, maximum two font families, and complete eradication of AI-generated presentation clichés.

---

### 1. Strict Color Budget: 4 Curated Color Families & 3 Canvas Modes (1 Primary + 1 Accent + Neutrals)

Every deck selects **one** Color Family ID (which resolves automatically to its `★` flagship) OR any of the **19 WCAG-verified palette presets** from [scripts/design_tokens.py](../scripts/design_tokens.py). Inspect them anytime via `python3 scripts/run_strict_pipeline.py --list-palettes` or visually in [assets/palette_families_catalog.png](../assets/palette_families_catalog.png). **Zero ad-hoc hex colors** are allowed outside the locked preset.

| Color Family ID | Flagship (`★`) | Included Palettes (19 Exact, Zero Overlap) | Canvas Mode & Discipline Fit |
|---|---|---|---|
| `minimalist_monochrome`（极简画廊炭灰系） | `editorial_monograph`★ | `editorial_monograph`, `slate_monograph`, `crimson_consulting`, `mauve_monograph`, `alpine_violet` | Pure white gallery canvas (`#FFFFFF`) — modern empirical business, data storytelling, consulting, CS/STEM |
| `classic_academic`（经典学院蓝红系） | `oxford_editorial`★ | `oxford_editorial`, `grant_cobalt_crimson`, `cobalt_amber`, `burgundy_canon` | Pure white authority canvas (`#FFFFFF`) — top-journal seminars, thesis/NSFC grant defenses, policy & finance |
| `botanical_archival`（自然森系与暖纸馆藏系） | `botanical_archive`★ | `botanical_archive`, `lotus_nocturne`, `orchard_spring`, `woodland_glaucous`, `meadow_olive`, `bistre_atelier` | Pure white or warm archival paper (pairs with `backdrop_mode: "paper_grain"`) — ESG/climate/life sciences, humanities, keynotes |
| `tonal_azure`（静谧蓝青同色阶系） | `normandy_periwinkle`★ | `normandy_periwinkle`, `riviera_celadon`, `fjord_ultramarine`, `lagoon_impressionist` | 70-25-5 warm-cool linen/mist ground + built-in 6-step `chart_ramp` — quiet-luxury briefings & tonal multi-series charts |

- **3 Canvas Surface Modes**: (A) Pure White Gallery (`backdrop_mode: "solid"`, default); (B) Archival Cotton-Paper Grain (`backdrop_mode: "paper_grain"`); (C) Dark Anchor Cover/Sidebar (`dark_canvas: true` on cover/section or `divider: "sidebar_solid"` on 1–2 anchor slides).

| Preset ID | Best Disciplines | Primary (Structure / Titles) | Accent (Focal Data / Markers) | Paper Canvas | Body Ink | Muted Slate | Hairline | Table Tint |
|---|---|---|---|---|---|---|---|---|
| `oxford_editorial` *(Default)* | Management, Economics, Policy, Law | `#162B49` Oxford Navy | `#B83A2D` Editorial Vermilion | `#FFFFFF` Pure White | `#1C1E21` Charcoal | `#5A6068` Slate | `#D8DCE2` Crisp Rule | `#F4F5F7` Light Mist |
| `botanical_archive` | Life Sciences, Climate, Sustainability, Humanities | `#1B3B32` Deep Pine | `#A65D2E` Terracotta Ochre | `#FFFFFF` Pure White | `#1B1E1D` Ink | `#565E5B` Moss Slate | `#D4D9D5` Sage Rule | `#F2F5F2` Pale Linen |
| `slate_monograph` | Computer Science, Engineering, Physics, Math | `#1E2733` Architectural Slate | `#C2412D` Signal Rust | `#FFFFFF` Gallery White | `#181B20` Carbon | `#59626E` Steel | `#D8DCE2` Cool Rule | `#F4F5F7` Light Mist |
| `burgundy_canon` | Finance, Strategy, History, Political Science | `#561C24` Archival Burgundy | `#254E70` Steel Prussian | `#FFFFFF` Pure White | `#1E1B1A` Espresso Ink | `#625B58` Warm Grey | `#DCD6D0` Stone Rule | `#F6F3F0` Parchment |
| `cobalt_amber` | Quantitative Methods, ML, Econometrics | `#143A66` Deep Cobalt | `#B05B1B` Burnished Amber | `#FFFFFF` Pure White | `#17191C` Graphite | `#5C626B` Ash | `#D6DAE0` Neutral Rule | `#F3F5F8` Cool Tint |
| `editorial_monograph` *(Modern Data-Viz)* | Business Analytics, Marketing, Empirical Strategy, Magazine Spreads | `#22252A` Graphite Charcoal | `#C43A32` Coral-Vermilion | `#FFFFFF` Gallery White | `#22252A` Architectural Ink | `#626873` Slate Grey | `#DDE1E6` Crisp Hairline | `#F2F4F7` Architectural Mist |
| `grant_cobalt_crimson` | Grant Defenses, Research Reports, STEM Engineering | `#163A70` Scientific Cobalt | `#C23B2B` Scholarly Crimson | `#FFFFFF` Pure White | `#1C222B` Slate Ink | `#576375` Cool Slate | `#D5DFEC` Ice Rule | `#EEF3F9` Soft Cobalt Tint |

#### Entity-Locked Strict Rule 04 Tonal Ladder (`v5.0.1`, Multi-View Data Storytelling — ZERO Rainbow Hues)
- When a deck tracks **3–4 named experimental groups, cohorts, or products** across multiple linked views (e.g., `V1`–`V4` across a Winner-Cell table, bubble diagnostic matrix, area-line dual-coding wave chart, retention curves, stacked winner mini-bars, and sharp 90° diagnosis tiles), **NEVER introduce extra rainbow hues** (such as ochre yellow, hot pink, teal, or blue).
- Instead, `palette.get_entity_colors()` & `palette.get_entity_tints()` derive **strictly from the locked 1-Primary + 1-Accent palette**:
  - `Slot 0`: Primary (`100%`, solid line `—`)
  - `Slot 1`: Deep Graphite (`78%` primary blended onto paper, dashed line `--`)
  - `Slot 2`: Focal Accent (`100%` — the **ONE** chromatic highlight across the entire deck, bold solid line `━`)
  - `Slot 3`: Cool Slate (`63%` primary blended onto paper, WCAG AA `>= 4.5:1` white-text contrast, dotted line `····`)
- **Strictly semantic, never decorative**: Non-winning peer bars recede to calm neutral mist gray, structural baseline anchors stay graduated cold gray, and the single Focal Accent ONLY illuminates the primary focal cohort, winning cells, or core policy signal — remaining 100% legible even in grayscale or colorblind projection.

#### Color Functional Discipline
- **Primary (`>= 80%` of chromatic ink)**: Slide titles, section numbers, booktabs table rules, equation brackets, bold Beamer lead-ins, baseline data series.
- **Accent (`<= 10%` of slide surface)**: Focal empirical series / highlighted point estimate, Level-1 Beamer marker (`▸`), short editorial title accent rule (`0.9 in`), monumental KPI value.
- **Neutrals**: Background canvas (flat solid — never gradient), body text, secondary metadata/captions, `0.5 pt` structural hairlines, and optional faint table header tint (never cards!).
- **Forbidden**: Using a different color per column, per bullet, per step, or per category card.

---

### 2. Typography Discipline (Maximum 2 Font Families)

Choose **one** pairing from [scripts/design_tokens.py](../scripts/design_tokens.py) and lock it across the entire deck AND embedded Matplotlib figures:

| Pairing ID | Display / Titles / Numerals (SIL OFL 1.1) | Body / Bullets / Tables / Metadata (SIL OFL 1.1) | Ideal Context |
|---|---|---|---|
| `editorial_serif_sans` *(Default)* | `PT Serif` (Regular / Bold) | `PT Sans` (Regular / Bold) | English & quantitative/management talks — 100% Free SIL OFL 1.1 AND pre-installed on macOS with all 4 true weights (zero macOS faux-bold!) |
| `clean_sans` | `PT Sans` (Regular / Bold) | `PT Sans` (Regular / Bold) | Single-family modernist sans-serif — 100% Free SIL OFL 1.1 AND pre-installed on macOS with true 4 weights |
| `source_editorial` | `Source Serif 4` (Regular / Bold) | `Source Sans 3` (Regular / Bold) | Adobe Source open-source pairing (install free OFL fonts locally for native bold) |
| `inter_sans` | `Inter` (Regular / Bold) | `Inter` (Regular / Bold) | Modern UI/data sans-serif (install free Inter static TTF/OTF cuts for native bold) |
| `classic_baskerville` | `Libre Baskerville` (Regular / Bold) | `PT Sans` (Regular / Bold) | Humanities, architecture, high-end monograph talks |
| `cjk_editorial` | `Noto Serif CJK SC` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Chinese & bilingual academic presentations (思源宋体 + 思源黑体，免费可商用) |
| `cjk_modern_sans` | `Noto Sans CJK SC` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Modern minimalist Chinese data-visualization & business analytics decks (全无衬线极简风) |
| `cjk_source_han` | `Source Han Serif SC` (Bold) | `Source Han Sans SC` (Regular / Bold) | Chinese decks where Adobe Source Han family names are installed |
| `cjk_crossplatform` | `PT Serif` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Bilingual cross-platform Windows/macOS/Linux compatibility |

> **macOS True-Bold OOXML Lock (`v5.4.1`)**: Both `build_academic_deck.py` and `html_to_pptx.py` run `finalize_pptx_mac_fonts()` before saving, rewriting `ppt/theme/theme*.xml` `<a:fontScheme>` (purging default `Calibri` and `Hans="宋体"`/`STSong` Regular-only fallback) and stamping explicit `lang` (`en-US`/`zh-CN`), `altLang`, `dirty="0"`, `b`, `i`, `<a:latin>`, `<a:ea>`, `<a:cs>`, and `<a:endParaRPr>` on every run/paragraph so generated bold matches manually typed bold 100% identically on macOS PowerPoint & WPS.

#### Typographic Scale (High-Tension Editorial Hierarchy)

| Role | Size (`pt`) | Style / Tracking | Alignment |
|---|---|---|---|
| **Section Monolith Numeral** | `84–96 pt` | Display Regular, Primary or Accent | Left-aligned at Col 1 |
| **Cover Display Title** | `40–46 pt` | Display Bold, tight line-spacing `1.06` | Left-aligned at Col 1 |
| **Monumental KPI Number** | `44–56 pt` | Display Bold, Accent or Primary | Left-aligned |
| **Slide Display Title (Phrase)** | `24–28 pt` | Display Bold, line-spacing `1.12` | Left-aligned (never centered) |
| **Column / Sub-Section Phrase** | `15–17 pt` | Body Bold, Primary | Left-aligned |
| **Beamer Level-1 Bullet** | `13.5–14.5 pt` | Body Regular, line-spacing `1.22` | Left-aligned, hanging indent `0.24 in` |
| **Beamer Level-2 Sub-Bullet** | `12.0–13.0 pt` | Body Regular, Muted Slate | Left-aligned, hanging indent `0.46 in` |
| **Booktabs Table Cell** | `11.0–12.5 pt` | Body Regular (Bold headers/focal row) | Left text / Right numbers |
| **Kicker / Folio / Source Note** | `8.5–9.5 pt` | Body Regular, `+100` tracking (caps) | Col 1 left / Col 12 right |

- **Scale Tension Rule**: On every content slide, `slide_title_pt / body_pt >= 1.55`.
- **Weight Restraint**: Use at most **2 weights** per family (Regular + Bold). Use Italic ONLY for mathematical variables, statistical symbols (`p`, `t`, `N`, `R²`), book/journal titles, or calibrated single-word emphasis.

---

### 3. Complete Anti-AI-Slop Blacklist (`R01` + `R02`)

Every item below triggers an automatic **FAIL** in [scripts/audit_pptx_design.py](../scripts/audit_pptx_design.py):

| Banned Pattern | OOXML / Structural Signature | Editorial Replacement |
|---|---|---|
| **Left-Accent-Bar Card** | Narrow vertical colored bar (`0.04–0.14 in` wide) attached to a shaded rectangle | Open column alignment + short top horizontal rule (`1.5 pt`) or bold Capitalized Heading |
| **Rounded Rectangle Container** | `a:prstGeom prst="roundRect"` or `snip*Rect` | Open typography bounded by negative space and `0.5 pt` hairlines |
| **Repeated Card Grid** | `>= 2` filled rectangles of similar dimensions housing text (2×2, 3×1, 2×3) | `horizontal_ledger`, `two_column_contrast`, or `matrix_framework` |
| **Floating Drop Shadow** | `a:outerShdw`, `a:innerShdw`, `a:prstShdw` | Flat architectural plane (`shadow.inherit = False`) |
| **Gradient Fill** | `a:gradFill` on canvas, shapes, headers, or text | Flat solid canvas (`paper`) and solid typography |
| **Glow / Soft Edge / Neon** | `a:glow`, `a:softEdge`, `a:reflection` | Pure high-contrast ink on paper |
| **Glassmorphism** | Semi-transparent filled overlay (`a:alpha < 95000`) layered over content | Clean non-overlapping grid zones |
| **Capsule / Pill Badge** | Small filled rounded or rectangular tag (`h <= 0.45 in`) around a keyword | Tracked uppercase plain-text kicker (`9 pt`) above a thin hairline |
| **Decorative Geometry** | Floating circles, blobs, chevrons, stars, corner bars, dotted grids | Intentional open negative space |
| **Icon / Emoji Slop** | Linear icons beside bullets/headings, or Unicode emojis (`🚀💡📊✨🔥🎯`) | Minimal geometric Beamer markers (`▸`, `–`) and crisp ordinal numerals (`01`, `02`) |

---

### 4. The 5-Tier Semantic Box Grammar (实心 vs. 描线 vs. 虚线 vs. 微底 vs. 无框)

Open card-free typography remains the default for prose slides, but high-density **research-report flowcharts (`research_roadmap_flow`, `mechanism_architecture_flow`)** and **system architecture diagrams** require crisp rectangular containers to express hierarchy, grouping, and causal coupling. Every box inside a diagram MUST obey this strict 5-tier semantic grammar (**always sharp 90° corners, zero drop shadows, zero gradients**):

| Tier | Visual Style | Exact Semantic Role | Hard Restraint Rule |
|---|---|---|---|
| **Tier 1 — Solid Primary (`实心主色`)** | Filled `palette.primary`, crisp bold white text | Major track header bar or top-level module anchor (e.g., `Track 01`, `Core Algorithm`) | Total solid primary fill `<= 15%` of slide area; sharp `90°` corners; zero bottom banner bar on slide footers |
| **Tier 2 — Solid Accent (`实心强调色`)** | Filled `palette.accent`, crisp bold white text | Single converging hub, core bottleneck, or focal deliverable node | Strictly **`1–2` nodes max per slide (`<= 5%` area)**; NEVER stack two touching solid accent blocks |
| **Tier 3 — Soft Tinted Zone (`浅微底虚线区`)** | Filled `palette.table_tint` + `0.90 pt` subtle dashed border | Downstream synthesis zone, shared subsystem boundary, or inline header sub-band | Zero drop shadow; single flat tint from locked palette only |
| **Tier 4 — Hairline Outlined Node (`纯白细描线`)** | Pure `#FFFFFF` interior + `0.95–1.10 pt` crisp border | Standard workflow steps (**solid Primary** border) vs. feedback, auxiliary, or optional validation steps (**dashed Muted** border) | Never rounded; never colored rainbow borders; zero left-accent card stripes |
| **Tier 5 — Open Typography (`无框开放排版`)** | Zero box; anchored only by whitespace or a `1.25 pt` top hairline | `R2` Argument-First lead bullets, diagram explanatory notes, and `R8` hairline-anchored conclusion takeaway | Replaces heavy solid dark bottom bars used in cluttered templates |

---

### 5. Cognitive Psychology & Evidence-Based Multimedia Principles (Mayer 2009, Kosslyn 2007, UCSD Multimedia)

In addition to 12×8 grid editorial design, `clean-academic-pptx` codifies eight evidence-based multimedia learning recommendations synthesized by **UC San Diego Multimedia Services** from **Richard Mayer's _Multimedia Learning_ (2009)** and **Stephen Kosslyn's _Clear and to the Point_ (2007)**:

| Evidence-Based Principle | Cognitive Foundation | Mechanical Enforcement in This Skill |
|---|---|---|
| **1. Visuals Over Redundant Text (Redundancy Principle)** | Mayer (2009); Grady et al. (1998): graphics + spoken narration beat graphics + narration + verbatim onscreen prose. | `empirical_figure_dominant` supports full-width `C1..C12` exhibits with zero side prose; place detailed talking points in `speaker_notes` rather than cramming scripts onto the canvas. |
| **2. High-Resolution & Never Upscale > 100%** | Pixelated raster enlargements degrade visual clarity and subconsciously signal low rigor. | `chart_factory.py` renders at `300 DPI`; **`R03-IMAGE-UPSCALE`** (`audit_pptx_design.py`) inspects every placed `<p:pic>` and warns whenever effective resolution drops below `110 DPI`. Always use royalty-free, original, or properly attributed figures. |
| **3. Working-Memory "Rule of Four" (`<= 4` Bullets)** | Human working memory retains ~4 chunked concepts (`Kosslyn, 2007`). | `validate_deck_spec.py` enforces `<= 4` bullets per zone and concise chunked bullets; shift background explanations into `speaker_notes`. |
| **4. Progressive Reveal on Click (Temporal Contiguity)** | Mayer (2009): presenting corresponding spoken words and visuals simultaneously prevents premature slide reading. | Opt-in `"progressive_reveal": true` (slide or deck level) emits native ECMA-376 `<p:timing>` subtle `Appear` entrances per Beamer bullet — zero flashy fly-ins/bounces. Leave `false` (default) for standalone handouts / PDF exports. |
| **5. Dim Discussed Items (Principle of Salience)** | Kosslyn (2007): lowering contrast on completed items locks audience gaze onto the active point. | Opt-in `"dim_after_reveal": true` (paired with `progressive_reveal`) smoothly dims each previously discussed bullet to the palette's muted hairline neutral on the next click. |
| **6. Visual Signaling (Signaling Principle)** | Mayer (2009): explicit contrast cues guide viewers straight to essential evidence. | Single restrained **Accent** color highlights only focal curves, focal quadrants (`focal: true`), focal table rows (`highlight_rows`), or critical paths. |
| **7. Zero Decorative / "Seductive" Illustrations** | Mayer (2009): only **Representational**, **Organizational**, and **Explanative** visuals aid comprehension; purely decorative illustrations steal cognitive load. | Enforced by `R02` anti-slop rules: zero clip art, zero decorative geometry, zero icon spam; every chart/diagram must encode quantitative or structural meaning. |
| **8. Mandatory Digital Accessibility Alt Text** | Screen-reader & LMS distribution accessibility (WCAG / UCSD). | `build_academic_deck.py` automatically writes OOXML `p:cNvPr[@descr]` alt text on EVERY content figure (using explicit `alt_text` or auto-inferred from `chart_spec`/`figure_caption`/`equation_latex`) and marks paper-grain backdrops as decorative (`adec:decorative`); **`R04-ALT-TEXT`** audits all figures post-build. |

> **Live Talk vs. Standalone Handout Distinction**: Following UCSD & Kosslyn (2007), sparse visual-first decks with `progressive_reveal: true` + `speaker_notes` maximize live/video learning, whereas archival handouts shared without narration should keep `progressive_reveal: false` and include concise self-contained `Note.` captions.


---

## Part 2 — Curated Color Cards, Archival Paper Backdrops & Fashion Tonal Discipline

Nature- and architecture-derived palettes (botanical greens, auburn, lotus nocturne, museum bistre, alpine violet) look lifeless on harsh default `#FFFFFF` slides. Every color card below is paired with a **tone-matched archival paper canvas**, a **dark matte cover/divider canvas**, and an optional **asymmetric photographic backdrop** while strictly obeying Rule 04 (**1 Primary + 1 Accent + Neutrals**).

---

### 1. Six Curated Editorial Color Cards (HEX / RGB / CMYK & Role Mapping)

Generate a live visual swatch sheet anytime via:
```bash
python3 scripts/backdrop_factory.py --catalog /tmp/color_cards.png
```

| Preset ID | Source Swatches (HEX) | Rule 04 Primary (Structure) | Rule 04 Accent (Focal Data) | Matched Paper Backdrop | Dark Cover Canvas / Ink / Accent | Ideal Academic Mood |
|---|---|---|---|---|---|---|
| `orchard_spring` | Auburn `#AA333C`, Light Sky `#99D2FB`, Light Orange `#FBD3AC`, Olivine `#9AA864`, Dark Moss `#3C5227` | `#3C5227` Dark Moss | `#AA333C` Auburn | `#FAF4EC` Warm Orchard Cotton | `#2D3F1C` / `#FBD3AC` / `#99D2FB` | Agricultural econ, sustainability, urban/architecture |
| `woodland_glaucous` | Glaucous `#59789F`, Powder Blue `#A9B6C4`, Vanilla `#ECE69D`, Moss `#7A9445`, Dark Green `#243C2C` | `#243C2C` Woodland Green | `#59789F` Glaucous Blue | `#F6F7F1` Soft Mist Linen | `#243C2C` / `#ECE69D` / `#A9B6C4` | Climate policy, public health, environmental management |
| `meadow_olive` | Jonquil `#EAC800`, Arylide `#EAD465`, Vanilla `#F5EAB9`, Olive `#7E8407`, Dark Moss `#254E06` | `#254E06` Deep Moss | `#8C7400` Calibrated Ochre *(AAA contrast)* | `#FAF7EA` Warm Vanilla Paper | `#254E06` / `#F5EAB9` / `#EAD465` | Energy transition, ecology, agricultural science |
| `lotus_nocturne` | Dark Green `#0A3323`, Moss `#839958`, Beige `#F7F4D5`, Rosy Brown `#D3968C`, Midnight `#105666` | `#0A3323` Lotus Dark Green | `#A45B51` Calibrated Rosy Brown | `#FBF9EE` Archival Beige Paper | `#0A3323` / `#F7F4D5` / `#D3968C` | Strategy, humanities, flagship keynote, monograph defense |
| `bistre_atelier` | Seal Brown `#6B2717`, Satin Gold `#CC9E4C`, Dun `#E0D0B6`, Cadet Gray `#8B9EA5`, Bistre `#442C1B` | `#442C1B` Archival Bistre | `#6B2717` Seal Brown | `#F7F2E9` Museum Dun Parchment | `#442C1B` / `#E0D0B6` / `#CC9E4C` | Finance history, organizational theory, law, architecture |
| `alpine_violet` | Black Olive `#42423A`, Asparagus `#769365`, Columbia Blue `#C6D6E5`, Air Blue `#749AB2`, English Violet `#5D4C68` | `#42423A` Black Olive | `#5D4C68` English Violet | `#F3F6FA` Cool Alpine Mist | `#32332C` / `#C6D6E5` / `#769365` | Computational social science, quantitative methods, biotech |

---

### 1B. Four International Fashion Tone-on-Tone Impressionist Cards (`chart_ramp` Enabled)

Derived from 7-stop Impressionist coastal/fjord oil-painting tonal scales, engineered strictly under **International Fashion Editorial Color Laws** (*The Row*, *Loro Piana*, *Céline*, *Hermès*, *Cereal Magazine*):

| Preset ID | 7-Stop Source Ladder (HEX) | Rule 04 Primary | Rule 04 Accent | Matched Warm/Mist Paper (`70%`) | Dark Cover (`Canvas / Ink / Accent`) | Built-In Tone-on-Tone `chart_ramp` |
|---|---|---|---|---|---|---|
| `riviera_celadon` | `#1A73A2 → #1793B1 → #45A1CB → #7FBADB → #90D7BC → #BFE4DB → #FCF9DE` | `#135578` Deep Cerulean | `#0E748D` Ocean Teal | `#FBF9EE` Warm Sunlit Sand *(warm-cool counterpoint)* | `#124866` / `#FCF9DE` / `#90D7BC` | 6-stop Cerulean → Seafoam ladder |
| `fjord_ultramarine` | `#15347B → #1543AC → #255DBA → #1E7BD3 → #4FA9EB → #A8D8F9 → #D0EFF5` | `#15347B` Midnight Ultramarine | `#1543AC` Klein Cobalt | `#F4F9FB` Glacier Mist | `#15347B` / `#E8F7FA` / `#4FA9EB` | 6-stop Ultramarine → Ice Sky ladder |
| `normandy_periwinkle` | `#27478C → #3F6CC4 → #5E88CC → #7DA1DE → #ABC2EC → #E4D9E5 → #EEE5D2` | `#27478C` Indigo Slate | `#3F6CC4` Cornflower Cobalt | `#F8F5EE` Warm Linen Chalk *(Parisian quiet luxury)* | `#27478C` / `#EEE5D2` / `#ABC2EC` | 6-stop Indigo → Dusty Lilac ladder |
| `lagoon_impressionist` | `#176997 → #1B75CB → #2F9DE3 → #58BCEA → #7ED5D8 → #A6D9F7 → #DAEBDF` | `#176997` Deep Lagoon | `#145FA6` Brilliant Cerulean | `#F4F9F6` Celadon Mist | `#124F73` / `#EFF7F1` / `#7ED5D8` | 6-stop Lagoon → Pale Sky ladder |

---

### 1C. Five International Fashion Editorial Color Laws (国际时尚设计配色准则)

Never spread all 5–7 swatches of a color card equally across a slide. Apply haute-couture & luxury editorial discipline:

1. **70–25–5 Quiet Luxury Proportion (`70% 呼吸底色 : 25% 结构主墨 : 5% 焦点点睛`)**:
   - Stricter and calmer than commercial `60–30–10`. Let the softened Step-7 ground (`#F8F5EE` Warm Linen, `#FBF9EE` Sunlit Sand, `#FBF9EE` Archival Beige) hold `>= 70%` of slide surface; reserve `25%` for Step-1 deep structural ink, booktabs rules, and baseline data; restrict focal chromatic highlights to `<= 5%`.
2. **Tone-on-Tone Monochromatic Layering (`同色系明度叠穿`, *Max Mara / Loro Piana*)**:
   - Multi-series quantitative visuals (think-cell stacked bars, Marimekko, donuts, multi-cohort lines) step smoothly along ONE hue's `chart_ramp` luminance ladder (`L = 22% → 42% → 62% → 80%`) rather than adding competing hues. Depth comes from **value (明度) and chroma (纯度) steps**, never rainbow palettes.
3. **Warm-Cool Temperature Counterpoint (`冷暖温度平衡`, *Hermès / Céline*)**:
   - Cool primaries (`riviera_celadon`, `normandy_periwinkle`) are grounded by **warm paper undertones** (Sunlit Sand `#FBF9EE`, Warm Linen Chalk `#F8F5EE`) and Dusty Lilac (`#E4D9E5`) so slides feel curated rather than clinically cold.
   - Conversely, warm earthy primaries (`bistre_atelier`, `crimson_consulting`) are cooled by **Cadet Gray (`#637379`)** or **crisp white (`#FFFFFF`)**.
4. **Luminance Hierarchy & WCAG Projector Floor (`低饱和高级灰 + 硬对比度下限`)**:
   - Pastel runway swatches (`#90D7BC`, `#A8D8F9`, `#ABC2EC`, `#E4D9E5`, `#FCF9DE`) are **strictly forbidden for light-background body text**. Map them strictly to dark-cover typography, subtle table tints, or chart fills; every palette in `design_tokens.py` is mathematically verified via `check_wcag_legibility()` (`primary_on_paper >= 5.5:1`, `ink_on_paper >= 10:1`, `accent_on_paper >= 4.5:1`, `dark_ink_on_dark >= 8.0:1`).
5. **Tactile Materiality Over Synthetic Effects (`材质肌理替代合成特效`)**:
   - Replace synthetic gradients/glows/glassmorphism with real editorial materiality: fine cotton-paper micro-grain (`backdrop_mode: "paper_grain"`), matte deep-pigment covers (`dark_canvas: true`), and unblurred asymmetric photography (`backdrop_photo` in `C9–12`).

---

### 2. Three Anti-Slop Backdrop Pairing Modes (配底图规范)

Never slap busy photos behind body text or use translucent glassmorphism overlays (Rule 02). Pair color cards cleanly using these three built-in modes in `deck.json`:

1. **Archival Cotton-Paper Grain (`"backdrop_mode": "paper_grain"`)** *(Recommended for all 6 color cards)*:
   - Generates a zero-gradient micro-grain paper texture (`±2.6` monochromatic RGB fiber amplitude via [scripts/backdrop_factory.py](../scripts/backdrop_factory.py)) matched exactly to the color card's `paper` tint.
   - Eliminates sterile white flatness while keeping tables, Beamer bullets, and 300-DPI Matplotlib plots 100% razor sharp.
2. **Matte Dark Editorial Cover / Section Dividers (`"dark_canvas": true`)**:
   - Available on `cover_editorial` and `section_monolith` slides.
   - Uses the card's deepest natural tone (`#0A3323` Lotus Dark Green, `#442C1B` Bistre, `#243C2C` Woodland Green) as a calm matte backdrop with high-contrast pale Beige/Dun/Vanilla Serif display type (`>= 8:1` WCAG contrast) and warm Rosy Brown / Gold focal hairline punctuation.
   - Content slides immediately return to the matched light archival paper so empirical figures and booktabs tables remain effortless to read in bright lecture halls.
3. **Asymmetric Photographic Right Panel (`"backdrop_photo": "path/to/photo.jpg"`)**:
   - Available on `cover_editorial` and `section_monolith` slides.
   - Crops a curated architectural, botanical, or research specimen photograph cleanly into **Cols 9–12 full bleed** (`prepare_asymmetric_photo_panel`), separated by a single `0.75 pt` hairline from the solid matched-paper typography canvas in **Cols 1–8**. Zero text placed over busy photography, zero blurry glass boxes.


---

## Part 3 — Unified HTML+SVG Art Direction, Single-Palette Color Lock & Critique Loop

> **`v5.0.0` Core Architecture**: Unifies magazine/consulting graphic design craft (**HTML + CSS Grid/Flex + Inline SVG**) with **100% Native Editable `.pptx` export** and **WorkBuddy / low-token reliability** — without ever compromising single-palette unity or academic rigor.

---

### 1. The Tri-Track Execution Router (Choose Based on Model Strength & Environment)

| Track | Best For | What the Model Authors | Build & Quarantine Command |
|---|---|---|---|
| **Track A — Art-Directed HTML + Custom SVG** | Strong vision-capable agents (Antigravity, Claude Code, Codex, Cursor) creating flagship covers, bespoke illustrations, Sankey flows, or magazine layouts | Direct 16:9 (`1280×720`) `<section class="slide">` HTML + CSS + inline `<svg>` locked strictly to ONE `:root` palette from `design_tokens.py` | `python3 scripts/html_to_pptx.py deck.html -o out.pptx --palette editorial_monograph --strict --audit-text --preview-dir ./previews` |
| **Track B — WorkBuddy / Fast-Model Safe HTML+SVG** *(Recommended Default When Chrome Available)* | **WorkBuddy**, fast/low-token models, or automated empirical decks that need modern HTML+SVG polish with ZERO raw CSS/SVG coordinate risk | ONLY safe whitelisted `deck.json` — `deck_to_html.py` + `svg_factory.py` deterministically generate single-palette Editorial HTML + Parametric SVG (Bézier Sankey, Architectural Plate, Corridor Pin Map, Smooth Waves, Hanging Bars, Circular Node-Links) | `python3 scripts/run_strict_pipeline.py deck.json -o out.pptx --renderer html --html-out deck.html --auto-fix --preview-dir ./previews` |
| **Track C — Pure-Python Zero-Browser Fallback** | Sandboxes/CI without Chromium/Playwright, or pure econometric/think-cell/PM Matplotlib decks | Safe whitelisted `deck.json` (`--renderer python` or automatic fallback under `--renderer auto`) | `python3 scripts/run_strict_pipeline.py deck.json -o out.pptx --renderer auto --auto-fix --preview-dir ./previews` |

---

### 2. Hard Mechanical Guardrails for Track A & Track B (`html_to_pptx.py --strict`)

1. **Single-Palette Unified Color Lock (`R04-HTML-COLOR-DRIFT`)**:
   - Every deck MUST declare ONE palette (`<body data-palette="editorial_monograph">` or `--palette <preset>`).
   - `html_to_pptx.py` scans **every computed CSS color** (`background`, `color`, `border`) AND **every inline `<svg>` `fill`/`stroke` hex** across all slides and rejects foreign hues or mixed canvas colors (never mix warm cream paper with pure white or navy slides inside one presentation).
2. **Real Browser DOM Overflow Gate (`R03-DOM-OVERFLOW`)**:
   - Measures real Chromium `scrollHeight <= 722` / `scrollWidth <= 1282` and internal clipped containers — zero heuristic character-width guessing.
3. **CSS Anti-AI-Slop Gate (`R01/R02`)**:
   - Blocks `box-shadow`, CSS `linear-gradient` / `radial-gradient`, and rounded rectangular container cards (`border-radius > 2.5px` on non-circles).
4. **100% Native Editable `.pptx` Compilation**:
   - Text leaves (`h1..h6`, `p`, `li`, `div`) -> native multi-run PowerPoint textboxes (with exact `0.75 pt/px` conversion and native OOXML `<a:buChar>` hanging bullets).
   - `<table>` -> native editable Booktabs PowerPoint tables preserving `winner_cells` tints and razor-continuous rules.
   - Flat CSS containers & partial hairline borders -> native sharp 90° PowerPoint shapes & straight connectors (`ppt/theme/theme*.xml` shadows stripped).
   - Complex `<svg>` illustrations / charts -> embedded as crisp **3× Retina (~288–300 DPI) transparent PNGs** with OOXML `alt_text` (`descr`) so vector art never fractures into hundreds of uneditable micro-fragments.
5. **Academic Voice Gate (`--audit-text`)**:
   - Runs `audit_slide_text.py` (6-Layer Humanizer, leading-zero `0.04`, ST-06 clean punctuation, anti-metaphor) on extracted DOM text.

---

### 3. Mandatory Art-Director Critique & Polish Loop (Track A)

Before delivering any Track A HTML+SVG deck, inspect BOTH `chrome_contact_sheet.png` (3× Chromium master) AND `pptx_roundtrip/contact_sheet.png` (compiled native `.pptx`):
- **Palette Cohesion (Strict Rule 04)**: Confirm all slides share ONE paper ground, ONE primary ink (plus its neutral tonal ladder), and ONE focal accent — **ZERO rainbow multi-hue palettes** (yellow/pink/teal/blue are strictly forbidden even in 4-cohort comparison views; differentiate peer series via Primary tonal steps + `solid / dashed / bold focal Accent / dotted` line styles).
- **Zero Collisions Inside SVGs**: Verify inline legends, curved callout arrows, pin labels, and axis ticks never overlap headers or data peaks.
- **Typographic Tension & Zero Widows**: Check `title / body >= 1.8×`, `font-variant-numeric: tabular-nums`, and trim 1–2 characters whenever a tile or KPI note strands a 1-character widow on its final line.
- **Round-Trip Editability**: Verify flex-centered banners with `<strong>` lead-ins, tables, and bullets all appear cleanly in the `.pptx` proof without clipped or missing runs.

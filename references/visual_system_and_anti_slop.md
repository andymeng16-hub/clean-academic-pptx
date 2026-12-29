# Restrained Visual System & Anti-AI-Slop Specification (`visual_system_and_anti_slop.md`)

Enforces **Rule 01**, **Rule 02**, and **Rule 04**: strict color restraint, maximum two font families, and complete eradication of AI-generated presentation clichés.

---

## 1. Strict Color Budget (1 Primary + 1 Accent + Neutrals)

Every deck selects **one** palette preset from [scripts/design_tokens.py](../scripts/design_tokens.py). **Zero ad-hoc hex colors** are allowed outside the locked preset.

| Preset ID | Best Disciplines | Primary (Structure / Titles) | Accent (Focal Data / Markers) | Paper Canvas | Body Ink | Muted Slate | Hairline | Table Tint |
|---|---|---|---|---|---|---|---|---|
| `oxford_editorial` *(Default)* | Management, Economics, Policy, Law | `#162B49` Oxford Navy | `#B83A2D` Editorial Vermilion | `#FAF9F6` Warm Alabaster | `#1C1E21` Charcoal | `#5A6068` Slate | `#D5D1C8` Warm Rule | `#F2F0EA` Soft Sand |
| `botanical_archive` | Life Sciences, Climate, Sustainability, Humanities | `#1B3B32` Deep Pine | `#A65D2E` Terracotta Ochre | `#F9F9F6` Ivory Paper | `#1B1E1D` Ink | `#565E5B` Moss Slate | `#D2D6D2` Sage Rule | `#EFF2EE` Pale Linen |
| `slate_monograph` | Computer Science, Engineering, Physics, Math | `#1E2733` Architectural Slate | `#C2412D` Signal Rust | `#FFFFFF` Gallery White | `#181B20` Carbon | `#59626E` Steel | `#D8DCE2` Cool Rule | `#F4F5F7` Light Mist |
| `burgundy_canon` | Finance, Strategy, History, Political Science | `#561C24` Archival Burgundy | `#254E70` Steel Prussian | `#FAF8F5` Cream Paper | `#1E1B1A` Espresso Ink | `#625B58` Warm Grey | `#D8D1C9` Stone Rule | `#F3EFEA` Parchment |
| `cobalt_amber` | Quantitative Methods, ML, Econometrics | `#143A66` Deep Cobalt | `#B05B1B` Burnished Amber | `#FFFFFF` Pure White | `#17191C` Graphite | `#5C626B` Ash | `#D6DAE0` Neutral Rule | `#F3F5F8` Cool Tint |
| `editorial_monograph` *(Modern Data-Viz)* | Business Analytics, Marketing, Empirical Strategy, Magazine Spreads | `#22252A` Graphite Charcoal | `#C43A32` Coral-Vermilion | `#FFFFFF` Gallery White | `#1E2126` Architectural Ink | `#6A707B` Slate Grey | `#DCE0E6` Crisp Hairline | `#F2F4F7` Architectural Mist |
| `grant_cobalt_crimson` | Grant Defenses, Research Reports, STEM Engineering | `#163A70` Scientific Cobalt | `#C23B2B` Scholarly Crimson | `#FFFFFF` Pure White | `#1C222B` Slate Ink | `#576375` Cool Slate | `#D5DFEC` Ice Rule | `#EEF3F9` Soft Cobalt Tint |

### Entity-Locked Strict Rule 04 Tonal Ladder (`v5.0.1`, Multi-View Data Storytelling — ZERO Rainbow Hues)
- When a deck tracks **3–4 named experimental groups, cohorts, or products** across multiple linked views (e.g., `V1`–`V4` across a Winner-Cell table, bubble diagnostic matrix, area-line dual-coding wave chart, retention curves, stacked winner mini-bars, and sharp 90° diagnosis tiles), **NEVER introduce extra rainbow hues** (such as ochre yellow, hot pink, teal, or blue).
- Instead, `palette.get_entity_colors()` & `palette.get_entity_tints()` derive **strictly from the locked 1-Primary + 1-Accent palette**:
  - `Slot 0`: Primary (`100%`, solid line `—`)
  - `Slot 1`: Deep Graphite (`78%` primary blended onto paper, dashed line `--`)
  - `Slot 2`: Focal Accent (`100%` — the **ONE** chromatic highlight across the entire deck, bold solid line `━`)
  - `Slot 3`: Cool Slate (`63%` primary blended onto paper, WCAG AA `>= 4.5:1` white-text contrast, dotted line `····`)
- **Strictly semantic, never decorative**: Non-winning peer bars recede to calm neutral mist gray, structural baseline anchors stay graduated cold gray, and the single Focal Accent ONLY illuminates the primary focal cohort, winning cells, or core policy signal — remaining 100% legible even in grayscale or colorblind projection.

### Color Functional Discipline
- **Primary (`>= 80%` of chromatic ink)**: Slide titles, section numbers, booktabs table rules, equation brackets, bold Beamer lead-ins, baseline data series.
- **Accent (`<= 10%` of slide surface)**: Focal empirical series / highlighted point estimate, Level-1 Beamer marker (`▸`), short editorial title accent rule (`0.9 in`), monumental KPI value.
- **Neutrals**: Background canvas (flat solid — never gradient), body text, secondary metadata/captions, `0.5 pt` structural hairlines, and optional faint table header tint (never cards!).
- **Forbidden**: Using a different color per column, per bullet, per step, or per category card.

---

## 2. Typography Discipline (Maximum 2 Font Families)

Choose **one** pairing from [scripts/design_tokens.py](../scripts/design_tokens.py) and lock it across the entire deck AND embedded Matplotlib figures:

| Pairing ID | Display / Titles / Numerals (SIL OFL 1.1) | Body / Bullets / Tables / Metadata (SIL OFL 1.1) | Ideal Context |
|---|---|---|---|
| `editorial_serif_sans` *(Default)* | `Source Serif 4` (Regular / Bold) | `Source Sans 3` (Regular / Bold) | English & quantitative/management academic talks (100% Free Commercial Use) |
| `clean_sans` | `Inter` (Regular / Bold) | `Inter` (Regular / Bold) | Single-family pure modernist sans-serif (CS / STEM) |
| `classic_baskerville` | `Libre Baskerville` (Regular / Bold) | `PT Sans` (Regular / Bold) | Humanities, architecture, high-end monograph talks |
| `cjk_editorial` | `Noto Serif CJK SC` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Chinese & bilingual academic presentations (思源宋体 + 思源黑体，免费可商用) |
| `cjk_modern_sans` | `Noto Sans CJK SC` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Modern minimalist Chinese data-visualization & business analytics decks (全无衬线极简风) |
| `cjk_source_han` | `Source Han Serif SC` (Bold) | `Source Han Sans SC` (Regular / Bold) | Chinese decks where Adobe Source Han family names are installed |
| `cjk_crossplatform` | `PT Serif` (Bold) | `Noto Sans CJK SC` (Regular / Bold) | Bilingual cross-platform Windows/macOS/Linux compatibility |

### Typographic Scale (High-Tension Editorial Hierarchy)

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

## 3. Complete Anti-AI-Slop Blacklist (`R01` + `R02`)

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

## 4. The 5-Tier Semantic Box Grammar (实心 vs. 描线 vs. 虚线 vs. 微底 vs. 无框)

Open card-free typography remains the default for prose slides, but high-density **research-report flowcharts (`research_roadmap_flow`, `mechanism_architecture_flow`)** and **system architecture diagrams** require crisp rectangular containers to express hierarchy, grouping, and causal coupling. Every box inside a diagram MUST obey this strict 5-tier semantic grammar (**always sharp 90° corners, zero drop shadows, zero gradients**):

| Tier | Visual Style | Exact Semantic Role | Hard Restraint Rule |
|---|---|---|---|
| **Tier 1 — Solid Primary (`实心主色`)** | Filled `palette.primary`, crisp bold white text | Major track header bar or top-level module anchor (e.g., `Track 01`, `Core Algorithm`) | Total solid primary fill `<= 15%` of slide area; sharp `90°` corners; zero bottom banner bar on slide footers |
| **Tier 2 — Solid Accent (`实心强调色`)** | Filled `palette.accent`, crisp bold white text | Single converging hub, core bottleneck, or focal deliverable node | Strictly **`1–2` nodes max per slide (`<= 5%` area)**; NEVER stack two touching solid accent blocks |
| **Tier 3 — Soft Tinted Zone (`浅微底虚线区`)** | Filled `palette.table_tint` + `0.90 pt` subtle dashed border | Downstream synthesis zone, shared subsystem boundary, or inline header sub-band | Zero drop shadow; single flat tint from locked palette only |
| **Tier 4 — Hairline Outlined Node (`纯白细描线`)** | Pure `#FFFFFF` interior + `0.95–1.10 pt` crisp border | Standard workflow steps (**solid Primary** border) vs. feedback, auxiliary, or optional validation steps (**dashed Muted** border) | Never rounded; never colored rainbow borders; zero left-accent card stripes |
| **Tier 5 — Open Typography (`无框开放排版`)** | Zero box; anchored only by whitespace or a `1.25 pt` top hairline | `R2` Argument-First lead bullets, diagram explanatory notes, and `R8` hairline-anchored conclusion takeaway | Replaces heavy solid dark bottom bars used in cluttered templates |

---

## 5. Cognitive Psychology & Evidence-Based Multimedia Principles (Mayer 2009, Kosslyn 2007, UCSD Multimedia)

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

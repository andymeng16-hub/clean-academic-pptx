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
| `swiss_cobalt` | Quantitative Methods, ML, Econometrics | `#143A66` Swiss Cobalt | `#B05B1B` Burnished Amber | `#FFFFFF` Pure White | `#17191C` Graphite | `#5C626B` Ash | `#D6DAE0` Neutral Rule | `#F3F5F8` Cool Tint |

### Color Functional Discipline
- **Primary (`>= 80%` of chromatic ink)**: Slide titles, section numbers, booktabs table rules, equation brackets, bold Beamer lead-ins, baseline data series.
- **Accent (`<= 10%` of slide surface)**: Focal empirical series / highlighted point estimate, Level-1 Beamer marker (`▸`), short editorial title accent rule (`0.9 in`), monumental KPI value.
- **Neutrals**: Background canvas (flat solid — never gradient), body text, secondary metadata/captions, `0.5 pt` structural hairlines, and optional faint table header tint (never cards!).
- **Forbidden**: Using a different color per column, per bullet, per step, or per category card.

---

## 2. Typography Discipline (Maximum 2 Font Families)

Choose **one** pairing from [scripts/design_tokens.py](../scripts/design_tokens.py) and lock it across the entire deck AND embedded Matplotlib figures:

| Pairing ID | Display / Titles / Numerals | Body / Bullets / Tables / Metadata | Ideal Context |
|---|---|---|---|
| `editorial_serif_sans` *(Default)* | `Georgia` (Regular / Bold) | `Helvetica Neue` (Regular / Bold) | English & quantitative/management academic talks |
| `swiss_sans` | `Helvetica Neue` (Regular / Bold) | `Helvetica Neue` (Regular / Bold) | Single-family pure Swiss International style (CS / STEM) |
| `classic_baskerville` | `Baskerville` (Regular / Bold) | `Avenir Next` (Regular / Bold) | Humanities, architecture, high-end monograph talks |
| `cjk_editorial` | `Songti SC` (Bold) | `PingFang SC` (Regular / Semibold) | Chinese & bilingual academic presentations (macOS native) |
| `cjk_crossplatform` | `Georgia` / `STSong` | `Arial` / `Hiragino Sans GB` | Cross-platform Windows/macOS compatibility |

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

# LaTeX Beamer Bullets, Booktabs Tables, Equations & Charts (`beamer_and_data_typography.md`)

Technical formatting manual ensuring every analytical element on a slide looks like a publication-grade academic print spread rather than a corporate PowerPoint template.

---

## 1. LaTeX Beamer Bullet Hierarchy in PowerPoint

Modeled directly on classic LaTeX Beamer (`default` / `metropolis` / `madrid` structural clarity without colored header boxes):

### Visual Specification
- **Level 1 Bullet (`level: 0`)**:
  - Uses **native ECMA-376 OOXML `<a:buChar char="•"/>`** with `<a:buClr>` in **Accent** color and exact hanging indent `marL = 0.20 in`, `indent = -0.20 in`. Never fake bullet indents with manual spaces — native `<a:buChar>` guarantees that Line 1 and all wrapped continuation lines share the exact same vertical rail (`x + 0.20 in`).
  - Optional **Bold Lead-In Phrase**: Every-Word-Capitalized nominal phrase + colon (`Identification Strategy:`), rendered in **Primary** bold, followed immediately by regular **Body Ink** long sentence ending with a period.
  - Font size: `13.5–14.5 pt`, line spacing `1.22`, paragraph `space_after = 10 pt`.
- **Level 2 Sub-Bullet (`level: 1`)**:
  - Uses native OOXML `<a:buChar char="–"/>` in **Muted Slate** color with `marL = 0.40 in`, `indent = -0.18 in`.
  - Font size: `12.0–13.0 pt`, **Muted Slate**, line spacing `1.18`, paragraph `space_after = 6 pt`.
- **Hard Density Cap**:
  - `<= 4` Level-1 items per content column (`<= 5` only in full-width layouts).
  - `<= 2` Level-2 sub-items per Level-1 parent.
  - Total words per slide target: `45–110` English words (or `70–170` Chinese characters), preserving `>= 28%` negative space.

---

## 2. Booktabs Three-Line Academic Tables (三线表)

Standard PowerPoint table presets add heavy alternating color bands and vertical grids — all forbidden. Our builder generates true **LaTeX `booktabs`** tables directly via OOXML cell border manipulation:

| Rule | Thickness | Color | Placement |
|---|---|---|---|
| `\toprule` | `1.5 pt` | Primary | Top edge of Row 0 (Header) |
| `\midrule` | `0.75 pt` | Primary | Bottom edge of Row 0 (Header) |
| Optional Group Rule | `0.4 pt` | Hairline Neutral | Above final summary / N / R² block |
| `\bottomrule` | `1.5 pt` | Primary | Bottom edge of Final Row |
| **Vertical Borders** | `0 pt` (None) | Transparent | **Strictly zero vertical lines** |
| **Interior Row Gridlines** | `0 pt` (None) | Transparent | Whitespace separates rows cleanly |
| **Header Fill** | None (or optional subtle `table_tint`) | Transparent / Neutral | Never dark saturated primary fill boxes |

### Alignment & Number Formatting
- **Column 0 (Variable / Model Stub)**: Left-aligned, Every-Word-Capitalized labels (with indented sub-rows for standard errors in parentheses `(0.014)` in Muted Slate).
- **Numeric Columns**: Right-aligned (or centered for column headers `(1)`, `(2)`, `(3)`), fixed decimal precision (`0.042***`), **strict leading-zero retention (`0.04`, `-0.04`, `(0.024)`, `p < 0.01`, NEVER `.04` or `-.04`)**, explicit significance legend in footer (`* p < 0.10, ** p < 0.05, *** p < 0.01`).
- **Focal Column / Row Highlight**: Highlight **at most one** focal row or column using **Bold Primary** or **Accent** text (or faint `table_tint` background on that single row) — never rainbow heatmaps!

---

## 3. Formal Equations & Specifications

- Render short equations natively in crisp Display Italic (`18–20 pt`, Primary ink) OR render complex LaTeX equations (`\sum`, `\mathbb{E}`, `\beta_{it}`, fractions) via `chart_factory.py` (`matplotlib.mathtext`, 300 DPI, paper-matched background, matched Primary ink).
- Frame the equation zone strictly with **two thin horizontal hairlines** (`0.75 pt` Primary above and below, generous `0.18 in` vertical padding) — **never** put a colored box or shadow behind an equation!
- Pair with right-hand or lower Beamer bullets defining every index (`i`, `t`, `g`) and identifying assumption.

---

## 4. Empirical Charts & Figures (`chart_factory.py`)

All embedded charts obey **Tufte Data-Ink Discipline** and lock to the exact deck palette from `design_tokens.py`:
- **Background**: Matches slide `paper` canvas (`#FAF9F6` or `#FFFFFF`) seamlessly — zero visible rectangular image border!
- **Spines**: Remove top and right spines (`spines['top'].set_visible(False)`, `spines['right'].set_visible(False)`). Keep subtle `0.6 pt` left/bottom axes in Muted Slate.
- **Gridlines**: Optional ultra-faint horizontal gridlines (`0.4 pt`, `hairline` color, `alpha=0.6`) ONLY when reading exact magnitudes; zero vertical gridlines unless marking a treatment shock (`t = 0`, dashed `1.0 pt` Accent line).
- **Color Allocation**:
  - Primary baseline / control / prior methods → **Muted Slate** or **Primary**
  - Focal treatment / proposed method / significant window → **Accent**
  - Zero rainbow palettes, zero 3D bars, zero boxed legends (prefer direct end-of-line or above-bar labels!).
- **Resolution & Aspect Lock**: Render at **300 DPI** sized to the exact target grid rectangle `(width_in, height_in)` from `grid_engine.py` so images are NEVER stretched or distorted when placed into `.pptx`!

---

## 5. ABS 4* / UTD24 Figure, Caption & `Note.` Standards (Aligned With `abs4-management-audit`)

Every empirical table, figure, and bullet interpretation follows top-tier management & economics journal standards (*AMJ*, *SMJ*, *ASQ*, *MS*, *JFE*, *AER*):

### 5.1 Self-Contained Title Formulas (Zero Generic Labels)
Never write vague titles like *"Event Study Plot"*, *"Main Regression Results"*, *"Robustness Checks"*, or *"Moderation Effect"*. Always name the **exact design/estimator, independent variable, dependent variable, and reference period/statistic**:
- *Event Study*: `Dynamic Effects Of Municipal Carbon Pricing On Corporate Clean Patenting (Normalized To t = -1)`
- *Moderation*: `Marginal Effect Of Carbon Pricing On Clean Patenting Across Observed Firm Liquidity`
- *Robustness*: `Sensitivity Of Clean Patenting Estimates Across Alternative Estimators And Identification Bounds`

### 5.2 Mandatory 5-Item Self-Contained `Note.` Block (Zero Prose Semicolons)
Every table/figure `Note.` (rendered in `source` or `table.note`) must let a reader interpret the exhibit without body text, using **short declarative sentences ending in periods** (NEVER prose semicolons `;` — preserve semicolons strictly inside APA parenthetical multi-work citations like `(Author A, 2020; Author B, 2021)`):
1. **Sample & Unit**: exact `N` (observations and unique firms/clusters) plus time span.
2. **Variable Units**: exact DV/IV operationalization (counts, log points, SDs, ratios).
3. **Estimator & FE**: e.g., doubly robust Callaway and Sant'Anna (2021) with firm and industry-by-year FE.
4. **Uncertainty & Clustering**: 95% confidence intervals or SEs in parentheses with exact clustering level and cluster count.
5. **Visual / Statistical Keys**: omitted reference period (`t = -1`), joint pre-trend Wald `p`, and significance legend (`* p < 0.10, ** p < 0.05, *** p < 0.01`, always retaining leading zeros!).

### 5.3 Flagship ABS 4* Econometric Plots (`chart_factory.py`)
- **`event_study`**: Includes `pretrend_p` (Joint Pre-Trend Wald `p`) and `ref_period` (`t = -1` reference marker) directly on the plot, with 95% simultaneous CIs.
- **`marginal_effects_jn`**: Johnson–Neyman marginal effects plot ($\partial Y / \partial X$ across observed $Z$) with 95% CI ribbon, `0.00` dashed line, overlaid density histogram of $Z$, and `Z*` cutoff annotation.
- **`inverted_u`**: Haans et al. (2016) curvilinear plot across observed $[X_{\min}, X_{\max}]$ with 95% CI ribbon, turning point $X^*$, Fieller 95% CI bracket, density histogram, and Lind–Mehlum U-test `p`.
- **`forest_robustness`**: Horizontal coefficient ("rope-ladder") plot comparing baseline $\hat{\beta}$ and 95% CIs across 6–12 robustness specifications against `0.00` and baseline vertical reference lines.

### 5.4 Economic Oomph & Anti-Verbosity Discipline (`VB-01`–`VB-08`)
- Translate every focal coefficient into **economic magnitude** (%, SD, patents, dollars) rather than bare `p < 0.01` worship (`VB-07`).
- When comparing subgroups, never claim *"significant in Group A (p = 0.04) and insignificant in Group B (p = 0.11)"* proves a difference without reporting the formal cross-group interaction/equality test (Gelman & Stern, 2006).
- Eliminate zombie nominalization chains (`VB-01`), table-reading narration (`VB-02`), throat-clearing (`VB-03`), and pleonasms (`VB-04`).


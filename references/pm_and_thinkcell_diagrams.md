# Grid-Positioned Project Management Diagrams & think-cell Charts (`pm_and_thinkcell_diagrams.md`)

All project management diagrams and consulting-grade quantitative charts follow the exact same **12×8 Swiss Editorial Grid**, **1 Primary + 1 Accent + Neutrals** palette, **<= 2 font families**, **zero cards/rounded boxes/shadows**, **Every-Word-Capitalized labels**, and **Leading-Zero decimal formatting (`0.04`, `-0.04`, `0.96`, NEVER `.04`)**.

---

## 1. Native Grid-Positioned Project Management Archetypes (`build_academic_deck.py`)

Fully editable native PowerPoint vector shapes & hairlines snapped directly to the 12-column × 8-row grid:

| Archetype ID | PM / Research Use Case | Grid Composition & Editorial Visual Encoding |
|---|---|---|
| `gantt_roadmap` | Grant Workplan, R&D Roadmap, Thesis Schedule, think-cell Gantt | `C1–4` Work Packages; `C5–12` equal period columns with `0.4 pt` vertical hairlines; flat razor-sharp horizontal data bars (`Primary` baseline, `Accent` critical path, `Muted` completed); `◆` Accent milestone markers; optional vertical Review Gate line. |
| `wbs_hierarchy` | Work Breakdown Structure, Research Program Architecture | Level-0 Root centered on `C4–9` bounded by top/bottom hairlines; orthogonal vertical stem + horizontal bus connecting 3–4 open column Work Packages (`1.1`, `1.2`, ...) with hairline-guided Level-2 deliverables. Zero boxed cards. |
| `cpm_network` | Critical Path Method (CPM), PERT Dependency Graph | Open hairline-anchored activity nodes mapped to `(stage, lane)` grid channels with `ID | Duration | ES/EF | Float`; orthogonal right-angle dependency connectors (`1.6 pt` Accent for Critical Path, `0.75 pt` Muted for non-critical). |
| `raci_matrix` | Research Consortium / Cross-Functional Governance | True LaTeX `booktabs` three-line table (`\toprule`, `\midrule`, `\bottomrule`, zero vertical borders) coding `R` in **Bold Accent**, `A` in **Bold Primary**, `C`/`I` in Muted Slate. Zero colored badges. |
| `stage_gate` | Clinical Trial / Product / Grant Phase-Gate Governance | 3–4 open horizontal stages across `C1–12` separated by tall `1.4 pt` vertical Accent **Gate Hairlines** (`GATE 1`, `GATE 2`, ...), pairing Capitalized Stage Titles with Beamer Go/No-Go criteria. |

---

## 2. think-cell & Project Analytics Chart Library (`chart_factory.py`)

Plug any `chart_spec` directly into `empirical_figure_dominant` (set `mirror: true` to alternate Left/Right focal gravity) or render standalone at 300 DPI:

| `chart_spec.type` | Signature think-cell / PM Features |
|---|---|
| `waterfall_bridge` | Start Total (`Primary`) → Positive (`Accent`) / Negative (`Muted`) Deltas → End Total (`Primary`), dashed step connector lines, signed leading-zero values (`+0.14`, `-0.04`), and overhead orthogonal total-bridge arrow (`+0.18`). |
| `stacked_bar_cagr` | Totals printed directly above every column, interior segment values, direct right-hand series labels (zero legend box), and overhead orthogonal **CAGR / level-difference arrows** (`CAGR +12.4%`). |
| `clustered_diff_bar` | Paired Baseline (`Primary`) vs. Treated/Focal (`Accent`) bars with overhead **pairwise orthogonal difference brackets** (`+0.14***`). |
| `marimekko` | Variable-width Mekko columns encoding category share (`%` on top) × 100% stacked composition inside, with direct right-edge segment labels. |
| `butterfly_tornado` | Centered sensitivity / robustness tornado chart around `0.00` (or baseline) comparing downside (`Primary`) vs. upside (`Accent`) bounds. |
| `evm_burndown` | Earned Value Management (`PV`, `EV`, `AC`) progress curves with direct end-of-line labels and computed `SPI` / `CPI` indices (`SPI = 0.96`, `CPI = 1.04`). |
| `risk_matrix` | Quantitative `0.00–1.00` Probability × Impact 4×4 Swiss hairline grid with subtle Accent tint strictly in the `[0.50..1.00]²` High Exposure quadrant and plotted Risk IDs. |
| `area_line_combo` | Dual-variable Area (driver/input intensity in subtle Primary tint) + Line (Accent lagged outcome response) to show directional lead-lag relationships. |
| `combo_bar_line` | Monochromatic Primary tonal-ramp columns paired with an overlaid Accent line series and direct endpoint/point callouts. |
| `line_target_band` | Single-series executive line chart with horizontal shaded `Target Band` and thin Accent ring circling the focal/latest observation. |
| `radar_multi_dim` | Multi-dimensional (>3 axes) spider/radar comparison using restrained Primary/Muted baseline polygons and ONE Accent focal polygon. |
| `bubble_matrix` | Three-variable diagnostic scatter (`X × Y × Bubble Size`) with dashed median/threshold quadrant hairlines and direct interior labels. |
| `treemap_drivers` | Pure-Python squarified Treemap separating structural `Anchor` drivers (neutral grey) from actionable `Lever` drivers (Accent/Primary). |
| `donut_small_multiples` | 2–3 thin-ring composition donuts side-by-side with centered period label (`FY 2026`) and direct radial percentage labels (zero boxed legend). |

---

## 2B. Multi-Panel & Layered Architecture Archetypes (`build_academic_deck.py`)

| Archetype ID | Grid Composition & Use Case |
|---|---|
| `multi_panel_charts` | Supports `variant: "columns_2"` (side-by-side charts + bottom Beamer takeaways), `"columns_3"` (3 open hairline columns with micro-thesis + concise Beamer bullets + chart), and `"rail_plus_panels"` (Left 4-col Methodology Beamer rail + Right 8-col chart panels). |
| `kpi_architecture_split` | Left `C1–4` stacks 3–4 monumental KPI numerals + short labels separated by hairlines; Right `C6–12` renders an open horizontal Layered System/Theory Architecture with internal hairline sub-columns (zero shaded cards). |
| `small_multiples_grid` | 2×2 equal-scale Small Multiples grid (`C1–6 × C7–12`) separated by intersecting `0.5 pt` crosshair hairlines, with optional top synthesis Beamer bullets. |

---

## 3. Strict Numeric & Alignment Guarantees
- **Leading-Zero Retention**: Every decimal between `-1` and `1` MUST retain its leading zero (`0.04`, `-0.04`, `(0.024)`, `p < 0.01`, `SPI = 0.96`). Enforced by `design_tokens.format_decimal()` and `audit_slide_text.py` (`R06-LEADING-ZERO`).
- **Beamer Bullet Alignment**: All bullets use native ECMA-376 OOXML `<a:buChar>` + exact `marL = -indent` hanging indentation so Line 1 and every wrapped continuation line lock to the exact same vertical rail.

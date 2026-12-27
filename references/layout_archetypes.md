# Academic Editorial Layout Archetypes & Deck Rhythm (`layout_archetypes.md`)

Every slide layout must derive directly from its **academic narrative purpose**. Never force different types of evidence into one recurring template.

---

## 1. Forbidden Template Anti-Patterns

- **Banned Cliché #1**: `Top Title + Subtitle + 3 Equal Rounded/Shaded Cards + Bottom Summary Banner`.
- **Banned Cliché #2**: Identical layout archetype on two consecutive content slides.
- **Banned Cliché #3**: Centered title + centered body + centered 3-icon strip.
- **Banned Cliché #4**: Filling all 12 columns wall-to-wall with dense bullet text.

---

## 2. The 12 Open Academic Editorial Archetypes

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

## 3. Deck Rhythm Choreography (Anti-Monotony Blueprint)

A compelling 9–15 slide academic talk alternates **visual weight**, **horizontal focal gravity (left vs. right)**, and **information density**.

### Recommended 10-Slide Academic Seminar Arc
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

### Hard Rhythm Rules Checked by `audit_pptx_design.py`
1. **Zero Consecutive Duplicates**: `slide[i].layout != slide[i-1].layout` for all slides.
2. **Diversity Floor**: A deck with `>= 6` slides must use at least `4` distinct archetypes; a deck with `>= 9` slides must use at least `6` distinct archetypes.
3. **Gravity Alternation**: Never place three text-only heavy layouts back-to-back without an empirical visual, table, equation, KPI anchor, or section breather.

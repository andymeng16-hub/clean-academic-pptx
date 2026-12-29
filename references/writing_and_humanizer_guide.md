# Academic Humanizer, Clean Punctuation & Beamer/Booktabs Typography Guide (`writing_and_humanizer_guide.md`)

> **Unified Bilingual EN/ZH Copy & Data Typography Reference (`v5.1.0`)** ｜ Consolidates the 6-layer Academic Humanizer (EN + ZH, `paper_seminar` / `grant_proposal`), ST-06 clean punctuation, binary text form, native OOXML LaTeX Beamer hanging bullets, Booktabs tables, and ABS 4* `Note.` formatting.


---

## Part 1 — 6-Layer Academic Humanizer (EN+ZH), Anti-Metaphor & Binary Text Form

Enforces **Rule 06**: zero AI-sounding prose, mandatory self-correction via the **6-Layer Academic Humanizer** (adapted from `AIScientists-Dev/academic-humanizer`, MIT), and strict restriction of all slide copy to **Every-Word-Capitalized Phrases** or **LaTeX Beamer Bulleted Long Sentences**.

---

### 1. The Strict Binary Text-Form Rule

Slide copy MUST NOT contain conversational narrative paragraphs, informal marketing copy, or unbulleted sentences. Every content text block belongs strictly to **Form A** or **Form B**:

#### Form A — Nominal Phrase (`phrase`)
- **Where used**: Slide titles, cover subtitles, section headers, column headers, ledger row labels, timeline milestone titles, diagram node labels, table headers, and compact phrase-only lists.
- **Hard Capitalization Rule**: **Every alphabetic English word MUST begin with an uppercase letter** (`Every-Word Capitalization` — including short prepositions, articles, and conjunctions such as `Of`, `In`, `On`, `To`, `For`, `By`, `With`, `And`, `The`, `Under`, `Via`).
  - *Correct*: `Causal Effect Of Carbon Pricing On Firm Patenting`
  - *Correct*: `Staggered Difference-In-Differences Identification`
  - *Wrong*: `Causal effect of carbon pricing on firm patenting` (sentence case)
  - *Wrong*: `Causal Effect of Carbon Pricing on Firm Patenting` (lowercase `of`, `on`)
  - *Wrong*: `We estimate the causal effect of carbon pricing.` (full sentence — must be Form B!)
- **Hyphenated Compounds**: Capitalize each alphabetic segment (`Pre-Treatment Parallel Trends`, `Cross-Sectional Heterogeneity`).
- **Narrow Scientific Exceptions**: Standard statistical/math variables and Latin abbreviations (`p`, `t`, `n`, `k`, `et al.`, `vs.`, `ms`, `km`, `pp`, `bps`, `p-Value`, `t-Stat`, `mRNA`, `arXiv`) remain case-accurate when used as notation.
- **Chinese / Bilingual Phrases**: Crisp nominal phrases (2–12 characters, zero trailing `。`, zero conversational fillers like `关于...的深入探讨`); any embedded English words MUST still obey Every-Word Capitalization (`基于 Staggered DiD Of Policy Shocks 的识别框架`).
- **No Terminal Period**: Never place `.` or `。` at the end of a phrase.
- **Plain, Neutral Academic Slide Titles (`R06-METAPHOR`)**: Write clear, matter-of-fact section-signpost titles (`Introduction: Municipal Carbon Pricing And Clean Patenting`, `Empirical Model: Cohort-Specific Difference-In-Differences`, `Main Results: Dynamic Effects On Clean Patenting`, `Conclusion: Findings And Limitations`; Chinese `引言：...`, `研究框架：...`, `基准回归：...`, `结论：...`). **Strictly avoid consulting, VC, and engineering metaphors** (`pillar`, `engine`, `lever`, `anchor`, `bridge`, `drag`, `bottleneck`, `roadmap`, `playbook`, `flywheel`, `赛道`, `基座/底座`, `引擎`, `跃迁`, `杠杆` except literal `财务杠杆`, `锚点`, `画像`, `领跑`, `落地`, `双双突破`).

#### Form B — Long Academic Sentence (`beamer_bullet`)
- **Where used**: All explanatory statements, empirical findings, methodological arguments, literature critiques, hypotheses, and takeaways containing a finite verb / complete clause.
- **Mandatory LaTeX Beamer Format**:
  - **Never render a long sentence as a plain paragraph.** Every long sentence MUST sit inside a structured Beamer bullet list with hanging indentation (`marL = 0.24 in`, `indent = -0.24 in`).
  - **Level 1 (`▸`)**: Optional bold Every-Word-Capitalized Lead-In Phrase + colon, followed by ONE concise, evidence-bound sentence (`10–28` English words, or `15–48` Chinese characters) ending in `.` (or `。`).
    - *Example*: `▸ Identification Strategy: Staggered adoption across 142 municipalities permits cohort-specific event-study estimation without forbidden comparisons (Callaway & Sant'Anna, 2021).`
  - **Level 2 (`–`)**: Optional indented sub-bullet (`marL = 0.46 in`, `indent = -0.20 in`) giving the quantitative evidence, robustness check, or boundary condition.
    - *Example*: `– Pre-trend coefficients stay within ±0.02 standard deviations over four pre-treatment quarters (p = 0.64).`
- **No Mixing**: Never mix unpunctuated phrases and full punctuated sentences at the same bullet level.
- **Strict `ST-06` Clean Punctuation (Aligned with `abs4-management-audit`)**:
  - **Zero Arrows (`R06-ARROW`)**: Never write `->`, `<-`, `<->`, `→`, `←`, `↔`, or `⇒` in slide prose (write *"Critical activities A1, A2, A4, and A6"* instead of *"A1 -> A2 -> A4 -> A6"*).
  - **Zero Prose/Decorative Slashes (`R06-SLASH`)**: Never write `/` or `／` in kickers (`01  Title`, not `01 / Title`), timings (`ES 0.0, EF 4.0, Float 0.00`), or word pairs (`proceed or halt`, not `Go/No-Go`). Permitted strictly for math derivatives (`dY/dX`), unit rates (`元/吨`), URLs, and numeric dates (`2025/04`).
  - **Zero Dash Crutches (`R06-DASH`)**: Never use em-dashes (`—`), double-hyphens (`--`), en-dashes (`–`), or spaced hyphens (` - `) in prose; recast with commas, periods, or Level-2 sub-bullets.
  - **Zero Prose Semicolons (`R06-SEMICOLON`)**: Split independent clauses into crisp sentences ending with periods (`;` permitted solely inside APA parenthetical multi-work citations).
  - **Zero Mid-Sentence Explanatory Colons (`R06-PROSE-COLON`)**: Use plain clauses inside bullet bodies (formal labels such as Beamer `lead_in`, `Hypothesis 1:`, `Note:`, ratios, and URLs remain permitted).

---

### 2. Mandatory 4-Step Self-Correction Workflow (Academic Humanizer)

Before building any `.pptx`, execute this loop on every slide in `deck.json`:
1. **Scan**: Run `python3 scripts/audit_slide_text.py <deck.json>` to flag every AI tell, over-claim, unbacked claim, clause-stacked sentence, capitalization miss, and bare paragraph.
2. **Audit**: Inspect each flagged span against Layers 1–4 (and Layer 6 for grant talks).
3. **Rewrite**: Strip tells, tie every claim to its number/figure/table/citation, enforce strict Phrase or Beamer format, and verify **100% preservation of numbers, equations, construct labels, and cite keys**.
4. **Re-Verify**: Re-run `audit_slide_text.py` until **0 errors** remain; report a compact change log of patterns fixed.

---

### 3. Six-Layer Academic Humanizer Rules (Adapted for Slides)

#### Layer 1 — General AI-Tell Catalog (Strip Completely)
- **Inflated / Promotional Lexicon**: *delve, underscore, intricate, tapestry, testament, landscape (abstract), pivotal, showcase, foster, leverage (filler), realm, seamless, groundbreaking, transformative (paper mode), vibrant, rich, cutting-edge, holistic, synergy, paradigm shift, game-changer, unlock, empower*.
- **Superficial `-ing` Participial Tails**: `", highlighting..."`, `", underscoring..."`, `", demonstrating..."`, `", paving the way for..."`, `", revealing the intricate..."` — cut or replace with a concrete evidence clause.
- **Copula Avoidance**: `"serves as"` / `"acts as"` / `"stands as"` → `"is"`.
- **Negative Parallelisms**: `"not just X, but Y"`, `"not merely X, but also Y"`, `"not only X, but Y"` → state the direct factual mechanism.
- **Rule-of-Three Padding**: Listing three near-synonymous adjectives/nouns (`"robust, scalable, and efficient"`) without metrics → replace with exact measured properties.
- **Elegant Variation**: Rotating synonyms for one defined construct across slides → keep **one canonical construct label** throughout.
- **Filler Openers & Em-Dashes**: Cut `"it is worth noting that"`, `"in order to"`, `"in essence"`, and remove **all em-dashes (`—`)**.
- **Chinese Academic AI-Slop Blacklist**: 赋能, 抓手, 闭环, 全面助力, 深刻揭示, 具有重要意义, 具有深远影响, 近年来，随着...的快速发展, 综上所述, 不仅如此，更..., 前所未有的, 里程碑式, 显著提升 *(without number/p-value)*, 极大促进, 广泛关注, 填补了...的空白 *(replace with specific prior limitation)*.

#### Layer 2 — Academic AI Tells (Remove or Tighten)
| Code | Pattern | Watch Words | Slide Fix |
|---|---|---|---|
| `L2.1` | Over-Claiming Verbs | *prove, guarantee, universally, confirm, establish* (empirical); *significantly* without test/p-value | Use calibrated verbs (*shows, indicates, estimates, increases by X pp, p < 0.01*). |
| `L2.2` | Significance Hype | *paves the way, crucial/pivotal step, revolutionize, opens new avenues, sheds light on, paramount importance, bridges the gap* | Name the exact failure mode, bias, or empirical mechanism resolved. |
| `L2.3` | Empty Intensifiers | *extensive, comprehensive, thorough, wide range of, numerous, various, plethora* | State exact counts (*three datasets*, *142 cities*, *six robustness checks*). |
| `L2.4` | Novelty Padding | *novel* repeated, *to the best of our knowledge*, *for the first time* | Contrast directly with closest named baseline or estimator. |
| `L2.5` | Formulaic Openers | *In recent years...*, *With the rapid development of...*, *Despite recent advances...* | Open immediately with the structural problem or identification puzzle. |
| `L2.6` | Stacked Connectives | Consecutive bullets starting with *Moreover, Furthermore, Additionally, In particular* | Let Beamer lead-in phrases carry structure; delete filler connectives. |
| `L2.7` | Cliché Contributions | *"We propose a novel method and conduct extensive experiments."* | State quantified result per contribution (`+4.2 pp`, `0.91 AUROC vs. 0.86`). |
| `L2.8` | Citation Dumping | `[3, 7, 9, 12, 15]` without differentiation | Name 1–2 closest studies and state the exact divergence. |
| `L2.9` | Vague Hedging | *somewhat, relatively, fairly, to some extent, quite, largely* | Quantify or delete. |
| `L2.10` | Boilerplate Emphasis | *Notably, Importantly, It should be emphasized that, Crucially* | Delete; let the metric or contrast speak. |
| `L2.11` | Clause-Stacked Sentences | `> 28–30` English words or `>= 3` chained subordinate clauses (`which ... while ... with ...`) | Split into Level 1 Beamer claim + Level 2 supporting sub-bullet. |

#### Layer 3 — Scholarly Preservation (DO NOT Over-Correct)
- **Preserve calibrated evidence-tied hedging**: Keep *suggests, is consistent with, indicates, appears to* when uncertainty is genuine. Never inflate *suggests* into *proves*.
- **Preserve legitimate academic voice**: First-person plural (*we*), technical passive voice (*"Samples were normalized to total protein."*), exact construct names, mathematical symbols, equations, sample sizes, coefficients, p-values, and citations stay **100% intact**.

#### Layer 4 — Claim-Evidence Discipline
Every empirical Beamer bullet must pass two checks:
1. **Evidence Pointer**: Tied to a number, attributed range (`2–6%`), statistical test (`p < 0.01`), Table/Figure reference, or specific citation.
2. **Verb Calibration**: Verb strength never exceeds identification strength (associational evidence ≠ causal claim; three benchmarks ≠ universal superiority). Lead comparisons against the **strongest** baseline.

#### Layer 5 — Venue & Voice Calibration
- **CS / ML (NeurIPS, ICML, ICLR)**: Terse, metric-forward, method-vs-strongest-baseline bullets.
- **Management / Economics (AMJ, SMJ, AER, QJE)**: Identification-forward, exact estimator + clustering level + mechanism vs. rival explanation.
- **Natural Sciences / Medicine (Nature, Science, NEJM)**: Clear biological/clinical question, exact effect size + confidence interval + sample `N`.

#### Layer 6 — Grant / Funding Pitch Mode (`--mode grant_proposal`)
When presenting NSF, NIH R01/K, or NSFC funding defenses:
- **Keep calibrated vision & ambition** (*long-term goal, foundational framework*) instead of flattening vision to paper register.
- **Front-load the score in Slides 1–3**: Hook (concrete cost of gap) → Central Hypothesis (falsifiable, not hedged) → Parallel, non-dominoed Aims (`Aim 1–3`, outcome-framed rather than method-as-aim) → Payoff.
- **Enforce Claim ↔ Feasibility**: Pair every ambitious claim with real preliminary data, prior publication, classical theoretical anchor, or named partner — NEVER fabricate preliminary results or collaborators.


---

## Part 2 — LaTeX Beamer Bullets, Booktabs Tables, Equations & Statistical Notes

Technical formatting manual ensuring every analytical element on a slide looks like a publication-grade academic print spread rather than a corporate PowerPoint template.

---

### 1. LaTeX Beamer Bullet Hierarchy in PowerPoint

Modeled directly on classic LaTeX Beamer (`default` / `metropolis` / `madrid` structural clarity without colored header boxes):

#### Visual Specification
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

### 2. Booktabs Three-Line Academic Tables (三线表)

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

#### Alignment & Number Formatting
- **Column 0 (Variable / Model Stub)**: Left-aligned, Every-Word-Capitalized labels (with indented sub-rows for standard errors in parentheses `(0.014)` in Muted Slate).
- **Numeric Columns**: Right-aligned (or centered for column headers `(1)`, `(2)`, `(3)`), fixed decimal precision (`0.042***`), **strict leading-zero retention (`0.04`, `-0.04`, `(0.024)`, `p < 0.01`, NEVER `.04` or `-.04`)**, explicit significance legend in footer (`* p < 0.10, ** p < 0.05, *** p < 0.01`).
- **Focal Column / Row Highlight**: Highlight **at most one** focal row or column using **Bold Primary** or **Accent** text (or faint `table_tint` background on that single row) — never rainbow heatmaps!

---

### 3. Formal Equations & Specifications

- Render short equations natively in crisp Display Italic (`18–20 pt`, Primary ink) OR render complex LaTeX equations (`\sum`, `\mathbb{E}`, `\beta_{it}`, fractions) via `chart_factory.py` (`matplotlib.mathtext`, 300 DPI, paper-matched background, matched Primary ink).
- Frame the equation zone strictly with **two thin horizontal hairlines** (`0.75 pt` Primary above and below, generous `0.18 in` vertical padding) — **never** put a colored box or shadow behind an equation!
- Pair with right-hand or lower Beamer bullets defining every index (`i`, `t`, `g`) and identifying assumption.

---

### 4. Empirical Charts & Figures (`chart_factory.py`)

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

### 5. ABS 4* / UTD24 Figure, Caption & `Note.` Standards (Aligned With `abs4-management-audit`)

Every empirical table, figure, and bullet interpretation follows top-tier management & economics journal standards (*AMJ*, *SMJ*, *ASQ*, *MS*, *JFE*, *AER*):

#### 5.1 Self-Contained Title Formulas (Zero Generic Labels)
Never write vague titles like *"Event Study Plot"*, *"Main Regression Results"*, *"Robustness Checks"*, or *"Moderation Effect"*. Always name the **exact design/estimator, independent variable, dependent variable, and reference period/statistic**:
- *Event Study*: `Dynamic Effects Of Municipal Carbon Pricing On Corporate Clean Patenting (Normalized To t = -1)`
- *Moderation*: `Marginal Effect Of Carbon Pricing On Clean Patenting Across Observed Firm Liquidity`
- *Robustness*: `Sensitivity Of Clean Patenting Estimates Across Alternative Estimators And Identification Bounds`

#### 5.2 Mandatory 5-Item Self-Contained `Note.` Block (Zero Prose Semicolons)
Every table/figure `Note.` (rendered in `source` or `table.note`) must let a reader interpret the exhibit without body text, using **short declarative sentences ending in periods** (NEVER prose semicolons `;` — preserve semicolons strictly inside APA parenthetical multi-work citations like `(Author A, 2020; Author B, 2021)`):
1. **Sample & Unit**: exact `N` (observations and unique firms/clusters) plus time span.
2. **Variable Units**: exact DV/IV operationalization (counts, log points, SDs, ratios).
3. **Estimator & FE**: e.g., doubly robust Callaway and Sant'Anna (2021) with firm and industry-by-year FE.
4. **Uncertainty & Clustering**: 95% confidence intervals or SEs in parentheses with exact clustering level and cluster count.
5. **Visual / Statistical Keys**: omitted reference period (`t = -1`), joint pre-trend Wald `p`, and significance legend (`* p < 0.10, ** p < 0.05, *** p < 0.01`, always retaining leading zeros!).

#### 5.3 Flagship ABS 4* Econometric Plots (`chart_factory.py`)
- **`event_study`**: Includes `pretrend_p` (Joint Pre-Trend Wald `p`) and `ref_period` (`t = -1` reference marker) directly on the plot, with 95% simultaneous CIs.
- **`marginal_effects_jn`**: Johnson–Neyman marginal effects plot ($\partial Y / \partial X$ across observed $Z$) with 95% CI ribbon, `0.00` dashed line, overlaid density histogram of $Z$, and `Z*` cutoff annotation.
- **`inverted_u`**: Haans et al. (2016) curvilinear plot across observed $[X_{\min}, X_{\max}]$ with 95% CI ribbon, turning point $X^*$, Fieller 95% CI bracket, density histogram, and Lind–Mehlum U-test `p`.
- **`forest_robustness`**: Horizontal coefficient ("rope-ladder") plot comparing baseline $\hat{\beta}$ and 95% CIs across 6–12 robustness specifications against `0.00` and baseline vertical reference lines.

#### 5.4 Economic Oomph & Anti-Verbosity Discipline (`VB-01`–`VB-08`)
- Translate every focal coefficient into **economic magnitude** (%, SD, patents, dollars) rather than bare `p < 0.01` worship (`VB-07`).
- When comparing subgroups, never claim *"significant in Group A (p = 0.04) and insignificant in Group B (p = 0.11)"* proves a difference without reporting the formal cross-group interaction/equality test (Gelman & Stern, 2006).
- Eliminate zombie nominalization chains (`VB-01`), table-reading narration (`VB-02`), throat-clearing (`VB-03`), and pleonasms (`VB-04`).

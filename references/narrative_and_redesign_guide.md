# Phase 0 Reviewer Narrative Thinking & Existing-PPTX Redesign Guide (`narrative_and_redesign_guide.md`)

> **Unified Strategy & Redesign Reference (`v5.1.0`)** ｜ Consolidates Phase 0 skeptic-reviewer narrative logic (4 pre-slide thinking questions, anti-parroting `R06-ECHO-CHAMBER`, concrete nodes `R06-GENERIC-NODE`) and existing-PPTX redesign (2D alignment audit + storyline `ADD/DELETE/MERGE/SPLIT/REORDER`).


---

## Part 1 — Phase 0: Skeptic-Reviewer Narrative Logic & Visual Thinking Protocol

> **Why Word-Level "Humanizing" Alone Is Not Enough (为什么只删 AI 禁用词，PPT 依然像 AI？)**
>
> Stripping rounded cards, shadows, and buzzwords (`pivotal`, `delve`, `赋能`, `闭环`) removes **surface AI slop**, not **AI thinking**. Even with a clean 12×8 grid and zero syntax warnings, a deck still feels robotic when the LLM merely fills template slots with flat lists, vague textbook background, generic flowchart boxes (`Data Collection -> Model Training -> Output`), and repetitive title/bullet/footer echoes.
>
> **Core Principle**: Python enforces visual hygiene and alignment; **YOU (the LLM) must think like a human researcher and a skeptical reviewer BEFORE writing a single line of `deck.json`.**

---

### 1. Cross-Slide Skeptic-Reviewer Question Chain (全稿“评委追问主线”，而非教科书目录)

Never structure a deck as a passive table of contents (`Background -> Method -> Results -> Conclusion`). Build every deck as a **tight chain of questions a critical reviewer asks in real time**:

#### Track A — Grant Defense / Major R&D Proposal (`grant_proposal`)
| Beat | The Skeptical Reviewer's Real Question | What Must Be Visually Proven (Not Just Claimed) |
|---|---|---|
| **1. Strategic Pull & Scientific Root Cause** | *"Why does this problem matter NOW, and what exact physical/empirical bottleneck blocks the field?"* | Pair **macro policy/industry pull** (exact target/metric) with the **microscopic/mechanistic root bottleneck** — never generic "in recent years" padding. |
| **2. State of the Art & Dual Bottlenecks** | *"What have top labs already solved, and WHERE exactly do current methods hit a wall?"* | Split explicitly into **Existing Progress (Left)** vs. **Unresolved Dual Bottlenecks (Right)** (e.g., Computation Bottleneck vs. Material/Data Bottleneck) so the reviewer deduces the gap themselves. |
| **3. Coupled Task Decomposition** | *"Are Tasks 1–5 isolated sub-projects stapled together, or an interlocking research system?"* | NEVER draw 5 disconnected equal boxes. Show **upstream parallel foundations -> shared interface/characterization hub -> downstream integration -> right-hand experimental verification -> dashed reverse feedback loop** (`research_roadmap_flow`). |
| **4. Core Mechanism & Non-Trivial Switching Logic** | *"Inside each core method, what is the genuine technical innovation and how do you handle failure/uncertainty?"* | Pair **Core Algorithm / Mechanism (Left)** with **System Coupling / Verification Loop (Right)**, highlighting the exact **threshold/decision mechanism** (e.g., uncertainty/perplexity switch, black-box interpretability break) and concrete error/speed benchmarks (`mechanism_architecture_flow`). |
| **5. Quantitative / Experimental Proof** | *"Does preliminary data or physical characterization back up these claims?"* | Show real figures/spectra/curves/tables (keep clean original plots untouched, redraw messy data at 300 DPI, or `figure_style: "line_art"` for glossy schematics) paired with disciplined quantitative takeaways. |
| **6. Team Fit & Platform Feasibility** | *"Why is THIS specific team + hardware platform uniquely able to execute Tasks 1–5?"* | Map each PI directly to a specific bottleneck/task, and pair with concrete shared experimental/compute facilities (`team_platform_grid`) — zero generic biography dumps. |

#### Track B — Empirical Academic Seminar / Job-Market Talk (`paper_seminar`)
1. **Puzzle & Tension**: Concrete real-world or theoretical contradiction + exact research question (NOT a 3-slide literature summary).
2. **Identification Bottleneck**: Explicitly state *why* naive OLS / TWFE fails (confounder, selection, negative weights) before writing your estimator.
3. **Data & Institutional Context**: Exact sample, unit, period, and institutional variation that makes identification credible.
4. **Main Empirical Result**: Lead with the single cleanest dynamic figure or baseline table; state economic magnitude + statistical precision.
5. **Mechanisms & Heterogeneity**: Separate competing explanations (Channel A vs. Channel B) with falsifiable tests.
6. **Robustness & Honest Scope Limits**: Show sensitivity bounds and state clearly what the study *cannot* claim on the closing slide (`conclusion_synthesis`).

#### Track C — Project Review & Strategy Briefing
1. **Core Diagnosis**: Quantify the gap or constraint first (table / waterfall / Harvey-ball matrix).
2. **Option Trade-offs**: Compare alternatives transparently on explicit criteria (never hide downsides).
3. **Execution Architecture & Critical Path**: Map dependencies, binding constraints (`cpm_network` / `gantt_roadmap`), and Go/No-Go gates (`stage_gate`).
4. **Governance & Risk Mitigation**: Single accountable owner per stream (`raci_matrix`) and quantified risk exposure (`risk_matrix`).

---

### 2. Single-Slide 4-Question Thinking Protocol (单页写 JSON 前必答四问)

Before authoring any slide in `deck.json`, explicitly think through these **4 questions** (and record the concise summary in the slide's optional `narrative_brief` object):

#### Question 1 — What Is the Slide's Non-Repetitive 3-Part Arc? (标题、导语、主图、结论绝不复读)
Every high-density synthesis slide must assign **distinct logical jobs** to its 4 zones — NEVER repeat the same sentence in three different phrasings:
- **`R1` Title**: Neutral topic signpost (`研究框架：...` / `Main Results: ...`) — orients the listener in 2 seconds.
- **`R2` Lead Bullets (1–2 max)**: States the **core tension, mechanism, or quantitative anchor** that tells the viewer *what to look for* inside the visual below.
- **`R3..R7` Visual Body**: Delivers the **structural/empirical proof** (coupled workflow, dual-zone mechanism, regression curve, table, or line-art schematic).
- **`R8` Bottom Takeaway (hairline-anchored)**: States the **higher-level implication or transition** ("So what? How does this unlock the next slide?") — NEVER a copy-paste paraphrase of `R1` or `R2`!

#### Question 2 — What Is the TRUE Logical Topology of the Evidence? (先画关系拓扑，再选版式)
Do NOT choose a layout by rotating arbitrarily through 25 enum names. Match the **true information structure**:
- *Parallel competing mechanisms / before-vs-after?* → `two_column_contrast` or dual-zone `mechanism_architecture_flow`
- *Two upstream inputs converging via a shared interface into downstream synthesis + verification feedback?* → `research_roadmap_flow` inside `research_report_synthesis`
- *Ordered temporal stages or causal milestones?* → `timeline_process` or `gantt_roadmap`
- *2×2 conceptual heterogeneity or typology?* → `matrix_framework`
- *3–4 distinct dimensions or hypotheses?* → `horizontal_ledger` (never 3 equal cards!)
- *Quantitative magnitude decomposition / comparison?* → `waterfall_bridge`, `event_study`, `forest_robustness`, `harvey_ball_matrix` inside `empirical_figure_dominant` or `booktabs_table_spread`

#### Question 3 — Which Visual De-AI Route Fits Each Figure? (图表三路去 AI 化判断)
1. **Real high-res experimental/empirical figure** (micrograph, spectrum, clean R/Stata plot) → Keep original untouched via `figure_path` (`>= 110 DPI`).
2. **Quantitative data or AI-cluttered conceptual diagram** → Redraw deterministically at `300 DPI` via `chart_spec` (empirical/think-cell chart, orthogonal `causal_loop_diagram`, or `research_roadmap_flow` / `mechanism_architecture_flow`).
3. **Glossy, multi-gradient, neon AI illustration / physical schematic** → Redraw into palette-locked flat editorial line art via `"figure_style": "line_art"` (`scripts/redraw_illustration_lineart.py`).

#### Question 4 — What Is the SINGLE Visual Focal Point & 5-Tier Box Assignment? (强迫建立视线动线)
If every box is shaded or bolded, the viewer's eye has nowhere to land. Before emitting a flowchart or dense slide, explicitly assign:
- **ONE (at most two) Tier 2 Solid Accent nodes (`<= 5%` area)**: The single converging hub, binding bottleneck, decision switch, or core deliverable the eye must hit FIRST.
- **Tier 1 Solid Primary headers (`<= 15%` area)**: Top-level module anchors ONLY.
- **Tier 3 Soft Tinted dashed zones (`table_tint`)**: Shared grouping boundary or secondary synthesis callout.
- **Tier 4 Pure White Hairline nodes**: Solid primary border = core step; dashed muted border = auxiliary monitor or reverse feedback loop.
- **What to DELETE**: Cut every decorative adjective, empty node label, and redundant sentence. If a concrete metric, error bound, sample size, or citation is not in the user's source material, **write `[AUTHOR INPUT NEEDED: ...]` — NEVER invent fake numbers or substitute vague AI filler.**

---

### 3. Five Deep "AI-Thinking" Failure Modes (去掉禁用词后仍像 AI 的 5 大深层病因)

| # | AI-Thinking Failure Mode (深层 AI 味表现) | Concrete Human-Expert Fix (专家级改法) |
|---|---|---|
| **1** | **Flat Enumeration Instead of Coupled Logic**: Lists 4–5 tasks or modules as disconnected equal columns (`Task 1 | Task 2 | Task 3 | Task 4`). | Show **how they depend on each other**: shared data/characterization interface, convergence arrow, verification handoff, and reverse parameter feedback (`research_roadmap_flow`). |
| **2** | **Title–Lead–Conclusion Echo Chamber**: Repeats the same generic claim in `title`, `lead_bullets`, and `bottom_takeaway` with slight synonym swaps. | Separate roles strictly: `title` = neutral signpost; `lead_bullets` = concrete tension/mechanism; `visual` = structured evidence; `bottom_takeaway` = elevated implication / bridge to next slide (`R06-ECHO-CHAMBER` catches blatant echoes). |
| **3** | **Empty Textbook Flowchart Nodes**: Draws boxes saying `"Data Collection" -> "Model Training" -> "Result Analysis"` (`"数据收集" -> "模型训练" -> "输出结果"`). | Every box must name a **domain-specific variable, method, physical mechanism, or concrete metric** (e.g., `"In-Situ Spectra & Temp Series"`, `"Perplexity Uncertainty Gate"`, `"RMSE < 0.04 eV"`). `R06-GENERIC-NODE` automatically blocks lazy filler nodes. |
| **4** | **One-Sided Advocacy Without Naming the Bottleneck**: Praises the proposed method without showing *exactly* where prior methods fail. | Dedicate visible space to the **binding constraint / failure mode** (e.g., `Computation Bottleneck vs. Material Bottleneck`, `TWFE Negative Weights`, `High-Uncertainty Switch`) so the proposed solution feels logically inevitable. |
| **5** | **Uniform Visual Weight & Information Dumping**: Gives every sentence and box equal size/emphasis or packs 2 unrelated arguments onto one slide. | Enforce ONE focal accent highlight per slide (`<= 5%`), cut or split overloaded slides (`SPLIT`), and move spoken nuance into `speaker_notes`. |

---

### 4. Recommended Pre-Build Reasoning Block (`narrative_brief` in `deck.json`)

Every slide in `deck.json` accepts an optional **`narrative_brief`** object (validated by `validate_deck_spec.py`, silently ignored during PPTX rendering so it never clutters the canvas). Always fill it during drafting to lock your narrative logic BEFORE picking text and boxes:

```json
{
  "layout": "research_report_synthesis",
  "narrative_brief": {
    "reviewer_question": "How do the five sub-tasks interlock instead of running as isolated silos?",
    "core_bottleneck": "Bridging theoretical screening models with experimental synthesis consistency",
    "visual_topology": "dual_upstream_convergence_hub_to_downstream_and_feedback_ladder",
    "single_focal_point": "Shared characterization interface hub and prototype verification gate"
  },
  "title": "研究框架：多尺度计算、筛选与原位验证课题分解",
  "lead_bullets": ["..."],
  "chart_spec": {"type": "research_roadmap_flow", "...": "..."},
  "bottom_takeaway": "..."
}
```


---

## Part 2 — Existing `.pptx` Redesign: 2D Alignment & Storyline Add/Delete Audit

When handed an **existing `.pptx` presentation** to redesign (`Mode B`), NEVER blindly copy-paste the original slide sequence onto prettier slides. Redesign requires **two mandatory tracks** executed in strict order.

---

### Mandatory First Step: Deterministic Ingestion & Diagnosis

Always begin by running:
```bash
python3 scripts/ingest_pptx_for_redesign.py <input.pptx> --out-dir ./redesign_audit --mode paper_seminar
```
*(Pass `--mode grant_proposal` for funding pitches.)*

This extracts all text, tables, speaker notes, and genuine embedded figures (`extracted_media/`), runs the full OOXML/2D-grid auditor (`audit_pptx_design.py`), and writes **`storyline_and_alignment_report.md`**.

---

### Track 1 — Structural Alignment & Anti-Slop Re-Typesetting (对齐与视觉重构)

Fix every structural defect reported in `extracted_deck.json`:
0. **Strip ALL Headers, Non-Source Footers, Title Underlines & Shadows FIRST**: Immediately remove every top header banner, top kicker text, top header logo, running footer, horizontal line beneath any title (`R02-TITLE-UNDERLINE`), and all shape/connector/theme shadows (`R01-SHADOW`, `R01-THEME-SHADOW`). Preserve **ONLY** bottom-left `source` / `Note.` and bottom-right slide page number (`01`, `02`, ...).
1. **True 2D X+Y Grid Realignment**: Snap every title, chart, table, and bullet rail to exact integer `(C1..C12, R1..R8)` cells (`R03-GRID-X-OFF`, `R03-GRID-Y-OFF`).
2. **Strip AI Slop & Wireframe Cages**: Remove all rounded rectangles, side-accent stripes, shadows, gradients, decorative icons, >6 divider hairlines (`R02-LINE-CLUTTER`), and 3+ stacked KPI stat dumps (`R02-AI-KPI-STACK`).
3. **Original Figure & Diagram Fidelity + 3-Way Visual De-AI-ification Decision Tree (`Rule B-FIG`)**:
   - **Route A — Clean High-Resolution Empirical Figures (`figure_path`)**: Reuse clean publication-ready empirical figures from `extracted_media/` untouched (`>= 110 DPI`).
   - **Route B — Quantitative Charts & Structured Workflows (`chart_spec` Redraw)**: When an AI-generated or cluttered slide contains messy tables, rainbow plots, or AI-styled concept flowcharts, redraw deterministically at `300 DPI` in `chart_factory.py` using either empirical/think-cell charts, orthogonal `causal_loop_diagram`, or the brokerage/research-report flowcharts (`research_roadmap_flow` and `mechanism_architecture_flow` following the **5-Tier Semantic Box Grammar**). Preserve **100% of author topology, arrow directionality, polarity signs, and exact numbers**.
   - **Route C — Glossy AI Illustrations & Technical Schematics (`figure_style: "line_art"`)**: When a slide contains a glossy, multi-gradient, or neon AI illustration (e.g., reactor schematic, biological diagram, architectural sketch) that clashes with flat editorial typography, set `"figure_style": "line_art"` (or run `scripts/redraw_illustration_lineart.py`) to strip glossy backgrounds and specular highlights into crisp flat Primary-ink editorial line art on pure `#FFFFFF` paper with an optional single flat `table_tint` wash.
4. **3-Part Argument-First Narrative Logic (High-Density Research-Report & Grant Slides)**:
   - For technical roadmaps, task decompositions, and mechanism architectures, use `research_report_synthesis`:
     1. **`R1` Neutral Title** (`26–29 pt`, zero subtitle, zero title underline)
     2. **`R2` Argument-First Synthesis Lead Bullets** (`1–2` crisp Beamer bullets stating the takeaway BEFORE the viewer parses the diagram)
     3. **`R3..R7` Full-Width Orthogonal Flowchart / Line-Art Exhibit** (`12.00 × 3.88 in`)
     4. **`R8` Hairline-Anchored Conclusion Takeaway** (`1.25 pt` top hairline + bold primary sentence — strictly ZERO heavy solid dark bottom banner!)
   - For grant investigator rosters & laboratory facilities, use `team_platform_grid` (3–4 open member columns with crisp top hairlines + bottom facility strip — ZERO rounded portrait cards or dark pill badges).
5. **Neutral Academic Titles & Clean Punctuation**: Convert vague, metaphorical, or hype titles into plain academic signposts (`Introduction: ...`, `Identification Strategy: ...`, `Main Results: ...`, `Conclusion: ...`; 中文 `引言：...`, `基准回归：...`, `结论：...`), enforce `0.04` leading zeros, and strip `->`, `/`, `—`, `;`, and AI clichés.

---

### Track 2 — Storyline Narrative Arc Audit: ADD / DELETE / MERGE / SPLIT / REORDER (故事叙述线审视与内容增删)

Before writing the redesigned `deck.json`, evaluate the entire deck's **argument chain** against the canonical narrative spine:

- **Paper / Conference Seminar Spine (`paper_seminar`)**:
  `Cover` → `Introduction (Question & Gap)` → `Data & Sample` → `Empirical Model / Identification` → `Main Results` → `Robustness / Sensitivity` → `Mechanisms / Heterogeneity` → `Conclusion & Limitations`
- **Grant / Funding Defense Spine (`grant_proposal`)**:
  `Cover` → `Motivation & Gap` → `Central Hypothesis & Aims` → `Methodology & Preliminary Feasibility` → `Workplan / Schedule / Governance` → `Expected Outcomes & Risk Mitigation`

#### Decision Matrix for Content Operations

| Action | Trigger Conditions | Required Handling |
|---|---|---|
| **`DELETE`** | Standalone Agenda/Outline on a short deck (`<= 10` slides); standalone clip-art "Thank You / Q&A" slide; generic textbook background repeating well-known basics; decorative summary banners repeating prior slides. | Cut cleanly; fold contact / replication links into `conclusion_synthesis` so core findings stay on screen during Q&A. |
| **`MERGE`** | Two slides with `>= 45%` lexical overlap; two sparse text-only slides (`< 20` EN words / `< 35` ZH chars, zero visuals) making fragments of one point. | Combine into ONE high-clarity asymmetric slide (`thesis_asymmetric_split`, `two_column_contrast`, or `horizontal_ledger`). |
| **`SPLIT`** | Slide exceeds `> 125` EN words / `> 220` ZH chars, `>= 7` bullets, triggers `R03-TEXT-OVERFLOW`, or packs 2 unrelated claims / table + chart + essay onto one canvas. | Split into 2 focused slides with distinct layout archetypes (never consecutive identical layouts). |
| **`REORDER`** | Logical arc inversion (e.g., Main Results before Identification/Data, Robustness before Main Results, Mechanism before baseline effect). | Re-sequence slides to restore a clean causal/argumentative progression. |
| **`ADD`** | Missing essential narrative beat (e.g., jumps from Introduction to Results with zero Identification/Sample slide, or omits Limitations on Conclusion, or `>= 8` dense slides with zero `section_monolith` breather). | Propose the exact missing slide & archetype. **HARD ANTI-HALLUCINATION RULE**: NEVER invent sample sizes, coefficients, p-values, or citations; mark any missing author data explicitly as `[AUTHOR INPUT NEEDED: ...]`. |

---

### Mandatory Pre-Build Redesign Proposal Gate

1. Present the **Slide-by-Slide Redesign & Storyline Action Table** (`Old # | Role | Alignment Fixes | Storyline Action (KEEP / COMPRESS / MERGE / SPLIT / DELETE / ADD / REORDER) | Target Archetype`) to the user.
2. Confirm any `ADD` / `DELETE` decisions (and collect `[AUTHOR INPUT NEEDED]` facts if adding missing slides), unless the user explicitly authorized autonomous trimming upfront.
3. Author `deck.json` and run `run_strict_pipeline.py --pilot 3 --auto-fix` first for 3-slide style verification, then run the full deck build until **`[DELIVERY APPROVED]`**.

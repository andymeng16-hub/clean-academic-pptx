# Phase 0: Narrative Logic & Visual Thinking Guide (`narrative_logic_and_visual_thinking.md`)

> **Why Word-Level "Humanizing" Alone Is Not Enough (为什么只删 AI 禁用词，PPT 依然像 AI？)**
>
> Stripping rounded cards, shadows, and buzzwords (`pivotal`, `delve`, `赋能`, `闭环`) removes **surface AI slop**, not **AI thinking**. Even with a clean 12×8 grid and zero syntax warnings, a deck still feels robotic when the LLM merely fills template slots with flat lists, vague textbook background, generic flowchart boxes (`Data Collection -> Model Training -> Output`), and repetitive title/bullet/footer echoes.
>
> **Core Principle**: Python enforces visual hygiene and alignment; **YOU (the LLM) must think like a human researcher and a skeptical reviewer BEFORE writing a single line of `deck.json`.**

---

## 1. Cross-Slide Skeptic-Reviewer Question Chain (全稿“评委追问主线”，而非教科书目录)

Never structure a deck as a passive table of contents (`Background -> Method -> Results -> Conclusion`). Build every deck as a **tight chain of questions a critical reviewer asks in real time**:

### Track A — Grant Defense / Major R&D Proposal (`grant_proposal`)
| Beat | The Skeptical Reviewer's Real Question | What Must Be Visually Proven (Not Just Claimed) |
|---|---|---|
| **1. Strategic Pull & Scientific Root Cause** | *"Why does this problem matter NOW, and what exact physical/empirical bottleneck blocks the field?"* | Pair **macro policy/industry pull** (exact target/metric) with the **microscopic/mechanistic root bottleneck** — never generic "in recent years" padding. |
| **2. State of the Art & Dual Bottlenecks** | *"What have top labs already solved, and WHERE exactly do current methods hit a wall?"* | Split explicitly into **Existing Progress (Left)** vs. **Unresolved Dual Bottlenecks (Right)** (e.g., Computation Bottleneck vs. Material/Data Bottleneck) so the reviewer deduces the gap themselves. |
| **3. Coupled Task Decomposition** | *"Are Tasks 1–5 isolated sub-projects stapled together, or an interlocking research system?"* | NEVER draw 5 disconnected equal boxes. Show **upstream parallel foundations -> shared interface/characterization hub -> downstream integration -> right-hand experimental verification -> dashed reverse feedback loop** (`research_roadmap_flow`). |
| **4. Core Mechanism & Non-Trivial Switching Logic** | *"Inside each core method, what is the genuine technical innovation and how do you handle failure/uncertainty?"* | Pair **Core Algorithm / Mechanism (Left)** with **System Coupling / Verification Loop (Right)**, highlighting the exact **threshold/decision mechanism** (e.g., uncertainty/perplexity switch, black-box interpretability break) and concrete error/speed benchmarks (`mechanism_architecture_flow`). |
| **5. Quantitative / Experimental Proof** | *"Does preliminary data or physical characterization back up these claims?"* | Show real figures/spectra/curves/tables (keep clean original plots untouched, redraw messy data at 300 DPI, or `figure_style: "line_art"` for glossy schematics) paired with disciplined quantitative takeaways. |
| **6. Team Fit & Platform Feasibility** | *"Why is THIS specific team + hardware platform uniquely able to execute Tasks 1–5?"* | Map each PI directly to a specific bottleneck/task, and pair with concrete shared experimental/compute facilities (`team_platform_grid`) — zero generic biography dumps. |

### Track B — Empirical Academic Seminar / Job-Market Talk (`paper_seminar`)
1. **Puzzle & Tension**: Concrete real-world or theoretical contradiction + exact research question (NOT a 3-slide literature summary).
2. **Identification Bottleneck**: Explicitly state *why* naive OLS / TWFE fails (confounder, selection, negative weights) before writing your estimator.
3. **Data & Institutional Context**: Exact sample, unit, period, and institutional variation that makes identification credible.
4. **Main Empirical Result**: Lead with the single cleanest dynamic figure or baseline table; state economic magnitude + statistical precision.
5. **Mechanisms & Heterogeneity**: Separate competing explanations (Channel A vs. Channel B) with falsifiable tests.
6. **Robustness & Honest Scope Limits**: Show sensitivity bounds and state clearly what the study *cannot* claim on the closing slide (`conclusion_synthesis`).

### Track C — Project Review & Strategy Briefing
1. **Core Diagnosis**: Quantify the gap or constraint first (table / waterfall / Harvey-ball matrix).
2. **Option Trade-offs**: Compare alternatives transparently on explicit criteria (never hide downsides).
3. **Execution Architecture & Critical Path**: Map dependencies, binding constraints (`cpm_network` / `gantt_roadmap`), and Go/No-Go gates (`stage_gate`).
4. **Governance & Risk Mitigation**: Single accountable owner per stream (`raci_matrix`) and quantified risk exposure (`risk_matrix`).

---

## 2. Single-Slide 4-Question Thinking Protocol (单页写 JSON 前必答四问)

Before authoring any slide in `deck.json`, explicitly think through these **4 questions** (and record the concise summary in the slide's optional `narrative_brief` object):

### Question 1 — What Is the Slide's Non-Repetitive 3-Part Arc? (标题、导语、主图、结论绝不复读)
Every high-density synthesis slide must assign **distinct logical jobs** to its 4 zones — NEVER repeat the same sentence in three different phrasings:
- **`R1` Title**: Neutral topic signpost (`研究框架：...` / `Main Results: ...`) — orients the listener in 2 seconds.
- **`R2` Lead Bullets (1–2 max)**: States the **core tension, mechanism, or quantitative anchor** that tells the viewer *what to look for* inside the visual below.
- **`R3..R7` Visual Body**: Delivers the **structural/empirical proof** (coupled workflow, dual-zone mechanism, regression curve, table, or line-art schematic).
- **`R8` Bottom Takeaway (hairline-anchored)**: States the **higher-level implication or transition** ("So what? How does this unlock the next slide?") — NEVER a copy-paste paraphrase of `R1` or `R2`!

### Question 2 — What Is the TRUE Logical Topology of the Evidence? (先画关系拓扑，再选版式)
Do NOT choose a layout by rotating arbitrarily through 25 enum names. Match the **true information structure**:
- *Parallel competing mechanisms / before-vs-after?* → `two_column_contrast` or dual-zone `mechanism_architecture_flow`
- *Two upstream inputs converging via a shared interface into downstream synthesis + verification feedback?* → `research_roadmap_flow` inside `research_report_synthesis`
- *Ordered temporal stages or causal milestones?* → `timeline_process` or `gantt_roadmap`
- *2×2 conceptual heterogeneity or typology?* → `matrix_framework`
- *3–4 distinct dimensions or hypotheses?* → `horizontal_ledger` (never 3 equal cards!)
- *Quantitative magnitude decomposition / comparison?* → `waterfall_bridge`, `event_study`, `forest_robustness`, `harvey_ball_matrix` inside `empirical_figure_dominant` or `booktabs_table_spread`

### Question 3 — Which Visual De-AI Route Fits Each Figure? (图表三路去 AI 化判断)
1. **Real high-res experimental/empirical figure** (micrograph, spectrum, clean R/Stata plot) → Keep original untouched via `figure_path` (`>= 110 DPI`).
2. **Quantitative data or AI-cluttered conceptual diagram** → Redraw deterministically at `300 DPI` via `chart_spec` (empirical/think-cell chart, orthogonal `causal_loop_diagram`, or `research_roadmap_flow` / `mechanism_architecture_flow`).
3. **Glossy, multi-gradient, neon AI illustration / physical schematic** → Redraw into palette-locked flat editorial line art via `"figure_style": "line_art"` (`scripts/redraw_illustration_lineart.py`).

### Question 4 — What Is the SINGLE Visual Focal Point & 5-Tier Box Assignment? (强迫建立视线动线)
If every box is shaded or bolded, the viewer's eye has nowhere to land. Before emitting a flowchart or dense slide, explicitly assign:
- **ONE (at most two) Tier 2 Solid Accent nodes (`<= 5%` area)**: The single converging hub, binding bottleneck, decision switch, or core deliverable the eye must hit FIRST.
- **Tier 1 Solid Primary headers (`<= 15%` area)**: Top-level module anchors ONLY.
- **Tier 3 Soft Tinted dashed zones (`table_tint`)**: Shared grouping boundary or secondary synthesis callout.
- **Tier 4 Pure White Hairline nodes**: Solid primary border = core step; dashed muted border = auxiliary monitor or reverse feedback loop.
- **What to DELETE**: Cut every decorative adjective, empty node label, and redundant sentence. If a concrete metric, error bound, sample size, or citation is not in the user's source material, **write `[AUTHOR INPUT NEEDED: ...]` — NEVER invent fake numbers or substitute vague AI filler.**

---

## 3. Five Deep "AI-Thinking" Failure Modes (去掉禁用词后仍像 AI 的 5 大深层病因)

| # | AI-Thinking Failure Mode (深层 AI 味表现) | Concrete Human-Expert Fix (专家级改法) |
|---|---|---|
| **1** | **Flat Enumeration Instead of Coupled Logic**: Lists 4–5 tasks or modules as disconnected equal columns (`Task 1 | Task 2 | Task 3 | Task 4`). | Show **how they depend on each other**: shared data/characterization interface, convergence arrow, verification handoff, and reverse parameter feedback (`research_roadmap_flow`). |
| **2** | **Title–Lead–Conclusion Echo Chamber**: Repeats the same generic claim in `title`, `lead_bullets`, and `bottom_takeaway` with slight synonym swaps. | Separate roles strictly: `title` = neutral signpost; `lead_bullets` = concrete tension/mechanism; `visual` = structured evidence; `bottom_takeaway` = elevated implication / bridge to next slide (`R06-ECHO-CHAMBER` catches blatant echoes). |
| **3** | **Empty Textbook Flowchart Nodes**: Draws boxes saying `"Data Collection" -> "Model Training" -> "Result Analysis"` (`"数据收集" -> "模型训练" -> "输出结果"`). | Every box must name a **domain-specific variable, method, physical mechanism, or concrete metric** (e.g., `"In-Situ Spectra & Temp Series"`, `"Perplexity Uncertainty Gate"`, `"RMSE < 0.04 eV"`). `R06-GENERIC-NODE` automatically blocks lazy filler nodes. |
| **4** | **One-Sided Advocacy Without Naming the Bottleneck**: Praises the proposed method without showing *exactly* where prior methods fail. | Dedicate visible space to the **binding constraint / failure mode** (e.g., `Computation Bottleneck vs. Material Bottleneck`, `TWFE Negative Weights`, `High-Uncertainty Switch`) so the proposed solution feels logically inevitable. |
| **5** | **Uniform Visual Weight & Information Dumping**: Gives every sentence and box equal size/emphasis or packs 2 unrelated arguments onto one slide. | Enforce ONE focal accent highlight per slide (`<= 5%`), cut or split overloaded slides (`SPLIT`), and move spoken nuance into `speaker_notes`. |

---

## 4. Recommended Pre-Build Reasoning Block (`narrative_brief` in `deck.json`)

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

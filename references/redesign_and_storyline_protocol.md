# Existing PPTX Redesign Protocol: 2D Alignment & Storyline Add/Delete Audit (`redesign_and_storyline_protocol.md`)

When handed an **existing `.pptx` presentation** to redesign (`Mode B`), NEVER blindly copy-paste the original slide sequence onto prettier slides. Redesign requires **two mandatory tracks** executed in strict order.

---

## Mandatory First Step: Deterministic Ingestion & Diagnosis

Always begin by running:
```bash
python3 scripts/ingest_pptx_for_redesign.py <input.pptx> --out-dir ./redesign_audit --mode paper_seminar
```
*(Pass `--mode grant_proposal` for funding pitches.)*

This extracts all text, tables, speaker notes, and genuine embedded figures (`extracted_media/`), runs the full OOXML/2D-grid auditor (`audit_pptx_design.py`), and writes **`storyline_and_alignment_report.md`**.

---

## Track 1 — Structural Alignment & Anti-Slop Re-Typesetting (对齐与视觉重构)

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

## Track 2 — Storyline Narrative Arc Audit: ADD / DELETE / MERGE / SPLIT / REORDER (故事叙述线审视与内容增删)

Before writing the redesigned `deck.json`, evaluate the entire deck's **argument chain** against the canonical narrative spine:

- **Paper / Conference Seminar Spine (`paper_seminar`)**:
  `Cover` → `Introduction (Question & Gap)` → `Data & Sample` → `Empirical Model / Identification` → `Main Results` → `Robustness / Sensitivity` → `Mechanisms / Heterogeneity` → `Conclusion & Limitations`
- **Grant / Funding Defense Spine (`grant_proposal`)**:
  `Cover` → `Motivation & Gap` → `Central Hypothesis & Aims` → `Methodology & Preliminary Feasibility` → `Workplan / Schedule / Governance` → `Expected Outcomes & Risk Mitigation`

### Decision Matrix for Content Operations

| Action | Trigger Conditions | Required Handling |
|---|---|---|
| **`DELETE`** | Standalone Agenda/Outline on a short deck (`<= 10` slides); standalone clip-art "Thank You / Q&A" slide; generic textbook background repeating well-known basics; decorative summary banners repeating prior slides. | Cut cleanly; fold contact / replication links into `conclusion_synthesis` so core findings stay on screen during Q&A. |
| **`MERGE`** | Two slides with `>= 45%` lexical overlap; two sparse text-only slides (`< 20` EN words / `< 35` ZH chars, zero visuals) making fragments of one point. | Combine into ONE high-clarity asymmetric slide (`thesis_asymmetric_split`, `two_column_contrast`, or `horizontal_ledger`). |
| **`SPLIT`** | Slide exceeds `> 125` EN words / `> 220` ZH chars, `>= 7` bullets, triggers `R03-TEXT-OVERFLOW`, or packs 2 unrelated claims / table + chart + essay onto one canvas. | Split into 2 focused slides with distinct layout archetypes (never consecutive identical layouts). |
| **`REORDER`** | Logical arc inversion (e.g., Main Results before Identification/Data, Robustness before Main Results, Mechanism before baseline effect). | Re-sequence slides to restore a clean causal/argumentative progression. |
| **`ADD`** | Missing essential narrative beat (e.g., jumps from Introduction to Results with zero Identification/Sample slide, or omits Limitations on Conclusion, or `>= 8` dense slides with zero `section_monolith` breather). | Propose the exact missing slide & archetype. **HARD ANTI-HALLUCINATION RULE**: NEVER invent sample sizes, coefficients, p-values, or citations; mark any missing author data explicitly as `[AUTHOR INPUT NEEDED: ...]`. |

---

## Mandatory Pre-Build Redesign Proposal Gate

1. Present the **Slide-by-Slide Redesign & Storyline Action Table** (`Old # | Role | Alignment Fixes | Storyline Action (KEEP / COMPRESS / MERGE / SPLIT / DELETE / ADD / REORDER) | Target Archetype`) to the user.
2. Confirm any `ADD` / `DELETE` decisions (and collect `[AUTHOR INPUT NEEDED]` facts if adding missing slides), unless the user explicitly authorized autonomous trimming upfront.
3. Author `deck.json` and run `run_strict_pipeline.py --pilot 3 --auto-fix` first for 3-slide style verification, then run the full deck build until **`[DELIVERY APPROVED]`**.

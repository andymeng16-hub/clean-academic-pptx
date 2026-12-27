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
3. **Original Figure & Diagram Fidelity (`Rule B-FIG` — NEVER Distort Author Diagrams)**:
   - First priority: reuse high-resolution clean empirical figures from `extracted_media/` untouched (`figure_path`).
   - Second priority (Faithful Technical Redraw ONLY when original figures have overlap, blur, rainbow drift, or banned rounded/shadowed cards): preserve **100% of original visual grammar** — node topology, **arrow straightness vs curvature** (never bend straight arrows into arcs!), **uniform arrow color semantics**, `+`/`−` polarity signs, **solid high-contrast loop badges (`R1`/`B1`/`B2`)**, delay bars (`||`), author side callouts (`side_metrics` / `side_blocks`), and every exact variable/number. Upgrade ONLY Swiss grid alignment, locked palette, comfortable projection font size (`>= 11.5–12.5 pt` in diagrams; `15–17 pt` slide body), and flat 0-radius card-free/shadow-free hygiene.
4. **Neutral Academic Titles & Clean Punctuation**: Convert vague, metaphorical, or hype titles into plain academic signposts (`Introduction: ...`, `Identification Strategy: ...`, `Main Results: ...`, `Conclusion: ...`; 中文 `引言：...`, `基准回归：...`, `结论：...`), enforce `0.04` leading zeros, and strip `->`, `/`, `—`, `;`, and AI clichés.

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

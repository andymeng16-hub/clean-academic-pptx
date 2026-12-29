# Tri-Track HTML + Inline SVG Art-Direction & Critique Protocol (`html_svg_art_direction.md`)

> **`v5.0.0` Core Architecture**: Unifies magazine/consulting graphic design craft (**HTML + CSS Grid/Flex + Inline SVG**) with **100% Native Editable `.pptx` export** and **WorkBuddy / low-token reliability** — without ever compromising single-palette unity or academic rigor.

---

## 1. The Tri-Track Execution Router (Choose Based on Model Strength & Environment)

| Track | Best For | What the Model Authors | Build & Quarantine Command |
|---|---|---|---|
| **Track A — Art-Directed HTML + Custom SVG** | Strong vision-capable agents (Antigravity, Claude Code, Codex, Cursor) creating flagship covers, bespoke illustrations, Sankey flows, or magazine layouts | Direct 16:9 (`1280×720`) `<section class="slide">` HTML + CSS + inline `<svg>` locked strictly to ONE `:root` palette from `design_tokens.py` | `python3 scripts/html_to_pptx.py deck.html -o out.pptx --palette editorial_monograph --strict --audit-text --preview-dir ./previews` |
| **Track B — WorkBuddy / Fast-Model Safe HTML+SVG** *(Recommended Default When Chrome Available)* | **WorkBuddy**, fast/low-token models, or automated empirical decks that need modern HTML+SVG polish with ZERO raw CSS/SVG coordinate risk | ONLY safe whitelisted `deck.json` — `deck_to_html.py` + `svg_factory.py` deterministically generate single-palette Editorial HTML + Parametric SVG (Bézier Sankey, Architectural Plate, Corridor Pin Map, Smooth Waves, Hanging Bars, Circular Node-Links) | `python3 scripts/run_strict_pipeline.py deck.json -o out.pptx --renderer html --html-out deck.html --auto-fix --preview-dir ./previews` |
| **Track C — Pure-Python Zero-Browser Fallback** | Sandboxes/CI without Chromium/Playwright, or pure econometric/think-cell/PM Matplotlib decks | Safe whitelisted `deck.json` (`--renderer python` or automatic fallback under `--renderer auto`) | `python3 scripts/run_strict_pipeline.py deck.json -o out.pptx --renderer auto --auto-fix --preview-dir ./previews` |

---

## 2. Hard Mechanical Guardrails for Track A & Track B (`html_to_pptx.py --strict`)

1. **Single-Palette Unified Color Lock (`R04-HTML-COLOR-DRIFT`)**:
   - Every deck MUST declare ONE palette (`<body data-palette="editorial_monograph">` or `--palette <preset>`).
   - `html_to_pptx.py` scans **every computed CSS color** (`background`, `color`, `border`) AND **every inline `<svg>` `fill`/`stroke` hex** across all slides and rejects foreign hues or mixed canvas colors (never mix warm cream paper with pure white or navy slides inside one presentation).
2. **Real Browser DOM Overflow Gate (`R03-DOM-OVERFLOW`)**:
   - Measures real Chromium `scrollHeight <= 722` / `scrollWidth <= 1282` and internal clipped containers — zero heuristic character-width guessing.
3. **CSS Anti-AI-Slop Gate (`R01/R02`)**:
   - Blocks `box-shadow`, CSS `linear-gradient` / `radial-gradient`, and rounded rectangular container cards (`border-radius > 2.5px` on non-circles).
4. **100% Native Editable `.pptx` Compilation**:
   - Text leaves (`h1..h6`, `p`, `li`, `div`) -> native multi-run PowerPoint textboxes (with exact `0.75 pt/px` conversion and native OOXML `<a:buChar>` hanging bullets).
   - `<table>` -> native editable Booktabs PowerPoint tables preserving `winner_cells` tints and razor-continuous rules.
   - Flat CSS containers & partial hairline borders -> native sharp 90° PowerPoint shapes & straight connectors (`ppt/theme/theme*.xml` shadows stripped).
   - Complex `<svg>` illustrations / charts -> embedded as crisp **3× Retina (~288–300 DPI) transparent PNGs** with OOXML `alt_text` (`descr`) so vector art never fractures into hundreds of uneditable micro-fragments.
5. **Academic Voice Gate (`--audit-text`)**:
   - Runs `audit_slide_text.py` (6-Layer Humanizer, leading-zero `0.04`, ST-06 clean punctuation, anti-metaphor) on extracted DOM text.

---

## 3. Mandatory Art-Director Critique & Polish Loop (Track A)

Before delivering any Track A HTML+SVG deck, inspect BOTH `chrome_contact_sheet.png` (3× Chromium master) AND `pptx_roundtrip/contact_sheet.png` (compiled native `.pptx`):
- **Palette Cohesion (Strict Rule 04)**: Confirm all slides share ONE paper ground, ONE primary ink (plus its neutral tonal ladder), and ONE focal accent — **ZERO rainbow multi-hue palettes** (yellow/pink/teal/blue are strictly forbidden even in 4-cohort comparison views; differentiate peer series via Primary tonal steps + `solid / dashed / bold focal Accent / dotted` line styles).
- **Zero Collisions Inside SVGs**: Verify inline legends, curved callout arrows, pin labels, and axis ticks never overlap headers or data peaks.
- **Typographic Tension & Zero Widows**: Check `title / body >= 1.8×`, `font-variant-numeric: tabular-nums`, and trim 1–2 characters whenever a tile or KPI note strands a 1-character widow on its final line.
- **Round-Trip Editability**: Verify flex-centered banners with `<strong>` lead-ins, tables, and bullets all appear cleanly in the `.pptx` proof without clipped or missing runs.

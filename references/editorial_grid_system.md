# Swiss Editorial Grid System (`editorial_grid_system.md`)

Every element on every slide is positioned mathematically on a **12-column × 8-row modular grid** locked to an **8 pt vertical baseline**. Freehand coordinates and arbitrary centering are prohibited.

---

## 1. Canvas & Master Geometry (16:9 Widescreen)

| Parameter | Inches | Points (`pt`) | Notes |
|---|---|---|---|
| **Slide Width (`W`)** | `13.3333 in` | `960.0 pt` | Standard 16:9 PowerPoint canvas (`12192000 EMU`) |
| **Slide Height (`H`)** | `7.5000 in` | `540.0 pt` | Standard 16:9 PowerPoint canvas (`6858000 EMU`) |
| **Outer Margin Left / Right** | `0.6667 in` | `48.0 pt` | Generous editorial breathing margin (5% each side) |
| **Folio Rail Top (`y_folio`)** | `0.3333 in` | `24.0 pt` | Top kicker (left) & slide folio (right) |
| **Header Hairline (`y_rule`)** | `0.6111 in` | `44.0 pt` | `0.5 pt` horizontal structural rule across Cols 1–12 |
| **Content Area Top (`y_top`)** | `0.8333 in` | `60.0 pt` | Start of Row 1 |
| **Content Area Bottom (`y_bot`)** | `6.8333 in` | `492.0 pt` | End of Row 8 |
| **Footer Rail (`y_foot`)** | `7.0278 in` | `506.0 pt` | Source note / short running title (`8.5 pt`) |
| **Baseline Unit (`b`)** | `0.1111 in` | `8.0 pt` | All vertical offsets and spacing snap to multiples of `8 pt` |

---

## 2. 12-Column Horizontal Raster

- **Printable Grid Width**: `13.3333 - 2 × 0.6667 = 12.0000 in` (`864 pt`)
- **Columns (`N_c`)**: `12` (1-indexed: `col = 1..12`)
- **Column Gutter (`g_c`)**: `0.2000 in` (`14.4 pt`) × `11 gutters = 2.2000 in`
- **Single Column Width (`w_c`)**: `(12.0000 - 2.2000) / 12 = 0.81667 in` (`58.8 pt`)

### Span Width Formula
For a block starting at 1-indexed column `c` spanning `s` columns:
- `left(c) = 0.6667 + (c - 1) × (0.81667 + 0.2000)`
- `width(s) = s × 0.81667 + (s - 1) × 0.2000`

### Editorial Column Ratios (Preferred Asymmetric Splits)

| Split Name | Left / Primary Zone | Gutter / Whitespace | Right / Secondary Zone | Best Narrative Use |
|---|---|---|---|---|
| **Golden Asymmetric `5 : 7`** | Cols `1–5` (`4.88 in`) | `0.20 in` (or +1 empty col) | Cols `6–12` (`6.92 in`) | Thesis claim left + Beamer evidence right |
| **Editorial Rail `4 : 8`** | Cols `1–4` (`3.87 in`) | `0.20 in` | Cols `5–12` (`7.93 in`) | Research question / KPI anchor + detailed bullets or table |
| **Visual Dominant `8 : 4`** | Cols `1–8` (`7.93 in`) | `0.20 in` | Cols `9–12` (`3.87 in`) | High-DPI empirical plot/DAG left + Beamer takeaways right |
| **Reversed Visual `4 : 8`** | Cols `1–4` (`3.87 in`) | `0.20 in` | Cols `5–12` (`7.93 in`) | Alternate visual gravity from preceding slide |
| **Index Margin `3 : 9`** | Cols `1–3` (`2.85 in`) | `0.20 in` | Cols `4–12` (`8.95 in`) | Oversized section numeral or vertical metadata rail + wide canvas |
| **Wide Feature `9 : 3`** | Cols `1–9` (`8.95 in`) | `0.20 in` | Cols `10–12` (`2.85 in`) | Wide regression table / event-study + narrow footnote column |
| **Ledger `1 : 3 : 8`** | Col `1` (Index) | `0.20 in` | Cols `2–4` (Phrase) + Cols `5–12` (Beamer) | Replaces 3-column card rows with open horizontal ledger |
| **Deliberate Void `7 + 5 Void`** | Cols `1–7` (`6.92 in`) | — | Cols `8–12` (Open negative space) | Cover title, closing synthesis, high-gravity thesis statement |

> **Anti-Symmetry Warning**: Avoid `4 : 4 : 4` (three equal columns) unless explicitly rendering a 3-column booktabs comparison table with hairline separators. Never place three identical card rectangles in `1–4`, `5–8`, `9–12`.

---

## 3. 8-Row Vertical Raster

- **Printable Grid Height**: `6.8333 - 0.8333 = 6.0000 in` (`432 pt`)
- **Rows (`N_r`)**: `8` (1-indexed: `row = 1..8`)
- **Row Gutter (`g_r`)**: `0.1500 in` (`10.8 pt`) × `7 gutters = 1.0500 in`
- **Single Row Height (`h_r`)**: `(6.0000 - 1.0500) / 8 = 0.61875 in` (`44.55 pt`)

### Row Span Formula
- `top(r) = 0.8333 + (r - 1) × (0.61875 + 0.1500)`
- `height(rs) = rs × 0.61875 + (rs - 1) × 0.1500`

### Typical Vertical Banding
- **Rows `1–2`**: Slide Display Title / Section Thesis (or left-rail claim starting at Row `1`)
- **Rows `3–8`**: Main analytical zone (Beamer bullets, empirical figure, booktabs table, equation + notation, or horizontal ledger)
- **Horizontal Hairline Placement**: Place hairlines at exact gutter midpoints (`top(r) - g_r / 2`) or snapped to baseline multiples (`8 pt`) below display headlines.

---

## 4. Negative Space & Alignment Budgets

Measured automatically by `grid_engine.py` and `audit_pptx_design.py`:

| Metric | Content Slide Target | Cover / Section Divider Target | Hard Fail Threshold |
|---|---|---|---|
| **Negative Space Ratio** (`1 - union_bbox_area / slide_area`) | `32% – 55%` | `48% – 72%` | `< 28%` (content) or `< 40%` (cover/divider) |
| **2D X+Y Grid-Snap Tolerance** (`left` on `C1..C12` **AND** `top` on `R1..R8`) | `<= 0.03 in` (X & Y) | `<= 0.03 in` (X & Y) | `> 0.10 in` (`R03-GRID-X-OFF` / `R03-GRID-Y-OFF`) |
| **Element Overlap Area** | `0.00 sq in` | `0.00 sq in` | Any text/visual bounding-box collision |
| **Title-to-Body Scale Ratio** | `1.65× – 2.20×` | `2.50× – 4.00×` | `< 1.45×` |

> **True 2D Modular Enforcement (`v1.5.0`)**: Every content block, diagram node, WBS package/deliverable, CPM stage (`C1–3 | C4–6 | C7–9 | C10–12` × `R3–4 | R5–6 | R7–8`), and layered architecture block (`C5–6 | C7–8 | C9–10 | C11–12` × `R3–4 | R5–6 | R7–8`) MUST snap strictly to **integer `(col, col_span, row, row_span)` cells** via `grid.cell()`. Floating sub-textboxes offset by fractional inches (`+0.34 in`) or non-integer column splits (`5 cols / 3`) are forbidden and automatically flagged by `audit_pptx_design.py`.

---

## 5. Hairline Divider Rules (Structural Only)

- **Horizontal Folio Rule**: `0.5 pt`, `hairline` neutral color, `col 1..12`, `y = 0.611 in`.
- **Major Section / Accent Short Rule**: `1.5–2.0 pt`, `accent` color, short span (`0.75–1.25 in`) — acts as a focal typographical anchor (never a full-bleed heavy bar).
- **Column Separator Hairline**: `0.5–0.75 pt`, `hairline` neutral color, positioned at the exact horizontal center of the column gutter (`col_left(c) - gutter / 2`).
- **Ledger Row Hairlines**: `0.5–0.6 pt`, `hairline` neutral color, spanning full content width (`col 1..12`) between rows; never close the left/right edges into a box.

# Curated Editorial Color Cards & Matched Backdrops (`color_cards_and_backdrops.md`)

Nature- and architecture-derived palettes (botanical greens, auburn, lotus nocturne, museum bistre, alpine violet) look lifeless on harsh default `#FFFFFF` slides. Every color card below is paired with a **tone-matched archival paper canvas**, a **dark matte cover/divider canvas**, and an optional **asymmetric photographic backdrop** while strictly obeying Rule 04 (**1 Primary + 1 Accent + Neutrals**).

---

## 1. Six Curated Editorial Color Cards (HEX / RGB / CMYK & Role Mapping)

Generate a live visual swatch sheet anytime via:
```bash
python3 scripts/backdrop_factory.py --catalog /tmp/color_cards.png
```

| Preset ID | Source Swatches (HEX) | Rule 04 Primary (Structure) | Rule 04 Accent (Focal Data) | Matched Paper Backdrop | Dark Cover Canvas / Ink / Accent | Ideal Academic Mood |
|---|---|---|---|---|---|---|
| `orchard_spring` | Auburn `#AA333C`, Light Sky `#99D2FB`, Light Orange `#FBD3AC`, Olivine `#9AA864`, Dark Moss `#3C5227` | `#3C5227` Dark Moss | `#AA333C` Auburn | `#FAF4EC` Warm Orchard Cotton | `#2D3F1C` / `#FBD3AC` / `#99D2FB` | Agricultural econ, sustainability, urban/architecture |
| `woodland_glaucous` | Glaucous `#59789F`, Powder Blue `#A9B6C4`, Vanilla `#ECE69D`, Moss `#7A9445`, Dark Green `#243C2C` | `#243C2C` Woodland Green | `#59789F` Glaucous Blue | `#F6F7F1` Soft Mist Linen | `#243C2C` / `#ECE69D` / `#A9B6C4` | Climate policy, public health, environmental management |
| `meadow_olive` | Jonquil `#EAC800`, Arylide `#EAD465`, Vanilla `#F5EAB9`, Olive `#7E8407`, Dark Moss `#254E06` | `#254E06` Deep Moss | `#8C7400` Calibrated Ochre *(AAA contrast)* | `#FAF7EA` Warm Vanilla Paper | `#254E06` / `#F5EAB9` / `#EAD465` | Energy transition, ecology, agricultural science |
| `lotus_nocturne` | Dark Green `#0A3323`, Moss `#839958`, Beige `#F7F4D5`, Rosy Brown `#D3968C`, Midnight `#105666` | `#0A3323` Lotus Dark Green | `#A45B51` Calibrated Rosy Brown | `#FBF9EE` Archival Beige Paper | `#0A3323` / `#F7F4D5` / `#D3968C` | Strategy, humanities, flagship keynote, monograph defense |
| `bistre_atelier` | Seal Brown `#6B2717`, Satin Gold `#CC9E4C`, Dun `#E0D0B6`, Cadet Gray `#8B9EA5`, Bistre `#442C1B` | `#442C1B` Archival Bistre | `#6B2717` Seal Brown | `#F7F2E9` Museum Dun Parchment | `#442C1B` / `#E0D0B6` / `#CC9E4C` | Finance history, organizational theory, law, architecture |
| `alpine_violet` | Black Olive `#42423A`, Asparagus `#769365`, Columbia Blue `#C6D6E5`, Air Blue `#749AB2`, English Violet `#5D4C68` | `#42423A` Black Olive | `#5D4C68` English Violet | `#F3F6FA` Cool Alpine Mist | `#32332C` / `#C6D6E5` / `#769365` | Computational social science, quantitative methods, biotech |

---

## 1B. Four International Fashion Tone-on-Tone Impressionist Cards (`chart_ramp` Enabled)

Derived from 7-stop Impressionist coastal/fjord oil-painting tonal scales, engineered strictly under **International Fashion Editorial Color Laws** (*The Row*, *Loro Piana*, *Céline*, *Hermès*, *Cereal Magazine*):

| Preset ID | 7-Stop Source Ladder (HEX) | Rule 04 Primary | Rule 04 Accent | Matched Warm/Mist Paper (`70%`) | Dark Cover (`Canvas / Ink / Accent`) | Built-In Tone-on-Tone `chart_ramp` |
|---|---|---|---|---|---|---|
| `riviera_celadon` | `#1A73A2 → #1793B1 → #45A1CB → #7FBADB → #90D7BC → #BFE4DB → #FCF9DE` | `#135578` Deep Cerulean | `#0E748D` Ocean Teal | `#FBF9EE` Warm Sunlit Sand *(warm-cool counterpoint)* | `#124866` / `#FCF9DE` / `#90D7BC` | 6-stop Cerulean → Seafoam ladder |
| `fjord_ultramarine` | `#15347B → #1543AC → #255DBA → #1E7BD3 → #4FA9EB → #A8D8F9 → #D0EFF5` | `#15347B` Midnight Ultramarine | `#1543AC` Klein Cobalt | `#F4F9FB` Glacier Mist | `#15347B` / `#E8F7FA` / `#4FA9EB` | 6-stop Ultramarine → Ice Sky ladder |
| `normandy_periwinkle` | `#27478C → #3F6CC4 → #5E88CC → #7DA1DE → #ABC2EC → #E4D9E5 → #EEE5D2` | `#27478C` Indigo Slate | `#3F6CC4` Cornflower Cobalt | `#F8F5EE` Warm Linen Chalk *(Parisian quiet luxury)* | `#27478C` / `#EEE5D2` / `#ABC2EC` | 6-stop Indigo → Dusty Lilac ladder |
| `lagoon_impressionist` | `#176997 → #1B75CB → #2F9DE3 → #58BCEA → #7ED5D8 → #A6D9F7 → #DAEBDF` | `#176997` Deep Lagoon | `#145FA6` Brilliant Cerulean | `#F4F9F6` Celadon Mist | `#124F73` / `#EFF7F1` / `#7ED5D8` | 6-stop Lagoon → Pale Sky ladder |

---

## 1C. Five International Fashion Editorial Color Laws (国际时尚设计配色准则)

Never spread all 5–7 swatches of a color card equally across a slide. Apply haute-couture & luxury editorial discipline:

1. **70–25–5 Quiet Luxury Proportion (`70% 呼吸底色 : 25% 结构主墨 : 5% 焦点点睛`)**:
   - Stricter and calmer than commercial `60–30–10`. Let the softened Step-7 ground (`#F8F5EE` Warm Linen, `#FBF9EE` Sunlit Sand, `#FBF9EE` Archival Beige) hold `>= 70%` of slide surface; reserve `25%` for Step-1 deep structural ink, booktabs rules, and baseline data; restrict focal chromatic highlights to `<= 5%`.
2. **Tone-on-Tone Monochromatic Layering (`同色系明度叠穿`, *Max Mara / Loro Piana*)**:
   - Multi-series quantitative visuals (think-cell stacked bars, Marimekko, donuts, multi-cohort lines) step smoothly along ONE hue's `chart_ramp` luminance ladder (`L = 22% → 42% → 62% → 80%`) rather than adding competing hues. Depth comes from **value (明度) and chroma (纯度) steps**, never rainbow palettes.
3. **Warm-Cool Temperature Counterpoint (`冷暖温度平衡`, *Hermès / Céline*)**:
   - Cool primaries (`riviera_celadon`, `normandy_periwinkle`) are grounded by **warm paper undertones** (Sunlit Sand `#FBF9EE`, Warm Linen Chalk `#F8F5EE`) and Dusty Lilac (`#E4D9E5`) so slides feel curated rather than clinically cold.
   - Conversely, warm earthy primaries (`bistre_atelier`, `crimson_consulting`) are cooled by **Cadet Gray (`#637379`)** or **crisp white (`#FFFFFF`)**.
4. **Luminance Hierarchy & WCAG Projector Floor (`低饱和高级灰 + 硬对比度下限`)**:
   - Pastel runway swatches (`#90D7BC`, `#A8D8F9`, `#ABC2EC`, `#E4D9E5`, `#FCF9DE`) are **strictly forbidden for light-background body text**. Map them strictly to dark-cover typography, subtle table tints, or chart fills; every palette in `design_tokens.py` is mathematically verified via `check_wcag_legibility()` (`primary_on_paper >= 5.5:1`, `ink_on_paper >= 10:1`, `accent_on_paper >= 4.5:1`, `dark_ink_on_dark >= 8.0:1`).
5. **Tactile Materiality Over Synthetic Effects (`材质肌理替代合成特效`)**:
   - Replace synthetic gradients/glows/glassmorphism with real editorial materiality: fine cotton-paper micro-grain (`backdrop_mode: "paper_grain"`), matte deep-pigment covers (`dark_canvas: true`), and unblurred asymmetric photography (`backdrop_photo` in `C9–12`).

---

## 2. Three Anti-Slop Backdrop Pairing Modes (配底图规范)

Never slap busy photos behind body text or use translucent glassmorphism overlays (Rule 02). Pair color cards cleanly using these three built-in modes in `deck.json`:

1. **Archival Cotton-Paper Grain (`"backdrop_mode": "paper_grain"`)** *(Recommended for all 6 color cards)*:
   - Generates a zero-gradient micro-grain paper texture (`±2.6` monochromatic RGB fiber amplitude via [scripts/backdrop_factory.py](../scripts/backdrop_factory.py)) matched exactly to the color card's `paper` tint.
   - Eliminates sterile white flatness while keeping tables, Beamer bullets, and 300-DPI Matplotlib plots 100% razor sharp.
2. **Matte Dark Editorial Cover / Section Dividers (`"dark_canvas": true`)**:
   - Available on `cover_editorial` and `section_monolith` slides.
   - Uses the card's deepest natural tone (`#0A3323` Lotus Dark Green, `#442C1B` Bistre, `#243C2C` Woodland Green) as a calm matte backdrop with high-contrast pale Beige/Dun/Vanilla Serif display type (`>= 8:1` WCAG contrast) and warm Rosy Brown / Gold focal hairline punctuation.
   - Content slides immediately return to the matched light archival paper so empirical figures and booktabs tables remain effortless to read in bright lecture halls.
3. **Asymmetric Photographic Right Panel (`"backdrop_photo": "path/to/photo.jpg"`)**:
   - Available on `cover_editorial` and `section_monolith` slides.
   - Crops a curated architectural, botanical, or research specimen photograph cleanly into **Cols 9–12 full bleed** (`prepare_asymmetric_photo_panel`), separated by a single `0.75 pt` hairline from the solid matched-paper typography canvas in **Cols 1–8**. Zero text placed over busy photography, zero blurry glass boxes.

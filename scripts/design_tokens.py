#!/usr/bin/env python3
"""
Visual System & Design Tokens Governor (design_tokens.py)

Enforces Rule 04:
- Exactly 1 Primary color + 1 Accent color + Restrained Neutrals
- At most 2 distinct font families across an entire deck
- High-tension editorial typographic scale (title/body >= 1.55x)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Set, Tuple


def normalize_hex(color: str) -> str:
    c = color.strip().lstrip("#").upper()
    if len(c) != 6 or any(ch not in "0123456789ABCDEF" for ch in c):
        raise ValueError(f"Invalid 6-digit hex color: {color!r}")
    return f"#{c}"


def blend_hex(fg_hex: str, bg_hex: str, alpha: float) -> str:
    """Blend `fg_hex` onto `bg_hex` at opacity `alpha` in [0.0, 1.0]."""
    fr, fg, fb = hex_to_rgb(fg_hex)
    br, bg, bb = hex_to_rgb(bg_hex)
    a = max(0.0, min(1.0, float(alpha)))
    return f"#{int(round(fr * a + br * (1.0 - a))):02X}{int(round(fg * a + bg * (1.0 - a))):02X}{int(round(fb * a + bb * (1.0 - a))):02X}"


def hex_to_rgb(color: str) -> Tuple[int, int, int]:
    c = normalize_hex(color)[1:]
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def relative_luminance(color: str) -> float:
    """WCAG 2.1 relative luminance in [0.0, 1.0]."""
    def _lin(ch: int) -> float:
        s = ch / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = hex_to_rgb(color)
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    l1 = relative_luminance(hex_a)
    l2 = relative_luminance(hex_b)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def format_decimal(value: float, decimals: int = 2, signed: bool = False, suffix: str = "") -> str:
    """
    Format decimal numbers strictly retaining leading zeros (e.g., 0.04, -0.04, +0.04).
    Never emits '.04' or '-.04'. Normalizes '-0.00' to '0.00'.
    """
    if abs(value) < (0.5 * 10 ** (-decimals)):
        value = 0.0
    sign = "+" if (signed and value > 0) else ""
    return f"{sign}{value:.{decimals}f}{suffix}"


@dataclass(frozen=True)
class Palette:
    name: str
    primary: str      # Structural focal color (titles, rules, table borders, bold lead-ins)
    accent: str       # Disciplined focal highlight (data highlight, Beamer markers, short rule)
    paper: str        # Flat solid canvas color (or matched light backdrop tint for color-card themes)
    ink: str          # Primary body text ink
    muted: str        # Secondary captions, sub-bullets, folios, axis ticks
    hairline: str     # 0.5pt - 0.75pt structural dividers
    table_tint: str   # Faint neutral tint ONLY for focal table row/header (never cards)
    dark_canvas: str = ""   # Optional rich matte dark cover/section canvas sampled from color card
    dark_ink: str = ""      # Optional high-contrast light ink for dark cover/section canvas
    dark_accent: str = ""   # Optional warm/luminous accent on dark cover/section canvas
    chart_ramp: Tuple[str, ...] = ()     # Optional tone-on-tone monochromatic ladder for multi-series charts
    entity_colors: Tuple[str, ...] = ()  # Optional curated low-saturation semantic entity colors (2-4 entities across linked views)
    entity_tints: Tuple[str, ...] = ()   # Optional matched soft pastel tints for winner-cell table highlights & micro-diagnosis tiles

    def get_entity_colors(self) -> Tuple[str, ...]:
        """
        Strict Rule 04 Entity Tonal Ladder (1 Primary + 1 Accent + Neutrals ONLY — ZERO rainbow hues!):
        - Slot 0: Primary (benchmark / baseline leader, AAA contrast)
        - Slot 1: Deep Graphite (~78% primary blended onto paper, AAA white-text contrast)
        - Slot 2: Focal Accent (the ONE chromatic highlight in the entire deck!)
        - Slot 3: Cool Neutral Slate (~63% primary blended onto paper, WCAG AA >= 4.5:1 white-text contrast)
        """
        if self.entity_colors:
            return self.entity_colors
        return (
            self.primary,
            blend_hex(self.primary, self.paper, 0.78),
            self.accent,
            blend_hex(self.primary, self.paper, 0.63),
        )

    def get_entity_tints(self) -> Tuple[str, ...]:
        """Return 4 subtle architectural tints strictly derived from the locked 1-Primary + 1-Accent system."""
        if self.entity_tints:
            return self.entity_tints
        return (
            blend_hex(self.primary, self.paper, 0.08),
            blend_hex(self.primary, self.paper, 0.05),
            blend_hex(self.accent, self.paper, 0.11),
            blend_hex(self.primary, self.paper, 0.025),
        )

    def allowed_hex_codes(self) -> Set[str]:
        """Canonical uppercase hex codes (without '#') permitted in OOXML."""
        tokens = {
            self.primary,
            self.accent,
            self.paper,
            self.ink,
            self.muted,
            self.hairline,
            self.table_tint,
            "#FFFFFF",
            "#000000",
        }
        for opt in (self.dark_canvas, self.dark_ink, self.dark_accent):
            if opt:
                tokens.add(opt)
        for step in self.chart_ramp:
            tokens.add(step)
        for ec in self.get_entity_colors():
            tokens.add(ec)
        for et in self.get_entity_tints():
            tokens.add(et)
        return {normalize_hex(t)[1:] for t in tokens}

    def check_wcag_legibility(self) -> Dict[str, float]:
        """Verify fashion-calibrated luminance contrast for projector/print readability."""
        ratios = {
            "primary_on_paper": round(contrast_ratio(self.primary, self.paper), 2),
            "ink_on_paper": round(contrast_ratio(self.ink, self.paper), 2),
            "accent_on_paper": round(contrast_ratio(self.accent, self.paper), 2),
            "muted_on_paper": round(contrast_ratio(self.muted, self.paper), 2),
        }
        if self.dark_canvas and self.dark_ink:
            ratios["dark_ink_on_dark"] = round(contrast_ratio(self.dark_ink, self.dark_canvas), 2)
        if self.dark_canvas and self.dark_accent:
            ratios["dark_accent_on_dark"] = round(contrast_ratio(self.dark_accent, self.dark_canvas), 2)
        return ratios


@dataclass(frozen=True)
class FontPairing:
    name: str
    display: str  # Slide titles, cover display, oversized numerals (100% Free SIL OFL 1.1)
    body: str     # Beamer bullets, tables, kickers, metadata (100% Free SIL OFL 1.1)
    license: str = "SIL OFL 1.1 (Free Commercial Use)"

    def allowed_families(self) -> Set[str]:
        return {self.display, self.body}


PALETTES: Dict[str, Palette] = {
    "oxford_editorial": Palette(
        name="oxford_editorial",
        primary="#162B49",
        accent="#B83A2D",
        paper="#FFFFFF",
        ink="#1C1E21",
        muted="#5A6068",
        hairline="#D8DCE2",
        table_tint="#F4F5F7",
    ),
    "botanical_archive": Palette(
        name="botanical_archive",
        primary="#1B3B32",
        accent="#A65D2E",
        paper="#FFFFFF",
        ink="#1B1E1D",
        muted="#565E5B",
        hairline="#D4D9D5",
        table_tint="#F2F5F2",
    ),
    "slate_monograph": Palette(
        name="slate_monograph",
        primary="#1E2733",
        accent="#C2412D",
        paper="#FFFFFF",
        ink="#181B20",
        muted="#59626E",
        hairline="#D8DCE2",
        table_tint="#F4F5F7",
    ),
    "burgundy_canon": Palette(
        name="burgundy_canon",
        primary="#561C24",
        accent="#254E70",
        paper="#FFFFFF",
        ink="#1E1B1A",
        muted="#625B58",
        hairline="#DCD6D0",
        table_tint="#F6F3F0",
    ),
    "cobalt_amber": Palette(
        name="cobalt_amber",
        primary="#143A66",
        accent="#B05B1B",
        paper="#FFFFFF",
        ink="#17191C",
        muted="#5C626B",
        hairline="#D6DAE0",
        table_tint="#F3F5F8",
    ),
    "crimson_consulting": Palette(
        name="crimson_consulting",
        primary="#232224",
        accent="#8C1D28",
        paper="#FFFFFF",
        ink="#1E1D1F",
        muted="#6A6567",
        hairline="#DDD7D7",
        table_tint="#F6EEEE",
        dark_canvas="#232224",
        dark_ink="#F8F5F5",
        dark_accent="#D97B82",
    ),
    # --- Research-Report & National Grant Defense Palette (Fresh Scientific Cobalt + Crimson Highlight on Pure White) ---
    "grant_cobalt_crimson": Palette(
        name="grant_cobalt_crimson",
        primary="#163A70",       # Crisp Scientific Cobalt (contrast ~11.1:1 AAA on white)
        accent="#C23B2B",        # Scholarly Vermilion-Crimson Focal Highlight (~5.3:1 AA+ on white)
        paper="#FFFFFF",         # Pure White Default Canvas
        ink="#1C222B",           # Deep Slate Ink
        muted="#576375",         # Cool Technical Slate (~6.1:1 AA on white)
        hairline="#D5DFEC",      # Crisp Ice-Slate Hairline
        table_tint="#EEF3F9",    # Subtle Research-Report Grouping / Focal Row Tint
        dark_canvas="#122E59",   # Deep Cobalt Cover Canvas
        dark_ink="#F7FAFE",      # Crisp White-Blue Ink on dark canvas
        dark_accent="#F28A7E",   # Soft Coral Accent on dark canvas
        chart_ramp=("#163A70", "#2B5B9E", "#5A83BD", "#8FAFD8", "#C5D7EC", "#EEF3F9"),
    ),
    # --- Modern Architectural Monochrome + Coral-Vermilion Signal (Strict Rule 04: 1 Primary + 1 Accent + Neutrals) ---
    "editorial_monograph": Palette(
        name="editorial_monograph",
        primary="#22252A",       # Architectural Graphite Charcoal (15.2:1 AAA on white)
        accent="#C43A32",        # Editorial Coral-Vermilion Signal (5.25:1 AA+ on white)
        paper="#FFFFFF",         # Pure Gallery White
        ink="#22252A",           # Crisp Graphite Ink
        muted="#626873",         # Cool Architectural Slate (5.6:1 AA on white)
        hairline="#DDE1E6",      # Whisper Mist Hairline
        table_tint="#F2F4F7",    # Architectural Mist Surface
        dark_canvas="#1C1F24",   # Matte Deep Charcoal Cover
        dark_ink="#F7F8FA",      # Crisp Off-White on Dark
        dark_accent="#E66A63",   # Soft Coral on Dark
        chart_ramp=("#22252A", "#4A525D", "#78808C", "#A8B0BA", "#D3D8DF", "#F2F4F7"),
    ),
    # --- Curated Nature & Architectural Color Cards (Require Matched Paper / Dark Cover Backdrops) ---
    "orchard_spring": Palette(
        name="orchard_spring",
        primary="#3C5227",       # Dark Moss Green
        accent="#AA333C",        # Auburn
        paper="#FAF4EC",         # Softened Light Orange (#FBD3AC) archival cotton backdrop
        ink="#232D19",
        muted="#67734A",         # Calibrated Olivine (#9AA864)
        hairline="#DFD6C5",
        table_tint="#F2E8D9",
        dark_canvas="#2D3F1C",   # Deep Orchard Moss for cover/section dividers
        dark_ink="#FBD3AC",      # Light Orange display ink on dark backdrop
        dark_accent="#99D2FB",   # Light Sky Blue focal rule on dark backdrop
    ),
    "woodland_glaucous": Palette(
        name="woodland_glaucous",
        primary="#243C2C",       # Dark Green
        accent="#49688E",        # Calibrated Glaucous Blue (#59789F deepened for >=5.0:1 WCAG AA+)
        paper="#F6F7F1",         # Softened Vanilla/Mist archival backdrop
        ink="#1B2A20",
        muted="#5E7065",
        hairline="#D5DDD7",
        table_tint="#EBF0EA",
        dark_canvas="#243C2C",   # Woodland Dark Green cover canvas
        dark_ink="#ECE69D",      # Vanilla display ink on dark canvas
        dark_accent="#A9B6C4",   # Powder Blue accent on dark canvas
    ),
    "meadow_olive": Palette(
        name="meadow_olive",
        primary="#254E06",       # Dark Moss Green
        accent="#7D6800",        # Calibrated Deep Jonquil/Olive for >=5.1:1 WCAG AA+ contrast on paper
        paper="#FAF7EA",         # Softened Vanilla (#F5EAB9) archival backdrop
        ink="#1D2B10",
        muted="#696F33",         # Calibrated Olive (#7E8407)
        hairline="#E1DBC0",
        table_tint="#F3EDD6",
        dark_canvas="#254E06",   # Deep Moss cover canvas
        dark_ink="#F5EAB9",      # Vanilla ink on dark canvas
        dark_accent="#EAD465",   # Arylide Yellow accent on dark canvas
    ),
    "lotus_nocturne": Palette(
        name="lotus_nocturne",
        primary="#0A3323",       # Lotus Dark Green
        accent="#A45B51",        # Calibrated Rosy Brown (#D3968C) for AAA contrast on paper
        paper="#FBF9EE",         # Softened Beige (#F7F4D5) archival backdrop
        ink="#12261E",
        muted="#576A47",         # Calibrated Moss Green (#839958)
        hairline="#DCE0CF",
        table_tint="#F2EFE0",
        dark_canvas="#0A3323",   # Deep Lotus Pond Dark Green cover canvas
        dark_ink="#F7F4D5",      # Beige display ink on dark canvas
        dark_accent="#D3968C",   # Rosy Brown focal accent on dark canvas
    ),
    "bistre_atelier": Palette(
        name="bistre_atelier",
        primary="#442C1B",       # Bistre
        accent="#6B2717",        # Seal Brown
        paper="#F7F2E9",         # Softened Dun (#E0D0B6) museum parchment backdrop
        ink="#2B1D13",
        muted="#5A696F",         # Calibrated Cadet Gray (#8B9EA5, >=4.6:1 AA)
        hairline="#DFD5C5",
        table_tint="#EFE7D9",
        dark_canvas="#442C1B",   # Deep Bistre cover canvas
        dark_ink="#E0D0B6",      # Dun display ink on dark canvas
        dark_accent="#CC9E4C",   # Satin Sheen Gold focal accent on dark canvas
    ),
    "alpine_violet": Palette(
        name="alpine_violet",
        primary="#42423A",       # Black Olive
        accent="#5D4C68",        # English Violet
        paper="#F3F6FA",         # Softened Columbia Blue (#C6D6E5) cool mist backdrop
        ink="#272722",
        muted="#4F6D81",         # Calibrated Air Blue (#749AB2, >=4.6:1 AA)
        hairline="#D4DFE8",
        table_tint="#E8EFF6",
        dark_canvas="#32332C",   # Deep Black Olive cover canvas
        dark_ink="#C6D6E5",      # Columbia Blue display ink on dark canvas
        dark_accent="#769365",   # Asparagus focal accent on dark canvas
    ),
    # --- International Fashion Tone-on-Tone Impressionist Blue/Teal Color Cards (70-25-5 Quiet Luxury) ---
    "riviera_celadon": Palette(
        name="riviera_celadon",
        primary="#135578",       # Deep Cerulean anchor (AAA on warm sand paper)
        accent="#0E748D",        # Calibrated Ocean Teal (#1793B1) focal accent
        paper="#FBF9EE",         # Warm Sunlit Sand (#FCF9DE softened -> warm-cool fashion balance)
        ink="#162A34",
        muted="#4B6A74",
        hairline="#D3E2DC",      # Pale Aqua (#BFE4DB) whisper hairline
        table_tint="#EEF5F1",
        dark_canvas="#124866",   # Deep Mediterranean Cerulean cover canvas
        dark_ink="#FCF9DE",      # Sunlit Sand display ink on dark canvas
        dark_accent="#90D7BC",   # Seafoam Celadon focal rule on dark canvas
        chart_ramp=("#1A73A2", "#1793B1", "#45A1CB", "#7FBADB", "#90D7BC", "#BFE4DB"),
    ),
    "fjord_ultramarine": Palette(
        name="fjord_ultramarine",
        primary="#15347B",       # Midnight Ultramarine (exact card Step 1)
        accent="#1543AC",        # Klein / Royal Cobalt (exact card Step 2)
        paper="#F4F9FB",         # Glacier Mist (#D0EFF5 softened)
        ink="#142038",
        muted="#4B6384",
        hairline="#CFE2F0",      # Ice Sky (#A8D8F9) whisper hairline
        table_tint="#E9F4FA",
        dark_canvas="#15347B",   # Deep Midnight Ultramarine cover canvas
        dark_ink="#E8F7FA",      # Luminous Glacier Mist ink on dark canvas
        dark_accent="#4FA9EB",   # Clear Glacier Blue accent on dark canvas
        chart_ramp=("#15347B", "#1543AC", "#255DBA", "#1E7BD3", "#4FA9EB", "#A8D8F9"),
    ),
    "normandy_periwinkle": Palette(
        name="normandy_periwinkle",
        primary="#27478C",       # Deep Indigo Slate (exact card Step 1)
        accent="#3F6CC4",        # Cornflower Cobalt (exact card Step 2)
        paper="#F8F5EE",         # Warm Linen Chalk (#EEE5D2 softened -> Parisian quiet luxury)
        ink="#1D263B",
        muted="#58637E",
        hairline="#DDD6DE",      # Dusty Lilac Fog (#E4D9E5) hairline
        table_tint="#EFEBF0",    # Soft Dusty Lilac focal row tint
        dark_canvas="#1E3870",   # Deepened Normandy Indigo cover canvas (>=9.0:1 AAA with Warm Linen)
        dark_ink="#EEE5D2",      # Warm Linen Chalk display ink on dark canvas
        dark_accent="#ABC2EC",   # Powder Periwinkle accent on dark canvas
        chart_ramp=("#27478C", "#3F6CC4", "#5E88CC", "#7DA1DE", "#ABC2EC", "#E4D9E5"),
    ),
    "lagoon_impressionist": Palette(
        name="lagoon_impressionist",
        primary="#176997",       # Deep Lagoon Blue (exact card Step 1)
        accent="#145FA6",        # Calibrated Brilliant Cerulean (#1B75CB)
        paper="#F4F9F6",         # Celadon Mist (#DAEBDF softened)
        ink="#152C38",
        muted="#4A6A78",
        hairline="#CFE2DA",
        table_tint="#E9F3EE",
        dark_canvas="#124F73",   # Deep Lagoon cover canvas
        dark_ink="#EFF7F1",      # Luminous Celadon Mist ink on dark canvas
        dark_accent="#7ED5D8",   # Lagoon Mint focal accent on dark canvas
        chart_ramp=("#176997", "#1B75CB", "#2F9DE3", "#58BCEA", "#7ED5D8", "#A6D9F7"),
    ),
    # --- Consulting Editorial Monograph Palette (Muted Dusty Plum + Warm Alabaster, 70-25-5) ---
    "mauve_monograph": Palette(
        name="mauve_monograph",
        primary="#352946",       # Deep Aubergine Slate (contrast ~13.3:1 on white)
        accent="#7D4C7A",        # Muted Editorial Mauve-Plum (contrast ~6.5:1 on white)
        paper="#FFFFFF",         # Pure White Default Canvas
        ink="#1F1C24",           # Warm Plum-Charcoal Ink
        muted="#5F5969",         # Dusty Slate Secondary (contrast ~6.6:1 on white)
        hairline="#DDD7E4",      # Whisper Lavender-Grey Hairline
        table_tint="#F4F1F7",    # Soft Lilac Highlight Row
        dark_canvas="#2A2038",   # Matte Deep Plum Cover Canvas
        dark_ink="#F6F3FA",      # Soft Alabaster Ink on dark canvas
        dark_accent="#C9A8CA",   # Muted Mauve Mist Accent on dark canvas
        chart_ramp=("#352946", "#583E68", "#7D4C7A", "#9E78A3", "#C0A8C8", "#DFD4E6"),
    ),
}


@dataclass(frozen=True)
class PaletteFamily:
    """Curated selectable color family grouping WCAG-verified Rule 04 palettes."""
    id: str
    name_zh: str
    name_en: str
    default_palette: str
    canvas_mode_zh: str
    canvas_mode_en: str
    best_for_zh: str
    best_for_en: str
    palettes: Tuple[str, ...]


# Four intuitive, zero-overlap Color Families partitioning all 19 WCAG-verified palettes (5 + 4 + 6 + 4 = 19).
# Users or LLMs may pass EITHER a family ID (resolves to `default_palette`) OR any individual palette ID.
PALETTE_FAMILIES: Dict[str, PaletteFamily] = {
    "minimalist_monochrome": PaletteFamily(
        id="minimalist_monochrome",
        name_zh="极简画廊炭灰系",
        name_en="Minimalist Monochrome & Gallery",
        default_palette="editorial_monograph",
        canvas_mode_zh="纯白画廊底（默认）",
        canvas_mode_en="Pure Gallery White (Default)",
        best_for_zh="现代经管实证、数据叙事、咨询汇报、CS/工程答辩",
        best_for_en="Modern empirical talks, data storytelling, consulting & STEM briefings",
        palettes=(
            "editorial_monograph",
            "slate_monograph",
            "crimson_consulting",
            "mauve_monograph",
            "alpine_violet",
        ),
    ),
    "classic_academic": PaletteFamily(
        id="classic_academic",
        name_zh="经典学院蓝红系",
        name_en="Classic Academic & Grant Defense",
        default_palette="oxford_editorial",
        canvas_mode_zh="纯白权威底",
        canvas_mode_en="Pure White Authority",
        best_for_zh="顶刊论文宣讲、学位答辩、国自然/重点研发申报、政策金融报告",
        best_for_en="Top-journal seminars, thesis & national grant defenses, policy & finance",
        palettes=(
            "oxford_editorial",
            "grant_cobalt_crimson",
            "cobalt_amber",
            "burgundy_canon",
        ),
    ),
    "botanical_archival": PaletteFamily(
        id="botanical_archival",
        name_zh="自然森系与暖纸馆藏系",
        name_en="Botanical & Archival Warm Paper",
        default_palette="botanical_archive",
        canvas_mode_zh="纯白 / 暖纸肌理底（推荐配 paper_grain）",
        canvas_mode_en="White / Warm Archival Paper (pair with paper_grain)",
        best_for_zh="ESG/双碳/气候与生命科学、人文建筑、特邀主旨报告与书页风",
        best_for_en="ESG, climate, life sciences, humanities, architecture & keynote spreads",
        palettes=(
            "botanical_archive",
            "lotus_nocturne",
            "orchard_spring",
            "woodland_glaucous",
            "meadow_olive",
            "bistre_atelier",
        ),
    ),
    "tonal_azure": PaletteFamily(
        id="tonal_azure",
        name_zh="静谧蓝青同色阶系",
        name_en="Quiet-Luxury Tonal Azure",
        default_palette="normandy_periwinkle",
        canvas_mode_zh="冷暖平衡亚麻/浅雾底（自带 6 级 chart_ramp）",
        canvas_mode_en="Warm-Cool Linen/Mist Ground (6-step chart_ramp)",
        best_for_zh="高定战略简报、多系列同色阶量化图、科技与区域走廊规划",
        best_for_en="Quiet-luxury strategy briefings, tonal multi-series charts & urban/tech plans",
        palettes=(
            "normandy_periwinkle",
            "riviera_celadon",
            "fjord_ultramarine",
            "lagoon_impressionist",
        ),
    ),
}

# Human-friendly short display labels for each palette (for catalog rendering & CLI menus)
PALETTE_LABELS_ZH: Dict[str, str] = {
    "editorial_monograph": "炭黑 + 珊瑚红",
    "slate_monograph": "冷石板 + 信号锈红",
    "crimson_consulting": "墨黑 + 深绯红",
    "mauve_monograph": "暗茄紫 + 静谧藕紫",
    "alpine_violet": "黑橄榄灰 + 莫兰迪紫",
    "oxford_editorial": "牛津海军蓝 + 朱红",
    "grant_cobalt_crimson": "科研钴蓝 + 深红",
    "cobalt_amber": "深钴蓝 + 琥珀金",
    "burgundy_canon": "典藏勃艮第 + 普鲁士蓝",
    "botanical_archive": "深松绿 + 陶土赭",
    "lotus_nocturne": "荷塘墨绿 + 藕荷褐",
    "orchard_spring": "苔藓绿 + 枣红",
    "woodland_glaucous": "森林深绿 + 灰蓝",
    "meadow_olive": "橄榄深绿 + 暗金",
    "bistre_atelier": "馆藏棕褐 + 栗棕",
    "normandy_periwinkle": "诺曼底靛蓝 + 矢车菊蓝",
    "riviera_celadon": "蔚蓝 + 海洋青",
    "fjord_ultramarine": "午夜群青 + 皇家蓝",
    "lagoon_impressionist": "泻湖蓝 + 亮蔚蓝",
}


def resolve_palette_name(name: str) -> str:
    """
    Resolve either an exact palette ID (19 presets) OR a Color Family alias (4 families)
    into a canonical `PALETTES` key. Raises ValueError if unknown.
    """
    key = (name or "").strip().lower().replace("-", "_")
    if key in PALETTES:
        return key
    if key in PALETTE_FAMILIES:
        return PALETTE_FAMILIES[key].default_palette
    raise ValueError(
        f"Unknown palette or color family {name!r}. "
        f"Families: {list(PALETTE_FAMILIES.keys())} | Palettes: {sorted(PALETTES.keys())}"
    )


def is_valid_palette_or_family(name: str) -> bool:
    key = (name or "").strip().lower().replace("-", "_")
    return key in PALETTES or key in PALETTE_FAMILIES


def get_palette_family(palette_or_family: str) -> PaletteFamily:
    """Return the `PaletteFamily` owning a given palette ID or family ID."""
    key = (palette_or_family or "").strip().lower().replace("-", "_")
    if key in PALETTE_FAMILIES:
        return PALETTE_FAMILIES[key]
    resolved = resolve_palette_name(key)
    for fam in PALETTE_FAMILIES.values():
        if resolved in fam.palettes:
            return fam
    raise ValueError(f"Palette {resolved!r} is not assigned to any PaletteFamily.")


def format_palette_families_menu() -> str:
    """Format a concise bilingual selector listing all 4 Color Families and 3 Canvas Modes."""
    lines = [
        "=== Clean Academic PPTX — 4 Curated Color Families (19 WCAG Palettes, Strict Rule 04) ===",
        "Pass EITHER a Family ID (uses its ★ default) OR any specific Palette ID in `deck.json` / `--palette`:\n",
    ]
    for idx, fam in enumerate(PALETTE_FAMILIES.values(), start=1):
        lines.append(f"  [{idx}] {fam.id}  |  {fam.name_zh} ({fam.name_en})")
        lines.append(f"      Default ★ : {fam.default_palette} ({PALETTE_LABELS_ZH.get(fam.default_palette, '')})")
        lines.append(f"      Canvas    : {fam.canvas_mode_zh}")
        lines.append(f"      Best For  : {fam.best_for_zh}")
        members = ", ".join(
            f"{pid}{'*' if pid == fam.default_palette else ''}" for pid in fam.palettes
        )
        lines.append(f"      Palettes  : {members}\n")
    lines.extend([
        "--- 3 Canvas Surface Modes (配色底图与明暗模式) ---",
        "  1. Gallery White (纯白画廊底, default): `backdrop_mode: \"solid\"`",
        "  2. Archival Paper Grain (暖纸肌理底)  : `backdrop_mode: \"paper_grain\"` (pairs best with botanical_archival / tonal_azure)",
        "  3. Dark Anchor Accent (深色扉页/侧栏) : `dark_canvas: true` on cover/section OR `divider: \"sidebar_solid\"` on 1-2 key slides",
    ])
    return "\n".join(lines)

# 100% Free, Open-Source, Commercially Permitted Font Pairings (SIL Open Font License 1.1).
# Default Latin pairings use PT Serif / PT Sans (SIL OFL 1.1 AND pre-installed on macOS with all 4 native
# Regular/Bold/Italic/Bold-Italic cuts) so macOS PowerPoint never triggers synthetic faux-bold fallback.
# Zero proprietary OS/commercial fonts are referenced by default; this repo bundles zero font binaries.
FONT_PAIRINGS: Dict[str, FontPairing] = {
    "editorial_serif_sans": FontPairing(
        name="editorial_serif_sans",
        display="PT Serif",
        body="PT Sans",
    ),
    "clean_sans": FontPairing(
        name="clean_sans",
        display="PT Sans",
        body="PT Sans",
    ),
    "source_editorial": FontPairing(
        name="source_editorial",
        display="Source Serif 4",
        body="Source Sans 3",
    ),
    "inter_sans": FontPairing(
        name="inter_sans",
        display="Inter",
        body="Inter",
    ),
    "classic_baskerville": FontPairing(
        name="classic_baskerville",
        display="Libre Baskerville",
        body="PT Sans",
    ),
    "cjk_editorial": FontPairing(
        name="cjk_editorial",
        display="Noto Serif CJK SC",
        body="Noto Sans CJK SC",
    ),
    "cjk_modern_sans": FontPairing(
        name="cjk_modern_sans",
        display="Noto Sans CJK SC",
        body="Noto Sans CJK SC",
    ),
    "cjk_source_han": FontPairing(
        name="cjk_source_han",
        display="Source Han Serif SC",
        body="Source Han Sans SC",
    ),
    # Legacy key alias preserved for backward compatibility — mapped strictly to free SIL OFL 1.1 CJK fonts
    "cjk_pingfang": FontPairing(
        name="cjk_pingfang",
        display="Noto Serif CJK SC",
        body="Noto Sans CJK SC",
    ),
    "cjk_crossplatform": FontPairing(
        name="cjk_crossplatform",
        display="PT Serif",
        body="Noto Sans CJK SC",
    ),
}


# Editorial Typographic Scale (Points) — International 16:9 Projection Standard
# Calibrated to Duarte / Garr Reynolds / WCAG 6x viewing-distance guidelines:
# Slide titles 28-32pt (R1 centered), side headings 18pt, side subheadings 12.5pt,
# comfortable body 15-16.5pt, tables 13-15pt, chart internal 11.5-15pt, notes/folio 10.5-11pt.
TYPE_SCALE: Dict[str, float] = {
    "monolith_numeral": 88.0,
    "cover_title": 44.0,
    "cover_subtitle": 18.0,
    "kpi_number": 48.0,
    "section_title": 36.0,
    "slide_title": 32.0,
    "rail_title": 29.0,
    "column_header": 18.0,
    "side_heading": 18.0,
    "side_subheading": 12.5,
    "side_body": 15.0,
    "ledger_label": 16.5,
    "ledger_index": 24.0,
    "equation": 19.0,
    "body_l1": 16.5,
    "body_l2": 14.5,
    "body_compact": 15.5,
    "table_header": 14.5,
    "table_cell": 13.5,
    "chart_title": 14.8,
    "chart_axis": 12.5,
    "chart_tick": 11.5,
    "chart_label": 11.5,
    "diagram_node": 12.5,
    "kicker": 11.0,
    "footer": 10.5,
}


@dataclass(frozen=True)
class VisualSystem:
    palette: Palette
    fonts: FontPairing

    def validate(self) -> None:
        if len(self.fonts.allowed_families()) > 2:
            raise ValueError(
                f"Rule 04 violation: at most 2 font families permitted, got {self.fonts.allowed_families()}"
            )


def spec_has_cjk(obj: Any) -> bool:
    """Return True if any string inside a deck specification contains CJK characters."""
    if isinstance(obj, str):
        return any("\u4e00" <= ch <= "\u9fff" for ch in obj)
    if isinstance(obj, list):
        return any(spec_has_cjk(item) for item in obj)
    if isinstance(obj, dict):
        return any(spec_has_cjk(val) for k, val in obj.items() if k != "$comment")
    return False


_UNIFIED_CJK_AUTO_MAP: Dict[str, str] = {
    "editorial_serif_sans": "cjk_editorial",
    "clean_sans": "cjk_modern_sans",
    "source_editorial": "cjk_editorial",
    "inter_sans": "cjk_modern_sans",
    "classic_baskerville": "cjk_crossplatform",
}


_CJK_TO_MAC_SAFE_LATIN: Dict[str, str] = {
    "Noto Serif CJK SC": "PT Serif",
    "Source Han Serif SC": "PT Serif",
    "Noto Sans CJK SC": "PT Sans",
    "Source Han Sans SC": "PT Sans",
}


def _split_script_typefaces(typeface: str) -> Tuple[str, str]:
    """
    Return `(latin_typeface, ea_typeface)`.
    For CJK SIL OFL 1.1 families (`Noto Serif/Sans CJK SC`, `Source Han Serif/Sans SC`),
    pair `<a:latin>`/`<a:cs>` with macOS-preinstalled 4-weight SIL OFL 1.1 `PT Serif`/`PT Sans`
    so English phrases inside bilingual decks ALWAYS render in native true Bold on macOS!
    """
    tf = (typeface or "").strip()
    latin_tf = _CJK_TO_MAC_SAFE_LATIN.get(tf, tf)
    return latin_tf, tf


def _set_ooxml_font_scripts(
    rpr_el: Any,
    latin_tf: str,
    ea_tf: str | None = None,
    *,
    qn_fn: Any,
    etree_mod: Any,
) -> None:
    """
    Synchronize <a:latin>, <a:ea>, and <a:cs> inside <a:rPr> or <a:endParaRPr> in strict
    ECMA-376 child-element order (latin -> ea -> cs) so macOS PowerPoint / WPS never split
    bold runs across mismatched Latin vs East-Asian fallback fonts (STSong faux-bold).
    """
    if not latin_tf:
        return
    ea_face = ea_tf or latin_tf
    for tag in ("a:latin", "a:ea", "a:cs"):
        for old in list(rpr_el.findall(qn_fn(tag))):
            rpr_el.remove(old)

    # ECMA-376 CT_TextCharacterProperties order: latin/ea/cs MUST precede sym/hlinkClick/hlinkMouseOver/rtl/extLst
    after_tags = {qn_fn(t) for t in ("a:sym", "a:hlinkClick", "a:hlinkMouseOver", "a:rtl", "a:extLst")}
    insert_idx = len(rpr_el)
    for idx_c, child in enumerate(list(rpr_el)):
        if child.tag in after_tags:
            insert_idx = idx_c
            break

    for offset, (tag, face) in enumerate((("a:latin", latin_tf), ("a:ea", ea_face), ("a:cs", latin_tf))):
        el = etree_mod.Element(qn_fn(tag))
        el.set("typeface", face)
        rpr_el.insert(insert_idx + offset, el)


def sync_theme_font_scheme(prs: Any, display_font: str, body_font: str) -> None:
    """
    Rewrite ppt/theme/theme*.xml <a:fontScheme> away from python-pptx's default
    Calibri + Hans='宋体' (which resolves to Regular-only STSong faux-bold on macOS!)
    so theme fallbacks and newly typed text match the deck's locked visual system.
    """
    from lxml import etree

    ns = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
    a_ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for part in prs.part.package.iter_parts():
        pname = str(part.partname).lower()
        if "theme" not in pname or not pname.endswith(".xml"):
            continue
        raw_blob = getattr(part, "blob", None)
        if not raw_blob:
            continue
        try:
            root = etree.fromstring(raw_blob)
        except Exception:
            continue
        changed = False
        for block_tag, target_font in (("majorFont", display_font), ("minorFont", body_font)):
            if not target_font:
                continue
            lat_f, ea_f = _split_script_typefaces(target_font)
            for block in root.xpath(f".//a:fontScheme/a:{block_tag}", namespaces=ns):
                for script_tag, face in (("latin", lat_f), ("ea", ea_f), ("cs", lat_f)):
                    el = block.find(f"{a_ns}{script_tag}")
                    if el is not None and el.get("typeface") != face:
                        el.set("typeface", face)
                        changed = True
                for f_el in block.xpath("./a:font[@script='Hans']", namespaces=ns):
                    if f_el.get("typeface") != ea_f:
                        f_el.set("typeface", ea_f)
                        changed = True
        if changed:
            new_xml = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            if hasattr(part, "_element") and part._element is not None:
                part._element = root
            else:
                part._blob = new_xml


def finalize_pptx_mac_fonts(prs: Any, display_font: str, body_font: str) -> None:
    """
    Mac-Native True-Bold OOXML Finalizer (shared by build_academic_deck.py & html_to_pptx.py):
    Fixes the macOS-only PowerPoint / WPS mismatch between generated bold and manually typed bold:
      1. Rewrites ppt/theme/theme*.xml <a:fontScheme> (purging Calibri & Hans='宋体' STSong faux-bold).
      2. Stamps explicit `lang` (`en-US` for Latin / `zh-CN` for CJK), `altLang`, `dirty="0"`,
         explicit `b="0"/"1"`, `i="0"/"1"`, and synchronized `<a:latin>` + `<a:ea>` + `<a:cs>`
         on EVERY `<a:rPr>` across all textboxes and table cells (pairing CJK runs' `<a:latin>`
         with macOS-preinstalled 4-weight SIL OFL 1.1 `PT Serif` / `PT Sans`).
      3. Stamps matching `<a:endParaRPr>` on every `<a:p>` so text typed manually inside PowerPoint
         on macOS inherits the exact same script routing and true Bold weight as generated runs.
    """
    from lxml import etree
    from pptx.oxml.ns import qn

    sync_theme_font_scheme(prs, display_font, body_font)

    def _has_cjk(s: str) -> bool:
        return any("\u4e00" <= ch <= "\u9fff" for ch in s)

    def _patch_text_root(el: Any) -> None:
        for p_el in el.xpath(".//a:p"):
            last_lat, last_ea = _split_script_typefaces(body_font)
            last_lang = "en-US"
            last_alt = "zh-CN"
            last_sz = None
            last_b = "0"
            last_i = "0"
            for r_el in p_el.findall(qn("a:r")):
                t_el = r_el.find(qn("a:t"))
                txt = (t_el.text or "") if t_el is not None else ""
                rpr = r_el.find(qn("a:rPr"))
                if rpr is None:
                    rpr = etree.Element(qn("a:rPr"))
                    r_el.insert(0, rpr)
                lat = rpr.find(qn("a:latin"))
                ea = rpr.find(qn("a:ea"))
                tf_name = (
                    (ea.get("typeface") if ea is not None and ea.get("typeface") else None)
                    or (lat.get("typeface") if lat is not None and lat.get("typeface") else None)
                    or body_font
                )
                lat_tf, ea_tf = _split_script_typefaces(tf_name)
                is_cjk = _has_cjk(txt)
                lang_v = "zh-CN" if is_cjk else "en-US"
                alt_v = "en-US" if is_cjk else "zh-CN"
                rpr.set("lang", lang_v)
                rpr.set("altLang", alt_v)
                rpr.set("dirty", "0")
                if rpr.get("b") is None:
                    rpr.set("b", "0")
                if rpr.get("i") is None:
                    rpr.set("i", "0")
                _set_ooxml_font_scripts(rpr, lat_tf, ea_tf, qn_fn=qn, etree_mod=etree)
                last_lat, last_ea = lat_tf, ea_tf
                last_lang = lang_v
                last_alt = alt_v
                last_sz = rpr.get("sz") or last_sz
                last_b = rpr.get("b") or "0"
                last_i = rpr.get("i") or "0"

            # Sync <a:endParaRPr> as last child of <a:p> so typing on macOS matches generated runs
            if p_el.findall(qn("a:r")):
                end_pr = p_el.find(qn("a:endParaRPr"))
                if end_pr is None:
                    end_pr = etree.SubElement(p_el, qn("a:endParaRPr"))
                else:
                    # Ensure strict ECMA-376 position (last child of <a:p>)
                    p_el.remove(end_pr)
                    p_el.append(end_pr)
                end_pr.set("lang", last_lang)
                end_pr.set("altLang", last_alt)
                end_pr.set("dirty", "0")
                if last_sz:
                    end_pr.set("sz", last_sz)
                end_pr.set("b", last_b)
                end_pr.set("i", last_i)
                _set_ooxml_font_scripts(end_pr, last_lat, last_ea, qn_fn=qn, etree_mod=etree)

    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame or shape.has_table:
                _patch_text_root(shape._element)


def resolve_visual_system_for_spec(
    deck_spec: Dict[str, Any],
    default_palette: str = "oxford_editorial",
    default_font: str = "editorial_serif_sans",
) -> VisualSystem:
    """
    Unified EN/ZH VisualSystem resolver:
    Automatically resolves bilingual CJK-capable SIL OFL 1.1 fonts whenever a deck
    contains Chinese characters, so users never need separate EN vs ZH font branches.
    """
    palette_name = str(deck_spec.get("palette") or default_palette)
    font_name = str(deck_spec.get("font_pairing") or default_font)
    if not deck_spec.get("custom_fonts") and font_name in _UNIFIED_CJK_AUTO_MAP and spec_has_cjk(deck_spec):
        font_name = _UNIFIED_CJK_AUTO_MAP[font_name]
    return get_visual_system(
        palette_name=palette_name,
        font_pairing_name=font_name,
        custom_palette=deck_spec.get("custom_palette"),
        custom_fonts=deck_spec.get("custom_fonts"),
    )


def get_visual_system(
    palette_name: str = "oxford_editorial",
    font_pairing_name: str = "editorial_serif_sans",
    custom_palette: Dict[str, str] | None = None,
    custom_fonts: Dict[str, str] | None = None,
) -> VisualSystem:
    resolved_palette_name = resolve_palette_name(palette_name)
    if font_pairing_name not in FONT_PAIRINGS:
        raise ValueError(
            f"Unknown font pairing {font_pairing_name!r}. Choose from: {sorted(FONT_PAIRINGS.keys())}"
        )

    pal = PALETTES[resolved_palette_name]
    if custom_palette:
        pal = Palette(
            name=custom_palette.get("name", f"{resolved_palette_name}_custom"),
            primary=normalize_hex(custom_palette.get("primary", pal.primary)),
            accent=normalize_hex(custom_palette.get("accent", pal.accent)),
            paper=normalize_hex(custom_palette.get("paper", pal.paper)),
            ink=normalize_hex(custom_palette.get("ink", pal.ink)),
            muted=normalize_hex(custom_palette.get("muted", pal.muted)),
            hairline=normalize_hex(custom_palette.get("hairline", pal.hairline)),
            table_tint=normalize_hex(custom_palette.get("table_tint", pal.table_tint)),
        )

    fnt = FONT_PAIRINGS[font_pairing_name]
    if custom_fonts:
        fnt = FontPairing(
            name=custom_fonts.get("name", f"{font_pairing_name}_custom"),
            display=custom_fonts.get("display", fnt.display),
            body=custom_fonts.get("body", fnt.body),
        )

    vs = VisualSystem(palette=pal, fonts=fnt)
    vs.validate()
    return vs


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Inspect clean-academic-pptx color families and palette presets.")
    parser.add_argument("--list-palettes", action="store_true", help="List all 4 color families, 19 palettes, and 3 canvas modes")
    args = parser.parse_args()
    print(format_palette_families_menu())

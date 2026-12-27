#!/usr/bin/env python3
"""
Existing PPTX Ingestion, Alignment & Storyline Auditor (ingest_pptx_for_redesign.py)

Mandatory Mode B entrypoint whenever an agent (Antigravity, WorkBuddy, or any LLM)
receives an EXISTING `.pptx` deck to redesign / re-typeset.

Performs TWO coupled diagnostics before any redesign `deck.json` is written:
1. ALIGNMENT & DESIGN AUDIT:
   - Extracts every slide's titles, text blocks, tables, speaker notes, and embedded
     figures/charts (preserving genuine images under `<out_dir>/extracted_media/`).
   - Runs `audit_pptx_design.py` to list every R01-R06 violation (cards, slop, 2D X+Y
     grid misalignment, overlaps, text overflows, min-font, KPI stacks, line clutter).
2. STORYLINE & CONTENT ADD / DELETE / MERGE / SPLIT / REORDER AUDIT:
   - Classifies each slide's narrative role (`cover`, `agenda_fluff`, `intro_gap`,
     `literature`, `data_sample`, `method_model`, `main_results`, `robustness`,
     `mechanism`, `schedule_pm`, `conclusion`, `thankyou_fluff`, `content`).
   - Deterministically flags:
     * DELETE  : Low-value throat-clearing slides (redundant Agenda on short decks,
                 standalone clip-art "Thank You" / "Q&A" slides better merged into Conclusion).
     * MERGE   : Consecutive or near-duplicate slides (high lexical overlap) or sparse
                 text-only slides (< 25 words, no figure/table).
     * SPLIT   : Overloaded slides (> 115 EN words / > 210 ZH chars, > 5 bullets, or
                 multiple visuals + dense bullets competing on one slide).
     * REORDER : Out-of-sequence academic arc (e.g., Main Results before Identification/Data,
                 Robustness before Main Results, Conclusion in the middle).
     * ADD     : Missing mandatory narrative beats for `paper_seminar` or `grant_proposal`
                 (flagged with `[AUTHOR INPUT NEEDED]` — NEVER fabricated!).
     * PACING  : Uniform density warning when >= 6-slide decks lack breathing transitions.

Outputs:
  - `<out_dir>/extracted_deck.json`
  - `<out_dir>/storyline_and_alignment_report.md`
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_pptx_design  # noqa: E402
from grid_engine import EMU_PER_INCH  # noqa: E402


# Canonical role taxonomy & expected ordering index for academic seminars
ROLE_ORDER_PAPER: Dict[str, int] = {
    "cover": 0,
    "intro_gap": 1,
    "preview_findings": 2,
    "literature": 2,
    "data_sample": 3,
    "method_model": 4,
    "main_results": 5,
    "robustness": 6,
    "mechanism": 7,
    "conclusion": 8,
}

ROLE_ORDER_GRANT: Dict[str, int] = {
    "cover": 0,
    "intro_gap": 1,
    "hypothesis_aims": 2,
    "method_model": 3,
    "preliminary_data": 4,
    "schedule_pm": 5,
    "conclusion": 6,
}

ROLE_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("thankyou_fluff", re.compile(r"^\s*(?:thank\s+you|thanks|q\s*&\s*a|questions\??|感谢聆听|谢谢大家|致谢|欢迎指正|请批评指正)\b", re.I)),
    ("agenda_fluff", re.compile(r"\b(?:agenda|outline|table\s+of\s+contents|contents|roadmap|overview\s+of\s+talk)\b|目录|汇报提纲|内容概览|今日议程", re.I)),
    ("conclusion", re.compile(r"\b(?:conclusion|conclusions|summary\s+of\s+findings|limitations|takeaways|implications|policy\s+implications)\b|结论|总结|研究局限|政策启示|未来展望", re.I)),
    ("robustness", re.compile(r"\b(?:robustness|sensitivity|placebo|falsification|honestdid|donut|alternative\s+estimators?)\b|稳健性|安慰剂|敏感性|甜甜圈", re.I)),
    ("mechanism", re.compile(r"\b(?:mechanism|heterogeneity|channel|moderation|mediation|subgroup|johnson[\-\s]neyman|inverted[\-\s]u)\b|机制|异质性|调节效应|中介效应|分组特征|方差分解", re.I)),
    ("main_results", re.compile(r"\b(?:main\s+results?|baseline\s+results?|empirical\s+results?|event[\-\s]study|dynamic\s+effects?|findings|treatment\s+effects?)\b|基准回归|实证结果|主效应|动态响应|核心发现|队列检验", re.I)),
    ("schedule_pm", re.compile(r"\b(?:schedule|workplan|gantt|wbs|work\s+breakdown|critical\s+path|cpm|raci|governance|stage[\-\s]gate|earned\s+value|milestones?|timeline)\b|研究计划|甘特图|进度安排|关键路径|职责矩阵", re.I)),
    ("method_model", re.compile(r"\b(?:identification|methodology|empirical\s+strategy|empirical\s+model|econometric|specification|estimator|research\s+design|research\s+framework|estimation)\b|识别策略|模型设定|研究方法|研究设计|研究框架|计量模型", re.I)),
    ("data_sample", re.compile(r"\b(?:data\s+and\s+sample|data\s+sources?|dataset|sample\s+construction|descriptive\s+statistics|summary\s+statistics|variables?)\b|数据来源|样本构建|数据与样本|描述性统计|变量定义", re.I)),
    ("literature", re.compile(r"\b(?:literature|prior\s+work|related\s+work|theoretical\s+background|hypothes[ie]s)\b|文献回顾|文献综述|相关研究|理论基础|研究假说", re.I)),
    ("intro_gap", re.compile(r"\b(?:introduction|motivation|research\s+question|background|research\s+gap|problem\s+statement)\b|引言|研究背景|研究问题|研究动机|现实背景", re.I)),
    ("hypothesis_aims", re.compile(r"\b(?:specific\s+aims?|central\s+hypothesis|research\s+aims?|objectives?)\b|研究目标|核心假说|拟解决的关键问题", re.I)),
    ("preliminary_data", re.compile(r"\b(?:preliminary\s+data|pilot\s+results?|feasibility|prior\s+evidence)\b|前期基础|预实验|可行性", re.I)),
]

SUGGESTED_ARCHETYPE_BY_ROLE: Dict[str, str] = {
    "cover": "cover_editorial",
    "section_divider": "section_monolith",
    "intro_gap": "thesis_asymmetric_split",
    "preview_findings": "horizontal_ledger",
    "literature": "two_column_contrast",
    "data_sample": "booktabs_table_spread",
    "method_model": "equation_derivation",
    "main_results": "empirical_figure_dominant",
    "robustness": "booktabs_table_spread",
    "mechanism": "multi_panel_charts",
    "schedule_pm": "gantt_roadmap",
    "hypothesis_aims": "horizontal_ledger",
    "preliminary_data": "empirical_figure_dominant",
    "conclusion": "conclusion_synthesis",
    "content": "thesis_asymmetric_split",
}


@dataclass
class SlideExtract:
    index: int
    title: str
    role: str
    en_words: int
    zh_chars: int
    bullet_count: int
    table_count: int
    image_count: int
    extracted_images: List[str] = field(default_factory=list)
    paragraphs: List[str] = field(default_factory=list)
    tables: List[List[List[str]]] = field(default_factory=list)
    extracted_source: str = ""
    stripped_chrome: List[str] = field(default_factory=list)
    speaker_notes: str = ""
    audit_codes: List[str] = field(default_factory=list)
    recommended_action: str = "KEEP_AND_REALIGN"
    action_reasons: List[str] = field(default_factory=list)
    suggested_archetype: str = "thesis_asymmetric_split"


def _token_set(text: str) -> Set[str]:
    en_toks = {w.lower() for w in re.findall(r"[A-Za-z]{3,}", text)}
    zh_toks = {text[i : i + 2] for i in range(len(text) - 1) if "\u4e00" <= text[i] <= "\u9fff" and "\u4e00" <= text[i + 1] <= "\u9fff"}
    return en_toks | zh_toks


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _classify_role(slide_idx: int, total_slides: int, title: str, body_text: str, has_table: bool, has_img: bool, has_big_numeral: bool = False) -> str:
    if slide_idx == 1 and not has_table and len(body_text.split()) <= 30 and total_slides >= 3:
        return "cover"
    if has_big_numeral and len(body_text.split()) <= 55 and not has_table and not has_img:
        return "section_divider"
    # Early-deck preview/summary of findings (classic economics seminar structure) is NOT a misplaced conclusion!
    if slide_idx <= max(3, total_slides // 2) and re.search(
        r"\b(?:preview\s+of\s+findings|summary\s+of\s+findings|summary\s+of\s+contributions|main\s+contributions)\b|核心发现预览|主要贡献",
        title,
        re.I,
    ):
        return "preview_findings"
    probe = f"{title}\n{body_text[:200]}"
    # Prioritize title match first so body mentions don't misclassify
    for role, pat in ROLE_PATTERNS:
        if pat.search(title):
            if role == "conclusion" and slide_idx <= max(3, total_slides // 2) and not re.search(r"\bconclusion|limitations|结论", title, re.I):
                return "preview_findings"
            return role
    # Standalone short thank-you slide at the end
    if slide_idx == total_slides and len(body_text.strip()) <= 80 and ROLE_PATTERNS[0][1].search(probe):
        return "thankyou_fluff"
    for role, pat in ROLE_PATTERNS[2:]:
        if pat.search(probe):
            return role
    if has_table and not has_img:
        return "main_results"
    return "content"


def ingest_and_audit_pptx(
    pptx_path: Path,
    out_dir: Path,
    mode: str = "paper_seminar",
) -> Tuple[Dict[str, Any], Path, Path]:
    prs = Presentation(str(pptx_path))
    out_dir.mkdir(parents=True, exist_ok=True)
    media_dir = out_dir / "extracted_media"
    media_dir.mkdir(parents=True, exist_ok=True)

    # 1. Run deterministic OOXML, 2D-grid, overflow, and anti-slop audit
    design_report = audit_pptx_design.audit_pptx(pptx_path, mode=mode)
    issues_by_slide: Dict[int, List[str]] = {}
    for iss in design_report.issues:
        issues_by_slide.setdefault(iss.slide, []).append(f"[{iss.severity}] {iss.code}: {iss.message}")

    total_slides = len(prs.slides)
    extracts: List[SlideExtract] = []

    for s_idx, slide in enumerate(prs.slides, start=1):
        title_candidates: List[Tuple[float, float, str]] = []  # (-font_size, top, text)
        paragraphs: List[str] = []
        tables: List[List[List[str]]] = []
        extracted_images: List[str] = []
        source_lines: List[str] = []
        stripped_chrome: List[str] = []
        img_counter = 0
        has_big_numeral = False

        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                top_in = float(shape.top or 0) / EMU_PER_INCH
                w_in = float(shape.width or 0) / EMU_PER_INCH
                h_in = float(shape.height or 0) / EMU_PER_INCH
                # Mandatory Rule 0: strip small header/footer logos/banners on top or bottom chrome rails
                if (top_in < 0.68 or top_in > 6.80) and h_in < 0.72:
                    stripped_chrome.append(f"Header/footer logo image ({w_in:.2f}x{h_in:.2f} in at y={top_in:.2f} in)")
                    continue
                # Skip tiny icon slop (< 0.75 in) & full-canvas background textures (> 12.8 in)
                if max(w_in, h_in) >= 0.75 and not (w_in >= 12.8 and h_in >= 7.0):
                    img_counter += 1
                    try:
                        ext = (shape.image.ext or "png").lower()
                        img_name = f"slide_{s_idx:02d}_img_{img_counter:02d}.{ext}"
                        img_path = media_dir / img_name
                        img_path.write_bytes(shape.image.blob)
                        extracted_images.append(str(img_path))
                    except Exception:
                        pass
                continue

            if shape.has_table:
                tbl_rows: List[List[str]] = []
                for row in shape.table.rows:
                    tbl_rows.append([c.text.strip().replace("\n", " ") for c in row.cells])
                if tbl_rows:
                    tables.append(tbl_rows)
                continue

            if shape.has_text_frame:
                top_in = float(shape.top or 0) / EMU_PER_INCH
                for p in shape.text_frame.paragraphs:
                    txt = p.text.strip()
                    if not txt:
                        continue
                    max_pt = max((r.font.size.pt for r in p.runs if r.font.size is not None), default=12.0)
                    if max_pt >= 60.0 and re.match(r"^\d{1,2}$", txt):
                        has_big_numeral = True
                    # Mandatory Rule 0: strip ALL top headers (keep ONLY body content, bottom source/Note., and page number)
                    if top_in < 0.68 and not (s_idx == 1 and max_pt >= 18.0):
                        stripped_chrome.append(f"Top header: {txt[:50]}")
                        continue
                    # Bottom footer band: preserve ONLY Source/Note. citations; strip running footers, dates, logos, org banners
                    if top_in > 6.80:
                        if re.match(r"^(?:source|sources|note|notes|data\s+source|来源|注|资料来源|数据来源)\s*[:：.]", txt, re.I):
                            source_lines.append(txt)
                        elif not re.match(r"^\d{1,3}(?:\s*/\s*\d{1,3})?$", txt):
                            stripped_chrome.append(f"Running footer: {txt[:50]}")
                        continue
                    # Exclude pure numeric/KPI callouts (e.g., "02", "+14.6%") from slide title candidates
                    is_numeric_badge = bool(re.match(r"^[+-]?\d+(?:[.,]\d+)?%?$|^p\s*[<=>]", txt, re.I)) and len(txt) <= 12
                    if top_in < 2.6 and not is_numeric_badge and max_pt >= 16.0:
                        title_candidates.append((-max_pt, top_in, txt))
                    paragraphs.append(txt)

        title_candidates.sort()
        title = title_candidates[0][2] if title_candidates else (paragraphs[0] if paragraphs else f"Slide {s_idx}")
        body_paras = [p for p in paragraphs if p != title]
        full_body = "\n".join(body_paras)

        en_words = len(re.findall(r"[A-Za-z0-9]+(?:['\-][A-Za-z0-9]+)?", full_body))
        zh_chars = sum(1 for ch in full_body if "\u4e00" <= ch <= "\u9fff")
        prose_blocks = sum(
            1 for p in body_paras
            if len(re.findall(r"[A-Za-z0-9]+", p)) >= 8 or sum(1 for ch in p if "\u4e00" <= ch <= "\u9fff") >= 14
        )
        notes_txt = ""
        try:
            notes_txt = (slide.notes_slide.notes_text_frame.text or "").strip()
        except Exception:
            pass

        role = _classify_role(s_idx, total_slides, title, full_body, bool(tables), bool(extracted_images), has_big_numeral=has_big_numeral)
        slide_codes = sorted({i.code for i in design_report.issues if i.slide == s_idx})

        ext = SlideExtract(
            index=s_idx,
            title=title,
            role=role,
            en_words=en_words,
            zh_chars=zh_chars,
            bullet_count=prose_blocks,
            table_count=len(tables),
            image_count=len(extracted_images),
            extracted_images=extracted_images,
            paragraphs=body_paras,
            tables=tables,
            extracted_source=" ".join(source_lines).strip(),
            stripped_chrome=stripped_chrome,
            speaker_notes=notes_txt,
            audit_codes=slide_codes,
            suggested_archetype=SUGGESTED_ARCHETYPE_BY_ROLE.get(role, "thesis_asymmetric_split"),
        )
        extracts.append(ext)

    # 2. Storyline & Content ADD / DELETE / MERGE / SPLIT / REORDER Diagnosis
    storyline_findings: List[Dict[str, str]] = []
    token_sets = [_token_set(f"{e.title} {' '.join(e.paragraphs)}") for e in extracts]

    # (a) Per-slide DELETE / SPLIT / COMPRESS / SPARSE MERGE rules
    for idx, e in enumerate(extracts):
        if e.role == "thankyou_fluff":
            e.recommended_action = "DELETE_OR_MERGE_INTO_CONCLUSION"
            e.action_reasons.append(
                "Standalone 'Thank You / Q&A' slide wastes final screen real estate; fold contact & replication metadata into `conclusion_synthesis` so key findings remain visible during Q&A."
            )
            storyline_findings.append({"action": "DELETE", "target": f"Slide {e.index}", "reason": e.action_reasons[-1]})
            continue

        if e.role == "agenda_fluff" and total_slides <= 10:
            e.recommended_action = "DELETE"
            e.action_reasons.append(
                f"Standalone Agenda/Outline slide is redundant in a concise {total_slides}-slide deck; let clear section-signpost titles (`Introduction:`, `Main Results:`) carry navigation."
            )
            storyline_findings.append({"action": "DELETE", "target": f"Slide {e.index}", "reason": e.action_reasons[-1]})
            continue

        # Overloaded slide -> SPLIT or COMPRESS
        is_overloaded = (
            e.en_words > 155
            or e.zh_chars > 260
            or (e.bullet_count >= 7 and e.role != "cover")
            or (e.table_count >= 1 and e.image_count >= 1 and (e.en_words > 80 or e.zh_chars > 140))
            or ("R03-TEXT-OVERFLOW" in e.audit_codes)
        )
        if is_overloaded and e.role != "cover":
            e.recommended_action = "SPLIT_OR_COMPRESS"
            reason = (
                f"Overloaded slide ({e.en_words} EN words / {e.zh_chars} ZH chars, {e.bullet_count} text blocks, "
                f"{e.table_count} table(s), {e.image_count} image(s)). Split into 2 focused slides or cut secondary detail by 35-45%."
            )
            e.action_reasons.append(reason)
            storyline_findings.append({"action": "SPLIT", "target": f"Slide {e.index}", "reason": reason})

        # Sparse orphan slide -> MERGE with neighbor
        if (
            e.role not in ("cover", "section_divider", "thankyou_fluff", "agenda_fluff")
            and e.table_count == 0
            and e.image_count == 0
            and e.en_words < 18
            and e.zh_chars < 32
        ):
            e.recommended_action = "MERGE_OR_CONVERT_TO_DIVIDER"
            reason = (
                f"Sparse text-only slide ({e.en_words} EN words / {e.zh_chars} ZH chars, zero visuals). "
                "Either merge into an adjacent slide or turn intentionally into a clean `section_monolith` transition divider."
            )
            e.action_reasons.append(reason)
            storyline_findings.append({"action": "MERGE", "target": f"Slide {e.index}", "reason": reason})

        # Near-duplicate slide detection (lexical Jaccard >= 0.45)
        for prev_i in range(idx):
            sim = _jaccard(token_sets[idx], token_sets[prev_i])
            if sim >= 0.45 and e.role != "cover":
                reason = (
                    f"High content overlap ({sim*100:.0f}% lexical similarity) with Slide {extracts[prev_i].index} "
                    f"('{extracts[prev_i].title[:36]}'). Merge duplicate points or differentiate distinct analytical angles."
                )
                if e.recommended_action == "KEEP_AND_REALIGN":
                    e.recommended_action = "MERGE"
                e.action_reasons.append(reason)
                storyline_findings.append(
                    {"action": "MERGE", "target": f"Slides {extracts[prev_i].index} & {e.index}", "reason": reason}
                )
                break

    # (b) Narrative Ordering Audit (REORDER)
    order_map = ROLE_ORDER_PAPER if mode == "paper_seminar" else ROLE_ORDER_GRANT
    seen_ordered: List[Tuple[int, str, int]] = []  # (slide_idx, role, rank)
    for e in extracts:
        if e.role in order_map and e.role != "cover":
            rank = order_map[e.role]
            # Check if a strictly later-stage slide already appeared earlier (e.g., Main Results before Method/Data)
            earlier_later_stages = [
                (p_idx, p_role) for p_idx, p_role, p_rank in seen_ordered
                if p_rank > rank and not (e.role == "data_sample" and p_role == "method_model")
            ]
            if earlier_later_stages:
                p_idx, p_role = earlier_later_stages[0]
                reason = (
                    f"Logical sequence inversion: Slide {e.index} ('{e.role}') appears AFTER Slide {p_idx} ('{p_role}'). "
                    f"Reorder so '{e.role}' precedes '{p_role}'."
                )
                if e.recommended_action == "KEEP_AND_REALIGN":
                    e.recommended_action = "REORDER"
                e.action_reasons.append(reason)
                storyline_findings.append({"action": "REORDER", "target": f"Slide {e.index}", "reason": reason})
            seen_ordered.append((e.index, e.role, rank))

    # (c) Missing Essential Academic/Grant Beats (ADD — NEVER fabricate data!)
    roles_present = {e.role for e in extracts}
    required_beats: List[Tuple[str, str]] = []
    if mode == "paper_seminar" and total_slides >= 3:
        required_beats = [
            ("intro_gap", "Introduction: Research Question And Literature Gap"),
            ("method_model", "Empirical Strategy / Identification Model & Assumptions"),
            ("main_results", "Main Empirical Results (Figure or Booktabs Table)"),
            ("conclusion", "Conclusion: Summary Of Findings And Limitations"),
        ]
        if total_slides >= 6:
            required_beats.insert(2, ("data_sample", "Data And Sample Overview (N, Period, Key Variables)"))
            required_beats.insert(4, ("robustness", "Robustness / Sensitivity Verification"))
    elif mode == "grant_proposal" and total_slides >= 3:
        required_beats = [
            ("intro_gap", "Motivation: Problem Cost And Research Gap"),
            ("method_model", "Research Design And Methodology"),
            ("schedule_pm", "Execution Schedule / Milestones / Governance"),
            ("conclusion", "Expected Outcomes And Risk Mitigation"),
        ]

    for req_role, desc in required_beats:
        if req_role not in roles_present:
            storyline_findings.append(
                {
                    "action": "ADD",
                    "target": f"Missing '{req_role}'",
                    "reason": (
                        f"Storyline lacks a dedicated '{desc}' slide. Recommend adding 1 slide using "
                        f"`{SUGGESTED_ARCHETYPE_BY_ROLE.get(req_role, 'thesis_asymmetric_split')}` "
                        "([AUTHOR INPUT NEEDED] — never fabricate sample sizes, coefficients, or citations)."
                    ),
                }
            )

    # (d) Uniform-Density / Breathing Rhythm Check for long decks (>= 8 slides)
    if total_slides >= 8:
        has_breather = any(
            e.role in ("section_divider",) or (e.en_words <= 45 and e.zh_chars <= 70 and e.table_count == 0 and e.image_count == 0)
            for e in extracts[1:]
        )
        if not has_breather:
            storyline_findings.append(
                {
                    "action": "ADD",
                    "target": "Deck Pacing",
                    "reason": (
                        f"All {total_slides - 1} content slides have uniformly dense text/data with zero section transitions. "
                        "Insert 1-2 open `section_monolith` breathing dividers between Methodology and Empirical Results."
                    ),
                }
            )

    # 3. Export structured JSON + Markdown Redesign Blueprint
    out_payload = {
        "source_pptx": str(pptx_path.resolve()),
        "mode": mode,
        "slide_count": total_slides,
        "design_audit_summary": design_report.metrics,
        "design_issues_by_slide": issues_by_slide,
        "storyline_actions": storyline_findings,
        "slides": [e.__dict__ for e in extracts],
    }
    json_path = out_dir / "extracted_deck.json"
    json_path.write_text(json.dumps(out_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build concise, human- & WorkBuddy-readable Markdown blueprint
    md_lines = [
        f"# PPTX Redesign Blueprint: Alignment & Storyline Audit (`{pptx_path.name}`)",
        "",
        f"- **Mode**: `{mode}` | **Input Slides**: `{total_slides}` | **Existing Design Violations**: `{design_report.error_count}` error(s), `{design_report.warn_count}` warning(s)",
        f"- **Detected Fonts**: `{design_report.metrics.get('font_families', [])}` | **Avg Negative Space**: `{design_report.metrics.get('avg_negative_space_pct', 0)}%`",
        "- **Mandatory Cleanup Rule 0**: Strip ALL top headers, header banners, header logos, running footers, title-underline rules, and shape/theme shadows on every slide — preserve **ONLY** bottom-left `source` / `Note.` and bottom-right slide page number.",
        "- **Mandatory Figure Fidelity Rule B-FIG**: Preserve 100% of original diagram topology, straight vs curved arrow geometry, arrow color semantics, high-contrast loop badges, and author callouts (`side_metrics`/`side_blocks`). Keep comfortable 16:9 projection fonts (titles `26-30 pt`, body `15-17 pt`, tables `14-16 pt`, diagram nodes `>= 11.5-12.5 pt`).",
        "",
        "## 1. Storyline Add / Delete / Merge / Split / Reorder Recommendations",
        "",
    ]
    if not storyline_findings:
        md_lines.append("- Narrative arc covers core beats in logical order with balanced density; focus on 2D grid realignment and anti-slop cleanup.")
    else:
        for idx, sf in enumerate(storyline_findings, start=1):
            md_lines.append(f"{idx}. **`{sf['action']}`** ({sf['target']}): {sf['reason']}")

    md_lines.extend(
        [
            "",
            "## 2. Slide-by-Slide Extraction, Alignment Defects & Target 12x8 Archetype",
            "",
            "| Old # | Title | Role | Load (ENw / ZHc / Tbl / Img) | Design Defects | Recommended Action | Target Archetype |",
            "|---|---|---|---|---|---|---|",
        ]
    )
    for e in extracts:
        codes_str = ", ".join(e.audit_codes[:4]) + ("..." if len(e.audit_codes) > 4 else "") if e.audit_codes else "Clean"
        clean_title = e.title.replace("|", " ").replace("\n", " ")[:44]
        md_lines.append(
            f"| {e.index:02d} | {clean_title} | `{e.role}` | {e.en_words}w / {e.zh_chars}字 / {e.table_count}T / {e.image_count}I | `{codes_str}` | **`{e.recommended_action}`** | `{e.suggested_archetype}` |"
        )

    md_lines.extend(
        [
            "",
            "## 3. Mandatory Next Steps Before Rebuilding",
            "",
            "1. Present Sections 1-2 above to the user and confirm all **ADD / DELETE / MERGE / SPLIT / REORDER** decisions (request `[AUTHOR INPUT NEEDED]` data for any missing beat — never fabricate numbers).",
            "2. Draft the clean redesigned `deck.json` using neutral academic titles (`Introduction: ...`, `Main Results: ...`), reusing extracted figures from `extracted_media/` where genuine.",
            "3. Run `python3 scripts/run_strict_pipeline.py deck.json -o redesigned.pptx --pilot 3 --auto-fix --preview-dir ./previews --grid-overlay` for 3-slide sign-off, then build the full deck.",
        ]
    )
    md_path = out_dir / "storyline_and_alignment_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return out_payload, json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ingest an existing .pptx for Mode B redesign: extract content, audit 2D alignment/slop, and diagnose Storyline ADD/DELETE/MERGE/SPLIT/REORDER actions."
    )
    parser.add_argument("pptx_path", type=Path, help="Path to existing .pptx file to audit and redesign")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for extracted_deck.json, extracted_media/, and storyline_and_alignment_report.md")
    parser.add_argument("--mode", choices=["paper_seminar", "grant_proposal"], default="paper_seminar")
    args = parser.parse_args()

    if not args.pptx_path.exists():
        print(f"[ERROR] Input PPTX not found: {args.pptx_path}")
        return 1

    payload, json_path, md_path = ingest_and_audit_pptx(args.pptx_path, args.out_dir, mode=args.mode)
    print(
        f"[OK] Ingested {payload['slide_count']} slide(s) -> {md_path}\n"
        f"     Extracted JSON  : {json_path}\n"
        f"     Design Defects  : {payload['design_audit_summary']['errors']} error(s), {payload['design_audit_summary']['warnings']} warning(s)\n"
        f"     Storyline Flags : {len(payload['storyline_actions'])} action(s) (ADD/DELETE/MERGE/SPLIT/REORDER)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

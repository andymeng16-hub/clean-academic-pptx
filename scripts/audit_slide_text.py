#!/usr/bin/env python3
"""
Academic Humanizer & Strict Binary Text-Form Linter (audit_slide_text.py)

Enforces Rule 06 for academic presentations:
1. Built-in Academic Humanizer checks (Layers 1-4 + Layer 6 grant mode; EN + ZH)
   adapted from AIScientists-Dev/academic-humanizer (MIT).
2. Strict Binary Text-Form enforcement:
   - `phrase`: Nominal phrase ONLY, Every-Word Initial Capitalized, no terminal period.
   - `beamer_bullet`: Complete academic long sentence in LaTeX Beamer hierarchy
     (optional Every-Word-Capitalized lead-in + concise evidence-bound sentence
     ending with terminal punctuation, zero em-dashes, no clause-stacking).

Zero external dependencies beyond Python 3.9+ stdlib.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple


# --- Narrow Scientific / Notation Exceptions for Every-Word Capitalization ---
PHRASE_LOWERCASE_WHITELIST = {
    "p",
    "t",
    "z",
    "n",
    "k",
    "x",
    "y",
    "i",
    "j",
    "g",
    "q",
    "d",
    "f",
    "r",
    "s",
    "w",
    "ms",
    "km",
    "kg",
    "cm",
    "mm",
    "nm",
    "pp",
    "bps",
    "vs",
    "et",
    "al",
    "eg",
    "ie",
    "cf",
    "dB",
    "kHz",
    "MHz",
    "GHz",
    "eV",
    "mol",
    "mRNA",
    "miRNA",
    "siRNA",
    "cDNA",
    "arXiv",
    "iOS",
    "macOS",
    "pH",
    "k-Means",
    "p-Value",
    "p-Values",
    "t-Stat",
    "t-Statistic",
    "z-Score",
    "e-Commerce",
    "log",
    "ln",
    "exp",
    "max",
    "min",
    "arg",
    "sin",
    "cos",
    "dY",
    "dX",
    "dZ",
    "dt",
}

# --- Layer 1: General AI-Tell Patterns (EN + ZH) ---
EN_LAYER1_LEXICON = [
    r"\bdelve(?:s|d|ing)?\b",
    r"\bunderscore(?:s|d|ing)?\b",
    r"\bintricate\b",
    r"\btapestry\b",
    r"\btestament\b",
    r"\bpivotal\b",
    r"\bshowcase(?:s|d|ing)?\b",
    r"\bfoster(?:s|ed|ing)?\b",
    r"\bleverage(?:s|d|ing)?\b",
    r"\brealm\b",
    r"\bseamless(?:ly)?\b",
    r"\bgroundbreaking\b",
    r"\bvibrant\b",
    r"\bcutting[\-\s]edge\b",
    r"\bholistic(?:ally)?\b",
    r"\bsynergy\b",
    r"\bparadigm\s+shift\b",
    r"\bgame[\-\s]changer\b",
    r"\bunlock(?:s|ed|ing)?\b",
    r"\bempower(?:s|ed|ing)?\b",
    r"\bremarkable\b",
    r"\bunprecedented\b",
    r"\bserves?\s+as\b",
    r"\bacts?\s+as\s+a\b",
    r"\bstands?\s+as\s+a\b",
    r"\bit\s+is\s+worth\s+noting\b",
    r"\bit\s+should\s+be\s+(?:noted|emphasized)\b",
    r"\bin\s+order\s+to\b",
    r"\bin\s+essence\b",
    r"\bnot\s+(?:just|merely|only)\b.{1,60}\bbut(?:\s+also)?\b",
    r",\s+(?:highlighting|underscoring|demonstrating|showcasing|illuminating|paving\s+the\s+way|reflecting\s+the\s+intricate)\b",
]

ZH_LAYER1_LEXICON = [
    r"赋能",
    r"抓手",
    r"闭环",
    r"全面助力",
    r"深刻揭示",
    r"具有重要意义",
    r"具有深远影响",
    r"近年来[，,]?\s*随着.{0,18}(?:快速发展|不断演进|广泛关注)",
    r"综上所述",
    r"不仅如此[，,]?\s*更",
    r"不仅是.{1,25}更是",
    r"前所未有的",
    r"里程碑式",
    r"极大促进",
    r"填补了.{0,15}空白",
    r"引发了广泛关注",
    r"值得注意的是",
    r"不可否认的是",
]

# --- Layer 2: Academic AI-Tell Patterns ---
EN_LAYER2_PAPER_ONLY = [
    (r"\btransformative\b", "L2.2", "Promotional 'transformative' (trim in paper mode; allowed in grant_proposal mode if backed by feasibility)."),
    (r"\blong[\-\s]term\s+vision\b", "L2.2", "Proposal register phrase in paper_seminar mode."),
]

EN_LAYER2_COMMON = [
    (r"\b(?:prove|proves|proved|proving)\b", "L2.1", "Over-claiming verb 'prove' for empirical work (use 'show', 'estimate', or 'indicate'; reserve 'prove' for formal theorems)."),
    (r"\bguarantee(?:s|d)?\b", "L2.1", "Over-claiming verb 'guarantee'."),
    (r"\buniversally\b", "L2.1", "Over-claiming adverb 'universally'."),
    (r"\bpav(?:e|es|ed|ing)\s+the\s+way\b", "L2.2", "Significance hype ('paves/paving the way')."),
    (r"\bopen(?:s|ed|ing)?\s+new\s+avenues\b", "L2.2", "Significance hype ('opens new avenues')."),
    (r"\bshed(?:s|ding)?\s+light\s+on\b", "L2.2", "Significance hype ('sheds light on')."),
    (r"\bof\s+paramount\s+importance\b", "L2.2", "Significance hype ('of paramount importance')."),
    (r"\brevolutionize(?:s|d|ing)?\b", "L2.2", "Significance hype ('revolutionize')."),
    (r"\bbridg(?:e|es|ed|ing)\s+the\s+gap\b", "L2.2", "Formulaic gap cliche ('bridges the gap')."),
    (r"\b(?:extensive|comprehensive|thorough)\s+(?:experiments?|evaluations?|analyses|analysis|studies)\b", "L2.3", "Empty intensifier; give the exact count/datasets instead."),
    (r"\ba\s+wide\s+range\s+of\b", "L2.3", "Empty intensifier ('a wide range of'); name concrete categories or count."),
    (r"\bplethora\b", "L2.3", "Empty intensifier ('plethora')."),
    (r"\bto\s+the\s+best\s+of\s+our\s+knowledge\b", "L2.4", "Novelty padding ('to the best of our knowledge')."),
    (r"\bfor\s+the\s+first\s+time\b", "L2.4", "Novelty padding ('for the first time')."),
    (r"^\s*in\s+recent\s+years\b", "L2.5", "Formulaic opener ('In recent years')."),
    (r"^\s*with\s+the\s+rapid\s+development\b", "L2.5", "Formulaic opener ('With the rapid development')."),
    (r"^\s*despite\s+recent\s+advances\b", "L2.5", "Formulaic opener ('Despite recent advances')."),
    (r"\b(?:somewhat|fairly|to\s+some\s+extent|quite)\b", "L2.9", "Vague hedging; quantify or remove."),
    (r"^\s*(?:notably|importantly|crucially|interestingly),", "L2.10", "Boilerplate emphasis opener; let the evidence carry weight."),
    (r"\[\s*\d+(?:\s*,\s*\d+){3,}\s*\]", "L2.8", "Citation dump (4+ bracketed numeric citations without differentiation)."),
]

STACKED_CONNECTIVE_RE = re.compile(
    r"^\s*(?:Moreover|Furthermore|Additionally|In\s+particular|Notably|Importantly|Crucially|Besides)\b",
    re.I,
)

# Evidence tokens validating "significantly" / "显著"
EVIDENCE_TOKEN_RE = re.compile(
    r"(?:p\s*[<=>]\s*0?\.\d+|t\s*=\s*-?\d|z\s*=\s*-?\d|\d+(?:\.\d+)?\s*(?:%|pp|bps|sd|SD)|"
    r"\*{1,3}|\b(?:Table|Figure|Fig\.|Col\.|Column|Model|Spec\.|CI|SE|p-value)\b|"
    r"\(\s*19\d\d\s*\)|\(\s*20\d\d\s*\)|,\s*(?:19|20)\d\d\s*\)|表\s*\d|图\s*\d)",
    re.I,
)

# Emoji / pictograph detector (excludes approved geometric markers & math symbols)
EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\U00002700-\U000027BF\U00002600-\U000026FF]"
)

# Strict Academic Neutrality — Ban Consulting / Tech / Hype Metaphors (EN + ZH)
EN_METAPHOR_PATTERNS = [
    (r"\bpillars?\b", "Metaphorical 'pillar(s)' — use neutral academic term ('component', 'work package', 'stage', 'dimension')."),
    (r"\b(?:estimation|identification|causal|growth|analytics?)\s+engine\b|\bengine\s+\d+\b", "Metaphorical 'engine' — use 'estimator', 'model', 'framework', or 'business line'."),
    (r"\blevers?\b", "Consulting metaphor 'lever(s)' — use 'mechanism', 'channel', 'policy instrument', or 'factor'."),
    (r"\b(?:structural|volume)\s+anchors?\b|\banchors?\s+(?:vs|versus)\b", "Consulting metaphor 'anchor' — use 'baseline factor', 'benchmark', or 'primary driver'."),
    (r"\b(?:effect[\-\s]size|value|growth)\s+bridge\b", "Metaphorical 'bridge' in slide prose — use 'decomposition' or 'stepwise breakdown'."),
    (r"\bspillover\s+drag\b|\bdrag\s+on\b", "Metaphorical 'drag' — use 'offset', 'reduction', or 'negative spillover'."),
    (r"\bbottleneck\b", "Metaphorical 'bottleneck' — use 'binding constraint' or 'critical constraint'."),
    (r"\broadmap\b", "Consulting metaphor 'roadmap' — use 'schedule', 'workplan', or 'timeline'."),
    (r"\b(?:playbook|blueprint|flywheel|north\s+star|tailwinds?|headwinds?|deep[\-\s]dive|double\s+down|move\s+the\s+needle|skyrocket(?:s|ed|ing)?|plummet(?:s|ed|ing)?)\b", "Informal/metaphorical buzzword — use plain neutral academic wording."),
]

ZH_METAPHOR_PATTERNS = [
    (r"赛道", "互联网/商业隐喻「赛道」— 请改用学术中性词「行业」「技术领域」或「类别」。"),
    (r"(?:数据|技术|制度)(?:基座|底座)", "工程隐喻「基座/底座」— 请改用「数据基础」「样本面板」或「数据匹配」。"),
    (r"(?:计量|识别|增长|核心)引擎", "工程隐喻「引擎」— 请改用「估计方法」「计量模型」或「核心业务」。"),
    (r"跃迁", "夸饰隐喻「跃迁」— 请改用学术中性词「上升」「增长」或「提高」。"),
    (r"(?<!财务)(?<!金融)(?<!债务)(?<!经营)杠杆", "咨询隐喻「杠杆」— 请改用「调节因素」「政策工具」或「核心机制」（财务杠杆除外）。"),
    (r"(?:结构|核心|价值)锚点", "咨询隐喻「锚点」— 请改用「基准特征」「控制因素」或「基础变量」。"),
    (r"落地", "口语/隐喻「落地」— 请改用学术中性词「实施」「推行」或「生效」。"),
    (r"画像", "商业隐喻「画像」— 请改用「分组特征」「企业类型」或「聚类特征」。"),
    (r"领跑", "体育隐喻「领跑」— 请改用「高绩效组」「领先组」或「高流动性组」。"),
    (r"双双突破|破局|突围|护城河|风口|井喷|撬动|重塑|打通|跑通", "宣传/隐喻词汇 — 请改用平实中性的学术陈述。"),
]

# Strict ST-06 Clean Punctuation Forensics (aligned with abs4-management-audit)
# 1. Em-dashes, double-hyphens, en-dashes in prose, and spaced hyphens (' - ')
DASH_CRUTCH_RE = re.compile(r"—|--|–|\s-\s")

# 2. ASCII & Unicode arrows in prose ('->', '<-', '<->', '→', '←', '↔', '⇒')
ARROW_PROSE_RE = re.compile(r"->|<-|<->|[→←↔⇒⇐]")

# 3. Slashes in prose ('/' or '／'), including spaced decorative slashes ('01 / Title', 'ES 0.0 / EF 4.0')
#    and word/word slashes ('Go/No-Go'), excluding URLs, numeric dates (2025/04), math derivatives (dY/dX), and unit rates (元/吨)
PROSE_SLASH_RE = re.compile(r"\s+/\s+|(?<=[A-Za-z\u4e00-\u9fff])/(?=[A-Za-z\u4e00-\u9fff])|／")
ALLOWED_SLASH_TOKENS = re.compile(r"\b(?:dY/dX|dP/dX|dy/dx|km/h|m/s|mg/L)\b|元/吨|万元/人|千万元/项|https?://\S+", re.I)

# 4. Mid-sentence explanatory/staging prose colons (excludes formal labels like Hypothesis 1:, Note:, URLs, ratios 4:8)
PROSE_COLON_ALLOW_RE = re.compile(
    r"\b(?:Hypothesis|Proposition|Table|Figure|Fig\.|Panel|Column|Col\.|Model|Note|Notes|Source|Sources|Contact|Sample|Aim|Stage|Gate|Observation\s+Window|Working\s+Paper\s+Draft|Replication\s+Package)\s*[A-Z]?\d*\s*:|https?:|\b\d+:\d+\b",
    re.I,
)
ZH_COLON_ALLOW_RE = re.compile(r"(?:注|数据来源|来源|样本|观测窗口|联系邮箱|复现数据包|工作论文版本|图\s*\d+|表\s*\d+)\s*：")

# Meta-Production / Design-Note Leakage Guard (`R06-META-LEAK`)
# Strictly blocks PPT construction instructions, palette/renderer jargon, or demo self-commentary
# from leaking onto audience-facing slide copy, marginalia, or Source/Note footers.
META_PRODUCTION_LEAK_RE = re.compile(
    r"(?:单[一]?色板|锁定.*色板|炭黑主色|珊瑚红强调|零渐变|零阴影|90\s*度直角|明度阶梯|同色阶|同色明度|"
    r"原生可编辑\s*PPTX?|自动编译为?.*PPTX?|单命令直出|版式示范|示范数据|书页留白|小红书|WorkBuddy|"
    r"HTML\+SVG|Playwright|deck\.json|editorial_monograph|oxford_editorial|grant_cobalt_crimson|"
    r"淡红聚焦条头|实色洞察锚块|弯箭头图外标注|强调色椭圆|纯平面.*排布|规则\s*0[1-6]|"
    r"\b(?:single[- ]palette|native editable pptx|zero gradient|zero shadow|auto[- ]compiled|"
    r"layout demo|template showcase|WorkBuddy|Playwright|deck\.json|HTML\+SVG|editorial_monograph)\b)",
    re.I,
)

# Omitted leading zero detector (catches '.04', '-.04', '(.024)', 'p < .01'; allows '0.04', '1.4', '...')
OMITTED_LEADING_ZERO_RE = re.compile(r"(?<![\dA-Za-z_.])\.\d+")

# Generic empty textbook flowchart node labels (deep AI filler trap)
GENERIC_FLOW_NODE_EXACT = {
    "data collection", "collect data", "data processing", "process data", "data analysis",
    "analyze data", "model training", "train model", "model evaluation", "evaluate model",
    "result analysis", "results analysis", "final output", "output results", "generate output",
    "input data", "raw data", "step 1", "step 2", "step 3", "step 4",
    "phase 1", "phase 2", "phase 3", "module 1", "module 2", "module a", "module b",
    "box 1", "box 2", "item 1", "item 2", "summary", "conclusion",
    "数据收集", "数据采集", "数据处理", "数据分析", "模型训练", "模型评估",
    "结果分析", "输出结果", "最终结果", "输入数据", "原始数据",
    "步骤一", "步骤二", "步骤三", "步骤1", "步骤2", "步骤3",
    "模块一", "模块二", "模块三", "阶段一", "阶段二", "阶段三", "总结", "结论",
}

_ECHO_STOPWORDS = {
    "the", "a", "an", "of", "in", "on", "to", "for", "and", "or", "by", "with", "from", "at", "as",
    "is", "are", "was", "were", "be", "this", "that", "these", "those", "our", "we", "slide",
    "shows", "presents", "summarizes", "demonstrates", "illustrates", "provides", "across",
}


def _semantic_echo_ratio(a: str, b: str) -> float:
    """Detect when a conclusion merely parrots a title or lead bullet without advancing the argument."""
    a_clean = re.sub(r"[^\w\u4e00-\u9fff]+", " ", a.lower()).strip()
    b_clean = re.sub(r"[^\w\u4e00-\u9fff]+", " ", b.lower()).strip()
    if not a_clean or not b_clean:
        return 0.0
    if _has_cjk(a_clean) and _has_cjk(b_clean):
        ca = re.sub(r"[^\u4e00-\u9fff]", "", a_clean)
        cb = re.sub(r"[^\u4e00-\u9fff]", "", b_clean)
        # Strip common Chinese framing boilerplate before comparing bigrams
        for pref in ("本页展示了", "本页总结了", "综上所述", "研究表明", "研究框架", "技术路径", "主要结果"):
            ca = ca.replace(pref, "")
            cb = cb.replace(pref, "")
        if len(ca) < 6 or len(cb) < 6:
            return 0.0
        ba = {ca[i : i + 2] for i in range(len(ca) - 1)}
        bb = {cb[i : i + 2] for i in range(len(cb) - 1)}
        if not ba or not bb:
            return 0.0
        return len(ba & bb) / float(min(len(ba), len(bb)))
    wa = {w for w in a_clean.split() if len(w) >= 3 and w not in _ECHO_STOPWORDS}
    wb = {w for w in b_clean.split() if len(w) >= 3 and w not in _ECHO_STOPWORDS}
    if min(len(wa), len(wb)) < 4:
        return 0.0
    return len(wa & wb) / float(min(len(wa), len(wb)))


def _collect_flowchart_node_labels(chart: Dict[str, Any]) -> List[Tuple[str, str]]:
    """Extract (subpath, label) pairs from flowchart specs for anti-generic-node checks."""
    out: List[Tuple[str, str]] = []
    ctype = chart.get("type")
    if ctype == "research_roadmap_flow":
        for ti, tr in enumerate(chart.get("upstream_tracks") or [], start=1):
            for si, st in enumerate(tr.get("steps") or [], start=1):
                txt = st.get("text", "") if isinstance(st, dict) else str(st)
                out.append((f"upstream_tracks[{ti}].steps[{si}]", txt))
        if isinstance(chart.get("central_hub"), dict):
            out.append(("central_hub.label", str(chart["central_hub"].get("label", ""))))
        if isinstance(chart.get("downstream"), dict):
            for di, st in enumerate(chart["downstream"].get("steps") or [], start=1):
                txt = st.get("text", "") if isinstance(st, dict) else str(st)
                out.append((f"downstream.steps[{di}]", txt))
        if isinstance(chart.get("right_ladder"), dict):
            for ri, st in enumerate(chart["right_ladder"].get("steps") or [], start=1):
                txt = st.get("title", "") if isinstance(st, dict) else str(st)
                out.append((f"right_ladder.steps[{ri}]", txt))
    elif ctype == "mechanism_architecture_flow":
        for zi, z in enumerate(chart.get("zones") or [], start=1):
            for si, st in enumerate(z.get("stages") or [], start=1):
                kind = st.get("kind")
                if kind == "chain":
                    for ii, it in enumerate(st.get("items") or [], start=1):
                        out.append((f"zones[{zi}].stages[{si}].items[{ii}]", str(it)))
                elif kind == "parallel":
                    for ii, it in enumerate(st.get("items") or [], start=1):
                        txt = it.get("title", "") if isinstance(it, dict) else str(it)
                        out.append((f"zones[{zi}].stages[{si}].items[{ii}]", txt))
    elif ctype == "causal_loop_diagram":
        for ni, nd in enumerate(chart.get("nodes") or [], start=1):
            out.append((f"nodes[{ni}].label", str(nd.get("label", ""))))
    return out


# Generic vague figure/table titles banned by ABS 4* (abs4-management-audit Part 2.2.2)
GENERIC_CAPTION_RE = re.compile(
    r"^(?:(?:Table|Figure|Fig\.?)\s*\d+[:.\s]*)?"
    r"(?:Descriptive\s+Statistics|Main\s+Regression\s+Results|Regression\s+Results|"
    r"Robustness\s+Checks|Additional\s+Analyses|Event\s+Study\s+Plot|Moderation\s+Effect|"
    r"Sensitivity\s+Plot|Coding\s+Tree)\.?$",
    re.I,
)

# APA parenthetical multi-citation remover so ONLY prose semicolons are flagged
APA_PAREN_CITE_RE = re.compile(r"\([^)]*\b(?:19|20)\d{2}[a-z]?\s*;[^)]*\)")

# Declarative sentence starter signals forbidden inside nominal phrases
PHRASE_SENTENCE_START_RE = re.compile(
    r"^(?:We|Our|This\s+(?:Paper|Study|Slide|Work|Method|Model)|The\s+Results?)\s+"
    r"(?:Show|Find|Estimate|Propose|Introduce|Demonstrate|Examine|Explore|Analyze|Suggest|Indicate|Are|Is|Was|Were)\b",
    re.I,
)


@dataclass
class TextFinding:
    severity: str   # "ERROR" or "WARN"
    code: str       # e.g., "R06-PHRASE-CASE", "R06-L1-TELL", "R06-L2.1"
    location: str
    message: str
    excerpt: str = ""
    suggestion: str = ""


@dataclass
class TextAuditReport:
    mode: str
    findings: List[TextFinding] = field(default_factory=list)
    stats: Dict[str, int] = field(default_factory=dict)

    @property
    def error_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "ERROR")

    @property
    def warn_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == "WARN")

    @property
    def passed(self) -> bool:
        return self.error_count == 0


def _strip_outer_punct(token: str) -> str:
    return token.strip("()[]{}<>\"'“”‘’:,;!?*&+#~`·•▸▪–—|")


def _is_cjk_char(ch: str) -> bool:
    return "\u4e00" <= ch <= "\u9fff"


def _has_cjk(text: str) -> bool:
    return any(_is_cjk_char(ch) for ch in text)


def auto_capitalize_phrase(text: str) -> str:
    """Convert an English or bilingual phrase to Strict Every-Word Capitalization."""
    def cap_segment(seg: str) -> str:
        core = _strip_outer_punct(seg)
        if not core:
            return seg
        if core in PHRASE_LOWERCASE_WHITELIST:
            return seg
        # Preserve pure numbers/variables like p<0.01, t=0, or numeric decades/ordinals like 20s, 1990s, 1st, 2nd
        if re.match(r"^[a-z]\s*[<=>]", core) or re.match(r"^\d+(?:s|st|nd|rd|th)$", core, re.I):
            return seg
        # Find first alphabetic ASCII char
        for idx, ch in enumerate(seg):
            if "a" <= ch <= "z":
                return seg[:idx] + ch.upper() + seg[idx + 1 :]
            if "A" <= ch <= "Z":
                return seg
        return seg

    out_words: List[str] = []
    for word in text.split():
        # Preserve emails and URLs verbatim (never capitalize l.chen@sample-univ.edu or https://...)
        if "@" in word or "://" in word:
            out_words.append(word)
            continue
        # Handle hyphenated or slash-joined compounds
        if "-" in word and _strip_outer_punct(word) not in PHRASE_LOWERCASE_WHITELIST:
            parts = [cap_segment(p) for p in word.split("-")]
            out_words.append("-".join(parts))
        elif "/" in word:
            parts = [cap_segment(p) for p in word.split("/")]
            out_words.append("/".join(parts))
        else:
            out_words.append(cap_segment(word))
    return " ".join(out_words).rstrip(".。")


def check_phrase_capitalization(text: str) -> List[str]:
    """
    Verify Strict Every-Word Initial Capitalization on all alphabetic English words.
    Returns list of offending tokens.
    """
    offending: List[str] = []
    # Split on whitespace and CJK punctuation so embedded Latin tokens like '（p < 0.01）' tokenize cleanly
    tokens = re.split(r"[\s（）【】「」『』《》、，：；｜]+", text)
    for raw_word in tokens:
        cleaned_full = _strip_outer_punct(raw_word)
        if not cleaned_full or cleaned_full in PHRASE_LOWERCASE_WHITELIST:
            continue
        # Skip mathematical expressions like p<0.01, n=142, t=-2, y_it, x_i
        if re.match(r"^[a-zA-Z](?:_[a-zA-Z0-9]+)?\s*[<=>±]\s*[-+]?\d", cleaned_full):
            continue
        if re.match(r"^[a-z]_[a-z0-9]+$", cleaned_full):
            continue
        if re.match(r"^(?:https?://|doi:|arXiv:|www\.)", cleaned_full, re.I):
            continue
        if "@" in cleaned_full:
            continue

        # Split compound hyphen/slash segments unless whole token whitelisted
        segments = re.split(r"[-/]", raw_word)
        for seg in segments:
            core = _strip_outer_punct(seg)
            if not core:
                continue
            if core in PHRASE_LOWERCASE_WHITELIST or core.rstrip(".") in PHRASE_LOWERCASE_WHITELIST:
                continue
            # Ignore contractions/possessives trailing after apostrophe only if starts with ASCII letter
            if re.match(r"^\d+(?:st|nd|rd|th|s|k|m|b|x|pp|bps|ms|km)?$", core, re.I):
                continue
            if re.match(r"^[a-z]\s*[<=>]", core):
                continue
            # Check first ASCII alphabetic letter in segment
            first_alpha = next((ch for ch in core if ch.isascii() and ch.isalpha()), None)
            if first_alpha is not None and first_alpha.islower():
                # Allow trailing unit/abbreviation attached to a digit like "12px" or "4a"
                idx = core.index(first_alpha)
                if idx > 0 and core[idx - 1].isdigit():
                    continue
                offending.append(core)
    return offending


def scan_humanizer_tells(
    text: str,
    location: str,
    mode: str = "paper_seminar",
    is_bullet: bool = True,
) -> List[TextFinding]:
    """Run Layers 1-2 & Layer 4 academic-humanizer checks on a text span."""
    findings: List[TextFinding] = []
    if not text or not text.strip():
        return findings

    # Emoji check
    if EMOJI_RE.search(text):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R02-EMOJI",
                location=location,
                message="Emoji or decorative pictograph detected; strictly banned in academic editorial slides.",
                excerpt=text[:120],
            )
        )

    # Meta-Production / Design-Note Leakage check (never render PPT production notes onto slides!)
    m_meta = META_PRODUCTION_LEAK_RE.search(text)
    if m_meta:
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-META-LEAK",
                location=location,
                message=(
                    f"PPT design/production meta-note ('{m_meta.group(0)}') leaked onto slide content or footer. "
                    "Keep ONLY genuine domain content and real data sources on slides; move design notes to `narrative_brief` or `speaker_notes`."
                ),
                excerpt=text[:120],
            )
        )

    # ST-06 Clean Punctuation 1: Em-dashes, double-hyphens, en-dashes, and spaced hyphens
    if DASH_CRUTCH_RE.search(text):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-DASH",
                location=location,
                message="Dash crutch ('—', '--', '–', or ' - ') detected in prose; use plain periods, commas, or explicit words (abs4-management-audit ST-06).",
                excerpt=text[:120],
            )
        )

    # ST-06 Clean Punctuation 2: Arrows in prose ('->', '→', etc.)
    if ARROW_PROSE_RE.search(text):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-ARROW",
                location=location,
                message="Arrow symbol ('->' / '→') detected in prose; express sequences or causal steps in plain academic wording (abs4-management-audit ST-06).",
                excerpt=text[:120],
            )
        )

    # ST-06 Clean Punctuation 3: Slashes in prose (excluding numeric folios, URLs, dY/dX, and unit rates)
    slash_check = ALLOWED_SLASH_TOKENS.sub("", text)
    if PROSE_SLASH_RE.search(slash_check):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-SLASH",
                location=location,
                message="Prose slash ('/' or '／') detected; replace word/word slashes with 'and', 'or', 'versus', or crisp wording (abs4-management-audit ST-06).",
                excerpt=text[:120],
            )
        )

    # ST-06 Clean Punctuation 4: Mid-sentence explanatory/theatrical colons in bullet prose
    if is_bullet:
        colon_check = PROSE_COLON_ALLOW_RE.sub("", text)
        colon_check = ZH_COLON_ALLOW_RE.sub("", colon_check)
        if ":" in colon_check or "：" in colon_check:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-PROSE-COLON",
                    location=location,
                    message="Explanatory prose colon (':' or '：') detected inside sentence body; use plain clauses or Beamer `lead_in` field instead (abs4-management-audit ST-06).",
                    excerpt=text[:120],
                )
            )

    # Leading-zero retention check (always 0.04, never .04)
    m_lz = OMITTED_LEADING_ZERO_RE.search(text)
    if m_lz:
        bad_dec = m_lz.group(0)
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-LEADING-ZERO",
                location=location,
                message=f"Omitted leading zero in decimal '{bad_dec}'; always write '0{bad_dec}' (e.g., 0.04, -0.04, p < 0.01).",
                excerpt=text[:120],
                suggestion=OMITTED_LEADING_ZERO_RE.sub(lambda m: f"0{m.group(0)}", text),
            )
        )

    # Zero prose semicolons (aligned with abs4-management-audit Principle #6; preserves APA parenthetical citations)
    stripped_cites = APA_PAREN_CITE_RE.sub("", text)
    if ";" in stripped_cites or "；" in stripped_cites:
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-SEMICOLON",
                location=location,
                message="Prose semicolon (';' or '；') detected outside APA parenthetical citations. Split into concise sentences ending with periods (abs4-management-audit convention).",
                excerpt=text[:140],
            )
        )

    # Academic Neutrality: Ban consulting/tech/hype metaphors (EN + ZH)
    for pat, msg in EN_METAPHOR_PATTERNS:
        m = re.search(pat, text, flags=re.I)
        if m:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-METAPHOR",
                    location=location,
                    message=f"{msg} Match: '{m.group(0)}'.",
                    excerpt=text[:120],
                )
            )
    for pat, msg in ZH_METAPHOR_PATTERNS:
        m = re.search(pat, text)
        if m:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-METAPHOR",
                    location=location,
                    message=f"{msg} Match: '{m.group(0)}'.",
                    excerpt=text[:120],
                )
            )

    # Layer 1 English AI tells
    for pat in EN_LAYER1_LEXICON:
        m = re.search(pat, text, flags=re.I)
        if m:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-L1-TELL",
                    location=location,
                    message=f"Layer 1 AI tell detected: '{m.group(0)}'. Replace with concrete academic phrasing.",
                    excerpt=text[:120],
                )
            )

    # Layer 1 Chinese AI tells
    for pat in ZH_LAYER1_LEXICON:
        m = re.search(pat, text)
        if m:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-L1-ZH-TELL",
                    location=location,
                    message=f"Chinese AI-slop phrase detected: '{m.group(0)}'. Replace with factual academic wording.",
                    excerpt=text[:120],
                )
            )

    # Layer 2 Common academic AI tells
    for pat, code, msg in EN_LAYER2_COMMON:
        m = re.search(pat, text, flags=re.I)
        if m:
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code=f"R06-{code}",
                    location=location,
                    message=f"{msg} Match: '{m.group(0)}'.",
                    excerpt=text[:120],
                )
            )

    # Layer 2 Paper-only tells (relaxed in grant_proposal mode per Layer 6)
    if mode == "paper_seminar":
        for pat, code, msg in EN_LAYER2_PAPER_ONLY:
            m = re.search(pat, text, flags=re.I)
            if m:
                findings.append(
                    TextFinding(
                        severity="ERROR",
                        code=f"R06-{code}",
                        location=location,
                        message=f"{msg} Match: '{m.group(0)}'.",
                        excerpt=text[:120],
                    )
                )

    # Layer 2.1 / Layer 4: Unquantified "significantly" or "显著"
    if re.search(r"\bsignificantly\b", text, flags=re.I) or "显著" in text:
        if not EVIDENCE_TOKEN_RE.search(text):
            findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R06-L4-UNBACKED-SIG",
                    location=location,
                    message="'significantly' / '显著' used without a statistical test, p-value, magnitude, or table/figure pointer.",
                    excerpt=text[:120],
                )
            )

    # Layer 2.11: Clause-stacked / overlong bullet sentences
    if is_bullet:
        if _has_cjk(text):
            zh_len = len(re.sub(r"\s+", "", text))
            if zh_len > 62:
                findings.append(
                    TextFinding(
                        severity="WARN",
                        code="R06-L2.11-LEN",
                        location=location,
                        message=f"Chinese bullet is long ({zh_len} chars > 62); split into Level-1 claim + Level-2 evidence sub-bullet.",
                        excerpt=text[:120],
                    )
                )
        else:
            words = text.split()
            sub_clauses = len(re.findall(r",\s*(?:which|while|whereas|with|where|thereby|thus)\b", text, flags=re.I))
            if len(words) > 34 or sub_clauses >= 3:
                findings.append(
                    TextFinding(
                        severity="ERROR" if len(words) > 40 or sub_clauses >= 3 else "WARN",
                        code="R06-L2.11-CLAUSE",
                        location=location,
                        message=f"Clause-stacked or overlong sentence ({len(words)} words, {sub_clauses} subordinate clauses); split into Beamer L1 + L2.",
                        excerpt=text[:140],
                    )
                )

    return findings


def audit_phrase(text: str, location: str, mode: str = "paper_seminar") -> List[TextFinding]:
    """Validate Form A: Nominal Phrase with Strict Every-Word Capitalization."""
    findings: List[TextFinding] = []
    if not text or not text.strip():
        return findings
    s = text.strip()

    # Check humanizer tells
    findings.extend(scan_humanizer_tells(s, location, mode=mode, is_bullet=False))

    # Phrases must not end with terminal sentence period (allow "et al." or "U.S." or "Fig. 1")
    if s.endswith("。") or (s.endswith(".") and not re.search(r"(?:et\s+al\.|[A-Z]\.|\bFig\.|\bEq\.|\bNo\.|\bvs\.)$", s)):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-PHRASE-PERIOD",
                location=location,
                message="Phrase ends with a sentence period. Remove trailing period or convert to a Beamer bullet long sentence.",
                excerpt=s,
                suggestion=s.rstrip(".。"),
            )
        )

    # Check if someone accidentally put a full declarative sentence into a phrase slot
    if PHRASE_SENTENCE_START_RE.search(s) or (not _has_cjk(s) and len(s.split()) > 16):
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-PHRASE-IS-SENTENCE",
                location=location,
                message="Phrase slot contains a full declarative sentence or >16 words. Use a concise Every-Word-Capitalized nominal phrase, or move long sentences into Beamer bullets.",
                excerpt=s[:120],
            )
        )

    # Strict Every-Word Capitalization check
    bad_words = check_phrase_capitalization(s)
    if bad_words:
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-PHRASE-CASE",
                location=location,
                message=f"Phrase violates Strict Every-Word Capitalization; non-capitalized word(s): {bad_words}.",
                excerpt=s,
                suggestion=auto_capitalize_phrase(s),
            )
        )
    return findings


def audit_beamer_bullets(
    bullets: Sequence[Any],
    location: str,
    mode: str = "paper_seminar",
) -> List[TextFinding]:
    """Validate Form B: LaTeX Beamer bulleted long sentences (max 2 levels)."""
    findings: List[TextFinding] = []
    if not bullets:
        return findings

    prev_stacked = False
    has_phrase_style = False
    has_sentence_style = False

    for idx, item in enumerate(bullets, start=1):
        item_loc = f"{location}.bullet[{idx}]"
        if isinstance(item, str):
            lead_in = ""
            body = item.strip()
            sub_bullets: List[Any] = []
            allow_phrase = False
        elif isinstance(item, dict):
            lead_in = (item.get("lead_in") or "").strip()
            body = (item.get("text") or "").strip()
            sub_bullets = item.get("sub_bullets") or []
            allow_phrase = bool(item.get("is_phrase", False))
        else:
            findings.append(
                TextFinding("ERROR", "R06-SCHEMA", item_loc, f"Invalid bullet entry type: {type(item).__name__}")
            )
            continue

        if lead_in:
            findings.extend(audit_phrase(lead_in.rstrip(":"), f"{item_loc}.lead_in", mode=mode))

        if allow_phrase:
            has_phrase_style = True
            findings.extend(audit_phrase(body, item_loc, mode=mode))
        else:
            has_sentence_style = True
            findings.extend(scan_humanizer_tells(body, item_loc, mode=mode, is_bullet=True))
            # Check terminal punctuation for long academic sentences
            if body and not re.search(r"[.。?？!]$", body):
                # Allow if it's purely a concise capitalized phrase? No — flag mixing/missing period!
                findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-BEAMER-PUNCT",
                        location=item_loc,
                        message="Beamer long-sentence bullet must end with terminal punctuation ('.' or '。'); if intended as a nominal phrase, tag `is_phrase: true` and capitalize every word.",
                        excerpt=body[:120],
                    )
                )
            # Check stacked connectives across consecutive bullets (Layer 2.6)
            is_stacked = bool(STACKED_CONNECTIVE_RE.search(body))
            if is_stacked and prev_stacked:
                findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-L2.6-CONNECTIVE",
                        location=item_loc,
                        message="Consecutive bullets open with stacked transition adverbs (Moreover/Furthermore/Additionally). Remove filler connectives.",
                        excerpt=body[:120],
                    )
                )
            prev_stacked = is_stacked

        # Validate Level 2 sub-bullets
        if len(sub_bullets) > 3:
            findings.append(
                TextFinding(
                    severity="WARN",
                    code="R06-BEAMER-DEPTH",
                    location=item_loc,
                    message=f"{len(sub_bullets)} Level-2 sub-bullets under one parent; keep <= 2 for slide scannability.",
                )
            )
        for s_idx, sub in enumerate(sub_bullets, start=1):
            sub_loc = f"{item_loc}.sub[{s_idx}]"
            if isinstance(sub, dict):
                if sub.get("sub_bullets"):
                    findings.append(
                        TextFinding(
                            severity="ERROR",
                            code="R06-BEAMER-NESTING",
                            location=sub_loc,
                            message="Beamer bullet hierarchy exceeds 2 levels (Level 3 forbidden on slides).",
                        )
                    )
                sub_lead = (sub.get("lead_in") or "").strip()
                sub_text = (sub.get("text") or "").strip()
                if sub_lead:
                    findings.extend(audit_phrase(sub_lead.rstrip(":"), f"{sub_loc}.lead_in", mode=mode))
            else:
                sub_text = str(sub).strip()
            findings.extend(scan_humanizer_tells(sub_text, sub_loc, mode=mode, is_bullet=True))
            if sub_text and not re.search(r"[.。?？!]$", sub_text):
                findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-BEAMER-PUNCT",
                        location=sub_loc,
                        message="Beamer Level-2 sentence must end with terminal punctuation ('.' or '。').",
                        excerpt=sub_text[:120],
                    )
                )

    if has_phrase_style and has_sentence_style:
        findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-MIXED-LIST",
                location=location,
                message="Mixed nominal phrases and full sentences in the same list. Use either pure Every-Word-Capitalized phrases OR pure Beamer long sentences.",
            )
        )

    return findings


def audit_deck_spec(deck: Dict[str, Any], mode_override: str | None = None) -> TextAuditReport:
    """Audit an entire deck.json structure for Rule 06 compliance."""
    mode = mode_override or deck.get("mode", "paper_seminar")
    report = TextAuditReport(mode=mode)
    slides = deck.get("slides", [])
    novel_count_total = 0
    phrase_count = 0
    bullet_count = 0

    def check_phrase_field(val: Any, loc: str) -> None:
        nonlocal phrase_count
        if isinstance(val, str) and val.strip():
            phrase_count += 1
            report.findings.extend(audit_phrase(val, loc, mode=mode))

    def check_bullets_field(val: Any, loc: str) -> None:
        nonlocal bullet_count, novel_count_total
        if isinstance(val, list) and val:
            bullet_count += len(val)
            report.findings.extend(audit_beamer_bullets(val, loc, mode=mode))
            for item in val:
                txt = item if isinstance(item, str) else f"{item.get('lead_in', '')} {item.get('text', '')}"
                novel_count_total += len(re.findall(r"\bnovel\b", txt, flags=re.I))

    for i, slide in enumerate(slides, start=1):
        sloc = f"slide[{i}:{slide.get('layout', 'unknown')}]"

        # Ban unbulleted prose paragraphs anywhere in deck spec
        for bad_key in ("paragraph", "paragraphs", "body_text", "narrative", "summary_banner"):
            if slide.get(bad_key):
                report.findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-PROSE-PARAGRAPH",
                        location=f"{sloc}.{bad_key}",
                        message=f"Bare prose field '{bad_key}' is forbidden. Convert long sentences to LaTeX Beamer `bullets` or nominal `phrase` slots.",
                    )
                )

        # Phrase slots common across layouts
        for pkey in (
            "kicker",
            "title",
            "subtitle",
            "meta_phrase",
            "left_title",
            "left_subtitle",
            "mid_title",
            "right_title",
            "right_subtitle",
            "matrix_title",
            "left_top_title",
            "left_bottom_title",
            "right_top_title",
            "right_bottom_title",
            "x_axis_label",
            "y_axis_label",
            "figure_caption",
            "equation_label",
        ):
            check_phrase_field(slide.get(pkey), f"{sloc}.{pkey}")

        # Phrase lists
        for plkey in ("phrase_items", "meta_phrases"):
            if isinstance(slide.get(plkey), list):
                for idx, p in enumerate(slide[plkey], start=1):
                    check_phrase_field(p, f"{sloc}.{plkey}[{idx}]")

        # Beamer bullet slots
        for bkey in (
            "bullets",
            "lead_bullets",
            "left_bullets",
            "right_bullets",
            "left_bottom_bullets",
            "right_bottom_bullets",
            "takeaways",
            "assumptions",
            "notation_bullets",
            "scope_bullets",
        ):
            check_bullets_field(slide.get(bkey), f"{sloc}.{bkey}")

        # Hairline-anchored conclusion takeaway sentence (research_report_synthesis / team_platform_grid)
        if isinstance(slide.get("bottom_takeaway"), str) and slide["bottom_takeaway"].strip():
            bt = slide["bottom_takeaway"].strip()
            report.findings.extend(scan_humanizer_tells(bt, f"{sloc}.bottom_takeaway", mode=mode, is_bullet=True))
            if not re.search(r"[.。?？!]$", bt):
                report.findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-BEAMER-PUNCT",
                        location=f"{sloc}.bottom_takeaway",
                        message="Conclusion takeaway sentence must end with terminal punctuation ('.' or '。').",
                        excerpt=bt[:120],
                    )
                )
            # Deep anti-AI-thinking check: block Title/Lead-to-Conclusion Echo Chamber
            title_txt = str(slide.get("title") or "").strip()
            if title_txt and _semantic_echo_ratio(title_txt, bt) >= 0.78:
                report.findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-ECHO-CHAMBER",
                        location=f"{sloc}.bottom_takeaway",
                        message="Bottom takeaway merely echoes the slide title instead of advancing the argument ('So what?' / next-slide transition). See references/narrative_and_redesign_guide.md.",
                        excerpt=bt[:120],
                    )
                )
            else:
                for lb_idx, lb in enumerate(slide.get("lead_bullets") or [], start=1):
                    lb_txt = lb if isinstance(lb, str) else f"{lb.get('lead_in', '')} {lb.get('text', '')}"
                    if _semantic_echo_ratio(lb_txt, bt) >= 0.78:
                        report.findings.append(
                            TextFinding(
                                severity="ERROR",
                                code="R06-ECHO-CHAMBER",
                                location=f"{sloc}.bottom_takeaway",
                                message=f"Bottom takeaway parrots lead_bullets[{lb_idx}] instead of synthesizing the visual evidence into a higher-level implication.",
                                excerpt=bt[:120],
                            )
                        )
                        break

        # Open team & research platform grid fields (team_platform_grid)
        for m_idx, mem in enumerate(slide.get("members") or [], start=1):
            mloc = f"{sloc}.members[{m_idx}]"
            check_phrase_field(mem.get("name"), f"{mloc}.name")
            check_phrase_field(mem.get("role"), f"{mloc}.role")
            check_phrase_field(mem.get("affiliation"), f"{mloc}.affiliation")
            if mem.get("bullets"):
                check_bullets_field(mem["bullets"], f"{mloc}.bullets")
        for p_idx, plat in enumerate(slide.get("platforms") or [], start=1):
            ploc = f"{sloc}.platforms[{p_idx}]"
            check_phrase_field(plat.get("title"), f"{ploc}.title")
            if plat.get("detail"):
                report.findings.extend(
                    scan_humanizer_tells(str(plat["detail"]), f"{ploc}.detail", mode=mode, is_bullet=False)
                )

        # Compound visual micro-blocks (table_chart_diagnosis, curve_minibar_dashboard, regression_visual_split)
        for d_idx, dblk in enumerate(slide.get("diagnosis_blocks") or [], start=1):
            dloc = f"{sloc}.diagnosis_blocks[{d_idx}]"
            if dblk.get("tag"):
                check_phrase_field(dblk["tag"], f"{dloc}.tag")
            if dblk.get("text"):
                report.findings.extend(scan_humanizer_tells(str(dblk["text"]), f"{dloc}.text", mode=mode, is_bullet=False))
        for t_idx, tblk in enumerate(slide.get("takeaway_blocks") or [], start=1):
            tloc = f"{sloc}.takeaway_blocks[{t_idx}]"
            if tblk.get("title"):
                check_phrase_field(tblk["title"], f"{tloc}.title")
            if tblk.get("text"):
                report.findings.extend(scan_humanizer_tells(str(tblk["text"]), f"{tloc}.text", mode=mode, is_bullet=False))
        for m_idx, lm in enumerate(slide.get("left_metrics") or [], start=1):
            mloc = f"{sloc}.left_metrics[{m_idx}]"
            check_phrase_field(lm.get("label"), f"{mloc}.label")
            if lm.get("note"):
                report.findings.extend(scan_humanizer_tells(str(lm["note"]), f"{mloc}.note", mode=mode, is_bullet=False))
        for bm_idx, bm in enumerate(slide.get("bottom_metrics") or [], start=1):
            bmloc = f"{sloc}.bottom_metrics[{bm_idx}]"
            check_phrase_field(bm.get("label"), f"{bmloc}.label")
            if bm.get("note"):
                report.findings.extend(scan_humanizer_tells(str(bm["note"]), f"{bmloc}.note", mode=mode, is_bullet=False))

        # Horizontal ledger rows
        for r_idx, row in enumerate(slide.get("rows") or [], start=1):
            rloc = f"{sloc}.rows[{r_idx}]"
            check_phrase_field(row.get("label"), f"{rloc}.label")
            if row.get("bullets"):
                check_bullets_field(row["bullets"], f"{rloc}.bullets")
            elif row.get("text"):
                # Single Beamer sentence inside ledger row
                check_bullets_field([{"text": row["text"]}], f"{rloc}.text")

        # KPI metrics — ban AI dashboard 3+ stacked big-number stat dumps (except kpi_architecture_split linked to layers)
        metrics_list = slide.get("metrics") or []
        is_kpi_arch = slide.get("layout") == "kpi_architecture_split" and bool(slide.get("layers"))
        if len(metrics_list) >= 3 and not is_kpi_arch:
            report.findings.append(
                TextFinding(
                    severity="ERROR",
                    code="R02-AI-KPI-STACK",
                    location=f"{sloc}.metrics",
                    message=(
                        f"Stacking {len(metrics_list)} oversized KPI numbers on one slide is an AI dashboard cliche. "
                        "Keep <= 2 focal figures (ideally 1) or embed quantitative anchors inside Beamer bullets or a Booktabs table."
                    ),
                )
            )
        for m_idx, metric in enumerate(metrics_list, start=1):
            mloc = f"{sloc}.metrics[{m_idx}]"
            check_phrase_field(metric.get("label"), f"{mloc}.label")
            if metric.get("note"):
                check_phrase_field(metric["note"], f"{mloc}.note")

        for sm_idx, sm in enumerate(slide.get("sidebar_metrics") or [], start=1):
            smloc = f"{sloc}.sidebar_metrics[{sm_idx}]"
            check_phrase_field(sm.get("label"), f"{smloc}.label")
            if sm.get("note"):
                report.findings.extend(scan_humanizer_tells(str(sm["note"]), f"{smloc}.note", mode=mode, is_bullet=False))

        # Matrix quadrants
        for q_idx, quad in enumerate(slide.get("quadrants") or [], start=1):
            qloc = f"{sloc}.quadrants[{q_idx}]"
            check_phrase_field(quad.get("title"), f"{qloc}.title")
            if quad.get("bullets"):
                check_bullets_field(quad["bullets"], f"{qloc}.bullets")
            elif quad.get("text"):
                check_bullets_field([{"text": quad["text"]}], f"{qloc}.text")

        # Timeline milestones
        for t_idx, step in enumerate(slide.get("milestones") or [], start=1):
            tloc = f"{sloc}.milestones[{t_idx}]"
            check_phrase_field(step.get("period"), f"{tloc}.period")
            check_phrase_field(step.get("title"), f"{tloc}.title")
            if step.get("bullets"):
                check_bullets_field(step["bullets"], f"{tloc}.bullets")
            elif step.get("text"):
                check_bullets_field([{"text": step["text"]}], f"{tloc}.text")

        # Booktabs tables (primary + strategy_evidence_split compact sub-tables)
        for tkey in ("table", "left_top_table", "left_bottom_table", "right_top_table"):
            table = slide.get(tkey)
            if isinstance(table, dict):
                for h_idx, h in enumerate(table.get("headers") or [], start=1):
                    if isinstance(h, str) and any(ch.isalpha() for ch in h):
                        check_phrase_field(h, f"{sloc}.{tkey}.headers[{h_idx}]")
                for r_idx, row_vals in enumerate(table.get("rows") or [], start=1):
                    for c_idx, cell_val in enumerate(row_vals or [], start=1):
                        sval = str(cell_val)
                        m_lz = OMITTED_LEADING_ZERO_RE.search(sval)
                        if m_lz:
                            report.findings.append(
                                TextFinding(
                                    severity="ERROR",
                                    code="R06-LEADING-ZERO",
                                    location=f"{sloc}.{tkey}.rows[{r_idx}][{c_idx}]",
                                    message=f"Table cell omits leading zero ('{m_lz.group(0)}'); write '0{m_lz.group(0)}'.",
                                    excerpt=sval,
                                    suggestion=OMITTED_LEADING_ZERO_RE.sub(lambda m: f"0{m.group(0)}", sval),
                                )
                            )
                if table.get("note"):
                    report.findings.extend(
                        scan_humanizer_tells(table["note"], f"{sloc}.{tkey}.note", mode=mode, is_bullet=False)
                    )

        # Consulting strategy matrix fields (executive_matrix_summary & swimlane_strategy_matrix)
        for c_idx, col_item in enumerate(slide.get("top_columns") or [], start=1):
            check_phrase_field(col_item.get("title"), f"{sloc}.top_columns[{c_idx}].title")
            check_bullets_field(col_item.get("bullets"), f"{sloc}.top_columns[{c_idx}].bullets")
        for p_idx, pil in enumerate(slide.get("pillars") or [], start=1):
            check_phrase_field(pil.get("title"), f"{sloc}.pillars[{p_idx}].title")
            if pil.get("text"):
                check_bullets_field([{"text": pil["text"]}], f"{sloc}.pillars[{p_idx}].text")
        if isinstance(slide.get("foundation"), dict):
            fnd = slide["foundation"]
            check_phrase_field(fnd.get("title"), f"{sloc}.foundation.title")
            if fnd.get("bullets"):
                check_bullets_field(fnd["bullets"], f"{sloc}.foundation.bullets")
            elif fnd.get("text"):
                check_bullets_field([{"text": fnd["text"]}], f"{sloc}.foundation.text")
        for s_idx, lane in enumerate(slide.get("swimlanes") or [], start=1):
            check_phrase_field(lane.get("title"), f"{sloc}.swimlanes[{s_idx}].title")
            if lane.get("kicker"):
                check_phrase_field(lane["kicker"], f"{sloc}.swimlanes[{s_idx}].kicker")
            check_bullets_field(lane.get("bullets"), f"{sloc}.swimlanes[{s_idx}].bullets")

        # PM diagram fields (Gantt, WBS, CPM, RACI, Stage-Gate)
        for p_idx, task in enumerate(slide.get("tasks") or [], start=1):
            check_phrase_field(task.get("name"), f"{sloc}.tasks[{p_idx}].name")
            if task.get("phase"):
                check_phrase_field(task.get("phase"), f"{sloc}.tasks[{p_idx}].phase")
        for n_idx, node in enumerate(slide.get("work_packages") or [], start=1):
            check_phrase_field(node.get("title"), f"{sloc}.work_packages[{n_idx}].title")
            for ch_idx, child in enumerate(node.get("deliverables") or [], start=1):
                if isinstance(child, str):
                    check_phrase_field(child, f"{sloc}.work_packages[{n_idx}].deliverables[{ch_idx}]")
        for a_idx, act in enumerate(slide.get("activities") or [], start=1):
            check_phrase_field(act.get("name"), f"{sloc}.activities[{a_idx}].name")
            if act.get("timing"):
                report.findings.extend(
                    scan_humanizer_tells(str(act["timing"]), f"{sloc}.activities[{a_idx}].timing", mode=mode, is_bullet=False)
                )
        for g_idx, stage in enumerate(slide.get("stages") or [], start=1):
            check_phrase_field(stage.get("title"), f"{sloc}.stages[{g_idx}].title")
            if stage.get("gate_label"):
                check_phrase_field(stage.get("gate_label"), f"{sloc}.stages[{g_idx}].gate_label")
            if stage.get("bullets"):
                check_bullets_field(stage["bullets"], f"{sloc}.stages[{g_idx}].bullets")

        # Multi-panel charts, small multiples & KPI-architecture layers
        for p_idx, panel in enumerate(slide.get("panels") or [], start=1):
            ploc = f"{sloc}.panels[{p_idx}]"
            check_phrase_field(panel.get("title"), f"{ploc}.title")
            if panel.get("bullets"):
                check_bullets_field(panel["bullets"], f"{ploc}.bullets")
            if isinstance(panel.get("chart_spec"), dict):
                for ck in ("title", "xlabel", "ylabel", "cutoff_label"):
                    if panel["chart_spec"].get(ck):
                        check_phrase_field(panel["chart_spec"][ck], f"{ploc}.chart_spec.{ck}")

        for l_idx, layer in enumerate(slide.get("layers") or [], start=1):
            lloc = f"{sloc}.layers[{l_idx}]"
            check_phrase_field(layer.get("title"), f"{lloc}.title")
            if layer.get("kicker"):
                check_phrase_field(layer["kicker"], f"{lloc}.kicker")
            for b_idx, blk in enumerate(layer.get("blocks") or [], start=1):
                if isinstance(blk, str):
                    check_phrase_field(blk, f"{lloc}.blocks[{b_idx}]")
                elif isinstance(blk, dict):
                    check_phrase_field(blk.get("title"), f"{lloc}.blocks[{b_idx}].title")
                    if blk.get("note"):
                        check_phrase_field(blk["note"], f"{lloc}.blocks[{b_idx}].note")

        # Chart labels & ABS 4* generic caption check
        chart = slide.get("chart_spec")
        if isinstance(chart, dict):
            if chart.get("title") and GENERIC_CAPTION_RE.match(chart["title"].strip()):
                report.findings.append(
                    TextFinding(
                        severity="ERROR",
                        code="R06-GENERIC-CAPTION",
                        location=f"{sloc}.chart_spec.title",
                        message="Generic figure title violates ABS 4* self-contained caption standard; name exact estimator, IV, DV, and reference period.",
                        excerpt=chart["title"],
                    )
                )
            for ck in ("title", "xlabel", "ylabel", "cutoff_label"):
                if chart.get(ck):
                    check_phrase_field(chart[ck], f"{sloc}.chart_spec.{ck}")
            # Deep anti-AI-thinking check: block generic placeholder textbook flowchart nodes
            for n_sub, n_lbl in _collect_flowchart_node_labels(chart):
                norm_n = re.sub(r"[\s:：。.,，\-_]+", " ", n_lbl.strip().lower()).strip()
                norm_n_compact = norm_n.replace(" ", "")
                if norm_n in GENERIC_FLOW_NODE_EXACT or norm_n_compact in GENERIC_FLOW_NODE_EXACT:
                    report.findings.append(
                        TextFinding(
                            severity="ERROR",
                            code="R06-GENERIC-NODE",
                            location=f"{sloc}.chart_spec.{n_sub}",
                            message=f"Flowchart node '{n_lbl}' is an empty generic placeholder; name a concrete domain variable, algorithm mechanism, physical process, or benchmark metric (see references/narrative_and_redesign_guide.md).",
                            excerpt=n_lbl,
                        )
                    )

        # Audit marginalia, implication, bottom_strip, and composed_grid zones
        for mg_idx, mg in enumerate(slide.get("marginalia") or [], start=1):
            mgloc = f"{sloc}.marginalia[{mg_idx}]"
            mg_txt = mg.get("text", "") if isinstance(mg, dict) else str(mg)
            if mg_txt:
                report.findings.extend(scan_humanizer_tells(str(mg_txt), mgloc, mode=mode, is_bullet=False))
        if slide.get("implication"):
            report.findings.extend(scan_humanizer_tells(str(slide["implication"]), f"{sloc}.implication", mode=mode, is_bullet=False))
        b_strip = slide.get("bottom_strip")
        if isinstance(b_strip, dict) and b_strip.get("text"):
            report.findings.extend(scan_humanizer_tells(str(b_strip["text"]), f"{sloc}.bottom_strip.text", mode=mode, is_bullet=False))
        for z_idx, zn in enumerate(slide.get("zones") or [], start=1):
            if not isinstance(zn, dict):
                continue
            zloc = f"{sloc}.zones[{z_idx}]"
            if zn.get("header"):
                check_phrase_field(zn["header"], f"{zloc}.header")
            if zn.get("bullets"):
                check_bullets_field(zn["bullets"], f"{zloc}.bullets")
            if zn.get("text"):
                report.findings.extend(scan_humanizer_tells(str(zn["text"]), f"{zloc}.text", mode=mode, is_bullet=False))
            for zm_idx, zm in enumerate(zn.get("metrics") or [], start=1):
                if isinstance(zm, dict):
                    check_phrase_field(zm.get("label"), f"{zloc}.metrics[{zm_idx}].label")
                    if zm.get("note"):
                        report.findings.extend(scan_humanizer_tells(str(zm["note"]), f"{zloc}.metrics[{zm_idx}].note", mode=mode, is_bullet=False))
            for zmg_idx, zmg in enumerate(zn.get("marginalia") or [], start=1):
                zmg_txt = zmg.get("text", "") if isinstance(zmg, dict) else str(zmg)
                if zmg_txt:
                    report.findings.extend(scan_humanizer_tells(str(zmg_txt), f"{zloc}.marginalia[{zmg_idx}]", mode=mode, is_bullet=False))

        # Audit slide source / Note. footer for AI tells, meta-notes, leading zeros, and prose semicolons
        if slide.get("source"):
            report.findings.extend(
                scan_humanizer_tells(slide["source"], f"{sloc}.source", mode=mode, is_bullet=False)
            )

    # Deck-level "novel" repetition check (Layer 2.4)
    if novel_count_total >= 3:
        report.findings.append(
            TextFinding(
                severity="ERROR",
                code="R06-L2.4-NOVEL",
                location="deck",
                message=f"'novel' appears {novel_count_total} times across the deck (Layer 2.4 novelty padding). Replace with concrete contrast against baselines.",
            )
        )

    report.stats = {
        "slides": len(slides),
        "phrases_checked": phrase_count,
        "bullets_checked": bullet_count,
        "errors": report.error_count,
        "warnings": report.warn_count,
    }
    return report


def format_report(report: TextAuditReport, fmt: str = "text") -> str:
    if fmt == "json":
        return json.dumps(
            {
                "passed": report.passed,
                "mode": report.mode,
                "stats": report.stats,
                "findings": [f.__dict__ for f in report.findings],
            },
            indent=2,
            ensure_ascii=False,
        )

    lines: List[str] = []
    status = "PASS" if report.passed else "FAIL"
    lines.append(
        f"[{status}] Academic Humanizer & Binary Text-Form Audit (mode={report.mode}) | "
        f"slides={report.stats.get('slides', 0)} | phrases={report.stats.get('phrases_checked', 0)} | "
        f"bullets={report.stats.get('bullets_checked', 0)} | errors={report.error_count} | warnings={report.warn_count}"
    )
    for f in report.findings:
        lines.append(f"  [{f.severity}] {f.code} @ {f.location}: {f.message}")
        if f.excerpt:
            lines.append(f"      Text: {f.excerpt}")
        if f.suggestion:
            lines.append(f"      Fix : {f.suggestion}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit academic slide text (Rule 06: Humanizer + Phrase/Beamer format).")
    parser.add_argument("input_path", type=Path, help="Path to deck.json spec")
    parser.add_argument("--mode", choices=["paper_seminar", "grant_proposal"], default=None)
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()

    deck = json.loads(args.input_path.read_text(encoding="utf-8"))
    report = audit_deck_spec(deck, mode_override=args.mode)
    print(format_report(report, fmt=args.format))
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

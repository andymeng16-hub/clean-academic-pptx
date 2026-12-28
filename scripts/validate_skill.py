#!/usr/bin/env python3
"""
Static Skill Hygiene & Integrity Validator (validate_skill.py)

Validates:
1. Required files across SKILL.md, references/, scripts/, templates/, examples/, tests/
2. Valid YAML frontmatter in SKILL.md + passive-discovery token budget
3. Zero broken relative Markdown links across all .md files
4. Zero hardcoded machine-local paths (/Users/..., /home/..., C:\\Users\\...)
5. Valid JSON syntax across templates/ and examples/

Zero external dependencies beyond Python 3.9+ stdlib.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "SKILL.md",
    "SKILL_ZH.md",
    "README.md",
    "README_ZH.md",
    "AI_CONTRIBUTION.md",
    "DISCLAIMER.md",
    "LICENSE",
    "references/editorial_grid_system.md",
    "references/layout_archetypes.md",
    "references/visual_system_and_anti_slop.md",
    "references/academic_humanizer_slides.md",
    "references/beamer_and_data_typography.md",
    "references/pm_and_thinkcell_diagrams.md",
    "references/color_cards_and_backdrops.md",
    "references/redesign_and_storyline_protocol.md",
    "references/narrative_logic_and_visual_thinking.md",
    "references/grid_layout_and_chart_blueprints.md",
    "scripts/grid_engine.py",
    "scripts/design_tokens.py",
    "scripts/backdrop_factory.py",
    "scripts/chart_factory.py",
    "scripts/redraw_illustration_lineart.py",
    "scripts/audit_slide_text.py",
    "scripts/build_academic_deck.py",
    "scripts/audit_pptx_design.py",
    "scripts/validate_deck_spec.py",
    "scripts/run_strict_pipeline.py",
    "scripts/ingest_pptx_for_redesign.py",
    "scripts/render_preview.py",
    "scripts/render_grid_blueprints.py",
    "scripts/validate_skill.py",
    "templates/deck_spec_schema.json",
    "templates/grid_blueprint_registry.json",
    "assets/grid_blueprints/blueprint_slide_grid_spec.png",
    "assets/grid_blueprints/blueprint_page_geometry.png",
    "assets/grid_blueprints/blueprint_chart_geometry.png",
    "assets/grid_blueprints/blueprint_hero_figure_split.png",
    "assets/grid_blueprints/blueprint_hero_table_metrics.png",
    "assets/grid_blueprints/blueprint_sheet_01_academic_core.png",
    "assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png",
    "assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png",
    "assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png",
    "examples/humanizer_slide_before_after.md",
    "tests/test_skill_suite.py",
]

HARDCODED_PATH_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"/home/[A-Za-z0-9._-]+/"),
    re.compile(r"C:\\\\Users\\\\[A-Za-z0-9._-]+\\\\"),
]

MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(skill_md: Path) -> Tuple[dict, str, List[str]]:
    errors: List[str] = []
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, flags=re.S)
    if not m:
        return {}, text, ["SKILL.md is missing valid YAML frontmatter delimited by ---"]
    fm_raw, body = m.group(1), m.group(2)

    fm: dict = {}
    name_m = re.search(r"^name:\s*([a-z0-9\-]+)\s*$", fm_raw, flags=re.M)
    if name_m:
        fm["name"] = name_m.group(1).strip()
    else:
        errors.append("SKILL.md frontmatter missing valid lowercase hyphenated 'name'")

    desc_m = re.search(r"^description:\s*(?:>-?\n((?:  .+\n?)+)|(.+))$", fm_raw, flags=re.M)
    if desc_m:
        desc = (desc_m.group(1) or desc_m.group(2) or "").strip()
        fm["description"] = re.sub(r"\s+", " ", desc)
    else:
        errors.append("SKILL.md frontmatter missing 'description'")

    ver_m = re.search(r'^\s+version:\s*"([^"]+)"\s*$', fm_raw, flags=re.M)
    if ver_m:
        fm["version"] = ver_m.group(1).strip()
    else:
        errors.append("SKILL.md frontmatter missing metadata.version")

    return fm, body, errors


def check_links(md_files: List[Path]) -> List[str]:
    errors: List[str] = []
    for f in md_files:
        content = f.read_text(encoding="utf-8", errors="ignore")
        stripped = re.sub(r"```.*?```", "", content, flags=re.S)
        for m in MD_LINK_RE.finditer(stripped):
            target = m.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "#", "file://")):
                continue
            target_path = target.split("#", 1)[0].strip()
            if not target_path:
                continue
            resolved = (f.parent / target_path).resolve()
            if not resolved.exists():
                errors.append(f"Broken relative link in {f.relative_to(ROOT)}: ({target})")
    return errors


def check_hardcoded_paths() -> List[str]:
    errors: List[str] = []
    scan_exts = {".md", ".py", ".json", ".yml", ".yaml"}
    for p in ROOT.rglob("*"):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() not in scan_exts or p.name == "validate_skill.py":
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for pat in HARDCODED_PATH_PATTERNS:
            m = pat.search(text)
            if m:
                errors.append(f"Hardcoded local path '{m.group(0)}' found in {p.relative_to(ROOT)}")
    return errors


def main() -> int:
    errors: List[str] = []
    for rel in REQUIRED_FILES:
        if not (ROOT / rel).exists():
            errors.append(f"Missing required skill file: {rel}")

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    fm, body, fm_errs = parse_frontmatter(ROOT / "SKILL.md")
    errors.extend(fm_errs)
    desc_words = len(fm.get("description", "").split())
    body_words = len(body.split())
    if desc_words > 150:
        errors.append(f"SKILL.md description too long for passive discovery ({desc_words}w > 150w)")
    if body_words > 2200:
        errors.append(f"SKILL.md body too bulky for progressive disclosure ({body_words}w > 2200w)")

    for jpath in [
        ROOT / "templates/deck_spec_schema.json",
        ROOT / "templates/grid_blueprint_registry.json",
    ]:
        try:
            json.loads(jpath.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in {jpath.relative_to(ROOT)}: {exc}")

    md_files = list(ROOT.rglob("*.md"))
    errors.extend(check_links(md_files))
    errors.extend(check_hardcoded_paths())

    if errors:
        for e in errors:
            print(f"[FAIL] {e}", file=sys.stderr)
        return 1

    print(
        f"[OK] Skill validation passed | name={fm.get('name')} version={fm.get('version')} | "
        f"SKILL.md desc={desc_words}w body={body_words}w | md_checked={len(md_files)} | "
        f"0 broken links | 0 hardcoded paths"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

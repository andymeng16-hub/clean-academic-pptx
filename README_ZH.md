# `academic-editorial-ppt`（学术与咨询编辑风 12×8 栅格 PPT 开源技能包）

**Swiss 12×8 二维编辑网格 · 23 版式 + 23 出版级图表 · 六层学术去 AI 化 · 五道硬约束闸门（中英双语）**

[![License: MIT](https://img.shields.io/badge/License-MIT-162B49.svg)](./LICENSE)
[![Version](https://img.shields.io/badge/Version-2.12.0-B83A2D.svg)](./SKILL_ZH.md)
[![Grid](https://img.shields.io/badge/Grid-12x8%20Swiss%202D-205C6C.svg)](./references/grid_layout_and_chart_blueprints.md)

> **English README**: [README.md](./README.md) ｜ **中文执行手册**: [SKILL_ZH.md](./SKILL_ZH.md) ｜ **English Entry**: [SKILL.md](./SKILL.md) ｜ **开源免责完整声明**: [DISCLAIMER.md](./DISCLAIMER.md)

`academic-editorial-ppt` 是一套面向**学术研讨会、学位答辩、求职试讲、基金评审、项目管理汇报与咨询战略简报**的开源确定性 PPTX 排版引擎与智能体技能包，同时支持**从零新建（模式 A）**与**存量 `.pptx` 深度重排与叙事线诊断（模式 B）**。

项目彻底禁止大模型自由手写 `python-pptx` 坐标（从而根治圆角卡片、悬浮阴影、标题横线、字号截断与 AI 腔），强制所有模型（包括 Antigravity、WorkBuddy、Claude Code、Codex 或轻量本地模型）仅输出白名单声明式 `deck.json`，再由内置**五道物理闸门（`run_strict_pipeline.py`）**严格核检——只要存在任一 `ERROR` 或 `WARN` 即自动隔离销毁临时文件，直到 **0 错误 / 0 警告** 才放行交付。

---

## 16:9 Swiss 12×8 网格可视化页面定位蓝图

全套 23 种版式均直接锁定在 16:9 纯白画布（`#FFFFFF`）的 `12 列 × 8 行` 坐标网格上，精确规定 `R1` 居中大标题（`26.5–29 pt`）、**`R2.5`（`R2` 50% 中线，`1.91"`）内容起排线**、**`C8`–`C9` 之间 `2g = 0.40"` 双间隔通道**、左下加粗 **`Source:`**/**`Note.`** 与右下页码位置。

### 工程制图蓝图 A（`AEPPT-CAD-01`）— 16:9 尺寸链、欧几里得黄金圆与侧边副标题 2:1 详图（`DETAIL A`）
![Engineering CAD Blueprint A — 16:9 Dimensions & Detail A 2:1](./assets/grid_blueprints/blueprint_engineering_page_cad.png)

### 工程制图蓝图 C（`AEPPT-CAD-03`）— 16:9 页面排版几何作图法（欧几里得双圆 / 维拉尔三分 / 双圆相切 / 极心十字）
![Engineering CAD Blueprint C — 16:9 Page Geometric Constructions](./assets/grid_blueprints/blueprint_engineering_page_constructions.png)

### 工程制图蓝图 B（`AEPPT-CAD-02`）— 图表几何作图法（先画圆/定轴网 → 找交点/切点 → 描轮廓）
![Engineering CAD Blueprint B — Geometric Chart Constructions](./assets/grid_blueprints/blueprint_engineering_chart_constructions.png)

- **全套 23 种版式 16:9 网格图谱与主力页蓝图（另附 6 张高清图）**：
  - [主力分栏详图（`empirical_figure_dominant`）](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [三线表＋右侧双指标详图（`booktabs_table_spread`）](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [Sheet 1 / 4 — 学术核心叙事版式（01–06）](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png)
  - [Sheet 2 / 4 — 学术对比、台账、指标、象限、时间轴与收尾（07–12）](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png)
  - [Sheet 3 / 4 — 项目管理原生矢量（13–17）＋ 12×8 网格常量速查卡](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png)
  - [Sheet 4 / 4 — 多图联动、分层架构与咨询战略矩阵（18–23）](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **全部 23 版式 + 23 图表坐标与制图法总规范**：[references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ **机器可读 JSON 注册表**：[templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## 核心设计原则与六大硬约束闸门

| 规则编号 | 强制设计规范 | 自动化闸门 |
|---|---|---|
| **01｜开放式排版与纯净页脚** | 默认纯白 `#FFFFFF` 底色；全面禁用圆角矩形、侧边色条卡片、重复网格卡片、顶部页眉/运行页脚（**仅保留左下加粗前缀 `Source:`/`Note.` 与右下页码**，`R01-HEADER-CHROME`）以及任何形状、连线、图片或 Office 主题层阴影（自动清空 `ppt/theme/theme*.xml`，`R01-SHADOW` + `R01-THEME-SHADOW`）。 | `build_academic_deck.py` + `audit_pptx_design.py` |
| **02｜零 AI Slop、零标题横线、零指标堆砌** | 禁用渐变、发光、玻璃拟态、装饰几何、胶囊标签、Emoji、线性图标泛滥、**标题下方横线（`R02-TITLE-UNDERLINE`）**、**3 个以上大字 KPI 堆砌（`R02-AI-KPI-STACK`）**及非图表页 `> 6` 条细线牢笼（`R02-LINE-CLUTTER`）。 | `validate_deck_spec.py` + `audit_pptx_design.py` |
| **03｜横纵二维栅格、高清防拉糊与孤词防溢出** | 严格锁定 `C1..C12` × `R1..R8` 二维坐标；`R1` 垂直居中单行大标题（`26.5–29 pt`）、`R2.5` 起排、`C8`–`C9` 间留出 `2g = 0.40"` 呼吸通道；遵循 Duarte / WCAG 投影舒适字号（`R03-MIN-FONT`）、左右包络齐平（`R03-ENVELOPE-DRIFT`）、**图片防放大失真核检（`R03-IMAGE-UPSCALE >= 110 DPI`）**、**尾行单孤词并合检出（`R03-ORPHAN-LINE`）**与数学文本溢出检测（`R03-TEXT-OVERFLOW`）。 | `grid_engine.py` + `audit_pptx_design.py` |
| **04｜克制 WCAG 色板、数字无障碍与认知节奏** | 严格遵循单一主色 + 单一强调色 + 中性色且字体家族 `<= 2` 种（**17 套 WCAG 色板 + 6 套中英字配**）；吸收 UCSD / Mayer (2009) / Kosslyn (2007) 认知多媒体原则，全图自动写入 OOXML 读屏 **Alt Text（`R04-ALT-TEXT`）**，并支持可选 **`progressive_reveal`（点击逐条显现）** + **`dim_after_reveal`（已讲自动变灰）** 原生 `<p:timing>` 节奏控制。 | `design_tokens.py` + `build_academic_deck.py` |
| **05｜23 种独立版式与 23 种出版级图表** | 禁止正文与章节页添加副标题（`R05-CONTENT-SUBTITLE`，仅封面允许），禁止连续两页版式重复（`R05-CONSECUTIVE-DUP`）。覆盖 12 种学术版式、5 种原生矢量项目管理版式（甘特图/WBS/CPM/RACI/阶段门控）、6 种多图与咨询矩阵版式，以及 **23 种内置 Matplotlib 图表**（ABS 4* 实证计量、think-cell 桥图/柱图、三圆 Venn、正交栅格因果回路图 `causal_loop_diagram`、哈维球评估矩阵 `harvey_ball_matrix`）。 | `build_academic_deck.py` + `chart_factory.py` |
| **06｜去 AI 化中性学术语体与洁净标点** | 内置中英双语六层学术去 AI 化审查（支持 `paper_seminar` 与 `grant_proposal` 模式）；提倡直白中性的学术标题并硬拦截商业/工程隐喻（`R06-METAPHOR`）；强制二元文本格式（英文词组每个首字母大写＋原生 OOXML LaTeX Beamer 悬挂缩进长句）、小数前导 `0`（`0.04`）及零符号 `ST-06` 规范（禁用箭头、正文斜线、破折号、正文分号与句中冒号）。 | `audit_slide_text.py` + `run_strict_pipeline.py` |

---

## 安装与快速开始

### 1. 安装环境依赖（Python 3.9+）

```bash
git clone https://github.com/andymeng16-hub/academic-editorial-ppt.git
cd academic-editorial-ppt
pip install python-pptx Pillow matplotlib lxml numpy
```

### 2. 挂载为智能体 Skill（Antigravity / WorkBuddy / Claude Code / Codex）

直接克隆到您所用智能体平台的全局 Skill 目录（例如 Antigravity 的 `~/.gemini/config/skills/academic-editorial-ppt`）：

```bash
git clone https://github.com/andymeng16-hub/academic-editorial-ppt.git \
  ~/.gemini/config/skills/academic-editorial-ppt
```

### 3. 通过五道硬约束闸门生成或重排 PPT（CLI）

参照 [`templates/deck_spec_schema.json`](./templates/deck_spec_schema.json) 与 [`templates/grid_blueprint_registry.json`](./templates/grid_blueprint_registry.json) 编写您的 `deck.json`，随后执行闸门管线：

```bash
# 模式 A（从零新建）：长稿（>= 8 页）推荐先生成 3 页小样确认字号与风格
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/pilot3.pptx --pilot 3 --auto-fix --preview-dir /tmp/previews --grid-overlay

# 模式 A（全稿构建、五道审核、生成带栅格线预览图及数据/文献核对清单）
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --auto-fix --preview-dir /tmp/previews --grid-overlay

# 模式 B（存量 .pptx 重排版）：先自动剥离旧页眉页脚、无损提取图文并输出二维对齐与故事线增删并拆调序报告
python3 scripts/ingest_pptx_for_redesign.py existing_draft.pptx \
  --out-dir /tmp/redesign_audit --mode paper_seminar

# 重新渲染全部 9 张 ISO 工程制图 + 16:9 12×8 网格定位蓝图
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# 静态完整性校验与 20 项端到端自动化测试
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

> **硬隔离熔断机制**：只要任一闸门检出 `ERROR` 或 `WARN`，`run_strict_pipeline.py` 将直接拒绝写出 `<output.pptx>` 并打印编号清晰的 `REPAIR CHECKLIST`，确保即使在无视觉能力的纯文本或低推理 Token 环境下也不会交付错位或截断的幻灯片。

---

## 仓库目录结构

```text
academic-editorial-ppt/
├── SKILL.md / SKILL_ZH.md                 # 英文 / 中文智能体执行铁律主入口
├── README.md / README_ZH.md               # 英文 / 中文项目总览说明
├── DISCLAIMER.md                          # 详细中英双语开源免责与学术合规声明
├── LICENSE                                # MIT 开源许可协议与致谢声明
├── assets/grid_blueprints/                # 9 张预渲染 ISO 工程制图 + 16:9 Swiss 12×8 网格蓝图
├── templates/
│   ├── deck_spec_schema.json              # deck.json 声明式字段白名单 Schema
│   └── grid_blueprint_registry.json       # 全部 23 版式 + 23 图表机器可读坐标注册表
├── references/                            # 9 份按需加载设计规范、去 AI 化与重排协议
├── examples/
│   └── humanizer_slide_before_after.md    # 学术幻灯片去 AI 腔前后改写对照参考
├── scripts/                               # 13 个本地 Python 构建、制图、审计与预览脚本
└── tests/
    └── test_skill_suite.py                # 20 项端到端与对抗性反 AI Slop 自动化测试
```

---

## 开源免责与学术合规声明（摘要）

> 完整法律与学术合规条款请务必阅读 **[DISCLAIMER.md](./DISCLAIMER.md)**。

1. **MIT 协议“按原样”提供与责任限制**：本项目全部代码、蓝图与文档均依据 [MIT License](./LICENSE) **按“原样”（AS IS）提供，不附带任何明示或默示担保**。项目作者与维护者不对论文投稿结果、答辩成绩、基金评审结果、跨系统/跨软件（PowerPoint / Keynote / WPS）字体渲染差异或任何商业交付后果承担法律或经济责任。
2. **严格定位于技术排版与编辑辅助工具**：本工具仅负责栅格排版、矢量/图表生成与语言表面规范校验。使用者对全部实证数据、统计显著性、学术原创性、外部图片版权许可，以及所属高校、期刊、会议或资助机构的 AI 辅助披露合规性承担 **100% 独立主体责任**。
3. **人工核验数据与文献的强制义务**：自动化闸门无法验证外部经验事实真伪。使用者在公开汇报或提交前，必须对照原始回归日志、真实数据集与原始文献逐一复核所有数字、公式、引用及 `[AUTHOR INPUT NEEDED]` 占位项。
4. **第三方商标与设计流派无关联声明**：文档中提及的 Swiss Grid、LaTeX Beamer、Booktabs、ABS 4*/UTD24、think-cell、PwC/Strategy&、PowerPoint、Keynote、LibreOffice、WPS、Antigravity、WorkBuddy、Claude Code、Codex 等名称均仅用于描述通用设计方法或兼容性；其商标归各自权利人所有，**本项目与上述任何组织、出版商、咨询公司或厂商均无隶属、授权或背书关系**。
5. **本地执行与机密数据脱敏提示**：仓库内 Python 脚本均在本地运行且零遥测外传；但通过云端大模型调用本 Skill 时，请对受 NDA 约束的客户材料、未发表手稿或敏感数据先行脱敏或改用合规的本地私有模型环境。

---

## 开源许可与致谢

- 本项目采用 **[MIT License](./LICENSE)** 开源发布。
- [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md) 与 [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) 中的六层学术去 AI 化规则改编并致谢于开源项目 [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)（MIT）与 [blader/humanizer](https://github.com/blader/humanizer)（MIT）。

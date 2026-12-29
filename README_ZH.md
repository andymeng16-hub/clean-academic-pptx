# `clean-academic-pptx`（去 AI 味学术与研报 PPTX 生成与重排工具）

**三轨引擎（HTML+内联 SVG→Playwright→原生可编辑 PPTX / WorkBuddy 零风险 JSON→HTML+SVG / 纯 Python 兜底）· 28 版式 + 32 图表与编辑风 SVG · 单一色板全盘核检（中英双语）**

[![License: MIT](https://img.shields.io/badge/License-MIT-162B49.svg)](./LICENSE)
[![Version](https://img.shields.io/badge/Version-5.0.0-B83A2D.svg)](./SKILL_ZH.md)
[![Grid](https://img.shields.io/badge/Grid-12x8%202D%20Layout-205C6C.svg)](./references/grid_layout_and_chart_blueprints.md)

> **English README**: [README.md](./README.md) ｜ **中文执行手册**: [SKILL_ZH.md](./SKILL_ZH.md) ｜ **English Entry**: [SKILL.md](./SKILL.md) ｜ **AI 贡献与问题解决记录**: [AI_CONTRIBUTION.md](./AI_CONTRIBUTION.md) ｜ **完整双语法律免责声明**: [DISCLAIMER.md](./DISCLAIMER.md)

---

## 开源法律免责与使用生效声明

> [!IMPORTANT]
> **使用即视为认可**：**您一旦下载、克隆、安装、运行或以任何形式使用本仓库及其产出物，即视为您已完整阅读并无条件认可《[MIT 开源协议](./LICENSE)》及 [DISCLAIMER.md](./DISCLAIMER.md) 中的完整双语法律与学术合规条款；如不同意任何条款，请立即停止使用并删除全部本地副本。**

1. **按“原样”提供与法定责任边界（MIT 协议）**：在适用法律允许的最大范围内，本项目全部代码、蓝图、结构规范与文档均依据 [MIT 开源协议](./LICENSE) **按“原样”（AS IS）提供，不附带任何明示、默示或法定担保**。项目作者与维护者不对演示结果、稿件被拒、答辩失败、资助申请未获批、跨操作系统或跨第三方演示软件字体渲染差异，以及商业纠纷承担法律或经济责任（强制性法律明确禁止免除的情形除外）。
2. **严格定位于技术排版与编辑辅助工具**：本仓库仅提供确定性网格布局与表面语言规范检查辅助工具。使用者对全部实证有效性、统计准确性、引用规范、原创性、外部素材版权许可，以及所属高校、会议、资助机构或出版商的人工智能披露政策合规性承担 **100% 独立主体责任**。
3. **数据与引用强制人工核实义务**：自动化审核系统无法验证外部经验事实真伪。使用者在提交或演示前，必须对照原始数据集、分析日志与正式发表文献，手动核对每个数字、p 值、回归结果、参考文献及 `[AUTHOR INPUT NEEDED]` 占位标记。
4. **无第三方关联或认可声明**：文档中对通用设计流派、排版规范、图表形式、演示平台、操作系统、人工智能模型或智能体工具的任何描述性提及均仅用于教学说明与兼容性表述。一切第三方商标均归其各自合法权利人所有，**本项目与任何第三方机构、出版商、厂商或平台均无隶属、赞助、授权或认可关系**。
5. **本地执行与数据隐私安全**：捆绑的 Python 脚本严格在本地执行，不收集任何遥测数据。当通过外部云端大模型或第三方平台调用本工具时，使用者须自行承担在传输前对受保密协议（NDA）保护的客户文件、未发表手稿或个人隐私数据进行脱敏处理的全部责任。
6. **免费开源默认字体与商用字体版权自负**：内置字体组合均默认采用 **SIL OFL 1.1 免费可商用开源字体**（且本仓库不打包任何字体二进制文件）。若本机触发操作系统回退字体或使用者自行指定商业/第三方字体，**一切商业使用所涉字体版权与授权责任均由使用者 100% 自负，项目作者概不负责**。

---

`clean-academic-pptx` 是一套面向**学术研讨会、学位答辩、求职试讲、基金评审、项目管理汇报与咨询战略简报**的开源确定性 PPTX 排版引擎与智能体技能包，同时支持**从零新建（模式 A）**与**存量 `.pptx` 深度重排与叙事线诊断（模式 B）**。

项目彻底禁止大模型自由手写 `python-pptx` 坐标（从而根治圆角卡片、悬浮阴影、标题横线、字号截断与 AI 腔），强制所有模型（包括 Antigravity、WorkBuddy、Claude Code、Codex 或轻量本地模型）仅输出白名单声明式 `deck.json`，再由内置**五道物理闸门（`run_strict_pipeline.py`）**严格核检——只要存在任一 `ERROR` 或 `WARN` 即自动隔离销毁临时文件，直到 **0 错误 / 0 警告** 才放行交付。

---

## 用已有内容做排版

`clean-academic-pptx` 更适合把现成的大纲、文稿或旧 PPT 排成可投影的演示稿。提供逐页大纲、要保留的文字以及原始图表或数据，明确哪些页可以调整。工具负责网格、字号、表格、图表摆放和版面校验。

如果手里只有论文、数据表或主题，先整理研究问题、主线和逐页讲述顺序，再用本工具排版。能生成 PPT 或通过版面检查，只代表排版和程序检查通过。研究判断、论证取舍与转场需要在定稿前另行复核。

已有 PPT 的改版可以先限定范围，例如「保留页序、标题、数值和来源，只调整对齐、字号和图文比例」。要求图表可直接改数时，尽量同时提供原始工作簿。

## 16:9 12×8 栅格可视化页面定位蓝图

全套 28 种版式均直接锁定在 16:9 纯白画布（`#FFFFFF`）的 `12 列 × 8 行` 坐标网格上，精确规定 `R1` 居中大标题（`28.0–32.0 pt`，起排 `0.50"`）、**`R2.5`（`R2` 50% 中线，`1.63"`）内容起排线**、**`C8`–`C9` 之间 `2g = 0.40"` 双间隔通道**、侧栏主副标题（`18.0 pt` / `12.5 pt`）、左下加粗 **`Source:`**/**`Note.`** 与右下页码位置。

### 指南 01 — 16:9 幻灯片 12×8 网格定位、黄金分割与侧边副标题字号规范
![16:9 Slide Grid Layout And Side-Rail Typography Specification](./assets/grid_blueprints/blueprint_slide_grid_spec.png)

### 指南 02 — 16:9 页面排版几何作图规范（欧几里得双圆、维拉尔三分、双圆相切、极心十字）
![16:9 Slide Page Geometric Layout Guide](./assets/grid_blueprints/blueprint_page_geometry.png)

### 指南 03 — 图表与流程图几何作图规范（先画辅助圆与正交轴，再找交点与端口）
![Chart And Diagram Geometric Drafting Guide](./assets/grid_blueprints/blueprint_chart_geometry.png)

- **全套 28 种版式 16:9 网格图谱与主力页蓝图（另附 6 张高清图）**：
  - [主力分栏详图（`empirical_figure_dominant`）](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [三线表＋右侧双指标详图（`booktabs_table_spread`）](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [Sheet 1 / 4 — 学术核心叙事版式（01–06）](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png)
  - [Sheet 2 / 4 — 学术对比、台账、指标、象限、时间轴与收尾（07–12）](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png)
  - [Sheet 3 / 4 — 项目管理原生矢量（13–17）＋ 12×8 网格常量速查卡](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png)
  - [Sheet 4 / 4 — 多图联动、研报答辩与数据叙事复合版式（18–28）](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **全部 28 版式 + 32 图表与参数化编辑风 SVG 坐标与制图法总规范**：[references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ **三轨 HTML+SVG 美工指南**：[references/html_svg_art_direction.md](./references/html_svg_art_direction.md) ｜ **机器可读 JSON 注册表**：[templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## 核心设计原则与六大硬约束闸门

| 规则编号 | 强制设计规范 | 自动化闸门 |
|---|---|---|
| **01｜开放式排版与纯净页脚** | 默认纯白 `#FFFFFF` 底色；全面禁用圆角矩形、侧边色条卡片、重复网格卡片、顶部页眉/运行页脚（**仅保留左下加粗前缀 `Source:`/`Note.` 与右下页码**，`R01-HEADER-CHROME`）以及任何形状、连线、图片或 Office 主题层阴影（自动清空 `ppt/theme/theme*.xml`，`R01-SHADOW` + `R01-THEME-SHADOW`）。 | `build_academic_deck.py` + `audit_pptx_design.py` |
| **02｜零 AI Slop、零标题横线、零指标堆砌** | 禁用渐变、发光、玻璃拟态、装饰几何、胶囊标签、Emoji、线性图标泛滥、**标题下方横线（`R02-TITLE-UNDERLINE`）**、**3 个以上大字 KPI 堆砌（`R02-AI-KPI-STACK`）**及非图表页 `> 6` 条细线牢笼（`R02-LINE-CLUTTER`）。 | `validate_deck_spec.py` + `audit_pptx_design.py` |
| **03｜横纵二维栅格、高清防拉糊与孤词防溢出** | 严格锁定 `C1..C12` × `R1..R8` 二维坐标；`R1` 垂直居中单行大标题（`28.0–32.0 pt`）、`R2.5` 起排、`C8`–`C9` 间留出 `2g = 0.40"` 呼吸通道，侧栏支持 `18.0 pt` 主标题＋`12.5 pt` 强调色副标题＋`15.0 pt` 正文；遵循投影舒适字号（`R03-MIN-FONT`）、左右包络齐平（`R03-ENVELOPE-DRIFT`）、**图片防放大失真核检（`R03-IMAGE-UPSCALE >= 110 DPI`）**、**尾行单孤词并合检出（`R03-ORPHAN-LINE`）**与数学文本溢出检测（`R03-TEXT-OVERFLOW`）。 | `grid_engine.py` + `audit_pptx_design.py` |
| **04｜克制 WCAG 色板、实体锁定语义色与无障碍** | 严格遵循单一主色 + 单一强调色 + 中性色（多视图图表支持 4 组低饱和实体锁定语义色 `entity_colors`）且字体家族 `<= 2` 种（**19 套 WCAG 色板（新增极简炭黑珊瑚红 `editorial_monograph`）+ 7 套 SIL OFL 1.1 免费中英字配（新增全无衬线 `cjk_modern_sans`）**）；全图自动写入 OOXML 读屏 **Alt Text（`R04-ALT-TEXT`）**，并支持可选 **`progressive_reveal`** + **`dim_after_reveal`**。 | `design_tokens.py` + `build_academic_deck.py` |
| **05｜三轨 HTML+SVG→PPTX 引擎、28 版式与 32 图表/SVG** | 禁止正文副标题（`R05-CONTENT-SUBTITLE`）与连续两页版式重复（`R05-CONSECUTIVE-DUP`）。**`v5.0.0` 三轨架构**：**轨道 A** 支持强模型直写 16:9 HTML + 定制内联 SVG 插画，经 `html_to_pptx.py --strict` 完成单一色板全盘核检（`R04-HTML-COLOR-DRIFT`）、真实 DOM 溢出核检与原生可编辑 `.pptx` 转译；**轨道 B（WorkBuddy 安全首选）** 让轻量模型只写白名单 `deck.json`，由 `deck_to_html.py` + `svg_factory.py` 自动编译为单一色板编辑风 HTML + 参数化 SVG（建筑线稿封面、三阶段贝塞尔桑基、细环占比、区域走廊地图、平滑双编码波、悬垂基线柱、圆环连线）再转原生 `.pptx`；**轨道 C** 完整保留纯 Python 无浏览器兜底引擎。 | `html_to_pptx.py` + `deck_to_html.py` + `svg_factory.py` + `build_academic_deck.py` |
| **06｜深层叙述引导、去 AI 化语体与洁净标点** | 新增 **Phase 0 评委视角叙述与视觉思考协议**（[narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md)）及每页可选 `narrative_brief` 思考槽位，在写 JSON 前引导大模型先理清评委追问主线、双端瓶颈、真实信息拓扑与唯一视觉焦点；代码级硬拦截标题/导语/结论同义复读（`R06-ECHO-CHAMBER`）与空洞套话流程图节点（`R06-GENERIC-NODE`），叠加中英六层学术去 AI 化、去隐喻（`R06-METAPHOR`）、二元文本范式、小数前导 `0` 与 `ST-06` 零符号标点。 | `audit_slide_text.py` + `validate_deck_spec.py` + `run_strict_pipeline.py` |

---

## 安装与快速开始

### 1. 安装环境依赖（Python 3.9+）

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git
cd clean-academic-pptx
pip install python-pptx Pillow matplotlib lxml numpy
```

### 2. 挂载为智能体 Skill（Antigravity / WorkBuddy / Claude Code / Codex）

直接克隆到您所用智能体平台的全局 Skill 目录（例如 Antigravity 的 `~/.gemini/config/skills/clean-academic-pptx`）：

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git \
  ~/.gemini/config/skills/clean-academic-pptx
```

### 3. 通过五道硬约束闸门生成或重排 PPT（CLI）

参照 [`templates/deck_spec_schema.json`](./templates/deck_spec_schema.json) 与 [`templates/grid_blueprint_registry.json`](./templates/grid_blueprint_registry.json) 编写您的 `deck.json`，随后执行闸门管线：

```bash
# 轨道 B（WorkBuddy / 轻量模型首选，自动调用本机 Chrome）：安全 deck.json → 单一色板 HTML+SVG → 原生可编辑 PPTX
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --renderer auto --html-out /tmp/final_deck.html --auto-fix --preview-dir /tmp/previews

# 轨道 A（强视觉模型专用）：手写 16:9 HTML+SVG 直出原生可编辑 PPTX（含单色板/溢出/去 AI 腔硬检）
python3 scripts/html_to_pptx.py path/to/art_directed_deck.html \
  -o /tmp/final_deck.pptx --palette editorial_monograph --strict --audit-text --preview-dir /tmp/previews

# 轨道 C（纯 Python 无浏览器兜底 / 长稿先出 3 页小样）
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/pilot3.pptx --renderer python --pilot 3 --auto-fix --preview-dir /tmp/previews --grid-overlay

# 模式 B（存量 .pptx 重排版）：先自动剥离旧页眉页脚、无损提取图文并输出二维对齐与故事线增删并拆调序报告
python3 scripts/ingest_pptx_for_redesign.py existing_draft.pptx \
  --out-dir /tmp/redesign_audit --mode paper_seminar

# 可选：将高光渐变 AI 插画自动描边重绘为色板一致的扁平线稿
python3 scripts/redraw_illustration_lineart.py glossy_input.png \
  -o redrawn_lineart.png --palette grant_cobalt_crimson

# 重新渲染全部 9 张 16:9 幻灯片网格与几何排版指南图
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# 静态完整性校验与 30 项端到端自动化测试
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

> **硬隔离熔断机制**：只要任一闸门检出 `ERROR` 或 `WARN`，`run_strict_pipeline.py` 将直接拒绝写出 `<output.pptx>` 并打印编号清晰的 `REPAIR CHECKLIST`，确保即使在无视觉能力的纯文本或低推理 Token 环境下也不会交付错位或截断的幻灯片。

---

## 仓库目录结构

```text
clean-academic-pptx/
├── SKILL.md / SKILL_ZH.md                 # 英文 / 中文智能体执行铁律主入口
├── README.md / README_ZH.md               # 英文 / 中文项目总览说明
├── AI_CONTRIBUTION.md                     # AI 针对问题与工程贡献透明披露记录
├── DISCLAIMER.md                          # 详细中英双语开源免责与学术合规声明
├── LICENSE                                # MIT 开源许可协议与致谢声明
├── assets/grid_blueprints/                # 9 张预渲染 16:9 幻灯片网格与几何排版指南图
├── templates/
│   ├── deck_spec_schema.json              # deck.json 声明式字段白名单 Schema
│   └── grid_blueprint_registry.json       # 全部 28 版式 + 32 图表与编辑风 SVG 机器可读坐标注册表
├── references/                            # 11 份按需加载设计规范、HTML+SVG 美工协议、Phase 0 思考协议与重排协议
├── examples/
│   └── humanizer_slide_before_after.md    # 学术幻灯片去 AI 腔前后改写对照参考
├── scripts/                               # 17 个本地 Python 构建、HTML+SVG 编译、参数化 SVG、制图、审计与预览脚本
└── tests/
    └── test_skill_suite.py                # 30 项端到端与对抗性反 AI Slop 自动化测试
```

---

## 开源许可与致谢

- 本项目采用 **[MIT License](./LICENSE)** 开源发布。
- [references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md) 与 [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) 中的六层学术去 AI 化规则改编并致谢于开源项目 [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)（MIT）与 [blader/humanizer](https://github.com/blader/humanizer)（MIT）。

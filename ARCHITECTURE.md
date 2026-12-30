# `clean-academic-pptx` 工程架构说明（`v9.1.0`）

> **设计原则**：将“前期盘点、风格拍板、合同质检、双引擎编译、交付彩排”拆分为 **5 个职责单一、边界清晰的流水线阶段**，通过共享底层 `ooxml_kit.py` 消除双渲染引擎重复代码，所有能力统一挂载到唯一入口 `scripts/run_strict_pipeline.py`。

---

## 一、五阶段模块化架构总览

```text
输入（.pdf 论文 / 存量 .pptx / deck.json / 自定义 .html）
  │
  ▼
[Stage 1 · 资产先行与节奏盘点]  scripts/asset_intake.py (+ ingest_pptx_for_redesign.py)
  ├─ PDF / PPTX 真实原图无损提取与投影 DPI 分级（KEEP_ORIGINAL / REDRAW_LINEART / REBUILD_NATIVE_CHART）
  ├─ 汇报时长换算建议页数与单页配时（compute_pacing_plan / duration_sec）
  └─ 本地跨项目外观账本（AppearanceLedger，防连续多次汇报撞脸，--no-ledger 可关闭）
  │
  ▼
[Stage 2 · 三方向视觉定调]  scripts/direction_explorer.py  (--explore)
  └─ 取封面 + 1 页核心实证页，渲染 3 套反差鲜明的学术视觉方向对比板（direction_board.png）
     用户一眼选定 A / B / C 后再全稿构建，避免默认审美疲劳
  │
  ▼
[Stage 3 · 声明式契约与语义闸门]  scripts/validate_deck_spec.py + scripts/audit_slide_text.py
  ├─ 严格字段/枚举白名单 + 单槽容量预算 + 防连续重复版式（R05-CONSECUTIVE-DUP）
  ├─ 6 层中英去 AI 化 + ST-06 洁净标点 + 小数前导零（0.04）+ 学术中性标题（R06-METAPHOR）
  └─ 评委逻辑校验（防标题复读 R06-ECHO-CHAMBER / 防空洞节点 R06-GENERIC-NODE / 防备注泄露 R06-META-LEAK）
  │
  ▼
[Stage 4 · 共享 OOXML 底座 + 双渲染编译层]
  ├─ 共享设计令牌：scripts/design_tokens.py（4 大色系 19 套 WCAG 色板、自动中英 SIL OFL 字体、macOS 真粗体修复）
  ├─ 共享二维栅格：scripts/grid_engine.py（16:9 的 12×8 精确坐标求解器）
  ├─ 共享 OOXML 套件：scripts/ooxml_kit.py  ← 双引擎唯一底层实现（零重复！）
  │    ├─ add_native_editable_chart()   原生 PowerPoint <c:chart>（右键可改数据，--native-charts）
  │    ├─ apply_progressive_reveal()    克制学术 <p:timing> 逐条显现与变灰（--reveal / --dim-after）
  │    └─ set_slide_speaker_notes() / set_shape_alt_text()
  ├─ 主力引擎（默认）：deck_to_html.py + generative_art_engine.py + illustration_engine.py + svg_factory.py + html_to_pptx.py
  │    └─ 研报/答辩级原生可编辑直角结构（实心抬头条 + 纯白细线框 + 原生 OOXML 矢量箭头，零整页死图与粉底卡片）
  │       + 零外部 API 纯 Python 艺术/快销视觉引擎（4 大画风 `bauhaus_gallery`/`fmcg_pop_kinetic`/`editorial_risograph`/`topo_guilloche` × 6 满版海报场景，告别剪贴画小图标）
  │       + 精确 12×8 边界钳位（0.67–12.67 in）+ 编译后 Gate H5–H8 物理复检 → 100% 原生可编辑 .pptx
  └─ 纯 Python 零浏览器兜底引擎：build_academic_deck.py + chart_factory.py + backdrop_factory.py + redraw_illustration_lineart.py
       └─ 300 DPI 计量/think-cell/研报流程图 + 馆藏纸纹底图 + 插画描边重绘 → 原生可编辑 .pptx
  │
  ▼
[Stage 5 · 硬熔断审稿、主交付与离线彩排]  scripts/run_strict_pipeline.py + audit_pptx_design.py + render_preview.py + web_rehearsal.py
  ├─ Gate 4 物理硬审稿（R01–R06：零卡片阴影、零色漂、零溢出、macOS XML 字体核验；不通过即销毁暂存件）
  ├─ 主交付件：100% 原生可编辑 .pptx + 《数据与文献人工核对清单》+ 渲染总览图
  └─ 伴生彩排件（--web-deck）：单文件 100% 离线交互彩排页（键盘翻页 + 演讲者提词窗 + 单页倒计时）
```

---

## 二、脚本模块职责清单一览（Single Responsibility Map）

| 阶段 | 模块文件 | 单一职责 | 何时调用 |
|---|---|---|---|
| **总编排** | `scripts/run_strict_pipeline.py` | 唯一统一 CLI 入口与 5 道硬熔断隔离编排 | 始终通过本命令驱动全流程 |
| **Stage 1** | `scripts/asset_intake.py` | PDF/PPTX 原图提取与 DPI 分类、演讲时长配页、本地外观防撞脸账本 | 传入 `.pdf` 或 `--intake` / `--duration` |
| **Stage 1** | `scripts/ingest_pptx_for_redesign.py` | 存量 `.pptx` 剥离旧页眉页脚、诊断 2D 对齐与故事线增删并拆调序 | 传入旧 `.pptx` 重排时 |
| **Stage 2** | `scripts/direction_explorer.py` | 生成 3 方向学术视觉对比板 `direction_board.png` | `--explore` |
| **Stage 3** | `scripts/validate_deck_spec.py` | `deck.json` 字段白名单、枚举锁死、容量预算与安全语法 `--auto-fix` | Gate 0 / Gate 1 |
| **Stage 3** | `scripts/audit_slide_text.py` | 中英 6 层学术去 AI 化、ST-06 洁净标点、防复读/空洞节点/备注泄露 | Gate 2 |
| **Stage 4** | `scripts/design_tokens.py` | 4 大色系 19 套 WCAG 色板、自动中英开源字族与 `finalize_pptx_mac_fonts()` | 双引擎共享 |
| **Stage 4** | `scripts/grid_engine.py` | 16:9 的 12×8 网格坐标与通道数学常量 | 双引擎共享 |
| **Stage 4** | `scripts/ooxml_kit.py` | 原生 PowerPoint `<c:chart>` 图表、统一 `<p:timing>` 渐进显现、备注与 Alt Text | 双引擎共享 |
| **Stage 4** | `scripts/generative_art_engine.py` | 零外部 API 的纯 Python 艺术/快销视觉引擎（包豪斯美术馆/快销波普网点/丝网套色/拓扑等高线 4 大画风 × 6 海报场景） | `art_style` / `--art-style` |
| **Stage 4** | `scripts/illustration_engine.py` | `illustration_spec` 统一路由、白名单枚举校验与建筑钢笔线稿母题库（6 场景 × 28 母题） | `illustration_spec` / `--list` / `--catalog` |
| **Stage 4** | `scripts/svg_factory.py` | 19 种原生单色板矢量 SVG（含 6 大逻辑图、桑基流、雷达、阶梯推进图及 12 快捷线稿） | HTML+SVG 引擎 |
| **Stage 4** | `scripts/deck_to_html.py` | `deck.json` 确定性编译为国际杂志刻度 16:9 HTML+SVG | HTML+SVG 引擎 |
| **Stage 4** | `scripts/html_to_pptx.py` | Chromium DOM 实测防溢出 + 单色板核检 + 编译为原生可编辑 `.pptx` | HTML+SVG 引擎 |
| **Stage 4** | `scripts/chart_factory.py` | 38 种 300 DPI Matplotlib 计量/think-cell/研报流程图与纯 Python 兜底 | 纯 Python 引擎 / 复杂计量图 |
| **Stage 4** | `scripts/build_academic_deck.py` | 纯 Python 零浏览器 12×8 栅格 `.pptx` 构建器（含纸纹/线稿/全 31 版式） | 纯 Python 引擎 |
| **Stage 4** | `scripts/backdrop_factory.py` | 馆藏棉纸肌理与非对称图片底板生成 | `backdrop_mode: "paper_grain"` |
| **Stage 4** | `scripts/redraw_illustration_lineart.py` | 高饱和/炫光插画自动去 AI 味描边重绘为单色板扁平线稿 | `figure_style: "line_art"` 或独立调用 |
| **Stage 5** | `scripts/audit_pptx_design.py` | 对成品 `.pptx` 做 OOXML 级 R01–R06 全量物理审稿（含双模式验证） | Gate 4 |
| **Stage 5** | `scripts/render_preview.py` | `.pptx` 回环渲染为 PNG 预览总览图（支持 12×8 网格线叠加与原生图表预览） | `--preview-dir` |
| **Stage 5** | `scripts/web_rehearsal.py` | 打包单文件 100% 离线交互彩排页（提词、双窗同步、单页倒计时） | `--web-deck <file.html>` |
| **工具** | `scripts/render_grid_blueprints.py` | 生成 9 张 16:9 栅格与几何作图规范蓝图 | 维护蓝图资产时 |
| **工具** | `scripts/validate_skill.py` | 校验 `SKILL.md` 规范、内链完整性与零硬编码路径 | 发布前质检 |

---

## 三、结果底线 vs. 模型分层执行（Outcome-Only Contract）

| 层级 | 强制锁定（不可妥协的结果底线） | 灵活执行（按模型能力分层） |
|---|---|---|
| **死红线（所有模型一致）** | 1. 事实与数值 100% 忠于原始素材；<br>2. 零卡片、零阴影、零渐变、零标题横线；<br>3. 单一锁死 WCAG 色板（`<= 2` 免费开源字族）；<br>4. 杂志级舒适字号且 0 溢出 / 0 碰撞 / 0 备注泄露；<br>5. 交付件 100% 原生可编辑 `.pptx` 且通过 5 道闸门。 | • **强推理 + 多模态看图模型**：可灵活组合 `composed_grid`、6 大逻辑图与 `magazine_spread`，先 `--explore` 定调再看图精修。<br>• **轻量 / 纯文本无视觉模型**：严格走稳妥轨道——先按大纲填白名单 `deck.json`，用 `--auto-fix --pilot 3` 依托 5 道闸门与编号修复清单收敛至零缺陷。 |

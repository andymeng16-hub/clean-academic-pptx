# `clean-academic-pptx`

**去 AI 味学术与研报 12×8 栅格 PPTX 生成与重排技能（中英双语幻灯片均适用）**

[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-%E5%AD%A6%E6%9C%AF%E4%B8%8E%E7%A0%94%E6%8A%A5%20PPT-162B49)](./SKILL.md)
[![Output](https://img.shields.io/badge/Output-%E5%8E%9F%E7%94%9F%E5%8F%AF%E7%BC%96%E8%BE%91%20PPTX-B83A2D)](./ARCHITECTURE.md)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3D4A5C)](./requirements.txt)
[![License: MIT](https://img.shields.io/badge/License-MIT-5A6068)](./LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/andymeng16-hub/clean-academic-pptx?style=flat&color=162B49)](https://github.com/andymeng16-hub/clean-academic-pptx/stargazers)

> **智能体统一主入口**：[SKILL.md](./SKILL.md) ｜ **五阶段工程架构**：[ARCHITECTURE.md](./ARCHITECTURE.md) ｜ **AI 贡献披露**：[AI_CONTRIBUTION.md](./AI_CONTRIBUTION.md) ｜ **完整法律与学术合规免责声明**：[DISCLAIMER.md](./DISCLAIMER.md)

---

## 开源法律免责声明与认可提示

> [!IMPORTANT]
> **使用即认可**：**您下载、克隆、安装、运行或使用本仓库及其任何产出物，即视为您已完整阅读并无条件认可 [MIT 许可证](./LICENSE) 与 [DISCLAIMER.md](./DISCLAIMER.md) 中的全部法律及学术合规条款；如不同意任何条款，请立即停止使用并删除本地副本。**

1. **按“原样”提供（MIT 许可证）**：本仓库在法律允许的最大范围内不提供任何明示或默示担保；作者与维护者对答辩结果、审稿意见、基金评审、跨平台渲染差异或商业纠纷不承担责任（法定强制条款除外）。
2. **仅作技术排版与语体辅助**：用户对实证有效性、统计准确性、文献引用、原创性、图片版权许可及所在高校、会议、资助机构或期刊的 AI 披露合规政策负**全部责任**。
3. **数据与引用必须人工核实**：在提交或展示前，务必逐项将每个数字、p 值、回归结果、参考文献及 `[AUTHOR INPUT NEEDED]` 占位标记与原始数据集及已发表文献核对。
4. **无第三方关联或认可**：文档中提及的通用排版规范、图表类型或通用软件仅用于说明目的，所有商标均归其各自所有者所有。
5. **本地执行与数据隐私**：仓库内置 Python 脚本完全在本地运行，不收集任何遥测数据；若通过外部云端大模型调用本技能，请先对涉密文件、未发表稿件或个人隐私信息做脱敏处理。
6. **免费开源默认字体与商用授权自负**：内置字体组合严格默认采用 **100% 免费可商用 SIL OFL 1.1 开源字体**（本仓库不打包任何字体二进制文件）。若因系统回退或用户自行更换第三方商业字体产生授权问题，由用户自行承担全部责任。

---

## 项目简介与最佳实践

`clean-academic-pptx` 是一套面向学术论文汇报、学位与基金答辩、研究报告及项目汇报的 Python 与智能体技能，支持**从零构建去 AI 味的 12×8 栅格 `.pptx`**，也支持对**存量 `.pptx` 初稿进行结构诊断与重排版**。本工具不让大模型自由手写坐标，而是通过唯一统一命令行入口（`scripts/run_strict_pipeline.py`）执行五道硬性检查，任一规则存在错误或警告即拒交文件。

- **已有大纲或初稿时效果最佳**：建议由作者先提供预期页序、需保留的原文表述及源图表与数据，并注明哪些页面允许调整。重排存量稿件时，可锁定页序、标题、数值与资料来源，仅升级对齐精度、字号层级与图文比例。通过机械检查仅说明排版与格式合规，论证逻辑、数据解读与过渡衔接仍需作者本人复核。
- **中英幻灯片统一入口**：单份主规范 [SKILL.md](./SKILL.md)、4 份无重叠参考手册、自动识别中英文并匹配免费开源字族（无需区分中英文分支），并通过同一条命令自动路由 `.json`、`.html` 与 `.pptx` 输入。

---

## 为什么常见 AI 做的 PPT 问题多？本 Skill 能缓解什么？又依赖大模型的哪些能力？

> **核心定位**：本技能不是“一键替代学术思考的黑盒魔法”，而是一套**确定性的排版工程底座与自动化审稿闸门**。它把“能用数学和代码锁死的事”（栅格坐标、配色统一、字号溢出、三线表对齐、跨平台字重、禁用套话）全部交给确定性脚本，从而让大模型把注意力集中在**叙事逻辑、信息提炼与视觉结构选择**上。

### 一、常见 AI 做学术 PPT 的 5 类典型痛点与本技能的缓解机制

| 问题维度 | 常见 AI 生成 PPT 的典型问题 | 本技能的缓解机制 | 缓解程度 |
|---|---|---|---|
| **1. 视觉“AI 味”与模板疲劳** | 圆角卡片、左侧彩色竖条、悬浮阴影（含办公软件主题隐藏阴影）、渐变与发光、胶囊标签、图标或表情泛滥、标题下横线，以及每页机械套用“标题加副标题加三栏卡片加底部总结”。 | 禁止模型手写原始坐标；强制声明式 `deck.json` 字段白名单；构建后自动清空 `ppt/theme/theme*.xml` 阴影；以**四维组合范式（`composed_grid`）**替代机械套模板，并由 `R01`、`R02`、`R05` 闸门拦截。 | **强确定性拦截** |
| **2. 色彩杂乱与跨页割裂** | 不同页面混用纯白底、米白底与深蓝底；多系列图表塞入黄、粉、青、蓝彩虹色；每栏换一种颜色导致焦点发散、投影可读性差。 | 全套锁定 **4 大精选配色系 / 19 套 WCAG 校验色板**（严格 1 主色同色阶梯加 1 焦点强调色加中性色），由 `R04-COLOR-DRIFT` 与 `R04-HTML-COLOR-DRIFT` 逐元素扫描 CSS、SVG 与 OOXML 颜色。 | **强确定性拦截** |
| **3. 二维对齐漂移、溢出与 macOS 字体异常** | 跨页标题高低跳动、混排无框与微底列错位、正文截断或掉出单字孤行（如单独的 `。`）、三线表回归星号（`***`）小数点不齐；在 macOS 演示软件中打开 `python-pptx` 文件时，生成的英文粗体退化为宽字距 `STSong` 伪粗体，与手动键入的粗体不一致。 | 全部元素锁定至 16:9 的 `12×8` 栅格（`EditorialGrid`）；同排混排基线锁（`cg-align-pad`）；真实浏览器 DOM 溢出核检（`R03-DOM-OVERFLOW`）加数学溢出与孤词检测；透明占位星号对齐；落盘钩子 `finalize_pptx_mac_fonts()` 同步 `<a:latin>`、`<a:ea>`、`<a:cs>`、`lang`、`<a:endParaRPr>` 与 `theme1.xml`，英文默认采用 macOS 原生预装全四字重的免费开源字体（`PT Serif` 与 `PT Sans`）。 | **强确定性拦截** |
| **4. 图表不可编辑、整页死图与尺寸出界** | 整页导出为静态图片无法再编辑；文本框架溢出右边界；正文与图注字号过小；强行拉伸低分辨率位图；圆形压扁；炫光插画与简洁版面割裂。 | 主力引擎将论点综合、对比模块、四阶段流程、总分架构与金字塔**全部原生编译为可点击修改的 PowerPoint 矩形、文本框与直角矢量箭头（结构页 `0` 张整页截屏）**，并支持将柱状/折线等数据图直出为右键可改数据的原生 `<c:chart>`；内置严格 `12×8` 边界硬钳位（`0.67–12.67 in` 零出界）、舒适投影字号（封面 `45 pt`、页标 `30 pt`、正文与模块 `14–16 pt`）、`>= 110 DPI` 防拉糊核检（`R03-IMAGE-UPSCALE`）与插画去 AI 味描边重绘（`figure_style: "line_art"`）。 | **强确定性保障** |
| **5. AI 腔、空话套话与备注泄露** | 充斥空洞商业热词（如“赋能”“抓手”“闭环”“赛道”等）、省略小数前导零（`.04`）、滥用杂乱符号、无统计检验支撑乱写“显著”、结论复读标题、流程图塞满“数据收集→模型训练→输出”，甚至把“单一色板、零阴影、自动编译”等制作备注误放进页面页脚。 | 内置中英双语 6 层去 AI 化审计、洁净标点规则、`R06-METAPHOR`、`R06-ECHO-CHAMBER`（防标题复读）、`R06-GENERIC-NODE`（防空洞节点）、`R06-META-LEAK`（拦截制作备注泄露），并在审批交付时输出《数据与文献人工核对清单》。 | **中强拦截（规则可覆盖常见模式，深层文风仍需模型与人把关）** |

---

### 二、坦诚边界：最终产出质量仍然依赖大模型的哪些能力？

本技能可以兜住**排版下限**（保证对齐、不溢出、无卡片阴影杂色、原生可编辑），但一份**真正高水平的学术或答辩演示稿的上限**依然高度依赖底层大模型（以及人类作者输入）的以下 **5 项能力**：

1. **学术问题拆解与评委视角推理能力**
   - **代码做不到的事**：脚本能拦截连续重复版式和“结论复读标题”，但**无法替你判断论文识别策略的薄弱点在哪里、哪张稳健性检验值得单开一页、哪部分背景铺垫应当删减合并**。
   - **模型依赖**：推理能力强的模型能遵循 [评委视角叙事与重排指南](./references/narrative_and_redesign_guide.md)（通过不渲染的 `narrative_brief` 推导评委追问主线与核心瓶颈），把长文压缩为层层递进的答辩逻辑；推理能力较弱的模型若缺少人类大纲，容易产出排版工整但内容平铺直叙的“教科书摘要”。
2. **高密度信息提炼与视觉拓扑匹配能力**
   - **代码做不到的事**：容量预算闸门（`validate_deck_spec.py`）会拒收超长文本，但**决定保留哪 2 个核心系数、舍弃哪 3 句次要铺垫，以及判断某页更适合因果回路图、同色阶梯流程、赢家单元格三线表还是事件研究法置信区间图**，完全取决于大模型的语义压缩与结构抽象能力。
   - **模型依赖**：信息压缩能力较弱的模型为通过字数限制，可能误删关键前提（如样本范围、控制变量或适用边界），或选用无法突出核心发现的图表形式。
3. **长规范遵循与报错循环自修复能力**
   - **代码做不到的事**：`run_strict_pipeline.py` 在任一闸门不通过时会熔断拒交，并打印编号修复清单（通常需 1 至 3 轮迭代修清）。
   - **模型依赖**：这要求模型具备稳定的工具调用与精准局部改错能力——能读懂报错位置、只修 `deck.json` 对应字段而不破坏其余已通过页面。指令遵循较弱的小模型可能在修复循环中反复碰壁、为凑字数擅自改写数据，或忽略主规范转而临场手写绘图脚本。
4. **多模态视觉审稿与构图微调能力**
   - **代码做不到的事**：Gate 4 的数学溢出与浏览器 DOM 碰撞核检已使本技能**在纯文本无视觉模型上也能稳定产出无硬伤稿件**；但更高阶的审美精修——例如判断图内弯箭头与数据峰值的视觉松紧度、微调留白节奏，或手绘自定义专题矢量图——依然依赖**具备多模态看图能力的大模型**主动检查渲染预览图。
5. **事实忠实度与学术诚信底线（完全由人类作者负责）**
   - **代码做不到的事**：质检器会标记 `[AUTHOR INPUT NEEDED]` 并列出提取的统计量与引用清单，但**没有任何本地脚本能核验大模型是否读错回归表某一行、算错百分比变化或虚构某条参考文献**。
   - **职责边界**：所有实证数值、统计检验解读、原图逻辑还原、文献出处以及所在机构或期刊的 AI 使用披露，**始终必须由人类作者做最终核对与把关**（详见 [DISCLAIMER.md](./DISCLAIMER.md)）。

---

### 三、按模型能力分级的人机协同建议

| 使用场景 | 推荐自然语言协作方式 | 预期效果与注意事项 |
|---|---|---|
| **强推理且具备看图能力的模型** | 发论文或大纲 → 选定 4 大色系之一（或让它先出 3 套风格对比图） → 先让它做前 3 页小样确认风格 → 看预览图微调后再出全稿。 | 叙事逻辑、版式节奏与视觉完成度最高；适合直接产出接近学术宣讲或课题答辩水准的初稿。 |
| **轻量、快速或纯文本无视觉能力的模型** | **强烈建议由作者先给出逐页大纲、核心数据与原图** → 明确告知按白名单大纲出前 3 页小样，由后台 5 道硬闸门自动把关并逐条修清报错。 | 可稳定保证对齐、不溢出、无卡片阴影杂色与原生可编辑；但不建议让轻量模型无大纲凭空构思全篇学术叙事。 |
| **存量 PPT 重排（重排模式）** | 先把旧 `.pptx` 发给智能体让它输出结构诊断与增删并拆建议 → 作者确认改稿方案并锁定原图与数据后再重建。 | 避免重排时擅自改坏原图逻辑，或只换皮肤不理顺故事线。 |

---

## 16:9 二维 12×8 栅格定位与作图指南

幻灯片中的每一类元素（主标题在 `R1` 居中、正文从 `R2.5` 起排、主图区 `C1..C8` 与侧栏 `C9..C12` 之间保留 `2g = 0.40 in` 双间隔通道、左下加粗资料来源前缀、右下页码、默认纯白 `#FFFFFF` 画布）均锁定在 16:9 的 `12×8` 二维栅格上：

### 指南一：16:9 页面栅格定位与侧栏字号层级（`R1` / `R2.5` / `2g`）
![16:9 页面栅格定位与侧栏字号规范](./assets/grid_blueprints/blueprint_slide_grid_spec.png)

### 指南二：16:9 页面几何作图规范
![16:9 页面几何作图规范](./assets/grid_blueprints/blueprint_page_geometry.png)

### 指南三：图表几何作图规范
![图表几何作图规范](./assets/grid_blueprints/blueprint_chart_geometry.png)

- **其余 6 张高清版式蓝图**：
  - [主图分栏示范（`empirical_figure_dominant`）](./assets/grid_blueprints/blueprint_hero_figure_split.png) · [三线表与指标示范（`booktabs_table_spread`）](./assets/grid_blueprints/blueprint_hero_table_metrics.png)
  - [版式图谱 1：学术核心（01–06）](./assets/grid_blueprints/blueprint_sheet_01_academic_core.png) · [版式图谱 2：分析推导（07–12）](./assets/grid_blueprints/blueprint_sheet_02_academic_analytical.png) · [版式图谱 3：项目管理矢量（13–17）](./assets/grid_blueprints/blueprint_sheet_03_pm_vectors.png) · [版式图谱 4：多面板、研报与数据叙事（18–28）](./assets/grid_blueprints/blueprint_sheet_04_multipanel_consulting.png)
- **完整版式与图表手册**：[references/layout_and_chart_guide.md](./references/layout_and_chart_guide.md) ｜ **机器可读坐标注册表**：[templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json)

---

## 五阶段清晰工程架构与研报级插画原生引擎（`v8.2.0`）

为彻底消除“脚本职责交叉、双引擎能力割裂、结构页退化为死图截屏与 AI 卡片回潮”等问题，本仓库采用 **5 个职责单一的模块化流水线阶段**（完整架构图与模块映射见 [ARCHITECTURE.md](./ARCHITECTURE.md)），全部挂载在唯一命令 `scripts/run_strict_pipeline.py` 下：

1. **Stage 1 · 资产先行与演讲配时（`scripts/asset_intake.py`）**：直接传入论文 `.pdf` 或旧 `.pptx`，自动无损提取原图、评估投影有效 DPI（标明 `KEEP_ORIGINAL` / `REDRAW_LINEART` / `REBUILD_NATIVE_CHART`），按汇报时长（`--duration 15`）换算建议页数与单页配时，并用本地防撞脸账本（`AppearanceLedger`，可用 `--no-ledger` 关闭）推荐新鲜色系。
2. **Stage 2 · 三方向视觉对比板（`scripts/direction_explorer.py`，`--explore`）**：取封面加 1 页核心实证页，一次并排渲染 3 套差异化学术视觉方向（`direction_board.png`），先拍板再生成全稿。
3. **Stage 3 · 窄桥底线与双轨规范**：将 6 条不可妥协的结果底线与执行手段解耦，强化字段白名单、去 AI 化与防备注泄露闸门。
4. **Stage 4 · 研报级原生可编辑结构语法 + 共享 OOXML 底座（`scripts/ooxml_kit.py`）**：
   - **100% 原生可编辑结构页（零整页死图、零粉底 AI 卡片）**：论点先行综合页（`research_report_synthesis`）、并列对比、多阶段流程、总分架构与金字塔全部以**纯白 `#FFFFFF` 画布 ＋ 实心直角主色抬头条 ＋ 细线直角白底模块 ＋ 原生 OOXML 矢量箭头**直接编译为可点击修改的 PowerPoint 对象；仅真正的实证/统计图（如森林图、事件研究图、桑基图与原始科研照片）以 300 DPI 嵌入。
   - **模块化编辑级扁平插画规范与醒目尺寸下限（`v8.2.0`）**：将“拒绝连续纯文字白框、拒绝怯生生小图标、纯白钢笔线稿零内嵌乱码文字”正式沉淀为技能规范——封面插画 `>= 4.5×5.5 in`、双栏对比插画高度 `>= 1.60 in`（左右横纵比齐平）、四阶段流程线稿 `>= 1.45 in`、综合机理插画 `>= 2.15 in`、杂志跨页伴生图表 `>= 2.80 in`。支持**定制纯白扁平钢笔线稿**（`figure_path`，自动清除近白灰边融入 `#FFFFFF`，含可复用生图提示词蓝本）与 **12 种零依赖单色板内建技术线稿矢量图**（`schematic`），周边全部框体、文字与箭头仍保持 100% 原生可编辑。
   - **原生右键可改数据图表（`--native-charts`）**：对柱状图、折线图、分组对比图与堆叠柱图，直接写入原生 PowerPoint `<c:chart>` 与内嵌数据表（自动套用锁死单色板），合作者右键即可修改数值。
   - **跨引擎克制学术渐进显现（`--reveal --dim-after`）**：双引擎共享同一份 `<p:timing>` 生成器，支持点击逐条显现与前项柔和变灰聚焦。
5. **Stage 5 · 编译后 OOXML 物理复检与离线彩排（`scripts/web_rehearsal.py`，`--web-deck`）**：补齐 HTML→PPTX 编译后物理门禁（校验 `13.333 × 7.500 in` 尺寸、全元素严锁 `0.67–12.67 in` 零右溢、实测字号底线、禁用细竖条卡片与整页死图），除交付 100% 原生可编辑 `.pptx` 外，可一键伴生单文件 100% 离线交互彩排页（键盘翻页、`S` 键演讲备注提词窗与单页倒计时）。

---

## 研报 / 答辩级直角结构语法与六大逻辑图形排版法

本技能彻底清除粉底圆角卡片、左侧彩色细竖条、装饰性菱形与标题下方短横线，统一采用**纯白画布 ＋ 精确 `12×8` 栅格 ＋ 高可读舒适字号 ＋ 原生可编辑直角结构模块**：

- **精确投影字号与边界体系**（16:9 画布实测 PowerPoint 字号）：封面主标题 `45.0 pt`（副标题 `18.0 pt`、作者与场次 `14–15 pt`，零微小装饰标签）、内容页主标题 `30.0 pt`（严锁 `R1` 且右边界不超过 `12.67 in`）、正文与条列 `14.6–16.1 pt`、结构模块正文 `14.2–15.0 pt`、三线表 `13.9–15.0 pt`、跨页主数据 `63–72 pt`，页脚仅保留加粗来源前缀与页码（`11.25 pt`）。
- **六大逻辑关系 × 原生可编辑直角结构体系**（全部锁死单一色板、零整页死图）：

| 逻辑关系 | 图表 / 版式类型 | 适用项数与变体 | 原生结构构造特征 |
|---|---|---|---|
| **论点先行综合** | `research_report_synthesis` | `R2` 论点导语 + 2–3 模块 + `R8` 实心结语条 | 顶部 1–2 条论点导语自适应弹性排版（零重叠），主体为实心主色/强调色直角抬头配纯白细线结构框，底部可选实心主色结论条（`0` 张死图） |
| **并列逻辑** | `editorial_parallel` | `2 项`（`versus`）｜ `3 项`（横向带状）｜ `4–6 项`（`matrix`） | 双栏实心直角抬头配纯白细线框（彻底删除菱形 `VS` 与粉底卡片）；三项采用实心左标块配纯白横向研究条带；四至六项采用 2×2 / 3×2 直角模块网（`0` 张死图） |
| **总分 / 分总** | `editorial_hub` | `2–5 分支`（`diverge` 总→分 ｜ `converge` 分→总） | 纯白细线分支模块配实心编号方标与右对齐指标，经原生直角括弧总线与原生矢量箭头汇入实心抬头综合框（`0` 张死图） |
| **流程演进** | `editorial_process` / `tonal_chevron_flow` | `3–5 阶段` | 横向实心主色/强调色抬头阶段框（底部可选量化产出锚行），阶段间由原生 PowerPoint 箭头直连，底部配实心主色汇总条（`0` 张死图） |
| **金字塔 / 漏斗** | `editorial_pyramid` | `3–5 层级`（`up` 正金字塔 ｜ `down` 筛选漏斗） | 左侧原生渐进宽度的单主色实心阶梯条，经原生右箭头对接右侧纯白细线说明模块（`0` 张死图） |
| **循环互证与杂志跨页** | `editorial_cycle` / `magazine_spread` | `3–5 节点` 或主数据跨页 | 同心双环顺时针弧线循环图配纯白细线焦点框；杂志跨页左栏放 `63–72 pt` 主数据与对照指标，右栏配原生可改图表或三线表 |

---

## 四大精选配色系与三种底面模式

全套演示稿严格遵守规则 04（单一主色阶梯加唯一焦点强调色加中性色，禁用多色杂盘）。日常对话时直接告诉智能体想要的色系名称或具体色板即可（也支持先让它输出三套风格对比图再拍板）：

![四大精选配色系与十九套出版级色板](./assets/palette_families_catalog.png)

| 色系标识 | 默认旗舰（★） | 同系包含色板（共 19 套） | 适用场景 |
|---|---|---|---|
| **`minimalist_monochrome`**（极简画廊炭灰系） | `editorial_monograph`（`#22252A` + `#C43A32`） | `editorial_monograph`★、`slate_monograph`、`crimson_consulting`、`mauve_monograph`、`alpine_violet` | 现代经管实证、数据叙事、咨询汇报、工程极简答辩 |
| **`classic_academic`**（经典学院蓝红系） | `oxford_editorial`（`#162B49` + `#B83A2D`） | `oxford_editorial`★、`grant_cobalt_crimson`、`cobalt_amber`、`burgundy_canon` | 顶刊论文宣讲、学位答辩、基金与课题申报、政策金融报告 |
| **`botanical_archival`**（自然森系与馆藏暖纸系） | `botanical_archive`（`#1B3B32` + `#A65D2E`） | `botanical_archive`★、`lotus_nocturne`、`orchard_spring`、`woodland_glaucous`、`meadow_olive`、`bistre_atelier` | 双碳与气候经济、生命科学、人文建筑、特邀主旨报告（可配暖棉纸底） |
| **`tonal_azure`**（静谧蓝青同色阶系） | `normandy_periwinkle`（`#27478C` + `#3F6CC4`） | `normandy_periwinkle`★、`riviera_celadon`、`fjord_ultramarine`、`lagoon_impressionist` | 70-25-5 高定战略简报、多系列同色阶量化图（自带六级 `chart_ramp`） |

- **三种底面搭配模式**：纯白画廊底（`backdrop_mode: "solid"`，默认）｜ 馆藏棉纸肌理底（`backdrop_mode: "paper_grain"`）｜ 深色扉页或侧栏锚点（封面、章节页设 `dark_canvas: true`，或 1 至 2 页锚点页设 `divider: "sidebar_solid"`）。

---

## 六大自动化硬约束闸门

| 规则 | 核心强制规范 | 自动化执行模块 |
|---|---|---|
| **01 — 开放排版与纯净页脚** | 默认纯白 `#FFFFFF` 画布；禁止圆角卡片、侧边强调色条、重复网格卡片、顶部页眉与运行页脚（仅保留左下加粗资料来源与右下页码），并清空所有图形及主题层阴影（`ppt/theme/theme*.xml`）。 | `build_academic_deck.py`、`html_to_pptx.py`、`audit_pptx_design.py` |
| **02 — 零 AI Slop、零标题横线与零指标堆砌** | 禁止渐变、发光、玻璃拟态、装饰几何图形、胶囊标签、表情与图标泛滥、标题下横线（`R02-TITLE-UNDERLINE`）、三项以上堆砌指标墙（`R02-AI-KPI-STACK`）以及非流程图页面过多杂线（`R02-LINE-CLUTTER`）。 | `validate_deck_spec.py`、`audit_pptx_design.py` |
| **03 — 二维 12×8 栅格、防拉糊与防溢出** | 锁定横纵栅格、`28–32 pt` 主标题、`R2.5` 起排、`2g = 0.40 in` 分栏通道、侧栏层级（`18 / 12.5 / 15 pt`）、投影舒适字号（`R03-MIN-FONT`）、`>= 110 DPI` 防拉糊（`R03-IMAGE-UPSCALE`）、孤词孤行检测（`R03-ORPHAN-LINE`）及防溢出核检（`R03-TEXT-OVERFLOW`、`R03-DOM-OVERFLOW`）。 | `grid_engine.py`、`audit_pptx_design.py`、`html_to_pptx.py` |
| **04 — 单色板同色阶梯、自动中英字族与 macOS 真粗体** | 全套锁定单一主色阶梯加唯一强调色加中性色（`R04-HTML-COLOR-DRIFT` 拦截杂色）；每种文字脚本不超过 2 种免费开源字体（SIL OFL 1.1），英文与混排拉丁默认用 macOS 原生预装全四字重的 `PT Serif` 与 `PT Sans`，落盘同步 `theme1.xml` 与多脚本 XML 节点；自动写入无障碍替代文本（`R04-ALT-TEXT`）并支持可选逐条显现节奏。 | `design_tokens.py`、`html_to_pptx.py`、`build_academic_deck.py` |
| **05 — 国际杂志跨页、六大逻辑图形与 31 版式 / 38 图表** | 禁用正文副标题（`R05-CONTENT-SUBTITLE`）与连续重复版式（`R05-CONSECUTIVE-DUP`）。以**六大逻辑图形（并列、总分、流程、循环、金字塔、杂志跨页）**加 **`composed_grid`** 四维组合范式替代套模板；默认优先走 HTML+SVG 经浏览器渲染输出 100% 原生可编辑 `.pptx`，同时提供零浏览器纯 Python 兜底。 | `run_strict_pipeline.py`、`deck_to_html.py`、`svg_factory.py`、`html_to_pptx.py`、`build_academic_deck.py` |
| **06 — 评委思考协议、防备注泄露与学术去 AI 化** | 内置评委追问思考协议（[narrative_and_redesign_guide.md](./references/narrative_and_redesign_guide.md)）、**制作备注防泄露闸门（`R06-META-LEAK`）**、防标题复读（`R06-ECHO-CHAMBER`）、防空洞流程节点（`R06-GENERIC-NODE`）、中英 6 层去 AI 化审计、去商业隐喻（`R06-METAPHOR`）、小数前导零（`0.04`）及洁净标点规则。 | `audit_slide_text.py`、`validate_deck_spec.py`、`run_strict_pipeline.py` |

---

## 快速安装与自然语言使用

本仓库面向**自然语言驱动的智能体工作流**设计：日常使用时**不需要手写配置文件，也不需要记忆或敲任何命令行参数**——把论文 PDF、大纲文字或旧 `.pptx` 直接发给智能体，用大白话提需求即可，后台的栅格排版、配色锁定与 5 道硬闸门会自动运行。

### 1. 一句话安装（推荐）

直接把本仓库地址发给支持本地技能的智能体，说一句：

> 「帮我把 `https://github.com/andymeng16-hub/clean-academic-pptx` 安装为本地技能，并安装 `requirements.txt` 里的 Python 依赖。」

如果需要手动安装（Python 3.9 及以上）：

```bash
git clone https://github.com/andymeng16-hub/clean-academic-pptx.git \
  ~/.gemini/config/skills/clean-academic-pptx
pip install -r ~/.gemini/config/skills/clean-academic-pptx/requirements.txt
```

> 若使用的智能体技能目录不同，将第一行目标路径替换为你的智能体技能目录即可。

### 2. 日常使用：直接用自然语言对话

安装完成后，只需附上你的素材（论文 PDF、文档大纲或旧 `.pptx`），像下面这样直接提要求：

- **从论文 / 大纲做新 PPT**：
  > 「帮我把这篇论文做成 15 分钟的学术汇报 PPT，配色用经典学院蓝红系，先出前 3 页小样给我看。」
- **拿不准风格时先比选**：
  > 「先不要生成整套，把封面和一页核心结果做成 3 套不同学术风格的对比图让我挑。」
- **重排已有旧 PPT**：
  > 「帮我重排这份旧 PPT，删掉多余页眉页脚、理顺汇报故事线、统一三线表和字号对齐，不要改坏原图和原始数据。」
- **进阶需求（右键改数据 / 逐条显现 / 提词彩排）**：
  > 「柱状图和折线图帮我做成 PPT 里右键可直接改数据的原生图表，要点加点击逐条出现，再顺便生成一个离线彩排提词页。」
- **指定语言或配色系**：
  > 「用极简画廊炭灰系做一版全英文论文宣讲稿，保留原论文里的图 2 和表 3。」

> **自动质量兜底**：智能体在后台调用校验流水线时，若检测到溢出、错位、杂色、AI 套话或字号过小，会自动拒交并按修复清单修正，直到通过全部 5 道检查才会交付最终 `.pptx`。

<details>
<summary>展开查看：手动命令行与开发者调试参考（日常自然语言使用无需关心）</summary>

```bash
# 资产先行：从论文 PDF 提取原图、核检 DPI 并计算演讲配时
python3 scripts/run_strict_pipeline.py paper.pdf -o /tmp/intake --duration 15

# 三方向定调：渲染 3 套学术风格对比板（direction_board.png）
python3 scripts/run_strict_pipeline.py path/to/deck.json -o /tmp/explore --explore

# 正式生成（自动识别中英文与字体，自动路由渲染引擎）
python3 scripts/run_strict_pipeline.py path/to/deck.json \
  -o /tmp/final_deck.pptx --auto-fix --preview-dir /tmp/previews

# 常用可选参数：
#   --list-palettes                 查看 4 大色系（19 套色板）与 3 种底面模式
#   --palette <色系或色板ID>         一键切换色系（minimalist_monochrome / classic_academic / botanical_archival / tonal_azure）
#   --native-charts                 将支持的数据图输出为右键可改数据的原生图表
#   --reveal --dim-after            开启克制点击逐条显现（并柔和变灰已讲要点）
#   --web-deck /tmp/rehearsal.html  同步生成单文件 100% 离线交互彩排页
#   --duration 15                   校验单页配时总和与目标汇报时长偏差
#   --pilot 3 --grid-overlay        先出前 3 页小样并叠加 12x8 栅格线验货
#   --renderer html | python        指定浏览器引擎或零浏览器纯 Python 引擎（默认 auto）

# 重排存量 .pptx（提取图文、审计二维对齐并输出增删并拆调序建议）
python3 scripts/run_strict_pipeline.py existing_draft.pptx \
  -o /tmp/redesign_audit --mode paper_seminar

# 将自定义 16:9 HTML+SVG 直接编译为原生可编辑 .pptx
python3 scripts/run_strict_pipeline.py art_directed.html \
  -o /tmp/final_deck.pptx --palette editorial_monograph --preview-dir /tmp/previews

# 辅助工具：将炫光渐变插画重绘为色板匹配的扁平线稿
python3 scripts/redraw_illustration_lineart.py glossy.png -o lineart.png --palette editorial_monograph

# 仓库规范检查与全量自动化测试
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

</details>

---

## 仓库目录结构

```text
clean-academic-pptx/
├── SKILL.md                               # 智能体执行主规范（窄桥结果契约与双轨流程）
├── ARCHITECTURE.md                        # 五阶段清晰模块化工程架构与脚本职责地图
├── README.md                              # 项目说明文档
├── requirements.txt                       # 一键依赖清单（供安装或智能体自动配置）
├── AI_CONTRIBUTION.md                     # 问题解决与 AI 工程贡献透明披露
├── DISCLAIMER.md                          # 完整法律与学术合规免责声明
├── LICENSE                                # MIT 开源许可证与第三方致谢
├── assets/
│   ├── palette_families_catalog.png       # 16:9 四大色系与十九套色板总览图
│   └── grid_blueprints/                   # 9 张 16:9 栅格定位与几何作图蓝图
├── templates/
│   ├── deck_spec_schema.json              # 严格声明式 deck.json 字段白名单模板
│   └── grid_blueprint_registry.json       # 31 种版式与 38 种图表/逻辑图的机器可读坐标注册表
├── references/                            # 4 份无重叠参考指南：
│   ├── layout_and_chart_guide.md          #   12x8 栅格数学、31 种版式、38 种图表/逻辑图与项目管理矢量
│   ├── visual_and_rendering_guide.md      #   4 大色系 19 套色板、单色阶梯、开源字体、五级方框与渲染链路
│   ├── writing_and_humanizer_guide.md     #   中英 6 层学术去 AI 化、洁净标点、条列语体与三线表规范
│   └── narrative_and_redesign_guide.md    #   评委视角叙事思考协议与存量 PPTX 重排诊断流程
├── examples/
│   └── humanizer_slide_before_after.md    # 幻灯片去 AI 化改写前后对照示例
├── scripts/                               # 职责单一的五阶段构建、盘点、探索、彩排与质检模块
└── tests/
    └── test_skill_suite.py                # 端到端与对抗自动化测试套件
```

---

## 开源许可与致谢

- 本项目基于 **[MIT 许可证](./LICENSE)** 开源发布。
- [references/writing_and_humanizer_guide.md](./references/writing_and_humanizer_guide.md) 与 [scripts/audit_slide_text.py](./scripts/audit_slide_text.py) 中的 6 层学术去 AI 化检查规则借鉴并改编自 [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)（MIT）与 [blader/humanizer](https://github.com/blader/humanizer)（MIT）。

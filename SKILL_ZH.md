# 去 AI 味学术与研报 PPTX 制作与强约束重排 Skill（`clean-academic-pptx` 中文指南）

> 对应英文主入口：[SKILL.md](./SKILL.md) ｜ 版本：`5.0.0`（三轨分层引擎：强模型 HTML+SVG 自由高定 / WorkBuddy `deck.json`→参数化编辑风 SVG+HTML→Playwright→原生可编辑 PPTX / 纯 Python 兜底・单一色板全盘核检・28 版式 / 32 图表与 SVG / 19 色板 / 7 免费开源字配）

---

## 零、Phase 0 先想逻辑与视觉骨相，再写 `deck.json`（真正去 AI 味的核心）

**只删禁用词、去圆角卡片，只能去掉“表面 AI 味”；真正让答辩与学术 PPT 像专家亲手做的，是在写 JSON 之前先按评委视角思考叙述逻辑与信息拓扑。** 每次建稿或改稿前，必读 [references/narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md) 并逐页想清四问（可直接记录在每页不渲染的 `narrative_brief` 思考槽位中）：
1. **评委追问主线与显性瓶颈**：这一页回答评委的哪一个尖锐追问？现有方法到底卡在哪个具体瓶颈（如「计算端瓶颈 vs 材料端瓶颈」或「TWFE 负权重偏误」），而不是笼统写“背景/意义”？
2. **四区不复读分工（`R06-ECHO-CHAMBER` 硬拦截）**：`R1` 主标题定主题路标，`R2` 导读点出核心张力/机制，`R3..R7` 主图展示结构/实证证据，`R8` 底部结论做升维收束或衔接下一页——**严禁把标题或导语换个词在底部再复读一遍**。
3. **按真实逻辑拓扑选图与节点具象化（`R06-GENERIC-NODE` 硬拦截）**：多课题耦合必须画出「并行上游 → 共性中枢 → 下游筛选 → 右侧验证 → 虚线反演」，绝不偷懒排成 4 个孤立格子；流程图每个框必须落到**具体变量、算法步骤、物理机制或量化指标**，严禁写 `"数据收集"`、`"模型训练"`、`"输出结果"` 等空洞套话（缺真实数据时标 `[AUTHOR INPUT NEEDED]`）。
4. **唯一视觉第一落点**：每页只分配 1–2 处二级实心强调色（`<= 5%` 面积）锁死观众第一视线，其余按五级方框语义降级为微底、实描线、虚描线或留白。

---

## 〇·续、WorkBuddy / 低质量 Token 防跑偏铁律（严禁违背）

本 Skill 专为在 **WorkBuddy、本地小模型或低推理 Token 环境**下也能稳定产出出版级 PPT 而设计，所有质量约束均已代码化为 **5 道物理闸门**，模型不得自由发挥：

1. **严禁手写 `python-pptx`，且拿到任何 PPT 先清干净三类噪音**：
   - 模型只允许编写结构化 `deck.json` 并调用唯一闸门脚本，严禁自由发挥。
   - **删净全部页眉页脚（仅保留左下加粗前缀 **`Source:`**/**`Note.`** 与右下页码，`R01-HEADER-CHROME`）+ 纯白默认底色（`#FFFFFF`）**：常规学术与咨询配色一律默认纯白底色；大字号主标题（`28–30 pt`）在 `R1` 垂直居中，正文与主图从 **`R2` 中间 50% 处（`row_mid(2)`）** 起排，左图/表（`C1–C8`）与右栏内容（`C9–C12`）之间留出 **2 倍列间隔（`0.40 in`）** 呼吸通道。
   - **标题下方严禁加横线（`R02-TITLE-UNDERLINE`）**：取消所有主标题与栏标题下方的装饰短线或通栏横线。
   - **任何图形严禁带阴影（`R01-SHADOW` + `R01-THEME-SHADOW`）**：不仅清空所有形状/线条/图片阴影，还自动清空 PPT 主题 XML（`ppt/theme/theme1.xml`）里的默认阴影样式，彻底杜绝 PowerPoint 隐形投影。
   - **有意识的负空间与可选虚线图框（`image_placeholder` / `side_figure_path`）**：封面右侧、核心问题页左栏中段与结论页右上侧默认保留呼吸负空间，严禁硬塞装饰图；若作者需要留出插图/实拍图/二维码位置，可配置 `image_placeholder` 生成无填充、零阴影的细虚线定位框（标注网格与英寸尺寸），或直接用 `backdrop_photo` / `side_figure_path` 插入实图。
2. **三轨分层合法入口（强模型高定 HTML+SVG / WorkBuddy 零风险 `deck.json→HTML+SVG` / 纯 Python 兜底）**：
   ```bash
   # 轨道 B（WorkBuddy / 轻量模型首选，自动检测本机 Chrome）：只写安全白名单 deck.json，Python 确定性生成单一色板编辑风 HTML+SVG 并经 Playwright 转译为 100% 原生可编辑 PPTX
   python3 scripts/run_strict_pipeline.py <deck.json> -o <output.pptx> --renderer auto --html-out <deck.html> --auto-fix --preview-dir <preview_dir>
   # 轨道 A（强视觉模型专用）：直接手写 16:9 单一色板 HTML + 定制 SVG 插画，过 DOM 溢出/反 AI Slop/单色板全盘硬检后编译为原生可编辑 PPTX
   python3 scripts/html_to_pptx.py <deck.html> -o <output.pptx> --palette editorial_monograph --strict --audit-text --preview-dir <preview_dir>
   # 轨道 C（无浏览器沙盒兜底 / 长稿先出 3 页小样）
   python3 scripts/run_strict_pipeline.py <deck.json> -o <pilot.pptx> --renderer python --pilot 3 --auto-fix --preview-dir <preview_dir> --grid-overlay
   # 模式 B（接到已有 .pptx 需要重排版时必先执行）：提取图文表 + 诊断二维对齐缺陷 + 输出故事叙述线增/删/并/拆/调序提案表
   python3 scripts/ingest_pptx_for_redesign.py <input.pptx> --out-dir ./redesign_audit --mode paper_seminar
   ```
   - **存量 PPT 重排版双轨原则**（详见 [references/redesign_and_storyline_protocol.md](./references/redesign_and_storyline_protocol.md)）：严禁对原稿逐页机械照搬；必须同时输出**（1）二维栅格对齐与视觉去噪清单**与**（2）故事叙述线增删并拆调序提案**（识别缺失的识别策略/局限页、多余目录/致谢页、重复页、超载页及逻辑倒序页）；建议新增页严禁编造数据，缺项一律标注 `[AUTHOR INPUT NEEDED]` 请作者确认。
   - `--auto-fix` 仅安全修复纯语法问题（词组首字母大写、前导 `0` 补全如 `.04` → `0.04`、页眉斜线 `01 / 标题` → `01  标题`），**绝不篡改任何数字与引用**。
3. **不达标即隔离销毁（硬熔断机制）**：只要任一闸门存在 `ERROR` 或 `WARN`，脚本**拒绝写出 `<output.pptx>`**，直接删除临时文件并输出编号清晰的 `REPAIR CHECKLIST`。模型必须逐条改完 `deck.json` 重跑，直到输出 **`[DELIVERY APPROVED]`**（退出码 `0`）。
4. **字段与枚举硬白名单（[validate_deck_spec.py](./scripts/validate_deck_spec.py)）**：
   - 严禁模型编造 `cards`、`boxes`、`bg_color`、`color`、`gradient`、`shadow`、`rounded`、`icon`、`badge`、`paragraph`、`summary_banner`、`custom_palette` 等字段，出现即秒拒并提示正确替代版式。
   - **容量预算硬上限**：标题超长（`BUDGET-TITLE-LEN`）、单栏条目超载（`BUDGET-BULLET-COUNT`）、紧凑表超行（`BUDGET-TABLE-ROWS`）在构建前直接拦截；构建后由**数学文本溢出检测（`R03-TEXT-OVERFLOW`）**兜底，即使 WorkBuddy 使用**无视觉能力的纯文本模型**也绝不会交付截断或叠字幻灯片。
5. **不可妥协的学术中性标题、去隐喻与反 AI 硬规则**：
   - **平实中性的学术标题（严禁隐喻与商业热词，`R06-METAPHOR`）**：采用直白易懂的正常学术汇报标题格式，如 `Introduction: Carbon Pricing And Clean Patenting`、`Main Results: Dynamic Treatment Effects`、`Conclusion: Findings And Limitations` 或中文 `引言：城市碳定价与企业绿色专利问题`、`研究框架：数据匹配、计量识别与机制检验`、`基准回归：多估计量稳健性检验`、`结论：主要发现与局限`。**代码硬拦截所有商业/工程隐喻**：`赛道`、`基座/底座`、`引擎`、`跃迁`、`杠杆`（财务杠杆除外）、`锚点`、`画像`、`领跑`、`落地`、`双双突破`、`pillar`、`engine`、`lever`、`anchor`、`bridge`、`drag`、`bottleneck`、`roadmap`。
   - **严禁 3 个以上大字 KPI 堆砌**（`R02-AI-KPI-STACK`）；**非图表页细线 `> 6` 条直接报错**（`R02-LINE-CLUTTER`），用 `C4 / C6 / C8` 整列留白通道分隔模块。
   - **严禁正文/章节页副标题（`R05-CONTENT-SUBTITLE`）**：内容页与章节页只保留唯一一行清晰主标题，不添加副标题；同时内置**孤词寡行检测（`R03-ORPHAN-LINE`）**，一旦段落尾行只孤零零掉下 1 个短英文词（如 `crowd.`）或 1–2 个汉字，自动提示删去 1 个非必要虚词（如 `the`）或精简修饰语使其干净并成均衡的 `N-1` 行。
   - **国际 16:9 投影舒适字号体系与侧边副标题规范（Duarte / WCAG 6× 视距，`R03-MIN-FONT`）**：顶标题 `28.0–32.0 pt`（`R1` 居中单行，严禁顶部副标题），**侧栏主标题 `18.0 pt` ＋ 侧边副标题（`side_blocks.subhead` / `right_subtitle` / `left_subtitle`）`12.5 pt` 强调色粗体 ＋ 侧栏正文 `15.0–15.5 pt`**，精简三线表 `15/14.5 pt`（密表 `13/12 pt`），**图表与流程图内部投影字号（图题 `14.5 pt` / 坐标轴与节点 `12.5 pt` / 刻度数标图例 `11.5 pt` / 副单位 `10.8 pt`）**，底部加粗 `Source:` 与页码 `10.5–11 pt`。
   - **图表去 AI 味三路重绘决策树与五级方框语义语法（`v3.0.0` 核心规范）**：
     - **三路视觉去 AI 味**：（1）实证/量化数据图 → `chart_factory.py` 300 DPI 重绘；（2）AI 腔概念流程图/系统架构图 → 使用 `research_report_synthesis` 版式搭配研报级正交流程图 `research_roadmap_flow`（课题分解/技术路线）或 `mechanism_architecture_flow`（双区机制与协同架构），执行**「`R2` 论点先行（1–2 条导读要点）→ `R3..R7` 正交主图 → `R8` 顶部细线锚定结论（严禁厚重深色底条）」**三段式叙述主线；（3）带渐变高光/彩虹杂色的 AI 插画或实验示意图 → 在 `deck.json` 中设置 **`"figure_style": "line_art"`**（或单独调用 `scripts/redraw_illustration_lineart.py`），自动剥离杂色高光并重绘为与当前色板统一的纯白底主色线稿。
     - **五级方框语义语法（该框就框：要么纯色实心，要么细描线，严禁渐变/圆角/阴影）**：
       - **原生幻灯片级结构框开关与内容紧贴收口（`v4.0.0`）**：通过 `"frame_style": "framed"`（`research_report_synthesis` 与 `team_platform_grid` 默认开启，`two_column_contrast` / `wbs_hierarchy` 支持按页或全局开启）与 `"bottom_takeaway_style": "solid" | "outlined" | "hairline"`，可直接绘制 **90° 直角纯色实心主色/强调色抬头条与底部结论条**＋**纯白底/浅微底细描线分组框**，且框体高度按实际正文自动紧贴收口，彻底消除框内底部大面积死白空洞。极简学术研讨会可设为 `"frame_style": "open"` 恢复全开放无框排版。
       - **现代商科与杂志级数据叙事套件（`v4.0.0–v5.0.1`）**：推荐搭配 `editorial_monograph`（极简炭黑 `#22252A` + 珊瑚红 `#C43A32` + 严格规则 04 主色阶梯＋唯一强调色，全面禁用黄/粉/青/蓝多色杂盘）与 `cjk_modern_sans`（全无衬线 `Noto Sans CJK SC`），支持 **图内弯箭头机制标注（`annotations`）**、**多实体半透明面积波＋实/虚/点差异线型双编码（`area_line_combo`）**、**冷灰结构基准 vs 主色阶/强调色调控项矩形树图（`treemap_drivers`）**、**三线表赢家单元格高亮（`winner_cells` + `entity_rows`）** 及 **3 种多视图联动复合版式**（`regression_visual_split`、`table_chart_diagnosis`、`curve_minibar_dashboard`）。
       - **流程图内五级语义**：全图严格保持 90° 直角、零渐变与零阴影——**一级实心主色**用于模块抬头条与底部收束条（总面积 `<= 15%`）；**二级实心强调色**仅用于核心汇合中枢或关键瓶颈（全页最多 1–2 处、`<= 5%`）；**三级微底框（`table_tint`）**用于下游汇合或平台支撑分组；**四级纯白细描线（`0.90–1.05 pt`）**用于主流程节点（实线）与辅助/反馈节点（虚线）；**五级开放无框排版**用于顶部导读与图注。
   - **原图与图表忠实重绘硬规则（`Rule B-FIG`，严禁擅自魔改原图）**：旧稿重排遇到作者原有图表/流程图/因果回路图时，**严禁改变拓扑结构、严禁把直箭头改弯、严禁随意改变箭头配色语义、严禁把实心高对比徽章（如 `R1`/`B1`/`B2`）改成弱空心圈、严禁删掉作者原有的侧栏量化强调（`side_metrics`/`side_blocks`）**；高清洁净原图优先原样保留，仅在存在重叠/模糊/圆角阴影卡片时执行**忠实重绘**（对齐栅格、统一色板、去圆角/阴影/装饰条、放大可读字号）。
   - **横纵二维栅格双锁**（`R03-GRID-X-OFF` + `R03-GRID-Y-OFF`）：所有模块同时对齐 `C1–C12` 与 `R1–R8`。
   - **对齐 `abs4-management-audit ST-06`**：小数必留前导 `0`（`0.04`，`R06-LEADING-ZERO`）；**全面禁用**正文箭头（`->`/`→`，`R06-ARROW`）、正文/页眉斜线（`/`/`／`，仅留 `dY/dX`、`元/吨`、URL，`R06-SLASH`）、破折号与空格横杠（`—`/`--`/`–`/` - `，`R06-DASH`）、正文分号（仅留 APA 多文献括注，`R06-SEMICOLON`）、句中解释性冒号（`R06-PROSE-COLON`，主标题章节导语如 `Introduction:` / `引言：` 允许）及中英文 AI 套话（*赋能、抓手、闭环、深刻揭示、pivotal、delve、unlocks*、无统计支撑的*显著*）。
   - **认知多媒体与无障碍硬规则（吸收 UCSD Multimedia / Mayer 2009 / Kosslyn 2007）**：
     - **四要点工作记忆上限 + 演讲者备注分流**：单栏严格 `<= 4` 条要点，完整口播稿写入 `speaker_notes`，绝不把讲稿硬塞上屏；图可独立表达时优先通栏主图（减少图文冗余）。
     - **高清禁拉糊（`R03-IMAGE-UPSCALE`）**：所有内容图片有效分辨率硬核检 `>= 110 DPI`（图表引擎 300 DPI 直出），防止低清截图放大失真；严禁纯装饰性“诱惑插图”，仅允许表征性、组织性或解释性图像。
     - **全图自动写入无障碍 Alt Text（`R04-ALT-TEXT`）**：自动在 OOXML `p:cNvPr[@descr]` 写入简洁替代文本（支持手动 `alt_text`，底纹自动标记为装饰图），满足数字分发与读屏无障碍规范。
     - **可选逐条显现与已讲变暗（`progressive_reveal` / `dim_after_reveal`）**：默认关闭（保障 PDF 讲义完整可读）；面向现场演讲或录课开启时自动生成原生 OOXML `<p:timing>` 点击逐条显现（纯瞬显无花哨飞入）并将上一条平滑变淡至当前色板浅灰中性色，聚焦观众视线。
   - **严格二元文本格式**：词组仅限名词短语（英文单词每个首字母大写、无句号）；长句一律采用原生 OOXML `<a:buChar>` LaTeX Beamer 1–2 级悬挂缩进要点（句末带句号）。

---

## 一、28 种二维栅格版式、32 种图表与参数化 SVG、19 套配色速查

### 1. 28 种版式枚举（严禁连续两页重复）
- **学术叙事（12 种）**：`cover_editorial`、`section_monolith`、`thesis_asymmetric_split`、`empirical_figure_dominant`、`booktabs_table_spread`、`equation_derivation`、`two_column_contrast`、`horizontal_ledger`、`kpi_metric_lead`、`matrix_framework`、`timeline_process`、`conclusion_synthesis`
- **项目管理原生矢量（5 种）**：`gantt_roadmap`、`wbs_hierarchy`、`cpm_network`、`raci_matrix`、`stage_gate`
- **多图联动、架构、咨询矩阵、研报答辩与数据叙事复合版式（11 种）**：`multi_panel_charts`、`kpi_architecture_split`、`small_multiples_grid`、`executive_matrix_summary`、`strategy_evidence_split`、`swimlane_strategy_matrix`、`research_report_synthesis`、`team_platform_grid`、**`regression_visual_split`（双栏极简实证拆分：KPI＋悬垂基线柱图＋圆环连线图）**、**`table_chart_diagnosis`（赢家高亮三线表＋实体锁色气泡图＋2×2 诊断微卡片）**、**`curve_minibar_dashboard`（留存衰减曲线＋三层赢家迷你柱图＋实体结论卡）**

### 2. 32 种内置出版级图表与编辑风 SVG 枚举（[scripts/svg_factory.py](./scripts/svg_factory.py) + [scripts/chart_factory.py](./scripts/chart_factory.py)）
- **编辑风参数化 SVG 插画与高定信息图（`v5.0.0` 新增）**：**`editorial_cover_plate`（建筑/科研极简线稿封面插画）**、**`sankey_flow`（三阶段贝塞尔桑基流向图）**、**`thin_ring_donut`（极简细环占比图）**、**`regional_corridor_map`（极简区域走廊打点地图）**
- **ABS 4* 实证计量**：`event_study`、`marginal_effects_jn`、`inverted_u`、`forest_robustness`、`bar_comparison`、`line_series`（支持实体锁色与图内弯箭头 `annotations`）
- **think-cell 与战略评估模型**：`waterfall_bridge`、`stacked_bar_cagr`、`clustered_diff_bar`、`marimekko`、`butterfly_tornado`、`combo_bar_line`、`line_target_band`、`donut_small_multiples`、`harvey_ball_matrix`
- **商科诊断、项目管理、研报流程图与极简信息图**：`area_line_combo`（平滑贝塞尔多实体面积波＋折线＋弯箭头标注）、`radar_multi_dim`、`bubble_matrix`、`treemap_drivers`、`evm_burndown`、`risk_matrix`、`venn_three_way`、`causal_loop_diagram`、`research_roadmap_flow`、`mechanism_architecture_flow`、`hanging_baseline_bar`、`node_link_metrics`、`stacked_winner_minibars`

### 3. 19 套 WCAG 校检配色（`palette`）与 7 套字体组合（`font_pairing`）
- **常规学术、咨询、现代商科与基金答辩（9 套）**：**`editorial_monograph`（极简建筑炭黑 `#22252A` + 珊瑚红 `#C43A32` + 纯白画布 + 严格单一主色阶梯）**、`oxford_editorial`、`crimson_consulting`、`mauve_monograph`、`botanical_archive`、`slate_monograph`、`burgundy_canon`、`cobalt_amber`、`grant_cobalt_crimson`
- **自然建筑色卡（6 套，推荐配 `"backdrop_mode": "paper_grain"`）**：`orchard_spring`、`woodland_glaucous`、`meadow_olive`、`lotus_nocturne`、`bistre_atelier`、`alpine_violet`
- **国际时尚同色系阶色卡（4 套，70-25-5 比例 + `chart_ramp`）**：`riviera_celadon`、`fjord_ultramarine`、`normandy_periwinkle`、`lagoon_impressionist`
- **免费可商用开源字体组合（SIL OFL 1.1，7 套）**：中文现代无衬线推荐 **`cjk_modern_sans`（全套 `Noto Sans CJK SC`，杂志/商科数据可视化利器）**，中文经典衬线混排默认 `cjk_editorial`（`Noto Serif CJK SC` + `Noto Sans CJK SC`），以及 `cjk_source_han`、`cjk_crossplatform`；英文默认 `editorial_serif_sans`（`Source Serif 4` + `Source Sans 3`），以及 `clean_sans`（`Inter`）、`classic_baskerville`（`Libre Baskerville` + `PT Sans`）。所有商用字体授权自负条款详见 [DISCLAIMER.md](./DISCLAIMER.md)。

---

## 二、参考手册与示范模板（按需查阅）

- **三轨 HTML+SVG 美工规范与单一色板核检指南（`v5.0.0`）**：[references/html_svg_art_direction.md](./references/html_svg_art_direction.md)
- **Phase 0 叙述逻辑与视觉思考协议（评委追问主线・写 JSON 前四问・5 大深层 AI 思维病因）**：[references/narrative_logic_and_visual_thinking.md](./references/narrative_logic_and_visual_thinking.md)
- **全部 28 版式 + 32 图表/SVG 标准网格定位与 16:9 可视化蓝图（唯一基准源）**：[references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ 机器可读坐标注册表：[templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json) ｜ 16:9 网格定位图生成脚本：[scripts/render_grid_blueprints.py](./scripts/render_grid_blueprints.py)（预渲染图库位于 `assets/grid_blueprints/`） ｜ 插画描边重绘脚本：[scripts/redraw_illustration_lineart.py](./scripts/redraw_illustration_lineart.py)
- **标准 JSON Schema 与去 AI 化改写对照**：[templates/deck_spec_schema.json](./templates/deck_spec_schema.json)、[examples/humanizer_slide_before_after.md](./examples/humanizer_slide_before_after.md) ｜ **开源免责与学术合规声明**：[DISCLAIMER.md](./DISCLAIMER.md)
- **详细规范文档**：[references/redesign_and_storyline_protocol.md](./references/redesign_and_storyline_protocol.md)（存量 PPT 重排版与叙事线增删协议）、[references/editorial_grid_system.md](./references/editorial_grid_system.md)、[references/layout_archetypes.md](./references/layout_archetypes.md)、[references/color_cards_and_backdrops.md](./references/color_cards_and_backdrops.md)、[references/academic_humanizer_slides.md](./references/academic_humanizer_slides.md)、[references/beamer_and_data_typography.md](./references/beamer_and_data_typography.md)、[references/pm_and_thinkcell_diagrams.md](./references/pm_and_thinkcell_diagrams.md)

# `academic-editorial-ppt`（学术与咨询编辑风 12×8 栅格 PPT Skill 中文说明）

一套专为**学术汇报、学位答辩、基金评审、项目管理与咨询策略重排**打造的中英双语 Swiss 二维栅格 PPT 技能包（`v2.9.0`），内置 **23 版式 + 23 图表标准网格蓝图注册表 + 6 张 16:9 可视化网格定位蓝图**、**纯白默认底色**、**R1 居中大标题＋R2 50% 起排＋C8-C9 双间隔**、**孤词寡行自动检出**与 **WorkBuddy 5 道硬约束闸门**。

- 完整中文执行手册：[SKILL_ZH.md](./SKILL_ZH.md) ｜ 英文主入口：[SKILL.md](./SKILL.md)
- **全部 23 版式 + 23 图表 16:9 可视化网格定位蓝图总表**：[references/grid_layout_and_chart_blueprints.md](./references/grid_layout_and_chart_blueprints.md) ｜ JSON 注册表：[templates/grid_blueprint_registry.json](./templates/grid_blueprint_registry.json) ｜ 蓝图生成器：[scripts/render_grid_blueprints.py](./scripts/render_grid_blueprints.py)
- 存量 PPT 重排与故事叙述线增删协议：[references/redesign_and_storyline_protocol.md](./references/redesign_and_storyline_protocol.md)
- 项目管理与 22 种图表参考：[references/pm_and_thinkcell_diagrams.md](./references/pm_and_thinkcell_diagrams.md)

## 核心能力（`v2.9.0`）
1. **纯白默认底色 + R1 居中大标题 + R2 50% 起排 + C8-C9 双间隔 + 加粗 `Source:` 前缀**：常规学术与咨询配色默认纯白 `#FFFFFF`；主标题放大至 `26–29 pt` 在 `R1` 垂直居中，正文与主图从 `R2` 中间 50%（`row_mid(2)`）起排，图文之间留出 `2 × col_gutter`（`0.40 in`）清爽通道，左下 **`Source:`**/**`Note.`** 前缀自动加粗、后续正文字重不变。
2. **零正文副标题 + 孤词寡行并合检测 + PwC 图内正交栅格与包络对齐**：内容页严格移除副标题（`R05-CONTENT-SUBTITLE`）；`R03-ORPHAN-LINE` 自动捕获段落尾行单孤词并提示精简并成均衡行；同时支持 `grid_cols`/`grid_rows` 图内正交定位（0.00° 横竖直箭头、左右包络齐平 `R03-ENVELOPE-DRIFT`）及第 23 种图表 **PwC 哈维球评估矩阵（`harvey_ball_matrix`）**。
2. **国际 16:9 投影舒适字号体系 + 原图忠实重绘规则（`Rule B-FIG`）**：遵循 Duarte / WCAG 6× 视距标准（主标题 `25–30 pt`、正文舒适区 `15–17 pt`、精简三线表 `14.5–15 pt`、底部来源与页码 `10.5–11 pt`、图表节点 `>= 11.4–12.5 pt`，常规页硬底线 `R03-MIN-FONT >= 12.5 pt`）；旧稿重排严禁魔改原图，保留直箭头、统一箭线配色、实心正圆徽章与作者侧栏量化强调。
2. **拿到任何 PPT 先清空页眉页脚、标题下横线与全图形阴影（硬规则 0）**：不论新建（模式 A）还是旧稿重排（模式 B），一律删除顶部页眉文字、顶部横线、Logo 横幅与底部运行页脚，**仅保留左下角 `source`/`Note.` 与右下角页码（`R01-HEADER-CHROME`）**；彻底取消所有标题下方横线（`R02-TITLE-UNDERLINE`）；同时清除单元素及 `ppt/theme/theme*.xml` 主题层阴影，杜绝 PowerPoint/WPS/Keynote 继承投影（`R01-SHADOW` + `R01-THEME-SHADOW`）。
2. **WorkBuddy / 低质量 Token 五道物理闸门（`run_strict_pipeline.py`）**：严禁模型手写 `python-pptx`；字段与枚举白名单硬校验、单栏容量预算硬锁、`--auto-fix` 纯语法自动纠错、数学文本溢出检测（`R03-TEXT-OVERFLOW`，无视觉模型同样防截断）、`--pilot 3` 三页小样试跑、审批通过自动输出数据与文献终检清单；**不达标直接隔离销毁不写出 `.pptx`**。
3. **存量 PPT 重排双轨诊断（`ingest_pptx_for_redesign.py`）**：接到旧 `.pptx` 时先自动剥离旧页眉、旧运行页脚与角标 Logo（仅提取保留 `source`/`Note.`）及无损图表/文字，同时输出**二维栅格对齐缺陷清单**与**故事叙述线 `ADD / DELETE / MERGE / SPLIT / REORDER` 提案表**（严禁 AI 编造缺失数据，统一标注 `[AUTHOR INPUT NEEDED]`）。
4. **横纵二维 Swiss 栅格双锁 + 零卡片・零线条牢笼・零大字 KPI 堆砌**：全部模块严格锁定 `C1–C12` × `R1–R8`；彻底封杀圆角框、侧边色条卡片、3 个以上大字 KPI 堆砌（`R02-AI-KPI-STACK`）及非图表页 `> 6` 条细线牢笼（`R02-LINE-CLUTTER`）。
5. **23 种开放式版式 + 22 种出版级图表 + 17 套 WCAG 配色**：覆盖 12 种学术叙事、5 种原生矢量项目管理（甘特图/WBS/CPM/RACI/阶段门控）、6 种多图联动与咨询矩阵版式，以及 ABS 4* 计量图、think-cell 商业图、三圆 Venn 图与纯排版无卡片系统动力学因果回路图（`causal_loop_diagram`）。
6. **学术中性标题 + 去隐喻 + `ST-06` 零符号洁净标点**：提倡直白平实的章节导语标题（`Introduction: ...`、`引言：...`），代码硬拦截商业/工程隐喻（`赛道/基座/引擎/跃迁/杠杆/锚点/画像/领跑/落地/pillar/lever/roadmap`）、箭头（`->`/`→`）、正文斜线、破折号、正文分号与中英文 AI 套话，强制保留小数前导 `0`（`0.04`）。

## 6 套零告警内置示范
- 英文学术研讨 9 页：[examples/sample_academic_deck.json](./examples/sample_academic_deck.json)
- 中文学术＋项目管理＋think-cell 12 页：[examples/sample_chinese_academic_deck.json](./examples/sample_chinese_academic_deck.json)
- 项目管理＋think-cell 10 页：[examples/sample_pm_and_thinkcell_deck.json](./examples/sample_pm_and_thinkcell_deck.json)
- 咨询级三维策略矩阵 3 页：[examples/sample_consulting_grid_deck.json](./examples/sample_consulting_grid_deck.json)
- ABS 4* 实证＋绵纸肌理色卡 4 页：[examples/sample_color_card_abs4_deck.json](./examples/sample_color_card_abs4_deck.json)
- 国际时尚 70-25-5 同色系阶 4 页：[examples/sample_fashion_tonal_deck.json](./examples/sample_fashion_tonal_deck.json)

## 快速运行
```bash
pip install python-pptx Pillow matplotlib lxml numpy

# 模式 A：新建 PPT（长稿先 --pilot 3 确认风格，再出全稿）
python3 scripts/run_strict_pipeline.py examples/sample_chinese_academic_deck.json \
  -o /tmp/zh_deck.pptx --auto-fix --preview-dir /tmp/zh_previews --grid-overlay

# 模式 B：接到已有 .pptx 先做对齐与故事线增删诊断
python3 scripts/ingest_pptx_for_redesign.py draft.pptx --out-dir /tmp/redesign_audit --mode paper_seminar

# 重新渲染全部 6 张 16:9 12×8 网格可视化定位蓝图（覆盖全部 23 种版式）
python3 scripts/render_grid_blueprints.py --out-dir assets/grid_blueprints

# 完整性校验与 19 项自动化测试
python3 scripts/validate_skill.py && python3 -m unittest discover -s tests -v
```

# Open-Source Disclaimer, Academic Integrity & Liability Notice

> **English Version** | [中文完整版](#中文完整版开源免责与学术合规声明)
>
> Applicable to `academic-editorial-ppt` (all scripts, grid specifications, blueprint assets, schemas, documentation, and agent prompts in this repository).

---

## English Version

### 1. Software Provided "AS IS" — No Warranty & Limitation of Liability (MIT License)

This project is released as free, open-source software under the [MIT License](./LICENSE). **THE SOFTWARE, SPECIFICATIONS, SCRIPTS, BLUEPRINTS, AND DOCUMENTATION ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED**, including but not limited to warranties of merchantability, fitness for a particular purpose, accuracy, completeness, typographic perfection across all operating systems or presentation software versions, or non-infringement.

In no event shall the authors, maintainers, or copyright holders be liable for any direct, indirect, incidental, special, exemplary, consequential, or reputational damages (including but not limited to rejected manuscripts, failed thesis defenses, declined grant proposals, missed deadlines, corrupted presentation files, commercial contract disputes, or data loss) arising in any way out of the use of, or inability to use, this repository or any presentation generated with it.

### 2. Strictly a Technical Layout & Editorial Aid — Academic Integrity Responsibility

`academic-editorial-ppt` is **strictly a deterministic layout engine, typographic linter, and structural drafting aid**. It does **not** conduct original scientific research, verify empirical causality, replace scholarly peer review, or serve as an author.

Users, researchers, students, and presenters retain **sole and full responsibility** for:

1. **Empirical, Statistical & Factual Accuracy**: Every number, regression estimate, standard error, confidence interval, sample size, equation, unit, source citation, and analytical claim displayed in a presentation.
2. **Authorship, Originality & Copyright Clearance**: Ensuring all text, tables, charts, photographs, and imported figures either belong to the user, are properly licensed, or carry accurate scholarly attribution without plagiarism or copyright infringement.
3. **Institutional, Conference, Funder & Journal AI-Disclosure Compliance**: Many universities, thesis committees, funding agencies (e.g., NSF, ERC, NSFC), conferences, and peer-reviewed journals require explicit disclosure—or impose restrictions—on the use of automated formatting, language-polishing, or AI-assisted tooling. Users must independently verify and comply with all applicable institutional and publisher policies before submitting or presenting outputs.

### 3. Anti-Hallucination & Data Verification Obligation

Although the bundled 5-gate pipeline (`scripts/run_strict_pipeline.py`) enforces structural, typographic, linguistic, and spatial rules and emits a **Data & Citation Verification Manifest**, automated linters **cannot verify the external empirical truth** of user-supplied or LLM-drafted numbers, statistical tests, literature citations, or `[AUTHOR INPUT NEEDED]` placeholders.

Users **must manually verify every statistic, p-value, figure label, equation term, and reference** against their raw regression logs, datasets, and published papers before delivering any presentation. Never present unverified LLM-generated numbers or citations as empirical facts.

### 4. Third-Party Trademarks, Standards & Design References (Non-Affiliation Notice)

Documentation and code comments in this repository reference established typographic traditions, academic standards, diagram conventions, and third-party software purely for **descriptive, educational, and interoperability purposes**, including but not limited to:

- Swiss International Typographic Style, Editorial Design, LaTeX Beamer, LaTeX `booktabs`, and Edward Tufte's data-ink principles;
- Academic journal lists, empirical norms, and cognitive multimedia literature (e.g., ABS / AJG, UTD24, FT50, APA citation style, Richard Mayer's _Multimedia Learning_, Stephen Kosslyn's _Clear and to the Point_, and UC San Diego Multimedia Services best-practice guidelines);
- Visual chart and consulting presentation conventions (e.g., think-cell style bridges/bars, Harvey-ball evaluation matrices, Strategy& / PwC style envelope alignment);
- Presentation and AI agent software (e.g., Microsoft PowerPoint, Apple Keynote, LibreOffice Impress, WPS Office, Google Antigravity, WorkBuddy, Claude Code, Codex).

All trademarks, service marks, and brand names belong exclusively to their respective owners. **This project has zero affiliation with, sponsorship from, endorsement by, or official relationship with any of the above organizations, publishers, consulting firms, or software vendors.**

### 5. No Professional Advice (Legal, Financial, Regulatory, or Strategic)

Nothing in this repository—including project-management templates (Gantt, WBS, CPM, RACI, Stage-Gate), consulting matrix layouts, or chart generators—constitutes legal, financial, tax, accounting, regulatory, investment, or management consulting advice. Users assume full responsibility for decisions made based on presentations built with this tool.

### 6. Local Execution, Confidentiality & Privacy Notice

All Python scripts in `scripts/` execute **locally** on the user's machine and do not include telemetry, analytics, or hidden outbound network calls. However, when this skill is loaded into an external cloud-hosted LLM or AI agent platform, any text, manuscript draft, or `.pptx` content passed into that model is governed by that third-party provider's privacy policy and terms of service.

**Users handling confidential client decks, NDA-protected materials, unpublished peer-reviewed manuscripts, personal data, or export-controlled research must sanitize sensitive data or run strictly on approved local/enterprise environments.**

### 7. Third-Party Dependencies & Open-Source Attribution

- Runtime Python packages (`python-pptx`, `Pillow`, `matplotlib`, `lxml`, `numpy`) are governed by their respective open-source licenses.
- The 6-layer academic prose humanization audit rules in `references/academic_humanizer_slides.md` and `scripts/audit_slide_text.py` adapt and build upon the open-source methodologies of `AIScientists-Dev/academic-humanizer` (MIT License) and `blader/humanizer` (MIT License).
- Font rendering fidelity depends on the fonts installed on the user's operating system (e.g., Georgia, Helvetica Neue, Songti SC, Hiragino Sans GB, PingFang SC, Noto Serif/Sans CJK); substitute fonts may cause subtle line-wrapping differences across macOS, Windows, and Linux. Always inspect rendered slides in your target projection environment before presenting.

---

## 中文完整版：开源免责与学术合规声明

本声明适用于 `academic-editorial-ppt` 仓库内的全部代码脚本、网格蓝图、图片资源、JSON Schema、参考文档与智能体提示词规范。使用、复制、修改或分发本项目即视为您已阅读、理解并同意以下条款。

### 一、开源“按原样”提供与责任限制（MIT 协议）

本项目依据 [MIT 开源协议](./LICENSE) 免费公开提供。**本项目的所有软件代码、网格规范、可视化蓝图与文档均按“原样”（AS IS）提供，不附带任何明示或默示的担保**，包括但不限于适销性、特定用途适用性、数据准确性、跨操作系统/跨演示软件渲染完全一致性或不侵权担保。

在任何情况下，项目作者、维护者或版权持有人均不对因使用或无法使用本项目及其生成的演示文稿而产生的任何直接、间接、附带、特殊、惩罚性或后果性损害承担法律或经济责任（包括但不限于论文退稿、答辩未通过、基金申报未获批、会议延误、文件损坏、商业交付争议或数据损失）。

### 二、技术排版辅助属性与学术诚信主体责任

`academic-editorial-ppt` **严格定位于确定性版式排版引擎、视觉质检工具与文字规范辅助器**，不具备原创科研能力，不替代同行评审，亦不构成论文或报告作者。

使用者（研究者、学生、顾问或汇报人）对最终演示文稿承担 **100% 独立且全部的责任**，包括但不限于：

1. **实证数据与结论真实性**：自行核实全部统计数字、回归系数、标准误、置信区间、p 值、样本量、数学公式、单位、图表标注与文献出处。
2. **原创性与知识产权合规**：确保全部文字、表格、图表、照片及导入素材均拥有合法著作权或已获得授权，并规范标注学术来源，不构成抄袭或版权侵权。
3. **高校、期刊、会议与基金委 AI 披露合规**：不同高校学位委员会、学术期刊、国际会议及资助机构（如国家自然科学基金、NSF、ERC 等）对自动化排版、语言润色或 AI 辅助工具有不同的披露与限制要求。使用者须在提交或公开汇报前，自行查阅并严格遵守所属机构及目标期刊/会议的最新规定。

### 三、反幻觉与人工终检义务

尽管内置的五道物理闸门（`scripts/run_strict_pipeline.py`）会自动执行二维栅格、字号溢出、去卡片阴影与标点风格审查，并在审批通过时输出《数据与文献核对清单》，但**自动化规则校验无法判断外部经验事实的真伪**。

使用者在公开汇报或交付前，**必须逐一对照原始回归日志、真实数据集与原始文献核验全部数字、显著性标记、公式符号、文献引用及 `[AUTHOR INPUT NEEDED]` 占位项**，严禁将未经核实的大模型生成内容直接作为研究结论使用。

### 四、第三方商标、设计流派与软件名称的无关联声明

本项目文档与代码注释中提及的国际设计流派、学术标准、图表范式及第三方软件名称仅用于**说明通用设计方法、学术规范或软件兼容性**，包括但不限于：

- 瑞士国际平面设计网格（Swiss Grid）、编辑式设计（Editorial Design）、LaTeX Beamer、LaTeX `booktabs` 及 Tufte 信息可视化原则；
- 学术期刊目录、实证写作规范与认知多媒体学习文献（如 ABS / AJG、UTD24、FT50、APA 格式、Richard Mayer《多媒体学习》、Stephen Kosslyn 认知演示原则及 UC San Diego 多媒体设计指南）；
- 商业与战略图表表现形式（如 think-cell 风格桥图/差异柱图、哈维球评估矩阵、PwC / Strategy& 风格包络对齐范式）；
- 演示软件与智能体平台（如 Microsoft PowerPoint、Apple Keynote、LibreOffice Impress、WPS Office、Google Antigravity、WorkBuddy、Claude Code、Codex）。

上述所有商标、商号与产品名称均归各自权利人所有。**本项目与上述任何机构、期刊出版商、咨询公司或软件厂商均无任何隶属、赞助、授权、背书或官方合作关系。**

### 五、非专业咨询意见声明

本项目提供的项目管理模板（甘特图、WBS、CPM、RACI、阶段门控）、咨询矩阵版式与图表脚本均不构成任何法律、税务、财务、审计、投资或管理咨询专业意见。任何基于输出文稿作出的学术、商业或决策行为，其风险均由使用者自行承担。

### 六、本地执行、数据脱敏与保密安全提示

`scripts/` 目录下的全部 Python 脚本均在用户**本地环境执行**，不包含任何遥测统计、埋点上报或隐蔽联网外传逻辑。但当您将本 Skill 挂载至第三方云端大模型或智能体平台使用时，您输入模型的未发表手稿、原始数据或客户 `.pptx` 文件将受该平台自身的隐私条款约束。

**如涉及保密协议（NDA）客户材料、未公开评审论文、个人隐私数据或涉密科研数据，请务必先做脱敏处理，或仅在经合规审批的本地/企业私有模型环境中运行。**

### 七、第三方开源依赖与字体跨平台说明

- 项目依赖的第三方开源 Python 库（`python-pptx`、`Pillow`、`matplotlib`、`lxml`、`numpy`）分别遵循其各自开源许可协议。
- 本项目文字去 AI 化六层审查方法论改编并致谢于 MIT 协议开源项目 `AIScientists-Dev/academic-humanizer` 与 `blader/humanizer`。
- 实际投影与换行效果依赖操作系统本地已安装字体（如 Georgia、Helvetica Neue、Songti SC、Hiragino Sans GB、PingFang SC、Noto Serif/Sans CJK）；在 macOS、Windows 与 Linux 之间迁移打开 `.pptx` 时可能因字体回退产生轻微换行差异，正式汇报前请务必在目标放映设备上全屏复核。

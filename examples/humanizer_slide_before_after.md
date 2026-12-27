# Before / After Slide Humanization Examples (`humanizer_slide_before_after.md`)

Demonstrates Rule 06 in practice: stripping AI tells (Layers 1–4 & 6) while converting messy slide copy into **Every-Word-Capitalized Nominal Phrases** and **LaTeX Beamer Bulleted Long Sentences**.

---

## Example 1 — Empirical Seminar Slide (Paper Mode: `paper_seminar`)

### Before (AI-Slop Prose Paragraph + Weak Title + Unbacked Claims)
> **Slide Title:** Understanding the impact of carbon pricing on green innovation
>
> In recent years, carbon pricing has attracted increasing attention as a pivotal policy tool. In this paper, we delve into this crucial problem and demonstrate through extensive experiments that municipal carbon pricing significantly outperforms prior voluntary programs — paving the way for a transformative paradigm shift that unlocks seamless corporate sustainability. Notably, it is worth noting that our novel framework bridges the gap in the literature.

**Violations Flagged by `audit_slide_text.py`:**
- `R06-PHRASE-CASE`: Slide title uses sentence case (`the`, `impact`, `of`, `carbon`, `pricing`, `on`, `green`, `innovation`).
- `R06-PROSE-PARAGRAPH`: Bare narrative paragraph outside LaTeX Beamer bullet structure.
- `R06-L1-TELL`: `pivotal`, `delve`, `seamless`, `unlocks`, `paradigm shift`, `it is worth noting`, `paving the way`.
- `R06-EMDASH`: Contains `—`.
- `R06-L2.5` / `L2.3` / `L2.10` / `L4`: `In recent years`, `extensive experiments`, `Notably`, `significantly` without p-value/test.

### After (Every-Word-Capitalized Phrase Title + Humanized LaTeX Beamer Bullets)
> **Slide Title (Phrase):** `Municipal Carbon Pricing Raises Clean Patenting By 14.6%`
>
> - `▸` **Identification Strategy:** Cohort-specific difference-in-differences across 142 municipalities removes negative weighting present in standard two-way fixed effects (Callaway & Sant'Anna, 2021).
>   - `–` Pre-treatment coefficients stay within ±0.012 log points over four lead years (joint Wald test p = 0.72).
> - `▸` **Baseline Magnitude:** Regulated manufacturers increase clean patent applications by 14.6% over four post-adoption years relative to matched never-treated peers (p < 0.01, Table 2).
> - `▸` **Mechanism Scope:** Total patent output shifts by less than 1.8% (p = 0.41), indicating reallocation of existing R&D budgets rather than net expansion.

---

## Example 2 — Funding Proposal Defense Slide (Grant Mode: `grant_proposal`, Layer 6)

### Before (Vague Importance + Method-as-Aim + Domino Dependency)
> **Slide Title:** Specific aims of the proposal
>
> Early sepsis detection is an extremely important problem with a wide range of clinical applications. Aim 1: Apply transformer models to ICU data. Aim 2: Extend Aim 1 to multi-site hospital datasets. Aim 3: If Aims 1 and 2 succeed, deploy a groundbreaking clinical pilot.

### After (Outcome-Framed Parallel Aims + Backed Feasibility, Layer 6)
> **Slide Title (Phrase):** `Three Parallel Aims For Calibrated Early Sepsis Warning`
>
> - `▸` **Aim 1 (Calibration Bounds):** Establish the detection-versus-false-alarm frontier on retrospective ICU cohorts (N = 42,000), building on our preliminary single-site prototype (Fig. 1).
> - `▸` **Aim 2 (Multimodal Fusion):** Determine whether combining continuous vital-sign trajectories with routine labs advances warning lead time, and identify patient subgroups where fusion helps or harms.
> - `▸` **Aim 3 (Cross-Site Transfer):** Quantify alert calibration drift on two prospectively held-out partner hospitals (support letters attached) independently of Aim 2 feature fusion.

---

## Example 3 — Chinese Academic Defense Slide (中文学术汇报)

### Before (中文 AI 套话 + 散文段落)
> **标题:** 近年来数字化转型对企业创新绩效的赋能机制研究。
>
> 近年来，随着数字经济的快速发展，企业数字化转型引发了广泛关注。本研究深刻揭示了数字化转型不仅促进了技术升级，更全面助力企业构建创新闭环，具有重要意义，并填补了现有研究的空白。实证结果表明转型显著提升了创新产出。

### After (名词性短语标题 + 去 AI 味 Beamer 长句)
> **标题 (Phrase):** `企业数字化转型与 Patent Quality 提升的因果机制`
>
> - `▸` **识别策略：** 借助 2015 至 2022 年省级工业互联网试点准自然实验，采用交错双重差分模型估计政策净效应（N = 24,180 家企业-年）。
>   - `–` 政策实施前三年平行趋势检验系数均不显著（联合 F 检验 p = 0.68）。
> - `▸` **基准结果：** 试点地区制造企业的发明专利前向引用次数在政策后三年提高 11.4%（p < 0.01，表 3 第 2 列）。
> - `▸` **作用渠道：** 研发人员跨部门协作网络密度解释了 43% 的主效应，而单纯硬件资本开支无稳健中介作用（p = 0.44）。

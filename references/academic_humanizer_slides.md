# Academic Humanizer & Binary Text-Form Protocol for Slides (`academic_humanizer_slides.md`)

Enforces **Rule 06**: zero AI-sounding prose, mandatory self-correction via the **6-Layer Academic Humanizer** (adapted from `AIScientists-Dev/academic-humanizer`, MIT), and strict restriction of all slide copy to **Every-Word-Capitalized Phrases** or **LaTeX Beamer Bulleted Long Sentences**.

---

## 1. The Strict Binary Text-Form Rule

Slide copy MUST NOT contain conversational narrative paragraphs, informal marketing copy, or unbulleted sentences. Every content text block belongs strictly to **Form A** or **Form B**:

### Form A — Nominal Phrase (`phrase`)
- **Where used**: Slide titles, cover subtitles, section headers, column headers, ledger row labels, timeline milestone titles, diagram node labels, table headers, and compact phrase-only lists.
- **Hard Capitalization Rule**: **Every alphabetic English word MUST begin with an uppercase letter** (`Every-Word Capitalization` — including short prepositions, articles, and conjunctions such as `Of`, `In`, `On`, `To`, `For`, `By`, `With`, `And`, `The`, `Under`, `Via`).
  - *Correct*: `Causal Effect Of Carbon Pricing On Firm Patenting`
  - *Correct*: `Staggered Difference-In-Differences Identification`
  - *Wrong*: `Causal effect of carbon pricing on firm patenting` (sentence case)
  - *Wrong*: `Causal Effect of Carbon Pricing on Firm Patenting` (lowercase `of`, `on`)
  - *Wrong*: `We estimate the causal effect of carbon pricing.` (full sentence — must be Form B!)
- **Hyphenated Compounds**: Capitalize each alphabetic segment (`Pre-Treatment Parallel Trends`, `Cross-Sectional Heterogeneity`).
- **Narrow Scientific Exceptions**: Standard statistical/math variables and Latin abbreviations (`p`, `t`, `n`, `k`, `et al.`, `vs.`, `ms`, `km`, `pp`, `bps`, `p-Value`, `t-Stat`, `mRNA`, `arXiv`) remain case-accurate when used as notation.
- **Chinese / Bilingual Phrases**: Crisp nominal phrases (2–12 characters, zero trailing `。`, zero conversational fillers like `关于...的深入探讨`); any embedded English words MUST still obey Every-Word Capitalization (`基于 Staggered DiD Of Policy Shocks 的识别框架`).
- **No Terminal Period**: Never place `.` or `。` at the end of a phrase.
- **Plain, Neutral Academic Slide Titles (`R06-METAPHOR`)**: Write clear, matter-of-fact section-signpost titles (`Introduction: Municipal Carbon Pricing And Clean Patenting`, `Empirical Model: Cohort-Specific Difference-In-Differences`, `Main Results: Dynamic Effects On Clean Patenting`, `Conclusion: Findings And Limitations`; Chinese `引言：...`, `研究框架：...`, `基准回归：...`, `结论：...`). **Strictly avoid consulting, VC, and engineering metaphors** (`pillar`, `engine`, `lever`, `anchor`, `bridge`, `drag`, `bottleneck`, `roadmap`, `playbook`, `flywheel`, `赛道`, `基座/底座`, `引擎`, `跃迁`, `杠杆` except literal `财务杠杆`, `锚点`, `画像`, `领跑`, `落地`, `双双突破`).

### Form B — Long Academic Sentence (`beamer_bullet`)
- **Where used**: All explanatory statements, empirical findings, methodological arguments, literature critiques, hypotheses, and takeaways containing a finite verb / complete clause.
- **Mandatory LaTeX Beamer Format**:
  - **Never render a long sentence as a plain paragraph.** Every long sentence MUST sit inside a structured Beamer bullet list with hanging indentation (`marL = 0.24 in`, `indent = -0.24 in`).
  - **Level 1 (`▸`)**: Optional bold Every-Word-Capitalized Lead-In Phrase + colon, followed by ONE concise, evidence-bound sentence (`10–28` English words, or `15–48` Chinese characters) ending in `.` (or `。`).
    - *Example*: `▸ Identification Strategy: Staggered adoption across 142 municipalities permits cohort-specific event-study estimation without forbidden comparisons (Callaway & Sant'Anna, 2021).`
  - **Level 2 (`–`)**: Optional indented sub-bullet (`marL = 0.46 in`, `indent = -0.20 in`) giving the quantitative evidence, robustness check, or boundary condition.
    - *Example*: `– Pre-trend coefficients stay within ±0.02 standard deviations over four pre-treatment quarters (p = 0.64).`
- **No Mixing**: Never mix unpunctuated phrases and full punctuated sentences at the same bullet level.
- **Strict `ST-06` Clean Punctuation (Aligned with `abs4-management-audit`)**:
  - **Zero Arrows (`R06-ARROW`)**: Never write `->`, `<-`, `<->`, `→`, `←`, `↔`, or `⇒` in slide prose (write *"Critical activities A1, A2, A4, and A6"* instead of *"A1 -> A2 -> A4 -> A6"*).
  - **Zero Prose/Decorative Slashes (`R06-SLASH`)**: Never write `/` or `／` in kickers (`01  Title`, not `01 / Title`), timings (`ES 0.0, EF 4.0, Float 0.00`), or word pairs (`proceed or halt`, not `Go/No-Go`). Permitted strictly for math derivatives (`dY/dX`), unit rates (`元/吨`), URLs, and numeric dates (`2025/04`).
  - **Zero Dash Crutches (`R06-DASH`)**: Never use em-dashes (`—`), double-hyphens (`--`), en-dashes (`–`), or spaced hyphens (` - `) in prose; recast with commas, periods, or Level-2 sub-bullets.
  - **Zero Prose Semicolons (`R06-SEMICOLON`)**: Split independent clauses into crisp sentences ending with periods (`;` permitted solely inside APA parenthetical multi-work citations).
  - **Zero Mid-Sentence Explanatory Colons (`R06-PROSE-COLON`)**: Use plain clauses inside bullet bodies (formal labels such as Beamer `lead_in`, `Hypothesis 1:`, `Note:`, ratios, and URLs remain permitted).

---

## 2. Mandatory 4-Step Self-Correction Workflow (Academic Humanizer)

Before building any `.pptx`, execute this loop on every slide in `deck.json`:
1. **Scan**: Run `python3 scripts/audit_slide_text.py <deck.json>` to flag every AI tell, over-claim, unbacked claim, clause-stacked sentence, capitalization miss, and bare paragraph.
2. **Audit**: Inspect each flagged span against Layers 1–4 (and Layer 6 for grant talks).
3. **Rewrite**: Strip tells, tie every claim to its number/figure/table/citation, enforce strict Phrase or Beamer format, and verify **100% preservation of numbers, equations, construct labels, and cite keys**.
4. **Re-Verify**: Re-run `audit_slide_text.py` until **0 errors** remain; report a compact change log of patterns fixed.

---

## 3. Six-Layer Academic Humanizer Rules (Adapted for Slides)

### Layer 1 — General AI-Tell Catalog (Strip Completely)
- **Inflated / Promotional Lexicon**: *delve, underscore, intricate, tapestry, testament, landscape (abstract), pivotal, showcase, foster, leverage (filler), realm, seamless, groundbreaking, transformative (paper mode), vibrant, rich, cutting-edge, holistic, synergy, paradigm shift, game-changer, unlock, empower*.
- **Superficial `-ing` Participial Tails**: `", highlighting..."`, `", underscoring..."`, `", demonstrating..."`, `", paving the way for..."`, `", revealing the intricate..."` — cut or replace with a concrete evidence clause.
- **Copula Avoidance**: `"serves as"` / `"acts as"` / `"stands as"` → `"is"`.
- **Negative Parallelisms**: `"not just X, but Y"`, `"not merely X, but also Y"`, `"not only X, but Y"` → state the direct factual mechanism.
- **Rule-of-Three Padding**: Listing three near-synonymous adjectives/nouns (`"robust, scalable, and efficient"`) without metrics → replace with exact measured properties.
- **Elegant Variation**: Rotating synonyms for one defined construct across slides → keep **one canonical construct label** throughout.
- **Filler Openers & Em-Dashes**: Cut `"it is worth noting that"`, `"in order to"`, `"in essence"`, and remove **all em-dashes (`—`)**.
- **Chinese Academic AI-Slop Blacklist**: 赋能, 抓手, 闭环, 全面助力, 深刻揭示, 具有重要意义, 具有深远影响, 近年来，随着...的快速发展, 综上所述, 不仅如此，更..., 前所未有的, 里程碑式, 显著提升 *(without number/p-value)*, 极大促进, 广泛关注, 填补了...的空白 *(replace with specific prior limitation)*.

### Layer 2 — Academic AI Tells (Remove or Tighten)
| Code | Pattern | Watch Words | Slide Fix |
|---|---|---|---|
| `L2.1` | Over-Claiming Verbs | *prove, guarantee, universally, confirm, establish* (empirical); *significantly* without test/p-value | Use calibrated verbs (*shows, indicates, estimates, increases by X pp, p < 0.01*). |
| `L2.2` | Significance Hype | *paves the way, crucial/pivotal step, revolutionize, opens new avenues, sheds light on, paramount importance, bridges the gap* | Name the exact failure mode, bias, or empirical mechanism resolved. |
| `L2.3` | Empty Intensifiers | *extensive, comprehensive, thorough, wide range of, numerous, various, plethora* | State exact counts (*three datasets*, *142 cities*, *six robustness checks*). |
| `L2.4` | Novelty Padding | *novel* repeated, *to the best of our knowledge*, *for the first time* | Contrast directly with closest named baseline or estimator. |
| `L2.5` | Formulaic Openers | *In recent years...*, *With the rapid development of...*, *Despite recent advances...* | Open immediately with the structural problem or identification puzzle. |
| `L2.6` | Stacked Connectives | Consecutive bullets starting with *Moreover, Furthermore, Additionally, In particular* | Let Beamer lead-in phrases carry structure; delete filler connectives. |
| `L2.7` | Cliché Contributions | *"We propose a novel method and conduct extensive experiments."* | State quantified result per contribution (`+4.2 pp`, `0.91 AUROC vs. 0.86`). |
| `L2.8` | Citation Dumping | `[3, 7, 9, 12, 15]` without differentiation | Name 1–2 closest studies and state the exact divergence. |
| `L2.9` | Vague Hedging | *somewhat, relatively, fairly, to some extent, quite, largely* | Quantify or delete. |
| `L2.10` | Boilerplate Emphasis | *Notably, Importantly, It should be emphasized that, Crucially* | Delete; let the metric or contrast speak. |
| `L2.11` | Clause-Stacked Sentences | `> 28–30` English words or `>= 3` chained subordinate clauses (`which ... while ... with ...`) | Split into Level 1 Beamer claim + Level 2 supporting sub-bullet. |

### Layer 3 — Scholarly Preservation (DO NOT Over-Correct)
- **Preserve calibrated evidence-tied hedging**: Keep *suggests, is consistent with, indicates, appears to* when uncertainty is genuine. Never inflate *suggests* into *proves*.
- **Preserve legitimate academic voice**: First-person plural (*we*), technical passive voice (*"Samples were normalized to total protein."*), exact construct names, mathematical symbols, equations, sample sizes, coefficients, p-values, and citations stay **100% intact**.

### Layer 4 — Claim-Evidence Discipline
Every empirical Beamer bullet must pass two checks:
1. **Evidence Pointer**: Tied to a number, attributed range (`2–6%`), statistical test (`p < 0.01`), Table/Figure reference, or specific citation.
2. **Verb Calibration**: Verb strength never exceeds identification strength (associational evidence ≠ causal claim; three benchmarks ≠ universal superiority). Lead comparisons against the **strongest** baseline.

### Layer 5 — Venue & Voice Calibration
- **CS / ML (NeurIPS, ICML, ICLR)**: Terse, metric-forward, method-vs-strongest-baseline bullets.
- **Management / Economics (AMJ, SMJ, AER, QJE)**: Identification-forward, exact estimator + clustering level + mechanism vs. rival explanation.
- **Natural Sciences / Medicine (Nature, Science, NEJM)**: Clear biological/clinical question, exact effect size + confidence interval + sample `N`.

### Layer 6 — Grant / Funding Pitch Mode (`--mode grant_proposal`)
When presenting NSF, NIH R01/K, or NSFC funding defenses:
- **Keep calibrated vision & ambition** (*long-term goal, foundational framework*) instead of flattening vision to paper register.
- **Front-load the score in Slides 1–3**: Hook (concrete cost of gap) → Central Hypothesis (falsifiable, not hedged) → Parallel, non-dominoed Aims (`Aim 1–3`, outcome-framed rather than method-as-aim) → Payoff.
- **Enforce Claim ↔ Feasibility**: Pair every ambitious claim with real preliminary data, prior publication, classical theoretical anchor, or named partner — NEVER fabricate preliminary results or collaborators.

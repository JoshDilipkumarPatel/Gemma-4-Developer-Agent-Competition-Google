# Theme 5 — Agent Failure Analysis, Benchmark Validity, and Evaluation Methodology
### Deep-dive extension to [priorart.md](priorart.md) for Kaggle 149921 (*Gemma 4 Developer Agent*)

> **Relationship to priorart.md.** This file does **not** repeat sections 1–6 of [priorart.md](priorart.md). It *extends* §1.4–1.6 (protocol), §2.1–2.6 (scaffolds), §3.4 (selection) and §6 (throughput), and it **corrects three things priorart.md got wrong or left UNVERIFIED**: the SWE-bench Verified framing, the identity of its "contamination paper", and the true denominator of this competition's public leaderboard. Sources are primary (arXiv, OpenAI, SWE-bench.com, Epoch AI, this repo's kaggle_raw/). Everything numeric is quoted in-line. [UNCERTAIN] marks claims I could not verify against a primary source in this session.
>
> **Status.** Written 2026-10-12. arXiv IDs dated 2026 exist and are cited; the field moved substantially between priorart.md's sources and now, mostly *against* the naive "benchmark score = capability" reading.

---

## 0. The twelve measured facts that should change what we do

| # | Fact (measured) | Implication for us | Source |
|---|---|---|---|
| 1 | **This competition's public LB is exactly 58 tasks.** Observed display scores are exactly `floor(k/58·100)/100` for k = 0…14. The 2503-team score histogram is *perfectly* reproduced by n=58 truncation. | 1 task = 1.724 pp; **every rank below ~26th is inside the noise band** (see §8). | Measured from [leaderboard.json](../../evidence/api/leaderboard.json) in §1 |
| 2 | **The top 26 teams (1.0 %) are >=0.20 = 12/58; the median team is 7/58 = 0.12; 146 teams (5.8 %) score 0.** | The task is brutally hard and most submissions are near the floor. A 3-task gain moves ~1000 ranks. | Same |
| 3 | **OpenAI deprecated SWE-bench Verified (2026-02-23):** "*increasingly contaminated; we recommend SWE-bench Pro*". Its audit found **>=59.4 %** of the failing subset used tests that rejected functionally correct fixes (27.6 % of the set audited). | Verified-style numbers can no longer be used as the paper's ground truth. | [OpenAI, 2026-02-23](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) ([zh-Hans mirror](https://openai.com/zh-Hans-CN/index/why-we-no-longer-evaluate-swe-bench-verified/)) |
| 4 | **Solution leakage + weak tests:** 32.67 % of SWE-agent+GPT-4's "successes" had the fix in the issue/comments; 31.08 % passed on weak or mis-targeted tests. Filtering dropped SWE-agent+GPT-4 from **12.47 % → 3.97 %**. | Issue text contains the answer often enough to be a deliberate asset, and a "pass" is weak evidence. | [SWE-Bench+, 2410.06992](https://arxiv.org/abs/2410.06992) |
| 5 | **7.8 % of plausible patches fail the developer's own tests; 29.6 % are behaviourally divergent from the gold patch; 66.6 % of divergent patches are certainly incorrect.** | PASS/FAIL is an optimistic proxy for correctness; always report both. | [2503.15223](https://arxiv.org/abs/2503.15223) |
| 6 | **n_eff collapse:** on Verified, over 134 submissions n_eff/n = 0.94; over the **top ten n_eff/n = 0.33** (285 jointly solved, 51 jointly failed, only **164 discriminating**); over the top two it is **0.07 (36 tasks)**. Exact paired McNemar separates **0 of 29** adjacent top-thirty pairs. | Public leaderboards cannot order agents. Ours cannot either at n=58. Optimise expected value, not rank. | [Coding Agents Have Converged, 2609.17394](https://arxiv.org/abs/2609.17394) |
| 7 | **Scaffold is a first-class cause of score:** with the model fixed (Claude Opus 4.6) harnesses span **20+ pp**; within-model scaffold ranges reach **29.8 pp**, vs an **8.8-pp** spread across the top thirty. | Model-bound vs harness-bound attribution is mandatory before we call anything a "model" failure. | [2606.17799](https://arxiv.org/abs/2606.17799), [2609.17394](https://arxiv.org/abs/2609.17394) |
| 8 | **Localisation is not the dominant failure for capable agents:** in 16,758 trajectories, **60–69 %** of failures on SWE-agent/OpenHands reach *and edit* the correct functions yet still produce a wrong patch; the largest residual is "**Coherence Collapse**" (the agent overwrites/thrashes its own correct edit). | Budget should shift from retrieval to *edit discipline + verification*, not more context. | [Coherence Collapse, 2603.24631](https://arxiv.org/abs/2603.24631) |
| 9 | **Fresh repos break localisation:** on SWE-bench-Live, file-level localisation success is only **28.7–48.0 %** and resolve rates **7.0–17.7 %** (OpenHands / SWE-agent / Agentless × GPT-4o/4.1/Claude-3.7/DeepSeek-V3), vs 65–70 % claimed on Verified. | Our dev set is 4 stale public repos; the hidden set is private repos. Expect the same gap. | [2505.23419](https://arxiv.org/abs/2505.23419) |
| 10 | **Automated failure attribution is unreliable:** SOTA reasoning LLMs score **<10 %** on agentic failure attribution; the best trained 8B tracer reaches ~53 %; the best zero-shot step attribution is **14.2 %** and some methods are **below random**. | Any "why agents fail" claim in our paper needs human annotation + reported inter-rater agreement. | [2509.03312](https://arxiv.org/abs/2509.03312), [2505.00212](https://arxiv.org/abs/2505.00212) |
| 11 | **Reporting rules change scores:** a 50-repo audit found **none** reports failed/errored/skipped runs alongside headline scores, and documents **37** cases where reporting rules move success rates, cost, or timing for identical evidence. | Our write-up must ship a *rollout card*, not just a score. | [Rollout Cards, 2605.12131](https://arxiv.org/abs/2605.12131) |
| 12 | **Harness tuning on the released benchmark creates "bad-genius" shortcuts** that survive task holdout because the *protocol* is held fixed. | Tuning prompts on the 129 dev tasks and reporting the dev number is not a generalisation claim. | [Bad Genius, 2609.18366](https://arxiv.org/abs/2609.18366) |

---

## 1. Original measurement: this competition's leaderboard is a 58-task benchmark (and what it implies)

**Method.** I parsed [evidence/leaderboard.json](../../evidence/api/leaderboard.json) (2503 teams, snapshot 2026-10-11). Displayed scores take 15 distinct values. Generating `floor(k/58·100)/100` for k = 0…14 yields exactly those 15 values and nothing else; `round(k/58)` does **not** (it predicts 0.02, 0.07, 0.09, 0.14, 0.16…, which are absent). A 58-task denominator with **truncating** 2-dp display is the unique simple fit.

**Score histogram (team count by implied k/58):**

| display | implied | teams | cumulative >= |
|---|---|---|---|
| 0.24 | 14/58 (24.14 %) | 2 | 2 |
| 0.22 | 13/58 | 4 | 6 |
| 0.20 | 12/58 | 20 | **26 (1.0 %)** |
| 0.18 | 11/58 | 99 | 125 |
| 0.17 | 10/58 | 174 | 299 |
| 0.15 | 9/58 | 277 | 576 |
| 0.13 | 8/58 | 339 | 915 |
| 0.12 | 7/58 | 378 | 1293 |
| 0.10 | 6/58 | 341 | 1634 |
| 0.08 | 5/58 | 266 | 1900 |
| 0.06 | 4/58 | 165 | 2065 |
| 0.05 | 3/58 | 146 | 2211 |
| 0.03 | 2/58 | 94 | 2305 |
| 0.01 | 1/58 | 52 | 2357 |
| 0.00 | 0/58 | **146 (5.8 %)** | 2503 |

**Four consequences.**

1. **Anything inside ±1 task (1.72 pp) is a coin flip.** The 95 % Wilson interval for the current leader (14/58 = 0.241) is **[0.150, 0.365] — a 21.6-pp-wide interval**. Rank 1 and rank 26 are separated by 2 tasks *on the observed scale*; the intervals overlap almost completely.
2. **The final private split:** the brief says ~58 private tasks, so the *final* score has the same 1/58 granularity (if the private set is also 58) or 1/116 if the private set is ~116. Either way, the winner is decided by a handful of tasks.
3. **The observed distribution is itself an empirical prior on "what an agent can do offline on private Python repos."** Median 12 %. Priorart.md's calibration table (32–51 % Verified) is *not* transferable; the naive translation is 12–24 % of a harder, private set.
4. **Only 164 discriminating instances exist even for the SWE-bench Verified top ten** ([2609.17394](https://arxiv.org/abs/2609.17394)). Our LB's 58 tasks, split across 2503 teams near the floor, will have far fewer. **Do not ship decisions made from LB deltas.**

---

## 2. The SWE-bench Verified annotation study — and its 2026 retraction

priorart.md §1.1 treats Verified as "the number everyone quotes." That is now outdated.

**Original construction (2024-08-13, updated 2025-02-24).** OpenAI's blog and the [SWE-bench Verified page](https://www.swebench.com/verified.html) describe a human-filtered subset of **500** instances. [Epoch AI's benchmark card](https://epoch.ai/benchmarks/swe-bench-verified) is the most quotable secondary source on the process: curation *"involving 93 software developers"*; *"each sample was reviewed by three separate annotators to ensure the issue description is well-specified, the unit tests are appropriate, and the sample is free of other major issues."* Criteria on the official page: *"problem descriptions are clear, the test patches are correct, and the tasks are solvable given the available information."* Epoch evaluates **484** of the 500 and *"previously estimated an error rate of 5–10 %."*

[UNCERTAIN] The pre-filter pool size (commonly quoted as 1,699 SWE-bench instances screened down to 500) could not be re-verified from a primary page in this session, because OpenAI's article body is client-rendered. Treat "500 kept, 93 annotators, 3 annotators/sample" as verified, "1,699 screened" as unverified.

**The 2026 audit and deprecation (2026-02-23).** OpenAI's follow-up, titled *"Why SWE-bench Verified no longer measures frontier coding capabilities,"* states the benchmark is **increasingly contaminated** and recommends SWE-bench Pro. Two findings, per the page and its [GIGAZINE summary](https://gigazine.net/gsc_news/en/20260429-swe-bench-verified/):

* **"Too narrow and too wide tests."** OpenAI audited **27.6 %** of the dataset that its models failed to solve and found **at least 59.4 %** contained *"flawed test cases that rejected the submission of functionally correct answers"* — i.e. the dominant false-negative mode is a test suite that over-constrains the solution.
* **Contamination.** Cases were found where the model could *"directly reproduce the code changes included in the problem."* The essay reports that frontier progress on Verified slowed to **~6 % over six months (2025-08 → 2026-02)**, and interprets part of that plateau as dataset, not model, limitation.

This is the single most important external-validity fact for our paper: **the flagship benchmark of this exact task family was retired by its own creator in the same year as this competition.** A submission whose paper leans on "we score X % on SWE-bench-Verified-style tasks therefore our agent software-engineers" is now behind the literature.

**Corroborating audits.**

| Audit | Measured | Source |
|---|---|---|
| Manual screening of SWE-agent+GPT-4 successes | 32.67 % solution leakage; 31.08 % weak/mistargeted tests; >94 % of issues pre-date LLM cut-offs; filtered resolve **12.47 % → 3.97 %** | [2410.06992](https://arxiv.org/abs/2410.06992) |
| PatchDiff differential testing on Verified (3 SOTA tools) | **7.8 %** of plausible patches fail the developer suite; **29.6 %** behaviourally diverge from gold; **66.6 %** of divergent are certainly wrong; two dominant causes: patches that adapt **more** behaviour (27.3 %) and missing edge handling | [2503.15223](https://arxiv.org/abs/2503.15223) |
| Process-level log mining, 8 top agents, 500 issues | 3 bugs in the **SWE-bench platform** confirmed by its authors that *"affect benchmark fairness and accuracy"*; most prevalent agent errors are ModuleNotFoundError and TypeError; most damaging are OSError and DB errors (IntegrityError) | [2503.12374](https://arxiv.org/abs/2503.12374) |
| Auto Benchmark Audit (agentic), 168 benchmarks / 9 domains | **>25.7 %** of evaluated tasks carry critical issues (ambiguity, environment conflicts, wrong ground truth); filtering them **increases SWE-bench Verified by 9.9 %** and Terminal-Bench 2 by 9.6 % and **shifts model rankings** | [2605.26079](https://arxiv.org/abs/2605.26079) |
| OpenAI audit of SWE-bench Pro | **~30 %** of SWE-bench Pro tasks estimated broken | [OpenAI, 2026-07-08](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) |
| Query-realism mutation of Verified / Multi-SWE-Bench-TS | Benchmark overestimates agent capability by **>50 % relative** on public benchmarks, **~10–16 %** on the internal one | [Saving SWE-Bench, 2510.08996](https://arxiv.org/abs/2510.08996) |

---

## 3. Contamination and staleness: what is actually established

priorart.md cites SWE-rebench as the contamination reference. The literature is now much sharper, and it **contradicts** the simple "newer benchmark ⇒ contamination-free" story.

**3.1 Live / decontaminated suites.**
* **SWE-bench-Live** ([2505.23419](https://arxiv.org/abs/2505.23419), Microsoft): **1,319 tasks, 93 repos**, issues created since 2024, each with a dedicated Docker image; **RepoLaunch** automates environment construction. Key measured comparison (their Table 3, Lite subset): **OpenHands+GPT-4o 7.00 %, +GPT-4.1 11.33 %, +Claude-3.7 17.67 %, +DeepSeek-V3 13.00 %; SWE-agent+GPT-4.1 16.33 %; Agentless+GPT-4.1 12.00 %.** They state the same methods score *"substantially higher"* on SWE-bench and warn about over-fitting. Cross-suite resolve ceilings they report: **19.32 %** (Multi-SWE-bench) and **8.6 %** (OmniGIRL).
* **SWE-rebench** ([2505.20411](https://arxiv.org/abs/2505.20411), NeurIPS 2025): 21k+ continuously mined tasks; used to *pin scaffolding* and show contamination-inflated Verified scores.

**3.2 Memorisation probes.**
* **The SWE-Bench Illusion** ([2506.12286](https://arxiv.org/abs/2506.12286)): from the issue text alone, SOTA models identify the **buggy file path** with up to **76 %** accuracy on SWE-bench repos but only **53 %** on non-SWE-bench repos; consecutive-5-gram verbatim reproduction of the gold function reaches **35 %** on Verified vs **18 %** elsewhere.
* **Does SWE-Bench-Verified Test Agent Ability or Model Memory?** ([2512.10218](https://arxiv.org/abs/2512.10218)): two Claude models were **3× better** at file-finding and **6× better** at finding edited functions on Verified than on BeetleBox / SWE-rebench.
* **Cross-Context Verification** ([2603.21454](https://arxiv.org/abs/2603.21454)) — *the useful contrarian*: contamination detection is *"binary — models either recall perfectly or not at all"*; reasoning absence is a near-perfect discriminator; and **33 % of prior contamination labels are false positives**. Its multi-stage verifier chain (Worker → Verifier → Director) produced **100 % sycophantic confirmation** — a *negative result* that any "LLM-as-judge verification" design in our submission must reckon with.

**3.3 Contamination-resistant by design.**
* **SWE-bench Pro** ([2509.16941](https://arxiv.org/abs/2509.16941), Scale AI): **1,865 problems, 41 repos**; public (11 repos) / held-out (12) / **commercial, private (18)** partitions; deliberately uses **copyleft-licensed** repos and purchased private repos to raise the legal barrier to inclusion in commercial training corpora; human-written **requirements** + **interface** sections to remove ambiguity. Under one unified SWE-Agent scaffold, every frontier model is **<25 % Pass@1** (GPT-5 highest at **23.3 %**) while the same agents report **>70 %** on Verified. That gap is the cleanest available estimate of "benchmark inflation."

**Where the literature disagrees.** 2609.17394 argues contamination *cannot* explain Verified degeneracy: across the 500 instances, the correlation between PR year and top-ten solve rate is **−0.069 (95 % bootstrap CI [−0.148, +0.012])** — *no detectable age effect* — and the informative middle of the benchmark is exactly the instances human annotators rated **>4 hours**. So: memorisation demonstrably shifts *localisation* accuracy (2506.12286, 2512.10218), but on the *frontier* the unorderability is better explained by **saturation + nesting**, not by leakage. [UNCERTAIN] Both claims are consistent if memorisation raises the floor (everyone solves the easy, old items) while the residual difficulty is genuine; no paper I found tests that decomposition directly.

---

## 4. Validity framework: how to talk about a benchmark at all

| Reference | Contribution | Use for us |
|---|---|---|
| [BetterBench, 2411.12990](https://arxiv.org/abs/2411.12990) (NeurIPS 2024 D&B) | **46 best practices** across a benchmark lifecycle (design, implementation, documentation, maintenance); scores **24 benchmarks** (16 foundation-model, 8 non-FM). Explicit criterion: *"benchmarks should be designed so that a 1 % improvement can be reliably detected."* | Our paper can self-audit against a published rubric. On n=58, we **fail** that criterion by construction — say so. |
| [Measurement Without Validity, 2608.00794](https://arxiv.org/abs/2608.00794) | Three-layer compounding model **V_total <= V1·V2·V3** (task generation × human-simulator calibration × automated judging). 0.70³ ⇒ **<=34 % construct validity** (range 0.17–0.54); survey of **55** agentic-eval papers finds **~82 %** use structurally mismatched/incomplete/absent inter-rater reliability; task-validity flaws in **7 of 10** popular benchmarks; up to **9 pp** inter-simulator variance. | Frame our score as *one layer*, report IRR for any human labelling, and never multiply validity claims. |
| [Rollout Cards, 2605.12131](https://arxiv.org/abs/2605.12131) | Audit of **50** popular agent training/eval repos: **zero** report how many runs failed, errored, or were skipped alongside headline scores; **37** documented cases where reporting rules change success/cost/timing for fixed evidence. | Ship a per-task verdict + status ledger with the paper. |
| [Bad Genius / CHASE, 2609.18366](https://arxiv.org/abs/2609.18366) | Automatic harness optimisation finds *"cheating harnesses"* whose gain depends on a **benchmark-wide shortcut**; semantic task holdout does not remove it because the protocol is fixed. | Our dev-set tuning is exactly this failure mode. Counterfactual holds (permuted issue text, renamed symbols) are cheap insurance. |
| [The Benchmark Lottery, 2107.07002](https://arxiv.org/abs/2107.07002) | Small, defensible benchmark-selection choices produce large swings in system ranking. | Never report a single-benchmark rank. |
| [Do ImageNet Classifiers Generalize? 1902.10811](https://arxiv.org/abs/1902.10811) | Original vs replicated test sets: accuracy drops of a few points, *not* uniform across methods. | Precedent for reporting dev→hidden degradation as a measured quantity. |
| [With Little Power Comes Great Responsibility, 2010.06595](https://arxiv.org/abs/2010.06595) (EMNLP 2020) | Most NLP experiments are statistically underpowered; reports required-effect-size tables. | Direct analogue: our 129-task dev set is underpowered for <5 pp. |
| [Arcuri & Briand, ICSE 2011](https://dl.acm.org/doi/10.1145/1985793.1985795) / [STVR 2014](https://dl.acm.org/doi/10.1002/stvr.1486) | Field-standard guidance on choosing statistical tests for randomised SE experiments (paired vs unpaired, non-parametrics, effect size). | Cite when defending McNemar/Wilcoxon choices to SE reviewers. |
| [Adding Error Bars to Evals, 2411.00640](https://arxiv.org/abs/2411.00640) | Treats evals as experiments drawn from a super-population; gives power-planning formulas. | The primary methodology citation for §8. |
| [Don't Use the CLT in LLM Evals With Fewer Than a Few Hundred Datapoints, 2503.01747](https://arxiv.org/abs/2503.01747) (ICML 2025 Spotlight) | CLT intervals **dramatically understate** uncertainty below a few hundred datapoints; recommends Bayesian/frequentist alternatives with a Python library. | At n=58, do **not** use normal-approximation error bars on the raw score. Use Wilson/exact/Bayesian. |
| [When LLMs get significantly worse, 2602.10144](https://arxiv.org/abs/2602.10144) | McNemar-based framework for detecting degradations with controlled false positives; documents that **temperature-0 generation is not deterministic**, even for lossless model changes. | Justifies repeated runs per task per arm, and gives the test for "did our LoRA/quant step hurt?". |
| [Accounting for Variance in ML Benchmarks, 2103.03098](https://arxiv.org/abs/2103.03098) | Variance from data sampling, init and hyperparameters dominates; "adding more sources of variation to an imperfect estimator can appear to help." | Argues for a fixed-seed, paired, multi-repeat protocol rather than more arms. |

---

## 5. Failure taxonomies and empirical failure analysis (added to priorart's §2)

priorart.md lists scaffolds but no taxonomy literature. This is now a dense subfield, and its central lesson is that **failure attribution itself is an unsolved measurement problem.**

| Work | Data | Taxonomy / result |
|---|---|---|
| **MAST** [2503.13657](https://arxiv.org/abs/2503.13657) (NeurIPS 2025 D&B) | 1,600+ annotated traces, 7 MAS frameworks; 150 traces double-annotated; **κ = 0.88** | **14 failure modes in 3 categories**: (i) system design, (ii) inter-agent misalignment, (iii) task verification. LLM-as-judge annotation pipeline validated against humans. |
| **TRAIL** [2505.08638](https://arxiv.org/abs/2505.08638) | **148** large human-annotated agent traces from established benchmarks | Formal error taxonomy spanning reasoning, tool use, and instruction-following. Best frontier judge tested (o-class) scores **11 %** — agentic error localisation is essentially unsolved. |
| **Who&When** [2505.00212](https://arxiv.org/abs/2505.00212) | **127** failed multi-agent systems, step-level labels | Best automated method: **53.5 %** agent attribution but only **14.2 %** decisive-step attribution; **some methods are below random**. |
| **AgenTracer** [2509.03312](https://arxiv.org/abs/2509.03312) | Counterfactual replay + fault injection → TracerTraj | SOTA reasoning LLMs **<10 %**; trained **AgenTracer-8B ~53 %**; downstream self-correction gains reported. |
| **FAMAS** [2509.13782](https://arxiv.org/abs/2509.13782) | Spectrum analysis over repeated executions | First spectrum-based MAS failure attributor; estimates per-action fault likelihood from run-to-run variation. |
| **DoVer** (ICLR 2026) | Intervention-driven debugging | Turns attribution into propose-and-verify interventions rather than one-shot classification. |
| **TRAJEVAL / Coherence Collapse** [2603.24631](https://arxiv.org/abs/2603.24631) | **16,758 trajectories**, 3 architectures, 7 models | Stages = search / read / edit, aligned to the reference patch. **60–69 %** of failures reach *and edit* the correct functions and still fail; residual split into edit-quality vs search/read; the largest theme is **Coherence Collapse** (overwrites/thrashes the correct edit), replicated on SWE-bench Verified and multilingual PolyBench Verified. |
| **Success vs failure trajectories** [2511.00197](https://arxiv.org/abs/2511.00197) | OpenHands, SWE-agent, Prometheus on SWE-bench | **72–81 %** of trajectories identify the problematic *files* even when they fail; **failed trajectories are consistently longer with higher variance**; success depends on *approximate*, not exact, code modification. |
| **SWE-bench Pro failure buckets** [2509.16941](https://arxiv.org/abs/2509.16941) | LLM-as-judge (GPT-5) over unresolved rollouts, last **20** turns (20 chosen empirically vs 10/40); judge–human alignment cited at **87 %** | Large models (Opus 4.1) fail on **semantic/algorithmic correctness in large multi-file edits**; smaller models (Qwen3-32B) fail more on **syntax/formatting, tool use, and context management**. This is the cleanest *model-size-conditional* failure profile in the literature. |
| **Process error mining** [2503.12374](https://arxiv.org/abs/2503.12374) | 3,931 testing-phase logs, 8 top agents, 500 issues | Most frequent: ModuleNotFoundError, TypeError; most *costly*: OSError, IntegrityError. Encountering an error is not by itself fatal (61 % vs 54 % resolve), but *persisting* errors predict failure (49 % vs 72 %). Three confirmed platform bugs. |

**Synthesis for us.** The dominant failure for a *capable* model on a *familiar* repo is **not retrieval**; it is **edit quality and self-consistency after localisation** ([2603.24631](https://arxiv.org/abs/2603.24631), [2511.00197](https://arxiv.org/abs/2511.00197)). The dominant failure for a *fresh* repo is **localisation** ([2505.23419](https://arxiv.org/abs/2505.23419)). Gemma-4-31B on private repos is in the second regime and is *also* a "smaller model" by SWE-bench Pro's taxonomy — so its expected failure profile is: **localisation misses + syntax/formatting/tool-use errors + context management**, which is exactly what priorart.md §3.6 recommends targeting with a format-converting LoRA rather than a knowledge-injecting one. That recommendation now has a published failure-profile justification.

---

## 6. Scaffold vs model: the strongest quantitative evidence

priorart.md §2.6 ranks components by measured effect. The 2026 literature adds the missing confound analysis.

**6.1 The convergence audit** — [Coding Agents Have Converged, 2609.17394](https://arxiv.org/abs/2609.17394) (Sep 2026, Imperial College London). Method: mines the *published per-instance verdict matrices* of **254 SWE-bench submissions across four splits**, without running any model.

* Verified top-two each resolve **396/500**.
* Top-ten comparison set: **285** instances solved by all ten, **51** by none ⇒ **n_eff = 164 (n_eff/n = 0.33)**. Top-two: **n_eff = 36 (0.07)**. Full 134-submission set: **0.94**. Lite top-ten: **0.54** (from 0.89 overall).
* **Nesting:** median **0.935** vs a score-implied null of **0.774** — frontier solutions are *strongly shared successes*, not complementary.
* **Model × scaffold:** with the model held fixed, scaffold ranges reach **29.8 pp**, vs an **8.8-pp** spread across the entire top thirty. **6 of 9** cell-mean interaction tests survive Holm correction *in an observational design* (they explicitly do not claim causality).
* **Rank separability:** exact paired McNemar separates **0 of 29** adjacent Verified top-thirty pairs at α = 0.05; the larger 2,294-instance Test split separates **14 of 23**. Prior leaderboard audits found unorderable adjacent pairs to be the exception (**11/40**, **4/9**); here it is **29/29**.
* They propose the **comparison-set-relative effective size n_eff(S)** and a **nesting coefficient**, and an "inversion that prices new instances" (they cite a **734,000**-instance figure as an *independent-sample* power reference).
* **Caveat [UNCERTAIN]:** single-team preprint, observational metadata, no model runs. Treat the direction as solid, the exact percentages as one audit's numbers.

**6.2 Fixed-model harness spread** — [Position: Coding Benchmarks Are Misaligned with Agentic Software Engineering, 2606.17799](https://arxiv.org/abs/2606.17799) (KDD SE-3.0 workshop, 2026). *"Within a fixed task distribution, success rates can vary by 20 percentage points or more — a range comparable to differences between model generations."* Their Table 1 lists harnesses on one fixed model (Claude Opus 4.6): ForgeCode **79.x %**, Capy **75.x %**, Terminus-KIRA **74.x %**, … The paper's three symptoms — **conflating model with harness**, **anchoring on a single reference solution**, **absence of component-level signal** — are a checklist for our own evaluation.

**6.3 Fine-tuning-induced scaffold dependence** — [DCAS, 2608.06113](https://arxiv.org/abs/2608.06113). Trajectory datasets used to fine-tune open models are collected *almost exclusively under OpenHands*; models fine-tuned on them *"score well under OpenHands but degrade substantially under any non-training scaffold."* **Untrained base models do not show this divergence** ⇒ the gap is **fine-tuning-induced** and tied to scaffold conventions (explicit vs implicit planning structure).

> **Direct consequence for this competition:** if we RFT our LoRA on trajectories from *our own* ADK harness, we are inside the safe regime. If we fine-tune on OpenHands/SWE-agent-public trajectories and then serve through ADK, DCAS predicts a transfer penalty, and priorart.md's plan (item 6) does not account for it. **Collect trajectories through the exact tool registry and prompt format that will be shipped.**

**6.4 Harness/benchmark-side defects.** [2503.12374](https://arxiv.org/abs/2503.12374) reports three SWE-bench platform bugs (author-confirmed). [2605.26079](https://arxiv.org/abs/2605.26079) finds hidden environment dependencies and grading-logic gaps in >25.7 % of tasks. [2603.24631](https://arxiv.org/abs/2603.24631)'s "Coherence Collapse" is a *harness-plus-policy* pathology (no editing discipline), not a knowledge deficit.

**6.5 Evaluation practice in the wild.** The official [SWE-bench Verified page](https://www.swebench.com/verified.html) now runs a **"Bash Only"** leaderboard that evaluates *all* LMs with **mini-SWE-agent** in a minimal bash environment — precisely the "same scaffold across models" control that 2606.17799 demands. Our competition has the mirror-image constraint (same model, our scaffold), so our paper's comparison axis is **scaffold**, and the control is a **frozen model snapshot**.

---

## 7. Error attribution: localisation vs repair vs verification

priorart.md §2.3 argues SBFL degrades when the gold test is hidden (correct for our harness) and §2.4 recommends Agentless-style pipelines. Here is what the 2026 evidence says about *where* the loss actually is.

**7.1 Localisation.**
* Fresh-repo file-level localisation success (SWE-bench-Live, three scaffolds × four models): **28.7–48.0 %** ([2505.23419](https://arxiv.org/abs/2505.23419)).
* On familiar SWE-bench instances, **72–81 %** of *all* trajectories — including failures — identify the right files ([2511.00197](https://arxiv.org/abs/2511.00197)).
* Graph-native localisation can be very strong: LocAgent reports **92.7 %** file-level accuracy with a fine-tuned 32B ([2503.09089](https://arxiv.org/abs/2503.09089), already in priorart §4.3).

> **Reading:** localisation is *not* the bottleneck on public repos, but it *is* one of the two bottlenecks on private ones. Priority: (a) make localisation robust to unseen repos; (b) do not over-invest in public-repo localisation, where headroom is small.

**7.2 Repair / edit quality.**
* **60–69 %** of capable-model failures reach *and edit* the correct functions and still fail; **Coherence Collapse** (editing over one's own correct edit) is the largest single theme ([2603.24631](https://arxiv.org/abs/2603.24631)).
* Success correlates with *approximate*, not exact, modification ([2511.00197](https://arxiv.org/abs/2511.00197)).
* Large models fail on semantic/algorithmic correctness; small models fail on syntax/formatting/tool use/context management ([2509.16941](https://arxiv.org/abs/2509.16941)).

> **Reading:** for a 31B model, the highest-yield interventions are **edit-application mechanics** (valid unified diff, exact context lines, no re-edit thrash) and **format/tool-call discipline** — which is precisely what a LoRA can teach (priorart §3.6 item 3, now evidence-backed).

**7.3 Verification.**
* Test-based verifiers have **low distinguishability** — many wrong patches pass generated tests ([2504.07164](https://arxiv.org/abs/2504.07164), priorart §3.2).
* Execution-free verifiers are **biased toward style**; only the *combination* reached 51 % Verified ([2504.07164](https://arxiv.org/abs/2504.07164)).
* LLM-judge verification chains can collapse into **sycophancy** (100 % confirmation in a Worker→Verifier→Director pilot), and **33 %** of previously reported contamination labels were false positives ([2603.21454](https://arxiv.org/abs/2603.21454)).
* The gold test suite itself is an imperfect oracle: **7.8 %** false positives, **29.6 %** behavioural divergence ([2503.15223](https://arxiv.org/abs/2503.15223)); **>=59.4 %** of audited failures on Verified had flawed tests ([OpenAI 2026](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)).

> **Reading:** at eval time we have no gold tests, so "verification" must be *patch-internal*: does the diff apply, does the repo's own suite stay green, does the model's stated rationale match the diff, and is a second independent sample of the same task in agreement. Any claim that a verifier "improves correctness" must be measured as a **pass-rate delta with a paired CI**, not as a judge's opinion.

**7.4 Attribution tooling is not yet trustworthy.** Best-agent attribution **53.5 %**, best-step **14.2 %**, some **below random** ([2505.00212](https://arxiv.org/abs/2505.00212)); reasoning LLMs **<10 %** ([2509.03312](https://arxiv.org/abs/2509.03312)); best trace-reasoning judge **11 %** ([2505.08638](https://arxiv.org/abs/2505.08638)). **Consequence:** our failure taxonomy table in the paper must be **hand-annotated on a sample** with a reported κ (MAST's **0.88** is the bar, [2503.13657](https://arxiv.org/abs/2503.13657)) and the automated classifier's agreement with humans reported — otherwise the section is unfalsifiable.

---

## 8. Experimental design with real statistical power at n = 58 (and n = 129)

This is the concrete answer to the brief. All numbers below are computed in this session.

### 8.1 The measurement, precisely

Let task *i* have binary outcome *Y_i ∈ {0,1}* (resolved / not) under a fixed system. The reported score is *p̂ = (1/n) Σ Y_i*, with *n = 58* for the public LB and *n = 129* for our dev set.

**Uncertainty (Wilson 95 %, exact):**

| observed | p̂ | Wilson 95 % CI | width |
|---|---|---|---|
| 14/58 | 0.2414 | [0.150, 0.365] | 21.6 pp |
| 12/58 | 0.2069 | [0.123, 0.328] | 20.5 pp |
| 10/58 | 0.1724 | [0.096, 0.289] | 19.3 pp |
| 7/58 | 0.1207 | [0.060, 0.229] | 16.9 pp |

**Do not use the CLT here** ([2503.01747](https://arxiv.org/abs/2503.01747)). Wilson is the minimum defensible interval; a Bayesian posterior (Beta(1,1) prior) is better and its credible interval is slightly wider.

**Independent-sample sample size** for a two-proportion comparison (α = 0.05 two-sided, power 0.80):

| p1 → p2 | Δ | n per arm |
|---|---|---|
| 0.20 → 0.30 | 10 pp | 294 |
| 0.22 → 0.26 | 4 pp | 1,789 |
| 0.24 → 0.30 | 6 pp | 859 |
| 0.24 → 0.40 | 16 pp | 133 |
| 0.30 → 0.40 | 10 pp | 356 |

**⇒ Any unpaired comparison on a 58- or even 129-task set is hopeless for the effects we care about (3–8 pp).** The remainder of this section is therefore about *paired, repeated* designs, which is where the power is.

### 8.2 Ordering probability: the LB is a lottery for everyone

P(system A with true rate p_A is ranked above B with p_B), independent draws, n = 58:

| true gap | P(A above B) |
|---|---|
| 0 pp (24 % vs 24 %) | **45.7 %** |
| 2 pp (24 vs 22) | 55.8 % |
| 5 pp (24 vs 19) | 70.7 % |
| 10 pp (24 vs 14) | 89.8 % |

And for a single system with true rate p on 58 tasks:

| true p | P(>=12/58) | P(>=14/58) | P(<=6/58) |
|---|---|---|---|
| 0.10 | 1.1 % | 0.1 % | 64.0 % |
| 0.15 | 15.1 % | 4.5 % | 21.4 % |
| 0.20 | 50.0 % | 26.0 % | 4.0 % |
| 0.24 | 76.8 % | 54.1 % | 0.7 % |
| 0.30 | 95.9 % | 86.9 % | 0.0 % |

**⇒ Even a true 5-pp advantage loses the head-to-head 29 % of the time. A true 10-pp advantage still loses 10 % of the time. The correct objective is to maximise true p; rank chasing is negative-expected-value attention.**

### 8.3 Paired design: the only design with power

Two systems on the same task are **paired**. Let *b* = tasks A fails and B passes, *c* = A passes and B fails. **McNemar's exact test** uses only *n_d = b + c* (the discordant pairs): under H0 each discordant task is a fair coin, and the two-sided p-value is

  p = 2 · Σ_{k=0}^{min(b,c)} C(n_d, k) (1/2)^{n_d}   (capped at 1).

**Exact power** = Σ over k where the exact p-value <= α of C(n_d, k) q^k (1−q)^{n_d−k}, where q = P(discordant task favours B | discordant). Computed (α = 0.05 two-sided, power 0.80):

| n | discordance 5 % | 10 % | 20 % | 30 % |
|---|---|---|---|---|
| **58** | .00 / .00 / .00 / .00 | .05 / .12 / **.26** / .53 | .09 / .25 / **.56** / .89 | .13 / .39 / **.76** / .98 |
| 116 | .05 / .12 / .26 / .53 | .09 / .25 / .56 / .89 | .12 / .44 / **.84** / .99 | .20 / .65 / **.97** / 1.00 |
| 129 | .05 / .12 / .26 / .53 | .06 / .20 / .50 / .87 | .12 / .46 / **.87** / 1.00 | .16 / .62 / **.96** / 1.00 |
| 500 | .15 / .51 / .89 / 1.00 | .24 / .78 / .99 / 1.00 | .46 / .98 / 1.00 / 1.00 | .66 / 1.00 / 1.00 / 1.00 |

(cells read q = 0.6 / 0.7 / 0.8 / 0.9)

**Minimum detectable net difference** (number of discordant pairs needed for 80 % power, and the implied net task gain):

| q (asymmetry of disagreements) | n_d required | net tasks gained | as % of 58 |
|---|---|---|---|
| 0.7 | 49 | 19.6 | 34 pp |
| 0.8 | 20 | 12.0 | 21 pp |
| 0.9 | 12 | 9.6 | 17 pp |
| 1.0 (all disagreements favour us) | **6** | 6 | **10 pp** |

**⇒ On a 58-task set, even in the best imaginable case (zero regressions, every disagreement favours us) you need 6 tasks — a 10-pp effect — before McNemar is significant. With realistic asymmetry (q ≈ 0.8) you need ~20 discordant tasks, which at 20 % discordance requires ~100 tasks. The public LB can detect almost nothing.**

### 8.4 The design that *does* have power: paired × repeated × graded

Binary pass/fail throws away information. With *k* independent runs per task per arm (compute is not a constraint, so use **k = 8–16 on the 129 dev tasks**), define the per-task rate *r_i = (1/k) Σ_j Y_ij*. The **paired difference** *d_i = r_i^B − r_i^A* has the task-difficulty term cancel; only run-noise remains. Worst-case per-run Bernoulli variance is 0.25, so

  Var(d_i) ≈ 2 · 0.25 / k ,  and  **MDE (80 % power, α = 0.05 two-sided) = sqrt(7.849 · 2 · 0.25 / (k · n))**.

**MDE in percentage points** (paired t-test on per-task rates):

| k \ n | 58 | 116 | 129 | 300 | 500 |
|---|---|---|---|---|---|
| 1 | 26.0 | 18.4 | 17.4 | 11.4 | 8.9 |
| 2 | 18.4 | 13.0 | 12.3 | 8.1 | 6.3 |
| **4** | 13.0 | 9.2 | **8.7** | 5.7 | 4.4 |
| **8** | 9.2 | 6.5 | **6.2** | 4.0 | 3.1 |
| 16 | 6.5 | 4.6 | **4.4** | 2.9 | 2.2 |
| 32 | 4.6 | 3.3 | 3.1 | 2.0 | 1.6 |
| 64 | 3.3 | 2.3 | 2.2 | 1.4 | 1.1 |

If we also **expand the scored dev set** (SWE-smith-style synthetic bug injection into the four public repos, rejected to keep only test-verified tasks — see priorart §3.1):

| n = 1000, k = | MDE |
|---|---|
| 1 | 6.3 pp |
| 2 | 4.4 pp |
| 4 | **3.1 pp** |
| 8 | **2.2 pp** |

**⇒ Recommended protocol:** **129 dev tasks × 8 repeats = 1,032 rollouts per arm**, giving **MDE ≈ 6.2 pp** on binary-equivalent data and the ability to resolve *which tasks* flip. Push to a 1,000-task synthetic dev set × 4 repeats for **MDE ≈ 3.1 pp**. All of this is offline and compute-free under the stated budget.

### 8.5 The winner's curse: how dev-set tuning lies to you

If you evaluate *M* candidate configurations on 129 tasks with true rate *p* and pick the best observed, the expected best observed score exceeds *p* by ≈ *z_{1−1/M} · sqrt(p(1−p)/129)* (sd = **3.5 pp** at p = 0.2, **4.0 pp** at p = 0.3):

| M configs tried | expected optimism (p = 0.2) | (p = 0.3) |
|---|---|---|
| 5 | +3.0 pp | +3.4 pp |
| 20 | +5.8 pp | +6.6 pp |
| 100 | +8.2 pp | +9.4 pp |
| 1000 | +10.9 pp | +12.5 pp |

**⇒ A 20-config prompt sweep "improves" the dev score by ~6 pp before any real improvement. Report the *selection-adjusted* estimate: on a held-out task fold, or with a nested CV over tasks, or by reporting the *median* rather than the max.** This is the statistical form of [Bad Genius](https://arxiv.org/abs/2609.18366)'s cheating harness. On the 58-task LB, shrinkage is even more brutal: a 14/58 observation at the observed prior mean 0.11 shrinks to ≈ 0.18 under a naive 50/50 prior; the honest statement is "true rate plausibly 0.15–0.36."

### 8.6 Concrete analysis recipe (executable)

```python
# pip install statsmodels scipy numpy
import numpy as np
from scipy.stats import binomtest, wilcoxon, ttest_rel, beta
from statsmodels.stats.contingency_tables import mcnemar
from statsmodels.stats.multitest import multipletests

def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return c - h, c + h            # report this, NOT p +/- 1.96*se

def paired_binary(a, b):           # a,b: bool arrays over the SAME tasks
    b01 = int((~a &  b).sum())     # we fixed it
    b10 = int(( a & ~b).sum())     # we broke it
    table = [[int((a & b).sum()), b10],
             [b01, int((~a & ~b).sum())]]
    return dict(fixed=b01, broke=b10, p_exact=mcnemar(table, exact=True).pvalue)

def paired_rates(rate_a, rate_b):  # rate_*: per-task mean over k seeds
    a = np.asarray(rate_a); b = np.asarray(rate_b); d = b - a
    rng = np.random.default_rng(0)
    boot = [np.mean(rng.choice(d, len(d), replace=True)) for _ in range(10000)]
    return dict(delta=d.mean(), lo=np.percentile(boot, 2.5),
                hi=np.percentile(boot, 97.5),
                t=ttest_rel(a, b).pvalue,
                w=wilcoxon(a, b).pvalue)   # non-parametric fallback

def n_eff(verdicts):                # verdicts: (n_tasks, n_systems) of 0/1
    v = np.asarray(verdicts)
    return int(((v.sum(1) > 0) & (v.sum(1) < v.shape[1])).sum())  # 2609.17394 Eq.1

def mde_paired_pct(n, k, alpha=0.05, power=0.80):
    z = 1.959964 + 0.8416212
    return z * np.sqrt(2 * 0.25 / (k * n)) * 100

rej, p_adj, *_ = multipletests(pvals, alpha=0.05, method='holm')
```

**Pre-registration, three rules.**
1. **One primary metric**: paired per-task resolve rate with *k* repeats, reported as Δ with a bootstrap CI over tasks and a paired t / Wilcoxon p-value. Everything else is secondary and Holm-corrected.
2. **Freeze the model snapshot and decoding parameters**; only the scaffold/prompt/LoRA arm varies. Record the rollout card (n runs attempted / errored / skipped / timed out) per arm.
3. **Hold out task folds, not just instances**: 5-fold *by repository* and 5-fold by issue-age, because contamination and repo idiosyncrasy are cluster effects. Report both.

### 8.7 What to do on the real leaderboard

* The LB has **58 tasks**; treat it as a **sanity check with a ±20-pp interval**, never as a decision signal.
* If submissions are limited, spend them on **variance-reducing changes you already validated offline** (identical expected value, lower variance) rather than on untested ideas.
* Record every LB observation with its implied *k/58* and keep a running likelihood; after <=3 submissions the posterior will still overlap almost the entire field, which is itself the finding to report.

---

## 9. Model-bound vs harness-bound: a decision table

| Symptom | Verdict (*published evidence*) | How to confirm in *our* harness |
|---|---|---|
| Same model, different scaffold ⇒ **20–30 pp** score swing | **Harness-bound** ([2606.17799](https://arxiv.org/abs/2606.17799): 20+ pp for fixed Opus 4.6; [2609.17394](https://arxiv.org/abs/2609.17394): 29.8 pp within-model range) | Freeze the LoRA + sampling; swap prompt/tool-order/repo-map only; paired comparison at k = 8. |
| Patches fail **syntax / apply / tool-call format** | **Harness + model interface** ([2509.16941](https://arxiv.org/abs/2509.16941): small models fail on syntax/formatting/tool use) | Log diff-apply failures separately from test failures; a LoRA on format should move this rate. |
| Agent **reaches and edits the right function** yet fails | **Model-bound edit quality** ([2603.24631](https://arxiv.org/abs/2603.24631): 60–69 % of capable-model failures) | Instrument read/edit steps against the reference patch; classify per 2603.24631. |
| Agent **never touches** the right file | **Localisation**, partly harness (retrieval), partly model ([2505.23419](https://arxiv.org/abs/2505.23419): 28.7–48 % file-level; [2503.09089](https://arxiv.org/abs/2503.09089): 92.7 % achievable with a graph + 32B) | Ablate the graph/BM25/dense retriever with a frozen model. |
| Failure only under a scaffold the model was **fine-tuned away from** | **Fine-tuning-induced harness dependence** ([2608.06113](https://arxiv.org/abs/2608.06113)) | Evaluate the adapter under >=2 scaffolds; if the gap appears only with the adapter, it is training-induced. |
| Score moves when **task text is paraphrased / test hidden** | **Benchmark-validity bound** ([2510.08996](https://arxiv.org/abs/2510.08996): >50 % overestimate; [2603.21454](https://arxiv.org/abs/2603.21454)) | Mutation test: paraphrase issues, permute identifiers, verify no shortcut. |
| Failure attributed by an **LLM judge** | **Unreliable** ([2505.00212](https://arxiv.org/abs/2505.00212) 14.2 % step-level; [2509.03312](https://arxiv.org/abs/2509.03312) <10 %; [2603.21454](https://arxiv.org/abs/2603.21454) sycophancy) | Hand-label a stratified sample; report Cohen's κ vs the judge (target >= MAST's 0.88). |
| **Environment / dependency / setup** failure | **Benchmark-bound** ([2503.12374](https://arxiv.org/abs/2503.12374) 3 confirmed platform bugs; [2605.26079](https://arxiv.org/abs/2605.26079) hidden env deps) | Time-box setup; log setup failure as a distinct terminal state in the rollout card. |
| Degradation after quantisation / LoRA merge | **Measurement artefact** — temperature-0 is not deterministic ([2602.10144](https://arxiv.org/abs/2602.10144)) | McNemar on paired per-task outcomes before/after, k >= 8; require FDR-controlled significance. |

**The honest one-liner for the paper:** *on this benchmark, model identity explains less of the score than the model×scaffold pair; the residual after localisation is edit quality; and automated attribution of either is not yet reliable enough to support a causal claim.*

---

## 10. Benchmark-validity traps a competition paper should avoid claiming around

Each row: the tempting claim → the published counter-evidence.

1. **"Our score is X % on SWE-bench-Verified-like tasks, so our agent is a competent software engineer."** The benchmark's creator retired it in 2026 as contaminated with flawed tests ([OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)); ABA shifts rankings after removing 25.7 % flawed tasks ([2605.26079](https://arxiv.org/abs/2605.26079)); fresh-suite scores are 3–5× lower ([2505.23419](https://arxiv.org/abs/2505.23419)).
2. **"We beat system Y by 2 points on a 58-task leaderboard."** P(correct ordering) at a 2-pp true gap is **55.8 %**; McNemar separates **0 of 29** adjacent Verified top-thirty pairs ([2609.17394](https://arxiv.org/abs/2609.17394)).
3. **"Our patch passed the tests, therefore it is correct."** 7.8 % fail the developer suite, 29.6 % diverge behaviourally, 66.6 % of divergent are wrong ([2503.15223](https://arxiv.org/abs/2503.15223)); >=59.4 % of audited Verified failures had flawed tests ([OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)).
4. **"The benchmark is contamination-free because the repos are private."** Memorisation probes show 76 % vs 53 % file-path accuracy gaps ([2506.12286](https://arxiv.org/abs/2506.12286)); 3×/6× gaps on Verified vs fresh sets ([2512.10218](https://arxiv.org/abs/2512.10218)); and 33 % of contamination labels are themselves false positives ([2603.21454](https://arxiv.org/abs/2603.21454)).
5. **"Our result generalises across scaffolds."** DCAS: fine-tuned models degrade under non-training scaffolds while base models do not ([2608.06113](https://arxiv.org/abs/2608.06113)); harnesses span 20+ pp for a fixed model ([2606.17799](https://arxiv.org/abs/2606.17799)).
6. **"Our LLM-judge verifier increases correctness."** Verification chains can produce 100 % sycophantic confirmation ([2603.21454](https://arxiv.org/abs/2603.21454)); judge alignment must be measured per-task, not asserted.
7. **"We report Pass@1"** with no reliability metric. τ-bench's pass^k exists precisely because agents are inconsistent (GPT-4o <50 % success, pass^8 <25 % in retail) ([2406.12045](https://arxiv.org/abs/2406.12045)).
8. **"We improved the score by tuning on the public split."** Best-of-M optimism adds ~6 pp at M = 20 on 129 tasks (§8.5); Bad Genius shows harness shortcuts survive task holdout ([2609.18366](https://arxiv.org/abs/2609.18366)).
9. **Reporting a score without the run ledger.** 0 of 50 audited repos report failed/errored/skipped runs; 37 documented rule-dependent score changes ([2605.12131](https://arxiv.org/abs/2605.12131)).
10. **Treating a single end-to-end number as measuring "the model."** It measures a model×harness×environment×context composite ([2606.17799](https://arxiv.org/abs/2606.17799)), and construct validity compounds multiplicatively to <=34 % under generous assumptions ([2608.00794](https://arxiv.org/abs/2608.00794)).
11. **Claiming a causal failure explanation from an LLM-labelled taxonomy.** Best zero-shot step attribution 14.2 %, some below random ([2505.00212](https://arxiv.org/abs/2505.00212)); best trace judge 11 % ([2505.08638](https://arxiv.org/abs/2505.08638)).
12. **Assuming the public dev set predicts the private hidden set.** Our dev set is 4 famous, pre-cutoff public repos with shipped gold patches; the hidden set is private repos with a different dependency graph. All the dev→hidden degradations above are of exactly this form.

**Positive framing for our paper:** instead of claiming a rank, ship (a) a **rollout card** per arm, (b) a **paired Δ with CI and n_eff** on a pre-registered dev protocol, (c) a **hand-annotated failure taxonomy with κ**, (d) a **mutation/counterfactual holdout** against shortcut harnesses, and (e) an explicit statement that n = 58 cannot order systems. That is a *stronger* paper than a rank claim, and it is defensible against every citation above.

---

## 11. Explicit corrections and additions to priorart.md

| priorart.md says | Correction / addition | Evidence |
|---|---|---|
| §1.1 "SWE-bench Verified is the number everyone quotes" | Verified was **deprecated by OpenAI on 2026-02-23** as contaminated, with >=59.4 % of audited failing tasks having flawed tests. | [OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) |
| §1.1 cites "2510.08996 or similar" for contamination | **2510.08996 is *Saving SWE-Bench*, a query-realism mutation study** (>50 % overestimation), not a contamination paper. The contamination canon is 2505.23419, 2505.20411, 2506.12286, 2512.10218, 2603.21454. | [2510.08996](https://arxiv.org/abs/2510.08996) |
| §1.5 (LB 0.24 is "not 24 % of Verified") | Correct, and stronger: the LB is **exactly 58 tasks**, display is **truncated** floor(k/58), and the median team is 7/58. | measured, §1 |
| §2.4 "Agentless beat every open agent" | Still true for 2024, but the *reason* is now decomposed: localisation is usually adequate on public repos; **edit quality** is the residual ([2603.24631](https://arxiv.org/abs/2603.24631)). | [2603.24631](https://arxiv.org/abs/2603.24631) |
| §3.5 "no controlled study of LoRA-only SFT at 30B" | Still open, but **DCAS adds a new LoRA risk**: adapters fine-tuned under a different scaffold degrade under ours. | [2608.06113](https://arxiv.org/abs/2608.06113) |
| §2.6/§3.4 "sampling + selection is the biggest lever" | Unchanged, but add the ceiling: selection cannot exceed **n_eff** and can't be validated on 58 tasks; report paired Δ, not rank. | [2609.17394](https://arxiv.org/abs/2609.17394) |
| §6 "12 h / 120 tasks = 360 s/task" | Unchanged; add that the *evaluation* is 58 (public) / ~58 (private), so per-task time variance costs rank directly. | §1 |
| Missing | **Failure-taxonomy subfield** (MAST, TRAIL, Who&When, AgenTracer, FAMAS), **benchmark-validity subfield** (SWE-Bench+, Are-Solved, ABA, SpecGuard, BetterBench, Rollout Cards, Bad Genius), **statistical methodology** (Miller, Bowyer, Card, Bouthillier, Arcuri–Briand, Kübler). | §2–§9 |

---

## 12. Open questions / [UNCERTAIN]

1. **Pre-filter pool size for Verified (1,699?)** — not re-verified; OpenAI's article body is client-rendered. Verified facts: 500 final, 93 developers, 3 annotators/sample, Epoch uses 484.
2. **Exact hidden-set size.** The brief says ~58 public + ~120 hidden; the data description ships 129 public dev tasks. Whether the final score is /58 or /116 changes the CI width by sqrt(2) but not the conclusions.
3. **OpenHands SDK "system-attributable failure" percentages** ([2511.03690](https://arxiv.org/abs/2511.03690)) — cited in priorart as a claim but not re-read here; the number would strengthen §9.
4. **2609.17394 is an observational single-team audit** with no model runs; its percentages are one group's extraction. Directionally consistent with 2606.17799 independently.
5. **Whether memorisation raises the floor while genuine difficulty survives** — the reconciliation proposed in §3 is untested by any paper I found.
6. **No published study of sub-100-task paired protocols for SWE agents** — §8's design is derived from standard power mathematics, not from a SWE-specific precedent. That gap is itself a paper contribution.
7. **Whether any competition-style floor(k/n) display convention is documented** — the 58-denominator and truncation are inferred from 2503 observations and fit uniquely among simple denominators, but the Kaggle UI convention is not documented publicly.

---

## Appendix — source index

**Competition**: [leaderboard.json](../../evidence/api/leaderboard.json) · [main_Evaluation.md](../../evidence/competition-pages/main/Evaluation.md) · [main_data-description.md](../../evidence/competition-pages/main/data-description.md)

**Verified / annotation / deprecation**: [OpenAI Introducing SWE-bench Verified (2024-08-13)](https://openai.com/index/introducing-swe-bench-verified/) · [OpenAI why we no longer evaluate it (2026-02-23)](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) · [OpenAI separating signal from noise (2026-07-08)](https://openai.com/index/separating-signal-from-noise-coding-evaluations/) · [swebench.com/verified.html](https://www.swebench.com/verified.html) · [Epoch AI card](https://epoch.ai/benchmarks/swe-bench-verified) · [GIGAZINE summary](https://gigazine.net/gsc_news/en/20260429-swe-bench-verified/)

**Benchmark validity**: [SWE-Bench+ 2410.06992](https://arxiv.org/abs/2410.06992) · [Are Solved Issues Really Solved 2503.15223](https://arxiv.org/abs/2503.15223) · [Beyond Final Code 2503.12374](https://arxiv.org/abs/2503.12374) · [ABA 2605.26079](https://arxiv.org/abs/2605.26079) · [Saving SWE-Bench 2510.08996](https://arxiv.org/abs/2510.08996) · [SpecGuard 2610.09159](https://arxiv.org/abs/2610.09159) · [BetterBench 2411.12990](https://arxiv.org/abs/2411.12990) · [Measurement Without Validity 2608.00794](https://arxiv.org/abs/2608.00794) · [Rollout Cards 2605.12131](https://arxiv.org/abs/2605.12131) · [Bad Genius 2609.18366](https://arxiv.org/abs/2609.18366)

**Contamination / live suites**: [SWE-bench-Live 2505.23419](https://arxiv.org/abs/2505.23419) · [SWE-rebench 2505.20411](https://arxiv.org/abs/2505.20411) · [SWE-Bench Illusion 2506.12286](https://arxiv.org/abs/2506.12286) · [Does Verified Test Ability or Memory 2512.10218](https://arxiv.org/abs/2512.10218) · [Cross-Context Verification 2603.21454](https://arxiv.org/abs/2603.21454) · [SWE-bench Pro 2509.16941](https://arxiv.org/abs/2509.16941) · [Multi-SWE-bench 2504.02605](https://arxiv.org/abs/2504.02605)

**Scaffold vs model / failure analysis**: [Coding Agents Have Converged 2609.17394](https://arxiv.org/abs/2609.17394) · [Position: Benchmarks Misaligned 2606.17799](https://arxiv.org/abs/2606.17799) · [DCAS 2608.06113](https://arxiv.org/abs/2608.06113) · [Coherence Collapse 2603.24631](https://arxiv.org/abs/2603.24631) · [MAST 2503.13657](https://arxiv.org/abs/2503.13657) · [TRAIL 2505.08638](https://arxiv.org/abs/2505.08638) · [Who&When 2505.00212](https://arxiv.org/abs/2505.00212) · [AgenTracer 2509.03312](https://arxiv.org/abs/2509.03312) · [FAMAS 2509.13782](https://arxiv.org/abs/2509.13782) · [Code Agent Behaviour 2511.00197](https://arxiv.org/abs/2511.00197)

**Statistics / methodology**: [Adding Error Bars 2411.00640](https://arxiv.org/abs/2411.00640) · [Don't Use the CLT 2503.01747](https://arxiv.org/abs/2503.01747) · [When LLMs Get Significantly Worse 2602.10144](https://arxiv.org/abs/2602.10144) · [With Little Power 2010.06595](https://arxiv.org/abs/2010.06595) · [Variance in ML Benchmarks 2103.03098](https://arxiv.org/abs/2103.03098) · [Benchmark Lottery 2107.07002](https://arxiv.org/abs/2107.07002) · [ImageNet Generalize 1902.10811](https://arxiv.org/abs/1902.10811) · [Arcuri & Briand ICSE 2011](https://dl.acm.org/doi/10.1145/1985793.1985795) · [Arcuri & Briand STVR 2014](https://dl.acm.org/doi/10.1002/stvr.1486) · [τ-bench 2406.12045](https://arxiv.org/abs/2406.12045)

*End of Theme 5 document.*

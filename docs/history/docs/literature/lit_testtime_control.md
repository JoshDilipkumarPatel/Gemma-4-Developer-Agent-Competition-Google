# Test-Time Compute, Verifier Selection and Agent Control Under a Hard Budget
### Angle: *Google - The Gemma 4 Developer Agent Competition* (Kaggle 149921) - companion to `priorart.md`

> **The regime, fixed.** One frozen `gemma-4-31b-it-qat-w4a16-ct` (31B, int4 W4A16), LoRA-only PEFT,
> 9 tools, **no parallel tool calls**, 32,768-token serving window, fully offline at eval.
> Score = binary PASS/FAIL over **~120 hidden tasks from private repos**, processed
> **STRICTLY SEQUENTIALLY**, with a **hard 12 h wall clock covering all tasks including sandbox setup**
> (validation excluded). Gold `test_patch` is **never visible**. Public LB leader = **0.24** (14/58).
> **Naive arithmetic: 43,200 s / 120 tasks = 360 s per task, including sandbox setup.**

> **Scope of this document.** `priorart.md` §6 sketched the budget engineering. This document
> goes deeper on four things: (i) what test-time compute + selection actually buys at 32B scale,
> (ii) what a verifier can measure when the gold tests are invisible, (iii) the agent-control and
> scheduling literature that governs *when to stop*, and (iv) an executable anytime budget policy.
> Unverified claims are flagged **[UNCERTAIN]**.

**Status.** Written incrementally. Sections are appended as research completes.

---

## Table of contents

1. [Framing: the exact budget regime and where the literature is silent](#1-framing)
2. [Agentless and descendants: hierarchical localisation](#2-agentless)
3. [CodeMonkeys: test-time compute for SWE, with numbers](#3-codemonkeys)
4. [Tree search over edits: SWE-Search / MCTS, Moatless](#4-search)
5. [Patch sampling, self-consistency, majority voting and scaling curves](#5-sampling)
6. [Execution-free verifiers and critic models (no gold tests)](#6-execution-free-verifiers-and-critic-models-no-gold-tests)
7. [Generated tests as a substitute oracle](#7-generated-tests-as-a-substitute-oracle)
8. [Agent failure, control, and anytime behaviour](#8-agent-failure-control-and-anytime-behaviour)
9. [Context compaction and long-run resolve rate](#9-context-compaction-and-long-run-resolve-rate)
10. [Answers to the four questions](#10-answers-to-the-four-questions)
11. [What I could not verify](#11-what-i-could-not-verify)

---

## 1. Framing: the exact budget regime, and where the literature is silent

### 1.1 The literature's budget model is not this competition's budget model

Almost every test-time-scaling (TTS) result for code/SWE reports its budget in **USD, tokens, or number of samples**, and implicitly assumes: (a) unlimited wall clock, (b) unlimited concurrency, (c) the benchmark is a *set* you can process in any order, and (d) cost overruns are someone else's problem. This competition has none of those properties.

| Axis | Canonical SWE-TTS literature | This competition |
|---|---|---|
| Budget unit | USD (CodeMonkeys ~\$2,300), samples (Monkeys 250), tokens | **wall clock: 43,200 s hard, all tasks** |
| Concurrency | embarrassingly parallel over 500 instances | **strictly sequential tasks**; no parallel tool calls |
| Per-task flexibility | unbounded (best-of-N) | **~360 s average, incl. sandbox setup** |
| Failure mode of overspend | bigger bill | **later tasks never run = guaranteed 0s** |
| Selector | often oracle / gold tests | **gold tests invisible** |
| Ordering | irrelevant (set metric) | fixed sequence, but *policy* may change per task |

**The asymmetry that matters:** in the literature, spending 10x the mean cost on one problem costs money. Here it costs **2.7 other tasks' entire budget** (`10 × 360 s = 3,600 s ≈ 10 tasks`). Any per-task policy must therefore be justified in units of *tasks displaced*, not dollars. This reframing alone invalidates most published "sample N candidates" advice at our scale.

### 1.2 The arithmetic, and what it kills

`43,200 s / 120 tasks = 360 s/task` **including the two-container sandbox setup** (see [priorart.md](priorart.md) §6). Worked consequences:

| Recipe imported from the literature | Samples | Assumed per-sample cost | Wall clock/task | Over budget by |
|---|---|---|---|---|
| [Large Language Monkeys](https://arxiv.org/abs/2407.21787) SWE-bench Lite coverage point | 250 | ~30 s (optimistic) | 7,500 s | **20.8x** |
| [CodeMonkeys](https://arxiv.org/abs/2501.14723) editing state machines | ~10-40 edits | ~60 s | 600-2,400 s | 1.7-6.7x |
| [SWE-Replay](https://arxiv.org/abs/2601.22129) / [LatentSift](https://arxiv.org/abs/2609.36371) hybrid **Best@16** | 16 | ~60 s | 960 s | **2.7x** |
| 4 replicas, fully busy (upper bound) | k | — | 360 s buys up to **1,440 GPU-s** | — |

So: **k ≈ 4-8 candidates is the entire parallel-sampling allowance per task** if each candidate trajectory costs on the order of a minute of decoding, and k ≈ 16 only if we accept ~2.7x overrun on that task. This is the single most important quantitative constraint in the whole project, and no paper writes it down for us — because no paper has a hard wall-clock budget over a fixed number of tasks.

### 1.3 Coverage ≠ score: the selection discount

The literature's seductive number is **coverage** (a.k.a. pass@k / oracle selection): the fraction of tasks solved by *any* sample. What we are scored on is **resolved@budget after selection by a selector that cannot see the gold tests**. The two are far apart, and the gap has been measured:

* [CodeMonkeys](https://arxiv.org/abs/2501.14723) achieves **69.8% coverage** on SWE-bench Verified but **57.4% resolved** at ~\$2,300. Its own analysis: the best selector (selection state machine after top-3 filtering with generated tests) *"recovers approximately half of the difference between the random selection floor and the oracle selection ceiling"*. **A 50% selection discount is the default assumption.**
* [R2E-Gym](https://arxiv.org/abs/2504.07164): test-based and execution-free verifiers **each saturate around 42-43%** individually; only their combination reaches 51% — i.e. neither verifier family is close to the oracle.
* [Large Language Monkeys](https://arxiv.org/abs/2407.21787): coverage on SWE-bench Lite rises 15.9% -> 56% from 1 -> 250 samples, but *"common methods to pick correct solutions, such as majority voting or reward models, plateau beyond several hundred samples and fail to fully scale with the sample budget."*

### 1.4 Is there published work on budget-aware sequencing/allocation for coding agents?

**No — not for this setting.** Explicitly, after targeted search, the closest published work is:

| Work | What it allocates | Setting | Gap to ours |
|---|---|---|---|
| [Strategic Scaling of Test-Time Compute: A Bandit Learning Approach](https://arxiv.org/abs/2506.12721) (ICLR 2026) | samples per **query**, online, to maximise total accuracy under a compute budget | MATH-500, LiveCodeBench | queries are i.i.d. and *order-free*; no wall clock; not SWE/repo-level |
| [On Time, Within Budget: Constraint-Driven Online Resource Allocation for Agentic Workflows](https://arxiv.org/abs/2605.06110) | model + #samples per **subtask** of one dependency-structured workflow, under budget B and deadline D | CodeFlow, ProofFlow | one workflow, not a fleet of independent repo tasks; optimises P(complete) not total resolved count |
| [AgentTTS](https://arxiv.org/abs/2508.00890) | model + budget per **subtask** of a multi-stage pipeline (incl. a software-dev pipeline) | multi-stage QA/dev | assumes one task; search is offline-ish; no hard deadline |
| [Coda](https://arxiv.org/abs/2603.08659) | tokens per **prompt** via a policy-internal difficulty signal | reasoning benchmarks | per-prompt only; no cross-task allocation |
| [Agent-REINFORCE / Optimizable Graph](https://arxiv.org/abs/2511.00086) | TTS architecture/model-combination graph under a fixed budget | MATH/MMLU | single task; latency as objective, not hard deadline |
| [SWE-Replay](https://arxiv.org/abs/2601.22129) | *within-task* explore-vs-exploit of trajectories | SWE-bench Verified/Pro/Multilingual | reduces cost 17.4% at **+3.8%** resolve; no cross-task policy |
| **[TRIAGE](https://arxiv.org/abs/2605.13414)** (2026) | **selection + sequencing + per-problem allocation** of a *queue of problems* under a finite token budget, committed *before* execution feedback | competition math, grad science, **code generation**, multidisciplinary | **the closest work that exists.** It is an *evaluation framework* for LLM triage skill, not an engineered policy for repo-level SWE; token budget not wall clock; no sandbox setup cost |
| **[Thinking Hard, Not Smart](https://arxiv.org/abs/2608.07968)** (2026) | shared token budget across questions | reasoning exam | **negative result:** models "fail to allocate a shared budget strategically"; they follow presentation order and neglect later questions; difficulty affects effort *reactively, not prospectively* |
| **[Uncertainty-Aware Budget Allocation (UAB)](https://arxiv.org/abs/2605.26849)** (2026) | samples per question via concave integer optimisation + marginal-greedy, difficulty from **average negative log-likelihood** (free, from output logprobs) | 6 models 1.5B-27B, 5 reasoning benchmarks | up to **+3pp average accuracy / +5pp per benchmark** over uniform at equal budget; includes wall-clock and token-efficiency ablations; reasoning not SWE |

**Conclusion: cross-task, deadline-aware allocation for a sequential fleet of coding-agent tasks is **narrower than it first looked — and still open**.** The Bandit-TTS paper is the nearest formalisation (it even proves better compute efficiency than uniform allocation) but it allocates *uniformly-priced i.i.d. samples across queries*, whereas SWE tasks have (i) per-task setup overhead, (ii) heavy-tailed cost distributions, (iii) non-exchangeable difficulty, and (iv) a hard deadline rather than a budget. ### 1.4.1 Correction after deeper search — what exactly is already done

The three 2026 entries added above mean the honest statement is **not** "nothing exists". Precisely:

* **Cross-query *allocation* under a budget is solved in theory and demonstrated on reasoning:** bandit TTS (+15% relative on MATH-500), UAB (+3pp average), Snell's compute-optimal policy (4x more efficient than best-of-N). The *policy shape* is known: probe cheaply, estimate difficulty from a free signal, then greedily allocate the remainder to the most uncertain items.
* **Cross-question *rationing by the model itself* fails** (Thinking Hard, Not Smart; TRIAGE finds "substantial gaps in prospective metacognitive control"). Therefore, for this competition, **do not ask Gemma-4 to budget itself — hard-code the policy.** This is one of the most actionable findings in this document.
* **What is genuinely missing:** a deadline-aware policy for a **sequential fleet of repo-level coding tasks** where (i) per-task cost is heavy-tailed and includes non-GPU sandbox setup, (ii) candidate quality cannot be checked against gold tests, (iii) the objective is *count of tasks resolved* under a hard wall clock, and (iv) an overrunning task destroys other tasks' budgets. TRIAGE evaluates the capability on *single-turn code generation*; OnTime optimises one workflow; nobody closes the loop on a SWE agent fleet. **That is the paper.**

---

## 2. Agentless and descendants: the right chassis under a wall-clock deadline

### 2.1 Agentless itself

[Agentless](https://arxiv.org/abs/2407.01489) (Xia et al., FSE 2025; journal version *Demystifying LLM-Based Software Engineering Agents*, [10.1145/3715754](https://dl.acm.org/doi/full/10.1145/3715754)) is a **three-phase fixed pipeline**:

1. **Hierarchical localisation** — file level -> class/function level -> line/edit level, combining LLM prompting with IR/embedding retrieval. There is no policy over future actions.
2. **Repair** — sample multiple candidate patches emitted as **machine-applicable diffs** (not free-form file rewrites).
3. **Patch validation** — generate **reproduction tests**, run them against candidates, plus regression tests, then re-rank and submit one patch.

Reported: **32.00% / 96 fixes on SWE-bench Lite for \$0.70 per full run**, beating every open agent of its time; adopted by OpenAI to demo GPT-4o and o1. Audit of SWE-bench Lite: 4.3% of problems contain the gold patch in the description, 10.0% lack critical information, 5.0% contain misleading solutions.

**Why this is the right chassis for a hard deadline.** Every stage has a *bounded, predictable* cost: localisation is a fixed number of short calls, repair is k samples, validation is m test runs. Nothing in the pipeline can enter an unbounded ReAct loop. Contrast a free-roaming agent, whose cost distribution is heavy-tailed exactly on the tasks it will fail anyway (SWE-agent's *"succeed fast, fail slowly"*).

**Its weakness is also budget-relevant.** The validation stage is the token-hungry part, and it is the part that buys the selection discount (§1.3). [SWE-Fixer](https://arxiv.org/abs/2501.05040) says this plainly: Agentless *"introduces significant complexity in the editing stage by requiring the LLM to generate patches, reproduce tests, and select test files, resulting in a heavy and demanding pipeline that is difficult for open-source LLMs to learn and execute"*; its own two-module simplification (retrieval -> editing, with a 7B retriever and a 72B editor) reaches **23.3% SWE-bench Lite / 30.2% Verified** and is *cheaper*. For a 31B model with 360 s/task, this is a live design axis: **spend the budget on candidates or on validation?**

### 2.2 Descendants and what each one changes

| System | Change vs Agentless | Measured effect | Budget implication |
|---|---|---|---|
| [SWE-Fixer](https://arxiv.org/abs/2501.05040) | drop the heavy validation stage; trained retrieval + trained editing | 23.3% Lite / 30.2% Verified, open weights | cheaper per task, lower ceiling |
| [Kimi-Dev](https://arxiv.org/abs/2509.23045) | agentless *workflow* + 72B SFT | **60.4% Verified** agentless vs 48.6% as SWE-agent | workflow > agent loop at equal model |
| [TestPrune](https://arxiv.org/abs/2510.18270) | reuse & **minimise the repo's existing regression tests** for reproduction and patch validation | **+6.2-9.0% relative** issue-reproduction, **+8.0-12.9% relative** issue-resolution inside Agentless/SWE-Agent/Trae on Lite+Verified; negligible API cost | turns validation from "generate tests" into "select tests" = far cheaper in wall clock |
| [SWEzze / Oracle-Guided Context Distillation](https://arxiv.org/abs/2603.28119) | compress the repo context fed to Agentless | **~6x compression**, token budget **-51.8% to -71.3%**, resolution **+5.0% to +9.2%** (GPT-5.2, DeepSeek-V3.2, Qwen3-Coder-Next) | directly buys wall clock; compaction can *raise* resolve rate, not just reduce cost |
| [Dissecting the SWE-Bench Leaderboards](https://arxiv.org/abs/2506.17208) | survey of **80 unique approaches** across 79 Lite + 99 Verified entries | taxonomy incl. explicit *patch verification* and *patch ranking/selection* stages | evidence that selection is now a standard architectural component |

### 2.3 Hierarchical localisation, the part that ships with the data

The competition ships a per-instance **directed call multigraph with full function source on every node**, plus 256-d node embeddings and three graph tools. That is precisely the artefact the strongest localisation papers build:

* [LocAgent](https://arxiv.org/abs/2503.09089) — heterogeneous code graph + LLM multi-hop search: **92.7% file-level localisation accuracy** with a **fine-tuned Qwen2.5-Coder-32B**, ~**86% cost reduction**, **+12% issue-resolution Pass@10** downstream. A 32B model beating far larger proprietary localisers is exactly our regime.
* [RepoGraph](https://arxiv.org/abs/2410.14684) — **+32.8% average relative improvement across four existing SWE-bench systems**, no retraining.
* [Repository Memory](https://arxiv.org/abs/2510.01003) — adds commit-history/issue memory to localisation; free offline via `git log`/`git blame` on forward-history-stripped snapshots.

**Budget reading:** localisation is the cheapest place to be good and the most expensive place to be bad (bad localisation wastes every downstream sample). Because the graph is precomputed, this is a CPU-cheap, GPU-light optimisation — spend engineering here first.

### 2.4 The one fact that decides the validation design

[SWT-Bench](https://arxiv.org/abs/2406.12952) measured the *existing* test suites of the SWE-bench-style repositories: on average **0.0 fail-to-pass (F->P) tests exist** for the target issue (median 0, max 4), against ~117 pre-existing pass-to-pass tests and suites already covering ~70% of lines. Translation: **at eval time, running the repo's existing tests tells you almost nothing about whether you fixed the target bug** — it is a *regression* oracle only. Any plan that says "run the tests until green" is arithmetically dead on arrival. The signal must come from (a) generated reproduction tests, (b) execution-free verifiers, or (c) consensus across samples. Sections §6 and §7 quantify all three.


## 3. CodeMonkeys: test-time compute for SWE, with numbers

[CodeMonkeys](https://arxiv.org/abs/2501.14723) (Stanford, Jan 2025) is the most directly relevant engineering study: it is the only paper that scales *both* serial and parallel test-time compute inside a real SWE-bench solver **and reports the cost breakdown**.

**Architecture (3 stages).**
1. **Context gathering, amortised.** A cheap local model (Qwen2.5-Coder-32B-Instruct) reads *every file* in the repo and produces a relevance ranking/filter. Because it is done once per issue up front, it "contributes only **15%** to total costs" — the exchange rate for context quality in a parallel-scaling regime.
2. **Candidate generation as (edit, test) pairs.** Multi-turn **state machines** that write an edit, generate tests, run them, and iterate on execution feedback. "Serial" scaling = more iterations per trajectory; "parallel" scaling = more trajectories per issue.
3. **Selection.** Test-based voting filters the candidate pool, then a dedicated **multi-turn selection trajectory** writes and runs *new* discriminating tests among the survivors.

**Headline numbers.**

| Quantity | Value |
|---|---|
| Coverage (any candidate correct) | **69.8%** SWE-bench Verified |
| Resolved after selection | **57.4%** |
| Inference cost | **~\$2,300** for 500 instances (~\$4.60/instance) |
| Selection quality | the best selector "recovers **approximately half** of the difference between the random selection floor and the oracle selection ceiling" |
| Ensemble selection over existing top submissions | **66.2%**, beating the best ensemble member |
| Cost split | gen. edits **59.6%**, gen. tests **19.2%**, context **14.6%**, selection **5.8%**, ranking 0.9% |

**Two budget findings that should shape our policy** (both are verbatim from the paper):

1. *"Different ways of allocating an inference budget between serial and parallel scaling often lead to similar coverage values"* — there is an iso-coverage frontier over (breadth x depth) at fixed cost.
2. *"Two configurations with the same coverage will not necessarily obtain the same final score after selection. Scaling up parallel compute by generating many candidates can make selection more difficult, while generating a single, deep trajectory with a large number of iterations eliminates the selection problem."*

**(2) is the key result for a 360 s/task budget.** We can afford k ≈ 4-8 candidates, and our selector is weak (§6). Under those conditions the *value of breadth is discounted twice*: once by the imperfect selector, once by the selector's degradation as k grows. The budget-efficient regime is therefore **depth**: fewer candidates, more execution-feedback iterations each, more of the budget on making candidate #1 good rather than on generating candidates #5-8 and hoping the selector picks right. This inverts the naive reading of the Monkeys/sampling literature and is the single most defensible design choice in this document.

**Caveat.** CodeMonkeys uses Claude 3.5 Sonnet as the primary model; its trajectories are far stronger than a 31B int4 Gemma. Its *coverage* number is not transferable; its *allocation* result (iso-coverage frontier, selection cost of breadth) is structural and should transfer.

---

## 4. Tree search over edits: SWE-Search, SWE-Exp, SWE-Replay, and where the budget goes

### 4.1 SWE-Search (full MCTS): what it costs and what it buys

[SWE-Search](https://arxiv.org/abs/2410.20285) runs MCTS over SWE-agent trajectories with three additions: a **Value Agent** producing a numeric value + natural-language critique per node, a **Discriminator Agent** doing multi-agent debate at decision points, and backtracking. Result: **+23% relative improvement across five models** on SWE-bench Lite vs the same agent without MCTS.

The mechanism is real (backtracking escapes dead ends that a linear ReAct loop cannot); the cost is also real — every node expansion is a full agent step plus a value-model query, and [SWE-Replay](https://arxiv.org/abs/2601.22129) notes value agents "can suffer from model miscalibration". **A 31B int4 model is exactly the regime where a self-generated numeric value estimate is least trustworthy.** Verdict for this competition: do not run full MCTS; run at most a 2-3 node shallow search, and only in the candidate-selection stage, not the trajectory stage.

### 4.2 The 2025-2026 correction: search without value estimates

| System | Mechanism | Measured | Cost story |
|---|---|---|---|
| [SWE-Exp](https://arxiv.org/abs/2507.23361) | experience reuse: MCTS agents are "memoryless explorers" that re-explore failed trajectories; store and reuse repair experience | [UNCERTAIN: abstract states the diagnosis, headline delta not extracted] | reduces redundant exploration |
| [SWE-Replay](https://arxiv.org/abs/2601.22129) | **no value estimates**: recycle archived trajectories, dynamically choose explore-from-scratch vs branch-at-a-critical-intermediate-step | SWE-bench Verified: **cost -17.4%** at **+3.8%** resolve; generalises to Pro/Multilingual | the cheapest published TTS improvement |
| [Scaling TTS for Agentic Coding](https://arxiv.org/abs/2604.16529) | (a) convert each rollout to a **structured summary** (hypotheses, progress, failure modes); (b) **Recursive Tournament Voting** for parallel scaling (small-group comparisons, recursively); (c) **Parallel-Distill-Refine** for sequential scaling (new rollouts conditioned on distilled summaries) | Claude-4.5-Opus **70.9 -> 77.6** SWE-bench Verified (mini-SWE-agent), **46.9 -> 59.1** Terminal-Bench v2.0 | argues TTS for long-horizon agents is a **representation + selection** problem, "no longer generating more attempts" |
| [LatentSift](https://arxiv.org/abs/2609.36371) | replaces the LLM execution-free verifier pass with a **token-free** filter over hidden states the policy already computed (distance to banks of successful/unsuccessful reasoning-, observation- and function-call states) | cuts EF-verifier tokens **66.6-81.0%** and total verification tokens (incl. test generation) **49.1-62.1%**; hybrid **Best@16 = 59.26 -> 60.06** on DeepSWE-Preview, across 3 agents x 2 policy sizes | verification was costing as much as generation |

### 4.3 The transferable subset

Four ideas survive the budget filter, and all four are about *making each sample cheaper or more informative* rather than adding samples:

1. **Summarise trajectories before comparing them** ([2604.16529]) — comparison cost drops from "a 32k-token trajectory in context" to "a 300-token summary". With a 32,768-token window and 4-8 candidates, this is the difference between being able to compare candidates at all and not.
2. **Tournament instead of all-pairs or full debate** — *k* candidates cost *k-1* comparisons instead of O(k²); recursive narrowing keeps each comparison in a small group.
3. **Branch from an archived prefix instead of resampling from scratch** ([SWE-Replay]) — the only published TTS method whose measured effect is *strictly* cost-negative (cheaper **and** slightly better).
4. **Filter with signals you already have** — logprobs/ANLL ([UAB]) and hidden states ([LatentSift]) are free; an extra LLM verifier pass is not.

---

## 5. Patch sampling, self-consistency, majority voting and the scaling curves

### 5.1 The scaling result everyone quotes, and its limits

[Large Language Monkeys](https://arxiv.org/abs/2407.21787) (Brown et al., 2024) established inference-compute scaling by repeated sampling:

* SWE-bench Lite, DeepSeek-Coder-V2-Instruct: **15.9% with 1 sample -> 56% with 250 samples**, beating the then single-attempt SOTA of 43% produced by much stronger frontier models.
* Coverage grows roughly **log-linearly over four orders of magnitude** of samples, well modelled by an exponentiated power law (an "inference-time scaling law").
* GSM8K/MATH with Llama-3: coverage **> 95% at 10,000 samples**. AlphaCode used ~1M samples/problem.
* **The critical caveat:** *"common methods to pick correct solutions from a sample collection, such as majority voting or reward models, plateau beyond several hundred samples and fail to fully scale with the sample budget."* Coverage is a property of the sampler; score is a property of the *selector*, and selectors saturate first.

**Patch-specific caveat that is rarely stated:** for free-form text answers, majority voting means string equality over the answer. **For patches, textual majority voting is nearly meaningless** — two semantically identical fixes differ in whitespace, hunk offsets and variable naming. The usable surrogates are (a) **test-based voting** (count how many generated tests each candidate passes — CodeMonkeys, CodeT-style), or (b) an **LLM judge**. This is why CodeMonkeys combines "candidates that pass the most generated tests" with a model selection trajectory rather than voting on patch text.

### 5.2 Saturation: what the curves actually say about k

| Source | Setting | Saturates / plateaus at | Notes |
|---|---|---|---|
| [Monkeys 2407.21787](https://arxiv.org/abs/2407.21787) | SWE-bench Lite coverage | still rising at 250; log-linear | coverage, not selected score |
| [Monkeys 2407.21787](https://arxiv.org/abs/2407.21787) | majority vote / reward-model selection | **"beyond several hundred samples"** | selector is the bottleneck |
| [R2E-Gym 2504.07164](https://arxiv.org/abs/2504.07164) | test-based verifier alone | **~42-43%** | low distinguishability |
| [R2E-Gym 2504.07164](https://arxiv.org/abs/2504.07164) | execution-free verifier alone | **~42-43%** | style-biased |
| [R2E-Gym 2504.07164](https://arxiv.org/abs/2504.07164) | **hybrid** (both) | **51%** | complementarity is the win, not more samples |
| [CodeMonkeys 2501.14723](https://arxiv.org/abs/2501.14723) | selection after top-3 test filtering | recovers **~50%** of random->oracle gap | selection discount |
| [Agent-REINFORCE 2511.00086](https://arxiv.org/abs/2511.00086) | parallel **and** sequential scaling | "**saturate and decline beyond an optimal budget**" | both axes have an interior optimum |
| [Inference Compute shapes Eval 2606.17930](https://arxiv.org/abs/2606.17930) | 12 frontier models, 7 benchmarks | SWE benchmarks show "**little headroom beyond typical budgets**"; SWE-Bench Pro = mixed evidence of plateauing | *later* models benefit **less** from parallel sampling; parallel-vs-serial benefit is budget-dependent |
| [Snell 2408.03314](https://arxiv.org/abs/2408.03314) | compute-optimal per-prompt allocation vs best-of-N | **4x** compute-efficiency gain | per-prompt adaptivity, not more samples |
| [Bandit TTS 2506.12721](https://arxiv.org/abs/2506.12721) | strategic vs uniform allocation | **+11.10pp (15.04% rel) MATH-500**, **+7.41pp (14.40% rel) LiveCodeBench** | allocation beats uniform, same budget |
| [UAB 2605.26849](https://arxiv.org/abs/2605.26849) | uncertainty-aware allocation | **+3pp average**, up to **+5pp** per benchmark | ANLL as free difficulty signal |

**Reading for our k:** every selector-side result points the same way — for a *31B int4* model on *unseen private repos*, expect the selector to capture at most ~half of the coverage gap, with an optimum around **k = 4-8** for this cost regime and *declining* returns beyond it. The published sources that look like they justify k=250 (Monkeys) are measuring coverage, not score, and are measuring it on a model whose per-sample cost we cannot pay.

### 5.3 The allocation result is larger than the sampling result

Two independent 2025-2026 papers find that **how you spread a budget beats how much budget you have**, at equal cost: bandit TTS (+15% relative) and Snell's compute-optimal policy (4x efficiency, comparable to a 14x larger model without TTS). UAB obtains a further +3pp from a *free* difficulty signal. None of these is a SWE agent, but the mechanism — probe once, estimate difficulty cheaply, spend the rest where uncertainty is highest — is the skeleton of the budget policy in §10.4.


## 6. Execution-free verifiers and critic models (no gold tests)

### 6.1 Five families of signal, ranked by cost

Without the gold `test_patch`, patch selection can use exactly five kinds of evidence. They are not substitutes; the measured result is that they are **complementary**.

| # | Family | What it costs | Representative measured accuracy |
|---|---|---|---|
| 1 | **Policy-internal signal** (logprob/ANLL, hidden state, entropy) | **free** — already computed during sampling | [UAB](https://arxiv.org/abs/2605.26849): +3pp average accuracy from an ANLL-derived allocation; [LatentSift](https://arxiv.org/abs/2609.36371): matches a hybrid LLM-verifier pipeline at **66.6-81.0% fewer** EF-verifier tokens |
| 2 | **Consensus** (agreement of generated tests / candidates) | cheap execution | [CodeMonkeys](https://arxiv.org/abs/2501.14723): recovers **~50%** of the random->oracle gap |
| 3 | **Zero-shot LLM judge / critic** | one LLM pass per candidate — *expensive at 31B int4* | [CodeJudge](https://arxiv.org/abs/2410.02184): **80.56% average binary correctness accuracy** and **73.13%** in the reference-free setting (GPT-4-class judge, *function-level* code, not repo patches) |
| 4 | **Trained execution-free verifier / reward model** | one forward pass, needs training | [SWE-RM](https://arxiv.org/abs/2512.21919): **+10.4pp** (Qwen3-Coder-Flash 51.6 -> 62.0) and **+7.6pp** (Qwen3-Coder-Max 67.0 -> 74.6) on SWE-bench Verified via TTS; RL variant +3pp |
| 5 | **Execution of generated tests** | slowest: sandbox + a real test run | [R2E-Gym](https://arxiv.org/abs/2504.07164): test-based verifier alone **saturates ~42-43%** |

### 6.2 The central measured fact: each verifier family saturates, the *hybrid* breaks through

[R2E-Gym](https://arxiv.org/abs/2504.07164) ran the cleanest ablation in the literature:

* **test-based verifiers** -> "suffer from **low distinguishability**" (many wrong patches pass the generated tests), saturate ~**42-43%**.
* **execution-free verifiers** -> "are **biased and often rely on stylistic features**", saturate ~**42-43%**.
* **hybrid** (EF filter first, then execution) -> **51%** on SWE-bench Verified.

Two independent 2026 papers confirm the same shape. [SWE-RM](https://arxiv.org/abs/2512.21919) finds that *"two verifiers with nearly identical TTS performance can nevertheless yield very different results in RL"* and that **classification accuracy and calibration** are separate axes from selection quality. [LatentSift](https://arxiv.org/abs/2609.36371) observes that verification "can consume as many tokens as generation itself" and cuts that cost by replacing the LLM EF stage with hidden-state distances.

### 6.3 The best verifier buildable with no gold tests — concretely

Ranked by expected value per unit of our 360 s/task budget:

**Tier 0 — free (always on).**
Capture `logprobs` for every candidate patch generation and compute ANLL. This is the cheapest difficulty/confidence signal that has a measured effect ([UAB](https://arxiv.org/abs/2605.26849)). It also drives the budget policy in §10.4. *No published SWE-specific number exists for ANLL on repo-level patches* — **[UNCERTAIN]**, and the fastest thing to measure on the 129 public dev tasks.

**Tier 1 — consensus over generated tests.**
Run the *minimised* existing suite plus k generated reproduction tests against each candidate; score = number of fail-to-pass-shaped tests passed. This is CodeMonkeys' front-end filter. Expected capture: **~50% of the oracle gap** ([CodeMonkeys](https://arxiv.org/abs/2501.14723)).

**Tier 2 — a trained execution-free verifier.**
This is where the big published deltas live: **+14.3 AUC points** over the strongest open-source verifier for [Dockerless](https://arxiv.org/abs/2606.28436) (environment-free *agentic* verifier: it derives verification questions, explores the repo with sub-agents, then scores), and **+7 to +10pp resolve** for [SWE-RM](https://arxiv.org/abs/2512.21919) when used for TTS. Both are trainable at 30B-class / MoE-3B-active scale. **Caveat that must be resolved before betting on it:** Dockerless' architecture takes *"the issue x, reference patch y_ref, and candidate patch y"* — if `y_ref` is a required non-gold reference, the method is not directly usable for scoring a lone candidate at eval time. **[UNCERTAIN — verify against the paper's appendix before committing]**.

**Tier 3 — pairwise LLM judge over trajectory *summaries*.**
Two measured facts push the judge toward *pairwise over summaries* rather than absolute scoring over full trajectories: [CriticEval](https://arxiv.org/abs/2402.13764) finds GPT-4's **comparison** judgments need revision 34.83% of the time while its **corrections** need revision 48.37% (i.e. never ask the model to *fix*, only to *choose*); and [Recursive Tournament Voting](https://arxiv.org/abs/2604.16529) shows that comparing compact trajectory summaries is what makes parallel scaling work for long-horizon agents at all. Classic LLM-as-judge calibration: GPT-4 reaches ~**80%** agreement with human preference, on par with human-human agreement ([MT-Bench](https://arxiv.org/abs/2306.05685)).

**Honest expectation.** A 31B-int4 zero-shot judge should be assumed *worse* than CodeJudge's 80.56% (GPT-4-class, function-level, favourable setting). Plan on **~60-70% pairwise selection accuracy**, i.e. a selector that recovers roughly **half** the oracle gap — consistent with CodeMonkeys. **[UNCERTAIN: extrapolated; measure on the 129 public tasks.]**

**The design implication is a cascade, not a choice:** free signals -> minimise and reuse existing tests -> generated-test voting -> trained EF verifier -> pairwise judge on the top 2-3 summaries. Each stage must be *cheaper than the stage before it* and must be able to output "uncertain", which routes decision-making straight back into the budget policy.

### 6.4 Warning: verification is a first-class cost, not a free add-on

[LatentSift](https://arxiv.org/abs/2609.36371)'s premise is that verifying long interactions "can consume as many tokens as generation itself". At 360 s/task, a full LLM EF pass over 4-8 candidates is *unaffordable*. Any verifier we ship must be one of: (i) free (logprobs), (ii) a single small forward pass, or (iii) a single execution of a minimised test subset.

---

## 7. Generated tests as a substitute oracle

### 7.1 What generated tests actually buy — the honest numbers

| Result | Number | Source |
|---|---|---|
| Generated tests **double** SWE-Agent's precision on fixes that pass self-generated tests that failed before the fix | "over **twice** the precision" | [SWT-Bench](https://arxiv.org/abs/2406.12952) |
| Test-generation ensemble complements code repair | ideal ensemble of the best methods solves **+71%** more samples than the best single method | [SWT-Bench](https://arxiv.org/abs/2406.12952) (ar5iv v-latest; an earlier version of the same paper states **+88%** for the best *three* — treat the exact figure as version-dependent) |
| **Pre-existing suites are useless as bug oracles** | average **0.0 fail-to-pass tests** exist for the target issue (median 0, max 4), while ~117 pass-to-pass tests exist and suites already cover ~70% of lines | [SWT-Bench](https://arxiv.org/abs/2406.12952) |
| Agentic reproduction-test generation | **58.43%** (SWT-bench-lite) and **70.30%** (SWT-bench-verified) of issues successfully reproduced, at **\$0.14/instance** | [ReProAgent](https://arxiv.org/abs/2607.09123) |
| TDD-style test generation benchmark | 449 issues; Auto-TDD beats the strongest prior fail-to-pass rate with high coverage adequacy | [TDD-Bench Verified](https://arxiv.org/abs/2412.02883) |
| Prior fail-to-pass baselines | LIBRO **33% @pass@50** but **19.9% @pass@1**; another ChatGPT-based approach **6%** | [TDD-Bench Verified](https://arxiv.org/abs/2412.02883) |
| Industrial test improvement | **75%** of generated test cases built, **57%** passed reliably, **25%** increased coverage; **11.5%** of target classes improved; **73%** of recommendations accepted by engineers | [TestGen-LLM](https://arxiv.org/abs/2402.09171) |
| **Reusing and minimising existing tests** beats generating more | **+6.2-9.0% relative** issue-reproduction, **+8.0-12.9% relative** issue-resolution inside Agentless / SWE-Agent / Trae on Lite+Verified, at negligible API cost | [TestPrune](https://arxiv.org/abs/2510.18270) |

**Correction to the brief:** the paper usually cited as "TELPA" ([arXiv 2404.04966](https://arxiv.org/abs/2404.04966)) is *Advancing Code Coverage: Incorporating Program Analysis with Large Language Models*. TELPA targets **hard-to-cover branches** and reports **+34.10% / +25.93%** average branch-coverage improvements on 27 Python projects. It is **not** a patch-validation study, and no precision/recall numbers for discriminating good vs bad patches exist in it. **[UNCERTAIN: there may be a different 2025-2026 TELPA; the 2404.04966 attribution is what the searchable record supports.]**

### 7.2 How well do generated tests discriminate good from bad patches?

The literature is uncomfortably thin here, and what exists points both ways:

* **Optimistic:** test-based filtering doubles precision in [SWT-Bench](https://arxiv.org/abs/2406.12952); generated-test voting is the front-end of the best published SWE-bench selection pipeline ([CodeMonkeys](https://arxiv.org/abs/2501.14723)); [TestPrune](https://arxiv.org/abs/2510.18270) gets **+8.0-12.9% relative resolve** from test-based validation alone.
* **Pessimistic:** test-based verifiers have **low distinguishability** and individually saturate at **42-43%**, because *many wrong patches pass the generated tests* ([R2E-Gym](https://arxiv.org/abs/2504.07164)). A generated test that passes is weak evidence; a generated test that *fails* is comparatively strong evidence (asymmetric).

**The number the field does not report** is a clean P(candidate is correct | passes generated tests) measured against the gold FAIL_TO_PASS set on SWE-bench, as a function of the number of generated tests. **[UNCERTAIN / genuine gap.]** For this competition that number is directly measurable on the 129 public dev tasks (gold `patch` is in `tasks.jsonl`), and *should* be measured before any test-generation budget is allocated — it determines whether the reproduction-test stage is worth 60 s or 300 s per task.

### 7.3 Practical recipe at 360 s/task

1. **Don't generate from scratch first — reuse.** Take the repo's existing suite, select the tests that cover the localised functions (coverage-guided minimisation, [TestPrune](https://arxiv.org/abs/2510.18270)), and run *that* subset as the regression oracle. It is cheap, and the *regression* half of the SWE-bench criterion (PASS_TO_PASS) is exactly what it measures.
2. **Generate exactly one small reproduction test** per candidate, not a suite. Best-in-class agentic generation reproduces ~58-70% of issues ([ReProAgent](https://arxiv.org/abs/2607.09123)); simple baselines fail on 80%+ (LIBRO 19.9% @pass@1). Budget for a *low* success rate and treat a generated test that fails to fail-on-old-code as a no-op, not as evidence.
3. **Use the test result asymmetrically.** A candidate that *fails* the reproduction test is out. A candidate that *passes* it is only mildly favoured — weight it accordingly (this is the low-distinguishability finding).
4. **Do not run the full suite.** SWT-Bench repositories average >120 and up to ~4,800 pre-existing tests; running them blows both the wall clock and the context window.


## 8. Agent failure, control, and anytime behaviour

### 8.1 The failure physics

* **SWE-agent:** *"agents succeed fast and fail slowly"* — successful trajectories submit in fewer steps and cost less; an agent still flailing at step 40 almost never recovers. SWE-agent's response is the pattern we should copy at task granularity: **automatic submission on budget overrun** ([2405.15793](https://arxiv.org/abs/2405.15793)).
* **[Overthinking](https://arxiv.org/abs/2502.08235)** (Cuadron et al., ICML 2025) quantifies the pathology: reasoning models "favour extended internal reasoning chains over environmental interaction"; a higher *overthinking score* correlates with **lower** issue resolution across models on SWE-bench inside OpenHands. Its actionable result is a **selector, not a sampler**: *"selecting the solution with the lower overthinking score can improve model performance by almost **30%** while reducing computational costs by **43%**."* For us this is close to free — the ratio of reasoning tokens to environment-interacting tokens is computable from the generation itself, and candidate #1 should not automatically win.
* **[MAST](https://arxiv.org/abs/2503.13657)** (150+ annotated multi-agent traces, Cohen's kappa 0.84) groups failures into (i) specification/design, (ii) inter-agent misalignment, (iii) **task verification and termination**. Its interventions improve ChatDev by **+14%** but "do not resolve all failure cases". Note also its finding that many multi-agent systems are beaten by **best-of-N sampling** on the same model — a direct budget argument against role-play multi-agent designs in a 360 s envelope.

### 8.2 Early abort with a *recall guarantee* — the one paper that does it properly

[Doomed from the Start](https://arxiv.org/abs/2607.06503) (2026) is the cleanest treatment of "should I kill this run?":

* A **linear probe per round** reads the agent's hidden state and a gate aborts when the failure score exceeds a calibrated threshold.
* The novelty is the *guarantee*: per-round **recall budgets** are jointly searched so that eventually-successful episodes survive *all* gates at a user-specified global rate (false-abort risk accumulates across gates, so the episode-level guarantee is the one that matters).
* Results: two agent models on TextCraft, cascade meets every recall target from **90% to 97%**; at the 90% target it saves **47.1% ± 10.3%** (Qwen-2.5-7B) and **37.2% ± 8.8%** (Llama-3.2-3B) of inference compute, **1.6-1.7x** the best single-gate policy.

**Why the recall framing is exactly right for us:** aborting a run that would have succeeded silently converts a point into a zero, and there is **no penalty for a wrong patch** but a **large penalty for not running a task at all**. So our abort policy should be *budget-protective, not task-protective*: kill a run only when the expected remaining value is below the opportunity cost of the 360 s it is holding. **[UNCERTAIN: no SWE-based version of this experiment exists — TextCraft is a text game. Measuring early-abort on our 129 dev tasks is an obvious, cheap, publishable experiment.]**

### 8.3 Stuck / repetition detection: real but unmeasured

Searchable evidence for loop detection in SWE agents is practitioner-grade, not scientific: SWE-smith's own analysis notes *"repetitive actions are a key problem"* ([2504.21798](https://arxiv.org/abs/2504.21798)); tools such as `loopbrake` and `tokeymeter` exist precisely because agents repeat themselves. **I found no published precision/recall or resolve-rate delta for a repetition detector on SWE-bench. [UNCERTAIN — genuine gap.]** The cheap, defensible signals to implement without a paper: identical tool call n-grams, no-net-file-change over w steps, the same error string m times, and a rising ratio of reasoning tokens to environment tokens (§8.1).

### 8.4 The compute-allocation principle: stop at equal marginal return

[Coda](https://arxiv.org/abs/2603.08659) (2026) formalises adaptive reasoning "as a utility maximisation problem where tokens are allocated **until the marginal accuracy gain falls below the incremental cost**", using a policy-internal difficulty signal with no external annotations: **>60% token reduction on easy tasks** while *increasing* deliberation on hard ones. [Snell et al.](https://arxiv.org/abs/2408.03314) reach the same conclusion at the prompt level — a **compute-optimal per-prompt policy is >4x more compute-efficient than best-of-N** and can beat a **~14x larger** pretrained model when the inference budget is comparable. [UAB](https://arxiv.org/abs/2605.26849) instantiates the same idea as a concave integer program solved by marginal-greedy, with an explicit **threshold-exit** ablation.

**Formal statement for our setting.** With sequential, fixed-order tasks, equal value per task, and a hard deadline `T`, the fleet-level objective is
`max sum_i p_i(t_i)  s.t.  sum_i t_i <= T`, where `p_i` is the probability task *i* is resolved given `t_i` seconds.
The Lagrangian condition is **`p_i'(t_i) = lambda` for all i** — equalise marginal success-probability per second across tasks. A uniform slice (`t_i = T/N`) is optimal **only if** all `p_i` are identical, which they are not: `p_i` is steep for tasks the model can nearly solve and flat for tasks it cannot solve at any affordable `t`. **Adaptivity is therefore worth real points, and the mechanism is known** (bandit TTS, UAB, Snell, Coda) — it has simply never been applied across a SWE-agent fleet. Note also the two levers we *do not* have: TRIAGE asks *which to attempt, in what order, and how much*; for us selection is forced (all tasks) and order is fixed by the harness, so **per-task time is the only free variable**. That narrows the contribution — and makes it tractable.

### 8.5 Can the model budget itself? No.

Two independent 2026 evaluations say no:

* [Thinking Hard, Not Smart](https://arxiv.org/abs/2608.07968): given one shared token budget across questions, models "fail to allocate a shared budget strategically"; they **follow presentation order and neglect later questions**; difficulty affects effort *reactively, not prospectively*; planning prompts spread compute more evenly but produce no value- or difficulty-aware prioritisation.
* [TRIAGE](https://arxiv.org/abs/2605.13414): models must commit to an ordered plan (selection + sequencing + allocation) before any feedback; frontier and open models alike show "substantial gaps in prospective metacognitive control", scored against an oracle with full knowledge of solvability and cost.

**Conclusion: hard-code the allocator in the harness. Never let the 31B model decide its own budget.** This is the cheapest available improvement to the whole submission, and it is directly supported by two 2026 papers.


## 9. Context compaction and long-run resolve rate

### 9.1 The controlled result: masking beats summarisation

[The Complexity Trap](https://arxiv.org/abs/2508.21433) (JetBrains Research, 2025) is the clean ablation this project needs, run on **SWE-bench with OpenHands-class agents**:

* **"A simple observation-masking strategy halves cost relative to a raw agent while matching, and sometimes slightly exceeding, the solve rate of LLM summarization."**
* Concrete: with **Qwen3-Coder 480B**, observation masking lifts solve rate from **53.8% (raw) to 54.8%**, "while remaining competitive with summarization at a lower cost".
* It also documents a **trajectory-elongation effect** (agents under a *raw* context behave as if they have a larger budget and run longer) and argues that the complexity of LLM summarisation is not justified by performance.

**Why masking is strictly preferable for us.** LLM summarisation costs a *blocking* model call on the critical path (with a 31B int4 model and a 32,768-token window, that call is not cheap in wall clock), and it introduces compression-induced hallucination, exactly as [Beyond Compaction](https://arxiv.org/abs/2606.11213) argues. Masking costs **zero GPU** and is deterministic.

### 9.2 The four context strategies compared

| Strategy | Mechanism | Measured effect | Source |
|---|---|---|---|
| Raw / none | nothing | baseline; trajectory elongation | [2508.21433](https://arxiv.org/abs/2508.21433) |
| **Observation masking** | replace old tool outputs with a placeholder | **~50% cost reduction, solve rate >= summarisation** (53.8 -> 54.8 with Qwen3-Coder 480B) | [2508.21433](https://arxiv.org/abs/2508.21433) |
| LLM summarisation ("compaction") | blocking LLM call rewrites history | matches masking at higher cost; hallucination risk | [2508.21433](https://arxiv.org/abs/2508.21433), [2606.11213](https://arxiv.org/abs/2606.11213) |
| Structured eviction (episode graph) | agent annotates typed, dependency-linked episodes; deterministic priority eviction | **1 session x 89 sequential tasks x 80M tokens with "no measurable degradation in task accuracy relative to per-task isolated sessions"** | [Beyond Compaction / CWL](https://arxiv.org/abs/2606.11213) |
| Context compression *for the task* | compress repo context fed to the repair stage | **~6x compression, -51.8% to -71.3% tokens, +5.0% to +9.2% resolve** inside Agentless | [SWEzze / 2603.28119](https://arxiv.org/abs/2603.28119) |
| Indexed external memory | keep experience out of context, index and retrieve | unbounded horizon claim | [Memex(RL) / 2603.04257](https://arxiv.org/abs/2603.04257) |

CWL's 89-sequential-task run is the closest experimental analogue to our ~120-sequential-task fleet, and it is a **single-session case study, not a benchmark** — treat it as existence proof, not a number. **[UNCERTAIN.]**

### 9.3 What to do

1. **Mask, don't summarise, by default.** Mandatory: every `run_command`/`read_file` output is truncated at ingest (§ ACI) and older observations are replaced by one-line placeholders. This alone is the single largest wall-clock saving in the harness.
2. **Keep a small structured state OUTSIDE the compactable region**: localisation verdict, files touched, current diff, test results, and a per-candidate score. Nothing that determines the final `submit_patch` may live only in the transcript. This is CWL's typed-episode idea reduced to its minimum and costs nothing.
3. **Never let compaction touch the patch.** A truncated diff is an invalid patch; a "summarised" diff is a hallucination.
4. **Compress the *repo context* with structure, not with an LLM**, and only where it pays: the graph tools already give a token-bounded, ranked symbol list (Aider-style repo map). [SWEzze](https://arxiv.org/abs/2603.28119) shows structured compression can *raise* resolve rate (+5.0-9.2%) while cutting tokens by half or more.
5. **Measure it anyway.** The competition harness reportedly implements its own compaction ([priorart.md](priorart.md) §6 flags `HARNESS_README.md` as unread); if the harness compacts, our masking policy must not fight it. Add a resolve-rate ablation with/without masking on the 129 public tasks — cheap and directly informative.

---

## 10. Answers to the four questions

### 10.1 Q1 — Optimal per-task allocation under a hard 12 h wall clock over ~120 sequential tasks

**What the literature says (this part is solid).**

1. **Adaptive beats uniform, at equal budget, and the gain is large.** [Snell et al.](https://arxiv.org/abs/2408.03314): a compute-optimal *per-prompt* policy is **>4x more compute-efficient than best-of-N** and can match a ~**14x larger** model. [Bandit TTS](https://arxiv.org/abs/2506.12721): **+11.10pp (15.04% relative) on MATH-500** and **+7.41pp (14.40% relative) on LiveCodeBench** over uniform allocation, with a proof of better compute efficiency. [UAB](https://arxiv.org/abs/2605.26849): **+3pp average**, up to **+5pp**, from a difficulty signal that costs *nothing* (ANLL from output log-probabilities). [Coda](https://arxiv.org/abs/2603.08659): **>60% token reduction on easy tasks** with no accuracy loss.
2. **The optimality condition is explicit.** Allocate until the **marginal success-probability gain per unit of resource equals the shadow price of the resource** — i.e. equalise `p_i'(t_i)` across tasks (Lagrange condition), which is Coda's marginal-optimality statement. A uniform `T/N` slice is optimal only if all tasks have identical `p_i`, which they do not: easy tasks saturate below the slice, hard tasks are truncated by it.
3. **The model cannot be trusted to do this itself.** [Thinking Hard, Not Smart](https://arxiv.org/abs/2608.07968): models follow presentation order and neglect later questions; difficulty affects effort *reactively*; planning prompts do not help. [TRIAGE](https://arxiv.org/abs/2605.13414): "substantial gaps in prospective metacognitive control". **Hard-code the allocator.**

**Is there published work on budget-aware sequencing/allocation for coding agents? — No, not for this setting.** The nearest are [TRIAGE](https://arxiv.org/abs/2605.13414) (an *evaluation* of selection + sequencing + allocation, token budget, includes single-turn code generation), [OnTime](https://arxiv.org/abs/2605.06110) (allocation *within one dependency-structured workflow*, under budget B and deadline D), [AgentTTS](https://arxiv.org/abs/2508.00890) (budget per subtask of one multi-stage task), and the bandit/UAB/Coda line (per-query/per-prompt, reasoning, no wall clock, no sandbox). **No paper assigns wall-clock slices to a fleet of independent repo-level coding tasks under a hard deadline.** Note also that in our setting **selection and sequencing are not free variables** — every task must be attempted and the order is fixed by the harness — so per-task time is the *only* control, which makes the problem cleaner than TRIAGE's and still unstudied. This is a genuine research gap **and a paper opportunity**, especially because the binding constraint here (a task that overruns destroys other tasks' budgets) has no analogue in the USD/token-budget literature.

**Concrete literature-derived default policy** (numbers are mine, derived from the above):

* Baseline **uniform slice = 360 s**; keep a **global reserve of 20-30%** of remaining time for tasks that probe as hard, funded by tasks that finish early.
* **Easy-early-exit:** if candidate #1 passes the minimised regression suite and localisation was confident, submit at **~40% of slice (~144 s)** and bank the rest.
* **Hard-extension cap: 2x slice (~720 s)**, never more, and only when the free confidence signals say "nearly solvable" (a *correct-but-incomplete* patch, per [Overthinking](https://arxiv.org/abs/2502.08235)'s overthinking-score selector and MAST's near-miss analysis).
* **Hard backstop:** at the slice deadline, submit the best patch in hand, unconditionally. No task may ever be left unsubmitted.

### 10.2 Q2 — The best verifier buildable with no access to the hidden tests, and what it reaches

**Best published verifier of any kind (no gold tests):**

| Verifier | Type | Measured |
|---|---|---|
| [Dockerless](https://arxiv.org/abs/2606.28436) | env-free **agentic** verifier (derives verification questions, explores the repo with sub-agents) | **+14.3 AUC points** over the strongest open-source verifier, on a balanced 776-sample verifier benchmark (500 SWE-bench Verified + 276 Multi-SWE-bench Flash); top-25% filtering beats training on the full pool by **1.8 / 6.4 / 3.4** points on Verified/Multilingual/Pro |
| [SWE-RM](https://arxiv.org/abs/2512.21919) | execution-free reward model, MoE **30B total / 3B active** | **+10.4pp** (Qwen3-Coder-Flash 51.6 -> 62.0) and **+7.6pp** (Qwen3-Coder-Max 67.0 -> 74.6) on SWE-bench Verified via TTS; **+3pp** on RL |
| [R2E-Gym hybrid](https://arxiv.org/abs/2504.07164) | EF filter + execution | **51%** Verified, vs **~42-43%** for either family alone |
| [CodeJudge](https://arxiv.org/abs/2410.02184) | zero-shot LLM judge with taxonomy-guided fault localisation (function-level code) | **80.56%** average binary correctness accuracy; **73.13%** reference-free |
| **Overthinking score** ([2502.08235](https://arxiv.org/abs/2502.08235)) | free: ratio of internal reasoning to environment interaction | **~+30% performance at -43% cost** by selecting the lower-overthinking candidate |
| [SWT-Bench](https://arxiv.org/abs/2406.12952) generated tests | execution | **doubles** SWE-Agent's fix precision |

**The best verifier *we* can build** is a **cascade**, cheapest-first, each stage allowed to abstain:

1. **Free:** overthinking score + ANLL/logprob of the patch tokens + candidate-vs-candidate self-agreement. *Cost: 0.*
2. **Cheap execution:** minimise the repo's existing suite to the tests covering the localised functions ([TestPrune](https://arxiv.org/abs/2510.18270), +8.0-12.9% relative resolve) and run it. *This is the only true PASS_TO_PASS oracle available and it is the one SWE-bench actually scores.*
3. **One generated reproduction test** per surviving candidate ([ReProAgent](https://arxiv.org/abs/2607.09123): 58.43% / 70.30% reproduction on SWT-bench-lite / verified at \$0.14/instance). Treat a *fail* as strong negative evidence and a *pass* as weak positive evidence ([R2E-Gym](https://arxiv.org/abs/2504.07164): low distinguishability).
4. **A trained EF verifier** if engineering time exists ([Dockerless](https://arxiv.org/abs/2606.28436)-style or [SWE-RM](https://arxiv.org/abs/2512.21919)-style) — this is the single highest-upside verifier investment; **verify the Dockerless input contract first** (it appears to take a reference patch, **[UNCERTAIN]**).
5. **Pairwise judge over trajectory summaries** on the top 2-3 candidates only ([2604.16529](https://arxiv.org/abs/2604.16529) RTV; [CriticEval](https://arxiv.org/abs/2402.13764) shows *comparison* is more reliable than *correction*).

**Expected accuracy:** plan on **65-75% pairwise selection accuracy** and a selector that recovers **~50% of the oracle gap** ([CodeMonkeys](https://arxiv.org/abs/2501.14723)). Upside if a trained EF verifier lands: **+7 to +10pp resolve**. **[UNCERTAIN: both are extrapolations onto a 31B int4 base model on unseen private repos.]**

### 10.3 Q3 — Measured gains: sampling+selection vs scaffolding vs base model

| Axis | Strongest measured effect | Cost/effort | Saturability |
|---|---|---|---|
| **(a) Sampling + selection** | Monkeys: SWE-bench Lite coverage **15.9% -> 56%** at 250 samples (log-linear over 4 orders of magnitude); [AceCoder](https://arxiv.org/abs/2502.01718): **best-of-32 + reward model = +10 pts** (Llama-3.1-8B) / **+5 pts** (Qwen2.5-Coder-7B), making the **7B match a 236B** model; [R2E-Gym](https://arxiv.org/abs/2504.07164): **34.4 -> 51%** with hybrid verifiers (+16.6); [Skywork-SWE](https://arxiv.org/abs/2506.19290): **38 -> 47%** with TTS (+9.0); [SWE-RM](https://arxiv.org/abs/2512.21919): **+7.6 to +10.4pp** with an EF verifier | inference-only, **directly spendable inside the 12 h** | **selectors plateau "beyond several hundred samples"** (Monkeys); each verifier family saturates at **42-43%** (R2E); parallel+serial scaling "**saturate and decline beyond an optimal budget**" ([2511.00086](https://arxiv.org/abs/2511.00086)); SWE benchmarks show "little headroom beyond typical budgets" and newer models benefit **less** from parallel sampling ([2606.17930](https://arxiv.org/abs/2606.17930)) |
| **(b) Scaffolding** | ACI vs shell-only **+10.7 pts** (SWE-agent, Lite); [RepoGraph](https://arxiv.org/abs/2410.14684) **+32.8% relative** across 4 systems; [RTV trajectory summarisation](https://arxiv.org/abs/2604.16529) **70.9 -> 77.6** Verified (+6.7 pts on a frontier model); [TestPrune](https://arxiv.org/abs/2510.18270) **+8.0-12.9% relative**; [SWEzze](https://arxiv.org/abs/2603.28119) **+5.0-9.2%**; Agentless **32.0% Lite for \$0.70** | engineering-time only, **no training**, **spendable now** | does not saturate in the literature, but returns diminish per unit of engineering |
| **(c) Better base model** | [SWE-Dev](https://arxiv.org/abs/2506.07636): 7B **23.4%** -> 32B **36.6%** Verified (+13.2 from scale); [SWE-Fixer](https://arxiv.org/abs/2501.05040): 30.2% Verified with open weights vs Agentless-32.0 at the time; [AceCoder](https://arxiv.org/abs/2502.01718) reward model closes a **236B-scale** gap; [SWE-RM](https://arxiv.org/abs/2512.21919): Qwen3-Coder **Flash 51.6 vs Max 67.0** (+15.4 from the base model alone) | **not spendable inside the 12 h** — requires pre-submission LoRA/RFT | scales with data; LoRA sufficiency at 31B unverified ([priorart.md](priorart.md) §3.5) |

**Ranking under *our* constraints (360 s/task, no gold tests, k ≈ 4-8):**

1. **Scaffolding (b) first — it is free at eval time and the measured effects are large.** Graph-native localisation + Agentless chassis + masking + minimised-test validation + forced submission.
2. **Sampling+selection (a) second, but only at small k.** With k ≈ 4-8 we are far below every saturation point on the *coverage* curve and right at the point where the *selector* matters most. Spend the sampling budget on **depth** (execution-feedback iterations) rather than breadth ([CodeMonkeys](https://arxiv.org/abs/2501.14723): breadth makes selection harder; depth eliminates the selection problem).
3. **Base model (c) last and only offline.** It has the largest single-model deltas (+13 to +15 points), but it cannot be bought during the run.

**Do not import the Monkeys number.** 15.9 -> 56% is *coverage* at k=250 on a model whose per-sample cost we cannot pay; with a half-effective selector and k=8 the honest expectation is closer to **(baseline) + 3-7 points** from the entire sampling+selection program.

### 10.4 Q4 — A concrete executable anytime budget policy

**Properties it must have.** (i) *Anytime*: a submittable patch exists from a very early checkpoint, so an abort is never a zero. (ii) *Deadline-safe*: a hard cap per task; the fleet never falls behind a linear schedule. (iii) *Marginal-return-driven*: keep spending on a task only while the expected gain beats the value of the second elsewhere. (iv) *Model-free control*: the 31B never chooses its own budget.

```text
INPUTS (measured during calibration on the 129 public tasks)
  T_total = 43200 s;  N = n_tasks;  setup_s = mean sandbox setup (measured, not assumed)
  p_bar[k]  = P(resolve | k candidates)            # from dev-set curve, saturating
  c_gen    = mean seconds per candidate trajectory (measure per repo)
  c_ver    = seconds for minimised regression suite;  c_test = seconds for 1 repro test

PER-TASK STATE (kept OUTSIDE the compacted context)
  best_patch, best_score, k, t_spent, conf  (conf = fused free signals)

INIT
  reserve   = 0.25 * T_total                 # banked for the hard tail
  slice(i)  = (T_total - reserve - spent) / remaining_tasks
  hard_cap  = 2.0 * slice(i)                 # never exceed

FOR each task i in harness order:
  deadline_i = now + hard_cap
  # Stage 0: setup, hard timeout
  if setup > timeout_setup: submit EMPTY/nearest patch; continue
  # Stage 1: localisation (cheap, bounded)
  L = graph_localise(2-hop, top-k seeds)      # always produces candidates
  # Stage 2: candidate 1 — depth first, then ALWAYS have something to submit
  patch1 = generate(L, iterations = deep)     # biggest single spend
  best_patch = patch1
  # Stage 3: FREE confidence probe
  conf = fuse( overthinking_score,            # ~+30% perf / -43% cost when used to SELECT
               ANLL(patch1),                  # UAB's free difficulty signal
               localisation_agreement(L),     # cross-method agreement
               tests_passed(minimised_suite) )# the only true PASS_TO_PASS oracle
  if conf == HIGH and now < 0.4*slice(i):     # easy task: bank the time
       submit(best_patch); continue
  # Stage 4: spend only while marginal return beats the shadow price
  while now < deadline_i:
      # shadow price of one second = expected points still available / seconds left
      lam = (N - i) * p_bar[1] / max(1, T_total - now)
      gain = expected_resolve_gain(next_action) / cost(next_action)
      if gain <= lam: break
      next_action = argmax over {
          generate(L_remapped, diversity=T>0.7),      # resample, not repeat
          branch_from_prefix(archive, critical_step), # SWE-Replay: cheaper AND better
          run(1 reproduction_test) and filter,        # asymmetric evidence
          pairwise_judge_top2(summaries) }            # RTV/CriticEval-style
      apply(next_action); update(best_patch, best_score)
  # Stage 5: deadline-safe exit — unconditional
  submit(best_patch)

GLOBAL GUARD (checked after every task)
  if spent > schedule(now): slice = 0.8 * slice      # fall behind -> shrink caps
  if spent < schedule(now): reserve += 0.5*(banked)  # ahead -> grow the tail fund
```

**What to compute, in priority order:** (1) the dev-set **`p_bar[k]`** curve (what does candidate #k actually add?); (2) **`c_gen` per repo** — the four public repos will have very different per-candidate costs; (3) the **fused confidence score's** AUROC for predicting resolved/not, measured on the dev set (this one number determines whether any adaptive spending is worth it); (4) **setup time variance** — the one term that can silently eat the fleet.

**When to resample vs move on.** Resample while `gain > lam` *and* the candidates are **diverse** — new localisation hypotheses or a branch from an archived prefix ([SWE-Replay](https://arxiv.org/abs/2601.22129): cheaper **and** +3.8% better), never a same-temperature repeat. Move on when any of: the cap is hit; `best_score >= conf_high`; `k >= k_max` (≈8); or the estimated `gain <= lam`. Because there is **no penalty for a wrong patch**, the asymmetry is brutal and simple: **a task you did not run scores 0 with certainty; a bad patch scores 0 with high probability and cost you nothing extra.** Therefore always submit, and prefer spending the last seconds on a *second* task's candidate #1 over a *fifth* candidate on the current one.

### 10.5 The paper opportunity, stated plainly

Three novel, measurable contributions fall out of this review, all runnable on 4xL4 with the 129 public dev tasks:

1. **Graph-native Agentless** — the shipped call graph + 256-d embeddings as the localiser, ablated against lexical/BM25 and LLM-only localisation, with the downstream resolve-rate delta. (No public paper does this on a shipped graph.)
2. **A deadline-aware per-task allocation policy for a sequential SWE-agent fleet** — the uniform-slice baseline vs the marginal-return policy in §10.4, reported as *resolved per 12 h wall clock*, not per USD. Includes the negative result that the model cannot self-allocate (§8.5).
3. **Verifier selection with no gold tests on a private-repo distribution** — the cascade in §10.2, with the missing number from §7.2 (P(correct | passes generated tests) vs number of generated tests) supplied for the first time.

---

## 11. What I could not verify

1. **Dockerless' input contract.** Its architecture is described as taking *"the issue x, reference patch y_ref, and candidate patch y"*. If `y_ref` is required, it is not usable for scoring a lone eval-time candidate. **Must be checked in the paper's appendix before any training investment.** [UNCERTAIN]
2. **Absolute AUC of Dockerless** (only the **+14.3 AUC point gap** over the strongest open-source verifier was extractable; the arXiv HTML first-100 KB truncation stops before the results table).
3. **SWE-RM's per-model numbers beyond the two quoted** (Qwen3-Coder-Flash/Max); its MoE 30B/3B-active size makes it a training project, not a drop-in.
4. **No published repetition/stuck-detector precision-recall or resolve-rate delta for SWE agents.** The cited tools (loopbrake, tokeymeter) and the SWE-smith remark are practitioner-grade. [Genuine gap]
5. **No SWE-based early-abort experiment.** [Doomed from the Start](https://arxiv.org/abs/2607.06503) is TextCraft + two small models. The compute savings (37-47%) are the best available proxy, not a SWE number.
6. **SWT-Bench's exact method-level fail-to-pass rates and the base precision that "doubling" doubles.** The arXiv HTML truncation stops before the results tables; the ensemble figure differs between versions (+88% for best three vs +71% for best four).
7. **TELPA.** [arXiv 2404.04966](https://arxiv.org/abs/2404.04966) is a branch-coverage paper, **not** a patch-validation study; the brief's description of TELPA as "text-guided generated tests for patch validation" could not be matched to any paper I found. [UNCERTAIN]
8. **The exact per-benchmark inference-scaling deltas** in [How Inference Compute Shapes Frontier LLM Evaluation](https://arxiv.org/abs/2606.17930); only its qualitative conclusions (SWE "little headroom beyond typical budgets"; serial-vs-parallel depends on budget; newer models benefit less from parallel sampling) were extractable.
9. **`HARNESS_README.md`** — still unread ([priorart.md](priorart.md) §6 flagged it). It governs the harness's own context compaction, per-task limits and `submit_patch` semantics; §9's recommendations may need to be reconciled with it.
10. **Any wall-clock-throughput measurement of `gemma-4-31b-it-qat-w4a16-ct` on an L4.** Every seconds-per-candidate figure in §1.2 and §10.4 is an estimate; the whole policy is parameterised on `c_gen`, which must be measured first.



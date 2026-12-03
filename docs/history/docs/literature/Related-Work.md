# Related Work and Synthesis
## Google · The Gemma 4 Developer Agent Competition (Kaggle 149921)

Integrated from five literature deep-dives plus the prior-art survey. Written 12 Oct 2026.

| Source file | Theme | Size |
|---|---|---|
| [lit_rl_training.md](lit_rl_training.md) | RL / post-training / data pipelines for SWE agents | 68 KB |
| [lit_code_graphs.md](lit_code_graphs.md) | Code graphs, repository retrieval, localisation | 80 KB |
| [lit_testtime_control.md](lit_testtime_control.md) | Test-time compute, verification, agent control | 41 KB |
| [lit_smallmodel_posttrain.md](lit_smallmodel_posttrain.md) | Making ≤32B models good agentic coders | 63 KB |
| [lit_failures_benchmarks.md](lit_failures_benchmarks.md) | Failure taxonomies, benchmark validity, statistics | 57 KB |
| [priorart.md](priorart.md) | Baseline survey (superseded in places — see §10) | 60 KB |

---

## 0. The four things that changed

The literature pass did not just add citations. It **invalidated two of our planned assumptions** and **relocated the opportunity**. Read this section before anything else.

### 0.1 "Localisation is the bottleneck" — **wrong, or at least mis-framed**

[Beyond Localization (2603.29067)](https://arxiv.org/abs/2603.29067) injects **ground-truth file+line spans** into three state-of-the-art repair systems on SWE-bench Lite:

| System | Baseline | With oracle localisation |
|---|---|---|
| Agentless | 28.0% | 40.3% |
| KGCompass | 29.3% | 43.0% |
| ExpeRepair | 32.7% | 39.0% |

Baseline file-hit is **already 65–85%** (Agentless gold-file-in-set 82.3%, top-1 71.7%). Given a gold span, success is 38.1%; without one, 1.2%.

> **Localisation is a GATE, not a GRADIENT.** Getting the right file is necessary and largely already achieved; *further* localisation accuracy has near-zero marginal value, and the repair ceiling even with perfect localisation is ~40%.

Our [Computational-Goal-and-Plan.md](../plan/Computational-Goal-and-Plan.md) §2.1 set "recall@10 ≥ 78%" as the headline metric. **That is the wrong primary target.** It is now demoted to a *gate check* (§9).

### 0.2 The real lever is **evidence packaging into a 32K window** — and it is unstudied

Same paper, opposite finding: **the wrapper/prompt-construction choice is worth up to +14–15 points.** Agentless under a shared repair wrapper: oracle gain collapses to **+1.3** (35.7 → 37.0). Under a shared *builder* oracle it reaches **51.0% (+15.3)**.

Combine with:
- **Retrieval saturates long before recall does**: top-20 → top-50 documents buys ~1–1.5% ([Lost in the Middle, 2307.03172](https://arxiv.org/abs/2307.03172)), and mid-context evidence can be *worse than closed-book*.
- **Successful agentic trajectories are almost always <20–30k tokens**; longer context correlates with failure ([2602.16069](https://arxiv.org/abs/2602.16069)). With *perfect* retrieval at 64k, Qwen3-Coder-30B-A3B reaches only 7%.
- We have a **hard 32,768-token window** and a **4-bit quantised 31B**.

> **The unstudied, high-value question is: how do you compress and order evidence for a quantised 31B inside 32K?** No paper sweeps this for a 4-bit model under a wall-clock budget. This is the paper.

### 0.3 Localisation *format* matters more than localisation *quality* for a small model

[CoSIL (2503.22424)](https://arxiv.org/abs/2503.22424) publishes the column the rest of the literature hides — the **empty rate** (queries that return nothing usable):

| Model | Empty rate |
|---|---|
| LocAgent-7B | **21.00%** |
| LocAgent-14B | **22.33%** |
| CoSIL | **1.00% / 0.33%** |

And [CORE-Bench (2606.11864)](https://arxiv.org/abs/2606.11864) (632 repos, 5,061 queries, pre-PR state — *exactly our setup*) shows a **0.6B in-domain-SFT retriever beating every 7B–8B off-the-shelf model**:

| Retriever | NDCG@10 | R@100 |
|---|---|---|
| CodeRankEmbed-137M | 12.1 | 32.9 |
| Qwen3-Emb-8B | 20.3 | 48.0 |
| SweRankEmbed-7B | 22.4 | 52.1 |
| **Qwen3-0.6B-SFT** | **26.5** | **59.4** |
| Qwen3-4B-SFT | 30.3 | 66.0 |
| Qwen3-8B-SFT | 32.8 | 66.4 |

> **Domain supervision beats scale** on the retrieval side, and **format repair beats retrieval gains** for small models. If we train anything small, train it to *emit usable retrieval/edits*, not to know more.

### 0.4 Our exact model has a documented, quantisation-specific failure mode

[Flat Score, Amplified Failures (2607.27275)](https://arxiv.org/abs/2607.27275) evaluates **Gemma-4-31B dense at BF16 / 8-bit / AWQ-INT4 (g=32 — the same group size as our checkpoint)** on τ²-bench:

- The aggregate score looks **lossless** at 4-bit — no cell survives multiple-comparison correction.
- The **process is damaged**: tool-name hallucination volume amplified up to **2.5×** (+17.6 points/task); in the dense telecom cell, out-of-list calls go **649 → 1,646**.
- The failure *set* is precision-invariant (rank corr ≥ 0.94; only 0.18% novel events) — quantisation **amplifies Gemma-4's pre-existing failure propensity**.
- The benchmark's generous 10-error budget **masks** this; tightening to 2 errors re-exposes a **17-point gap**.
- A targeted **error-repair prompt removes the damage exactly where it lives**.

> Our tool registry is **closed**, so unlike those authors we can add a **pre-dispatch tool validator** (name-in-enum + schema check) as a skill script. This is the single highest-certainty, lowest-cost intervention available, and it targets *our specific quantised model*.

---

## 1. The landscape in one page

| # | Theme | Strongest result | What it means for us |
|---|---|---|---|
| 1 | **Benchmark validity** | OpenAI **retired SWE-bench Verified on 2026-02-23** as "increasingly contaminated"; ≥**59.4%** of the audited failing subset had flawed tests rejecting correct fixes | Any claim of "capability" from a Verified-style score is unsafe; report score **and** reliability |
| 2 | **Statistical power** | On 58 tasks, exact McNemar power is **0.26**; P(correct ordering) is **45.7%** at a 0-pp true gap and 70.7% at 5 pp | The LB cannot order systems; use paired × repeated × graded dev-set designs |
| 3 | **Scaffold ≫ model** | Fixed model spans **20+ pp** across harnesses; within-model scaffold range **29.8 pp**; exact McNemar separates **0 of 29** adjacent top-thirty pairs | Optimise the harness, not the base model |
| 4 | **Localisation** | Oracle localisation lifts SOTA only ~6–14 pp; baseline file-hit already 65–85% | A **gate**, not the objective |
| 5 | **Evidence packaging** | Wrapper choice worth **+14–15 pp** | **The objective** |
| 6 | **Retrieval** | BM25 Acc@1 38.69 → best code embedding 52.55; graph expansion **+11.8–13.9 pp** fixed-hyperparameter; 4B + LSP = **82.67 Hit@10** | Lexical seed → structural expansion → LSP on demand |
| 7 | **Repair quality** | 60–69% of *capable*-model failures reach AND edit the correct function yet still fail ("Coherence Collapse") | The residual is **edit quality**, not retrieval |
| 8 | **Selection** | Coverage 69.8% → resolved 57.4% (~**50% selection discount**); verifier families each plateau ~42–43%, hybrid 51% | Selection is worth points but is not free |
| 9 | **Sampling budget** | k ≈ **4–8** candidates is our entire per-task allowance (k=16 ⇒ 2.7× overrun) | Sampling advice from the literature does not transfer |
| 10 | **Allocation** | **No published work** on budget-aware sequencing/allocation for coding agents | A genuine, publishable research gap |
| 11 | **Small-model post-training** | SWE-HERO-32B **62.2%**; SERA-32B **49.5%** SFT-only; SWE-World 6.2 → 68.2 | The SFT ceiling is far above the 40s we assumed |
| 12 | **LoRA reality** | LoRA *wins* for tool calling to 32B; LoRA *fails* on procedural multi-step tasks (full-FT effective rank **761–1026**) | Ship the adapter as a **format conditioner**, not a knowledge injector |
| 13 | **RL** | GSPO + rank-32 LoRA on 32B-active → **+4.7 to +20.0 pp** on six benchmarks | LoRA-RL is viable; the prior "top risk" is downgraded |
| 14 | **Reward hacking** | Pure test reward → **28.57% hacked resolved rate**; 0.56% with a quality judge + behaviour monitor | Reward must be regression-gated + monitored |
| 15 | **Quantisation** | Gemma-4-31B INT4: tool-name hallucination **×2.5**, invisible in the aggregate | Pre-dispatch tool validator |

---

## 2. Benchmarks and validity

### 2.1 SWE-bench Verified is retired — and its flaws are measured

- **OpenAI retired SWE-bench Verified on 2026-02-23**, citing increasing contamination, and now recommends SWE-bench Pro.
- Their own audit: 27.6% of the failing subset inspected, **≥59.4% had flawed tests that rejected functionally correct fixes**.
- Independent audits: **SWE-Bench+** (2410.06992) finds **32.67% solution leakage** and **31.08% weak tests** — SWE-agent + GPT-4 drops **12.47% → 3.97%** after filtering. **Are-Solved** (2503.15223) finds **7.8% false positives**, 29.6% behaviourally divergent, 66.6% of those wrong. **ABA** (2605.26079) finds **>25.7% of tasks flawed** across 168 benchmarks, and filtering **shifts rankings**.
- Contamination canon: 2505.23419 (SWE-bench-Live), 2505.20411 (SWE-rebench), 2506.12286 (**SWE-Bench Illusion**: 76% vs 53% file-path accuracy on/off SWE-bench repos), 2512.10218, 2603.21454.

**Why it matters here:** our hidden set is *privately* curated and staff confirmed 100% gold-patch validity — so **our** benchmark is likely cleaner than Verified. But we must not (a) claim general capability from it, (b) cite Verified numbers as if they were current SOTA framing, or (c) assume public-repo localisation transfers: **SWE-bench-Live file-level localisation is 28.7–48.0% vs 65–70% on Verified**. Our 4 stale public repos will overstate performance on fresh private repos.

### 2.2 Statistical power — the maths that governs our entire experimental design

Computed on the measured field (2,503 teams, LB granularity exactly 1/58):

| Design | Result |
|---|---|
| Unpaired, 80% power, n/arm for a 6-pp gap | **859** |
| Unpaired, 4-pp gap | **1,789** |
| Exact McNemar at n=58, 20% discordance | power **0.26** |
| Minimum detectable *net* difference, 58 tasks | **6 discordant pairs = 10 pp** even if *every* disagreement favours us |
| P(correct ordering) on 58 draws, true gap 0 / 2 / 5 / 10 pp | **45.7% / 55.8% / 70.7% / 89.8%** |
| Leader's Wilson 95% CI at 14/58 | **[0.150, 0.365]** — 21.6 pp wide |

**The design that works (compute is free): paired × repeated × graded.**

- MDE = √(7.849 · 2 · 0.25 / (k · n)). With n = 129 dev tasks: k=4 → 8.7 pp; **k=8 → 6.2 pp**; k=16 → 4.4 pp.
- Add a **1,000-task synthetic dev set** (SWE-smith-style bug injection into the 4 public repos, keep only test-verified instances): n=1000, k=4 → **3.1 pp**; k=8 → 2.2 pp.
- **Winner's curse:** picking the best of M configs on 129 tasks inflates the score **+5.8 pp at M=20** and **+8.2 pp at M=100** before any real gain. Use held-out folds (by repo **and** by issue age), Holm correction, and report the **median**, not the max.

This is the statistical form of the "Bad Genius" harness-shortcut problem (2609.18366) and it is a paper-grade contribution on its own.

### 2.3 Model-bound vs harness-bound: the published split

- **Harness-bound is large and measured.** Fixed Claude Opus 4.6 spans **20+ pp** across harnesses (2606.17799, KDD SE-3.0). Within-model scaffold ranges reach **29.8 pp** against an 8.8-pp spread across the top thirty, and exact McNemar separates **0 of 29** adjacent Verified top-thirty pairs (2609.17394).
- **Model-bound residual is edit quality, not retrieval.** 60–69% of capable-model failures reach **and edit** the correct functions yet still fail — the largest residual is **"Coherence Collapse"** (the agent overwrites or thrashes its own correct edit) across 16,758 trajectories / 3 architectures / 7 models (2603.24631).
- **Small models fail differently**: syntax, formatting, tool use, context management (small-vs-large failure split reported in SWE-Bench Pro, 2509.16941). **Gemma-4-31B is in this bucket** → format/tool-call discipline is the highest-yield training target.
- **Failure attribution itself is unreliable**: best zero-shot step attribution **14.2%**, some methods below random (2505.00212); reasoning LLMs <10% (2509.03312); best trace judge 11% (2505.08638). Any taxonomy we publish must be **hand-annotated with a reported κ** (MAST's 0.88 is the bar, 2503.13657).

---

## 3. Localisation and repository context

### 3.1 What is actually achievable (primary-verified)

LocAgent T4, SWE-bench Lite **file Acc@1**:

| Method | Acc@1 |
|---|---|
| BM25 | 38.69 |
| E5-base-v2 | 49.64 |
| CodeRankEmbed | 52.55 |
| Agentless-GPT-4o | 67.15 |
| SWE-agent | 77.37 |
| LocAgent-Qwen2.5-7B (ft) | **70.80** |
| LocAgent-32B (ft) | **75.91** |

> A **7B LoRA fine-tune on a code graph beats GPT-4o Agentless** — graph structure substitutes for ~30B of parameters. LocAgent's LoRA used only **768 trajectories**, which is direct evidence that small, well-targeted LoRA runs work for localisation.

**Correction to [priorart.md](priorart.md):** the quoted "LocAgent 92.7%" is **Acc@5 with Claude-3.5**. Honest open-model numbers are 75.91 Acc@1 / 92.70 Acc@5 at 32B, and 70.80 / 88.32 at 7B.

**KGCompass (2503.21710)** — missing from the prior survey and the strongest graph-guided localiser: **58.3%** single-LLM repair, **56.0%** function-level location, **$0.20**/repair, and **89.7% of located bugs had no explicit location hint** (found only by multi-hop graph traversal). *Do not mix its 58.3% with Agentless's 32.00%* — 2603.29067 reproduces KGCompass's baseline at 29.3% under a different harness.

### 3.2 Repairing our broken graph — the rank-ordered recipe

Our shipped graph has **only `calls` edges and no `async` nodes**. Every strong system uses richer structure (LocAgent: 4 edge types; LARGER 2605.16352). Recommended order:

1. **Rebuild containment** (dir → file → class → function) from the `id` strings — **zero parsing, ~minutes**.
2. **Import + inheritance edges** via pure `ast` **with alias resolution** (~200 LOC; the highest-ROI hour in this theme).
3. **Re-derive `calls`** including `self.method()` via MRO; **keep unresolved calls as dynamic-unknown edges carrying the callee name**.
4. **`async` as edge types, not new nodes**: await / async-with / async-for / concurrent-group for `asyncio.gather`.
5. **On-demand LSP resolution** (pyright/jedi) — **SemNav (2609.31176) reaches 82.67 File-Hit@10 with Gemma 4B and cuts working-context load 48.2%**. Best measured result in the theme.
6. Runtime edges via `sys.setprofile` while running the repo's own test suite.
7. GNN link prediction for unresolved call sites (GRAPHIA 2506.18191: top-5 recall 72%).
8. Data-flow last (PyFlow 2608.07026; CPyGraph 2609.25083: 91.4% precision).
   **Not recommended:** learned node embeddings for retrieval — no positive published evidence exists.

### 3.3 Retrieval: lexical seeds, structural expansion, no paraphrasing

- **Lexical is the anchor, not the fallback.** All best-2026 systems (LARGER, SemNav, 2512.12117) are "lexical seed → structural expansion".
- **Graph expansion is worth double digits, nearly free, no tuning:** LARGER **+13.9 pp** file Acc@5 tuned, **+11.8 pp with fixed hyperparameters** (2605.16352). Citation-grounded hybrid finds cross-file evidence text similarity misses in **62%** of queries (2512.12117).
- **Expansion ≠ rewriting.** Query *expansion* (hypothesised symbol names) helped (0.734 → 0.751 on feature-location-benchmark), but query **rewriting** *hurts* on CORE-Bench for **every** model (20.3 → 17.2). Never paraphrase.
- **Marginal values, stacked:** sparse → dense **+10.95**; dense → LLM-in-loop **+14.60**; + graph **+5 to +14**; code-vs-general embedding **+2.91 at file level but +12.40 at function level**.
- **Context saturation:** top-20 → top-50 buys ~1–1.5%; **cap context, sandwich the issue statement at top and bottom, target ≤50% window occupancy.**

### 3.4 The shipped 256-d embeddings: do not build on them

Near-collapsed (mean random-pair cosine 0.78–0.90) means the dynamic range is too small for cosine ranking — a vector at 0.85 random-pair cosine is closer to a **constant** than a feature. Plus **no 2024–2026 paper shows learned graph node embeddings beating lexical baselines for localisation**.

**Day-1 action:** measure `search_similar_code` recall@10/@50 against the gold patch on the 129 public tasks, and **publish the negative result** — nobody in the competition has answered this publicly.

---

## 4. Repair and agent architecture

The chassis is settled by the preceding sections:

- **Agentless (2407.01489)**: 32.00% on SWE-bench Lite at **$0.70**, beating every open agent then published, with no agent loop. Fixed pipelines are cacheable and time-budgetable.
- **SWE-agent (2405.15793)**: the ACI is worth **+10.7 pp** over shell-only. "Agents succeed fast and fail slowly" → hard step caps are score-positive. ACI lesson that transfers: **bounded viewer, lint/guardrail on edits, terse errors, auto-submit on budget overrun**.
- **AutoCodeRover (2404.05427)**: work on the program representation, not the file collection — but SBFL needs a *failing* test, which we never have.
- **CodeR (2406.01304)**: explicit task graphs with typed hand-offs (28.33% single submission) — the transferable idea is decomposition, not multi-agent theatre.
- **CodeScout (2603.17829)** — the counter-example: a plain UNIX terminal after RL matches systems 2–18× larger. **The graph is worth most when the model is frozen; less when the search policy is RL-trained.** We are in the frozen regime, so this favours us.

---

## 5. Test-time compute, verification, and allocation

### 5.1 The literature's budget model does not transfer

| Axis | Canonical SWE-TTS literature | This competition |
|---|---|---|
| Budget unit | USD (CodeMonkeys ~\$2,300), samples (Monkeys 250), tokens | **wall clock: 43,200 s hard, all tasks** |
| Concurrency | embarrassingly parallel over 500 instances | **strictly sequential**; no parallel tool calls |
| Per-task flexibility | unbounded best-of-N | **~360 s average, including sandbox setup** |
| Overspend consequence | a bigger bill | **later tasks never run = guaranteed 0s** |
| Selector | often oracle / gold tests | **gold tests invisible** |

**The conversion that governs everything:** 10× the mean per-task cost = **10 displaced tasks**. At ~360 s/task, spending 3,600 s on one task costs 10 other tasks' entire budget.

| Imported recipe | Samples | Wall clock/task | Over budget by |
|---|---|---|---|
| Large Language Monkeys (2407.21787) coverage point | 250 | 7,500 s | **20.8×** |
| CodeMonkeys (2501.14723) edit state machines | 10–40 | 600–2,400 s | 1.7–6.7× |
| SWE-Replay (2601.22129) / LatentSift (2609.36371) Best@16 | 16 | 960 s | **2.7×** |
| 4 replicas fully busy (upper bound) | k | 360 s buys ≤1,440 GPU-s | — |

> **k ≈ 4–8 candidates is our entire per-task sampling allowance.** Published "sample N" advice is scaled to a budget regime we do not have.

### 5.2 Selection is real but discounted ~50%

- CodeMonkeys: **69.8% coverage**, **57.4% resolved** — its own analysis says the best selector recovers *"approximately half of the difference between the random-selection floor and the oracle ceiling."*
- R2E-Gym: test-based and execution-free verifiers **each plateau at 42–43%**; only the combination reaches **51%**.
- Large Language Monkeys: coverage 15.9% → 56% from 1 → 250 samples, but **majority voting and reward models plateau and fail to scale** with the sample budget.
- **Pick verifiers on calibration, not best-of-N accuracy**: two verifiers with identical top-N accuracy can produce very different RL/selection results (2512.21919).
- Practical compression so selection fits our budget: **LatentSift (2609.36371)** cuts verifier tokens **49–81%**; **SWE-Replay (2601.22129)** cuts TTS cost **17.4%** for **+3.8%** performance; **PDR (2604.16529)** does tournament selection **with no ground truth**.

### 5.3 Generated tests as a substitute oracle

With the gold `test_patch` invisible, generated tests are the only execution-grounded signal. The honest reading: they discriminate better than nothing, worse than gold, and they cost wall clock. The Konwinski Prize is the decisive field evidence — see §7.

### 5.4 Agent control, and a genuine research gap

Stuck-detection, early stopping, and confidence-based allocation are studied in general agent settings, but **there is no published work on budget-aware sequencing/allocation for coding agents under a hard wall-clock budget over a fixed task list.** After targeted search this is the closest prior art, and it does not solve our problem.

> **This is a first-class paper opportunity**: an anytime policy for "what to compute, when to stop, when to resample vs move on" under a global deadline with sequential tasks. Nothing in the literature computes in units of *displaced tasks*.

### 5.5 Compaction as a learned policy

- **AutoCompact (2610.02163)**: +**9.2** absolute Verified while holding a **16K** window.
- **LOHA + ACD (2609.31430)**: **21.1%** vs **11.1%** for full-text prompting at **1.9× throughput**.
- Long context is *anti*-correlated with success: successful trajectories are almost always **<20–30k tokens** (2602.16069).

For a fixed 32,768-token window, compaction is not an optimisation — it is the operating regime.

---

## 6. Post-training: what is actually worth doing

### 6.1 The SFT ceiling is much higher than assumed

[priorart.md](priorart.md) implied ~47% was the open ceiling without test-time compute. That is out of date:

| Model | Result | Notes |
|---|---|---|
| **SWE-HERO-32B** (2604.01496) | **62.2%** Verified | 300k execution-free + 13.2k execution-based teacher trajectories |
| **SERA-32B** (2601.20789) | **49.5% ± 1.9** | **SFT-only**, 200k synthetic trajectories, 3 epochs, LR 1e-5, **seq 32768**, 40 GPU-days, ~\$2,000 |
| **Orchard** (2605.15040) | **69.7%** | rubric process-reward RL; 73.0% with value-model reranking |
| **SWE-World** (2602.03419) | 6.2 → **52.0** (SFT) → 55.0 (RL) → **68.2** (TTS) | |
| DAgger-style at 4B (2605.12913) | 27.3% Verified | |

SERA is the closest analogue to our situation: **SFT-only, 32K context, 32B class**.

### 6.2 The priority order (evidence-based)

> **tool-protocol hardening (+3–10) ≥ context bounding/compaction (+5–15) > two-stage trajectory SFT (+2–8 with LoRA) > test-time selection (+5–15, budget-bound) > RL (+3–5)**

The cheapest interventions are the biggest, and they are all *before* any training run. This is the same conclusion the competition's own forum reached empirically (agents repeat commands 69×, prompt rules stop binding, capping calls beat wording).

### 6.3 Distillation: protocol transfer, not knowledge

- A **3.2× bigger teacher buys only +2.9 points** (357B GLM-4.6 vs 110B GLM-4.5-Air, on SERA-32B).
- **"Pedagogical paradox" (2606.03461)**: Claude Opus 4.6 scores higher *standalone* but DeepSeek-V3.2 is the **better teacher**; 15.3k environment-grounded trajectories matched prior SOTA built with **30×** the data.
- **Access beats cloning (2602.22124)**: a 7B taught to *selectively call* an expert (4 calls/task, 11% of tokens) reaches **42.4% Pass@1**.
- SERA's +25.1-point gain is measured from a **non-agentic** base (Qwen3-32B at 24.4%). **Gemma 4 31B-IT is already agentic** (Tau2 76.9%), so its marginal distillation gain should be much smaller [inference].

> Prefer **more environment-grounded trajectories from a mid-tier teacher** over a stronger teacher.

### 6.4 LoRA: the honest, and uncomfortable, answer

Two 2026 papers contradict each other — and both are probably right:

- **[2609.17848](https://arxiv.org/abs/2609.17848)** (0.6B–32B, six Qwen3 models): SFT+LoRA is strongest in-distribution in **15/18** settings, and *"LoRA outperforms full-parameter fine-tuning… better preserves pretrained agentic behavior"* — for **tool calling**.
- **[2607.21612](https://arxiv.org/abs/2607.21612)** *Procedural Knowledge Is Not Low-Rank*: for **multi-step procedures**, LoRA fails uniformly across **r = 16–128** (task success ≤2.54 vs 4.11 full FT, *worse at higher rank*); SVD of full-FT updates shows **mean effective rank 761–1026**, and rank 128 captures only **43–51%** of the Frobenius norm.

Combined with **vLLM #50059** (rank-8 last-8-layer deterministic; rank-32 all-layer non-reproducible on this int4 compressed-tensors family):

> **The shippable adapter lives inside the LoRA-failure regime for SWE resolution.** Ship it as a **protocol/format conditioner** — expect **tool-call validity** to move and **resolve rate** to move only slightly. Measure both axes separately and report both.

Direct support for the format thesis: [CoSIL](https://arxiv.org/abs/2503.22424) empty-rate (21% → 0.33%), [FunctionGemma](https://arxiv.org/abs/2609.25373) tool calling **29.3% → 76.5%** with ~9.5k schema-validated examples (a *format* problem, not a scale problem), and the τ²-bench quantisation result (§0.4).

### 6.5 RL: viable, but not first

- **[2610.00890](https://arxiv.org/abs/2610.00890)** (Surge AI, Sep 2026): **RL-only, one epoch of GSPO, rank-32 LoRA** on attention+MLP, on a 1T-MoE / 32B-active model over **1,700 expert tasks** → **+4.7 to +20.0 pp** on six external benchmarks, three released *after* the training data, with **24–35% shorter trajectories**. Reward = fraction of checks passed, **hard zero if any PASS_TO_PASS fails**.
- **Reward hacking is measured and severe**: pure test reward reached a **28.57% "hacked resolved rate"**, cut to **0.56%** only after adding a quality judge + trajectory behaviour monitor (during which *clean* resolve rose 40.22 → 60.53) (2606.26300). Add an AST-based "git-hacking" audit (a countermeasure reported in the reward-hacking literature; the identifier originally attached to it could not be verified — see §12.6).
- **Data efficiency**: [SWE-Play](https://arxiv.org/abs/2512.12216) synthetically generates whole projects, **hides the unit tests**, and forces the agent to write its own verification — **704 trajectories beat R2E-Gym's 3.3k and SWE-smith's 5.0k** on SWT-Bench and Commit-0. Directly attacks our data bottleneck (4 public repos, offline).
- **Loss masking**: **SRFT** (2605.10674) masks loss on erroneous steps while **keeping them in context** (RFT +2.4% vs SRFT +3.7%). **PAFT** (2604.03113) adds a token-level *preservation* signal → **smaller, more targeted diffs**, which is exactly what protecting PASS_TO_PASS wants. **ActObs** (2609.20715): supervising observation tokens only pays off *after* GRPO.
- **Diversity warning**: standard DPO/KTO **reduce diversity**, which breaks test-time scaling; entropy-preserving preference optimisation (**EntroPO**, 2509.12434) ranks first on SWE-bench Lite among open-weight models. If we do preference optimisation, it must be entropy-preserving and paired with selection.
- **A negative result to respect**: naive full-token GRPO under LoRA produced **zero improvement** (2504.20834). Budget a reward-variance pilot.

### 6.6 Two engineering traps specific to *this* checkpoint

1. **Chunked cross-entropy is mandatory.** The vocabulary is **262,144**, so full-sequence logits at 8k tokens ≈ **4.3 GB** — this will OOM before the model does.
2. **Rollout decode, not LoRA training, is the budget.** [ESTIMATE] SFT on rank-32 all-linear LoRA over a 31B int4 base ≈ **14 GPU-h** for 2k × 8k tokens, ≈**36 GPU-h** for 5k × 8k. GSPO group-size 8 over 1.7k tasks × 12k tokens ≈ **40–60 GPU-h**; group size 64 ≈ **300–450 GPU-h**. Design for **small group size + replay/branching**.
3. **Scaffold-transfer risk (DCAS, 2608.06113)**: trajectories collected under OpenHands produce adapters that **degrade under non-training scaffolds**, while base models do not. → **Collect RFT trajectories through our own ADK harness and prompt format**, never from public OpenHands/SWE-agent data.

---

## 7. Competition priors

### 7.1 Konwinski Prize (Kaggle 2025) — the closest true prior

\$1M, open-weight models only, **no external APIs**, contamination-free SWE-bench. 616 teams; **the winner scored only 7.5%**.

- **Every top-5 solution generated objective FAIL_TO_PASS tests.** The 6th-place team, relying on LLM self-verification, **collapsed to 0.8%**.
- Konwinski **penalised wrong patches**, so top teams **skipped when unsure**.

> **Critical inversion:** our score is resolved/total with **no penalty for wrong patches**. That half of the Konwinski lesson **inverts** — **always submit a patch, never leave `NO_PATCH`.** What transfers: objective test generation, multi-sample consensus verification, minimal targeted patches (to protect PASS_TO_PASS), and traceback/regex focusing.

### 7.2 AIMO Progress Prize 1 — the best format analogue

50 hidden problems, one P100 or 2×T4, up to 9 h, offline. Winner: **NuminaMath 7B TIR, 29/50**, via self-consistency + tool-integrated reasoning. A **7B + tools + voting beat bigger models** — encouraging for a 31B.

### 7.3 No Gemma 3 Developer Agent Competition exists

The Gemma priors are the **judged** "Build with Gemma" hackathons (JustBuild, Triage In Light Speed, regional editions) plus the Google Tunix Hack. The **\$35k paper lane descends from that judged culture**: reproducible, offline, ablation-driven, and **honest negative results are rewarded**.

---

## 8. Contradictions and unresolved questions

| # | Conflict | Resolution |
|---|---|---|
| 1 | priorart.md: "LLM query expansion is the biggest lever" vs CORE-Bench: query rewriting **hurts** (20.3 → 17.2) | **Expansion ≠ rewriting.** Adding hypothesised symbol names helps; paraphrasing hurts. Do expansion only. |
| 2 | "Repository Memory" (2510.01003) improves localisation vs IEEE 11700062: historical artifacts do **not** measurably help | Unresolved — **resolve with an experiment, not more reading** |
| 3 | LoRA beats full FT (2609.17848) vs LoRA fails on procedures (2607.21612) | Both right: tool calling is low-rank, SWE resolution is not. Adapter = format conditioner. |
| 4 | 4-bit looks lossless (2607.27275 aggregate) vs process damage ×2.5 tool hallucination | Aggregate metrics mask process damage. Instrument **both**. |
| 5 | LocAgent "92.7%" (priorart) vs honest 75.91 Acc@1 | priorart quoted Acc@5 w/ Claude-3.5. Use 75.91/70.80. |
| 6 | RepoGraph framing: "port it" | RepoGraph nodes are **lines** (def/ref graph), not symbols — re-derive def/ref **inside** each shipped node. |
| 7 | SWE-bench Verified as the reference benchmark | **Retired 2026-02-23**; use it only as historical context. |
| 8 | Whether submit_patch scores the latest or first captured patch | Unverified — call it again at the very end. |

---

## 9. The revised computational goal and paper thesis

### 9.1 Goal, version 2

The literature pass relocated the objective. Version 1 (in [Computational-Goal-and-Plan.md](../plan/Computational-Goal-and-Plan.md)) over-weighted localisation. The corrected goal:

> **Maximise hidden tasks resolved by a frozen, quantised 31B Gemma 4 agent inside a hard 12-hour sequential budget, by (a) packaging retrieved evidence optimally into a 32K window, (b) enforcing tool-call and edit format discipline against a documented quantisation-induced failure mode, and (c) allocating compute across tasks with an anytime policy — with localisation treated as a satisfied gate rather than the objective.**

| Sub-problem | v1 target | **v2 target** |
|---|---|---|
| **L** Localisation | recall@10 ≥ 78% *(demoted)* | **Gate check**: gold-touched file present in the evidence set ≥85% of tasks (baseline is already 65–85%) |
| **E** Evidence packaging | *(not identified)* | **Primary**: +N tasks from ordering/compression alone, at fixed localisation output |
| **F** Format discipline | *(not identified)* | **Primary**: tool-call validity rate ↑, empty-patch rate ↓, out-of-list tool names → ~0 |
| **P** Repair quality | resolve rate | resolve rate **conditional on the correct function being reached** (the Coherence-Collapse residual) |
| **A** Allocation | attempt all tasks | attempt all tasks **and** ≥2 samples on high-promise tasks, within budget |

### 9.2 Paper thesis (the defensible one)

**"Evidence packaging and compute allocation for a quantised 31B software agent under a 32K window and a hard wall-clock budget."**

Three contributions, each with a measurable ablation and none requiring a frontier model:

1. **The packaging/wrapper effect on a 4-bit model.** The literature shows wrapper choice is worth +14–15 pp on *full-precision* models and that retrieval saturates early; nobody has swept ordering, compaction and budget split for a **quantised** model in a **32K** window. This is a clean, cheap, high-effect study.
2. **An anytime allocation policy.** Budget-aware sequencing across a fixed sequential task list, measured in **displaced tasks**. Explicitly absent from the literature (§5.4).
3. **Repairing a lossy symbol-level call graph** — containment + import/inherit + **`async` as edge types** (not in the literature) — plus the **negative result** on the shipped near-collapsed 256-d embeddings.

A fourth, optional contribution: **quantisation-induced tool-format damage** measured directly on the competition's checkpoint (extending 2607.27275 from τ²-bench to a SWE harness).

---

## 10. Corrections to earlier documents

Errors found in [priorart.md](priorart.md) during this pass — **use these, not the original text**:

| # | priorart.md says | Correct |
|---|---|---|
| 1 | "SWE-Dev (2507.23361)" | **2507.23361 = SWE-Exp.** SWE-Dev = **2506.07636** (7B 23.4% / 32B 36.6% Verified) |
| 2 | Contamination paper "2510.08996" | 2510.08996 = **"Saving SWE-Bench"** (query-realism mutation, >50% overestimation). Contamination canon: **2505.23419, 2505.20411, 2506.12286, 2512.10218, 2603.21454** |
| 3 | CodePlan "2403.18624" | **2309.12499**. 2403.18624 = PrimeVul (vulnerability detection) |
| 4 | "No controlled public study of LoRA parity at 30B" | **Superseded**: 2610.00890 (GSPO, rank-32 LoRA, +4.7–20.0 pp) and 2609.17848. But see §6.4 — LoRA still fails on *procedural* tasks |
| 5 | SWE-bench Verified as current reference | **Retired 2026-02-23** by OpenAI as "increasingly contaminated" |
| 6 | LocAgent "92.7%" | 92.7 is **Acc@5 with Claude-3.5**; open numbers are **75.91 Acc@1 (32B)**, 70.80 (7B) |
| 7 | "SWE-Play" as unconfirmed | Exists: **2512.12216**, and it is our best data-efficiency lever (704 trajectories) |
| 8 | Open ceiling "~47% without TTS" | **Out of date**: 62.2% (SWE-HERO-32B), 49.5% (SERA-32B SFT-only), 69.7% (Orchard) |
| 9 | Public LB denominator inferred | **Measured**: exactly 58 tasks; display truncates `floor(k/58·100)/100` |
| 10 | "Graph-native Agentless" as the paper | **Falsifiable before running** (localisation is a gate — §0.1). Pivoted in §9.2 |

Also corrected in my own earlier report: the localisation-metric framing in [Gemma4-Developer-Agent-Deep-Research.md](../competition/Gemma4-Developer-Agent-Deep-Research.md) §11.1/§13 overstates the marginal value of further localisation accuracy; and the "~47% ceiling" reference there is superseded.

---

## 11. Reference index (primary sources)

**Benchmarks and validity** — SWE-bench [2310.06770](https://arxiv.org/abs/2310.06770) · SWE-bench Verified retirement (OpenAI, 2026-02-23) · SWE-Bench+ [2410.06992](https://arxiv.org/abs/2410.06992) · Are-Solved [2503.15223](https://arxiv.org/abs/2503.15223) · ABA [2605.26079](https://arxiv.org/abs/2605.26079) · SWE-bench-Live [2505.23419](https://arxiv.org/abs/2505.23419) · SWE-rebench [2505.20411](https://arxiv.org/abs/2505.20411) · SWE-Bench Illusion [2506.12286](https://arxiv.org/abs/2506.12286) · Saving SWE-Bench [2510.08996](https://arxiv.org/abs/2510.08996)

**Scaffolds** — SWE-agent [2405.15793](https://arxiv.org/abs/2405.15793) · OpenHands [2407.16741](https://arxiv.org/abs/2407.16741) · AutoCodeRover [2404.05427](https://arxiv.org/abs/2404.05427) · Agentless [2407.01489](https://arxiv.org/abs/2407.01489) · CodeR [2406.01304](https://arxiv.org/abs/2406.01304) · SWE-Search [2410.20285](https://arxiv.org/abs/2410.20285) · CodeMonkeys [2501.14723](https://arxiv.org/abs/2501.14723) · CodeScout [2603.17829](https://arxiv.org/abs/2603.17829)

**Localisation and graphs** — RepoGraph [2410.14684](https://arxiv.org/abs/2410.14684) · LocAgent [2503.09089](https://arxiv.org/abs/2503.09089) · KGCompass [2503.21710](https://arxiv.org/abs/2503.21710) · CoSIL [2503.22424](https://arxiv.org/abs/2503.22424) · LARGER [2605.16352](https://arxiv.org/abs/2605.16352) · SemNav [2609.31176](https://arxiv.org/abs/2609.31176) · Beyond Localization [2603.29067](https://arxiv.org/abs/2603.29067) · CORE-Bench [2606.11864](https://arxiv.org/abs/2606.11864) · Lost in the Middle [2307.03172](https://arxiv.org/abs/2307.03172) · CodePlan [2309.12499](https://arxiv.org/abs/2309.12499) · CodexGraph [2408.03910](https://arxiv.org/abs/2408.03910) · GraphCoder [2406.07003](https://arxiv.org/abs/2406.07003) · GRAPHIA [2506.18191](https://arxiv.org/abs/2506.18191) · PyFlow [2608.07026](https://arxiv.org/abs/2608.07026) · CPyGraph [2609.25083](https://arxiv.org/abs/2609.25083)

**Test-time compute and control** — Large Language Monkeys [2407.21787](https://arxiv.org/abs/2407.21787) · R2E-Gym [2504.07164](https://arxiv.org/abs/2504.07164) · SWE-Replay [2601.22129](https://arxiv.org/abs/2601.22129) · LatentSift [2609.36371](https://arxiv.org/abs/2609.36371) · PDR [2604.16529](https://arxiv.org/abs/2604.16529) · AutoCompact [2610.02163](https://arxiv.org/abs/2610.02163) · LOHA+ACD [2609.31430](https://arxiv.org/abs/2609.31430) · verifier calibration [2512.21919](https://arxiv.org/abs/2512.21919)

**Post-training** — SWE-RL [2502.18449](https://arxiv.org/abs/2502.18449) · SWE-Gym [2412.21139](https://arxiv.org/abs/2412.21139) · SWE-smith [2504.21798](https://arxiv.org/abs/2504.21798) · Skywork-SWE [2506.19290](https://arxiv.org/abs/2506.19290) · Kimi-Dev [2509.23045](https://arxiv.org/abs/2509.23045) · Nebius DAPO [2508.03501](https://arxiv.org/abs/2508.03501) · SWE-Play [2512.12216](https://arxiv.org/abs/2512.12216) · SWE-HERO [2604.01496](https://arxiv.org/abs/2604.01496) · SERA [2601.20789](https://arxiv.org/abs/2601.20789) · Orchard [2605.15040](https://arxiv.org/abs/2605.15040) · SWE-World [2602.03419](https://arxiv.org/abs/2602.03419) · SRFT [2605.10674](https://arxiv.org/abs/2605.10674) · PAFT [2604.03113](https://arxiv.org/abs/2604.03113) · ActObs [2609.20715](https://arxiv.org/abs/2609.20715) · EntroPO [2509.12434](https://arxiv.org/abs/2509.12434) · GSPO+LoRA [2610.00890](https://arxiv.org/abs/2610.00890) · reward hacking [2606.26300](https://arxiv.org/abs/2606.26300) · Open-SWE-Traces [2606.16038](https://arxiv.org/abs/2606.16038) · LoRA tool-calling [2609.17848](https://arxiv.org/abs/2609.17848) · Procedural-not-low-rank [2607.21612](https://arxiv.org/abs/2607.21612) · DCAS [2608.06113](https://arxiv.org/abs/2608.06113) · pedagogical paradox [2606.03461](https://arxiv.org/abs/2606.03461) · SWE-Protege [2602.22124](https://arxiv.org/abs/2602.22124) · quantization+tools [2607.27275](https://arxiv.org/abs/2607.27275) · Asking Earns Nothing [2610.04429](https://arxiv.org/abs/2610.04429) · FunctionGemma [2609.25373](https://arxiv.org/abs/2609.25373)

**Failure taxonomies** — MAST [2503.13657](https://arxiv.org/abs/2503.13657) · Who&When [2505.00212](https://arxiv.org/abs/2505.00212) · Coherence Collapse [2603.24631](https://arxiv.org/abs/2603.24631) · SWE-Bench Pro [2509.16941](https://arxiv.org/abs/2509.16941)


---

## 12. Addendum — allocation, masking, and three more ID corrections

Added after the test-time deep-dive landed. These are the newest decision-relevant results.

### 12.1 Allocation: the mechanism is known, the application is not

The *principle* is settled economics — spend until the marginal success probability per unit of time equalises across tasks (shadow-price / Lagrange condition). The *measured value of adaptivity over uniform allocation at equal budget* is large:

| Method | Result |
|---|---|
| Snell et al. [2408.03314](https://arxiv.org/abs/2408.03314) | **>4× more compute-efficient** than best-of-N |
| Bandit TTS [2506.12721](https://arxiv.org/abs/2506.12721) | **+11.10 pp** (MATH-500), **+7.41 pp** (LiveCodeBench) vs uniform |
| UAB [2605.26849](https://arxiv.org/abs/2605.26849) | **+3 pp** average from a **free** signal (ANLL from logprobs) |
| Coda [2603.08659](https://arxiv.org/abs/2603.08659) | **>60%** token reduction on easy tasks |

**And models cannot self-budget.** [Thinking Hard Not Smart, 2608.07968](https://arxiv.org/abs/2608.07968) shows models follow presentation order and neglect later items, adjusting effort *reactively* rather than prospectively; [TRIAGE, 2605.13414](https://arxiv.org/abs/2605.13414) documents "substantial gaps in prospective metacognitive control".

> **Design consequence: hard-code the allocator. Never let Gemma-4 choose its own budget.** In our setting selection is forced (every task must be attempted) and order is fixed, so **per-task time is the only free variable** — which is exactly the open problem (§5.4).

### 12.2 Compaction: mask, do not summarise

[The Complexity Trap, 2508.21433](https://arxiv.org/abs/2508.21433) is the clean SWE-bench ablation: **observation masking halves cost while matching or slightly exceeding LLM summarisation** solve rate (Qwen3-Coder 480B: 53.8% raw → 54.8%). Summarisation adds a blocking LLM call on the critical path and risks compressing the patch itself.

> **Rule: mask observations; keep localisation, patch and test state OUTSIDE the compactable region.** This replaces the vaguer "deliberate compaction" guidance in the main plan.

### 12.3 The decisive fact for our validation design

[SWT-Bench](https://arxiv.org/abs/2406.12952) — the standard study of generating tests that validate real bug fixes — reports that the repositories' **pre-existing suites contain on average 0.0 fail-to-pass tests** for the target issue (~117 pass-to-pass, ~70% line coverage) [REPORTED: figure carried from the theme deep-dive, not independently re-derived]. **Correction:** an earlier draft attached this to 2404.04966, which is a *code-coverage* paper, and to a non-existent patch-validation method called "TELPA" — see §12.6.

> **"Run the tests until green" is dead on arrival.** The existing suite is a **regression oracle only** — which is precisely the PASS_TO_PASS half of the scoring rule. Generated reproduction tests are the only route to a fail-to-pass signal, and the cost-benefit of generating them (60 s vs 300 s per task) is an **unreported measurement** (§12.5).

### 12.4 Verifiers, and depth over breadth

- Best published execution-free verifier: **Dockerless** [2606.28436](https://arxiv.org/abs/2606.28436), **+14.3 AUC** over the strongest open-source verifier — **but check its signature first**: its inputs appear to include a reference patch, which would make it unusable for scoring a lone candidate.
- **SWE-RM** [2512.21919](https://arxiv.org/abs/2512.21919): execution-free reward model, **+7.6 to +10.4 pp** resolve via test-time scaling.
- Free selector that works: **overthinking-score selection** [2502.08235](https://arxiv.org/abs/2502.08235) — **+30% performance at −43% cost**.
- A zero-shot 31B-int4 judge should be assumed **~65–75%**, recovering only ~half the oracle gap. Build a **cheap→expensive cascade**, and ask the judge to **choose, not fix** ([2402.13764](https://arxiv.org/abs/2402.13764): comparison 34.83% vs correction 48.37%).
- **Prefer depth over breadth.** CodeMonkeys is explicit that equal cost buys equal *coverage* serial or parallel, but "scaling up parallel compute can make selection more difficult, while a single deep trajectory eliminates the selection problem." Combined with the k ≈ 4–8 ceiling, **breadth is nearly unaffordable anyway**.

### 12.5 Three measured gaps this project can close cheaply

1. **P(candidate correct | passes k generated tests) as a function of k**, against gold fail-to-pass — **not reported anywhere**. Determines whether reproduction-test generation deserves 60 s or 300 s per task.
2. **Anytime early-abort on SWE agents** — the closest work ([Doomed from the Start, 2607.06503](https://arxiv.org/abs/2607.06503)) reports 37.2–47.1% compute savings at a 90% recall target, but **only on TextCraft**. No SWE number exists.
3. **Deadline-aware per-task allocation for a sequential coding-agent fleet** — open problem (§5.4).

### 12.6 Corrections to my own brief

| Brief said | Correct |
|---|---|
| Large Language Monkeys = 2501.12948 | **2407.21787**. 2501.12948 is DeepSeek-R1 |
| CodeJudge = 2405.00253 | **2410.02184** |
| "TELPA" as a patch-validation method | **No patch-validation "TELPA" exists in the record.** [2404.04966](https://arxiv.org/abs/2404.04966) is *Advancing Code Coverage* (program analysis + LLMs), not a patch validator |
| Bad Genius harness shortcuts | 2609.18369 is an unrelated **graph-theory** paper; the claim rests on **2609.18366** alone |
| SWT-Bench | **2406.12952** (Niels Muendler et al.), not 2404.04966 |
| Git-hacking audit attribution | **2606.16038 is Open-SWE-Traces** (dual-mode multilingual distillation), not a git-hacking audit. One ID had been used for two different works |
| "Small-model failures" | **2509.16941 is SWE-Bench Pro**; the small-vs-large failure split is a finding *inside* it, not the paper's title |
| CodeJudge | **2410.02184**, not 2405.00253 (= CodeHalu) |

### 12.7 Prerequisite measurement that gates the whole policy

Every timing figure in the plan — the anytime policy, the k sweep, the displaced-task arithmetic — is parameterised on an **unmeasured `c_gen`**: seconds per candidate trajectory for this checkpoint on an L4. **Measure it first.** It is the first cell of Phase 0/1 and it converts all of the above from estimates into numbers.

### 12.8 Identifier verification

All **176 arXiv identifiers** cited across the seven project documents were extracted and fetched against the live abstract page. **174 resolve to a real record**; the remaining two are ACM DOI fragments mistakenly parsed as arXiv IDs (Cormack et al. RRF, SIGIR 2009; Arcuri & Briand, ICSE 2011). Of the 174, **eleven were mis-cited** in our own documents and have been corrected: 2507.23361, 2403.18624, 2510.08996, 2609.18369, 2404.04966, 2606.16038 (dual use), 2509.16941 (label), 2405.00253, 2501.12948, 1941.15721, 5793.19857. Full audit table: [paper/REFERENCES.md](../paper/REFERENCES.md).

> **Lesson worth carrying into the paper:** four of these errors propagated *between* our own documents, and two were introduced by me paraphrasing a subagent's summary. Citation verification must be mechanical, not editorial — and the same discipline applies to any number we quote from a secondary summary.

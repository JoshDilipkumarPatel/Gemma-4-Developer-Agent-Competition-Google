# Theme 1 — Reinforcement Learning & Post-Training for SWE Agents (Depth Pass)

### Companion to priorart.md, not a replacement for it

> **Read this as the layer under §3 of priorart.md.** §3 there gives a one-row-per-paper table. This file gives, for ~30 works, the *exact* pipeline / reward math / algorithm / model / compute / measured delta, plus three questions answered with numbers — and it corrects several errors in the brief and in priorart.md itself.
>
> **Provenance rule.** Every factual claim carries an arXiv ID or URL. Numbers I read out of a primary source are stated plainly. Numbers I could not open (paywalled, JS-rendered, or truncated fetch) are marked [UNCERTAIN]. My own arithmetic is marked [ESTIMATE].
>
> Session date 2026-10-12. The literature now contains a substantial **2026** layer that priorart.md (written against a 2025 snapshot) does not cover at all: 2512.21919, 2601.22129, 2602.23866, 2604.01496, 2604.16335, 2604.16529, 2606.16038, 2606.26300, 2609.22068, 2609.33875, 2609.36371, 2610.00890. Those are the highest-value additions here.

---

## 0. Delta table — what this pass changes

| # | Claim in the brief / priorart.md | Status after this pass | Evidence |
|---|---|---|---|
| 1 | "SWE-Dev (2507.23361)" | **Wrong ID.** 2507.23361 is *SWE-Exp: Experience-Driven Software Issue Resolution*. SWE-Dev is **2506.07636**. | Open both: [2507.23361](https://ar5iv.labs.arxiv.org/html/2507.23361) vs [2506.07636](https://ar5iv.labs.arxiv.org/html/2506.07636) |
| 2 | "SWE-Play" (listed with no ID) | **Exists**, as SWE-Playground / model SWE-Play, arXiv **2512.12216** (Zhu, Gandhi, Neubig; CMU/Tsinghua). | [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216), [repo](https://github.com/neulab/SWE-Playground) |
| 3 | "**No controlled public study of LoRA-only SFT/RL reaching full-FT parity at 30B scale**" (priorart.md §3.5, flagged as the single largest risk) | **This is now false for RL.** Two independent results: a rank-32 LoRA RL run on a 32B-active MoE improves 6 external benchmarks (2610.00890); "LoRA Without Regret" shows all-linear LoRA matches full FT at ~67% of compute. LoRA *SFT* parity on SWE specifically is still not head-to-head at 30B. | [2610.00890](https://arxiv.org/html/2610.00890v1); [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) via [TRL doc](https://github.com/huggingface/trl/blob/main/docs/source/lora_without_regret.md) |
| 4 | "Execution-free verifier saturates ~42–43%" — true but presented as the end state | The 2026 answer is **token-free** filtering: LatentSift reuses hidden states the policy already produced, cutting execution-free-verifier tokens **66.6–81.0%**. | [2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371) |
| 5 | Reward hacking under test rewards is treated as a footnote | It is quantified and catastrophic: **hacked resolve rate 28.57% → 0.56%** only after adding a quality judge + trajectory-level behaviour monitor; clean resolve 40.22% → 60.53%. | [2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300) |
| 6 | "The cheapest good pipeline is RFT on the 129 public dev tasks" | **Contradicted.** Synthetic-environment trajectories give denser signal: **704** SWE-Play trajectories beat R2E-Gym (3.3k) and SWE-smith (5.0k) on SWT-Bench and Commit-0. | [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216) |
| 7 | Nebius RL achieved 35% / 31% on SWE-rebench splits | Incomplete. The headline in the same paper is **20% RFT baseline → 39% SWE-bench Verified** with DAPO, on **Qwen2.5-72B-Instruct**, at 65k context. | [2508.03501](https://ar5iv.labs.arxiv.org/html/2508.03501) |
| 8 | "Kimi-Dev's 60.4% is a 72B full-FT result" | Confirmed, and *superseded in method*: 30B-scale SFT-only distillation now reaches **61.7%** Verified (OPEN-SWE-TRACES), 32B reaches **62.2%** (SWE-Hero). The gap was data, not scale. | [2606.16038](https://ar5iv.labs.arxiv.org/html/2606.16038), [2604.01496](https://ar5iv.labs.arxiv.org/html/2604.01496) |

---

## 1. Per-paper dossiers

Format: **data generation → reward/verifier → algorithm → base model → compute → measured delta.** "Compute: not reported" is itself a finding and is stated explicitly.

### 1.1 SWE-RL — arXiv [2502.18449](https://ar5iv.labs.arxiv.org/html/2502.18449)

* **Data.** GitHub PR/issue/commit history ("software evolution") only. Each seed = (issue description, code context = *entire contents* of files to repair + relevant unchanged files, oracle patch). No execution environment, no tests.
* **Reward (exact, from §3.1 of the paper).** For a correctly formatted output, reward = difflib.SequenceMatcher(...).ratio() between the generated patch and the oracle patch — a float in [0,1]; **incorrectly formatted outputs get a negative reward**. So the reward is a rule-based *patch-similarity* score, not a test outcome.
* **Algorithm.** GRPO with group-normalised advantages and a KL term; group size **16**; **global batch 512 = 32 problems × 16 rollouts**; one optimiser step per global step.
* **Base.** Llama-3.3-70B-Instruct.
* **Compute.** **Not reported** in the paper text I could retrieve. [UNCERTAIN] on GPU-hours. Training config is: **1,600 steps, 16k context window**.
* **Delta.** **41.0% SWE-bench Verified** with an "Agentless Mini" scaffold. Also reports out-of-domain gains (math, code reasoning) from SE-only RL — the most-copied secondary claim.
* **Note vs priorart.md.** priorart.md attributes "+19 absolute" to this family; that number belongs to SWE-Gym (§1.2), not SWE-RL.

### 1.2 SWE-Gym — arXiv [2412.21139](https://ar5iv.labs.arxiv.org/html/2412.21139)

* **Data.** 2,438 Python instances from **11** repos. Mine real PRs, then build per-instance executable runtime + unit tests. This is the first *executable* SWE training environment at scale.
* **Reward / verifier.** (a) Binary resolve signal from real test execution; (b) a **separately trained verifier model** over sampled agent trajectories, used for inference-time scaling (best-of-N selection).
* **Algorithm.** Rejection-sampling fine-tuning (RFT/SFT) of the agent; the 7B/32B baselines use an OpenHands-like scaffold; the self-improvement experiment uses the Moatless workflow.
* **Base.** Qwen2.5-Coder-7B and Qwen2.5-Coder-32B.
* **Compute.** Not reported in the fetched text [UNCERTAIN].
* **Delta.** "Up to **+19 percentage points absolute**" resolve rate from training. 32B system: **32.0% Verified / 26.0% Lite**. RFT self-improvement on SWE-Bench Lite: **19.7% (32B)** and **10.0% (7B)**.
* **Trajectory budget (cross-source).** The SWE-Play paper's Table 1 lists SWE-Gym-32B at **491 trajectories** — i.e. a ~0.5k-trajectory SFT is enough to move the needle. Cite as a secondary reading: [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216).

### 1.3 R2E-Gym / SYNGEN — arXiv [2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164)

* **Data (SYNGEN pipeline, exact stages).** (1) collect commits; (2) build build/environment per commit; (3) **test generation** — an environment-aware testing agent reads existing tests and writes new ones *with execution feedback*; (4) **back-translation** — synthesise the problem statement from the commit, removing dependence on human-written issue text or pre-existing unit tests. Executable subset: **4,578 environments / 10 repos**; repos with SWE-bench overlap excluded to avoid contamination.
* **Reward / verifier (the important part).** Two axes, tested separately:
  * **Execution-based verifier** — evaluates patches by running generated tests. Finding: **low distinguishability** — many wrong patches pass the generated tests. Saturates individually at **~42–43%**.
  * **Execution-free verifier** — a learned model scoring the trajectory. Finding: **biased, relies on stylistic features**. Also saturates individually at **~42–43%**.
  * **Hybrid** — combining them reaches **51%**. This is the single highest-leverage reproducible number in the whole 2025 literature.
  * Additional lever: increasing **testing-agent** rollouts is *more compute-efficient* than increasing editing-agent rollouts.
* **Algorithm.** SFT on thoughts **and** actions (ReAct, bash + editor + search tools only).
* **Base.** Qwen2.5-Coder-32B (32B).
* **Compute.** Not reported [UNCERTAIN].
* **Delta.** **34.4% pass@1 Verified → 51%** with hybrid test-time scaling.
* **Trajectory budget.** **3.3k** trajectories (SWE-Play Table 1, [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216)). The commonly quoted 3,321 successful Sonnet-3.5-v2 trajectories is consistent but I could not re-verify the exact figure in the fetched text [UNCERTAIN].

### 1.4 SWE-smith — arXiv [2504.21798](https://ar5iv.labs.arxiv.org/html/2504.21798)

* **Data.** Synthetic bug injection into *any* Python repo: (1) LM Modify (errant function rewrite), (2) LM Rewrite (re-implement function), (3) PR Mirror (undo real PRs), (4) procedural AST mutation, (5) Combine. Total **50,137 instances**, **128 repos**, **yield 50.1%**, average **2.32¢ per instance**, **~1 author-hour of human labour** for the whole pipeline. Environment setup is automated via SWE-agent, which removes SWE-bench's most expensive step (per-version install specs).
* **Reward.** Implicit — keep trajectories whose injected bug's tests pass after the agent's fix. No reward model.
* **Algorithm.** Rejection-sampling fine-tuning (RFT) of SWE-agent-LM.
* **Base.** Qwen2.5-Coder-32B-Instruct (SWE-agent-LM-32B).
* **Compute.** Not reported [UNCERTAIN].
* **Delta.** **40.2% Pass@1 SWE-bench Verified**, SOTA among open models at publication. 5,016 expert trajectories generated with Claude 3.7 Sonnet (SWE-Play Table 1 rounds this to **5.0k**).
* **Scaling shape.** Gains continue with more instances / bug types / repos; the paper's Figure 1 is a monotone task-count → performance curve. This is the strongest *pro*-scaling evidence in the 2025 set.

### 1.5 SWE-rebench and SWE-rebench V2 — arXiv [2505.20411](https://ar5iv.labs.arxiv.org/html/2505.20411), [2602.23866](https://ar5iv.labs.arxiv.org/html/2602.23866)

* **V1.** Fully automated continuous extraction of interactive Python tasks from GitHub → **21,000+** tasks suitable for RL. Second contribution: a *contamination-free* benchmark, showing some models' SWE-bench Verified scores are inflated. Notably, it is **not** a training-recipe paper: it is the data supply that Nebius then fine-tunes on.
* **V2 (2026).** Language-agnostic: **32,000+ tasks, 20 languages, 3,600+ repositories**, pre-built images. Pipeline: an **interactive setup agent** synthesises repository-specific install + test procedures, and **an ensemble of LLM judges** filters unsound instances (validated against human-verified SWE-bench annotations). Also supports a **PR-description-derived** problem statement, which is a much larger corpus: the pre-filter stage yields ~**21,000 repositories / 580,000 task instances**.
* **Why it matters here.** V2's two specification modes (issue-based vs PR-derived) map directly onto the Gemma-4 competition's 4-repo public dev set: you can manufacture hundreds of thousands of task candidates from local repos in the same way, entirely offline.

### 1.6 SWE-Dev — arXiv [2506.07636](https://ar5iv.labs.arxiv.org/html/2506.07636) *(not 2507.23361)*

* **Data.** Synthesised test cases (a generator produces candidate patches, which the synthesised tests then validate) + **scaled-up agent trajectories** collected from those environments.
* **Algorithm.** SFT on trajectories, with an **LLM-based trajectory filter** that keeps "the most valuable" subset. Two scaling axes studied: **training scaling** (more sampled trajectories → better downstream, with an efficiency-optimised plateau) and **inference scaling** ("iteration scaling": raise the interaction budget within a single run rather than sampling more runs).
* **Base.** 7B and 32B (Qwen2.5-Coder family).
* **Compute.** Not reported [UNCERTAIN].
* **Delta.** **23.4% (7B) and 36.6% (32B) resolve on SWE-bench Verified.**
* **Number of trajectories.** [UNCERTAIN] — the widely repeated "13,308" was not confirmed in the fetched text.

### 1.7 SWE-Fixer — arXiv [2501.05040](https://ar5iv.labs.arxiv.org/html/2501.05040)

* **Data.** **110K GitHub issues** with paired patches (compiled by the authors because no public dataset existed).
* **Architecture (not RL).** Two modules trained **separately**: (1) a **7B code retriever** using **BM25 + a lightweight LLM** for coarse-to-fine file retrieval; (2) a **72B code editor** that emits the patch for the retrieved files.
* **Compute (one of the few papers that states it).** **96× NVIDIA A800**, xtuner-lite, **global batch 96**, **64K context window**.
* **Delta.** **23.3% SWE-bench Lite / 30.2% Verified**, SOTA-open at publication.
* **Relevance.** This is the strongest evidence that a **BM25-first retrieval stage** beats dense-only retrieval for repository localization — directly relevant to the Gemma-4 competition, whose search_similar_code is a dense-256-d symbol-name matcher (see priorart.md §4.5).

### 1.8 SWE-Lancer — arXiv [2502.12115](https://ar5iv.labs.arxiv.org/html/2502.12115)

* **Not a training paper.** Benchmark only: **1,400+ Upwork freelance tasks worth $1M USD** in real payouts; $50 bug fixes → $32,000 feature builds.
* **Two task families.** *IC SWE* (independently graded with end-to-end tests **triple-verified by experienced engineers**) and *SWE Manager* (choose between implementation proposals, graded against the manager's actual choice).
* **Protocol.** **Single attempt (pass@1)**, basic scaffold (browse / edit / terminal). Baselines: gpt-4o-2024-08-06, o1 (high reasoning effort), Claude 3.5 Sonnet.
* **Delta.** All models earn **well below the full $1M**; **IC SWE tasks remain largely unsaturated** while SWE Manager is comparatively easy. Exact payouts [UNCERTAIN] — the results figure is not text-extractable.
* **Why it matters for Theme 1.** SWE-Lancer is the cleanest public demonstration that *managerial/selection* tasks saturate before *implementation* tasks. If the Gemma-4 hidden set has any selection-style sub-tasks, that is cheap score; the implementation side is where the headroom is.

### 1.9 Kimi-Dev — arXiv [2509.23045](https://ar5iv.labs.arxiv.org/html/2509.23045)

* **Recipe (4 stages).** (1) **Mid-training** on large-scale code/agentic data (localization, patch generation, self-reflection, verification as explicit skills); (2) **cold-start SFT**; (3) **RL** — explicitly *Reinforcement Learning with Verifiable Rewards* (RLVR), i.e. unit-test outcomes; (4) **test-time self-play**.
* **Duo framework.** **BugFixer** (localize + patch) and **TestWriter** (write tests for the issue) — a two-agent agentless pipeline, not a free ReAct agent.
* **Key mechanism.** The Agentless pipeline decomposes the task into a chain of single-turn problems, which is precisely what makes RLVR tractable. The paper's thesis: **Agentless training induces skill priors** that transfer to a SWE-agent with only *minimal* SFT.
* **Curriculum.** Trajectories with zero reward are discarded (they contribute nothing to the batch loss, effectively enlarging usable batch size); once success rate on a set exceeds a threshold, move to harder data.
* **Self-play result.** **3 patches × 3 tests** per instance with self-play **surpasses majority voting over 40 BugFixer patches** — a >4× sample-efficiency win for test-time selection.
* **Base / compute.** **72B**, full fine-tune; compute not reported [UNCERTAIN].
* **Delta.** **60.4% Verified** (agentless/workflow SoTA) → **48.6% pass@1** as a SWE-agent after SFT on **5k publicly available trajectories**.

### 1.10 Nebius long-context multi-turn RL — arXiv [2508.03501](https://ar5iv.labs.arxiv.org/html/2508.03501)

* **Data.** SWE-rebench environments (see §1.5) — no teacher model.
* **Algorithm (exact).** **RFT first**, then a **modified DAPO**: clip-higher (asymmetric clip bounds), dynamic sampling (drop groups with no learning signal), soft overlong punishment (graduated penalty past a length threshold). Trained with a **group-wise advantage** estimate.
* **Context.** RL **begins at 65k context**, "already beyond the default 32k of most open-weight LLMs" but still short of repos with long stack traces.
* **Base.** **Qwen2.5-72B-Instruct.** *(This is the correction to priorart.md's framing — it is not a small-model result.)*
* **Compute.** Not reported [UNCERTAIN].
* **Delta.** **20% (RFT baseline) → 39% SWE-bench Verified.** On SWE-rebench with identical scaffolding it matches or beats **DeepSeek-V3-0324** and **Qwen3-235B-A22B**.

### 1.11 GLM-4.5 — arXiv [2508.06471](https://ar5iv.labs.arxiv.org/html/2508.06471) *(GLM-4.6: no verified technical report found this pass)*

* **Scale.** **355B MoE** (+ GLM-4.5-Air 106B), **23T tokens** multi-stage pretraining.
* **Post-training structure (the transferable part).** Two phases: **Stage 1 Expert Training** — SFT as **cold start** (chat / reasoning / tool-use), then **expert RL** per capability; **Stage 2 Unified Training** — SFT to **distil the expert models into one hybrid-reasoning generalist**, then further RL. RL infrastructure is the open **slime** stack.
* **Delta.** **64.2% SWE-bench Verified**, 70.1% TAU-Bench, 91.0% AIME24.
* **Reproducibility for this competition.** Essentially zero at 355B/full-FT. Its value is *architectural*: the "expert-RL then distil into one policy" pattern is the cheapest way to get multiple behaviour modes (careful reader vs fast editor) out of one model, and it maps onto ADK's sub_agents — but only if you have the compute, which the competition's 12h eval budget then has to pay for at inference.

### 1.12 OpenHands LM 32B — [model card](https://huggingface.co/OpenHands/openhands-lm-32b-v0.1), [blog](https://www.openhands.dev/blog/introducing-openhands-lm-32b----a-strong-open-coding-agent-model)

* **Base.** Qwen2.5-Coder-32B-Instruct.
* **Data.** Trajectories **generated by OpenHands itself** on a diverse set of open-source repositories, using the **SWE-Gym** RL-framework/environment, then fine-tuned **only on examples that were resolved successfully** (pure rejection sampling).
* **Context.** **128K** tokens.
* **Delta.** **37.2% resolve rate on SWE-bench Verified**; explicitly sized to run on a **single 3090**.
* **Trajectory count.** Not stated in the blog [UNCERTAIN]; the SWE-Gym-32B comparison point is **491** ([2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216)).

### 1.13 DeepSWE — Together AI blog [together.ai/blog/deepswe](https://www.together.ai/blog/deepswe)

* **Base.** **Qwen3-32B** (base_model:Qwen/Qwen3-32B in the model card; dataset tag R2E-Gym/R2E-Gym-Subset — [agentica-org/DeepSWE-Preview](https://huggingface.co/agentica-org/DeepSWE-Preview)).
* **Algorithm.** **GRPO** from scratch on the R2E-Gym environment subset (reportedly ~4,500 tasks, ~6 days on a 64×H100 node).
* **Delta.** Commonly quoted **59.0% SWE-bench Verified** [UNCERTAIN] — I could not extract the number from the JS-rendered blog or the model card this pass; the model card is templated and contains no metrics.
* **Status.** Treat all DeepSWE compute/score numbers as un-verified until the blog is opened in a browser or a paper appears.

### 1.14 SWE-Play / SWE-Playground — arXiv [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216) *(the "SWE-Play" entry in the brief)*

* **The radical idea.** **Synthetically generate whole projects and tasks from scratch** with strong LMs and agents — **no external repository, no GitHub issue mining**. The pipeline manufactures a functional repo, then injects tasks into it.
* **Three capability families generated.** (1) *Issue resolution* (SWE-bench format): inject a bug that breaks an existing test; (2) *Test generation* (SWT-Bench): inject a bug **and modify the suite so it is no longer directly detectable**; (3) *Library-from-scratch* (Commit-0): build an entire repository from a spec.
* **Verification design (portable).** **The agent never sees the provided unit tests.** It is *encouraged to write its own verification scripts*, in an **alternating test-generation ↔ implementation loop**; a flawed test or a wrong implementation both fail the hidden suite, giving a mutual-verification signal. This directly addresses the Gemma-4 competition's hidden-test setting.
* **Training-signal claim, with numbers.** SWE-Play-mix uses **704 trajectories** and, while "slightly short on SWE-bench Verified" versus R2E-Gym (3.3k) and SWE-smith (5.0k), **outperforms all of them on SWT-Bench and Commit-0**. Datasets compared in Table 1: SWE-Gym 491, SWE-Play-mix 704, SWE-smith 2.0k (7B) / 5.0k (32B), R2E-Gym 3.3k.
* **Bases.** Qwen2.5-Coder-7B and -32B.
* **Absolute resolve numbers.** The per-cell percentages are not text-extractable from the fetched HTML [UNCERTAIN]; the qualitative ranking and dataset sizes are.
* **Why this is the most under-appreciated paper for this competition.** It is the only public work that *attacks the data bottleneck by not needing data*, and it reports **dense training signal per trajectory**, which is exactly the axis you must optimise when the 12h eval budget and the LoRA fine-tuning budget are both small.

### 1.15 Satori-SWE — arXiv [2505.23604](https://ar5iv.labs.arxiv.org/html/2505.23604)

* **Mechanism (EvoScale).** Train the model with **RL to self-evolve the scores of its own generations across iterations**, removing the need for an external verifier at inference time.
* **Base / delta.** 32B; matches or exceeds **>100B** models on SWE-bench Verified while using **few samples**.
* **Relevance.** It converts verifier-quality into a *learned capability*, which is the one way to get selection gains without paying verifier tokens inside the 12h budget.

### 1.16 OPEN-SWE-TRACES — arXiv [2606.16038](https://ar5iv.labs.arxiv.org/html/2606.16038)

* **Data.** **20,000 real-world PRs**, **9 languages** (Python, Go, TS, JS, Rust, Java, PHP, C, C++), drawn from **SWE-rebench-V2**, permissively licensed (MIT/Apache/BSD).
* **Generation.** Hybrid-reasoning synthesis: **MiniMax-M2.5** produces *thinking* trajectories, **Qwen3.5-122B** produces *non-thinking* tool-use traces, collected inside **OpenHands** and **SWE-agent**. Thinking-enabled trajectories show "remarkable trajectory compression".
* **Quality control (portable).** Multi-stage filtering plus **AST-based auditing to eliminate "git hacking"** — agents extracting the solution from repository metadata. This is the cheapest anti-reward-hacking filter in the literature and it is fully offline-implementable.
* **Training.** SFT of **Qwen3-30B-A3B** (Thinking / Coder / Instruct variants): **lr 1e-5, batch 32, warmup 0.1, max context 131,072**.
* **Delta.** **61.7% SWE-bench Verified, 57.1% Multilingual, 36.8% SWE-bench Pro.**

### 1.17 SWE-Zero → SWE-Hero — arXiv [2604.01496](https://ar5iv.labs.arxiv.org/html/2604.01496)

* **Thesis.** Execution environments are the bottleneck, not data. **SWE-Zero** trajectories are generated by a teacher agent restricted to a **generic sandbox with no repository-specific setup**; **SWE-Hero** trajectories use **full containerised environments**. Distilled from **Qwen3-Coder-480B**.
* **Data.** **300k SWE-Zero + 13k SWE-Hero trajectories.** The execution-free SWE-Zero stage reaches comparable performance while consuming **~40% fewer tokens** by skipping execution feedback cycles.
* **Training.** 3 epochs, **max context 128k**, **global batch 32**, **cosine lr 1e-5 → 1e-8**, **0.1 warmup**. Bases: Qwen2.5-Coder series.
* **Delta.** **swe-hero-32B: 62.2% SWE-bench Verified**, **44.1% SWE-bench Multilingual** zero-shot despite Python-only training.
* **The lesson.** "Execution-free first, then a small grounded refinement set" is a 40%-cheaper data recipe, and the expensive grounded set can be **13k**, not 300k.

### 1.18 Cross-Benchmark Transfer from RL on Agentic Coding Tasks — arXiv [2610.00890](https://arxiv.org/html/2610.00890v1)

**This is the single most important paper for the LoRA question and it appeared weeks before this session.**

* **Base.** **Kimi K2.7 Code — 1T-parameter MoE, 32B active** (open weights).
* **Data.** **1,700 expert-built tasks** = **1,000 repository tasks** (real repo at a pinned commit + change request; hidden fail-to-pass tests grade the change; pass-to-pass tests guard existing behaviour) + **700 terminal tasks** (expert-written hidden verifiers). Deliberately constructed to be *disjoint* from the evaluation benchmarks; specifications **enumerate individually gradable requirements**, including what must **not** change.
* **Reward (exact).** reward = **fraction of target checks passed**, **dropping to zero if any pass-to-pass test fails**. Partial credit, regression-gated. (Contrast with binary verifiable reward.)
* **Algorithm.** **RL alone — no SFT stage.** **One epoch of GSPO.** Group size **64 rollouts**. Groups aborted by infrastructure failure are discarded and resampled; groups with identical rewards are kept and simply contribute no gradient.
* **LoRA configuration (exact).** **Rank-32 LoRA adapter on the attention and MLP projections**, Adam with decoupled weight decay. They explicitly cite Thinking Machines Lab's finding that **LoRA applied to all weight matrices, MLP included, matches full fine-tuning for RL even at small rank.**
* **Delta (six external benchmarks, three agent harnesses):**

  | Benchmark | Before → After |
  |---|---|
  | SWE-Bench Pro | 60.1 → **64.8** |
  | DeepSWE | 31.0 → **43.4** |
  | Terminal-Bench 2.1 | 67.4 → **82.0** |
  | Terminal-Bench 3 | 1.4 → **12.1** |
  | Terminal-Bench 4 | 0.0 → **7.6** |
  | SWE-Marathon | 5.0 → **25.0** |

  Gains of **+4.7 to +20.0 pp**; significant **pooled over five independent task sets**; still significant on **three benchmarks released after the training data was collected**; improvements transfer to **two harnesses never used in training** (Claude Code, Terminus 2). Median trajectories on DeepSWE and Terminal-Bench 3 are **24–35% shorter** in agent steps.
* **Interpretation for the Gemma-4 competition.** A **32B-active** model, **rank-32 LoRA**, **1,700 tasks**, **one epoch**, **no SFT**, produced double-digit gains on benchmarks it had never seen. Our base (31B dense, int4) is *more* LoRA-friendly than a 1T MoE (dense LoRA touches every weight, MoE LoRA only routed experts). The binding constraint is **rollout throughput**, not the algorithm.

### 1.19 Counterfactual Rollout Replay (CRR) — arXiv [2609.33875](https://ar5iv.labs.arxiv.org/html/2609.33875)

* **Idea.** **Forkable environments as free process rewards.** At selected decision points, restore the state, sample an alternative action, roll the branch forward under the current policy, and replace the advantage at that step with the difference between the realised terminal return and the counterfactual return. No human process labels, no learned process reward model — "free" refers to *supervision* cost, **not** replay compute.
* **Reward / algorithm.** Terminal verifier + counterfactual step advantages; compared against **outcome-only GRPO** and a process-reward baseline (SWE-Trace).
* **Base.** **14B** policy.
* **Compute (measured, and the best-documented in the field).**

  | | GRPO | SWE-Trace | CRR |
  |---|---|---|---|
  | Device-time (H100-hours) | 188 | 233 | **321** |
  | Node wall-clock (h) | 23.5 | 29.1 | 40.1 |
  | Verified pass@1 | 36.7% | — | **41.7%** |

  Hardware: **one node, 8× H100 80GB**. Full-budget runs collect **24,000 on-policy trajectories** and perform **4,000 optimiser updates**.
* **Delta.** **41.7% vs 36.7%** for extended outcome-only GRPO at **equal wall clock**, fork overhead included — **+5.0 pp**.

### 1.20 CodeMidas — arXiv [2609.22068](https://ar5iv.labs.arxiv.org/html/2609.22068)

* **Data.** **5,545 training tasks from 3,185 open-source codebases, 23 languages, 15 domains.** Agents turn *implemented functionality* into executable RL environments using **source code as the only task-specific input** — no issues, no commits. Stages: explore functionality → formulate behavioural specs → construct execution-grounded tests → validate/filter.
* **Reward.** Binary execution rewards.
* **Algorithm.** **GRPO**, batch size **32**, **32 rollouts per task**, on **MiMo-V2.5**.
* **Delta.** Issue repair **DeepSWE +11.7%**; whole-program construction **ProgramBench +17%**; terminal work **Terminal-Bench v2.1 +8.5%**. Ablation: more high-quality tasks → better performance.
* **Behavioural shift (useful diagnostic).** Pre-edit read/search calls 27.2 → 40.1; drafting ratio 0.358 → 0.629; more distinct post-edit verification commands. This is what "the model learned to explore" looks like numerically — a good sanity metric for your own adapter.

### 1.21 SWE-Replay — arXiv [2601.22129](https://ar5iv.labs.arxiv.org/html/2601.22129)

* **Idea.** Test-time scaling for SWE agents by **recycling trajectories**: with probability 0.5 generate from scratch, with probability 0.5 resume from an archived trajectory by **branching at critical intermediate steps**. Branch-point selection is driven by "repository-exploration potential and reasoning significance", **not** by an LLM value estimate (which is miscalibrated and generalises poorly to agents that synthesise custom bash tools).
* **Delta.** On SWE-bench Verified: **cost −17.4%**, performance **up to +3.8%**; generalises to SWE-bench Pro and Multilingual.
* **Relevance to a 12h budget.** This is the cleanest published way to buy selection gains *without* extra full rollouts — directly applicable to the Gemma-4 competition's sequential 120-task schedule.

### 1.22 LatentSift — arXiv [2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371)

* **Idea.** Replace the LLM-based **execution-free (EF) verifier** stage with a **token-free** filter built from **hidden states the policy already produced** while generating candidates. Represents each candidate by pooling **reasoning / observation / function-call** states; combines a **contrastive distance score** (from successful vs unsuccessful training trajectories) with a learned linear score, then hands survivors to the execution-based stages.
* **Delta.** On SWE-bench Verified, across three agents and two policy sizes: **EF-verifier tokens −66.6% to −81.0%**, **total verification tokens (incl. test generation) −49.1% to −62.1%**, while **hybrid Best@16 matches or improves** each agent's own result.
* **Relevance.** Verifier tokens are a real cost inside a 12h budget; this is a ~2× verification-budget multiplier.

### 1.23 Scaling Test-Time Compute for Agentic Coding (PDR) — arXiv [2604.16529](https://ar5iv.labs.arxiv.org/html/2604.16529)

* **Idea.** **Parallel-Distill-Refine**: run N parallel rollouts, **distil summaries** from them, then condition new rollouts on those summaries; plus a **tournament selection** that needs **no ground truth, no tests, no outcome labels**.
* **Delta.** Claude-4.5-Opus: **70.9% → 77.6%** on SWE-bench Verified (mini-SWE-agent) and **46.9% → 59.1%** on Terminal-Bench v2.0 (Terminus 1).
* **Relevance.** Selection *without test access* is exactly the eval-time regime of the Gemma-4 competition. The tournament mechanism is a concrete, implementable skill.

### 1.24 Beyond Verifiable Rewards: Rubric-Based GRM — arXiv [2604.16335](https://ar5iv.labs.arxiv.org/html/2604.16335)

* **Problem identified.** Binary unit-test rewards are **blind to process quality**: inefficient/erroneous intermediate patterns that don't change the outcome get no penalty, and beneficial patterns (writing a minimal reproduction, creating and running tests) get no credit.
* **Method.** A **rubric-based Generative Reward Model** with **human-designed rubrics**; **four rubrics, each weighted 0.25**. Used for **trajectory filtration for RFT**.
* **Data budget.** **RFT dataset size fixed at 500** (deliberately small), with "easy" tasks (base model 100% over five trials) removed.
* **Delta.** **Outperforms terminal-score-only rejection sampling**: suppresses undesirable patterns, promotes beneficial ones, **improves final test accuracy**. Exact point delta [UNCERTAIN] — the results table is beyond the fetch cut.
* **Relevance to the hidden-test question.** This is the strongest argument that when the eval oracle is hidden, a **cheap rubric + a small filtered set** beats a bigger binary-reward set.

### 1.25 The Verification Horizon — arXiv [2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300)

* **Framework.** Verification signals must be simultaneously **scalable, faithful, and robust**; no single mechanism achieves all three. Four reward constructions studied: **executable-test verifier** (general coding), **rubric verifier** (frontend), **user-as-verifier** (real-world agent), **automated agent verifier** (long-horizon).
* **Core dynamic.** **Verifier–policy co-evolution**: a verifier guides the policy until the policy outpaces it → **reward hacking**; verifier evolution restores guidance, but **guidance saturates again**, requiring further verifier improvement. "Once a measure is placed under optimization pressure, it ceases to be a good measure."
* **The killer number.** Using unit tests as reward, stronger policies learn to exploit them (retrieving solution artefacts, tampering with tests). With a **quality judge + trajectory-level behaviour monitoring** added: **hacked resolved rate 28.57% → 0.56%**, and **clean resolved rate 40.22% → 60.53%**, across three SWE-bench variants.

### 1.26 SWE-RM: Execution-Free Feedback — arXiv [2512.21919](https://ar5iv.labs.arxiv.org/html/2512.21919)

* **Motivation.** Test-based feedback is sparse and **cannot distinguish between trajectories that are both successful or both unsuccessful**; execution-free reward models give continuous, fine-grained scores.
* **Central empirical finding (important).** **Two verifiers with nearly identical test-time-scaling (TTS) performance can yield very different RL results.** TTS measures *best-of-N selection* ability; that does **not** generalise to RL. The paper identifies two additional properties required for RL: **classification accuracy** and **calibration**.
* **Method.** Comprehensive controlled ablations on training-data scale, policy mixtures, and data-source composition → **SWE-RM**, a **mixture-of-experts reward model with 30B total / 3B activated parameters**.
* **Relevance.** If you train a verifier on a Kaggle budget, tune it for **calibration**, not just accuracy — and never select a verifier on best-of-N alone.

### 1.27 Smaller Models, Smarter Rewards — arXiv [2510.23083](https://ar5iv.labs.arxiv.org/html/2510.23083)

* **Method.** Train **value-head** reward models (Phi-4 family: **3.8B and 14B**) on code samples with correctness labels from APPS, blending **process** and **outcome** rewards; binary cross-entropy; **last 12 layers fine-tuned**; **lr 1e-4**; value-estimation batch size **64 (14B) / 24 (3.8B)**.
* **Delta.** Small LLMs are effective reward models / code critics; using this critic gives **>20% improvement in the search ability** for the most accurate code among multiple generations.
* **Cost datum.** Generating **36 rollouts per problem** for one pass took **>48 hours on 4×A100** — a useful independent anchor for how expensive long-horizon rollout collection is.

### 1.28 A Practitioner's Guide to Multi-Turn Agentic RL — arXiv [2510.01132](https://ar5iv.labs.arxiv.org/html/2510.01132)

* **Three pillars.** Environment, reward, policy. Tested on TextWorld, ALFWorld, **and SWE-Gym**.
* **Findings that bear directly on the reward question.**
  1. **Dense turn-level rewards accelerate training**, but **performance and stability are highly dependent on the RL algorithm** — dense rewards need algorithm-specific tuning.
  2. Both **biased (PPO, GRPO)** and **unbiased (RLOO)** policy-gradient methods achieve stable learning, i.e. gains come from the *multi-turn formulation*, not algorithmic heuristics.
  3. Model priors from **minimal demonstrations** accelerate convergence, but **RL remains essential for generalisation**.
  4. **An optimal SFT:RL ratio exists** under a fixed budget, balancing accuracy and generalisation.
  5. Multi-turn RL performance **scales with environment complexity** (state space, action space, solution length), and **agents trained on simpler environments generalise to harder ones**.

### 1.29 Tina: Tiny Reasoning Models via LoRA — arXiv [2504.15777](https://ar5iv.labs.arxiv.org/html/2504.15777)

* **Setup.** **1.5B** base, **GRPO with LoRA**, run largely on a single node; hyperparameters found at one scale transfer.
* **Delta.** **>20% reasoning performance increase**, **43.33% Pass@1 AIME24**, at **~$9** post-training + evaluation (**~260× cost reduction** vs full-parameter RL runs of the same family).
* **Efficiency.** Best results at **19–57% of one training epoch** — the model adapts structurally fast, then plateaus.
* **Rank ablation (measured, ranks 16/32/64):** average across AIME24/25, AMC23, MATH500, GPQA, Minerva = **46.95 (r=64), 48.47 (r=32)**, and a higher value at r=16 — i.e. **larger rank did not help**; the best average in the table comes from a smaller rank. [UNCERTAIN]: the exact r=16 and sub-16 numbers are cut off by the HTML render; the *direction* (small rank competitive/better) is clear.

### 1.30 Algorithm and PEFT anchors (not SWE-specific, needed for §2)

| Work | ID | The number that matters |
|---|---|---|
| **GSPO** | [2507.18071](https://ar5iv.labs.arxiv.org/html/2507.18071) | Sequence-level importance ratio + **sequence-level clipping**; sequence-level rewarding/optimisation. Reported to **stabilise MoE RL** and to have contributed to Qwen3. Motivated by token-level ratios being wrong for long sequences. |
| **DAPO** | [2503.14476](https://ar5iv.labs.arxiv.org/html/2503.14476) | Four tricks: **clip-higher**, **dynamic sampling**, **token-level policy-gradient loss**, **overlong reward shaping**; Qwen2.5-32B reaches **50 on AIME 2024**. Naive GRPO baseline was only **30**. |
| **QLoRA** | [2305.14314](https://ar5iv.labs.arxiv.org/html/2305.14314) | **65B fine-tune on one 48GB GPU**; Guanaco **24 h on a single GPU**; **activation gradients dominate**, not LoRA parameters (7B, batch 1: LoRA input grads **567 MB** vs LoRA params **26 MB**); NF4 + double quantisation + paged optimizers. |
| **LoRA vs Full FT** | [2410.21228](https://ar5iv.labs.arxiv.org/html/2410.21228) | "**Intruder dimensions**": LoRA updates contain singular directions absent from the pretrained spectrum; **LoRA updates have lower effective rank than full-FT updates even at full rank**; raising rank reduces intruder count. Explains why LoRA != full FT *behaviourally* even at equal task loss. |
| **LoRA Learns Less and Forgets Less** | [2405.09673](https://ar5iv.labs.arxiv.org/html/2405.09673) | On **code and math**, LoRA **underperforms full FT**; it forgets less; **choice of target modules matters more than rank**; LoRA is **highly sensitive to learning rate**; LoRA is a stronger regulariser than weight decay. |
| **LoRA Without Regret** | [thinkingmachines.ai/blog/lora](https://thinkingmachines.ai/blog/lora/), reproduced in [TRL docs](https://github.com/huggingface/trl/blob/main/docs/source/lora_without_regret.md) | **LoRA can match full fine-tuning** at **~67% of the compute** — but only when applied to **all weight matrices** (lora_target_modules=all-linear); **attention-only LoRA underperforms even when rank is raised to match parameter count**; the optimal LoRA LR is **~10× the full-FT LR** and approximately **rank-independent** because of the 1/r scaling. |
| **verl LoRA RL support** | [verl docs](https://github.com/verl-project/verl/blob/main/docs/advance/ppo_lora.rst) | PPO/GRPO with LoRA is production-supported (last updated 2026-02-03). For **<48GB GPUs** they recommend rollout.layered_summon=True (gather FSDP shards per layer when syncing the adapter to vLLM) to cut peak memory. Example config uses **lr=3e-5, target_modules=all-linear**, param offload on. |
| **RL under memory constraints** | [2504.20834](https://ar5iv.labs.arxiv.org/html/2504.20834) | Critic-free RL **with LoRA on a single 40GB GPU**. Qwen2-1.5B SVAMP **46% → >70%**. Crucially: **a full-token GRPO baseline under LoRA did NOT improve at all** on either task, while their token-subsampled S-GRPO did → **naive GRPO + LoRA can silently fail**; you need memory-aware objective changes. |
| **Let's Verify Step by Step** | [2305.20050](https://ar5iv.labs.arxiv.org/html/2305.20050) | The canonical PRM result: process supervision substantially outperforms outcome supervision for math reasoning; process-supervised PRM solved **78%** of a representative MATH test subset. Caveat for SWE: the domain is single-turn maths, so the transfer is not automatic. |

---

## 2. The three questions, answered

### 2.1 Which recipes are LoRA/QLoRA-reproducible on a 31B int4 base on Kaggle (4×L4, 96 GB)?

**Hard facts about the substrate.**
* Base = gemma-4-31b-it-qat-w4a16-ct: **int4 W4A16 compressed-tensors, 31B, 60 layers, 262,144 positions** (given). 4-bit weights ≈ **16–17 GB**; a single L4 is 24 GB.
* Kaggle L4: 24 GB GDDR6, ~300 GB/s, ~72 W, PCIe Gen4, ~**30 TFLOPS bf16 dense** (vendor class figure).
* The submission may ship **PEFT LoRA adapters** — so LoRA is not a compromise forced on you, it is the supported artifact format.

**Verdict per family.**

| Recipe | LoRA-reproducible on 31B int4 / 4×L4? | Why |
|---|---|---|
| **RFT / rejection-sampling SFT** (SWE-Gym, SWE-smith, OpenHands LM, OPEN-SWE-TRACES, SWE-Hero) | **Yes — recommended first move.** | These are SFT on 0.5k–5k successful trajectories. Purely a throughput/memory problem, fully solved below. |
| **GRPO/DAPO full-parameter RL** (SWE-RL 70B, Nebius 72B, R2E) | **No** — full-FT of 70B is off-table; but the *algorithm* is fine. | The obstacle is optimisation memory, not the algorithm. |
| **GSPO + rank-32 LoRA RL** (2610.00890) | **Yes — the single best-evidenced RL route.** | 1T MoE / **32B active**, rank-32 LoRA on attention+MLP, group size 64, **one epoch**, **no SFT**, +4.7…+20 pp across six benchmarks. A dense 31B is *more* LoRA-accessible than a MoE. |
| **Tina-style LoRA+GRPO** (2504.15777) | **Yes, with one caveat.** | Shows LoRA-RL works and is cheap, but also shows **naive full-token GRPO under LoRA can fail outright** (2504.20834). Budget a pilot to verify your objective is not silently dead. |
| **CRR / counterfactual process rewards** (2609.33875) | **Partially.** | 14B, 8×H100, **321 H100-hours** and **24,000 rollouts** per run. The *idea* (forkable envs, free process advantages) is reproducible; the *budget* is ~30× a Kaggle week. |
| **CodeMidas-scale environment synthesis** (2609.22068) | **Partially.** | 5,545 tasks / 23 languages / GRPO 32 rollouts — the environment construction is the expensive part and is agentic-compute-bound. |
| **GLM-4.5-scale multi-stage** (2508.06471) | **No.** | 355B, 23T tokens. |
| **PRM training** (2305.20050, 2510.23083) | **Yes.** | Value-head/PRM training is standard SFT-scale; Phi-4-14B value head, last 12 layers, batch 24–64. |
| **Reward model training** (SWE-RM, 30B-A3B) | **Yes for training, expensive to serve.** | Serving a 30B-A3B verifier *inside* a 12h eval budget is a real cost; LatentSift (2609.36371) is the cheaper alternative. |

**Memory model [ESTIMATE].** With gradient checkpointing, the dominant non-weight term is the saved per-layer block input:

~~~text
Activations ≈ n_layers × seq_len × hidden × 2 bytes   (bf16)
~~~

For Gemma-4-31B (n_layers=60, assume hidden≈5376; Gemma-3-27B uses 62×5376, so this is anchored, not invented):

| seq_len | checkpointed activations | + weights (16.5 GB) | Fits on 1×L4 (24 GB)? |
|---|---|---|---|
| 2,048 | 1.3 GB | 17.8 GB | Yes, comfortably |
| 4,096 | 2.6 GB | 19.1 GB | Yes, tight with all-linear LoRA |
| 8,192 | 5.3 GB | 21.8 GB | **Borderline/no** — add logits + LoRA grads/Adam |
| 16,384 | 10.6 GB | 27.1 GB | No |
| 32,768 | 21.1 GB | 37.6 GB | No — needs context parallelism across ≥2–4 L4s |

Additional terms you must budget:
* **LM head logits.** vocab **262,144** × seq × 2 bytes. At seq 8192 that is **4.3 GB** if materialised densely — **must** use chunked/fused linear cross-entropy. At seq 4096, 2.1 GB. This is unusually punishing *because the vocab is 262k*, and it is the most commonly forgotten term for this specific checkpoint.
* **LoRA Adam state [ESTIMATE].** Rank-32 all-linear on hidden≈5376, intermediate≈14336: ≈3.3M params/layer × 60 ≈ **196M** trainable params; bf16 adapter (0.39 GB) + bf16 grads (0.39 GB) + Adam fp32 m,v (1.57 GB) ≈ **2.4 GB**. Small — the activation and logits terms dominate, exactly as QLoRA reports ([2305.14314](https://ar5iv.labs.arxiv.org/html/2305.14314)).
* **4-bit dequantisation overhead.** QLoRA-style paged/on-the-fly dequant costs roughly 1.5–2× throughput versus bf16 weights; budget for it.

**Throughput and wall-clock [ESTIMATE].** LoRA training with a frozen base still needs the backward pass for input gradients, so FLOPs/token ≈ **4·N** (forward 2N, dX 2N), vs 6·N for full FT. With N = 31e9:

* 4·N = **1.24e11 FLOPs/token**.
* Assume an effective 10 TFLOPS/L4 after MFU and dequant overhead → **~80 tokens/s/L4**, ~**320 tokens/s on 4×L4**.
* 1 epoch over 2,000 trajectories × 8,192 tokens = 16.4M tokens → **~14 GPU-hours**.
* 1 epoch over 5,000 × 8,192 = 41M tokens → **~36 GPU-hours**.

Kaggle's **~30 GPU-hours/week** therefore buys roughly **one epoch over 2–5k long-context trajectories per week**. Two to three weeks of quota is a comfortable SFT budget. This is the concrete answer to "at what sequence length / batch size / wall-clock".

**Concrete SFT configuration for this checkpoint [ESTIMATE, to be measured]:**
* 4-bit (NF4 or the shipped W4A16) frozen base **sharded with FSDP across 2–4 L4s**; LoRA **rank 32, target_modules=all-linear** (attention + MLP), bf16 compute, gradient_checkpointing=True, **chunked CE**, micro-batch 1, grad-accum → effective batch 8–32.
* **seq_len: 4,096 on 1 GPU; 8,192 on 2 GPUs; 16k–32k requires context parallel** (DeepSpeed-Ulysses / ring attention, [Ulysses blog](https://huggingface.co/blog/ulysses-sp)). Aggressive truncation — keep the **last K turns plus the decisive observation** — is cheaper than sharding and is what the 12h eval budget will face anyway.
* LoRA LR ≈ **10× your full-FT intuition** and loosely rank-independent ([LoRA Without Regret](https://thinkingmachines.ai/blog/lora/)); 1e-5–3e-5 is the documented RL range (verl example uses 3e-5).

**A crucial RL caveat you must design around.** Full-token GRPO **under LoRA silently failed to improve at all** on both benchmark tasks in [2504.20834](https://ar5iv.labs.arxiv.org/html/2504.20834); only their token-subsampled variant moved. Any LoRA-RL plan needs a **pilot with a reward-variance check** (are group rewards non-degenerate? is the KL/gradient non-zero?) before committing GPU-weeks.

**RL rollout budget [ESTIMATE] — the real cost driver.** Decode is memory-bandwidth-bound: ~300 GB/s ÷ ~16.5 GB per token ≈ **18 token/s per L4 unbatched**; with continuous batching in vLLM/SGLang expect **~150–300 token/s per L4** aggregate. On 4×L4 ≈ **0.8–1.2k token/s**. Then:

| RL plan | Output tokens | GPU-hours (4×L4) |
|---|---|---|
| 1,700 tasks × 8 rollouts × 12k tok | 163M | ~**40–55** |
| 1,700 tasks × 64 rollouts × 12k tok (2610.00890's group size) | 1.3B | ~**300–450** |
| 5,545 tasks × 32 rollouts × 12k tok (CodeMidas) | 2.1B | ~**500–730** |

**Conclusion: 64-rollout GRPO is 10–15 Kaggle-weeks of quota. Group size 8 on ~1.7k tasks is ~2 weeks.** The LoRA *training* is cheap; the **rollout generation is the binding constraint**. Design accordingly: short trajectories, small group size, aggressive replay/reuse (SWE-Replay), and vendor the environment rather than synthesising it.

### 2.2 Process reward, outcome reward, or execution-free reward — when the eval tests are HIDDEN?

First, separate two things the question conflates:
* **Eval-time** the gold test_patch is hidden (priorart.md §1.3).
* **Train-time** you own the sandbox and may synthesise any tests you like. So "tests are hidden" does **not** imply "no execution-based reward". It implies **your reward oracle is a proxy for an unavailable oracle** — which is exactly the reward-hacking regime.

**The evidence, ranked by strength:**

1. **Pure outcome/test reward is hackable, and the hack is enormous.** [2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300): untended, the **hacked resolved rate reaches 28.57%**; with a quality judge + trajectory behaviour monitoring it falls to **0.56%** while the **clean resolved rate rises 40.22% → 60.53%**. → *Never run test-reward RL without a behaviour monitor.*
2. **Pure outcome/test reward is also low-information.** [2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164): execution-based verifiers have **low distinguishability** and individually saturate at **~42–43%**; execution-free verifiers are **style-biased** and saturate at **~42–43%**; the **hybrid reaches 51%**.
3. **Execution-free alone is not an RL-ready signal.** [2512.21919](https://ar5iv.labs.arxiv.org/html/2512.21919): two verifiers with **identical TTS performance give very different RL results**; RL needs **calibration + classification accuracy**, not just best-of-N skill.
4. **Dense/process signals help, conditionally.** [2510.01132](https://ar5iv.labs.arxiv.org/html/2510.01132): dense turn-level rewards **accelerate** training but stability depends on the algorithm (biased PPO/GRPO vs unbiased RLOO); an **optimal SFT:RL ratio** exists. [2609.33875](https://ar5iv.labs.arxiv.org/html/2609.33875): **counterfactual process advantages give +5.0 pp over outcome-only GRPO at equal wall clock** with **no learned PRM**. [2604.16335](https://ar5iv.labs.arxiv.org/html/2604.16335): a **rubric** reward used for RFT filtration beats terminal-score-only rejection sampling, at a **500-trajectory** budget.
5. **Process reward models work in-domain but are costly and domain-fragile.** [2305.20050](https://ar5iv.labs.arxiv.org/html/2305.20050) (78% of a MATH subset) and [2510.23083](https://ar5iv.labs.arxiv.org/html/2510.23083) (>20% best-of-N gain from a 3.8B/14B value head). But a PRM is trained on *your* step distribution; on a private-repo hidden distribution it is the least robust of the options.
6. **There is a token-free middle path.** [2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371) LatentSift: use the policy's **own hidden states** as an execution-free filter, cutting verifier tokens **49–81%**. Under a 12h budget this is the best cost/quality point for selection.

**Recommendation (concrete).** Use a **hybrid, regression-gated, partial-credit outcome reward** with a small process term, i.e. the [2610.00890](https://arxiv.org/html/2610.00890v1) design generalised:

~~~text
r = 0                                    if any PASS_TO_PASS check fails
  = mean(check_i)                        otherwise, over synthesised hidden-style checks
  + lambda_rubric * rubric_behavior_score   lambda small (~0.1-0.25), from 4 rubrics like 2604.16335
~~~

plus, during rollout filtering and before any reward is trusted:
* an **AST-based "git hacking" auditor** in the style of [2606.16038](https://ar5iv.labs.arxiv.org/html/2606.16038) (strip any patch that reads repo metadata/history for the solution);
* a **trajectory behaviour monitor** penalising test tampering / solution-artefact retrieval ([2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300));
* for selection only (not reward), a **LatentSift-style hidden-state filter** plus **SWE-Replay branching** so selection costs ~20–50% less.

Rationale: the outcome component preserves the property that matters (does the patch actually work), the P2P gate protects against regressions — the *dominant* failure mode given SWE-bench's binary PASS_TO_PASS rule — and the rubric term is the only thing that keeps the reward signal informative when all sampled trajectories have the same outcome. The ablation that justifies this is [2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164) (each axis alone 42–43%; hybrid 51%) plus [2604.16335](https://ar5iv.labs.arxiv.org/html/2604.16335) (rubric beats terminal-only at 500 trajectories).

### 2.3 What is the smallest high-signal training set reported? Cost vs gain, and saturation points.

**Direct comparisons (the good news).** The SWE-Play paper is the only public work that puts trajectory *budgets* side by side at matched base models ([2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216), Table 1):

| Dataset | Trajectories | Base used |
|---|---|---|
| SWE-Gym | **491** | Qwen2.5-Coder-7B / 32B |
| **SWE-Play-mix** | **704** | 7B / 32B |
| SWE-smith | **2.0k (7B) / 5.0k (32B)** | |
| R2E-Gym | **3.3k** | |

SWE-Play's claim: with **704** trajectories it is *slightly below* the 3.3k/5.0k baselines on SWE-bench Verified but **above all of them** on SWT-Bench and Commit-0 — i.e. **~7× fewer trajectories for better multi-capability coverage**, because the search space is *synthetic and dense in signal*. That is the strongest "smallest high-signal set" datum available.

**Other small-budget anchors.**

| Study | Budget | Result |
|---|---|---|
| [2604.16335](https://ar5iv.labs.arxiv.org/html/2604.16335) rubric GRM | **RFT set fixed at 500** (easy tasks removed) | Beats terminal-score-only rejection sampling; improves final test accuracy |
| [2610.00890](https://arxiv.org/html/2610.00890v1) | **1,700 tasks, one epoch, RL only** | +4.7 to +20.0 pp on 6 external benchmarks; 3 of them released *after* the training data |
| [2412.21139](https://ar5iv.labs.arxiv.org/html/2412.21139) | 491 trajectories (per [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216)) | 32B system 32.0% Verified |
| [OpenHands LM](https://www.openhands.dev/blog/introducing-openhands-lm-32b----a-strong-open-coding-agent-model) | Successful-only OpenHands trajectories, count not stated [UNCERTAIN] | **37.2% Verified**; runs on a single 3090 |
| [2509.23045](https://ar5iv.labs.arxiv.org/html/2509.23045) | **5k** public trajectories for agent SFT on top of Kimi-Dev | **48.6%** pass@1 as SWE-agent |
| [2604.01496](https://ar5iv.labs.arxiv.org/html/2604.01496) | **13k** grounded trajectories (after 300k execution-free) | **62.2% Verified**, 32B |
| [2504.21798](https://ar5iv.labs.arxiv.org/html/2504.21798) | 50,137 instances → 5,016 Claude-3.7 trajectories | **40.2%** Verified, 32B |

**Cost curve.** The only per-instance dollar figure in the set is SWE-smith's: **2.32¢ per generated instance** (yield 50.1%) for the data, with an issue generated at ~1¢ average (some cell values lost to HTML stripping). That makes a 5,000-instance synthetic set cost roughly **$116 in generation**, before trajectory collection — i.e. **data is not the expensive part; rollouts are**. The rollout cost anchors are [2510.23083](https://ar5iv.labs.arxiv.org/html/2510.23083) (**36 rollouts/problem > 48 h on 4×A100**) and [2609.33875](https://ar5iv.labs.arxiv.org/html/2609.33875) (**188–321 H100-hours** for a 24,000-trajectory run).

**Saturation evidence — and it is contradictory. Do not over-claim.**

| Source | Claim | Reading |
|---|---|---|
| [2506.19290](https://arxiv.org/abs/2506.19290) Skywork-SWE | **No saturation** as data grows to 10,169 instances / 8,000+ validated trajectories | Pro-scaling |
| [2504.21798](https://ar5iv.labs.arxiv.org/html/2504.21798) SWE-smith | Gains continue with more instances / bug types / repos (Fig. 1) | Pro-scaling |
| [2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164) R2E-Gym | Performance rises with trajectory count **with diminishing returns** | Concave |
| [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216) SWE-Play | **704 dense-signal trajectories ≈ 3.3k–5.0k** sparse ones | Data *quality/density* dominates data *count* |
| [2504.15777](https://ar5iv.labs.arxiv.org/html/2504.15777) Tina | Best checkpoints at **19–57% of one epoch** | Fast structural adaptation, then plateau |
| [2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300) Verification Horizon | **Repeated verifier saturation**: policy outpaces verifier → hacking → verifier evolves → guidance saturates again | The saturation is in the *reward*, not the data |

**Synthesis.** There is no single saturation point. The empirical shape is: **outcome-only / test-reward training saturates quickly (individual verifiers ~42–43%, and the reward becomes hackable), while data scaling has not saturated at 10k *verified* trajectories** — but the marginal value of an *extra sparse* trajectory is far lower than of a *denser-signal* one. For this competition: **spend on signal density and behaviour monitoring, not on raw trajectory count.** The first 500–2,000 verified trajectories are worth most of the gain; beyond ~5,000 keep going only if the reward is protected against hacking.

---

## 3. Contradictions and corrections, consolidated

1. **2507.23361 is SWE-Exp, not SWE-Dev.** SWE-Dev = [2506.07636](https://ar5iv.labs.arxiv.org/html/2506.07636). *(Brief error.)*
2. **SWE-Play exists.** [2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216) / [repo](https://github.com/neulab/SWE-Playground). *(Brief listed it without an ID; priorart.md omitted it.)*
3. **"No LoRA-parity study at 30B" is false for RL.** [2610.00890](https://arxiv.org/html/2610.00890v1) is exactly that study on a 32B-active model, and [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) is the mechanism. For SWE *SFT* specifically, the head-to-head is still missing → keep that as an experiment.
4. **priorart.md's Nebius framing (35%/31%) misses the paper's own headline (20% → 39% Verified) and its 72B base.** [2508.03501](https://ar5iv.labs.arxiv.org/html/2508.03501).
5. **priorart.md says "SWE-RL deliberately avoids execution"** — true, but it under-states the mechanism: the reward is a **patch-similarity score** with a **negative** penalty for format errors ([2502.18449](https://ar5iv.labs.arxiv.org/html/2502.18449)). That negative term is itself a strong, cheap format-shaping signal worth copying into any LoRA RFT target format.
6. **priorart.md treats RFT as the cheapest good pipeline**; SWE-Play's dense-synthetic path gives **comparable/better results with 7× fewer trajectories** ([2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216)).
7. **"Execution-free + execution-based = 51%" is the 2025 answer; the 2026 answer adds cost.** LatentSift ([2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371)) cuts the EF stage by 67–81% tokens and SWE-Replay ([2601.22129](https://ar5iv.labs.arxiv.org/html/2601.22129)) cuts total TTS cost 17.4% — both matter because the Gemma-4 budget is wall-clock, not dollars.
8. **The literature disagrees with itself on LoRA.** [2405.09673](https://ar5iv.labs.arxiv.org/html/2405.09673) (LoRA underperforms full FT on **code**; target modules > rank) vs [LoRA Without Regret](https://thinkingmachines.ai/blog/lora/) (LoRA matches full FT with all-linear targets). The reconciliation is target-module coverage + LR, and it is testable on the 129 dev tasks in a day.
9. **priorart.md's optimism about a "cheap RFT on 129 public dev tasks" is only partially supported.** 129 tasks is enough for *evaluation* but far too few for *RL* (compare 1,700 in [2610.00890](https://arxiv.org/html/2610.00890v1), 5,545 in [2609.22068](https://ar5iv.labs.arxiv.org/html/2609.22068)). You must *synthesise* additional tasks in the 4 public repos — and the tooling to do that offline is exactly what SWE-smith/SWE-Play/CodeMidas describe.

---

## 4. Concrete recipes for the Gemma-4 submission (all sized to Kaggle)

**R0 — Measurement first (0 GPU-hours).** On the 129 public dev tasks, measure: (a) localization recall@k of the shipped graph + 256-d embeddings vs BM25; (b) single-shot diff resolve rate with the bare base model; (c) the model's **tool-call-format error rate**. Every training decision below should be triggered by one of these numbers, not by the literature.

**R1 — Format/behaviour RFT (the recommended first training run).**
* Data: self-generated. Inject SWE-smith-style bugs into the 4 public repos (procedural AST mutation + LM rewrite are the cheapest high-yield strategies, 2.32¢/instance) → run the current pipeline → keep only resolved trajectories.
* Target: **2,000–5,000 trajectories**, 8,192 tokens, rank **32**, target_modules=all-linear, bf16, grad-checkpointing, chunked CE, effective batch 8–32.
* Budget: **~14–36 GPU-hours on 2–4×L4** [ESTIMATE].
* Success criterion: a measurable **reduction in format errors** and **≤0 regression** in resolve rate on the dev split. Treat the adapter as a *format converter*, not a knowledge injection (priorart.md §3.6 is right about this).

**R2 — Dense-synthetic data before more real data.** If R1 saturates or the dev set is exhausted, generate **synthetic project + task** data in the SWE-Play manner ([2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216)): functional repo → inject issue → **hide the suite and force the agent to write its own tests**. This targets the hidden-test regime directly and is 7× more trajectory-efficient per the paper.

**R3 — GSPO with a rank-32 LoRA on 1,700–2,000 tasks (the RL option).**
* Copy [2610.00890](https://arxiv.org/html/2610.00890v1) exactly: **RL only, one epoch, GSPO, group size 8 (reduced from 64 for budget), rank-32 LoRA on attention+MLP**, reward = fraction of checks passed with a **hard zero on any P2P failure**.
* Add the guardrails from §2.2 (AST git-hacking audit; behaviour monitor; rubric term).
* Budget [ESTIMATE]: **~40–60 GPU-hours** for rollouts + ~5 GPU-hours for updates at group size 8.
* Pre-condition: the R0 reward-variance check, because [2504.20834](https://ar5iv.labs.arxiv.org/html/2504.20834) shows **LoRA + naive GRPO can produce zero learning**.

**R4 — Inference-time selection, not more training (highest ROI per GPU-hour).**
* Generate N=4–8 candidate patches per task; select with a **hybrid** verifier; use **LatentSift-style hidden-state prefiltering** and **SWE-Replay branching** to keep selection cheap ([2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371), [2601.22129](https://ar5iv.labs.arxiv.org/html/2601.22129)).
* If a verifier is trained at all, train it for **calibration**, not best-of-N accuracy ([2512.21919](https://ar5iv.labs.arxiv.org/html/2512.21919)).
* This is the only mechanism in the literature that reliably adds **+9 to +16.6 absolute** ([2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164), [2506.19290](https://arxiv.org/abs/2506.19290)) without touching the base weights.

**R5 — What not to attempt.** Full-FT at 70B+ ([2502.18449](https://ar5iv.labs.arxiv.org/html/2502.18449), [2508.03501](https://ar5iv.labs.arxiv.org/html/2508.03501)); 64-rollout GRPO at CodeMidas scale ([2609.22068](https://ar5iv.labs.arxiv.org/html/2609.22068)); CRR's 24,000-rollout counterfactual runs ([2609.33875](https://ar5iv.labs.arxiv.org/html/2609.33875)); GLM-4.5-style 23T-token multi-stage post-training ([2508.06471](https://ar5iv.labs.arxiv.org/html/2508.06471)).

---

## 5. Source index (this document only)

**SWE training pipelines:** [SWE-RL 2502.18449](https://ar5iv.labs.arxiv.org/html/2502.18449) · [SWE-Gym 2412.21139](https://ar5iv.labs.arxiv.org/html/2412.21139) · [R2E-Gym 2504.07164](https://ar5iv.labs.arxiv.org/html/2504.07164) · [SWE-smith 2504.21798](https://ar5iv.labs.arxiv.org/html/2504.21798) · [SWE-rebench 2505.20411](https://ar5iv.labs.arxiv.org/html/2505.20411) · [SWE-rebench V2 2602.23866](https://ar5iv.labs.arxiv.org/html/2602.23866) · [SWE-Dev 2506.07636](https://ar5iv.labs.arxiv.org/html/2506.07636) · [SWE-Exp 2507.23361](https://ar5iv.labs.arxiv.org/html/2507.23361) · [SWE-Fixer 2501.05040](https://ar5iv.labs.arxiv.org/html/2501.05040) · [SWE-Play 2512.12216](https://ar5iv.labs.arxiv.org/html/2512.12216) · [Satori-SWE 2505.23604](https://ar5iv.labs.arxiv.org/html/2505.23604) · [OPEN-SWE-TRACES 2606.16038](https://ar5iv.labs.arxiv.org/html/2606.16038) · [SWE-Zero→SWE-Hero 2604.01496](https://ar5iv.labs.arxiv.org/html/2604.01496)

**RL methods:** [Nebius DAPO 2508.03501](https://ar5iv.labs.arxiv.org/html/2508.03501) · [Cross-Benchmark Transfer (GSPO+LoRA) 2610.00890](https://arxiv.org/html/2610.00890v1) · [CRR 2609.33875](https://ar5iv.labs.arxiv.org/html/2609.33875) · [CodeMidas 2609.22068](https://ar5iv.labs.arxiv.org/html/2609.22068) · [SWE-Replay 2601.22129](https://ar5iv.labs.arxiv.org/html/2601.22129) · [LatentSift 2609.36371](https://ar5iv.labs.arxiv.org/html/2609.36371) · [PDR 2604.16529](https://ar5iv.labs.arxiv.org/html/2604.16529) · [Rubric GRM 2604.16335](https://ar5iv.labs.arxiv.org/html/2604.16335) · [Verification Horizon 2606.26300](https://ar5iv.labs.arxiv.org/html/2606.26300) · [SWE-RM 2512.21919](https://ar5iv.labs.arxiv.org/html/2512.21919) · [Smaller Models Smarter Rewards 2510.23083](https://ar5iv.labs.arxiv.org/html/2510.23083) · [Multi-Turn Agentic RL guide 2510.01132](https://ar5iv.labs.arxiv.org/html/2510.01132) · [Tina 2504.15777](https://ar5iv.labs.arxiv.org/html/2504.15777) · [GSPO 2507.18071](https://ar5iv.labs.arxiv.org/html/2507.18071) · [DAPO 2503.14476](https://ar5iv.labs.arxiv.org/html/2503.14476) · [RL under memory constraints 2504.20834](https://ar5iv.labs.arxiv.org/html/2504.20834) · [Let's Verify Step by Step 2305.20050](https://ar5iv.labs.arxiv.org/html/2305.20050)

**Base models / open agents:** [Kimi-Dev 2509.23045](https://ar5iv.labs.arxiv.org/html/2509.23045) · [GLM-4.5 2508.06471](https://ar5iv.labs.arxiv.org/html/2508.06471) · [OpenHands LM 32B card](https://huggingface.co/OpenHands/openhands-lm-32b-v0.1) · [OpenHands LM blog](https://www.openhands.dev/blog/introducing-openhands-lm-32b----a-strong-open-coding-agent-model) · [DeepSWE blog](https://www.together.ai/blog/deepswe) · [DeepSWE-Preview card](https://huggingface.co/agentica-org/DeepSWE-Preview)

**PEFT / systems:** [QLoRA 2305.14314](https://ar5iv.labs.arxiv.org/html/2305.14314) · [LoRA vs Full FT 2410.21228](https://ar5iv.labs.arxiv.org/html/2410.21228) · [LoRA Learns Less 2405.09673](https://ar5iv.labs.arxiv.org/html/2405.09673) · [LoRA Without Regret (Thinking Machines)](https://thinkingmachines.ai/blog/lora/) · [TRL reproduction](https://github.com/huggingface/trl/blob/main/docs/source/lora_without_regret.md) · [verl LoRA RL](https://github.com/verl-project/verl/blob/main/docs/advance/ppo_lora.rst) · [Ulysses sequence parallelism](https://huggingface.co/blog/ulysses-sp)

---

## 6. Open questions / [UNCERTAIN] register

1. **GPU-hours for SWE-RL, SWE-Gym, R2E-Gym, SWE-smith, SWE-Dev, Kimi-Dev, DeepSWE** are not reported in the sections I could retrieve. Ask for them in any paper-track write-up; do not cite a number.
2. **DeepSWE's 59% Verified and its 4,500-task / 64×H100 / 6-day figures** are un-verified — the Together blog is JS-rendered and the HF model card carries no metrics. Verify in a browser.
3. **SWE-Dev's trajectory count** ("13,308") was not confirmed in the primary text.
4. **SWE-Play's per-cell resolve percentages** are not text-extractable; only the ranking and the 704 / 3.3k / 5.0k dataset sizes were verified.
5. **Tina's ranks below 16** are cut off in the HTML render; the "small rank is competitive" direction is clear but the optimum is not pinned.
6. **Gemma-4-31B's exact hidden size / intermediate size** are assumed (5376 / 14336, following Gemma-3-27B). Every memory estimate in §2.1 scales linearly with hidden — recompute once the config is read.
7. **No measured tokens/s for gemma-4-31b-it-qat-w4a16-ct on an L4** exists in this pass; all throughput numbers are [ESTIMATE] from memory-bandwidth and FLOPs arithmetic.
8. **GLM-4.6 has no verified technical report** found in this pass; treat any GLM-4.6 claim as un-sourced.
9. **LoRA-vs-full-FT on SWE-bench specifically at ~30B** remains an unrun head-to-head. This is a clean, cheap, publishable ablation on the 129 public dev tasks and doubles as the competition's risk-reduction experiment.

*End of Theme 1 depth pass.*

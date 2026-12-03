# Prior Art & State of the Art in Autonomous SWE Agents
### Angle: what to port into *Google - The Gemma 4 Developer Agent Competition* (Kaggle 149921)

> **Scope.** A dense, source-linked survey of the autonomous software-engineering agent literature plus adjacent Kaggle/Google-competition priors, filtered through one hard constraint: **one 31B 4-bit-QAT Gemma model, LoRA-only PEFT, 4xL4 (96 GB total), fully offline at eval, ~120 hidden SWE-bench-style Python tasks, 12 h wall clock.**
> Claims I could not verify against a primary source are flagged UNCERTAIN:.

**Status.** Written incrementally; sections are appended as research completes. Sources are primary papers (arXiv), official benchmark pages, and official competition pages where obtainable.

---

## 0. TL;DR - the 12 moves that actually matter

Ranked by (expected points gained) x (feasibility on 4xL4 + LoRA), synthesised from sections 1-6:

| # | Move | Why | Effort |
|---|------|-----|--------|
| 1 | **Agentless-style fixed pipeline as the PRIMARY solver** (localize -> repair -> validate), not a free-roaming ReAct agent | Agentless beat every open agent scaffold on SWE-bench Lite with a fraction of the tokens and complexity (section 2). Fixed pipelines are debuggable, cacheable and time-budgetable - exactly what 12 h / 120 tasks wants. | M |
| 2 | **Rollout + verifier selection at inference time**, not single-shot | Execution-free and test-based verifiers are complementary; combining them took R2E-Gym's 32B from ~42% to 51% Verified (section 3.4). Even without gold tests, self-consistency over N patches is the cheapest score multiplier. | M |
| 3 | **Use the shipped AST graph + 256-d embeddings as a retrieval prior injected into the prompt** (RepoGraph pattern) | RepoGraph is a *plug-in* that improved four different SWE-bench systems with no training (section 4). The competition ships exactly the artifact RepoGraph builds. Free score. | S |
| 4 | **Per-task time budget with hard early-stop and patch fallback** | 120 tasks / 12 h = **360 s/task average** including sandbox setup (section 6). Greedy agents that over-run on a few tasks steal budget from all the rest. | S |
| 5 | **Force a patch on every task** (always call submit_patch) | Score is binary per task; an empty patch is a guaranteed 0, a wrong patch is also 0, but a *nearly* right patch sometimes passes and always costs less than the time saved. | S |
| 6 | **LoRA SFT on ~2-10k verified trajectories** if training time exists | Skywork-SWE saw no saturation up to 8k+ validated trajectories; 32B models gained 10-19 absolute points over base (section 3). Verify LoRA-only feasibility first (section 3.6). | L |
| 7 | **Graph/tree-sitter repo-map context compaction** instead of dumping files | Long-context dependency resolution is THE bottleneck; ranked repo maps beat naive file stuffing (sections 2, 4). | S |
| 8 | **Diversity-seeking retries, not repeat-seeking** | Re-running the same prompt at T=0 wastes budget; MCTS / self-consistency gains come from exploring *alternatives* (section 2.5). | S |
| 9 | **Sandbox-safety: never let the harness kill the run** (timeouts on every run_command, bounded output) | Tool output floods context. SWE-agent's ACI lesson is that output truncation and error-message design are first-class score levers (section 2.1). | S |
| 10 | **Cache across tasks** (wheels, editable installs, parsed graphs, repo maps) | All 129 public tasks come from 4 repos, so repo-level caches amortise heavily (section 6). | S |
| 11 | **Paper track**: document the offline-reproducible pipeline, publish adapter + skills | USD 35k paper prize; hosts reward reproducibility and novelty over raw score (section 5). | M |
| 12 | **Do not chase frontier-scale recipes** (Kimi-Dev's 60.4% is a 72B full-FT result) | Everything above ~47% Verified in the open literature is 32B **plus** heavy test-time compute, or a much larger model (sections 1, 3). | - |

Legend: S = under 1 day, M = 1-3 days, L = over 3 days of one engineer's time.

---

## 1. SWE-bench: the exact evaluation protocol

### 1.1 The benchmark family

| Benchmark | Size | Repos | Notes |
|---|---|---|---|
| **SWE-bench** (original) | 2,294 issue/PR pairs | 12 popular Python repos | Best model at release (Claude 2) resolved **1.96%** ([arXiv 2310.06770](https://arxiv.org/abs/2310.06770)). |
| **SWE-bench Lite** | 300 | 12 | Cheap dev subset; historically the headline number for open scaffolds. |
| **SWE-bench Verified** | 500 | 12 | OpenAI + human annotators; each instance manually checked to be solvable and to have a clear issue statement and reliable tests ([OpenAI: Introducing SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/)). This is the number everyone quotes. |
| **SWE-rebench / SWE-smith / SWE-Gym / R2E-Gym / Skywork-SWE** | 21k / 50k / 2.4k / 8.7k / 10k | many | *Training* sets, built by mining PRs or by injecting synthetic bugs (section 3). |

### 1.2 FAIL_TO_PASS / PASS_TO_PASS - the resolution rule

Evaluation of one instance is BINARY:

1. Check out the repo at base_commit (the commit immediately before the real fix).
2. Apply the candidate patch only.
3. Apply the **hidden** test_patch (the golden tests from the real PR).
4. Run the repo test command (e.g. pytest --no-header -rA -p no:cacheprovider) and parse per-test results.
5. **RESOLVED if and only if every FAIL_TO_PASS test transitions fail->pass AND every PASS_TO_PASS test stays passing.** Anything else - including a collection error - is a FAIL.

The two lists are derived mechanically from the gold patch:
* **FAIL_TO_PASS** - tests that fail at base_commit + test_patch but pass with the gold patch.
* **PASS_TO_PASS** - tests that pass both before and after; the regression guard.

**Practical consequence:** a patch that changes a public signature or a shared helper can satisfy FAIL_TO_PASS and still fail the instance. This is the classic 'my patch was right but I scored 0' mode, and it is a *prompt-design* problem: instruct the model to preserve signatures, keep backwards-compatible defaults, prefer additive edits, and run the pre-existing public tests as a regression check.

Confidence: HIGH. Protocol is on the official SWE-bench pages and mirrors the competition's own two-phase check (Baseline Verification / Solution Verification) in [main_data-description.md](../../evidence/competition-pages/main/data-description.md).

### 1.3 What THIS competition changes (read before designing anything)

From [main_Evaluation.md](../../evidence/competition-pages/main/Evaluation.md), [main_data-description.md](../../evidence/competition-pages/main/data-description.md):

* Score = percentage of tasks whose patched repo passes validation tests, over ~120 hidden tasks split evenly public/private. **Public LB top score is only 0.24.** This is not a saturated competition; a few absolute points move rank a lot.
* Hidden test set comes from **private repositories**; the public dev set has **129 tasks over 4 repos**: fastapi/fastapi, Textualize/rich, psf/requests, encode/httpx.
* **12 h covers patch production for all tasks INCLUDING sandbox setup, but excludes validation time.** The budget is wall-clock on your fleet, not GPU-steps.
* Per-task time limits may be declared in eval_config.yaml - you should set them (section 6).
* Snapshots are forward-history-stripped repos at base_commit, so git log / git status / git diff are safe and do not leak the fix. Use git log and blame for style/context mining.
* The sandbox creates a clean baseline git commit after dependency install, so **git diff HEAD** (not git diff) captures your edits, and NO_PATCH is recorded when nothing changed.
* **The agent does NOT see test_patch at eval time.** This is decisive: you cannot do classic 'run the failing test until green' test-driven repair, because most tasks have no failing test you know about. AutoCodeRover's spectrum-based fault localization (SBFL) needs a failing test - usually unavailable here. So the highest-value validation signals are (a) the repo's own pre-existing suite as a REGRESSION check and (b) self-consistency / LLM verifiers on the patch (sections 2.4, 3.4).

### 1.4 Scaffolding patterns observed across the literature

1. Single-shot long-context patch generation (SWE-Llama era).
2. Interactive ReAct with a shell (SWE-agent, OpenHands, AutoCodeRover).
3. Fixed multi-stage pipeline with an LLM per stage (Agentless; Kimi-Dev's 'agentless training as skill prior').
4. Structured search over partial solutions (CodeR task graphs, SWE-Search MCTS, R2E hybrid verifiers, test-time scaling rollouts).

The empirical surprise of 2024: (3) matched or beat (2) on cost-normalised metrics. Agentless reached **32.00% on SWE-bench Lite for USD 0.70** with no agent loop ([arXiv 2407.01489](https://arxiv.org/abs/2407.01489)).

### 1.5 Reported scores - calibration table

| Method / model | Size | Verified | Lite | Source |
|---|---|---|---|---|
| Claude 2, no scaffold | - | - | ~1.96% (original set) | [2310.06770](https://arxiv.org/abs/2310.06770) |
| SWE-agent + GPT-4 | - | - | 12.5% pass@1 | [2405.15793](https://arxiv.org/abs/2405.15793) |
| AutoCodeRover + GPT-4 | - | - | ~22% Lite | [2404.05427](https://arxiv.org/abs/2404.05427) - UNCERTAIN: exact table value not re-read from the PDF |
| CodeR (multi-agent + task graph) | - | - | 28.33% single submission | [2406.01304](https://arxiv.org/abs/2406.01304) |
| Agentless + GPT-4o | - | - | 32.00% (USD 0.70) | [2407.01489](https://arxiv.org/abs/2407.01489) |
| SWE-Gym SFT+RL agent | 32B | 32.0% | 26.0% | [2412.21139](https://arxiv.org/abs/2412.21139) |
| R2E-Gym / AgentGym (SYNGEN) | 32B | 34.4% pass@1 | - | [2504.07164](https://arxiv.org/abs/2504.07164) |
| R2E-Gym **+ hybrid test-time scaling** | 32B | **51%** | - | [2504.07164](https://arxiv.org/abs/2504.07164) |
| Skywork-SWE (OpenHands scaffold) | 32B | 38.0%; **47.0%** with TTS | - | [2506.19290](https://arxiv.org/abs/2506.19290) |
| SWE-agent-LM (SWE-smith) | 32B | **40.2%** pass@1 | - | [2504.21798](https://arxiv.org/abs/2504.21798) |
| Kimi-Dev (workflow / agentless) | 72B | **60.4%** | - | [2509.23045](https://arxiv.org/abs/2509.23045) |
| Kimi-Dev + SFT on 5k public trajectories, SWE-agent framework | 72B | 48.6% pass@1 | - | [2509.23045](https://arxiv.org/abs/2509.23045) |
| Llama3-SWE-RL-70B (RL only) | 70B | 41.0% | - | [2502.18449](https://arxiv.org/abs/2502.18449) |
| SWE-Search (MCTS over open agents, 5 models) | various | +23% relative | - | [2410.20285](https://arxiv.org/abs/2410.20285) |
| Frontier proprietary 2024-2025 | - | ~49% (Claude 3.5 Sonnet) rising through ~70%+ in 2025 | - | UNCERTAIN: not re-verified against the live leaderboard in this pass. |

**Three calibration facts that should shape the whole submission:**

1. Every open result above ~47% Verified is either a 32B model with heavy **test-time compute** or a **much larger** model (70B/72B).
2. The 34% -> 51% jump in R2E-Gym came entirely from *inference-time selection*, not a better model. Highest-leverage reproducible result for a competition where you control inference but only lightly control training.
3. The LB's 0.24 is not 24% of SWE-bench Verified - it is 24% of a private-repo variant calibrated so a frontier model passes or comes within one test of passing. The fail-to-pass structure is preserved.

### 1.6 Gaps this leaves open (paper-track candidates)

* **Graph-native Agentless**: Agentless localization is lexical/embedding-based; no public paper evaluates 'Agentless + the shipped AST call graph + 256-d embeddings' offline. Clean, novel, cheap ablation.
* **Verifier selection with no gold tests** on a private-repo distribution.
* **Budget-aware agent control**: per-task time allocation as an explicit policy is almost unstudied in public work (section 6).

---
## 2. Agent scaffolds - and which components actually move the needle

### 2.1 SWE-agent: the Agent-Computer Interface (ACI) thesis

[SWE-agent](https://arxiv.org/abs/2405.15793) (Yang et al., NeurIPS 2024; [project site](https://swe-agent.com/latest/background/)) solved **12.50% of the full 2,294-instance SWE-bench** with GPT-4 Turbo, versus 3.8% for the best prior retrieval-augmented non-interactive system. With Claude 3 Opus it solved 10.5%, i.e. the interface transfers across models.

Concrete ACI design decisions, all cheap to copy:

* **Bounded file viewer**: shows at most **100 lines** at a time, with scroll_up / scroll_down / goto; the header always shows the full path, total line count, and the number of lines omitted before/after the window. This is a *context-budget* device, not a UX nicety - at 31B with limited offline context it is the single most copyable idea in the paper.
* **Single consolidated edit command** with a linting guardrail that rejects syntactically invalid edits before they are written. Linting is explicitly credited with stopping 'cascading errors that often start with an error-introducing edit'.
* **Deliberately terse, well-designed error messages** so the agent can self-correct from an observation.
* **Automatic submission on budget overrun**: if a run exceeds its step/cost budget, existing edits are submitted automatically. The competition's 12 h budget is the same pattern at task granularity.
* **Ablation (300-task Lite subset)**: the full ACI beat a 'shell-only' baseline by **+10.7 percentage points**. Headline number for 'interface design is worth double digits'.
* **'Agents succeed fast and fail slowly'**: successful runs submit after fewer steps and cost less. So an agent still flailing at step 40 is very unlikely to recover; a hard step cap plus fallback is a score-positive policy.

### 2.2 OpenHands / OpenDevin: sandboxed generalist platform + CodeAct

[OpenHands](https://arxiv.org/abs/2407.16741) (MIT-licensed, 188+ contributors) is the reference open platform: event-stream agent loop, sandboxed bash + IPython + browser, benchmark harnesses for SWE-bench, WebArena and 13 others. On SWE-bench it is the de-facto standard *scaffold* for training work: SWE-Gym, Skywork-SWE and Nebius SWE-agent-LM all report numbers inside OpenHands or OpenHands-like loops. Its successor design is documented in the [OpenHands Software Agent SDK paper](https://arxiv.org/abs/2511.03690): composable agent interfaces, local-to-remote execution portability, and reduced system-attributable failures.

Why it matters here: **ADK's tool list (run_command / read_file / edit_file / write_file / get_code_neighbors / search_similar_code / get_code_subgraph) is a hand-built ACI, not a shell.** You cannot copy OpenHands' bash loop; you can copy its *event-stream plus condensation* structure (append observations, then compact when the context budget is hit) and its habit of keeping persistent scratch state across turns.

### 2.3 AutoCodeRover: AST program representation + spectrum-based fault localization

[AutoCodeRover](https://arxiv.org/abs/2404.05427) (ISSTA 2024) makes two claims that matter:

1. **Work on the program representation, not the file collection.** It searches over AST classes/methods and iteratively retrieves context around the issue's root cause. That is exactly the shape of the graph this competition ships (nodes = fully-qualified modules/classes/functions, edges = calls).
2. **Spectrum-based fault localization (SBFL) using tests sharpens the context when a test suite is available.**

*Catch for this competition:* SBFL needs a *failing* test. At eval the gold test_patch is hidden and there is usually no pre-existing failing test, so SBFL mostly degenerates to 'run the existing suite, see what breaks after my edit'. That is still valuable as a **regression oracle** (section 1.3), but do not budget AutoCodeRover-style SBFL as the primary localizer. Target *static* localization: the shipped call graph + embeddings.

### 2.4 Agentless: localize -> repair -> validate, with sampling and selection

[Agentless](https://arxiv.org/abs/2407.01489) (Xia et al., FSE 2025; the same group's fuller write-up is [Demystifying LLM-Based Software Engineering Agents](https://dl.acm.org/doi/full/10.1145/3715754), Proc. ACM SE 2025) is the most important paper for a resource-constrained competition. Structure:

1. **Hierarchical localization**: file level -> class/function level -> line/edit level, using both LLM prompting and classic IR/embedding retrieval. No agent decides future actions.
2. **Repair**: sample **multiple candidate patches** in a simple, machine-applicable **diff** format rather than free-form file rewrites.
3. **Patch validation**: generate **reproduction tests** that reproduce the original failure, then re-rank/select the final patch; regression tests check plausibility.

Numbers/claims:
* **32.00% / 96 correct fixes on SWE-bench Lite at USD 0.70 per full run**, beating every open agent then published, and adopted by OpenAI to showcase GPT-4o and o1 (per the abstract).
* Manual audit of SWE-bench Lite: 4.3% of problems contain the ground-truth patch *in the description*, 10.0% lack critical information, 5.0% contain misleading solutions.
* Core thesis, backed by audit and cost numbers: **complex agentic control flow is not what buys resolve rate - patch sampling plus a selection criterion is.**

For Gemma-4 ADK this is the most transferable architecture: a *deterministic* pipeline is trivially time-budgetable (section 6), cacheable across tasks, and does not depend on the 31B model exercising good long-horizon judgement - exactly the weak point of a small model.

### 2.5 Search over partial solutions: CodeR, SWE-Search (MCTS), CodeMonkeys, Moatless

* **[CodeR](https://arxiv.org/abs/2406.01304)**: multi-agent framework with pre-defined **task graphs** (analysis -> reproduction -> localization -> repair -> verification). Resolved **28.33% of SWE-bench Lite single-submission**, and the paper isolates each graph node's contribution. The transferable idea is *explicit task decomposition with typed hand-offs*, not the multi-agent theatre.
* **[SWE-Search](https://arxiv.org/abs/2410.20285)**: MCTS over SWE-agent trajectories with a **hybrid value function** (LLM numeric value estimate + qualitative critique) and a Discriminator agent that debates. Reported **+23% relative improvement across five models** versus the same open agent without MCTS. Mechanism: backtracking and exploring alternatives, which a linear ReAct loop structurally cannot do.
* **[CodeMonkeys](https://arxiv.org/html/2501.14723v2)** (Stanford, test-time compute for SWE): 3 stages - gather context, generate candidate edits **each with a jointly generated test script**, then select by combining generated-test voting with a final multi-turn selection trajectory. Results: **57.4% of SWE-bench Verified for ~USD 2,300**; **69.8% coverage**; selecting over an ensemble of edits from existing top submissions gives **66.2%**, beating the best ensemble member - selection alone adds points. The context step uses a cheap model (Qwen2.5-Coder-32B) reading every file, amortised across parallel samples.
* **Moatless Tools / moatless-tree-search** ([PyPI](https://pypi.org/project/moatless-tree-search/)): the open harness used by the 'Large Language Monkeys' line of work; tree search over edits. A pragmatic open reference implementation if you want search without building one.

### 2.6 Ranking the components by measured leverage

| Component | Measured effect | Source | Copy into Gemma-4 ADK? |
|---|---|---|---|
| Patch **sampling + selection** (reproduction tests / verifiers / voting) | Agentless 32% Lite at USD 0.70; R2E 34%->51% Verified; CodeMonkeys selection beats best ensemble member | [2407.01489](https://arxiv.org/abs/2407.01489), [2504.07164](https://arxiv.org/abs/2504.07164), [2501.14723](https://arxiv.org/html/2501.14723v2) | **Yes - first priority** |
| **ACI design** (bounded viewer, edit guardrails, terse errors, auto-submit) | +10.7 pts vs shell-only | [2405.15793](https://arxiv.org/abs/2405.15793) | Yes - partly given by ADK tools |
| **Graph / repo-structure context** | +32.8% relative across 4 systems | [2410.14684](https://arxiv.org/abs/2410.14684) | **Yes - the graph ships with the data** |
| **Hierarchical localization** (IR + LLM, coarse to fine) | Enabler of the above | [2407.01489](https://arxiv.org/abs/2407.01489) | Yes |
| **Search / MCTS over trajectories** | +23% relative, expensive in steps | [2410.20285](https://arxiv.org/abs/2410.20285) | Partially - shallow 2-3 node search only, budget permitting |
| **Multi-agent role decomposition** | Real but modest, token-costly | [2406.01304](https://arxiv.org/abs/2406.01304) | Partially - ADK supports sub_agents; 2-3 roles max |
| SBFL / running failing tests | Strong when a failing test exists | [2404.05427](https://arxiv.org/abs/2404.05427) | Mostly N/A at eval (tests hidden) |
| Long free-form ReAct wandering | Negative at small model sizes | [2407.01489](https://arxiv.org/abs/2407.01489) | Avoid |

---

## 3. Training recipes: pipelines, rewards, measured gains, and what is feasible on 4xL4

### 3.1 The families of data-generation pipeline

| Pipeline | Scale | How tasks are made | Key numbers |
|---|---|---|---|
| **SWE-Gym** ([2412.21139](https://arxiv.org/abs/2412.21139)) | 2,438 instances, 11 repos | Mine real PRs, build an executable runtime + unit tests per instance | Up to **+19 absolute** resolve-rate gain from training; SFT+verifier agent reaches **32.0% Verified / 26.0% Lite** |
| **SWE-smith** ([2504.21798](https://arxiv.org/abs/2504.21798)) | **50k instances, 128 repos** | **Synthetic bug injection**: (1) LM errant rewrites of functions, (2) procedural AST mutations, (3) undoing real PRs, (4) combining bugs. Any Python repo -> env -> 100s-1000s of tasks that break an existing test | 5,016 expert trajectories generated with Claude 3.7 Sonnet; SWE-agent-LM-32B reaches **40.2% Pass@1 Verified**; training on more instances/bug types/repos helps |
| **R2E-Gym / AgentGym** ([2504.07164](https://arxiv.org/abs/2504.07164)) | **8.7k+ tasks** | **SYNGEN** (called *SweGen* in v1): test generation + **back-translation** directly from commits, removing dependence on human issue text or unit tests | Executable subset = 4,578 envs / 10 repos; **3,321 successful Sonnet-3.5-v2 trajectories**; SFT on *thoughts and actions*; 32B hits **34.4% Verified** pass@1, **51%** with hybrid verifiers; performance rises with trajectory count but with diminishing returns |
| **Skywork-SWE** ([2506.19290](https://arxiv.org/abs/2506.19290)) | **10,169 instances, 2,531 repos** | Automated incremental PR mining + per-instance runtime images; **8,000+ runtime-validated trajectories** | Fine-tuning shows **no saturation** as data grows; 32B reaches **38.0% Verified** (no verifier, single rollout), **47.0%** with test-time scaling |
| **SWE-rebench** ([2505.20411](https://arxiv.org/abs/2505.20411); [Nebius blog](https://nebius.com/blog/posts/introducing-swe-rebench)) | **21,000+ interactive Python tasks** | Fully automated continuous extraction from GitHub; also used as a *contamination-free* benchmark | Shows that some models' SWE-bench Verified scores are inflated by contamination; pins scaffolding to make comparisons fair |
| **Nebius OpenHands trajectories** ([blog](https://nebius.com/blog/posts/openhands-trajectories-with-qwen3-coder-480b)) | **67k trajectories** | Rollout collection with Qwen3-Coder-480B-A35B inside pinned OpenHands v0.54.0 (max 100/500 turns) | Explicitly recommends **rejection fine-tuning (RFT)** on successful trajectories as the high-value, low-infrastructure path vs RL |

**Practical takeaway for a small team:** the cheapest good pipeline is *rejection sampling fine-tuning* (RFT) - roll out your agent on the 129 public dev tasks (plus, if allowed, SWE-smith-style synthetic bugs injected into the four public repos), keep only trajectories that actually make tests pass, and SFT on those. All four scaling papers report the same shape: gains continue with more data, with diminishing returns; the marginal value of *verified* trajectories is high and of *unverified* ones near zero.

### 3.2 Reward functions actually used

| Recipe | Reward | Notes |
|---|---|---|
| **SWE-RL** ([2502.18449](https://arxiv.org/abs/2502.18449)) | **Rule-based similarity between predicted patch and oracle patch**, plus penalties for formatting errors | Deliberately avoids execution: 'execution cost and lack of executable environments' makes execution-based RL hard at scale. Trained on GitHub PR data only, single subtask (bug fixing). Llama3-SWE-RL-70B = **41.0% Verified** |
| **SWE-Gym** | Binary test outcome (resolved or not) from real executions | Plus a separately trained **verifier** over sampled trajectories for inference-time selection |
| **R2E-Gym** | Execution-based binary + **execution-free verifier** model | Key finding: test-based verifiers have *low distinguishability* (many wrong patches pass the generated tests) while execution-free verifiers are *biased toward style*; combining them is what reaches 51% |
| **RFT / SWE-smith** | Implicit: keep only trajectories whose tests pass | Simple, robust, no reward model needed |
| **Nebius/OpenHands RL** ([2508.03501](https://arxiv.org/abs/2508.03501)) | Execution feedback; **RFT first for format/instruction following, then synchronous RL with DAPO** | Pass@1 **35%** (May SWE-rebench split) and **31%** (June split) with an open-weight model, competitive with DeepSeek-V3-0324 and Qwen3-235B-A22B |
| **Practitioner's guide to multi-turn agentic RL** ([2510.01132](https://ar5iv.labs.arxiv.org/html/2510.01132)) | Ablates reward *density* (turn-level vs terminal) | Dense turn-level rewards speed up training but stability depends heavily on the RL algorithm; compares **biased (PPO, GRPO) vs unbiased (RLOO)** policy gradients; studies the optimal **SFT:RL ratio** under a fixed compute budget. Best single reference if you attempt RL |

### 3.3 Headline model results (what a 31B/32B can do)

* **SWE-agent-LM-32B** (SWE-smith, RFT on 5k trajectories): **40.2%** Verified, no verifier.
* **Skywork-SWE-32B**: **38.0%** Verified single-shot -> **47.0%** with test-time scaling.
* **R2E-Gym 32B**: **34.4%** pass@1 -> **51%** with hybrid verifiers.
* **SWE-Gym 32B**: **32.0%** Verified.
* **OpenHands LM 32B**: a fine-tune of **Qwen2.5-Coder-32B-Instruct** released on HF ([model card](https://huggingface.co/OpenHands/openhands-lm-32b-v0.1)); its stated purpose is agent-format competency. It is the standard demonstration that a 32B can be made a competent agent with a few hundred to a few thousand curated trajectories.
* **Kimi-Dev-72B**: **60.4%** Verified agentless / **48.6%** as a SWE-agent after SFT on 5k public trajectories ([2509.23045](https://arxiv.org/abs/2509.23045)) - the open-model ceiling in mid-2025, and a 72B *full* fine-tune.

**Interpretation.** A 31B base that is merely *competent at the agent format*, plus a strong deterministic pipeline, is plausibly worth low-30s% on SWE-bench-Verified-like tasks. The public LB leader is at **0.24**. There is a lot of headroom from scaffolding and selection alone, before any training.

### 3.4 Test-time compute: the cheapest points on the board

* R2E-Gym: 34.4 -> 51 (+16.6 absolute) from verification/selection only.
* Skywork-SWE: 38.0 -> 47.0 (+9.0) from test-time scaling.
* SWE-Search: +23% relative across five models from MCTS.
* CodeMonkeys: **69.8% coverage**, 57.4% resolved, with a selection stage; selection over an ensemble beats the best member.

All four are the *same* mechanism: generate N candidates, then rank/select. None require a better base model. **On a fixed 12 h budget, generation and selection must share the budget explicitly** (section 6).

### 3.5 What is feasible with one 31B 4-bit model and 4xL4 (96 GB)

Hard constraints: base = gemma-4-31b-it-qat-w4a16-ct (~16-17 GB of 4-bit weights); PEFT LoRA adapters are an allowed artifact; eval is **offline**; 12 h for ~120 tasks.

**Inference (the eval path - this must work).**
* A 31B 4-bit model fits on a single 24 GB L4 with room for KV cache; 4 L4s give **up to 4 independent inference replicas**. For latency-tolerant, throughput-bound agent rollouts this usually beats tensor-parallel across 4 cards. UNCERTAIN: no published tokens/s for this exact checkpoint; measure locally.
* Serving stacks usable offline: **vLLM** (paged KV, continuous batching) or **SGLang** (RadixAttention). RadixAttention/prefix caching is a real win here because **129 tasks collapse to 4 repositories**, so the system prompt + repo-map prefix is shared across many calls.
* Budget arithmetic: 12 h x 4 replicas = **48 GPU-hours of decoding**, i.e. ~24 minutes of L4 decode per task if perfectly packed. A 31B 4-bit model on one L4 realistically does on the order of 10-30 output tokens/s unbatched and substantially more batched. UNCERTAIN: exact numbers - benchmark before fixing a step budget.
* Consequence: **cap agent steps in the tens, not hundreds.** SWE-agent's 'succeed fast, fail slowly' finding makes a hard cap score-positive.

**Training (only if affordable; it happens before submission, not inside the 12 h).**
* QLoRA is the only realistic option: ~16-17 GB of weights leaves ~7-8 GB per L4 for activations, gradients and LoRA optimiser state. Practically: LoRA on attention + MLP projections, rank 16-64, bf16 adapters, **gradient checkpointing on**, micro-batch 1, grad-accum to an effective batch of 8-32.
* Long trajectories (8k-32k tokens) are the binding constraint, not parameters. A 32k-token sample will not fit on one 24 GB card with a 31B 4-bit base. Plan on **2-4 L4s with sequence/ZeRO-3 sharding** (DeepSpeed ZeRO-3 + CPU offload, or FSDP), or truncate trajectories aggressively (keep the last K turns plus the decisive observations).
* Throughput estimate: UNCERTAIN, but order-of-magnitude a few hundred to ~1-2k training tokens/s for a 31B QLoRA job on 2-4 L4s. A 5k-trajectory x 8k-token dataset is ~40M tokens = tens to a few hundred GPU-hours per epoch. Budget one or two epochs.
* **Biggest technical risk in the whole plan: nearly every published SWE-agent training result uses full fine-tuning** (SWE-smith, Skywork, Kimi-Dev, R2E all full-FT their 32B/72B). I found **no controlled public study of LoRA-only SFT reaching full-FT parity on SWE-bench Verified at 30B scale.** UNCERTAIN: treat LoRA sufficiency as an experiment on the 129 public dev tasks before betting the submission on it.
* Cheaper substitute for full RL: **RFT first**, then optionally a short **GRPO/DAPO** pass on tasks whose outcome is verifiable in the sandbox. The Nebius result (RFT -> DAPO, 31-35% on SWE-rebench splits) is the closest published analogue.

### 3.6 Recommendation for this competition

1. **Do not start with training.** Build the pipeline, measure baseline resolve rate on the 129 public dev tasks, then spend GPU hours only where a measurement says they help.
2. If training: **RFT on self-generated verified trajectories**, LoRA rank 32-64, 1-2 epochs, evaluate the adapter on the dev split before shipping.
3. Treat the **adapter as a prompt-format converter** (teach the tool-call grammar, the diff format, stop conditions) rather than a knowledge injection. Small models fail these mechanically, and format errors are the cheapest failures to eliminate.
4. Budget for at least one **verifier/selector** - that is where the literature gets its biggest single jump.

---

## 4. Repo-context and retrieval techniques (with special attention to the shipped graphs)

### 4.1 What the harness actually gives you

From [main_data-description.md](../../evidence/competition-pages/main/data-description.md):

* **graphs/\<instance_id\>.json** - serialized NetworkX **directed multigraph**. Nodes are code entities with `id` = fully-qualified Python symbol (e.g. `fastapi.routing._prepare_response_content`), `name`, and `text` = **the full source of that function/method/class at base_commit**. Edges are directed structural relations with `type` (e.g. `calls`) and a parallel-edge `key`.
* **embeddings/\<instance_id\>.npz** - one `float32[256]` vector per graph node id, powering `search_similar_code`.
* Tools: `get_code_neighbors`, `get_code_subgraph`, `search_similar_code`.

This is *already* the artifact most retrieval papers spend weeks building. The whole question is how to use it well. Note the granularity difference: RepoGraph builds a **line-level** def/ref graph, while the shipped graph is a **symbol-level** call graph with bodies attached. That is coarser, but it comes with source text per node, which is better for prompting.

### 4.2 RepoGraph: the plug-in result, and near-zero-cost adoption

[RepoGraph](https://arxiv.org/abs/2410.14684) (ICLR 2025; [code](https://github.com/ozyyshr/RepoGraph)):

* Builds a repository graph with **def nodes** (where a function/class/variable is defined) and **ref nodes** (where it is used); edges encode containment, inheritance and invocation. Nodes are **lines of code** with `line_number` / `file_name` attributes.
* Retrieval = **k-hop ego-graphs** around keyword/issue-relevant seed nodes, flattened into text and injected as context.
* **Result: average relative improvement of 32.8% across four existing SWE-bench systems**, spanning both *agent* frameworks (e.g. SWE-agent) and *procedural/agentless* frameworks. It is a plug-in - no retraining.
* Cost is real: the paper reports procedural plug-ins finishing in ~2-3 hours and agent frameworks taking **up to ~10 hours of inference** per full benchmark run. On a 12-hour budget over ~120 tasks you must therefore bound graph expansion (2 hops, top-k seeds, token cap) rather than expanding liberally.

**How to port it:** compute a k-hop ego-graph (k = 1-2) around the top-N localized symbols and render it as a **flattened, deduplicated symbol list with signatures and short docstrings**, not as file dumps. Cache the parsed graph per repository (4 repos, 129 tasks) so the cost is paid once.

### 4.3 Graph-guided localization agents - the strongest published numbers

* **[LocAgent](https://arxiv.org/abs/2503.09089)** (ACL 2025): parses the codebase into a **directed heterogeneous graph** with node types {file, class, function} and edge types {import, invoke, inherit}; an LLM agent then performs multi-hop search over it. Headline numbers: **92.7% file-level localization accuracy** with a **fine-tuned Qwen2.5-Coder-Instruct-32B**, ~**86% cost reduction** vs SOTA proprietary models, and **+12% issue-resolution Pass@10** downstream. This is the single most important number in this section: a **32B model plus a code graph beats much larger proprietary localization**, which is precisely the regime of this competition.
* **[CodexGraph](https://arxiv.org/abs/2408.03910)**: exposes the code graph as a **graph database** and lets the agent write queries against it, evaluated on CrossCodeEval, SWE-bench and EvoCodeBench. Idea to steal: give the model a small, typed query vocabulary over the graph instead of asking it to free-form walk.
* **[Improving Code Localization with Repository Memory](https://arxiv.org/abs/2510.01003)** (2025): adds *non-parametric memory* built from **commit history and linked issues** - functionality summaries of actively evolving parts of the codebase - and improves LocAgent on SWE-bench Verified and SWE-bench Live. **This maps directly onto the competition**, which ships forward-history-stripped repos: `git log` and `git blame` are available and non-leaking, so 'which files historically change together with this module' is computable offline.

### 4.4 Repo maps and tree-sitter summarization (Aider)

[Aider's repo map](https://aider.chat/docs/repomap.html) is the canonical, battle-tested implementation:

* **tree-sitter** extracts every definition (classes, methods, functions) and the **key lines** of each definition - not full bodies.
* A **graph ranking algorithm** (PageRank-style; [aider's blog post on repo maps](https://aider.chat/2023/10/22/repomap.html)) is computed over a graph whose nodes are **source files** and whose edges are **dependencies between them**.
* The most important parts are selected to fit a **token budget** - the `--map-tokens` switch **defaults to 1k tokens** and expands when the model needs to understand the whole repo.
* The map is *dynamic*: it is re-ranked against the current chat state, so the context stays relevant to the issue.

**Port:** with `text` already attached to every graph node, a repo map is a one-function transform: rank nodes by (graph centrality x query relevance x recency of edits from `git log`), then print signature + docstring + first/last lines under a token cap. Use it as the *stable prefix* of every prompt - it also maximises **prefix-cache hits** in vLLM/SGLang across the 129 tasks (section 6).

### 4.5 BM25 vs dense retrieval for code - and why you want both plus query expansion

* **[CodeRAG-Bench](https://arxiv.org/abs/2406.14497)** (9k tasks, 25M documents, 10 retrievers, 10 LMs): retrieving *high-quality* context helps generation, but **current retrievers often fail to fetch useful context**, especially for **open-domain and repository-level** tasks; gains from retrieval are smallest exactly at repository level. Do not assume the dense path works; measure.
* **[CoIR](https://arxiv.org/abs/2407.02883)**: 10 code datasets, 8 retrieval tasks, 7 domains, evaluating 9 widely used retrievers - and it finds 'significant difficulties in performing code retrieval tasks even with state-of-the-art systems'. Code retrieval is *not* a solved sub-problem you can delegate to `search_similar_code` and forget.
* **[feature-location-benchmark](https://github.com/philippmelikidis/feature-location-benchmark)**: 918 real Python issues across five projects with ground truth from the actual fix commits; compares BM25 (sparse), dense (bge, Qwen3), weighted hybrid, two-stage hierarchical, and **LLM query expansion**. Macro-averaged results at k=10:

  | Method | Recall@10 | MRR@10 |
  |---|---|---|
  | Hierarchical without expansion | 0.698 | 0.562 |
  | Flat hybrid (BM25 + dense) | 0.734 | 0.571 |
  | **Hierarchical + LLM query expansion** | **0.751** | **0.587** |

  Selected findings: **LLM expansion is the real lever, not the two-stage architecture** (without expansion the hierarchical setup falls *behind* plain flat search); the best method beats the no-expansion hierarchical baseline with paired McNemar p < 0.0001 at n = 918. Implementation detail worth copying: expansion is **precomputed once per query with a small local model** (qwen2.5-coder:7b via Ollama) that guesses likely **function, class and file names**, which are then added to the query - so retrieval latency is unchanged.

**Synthesis for this competition.** The strongest defensible retrieval recipe, in order of expected value:

1. **LLM query expansion**: ask the model to propose likely symbol/file names from the issue text (cheap, one short call, biggest measured lever).
2. **Hybrid scoring**: combine the shipped 256-d dense similarity with a **lexical BM25/substring** score over node `text` and node `id` (available via `run_command` + grep if no BM25 tool is provided). Use the dense vectors as one feature, not as the whole ranker. UNCERTAIN: the 256-d embedding model is unspecified - validate its recall on the 129 dev tasks before trusting it.
3. **Graph expansion (1-2 hops)** from the top seeds, using `get_code_neighbors` / `get_code_subgraph`, then rank by centrality/PageRank like Aider.
4. **History memory**: `git log`/`git blame` to add 'files that historically change together' (the Repository-Memory idea), which is free offline.
5. **Repo map prefix** under a fixed token cap, reused across all calls for prefix caching.

Validate the whole retrieval stack as a *localization* metric (file-level and function-level recall@k against the reference patch in the public `tasks.jsonl`, which contains the gold `patch`) before wiring it into the agent. That gives a fast, GPU-light optimisation loop on 129 labelled instances - a luxury most of the cited papers did not have.

---

## 5. Prior Kaggle / Google agent competitions - what hosts rewarded

### 5.1 Does a 'Gemma 3 Developer Agent Competition' exist?

**No evidence found.** Repeated targeted searches for a Kaggle competition named 'Gemma 3 Developer Agent Competition' (and for any Gemma-3-branded Kaggle agent competition) return only:

* the **Gemma 4 Developer Agent Competition itself** ([Kaggle](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/timeline)),
* the **Build with Gemma** hackathon family (below),
* unrelated Gemma-3 Kaggle notebooks/models (e.g. Gemma3+BGE embedding ensembles on Jigsaw).

`UNCERTAIN:` absence of evidence is not proof of absence - Kaggle occasionally removes/renames community competitions and some pages are JS-rendered and unindexed. But on the available evidence, **this competition has no direct Gemma-3 predecessor to learn a leaderboard shape from**, and the closest analogues are the Konwinski Prize (SWE-agent, Kaggle), the Build with Gemma hackathons (Gemma-branded, judged), and the AIMO progress prizes (hidden-task, offline, wall-clock GPU budget).

### 5.2 Build with Gemma series

* **Build with Gemma: JustBuild** ([overview](https://www.kaggle.com/competitions/build-with-gemma-justbuild/overview), meta description literally 'One day.') - a **one-day build hackathon**, not a hidden-test benchmark. Public writeups include [GemmaVision](https://www.kaggle.com/competitions/build-with-gemma-justbuild/writeups/gemmavision), [Expansion Scout](https://www.kaggle.com/competitions/build-with-gemma-justbuild/writeups/expansion-scout-a-business-growth-consultant-that), and [Gist Language Learning](https://www.kaggle.com/competitions/build-with-gemma-justbuild/writeups/gist-language-learning).
* **Build With Gemma: Triage In Light Speed** ([overview](https://www.kaggle.com/competitions/build-with-gemma-triage-in-light-speed/overview/evaluation)) - a themed build event around triage; same judged/hackathon format.
* Dozens of **regional/community editions** exist and are indexed: GDG U-N-N, Kolkata, Callao, Bengaluru AI Sprint, etc. (e.g. [Bengaluru writeup](https://www.kaggle.com/competitions/build-with-gemma-bengaluru-ai-sprint/writeups/gemma-sme-growth-and-advisory-agent)).

**What these reward (and therefore what the Gemma-4 host culture likely values):** a *working, demoable agent* that solves a real problem, clear use of Gemma-specific capabilities (function calling, structured output, on-device/offline operation), a public write-up, and open assets. They are judged on impact and craft, not on a PASS/FAIL metric. Kaggle's pages are JS-rendered, so leaderboard tables and numeric rubrics were not extractable by fetch; `UNCERTAIN:` exact scoring weights.

**Transfer:** the $35k **paper track** of this competition is the descendant of this culture. The paper should read like a JustBuild write-up of an engineering system: reproducible, offline, with ablations, plus the honest negative results.

### 5.3 Konwinski Prize (Kaggle, 2025) - the closest true prior to this competition

The [$1M Konwinski Prize](https://www.kaggle.com/competitions/konwinski-prize) required an agent that resolves real GitHub issues, evaluated on a **contamination-free SWE-bench-style set collected after the submission deadline**, with **open-weight models only and no external API calls, run on limited local compute**. 616 teams entered Round 1 (closed July 2025). Sources: the [competition knowledge summary](https://github.com/Galaxy-Dawn/claude-scholar/blob/main/skills/kaggle-learner/references/knowledge/nlp/konwinski-prize-2025.md) and the [public 2nd-place write-up](https://www.kaggle.com/competitions/konwinski-prize/writeups/camaro-public-2nd-place-solution).

| Rank | Score | Distinguishing technique |
|---|---|---|
| 1st (Eduardo Rocha de Andrade) | **7.5%** | Prompt engineering + automated **Fail-to-Pass test generation** + patch validation + conservative submission |
| 2nd (camaro) | ~6-7% | Public 2nd place |
| 4th | ~5-6% | **Select -> Patch -> Verify -> Test -> Choose**; mandatory F2P testing |
| 5th | ~5% | Regex **traceback analysis** to focus the patch |
| 6th | **0.8%** | Select-Patch-Verify-Choose with LLM self-verification only - **no objective tests** |

Scoring used repeated human/LLM 'Yes' judgments: `(yes_votes^2) * 5.0` minus an **exponential patch-length penalty** `exp(len(patch)/10) - 1`, with a large penalty for invalid patches or zero Yes votes.

**Common themes across top solutions:** conservative submission (skip rather than be wrong), **multi-attempt verification with consensus**, minimal patches, and - decisively - **automatic fail-to-pass test generation** for objective validation. Every top-5 team generated tests; the one team that did not collapsed to 0.8%.

**CRITICAL TRANSFER CAVEAT.** Konwinski's scoring *punished wrong patches and rewarded skipping*. This competition's score is a plain `resolved / total` percentage with **no penalty for a wrong patch** (per [main_Evaluation.md](../../evidence/competition-pages/main/Evaluation.md)). So the 'conservative skip' half of the Konwinski lesson **inverts** here: always emit a patch. What does transfer: (a) objective test generation beats LLM self-verification, (b) multi-sample consensus verification, (c) minimal, targeted patches - here not for a length penalty, but because **minimal patches are far less likely to break PASS_TO_PASS**, (d) traceback/regex analysis to focus attention.

### 5.4 AI Mathematical Olympiad (AIMO) progress prizes

Format (from the [HuggingFace write-up of the winning solution](https://huggingface.co/blog/winning-aimo-progress-prize)): two sets of **50 hidden problems** (public/private LB), each submission allocated **one P100 or 2xT4 and up to 9 hours** to solve all 50 - i.e. ~10 minutes of GPU per problem, **offline**, with a fixed notebook budget. The AIMO grand prize is $5M for an IMO gold-medal-level model; the progress prizes are milestone competitions.

* **1st Progress Prize winner**: [NuminaMath 7B TIR](https://huggingface.co/AI-MO/NuminaMath-7B-TIR), solving **29/50** private problems. Winning technique: **SC-TIR** = self-consistency + **tool-integrated reasoning** (the 7B model writes Python, executes it, and answers are aggregated by majority vote across samples).
* **Progress Prize 3** has public solution write-ups (e.g. [3rd place solution](https://www.kaggle.com/competitions/ai-mathematical-olympiad-progress-prize-3/writeups/3rd-place-solution-for-the-aimo3-competition)); AIMO2 2nd place is open-sourced at [imagination-research/aimo2](https://github.com/imagination-research/aimo2). `UNCERTAIN:` exact winning scores for AIMO 2 and 3 were not extracted in this pass.

**Transfer:** AIMO is the best available model for *how Kaggle budgets compute for hidden-task agentic evaluation*, and its winning trick - **sample many chains, execute code, vote** - is the same selection mechanism that dominates the SWE-agent literature (sections 2.5, 3.4). It also shows a 7B model plus tools and self-consistency beating much larger models, which is encouraging for a 31B.

### 5.5 Other Google/Kaggle priors worth knowing

* **Google Tunix Hack - Train a model to show its work** (Kaggle): a Google-sponsored competition about *training a model to expose reasoning*, reported with a ~USD 100k prize pool ([summary](https://competehub.dev/en/competitions/kagglegoogle-tunix-hackathon), [Chinese-language coverage](https://blog.csdn.net/jilrvrtrc/article/details/154963700)). The relevance is cultural: Google's Kaggle programme explicitly funds *post-training and reasoning-trace* work, which is exactly the $35k paper lane here.
* A community dataset, **'Gemma 4 TFD Agentic Trajectories & Benchmark'** ([Kaggle dataset](https://www.kaggle.com/datasets/rajrajak99/gemma-4-tfd-agentic-trajectories)), appears to exist for this competition. `UNCERTAIN:` not inspected; check it before generating trajectories from scratch - if it contains verified Gemma-4 agent trajectories it may be a free SFT corpus.
* A third-party walkthrough of this exact competition exists: [Gemma 4 Developer Agent: Learning to Fix a Codebase, One Verified Patch at a Time](https://pilkwangkim.github.io/posts/Gemma-4-Developer-Agent-From-Issue-to-Verified-Patch/). It recommends starting from **mini-SWE-agent** ([docs](https://mini-swe-agent.com/latest/), [GitHub](https://github.com/SWE-agent/mini-swe-agent)) - a ~100-line, single-file SWE agent that matches much larger scaffolds on SWE-bench - and the official [evaluation wheelhouse dataset](https://www.kaggle.com/datasets/metric/gemma-4-developer-agent-wheelhouse/data).

### 5.6 What the Kaggle/Google record suggests the host rewards

1. **Reproducibility and offline execution** are first-class (Konwinski banned external APIs; this competition bans internet at eval).
2. **Evidence over vibes**: every competition analysed here rewarded *objective verification* (F2P tests, code execution, self-consistency voting).
3. **A published, interpretable system** earns the paper prize even without a top LB rank.
4. **Novelty of method** is what write-ups are graded on; a pure score-chasing submission with no ablation story is a weaker paper.

**Implication:** split the effort deliberately - one track optimising LB (deterministic pipeline + selection), one track producing the paper artifact (graph-native Agentless with clean ablations on the 129 public tasks).

---

## 6. Throughput engineering for 12 h x ~120 tasks on 4xL4, offline

> **Read the competition's own `HARNESS_README.md` first.** The data description says it documents the `swegemma` / `adk-submission` / `adk-eval-core` libraries, the **two-container sandbox lifecycle**, tool-call signatures, and **context compaction**. It is the authoritative source for the mechanics below; this section is the scheduling/engineering layer on top of it. (`HARNESS_README.md` is not present in the local `evidence/` extract, so it has not been read here - flag: someone must open it.)

### 6.1 The arithmetic

`12 h = 43,200 s`. `120 tasks` -> **360 s (6 min) of wall clock per task on average, including sandbox setup, excluding patch validation.**

If N tasks run concurrently, the per-task wall clock can be `N x 360 s` as long as the whole fleet is busy:

| Concurrency | Sequential waves | Wall clock available per task |
|---|---|---|
| 1 | 120 | 6 min |
| 4 | 30 | 24 min |
| 8 | 15 | 48 min |
| 16 | 7.5 | 96 min |

**The whole game is staying concurrent.** A single task that hangs for 40 minutes and blocks a worker costs 6 other tasks. Every timeout in the system exists to protect the schedule, not the task.

### 6.2 GPU arithmetic (so you can size the step budget)

NVIDIA L4 (vendor datasheet figures): **24 GB GDDR6, ~300 GB/s memory bandwidth, ~72 W, PCIe Gen4**. Four of them = 96 GB and ~1.2 TB/s aggregate.

* A 31B 4-bit checkpoint is ~**16-17 GB**, so it fits on one L4 with 7-8 GB left for KV cache. **One replica per L4 is the natural deployment; prefer 4 replicas over 4-way tensor parallelism**, because agent rollouts are throughput-bound and latency-tolerant.
## Appendix A. Source index

**Benchmarks and protocol**: [SWE-bench (2310.06770)](https://arxiv.org/abs/2310.06770) | [Introducing SWE-bench Verified (OpenAI)](https://openai.com/index/introducing-swe-bench-verified/) | official leaderboard [swebench.com](https://www.swebench.com/)

**Scaffolds**: [SWE-agent (2405.15793)](https://arxiv.org/abs/2405.15793) / [site](https://swe-agent.com/latest/background/) / [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) | [OpenHands (2407.16741)](https://arxiv.org/abs/2407.16741) and the [Software Agent SDK (2511.03690)](https://arxiv.org/abs/2511.03690) | [AutoCodeRover (2404.05427)](https://arxiv.org/abs/2404.05427) | [Agentless (2407.01489)](https://arxiv.org/abs/2407.01489) / [Demystifying (ACM)](https://dl.acm.org/doi/full/10.1145/3715754) | [CodeR (2406.01304)](https://arxiv.org/abs/2406.01304) | [SWE-Search (2410.20285)](https://arxiv.org/abs/2410.20285) | [CodeMonkeys (2501.14723)](https://arxiv.org/html/2501.14723v2)

**Training**: [SWE-RL (2502.18449)](https://arxiv.org/abs/2502.18449) | [SWE-Gym (2412.21139)](https://arxiv.org/abs/2412.21139) | [R2E-Gym (2504.07164)](https://arxiv.org/abs/2504.07164) | [SWE-smith (2504.21798)](https://arxiv.org/abs/2504.21798) | [Skywork-SWE (2506.19290)](https://arxiv.org/abs/2506.19290) | [SWE-rebench (2505.20411)](https://arxiv.org/abs/2505.20411) + [Nebius blog](https://nebius.com/blog/posts/introducing-swe-rebench) | [Nebius OpenHands 67k trajectories](https://nebius.com/blog/posts/openhands-trajectories-with-qwen3-coder-480b) | [RL for long-context multi-turn SWE agents, RFT+DAPO (2508.03501)](https://arxiv.org/abs/2508.03501) | [Practitioner's guide to multi-turn agentic RL (2510.01132)](https://ar5iv.labs.arxiv.org/html/2510.01132) | [OpenHands LM 32B model card](https://huggingface.co/OpenHands/openhands-lm-32b-v0.1) | [Kimi-Dev (2509.23045)](https://arxiv.org/abs/2509.23045) | [SWT-Bench (2406.12952)](https://arxiv.org/abs/2406.12952)

**Repo context / retrieval**: [RepoGraph (2410.14684)](https://arxiv.org/abs/2410.14684) | [LocAgent (2503.09089)](https://arxiv.org/abs/2503.09089) | [CodexGraph (2408.03910)](https://arxiv.org/abs/2408.03910) | [Repository Memory (2510.01003)](https://arxiv.org/abs/2510.01003) | [Aider repo map](https://aider.chat/docs/repomap.html) + [blog](https://aider.chat/2023/10/22/repomap.html) | [CoIR (2407.02883)](https://arxiv.org/abs/2407.02883) | [CodeRAG-Bench (2406.14497)](https://arxiv.org/abs/2406.14497) | [feature-location-benchmark](https://github.com/philippmelikidis/feature-location-benchmark)

**Competitions**: [Gemma 4 Developer Agent (Kaggle)](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/timeline) | [third-party walkthrough](https://pilkwangkim.github.io/posts/Gemma-4-Developer-Agent-From-Issue-to-Verified-Patch/) | [Build with Gemma: JustBuild](https://www.kaggle.com/competitions/build-with-gemma-justbuild/overview) | [Triage In Light Speed](https://www.kaggle.com/competitions/build-with-gemma-triage-in-light-speed/overview/evaluation) | [Konwinski Prize](https://www.kaggle.com/competitions/konwinski-prize) + [knowledge summary](https://github.com/Galaxy-Dawn/claude-scholar/blob/main/skills/kaggle-learner/references/knowledge/nlp/konwinski-prize-2025.md) + [2nd-place write-up](https://www.kaggle.com/competitions/konwinski-prize/writeups/camaro-public-2nd-place-solution) | [NuminaMath AIMO-1 write-up](https://huggingface.co/blog/winning-aimo-progress-prize) | [Gemma 4 TFD Agentic Trajectories dataset](https://www.kaggle.com/datasets/rajrajak99/gemma-4-tfd-agentic-trajectories)

**Serving**: [vLLM automatic prefix caching](https://docs.vllm.ai/en/latest/features/automatic_prefix_caching.html) | [SGLang server args (RadixAttention)](https://docs.sglang.io/backend/server_args.html)

## Appendix B. Open questions / not verified

1. **`HARNESS_README.md` was not read** - it is the authoritative source for the two-container sandbox lifecycle, `submit_patch` semantics, context compaction, and the local CLI. Everything in section 6 is a plan, not a verified description of the harness.
2. **Exact inference throughput of `gemma-4-31b-it-qat-w4a16-ct` on an L4 is unmeasured.** The section 6.2 numbers are first-principles memory-bandwidth estimates.
3. **LoRA-only sufficiency at 31B for SWE tasks is unverified** (section 3.5). Every strong published result used full fine-tuning. This is the single largest technical risk in a training-based plan.
4. **The 256-d node embeddings are unidentified** - no model card, no reported retrieval quality. Validate recall@k on the 129 public tasks before relying on `search_similar_code`.
5. **No 'Gemma 3 Developer Agent Competition' was found** (section 5.1); absence of evidence, not proof.
6. **Frontier-model SWE-bench Verified scores were not re-verified** against the live leaderboard in this pass.
7. **`eval_config.yaml` schema** (per-task time limits) was referenced by the evaluation page but not inspected.
8. **AIMO 2/3 winning scores** and the exact Build with Gemma rubrics were not extracted (Kaggle pages are JS-rendered).
9. A few search hits pointed at 2026-dated papers (e.g. graph/localization and RL-for-agents work) that were **not** opened; they may contain newer SOTA numbers.

## Appendix C. Next actions implied by this review (priority order)

1. Read `HARNESS_README.md` and `HARNESS`-adjacent code; confirm `submit_patch` semantics, `git diff HEAD` behaviour for untracked files, context compaction triggers, and how per-task time limits are declared.
2. Build the **measurement harness** on the 129 public tasks: (a) localization recall@k of the shipped graph + embeddings vs BM25 vs hybrid + LLM query expansion, (b) end-to-end resolve rate of a trivial baseline (single-shot diff) and of a 2-stage localize->repair pipeline.
3. Implement the **deterministic Agentless-style pipeline** with forced submission and per-task deadlines (sections 2.4, 6.4), then add candidate sampling + selection.
4. Only then consider **RFT/LoRA** (section 3.6), and only if the measurement harness shows the bottleneck is model capability rather than scaffolding.
5. In parallel, draft the paper artifact around **graph-native Agentless** (section 1.6) using the same instrumentation table.

*End of document. Written incrementally; section 1-2 first, then 3, 4, 5, 6 and appendices.*


---

# ERRATA (added 12 Oct 2026, after the literature deep-dive)

**Do not read this document without these corrections.** Full detail in [Related-Work.md](Related-Work.md) §10.

1. **"SWE-Dev (2507.23361)" is wrong** — 2507.23361 is *SWE-Exp*. SWE-Dev = **arXiv 2506.07636**.
2. **The contamination citation "2510.08996" is wrong** — that paper is *Saving SWE-Bench* (query-realism mutation). Contamination canon: **2505.23419, 2505.20411, 2506.12286, 2512.10218, 2603.21454**.
3. **CodePlan is arXiv 2309.12499**, not 2403.18624 (which is PrimeVul).
4. **SWE-bench Verified was retired by OpenAI on 2026-02-23** as "increasingly contaminated"; their audit found ≥59.4% of the inspected failing subset had flawed tests. §1.1's framing is superseded.
5. **LoRA parity claim superseded** — see 2610.00890 (GSPO, rank-32 LoRA, +4.7–20.0 pp) and 2609.17848. But LoRA still **fails on procedural multi-step tasks** (2607.21612: full-FT effective rank 761–1026), so the adapter should be framed as a **format conditioner**.
6. **LocAgent "92.7%"** quoted in §4.3 is Acc@5 with Claude-3.5. Honest open-model numbers: **75.91 Acc@1 / 92.70 Acc@5 (32B)**; 70.80 / 88.32 (7B).
7. **"SWE-Play" is real** — arXiv 2512.12216, and it is the best data-efficiency lever found (704 trajectories beating 3.3k–5.0k).
8. **The "~47% open ceiling without TTS" is out of date** — 62.2% (SWE-HERO-32B), 49.5% (SERA-32B, SFT-only), 69.7% (Orchard).
9. **§1.6's proposed paper contribution ("graph-native Agentless") is now falsifiable before running** — localisation is a gate, not a gradient ([2603.29067](https://arxiv.org/abs/2603.29067)). The paper has been re-aimed at **evidence packaging + budget allocation** ([Related-Work.md](Related-Work.md) §9.2).
10. **Query *expansion* helps; query *rewriting* hurts** (CORE-Bench: 20.3 → 17.2 for every model). §4.5 elides this distinction.
11. **RepoGraph nodes are lines, not symbols** — "port RepoGraph" is the wrong framing; re-derive the def/ref relation *inside* each shipped node.
12. **The public LB denominator is measured, not inferred: exactly 58 tasks**, with display truncation `floor(k/58·100)/100`.

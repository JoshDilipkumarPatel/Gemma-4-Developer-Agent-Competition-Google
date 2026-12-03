# Computational Goal and Experiment Plan
## Google · The Gemma 4 Developer Agent Competition (Kaggle 149921)

Companion to [Gemma4-Developer-Agent-Deep-Research.md](../competition/Gemma4-Developer-Agent-Deep-Research.md), [priorart.md](../literature/priorart.md), [gemma4.md](../model/gemma4.md), [harness.md](../harness/harness.md).
Written 12 Oct 2026. **Execution assumption: all development runs on Kaggle notebooks (L4x4, 96 GB, offline) — compute availability is taken as given.**

---

> ### ⚠ Revision 2 — 12 Oct 2026 (read first)
> The literature pass ([Related-Work.md](../literature/Related-Work.md)) **relocated the objective** and invalidated two assumptions in this document:
> 1. **Localisation is a GATE, not a gradient** ([2603.29067](https://arxiv.org/abs/2603.29067)). Baseline file-hit is already 65–85% and oracle localisation lifts SOTA only ~6–14 pp. §2.1's "recall@10 ≥ 78%" is **demoted to a gate check**.
> 2. **The objective is evidence packaging into a 32K window** (wrapper choice is worth **+14–15 pp** and is unstudied for 4-bit models) plus **tool/edit format discipline** (our checkpoint has a documented, 2.5× quantisation-amplified tool-name hallucination failure).
>
> Sections **§2.1**, **§5** and **§7** are superseded by the **Revision 2** block at the end of this document. §6's phase order survives but is re-prioritised.

## 1. The problem, stated formally

The competition is not a model-quality contest. It is a **sequential decision problem under a hard wall-clock budget with an unobservable reward oracle.** Writing it down precisely is what makes the goal computable.

**Given**
- A **frozen** base model `B = gemma-4-31b-it-qat-w4a16-ct` (31B, int4 W4A16, compressed-tensors). Every agent and subagent must use it.
- A **policy** `π` drawn from the admissible set `Π`: the ADK YAML config (system prompts, skills, declared tool subset, sub-agent topology, sampling/thinking parameters) plus optional PEFT LoRA adapters. Nothing else — tools, models and callbacks are closed.
- A task stream `D = {1..N}`, `N ≈ 120` hidden tasks (≈58 public), processed **strictly sequentially**.
- For task `i`: a repository snapshot at `base_commit`, a natural-language issue, and a tool sandbox. The agent emits a diff `p_i` (or `NO_PATCH`).
- A per-task wall time `t_i` that **includes sandbox setup** and **excludes patch validation**.
- A global budget `T = 12 h = 43{,}200 s`.

**Constraint**
~~~
sum_{i=1..N} t_i  <=  T          (hard; historically an overrun errors the entire submission)
t_i  >=  t_setup                 (offline pip install + baseline commit, per task)
~~~

**Reward**
~~~
r_i = 1  if patch p_i passes validation (all FAIL_TO_PASS flip, all PASS_TO_PASS hold), else 0
R(pi) = (1/N) * sum_i r_i
~~~

**Objective**
~~~
pi*  =  argmax_{pi in Pi}  E[ R(pi) ]      subject to   sum_i t_i <= T
~~~

### 1.1 Why this is genuinely hard (and where the headroom is)

Four structural properties make it a real optimisation problem rather than "call a better model":

1. **Sequential + hard budget = an allocation problem.** Time spent on task `i` is time unavailable to tasks `j > i`. The agent must decide *online*, per task, when to stop and submit — under uncertainty about whether more work will convert a failure into a pass. This is an **anytime / deadline-constrained** control problem, and it is almost unstudied in the public SWE-agent literature ([lit_testtime_control.md](../literature/lit_testtime_control.md)).
2. **The reward oracle is hidden.** The gold `test_patch` is never visible at scoring time, so classical spectrum-based fault localisation degenerates. Verification must be **proxied** (regression oracle + execution-free critics + self-consistency).
3. **Patch generation is stochastic.** Repetition and selection help — but every extra sample consumes budget that another task could have used. Sampling depth is therefore a *global* allocation decision, not a per-task one.
4. **Score granularity is 1/58.** Public LB is an integer count of resolved tasks over 58. That means small effects are real (one task = 0.017) but noisy — the experimental design must be paired, and effect sizes must be ≥2 tasks before they are believed.

### 1.2 The three coupled sub-problems

| # | Sub-problem | Decision | Measurable proxy metric |
|---|---|---|---|
| **L** | **Localisation / context selection** | Choose evidence set `E_i` (files, symbols, snippets) within a token budget | recall@k of the gold-patch-touched file / function, on the 129 public tasks |
| **P** | **Repair** | Generate candidate patches `p_i^{(1..m)}` maximising pass probability per second | pass rate per candidate; `py_compile` + focused-pytest survival |
| **A** | **Allocation** | For each task: how many samples, how many tool calls, when to stop and submit | tasks resolved at fixed total wall clock; `get_status()` budget burn |

They are coupled: better localisation makes each repair cheaper, which frees budget for more samples; better allocation changes the optimal sample count.

**This decomposition is the computational goal.** Everything below is an instantiation of it.

---

## 2. The computational goal (one sentence, then the scorecard)

> **Maximise the number of hidden tasks resolved by a frozen 31B int4 Gemma 4 agent, under a hard 12-hour sequential wall-clock budget, using only declarative configuration plus optional LoRA adapters — by jointly optimising graph-native localisation, candidate repair, and per-task budget allocation.**

### 2.1 Measurable targets

| Level | Metric | Baseline (to be measured) | Target | Stretch |
|---|---|---|---|---|
| **L** | recall@5 / recall@10 of gold-touched file, 129 public tasks | first-grep 30% top-1 [REPORTED]; grep+BM25 61% / 74% [REPORTED] | **≥78% @10** with graph + LLM query expansion | ≥85% (LocAgent-class, 92.7% reported) |
| **P** | resolve rate per candidate patch on public dev tasks | single-shot, no scaffold: ~0.08–0.12 LB [REPORTED anchors] | **≥0.18** | ≥0.24 |
| **A** | tasks attempted within 12 h | unknown; several teams time out | **all ~120 attempted** | all attempted *and* ≥2 samples on high-promise tasks |
| **End-to-end** | public LB tasks resolved (n/58) | ~5–7 today | **≥10 (bronze)** | **≥12–14 (gold/leader)** |

### 2.2 Where the targets sit in the field

Exact cumulative distribution of the 2,503-team public leaderboard (task counts recovered with `ceil(score x 58)`):

| Tasks (of 58) | LB | Teams at | Cumulative | Top % |
|---|---|---|---|---|
| 14 | 0.24 | 2 | 2 | 0.08% |
| 13 | 0.22 | 4 | 6 | 0.24% |
| **12** | **0.20** | 20 | **26** | **1.04%** |
| **11** | **0.18** | 99 | **125** | **4.99%** |
| **10** | **0.17** | 174 | **299** | **11.95%** |
| 9 | 0.15 | 277 | 576 | 23.0% |
| 8 | 0.13 | 339 | 915 | 36.6% |
| 7 | 0.12 | 378 | 1293 | 51.7% |
| 6 | 0.10 | 341 | 1634 | 65.3% |
| 5 | 0.08 | 266 | 1900 | 75.9% |
| 4 | 0.06 | 165 | 2065 | 82.5% |
| 3 | 0.05 | 146 | 2211 | 88.3% |
| 2 | 0.03 | 94 | 2305 | 92.1% |
| 1 | 0.01 | 52 | 2357 | 94.2% |
| 0 | 0.00 | 146 | 2503 | 100% |

The medal boundaries are therefore **not** arbitrary: top 10% = **10 tasks (bronze)**, top 5% = **11 tasks (silver)**, top 0.6% = **12 tasks (gold)**. The median team resolves **6 of 58**.

**Read this before spending compute:** moving from 6 → 10 tasks (median → bronze) means lifting resolve rate from 10% to 17% — a **7-point gain**, comfortably inside what test-time selection alone has produced in the literature (R2E-Gym +16.6 points). Moving 12 → 14 is a different regime and probably requires the adapter path.

### 2.3 Scope boundaries (what is explicitly *not* the goal)

- **Not** a model-quality race. Two independent competitors measured that frontier teachers barely beat Gemma 4 31B inside this harness. Optimising for "a smarter model" is measuring the wrong variable.
- **Not** 256K context. The serving window is 32,768 tokens; design for 32–64K working context with deliberate compaction.
- **Not** full fine-tuning. LoRA/QLoRA only, and the adapter path is *unproven on the scorer* — a secondary target, never the primary plan.
- **Not** a leaderboard-only chase. The paper track ($35k, ~194 teams, non-archival) rewards the *same* work if instrumented properly.

---

## 3. Why this framing is the right one — the evidence

| Evidence | Source | Consequence |
|---|---|---|
| Open 32B models score **32–51%** on SWE-bench Verified; the leader here is at **0.24** | [priorart.md](../literature/priorart.md) §1.5, §3.3 | Large headroom from scaffolding + selection, not from the base model |
| R2E-Gym: **34.4% → 51%** from verifiers alone; Skywork-SWE 38% → 47% from test-time scaling; SWE-Search **+23% relative** from MCTS | [priorart.md](../literature/priorart.md) §3.4 | Inference-time selection is the cheapest large gain |
| RepoGraph is a **plug-in** worth **+32.8% relative** across four systems, no retraining | [priorart.md](../literature/priorart.md) §4.2 | The shipped graph is the highest-value free asset — *if* it is repaired |
| **140 of 142** `search_similar_code` calls returned nothing; embeddings near-collapsed (cos 0.78–0.90); **129/256 graph files arrive 0-byte**; no `async` nodes | [harness.md](../harness/harness.md) §5.1, [main_data-description](../../evidence/competition-pages/main/data-description.md) | The advertised retrieval advantage is unrealised — this *is* the opportunity |
| Frontier teachers barely beat Gemma 4 31B in-harness | forum 747168, 746250 | The bottleneck is harness + budget + localisation |
| Baseline agent repeats a command up to **69×**; prompt rules stop binding when a run degrades; capping calls beat prompt wording | forum 745774 | Allocation/stopping rules are a first-class lever |
| Konwinski Prize (closest prior): winner scored **7.5%**; the team relying on LLM self-verification collapsed to 0.8% | [priorart.md](../literature/priorart.md) §5.3 | Objective verification > LLM vibes; and our metric **has no penalty for wrong patches**, so always submit |

**Synthesis:** the winning configuration is a **budget-aware, graph-native Agentless pipeline with inference-time selection** — and it should be built and measured *before* any training run.

---

## 4. Execution environment: Kaggle notebooks (taken as given)

Per instruction, compute is not treated as a constraint. The relevant facts for planning:

| Resource | Spec | Use |
|---|---|---|
| Kaggle L4x4 notebook | 4× L4, 96 GB HBM total, **internet disabled**, 720 min max runtime | vLLM serving + agent rollouts + local eval |
| Kaggle T4x2 / P100 | cannot run the int4 W4A16 checkpoint at all | unusable for inference |
| Free TPU v5e-8 | KerasHub/JAX LoRA training path | adapter training (see [lit_smallmodel_posttrain.md](../literature/lit_smallmodel_posttrain.md)) |
| GPU quota | L4x4 bills at **2×** the T4 rate | schedule long runs deliberately |
| Wall-clock per session | 720 min | fits a full 129-task local eval pass at ~5 min/task **only if** run alongside the model server; expect multi-session |

**Serving notes for our runs:** the checkpoint is ~19.8 GB in VRAM; KV for the 10 global layers is ~40 KB/token BF16 (20 KB fp8). **Prefer multiple independent replicas over 4-way tensor parallelism** for a throughput-bound agent workload, and enable **prefix caching** — the 129 public tasks collapse to only **4 repositories**, so system-prompt + repo-map prefixes are heavily shared.

**Non-negotiables carried from [harness.md](../harness/harness.md):**
1. Fingerprint the wheelhouse (`filename size sha256`) with every measurement — behaviour changed between builds without version bumps.
2. Repair the 0-byte graph/embedding siblings before any local run; tools silently disable below 100 bytes.
3. Delete `/tmp/swegemma_sp_cache_v8/` whenever the wheel set changes.
4. Local eval via `swegemma eval --sandbox docker`; the CLI does **not** read `eval_config.yaml`.
5. Validate the bundle locally (`compile_submission()`, 3 GiB cap, extension allow-list) before spending a daily submission.

---

## 5. Related work → method ranking

*(Integrated from the five literature deep-dives — see §5.1–§5.6 below and [lit_rl_training.md](../literature/lit_rl_training.md), [lit_code_graphs.md](../literature/lit_code_graphs.md), [lit_testtime_control.md](../literature/lit_testtime_control.md), [lit_smallmodel_posttrain.md](../literature/lit_smallmodel_posttrain.md), [lit_failures_benchmarks.md](../literature/lit_failures_benchmarks.md).)*

---

## 6. Experiment plan

### 6.1 Phase 0 — Instrumentation (blocks everything)

**Deliverable:** a reproducible local grader + a measurement harness.

- Repair data: copy readable siblings over the 129 empty graph + 129 empty embedding files; assert every file >100 bytes.
- Build the honest grader: `swegemma eval --sandbox docker`, current wheelhouse, **gold-patch control run** to establish the true ceiling (expect <129 usable tasks), excluding tasks whose gold patch fails locally and the 4 tasks that resolve with an **empty** patch (`requests_7309/7315/7427`, `rich_3468`).
- Instrument per-task: resolved (bool), tool calls, wall time, prompt tokens, patch size, `py_compile` status, whether the gold-touched file was in the evidence set.
- **Success gate:** gold-patch control reproduces the known ~43/129 local ceiling and the excluded-task list is stable across two runs.

### 6.2 Phase 1 — Measure the baseline (no training)

- Single-shot baseline: issue → patch, bounded steps. Record resolve rate and the L/P/A metrics.
- **Localisation benchmark (the L sub-problem):** on all usable public tasks, compare recall@5/@10 for: (a) first identifier grep, (b) grep+BM25 fusion, (c) shipped graph + embeddings as-is, (d) **repaired graph** (add import + containment edges, recover async nodes, re-embed with a known model), (e) + LLM query expansion. This is also a paper-grade ablation.
- **Success gate:** a localisation configuration that beats 74% recall@10, and a documented measurement of how broken the shipped graph really is.

### 6.3 Phase 2 — The pipeline (L → P → A)

- Implement the Agentless-style pipeline: localise → narrow → repair (bounded ReAct) → verify → forced `submit_patch()`.
- **Allocation policy:** hard per-task deadline + step cap + forced submit on expiry; two-phase schedule — broad pass at **≤5.5 min/task** on all tasks, then a depth pass on high-promise tasks.

> **CORRECTED (found by [KAGGLE-NOTEBOOK-SPEC.md](KAGGLE-NOTEBOOK-SPEC.md) §1.2).** An earlier draft said "broad pass at ~8–12 min on all tasks". At N≈120 that is **12–24 hours — double or triple the hard cap**. `max_time_minutes × N_expected ≤ 720` with margin, so **≤5.5 min/task**. The local grader must run under the *same* cap or its estimates do not transfer to the scorer.
- **Success gate:** all ~120 tasks attempted, ≥2 tasks better than the single-shot baseline, 12 h not exceeded (measured, with margin).

### 6.4 Phase 3 — Selection and verification

- Sample `m` candidate patches; rank by (i) `py_compile` survival, (ii) focused-pytest survival, (iii) execution-free critic / self-consistency vote.
- Sweep `m ∈ {1, 2, 4, 8}` against budget to find the **saturation point** — this is the empirical answer to §1.1(3).
- **Success gate:** measurable gain from selection at fixed total wall clock; a resolved-vs-samples curve.

### 6.5 Phase 4 — LoRA adapter (only after 1–3 are measured)

- RFT on self-generated verified trajectories; rank ≤16 (vLLM #50059 determinism trap), masked loss on tool-error turns; 1–2 epochs.
- **Canary before shipping:** prove the adapter changes logits on the scorer's server config and is deterministic across two restarts at temp 0.
- **Success gate:** adapter beats the no-adapter bundle on a scored run, or it is not shipped.

### 6.6 Phase 5 — Paper artifact

Instrument everything from Phase 1 onward so the ablations are free: the repaired-graph study, the budget-allocation policy, and the selection saturation curve are the three paper-grade contributions.

---

## 7. Statistics: how to avoid fooling ourselves

Public split = **58 tasks**, 1 task = 0.0172, and identical reruns have differed by **2 tasks** [REPORTED]. Therefore:

- Use **paired** comparisons on the same task set; report **McNemar** for binary resolve outcomes (or a paired bootstrap over tasks).
- Treat any delta **< 2 tasks** as unmeasured. Pre-register the decision rule: *adopt only if it gains ≥2 tasks on the paired public set.*
- Randomise or fix seeds; run the same config twice when a change is within 2 tasks.
- Keep a permanent hold-out of public tasks never used for prompt tuning.
- Report intervals, not point estimates. With n=58 and p≈0.2, the 95% CI half-width is roughly ±0.10 — which is why **aggregate LB points are not evidence** and paired task-level flips are.

*(Full power analysis integrated from [lit_failures_benchmarks.md](../literature/lit_failures_benchmarks.md).)*

---

## 8. Schedule to the deadlines

| Deadline | Date | Days | Milestone |
|---|---|---|---|
| **Paper track** | 12 Nov 2026 | +31 | Writeup submitted (draft ≠ submitted) |
| **Entry / team merger** | 25 Nov 2026 | +44 | Rules accepted, team locked, identity verified |
| **Final submission** | 2 Dec 2026 | +51 | 2 final submissions selected |

Working plan:
- **Days 1–5:** Phase 0 + Phase 1 (instrumentation, baseline, localisation benchmark). No submissions spent.
- **Days 6–15:** Phase 2 + Phase 3; start spending the 1/day submission allowance deliberately (~10 runs).
- **Days 16–25:** Phase 4 (adapter, canary-gated); continue paired A/B submissions.
- **Days 26–31:** freeze experiments; write and **submit** the paper.
- **Days 32–51:** two final submission slots, chosen from measured paired results; hold a validated no-adapter fallback.

---

## 9. Risks specific to this plan

| Risk | Mitigation |
|---|---|
| LoRA-only SFT does not reach full-FT parity at 31B — **no public controlled study exists** | Treat as an experiment, not an assumption; the pipeline must already win without it |
| Adapter silently no-ops on the scorer | Logit canary + determinism test; no-adapter fallback bundle |
| Local CV does not track LB (observed anti-correlation: CV 0.316 → LB 0.03) | Use paired per-task flips, not CV aggregates; keep a hold-out |
| Wheelhouse mutation invalidates measurements | Fingerprint every run; re-verify after any wheelhouse change |
| Selection saturates early, eating budget for nothing | Sweep `m` and measure; the saturation point is the deliverable |
| 12 h overrun errors the submission | Conservative `max_time_minutes` + `max_tool_calls`; measure margin |


---

# Revision 2 — revised goal, priorities, and statistics

*(Supersedes §2.1, §5 and §7 above. Sources: [Related-Work.md](../literature/Related-Work.md), and the five [lit_*.md](../literature/lit_code_graphs.md) deep-dives.)*

## R2.1 Revised measurable targets

| Sub-problem | v1 target | **v2 target** | Why changed |
|---|---|---|---|
| **L** Localisation | recall@10 ≥ 78% *(was the headline)* | **Gate only**: gold-touched file in the evidence set ≥85% of tasks | Oracle localisation lifts SOTA only +6–14 pp; baseline is already 65–85%. Localisation is necessary, not differentiating. |
| **E** Evidence packaging | not identified | **Primary target**: ≥+2 tasks from ordering/compression at a *fixed* localisation output | Wrapper choice worth **+14–15 pp** on full-precision models; unstudied at 4-bit / 32K |
| **F** Format discipline | not identified | **Primary target**: out-of-list tool names → ~0; empty-patch rate ↓; tool-call validity ↑ | Quantisation amplifies Gemma-4-31B tool-name hallucination **2.5×** while the aggregate score looks lossless (2607.27275) |
| **P** Repair quality | resolve rate | resolve rate **conditional on reaching the correct function** | 60–69% of capable-model failures reach *and edit* the right function and still fail (Coherence Collapse, 2603.24631) |
| **A** Allocation | attempt all tasks | attempt all tasks **and** ≥2 samples on high-promise tasks within budget | k ≈ 4–8 is the whole sampling allowance; 10× per-task cost = 10 displaced tasks |

## R2.2 Revised method ranking (by expected gain ÷ cost)

| Rank | Intervention | Expected gain | Cost | Evidence |
|---|---|---|---|---|
| 1 | **Tool-protocol hardening**: pre-dispatch tool validator (name-in-enum + schema), "do not invent tool names / do not ask, act", one call per turn | +3–10 | ~1 day, 0 GPU | 2607.27275, 2610.04429, 2609.25373 |
| 2 | **Evidence packaging**: ordering (query at top *and* bottom), structural compaction, ≤50% window occupancy | +5–15 | 1–2 days, 0 GPU | 2603.29067, 2307.03172, 2602.16069 |
| 3 | **Repaired symbol graph**: containment + import/inherit + async-as-edge-types; LSP on demand | +11.8–14 file Acc@5 | 2–3 days, 0 GPU | 2605.16352, 2609.31176 |
| 4 | **Lexical seed → structural expansion → RRF** (expansion, never paraphrasing) | +10.95 → +14.60 stacked | 1–2 days, 0 GPU | 2503.09089, 2606.11864 |
| 5 | **Test-time selection** at k = 4–8 with hybrid verifiers | +5–15, capped by ~50% selection discount | budget-bound | 2501.14723, 2504.07164 |
| 6 | **Two-stage trajectory SFT** (execution-free → execution-verified), SRFT/PAFT masking | +2–8 with LoRA | 14–36 GPU-h | 2601.20789, 2604.01496, 2605.10674, 2604.03113 |
| 7 | **RL (GSPO, rank-32 LoRA) with regression-gated reward + monitors** | +3–5 on top of SFT | 40–60 GPU-h (group 8) | 2610.00890, 2606.26300 |
| — | **Do not**: build on the shipped 256-d embeddings; predict >2 pp gains from query *rewriting*; ship rank-32 all-layer adapters on this int4 base | — | — | vLLM #50059, CORE-Bench |

## R2.3 Revised statistics (§7 superseded)

The measured field makes LB-delta reasoning invalid:

| Claim | Value |
|---|---|
| Leader Wilson 95% CI at 14/58 | **[0.150, 0.365]** (21.6 pp wide) |
| Exact McNemar power at n=58, 20% discordance | **0.26** |
| Minimum detectable net difference, 58 tasks | **6 discordant pairs = 10 pp** |
| P(correct ordering), true gap 0 / 2 / 5 pp | **45.7% / 55.8% / 70.7%** |
| Unpaired n/arm for 80% power at a 6-pp gap | **859** |

**Mandated design — paired × repeated × graded:**

- MDE = √(7.849 · 2 · 0.25 / (k · n)). n = 129 dev tasks: k=4 → **8.7 pp**, k=8 → **6.2 pp**, k=16 → **4.4 pp**.
- Build a **1,000-task synthetic dev set** (bug injection into the 4 public repos, test-verified only): k=4 → **3.1 pp**, k=8 → 2.2 pp. **This is now a Phase-0 deliverable**, not an optional extra.
- **Winner's curse**: best-of-M inflates the score **+5.8 pp (M=20)** and **+8.2 pp (M=100)**. Use **5-fold held-out splits by repo *and* issue age**, Holm correction, and report the **median**, not the max.
- Report a **run ledger / rollout card** (failed, errored and skipped runs included) — 0 of 50 audited repos do this (2605.12131).

## R2.4 Revised phase order

| Phase | What | Gate |
|---|---|---|
| **0** | Instrumentation + **synthetic dev set** + honest grader | Gold-patch control reproduces the known ~43/129 ceiling |
| **1a** | **Format discipline** (tool validator, prompt protocol) | Out-of-list tool names → ~0 on 129 tasks |
| **1b** | **Evidence-packaging ablation** at *fixed* localisation output | ≥+2 tasks on the paired dev set |
| **2** | Repaired graph + lexical→structural retrieval | Localisation gate ≥85%; report the negative result on shipped embeddings |
| **3** | Anytime allocation policy (broad pass → depth pass) | All ~120 attempted, 12 h with margin, measured displaced-task cost |
| **4** | Selection at k = 4–8 with hybrid verifiers | Resolved-vs-k saturation curve |
| **5** | SFT (SRFT/PAFT masking), then optional GSPO | Adapter clears the logit canary **and** beats no-adapter on a scored run |
| **6** | Paper | Packaging study + allocation policy + graph repair + negative results |

**Phases 1a and 1b are nearly free and target the two largest measured effects.** Nothing in Phases 0–2 requires training, and Phase 3 is the identified research gap.

## R2.5 What would falsify this plan

1. If the **evidence-packaging effect** is ~0 on our dev set, the paper thesis collapses — pivot to the allocation policy alone.
2. If the **localisation gate** is already >90% with plain grep+BM25, drop Phase 2 entirely.
3. If adapters remain non-deterministic on the scorer, the entire training track is dead — ship the no-adapter bundle.

## R2.6 Companion artifacts

| Artifact | Purpose |
|---|---|
| [KAGGLE-NOTEBOOK-SPEC.md](KAGGLE-NOTEBOOK-SPEC.md) | Executable notebook inventory NB0–NB10, session/resume strategy for the 720-min cap, quota arithmetic, caching plan, pre-flight checklist |
| [paper/PAPER-DRAFT.md](../paper/PAPER-DRAFT.md) | Paper-track Writeup skeleton (~2,700 words, limit 3,000) with pre-registered analysis and placeholder results |
| [paper/REFERENCES.md](../paper/REFERENCES.md) | 174 ID-verified references + BibTeX appendix + audit of 11 mis-citations found in our own documents |
| [Related-Work.md](../literature/Related-Work.md) | Integrated related work, the four findings that relocated the goal, contradictions, and the revised thesis |

**Quota reality (from the notebook spec):** ~30 quota-hours/week ÷ the 2× L4x4 multiplier = **15 L4x4 wall-hours/week = ~1.25 sessions/week**. The spec mandates a quota-calibration probe (NB0b) before committing to the schedule, and the TPU-vs-GPU pooled-quota question is flagged as the largest quota risk.

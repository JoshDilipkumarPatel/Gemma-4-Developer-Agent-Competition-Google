
# Theme 4 — Making a ≤32B model good at agentic coding: post-training, distillation, tool use

### Deeper evidence sweep for Kaggle *Google – The Gemma 4 Developer Agent Competition* (149921)

> **Scope.** Complements [priorart.md](priorart.md) §3. It does **not** restate SWE-bench protocol, SWE-agent/OpenHands/Agentless, SWE-Gym/SWE-smith/R2E-Gym/Skywork-SWE v1 numbers, RepoGraph/LocAgent, or the Kaggle priors. It starts where that survey stopped: the **2026** distillation / PEFT / quantisation / long-context-training literature, including several papers published after that pass that **contradict** it.
>
> **Verified.** Every arXiv ID below was fetched from `https://arxiv.org/abs/<id>` and the abstract read directly, unless the row says otherwise. Model-card and blog numbers are tagged `[MODEL CARD]` / `[VENDOR]` / `[UNCERTAIN]`.
>
> **Pinned facts used throughout** (from [gemma4.md](../model/gemma4.md), not re-derived here): base = `google/gemma-4-31B-it-qat-w4a16-ct`, dense 31B, 60 layers, int4 W4A16 g32 `pack-quantized` compressed-tensors, 23.27 GB on disk / ~19.8 GB in vLLM, 256K native context, **serving window 32768**, vLLM recipe uses `tool_call_parser='gemma4'`, `reasoning_parser='gemma4'`, `dtype=bfloat16`, `max_model_len=32768`. Gemma 4 31B reports **Tau2 = 76.9 %**, LiveCodeBench v6 = 80.0 %, MRCR-v2 8-needle @128k = 66.4 % ([Gemma 4 model card](https://huggingface.co/google/gemma-4-31B/raw/main/README.md), [arXiv 2607.02770](https://arxiv.org/abs/2607.02770)).

---

## 0. The three answers, up front

**Q1 — Best evidence-based recipe to lift a 31B int4-QAT model's SWE resolve rate on L4×4 + free TPU v5e-8, offline.**

Rank-ordered, with the number that justifies each:

| # | Intervention | Measured basis | Delta expected here |
|---|---|---|---|
| 1 | **Fix the tool-call protocol surface first** — Gemma-specific parser, schema-validated calls, an explicit *"do not invent tool names / do not ask, act"* policy line, and a repair turn on tool-name hallucination | +13.5 to +23.5 official BFCL points from **one added policy line** ([2610.04429](https://arxiv.org/abs/2610.04429)); Gemma-4-31B's dominant 4-bit failure is tool-name hallucination amplified ×2.5 by INT4 and **exactly removable by a targeted error-repair prompt** ([2607.27275](https://arxiv.org/abs/2607.27275)) | **+3–10 pts**, cheapest points on the board |
| 2 | **Bound the working context; add a learned/native compaction tool** | Compaction-trained agents: **+9.2 abs SWE-bench Verified** with a 16K window that never overflows ([2610.02163](https://arxiv.org/abs/2610.02163)); CAT/SWE-Compressor **57.6 %** on SWE-bench Verified ([2512.22087](https://arxiv.org/abs/2512.22087)); under a hard 32K limit, latent-observation compression beats full text **21.1 % vs 11.1 %** ([2609.31430](https://arxiv.org/abs/2609.31430)); successful agentic trajectories are almost always **<20–30k tokens** and longer contexts *correlate with failure* ([2602.16069](https://arxiv.org/abs/2602.16069)) | **+5–15 pts** |
| 3 | **Two-stage trajectory SFT: large execution-free corpus → small execution-verified corpus** | SWE-HERO-32B **62.2 %** SWE-bench Verified / 57.7 % without execution, from 300k execution-free + 13.2k execution-based teacher trajectories ([2604.01496](https://arxiv.org/abs/2604.01496)) | **large if full-FT; small-to-moderate with LoRA** (see #4) |
| 4 | **LoRA SFT on *your own verified* rollouts, with step-level loss masking** | SERA-32B **24.4 % → 49.5 %** Verified, SFT-only, 200k synthetic trajectories, 40 GPU-days, **32 K context, 3 epochs, LR 1e-5** ([2601.20789](https://arxiv.org/abs/2601.20789), [model card](https://huggingface.co/allenai/SERA-32B/raw/main/README.md)); SRFT **+3.7** vs RFT **+2.4** over base by masking loss on erroneous steps while keeping them in context ([2605.10674](https://arxiv.org/abs/2605.10674)) | **+2–8 pts with LoRA**, capped by serve-time rank limit (#5) |
| 5 | **Respect the LoRA container limit**: rank 8–16, partial layer coverage, deterministic adapters | rank-32 all-layer LoRA on this exact int4/compressed-tensors family gives **weak, non-reproducible** outputs; rank-8 last-8-layer is deterministic ([vLLM #50059](https://github.com/vllm-project/vllm/issues/50059)) — documented in [gemma4.md](../model/gemma4.md) §5 | **risk control, not a gain** |
| 6 | **Test-time selection over N candidates** | R2E 34.4→**51 %** (+16.6) ([2504.07164](https://arxiv.org/abs/2504.07164)); SWE-World 55.0→**68.2 %** with Docker-free TTS (+13.2) ([2602.03419](https://arxiv.org/abs/2602.03419)); Orchard **+3.3** from value-model reranking ([2605.15040](https://arxiv.org/abs/2605.15040)); Skywork-SWE 38.0→47.0 (+9.0) ([2506.19290](https://arxiv.org/abs/2506.19290)) | **+5–15 pts** but eats the 12 h budget |
| 7 | RL *after* SFT (GRPO/FC-SWE/DAPO) | Orchard SFT→RL (blog: 64.3→67.5) `[UNCERTAIN]`; SWE-World Docker-free 52.0→55.0 (**+3.0**); FC-SWE 38.9→41.7 (**+2.8**); Orchard RPR-RL to **69.7 %** on a 35B backbone ([2605.15040](https://arxiv.org/abs/2605.15040)) | **+3–5 pts**, expensive |
| 8 | Do **not** convert the QAT checkpoint to AWQ/GGUF/RTN | naive Q4_0 re-containerisation of the QAT lattice loses 8.8 pts top-1 on 31B (87.91 % vs **96.67 %**) `[VENDOR]` ([Unsloth QAT analysis](https://unsloth.ai/docs/models/gemma-4/qat)) | −5–10 pts if you do |

Net: a defensible target for a **LoRA-only, no-full-FT** submission is **low-to-mid 40s %** on a SWE-bench-Verified-like private set, of which roughly half comes from harness/context/selection work and half from SFT. The public LB leader at 0.24 is *not* evidence the ceiling is 24 % — it is evidence almost nobody has done items 1–3 properly.

**Q2 — Does distillation from a frontier teacher help when the STUDENT is constrained by the same harness? Partly, and it is *not* proportional to teacher strength.**

1. **Teacher strength buys ~3 points, not a frontier gap.** SERA-32B with a **357B** teacher (GLM-4.6) = **49.5 % ± 1.9**; SERA-32B-GA with a **110B** teacher (GLM-4.5-Air) = **46.6 % ± 0.7** ([model card](https://huggingface.co/allenai/SERA-32B/raw/main/README.md)). A 3.2× parameter increase in the teacher ⇒ **+2.9 points**.
2. **Standalone teacher score is a bad selection criterion.** *Terminal-Lego*: "while Claude Opus 4.6 achieves higher scores on Terminal-Bench 2.0, students fine-tuned on trajectories from **DeepSeek-V3.2, a lower-scoring agent**, exhibit significantly stronger generalization… 15.3k trajectories → Qwen3-32B **24.3 %** on Terminal-Bench 2.0, rivaling SOTA established with **over 30× the data**" ([2606.03461](https://arxiv.org/abs/2606.03461)). Their mechanism is *Environment-Grounded Supervision*: trajectories that visibly expose inspect→act→verify behaviour teach better than higher-scoring but harness-opaque ones.
3. **The gain from distillation is largest when the student is *not yet an agent*, and small when it already is.** SERA's +25.1 points is measured from **Qwen3-32B base at 24.4 %** — a non-agentic base. Gemma 4 31B-IT already scores **Tau2 76.9 %** ([model card](https://huggingface.co/google/gemma-4-31B/raw/main/README.md)) and ships native function calling. `[INFERENCE — not a measured claim]`
4. **Access beats cloning.** SWE-Protégé post-trains **Qwen2.5-Coder-7B** to **42.4 % Pass@1** Verified (+25.4 over prior SLM SOTA) by teaching it to *selectively call an expert* — **~4 expert calls/task, 11 % of tokens** — rather than by cloning that expert ([2602.22124](https://arxiv.org/abs/2602.22124)). Since the competition harness is closed you cannot implement #4 as-is, but the lesson transfers: distillation mainly transfers **decision procedure**, and a closed harness caps how much procedure is transferable.

So: distillation helps here chiefly as **format/protocol/decision-policy conditioning**, worth single-digit absolute points, and *not* as knowledge transfer. If you must choose between (a) a bigger teacher and (b) more environment-grounded trajectories from a mid-tier teacher, choose (b) — that is the measured direction.

**Q3 — SFT vs RL vs inference-time compute, realistic gains for a 31B on SWE-bench-style tasks.**

Holding *your* constraints (LoRA-only, ~120 tasks, 12 h):

| Method | Best measured delta at 30–32B | Where it comes from | Realistic here |
|---|---|---|---|
| **SFT on verified trajectories** | +25.1 abs (SERA-32B 24.4→49.5, full FT, 200k traj, 40 GPU-days); +45.8 (SWE-World, Qwen2.5-Coder-32B 6.2→52.0 Docker-free SFT); +19 max (SWE-Gym) | behaviour cloning of the *whole* agent loop | **+2–8** (LoRA + rank cap + base already agentic) |
| **RL on top of SFT** | +3.0 (SWE-World 52.0→55.0); +2.8 (FC-SWE GRPO 38.9→41.7); Orchard to 69.7 % with rubric process rewards | sparse verifiable reward, hard credit assignment | **+0–4**; needs a verifier and refactors the 12 h budget |
| **Multi-turn preference opt. (DPO/KTO)** | EntroPO 30B = **1st on SWE-bench Lite, 4th on Verified** among open-weight, "surpassed only by models with >10× more parameters" ([2509.12434](https://arxiv.org/abs/2509.12434)) | restores output *diversity* so TTS works | **conditionally large, but only with TTS attached** |
| **Inference-time compute / selection** | **+16.6** (R2E 34.4→51); **+13.2** (SWE-World 55.0→68.2); +9.0 (Skywork); +3.3 (Orchard rerank) | N samples + verifier/voting | **+5–15**, bounded by 12 h wall clock |

Ranking for this competition: **inference-time selection ≥ harness+context engineering > SFT > RL.** That is also the cost ranking, which is fortunate: the cheapest things are the biggest.

---

## 1. Distillation from larger teachers for code agents

### 1.1 The 2026 headline results (all measured, all primary-source)

| System | Base | Teacher | Method | SWE-bench Verified | Notes |
|---|---|---|---|---|---|
| **SWE-HERO-32B** | Qwen2.5-Coder-32B-Instruct | Qwen3-Coder-480B | 2-stage SFT: 300k execution-free (150k tasks) → 13.2k execution-based | **62.2 %** (57.7 % without execution) | SWE-bench Multilingual 44.1 / 42.2 %; teacher-only frontier reference MiniMax-M2.5 = 69.5 % ([2604.01496](https://arxiv.org/abs/2604.01496)) |
| **SERA-32B** | Qwen3-32B (base 24.4 %) | GLM-4.6 (357B) | SFT only, 200k SVG trajectories, 3 epochs, LR 1e-5, seq 32768 | **49.5 % ± 1.9** | 40 GPU-days ≈ 2,000 USD; **26× cheaper than RL, 57× cheaper than prior synthetic-data methods** ([2601.20789](https://arxiv.org/abs/2601.20789)) |
| **SERA-8B** | Qwen3-8B | GLM-4.6 | same | **31.7 % ± 0.9** | Beats SkyRL-8B 9.4 and Nex-N1-8B 20.3; *below* SWE-smith's 32.6 |
| **Orchard-SWE** | Qwen3.5-35B-A3B | MiniMax-M2.5 + Qwen3.5-397B | credit-assignment SFT (107k traj) + RL: BAR, on-policy distillation, rubric process reward, historical-experience distillation | **69.7 % with RPR-RL; 73.0 % with value-model reranking** | Open-source SOTA at that scale ([2605.15040](https://arxiv.org/abs/2605.15040)). A secondary blog reported 64.3 % SFT → 67.5 % SFT+RL for an earlier 30B-A3B-Thinking run `[UNCERTAIN]` |
| **SWE-World** | Qwen2.5-Coder-32B | — (learned surrogate env) | Docker-free SFT then RL then TTS | **6.2 → 52.0 (SFT) → 55.0 (RL) → 68.2 (TTS)** | No containers needed for training ([2602.03419](https://arxiv.org/abs/2602.03419)) |
| **DAgger-style** | 4B / 8B students | teacher labels on turn-interpolated rollouts | DAgger | **27.3 % (4B)**, **29.8 % (8B)** | +3.9 / +3.6 over strongest post-training baseline; 8B within 5 pts of 32B agents ([2605.12913](https://arxiv.org/abs/2605.12913)) |
| **FC-SWE** | Qwen3.5-4B + SWE-agent | — | failure-conditioned GRPO | **41.7 % Resolved@1**, 52.8 % @2, 70.7 % @11 | vs GRPO 38.9 / 48.5 ([2610.07898](https://arxiv.org/abs/2610.07898)) |
| **EntroPO 30B** | 30B class | — | entropy-enhanced multi-turn DPO/KTO | **1st SWE-bench Lite, 4th Verified** among open-weight | "surpassed only by models with over 10× more parameters (>350B)" ([2509.12434](https://arxiv.org/abs/2509.12434)) |

**Read this table the right way.** The two data points that matter most for a LoRA-only, 32 K, offline submission are SERA-32B (SFT-only, 40 GPU-days, exactly 32 K context, 3 epochs) and SWE-HERO (the two-stage curriculum with a *huge* cheap execution-free stage). Both say the same thing: **volume of coherent trajectories beats sophistication of the objective.**

### 1.2 The execution-free stage is the new, cheap SFT superpower

SWE-HERO's mechanics are worth copying precisely ([2604.01496](https://arxiv.org/abs/2604.01496)):

* Stage 1 trajectory generation **deprives the teacher of a runtime**: "the agent is restricted to codebase exploration and source file modification without the capacity for code execution."
* Consequence: "these execution-free trajectories contain **40 % fewer tokens** than their execution-backed counterparts" and span **10–30 turns** vs 20–60 for the execution-backed ones.
* Filtering (this is the whole trick):
  1. rule-based parser discards any trajectory that attempted prohibited code execution;
  2. discard trajectories exceeding the step limit or producing **null code changes**;
  3. **discard trajectories that modify any file present in the test patch** (anti-shortcut);
  4. discard trajectories that do not produce **exactly one tool call per turn**;
  5. discard trajectories with **≥3 erroring `str_replace_editor` invocations**.
* Yield: ~1M+ raw → 600k filtered → **2 per task → 300k trajectories over 150k task instances**; then 13.2k execution-backed trajectories, for which "we do **not** exclude trajectories based on whether the associated tasks were successfully resolved."

That last sentence is the key departure from vanilla RFT. It is corroborated by three independent 2026 papers (§1.3).

### 1.3 Rejection sampling: what to keep, what to throw away

The 2024–25 default (RFT: keep only resolved trajectories) is now **strictly dominated** in published ablations:

* **SRFT — Step Rejection Fine-Tuning** ([2605.10674](https://arxiv.org/abs/2605.10674), JetBrains): a critic LLM scores each *step*; erroneous steps get **loss masked but stay in the context window**. "RFT improves the resolution rate by **2.4 %** by excluding unresolved trajectories, SRFT improves it by **3.7 %** … reaching the total resolution rate of **32.2 %**." More than 150 % of the RFT gain, from the trajectories RFT throws away.
* **Orchard credit-assignment SFT** ([2605.15040](https://arxiv.org/abs/2605.15040)): "the SFT recipe learns from **productive segments** of unresolved trajectories instead of discarding them."
* **SWE-HERO stage 2** keeps unresolved trajectories entirely ([2604.01496](https://arxiv.org/abs/2604.01496)).
* **EEF — Exploring Expert Failures** ([2504.13145](https://arxiv.org/abs/2504.13145)): mines *beneficial actions* out of failed expert trajectories, excludes harmful ones; WebShop win rate **62 %** vs RFT 53.6 % and GPT-4 35.6 %; first method >0.81 on WebShop and >81 on SciWorld.
* **Learning From Failure / NAT** ([2402.11651](https://arxiv.org/abs/2402.11651), NAACL 2025): simply prefixing/suffixing a success-or-failure marker improves agent tuning on math reasoning, multi-hop QA and strategic QA. First work to argue negative trajectories carry signal.
* **HSL — Hindsight Supervised Learning** ([2607.04235](https://arxiv.org/abs/2607.04235)): an auxiliary LLM relabels each completed trajectory with *all* the goals it actually achieved; adds **irrelevant-action masking** and **sample reweighting**. On ALFWorld it beats baselines trained on the full dataset while using **one quarter** of the ground-truth demonstrations. Improves both SFT and DPO, with larger gains on long-horizon tasks.

**Contradiction to flag.** [2504.13145](https://arxiv.org/abs/2504.13145) and [2402.11651](https://arxiv.org/abs/2402.11651) warn that *bad* failure data contaminates training — EEF "meticulously exclud[es] potentially harmful actions." SRFT handles this by masking rather than deleting. **The safe composite is SRFT's rule: keep the step in context, zero its loss.**

### 1.4 Step-level vs turn-level vs token-level: the 2026 objective zoo

| Method | Objective | Headline |
|---|---|---|
| **SOPD** ([2608.16333](https://arxiv.org/abs/2608.16333)) | step-level on-policy distillation; teacher responds *conditioned on the student trajectory*, over a complete step rather than a token | **+13.4 points** average success over vanilla OPD on ALFWorld; reduces to SFT at one limit, approximates OPD at the other |
| **OPD-as-RL-prep** ([2609.28145](https://arxiv.org/abs/2609.28145)) | on-policy distillation before RL | Students initialised with OPD beat direct-RL and SFT→RL. Reverse-KL OPD is better *before* RL; **forward-KL OPD overtakes it after**. **Student rollouts beat teacher rollouts** under both objectives |
| **Decoupling KL and trajectories** ([2605.16826](https://arxiv.org/abs/2605.16826)) | shows off-policy/on-policy distillation implicitly couple *prefix source* and *KL direction*; four valid objectives; forward KL ⇒ SFT-style CE with teacher soft targets, reverse KL ⇒ policy-gradient with dense log-ratio reward | KL mixing + entropy-gated length curriculum: **+3.6** Avg@k and **up to +5.8** Pass@k, **~3× shorter** responses |
| **DAgger** ([2605.12913](https://arxiv.org/abs/2605.12913)) | turn-level interpolation between student and teacher policies, teacher labels every visited state | +3.9 pts at 4B, +3.6 at 8B over the strongest post-training baseline; mitigates covariate shift explicitly |
| **ActObs** ([2609.20715](https://arxiv.org/abs/2609.20715)) | also supervise the **observation** tokens already present in the trajectory | After SFT the methods look equal; **after GRPO** they diverge. Qwen3-8B: **+3.4 pp at pass@16**; Qwen3-4B: **+4.2 pp pass@1** on out-of-domain aider-polyglot. "Action-only training leaves a large residual observation gradient and **degrades environment prediction below the base model**" |

**Actionable synthesis.** If you do one training stage, make it **SFT with SRFT-style step masking** (cheapest, largest evidence base at exactly our scale). If you do two, make the second **forward-KL on-policy distillation on student-generated prefixes** ([2609.28145](https://arxiv.org/abs/2609.28145): student rollouts > teacher rollouts; forward-KL wins when RL follows). If you attempt RL, initialise from OPD ([2609.28145](https://arxiv.org/abs/2609.28145)) and use ActObs-style joint observation supervision ([2609.20715](https://arxiv.org/abs/2609.20715)).

### 1.5 DPO / KTO on trajectories

* **EntroPO** ([2509.12434](https://arxiv.org/abs/2509.12434)) is the strongest evidence that preference optimisation is *not* dominated by SFT here. Its thesis: standard DPO/KTO **reduce output diversity**, which destroys the value of test-time scaling; EntroPO augments the preference objective to **preserve policy entropy** and generalises it to multi-turn tool use. Validated on models up to 106B; a 30B model with EntroPO ranks **1st on SWE-bench Lite and 4th on SWE-bench Verified** among open-weight models.
* **Critical-State RL** ([2609.24985](https://arxiv.org/abs/2609.24985)) answers a different question: *which turn* should get the preference/RL gradient. On BFCL v4, for missing-function tasks the diagnostic selects the response *after* the tool becomes available and gains **~14 pp**; for missing-argument tasks it selects the response *before* the argument is supplied. "Training the alternatives leaves performance flat or worse." This is the cleanest published statement that **turn selection matters more than objective choice**.
* Practical read for a closed 9-tool harness: build preference pairs from **your own** success-vs-failure rollouts on the *same* task (on-policy), pair them at the *decision turn* flagged by a diagnostic, and keep an explicit entropy term if you intend to do test-time selection.

---

## 2. Agentic tool-use and function-calling post-training for small models

### 2.1 Tool calling is a small-model problem

* **FunctionGemma** `[MODEL CARD]`: Google's *own* post-trained function-calling model is **270 M parameters**, built on Gemma 3 270M, "with the same research and technology used to create the Gemini models… trained specifically for function calling… uses a **different chat format**" than Gemma 3, and is "intended to be fine-tuned for your specific function-calling task, including multi-turn use cases" ([model card](https://huggingface.co/onnx-community/functiongemma-270m-it-ONNX-GQA/raw/main/README.md), [announcement](https://blog.google/innovation-and-ai/technology/developers-tools/functiongemma/)).
* **Scaling evidence for the recipe**: [2609.25373](https://arxiv.org/abs/2609.25373) extends FunctionGemma 270M with ~9,500 schema-validated conversations over 15 device-control categories, fine-tuned with **TRL SFT under completion-only loss**. End-to-end accuracy **29.3 % (base) → 76.5 %**; Google's own Mobile-Actions specialist 90.3 % on its own distribution but only 17.2 % on the extended one; the joint model gets 76.5 % / 82.3 %. **~9.5k examples and a completion-only loss is the standard recipe for tool-call SFT.**
* Consequence for us: do not treat "the model can't call tools" as a capability that requires 30B-scale RL. It is a **format-and-schema problem**, solvable with a few thousand masked SFT examples.

### 2.2 The two harness-side confounds that dominate measured tool-use scores

Both are *directly* relevant to a 9-tool closed harness with a Gemma-specific parser.

1. **The scorer may not measure the decision you think.** [2610.04429](https://arxiv.org/abs/2610.04429) shows BFCL multi-turn builds two of four categories around an *ask* turn whose gold trajectory is empty and which the scorer never inspects: "asking earns nothing, guessing costs nothing on that turn, and asking twice loses the item." On 223 control pairs, **adding one line telling GPT-5.4 not to ask raises its official score by 13.5–23.5 points on the should-ask categories while its decision accuracy shows no detectable change**; the opposite line, telling **gemma-4-31B-it** to ask first, improves its decision by 4.5 points and earns **zero** official score. **Prompt framing moves the reported tool-use score far more than the underlying decision quality does.**
2. **The serving stack can fabricate 0 % fidelity.** [2609.26693](https://arxiv.org/abs/2609.26693): in Ollama the `tools=` request is gated per model by a static template flag; some models return calls as text, some return native `tool_calls`, and **Phi-3 and Gemma-3 are rejected before inference**. "Turn-pooled versus per-instance estimates differ by up to about **55 points**." Constrained decoding removes parse failures but **can induce non-termination**. Their conclusion is a checklist treating serving behaviour as part of the evaluation protocol. For us: the vLLM `tool_call_parser='gemma4'` path must be validated end-to-end on *every* tool the agent is allowed to call, before any training result is trusted.

### 2.3 RL for tool use, and where it actually helps

* **FLARE** ([2609.23808](https://arxiv.org/abs/2609.23808)): a lightweight Generative Reward Model provides step-level risk feedback; as an **active scaffold** at inference it intercepts high-risk steps for localised re-execution (**FLARE N=1 beats Global Rollout N=5 with 5× fewer tokens**), and as a training signal it gives **+19.13 % relative SFT gain** from process-aware data curation and **+9.19 % RL**.
* **Worth-noting negative**: [2609.24985](https://arxiv.org/abs/2609.24985) reports that reward variation alone "can reflect downstream randomness rather than differences between the current actions" — i.e. naive turn-level credit assignment in multi-turn tool use is **measurably misleading**. Diagnose before you allocate gradient.

---

## 3. Data curation and masking strategies

### 3.1 The masking ablation, consolidated

This is the single most under-exploited lever in the priorart document and it is now well-ablated:

| Convention | Where used | Evidence |
|---|---|---|
| **Assistant/action tokens only** (mask observations) | the 2024–25 default; AgentTuning, most Hermes-style tool data | [2609.20715](https://arxiv.org/abs/2609.20715) shows this **"degrades environment prediction below the base model"** and leaves a large residual observation gradient |
| **Completion-only loss** (prompt masked, completion trained) | TRL `completion_only_loss`; used by [2609.25373](https://arxiv.org/abs/2609.25373) for FunctionGemma | 29.3 % → 76.5 % on mobile function calling |
| **+ observation supervision (ActObs)** | [2609.20715](https://arxiv.org/abs/2609.20715) | equal after SFT, **+3.4 pp pass@16** after GRPO at 8B; +4.2 pp pass@1 OOD at 4B; keeps entropy during RL and requires less policy movement |
| **Mask loss on erroneous steps, keep them in context (SRFT)** | [2605.10674](https://arxiv.org/abs/2605.10674) | +3.7 vs RFT's +2.4; 32.2 % total on SWE-bench Verified |
| **Irrelevant-action masking + sample reweighting** | [2607.04235](https://arxiv.org/abs/2607.04235) | matches full-data baselines with **¼** of ground-truth demos on ALFWorld |
| **Full-sequence masking + token-level preservation signal + edit-difficulty curriculum** | [2604.03113](https://arxiv.org/abs/2604.03113) **PAFT** | pass@1 **up to +65.6 %** over standard SFT and average edit distance **−32.6 %**; on Defects4J with DeepSeek-Coder-6.7B, pass@1 5.9 → **10.1 %**, median edit distance 61 → 42, without inference-time search or reranking |
| **Balanced (success+failure marker) prefixes** | [2402.11651](https://arxiv.org/abs/2402.11651) | large gains from negative trajectories when quality-controlled |

**PAFT is the most under-appreciated paper in this theme for our problem.** It says: the *preservation* signal — which tokens must not change — is separately learnable and yields both higher pass@1 and smaller diffs. Smaller diffs are exactly what PASS_TO_PASS wants (priorart §1.2: "a patch that changes a public signature or a shared helper can satisfy FAIL_TO_PASS and still fail the instance").

### 3.2 Concrete masking recipe for this competition

Given a Gemma 4 chat template and a trajectory `S, a1, o1, a2, o2, …, aT, oT`:

1. **Loss on:** every assistant token — reasoning/thinking block, tool-call arguments, injected `submit_patch` content.
2. **Loss on:** observation tokens **only for the first training pass** if you intend subsequent RL; otherwise start from ActObs and ablate. ActObs's own result is that the benefit appears *after* GRPO, so if you skip RL, plain completion-only loss is the safer default. `[INFERENCE]`
3. **Loss zeroed, context kept:** any step a critic marks erroneous (SRFT), any fail-to-fail or spurious tool call, and all "productive segments" of unresolved trajectories (Orchard).
4. **Sequence-level:** token-level preservation signal down-weighted so the model is rewarded for *not* touching unrelated code (PAFT).
5. **Hard filters before any of this:** exactly one tool call per assistant turn; no attempt at forbidden execution; non-null diff; no modification of files that the hidden test patch might touch — as an offline proxy, exclude trajectories that touch files containing the repo's own test suite; ≤2 tool-argument errors per trajectory.

---

## 4. Long-context training for repo tasks

The priorart document treats long context as a *retrieval* problem. The 2026 evidence says it is a **training and context-engineering** problem, and that nominal context is nearly worthless.

| Finding | Number | Source |
|---|---|---|
| Successful agentic trajectories are short; longer accumulated context ⇒ lower success | "successful agentic trajectories typically remain under **20k–30k tokens**, and … longer accumulated contexts correlate with lower success rates" | [2602.16069](https://arxiv.org/abs/2602.16069) |
| Even with **perfect retrieval recall** (relevant files placed in context), single-shot patch generation at 64k collapses | Qwen3-Coder-30B-A3B **7 %** resolve at 64k; GPT-5-nano solves **none** | [2602.16069](https://arxiv.org/abs/2602.16069) |
| Mid-training on dependency-rich cross-repo code extends usable long context | replacing just **12 %** of context-extension corpora with OctoLong data (~6.2B of a ~50B-token mixture, then ~10B instruction tokens, models 600M–14B) gives gains in long-range retrieval, state tracking, repo-level code understanding and **downstream agentic tasks** | [2608.05141](https://arxiv.org/abs/2608.05141) |
| Learning to compress is worth more than remembering | **LOHA + ACD**: compress older tool observations into soft tokens, keep the agent's own turns and the last K observations in text; under a **32K-token limit**, Qwen3 with K=3 resolves **21.1 % of a 199-instance subset vs 11.1 %** for the same adapted agent using full text, at **1.9× throughput** | [2609.31430](https://arxiv.org/abs/2609.31430) |
| Compaction as a *learned policy* is the strongest single result | AutoCompact trains the agent to decide **when** to compact, **what** to preserve and how to continue; **+9.2 abs SWE-bench Verified** and **+5.0** SWE-PolyBench Verified over base, holding at a 16K window with fallback compaction and never overflowing at 256K | [2610.02163](https://arxiv.org/abs/2610.02163) |
| Context as a callable tool + trajectory-level supervision | CAT / CAT-GENERATOR → **SWE-Compressor**, **57.6 %** solved on SWE-bench Verified, beating ReAct and static compression under a bounded budget | [2512.22087](https://arxiv.org/abs/2512.22087) |
| Latent-action reparameterisation shortens the *decision* horizon | LAR learns latent actions ≈ multi-step behaviours from trajectories; fewer action tokens and lower wall-clock at equal or better success | [2605.18597](https://arxiv.org/abs/2605.18597) |

**Consequences for a 32768-token window:**
1. **Do not train at 32 K by default.** Train at 4–8 K on *compacted* trajectories (see [gemma4.md](../model/gemma4.md) §5: "Plan for 1K–4K training sequences" for LoRA memory reasons; the evidence above says the *content* matters more than the length).
2. **Make compaction a skill.** The harness is closed but skills are open — a markdown skill that tells the agent to maintain a running state file (files touched, hypotheses killed, the exact failing behaviour) and then let the harness's own compaction drop old observations reproduces CAT/AutoCompact's structure without training.
3. **Do not chase 256 K.** Gemma 4 31B's own **MRCR-v2 @128k = 66.4 %** already degrades well before its ceiling ([model card](https://huggingface.co/google/gemma-4-31B/raw/main/README.md)).
4. If you do train for length, OctoLong's recipe — *replace ~12 % of the context-extension mixture with dependency-rich cross-repo code* — is the only measured recipe that improves **downstream agentic** metrics rather than needle retrieval ([2608.05141](https://arxiv.org/abs/2608.05141)).

---

## 5. QLoRA / LoRA capacity at 30B class: what actually moves agentic metrics

The priorart document's biggest open risk — *"no controlled public study of LoRA-only SFT reaching full-FT parity on SWE-bench Verified at 30B scale"* — is now partly answerable, and the answer is **"it depends on whether the task is procedural"** plus **"your serving stack caps the rank you can ship."**

### 5.1 Two 2026 results that flatly contradict each other

| Paper | Claim | Numbers |
|---|---|---|
| **SFT or RL for Tool-Calling Agents?** ([2609.17848](https://arxiv.org/abs/2609.17848), EMNLP 2026 REALM workshop) | **SFT with LoRA is the strongest in-distribution method throughout 0.6B–32B**, best in **15 of 18** settings across six Qwen3 models; GRPO wins 29/54 cross-dataset settings but "its margin over SFT averages under one point"; SFT→GRPO rarely strongest; **"LoRA outperforms full-parameter fine-tuning, demonstrating that LoRA better preserves pretrained agentic behavior"** | LoRA > full FT at 32B, in-distribution |
| **Procedural Knowledge Is Not Low-Rank** ([2607.21612](https://arxiv.org/abs/2607.21612)) | For **procedural** tasks — multi-step with conditional branching to terminal states — **LoRA fails uniformly** vs full FT at r = 16–128. Task success ≤ **2.54 (LoRA)** vs **4.11 (full FT)**, all p < 0.001, *worse at higher rank*, despite 95–99 % conversation-completion rates. Replicated on Zoom support (14 nodes) and insurance claims (55 nodes) at 8B: LoRA behind by **0.8–2.2 points** at both r = 32 and 128. SVD of full-FT updates: **mean effective rank 761–1026**; rank 128 captures only **43–51 %** of the squared Frobenius norm | LoRA ≪ full FT for procedures |

**Reconciliation.** Both can be true: tool *calling* (pick the right function, fill the arguments — a mostly **associative / format** skill over a fixed schema) is low-rank and LoRA-friendly; agentic *procedure* (long conditional plans through an environment, i.e. exactly SWE resolution) is **not** low-rank and needs rank in the hundreds-to-thousands. This is the strongest available explanation for why the open SWE-agent literature is almost entirely full-FT.

**Implication:** ship the LoRA as a **protocol/format/behaviour conditioner**, and expect the *procedural* part of the gain to come from the scaffold, the skills and the selection stage — not from the adapter. If you want the procedural gain from weights, budget for full-FT (which the competition forbids shipping) or for a serving-time architecture that does not require a high-rank adapter.

### 5.2 The serving stack imposes a *harder* capacity cap than learning theory does

This is the decisive constraint and it is competition-specific (documented in [gemma4.md](../model/gemma4.md) §5, source [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059)):

* rank-32 **all-layer** LoRA on an int4 W4A16 g32 compressed-tensors base gives **weak, non-reproducible** outputs (differ across restarts at temperature 0);
* **rank-8, last-8-layers** adapters are deterministic;
* slicing to **rank 16** is reproducible again;
* LoRA × compressed-tensors is **absent from vLLM's documented LoRA/quantisation support matrix** (QLoRA/GPTQ/AWQ only); support landed recently via PR #28791 / #31453;
* additionally, "with LoRA enabled the 4×L4 KV cache reportedly collapsed to ~7.6 k tokens and longer prompts hung until the time budget expired" — a *scored-run* hazard, not a training hazard.

So the practical design space is **{rank ≤ 16} × {partial layer coverage}**, which sits inside the *[2607.21612](https://arxiv.org/abs/2607.21612)* LoRA-failure regime. Plan accordingly: **assume the adapter cannot carry the procedural load.**

### 5.3 Target modules and the training route

* **Which modules.** The only strong, general finding is that **attention-only partial coverage is the conservative choice** given the vLLM determinism evidence, and that all-linear/high-rank is the risky one. `[UNCERTAIN]` — I could not find a single 2026 paper that sweeps **target modules** and measures a **SWE-bench-style** metric; the sweeps that exist measure tool calling ([2609.17848](https://arxiv.org/abs/2609.17848)) or abstract procedures ([2607.21612](https://arxiv.org/abs/2607.21612)). Treat the target-module choice as an A/B experiment on the 129 public dev tasks, not a literature lookup.
* **Which training route** (from [gemma4.md](../model/gemma4.md) §5, which researched this specifically):
  * **Route A — Unsloth packed-INT4 QLoRA** ([unsloth PR #11537](https://github.com/unslothai/unsloth/pull/11537), merged 2026-09-28): trains "on the weights that were evaluated and published"; the NF4 fallback costs **+1.6 % / +4.4 % / +4.5 %** wikitext-2 perplexity on three W4A16 test checkpoints with only **83–88 % top-1 agreement**. Prefer exact-packed; validate that the *saved PEFT adapter* loads back onto the `w4a16-ct` base in plain PEFT/vLLM.
  * **Route B — train on `…-qat-q4_0-unquantized`, merge, re-serialise** proves the lattice is preserved end-to-end ([heretic-merged-direct](https://huggingface.co/wnfldchen/gemma-4-31B-it-qat-w4a16-ct-heretic-merged-direct): PIQA −0.71 pp, WinoGrande −0.16, CommonsenseQA −0.16, EQ-Bench **+4.05**), but the *shipped* artifact is a full model, which the submission format does not allow. Use it as a **validation harness**, not a submission.
  * **Route C — generic bnb-NF4 QLoRA on the BF16 base** is the most portable adapter but is trained on a different quantisation lattice than it will be served on.
* **Memory/throughput reality.** 31B QLoRA works at **~22 GB** (Unsloth `[VENDOR]`); a community 31B QLoRA config that worked on 32 GB was **r=8, α=16, seq 512, sdpa** `[COMMUNITY]`. Full FT of 31B is out of reach on 96 GB. So on L4×4 you can run **up to 4 independent QLoRA jobs**, or one job with sequence parallelism; sequence length, not parameters, is the lever.
* **Two Gemma-4 training traps that cost real accuracy if missed** `[VENDOR/COMMUNITY]`: FlashAttention rejects the global-layer `head_dim=512` (use `attn_implementation="sdpa"`), and 31B grad-norm spikes to ~11,000 on ordinary LoRA steps ([unsloth #5207](https://github.com/unslothai/unsloth/issues/5207)) — clip aggressively.

### 5.4 What "moving the agentic metric" actually looks like for LoRA

Floor and ceiling, drawn only from measured numbers:

* **Floor:** [2609.17848](https://arxiv.org/abs/2609.17848) — LoRA-SFT is best-in-class for tool calling out to 32B, *and better than full FT* out-of-the-box for preserving agentic behaviour. This is the argument for shipping an adapter at all.
* **Ceiling:** [2607.21612](https://arxiv.org/abs/2607.21612) — procedural internalisation needs effective rank ~10³.
* **Therefore:** measure the adapter on two axes separately. Tool-call validity rate (schema-parseable, correct tool name, one call/turn) should move a lot; task resolve rate should move a little. If the *resolve* rate does not move while the *validity* rate does, do not ship a bigger adapter — spend the budget on §0 items 1–3.

---

## 6. QAT / post-training quantisation effects on agents

### 6.1 The most important paper in this document uses **our exact model**

[2607.27275](https://arxiv.org/abs/2607.27275) *"Flat Score, Amplified Failures: How the Error Budget Masks Damage in Quantized LLM Agents"* runs **Gemma-4-31B (dense)** and Gemma-4-26B-A4B, Qwen-3.6-27B, Qwen-3.6-35B-A3B, plus Qwen-3.5-27B/9B on **τ²-bench**, at BF16 / 8-bit / **AWQ INT4** (Gemma INT4 recipe: AWQ-style, group size **g=32** — the same group size as the competition checkpoint), 456 episodes per cell, 8 cells.

Results:
* **On the aggregate metric, 4-bit looks free**: no cell shows a score change surviving multiple-comparison correction. Equivalence bounds put the worst cell within ±7.5 points.
* **On the process, it is not.** "Quantization **amplifies the failure the model already exhibits at full precision** (tool-name hallucination in telecom …) by up to **2.5×** in volume (**+17.6 points per task**), while creating essentially no new failures."
* The highest-amplification cell is **Gemma-4 dense, telecom**: 4-bit produces **2.5× more out-of-list calls (649 → 1,646)**. Across cells the multiplier ranges from ≈1× to **4.6×**.
* The failure set is precision-invariant: rank correlation ≥ **0.94** (0.97 in the contributions list); only **0.18 %** novel events.
* The score stays flat because τ²-bench's **ten-error budget absorbs** the extra failures. "Shrinking the budget to two errors re-exposes a score gap of **17 points**, and it does so only in the one cell where quantization added error volume."
* **Gate condition:** "Not size or dense-versus-MoE architecture but the model's **full-precision failure propensity**." A model that rarely hallucinates tools at 16 bits has nothing to amplify. **Gemma-4 has a standing tendency.**
* **Remedy:** "A **targeted error-repair prompt**, run for five telecom models at every precision, **removes the damage exactly and only where it lives.**"

**This is a direct, quantified warning about our base model, and it is also the cheapest mitigation in the entire report.** Two things follow:
1. **Instrument the failure channel, not the score.** Log tool-name hallucination rate (calls outside the 9-tool list), schema-invalid argument rate, and calls per episode. On a 120-task binary-scored set the aggregate score will not show the damage; the 12 h budget and the timeout policy will.
2. **Add an explicit validation/repair turn.** A cheap deterministic gate — "if the emitted tool name is not in the enum, re-prompt once with the exact enum" — is the harness-side analogue of their error-repair prompt. Because the tool registry is closed and known, you can validate the schema *before* dispatching, something they could not do.

### 6.2 The rest of the quantisation-on-agents literature

| Finding | Number | Source |
|---|---|---|
| **ACBench** (first agentic compression benchmark; 12 tasks, 4 capabilities, 15 models incl. Gemma-2B) | 4-bit quantization preserves **workflow generation and tool use (1–3 % drop)** but degrades **real-world application accuracy by 10–15 %** | [2505.19433](https://arxiv.org/abs/2505.19433) (ICML 2025) |
| Decision-margin model of low-bit damage, 16 models × 8 families × 4/3/2 bits, BFCL/XSTest/MMLU/BoolQ/BBQ | margin after = **m′ ≈ c·m + b**, slope usually <1 and shrinking with precision; **"whether to call a tool is often more sensitive than which tool to call"**; on 400 BFCL tasks **three of five models lose more completed calls than correct tool selections at 3-bit RTN**; **GPTQ and GGUF flip far fewer whether-to-call decisions than plain rounding** | [2608.06564](https://arxiv.org/abs/2608.06564) |
| Inference-time scaffolding alone, FP16 vs AWQ at 8B | AppWorld goal completion **5.4 % (FP16) → 3.0 % (AWQ)** at baseline; scaffolding lifts both to 8.9 % / 5.9 %, "roughly doubling performance in both settings" | [2604.11465](https://arxiv.org/abs/2604.11465) |
| QAT recovers lost precision | "QAT can recover up to **70 %** of the lost accuracy and achieve a **1–3 %** model performance improvement on GPQA and MMLU Pro"; Gemma3-4B GPQA recovery **66.9 %** (+1.0 % raw); Gemma3-12B BBH recovery **45.5 %** (+2.1 % raw); no extra inference overhead | [Unsloth QAT](https://unsloth.ai/docs/blog/quantization-aware-training-qat) `[VENDOR]` |
| PTQ vs QAT head-to-head for Gemma 4 31B | PTQ 3–10 % degradation / KL 0.05–0.10 / PPL +5–10 % vs QAT <1 % / KL <0.001 / PPL +0–1 %; ~20 GB both | [COMPARISON.md](https://huggingface.co/lew96123/gemma-4-31b-qat/raw/main/COMPARISON.md) `[UNCERTAIN — community/hackathon README, not peer-reviewed]` |
| Google's own framing | QAT "preserves similar quality to bfloat16"; "QAT results yield even higher overall quality compared to standard PTQ baselines" | [model card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct) `[VENDOR]` |

**Synthesis.** Our checkpoint is **QAT** (trained with quantisation in the loop), so it should sit at the *good* end of [2607.27275](https://arxiv.org/abs/2607.27275)'s spread — that paper quantised with **AWQ post-hoc**. But "QAT is nearly lossless on *accuracy* benchmarks" and "the *failure channel* is amplified" are not contradictory: QAT protects the aggregate; nothing protects the low-rate tail behaviour, and the tail is what a 120-task binary scorer with hard timeouts will feel. **Measure the tail.**

---

## 7. Gemma-specific post-training and infrastructure

### 7.1 What Gemma 4 itself gives you

| Fact | Value | Source |
|---|---|---|
| Architecture | dense 31B, 30.7 B params (**32,682,372,656** total incl. vision), **60 layers**, sliding window **1024**, vocab **262 K**, text+image only (no audio on 31B), ~550 M vision encoder | [model card](https://huggingface.co/google/gemma-4-31B/raw/main/README.md) |
| Context | **256 K** (128 K on E2B/E4B); hybrid local/global attention, unified K/V on global layers, **Proportional RoPE (p-RoPE)** | same |
| Agentic | **"native function-calling support"**, native `system` role, configurable **thinking mode** | same |
| Benchmarks | MMLU-Pro 85.2, AIME-2026 (no tools) 89.2, LiveCodeBench v6 80.0, Codeforces ELO 2150, GPQA-D 84.3, **Tau2 76.9**, MRCR-v2 8-needle@128k 66.4 | same |
| QAT sizes | int4 QAT 31B = **17.3 GB** vs BF16 **61.4 GB** (−71.82 %) | [Unsloth QAT](https://unsloth.ai/docs/models/gemma-4/qat) `[VENDOR]` |
| Recommended sampling | T = 1.0, top_p = 0.95, top_k = 64 | same |
| **Do not re-containerise** | naive Q4_0 conversion of the QAT lattice drops 31B top-1 from **96.67 % (UD-Q4_K_XL) to 87.91 %**; "precisions higher than the uploaded UD-Q4_K_XL degrade accuracy rather than improve it" | same |
| Predecessor reports | Gemma 2 was trained with **knowledge distillation** for 2B/9B ([2408.00118](https://arxiv.org/abs/2408.00118)); Gemma 3 "models are trained with distillation" and its post-training recipe drives math/chat/instruction/multilingual ([2503.19786](https://arxiv.org/abs/2503.19786)). **Neither report publishes a function-calling / agentic-suite number.** | — |

The Gemma 2/3 reports are the closest thing to a *first-party* statement about distillation in this family, and both confirm the technique — but for general capability, **not** for agentic/tool use. `[UNCERTAIN]`: the Gemma 4 technical report ([2607.02770](https://arxiv.org/abs/2607.02770)) mentions a thinking mode and long-context design, but I could not extract an agentic-suite table from the HTML in this toolchain (fetch truncation), and the model card is the only Tau2 source. **Someone should read the agentic section of the Gemma 4 report PDF directly.**

### 7.2 FunctionGemma is the Gemma-family tool-use post-training reference

Covered in §2.1. The transferable facts: 270 M is enough; the chat format is deliberately **different** from the base model; the intended workflow is *your own schema-validated data + completion-only loss*; Google ships a **fine-tuning recipe notebook** and a **mobile-actions dataset** ([model card](https://huggingface.co/onnx-community/functiongemma-270m-it-ONNX-GQA/raw/main/README.md), [mobile-actions dataset](https://huggingface.co/datasets/google/mobile-actions), [cookbook notebook](https://github.com/google-gemini/gemma-cookbook)).

### 7.3 Training stacks

| Stack | What it gives you | Evidence / caveat |
|---|---|---|
| **Unsloth** (PyTorch, L4×4) | Gemma 4 LoRA/QLoRA for 12B/26B-A4B/31B; **31B QLoRA at ~22 GB**; "~1.5× faster with ~60 % less VRAM than FA2"; RL on 9 GB; packed-int4 QLoRA (PR #11537); QAT export via TorchAO | [train guide](https://unsloth.ai/docs/models/gemma-4/train), [QAT blog](https://unsloth.ai/docs/blog/quantization-aware-training-qat) `[VENDOR]`. Confirmed traps: sdpa not FA2; grad-norm spikes; `num_kv_shared_layers=0` cache bug |
| **KerasHub / KerasNLP** | Google's first-party LoRA/QLoRA Gemma recipe; runs on JAX and TF backends | [keras.io example](https://keras.io/examples/keras_recipes/parameter_efficient_finetuning_of_gemma_with_lora_and_qlora/) |
| **MaxText (JAX/TPU)** | Google's TPU post-training harness; LoRA fine-tuning on multi-host TPUs; SFT tutorials for v6e-8 TPU VMs | [MaxText LoRA on multi-host TPUs](https://maxtext.readthedocs.io/en/maxtext-v0.2.4/tutorials/posttraining/lora_on_multi_host.html), [Cloud SFT on v6e-8](https://docs.cloud.google.com/ai-hypercomputer/docs/tutorials/tpu/run-sft-v6e-8-tpu-vm-maxtext) |
| **Tunix (JAX)** | Google's JAX post-training library for SFT + RL/GRPO on TPUs; host of the *Tunix Hack* Kaggle competition, i.e. culturally aligned with the USD 35 k paper track | [priorart §5.5](priorart.md) `[UNCERTAIN]` on current Gemma-4 support — verify before committing |
| **Apple MLX / mlx-lm-lora** | LoRA/QLoRA on Apple silicon | [mlx-lm-lora](https://pypi.org/project/mlx-lm-lora/), [mlx-gemma3-270m](https://github.com/acrosa/mlx-gemma3-270m) `[UNCERTAIN]` — no MLX-Gemma-4-31B agentic training result found |
| **Axolotl** | the stack SERA used (3 epochs, LR 1e-5, wd 0.01, seq 32768) | [SERA model card](https://huggingface.co/allenai/SERA-32B/raw/main/README.md) |

For **TPU v5e-8**: vLLM-TPU and SGLang both list Gemma 4 31B support ([gemma4.md](../model/gemma4.md) §4.4), and MaxText/Tunix are the only realistic *training* paths. Note that v5e is **bf16-only** (no FP8), which is fine because W4A16 dequantises to bf16 anyway.

---

## 8. The concrete recipe (executable on L4×4 + TPU v5e-8, offline)

### Phase 0 — Measure the failure surface before training anything (0 GPU-days, ~1 day)

1. Run the untouched agent on the **129 public dev tasks**. Log per task: resolved, tool-call count, turns, tokens, wall-clock, **tool-name hallucination rate** (calls outside the 9-tool enum), schema-invalid arguments, timeouts, compaction events.
2. Compute the [2607.27275](https://arxiv.org/abs/2607.27275) diagnostics: **per-channel error rate** and **success under a shrinking error budget** (re-score with ≤2 allowed tool errors). A flat aggregate score plus a large shrinking-budget gap is exactly their signature of quantisation damage.
3. Ablate only prompts/format on this split. Expected wins here are large and free: [2610.04429](https://arxiv.org/abs/2610.04429) measured +13.5–23.5 official points from one policy line.

### Phase 1 — Harness and context engineering (0 GPU-training-days)

4. Add a **pre-dispatch tool validator** in a skill script: reject/repair any call whose name ∉ enum or whose arguments fail the schema, and emit a terse, self-correcting error observation (SWE-agent's ACI lesson, priorart §2.1).
5. Add a **running-state skill**: the agent maintains a state file (files touched, hypotheses eliminated, current failing behaviour) and is instructed to compact aggressively. Structural analogue of [2512.22087](https://arxiv.org/abs/2512.22087) / [2610.02163](https://arxiv.org/abs/2610.02163).
6. Cap the working context well below 32768. [2602.16069](https://arxiv.org/abs/2602.16069) shows success collapses long before the window does.

### Phase 2 — Trajectory generation (GPU-days 1–10, L4×4 + TPU v5e-8)

7. Generate **execution-free** trajectories in the SWE-HERO style ([2604.01496](https://arxiv.org/abs/2604.01496)): teacher = the strongest model you can run offline, *with a sandbox but with execution disabled for this stage*. Target **10–30 turns** per trajectory (these are 40 % shorter than execution-backed ones). Apply all five filters from §1.2 verbatim, plus the anti-shortcut filter (no test-patch files).
8. Generate **execution-backed** trajectories on the public repos. Keep unresolved ones; do not filter on resolution.
9. Volume target, calibrated to SERA: **SERA used 200k trajectories for 40 GPU-days at full FT.** With LoRA rank ≤16 you saturate far sooner. Practical target: **20–60 k executed-verified + as much execution-free as you can afford**, and follow SERA's data-efficiency claim that most of the value is early. Measure the score-vs-volume curve at 5k/10k/20k before spending the rest — SERA's paper explicitly provides "scaling laws, ablations and confounding factors."
10. Score every trajectory's steps with a critic LLM (SRFT). Mask steps marked erroneous; **keep them in context**.

### Phase 3 — Adapter training (GPU-days 10–20)

11. Route A (Unsloth packed-int4 QLoRA) if the exact-packed path loads back into plain PEFT/vLLM; otherwise Route C.
12. **r = 8–16**, α = 2r, dropout 0.05, **partial layer coverage** (last N blocks and/or attention projections only) — dictated by [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059) determinism, not by preference.
13. Hyperparameters anchored to SERA: **3 epochs, LR 1e-5, wd 0.01, max seq 32768** ([2601.20789](https://arxiv.org/abs/2601.20789)) — but see §4: consider compacting trajectories to fit 8 K and training longer instead of training at 32 K.
14. `attn_implementation="sdpa"`; gradient clipping ~1.0 given the reported ~11,000 grad-norm spikes; gradient checkpointing.
15. **Two adapters, not one** (ADK supports `adapter:` per agent, including sub-agents): a coder adapter for patch emission and a tools adapter for read-only analysis. Keeps each adapter's responsibility low-rank.
16. Optional second stage: **forward-KL on-policy distillation on student-generated prefixes** ([2609.28145](https://arxiv.org/abs/2609.28145)) — student rollouts, not teacher rollouts.

### Phase 4 — Selection at inference (inside the 12 h)

17. Generate N candidate patches per task, then select. Order by measured value-per-second: (a) deterministic over-edit penalty using PAFT-style preservation (prefer smaller diffs — [2604.03113](https://arxiv.org/abs/2604.03113) shows smaller edits are *more* likely correct); (b) run the repo's own pre-existing suite as a **regression oracle** (the only PASS_TO_PASS proxy available, priorart §1.3); (c) self-consistency across samples.
18. Budget explicitly: with 120 tasks and 12 h, the generation/selection split must be a policy, not a default (priorart §6).
19. **Ship the adapter only if it clears a scored run.** The known failure mode in [gemma4.md](../model/gemma4.md) §5 is KV-cache collapse with LoRA enabled on 4×L4; the safe default is a no-adapter submission with the harness+skills improvements.

### Phase 5 — Report (the paper track)

20. The clean ablations available here and *not* in the published literature: (i) LoRA rank × target-module on **SWE-bench-style** metrics at 30B scale, which [2607.21612](https://arxiv.org/abs/2607.21612) and [2609.17848](https://arxiv.org/abs/2609.17848) leave open; (ii) step-masking (SRFT) vs observation supervision (ActObs) vs PAFT preservation signal, head-to-head on the 129 public tasks; (iii) the [2607.27275](https://arxiv.org/abs/2607.27275) shrinking-error-budget diagnostic applied to a **QAT** checkpoint rather than AWQ; (iv) quantisation-amplified tool hallucination under a *closed* tool registry, where pre-dispatch validation is possible and was not for them.

---

## 9. What I would *not* do, and why

| Tempting move | Why not | Source |
|---|---|---|
| Full RL pipeline before SFT works | RL adds **+2.8 to +3.0 points** on top of SFT in the two cleanest 2026 measurements, and costs 26× SFT | [2602.03419](https://arxiv.org/abs/2602.03419), [2610.07898](https://arxiv.org/abs/2610.07898), [2601.20789](https://arxiv.org/abs/2601.20789) |
| Chase a bigger teacher | 357B teacher → **+2.9 points** over a 110B teacher; lower-scoring teachers can generalise *better* | [2601.20789](https://arxiv.org/abs/2601.20789), [2606.03461](https://arxiv.org/abs/2606.03461) |
| DPO/KTO "to align the agent" | Standard DPO/KTO **reduce diversity**, which is what makes TTS work; EntroPO exists precisely to fix that | [2509.12434](https://arxiv.org/abs/2509.12434) |
| Rank-32 all-layer LoRA | Non-reproducible outputs on this quant family | [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059) |
| Convert the QAT checkpoint to AWQ/GGUF | Loses 8.8 top-1 points on 31B; the QAT lattice is the asset | [Unsloth QAT](https://unsloth.ai/docs/models/gemma-4/qat) |
| Train at 256 K / stuff the window | 7 % resolve at 64 K with perfect retrieval; success tracks <20–30 k | [2602.16069](https://arxiv.org/abs/2602.16069) |
| Trust the aggregate score after quantisation | The error budget masks exactly the damage you are trying to fix | [2607.27275](https://arxiv.org/abs/2607.27275) |
| Train only on "the best teacher's" trajectories | Pedagogical paradox: standalone score ≠ teaching efficacy | [2606.03461](https://arxiv.org/abs/2606.03461) |

---

## 10. Contradictions and open questions

1. **LoRA sufficiency.** [2609.17848](https://arxiv.org/abs/2609.17848) says LoRA > full FT for tool calling up to 32B; [2607.21612](https://arxiv.org/abs/2607.21612) says LoRA fails outright for procedures and that full-FT updates have effective rank ~10³. Neither studies SWE-bench. **This is the highest-value open experiment and it is cheap on 129 labelled tasks.**
2. **Orchard's headline number.** The abstract says **69.7 % (RPR-RL) / 73.0 % (value rerank)** on a Qwen3.5-35B-A3B backbone; a widely-mirrored secondary blog reported **64.3 % SFT / 67.5 % SFT+RL** on a 30B-A3B-Thinking backbone. Treat the abstract as authoritative; the blog may describe an earlier version.
3. **Is observation supervision (ActObs) safe for a supervised-only pipeline?** Its measured benefit appears *after* GRPO. Nothing published isolates its SFT-only effect on SWE tasks. `[UNCERTAIN]`
4. **Gemma 4's first-party agentic numbers.** Only Tau2 = 76.9 % is reachable from the model card; the technical report ([2607.02770](https://arxiv.org/abs/2607.02770)) almost certainly has a fuller agentic table that neither I nor (apparently) the earlier passes extracted. **Action: read the report's agentic/function-calling section from the PDF.**
5. **"Orchestrator and Task-Framing Effects Dominate Fine-Tuning in Real-World Agent Evaluation of a Quantized 31B Model"** is directly on point (quantized 31B; fine-tuning vs orchestration) but exists only as a PDF that my fetch toolchain rejects (`unsupported content type "application/pdf"`). Title-level claim only; **someone should read it** — [PDF link](https://huggingface.co/api/resolve-cache/datasets/KikoCis/real-world-agent-benchmark/c6691cc8f60e154a8470820b83f33908ca49e68d/paper4_orchestrator_dominance.pdf). `[UNCERTAIN]`
6. **No 2026 paper sweeps LoRA *target modules* against a repository-level agentic metric.** Every existing sweep is tool-calling or abstract procedures.
7. **QAT vs PTQ on the *failure tail*, not the aggregate.** [2607.27275](https://arxiv.org/abs/2607.27275) used AWQ PTQ; no equivalent study exists for a QAT checkpoint. Given the competition pins a QAT checkpoint, this is a publishable and directly decision-relevant measurement.
8. **Distillation *when the harness is identical* is under-studied.** [2606.03461](https://arxiv.org/abs/2606.03461) is the closest controlled study (same Terminal-Lego tasks, teacher quality vs teaching efficacy) and it finds an inversion. There is no equivalent study for SWE-bench with a fixed scaffold.

---

## Appendix — Source index (all arXiv IDs verified by fetching `arxiv.org/abs/<id>`)

**2026 distillation / SWE training:** [2604.01496](https://arxiv.org/abs/2604.01496) SWE-ZERO→SWE-HERO · [2601.20789](https://arxiv.org/abs/2601.20789) SERA · [2605.15040](https://arxiv.org/abs/2605.15040) Orchard · [2602.03419](https://arxiv.org/abs/2602.03419) SWE-World · [2605.12913](https://arxiv.org/abs/2605.12913) DAgger re-visited · [2605.10674](https://arxiv.org/abs/2605.10674) SRFT · [2606.03461](https://arxiv.org/abs/2606.03461) Terminal-Lego (pedagogical paradox) · [2609.35290](https://arxiv.org/abs/2609.35290) EvoIn · [2607.04235](https://arxiv.org/abs/2607.04235) HSL hindsight relabeling · [2504.13145](https://arxiv.org/abs/2504.13145) EEF expert failures · [2402.11651](https://arxiv.org/abs/2402.11651) Learning From Failure / NAT

**Distillation objectives:** [2608.16333](https://arxiv.org/abs/2608.16333) SOPD · [2605.16826](https://arxiv.org/abs/2605.16826) decoupling KL & trajectories · [2609.28145](https://arxiv.org/abs/2609.28145) on-policy distillation as RL prep · [2505.17612](https://arxiv.org/abs/2505.17612) Agent Distillation (first-thought prefix; self-consistent action generation) · [2604.11465](https://arxiv.org/abs/2604.11465) Three Roles One Model

**RL / preference on agents:** [2610.07898](https://arxiv.org/abs/2610.07898) FC-SWE · [2509.12434](https://arxiv.org/abs/2509.12434) EntroPO · [2609.24985](https://arxiv.org/abs/2609.24985) Critical-State RL · [2609.23808](https://arxiv.org/abs/2609.23808) FLARE

**Tool use / masking / evaluation:** [2609.20715](https://arxiv.org/abs/2609.20715) Don't Mask the Environment (ActObs) · [2604.03113](https://arxiv.org/abs/2604.03113) PAFT · [2609.25373](https://arxiv.org/abs/2609.25373) FunctionGemma extension · [2610.04429](https://arxiv.org/abs/2610.04429) Asking Earns Nothing · [2609.26693](https://arxiv.org/abs/2609.26693) serving-stack confounds

**Context / long-context:** [2602.16069](https://arxiv.org/abs/2602.16069) Limits of Long-Context Reasoning · [2608.05141](https://arxiv.org/abs/2608.05141) OctoLong · [2610.02163](https://arxiv.org/abs/2610.02163) AutoCompact · [2512.22087](https://arxiv.org/abs/2512.22087) CAT / SWE-Compressor · [2609.31430](https://arxiv.org/abs/2609.31430) LOHA + ACD · [2605.18597](https://arxiv.org/abs/2605.18597) Latent Action Reparameterization

**Quantisation × agents:** [2607.27275](https://arxiv.org/abs/2607.27275) Flat Score, Amplified Failures · [2505.19433](https://arxiv.org/abs/2505.19433) ACBench · [2608.06564](https://arxiv.org/abs/2608.06564) Which Decisions Low-Bit Quantization Breaks

**Gemma family / surveys:** [2607.02770](https://arxiv.org/abs/2607.02770) Gemma 4 Technical Report · [2503.19786](https://arxiv.org/abs/2503.19786) Gemma 3 · [2408.00118](https://arxiv.org/abs/2408.00118) Gemma 2 · [2511.18538](https://arxiv.org/abs/2511.18538) comprehensive code-LLM survey & practical guide (data curation → post-training → agents, with SFT/RL scaling and hyperparameter experiments) · [2602.22124](https://arxiv.org/abs/2602.22124) SWE-Protégé · [2607.00990](https://arxiv.org/abs/2607.00990) SWE-Doctor

**Model cards and vendor docs:** [Gemma 4 31B card](https://huggingface.co/google/gemma-4-31B/raw/main/README.md) · [FunctionGemma card](https://huggingface.co/onnx-community/functiongemma-270m-it-ONNX-GQA/raw/main/README.md) · [SERA-32B card](https://huggingface.co/allenai/SERA-32B/raw/main/README.md) · [SERA-8B card](https://huggingface.co/allenai/SERA-8B/raw/main/README.md) · [Unsloth Gemma 4 QAT](https://unsloth.ai/docs/models/gemma-4/qat) · [Unsloth Gemma 4 train](https://unsloth.ai/docs/models/gemma-4/train) · [Unsloth QAT blog](https://unsloth.ai/docs/blog/quantization-aware-training-qat) · [KerasHub Gemma LoRA/QLoRA](https://keras.io/examples/keras_recipes/parameter_efficient_finetuning_of_gemma_with_lora_and_qlora/) · [MaxText LoRA on TPUs](https://maxtext.readthedocs.io/en/maxtext-v0.2.4/tutorials/posttraining/lora_on_multi_host.html) · [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059) · [Unsloth PR #11537](https://github.com/unslothai/unsloth/pull/11537)

**Locally-derived facts reused (not re-researched):** [gemma4.md](../model/gemma4.md) §§4–5 (checkpoint recipe, serving stacks, three QLoRA routes, pitfalls) · [harness.md](../harness/harness.md) (ADK config surface, adapter routing, 32768 window, timeout/tool-call budgets) · [priorart.md](priorart.md) §3.

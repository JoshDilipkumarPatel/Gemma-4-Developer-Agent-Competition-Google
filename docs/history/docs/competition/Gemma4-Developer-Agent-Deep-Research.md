# Deep Research — Google · The Gemma 4 Developer Agent Competition

**Kaggle competition 149921 · slug `gemma-4-developer-agent` · hosted by Google DeepMind · sponsored by Google LLC**
Research date: **12 October 2026** · All numbers verified against Kaggle's own APIs unless flagged.

---

## How to read this report

This is a *primary-source* investigation. Rather than relying on blog summaries, I pulled competition metadata, every overview page, the page-by-page rules, the live leaderboard, all 183 forum threads, the kernel catalogue and the dataset description directly from Kaggle's internal JSON services, then cross-checked against public web sources (AI Wiki, Hugging Face, vLLM/Unsloth issue trackers, arXiv).

Confidence markers used throughout:

- **[VERIFIED]** — read from a primary source (Kaggle API page content, staff forum post, model config file).
- **[REPORTED]** — a competitor's claim or measurement, plausible but not independently reproduced.
- **[UNCERTAIN]** — conflicting, unverified, or inferred.

Supporting raw material lives in [evidence/](../../evidence/) (every competition page, the full leaderboard, all forum threads) and the three deep-dive files [gemma4.md](../model/gemma4.md), [harness.md](../harness/harness.md), [priorart.md](../literature/priorart.md).

---

## 1. Executive summary

### 1.1 What the competition actually is

Post-train Google's open **Gemma 4** model into an **autonomous software-engineering agent** that fixes real Python bugs **fully offline, on a single accelerator**, then ship it as a *declarative configuration package* — prompts, skills and LoRA adapters — that Google's harness compiles into a Google ADK agent and runs against ~120 hidden SWE-bench-style tasks. [VERIFIED: [overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview), [evaluation](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/evaluation)]

The pitch is accessibility: today's good coding agents need cloud-scale models; the hosts want an agent that is equally good **offline on consumer hardware** (hence the L4x4 / 96 GB target and the *no-internet* rule at scoring time).

### 1.2 Where it stands right now (12 Oct 2026)

| Signal | Value | Source |
|---|---|---|
| Teams / competitors | 2,503 / 2,733 (10,305 joined) | [VERIFIED] GetCompetition |
| Total submissions | 11,323 | [VERIFIED] |
| **Top public LB score** | **0.24** — i.e. **14 of 58 public tasks** | [VERIFIED] leaderboard + arithmetic |
| Score of rank 7 | 0.20 (12/58) | [VERIFIED] |
| Teams on 0.00 | 146 | [VERIFIED] |
| Forum threads | 183 | [VERIFIED] |
| Days to final deadline (2 Dec) | 51 | [VERIFIED] |
| Days to entry/merger deadline (25 Nov) | 44 | [VERIFIED] |
| Days to paper deadline (12 Nov) | 31 | [VERIFIED] |

**The most important single fact: nobody is doing well.** The best agent on the planet's leaderboard resolves 24% of the public split. Score is *task-count granular*, and every observed score is exactly `floor(n/58, 2dp)`:

| LB score | Tasks resolved | Teams |
|---|---|---|
| 0.24 | 14/58 | 2 |
| 0.22 | 13/58 | 4 |
| 0.20 | 12/58 | 20 |
| 0.18 | 11/58 | 99 |
| 0.17 | 10/58 | 174 |
| 0.15 | 9/58 | 277 |
| 0.13 | 8/58 | 339 |
| 0.12 | 7/58 | 378 |
| 0.10 | 6/58 | 341 |
| 0.08 | 5/58 | 266 |
| 0.06 | 4/58 | 165 |
| 0.05 | 3/58 | 146 |
| 0.03 | 2/58 | 94 |
| 0.01 | 1/58 | 52 |
| 0.00 | 0/58 | 146 |

That table is a *strategy map*: the mass of the field sits at 5–8 tasks, the medal region begins around **10 tasks**, and the leaders are at **14**. One additional fixed task is worth ~50–170 places.

Medal cutoffs implied by the current LB (15 gold / 110 silver / 125 bronze out of 2,503): **gold ≈ 12/58**, **silver ≈ 11/58**, **bronze ≈ 10/58**. [VERIFIED by bucket arithmetic]

### 1.3 The four things that actually decide this competition

1. **Making LoRA work end-to-end on the scorer.** The forum consensus is that the top of the leaderboard trained adapters ("The top of the leaderboard is dominated by those who trained LoRA's"), yet the adapter path has been the single most bug-ridden part of the harness — adapters silently zeroed, not applied, KV-cache collapse, OOM. Anyone who can *reliably* land a working, deterministic adapter has an edge nobody else has industrialised.
2. **Localization and context engineering.** Measured on all 129 public tasks: the first identifier-grep hit finds a file the gold patch touches only **30%** of the time; grep+BM25 fusion reaches **61% top-5 / 74% top-10**. 35 of 128 issues contain no code identifier at all. The competition ships an AST call graph + 256-d node embeddings precisely to attack this — and they are currently near-useless as shipped (see §9.3).
3. **Budget policy.** 12 hours for ~120 tasks ≈ **360 s/task** including sandbox setup; the practical cap people converge on is **~5.5 minutes/task**. Agents that loop, or that burn the budget on a few tasks, lose the rest of the run.
4. **Submission operations.** 1 submission/day, **1 pending submission**, queue delays measured in tens of hours, and infrastructure errors that consume your daily slot. Half of the forum is about this, and it is a genuine source of lost points.

### 1.4 The counter-intuitive headline

**Model capability is not the bottleneck.** A competitor ran a teacher comparison across 124 public tasks and found that *stronger* models "barely beat Gemma 4 31B in this harness"; a Kaggle Master independently reproduced this with GPT-4.1/GPT-5-class models and concurred. A Grandmaster's summary: "The model capability is restrained by the harness and compute capacity."

The binding constraints are **blurred tool observations, <32K working context, and a hard wall-clock budget**. This is why the winning play here looks more like an *Agentless-style, budget-aware pipeline with graph-prior context injection* than a long-horizon ReAct agent (see §11).

---

## 2. Competition at a glance

| Field | Value |
|---|---|
| Title | Google - The Gemma 4 Developer Agent Competition |
| Slug / ID | gemma-4-developer-agent / 149921 |
| Host / Sponsor | Google DeepMind (org) · Google LLC (rules) |
| Launch | 23 Sep 2026 |
| Final submission | **2 Dec 2026, 23:59 UTC** |
| Entry + team merger deadline | 25 Nov 2026 |
| Paper deadline | 12 Nov 2026 |
| Prize pool | **$100,000 total** — $65,000 main + $35,000 paper |
| Main prizes | 1st $37,000 · 2nd $18,000 · 3rd $10,000 |
| Team size | max 5 |
| Submissions | **1/day**, 1 pending at a time, up to **2 final submissions** selected for judging |
| Public/private split | 50% public, scored on every submission |
| Metric | PASS/FAIL per task; score = % of tasks whose patch passes validation |
| Submission artifact | `submission.zip` containing `agent.yaml` (+ adapters, skills, prompts) |
| Allowed model | **exactly one**: `gemma-4-31b-it-qat-w4a16-ct` |
| Compute for entrants | Kaggle L4x4 (96 GB GPU memory), **internet disabled**; 720 min max CPU/GPU runtime |
| Winner licence | Apache 2.0 |
| Identity verification | **required** |
| Data licence | Apache 2.0; competition use and commercial use permitted |

[VERIFIED: Kaggle `competitions.CompetitionService/GetCompetition` + pages `Timeline`, `Prizes`, `rules`]

Two gotchas worth internalising: the competition **requires identity verification** (a hard blocker if you leave it late), and the L4x4 machines are **quota-limited** — notebooks attached to this competition consume GPU quota at *twice* the T4x2/P100 rate, and there has been a sustained L4x4 shortage (see §12).

---

## 3. Tracks and prizes

**Main (prediction) track — $65,000**

- 1st $37,000 · 2nd $18,000 · 3rd $10,000.

**Paper track — $35,000** ([separate competition](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper), id 163111)

| Award | Prize |
|---|---|
| Overall Best Paper | $15,000 |
| Best New Resource | $10,000 |
| Best New Application | $10,000 |

Paper-track facts [VERIFIED, page `Prizes` + AI Wiki]:
- **3,000 words max**, original and unpublished, **non-archival** (submitting does not block a later conference submission).
- Judged by five equally weighted criteria scored 0–5: **Novelty, Quality, Relevance, Verifiability, Clarity**.
- Delivered as a Kaggle **Writeup** (title+subtitle, abstract, intro, methods/experiments, related work, citations); optional public notebook for code and optional arXiv-ready PDF via Public Project Link.
- Deadline **12 Nov 2026 23:59 UTC** — *draft Writeups are ineligible; you must press Submit*.
- Entry does **not** require entering the main competition. 194 teams / 4375 joined so far — a far less crowded field than the 2,503-team main track.
- Encouraged topics: PEFT/RL for SWE agents; code-graph generation/parsing/embedding; new tasks/benchmarks; LLM reasoning over large graphs. Papers **using the released graph+embedding dataset** are "highly encouraged" but not required.

**Strategic read:** the paper track is $35k over ~5 awards for a field ~13x smaller than the main track. If you are doing genuinely novel work on the shipped graph/embeddings, the expected value per unit effort is plausibly higher than fighting for 3rd in the main track. Winners are highlighted at a Google-hosted event (e.g. a NeurIPS expo workshop).

---

## 4. Timeline and critical path

| Date (2026) | Event | Days from 12 Oct |
|---|---|---|
| 23 Sep | Competition start | −19 |
| **12 Nov** | **Paper submission deadline** | **+31** |
| **25 Nov** | Entry deadline / team merger deadline / kernels publishing disabled | **+44** |
| **2 Dec** | **Final submission deadline** | **+51** |

Critical path, honestly: with **1 submission/day** and a **1-pending cap**, you have roughly **40 usable scoring runs** before the deadline, and each costs 12–46 hours of wall clock *before* you learn anything. That is the real constraint on iteration speed — not GPU hours. **Plan your experiment queue backwards from 2 Dec and assume ~2 days of latency per scored run.**

---

## 5. The task and the dataset

### 5.1 Data anatomy [VERIFIED: page `data-description`]

**`tasks.jsonl`** — 129 public development tasks. Fields: `instance_id` (e.g. `fastapi_11194`, `rich_3454`), `repo`, `base_commit`, `problem_statement`, `hints_text`, `patch` (gold fix), `test_patch` (verification tests), `created_at`.

Public repos: **fastapi/fastapi, Textualize/rich, psf/requests, encode/httpx**.

| Directory | Contents |
|---|---|
| `snapshots/` | 129 git working trees frozen at `base_commit`, **forward history stripped** so `git log`/`git status`/`git diff` cannot leak the fix |
| `graphs/` | 129 NetworkX AST call/dependency graphs (JSON); 256 files via hard links to 127 commit-named copies. Nodes = fully-qualified symbols with source text; edges carry `type` (e.g. `calls`) and a multigraph `key` |
| `embeddings/` | 129 `.npz` archives; per node a `float32` **256-d** vector. Powers `search_similar_code` |
| `wheels/` | **124 pre-compiled offline wheels** for fastapi, starlette, pydantic, requests, urllib3, rich, httpx, httpcore, pytest + transitive deps; mounted read-only at `/wheels` |
| `docker/` | `Dockerfile.sandbox`, `Dockerfile.public`, and Python 3.13 shims `imp.py`, `telnetlib.py` (legacy modules removed in 3.13) |
| `sandbox/setup.py` | Detects `pyproject.toml`/`setup.cfg`/`requirements.txt`, resolves offline wheels, editable-installs, then makes a **clean baseline git commit** so `git diff HEAD` captures only the agent's edits |
| `sample_submission/` | Ready-to-run baseline ADK package demonstrating YAML schema, multi-agent delegation, **multi-LoRA routing** |
| `HARNESS_README.md` | Technical guide to `swegemma`, `adk-submission`, `adk-eval-core`, the two-container sandbox lifecycle, tool signatures, context compaction, local CLI eval |
| `submission.parquet` | Produced at scoring: `id` + `prediction` (unified diff, or `NO_PATCH`) |

### 5.2 How the tasks were built [VERIFIED: page `data-description`]

Mine PRs that touch both `.py` logic and tests → link to the original issue text → filter out refactors/doc-only/large automated changes → **two-phase execution verification**:

- **Fail-to-Pass (baseline):** apply `test_patch` to `base_commit` *without* the fix → tests **must fail**.
- **Pass-to-Pass (solution):** apply `patch` + `test_patch` → full suite **must pass cleanly**.
- **Near-completion filter (test set only):** a larger frontier model must pass the case, or come **within one test case** of passing.

**Test set: ~120 tasks from private repositories, split evenly public/private.** Staff confirmed "the test set draws from private repositories not available publicly" and that "every task in the test set is solvable and validates at 100% with a gold patch." [VERIFIED: staff post in thread 744951, 747248]

### 5.3 The public dev set is *not* a reliable proxy

This is the largest methodological trap in the competition:

- Running the **gold patch** locally resolves only **~43 of 129** public tasks — 61 of 67 fastapi failures traced to a missing `typing_inspection` dependency (plus missing `dirty_equals`, `inline_snapshot`). [REPORTED: threads 744370, 743973, 747248, 744259]
- On **4 tasks an empty patch resolves** (`requests_7309`, `requests_7315`, `requests_7427`, `rich_3468`) — so "resolved" cannot distinguish a fix from no change on those. [REPORTED: thread 747248]
- Staff acknowledged the training tasks need fixing; the **test set** validates at 100%. [VERIFIED: staff post]
- CV↔LB correlation is poor: one competitor's CV of 0.211/0.237/0.316/0.289 mapped to public LB of 0.10/0.08/0.03/0.05 — *anti-correlated*. Others reported 0.20 CV → <0.12 LB. [REPORTED: thread 744319]

**Implication:** build an *honest* local harness (exclude the broken/empty-patch tasks, pin the right wheelhouse, use the official verifier) and expect only weak ordering signal from it. Do not over-fit CV.

### 5.4 Hidden-task characteristics worth designing around

- The prompt's **"Workspace Layout" section omits the source package in 115/129 tasks**, and the **"Code Intelligence Tools" section advertises keyword search — which returns 0 results in practice**. On all 129 public tasks Gemma called `search_similar_code` 142 times across 91 tasks and **140 of those calls returned nothing**. [REPORTED: threads 745220, 745028]
- Graphs contain **only `calls` edges and zero `async def` nodes** — 0 of 57 async functions in fastapi's package, 0 of 100 in httpx's async client are represented. Rich and requests are unaffected (no async). [REPORTED: threads 742911, 744040]
- Embeddings appear **near-collapsed**: mean random-pair cosine 0.78 (fastapi_14246) and 0.90 (rich_3905); 7–11% of pairs ≥0.99; only 2,635 distinct vectors among 3,619 nodes. [REPORTED: thread 744040]
- Some issues are **URL-pointer-only** (e.g. `rich_3471`) or have **hidden filename requirements** (`fastapi_15661`), which is brutal in an air-gapped sandbox. [REPORTED: threads 746944, 745695]

**Bottom line:** the advertised graph/retrieval advantage is currently *much weaker than the dataset description implies*. Exploiting that gap — by rebuilding the graph or working around it — is both an engineering opportunity and the clearest paper-track novelty hook.

---

## 6. Evaluation mechanics and scoring math

### 6.1 The metric

**Score = percentage of patched repositories that pass validation tests**, over the ~120 hidden tasks. PASS/FAIL per issue, exactly SWE-bench style: apply the agent's patch to the repo at base_commit, run that issue's validation tests, pass ⇔ resolved. [VERIFIED: page Evaluation]

### 6.2 The 12-hour budget — read this carefully

- The agent has **12 hours** to produce patches for **all ~120 tasks, inclusive of sandbox setup**, **excluding patch-validation time**. [VERIFIED: page Evaluation]
- The 12 hours cover **public and private tasks together in the same run** — you cannot spend the budget on the public half only. [VERIFIED: staff post, threads 746008 / 745805]
- Tasks are processed **sequentially**. [VERIFIED: staff post in thread 743063]
- **Default per-task limit is "no limit"**, but you may set limits in eval_config.yaml. The scorer reads **only four fields** from it. [VERIFIED: staff post in thread 743063]
- Hitting the 12-hour limit **errors the whole submission**; staff said a fix to score unfinished tasks as 0 was planned, then **reconsidered** ("not clear to me yet how to assign 0 to unanswered tasks in a way that is fair and consistent"). Assume the error behaviour still applies and set max_time_minutes as a failsafe. [VERIFIED: staff posts, threads 743063 / 745805]

Practical arithmetic: 12 h / ~120 tasks = **360 s/task average**. The community's calibration: **~5.5 minutes of model time per task is safe** on Kaggle's 4xL4, yielding a trajectory of **40–50 LLM+tool calls spanning 300–350k tokens** for successful passes. Kaggle's 4xL4 runs at roughly **3.8 s per model call with thinking off**. [REPORTED: Ayush Thakur, threads 746250 / 747857; Oleksii Zhukov, thread 746250]

### 6.3 What is *not* governed by the clock

Patch validation is excluded from the 12 hours. Competitors asked whether their timeout_seconds applies to the hidden verification run; staff said "patch verification generally shouldn't timeout". [REPORTED: thread 745805]

### 6.4 Concurrency and parallelism

- **Parallel tool calls are not supported.** Direct staff statement. [VERIFIED: thread 743964]
- ADK's ParallelAgent is reported broken in the pinned google-adk 1.36.1 (fixed in ADK v2.x upstream, google/adk-python issue #7324), so parallel sub-agents are not a viable lever as shipped. [REPORTED: thread 748287]
- Sandboxes appear to be **per-task, not shared** — competitors asked whether state persists between tasks; treat each task as a fresh container. [REPORTED: thread 745975]

---

## 7. The submission package

### 7.1 Layout [VERIFIED: page Evaluation]

~~~
submission.zip
├── agent.yaml                  # REQUIRED: root agent config
├── eval_config.yaml            # per-task time limits, call caps
├── configs/sampling.yaml       # optional, loaded via !include
├── prompts/system.md           # optional, loaded via !include
├── sub_agents/code_analyzer.yaml
├── adapters/<name>/{adapter_config.json, adapter_model.safetensors}
└── skills/<skill>/{SKILL.md, scripts/, resources/}
~~~

The config language is the **Google ADK Agent Config** spec ([adk.dev/agents/config](https://adk.dev/agents/config/)) with additional restrictions to prevent code execution outside a sandbox. Submissions are **compiled into ADK agents** for evaluation. adk-submission compiles without executing competitor Python — importlib is never used — and the tool/model/callback registries are **closed**. [VERIFIED: page Evaluation; REPORTED: thread 745774 citing HARNESS_README]

### 7.2 Model and adapter rules [VERIFIED: page "Model Selection, Budget, and Harness Rules"]

- You **must** use gemma-4-31b-it-qat-w4a16-ct for **every agent and subagent**.
- One or more **PEFT LoRA adapters** may be shipped under adapters/NAME/; reference with adapter: NAME on any LlmAgent. **Different agents may use different adapters** — multi-LoRA routing is an explicitly supported design (the sample submission demonstrates it).
- Staff later said they are **working on support for other models** (12B/E4B/E2B), but will **retain one model type per submission** — "no main 31b agent and 12b subagent". [REPORTED: staff post, thread 745805]
- Latest wheelhouse builds referenced by competitors: **vllm 0.19.1 (patched), adk-submission 0.2.13, swegemma 0.2.11**; wheelhouse versions have advanced to at least **v30**. Earlier builds: 0.2.12 / 0.2.7 (Sep 30). [REPORTED: threads 748287, 747519, 744331]
- Total submission size: staff quoted **3 GB** total (thread 743964) while the platform field reports a 20 GB zip limit — treat **3 GB** as the effective ADK-bundle budget and confirm against the current HARNESS_README. [REPORTED / UNCERTAIN]

### 7.3 The nine provided tools [VERIFIED: page "Model Selection..."]

| Tool | Signature / behaviour |
|---|---|
| run_command | /bin/bash -c inside /workspace |
| submit_patch | git add -N . then captures git diff HEAD |
| get_status | live budget consumption + patch status |
| read_file | 1-indexed inclusive line slicing |
| edit_file | old_string → new_string, optional allow_multiple |
| write_file | create/overwrite, auto mkdir -p |
| get_code_neighbors | neighbours of a symbol in the call/dependency graph |
| search_similar_code | top-k graph nodes by cosine similarity to a query |
| get_code_subgraph | induced subgraph over a node list |

Skills are directories with a SKILL.md carrying name: frontmatter; run_skill_script executes inside the **persistent** competition Docker container (sharing the filesystem with run_command and debiting the central budget); load_skill_resource reads domain-knowledge files.

### 7.4 What the harness will *not* let you do

Sandbox escape via ".." or symlinks is forbidden; only harness tools or agent_tool subagents can be requested; the callback registry is empty in the shipped adk-submission, so **there is no pre-submit hook** to hang a hard compile gate on — a competitor confirmed the instruction has to be a prompt request, not a guarantee. [VERIFIED: page "Model Selection..."; REPORTED: thread 745774]

---

## 8. The base model: Gemma 4 and the pinned checkpoint

Full detail with citations: [gemma4.md](../model/gemma4.md).

### 8.1 The family

Gemma 4 launched **2 Apr 2026** (Apache 2.0, a break from the old Gemma Terms) with E2B / E4B / 26B-A4B / 31B, text+audio+image input, >140 languages, 128K–256K context. A 12B was added ~Jun 2026; QAT checkpoints landed **5 Jun 2026**; a technical report exists (arXiv:2607.02770). Hosted gemma-4-31b-it and gemma-4-26b-a4-b-it exist on AI Studio / NVIDIA NIM / OpenRouter. [REPORTED: gemma4.md, with primary citations]

Official 31B instruction-tuned benchmarks: **MMLU-Pro 85.2 · LiveCodeBench v6 80.0 · Codeforces ELO 2150 · GPQA-D 84.3 · Tau2 76.9 · MRCR v2 8-needle @128k 66.4**. [REPORTED]

### 8.2 The pinned checkpoint, decoded

gemma-4-31b-it-qat-w4a16-ct = Gemma 4 31B instruct · QAT · **w4a16** (int4 weights, 16-bit activations) · **ct = compressed-tensors**.

From the shipped config.json: pack-quantized, int4 symmetric, **group_size 32**, activations null (so "A16" is literally BF16); **192 ignore entries** = the entire vision tower + lm_head + vision projection → a *mixed* checkpoint (int4 text linears, BF16 embeddings and vision tower).

- **23.27 GB** on disk; **~19.8 GB** in vLLM VRAM (vs 62.6 GB for the BF16 base).
- Architecture: **60 layers** (50 sliding-window @ head_dim 256, 10 global @ head_dim 512), 16 KV heads / 4 global KV heads, attention_k_eq_v, sliding window 1024, **262,144 positions**, tied embeddings, num_kv_shared_layers=0.
- Serving: vLLM auto-detects the quant config (no --quantization flag); SGLang supported; **llama.cpp/Ollama need a different Q4_0 GGUF**; bitsandbytes/torchao cannot read compressed-tensors.
- Hardware: Ampere/Hopper/Blackwell, MI300X, TPU. **T4 (sm75) and P100 (sm60) cannot run it at all** — no bf16, no int4 marlin kernels. **L4x4 is the only viable Kaggle target.** [REPORTED: gemma4.md]

### 8.3 Serving math on 4x L4 (96 GB)

- Weights ~19.8 GB VRAM. KV is dominated by the 10 global layers: **40 KB/token BF16** (20 KB/token fp8) → 1.34 GB @32K, 5.37 GB @128K, 10.74 GB @256K.
- Recommended: **TP=2 + fp8 KV + 32–64K context**; TP=4 for 256K. In-VRAM memory is less binding than *context*.
- Cold load ~5.5–6.5 min on one L4.
- Sampling defaults that circulate: temp 1.0, top_p 0.95, top_k 64; thinking via the think channel token; tool parsers --tool-call-parser gemma4 --reasoning-parser gemma4.
- **Do not plan on 256K contexts**: MRCR v2 @128k is 66.4%, so design for a 32–64K working context. [REPORTED: gemma4.md]

### 8.4 Fine-tuning: possible, but this is the highest-risk area

- Full fine-tuning of 31B on 96 GB is **impossible** (≈62 GB BF16 + grads + optimiser). **LoRA/QLoRA only** — and the competition's adapter slot effectively mandates it.
- Unsloth reports **31B QLoRA in ~22 GB**; a working community config is r=8, alpha=16, seq 512, attn_implementation="sdpa" (FlashAttention rejects head_dim 512).
- **Direct QLoRA on the packed w4a16 checkpoint** only became possible with Unsloth PR #11537 (merged **28 Sep 2026**). Before that, PEFT could not find "weight" and HF silently dequantised to BF16 in memory.
- **Proven alternative:** train LoRA on the BF16 sibling gemma-4-31B-it-qat-q4_0-unquantized, merge, and recompress with llm-compressor. A public reference exists with benchmarks within noise of the official w4a16 base. *But* recompression produces a full base model, and the submission only accepts adapters.
- **Critical trap:** [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059) — on a compressed-tensors int4 W4A16 base, **rank-32 all-layer LoRA adapters produce weak, non-reproducible outputs** (they differ across restarts at temp 0). Rank-8 last-8-layer and rank-16 were deterministic. LoRA × compressed-tensors is **absent from vLLM's documented LoRA/quantisation support matrix**. → **Keep adapter rank ≤16, and verify determinism on the harness engine twice at temp 0 before trusting any score.** [REPORTED: gemma4.md]
- Grad-norm spikes (~11,000) have been reported during 31B LoRA fine-tuning. [REPORTED]

**The single highest-risk unknown in the whole competition** is whether the official scorer reliably loads a PEFT adapter onto the compressed-tensors base — and the forum strongly suggests it has been broken for weeks (see §9.2).

---

## 9. Where the difficulty actually is — evidence from the field

### 9.1 The leaderboard says the task is hard, not saturated

Covered in §1.2. A 0.24 ceiling with 2,503 teams and a ~10-task medal bar means the field is fighting over single tasks, not percentage points of model quality.

### 9.2 The adapter path — the biggest open exploit

Trained LoRAs appear to be what separates the top of the leaderboard from the pack, *and* the path has been broken repeatedly:

| Symptom | Detail | Thread |
|---|---|---|
| Adapters **silently zeroed** | Gemma4 decoder layers double-registered; adapter loads but weights reset to zero | 743508 |
| Adapters **load but do not affect output** | With lora_B ~ N(0,1) on layer 0, base / test_lora / loud_lora produce identical text and logprobs within 1e-6, with or without CUDA graphs | 743508 |
| **KV-cache collapse** | With LoRA enabled, 4xL4 KV dropped to **7,600 tokens**; prompts beyond ~7.6K hung forever. ~99% of episodes exceeded 7,600 prompt tokens → LoRA submissions timed out on nearly every task regardless of adapter quality. Root cause: CUDA-graph specialisation (LoRA doubles graph capture) | 744331 |
| **Official sample submission FAILED** | Submitted byte-for-byte, it errored with no score | 743213 |
| **Size / rank limits**, max_loras / max_lora_rank sizing | Staff patched to size LoRA slots from the submission | 743964, 744331 |
| "Submitted v5 + a **zero** LoRA adapter … it failed with Kaggle Error; the same bundle without the adapter scores 0.13" | A zero adapter should be behaviourally identical to no adapter | 745364 |

Staff repeatedly confirmed fixes ("the zeroing fix landed in v23", "I will patch to set the loras parameters based on the submission"), and later tests found the KV fix helped but the *weights-still-don't-matter* problem persisted. **Treat adapter efficacy as unproven until you verify it yourself with a canary** (see §11.5). [REPORTED — the highest-value thing to independently confirm]

### 9.3 The graph tools — advertised vs reality

- search_similar_code returned **nothing on 140 of 142 calls** across the public tasks. [REPORTED: 745028]
- Embeddings near-collapsed (mean random-pair cosine 0.78–0.90; 7–11% of pairs ≥0.99). [REPORTED: 744040]
- Graphs have **no async nodes and only calls edges**. [REPORTED: 742911]
- A single search_similar_code call can blow the context window. [REPORTED: 744577]

Consequence: the naive "use the shipped graph" plan underperforms. The winning move is either (a) **build your own repo map / lexical+BM25 retrieval** over the snapshot (measured 61% top-5 / 74% top-10 localization accuracy), or (b) **re-derive the graph yourself** with async and richer edge types — a strong paper-track contribution.

### 9.4 Agent behaviour pathologies

- **Repetition loops**: the baseline repeats the same command up to **69 times**; one report saw 711 tool calls over 13 tasks with three tasks hitting a 100-call ceiling. Loop rates vary with temperature (0.2 → 3/10 tasks; 0.7 → 5/10) so looping is *not* a sampling artefact. [REPORTED: 745774]
- **Edit thrashing**: 18 edit_file calls on one file; one task regressed because the submitted patch **did not compile** (escaped quotes written into source). A prompt-level pre-submit compile step (py_compile && pytest -x -q) was present and *the model skipped it*. [REPORTED: 745774]
- **Prompt instructions stop binding once a run goes sideways** — both the read-loop rule and the verify-before-submit rule failed the same way. The concluded remedy: **cap the tool-call budget**, because it limits the blast radius when instructions stop working. [REPORTED: 745774]
- **Bad tool calls end the task and discard the patch** (staff promised a fix). [REPORTED: 745028, 745805]

### 9.5 Harness bugs and their status (as of 12 Oct 2026)

| Issue | Status | Thread |
|---|---|---|
| Thinking dropped between tool calls (vLLM ignored reasoning_content) | Fixed in wheelhouse | 744354 |
| Tool results double-JSON-encoded → edit_file old_string mismatches | Fixed 30 Sep; edit_file gained an escape-stripping fallback. Best measured fix is **raw-text** observations (0% edit failures vs 22% doubled, 62% single-encoded) | 744272 |
| Undeclared/misnamed tool call ends the task, discards patch | Fix promised | 745028, 745805 |
| Test-file reset before test_patch is a no-op | Fix promised | 744825, 745805 |
| LoRA zeroing / KV collapse | Partially fixed; adapter efficacy still doubted | 743508, 744331, 745364 |
| include_thoughts disabling reasoning instead of hiding it | Reported; workarounds circulate | 745059, 747914 |
| vLLM Gemma-4 tool-arg parser can loop forever on malformed arrays | Reported; fuzz repro published | 746336, 745138 |
| swegemma unpacked-wheel cache ignores the wheel set | Reported | 744029 |
| Wheelhouse dependency conflicts (typing_inspection, dirty_equals, inline_snapshot, python-multipart) | Partially fixed | 744370, 743973, 745850, 745249 |
| Starter notebook fails on some builds (missing swegemma.models.discovery; cp312 wheels on a py3.13 runtime) | Community workarounds | 743419, 745699 |
| **Queue delays** | ~33 h on 10 Oct; later reported 22–46 h | 747519, 748443 |

**Strategic reading:** the harness is a moving target that has been patched *repeatedly mid-competition* (wheelhouse v23 → v25 → v28 → v29/v30). Any plan that depends on a specific harness behaviour must be re-verified against the current wheelhouse, and any local-eval result more than ~3 weeks old is stale.

---

## 10. What the community is actually building

The kernel catalogue (60 public notebooks, sorted by votes) is itself a map of the solution space. Representative artefacts:

**Official and baseline**
- *Getting Started - Gemma 4 Developer Agent* — Ryan Holbrook (Kaggle staff), **1,240 votes, 1,657 forks, 13,333 views**. The reference notebook: launches vLLM via VllmServer, shows the ADK bundle, LoRA discovery, and local evaluation.
- *GEMMA: EDA, Baseline for a start* — romanrozen (221 votes); the "LB TOP 1" baseline that many teams forked, scoring 0.12 early then 0.08.
- *[0.10]: Gemma 4 Developer Agent Submission* (26 votes), *Gemma 4 Baseline | LB 0.24* (9 votes), *Gemma Developer Agent: 0.13 Submission* (17 votes) — published scoring anchors.

**Architecture families visible in titles**
1. **Budget-aware single agent** — "Budget-Fit Single Agent" (182 + 29 votes), "Budget - Aware Coding Agent v2" (18v), "Gemma 4 Apex: Budget-Fit Single Agent". This is the dominant, most-endorsed pattern.
2. **Graph-native multi-agent** — "Dual-Space Spectral Graph SWE Agent" (21v), "Gemma 4 AST Graph-Augmented SWE Multi-Agent System" (19v), "Graph Reasoning and SWE Engine" (3v). Attempts to make the shipped graph pay off.
3. **Repo-localization studies** — "grep Finds the Bug Only 30%" (2v), "Anatomy of a Fix" (17v), "The public leaderboard has exactly 58 tasks".
4. **Training-focused** — "KerasHub LoRA Training on TPU" (5v), "Can Gemma 4 Fix an Unseen Repo? | 31B QLoRA Study" (3v), "Measure Before You Tune" (74v).
5. **Failure-mode studies** — "What Took LB 0.12 → 0.24" (18v), "A 16384 Output Cap Refuses Long Prompts" (3v), "119 of 129 sound: the Gemma 4 grader, rebuilt" (5v).

**Open-source tooling released by competitors** [REPORTED]
- **gemma4-swe-kit** ([github.com/damsolanke/gemma4-swe-kit](https://github.com/damsolanke/gemma4-swe-kit)) — local-eval tooling that mimics the scorer's vLLM. Includes `g4kit-curate` (deterministic trajectory scoring/selection), `g4kit-render-distill --mask-error-turns`, `g4kit-train-mlx`, `g4kit-mlx-to-peft`, `g4kit-check-peft`, **`g4kit-canary` (checks that a LoRA adapter served by vLLM actually changes the logits)** and `tools/fuzz_vllm_parser.py` (reproduces 74 parser hangs). Ships a Kaggle dataset of **3,586 converted SWE-rebench OpenHands trajectories** (1,427 curated), generated by Qwen3-Coder-480B-A35B and licensed CC BY 4.0.
- **robust-edit** — a drop-in skill that makes edits reliable on Gemma 4 31B and keeps edited tests out of the submitted patch.
- **gemma-4-agent-instruments-kit** — names the attached wheelhouse build by file checksum and replays 314 code-graph calls, exposing that the *same* queries return 82 → 11 → 270 → 270 results across four wheelhouse builds. Reproducibility infrastructure.
- **gemma4-swe-kit's canary concept is the single most reusable idea here**: prove your adapter changes logits before you spend a submission slot on it.

**Rules on training data** [REPORTED]: staff confirmed "Training on gemma-4-31b itself is fine", and later that trajectories from **other open models are permitted**. The 46-vote "Clarification on distillation from external LLMs" thread was resolved by a staff answer permitting both cases. **Caution:** the rules' Data Security clause forbids transmitting Competition Data to parties not participating in the competition — so routing task data through a third-party API (e.g. DeepSeek) is legally risky; use only data you generate or public corpora.

---

## 11. Strategy playbook

Synthesised from the competition mechanics, the leaderboard distribution, the forum measurements and the SWE-agent literature ([priorart.md](../literature/priorart.md)).

### 11.1 Architecture: a budget-aware pipeline, not a wandering agent

The evidence points one way:

- Frontier teachers **do not** beat Gemma 4 31B inside this harness → long-horizon judgement is *not* where the points are.
- The model **loops** and **skips its own verification rules** once a run degrades → free-roaming ReAct is negative-value at this model size within 5.5 min.
- Agentless-style fixed pipelines matched or beat every open agent scaffold on SWE-bench Lite **at a fraction of the tokens** and are trivially time-budgetable.

**Recommended shape:**

1. **Localise (cheap, deterministic, non-LLM where possible).** Build a repo map from the snapshot: tree-sitter/AST symbol index + BM25 over symbols and file paths + the issue text's identifiers. Fusion of grep + BM25 measured **61% top-5 / 74% top-10** file-localisation accuracy — far better than the shipped embedding tool.
2. **Rank and narrow** to 3–8 candidate files; then LLM-narrow to a function/symbol.
3. **Repair** with a bounded ReAct loop restricted to the candidate region, with a hard ceiling on tool calls and a forced `submit_patch()` at the end.
4. **Verify**: syntax check (`py_compile`), then run the *closest existing test path* as a regression oracle. The hidden `test_patch` is unavailable, so this is a regression guard, not a resolution oracle.
5. **Always submit a patch.** Score is binary; an empty patch is a guaranteed 0 and a near-miss sometimes passes.

Sub-agents: ADK supports them, but **ParallelAgent is broken** in the pinned version and parallel calls are unsupported. Use 2–3 *sequential* roles at most (e.g. a read-only analyser as an `AgentTool` with a different LoRA, per the sample submission).

### 11.2 Budget policy — the highest-certainty lever

120 tasks, 12 hours, sequential, and an overrun **errors the entire submission**.

- Set `max_time_minutes` per task as a failsafe (a moderate value is explicitly advised by staff), plus a hard `max_tool_calls` cap. Capping calls demonstrably beat prompt wording for containing loops.
- Design around **~5.5 min/task** of model time and ~**40–50 calls / 300–350k tokens** for a *successful* trajectory.
- Successful runs "succeed fast and fail slowly": an agent still flailing at call 40 is very unlikely to recover. **Early-stop and submit what you have.**
- Reserve budget explicitly for setup: cold vLLM load is 5.5–6.5 minutes *once*, but per-task sandbox setup (offline pip install + baseline commit) is inside your 12 hours.
- The exotic-but-legitimate play — spend most of the budget on the first N tasks and let the rest score 0 — is **not yet confirmed as safe** (staff were reconsidering it), and it wrecks your private-split score. Don't.

### 11.3 Context engineering

- Work at **32–64K** context, not 256K. Use compaction deliberately; note the reported bug that compaction could not trigger at a 32,768-token threshold.
- **Truncate every tool observation.** Output floods are why the harness double-encoded JSON mattered. Prefer raw text over nested JSON; the community's controlled experiment found raw-text observations gave **0%** edit failures vs 22% (doubled) and 62% (single-encoded).
- Never let `search_similar_code` return unbounded output (one call can blow the window) — restrict k and post-filter.
- **Do not rely on the shipped keyword-search instructions** in the default task template; they return nothing. Replace the "Code Intelligence Tools" section of your prompt with your own retrieval description.

### 11.4 Training: how to actually get a working adapter

1. **Decide the route** (see §8.4): packed-INT4 QLoRA (Unsloth ≥ 28 Sep 2026) or BF16-sibling LoRA + recompress. Both must end as a *PEFT adapter directory* under `adapters/`.
2. **Keep rank ≤16** and consider partial layer coverage — vLLM #50059 shows rank-32 all-layer adapters on compressed-tensors int4 produce weak, non-reproducible output.
3. **Data**: SFT on verified trajectories. Public open corpora exist (e.g. the converted SWE-rebench OpenHands trajectories, CC BY 4.0), and the sky is the limit if you generate your own rollouts — but **generate them with the correct harness tool format** and mask error turns.
4. **Small, targeted adapters may beat big ones.** The sample submission ships rank-4 adapters on `q_proj`/`o_proj`. Given the harness's LoRA bugs, the marginal adapter should be as small as it can be while changing behaviour.
5. **Multi-LoRA routing is supported** — a read-only "analyser" adapter plus a "patcher" adapter is an explicitly signposted design.

### 11.5 Validation: build a canary, then trust nothing else

In priority order:

1. **Adapter canary** — serve your adapter through the *same* VllmServer config the scorer uses, and prove that logits/outputs change versus the base and are **deterministic across two restarts at temp 0**. If you cannot show this, do not ship the adapter.
2. **Honest local grader** — official verifier, current wheelhouse, gold-patch control, and **exclude the 4 empty-patch-resolves tasks** and any task whose gold patch fails locally. Expect weak CV↔LB correlation regardless.
3. **Ablate on the metric that matters**: tasks resolved, not CV percentage. With 58 public tasks, **1 task = 0.017 LB**; differences under ~2 tasks are noise (a competitor measured 3/10 vs 1/10 on identical reruns).
4. Track **which tasks** flip, not just the total — it tells you whether a change is real.

### 11.6 Submission operations

- **1 submission/day + 1 pending.** Queue delays have run 22–46 h. That means a scored result can take *two days*; plan ~40 usable runs and queue experiments accordingly.
- Infra failures ("Kaggle Error", "Notebook Threw Exception", GPU outages) **consume your daily slot** — they have not been reliably refunded. Submit your highest-value candidate early in the day, not at the deadline.
- **Validate the zip locally first**: `agent.yaml` at the zip root, UTF-8 no BOM, no path traversal, adapters/skills resolvable, and compile via the official CLI.
- **Do not leave identity verification to the end** — it is mandatory and can lock you out of entry.
- **L4x4 quota is scarce and costs 2x**. Book GPU time for scheduled experiments; don't burn it on notebook debugging.

---

## 12. Infrastructure reality check

| Constraint | Reality | Impact |
|---|---|---|
| L4x4 availability | Sustained shortage; a 25-vote thread asked hosts to "pause Gemma 4 for 24 days"; sessions queued 3–13 h | Expensive to iterate |
| Quota cost | L4x4 consumes GPU quota at **2x** T4x2/P100 | Fewer sessions |
| Internet | **Disabled** on L4 sessions and at scoring | Everything must be offline; no hosted models at eval |
| T4/P100 | Cannot even run the pinned int4 checkpoint | Dead end |
| Submission queue | 22–46 h, 1 pending | ~40 usable scoring runs before 2 Dec |
| Daily limit | 1/day; infra errors may consume it | Disproportionate cost of failed runs |
| Judge submissions | Only **2** final selections | Preserve two strong, diverse candidates |
| Prize realism | $65k total, 3 paid places, 2,503 teams | EV is low unless you are genuinely differentiated |

One forum thread put it bluntly: "The $65k prize is cheaper than the GPUs you need to win it." For most entrants the rational goal is the **paper track ($35k over a ~194-team field)** plus a public write-up, with the LB as validation.

---

## 13. Paper-track strategy

Given §12, the paper track is where most teams should place a serious second bet. It is explicitly non-archival and the reward weights *novelty and verifiability* over leaderboard position.

**Highest-value paper angles, ranked:**

1. **Rebuilding the code graph.** Document that the shipped graphs omit async functions and all non-call edge types, and that the 256-d embeddings are near-collapsed (cosine 0.78–0.90). Then contribute a corrected, publicly released graph + embedding pipeline with an ablation showing the localisation gain. This directly matches two encouraged topics ("Code Comprehension", "Graph Reasoning") and uses the shipped dataset.
2. **Budget-aware agent control as a policy.** Per-task time allocation under a global wall-clock budget is almost unstudied publicly, yet it is *the* binding constraint here. A clean study of allocation policies (uniform / confidence-weighted / early-stop) with measured resolve-vs-budget curves is novel, cheap, and highly verifiable.
3. **Verifier selection with no gold tests.** Execution-free + self-consistency + regression-oracle verifiers on a private-repo distribution. R2E-Gym showed 34% → 51% purely from inference-time selection — reproducing and ablating that offline is publishable.
4. **LoRA on a QAT compressed-tensors base.** A rigorous study of what actually breaks (vLLM #50059 at rank 32, adapter non-determinism) with a reproducibility harness would be both novel and immediately useful — the community currently *guesses*.
5. **Mechanistic failure taxonomy of small-model SWE agents.** 69-fold command repetition, edit thrashing, instructions that stop binding under stress — with measured rates and a fix that caps blast radius rather than pleading with the prompt.

**Format discipline:** 3,000 words max, Kaggle Writeup with the required sections, optional public notebook, optional arXiv-ready PDF via Public Project Link. **Unsubmitted drafts do not count.** Ship by **12 Nov**.

---

## 14. Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Adapter silently has no effect on the scorer | **High** (multiple reports) | Fatal for a LoRA strategy | Logit canary + determinism test; keep a strong no-adapter fallback bundle |
| Harness changes mid-competition invalidate local results | High | High | Pin the wheelhouse version per experiment; re-verify before every submission |
| 12-hour overrun errors the whole submission | Medium | Fatal | Conservative `max_time_minutes` + `max_tool_calls` failsafes |
| Queue/infra failure eats the daily slot | High | Medium | Submit early in the day; keep a validated fallback candidate |
| L4x4 unavailable when needed | High | Medium | Schedule experiments; keep a CPU-only packaging pipeline |
| Over-fitting the broken public dev set | High | High | Exclude empty-patch/gold-failing tasks; track per-task flips |
| Identity verification / eligibility blockers | Low | Fatal | Do it now; check country eligibility |
| Rules breach on external data (Data Security clause) | Low | Fatal | Use public corpora or self-generated data only |
| Rank >16 adapter quality/non-determinism | Medium | High | Cap rank; ablate rank explicitly |

---

## 15. Open questions worth resolving next

1. **Does a trained adapter actually change scorer outputs today?** The single most decisive experiment. Use `g4kit-canary`-style logit comparison against the current wheelhouse.
2. **What are the four `eval_config.yaml` fields the scorer reads**, and what are the current documented rank/size limits? Read the current `HARNESS_README.md` — the answers have been superseded repeatedly on the forum.
3. **Is the 12-hour overrun scored as 0 yet?** Staff explicitly reconsidered; the answer changes the optimal budget policy.
4. **Are the hidden tasks drawn from the same four repos or different private repos?** Staff said "private repositories not available publicly"; whether the *technology stack* is similar determines how much the public dev set transfers.
5. **Does the hidden set use the same broken graph/embedding pipeline?** Staff were asked; no public answer found. If yes, a rebuilt graph in your *submission* (as a skill resource) is a legitimate edge.
6. **What is the actual L4x4 decode throughput for this checkpoint?** All published numbers are for 3090s/H100s/DGX Spark; the 15–35 tok/s estimate is inferred.
7. **Exact medal/prize thresholds at the final deadline** will shift; today's gold ≈ 12/58 is provisional.

---

## 16. Method, limitations, and sources

### Method

Kaggle's public pages are client-rendered and expose no text to a plain HTTP fetch. To get primary content I used Kaggle's internal gRPC-web-style JSON services found in its own `app.js` bundle:

- `competitions.CompetitionService/GetCompetition` — metadata, prizes, deadlines, team counts
- `competitions.PageService/ListPages` — **full text of every overview/evaluation/data/rules page**, for both the main competition and the paper track
- `competitions.LeaderboardService/GetLeaderboard` — all 2,503 public rows with scores and medals
- `discussions.DiscussionsService/GetTopicListByForumId` + `GetForumMessagesInTopic` — **all 183 forum threads and ~381 comments** (including nested replies)
- `kernels.KernelsService/ListKernels` — the 60-notebook catalogue

Raw extracts are saved under [evidence/](../../evidence/), including [forum_full_digest.md](../../evidence/forum/full_digest.md), [main_data-description.md](../../evidence/competition-pages/main/data-description.md), [main_rules.md](../../evidence/competition-pages/main/rules.md) and the leaderboard JSON.

### Limitations

- Kaggle's API **does not expose the body of a thread's first post** anonymously (`BatchGetForumMessages` requires the `forumTopics.get` permission). For threads with zero replies I therefore have the title only; titles are quoted verbatim where used. Everything else — staff answers and competitor measurements — was captured in full.
- ~113 threads initially hit rate limits and were refetched selectively; two (742807, 743506) remain title-only. Thread 742807 (46 votes, "Clarification on distillation from external LLMs") is the notable gap; its resolution is nonetheless corroborated by staff answers in 746046 and 743964.
- Competitor-reported measurements are marked **[REPORTED]** and are not independently reproduced here.
- Kaggle's model/leaderboard figures were read on **12 Oct 2026** and move daily.

### Primary sources

- Competition: [overview](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview) · [evaluation](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/evaluation) · [data](https://www.kaggle.com/competitions/gemma-4-developer-agent/overview/data) · [rules](https://www.kaggle.com/competitions/gemma-4-developer-agent/rules) · [discussion forum](https://www.kaggle.com/competitions/gemma-4-developer-agent/discussion)
- Paper track: [overview](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/overview) · [submission requirements](https://www.kaggle.com/competitions/gemma-4-developer-agent-paper/overview/submission-requirements)
- Model: [gemma-4-31b-it-qat-w4a16-ct](https://www.kaggle.com/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct) · [Hugging Face card](https://huggingface.co/google/gemma-4-31B-it-qat-w4a16-ct) · [technical report arXiv:2607.02770](https://arxiv.org/abs/2607.02770)
- Harness stack: [ADK Agent Config](https://adk.dev/agents/config/) · [vLLM Gemma 4 recipe](https://docs.vllm.ai/projects/recipes/en/latest/Google/Gemma4.html) · [vLLM #50059](https://github.com/vllm-project/vllm/issues/50059) · [Unsloth Gemma 4 training guide](https://unsloth.ai/docs/models/gemma-4/train)
- Background: [SWE-bench arXiv:2310.06770](https://arxiv.org/abs/2310.06770) · [SWE-agent arXiv:2405.15793](https://arxiv.org/abs/2405.15793) · [Agentless arXiv:2407.01489](https://arxiv.org/abs/2407.01489) · [AutoCodeRover arXiv:2404.05427](https://arxiv.org/abs/2404.05427) · [R2E-Gym arXiv:2504.07164](https://arxiv.org/abs/2504.07164) · [SWE-Search arXiv:2410.20285](https://arxiv.org/abs/2410.20285)
- Secondary: [AI Wiki entry](https://aiwiki.ai/wiki/gemma_4_developer_agent_competition) · [Nahornyi AI Lab primer](https://nahornyi.ai/en/news/gemma-4-developer-agent-competition)

---

*Companion deep dives: [gemma4.md](../model/gemma4.md) · [harness.md](../harness/harness.md) · [priorart.md](../literature/priorart.md)*


---

# Addendum A — Harness stack: verified specifics and corrections

Everything below comes from [harness.md](../harness/harness.md), which reverse-engineered the competition's own Python stack (`swegemma`, `adk-submission`, `adk-eval-core`), the Google ADK source, the public **Gemma 4 Developer Agent Wheelhouse** dataset, and competitor thread reproductions. Where these items conflict with §7 above, **this addendum wins**.

## A.1 Corrections to §7

| Item | Correction |
|---|---|
| Tool count | **Nine** predefined tools (run_command, submit_patch, get_status, read_file, edit_file, write_file, get_code_neighbors, search_similar_code, get_code_subgraph). Tool registration is **unconditional** — the graph tools are always bound to the model, even when they cannot work. |
| Submission size | The harness validator enforces **3 GiB total** (sum of *uncompressed* entry sizes). The 20 GB platform field does not bind. |
| Skill resource directory | ADK's `load_skill_resource` accepts only paths under **`references/`, `assets/` or `scripts/`**; anything else returns `INVALID_RESOURCE_PATH`. The overview's `resources/` example is misleading — put domain knowledge in `references/`. |
| `!include` | **Not an ADK feature.** ADK loads YAML with `yaml.safe_load` and has no include tag; the competition compiler pre-processes `!include` before handing YAML to ADK. |
| Model naming | Stock ADK Agent Config is Gemini-only; the competition compiles to class **`SandboxedLlmAgentConfig`** and rewrites `adapter: <name>` into a LiteLLM id **`openai/<name>`**. `swegemma` never starts the server — the endpoint comes from env vars (`MODEL_PROXY_URL` / `LITELLM_API_BASE` / `LOCAL_INFERENCE_URL` / `OPENAI_BASE_URL`), and the serving side must register the adapter as a vLLM LoRA module. |
| Callbacks | Resolve by name from a `CallbackRegistry` that is **empty** in the shipped `adk-submission`: callbacks are effectively unavailable, so **there is no pre-submit hook**. Prompt wording is the only lever for enforcing a compile gate. |
| Extension allow-list | Every non-directory entry's suffix must be in `ALLOWED_SUBMISSION_EXTENSIONS` (value not published). The reference bundle contains only `.yaml`, `.md`, `.json`, `.safetensors` — **a loose `.py` helper is suspect**; keep Python inside `skills/*/scripts/`. |

## A.2 `eval_config.yaml` — the exact interface

The scorer reads **exactly four fields**, defaulting to *no limit*: `timeout_seconds`, `max_tool_calls`, `max_time_minutes`, `max_turns` (falling back to `max_llm_calls`). It accepts either a top-level mapping or one nested under `evaluation:`. Reference defaults in the host notebook: `timeout_seconds=300`, `max_tool_calls=100`, `max_time_minutes=60.0`, `max_turns=None`. The shipped `sample_submission` uses far tighter values: **10 tool calls / 1 minute / 50 turns / 60 s command timeout**.

**Note:** the local CLI (`swegemma eval`) does **not** read `eval_config.yaml` — only the Kaggle scoring path does. Local budgets come from CLI flags.

## A.3 Context, compaction and output limits

| Parameter | Scored/reference value |
|---|---|
| Serving window (`max_model_len`) | **32,768** tokens; admission requires `prompt + requested_output <= 32768` |
| `ContextCacheConfig` | min_tokens 2,048 · ttl 1,800 s · cache_intervals 10 |
| `EventsCompactionConfig` (notebook) | compaction_interval 15 · overlap_size 2 · **token_threshold 14,336** · event_retention_size 5 |
| `EventsCompactionConfig` (`HARNESS_README`) | compaction_interval **5** — unresolved contradiction with the notebook's 15 |
| `run_command` output | truncated at ~**5,000 characters** |
| `read_file` | capped at **150 lines / 10,000 characters** — window explicitly |
| `search_similar_code` | was unbounded (context bomb); capped to `max_stdout_chars` on 30 Sep |

Practical consequence: with `max_output_tokens: 16384`, keep prompts under ~16k; with 8,192, under ~24.5k. **Compaction cannot trigger at the context limit, and overflow discards the patch** — call `submit_patch()` before long reads.

## A.4 The graph tools — the decisive correction

This changes the strategy in §9.3 and §11.1:

- **`search_similar_code` does not embed your query.** It resolves the query string against *existing symbol keys/suffixes* in the embedding archive and returns nearest neighbours. It takes a **symbol name, not an issue description**. The default task prompt's "Code Intelligence Tools" section told the model to search by keyword — which structurally cannot work (140 of 142 calls returned nothing).
- **Half the graph/embedding files download as 0-byte.** 129 of 256 graph files and 129 of 256 embedding files are empty because zip cannot store the hard links. Exactly one readable copy survives per commit, sometimes under a *different task's* name. Combined with the "tools only enabled when files exceed 100 bytes" check, this silently disables all three graph tools for many tasks. **Repair the siblings before any local run.**
- **Nodes carry source text.** Each node has `text` = the full source of that definition, so a graph tool can hand you code, not just names.
- **Only `calls` edges exist**, no import/containment edges, no module-level nodes.
- **`async def` functions are absent** (0 of 305 audited). The host reportedly confirmed this is intended and that **none of the private-repo test tasks touch `async def`** — so the graph tools remain usable for the *scored* set, but not for local FastAPI/httpx development.
- **Graph-tool reliability changed mid-competition**: 82 of 314 calls non-empty before 30 Sep, **11** after, **270** after the 8 Oct fix. Each answer is now ~5.8k characters — enough to eat the context budget. **Always fingerprint the wheelhouse build with any measurement.**
- **`edit_file` argument loss is common**: 105 of 524 calls in one public run failed with "mandatory input parameters are not present" (returned by ADK *without* running the tool), 85 of them from 6 tasks, often byte-identical resends.
- **Skill scripts can kill a task**: Gemma sometimes called `run_skill_script` with `file_path` as a JSON **list**; ADK then raised `AttributeError`, which escaped to the agent runner and ended the task as "Sandbox execution error" with an **empty patch** — even if `submit_patch` had already succeeded (33 of 960 task-runs, ~3%, always on a first skill call or the first call after compaction). **Mitigation:** make the first action a normal tool call, never a skill script; keep skill invocations short and repeated.

## A.5 Sandbox and packaging engineering

- Image `swebench-sandbox:latest` (python:3.13-slim base): Python 3.13.15, pytest 9.1.1 + pytest-timeout, git 2.47.3; enforced as `--memory=4g --cpus=2`; `/wheels` mounted read-only; `WORKDIR /workspace`.
- `sandbox/setup.py` pre-populates the container's site-packages and then runs `pip install --no-index --find-links=/wheels -e .`. With `--fast-path` it installs nothing (only adds `/workspace` via a `.pth`), so **bundled releases in site-packages can shadow your patched workspace** and version constraints are never resolved. This is the root cause of the local FastAPI gold-patch failures.
- **Wheel-cache bug:** the unpacked wheel set is cached at `/tmp/swegemma_sp_cache_v8/sp_base.tar`, keyed **only by the cache filename**. Add or replace wheels and nothing changes until you delete it. Two independent reports.
- **`submit_patch`** runs `git add -N .` then `git diff HEAD`: untracked scratch files, reproduction scripts and logs **leak into your submitted patch**. Clean the worktree, or keep scratch outside the repo. From the 8 Oct build, **edits to test files are dropped** from the submitted patch and the repo listing in the first prompt is pruned.
- The verifier restores protected test files with one bulk `git checkout HEAD -- ...`; a single missing pathspec can abort the whole restore (suppressed failure), so a modified tracked test may survive into verification.
- The wheelhouse ships as a public Kaggle dataset: **`metric/gemma-4-developer-agent-wheelhouse`** (~880 MB, ~42 files) containing `adk_submission-0.2.13`, `swegemma`, `adk_eval_core-0.1.0`, `google_adk-1.36.1`, `google_genai-2.11.0` and the vLLM stack. The competition dataset itself is ~524 files / 22.42 GB.
- The three libraries are **not on PyPI** (404 as of 12 Oct) and have **no official GitHub repo**; the only public local-runner reference is third-party (`JGM-droid/Gemma-coding-agent`). A **37-package headless install** suffices for the control plane, versus ~175 packages for a naive install.

## A.6 Revised bottom line

1. **Build in YAML, prompts, markdown skills and scripts — nothing else.** Tools, models and callbacks are closed.
2. **Mirror the host notebook's validation cell as a pre-submit gate**: open the zip, sum uncompressed sizes against 3 GiB, check every suffix against the allow-list, and run `compile_submission()` locally so a YAML error never costs a daily submission.
3. **Do local evaluation with `swegemma eval --sandbox docker`**, after deleting the wheel cache and repairing 0-byte graph/embedding siblings. Set budgets with CLI flags, not `eval_config.yaml`.
4. **Seed `search_similar_code` with exact symbols or not at all**; treat its hits as "inspect next", and keep `k` small.
5. **Ship a no-adapter bundle as your safe submission** until an adapter demonstrably clears a scored run. Given §9.2 and §A.4, the adapter path is still the frontier — and still unproven.

## A.7 Reference sampling configuration and a sourcing caveat

The organiser notebook's `configs/sampling.yaml` reference values are reported as: **temperature 0.2 · top_p 0.95 · max_output_tokens 16384 · thinking_config { budget 4096, include_thoughts true }**.

Two caveats worth carrying forward:

1. **`gpu_memory_utilization` differs between sources** — the notebook reference is **0.90**, while competitors quoting the *scorer's* server report **0.80**. Treat the scorer's value as unknown; measure KV headroom yourself.
2. **Sourcing.** Much of Addendum A derives from the organiser's Getting-Started notebook pulled through Kaggle's unauthenticated kernel API (`/api/v1/kernels/pull/<owner>/<slug>`, with the notebook JSON in `blob.source`). **I could not reproduce that fetch from this host** — it returned Kaggle's HTML shell rather than JSON, with and without `Accept: application/json` and `Referer` headers. The values are nonetheless **corroborated by independent competitor reports** (the `openai/<name>` adapter routing, the 3 GiB cap quoted by staff, the four `eval_config.yaml` keys quoted by staff, and the compaction-threshold contradiction reported in thread 744692). Treat Addendum A as **high-confidence but second-hand**, and re-derive it from the notebook yourself before making it load-bearing.

---

## Addendum B — Reproducibility checklist (do these before spending a submission)

1. **Fingerprint the wheelhouse** — record `filename size sha256` for every wheel; tool behaviour changed between builds without version bumps.
2. **Repair the data** — copy the readable sibling over the 129 empty graph files and 129 empty embedding files; verify each is >100 bytes.
3. **Rebuild an honest grader** — `swegemma eval --sandbox docker`, current wheelhouse, gold-patch control, broken/empty-patch tasks excluded.
4. **Canary the adapter** — prove it changes logits and is deterministic across two restarts at temp 0 on the same server config; otherwise ship without it.
5. **Validate the zip** — `agent.yaml` at root, uncompressed total < 3 GiB, every suffix on the allow-list, `compile_submission()` clean, no path traversal, no stray `.py` at top level, no scratch files that `git add -N .` would capture.
6. **Set all four budget fields** and keep the arithmetic under 12 h; put `get_status()` in the loop.
7. **Submit early in the day**, and keep a validated no-adapter bundle ready as the fallback.

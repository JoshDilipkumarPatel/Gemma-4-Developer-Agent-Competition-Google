# Claim ledger

Every claim this project wants to make, with its evidence and status. **Rule: nothing ships in a submission, a notebook, or the paper without a row here.**

Status: **VERIFIED** (primary artifact in this corpus) · **PARTIAL** (true but narrower than stated) · **UNVERIFIED** (plausible, no artifact) · **FALSE** (contradicted by the evidence).

---

## 1. The LoRA claims — the most consequential errors so far

| # | Claim as written | Status | What the evidence actually says |
|---|---|---|---|
| L1 | *"On vLLM 0.19.1 with gemma-4-31b-it-qat-w4a16-ct, LoRA adapters are **completely inert**. Base and adapter outputs 100% byte-identical."* | **FALSE as stated** | Thread 743508 is a **bug report titled "silently wiped"**, and **Ryan Holbrook fixed it: "The zeroing fix landed in v23 of the wheelhouse dataset (now on v25)."** The condition was **version-dependent**, not architectural. |
| L2 | *"Host Ryan Holbrook confirmed this is being investigated."* | **FALSE** | Holbrook **resolved** it (v23) and said *"It should be fixed in the most recent wheelhouse version."* "Being investigated" understates a closed bug. |
| L3 | *"Fawad07 & Abdul Muiz proved adapters are inert."* | **PARTIAL** | Fawad07 (8 Oct, *after* the fix): *"The adapter weights still don't change the model's output. **The cause now looks different from the double registration.**"* — an open residual, explicitly a *different* cause. Abdul Muiz's repro found **`/v1/models` listed only the base model** — the adapter was never registered; Holbrook replied that `discover_adapters` needs the **submission root**, not the adapter directory. |
| L4 | *"Adapters do not load and serve."* | **FALSE** | Pierre Baume, **wheelhouse v28**, 2026-10-04: *"a single rank-16 adapter **now loads and serves**. Prompts of 28k tokens complete and agent runs reach 25k-token prompts, so the 744331 hang is fixed."* The KV cache still drops 0.76x from CUDA-graph specialisation, with a proposed `cudagraph_specialize_lora: False` workaround. |
| L5 | *"No public confirmation of a scored run where an adapter changed the result."* | **VERIFIED** | Thread 745364 is titled exactly that question and has no confirming answer. Manojhmshetty's zero-adapter control **failed with Kaggle Error** while the identical bundle without it scored 0.13. |
| L6 | *"The leader (0.24) is running a prompt/skill-engineered configuration."* | **UNVERIFIED — do not repeat** | Pure assertion. No evidence about what the leader runs. The forum's own report says the opposite: *"the top of the leaderboard is dominated by those who trained LoRA's."* |

**Corrected statement, safe to publish:**
> *LoRA on this compressed-tensors int4 base has a documented, version-dependent failure history: adapters were silently zeroed in wheelhouse builds before v23, and a KV-cache hang existed before v28. Adapters now load and serve at rank 16. Whether an adapter changes a scored run remains publicly unconfirmed.*

**That is what the vLLM canary measures.** Run it before any LoRA claim, in either track.

---

## 2. Platform claims

| # | Claim | Status | Evidence |
|---|---|---|---|
| P1 | *"Requested more CPU, GPU or TPU resources" is caused by sub-agents spawning concurrent context buffers or TPU/P100 flags on L4.* | **FALSE** | Adapter-free, plain-YAML, 3 KB bundles hit it. One team's **byte-identical** zip scored 0.10 then failed. Holbrook: *"I think I've resolved this one."* UI label: *"Notebook Exceeded Allowed Compute."* It is platform capacity. |
| P2 | *"Submitting submission.zip directly bypasses notebook kernel quota limits."* | **FALSE** | A file submission still runs as a Kaggle-side scoring job, which is what lacked capacity. |
| P3 | Queue is ~33 h and 1 pending submission | **VERIFIED** | Thread 747519, staff-confirmed |
| P4 | Backslashes are dropped by the sandbox write path (`.adk_exec_*.py`) | **PARTIAL** | Consistent with the observed `SyntaxError`, and with the fix passing afterwards. The *mechanism* is inferred, not read out of the harness source. Cell 79 settles it by byte-auditing the file |
| P5 | The subprocess sandbox root is `<sandbox>/workspace`, not `/workspace` | **VERIFIED** | HARNESS_README describes the subprocess backend creating `swegemma_sandbox_<id>_/workspace` and rewriting shell references |

---

## 3. Leaderboard and benchmark claims

| # | Claim | Status | Evidence |
|---|---|---|---|
| B1 | Public LB is exactly **58 tasks**, 1 task = 1.724 pp | **VERIFIED** | Nine distinct display scores are exactly `floor(k/58*100)/100` for k=0..14 |
| B2 | 0.24 = 14 tasks; 0.17 = 10; median 0.12 = 7 | **VERIFIED** | Measured from the 2,503-row leaderboard |
| B3 | *"~4 tasks takes a team from median into the Top 10"* | **VERIFIED** | 7 -> 10 tasks moves from the 51.7th to the 11.9th percentile |
| B4 | SWE-bench Verified was retired on 2026-02-23 because >59.4% of failed instances had flawed tests | **PARTIAL — causality wrong** | It was retired for **contamination**. The **>=59.4% flawed-test** figure is a *separate* audit finding over the inspected failing subset. Do not merge them |
| B5 | MMLU-Pro 85.2 shows QAT-to-4-bit preserves benchmark scores | **PARTIAL** | 85.2 is the **BF16 31B** model-card number. The INT4 result is the amplified tool-name hallucination (2.5x) while the **aggregate** score looks lossless — from tau2-bench with AWQ, a different quantiser |
| B6 | `<|tool_call>` truncation *"causes the sandbox parser to crash"* | **UNVERIFIED** | The organiser documents the truncation and the 4096/16384 mitigation. "Parser crash" is not in the source |

---

## 4. Our own measurements

| # | Claim | Status | Evidence |
|---|---|---|---|
| M1 | repo-scout v2.3: **86.0% top-10, 44.2% top-1** | **VERIFIED** | Your own 129-task benchmark |
| M2 | Candidate-conditioned selection: **67.3% vs 46.7%** list order (**+20.6 pp**) | **VERIFIED** | Cell 72 |
| M3 | Content BM25 **88.4% recall@50** | **VERIFIED** | My run, all 129 tasks, 6.0 min on Kaggle |
| M4 | *"Content BM25 union reaches 92.2%"* as an achieved state on top of v2.3 | **PARTIAL** | 92.2% was measured against the **older 82.9%** lists. With v2.3 the overlap is larger and the gain is **unmeasured**. Send the v2.3 candidate lists and it is one pass |
| M5 | 67% single-file gold / 29% multi-file | **VERIFIED** | Independently: 91/129 tasks (70.5%) touch exactly one file |
| M6 | *"Two-file edit unlocks +9 points"* | **PARTIAL** | Upper bound, assuming all 11 convert **and nothing regresses**. Editing a second file on a single-file task risks PASS_TO_PASS, and scoring is binary |
| M7 | Embeddings are near-collapsed | **VERIFIED** | mean random-pair cosine **0.765**, 7.9% of pairs >= 0.99, 3,661/4,287 distinct vectors |
| M8 | Graphs contain no async function nodes | **VERIFIED** | 0 of 4,287 nodes begin `async def`; only `calls` edges |
| M9 | 12 of 20 budget deaths | **PARTIAL** | Real, but from the panel where the skill returned **zero candidates** and the agent fallback-grepped 520-file repos. A symptom, not a budget verdict |
| M10 | 0 edits / 0 submits across 20 tasks | **VERIFIED** | Cell 74 |

---

## 5. The strategic conclusion, restated

The report concludes: *"Pushing file retrieval from 86% to 99% will not win. The bottleneck is downstream editing."*

**That is premature**, and our own numbers say why:

~~~
retrieval 86.0%   ->   selection 67.3%   ->   ~56% localise
~~~

Localisation still loses **~44% of tasks**. Editing discipline is *also* a real bottleneck (arXiv 2603.24631), but the edit stage **has not yet been exercised at all** — Cell 74 shows 0 edits and 0 submits, because the skill never returned a candidate. "Editing is the bottleneck" cannot be concluded before a single edit has been attempted.

The defensible version: *localisation and editing are **both** gates, we have measured the first and not the second, and the second cannot be measured until Cell 79 is answered.*

---

## 6. What is genuinely strong in the report

- The **leaderboard arithmetic** is exactly right, including the 58-task denominator.
- The **literature pillars** are the correct ones: Agentless, SWE-agent, CodeR, OpenHands; Beyond Localization; Coherence Collapse; Large Language Monkeys / CodeMonkeys.
- The **anytime design** (free `get_status`/`submit_patch`, deadline triggers) follows the harness contract correctly.
- The **three-stage architecture** matches the evidence.
- The **4096 / 16384** pairing is the organiser's own recommendation.

Fix the six FALSE/PARTIAL claims above and this becomes a defensible plan.

## 2026-10-21 - the gold-patch taxonomy (nine measurable tasks)

Measured directly from data/competition/tasks.jsonl. No model, no GPU.

| quantity | value |
|---|---|
| total changed lines across nine | 94 |
| median changed lines per task | 4 |
| tasks with five lines or fewer | 6 of 9 |
| single-file tasks | 9 of 9 |
| single-hunk tasks | 8 of 9 |
| pure-insertion tasks | 0 of 9 |

| shape | count | tasks |
|---|---|---|
| GUARD/WIDEN - extend a condition | 3 | rich_3470, requests_7205, requests_7502 |
| ORDER - move a line or block | 2 | rich_2725, requests_7328 |
| ARGUMENT - add a kwarg at a call site | 1 | rich_3882 |
| BRANCH - restructure an if/else | 1 | rich_4079 |
| FEATURE - add a class + import | 2 | rich_3782, rich_3521 |

Claim: the shipped edit.md (1000 chars) is procedural and carries no prior about
fix size or shape. Intervention in cells/CELL-80-edit-prompt-diagnosis.py ranks
the five shapes smallest-change-first, gated behind APPLY.

## 2026-10-21 - measured results recorded

docs/paper/RESULTS-MEASURED.md now holds six measured findings with provenance:

| # | finding | check |
|---|---|---|
| R1 | the shipped retrieval skill never compiled; 0.17 was earned with grep | [VERIFIED] |
| R2 | the ADK executor shim (.adk_exec_*) ranks 1st on every task, ahead of the gold file (0.51818 vs 0.38333) | [VERIFIED] |
| R3 | the noise floor on a 9-task panel is 1 resolved task (identical trees, sha 1d65d4eb656f) | [VERIFIED] |
| R4 | gold patches: median 4 changed lines, 9/9 single-file, 8/9 single-hunk, 0/9 pure insertions | [VERIFIED] |
| R5 | 5 of 9 tasks hit the 270 s wall with no patch; the resolve used 7 calls, the deaths used 13-30 | [VERIFIED] |
| R6 | with retrieval live: 3 RIGHT REGION, 1 RIGHT FILE WRONG REGION, 4 NO PATCH, 0 WRONG FILE | [VERIFIED] |

The draft's pre-registration (k = 4/8/16 over 129 tasks, plus a 1,000-task synthetic set) has
not been executed and cannot be before 12 Nov. The honest framing is a measurement note.

## 2026-10-21 - LoRA reassessment from the updated dataset

Source: gemma-4-developer-agent (1).zip (20.9 GB, 524 entries). Extracted to data/newdata/.
Full write-up: docs/research/LORA-DEEP-RESEARCH.md

| finding | evidence | status |
|---|---|---|
| tasks.jsonl is byte-identical to the previous copy (1,984,455 B, 129 tasks) | direct comparison | [VERIFIED] |
| snapshots ship as 129 .tgz archives, 20.5 GB | zip listing | [VERIFIED] |
| the sample submission now ships adapters/main_lora and adapters/tool_lora | zip listing | [VERIFIED] |
| those adapters are untrained no-ops: lora_A random, lora_B all zero, 49.9185% non-zero bytes | byte-level read of the safetensors | [VERIFIED] |
| main_lora and tool_lora are byte-identical | same read | [VERIFIED] |
| official recipe is r=4, alpha=8 (scale 2.0), layer 0 only, q_proj+o_proj, 217 KB | adapter_config.json | [VERIFIED] |
| LoRA is first-class: per-agent routing, auto registration, max_lora_rank from detected ranks, < 3 GiB total | README 3.4 | [VERIFIED] |
| Cell 44F is entirely commented out (execution_count 49) so the 0.17 tree had no adapter | notebook source | [VERIFIED] |
| Cell 44F's own five checks would all pass on a zero-B adapter | its assertion block | [INFERRED] |
| the updated README documents --hf-overrides for the 12B, confirming the earlier diagnosis | README diff | [VERIFIED] |

Correction to the earlier 'LoRA is dead' verdict: that was formed against r=16-128 over all
seven projections. The official configuration is r=4 on one layer - about 50K parameters,
which 95 records can plausibly move. The blocker is proving the adapter has any effect, not
the data volume.

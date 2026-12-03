# Review of the roadmap — what holds, what doesn't

Reviewed 13 Oct 2026 against the primary sources in this corpus. Three claims will not survive contact with the evidence, and one of them would be actively dangerous in the paper.

---

## §1A — "Why the previous submission failed" — **WRONG, and it matters**

The claim is that *"requested more CPU, GPU or TPU resources than are available"* is triggered by agent design — sub-agents with unmanaged context buffers, unconstrained loop iterations, or TPU/CPU flags conflicting with the evaluation cluster.

**The forum evidence says it is platform-side, full stop.** From [evidence/forum/full_digest.md](../../evidence/forum/full_digest.md):

| Evidence | Source |
|---|---|
| *"a plain YAML bundle, no adapters and no LoRA, one model... It completed with no score"* | mahmoud al-ghraibeh |
| *"plain YAML bundle, no adapters... Our previous submission from the same pipeline scored 0.10"* | Carson Rodrigues |
| *"byte-identical to our submission 56574678 (same zip, sha256 e4e62d2d…), which scored 0.10"* — the identical bytes failed the second time | Pavel Nasovich |
| *"My previous bundle from the same pipeline (differing only in the thinking settings) scored 0.13 the day before, so this looks platform-side"* | Alperen ÖZ |
| **"I think I've resolved this one, but please let me know."** | **Ryan Holbrook, STAFF** |
| UI label shown to submitters: **"Notebook Exceeded Allowed Compute"** | AjitDaGeniusGuy |

**A byte-identical bundle cannot fail because of its own sub-agent topology.** The failure is non-deterministic, hit adapter-free 3 KB plain-YAML bundles, and staff fixed it on their side.

**Consequences for the plan:**
- Do **not** redesign the agent around this error. Nothing in the bundle caused it.
- It **consumed a daily slot** — several teams asked for slot restoration. It is worth asking, quoting the submission id.
- The correct response is **retry**, and submit **early in the day** so a failure still leaves room.
- The earlier claim that *"direct submission of submission.zip bypasses notebook kernel quota limits entirely"* is also wrong: a file-based submission is still executed as a scoring job on Kaggle's side, and that job is what ran out of capacity.

---

## §1B — "The LoRA falsification" — **OVERCLAIMED; do not publish this yet**

The report says: *"In vLLM 0.19.1 running on gemma-4-31b-it-qat-w4a16-ct, LoRA adapters are completely inert in the forward pass. When test adapters with random noise N(0,1) were loaded via adk_submission.VllmServer or LLM(enable_lora=True): Base Logprobs ≡ Adapter Logprobs (Δ < 1e-6)."*

**That is not what our own evidence shows.** I read the source of Cell 71: it loads the adapter with `PeftModel` + `AutoModelForCausalLM` + `BitsAndBytesConfig` — the **transformers + bitsandbytes** path. It never touches `VllmServer`. So the measurement establishes inertness **in the bnb path**, not in vLLM.

And the vLLM-path evidence in the forum is **version-dependent**, which is the opposite of an architectural law:

| Observation | Source |
|---|---|
| *"the PyPI vllm 0.19.1 wheel still fails at startup with 'Gemma4ForConditionalGeneration does not support LoRA yet'"* — LoRA not supported at all in the stock wheel | Carson Rodrigues |
| *"Only the patched vllm 0.19.1 in metric/...-wheelhouse adds SupportsLoRA"* | same |
| *"adapters load but are reset to zero"* — a **bug**, reported in 743508 | same thread |
| Staff: the zeroing fix **landed in a later wheelhouse build (v23)** | forum |
| vLLM #50059: rank-32 all-layer adapters on compressed-tensors int4 are weak and **non-reproducible**; rank 8–16 deterministic | vLLM tracker |

So "inert" describes **one broken build**, not the architecture. And the field observation contradicts it outright: the leaderboard is reported to be **LoRA-dominated**, and the top score is 0.24.

**What is actually supported:**
- LoRA on this compressed-tensors int4 base has a **documented, version-dependent failure history**, including silent zeroing.
- Rank must stay **≤ 16**; rank-32 all-layer is non-deterministic.
- Our own training (Cell 68: 25% vs 78.3% retrieval; Cell 70: 11/20 vs 9/20) shows a **recall-shaped LoRA is the wrong formulation** — that is a real, defensible negative.

**What must not go in the paper:** "LoRA is inert under vLLM W4A16." A paper claiming that, judged on *Verifiability*, is falsifiable in one afternoon — and the canary already exists to test it properly.

---

## Lever 1 — "repo-scout v2.3 (86.0%) + Content BM25 (92.2% union)" — **conflates two measurements**

The **92.2%** union was measured against the **older 82.9%** candidate lists in `gamma4-reranker-data`, not on top of v2.3. v2.3 is a better retriever, so its overlap with content-BM25 is larger and the marginal gain is **unknown**.

Correct framing: *"content-BM25 reaches 88.4% @50 alone, and unioned with the older 82.9% lists gives 92.2%. The union with v2.3 is at least 86% and at most ~93%; it is unmeasured."*

Send me v2.3's 129-task candidate lists and I will compute it exactly.

---

## Lever 2 — "+9 pp from the two-file edit" — **right lever, upper bound not estimate**

The reasoning is sound: 67% of gold patches touch one file, so a single-edit agent has a hard ceiling; 11 multi-file tasks already have all their files in the candidate list.

But **+9 assumes every one of those 11 converts and nothing regresses.** Editing a second file on a single-file task risks breaking PASS_TO_PASS — and the score is binary. The honest statement is *"at most +9, net of an unmeasured regression cost"*, and it must be measured with the paired design (adopt only on ≥2 tasks net).

Still the best structural lever available. Prompt patch: [submission/fixes/edit.md](../../submission/fixes/edit.md).

---

## Lever 3 — format and window — **correct**

`thinking_budget: 4096` with `max_output_tokens: 16384` is the organiser's own recommended pairing to avoid `<|tool_call>` truncation. The 2.5× INT4 tool-name hallucination figure is real (arXiv 2607.27275) though measured on tau2-bench with a different quantiser — cite it as related, not as our own result.

---

## Lever 4 — "12 of 20 budget deaths" — **a symptom, not a verdict**

Those deaths come from the panel in which the skill returned **zero candidates on all 20 tasks** and the agent fell back to grep on 520-file repositories. The budget design was not what killed those tasks; the missing retriever was. **Fix the skill, re-panel, then judge the budget.**

The mechanics quoted are right: `get_status` and `submit_patch` are free, and the harness auto-recovers an unsubmitted diff on normal finish / nudge limit / tool-call or turn exhaustion / timeout. But be aware **crash paths bypass the fallback** — which is exactly how patches were lost before.

---

## §3 — paper track — **one claim is not yet true, one is verified**

| Claimed asset | Status |
|---|---|
| Empirical falsification of PEFT on INT4 | **NOT SUPPORTED for the serving path.** bnb only. Run the canary first |
| Localisation as a gate | **Supported** — Beyond Localization (arXiv 2603.29067) plus our own numbers |
| Evidence packaging and allocation | **Designed, not yet measured** |
| Repaired graph with async edge types | **Not built.** It is a plan, not an artifact |
| Negative result on the collapsed 256-d embeddings | **VERIFIED** — measured mean random-pair cosine 0.765, 7.9% of pairs >= 0.99, 3,661/4,287 distinct vectors |

Paper-writing rule worth adopting now: **every claim gets a raw artifact beside it.** That is what the *Verifiability* criterion buys, and it is cheap while the work is fresh.

---

## Corrected action order

1. **Cell 79** — get the skill's full stderr. Nothing downstream is measurable without it.
2. **Submit today's slot**, early. Zero scored evidence is the dominant unknown, and §1A shows failures are platform-side and retryable.
3. **Re-panel** only after the skill returns candidates.
4. **Then** the two-file edit, judged net of regressions.
5. **Then** the retrieval union, once v2.3's lists are available.
6. **Canary before any LoRA claim**, in the paper or the submission.

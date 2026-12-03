# Adapter canary — documented experiment

Companion to [notebooks/adapter_canary.ipynb](../../notebooks/adapter_canary.ipynb).
**Status: designed, not yet executed.** Results go in §5 when the run completes.

*Documented as we go: this file is written to be directly reusable in the paper track's Methods section.*

---

## 1. Why this experiment exists

The competition is a post-training competition. The brief says *"post-train Gemma 4 to build autonomous software engineering agents"* and *"explore new fine-tuning and reinforcement learning techniques"*; the submission artifact is literally `adapters/<name>/adapter_model.safetensors`; and the leaderboard is reported to be LoRA-dominated.

But the adapter path has a documented history of **silent** failure on this stack:

| Reported failure | Source |
|---|---|
| Adapters silently zeroed (Gemma4 decoder layers double-registered) | forum 743508 |
| Adapter loads, weights present, output unchanged (logprobs identical within 1e-6) | forum 743508 |
| KV cache collapses to 7,600 tokens with LoRA enabled; prompts >7.6k hang | forum 744331 |
| `Kaggle Error` with an adapter where the identical no-adapter bundle scored 0.06–0.18 | forum 744331, 745364 |
| Rank-32 all-layer adapters on this compressed-tensors int4 base are weak and non-reproducible | vLLM #50059 |

**As of mid-October 2026 there was no public confirmation of a scored run in which an adapter changed the result.** Training is therefore gated on a measurement, not on an assumption.

## 2. Exact inputs

| # | Kind | Exact name to attach | Mount path | Role |
|---|---|---|---|---|
| 1 | Competition Data | `gemma-4-developer-agent` | `/kaggle/input/competitions/gemma-4-developer-agent` | reference adapter (`sample_submission/adapters/main_lora`) — we clone its tensor keys |
| 2 | Model | `google/gemma-4` → **`gemma-4-31b-it-qat-w4a16-ct`**, **version 2** | `/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2` | base model |
| 3 | Dataset | `metric/gemma-4-developer-agent-wheelhouse` | `/kaggle/input/datasets/metric/gemma-4-developer-agent-wheelhouse` | vLLM / swegemma / adk-submission |
| 4 | Dataset | `joshdilipkumarpatel/wheels` | `/kaggle/input/datasets/joshdilipkumarpatel/wheels` | 9 cp313 rebuilds (cp312 blockers) |
| 5 | Dataset | `joshdilipkumarpatel/tourch-off-cutless` | `/kaggle/input/datasets/joshdilipkumarpatel/tourch-off-cutless` | torch 2.10.0+cu128 cp313, matching vLLM |

**Not required:** `gamma4-reranker-data`, `train-wheels`, `gemma4dev-submission`.
**Notebook settings:** accelerator **GPU L4x4**, internet **off**.

## 3. Design

Two adapters are synthesised by cloning the **official sample adapter** — so every tensor name matches what vLLM expects — and replacing only `lora_B`:

| Adapter | `lora_B` | Correct behaviour | What it tests |
|---|---|---|---|
| `canary_zero` | all zeros | **identical to base** | that the harness is deterministic and the comparison is valid |
| `canary_loud` | `N(0, 0.5)` | **visibly different from base** | that LoRA weights reach the forward pass |

Serving uses the **same code path as the scorer**: `VllmServer(vllm_cfg, adapter_manifest=...)`, `enable_lora=True`, `max_loras=8`, `max_lora_rank=128`, TP=4, `max_model_len=32768`, parsers `gemma4`.

Measurement: one fixed prompt, `temperature=0`, `seed=1234`, comparing **generated text and the first 8 token logprobs** across base / zero / loud; then each request repeated to test determinism.

## 4. Pre-registered reading

Decided before the run, so the result cannot be rationalised afterwards:

| Observation | Verdict | Action |
|---|---|---|
| `base == zero` **and** `base != loud`, deterministic | **HEALTHY** | Training is worth the investment. Proceed to SFT; keep rank ≤ 16 |
| adapters absent from `/v1/models` | **FAIL at registration** | Fix adapter discovery first; nothing else matters |
| `base == loud` | **BROKEN** | Adapter served but not applied. Try: confirm the base is the compressed-tensors w4a16 checkpoint; reduce to rank 8 with `q_proj/o_proj` on layer 0; use the scorer's patched vLLM |
| `base != zero` | **INCONCLUSIVE** | Determinism is broken; the loud result is unreadable. Investigate before concluding |

The zero adapter is the essential control: without it, "the outputs differ" cannot be distinguished from run-to-run noise.

## 5. Results

`[[PENDING — fill in when the notebook has been run]]`

| Field | Value |
|---|---|
| Date run | |
| GPUs / torch / vLLM versions | |
| `/v1/models` ids | |
| base == zero | |
| base != loud | |
| deterministic | |
| **Verdict** | |

## 5a. Prior evidence from your own training notebook

`gamma-mr-not-gamer-training.ipynb` (found 13 Oct) already contains four results relevant to this question:

| Cell | What it did | Result |
|---|---|---|
| **68** | LoRA for the *locate* role — ask the model to recall target paths from the issue alone | **25%** against a **78.3%** retrieval baseline. Formulation dropped |
| **70** | Re-framed as a reranker: issue + **ten candidate paths in the prompt** → pick one | **11/20** with adapter, vs **9/20** for the retrieval ranking alone |
| **71** | Base vs adapter on the same 20 held-out tasks, one pass | **11/20 vs 11/20 — byte-identical outputs** |
| **72** | Prompt-only selector over all 107 tasks whose gold is in the candidate list | measured, no training |

The notebook's own conclusion, from the Cell 71 header: *"the adapter changes nothing... so the gain measured on the 20-task hold-out comes from the candidate list in the prompt."*

**Two conclusions follow, and they point in opposite directions:**

1. **A recall-style LoRA is the wrong shape.** Asking the model to emit paths it cannot see scored 25% against 78.3% for plain retrieval. That formulation is dead. The reranker shape (candidates in the prompt) is the right one — but it appears to be doing the work through the *prompt*, not the weights.

2. **Cell 71 does NOT yet prove the adapter is inert on the scorer.** It loads the adapter with `PeftModel`, `AutoModelForCausalLM` and `BitsAndBytesConfig` — the **transformers + bitsandbytes** path. The scorer uses **vLLM** with `--lora-modules`. Byte-identical output in the bnb path says the adapter was not applied *there*; it does not tell us what vLLM does.

That gap is exactly what the canary in §3 closes, and it is why the canary uses a deliberately **loud** adapter rather than a 60–150-step near-identity one.

### Candidate root causes for an inert adapter

| # | Hypothesis | How to test |
|---|---|---|
| 1 | **vLLM LoRA × compressed-tensors int4 is broken** (vLLM #50059: rank-32 all-layer adapters weak and non-reproducible) | the canary's `canary_loud` vs base |
| 2 | **Train/serve base mismatch** — Cell 70's `pick_base_model` *explicitly excludes* `w4a16` and `/other/`, so it trains on the **BF16** `qat-q4_0-unquantized` sibling while the scorer serves the **int4** `w4a16-ct` | train rank-8 on the w4a16 base, or confirm adapter transfer |
| 3 | **Adapter under-trained** — 60–150 steps may be near-identity | the loud canary removes this variable entirely |
| 4 | **bnb path simply never applied it** | compare with the vLLM path |

Hypothesis 1 and 2 are both consistent with everything reported so far, and they are distinguishable: (2) is fixable by training against the served checkpoint; (1) is not fixable from our side at all.

---

## 5b. Run log

### Run 1 — 12 Oct 2026 — FAILED at Cell 3 (fixed)

```
AssertionError: attach google/gemma-4 gemma-4-31b-it-qat-w4a16-ct
```

**Root cause — a wrong assumption about the mount layout, not a missing input.**

Kaggle model mounts are `<owner>/<model>/<framework>/<variation>/<version>/`. The original
lookup searched for a directory *named* `gemma-4-31b-it-qat-w4a16-ct` and then required
`config.json` **inside it**. But `config.json` and the weights live one level deeper, in the
**version** directory:

```
/kaggle/input/models/google/gemma-4/other/gemma-4-31b-it-qat-w4a16-ct/2/
    config.json          <- here
    model.safetensors    <- and here
```

So the variation directory was found, `config.json` was not, and `MODEL_PATH` stayed `None`.
(Cell 1b passed only because its fallback searched for a directory named `2`; Cell 3 looked
for the variation name. Two different guesses, one of them accidentally right.)

**Fix.** Both cells now locate the checkpoint **by its contents**: find every `config.json`
under `/kaggle/input` whose path mentions gemma-4, prefer the one whose path contains
`w4a16`, and verify weight files exist alongside it. If nothing is found, the cell prints the
whole mounted tree before failing, so the next failure is self-diagnosing.

**Lesson recorded:** never key a lookup on an assumed directory name. Key it on content.

---

## 6. Limits of this experiment

Tests the **harness serving path**, which is the closest available proxy for the scorer, but **not the scorer itself**. A HEALTHY verdict means "ship a real trained adapter on the next submission and compare against the no-adapter score" — that comparison is the remaining unknown, and it costs one submission slot.

## 7. Paper-track relevance

This is a **verifiability** artefact: a pre-registered, controlled test of whether weight-only quantisation plus LoRA routing actually propagates adapter updates at inference. It connects directly to the competition's own theme — *Tuning & Optimization: PEFT approaches* — and to the published result that Gemma-4-31B INT4 amplifies tool-name hallucination 2.5× while aggregate scores look lossless (arXiv 2607.27275). A negative result here would be as publishable as a positive one.

# LoRA adapter research: what the updated dataset actually says

Source: gemma-4-developer-agent (1).zip, 20.9 GB, 524 entries, modified 2026-10-21.
Extracted to data/newdata/ and read directly. Every claim below is quoted or measured.

---

## 1. What changed in the updated dataset

| component | files | size | note |
|---|---|---|---|
| snapshots/ | 129 | 20.5 GB | .tgz archives, one per task - NOT directories |
| embeddings/ | 127 | 445.9 MB | .npz |
| graphs/ | 127 | 402.5 MB | .json |
| wheels/ | 124 | 26.5 MB | |
| sample_submission/ | 10 | 0.4 MB | now includes adapters/ |
| sandbox/ | 1 | 13.9 KB | setup.py |
| docker/ | 4 | 25.9 KB | |
| HARNESS_README.md | 1 | 55,940 B | 692 lines (previous copy: 671) |
| tasks.jsonl | 1 | 1,984,455 B | |

**tasks.jsonl is byte-identical to the previous copy**: same 129 tasks, same repositories
(fastapi 67, rich 48, requests 13, httpx 1), same fields, zero added, zero removed. The task
set did not change. What changed is the documentation and the sample submission.

**The snapshots being .tgz answers an earlier puzzle.** The panel is offline-testable only
because swegemma extracts them; --root inside the sandbox is the extracted workspace, not a
directory under /kaggle/input. That is why searching snapshots/ for a repository found
nothing, and why the probe fell back to docker/.

---

## 2. LoRA is a first-class, expected mechanism - not an afterthought

README section 3.4, quoted:

> Even though a submission is restricted to a single base model, **different agents in your
> hierarchy can use different fine-tuned LoRA adapters**:
>
> 1. Place PEFT LoRA directories (containing adapter_config.json and
>    adapter_model.safetensors) inside adapters/<adapter_name>/.
> 2. Reference adapter: <adapter_name> on any LlmAgent in agent.yaml or sub_agents/*.yaml
>    (for example, adapter: main_lora on the root coder agent and adapter: tool_lora on a
>    read-only analyzer AgentTool).
> 3. discover_adapters() automatically registers all discovered adapters with the vLLM
>    server, right-sizing enable_lora, max_loras and
>    max_lora_rank = max(detected_ranks) ...
> 4. Adapter Size Planning (< 3 GiB total budget)

Three consequences that were not previously costed:

- **Per-agent routing exists.** The analyzer sub-agent can run a different adapter from the
  coder. Two small specialised adapters are admissible.
- **max_lora_rank is derived from the adapters found.** Shipping an r=4 adapter reserves
  rank 4, not 128. Small adapters cost almost nothing in server memory.
- **The whole unpacked submission, adapters included, must be under 3 GiB.**

### Sizing table, for all seven projections in bf16

| rank | size per adapter | how many fit in 3 GiB |
|---|---|---|
| r = 16 | 110-220 MB | 8 |
| r = 32 | 220-450 MB | 6-8 |
| r = 64 | 450-900 MB | 3-6 |
| r = 128 (max) | 0.9-1.8 GB | 1-3 |

---

## 3. The shipped adapters are untrained no-ops (measured)

Both sample adapters were opened and read byte by byte.

adapter_config.json - main_lora and tool_lora are identical:

    base_model_name_or_path : google/gemma-4-31b-it-qat-w4a16-ct
    r                       : 4
    lora_alpha              : 8          -> scaling alpha/r = 2.0
    layers_to_transform     : [0]        -> ONE layer
    target_modules          : ["q_proj", "o_proj"]
    task_type               : CAUSAL_LM
    inference_mode          : true
    init_lora_weights       : true

adapter_model.safetensors, 217,672 bytes, four tensors:

    layers.0.self_attn.q_proj.lora_A   BF16  [4, 5376]
    layers.0.self_attn.q_proj.lora_B   BF16  [8192, 4]
    layers.0.self_attn.o_proj.lora_A   BF16  [4, 8192]
    layers.0.self_attn.o_proj.lora_B   BF16  [5376, 4]

**The measured content:**

    lora_A first bytes : 11bb723b06bca93b   (random bf16)
    lora_B first bytes : 0000000000000000   (zero)
    non-zero bytes     : 108,367 of 217,088 = 49.9185%

**49.9185% is exactly half: A is random-initialised, B is entirely zero.** In PEFT that is
the standard initialisation, and it means every adapter here computes B @ A @ x = 0.

**These adapters are mathematically no-ops.** They exist to specify the format - folder
layout, config keys, tensor names - so that a competitor's own trained adapter drops in
without guesswork. Copying them into a submission changes nothing at all.

main_lora and tool_lora are byte-identical to each other, which confirms they are templates
rather than two specialisations.

---

## 4. Why the original Cell 44F failed - two independent reasons

The cell is 39 lines, and **every line is commented out**. Its execution_count is 49, so it
"ran" and did nothing. Two separate failures:

**4a. It never executed.** The whole body was commented. The adapter was never installed, so
the 0.17 tree had no adapter - which matches the direct evidence that Cell 44F is inert.

**4b. Even uncommented, it could not have worked, and could not have told you.** Its own
verification block was:

    'adapter files installed'  : both files exist
    'locate sets the adapter'  : 'adapter: locate_lora' in locate.yaml
    'locate keeps the skill'   : 'skills/repo-scout' in locate.yaml
    'locate keeps its tools'   : 'run_command' in locate.yaml
    'under one GiB'            : size < 1024 ** 3

**Every one of those passes on a zero-B adapter.** File present, name referenced, size small,
model unchanged. The check measures the paperwork, not the effect. A no-op adapter is
invisible to it.

It also required an attached dataset named gemma4-locate-lora holding a trained adapter.
Nothing was ever attached, so the lookup would have been empty and the assertion at the top
would have aborted the cell.

---

## 5. What this changes about the plan

The verdict recorded earlier in this project was that LoRA is not worth pursuing: 95 usable
training records against a published 107,761 steps, every forum report negative, and the
scored tree has no adapter. That verdict was formed against a configuration of r=16-128 over
all seven projections - hundreds of thousands of parameters - where 95 records are hopeless.

**That configuration was never the only option, and it is not the official one.**

| | earlier assumption | what the dataset specifies |
|---|---|---|
| rank | 16-128 | 4 in the sample; 16 is the smallest the sizing table costs |
| modules | all 7 projections | 2 (q_proj, o_proj) |
| layers | all | 1 (layer 0) |
| parameters | ~10 M+ at r=64 | ~54 K at r=4 on one layer, 217 KB on disk |
| cost | a training run | minutes |

**At 54 K parameters, 95 records is a plausible training set.** The question is no longer
whether there is enough data for a LoRA, but whether a 54 K-parameter adapter can move
behaviour at all - and whether the move can be proved.

The scaling is also already known to be hostile: a prior run in this project used
alpha 8 / r 4 - the exact official scaling of 2.0 - and scored 0.0. Alpha 16 made the model
loop; alpha 8 was a wash. **So the official hyperparameters are a starting point that has
already failed once here, not a solution.**

---

## 6. The first thing to build: an adapter canary

The failure mode that cost the most time in this project is **a change that silently does
nothing**. A commented-out cell, a zero-B adapter, a skill that raises at import, a sandbox
holding a stale copy - four instances of the same shape.

For adapters the test is cheap and decisive:

> Load the model with the adapter, load it without, and ask both the same question. If the
> outputs are identical, the adapter is not doing anything - whatever the config says.

A trained adapter will not produce identical logits. A zero-B adapter will produce exactly
identical logits. **That single comparison separates "trained and attached" from "format
correct and inert"**, which the five checks in Cell 44F could not.

It also catches the second failure mode: adapter present and trained but not routed - if
adapter: names a directory that discover_adapters() did not pick up, the model serves
without it and the outputs match the base.

**Build order:**

1. **Canary** - prove an adapter reaches the model at all, using the sample adapter as a
   known no-op control (it must come out identical) and any trained adapter as the positive
   case (must differ).
2. **Train the smallest useful adapter** - r=4 or r=8, q_proj and o_proj, and decide the
   layer question against data: layer 0 only costs 217 KB, but 95 records may only support
   that much capacity anyway.
3. **Measure on the nine-task panel** - with the two-task adoption threshold, which was
   calibrated this session by two identical runs differing by one task.

---

## 7. Correction: the 12B override is confirmed by the updated README

The updated README now documents, verbatim:

> Model-specific CLI flags (MODEL_VLLM_EXTRA_ARGS): for gemma-4-12b-it-qat-w4a16-ct, passes
> --hf-overri[des] ...

That confirms the diagnosis reached earlier by reverse-engineering the failure
(TransformersMultiModalForCausalLM vs Gemma4ForCausalLM, hidden_size 3840 vs 256). The
harness applies the override itself. VllmConfig has no hf_overrides field; the harness
passes --hf-overrides through its own path. So a local 12B measurement can be made to match
the scorer - the earlier attempt failed because our own server cell could not pass the flag,
not because the model is unusable.

---

## 8. What is still unknown

- Whether any published competitor has shipped a trained adapter that moved the score. The
  forum evidence gathered earlier is titles only (the pages are JS-rendered).
- Whether the 31B's layer 0 alone can carry a behavioural change, or whether capacity must
  be spread across layers. This is measurable with the canary in one run.
- Whether the 95 usable records are the right 95. The training-data diagnosis recorded in
  this project was that the earlier set asked the model to emit a diff for code it had never
  seen, producing a flat loss at ~1.9 nats. Fixing the record construction is a prerequisite
  for any training run, not a detail.

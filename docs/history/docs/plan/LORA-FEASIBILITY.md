# Can we make it a learning model? — the LoRA question

**Yes, and the harness is built for it. But it is the wrong next move, and I want to be
precise about why.**

---

## What the harness actually allows (README §3.4)

| fact | value |
|---|---|
| adapter format | `adapters/<name>/adapter_config.json` + `adapter_model.safetensors` |
| reference it | `adapter: <name>` on **any** `LlmAgent` |
| served by | vLLM with `enable_lora=True`, `max_loras=8`, `max_lora_rank=128` |
| base model | locked to `gemma-4-31b-it-qat-w4a16-ct` |

**Different agents can use different adapters.** The README's own example: `adapter: main_lora`
on the root coder, `adapter: tool_lora` on a read-only analyzer. That is directly relevant to
the council design - each proposer could carry its own adapter.

### Sizing, against the 3 GiB submission budget

| rank | per adapter | how many fit |
|---|---|---|
| r=16 | 110-220 MB | **8** |
| r=32 | 220-450 MB | 6-8 |
| r=64 | 450-900 MB | 3-6 |
| r=128 (max) | 0.9-1.8 GB | 1-3 |

**r=16 with 3 specialised adapters is comfortable.**

## What we would train on — and we already have it

`data/competition/tasks.jsonl`: **129 public tasks, each with a gold patch.**

The strongest training signal is not (issue -> whole repo). It is:

    input   the issue + the located source code the skill found
    output  the exact OLD/NEW lines of the gold patch

**That is precisely the stage that is failing.** Cell 99 measured 4 RIGHT REGION and 0 wrong
file - localization is solved, and the edit is what is wrong. A model trained to map
(issue, right code) -> (exact change) attacks the measured failure directly.

And the failure data proves the ceiling is real: of the four gold patches,

| task | the fix | did the issue name it? |
|---|---|---|
| rich_3882 | `markup=True` | **yes** - resolved |
| requests_7205 | `and any(_netrc)` | no - test failed |
| requests_7328 | `hist[1:]` -> `hist[:]` | no - test failed |
| requests_7502 | `or hasattr(fp, "read")` | partly - test failed |

**The model resolves what the prompt states and fails what it must infer. That gap is
exactly what supervised training closes.**

## The honest costs

| | |
|---|---|
| hardware | 4x L4, 96 GB. A 31B QLoRA needs the base in 4-bit (~17 GB) plus activations |
| data prep | generate the locate report for all 129 tasks with our own skill - CPU only, free |
| training | 129 examples x ~4k tokens x 3 epochs. **Realistically 1-2 hours of GPU** |
| packaging | export PEFT adapter, convert to `adapter_model.safetensors`, stay under 3 GiB |
| validation | run the panel with and without the adapter - one GPU panel each |

## The three risks

1. **Distribution shift.** The hosts confirm the private test repos are **different** from
   every public one. A LoRA learns the *format* of a good fix, not the repos. That is fine for
   format and useless for content - do not expect it to know the private codebase.
2. **129 examples is small.** r=16 keeps the adapter weak enough to avoid catastrophic
   forgetting, but it may also be too weak to teach much.
3. **It cannot fix the five NO PATCH tasks.** Those died on the clock before reaching the
   edit. No adapter changes that - only the budget work does.

## What "grasps through things faster" would and would not mean

Training does not make inference faster. Speed is set by `thinking_budget`, and we already
cut it from 5,120 tokens to 3,072. Training makes the model **more likely to be right on the
first try**, which saves the retries - that is the real speedup, and it is an accuracy win.

## Recommendation

**Not yet. Finish the current loop first.**

Sequence:

1. Run the panel that Cell 95 + 101 + 102 set up. It tests three things at once: the lean
   payload, the diagnosis prompt, and optionally the council.
2. If resolved stays at 2-3 of 9, **the loop is exhausted and the LoRA is the next lever.**
3. Build the training set first, because it is free: for all 129 tasks, run the skill and
   pair its report with the gold patch. That alone tells us whether (issue, code) -> (change)
   is learnable from 129 examples - by checking whether the gold change is even *expressible*
   as an edit to the located source. If it is not, no adapter will help.

## The first concrete step, when we get there

```
for each of the 129 tasks:
    run the skill            -> locate report (the code the model would see)
    take the gold patch      -> OLD lines and NEW lines
    check OLD lines appear verbatim in the located source
    -> that is one training example, or a measurement that it cannot be one
```

CPU only, no GPU, and it answers the question "is this trainable" before we spend an hour
of training time. **That cell is worth building before any LoRA work.**
# QLoRA — deep research, and whether it is the right lever

**Short version: QLoRA is not the blocker. Data scale is. And there is a cheaper lever that
attacks the failure we actually measured.**

---

## 1. Can we run QLoRA at all?

QLoRA needs `bitsandbytes` for `load_in_4bit` / nf4. I scanned all five of your datasets:

| dataset | wheels | bitsandbytes? |
|---|---|---|
| `Tourch off - Cutless.zip` | 6 (torch + cutlass) | **no** |
| `wheels.zip` | 9 cp313 fills | **no** |
| `gemma4-train-wheels.zip` | 2 (peft, accelerate) | **no** |
| `gemma4dev-submission.zip` | 0 | — |
| `gamma4-reranker-data.zip` | 0 | — |

**Zero bitsandbytes wheels.** But your own T2 cell ran `BitsAndBytesConfig(load_in_4bit=True)`
and got all the way to `trainer.train()` before the interrupt. So bitsandbytes **was** present in
that session and **was not** in T4b's. It is session-dependent, not consistently absent.

**The check is one line on Kaggle:**

```python
import importlib.util; print(importlib.util.find_spec('bitsandbytes'))
```

## 2. You probably do not need QLoRA

4-bit exists to make big models fit. Check the fit first:

| model | bf16 size | 4x L4 = 96 GB | needs QLoRA? |
|---|---|---|---|
| 12B | **~24 GB** | comfortable | **no** |
| 31B | ~62 GB | tight, T2 loaded it | maybe |

**A bf16 LoRA on the 12B fits without any quantization.** QLoRA only earns its complexity on
the 31B, and even there gradient checkpointing plus r=16 may be enough.

---

## 3. THE REAL BLOCKER: data scale

I found a published `True2456/Gemma-4-12B-Agentic-LoRA` — the same idea, executed on the same
base model. Look at what it took:

| | theirs | ours |
|---|---|---|
| training steps | **107,761** | ~95 records |
| data | 40,080 gold trajectories + 59,899 SWE traces + 7,782 native tool traces | 129 gold patches |
| format | MLX (Apple Silicon) | PEFT target |
| hardware | M5/M4 Max, 128 GB | 4x L4, 96 GB |
| objective | **multi-turn tool calling** | single-shot OLD/NEW |

**They used ~1,000x our data, and their objective was the agent loop itself — tool-call format,
JSON discipline, multi-turn execution — not the edit.**

Our 129 tasks are enough to learn a format. They are not enough to learn a skill.

## 4. The evidence on whether an adapter helps *here*

| source | what happened |
|---|---|
| your own 0.17 submission | **Cell 44F is fully commented out — no adapter.** The score was reached without one |
| thread 750961 | E4B, r16 a32, **falling loss**, still lost the panel: base 2/4 → adapter 1/4 |
| thread 750713 | 1,500 trajectories, held-out loss **0.51**, Kaggle score **0.0** |
| same thread | cause: **scale alpha/r = 2** made the model wait 4 min then loop `git log` to death |
| same thread | alpha 16 fixed the loop but burned the clock in thinking — **the training data had no thought tokens while inference had thinking on** |
| same thread | alpha 8 was a wash against the base |

**Three failure mechanisms, all real, all avoidable in principle:**

1. **alpha/r ≈ 2 is a behaviour switch, not a dial.** Use alpha == r.
2. **Thinking-token mismatch.** If training data has no thoughts and inference has thinking on, the
   adapter is out of distribution at serving time. Our `verify` runs `thinking_budget: 0`.
3. **A falling eval loss is not a grade.** 1,500 trajectories at 0.51 scored zero.

## 5. What would make training worth one panel

In order of importance:

1. **The source code in the prompt.** T1/T2 asked the model to emit a diff for a file it had never
   seen. The target was underdetermined, which is why the loss was flat. Cell T3 builds
   `(issue + real code) -> OLD/NEW` records from the attached snapshots — 95 usable of 129.
2. **alpha == rank**, so the scale is 1.
3. **Thinking tokens in the training data**, or thinking off at inference.
4. **A held-out of 20, not 5.** With 95 records you can afford it, and 5 is noise.
5. **Compare against the base on the SAME tasks.** A loss number tells you nothing.

---

# The lever I think you are missing

Your report says the host **added 12B / E4B / E2B on 2026-10-11**, with a 12B load override in
the scorer. The README in our competition data says 31B-only, but that file predates the change.

**If the 12B is allowed as a submission model, that is worth more than any adapter.**

Because of what we measured today:

```
ARM A panel: 2/9 resolved, 5 BUDGET DEATHS, 14-30 calls per task
the two tasks that resolved were the two cheapest (16 and 15 calls)
everything above 16 calls failed
```

**The bottleneck is the clock, and a 12B generates roughly 2-2.5x faster than a 31B on the same
4x L4.** In a 4.5-minute task that is 2x the calls. It attacks the measured failure directly —
no training, no adapter, no data.

**And it is a one-line change:** `model: gemma-4-12b-it` in the sub-agent yamls.

## The verification, which costs no GPU

```python
from swegemma.config import ALLOWED_MODEL_NAMES
print(sorted(ALLOWED_MODEL_NAMES))
```

**If that set contains `gemma-4-12b-it`, the fast-agent experiment is legal and is the highest-
value thing left.** If it contains only the 31B, the README is still authoritative and a 12B
adapter cannot ship.

## Verdict

| lever | evidence | cost | verdict |
|---|---|---|---|
| QLoRA on 31B | evidence is negative; needs data we do not have | hours | **no** |
| bf16 LoRA on 12B | fits without quantization; still needs data | hours | **no, not yet** |
| **12B as a faster agent** | attacks the 5 measured deaths | **one line + one panel** | **do this** |
| fix the original's broken skill | proven: two backslashes | one cell | **do this** |
# Small models are a SECOND TRACK — $10,000 bonus

Read from the live topic list (`/api/v1/competitions/gemma-4-developer-agent/topics`, 20 topics).
Bodies are JS-rendered and not retrievable through the API, but the titles are authoritative.

## The three that matter

| id | title |
|---|---|
| **748287** | **New Gemma 4 Models Available: 12B, E4B, and E2B** |
| **751104** | **🌟 Bonus Prize: Small Model Development ($10,000)** |
| **750974** | 31B vs 12B vs E4B with the same agent files: a local comparison |

Plus two supporting ones:

| id | title | signal |
|---|---|---|
| 749259 | Notebook threw Exception with 12B model varient? | the 12B has a known getting-started pain |
| 750597 | If training Gemma4 31b, which checkpoint are people using: unquantized or the competition checkpoint? | others are training the 31B and asking the same question we did |
| 744354 | Thinking mode drops the model's thoughts between tool calls (vLLM ignores `reasoning_content`) | reasoning is not carried across tool calls |

---

# What this changes

## 1. The model list is four, not one

    gemma-4-31b-it-qat-w4a16-ct
    gemma-4-12b-it
    gemma-4-e4b-it
    gemma-4-e2b-it

The README shipped in our competition data says 31B-only and 12B for local CLI. **That file
predates 2026-10-11.** Topic 748287 is the update. The README is stale; the topic list is live.

## 2. There is a second prize worth $10,000

**Bonus Prize: Small Model Development.** The main pool is $75,000 and the leader is at 0.24
with 3,357 teams in a +/-3-task noise band. The small-model track is a separate $10,000 judged
on small-model work.

**A team at 0.17 with 21st-percentile rank is far better positioned for a $10,000 sides prize
than for a $75,000 pool whose top three sit at 0.24 in a noise band of our own resubmit
variance.**

## 3. The speed argument, which is the real one

Measured today on the 31B, 9 tasks:

```
resolved 2 of 9,   budget deaths 5 of 9,   calls per task 14-30
the two that resolved were the two cheapest: 16 and 15 calls
everything above 16 calls failed
```

**The bottleneck is wall clock.** A 4x L4 serves a 12B roughly 2-2.5x faster per token than a
31B. In a 4.5-minute task that is 2x the calls, which is exactly the resource that is running
out.

## 4. And the LoRA finally becomes shippable

| | 31B | **12B** |
|---|---|---|
| bf16 weights | ~62 GB (tight on 96 GB) | **~24 GB (comfortable)** |
| needs QLoRA / bitsandbytes | maybe | **no** |
| training cost for 95 records | 30-50 min | **~10-15 min** |
| adapter can ship | yes | **yes** |
| inference speed | baseline | **~2-2.5x** |

**The LoRA work should be on the 12B, not the 31B.**

Everything that made the 31B run unattractive:

* 62 GB of weights against 96 GB of VRAM
* bitsandbytes missing, so QLoRA is unavailable
* a full run is 30-50 minutes

...disappears at 12B. It fits without quantization, trains in minutes, and the adapter is
allowed.

---

# The revised plan

```
1   fix the two backslashes in locate.py            free, proven, unblocks the skill
2   run the SAME agent on the 12B                    one line: model: gemma-4-12b-it
    -> does the 12B reduce the 5/9 budget deaths?
3   if yes: that alone may be worth more than any adapter
4   train the 12B LoRA on 95 records with source     ~10-15 min
5   panel: 12B base vs 12B adapter
6   submit the better one
```

**Step 2 is the whole experiment.** It is one line, one panel, and it targets the failure we
measured.

## What I could not verify

* The **exact criteria for the $10,000 bonus** — the topic body is JS-rendered and the API
  returns titles only. Worth reading by hand.
* The **results of thread 750974** (31B vs 12B vs E4B, same agent files). Someone has already
  run this comparison and it would tell us whether the 12B actually loses quality.
* **Whether the 12B needs a different loader override** — topic 749259 says a notebook threw an
  exception on the 12B variant, so there is a known rough edge.

**Those three are worth ten minutes of manual reading and would de-risk the entire plan.**
# Forum mining — 19 October 2026

Source: `GET /api/v1/competitions/gemma-4-developer-agent/topics` (the working endpoint;
`/api/v1/topics/list` is 404). 13 topics are newer than the saved corpus and land between
17 and 19 October — six days after our last fetch.

## 1. The fastapi half of every panel is UNWINNABLE locally

Topic **747248** (`fastapi tasks can't pass even with the gold patch`), Oleksii Zhukov:

> In **Docker**: fastapi — **63 tasks fail at import**. pydantic 2.13.4 arrives without
> `typing_inspection`… `dirty_equals` and `inline_snapshot`, which many fastapi tests import,
> are missing too.
>
> In **Kaggle's notebook image with the subprocess sandbox**: it ships pydantic 2.12.3 with
> typing-inspection 0.4.2, so fastapi imports work there, and **71 tasks pass with their gold
> patch** (42 rich, 29 fastapi). **The remaining fastapi failures there are the missing
> `inline_snapshot` and `dirty_equals` helpers.**

aefinityaiinc, same topic: with the public kit, gold patch, 3 runs per task — **43 of 129**
resolve, and `typing_inspection` is the cause on **61 of the 67 fastapi tasks**.

Ryan Holbrook (STAFF) in the same topic: *"every task in the test set is solvable and
validates at 100% with a gold patch submission."*

**So the fault is LOCAL, not in scoring.** And **10 of our 20 panel tasks are fastapi.**
Half the panel cannot resolve whatever the agent does. `resolved 3/20` has been measuring a
cohort where five tasks are structurally unwinnable.

## 2. Four tasks resolve with an EMPTY patch

Same topic, aefinityaiinc:

> on 4 tasks an **EMPTY patch also resolves** (`requests_7309`, `requests_7315`,
> **`requests_7427`**, `rich_3468`). So a 'resolved' result on those tasks does not tell a
> fix apart from no change.

**`requests_7427` was one of our three wins.** That win is not evidence of anything.
`rich_3882` is not on the list, so that one is genuine.

## 3. A successful trajectory is 40–50 calls, not 3

Topic **746250**, Ayush Thakur, from calibration against Kaggle 4xL4:

> **5.5 minutes** of max time is safe and good. This gives a trajectory of **40-50 LLM and
> tool calls** spanning **300-350k tokens** (input + thinking + output) for successful passes.

Oleksii Zhukov, same topic: *"Kaggle allows about **5.5 minutes per task** on submission
(without tool cap)… I measured about **3.8 s per call** on 4x L4 with **thinking off**."*

Our measured 10.3 s/call is with thinking ON at budget 1024. Their 3.8 s/call is thinking
off. **Both numbers are consistent** — and it means the clock is dominated by thinking.

## 4. Independent confirmation of the loops

Topic **745774**:

> 9 tasks -> 317 tool calls, 89 min wall. 13 tasks -> 711 tool calls, 198 min wall.
> Three tasks hit the 100-call ceiling… **Two failure shapes: repeated identical commands**
> (same `python3 -c` / `grep` over and over), **and edit thrashing: one task made 18
> `edit_file` calls on the same file.**

Exactly the two loops we found in the traces, measured independently by someone else.

## 5. Localization: their numbers vs ours

Topic **746250**, Hitarth Jain, on all 129 public tasks:

> the first identifier-grep hit is right **30%** of the time; grep + BM25 fused gets **61%
> in the top 5** and **74% in the top 10**. **35 of 128 issues contain no code identifier at
> all**.

Ours, measured with the six-view fusion: **83% top-5, 100% top-10** on the panel cohort and
**86% top-10** over all 129. **Our retriever is well ahead of the fused-BM25 baseline.**

## 6. Things that would have cost us a submission

* **Topic 747914** — wheelhouse **v29/v30 changed what `include_thoughts` means**: it now
  controls what is carried in the chat template between calls. STAFF confirm it was intended.
* **Topic 747248** — the hosts confirm test-set repos are **different from every training
  repo**, so our hotspot lists help the public LB and do **not** transfer to the private set.
* **Topic 746502** — *"Saying 'dont X' will often make X more likely to happen."* Our prompts
  contain many "do not" lines.
* **Topic 750509** (title only) — *"Scorer test environment: published image resolves 0/64
  fastapi reference patches"*. Same fault, seen from the scoring side.
* **Topic 750350** (title only) — *"Submission with a skill scored 0.00 with no error: do
  skills still work on…"*. Worth reading before we trust the skill in a scored run.
* **Topic 750496** (title only) — *"Architectural Questions for **0.22 - 0.24+ Single-Agent**
  Configurations"*. The top of the board is single-agent configurations.

## 7. The 12-hour envelope is real

Topic **746008**: *"The 12 hours cover all ~120 tasks, public and private together."*
So ~6 min/task average across 120 tasks. Topic 747066: *"I use 3.5-4.5 minutes for
max_minutes, so it would take around 9-10 hours max."*

**Our tight 4.5-minute cap is the right call** — and it is what most of the field uses.

## What this changes in our run

| before | after |
|---|---|
| 20-task panel, 10 fastapi | **9-task measurable panel**: rich + requests, minus `requests_7427` |
| `resolved 3/20` | `resolved 2/9` against tasks that can actually resolve |
| `requests_7427` counted as a win | **removed** — an empty patch resolves it too |
| exit 2 treated as an agent failure | **Cell 98 names the missing dependency** |

### The measurable panel

```python
TASK_IDS = [
    "rich_2725", "rich_3470", "rich_3521", "rich_3782", "rich_3882", "rich_4079",
    "requests_7205", "requests_7328", "requests_7502",
]
```

Run-C baseline on these 9: **1 resolved** (`rich_3882`), **3 deaths**, **5 test failures**.
`requests_7427` is deliberately absent: it resolves with no patch at all.
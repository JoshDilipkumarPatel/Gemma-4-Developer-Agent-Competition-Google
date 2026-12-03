# Where we are and what is next — 19 Oct 2026

A written answer to two questions: thinking on or off, and what to do next.

---

## Q1. Thinking on or off

**On — but split by stage.** The arithmetic:

| setting | s/call | calls in 270 s |
|---|---|---|
| thinking OFF (their measured 3.8 s) | 3.8 | **71** |
| thinking 1024 (our measured) | 10.3 | **26** |
| thinking 4096 (estimated) | ~18 | **15** |

The call cap used to bind because the agent burned 30 calls reading files. **It does not
bind any more**: the new architecture is locate 2-3 + edit 1-3 + verify 2-3 = about 8 calls.
At 8 calls even 18 s/call is 144 s, inside 270 s. **There is slack, so thinking is affordable.**

But each stage needs a different amount:

| stage | what it decides | budget | why |
|---|---|---|---|
| locate | pick 1 of 10 candidates | **1024** | the skill already ranked them; this is a choice, not an analysis |
| edit | produce the correct patch | **4096** | this is where quality lives, and the median fix is only 12 lines |
| verify | run one test, submit | **0** | mechanical; `get_status`, one pytest, `submit_patch` |

**The change to make: give verify its own config at thinking off.** It is the cheapest win
available — 2-3 calls at 3.8 s instead of 10.3 s, with no quality risk, because there is
nothing to reason about in `pytest && submit`.

---

## Q2. What is next

### First, the honest scoreboard

| | status |
|---|---|
| resolved | **2 of 20** as measured; **2 of 9** on the tasks that can actually resolve |
| deaths | 9 of 20, all with `edit_file` never called |
| retrieval | **solved** — 86% top-10, ahead of the field's 74% |
| loops | 4 found, 4 fixed structurally |

### The funnel, and where it actually leaks

| step | rate | measured? |
|---|---|---|
| gold file in the candidate list | **86%** | yes, offline |
| returned source covers the gold lines | **83%** | yes, offline |
| the agent produces an edit in the right region | **UNKNOWN** | **no — never measured** |
| the resulting test passes | ~partly | yes, as the final score |

**Step 3 is the frontier and it has never been isolated.** Everything we have called a
"failure" so far mixes three different things: no patch, wrong file, right file wrong line.

### Next, ranked by value per unit of compute

| # | action | cost | what it answers |
|---|---|---|---|
| **1** | **Cell 99 — patch forensics** | **CPU, free** | is the edit stage failing on the right lines or the wrong ones? |
| 2 | verify at thinking off | 1 config edit | does the clock matter at all now? |
| 3 | one 9-task panel with the new bundle | ~40 min GPU | does the architecture actually edit? |
| 4 | single-agent A/B | 2 configs, 1 panel | the leader is at 0.24 with a single agent; we run three stages |
| 5 | read the three unread forum threads | minutes | 750509, 750350, 750496 |

### What NOT to do

* **Do not touch the retriever.** 86% top-10 against the field's 74%. No headroom worth the risk.
* **Do not raise the budget.** 4.5 min is what the field uses; the 12-hour envelope covers
  ~120 tasks, so ~5.5 min each. Raising it only hides a slow loop.
* **Do not tune against fastapi.** It cannot resolve locally — missing test dependencies,
  confirmed by the hosts. Ten of our twenty panel tasks were fastapi; that was the bug.
* **Do not count `requests_7427` as a win.** An empty patch resolves it too.

---

## The sequence

```
Cell 99            CPU, free     -> where does the edit stage actually fail?
Cell 95 (rebuild)  -> verify at thinking off
Cell 85            -> prove the skill and the configs
Cell 67 (9 tasks)  -> the panel
Cell 84, 86, 98    -> read it
Cell 99 again      -> the same forensic table, now with real patches
```

Step 4 only if the panel shows the right region but a failing test: that would mean the edit
prompt is the frontier, and a single agent may be a better shape for a 12-line change than
three stages that each lose context.
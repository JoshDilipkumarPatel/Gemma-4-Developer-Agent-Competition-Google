# Where our work stands, and what the literature says to do next

## 1. The best arm, honestly

**Your instinct is right twice, but for different reasons.**

| | resolved | edited | deaths | collection | measured? |
|---|---|---|---|---|---|
| **D3** | 5/10 | **10/10** | **0** | 1 | yes, old cohort |
| **G3** | 5/10 | 9/10 | 1 | 0 | yes, old cohort |
| H1 | 5/10 | 9/10 | 1 | 0 | yes |
| V2R / D2 | 5/10 | 8-9/10 | 1-2 | 0 | yes |
| E1 | 4/10 | 7/10 | 3 | 0 | yes |
| F1 | 5/10 | 6/10 | 4 | 0 | yes, new cohort |
| G15 | 5/30 | 20/30 | 3 | 7 | yes, full run |

**On resolved nothing separated them — seven arms scored 5.** D3 is the best **measured**
tree because it is the only one that recorded **zero budget deaths**, and that is the
cleanest single number in seventeen arms.

**G6 is the best constructed tree** — D3 plus Cell 99 (syntax firewall) plus Cell 105
(AST outline) — **and it has never been run on the rich cohort.** That is the largest
untested combination in the project.

**The caveat that limits all of it:** the cohorts changed. D3 and G3 were measured on ten
tasks that included three `requests` tasks, and those three **produce a patch in every
arm and never score**. So "10/10 edited" contains three free edits. None of the old-cohort
numbers are comparable to F1 or G15.

---

## 2. On architecture — you are right, but the axis is the wrong one

**I said architecture is worth four tasks. The literature says architecture matters more
than I allowed — but not the axis we have been arguing about.**

Agent *count* (one agent vs three) does not move the score: we measured both and got
5/30 either way. **What the research says moves the score is the *verification topology* —
who checks the work, when, and with what information.**

---

## 3. What the 2026 literature actually says

### A. *Rethinking Verification in Agent Harnesses* — arXiv:2610.34577

17 verification designs, 7 frontier coding models, Terminal-Bench + SWE-bench Verified.

| layer | result |
|---|---|
| **initial instructions** (prompts) | *"modest, model-dependent average gains"* |
| **execution-time reminders** | *"modest, model-dependent"* |
| **completion gates** | *"larger gains but may substantially increase cost"* |
| **independent review by a critic** | **+3.9 to +6.6 pp on SWE-bench at 1.00–1.04× cost** |

**That first row is our entire project.** Seventeen arms of prompt engineering produced
**exactly what this paper predicts: modest, model-dependent gains, and in two cases a
regression.** We were not doing it wrong. We were doing the thing that works least.

**The last row is the answer.** +3.9–6.6 percentage points at essentially **no extra cost**
on SWE-bench. On the 58-task public set that is **+2.3 to +3.8 tasks** — which is precisely
the 0.17 → 0.24 gap.

### B. *TEX: Test-Time Scaling Testing Agents* — arXiv:2610.27290

Parallel agents generate **both tests and patches**, then cross-execute every test against
every patch into a K×K feedback matrix. **86.4% on SWT-Bench Verified, +9.0 over single-agent.**

Critical detail: **even random selection from TEX outputs (84.4%) beat the previous SOTA
(84.0%).** The gain is not in choosing well — **it is that execution-grounded feedback makes
the solutions themselves better.**

### C. *Scaling Test-Time Compute for Agentic Coding* — arXiv:2604.16529

Long coding trajectories cannot be ranked or refined directly. The lever is **compact
structured summaries of rollouts** that keep hypotheses and failure modes and discard
trace noise — enabling **Recursive Tournament Voting** (parallel) and
**Parallel-Distill-Refine** (sequential).

---

## 4. The innovation, and it is cheap

### We already have the slot. We filled it with a duplicate.

Our tree has a `verify_agent`. **It runs pytest — a second time — and submits.**
**That is a completion gate, not a critic.** The paper says a gate costs more for less.

**A critic reads the diff and the issue and answers a different question:**
*does this change actually fix the reported bug?*

```
today   locate -> edit -> verify(runs the same test, submits)
proposed locate -> edit -> critic(reads git diff + issue, judges, submits or sends back)
```

**Why this is not another prompt:** the critic is a separate agent with a separate
instruction and a different input — the diff, not the conversation. It is an
**architectural** change, which is the point you were making.

### What the critic is asked

```
You are reviewing a patch against the bug report. You did not write it.

1. Does the change address the behaviour the report describes?
2. Does it alter code the report did not mention?
3. Would the repository's existing tests still pass?

Answer REVIEW: LGTM or REVIEW: WRONG, then one sentence naming the defect.
If WRONG, describe the smallest correction. Do not edit anything.
```

**The third question is the one nothing in our pipeline has ever asked — and it is the
question `pass_to_pass` enforces in the grader.**

---

## 5. What I would do, in order

| # | action | cost | expected |
|---|---|---|---|
| 1 | **Add the critic** as a third stage that reads the diff | 1 panel | **+3.9–6.6 pp = +2–4 tasks** |
| 2 | Raise `max_tool_calls` 28 → 40 | free | ten tasks ended at 28–32 calls |
| 3 | Cell 112 into the single-agent tree | 1 panel | 53 s/call is still the wall |
| 4 | Cell 109 v2 | free | `repro.py` in 6 patches |

**Everything except the critic is already built and measured. The critic is the only new
idea in this document, and it is the one the evidence supports most strongly.**

---

## 6. One caution

**The paper's +3.9–6.6 pp is averaged over seven frontier models on SWE-bench Verified —
not over a 31B INT4 model on this benchmark.** The direction is well established; the
magnitude for us is unknown and probably smaller.

**But it is the only intervention in the literature that costs nothing and targets the
failure we have actually measured: a patch that reaches the right file and is wrong.**


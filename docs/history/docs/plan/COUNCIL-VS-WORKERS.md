# Council vs brain-and-workers — decided by measurement, 20 Oct 2026

The two designs are not variants of each other. They parallelise **different things**:

| | council | brain + workers |
|---|---|---|
| what runs in parallel | the **same** decision, three times | **different** sub-tasks |
| why | self-consistency: 2 of 3 agree | division of labour |
| needs | model uncertainty | **separable work** |
| the brain | none - no plan exists | thinks once, then hands out steps |

Your instinct is right in general: if the brain has already decided, the workers need no
thinking budget and they can run at once. The question is whether this benchmark has work
to split. It mostly does not.

---

## The measurement: 129 public tasks, gold patches

| files the gold patch touches | tasks | share |
|---|---|---|
| **1 file** | **91** | **70.5%** |
| 2 files | 19 | 14.7% |
| 3-4 files | 8 | 6.2% |
| 5+ files | 11 | 8.6% |

And the multi-file ones are not small:

| | tasks |
|---|---|
| involve a test file (we never touch tests) | **0** |
| all in one module | 4 |
| genuinely independent modules | 34 |

## What that means for brain-and-workers

**On 70.5% of tasks there is exactly ONE file to edit, and the median edit is 12 lines.**
A 12-line change in a single file cannot be split across workers - they would all edit the
same file and corrupt each other's diff. There is nothing to hand out.

The 29.5% that could be split are mostly the **large refactors** (one touches 26 files). Those
are the hard tasks where the *plan itself* is the difficulty - and a plan that spans 26 files
is exactly what a 31B model is least reliable at producing.

**So brain-and-workers would add machinery to the tasks we already solve and would not help
the tasks we fail.**

## The thing that reframes your idea

**Our architecture already is brain-and-workers. The brain is the skill.**

```
brain    skills/repo-scout/scripts/locate.py   300 ms, NO LLM, NO tokens, NO tool call
         -> ranks 10 candidates, resolves the enclosing symbol, returns the SOURCE
worker   apply / edit                           one edit
worker   verify                                 one test, submit
```

The skill does in ~300 ms what an LLM brain would take ~51 s and 1,024 thinking tokens to
do. It is a *better* brain than an LLM, because it is deterministic, free, and measured at
**100% gold-in-top-5** on the last panel.

So the meaningful version of your question is not "should we add a brain" - the brain is
already there and it is the strongest part of the system. It is "is the single worker a
bottleneck" - and it is not, because there is only one thing to do.

## Against the measured failures

Last panel, 9 measurable tasks:

| | count | what would fix it |
|---|---|---|
| RIGHT REGION, wrong change | 4 | **better reasoning on one edit** |
| NO PATCH (clock) | 5 | **an earlier edit, not more workers** |
| wrong file | 0 | nothing - localization is solved |

Neither design touches the 5 that never edited. Only the clock work does, and that is done:
thinking went from 5,120 to 3,072 tokens.

**The council at least targets the 4.** Brain-and-workers targets a problem we do not have.

## The number that should drive the next decision

**The 91 single-file tasks are 70.5% of the benchmark.** The leader is at 0.24.

A system that reliably fixed single-file 12-line bugs would score around **0.70**. We are not
failing because the work is too big to finish - we are failing because a 31B model does not
reliably produce the right 12-line change.

That is a reasoning problem, and reasoning problems are not solved by more parallelism.

## Verdict

1. **Keep the sequential brain-and-worker design** - it already matches how these tasks are
   shaped, and it is the cheapest possible form of it.
2. **Run the council as the experiment**, because it targets the measured failure.
3. **Revisit brain-and-workers only for the 34 multi-file refactor tasks**, and only after
   the single-file cohort is reliable. Those are worth 26% of the benchmark and none of the
   leader's 0.24 - nobody is solving them yet.
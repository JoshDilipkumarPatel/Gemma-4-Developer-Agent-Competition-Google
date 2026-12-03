# Measuring a Measuring Instrument: Thirty-Three Arms on a Quantised 31B Software Agent

**Josh Dilipkumar Patel**
2026-11-12

---

## Abstract

We report a measurement programme on the Kaggle *Gemma 4 Developer Agent* competition,
in which a declarative agent wrapping `gemma-4-31b-it-qat-w4a16-ct` (31B parameters,
W4A16 quantised, tensor-parallel across 4× L4) is scored on repository-level bug repair.
Across thirty-three arms we ran five agent topologies, four prompting strategies, a
fine-tuned LoRA adapter, and a deterministic retrieval skill. None of them moved the local
resolution count off five of ten; the leaderboard score declined from 0.17 to 0.08 over
three submissions.

Rather than report another architecture, we report why the measurements that guided those
thirty-three arms were not trustworthy. Four instrument defects are demonstrated with
run-level evidence: (i) the local evaluator is invalid for 62% of the public benchmark,
passing 52 of 129 gold patches where the official container passes 127; (ii) the verdict
classifier compared *line positions* rather than line content, so patches byte-identical to
the reference fix were recorded as failures for thirty consecutive arms; (iii) the
retrieval index was polluted by the harness's own execution wrapper, which outranked the
ground-truth source file by 0.13 in fused score; and (iv) a single-character escaping error
in a 16 KB embedded payload produced a silent `SyntaxError` that disabled the only component
that localised correctly.

We then derive operational limits empirically rather than by intuition: from 40 recorded
task runs (median 192 s, 19 tool calls, maximum 471 s), a 12-turn ceiling would have
destroyed 17 of 25 working solutions and a 270-second ceiling 7 of 25. We close with a
pre-registered two-run reproducibility protocol, which at the time of writing is
unexecuted, and we state that explicitly.

**Keywords:** software engineering agents, SWE-bench, quantised inference, evaluation
validity, measurement error

---

## 1. Introduction

Competitions that score agents on hidden test partitions create a specific hazard: the
feedback signal available to the competitor is not the signal that determines the score.
When the local instrument and the remote grader disagree, every intervention is selected
against a corrupted objective, and the resulting programme converges with high confidence
on the wrong answer.

This paper documents that failure mode in detail, with numbers, and argues that the
diagnostic work is itself the contribution. We make no claim of a competitive result. Our
best hidden-set score, 0.17, corresponds to 10 of 58 tasks, against a leaderboard maximum
of 0.29 and a median team score of 0.15.

### 1.1 Setting

The task supplies a repository snapshot at a base commit, a natural-language issue, and a
hidden test patch. The agent works in a network-disabled container for a bounded wall-clock
and tool-call budget, then emits a patch which is applied in a second, clean container and
verified by pytest.

Three constraints shape every design decision. **Declaration, not code:** the submission is
YAML only; arbitrary Python entrypoints are rejected at validation. **A single base model:**
every agent in the hierarchy must declare the same checkpoint. **A shared global clock:**
all hidden tasks are evaluated inside one wall-clock envelope.

The hidden partition contains 58 tasks. One task is worth 0.01724 on the public
leaderboard, and `1 / 0.01724 = 58` exactly; this arithmetic proved to be a more reliable
source of truth about the benchmark than several technical documents, two of which
reasoned about a 120-task set and consequently recommended halving the per-task budget.

### 1.2 What the gold patches look like

Before any agent was built, the reference fixes were characterised over a nine-task
working set. The distribution is narrow and consistent:

| quantity | value |
|---|---|
| median changed lines per task | **4** |
| tasks with ≤ 5 changed lines | 6 of 9 |
| single-file tasks | 9 of 9 |
| single-hunk tasks | 8 of 9 |
| pure-insertion tasks | **0 of 9** |

Every reference fix edits existing code rather than appending to it. Classified by shape:
extend a condition (3), move a line or block (2), add a keyword argument at a call site (1),
restructure a branch (1), add a class with an import (2). This matters for prompt design:
an instruction to "add a guard" is accurate for the plurality, and an instruction to "append
the missing code" is wrong for the entire set.

---

## 2. Instrument defects

### 2.1 The local evaluator is invalid for the majority of the public benchmark

Fed the reference patch itself, the local harness resolves 52 of 129 tasks. The official
container resolves 127. The gap is not agent behaviour; it is environment.

Two mechanisms are responsible. First, the grader's sandbox image is `python:3.13-slim`
with compatibility shims installed into `site-packages` for `imp` and `telnetlib`, both
removed from the standard library in recent Python. A local runner at Python 3.12 lacks
`imp` entirely, so any test module importing `flasgger` — a FastAPI test dependency —
fails at collection. Second, the grader installs the repository editable with a wheelhouse,
so imports resolve to the working tree; a local runner without that step may resolve to a
pre-installed copy of the same library and test code that does not contain the bug.

Concretely, six of our thirty-task working cohort abort at collection for this reason. They
are not failures of the agent, they are failures of the instrument, and they are invisible
in an aggregate score.

### 2.2 The verdict classifier compared positions, not content

Our panel produced, for each task, the agent's patch and the reference patch, and
classified the outcome as `RESOLVED`, `RIGHT REGION`, `WRONG FILE`, or `NO PATCH`.
The classifier parsed diffs into `{path: set of line numbers touched}` and reported
`RIGHT REGION` when the agent's touched lines overlapped the reference's.

This cannot distinguish an exact reproduction from a coincidental one-line overlap. Across
thirty arms, three tasks repeatedly produced byte-identical reference patches and were
recorded as failures:

```
requests_6592   579 bytes
-      425: ("unordered_collection", "unordered"),
+      425: ("unordered_collection", "unordered", "too_early"),

requests_7205   503 bytes
-          if _netrc:
+          if _netrc and any(_netrc):
```

A content-level classifier — comparing the sets of removed and added *lines* rather than
their positions — immediately reports these as `GOLD MATCH`. Introducing it changed the
reading of a completed 10-task screen from 5/10 to 7/10 without re-running anything.

The lesson generalises beyond this competition: an evaluator that reports partial credit
must distinguish "touched the same region" from "produced the same fix," or it will
systematically under-report success and misdirect effort toward already-solved tasks.

### 2.3 The retrieval index was polluted by the harness itself

The skill-based localiser indexes the repository with six fused lexical rankings over
paths, definitions, identifiers, symbol bodies, literals and directory names. On one
representative task the top-ranked candidate was not a source file:

| rank | path | score |
|---|---|---|
| **1** | `.adk_exec_178802a2.py` | **0.51818** |
| 2 | `src/requests/compat.py` | 0.39167 |
| **3** | `src/requests/models.py` | 0.38333 |

Row 3 is the file the reference patch edits. Row 1 is a wrapper the harness writes into the
repository root to invoke the agent's tooling; it contains the issue text in `sys.argv`, so
it matches the query almost perfectly.

Any retrieval component operating inside an agent sandbox must exclude the harness's own
artefacts. Ours now skips all dotfiles. This is a one-line fix that cost several arms to
find, because the symptom was "retrieval is mediocre" rather than "retrieval is ranking
the harness."

### 2.4 One character disabled the localiser entirely

The retrieval script was embedded in the submission as a 16,328-byte payload. It failed to
compile, silently, on every invocation:

| | bytes | backslashes | compiles |
|---|---|---|---|
| value written to disk | 16,328 | 1 | **No** — `SyntaxError` at line 74 |
| correct value | 16,330 | 3 | Yes |

A two-byte difference in a payload larger than 16 KB produced a `SyntaxError` before any
retrieval ran. The agent, receiving a tool error, fell back to `grep` — which is why twenty
arms concluded that "the skill does not help": it was never executing.

The remedy was to author the script with zero backslash characters in its source and to
verify the written file's SHA-256 against an expected constant inside the submission-building
cell. Payload integrity must be checked at the point of use, not at the point of authorship.

---

## 3. What the agent arms established

### 3.1 Topology does not move the number

Five architectures, five distinct trees, evaluated on the same ten-task screen:

| arm | topology | skill | adapter | clock | resolved |
|---|---|---|---|---|---|
| D3 | 3 agents (locate → edit → verify) | yes | no | 4.5 min | **5/10** |
| G15 | 1 agent | never loaded | no | 8 min | 5/30 |
| G18–G20 | 3 agents + critic / verifier | yes | no | 4.5–8 min | 5/30 |
| G21 | 1 agent | loaded 10/10 | no | 4.5 min | 5/10 |
| G23 | 1 agent | yes | `edit_lora` | 4.5 min | 6/10 |
| G26 | 1 agent | yes | no | 8 min | 5/10 |

The same five tasks resolve in every configuration. A critic stage, a verification stage, a
rewritten prompt, and a fine-tuned rank-8 adapter each returned the same five. The one
component with a measurable single-task effect was the deterministic retrieval skill: on a
task whose issue text never names the file, resolution took 16 tool calls without the skill
and 7 with it.

This is a negative result about architecture search in this regime. When the model can
already localise (twelve of thirty tasks reached the correct file), adding agents does not
help, because the residual failure is patch synthesis rather than coordination.

### 3.2 Operational limits must be derived, not assumed

Across forty recorded task runs:

| statistic | value |
|---|---|
| wall clock, median / maximum | 192 s / **471 s** |
| tool calls, median / maximum | 19 / 28 |
| runs exceeding 480 s | **0 of 40** |

Applying candidate guards retroactively:

| guard | runs truncated | of which resolved |
|---|---|---|
| 12 turns | **29 of 40** | **17** |
| 270 s | 12 of 40 | 7 |
| 480 s (adopted) | 0 of 40 | 0 |

A 12-turn ceiling — a plausible-sounding safety limit — would have destroyed 17 of 25
working solutions. An earlier arm did run a 270-second clock and produced fourteen budget
deaths against three at eight minutes on the same tree.

Two further budget findings are specific to this harness and were found by failure. Turns
and tool calls are **separate counters**: `get_status`, `submit_patch`, and skill
invocations are free of the call budget but each consumes a turn. A configuration of 25
calls and 30 turns is therefore unsatisfiable, and did abort runs at exactly turn 30 with
the call budget unspent. Separately, a tool-output cap of 5,000 characters means thirty
calls can approach 37,500 tokens against a 32,768-token context window, so output
compression is a budget control, not a style preference.

### 3.3 Information availability bounds the achievable score

Of the thirty-task working cohort, seven have issue statements that are pointers rather
than descriptions — between 68 and 85 characters, typically a titre and a URL to the actual
report. The sandbox is offline and the hints field is empty in all 129 public tasks. None of
the seven resolved in any arm. They are not a reasoning failure; the agent cannot read the
bug report.

Accounting for the cohort: five resolve, twelve reach the correct file and fail on the
patch, seven are information-starved, and six fail collection for instrument reasons. Any
claim about agent capability must be scoped to the twelve.

---

## 4. The leaderboard trajectory

Three submissions were made:

| ref | date | score | tasks | configuration |
|---|---|---|---|---|
| 57078077 | 2026-10-11 | **0.17** | 10/58 | 120 s / 20 calls / 8 min / 30 turns |
| 58128019 | 2026-11-08 | 0.12 | 7/58 | + adapter, 4.5 min, 30 calls, skill |
| 58224009 | 2026-11-11 | 0.08 | 5/58 | − adapter, 8 min, 28 calls, + repo-specific prompts |

Concurrently, local resolution rose from 5/10 to 7/10. The local and remote signals moved
in opposite directions over the same period.

We do not explain this decline, and we want to be explicit about why. Each submission
changed between three and six variables. Moreover, at 58 tasks with a true rate near 0.17,
the binomial standard deviation is `sqrt(58 × 0.172 × 0.828) ≈ 2.9` tasks, or about 0.05 in
score. A genuinely stable baseline will land between 0.12 and 0.22 roughly two-thirds of
the time. The observed range from 0.17 to 0.08 is five tasks, within two standard
deviations.

**The decline is therefore consistent with both "the interventions actively harmed
performance" and "three draws from a noisy evaluation."** With three data points and
multiple simultaneous changes per point, no causal attribution is available.

One further confound deserves emphasis: the public tasks come from four repositories
(`fastapi` 67, `rich` 48, `requests` 13, `httpx` 1), and the host has confirmed that none of
those repositories appears in the hidden partition. Local tuning on ten tasks from two of
them has no direct relation to the graded distribution.

---

## 5. Pre-registered reproducibility protocol

The response to §4 is not another intervention. It is a variance measurement.

**Step zero (completed).** The archive for ref 57078077 was recovered byte-for-byte from the
submissions API. Its true configuration differs from every local reconstruction: **120 s
command timeout, 20 tool calls, 8 minutes, 30 turns**; `max_output_tokens: 8192`,
`thinking_budget: 2048`, `include_thoughts: true`, and `thinking_level: medium` present; nine
tools plus a `code_analyzer` sub-agent driven by a `prompts/analyzer.md` that none of our
reconstructions contained. The system prompt is **2,088 characters**, not the 2,567 we had
recorded. A zero-delta re-submission must use these values, not our later budget of 28 calls
and 50 turns.

**Protocol.** Submit the recovered archive unchanged, twice (thrice if the daily quota
permits), recording score and resolved count for each run.

**Decision logic, fixed in advance.**

| outcome | interpretation |
|---|---|
| both ≥ 0.14 | baseline reproducible; earlier single-run declines were real |
| one ≥ 0.14, one < 0.14 | variance of at least the observed gap exists; single-submission comparisons of ≤ 3 tasks are uninterpretable |
| both < 0.14 | 0.17 was a high draw; the regression narrative is withdrawn |

**At the time of writing, this protocol has not been executed.** We report it because the
diagnosis is complete and the measurement is not, and we would rather record the
pre-commitment than the result. The distinction between the two is exactly what §4 shows
we have been blurring.

---

## 6. Limitations

**Unexecuted protocol.** The central experiment is specified and not run. Every conclusion
in §4 is conditional.

**Single model.** All results are from one quantised checkpoint. The interactions between
quantisation and tool-call formatting that this competition exposes — truncated
`<|tool_call>` tags under long edits, for instance — may not transfer.

**Small local cohort.** Ten tasks for the screen, thirty for the wider panel, four
repositories, and none of them in the graded set. Local resolution counts carry a noise
floor of one task, measured directly: two runs of the same tree differed by one resolved
task and one edited task.

**One instrument validated.** The content-level `GOLD MATCH` classifier was validated
against the reference patches of the public set. It was not validated against the official
container, because we could not run it.

---

## 7. Conclusion

Thirty-three arms produced no improvement in hidden-set score and one improvement in local
resolution, from five to seven of ten. We argue that the second number should not have been
trusted either: it came from a classifier that could not see success, on an instrument that
cannot see 62% of the benchmark, in a harness whose own wrapper outranked the ground-truth
file in retrieval, executing a skill that had failed to compile.

The transferable findings are instrument defects and operational limits, both stated with
run-level evidence: positional verdicts under-report exact fixes; harness artefacts pollute
in-retrieval indexes; embedded payloads require integrity checks at point of use; turns and
tool calls are separate budgets; and guards must be set above the observed distribution of
successful runs, not below it.

The competitive result is 0.17, which is 10 of 58. The reproducibility of that number is
unknown, and establishing it is the next experiment rather than the last one.

---

## Reproducibility

| claim | source |
|---|---|
| gold-patch taxonomy (§1.2) | `tasks.jsonl` only — no model, no GPU |
| positional-versus-content verdicts (§2.2) | panel outputs plus reference patches; `patch_lines()` in the verdict cell |
| retrieval pollution (§2.3) | skill trace from a panel run |
| payload integrity (§2.4) | SHA-256 assertion in the tree-building cell |
| guard statistics (§3.2) | 40 task runs across four panels |
| leaderboard figures (§4) | Kaggle submissions API |

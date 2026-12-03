# Kaggle Writeup — Submission Package

Everything below is copy-paste ready. Fields in the order the form requests them.

---

## 1. Title (Required)

```
Measuring a Measuring Instrument
```

*Fallback if the field requires the descriptive form:*

```
Measuring a Measuring Instrument: Thirty-Three Arms on a Quantised 31B Software Agent
```

---

## 2. Subtitle

```
Thirty-three arms, five topologies, no hidden-set gain — and the four instrument defects that made all of it unreadable
```

---

## 3. Card and Thumbnail Image

| field | file | size |
|---|---|---|
| Card | `submission/card.png` | 1600 × 900 (16:9) |
| Thumbnail | `submission/thumbnail.png` | 1200 × 675 |

Same artwork. The card shows the divergence between the local screen (rising, 5/10 → 7/10)
and the leaderboard (falling, 0.17 → 0.08), with the four headline numbers.

---

## 4. Submission Track

```
Paper
```

**Verify against the dropdown before saving.** The competition defines this track with id
`163111`; if the dropdown shows a different label for that id, choose the one labelled
*Paper*, *Write-up*, or *Writeup* — it is the track that evaluates documentation rather
than leaderboard score.

---

## 5. Content → Project Description

*(Paste as markdown. ~1,350 words.)*

---

# Measuring a Measuring Instrument

### Thirty-three arms on a quantised 31B software agent

Competitions that score agents on hidden test partitions create a specific hazard: the
feedback available to the competitor is not the signal that determines the score. When the
local instrument and the remote grader disagree, every intervention is selected against a
corrupted objective — and the programme converges, with high confidence, on the wrong answer.

This write-up documents that failure mode with numbers. It makes no claim of a competitive
result. Our best hidden-set score is **0.17 — 10 of 58 tasks**, against a leaderboard maximum
of 0.29 and a median of 0.15. What we have instead is a diagnosis of the instrument we used
to get there, and four defects in it, each demonstrated with run-level evidence.

---

## The task

A repository is supplied at a base commit, alongside a natural-language issue and a hidden
test patch. The agent works in a network-disabled container under a wall-clock and tool-call
budget, then emits a patch. A second, clean container applies it and runs pytest.

Three constraints shape every decision. **Declaration, not code:** the submission is YAML
only; arbitrary Python entrypoints are rejected at validation. **A single base model:**
`gemma-4-31b-it-qat-w4a16-ct`, W4A16-quantised, tensor-parallel across 4× L4. **One global
clock:** every hidden task is evaluated inside a single wall-clock envelope.

The hidden partition holds **58 tasks**. One task is worth 0.01724 on the public leaderboard,
and `1 / 0.01724 = 58` exactly. That arithmetic turned out to be a more reliable source of
truth about the benchmark than several technical documents, two of which reasoned about a
120-task set and consequently recommended halving the per-task budget — a change that would
have destroyed a quarter of working runs.

### What the reference fixes look like

Before building anything, the gold patches were characterised over a nine-task working set:

| quantity | value |
|---|---|
| median changed lines per task | **4** |
| tasks with ≤ 5 changed lines | 6 of 9 |
| single-file tasks | 9 of 9 |
| single-hunk tasks | 8 of 9 |
| pure-insertion tasks | **0 of 9** |

Every reference fix edits existing code; none appends. By shape: extend a condition (3),
move a line or block (2), add a keyword argument at a call site (1), restructure a branch
(1), add a class with an import (2). This is a design constraint, not trivia — an
instruction to "append the missing code" is wrong for the entire set.

---

## Four instrument defects

### 1. The local evaluator is invalid for 62% of the public benchmark

Fed the reference patch itself, our local harness resolves **52 of 129** tasks. The official
container resolves **127**. The gap is environment, not agent behaviour.

Two mechanisms. First, the grader's sandbox is `python:3.13-slim` with compatibility shims
installed for `imp` and `telnetlib`, both removed from recent Python; a local runner without
them fails at collection on any test importing `flasgger`. Second, the grader installs the
repository editable from a wheelhouse, so imports resolve to the working tree — without that
step, a local run can import a pre-installed copy of the same library that does not contain
the bug.

Six of our thirty working-cohort tasks abort this way. They are instrument failures, and in
an aggregate score they are invisible.

### 2. The verdict classifier compared positions, not content

Our panel parsed each diff into `{path: set of line numbers touched}` and reported
`RIGHT REGION` on overlap with the reference. That cannot distinguish an exact reproduction
from a coincidental one-line overlap. Three tasks repeatedly produced byte-identical gold
patches and were recorded as failures for **thirty consecutive arms**:

```
requests_6592   579 bytes
-      425: ("unordered_collection", "unordered"),
+      425: ("unordered_collection", "unordered", "too_early"),

requests_7205   503 bytes
-          if _netrc:
+          if _netrc and any(_netrc):
```

A content-level classifier — comparing removed and added *lines* rather than their
positions — reports these as `GOLD MATCH` immediately. Introducing it changed a completed
screen from 5/10 to 7/10 **without re-running anything**.

### 3. The retrieval index was polluted by the harness itself

Our localiser fuses six lexical rankings. On a representative task the top candidate was not
a source file:

| rank | path | score |
|---|---|---|
| **1** | `.adk_exec_178802a2.py` | **0.51818** |
| 2 | `src/requests/compat.py` | 0.39167 |
| **3** | `src/requests/models.py` | 0.38333 |

Row 3 is the file the reference patch edits. Row 1 is a wrapper the harness writes into the
repository root to invoke tooling; it carries the issue text in `sys.argv`, so it matches the
query almost perfectly. Any retrieval component inside an agent sandbox must exclude the
harness's own artefacts. Ours now skips dotfiles — a one-line fix that cost several arms,
because the symptom presented as "retrieval is mediocre" rather than "retrieval is ranking
the harness."

### 4. One character disabled the localiser entirely

The retrieval script shipped as a 16,328-byte embedded payload and failed to compile on every
invocation, silently:

| | bytes | backslashes | compiles |
|---|---|---|---|
| written to disk | 16,328 | 1 | **No** — SyntaxError at line 74 |
| correct | 16,330 | 3 | Yes |

A two-byte difference in a 16 KB payload. The agent received a tool error and fell back to
`grep` — which is why twenty arms concluded that "the skill does not help." It never ran.
Payload integrity must be asserted at the point of use, not the point of authorship.

---

## What the arms established

### Topology does not move the number

| arm | topology | skill | adapter | clock | resolved |
|---|---|---|---|---|---|
| D3 | 3 agents (locate → edit → verify) | yes | no | 4.5 min | **5/10** |
| G15 | 1 agent | never loaded | no | 8 min | 5/30 |
| G18–G20 | 3 agents + critic / verifier | yes | no | 4.5–8 min | 5/30 |
| G21 | 1 agent | loaded 10/10 | no | 4.5 min | 5/10 |
| G23 | 1 agent | yes | `edit_lora` | 4.5 min | 6/10 |
| G26 | 1 agent | yes | no | 8 min | 5/10 |

The same five tasks resolve in every configuration. A critic stage, a verification stage, a
rewritten prompt and a rank-8 fine-tune each returned the same five. The only component with
a measurable single-task effect was the deterministic retrieval skill: on a task whose issue
never names the file, resolution took **16 tool calls without it and 7 with it.**

This is a negative result about architecture search in this regime. When the model already
localises — twelve of thirty tasks reached the correct file — adding agents does not help,
because the residual failure is patch synthesis rather than coordination.

### Operational limits must be derived, not assumed

Across 40 recorded task runs: median **192 s**, 19 tool calls, maximum **471 s**, and
**zero** runs exceeding 480 s. Applying candidate guards retroactively:

| guard | runs truncated | of which resolved |
|---|---|---|
| 12 turns | **29 of 40** | **17** |
| 270 s | 12 of 40 | 7 |
| 480 s (adopted) | 0 of 40 | 0 |

A 12-turn ceiling — a plausible-sounding safety limit — would have destroyed 17 of 25 working
solutions.

Two further findings came from failure. Turns and tool calls are **separate counters**:
`get_status`, `submit_patch` and skill invocations are free of the call budget but each
consumes a turn, so a configuration of 25 calls and 30 turns is unsatisfiable and did abort
runs at turn 30 with the call budget unspent. And a 5,000-character tool-output cap means
thirty calls can approach 37,500 tokens against a 32,768-token window, making output
compression a budget control rather than a style preference.

### Information availability bounds the achievable score

Seven of the thirty cohort tasks have issue statements that are pointers, not descriptions —
68 to 85 characters, typically a title and a URL. The sandbox is offline and the hints field
is empty in all 129 public tasks. **None of the seven resolved in any arm.** They are not
reasoning failures; the agent cannot read the bug report.

Accounting for the cohort: five resolve, twelve reach the correct file and fail on the patch,
seven are information-starved, six fail collection for instrument reasons. Any capability
claim must be scoped to the twelve.

---

## The leaderboard trajectory

| ref | date | score | tasks | configuration |
|---|---|---|---|---|
| 57078077 | 2026-10-11 | **0.17** | 10/58 | 120 s / 20 calls / 8 min / 30 turns |
| 58128019 | 2026-11-08 | 0.12 | 7/58 | + adapter, 4.5 min, 30 calls, skill |
| 58224009 | 2026-11-11 | 0.08 | 5/58 | − adapter, 8 min, 28 calls, + repo-specific prompts |

Concurrently, local resolution rose from 5/10 to 7/10. Local and remote signals moved in
opposite directions over the same period.

We do not explain the decline, and we are explicit about why. Each submission changed between
three and six variables. At 58 tasks with a true rate near 0.17, the binomial standard
deviation is `sqrt(58 × 0.172 × 0.828) ≈ 2.9` tasks — about 0.05 in score. A stable baseline
lands between 0.12 and 0.22 roughly two-thirds of the time. The observed range from 0.17 to
0.08 is five tasks: **within two standard deviations.**

The decline is consistent with both "the interventions harmed performance" and "three draws
from a noisy evaluation." With three points and multiple simultaneous changes per point, no
causal attribution is available. One further confound matters: the public tasks come from
four repositories (`fastapi` 67, `rich` 48, `requests` 13, `httpx` 1), and the host confirmed
none of them appears in the hidden partition. Local tuning on ten tasks from two of them has
no direct relation to the graded distribution.

---

## What we would do next

Not another intervention — a variance measurement, pre-registered.

**Step zero is done.** The archive was recovered byte-for-byte from the submissions API, and
its true configuration differs from every local reconstruction: **120 s / 20 calls / 8 min /
30 turns**, `max_output_tokens: 8192`, `thinking_budget: 2048`, `include_thoughts: true`. The
system prompt is **2,088 characters** — terse and repository-agnostic, as we had argued, but
23% shorter than we had recorded. It also contains a `prompts/analyzer.md` for the
`code_analyzer` sub-agent that none of our reconstructions had, meaning the baseline's prompt
surface was never once reproduced across thirty-three arms.

A zero-delta re-submission therefore uses the artifact's own budget, not our later 28 calls
and 50 turns. Then: submit it unchanged, twice, and apply a decision rule fixed in advance.

| outcome | interpretation |
|---|---|
| both ≥ 0.14 | baseline reproducible; earlier single-run declines were real |
| one ≥ 0.14, one < 0.14 | variance of at least the observed gap exists; single-submission comparisons of ≤ 3 tasks are uninterpretable |
| both < 0.14 | 0.17 was a high draw; the regression narrative is withdrawn |

**This protocol has not been executed.** We record the pre-commitment rather than the result,
because the distinction between the two is precisely what the three submissions above
illustrate we had been blurring.

---

## Limitations

**The protocol is unexecuted** — every conclusion about the decline is conditional. **One
model only** — all results come from a single quantised checkpoint, so quantisation-related
tool-formatting effects may not transfer. **Small local cohort** — ten tasks for the screen,
thirty for the panel, four repositories, none in the graded set, with a measured noise floor
of one task: two runs of the same tree differed by one resolved and one edited task. **One
instrument validated** — the content-level classifier was validated against public reference
patches, not against the official container, which we could not run.

---

## Conclusion

Thirty-three arms produced no improvement in hidden-set score and one improvement in local
resolution, from five to seven of ten. Neither number should have been trusted: the second
came from a classifier that could not see success, on an instrument that cannot see 62% of
the benchmark, in a harness whose own wrapper outranked the ground-truth file in retrieval,
executing a skill that had failed to compile.

The transferable findings are instrument defects and operational limits, both stated with
run-level evidence: positional verdicts under-report exact fixes; harness artefacts pollute
in-sandbox retrieval indexes; embedded payloads require integrity checks at point of use;
turns and tool calls are separate budgets; and guards must be set above the observed
distribution of successful runs, not below it.

The competitive result is 0.17 — 10 of 58. Its reproducibility is unknown, and establishing
it is the next experiment rather than the last one.

---

*Reproducibility: every quantitative claim above is traceable to `tasks.jsonl` alone, to a
recorded panel run, or to the Kaggle submissions API. The gold-patch taxonomy in the opening
section requires no model and no GPU.*

---

## 6. Content → Project Links

| label | URL | note |
|---|---|---|
| Competition | `https://www.kaggle.com/competitions/gemma-4-developer-agent` | |
| Submission dataset | `https://www.kaggle.com/datasets/joshdilipkumarpatel/gemma4dev-submission` | starter tree the agent is built from |
| Baseline submission ref | `https://www.kaggle.com/competitions/gemma-4-developer-agent/submissions` | ref 57078077, 0.17 |

**If you have published a notebook,** add it here — a public notebook link materially
strengthens a paper-track entry. If not, the dataset link plus the ref number are sufficient;
do not link a private notebook, since reviewers cannot open it.

---

## Pre-submit checklist

- [ ] Title field populated (required to save)
- [ ] Submission track set to **Paper** (id 163111 — confirm in dropdown)
- [ ] Card image uploaded — `submission/card.png`
- [ ] Thumbnail uploaded — `submission/thumbnail.png`
- [ ] Project Description pasted as markdown
- [ ] Project Links added
- [ ] Preview the rendered page once: the tables must not overflow

**Do not change the paper text to claim a score improvement.** The document is honest about
an unexecuted protocol and a within-noise leaderboard decline; that honesty is the entry's
strongest quality and the first thing a reviewer will check.

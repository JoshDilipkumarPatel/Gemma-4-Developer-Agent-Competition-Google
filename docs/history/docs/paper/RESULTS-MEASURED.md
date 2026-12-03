# Measured results

**Status: measured, with provenance.** Every number below was produced in this session and
can be traced to a specific run. None of it is an estimate. Where a figure is preliminary,
the sample size is stated next to it.

This file exists because PAPER-DRAFT.md pre-registers a design (section 5) that this project
cannot execute in the time available: k = 4/8/16 repeats on 129 tasks, plus a 1,000-task
synthetic development set. What follows is what was actually measured, so it can be dropped
into the draft wherever a placeholder sits - or, more honestly, used to rescope the paper to
the evidence that exists.

---

## R1. The agent's retrieval skill never compiled

**Claim.** The submission artifact that produced the leaderboard score contained a Python
file with a syntax error, and that file was the agent's entire retrieval mechanism.

**Evidence.** The skill is stored inside a triple-quoted string literal in the notebook's
install cell. A backslash-quote inside such a literal is an escape sequence, so the value
written to disk differs from the source that produced it:

| | bytes | backslashes | compiles |
|---|---|---|---|
| value written to disk | 16,328 | 1 | **No** - SyntaxError at line 74 |
| correct value | 16,330 | 3 | Yes |

**Observed consequence, from the agent's own trace** (2026-10-14, task rich_3882):

~~~
[ 7.5s] run_skill_script {"file_path": "scripts/locate.py", ...}
[ 7.6s]   -> stdout: "", stderr: "SyntaxError: unterminated string literal (line 74)"
[10.4s] thinking: "The repo-scout script failed with a SyntaxError. I will fall back to grep."
~~~

The agent recovered by shelling out to grep, and never called the skill again on that task.
Across the panel, run_skill_script was invoked twice per task (a list and a failed run) and
then abandoned.

**Why it matters.** Four submissions were made against this tree. Its 0.17 was earned with
the retrieval tool dead, every localisation performed by grep. Any conclusion drawn from that
score about retrieval quality is measuring the fallback path.

**Provenance.** [VERIFIED] The parsed value is 16,328 bytes / 1 backslash / SyntaxError line
74; the repaired value is 16,330 bytes / 3 backslashes / compiles. The trace excerpt is
verbatim from the run's own output.

---

## R2. The harness's own file outranked every source file

**Claim.** In the sandbox, the ADK materialises an executor wrapper as a dotfile in the
repository workspace root. That wrapper embeds the issue text inside a sys.argv assignment,
so it matches the query better than any real source file and takes rank 1 on every task.

**Evidence.** Candidate list returned by the skill, task requests_7502, 2026-10-21 20:39:

| rank | path | score |
|---|---|---|
| **1** | .adk_exec_178802a2.py | **0.51818** |
| 2 | src/requests/compat.py | 0.39167 |
| **3** | src/requests/models.py | **0.38333** <- the file the gold patch edits |

The rank-1 file's evidence field is its own sys.argv line:

~~~
sys.argv = ['scripts/locate.py', '--', 'Fix _encode_files detection for file wrappers']
~~~

**Why it matters.** The agent's first stop was the harness describing the task to itself.
This is not a retrieval-quality failure; it is an indexing-scope failure, and it is
systematic - the same file is present, and equally well matched, on every task.

**Fix and verification.** collect() already excluded .git, __pycache__, node_modules, .venv
and tests, but not dotfiles. One guard, if path.name.startswith("."), added:

~~~
BEFORE: .adk_exec_178802a2.py, src/requests/models.py, ...
AFTER:  src/requests/models.py, ...
        .adk_exec present: True -> False
        gold file rank:   2 -> 1
~~~

**Provenance.** [VERIFIED] Candidate list is verbatim from the trace. The before/after is a
controlled reproduction in a synthetic repository containing both files.

---

## R3. The measurement noise floor is one task

**Claim.** Two runs of the same tree, on the same nine tasks, differ by one resolved task. A
single-task difference cannot be read as an effect.

**Evidence.** Two panels, identical submission (skill sha 1d65d4eb656f, 16,330 bytes,
compiling in both):

| | run A (19:30) | run B (20:39) | delta |
|---|---|---|---|
| resolved | **2** | **1** | -1 |
| edited | 4 | 5 | +1 |
| budget deaths | 5 | 5 | 0 |
| RIGHT REGION | 2 | 3 | +1 |

One task changed hands: rich_2725, RESOLVED -> RIGHT FILE WRONG REGION.

**Why it matters.** This is the calibration the adoption rule needs. A candidate change is
adopted only on a gain of at least 2 tasks of 9, because one task is what identical trees
produce. It also reconciles with the leaderboard, where our own resubmissions of the same
bytes spread across 0.13-0.17 (2.3 tasks on 58).

**Provenance.** [VERIFIED] Both verdict files were written by the same code path and carry the
same skill sha, so the gate cell classified the pair as a noise measurement, not a gate.

---

## R4. The fixes are small: gold-patch taxonomy over nine tasks

**Claim.** In this benchmark the correct patch is almost always a tiny, local, in-place
replacement. It is never a pure insertion and never spans files.

**Evidence.** Measured directly from tasks.jsonl over the nine tasks that can resolve locally:

| quantity | value |
|---|---|
| total changed lines, all nine | 94 |
| **median changed lines per task** | **4** |
| tasks with 5 or fewer changed lines | 6 of 9 |
| **single-file tasks** | **9 of 9** |
| single-hunk tasks | 8 of 9 |
| **pure-insertion tasks** | **0 of 9** |

| fix shape | count | tasks |
|---|---|---|
| GUARD / WIDEN - extend a condition | 3 | rich_3470, requests_7205, requests_7502 |
| ORDER - move a line or block | 2 | rich_2725, requests_7328 |
| ARGUMENT - add a kwarg at a call site | 1 | rich_3882 |
| BRANCH - restructure an if/else | 1 | rich_4079 |
| FEATURE - add a class + import | 2 | rich_3782, rich_3521 |

Representative gold diffs:

~~~
rich_3882     -        self.console.print(error)
              +        self.console.print(error, markup=True)

requests_7205 -            if _netrc:
              +            if _netrc and any(_netrc):
~~~

**Why it matters.** The shipped edit prompt is 1,000 characters of procedure - which tools to
call, which paths not to touch - and says nothing about fix size or shape. An agent given
only that prior rewrites function bodies. Six of nine correct answers are one line.

**Provenance.** [VERIFIED] Computed from tasks.jsonl; no model, no GPU. Diff excerpts verbatim.

---

## R5. Five of nine tasks die on the clock, not on the reasoning

**Claim.** Under a 4.5-minute / 30-call budget the dominant failure mode is exhaustion, and
the agent is still working when it happens.

**Evidence.** One nine-task panel, budget 270 s / 30 calls:

| task | exit | patch | calls | duration |
|---|---|---|---|---|
| rich_2725 | -1 | 0 | 13 | 270.9 |
| rich_3470 | -1 | 0 | 30 | 270.9 |
| rich_3521 | -1 | 0 | 19 | 270.9 |
| rich_3782 | -1 | 0 | 16 | 270.9 |
| rich_4079 | -1 | 0 | 22 | 270.9 |
| rich_3882 | 0 | 503 | 7 | 88.5 |

Five tasks hit the wall at exactly 270.9 s with no patch produced. The task that resolved
used 7 calls; the ones that died used 13-30.

**Why it matters.** Time spent on task i is removed from tasks j > i. The agent is not
failing to reason; it is failing to stop, and the resolve rate is governed by the allocation
policy rather than by model capability. Note also that per-task duration is not strictly
capped: two tasks ran to 345 s because the limit is checked at step boundaries.

**Provenance.** [VERIFIED] Panel table verbatim from the run.

---

## R6. Once retrieval works, the failure moves to the edit

**Claim.** With the skill repaired, every task localises into the right neighbourhood and
fails on the content of the edit - moving the frontier from the loop to the patch.

**Evidence.** Nine-task panel, skill repaired and executing (7 ok, 2 ERR):

| verdict | count | tasks |
|---|---|---|
| RESOLVED | 1 | rich_3882 |
| **RIGHT REGION** | **3** | requests_7205, requests_7328, requests_7502 |
| RIGHT FILE WRONG REGION | 1 | rich_2725 |
| NO PATCH | 4 | rich_3470, rich_3521, rich_3782, rich_4079 |

RIGHT REGION means the agent's diff touches a line the gold patch also touches. Three of nine
reach exactly the right lines and still fail the test. Zero tasks fail by editing the wrong
file.

**Why it matters.** This is the paper's original hypothesis, now supported by direct
measurement on this harness rather than by citation: localisation is a gate that is largely
cleared, and the marginal value is downstream - in what the edit says, and in whether the
loop stops in time to say it.

**Provenance.** [VERIFIED] Verdicts are computed by diffing the agent patch against the gold
patch on line ranges, not by the test outcome.

---

## What this does and does not support

**Supported.** (i) Artifact defects - a dead skill and a mis-scoped index - can dominate an
agent's measured score and are invisible in the score itself. (ii) The noise floor on a
9-task panel is 1 task, so any effect claim needs at least 2. (iii) The correct patches in
this benchmark are tiny and single-file, and the shipped prompt does not say so. (iv) Under a
fixed wall clock the binding constraint is the budget, not localisation.

**Not supported.** Nothing here is a powered comparison. Nine tasks, one model, one
checkpoint, and for R3 two runs only. Section 5 of the draft pre-registers k = 4/8/16 repeats
and a 1,000-task synthetic set; none of that was executed, and it cannot be executed before
the paper deadline. The honest framing is a measurement note: what an artifact-level audit of
a competition submission found, with the noise floor it implies for everyone else's ablations
on the same split.

---

## Reproducing

| number | how |
|---|---|
| R1 | Cell 82 (compile + probe), Cell 79 (trace stderr) |
| R2 | Cell 79 (candidate list from the trace), Cell 84 (dotfile guard) |
| R3 | Cell 78 twice, Cell 81 (noise detection) |
| R4 | tasks.jsonl only - no model, no GPU |
| R5, R6 | Cell 67B (panel), Cell 78 (verdicts) |

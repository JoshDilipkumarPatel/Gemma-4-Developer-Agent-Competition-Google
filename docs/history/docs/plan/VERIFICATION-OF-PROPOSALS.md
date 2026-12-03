# Verification of the proposed upgrades

Every claim in the review was checked against the artifact. Three are correct, one is
impossible as specified, and two rest on numbers that contradict our own records.

---

## Confirmed

### The locate prompt contradicts its own tool list - VERIFIED

sub_agents/locate.yaml declares:

    tools:
      - read_file
      - run_command
      - search_similar_code

prompts/locate.md says, verbatim:

> You have read_file, run_command and search_similar_code. There is no graph tool here.

**The prompt denies a tool the agent is holding.** That is a real defect regardless of any
version history: the agent is told the capability does not exist, so it will not use it.
Either delete the sentence or add the tools - but the two files cannot both be right.

Note also that get_code_neighbors and get_code_subgraph are NOT declared. So the claim that
the agent "has graph tools but is told it does not" is only true of search_similar_code.

### edit_agent cannot see its own mistakes - VERIFIED

sub_agents/edit.yaml, in full:

    tools:
      - read_file
      - edit_file

No shell, no test, no feedback. The only consumer of the edit is verify_agent, which has
run_command and submit_patch but **no edit_file** - so it can detect a broken edit and
cannot repair it. The "blind patching" diagnosis is correct, and the proposed one-turn
py_compile check is the cheapest fix available.

### The tree is three stages, and the tool sets match the review - VERIFIED

agent.yaml is a SequentialAgent over locate -> edit -> verify with disallow_transfer on every
child. Tool sets, budgets (300 s / 30 calls / 4.5 min / 60 turns) and the sampling config
(temperature 0.2, thinking_budget 2048) all match what the review describes.

---

## Impossible as specified

### Shipping the three missing wheels cannot work - VERIFIED

The diagnosis is right: dirty_equals, inline_snapshot and typing_inspection are absent from
all 124 wheels in the dataset. They are pure-Python and their absence does cause collection
errors.

**But the proposed fix has no mechanism.** Three independent reasons:

1. **The submission layout has no place for wheels.** README 2.2 lists agent.yaml,
   eval_config.yaml, configs/, prompts/, sub_agents/, adapters/ and skills/. There is no
   wheels/ and no requirements file.
2. **Test dependencies come from a harness-managed cache.** README 4.2 step 5:
   "install_test_dependencies: Streams cached unpacked site-packages into the container
   Python environment". The competitor does not supply that cache.
3. **Verification runs in a fresh Container B.** README 8.2 step 1 rebuilds the environment
   from scratch. Nothing the agent installs in its own sandbox survives into verification,
   and any .pth or sitecustomize the patch touches is explicitly stripped and reset.

So a competitor cannot add packages to the scoring environment. This is a harness limitation,
not a fixable submission defect - and it is worth recording as such.

---

## Wrong, and consequential

### "You forfeit 10 of 20 tasks" - the real number is different, and smaller

Of the 10 fastapi tasks in the 20-task cohort, **2** reference a missing package in their
test patch (fastapi_14349, fastapi_14361). Not 10.

Across all 67 fastapi tasks, 21 reference a missing package in their own test patch. The
other 46 do not.

**This matters more than the wheel question, because the conclusion is the opposite one.**
If 46 fastapi tasks are collectable, excluding the entire repository was the wrong call and
the panel is 9 tasks when it could be ~46 - a five-fold increase in measurement power, with
no submission change at all.

The caveat, measured on one snapshot: 23.6% of the repository's own test files import a
missing package at module level (98 of 416), and there is no conftest.py to poison the whole
suite. So a task whose *specific* test file imports one will still fail collection. The
honest expectation is roughly 46 minus a quarter of them, around 35 usable tasks - still four
times the current panel.

### "Top leaderboard is 0.12-0.17" - contradicted by our own snapshot

Recorded earlier from the live leaderboard (2026-10-21 05:27 UTC, 3,357 teams):

| position | score |
|---|---|
| 3 teams | **0.24** |
| 32 teams | 0.22 |
| median | 0.13 |
| us | 0.17, rank 720 |

The top is 0.24, not 0.17. The gap from us to first is **4.1 tasks on 58**, not "top tier is
far away". Treating 0.17 as near-ceiling would misprice every remaining decision.

### "Swegemma 0.2.11 fixed the graph tools: 79-94 chars to 5,763 chars, 70% point to ground truth" - no evidence

This is the load-bearing claim behind Upgrade 2, and nothing in the workspace supports it.
The forum evidence gathered is titles only (the pages are JS-rendered), and no versioned
changelog was captured.

What we do know, from our own traces: **the panel never called a graph tool at all.**
Tool histograms read run_command, read_file, list_skills, edit_file, submit_patch. Zero
calls to search_similar_code, get_code_neighbors or get_code_subgraph. So we have no
measurement of their quality in either version, and no basis to claim they improved.

That does not make Upgrade 2 wrong - it makes it **untested**. The prompt contradiction is
the real defect, and fixing that is cheap and justified on its own.

### "Tens of GPU hours wasted on phantom LoRA training" - we never trained

The zero-B finding is right. No training was ever run in this project against those adapters,
so no GPU hours were lost to them. What they would have cost is the thing that was avoided.

---

## What this changes about the plan

Ranked by expected value per unit of risk, using only what the artifact supports:

| # | action | evidence | risk | expected |
|---|---|---|---|---|
| 1 | **Re-include fastapi, minus the 21 affected tasks** | 46 of 67 do not reference a missing package | low - it is a cohort change, not a tree change | panel 9 -> ~35 tasks |
| 2 | **Fix the locate.md contradiction** | the prompt denies a declared tool | low - one line | unknown, but free |
| 3 | **Give edit_agent one py_compile check** | edit.yaml has no feedback; verify.yaml cannot edit | medium - adds a call to a 30-call budget | repairs syntax errors before verify |
| 4 | Cells 80 and 84 to APPLY = True | already built and gated | low | the two Phase 3 interventions |

**Action 1 is the one to do first.** It does not touch the agent at all - it widens the
measurement. Nine tasks cannot distinguish a one-task effect from noise; thirty-five can.
Every other decision in this project is currently limited by that panel size.

---

## Provenance

| claim | how checked |
|---|---|
| wheels absent | listing all 124 dataset wheels |
| 21 of 67 fastapi tasks affected | scanning each task's test_patch |
| 23.6% of test files import a missing package | reading 416 test files from snapshots/fastapi_14349.tgz |
| no conftest.py | listing the snapshot |
| submission has no wheels slot | README 2.2 layout |
| verification is a fresh container | README 8.2 |
| locate.md contradicts locate.yaml | reading both from the tree |
| edit.yaml has no shell | reading it from the dataset |
| graph tools never called | tool histograms in the panel traces |

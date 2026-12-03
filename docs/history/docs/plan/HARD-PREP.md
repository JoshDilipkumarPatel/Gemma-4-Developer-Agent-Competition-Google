# HARD PREP — measure on CPU, spend GPU once

## The idea

Localization is deterministic. `locate.py` + a repo snapshot in, a ranked payload out —
no model, no server, no agent, no budget. So the whole retrieval stage can be measured
**on CPU, with zero GPU quota**, before a single panel runs.

Everything below was found that way.

## What was built

`tools/bench_localizer.py` runs the skill over each task's snapshot and reports:

| metric | question |
|---|---|
| file hit@1/5/10 | is the gold file in the candidate list? |
| **SOURCE** | does the returned source COVER the gold changed lines? |
| **OUTLINE** | for a pure insertion, does the outline point at the gap? |
| **REACHABLE** | source or outline — **the ceiling on any edit prompt** |

REACHABLE is the number that matters. If the skill never shows the agent the line that
has to change, no prompt can save that task, and blaming the model is wrong.

## Two benchmark bugs found and fixed

1. **Context lines were counted as gold targets.** A hunk `@@ -262,7 @@` covers 7 old
   lines; only one of them is the change. Counting all 7 made the target span two
   functions and every coverage check failed.
2. **Insertions have no removed line.** A patch that ADDS a class has no `-` line at all,
   so gold lines came out empty. An insertion lands at the current old-side position.

Both were found because the numbers looked wrong, not because a test caught them.

## The improvement it drove

Measured on a six-task working set:

| | v3 | **v6** |
|---|---|---|
| file hit@5 | 83.3% | 83.3% |
| SOURCE covers the gold lines | 66.7% | **83.3%** |
| REACHABLE | 66.7% | **83.3%** |

**+16.7 points with zero GPU.**

### Why the 16 points were being lost

The skill picked ONE symbol per file, by BM25 over its body. But the edit target is the
symbol that ENCLOSES an evidence line — the line that matched the issue. `rich_3882`
proved it: file rank 1, correct file, and the offered symbol still was not the one to edit.

### The fix

`locate.py` v6 now returns, per candidate:

* `source` — the winning symbol's body (unchanged)
* **`enclosing`** — every symbol that encloses an evidence line, **with its source**
* **`outline`** — top-level symbols with line ranges, so an INSERTION has a visible home
* a window of context when no symbol encloses a module-level evidence line

For `rich_3882` that now yields three symbols with source, including
`on_validate_error 258-265` — the exact gold symbol.

## What this means for the run

The model is not the first thing to fix. **83.3% of tasks are REACHABLE; the other 16.7%
cannot be fixed by any prompt.** So the target is: convert reachable tasks into resolved
tasks, and accept the unreachable ones as a floor.

## Order of operations from here

1. **Cell 94 on Kaggle, CPU only.** It measures all 129 tasks and costs no quota.
   Run it BEFORE the panel; it decides whether the current skill is worth a GPU run.
2. Read REACHABLE. If it is near 83%, the skill is done and the remaining work is the
   edit prompt.
3. Only then spend a panel.

## Files

| what | where |
|---|---|
| offline benchmark | `tools/bench_localizer.py` |
| Kaggle CPU cell | `cells/CELL-94-offline-localizer-bench.py` |
| the skill | `submission/current/skills/repo-scout/scripts/locate.py` |
| six extracted snapshots | `data/repos/<task>/` |
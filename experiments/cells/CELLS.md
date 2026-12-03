# Cells — the final set

**Ten cells, down from sixteen.** Cells 81, 83, 87, 88, 91, 92 and 93 each rewrote one
file at runtime. They are retired to `cells/archive/` because **Cell 95 installs the
finished bundle in one go**.

| Cell | What it does | File | Lines | sha256 (12) |
|---|---|---|---|---|
| **78** | fallback: repair the skill in place | `CELL-78-repair-skill-after-44e.py` | 169 | `c68a6e14409c` |
| **79** | fired + gold rank | `CELL-79-skill-fired.py` | 193 | `af18a1c41964` |
| **80** | older 129-task file benchmark | `CELL-80-localizer-benchmark.py` | 188 | `c10ee2b7e123` |
| **82** | only if Cell 45 was skipped | `CELL-82-resolve-model-path.py` | 71 | `1a9a9baeb88e` |
| **84** | batch vs the run-C baseline | `CELL-84-batch-vs-baseline.py` | 104 | `0243a70407c4` |
| **85** | proves the skill before a panel | `CELL-85-raw-skill-observation.py` | 110 | `68e225715226` |
| **86** | per-step timeline: where the calls go | `CELL-86-per-step-timeline.py` | 122 | `6f52308b6271` |
| **89** | the stage REPORTS | `CELL-89-stage-reports.py` | 87 | `847bcce163eb` |
| **94** | CPU-ONLY benchmark over 129 tasks | `CELL-94-offline-localizer-bench.py` | 192 | `89e9f892ca16` |
| **95** | INSTALLS THE FINISHED BUNDLE - replaces 81/83/87/88/91/92/93 | `CELL-95-install-bundle.py` | 441 | `bf6ddbfa7a86` |
| **96** | EXPERIMENT: edit gains get_code_neighbors | `CELL-96-edit-graph-tool.py` | 145 | `c9d6cdf74da8` |
| **97** | tests the compaction theory on real traces | `CELL-97-context-accounting.py` | 117 | `76d4dea419c4` |

---

# RUN ORDER

```
44c  ->  44d  ->  44e          restore + install the runtime bundle
     ->  Cell 95               INSTALL THE FINISHED BUNDLE        <- the only patch cell
     ->  Cell 85               prove the skill (30s, no GPU)
     ->  Cell 94               CPU-only benchmark over 129 tasks  <- no GPU, no quota
     ->  46 -> 46b -> 46c      server + budget S
     ->  67 (20 tasks)         the panel
     ->  84 -> 86 -> 89 -> 79  read it
```

Cell 95 supersedes every runtime patch. If only the skill is wrong, **Cell 78** repairs it
in place, or the archived **Cell 81** reinstalls just the skill.

---

# What Cell 95 installs

| file | bytes | sha256 (12) |
|---|---|---|
| `agent.yaml` | 277 | `ae5e6eaea9f2` |
| `configs/sampling.yaml` | 162 | `6ae9cdb51ad4` |
| `configs/sampling-locate.yaml` | 129 | `c145809aa4cf` |
| `eval_config.yaml` | 392 | `95dc2d748142` |
| `prompts/locate.md` | 1602 | `95b1991566c8` |
| `prompts/edit.md` | 1295 | `c10ffb6798bf` |
| `prompts/verify.md` | 1433 | `9827cf6b9aa0` |
| `skills/repo-scout/SKILL.md` | 3427 | `8c6d10e34665` |
| `skills/repo-scout/scripts/locate.py` | 23363 | `7f6f45d5d7f9` |
| `sub_agents/locate.yaml` | 379 | `d4603ccc4608` |
| `sub_agents/edit.yaml` | 370 | `c674b6a6d11d` |
| `sub_agents/verify.yaml` | 363 | `822ea065a84f` |

---

# The contracts the prompts now satisfy

| agent | tools declared | what its prompt says |
|---|---|---|
| locate | **none** (skill only) | run the skill once; it has NO file tools; the report MUST carry the SOURCE block verbatim |
| edit | `run_command`, `edit_file` | the code is in `{locate_report}`; grep is the reader; edit by call 6 |
| verify | `run_command`, `submit_patch`, `get_status` | `get_status` first; one narrow test; then submit |

**Checked statically by `tools/prompt_contract.py`** — every `!include` resolves, every tool
a prompt names is declared, every declared tool is named or explicitly denied, and every
field `SKILL.md` documents actually appears in the script's output.

```
CONTRACT OK - every prompt matches its tools and its payload
```

---

# The offline benchmark

`tools/bench_localizer.py` and **Cell 94**. CPU only, no GPU, no quota. Reports:

| metric | question |
|---|---|
| file hit@1/5/10 | is the gold file in the candidate list |
| SOURCE | does the returned source cover the gold changed lines |
| OUTLINE | for an insertion, does the outline point at the gap |
| **REACHABLE** | source or outline - **the ceiling on any edit prompt** |

Six-task working set, before and after the enclosing-symbol view:

| | v3 | v6 |
|---|---|---|
| SOURCE covers the gold lines | 66.7% | **83.3%** |
| REACHABLE | 66.7% | **83.3%** |

**+16.7 points with zero GPU.** The 129-task number comes from Cell 94, which costs nothing.

---

# Baseline to beat - run C

```
fired 20/20   gold in the list 20/20   gold at rank1 55%   gold at rank<=5 95%
resolved 3/20   budget deaths 9/20   test failures 6
```

The number that matters: **does `edit_file` appear on the tasks that died?** rich_3470 made
31 calls and 0 edits; rich_3782 made 12 calls and 0 edits.
---

# 16 Oct - budget decision, reversed

The README says the budget is participant-set, and the defaults are far more generous than
ours (60 min / 100 calls vs our 4.5 / 30). We tried raising it and reverted.

**The tight cap stays, on purpose.** A budget is a cap, not a reservation - so raising it
costs nothing on an easy task, which is exactly why raising it proves nothing. The graded
run may use its own budget, and a submission that only works with a generous ceiling has
not been tested. The target is to finish comfortably inside 4.5 minutes and 30 calls; the
architecture does that in three calls because the skill hands over the source instead of
making the agent page a 2,666-line file at 150 lines a read.

If a task cannot finish there, that is real signal about the agent loop.
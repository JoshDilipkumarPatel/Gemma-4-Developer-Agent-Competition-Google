# Two full runs — 8 minutes, 30 tasks, both branches

Both use the competition's own 8-minute cap. Four hours each. The cost is worth it only if
you read the traces, not just the score — which is what Cell 116 is for.

---

## Before either run — 1 minute

**[GRADER](final-gamma-4-GRADER.ipynb)**, Cells 111 and 114. They print the scorer's own
source. Two answers change what you do next:

| question | why it matters |
|---|---|
| is `pass_to_pass` enforced? | if yes, our "wrong region" failures may be collateral breakage, not wrong fixes — and that is a different bug |
| does the task carry `FAIL_TO_PASS` to the agent? | if yes, the prompt can name the exact test that must pass, which makes call-12 easy |

---

## Run 1 — ours, multi-agent

**[final-gamma-4-FULL-G6.ipynb](final-gamma-4-FULL-G6.ipynb)** — 30 tasks, 8 min, ~4 h.

`SequentialAgent(locate, edit, verify)`, 9 tools, the tree that measured **9/10 edited, 1
death, 5/10 resolved** at 4.5 minutes. Same tree, twice the clock.

```
96 X1B   98 Cell 80   100 Cell 84   102 Cell 86   110 Cell 93
112 Cell 94   114 Cell 96   116 Cell 98   118 Cell 99
120 Cell 102  122 Cell 103  127 Cell 105
146 Cell 46 (restart server)   160 Cell 83 -> GO   162 Cell 87 -> ARM
164 Cell 67B -> the panel (MODE=FULL, 30 tasks, ~4 h)
then 180 Cell 116, 182 Cell 78, 185 Cell 101
```

**Gate: `ARM: G6`.** Anything else, stop.

---

## Run 2 — theirs, single agent

**[final-gamma-4-FULL-SINGLE.ipynb](final-gamma-4-FULL-SINGLE.ipynb)** — 30 tasks, 8 min, ~4 h.

One `swe_agent`. **Lean-6 + the repo-scout skill.** Prompt v2: turn-1 specification,
call-12 rule, AST outline for long files, ±40-line windowing before the edit,
`docs_src/` targeting, environment immunity, loop detector, no scratch files, clean exit.

```
96 X1B   98 Cell 80   100 Cell 84   102 Cell 86   110 Cell 93
112 Cell 94  114 Cell 96  116 Cell 98  118 Cell 99
136 Cell 115  <- THE RESTRUCTURE: single agent, 8 min, skill restored
148 Cell 46 (restart server)   162 Cell 83 -> GO   164 Cell 87
166 Cell 67B -> the panel (MODE=FULL, 30 tasks, ~4 h)
then 182 Cell 116, 184 Cell 78, 187 Cell 101
```

**Gate: `ARM: G15`.** Anything else, stop.

---

## The descriptive answer — read this, not the score

**Cell 116 reads the traces and prints the first-edit call for every task.**

| median first edit | what it proves |
|---|---|
| **≈12** | the single-agent contract works and the multi-agent handoff was the problem — keep going down this road |
| **≈29** | the architecture was never the difference; the prompt is the lever, and the multi-agent tree is fine |

**Before either run, on record:** three agents, 10 rich tasks, **first edit at call 29, 32,
31**; `locate` used 12–20 calls and 180–240 of 270 seconds.

### Paste back three blocks per run

```
Cell 116   first_edit_calls / calls / edits
Cell 78    the verdict paste-block (resolved, edited, deaths, 1stEd per task)
Cell 101   the patches, verbatim
```

Cell 101 matters most for the five targets that have never resolved: **`rich_3470`,
`rich_3521`, `rich_3782`, `rich_4079`.** With 8 minutes and an early edit they should
finally write something — and then we see whether the model's guess is right.

---

## What is already settled — do not re-test

| finding | evidence |
|---|---|
| localisation is solved | 9/9 rich, 6/6 fastapi reached the correct file |
| the five-canary ceiling held for fifteen arms | five tasks ever resolved, never six |
| `thinking_level` is a depth governor | F2 removed it: 60 s/turn, a canary died |
| `include_thoughts: false` buys no latency | G12 kept the same four deaths as G9 |
| the retry loop improves a patch but could not fit | G9: `rich_3052` 680 → 1,122 B, deaths 1 → 4 |
| graph tools are never called | 0 uses in 20 tasks |
| scratch files are score-neutral | Cell 109 removed 3/3 and changed nothing |
| `requests` is unscoreable here | gold-equal patches scored zero |
| **the 4.5-minute cap was ours** | Cell 46c hardcoded `max_time_minutes: 4.5` and asserted it |
| **fastapi collection failures are local** | gold patches pass 52/129 in a notebook, 127/129 in Docker |


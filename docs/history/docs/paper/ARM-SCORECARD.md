# Scorecard — every measured arm

Fourteen arms on rich, three on fastapi. The five-canary ceiling did not move in
fourteen rich arms; fastapi went 0/10 -> 1/10 the moment paging was fixed.

## Rich cohort

| # | arm | tree | resolved | edited | deaths | note |
|---|---|---|---|---|---|---|
| 1 | **P1** | 09e2ecf9c969 | 5/30 | 15 | 15 | skill repaired |
| 2 | **P2** | bd203352acbd | 5/30 | 20 | 10 | + dotfile filter |
| 3 | **P3** | f910e9ec42b6 | 5/30 | 18 | 12 | + fix shapes |
| 4 | **E1** | b53a2c77fbf8 | **4/10** | 7 | 3 | reasoning protocol — lost rich_3043 |
| 5 | **V2R** | 69daeecf1baf | 5/10 | 8 | 2 | |
| 6 | **D2** | 701faff872aa | 5/10 | 9 | 1 | |
| 7 | **D3** | 169feac38e44 | 5/10 | **10** | **0** | best pipeline |
| 8 | **H1** | 4c30c90038c7 | 5/10 | 9 | 1 | |
| 9 | **F2** | a074a69ab3bc | **4/10** | 5 | **5** | thinking_level removed — lost rich_2725 |
| 10 | **F1** | 35f06b14d2b1 | 5/10 | 6 | 4 | + syntax firewall |
| 11 | **G3** | 2788073c7f0e | 5/10 | **9/10** | **1** | + context isolation + graph tools |
| 12 | **G9** | 72743559dbb3 | 5/10 | 6/10 | **4** | topology: LoopAgent x2(edit, check) |

## FastAPI cohort — ten tasks, identical across both arms

| arm | tree | resolved | edited | deaths | collection |
|---|---|---|---|---|---|
| G3 | 2788073c7f0e | **0/10** | 2 | 4 | 4 |
| G6 | Cell 105 added | **1/10** | **8** | **1** | 4 |
| G10 | Cell 105 + 109 | **0/10** | 8 | 2 | 4 |

### What the two fastapi runs establish

1. **FastAPI is not unscoreable.** 6 of 10 collect. The earlier reading that it was
   a dead repo family was wrong.
2. **Paging was the bottleneck.** The four zero-patch tasks in G3 became three
   patches and one resolution in G6. `fastapi_14873` RESOLVED with 1,679 B.
   Cell 105 moved three of four off zero.
3. **The paging fix was the only real fastapi lever.** edited 2 -> 8, deaths 4 -> 1.
   Its one resolution did not reproduce (G10: 0/10), so fastapi is worth 0.0 to 0.1
   per task, not the 0.5 I twice claimed.
4. **The scratch fix works and buys nothing.** Three scratch files in G6, three
   different filenames, all gone in G10. Patches are now pure source. Resolution did
   not change: an extra untracked file never failed a test. Keep Cell 109 because
   clean patches are readable, do not count it as a lever.
5. **The remaining defects are named.**

| defect | evidence | fix |
|---|---|---|
| scratch files in the patch | `reproduction_script.py`, `reproduce_issue.py`, `reproduce_bug.py` — three names, three tasks | Cell 109 (built, not run) |
| collection failures | 4 of 10, both arms, unchanged by any agent change | not fixable agent-side |
| wrong patches on the two that reached test | `routing.py`, `dependencies/utils.py` — right files | Cell 106 / G9 retry |

## The retry loop: proven on the patch, starved by the clock

| | G3 (no loop) | G9 (loop) |
|---|---|---|
| resolved | 5/10 | 5/10 |
| canaries | 5/5 | 5/5 |
| edited | 9/10 | **6/10** |
| budget deaths | **1** | **4** |
| rich_3052 patch | 680 B | **1,122 B** |

**The loop did what it was built to do — rich_3052 grew 65%** because the second
iteration read the check failure and added to the patch. **But every task now pays
for two passes from one 270 s budget**, so edited fell and deaths quadrupled.

**G12 (loop + `include_thoughts: false`) is the only configuration that can show
whether a second pass fits inside the clock.** The latency fix is not a second
idea — it is the precondition for the one already proven.

## The finding that has held for fifteen arms

**The union of every rich task that has ever resolved is five.**

```
rich_3882   10/10 arms      rich_2943   10/10      rich_3006   10/10
rich_2725    9/10           rich_3043    9/10
```

**Nothing else has ever resolved on rich.** The only two regressions were arms that
changed generation (F2: `thinking_level`; E1: the reasoning protocol).

## What moved and what did not

| change | edited | deaths | resolved |
|---|---|---|---|
| piping, prompts, tools (9 arms) | 6-15 | 0-15 | **never above 5** |
| Cell 102 + 103 (G3) | **6 -> 9** | **4 -> 1** | 5 |
| Cell 105 on fastapi (G6) | **2 -> 8** | **4 -> 1** | **0 -> 1** |

**Coverage is now solved on both repos. Resolution is not.** Every remaining failure
is a patch that reached the right file and was wrong.

## Untested

| arm | what it changes |
|---|---|
| **G9** | topology: LoopAgent x2(edit, check), no submit — gives a second attempt |
| **G10** | G6 + Cell 109 — stops the scratch file |
| **G8** | G3 minus the early submit on edit |
| **G5** | G3 + `include_thoughts: false` |
| **G7** | G3 + grouped multi-hunk edits |


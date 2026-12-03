# Execution plan - one page, everything

Updated after the P1 panel and the Cell 84 flip. The tree is now **P2** and the next run is
the 45-minute screen.

---

## 1. Where we are

| | |
|---|---|
| **current tree** | **P2** - skill repaired + Cell 86 tool sync + Cell 84 dotfile filter |
| **ruler** | P1 panel: 30 tasks, **resolved 5** (16.7%) |
| **skill** | 16,577 bytes, sha changes with Cell 84, compiles |
| **next run** | MODE = "SCREEN", 10 tasks, ~45 min |
| **skill outcome** | 30 ok, 0 ERR in P1 - retrieval works on every task |

**P1 breakdown, which is the thing every decision hangs on:**

| | n | mechanism |
|---|---|---|
| RESOLVED | 5 | - |
| RIGHT REGION | 7 | localised correctly, edited wrongly |
| NO PATCH | 15 | **13 never called edit_file at all** |
| COLLECTION | 3 | all fastapi, correct patches, harness-side |
| budget deaths | 15 | half the panel dies at 270.9 s |
| median calls | - | RESOLVED 14, RIGHT REGION 15, **NO PATCH 22** |

**There is no B0 on disk.** The two verdict files with different timestamps are one panel read
twice; Cell 78 now keys on the panel fingerprint so that cannot recur.

---

## 2. What the P2 screen decides

Cell 84 removes the ADK executor shim from the candidate list. Measured behaviour:

| trace | shim rank | why |
|---|---|---|
| requests_7502 | **1** (0.51818) | real files matched weakly; best was 0.38333 |
| httpx_3672 | **8** (0.48024) | real files matched strongly; best was 0.76720 |

**The shim score is nearly constant (0.48-0.52)** because it embeds the issue text, so it
matches regardless of the repository. **It loses on easy tasks and wins on hard ones** - it
steals rank precisely where retrieval is weakest.

**So the pool is 2-3 tasks, and it cannot touch the other 22:**

| | n | why Cell 84 cannot help |
|---|---|---|
| never edited | 13 | locate burns the budget; tools are run_command-heavy |
| RIGHT REGION | 7 | they already localise correctly |
| collection errors | 3 | harness-side |

**A screen result of 5 to 5, or 5 to 6, is a plausible outcome and not a failure of the run.**
It means the shim was not costing resolution on those ten tasks. That is information, and it
costs 45 minutes rather than 2h15m.

---

## 3. The cost protocol

### Screen - MODE = "SCREEN", 45 minutes

    "rich_2725", "rich_3882", "rich_2943", "rich_3006", "rich_3043",   # resolved in P1
    "rich_3470", "requests_7205", "requests_6592", "requests_7433", "rich_3052"  # did not

Five detect regressions, five detect gains. All ten validated: exist in the catalogue, no
phantom resolver, no unshipped test package. **fastapi excluded** - three of six returned
exit 2 in P1 despite correct patches.

**The rule the cell prints: no movement -> do not promote; 2 or more -> run FULL.**

A screen that gains 1 and loses 1 has told you the change is noise. 2h15m would not change
that conclusion.

### The promotion path

    Cell 67B   MODE = "FULL"      the tree is already the arm; change one string
    Cell 78  ->  Cell 81

### Screen B, if Screen A still feels slow - 10 minutes

Cell 72's method, recovered from the commented block: load the model, give it the issue and a
candidate list, ask which file to edit, score against the gold file broken down by retrieval
rank. **No sandbox, no agent loop, no 4.5-minute budget.** Cannot measure resolution, but can
tell you in ten minutes whether a retrieval or prompt change moved the file-hit rate.

---

## 4. Every cell, and its state

| cell | state | what it does |
|---|---|---|
| 44c-44e | **run** | restores the shipped tree |
| X1B | **APPLY = True** | writes locate.py from base64, verified |
| Cell 86 | **APPLY = True** | atomic tool/prompt sync, idempotent |
| **Cell 84** | **APPLY = True** | dotfile filter - **now in the tree; this is P2** |
| Cell 80 | **APPLY = False** | inserts the five fix shapes into edit.md - this is P3 |
| Cell 85 | run | adapter canary - reports no adapters and stops cleanly |
| Cell 67B | **run** | SCREEN (10) / FULL (30) / SMOKE (1) |
| Cell 83 | **run** | preflight, GO / NO-GO, deletes stale sandboxes |
| Cell 87 | **run** | arm manifest, must say **ARM: P2** |
| Cell 78 | **run** | verdict, keyed on the panel fingerprint |
| Cell 79 | run | sandbox stderr in full, plus the mtime verdict |
| Cell 88 | **run, free** | edit forensics: why an edit ran and produced nothing |
| Cell 82 | run | skill outside the sandbox |
| Cell 81 | run | Gate G1 |

---

## 5. The immediate run

    Cell 88      free, 2 min    why rich_3521 and requests_6644 produced nothing
    Cell 83      must say GO, and the skill must read 16577 bytes
    Cell 87      must say ARM: P2
    Cell 67B     MODE = "SCREEN"
    Cell 78
    Cell 81

**Cell 83's skill block is the check that Cell 84 landed:**

    bytes          : 16577   backslashes: 3
    compiles       : True

**If it still reads 16330, Cell 84 did not take** and Cell 87 will say P1. Running the panel
anyway would measure the wrong tree - the exact failure this preflight exists to catch.

---

## 6. What comes after the screen

| screen result | meaning | action |
|---|---|---|
| **net 2 or more** | Cell 84 helps | promote to FULL, then spend one submission |
| **net 0** | the shim was not costing resolution here | keep Cell 84 (it is correct regardless), move to P3 |
| **net -1 or worse** | a regression | revert Cell 84, investigate the task that broke |
| **1 up, 1 down** | noise | do not promote; treat as net 0 |

**Then P3: Cell 80.** It targets the seven RIGHT REGION tasks, and it has the strongest prior
in the project - Cell 70 and 71 recorded a prompt change lifting file-hit from 9/20 to 11/20,
ten points, with byte-identical outputs proving the adapter was not responsible.

---

## 7. Remaining interventions, in order

| # | change | pool | risk | evidence |
|---|---|---|---|---|
| **done** | Cell 84 dotfiles | 2-3 | low | shim wins on hard tasks only |
| **next** | Cell 80 fix shapes | 7 RIGHT REGION | low | 9/20 to 11/20 recorded, from prompt text |
| **last** | Locate cutoff | 13 NO PATCH | **high** | rich_2943 edited at call 15 of 16 |

**On the locate cutoff - the risk is real and unpriced.** An 8-call cap would cut rich_2943
before it reports, and Gate G1 requires zero regressions. It has the largest pool and the
highest chance of losing what already works. **If you try it, do it last.**

---

## 8. Settled, and not

**Settled, measured:**

- the skill works: 30 of 30 tasks returned candidates
- the adapter is inert: zero-B matrices, and 11/20 == 11/20 byte-identical in the original record
- a prompt change moved file-hit by ten points in this project's own history
- retrieval is not the bottleneck: seven tasks localise to the right lines and still fail
- the budget is the bottleneck for half the panel: 15 of 30 die at 270.9 s
- the noise floor on this tree is one task, measured directly
- the shim steals rank on hard tasks, not easy ones

**Not settled:**

- whether the dotfile filter converts any of the 2-3 tasks it can reach. **The screen answers this.**
- whether the edit prompt moves resolution. **Cell 80, the highest-confidence remaining bet.**
- whether a locate cutoff helps or harms. Real regression risk.
- whether fastapi can be scored at all. **Treat it as unavailable** and stop paying for six
  tasks that cannot resolve.

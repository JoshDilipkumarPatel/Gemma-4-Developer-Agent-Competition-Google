# RUN SHEET - ARM E1, in order

Run the cells in the order below, NOT in notebook order. The intervention cells sit at
index 123-133, which is after Cell 87 at 121 - running top to bottom strikes the manifest
before anything has been applied.

Every step says what to expect. If a step does not print that, stop there.

## Before you start

- Runtime: GPU, 4x L4. Internet: off.
- Attach the competition dataset.
- A SCREEN is 10 tasks, about 45 minutes.

Already set in the notebook:

| cell | state |
|---|---|
| Cell X1B | APPLY = True |
| Cell 86 | APPLY = True |
| Cell 84 | APPLY = True |
| Cell 80 | APPLY = True |
| Cell 90 | APPLY = True |
| Cell 92 | APPLY = True |
| Cells 89, 91, 93, 94 | APPLY = False |
| Cell 67B | MODE = SCREEN |

---

# PHASE 1 - build the environment

### 1. Cell 44 - install the wheelhouse

Pip finishes, no red errors. Several minutes.

### 2. Cell 44b - pin torch to the vLLM build

Torch version matches the vLLM wheel.

### 3. Cell 44c - restore the submission tree

The submission directory is repopulated from the dataset.

### 4. Cell 44d - install the C5 locate.md

Writes one file.

### 5. Cell 44e - install D1-D4

Nine files written. This is the shipped tree.

THIS IS THE RESET POINT. If the tree is ever unknown, run 44c then 44e and you are back
to shipped. It does NOT undo 80, 84, 86, 90 or 92 - those run after it.

---

# PHASE 2 - the intervention under test (ARM E1)

Six cells, in this order. Each is idempotent: a second run says already applied.

### 6. Cell X1B - write the skill from base64   APPLY = True

Expected:

    bytes      : 16330
    backslashes: 3
    sha256     : 1d65d4eb656f
    compiles   : True
    SKILL ON DISK

If it says 16328 bytes or does not compile, STOP. That is the broken shipped skill.

### 7. Cell 86 - atomic tool/prompt sync   APPLY = True

Nine checks ok, then written: three files. A later run says ALREADY APPLIED. Both correct.

### 8. Cell 84 - dotfile filter   APPLY = True

    before : 16330 bytes
    anchor found: True
    after  : 16577 bytes
    compiles: True
    RESULT: dotfiles skipped

### 9. Cell 80 - fix shapes   APPLY = True

before 1000 chars, after 1939 chars, fields 3 -> 3.
If it says the section is already present, that is fine.

### 10. Cell 90 - stop the py_compile loop   APPLY = True

Nine checks ok, then written: edit.md. Replaces the unsatisfiable bullet with an
exit-code test and python3 -S.

### 11. Cell 92 - the reasoning protocol   APPLY = True

After larger than before, all checks ok. edit.md now OPENS with the three questions.

Order note: Cell 92 prepends and Cell 80 inserts after the original opening line, so they
compose either way. Run 80 before 92 anyway - it matches the order that was tested.

---

# PHASE 3 - start the server

### 12. Cell 45 - write the submission zip

Zip built, no errors.

### 13. Cell 46 - start the server

vLLM starts and server_up prints a base_url. Several minutes on 4x L4.
Do not continue until it prints.

### 14. Cell 46b - confirm the model is bound

Model list is non-empty.

### 15. Cell 46c - write and prove the shipped budget

    4.5 minutes, 30 calls, 60 turns

If these differ, STOP. The budget must be 270 s and 30 calls or the panel is not
comparable to P3.

### 16. Cell 85 - adapter canary   (optional, one minute)

no adapters/ directory in the submission, and a clean stop.
That is the correct answer - this tree ships no adapter. It is not an error.

---

# PHASE 4 - verify the tree, then spend the panel

### 17. Cell 83 - PREFLIGHT

    [1] the skill
      bytes     : 16577   backslashes: 3
      compiles  : True
    [2] sandboxes on disk
      found     : 0
    [3] server state
      models bound : True
    GO

If it says NO-GO, fix what it names. Do not run the panel.

16577 bytes is the check that Cell 84 landed. 16330 means it did not.

### 18. Cell 87 - ARM MANIFEST

    skill_compiles         ON
    dotfile_filter         ON
    locate_prompt_synced   ON
    edit_grants_shell      ON
    edit_prompt_synced     ON
    fix_shapes_present     ON
    thinking_level_removed off
    pycompile_loop_fixed   ON
    edit_reasoning         ON
    edit_verifies          off
    locate_capped          off
    reproduction_stripped  off

    ARM: E1
    TREE ID: 57ef80893fe4

If it says anything other than ARM: E1, STOP. An unnamed or wrongly named tree cannot
be compared, and the panel would be 45 minutes of unattributable data.

57ef80893fe4 is the exact expected tree id. A different id under the same name means the
tree has drifted.

### 19. Cell 67B - THE PANEL   MODE = SCREEN, 10 tasks, about 45 minutes

    panel: 10 task(s), MODE=SCREEN
      about 45 minutes at 4.5 min/task
      screen rule: no movement -> do not promote; 2+ -> run FULL

The ten tasks:

    rich_2725  rich_3882  rich_2943  rich_3006  rich_3043     <- resolved in P3
    rich_3470  requests_7205  requests_6592  requests_7433  rich_3052   <- not resolved

Last line: resolved N/10.

P3 scored 5/10 on these ten - the five rich tasks. That is the number to beat.

---

# PHASE 5 - score it

### 20. Cell 78 - THE PANEL VERDICT

No GPU, seconds. A per-task table, then:

    resolved : N of 10
    skill outcome : 10 ok, 0 ERR

If skill outcome is not 10 ok, stop - the skill is broken and nothing else matters.

### 21. Cell 81 - GATE G1

Compares the two most recent verdicts on tree id. It names both arms and prints the
delta table.

---

# THE DECISION RULE

| screen result | meaning | next |
|---|---|---|
| 7/10 or better | E1 converted 2+ with no regression | promote: Cell 67B MODE = FULL, 30 tasks, 2h15m |
| 6/10 | +1, below the gate | do not promote; take R1 (Cell 94) |
| 5/10 | no movement | do not promote; the edit prompt is not the lever |
| 4/10 or worse | a regression | revert Cells 90 and 92, run 44c/44e, take R1 |

Do not promote on 5/10. A 30-task panel that gains nothing costs 2h15m for the same
answer the screen already gave.

---

# IF SOMETHING GOES WRONG

| symptom | cause | fix |
|---|---|---|
| Cell 87 says UNRECOGNISED | an APPLY cell did not run, or ran out of order | re-run 44c, 44e, then Phase 2 in order |
| Cell 87 says P3 | Cells 90 and 92 did not take | check their output for written: |
| Cell 83 says bytes 16330 | Cell 84 did not take | re-run Cell 84 |
| Cell 83 finds a STALE sandbox | the skill changed under a live sandbox | let it delete; it does so automatically |
| panel exit=2 | collection error, harness side | ignore; those tasks cannot resolve here |
| panel exit=-1 | budget death | that is the frontier, not a bug |

To return to the shipped tree: Cell 44c, then 44e, then re-run the Phase 2 cells you want.

# RUNBOOK - the orderly sequence

Every step is numbered. **Do not skip a GATE** - each one exists because skipping it
already cost GPU time at least once.

Sections:
- **A. Fresh session** (wheelhouse + restart) - do once per new Kaggle session
- **B. Bundle install** - after every restart
- **C. Server**
- **D. Measure**
- **E. Full panel** - only before a submission

---

## A. FRESH SESSION - once, at the start

| # | Cell | What it does | Check before moving on |
|---|---|---|---|
| A1 | **Cell 43** | L4x4 check | 4 GPUs visible |
| A2 | **Cell 44** | wheelhouse install, ~12 min | 32 installed / 9 skipped |
| A3 | **Cell 44b** | pin torch 2.10.0+cu128 | pin applied |
| A4 | **RESTART THE KERNEL** |  | mandatory - vLLM needs the new torch on disk |

> Skip A1-A4 only if this session already has the wheelhouse installed and torch pinned.

---

## B. BUNDLE INSTALL - after every restart

| # | Cell | What it does | GATE |
|---|---|---|---|
| B1 | **Cell 44c** | restore the bundle from the dataset | bundle present |
| B2 | **Cell 44d** | C5 locate.md bridge | ok |
| B3 | **Cell 44e** | install D1-D4 | writes the **BROKEN** skill - expected |
| B4 | **Cell 81** | install the shipped escape-free skill | **must print PASS** |
| B5 | **Cell 45** | sampling guard + MODEL_PATH | MODEL_PATH resolved |
| B6 | **Cell 83** | normalise configs + locate budget 1024 | **must print PASS** |
| B7 | **Cell 85** | prove the skill | **18184 bytes, sha 6ad457ec, 0 backslashes, .pth (none present)** |

**B4 is the one that gets skipped.** Cell 44e writes a `locate.py` whose line 74 is a
SyntaxError, so every `run_skill_script` call fails silently and the agent falls back to
grep. A panel run in that state measures grep, not the retriever - and still produces a
full, believable table.

Cell 83 now **refuses to run** if the skill is not the shipped revision, and Cell 85
proves it independently. Run both.

---

## C. SERVER

| # | Cell | What it does | Check |
|---|---|---|---|
| C1 | **Cell 46** | start the vLLM server, ~15-20 min | server up |
| C2 | **Cell 46b** | server check | model responds |
| C3 | **Cell 46c** | budget S | `timeout 300 / 30 calls / 4.5 min / 60 turns` |

---

## D. MEASURE - the cheap loop

| # | Cell | What it does |
|---|---|---|
| D1 | **Cell 67** | 3-task batch |
| D2 | **Cell 84** | read the flips against run C |
| D3 | **Cell 79** | skill fired + gold rank |
| D4 | **Cell 67** | 5-task batch (same session, server still up) |
| D5 | **Cell 84** | read the flips |
| D6 | **Cell 79** | skill fired + gold rank |

### D1 - the 3-task clock batch

```python
TASK_IDS = ["rich_3470", "rich_3782", "rich_3882"]
```

| task | run-C gold rank | run-C exit | why it is here |
|---|---|---|---|
| `rich_3470` | 1 | **death** | died WITH rank-1 gold -> pure clock case |
| `rich_3782` | 1 | **death** | same |
| `rich_3882` | 1 | resolved | control - must not regress |

### D4 - the 5-task follow-up

```python
TASK_IDS = ["rich_3521", "rich_4079", "rich_2725", "requests_7427", "requests_7328"]
```

| task | run-C gold rank | run-C exit | why |
|---|---|---|---|
| `rich_3521` | 1 | test fail | edit case |
| `rich_4079` | 2 | test fail | edit case |
| `rich_2725` | 2 | resolved | control |
| `requests_7427` | 2 | resolved | control |
| `requests_7328` | 1 | death | clock case |

**8 tasks, ~56 min, less GPU than one 20-task panel** - and every row has a known
baseline, so Cell 84 reports flips directly.

---

## E. FULL PANEL - only before a submission

```python
TASK_IDS = [
    "fastapi_14349", "fastapi_14356", "fastapi_14361", "fastapi_14430",
    "fastapi_14458", "fastapi_14479", "fastapi_14873", "fastapi_15023",
    "fastapi_15588", "fastapi_9425", "requests_7205", "requests_7328",
    "requests_7427", "requests_7502", "rich_2725", "rich_3470",
    "rich_3521", "rich_3782", "rich_3882", "rich_4079",
]
```

Then **Cell 84** and **Cell 79**. This is the set with the run-C baseline; changing the
cohort is what made two earlier panels unreadable against each other.

---

## Decision rule for the 3-task batch - fixed BEFORE you run it

| observation | reading | next |
|---|---|---|
| deaths flip to patch/resolve AND controls hold | the thinking cut works | keep 1024, move to edit quality |
| deaths fall but a control breaks | the budget was load-bearing | try 2048 |
| **nothing changes** | the time is **not** going into thinking | measure per-stage `elapsed_s` - already in the traces |

---

## Baseline to beat - run C (shipped skill installed)

```
fired 20/20   gold in the candidate list 20/20
gold at rank 1: 55%      gold at rank <= 5: 95%
resolved 3/20            budget deaths 9/20        test failures 6
```

All three wins came from the candidate list (gold rank 2, 2, 1).
Measurable cohort (rich + requests, 10 tasks): **3/10 = 30%**.

| run | retriever | resolved | deaths |
|---|---|---|---|
| A | dead (broken skill) | 2 | 8 |
| B | repaired old revision | 2 | 12 |
| **C** | **shipped revision** | **3** | **9** |

---

## Cost

| panel | wall | GPU quota |
|---|---|---|
| 20 tasks | 110 min | ~7.3 GPU-h (24% of a 30 h week) |
| 8 tasks | 56 min | ~3.7 GPU-h |
| **3 tasks** | **34 min** | **~2.2 GPU-h (7%)** |

The ~20 min server bring-up is paid either way, so **one session with two small batches
beats two sessions with one each**.

---

## The cells

| Cell | File | sha256 (12) | Origin |
|---|---|---|---|
| **78** | `CELL-78-repair-skill-after-44e.py` | `c68a6e14409c` | fallback only if Cell 81 will not run |
| **79** | `CELL-79-skill-fired.py` | `af18a1c41964` | after a panel: did it fire, and where was gold ranked |
| **80** | `CELL-80-localizer-benchmark.py` | `c10ee2b7e123` | standalone, CPU only, no GPU |
| **81** | `CELL-81-install-shipped-skill.py` | `95ae6a5e1c10` | installs the shipped skill - MANDATORY |
| **82** | `CELL-82-resolve-model-path.py` | `1a9a9baeb88e` | only if Cell 45 was skipped |
| **83** | `CELL-83-locate-thinking-budget.py` | `9a162f7aa812` | normalises configs + lean locate budget |
| **84** | `CELL-84-batch-vs-baseline.py` | `0243a70407c4` | reads a batch against the run-C baseline |
| **85** | `CELL-85-raw-skill-observation.py` | `1f934fe9852f` | proves the skill before a panel |

**If your copy's sha differs, ask for the full cell.** A changed cell is always re-sent in full.

---

## What NOT to change

- **the retriever** - gold is in the top ten on 20/20, top five on 19/20. No headroom.
- **`thinking_level`** - must stay omitted on the vLLM endpoint (README 147-149).
- **`eval_config.yaml`** - the harness reads it; 4.5 min / 30 calls is correct.
- **the model** - `gemma-4-31b-it-qat-w4a16-ct` is the only one `ALLOWED_MODEL_NAMES` permits.

## Hard-won rules

1. **Never put a stray file inside `submission/`.** Only `.yaml .yml .md .txt .py .json .safetensors`
   are allowed; anything else fails validation and **every task dies in under a second**. A
   `locate.py.before-repair` did exactly this. Backups go to `/kaggle/working/_backups/`.
2. **Judge stderr with the `.pth` noise filtered.** The cutlass hook prints a traceback on
   every interpreter start, inside the sandbox as well as out.
3. **Paste a cell whole.** Cell 81 defines `SKILL_DIR`/`SHIPPED`; pasting only its tail gives
   `NameError`.
4. **Prove the prerequisite before spending GPU.** Cell 85 is 30 seconds.

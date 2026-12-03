# Gemma 4 Developer Agent — Handbook

Version: 2026-11-20. Final deadline: **2 Dec 2026, 23:59 UTC**. Writing style: ASD-STE100.

This handbook has seven parts:

1. The problem, as the data defines it
2. The facts, with their source and their confidence
3. Where the project lost time
4. How I would run this project from day one
5. The plan for the remaining 12 days
6. Procedures and pseudocode
7. The knowledge graph

Each fact has a tag:

| tag | meaning |
|---|---|
| **[M]** | We measured it in this project. |
| **[D]** | It is in the competition data or `HARNESS_README.md`. |
| **[P]** | A public notebook, thread or paper states it. We did not reproduce it. |
| **[H]** | It is a hypothesis. Do not decide on it alone. |

---

## 1. The problem

### 1.1 What the grader does [D]

```
for task in hidden_tasks:                      # about 120 tasks, NOT the 129 in tasks.jsonl
    container_A = fresh_snapshot(task)         # repo at base_commit, no future git history
    run_agent(container_A, budget=eval_config) # your agent.yaml + prompts + tools
    patch = submitted_patch or git_diff(container_A)   # a missing submit_patch is NOT a zero
    patch = strip(patch, tests/, test_*.py, conftest.py, pytest.ini, pyproject.toml, ...)

    container_B = fresh_snapshot(task)
    apply(patch, 4 passes)                     # git apply, -3, whitespace, --recount, -p0, patch
    reset(files named in test_patch)
    apply(task.test_patch)
    resolved = pytest exit 0 AND passed > 0 AND failures == 0 AND no required test skipped

score = resolved_count / tasks_in_split        # public half ~60 tasks, private half ~60 tasks
```

Five rules come from this loop:

1. An empty diff is the only guaranteed zero. A missing `submit_patch` is not a zero.
2. An edit to a test file or a runner config is removed before grading. It costs a call and gives nothing.
3. A new file under `/workspace` ships in the patch. A scratch file there can break the patch.
4. The grader resets every test file. The fix must be in library code.
5. The hidden test checks exact names, messages and status codes.

### 1.2 The limits [D]

| limit | value | effect |
|---|---|---|
| total wall clock | 12 h for all hidden tasks, setup included | the per-task cap must fit inside it |
| per-task cap | set by `eval_config.yaml` | default 60 min, so you must set it |
| context window | 32,768 tokens | prompt + thinking + output |
| compaction | at 14,336 tokens, every 15 events | old tool results disappear from history |
| `run_command` output | 5,000 chars | |
| `read_file` | 150 lines / 10,000 chars | |
| one base model | 31B, 12B, E4B or E2B | every agent uses the same base |
| adapters | `.safetensors`, rank ≤ 128, total < 3 GiB | |
| submissions | about 1 per day, **1 pending at a time** [P] | queues have run 20+ h [P] |

### 1.3 The cap arithmetic [D][P]

```
hidden_tasks       = 120
overhead_per_task  = 0.5 min      # setup + verification, reported by a scored run [P]
wall               = 720 min

worst_case(cap)    = hidden_tasks * (cap + overhead_per_task)

cap 4.5  ->  600 min   fits
cap 5.5  ->  720 min   limit
cap 6.0  ->  780 min   fits only if many tasks end early
cap 8.0  -> 1020 min   does not fit unless most tasks stop on the call cap
```

The 0.17 tree had an 8-minute cap and a 20-call cap. It finished because the call cap stopped most
tasks early. A higher call cap with an 8-minute clock is a risk to the whole submission.

---

## 2. The facts

### 2.1 Our graded submissions [M]

| ref | date | tree | public |
|---|---|---|---|
| 56519616 | 24 Sep | baseline, 8-minute cap | no score |
| **57078077** | 11 Oct | **one agent, 10 tools, `code_analyzer`, 20 calls, 8 min, no skill, no LoRA** | **0.17** |
| 58128019 | 8 Nov | G24, one agent, `edit_lora` r8, 4.5 min | 0.12 |
| 58224009 | 11 Nov | G31, `repo-scout` skill, 28 calls, 8 min | 0.08 |
| 58622886 | 20 Nov | **G37** = 57078077 body + 6 fixes | 0.17 |
| **58710042** | 22 Nov | **G38 Unified** = G37 + budget 1024, temp 1.0, 6 core tools | pending |

### 2.2 How to read a public score [P]

| quantity | value |
|---|---|
| tasks in the public split | about 60 |
| value of one task | about 0.017 |
| 0.17 | about 10 tasks |
| 0.24 (top) | about 14 tasks |
| gap to the top | **about 4 tasks** |
| run-to-run SD of an identical bundle | 1.4–1.8 tasks |
| 95% range of one score at 0.17 | about 0.08–0.27 |
| two identical 31B passes | flipped 15% of tasks |

**Consequence.** 0.12 vs 0.17 is inside the noise of one draw. 0.08 vs 0.17 is at the edge of it.
One submission cannot rank two bundles that are 0.03 apart.

**Correction to an earlier statement.** An earlier reply said "an empty patch gives a 0.08 floor".
That is wrong. An empty patch resolves 5 of the **129 public tasks** [P]. The hidden split is a
different set. On 60 hidden tasks, the same rate gives about 2 tasks, ≈ 0.04. A public bundle has
scored 0.00 [P]. So the floor is near 0.00–0.04, and G31 at 0.08 is about 2–3 tasks above it.

### 2.3 The data [M][D]

| fact | value |
|---|---|
| public tasks | 129 (fastapi 67, rich 48, requests 13, httpx 1) |
| `hints_text` | empty on all 129 |
| gold patch touches 1 source file | 91 |
| gold patch ≤ 5 changed lines | 43 |
| gold patch ≤ 20 changed lines | 81 |
| gold patch creates a new file | 11 |
| gold patch edits `docs_src/` | 15 (3 of them ≤ 11 lines) |
| pure insertion fixes (sample of 9) | 0 |
| graph node share that is `tests.*` | rich 41%, fastapi 66–77% |
| `docs_src` nodes in the graph | 0 |
| graph edge types | `calls` only |
| embeddings | 256-dim float32 per node, no query encoder |

### 2.4 The engine [M]

| fact | value |
|---|---|
| seconds per call, 31B, 4×L4 | median ≈ 22 s |
| calls that fit in 4.5 min | 10–12 |
| typical death | at the time cap with calls left |
| tool mix in 20 traced tasks | `run_command` 319, `read_file` 292, `search_similar_code` 0 |
| tasks with no `edit_file` | 10 of 20 |

### 2.5 Ablations by others [P]

From a 129-task local sweep (single runs, ±2–3 tasks of noise):

| change | resolved / 129 |
|---|---|
| reference (temp 0.2, thinking 4096) | 48 |
| temperature 0.4 / 1.0 | 51 / 51 |
| thinking budget 2048 | 50 |
| thinking disabled | **23** |
| thought summaries off | **−16** against its base |
| tool calls 50 → 25 | **−14** |
| analyzer sub-agent added | +1 |
| semantic graph searches in a 129-task run | 21 of 21 returned nothing |

From the E4B paper: verification flags broken patches, but E4B repairs only 17 of 619 flagged
sessions. On 31B, thinking and the wall clock dominate.

### 2.6 The local instrument [M][P]

| fault | effect | status |
|---|---|---|
| kernel lacks `imp.py` and `telnetlib.py` | fastapi and httpx tasks fail at collection | fix: **CELL-140** |
| `requests` and 10 other tasks use a `src/` layout | local pytest tests the installed package, not the patch [P] | gold `requests` patches fail locally |
| Docker CLI default vs scorer `subprocess` mode | gold passes 43/129 in Docker, 73/129 in subprocess, 113/129 after pins [P] | use subprocess |
| vLLM 0.19.1 `gemma4` tool parser | hangs on nested brackets in an unquoted argument [P] | watch for a frozen server |
| ADK 1.36 `ParallelAgent` | broken with tool calls [P] | do not use |

### 2.7 Closed levers [M]

| lever | evidence | status |
|---|---|---|
| LoRA for locate | 25% file hit vs 78.3% retrieval | closed |
| LoRA reranker | base 11/20 = adapter 11/20, byte-identical | closed |
| LoRA for edit (G24) | public 0.12 | closed for this deadline |
| skill with candidate list (G31) | public 0.08; ≈ 6k tokens per call | closed |
| multi-agent topology (D3, G18–G20) | same 5 canaries as one agent | closed |
| graph tools as the first step | 0 used, 21/21 empty in a public run | closed |
| 8-minute cap with a high call cap | 1,020 min worst case | closed |

---

## 3. Where the project lost time

Seven causes. The first is the largest.

### 3.1 Too few graded submissions

From 24 Sep to 20 Nov there were about 58 submission slots. The project used **5**. The local
panel replaced the grader as the ruler, and the local panel was not faithful.

### 3.2 The local ruler measured the wrong thing

The SCREEN had 10 tasks. 5 were canaries that always pass. That leaves 5 tasks to measure a change.
A change of 1 task is 20% on that ruler and is inside the noise. So 37+ arms show "5/10" and look
different only by noise. G33 shows "7/10" because a classifier counted 2 gold-match patches as
resolved, not because the agent resolved more.

### 3.3 The instrument had faults, and each fault took days

| fault | days it cost |
|---|---|
| backslash lost in `locate.py` → `SyntaxError` → skill dead on every task | ~2 weeks of skill arms measured the grep fallback |
| `.adk_exec_*.py` dotfile ranked first by the skill | several panels |
| missing shims → fastapi "collection error" | fastapi was removed from the SCREEN |
| `src/` layout → gold `requests` patches fail locally | `requests` read as "agent failure" |

### 3.4 Complexity before measurement

Skills, LoRA training, three-agent pipelines, critics and verifiers came before one number was
measured: **22 seconds per call**. With 22 s per call, every added token and every added stage
removes calls from the edit. The bottleneck was time, not intelligence.

### 3.5 The cap did not respect the wall

The 8-minute cap came from the starter notebook. Nobody did the arithmetic of 120 × 8.5 against
720 until late.

### 3.6 Many changes per arm

Several arms changed 3–6 things at once (G34 changed the clock, the calls, the turns, the tools, the
prompt and the sampling). A result from such an arm cannot say which change caused it.

### 3.7 History was split across many files

`EXECUTION.md`, `HANDBOOK.md`, `MEASURED.md`, cell files, notebook outputs and chat summaries
disagreed. Some summaries were wrong (for example "G33 is the best arm of 33"). A wrong summary
then became the next plan.

---

## 4. How I would run this project from day one

```
day 1:
    submit the starter tree unchanged                 # get a real number, and a real queue time
    read HARNESS_README.md end to end                 # write the 12h arithmetic down
day 2-3:
    build a FAITHFUL local instrument:
        subprocess sandbox                            # the scorer mode
        + imp.py, telnetlib.py                        # the image shims
        + gold-patch control on every task            # which tasks CAN resolve locally
        + empty-patch control on every task           # which tasks resolve with nothing
    measure: seconds per call, tokens per call, calls per task
day 4 onwards, every day:
    pick ONE change with a written hypothesis
    run it on a 35-40 task stratified cohort locally
    submit only if it beats the parent by >= 2 tasks on the cohort
    log: tree sha, change, local result, public result
never:
    change more than one thing per arm
    trust a 10-task screen for a promote decision
    train a LoRA before the prompt loop is measured and stable
```

The order of value for this task is: **instrument → budget → prompt → tools → training**.
The project ran it in the reverse order.

---

## 5. The plan for the remaining 12 days

### 5.1 Principles

1. The base is **our** 0.17 tree. Change one thing per submission.
2. The grader is the ruler. The local cohort only rejects bad changes before they cost a day.
3. Keep exactly one submission pending at all times. An empty queue is a lost day.
4. A public score difference under 0.05 is not a decision. Use the cohort and the trend.
5. At the end, select two finals: the best **mean** tree, not the luckiest draw.

### 5.2 The queue

| day | submit | the one change | why it is next |
|---|---|---|---|
| 20 Nov | **G37** (pending) | 0.17 body + 28 calls, 6 min, edit by 12, contract, `docs_src`, fix-shape | fixes the 6 measured weaknesses |
| 21–22 | G38 | `thinking_budget: 1024` | 22 s/call is the bottleneck; thinking is the largest token cost [H] |
| 23–24 | G39 | `temperature: 1.0` | 51 vs 48 on a 129-task sweep [P] |
| 25–26 | G40 | drop the 3 graph tools from `agent.yaml` | 0 uses, 21/21 empty; shorter tool schema per call [H] |
| 27–28 | G41 | re-submit the best tree so far, unchanged | measures the noise on our own tree |
| 29–30 | G42 | best tree + the strongest losing change, if its cohort was ≥ +2 | second chance for a real effect |
| 1 Dec | — | choose the 2 finals | |
| 2 Dec | — | final selection on Kaggle before 23:59 UTC | |

The order changes only if a public result makes a later row pointless. Write the reason in the log.

### 5.3 Decision rules

```
after each public result r_new for tree T_new with parent T_parent (score r_parent):

    if r_new >= r_parent + 0.05:
        T_parent = T_new                      # adopt
    elif r_new <= r_parent - 0.05:
        revert                                # reject; keep T_parent
    else:
        look at the local cohort:
            cohort_delta >= +2 tasks  -> adopt, mark "weak"
            otherwise                 -> reject
    never adopt on a local result alone
```

### 5.4 The finals

```
candidates = every tree with >= 1 public score
for each candidate:
    mean_public = mean(all public draws of that tree)       # re-submits count
    cohort      = local cohort resolved
rank by mean_public, tie-break by cohort
final_1 = rank 1
final_2 = rank 2 if it is a DIFFERENT tree family, else rank 3
```

Two different families protect against a private split that disfavours one prompt.

---

## 6. Procedures and pseudocode

### 6.1 Build a tree (one change)

```
parent = load_tree("submission/<parent>")          # files, not a notebook cell
child  = copy(parent)
apply_exactly_one_change(child)
assert diff(parent, child) touches 1 file          # or 1 key in 1 file
assert eval_config.max_time_minutes in {4.5, 6}    # never 8
assert "write_file" in agent.yaml.tools
assert no "adapter:" and no "skills:"              # until a later arm adds one on purpose
assert prompt has no "\" and no "{" "}"            # sandbox drops backslashes; ADK interpolates braces
write zip with agent.yaml at the root
assert zip members == expected set
record sha256(zip), tree_id
```

### 6.2 Run the local cohort (Kaggle L4×4, internet off)

```
attach:  competition data, metric wheelhouse, joshdilipkumarpatel/wheels,
         joshdilipkumarpatel/tourch-off-cutless, gemma4dev-submission (STARTER tree)
do NOT attach: edit-lora, train-wheels

run cells 1-5             # discovery, wheel install, torch pin, dataset copy
run cell 6                # tree cell: must print "ARM: <name>" and "budget is 6 minutes"
                          # set <ARM>_LOCAL=1 for 4.5 min
run cell 8                # vLLM server, tp=4, 32768
run cell 11 = CELL-140    # shims: must print "imp+telnetlib ok"
run cell 12               # panel, MODE = "COHORT", 35 tasks, ~2h45m
run cell 14               # verdict
run cell 16               # actual patches vs gold
```

### 6.3 Read a panel (in this order, and stop at the first red line)

```
row = per-task table from cell 12

1. edited      = count(patch_chars > 0)           # must be >= 90% of the cohort
2. empty       = count(patch_chars == 0)          # must be 0 on canaries
3. extra_files = any(patch adds a file under /workspace that is not library code)   # must be 0
4. deaths      = for each death:
                     if duration_s >= cap_s - 5:   "TIME death"
                     elif tool_calls == max_calls: "CALL death"
                 a TIME death means: cut tokens per call
                 a CALL death means: cut calls before the edit
5. s_per_call  = sum(duration_s) / sum(tool_calls)   # the number every change must reduce
6. resolved    = last; compare against the parent on the SAME cohort
```

### 6.4 Submit

```
copy zip to a path without spaces, name it exactly "submission.zip"
python (C:/Python312/python.exe):
    api = KaggleApi(); api.authenticate()
    api.competition_submit(path, message="<tree> <the one change>", competition="gemma-4-developer-agent")
check api.competition_submissions(...)[0].status == PENDING
log ref, sha, message in docs/LOG.md
do not submit again until status is COMPLETE or ERROR
```

### 6.5 After a public result

```
append to docs/LOG.md:  ref, tree, change, public, cohort, s_per_call, decision
apply 5.3
build the next tree from the adopted parent (6.1)
```

---

## 7. The knowledge graph

The interactive graph is `docs/knowledge-graph.html`. The text form follows.

### 7.1 Nodes

| group | nodes |
|---|---|
| goal | resolved tasks / hidden split |
| constraints | 12 h wall, per-task cap, 32k context, compaction 14,336, one pending submission, single base model |
| grader | Container A, patch extraction, protected-file strip, Container B, 4-pass apply, test reset, JUnit check |
| engine | 31B int4 on 4×L4, 22 s/call, thinking, thought summaries, output tokens |
| agent | prompt, tools, budget, sub-agent, skill, adapter |
| data | 129 public tasks, snapshots, graphs, embeddings, wheels, `docs_src`, new-file tasks, fix size |
| instrument | subprocess sandbox, shims, `src/` layout, gold control, empty control, cohort |
| evidence | our 4 public scores, public notebooks, ablation sweep, E4B paper |
| arms | 0.17 tree, D3, G24, G31, G33, G34, G35, G36, G37 |

### 7.2 Edges (cause → effect)

```
22 s/call          --limits-->      calls per task
calls per task     --limits-->      edits made
thinking tokens    --raise-->       s/call
prompt tokens      --raise-->       s/call
skill output       --raises-->      prompt tokens --triggers--> compaction --deletes--> file reads
compaction         --causes-->      re-reads --raise--> calls
edit by call N     --raises-->      edits made
edits made         --gate-->        resolved
contract copy      --raises-->      hidden test pass rate
docs_src rule      --reaches-->     15 docs tasks
write_file         --reaches-->     11 new-file tasks
graph tools        --return-->      tests.* nodes (66-77% on fastapi) --give--> no help
per-task cap       x hidden tasks  --must fit-->  12 h wall
missing shims      --cause-->       local fastapi collection errors
src/ layout        --causes-->      local requests false negatives
10-task SCREEN     --cannot see-->  1-task effects
one public score   --has-->         +/- 0.08 range
```

### 7.3 Arm lineage

```
starter (no score)
  └─ 0.17 tree (57078077) ────────────────────────────── 0.17
       ├─ G24  + edit_lora, 4.5 min ──────────────────── 0.12
       ├─ D3   SequentialAgent locate/edit/verify + skill   local 5/10, not graded
       │    └─ G31  + repo-scout skill, 28 calls, 8 min ─ 0.08
       │         └─ G33  + prompt rules ───────────────── local "7/10" (5 + 2 gold-match), not graded
       │              └─ G34  4.5 min, no skill, no write_file, not graded
       ├─ G35  search_similar_code first, edit by 6 ───── built, not graded
       ├─ G36  public 0.24 shape, 6 tools ─────────────── built, not graded
       └─ G37  0.17 body + 6 fixes ───────────────────── pending (58622886)
```

---

## Appendix A. File map

| path | content |
|---|---|
| `submission.zip` | the authentic 0.17 tree, 2,569 B |
| `data/competition/` | small files from the competition zip, plus 3 sample snapshots/graphs |
| `docs/DATASET-REVIEW.md` | the full data review |
| `docs/HANDBOOK.md` | this file |
| `docs/knowledge-graph.html` | interactive graph |
| `EXECUTION.md` | the live plan, one page |
| `OLD/cells/CELL-140-sandbox-shims.py` | shim installer |
| `OLD/cells/CELL-142-g37-tree.py` | G37 tree writer, 21 checks |
| `OLD/current/final-gamma-4-G37.ipynb` | G37 notebook, COHORT panel |
| `OLD/dist/g37-submission.zip` | G37 zip, sha `13495d6425209de1` |

## Appendix B. Sources

- `HARNESS_README.md`, `sandbox/setup.py`, `docker/*` in the competition data.
- Hitarth Jain, "Gemma 4 Dev Agent: What Moves the Leaderboard" (Kaggle notebook), which cites
  discussion 746250 (Ayush Thakur ablation), staff thread 747519, discussion 742807.
- "Small Agents Can Detect but Not Repair: A Multi-Run Study of Gemma 4 E4B" (Kaggle paper track).
- Staff post "New Gemma 4 Models Available: 12B, E4B, and E2B" (discussion 748287).
- This project's notebooks under `OLD/`, especially `arms/final-gamma-4-E1.ipynb` (30-task panel)
  and `gamma-mr-not-gamer (11).ipynb` (Cells 42, 73–77).

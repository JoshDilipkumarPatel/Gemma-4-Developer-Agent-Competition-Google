# Dataset review — Gemma 4 Developer Agent

Source: `gemma-4-developer-agent.zip` (21.9 GB, 524 members) at the workspace root.
Everything below is read from that archive, from `tasks.jsonl`, and from the per-task panels already
inside `OLD/`. Numbers are measured, not estimated. Where a claim is a hypothesis it says so.

---

## 1. Inventory

| part | files | size | what it is |
|---|---|---|---|
| `snapshots/` | 129 | 20.02 GB | one `.tgz` per task: repo at `base_commit`, `.git` with history up to that commit only |
| `graphs/` | 127 | 387 MB | per-repo-per-commit call graph, avg 3.2 MB |
| `embeddings/` | 127 | 436 MB | per-node 256-dim float32 vectors, avg 3.5 MB |
| `wheels/` | 124 | 31 MB | offline wheel cache for the sandbox (`/wheels`) |
| `tasks.jsonl` | 1 | 1.98 MB | 129 tasks |
| `sample_submission/` | 10 | 437 KB | organizer baseline tree + two dummy adapters (218 KB each) |
| `sandbox/setup.py` | 1 | 13.9 KB | the in-container bootstrap |
| `docker/` | 4 | 26 KB | `Dockerfile.sandbox`, `Dockerfile.public`, `imp.py`, `telnetlib.py` |
| `HARNESS_README.md` | 1 | 56 KB | the contract |

All 129 tasks have a graph and an embedding file. 127 unique files cover 129 tasks, because two pairs
share a `base_commit`.

---

## 2. The scoring pipeline, exactly

```
Container A: snapshot -> git exclude -> pip -e /workspace -> test deps -> pytest.ini+conftest -> commit "baseline"
             agent loop (tools, budget) -> agent_patch = submit_patch OR git add -N . && git diff HEAD
Container B: fresh snapshot -> same setup -> apply agent_patch (4 passes) -> reset test files
             -> apply test_patch -> pytest --junitxml -> exit 0 AND passed>0 AND failures==0
Score = resolved / (number of tasks in the evaluation split)

**Denominator caveat.** Two readings fit the three scores we hold (0.17, 0.12, 0.08):
129 tasks with rounding (22, 15, 10) or 58 tasks with truncation (10, 7, 5). They are not
distinguishable from the outside. The gap to the top therefore is **4 tasks on a 58 split or 9 tasks on
a 129 split**. Any decision that needs a margin should be argued on the larger number.
```

Facts that change decisions:

1. **A missing `submit_patch` is not a zero.** If the agent never submits, the harness still runs
   `git add -N . && git diff --binary` and records the diff (`agent_runner.py` 760–805). The task is
   graded on whatever edited files exist. Only an empty diff is a guaranteed zero.
2. **Test files and runner configs are stripped from the patch** (`strip_protected_files_from_patch`):
   `tests/`, `test_*.py`, `*_test.py`, `conftest.py`, `pytest.ini`, `pyproject.toml`, `tox.ini`,
   `setup.cfg`, `sitecustomize.py`, `*.pth`. Editing them costs calls and changes nothing.
3. **New files in `/workspace` do ship.** `git add -N .` includes them, so a scratch `repro.py` under
   `/workspace` rides into the patch. Only `/tmp` is safe.
4. **Patch application is 4-pass resilient**: `git apply -p1`, then three-way, then whitespace-tolerant,
   then `--recount`, then `-p0`, then GNU `patch`. A slightly drifting context still lands.
5. **Phase 2 resets every path named in `test_patch`** to the baseline commit, then applies `test_patch`.
   A fix that only works because the agent also edited the test will not pass.
6. **Resolution needs exit 0 AND passed>0 AND failures==0.** A test that is skipped fails validation.

---

## 3. Budgets and the clock

| knob | default | set in | note |
|---|---|---|---|
| agent wall clock per task | 60 min | `eval_config.yaml` | counted from inside the agent loop only; container setup is excluded |
| tool calls | 100 (`inference.py`) | `eval_config.yaml` | `submit_patch` and `get_status` are free |
| turns | 500 | `eval_config.yaml` | one turn = one model response |
| single command timeout | 300 s | `eval_config.yaml` | a timeout does not end the session |
| output cap | 5,000 chars | fixed | applies to `run_command`, `edit_file` diff, graph tools |
| `read_file` | 150 lines / 10,000 chars | fixed | dual cap |
| **global submission wall** | **12 h for all 129 tasks, including setup** | competition rules | not configurable |

**The arithmetic that decides the cap.** 12 h = 720 min over 129 tasks = **5.58 min per task including
sandbox setup** (this holds whether the public score is computed over 129 tasks or a 58-task public
split, because the wall clock is spent on all 129). A per-task cap of 8 min cannot hold: 129 × 8 = 1,032 min. A cap of 4.5 min allows
580 min of agent time and leaves 140 min (≈65 s per task) for setup. A cap of 6 min allows 774 min and
only fits if most tasks end well before the cap.

**Measured seconds per call.** From the 30-task panel stored in `OLD/arms/final-gamma-4-E1.ipynb`
(270 s cap):

| task | exit | calls | seconds | note |
|---|---|---|---|---|
| `rich_3521` | −1 | 12 | 270.9 | died on TIME with 18 calls unused |
| `requests_7205` | −1 | 12 | 270.7 | same |
| `rich_3052` | −1 | 9 | 270.9 | same |
| `requests_6592` | 1 | 5 | 180.7 | edited, test failed |
| `rich_3882` | 0 | 7 | 87.6 | resolved |

Median ≈ **22 s per call**. At 270 s the agent gets 10–12 calls. **The binding constraint is time per
call, not the call count and not the reasoning.** Anything that shortens the context shortens every
later call.

Two tasks ran to 345.6 s on a 270 s cap: the cap is checked at step boundaries, so the real overrun is
one whole call.

---

## 4. The tasks

| property | value |
|---|---|
| tasks | 129 |
| repos | fastapi 67, rich 48, requests 13, httpx 1 |
| `hints_text` non-empty | **0 of 129** |
| problem statement length | median 418 chars; 15 tasks under 80 chars |
| gold touches one source file | 91 |
| gold touches 2–4 source files | 27 |
| gold touches 5+ source files | 11 |
| **gold creates a new file** (`@@ -0,0`) | **11** |
| **gold edits `docs_src/`** | **15** (all fastapi) |
| churn ≤ 5 changed lines | 43 |
| churn 6–20 | 38 |
| churn 21–60 | 22 |
| churn > 60 | 26 (max 12,714 — `rich_3930`, a Unicode table regeneration) |
| patch deletions to `/dev/null` | 0 |
| statement names the gold module | 31 of 129 |

Per repo:

| repo | n | median churn | single-file | docs_src | new file |
|---|---|---|---|---|---|
| fastapi | 67 | 18 | 43 | 15 | 10 |
| rich | 48 | 9 | 37 | 0 | 1 |
| requests | 13 | 4 | 11 | 0 | 0 |
| httpx | 1 | 79 | 0 | 0 | 0 |

Reading:

- **11 tasks need `write_file`.** A tree without it forfeits 8.5% of the benchmark by construction.
  G34 dropped `write_file`. The 0.17 tree kept it.
- **15 tasks live in `docs_src/`**, and three of them are tiny: `fastapi_14492` (2 lines),
  `fastapi_14487` (7), `fastapi_14077` (11). These are cheap tasks that a library-only search never sees.
- About **81 tasks are ≤ 20 changed lines**. The ceiling for a competent agent is high; the current
  22/129 is not a capability ceiling.
- `rich_3930` (12,714 lines) and `fastapi_14609` (2,047 lines across 20 files) are effectively
  unwinnable inside any sane budget. Do not spend a submission on them.

---

## 5. The graphs

Schema: `{"directed","multigraph","graph","nodes","edges"}`; a node is `{name, text, id}` where `id` is
the dotted path (`rich.rule.Rule`) and **`text` is the symbol's source code**. Edges are
`{type:"calls", source, target, key}` — **only `calls`**, no imports, no inheritance, no async nodes.

| sample | nodes | test nodes |
|---|---|---|
| `rich_2725` | 1,944 | 799 (41%) |
| `rich_3052` | 1,936 | 791 (41%) |
| `fastapi_14479` | 4,269 | 3,014 (71%) |
| `fastapi_15023` | 4,193 | 3,209 (77%) |
| `fastapi_14512` | 4,479 | 2,969 (66%) |

Two consequences that matter more than the tool's marketing:

1. **`search_similar_code` returns test symbols most of the time on fastapi.** Two thirds to three
   quarters of the graph is `tests.*`. A `k=10` query returns a list that is mostly tests unless the
   tool output is filtered. Every earlier local experiment that ranked graph nodes by TF-IDF reproduced
   this exactly: the top-10 was all `tests.test_*`.
2. **`docs_src/` is not in the graph at all** (`docs_src nodes: 0`). For the 15 docs tasks, no graph
   tool can reach the answer.

`search_similar_code` also does **not** embed the query text. It resolves the query against node keys
and returns cosine neighbours of that node's precomputed vector, with a lexical fallback. So the query
must be a **symbol name that exists**, not a sentence. The organizer prompt's advice ("use
`search_similar_code` with keywords from the error message") is wrong on this build.

---

## 6. Embeddings

`.npz` keyed by node id, one `(256,)` float32 vector per node — 1,986 keys for `rich_3882`, matching the
graph node count exactly. There is no query encoder in the sandbox, so "similarity" means
*this symbol is near that symbol*, not *this file answers this issue*. It is a neighbourhood tool, not
a retrieval tool.

---

## 7. The workspace the agent sees

- The harness prints a **Workspace Layout** of up to 200 entries from
  `find . -mindepth 1 -maxdepth 3`, and **prunes `docs`, `docs_src`, `tests`, `examples`, `benchmarks`
  below depth 1**. The agent learns that `docs_src/` exists and nothing about its contents. On fastapi,
  `docs_src` is 700 of the 2,598 files.
- fastapi snapshot: 2,598 files, 1,184 `.py`, 700 under `docs_src/`, 413 under `tests/`, 53 library
  modules. rich: 553 files, 79 under `rich/`, 67 tests. requests: 155 files.
- The snapshot `.git` carries history up to `base_commit` and nothing after it, so `git log` cannot leak
  the answer and `git diff` is the grading surface.

---

## 8. The sandbox image

`python:3.13-slim` + `git patch protobuf-compiler pigz` + `pytest pytest-timeout typer pdm-backend
setuptools wheel poetry-core hatchling flit-core editables`, plus two shims copied into site-packages:

- `imp.py` — a stub `find_module` for `flasgger` (pulled in by some fastapi tests).
- `telnetlib.py` — removed from the stdlib in 3.13, needed by `requests` tests.

`network_mode="none"`, 4 GiB RAM, 2 vCPUs per container. A test suite that needs more than 4 GiB dies
with exit 137.

**Practical consequence for our own panels.** The Kaggle-kernel `subprocess` panel does not have those
two shims, which is exactly why `fastapi_13207 / 13537 / 14077 / 14099 / httpx_3672` come back as
"collection error" locally and pass on the grader. Copying the two shim files into the kernel's
site-packages before the panel removes that entire error class and makes the local verdict honest.

`workspace_paths.pth` adds `/workspace` **and every top-level subdirectory** to `sys.path`, so
`import rich`, `import fastapi`, `import scripts` all resolve. `pytest.ini` is written with
`--import-mode=importlib -p no:anyio`, `norecursedirs = .* build dist venv`; `conftest.py` gets a header.
Both are committed into the baseline, so touching them shows up in the diff — and is then stripped.

---

## 9. Context management, the real limit on long episodes

| setting | value |
|---|---|
| `max_model_len` | 32,768 tokens (prompt + thinking + output) |
| compaction threshold | **14,336 tokens**, every 15 events, retain 5 |
| context cache | min 2,048 tokens, ttl 1,800 s, every 10 intervals |
| model retries | 5, exponential to 60 s |

Compaction keeps `part.text` and **drops `function_call` / `function_response`**. So after a compaction,
the file the agent just read can vanish from its history. A 23 KB skill dump (≈6k tokens) plus a 10k-char
`read_file` (≈2.5k) plus the initial prompt pushes a session across 14,336 tokens inside four calls.

That is the measured reason G31 (`repo-scout`, 23,266 B list, 28 calls) scored **0.08** while the no-skill
0.17 tree scored **0.17**: the skill did not add localisation, it added 6k tokens per call and shortened
the clock.

**Continuation nudges** exist and are worth using: if a turn ends without `submit_patch`, the harness
sends one of three messages (cut-off `<|tool_call>`, max-tokens, or plain "continue"), up to 3
consecutive times, and the counter resets on any turn with a real tool call. The agent is never silently
abandoned for answering in text once.

---

## 10. Adapters and the model menu

- One base model per submission, from: `gemma-4-31b-it-qat-w4a16-ct`, `gemma-4-12b-it-qat-w4a16-ct`,
  `gemma-4-e4b-it-qat-w4a16-ct`, `gemma-4-e2b-it-qat-w4a16-ct`.
- Adapters are per agent (`adapter: <name>`), `.safetensors` only, rank ≤ 128, unpacked total < 3 GiB.
  r=16 over 7 projections ≈ 110–220 MB; our last-8-layer r=8 pack was ~6 MiB.
- **There is a separate $10,000 Small Model bonus for a submission on E2B or E4B.** It is
  cross-eligible with the main leaderboard and the paper track. Nobody on our side has tried it.
  At int4 an E4B is several times faster per call than the 31B, which under a fixed wall clock converts
  directly into more tool calls — the measured bottleneck. This is the largest unexploited option in the
  whole dataset.

---

## 11. What the data says about every lever we already tried

| lever | evidence | verdict |
|---|---|---|
| LoRA for locate | Cell 71: base 11/20 == adapter 11/20, byte-identical output | dead |
| LoRA for edit (G24) | public 0.12 vs 0.17 no-adapter | dead |
| Skill with a 23 KB candidate list (G31) | public 0.08; traces show compaction | dead |
| Three-agent topology (D3) | same 5 resolves as one agent | closed |
| Graph tools as a score lever | 0 calls to `search_similar_code` in 20 traced tasks | unused, not disproven |
| Editing tests | stripped from the patch before grading | no effect |
| Scratch file under `/workspace` | ships in the patch | actively harmful |
| 8-min cap | 1,032 min of cap against a 720 min wall | cannot hold |

## 12. The five levers the dataset actually supports

1. **Cut seconds per call.** 23 s/call is the tax. Fewer, smaller tool outputs, one read per file,
   edit by call 6. Every second saved is another call inside the same cap.
2. **Cover `docs_src/`.** 15 tasks, 3 of them ≤ 11 lines, currently invisible to the layout and the
   graph. One prompt line plus `write_file` reaches them.
3. **Filter `tests.*` out of graph results**, and use `search_similar_code` with a real symbol name as
   the first action. The tool is cheap (≤5,000 chars) and its neighbours are code, not prose.
4. **Keep `write_file`.** 11 tasks create a file.
5. **Cap at 4.5–6 min, never 8.** 129 × 8 = 1,032 min against 720.

## 13. Instrument fixes for our own panels

1. **Done: `OLD/cells/CELL-140-sandbox-shims.py`**, wired into `current/final-gamma-4-G35.ipynb` before
the panel. It copies `imp.py` and `telnetlib.py` from `<DATA_DIR>/docker/` into every writable
   site-packages, probes the import, and also patches any live `/tmp/swegemma_sandbox_*/venv` — because
   the panel's venv may be created without system site-packages. Verify after the first task: if
   `results_*/test_outputs/*.log` still says "No module named 'imp'", the venv patch is what matters.
2. Judge a panel on Class A first: `edited`, `empty patches`, `budget deaths`, `skill ok`. `resolved`
   is last.
3. Use the 30-task cohort, not 10. The 10-task screen cannot see the tail and cannot see the 12 h wall.
4. Report `duration_s` per task next to `max_time_minutes`. A death at the cap with calls left is a
   **time** death; a death with calls exhausted is a **call** death. They need different fixes.

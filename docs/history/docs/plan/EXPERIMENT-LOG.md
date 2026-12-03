# Experiment log

Running record of every experiment in this project — designed, running, or done. Updated as we go.
Raw artifacts live under [evidence/](../../evidence/) and [data/](../../data/); notebooks under [notebooks/](../../notebooks/).

**Rule for entries:** a result is only recorded with (a) the exact inputs, (b) the raw output, and (c) the pre-registered reading. That is also what makes the paper track's *Verifiability* criterion cheap to satisfy later.

---

## Retrieval track

| ID | Experiment | Notebook / tool | Inputs | Status | Result |
|---|---|---|---|---|---|
| **R1** | Diagnose where localisation is lost | [tools/analyze_retrieval_misses.py](../../tools/analyze_retrieval_misses.py), [classify_misses.py](../../tools/classify_misses.py) | `gamma4-reranker-data` | **DONE** | reranker **107/107 = 100%** given gold in list; loss is *entirely* retrieval; 22 misses = 17.1% |
| **R2** | Content BM25 as a second candidate source | [notebooks/widened_retrieval.ipynb](../../notebooks/widened_retrieval.ipynb) | competition data + `gamma4-reranker-data` | **DONE** (Kaggle, 6.0 min) | content @10 **72.9%**, @50 **88.4%**; **union (yours + content 50) = 92.2%** vs 82.9% → **+9.3 pts** |
| **R3** | Runtime retrieval skill for the agent | [notebooks/content_scout_skill.ipynb](../../notebooks/content_scout_skill.ipynb) | competition data (+ `gamma4-reranker-data` for the union check) | **READY, not run** | dry run: index **0.25s / 213 files**, rank_gold 7 on `rich_4077`; zip validated |
| **R4** | Synthetic paths for not-yet-existing files | inside R3 | — | **FAILED, dropped** | covered **3/129**; detector found 1 of 9 absent-file cases. Not on the critical path |

**R2 artifacts:** [docs/plan/RETRIEVAL-EXPERIMENT.md](../plan/RETRIEVAL-EXPERIMENT.md) · [evidence/reference/widened_retrieval-RUN1.ipynb](../../evidence/reference/widened_retrieval-RUN1.ipynb)

## R10 — THE CLOCK WAS NOT THE CONSTRAINT ❌ (16 Oct 2026)

3-task batch, shipped skill + locate thinking_budget 1024. Pre-registered decision rule said:
deaths flip -> keep 1024; controls break -> 2048; **nothing changes -> measure per-stage**.

| task | exit | calls | seconds | s/call | patch | gold rank | hit |
|---|---|---|---|---|---|---|---|
| `rich_3470` | -1 | **30/30** | 272.3 | 9.1 | **0** | **1** | the CALL CAP |
| `rich_3782` | -1 | 22/30 | 272.6 | 12.4 | **0** | **1** | the TIME WALL |
| `rich_3882` | 0 | 12/30 | 157.2 | 13.1 | 503 | **1** | finished |

**Result: nothing changed. Cell 84 reported "no task changed outcome".**

The lever worked - 27.1 -> ~9-12 s/call, so 270 s now fits ~26 calls instead of 10 - and the deaths
did not move. `rich_3470` exhausted all 30 calls and still produced **no patch**, with the gold file
ranked **first**.

**So the binding constraint is neither retrieval nor seconds-per-call. It is what the agent does
with its calls.** Cell 86 prints the per-step timeline to find out.

---

## R9 — WHOLE CHAIN GREEN; s/call DOWN 2.6x ✅ (16 Oct 2026)

First end-to-end run with the shipped skill, normalised configs and the lean locate budget.
Every gate passed: Cell 81 PASS, Cell 83 PASS (guard confirmed `6ad457ec54f92ee7`), Cell 85 PASS.

| metric | run C | run D |
|---|---|---|
| seconds per call | 27.1 (fleet mean) | **10.3** |
| 270 s fits | 9.9 calls | **26.1 calls** |
| rich_3882 gold rank | 5 | **1** |
| rich_3882 outcome | RESOLVED | **RESOLVED** |
| budget used | - | 154.1 s of 270 s, 15 of 30 calls |

Tool sequence on the clean run: `list_skills -> load_skill -> run_skill_script -> get_status -> submit_patch`.

**Unmeasured:** only 1 task ran (`TASK_IDS` stayed `["rich_3882"]`). The rank-1-gold deaths `rich_3470` and `rich_3782` are the real clock test.

---

## R8 — SHIPPED SKILL INSTALLED; RESOLUTION MOVED ✅ (15 Oct 2026)

Cell 81 installed the shipped 18,184-byte escape-free revision.

| metric | old (repaired) | shipped | delta |
|---|---|---|---|
| gold at rank 1 | 50% | **55%** | +5 |
| `.adk_exec_*.py` candidates | 2 | **0** | fixed |
| resolved | 2 | **3** | **+1** |
| budget deaths | 12 | **9** | **−3** |

**All three wins came from the candidate list**: `requests_7427` (gold rank 2), `rich_2725` (rank 2), `rich_3882` (rank 1). Two were selector rescues.

`rich_3882`'s gold moved rank 5 → rank 1 under the shipped revision.

**Measurable cohort: 3/10.** Remaining loss: 9 budget deaths (clock) and 6 test failures (edit quality).

---

## R7 — RETRIEVER LIVE; RETRIEVAL ELIMINATED ✅ (15 Oct 2026)

20-task panel with Cell 78 having repaired the skill.

| metric | value |
|---|---|
| skill fired | **20/20** (was 0/20) |
| gold in the candidate list | **20/20** |
| gold at rank 1 | **50%** |
| gold at rank ≤ 5 | **95%** |
| resolved | 2/20 |
| budget deaths | **12** (was 8) |

**Both wins came from gold ranked 5** - `requests_7427` and `rich_3882`. Neither was a rank-1 pick, so the selector is demonstrably earning its place.

**Retrieval is ruled out.** The remaining loss is the clock.

**Bug exposed:** `.adk_exec_*.py` (the harness wrapper) appeared as the FIRST candidate on `fastapi_14479` and `requests_7502`. The old 16,328-byte revision indexes it; the shipped 18,184-byte revision skips hidden files. Install the shipped revision with Cell 81.

---

## R6 — ROOT CAUSE FOUND + selector reproduced ✅ (15 Oct 2026)

**Cell 44e line 208** is the bug: the skill is embedded as a string, Python consumes the \" when the cell runs, and the file on disk gets a bare quote → `SyntaxError` line 74 → `runpy` dies → **every skill call fails, on every task**. Not the sandbox. The cell's own escaping.

| Measurement | Value |
|---|---|
| 20-task panel, retriever **dead** | 2/20 resolved · **8** deaths (was 12) · **13** patches (was 7) |
| selector, held-out 20 | **11/20 = 55.0%** (base == adapter, byte-identical) |
| selector, all 107 | **67.3%** vs list order **46.7%** |
| rank buckets | rank1 80% · rank2–5 60% · rank6–10 47% |
| per repo | **rich 92%** · requests 62% · fastapi 53% |
| conversion evidence | `requests_7427` selector@rank5 → **RESOLVED** |

Repair cell: [cells/CELL-79-repair-skill-after-44e.py](../../cells/CELL-78-repair-skill-after-44e.py) — generic, backs up, writes only on a clean compile, re-verifies through `runpy`.

---

## R5 — FIRST CLEAN END-TO-END RUN ✅ (15 Oct 2026)

`google-the-gemma-4-developer-agent-v6.ipynb` — all 14 cells green.

| Metric | Value |
|---|---|
| Task | `rich_3882` |
| Result | **exit 0 · RESOLVED** |
| Patch | 503 chars |
| Tool calls | 9 (of 30) |
| Wall clock | 178.3 s (of 270 s) |
| Budget deaths | **0** |
| `run_skill_script` calls | **2 — both returned candidates** |
| first edit / submit | call 9 / call 11 |
| Tokens | 96,901 across 19 steps |

**The skill is finally in the loop.** The trace shows `list_skills → load_skill → run_skill_script → read_file(rich/prompt.py)` — candidates returned and used.

**Root cause of the whole saga, now closed:** the session bundle was a **16,328 B** revision of `locate.py` whose line 74 had lost a backslash to the write path. `runpy` died at import, every skill call failed silently, and the agent fell back to grep. The shipped revision (18,184 B, `6ad457ec`, escape-free) had never been materialised in a session.

Two bugs found and fixed by this run: the scorecard's escaped-quote skill probe (reported 0 when the skill worked), and the cutlass meta wheel's `.pth` hook.

---

## Open blockers and the next cell

| Blocker | Status | The cell that resolves it |
|---|---|---|
| Skill returns **0 candidates** on all 20 tasks | **OPEN** — `runpy.run_path` fails, traceback truncated before the exception | [notebooks/CELL-79-skill-diagnosis.py](../../notebooks/CELL-79-skill-diagnosis.py) — prints the byte audit, the full stderr, and a real end-to-end rank |
| **0 edits / 0 submits** across 20 tasks | **OPEN** — stage machine never reaches Edit | after the skill is fixed: trace where steps go between turn 1 and turn 26 |
| cutlass `.pth` traceback on every python start | **FIX APPLIED** in the canary — cleanup now runs *after* the installs | section 3 of the same cell |
| Train/serve base mismatch (BF16 train, int4 serve) | **CONFIRMED** | the vLLM canary, not the bnb path |

**Verified behaviour of the diagnostic cell** (tested locally against a deliberately broken script and against the real `content-scout` skill):

| Input | Output |
|---|---|
| broken script | `compile: SyntaxError line 4` + the offending line + runpy's full traceback |
| `content-scout` | `compile: OK`, `BACKSLASHES 0`, runpy exit 0 with usage text |

---

## Their `gemma4-dev` project — measured state (13 Oct)

Two parallel bodies of work now exist: this research corpus, and your `gemma4-dev` agent repo. Recorded here so neither drifts.

| Item | Value |
|---|---|
| Shipped bundle | `gemma4-dev/dist/submission.zip`, 13,205 B, sha `e509f823`, validator `[]`, 66 tests, preflight green |
| Architecture | `locate` -> `edit` -> `verify` (sequential), 9 built-in tools only |
| Declared budget | 4.5 min / 30 calls / 60 turns / 300 s |
| Retriever | repo-scout **v2.3 = 86.0% top-10, 44.2% top-1** |
| Selection prompt | **67.3%** vs 46.7% list order (**+20.6 pts**) |
| **Scored evidence** | **ZERO** — the only submission died with *"requested more CPU, GPU or TPU resources than are available"* |
| Falsified | LoRA issue->file 25% vs 78.3% retrieval; issue+10-candidates base 11/20 == adapter 11/20, byte-identical |
| Panel (run 11) | **0 edits, 0 submits across 20 tasks**, 13-41 steps each. 2/20 resolved came from harness auto-recovery, not a submit |
| Skill in run 11 | returned **0 candidates on all 20 tasks** (`runpy.run_path` failed) — retriever again not in the loop |
| `.pth` hook | `nvidia_cutlass_dsl_packages.pth` errors on **every** Python start inside the sandbox; organiser cleanup runs too early |
| Train/serve base | train on `qat-q4_0-unquantized` (BF16), serve `qat-w4a16-ct` (int4) — **confirmed mismatch** |
| Wheel filter | theirs is correct: 32 installed / **9 skipped** (exactly the cp313-replaced set). Mine was fixed to match |

**Cross-checks against this corpus:** their retriever numbers supersede my `gamma4-reranker-data`-derived 82.9%. Their "single-file gold 67%" matches my independently measured "91/129 tasks touch exactly one file (70.5%)". Their falsification is consistent with vLLM #50059 and with the inert-adapter reports.

## Training track — main competition priority

| ID | Experiment | Notebook | Inputs | Status | Result |
|---|---|---|---|---|---|
| **A1** | **Adapter canary** — do LoRA weights reach the forward pass? | [notebooks/adapter_canary.ipynb](../../notebooks/adapter_canary.ipynb) | competition data + gemma-4 model v2 + wheelhouse + `wheels` + `tourch-off-cutless` | **RUN 1 FAILED** at Cell 3 (model mount layout assumed wrong — fixed by content-based lookup); re-run pending | pre-registered in [ADAPTER-CANARY.md](ADAPTER-CANARY.md) §4; run log in §5b |
| **A2a** | LoRA for the *locate* role (recall paths from the issue) | `gamma-mr-not-gamer-training.ipynb` Cell 68 | train-wheels + BF16 base + competition data | **DONE (yours)** | **25%** vs **78.3%** retrieval baseline — formulation dropped |
| **A2b** | LoRA reranker (issue + 10 candidates → pick one) | Cell 70 | same | **DONE (yours)** | **11/20** adapter vs **9/20** ranking alone |
| **A2c** | Adapter vs base, same 20 tasks | Cell 71 | same | **DONE (yours)** | **11/20 == 11/20, byte-identical** — but in the **transformers+bnb** path, *not* vLLM |
| **A2d** | Prompt-only selector, all 107 usable tasks | Cell 72 | same | **DONE (yours)** | measured without training |
| **A3** | GSPO / rank-32 LoRA RL | *not built* | A1 healthy + A2 landed | **BLOCKED on A1** | literature: +4.7 to +20.0 pp (arXiv 2610.00890) |

**Reading A2c correctly:** it is evidence, but from the wrong stack. The scorer serves with vLLM; A2c loaded the adapter through `PeftModel` + `BitsAndBytesConfig`. So "the adapter does nothing" is established for the bnb path only. See [ADAPTER-CANARY.md](ADAPTER-CANARY.md) §5a for the four candidate root causes.

**A1 is the gate.** If it returns BROKEN, A2 and A3 are not worth starting until the serving path is fixed — that is the whole point of running it first.

## Platform / data track

| ID | Experiment | Tool | Status | Result |
|---|---|---|---|---|
| **D1** | Competition dataset integrity | [tools/verify_dataset.py](../../tools/verify_dataset.py) | **DONE** | 129/129 tasks map to commit-named graphs; **no 0-byte files** from the zip; `hints_text` empty for all 129 |
| **D2** | Graph structure audit | same | **DONE** | 4,287 nodes; **only `calls` edges**; **0 async function nodes** |
| **D3** | Embedding geometry | same | **DONE** | mean random-pair cosine **0.765**, 7.9% ≥0.99, 3,661/4,287 distinct vectors → near-collapsed |
| **D4** | CPython 3.13 wheel compatibility | [tools/wheel_compat_audit.py](../../tools/wheel_compat_audit.py) | **DONE** | competition wheels 120/124 compatible (4 cp312, all with siblings); wheelhouse 32/41; **your 9 rebuilds = exact 1:1 fix** |

## Paper track — deliberately second

| ID | Item | Trigger |
|---|---|---|
| **P1** | Related work + bibliography | **DONE** — [docs/literature/](../../docs/literature/), [REFERENCES.md](../../docs/paper/REFERENCES.md) |
| **P2** | Paper draft skeleton | **DONE** — [PAPER-DRAFT.md](../../docs/paper/PAPER-DRAFT.md), 2,618 / 3,000 words, results pending |
| **P3** | Fill results from A1/A2 and R2 | after A1 |
| **P4** | Submit the Writeup | **by 12 Nov 2026** — must be explicitly submitted, drafts are ineligible |

---

## How to read this log

- **DONE** entries have raw artifacts; the number is reproducible from the notebook or tool cited.
- **READY, not run** means the notebook exists, compiles, and has documented inputs — but I have not executed it (no GPU here).
- **BLOCKED** entries name the exact missing input.

Last updated: 12 Oct 2026.

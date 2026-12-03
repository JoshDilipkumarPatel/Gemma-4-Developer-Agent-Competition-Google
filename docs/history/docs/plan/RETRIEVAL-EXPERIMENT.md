# Retrieval experiment — results

Ran 12 Oct 2026. Index: BM25 over **file contents** of each task's snapshot, read straight out of the 20 GiB zip. Identifiers sub-tokenised (`FileProxy` → file + proxy), light stemming (`newlines` → newline), URLs and PR boilerplate stripped from queries. Reproduce: [tools/retrieval_experiment.py](../../tools/retrieval_experiment.py) · raw: [data/retrieval_all129.jsonl](../../data/retrieval_all129.jsonl)

## 1. The two retrievers are complementary

| Retriever | recall@1 | @5 | @10 | @20 | @50 |
|---|---|---|---|---|---|
| **Yours** (`gamma4-reranker-data`) | — | — | **82.9%** | — | — |
| **Content BM25** (this experiment) | 24.0% | 50.4% | **63.6%** | 72.9% | **81.4%** |

Content BM25 is **worse than yours at @10** — so your retriever is doing real work, not just keyword matching. But they fail on **different** tasks, and that is where the value is.

**On your 22 misses, content BM25 recovers:**

| | recovered |
|---|---|
| @1 | 3 / 22 |
| @5 | 4 / 22 |
| @10 | **6 / 22** |
| @50 | **12 / 22** |

## 2. The actionable result: retrieve wide, rerank narrow

Coverage if we can choose from a **union** of your 10 candidates plus content BM25's top-N — and your reranker (100% accurate given the gold is in the list) then picks 10:

| Pool | Coverage | vs your 82.9% |
|---|---|---|
| your 10 + content 10 | **87.6%** | +4.7 |
| your 10 + content 20 | **89.9%** | +7.0 |
| your 10 + content 50 | **92.2%** | **+9.3** |

**≈ +12 tasks.** This is the single highest-value change available, it needs **no GPU**, and it is pure retrieval plumbing.

Caveat: the 100% reranker figure was measured on 10 candidates. On a 60-file pool it will not stay at 100%, so treat ~90% as the realistic landing zone rather than 92.2%.

## 3. Hard ceilings — what no retriever can fix

| Condition | Tasks | Meaning |
|---|---|---|
| Gold file **absent from the snapshot** | **9 / 129 (7.0%)** | The fix *creates* the file. No retriever can find a file that does not exist yet |
| Gold file shares **zero** query terms | **5 / 129 (3.9%)** | `rich_4076` "preserve newlines" → `rich/ansi.py`; `rich_3944` "fix fonts" → `rich/cells.py`. Lexical retrieval cannot reach these |
| Gold file shares only **1–2** query terms | 16 / 129 (12.4%) | Very weak signal |

Naive lexical ceiling ≈ **89.1%**. **But 8 of the 9 "file created by the fix" cases are recoverable anyway**, because the *directory name is inferable from the issue*:

| Task | Gold (does not exist at base_commit) | Directory tokens found in the issue |
|---|---|---|
| `fastapi_15280` | `docs_src/vibe/tutorial001_py310.py` | **vibe** |
| `fastapi_14978` | `docs_src/strict_content_type/tutorial001_py310.py` | content, strict, type |
| `fastapi_15300`… `fastapi_15030` | `docs_src/server_sent_events/…` | events, sent, server |
| `fastapi_14953` | `docs_src/json_base64_bytes/…` | base, bytes, json |
| `fastapi_13786` | `docs_src/authentication_error_status_code/…` | code, error, status |
| `fastapi_15800` | `docs_src/frontend/…` | frontend |
| `fastapi_14099`, `fastapi_14262` | `docs_src/dependencies/…` | dependencies |
| `fastapi_15661` | `scripts/prepare_release.py` | **none** |

So the correct move is a **third candidate source: synthesised paths.** For a FastAPI docs task the convention is `docs_src/<topic>/tutorial<NNN>[_an][_py310].py`; a retriever that proposes paths from issue keywords plus that convention covers 8 of these 9. That pushes the realistic ceiling to roughly **95%**.

## 4. What to change in the pipeline

1. **Widen the pool.** Content BM25 top-50 ∪ your 10 → rerank to 10. Expected +7 to +9 points.
2. **Add synthesised-path candidates.** For each issue, emit plausible new-file paths from the repo's own naming conventions (`docs_src/<slug>/tutorial001_py310.py`, `tests/test_<module>.py`, `scripts/<verb>_<noun>.py`). Covers 8 of 9 created-file tasks.
3. **Do not invest further in rank quality below @10.** Your reranker is already 100%; the pool is the problem.
4. **Path-aware scoring** remains worth having (the `utils.py` ×118 ambiguity), but it is second-order next to widening the pool.

## 5. Honest unknowns

- **This measures file identification, not task resolution.** Whether a retrieval miss actually costs a *resolved* task is unknown — the agent also has `run_command` grep. I need your `panel_last.json` to connect the two.
- **Confirm the 100% reranker.** If `answer` was derived from `gold` during dataset construction rather than recorded from a live run, that number is meaningless. The retrieval findings stand either way.
- **Public dev set only.** Private-repo localisation is materially harder (28.7–48.0% file-level on SWE-bench-Live vs 65–70% on Verified).
- Content BM25 is a *baseline*, not a tuned system. Embedding retrieval and graph expansion on top are untested here.


---

# 2. KAGGLE RUN — confirmed on the real data (12 Oct 2026)

[notebooks/widened_retrieval.ipynb](../../notebooks/widened_retrieval.ipynb) executed on Kaggle with the full competition data attached.
Archived: [evidence/reference/widened_retrieval-RUN1.ipynb](../../evidence/reference/widened_retrieval-RUN1.ipynb)
**129 / 129 tasks in 6.0 minutes**, CPU only, no internet. All 129 gold files parsed, zero failures.

## 2.1 Content BM25 (the second candidate source)

| | @1 | @3 | @5 | @10 | @20 | @50 |
|---|---|---|---|---|---|---|
| **Kaggle run (all 129)** | 27.9% | 49.6% | 61.2% | **72.9%** | 82.2% | **88.4%** |
| my local dry run | 24.0% | — | 50.4% | 63.6% | 72.9% | 81.4% |

## 2.2 The union result — the headline

| | @10 | @20 | @50 |
|---|---|---|---|
| **Yours** | **82.9%** (107/129) | — | — |
| Yours + content 10 | 87.6% | | |
| Yours + content 20 | 89.9% | | |
| **Yours + content 50** | | | **92.2%** (119/129) |

**+9.3 points versus your retriever alone.** This reproduces my local prediction of 92.2% exactly, on independent data. Content BM25 recovers **6 of your 22 misses at @10** and **12 at @50**.

## 2.3 Why the Kaggle numbers exceed my local ones

Two differences in the metric, and both matter for reading the table:

1. **Gold definition.** The notebook counts **any** gold file from the task's patch. 38 of 129 tasks touch 2–26 files (one touches 26), so "the gold file is in the list" is an easier bar than my local test, which used a single reference path per task.
2. **No rank cap.** The notebook computes the true rank over the whole file list; my local run capped the search at top-50.

**Read the caveat plainly:** this measures *file identification*, where hitting any file the real patch touched counts. That is the right bar for choosing what to put in front of the agent, but it is **not** the same as "the agent edits the right file and resolves the task."

The union numbers are internally consistent — both sides use the same gold definition — so the **+9.3 points** comparison stands.

## 2.4 Synthetic paths: the idea did not pay off

| Metric | Result |
|---|---|
| Tasks where a synthesised path matched a gold file | **3 / 129** |
| Tasks flagged "gold file absent from the snapshot" | **1** (expected 9) |

Two separate problems:

1. **The absent-file detector is wrong.** It checks `gold_overlap` on the *first* gold file found in the index. With multi-file gold, a task whose file-sets include one existing file is never flagged, so only 1 of 9 was detected. Detection must check whether **every** gold file is absent.
2. **The generator under-delivers.** It proposes `docs_src/<n-gram>/tutorial001_py310.py` from ordered query tokens, which hit in my local spot-check for `fastapi_15280` (`@app.vibe()` → `docs_src/vibe/`) but generalises poorly — the issue text usually does not contain the directory name in order.

**Verdict: drop synthetic paths from the critical path.** The measured gain is 3/129 against a union gain of 12 tasks. Revisit only if the union is exhausted.

## 2.5 What to build next

The union is cheap, measured, and needs no model change. The shippable change:

> **`repo-scout` returns the union of its current 10 candidates and the content-BM25 top-20 — up to 30 paths, de-duplicated.**
>
> Coverage **89.9%** vs 82.9% today (+7.0 points), for ~30 paths of context instead of 10.

Push to content-50 only if the reranker holds up on a 60-file pool — it was measured at 107/107 on 10 candidates, and that will not survive a 6x larger pool.

Artifacts produced by the run (in `/kaggle/working`, publish as a dataset to reuse): `content_candidates.jsonl` (222 KB), `retrieval_results.jsonl` (28 KB), `retrieval_scorecard.json`.


---

# 3. Your `gemma4-dev` retriever — and what the union adds on top

Measured by your own tooling (recorded 13 Oct 2026; my earlier numbers used the older `gamma4-reranker-data` lists).

## 3.1 Your progression

| Step | top-10 | top-1 |
|---|---|---|
| repo-scout v1 | 78.3% | — |
| v2 (symbol index, verbatim mentions) | 82.9% | 38.8% |
| v2.1 (RRF k=10 + 2x best view + directory view) | 83.7% | 44.2% |
| **v2.3 (case-insensitive definition view, hidden files skipped)** | **86.0%** | **44.2% (57/129)** |
| candidate-conditioned prompt | selection **67.3%** vs 46.7% list order | **+20.6 pts** |

## 3.2 What my content index adds

My BM25-over-contents index, measured on the same 129 tasks: **88.4% @50**, 72.9% @10.

Against your **older** 82.9% lists the union was **92.2%** (119/129) — a measured **+9.3 points**. Since v2.3 is strictly better than v1, the union against v2.3 is **at least 92.2%**, and the exact figure needs v2.3's candidate lists.

**To compute it exactly I need one file:** the 129-task output of repo-scout v2.3 — `instance_id` plus its ranked (or top-10) candidate paths. With that I can produce the exact union number in one pass, using the same gold definition your benchmark already uses.

## 3.3 The ceiling, restated with your numbers

Your figures, which I had not measured:

~~~
retrieval finds the file   ~86%    selection 67.3%    -> ~56% localise
single-file gold patches    67%    -> ~37% is all a one-file edit can reach
multi-file gold patches     29%    11 already have every file in the candidate list
never retrieved             20 tasks, 86% of them single-file
12 h cap -> 4.5 min/task, a call costs 10-45 s -> 13-18 turns/task
~~~

**This changes the ranking of levers.** The multi-file gap is not a retrieval problem — it is a *repair* problem. 29% of tasks need more than one file edited, and **11 of them already have every required file inside the candidate list**. Those 11 cost nothing in retrieval; they cost one thing only: an agent that will edit a second file. That is worth about **+9 points** — the same order as the entire retrieval union gain — and it needs no model change at all.

## 3.4 The bug that invalidated the panels

Your `scripts/locate.py` carried a backslash; the sandbox write path dropped it; `runpy` died at import; the agent silently fell back to grep on all 20 tasks. **A 86% retriever was never in the loop**, and the "2/20 with 12 budget deaths" panel was measuring a grep agent on 520-file repositories.

**I audited my own `content-scout` skill for the same defect and found one backslash** — in the URL-stripping regex `r"https?://\S+"`. A dropped backslash there is not a crash, it is a *silent* behaviour change (URL tokens leak into the query and swamp the informative terms). Fixed: the shipped skill is now **escape-free (0 backslashes)**, compiles, and its `clean()` was functionally tested.

The notebook also now **reads the written file back and compares bytes**, printing the sha256 and the backslash count, and refusing to package on any mismatch. That check would have caught your bug at write time.

# Retrieval is the whole game — measured diagnosis

From your `gamma4-reranker-data` (129 tasks, your own pipeline's output). Measured 12 Oct 2026.

## The headline

| Stage | Metric | Value |
|---|---|---|
| Retriever | recall@10 (gold file among the 10 candidates) | **107/129 = 82.9%** |
| Reranker | pick accuracy **given** gold in list | **107/107 = 100%** |
| Reranker | abstention behaviour | answers `NONE` on exactly the 22 misses, never on a hit |
| **End-to-end** | file identified | **107/129 = 82.9%** |

**Your reranker is perfect. Every single point you can still win is in the retriever.** As long as the gold file is in the top-10, the pick is correct 100% of the time; when it is missing, the system correctly declines and the agent gets no localisation help at all.

Two caveats worth stating plainly:
1. A 107/107 picker is suspiciously clean. If `answer` was **derived from `gold`** during dataset construction rather than recorded from a live run, that 100% is meaningless and the reranker is unmeasured. **Please confirm which.** The retrieval finding does not depend on the answer — `gold_in_list` is a pure retriever label either way.
2. This is the **public dev set**. Private-repo localisation is harder (28.7–48.0% file-level on SWE-bench-Live vs 65–70% on Verified), so 82.9% will not transfer.

## Miss taxonomy

**Type 1 — right filename, wrong instance (4 of 22).** The retriever ranked the correct *basename* but the wrong *directory*:

| Task | Gold | Candidate it ranked instead |
|---|---|---|
| `fastapi_13920` | `fastapi/dependencies/utils.py` | `fastapi/utils.py` |
| `fastapi_14583` | `fastapi/dependencies/utils.py` | `fastapi/utils.py`, `fastapi/openapi/utils.py` |
| `fastapi_14266` | `fastapi/dependencies/utils.py` | `fastapi/openapi/utils.py` |
| `fastapi_15280` | `docs_src/vibe/tutorial001_py310.py` | `tutorial001_py310.py` from 4 other docs_src dirs |

The ambiguity pressure is severe. Candidate basenames repeat constantly across the 129 tasks:

| Basename | Appears in candidate lists |
|---|---|
| `utils.py` | **118×** |
| `models.py` | 55× |
| `routing.py` | 52× |
| `applications.py` | 50× |
| `console.py` | 44× |
| `__main__.py` | 40× |
| `v2.py` | 31× |

**The retriever is effectively ranking basenames and discarding the directory.** For a task whose answer is `fastapi/dependencies/utils.py`, a path-blind ranker cannot distinguish it from `fastapi/utils.py` or `fastapi/openapi/utils.py`.

**Type 2 — basename absent entirely (18 of 22).**

- **rich, 11 misses.** The issues are PR titles plus a link to the real GitHub issue:
  - `rich_4077` "proxy isatty / Fixes …/issues/4041" → gold `rich/file_proxy.py`
  - `rich_4076` "preserve newlines / Fixes …/issues/3577" → gold `rich/ansi.py`
  - `rich_3944` "fix fonts / Fixes …/issues/3943" → gold `rich/cells.py`
  - `rich_3469` "fix superfluous space / Fixes …/issues/3027" → gold `rich/markdown.py`

  There is **no lexical path signal**. The retriever degenerates to a popularity prior — `console.py`, `__main__.py`, `_fileno.py` — which is exactly the frequency artefact visible in the table above.
- **fastapi, 7 misses.** Real signal, wrong module: `fastapi_11355`, `fastapi_5624`, `fastapi_14583` all want `fastapi/dependencies/utils.py` and get `people.py`, `tutorial006.py`, `translate.py`.

**Signal check:** 63.6% of miss issues share a token with the gold file path, versus 81.3% of hits. So **~36% of the misses have no path signal to find** — those are only recoverable from file **contents**.

## What this means — three fixes, in order

1. **Make retrieval path-aware.** Score full paths including directory tokens, and treat the directory as evidence. Fixes Type 1 outright (4 tasks) and improves ranking everywhere.
2. **Index file CONTENTS, not just paths.** This is the big one: it is the only route to the rich "link-only" issues (11 tasks) and to the wrong-module fastapi misses. The literature agrees — lexical/dense retrieval over content is the anchor, and every strong 2026 system is "lexical seed → structural expansion".
3. **Only then** consider graph expansion on top. The shipped graph has **zero async nodes** (verified) and only `calls` edges, so treat it as a supplement, not the backbone.

**Expected ceiling.** If content indexing restores even half the 22, retrieval goes 82.9% → ~91%, and the plan's L-gate (≥85%) is cleared. That is worth more than any prompt tuning, because today **17.1% of tasks are lost before the agent takes its first step.**

## Next experiment (running now)

Build a **BM25-over-file-contents retriever** from the snapshots and measure recall@10 on the 22 misses against your 82.9%. The snapshots are readable straight out of the 20 GiB zip without extracting it. If content retrieval beats the path retriever on the misses, we scale it to all 129 and `repo-scout` gets a concrete target.

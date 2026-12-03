# R0 correction — the Kaggle dataset is NOT the bundle you described

Verified 13 Oct 2026 by downloading `joshdilipkumarpatel/gemma4dev-submission` and reading the bytes.
**Do not run R0's step 1 and then submit. It would downgrade the bundle.**

## The three-way mismatch

| Item | **Live Kaggle dataset (v2, 2026-10-09)** | **Local `submission/current/`** | Part 2 as written |
|---|---|---|---|
| Files | **12** | **11** | "9 files, 10 with analyzer" |
| `eval_config.yaml` | **96 B — timeout 120, 5.0 min**, 30 calls, 60 turns | **392 B — timeout 300, 4.5 min**, 30 calls, 60 turns | 4.5 min / 300 s / 30 / 60 |
| `prompts/system.md` | **present** (2,603 B, dead) | removed | removed in D4 |
| `sub_agents/code_analyzer.yaml` | **present** (334 B, dead) | removed | removed in D4 |
| `skills/repo-scout/` | **ABSENT** | **present** — `SKILL.md` + **18,184 B** `locate.py` | Phase 1 (future work) |
| `locate.yaml` tools | read_file, run_command, **get_status**, search_similar_code | read_file, run_command, search_similar_code | (same as local) |

**Consequences if R0 runs as written:**

1. `max_time_minutes` reverts to **5.0** and `timeout_seconds` to **120** — not the shipped D1 values.
2. **There is no `skills/` directory in the downloadable bundle**, so the 86% retriever would not ship at all. The agent would fall back to grep, which is exactly the failure mode the panel recorded.
3. Dead files are re-introduced.
4. Your own `validate_submission_dir` asserts `max_time_minutes == SHIPPED_MAX_TIME_MINUTES` (4.5) and would **reject the restored bundle**.

**The dataset is a stale snapshot.** `submission/current/` in this workspace is the newer, D4-cleaned, skill-integrated bundle.

## Corrected R0 order

1. Rebuild/confirm `submission/current/` (11 files) — already in this workspace.
2. Run `python tools/preflight_submission.py submission/current dist/submission.zip` -> **validation: clean**.
3. **Re-upload that 11-file bundle to `joshdilipkumarpatel/gemma4dev-submission` as a new version** and pin the version number in the notebook.
4. *Then* run the notebook restore, and assert the file list and the 4.5-min budget before the panel.
5. Only then submit.

## Two more findings

### The shipped skill is healthy

`skills/repo-scout/scripts/locate.py`: **18,184 bytes, zero backslashes, compiles, `runpy` exits 0 with usage output.**

So the `SyntaxError` is already fixed *in this file*. If the panel still saw zero candidates, the broken copy is the one the **notebook writes into the live session** (Cell 4), not the one in the bundle. Cell 79 distinguishes them by sha256.

### Tool references are consistent

Audited every prompt against its agent's declared tool set: `edit` -> {edit_file, read_file}, `locate` -> {read_file, run_command, search_similar_code}, `verify` -> {get_status, submit_patch} (plus run_command). **No prompt references an undeclared tool**, and `get_status` was correctly removed from `locate.md` along with the tool. This bundle is coherent.

### Zips were not reproducible

Zip stores mtimes, so two builds of identical content produced different sha256 values. That makes "zip == folder" unassertable in preflight. Fixed: `tools/preflight_submission.py` now pins timestamps, sorts entries and fixes permissions. Two consecutive builds now produce an identical digest.

| Artifact | Size | sha256 |
|---|---|---|
| `dist/submission.zip` (11 files) | **12,970 B** | `c9948ddf770a3d6b4d8058d04a4d804dc5cf31b851983257ce8484226e33cc0d` |

The previously quoted 13,205 B / `e509f823` cannot be reproduced because the old packager was non-deterministic; the contents are equivalent modulo the orphaned prompt and the timestamp fix.

## Preflight result

```
11 files, 29,154 bytes unpacked
validation: clean
```

Checks enforced: allowed extensions only, 3 GiB unpacked cap, no bytecode or `__pycache__`, no empty files, `agent.yaml` at the archive root, single pinned model, eval_config envelope (30..300 s, 1..200 calls, 1..500 turns, `120 x minutes + 60 <= 720`), no undeclared tool references, no orphaned prompts.

# Rule: audit before delivery

**Standing instruction from the user, 2026-10-21.** Any notebook, cell, or bundle handed over
goes through `tools/audit_notebook.py` first. Not a read-through — an executed check.

```bash
python tools/audit_notebook.py notebooks/RUN-original-fixed-skill.ipynb
```

Exit 0 to deliver. Exit non-zero blocks the handover.

## Why this exists

Six defects shipped in a single session, every one of them visible to a mechanical check and
none of them visible to a careful reading:

| defect | would have cost | caught by |
|---|---|---|
| `SIZE = 23266,` parsed as a **tuple** in Python | Cell 95 aborted with *"embedded skill is corrupt"* | execution test |
| `path.write_text()` translated `\n` to `\r\n` on Windows | every sha check failed; content silently altered | round-trip test |
| two files had CRLF, `locate.py` changed from 23,648 to 23,266 bytes | skill hash mismatch in Cell 85 | byte comparison |
| Cell 67 carried the **20-task list with 10 fastapi tasks** | half the panel unwinnable, no comparison to the 2/9 baseline | cohort check |
| `TARGET_MODEL_NAME` hardcoded to the 31B in a server cell for a 12B run | `assert` fails the moment the tree switches | derived-value check |
| `gemma-4-12b-it` used as a submittable model | it is CLI-only; the submission would be rejected | model-name check |

**A seventh** — a literal backtick inside a JavaScript template literal — broke the build of a cell
directory. And **an eighth**: an apostrophe in `every cell's inputs` terminated a Python string
inside the tool that was supposed to catch exactly that.

## What the auditor checks

| # | check | the bug it exists for |
|---|---|---|
| 1 | **compilation** — every code cell | syntax, including the backtick and apostrophe classes |
| 2 | **read before define** — across cell boundaries | a cell depending on a name a skipped cell would have set |
| 3 | **stale references** — superseded files and old agents | shipping a notebook pointing at a cell that no longer exists |
| 4 | **derived, not hardcoded** — `TARGET_MODEL_NAME` | the 31B hardcode that broke the 12B path |
| 5 | **known cohorts** — `TASK_IDS` | the 20-task list with 10 unwinnable fastapi tasks |
| 6 | **model names** — no bare CLI-only names | `gemma-4-12b-it` instead of `gemma-4-12b-it-qat-w4a16-ct` |
| 7 | **outputs** — flags a results notebook with none | the v6 file that looked like a run and had never executed |
| 8 | **empty cells** | a cell that silently does nothing |

Verified against a deliberately broken notebook: seeds seven defects, reports all seven, exits 1.

## The checks cannot cover everything

Two classes need running against the **real artifact**, not a mock:

1. **Data-dependent behaviour.** Cell X1 must be tested against the actual `Cell 44e` bundle.
   Testing a mock proves the logic; testing the bundle proves the bytes.
2. **Round-trip fidelity.** Install, then compare every file's sha256 against the source.
   This is what caught the CRLF translation and the tuple bug.

So the full gate is:

```
1  audit_notebook.py <notebook>          static checks, exit code
2  run the cell against the real input    execution, compare output to expectation
3  round-trip sha256 every written file   byte fidelity
```

## The rule for a carried-forward context

When a summary or a memory of an earlier turn says a fact, and a file is available, **read the
file**. In this session the remembered "0.17 tree" was a 12-file dataset with no skill; the
actual tree was dataset + Cell 44d + Cell 44e, which adds a 16 KB skill. The memory was wrong
and the file was right.
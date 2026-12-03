# Cells manifest

Every cell, its file, and its fingerprint. **If a file's sha here differs from the copy you are running, ask for the full cell.**

**Rule in force: a changed cell is always re-sent in full, never as a diff.**

| Cell | File | Lines | Max line | sha256 (12) | Where it goes |
|---|---|---|---|---|---|
| 78 | `CELL-78-bundle-integrity-gate.py` | 358 | 87 | `cc59dae5c4f4` | after 44e, before 78b |
| 78b | `CELL-78b-resolve-model-path.py` | 73 | 87 | `e036ba95d042` | after 78, before 79 |
| 79 | `CELL-79-skill-diagnosis.py` | 258 | 84 | `317a9a4cd56a` | after 78b - audit + AUTO-REPAIR + verify |
| 80 | `CELL-80-localizer-benchmark.py` | 191 | 87 | `a3f113ea559a` | after 79, before 46 |

## Order

```
FRESH:  43 -> 44 -> 44b -> RESTART -> 44c -> 44e -> 78 -> 78b -> 79 -> 80 -> 46 -> 46b -> 46c(S) -> 67 -> 76 -> 78
WARM:   44c -> 78 -> 78b -> 79 -> 46c(S) -> 67 -> 76 -> 78
```

79, 79b and 80 are CPU-only. They run **before** Cell 46 so a broken retriever never costs a GPU session.

## What each cell answers

| Cell | Question | Cost |
|---|---|---|
| 78 | Does the session hold the shipped 11-file bundle (skill `6ad457ec`)? | seconds |
| 78b | Where are `MODEL_PATH` and `AGENT_DIR`? | seconds |
| 79 | Does the skill import and rank through `runpy`, as the sandbox runs it? | seconds |
| 79b | Repair the backslash-mangled line in place, then re-verify | seconds |
| 80 | Is the retriever 86.0% or 83.0%? (129 tasks) | ~6 min |
| 46/46b/46c | Server up, budget set to S | 10-20 min GPU |
| 67 | The 20-task panel | ~1.5 h |
| 76 / 78 | Trace tools, then the scorecard | seconds |

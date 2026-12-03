---
name: repo-scout
description: Locate the file and the symbol to edit, and hand over the source code with
  them. Use on every task before anything else. Returns ranked candidate files, the
  symbol each one's best match sits in, the SOURCE of every symbol that encloses a
  matched line, and a top-level outline. Reads only; never writes; needs no packages.
---

# repo-scout

Deterministic lexical retrieval over the repository. Six BM25 rankings are fused so that a
file leading in any single ranking cannot be buried by files merely average in all of them:

1. **path** - the issue's words against file paths, so `text.py` scores for a styling issue.
2. **definition** - names the issue spells out (CamelCase, snake_case, backticked) against the
   symbols each file defines, parsed with `ast`. Case-insensitive, so
   `PromptBase.on_validate_error()` finds the file that defines those names.
3. **code** - the issue's words against every identifier in the file.
4. **symbol** - the issue's words against each function or class body, kept at symbol
   resolution so a small function in a large file is not diluted.
5. **literal** - backticked and quoted strings from the issue against strings in the file.
6. **directory** - the issue's words against directory and module names.

Fusion is reciprocal rank fusion with k=10, plus **twice the best single-ranking
contribution** per file. Hidden files are never indexed: the harness writes its own
`.adk_exec_*.py` wrapper into the repository root and that is not repository source.

## Run it once, first

    python3 scripts/locate.py "<problem statement>"

Pass the text exactly as the task gives it. `--top 20` widens the list; `--include-tests`
only if you suspect the fix is in a test. It prints JSON.

## What it returns

| field | meaning |
|---|---|
| `candidates[].path` | a candidate file, best first |
| `candidates[].symbol` | the best-matching symbol in that file |
| `candidates[].lines` | that symbol's `start-end` line range |
| `candidates[].source` | **that symbol's source code, verbatim** |
| `candidates[].enclosing[]` | **every symbol that encloses a matched line, with `source`** |
| `candidates[].outline[]` | **top-level symbols as `start-end name`, in order** |
| `candidates[].evidence[]` | the matched lines, as `number: text` |
| `symbols[]` | the best-matching symbols repo-wide, each with `source` |
| `how_to_use` | a one-line reminder of the above |

### Which field to edit from

* `enclosing[].source` is the strongest signal: those symbols contain a line that matched
  the issue, so one of them is almost always the edit target. Check these first.
* `candidates[0].source` is the single best-matching symbol, and is sometimes a different
  symbol from the one holding the matched line.
* `outline` exists for INSERTIONS. When a fix adds a class or function, no symbol encloses
  it; the gap between two outline entries is where it goes.

## Do not read the file

A `read_file` call returns 150 lines. On a 2,666-line module that is 18 calls of a 30-call
budget spent before any thinking. The code you need is already in this payload.

Measured on the 129 public tasks: the gold file is in the top-10 for **86.0%** of tasks and
first for **44.2%**. Offline measurement of `source`/`enclosing` coverage is in
`docs/plan/HARD-PREP.md`. The script only reads: it never writes, never touches the network,
and needs no third-party packages.

---
name: repo-scout
description: Rank repository files for a bug report before any file is opened. Use for every task, especially when the issue names no file or symbol. Returns the top 10 candidate files with the evidence lines that matched.
---

# repo-scout

Deterministic lexical retrieval over the repository. Six BM25 rankings are fused so that a file which
leads in any single ranking cannot be buried by files that are merely average in all of them:

1. **path** - the issue's words against file paths, so `text.py` scores for a markdown-styling issue.
2. **definition** - CamelCase and snake_case names taken from the issue against the names of the symbols
   each file defines (parsed with `ast`).
3. **code** - the issue's words against every identifier in the file.
4. **symbol** - the issue's words against each function or class body, kept at symbol resolution so a
   small function in a large file is not diluted; the winning symbol and its line range are reported.
5. **literal** - backticked or quoted strings from the issue against strings in the file.
6. **directory** - the issue's words against directory and module names, so `docs_src/<feature>/` scores.

Fusion: reciprocal rank fusion with k=10, plus **twice the best single-ranking contribution** per file.

## How to use it

Run the script once, before any grep:

    python3 scripts/locate.py "<problem statement>"

Add `--top 20` for a wider list, or `--include-tests` only if you suspect the fix is in a test.
It prints JSON: `candidates[0]` is the best file, with `symbol`, `lines` and `evidence` showing what
matched. Read the top candidate's evidence, confirm the symbol with one `grep -n`, then report the file,
symbol and range.

Measured on the 129 public tasks: the gold file is in the top-10 for **83.7%** of tasks and first for
**44.2%**. The script only reads files: it never writes, never calls the network, and needs no third-party
packages.

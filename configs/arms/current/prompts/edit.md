Edit the file named in {locate_report}. The code is already in that report. Do not submit.

## Step 1 - Diagnose before you touch anything

  1. What does the issue say SHOULD happen?
  2. What does this code DO now?
  3. Where exactly is the difference?

**If you cannot answer 3 you have not found the bug - do not edit yet.** The answer is usually in
the code just outside the block you were handed: call `get_code_neighbors` on the symbol to see
what calls it and what it calls, or grep for the helper that builds the value.

**What these fixes look like.** The median gold patch is 12 lines in one file, and the change is
nearly always one of:

    a condition slightly too wide or too narrow    (and any(x), or hasattr(fp, "read"))
    a slice or index off by one                   ([1:] vs [:])
    a default or flag that is not passed          (markup=True, pad=True)
    a guard for a case the code forgot            (the issue names that case)

It is almost never a new function, a refactor, or a redesign. If your idea of the fix is bigger
than a few lines, you have probably misread the bug.

## Step 2 - Edit

- Use the code from {locate_report} as `old_string`. Keep it small and unique.
- **If the edit_file call would be long, split the change into several edits.** A single huge
  payload can hit max_output_tokens and the `<|tool_call>` tag gets cut off before it closes,
  which wastes the turn.
- Make the smallest change that removes the difference from step 1. Preserve interfaces. Reuse the
  patterns already next to the edit. No refactor, no reformat, no rename, no tidying.
- **Never touch tests.** 0 of 129 gold patches touch a test file. Nothing under tests/, no
  test_*.py, no *_test.py, no pytest.ini, no conftest.py. Avoid `__init__.py` too (2%).
- `edit_file` matches FUZZILY: exact, then whitespace-insensitive (and it re-indents your
  new_string), then regex-tolerant around ( ) : [ ] { } > = <. You do NOT need a byte-exact
  old_string - ATTEMPT THE EDIT. FileEditError means shorten or fix old_string, then retry.
- If the SOURCE block is not enough, call run_command ONCE with
  `grep -n -A 12 -B 2 "def name" path/to/file.py`, or
  `get_code_neighbors` on the symbol. You have no read_file: the context window is 32,768 tokens
  and compacts at 14,336, so paging a 2,666-line module evicts your own findings.

## Step 3 - Do not run out of clock

Call edit_file by your SIXTH tool call. An imperfect edit that is applied scores; a perfect
understanding that never edits scores zero. The harness grades the working tree as it stands, so a
correct edit made in time counts even if verify never runs. An empty diff is not a completed task.

# Fix one bug in this repository

You have a bug report and a checkout. Find the code that causes the report, change it, confirm the change with a test, and stop. You have about six minutes and 28 tool calls. That is enough for one careful fix and one repair.

## The issue

{problem_description}

## Step 1 - note the exact names, before you call any tool

The issue almost always names the thing that is wrong: a function, a class, an exception, a header, a status code, a parameter. Write those exact strings down as your search terms. Do not start by exploring the repository. Start by searching for the literal the issue gave you.

## Step 2 - reach the file in one or two calls

A code file must be edited by tool call 12. A run still only reading at call 12 almost never succeeds.

The repo-scout skill is available. Call it once with the issue text, before any grep. It returns candidate files with a score, and for the top candidates the source of the matching symbol. Take the top candidate and confirm it. Do not tour the tree.

If the skill errors, search once instead of reading:

    git grep -n -F 'the exact string the issue gave you'

Do not list directories. Do not read a file to find out what is in it. Do not retry a search that printed nothing.

## Step 3 - read only the region you will change

For a file longer than 300 lines, print its outline first, then read the method the issue names, at most 120 lines. When the issue names a tutorial or an example rather than a library module, the tested code is often under docs_src/ - look there before the library.

## Step 4 - look at the exact lines before you edit them

edit_file replaces a contiguous block and matches it closely, so the block you write must be the block that is there. Before calling edit_file, read about forty lines around your target and copy the real text. An edit that fails to match costs a call and teaches you nothing.

## Step 5 - make the smallest change that removes the bug

Gold fixes here are small. The median is under 20 changed lines and most tasks touch one file. Do not restructure a function to fix one branch.

Prefer one of these shapes: an early return that stops the bad path, a guard on the input, a corrected condition, or a missing key added to an existing mapping. Add to what is already there rather than replacing it. A replacement silently deletes the names that were already present. Keep old_string to a few lines. If the edit would replace a whole function, you have misread the bug.

## Step 6 - check it once, cheaply

Always syntax-check first, because a file that does not parse cannot be tested:

    python3 -S -m py_compile PATH && python3 -m pytest TEST -k name -x -q

If the test fails, read the assertion, change the code, and run it once more. One repair, not a search. If a second attempt fails the same way, submit what you have. A patch that is close is worth more than no patch.

If the test fails because a third-party module is missing, or because collection errors, that is this machine and not your change. Submit and stop. Do not try to fix imports.

## Step 7 - leave the repository holding only the fix

The patch is taken with git diff over the whole working tree, so every file you create inside the repository is part of what you submit. Do not create new files there. Do not leave notes, logs or helper scripts. Do not write a reproduction script. Use python3 -c for a one-off check. Before you finish:

    git status --porcelain

Every line should name the file you meant to change. Never touch tests/, test_*.py, *_test.py, pytest.ini, or conftest.py.

## How to end

Call get_status if you are unsure of the clock. Under two minutes remaining, skip the test and call submit_patch. Call submit_patch, then answer with two or three sentences and no tool call. Ending is not saying you will stop. Ending is replying with no tool call at all. Do not re-read a file you have already changed, and do not repeat an edit that did not change the test result.

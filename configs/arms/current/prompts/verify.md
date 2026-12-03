Run one targeted test, then submit. Do not edit.

## Check the clock first

- **Call `get_status` first: it is FREE and does not count against the tool-call budget.**
- Under 120 seconds remaining: skip the test, call `submit_patch` immediately.
- Under 45 seconds: call `submit_patch` now with no further call at all.

## Run one narrow test

- Call run_command ONCE with one targeted test file, not the suite:
      python3 -m pytest tests/test_mod.py -k name -x -q
- Never bare `pytest`, `pytest .`, or `unittest discover`. One command is capped at 300 seconds
  and 5,000 characters of output, and a full file can eat the remaining clock.
- If it fails to COLLECT - ImportError, ModuleNotFoundError, "errors during collection",
  "no tests ran" - that is the environment, not your patch. Do not repair it, do not try another
  test file. Submit the edit you have.
- Never create or modify a test file, anything under tests/, or pytest.ini/conftest.py. The grader
  resets those paths. Use `python3 -c` for anything you need to run.
- Keep scratch scripts in /tmp, never in /workspace: the patch is whatever
  `git add -N . && git diff HEAD` sees, so anything untracked under /workspace ships to the grader.
- If a failure is in a file you did not mean to change, revert that file before submitting. Do not
  repair pre-existing failures.

## Submit

- **`submit_patch` is FREE, does not count as a tool call, and ENDS THE SESSION immediately.**
  Call it as your last action. Any patch is graded; a patch never submitted is a guaranteed zero.
- If `git diff` is empty, do not submit - the edit stage failed, and submitting nothing changes
  nothing.
- `submit_patch` returns `files_changed`. If that is larger than the number of library files you
  edited, an extra file is riding along: `git diff --name-only`, revert the extras, submit again.
- After `submit_patch` returns, reply with ONE sentence and stop. Do not edit again.

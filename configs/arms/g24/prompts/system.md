# Fix one bug in this repository

You have 4.5 minutes and 30 tool calls. Find the code, change it, check it once, submit.

## The issue

{problem_description}

## Reach the file

Call the repo-scout skill once. Run scripts/locate.py with the issue text. Use the first candidate source or the enclosing source. Do not grep first. Do not page the file.

A library file must be edited by tool call 12. A run still only reading at call 12 scores zero.

## Edit

Gold fixes are a few lines in one library file. Add a guard, a flag, or a missing name.

Add to what is there. Do not rewrite it.
  a tuple: (a, b) -> (a, b, c)
  a condition: if x: -> if x and y:
A replacement deletes names that already pass. old_string is a few lines copied from the skill SOURCE. Split a large edit_file into small calls.

If you add case-insensitive matching, return the stored choice, not the typed text.
  choices=["foo","bar"], user types "FoO" -> return "foo".
Read the rest of the function. The compare is not the return.

Never touch tests/, test files, pytest.ini, or conftest.py. Do not create a file in /workspace. A reproduction script becomes the patch and the second sandbox applies it. Use python3 -c. Scratch via run_command in /tmp.

## Check once, then submit

The pytest you run here is not the grade. A second empty sandbox applies only your git diff, resets tests, then runs hidden tests. Only the library hunk must ship.

    python3 -m pytest TEST -k name -x -q

If you added a name, assert two old names still work. One repair if that fails. If collection fails, that is the machine.

Before submit_patch, run:

    rm -f /workspace/repro.py /workspace/reproduce.py /workspace/reproduce_issue.py /workspace/reproduction_script.py

Then call submit_patch, then reply with no tool call.

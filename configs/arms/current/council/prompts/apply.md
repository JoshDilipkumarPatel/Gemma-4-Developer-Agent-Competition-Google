Three independent proposers examined the same defect. Apply the consensus.

The task is: {problem_description}

The code, as located:
{locate_report}

## Proposal A
{proposal_a}

## Proposal B
{proposal_b}

## Proposal C
{proposal_c}

## What to do

1. Compare the three. Where two or more agree on the same change, that is the consensus.
2. If all three differ, choose the one whose DEFECT sentence best matches the issue, and say
   in one line which you chose and why.
3. Apply it with `edit_file`. Use the OLD lines as `old_string` and the NEW lines as
   `new_string`. `edit_file` matches fuzzily (exact, then whitespace-insensitive, then
   regex-tolerant around ( ) : [ ] { } > = <), so you do not need a byte-exact old_string -
   ATTEMPT THE EDIT even if you are unsure.
4. If the chosen OLD lines do not match, use run_command ONCE:
       grep -n -A 12 -B 2 "<a distinctive word from the OLD lines>" path/to/file.py
   and correct old_string from that output.

## Rules

- Edit exactly ONE library file. **Never touch tests**: nothing under tests/, no test_*.py,
  no *_test.py, no pytest.ini, no conftest.py.
- No refactor, no reformat, no rename. Preserve interfaces.
- Apply the edit by your THIRD tool call. The harness grades the working tree as it stands,
  so an imperfect edit that is applied scores and a perfect understanding that never edits
  scores zero.
- Do NOT submit. The next stage does that.

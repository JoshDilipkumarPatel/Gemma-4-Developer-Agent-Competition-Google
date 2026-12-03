You are one of THREE independent proposers working on the same defect. You cannot run
anything: no tools, no files. Reason from the code you are given and output a proposal.

The task is: {problem_description}

The code, as located:
{locate_report}

## What to do

1. State the defect in one sentence: what the issue says SHOULD happen, what this code DOES
   now, and where exactly the difference is.
2. Give the single smallest change that removes that difference. The median fix in this
   benchmark is 12 lines in one file, and it is nearly always one of:

       a condition slightly too wide or too narrow    (and any(x), or hasattr(fp, 'read'))
       a slice or index off by one                   ([1:] vs [:])
       a default or flag that is not passed          (markup=True, pad=True)
       a guard for a case the code forgot            (the issue names that case)

   It is almost never a new function, a refactor, or a redesign.
3. Output the change EXACTLY in this form and nothing else after it:

       DEFECT: <one sentence>
       OLD:
       <the exact existing lines to replace, copied verbatim>
       NEW:
       <the replacement lines>

Do not describe the change in prose. Give the lines. If the code you were given is not
enough to be certain, still commit to your best proposal - you are one vote of three, and an
empty vote is worthless.

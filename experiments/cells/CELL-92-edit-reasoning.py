# Cell 92 - THE EDIT PROMPT ASKS THE QUESTION. P3 had 11 RIGHT REGION and 5 RESOLVED.
#
# WHAT RIGHT REGION MEANS. The locate stage handed edit_agent the correct file and the
# correct line range eleven times out of thirty. The edit stage changed those lines and
# the test still failed. The location was right. The change was wrong.
#
# WHAT THE PROMPT DOES ABOUT IT. Count the bullets in prompts/edit.md:
#
#   6  prohibitions - do not search, do not read from line 1, do not create a file,
#      cannot run commands, never touch tests, never touch pytest.ini
#   2  instructions - make the edit on your first or second call; restore stray edits
#
#   and the opening line, which is the whole task statement:
#
#     "Edit the library file named in {locate_report}. Do not search. Do not submit."
#
# No sentence anywhere asks the agent what the issue says should happen, or
# what happens instead, or which line causes the difference. It is told where and told
# what not to do. An agent in that position edits plausibly. We have measured that
# eleven times.
#
# Cell 80 added "WHAT THE FIX USUALLY IS" - a taxonomy of fix shapes. That is the right
# direction and it is still not this. Knowing fixes are usually guard clauses does not
# tell you which guard, in which direction, on which line.
#
# WHAT THIS CELL DOES. Replaces the opening line with a three-question protocol:
#
#   1  what should happen, per the issue
#   2  what happens instead
#   3  which line in the range causes the difference
#
# The agent answers them before it reaches for edit_file. The information is already
# there - the issue is in context, the range is in the report - but it must be
# told to use it. A 31B model does what it is asked; it does not reliably do what
# it is merely able to do.
#
# It also loosens one rule. The shipped text says to read only the named range.
# not read from line 1." A guard clause one line above the range is invisible under that
# A guard clause one line above the range is invisible under that rule, and half the
# recorded fix shapes need the neighbouring line. It now allows a bounded look outward.
#
# This is a PROMPT hypothesis, not a bug fix. Cell 80 edits the same file and both are
# surgical, so they compose in either order - the same discipline that let Cell 86 and
# Cell 80 coexist.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

ORIGINAL = "Edit the library file named in {locate_report}. Do not search. Do not submit."

REPLACEMENT = (
    "The issue is the task. {locate_report} tells you where. Your job is the change."
    + chr(10) + chr(10) +
    "Answer these three before you edit. They are the whole job:"
    + chr(10) +
    "1. What should happen, according to the issue?"
    + chr(10) +
    "2. What happens instead?"
    + chr(10) +
    "3. Which line in the range makes 2 true when it should be 1?"
    + chr(10) + chr(10) +
    "Then make the smallest change that turns 2 into 1. Read the named range first. If the"
    " change depends on a line just outside it, read that line too - at most twice. Do not"
    " search the repository. Do not submit. Do not explain what you changed."
)

OLD_READ_RULE = (
    "- Read only the start_line to end_line named in {locate_report}. "
    "Do not read from line 1. Call edit_file on that range."
)
NEW_READ_RULE = (
    "- Read the range named in {locate_report} first. Do not read the whole file."
    " If your change needs the line immediately above or below that range, read"
    " that too and no more."
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: ask what the change should be")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")

    if "Answer these three before you edit" in before:
        print()
        print("  ALREADY APPLIED - the protocol is present. Nothing to do.")
        print("=" * 78)
        return
    if ORIGINAL not in before:
        print()
        print("  x the opening line is not the shipped one, so Cell 80 cannot")
        print("  anchor on it either. Check the arm in Cell 87.")
        print("=" * 78)
        return

    # PREPEND, do not replace. Cell 80 inserts its fix-shape section right after the
    # opening line, so replacing it silently disables Cell 80. Measured: applying
    # 92 then 80 gave 1754 chars and no fix shapes; 80 then 92 gave 2693 with both.
    # Prepending removes the order dependency entirely.
    after = REPLACEMENT + chr(10) + chr(10) + before
    if OLD_READ_RULE in after:
        after = after.replace(OLD_READ_RULE, NEW_READ_RULE, 1)

    # checks derived from the text that is actually written, so they cannot drift
    checks = {
        "opens with the reasoning protocol":
            after.lstrip().startswith("The issue is the task."),
        "asks what should happen":
            "What should happen, according to the issue?" in after,
        "asks what happens instead": "What happens instead?" in after,
        "asks which line causes it": "Which line in the range makes 2 true" in after,
        "still forbids submitting": "Do not submit" in after,
        "the original opening survives for Cell 80": ORIGINAL in after,
        "tests are still protected": "Never modify /workspace/pytest.ini" in after,
        "the locate_report field is still referenced":
            after.count("{locate_report}") >= before.count("{locate_report}"),
        "braces balanced": after.count("{") == after.count("}"),
        "it grew, it did not shrink": len(after) > len(before),
    }
    print("  after    :", len(after), "chars")
    print()
    for name, ok in checks.items():
        print("  %-40s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched.")
        print("  Enable to measure the E1 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the edit stage is asked what the change should be before it edits.")
    print("Re-run Cell 83, then Cell 87 - the arm should print E1.")
    print("=" * 78)


_run()

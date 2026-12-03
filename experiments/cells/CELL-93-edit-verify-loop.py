# Cell 93 - THE EDIT STAGE IS ALLOWED TO VERIFY. The harness already told it to.
#
# THE CONTRADICTION. README 5.2 item 5 puts this in the user message of every turn:
#
#   "3. Verify your implementation using targeted tests or inline assertions."
#
# And prompts/edit.md, after Cell 86, says:
#
#   "- Do NOT run pytest, unittest or the test suite."
#
# Both reach edit_agent in the same turn. The harness asks for test-based
# verification; our prompt forbids it. The agent resolves this by doing the only
# thing our prompt permits - py_compile - and that leads straight into the loop Cell 90
# patches: "If it prints nothing" is never true - the .pth traceback is on stderr.
#
# README 5.3 explains why the loop never ends on its own. A continuation nudge is only
# counted when a turn makes NO tool call. Every py_compile turn makes one, so
# consecutive_nudges resets, max_nudges=3 never trips, only the budget stops it.
#
# This is not the model failing. It is a prompt conflict with no legal exit.
#
# WHY THIS MATTERS MORE THAN THE LOOP FIX. P3 measured 11 RIGHT REGION: locate gives the
# correct file and lines, the edit changes them, and the test fails. Those
# eleven tasks were never given a way to find out they were wrong. verify_agent
# runs one test and submits; by then the edit is frozen. The edit stage is the last
# place a wrong change can still be discovered and corrected.
#
# So this cell replaces Cell 86's verification bullets with one bounded test loop:
#
#   edit -> run the ONE test that covers the change -> pass, stop | fail, fix once -> stop
#
# Two verification commands, maximum. The same ceiling Cell 90 enforced, but
# pointed at something that can tell the agent it was wrong.
#
# COST. One pytest run is one tool call and roughly 20-60 s, real against a 270 s
# task, and eight P3 tasks already died on the clock. The counter-argument is that the
# py_compile loop spent five to twenty calls on a command that returns no information.
# Trading a loop for a signal is the point.
#
# This subsumes Cell 90. Apply either; this one is the coherent version.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

# the block Cell 86 writes, in its untouched form
CELL86 = (
    "- Do NOT run pytest, unittest or the test suite. The reproduction in {locate_report} "
    "was already run by the previous stage."
    + chr(10) +
    "- Immediately after edit_file, run exactly one check: "
    "python3 -m py_compile <the file you edited>"
    + chr(10) +
    "- If that prints SyntaxError or IndentationError, use edit_file once more to repair "
    "the malformed line, then finish."
    + chr(10) +
    "- If it prints nothing, your stage is finished. Stop immediately."
)

# the block Cell 90 writes, if it was applied first
CELL90_MARKER = "python3 -S -m py_compile"

REPLACEMENT = (
    "- After edit_file, check your work with ONE command. Nothing else to do here."
    + chr(10) +
    "- Run the single test that covers what you changed:"
    + chr(10) +
    "  python3 -m pytest <test file that covers the changed code> -x -q"
    + chr(10) +
    "  If no test covers it: python3 -c \"<a two-line assertion on the new behaviour>\""
    + chr(10) +
    "- Decide on the EXIT CODE:"
    + chr(10) +
    "  - exit 0 -> your change works. Your stage is FINISHED. Stop immediately."
    + chr(10) +
    "  - exit 1, failure inside the lines you changed -> fix that one thing with"
    + " edit_file, run the same command once more, then stop whatever it says."
    + chr(10) +
    "  - exit 1, failure elsewhere -> it was there before you. Stop. Do not repair."
    + chr(10) +
    "- Never run the whole suite, never run bare pytest, never run a third command."
    + chr(10) +
    "- Ignore any nvidia_cutlass_dsl message on stderr: image defect, not your code."
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: let the edit stage verify what it changed")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")

    if "check your work with ONE command" in before:
        print()
        print("  ALREADY APPLIED - the test loop is present. Nothing to do.")
        print("=" * 78)
        return

    if CELL86 in before:
        after = before.replace(CELL86, REPLACEMENT, 1)
        source = "the Cell 86 block"
    elif CELL90_MARKER in before:
        print()
        print("  Cell 90 was applied first, so the exact block differs.")
        print("  Re-run Cell 44e, Cell 86 then this cell - or skip Cell 90 entirely.")
        print("=" * 78)
        return
    else:
        print()
        print("  x neither the Cell 86 block nor its Cell 90 variant is present.")
        print("  edit.md is not the shape this cell expects. Check the arm in Cell 87.")
        print("=" * 78)
        return

    checks = {
        "asks for one command": "check your work with ONE command" in after,
        "names pytest": "-m pytest" in after,
        "decides on the exit code": "Decide on the EXIT CODE" in after,
        "passing stops the stage": "your change works" in after,
        "a fix is allowed once": "fix that one thing with" in after,
        "pre-existing failures are excluded": "it was there before you" in after,
        "a third command is forbidden": "never run a third command" in after,
        "the py_compile loop is gone": "If it prints nothing" not in after,
        "the old prohibition is gone": "Do NOT run pytest, unittest" not in after,
        "run_command still granted": "run_command" in after,
        "the locate_report field survives":
            after.count("{locate_report}") >= 1,
        "braces balanced": after.count("{") == after.count("}"),
        "it grew, it did not shrink": len(after) > len(before),
    }
    print("  matched  :", source)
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
        print("  Enable to measure the V1 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the edit stage can now find out whether its change was right.")
    print("Re-run Cell 83, then Cell 87 - the arm should print V1.")
    print("=" * 78)


_run()

# Cell 90 - STOP THE py_compile LOOP. The stop condition Cell 86 wrote is unsatisfiable.
#
# WHAT HAPPENED. Cell 86 replaced the "you cannot run commands" bullet in edit.md
# with a one-check feedback loop. The last line of that loop reads:
#
#   "- If it prints nothing, your stage is finished. Stop immediately."
#
# In this image that condition can never be true. Every python start processes
# dist-packages/nvidia_cutlass_dsl_packages.pth, which fails and
# writes to stderr:
#
#   Error processing line 1 of nvidia_cutlass_dsl_packages.pth:
#     ModuleNotFoundError: No module named 'nvidia_cutlass_dsl'
#   Remainder of file ignored
#
# So the command prints something every time, the stop condition never fires, and
# the agent runs py_compile again. The same .pth noise made Cell 78 mark a working
# skill as 30 errors per panel. Same defect, different consumer: a rule keyed on text
# be keyed on an exit code.
#
# WHAT IS MEASURED, AND WHAT IS NOT. Four P3 tasks used all 30 tool calls and died:
# rich_3061, rich_3470, rich_4079, fastapi_14099. Those are the loop-suspects. The other
# eight died with 9-29 calls unused, so the loop cannot be their cause and this cell
# reach them. rich_2725 also used all 30 calls and RESOLVED anyway, which shows the loop
# consumes the surplus rather than preventing resolution outright.
#
# Ceiling for this change: four tasks. That is above the two-task gate, so it is worth a
# screen - but it is not the whole gap and it should not be bundled with the locate cap.
#
# THE FIX. Three changes, all in one bullet block:
#   1  run python3 -S -m py_compile, so .pth is never processed and stderr stays empty
#   2  key the decision on the EXIT CODE, not on silence - robust if -S is not enough
#   3  say explicitly that a second run_command is never allowed
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

BROKEN = (
    "- Immediately after edit_file, run exactly one check: "
    "python3 -m py_compile <the file you edited>"
    + chr(10) +
    "- If that prints SyntaxError or IndentationError, use edit_file once more "
    "to repair "
    "the malformed line, then finish."
    + chr(10) +
    "- If it prints nothing, your stage is finished. Stop immediately."
)
FIXED = (
    "- Immediately after edit_file, run exactly ONE command:"
    + chr(10) +
    "  python3 -S -m py_compile <the file you edited>"
    + chr(10) +
    "- The -S flag is required. It stops python reading .pth files, which print a"
    " nvidia_cutlass_dsl error on every start."
    + chr(10) +
    "- Decide on the EXIT CODE, never on the output:"
    + chr(10) +
    "  - exit 0    -> the file compiles. Your stage is FINISHED. Stop immediately."
    + chr(10) +
    "  - exit 1 with SyntaxError or IndentationError -> repair that line with edit_file"
    + " once, then stop."
    + chr(10) +
    "- Never run run_command again. Ignore any nvidia_cutlass_dsl message: it is"
    " an image defect, not your code."
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: make the py_compile check satisfiable")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file        :", EDIT_MD)
    print("  before      :", len(before), "chars")

    if FIXED.split(chr(10))[1].strip() in before:
        print()
        print("  ALREADY FIXED - the -S check is present. Nothing to do.")
        print("=" * 78)
        return
    if BROKEN not in before:
        print()
        print("  x the broken bullet block is not present either.")
        print("  This is not the tree Cell 86 produced. Check the arm in Cell 87.")
        print("=" * 78)
        return

    after = before.replace(BROKEN, FIXED, 1)
    checks = {
        "the -S flag is required": "python3 -S -m py_compile" in after,
        "the decision is the exit code": "Decide on the EXIT CODE" in after,
        "exit 0 stops the stage": "exit 0    -> the file compiles" in after,
        "a second command is forbidden": "Never run run_command again" in after,
        "the unsatisfiable line is gone": "If it prints nothing" not in after,
        "run_command still granted": "run_command" in after,
        "the locate_report field survives":
            after.count("{locate_report}") == before.count("{locate_report}"),
        "braces balanced": after.count("{") == after.count("}"),
        "it grew, it did not shrink": len(after) > len(before),
    }
    print("  after       :", len(after), "chars")
    print()
    for name, ok in checks.items():
        print("  %-36s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched.")
        print("  Enable to measure the P4 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD)
    print()
    print("RESULT: the edit stage can now terminate its own feedback loop.")
    print("Re-run Cell 83, then Cell 87 - the arm should print P4.")
    print("=" * 78)


_run()

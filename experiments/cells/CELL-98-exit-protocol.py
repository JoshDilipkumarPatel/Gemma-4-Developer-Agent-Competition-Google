# Cell 98 - TEACH THE EDIT STAGE HOW TO END. "Stop immediately" cannot be executed.
#
# THE TRACE. requests_6592 and requests_7433, D2:
#
#   [ 47.1s] run_command python3 -c "assert requests.codes.too_early == 425"
#   [ 47.3s] -> Success
#   [ 52.3s] "I have already verified it once. I'll just exit now."
#   [ 54.8s] "I've run the same command 3 times now. I'm confident."
#   [ 57.1s] "I'll stop now."
#   [107.9s] "I'll stop."
#
# Twenty-seven identical run_command calls, 33 tool calls, and the patch never changed.
# The intent was right on the first turn. The capability was absent.
#
# WHY. Cell 93 told the agent "exit 0 -> your change works. Your stage is FINISHED. Stop
# immediately." In ADK a sub-agent ends its turn by returning a message with NO tool
# calls; that is the only thing that hands control back. "Stop" is not an action -
# it is a phrase. Gemma 4 said it seven times while continuing to emit
# tool calls, because nothing described the mechanism of stopping.
#
# Third member of one family. Cell 86 said "if it prints nothing" about a command
# that always prints. Cell 78 tested "traceback" before "candidates" and called a
# working skill broken. Each keyed on a phrase where only an observable works.
# This one keys on intent where only a protocol works.
#
# WHAT THIS CELL ADDS. A block that defines ENDING as an observable:
#
#   "Ending is not saying you will stop. Ending is answering with no tool call."
#
# plus a ban on re-running a command that returned 0, and a rule for what to do
# when the model notices it is repeating itself.
#
# It does not change the verification logic. It only makes termination reachable.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

MARKER = "HOW TO END THIS STAGE"

BLOCK = (
    MARKER
    + chr(10) + chr(10) +
    "Ending is not saying you will stop. Ending is answering with no tool call. That"
    " is the only thing that hands control to the next stage."
    + chr(10) + chr(10) +
    "- The moment your check returns exit 0, your next turn is a short message with NO"
    " tool call. Not a plan to stop. An answer."
    + chr(10) +
    "- Never run the same command twice. If you have already seen exit 0 for it, you are"
    " done - answer."
    + chr(10) +
    "- If you notice you are about to repeat yourself, that is the signal: answer, with"
    " one sentence, and make no tool call."
    + chr(10) +
    "- A stage that answers without a tool call has finished and is graded. One that"
    " keeps calling tools until the budget dies is graded on whatever it has -"
    " usually nothing."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: make termination an action, not an intention")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")

    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the exit protocol is present. Nothing to do.")
        print("=" * 78)
        return

    after = before + BLOCK
    # Derived from BLOCK, never hand-written. Four separate cells in this project shipped a
    # check that tested wording the writer had since edited, so the check failed on a correct
    # change. A verification that tests the wrong string is worse than none.
    _lines = [line for line in BLOCK.split(chr(10)) if line.strip()]
    checks = {
        "every line of the block landed": all(line in after for line in _lines),
        "the marker is present": MARKER in after,
        "no submit_patch instruction added": "submit_patch" not in BLOCK,
        "the old body survives verbatim": after.startswith(before),
        "braces balanced": after.count("{") == after.count("}"),
        "it grew": len(after) > len(before),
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
        print("  Enable to measure the D3 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the stage now has a reachable way to finish.")
    print("Re-run Cell 83, then Cell 87 - the arm should print D3.")
    print("=" * 78)


_run()

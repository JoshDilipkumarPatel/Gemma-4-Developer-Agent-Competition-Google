# Cell 106 - FEWER, WIDER EDITS. Each edit_file round trip costs a whole turn.
#
# LEVER 1. rich_3052 produced 2,445 then 2,949 bytes across 7 to 8 edit_file calls in
# two arms, and in both it was killed by the clock preparing the next hunk.
# At 19.7 to 25 s a turn that is 140 to 200 s of a 270 s budget spent on
# serialising, not on thinking.
#
# edit_file already accepts a multi-line replacement: 6.2 gives exact, flexible
# and regex strategies over any span. Nothing requires one call per hunk. A class
# whose __init__, overloads and validator need the same new parameter can be
# changed in one or two blocks over the contiguous region, not eight.
#
# THE HONEST CAVEAT. A prompt change, and nine of those have failed to move
# resolution. What is different: the claim is mechanical and countable. If edit
# still emits 8 calls on rich_3052 the rule did nothing and should be reverted.
# If it emits 2 or 3, the task finishes inside the clock for the first time in 11 arms.
#
# Deliberately NOT folded into Cell 105 arm: both are prompts, and bundling
# them would make a moving score unattributable.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

MARKER = "FEWER, WIDER EDITS"

BLOCK = (
    MARKER
    + chr(10) + chr(10)
    + "Every edit_file call costs a whole turn. When one change touches several nearby"
    + " places in the same class - a new parameter on __init__, its overloads,"
    + " and the line that uses it - group them into one or two calls covering the"
    + " contiguous region, not one call each."
    + chr(10)
    + "edit_file takes a multi-line replacement. One call per hunk is not required."
    + chr(10)
    + "Eight small calls will run out of clock before you reach the last one, and an"
    + " unfinished sequence leaves the file half-changed."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: group a multi-hunk change into one or two calls")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)
    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file    :", EDIT_MD)
    print("  before  :", len(before), "chars")
    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the grouped-edit rule is present. Nothing to do.")
        print("=" * 78)
        return
    after = before + BLOCK
    _lines = [l for l in BLOCK.split(chr(10)) if l.strip()]
    checks = {
        "every line landed": all(l in after for l in _lines),
        "it names the cost per call": "costs a whole turn" in after,
        "it says edit_file takes multi-line": "multi-line replacement" in after,
        "the old body survives": after.startswith(before),
        "it does not ban single-line edits": "only" not in BLOCK,
        "braces balanced": after.count("{") == after.count("}"),
        "parens balanced": after.count("(") == after.count(")"),
    }
    print("  after   :", len(after), "chars")
    print()
    for k, ok in checks.items():
        print("  %-40s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched.")
        print("=" * 78)
        return
    EDIT_MD.write_text(after, encoding="utf-8")
    assert EDIT_MD.read_text(encoding="utf-8") == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print("RESULT: a multi-hunk change costs two turns instead of eight.")
    print("=" * 78)


_run()

# Cell 110 - EDIT FIRST. The clock only has to cover edit_file.
#
# THE EVIDENCE IS A TASK THAT SCORED WITH NO TIME LEFT. fastapi_14873 in G6 was killed
# at 278 s - and RESOLVED, because 8.1 extracts the working tree with git diff whether
# or not submit_patch was ever called. The edit was already on disk when the clock ran
# out. The budget never had to cover verification.
#
# In G10 the same task died at 275.9 s with 0 bytes, because turns 14 to 18 went on a
# script before any edit was made.
#
# So the ordering constraint is not a preference. Under auto-extraction:
#
#   edit_file inside 270 s      -> the patch exists and can score
#   test inside 270 s           -> useful, optional
#   summary inside 270 s        -> irrelevant
#
# The current edit.md asks the stage to form a hypothesis, then edit, then verify.
# Nothing tells it that the edit is the only mandatory step, and nothing forbids
# spending the budget on investigation first. This cell says both.
#
# It is deliberately short. Every long prompt rule in this project has either been
# ignored or, in Cell 109 v1, actively harmful by naming the behaviour it forbade.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

MARKER = "THE EDIT COMES FIRST"

BLOCK = (
    MARKER
    + chr(10) + chr(10)
    + "Make the edit before you investigate anything further. The patch is taken from"
    + " the working tree at any point, so an edit that is on disk still scores even if"
    + " the clock ends before your test finishes - and an edit you never made scores"
    + " nothing, however much you learned."
    + chr(10)
    + "Order: read the function, change it, then test it. Do not run experiments or"
    + " build anything before the source file is changed."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: the edit lands before anything else")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)
    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file    :", EDIT_MD)
    print("  before  :", len(before), "chars")
    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the ordering rule is present. Nothing to do.")
        print("=" * 78)
        return
    after = before + BLOCK
    _lines = [l for l in BLOCK.split(chr(10)) if l.strip()]
    checks = {
        "every line landed": all(l in after for l in _lines),
        "it comes before investigation": "before you investigate" in after,
        "it names the order": "read the function, change it, then test it" in after,
        "it explains why an early edit still scores": "still scores" in after,
        "it does not forbid testing": "then test it" in after,
        "the old body survives": after.startswith(before),
        "no submit_patch instruction": "submit_patch" not in BLOCK,
    }
    print("  after   :", len(after), "chars")
    print()
    for k, ok in checks.items():
        print("  %-44s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched. G11 stays staged.")
        print("=" * 78)
        return
    EDIT_MD.write_text(after, encoding="utf-8")
    assert EDIT_MD.read_text(encoding="utf-8") == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print("RESULT: the stage is told the edit is the only mandatory step.")
    print("=" * 78)


_run()

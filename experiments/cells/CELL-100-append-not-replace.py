# Cell 100 - APPEND, DO NOT REPLACE. And verify you did not break what was there.
#
# GROUND TRUTH. The task data ships the gold patch for every public task. Two of
# the three RIGHT REGION probes are ONE-LINE changes:
#
#   requests_6592   425: ("unordered_collection", "unordered"),
#                -> 425: ("unordered_collection", "unordered", "too_early"),
#
#   requests_7205   -            if _netrc:
#                   +            if _netrc and any(_netrc):
#
# The agent produced 579 and 503 bytes: 15-20 changed lines against
# a gold of one. Across five trees the byte counts were identical, so
# the output is deterministic - a fixed prior, not exploration.
#
# WHY ITS OWN CHECK MISSED IT. For 6592 it asserted codes.too_early == 425,
# and that passed - which is true after a REPLACEMENT as well as an append,
# because the assertion only tests the NEW name. The task's real test checks six names:
#
#   get("TOO_EARLY")  get("too_early")  get("UNORDERED")
#   get("unordered")  get("UNORDERED_COLLECTION")  get("unordered_collection")
#
# Four are pre-existing. A replacement passes two and fails four.
# So this is not information and not the dual-interface point:
# LookupDict.get() checks __dict__ first and the two cannot diverge.
# It is a REGRESSION the agent introduced, half-verified.
#
# WHAT THIS CELL ADDS. Two rules, both taken from the gold patches rather than invented:
#
#   1  When the target is a mapping, tuple, list, dict or a condition, ADD to it. Do not
#      rewrite it. The change is one line and it leaves every existing entry in place.
#   2  Verify the OLD names. If you added a key, assert that keys already
#      present still answer the same way - a test of only the new behaviour
#      cannot detect the regression you caused.
#
# The useful part of the Agensh reading: a record of FAILURE stops the next
# worker repeating a rejected attempt. Here the attempt is deterministic, so
# writing the anti-pattern into the prompt is the whole mechanism.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

MARKER = "ADD TO WHAT IS THERE. DO NOT REPLACE IT"

BLOCK = (
    MARKER
    + chr(10) + chr(10) +
    "- If the change adds a name, key, flag or condition to something that"
    " already exists, ADD to it. Do not rewrite it."
    + chr(10) +
    "  a tuple gains one element:   (a, b)  ->  (a, b, c)"
    + chr(10) +
    "  a condition gains one term:  if x:   ->  if x and y:"
    + chr(10) +
    "- Keep every existing entry. Replacing the line looks like a fix and"
    " silently deletes the names that were already there."
    + chr(10) +
    "- When you verify, check the old names too. An assertion that only"
    " tests what you added cannot detect what you removed."
    + chr(10) +
    "  If you added a key, assert two pre-existing keys still answer."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: append, and verify the old names")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")

    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the append rule is present. Nothing to do.")
        print("=" * 78)
        return

    after = before + BLOCK

    # derived from BLOCK so the checks cannot drift from the text they verify
    _lines = [line for line in BLOCK.split(chr(10)) if line.strip()]
    # ONLY derived and structural checks. Hand-written ones have now failed five separate
    # times in this project because a tidy pass changed the wording they looked for - a
    # verification that tests the wrong string is worse than no verification at all.
    _lines = [line for line in BLOCK.split(chr(10)) if line.strip()]
    checks = {
        "every line of the block landed": all(line in after for line in _lines),
        "the marker is present": MARKER in after,
        "the old body survives verbatim": after.startswith(before),
        "no submit_patch instruction added": "submit_patch" not in BLOCK,
        "braces balanced": after.count("{") == after.count("}"),
        "it grew": len(after) > len(before),
    }
    print("  after    :", len(after), "chars")
    print()
    for name, ok in checks.items():
        print("  %-42s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched.")
        print("  Enable to measure the H1 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the stage is told to append and re-check what was already there.")
    print("Re-run Cell 83, then Cell 87 - the arm should print H1.")
    print("=" * 78)


_run()

# Cell 91 - LOCATE BUDGET CAP. Protect the edit stage's share of the 30 calls.
#
# THE DEFECT. In P3, four tasks spent every tool call in the locate stage and handed the
# edit stage a budget of zero. The trace shows edit_agent opening a file and being
#
#   [242.9s] (edit_agent) read_file (rich/console.py)
#   [242.9s] (edit_agent) BudgetExceeded: Tool call budget exhausted (30 calls)
#
# Those four are rich_3061, rich_3470, rich_4079 and fastapi_14099. On at least one
# localisation had already named the correct file and lines, so one call by edit_agent
# would have produced a patch. It could not make one.
#
# WHY THE CAP IS 15 AND NOT 8. A cap of 8 is the obvious guess and it is wrong. The five
# tasks that resolved in P3 needed this many calls before edit_agent ran at all:
#
#   rich_3882  5    rich_3043  5    rich_2725  9    rich_3006  10    rich_2943  14
#
# A cap of 8 cuts rich_2943 before it reports, and rich_2943 is one of the five
# resolutions. The gate requires zero regressions, so buying two and losing two
#
# 15 is the smallest round number that leaves every one of the five intact - the deepest
# needed 14 - while guaranteeing the edit stage at least 15 calls.
#
# WHAT THIS CANNOT DO. Eight of the twelve P3 budget deaths died on the clock at 270.9 s
# with 9-29 calls unused. A call cap cannot reach them; their problem is latency, not
# allocation. The ceiling for this change is the four call-exhausted tasks.
#
# This is a HYPOTHESIS, not a bug fix like Cell 90. Run it as its own arm.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
LOCATE_MD = AGENT_DIR / "prompts" / "locate.md"

CAP = 15

ANCHOR = "You must have chosen the file by call 8 and reported it by call 12"

BLOCK = (
    "- ALLOCATION. The task has 30 tool calls and the edit stage needs at least 15"
    " of them."
    + chr(10) +
    "- Make at most 15 calls here. On call 15, stop searching and report whatever"
    " you have."
    + chr(10) +
    "- Do NOT spend the whole budget here. Every call past 15 comes from the stage"
    " that writes the patch, and a better file is worth less than a patch."
    " editing the one you already have."
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("locate.md: allocate calls between the stages")
    print("=" * 78)
    if not LOCATE_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % LOCATE_MD)

    before = LOCATE_MD.read_text(encoding="utf-8")
    print("  file     :", LOCATE_MD)
    print("  before   :", len(before), "chars")

    if "ALLOCATION. The task has 30 tool calls" in before:
        print()
        print("  ALREADY CAPPED - nothing to do. This tree is the capped arm.")
        print("=" * 78)
        return
    if ANCHOR not in before:
        print()
        print("  x the anchor sentence is not present.")
        print("  locate.md is not the shape this cell expects. Check the arm in Cell 87.")
        print("=" * 78)
        return

    # Insert at the END OF THE LINE that contains the anchor, not immediately after the
    # anchor string. The anchor is a substring of a longer sentence ("... by call 12, and in
    # any case before 120 seconds elapse"), so splicing straight after it rips that sentence
    # in half and hands the agent a garbled instruction.
    _lines = before.split(chr(10))
    _target = next(i for i, line in enumerate(_lines) if ANCHOR in line)
    _lines[_target] = _lines[_target] + chr(10) + BLOCK
    after = chr(10).join(_lines)
    # Derived from BLOCK, not written by hand. Hand-written checks drift the moment the
    # wording is edited, and a verification that tests the wrong string is worse than none.
    checks = {
        "every bullet landed intact": all(
            line in after for line in BLOCK.split(chr(10)) if line.strip()
        ),
        "the original sentence survives": ANCHOR in after,
        "the tool list survives": "search_similar_code" in after,
        "the denial is still gone": "There is no graph tool here" not in after,
        "braces balanced": after.count("{") == after.count("}"),
        "it grew, it did not shrink": len(after) > len(before),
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
        print("  APPLY = False - locate.md is untouched.")
        print("  Enable as its own arm, after the py_compile fix has been measured.")
        print("=" * 78)
        return

    LOCATE_MD.write_text(after, encoding="utf-8")
    written = LOCATE_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", LOCATE_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: locate may use 15 calls and the edit stage keeps 15.")
    print("Re-run Cell 83 and Cell 87 before the panel.")
    print("=" * 78)


_run()

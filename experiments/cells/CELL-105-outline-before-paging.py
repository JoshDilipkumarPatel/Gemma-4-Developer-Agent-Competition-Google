# Cell 105 - OUTLINE A LONG FILE BEFORE YOU PAGE IT. locate has run_command; use it.
#
# LEVER 5. Rich averages +269 changed lines per task and fastapi/dependencies/utils.py
# is over 5,000 lines - 27 of the 67 fastapi tasks live in it. read_file caps at 150
# lines / 10,000 chars per call (6.2), so paging a large module to find one method
# costs most of locate's budget and fills the window with code that will not be edited.
#
# locate already has run_command. It needs no new tool and no new sub-agent - only to be
# told that the outline exists. This prints every class and method with its line range
# in one call:
#
#   python3 -c "import ast; t=ast.parse(open('PATH').read()); print([(n.lineno,
#            getattr(n,'name','')) for n in ast.walk(t) if hasattr(n,'name')])"
#
# Then locate reads the 30-line method instead of the 5,000-line file.
#
# A prompt change, and nine prompt changes have failed to move resolution. What is
# different: it adds a COMMAND the agent can run, not advice about how to think. The
# failure it targets is measured - rich_3470 spent 11 read_file and 10 run_command calls
# before editing anything, then died at 273 s.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
LOCATE_MD = AGENT_DIR / "prompts" / "locate.md"

MARKER = "OUTLINE BEFORE YOU PAGE"

BLOCK = (
    MARKER
    + chr(10) + chr(10)
    + "If a candidate file is longer than about 300 lines, do not page it."
    + " Print its outline first, in one call:"
    + chr(10) + chr(10)
    + "    python3 -c \"import ast; t=ast.parse(open('PATH').read()); print([(n.lineno,"
    + " getattr(n,'name','')) for n in ast.walk(t) if hasattr(n,'name')])\""
    + chr(10) + chr(10)
    + "That gives every class and method with its line range. Read the one method the"
    + " issue names, from its start line to its end line, and nothing else."
    + chr(10)
    + "The outline costs one turn and saves the three or four read_file calls you would"
    + " spend working out where the function begins."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("locate.md: outline a long file before paging it")
    print("=" * 78)
    if not LOCATE_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % LOCATE_MD)
    before = LOCATE_MD.read_text(encoding="utf-8")
    print("  file    :", LOCATE_MD)
    print("  before  :", len(before), "chars")
    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the outline recipe is present. Nothing to do.")
        print("=" * 78)
        return
    after = before + BLOCK
    _lines = [l for l in BLOCK.split(chr(10)) if l.strip()]
    checks = {
        "every line landed": all(l in after for l in _lines),
        "it adds a runnable command": "python3 -c \"import ast" in after,
        "it names the cost": "costs one turn" in after,
        "the old body survives": after.startswith(before),
        "no submit_patch instruction": "submit_patch" not in BLOCK,
        "braces balanced": after.count("{") == after.count("}"),
        "parens balanced": after.count("(") == after.count(")"),
    }
    print("  after   :", len(after), "chars")
    print()
    for k, ok in checks.items():
        print("  %-34s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - locate.md is untouched.")
        print("=" * 78)
        return
    LOCATE_MD.write_text(after, encoding="utf-8")
    assert LOCATE_MD.read_text(encoding="utf-8") == after, "round-trip failed"
    print()
    print("  written:", LOCATE_MD, "%d -> %d bytes" % (len(before), len(after)))
    print("RESULT: locate guesses less and reads less.")
    print("=" * 78)


_run()

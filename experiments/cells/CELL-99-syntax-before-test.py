# Cell 99 - CHECK SYNTAX BEFORE THE TEST. Cell 93 traded one guarantee for another.
#
# THE REGRESSION. rich_3052 in D3: 7 edits, 29 calls, 273.6 s, exit code 2.
# The seventh edit left an unclosed block, so pytest could not collect
# and the task scored COLLECTION. A patch existed; it could not run.
#
# WHY. The verification block has two generations:
#
#   Cell 86 + Cell 90   "run python3 -S -m py_compile, decide on the exit code"
#                       cheap, always runs, catches a broken file immediately
#   Cell 93             "run the single test that covers the change"
#                       semantic, 20-60 s, and useless if the file does not parse
#
# Cell 93 REPLACED the first with the second: bought a semantic check, paid with
# the syntax guarantee. On a task needing seven edits, the last landing malformed
# is exactly the case the cheap check existed for.
#
# THE FIX. Both, in that order, in one command:
#
#   python3 -S -m py_compile <file> && python3 -m pytest <test> -x -q
#
# The && is the mechanism. py_compile runs in about a second; if it
# fails, the test never runs and the agent sees a SyntaxError with the line
# number. If it passes, the test runs as before. One call, two guarantees.
#
# Fourth member of the family: run the cheap observable check before the
# expensive semantic one, because the expensive one cannot report on a
# file that will not load.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

# match the WHOLE original bullet, including its fallback line - replacing only the first two
# lines left "If no test covers it" orphaned after the new -S note
OLD = (
    "- Run the single test that covers what you changed:"
    + chr(10) +
    "  python3 -m pytest <test file that covers the changed code> -x -q"
    + chr(10) +
    '  If no test covers it: python3 -c "<a two-line assertion on the new behaviour>"'
)
NEW = (
    "- Run ONE command that checks syntax first, then the test, in that order:"
    + chr(10) +
    "  python3 -S -m py_compile <the file you edited> && python3 -m pytest <test> -x -q"
    + chr(10) +
    "- The && matters. py_compile costs a second and catches a file that no"
    " longer parses; if it fails the test never runs, and you get the"
    " SyntaxError with the line number instead of a collection error."
    + chr(10) +
    "- -S is required: it stops python reading .pth files, which print an"
    " nvidia_cutlass_dsl error on every start."
    + chr(10) +
    '  If no test covers the change, drop the pytest half: python3 -c "<assertion>"'
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: syntax before semantics")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")

    if "py_compile <the file you edited> &&" in before:
        print()
        print("  ALREADY APPLIED - the combined check is present. Nothing to do.")
        print("=" * 78)
        return
    if OLD not in before:
        print()
        print("  x the pytest bullet from Cell 93 is not present.")
        print("  This cell expects the Cell 93 block. Check the arm in Cell 87.")
        print("=" * 78)
        return

    after = before.replace(OLD, NEW, 1)

    # derived from NEW so the checks cannot drift from the text they verify
    _lines = [line for line in NEW.split(chr(10)) if line.strip()]
    checks = {
        "every line of the new block landed": all(line in after for line in _lines),
        "py_compile runs before pytest":
            after.index("py_compile <the file you edited> &&")
            < after.index("-m pytest <test>"),
        "the && guard is present": " && python3 -m pytest" in after,
        "the old bullet is gone": OLD not in after,
        "the exit-code rule survives": "Decide on the EXIT CODE" in after,
        "the exit protocol survives": "HOW TO END THIS STAGE" in after,
        "problem_description survives": "{problem_description}" in after,
        "no submit_patch instruction added": "submit_patch" not in NEW,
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
        print("  Enable to measure the F1 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: a broken file is reported in a second, not as a collection error.")
    print("Re-run Cell 83, then Cell 87 - the arm should print F1.")
    print("=" * 78)


_run()

# Cell 80 - PHASE 3 INTERVENTION 1: the edit prompt gets a diagnosis, not just rules.
#
# EVIDENCE, from the nine measurable tasks' gold patches (measured 2026-10-21):
#
#   total changed lines      94        median per task   4
#   single-file              9 of 9    single-hunk       8 of 9
#   pure insertions          0 of 9    five lines or less  6 of 9
#
#   GUARD/WIDEN  3  "if x" -> "if x and y"   rich_3470, requests_7205, requests_7502
#   ORDER        2  move a line or block     rich_2725, requests_7328
#   ARGUMENT     1  add a kwarg at a call    rich_3882
#   BRANCH       1  restructure an if/else   rich_4079
#   FEATURE      2  add a class + import     rich_3782, rich_3521
#
# The shipped edit.md is procedure only: which tools to call, what not to touch. It never
# says what a correct fix looks like, so the agent rewrites a function body when six of
# nine answers are one line.
#
# THIS CELL INSERTS A SECTION. It does not rewrite the file. Cell 86 also edits edit.md,
# and a wholesale write here would silently erase its py_compile protocol - the same
# class of defect as a prompt denying a tool the agent holds.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
TARGET = AGENT_DIR / "prompts" / "edit.md"

MARKER = "WHAT THE FIX USUALLY IS"
ANCHOR = "Edit the library file named in {locate_report}. Do not search. Do not submit."

SECTION = """
WHAT THE FIX USUALLY IS

Across the bug fixes this agent is graded on, the change is small and local: median four
changed lines, one file, one hunk, and never a pure insertion. Six of nine are five lines
or fewer. Try the smallest change first, in this order:

1. GUARD      extend or tighten one condition.
              "if x:" becomes "if x and y:" or "if x or hasattr(a, 'b'):"
2. ARGUMENT    add a keyword argument at a call that already exists.
              "f(a)" becomes "f(a, flag=True)"
3. ORDER       move a line or a block above or below its neighbour. Same statements.
4. BRANCH      rewrite an if/else whose two arms handle cases the same way.
5. FEATURE     only when the issue names something absent: add the import, the class and
              the call. Rarest and largest. Do this last.

If you are about to rewrite a whole function body, stop and check whether 1 to 4 covers
it. A rewrite is almost never the answer.
"""

if not TARGET.is_file():
    raise SystemExit("no %s - run Cell 44e first" % TARGET)

before = TARGET.read_text(encoding="utf-8")

def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 74)
    print("edit prompt: fix-shape prior")
    print("=" * 74)
    print("  file    :", TARGET)
    print("  before  :", len(before), "chars")

    if MARKER in before:
        print("  the section is already present - nothing to do")
        print("=" * 74)
        return
    if ANCHOR not in before:
        print("anchor absent - edit.md differs from expected")
        return

    after = before.replace(ANCHOR, ANCHOR + chr(10) + SECTION, 1)
    print("  after   :", len(after), "chars")
    print("  fields  :", before.count("{locate_report}"), "->", after.count("{locate_report}"))
    assert after.count("{locate_report}") == before.count("{locate_report}"), "field count changed"
    assert after.count("{") == after.count("}"), "unbalanced braces"

    if not APPLY:
        print()
        print("  APPLY = False - edit.md is untouched.")
        print("  Enable only when this is the ONE change being measured against the last panel.")
        print("=" * 74)
    else:
        TARGET.write_text(after, encoding="utf-8")
        written = TARGET.read_text(encoding="utf-8")
        assert written == after, "round-trip failed"
        print("  written :", TARGET)
        print()
        print("RESULT: the edit stage now carries a prior about fix size and shape.")
        print("Re-run Cell 83 PREFLIGHT before the panel.")
        print("=" * 74)


_run()

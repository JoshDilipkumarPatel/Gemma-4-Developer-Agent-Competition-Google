# Cell 121 - THE PROMPT. Rewrite edit.md from the original, not from the patches.
#
# THE MEASUREMENT THAT MOTIVATES THIS. prompts/edit.md started at 423 bytes in the
# starter kit. It is now 2,445 - five point eight times larger - and every byte was added
# by a cell that measured no gain in resolved count. Seventeen arms, zero movement.
#
# Growth alone would not be fatal. The problem is that the additions CONTRADICT each other:
#
#   "If the change depends on the line above or below it, read that too."
#   "Read only the start_line to end_line ... Do not read from line 1."
#
#   "never a pure insertion"
#   "add the import, the class and the call."
#
# A 31B INT4 model reading both spends thinking tokens reconciling them, and thinking
# tokens are the clock: 2,048 of them cost 58 seconds per turn. Contradiction is not a
# style problem here. It is a latency problem and a correctness problem at once.
#
# So this goes back to the original's SHAPE - one job, four rules, no ambiguity - and adds
# exactly three things the original never said:
#
#   1. THE BAR. "Leave the tests that already exist around this file passing." The grader
#      scores FAIL_TO_PASS plus PASS_TO_PASS. No prompt in this project has ever mentioned
#      the second half. Twelve tasks reached the right region and failed on the patch.
#
#   2. THE DAMAGE SHAPES. Rename, signature change, removed name. Those are the three
#      forms collateral damage took in our own traces, not a guess about what models do.
#
#   3. AN AMBITIOUS GOAL. The old prompt said "median four changed lines", which tells the
#      model the work is easy. This says what the change must ACHIEVE instead.
#
# It keeps the original's four safety rules verbatim: no searching, no file creation, no
# touching tests, no touching pytest.ini or conftest.py. Those are what kept our patches
# clean of scratch files in the multi-agent tree.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
PROMPT = AGENT_DIR / "prompts" / "edit.md"
MARK = "## The bar"

EDIT_MD = chr(10).join([
    "# Fix the file you were given",
    "",
    "{problem_description}",
    "",
    "{locate_report}",
    "",
    "Edit the library file named in the report. Make the change the issue describes.",
    "",
    "- Read start_line to end_line. If the change depends on the line above or below it,",
    "  read that too.",
    "- Use edit_file with a small unique old_string.",
    "- Do not create a file.",
    "- Never create, modify, or delete anything under tests/, any test_*.py, any *_test.py,",
    "  pytest.ini, or conftest.py.",
    "",
    "## The bar",
    "",
    "Your change must make the reported behaviour correct AND leave the tests that already",
    "exist around this file passing. Those tests are graded. If your change renames a",
    "function, alters a signature or default, or removes a name that was already there,",
    "something else breaks - and that is a failure, not a trade-off.",
    "",
    "Additive beats tidy. If a guard on the input does it, write the guard. If one key is",
    "missing from a mapping, add the key and disturb nothing else.",
    "",
    "## How to end",
    "",
    "Check the file parses:",
    "",
    "    python3 -S -m py_compile PATH",
    "",
    "If it parses, answer in one sentence and make no tool call. Do not run the test",
    "suite. Do not submit. Ending is a reply with no tool call, not a plan to stop.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("the prompt: edit.md rebuilt from the original")
    print("=" * 78)
    if not PROMPT.is_file():
        raise SystemExit("run Cell 44e first - prompts/edit.md is missing")
    before = PROMPT.read_text(encoding="utf-8")
    print("  before: %d chars, braces %d/%d"
          % (len(before), before.count("{"), before.count("}")))
    if MARK in before:
        print()
        print("  ALREADY APPLIED - edit.md carries the bar already.")
        print("=" * 78)
        return
    checks = {
        "exactly two brace pairs": EDIT_MD.count("{") == 2 and EDIT_MD.count("}") == 2,
        "the issue is injected": "{problem_description}" in EDIT_MD,
        "the locate report is injected": "{locate_report}" in EDIT_MD,
        "it states the PASS_TO_PASS bar": "Those tests are graded." in EDIT_MD,
        "it names the damage shapes": "renames a" in EDIT_MD and "signature" in EDIT_MD,
        "it keeps the no-file rule": "Do not create a file." in EDIT_MD,
        "it keeps the test-file ban": "Never create, modify, or delete" in EDIT_MD,
        "it forbids the full suite": "Do not run the test" in EDIT_MD,
        "it ends with the exit protocol": "no tool call" in EDIT_MD,
        "no low bar survives": "median four" not in EDIT_MD,
        "it is shorter than what it replaces": len(EDIT_MD) < len(before),
    }
    for k, ok in checks.items():
        print("  %-42s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    print()
    print("  after: %d chars (was %d, %.1f%% smaller)"
          % (len(EDIT_MD), len(before), 100.0 * (1 - len(EDIT_MD) / len(before))))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return
    PROMPT.write_text(EDIT_MD, encoding="utf-8")
    print()
    print("  written: prompts/edit.md")
    print("RESULT: one job, four rules, one bar, no contradictions.")
    print("=" * 78)


_run()

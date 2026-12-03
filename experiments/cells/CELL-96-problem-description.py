# Cell 96 - GIVE THE EDIT STAGE THE BUG REPORT. Measured: 3 RIGHT REGION across 7 runs.
#
# THE DEFECT. edit.md references {locate_report} three times and {problem_description}
# zero times. It reads:
#
#   "Edit the library file named in {locate_report}. Do not search. Do not submit."
#
#   "- Read only the start_line to end_line named in {locate_report}."
#   "- Use edit_file with a small unique old_string. Do not create a file."
#
# So edit_agent is told WHERE and never WHAT. It has never seen the issue text.
#
# WHY IT CANNOT SEE IT IN HISTORY. HARNESS_README 5.1 says session.state carries
# problem_description, and 7.2 sets EventsCompactionConfig(compaction_interval=15,
# event_retention_size=5). Locate runs 15-30 turns. By the time edit_agent starts,
# the user message is compacted away and only five events survive. The issue
# text is gone from context.
#
# But 5.1 says explicitly: "Because Google ADK automatically interpolates
# {variable_name} placeholders in LlmAgent.instruction from session.state, sub-agent
# instructions can reference {problem_description} directly."
#
# So the fix is one interpolation: the issue text in front of the stage that has
# to act on it, regardless of what compaction did to the history.
#
# THE THREE TASKS THIS SHOULD REACH. All three have patched the right file and the wrong
# lines in EVERY run so far:
#
#   requests_6592  the issue is "425 is Too Early per RFC 8470, add too_early to
#                  requests.codes". The gold patch is one tuple: one word, "too_early".
#                  Without the issue, that word exists nowhere the agent looks.
#   requests_7205  issue: "an empty .netrc entry raises TypeError". Gold:
#                  a two-line guard. Nothing in utils.py says ".netrc can be empty".
#   requests_7433  the issue is "a body with custom __getattr__ fails the Iterable check".
#                  Gold: one isinstance. Nothing in models.py names __getattr__.
#
# Each is a 1-2 line fix: unguessable from code alone, trivial from the issue.
# That is what RIGHT REGION with a failing test looks like.
#
# WHAT THIS DOES NOT DO. No reasoning protocol - Cell 92 tried that and
# measured 4/10 against P3's 5/10, because asking for three written answers slowed every call.
# No submit_patch instruction: that tool belongs to verify_agent,
# not in this agent's tool list. It adds one field and nothing else.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"

MARKER = "The defect you are fixing is described below"

HEADER = (
    MARKER + "."
    + chr(10) + chr(10) +
    "{problem_description}"
    + chr(10) + chr(10) +
    "The report below names where to look. Your job is the change that makes it true."
    + chr(10) + chr(10) +
    "{locate_report}"
    + chr(10) + chr(10) +
    "Read the range in the report. If the change depends on the line above or"
    " below it, read that too. Make the smallest change that turns behaviour into"
    " the behaviour the issue describes. Then stop."
    + chr(10) + chr(10)
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.md: interpolate {problem_description}")
    print("=" * 78)
    if not EDIT_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_MD)

    before = EDIT_MD.read_text(encoding="utf-8")
    print("  file     :", EDIT_MD)
    print("  before   :", len(before), "chars")
    print("  problem_description referenced:", before.count("{problem_description}"))
    print("  locate_report referenced      :", before.count("{locate_report}"))

    if MARKER in before:
        print()
        print("  ALREADY APPLIED - the issue text is interpolated. Nothing to do.")
        print("=" * 78)
        return

    after = HEADER + before
    checks = {
        "problem_description is interpolated": "{problem_description}" in after,
        "it is interpolated exactly once": after.count("{problem_description}") == 1,
        "locate_report still interpolated": "{locate_report}" in after,
        # HEADER contributes exactly one {locate_report}; the body must contribute the rest
        "locate_report grew by exactly one":
            after.count("{locate_report}") == before.count("{locate_report}") + 1,
        "no submit_patch instruction added": "submit_patch" not in HEADER,
        "the old body survives verbatim": after.endswith(before),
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
        print("  Enable to measure the D1 arm.")
        print("=" * 78)
        return

    EDIT_MD.write_text(after, encoding="utf-8")
    written = EDIT_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the edit stage now receives the issue it is asked to fix.")
    print("Re-run Cell 83, then Cell 87 - the arm should print D1.")
    print("=" * 78)


_run()

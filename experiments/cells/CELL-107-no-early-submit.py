# Cell 107 - TAKE THE EARLY EXIT BACK OFF THE EDIT STAGE. Measured, not guessed.
#
# Cell 103 gave edit_agent submit_patch. G3 then measured on the ten rich tasks:
#
#   edited at all      6/10 -> 9/10   three tasks that had never patched, patched
#   budget deaths      4     ->  1
#   resolved           5/10  ->  5/10     unchanged
#   right file wrong region  1 -> 4
#
#   rich_3052          2,949 B / 8 hunks -> 680 B / 2 hunks
#
# That last line is the diagnosis. rich_3052 patch in G3 is the __init__ signature
# plus the attribute assignment - the first two hunks of eight. check_choice, the
# overloads and the cls(...) call are missing. The gold patch is all eight.
#
# Cell 103 gave the edit stage an exit that fires as soon as one edit compiles.
# It takes that exit instead of finishing. Coverage improved because tasks now
# submit something before the clock; completeness fell because that something
# is the first hunk.
#
# This removes submit_patch from edit.yaml and restores the description. It keeps
# the graph tools and the isolated context - the two changes that plausibly caused
# the coverage gain without the one that caused the truncation.
#
# verify_agent still has submit_patch, so a patch is still submitted, by the
# stage that waits for the agent to finish rather than one that can leave early.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_YAML = AGENT_DIR / "sub_agents" / "edit.yaml"

TOOL = "  - submit_patch" + chr(10)
OLD_DESC = "Searches nothing; submits its own verified patch."
NEW_DESC = "Searches nothing; returns when the edit is complete."


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.yaml: withdraw the early submit exit")
    print("=" * 78)
    if not EDIT_YAML.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_YAML)
    before = EDIT_YAML.read_text(encoding="utf-8")
    print("  file    :", EDIT_YAML)
    print("  before  :", len(before), "chars")
    for line in before.splitlines():
        if line.startswith("  - ") or line.startswith("description"):
            print("      " + line)
    if TOOL not in before:
        print()
        print("  ALREADY APPLIED - edit_agent has no submit_patch. Nothing to do.")
        print("=" * 78)
        return
    after = before.replace(TOOL, "")
    if OLD_DESC in after:
        after = after.replace(OLD_DESC, NEW_DESC)
    checks = {
        "submit_patch is gone from edit": "submit_patch" not in after,
        "the graph tools survive": "get_code_neighbors" in after,
        "the tool list is still non-empty": after.count("  - ") >= 3,
        "run_command survives": "  - run_command" in after,
        "the instruction include survives": "instruction: !include" in after,
        "output_key survives": "output_key: edit_report" in after,
        "the description no longer offers to submit": OLD_DESC not in after,
        "no duplicate tool entries":
            len([l for l in after.splitlines() if l.startswith("  - ")])
            == len(set(l for l in after.splitlines() if l.startswith("  - "))),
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
        print("  APPLY = False - edit.yaml is untouched. G8 stays staged.")
        print("=" * 78)
        return
    EDIT_YAML.write_text(after, encoding="utf-8")
    assert EDIT_YAML.read_text(encoding="utf-8") == after, "round-trip failed"
    print()
    print("  written:", EDIT_YAML, "%d -> %d bytes" % (len(before), len(after)))
    print("RESULT: edit returns when it is done, not when it can leave.")
    print("Re-run Cell 83, then Cell 87 - the arm should print G8.")
    print("=" * 78)


_run()

# Cell 102 - ISOLATE THE EDIT CONTEXT. The harness supports it; not used before.
#
# HARNESS_README 2.3, LlmAgent fields:
#
#   "include_contents": controls whether conversation history is passed
#    to the agent."
#
# All three sub-agents omit it, so all three run with default: the full history.
# edit_agent therefore starts its turn holding everything locate did: 15 to 30 turns of
# reading, grepping and a stale reproduction, compacted by EventsCompactionConfig
# (compaction_interval=15, event_retention_size=5) into five surviving events.
#
# That history is now REDUNDANT and it is not free. Cell 96 put the two things the edit
# stage actually needs into its instruction:
#
#   {problem_description}   the issue text
#   {locate_report}         the file, symbol and line range
#
# The rest is locate's search trace: paths it rejected, the greps
# that returned nothing, a candidate it then discarded. On a 32k window
# that competes for attention, and compaction has already mangled it.
#
# This is what the harness field is for, and what Agensh does with a
# worker handed a task: the sub-task and the shared findings, not the
# whole organisational transcript.
#
# Not a prompt change: it changes what the model is shown, not what it is told.
# The first arm that touches the agent graph rather than its words.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EDIT_YAML = AGENT_DIR / "sub_agents" / "edit.yaml"

MARKER = 'include_contents: "none"'

LINE = 'include_contents: "none"'

def _k(line):
    """The YAML key of a top-level line."""
    return line.split(":")[0].strip()


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("edit.yaml: pass no conversation history to the edit stage")
    print("=" * 78)
    if not EDIT_YAML.is_file():
        raise SystemExit("no %s - run Cell 44e first" % EDIT_YAML)

    before = EDIT_YAML.read_text(encoding="utf-8")
    print("  file     :", EDIT_YAML)
    print("  before   :", len(before), "chars")
    print("  fields   :", ", ".join(
        _k(l) for l in before.splitlines() if ":" in l and not l.startswith(" ")
    ))

    if MARKER in before:
        print()
        print("  ALREADY APPLIED - history is already withheld. Nothing to do.")
        print("=" * 78)
        return

    # insert after output_key so the field order stays readable, else at the end
    lines = before.splitlines()
    at = next((i for i, l in enumerate(lines) if l.startswith("output_key:")), None)
    if at is not None:
        lines.insert(at + 1, LINE)
        after = chr(10).join(lines) + (chr(10) if before.endswith(chr(10)) else "")
    else:
        after = before.rstrip() + chr(10) + LINE + chr(10)

    checks = {
        "the field is present": MARKER in after,
        "output_key survives": "output_key: edit_report" in after,
        "the instruction include survives":
            "instruction: !include ../prompts/edit.md" in after,
        "the tool list survives":
            after.count("- read_file") == before.count("- read_file"),
        "the model line survives": "gemma-4-31b-it-qat-w4a16-ct" in after,
        "no other agent is touched": "locate_agent" not in after,
        "it grew by one line": len(after.splitlines()) == len(before.splitlines()) + 1,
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
        print("  APPLY = False - edit.yaml is untouched.")
        print("  Enable to measure the G2 arm.")
        print("=" * 78)
        return

    EDIT_YAML.write_text(after, encoding="utf-8")
    written = EDIT_YAML.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", EDIT_YAML, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: edit_agent sees its instruction only - the issue and the report.")
    print("Re-run Cell 83, then Cell 87 - the arm should print G2.")
    print("=" * 78)


_run()

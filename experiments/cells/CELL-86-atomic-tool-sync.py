# Cell 86 - ATOMIC TOOL/PROMPT SYNC. Three edits, all or none.
#
# Measured defects in the shipped tree:
#
#   prompts/locate.md L6  "You have read_file, run_command and search_similar_code.
#                         There is no graph tool here."   <- denies a declared tool
#   sub_agents/edit.yaml  tools: read_file, edit_file      <- no feedback loop at all
#   prompts/edit.md       "You cannot run commands, tests, or shell scripts"  <- denies
#                         the tool this cell is about to grant
#
# These cannot be applied one at a time. Granting run_command to edit_agent while edit.md
# says "you cannot run commands" would recreate the exact contradiction that locate.md has
# carried. The three land together or none do.
#
# ORDER MATTERS AGAINST CELL 80: Cell 80 also edits prompts/edit.md. This cell is surgical
# (it replaces one sentence), so Cell 80 can run before or after it. Cell 80 was changed to
# insert rather than overwrite for the same reason.
import pathlib

APPLY = True

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
LOCATE_MD = AGENT_DIR / "prompts" / "locate.md"
EDIT_MD = AGENT_DIR / "prompts" / "edit.md"
EDIT_YAML = AGENT_DIR / "sub_agents" / "edit.yaml"

DENIAL = "You have read_file, run_command and search_similar_code. There is no graph tool here."
HONEST = "You have read_file, run_command and search_similar_code."

OLD_EDIT_LINE = (
    "- You have exactly two tools: read_file and edit_file. You cannot run commands, "
    "tests, or shell scripts; do not try. The reproduction in {locate_report} was already "
    "run by the previous stage."
)
NEW_EDIT_LINE = (
    "- You have read_file, edit_file and run_command."
    + chr(10) +
    "- Do NOT run pytest, unittest or the test suite. The reproduction in {locate_report} "
    "was already run by the previous stage."
    + chr(10) +
    "- Immediately after edit_file, run exactly one check: "
    "python3 -m py_compile <the file you edited>"
    + chr(10) +
    "- If that prints SyntaxError or IndentationError, use edit_file once more to repair "
    "the malformed line, then finish."
    + chr(10) +
    "- If it prints nothing, your stage is finished. Stop immediately."
)


def _run():
    """Body, so the expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("ATOMIC TOOL/PROMPT SYNC")
    print("=" * 78)

    missing = [p.name for p in (LOCATE_MD, EDIT_MD, EDIT_YAML) if not p.is_file()]
    if missing:
        raise SystemExit("missing files: %s - run Cell 44e (and Cell 44c for edit.yaml)" % missing)

    locate_text = LOCATE_MD.read_text(encoding="utf-8")
    edit_text = EDIT_MD.read_text(encoding="utf-8")
    yaml_text = EDIT_YAML.read_text(encoding="utf-8")

    print("  locate.md  : denial present =", DENIAL in locate_text)
    print("  edit.md    : two-tool line present =", OLD_EDIT_LINE in edit_text)
    print("  edit.yaml  : run_command present =", "run_command" in yaml_text)

    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return

    # Is the DESIRED end state already in place? On a second run the anchors are gone
    # precisely because the first run consumed them, so absence is success, not failure.
    # Require the CORRECT state, not merely the absence of the wrong one. A corrupted
    # locate.md also lacks the denial, and "already applied" would be a lie about it.
    applied = {
        "locate.md denies nothing and keeps its tools":
            "no graph tool" not in locate_text.lower()
            and "search_similar_code" in locate_text
            and "read_file" in locate_text,
        "edit.md grants run_command and keeps its field": "run_command" in edit_text,
        "edit.md carries the py_compile check": "py_compile" in edit_text,
        "edit.yaml grants run_command and keeps edit_file":
            "run_command" in yaml_text and "edit_file" in yaml_text,
    }
    if all(applied.values()):
        print()
        print("  ALREADY APPLIED - all three files are in the intended state:")
        for name in applied:
            print("    ok  ", name)
        print()
        print("Nothing to do. This is success, not a failure.")
        print("=" * 78)
        return

    # Not applied, but the anchors it would edit are missing: the tree is not what this
    # cell expects. Report it plainly and stop - do not look like a crash.
    problems = []
    if DENIAL not in locate_text:
        problems.append("locate.md is neither the shipped text nor the synced text")
    if OLD_EDIT_LINE not in edit_text:
        problems.append("edit.md is neither the shipped text nor the synced text")
    if problems:
        for item in problems:
            print("  x", item)
        print()
        print("  Refusing to act: the tree is not in either the before or the after state.")
        print("  Re-run Cell 44e and Cell 44c to restore the shipped tree, then this cell.")
        print("=" * 78)
        return

    # --- stage all three in memory, then commit ---
    new_locate = locate_text.replace(DENIAL, HONEST, 1)
    new_edit = edit_text.replace(OLD_EDIT_LINE, NEW_EDIT_LINE, 1)

    if "run_command" not in yaml_text:
        new_yaml = yaml_text.replace(
            "tools:" + chr(10) + "  - read_file" + chr(10) + "  - edit_file",
            "tools:" + chr(10) + "  - read_file" + chr(10) + "  - edit_file" + chr(10) + "  - run_command",
            1,
        )
    else:
        new_yaml = yaml_text

    # --- verify everything before touching disk ---
    checks = {
        "locate.md no longer denies the tool": "no graph tool" not in new_locate.lower(),
        "locate.md keeps its tool list": "search_similar_code" in new_locate,
        "edit.md grants run_command": "run_command" in new_edit,
        "edit.md no longer forbids commands": "You cannot run commands" not in new_edit,
        "edit.md requires py_compile": "py_compile" in new_edit,
        "edit.yaml grants run_command": "run_command" in new_yaml,
        "edit.yaml keeps edit_file": "edit_file" in new_yaml,
        "edit.md field count unchanged": new_edit.count("{locate_report}") == edit_text.count("{locate_report}"),
        "edit.md brace balance": new_edit.count("{") == new_edit.count("}"),
    }
    print()
    for name, ok in checks.items():
        print("  %-46s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    LOCATE_MD.write_text(new_locate, encoding="utf-8")
    EDIT_MD.write_text(new_edit, encoding="utf-8")
    EDIT_YAML.write_text(new_yaml, encoding="utf-8")

    print()
    print("  written:")
    print("    locate.md %d -> %d bytes" % (len(locate_text), len(new_locate)))
    print("    edit.md   %d -> %d bytes" % (len(edit_text), len(new_edit)))
    print("    edit.yaml %d -> %d bytes" % (len(yaml_text), len(new_yaml)))
    print()
    print("RESULT: the agent is told about exactly the tools it holds, and the edit stage can")
    print("see its own syntax errors. Re-run Cell 83 PREFLIGHT before the panel.")
    print("=" * 78)


_run()

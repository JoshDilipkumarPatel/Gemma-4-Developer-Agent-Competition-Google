# Cell 103 - DECLARE THE GRAPH TOOLS, AND LET EDIT SUBMIT. Capability, not instruction.
#
# LEVER A. HARNESS_README 6.3 binds three graph tools over pre-computed AST graphs and
# embeddings that ship with the evaluation data, keyed by commit. Section 5.2 item 6:
# the "Code Intelligence Tools" documentation is appended ONLY when those files are
# present AND the tools are declared across the agent hierarchy:
#
#   "lists only the graph/embedding tools actually declared"
#
# Declaring them costs nothing when the data is missing: the section never appears.
# And when it is present it buys the documentation, so no prompt edit is needed.
# That matters: every prompt edit in ten arms failed to move resolution.
#
# It targets a measured failure. rich_3470 spent 20 calls grepping _check_buffer,
# _enter_buffer, _exit_buffer, _render_buffer, __enter__ and __exit__, then died at
# 273 s with no patch. get_code_neighbors("Console.capture") returns callers,
# callees and the qualified node id with its file path, in one call.
# rich_3521, rich_3782 and rich_4079 die the same way, at 270 to 273 s, having
# never produced a patch in five attempts between them.
#
# locate already declares search_similar_code. The other two have never been
# declared on any agent.
#
# LEVER B. edit_agent runs py_compile && pytest (Cell 99) and sees the result, but
# has no submit_patch, so a verified fix must exit and let verify_agent run the
# same pytest again. submit_patch is free (6.1) and terminates the session.
# On rich_3052 - 8 hunks, 2,949 bytes, killed at 275 s preparing the
# next edit - that round trip is 30 to 50 s of a 270 s budget.
#
# verify_agent keeps submit_patch: this adds an exit, it does not remove one.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")

# tools to add per agent; search_similar_code is already on locate and is left alone
PLAN = {
    "locate.yaml": ["get_code_neighbors", "get_code_subgraph"],
    "edit.yaml": ["get_code_neighbors", "get_code_subgraph", "submit_patch"],
}


def _tools_block(lines):
    """Index of the tools list and the line range it spans."""
    start = None
    for i, line in enumerate(lines):
        if line.strip() == "tools:":
            start = i
            break
    if start is None:
        return None, None
    end = start + 1
    while end < len(lines) and lines[end].startswith("  - "):
        end += 1
    return start, end


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("declare the graph tools, and let the edit stage submit")
    print("=" * 78)

    todo = {}
    for name, wanted in PLAN.items():
        path = AGENT_DIR / "sub_agents" / name
        if not path.is_file():
            raise SystemExit("no %s - run Cell 44e first" % path)
        before = path.read_text(encoding="utf-8")
        lines = before.splitlines()
        start, end = _tools_block(lines)
        if start is None:
            raise SystemExit("%s has no tools: block" % name)
        present = [l.strip()[2:].strip() for l in lines[start + 1:end]]
        missing = [t for t in wanted if t not in present]
        todo[name] = (path, before, lines, start, end, present, missing)
        print("  %-12s has %-52s" % (name, ", ".join(present)))
        print("  %-12s needs %s" % ("", ", ".join(missing) if missing else "nothing"))

    if not any(t[6] for t in todo.values()):
        print()
        print("  ALREADY APPLIED - every tool is already declared. Nothing to do.")
        print("=" * 78)
        return

    print()
    for name, (path, before, lines, start, end, present, missing) in todo.items():
        if not missing:
            print("  %-12s unchanged" % name)
            continue
        new_lines = lines[:end] + ["  - " + t for t in missing] + lines[end:]
        after = chr(10).join(new_lines) + (chr(10) if before.endswith(chr(10)) else "")

        # The description is what the parent reads when it delegates, so it must
        # not promise that edit cannot submit. Do this BEFORE the checks, so
        # the checks verify the text that will actually be written.
        if "submit_patch" in missing and "Does not search or submit" in after:
            after = after.replace("Does not search or submit.",
                                  "Searches nothing; submits its own verified patch.")
            print("  %-12s description updated to match its new tools" % "")

        checks = {
            "every wanted tool is listed": all(
                t in [l.strip()[2:].strip()
                      for l in after.splitlines()] for t in missing),
            "the block grew by exactly the adds":
                after.count(chr(10) + "  - ")
                == before.count(chr(10) + "  - ") + len(missing),
            "the instruction include survives": "instruction: !include" in after,
            "the model line survives": "gemma-4-31b-it-qat-w4a16-ct" in after,
            "the name survives": ("name: " + name.split(".")[0] + "_agent") in after,
            "the description no longer denies submit":
                name != "edit.yaml" or "Does not search or submit" not in after,
            "no duplicate tool entries":
                len([l.strip() for l in after.splitlines() if l.startswith("  - ")])
                == len(set(l.strip() for l in after.splitlines()
                           if l.startswith("  - "))),
        }
        bad = [k for k, ok in checks.items() if not ok]
        why = "ok" if not bad else "FAILED: " + ", ".join(bad)
        print("  %-12s +%d tool(s) %s" % (name, len(missing), why))
        if bad:
            raise SystemExit("refusing to write %s: %s" % (name, ", ".join(bad)))

        if APPLY:
            path.write_text(after, encoding="utf-8")
            assert path.read_text(encoding="utf-8") == after, "round-trip failed"
            print("  %-12s written %d -> %d bytes" % ("", len(before), len(after)))

    if not APPLY:
        print()
        print("  APPLY = False - no yaml written.")
        print("  Enable to measure the G3 arm.")
        print("=" * 78)
        return

    print()
    print("RESULT: locate and edit can query the graph; edit can submit its own fix.")
    print("Re-run Cell 83, then Cell 87 - the arm should print G3.")
    print("  If the eval data has no graph for a repo, section 5.2 omits the")
    print("  documentation and the declaration is inert. It cannot make things worse.")
    print("=" * 78)


_run()

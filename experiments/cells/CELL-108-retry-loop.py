# Cell 108 - THE BIG CHANGE: GIVE THE AGENT A SECOND ATTEMPT AT THE PATCH.
#
# WHAT FOURTEEN ARMS SAY. The pipeline is clean - 9 of 10 tasks edited, 1 budget death,
# 0 collection errors, 5 of 5 canaries - and resolution has not moved from 5. The five
# failures are four RIGHT FILE WRONG REGION and one NO PATCH, with first edits at
# call 32, 29 and 31. Each task gets exactly ONE edit pass. When that pass is wrong the
# agent tests it, reads the failure, and cannot act on it: verify_agent has run_command
# and submit_patch and no edit_file.
#
# WHAT THE HARNESS ALREADY GIVES US.
#
# 2.3: "LoopAgent: Repeatedly executes sub_agents up to max_iterations, 1..500."
#
# 8.1: "Both explicit submit_patch() calls and the harness fallback run the exact same
# git commands ... git add -N . registers newly created untracked files ... so git diff
# includes both modifications AND newly created files."
#
# A patch therefore does not need submitting. The tree can loop and the harness reads
# the working directory when the budget ends. That is what makes a retry affordable:
# no submit, no termination, no handoff on the last turn.
#
#   SequentialAgent
#     locate_agent          find the file, the symbol and the line range
#     LoopAgent x2
#       edit_agent          edit; on iteration 2 it sees the failure below
#       check_agent         run the targeted test, report PASS or FAIL. no edit_file.
#
# WHY THIS AND NOT ANOTHER PROMPT. Nine arms tried to make the FIRST edit correct by
# adding words. None moved resolution. This changes the topology: a failed test now
# causes another edit attempt instead of being printed and abandoned. The failure signal
# the task already produces is finally wired to the only agent that can act on it.
#
# THE COST. A second iteration needs turns and the clock is 270 s - which is why
# this arm keeps Cell 105 - locate spends 16 to 20 read_file calls today and the second
# iteration has to come from there. It also removes include_contents from edit.yaml: an
# edit stage in a loop must see the failure it is looping on, so Cell 102 is reversed.
# Isolation bought 9/10 edited; isolation and retry are mutually exclusive.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

ROOT = chr(10).join([
    "name: swe_baseline_agent",
    "agent_class: SequentialAgent",
    "description: Locate the symbol, then edit and test in a bounded loop.",
    "sub_agents:",
    "  - config_path: sub_agents/locate.yaml",
    "  - config_path: sub_agents/fix_loop.yaml",
    "",
])

LOOP = chr(10).join([
    "name: fix_loop",
    "agent_class: LoopAgent",
    "max_iterations: 2",
    "description: Edit, test, and retry once with the failure in view.",
    "sub_agents:",
    "  - config_path: sub_agents/edit.yaml",
    "  - config_path: sub_agents/check.yaml",
    "",
])

CHECK_YAML = chr(10).join([
    "name: check_agent",
    "description: Runs the targeted test and reports PASS or FAIL. Never edits.",
    "model: " + MODEL,
    "instruction: !include ../prompts/check.md",
    "disallow_transfer_to_parent: false",
    "disallow_transfer_to_peers: true",
    "tools:",
    "  - run_command",
    "  - get_status",
    "generate_content_config: !include ../configs/sampling.yaml",
    "",
])

CHECK_MD = chr(10).join([
    "# Check stage",
    "",
    "You do not edit. You run one test and report what it said.",
    "",
    "1. If the issue names a test, run it. Otherwise run the test file for the module"
    "   the previous stage changed:",
    "",
    "       python3 -m pytest <test file> -x -q 2>&1 | tail -40",
    "",
    "2. Report in exactly this form, on two lines:",
    "",
    "       RESULT: PASS",
    "       or",
    "       RESULT: FAIL",
    "       WHY: <the assertion or exception, in one line, quoted from the output>",
    "",
    "3. Do not re-read source files. Do not describe the test. Do not suggest a fix in"
    "   prose - state the failing assertion and stop. The next stage reads your RESULT"
    "   line and acts on it.",
    "",
    "If the file no longer parses, the run reports a SyntaxError: say RESULT: FAIL and"
    "give the line number.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("restructure the tree: SequentialAgent(locate, LoopAgent(edit, check))")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    edit = AGENT_DIR / "sub_agents" / "edit.yaml"
    if not root.is_file() or not edit.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    if (AGENT_DIR / "sub_agents" / "fix_loop.yaml").is_file():
        print("  ALREADY APPLIED - fix_loop.yaml exists. Nothing to do.")
        print("=" * 78)
        return

    edit_text = edit.read_text(encoding="utf-8")
    new_edit = edit_text.replace('include_contents: "none"' + chr(10), "")
    new_edit = new_edit.replace("  - submit_patch" + chr(10), "")
    # in a LoopAgent the worker must hand control back to the loop controller
    new_edit = new_edit.replace("disallow_transfer_to_parent: true",
                                "disallow_transfer_to_parent: false")
    for old_desc in ("Searches nothing; submits its own verified patch.",
                     "Searches nothing; returns when the edit is complete."):
        new_edit = new_edit.replace(old_desc, "Retries when the test fails.")

    checks = {
        "edit no longer isolates context": "include_contents" not in new_edit,
        "edit cannot submit": "submit_patch" not in new_edit,
        "edit can hand control back":
            "disallow_transfer_to_parent: true" not in new_edit,
        "edit keeps its tools": new_edit.count("  - ") >= 3,
        "edit keeps the instruction include": "instruction: !include" in new_edit,
        "the loop runs two iterations": "max_iterations: 2" in LOOP,
        "edit comes before check": LOOP.index("edit.yaml") < LOOP.index("check.yaml"),
        "check cannot edit": "edit_file" not in CHECK_YAML,
        "check cannot submit": "submit_patch" not in CHECK_YAML,
        "check uses the one allowed model": ("model: " + MODEL) in CHECK_YAML,
        "check reports a machine-readable result": "RESULT: PASS" in CHECK_MD,
        "root runs locate then the loop":
            ROOT.index("locate.yaml") < ROOT.index("fix_loop.yaml"),
        "root has no verify stage": "verify.yaml" not in ROOT,
    }
    for k, ok in checks.items():
        print("  %-40s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - nothing written. G9 stays staged.")
        print("=" * 78)
        return

    sub = AGENT_DIR / "sub_agents"
    (sub / "fix_loop.yaml").write_text(LOOP, encoding="utf-8")
    (sub / "check.yaml").write_text(CHECK_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "check.md").write_text(CHECK_MD, encoding="utf-8")
    root.write_text(ROOT, encoding="utf-8")
    edit.write_text(new_edit, encoding="utf-8")
    print()
    print("  written: agent.yaml, fix_loop, check.yaml, check.md, edit.yaml")
    print("  now run Cell 46 to restart the server, then Cell 83 and Cell 87 - G9.")
    print("=" * 78)


_run()

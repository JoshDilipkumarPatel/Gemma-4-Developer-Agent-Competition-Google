# Cell 119 - THE CRITIC. A coder that cannot submit, and a reviewer that can.
#
# WHY A CRITIC AND NOT ANOTHER GATE. The 2026 verification study (arXiv:2610.34577, 17
# designs, 7 frontier models) measured four layers of verification:
#
#   initial instructions        modest, model-dependent gains   <- our seventeen prompt arms
#   execution-time reminders    modest, model-dependent gains
#   completion gates            larger gains, substantially more cost
#   independent review          +3.9 to +6.6 pp on SWE-bench at 1.00 to 1.04x cost
#
# Our verify_agent was a COMPLETION GATE: it re-ran pytest and submitted. That is the
# expensive, low-yield option. A critic asks a different question with different input -
# the diff, not the conversation.
#
# THE FAILURE IT TARGETS IS ONE WE CHOSE NOT TO SEE. The grader validates
# required_nodes = FAIL_TO_PASS + PASS_TO_PASS. We have never checked the second half. A
# patch can fix the reported bug and fail the task by breaking a neighbouring test. Four
# of our five rich targets reach the RIGHT FILE and still fail; some of those may be
# collateral breakage, not wrong fixes.
#
# THE TOPOLOGY:
#
#   SequentialAgent
#     coder_agent    retrieve, zoom, patch, test. FIVE tools. NO submit_patch.
#     critic_agent   include_contents none. reads git diff. may revert. submits.
#
# The coder cannot submit, so it cannot end the run early. The critic starts with a
# 0-token context - it never inherits fifteen turns of grep - which is the exact failure
# that made the old verify stage useless. It runs no pytest: it reads the diff.
#
# BUDGET: 4.5 minutes. That is the submission-shaped clock (120 hidden tasks x 5.5 min
# including setup = 11 hours, inside the 12-hour cap). Eight minutes was a diagnostic; this
# is the real thing. Forty calls is a ceiling the clock will bind first.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

AGENT_YAML = chr(10).join([
    "name: swe_baseline_agent",
    "agent_class: SequentialAgent",
    "description: A coder applies one fix; a fresh-context critic reviews the diff.",
    "sub_agents:",
    "  - config_path: sub_agents/coder.yaml",
    "  - config_path: sub_agents/critic.yaml",
    "",
])

CODER_YAML = chr(10).join([
    "name: coder_agent",
    "description: Retrieves, reads the target function, edits it, tests it. Does not submit.",
    "model: " + MODEL,
    "instruction: !include ../prompts/coder.md",
    "disallow_transfer_to_parent: false",
    "disallow_transfer_to_peers: true",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - write_file",
    "  - get_status",
    "generate_content_config: !include ../configs/sampling.yaml",
    "",
])

CRITIC_YAML = chr(10).join([
    "name: critic_agent",
    "description: Reviews the diff for collateral damage, repairs it, and submits.",
    "model: " + MODEL,
    "instruction: !include ../prompts/critic.md",
    'include_contents: "none"',
    "disallow_transfer_to_parent: false",
    "disallow_transfer_to_peers: true",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - get_status",
    "  - submit_patch",
    "generate_content_config: !include ../configs/sampling.yaml",
    "",
])

EVAL_YAML = chr(10).join([
    "evaluation:",
    "  timeout_seconds: 150",
    "  max_tool_calls: 40",
    "  max_time_minutes: 4.5",
    "  max_turns: 80",
    "",
])

CODER_MD = chr(10).join([
    "# Resolve one issue in this repository",
    "",
    "You have a few minutes and a handful of tool calls. There is a reviewer after you who",
    "will read your diff and may undo part of it, so leave a diff that is small and",
    "obviously about the issue.",
    "",
    "## The issue",
    "",
    "{problem_description}",
    "",
    "## Phase 1 - retrieval, call 1",
    "",
    "Run this first. It ranks the repository for the issue and prints candidate files:",
    "",
    "    python3 skills/repo-scout/scripts/locate.py \"<distinctive words from the issue>\"",
    "",
    "Take the top candidate. Localisation is finished after this one call.",
    "",
    "## Phase 2 - zoom into the function",
    "",
    "For a file over 200 lines, print its outline before reading it:",
    "",
    "    python3 -S -c \"import ast,sys; t=ast.parse(open(sys.argv[1]).read()); ",
    "print([(n.lineno, getattr(n,'end_lineno',n.lineno), n.name) for n in ast.walk(t) ",
    "if isinstance(n,(ast.FunctionDef,ast.ClassDef))])\" PATH",
    "",
    "Read only the function the issue names, at most 120 lines, with start_line and",
    "end_line. Never page a whole module. Read about forty lines around the target before",
    "editing, because edit_file matches contiguous text closely.",
    "",
    "If the issue is about a tutorial or documentation page, the tested code is often under",
    "docs_src/ - check there.",
    "",
    "## Phase 3 - one small patch",
    "",
    "Edit by call 12. If you reach call 10 without an edit, make the best edit you can.",
    "",
    "The fix is small: median under 20 lines, one file. Use the narrowest change that stops",
    "the bug - an early return, a guard on the input, a corrected condition, or a missing",
    "key added to a mapping. ADD to what is there; do not replace it. A replacement silently",
    "deletes names that were already present, and that is the most common way this task",
    "fails.",
    "",
    "Do not change a function signature, a default argument, or any code the issue did not",
    "mention. Those are what the reviewer is looking for.",
    "",
    "## Phase 4 - check once",
    "",
    "    python3 -S -m py_compile PATH && python3 -m pytest TEST -x -q",
    "",
    "One test file, never the suite. If it fails, read the assertion, fix, run once more.",
    "If it fails because a module is missing, that is the machine - stop and leave the",
    "patch in place.",
    "",
    "## Files",
    "",
    "Create no files. Not a reproduction, not a note, not a helper. If you need to run code,",
    "pass it inline with python3 -c. Do not write outside the repository either.",
    "The patch is the working tree, so anything you leave behind is submitted.",
    "",
    "When the test passes, or when you have done what you can, stop and reply with one",
    "sentence and no tool call. The reviewer takes over from here. Do not submit.",
    "",
])

CRITIC_MD = chr(10).join([
    "# Review a patch you did not write",
    "",
    "Another agent has just changed this repository to address the issue below. You have not",
    "seen its work and you should not read its reasoning. You have the diff.",
    "",
    "## The issue it was asked to fix",
    "",
    "{problem_description}",
    "",
    "## What to do",
    "",
    "1. Read the diff and the working tree state:",
    "",
    "       git --no-pager diff HEAD && git status --porcelain",
    "",
    "2. Answer three questions about that diff:",
    "",
    "   a. Does it change behaviour the issue describes?",
    "   b. Does it change anything the issue never mentioned - a function signature, a",
    "      default argument, an existing dictionary key, an unrelated method, or a file",
    "      the issue did not name?",
    "   c. Does it delete names or mappings that were already present instead of adding to",
    "      them?",
    "",
    "3. If the answer to (b) or (c) is yes, undo only that part. You have edit_file and",
    "   read_file. Restore the original text, keep the fix, and leave everything else alone.",
    "   Do not rewrite the fix. Do not start over. The smallest repair is the best one.",
    "",
    "4. If git status lists files that are not the fix - a reproduction, a note, a scratch",
    "   script - remove them with rm. They would be submitted as part of the patch.",
    "",
    "5. Call submit_patch. It does not spend a tool call, and it ends the task.",
    "",
    "## How to end",
    "",
    "After submit_patch, reply with one or two sentences naming what you changed, or that",
    "the diff was clean, and then stop with no tool call. Do not run the test suite. Do not",
    "re-read the whole file. Do not re-do the fix.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("coder cannot submit, critic reviews a fresh-context diff")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    if not root.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    critic = AGENT_DIR / "sub_agents" / "critic.yaml"
    if critic.is_file() and "critic_agent" in critic.read_text(encoding="utf-8"):
        print()
        print("  ALREADY APPLIED - the critic tree is in place.")
        print("=" * 78)
        return
    sampling_path = AGENT_DIR / "configs" / "sampling.yaml"
    sampling_txt = (
        sampling_path.read_text(encoding="utf-8")
        if sampling_path.is_file() else ""
    )
    checks = {
        "thinking is medium": "thinking_level: medium" in sampling_txt,
        "thinking budget is 2048": "thinking_budget: 2048" in sampling_txt,
        "thoughts are retained": "include_thoughts: true" in sampling_txt,
        "root is a SequentialAgent with two stages":
            "SequentialAgent" in AGENT_YAML and AGENT_YAML.count("config_path") == 2,
        "coder runs first": AGENT_YAML.index("coder.yaml") < AGENT_YAML.index("critic.yaml"),
        "coder cannot submit": "submit_patch" not in CODER_YAML,
        "coder has five tools": CODER_YAML.count("  - ") == 5,
        "critic starts from nothing":
            'include_contents: "none"' in CRITIC_YAML,
        "critic can submit": "submit_patch" in CRITIC_YAML,
        "critic does not run the suite": "do not run the test suite" in CRITIC_MD.lower(),
        "critic reads the diff first": "git --no-pager diff HEAD" in CRITIC_MD,
        "critic is told to revert, not rewrite": "Do not rewrite the fix" in CRITIC_MD,
        "coder retrieves on call 1": "repo-scout/scripts/locate.py" in CODER_MD,
        "coder never recommends /tmp": "/tmp" not in CODER_MD and "/tmp" not in CRITIC_MD,
        "the clock is 4.5 minutes": "max_time_minutes: 4.5" in EVAL_YAML,
        "the call cap is 40": "max_tool_calls: 40" in EVAL_YAML,
        "each prompt has one brace pair and it is the issue":
            CODER_MD.count("{") == 1 and CRITIC_MD.count("{") == 1,
        "the locate script exists":
            (AGENT_DIR / "skills" / "repo-scout" / "scripts" / "locate.py").is_file(),
    }
    for k, ok in checks.items():
        print("  %-46s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return
    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    sub = AGENT_DIR / "sub_agents"
    sub.mkdir(parents=True, exist_ok=True)
    root.write_text(AGENT_YAML, encoding="utf-8")
    (sub / "coder.yaml").write_text(CODER_YAML, encoding="utf-8")
    (sub / "critic.yaml").write_text(CRITIC_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "coder.md").write_text(CODER_MD, encoding="utf-8")
    (AGENT_DIR / "prompts" / "critic.md").write_text(CRITIC_MD, encoding="utf-8")
    (AGENT_DIR / "eval_config.yaml").write_text(EVAL_YAML, encoding="utf-8")
    removed = 0
    for name in ("locate.yaml", "edit.yaml", "verify.yaml", "check.yaml", "fix_loop.yaml"):
        p = sub / name
        if p.is_file():
            p.unlink()
            removed += 1
    print()
    print("  written: agent.yaml, coder.yaml, critic.yaml, coder.md, critic.md")
    print("  removed:", removed, "stale sub-agent configs")
    print("RESULT: coder patches, critic reviews the diff and submits, 4.5 minutes.")
    print("=" * 78)


_run()

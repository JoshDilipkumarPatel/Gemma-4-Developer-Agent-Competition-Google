# Cell 113 - THE SINGLE AGENT. Every 0.24 solution is one agent with six tools.
#
# WHAT THE PUBLIC SOLUTIONS SHOW. Every scored 0.24 submission is a SINGLE swe_agent
# with exactly these tools:
#
#     run_command, read_file, edit_file, write_file, get_status, submit_patch
#
# no sub-agents, no graph tools, and a hard rule: a source file edited by call 12.
#
# WHAT OUR OWN TRACES SHOW. Three agents, nine tools, and the first edit_file at call
# 29, 32 and 31 on the three targets that matter. locate spends 12 to 20 calls and 180
# to 240 of the 270 seconds. Those two facts are the same fact.
#
# WHY ONE AGENT IS FASTER, in the terms we measured:
#
#   context leakage     locate trace is handed to edit, compacted to five events
#   serialization       locate_report must be written, then re-read by edit
#   prompt inflation    three instructions restated every turn
#   decoding cost       all of it competes with one 2048-token thinking budget
#
# None of that exists when one agent reads and edits in one trajectory.
#
# THE BUDGET IS THE LARGER CHANGE. Our eval_config says max_time_minutes 5.0 and the
# measured wall was 270.9 s in every arm. The 0.24 solutions ship 8 minutes, 80 turns,
# 28 calls and timeout_seconds 240. We have been running at 56 percent of their clock.
# Four rich targets reach the right file, write a few hundred bytes, and die at 270 s -
# at a clock we chose.
#
# THE ADK BRACE TRAP. ADK interpolates braces from session.state, so a literal brace in
# a prompt corrupts it. The prompt below uses {problem_description} deliberately and
# contains no other brace, and this cell asserts that.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

AGENT_YAML = chr(10).join([
    "name: swe_agent",
    "description: Read the issue, change one file, run one test, submit.",
    "model: " + MODEL,
    "instruction: !include prompts/system.md",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - write_file",
    "  - get_status",
    "  - submit_patch",
    "generate_content_config: !include configs/sampling.yaml",
    "",
])

EVAL_YAML = chr(10).join([
    "evaluation:",
    "  timeout_seconds: 240",
    "  max_tool_calls: 28",
    "  max_time_minutes: 8",
    "  max_turns: 80",
    "",
])

SYSTEM_MD = chr(10).join([
    "# Fix one bug in this repository",
    "",
    "You are given a bug report and a checkout. Find the code that causes it, change",
    "it, confirm the change with a test, and stop.",
    "",
    "## The issue",
    "",
    "{problem_description}",
    "",
    "## The first rule",
    "",
    "A code file must be edited by tool call 12. Reading cannot score anything, and"
    "a run still reading at call 12 almost never succeeds. If you are at call 10"
    "and have not edited, make your best edit now - you can refine it afterwards.",
    "",
    "## Finding the code",
    "",
    "Start with one search, not a tour:",
    "",
    "    git grep -n -F 'a distinctive string from the issue'",
    "",
    "For a file longer than 300 lines, print its outline before reading it:",
    "",
    "    python3 -S -c 'import ast,sys; t=ast.parse(open(sys.argv[1]).read()); ",
    "print([(n.lineno, n.name) for n in ast.walk(t) if isinstance(n, ",
    "(ast.FunctionDef, ast.ClassDef))])' PATH",
    "",
    "Then read only the method the issue names, from its start line to its end line,"
    "at most 120 lines. Do not read whole modules. Do not re-read a file you wrote.",
    "",
    "## The edit",
    "",
    "Gold fixes here are small. The median is under 20 changed lines and most"
    "tasks touch one file. Do not restructure a function to fix one branch.",
    "",
    "Prefer the narrowest change that stops the bug: an early return, a guard on"
    "the input, a corrected condition, or a missing key added to an existing mapping.",
    "Add to what is already there rather than replacing it - a replacement silently"
    "deletes the names that were already present.",
    "",
    "## Checking",
    "",
    "After the edit, run a syntax check first, because a file that does not parse"
    "cannot be tested:",
    "",
    "    python3 -S -m py_compile PATH && python3 -m pytest TEST -x -q",
    "",
    "If the test fails, read the assertion, fix the code, and run it once more. You"
    "have time for one repair.",
    "",
    "## The repository holds the fix and nothing else",
    "",
    "The patch is taken with git diff over the whole tree, so any file you create"
    "inside the repository is part of what you submit. Do not create new files there.",
    "Do not leave notes, logs or helper scripts. Before you finish, run:",
    "",
    "    git status --porcelain",
    "",
    "Every line should name the file you meant to change.",
    "",
    "## How to end",
    "",
    "When the test passes, or when you have made the best change you can, call",
    "submit_patch and then answer with a short summary and NO tool call. Ending is not",
    "saying you will stop. Ending is replying with no tool call at all.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("collapse the tree to one agent with six tools, and widen the clock")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    if not root.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    sub = AGENT_DIR / "sub_agents"
    existing = sorted(p.name for p in sub.glob("*.yaml")) if sub.is_dir() else []
    print("  sub_agents on disk :", ", ".join(existing) or "(none)")
    if "swe_agent" in root.read_text(encoding="utf-8"):
        print()
        print("  ALREADY APPLIED - the root is already the single agent.")
        print("=" * 78)
        return
    opens = SYSTEM_MD.count("{")
    closes = SYSTEM_MD.count("}")
    checks = {
        "the root declares no sub_agents": "sub_agents:" not in AGENT_YAML,
        "the root declares exactly six tools": AGENT_YAML.count("  - ") == 6,
        "no graph tools": "get_code_neighbors" not in AGENT_YAML,
        "no search_similar_code": "search_similar_code" not in AGENT_YAML,
        "the model is the one allowed value": ("model: " + MODEL) in AGENT_YAML,
        "the clock becomes 8 minutes": "max_time_minutes: 8" in EVAL_YAML,
        "turns become 80": "max_turns: 80" in EVAL_YAML,
        "the call-12 rule is stated": "by tool call 12" in SYSTEM_MD,
        "the prompt says how to end": "no tool call at all" in SYSTEM_MD,
        "the prompt forbids scratch files": "repository holds the fix" in SYSTEM_MD,
        "the only braces are the issue placeholder":
            opens == 1 and closes == 1,
    }
    for k, ok in checks.items():
        print("  %-46s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written. G15 stays staged.")
        print("=" * 78)
        return
    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    root.write_text(AGENT_YAML, encoding="utf-8")
    (AGENT_DIR / "eval_config.yaml").write_text(EVAL_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "system.md").write_text(SYSTEM_MD, encoding="utf-8")
    removed = 0
    if sub.is_dir():
        for p in sub.glob("*.yaml"):
            p.unlink()
            removed += 1
    print()
    print("  written: agent.yaml, eval_config.yaml, prompts/system.md")
    print("  removed:", removed, "sub-agent configs")
    print("RESULT: one agent, six tools, 8 minutes.")
    print("Run Cell 46 to restart the server, then Cell 83 and Cell 87.")
    print("=" * 78)


_run()

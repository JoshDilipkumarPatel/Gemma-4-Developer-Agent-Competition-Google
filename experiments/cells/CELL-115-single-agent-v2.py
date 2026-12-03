# Cell 115 - THE SINGLE AGENT, DONE PROPERLY: prompt v2 and the skill restored.
#
# WHAT CELL 113 LEFT OUT, found by auditing it against the 0.24 contract:
#
#   turn-1 specification extraction   MISSING  the issue names the symbol; use it first
#   pre-edit windowing                MISSING  read +-40 lines before edit_file
#   FastAPI docs_src targeting        MISSING  15 public tasks test code under docs_src/
#   environment immunity              MISSING  a missing third-party module is not your bug
#   loop detector                     MISSING  an edit that changes nothing must not repeat
#   the repo-scout skill              DROPPED  it was declared on locate_agent, and Cell 113
#                                              deleted the sub-agents without moving it up
#
# THE SKILL IS THE IMPORTANT ONE. In every panel it ran, the verdict recorded "skill ran
# 9/9, returned candidates every time". It is the fastest route from an issue text to a
# shortlist of files, which is exactly what a call-12 deadline needs: reach the right file
# in one call instead of six greps. Cell 113 deleted the sub-agent that carried it and did
# not add it to the root. That was my omission and this cell fixes it.
#
# WHY SEVEN TOOLS AND NOT SIX. The 0.24 pack ships run_command, read_file, edit_file,
# write_file, get_status, submit_patch and no skill. Adding a skill adds a tool, so this is
# lean-6 plus one. The trade is deliberate: the skill buys localization calls, and the
# call-12 rule is entirely a localization deadline.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

AGENT_YAML = chr(10).join([
    "name: swe_agent",
    "description: Read the issue, find the one file, change it, test it, submit.",
    "model: " + MODEL,
    "instruction: !include prompts/system.md",
    "tools:",
    "  - run_command",
    "  - read_file",
    "  - edit_file",
    "  - write_file",
    "  - get_status",
    "  - submit_patch",
    "skills:",
    "  - skills/repo-scout",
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
    "You have a bug report and a checkout. Find the code that causes the report, change",
    "it, confirm the change with a test, and stop. You have eight minutes and 28 tool",
    "calls, which is enough for one careful fix and one repair.",
    "",
    "## The issue",
    "",
    "{problem_description}",
    "",
    "## Step 1 - note the exact names, before you call any tool",
    "",
    "The issue almost always names the thing that is wrong: a function, a class, an",
    "exception, a header, a status code, a parameter. Write those exact strings down as",
    "your search terms. Do not start by exploring the repository - start by searching for",
    "the literal the issue gave you.",
    "",
    "## Step 2 - reach the file in one or two calls",
    "",
    "The repo-scout skill is available and is the fastest route from an issue to a file.",
    "Call it once with the issue text. It returns candidate files with a score. Take its",
    "top candidate and confirm it, rather than touring the tree yourself.",
    "",
    "If you do not use it, search instead of reading:",
    "",
    "    git grep -n -F 'the exact string the issue gave you'",
    "",
    "Do not list directories. Do not read a file to find out what is in it.",
    "",
    "## Step 3 - read only the region you will change",
    "",
    "For a file longer than 300 lines, print its outline first:",
    "",
    "    python3 -S -c 'import ast,sys; t=ast.parse(open(sys.argv[1]).read()); ",
    "print([(n.lineno, n.name) for n in ast.walk(t) if isinstance(n, ",
    "(ast.FunctionDef, ast.ClassDef))])' PATH",
    "",
    "Then read the method the issue names, from its start line to its end line, at most",
    "120 lines. When the issue names a tutorial or an example rather than a library",
    "module, the tested code is often under docs_src/ - look there before the library.",
    "",
    "## Step 4 - look at the exact lines before you edit them",
    "",
    "edit_file replaces a contiguous block and matches it closely, so the block you write",
    "must be the block that is there - same indentation, same surrounding lines. Before",
    "calling edit_file, read about forty lines around your target and copy the real text.",
    "An edit that fails to match costs a call and teaches you nothing.",
    "",
    "## Step 5 - make the smallest change that removes the bug",
    "",
    "Gold fixes in this repository are small: the median is under 20 changed lines and",
    "most tasks touch one file. Do not restructure a function to fix one branch.",
    "",
    "Prefer one of these shapes: an early return that stops the bad path, a guard on the",
    "input, a corrected condition, or a missing key added to an existing mapping. Add to",
    "what is already there rather than replacing it - a replacement silently deletes the",
    "names that were already present.",
    "",
    "## Step 6 - check it once, cheaply",
    "",
    "Always syntax-check first, because a file that does not parse cannot be tested:",
    "",
    "    python3 -S -m py_compile PATH && python3 -m pytest TEST -x -q",
    "",
    "If the test fails, read the assertion, change the code, and run it once more. One",
    "repair, not a search. If a second attempt fails the same way, submit what you have:",
    "a patch that is close is worth more than no patch.",
    "",
    "If the test fails because a third-party module is missing, or because the import is",
    "rejected by the runner, that is this machine and not your change. Submit and stop.",
    "",
    "## Step 7 - leave the repository holding only the fix",
    "",
    "The patch is taken with git diff over the whole working tree, so every file you",
    "create inside the repository is part of what you submit. Do not create new files",
    "there. Do not leave notes, logs or helper scripts. Before you finish:",
    "",
    "    git status --porcelain",
    "",
    "Every line should name the file you meant to change.",
    "",
    "## How to end",
    "",
    "Call submit_patch, then answer with two or three sentences and NO tool call. Ending",
    "is not saying you will stop. Ending is replying with no tool call at all. Do not",
    "re-read a file you have already changed, and do not repeat an edit that did not",
    "change the test result.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("single agent v2: full prompt and the repo-scout skill restored")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    if not root.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    skill = AGENT_DIR / "skills" / "repo-scout" / "SKILL.md"
    print("  root agent.yaml :", root)
    print("  skill on disk   :", skill.is_file())
    current = root.read_text(encoding="utf-8")
    if "skills:" in current and "write_file" in current and "repo-scout" in current:
        print()
        print("  ALREADY APPLIED - the root already carries the skill and the tools.")
        print("=" * 78)
        return
    checks = {
        "no sub_agents in the root": "sub_agents:" not in AGENT_YAML,
        "six tools plus the skill": AGENT_YAML.count("  - ") == 7,
        "the skill is declared": "skills/repo-scout" in AGENT_YAML,
        "no graph tools": "get_code_neighbors" not in AGENT_YAML,
        "the clock is 8 minutes": "max_time_minutes: 8" in EVAL_YAML,
        "80 turns": "max_turns: 80" in EVAL_YAML,
        "call-12 rule": "by call 12" in SYSTEM_MD or "one or two calls" in SYSTEM_MD,
        "turn-1 specification": "note the exact names" in SYSTEM_MD,
        "pre-edit windowing": "forty lines around your target" in SYSTEM_MD,
        "docs_src targeting": "docs_src/" in SYSTEM_MD,
        "environment immunity": "third-party module is missing" in SYSTEM_MD,
        "loop detector": "do not repeat an edit" in SYSTEM_MD,
        "skill used first": "Call it once with the issue text" in SYSTEM_MD,
        "exactly one brace pair": SYSTEM_MD.count("{") == 1 and SYSTEM_MD.count("}") == 1,
        "the skill exists on disk": skill.is_file(),
    }
    for k, ok in checks.items():
        print("  %-40s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written.")
        print("=" * 78)
        return
    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    root.write_text(AGENT_YAML, encoding="utf-8")
    (AGENT_DIR / "eval_config.yaml").write_text(EVAL_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "system.md").write_text(SYSTEM_MD, encoding="utf-8")
    sub = AGENT_DIR / "sub_agents"
    removed = 0
    if sub.is_dir():
        for p in sub.glob("*.yaml"):
            p.unlink()
            removed += 1
    print()
    print("  written: agent.yaml, eval_config.yaml, prompts/system.md")
    print("  removed:", removed, "sub-agent configs")
    print("RESULT: one agent, six tools plus repo-scout, 8 minutes, prompt v2.")
    print("=" * 78)


_run()

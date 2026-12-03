# Cell 118 - THE HYBRID. Deterministic call-1 retrieval, AST zoom, one minimal patch.
#
# WHAT THIS MERGES, and what it corrects in the plan it came from:
#
#   from G6      the AST outline (Cell 105) and context discipline
#   from G15     one agent, the 8-minute clock, direct tool calls
#   from Agentless  phase-separated retrieval before generation
#   from Moatless   read the function, not the file
#   from G13     a smaller thinking budget on the stages that only navigate
#
# THREE CORRECTIONS, each measured in this project:
#
# 1. G6 WAS NEVER RUN ON RICH. G6 = 1/10 on FASTAPI. The 5/10 rich number belongs to
#    G3. Calling G6 "5/10 rich plus 1/10 fastapi" mixes two different cohorts.
#
# 2. /tmp IS FORBIDDEN. The starter kit's own prompts/system.md says:
#       "Do not write outside /workspace. A path such as /tmp is rejected as path traversal."
#    So "keep scratch files in /tmp" would fail. The only safe scratch is NO FILE AT ALL -
#    inline python3 -c. That is what this prompt asks for.
#
# 3. THE SKILL NEVER LOADED. In the 30-task single-agent run every task recorded
#    "skill 0/0" - declared on the root and never invoked. Rather than debug the skill
#    registry, this prompt calls the script directly through run_command:
#       python3 skills/repo-scout/scripts/locate.py "<issue>"
#    It takes the issue as a positional argument, it needs no registry, and it cannot fail
#    to load. Localisation happens on call 1 instead of call 12.
#
# AND THE BUDGET: 40 calls, not 28. Ten tasks in the 30-task run ended at 28 to 32 calls,
# which means the cap was binding on exactly the tasks that needed one more look.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
MODEL = "gemma-4-31b-it-qat-w4a16-ct"

AGENT_YAML = chr(10).join([
    "name: swe_agent",
    "description: Retrieve, zoom, patch, verify. One agent, one file, one fix.",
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
    "  timeout_seconds: 150",
    "  max_tool_calls: 40",
    "  max_time_minutes: 4.5",
    "  max_turns: 80",
    "",
])

SYSTEM_MD = chr(10).join([
    "# Resolve one issue in this repository",
    "",
    "You have eight minutes and forty tool calls. That is enough for one careful fix.",
    "Follow the phases in order. Do not revisit a phase you have finished.",
    "",
    "## The issue",
    "",
    "{problem_description}",
    "",
    "## Phase 1 - retrieval, call 1",
    "",
    "Run this before anything else. It ranks the repository for the issue and prints the",
    "candidate files with their line ranges:",
    "",
    "    python3 skills/repo-scout/scripts/locate.py \"<a few distinctive words from the issue>\"",
    "",
    "Take the top candidate. Do not search for a different one unless the output is empty",
    "or names a test file. Localisation is finished after this call.",
    "",
    "## Phase 2 - zoom into the function, calls 2 to 4",
    "",
    "If the candidate file is longer than 200 lines, print its outline before reading it:",
    "",
    "    python3 -S -c \"import ast,sys; t=ast.parse(open(sys.argv[1]).read()); ",
    "print([(n.lineno, getattr(n,'end_lineno',n.lineno), n.name) for n in ast.walk(t) ",
    "if isinstance(n,(ast.FunctionDef,ast.ClassDef))])\" PATH",
    "",
    "Find the function the issue names, then read only that function with read_file,",
    "using start_line and end_line. Read at most 120 lines. Never page a whole module and",
    "never read a file you have already edited.",
    "",
    "When the issue names a tutorial, an example, or a documentation page rather than a",
    "library module, the tested code is often under docs_src/. Look there as well.",
    "",
    "## Phase 3 - the patch, before call 12",
    "",
    "A source file must be edited by call 12. If you reach call 10 without an edit, stop",
    "reading and make the best edit you can - a wrong patch that exists can be repaired, a",
    "patch you never wrote scores nothing.",
    "",
    "Gold fixes in this repository are small: the median is under 20 changed lines and most",
    "tasks touch one file. Use the narrowest change that stops the bug: an early return, a",
    "guard on the input, a corrected condition, or a missing key added to an existing",
    "mapping. Add to what is there instead of replacing it - a replacement deletes names",
    "that were present.",
    "",
    "Before you call edit_file, look at the exact lines first. edit_file matches a",
    "contiguous block closely, so the text you write must be the text that is there - same",
    "indentation, same surroundings. Read about forty lines around the target and copy them.",
    "",
    "## Phase 4 - verify, then stop",
    "",
    "Syntax first, because a file that does not parse cannot be tested:",
    "",
    "    python3 -S -m py_compile PATH && python3 -m pytest TEST -x -q",
    "",
    "Run one test file, never the whole suite. If it fails, read the assertion, change the",
    "code, and run it once more. One repair.",
    "",
    "If the test fails because a module is missing or the runner rejects an import, that is",
    "this machine and not your change. Submit what you have and stop.",
    "",
    "## Leave nothing behind",
    "",
    "The patch is taken with git diff over the whole working tree, so every file you create",
    "inside the repository becomes part of the submission. A scratch script left in the",
    "repository is not harmless - it is the patch.",
    "",
    "- Do not create any file. Not a reproduction, not a note, not a helper script.",
    "- If you need to run code, pass it inline:  python3 -c \"print(...)\"",
    "- Do not write outside the repository either - that path is rejected.",
    "- Before you submit:   git status --porcelain",
    "  Every line must name the file you meant to change. If a line names something you",
    "  created, delete it with rm before you continue.",
    "",
    "## Ending",
    "",
    "Call submit_patch, then reply with two sentences and NO tool call. Ending is not",
    "saying you will stop - ending is a reply with no tool call at all.",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("the hybrid: deterministic retrieval, AST zoom, one minimal patch")
    print("=" * 78)
    root = AGENT_DIR / "agent.yaml"
    if not root.is_file():
        raise SystemExit("run Cell 44e first - submission/ is incomplete")
    skill = AGENT_DIR / "skills" / "repo-scout" / "scripts" / "locate.py"
    print("  locate.py on disk :", skill.is_file(), skill)
    if "swe_agent" in root.read_text(encoding="utf-8") and "Phase 1" in (
            (AGENT_DIR / "prompts" / "system.md").read_text(encoding="utf-8")
            if (AGENT_DIR / "prompts" / "system.md").is_file() else ""):
        print()
        print("  ALREADY APPLIED - the hybrid tree is in place.")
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
        "single agent, no sub_agents": "sub_agents:" not in AGENT_YAML,
        "six tools, no skill registry dependency": AGENT_YAML.count("  - ") == 6,
        "no skills: key": "skills:" not in AGENT_YAML,
        "the clock is 4.5 minutes": "max_time_minutes: 4.5" in EVAL_YAML,
        "the call cap is 40": "max_tool_calls: 40" in EVAL_YAML,
        "phase 1 is a direct script call": "repo-scout/scripts/locate.py" in SYSTEM_MD,
        "phase 2 is the AST outline": "ast.parse" in SYSTEM_MD,
        "the edit deadline is stated": "edited by call 12" in SYSTEM_MD,
        "pre-edit windowing": "forty lines around the target" in SYSTEM_MD,
        "docs_src targeting": "docs_src/" in SYSTEM_MD,
        "no file may be created": "Do not create any file" in SYSTEM_MD,
        "it never recommends /tmp": "/tmp" not in SYSTEM_MD,
        "git status check": "git status --porcelain" in SYSTEM_MD,
        "exactly one brace pair": SYSTEM_MD.count("{") == 1 and SYSTEM_MD.count("}") == 1,
        "locate.py exists": skill.is_file(),
    }
    for k, ok in checks.items():
        print("  %-44s %s" % (k, "ok" if ok else "FAILED"))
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
    print("RESULT: retrieval on call 1, AST zoom, 40 calls, 8 minutes, no files.")
    print("=" * 78)


_run()

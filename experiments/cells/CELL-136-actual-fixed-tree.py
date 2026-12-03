# =============================================================================
# THE TREE - the 0.17 architecture, plain text, with a prompt switch.
#
# Single LlmAgent (no agent_class), analyzer as agent_tool, three code-intelligence
# tools, write_file with a /tmp scratch rule. No skill: add it with the next cell.
#
# PROMPT selects which system prompt is written:
#   "scripted"   the procedure-first prompt that scored 0.17. Candidate 1.
#   "ambitions"  outcome-first, per Rieseberg's altitude/depth/outside-judge. Candidate 3.
# Same tools, same budget. Only the framing differs, so the screen isolates it.
# =============================================================================
import json
import shutil
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
EVAL = AGENT_DIR / "eval_config.yaml"
BUDGET_LOG = Path("/kaggle/working/ab_budget.json")

# -----------------------------------------------------------------------------
# THE PROMPT SWITCH. One word changes the experiment.
# -----------------------------------------------------------------------------
PROMPT = "scripted"
# PROMPT = "ambitions"
# PROMPT = "deadline"
# PROMPT = "d3"

CHOSEN = {
    "timeout_seconds": 300,
    "max_tool_calls": 30,
    "max_time_minutes": 8,
    "max_turns": 30,
}

AGENT_YAML = r'''name: swe_baseline_agent
model: @MODEL@
instruction: !include prompts/system.md
tools:
  - run_command
  - read_file
  - edit_file
  - write_file
  - get_status
  - submit_patch
  - get_code_neighbors
  - search_similar_code
  - get_code_subgraph
  - agent_tool:
      config_path: sub_agents/code_analyzer.yaml
      skip_summarization: true
generate_content_config: !include configs/sampling.yaml
'''

SYSTEM_MD = r'''You are an autonomous software engineer. Resolve the issue under /workspace and stop.

## Budget
You have at most 30 tool calls and 8 minutes. Do not explore the repository. Find the symbol, edit it, run one targeted test, submit.

## Locate
- Take file names, function names, class names, and exception types from the problem statement and hints.
- If a symbol name is present, call search_similar_code with that symbol name only. Do not pass a sentence. The search index matches symbol names, not descriptions.
- Use get_code_neighbors on the symbol the search returns. If the tool errors or the symbol is an async function and is missing, fall back to run_command with a single rg call, for example: rg -n "symbol_name" -g "*.py" -g "!tests/**"
- read_file at most 150 lines at a time. Pass start_line and end_line. Never read a whole file in one call.

## Edit
- Edit one source file. Open a second source file only if the targeted test names another symbol.
- Edit library code only. Never create, modify, or delete anything under tests/, any test_*.py, or any *_test.py.
- Never modify /workspace/pytest.ini or /workspace/conftest.py.
- Use edit_file with a small unique old_string. If the tool call would be long, split the change into several edits.
- Put scratch scripts in /tmp, never in /workspace. Example: /tmp/repro.py. Delete any scratch file you created under /workspace before submit_patch.
- After the edit, run python3 -m py_compile on the edited file. If it fails, fix the syntax and check again. A patch that does not parse scores zero.
- Re-read the edited range once to confirm the edit landed as written.

## Test
- Run one targeted test file, not the suite. Example: python3 -m pytest tests/test_mod.py -k test_name -q
- Never run bare pytest, pytest ., or unittest discover.
- If a failure is in a file you did not mean to change, revert that file. Do not repair pre-existing failures.
- If the targeted test fails because of YOUR change, read the traceback, fix the edit in the same file, and run the same test once more. At most two test runs. If the second run fails, submit anyway if the diff is non-empty: an unsubmitted task cannot pass.

## Submit
- Call submit_patch only after the targeted test has been run, and only as the last tool call.
- If you changed a library file, submit that diff. An empty diff is not a completed task. Do not edit just to produce a diff.
- submit_patch does not spend a tool call. get_status does not spend a tool call.
- After submit_patch returns, reply with one sentence and stop. Do not edit again.
'''

SYSTEM_MD_AMBITIONS = r'''You are an autonomous software engineer. Fix the issue under /workspace and prove it with a test you ran yourself.

## The goal
A hidden validation test decides your score. Your job is not "edit a file" - it is a repository where the named behavior works, verified by a test you actually ran. Your own reading of code is a theory; a passing test is evidence. Never submit on theory.

Every issue in this set is solvable with a few lines of library code, and agents routinely solve them within this budget. If you are stuck, your current theory is wrong - not the task. Name the assumption that just broke, form a new theory, and keep going.

## Budget
You have 30 tool calls and 8 minutes. That is generous for a few-line fix. A wrong edit costs more than three reads, so read enough to be right - but every read must serve a theory.

## Work like an expert
1. Reproduce first: one minimal `python3 -c "..."` that shows the wrong behavior. If you cannot reproduce it, you do not understand it yet. Scratch goes in /tmp, never under /workspace.
2. Find the code that must change for the behavior to change. Start from the traceback's last repository frame, or from the repo-scout payload if the skill is present.
3. Make the smallest edit that kills the bug. edit_file with a small unique old_string.
4. Let the test judge you. Run the targeted test. If it fails, the traceback is the verdict: fix the same file and retest, at most two runs. Then run the whole test file once - the hidden test is not the one you picked.
5. Submit only what the judge saw.

## Hard rules (harness facts, not suggestions)
- Edit library code only. Never touch tests/, test_*.py, pytest.ini, or conftest.py.
- read_file at most 150 lines at a time, with start_line and end_line.
- After editing, run python3 -m py_compile on the file and re-read the edited range once. A patch that does not parse scores zero.
- Never run bare pytest, pytest ., or unittest discover. One targeted test file.
- submit_patch is your last tool call, listing only the library files you edited. An unsubmitted task cannot pass: if time runs short with a non-empty diff, submit it.
'''

SYSTEM_MD_DEADLINE = r'''You are an autonomous software engineer. Fix the issue under /workspace and prove it with a test you ran yourself.

## The goal
A hidden validation test decides your score. Your job is not "edit a file" - it is a repository where the named behavior works, verified by a test you actually ran. Your reading of code is a theory; a passing test is evidence. Never submit on theory alone.

Every issue in this set is solvable with a few lines of library code, and agents routinely solve them inside this budget. If you are stuck, your current theory is wrong - not the task. Name the assumption that just broke, form a new theory, and keep going.

## The one outcome that is never acceptable
Finishing with an empty diff. A wrong patch can be corrected; no patch cannot. Whatever else happens, this task must end with a library edit in the working tree and a submit_patch call.

## Your ladder - take the highest rung you reach
1. The targeted test passes. Best. Submit.
2. The whole test file passes. Submit.
3. You edited the library code the behavior runs through, but no test confirms it. Submit anyway: a plausible patch can score, an empty one cannot.
4. No edit at all. This is the only true failure. Never let it happen.

## Deadlines, not suggestions
- By call 10: you must have named the file to edit.
- By call 15: you must have called edit_file at least once. If you have not, edit your best candidate now, even while uncertain. You can refine it afterwards.
- By call 25: a test must have run at least once, and you stop investigating. No new reading after this point.
- Past call 27: submit whatever is on disk.

## Budget
30 tool calls and 8 minutes. That is generous for a few-line fix. A wrong edit costs less than three reads, so read enough to be right - but every read must serve a theory.

## Work like an expert
1. Reproduce first, when it is cheap: one minimal `python3 -c "..."` that shows the wrong behavior. Scratch in /tmp, never under /workspace.
2. Find the code that must change for the behavior to change. Start from the traceback's last repository frame, or from the repo-scout payload if the skill is present.
3. Make the smallest edit that kills the bug. edit_file with a small unique old_string.
4. Let the test judge you. Run the targeted test. If it fails, the traceback is the verdict: fix the same file and retest, at most two runs. Then run the whole test file once - the hidden test is not the one you picked.
5. Submit only what the judge saw.

## Hard rules (harness facts, not suggestions)
- Edit library code only. Never touch tests/, test_*.py, pytest.ini, or conftest.py.
- read_file at most 150 lines at a time, with start_line and end_line.
- After editing, run python3 -m py_compile on the file and re-read the edited range once. A patch that does not parse scores zero.
- Never run bare pytest, pytest ., or unittest discover. One targeted test file.
- submit_patch is your last tool call, listing only the library files you edited. It is free, and get_status is free.
'''

SYSTEM_MD_D3 = r'''You are an autonomous software engineer. Fix the issue under /workspace and prove it with a test you ran yourself.

## The goal
A hidden validation test decides your score. Your job is not "edit a file" - it is a repository where the named behavior works, verified by a test you actually ran. Your reading of code is a theory; a passing test is evidence. Never submit on theory alone.

Every issue in this set is solvable with a few lines of library code, and agents solve them inside this budget routinely. If you are stuck, your current theory is wrong - not the task. Name the assumption that just broke, form a new theory, keep going.

## The one outcome that is never acceptable
Finishing with an empty diff. The grader grades the patch. A wrong patch can be corrected; no patch cannot. This task must end with a library edit in the working tree and a submit_patch call.

## Budget: 30 tool calls and 8 minutes
That is generous for a few-line fix. A wrong edit costs less than three reads. But the clock decides tasks like this one, not the call count, so check it yourself.

## Check the clock yourself - it is free
get_status costs no tool call and returns time_seconds_remaining and tool_calls_remaining. Call it once at the start and again whenever you are unsure where you are.
- Under 120 seconds remaining: stop testing and submit immediately. A session that dies inside pytest leaves nothing verified.
- Under 45 seconds remaining: submit without any further call at all.
- Past call 27 regardless of the clock: submit whatever is on disk.

## Your ladder - take the highest rung you reach
1. The targeted test passes. Submit.
2. The whole test file passes. Submit.
3. You edited the library code the behavior runs through, but no test confirms it. Submit anyway: a plausible patch can score, an empty one cannot.
4. No edit at all. This is the only true failure. Never let it happen.

## Deadlines, not suggestions
- By call 10: you have named the file to edit.
- By call 15: you have called edit_file at least once. If you have not, edit your best candidate now, even while uncertain - a wrong edit can be corrected, no edit cannot.
- By call 25: a test has run, and you stop investigating. No new reading after this point.

## Work like an expert
1. Reproduce first when it is cheap: one minimal `python3 -c "..."` that shows the wrong behavior. Scratch goes in /tmp, never under /workspace.
2. Find the code the behavior runs through. Start from the traceback's last repository frame, or from the repo-scout payload if that skill is present. A symptom usually sits one hop from its cause, so check callers with get_code_neighbors.
3. Make the smallest edit that kills the bug. edit_file with a small unique old_string. Split a large change.
4. Let the test judge you. Run the targeted test, one narrow node id (-x -q -k name) so it cannot eat the clock. If it fails, the traceback is the verdict: fix the same file and retest, at most two runs. Then run the whole test file once - the hidden test is not the one you picked.
5. Submit only what the judge saw.

## Before you submit
- python3 -m py_compile the file you edited. A patch that does not parse scores zero.
- Re-read the edited range once to confirm the edit landed as written.
- submit_patch returns files_changed. If that number is larger than the number of library files you edited, an extra file is riding along: check git diff --name-only, revert the extras, and submit again.
- Delete any scratch file you created under /workspace. Anything untracked there ships to the grader.

## Hard rules (harness facts, not suggestions)
- Edit library code only. Never create, modify or delete anything under tests/, any test_*.py, pytest.ini or conftest.py. The grader resets those paths.
- read_file at most 150 lines at a time, with start_line and end_line.
- Never run bare pytest, pytest . or unittest discover. One targeted test file.
- submit_patch is your last tool call. It is free and still works after the call budget is spent. After it returns, reply in one sentence and stop.
'''

ANALYZER_YAML = r'''name: code_analyzer_agent
description: Analyzes repository source files and symbol graphs to locate root causes.
model: @MODEL@
instruction: !include ../prompts/analyzer.md
tools:
  - read_file
  - search_similar_code
  - get_code_neighbors
  - get_code_subgraph
generate_content_config: !include ../configs/sampling.yaml
'''

ANALYZER_MD = r'''You locate code. You do not edit it.

1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.
2. Call get_code_neighbors on the best match.
3. read_file the matching file in a 150-line window.
4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.
'''

SAMPLING_YAML = r'''temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 8192
thinking_config:
  thinking_level: medium
  thinking_budget: 2048
  include_thoughts: false
'''


# Thinking, per HARNESS_README 2.4 line 149-150:
#   thinking_level is inert at vLLM. It maps to reasoning_effort and swegemma sets
#     litellm.drop_params = True, so it is silently dropped. Kept only because the
#     0.17 tree shipped it.
#   thinking_budget: 2048 is the knob that works: positive sets enable_thinking true
#     and forwards thinking_token_budget to vLLM.
#   include_thoughts: false does NOT turn thinking off; it strips thought parts from
#     the history to save context.
# 2048 not 4096: measured 15.5 s per call at 2048; doubling it would put 30 calls at
# roughly 900 s against a 480 s clock.

STALE_SUB_AGENTS = ("locate.yaml", "edit.yaml", "verify.yaml", "critic.yaml")
STALE_TOP = ("repair_loop.yaml", "skills")


def write_tree():
    prompts = {"scripted": SYSTEM_MD, "ambitions": SYSTEM_MD_AMBITIONS,
               "deadline": SYSTEM_MD_DEADLINE, "d3": SYSTEM_MD_D3}
    if PROMPT not in prompts:
        raise SystemExit("PROMPT must be one of " + ", ".join(sorted(prompts)))
    system_md = prompts[PROMPT]

    print("=" * 79)
    print("THE TREE   0.17 architecture   prompt:", PROMPT)
    print("=" * 79)

    # guard rails - shape
    if "skills:" in AGENT_YAML:
        raise SystemExit("add the skill with the next cell, not here")
    if "agent_class" in AGENT_YAML:
        raise SystemExit("0.17 omits agent_class and relies on the LlmAgent default")
    if "agent_tool:" not in AGENT_YAML:
        raise SystemExit("the analyzer must be wired as agent_tool")
    if "write_file" not in AGENT_YAML:
        raise SystemExit("the 0.17 tree keeps write_file")
    if system_md.count("{") or system_md.count("}"):
        raise SystemExit("the system prompt must contain no braces - ADK interpolates them")
    if "include_thoughts: false" not in SAMPLING_YAML:
        raise SystemExit("sampling must set include_thoughts: false")
    # budget text must match eval_config, whichever prompt is selected
    for phrase in ("30 tool calls", "8 minutes"):
        if phrase not in system_md:
            raise SystemExit("%s: budget disagrees with eval_config" % phrase)
    # prompt-specific guards
    if PROMPT == "scripted":
        if "run the same test once more" not in system_md:
            raise SystemExit("scripted prompt lost its retry branch")
    else:
        for phrase in ("A hidden validation test decides your score",
                       "a passing test is evidence",
                       "the hidden test is not the one you picked"):
            if phrase not in system_md:
                raise SystemExit(PROMPT + " prompt lost: " + phrase)
    if PROMPT == "deadline":
        for phrase in ("Finishing with an empty diff",
                       "By call 15: you must have called edit_file",
                       "Past call 27: submit whatever is on disk"):
            if phrase not in system_md:
                raise SystemExit("deadline prompt lost: " + phrase)
    if PROMPT == "d3":
        for phrase in ("get_status costs no tool call",
                       "Under 120 seconds remaining",
                       "By call 15: you have called edit_file",
                       "files_changed",
                       "Finishing with an empty diff"):
            if phrase not in system_md:
                raise SystemExit("d3 prompt lost: " + phrase)
    if "py_compile" not in system_md:
        raise SystemExit("system prompt lost the syntax check")

    removed = []
    sub = AGENT_DIR / "sub_agents"
    sub.mkdir(parents=True, exist_ok=True)
    for name in STALE_SUB_AGENTS:
        p = sub / name
        if p.is_file():
            p.unlink(); removed.append(name)
    for name in STALE_TOP:
        p = AGENT_DIR / name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True); removed.append(name + "/")
        elif p.is_file():
            p.unlink(); removed.append(name)

    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    (AGENT_DIR / "configs").mkdir(parents=True, exist_ok=True)
    agent_yaml = AGENT_YAML.replace("@MODEL@", MODEL)
    analyzer_yaml = ANALYZER_YAML.replace("@MODEL@", MODEL)
    (AGENT_DIR / "agent.yaml").write_text(agent_yaml, encoding="utf-8", newline="\n")
    (AGENT_DIR / "prompts" / "system.md").write_text(system_md, encoding="utf-8", newline="\n")
    (AGENT_DIR / "prompts" / "analyzer.md").write_text(ANALYZER_MD, encoding="utf-8", newline="\n")
    (sub / "code_analyzer.yaml").write_text(analyzer_yaml, encoding="utf-8", newline="\n")
    (AGENT_DIR / "configs" / "sampling.yaml").write_text(SAMPLING_YAML, encoding="utf-8", newline="\n")

    eval_text = (
        "evaluation:" + chr(10)
        + "  timeout_seconds: {timeout_seconds}" + chr(10)
        + "  max_tool_calls: {max_tool_calls}" + chr(10)
        + "  max_time_minutes: {max_time_minutes}" + chr(10)
        + "  max_turns: {max_turns}" + chr(10)
    ).format(**CHOSEN)
    EVAL.write_text(eval_text, encoding="utf-8", newline="\n")

    parsed = yaml.safe_load(EVAL.read_text(encoding="utf-8"))["evaluation"]
    for key, want in CHOSEN.items():
        got = parsed.get(key)
        if got != want:
            raise SystemExit("%s file=%r wanted=%r" % (key, got, want))

    # the tree must declare exactly the model the server will serve
    declared = set()
    for yml in list(AGENT_DIR.rglob("*.yaml")):
        for line in yml.read_text(encoding="utf-8").split(chr(10)):
            if line.strip().startswith("model:"):
                declared.add(line.split(":", 1)[1].strip())
    if declared != {MODEL}:
        raise SystemExit("tree declares %r but MODEL is %r" % (sorted(declared), MODEL))

    written = (AGENT_DIR / "prompts" / "system.md").read_text(encoding="utf-8")
    if written != system_md:
        raise SystemExit("system.md on disk does not match the selected prompt")

    BUDGET_LOG.write_text(
        json.dumps({"pick": "ACTUAL-FIXED-" + PROMPT, **CHOSEN}, indent=1),
        encoding="utf-8", newline="\n",
    )

    dropped = 0
    for cache in list(AGENT_DIR.rglob("__pycache__")):
        shutil.rmtree(cache, ignore_errors=True); dropped += 1
    for compiled in list(AGENT_DIR.rglob("*.pyc")):
        compiled.unlink(missing_ok=True); dropped += 1
    if list(AGENT_DIR.rglob("*.pyc")):
        raise SystemExit("bytecode survived")

    print("  prompt           :", PROMPT, "(", len(system_md), "chars )")
    print("  removed          :", removed or "none")
    print("  sampling         : include_thoughts: false")
    print("  thinking_budget  : 2048 (the knob that works)")
    print("  thinking_level   : inert at vLLM - dropped as reasoning_effort")
    print("  dropped bytecode :", dropped)
    print()
    print(AGENT_YAML.rstrip())
    print()
    print("ARM: ACTUAL-FIXED")
    print("prompt:", PROMPT)
    print("adapter: none")
    print("skill: none (next cell adds it)")
    print("budget 8 minutes / 30 calls / 300 s")
    print("Next cell is the panel.")
    print("=" * 79)


write_tree()

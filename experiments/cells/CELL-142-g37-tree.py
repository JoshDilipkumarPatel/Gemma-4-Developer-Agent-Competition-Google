# CELL-142 - G37 tree: our 0.17 body, six measured weaknesses fixed, our own fix-shape prior added.
#
# This is NOT the public bundle. The base is the tree that scored 0.17 (submission 57078077,
# Cell 42 of gamma-mr-not-gamer (11).ipynb): 10 tools, code_analyzer, 8192 output, thinking 2048,
# temp 0.2, write_file. Four of those five files are byte-identical to that tree. Only the prompt and
# the budget change.
#
# SIX WEAKNESSES, EACH WITH EVIDENCE
#   1. 20 calls       -> 28   (a 129-task sweep: 50 -> 25 calls cost 14 tasks)
#   2. 8 min cap      -> 6    (120 tasks x (8 + 0.5) = 1,020 min against a 720 min wall)
#   3. no edit rule   -> edit by call 12   (10 of 20 traced tasks made no edit_file at all)
#   4. no contract    -> copy names, messages, status codes character for character
#   5. no docs route  -> docs_src/ line; 15 gold patches live there, 3 of them <= 11 lines
#   6. no fix shape   -> our own taxonomy: 43/129 fixes <= 5 lines, 91/129 single file, 0 insertions
#
# KEPT ON PURPOSE: write_file (11 tasks create a file), code_analyzer, the 0.17 sampling block.
# NOT ADDED: a skill (23 KB of candidates pushed a run across the 14,336 compaction line), a LoRA
# (base == adapter, byte-identical on 20 held-out tasks), graph tools as a mandatory step.
import hashlib
import os
import shutil
import zipfile
from pathlib import Path

LOCAL = os.environ.get("G37_LOCAL", "0") == "1"
AGENT_DIR = Path(os.environ.get("AGENT_DIR", "/kaggle/working/submission"))
ZIP = Path(os.environ.get("G37_ZIP", "/kaggle/working/submission.zip"))

PAYLOAD = {'agent.yaml': 'name: swe_baseline_agent\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include prompts/system.md\ntools:\n  - run_command\n  - read_file\n  - edit_file\n  - write_file\n  - get_status\n  - submit_patch\n  - get_code_neighbors\n  - search_similar_code\n  - get_code_subgraph\n  - agent_tool:\n      config_path: sub_agents/code_analyzer.yaml\n      skip_summarization: true\ngenerate_content_config: !include configs/sampling.yaml\n', 'configs/sampling.yaml': 'temperature: 0.2\ntop_p: 0.95\ntop_k: 64\nmax_output_tokens: 8192\nthinking_config:\n  thinking_level: medium\n  thinking_budget: 2048\n  include_thoughts: true\n', 'prompts/system.md': 'You are an autonomous software engineer. Resolve the issue under /workspace and stop.\n\n## Budget\nYou have at most 28 tool calls and 6 minutes. get_status is free and returns the time and the calls left. Do not explore the repository. Find the symbol, edit it, run one check, submit.\n\n## Fix shape\nMost issues here are one line: extend a condition, pass one more argument, or move a line that already exists. 43 of 129 reference fixes change five lines or fewer, and 91 of 129 touch a single file. Extend the logic that is already there. Do not rewrite a working body, do not rename, do not clean up.\nA new file is right only when the issue describes a file that does not exist yet.\n\n## Contract\nBefore your first tool call, list the exact names, messages, status codes, signatures and return values the issue requires. Copy them character for character. If the issue shows code, that code is the specification. A paraphrased string fails the hidden test.\n\n## Locate\n- Take file names, function names, class names and exception types from the problem statement.\n- First action is one command: git grep -n "<the most specific string from the issue>" -- \'*.py\' | head -20\n- Then read_file at most 150 lines around the hit, with start_line and end_line. One file.\n- If the issue is about documentation examples, the code is under docs_src/. List that directory and edit the tutorial file the issue names.\n- If git grep finds nothing, run one rg -n "word" -g "*.py" . and then stop searching.\n- Stop locating at call 8. A wrong edit can be corrected; no edit cannot.\n\n## Edit\n- By call 12 a source file must be edited, even if the theory is not complete. You can edit the same lines again after a check.\n- Edit one source file. Open a second one only when the targeted test names another symbol.\n- Edit library code only. Never create, modify or delete anything under tests/, any test_*.py, or any *_test.py. The grader resets those paths and drops those hunks.\n- Never modify /workspace/pytest.ini or /workspace/conftest.py.\n- Use edit_file with a small unique old_string, copied exactly from the file. Split a long change into several edits, one call each.\n- Adding to a tuple, list, dict or set: keep every existing entry and add only the new one.\n- Put scratch scripts in /tmp, never in /workspace. Delete any scratch file you made there before submit_patch.\n\n## Check\n- One check only: python3 -m py_compile FILE, then python3 -m pytest tests/test_mod.py -k test_name -q -x --tb=line\n- Never run bare pytest, pytest ., or unittest discover.\n- A red test about your own change: fix once, rerun once, then submit.\n- A test that cannot import, or fails in a file you did not touch, is the machine. Do not spend calls on it.\n- If a file you did not mean to change is modified, revert it with git checkout --.\n\n## Submit\n- Run git diff and read it. Every - line must be something you meant to remove.\n- Revert any path under tests/ and delete scratch files from /workspace.\n- Call submit_patch once, as the last tool call. It is free and works after the calls are spent.\n- A red local test is not the grader. Once an edit exists, submit. Never finish with an empty diff.\n- After submit_patch returns, reply with one sentence and stop.\n', 'prompts/analyzer.md': 'You locate code. You do not edit it.\n\n1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.\n2. Call get_code_neighbors on the best match.\n3. read_file the matching file in a 150-line window.\n4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.\n', 'sub_agents/code_analyzer.yaml': 'name: code_analyzer_agent\ndescription: Analyzes repository source files and symbol graphs to locate root causes.\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include ../prompts/analyzer.md\ntools:\n  - read_file\n  - search_similar_code\n  - get_code_neighbors\n  - get_code_subgraph\ngenerate_content_config: !include ../configs/sampling.yaml\n'}
BASE_SYSTEM = 'You are an autonomous software engineer. Resolve the issue under /workspace and stop.\n\n## Budget\nYou have at most 20 tool calls and 8 minutes. Do not explore the repository. Find the symbol, edit it, run one targeted test, submit.\n\n## Locate\n- Take file names, function names, class names, and exception types from the problem statement and hints.\n- If a symbol name is present, call search_similar_code with that symbol name only. Do not pass a sentence. The search index matches symbol names, not descriptions.\n- Use get_code_neighbors on the symbol the search returns. If the tool errors or the symbol is an async function and is missing, fall back to run_command with a single rg call, for example: rg -n "symbol_name" -g "*.py" -g "!tests/**"\n- read_file at most 150 lines at a time. Pass start_line and end_line. Never read a whole file in one call.\n\n## Edit\n- Edit one source file. Open a second source file only if the targeted test names another symbol.\n- Edit library code only. Never create, modify, or delete anything under tests/, any test_*.py, or any *_test.py.\n- Never modify /workspace/pytest.ini or /workspace/conftest.py.\n- Use edit_file with a small unique old_string. If the tool call would be long, split the change into several edits.\n- Put scratch scripts in /tmp, never in /workspace. Example: /tmp/repro.py. Delete any scratch file you created under /workspace before submit_patch.\n\n## Test\n- Run one targeted test file, not the suite. Example: python3 -m pytest tests/test_mod.py -k test_name -q\n- Never run bare pytest, pytest ., or unittest discover.\n- If a failure is in a file you did not mean to change, revert that file. Do not repair pre-existing failures.\n\n## Submit\n- Call submit_patch only after the targeted test has been run, and only as the last tool call.\n- If you changed a library file, submit that diff. An empty diff is not a completed task. Do not edit just to produce a diff.\n- submit_patch does not spend a tool call. get_status does not spend a tool call.\n- After submit_patch returns, reply with one sentence and stop. Do not edit again.\n'
EVAL_SUBMIT = 'evaluation:\n  timeout_seconds: 120\n  max_tool_calls: 28\n  max_time_minutes: 6\n  max_turns: 60\n'
EVAL_LOCAL = 'evaluation:\n  timeout_seconds: 120\n  max_tool_calls: 28\n  max_time_minutes: 4.5\n  max_turns: 60\n'

if AGENT_DIR.exists():
    shutil.rmtree(AGENT_DIR)
for rel, text in PAYLOAD.items():
    target = AGENT_DIR / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
(AGENT_DIR / "eval_config.yaml").write_text(EVAL_LOCAL if LOCAL else EVAL_SUBMIT, encoding="utf-8", newline="\n")

files = sorted(p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob("*") if p.is_file())
system = (AGENT_DIR / "prompts/system.md").read_text(encoding="utf-8")
root_yaml = (AGENT_DIR / "agent.yaml").read_text(encoding="utf-8")
sampling = (AGENT_DIR / "configs/sampling.yaml").read_text(encoding="utf-8")
eval_yaml = (AGENT_DIR / "eval_config.yaml").read_text(encoding="utf-8")
analyzer = (AGENT_DIR / "prompts/analyzer.md").read_text(encoding="utf-8")

checks = {
    "six files": len(files) == 6,
    "ten tools (0.17 body)": root_yaml.count("  - ") == 10,
    "write_file kept": "write_file" in root_yaml,
    "code_analyzer kept": "agent_tool" in root_yaml,
    "no adapter": "adapter:" not in root_yaml,
    "no skills key": "skills:" not in root_yaml,
    "28 calls": "max_tool_calls: 28" in eval_yaml,
    "6 or 4.5 minutes": ("max_time_minutes: 6" in eval_yaml) or ("max_time_minutes: 4.5" in eval_yaml),
    "never 8 minutes": "max_time_minutes: 8" not in eval_yaml,
    "0.17 sampling": sampling == "temperature: 0.2\ntop_p: 0.95\ntop_k: 64\nmax_output_tokens: 8192\nthinking_config:\n  thinking_level: medium\n  thinking_budget: 2048\n  include_thoughts: true\n",
    "0.17 analyzer": analyzer == "You locate code. You do not edit it.\n\n1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.\n2. Call get_code_neighbors on the best match.\n3. read_file the matching file in a 150-line window.\n4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.\n",
    "fix-shape prior": "43 of 129" in system and "91 of 129" in system,
    "contract rule": "Copy them character for character" in system,
    "grep first": "git grep -n" in system,
    "edit by 12": "By call 12 a source file must be edited" in system,
    "docs_src route": "docs_src/" in system,
    "write_file rule": "A new file is right only when" in system,
    "empty diff rule": "Never finish with an empty diff" in system,
    "no backslash": "\\" not in system,
    "no braces": "{" not in system and "}" not in system,
    "prompt is not the 0.17 one": system != BASE_SYSTEM,
}
fail = {k: v for k, v in checks.items() if not v}
print("checks:", sum(checks.values()), "/", len(checks))
if fail:
    print("FAILED:", fail)
assert not fail, fail

if ZIP.exists():
    ZIP.unlink()
with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for rel in files:
        zf.write(AGENT_DIR / rel, rel)
with zipfile.ZipFile(ZIP) as zf:
    members = zf.namelist()
    inner = zf.read("prompts/system.md").decode("utf-8")
assert len(members) == 6 and "agent.yaml" in members, members
assert not any(m.startswith(("skills/", "adapters/")) for m in members), members

print()
print("ARM: G37  (0.17 body + 6 fixes + fix-shape prior)")
print("tree_id:", hashlib.sha256("".join(PAYLOAD[k] for k in sorted(PAYLOAD)).encode()).hexdigest()[:12])
print("prompt bytes:", len(inner), "sha", hashlib.sha256(inner.encode()).hexdigest()[:16], "(0.17 was", len(BASE_SYSTEM), "bytes)")
print("budget is", "4.5" if LOCAL else "6", "minutes / 28 calls / 60 turns / 120 s")
print("zip bytes:", ZIP.stat().st_size, "| members:", members)

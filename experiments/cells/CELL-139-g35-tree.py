# CELL-139 - G35 tree. 0.17 body, one new behaviour, one clock.
#
# WHY THIS ARM EXISTS
#   Public 0.17 (submission 57078077) is the Cell 42 tree of gamma-mr-not-gamer (11).ipynb.
#   It scored 0.17 with a dead skill and no adapter. Two graded trees since then scored lower:
#   G24 (edit_lora) 0.12, G31 (repo-scout skill, 8 min) 0.08.
#   The trace data in the same notebook says why the loop wanders: 20 tasks, 319 run_command,
#   292 read_file, and search_similar_code called zero times. The one ranked retriever that is
#   already in the tool registry was never used.
#
# WHAT CHANGES AGAINST 0.17 - one behaviour, not four knobs
#   1. search_similar_code with one symbol name is the FIRST action. No shell before it.
#   2. edit_file is mandatory by call 6.
#   Everything else is the 0.17 tree byte for byte: same agent.yaml (write_file kept), same
#   sampling.yaml, same analyzer, same tools, same 20 calls / 30 turns.
#
# CLOCK: submit 6.0 min, local SCREEN 4.5 min. 8 is the hard limit and is not touched.
#   129 tasks x 6 min = 774 min if every task used its cap; the 12 h wall is 720 min, so this is
#   safe only because most tasks end far earlier. Local runs use 4.5 to keep a SCREEN near 45 min.
import hashlib
import os
import shutil
import zipfile
from pathlib import Path

LOCAL = os.environ.get("G35_LOCAL", "0") == "1"   # True writes 4.5 min for a local panel
AGENT_DIR = Path(os.environ.get("AGENT_DIR", "/kaggle/working/submission"))
ZIP = Path(os.environ.get("G35_ZIP", "/kaggle/working/submission.zip"))

PAYLOAD = {'agent.yaml': 'name: swe_baseline_agent\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include prompts/system.md\ntools:\n  - run_command\n  - read_file\n  - edit_file\n  - write_file\n  - get_status\n  - submit_patch\n  - get_code_neighbors\n  - search_similar_code\n  - get_code_subgraph\n  - agent_tool:\n      config_path: sub_agents/code_analyzer.yaml\n      skip_summarization: true\ngenerate_content_config: !include configs/sampling.yaml\n', 'configs/sampling.yaml': 'temperature: 0.2\ntop_p: 0.95\ntop_k: 64\nmax_output_tokens: 8192\nthinking_config:\n  thinking_level: medium\n  thinking_budget: 2048\n  include_thoughts: true\n', 'prompts/system.md': 'You are an autonomous software engineer. Resolve the issue under /workspace and stop.\n\n## Budget\nYou have at most 20 tool calls and 6 minutes. get_status is free: it returns the time and the calls left. Do not explore the repository. Locate, edit, run one check, submit.\n\n## Locate\nYour first action is search_similar_code with one exact symbol name from the issue. Never open a shell before this call.\n- The symbol name comes from the issue: a name in backticks, a class, a method, or a function. Pass that name only. Do not pass a sentence.\n- Call get_code_neighbors on the best symbol the search returns.\n- Then read_file the candidate path, at most 150 lines, with start_line and end_line.\n- If search_similar_code returns nothing usable, use exactly one run_command: rg -n "name" -g "*.py" -g "!tests/**" .\n- Never make more than two search calls. Stop searching at call 6.\n\n## Edit\n- By call 6 you must call edit_file, even if your theory is not complete. You can call edit_file again on the same lines after a test.\n- Edit one source file. Edit library code only. Never create, modify or delete anything under tests/, any test_*.py, or any *_test.py.\n- Never modify /workspace/pytest.ini or /workspace/conftest.py.\n- Use edit_file with a small unique old_string, copied exactly from the file. If the change is long, split it into several edits, one call each.\n- Put scratch scripts in /tmp, never in /workspace. Delete any scratch file you made under /workspace before submit_patch.\n\n## Test\n- Run one targeted test file, not the suite. Example: python3 -m pytest tests/test_mod.py -k test_name -q\n- Never run bare pytest, pytest ., or unittest discover.\n- If a failure is in a file you did not mean to change, revert that file. Do not repair pre-existing failures.\n- A test that cannot import is the machine, not your patch. Do not spend calls on it.\n\n## Submit\n- Call submit_patch as the last tool call, after a test or a patch attempt.\n- An empty diff scores zero. A small wrong patch can still pass. Never finish without a diff.\n- submit_patch and get_status do not spend a tool call.\n- After submit_patch returns, reply with one sentence and stop.\n', 'prompts/analyzer.md': 'You locate code. You do not edit it.\n\n1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.\n2. Call get_code_neighbors on the best match.\n3. read_file the matching file in a 150-line window.\n4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.\n', 'sub_agents/code_analyzer.yaml': 'name: code_analyzer_agent\ndescription: Analyzes repository source files and symbol graphs to locate root causes.\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include ../prompts/analyzer.md\ntools:\n  - read_file\n  - search_similar_code\n  - get_code_neighbors\n  - get_code_subgraph\ngenerate_content_config: !include ../configs/sampling.yaml\n'}
EVAL_SUBMIT = 'evaluation:\n  timeout_seconds: 120\n  max_tool_calls: 20\n  max_time_minutes: 6\n  max_turns: 30\n'
EVAL_LOCAL = 'evaluation:\n  timeout_seconds: 120\n  max_tool_calls: 20\n  max_time_minutes: 4.5\n  max_turns: 30\n'

if AGENT_DIR.exists():
    shutil.rmtree(AGENT_DIR)
for rel, text in PAYLOAD.items():
    target = AGENT_DIR / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
(AGENT_DIR / "eval_config.yaml").write_text(EVAL_LOCAL if LOCAL else EVAL_SUBMIT, encoding="utf-8", newline="\n")

# no skill, no adapter, no bytecode: this arm is the 0.17 body
for stray in ("skills", "adapters"):
    if (AGENT_DIR / stray).exists():
        shutil.rmtree(AGENT_DIR / stray)
for pycache in AGENT_DIR.rglob("__pycache__"):
    shutil.rmtree(pycache)

files = sorted(p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob("*") if p.is_file())
system = (AGENT_DIR / "prompts/system.md").read_text(encoding="utf-8")
root_yaml = (AGENT_DIR / "agent.yaml").read_text(encoding="utf-8")
sampling = (AGENT_DIR / "configs/sampling.yaml").read_text(encoding="utf-8")
eval_yaml = (AGENT_DIR / "eval_config.yaml").read_text(encoding="utf-8")

checks = {
    "six files": len(files) == 6,
    "agent.yaml at root": "agent.yaml" in files,
    "write_file kept": "write_file" in root_yaml,
    "search_similar_code kept": "search_similar_code" in root_yaml,
    "no adapter": "adapter:" not in root_yaml,
    "no skills key": "skills:" not in root_yaml,
    "first action rule": "Your first action is search_similar_code" in system,
    "edit by call 6": "By call 6 you must call edit_file" in system,
    "empty diff rule": "An empty diff scores zero" in system,
    "no backslash in prompt": "\\" not in system,
    "braces only expected": system.count("{") == 0 and system.count("}") == 0,
    "8192 output": "max_output_tokens: 8192" in sampling,
    "clock 4.5 or 6": "max_time_minutes: 6" in eval_yaml or "max_time_minutes: 4.5" in eval_yaml,
}
print(checks)
assert all(checks.values()), checks

# pack the zip the competition reads: agent.yaml at the archive root, nothing else
ZIP.parent.mkdir(parents=True, exist_ok=True)
if ZIP.exists():
    ZIP.unlink()
with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for rel in files:
        zf.write(AGENT_DIR / rel, rel)
with zipfile.ZipFile(ZIP) as zf:
    members = zf.namelist()
    inner = zf.read("prompts/system.md").decode("utf-8")
    root = zf.read("agent.yaml").decode("utf-8")
assert "agent.yaml" in members and len(members) == 6, members
assert not any(m.startswith(("skills/", "adapters/")) or m.endswith(".pyc") for m in members), members
assert "Your first action is search_similar_code" in inner
assert root.splitlines()[0] == "name: swe_baseline_agent", root.splitlines()[0]

print()
print("ARM: G35  (0.17 body + ranked search first + edit by call 6)")
print("tree_id:", hashlib.sha256("".join(PAYLOAD[k] for k in sorted(PAYLOAD)).encode()).hexdigest()[:12])
print("prompt sha256:", hashlib.sha256(inner.encode()).hexdigest()[:16], "bytes:", len(inner))
print("budget is", "4.5" if LOCAL else "6", "minutes / 20 calls / 30 turns / 120 s")
print("zip bytes:", ZIP.stat().st_size, "| members:", members)
print("12h arithmetic: 129 x 6 = 774 min of cap against a 720 min wall -> tail is safe only while the")
print("average task ends under ~4.6 min; SCREEN must show zero budget deaths before this ships.")

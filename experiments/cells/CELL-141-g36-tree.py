# CELL-141 - G36 tree: the public 0.24 shape, rebuilt.
#
# EVIDENCE (public, 9 Oct guide + Ayush Thakur's 129-task ablation + the E4B writeup):
#   * the bundles at 0.24 share: one agent, graph tools NOT registered, 28 calls, an early-edit rule,
#     and a prompt that copies the contract from the issue (exact names, messages, status codes).
#   * all 21 semantic searches in a 129-task run returned nothing: search_similar_code is a dead lever.
#   * cutting the tool budget 50 -> 25 cost 14 tasks: keep 28 calls.
#   * thinking off halves resolves (23 vs 48); thinking 2048 vs 4096 is inside noise (50 vs 48).
#   * an empty patch resolves 5 of 129 tasks, so 0.08 is the floor, not a result.
#
# G36 = 6 tools, no sub-agent, no skill, no adapter + contract-first prompt + edit by call 12.
# Clock: local 4.5, submission 6. 8 is never used: 120 tasks x (8 + 0.5) = 1,020 min against 720.
import hashlib
import os
import shutil
import zipfile
from pathlib import Path

LOCAL = os.environ.get("G36_LOCAL", "0") == "1"
AGENT_DIR = Path(os.environ.get("AGENT_DIR", "/kaggle/working/submission"))
ZIP = Path(os.environ.get("G36_ZIP", "/kaggle/working/submission.zip"))

PAYLOAD = {'agent.yaml': 'name: swe_agent\nmodel: gemma-4-31b-it-qat-w4a16-ct\ninstruction: !include prompts/system.md\ntools:\n  - run_command\n  - read_file\n  - edit_file\n  - write_file\n  - get_status\n  - submit_patch\ngenerate_content_config: !include configs/sampling.yaml\n', 'configs/sampling.yaml': 'temperature: 0.2\ntop_p: 0.95\ntop_k: 64\nmax_output_tokens: 8192\nthinking_config:\n  thinking_level: medium\n  thinking_budget: 2048\n  include_thoughts: true\n', 'prompts/system.md': 'You fix one issue in the repository at /workspace with the smallest source change. Hidden tests are applied to your git diff afterwards. An empty diff scores zero.\n\nBudget: 28 tool calls and 6 minutes. When either runs out, the working tree is graded as it is. get_status is free and returns the time and the calls left.\n\n## Contract first\nBefore your first tool call, write down the exact names, messages, status codes, signatures and return values the issue requires. Copy them character for character. A paraphrased string fails the hidden test. If the issue shows code, that code is the specification.\n\n## Locate\n- One command: git grep -n "<the most specific string from the issue>" -- \'*.py\' | head -20\n- Take the string from the issue: an error message, a name in backticks, a class, a method. Never a whole sentence.\n- Read at most 120 lines around the hit, with start_line and end_line. One file. A second file only when the issue or the test names it.\n- If the issue is about documentation examples, the code lives under docs_src/. List that directory and edit the tutorial file the issue names.\n- If git grep finds nothing, run one rg -n "word" -g "*.py" . and stop searching after that.\n- Never open more than two search commands. Locating stops at call 8.\n\n## Edit\n- By your 12th tool call a source file must be edited. If you are unsure, edit the most likely function then. You can edit the same lines again after a check.\n- Smallest change that fixes the behaviour. No rename, no cleanup, no rewrite of code that works.\n- Adding to a tuple, list, dict or set: keep every existing entry and add only the new one.\n- A new file is sometimes the right answer: use write_file when the issue describes a file that does not exist.\n- Never touch tests/, test_*.py, *_test.py, pytest.ini or conftest.py. The grader resets them and drops those hunks.\n- Use edit_file with a small unique old_string copied exactly from the file. Split a long change into several edits, one call each.\n- Scratch scripts go in /tmp, never in /workspace.\n\n## Check\n- One check only: python3 -m py_compile FILE then python3 -m pytest tests/test_x.py -k name -q -x --tb=line\n- Never run bare pytest, pytest . or unittest discover.\n- A red test that is about your change: fix it once, rerun once, then submit.\n- A test that cannot import, or fails in a file you did not touch: that is the machine. Do not spend calls on it.\n- If the failure is in a file you did not mean to change, revert that file.\n\n## Submit\n- Run git diff and read it. Every - line must be something you meant to remove.\n- Revert any path under tests/ with git checkout -- and delete scratch files from /workspace.\n- Call submit_patch once, as the last tool call. It is free and works after the call budget is spent.\n- A red local test is not the grader. Once an edit exists, submit. Never finish with an empty diff.\n- After submit_patch returns, reply with one sentence and stop.\n'}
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
eval_yaml = (AGENT_DIR / "eval_config.yaml").read_text(encoding="utf-8")

checks = {
    "four files": len(files) == 4,
    "six tools": root_yaml.count("  - ") == 6,
    "no graph tools": not any(n in root_yaml for n in ("search_similar_code", "get_code_neighbors", "get_code_subgraph")),
    "no agent_tool": "agent_tool" not in root_yaml,
    "no adapter": "adapter:" not in root_yaml,
    "no skills": "skills:" not in root_yaml,
    "write_file kept": "write_file" in root_yaml,
    "contract first": "## Contract first" in system,
    "grep first": 'git grep -n' in system,
    "edit by 12": "12th tool call a source file must be edited" in system,
    "docs_src rule": "docs_src/" in system,
    "write_file rule": "use write_file when the issue describes a file" in system,
    "no backslash": "\\" not in system,
    "no braces": "{" not in system and "}" not in system,
    "28 calls": "max_tool_calls: 28" in eval_yaml,
    "never 8 min": "max_time_minutes: 8" not in eval_yaml,
}
print(checks)
assert all(checks.values()), checks

if ZIP.exists():
    ZIP.unlink()
with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for rel in files:
        zf.write(AGENT_DIR / rel, rel)
with zipfile.ZipFile(ZIP) as zf:
    members = zf.namelist()
    inner = zf.read("prompts/system.md").decode("utf-8")
assert len(members) == 4 and "agent.yaml" in members, members
assert not any(m.startswith(("skills/", "adapters/", "sub_agents/")) for m in members), members

print()
print("ARM: G36  (6 tools, contract-first, edit by 12, 28 calls)")
print("tree_id:", hashlib.sha256("".join(PAYLOAD[k] for k in sorted(PAYLOAD)).encode()).hexdigest()[:12])
print("prompt bytes:", len(inner), "sha", hashlib.sha256(inner.encode()).hexdigest()[:16])
print("budget is", "4.5" if LOCAL else "6", "minutes / 28 calls / 60 turns / 120 s")
print("zip bytes:", ZIP.stat().st_size, "| members:", members)

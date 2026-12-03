# Cell 133 - G26. Last writer before Cell 67B.
#
# Fuse: 0.17 public tree + D3 skill. One change vs 0.17: skills/repo-scout.
# Keep 0.17 clock (8 min, 25 calls, 120 s, 30 turns), sampling, write_file,
# graph tools, nested analyzer. No adapter. No 16384. No SequentialAgent.
# Always write the escape-free locate.py. Compile in a temp dir.
import base64
import hashlib
import json
import py_compile
import shutil
import tempfile
import zlib
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
EVAL = AGENT_DIR / "eval_config.yaml"
BUDGET_LOG = Path("/kaggle/working/ab_budget.json")
SKILL_MD = AGENT_DIR / "skills" / "repo-scout" / "SKILL.md"
LOCATE = AGENT_DIR / "skills" / "repo-scout" / "scripts" / "locate.py"

CHOSEN = {
    "timeout_seconds": 120,
    "max_tool_calls": 25,
    "max_time_minutes": 8,
    "max_turns": 30,
}

EXPECT_LOCATE_SHA = "cbd817d691c478c31e2d925f435fa327cf245ac1c75157c7641f164e91a59143"
EXPECT_LOCATE_BYTES = 23266
LOCATE_PAYLOAD = (
    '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'
)

SKILL_PAYLOAD = (
    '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'
    'IKSqGQ=='
)

AGENT_YAML = """name: swe_agent
agent_class: LlmAgent
description: Read the issue, find the one file, change it, test it, submit.
model: gemma-4-31b-it-qat-w4a16-ct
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
skills:
  - skills/repo-scout
generate_content_config: !include configs/sampling.yaml
"""

ANALYZER_YAML = """name: code_analyzer_agent
description: Analyzes repository source files and symbol graphs to locate root causes.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/analyzer.md
tools:
  - read_file
  - search_similar_code
  - get_code_neighbors
  - get_code_subgraph
generate_content_config: !include ../configs/sampling.yaml
"""

SAMPLING_YAML = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 8192
thinking_config:
  thinking_level: medium
  thinking_budget: 2048
  include_thoughts: true
"""

ANALYZER_MD = """You locate code. You do not edit it.

1. Extract symbol names from the task. Call search_similar_code with a symbol name, not a sentence.
2. Call get_code_neighbors on the best match.
3. read_file the matching file in a 150-line window.
4. Reply with file paths, symbol names, and the line range to change. Do not propose a whole-file rewrite.
"""

SYSTEM_MD = """# Fix one bug in this repository

You have 8 minutes and 25 tool calls. Find the code, change it, check it once, submit.

## The issue

{problem_description}

## Locate

Call the repo-scout skill once. Run scripts/locate.py with the issue text. Use the first candidate source or the enclosing source. Do not grep first. Do not page the file.

If the skill fails, call search_similar_code with a symbol name from the issue, not a sentence. Then get_code_neighbors. Fallback: one rg call.

read_file at most 150 lines. Pass start_line and end_line.

A library file must be edited by tool call 8. A run still only reading at call 8 scores zero.

## Edit

Edit one library file. Open a second source file only if the targeted test names another symbol.
Use edit_file with a small unique old_string. Split a large change.
Never touch tests/, test_*.py, pytest.ini, or conftest.py.

Put scratch in /tmp via run_command. Never write_file under /workspace except the library edit. An untracked file ships in the patch. Delete any scratch under /workspace before submit_patch.

## Test

    python3 -m pytest TEST -k name -x -q

Never run bare pytest. If collection fails, that is the machine. Submit the library hunk anyway.

## Submit

Call submit_patch as the last tool call, then reply with no tool call.
"""


def _decode(payload: str) -> bytes:
    return zlib.decompress(base64.b64decode(payload))


def main():
    print("=" * 78)
    print("G26  0.17 tree + D3 skill. Clock 8 min / 25 calls. No adapter.")
    print("=" * 78)
    if "skills:" not in AGENT_YAML:
        raise SystemExit("G26 must declare skills/repo-scout")
    if "adapter:" in AGENT_YAML:
        raise SystemExit("G26 must not load an adapter")
    if "sub_agents:" in AGENT_YAML:
        raise SystemExit("G26 is one LlmAgent, not SequentialAgent")
    if "write_file" not in AGENT_YAML:
        raise SystemExit("G26 keeps 0.17 write_file")
    if AGENT_YAML.count("agent_tool:") != 1:
        raise SystemExit("G26 keeps the 0.17 analyzer")
    opens = SYSTEM_MD.count("{")
    closes = SYSTEM_MD.count("}")
    if opens != 1 or closes != 1 or "{problem_description}" not in SYSTEM_MD:
        raise SystemExit("prompt braces are wrong: %s %s" % (opens, closes))

    locate_bytes = _decode(LOCATE_PAYLOAD)
    skill_bytes = _decode(SKILL_PAYLOAD)
    if len(locate_bytes) != EXPECT_LOCATE_BYTES:
        raise SystemExit("locate payload size %s != %s" % (len(locate_bytes), EXPECT_LOCATE_BYTES))
    got = hashlib.sha256(locate_bytes).hexdigest()
    if got != EXPECT_LOCATE_SHA:
        raise SystemExit("locate payload sha mismatch")
    if 92 in locate_bytes:
        raise SystemExit("embedded locate.py contains a backslash")
    if not skill_bytes.startswith(b"---"):
        raise SystemExit("SKILL.md must start with YAML frontmatter")

    LOCATE.parent.mkdir(parents=True, exist_ok=True)
    LOCATE.write_bytes(locate_bytes)
    SKILL_MD.write_bytes(skill_bytes)
    written = LOCATE.read_bytes()
    print("  locate.py bytes:", len(written), "backslashes:", written.count(92))
    if written.count(92) != 0:
        raise SystemExit("wrote locate.py with backslashes")

    tmp = Path(tempfile.mkdtemp(prefix="g26_skill_"))
    try:
        copied = tmp / "locate.py"
        copied.write_bytes(written)
        py_compile.compile(str(copied), doraise=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("skill compiles")

    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    (AGENT_DIR / "configs").mkdir(parents=True, exist_ok=True)
    (AGENT_DIR / "sub_agents").mkdir(parents=True, exist_ok=True)
    (AGENT_DIR / "agent.yaml").write_text(AGENT_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "system.md").write_text(SYSTEM_MD, encoding="utf-8")
    (AGENT_DIR / "prompts" / "analyzer.md").write_text(ANALYZER_MD, encoding="utf-8")
    (AGENT_DIR / "sub_agents" / "code_analyzer.yaml").write_text(ANALYZER_YAML, encoding="utf-8")
    (AGENT_DIR / "configs" / "sampling.yaml").write_text(SAMPLING_YAML, encoding="utf-8")
    EVAL.write_text(
        "evaluation:\n"
        "  timeout_seconds: {timeout_seconds}\n"
        "  max_tool_calls: {max_tool_calls}\n"
        "  max_time_minutes: {max_time_minutes}\n"
        "  max_turns: {max_turns}\n".format(**CHOSEN),
        encoding="utf-8",
    )
    BUDGET_LOG.parent.mkdir(parents=True, exist_ok=True)
    BUDGET_LOG.write_text(json.dumps({"pick": "G26", **CHOSEN}, indent=1), encoding="utf-8")

    parsed = yaml.safe_load(EVAL.read_text(encoding="utf-8"))["evaluation"]
    for key, want in CHOSEN.items():
        gotv = parsed.get(key)
        if gotv != want:
            raise SystemExit("%s file=%r preset=%r" % (key, gotv, want))
    samp = yaml.safe_load((AGENT_DIR / "configs" / "sampling.yaml").read_text(encoding="utf-8"))
    if samp.get("max_output_tokens") != 8192:
        raise SystemExit("max_output_tokens must stay 8192")
    thinking = samp.get("thinking_config") or {}
    if thinking.get("thinking_budget") != 2048:
        raise SystemExit("thinking_budget must stay 2048")
    if "adapter:" in (AGENT_DIR / "agent.yaml").read_text(encoding="utf-8"):
        raise SystemExit("adapter leaked into agent.yaml")

    dropped = 0
    for cache in list(AGENT_DIR.rglob("__pycache__")):
        shutil.rmtree(cache, ignore_errors=True)
        dropped += 1
    for compiled in list(AGENT_DIR.rglob("*.pyc")):
        compiled.unlink(missing_ok=True)
        dropped += 1
    left = list(AGENT_DIR.rglob("*.pyc"))
    if left:
        raise SystemExit("bytecode still in submission: %s" % left[0])
    print("  dropped bytecode:", dropped)
    print()
    print((AGENT_DIR / "agent.yaml").read_text(encoding="utf-8").rstrip())
    print()
    print("ARM: G26")
    print("adapter: none")
    print("skill on root")
    print("write_file kept")
    print("budget is 8 minutes")
    print("max_tool_calls 25")
    print("max_output_tokens 8192")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Then Cell 101.")
    print("Do not re-run Cell 124, Cell 128, Cell 129, Cell 131, or Cell 132 after this cell.")
    print("=" * 78)


main()

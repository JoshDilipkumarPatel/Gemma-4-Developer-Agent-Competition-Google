# Cell 129 - G22. Last writer before Cell 67B.
#
# Keep G21-LORA (one agent, skill, adapter: edit_lora, 4.5 min).
# One change against that tree: make the patch survive Container B.
#
# Container A pytest is not the grade. Container B starts empty, applies
# only git diff, resets tests/conftest/pytest.ini, applies test_patch, pytest.
# Extra files in /workspace ship. Test edits are dropped. A rewritten tuple
# fails PASS_TO_PASS even if the new name works.
#
# sampling.yaml still has thinking_level: medium and max_output_tokens: 8192.
# README: with LoRA on vLLM omit thinking_level; use 4096 / 16384.
# Cell 89 left APPLY = False. This cell writes it.
import json
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
YAML_PATH = AGENT_DIR / "agent.yaml"
SAMPLING = AGENT_DIR / "configs" / "sampling.yaml"
SYSTEM = AGENT_DIR / "prompts" / "system.md"
EVAL = AGENT_DIR / "eval_config.yaml"
ADAPTER = AGENT_DIR / "adapters" / "edit_lora"
BUDGET_LOG = Path("/kaggle/working/ab_budget.json")

CHOSEN = {
    "timeout_seconds": 150,
    "max_tool_calls": 30,
    "max_time_minutes": 4.5,
    "max_turns": 60,
}

SAMPLING_TEXT = """temperature: 0.2
top_p: 0.95
top_k: 64
max_output_tokens: 16384
thinking_config:
  thinking_budget: 4096
  include_thoughts: true
"""

SYSTEM_MD = """# Fix one bug in this repository

You have 4.5 minutes and 30 tool calls. Find the code, change it, check it once, submit.

## The issue

{problem_description}

## Reach the file

Call the repo-scout skill once. Run scripts/locate.py with the issue text. Use the first candidate source or the enclosing source. Do not grep first. Do not page the file.

A library file must be edited by tool call 12. A run still only reading at call 12 scores zero.

## Edit

Gold fixes are a few lines in one library file. Add a guard, a flag, or a missing name.

Add to what is there. Do not rewrite it.
  a tuple: (a, b) -> (a, b, c)
  a condition: if x: -> if x and y:
A replacement deletes names that already pass. old_string is a few lines copied from the skill SOURCE. Split a large edit_file into small calls.

Never touch tests/, test files, pytest.ini, or conftest.py. Do not create a file in /workspace. A reproduction script becomes the patch and the second sandbox applies it. Use python3 -c. Scratch via run_command in /tmp.

## Check once, then submit

The pytest you run here is not the grade. A second empty sandbox applies only your git diff, resets tests, then runs hidden tests. Only the library hunk must ship.

    python3 -m pytest TEST -k name -x -q

If you added a name, assert two old names still work. One repair if that fails. If collection fails, that is the machine. Submit.

Call submit_patch, then reply with no tool call.
"""


def main():
    print("=" * 78)
    print("G22  LoRA kept. Patch must survive Container B")
    print("=" * 78)
    if not YAML_PATH.is_file():
        raise SystemExit("run Cell 124 then Cell 128 first")
    text = YAML_PATH.read_text(encoding="utf-8")
    if "skills:" not in text:
        raise SystemExit("no skills:. Run Cell 124 first")
    if "sub_agents:" in text:
        raise SystemExit("sub_agents still present. Run Cell 124 first")
    if "adapter: edit_lora" not in text:
        raise SystemExit("no adapter: edit_lora. Run Cell 128 first")
    if not (ADAPTER / "adapter_model.safetensors").is_file():
        raise SystemExit("adapters/edit_lora missing. Run Cell 123 before Cell 46")

    opens = SYSTEM_MD.count("{")
    closes = SYSTEM_MD.count("}")
    if opens != 1 or closes != 1 or "{problem_description}" not in SYSTEM_MD:
        raise SystemExit("prompt braces are wrong: %s %s" % (opens, closes))
    if "thinking_level" in SAMPLING_TEXT:
        raise SystemExit("sampling still has thinking_level")

    SAMPLING.parent.mkdir(parents=True, exist_ok=True)
    SAMPLING.write_text(SAMPLING_TEXT, encoding="utf-8")
    parsed = yaml.safe_load(SAMPLING.read_text(encoding="utf-8"))
    thinking = parsed.get("thinking_config") or {}
    if "thinking_level" in thinking:
        raise SystemExit("thinking_level still in file")
    if parsed.get("max_output_tokens") != 16384:
        raise SystemExit("max_output_tokens is not 16384")
    if thinking.get("thinking_budget") != 4096:
        raise SystemExit("thinking_budget is not 4096")

    SYSTEM.write_text(SYSTEM_MD, encoding="utf-8")
    EVAL.write_text(
        "evaluation:\n"
        "  timeout_seconds: {timeout_seconds}\n"
        "  max_tool_calls: {max_tool_calls}\n"
        "  max_time_minutes: {max_time_minutes}\n"
        "  max_turns: {max_turns}\n".format(**CHOSEN),
        encoding="utf-8",
    )
    BUDGET_LOG.parent.mkdir(parents=True, exist_ok=True)
    BUDGET_LOG.write_text(json.dumps({"pick": "G22", **CHOSEN}, indent=1), encoding="utf-8")

    print(YAML_PATH.read_text(encoding="utf-8").rstrip())
    print()
    print("  sampling.yaml:")
    print(SAMPLING.read_text(encoding="utf-8").rstrip())
    print()
    print("ARM: G22")
    print("adapter: edit_lora")
    print("budget is 4.5 minutes")
    print("sampling omits thinking_level")
    print("max_output_tokens 16384")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Then Cell 101.")
    print("Do not re-run Cell 87 or Cell 124 after this cell.")
    print("=" * 78)


main()

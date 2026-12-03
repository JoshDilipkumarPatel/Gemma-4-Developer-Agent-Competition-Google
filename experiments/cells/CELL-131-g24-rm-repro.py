# Cell 131 - G24. Last writer before Cell 67B.
#
# Keep G23 (LoRA, 16384, stored-choice return).
# One change: delete scratch files under /workspace before submit_patch.
# G23 Cell 101: requests_7205 shipped repro.py. git add -N includes it.
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
YAML_PATH = AGENT_DIR / "agent.yaml"
SAMPLING = AGENT_DIR / "configs" / "sampling.yaml"
SYSTEM = AGENT_DIR / "prompts" / "system.md"
ADAPTER = AGENT_DIR / "adapters" / "edit_lora"

MARKER_CHOICE = "return the stored choice, not the typed text"
MARKER_RM = "rm -f /workspace/repro.py"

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

If you add case-insensitive matching, return the stored choice, not the typed text.
  choices=["foo","bar"], user types "FoO" -> return "foo".
Read the rest of the function. The compare is not the return.

Never touch tests/, test files, pytest.ini, or conftest.py. Do not create a file in /workspace. A reproduction script becomes the patch and the second sandbox applies it. Use python3 -c. Scratch via run_command in /tmp.

## Check once, then submit

The pytest you run here is not the grade. A second empty sandbox applies only your git diff, resets tests, then runs hidden tests. Only the library hunk must ship.

    python3 -m pytest TEST -k name -x -q

If you added a name, assert two old names still work. One repair if that fails. If collection fails, that is the machine.

Before submit_patch, run:

    rm -f /workspace/repro.py /workspace/reproduce.py /workspace/reproduce_issue.py /workspace/reproduction_script.py

Then call submit_patch, then reply with no tool call.
"""


def main():
    print("=" * 78)
    print("G24  LoRA kept. Delete repro.py then submit")
    print("=" * 78)
    text = YAML_PATH.read_text(encoding="utf-8")
    if "adapter: edit_lora" not in text:
        raise SystemExit("run Cell 128 first")
    if "skills:" not in text or "sub_agents:" in text:
        raise SystemExit("run Cell 124 first")
    if not (ADAPTER / "adapter_model.safetensors").is_file():
        raise SystemExit("run Cell 123 before Cell 46")
    parsed = yaml.safe_load(SAMPLING.read_text(encoding="utf-8"))
    thinking = parsed.get("thinking_config") or {}
    if "thinking_level" in thinking:
        raise SystemExit("sampling still has thinking_level. Run Cell 129 first")
    if parsed.get("max_output_tokens") != 16384:
        raise SystemExit("max_output_tokens is not 16384. Run Cell 129 first")
    if MARKER_CHOICE not in SYSTEM_MD:
        raise SystemExit("lost the G23 stored-choice line")
    if MARKER_RM not in SYSTEM_MD:
        raise SystemExit("rm marker missing")
    opens = SYSTEM_MD.count("{")
    closes = SYSTEM_MD.count("}")
    if opens != 1 or closes != 1 or "{problem_description}" not in SYSTEM_MD:
        raise SystemExit("prompt braces are wrong")
    SYSTEM.write_text(SYSTEM_MD, encoding="utf-8")
    print(SYSTEM.read_text(encoding="utf-8").rstrip())
    print()
    print("ARM: G24")
    print("adapter: edit_lora")
    print("budget is 4.5 minutes")
    print("sampling omits thinking_level")
    print("max_output_tokens 16384")
    print("rm repro.py before submit")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Then Cell 101.")
    print("Do not re-run Cell 124 or Cell 130 after this cell.")
    print("=" * 78)


main()

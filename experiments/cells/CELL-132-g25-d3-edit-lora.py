# Cell 132 - G25. Last writer before Cell 67B.
#
# Cheap Hypothesis-2 cell. No new train.
# Restore D3: SequentialAgent locate -> edit -> verify.
# locate keeps the skill, no adapter.
# edit gets adapter: edit_lora (files already in the tree from Cell 123).
# Keep G24 sampling (16384, no thinking_level) and rm-repro on verify.
# Do not re-run Cell 124 after this cell.
import shutil
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
YAML_PATH = AGENT_DIR / "agent.yaml"
SAMPLING = AGENT_DIR / "configs" / "sampling.yaml"
ADAPTER = AGENT_DIR / "adapters" / "edit_lora"
LOCATE = AGENT_DIR / "skills" / "repo-scout" / "scripts" / "locate.py"
EVAL = AGENT_DIR / "eval_config.yaml"

AGENT_YAML = """name: swe_agent
agent_class: SequentialAgent
description: Locate the file, edit it, then submit.
sub_agents:
  - config_path: sub_agents/locate.yaml
  - config_path: sub_agents/edit.yaml
  - config_path: sub_agents/verify.yaml
"""

LOCATE_YAML = """name: locate_agent
description: Find the file and the source. Do not edit.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/locate.md
output_key: locate_report
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - get_status
skills:
  - skills/repo-scout
generate_content_config: !include ../configs/sampling.yaml
"""

EDIT_YAML = """name: edit_agent
description: Edit the named library file. Do not submit.
model: gemma-4-31b-it-qat-w4a16-ct
adapter: edit_lora
instruction: !include ../prompts/edit.md
output_key: edit_report
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - edit_file
  - get_status
generate_content_config: !include ../configs/sampling.yaml
"""

VERIFY_YAML = """name: verify_agent
description: One test, then submit. Do not edit.
model: gemma-4-31b-it-qat-w4a16-ct
instruction: !include ../prompts/verify.md
disallow_transfer_to_parent: true
disallow_transfer_to_peers: true
tools:
  - run_command
  - submit_patch
  - get_status
generate_content_config: !include ../configs/sampling.yaml
"""

LOCATE_MD = """Find the file and the symbol. Hand the source over. Do not edit.

The task is: {problem_description}

Call the repo-scout skill once. Run scripts/locate.py with the issue text. Use the first candidate source or the enclosing source. Do not grep first.

Report FILE, SYMBOL, LINES, and SOURCE copied from the skill. Stop after that report.
"""

EDIT_MD = """Edit the library file named in {locate_report}. The SOURCE is in that report. Do not submit.

Add to what is there. Do not rewrite it.
  a tuple: (a, b) -> (a, b, c)
  a condition: if x: -> if x and y:
old_string is a few lines copied from SOURCE. Split a large edit_file.

If you add case-insensitive matching, return the stored choice, not the typed text.
  choices=["foo","bar"], user types "FoO" -> return "foo".

Never touch tests/, pytest.ini, or conftest.py. Do not create a file in /workspace. Scratch via run_command in /tmp.

Call edit_file by tool call 6.
"""

VERIFY_MD = """Run one targeted test, then submit. Do not edit.

Call get_status first. It is free.

    python3 -m pytest TEST -k name -x -q

If collection fails, submit anyway.

Before submit_patch, run:

    rm -f /workspace/repro.py /workspace/reproduce.py /workspace/reproduce_issue.py /workspace/reproduction_script.py

Then call submit_patch. It is free and ends the session.
"""


def _braces(text, allowed):
    n = text.count("{")
    if n != text.count("}"):
        raise SystemExit("brace mismatch")
    for token in allowed:
        text = text.replace("{" + token + "}", "")
    if "{" in text or "}" in text:
        raise SystemExit("unexpected braces")


def main():
    print("=" * 78)
    print("G25  D3 tree. edit_lora on edit only. Skill on locate.")
    print("=" * 78)
    if not (ADAPTER / "adapter_model.safetensors").is_file():
        raise SystemExit("run Cell 123 before Cell 46")
    if not LOCATE.is_file() or LOCATE.stat().st_size != 23266:
        raise SystemExit("run Cell 124 first so locate.py is 23266 B")
    if LOCATE.read_bytes().count(92) != 0:
        raise SystemExit("locate.py has backslashes")
    parsed = yaml.safe_load(SAMPLING.read_text(encoding="utf-8"))
    thinking = parsed.get("thinking_config") or {}
    if "thinking_level" in thinking:
        raise SystemExit("run Cell 129 first")
    if parsed.get("max_output_tokens") != 16384:
        raise SystemExit("max_output_tokens is not 16384")

    _braces(LOCATE_MD, ["problem_description"])
    _braces(EDIT_MD, ["locate_report"])
    _braces(VERIFY_MD, [])
    if "adapter: edit_lora" not in EDIT_YAML:
        raise SystemExit("edit yaml missing adapter")
    if "adapter:" in LOCATE_YAML or "adapter:" in VERIFY_YAML or "adapter:" in AGENT_YAML:
        raise SystemExit("adapter must be on edit only")
    if "skills:" not in LOCATE_YAML:
        raise SystemExit("locate must declare the skill")
    if "run_command" not in LOCATE_YAML:
        raise SystemExit("locate must have run_command")
    if "edit_file" in LOCATE_YAML or "submit_patch" in LOCATE_YAML:
        raise SystemExit("locate must not edit or submit")
    if "edit_file" in VERIFY_YAML:
        raise SystemExit("verify must not edit")
    if "submit_patch" in EDIT_YAML:
        raise SystemExit("edit must not submit")

    (AGENT_DIR / "sub_agents").mkdir(parents=True, exist_ok=True)
    (AGENT_DIR / "prompts").mkdir(parents=True, exist_ok=True)
    YAML_PATH.write_text(AGENT_YAML, encoding="utf-8")
    (AGENT_DIR / "sub_agents" / "locate.yaml").write_text(LOCATE_YAML, encoding="utf-8")
    (AGENT_DIR / "sub_agents" / "edit.yaml").write_text(EDIT_YAML, encoding="utf-8")
    (AGENT_DIR / "sub_agents" / "verify.yaml").write_text(VERIFY_YAML, encoding="utf-8")
    (AGENT_DIR / "prompts" / "locate.md").write_text(LOCATE_MD, encoding="utf-8")
    (AGENT_DIR / "prompts" / "edit.md").write_text(EDIT_MD, encoding="utf-8")
    (AGENT_DIR / "prompts" / "verify.md").write_text(VERIFY_MD, encoding="utf-8")
    EVAL.write_text(
        "evaluation:\n"
        "  timeout_seconds: 150\n"
        "  max_tool_calls: 30\n"
        "  max_time_minutes: 4.5\n"
        "  max_turns: 60\n",
        encoding="utf-8",
    )
    for cache in AGENT_DIR.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)
    leftover = list(AGENT_DIR.rglob("*.pyc"))
    if leftover:
        raise SystemExit("pyc remain: " + leftover[0].as_posix())

    print(YAML_PATH.read_text(encoding="utf-8").rstrip())
    print("--- edit.yaml ---")
    print((AGENT_DIR / "sub_agents" / "edit.yaml").read_text(encoding="utf-8").rstrip())
    print()
    print("ARM: G25")
    print("adapter on edit only")
    print("locate has skill")
    print("locate has run_command")
    print("budget is 4.5 minutes")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Then Cell 101.")
    print("Do not re-run Cell 124 after this cell.")
    print("=" * 78)


main()

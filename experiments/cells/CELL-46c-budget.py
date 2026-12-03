# Cell 46c - write the SHIPPED budget, print it, and prove it parses the way Cell 67 reads it.
# Three things this cell must get right, all learned the hard way:
#   * the file keeps its top-level "evaluation:" mapping, because Cell 67 does
#     yaml.safe_load(eval_config.yaml)["evaluation"];
#   * ab_budget.json is rewritten too, otherwise Cell 67 prints a stale "budget in force" line;
#   * nothing here is typed twice. Every check derives from the preset that wrote the file.
#
# WHY 8 MINUTES AND NOT 4.5. The old cap was 4.5, sized as "120 tasks x 4.5 min = 9 hours".
# The hidden set is 58 tasks, not 120. Measured on the same tree: 4.5 minutes produced 14
# budget deaths across 30 tasks, 8 minutes produced 3. 58 x 8 min is 7.7 hours of agent
# time, and with setup it lands near 9 hours - inside the 12-hour cap with room to spare.
# The cap was protecting a budget twice the size we need.
#
# WHAT WENT WRONG BEFORE. Four separate times a number was written in one place and
# asserted in another, and they drifted:
#     writes timeout_seconds 150 ... asserted 300
#     writes max_turns 80       ... asserted 60
#     writes 4.5 minutes        ... printed "4.5 min" after the preset moved to 8.0
# The loop at the bottom compares the file against the dict, so it cannot drift again.
import json
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
EVAL = AGENT_DIR / "eval_config.yaml"
BUDGET_LOG = Path("/kaggle/working/ab_budget.json")

PICK = "S"
SETTINGS = {
    "A": {"timeout_seconds": 150, "max_tool_calls": 30, "max_time_minutes": 8.0, "max_turns": 60},
    "B": {"timeout_seconds": 150, "max_tool_calls": 30, "max_time_minutes": 15.0, "max_turns": 60},
    "S": {"timeout_seconds": 150, "max_tool_calls": 30, "max_time_minutes": 8.0, "max_turns": 60},
}
assert PICK in SETTINGS, PICK
chosen = SETTINGS[PICK]
assert chosen["max_time_minutes"] == 8.0, "the shipped bundle declares 8 minutes"
assert chosen["max_tool_calls"] == 30, "30 calls is the rail agreed with the clock"
assert chosen["max_turns"] == 60, "60 turns, the original value"
assert chosen["timeout_seconds"] == 150, "one command may not exceed half the task clock"
assert chosen["max_time_minutes"] * 58 + 58 <= 720, "58 tasks must fit the 12-hour cap"

EVAL.write_text(
    "evaluation:\n"
    "  timeout_seconds: {timeout_seconds}\n"
    "  max_tool_calls: {max_tool_calls}\n"
    "  max_time_minutes: {max_time_minutes}\n"
    "  max_turns: {max_turns}\n".format(**chosen),
    encoding="utf-8",
)
BUDGET_LOG.write_text(json.dumps({"pick": PICK, **chosen}, indent=1), encoding="utf-8")

print(EVAL.read_text(encoding="utf-8"))
print("ab_budget.json:", BUDGET_LOG.read_text(encoding="utf-8"))

# the exact read Cell 67 performs
parsed = yaml.safe_load(EVAL.read_text(encoding="utf-8"))
assert "evaluation" in parsed, "eval_config.yaml lost its 'evaluation:' wrapper"

# Derived from the preset that wrote this file, never retyped.
for _key, _want in chosen.items():
    _got = parsed["evaluation"].get(_key)
    assert _got == _want, (
        "%s: the file says %r, the preset says %r" % (_key, _got, _want)
    )

# And the summary line derives too, so it cannot announce a budget it never wrote.
print(
    "parses as Cell 67 expects | budget", PICK, "|",
    chosen["max_time_minutes"], "min /", chosen["max_tool_calls"], "calls /",
    chosen["timeout_seconds"], "s /", chosen["max_turns"], "turns |",
    "%.1f h for 58 tasks | 12h check ok"
    % (58 * (chosen["max_time_minutes"] + 1.5) / 60),
)

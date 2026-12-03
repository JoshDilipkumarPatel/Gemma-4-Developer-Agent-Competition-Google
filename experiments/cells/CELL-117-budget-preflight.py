# Cell 117 - TEN-SECOND PRE-FLIGHT. Prove the clock is 8 minutes before spending four hours.
#
# WHY THIS EXISTS. For sixteen arms the wall landed between 270.9 and 276.8 seconds, and the
# cause was not the harness, the model, or the multi-agent tree. Cell 46c wrote
# max_time_minutes 4.5 and asserted that 4.5 was correct - and it ran after every cell that
# tried to change it. A run of four hours would have measured a clock we did not choose.
#
# The lesson is not "check the cell". It is that a number written by one cell and asserted by
# another needs to be read back from the file the evaluator will actually use, immediately
# before the panel starts.
#
# THIS CELL WRITES NOTHING. It reads and it refuses.
import json
import pathlib

import yaml

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
EVAL = AGENT_DIR / "eval_config.yaml"

EXPECTED = {"timeout_seconds": 240, "max_tool_calls": 28,
            "max_time_minutes": 8.0, "max_turns": 80}


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 80)
    print("PRE-FLIGHT - what the evaluator will actually use")
    print("=" * 80)
    if not EVAL.is_file():
        raise SystemExit("no %s - the budget was never written" % EVAL)
    raw = EVAL.read_text(encoding="utf-8")
    print("  file:")
    for line in raw.splitlines():
        print("      " + line)
    try:
        parsed = yaml.safe_load(raw)["evaluation"]
    except Exception as exc:
        raise SystemExit("eval_config.yaml does not parse as {evaluation: ...}: %s" % exc)
    print()
    print("  %-22s %-10s %-10s %s" % ("setting", "file", "needed", "verdict"))
    problems = []
    for key, want in EXPECTED.items():
        got = parsed.get(key)
        same = (float(got) == float(want)) if isinstance(want, float) else (got == want)
        if not same:
            problems.append("%s is %r, needed %r" % (key, got, want))
        print("  %-22s %-10s %-10s %s" % (key, got, want, "ok" if same else "MISMATCH"))
    # the tree shape, so a wrong notebook is caught here too
    root = AGENT_DIR / "agent.yaml"
    root_text = root.read_text(encoding="utf-8") if root.is_file() else ""
    sub = AGENT_DIR / "sub_agents"
    n_sub = len(list(sub.glob("*.yaml"))) if sub.is_dir() else 0
    if "name: swe_agent" in root_text and n_sub == 0:
        shape = "single agent (swe_agent, no sub_agents)"
    elif n_sub:
        shape = "%d sub-agents" % n_sub
    else:
        shape = "unknown"
    print()
    print("  tree shape :", shape)
    print("  root tools :", root_text.count("  - ") if root_text else "-")
    print()
    if problems:
        print("  REFUSING TO CONTINUE:")
        for p in problems:
            print("    - " + p)
        print("  The panel would measure a clock we did not choose.")
        print("=" * 80)
        raise SystemExit(1)
    print("  budget is 8 minutes. The panel will use it.")
    print()
    print("  One more thing worth writing down before the run:")
    print("    the previous wall was 270.9 to 276.8 s, which was the 4.5-minute cap")
    print("    the recorded first edits were at call 29, 32 and 31 of 30")
    print("    if this run still dies near 480 s, the clock was not the binding limit")
    print("    if edits start landing near call 12, the handoff was")
    print("=" * 80)


_run()

# Cell 134 - G28. Last writer before Cell 67B.
#
# One change vs G26: base model gemma-4-12b-it-qat-w4a16-ct.
# Same tree otherwise: skill, 8 min, 25 calls, no adapter, 8192.
# Run AFTER Cell 133. NEW kernel. Attach the 12B w4a16-ct checkpoint.
# Cell 46 must serve that checkpoint. YAML 12B + server 31B is a dead panel.
#
# Live ALLOWED_MODEL_NAMES decides. Old HARNESS_README said 31B only.
# New README (692 lines) lists four qat-w4a16-ct models. If the installed
# swegemma set does not contain 12B, this cell stops.
from pathlib import Path

import yaml

AGENT_DIR = Path("/kaggle/working/submission")
MODEL = "gemma-4-12b-it-qat-w4a16-ct"
OLD = "gemma-4-31b-it-qat-w4a16-ct"


def main():
    print("=" * 78)
    print("G28  G26 tree. Model 12B w4a16-ct. Clock 8 min / 25 calls.")
    print("=" * 78)
    agent = AGENT_DIR / "agent.yaml"
    if not agent.is_file():
        raise SystemExit("run Cell 133 first")
    text = agent.read_text(encoding="utf-8")
    if "skills:" not in text:
        raise SystemExit("run Cell 133 first so skills are on the root")
    if "adapter:" in text:
        raise SystemExit("G28 keeps no adapter")
    if "sub_agents:" in text:
        raise SystemExit("G28 is one LlmAgent")

    allowed = None
    try:
        from swegemma.config import ALLOWED_MODEL_NAMES as ALLOWED

        allowed = frozenset(ALLOWED)
        print("ALLOWED_MODEL_NAMES:", sorted(allowed))
    except Exception as exc:
        print("ALLOWED_MODEL_NAMES unread:", type(exc).__name__, exc)
        print("falling back to new README four-model set")
        allowed = frozenset(
            {
                "gemma-4-31b-it-qat-w4a16-ct",
                "gemma-4-12b-it-qat-w4a16-ct",
                "gemma-4-e4b-it-qat-w4a16-ct",
                "gemma-4-e2b-it-qat-w4a16-ct",
            }
        )
    if MODEL not in allowed:
        raise SystemExit(
            "STOP: %s is not in ALLOWED_MODEL_NAMES. Keep 31B G26." % MODEL
        )
    print("12B is in ALLOWED_MODEL_NAMES")

    n = 0
    for path in AGENT_DIR.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".yaml", ".yml", ".md"}:
            continue
        raw = path.read_text(encoding="utf-8")
        if OLD not in raw:
            continue
        path.write_text(raw.replace(OLD, MODEL), encoding="utf-8")
        n += 1
        print("  rewrote", path.relative_to(AGENT_DIR))
    if n == 0:
        raise SystemExit("no 31B model line found. Run Cell 133 first")

    root = yaml.safe_load(
        agent.read_text(encoding="utf-8").replace("!include", "#include")
    )
    if root.get("model") != MODEL:
        raise SystemExit("root model is %r" % root.get("model"))
    analyzer = AGENT_DIR / "sub_agents" / "code_analyzer.yaml"
    if analyzer.is_file():
        az = yaml.safe_load(
            analyzer.read_text(encoding="utf-8").replace("!include", "#include")
        )
        if az.get("model") != MODEL:
            raise SystemExit("analyzer model is %r" % az.get("model"))

    eval_cfg = yaml.safe_load((AGENT_DIR / "eval_config.yaml").read_text(encoding="utf-8"))
    ev = eval_cfg["evaluation"]
    if ev.get("max_time_minutes") != 8:
        raise SystemExit("clock drifted: %r" % ev)
    if ev.get("max_tool_calls") != 25:
        raise SystemExit("calls drifted: %r" % ev)

    print()
    print(agent.read_text(encoding="utf-8").rstrip())
    print()
    print("ARM: G28")
    print("model:", MODEL)
    print("adapter: none")
    print("budget is 8 minutes")
    print("max_tool_calls 25")
    print("Next cell is the panel (Cell 67B, MODE=SCREEN). Then Cell 101.")
    print("Do not re-run Cell 133 after this cell.")
    print("If Cell 46 served 31B, restart the kernel and attach the 12B checkpoint.")
    print("=" * 78)


main()

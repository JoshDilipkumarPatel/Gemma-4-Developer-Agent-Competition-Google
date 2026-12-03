# Cell 89 - SAMPLING: remove the one setting the harness README says to omit.
#
# THREE ARMS, THREE TIMES 5/30.
#
#   arm  resolved  edited  no_patch  budget_deaths
#   P1       5       15       15          15
#   P2       5       21        9          10
#   P3       5       23        7          12
#
# Every prompt and tool intervention did what it claimed: the agent edits far more often
# (15 -> 21 -> 23) and abandon far fewer tasks (15 -> 9 -> 7). None of it converted to
# a resolution. The frontier moved from "never edits" to "edits the wrong thing".
#
# WHY. Twelve tasks died in P3 and eleven of them produced nothing. Their call counts:
#
#   rich_3521   12 calls   rich_3052    9 calls   requests_7205  12 calls
#   rich_3063   13 calls   requests_6757 19 calls  requests_7505  15 calls
#   fastapi_11194 29 calls fastapi_11355 23 calls
#
# Eight of the twelve used only 9-29 of the 30 calls they were allowed. They did not run
# out of calls. They ran out of clock at 270.9 s, at a median of 14 calls. The 30-call
# budget is unreachable at this latency, so raising it would change nothing.
#
# AND THE CLOCK CANNOT BE RAISED. The budget is 12 hours TOTAL for roughly 120 hidden
# hidden tasks - about six minutes each, setup included. Our 4.5 min of agent time plus
# setup is already 11 of those 12 hours. A competing bundle declares 8 minutes and
# overruns by four hours. Time is fixed; speed is the only lever left.
#
# THE ONE UNTESTED SETTING. configs/sampling.yaml ships:
#
#   max_output_tokens: 8192
#   thinking_config:
#     thinking_level: medium      <- the README says to OMIT this
#     thinking_budget: 2048
#     include_thoughts: true
#
# HARNESS_README lines 147-149 document thinking_level as a value to leave unset when
# serving through vLLM's OpenAI-compatible endpoint: LiteLLM maps it onto OpenAI
# reasoning_* parameters and it collides with the thinking_config the model already
# receives. We have been sending it for every panel.
#
# This is the cheapest speed hypothesis available: removing a parameter cannot cost
# tokens, and if the collision is real it removes per-call overhead. It is a one-line
# change and it is the only setting in the bundle that the documentation calls wrong.
import pathlib
import yaml

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
SAMPLING = AGENT_DIR / "configs" / "sampling.yaml"


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("SAMPLING: omit thinking_level")
    print("=" * 78)
    if not SAMPLING.is_file():
        raise SystemExit("no %s - run Cell 44e first" % SAMPLING)

    before = SAMPLING.read_text(encoding="utf-8")
    config = yaml.safe_load(before)
    thinking = config.get("thinking_config") or {}
    print("  file            :", SAMPLING)
    print("  thinking_level  :", thinking.get("thinking_level", "(absent)"))
    print("  thinking_budget :", thinking.get("thinking_budget", "(absent)"))
    print("  include_thoughts:", thinking.get("include_thoughts", "(absent)"))
    print("  max_output_tokens:", config.get("max_output_tokens"))

    if "thinking_level" not in thinking:
        print()
        print("  ALREADY OMITTED - nothing to do. This tree is the speed arm.")
        print("=" * 78)
        return

    after = before.replace(
        "  thinking_level: medium" + chr(10),
        "",
        1,
    )
    if after == before:
        print("  anchor absent - sampling.yaml differs from the shipped text")
        print("=" * 78)
        return

    # verify before writing
    parsed = yaml.safe_load(after)
    checks = {
        "thinking_level removed":
            "thinking_level" not in (parsed.get("thinking_config") or {}),
        "thinking_budget kept":
            (parsed.get("thinking_config") or {}).get("thinking_budget") == 2048,
        "include_thoughts kept":
            (parsed.get("thinking_config") or {}).get("include_thoughts") is True,
        "temperature unchanged": parsed.get("temperature") == config.get("temperature"),
        "top_p unchanged": parsed.get("top_p") == config.get("top_p"),
        "max_output_tokens unchanged":
            parsed.get("max_output_tokens") == config.get("max_output_tokens"),
    }
    print()
    for name, ok in checks.items():
        print("  %-34s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - sampling.yaml is untouched.")
        print("  Enable to measure the speed arm.")
        print("=" * 78)
        return

    SAMPLING.write_text(after, encoding="utf-8")
    written = SAMPLING.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", SAMPLING, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: thinking_level is gone; nothing else moved.")
    print("Re-run Cell 83, then Cell 87 - the arm should print SAMPLING.")
    print("=" * 78)


_run()

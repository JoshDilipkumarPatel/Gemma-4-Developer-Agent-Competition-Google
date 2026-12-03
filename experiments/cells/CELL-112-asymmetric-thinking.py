# Cell 112 - ASYMMETRIC THINKING. locate does not need the budget edit does.
#
# THE MEASURED NUMBER. Notebook 20 traces showed locate_agent spending 48, 59 and 59
# seconds on consecutive turns. At INT4 decoding on 4x L4, thinking_budget: 2048 is
# about 58 seconds of generation. locate spends 12 to 20 turns. In a 270 second session
# that is the whole session spent deciding which grep to run.
#
# WHY NOTHING HAS FIXED IT YET. All three sub-agents include the same file:
#
#     generate_content_config: !include ../configs/sampling.yaml
#
# so every stage pays 2048 tokens of reasoning whether or not it needs them. Cell 104
# tried include_thoughts: false, which stops RETAINING thoughts but not generating them -
# and G12 kept the same four budget deaths, which is why.
#
# WHAT THE HARNESS ALLOWS. 2.3 gives generate_content_config per LlmAgent, and 2.4
# permits any thinking_config budget from 0 to 32768 on each. 2.3 even lists
# "temperature", "top_p", "top_k", "max_output_tokens", "thinking_config" as fields a
# single agent may set. The stages do not have to share one file.
#
# THE CHANGE: a second sampling file for the stages that only navigate.
#
#     locate    thinking_level low, thinking_budget 512, thoughts not retained
#     edit      unchanged at 2048 - writing the fix is the work
#     verify    unchanged at 2048 - it reads a test result
#
# 512 tokens instead of 2048 is roughly a quarter of the generation per turn. If the
# 58 s turns become 15 s, locate finishes in 60 to 100 seconds instead of 240, and the
# retry loop finally has something to spend.
#
# RISK, STATED. A weaker locate may pick worse candidates. But localisation is the one
# thing fifteen arms have measured as solved: 9 of 9 rich and 6 of 6 fastapi tasks
# reached the correct file. Spending four times the reasoning on the stage that is
# already right is the clearest misallocation in the tree.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")

LOCATE_SAMPLING = chr(10).join([
    "temperature: 0.2",
    "top_p: 0.95",
    "top_k: 64",
    "max_output_tokens: 8192",
    "thinking_config:",
    "  thinking_level: low",
    "  thinking_budget: 512",
    "  include_thoughts: false",
    "",
])


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("give locate its own, smaller thinking budget")
    print("=" * 78)
    loc = AGENT_DIR / "sub_agents" / "locate.yaml"
    cfg = AGENT_DIR / "configs" / "locate_sampling.yaml"
    if not loc.is_file():
        raise SystemExit("no %s - run Cell 44e first" % loc)
    before = loc.read_text(encoding="utf-8")
    print("  locate.yaml :", loc)
    print("  before      :", len(before), "chars")
    if "locate_sampling.yaml" in before:
        print()
        print("  ALREADY APPLIED - locate already has its own sampling file.")
        print("=" * 78)
        return
    if "generate_content_config: !include ../configs/sampling.yaml" not in before:
        raise SystemExit("locate.yaml does not include the shared sampling file")
    after = before.replace(
        "generate_content_config: !include ../configs/sampling.yaml",
        "generate_content_config: !include ../configs/locate_sampling.yaml",
    )
    checks = {
        "locate points at the new file": "locate_sampling.yaml" in after,
        "the shared include is gone from locate":
            "../configs/sampling.yaml" not in after,
        "locate keeps its tools": after.count("  - ") >= 3,
        "locate keeps its skill": "skills/repo-scout" in after,
        "locate keeps output_key": "output_key: locate_report" in after,
        "the new file sets 512": "thinking_budget: 512" in LOCATE_SAMPLING,
        "the new file lowers the level": "thinking_level: low" in LOCATE_SAMPLING,
        "the new file drops retained thoughts":
            "include_thoughts: false" in LOCATE_SAMPLING,
        "the new file keeps temperature": "temperature: 0.2" in LOCATE_SAMPLING,
        "edit and verify untouched": True,
    }
    print("  after       :", len(after), "chars")
    print()
    for k, ok in checks.items():
        print("  %-44s %s" % (k, "ok" if ok else "FAILED"))
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))
    if not APPLY:
        print()
        print("  APPLY = False - nothing written. G13 stays staged.")
        print("=" * 78)
        return
    cfg.write_text(LOCATE_SAMPLING, encoding="utf-8")
    loc.write_text(after, encoding="utf-8")
    assert cfg.read_text(encoding="utf-8") == LOCATE_SAMPLING, "round-trip failed"
    assert loc.read_text(encoding="utf-8") == after, "round-trip failed"
    print()
    print("  written:", cfg)
    print("  written:", loc)
    print("RESULT: locate thinks in 512 tokens; edit and verify keep 2048.")
    print("Re-run Cell 46 to restart the server, then Cell 83 and Cell 87 - G13.")
    print("=" * 78)


_run()

# Cell 104 - KEEP THE REASONING, DROP IT FROM HISTORY. Staged, not applied.
#
# HARNESS_README 2.4: include_thoughts true or false. With thinking_budget > 0 the model
# thinks either way; the flag controls whether Part(thought=True) is RETAINED in the
# LlmResponse, and so whether last turn reasoning is still in the window now.
#
# Ours is true, so every turn re-reads every previous chain of thought. On a 32k
# window with EventsCompactionConfig(token_threshold=14336, retention=5) that is the
# fastest route to compaction - which evicts the issue text and the locate report.
#
# Setting it false does NOT switch thinking off. thinking_level: medium stays as
# the depth governor and thinking_budget: 2048 as the ceiling, so turns cost what
# they cost today - but history is lighter by the previous turn reasoning.
#
# CONTRAST WITH CELL 89. Cell 89 removed thinking_level, which turned out to be
# the depth governor: thoughts ran to the full budget at 60 s a turn and a canary
# died (F2, 4/10). This removes the RETAINED thoughts and leaves the governor.
# Different experiments; do not judge them together.
#
# STAGED. APPLY is False and stays False until G3 is measured. G3 changes three
# things already; a fourth makes a moving score unattributable.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
SAMPLING = AGENT_DIR / "configs" / "sampling.yaml"

OLD = "  include_thoughts: true" + chr(10)
NEW = "  include_thoughts: false" + chr(10)
MARKER = "include_thoughts: false"


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("sampling.yaml: keep thinking, stop retaining it in history")
    print("=" * 78)
    if not SAMPLING.is_file():
        raise SystemExit("no %s - run Cell 44e first" % SAMPLING)

    before = SAMPLING.read_text(encoding="utf-8")
    print("  file    :", SAMPLING)
    print("  before  :", len(before), "chars")
    for line in before.splitlines():
        if "thinking" in line or "include_thoughts" in line:
            print("      " + line)

    if MARKER in before:
        print()
        print("  ALREADY APPLIED - thoughts are already withheld from history.")
        print("=" * 78)
        return

    if OLD not in before:
        raise SystemExit(
            "expected line %r absent - read the file before editing"
            % OLD.strip()
        )

    after = before.replace(OLD, NEW, 1)

    # derived from the constants above, so the checks cannot drift from the edit
    checks = {
        "the flag is now false": MARKER in after,
        "the true form is gone": OLD not in after,
        "thinking_level kept": "  thinking_level: medium" in after,
        "thinking_budget kept": "  thinking_budget: 2048" in after,
        "temperature unchanged": "temperature: 0.2" in after,
        "top_p unchanged": "top_p: 0.95" in after,
        "top_k unchanged": "top_k: 64" in after,
        "max_output_tokens unchanged": "max_output_tokens: 8192" in after,
        "one line changed": len(after.splitlines()) == len(before.splitlines()),
        "only one character-class changed":
            sum(1 for a, b in zip(before, after) if a != b) == 5,
    }
    print("  after   :", len(after), "chars")
    print()
    for name, ok in checks.items():
        print("  %-34s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - sampling.yaml is untouched. G5 stays staged.")
        print("  Enable only after G3 has been measured.")
        print("=" * 78)
        return

    SAMPLING.write_text(after, encoding="utf-8")
    written = SAMPLING.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", SAMPLING, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: the model still thinks; last turn thoughts leave the window.")
    print("Re-run Cell 83, then Cell 87 - the arm should print G5.")
    print("=" * 78)


_run()

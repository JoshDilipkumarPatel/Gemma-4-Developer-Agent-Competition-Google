# Cell 94 - STRIP SPECULATIVE REPRODUCTION FROM locate.md. Removes the action, not a cap.
#
# THE EVIDENCE. In P3, rich_3470 spent all 30 tool calls constructing
# single-line python3 -c reproductions - struggling with quoting, exec() and missing
# attributes. When it finally reported the right file and line (rich/console.py 876),
# edit_agent received a budget of zero and died on its first call with BudgetExceeded.
#
# locate.md LINE 14 INVITES THIS. It reads:
#
#   "- Reproduction is optional and expensive: run one minimal python3 -c ... only when
#    fewer than 90 seconds have elapsed and the candidate file is already certain"
#
# "Optional and expensive" is a warning, not a prohibition, and line 16 then teaches the
# exec("...") workaround for making a one-liner hold a class body. The prompt spends two
# bullets helping the agent do the thing that loses the task.
#
# WHY THIS BEATS A HARD CAP. A cap truncates legitimate deep search: rich_2943 needed 14
# calls before it reported, and it is one of the five resolutions. Stripping the action
# removes the failure mode while leaving the search budget intact.
#
# WHY IT IS NOT A LINE-RANGE SLICE. The obvious implementation deletes lines 14-19
# in one go, and that block also contains three rules worth keeping:
#
#   L15  "Never leave a scratch file under /workspace" - the patch is captured with
#        git add -N, so an untracked file ships to the grader. Deleting this risks a
#        zero on a task that otherwise passed.
#   L18  "run_command is read-only here" - it already forbids writing, which is most of
#        what the replacement rule would say.
#   L19  "The file you report must be on the path that command executes" - that is
#        localisation guidance about following frames, not an instruction to reproduce.
#
# So this removes two things by content: the reproduction bullet (replaced with a
# prohibition) and the exec() workaround. Everything else is left byte-identical.
# byte-identical.
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path("/kaggle/working/submission")
LOCATE_MD = AGENT_DIR / "prompts" / "locate.md"

REPRO = "- Reproduction is optional and expensive"
EXEC_LINE = "- One " + chr(96) + "python3 -c" + chr(96) + " line cannot hold"

REPLACEMENT = (
    "- Do NOT run python3, pytest or any reproduction here. Proving the bug is the"
    " edit and verify stages' job; this stage only finds the file. If you are about"
    " to type python3, stop and report the best candidate you have."
)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 78)
    print("locate.md: strip speculative reproduction")
    print("=" * 78)
    if not LOCATE_MD.is_file():
        raise SystemExit("no %s - run Cell 44e first" % LOCATE_MD)

    before = LOCATE_MD.read_text(encoding="utf-8")
    lines = before.split(chr(10))
    print("  file     :", LOCATE_MD)
    print("  before   :", len(before), "chars,", len(lines), "lines")

    if REPLACEMENT in before:
        print()
        print("  ALREADY STRIPPED - nothing to do.")
        print("=" * 78)
        return
    if not any(REPRO in line for line in lines):
        print()
        print("  x the reproduction bullet is not present.")
        print("  locate.md is not the shape expected. Check the arm in Cell 87.")
        print("=" * 78)
        return

    kept = []
    dropped = []
    skip_next = False
    for line in lines:
        if skip_next:
            # the continuation line of the exec() bullet, indented with a leading space
            if line.startswith(" separators") or line.startswith("  separators"):
                dropped.append(line)
                skip_next = False
                continue
            skip_next = False
        if REPRO in line:
            kept.append(REPLACEMENT)
            dropped.append(line)
            continue
        if EXEC_LINE in line:
            dropped.append(line)
            skip_next = True
            continue
        kept.append(line)

    after = chr(10).join(kept)

    checks = {
        "reproduction is now forbidden": REPLACEMENT in after,
        "the exec() workaround is gone": EXEC_LINE not in after,
        "the scratch-file rule survives":
            "Never leave a scratch file under /workspace" in after,
        "the read-only rule survives": "run_command is read-only here" in after,
        "frame-following guidance survives":
            "must be on the path that command executes" in after,
        "the skill instruction survives":
            "skills/repo-scout/scripts/locate.py" in after,
        "the tool list survives": "search_similar_code" in after,
        "the final JSON requirement survives": "End with the library path" in after,
        "the denial is still gone": "There is no graph tool here" not in after,
        "it shrank": len(after) < len(before),
        "braces balanced": after.count("{") == after.count("}"),
    }
    print("  dropped  : %d line(s)" % len(dropped))
    for d in dropped:
        print("    -", d[:88])
    print("  after    :", len(after), "chars")
    print()
    for name, ok in checks.items():
        print("  %-44s %s" % (name, "ok" if ok else "FAILED"))
    bad = [name for name, ok in checks.items() if not ok]
    if bad:
        raise SystemExit("refusing to write: " + ", ".join(bad))

    if not APPLY:
        print()
        print("  APPLY = False - locate.md is untouched.")
        print("  Enable to measure the R1 arm.")
        print("=" * 78)
        return

    LOCATE_MD.write_text(after, encoding="utf-8")
    written = LOCATE_MD.read_text(encoding="utf-8")
    assert written == after, "round-trip failed"
    print()
    print("  written:", LOCATE_MD, "%d -> %d bytes" % (len(before), len(after)))
    print()
    print("RESULT: locate_agent cannot run code, so it cannot burn the budget on it.")
    print("Re-run Cell 83, then Cell 87 - the arm should print R1.")
    print("=" * 78)


_run()

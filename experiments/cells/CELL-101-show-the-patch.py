# Cell 101 - SHOW THE ACTUAL PATCH. The replacement theory is a hypothesis until seen.
#
# THE THEORY. requests_6592's gold patch is one line:
#
#   -    425: ("unordered_collection", "unordered"),
#   +    425: ("unordered_collection", "unordered", "too_early"),
#
# The agent writes 579 bytes, asserts codes.too_early == 425 and that passes, so
# the name was added somewhere. The test checks six names, four pre-existing. If
# the agent REPLACED the tuple, those four are gone and r3..r6 fail.
#
# That fits every observation and has never been seen. This prints the patch so
# the theory is confirmed or discarded. Costs nothing: the patches are on disk.
#
# WHY IT MATTERS BEFORE THE NEXT PANEL. If the agent did NOT replace the tuple, then the
# append rule targets a failure that is not happening, and 45 minutes would
# prove nothing. If it DID replace the tuple, the fix aims at the right mechanism.
import pathlib

ROOT = pathlib.Path("/kaggle/working")
PROBES = ("requests_6592", "requests_7205", "requests_7433", "rich_3052")


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 80)
    print("THE ACTUAL PATCH, VERBATIM")
    print("=" * 80)

    found = 0
    for task in PROBES:
        result_dir = ROOT / ("results_" + task)
        patches = list(result_dir.glob("patches/*.patch"))
        patches += list(result_dir.glob("*.patch"))
        if not patches:
            print()
            print("  %-16s no patch on disk" % task)
            continue
        found += 1
        body = patches[0].read_text(encoding="utf-8", errors="ignore")
        ls = body.splitlines()
        added = [l for l in ls if l.startswith("+") and not l.startswith("+++")]
        removed = [l for l in ls if l.startswith("-") and not l.startswith("---")]
        print()
        print("=" * 80)
        print("  %s   %d bytes   +%d lines   -%d lines"
              % (task, len(body), len(added), len(removed)))
        print("=" * 80)
        for line in ls[:70]:
            print("   " + line[:104])

    print()
    print("=" * 80)
    print("HOW TO READ IT")
    print("=" * 80)
    print("  requests_6592: does the 425 line keep unordered_collection and unordered?")
    print("  append:  + 425: (unordered_collection, unordered, too_early),  -> theory WRONG")
    print("  replace: + 425: (too_early,),                                -> theory RIGHT")
    print()
    print("  If it replaced, Cell 100's append rule addresses the real mechanism.")
    print("  If it appended and still failed, the cause is elsewhere and Cell 100")
    print("  will not move those three tasks.")
    print("=" * 80)


_run()

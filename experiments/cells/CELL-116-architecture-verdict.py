# Cell 116 - THE ARCHITECTURE VERDICT. What each run actually says about topology.
#
# WHY THIS EXISTS. The score is one number and it hides the thing we are testing. The
# question is not which tree scores more, it is WHETHER ONE AGENT REACHES THE EDIT EARLIER.
# Everything else in this project followed from that: locate spent 12 to 20 calls and 180
# to 240 of 270 seconds, and the first edit_file landed at call 29, 32 and 31.
#
# The 0.24 solutions are one agent with a hard rule that a file is edited by call 12. If
# that rule works, the first edit lands around 12. If it does not, this run says so and the
# architecture was never the problem.
#
# THIS CELL READS THE TRACES, NOT THE SCORE. It prints a compact block you can paste back
# for comparison against the other run. It writes nothing and runs no task.
import json
import pathlib
import statistics

ROOT = pathlib.Path("/kaggle/working")
READ_TOOLS = {"read_file", "run_command", "list_files", "search_similar_code",
              "get_code_neighbors", "get_code_subgraph", "run_skill_script"}
EDIT_TOOLS = {"edit_file", "write_file"}


def _tool_calls(trace):
    """Every tool call in a trace, in order, as (name, step_index)."""
    out = []
    for index, step in enumerate(trace.get("steps", []), start=1):
        for call in (step.get("tool_calls") or []):
            name = call.get("name") or call.get("tool") or ""
            if name:
                out.append((name, index))
    return out


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    dirs = sorted(ROOT.glob("results_*"))
    print("=" * 84)
    print("ARCHITECTURE VERDICT - %d task result directories" % len(dirs))
    print("=" * 84)
    rows = []
    for d in dirs:
        task = d.name.replace("results_", "")
        traces = sorted((d / "traces").glob("trace_*.json"))
        if not traces:
            continue
        try:
            trace = json.loads(traces[0].read_text(encoding="utf-8"))
        except Exception:
            continue
        calls = _tool_calls(trace)
        first_edit = next((i for name, i in calls if name in EDIT_TOOLS), None)
        reads_before = sum(1 for name, i in calls
                           if name in READ_TOOLS and (first_edit is None or i < first_edit))
        rows.append(dict(task=task, calls=len(calls), first_edit=first_edit,
                         reads_before=reads_before,
                         edits=sum(1 for name, _ in calls if name in EDIT_TOOLS)))
    if not rows:
        print("  no traces found - run the panel first")
        print("=" * 84)
        return
    print("  %-16s %6s %10s %14s %6s" %
          ("task", "calls", "1st edit", "reads before", "edits"))
    print("  " + "-" * 62)
    for r in sorted(rows, key=lambda x: (x["first_edit"] is None, x["first_edit"] or 0)):
        fe = r["first_edit"] if r["first_edit"] is not None else "-"
        print("  %-16s %6d %10s %14d %6d" %
              (r["task"], r["calls"], fe, r["reads_before"], r["edits"]))
    edits = [r["first_edit"] for r in rows if r["first_edit"] is not None]
    print()
    print("=" * 84)
    print("THE THREE NUMBERS THAT DECIDE THE ARCHITECTURE QUESTION")
    print("=" * 84)
    if edits:
        print("  median first edit call : %.1f      (the 0.24 rule targets 12)" % statistics.median(edits))
        print("  worst first edit call  : %d" % max(edits))
    print("  tasks with no edit at all: %d of %d" % (len(rows) - len(edits), len(rows)))
    print("  median reads before the edit: %.1f" %
          statistics.median([r["reads_before"] for r in rows]) if rows else "  -")
    print()
    print("  BEFORE (three agents, 10 rich tasks): first edit at call 29, 32, 31; locate")
    print("  used 12 to 20 calls and 180 to 240 of 270 seconds.")
    print()
    print("  If the median above is about 12, the single-agent contract works and the")
    print("  multi-agent handoff was the whole problem. If it is still near 29, the")
    print("  architecture was never the difference and the prompt is the lever.")
    print()
    print("PASTE-BLOCK-BEGIN")
    print("first_edit_calls:", ",".join(str(r["first_edit"]) for r in rows))
    print("calls:", ",".join(str(r["calls"]) for r in rows))
    print("edits:", ",".join(str(r["edits"]) for r in rows))
    print("PASTE-BLOCK-END")
    print("=" * 84)


_run()

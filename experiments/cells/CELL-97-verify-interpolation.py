# Cell 97 - DID {problem_description} REACH edit_agent? Decides whether Cell 96 worked.
#
# Cell 96 added it to edit.md on the argument that ADK interpolates
# session.state keys into sub-agent instructions. README 5.1 says it does. But the
# screen cannot tell us: D2 scored 5/10, same as P3, and the three RIGHT REGION
# probes produced byte-identical patches (579, 503, 739) to every run without it.
#
# A prompt change that leaves output byte-identical is ignored or not delivered.
# This cell separates the two in seconds, from the traces already on disk.
#
# ADK renders the instruction by substituting {key} from session.state. Two outcomes:
#
#   INTERPOLATED   the issue text appears in the agent's context. The edit stage reads the
#                  bug report and still fails, so the failure is something else.
#   NOT RENDERED   the literal "{problem_description}" survives into the prompt.
#                  model is handed a template, not an issue, and Cell 96 was inert.
#
# Also checks for the issue's own words, which is the stronger test: the placeholders may be
# gone while the substituted text is empty.
import json
import pathlib
import re

ROOT = pathlib.Path("/kaggle/working")
PLACEHOLDER = "{problem_description}"
REPORT = "{locate_report}"


def walk_strings(node, out, depth=0):
    if depth > 8:
        return
    if isinstance(node, str):
        out.append(node)
    elif isinstance(node, dict):
        for value in node.values():
            walk_strings(value, out, depth + 1)
    elif isinstance(node, (list, tuple)):
        for value in node:
            walk_strings(value, out, depth + 1)


def _run():
    """Body, so an expected stop is a return, not an IPython banner."""
    print("=" * 80)
    print("WAS {problem_description} RENDERED INTO THE AGENT PROMPT?")
    print("=" * 80)

    traces = sorted(ROOT.glob("results_*/traces/*.json"))
    if not traces:
        print()
        print("  no traces under results_*/traces - run a panel first")
        print("=" * 80)
        return

    placeholder_hits = 0
    report_hits = 0
    issue_hits = 0
    scanned = 0
    examples = []

    for path in traces:
        try:
            trace = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        scanned += 1
        strings = []
        walk_strings(trace, strings)
        blob = "\n".join(strings)
        if PLACEHOLDER in blob:
            placeholder_hits += 1
            if len(examples) < 3:
                idx = blob.index(PLACEHOLDER)
                start = max(0, idx - 90)
                examples.append((path.parent.parent.name, blob[start:idx + 90]))
        if REPORT in blob:
            report_hits += 1
        # the issue's own words, lowercased, three at a time - a placeholder that rendered
        # to an empty string would pass the brace test and fail this one
        low = blob.lower()
        for phrase in ("case_sensitive=false", "too_early", ".netrc", "__getattr__",
                       "rfc 8470", "case insensitive prompt choices"):
            if phrase in low:
                issue_hits += 1
                break

    print()
    print("  traces scanned                        :", scanned)
    print("  contain the literal {problem_description} :", placeholder_hits)
    print("  contain the literal {locate_report}       :", report_hits)
    print("  contain words from an actual issue    :", issue_hits)
    print()

    if placeholder_hits:
        print("  VERDICT: NOT RENDERED.")
        print("  The literal placeholder is in the transcript. ADK did not substitute")
        print("  it, so Cell 96 handed the model a template, not an issue. Either")
        print("  the key is absent from state at render time, or sub-agent")
        print("  instructions are not interpolated on this ADK version.")
        for name, snippet in examples:
            print()
            print("  %s:" % name)
            print("   ", snippet.replace(chr(10), " ")[:170])
    elif issue_hits:
        print("  VERDICT: RENDERED. The issue text is in the transcript.")
        print("  The edit stage reads the report and still changes the wrong thing.")
        print("  Cell 96 was not inert - the failure is downstream of information.")
    else:
        print("  VERDICT: INCONCLUSIVE.")
        print("  No placeholders survived and no issue words found. Check that")
        print("  the traces predate this run, or the key is named differently.")
    print("=" * 80)


_run()

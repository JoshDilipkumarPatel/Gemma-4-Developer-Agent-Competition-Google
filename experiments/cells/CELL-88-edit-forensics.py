# Cell 88 - EDIT FORENSICS. Why did an edit that ran produce no patch? No GPU.
#
# The P1 panel has two tasks that called edit_file and produced a zero-length patch:
#
#   rich_3521     first_edit = 8 of 11 calls   patch = 0
#   requests_6644 first_edit = 32 of 32 calls  patch = 0
#
# That differs from the 13 tasks that never called edit_file at all, and it is
# cheaper to diagnose: the trace records what edit_file was asked to do and what it
# answered. If the tool reported failure, the fix is in the edit prompt; if it reported
# success and the tree is still clean, the fix is elsewhere.
#
# Run after Cell 78. Reads traces only.
import json
import pathlib

ROOT = pathlib.Path("/kaggle/working")

TOOLS = ("edit_file", "write_file")


def iter_strings(node, skip=("message", "extra")):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            if key in skip:
                continue
            yield from iter_strings(value, skip)
    elif isinstance(node, (list, tuple)):
        for value in node:
            yield from iter_strings(value, skip)


def patch_size(result_dir):
    found = list(result_dir.glob("patches/*.patch")) + list(result_dir.glob("*.patch"))
    for path in found:
        return len(path.read_text(encoding="utf-8", errors="ignore"))
    return 0


print("=" * 80)
print("EDIT FORENSICS - calls to edit_file that produced no patch")
print("=" * 80)

rows = []
for result_dir in sorted(p for p in ROOT.glob("results_*") if p.is_dir()):
    task = result_dir.name[len("results_"):]
    size = patch_size(result_dir)
    traces = list(result_dir.glob("traces/*.json"))
    traces += list(result_dir.glob("trace_*.json"))
    if not traces:
        continue
    try:
        trace = json.loads(traces[0].read_text(encoding="utf-8"))
    except Exception:
        continue
    calls = []
    for step in trace.get("steps") or []:
        names = [v for v in iter_strings(step.get("tool_calls")) if v in TOOLS]
        if not names:
            continue
        observation = step.get("observation")
        inner = None
        if isinstance(observation, dict):
            raw = observation.get("content")
            if isinstance(raw, str):
                try:
                    inner = json.loads(raw)
                except ValueError:
                    inner = None
        text = json.dumps(inner if inner is not None else observation)
        calls.append((step.get("step_id"), names, text))

    if not calls:
        continue
    rows.append((task, size, calls))

empties = [(task, size, calls) for task, size, calls in rows if size == 0]
worked = [(task, size, calls) for task, size, calls in rows if size > 0]
print("  tasks that called edit_file :", len(rows))
print("  ...and produced a patch     :", len(worked))
print("  ...and produced NO patch    :", len(empties))
print()
for task, size, calls in empties:
    print("=" * 80)
    print("  %s  patch=0 bytes, edit_file calls=%d" % (task, len(calls)))
    print("=" * 80)
    for step_id, names, text in calls:
        print("   step %s  %s" % (step_id, ", ".join(names)))
        body = text if isinstance(text, str) else json.dumps(text)
        body = body.replace("\\n", " ").strip()
        if not body or body in ("{}", "null", '""'):
            print("      observation: (empty - the tool returned nothing)")
        else:
            print("      observation:", body[:400])
    print()

print("=" * 80)
print("HOW TO READ IT")
print("=" * 80)
print("  observation reports an error   -> edit_file rejected the edit. old_string")
print("                                    did not match, or range out of bounds. The")
print("                                    edit prompt must quote the exact text it")
print("                                    read and retry with a narrower match.")
print("  observation looks successful   -> the change was reverted, or the harness did")
print("  but the patch is empty            not capture it. Check if verify_agent ran")
print("                                    and whether the tree was dirty at the end.")
print("  observation is empty           -> the tool produced no signal. A tool-level")
print("                                    problem, not a prompt problem.")
print("=" * 80)

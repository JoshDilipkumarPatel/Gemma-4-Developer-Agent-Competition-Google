# Cell 78 - THE PANEL VERDICT. Run after Cell 67. No GPU, no server, seconds.
#
# Cell 74 answers where the calls went. This answers the two questions that decide the
# next move:
#
#   1. DID IT EDIT AT ALL?  A task that never called edit_file cannot resolve, whatever
#      model understood. That is a loop problem, not a reasoning problem.
#   2. IF IT EDITED, WAS IT THE RIGHT PLACE?  The results dir keeps the agent's exact
#      diff at results_<task>/patches/<task>.patch and tasks.jsonl keeps the gold.
#      are already on disk, so this needs no model and no budget.
#
# Verdicts, from the agent patch against the gold patch:
#   RESOLVED            the harness said so
#   RIGHT REGION        a changed line falls inside the gold's changed lines
#   RIGHT FILE WRONG    right file, wrong line
#   WRONG FILE          no file in common
#   NO PATCH            nothing was produced
import hashlib
import json
import re
from pathlib import Path

ROOT = Path("/kaggle/working")
INPUTS = [Path("/kaggle/input/competitions/gemma-4-developer-agent"),
          Path("/kaggle/input/gemma-4-developer-agent")]
DATA = next((p for p in INPUTS if (p / "tasks.jsonl").is_file()), None)

TOOLS = ["run_command", "read_file", "edit_file", "write_file", "submit_patch",
         "get_status", "search_similar_code", "get_code_neighbors", "get_code_subgraph",
         "run_skill_script", "load_skill", "list_skills"]
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


TOOL_SET = set(TOOLS) | {"load_skill", "list_skills"}
SAMPLE = {}

# Fingerprint the skill this run actually used. Two runs of different trees are
# otherwise indistinguishable, and the whole plan rests on comparing exactly two.
SKILL_REL = "skills/repo-scout/scripts/locate.py"
SKILL_PATH = Path("/kaggle/working/submission") / SKILL_REL
try:
    SKILL_BLOB = SKILL_PATH.read_bytes()
    SKILL_SHA = hashlib.sha256(SKILL_BLOB).hexdigest()[:12]
    try:
        compile(SKILL_BLOB.decode("utf-8"), str(SKILL_PATH), "exec")
        SKILL_OK = True
    except SyntaxError:
        SKILL_OK = False
except OSError:
    SKILL_SHA, SKILL_OK = "missing", False


def iter_strings(node, skip=()):
    """Every string value inside node, skipping the named keys."""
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


def parse_patch(text):
    """{path: set of old-side line numbers the diff touches}."""
    files, current, lineno = {}, None, 0
    for line in (text or "").splitlines():
        if line.startswith("--- "):
            current = None
            continue
        if line.startswith("+++ "):
            name = line[4:].strip()
            if name.startswith("b/"):
                name = name[2:]
            current = None if name == "/dev/null" else name
            if current:
                files.setdefault(current, set())
            continue
        match = HUNK.match(line)
        if match and current:
            lineno = int(match.group(1))
            continue
        if current is None or not line:
            continue
        if line.startswith("+") or line.startswith("-"):
            files[current].add(lineno)
        if not line.startswith("+"):
            lineno += 1
    return {k: v for k, v in files.items() if v}


gold = {}
if DATA and (DATA / "tasks.jsonl").is_file():
    for raw in (DATA / "tasks.jsonl").read_text(encoding="utf-8").splitlines():
        if raw.strip():
            task = json.loads(raw)
            gold[task["instance_id"]] = parse_patch(task.get("patch"))
else:
    print("WARNING: tasks.jsonl not found - region checks will be skipped")


def summarise(result_dir):
    task = result_dir.name[len("results_"):]
    row = {"task": task, "exit": None, "patch": 0, "calls": 0, "first_edit": None,
           "submit": None, "elapsed": None, "tools": {}, "skill_outcome": ""}

    log = result_dir / "task_results.jsonl"
    if log.is_file():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                payload = json.loads(line)
                row["exit"] = payload.get("test_exit_code", payload.get("exit"))
                row["calls"] = payload.get("tool_calls") or 0

    patch_paths = list(result_dir.glob("patches/*.patch"))
    patch_paths += list(result_dir.glob("*.patch"))
    for patch_file in patch_paths:
        row["patch_text"] = patch_file.read_text(encoding="utf-8", errors="ignore")
        row["patch"] = len(row["patch_text"])
        break
    else:
        row["patch_text"] = ""

    trace_paths = list(result_dir.glob("traces/trace_*.json"))
    trace_paths += list(result_dir.glob("trace_*.json"))
    for trace_path in trace_paths:
        try:
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
        except Exception:
            break
        steps = trace.get("steps") or []
        row["steps"] = len(steps)
        seconds = sum((s.get("extra") or {}).get("elapsed_s") or 0 for s in steps)
        row["elapsed"] = round(seconds, 1)
        # Count CALLS. The trace schema is not documented, so this does not assume a
        # shape: a call is any string under tool_calls that names a known tool, and
        # if tool_calls yields nothing the same test is applied to the rest of the step.
        # message and extra are skipped - the prompt names tools, extra holds timing.
        ordinal = 0
        for step in steps:
            names = []
            for value in iter_strings(step.get("tool_calls"), ("message", "extra")):
                if value in TOOL_SET:
                    names.append(value)
            if not names:
                for value in iter_strings(step, ("message", "extra")):
                    if value in TOOL_SET:
                        names.append(value)
            for name in names:
                ordinal += 1
                row["tools"][name] = row["tools"].get(name, 0) + 1
                if name == "edit_file" and row["first_edit"] is None:
                    row["first_edit"] = ordinal
                if name == "submit_patch" and row["submit"] is None:
                    row["submit"] = ordinal
                if name == "run_skill_script":
                    # RAN is not SUCCEEDED. Before the skill was repaired it also ran,
                    # returned SyntaxError, and the agent fell back to grep - identical
                    # trace statistics. Only the observation separates the two.
                    #
                    # ORDER MATTERS: a POSITIVE signal wins. Every stderr in this image
                    # carries a harmless nvidia_cutlass_dsl .pth traceback, so testing for
                    # "traceback" first marks all thirty tasks ERR even when the skill
                    # returned several kilobytes of candidates. That is not hypothetical:
                    # it mislabelled a whole 30-task panel before this was fixed.
                    seen = json.dumps(step.get("observation") or "").lower()
                    benign = ("nvidia_cutlass_dsl", "remainder of file ignored",
                              "nvidia_cutlass_dsl_packages.pth")
                    cleaned = seen
                    for noise in benign:
                        cleaned = cleaned.replace(noise, "")
                    if "candidates" in seen:
                        row["skill_outcome"] = "ok"
                    elif "syntaxerror" in cleaned:
                        row["skill_outcome"] = "ERR"
                    elif "traceback" in cleaned:
                        row["skill_outcome"] = "ERR"
                    else:
                        row["skill_outcome"] = "?"
            if names and SAMPLE.get("step") is None and row["tools"]:
                SAMPLE["step"] = step
        row["counted"] = ordinal
        break
    return row


def verdict_of(row):
    code = row["exit"]
    if code == 0:
        return "RESOLVED"
    if code == 2:
        return "COLLECTION"
    if not row["patch_text"]:
        return "NO PATCH"
    expected = gold.get(row["task"]) or {}
    agent_files = parse_patch(row["patch_text"])
    shared = set(agent_files) & set(expected)
    if not shared:
        return "WRONG FILE"
    for name in shared:
        if agent_files[name] & expected[name]:
            return "RIGHT REGION"
    return "RIGHT FILE WRONG REGION"


_panel_path = ROOT / "panel_last.json"
try:
    _panel = json.loads(_panel_path.read_text(encoding="utf-8"))
except Exception:
    _panel = {}
if not _panel.get("tree_id"):
    print("  NOTE: panel_last.json has no tree id - it predates this fix.")
    print("  Re-run Cell 67B once so the verdict can name the tree it measured.")

results = sorted(p for p in ROOT.glob("results_*") if p.is_dir())
if not results:
    raise SystemExit("no results_* directories - run Cell 67 first")

rows = [summarise(d) for d in results]
for row in rows:
    row["verdict"] = verdict_of(row)

print()
print("%-16s %-22s %6s %5s %6s %6s %6s  %s" % (
    "task", "verdict", "patch", "calls", "1stEd", "submit", "skill",
    "top tools"))
print("-" * 104)
for row in rows:
    ranked = sorted(row["tools"].items(), key=lambda kv: -kv[1])[:3]
    top = ", ".join("%s:%d" % kv for kv in ranked)
    load = row["tools"].get("load_skill", 0)
    ran = row["tools"].get("run_skill_script", 0)
    print("%-16s %-22s %6d %5d %6s %6s %6s  %s" % (
        row["task"], row["verdict"], row["patch"], row["counted"],
        row["first_edit"] if row["first_edit"] else "-",
        row["submit"] if row["submit"] else "-",
        "%d/%d %s" % (load, ran, row["skill_outcome"] or "-"), top[:34]))

unexplained = [r for r in rows if r["patch"] and not r["tools"]]
if not any(row["tools"] for row in rows) or unexplained:
    print()
    print("WARNING: a task produced a patch but no tool call was parsed.")
    print("The trace shape is not what this cell expects. Reporting one step")
    print("so the shape can be read off directly:")
    empty = [r["task"] for r in unexplained] or [r["task"] for r in rows
                                                        if not r["tools"]]
    print("  rows with no calls:", ", ".join(empty))
    probe = SAMPLE.get("step")
    if probe is None:
        for candidate in (results[0].glob("traces/trace_*.json")):
            trace = json.loads(candidate.read_text(encoding="utf-8"))
            steps = trace.get("steps") or []
            probe = next((s for s in steps if s.get("source") != "user"), None)
            break
    if probe is not None:
        print("  step keys      :", list(probe))
        print("  tool_calls type:", type(probe.get("tool_calls")).__name__)
        print("  tool_calls repr:", repr(probe.get("tool_calls"))[:300])
    print()

counts = {}
for row in rows:
    counts[row["verdict"]] = counts.get(row["verdict"], 0) + 1
edited = sum(1 for row in rows if row["patch"])
deaths = sum(1 for row in rows if row["exit"] == -1)

print()
print("=" * 74)
print("  resolved          :", counts.get("RESOLVED", 0), "of", len(rows))
print("  edited at all     :", edited, "of", len(rows), "  <- no patch cannot resolve")
print("  budget deaths     :", deaths)
print("  collection errors :", counts.get("COLLECTION", 0))
loaded = sum(row["tools"].get("load_skill", 0) for row in rows)
ran = sum(row["tools"].get("run_skill_script", 0) for row in rows)
with_patch = [row for row in rows if row["patch"]]
print("  skill loaded      :", loaded, " time(s) across", len(rows), "tasks")
print("  skill ran         :", ran, " time(s)")
outcomes = [row["skill_outcome"] for row in rows if row["skill_outcome"]]
if outcomes:
    good = outcomes.count("ok")
    bad = outcomes.count("ERR")
    unknown = outcomes.count("?")
    print("  skill outcome     :", good, "ok,", bad, "ERR,", unknown, "unclear")
    if bad and not good:
        print("    -> it crashes every time. The fix did not reach the sandbox.")
    elif bad:
        print("    -> it works sometimes and crashes others. Compare the ERR tasks'")
        print("       stderr in results_<task>/traces/ before changing anything.")
    elif good:
        print("    -> it returned candidates every time. Retrieval is live.")
if ran and not loaded:
    print("  NOTE: the script ran", ran, "time(s) but load_skill was never called.")
    print("        The agent is invoking a skill it has not read the instructions for.")
if rows and not ran:
    print("    -> the skill was never executed. A compiles-check cannot fix that;") 
    print("       the locate prompt has to tell the agent to call it first.")
print()
for label in ("RIGHT REGION", "RIGHT FILE WRONG REGION", "WRONG FILE", "NO PATCH"):
    if counts.get(label):
        print("  %-24s %d" % (label, counts[label]))
print()
print("HOW TO READ IT")
print("  RIGHT REGION and the test failed -> localization worked, EDIT is the")
print("      frontier. Change the edit prompt.")
print("  NO PATCH -> the loop is the frontier. The agent never called edit_file.")
print("  WRONG FILE -> localization regressed; it was 0 before.")
print("=" * 74)

print()
print("PASTE-BLOCK-BEGIN")
print("tasks:", len(rows))
print("resolved:", counts.get("RESOLVED", 0))
print("edited:", edited)
print("budget_deaths:", deaths)
print("collection_errors:", counts.get("COLLECTION", 0))
print("skill_loaded:", sum(row["tools"].get("load_skill", 0) for row in rows))
print("skill_ran:", sum(row["tools"].get("run_skill_script", 0) for row in rows))
print("skill_outcome:", ",".join(row["skill_outcome"] or "-" for row in rows))
for label in ("RIGHT REGION", "RIGHT FILE WRONG REGION", "WRONG FILE", "NO PATCH"):
    print("%s: %d" % (label.lower().replace(" ", "_"), counts.get(label, 0)))
print("per_task:")
for row in rows:
    print("  %s=%s patch=%d calls=%d first_edit=%s" % (
        row["task"], row["verdict"], row["patch"], row["counted"],
        row["first_edit"] if row["first_edit"] else "-"))
print("PASTE-BLOCK-END")

# Persist it. Gate G1 is P1 - B0, and that needs both runs on disk with a label that
# says which tree each came from.
# One verdict per PANEL, not per run of this cell.
#
# The first version keyed the file on the current time, so running this cell twice on the
# same panel produced two verdicts seconds apart. The gate then compared a panel against
# itself and correctly reported NOISE - which looks like a finding and is an artefact.
# The file name is now a fingerprint of the panel's own results, so a second run overwrites
# rather than adding a duplicate.
import time as _time

_panel_files = []
for _d in results:
    for _f in list(_d.glob("task_results.jsonl")) + list(_d.glob("patches/*.patch")):
        try:
            _rel = _f.relative_to(ROOT)
            _panel_files.append("%s:%d" % (_rel, int(_f.stat().st_mtime)))
        except OSError:
            continue
panel_sig = hashlib.sha256(
    ";".join(sorted(_panel_files)).encode("utf-8")).hexdigest()[:12]

VERDICT_DIR = Path("/kaggle/working/verdicts")
VERDICT_DIR.mkdir(parents=True, exist_ok=True)
record = {
    "when": _time.strftime("%Y-%m-%d %H:%M:%S"),
    "unix": int(_time.time()),
    "panel_sig": panel_sig,
    # THE TREE THE PANEL RAN UNDER, not the tree on disk now. Cell 67B writes this before
    # the first task. Reading the current disk state here is what let a re-scored old
    # panel masquerade as a new tree and made the gate call a real 7-task difference NOISE.
    "tree_id": _panel.get("tree_id", "unknown"),
    "arm": _panel.get("arm", "unknown"),
    "tree": _panel.get("tree", {}),
    "skill_sha": SKILL_SHA,
    "skill_compiles": SKILL_OK,
    "task_count": len(rows),
    "resolved": counts.get("RESOLVED", 0),
    "edited": edited,
    "budget_deaths": deaths,
    "collection_errors": counts.get("COLLECTION", 0),
    # the gate reads these; the first version printed them but never saved them, so its
    # no_patch and right_region columns were always zero.
    "no_patch": counts.get("NO PATCH", 0),
    "right_region": counts.get("RIGHT REGION", 0),
    "right_file_wrong_region": counts.get("RIGHT FILE WRONG REGION", 0),
    "wrong_file": counts.get("WRONG FILE", 0),
    "skill_loaded": sum(row["tools"].get("load_skill", 0) for row in rows),
    "skill_ran": sum(row["tools"].get("run_skill_script", 0) for row in rows),
    "skill_ok": [row["skill_outcome"] for row in rows].count("ok"),
    "skill_outcomes": [row["skill_outcome"] or "-" for row in rows],
    "verdicts": {row["task"]: row["verdict"] for row in rows},
    "per_task": {row["task"]: {"patch": row["patch"], "calls": row["counted"],
                               "first_edit": row["first_edit"] or 0} for row in rows},
}
out_path = VERDICT_DIR / ("verdict-%s.json" % panel_sig)
replacing = out_path.is_file()
out_path.write_text(json.dumps(record, indent=1), encoding="utf-8")
print()
print("saved:", out_path, "(replaced)" if replacing else "(new)")
print("  panel fingerprint %s | skill sha %s, compiles %s"
      % (panel_sig, SKILL_SHA, SKILL_OK))
print("  keyed on the PANEL, so running this cell again overwrites it")

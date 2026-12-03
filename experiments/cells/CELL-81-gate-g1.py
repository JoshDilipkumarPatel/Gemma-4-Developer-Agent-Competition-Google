# Cell 81 - GATE G1: P1 minus B0. Run after two panel runs. No GPU.
#
# The plan's adoption rule: adopt a change only if it wins >= 2 tasks on the nine-task
# panel. One task on the 58-task board is 1.724 pp; our own resubmit spread is 2.3
# tasks. So two is the smallest gain that is not noise.
#
# Cell 78 saves one verdict per panel run, fingerprinted by the panel's own results, and
# Cell 67B records the tree each panel ran under. This cell reads the two most recent
# verdicts and decides by subtraction rather than by memory of the last run.
import json
import pathlib

VERDICT_DIR = pathlib.Path("/kaggle/working/verdicts")
files = sorted(VERDICT_DIR.glob("verdict-*.json"), key=lambda p: p.stat().st_mtime)
if len(files) < 2:
    print("need two panel runs, found", len(files))
    print("run Cell 67 -> Cell 78 once with APPLY = False, once with APPLY = True")
    raise SystemExit(0)

records = []
for path in files[-2:]:
    try:
        records.append(json.loads(path.read_text(encoding="utf-8")))
    except ValueError:
        continue
if len(records) < 2:
    raise SystemExit("could not read two verdict files")

base, probe = records
print("=" * 76)
print("GATE G1 - P1 minus B0")
print("=" * 76)
for label, record in (("B0", base), ("P1", probe)):
    state = "COMPILES" if record["skill_compiles"] else "BROKEN"
    print("  %s  %s  arm %-4s tree %-12s %-8s %d tasks"
          % (label, record["when"], record.get("arm", "?"),
             record.get("tree_id", record["skill_sha"]), state, record["task_count"]))
print()

# Compare the TREE the panel ran under, recorded by Cell 67B before the first task.
# The first version compared skill_sha read from disk at verdict time, so re-scoring an
# old panel after a later edit re-stamped it with the new sha and the gate called a real
# seven-task difference NOISE. Fall back to skill_sha only for older records.
base_id = base.get("tree_id") or ("skill:" + base["skill_sha"])
probe_id = probe.get("tree_id") or ("skill:" + probe["skill_sha"])
same_tree = base_id == probe_id
if same_tree:
    print("  WARNING: both panels ran under the same tree (%s)." % base_id)
    print("  That is a NOISE measurement, not a gate. The difference is run-to-run")
    print("  variance, which is exactly what sets the adoption threshold.")
    print()
elif not base.get("tree_id") or not probe.get("tree_id"):
    print("  NOTE: at least one verdict predates tree recording, so identity fell back")
    print("  to the skill sha. Re-run Cell 67B and Cell 78 to get a clean comparison.")
    print()
else:
    print("  trees differ: %s -> %s   (a real A/B)" % (base_id, probe_id))
    print()

METRICS = [
    ("resolved", "resolved"),
    ("edited", "edited"),
    ("budget_deaths", "budget deaths"),
    ("no_patch", "no patch"),
    ("right_region", "right region"),
    ("wrong_file", "wrong file"),
    ("skill_ran", "skill ran"),
    ("collection_errors", "collection errors"),
]
print("  %-18s %5s %5s %7s" % ("metric", "B0", "P1", "delta"))
print("  " + "-" * 38)
for key, label in METRICS:
    before = base.get(key, 0)
    after = probe.get(key, 0)
    delta = after - before
    print("  %-18s %5d %5d %+7d" % (label, before, after, delta))

flipped = []
for task, verdict in probe["verdicts"].items():
    was = base["verdicts"].get(task)
    if was != verdict:
        flipped.append((task, was, verdict))
print()
if flipped:
    print("  tasks that changed:")
    for task, was, now in flipped:
        print("    %-16s %-22s -> %s" % (task, was, now))
else:
    print("  no task changed verdict")

gain = probe.get("resolved", 0) - base.get("resolved", 0)
regression = [task for task, was, now in flipped
              if was == "RESOLVED" and now != "RESOLVED"]
print()
print("=" * 76)
print("  resolved gain :", gain)
print("  regressions   :", len(regression), regression if regression else "")
print("=" * 76)
if same_tree:
    print("  VERDICT: NOISE. Same tree, so a %d-task difference is run-to-run"
          % abs(gain))
    print("  variance. The 2-task threshold sits above it - that is why it is 2.")
elif regression:
    print("  VERDICT: REJECT. A regression on a task that resolved before is")
    print("  disqualifying whatever else improved:", ", ".join(regression))
elif gain >= 2:
    print("  VERDICT: ADOPT (gain +%d >= 2)." % gain)
    print("  The skill fix is the submission.")
elif gain == 1:
    print("  VERDICT: HOLD. One task is inside the noise band; a submission would")
    print("  not distinguish it from variance.")
    print("  Look at right_region and no_patch: if they moved sharply, the mechanism")
    print("  works and the panel is too small to price it.")
else:
    print("  VERDICT: REJECT. The skill fix did not move the panel; revert it.")
print("=" * 76)

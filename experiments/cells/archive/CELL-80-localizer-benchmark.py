# Cell 80 - benchmark the SHIPPED repo-scout locate.py on all 129 public tasks.
# Settles the 86.0% vs 83.0% question: the handbook quotes 86.0%, the comment
# inside rank() quotes 83.0%. Both cannot describe one file.
# Reads the skill from the live session, so it tests exactly what would ship.
# Runs on CPU in roughly 4-8 minutes. No GPU, no server.
import hashlib
import importlib.util
import json
import shutil
import sys
import tarfile
import time
from pathlib import Path

LOC = Path("/kaggle/working/submission/skills/repo-scout/scripts/locate.py")
DATA = Path("/kaggle/input/competitions/gemma-4-developer-agent")
TASKS_JSONL = DATA / "tasks.jsonl"
SNAPSHOTS = DATA / "snapshots"
TOP = 10

CLAIM_HANDBOOK = 0.860
CLAIM_COMMENT = 0.830
CLAIM_TOP1 = 0.442

assert LOC.is_file(), "no skill at %s - run Cell 78" % LOC
raw = LOC.read_bytes()
backs = raw.count(bytes([92]))
print("skill :", LOC)
print("bytes :", len(raw))
print("sha256:", hashlib.sha256(raw).hexdigest())
print("BACKSLASHES:", backs)

# This cell MEASURES. It gates only on "does it compile", because a legitimately
# repaired file can still contain an escape and run perfectly. The shipped revision
# has none, which is a robustness property, not a correctness one.
try:
    compile(raw, str(LOC), "exec")
    print("compile: OK")
except SyntaxError as exc:
    print("compile: SyntaxError line %s: %s" % (exc.lineno, exc.msg))
    print()
    print("The skill does not compile, so there is nothing to measure.")
    print("Run Cell 79 first (it repairs this in place), or restore the shipped")
    print("revision by uploading dist/submission.zip and re-running Cell 78.")
    raise SystemExit("skill does not compile - run Cell 79")

if backs:
    print("note  : %d backslash(es) present. Valid Python, ran fine - but the" % backs)
    print("        shipped revision has none, so it cannot be re-broken by a")
    print("        write path that drops backslashes.")
    print("        If these came from Cell 79's repair, this measures a patched")
    print("        OLD revision, not the shipped one. Treat the numbers as such.")

assert TASKS_JSONL.is_file(), "attach the competition data (tasks.jsonl)"
assert SNAPSHOTS.is_dir(), "attach the competition data (snapshots/)"

# import without leaving a __pycache__ inside submission/ - the validator rejects that
previous = sys.dont_write_bytecode
sys.dont_write_bytecode = True
try:
    spec = importlib.util.spec_from_file_location("shipped_scout", LOC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
finally:
    sys.dont_write_bytecode = previous
print("loaded rank():", hasattr(module, "rank"))


def gold_files(patch):
    """Paths the gold patch touches. Deliberately escape-free."""
    out = []
    for line in (patch or "").splitlines():
        for prefix in ("--- a/", "+++ b/"):
            if line.startswith(prefix):
                name = line[len(prefix):].strip()
                if name.endswith(".py") and name != "/dev/null":
                    if name not in out:
                        out.append(name)
                break
    return out


def extract(tgz, repo):
    with tarfile.open(tgz, "r:gz") as tar:
        for member in tar:
            if not member.isfile():
                continue
            if not member.name.endswith(".py"):
                continue
            parts = member.name.split("/")
            if ".git" in parts or "__pycache__" in parts:
                continue
            rel = "/".join(parts[1:]) if len(parts) > 1 else parts[0]
            dst = repo / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            handle = tar.extractfile(member)
            if handle is not None:
                dst.write_bytes(handle.read())


tasks = [json.loads(x) for x in
         TASKS_JSONL.read_text(encoding="utf-8").splitlines() if x.strip()]
print()
print("tasks in file:", len(tasks))

work_root = Path("/kaggle/working/_bench")
if work_root.exists():
    shutil.rmtree(work_root)
work_root.mkdir(parents=True)

rows = []
misses = []
skipped = 0
started = time.time()
for index, task in enumerate(tasks, start=1):
    gold = gold_files(task.get("patch"))
    archive = SNAPSHOTS / (task["instance_id"] + ".tgz")
    if not gold or not archive.is_file():
        skipped += 1
        continue
    repo = work_root / task["instance_id"]
    repo.mkdir(parents=True, exist_ok=True)
    extract(archive, repo)
    t0 = time.time()
    try:
        result = module.rank(task.get("problem_statement", ""), repo,
                             top=TOP)
        ranked = [c["path"] for c in result.get("candidates", [])]
    except Exception as error:
        ranked = []
        print("  ERROR", task["instance_id"], type(error).__name__,
              str(error)[:100])
    elapsed = time.time() - t0
    rank = None
    for position, path in enumerate(ranked, 1):
        if path in gold:
            rank = position
            break
    rows.append({"task": task["instance_id"], "rank": rank,
                 "seconds": round(elapsed, 2)})
    if rank is None:
        misses.append(task["instance_id"])
    shutil.rmtree(repo, ignore_errors=True)
    if index % 20 == 0:
        print("  [%d/%d] %.0fs" % (index, len(tasks), time.time() - started))

total = len(rows)


def hit(k):
    return sum(1 for r in rows if r["rank"] and r["rank"] <= k)


print()
print("=" * 66)
print("LOCALIZER BENCHMARK - %d scored, %d skipped" % (total, skipped))
print("=" * 66)
if total:
    for k in (1, 3, 5, 10):
        print("  hit@%-2d : %3d/%d = %5.1f%%"
              % (k, hit(k), total, 100.0 * hit(k) / total))
    print("  misses : %d" % len(misses))
    mean = sum(r["seconds"] for r in rows) / total
    print("  mean rank time: %.2fs per task" % mean)
    top1 = hit(1) / total
    ten = hit(10) / total
    print()
    print("claimed hit@10: handbook %.1f%% | comment %.1f%%"
          % (CLAIM_HANDBOOK * 100, CLAIM_COMMENT * 100))
    print("measured hit@10: %.1f%%" % (ten * 100))
    print("claimed top-1  : %.1f%%  measured: %.1f%%"
          % (CLAIM_TOP1 * 100, top1 * 100))
    print()
    if abs(ten - CLAIM_HANDBOOK) <= 0.02:
        print("VERDICT: the shipped skill IS the 86% retriever.")
        print("         Invariant 2 passes; Part 2 is faithful.")
    elif abs(ten - CLAIM_COMMENT) <= 0.02:
        print("VERDICT: matches the 83.0% comment, NOT the 86.0% claim.")
        print("         The 86.0% retriever is a newer file that is not on disk.")
        print("         Do not quote 86.0% in the paper until it measures.")
    else:
        print("VERDICT: neither number reproduces - fusion constants drifted.")
        print("         Expected weights [1.2, 1.6, 1.0, 1.3, 0.8, 0.6],")
        print("         RRF k=10 plus twice the best single view.")
    out = Path("/kaggle/working/benchmark_localizer.json")
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print()
    print("per-task ranks saved to", out)
    print("misses:", misses)
else:
    print("no task was scored - check that snapshots/ is populated")
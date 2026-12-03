# Cell 79 - THE SKILL STILL CRASHES. Where is the file it actually runs?
#
# Cell 78 says the skill ran and the outcome was ERR. Two different causes look the
# from the outside:
#
#   A  the file on disk is still broken    -> Cell X1B never ran, or APPLY was False
#   B  the file on disk is fixed, but the     -> the sandbox holds a stale copy of the
#      sandbox executes a different copy         workspace taken before X1B wrote
#
# This cell separates them. It checks every locate.py under /kaggle/working and /tmp,
# then prints the sandbox's own stderr verbatim. No GPU, no server.
import datetime
import hashlib
import json
import pathlib

ROOT = pathlib.Path("/kaggle/working")
NAME = "locate.py"


def describe(path):
    try:
        blob = path.read_bytes()
    except OSError as error:
        return "%-72s unreadable: %s" % (str(path), error)
    sha = hashlib.sha256(blob).hexdigest()[:12]
    backs = blob.count(bytes([92]))
    try:
        compile(blob.decode("utf-8", "replace"), str(path), "exec")
        verdict = "COMPILES"
    except SyntaxError as error:
        verdict = "SyntaxError at %s" % error.lineno
    return "%-68s %5d B bs=%-2d %s sha=%s" % (str(path), len(blob), backs,
                                               verdict, sha)


print("=" * 78)
print("EVERY locate.py ON THE FILESYSTEM")
print("=" * 78)
SEARCH = [ROOT, pathlib.Path("/tmp")]
found = []
for base in SEARCH:
    if base.is_dir():
        found.extend(base.rglob(NAME))
found = sorted(set(found))
if not found:
    print("  none under", " or ".join(str(s) for s in SEARCH))
for path in found:
    print(" ", describe(path))

submission_copy = ROOT / "submission" / "skills" / "repo-scout" / "scripts" / NAME
print()
print("=" * 78)
print("THE SUBMISSION COPY - what the scorer would package")
print("=" * 78)
print(" ", describe(submission_copy))
if submission_copy.is_file():
    lines = submission_copy.read_text(encoding="utf-8", errors="replace").split(chr(10))
    for index in (73, 210):
        if index < len(lines):
            print("   L%-4d %s" % (index + 1, lines[index]))

print()
print("=" * 78)
print("WHAT THE SANDBOX PRINTED - the actual failure")
print("=" * 78)
traces = sorted(ROOT.glob("results_*/traces/trace_*.json"),
                key=lambda p: p.stat().st_mtime, reverse=True)
if not traces:
    print("  no traces under", ROOT)
printed = False
for trace_path in traces:
    try:
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
    except Exception:
        continue
    for step in trace.get("steps") or []:
        blob = json.dumps(step.get("tool_calls") or "")
        if "run_skill_script" not in blob:
            continue
        observation = step.get("observation")
        print("  trace :", trace_path.parent.parent.name)
        print("  step  :", step.get("step_id"), "| source:", step.get("source"))
        # The observation is {"content": "<a JSON string>", "extra": {...}}. The skill's
        # own stdout and stderr live INSIDE that string, so it has to be parsed before
        # the error can be read. Truncating hides the line that matters - the last
        # frame of the traceback.
        inner = None
        if isinstance(observation, dict):
            raw = observation.get("content")
            if isinstance(raw, str):
                try:
                    inner = json.loads(raw)
                except ValueError:
                    inner = None
            if isinstance(inner, dict):
                for key in ("stdout", "stderr"):
                    text = (inner.get(key) or "")
                    print()
                    print("  %s : %d chars" % (key, len(text)))
                    if key == "stderr" and len(text) > 4000:
                        print("  (showing the last 4000 - the failure is at the end)")
                        print(text[-4000:])
                    elif text:
                        print(text)
                    else:
                        print("  (empty)")
                print()
                print("  skill_name:", inner.get("skill_name"))
                print("  status    :", inner.get("status"))
            else:
                for key, value in observation.items():
                    body = value if isinstance(value, str) else json.dumps(value)
                    print("    %-10s %s" % (key, (body or "")[:1500]))
        else:
            print("  observation:", repr(observation)[:1500])
        if isinstance(observation, dict):
            extra = observation.get("extra") or {}
            if isinstance(extra, dict):
                print("  elapsed_s :", extra.get("elapsed_s"))
        print()
        # A skill that returned candidates is not a failure, whatever an older trace
        # says. Check the outcome before blaming the sandbox on the timestamps.
        worked = False
        if isinstance(inner, dict):
            worked = (inner.get("status") == "success"
                      and bool((inner.get("stdout") or "").strip()))
        print("WHICH IS NEWER - this decides the cause")
        if worked:
            print("  the skill SUCCEEDED in this trace: status ok, stdout non-empty.")
            print("  Nothing here is stale. If Cell 78 shows an ERR for a task, that")
            print("  is a DIFFERENT task with its own trace - read it separately.")
        try:
            skill_time = submission_copy.stat().st_mtime
            trace_time = trace_path.stat().st_mtime
            print("  skill written:", datetime.datetime.fromtimestamp(skill_time))
            print("  trace written:", datetime.datetime.fromtimestamp(trace_time))
            if worked:
                pass
            elif trace_time < skill_time:
                print()
                print("  -> THE TRACE PREDATES THE FIX.")
                print("     This run measured the old broken skill. Nothing is stale")
                print("     in the sandbox - the evidence is old. Re-run Cell 67.")
            else:
                print()
                print("  -> the trace is newer than the fix, so the sandbox really ran")
                print("     a stale copy. Restart the kernel to rebuild from the tree.")
        except OSError as error:
            print("  could not compare:", error)
        printed = True
        break
    if printed:
        break
if not printed:
    print("  no run_skill_script step in any trace")

print()
print("=" * 78)
print("HOW TO READ IT")
print("=" * 78)
print("  THE TRACE PREDATES THE FIX")
print("      -> nothing is broken. Re-run Cell 67, then this cell. The only")
print("         thing stale is the evidence.")
print("  the trace is NEWER and line 74 still appears")
print("      -> the sandbox genuinely ran a stale copy. Restart the kernel.")
print("  the trace is NEWER and the error is DIFFERENT")
print("      -> syntax is fixed and something new is wrong. Those frames are")
print("         the traceback to work from.")
print("  stdout is non-empty and status is ok")
print("      -> the skill works. Read the candidates, then run Cell 78.")
print("=" * 78)

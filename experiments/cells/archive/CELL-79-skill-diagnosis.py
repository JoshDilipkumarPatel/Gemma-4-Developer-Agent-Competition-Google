# Cell 79 - skill health: audit, AUTO-REPAIR, verify, one live rank.
# Fast (seconds). Run BEFORE Cell 80 and before spending a GPU session on a panel.
# The session skill is an older revision (16,328 B / 23e49169) whose line 74 lost a
# backslash to the sandbox write path, so runpy dies at import and EVERY skill call
# fails - the agent then silently falls back to grep. This cell repairs it in place.
import glob
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile

WORK = pathlib.Path("/kaggle/working")
LINE = "=" * 70
SKILL = (WORK / "submission/skills/repo-scout/scripts/locate.py").resolve()
DATA = pathlib.Path("/kaggle/input/competitions/gemma-4-developer-agent")
BACKSLASH = bytes([92])
BACKSLASH_CHAR = chr(92)
NEWLINE = chr(10)
QUOTE = chr(34)
APOS = chr(39)

# assembled from chr() so this cell stays escape-free
SAFE = ("token.strip(" + QUOTE + "(),.:;" + QUOTE
        + " + chr(96) + chr(39) + chr(34))")


def compile_error(source):
    try:
        compile(source, str(SKILL), "exec")
        return None
    except SyntaxError as exc:
        return exc


def candidates_for(line):
    """Ways to undo backslash damage on ONE line.

    The write path may DROP an escape (so re-insert a backslash before a quote)
    or LEAVE one behind (so delete it). Both directions are tried; the first
    candidate that makes the whole file compile wins.
    """
    out = []
    for i, ch in enumerate(line):
        if ch in (QUOTE, APOS):
            out.append(("inserted before col %d" % i,
                        line[:i] + BACKSLASH_CHAR + line[i:]))
    for i, ch in enumerate(line):
        if ch == BACKSLASH_CHAR:
            out.append(("removed at col %d" % i, line[:i] + line[i + 1:]))
    if ".strip(" in line:
        indent = line[:len(line) - len(line.lstrip())]
        lhs = line.split("=", 1)[0].strip() if "=" in line else "stripped"
        out.append(("chr() rewrite", indent + lhs + " = " + SAFE))
    return out


def repair_once(source, exc):
    """Try every candidate for the failing line; keep the first that compiles."""
    body = source.split(NEWLINE)
    index = (exc.lineno or 1) - 1
    if index < 0 or index >= len(body):
        return source, None
    for label, candidate in candidates_for(body[index]):
        trial = list(body)
        trial[index] = candidate
        text = NEWLINE.join(trial)
        if compile_error(text) is None:
            return text, label + " -> " + candidate.strip()
    return source, None


print(LINE)
print("1. byte audit")
print(LINE)
assert SKILL.is_file(), "no skill at %s - run Cell 78 first" % SKILL
raw = SKILL.read_bytes()
print("   path        :", SKILL)
print("   bytes       :", len(raw))
print("   sha256      :", hashlib.sha256(raw).hexdigest())
print("   backslashes :", raw.count(BACKSLASH), " (invariant 1: must be 0)")
exc = compile_error(raw.decode("utf-8", "ignore"))
if exc is None:
    print("   compile     : OK")
else:
    print("   compile     : SyntaxError line %s: %s" % (exc.lineno, exc.msg))
    body = raw.decode("utf-8", "ignore").splitlines()
    lo = max(0, (exc.lineno or 1) - 2)
    hi = min(len(body), (exc.lineno or 1) + 1)
    for n in range(lo, hi):
        mark = ">>" if n + 1 == exc.lineno else "  "
        print("      %s %4d %s" % (mark, n + 1, body[n][:100]))

print()
print(LINE)
print("2. repair the backslash damage, if present")
print(LINE)
source = raw.decode("utf-8", "ignore")
repairs = 0
for attempt in range(1, 8):
    exc = compile_error(source)
    if exc is None:
        break
    if "unterminated string literal" not in exc.msg:
        print("   line %s: %s" % (exc.lineno, exc.msg))
        print("   not an escape problem - not auto-repairable")
        break
    source, why = repair_once(source, exc)
    if why is None:
        print("   line %s: no candidate compiles" % exc.lineno)
        break
    repairs += 1
    print("   line %s: %s" % (exc.lineno, why))

if repairs:
    if compile_error(source) is None:
        SKILL.write_text(source, encoding="utf-8")
        raw = SKILL.read_bytes()
        print("   written: %d bytes  %s  backslashes %d"
              % (len(raw), hashlib.sha256(raw).hexdigest()[:16],
                 raw.count(BACKSLASH)))
    else:
        print("   still broken after %d repair(s) - file NOT written" % repairs)
else:
    print("   nothing to repair")

print()
print(LINE)
print("3. cutlass .pth hooks (recreated by the installs)")
print(LINE)
removed = []
for pattern in ("/usr/local/lib/python*/dist-packages/*cutlass*.pth",
                "/usr/local/lib/python*/site-packages/*cutlass*.pth"):
    for hook in glob.glob(pattern):
        try:
            os.unlink(hook)
            removed.append(hook)
        except OSError:
            pass
print("   removed:", removed or "(none present)")
probe = subprocess.run([sys.executable, "-c", "print(123)"],
                       capture_output=True, text=True)
print("   bare interpreter stderr:",
      probe.stderr.strip()[:400] or "(clean)")

print()
print(LINE)
print("4. runpy - exactly how the sandbox invokes the script")
print(LINE)
runpy = "import runpy; runpy.run_path(" + repr(str(SKILL)) + ")"
p1 = subprocess.run([sys.executable, "-c", runpy, "--help"],
                    capture_output=True, text=True,
                    cwd=str(SKILL.parent))
print("   exit:", p1.returncode)
print("   stdout:", (p1.stdout[:500] or "(empty)").rstrip())
print("   STDERR (full):")
print(p1.stderr[:3000] or "   (empty)")

print()
print(LINE)
print("5. one live rank through the CLI")
print(LINE)
rank = None
tasks_path = DATA / "tasks.jsonl"
snaps = DATA / "snapshots"
if p1.returncode != 0:
    print("   skipped - the script does not import yet")
elif tasks_path.is_file() and snaps.is_dir():
    tasks = [json.loads(x) for x in
             tasks_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    repo = WORK / "_probe_repo"
    picked = None
    for task in tasks:
        if (snaps / (task["instance_id"] + ".tgz")).is_file():
            picked = task
            break
    if picked is None:
        print("   no snapshot available")
    else:
        if repo.exists():
            shutil.rmtree(repo)
        repo.mkdir(parents=True)
        archive = snaps / (picked["instance_id"] + ".tgz")
        with tarfile.open(archive, "r:gz") as tar:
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
        p2 = subprocess.run(
            [sys.executable, str(SKILL),
             picked.get("problem_statement", ""),
             "--root", str(repo), "--top", "10"],
            capture_output=True, text=True, timeout=600)
        print("   exit:", p2.returncode)
        if p2.stderr.strip():
            print("   STDERR (full):")
            print(p2.stderr[:2500])
        try:
            payload = json.loads(p2.stdout)
        except Exception:
            payload = {}
            print("   stdout was not JSON:", p2.stdout[:300])
        cands = payload.get("candidates", [])
        print("   candidates:", len(cands))
        for c in cands[:5]:
            print("      %-50s %s" % (c.get("path", "?"), c.get("score")))
        paths = [c.get("path") for c in cands]
        gold = []
        for line in (picked.get("patch") or "").splitlines():
            for pre in ("--- a/", "+++ b/"):
                if line.startswith(pre):
                    name = line[len(pre):].strip()
                    if name.endswith(".py") and name not in gold:
                        gold.append(name)
                    break
        for n, path in enumerate(paths, 1):
            if path in gold:
                rank = n
                break
        print("   task:", picked["instance_id"])
        print("   gold:", gold)
        print("   rank of gold:", rank)
        shutil.rmtree(repo, ignore_errors=True)
else:
    print("   competition data not attached - skipped")

print()
print(LINE)
final_sha = hashlib.sha256(SKILL.read_bytes()).hexdigest()
backs = SKILL.read_bytes().count(BACKSLASH)
if p1.returncode == 0 and not p1.stderr.strip():
    print("RESULT: PASS - the skill imports and runs. Now run Cell 80.")
    if backs:
        print("  NOTE: %d backslash(es) in the file - restored escape(s)." % backs)
        print("  That is valid Python and it runs here, but the shipped 18,184 B")
        print("  revision (6ad457ec) contains none, so it cannot be re-broken by a")
        print("  write path that drops backslashes. For the robust copy:")
        print("    upload dist/submission.zip as a dataset, attach it,")
        print("    then re-run Cell 78 to restore the shipped revision.")
else:
    print("RESULT: FAIL - the skill does not import.")
    print("  upload dist/submission.zip as a dataset, attach it,")
    print("  then re-run Cell 78 to restore the 18,184 B / 6ad457ec version.")
print("   skill now: %d bytes  %s" % (len(SKILL.read_bytes()), final_sha[:16]))
print(LINE)
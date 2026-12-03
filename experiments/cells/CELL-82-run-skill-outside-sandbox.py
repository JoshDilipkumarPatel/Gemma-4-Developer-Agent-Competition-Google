# Cell 82 - RUN THE SKILL OUTSIDE THE SANDBOX. The decisive split. No GPU, seconds.
#
# Cell 78 says the skill ran and errored 9 times. Cell 79 shows the sandbox's stderr.
# Neither can separate a broken SCRIPT from a broken COPY, because both report on the
# same trace. This cell removes the sandbox: it runs the submission's locate.py in this
# kernel and prints what comes back.
#
#   candidates listed -> the script WORKS here. The sandbox ran something else.
#                        Restart the kernel so it is rebuilt from the fixed tree.
#   a traceback       -> the script itself is wrong in this environment. Fix that.
#
# Nothing about the input layout is assumed. tasks.jsonl is located first, the dataset
# directory is its parent, and the repositories are found under it. If none are found,
# a synthetic repository is built - that still proves the imports, argument parsing and
# ranking work, which is the actual question.
import json
import pathlib
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile

SUBMISSION = pathlib.Path("/kaggle/working/submission")
SCRIPT = SUBMISSION / "skills/repo-scout/scripts/locate.py"

print("=" * 78)
print("THE SCRIPT")
print("=" * 78)
if not SCRIPT.is_file():
    raise SystemExit("no %s - run Cell 44e then Cell X1B" % SCRIPT)
blob = SCRIPT.read_bytes()
print("  path     :", SCRIPT)
print("  bytes    :", len(blob), "| backslashes:", blob.count(bytes([92])))
try:
    compile(blob.decode("utf-8"), str(SCRIPT), "exec")
    print("  compiles : True")
except SyntaxError as error:
    print("  compiles : FALSE at line", error.lineno)
    raise SystemExit("the file on disk is still broken - check APPLY in Cell X1B")


def has_python(directory, cap=3):
    count = 0
    try:
        for _ in directory.rglob("*.py"):
            count += 1
            if count >= cap:
                return True
    except OSError:
        return False
    return count > 0


# ---- locate the dataset by its tasks.jsonl, then look around it ----
print()
print("=" * 78)
print("WHERE THE INPUTS ACTUALLY ARE")
print("=" * 78)
INPUT = pathlib.Path("/kaggle/input")
data_dir = None
for depth in (1, 2, 3, 4):
    for candidate in INPUT.glob("/".join(["*"] * (depth - 1) + ["tasks.jsonl"])):
        if candidate.is_file():
            data_dir = candidate.parent
            break
    if data_dir:
        break
print("  tasks.jsonl    :", data_dir or "NOT FOUND")
if data_dir is not None:
    entries = sorted(p.name + ("/" if p.is_dir() else "") for p in data_dir.iterdir())
    print("  next to it     :", ", ".join(entries[:16]))

# Report what is inside snapshots/ before using it. The competition may ship
# directories or archives, and the difference decides what --root should be.
repos = []
ARCHIVES = []
if data_dir is not None:
    for name in ("snapshots", "snapshot"):
        holder = data_dir / name
        if not holder.is_dir():
            continue
        children = sorted(holder.iterdir())
        print()
        print("  inside %s/ : %d entries" % (name, len(children)))
        for child in children[:8]:
            kind = "dir " if child.is_dir() else "file"
            count = ""
            if child.is_dir():
                try:
                    count = " (contains .py: %s)" % has_python(child)
                except OSError:
                    pass
            print("    %s %-44s%s" % (kind, child.name[:44], count))
        for child in children:
            if child.is_dir() and has_python(child):
                repos.append(child)
            elif child.suffix in (".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz"):
                ARCHIVES.append(child)
        if repos:
            break

# The snapshots ship as archives. Extracting one turns this from a smoke test into a
# real retrieval test: a genuine task repository, with a genuine issue, ranked by the
# same script the agent will call. That is worth the few seconds it costs.
if not repos and ARCHIVES:
    import tempfile as _tmp
    scratch = pathlib.Path(_tmp.mkdtemp(prefix="snapshot_"))
    picked = ARCHIVES[0]
    print()
    print("  snapshots are archives - extracting", picked.name, "to", scratch)
    try:
        if picked.suffix == ".zip":
            with zipfile.ZipFile(picked) as zf:
                zf.extractall(scratch)
        else:
            with tarfile.open(picked) as tf:
                try:
                    tf.extractall(scratch, filter="data")
                except TypeError:
                    tf.extractall(scratch)
    except Exception as error:
        print("  could not extract:", type(error).__name__, error)
    else:
        candidates = [scratch] + [p for p in sorted(scratch.rglob("*")) if p.is_dir()]
        for candidate in candidates:
            if has_python(candidate):
                repos.append(candidate)
                break
        print("  extracted repository:", repos[-1] if repos else "none with .py")

if not repos:
    # No extracted repository. Any python tree still exercises the ranking, so fall
    # back to one rather than to nothing - but label it, because it is not a task repo.
    print()
    print("  no repository under snapshots/ - falling back to any python tree")
    if data_dir is not None:
        for child in sorted(data_dir.iterdir()):
            if child.is_dir() and has_python(child):
                repos.append(child)
print()
print("  repositories   :", len(repos))
for repo in repos[:4]:
    print("    ", repo)

query = "the function that builds the widget returns the wrong value"


def probe_on(root, label):
    print("  repo   :", label)
    print("  root   :", root)
    try:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), query, "--root", str(root), "--top", "5"],
            capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        print("  exit   : TIMEOUT after 300 s")
        return
    print("  exit   :", result.returncode)
    out = (result.stdout or "").strip()
    print()
    print("  --- stdout ---")
    if out:
        try:
            parsed = json.loads(out)
            rows = parsed.get("candidates") or []
            print("  candidates:", len(rows))
            for item in rows[:5]:
                print("    %-52s %s" % (item.get("path"), item.get("score")))
            for key in ("error", "warning", "hint"):
                if parsed.get(key):
                    print("  %-10s: %s" % (key, parsed.get(key)))
        except ValueError:
            print(out[:1500])
    else:
        print("  (empty)")
    print()
    print("  --- stderr, last 1500 chars ---")
    err = (result.stderr or "").strip()
    print(err[-1500:] if err else "  (empty)")


print()
print("=" * 78)
print("RUNNING IT HERE, WITH NO SANDBOX")
print("=" * 78)
if repos:
    probe_on(repos[0], repos[0].name)
else:
    print("  no repository found - building a synthetic one to prove the script runs")
    print()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="scout_probe_"))
    (tmp / "pkg").mkdir()
    (tmp / "pkg" / "__init__.py").write_text("", encoding="utf-8")
    for index in range(25):
        (tmp / "pkg" / ("mod%02d.py" % index)).write_text(
            "def helper_%02d(value):" % index + chr(10) +
            "    return value + %d" % index + chr(10), encoding="utf-8")
    (tmp / "pkg" / "widget.py").write_text(
        "def build_widget(name):" + chr(10) +
        "    return {'name': name, 'size': 0}" + chr(10), encoding="utf-8")
    probe_on(tmp, "synthetic - pkg/widget.py holds the target")

print()
print("=" * 78)
print("HOW TO READ IT")
print("=" * 78)
print("  candidates listed  -> the script works. The sandbox ran a stale copy;")
print("                        restart the kernel so it rebuilds from the fixed tree.")
print("  a traceback above  -> the script itself is wrong here. That traceback is")
print("                        the thing to fix, not the panel.")
print("=" * 78)

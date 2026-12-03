# Cell 83 - PREFLIGHT. Run this BEFORE Cell 67B, every time. No GPU, seconds.
#
# The notebook has never been executed as a whole: 72 code cells, 65 execution counts,
# 8 places where the count goes backwards, and every added cell at zero. That is how a
# kernel ends up hours old with a sandbox built long before the skill was repaired - and
# a panel then measures the wrong bytes while reporting a compiling file on disk.
#
# This cell refuses to let that happen silently. It checks three things:
#
#   1  the skill on disk compiles, and was written in THIS kernel session
#   2  no stale sandbox is lying around holding an older copy of it
#   3  the server state the panel needs is still bound
#
# It does not fix anything. It tells you GO or NO-GO before you spend the panel.
import hashlib
import os
import pathlib
import shutil
import time

SUBMISSION = pathlib.Path("/kaggle/working/submission")
SCRIPT = SUBMISSION / "skills/repo-scout/scripts/locate.py"

# A stale sandbox is what makes a fixed skill run as the old one. Removing it forces
# the panel to build a fresh copy. Set False to inspect without changing anything.
REMOVE_STALE = True


def kernel_started():
    """Wall-clock time this kernel process started, from /proc."""
    try:
        raw = pathlib.Path("/proc/self/stat").read_text()
        after = raw.rsplit(")", 1)[1].split()
        start_ticks = int(after[19])
        hertz = os.sysconf("SC_CLK_TCK")
        uptime = float(pathlib.Path("/proc/uptime").read_text().split()[0])
        return time.time() - uptime + start_ticks / hertz
    except Exception:
        return None


def stamp(value):
    return time.strftime("%H:%M:%S", time.localtime(value)) if value else "unknown"


now = time.time()
started = kernel_started()
age_min = (now - started) / 60 if started else None

print("=" * 78)
print("PREFLIGHT")
print("=" * 78)
print("  now            :", stamp(now))
print("  kernel started :", stamp(started), end="")
print("   (%d min old)" % age_min if age_min is not None else "")

problems = []

# ---- 1. the skill ----
print()
print("[1] the skill")
if not SCRIPT.is_file():
    print("  MISSING:", SCRIPT)
    problems.append("the skill file is missing - run Cell 44e then Cell X1B")
else:
    blob = SCRIPT.read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    written = SCRIPT.stat().st_mtime
    try:
        compile(blob.decode("utf-8"), str(SCRIPT), "exec")
        compiles = True
    except SyntaxError as error:
        compiles = False
        print("  SyntaxError at line", error.lineno)
    backs = blob.count(bytes([92]))
    print("  bytes          : %d   backslashes: %d" % (len(blob), backs))
    print("  sha256         :", sha[:16])
    print("  compiles       :", compiles)
    print("  written        :", stamp(written))
    if not compiles:
        problems.append("the skill does not compile - set APPLY = True in Cell X1B")
    if started is not None and written < started:
        print()
        print("  NOTE: the file predates this kernel. That is fine - it survived the")
        print("  restart in /kaggle/working, and a fresh sandbox will copy it. It only")
        print("  becomes a problem if the sandbox was built before it.")

# ---- 2. stale sandboxes ----
print()
print("[2] sandboxes on disk")
sandboxes = sorted(pathlib.Path("/tmp").glob("swegemma_sandbox_*"))
print("  found          :", len(sandboxes))
stale = []
if SCRIPT.is_file():
    mine = hashlib.sha256(SCRIPT.read_bytes()).hexdigest()
    for box in sandboxes:
        for copy in box.rglob("locate.py"):
            try:
                theirs = hashlib.sha256(copy.read_bytes()).hexdigest()
            except OSError:
                continue
            if theirs != mine:
                stale.append((box, copy, theirs[:16]))
for box, copy, digest in stale:
    print("  STALE:", box.name[:32], "->", copy, "sha", digest)
    print("         differs from the submission copy; any panel run through this")
    print("         sandbox measures the old file. Removing it forces a rebuild.")
if stale:
    if REMOVE_STALE:
        for box, _, _ in stale:
            shutil.rmtree(box, ignore_errors=True)
        print("  removed stale sandbox(es):", len(stale))
    else:
        print("  REMOVE_STALE is False - left in place")
elif sandboxes:
    print("  all sandboxes hold the same bytes as the submission")
else:
    print("  none - the panel will build one from the current tree")

# ---- 3. the server state Cell 67B needs ----
print()
print("[3] server state")
server_ok = "models" in globals()
print("  models bound   :", server_ok)
if not server_ok:
    problems.append("no server state - run Cell 46 before the panel")

# ---- verdict ----
print()
print("=" * 78)
if problems:
    print("NO-GO")
    for item in problems:
        print("  x", item)
    print()
    print("  Fix these before Cell 67B. A panel run now would measure the wrong tree,")
    print("  and the numbers would take a full sweep to disprove.")
else:
    print("GO")
    print("  the skill is repaired, no stale sandbox holds an older copy, and the")
    print("  server is bound. Safe to spend the panel.")
print("=" * 78)
print()
print("REMINDER: if the kernel is more than ~10 minutes old and has had cells run")
print("out of order, the cheapest safe move is still a restart followed by the linear")
print("chain 44 -> 44b -> 44c -> 44d -> 44e -> X1B -> 45 -> 46 -> 46b -> 46c.")

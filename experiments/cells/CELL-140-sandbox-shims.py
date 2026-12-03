# CELL-140 - put the two sandbox shims where the tests can import them.
#
# WHY: the official image (docker/Dockerfile.sandbox) COPYs imp.py and telnetlib.py into
# /usr/local/lib/python3.13/site-packages. The subprocess panel creates its own venv and does not
# copy them, so fastapi tests that import flasgger raise ModuleNotFoundError: imp and come back as
# "collection error". Those tasks pass on the grader. This cell removes that error class locally.
#
# Both files already ship inside the competition data at <DATA_DIR>/docker/, so nothing is embedded.
# Run this AFTER the wheel install and BEFORE Cell 46 (server) and Cell 67B (panel).
import shutil
import site
import subprocess
import sys
from pathlib import Path

DATA_DIR = Path("/kaggle/input/competitions/gemma-4-developer-agent")
SHIMS = ["imp.py", "telnetlib.py"]
source_dir = DATA_DIR / "docker"
assert source_dir.is_dir(), "attach the competition data; docker/ is missing"

candidates = []
for path in site.getsitepackages():
    candidates.append(Path(path))
if site.getusersitepackages():
    candidates.append(Path(site.getusersitepackages()))
for path in sys.path:
    if path.endswith("site-packages") or path.endswith("dist-packages"):
        candidates.append(Path(path))

installed = []
for sp in dict.fromkeys(candidates):
    if not sp.is_dir() or not (sp.stat().st_mode & 0o200):
        continue
    for name in SHIMS:
        try:
            shutil.copy2(source_dir / name, sp / name)
            installed.append(str(sp / name))
        except OSError as error:
            print("skip", sp, name, error)

print("shims installed:", len(installed))
for path in installed:
    print("  ", path)

probe = subprocess.run(
    [sys.executable, "-c", "import imp, telnetlib; print('imp+telnetlib ok')"],
    capture_output=True, text=True,
)
print("probe:", (probe.stdout or probe.stderr).strip()[-200:])

# The panel's venv may be created without system site-packages. After the first panel task, check
# results_*/test_outputs/*.log for "No module named 'imp'". If it appears, run this loop to copy the
# shims into every live sandbox venv as well.
live = list(Path("/tmp").glob("swegemma_sandbox_*/venv/lib/python*/site-packages"))
for sp in live:
    for name in SHIMS:
        shutil.copy2(source_dir / name, sp / name)
    print("venv patched:", sp)

if probe.returncode != 0:
    print("KERNEL python still cannot import the shims: check write permissions on site-packages.")
elif not live:
    print("no live sandbox venv yet. If a later panel log names 'imp', re-run this cell after the")
    print("first task so the venv loop above patches the venvs that exist.")

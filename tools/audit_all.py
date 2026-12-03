"Audit every notebook in notebooks/. Run before delivering anything."
import pathlib
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parent.parent
targets = sorted((root / 'notebooks').glob('*.ipynb'))
if not targets:
    print('no notebooks/')
    raise SystemExit(0)

status = 0
for path in targets:
    result = subprocess.run([sys.executable, str(root / 'tools' / 'audit_notebook.py'), str(path)])
    status |= result.returncode
    print()
print('=' * 74)
print('%d notebook(s), overall %s' % (len(targets), 'PASS' if status == 0 else 'FAIL'))
print('=' * 74)
raise SystemExit(status)
# Cell 84 - PHASE 3 INTERVENTION 2: stop the harness own executor shim ranking first.
#
# EVIDENCE, from the P1 panel of 2026-10-21 20:39. The skill succeeded on 7 of 9 and its
# output is in the trace. For requests_7502 the candidates were:
#
#   .adk_exec_178802a2.py   score 0.51818   symbol _materialize_and_run   <- RANK 1
#   src/requests/compat.py  score 0.39167
#   src/requests/models.py  score 0.38333   <- the file the gold patch edits
#
# The RANK 1 file is the ADK executor wrapper. It lives in the sandbox workspace root as
# a dotfile and contains the issue text inside a sys.argv assignment, so it matches the
# query better than any real source file and takes rank 1 on every task.
#
# collect() already excludes .git, __pycache__, node_modules, .venv and tests. It does
# not exclude dotfiles, and this is one. One condition fixes it.
#
# Leaving APPLY off keeps the skill exactly as Cell X1B wrote it, so the change can be
# measured on its own against the run that produced the numbers above.
import hashlib
import pathlib

APPLY = False

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
SCRIPT = AGENT_DIR / 'skills' / 'repo-scout' / 'scripts' / 'locate.py'

ANCHOR = (
    '        if ".git" in parts or "__pycache__" in parts '
    'or "node_modules" in parts or ".venv" in parts:' + chr(10) +
    '            continue' + chr(10)
)
INSERT = (
    '        # The ADK writes its executor wrapper into the root as a dotfile' + chr(10) +
    '        # holding the issue text in sys.argv. It beats every' + chr(10) +
    '        # real source file, so it is never an answer.' + chr(10) +
    '        if path.name.startswith("."):' + chr(10) +
    '            continue' + chr(10)
)

GUARD = 'path.name.startswith(".")'

if not SCRIPT.is_file():
    raise SystemExit('no skill at %s - run Cell 44e then Cell X1B' % SCRIPT)

before = SCRIPT.read_bytes().decode('utf-8')
print('=' * 74)
print('skill: exclude the harness own files')
print('=' * 74)
print('  before : %d bytes' % len(before))

if GUARD in before:
    print('  the filter is already present - nothing to do')
else:
    print('  anchor found:', ANCHOR in before)
    if ANCHOR not in before:
        raise SystemExit('collect() anchor absent - skill differs from expected')
    if not APPLY:
        print()
        print('  APPLY = False - the skill is untouched.')
        print('  Flip it after the panel above has been logged.')
    else:
        after = before.replace(ANCHOR, ANCHOR + INSERT, 1)
        SCRIPT.write_bytes(after.encode('utf-8'))
        written = SCRIPT.read_bytes()
        print('  after  : %d bytes' % len(written))
        print('  sha256 :', hashlib.sha256(written).hexdigest()[:16])
        compile(written.decode('utf-8'), str(SCRIPT), 'exec')
        print('  compiles: True')
        assert GUARD in written.decode('utf-8')
        print()
        print('RESULT: dotfiles skipped; .adk_exec can no longer rank.')
        print('Re-run Cell 83, then Cell 67B. A new sandbox is required: the old')
        print('one still holds the previous copy of this file.')
print('=' * 74)

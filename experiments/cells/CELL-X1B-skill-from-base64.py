# Cell X1B - write the skill from base64. No triple-quoted Python, no escapes.
#
# WHY THIS REPLACES CELL X1.
#
# Cell 44e stores locate.py inside a triple-quoted string literal. Inside one, a
# backslash-quote is an ESCAPE, so it collapses to a bare quote. The notebook SOURCE
# looks correct while the VALUE written to disk is not:
#
#   shipped value : 16328 bytes, 1 backslash   ->  SyntaxError at line 74
#   correct value : 16330 bytes, 3 backslashes ->  compiles
#
# The agent proved the consequence on 2026-10-14: at 7.6 s run_skill_script returned
# empty stdout, the agent read SyntaxError, said it would fall back to grep, and never
# called the skill again. The 0.17 was earned with the skill dead on every task.
#
# ORDER: this cell must be the LAST thing that writes locate.py. Cell 44e also writes
# it, from the broken literal, so RE-RUNNING CELL 44e AFTER THIS CELL UNDOES THE FIX.
#
# A base64 blob cannot be touched by any escape rule, copy path or transport. The regex
# repair in the old Cell X1 worked, but it was heuristic. This is deterministic: one
# constant, one sha, one file.
import base64
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import zlib

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
SCRIPT = AGENT_DIR / 'skills/repo-scout/scripts/locate.py'

# Leaving APPLY off keeps the tree exactly as Cell 44e wrote it, so the panel measures
# the shipped tree. That is B0. Turning it on is the one change this plan tests.
APPLY = True

EXPECT_BYTES = 16330
EXPECT_SHA = '1d65d4eb656f74e7748a179e98c4943affad298dc762cc1aff4a752d27b30b49'

PAYLOAD = (
    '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'
)

data = zlib.decompress(base64.b64decode(PAYLOAD))
got = hashlib.sha256(data).hexdigest()

print('=' * 74)
print('skill writer')
print('=' * 74)
print('  embedded   : %d bytes, %d backslashes' % (len(data), data.count(bytes([92]))))
print('  sha256     :', got[:32])
print('  expected   :', EXPECT_SHA[:32])
if not APPLY:
    print('=' * 74)
    print('skill writer')
    print('=' * 74)
    print('  APPLY      : False')
    print()
    print('B0: the tree is exactly as Cell 44e wrote it. That is the baseline.')
    print('Set APPLY = True to measure the one change against it.')
    print('=' * 74)
else:
    assert len(data) == EXPECT_BYTES, 'size %d != %d' % (len(data), EXPECT_BYTES)
    assert got == EXPECT_SHA, 'sha mismatch - the literal is corrupt'

    SCRIPT.parent.mkdir(parents=True, exist_ok=True)
    SCRIPT.write_bytes(data)
    print('  written    :', SCRIPT)

    blob = SCRIPT.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == EXPECT_SHA, 'round-trip failed'
    print('  round-trip : byte-identical')

    try:
        compile(blob.decode('utf-8'), str(SCRIPT), 'exec')
        print('  compiles   : True')
    except SyntaxError as error:
        print('  compiles   : FALSE at line %s: %s' % (error.lineno, error.msg))
        raise

    # Functional probe. resolve_root prefers a candidate with >= 20 .py files before it
    # it will fall back, so the probe repo must be a real one: a 2-file stub is ignored
    # the skill silently ranks the current directory instead.
    NL = chr(10)
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        (root / 'pkg').mkdir()
        (root / 'pkg' / '__init__.py').write_text('', encoding='utf-8')
        for index in range(25):
            (root / 'pkg' / ('mod%02d.py' % index)).write_text(
                'def helper_%02d(value):' % index + NL +
                '    return value + %d' % index + NL,
                encoding='utf-8')
        (root / 'pkg' / 'widget.py').write_text(
            'def build_widget(name):' + NL +
            '    return {"name": name, "size": 0}' + NL,
            encoding='utf-8')
        probe = subprocess.run(
            [sys.executable, str(SCRIPT), 'build_widget returns the wrong size',
             '--root', str(root)],
            capture_output=True, text=True, timeout=180)
        print('  probe exit :', probe.returncode)
        if probe.returncode != 0:
            print('  probe err  :', (probe.stderr or '')[-400:])
        assert probe.returncode == 0, 'the skill does not run'
        parsed = json.loads(probe.stdout)
        paths = [c.get('path') for c in parsed.get('candidates', [])]
        print('  probe ranks:', paths[:3])
        assert paths, 'the skill returned no candidates'
        assert any('widget' in (p or '') for p in paths), 'target did not rank'

    print()
    print('RESULT: it compiles, runs, and ranks the target. First time for all three.')
    print('=' * 74)

print()
print('SKILL ON DISK')
try:
    final = SCRIPT.read_bytes()
    compile(final.decode('utf-8'), str(SCRIPT), 'exec')
    print('  %d bytes, COMPILES -> this run measures a LIVE skill' % len(final))
except OSError:
    print('  MISSING -> every task will fall back to grep')
except SyntaxError as error:
    print('  %d bytes, SyntaxError at line %s' % (len(final), error.lineno))
    print('  -> this run measures a DEAD skill. Set APPLY = True and re-run.')

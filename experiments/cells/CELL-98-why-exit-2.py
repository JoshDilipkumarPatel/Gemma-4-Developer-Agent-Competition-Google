# Cell 98 - WHY did a task exit 2? Dump the collection error from the trace.
#
# exit 2 means pytest could not COLLECT the tests. That is an environment fault, not
# an agent failure, and the trace already holds the message - Cell 86 throws it away.
#
# From forum topic 744370 (Oleksii Zhukov ran every gold patch through the harness):
#
#   Docker sandbox : fastapi - 63 tasks fail at import. pydantic 2.13.4 arrives WITHOUT
#                    typing_inspection; dirty_equals and inline_snapshot missing too.
#   Notebook image : fastapi imports work there; the remaining fastapi failures are the
#                    missing inline_snapshot and dirty_equals helpers.
#
# And topic 747248: with the public kit and a GOLD patch only 43 of 129 resolve, with
# typing_inspection blamed on 61 of 67 fastapi tasks. Hosts confirm every TEST task
# resolves at 100% with a gold patch, so this is a LOCAL environment fault.
#
# CONSEQUENCE: fastapi tasks cannot resolve locally whatever the agent does. Ten of our
# twenty panel tasks are fastapi. So the measurable cohort is rich + requests, and
# why 'resolved 3/20' is not the number to optimise.
#
# This cell prints the real error so we stop guessing.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
PANEL = ROOT / 'panel_last.json'
MARKERS = ('ModuleNotFoundError', 'ImportError', 'errors during collection',
           'no tests ran', 'ERROR collecting', 'typing_inspection',
           'inline_snapshot', 'dirty_equals')

if not PANEL.is_file():
    raise SystemExit('no panel_last.json - run Cell 67 first')
raw = json.loads(PANEL.read_text(encoding='utf-8'))
rows = raw.get('rows', []) if isinstance(raw, dict) else raw
broken = [r for r in rows if r.get('exit') == 2]
print('tasks:', len(rows), '| exit 2 (collection error):', len(broken))
if not broken:
    print('  None. Every task collected and ran.')
    print()
    print('  This is the healthy case: no task was blocked by a missing dependency.')
    print('  exit 1 now means the patch was wrong, exit -1 means the clock ran out,')
    print('  and exit 0 means it resolved. Those are all agent outcomes and all')
    print('  actionable - unlike exit 2, which no agent change could fix.')


def text_of(value):
    if value is None:
        return ''
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return chr(10).join(text_of(v) for v in value.values())
    if isinstance(value, list):
        return chr(10).join(text_of(v) for v in value)
    return str(value)


found_any = {}
for row in broken:
    task = str(row.get('task'))
    print()
    print('=' * 74)
    print('%s   exit 2   patch %s chars' % (task, row.get('patch_chars')))
    print('=' * 74)
    found = False
    paths = sorted(ROOT.glob('results_*/traces/trace_%s.json' % task),
                   key=lambda p: p.stat().st_mtime, reverse=True)[:1]
    for path in paths:
        try:
            trace = json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            continue
        for step in trace.get('steps', []):
            blob = text_of(step.get('observation'))
            if not any(marker in blob for marker in MARKERS):
                continue
            for line in blob.splitlines():
                if any(marker in line for marker in MARKERS):
                    print('   ' + line.strip()[:148])
                    for marker in MARKERS:
                        if marker in line:
                            found_any[marker] = found_any.get(marker, 0) + 1
                    found = True
            if found:
                break
        if found:
            break
    if not found:
        print('   no import error in the trace: the exit code came from evaluation,')
        print('   not from the sandbox run. Look at the full observation instead.')

print()
print('=' * 74)
if found_any:
    print('markers seen across the broken tasks:')
    for marker, count in sorted(found_any.items(), key=lambda kv: -kv[1]):
        print('   %-28s %d' % (marker, count))
print()
print('HOW TO READ IT')
print('  typing_inspection / inline_snapshot / dirty_equals -> LOCAL kit missing')
print('  a dependency. The task cannot resolve locally whatever the agent does. Do not')
print('  count it as a failure and do not tune the agent against it.')
print('  Otherwise the patch itself broke an import - that one IS the agent.')
print('=' * 74)
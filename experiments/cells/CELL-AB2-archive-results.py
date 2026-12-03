# Cell AB2 - ARCHIVE the panel's results under the current arm. Run right after Cell 67.
#
# Cell 67 writes every task to /kaggle/working/results_<task_id>/ and APPENDS, so the
# second arm would land on the first. This moves the set into arm_<ARM>/ so both
# arms stay separate and the comparison in Cell AB3 can read both.
#
#   ARM = "A" -> arm_a/results_<task_id>/
#   ARM = "B" -> arm_b/results_<task_id>/
import json
import pathlib
import shutil

ARM = "A"          # <- must match the ARM used in Cell AB1
assert ARM in ("A", "B")

WORKING = pathlib.Path('/kaggle/working')
stamp = WORKING / ('tree_%s.json' % ARM)
assert stamp.is_file(), 'run Cell AB1 for arm %s before the panel' % ARM

found = sorted(WORKING.glob('results_*'))
found = [p for p in found if p.is_dir()]
assert found, 'no results_* directories - run Cell 67 first'
print('found %d result directories' % len(found))

rows = []
for path in found:
    task = path.name[len('results_'):]
    log = path / 'task_results.jsonl'
    entry = {'task': task}
    if log.is_file():
        for line in log.read_text(encoding='utf-8').splitlines():
            if line.strip():
                entry = json.loads(line)
                entry['task'] = task
    rows.append(entry)

destination = WORKING / ('arm_%s' % ARM.lower())
if destination.exists():
    shutil.rmtree(destination)
destination.mkdir(parents=True)
for path in found:
    shutil.move(str(path), str(destination / path.name))

print()
print('=' * 78)
print('ARM', ARM, '->', destination)
print('=' * 78)
resolved = deaths = failed = errors = 0
for entry in rows:
    code = entry.get('test_exit_code', entry.get('exit'))
    VERDICT = {0: 'RESOLVED', 1: 'test failed', 2: 'collection', -1: 'budget death'}
    mark = VERDICT.get(code, str(code))
    if code == 0:
        resolved += 1
    elif code == -1:
        deaths += 1
    elif code == 2:
        errors += 1
    else:
        failed += 1
    patch = len(entry.get('agent_patch') or '')
    print('  %-16s exit=%-3s %-14s patch=%d chars' % (
        entry.get('task'), code, mark, patch))

print()
print('  resolved %d | test failed %d | budget deaths %d | collection errors %d | of %d'
      % (resolved, failed, deaths, errors, len(rows)))
(destination / 'summary.json').write_text(json.dumps(
    {'arm': ARM, 'tasks': len(rows), 'resolved': resolved,
     'failed': failed, 'deaths': deaths, 'errors': errors}), encoding='utf-8')
print()
print('RESULT: arm %s archived. %d tasks, %d resolved.' % (ARM, len(rows), resolved))
print('  Now: switch arms (Cell 44c or E1), then AB1, Cell 67, AB2 again.')
print('  Then run Cell AB3 for the comparison.')
print('=' * 78)

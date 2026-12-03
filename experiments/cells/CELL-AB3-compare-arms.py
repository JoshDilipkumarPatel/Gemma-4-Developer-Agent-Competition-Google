# Cell AB3 - THE COMPARISON. CPU only. Run after both arms have been archived.
#
# Reads arm_a/ and arm_b/, prints every task side by side, and gives delta in TASKS.
# One task on the 58-task public board is 1.724 pp, so a delta of 2 tasks is +0.034.
#
# The adoption rule, from the leaderboard's own noise: identical resubmits have moved by
# 0.13-0.17, which is 2-3 tasks. A change is worth a slot only if it wins at
# least 2 tasks here. Fewer than that is indistinguishable from luck.
import json
import pathlib

WORKING = pathlib.Path('/kaggle/working')
PER_TASK = 1.724 / 100.0          # 1 task on the public board
THRESHOLD = 2                     # tasks that must be gained to justify a submission

VERDICT = {0: 'RESOLVED', 1: 'test failed', 2: 'collection', -1: 'budget death'}


def load(arm):
    root = WORKING / ('arm_%s' % arm)
    assert root.is_dir(), 'arm_%s missing - run Cell AB2 for it' % arm
    rows = {}
    for path in sorted(root.glob('results_*')):
        task = path.name[len('results_'):]
        entry = {'task': task, 'exit': None, 'patch_chars': 0}
        log = path / 'task_results.jsonl'
        if log.is_file():
            for line in log.read_text(encoding='utf-8').splitlines():
                if not line.strip():
                    continue
                payload = json.loads(line)
                entry = {
                    'task': task,
                    'exit': payload.get('test_exit_code', payload.get('exit')),
                    'patch_chars': payload.get('agent_patch_chars',
                                               len(payload.get('agent_patch') or '')),
                    'tool_calls': payload.get('tool_calls'),
                    'duration': payload.get('duration_seconds'),
                }
        rows[task] = entry
    return rows


a = load('a')
b = load('b')
tasks = sorted(set(a) | set(b))

print('=' * 84)
print('ARM A  (original, what scored 0.17)   vs   ARM B  (current tree)')
print('=' * 84)
print('%-16s %-14s %-14s %s' % ('task', 'A', 'B', 'delta'))
print('-' * 84)

totals = {'a': 0, 'b': 0}
deaths = {'a': 0, 'b': 0}
patches = {'a': 0, 'b': 0}
gained, lost, same = [], [], []
for task in tasks:
    ea = a.get(task, {}).get('exit')
    eb = b.get(task, {}).get('exit')
    totals['a'] += int(ea == 0)
    totals['b'] += int(eb == 0)
    deaths['a'] += int(ea == -1)
    deaths['b'] += int(eb == -1)
    patches['a'] += int(bool(a.get(task, {}).get('patch_chars')))
    patches['b'] += int(bool(b.get(task, {}).get('patch_chars')))
    if ea != 0 and eb == 0:
        delta = 'GAINED'
        gained.append(task)
    elif ea == 0 and eb != 0:
        delta = 'LOST'
        lost.append(task)
    else:
        delta = 'same'
        same.append(task)
    print('%-16s %-14s %-14s %s' % (
        task,
        VERDICT.get(ea, str(ea)),
        VERDICT.get(eb, str(eb)),
        delta))

print('-' * 84)
print()
print('=' * 84)
print('SCOREBOARD')
print('=' * 84)
print('  %-22s %8s %8s %8s' % ('', 'ARM A', 'ARM B', 'delta'))
print('  %-22s %8d %8d %+8d' % ('resolved', totals['a'], totals['b'],
                                 totals['b'] - totals['a']))
print('  %-22s %8d %8d %+8d' % ('budget deaths', deaths['a'], deaths['b'],
                                 deaths['b'] - deaths['a']))
print('  %-22s %8d %8d %+8d' % ('tasks with a patch', patches['a'], patches['b'],
                                 patches['b'] - patches['a']))
print('  %-22s %8d %8d %8d' % ('tasks compared', len(tasks), len(tasks), 0))
print()
print('  gained :', gained or 'none')
print('  lost   :', lost or 'none')
print()
net = totals['b'] - totals['a']
print('=' * 84)
print('VERDICT')
print('=' * 84)
print('  net %+d task(s) for ARM B on %d tasks = %+0.3f on a 58-task board'
      % (net, len(tasks), net * PER_TASK * 58 / max(1, len(tasks))))
print()
if net >= THRESHOLD:
    print('  ARM B WINS by %d tasks. That is above the 2-3 task noise band.' % net)
    print('  Worth a submission slot - the first the panel has ever justified.')
elif net > 0:
    print('  ARM B is %d task ahead, which is INSIDE the 2-3 task noise band.' % net)
    print('  Not enough to justify a slot. Do not submit on this.')
elif net == 0:
    print('  No difference. The two trees score the same on what can be measured.')
    print('  Prefer the SIMPLER tree; spend the slot on a real change instead.')
else:
    print('  ARM B LOSES by %d tasks. Keep the original tree.'
          % abs(net))
print()
if deaths['b'] > deaths['a']:
    print('  NOTE: ARM B died on the clock %d more time(s). Deaths first'
          % (deaths['b'] - deaths['a']))
    print('        to look at: a death is a task that never reached edit_file.')
print('=' * 84)

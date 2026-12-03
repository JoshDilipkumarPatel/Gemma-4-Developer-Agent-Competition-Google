# COMPARE - paste both blocks from the two notebooks. CPU only, runs anywhere.
#
# Copy everything between PASTE-BLOCK-BEGIN and PASTE-BLOCK-END from ARM A, then from ARM B.
# One task on the 58-task public board is 1.724 pp. Identical resubmits have moved 2-3 tasks,
# so a change is only worth a submission slot if it wins at least 2 tasks here.
import re

BLOCK_A = """
<paste ARM A block here>
"""

BLOCK_B = """
<paste ARM B block here>
"""

PER_TASK = 1.724 / 100.0
THRESHOLD = 2


def parse(text):
    info = {'per_task': {}}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(('=', 'PASTE-BLOCK')):
            continue
        if line.startswith('arm:'):
            info['arm'] = line.split(':', 1)[1].strip()
        elif line.startswith('tree:'):
            info['tree'] = line.split(':', 1)[1].strip()
        elif line.startswith('skills:'):
            info['skills'] = line.split(':', 1)[1].strip()
        elif line.startswith('edit_prompt_bytes:'):
            info['prompt'] = line.split(':', 1)[1].strip()
        elif line.startswith('resolved:'):
            info['resolved'] = int(line.split(':', 1)[1])
        elif line.startswith('test_failed:'):
            info['failed'] = int(line.split(':', 1)[1])
        elif line.startswith('budget_deaths:'):
            info['deaths'] = int(line.split(':', 1)[1])
        elif line.startswith('collection_errors:'):
            info['errors'] = int(line.split(':', 1)[1])
        elif line.startswith('tasks_with_patch:'):
            info['patched'] = int(line.split(':', 1)[1])
        elif '=' in line and 'patch=' in line:
            task = line.split('=', 1)[0].strip()
            verdict = line.split('=', 1)[1].split('patch=')[0].strip()
            patch = int(re.search(r'patch=(\d+)', line).group(1))
            info['per_task'][task] = (verdict, patch)
    return info


a = parse(BLOCK_A)
b = parse(BLOCK_B)
if not a.get('resolved') or not b.get('resolved'):
    raise SystemExit('fill in both blocks first')

print('=' * 74)
print('ARM A: %s | %s | skills %s | prompt %s B'
      % (a.get('arm'), a.get('tree'), a.get('skills'), a.get('prompt')))
print('ARM B: %s | %s | skills %s | prompt %s B'
      % (b.get('arm'), b.get('tree'), b.get('skills'), b.get('prompt')))
print('=' * 74)
print('%-16s %-14s %-14s %s' % ('task', 'A', 'B', 'delta'))
print('-' * 74)

tasks = sorted(set(a['per_task']) | set(b['per_task']))
gained, lost = [], []
for task in tasks:
    va = a['per_task'].get(task, ('-', 0))[0]
    vb = b['per_task'].get(task, ('-', 0))[0]
    if va != 'RESOLVED' and vb == 'RESOLVED':
        mark = 'GAINED'
        gained.append(task)
    elif va == 'RESOLVED' and vb != 'RESOLVED':
        mark = 'LOST'
        lost.append(task)
    else:
        mark = 'same'
    print('%-16s %-14s %-14s %s' % (task, va, vb, mark))

print('-' * 74)
print('%-22s %8s %8s %8s' % ('', 'ARM A', 'ARM B', 'delta'))
print('%-22s %8d %8d %+8d' % ('resolved', a.get('resolved', 0), b.get('resolved', 0),
                             b.get('resolved', 0) - a.get('resolved', 0)))
print('%-22s %8d %8d %+8d' % ('budget deaths', a.get('deaths', 0), b.get('deaths', 0),
                             b.get('deaths', 0) - a.get('deaths', 0)))
print('%-22s %8d %8d %+8d' % ('tasks with a patch', a.get('patched', 0), b.get('patched', 0),
                             b.get('patched', 0) - a.get('patched', 0)))
print()
print('gained:', gained or 'none')
print('lost  :', lost or 'none')
net = b.get('resolved', 0) - a.get('resolved', 0)
print()
print('=' * 74)
print('VERDICT: net %+d task(s)' % net)
if net >= THRESHOLD:
    print('  ARM B WINS by %d tasks - above the 2-3 task noise band.' % net)
    print('  Worth a submission slot.')
elif net > 0:
    print('  ARM B is ahead by %d, INSIDE the noise band. Do not submit on this.' % net)
elif net == 0:
    print('  Tie. Prefer ARM A - it is the only tree with a measured score.')
else:
    print('  ARM B LOSES by %d. Keep the original tree.' % abs(net))
print('=' * 74)

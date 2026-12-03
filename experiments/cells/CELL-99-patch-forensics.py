# Cell 99 - PATCH FORENSICS: did the agent edit the right place, or the wrong place?
#
# The measurement we have never made. Panels report resolved or death, which
# conflates three completely different failures:
#
#   RIGHT region, WRONG change   -> the edit prompt is the problem
#   WRONG region                 -> localization is still the problem
#   NO patch at all              -> the loop is still the problem
#
# The results directory keeps the agent's exact diff, so this can be answered offline:
#   results_*/patches/<task>.patch      the agent's diff, extracted from Container A
# and the gold diff is in tasks.jsonl. Both are on disk. No model, no GPU, no budget.
#
# Verdicts, from the AGENT patch compared with the GOLD patch:
#   RIGHT REGION             a changed line falls inside the gold's changed lines
#   RIGHT FILE WRONG REGION  right file, wrong line
#   WRONG FILE               no file in common
#   NO PATCH                 nothing was produced
#
# A high RIGHT REGION count means localization is done and edit quality is the frontier.
import json
import re
from pathlib import Path

ROOT = Path('/kaggle/working')
TASKS = Path('/kaggle/input/competitions/gemma-4-developer-agent/tasks.jsonl')
if not TASKS.is_file():
    alt = Path('/kaggle/input/gemma-4-developer-agent/tasks.jsonl')
    TASKS = alt if alt.is_file() else TASKS
HUNK = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')


def parse_patch(text):
    """{path: set of old-side line numbers the diff touches}."""
    files, current, lineno = {}, None, 0
    for line in (text or '').splitlines():
        if line.startswith('--- '):
            current = None
            continue
        if line.startswith('+++ '):
            name = line[4:].strip()
            if name.startswith('b/'):
                name = name[2:]
            current = None if name == '/dev/null' else name
            if current:
                files.setdefault(current, set())
            continue
        match = HUNK.match(line)
        if match and current:
            lineno = int(match.group(1))
            continue
        if current is None or not line:
            continue
        if line.startswith('+'):
            files[current].add(lineno)
        elif line.startswith('-'):
            files[current].add(lineno)
            lineno += 1
        else:
            lineno += 1
    return {k: v for k, v in files.items() if v}


gold = {}
if TASKS.is_file():
    for raw in TASKS.read_text(encoding='utf-8').splitlines():
        if not raw.strip():
            continue
        task = json.loads(raw)
        gold[task['instance_id']] = parse_patch(task.get('patch'))
else:
    print('WARNING: tasks.jsonl not found - gold regions unavailable')

panel = ROOT / 'panel_last.json'
wanted = []
if panel.is_file():
    data = json.loads(panel.read_text(encoding='utf-8'))
    rows = data.get('rows', []) if isinstance(data, dict) else data
    wanted = [str(r.get('task')) for r in rows]
if not wanted:
    wanted = sorted({p.stem for p in ROOT.glob('results_*/patches/*.patch')})
print('tasks to inspect:', wanted)

results = []
for task in wanted:
    agent_files = {}
    found = False
    for path in sorted(ROOT.glob('results_*/patches/%s.patch' % task)):
        found = True
        agent_files = parse_patch(path.read_text(encoding='utf-8', errors='ignore'))
        break
    expected = gold.get(task) or {}
    if not found or not agent_files:
        results.append({'task': task, 'verdict': 'NO PATCH', 'files': '', 'overlap': 0})
        continue
    if not expected:
        results.append({'task': task, 'verdict': 'no gold', 'files': '', 'overlap': 0})
        continue
    shared = sorted(set(agent_files) & set(expected))
    if not shared:
        results.append({'task': task, 'verdict': 'WRONG FILE',
                        'files': '', 'overlap': 0})
        continue
    overlap = 0
    for name in shared:
        for line in agent_files[name]:
            if line in expected[name]:
                overlap += 1
    verdict = 'RIGHT REGION' if overlap else 'RIGHT FILE WRONG REGION'
    results.append({'task': task, 'verdict': verdict,
                    'files': shared[0], 'overlap': overlap})

print()
print('%-18s %-24s %8s  %s' % ('task', 'verdict', 'overlap', 'file'))
print('-' * 82)
counts = {}
for r in results:
    counts[r['verdict']] = counts.get(r['verdict'], 0) + 1
    print('%-18s %-24s %8d  %s' % (r['task'], r['verdict'], r['overlap'],
                                     r['files'][:40]))

print()
print('=' * 74)
VERDICTS = ('RIGHT REGION', 'RIGHT FILE WRONG REGION',
            'WRONG FILE', 'NO PATCH', 'no gold')
for verdict in VERDICTS:
    if verdict in counts:
        print('  %-24s %d' % (verdict, counts[verdict]))
print()
print('HOW TO READ IT')
print('  RIGHT REGION             localization worked; if the test still failed,')
print('                           the EDIT is the frontier.')
print('  RIGHT FILE WRONG REGION  right file, wrong line: the gold symbol was')
print('                           offered but the agent edited elsewhere in it.')
print('  WRONG FILE               localization is still the problem for this task.')
print('  NO PATCH                 the loop is still the problem.')
print('=' * 74)

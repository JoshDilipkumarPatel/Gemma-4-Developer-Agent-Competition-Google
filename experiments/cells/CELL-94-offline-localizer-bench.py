# Cell 94 - the offline localizer benchmark. CPU ONLY, no GPU, no quota.
#
# THE HARD PREP. Before any GPU is spent, answer one question: does the skill hand the
# agent the code that actually has to change?
#
# It runs locate.py over EVERY public task's snapshot. No model, no server, no agent,
# no budget - and therefore no GPU quota. The snapshots already ship with the
# competition data as snapshots/<task>.tgz, so this needs nothing else attached.
#
# What it measures
#   file hit@1/5/10  is the gold file in the candidate list
#   SOURCE           does the returned source COVER the gold changed lines
#   OUTLINE          for a pure insertion, does the outline point at the gap
#   REACHABLE        source or outline - the CEILING on any edit prompt
#
# WHY REACHABLE IS THE NUMBER THAT MATTERS. If the skill never shows the agent the
# line that has to change, no prompt can save that task, and blaming the model is
# wrong. Measured on a six-task working set, adding the enclosing-symbol view took
# coverage from 66.7% to 83.3% with ZERO GPU. That is the trade this cell exists for.
#
# Extracts one snapshot at a time and deletes it, so it needs about 1 GB of disk,
# not the 27 GB that all 129 snapshots would take.
#
# Expected runtime: roughly 3-6 minutes for 129 tasks. Safe to re-run.
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile

SN = None
for base in ('/kaggle/input/competitions/gemma-4-developer-agent',
             '/kaggle/input/gemma-4-developer-agent'):
    if pathlib.Path(base, 'snapshots').is_dir():
        SN = pathlib.Path(base, 'snapshots')
        TASKS = pathlib.Path(base, 'tasks.jsonl')
        break
assert SN, 'no snapshots/ under /kaggle/input - attach the competition data'
SKILL = pathlib.Path('/kaggle/working/submission/skills/repo-scout/scripts/locate.py')
assert SKILL.is_file(), 'no skill - run Cell 81 first'
import hashlib
print('snapshots :', SN)
print('skill sha :', hashlib.sha256(SKILL.read_bytes()).hexdigest()[:16])
print('returns enclosing:', b'enclosing' in SKILL.read_bytes())
print('returns outline  :', b'outline' in SKILL.read_bytes())
print()
HUNK = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
WORK = pathlib.Path('/kaggle/temp/_bench')


def gold_from_patch(patch):
    """Old-side line numbers the edit touches: removals, and insertion points."""
    files, current, lineno = {}, None, 0
    for line in (patch or '').splitlines():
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
            files[current].add(lineno)     # an insertion lands at this old-side line
        elif line.startswith('-'):
            files[current].add(lineno)     # a removal targets this old-side line
            lineno += 1
        else:
            lineno += 1                    # context advances the old side only
    return {k: v for k, v in files.items() if v}


def find_repo(root):
    """The directory holding the most top-level .py files."""
    best, score = root, -1
    for path in [root] + [p for p in root.rglob('*') if p.is_dir()]:
        if '.git' in path.parts:
            continue
        count = len(list(path.glob('*.py')))
        if count > score:
            best, score = path, count
    return best


def rng(item):
    text = item.get('lines') or ''
    if '-' not in text:
        return None
    a, _, b = text.partition('-')
    try:
        return int(a), int(b)
    except ValueError:
        return None


tasks = [json.loads(l) for l in TASKS.read_text(encoding='utf-8').splitlines()
         if l.strip()]
print('tasks:', len(tasks))
rows = []
for index, task in enumerate(tasks, 1):
    tid = task['instance_id']
    tgz = SN / (tid + '.tgz')
    if not tgz.is_file():
        continue
    gold = gold_from_patch(task.get('patch'))
    if not gold:
        continue
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tgz) as handle:
        handle.extractall(WORK, filter='data')
    root = find_repo(WORK)
    probe = subprocess.run([sys.executable, str(SKILL), task['problem_statement'],
                            '--root', str(root), '--top', '10'],
                           capture_output=True, text=True)
    try:
        payload = json.loads(probe.stdout)
    except Exception:
        payload = {'error': (probe.stderr or '')[-160:]}
    shutil.rmtree(WORK, ignore_errors=True)
    if 'error' in payload or not payload.get('candidates'):
        rows.append({'task': tid, 'error': payload.get('error', 'no candidates')})
        continue
    paths = [c.get('path') for c in payload['candidates']]
    wanted = set()
    for values in gold.values():
        wanted |= values
    covered = False
    outline_ok = False
    for cand in payload['candidates']:
        span = rng(cand)
        if span and cand.get('path') in gold:
            if gold[cand['path']] <= set(range(span[0], span[1] + 1)):
                covered = True
        for enc in cand.get('enclosing') or []:
            span = rng(enc)
            if span and cand.get('path') in gold:
                if gold[cand['path']] <= set(range(span[0], span[1] + 1)):
                    covered = True
        for entry in cand.get('outline') or []:
            head = entry.split(' ', 1)[0]
            if '-' not in head:
                continue
            a, _, b = head.partition('-')
            try:
                a, b = int(a), int(b)
            except ValueError:
                continue
            if cand.get('path') in gold and a - 3 <= min(gold[cand['path']]) <= b + 3:
                outline_ok = True
    rows.append({
        'task': tid,
        'rank': next((i + 1 for i, p in enumerate(paths) if p in gold), None),
        'covered': covered,
        'outline_ok': outline_ok,
    })
    if index % 20 == 0:
        print('  ...', index, 'of', len(tasks), flush=True)

graded = [r for r in rows if 'error' not in r]
n = max(1, len(graded))
print()
print('graded %d   errors %d' % (len(graded), len(rows) - len(graded)))
for k in (1, 5, 10):
    hit = sum(1 for r in graded if r.get('rank') and r['rank'] <= k)
    print('  file hit@%-2d : %3d/%d = %5.1f%%' % (k, hit, len(graded), 100.0 * hit / n))
cov = sum(1 for r in graded if r.get('covered'))
ol = sum(1 for r in graded if r.get('outline_ok'))
reach = sum(1 for r in graded if r.get('covered') or r.get('outline_ok'))
sc = 100.0 * cov / n
print('  SOURCE covers gold lines : %3d/%d = %5.1f%%' % (cov, len(graded), sc))
op = 100.0 * ol / n
print('  OUTLINE points at gold   : %3d/%d = %5.1f%%' % (ol, len(graded), op))
rp = 100.0 * reach / n
print('  REACHABLE                : %3d/%d = %5.1f%%' % (reach, len(graded), rp))
print()
print('REACHABLE is the ceiling on any edit prompt. A task that is not reachable here')
print('cannot be fixed by prompting the model, and must not be blamed on the model.')
OUT = pathlib.Path('/kaggle/working/bench_localizer.json')
OUT.write_text(json.dumps(rows), encoding='utf-8')
print('saved /kaggle/working/bench_localizer.json')
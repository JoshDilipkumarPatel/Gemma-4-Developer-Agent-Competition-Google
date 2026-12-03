# Cell T3 - THE FIX for T1/T2: put the SOURCE CODE in the training prompt.
#
# WHY T1 AND T2 HAD NO LOSS SLOPE - it was never the learning rate.
#
#   T2 prompt :  "Issue:\n" + issue + "\n\nWrite the fix."
#   T2 target :  a unified diff hunk with exact code lines
#
# The model was asked to write a diff for a file it had NEVER SEEN. It cannot know which
# lines are the OLD ones, so the only learnable thing is the FORMAT. A flat loss is the
# is the correct outcome for an underdetermined target - and lr 2e-4 with feed-forward
# projections cannot fix an underdetermined target.
#
# WHAT THIS CELL DOES
#
# For every task it cuts the REAL code the gold patch touches out of the competition's
# snapshot, and builds a record of exactly the shape the agent sees at inference:
#
#   input   the issue  +  the source of the hunk being changed
#   output  OLD: <the lines to replace>  /  NEW: <the replacement>
#
# That is the interface the runtime gives the edit stage: the skill hands over SOURCE,
# and edit_file takes old_string -> new_string. The mapping is now determined: given
# code and THIS issue, make THIS change.
#
# Writes /kaggle/working/train_records.jsonl, prints coverage, then one real prompt.
# prompts so you can read them and see the code in there.
#
# CPU ONLY. No GPU. No model. Run it before any training.
import json
import pathlib
import re
import tarfile

HUNK = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')
PAD = 12          # context lines either side of the hunk
MAX_CONTEXT = 6000
MAX_ANSWER = 2000

ROOTS = [
    pathlib.Path('/kaggle/input/competitions/gemma-4-developer-agent'),
    pathlib.Path('/kaggle/input/gemma-4-developer-agent'),
    pathlib.Path('/kaggle/input/gemma-4-developer-agent-competition'),
]
ROOT = next((p for p in ROOTS if (p / 'tasks.jsonl').is_file()), None)
if ROOT is None:
    for candidate in pathlib.Path('/kaggle/input').rglob('tasks.jsonl'):
        ROOT = candidate.parent
        break
if ROOT is None:
    raise SystemExit('tasks.jsonl not found under /kaggle/input')

OUT = pathlib.Path('/kaggle/working')
print('dataset   :', ROOT)
print('snapshots :', (ROOT / 'snapshots').is_dir())

TASKS = [json.loads(l) for l in
         (ROOT / 'tasks.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
print('tasks     :', len(TASKS))


def parse(patch):
    """First hunk only: (file, new_start, new_count, old_lines, new_lines)."""
    lines = (patch or '').splitlines()
    file = None
    for line in lines:
        if line.startswith('+++ b/'):
            file = line[6:].strip()
            break
    if not file:
        return None
    for i, line in enumerate(lines):
        match = HUNK.match(line)
        if not match:
            continue
        start = int(match.group(3))
        count = int(match.group(4) or 1)
        old, new = [], []
        for row in lines[i + 1:]:
            if row.startswith('@@') or row.startswith('diff --git'):
                break
            if row.startswith('-'):
                old.append(row[1:])
            elif row.startswith('+'):
                new.append(row[1:])
        return file, start, count, old, new
    return None


def read_from_snapshot(tgz, relpath):
    """Pull one file out of the task's snapshot without extracting the whole archive."""
    if not tgz.is_file():
        return None
    try:
        with tarfile.open(tgz, 'r:*') as tar:
            members = [m for m in tar.getmembers()
                       if m.isfile() and m.name.endswith(relpath)]
            if not members:
                return None
            # shortest path = the shallowest prefix, which is the repo root
            member = min(members, key=lambda m: len(m.name))
            handle = tar.extractfile(member)
            if handle is None:
                return None
            return handle.read().decode('utf-8', errors='ignore')
    except Exception:
        return None


def read_from_dir(root, relpath):
    path = root / relpath
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return None


records, inserted, missing, nohunk = [], 0, 0, 0
for task in TASKS:
    parsed = parse(task.get('patch'))
    if not parsed:
        nohunk += 1
        continue
    file, start, count, old, new = parsed
    if not new:
        missing += 1
        continue
    if not old:
        # a pure INSERTION has no old_string to hand edit_file. Skip it here; it needs a
        # different answer shape (an anchor line plus the inserted block).
        inserted += 1
        continue
    tgz = ROOT / 'snapshots' / (task['instance_id'] + '.tgz')
    source = read_from_snapshot(tgz, file)
    if source is None:
        source = read_from_dir(pathlib.Path('data/repos') / task['instance_id'], file)
    if source is None:
        missing += 1
        continue
    lines = source.splitlines()
    lo = max(0, start - 1 - PAD)
    hi = min(len(lines), start - 1 + count + PAD)
    context = '\n'.join('%5d| %s' % (n + 1, lines[n])
                         for n in range(lo, hi))[:MAX_CONTEXT]
    if not context.strip():
        missing += 1
        continue
    records.append({
        'instance_id': task['instance_id'],
        'repo': task.get('repo', ''),
        'issue': (task.get('problem_statement') or '')[:2500],
        'file': file,
        'source': context,
        'old': '\n'.join(old),
        'new': '\n'.join(new),
        'answer': ('OLD:\n' + '\n'.join(old) +
                   '\nNEW:\n' + '\n'.join(new))[:MAX_ANSWER],
    })

print()
print('=' * 78)
print('COVERAGE')
print('=' * 78)
print('  tasks                         :', len(TASKS))
print('  usable REPLACE records        :', len(records))
print('  pure insertions (skipped)     :', inserted)
print('  no snapshot / not found       :', missing)
print('  no usable hunk                :', nohunk)
share = 100.0 * len(records) / max(1, len(TASKS))
print('  => usable share               : %.1f%%' % share)

with open(OUT / 'train_records.jsonl', 'w', encoding='utf-8') as handle:
    for row in records:
        handle.write(json.dumps(row) + '\n')
print()
print('wrote', OUT / 'train_records.jsonl')

def build_prompt(record):
    return ('Issue:\n' + record['issue'] +
            '\n\nFile: ' + record['file'] +
            '\n\nCurrent source around the defect:\n' + record['source'] +
            '\n\nReplace the exact lines that are wrong.')

print()
print('=' * 78)
print('WHAT THE MODEL NOW SEES - first record, verbatim')
print('=' * 78)
first = records[0]
print('--- PROMPT ---')
print(build_prompt(first)[:2200])
print('--- ANSWER ---')
print(first['answer'][:600])

print()
print('=' * 78)
print('SANITY: how many records actually carry the OLD text inside the source?')
print('=' * 78)
hits = sum(1 for r in records if r['old'].split(chr(10))[0].strip() and
           r['old'].split(chr(10))[0].strip() in r['source'])
pct = 100.0 * hits / max(1, len(records))
print('  %d of %d  (%.0f%%)' % (hits, len(records), pct))
print()
print('RESULT: if that number is high the target is determined and training can learn.')
print('Next: retrain with prompt = build_prompt(record) and answer = record["answer"].')
print('      The SYSTEM line becomes:')
print('      "Reply with OLD: and NEW: blocks only. No prose."')

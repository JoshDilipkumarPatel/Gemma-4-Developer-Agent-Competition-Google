# Cell 84 - read a SMALL batch against the recorded run-C baseline
#
# GPU quota is the binding resource. A 20-task panel costs roughly three times a
# 3-task batch, and the server bring-up (~20 min) is paid either way - so the
# efficient shape is ONE session, server up ONCE, then several small batches.
#
# A small batch is only readable if you know what each task did before. That is what
# this cell carries: the per-task outcome of run C (the shipped skill, 20 tasks).
# So a 3-task batch is not a 3-sample guess - it is a direct A/B on known tasks.
#
# Recommended batches
#   3-task clock batch   rich_3470, rich_3782, rich_3882
#        two died WITH rank-1 gold (pure clock cases) + one resolved control
#   5-task follow-up     rich_3521, rich_4079, rich_2725, requests_7427, requests_7328
#        two edit failures, two resolved, one death
# Both fit in one session together, and still cost less than the old 20-task run.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
PANEL = ROOT / 'panel_last.json'

# task -> (gold_rank the retriever gave, exit code) at run C
BASELINE = {
    'fastapi_14349': (3, -1), 'fastapi_14356': (2, -1),
    'fastapi_14361': (1, 2), 'fastapi_14430': (2, -1),
    'fastapi_14458': (1, -1), 'fastapi_14479': (1, 1),
    'fastapi_14873': (2, -1), 'fastapi_15023': (3, -1),
    'fastapi_15588': (1, 2), 'fastapi_9425': (6, 1),
    'requests_7205': (1, 1), 'requests_7328': (1, -1),
    'requests_7427': (2, 0), 'requests_7502': (1, 1),
    'rich_2725': (2, 0), 'rich_3470': (1, -1),
    'rich_3521': (1, 1), 'rich_3782': (1, -1),
    'rich_3882': (1, 0), 'rich_4079': (2, 1),
}
ANSWER = {0: 'RESOLVED', 1: 'test failed', 2: 'collection error', -1: 'budget death'}

# Tasks where an EMPTY patch also resolves (forum topic 747248, aefinityaiinc). A
# 'resolved' result on one of these does not tell a fix apart from no change, so it
# is not evidence the agent did anything. requests_7427 was briefly one of our wins.
EMPTY_PATCH_RESOLVES = {'requests_7309', 'requests_7315', 'requests_7427', 'rich_3468'}

# fastapi cannot resolve in the local kit: typing_inspection is missing in Docker, and
# inline_snapshot / dirty_equals in the notebook image. Forum 744370 and 747248, plus
# the hosts' own confirmation that the TEST set validates 100% with a gold patch.
LOCALLY_UNWINNABLE_REPOS = {'fastapi'}

if not PANEL.is_file():
    raise SystemExit('no panel_last.json - run Cell 67 first')
raw = json.loads(PANEL.read_text(encoding='utf-8'))
rows = raw.get('rows', []) if isinstance(raw, dict) else raw
budget = raw.get('budget', {}) if isinstance(raw, dict) else {}
if not rows:
    raise SystemExit('panel_last.json has no rows')
print('batch of %d  |  budget %s' % (len(rows), budget or 'unlogged'))
print()
header = ('%-16s %6s %8s %8s %-12s %s'
          % ('task', 'gold', 'run C', 'now', 'verdict', 'change'))
print(header)
print('-' * len(header))
flips = []
same = []
new = []
for row in sorted(rows, key=lambda r: str(r.get('task', '?'))):
    task = str(row.get('task', '?'))
    now_exit = row.get('exit')
    base = BASELINE.get(task)
    if base is None:
        new.append(task)
        mark = 'no baseline'
        gold = '- '
        base_exit = '-'
    else:
        gold = str(base[0])
        base_exit = str(base[1])
        if base[1] == now_exit:
            same.append(task)
            mark = 'same'
        else:
            flips.append((task, base[1], now_exit))
            mark = 'CHANGED'
    print('%-16s %6s %8s %8s %-12s %s'
          % (task, gold, base_exit, now_exit,
             ANSWER.get(now_exit, '?'), mark))

print()
print('=' * 70)
resolved = sum(1 for r in rows if r.get('resolved'))
deaths = sum(1 for r in rows if r.get('exit') == -1)
patched = sum(1 for r in rows if (r.get('patch_chars') or 0) > 0)
print('this batch : %d tasks  resolved %d  deaths %d  patches %d'
      % (len(rows), resolved, deaths, patched))
if flips:
    print()
    print('CHANGED vs run C:')
    for task, before, after in flips:
        print('  %-16s %s -> %s   (%s -> %s)'
              % (task, before, after, ANSWER.get(before, '?'),
                 ANSWER.get(after, '?')))
    gained = sum(1 for _, b, a in flips if a == 0 and b != 0)
    lost = sum(1 for _, b, a in flips if b == 0 and a != 0)
    print()
    print('  gained %d   lost %d   net %+d' % (gained, lost, gained - lost))
else:
    print('no task changed outcome - the change did nothing on this batch')
if new:
    print()
    print('no baseline for:', new, '(these add no A/B signal)')
suspect = [str(r.get('task')) for r in rows if str(r.get('task')) in EMPTY_PATCH_RESOLVES]
if suspect:
    print()
    print('NOT EVIDENCE - an EMPTY patch also resolves these:', suspect)
dead_repo = [str(r.get('task')) for r in rows
             if str(r.get('task')).split('_')[0] in LOCALLY_UNWINNABLE_REPOS]
if dead_repo:
    print()
    print('LOCALLY UNWINNABLE - missing test deps, not the agent:', dead_repo)
    print('  Run Cell 98 to see exactly which import fails.')
print()
print('HOW TO READ IT')
print('  A clock fix should flip the rank-1-gold DEATHS (rich_3470, rich_3782)')
print('  and must NOT break the resolved controls (rich_3882, rich_2725, 7427).')
print('  If deaths fall but a control flips, the budget was load-bearing: try 2048.')
print('=' * 70)
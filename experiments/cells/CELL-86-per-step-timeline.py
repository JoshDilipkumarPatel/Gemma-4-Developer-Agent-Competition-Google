# Cell 86 - per-step timeline: WHERE do the calls go?
#
# The clock lever worked - 10.3 s/call instead of 27.1 - and the deaths did NOT move:
#   rich_3470  exit -1  calls 30/30  duration 272.3s  patch_chars 0   gold rank 1
#   rich_3782  exit -1  calls 22/30  duration 272.6s  patch_chars 0   gold rank 1
#   rich_3882  exit  0  calls 12/30  duration 157.2s  patch_chars 503 gold rank 1
#
# rich_3470 exhausted the CALL CAP; rich_3782 exhausted the TIME. Both had the right
# file ranked first and neither submitted a patch. So the binding constraint is neither
# retrieval nor seconds-per-call - it is what the agent DOES with its calls.
#
# This cell prints every step of every task in panel_last.json, in order, with the gap
# since the previous step. That gap is the model's own latency for that call.
#
# Read it for: a repeated tool, a long gap, or submit_patch never being reached.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
PANEL = ROOT / 'panel_last.json'
SHOW_ARGS = 60

if not PANEL.is_file():
    raise SystemExit('no panel_last.json - run Cell 67 first')
raw = json.loads(PANEL.read_text(encoding='utf-8'))
rows = raw.get('rows', []) if isinstance(raw, dict) else raw
wanted = [str(r.get('task')) for r in rows]
print('tasks in the last panel:', wanted)


def load(task):
    """The NEWEST trace for this task.

    Sorted by mtime: results_* directories accumulate across runs,
    and the first match can silently be an older run than panel_last.json.
    """
    found = sorted(ROOT.glob('results_*/traces/trace_%s.json' % task),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for path in found:
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            continue
    return None


def steps_of(trace):
    """Every tool call in order, with the timestamp and the call's own latency."""
    out = []
    for step in trace.get('steps', []):
        calls = step.get('tool_calls') or []
        if not calls:
            continue
        for call in calls:
            extra = call.get('extra') or {}
            args = call.get('arguments') or {}
            out.append({
                'tool': call.get('function_name') or '?',
                't': extra.get('timestamp_s'),
                'elapsed': extra.get('elapsed_s'),
                'args': json.dumps(args)[:SHOW_ARGS],
            })
    return out


summary = []
for task in wanted:
    trace = load(task)
    if trace is None:
        print()
        print('  %s: no trace' % task)
        continue
    seq = steps_of(trace)
    row = next((r for r in rows if str(r.get('task')) == task), {})
    total = row.get('duration_s') or 0
    patch = row.get('patch_chars') or 0
    seen = [s['tool'] for s in seq]
    print()
    print('=' * 78)
    print('%s   exit %s   calls %s   %.1fs   patch %d chars'
          % (task, row.get('exit'), len(seq), total, patch))
    print('=' * 78)
    prev = 0.0
    for i, s in enumerate(seq, 1):
        t = s['t'] if isinstance(s['t'], (int, float)) else None
        gap = (t - prev) if t is not None else None
        stamp = '%7.1fs' % t if t is not None else '       ?'
        gap_s = '%5.1fs' % gap if gap is not None else '     '
        print('  %2d %s  +%s  %-18s %s'
              % (i, stamp, gap_s, s['tool'], s['args']))
        if t is not None:
            prev = t
    if 'submit_patch' not in seen:
        if patch:
            print('  --> submit_patch was NEVER CALLED, but the tree was dirty:')
            print('      the harness grades an uncommitted patch anyway (%d).' % patch)
        else:
            print('  --> submit_patch was NEVER CALLED, and no patch exists.')
    counts = {}
    for tool in seen:
        counts[tool] = counts.get(tool, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: -kv[1])
    print('  tools:', ', '.join('%s x%d' % (k, v) for k, v in ranked))
    summary.append((task, row.get('exit'), len(seq), total, patch,
                    counts.get('submit_patch', 0)))

print()
print('=' * 78)
print('SUMMARY')
print('=' * 78)
print('  %-16s %6s %6s %9s %9s %10s'
      % ('task', 'exit', 'calls', 'seconds', 'patch', 'submit_patch'))
for task, exit_code, calls, total, patch, submits in summary:
    print('  %-16s %6s %6s %9.1f %9d %10d'
          % (task, exit_code, calls, total, patch, submits))
print()
print('HOW TO READ IT')
print('  gap = the model latency for that call, measured from the previous call')
print('  a big gap on run_command  -> a test run is eating the budget')
print('  many read_file in a row   -> the agent is searching instead of editing')
print('  submit_patch 0            -> everything before it was wasted effort')
print('=' * 78)
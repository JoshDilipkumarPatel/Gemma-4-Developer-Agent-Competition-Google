# Cell 97 - UPCOMING: test the compaction theory against the real traces
#
# HARNESS_README 7.2 says the context window is 32,768 tokens and ADK compacts when it
# passes 14,336, keeping only the last 5 events. A read_file returns up to 10,000
# CHARACTERS. So paging a 2,666-line module both burns the call budget AND blows the
#  # window - and once compaction fires, the agent's own earlier findings are EVICTED,
# so it
# reads the same ranges again.
#
#  # That is the theory. The traces can test it. rich_3470 read rich/console.py at lines
# 830,
# 885, 2025 and 798 TWICE EACH, which is the signature of exactly this.
#
#  # This cell sums the observation size of every step in every trace, estimates tokens
# at the
# usual 4 characters per token, and reports whether each task crossed the compaction
# threshold or the window.
#
#  # If the failing tasks are the ones that blew the window, the diagnosis is confirmed
# and the
#  # architecture - skill returns source, edit has no reader - is the correct response
# to it.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
COMPACT_AT = 14_336
WINDOW = 32_768
CHARS_PER_TOKEN = 4.0


def size_of(value):
    """Characters in any observation shape ATIF uses."""
    if value is None:
        return 0
    if isinstance(value, str):
        return len(value)
    if isinstance(value, dict):
        return sum(size_of(v) for v in value.values())
    if isinstance(value, list):
        return sum(size_of(v) for v in value)
    return len(str(value))


traces = sorted(ROOT.glob('results_*/traces/trace_*.json'),
                key=lambda p: p.stat().st_mtime, reverse=True)
seen, rows = set(), []
for path in traces:
    task = path.stem.replace('trace_', '')
    if task in seen:
        continue
    seen.add(task)
    try:
        trace = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        continue
    steps = trace.get('steps', [])
    observations = 0
    tool_calls = 0
    from_read_file = 0
    largest = 0
    for step in steps:
        calls = step.get('tool_calls') or []
        tool_calls += len(calls)
        for call in calls:
            if call.get('function_name') == 'read_file':
                from_read_file += 1
        length = size_of(step.get('observation'))
        observations += length
        largest = max(largest, length)
    tokens = observations / CHARS_PER_TOKEN
    rows.append({
        'task': task,
        'calls': tool_calls,
        'reads': from_read_file,
        'obs_chars': observations,
        'largest': largest,
        'tokens': tokens,
    })

if not rows:
    raise SystemExit('no traces under results_*/traces - run a panel first')

print('tasks:', len(rows), '| compaction at', COMPACT_AT, '| window', WINDOW)
print()
print('%-18s %6s %6s %10s %10s %8s %s'
      % ('task', 'calls', 'reads', 'obs chars', 'est tokens', 'largest', 'verdict'))
print('-' * 84)
blown = compacted = 0
for r in sorted(rows, key=lambda x: -x['tokens']):
    if r['tokens'] >= WINDOW:
        verdict = 'WINDOW BLOWN'
        blown += 1
    elif r['tokens'] >= COMPACT_AT:
        verdict = 'compaction fired'
        compacted += 1
    else:
        verdict = 'ok'
    print('%-18s %6d %6d %10d %10.0f %8d %s'
          % (r['task'], r['calls'], r['reads'], r['obs_chars'], r['tokens'],
             r['largest'], verdict))

print()
print('=' * 74)
print('tasks past the compaction threshold : %d/%d' % (compacted + blown, len(rows)))
print('tasks past the full window          : %d/%d' % (blown, len(rows)))
print()
heaviest = max(rows, key=lambda r: r['reads'])
print('most read_file calls: %s with %d' % (heaviest['task'], heaviest['reads']))
print()
print('HOW TO READ IT')
print('  est tokens = total observation chars / 4 - an estimate, not a count.')
print('  A task past 14,336 has had its early context compacted away.')
print('  If the DEAD tasks are the heavy ones, the loops were context thrashing and')
print('  the fix is to stop paging files - which the v6 skill and edit stage do.')
print('  If the dead tasks are LIGHT, the diagnosis is wrong - something else binds.')
print('=' * 74)
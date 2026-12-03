# Cell 79 - did the skill fire, and WHERE did it rank the gold file?
#
# Run straight after the panel (Cell 67). Two questions, one table:
#   1. did run_skill_script return candidates? (the binary gate)
#   2. at what rank did it place the file that actually needed editing?
#
# It parses the ATIF trace schema directly -
#   step['tool_calls'][i]['function_name'] == 'run_skill_script'
#   step['observation']['content'] -> JSON with stdout / stderr / status
# - and does NOT grep the raw text, because the trace TRUNCATES long observations.
# That truncation is what made the old scorecard print 'skill returned candidates: 0'
# while the skill was returning candidates perfectly well.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
DATA = Path('/kaggle/input/competitions/gemma-4-developer-agent')
traces = sorted(ROOT.glob('results_*/traces/trace_*.json'))
print('traces:', len(traces))
if not traces:
    raise SystemExit('no traces - run Cell 67 first')


def gold_files(patch):
    """Paths the gold patch touches. Deliberately escape-free."""
    out = []
    for line in (patch or '').splitlines():
        for prefix in ('--- a/', '+++ b/'):
            if line.startswith(prefix):
                name = line[len(prefix):].strip()
                if name.endswith('.py') and name != '/dev/null':
                    if name not in out:
                        out.append(name)
                break
    return out


NOISE = ('nvidia_cutlass_dsl', 'Error processing line 1',
         'Remainder of file ignored', 'No module named')


def strip_noise(text):
    """Drop the nvidia-cutlass-dsl .pth chatter that every interpreter start emits.

    Without this a clean run looks like a failure: stderr is non-empty even when the
    skill worked, which is exactly how Cell 79 first mislabelled 8 healthy tasks.
    """
    keep = [l for l in (text or '').splitlines()
            if not any(n in l for n in NOISE)]
    return chr(10).join(keep).strip()


def skill_calls(trace):
    """Every run_skill_script observation in one trace, parsed."""
    found = []
    for step in trace.get('steps', []):
        for call in (step.get('tool_calls') or []):
            if call.get('function_name') != 'run_skill_script':
                continue
            observation = step.get('observation') or {}
            if isinstance(observation, dict):
                content = observation.get('content')
            else:
                content = observation
            payload = None
            if isinstance(content, str):
                try:
                    payload = json.loads(content)
                except Exception:
                    payload = None
            elif isinstance(content, dict):
                payload = content
            found.append((call.get('extra') or {}, payload or {}))
    return found


# gold files and panel outcomes, when the panel has already run
gold_by_task = {}
tasks_path = DATA / 'tasks.jsonl'
if tasks_path.is_file():
    for line in tasks_path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        task = json.loads(line)
        gold_by_task[task['instance_id']] = gold_files(task.get('patch'))
panel_by_task = {}
panel_path = ROOT / 'panel_last.json'
if panel_path.is_file():
    raw = json.loads(panel_path.read_text(encoding='utf-8'))
    rows_in = raw.get('rows', []) if isinstance(raw, dict) else raw
    panel_by_task = {str(r.get('task')): r for r in rows_in}

records = []
for path in traces:
    try:
        trace = json.loads(path.read_text(encoding='utf-8'))
    except Exception as error:
        print('  unreadable:', path.name, error)
        continue
    task = path.stem.replace('trace_', '')
    calls = skill_calls(trace)
    best = None
    for extra, payload in calls:
        stdout = payload.get('stdout') or ''
        stderr = payload.get('stderr') or ''
        paths_out = []
        if 'query' in stdout:
            try:
                parsed = json.loads(stdout)
                paths_out = [(c or {}).get('path', '')
                             for c in (parsed.get('candidates') or [])]
            except Exception:
                paths_out = []
        if best is None or len(paths_out) > len(best['paths']):
            best = {'paths': paths_out, 'stdout': len(stdout),
                    'elapsed': extra.get('elapsed_s'),
                    'stderr': strip_noise(stderr)}
    if best is None:
        records.append({'task': task, 'calls': 0, 'cands': 0, 'rank': None,
                        'first': '', 'verdict': 'NEVER CALLED', 'error': ''})
        continue
    gold = gold_by_task.get(task) or []
    rank = None
    for position, candidate in enumerate(best['paths'], 1):
        if candidate in gold:
            rank = position
            break
    if best['paths']:
        verdict = 'FIRED'
    elif best['stderr']:
        verdict = 'FAILED'          # a real error survived the noise filter
    elif best['stdout']:
        verdict = 'no-candidates'   # it ran and printed, just nothing usable
    else:
        verdict = 'NO OUTPUT'       # ran, printed nothing, no error: did it execute?
    records.append({'task': task, 'calls': len(calls), 'cands': len(best['paths']),
                    'rank': rank, 'first': best['paths'][0] if best['paths'] else '',
                    'verdict': verdict, 'error': best['stderr'][:90],
                    'elapsed': best['elapsed']})

print()
header = ('%-16s %5s %5s %6s %9s %-24s %s'
          % ('task', 'skill', 'cand', 'gold', 'panel',
             'first candidate', 'verdict'))
print(header)
print('-' * len(header))
print('  panel = exit/R when resolved, exit/- when not')
for r in sorted(records, key=lambda x: (x['verdict'], x['task'])):
    panel = panel_by_task.get(r['task'], {})
    outcome = ''
    if panel:
        outcome = '%s/%s' % (panel.get('exit'),
                             'R' if panel.get('resolved') else '-')
    rank = 'n/a' if r['rank'] is None else str(r['rank'])
    note = r['first'] or r['error']
    print('%-16s %5s %5s %6s %9s %-24s %s'
          % (r['task'], r['calls'], r['cands'], rank, outcome,
             note[:24], r['verdict']))

fired = [r for r in records if r['verdict'] == 'FIRED']
ranked = [r for r in fired if r['rank']]
print()
print('fired %d/%d   gold in the candidate list %d/%d'
      % (len(fired), len(records), len(ranked), len(fired)))
if ranked:
    top1 = sum(1 for r in ranked if r['rank'] == 1)
    top5 = sum(1 for r in ranked if r['rank'] <= 5)
    print('  gold at rank 1 : %d/%d = %.0f%%'
          % (top1, len(ranked), 100.0 * top1 / len(ranked)))
    print('  gold at rank<=5: %d/%d = %.0f%%'
          % (top5, len(ranked), 100.0 * top5 / len(ranked)))
print()
print('=' * 72)
if not fired:
    print('VERDICT: the skill did NOT return candidates.')
    if any(r['verdict'] == 'NO OUTPUT' for r in records):
        print('  NO OUTPUT on some tasks: the call produced no stdout and no error.')
        print('  That is not a syntax error - run Cell 85 for the raw observation.')
    if any(r['verdict'] == 'FAILED' for r in records):
        print('  FAILED on some tasks: a real error survived the .pth noise filter.')
        print('  The first error column above is that error - send it.')
    print('  Fix: Cell 81 installs the shipped escape-free skill, or Cell 78 repairs.')
else:
    if ranked and all(r['rank'] == 1 for r in ranked):
        print('VERDICT: fired everywhere AND ranked gold first everywhere.')
    elif ranked:
        print('VERDICT: fired everywhere. Loss is SELECTION, not retrieval -')
        print('  ranking is imperfect, so the prompt must pick from the list.')
    else:
        print('VERDICT: fired everywhere but gold never listed - RETRIEVAL loss.')
    print()
    print('  Baseline with a dead retriever: deaths 8, patches 13, resolved 2.')
print('=' * 72)
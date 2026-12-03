# Cell 89 - the STAGE REPORTS: what locate actually handed to edit
#
# Cell 86 shows tool calls. It cannot show the text each stage produced, and that text
# is the interface between the stages: edit.md opens with
#     Edit the library file named in {locate_report}.
#     Read only the start_line to end_line named in {locate_report}.
# So if locate's report does not carry a usable FILE and LINES, edit has nothing to
# follow - and its remaining option is to read the file until it finds the symbol.
#
# That is the current hypothesis for rich_3470: locate finished in 3 calls, then the
# edit stage made 23 read_file calls on rich/console.py and never edited once.
#
# This cell prints every step that carries TEXT, in order, so the handoff is visible.
import json
from pathlib import Path

ROOT = Path('/kaggle/working')
SHOW = 420


def load(task):
    found = sorted(ROOT.glob('results_*/traces/trace_%s.json' % task),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    for path in found:
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except Exception:
            continue
    return None


def text_of(step):
    message = step.get('message')
    if isinstance(message, dict):
        message = message.get('content') or message.get('text') or ''
    if isinstance(message, list):
        parts = []
        for item in message:
            if isinstance(item, dict):
                parts.append(str(item.get('text') or item.get('content') or ''))
            else:
                parts.append(str(item))
        message = ' '.join(parts)
    return (message or '').strip()


tasks = sorted(p.stem.replace('trace_', '')
               for p in sorted(ROOT.glob('results_*/traces/trace_*.json'),
                              key=lambda p: p.stat().st_mtime, reverse=True))
seen = []
for task in tasks:
    if task not in seen:
        seen.append(task)
print('tasks with traces:', seen)

for task in seen:
    trace = load(task)
    if trace is None:
        continue
    steps = trace.get('steps', [])
    print()
    print('=' * 78)
    print(task)
    print('=' * 78)
    for i, step in enumerate(steps):
        calls = step.get('tool_calls') or []
        tools = [c.get('function_name') for c in calls]
        body = text_of(step)
        if not body and not tools:
            continue
        source = step.get('source') or '?'
        print()
        print('  [%02d] %-6s tools: %s' % (i, source, ', '.join(tools) or '-'))
        if body:
            for line in body[:SHOW].splitlines() or ['']:
                print('        ' + line)
            if len(body) > SHOW:
                print('        ... (%d more chars)' % (len(body) - SHOW))

print()
print('=' * 78)
print('WHAT TO LOOK FOR')
print('  the agent step right after run_skill_script is the LOCATE REPORT.')
print('  edit.md needs FILE, SYMBOL and a line RANGE from it.')
print('  if that report is empty, or names no range, edit cannot follow its own')
print('  prompt - and reads the file instead. That is the loop to kill.')
print('=' * 78)
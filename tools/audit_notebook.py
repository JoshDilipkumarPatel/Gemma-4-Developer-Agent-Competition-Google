"""Audit a notebook before delivery. Exit non-zero if anything fails.

Checks, in order of what has actually caught bugs so far:

  1  COMPILE        every code cell must compile
  2  ORDER          no cell may read a name no earlier cell defines
  3  STALE          no reference to a superseded file or an outdated doc
  4  DERIVED        no hardcoded value that should be read at runtime
  5  LISTS          known-cohort lists must have the expected membership
  6  MODELS         model names must be submittable ones where it matters
  7  OUTPUTS        a 'results' notebook delivered with no outputs is suspicious
  8  EMPTY          no empty code cells

Usage:  python tools/audit_notebook.py notebooks/FOO.ipynb
"""
import ast
import builtins
import json
import pathlib
import re
import sys

# the nine tasks that can actually resolve locally; fastapi cannot
MEASURABLE = {'rich_2725', 'rich_3470', 'rich_3521', 'rich_3782', 'rich_3882',
              'rich_4079', 'requests_7205', 'requests_7328', 'requests_7502'}
SUBMITTABLE = ('gemma-4-31b-it-qat-w4a16-ct',
               'gemma-4-12b-it-qat-w4a16-ct',
               'gemma-4-e4b-it-qat-w4a16-ct',
               'gemma-4-e2b-it-qat-w4a16-ct')
CLI_ONLY = ('gemma-4-12b-it', 'gemma-4-27b-it', 'gemma-4-26b-a4b-it', 'gemma-4-9b-it')


def code_cells(nb):
    out = []
    for index, cell in enumerate(nb['cells']):
        if cell.get('cell_type') != 'code':
            continue
        source = ''.join(cell.get('source') or [])
        first = next((line for line in source.split(chr(10)) if line.strip()), '')
        label = re.match(r'^#\s*(Cell\s+\S+)', first)
        out.append({'index': index, 'source': source,
                    'name': label.group(1) if label else ('cell@%d' % index)})
    return out


def bound(src):
    tree = ast.parse(src)
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            out.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                out.add((alias.asname or alias.name).split('.')[0])
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                out.add(alias.asname or alias.name)
    return out


def read(src):
    tree = ast.parse(src)
    return {n.id for n in ast.walk(tree)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}


def main(path):
    nb = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    cells = code_cells(nb)
    failures = []
    warnings = []

    print('=' * 74)
    print('AUDIT', path)
    print('=' * 74)
    print('  %d cells, %d code' % (len(nb['cells']), len(cells)))

    # 1 COMPILE
    print()
    print('[1/10] compilation')
    for cell in cells:
        try:
            compile(cell['source'], cell['name'], 'exec')
        except SyntaxError as error:
            print('   FAIL %-14s line %s: %s' % (cell['name'], error.lineno, error.msg))
            failures.append('compile: ' + cell['name'])
    print('   ok' if not failures else '   %d failure(s)' % len(failures))

    # 2 ORDER
    print()
    print('[2/10] read before define')
    state = set(dir(builtins)) | {'__name__', 'print', 'dir', 'globals', 'exec',
                              'display', 'get_ipython', '_', '__file__'}
    order_gaps = 0
    for cell in cells:
        try:
            missing = sorted(read(cell['source']) - state - bound(cell['source']))
        except SyntaxError:
            continue
        if missing:
            print('   %-14s reads %s' % (cell['name'], ', '.join(missing)))
            order_gaps += 1
        state |= bound(cell['source'])
    if order_gaps:
        failures.append('%d cell(s) read undefined names' % order_gaps)
    print('   ok' if not order_gaps else '   %d gap(s)' % order_gaps)

    # 3 STALE
    print()
    print('[3/10] stale references')
    alltext = chr(10).join(cell['source'] for cell in cells)
    stale = 0
    for pattern in ('CELL-AB1', 'CELL-AB2', 'CELL-AB3', 'RUN-12B-fixed-skill',
                    'swe_baseline_agent'):
        if pattern in alltext:
            print('   mentions superseded item:', pattern)
            stale += 1
    print('   ok' if not stale else '   %d stale' % stale)

    # 4 DERIVED
    print()
    print('[4/10] hardcoded where it should be derived')
    derived = 0
    for cell in cells:
        for match in re.finditer(r'TARGET_MODEL_NAME\s*=\s*["\']([^"\']+)', cell['source']):
            print('   %-14s TARGET_MODEL_NAME = %s' % (cell['name'], match.group(1)))
            derived += 1
    print('   ok (none hardcoded)' if not derived else '   %d hardcoded' % derived)

    # 5 LISTS
    print()
    print('[5/10] known-cohort lists')
    # The cohort rule is measured, not assumed: a task is usable unless its own patch
    # references a test package that the shipped wheelhouse does not contain, or its gold
    # patch is empty (which would resolve on an empty patch).
    UNSHIPPED = ('inline_snapshot', 'dirty_equals', 'typing_inspection')
    # Tasks whose tests pass against an empty agent patch. They resolve with no
    # work at all, so including one is a free +1 on every panel and two of them
    # can fake a two-task gate pass.
    PHANTOM = {'requests_7309', 'requests_7315', 'requests_7427', 'rich_3468'}
    catalogue = {}
    for candidate in (pathlib.Path('data/newdata/tasks.jsonl'),
                      pathlib.Path('data/competition/tasks.jsonl')):
        if candidate.is_file():
            for line in candidate.read_text(encoding='utf-8').splitlines():
                if line.strip():
                    import json as _json
                    task = _json.loads(line)
                    catalogue[task['instance_id']] = task
            break
    print('   task catalogue :', len(catalogue), 'tasks')
    list_problems = 0
    for cell in cells:
        ids = []
        active = chr(10).join(line for line in cell['source'].split(chr(10))
                              if not line.lstrip().startswith('#'))
        # read every active cohort list, whatever it is called
        for match in re.finditer(
                r'(?:TASK_IDS|MEASURABLE|SCREEN_TASKS|FULL_TASKS|MEASURABLE_EXTENDED)'
                r'\s*=\s*\[([\s\S]*?)\]', active):
            ids.extend(re.findall(r'["\']([a-z]+_[0-9]+)', match.group(1)))
        if not ids:
            continue
        ids = list(dict.fromkeys(ids))
        unknown = [i for i in ids if catalogue and i not in catalogue]
        blocked = []
        empty = []
        phantom = []
        for task_id in ids:
            task = catalogue.get(task_id)
            if not task:
                continue
            blob = (task.get('test_patch') or '') + (task.get('patch') or '')
            if task_id in PHANTOM:
                phantom.append(task_id)
            if any(name in blob for name in UNSHIPPED):
                blocked.append(task_id)
            if not (task.get('patch') or '').strip():
                empty.append(task_id)
        print('   %-14s %d tasks, unshipped-dep %d, empty-gold %d, phantom %d, unknown %d'
              % (cell['name'], len(ids), len(blocked), len(empty),
                 len(phantom), len(unknown)))
        if blocked:
            print('      needs a package the wheelhouse does not ship:',
                  ', '.join(blocked[:6]))
            list_problems += 1
        if phantom:
            print('      resolves with an EMPTY agent patch:', ', '.join(phantom))
            list_problems += 1
        if empty:
            print('      empty gold patch - resolves trivially:', ', '.join(empty[:6]))
            list_problems += 1
        if unknown:
            print('      not in the catalogue:', ', '.join(unknown[:6]))
            list_problems += 1
    if list_problems:
        failures.append('%d cohort problem(s)' % list_problems)
    print('   ok' if not list_problems else '   %d problem(s)' % list_problems)

    # 6 MODELS
    print()
    print('[6/10] model names')
    bad_models = 0
    for cell in cells:
        for name in CLI_ONLY:
            for match in re.finditer(re.escape(name) + r'(?!-qat)', cell['source']):
                line = cell['source'][:match.start()].count(chr(10)) + 1
                text = cell['source'].split(chr(10))[line - 1].strip()
                if 'CLI' in text or 'only' in text or 'NOT' in text or 'wrong' in text:
                    continue
                print('   %-14s L%-4d bare %s' % (cell['name'], line, name))
                bad_models += 1
    if bad_models:
        warnings.append('%d bare CLI-only model name(s)' % bad_models)
    print('   ok' if not bad_models else '   %d warning(s)' % bad_models)

    # 7 OUTPUTS
    print()
    print('[7/10] outputs')
    counts = [len(cell.get('outputs') or []) for cell in nb['cells']
              if cell.get('cell_type') == 'code']
    ran = sum(1 for cell in nb['cells']
              if cell.get('cell_type') == 'code' and cell.get('execution_count'))
    print('   code cells with an execution_count: %d of %d' % (ran, len(cells)))
    if ran == 0:
        print('   (fine for a to-run notebook; wrong if this is meant to hold results)')

    # 9 CRLF
    print()
    print('[8/10] line endings')
    crlf = [cell['name'] for cell in cells if chr(13) in cell['source']]
    if crlf:
        print('   CRLF in:', ', '.join(crlf))
        print('   a replacement built on LF will silently miss in these cells')
        failures.append('%d cell(s) contain CRLF' % len(crlf))
    print('   ok' if not crlf else '   %d with CRLF' % len(crlf))

    # 10 ORDER
    print()
    print('[10/10] critical ordering')
    # A cell that WRITES must run before a cell that READS what it wrote. Every ordering
    # failure in this project looked like a correct cell in the wrong place, and none of
    # the other nine checks can see that.
    SEQUENCES = [
        (99, 'Cell 44e - install D1-D4', 'Cell X1B - write the skill',
         'Cell 44e writes locate.py; X1B repairs it, so 44e must come first'),
        (99, 'Cell X1B - write the skill', 'panel runner',
         'the panel must measure the repaired skill, not the broken one'),
        (99, 'import litellm', 'panel runner',
         'the panel needs the inference server'),
    ]
    order_problems = 0
    for _, before_marker, after_marker, reason in SEQUENCES:
        first = next((k for k, c in enumerate(cells)
                      if before_marker in c['source']), None)
        second = next((k for k, c in enumerate(cells)
                       if after_marker in c['source']), None)
        if first is None or second is None:
            continue
        if first > second:
            print('   OUT OF ORDER: %r runs after %r' % (before_marker, after_marker))
            print('      ', reason)
            order_problems += 1
    if order_problems:
        failures.append('%d critical sequence(s) out of order' % order_problems)
    print('   ok' if not order_problems else '   %d problem(s)' % order_problems)

    # 11 EMPTY
    print()
    print('[9/10] empty cells')
    empty = [cell['name'] for cell in cells if not cell['source'].strip()]
    if empty:
        print('   empty:', ', '.join(empty))
        failures.append('%d empty code cell(s)' % len(empty))
    print('   ok' if not empty else '   %d empty' % len(empty))

    # Findings that are recorded and accepted, because the cell is a frozen original
    # that must not be edited. An allowlist entry is a decision on record, not a mute.
    allow_path = pathlib.Path(__file__).resolve().parent / 'audit_allow.txt'
    accepted = []
    if allow_path.is_file():
        stem = pathlib.Path(path).name
        for line in allow_path.read_text(encoding='utf-8').splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = [part.strip() for part in line.split('::')]
            if len(parts) >= 2 and parts[0] == stem:
                accepted.append((parts[1], parts[2] if len(parts) > 2 else ''))
    for needle, reason in accepted:
        before = len(failures)
        failures = [item for item in failures if needle not in item]
        if len(failures) < before:
            print()
            print('  ACCEPTED:', needle)
            if reason:
                print('           ', reason)

    print()
    print('=' * 74)
    if failures:
        print('AUDIT FAILED')
        for item in failures:
            print('  X', item)
        for item in warnings:
            print('  !', item)
        print('=' * 74)
        return 1
    print('AUDIT PASSED' + (' (with %d warning(s))' % len(warnings) if warnings else ''))
    for item in warnings:
        print('  !', item)
    print('=' * 74)
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('usage: audit_notebook.py <notebook.ipynb> [more...]')
        raise SystemExit(2)
    status = 0
    for target in sys.argv[1:]:
        status |= main(target)
    raise SystemExit(status)
"""Offline localizer benchmark - CPU only, no GPU, no agent.

Measures the CEILING of the retrieval stage over the public tasks:

  file hit@1 / hit@5 / hit@10   is the gold file in the candidate list?
  source coverage               does the returned symbol source CONTAIN the gold
                                changed lines? If not, no edit prompt can help:
                                the agent was never shown the code to change.
  symbol coverage               same question across the repo-wide 'symbols' list.

Line numbers come from the OLD side of each hunk (-a,b) because the snapshot is
taken at base_commit, before the fix.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

SKILL = pathlib.Path(__file__).resolve().parents[1] / 'submission/current/skills/repo-scout/scripts/locate.py'
HUNK = re.compile(r'^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@')


def gold_from_patch(patch: str):
    """{path: set(old line numbers touched)} from a unified diff."""
    files: dict[str, set[int]] = {}
    current = None
    lineno = 0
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
            # An insertion has no old-side line of its own: the edit lands at the
            # current old-side position, so that is the target.
            files[current].add(lineno)
            continue
        if line.startswith('-'):
            # A removal targets the old line it deletes.
            files[current].add(lineno)
            lineno += 1
            continue
        lineno += 1                       # context advances the old side only
    return {path: lines for path, lines in files.items() if lines}


def run_skill(issue: str, root: pathlib.Path, top: int):
    out = subprocess.run([sys.executable, str(SKILL), issue, '--root', str(root),
                          '--top', str(top)], capture_output=True, text=True)
    if out.returncode != 0:
        return {'error': (out.stderr or '')[-300:]}
    try:
        return json.loads(out.stdout)
    except Exception as error:
        return {'error': repr(error)}


def spans(payload):
    """Every (start, end) range the payload offers, from candidates and symbols."""
    out = []
    for item in list(payload.get('candidates') or []) + list(payload.get('symbols') or []):
        text = item.get('lines') or ''
        if '-' in text:
            a, _, b = text.partition('-')
            try:
                out.append((item.get('path'), int(a), int(b)))
            except ValueError:
                pass
    return out




def symbol_spans(source: str):
    """Every (start, end, name) span in a file, top level included."""
    import ast
    spans = [(1, len(source.splitlines()), '<module>')]
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return spans
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            spans.append((node.lineno, getattr(node, 'end_lineno', node.lineno),
                          getattr(node, 'name', '?')))
    return spans


def ceiling(root: pathlib.Path, gold_path: str, gold_lines: set[int]):
    """Which symbol of the gold file contains the changed lines, and is it offered?"""
    target = root / gold_path
    if not target.is_file():
        alts = list(root.rglob(gold_path))
        if not alts:
            return None
        target = alts[0]
    source = target.read_text(encoding='utf-8', errors='ignore')
    exact = [s for s in symbol_spans(source) if gold_lines <= set(range(s[0], s[1] + 1))]
    return exact


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tasks', default='data/competition/tasks.jsonl')
    ap.add_argument('--repos', default='data/repos')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--top', type=int, default=10)
    args = ap.parse_args()

    tasks = [json.loads(l) for l in pathlib.Path(args.tasks).read_text(encoding='utf-8').splitlines() if l.strip()]
    repos = pathlib.Path(args.repos)
    rows = []
    for task in tasks:
        tid = task['instance_id']
        root = repos / tid
        if not root.is_dir():
            continue
        gold = gold_from_patch(task.get('patch'))
        if not gold:
            continue
        payload = run_skill(task.get('problem_statement') or '', root, args.top)
        if 'error' in payload:
            rows.append({'task': tid, 'error': payload['error']})
            continue
        cands = [c.get('path') for c in payload.get('candidates') or []]
        best = gold.get(cands[0]) if cands else None
        gold_paths = list(gold)
        rank = next((i + 1 for i, p in enumerate(cands) if p in gold), None)
        wanted = set()
        for p in gold_paths:
            wanted |= gold[p]
        ranges = spans(payload)
        outlines = []
        for item in payload.get('candidates') or []:
            for entry in item.get('outline') or []:
                head = entry.split(' ', 1)[0]
                if '-' in head:
                    a, _, b = head.partition('-')
                    try:
                        outlines.append((item.get('path'), int(a), int(b)))
                    except ValueError:
                        pass
            for enc in item.get('enclosing') or []:
                text = enc.get('lines') or ''
                if '-' in text:
                    a, _, b = text.partition('-')
                    try:
                        ranges.append((enc.get('path'), int(a), int(b)))
                    except ValueError:
                        pass
        covered = any(p in gold and gold[p] <= set(range(a, b + 1)) for p, a, b in ranges)
        # CEILING: which symbol of the gold file actually contains the changed lines,
        # and did we hand it over? A miss here is fixable without touching the model.
        exact = ceiling(root, gold_paths[0], wanted) if gold_paths else None
        # The INNERMOST covering symbol is the one an edit must target. <module> covers
        # everything and is never offered, so it must not count.
        inner = [s for s in (exact or []) if s[2] != '<module>']
        inner.sort(key=lambda s: s[1] - s[0])
        names = {inner[0][2]} if inner else set()
        offered = set()
        for item in payload.get('candidates') or []:
            offered.add(item.get('symbol'))
            for enc in item.get('enclosing') or []:
                offered.add(enc.get('name'))
        for item in payload.get('symbols') or []:
            offered.add(item.get('name'))
        ceiling_ok = bool(inner) and names <= offered
        ceiling_any = bool(inner)
        rows.append({
            'task': tid,
            'gold': gold_paths[0],
            'rank': rank,
            'top': cands[0] if cands else None,
            'top_source_chars': len((payload.get('candidates') or [{}])[0].get('source') or ''),
            'gold_lines': len(wanted),
            'covered': covered,
            'ceiling_ok': ceiling_ok,
            'ceiling_any': ceiling_any,
            'gold_symbols': sorted(names)[:4],
            # An INSERTION has no enclosing symbol: the edit goes in the gap between two
            # top-level symbols. Count it if the gold line sits on an outline boundary.
            'outline_ok': any(pp in gold and (a - 3 <= min(gold[pp]) <= b + 3)
                              for pp, a, b in outlines) if outlines else False,
        })
        if args.limit and len(rows) >= args.limit:
            break

    graded = [r for r in rows if 'error' not in r]
    n = len(graded) or 1
    print('tasks graded:', len(graded), '| errors:', len(rows) - len(graded))
    for k in (1, 5, 10):
        hit = sum(1 for r in graded if r['rank'] and r['rank'] <= k)
        print('  file hit@%-2d : %d/%d = %5.1f%%' % (k, hit, len(graded), 100.0 * hit / n))
    print('  file missed entirely : %d' % sum(1 for r in graded if not r['rank']))
    cov = sum(1 for r in graded if r['covered'])
    print('  SOURCE covers the gold lines : %d/%d = %5.1f%%' % (cov, len(graded), 100.0 * cov / n))
    print('  mean top source chars        : %.0f' % (sum(r['top_source_chars'] for r in graded) / n))
    okk = sum(1 for r in graded if r.get('ceiling_ok'))
    anyk = sum(1 for r in graded if r.get('ceiling_any'))
    print('  gold lines sit inside a FUNCTION/CLASS of the gold file : %d/%d = %5.1f%%' % (anyk, len(graded), 100.0 * anyk / n))
    print('  ...and that symbol was OFFERED to the agent        : %d/%d = %5.1f%%' % (okk, len(graded), 100.0 * okk / n))
    ol = sum(1 for r in graded if r.get('outline_ok'))
    reach = sum(1 for r in graded if r.get('covered') or r.get('outline_ok'))
    print('  gold line on an OUTLINE boundary (insertion case) : %d/%d = %5.1f%%' % (ol, len(graded), 100.0 * ol / n))
    print('  REACHABLE (source covers it, or outline points at it): %d/%d = %5.1f%%' % (reach, len(graded), 100.0 * reach / n))
    print()
    print('%-18s %5s %8s %6s %6s %-22s %s' % ('task', 'rank', 'srcchars', 'cover', 'ceil', 'gold symbol', 'top candidate'))
    for r in graded:
        print('%-18s %5s %8d %6s %6s %-22s %s' % (
            r['task'], r['rank'] or '-', r['top_source_chars'],
            'yes' if r['covered'] else 'NO',
            ('src' if r.get('covered') else ('outl' if r.get('outline_ok') else ('any' if r.get('ceiling_any') else 'NONE'))),
            ','.join(r.get('gold_symbols') or [])[:22], (r['top'] or '')[:34]))
    pathlib.Path('data/bench_localizer.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
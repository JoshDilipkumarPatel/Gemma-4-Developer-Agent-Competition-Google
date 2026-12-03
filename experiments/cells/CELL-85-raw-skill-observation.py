# Cell 85 - dump the RAW skill observation, unfiltered
#
# Cell 79 reported 'FAILED' on every task, but the only stderr it showed was
#   Error processing line 1 ...
# which is the nvidia-cutlass-dsl .pth hook - environment noise, not the skill.
# This cell prints what actually came back, with that noise separated out, plus the
# sha256 of the skill file on disk so we know WHICH revision ran.
#
# Small and CPU-only. Run it whenever Cell 79 says FAILED.
import hashlib
import json
import pathlib

ROOT = pathlib.Path('/kaggle/working')
SKILL = ROOT / 'submission/skills/repo-scout/scripts/locate.py'
SHIPPED_SHA = 'cbd817d691c478c31e2d925f435fa327cf245ac1c75157c7641f164e91a59143'
NOISE = ('nvidia_cutlass_dsl', 'Error processing line 1',
         'Remainder of file ignored', 'No module named')

print('=' * 72)
print('1. the skill on disk')
print('=' * 72)
if SKILL.is_file():
    raw = SKILL.read_bytes()
    print('   bytes       :', len(raw))
    print('   sha256      :', hashlib.sha256(raw).hexdigest())
    print('   backslashes :', raw.count(bytes([92])))
    try:
        compile(raw, str(SKILL), 'exec')
        print('   compiles    : True')
    except SyntaxError as exc:
        print('   compiles    : SyntaxError line %s: %s' % (exc.lineno, exc.msg))
    shipped = hashlib.sha256(raw).hexdigest() == SHIPPED_SHA
    print('   is shipped  :', shipped, '(sha matches and no backslashes)')
else:
    print('   MISSING:', SKILL)

print()
print('=' * 72)
print('2. the configs Cell 46 will serve with')
print('=' * 72)
base = ROOT / 'submission/configs/sampling.yaml'
locate_cfg = ROOT / 'submission/configs/sampling-locate.yaml'
if base.is_file():
    text = base.read_text(encoding='utf-8')
    bad = 'thinking_level' in text
    print('   sampling.yaml        :', 'STALE - has thinking_level' if bad else 'clean')
    keys = ('thinking_budget', 'max_output_tokens')
    shown = [l.strip() for l in text.splitlines() if l.strip().startswith(keys)]
    print('   budget / max output  :', shown)
    if bad:
        print()
        print('   Cell 45 rewrites this file and its embedded copy still has')
        print('   thinking_level: medium. Running 45 AFTER 95 restores the stale one.')
        print('   FIX: re-run Cell 95, then this cell again.')
else:
    print('   sampling.yaml        : MISSING - run Cell 95')
print('   sampling-locate.yaml :', locate_cfg.is_file())
print()
print('=' * 72)
print('3. .pth hooks still on disk')
print('=' * 72)
import glob
hooks = glob.glob('/usr/local/lib/python*/dist-packages/*cutlass*.pth')
hooks += glob.glob('/usr/local/lib/python*/site-packages/*cutlass*.pth')
print('   ', hooks or '(none - Cell 81 removed them)')

print()
print('=' * 72)
print('4. the raw observation of the most recent skill call')
print('=' * 72)
traces = sorted(ROOT.glob('results_*/traces/trace_*.json'),
                key=lambda p: p.stat().st_mtime, reverse=True)
print('   traces found:', len(traces))
shown = 0
for path in traces:
    try:
        trace = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        continue
    for step in trace.get('steps', []):
        for call in (step.get('tool_calls') or []):
            if call.get('function_name') != 'run_skill_script':
                continue
            task = path.stem.replace('trace_', '')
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
            print()
            print('   task      :', task)
            print('   arguments :', json.dumps(call.get('arguments'))[:200])
            print('   elapsed_s :', (call.get('extra') or {}).get('elapsed_s'))
            if payload is None:
                print('   payload   : NOT JSON - raw follows')
                print('   ', str(content)[:1500])
            else:
                print('   payload keys:', sorted(payload))
                print('   status    :', payload.get('status'))
                stdout = payload.get('stdout') or ''
                stderr = payload.get('stderr') or ''
                print('   stdout len:', len(stdout))
                print('   --- stdout (first 900) ---')
                print('   ' + (stdout[:900] or '(EMPTY)'))
                clean = [l for l in stderr.splitlines()
                         if not any(n in l for n in NOISE)]
                print('   --- stderr, .pth noise removed (%d of %d lines kept) ---'
                      % (len(clean), len(stderr.splitlines())))
                print('   ' + (chr(10) + '   ').join(clean[:40]) if clean else
                      '   (nothing but .pth noise)')
            shown += 1
            break
        if shown:
            break
    if shown >= 2:
        break

print()
print('=' * 72)
print('WHAT TO LOOK FOR')
print('  stdout with a {"query": ..., "candidates": [...]} payload -> the skill works')
print('  stdout EMPTY and clean stderr EMPTY -> the call never reached the script')
print('  clean stderr with a Traceback -> that is the real error; send it')
print('=' * 72)
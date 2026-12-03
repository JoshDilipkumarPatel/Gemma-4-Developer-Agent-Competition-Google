# Cell 95 - install the SKILL SCRIPT. The only file that must travel as base64.
#
# WHY ONLY THIS ONE. locate.py is 23,266 bytes of Python containing triple-quoted
# docstrings and quote characters. Inlining it means escaping it, and escaping is
# is what broke Cell 44e: its `stripped = token.strip(...)` line lost a backslash in
# transit, the file landed with a SyntaxError at line 74, and every skill call
# failed silently for two whole GPU batches. Base64 cannot be mangled by any copy path.
#
# EVERYTHING ELSE - the three prompts, SKILL.md, the four configs, agent.yaml and the
# three sub-agent yamls - is in Cell 101 as plain readable text. Run that next.
import base64
import hashlib
import pathlib
import py_compile
import zlib

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'

HERE = "skills/repo-scout/scripts/locate.py"
SHA = "cbd817d691c478c31e2d925f435fa327cf245ac1c75157c7641f164e91a59143"
SIZE = 23266

PAYLOAD = (
    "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"
    "EA=="
)

data = zlib.decompress(base64.b64decode(PAYLOAD))
got = hashlib.sha256(data).hexdigest()
print('=' * 74)
print('skill script')
print('=' * 74)
print('  %-38s %6d bytes  %s' % (HERE, len(data), 'ok' if got == SHA else 'MISMATCH'))
print('  expected sha256 :', SHA)
print('  got sha256      :', got)
assert got == SHA and len(data) == SIZE, 'embedded skill is corrupt'
print('  backslashes     :', data.count(bytes([92])), '(must be 0)')
target = AGENT_DIR / HERE
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(data)
py_compile.compile(str(target), doraise=True, cfile='/tmp/_scout.pyc')
print('  compiles        : True')
src = target.read_text(encoding='utf-8')
for key in ('"source"', '"enclosing"', '"outline"'):
    print('  returns %-11s:' % key, key in src)

print()
print('=' * 74)
print('RESULT: PASS - the skill script is installed.')
print('  Next: Cell 101 writes the prompts and configs as plain text.')
print('=' * 74)
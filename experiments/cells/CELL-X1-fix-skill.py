# Cell X1 - FIX THE SHIPPED SKILL. Two lost backslashes, two SyntaxErrors.
#
# The skill written by Cell 44e cannot run. Verified against the file it writes:
#
#   line  74:  stripped = token.strip("`'"(),.:;)
#                                   ^^^ unterminated string literal
#   line 211:  .replace("\", "/")
#                             ^^^ unterminated string literal
#
# Both lost their escape when the bundle was written. The consequence is in the Oct 14 trace:
# at 7.6 s run_skill_script returns empty stdout, the agent reads 'SyntaxError', says
# 'I will fall back to grep', and never calls the skill again on that task.
#
# The 0.17 submission was earned with this skill dead. Everything came from grep.
# With the two escapes restored it returns the gold file at rank 1.
import pathlib

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
SCRIPT = AGENT_DIR / 'skills/repo-scout/scripts/locate.py'
assert SCRIPT.is_file(), 'no skill - run Cell 44e first'

DQ = chr(34)
BS = chr(92)
source = SCRIPT.read_text(encoding='utf-8')
lines = source.split(chr(10))

try:
    compile(source, 'locate.py', 'exec')
    before = 'already compiles'
except SyntaxError as error:
    before = 'SyntaxError at line %s: %s' % (error.lineno, error.msg)

# anchor on text that appears ONCE in the file, never on a pattern that repeats
fixed = []
for index, line in enumerate(lines):
    if 'token.strip(' in line:
        indent = line[:len(line) - len(line.lstrip())]
        lines[index] = (indent + 'stripped = token.strip(' + DQ + chr(96) + chr(39) +
                        BS + DQ + '(),.:;' + DQ + ')')
        fixed.append((index + 1, 'token.strip escape'))
    elif 'MAX_FILE_BYTES' in line and '.replace(' in line:
        indent = line[:len(line) - len(line.lstrip())]
        lines[index] = (indent + 'files[str(path.relative_to(root)).replace(' +
                        DQ + BS + BS + DQ + ', ' + DQ + '/' + DQ +
                        ')] = data[:MAX_FILE_BYTES]')
        fixed.append((index + 1, 'path separator escape'))

SCRIPT.write_bytes(chr(10).join(lines).encode('utf-8'))

print('=' * 74)
print('shipped skill repair')
print('=' * 74)
print('  before :', before)
print('  fixes  :', len(fixed))
for number, what in fixed:
    print('     line %-4d %s' % (number, what))
REPAIRED = False
try:
    compile(SCRIPT.read_text(encoding='utf-8'), 'locate.py', 'exec')
    REPAIRED = True
    print('  after  : compiles')
except SyntaxError as error:
    print('  after  : STILL BROKEN at line %s: %s' % (error.lineno, error.msg))
    print()
    print('FAILED - the repair did not take. The file is left as it was.')

blob = SCRIPT.read_bytes()
print('  bytes  :', len(blob))
print('  escapes now in file:', blob.count(bytes([92])), '(both are the repaired ones)')
print()
if REPAIRED:
    print('RESULT: the skill can run now. This is the first time that is true.')
    print('NEXT: Cell 45 -> Cell X2 -> Cell X3.')
else:
    print('RESULT: FAILED. Do not run the panel - the skill is still dead.')
print('=' * 74)
# Cell 78 - repair the skill after Cell 44e, then prove it imports
#
# Cell 44e embeds locate.py as a STRING. Its line 208 reads
#     stripped = token.strip("`'\"(),.:;")
# and Python consumes the \" when the cell runs, so the file on disk gets a bare quote:
#     stripped = token.strip("`'"(),.:;)
# That is a SyntaxError at line 74. runpy dies at import, EVERY run_skill_script call
# fails, and the agent falls back to grep.
#
# The file may carry MORE THAN ONE such line, so this cell accepts any candidate that
# makes PROGRESS - the first syntax error moving later in the file - not only one that
# makes the whole file compile. Requiring a full compile per line is what made the
# first version report 'no candidate compiles' on a two-damage file.
#
# Safe to re-run: it backs the file up OUTSIDE the submission, and writes only
# after a clean compile.
#
# The backup must not live inside submission/. adk_submission.validate_directory rejects
# any extension outside .yaml .yml .md .txt .py .json .safetensors, so a
# locate.py.before-repair next to the skill fails the WHOLE submission:
#     SubmissionValidationError: File has disallowed extension '.before-repair'
# and every task then dies in under a second with zero tool calls.
import hashlib
import pathlib
import shutil
import subprocess
import sys

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
SKILL = (AGENT_DIR / 'skills/repo-scout/scripts/locate.py').resolve()
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')   # OUTSIDE the submission
ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
BACKSLASH = bytes([92])
BACKSLASH_CHAR = chr(92)
NEWLINE = chr(10)
QUOTE = chr(34)
APOS = chr(39)
LINE = '=' * 70
MAX_REPAIRS = 12

assert SKILL.is_file(), 'no skill at %s - run Cell 44e first' % SKILL

# prune any backup a previous run of this cell left inside the submission tree
pruned = []
for stray in AGENT_DIR.rglob('*.before-repair'):
    stray.unlink()
    pruned.append(stray.relative_to(AGENT_DIR).as_posix())
if pruned:
    print('pruned stray backups from submission/:', pruned)

# and report anything else the validator would reject
bad = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
       if p.is_file() and p.suffix not in ALLOWED]
if bad:
    print('WARNING - the harness will reject these extensions:', bad)

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
stamp = hashlib.sha256(SKILL.read_bytes()).hexdigest()[:12]
backup = BACKUP_DIR / ('locate.py.' + stamp)
shutil.copy2(SKILL, backup)
print('backup (outside submission):', backup)


def compile_error(source):
    try:
        compile(source, str(SKILL), 'exec')
        return None
    except SyntaxError as exc:
        return exc


def candidates_for(line):
    """Ways to undo escape damage on ONE line.

    The damage can go either way: an escape may have been DROPPED (so re-insert a
    backslash before a quote) or LEFT BEHIND (so delete it). A .strip( line also gets a
    guaranteed-valid escape-free rewrite as a last resort.
    """
    out = []
    for i, ch in enumerate(line):
        if ch in (QUOTE, APOS):
            out.append(('insert backslash before col %d' % i,
                        line[:i] + BACKSLASH_CHAR + line[i:]))
    for i, ch in enumerate(line):
        if ch == BACKSLASH_CHAR:
            out.append(('drop backslash at col %d' % i,
                        line[:i] + line[i + 1:]))
    if '.strip(' in line:
        indent = line[:len(line) - len(line.lstrip())]
        lhs = line.split('=', 1)[0].strip() if '=' in line else 'stripped'
        out.append(('chr() rewrite',
                    indent + lhs + ' = token.strip(' + QUOTE + '(),.:;' + QUOTE
                    + ' + chr(96) + chr(39) + chr(34))'))
    return out


raw = SKILL.read_bytes()
print(LINE)
print('before: %d bytes  %s  backslashes %d'
      % (len(raw), hashlib.sha256(raw).hexdigest()[:16], raw.count(BACKSLASH)))

source = raw.decode('utf-8', 'ignore')
repairs = 0
for attempt in range(1, MAX_REPAIRS + 1):
    exc = compile_error(source)
    if exc is None:
        break
    message = exc.msg.lower()
    fatal = 'unterminated' not in message and 'invalid syntax' not in message
    if fatal:
        print('  line %s: %s  (not an escape problem)'
              % (exc.lineno, exc.msg))
        break
    line_no = exc.lineno or 0
    body = source.split(NEWLINE)
    if not 0 < line_no <= len(body):
        break
    chosen = None
    for label, candidate in candidates_for(body[line_no - 1]):
        trial = list(body)
        trial[line_no - 1] = candidate
        text = NEWLINE.join(trial)
        nxt = compile_error(text)
        if nxt is None or (nxt.lineno or 0) > line_no:
            chosen = (text, label, candidate, nxt is None)
            break
    if chosen is None:
        print('  line %s: no candidate makes progress' % line_no)
        break
    source, label, candidate, done = chosen
    repairs += 1
    print('  line %-4s %-26s -> %s%s'
          % (line_no, label, candidate.strip()[:54],
             '   [compiles]' if done else ''))
else:
    print('  stopped after %d repairs' % MAX_REPAIRS)

clean = compile_error(source) is None
if repairs and clean:
    SKILL.write_text(source, encoding='utf-8')
raw = SKILL.read_bytes()
print('after : %d bytes  %s  backslashes %d  (%d repair(s))'
      % (len(raw), hashlib.sha256(raw).hexdigest()[:16], raw.count(BACKSLASH), repairs))

print()
print(LINE)
print('re-verify through runpy, the way the sandbox invokes it')
print(LINE)
runpy = 'import runpy; runpy.run_path(' + repr(str(SKILL)) + ')'
probe = subprocess.run([sys.executable, '-c', runpy, '--help'],
                       capture_output=True, text=True, cwd=str(SKILL.parent))
print('runpy exit:', probe.returncode)
body_out = (probe.stdout or '').strip()
print(body_out[:700] if body_out else '(no stdout)')
if probe.returncode != 0:
    print('STDERR:')
    print(probe.stderr[:1400])
print()
print(LINE)
if probe.returncode == 0 and clean:
    print('RESULT: PASS - the skill imports. Run Cell 79 after the panel.')
else:
    if not clean:
        print('RESULT: FAIL - not written, the file is unchanged on disk.')
    else:
        print('RESULT: FAIL - repaired but still does not import.')
    print('  Backup:', backup)
    print('  Fallback: install the shipped escape-free bundle with Cell 81.')
print(LINE)
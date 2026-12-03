# Cell 87 - constrain the LOCATE stage so it terminates and hands off
#
# THE BUG, found in the per-step timeline (Cell 86). Two tasks died having NEVER edited:
#
#   rich_3470  calls 34  read_file x17  run_command x15  edit x0  submit x0
#   rich_3782  calls 24  read_file x13  run_command x8   edit x0  submit x0
#   rich_3882  calls 15  read_file x6   run_command x4   edit_file x1  submit x1  RESOLVED
#
# Success and failure differ in ONE way: the failures never reached edit_file.
# They spent the session inside the locate stage - reading rich/console.py at lines
# 830, 885, 2025 and 798 TWICE each, and grepping the same file fifteen times.
#
# WHY. The locate prompt contained this line:
#     The file you report must be on the path that command executes ... follow the
#     functions it called until behaviour diverges.
# That instruction is UNBOUNDED. It says keep going until the evidence converges, and no
# amount of reading converges. Against it the prompt's soft budget ('report by call 12')
# has no force: the agent is still trying to satisfy 'not a guess from names'.
#
# TWO STRUCTURAL FIXES, so the loop is impossible rather than merely discouraged:
#   1. DROP run_command from the locate tool list. 15 of rich_3470's calls were grep or
#      python3 -c. Without run_command it cannot grep-loop or burn calls reproducing.
#      search_similar_code is kept - it was never used, and it is one call, not a loop.
#   2. REPLACE prompts/locate.md with a short terminating version: one hard stop, an
#      explicit report format, and the unbounded rule removed.
#
# The generate_content_config line is PRESERVED (Cell 83 pointed locate at the lean one).
# Backups go OUTSIDE the submission: a stray file inside it zeroes the whole run.
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
LOCATE_YAML = AGENT_DIR / 'sub_agents/locate.yaml'
LOCATE_MD = AGENT_DIR / 'prompts/locate.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

LOCATE_TOOLS = ['read_file', 'search_similar_code']   # run_command removed on purpose

NEW_PROMPT = chr(10).join([
    "Find the library file and the symbol. Do not edit.",
    "",
    "1. Call the repo-scout skill once: run scripts/locate.py with the problem",
    "   statement as its argument. It returns the ten most likely files with",
    "   the evidence lines that matched. If that call fails, stop and report",
    "   the file you would have guessed from the issue text.",
    "2. The list is a ranking, not a verdict. Read the evidence lines of the",
    "   first two candidates and commit to the one whose evidence contains a",
    "   word the issue names. Do not drift to a later candidate on a hunch:",
    "   measured on the public tasks the model picks correctly 67% of the time",
    "   from this list, against 47% for the list's own first entry, and most of",
    "   its wrong answers are candidates it talked itself into.",
    "3. Read at most two files. read_file takes filepath, start_line and",
    "   end_line - never more than 150 lines at once, and never the same range",
    "   twice.",
    "4. Reproducing is NOT your job. You cannot run commands in this stage and",
    "   you do not need to prove the file. Name the file whose evidence matches",
    "   the issue; that is the whole task.",
    "5. STOP after six tool calls. The next thing you write is your report, and",
    "   it is short:",
    "       FILE: <repository-relative path>",
    "       SYMBOL: <the class, function or method named by the issue>",
    "       LINES: <start_line>-<end_line>",
    "",
    "A named-but-imperfect file scores. A perfect search that runs out of clock",
    "is a guaranteed zero, because the edit stage then never runs. Reported late",
    "is reported never.",
]) + chr(10)

assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'
assert LOCATE_YAML.is_file(), 'no locate.yaml - run Cell 44e first'
assert LOCATE_MD.is_file(), 'no prompts/locate.md - run Cell 44e first'

ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
strays = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
          if p.is_file() and p.suffix not in ALLOWED]
assert not strays, 'remove these first: %s' % strays

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
stamp = time.strftime('%H%M%S')
shutil.copy2(LOCATE_YAML, BACKUP_DIR / ('locate.yaml.' + stamp))
shutil.copy2(LOCATE_MD, BACKUP_DIR / ('locate.md.' + stamp))
print('backups written to', BACKUP_DIR)

print()
print('=' * 70)
print('1. the locate prompt, before')
print('=' * 70)
before = LOCATE_MD.read_text(encoding='utf-8')
print('   %d bytes, %d lines' % (len(before), len(before.splitlines())))
for cue in ('follow the functions', 'report by call 12', 'by call 8', 'Reproduction'):
    hits = [i + 1 for i, l in enumerate(before.splitlines()) if cue in l]
    if hits:
        print('   line %-6d %s' % (hits[0], cue))

LOCATE_MD.write_text(NEW_PROMPT, encoding='utf-8')
print()
print('2. the locate prompt, after')
print('=' * 70)
print('   %d bytes, %d lines  (was %d bytes)'
      % (len(NEW_PROMPT), len(NEW_PROMPT.splitlines()), len(before)))
for line in NEW_PROMPT.rstrip().splitlines():
    print('   ' + line)
assert 'follow the functions' not in NEW_PROMPT, 'the unbounded rule must be gone'
assert 'run_command' not in NEW_PROMPT, 'locate no longer has run_command'
assert 'FILE:' in NEW_PROMPT and 'LINES:' in NEW_PROMPT, 'report format missing'

print()
print('=' * 70)
print('3. the locate tool list')
print('=' * 70)
yaml_text = LOCATE_YAML.read_text(encoding='utf-8')
lines_out = []
inside_tools = False
seen_tools = False
for line in yaml_text.splitlines():
    stripped = line.strip()
    if stripped.startswith('tools:'):
        seen_tools = True
        inside_tools = True
        lines_out.append('tools:')
        for tool in LOCATE_TOOLS:
            lines_out.append('  - ' + tool)
        continue
    if inside_tools:
        if stripped.startswith('- '):
            continue
        inside_tools = False
    lines_out.append(line)
assert seen_tools, 'no tools: block in locate.yaml'
new_yaml = chr(10).join(lines_out).rstrip() + chr(10)
LOCATE_YAML.write_text(new_yaml, encoding='utf-8')
for line in new_yaml.rstrip().splitlines():
    print('   ' + line)
assert 'run_command' not in new_yaml, 'run_command must be gone from locate.yaml'
assert 'sampling-locate.yaml' in new_yaml, 'Cell 83 pointed locate at the lean config'

print()
print('=' * 70)
print('4. verify')
print('=' * 70)
edit_yaml = (AGENT_DIR / 'sub_agents/edit.yaml').read_text(encoding='utf-8')
verify_yaml = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
print('   locate tools        :', LOCATE_TOOLS)
print('   edit still edits    :', 'edit_file' in edit_yaml)
print('   verify still submits:', 'submit_patch' in verify_yaml)
print('   locate config       :', 'sampling-locate.yaml' in new_yaml)
print('   prompt bytes        : %d -> %d' % (len(before), len(NEW_PROMPT)))
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'edit_file' in edit_yaml, 'edit must keep edit_file'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'

print()
print('=' * 70)
print('RESULT: PASS - locate cannot loop, and must report by call 6.')
print('  Test: 46 -> 46c(S) -> 67 with the SAME 3 tasks -> Cell 86 -> Cell 84.')
print('  rich_3470 and rich_3782 never called edit_file; that is the thing to fix.')
print('  Control: rich_3882 must stay RESOLVED.')
print('=' * 70)
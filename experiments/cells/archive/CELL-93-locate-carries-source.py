# Cell 93 - the locate report must CARRY the symbol source
#
# WHY. The single call count is capped at 30 and read_file returns 150 lines, so a
# 2,666-line module costs 18 calls just to look at once. Measured on the cohort:
#
#   rich_3470  31 calls  read_file x16  run_command x13  edit_file x0   death
#   rich_3782  12 calls  read_file x6   run_command x4   edit_file x0   death
#   rich_3882  17 calls  read_file x4   run_command x8   edit_file x1   RESOLVED
#
# The failing two never edited. They spent the budget fetching code the skill had
# ALREADY EXTRACTED and then discarded.
#
# locate.py v3 no longer discards it. It parses every function and class with ast,
# and now returns each winning symbol's own source text alongside its line range:
#
#   candidates[0].path    rich/prompt.py
#   candidates[0].symbol  on_validate_error
#   candidates[0].lines   258-261
#   candidates[0].source  <the function body, verbatim>
#   symbols[0..4]         the best matches repo-wide, each with source
#
# This cell makes the locate stage pass that source through. locate still has no
# file tools, so it cannot read anything, and it does not need to: the code arrives
# in its own tool result.
#
# With this, the whole task is skill(1) + edit(1) + submit(1).
#
# The generate_content_config line is PRESERVED (Cell 83 set the lean config).
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
LOCATE_MD = AGENT_DIR / 'prompts/locate.md'
LOCATE_YAML = AGENT_DIR / 'sub_agents/locate.yaml'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

NEW_PROMPT = chr(10).join([
    "Find the library file and the symbol, and pass the code on. Do not edit.",
    "",
    "1. Call the repo-scout skill ONCE: run scripts/locate.py with the problem",
    "   statement as its argument.",
    "   It returns, for each candidate: path, symbol, lines, and the symbol's SOURCE",
    "   CODE. It also returns 'symbols': the best-matching symbols across the whole",
    "   repository, each with its source.",
    "2. You have NO file-reading tools, and you do not need them. The code is already",
    "   in the skill's output.",
    "3. Pick the candidate whose source contains words the issue names. On the",
    "   public tasks the model picks correctly 67% of the time from this list, against",
    "   47% for the list's own first entry.",
    "4. YOUR REPORT MUST CARRY THE CODE. The next stage cannot read files either, so a",
    "   report without the source is a report that produces no edit at all. Copy it",
    "   verbatim, do not summarise it, do not describe it. Exactly this:",
    "",
    "       FILE: <repository-relative path>",
    "       SYMBOL: <the class, function or method named by the issue>",
    "       LINES: <start_line>-<end_line>",
    "       SOURCE:",
    "       <the source text, exactly as the skill returned it>",
    "",
    "If the top candidate's source does not contain the words the issue names, use the",
    "entry from 'symbols' that does. Report that one instead."
]) + chr(10)

assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'
assert LOCATE_MD.is_file(), 'no prompts/locate.md - run Cell 44e first'

ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
strays = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
          if p.is_file() and p.suffix not in ALLOWED]
assert not strays, 'remove these first: %s' % strays

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
stamp = time.strftime('%H%M%S')
shutil.copy2(LOCATE_MD, BACKUP_DIR / ('locate.md.' + stamp))
print('backups written to', BACKUP_DIR)

before = LOCATE_MD.read_text(encoding='utf-8')
LOCATE_MD.write_text(NEW_PROMPT, encoding='utf-8')
print()
print('=' * 70)
print('1. the locate prompt')
print('=' * 70)
print('   %d bytes -> %d bytes, %d lines'
      % (len(before), len(NEW_PROMPT), len(NEW_PROMPT.splitlines())))
for line in NEW_PROMPT.rstrip().splitlines():
    print('   ' + line)
assert 'SOURCE:' in NEW_PROMPT, 'the report format must require the source'
assert 'NO file-reading tools' in NEW_PROMPT, 'locate still cannot read'
assert len(NEW_PROMPT.splitlines()) > 10, 'implicit concatenation would flatten it'

print()
print('=' * 70)
print('2. the skill must actually return source')
print('=' * 70)
skill_py = AGENT_DIR / 'skills/repo-scout/scripts/locate.py'
skill_src = skill_py.read_text(encoding='utf-8')
has_source = '"source": text' in skill_src
print('   locate.py returns candidates[].source :', has_source)
print('   locate.py returns symbols[]            :', 'symbols' in skill_src)
assert has_source, 'the skill is not v3 - run Cell 81'

print()
print('=' * 70)
print('3. verify nothing else moved')
print('=' * 70)
locate_yaml = LOCATE_YAML.read_text(encoding='utf-8')
edit_yaml = (AGENT_DIR / 'sub_agents/edit.yaml').read_text(encoding='utf-8')
verify_yaml = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
print('   locate tools        :', 'toolless' if 'tools:' not in locate_yaml else 'HAS')
print('   locate config       :', 'sampling-locate.yaml' in locate_yaml)
print('   edit tools          :',
      [l.strip()[2:] for l in edit_yaml.splitlines() if l.strip().startswith('- ')])
print('   verify still submits:', 'submit_patch' in verify_yaml)
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'read_file' not in locate_yaml, 'Cell 88 removed locate file tools'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'

print()
print('=' * 70)
print('RESULT: PASS - locate now hands the code to edit.')
print('  Expect: skill 1 call, locate reports source, edit edits, verify submits.')
print('  Test: 46 -> 46c(S) -> 67 (same 3 tasks) -> Cell 86 -> Cell 89 -> Cell 84.')
print('  rich_3470 and rich_3782 never edited. That is the number to move.')
print('=' * 70)
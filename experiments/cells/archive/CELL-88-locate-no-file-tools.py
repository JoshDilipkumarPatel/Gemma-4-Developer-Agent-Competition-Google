# Cell 88 - locate gets NO file tools, so it cannot read the whole repo
#
# THE SECOND LOOP, found after Cell 87 removed the first one.
#
# Cell 87 worked - it removed run_command and killed the grep loop:
#   rich_3782  went from 24 calls / 0 edits  ->  10 calls / edit at call 9 / patch 498
#   rich_3882  went from edit at call 13      ->  edit at call 5, 118.9s, RESOLVED
#
# But rich_3470 found a new loop. It read ONE file, rich/console.py, 27 times:
#   lines 1, 151, 301, 451, 601, 751, 901, 1051, 1201, 1351, 1501,
#   then 318, 880, 860, 850, 830, 1000, 1000, 800, 950, 1100, 1300, 1400,
#   1500, 1600, 1700, 1850 - the entire 1,850-line file, 150 lines at a time.
#
# WHY. The prompt said 'never more than 150 lines at once'. The model read that as
# 'read a 150-line window until the file is done'. And 'read at most two files' never
# bound, because it only ever touched one file. A prompt rule cannot enforce a budget
# the model has no way to count.
#
# THE FIX is structural. locate keeps NO read_file. It gets the ten candidates WITH
# their evidence lines from the skill, and must choose from that.
#
# locate then costs THREE calls - list_skills, load_skill, run_skill_script - and the
# report is the fourth thing it writes. The loop is not discouraged, it is impossible.
#
# What this tests: does reading a file before choosing help at all? The measured
# selector accuracy from the list alone is 67%, against 47% for the list's first entry.
# If that holds, locate was never where the reading was needed - edit is.
#
# The generate_content_config line is PRESERVED (Cell 83 set the lean config).
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
LOCATE_YAML = AGENT_DIR / 'sub_agents/locate.yaml'
LOCATE_MD = AGENT_DIR / 'prompts/locate.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

LOCATE_TOOLS = []   # no file tools at all: the skill's evidence is the whole input

NEW_PROMPT = chr(10).join([
    "Find the library file and the symbol. Do not edit.",
    "",
    "1. Call the repo-scout skill once: run scripts/locate.py with the problem",
    "   statement as its argument. It returns the ten most likely files with the",
    "   evidence lines that matched.",
    "2. You have NO file-reading tools in this stage. You cannot open the files.",
    "   That is deliberate. The skill's evidence lines are all you need, and",
    "   reading a 1,850-line file one window at a time is how a session dies:",
    "   measured on this exact task, an agent that could read used 27 read_file",
    "   calls on ONE file, never edited, and scored zero.",
    "3. Pick the candidate whose evidence contains a word the issue names. Do not",
    "   drift to a later candidate on a hunch. Measured on the public tasks the",
    "   model picks correctly 67% of the time from this list, against 47% for the",
    "   list's own first entry, and most of its wrong answers are candidates it",
    "   talked itself into.",
    "4. Report immediately, in exactly this form and nothing else:",
    "       FILE: <repository-relative path>",
    "       SYMBOL: <the class, function or method named by the issue>",
    "       LINES: <start_line>-<end_line>",
    "",
    "Do not explain your reasoning. Do not apologise. A named-but-imperfect file",
    "scores; no file at all scores zero, and the edit stage never runs."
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

before = LOCATE_MD.read_text(encoding='utf-8')
print()
print('=' * 70)
print('1. the locate prompt')
print('=' * 70)
print('   %d bytes -> %d bytes' % (len(before), len(NEW_PROMPT)))
LOCATE_MD.write_text(NEW_PROMPT, encoding='utf-8')
for line in NEW_PROMPT.rstrip().splitlines():
    print('   ' + line)
assert 'NO file-reading tools' in NEW_PROMPT, 'the prompt must say it cannot read'
assert 'FILE:' in NEW_PROMPT and 'LINES:' in NEW_PROMPT, 'report format missing'

print()
print('=' * 70)
print('2. the locate tool list')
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
        if LOCATE_TOOLS:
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
assert 'read_file' not in new_yaml, 'read_file must be gone from locate.yaml'
assert 'run_command' not in new_yaml, 'run_command must stay gone'
assert 'sampling-locate.yaml' in new_yaml, 'Cell 83 pointed locate at the lean config'
assert 'skills/repo-scout' in new_yaml, 'locate keeps the skill - it is its only input'

print()
print('=' * 70)
print('3. verify')
print('=' * 70)
edit_yaml = (AGENT_DIR / 'sub_agents/edit.yaml').read_text(encoding='utf-8')
verify_yaml = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
print('   locate tools        :', LOCATE_TOOLS or '(none - skill only)')
print('   locate skill        : repo-scout (kept)')
print('   edit still edits    :', 'edit_file' in edit_yaml)
print('   edit can still read :', 'read_file' in edit_yaml)
print('   verify still submits:', 'submit_patch' in verify_yaml)
print('   locate config       :', 'sampling-locate.yaml' in new_yaml)
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'edit_file' in edit_yaml, 'edit must keep edit_file'
assert 'read_file' in edit_yaml, 'EDIT keeps read_file - that is where reading belongs'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'

print()
print('=' * 70)
print('RESULT: PASS - locate costs 3 calls and cannot read a file.')
print('  Expect: locate 3 calls, edit 2-4, verify 2-3 - about 10 for the task.')
print('  Test: 46 -> 46c(S) -> 67 (same 3 tasks) -> Cell 86 -> Cell 84.')
print('  rich_3470 read ONE file 27 times and never edited. That is the target.')
print('  Controls: rich_3882 must stay RESOLVED; rich_3782 must keep its patch.')
print('=' * 70)
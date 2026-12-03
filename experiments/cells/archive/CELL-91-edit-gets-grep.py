# Cell 91 - give EDIT the one tool it keeps asking for: grep
#
# THE FOURTH LOOP, and this one is named in four separate traces. The agent asks for
# grep and is refused EVERY time:
#
#   rich_3470 [09] I'll search for it using `grep`
#   rich_3782 [05] I will use `grep` to find the line numbers for `class Syntax`
#   rich_3782 [18] Wait, I can't search for strings. I have to use read_file ...
#   rich_3882 [11] I'll just use `grep` ... Wait, I can't use `grep`.
#
# edit.yaml has ALWAYS declared exactly two tools - read_file and edit_file. It has
# never been able to search. So finding a symbol means reading the file in chunks,
# and that is what eats the clock: 22 reads for rich_3470, 19 for rich_3782.
#
# Cell 90 added search_similar_code. THE TRACES SAY IT DOES NOT WORK:
#   rich_3470 [21] The search results are not helpful.
#   rich_3470 [24] Still no _enter_buffer. I'll search for def _enter_buffer ...
#   rich_3782 [18] The search results didn't give me the line number for render_lines.
#   rich_3782 [24] The search_similar_code didn't find render_lines in Console.
# That matches the measurement from the retrieval work: the embedding index is
# NEAR-COLLAPSED - mean random-pair cosine 0.765, and 7.9% of pairs at 0.99 or above.
# It returns unrelated files. It is a broken search tool and it is removed here.
#
# WHY rich_3882 NEVER NEEDED ANY OF THIS: its locate report gave the exact range,
# LINES 258-261, so it read once and edited. The other two were told a range that did
# NOT contain the fix - rich_3470 got capture at 1088-1103 and needed _check_buffer,
# rich_3782 got 625-632 and needed render_lines - so both had to search, and neither
# could.
#
# THE FIX: swap the broken tool for the working one. grep -n finds a definition in
# ONE call. The prompt says so, in those words.
#
# The generate_content_config line is PRESERVED (Cell 83 set the lean config for
# locate only; edit keeps the full budget).
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
EDIT_YAML = AGENT_DIR / 'sub_agents/edit.yaml'
EDIT_MD = AGENT_DIR / 'prompts/edit.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

EDIT_TOOLS = ['read_file', 'run_command', 'edit_file']

NEW_PROMPT = chr(10).join([
    "Edit the library file named in {locate_report}. Do not submit.",
    "",
    "- {locate_report} names the FILE, the SYMBOL and the LINES. Start there.",
    "- TO FIND ANY OTHER SYMBOL, USE run_command ONCE:",
    "      grep -n \"def name\" path/to/file.py",
    "  or  grep -n \"class Name\" path/to/file.py",
    "  That returns the exact line in ONE call. Do NOT hunt by reading the file in",
    "  chunks. Measured on these tasks, an edit stage with no grep read one file 23",
    "  times, found every symbol it wanted, and still never edited.",
    "- search_similar_code is NOT available and is not useful - its index is",
    "  near-collapsed, so it returns unrelated files. Use grep.",
    "- read_file is for the named range and at most two windows after that. Never",
    "  read the same range twice.",
    "- Call edit_file by your SIXTH tool call. An imperfect edit that is applied",
    "  scores; a perfect understanding that never edits scores zero. This is the",
    "  failure that kills the task, not a wrong line.",
    "- Use edit_file with a small unique old_string. Do not create a file.",
    "- You cannot run tests; do not try. The reproduction in {locate_report} was",
    "  already run by the previous stage.",
    "- Never create, modify or delete anything under tests/, any test_*.py or any",
    "  *_test.py, and never touch pytest.ini or conftest.py.",
    "- The harness grades the working tree as it stands, so a correct edit made in",
    "  time counts even if nothing else happens. An empty diff is not a task."
]) + chr(10)

assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'
assert EDIT_YAML.is_file(), 'no edit.yaml - run Cell 44e first'
assert EDIT_MD.is_file(), 'no prompts/edit.md - run Cell 44e first'

ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
strays = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
          if p.is_file() and p.suffix not in ALLOWED]
assert not strays, 'remove these first: %s' % strays

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
stamp = time.strftime('%H%M%S')
shutil.copy2(EDIT_YAML, BACKUP_DIR / ('edit.yaml.' + stamp))
shutil.copy2(EDIT_MD, BACKUP_DIR / ('edit.md.' + stamp))
print('backups written to', BACKUP_DIR)

print()
print('=' * 70)
print('1. the edit tool list')
print('=' * 70)
yaml_text = EDIT_YAML.read_text(encoding='utf-8')
lines_out = []
inside_tools = False
seen_tools = False
for line in yaml_text.splitlines():
    stripped = line.strip()
    if stripped.startswith('tools:'):
        seen_tools = True
        inside_tools = True
        lines_out.append('tools:')
        for tool in EDIT_TOOLS:
            lines_out.append('  - ' + tool)
        continue
    if inside_tools:
        if stripped.startswith('- '):
            continue
        inside_tools = False
    lines_out.append(line)
assert seen_tools, 'no tools: block in edit.yaml'
new_yaml = chr(10).join(lines_out).rstrip() + chr(10)
EDIT_YAML.write_text(new_yaml, encoding='utf-8')
for line in new_yaml.rstrip().splitlines():
    print('   ' + line)
assert 'run_command' in new_yaml, 'edit must gain grep'
assert 'edit_file' in new_yaml, 'edit must keep edit_file'
assert 'search_similar_code' not in new_yaml, 'the broken tool is removed'

before = EDIT_MD.read_text(encoding='utf-8')
EDIT_MD.write_text(NEW_PROMPT, encoding='utf-8')
print()
print('=' * 70)
print('2. the edit prompt')
print('=' * 70)
print('   %d bytes -> %d bytes, %d lines'
      % (len(before), len(NEW_PROMPT), len(NEW_PROMPT.splitlines())))
for line in NEW_PROMPT.rstrip().splitlines():
    print('   ' + line)
assert 'grep -n' in NEW_PROMPT, 'the prompt must show the grep form'
assert 'SIXTH tool call' in NEW_PROMPT, 'the edit-by-call-6 rule must be there'
assert len(NEW_PROMPT.splitlines()) > 10, 'implicit concatenation would flatten this'

print()
print('=' * 70)
print('3. verify nothing else moved')
print('=' * 70)
locate_yaml = (AGENT_DIR / 'sub_agents/locate.yaml').read_text(encoding='utf-8')
verify_yaml = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
print('   edit tools          :', EDIT_TOOLS)
print('   locate still toolless:', 'read_file' not in locate_yaml)
print('   verify still submits:', 'submit_patch' in verify_yaml)
print('   edit keeps budget   :', 'sampling.yaml' in new_yaml)
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'read_file' not in locate_yaml, 'Cell 88 removed locate file tools'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'

print()
print('=' * 70)
print('RESULT: PASS - edit can grep, and search_similar_code is gone.')
print('  Test: 46 -> 46c(S) -> 67 (same 3 tasks) -> Cell 86 -> Cell 89 -> Cell 84.')
print('  Look for grep -n in the edit stage, then edit_file by call 6.')
print('  rich_3470 and rich_3782 never edited; rich_3882 must stay RESOLVED.')
print('=' * 70)
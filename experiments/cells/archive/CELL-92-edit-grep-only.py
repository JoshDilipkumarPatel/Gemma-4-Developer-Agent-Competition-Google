# Cell 92 - edit loses read_file; grep becomes its reader
#
# THE FIFTH LOOP. Cell 91 gave edit a working grep and the traces show it being used
# well on all three tasks. The deaths did not move, because the failure was never
# the search - it is that the agent investigates until the clock dies.
#
# rich_3470, 31 calls, ZERO edits. It grepped begin_capture, end_capture,
# _enter_buffer, _exit_buffer, _check_buffer, print, export_text, _render_buffer,
# __exit__ and __enter__, then read each range. At step [27] it wrote:
#     Wait! I found it!
# and at [31]:
#     Wait! I think I found the bug.
# It found the cause. It still never called edit_file.
#
# THE SPLIT THAT MATTERS, across the whole cohort:
#
#   rich_3882  issue NAMES the symbol (PromptBase.on_validate_error)  17c  EDIT  RESOLVED
#   rich_3470  issue says 'Fix record and capture'     - vague       31 calls  no edit  death
#   rich_3782  issue says 'Syntax padding'             - vague       12 calls  no edit  death
#
# When the problem statement names a symbol, the agent edits quickly. When it does
# not, locate hands over a plausible-but-wrong range and the agent starts a real
# investigation - which never terminates on its own.
#
# WHY A PROMPT RULE CANNOT FIX THIS. edit.md already said 'Call edit_file by your
# SIXTH tool call'. The agent made 31 calls. It does not experience itself as done
# investigating, so no sentence changes its behaviour.
#
# WHAT DOES BIND: removing a tool. Cell 87 and Cell 88 both changed behaviour
# immediately, and nothing else ever has.
#
# So read_file goes. grep IS the reader: grep -n -A 12 -B 2 def name file.py
# returns the definition AND its body with line numbers, in ONE call. The agent
# cannot wander a 2,666-line file because it can no longer open it.
#
# generate_content_config is PRESERVED (Cell 83 set the lean config for locate only).
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
EDIT_YAML = AGENT_DIR / 'sub_agents/edit.yaml'
EDIT_MD = AGENT_DIR / 'prompts/edit.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

EDIT_TOOLS = ['run_command', 'edit_file']

NEW_PROMPT = chr(10).join([
    "Edit the library file named in {locate_report}. Do not submit.",
    "",
    "- You have NO read_file. grep IS your reader. To see a definition and its body",
    "  in ONE call:",
    "      grep -n -A 12 -B 2 \"def name\" path/to/file.py",
    "      grep -n -A 12 -B 2 \"class Name\" path/to/file.py",
    "  Use the LINE NUMBERS grep returns; you never need to open the file.",
    "- Start from {locate_report}: it names the FILE, the SYMBOL and the LINES.",
    "- grep at most 6 times. Then edit. Measured on these tasks, an edit stage that",
    "  could read a file spent 31 calls investigating, found the cause, and still",
    "  never called edit_file. Understanding is not the deliverable.",
    "- Call edit_file by your SIXTH tool call and keep improving the edit after.",
    "  An imperfect edit that is applied scores; a perfect understanding that never",
    "  edits scores zero. This is the failure that kills the task.",
    "- old_string is the code exactly as grep shows it, WITHOUT the line-number",
    "  prefix, and long enough to be unique. new_string is the replacement.",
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
assert 'run_command' in new_yaml, 'edit must keep grep'
assert 'edit_file' in new_yaml, 'edit must keep edit_file'
assert 'read_file' not in new_yaml, 'read_file is what let it wander'
assert 'search_similar_code' not in new_yaml, 'the broken tool stays out'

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
assert 'grep -n -A 12' in NEW_PROMPT, 'the prompt must show the context form'
assert 'NO read_file' in NEW_PROMPT, 'the prompt must say read_file is gone'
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
print('   verify can still run:', 'run_command' in verify_yaml)
print('   edit keeps budget   :', 'sampling.yaml' in new_yaml)
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'read_file' not in locate_yaml, 'Cell 88 removed locate file tools'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'
assert 'run_command' in verify_yaml, 'verify must still run the test'

print()
print('=' * 70)
print('RESULT: PASS - edit can grep but cannot read, and must edit by call 6.')
print('  Test: 46 -> 46c(S) -> 67 (same 3 tasks) -> Cell 86 -> Cell 89 -> Cell 84.')
print('  Look for grep -n -A in the edit stage, then edit_file by call 6.')
print('  rich_3470 and rich_3782 never edited; rich_3882 must stay RESOLVED.')
print('=' * 70)
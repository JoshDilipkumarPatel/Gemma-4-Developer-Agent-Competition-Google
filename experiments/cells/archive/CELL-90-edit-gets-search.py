# Cell 90 - give the EDIT stage a search tool
#
# THE THIRD LOOP, and the traces name it directly. From rich_3470's edit stage:
#     [09] I don't see begin_capture and end_capture in the range I read.
#          Let me search for begin_capture.
#     [15] I'm still not finding _check_buffer. I'll try reading 1400 to 1800.
#     [15] Wait, I can't search. I have to read.
#
# edit.yaml declared exactly two tools - read_file and edit_file. With no search
# tool, the only way to find a symbol is to read the file in chunks. rich_3470 did
# that 23 times, DID find begin_capture, end_capture, _check_buffer and _write_buffer,
# and still never called edit_file. It died with no patch.
#
# Cell 89 cleared the stage before this. locate's reports are CORRECT on all three:
#   rich_3470  FILE rich/console.py  SYMBOL capture            LINES 1088-1103
#   rich_3782  FILE rich/syntax.py   SYMBOL Syntax                        LINES 123-635
#   rich_3882  FILE rich/prompt.py   SYMBOL PromptBase.on_validate_error  LINES 258-261
# So the handoff was never the problem. The edit stage simply could not look
# anything up.
#
# THE FIX: add search_similar_code to edit. One call finds a symbol; twenty-three
# reads do not. The tool already exists and locate used it - the same query shape,
# {"query": "rich.console.Console.record"}.
#
# edit also gets a hard edit-by-call-6 rule: the failure mode here is never editing
# at all, not editing badly.
#
# The generate_content_config line is PRESERVED (Cell 83 set the lean config
# for locate only; edit keeps the full budget).
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
EDIT_YAML = AGENT_DIR / 'sub_agents/edit.yaml'
EDIT_MD = AGENT_DIR / 'prompts/edit.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

EDIT_TOOLS = ['read_file', 'search_similar_code', 'edit_file']

NEW_PROMPT = chr(10).join([
    "Edit the library file named in {locate_report}. Do not submit.",
    "",
    "- Start from {locate_report}: it names the FILE, the SYMBOL and the LINES.",
    "- To find a symbol you cannot see, call search_similar_code ONCE with the",
    "  symbol name. Do NOT hunt by reading the file in chunks: measured on these",
    "  tasks, an edit stage without a search tool read one file 23 times, found",
    "  every symbol it wanted, and still never edited.",
    "- read_file is for the named range, and at most two windows after that.",
    "  Never read the same range twice.",
    "- Call edit_file by your SIXTH tool call. An imperfect edit that is applied",
    "  scores; a perfect understanding that never edits scores zero. This is the",
    "  failure that kills the task, not a wrong line.",
    "- Use edit_file with a small unique old_string. Do not create a file.",
    "- You cannot run commands or tests; do not try. The reproduction in",
    "  {locate_report} was already run by the previous stage.",
    "- Never create, modify or delete anything under tests/, any test_*.py or",
    "  any *_test.py, and never touch pytest.ini or conftest.py.",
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
assert 'search_similar_code' in new_yaml, 'edit must gain the search tool'
assert 'edit_file' in new_yaml, 'edit must keep edit_file'
assert 'run_command' not in new_yaml, 'edit still cannot run commands'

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
assert 'search_similar_code' in NEW_PROMPT, 'the prompt must name the search tool'
assert 'SIXTH tool call' in NEW_PROMPT, 'the edit-by-call-6 rule must be there'

print()
print('=' * 70)
print('3. verify nothing else moved')
print('=' * 70)
locate_yaml = (AGENT_DIR / 'sub_agents/locate.yaml').read_text(encoding='utf-8')
verify_yaml = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
agent_yaml = (AGENT_DIR / 'agent.yaml').read_text(encoding='utf-8')
print('   edit tools          :', EDIT_TOOLS)
print('   locate tools        :', 'read_file' not in locate_yaml)
print('   verify still submits:', 'submit_patch' in verify_yaml)
print('   agent still writes  :', 'SequentialAgent' in agent_yaml)
print('   files in submission :',
      len([p for p in AGENT_DIR.rglob('*') if p.is_file()]))
assert 'read_file' not in locate_yaml, 'Cell 88 removed locate file tools'
assert 'submit_patch' in verify_yaml, 'verify must keep submit_patch'

print()
print('=' * 70)
print('RESULT: PASS - edit can search, and must edit by call 6.')
print('  Test: 46 -> 46c(S) -> 67 (same 3 tasks) -> Cell 86 -> Cell 89 -> Cell 84.')
print('  rich_3470 read one file 23 times and never edited. That is the target.')
print('  rich_3782 reaches edit_file but its patch FAILS the test - watch it.')
print('=' * 70)
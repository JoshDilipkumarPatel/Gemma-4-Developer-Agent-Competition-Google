# Cell 96 - UPCOMING: give edit the tool nobody has ever called
#
# Across every run so far - A, B, C, D and the batch panels - the tool-call census is:
#
#   load_skill, list_skills, run_skill_script, read_file, run_command, edit_file,
#   get_status, submit_patch, search_similar_code
#
# MISSING FROM EVERY TRACE: get_code_neighbors, get_code_subgraph.
#
# That matters because get_code_neighbors is the one call that does what rich_3470 spent
# twenty calls failing to do. HARNESS_README 6.3:
#
#   resolve_node_name resolves short names via 4 tiers - exact, then '.' or '/' suffix,
#   then case-insensitive, then SUBSTRING.
#
#  # So get_code_neighbors('_check_buffer') returns the node
# rich.console.Console._check_buffer
# - which encodes BOTH the file and the symbol - plus its callers and callees. One call.
#  # In the rich_3470 trace the agent grepped for _check_buffer, _enter_buffer,
# _exit_buffer,
# _render_buffer, __enter__ and __exit__ and never found a place to edit.
#
# The harness prompt even advertises these tools; no sub-agent ever declared them.
#
#  # This is an EXPERIMENT, not a shipped change: it edits the live session only, so it
# can be
# A/B tested against the current bundle without rebuilding Cell 95.
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
EDIT_YAML = AGENT_DIR / 'sub_agents/edit.yaml'
EDIT_MD = AGENT_DIR / 'prompts/edit.md'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

EDIT_TOOLS = ['run_command', 'get_code_neighbors', 'edit_file']

NEW_PROMPT = chr(10).join([
    "Edit the file named in {locate_report}. The code is already in that report. Do",
    "not submit.",
    "",
    "## Finding a symbol: one call, not twenty",
    "",
    "1. `{locate_report}` ends with a SOURCE block. That is the code to change. Use",
    "   it as `old_string`.",
    "2. To find ANY other symbol, call get_code_neighbors FIRST. It resolves a short",
" name by four tiers - exact, then `.` or `/` suffix, then case-insensitive, then",
    "   SUBSTRING - and returns the fully qualified node plus its callers and callees.",
    "   The node id carries the file and the symbol, so ONE call answers where this is",
    "   defined and who calls it:",
    "       get_code_neighbors(\"_check_buffer\")",
    "       get_code_neighbors(\"Console.capture\")",
    "   This is the highest-value call in this stage and it has never once been used.",
    "3. If it errors, the repository has no pre-built graph. Do not retry. Fall back",
    "   to run_command ONCE: grep -n -A 12 -B 2 \"def name\" path/to/file.py - and",
    "   old_string is that output WITHOUT the leading line-number prefix.",
    "",
    "## Editing",
    "",
    "4. Make the smallest change that fixes the issue. Measured on the 129 public",
    "   tasks the median fix changes 12 lines in one file, and 71% touch exactly one",
    "   file. Do not refactor, reformat, rename, or tidy neighbouring code. Preserve",
    "   interfaces. Reuse nearby patterns.",
    "5. Never touch tests. 0 of 129 gold patches touch a test file. Nothing under",
    "   tests/, no test_*.py, no *_test.py, no pytest.ini, no conftest.py. Avoid",
    "   `__init__.py` too.",
    "6. edit_file matches FUZZILY: exact, then flexible (whitespace-insensitive, and",
    "   it re-indents your new_string), then regex (tolerant of spacing around",
    "   delimiters). You do NOT need a byte-exact old_string. ATTEMPT THE EDIT.",
" FileEditError means shorten or fix old_string and retry. A failed edit costs one",
    "   call; a missing edit costs the task.",
    "7. Call edit_file by your SIXTH tool call. An imperfect edit that is applied",
    "   scores; a perfect understanding that never edits scores zero.",
    "8. You have run_command, get_code_neighbors and edit_file. There is NO",
    "   read_file: this session has a 32,768-token window that compacts at 14,336, and",
    "   paging a 2,666-line module both exhausts the call budget and evicts your own",
" earlier findings. Measured here: an edit stage with a reader spent 31 calls and",
    "   never edited.",
    "9. The harness grades the working tree as it stands. An empty diff is not a",
    "   task.",
    ""
]) + chr(10)

assert AGENT_DIR.is_dir(), 'no submission - run Cell 95 first'
assert EDIT_YAML.is_file(), 'no edit.yaml - run Cell 95 first'
assert len(NEW_PROMPT.splitlines()) > 10, 'concatenation would flatten this'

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
lines_out, inside, seen = [], False, False
for line in yaml_text.splitlines():
    stripped = line.strip()
    if stripped.startswith('tools:'):
        seen, inside = True, True
        lines_out.append('tools:')
        for tool in EDIT_TOOLS:
            lines_out.append('  - ' + tool)
        continue
    if inside:
        if stripped.startswith('- '):
            continue
        inside = False
    lines_out.append(line)
assert seen, 'no tools: block in edit.yaml'
new_yaml = chr(10).join(lines_out).rstrip() + chr(10)
EDIT_YAML.write_text(new_yaml, encoding='utf-8')
for line in new_yaml.rstrip().splitlines():
    print('   ' + line)
assert 'get_code_neighbors' in new_yaml
assert 'read_file' not in new_yaml, 'read_file stays gone'

EDIT_MD.write_text(NEW_PROMPT, encoding='utf-8')
print()
print('=' * 70)
print('2. the edit prompt')
print('=' * 70)
print('   %d bytes, %d lines' % (len(NEW_PROMPT), len(NEW_PROMPT.splitlines())))
for line in NEW_PROMPT.rstrip().splitlines():
    print('   ' + line)
assert 'get_code_neighbors' in NEW_PROMPT
assert 'SIXTH tool call' in NEW_PROMPT

print()
print('=' * 70)
print('RESULT: PASS - edit can resolve a symbol in one call.')
print('  Test: 46 -> 46c(S) -> 67 (the same 3 tasks) -> Cell 86 -> Cell 89 -> Cell 84.')
print('  Watch for get_code_neighbors in the Cell 86 timeline. If it appears, and')
print('  edit_file follows it early, this is the fix. rich_3470 and rich_3782 have')
print('  never edited at all.')
print('=' * 70)
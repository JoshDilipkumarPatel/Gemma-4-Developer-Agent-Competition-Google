"""Prompt <-> tool <-> payload contract checker. CPU only, no GPU.

A prompt drifts away from the tools it has and the payload it receives. That drift is
silent: the agent is told about a tool it cannot call, or asked for a field that no
longer exists, and the only symptom is a task that dies 4.5 minutes later.

Three checks, all static:

  1. INCLUDE    every !include resolves
  2. TOOLS      every tool a prompt names is declared by that agent, and every declared
                tool is either named or explicitly denied. A tool named but not declared
                is the worst case: the model will try to call it and lose the turn.
  3. PAYLOAD    every field SKILL.md documents actually appears in the script output
"""
import pathlib
import re
import sys

BUNDLE = pathlib.Path(__file__).resolve().parents[1] / 'submission/current'
KNOWN = ['read_file', 'edit_file', 'write_file', 'run_command', 'submit_patch',
         'get_status', 'search_similar_code', 'get_code_neighbors', 'get_code_subgraph']
DENY = ('no ', 'not ', 'cannot', "can't", 'without', 'never', 'do not', 'instead of')
problems = []
warnings = []


def load(path):
    return path.read_text(encoding='utf-8')


def includes(path):
    """Every !include target in a yaml file, as paths."""
    out = []
    for line in load(path).splitlines():
        if '!include' in line:
            out.append(line.split('!include')[-1].strip())
    return out


def declared_tools(path):
    tools, inside = [], False
    for line in load(path).splitlines():
        stripped = line.strip()
        if stripped.startswith('tools:'):
            inside = True
            continue
        if inside:
            if stripped.startswith('- '):
                tools.append(stripped[2:].strip())
            elif stripped and not stripped.startswith('#'):
                inside = False
    return tools


def mentions(text, tool):
    """(named, denied) - is the tool spoken about, and is it denied nearby?"""
    named = denied = False
    for line in text.splitlines():
        if tool not in line:
            continue
        named = True
        low = line.lower()
        if any(d in low for d in DENY):
            denied = True
    return named, denied


print('=' * 74)
print('1. INCLUDE - does every !include resolve?')
print('=' * 74)
for yaml_file in sorted(BUNDLE.rglob('*.yaml')):
    for target in includes(yaml_file):
        resolved = (yaml_file.parent / target).resolve()
        ok = resolved.is_file()
        if not ok:
            problems.append('%s -> !include %s does not resolve' % (yaml_file.name, target))
        print('  %-24s -> %-34s %s' % (yaml_file.name, target, 'OK' if ok else 'MISSING'))

print()
print('=' * 74)
print('2. TOOLS - does each prompt match the tools its agent declares?')
print('=' * 74)
for yaml_file in sorted((BUNDLE / 'sub_agents').glob('*.yaml')):
    tools = declared_tools(yaml_file)
    inc = includes(yaml_file)
    if not inc:
        continue
    prompt_file = (yaml_file.parent / inc[0]).resolve()
    if not prompt_file.is_file():
        continue
    prompt = load(prompt_file)
    print()
    print('  %s  declares: %s' % (yaml_file.name, tools or '(none - skill only)'))
    for tool in KNOWN:
        named, denied = mentions(prompt, tool)
        if named and tool not in tools and not denied:
            problems.append('%s names %s but does not declare it' % (yaml_file.name, tool))
            print('    FAIL  names %-20s but does NOT declare it' % tool)
        elif named and tool not in tools and denied:
            print('    ok    denies %-18s (not declared, correctly denied)' % tool)
        elif named and tool in tools:
            print('    ok    names %-18s and declares it' % tool)
        elif not named and tool in tools:
            warnings.append('%s declares %s but never mentions it' % (yaml_file.name, tool))
            print('    warn  declares %-15s but the prompt never mentions it' % tool)
    if not tools and not re.search(r'skill', prompt, re.I):
        problems.append('%s declares no tools and the prompt never mentions the skill' % yaml_file.name)

print()
print('=' * 74)
print('3. PAYLOAD - does SKILL.md document fields the script actually returns?')
print('=' * 74)
skill_md = load(BUNDLE / 'skills/repo-scout/SKILL.md')
script = load(BUNDLE / 'skills/repo-scout/scripts/locate.py')
fields = sorted(set(re.findall(r'`(candidates\[\]?\.?\w*|symbols\[\]?\w*|how_to_use)\[\]?`', skill_md)))
for field in fields:
    leaf = field.split('.')[-1].rstrip('[]')
    in_script = (('"%s"' % leaf) in script) or (leaf in script)
    if not in_script:
        problems.append('SKILL.md documents %s but the script never emits it' % field)
    print('  %-22s %s' % (field, 'OK' if in_script else 'NOT IN SCRIPT'))
for required in ('"source"', '"enclosing"', '"outline"', '"how_to_use"'):
    if required not in script:
        problems.append('the script does not emit %s' % required)

print()
print('=' * 74)
print('4. PROMPT STAPLES - properties every prompt in this pipeline needs')
print('=' * 74)
checks = [
    ('prompts/locate.md', 'SOURCE:', 'locate must demand the source block'),
    ('prompts/locate.md', 'no read_file', 'locate must say it cannot read'),
    ('prompts/edit.md', '{locate_report}', 'edit must read the locate report'),
    ('prompts/edit.md', 'grep', 'edit must be told grep is its reader'),
    ('prompts/verify.md', 'submit_patch', 'verify must submit'),
    ('prompts/verify.md', 'get_status', 'verify must check the clock first'),
]
for rel, needle, why in checks:
    text = load(BUNDLE / rel)
    ok = needle in text
    if not ok:
        problems.append('%s is missing %r (%s)' % (rel, needle, why))
    print('  %-20s %-18s %s' % (rel, needle, 'OK' if ok else 'MISSING'))

print()
print('=' * 74)
if problems:
    print('CONTRACT FAILED - %d problem(s)' % len(problems))
    for item in problems:
        print('  -', item)
else:
    print('CONTRACT OK - every prompt matches its tools and its payload')
for item in warnings:
    print('  warn:', item)
print('=' * 74)
sys.exit(1 if problems else 0)
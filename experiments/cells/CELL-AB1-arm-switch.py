# Cell AB1 - ARM SWITCH + FINGERPRINT. Run once before each panel.
#
#   ARM = "A"   the ORIGINAL: 3-stage SequentialAgent + repo-scout skill, NO LoRA.
#               It is what scored 0.17 on 2026-10-11. Restore it from the attached
#               dataset with Cell 90 of gamma-mr-not-gamer (10), which asserts
#               SequentialAgent + sub_agents/locate.yaml before it copies.
#
#   ARM = "B"   the CURRENT: one LlmAgent + the skill's source field, no shell.
#               Never scored. Reach it by running Cell E1 of v6 (11): it rewrites
#               agent.yaml to a single agent, and cells E3/E5 then patch the skill
#               and the prompt.
#
# This cell does NOT install anything. It checks that the tree on disk is the arm you
# claim, records a sha256 of every file, and refuses to continue if the two trees are
# indistinguishable - because a panel run that silently tested the same tree twice is
# worse than no panel at all.
#
# Output: /kaggle/working/tree_<ARM>.json
import hashlib
import json
import pathlib

ARM = "A"          # <- "A" or "B"
assert ARM in ("A", "B"), "ARM must be 'A' or 'B'"

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
WORKING = pathlib.Path('/kaggle/working')
assert (AGENT_DIR / 'agent.yaml').is_file(), 'no agent.yaml - install a tree first'

root = (AGENT_DIR / 'agent.yaml').read_text(encoding='utf-8')
files = sorted(p.relative_to(AGENT_DIR).as_posix()
               for p in AGENT_DIR.rglob('*') if p.is_file())
sha = {}
for rel in files:
    sha[rel] = hashlib.sha256((AGENT_DIR / rel).read_bytes()).hexdigest()

# ---- which tree is this, really? ----
two_stage = 'sub_agents' in root and 'config_path' in root
one_agent = 'LlmAgent' in root and 'sub_agents' not in root
has_shell = 'run_command' in root
prompt = (AGENT_DIR / 'prompts/edit.md')
prompt_text = prompt.read_text(encoding='utf-8') if prompt.is_file() else ''

print('=' * 78)
print('ARM', ARM)
print('=' * 78)
print('  files            :', len(files))
print('  agent class      :', 'LlmAgent (one agent)' if one_agent else
                             ('SequentialAgent (multi-stage)' if two_stage else '?'))
print('  run_command      :', 'declared' if has_shell else 'not declared')
print('  edit prompt      :', len(prompt_text), 'bytes')
print('  skill files      :', sum(1 for f in files if f.startswith('skills/')))
print('  sub-agent files  :', sum(1 for f in files if f.startswith('sub_agents/')))

# ARM A is the attached dataset, which carries sub_agents/locate.yaml -> the multi-stage
# tree. ARM B is cell E1, which rewrites agent.yaml to a single LlmAgent.
EXPECT = {
    'A': {'one_agent': False,
          'why': 'the ORIGINAL (multi-stage), restored by Cell 44c'},
    'B': {'one_agent': True,  'why': 'the CURRENT (one agent), rewired by Cell E1'},
}
want = EXPECT[ARM]
ok = (one_agent == want['one_agent'])
print()
print('  expected for ARM %s: %s' % (ARM, want['why']))

# the two arms must not be the same tree, or the panel cannot tell us anything
other = 'B' if ARM == 'A' else 'A'
other_path = WORKING / ('tree_%s.json' % other)
if other_path.is_file():
    previous = json.loads(other_path.read_text(encoding='utf-8'))
    shared = set(sha) & set(previous['files'])
    identical = sum(1 for rel in shared if sha[rel] == previous['files'][rel])
    print('  also in ARM %s: %d of %d identical' % (other, identical, len(shared)))
    if set(sha) == set(previous['files']) and identical == len(shared):
        raise SystemExit('STOP: this tree is byte-identical to ARM %s. '
                         'Switching arms did nothing.' % other)
else:
    print('  (ARM %s not recorded yet)' % other)

if not ok:
    print()
    print('  !! the tree does not look like ARM', ARM)
    print('     ARM A needs Cell 44c (restore from the attached dataset)')
    print('     ARM B needs Cell E1 (rewire to the one-agent tree)')
    raise SystemExit('wrong tree for this arm')

for group in ('sub_agents/', 'skills/', 'prompts/', 'configs/'):
    marked = [f for f in files if f.startswith(group)]
    if marked:
        print('  %-12s %s' % (group, ', '.join(m.split('/')[-1] for m in marked)))

(WORKING / ('tree_%s.json' % ARM)).write_text(
    json.dumps({'arm': ARM, 'files': sha, 'agent_yaml': root,
                'prompt_bytes': len(prompt_text)}, indent=1), encoding='utf-8')

print()
print('RESULT: ARM %s fingerprinted -> %s' % (ARM, WORKING / ('tree_%s.json' % ARM)))
print('NEXT: run Cell 67, then Cell AB2 to archive these results under arm %s.' % ARM)
print('=' * 78)

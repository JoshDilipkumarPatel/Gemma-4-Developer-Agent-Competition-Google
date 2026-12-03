# Cell 100 - READ what the agent is actually told. Plain text, no base64.
#
# Cell 95 carries the bundle as compressed base64, which is why it looks unreadable. The
# only reason it is wrapped is transport: pasting raw text containing quotes and
# backslashes through a message breaks cells, and it broke ours three times. The bytes
# inside are ordinary Markdown and YAML.
#
# This cell prints every installed file and checks it against the shipped sha, so
# you can read exactly what the agent is told and confirm the revision.
#
# Read-only. It changes nothing.
import hashlib
import pathlib

ROOT = pathlib.Path('/kaggle/working/submission')
LINE = '=' * 78

# first 16 characters of each sha256, enough to detect any change
SHIPPED = {
    "prompts/locate.md": "4b561dcc920fd964",
    "prompts/edit.md": "2d4ae620d4bba00b",
    "prompts/verify.md": "d7e5b8b110a7050f",
    "skills/repo-scout/SKILL.md": "8c6d10e34665f38e",
    "skills/repo-scout/scripts/locate.py": "7f6f45d5d7f91581",
    "agent.yaml": "ae5e6eaea9f2fe50",
    "configs/sampling.yaml": "6ae9cdb51ad4d837",
    "configs/sampling-locate.yaml": "c145809aa4cf5dd6",
    "eval_config.yaml": "273786aeb3a26a58",
    "sub_agents/locate.yaml": "d4603ccc4608f344",
    "sub_agents/edit.yaml": "c674b6a6d11db5e1",
    "sub_agents/verify.yaml": "822ea065a84f0b3e",
}

SHOW_TEXT = (
    'prompts/locate.md',
    'prompts/edit.md',
    'prompts/verify.md',
    'sub_agents/locate.yaml',
    'sub_agents/edit.yaml',
    'sub_agents/verify.yaml',
    'agent.yaml',
    'configs/sampling.yaml',
    'configs/sampling-locate.yaml',
    'eval_config.yaml',
    'skills/repo-scout/SKILL.md',
)

print(LINE)
print('what the agent is told')
print(LINE)
missing, altered = [], []
for rel, expected in sorted(SHIPPED.items()):
    path = ROOT / rel
    if not path.is_file():
        missing.append(rel)
        print('  %-40s MISSING' % rel)
        continue
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()[:16]
    if got != expected:
        altered.append(rel)
    print('  %-40s %6d bytes  %s' % (rel, len(raw),
                                     'ok' if got == expected else 'CHANGED'))

print()
for rel in SHOW_TEXT:
    path = ROOT / rel
    if not path.is_file():
        continue
    print()
    print('=' * 78)
    print(rel)
    print('=' * 78)
    print(path.read_text(encoding='utf-8').rstrip())

print()
print(LINE)
if missing:
    print('MISSING:', missing, '- run Cell 95')
elif altered:
    print('CHANGED since the bundle was built:', altered)
    print('  If you edited one of these on purpose, that IS the agent behaviour now.')
    print('  Re-run Cell 95 to put the shipped version back.')
else:
    print('All 12 files match the shipped revision.')
print(LINE)

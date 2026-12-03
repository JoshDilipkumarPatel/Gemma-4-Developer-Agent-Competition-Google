# Cell 83 - two configs: normalise the base, then give LOCATE a lean budget
#
# Why this and not retrieval. In run C the retriever fired 20/20 and put the gold file
# in the top ten on every task, top five on 19/20. Retrieval has no headroom left.
# What is left is the clock: 9 of 20 tasks died with NO PATCH.
#
# The constraint is SECONDS PER CALL, not the call cap:
#   the deaths used 13.3 of 30 calls and burned the full 4.5 minutes
#   mean 27.1 s/call, while 30 calls inside 270 s needs 9.0 s/call
# The locate stage generates the longest thought blocks, so it sets that rate.
#
# TWO jobs, in this order:
#   1. NORMALISE configs/sampling.yaml. Cell 44e rewrites it with the old values
#      (thinking_level: medium, thinking_budget 2048, max_output_tokens 8192).
#      HARNESS_README 147-149: on the vLLM OpenAI endpoint OMIT thinking_level -
#      it maps to reasoning_effort and litellm.drop_params discards it silently -
#      and use thinking_budget 4096 with max_output_tokens 16384 (line 663).
#   2. DERIVE configs/sampling-locate.yaml from the normalised base, at a lean budget.
#      Every sub_agent has its own generate_content_config, so locate runs cheap while
#      edit and verify keep the full one.
#
# Idempotent. Backups go OUTSIDE the submission - a stray file inside it zeroed a run.
import hashlib
import pathlib
import shutil
import time

AGENT_DIR = pathlib.Path('/kaggle/working/submission')
LOCATE_YAML = AGENT_DIR / 'sub_agents/locate.yaml'
BASE_CFG = AGENT_DIR / 'configs/sampling.yaml'
LOCATE_CFG = AGENT_DIR / 'configs/sampling-locate.yaml'
BACKUP_DIR = pathlib.Path('/kaggle/working/_backups')

BASE_BUDGET = 4096          # the documented default for this endpoint
BASE_MAX_OUTPUT = 16384     # the organiser's pairing (README line 663)
LOCATE_BUDGET = 1024        # was 4096 - roughly halves seconds per call
LOCATE_MAX_OUTPUT = 4096    # locate replies with a short report, not a patch

assert AGENT_DIR.is_dir(), 'no submission - run Cell 44e first'
assert LOCATE_YAML.is_file(), 'no locate.yaml - run Cell 44e first'
assert BASE_CFG.is_file(), 'no configs/sampling.yaml - run Cell 44e first'

# HARD DEPENDENCY ON CELL 81. A panel run with a broken skill measures a grep agent,
# and that has already wasted two full batches - the 3-task batch showed no change and
# the 5-task batch appeared to regress, purely because locate.py was still the original
# 16,328-byte revision whose line 74 is a SyntaxError.
SHIPPED_SHA = '2962364cb055aaafe007ea0706e0411fb6e984ea6c5afd1908647db3ba0d80a2'
SKILL_PY = AGENT_DIR / 'skills/repo-scout/scripts/locate.py'
if SKILL_PY.is_file():
    skill_raw = SKILL_PY.read_bytes()
    skill_sha = hashlib.sha256(skill_raw).hexdigest()
    if skill_sha != SHIPPED_SHA:
        raise SystemExit(
            'locate.py is %d bytes, sha %s - NOT the shipped revision (needs %s).\n'
            'Run Cell 81 first. With this skill a panel measures grep, not retrieval.'
            % (len(skill_raw), skill_sha[:16], SHIPPED_SHA[:16]))
    print('skill guard: shipped revision confirmed', skill_sha[:16])
    print('              payload returns symbol SOURCE:',
          b'"source": text' in skill_raw)
else:
    raise SystemExit('no skills/repo-scout/scripts/locate.py - run Cell 81 first')

ALLOWED = {'.yaml', '.yml', '.md', '.txt', '.py', '.json', '.safetensors'}
strays = [p.relative_to(AGENT_DIR).as_posix() for p in AGENT_DIR.rglob('*')
          if p.is_file() and p.suffix not in ALLOWED]
assert not strays, 'remove these first: %s' % strays

BACKUP_DIR.mkdir(parents=True, exist_ok=True)
stamp = time.strftime('%H%M%S')
shutil.copy2(BASE_CFG, BACKUP_DIR / ('sampling.yaml.' + stamp))
shutil.copy2(LOCATE_YAML, BACKUP_DIR / ('locate.yaml.' + stamp))
print('backups written to', BACKUP_DIR)


def normalise(text, budget, max_output):
    """Rewrite the two budget fields and DROP thinking_level entirely."""
    out = []
    seen_budget = seen_output = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith('thinking_level:'):
            continue
        if stripped.startswith('max_output_tokens:'):
            out.append('max_output_tokens: %d' % max_output)
            seen_output = True
        elif stripped.startswith('thinking_budget:'):
            out.append('  thinking_budget: %d' % budget)
            seen_budget = True
        else:
            out.append(line)
    if not seen_output:
        out.append('max_output_tokens: %d' % max_output)
    if not seen_budget:
        out.append('thinking_config:')
        out.append('  thinking_budget: %d' % budget)
        out.append('  include_thoughts: true')
    return chr(10).join(out).rstrip() + chr(10)


original = BASE_CFG.read_text(encoding='utf-8')
print()
print('=' * 70)
print('1. base config, as Cell 44e left it')
print('=' * 70)
for line in original.strip().splitlines():
    print('   ' + line)

base_text = normalise(original, BASE_BUDGET, BASE_MAX_OUTPUT)
BASE_CFG.write_text(base_text, encoding='utf-8')
print()
print('   -> normalised (edit and verify use this)')
for line in base_text.strip().splitlines():
    print('   ' + line)
assert 'thinking_level' not in base_text, 'thinking_level must be omitted on vLLM'
assert 'thinking_budget: %d' % BASE_BUDGET in base_text
assert 'max_output_tokens: %d' % BASE_MAX_OUTPUT in base_text

locate_text = normalise(base_text, LOCATE_BUDGET, LOCATE_MAX_OUTPUT)
LOCATE_CFG.write_text(locate_text, encoding='utf-8')
print()
print('=' * 70)
print('2. locate config (new)')
print('=' * 70)
for line in locate_text.strip().splitlines():
    print('   ' + line)
assert 'thinking_level' not in locate_text
assert 'thinking_budget: %d' % LOCATE_BUDGET in locate_text
assert 'max_output_tokens: %d' % LOCATE_MAX_OUTPUT in locate_text

print()
print('=' * 70)
print('3. point locate.yaml at it')
print('=' * 70)
new_yaml = LOCATE_YAML.read_text(encoding='utf-8')
if 'sampling-locate.yaml' not in new_yaml:
    for old in ('../configs/sampling.yaml', 'configs/sampling.yaml'):
        if old in new_yaml:
            new_yaml = new_yaml.replace(old, '../configs/sampling-locate.yaml')
            break
if 'sampling-locate.yaml' not in new_yaml:
    raise SystemExit('no generate_content_config include in locate.yaml')
LOCATE_YAML.write_text(new_yaml, encoding='utf-8')
for line in new_yaml.strip().splitlines():
    print('   ' + line)

print()
print('=' * 70)
print('4. verify')
print('=' * 70)
includes = [l for l in new_yaml.splitlines() if 'generate_content_config' in l]
target = includes[0].split('!include')[-1].strip() if includes else ''
resolved = (LOCATE_YAML.parent / target).resolve()
edit_text = (AGENT_DIR / 'sub_agents/edit.yaml').read_text(encoding='utf-8')
verify_text = (AGENT_DIR / 'sub_agents/verify.yaml').read_text(encoding='utf-8')
print('   locate include resolves to :', resolved.name)
print('   that file exists           :', resolved.is_file())
print('   base   budget / max output : %d / %d' % (BASE_BUDGET, BASE_MAX_OUTPUT))
print('   locate budget / max output : %d / %d' % (LOCATE_BUDGET, LOCATE_MAX_OUTPUT))
print('   edit   still on base       :', 'sampling-locate' not in edit_text)
print('   verify still on base       :', 'sampling-locate' not in verify_text)
print('   thinking_level anywhere    :',
      'thinking_level' in base_text or 'thinking_level' in locate_text)
assert resolved.is_file() and resolved.resolve() == LOCATE_CFG.resolve()
assert 'sampling-locate' not in edit_text, 'edit must keep the full budget'
assert 'sampling-locate' not in verify_text, 'verify must keep the full budget'

print()
print('=' * 70)
print('RESULT: PASS')
print('  locate : thinking_budget %d' % LOCATE_BUDGET)
print('  edit   : thinking_budget %d' % BASE_BUDGET)
print('  verify : thinking_budget %d' % BASE_BUDGET)
print('  thinking_level is gone from every config.')
print('  Measure: Cell 46 -> 46c(S) -> 67 (3-task batch) -> Cell 84.')
print('  Baseline run C: resolved 3, deaths 9, gold rank1 55%.')
print('=' * 70)
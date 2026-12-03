# Cell 82 - resolve MODEL_PATH and AGENT_DIR by CONTENT. Run this right before Cell 46.
#
# WHY THIS EXISTS. Cell 46 opens with `model=str(MODEL_PATH)`, and MODEL_PATH is bound by
# Cell 45 - a different cell, further up the notebook. That makes Cell 46 depend on an
# invisible prerequisite: if Cell 45 was skipped, or failed, or ran before a kernel
# restart, Cell 46 raises `NameError: name 'MODEL_PATH' is not defined` and nothing says why.
#
# This cell removes the dependency. It scans /kaggle/input for the checkpoint instead of
# of naming a path, scores every hit (w4a16 +4, qat +2), and asserts that what
# it found is really the quantised variant. Run it before Cell 46 every session.
#
# It also re-binds AGENT_DIR, so nothing here depends on an earlier cell either.
import json
import pathlib

ROOT = pathlib.Path('/kaggle/input')
AGENT_DIR = pathlib.Path('/kaggle/working/submission')
LINE = '=' * 70


def model_candidates():
    """Every directory holding a config.json AND weights, ranked for this task."""
    hits = []
    for base in (ROOT / 'models', ROOT):
        if not base.is_dir():
            continue
        for cfg in base.rglob('config.json'):
            d = cfg.parent
            text = str(d).lower()
            if 'gemma-4' not in text and 'gemma4' not in text:
                continue
            if '31b' not in text:
                continue
            weights = list(d.glob('*.safetensors')) + list(d.glob('*.bin'))
            if not weights:
                continue
            score = 0
            if 'w4a16' in text:
                score += 4
            if 'qat' in text:
                score += 2
            hits.append((score, d, len(weights)))
        if hits:
            break
    hits.sort(key=lambda h: (-h[0], len(str(h[1]))))
    return hits


print(LINE)
print('resolving MODEL_PATH by content')
print(LINE)
candidates = model_candidates()
for score, folder, count in candidates[:6]:
    print('   score %d  %2d weights  %s' % (score, count, folder))
if not candidates:
    print('   nothing found. Attach: Add Input -> Models -> google/gemma-4 ->')
    print('   gemma-4-31b-it-qat-w4a16-ct (Other, version 2), then restart.')
    raise SystemExit('no gemma-4 checkpoint with weights under /kaggle/input')

MODEL_PATH = candidates[0][1]
AGENT_DIR = AGENT_DIR.resolve()
print()
print('MODEL_PATH :', MODEL_PATH)
print('AGENT_DIR  :', AGENT_DIR)

config = json.loads((MODEL_PATH / 'config.json').read_text(encoding='utf-8'))
quant = config.get('quantization_config') or {}
weights = sorted(p.name for p in MODEL_PATH.glob('*.safetensors'))
print('arch       :', config.get('model_type'))
print('quant      :', quant.get('quant_method'), quant.get('format'))
print('weights    :', len(weights), 'file(s), e.g.', weights[:1])
print('is w4a16   :', 'w4a16' in str(MODEL_PATH).lower())

assert (MODEL_PATH / 'config.json').is_file(), 'config.json missing'
assert quant.get('quant_method'), 'this checkpoint is not quantised - wrong variant'
assert weights, 'no .safetensors weights in the checkpoint'
assert AGENT_DIR.is_dir(), 'submission/ is missing - run Cell 44c/44e, then Cell 95'
print()
print('OK - Cell 46 can now use MODEL_PATH and AGENT_DIR. Run Cell 46 next.')
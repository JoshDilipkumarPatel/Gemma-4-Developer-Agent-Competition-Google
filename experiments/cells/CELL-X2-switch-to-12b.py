# Cell X2 - SWITCH THE AGENT TO THE 12B. Corrected against the 2026-10-21 README.
#
# WHAT I HAD WRONG (from the stale README shipped in the competition data):
#
#   wrong name : gemma-4-12b-it          ->  it is CLI-ONLY, not submittable
#   right name : gemma-4-12b-it-qat-w4a16-ct
#   wrong size : I looked for >= 20 GB   ->  the real one is ~6-8 GB (W4A16 INT4)
#   missed     : it needs --hf-overrides to serve at all
#
# The four submittable models are only these (README 3.1):
#
#   gemma-4-31b-it-qat-w4a16-ct   ~16-18 GB
#   gemma-4-12b-it-qat-w4a16-ct   ~6-8 GB
#   gemma-4-e4b-it-qat-w4a16-ct   ~3-4 GB
#   gemma-4-e2b-it-qat-w4a16-ct   ~2-3 GB
#
# The bf16 names (gemma-4-12b-it and friends) are registered for LOCAL CLI ONLY.
#
# NEVER raises. Reports and leaves the tree untouched.
import importlib.util
import pathlib

USE_12B = True
MODEL_NAME = 'gemma-4-12b-it-qat-w4a16-ct'
MIN_GB = 4.0
MAX_GB = 14.0
AGENT_DIR = pathlib.Path('/kaggle/working/submission')
INPUT = pathlib.Path('/kaggle/input')

# the flag the scorer passes for this model (README 3.1, MODEL_VLLM_EXTRA_ARGS)
HF_OVERRIDES = {'architectures': ['Gemma4ForCausalLM'], 'model_type': 'gemma4'}

env_problems = []
model_problems = []

print('=' * 74)
print('Cell X2 - model switch')
print('=' * 74)

if not USE_12B:
    print('USE_12B = False  ->  tree left on the 31B. Nothing changed.')
    print('That is the run worth doing first: the 0.17 baseline is a 31B, so it is')
    print('the apples-to-apples test of the skill fix by itself.')
    print('=' * 74)
elif not AGENT_DIR.is_dir():
    print('FAILED: no submission at', AGENT_DIR)
    print('  run Cell 44c, Cell 44d and Cell 44e first.')
    print('=' * 74)
else:
    print()
    print('[1/3] environment')
    for module in ('swegemma', 'adk_submission', 'vllm'):
        present = importlib.util.find_spec(module) is not None
        print('   %-16s %s' % (module, 'importable' if present else 'MISSING'))
        if not present:
            env_problems.append(module + ' is missing')
    if env_problems:
        print('   -> Cell 46 needs adk_submission, Cell 67 needs swegemma.evaluate.')
        print('      Neither can run without them, whatever the model is.')

    print()
    print('[2/3] is', MODEL_NAME, 'allowed?')
    try:
        from swegemma.config import ALLOWED_MODEL_NAMES as ALLOWED
        allowed = sorted(ALLOWED)
        print('   ALLOWED_MODEL_NAMES:', allowed)
        if MODEL_NAME not in allowed:
            model_problems.append(MODEL_NAME + ' is not in ALLOWED_MODEL_NAMES')
    except Exception as error:
        print('   could not read it:', type(error).__name__)
        print('   falling back to README 3.1: the four -qat-w4a16-ct models')

    print()
    print('[3/3] 12B checkpoint on disk')

    def weights_bytes(folder):
        total = 0
        for path in pathlib.Path(folder).glob('*.safetensors'):
            total += path.stat().st_size
        return total

    found = []
    for config in INPUT.rglob('config.json'):
        folder = config.parent
        text = str(folder).lower()
        if '12b' not in text:
            continue
        size = weights_bytes(folder)
        if size > 0:
            found.append({'path': str(folder), 'gb': size / 2**30, 'name': folder.name})

    if not found:
        print('   NONE attached')
    for row in sorted(found, key=lambda r: -r['gb']):
        ok = MIN_GB <= row['gb'] <= MAX_GB
        print('   %6.2f GB  %-8s %s' % (row['gb'], 'OK' if ok else 'skip', row['path'][-58:]))

    usable = [r for r in found if MIN_GB <= r['gb'] <= MAX_GB]
    if not usable:
        model_problems.append('no 12B in the %.0f-%.0f GB band' % (MIN_GB, MAX_GB))

    print()
    if env_problems or model_problems:
        print('=' * 74)
        print('FAILED - nothing was changed. The tree is still whatever it was.')
        print('=' * 74)
        for item in env_problems + model_problems:
            print('  *', item)
        if env_problems:
            print()
            print('  THE ENVIRONMENT IS NOT SET UP. Cell 44, then RESTART, then:')
            print('      import swegemma; print(swegemma.__file__)')
        if model_problems:
            print()
            print('  TO ATTACH THE 12B:')
            print()
            print('      Add Input -> Models -> google/gemma-4')
            print('                -> other -> gemma-4-12b-it-qat-w4a16-ct')
            print()
            print('    It is a W4A16 INT4 build, about 6-8 GB. NOT the bf16')
            print('    gemma-4-12b-it (CLI only, ~24 GB) and NOT the truncated')
            print('    2.9 GB qat-q4_0-unquantized.')
            print()
            print('    The competition model gemma-4-31b-it-qat-w4a16-ct lives at')
            print('    /kaggle/input/models/google/gemma-4/other/... so check that')
            print('    same parent for the 12B.')
        print()
        print('  MEANWHILE: USE_12B = False and run the 31B with the fixed skill.')
        print('=' * 74)
    else:
        MODEL_PATH = pathlib.Path(usable[0]['path'])
        print('[ok] using', MODEL_PATH)
        print('     size %.2f GB' % usable[0]['gb'])
        print('     it will need hf_overrides to serve:', HF_OVERRIDES)

        changed = []
        for yaml_path in sorted(AGENT_DIR.rglob('*.yaml')):
            text = yaml_path.read_text(encoding='utf-8')
            if 'gemma-4-31b-it-qat-w4a16-ct' not in text:
                continue
            rewritten = text.replace('gemma-4-31b-it-qat-w4a16-ct', MODEL_NAME)
            yaml_path.write_text(rewritten, encoding='utf-8')
            changed.append(yaml_path.relative_to(AGENT_DIR).as_posix())

        declared = set()
        for yaml_path in sorted(AGENT_DIR.rglob('*.yaml')):
            for line in yaml_path.read_text(encoding='utf-8').splitlines():
                stripped = line.strip()
                if stripped.startswith('model:'):
                    declared.add(stripped.split(':', 1)[1].strip())

        print('     rewritten in:', changed or 'nothing (already 12B)')
        print('     declared models:', sorted(declared))
        print()
        print('=' * 74)
        if declared == {MODEL_NAME}:
            print('SWITCHED: the tree runs on', MODEL_NAME)
            print('  MODEL_PATH and HF_OVERRIDES are set by this cell.')
            print('  Cell 45 must run BEFORE this one; the server AFTER it.')
            print('  Cell 46 does NOT pass hf_overrides - use Cell X3 instead.')
        else:
            print('MIXED MODELS:', sorted(declared))
            print('  Re-run Cell 44e to rebuild the tree, then this cell.')
        print('=' * 74)
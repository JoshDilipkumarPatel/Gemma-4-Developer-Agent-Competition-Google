# Cell 78b - define MODEL_PATH and AGENT_DIR, which Cell 46 needs.
# Cell 78 supersedes Cell 45 sampling logic, but Cell 45 ALSO defined these two names.
# If Cell 45 was skipped, Cell 46 dies with: NameError: name MODEL_PATH is not defined.
# The checkpoint is located by CONTENT - the mount layout and letter case vary.
import json
import pathlib

ROOT = pathlib.Path("/kaggle/input")
INPUT_MODELS = ROOT / "models"
AGENT_DIR = pathlib.Path("/kaggle/working/submission")
LINE = "=" * 70


def model_candidates():
    """Every directory holding a config.json AND weights, ranked for this task."""
    hits = []
    for base in (INPUT_MODELS, ROOT):
        if not base.is_dir():
            continue
        for cfg in base.rglob("config.json"):
            d = cfg.parent
            text = str(d).lower()
            if "gemma-4" not in text and "gemma4" not in text:
                continue
            if "31b" not in text:
                continue
            weights = list(d.glob("*.safetensors"))
            weights += list(d.glob("*.bin"))
            if not weights:
                continue
            score = 0
            if "w4a16" in text:
                score += 4
            if "qat" in text:
                score += 2
            hits.append((score, d, len(weights)))
        if hits:
            break
    hits.sort(key=lambda h: (-h[0], len(str(h[1]))))
    return hits


print(LINE)
print("resolving MODEL_PATH by content")
print(LINE)
candidates = model_candidates()
for score, d, n in candidates:
    print("   score %d  %2d weights  %s" % (score, n, d))
if not candidates:
    print("   nothing found. Attach: Add Input -> Models -> google/gemma-4 ->")
    print("   gemma-4-31b-it-qat-w4a16-ct (Other, version 2), then restart.")
    raise SystemExit("no gemma-4 checkpoint with weights under /kaggle/input")

MODEL_PATH = candidates[0][1]
print()
print("MODEL_PATH :", MODEL_PATH)
print("AGENT_DIR  :", AGENT_DIR)

config = json.loads((MODEL_PATH / "config.json").read_text(encoding="utf-8"))
quant = config.get("quantization_config") or {}
weights = sorted(p.name for p in MODEL_PATH.glob("*.safetensors"))
print("arch       :", config.get("model_type"))
print("quant      :", quant.get("quant_method"), quant.get("format"))
print("weights    :", len(weights), "file(s), e.g.", weights[:1])
print("is w4a16   :", "w4a16" in str(MODEL_PATH).lower())

assert (MODEL_PATH / "config.json").is_file(), "config.json missing"
assert quant.get("quant_method"), (
    "this checkpoint is not quantised - wrong model variant")
assert weights, "no .safetensors weights in the checkpoint"
assert AGENT_DIR.is_dir(), "submission/ is missing - run Cell 44c/44e then Cell 78"
print()
print("OK - Cell 46 can now use MODEL_PATH and AGENT_DIR")
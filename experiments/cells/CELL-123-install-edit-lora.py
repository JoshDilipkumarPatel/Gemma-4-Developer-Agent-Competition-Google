# Cell 123 - INSTALL edit_lora. Run AFTER Cell 44c, BEFORE Cell 46.
#
# Cell 46 calls discover_adapters(). If the files are not in
# /kaggle/working/submission/adapters/edit_lora/ at that moment,
# vLLM never registers the adapter. Cell 128 cannot fix that later.
# Do not re-run Cell 44c after this cell. 44c deletes the tree.
import json
import shutil
import struct
from pathlib import Path

AGENT_DIR = Path("/kaggle/working/submission")
TARGET = AGENT_DIR / "adapters" / "edit_lora"
WANT_RANK = 8
WANT_ALPHA = 8
WANT_LAYERS = list(range(52, 60))


def find_source() -> Path:
    hits = []
    root = Path("/kaggle/input")
    if not root.is_dir():
        raise SystemExit("no /kaggle/input. Attach dataset joshdilipkumarpatel/edit-lora")
    for cfg in root.rglob("adapter_config.json"):
        parent = cfg.parent
        if (parent / "adapter_model.safetensors").is_file():
            hits.append(parent)
    if not hits:
        raise SystemExit(
            "attach dataset joshdilipkumarpatel/edit-lora "
            "(adapter_config.json + adapter_model.safetensors)"
        )
    prefer = [p for p in hits if p.name == "edit_lora" or "edit-lora" in str(p).lower()]
    return prefer[0] if prefer else hits[0]


def b_all_zero(path: Path) -> bool:
    blob = path.read_bytes()
    header_len = struct.unpack("<Q", blob[:8])[0]
    header = json.loads(blob[8:8 + header_len].decode("utf-8"))
    body = blob[8 + header_len:]
    offsets = [
        v["data_offsets"]
        for k, v in header.items()
        if k != "__metadata__" and "lora_B" in k
    ]
    if not offsets:
        raise SystemExit("no lora_B tensors in " + str(path))
    return all(all(b == 0 for b in body[a:c]) for a, c in offsets)


def main():
    print("=" * 78)
    print("INSTALL edit_lora  (must run before Cell 46)")
    print("=" * 78)
    if not (AGENT_DIR / "agent.yaml").is_file():
        raise SystemExit("run Cell 44c first")
    source = find_source()
    print("  source", source)
    cfg = json.loads((source / "adapter_config.json").read_text(encoding="utf-8"))
    rank = cfg.get("r")
    alpha = cfg.get("lora_alpha")
    layers = cfg.get("layers_to_transform")
    print("  rank/alpha", rank, alpha)
    print("  layers", layers)
    print("  base", cfg.get("base_model_name_or_path"))
    if rank != WANT_RANK or alpha != WANT_ALPHA:
        raise SystemExit("need r=8 and alpha=8, got %s / %s" % (rank, alpha))
    if layers != WANT_LAYERS:
        raise SystemExit("need layers 52-59, got %s" % layers)
    weights = source / "adapter_model.safetensors"
    if b_all_zero(weights):
        raise SystemExit("lora_B is all zero. This adapter is a no-op. Do not serve it.")
    TARGET.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source / "adapter_config.json", TARGET / "adapter_config.json")
    shutil.copy2(weights, TARGET / "adapter_model.safetensors")
    size = sum(p.stat().st_size for p in TARGET.iterdir() if p.is_file())
    print("  dest", TARGET)
    print("  MiB", round(size / 2**20, 2))
    print("GO: files are in the tree. Next is Cell 46. Then Cell 85.")
    print("Do not re-run Cell 44c. It deletes this folder.")
    print("=" * 78)


main()

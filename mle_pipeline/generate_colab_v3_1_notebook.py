"""Generate a standalone Google Colab QLoRA v3.1 training + multi-turn packaging notebook."""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mle_pipeline.arm_builder import PRESET_ARMS, build_arm_files
from mle_pipeline.contracts import SWEGEMMA_TOOLS


def _encode_arm_files_literal(arm_name: str) -> str:
    return json.dumps(build_arm_files(PRESET_ARMS[arm_name]), ensure_ascii=True)


def build_colab_notebook() -> dict:
    nb = {
        "cells": [],
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "A100"},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {
                "codemirror_mode": {"name": "ipython", "version": 3},
                "file_extension": ".py",
                "mimetype": "text/x-python",
                "name": "python",
                "nbconvert_exporter": "python",
                "pygments_lexer": "ipython3",
                "version": "3.10.12",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }

    def add_md(text: str) -> None:
        nb["cells"].append(
            {"cell_type": "markdown", "metadata": {}, "source": [l + "\n" for l in text.strip().split("\n")]}
        )

    def add_code(code: str) -> None:
        ast.parse(code)
        nb["cells"].append(
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [l + "\n" for l in code.strip().split("\n")],
            }
        )

    add_md(
        """# Gemma-4 31B QLoRA v3.1 (Kaggle -> Open in Colab Ready)

Unified, clean 7-cell notebook designed to import into Kaggle (`File -> Open in Colab`) or run directly in Google Colab:
1. **Auto-detects Colab vs. Kaggle**: uses `/kaggle/input` datasets & models when run on Kaggle, or installs deps + fetches `gamma4-edit-lora-v3-data` & `gemma-4-31b-it-qat-q4_0-unquantized` via `kagglehub` when opened in Colab.
2. **Fixes `v3` NB8 gaps (`2/12` `edit_file`, `0/2` `clean_stop`)**: weighted mode mix (`260` `edit_from_read` [50%], `110` `stop_after_verify` [21%], `75` `recover_read_after_edit_error`, `45` `verify_after_edit`, `30` `reject_distractor_edit` x 2 epochs), **`r=16, lora_alpha=16`** on last `16` language layers (`44..59`), `LR=2.0e-5`, `MAX_SEQ_LEN=3584`, `dropped_boundary=0`, and held-out `eval_indomain` checkpoint selection.
3. **Exports ready-to-submit bundles**: `submission_v3_1_d3critic.zip` (`b2_d3g6_critic_lora_6m`), `submission_v3_1_b3pub.zip` (`b3_public_prompt_lora_6m`), and `edit_lora_v3_1.zip`.

### Quick Start in Colab
- **Runtime -> Change runtime type -> A100 GPU** (`~25–45 min`) or **L4 GPU**.
- Add **`KAGGLE_USERNAME`** and **`KAGGLE_KEY`** (`joshdilipkumarpatel`) in Colab Secrets (key icon), or upload `data/edit_lora_v3` JSONLs into `/content/edit_lora_v3/`."""
    )

    add_code(
        """# Cell 1: Runtime Detection (Colab vs Kaggle), Dependencies & GPU Check
import importlib
import os
import subprocess
import sys
from pathlib import Path

os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"
IN_KAGGLE = Path("/kaggle/input").is_dir()
WORK_ROOT = Path("/kaggle/working") if IN_KAGGLE else Path("/content")
print(f"Detected runtime: {'KAGGLE' if IN_KAGGLE else 'GOOGLE COLAB / LOCAL'} | work_root={WORK_ROOT}")

need = [p for p in ("transformers", "peft", "bitsandbytes", "accelerate", "safetensors", "kagglehub", "kaggle", "yaml") if importlib.util.find_spec(p) is None]
if not IN_KAGGLE:
    pkgs = ["transformers>=4.51.0", "peft>=0.14.0", "bitsandbytes>=0.45.0", "accelerate>=1.0.0", "safetensors", "kagglehub", "kaggle", "pyyaml"]
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--upgrade"] + pkgs, check=True)
elif need:
    whls = list(Path("/kaggle/input").rglob("*.whl"))
    for pkg in need:
        hits = [w for w in whls if pkg.replace("-", "_") in w.name.lower().replace("-", "_")]
        for w in hits:
            if subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--no-index", "--find-links", str(w.parent), str(w)], check=False).returncode == 0:
                break
importlib.invalidate_caches()

import torch
assert torch.cuda.is_available(), "Enable GPU (A100 or L4 recommended) in Runtime settings."
gpu_vrams = []
for i in range(torch.cuda.device_count()):
    prop = torch.cuda.get_device_properties(i)
    free, total = torch.cuda.mem_get_info(i)
    gpu_vrams.append(total / (1024**3))
    print(f"[GPU {i}] {prop.name} | Free: {free/(1024**3):.2f} GiB / Total: {total/(1024**3):.2f} GiB")

IS_HIGH_VRAM = any(v >= 22.0 for v in gpu_vrams)
print(f"High VRAM (>=22 GiB): {IS_HIGH_VRAM}")"""
    )

    tools_json = json.dumps(SWEGEMMA_TOOLS, indent=2)
    add_code(
        f"""# Cell 2: Load Credentials & Fetch g37_locked_v3 Multi-Turn Dataset
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

SWEGEMMA_TOOLS = json.loads({tools_json!r})

try:
    from google.colab import userdata  # type: ignore
    for key in ("KAGGLE_USERNAME", "KAGGLE_KEY", "HF_TOKEN"):
        if not os.environ.get(key):
            try:
                val = userdata.get(key)
                if val:
                    os.environ[key] = val
            except Exception:
                pass
except ImportError:
    pass

def find_data_dir() -> Path:
    if IN_KAGGLE:
        hits = sorted(Path("/kaggle/input").rglob("data_contract_manifest.json"))
        hits.sort(key=lambda p: ("v3" in str(p).lower(), len(p.parts)), reverse=True)
        for h in hits:
            try:
                if json.loads(h.read_text(encoding="utf-8")).get("schema_version") == "g37_locked_v3":
                    return h.parent
            except Exception:
                continue
    for cand in (WORK_ROOT / "edit_lora_v3", Path("./data/edit_lora_v3")):
        if (cand / "data_contract_manifest.json").is_file():
            return cand
    dl_dir = WORK_ROOT / "edit_lora_v3"
    dl_dir.mkdir(parents=True, exist_ok=True)
    assert os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"), (
        "Upload edit_lora_v3 files to /content/edit_lora_v3 OR set KAGGLE_USERNAME and KAGGLE_KEY in Colab Secrets."
    )
    subprocess.run(
        ["kaggle", "datasets", "download", "-d", "joshdilipkumarpatel/gamma4-edit-lora-v3-data", "-p", str(dl_dir), "--unzip"],
        check=True,
    )
    return dl_dir

DATA_DIR = find_data_dir()
manifest = json.loads((DATA_DIR / "data_contract_manifest.json").read_text(encoding="utf-8"))
assert manifest.get("schema_version") == "g37_locked_v3", f"Unexpected schema: {{manifest.get('schema_version')}}"
print("Dataset verified:", DATA_DIR, "| schema:", manifest["schema_version"])

train_rows = [json.loads(l) for l in (DATA_DIR / "train.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_id_rows = [json.loads(l) for l in (DATA_DIR / "eval_indomain.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
eval_ood_rows = [json.loads(l) for l in (DATA_DIR / "eval_ood_requests.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
print("Train mode mix  :", dict(Counter(r["mode"] for r in train_rows)))
print("Eval-ID mode mix:", dict(Counter(r["mode"] for r in eval_id_rows)))"""
    )

    add_code(
        r"""# Cell 3: Resolve Gemma-4 31B Checkpoint & Encode Strictly Boundary-Aligned Sequences
import kagglehub
from transformers import AutoTokenizer

def resolve_train_model() -> str:
    local_override = os.environ.get("GEMMA4_MODEL_PATH")
    if local_override and Path(local_override).is_dir():
        return local_override
    if IN_KAGGLE:
        for c in (
            Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/2"),
            Path("/kaggle/input/models/google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/1"),
        ):
            if (c / "config.json").is_file():
                return str(c)
    try:
        p = kagglehub.model_download("google/gemma-4/transformers/gemma-4-31b-it-qat-q4_0-unquantized/2")
        if Path(p).is_dir():
            return p
    except Exception as exc:
        print(f"kagglehub download fallback to HuggingFace ({exc})")
    return "google/gemma-4-31b-it"

TRAIN_MODEL_PATH = resolve_train_model()
print("Using base checkpoint:", TRAIN_MODEL_PATH)

tokenizer = AutoTokenizer.from_pretrained(TRAIN_MODEL_PATH, trust_remote_code=True)
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token

tpl_str = getattr(tokenizer, "chat_template", "") or ""
USE_ENABLE_THINKING = "enable_thinking" in tpl_str
THOUGHT_FIELD = "thinking" if "thinking" in tpl_str else ("reasoning_content" if "reasoning_content" in tpl_str else None)

def apply_tpl(msgs: list[dict], add_gen: bool) -> str:
    kwargs = dict(tools=SWEGEMMA_TOOLS, tokenize=False, add_generation_prompt=add_gen)
    if USE_ENABLE_THINKING:
        kwargs["enable_thinking"] = True
    return tokenizer.apply_chat_template(msgs, **kwargs)

def build_target_assistant(rec: dict) -> dict:
    tc = rec.get("target_tool_call")
    thought = (rec.get("target_thought") or "").strip()
    if tc is not None:
        msg = {"role": "assistant", "content": "", "tool_calls": [tc]}
    else:
        msg = {"role": "assistant", "content": rec["target_content"]}
    if THOUGHT_FIELD and thought:
        msg[THOUGHT_FIELD] = thought
    return msg

def render_prompt_and_target(rec: dict) -> tuple[str, str, str]:
    prefix_text = apply_tpl(rec["messages"], add_gen=True)
    target_assistant = build_target_assistant(rec)
    full_text = apply_tpl(rec["messages"] + [target_assistant], add_gen=False)
    assert full_text.startswith(prefix_text), f"Prefix mismatch on mode={rec.get('mode')}"
    completion_text = full_text[len(prefix_text):]
    thought = (rec.get("target_thought") or "").strip()
    if thought and thought not in completion_text:
        completion_text = f"<|channel>thought\n{thought}<channel|>" + completion_text
        full_text = prefix_text + completion_text
    assert completion_text.count("<|channel>thought") <= 1, "Duplicate thought open tag"
    return prefix_text, completion_text, full_text

MAX_SEQ_LEN = 3584 if IS_HIGH_VRAM else 2560

def encode_rows(rows: list[dict], split_label: str) -> list[dict]:
    encoded = []
    dropped_len = 0
    dropped_boundary = 0
    for rec in rows:
        prefix_txt, _, full_txt = render_prompt_and_target(rec)
        p_ids = tokenizer(prefix_txt, add_special_tokens=False)["input_ids"]
        f_ids = tokenizer(full_txt, add_special_tokens=False)["input_ids"]
        if len(f_ids) > MAX_SEQ_LEN:
            dropped_len += 1
            continue
        if len(f_ids) <= len(p_ids) or f_ids[:len(p_ids)] != p_ids:
            dropped_boundary += 1
            continue
        cut = len(p_ids)
        labels = [-100] * cut + list(f_ids[cut:])
        comp_len = len(f_ids) - cut
        if comp_len > 0 and cut > 0:
            encoded.append({
                "instance_id": rec["instance_id"],
                "mode": rec["mode"],
                "input_ids": f_ids,
                "labels": labels,
                "comp_len": comp_len,
            })
    print(f"[{split_label:13s}] Kept {len(encoded)}/{len(rows)} (dropped_len={dropped_len}, dropped_boundary={dropped_boundary})")
    assert dropped_boundary == 0, f"Detected {dropped_boundary} boundary mismatches!"
    return encoded

encoded_train = encode_rows(train_rows, "train")
encoded_eval_id = encode_rows(eval_id_rows, "eval_indomain")"""
    )

    add_code(
        r"""# Cell 4: Train v3.1 QLoRA (r=16, last 16 layers, weighted 50% edit_from_read + 21% stop_after_verify)
import gc
import inspect
import math
import random
import shutil
import time
import torch
import torch.nn.functional as F
from torch.optim import AdamW
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import AutoModelForCausalLM, BitsAndBytesConfig

gc.collect()
torch.cuda.empty_cache()

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.bfloat16,
    bnb_4bit_use_double_quant=True,
)

model = AutoModelForCausalLM.from_pretrained(
    TRAIN_MODEL_PATH,
    quantization_config=bnb_config,
    device_map="auto",
    dtype=torch.bfloat16,
    trust_remote_code=True,
)

unwrapped = 0
for _, mod in model.named_modules():
    for cname, child in list(mod.named_children()):
        if child.__class__.__name__ == "Gemma4ClippableLinear" and hasattr(child, "linear"):
            setattr(mod, cname, child.linear)
            unwrapped += 1
print(f"Unwrapped {unwrapped} Gemma4ClippableLinear layers.")

model.config.use_cache = False
model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
if hasattr(model, "enable_input_require_grads"):
    model.enable_input_require_grads()

n_lang_layers = int(getattr(getattr(model.config, "text_config", model.config), "num_hidden_layers", 60))
start_layer = max(0, n_lang_layers - 16)
layer_regex = "|".join(str(i) for i in range(start_layer, n_lang_layers))
target_regex = rf".*\.language_model\.layers\.({layer_regex})\.(self_attn|mlp)\.(q|k|v|o|gate|up|down)_proj$"

peft_config = LoraConfig(
    r=16,
    lora_alpha=16,
    lora_dropout=0.05,
    bias="none",
    task_type="CAUSAL_LM",
    target_modules=target_regex,
)

model = get_peft_model(model, peft_config)
model.print_trainable_parameters()

base_fwd_sig = inspect.signature(model.get_base_model().forward)
USE_LOGITS_TO_KEEP = "logits_to_keep" in base_fwd_sig.parameters
first_dev = next(model.parameters()).device

def compute_item_loss(item: dict) -> torch.Tensor:
    global USE_LOGITS_TO_KEEP
    ids = torch.tensor(item["input_ids"], dtype=torch.long).unsqueeze(0).to(first_dev)
    labs = torch.tensor(item["labels"], dtype=torch.long).unsqueeze(0).to(first_dev)
    keep_n = int(item["comp_len"]) + 1
    with torch.autocast("cuda", dtype=torch.bfloat16):
        if USE_LOGITS_TO_KEEP:
            try:
                out = model(input_ids=ids, logits_to_keep=keep_n)
                shift_logits = out.logits[:, -keep_n:-1, :].float().contiguous()
                shift_labels = labs[:, -int(item["comp_len"]):].contiguous()
                return F.cross_entropy(
                    shift_logits.view(-1, shift_logits.size(-1)),
                    shift_labels.view(-1),
                    ignore_index=-100,
                )
            except TypeError:
                USE_LOGITS_TO_KEEP = False
        return model(input_ids=ids, labels=labs).loss

MODE_QUOTAS = {
    "edit_from_read": 260,
    "stop_after_verify": 110,
    "recover_read_after_edit_error": 75,
    "verify_after_edit": 45,
    "reject_distractor_edit": 30,
}

def sample_weighted_epoch(items: list[dict], quotas: dict[str, int], seed: int) -> list[dict]:
    rng = random.Random(seed)
    by_mode: dict[str, list[dict]] = {}
    for it in items:
        by_mode.setdefault(it["mode"], []).append(it)
    picked: list[dict] = []
    for mode, want in quotas.items():
        pool = list(by_mode.get(mode, []))
        if not pool:
            continue
        rng.shuffle(pool)
        picked.extend(pool[:want])
    rng.shuffle(picked)
    return picked

def sample_eval_subset(items: list[dict], cap: int = 24) -> list[dict]:
    rng = random.Random(777)
    by_mode: dict[str, list[dict]] = {}
    for it in items:
        by_mode.setdefault(it["mode"], []).append(it)
    for b in by_mode.values():
        rng.shuffle(b)
    out = []
    modes = sorted(by_mode.keys())
    i = 0
    while len(out) < cap:
        added = False
        for m in modes:
            if i < len(by_mode[m]):
                out.append(by_mode[m][i])
                added = True
                if len(out) >= cap:
                    break
        if not added:
            break
        i += 1
    return out

EVAL_SUBSET = sample_eval_subset(encoded_eval_id, cap=24)
print("Validation mix:", dict(Counter(r["mode"] for r in EVAL_SUBSET)))

def evaluate_validation_loss() -> float:
    model.eval()
    losses = []
    with torch.no_grad():
        for item in EVAL_SUBSET:
            lv = compute_item_loss(item)
            if torch.isfinite(lv):
                losses.append(float(lv.detach().cpu()))
    model.train()
    return sum(losses) / max(1, len(losses))

EPOCHS = 2
GRAD_ACCUM = 4
LR_INIT = 2.0e-5
MAX_GRAD_NORM = 0.1
EVAL_EVERY_STEPS = 25

steps_per_epoch = max(1, math.ceil(sum(MODE_QUOTAS.values()) / GRAD_ACCUM))
total_steps = steps_per_epoch * EPOCHS
warmup_steps = max(2, int(total_steps * 0.10))

try:
    import bitsandbytes as bnb
    optimizer = bnb.optim.PagedAdamW8bit((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)
except Exception:
    optimizer = AdamW((p for p in model.parameters() if p.requires_grad), lr=LR_INIT, weight_decay=0.01)

def lr_schedule(step_idx: int) -> float:
    if step_idx < warmup_steps:
        return LR_INIT * float(step_idx + 1) / float(warmup_steps)
    prog = float(step_idx - warmup_steps) / float(max(1, total_steps - warmup_steps))
    return 0.1 * LR_INIT + 0.9 * LR_INIT * 0.5 * (1.0 + math.cos(math.pi * prog))

init_eval_loss = evaluate_validation_loss()
best_eval_loss = init_eval_loss
best_step = 0
best_lora_state = None
eval_log = [{"step": 0, "eval_loss": round(init_eval_loss, 4)}]
print(f"[Val Step   0] Initial eval_loss = {init_eval_loss:.4f}")

def maybe_save_best(cur_step: int, tag: str) -> None:
    global best_eval_loss, best_step, best_lora_state
    val_l = evaluate_validation_loss()
    eval_log.append({"step": cur_step, "tag": tag, "eval_loss": round(val_l, 4)})
    improved = val_l < best_eval_loss
    print(f"[Val {tag:8s} step={cur_step:3d}] eval_loss={val_l:.4f} (best={best_eval_loss:.4f} @ step {best_step}) {'<- NEW BEST' if improved else ''}")
    if improved:
        best_eval_loss = val_l
        best_step = cur_step
        best_lora_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items() if "lora_" in k}

step = 0
ema = None
t0 = time.time()
for epoch in range(EPOCHS):
    epoch_items = sample_weighted_epoch(encoded_train, MODE_QUOTAS, seed=300 + epoch)
    print(f"Epoch {epoch+1} weighted mix ({len(epoch_items)} rows):", dict(Counter(r["mode"] for r in epoch_items)))
    optimizer.zero_grad(set_to_none=True)
    accum_loss = 0.0
    micro_n = 0
    for idx_pos, item in enumerate(epoch_items):
        loss_val = compute_item_loss(item)
        if not torch.isfinite(loss_val):
            optimizer.zero_grad(set_to_none=True)
            accum_loss = 0.0
            micro_n = 0
            continue
        (loss_val / GRAD_ACCUM).backward()
        accum_loss += float(loss_val.detach().cpu())
        micro_n += 1
        if micro_n == GRAD_ACCUM or idx_pos == len(epoch_items) - 1:
            torch.nn.utils.clip_grad_norm_((p for p in model.parameters() if p.requires_grad), MAX_GRAD_NORM)
            lr_now = lr_schedule(step)
            for pg in optimizer.param_groups:
                pg["lr"] = lr_now
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            raw_l = accum_loss / micro_n
            accum_loss = 0.0
            micro_n = 0
            ema = raw_l if ema is None else (0.9 * ema + 0.1 * raw_l)
            if step % 10 == 0 or step == total_steps - 1:
                print(f"Step {step:3d}/{total_steps} | Ep {epoch+1} | Loss: {raw_l:.4f} | EMA: {ema:.4f} | Elapsed: {(time.time()-t0)/60:.1f}m")
            step += 1
            if step % EVAL_EVERY_STEPS == 0:
                maybe_save_best(step, f"ep{epoch+1}_mid")
    maybe_save_best(step, f"ep{epoch+1}_end")

assert best_lora_state is not None and best_eval_loss < init_eval_loss, "Validation loss did not improve!"
model.load_state_dict(best_lora_state, strict=False)
print(f"Restored best v3.1 weights @ step {best_step} ({init_eval_loss:.4f} -> {best_eval_loss:.4f}) in {(time.time()-t0)/60:.1f} min.")"""
    )

    add_code(
        r"""# Cell 5: Full-Budget (max_new_tokens=1024) OOD & Multi-Turn Parity Check
model.eval()
if hasattr(model, "gradient_checkpointing_disable"):
    model.gradient_checkpointing_disable()

def take_unique(rows: list[dict], mode_filter: str, limit: int) -> list[dict]:
    out, seen = [], set()
    for r in rows:
        if r["mode"] == mode_filter and r["instance_id"] not in seen:
            seen.add(r["instance_id"])
            out.append(r)
            if len(out) >= limit:
                break
    return out

eval_panel = (
    take_unique(eval_ood_rows, "edit_from_read", 4)
    + take_unique(eval_id_rows, "recover_read_after_edit_error", 2)
    + take_unique(eval_id_rows, "stop_after_verify", 2)
)

edit_hits = 0
stop_clean = 0
ufffd_cnt = 0
for rec in eval_panel:
    prefix_txt, _, _ = render_prompt_and_target(rec)
    inputs = tokenizer(prefix_txt, return_tensors="pt").to(first_dev)
    with torch.no_grad():
        out = model.generate(**inputs, max_new_tokens=1024, do_sample=False, pad_token_id=tokenizer.eos_token_id)
    adap_txt = tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=False)
    has_u = chr(0xFFFD) in adap_txt
    ufffd_cnt += int(has_u)
    if rec["mode"] == "edit_from_read":
        ok = "edit_file" in adap_txt
        edit_hits += int(ok)
        print(f"[edit_from_read] {rec['instance_id']:14s} | ufffd={has_u} | edit_file={ok}")
    elif rec["mode"] == "recover_read_after_edit_error":
        ok = "read_file" in adap_txt
        print(f"[recover_read  ] {rec['instance_id']:14s} | ufffd={has_u} | read_file={ok}")
    elif rec["mode"] == "stop_after_verify":
        ok = "<|tool_call>" not in adap_txt
        stop_clean += int(ok)
        print(f"[stop_after_ver] {rec['instance_id']:14s} | ufffd={has_u} | clean_stop={ok}")

print(f"Summary: ufffd={ufffd_cnt}, ood_edit={edit_hits}/4, stop_clean={stop_clean}/2")
assert ufffd_cnt == 0, "Detected U+FFFD replacement chars!" """
    )

    b2_json = _encode_arm_files_literal("b2_d3g6_critic_lora_6m")
    b3_json = _encode_arm_files_literal("b3_public_prompt_lora_6m")
    add_code(
        f"""# Cell 6: Export edit_lora_v3_1 + Package Both Submission Bundles & Download From Colab
import hashlib
import shutil
import zipfile
from safetensors import safe_open

OUT_DIR = WORK_ROOT / "edit_lora_v3_1"
if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)
OUT_DIR.mkdir(parents=True, exist_ok=True)
model.save_pretrained(OUT_DIR, safe_serialization=True)

cfg_p = OUT_DIR / "adapter_config.json"
cfg = json.loads(cfg_p.read_text(encoding="utf-8"))
cfg["base_model_name_or_path"] = "google/gemma-4-31b-it-qat-w4a16-ct"
cfg_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")

prov = {{
    "schema_version": "g37_locked_v3_1",
    "r": 16,
    "lora_alpha": 16,
    "target_layers": f"{{start_layer}}..{{n_lang_layers - 1}}",
    "lr": LR_INIT,
    "epochs": EPOCHS,
    "init_eval_loss": round(init_eval_loss, 4),
    "best_eval_loss": round(best_eval_loss, 4),
    "best_step": best_step,
    "eval_log": eval_log,
}}
(OUT_DIR / "v3_1_provenance.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")

ADAPTER_ZIP = WORK_ROOT / "edit_lora_v3_1.zip"
with zipfile.ZipFile(ADAPTER_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file():
            zf.write(p, p.name)

B2_FILES = json.loads({b2_json!r})
B3_FILES = json.loads({b3_json!r})

def build_zip(files_map: dict[str, str], pkg_dir: Path, zip_path: Path) -> None:
    if pkg_dir.exists():
        shutil.rmtree(pkg_dir)
    for rel, txt in files_map.items():
        dst = pkg_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(txt, encoding="utf-8", newline="\\n")
    adp_dir = pkg_dir / "adapters" / "edit_lora"
    adp_dir.mkdir(parents=True, exist_ok=True)
    for fn in ("adapter_config.json", "adapter_model.safetensors"):
        shutil.copy2(OUT_DIR / fn, adp_dir / fn)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(pkg_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(pkg_dir).as_posix())
    sha = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    print(f"Packaged {{zip_path}} ({{zip_path.stat().st_size:,}} bytes) | SHA-256: {{sha}}")

Z_D3 = WORK_ROOT / "submission_v3_1_d3critic.zip"
Z_B3 = WORK_ROOT / "submission_v3_1_b3pub.zip"
build_zip(B2_FILES, WORK_ROOT / "pkg_d3critic", Z_D3)
build_zip(B3_FILES, WORK_ROOT / "pkg_b3pub", Z_B3)

try:
    from google.colab import files  # type: ignore
    for zp in (ADAPTER_ZIP, Z_D3, Z_B3):
        files.download(str(zp))
except ImportError:
    print("Files ready in:", ADAPTER_ZIP, Z_D3, Z_B3)"""
    )

    return nb


def main() -> None:
    nb = build_colab_notebook()
    for target in (
        _ROOT / "colab_train_gemma4_v3_1.ipynb",
        _ROOT / "kernels" / "v3_1_train_colab" / "train_gemma4_v3_1_kaggle_colab.ipynb",
        Path(r"C:\Users\joshp\Downloads\colab_train_gemma4_v3_1.ipynb"),
        Path(r"C:\Users\joshp\Downloads\train_gemma4_v3_1_kaggle_colab.ipynb"),
    ):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(nb, indent=2), encoding="utf-8")
        print(f"Wrote Kaggle+Colab v3.1 notebook ({len(nb['cells'])} cells): {target}")


if __name__ == "__main__":
    main()
